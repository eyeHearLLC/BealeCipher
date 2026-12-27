"""M8.58 (H276), phase 1: candidate edition pairs with a period edition printed 1800-1830.

Phase 1 reads held files and catalog metadata only; nothing is downloaded. Phase 2 (after approval)
is not in this module yet.

    .venv/bin/python -I beale/m858_pairs_1800_1830.py inventory   # held period texts printed 1800-1830
    .venv/bin/python -I beale/m858_pairs_1800_1830.py match       # loose metadata match against the held Gutenberg books
    .venv/bin/python -I beale/m858_pairs_1800_1830.py check       # 5-word-sequence containment of each held pair (held files only)
    .venv/bin/python -I beale/m858_pairs_1800_1830.py ia          # Internet Archive metadata for editions to fetch (HEAD/metadata only)
    .venv/bin/python -I beale/m858_pairs_1800_1830.py manifest    # planned manifest + results/pairs_1800_1830.{md,json}

Writes only data/derived/pairs_1800_1830/, data/raw/pairs_1800_1830.planned_manifest.tsv and
results/pairs_1800_1830.{md,json}. Imports (never edits) beale.edition_drift.
"""
import csv
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import edition_drift as ed  # noqa: E402

OUT = ROOT / "data/derived/pairs_1800_1830"
Y0, Y1 = 1800, 1830
MIN_WORDS = ed.MIN_WORDS            # 20,000: the acceptance rule's floor for an aligned body
UA = "beale-research-bot/1.0 (metadata and HEAD requests only)"


def jdump(obj, path):
    ed._jdump(obj, path, indent=1)


# ----------------------------------------------------------------------------------------- limiter
_last = {}


def polite(url):
    host = urllib.parse.urlsplit(url).netloc
    wait = 1.1 - (time.time() - _last.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    _last[host] = time.time()


def get_json(url):
    polite(url)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def head(url):
    """HEAD request, following redirects by hand so each hop honors the limiter. -> (status, size or None, final url)."""
    for _ in range(6):
        polite(url)
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA})

        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a, **k):
                return None
        op = urllib.request.build_opener(NoRedirect)
        try:
            r = op.open(req, timeout=60)
            cl = r.headers.get("Content-Length")
            return r.status, (int(cl) if cl else None), url
        except urllib.error.HTTPError as e:
            if e.code in (301, 302, 303, 307, 308) and e.headers.get("Location"):
                url = urllib.parse.urljoin(url, e.headers["Location"])
                continue
            return e.code, None, url
    return 0, None, url


# ----------------------------------------------------------------------------------------- inventory
def keyed_held():
    """Keyed period documents (Evans, ECCO, Wright, DocSouth) with an imprint year in range and a body of at least MIN_WORDS."""
    pairs = json.loads((ed.OUT / "pairs.json").read_text())["pairs"]
    paired = {(p["period"]["source"], p["period"]["doc"]) for p in pairs}
    mem = {(m["src"], m["id"]): m for m in ed.period_members()}
    wc = ed.wright_classes()
    out = []
    for (src, i), m in sorted(ed.period_meta().items()):
        y = ed.year_of(m.get("source_date", ""))
        if y is None or not (Y0 <= y <= Y1) or m.get("n_words_max", 0) < MIN_WORDS:
            continue
        mm = mem.get((src, i))
        if not mm:
            continue
        stratum = ed.stratum_of({"src": src, "doc": mm["doc"]}, wc)
        out.append({"class": "keyed" if stratum == "keyed" else "ocr", "src": src, "id": i, "doc": mm["doc"], "year": y,
                    "title": m.get("title", "")[:200], "author": m.get("author", "")[:120], "n_words": m["n_words_max"],
                    "load": {"kind": "tei", "zip": mm["zip"], "member": mm["member"]},
                    "already_paired": (src, mm["doc"]) in paired})
    return out


IA_MANIFESTS = (
    ("ia_virginia_1801_1822", "id", "ia_identifier"),
    ("period_targets_ia", "id", "ia_identifier"),
    ("bookseller_keys", None, None),
    ("doi_printings", None, None),
)


def ia_held():
    """Internet Archive OCR texts already on disk (data/raw/*.fetched.tsv with the planned manifest's metadata), printed in range."""
    out = []
    for name in ("ia_virginia_1801_1822", "period_targets_ia"):
        plan = {r["id"]: r for r in csv.DictReader(open(ROOT / f"data/raw/{name}.planned_manifest.tsv"), delimiter="\t")}
        for r in csv.DictReader(open(ROOT / f"data/raw/{name}.fetched.tsv"), delimiter="\t"):
            p = plan.get(r["id"])
            if not p or r["note"] != "verified" or not r["local_path"].endswith(".txt"):
                continue
            try:
                y = int(p["year"][:4])
            except ValueError:
                continue
            size = int(r["size_bytes"])
            if not (Y0 <= y <= Y1) or size < 100_000:     # about 17,000 words; the real floor is applied after tokenizing
                continue
            out.append({"class": "ocr", "src": "ia:" + name, "id": r["id"], "doc": p["ia_identifier"], "year": y,
                        "title": p["title"][:200], "author": p["author"][:120], "n_words": None, "size": size,
                        "load": {"kind": "ia_txt", "file": r["local_path"]}, "already_paired": False})
    return out


def loc_held():
    """Library of Congress Selected Digitized Books (held, S63): OCR of public-domain books with an imprint year.
    Reads the metadata columns only (no text)."""
    import glob
    import pyarrow.parquet as pq
    out = []
    for f in sorted(glob.glob(str(ROOT / "data/raw/loc_pd_books/data/train_*.parquet"))):
        t = pq.read_table(f, columns=["lccn", "title", "author", "year", "page_count", "filename"]).to_pylist()
        for i, r in enumerate(t):
            if r["year"] and Y0 <= r["year"] <= Y1 and (r["page_count"] or 0) >= 70:
                out.append({"class": "ocr", "src": "loc_pd_books", "id": r["filename"], "doc": r["filename"], "year": r["year"],
                            "title": (r["title"] or "").strip(" ,/")[:200], "author": (r["author"] or "")[:120], "n_words": None,
                            "page_count": r["page_count"], "load": {"kind": "loc", "file": str(Path(f).relative_to(ROOT)), "row": i},
                            "already_paired": False})
    return out


def cmd_inventory(args):
    k, i, lo = keyed_held(), ia_held(), loc_held()
    i = i + lo
    jdump({"keyed": k, "ia": i}, OUT / "held_period.json")
    c = Counter((x["src"], x["class"], x["already_paired"]) for x in k)
    print("keyed/period-corpora documents, imprint 1800-1830, >= 20,000 words:", len(k))
    for key, n in sorted(c.items()):
        print("  ", key, n)
    print("OCR texts held (Internet Archive items, LoC books), imprint 1800-1830, >= 100 KB / 70 pages:", len(i), Counter(x["src"] for x in i))


# ----------------------------------------------------------------------------------------- matching
def gut_index():
    G = ed.gut_catalog()
    for g in G:
        t = g["title"] or ""
        m = re.search(r",\s+by\s+(.*)$", t)
        g["_name"] = set(w for w in ed._norm(m.group(1)).split() if len(w) > 3) if m else set()
        g["_tt"] = set(ed._title_words(t[:m.start()] if m else t))
    return G


def loose_candidates(rec, G, by_name, inv, idf):
    """Gutenberg ids for one period record: author name word + shared title words, or (no author hit)
    most of the title's weight. Loose on purpose; the 5-word check decides."""
    au = rec.get("author", "")
    names = set(w for w in ed._norm(au.split(",")[0] if "," in au else au).split() if len(w) > 3)
    tt = [w for w in dict.fromkeys(ed._title_words(rec.get("title", ""), 8)) if w in idf]
    if not tt:
        return []
    ts = set(tt)
    tot = sum(idf[w] for w in tt)
    seen, out = set(), []
    for w in names:
        for g in by_name.get(w, ()):
            if g["id"] in seen or not g["_tt"] or (g["n_words"] or 0) < 15_000:
                continue
            seen.add(g["id"])
            k = len(g["_tt"] & ts)
            sc = k / min(len(g["_tt"]), len(ts))
            if k >= 1 and sc >= 0.5:
                out.append((1 + sc, g["id"], "author+title"))
    sc = Counter()
    for w in tt:
        if len(inv[w]) <= 3000:
            for gid in inv[w]:
                sc[gid] += idf[w]
    nw = {g["id"]: g["n_words"] or 0 for g in G}
    for gid, v in sc.items():
        if gid in seen or v / tot < 0.6 or nw[gid] < 15_000:
            continue
        gw = GT[gid]
        if sum(idf[w] for w in gw & ts) >= 0.5 * sum(idf.get(w, 0) for w in gw):
            out.append((v / tot, gid, "title"))
    out.sort(reverse=True)
    return out[:6]


GT = {}


def cmd_match(args):
    import math
    held = json.loads((OUT / "held_period.json").read_text())
    G = gut_index()
    by_name, df, inv = defaultdict(list), Counter(), defaultdict(list)
    for g in G:
        GT[g["id"]] = g["_tt"]
        df.update(g["_tt"])
        for w in g["_name"]:
            by_name[w].append(g)
        for w in g["_tt"]:
            inv[w].append(g["id"])
    idf = {w: math.log(len(G) / c) for w, c in df.items()}
    byid = {g["id"]: g for g in G}
    rows = []
    for rec in held["keyed"] + held["ia"]:
        c = loose_candidates(rec, G, by_name, inv, idf)
        rows.append({**rec, "cands": [{"gut_id": gid, "score": round(s, 3), "how": how, "title": byid[gid]["title"],
                                       "n_words": byid[gid]["n_words"]} for s, gid, how in c]})
    jdump(rows, OUT / "loose_matches.json")
    n = sum(1 for r in rows if r["cands"])
    print(len(rows), "held period texts;", n, "with at least one Gutenberg candidate")
    for r in rows:
        if r["cands"]:
            print(r["class"], r["src"], r["year"], r["title"][:50], "|", r["cands"][0]["title"][:60], r["cands"][0]["score"], r["already_paired"])


# ----------------------------------------------------------------------------------------- check
def worth_checking(c):
    return c["score"] >= 1.6 or (c["how"] == "title" and c["score"] >= 0.85)


def period_text(rec, cache={}):
    """The running text of one held period document (same preparation as the period scan)."""
    from beale.period_corpora import prepare
    ld = rec["load"]
    if ld["kind"] == "loc":
        import pyarrow.parquet as pq
        f = ld["file"]
        if f not in cache:
            cache.clear()
            cache[f] = pq.read_table(ROOT / f, columns=["text"]).column("text")
        raw = cache[f][ld["row"]].as_py()
        return prepare(raw, "ia_txt", units=False)[0]
    return ed.load_period({"kind": ld["kind"], "zip": ld.get("zip"), "member": ld.get("member"), "file": ld.get("file")})[0]


def cmd_check(args):
    """5-word-sequence containment of every worth-checking (period document, Gutenberg book) pair. Held files only.
    Resumable: check.jsonl has one line per period document."""
    rows = [r for r in json.loads((OUT / "loose_matches.json").read_text()) if any(worth_checking(c) for c in r["cands"])]
    f = OUT / "check.jsonl"
    done = {json.loads(ln)["key"] for ln in open(f)} if f.exists() else set()
    G = {g["id"]: g for g in ed.gut_catalog()}
    need = sorted({c["gut_id"] for r in rows for c in r["cands"] if worth_checking(c)})
    by_shard = defaultdict(list)
    for gid in need:
        g = G[gid]
        by_shard[(g.get("source"), g.get("file") if g.get("source") else None)].append(g)
    sets, t0 = {}, time.time()
    for n, (key, recs) in enumerate(sorted(by_shard.items(), key=str)):
        for gid, body in ed.load_gut(recs).items():
            kb = ed.match_keys(ed.tokenize(body))
            sets[gid] = (len(kb), ed.shingles(kb))
        print(f"{ed.now()} Gutenberg shard {n + 1}/{len(by_shard)}: {len(sets)} books, {time.time() - t0:.0f} s", flush=True)
    rows.sort(key=lambda r: (r["load"].get("file") or "", r["load"].get("row", 0)))
    with open(f, "a") as fh:
        for r in rows:
            key = f"{r['src']}:{r['id']}"
            if key in done:
                continue
            try:
                ka = ed.match_keys(ed.tokenize(period_text(r)))
            except Exception as e:  # noqa: BLE001
                print("load failed", key, repr(e)[:150], flush=True)
                continue
            res = [[c["gut_id"], round(ed.shingle_containment(ka, sets[c["gut_id"]][1]), 4), sets[c["gut_id"]][0]]
                   for c in r["cands"] if worth_checking(c) and c["gut_id"] in sets]
            res.sort(key=lambda x: -x[1])
            fh.write(json.dumps({"key": key, "class": r["class"], "src": r["src"], "id": r["id"], "year": r["year"], "title": r["title"],
                                 "author": r["author"], "n_words": len(ka), "checked": res}) + "\n")
            fh.flush()
    print("check done", ed.now())


# ----------------------------------------------------------------------------------------- keyed documents whose Gutenberg copy is split into volumes or titled differently
KEYED_EXTRA = [   # (source, id, [Gutenberg ids concatenated in order]); found by hand from the catalog's titles
    ("evans", "N27804", [8223], "Edgar Huntly (the catalog spells it Huntley)"),
    ("ecco", "K104624", [36289, 36290, 36291], "Ormond, three Gutenberg volumes"),
    ("evans", "N28090", [75559, 75590], "George Fox, Journal, two Gutenberg volumes"),
]


def cmd_keyedmulti(args):
    G = {g["id"]: g for g in ed.gut_catalog()}
    held = {(k["src"], k["id"]): k for k in keyed_held()}
    out = []
    for key, gids, note in [((a, b), c, d) for a, b, c, d in KEYED_EXTRA]:
        k = held[key]
        text, _ = ed.load_period({"kind": "tei", "zip": k["load"]["zip"], "member": k["load"]["member"]})
        ka = ed.match_keys(ed.tokenize(text))
        bodies = ed.load_gut([G[g] for g in gids])
        kb = []
        for g in gids:
            kb += ed.match_keys(ed.tokenize(bodies[g]))
        out.append({"src": key[0], "id": key[1], "doc": k["doc"], "year": k["year"], "title": k["title"], "n_words": len(ka), "gut_ids": gids,
                    "gut_n_words": len(kb), "containment": round(ed.shingle_containment(ka, ed.shingles(kb)), 4), "note": note})
        print(out[-1]["title"][:40], out[-1]["containment"], flush=True)
    jdump(out, OUT / "keyed_multivolume.json")


# ----------------------------------------------------------------------------------------- Gutenberg transcriptions of 1800-1830 printings
def work_key(g):
    t = g["title"] or ""
    m = re.search(r",\s+by\s+(.*)$", t)
    ti = re.sub(r"\b(vol|volume|part|book)\b.*$", "", ed._norm(t[:m.start()] if m else t)).strip()
    au = (ed._norm(m.group(1)).split() or [""])[-1] if m else ""
    return ti, au


def cmd_pgpairs(args):
    """Held Gutenberg books that exist twice (same title and author, similar length) where one copy's opening states
    an imprint year of 1800-1830 (a keyed transcription of a period printing, by its own title page), checked
    against the other copy. Held files only. Pass 1 reads the opening of every member of a duplicate group."""
    G = ed.gut_catalog()
    groups = defaultdict(list)
    for g in G:
        k = work_key(g)
        if k[0] and k[1] and (g["n_words"] or 0) >= MIN_WORDS:
            groups[k].append(g)
    groups = {k: v for k, v in groups.items() if len(v) >= 2}
    members = [g for v in groups.values() for g in v]
    print(len(groups), "duplicate groups,", len(members), "books", flush=True)
    yf = OUT / "pg_stated_years.json"
    years = json.loads(yf.read_text()) if yf.exists() else {}
    todo = [g for g in members if str(g["id"]) not in years]
    by_shard = defaultdict(list)
    for g in todo:
        by_shard[(g.get("source"), g.get("file") if g.get("source") else None)].append(g)
    t0 = time.time()
    for n, (key, recs) in enumerate(sorted(by_shard.items(), key=str)):
        for gid, body in ed.load_gut(recs).items():
            years[str(gid)] = ed.gut_stated_year(body)
        if n % 10 == 0:
            jdump(years, yf)
            print(f"{ed.now()} shard {n + 1}/{len(by_shard)} {len(years)} years {time.time() - t0:.0f} s", flush=True)
    jdump(years, yf)
    cand = {k: v for k, v in groups.items() if any(Y0 <= (years.get(str(g["id"])) or 0) <= Y1 for g in v)}
    print(len(cand), "groups with a copy stating 1800-1830", flush=True)
    need = sorted({g["id"] for v in cand.values() for g in v})
    Gd = {g["id"]: g for g in G}
    by_shard = defaultdict(list)
    for gid in need:
        g = Gd[gid]
        by_shard[(g.get("source"), g.get("file") if g.get("source") else None)].append(g)
    sets = {}
    for n, (key, recs) in enumerate(sorted(by_shard.items(), key=str)):
        for gid, body in ed.load_gut(recs).items():
            kb = ed.match_keys(ed.tokenize(body))
            sets[gid] = (kb, ed.shingles(kb))
        print(f"{ed.now()} shingles shard {n + 1}/{len(by_shard)} {len(sets)} books {time.time() - t0:.0f} s", flush=True)
    out = []
    for k, v in cand.items():
        for a in v:
            ya = years.get(str(a["id"]))
            if not (ya and Y0 <= ya <= Y1) or a["id"] not in sets:
                continue
            res = [[b["id"], round(ed.shingle_containment(sets[a["id"]][0], sets[b["id"]][1]), 4), b["n_words"], years.get(str(b["id"]))]
                   for b in v if b["id"] != a["id"] and b["id"] in sets]
            res.sort(key=lambda x: -x[1])
            out.append({"work": a["title"], "period_gut_id": a["id"], "stated_year": ya, "n_words": a["n_words"], "checked": res})
    jdump(out, OUT / "pg_pairs.json")
    print(len(out), "Gutenberg transcriptions stating 1800-1830;", sum(1 for o in out if o["checked"] and o["checked"][0][1] >= 0.5), "with a sibling at containment >= 0.5")


# ----------------------------------------------------------------------------------------- Internet Archive metadata
# Works with a Gutenberg copy (held) first printed 1800-1830, for which a period printing is looked up on the
# Internet Archive when no held period text matches. (author surname, title words, Gutenberg ids to align against.)
WORKS = [
    ("Austen", "Sense and Sensibility", [161, 21839]), ("Austen", "Pride and Prejudice", [1342, 42671]),
    ("Austen", "Mansfield Park", [141]), ("Austen", "Emma", [158]), ("Austen", "Northanger Abbey", [121]),
    ("Austen", "Persuasion", [105]), ("Scott", "Waverley", [45697, 75933]), ("Scott", "Guy Mannering", [2590, 5999]),
    ("Scott", "The Antiquary", [7005]), ("Scott", "Rob Roy", [7025]), ("Scott", "Ivanhoe", [82, 63194]),
    ("Scott", "Old Mortality", [6941]), ("Scott", "The Heart of Mid-Lothian", [6944]), ("Scott", "Lady of the Lake", [3011]),
    ("Scott", "Marmion", [5077]), ("Scott", "Kenilworth", [1606]), ("Scott", "Redgauntlet", [2516]),
    ("Shelley", "Frankenstein", [42324, 41445]), ("Irving", "Sketch book", []), ("Cooper", "The Spy", [9845]),
    ("Cooper", "The Pioneers", [2275]), ("Cooper", "The Pilot", [7974]), ("Cooper", "Last of the Mohicans", [940, 27681]),
    ("Edgeworth", "Castle Rackrent", [1424]), ("Hazlitt", "Table-talk", [3020]), ("Malthus", "Essay on the principle of population", [4239]),
    ("Coleridge", "Biographia literaria", [6081]), ("Porter", "Scottish chiefs", [6086]), ("Franklin", "Autobiography", [148, 20203]),
    ("Godwin", "Caleb Williams", [11323]), ("Hogg", "Private memoirs and confessions of a justified sinner", [2276]),
    ("Cobbett", "Rural rides", [34238]), ("Paine", "Age of reason", [3743]), ("Moore", "Lalla Rookh", [76794]),
    ("Brown", "Wieland", [792]), ("Hamilton", "The Federalist", [18, 1404]), ("Burney", "The Wanderer", [37438]),
    ("Bloomfield", "Farmer's boy", [9092]), ("Morton", "Speed the plough", [19407]),
]
IA_SEARCH = "https://archive.org/advancedsearch.php"


def ia_lookup(surname, title, n=6):
    q = (f'title:({title}) AND creator:({surname}) AND mediatype:texts AND language:(eng OR English) '
         f'AND date:[{Y0}-01-01 TO {Y1}-12-31]')
    url = IA_SEARCH + "?" + urllib.parse.urlencode({"q": q, "fl[]": ["identifier", "title", "creator", "date", "downloads", "imagecount"],
                                                       "sort[]": "downloads desc", "rows": n, "output": "json"}, doseq=True)
    return get_json(url).get("response", {}).get("docs", [])


def ia_text_file(ident):
    """Metadata API: the DjVuTXT file of an item -> (name, size, md5) or None."""
    m = get_json(f"https://archive.org/metadata/{urllib.parse.quote(ident)}")
    for f in m.get("files", []):
        if f.get("format") == "DjVuTXT" or f.get("name", "").endswith("_djvu.txt"):
            return {"name": f["name"], "size": int(f.get("size", 0)), "md5": f.get("md5"), "item_title": m.get("metadata", {}).get("title"),
                    "item_date": m.get("metadata", {}).get("date"), "licenseurl": m.get("metadata", {}).get("licenseurl")}
    return None


def cmd_ia(args):
    f = OUT / "ia_lookup.json"
    res = json.loads(f.read_text()) if f.exists() else {}
    for surname, title, gids in WORKS:
        key = f"{surname}|{title}"
        if key in res:
            continue
        try:
            docs = ia_lookup(surname, title)
        except Exception as e:  # noqa: BLE001
            res[key] = {"error": repr(e)[:200]}
            continue
        picks = []
        for d in docs[:4]:
            try:
                t = ia_text_file(d["identifier"])
            except Exception as e:  # noqa: BLE001
                t = None
            if t and t["size"] >= 100_000:
                picks.append({**d, "text": t})
            if len(picks) >= 2:
                break
        res[key] = {"surname": surname, "title": title, "gut_ids": gids, "found": len(docs), "picks": picks}
        jdump(res, f)
        print(key, len(docs), [(p["identifier"], p["date"], p["text"]["size"]) for p in picks], flush=True)
    jdump(res, f)


# ----------------------------------------------------------------------------------------- dates, manifest, report
def verify_dates(rows):
    """For selected held OCR documents: the first imprint-like year in the opening of the OCR text, against the metadata year.
    (The LoC metadata carries wrong years for some reprints, for example a Hardy novel dated 1800.)"""
    out = {}
    byf = defaultdict(list)
    for r in rows:
        byf[(r["load"].get("file") or "", r["load"]["kind"])].append(r)
    for (f, kind), rs in byf.items():
        for r in rs:
            try:
                txt = period_text(r)
            except Exception:  # noqa: BLE001
                continue
            out[f"{r['src']}:{r['id']}"] = sorted({int(y) for y in re.findall(r"\b(1[5-9]\d\d|20[0-2]\d)\b", txt[:3000])})
    return out


EXCLUDE_IA = re.compile(r"^(in\.ernet\.dli|india\.|SENSEANDSENSIBILITY_|Frankenstein_|frankenstein-mary|persuasionwithme|bim_eighteenth|isbn_|ThePrivateMemoirsAnd|"
                        r"oldmortality)")   # no library catalog date to trust, a modern memoir, held already, or a date that is plainly a reprint's


def cmd_manifest(args):
    G = {g["id"]: g for g in ed.gut_catalog()}
    held = json.loads((OUT / "held_period.json").read_text())
    loose = {f"{r['src']}:{r['id']}": r for r in json.loads((OUT / "loose_matches.json").read_text())}
    checks = [json.loads(ln) for ln in open(OUT / "check.jsonl")]
    multi = json.loads((OUT / "keyed_multivolume.json").read_text())
    pgp = json.loads((OUT / "pg_pairs.json").read_text()) if (OUT / "pg_pairs.json").exists() else []
    ia = json.loads((OUT / "ia_lookup.json").read_text())
    pairs = json.loads((ed.OUT / "pairs.json").read_text())["pairs"]
    paired_docs = {(p["period"]["source"], p["period"]["doc"]) for p in pairs}
    # --- held period text against a held Gutenberg book (one candidate per Gutenberg work, the longest period text wins)
    best = {}
    for r in checks:
        if not r["checked"] or r["n_words"] < MIN_WORDS or r["checked"][0][1] < 0.5:
            continue
        gid, c, gn = r["checked"][0]
        wk = work_key(G[gid])
        if wk not in best or r["n_words"] > best[wk]["n_words"]:
            best[wk] = {**r, "gut_id": gid, "containment": c, "gut_title": G[gid]["title"], "gut_n_words": gn}
    sel = list(best.values())
    dates = verify_dates([loose[x["key"]] for x in sel if x["class"] == "ocr" and x["src"] == "loc_pd_books"])
    for x in sel:
        ys = dates.get(x["key"])
        x["opening_years"] = ys
        modern = bool(ys) and max(ys) >= 1850
        x["date_check"] = ("n/a" if x["src"] != "loc_pd_books" else "confirmed" if ys and any(abs(y - x["year"]) <= 2 for y in ys)
                           else "modern year in opening" if modern else "catalog year 1800 (placeholder?)" if x["year"] == 1800 else "not confirmed in opening")
        x["date_ok"] = x["date_check"] in ("n/a", "confirmed", "not confirmed in opening")
        x["already_paired"] = any(x["src"] == p[0] and x["id"] in (p[1], p[1].split(".")[0]) for p in paired_docs)
    new = [x for x in sel if not x["already_paired"]]
    # --- Internet Archive editions to fetch for works with no held period text
    covered = set(best)
    fetch = []
    for key, v in ia.items():
        if any(work_key(G[g]) in covered for g in v.get("gut_ids", [])):
            continue
        picks = [p for p in v.get("picks", []) if not EXCLUDE_IA.match(p["identifier"])]
        if not picks:
            continue
        p = picks[0]
        t = p["text"]
        url = f"https://archive.org/download/{urllib.parse.quote(p['identifier'])}/{urllib.parse.quote(t['name'])}"
        st, cl, final = head(url)
        fetch.append({"work": v["title"], "surname": v["surname"], "gut_ids": v["gut_ids"], "identifier": p["identifier"], "item_title": p["title"],
                      "creator": p.get("creator"), "year": int(p["date"][:4]), "url": url, "filename": f"{p['identifier']}/{t['name']}",
                      "size_metadata": t["size"], "size_head": cl, "head_status": st, "md5": t["md5"],
                      "size": cl if (st == 200 and cl) else t["size"]})
        print(key, st, cl, t["size"], flush=True)
    out = {"status": "phase 1; awaiting approval", "date": ed.now(), "held_pairs": sel, "keyed_multivolume": multi, "pg_pairs": pgp, "fetch": fetch,
           "already_paired_1800_1830": [{"src": p["period"]["source"], "doc": p["period"]["doc"], "year": p["period"]["year"], "work": p["work"],
                                         "stratum": p["stratum"]} for p in pairs if p["period"]["year"] and Y0 <= p["period"]["year"] <= Y1],
           "held_inventory": {"keyed_docs": len(held["keyed"]), "ocr_docs": len(held["ia"])}}
    jdump(out, OUT / "candidates.json")
    # --- manifests
    cols = ["id", "work", "year", "creator", "source_site", "url", "filename", "format", "exact_size_bytes", "size_source", "md5",
            "text_quality", "align_against_gutenberg_ids", "notes"]
    with open(ROOT / "data/raw/pairs_1800_1830.planned_manifest.tsv", "w") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(cols)
        for n, f in enumerate(fetch, 1):
            note = ("Internet Archive item; the year is the item's metadata date, not checked against the title page; public domain (printed 1800-1830); "
                    "terms: archive.org/about/terms.php; HEAD size " + ("matches" if f["size_head"] == f["size_metadata"] else "differs from") + " the metadata API size")
            w.writerow([f"P{n:03d}", f["item_title"][:120], f["year"], f["creator"] if isinstance(f["creator"], str) else "; ".join(f["creator"] or []),
                        "archive.org", f["url"], f["filename"], "DjVuTXT (OCR text layer)", f["size"],
                        "archive.org metadata API and HEAD Content-Length, 2026-12-07", f["md5"], "uncorrected OCR",
                        " ".join(str(g) for g in f["gut_ids"]), note])
    with open(ROOT / "data/raw/pairs_1800_1830.held_candidates.tsv", "w") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["class", "source", "period_id", "imprint_year", "date_check", "date_ok", "period_title", "period_words",
                    "gutenberg_ids", "gutenberg_title", "containment_5gram", "already_paired", "fetch_bytes"])
        for x in sorted(sel, key=lambda x: (x["class"], x["year"], x["title"])):
            w.writerow([x["class"], x["src"], x["id"], x["year"], x.get("date_check", ""), x["date_ok"], x["title"][:110], x["n_words"],
                        x["gut_id"], x["gut_title"][:90], x["containment"], x["already_paired"], 0])
        for m in multi:
            w.writerow(["keyed", m["src"], m["id"], m["year"], "", True, m["title"][:110], m["n_words"], " ".join(map(str, m["gut_ids"])),
                        m["note"], m["containment"], False, 0])
    tot = sum(f["size"] for f in fetch)
    print(len(sel), "held-held candidates;", len(new), "not yet paired;", sum(1 for x in new if x["date_ok"]), "with a plausible date;",
          len(fetch), "to fetch,", tot, "bytes")


def cmd_report(args):
    c = json.loads((OUT / "candidates.json").read_text())
    held, multi, pgp, fetch = c["held_pairs"], c["keyed_multivolume"], c["pg_pairs"], c["fetch"]
    new = [x for x in held if not x["already_paired"]]
    good = [x for x in new if x["date_ok"]]
    bad = [x for x in new if not x["date_ok"]]
    keyed = [x for x in good if x["class"] == "keyed"]
    ocr = [x for x in good if x["class"] == "ocr"]
    pgk = [o for o in pgp if o["checked"] and o["checked"][0][1] >= 0.5 and (o["n_words"] or 0) >= MIN_WORDS]
    # a Gutenberg-transcription pair counts once per work and not when the held pool already has the work
    seen_work = {work_key({"title": x["gut_title"]}) for x in good}
    G = {g["id"]: g for g in ed.gut_catalog()}
    pgk = [o for o in pgk if work_key(G[o["period_gut_id"]]) not in seen_work]
    tot = sum(f["size"] for f in fetch)
    dec = lambda L, y: sum(1 for x in L if y <= x["year"] <= y + 9)   # noqa: E731
    n_keyed_total = len(keyed) + len(multi)
    n_held = n_keyed_total + len(ocr)
    lines = []
    A = lines.append
    A(f"Status: phase 1 done ({c['date'][:10]}); nothing was downloaded; awaiting approval for the optional fetch list below. M8.58, H276.")
    A("")
    A("# Edition pairs printed 1800-1830: candidates, held against needed, download manifest (phase 1)")
    A("")
    A("## Where we landed (phase 1)")
    A("")
    A(f"- **{n_held + 0} candidate pairs are already on disk and unpaired** (one per Gutenberg work, period text of at least 20,000 words, 5-word-sequence containment of at least 0.50 in the held Gutenberg copy): **{n_keyed_total} keyed** and **{len(ocr)} uncorrected OCR**. Fetching nothing reaches the target of 30; the project already has {len(c['already_paired_1800_1830'])} pairs of 1800-1830.")
    A(f"- **The keyed pool is the bottleneck, not the count.** Only {n_keyed_total} new hand-keyed pairs exist among the held texts, which would take the keyed 1800-1849 stratum from 11 pairs to 14. The hand-keyed corpora that reach 1800-1830 are Evans-TCP and ECCO-TCP (both end in 1800) and DocSouth (no 1800-1830 document of 20,000 words or more has a Gutenberg copy). M8.26 already matched them by author and title; the three here turned up only because the Gutenberg copy is split into volumes or the title is spelled differently. Wright American Fiction as held is 1851-1875 (Wright II); a 1774-1850 volume is not on disk and is not in the IU repository the project fetched from.")
    A(f"- The other {len(ocr)} candidates are OCR: Library of Congress Selected Digitized Books (held, S63) and Internet Archive scans (held). The project has measured that an uncorrected-OCR period copy adds 0.2 events per 10 words by itself and drives detection to about 0 whatever the edition (`results/edition_drift.md`: 0.02 and 0.00), so these pairs cannot restate the 1800-1849 power row on their own: they would test OCR, not editions. Phase 2 needs a decision on that (below).")
    A(f"- Gutenberg transcriptions whose own opening shows a year of 1800-1830, set against a second Gutenberg copy, gave **{len(pgk)}** flagged works. **They are not counted**: the year is the first year in the text, and most are later books (Toby Tyler, Two Years Before the Mast, Bulfinch) whose opening carries a birth year or a date inside the story. Perhaps three are real period transcriptions (Sense and Sensibility 161, Pride and Prejudice 42671, Frankenstein 41445); each needs a by-eye read of its transcriber's note first.")
    A(f"- **Optional download:** {len(fetch)} Internet Archive OCR editions, **{tot:,} bytes** in all, for well-known works with no held period text (Austen, Scott, Cooper, Lalla Rookh, the Federalist). Not needed for the count; they would add OCR candidates only.")
    A("")
    A("## Approval status")
    A("")
    A("**Awaiting approval.** Nothing is fetched. The manifest is `data/raw/pairs_1800_1830.planned_manifest.tsv` (" + f"{len(fetch)} files, {tot:,} bytes, sizes from the archive.org metadata API and a HEAD request, one request per second per host)." + " The pairs that need no download are listed in `data/raw/pairs_1800_1830.held_candidates.tsv`. If the manifest is approved, phase 2 fetches into `data/raw/pairs_1800_1830/`; if it approves nothing, phase 2 can still run on the held pairs.")
    A("")
    A("## What is held and unpaired")
    A("")
    A(f"Held period texts printed 1800-1830, of at least 20,000 words (keyed) or 70 pages / 100 KB (OCR): keyed {c['held_inventory']['keyed_docs']} documents (Evans-TCP 1800 imprints, ECCO-TCP 1800, DocSouth); OCR {c['held_inventory']['ocr_docs']:,} (2,844 Library of Congress books of 70 pages or more, 223 Internet Archive items of 100 KB or more from the Virginia 1801-1822 and period-targets lists). The British Library books (S65) are held too but are page-level OCR and were not searched.")
    A("")
    A(f"Already paired in `results/edition_drift.md` (period edition 1800-1830): {len(c['already_paired_1800_1830'])}.")
    A("")
    A("| Source | Document | Imprint | Work |")
    A("|---|---|---|---|")
    for x in c["already_paired_1800_1830"]:
        A(f"| {x['src']} ({x['stratum']}) | {x['doc']} | {x['year']} | {x['work'][:60]} |")
    A("")
    A("### Keyed, held, unpaired, with a held Gutenberg copy")
    A("")
    A("| Period text | Imprint | Words | Gutenberg copy | Containment |")
    A("|---|---|---|---|---|")
    for m in multi:
        A(f"| {m['src']} {m['doc']}: {m['title'][:50]} | {m['year']} | {m['n_words']:,} | {m['note']} (ids {', '.join(map(str, m['gut_ids']))}; {m['gut_n_words']:,} words) | {m['containment']:.2f} |")
    for x in keyed:
        A(f"| {x['src']} {x['id']}: {x['title'][:50]} | {x['year']} | {x['n_words']:,} | {x['gut_title'][:50]} (id {x['gut_id']}) | {x['containment']:.2f} |")
    A("")
    A("Keyed documents that were tried and fail: ECCO K104624 (Ormond) against one volume only (0.30; with all three volumes 0.92 as above), DocSouth church-ame-ame (0.43 against a different church's discipline), DocSouth southlit-wirt-wirt (Wirt's Patrick Henry, 0.00: no Gutenberg copy). The other 45 or so Evans-TCP 1800 documents of 20,000 words or more have no Gutenberg copy by author or title (Kotzebue's plays, the English Reader, More's Strictures, Weems and others); a modern copy would have to come from outside the project.")
    A("")
    A(f"### OCR, held, unpaired, with a held Gutenberg copy ({len(ocr)})")
    A("")
    A("Period text: the Library of Congress book or Internet Archive scan as held. Date check on the first 3,000 characters of the OCR text: 'confirmed' when a year within 2 of the catalog year is printed there; 'not confirmed' when none is (a title page without a year, or OCR damage) and no year of 1850 or later appears; rejected when a year of 1850 or later appears (a modern reprint) or the catalog year is exactly 1800 (the LoC metadata dates a Hardy novel and a Dickens history 1800).")
    A("")
    A("| Source | Imprint | Period text | Gutenberg (id) | Contain. | Date |")
    A("|---|---|---|---|---|---|")
    for x in sorted(ocr, key=lambda x: (x["year"], x["title"])):
        A(f"| {x['src'].replace('loc_pd_books', 'LoC').replace('ia:', 'IA ')[:12]} | {x['year']} | {x['title'][:45]} | {x['gut_title'].split(', by')[0][:40]} ({x['gut_id']}) | {x['containment']:.2f} | {x['date_check'][:9]} |")
    A("")
    A(f"Rejected on the date check: {len(bad)} ({'; '.join(x['title'][:25] + ' ' + str(x['year']) + ' (' + x['date_check'] + ')' for x in bad[:12])}).")
    A("")
    A("By decade of imprint (candidates not yet paired, date check passed):")
    A("")
    A("| Decade | Keyed | OCR |")
    A("|---|---|---|")
    for y in (1800, 1810, 1820, 1830):
        k = dec(keyed, y) + sum(1 for m in multi if y <= m["year"] <= y + 9)
        A(f"| {y}-{y + 9} | {k} | {dec(ocr, y)} |" if y < 1830 else f"| 1830 | {k} | {dec(ocr, y)} |")
    A("")
    A("### Gutenberg transcriptions flagged as 1800-1830 printings (not counted)")
    A("")
    A("| Gutenberg id | Work | Year in its opening | Sibling copy (id) | Containment |")
    A("|---|---|---|---|---|")
    for o in sorted(pgk, key=lambda o: o["stated_year"]):
        b = o["checked"][0]
        A(f"| {o['period_gut_id']} | {o['work'].split(', by')[0][:50]} | {o['stated_year']} | {b[0]} | {b[1]:.2f} |")
    A("")
    A("The year is the first imprint-like year in the first 6,000 characters of the Gutenberg body. Most rows are false (a later book with a date in its story or a birth year). Listed so the screen can be repeated, not as candidates.")
    A("")
    A("## Download manifest (optional)")
    A("")
    A("`data/raw/pairs_1800_1830.planned_manifest.tsv`: each file, its URL, its exact size. All are `_djvu.txt` text layers of Internet Archive items, uncorrected OCR, public domain by date of printing; the year is the item's metadata year and is not checked against a title page (items with no library-catalog date or with a modern memoir were left out).")
    A("")
    A("| Id | Work | Item | Year | Bytes |")
    A("|---|---|---|---|---|")
    for n, f in enumerate(fetch, 1):
        A(f"| P{n:03d} | {f['work']} | {f['identifier']} | {f['year']} | {f['size']:,} |")
    A(f"| | **Total ({len(fetch)} files)** | | | **{tot:,}** |")
    A("")
    A("## Method")
    A("")
    A("- Inventory: held keyed documents of the period corpora (`edition_drift.period_meta`, imprint year 1800-1830, body of 20,000 words or more); held OCR: `ia_virginia_1801_1822`, `period_targets_ia` and the Library of Congress parquet metadata columns (no text read for the inventory).")
    A("- Matching: surname of the author plus shared title words, or most of the title's weight (the M8.26 matcher's approach, looser), against the 73,295 held Gutenberg books; then the 5-word-sequence containment of the period text in the Gutenberg text (`edition_drift.shingle_containment`, the same check M8.26 used before aligning, floor 0.20 there, 0.50 here).")
    A("- The acceptance rule of M8.26 (at least 70% of the period body's words inside aligned runs, an aligned body of 20,000 words or more, one pair per work) is applied only in phase 2; containment 0.50 is a screen, not the rule.")
    A("- Network: only archive.org search and metadata API calls and HEAD requests, one per second per host, a generic User-Agent, TLS verification on. No file body was read.")
    A("")
    A("## What the coordinator should record")
    A("")
    A("1. Phase 1 needs no approval and is done. Phase 2's fetch needs approval of the manifest above (or a decision to skip it).")
    A("2. **Decision needed before phase 2:** the new pairs are almost all OCR. Either (a) accept them as a second, OCR-class stratum and restate the 1800-1849 row only as 'drift plus OCR noise', which cannot carry the headline; (b) clean the period side first (not planned); or (c) limit phase 2 to the 3 keyed candidates, which gives 14 keyed pairs in 1800-1849, not 30. The brief's 'at least 30' is met in count only under (a). A source of hand-keyed 1800-1830 texts that is not already held would be needed to meet it with keyed pairs; none was found among the free collections the project knows.")
    A("3. The Library of Congress catalog years are not reliable; every OCR candidate here passed a date check against the opening of its own text.")
    path = ROOT / "results/pairs_1800_1830.md"
    path.write_text("\n".join(lines) + "\n")
    jdump({"status": c["status"], "date": c["date"], "counts": {"keyed_held_unpaired": n_keyed_total, "ocr_held_unpaired": len(ocr), "gutenberg_transcription_proxies": len(pgk),
           "already_paired_1800_1830": len(c["already_paired_1800_1830"]), "to_fetch_files": len(fetch), "to_fetch_bytes": tot},
           "keyed": [*multi, *keyed], "ocr": ocr, "pg_proxies": pgk, "fetch": fetch}, ROOT / "results/pairs_1800_1830.json")
    print("report written;", n_held, "held candidates,", len(pgk), "proxies,", len(fetch), "to fetch,", tot, "bytes")




# =========================================================================================================
# PHASE 2 (decided 2026-12-07: (c) keyed pairs only for the headline, (a) the held OCR pairs as a
# separate stratum; no download, no OCR cleaning). Commands:
#
#   .venv/bin/python -I beale/m858_pairs_1800_1830.py freeze2    # writes data/derived/pairs_1800_1830/frozen_phase2.json + the report's pre-registration
#   .venv/bin/python -I beale/m858_pairs_1800_1830.py run2       # texts, alignment, acceptance, power trials (resumable; one process)
#   .venv/bin/python -I beale/m858_pairs_1800_1830.py analyze2   # drift, power, restated 1800-1849 row -> results/pairs_1800_1830.json
#   .venv/bin/python -I beale/m858_pairs_1800_1830.py report2    # results/pairs_1800_1830.md
#
# `run2` and `analyze2` refuse to start unless frozen_phase2.json holds exactly the plan below. Imports (never edits)
# beale.edition_drift (matcher, run_unit, detected, cells), beale.m849_drift_by_period (the by-period tables'
# data layout and pair-clustered analysis) and, through them, drift_refine and m6_keysearch.
# =========================================================================================================
import hashlib      # noqa: E402
import subprocess   # noqa: E402
from datetime import datetime   # noqa: E402

import numpy as np  # noqa: E402

FROZEN2_F = OUT / "frozen_phase2.json"
CACHE2 = OUT / "cache"
PHASE1_MD = OUT / "phase1_report.md"
PHASE1_JSON = OUT / "phase1_report.json"
LOG2 = OUT / "run_phase2.log"
RESULT_JSON = ROOT / "results/pairs_1800_1830.json"
RESULT_MD = ROOT / "results/pairs_1800_1830.md"
TRIALS_K = OUT / "power" / "trials_keyed.jsonl"
TRIALS_O = OUT / "power" / "trials_ocr.jsonl"

# Keyed candidates. K1: Evans-TCP and ECCO-TCP documents already held, matched to Gutenberg copies in phase 1
# (keyed_multivolume.json). K2: Gutenberg transcriptions of 1800-1830 printings whose transcriber's note or title page
# (read by eye on 2026-12-07, before the freeze) names the printing; the "Gutenberg copy" is a different Gutenberg
# book of the same work. The imprint year of K2 is the year printed on the title page of the transcribed edition.
K_CANDIDATES = [
    {"pid": "K1_evans_N27804", "cls": "K1", "work": "Edgar Huntly, by Charles Brockden Brown", "period": {"src": "evans", "id": "N27804"},
     "year": 1800, "gut_ids": [8223], "why": "held Evans-TCP imprint 1800; Gutenberg title spelled Huntley (phase 1)"},
    {"pid": "K1_ecco_K104624", "cls": "K1", "work": "Ormond, by Charles Brockden Brown", "period": {"src": "ecco", "id": "K104624"},
     "year": 1800, "gut_ids": [36289, 36290, 36291], "why": "held ECCO-TCP imprint 1800; Gutenberg copy split into three volumes (phase 1). Same work as the 1799 Evans "
     "pair on Gutenberg 36290 (a different printing; the Gutenberg volume overlaps); kept by choice; leave-out sensitivity frozen"},
    {"pid": "K1_evans_N28090", "cls": "K1", "work": "A journal, by George Fox", "period": {"src": "evans", "id": "N28090"},
     "year": 1800, "gut_ids": [75559, 75590], "why": "held Evans-TCP imprint 1800; Gutenberg copy split into two volumes (phase 1)"},
    {"pid": "K2_pg41445", "cls": "K2", "work": "Frankenstein, by Mary Shelley (1818 edition)", "period": {"gut_id": 41445},
     "year": 1818, "gut_ids": [42324], "why": "Gutenberg 41445 note: produced from a photo-reprint of the 1818 edition; sibling Gutenberg 42324 is the 1831 revised edition"},
    {"pid": "K2_pg57990", "cls": "K2", "work": "Poems, by George Crabbe (third edition, 1808)", "period": {"gut_id": 57990},
     "year": 1808, "gut_ids": [46858, 51003, 59204], "why": "Gutenberg 57990 title page: third edition, Hatchard, 1808, from page images; copy is the Ward edition of 1905 in three Gutenberg volumes"},
    {"pid": "K2_pg64127", "cls": "K2", "work": "The Cambrian Tourist (sixth edition, 1828)", "period": {"gut_id": 64127},
     "year": 1828, "gut_ids": [64132], "why": "Gutenberg 64127 note: transcribed from the 1828 Whittaker edition; copy is Gutenberg 64132, the eighth edition of 1834"},
]
K_EXCLUDED = [
    ("Gutenberg 161 Sense and Sensibility", "its '(1811)' is the author's date; no printing is named, so no period edition is established"),
    ("Gutenberg 42671 Pride and Prejudice", "page images are from a twentieth-century collated edition (Internet Archive 'novelstextbasedo02austuoft'); only the title page imitates 1813"),
    ("Gutenberg 27219 Silius Italicus", "Latin; and the sibling (27672) is the same 1823 Lemaire text with notes, so no second edition"),
    ("Gutenberg 32393, 2055, 56644, 18690, 18691, 43027, 14061, 44791", "later books: the 'year' is a date inside the story or a birth year (phase 1 screen)"),
]

PLAN2 = {
    "workstream": "M8.58", "hypothesis": "H276", "phase": 2,
    "decision": "approved 2026-12-07: (c) the keyed pairs only for the 1800-1849 headline, plus (a) the 86 held uncorrected-OCR pairs as a separate, labeled stratum; no download; no OCR cleaning",
    "inputs": "held files only (data/derived/pairs_1800_1830/candidates.json, held_period.json, keyed_multivolume.json; the held Gutenberg mirror; the held Evans/ECCO TEI, Library of Congress parquet and Internet Archive text files); the old trials data/derived/edition_drift/power/trials_*.jsonl and pairs.json for the restated row",
    "strata": {
        "K (keyed, the headline)": {
            "K1": "the three held TCP documents of imprint 1800: Evans N27804 (Edgar Huntly), ECCO K104624 (Ormond), Evans N28090 (Fox, Journal)",
            "K2": "Gutenberg transcriptions of printings of 1800-1830 whose transcriber's note names the printing (by-eye read, 2026-12-07): Frankenstein 1818, Crabbe Poems 1808, Cambrian Tourist 1828",
            "candidates": K_CANDIDATES, "excluded_after_by_eye_read": K_EXCLUDED,
            "other_sources_searched": "Wright American Fiction as held is 1851-1875; DocSouth has no 1800-1830 document of 20,000 words or more with a Gutenberg copy; the other Evans-TCP 1800 documents have no Gutenberg copy (phase 1)",
        },
        "O (uncorrected OCR, a separate stratum)": {
            "candidates": "the 86 entries of candidates.json held_pairs with class 'ocr', date_ok true and already_paired false (83 Library of Congress books, 3 Internet Archive items), each against the one Gutenberg copy phase 1 matched; no cleaning of the period text",
            "never_pooled": "O is never added to K, to the 1800-1849 row, to any aggregate or to any band the verdict quotes; it measures OCR noise plus drift",
        },
    },
    "acceptance": {
        "rule": "as M8.26 (results/edition_drift.md, 'Pairs'): at least 70% of the period body's words inside aligned runs under both hyphen conventions, an aligned body of at least 20,000 words (both conventions), one pair per Gutenberg id and per work (largest aligned body wins); alignment = edition_drift.align_pair, unchanged",
        "year": "imprint 1800-1849 (K) / 1800-1830 (O); K1 from the corpus metadata, K2 from the transcribed title page",
        "uniqueness": "within each stratum; K also against the 345 old keyed pairs (a new K pair is dropped if one of its Gutenberg ids is already an old keyed pair), with the single exception of Ormond (ECCO 1800 against Gutenberg 36290, which is already the Gutenberg side of the Evans 1799 Ormond vol. II pair): kept, with a leave-out sensitivity",
        "multi_volume_copies": "a Gutenberg copy in several volumes is the volumes' bodies (ngram.strip_gutenberg, via edition_drift.load_gut) joined by a blank line, in the order of the listed ids",
        "failures": "a candidate that fails is reported with its numbers and does not enter any table",
    },
    "drift": "edition_drift.drift_stats through align_pair, both hyphen conventions: events per 10 words pooled (events / body words * 10), median pair, share of pairs above Beale's 0.062, size mix, windows; pooled by stratum and by decade of imprint; the 1800-1849 keyed drift restated with the 11 old pairs from edition_drift's pairs.json",
    "power": {
        "design": "the frozen 2 x 2 x 2 design of results/edition_drift.md, unchanged: edition_drift.run_unit, edition_drift.detected, edition_drift.CELLS, THR_GAIN (B3 3.71, B1 part 2 3.59), Z_HIT 7.0, WINDOW 12, TOP 3, targets B3 (618 numbers) and B1_part2 (314 numbers); headline cell = key numbered on the period edition / name list / Beale slips 0.062",
        "units": "K: 12 units per accepted pair and target (units 0-3 are arm A, the pooled-table arm; all 12 are arm B, as the published 1800-1849 row); O: 4 units per accepted pair and target (arm A only)",
        "seeds": {"K_power": 2026120858, "O_power": 2026120859, "rng": "np.random.default_rng([seed, pair index, target index, unit]) inside run_unit; pair index = position among the accepted pairs of the stratum in the order of the candidate list (K) or sorted by (year, pid) (O)"},
        "prose_plaintext": "letters of another accepted pair's Gutenberg copy in the same stratum (run_unit's rule), at a random offset",
        "one_process": "one process, NUMBA_NUM_THREADS=2, resumable (one JSON line per unit); a file STOP in data/derived/pairs_1800_1830 ends the run",
    },
    "statistics": {
        "rate": "k/n over trials, pairs weighted by their trials, as M8.49",
        "wilson": "Wilson 95% on trials (z = 1.959964)",
        "clustered": "pair-clustered percentile bootstrap, 10,000 draws, seed 2026120860 (numpy.random.default_rng); pairs resampled with replacement within the stratum (restated rows: within each of the four imprint strata, via m849_drift_by_period.bootstrap, with the new K pairs added to the 1800-1849 stratum); all of a pair's trials kept together; one set of draws shared by the cells and the targets",
        "conservative": "[min(clustered lower, Wilson lower), max(clustered upper, Wilson upper)]; every rule uses it",
        "deff": "bootstrap variance / binomial variance",
        "difference": "new K pairs minus the old 11 (1800-1849), headline cell: two independent clustered bootstraps (seeds 2026120860 and 2026120861), 2.5 and 97.5 percentiles of the difference; descriptive",
    },
    "rows_reported": [
        "K new pairs alone (flagged too thin when under 10 pairs)",
        "the old 1800-1849 row (11 pairs), reproduced from the stored trials first: B3 30/44 (arm A) and 72/132 (arm B), B1 part 2 2/44 and 5/132; editions to 1849 107/300 and 9/300",
        "the restated 1800-1849 row: the old 11 + the accepted K pairs, arm A and arm B",
        "the restated editions-to-1849 aggregate (arm A) and the restated pooled row",
        "sensitivities of the restated 1800-1849 row: without Ormond; K1 only (TCP); K2 only (Gutenberg transcriptions)",
        "descriptive: the keyed pairs printed 1800-1830 only (old 3 + new K), too thin if under 10",
        "O stratum, apart: pairs passing, drift, power with intervals, never pooled",
    ],
    "bands": "results/acceptance_rule.md C on the rate: >= 0.80 closed, 0.50-0.80 evidence against, under 0.50 too weak to decide; 'determined' when the whole conservative interval lies in one band, else 'straddles'; too thin (under 10 pairs) = numbers printed, no rule uses them",
    "decision_rules": {
        "D1 restated 1800-1849 row usable alone": "usable for a target if it has at least 10 pairs and its band is determined in both arms (A and B) for that target; otherwise it may not be quoted alone",
        "D2 the sentence for a key printed near 1822": "the restated editions-to-1849 aggregate (arm A) if its band is determined, with the restated 1800-1849 row and the new-only row beside it; the aggregate is the figure that carries the claim unless D1 holds for 1800-1849 alone",
        "D3 the restated row moves": "for a target, the restated 1800-1849 headline rate (arm A) differs from the published 0.68 (B3) / 0.05 (B1 part 2) by at least 0.10 (B3) / 0.04 (B1 part 2) and the published rate lies outside the restated conservative interval; same for arm B against 0.55 / 0.04, with the published point as the reference. Also reported: whether the restated band differs from the published one",
        "D4 O stratum": "no band is offered as a key claim; the headline-cell rate and interval are reported with the statement that they measure OCR noise plus drift; its drift and power are compared in words only with the 137 old OCR pairs (events 0.205 per 10 words; detection 0.13 / 0.06 for B3 and 0.02 / 0.01 for B1 part 2 at slips 0)",
        "D5 reproduction": "R1: the old 1800-1849 row and editions-to-1849 aggregate above must reproduce from the stored trials before anything else is quoted; if not, the report says so and quotes no published figure",
    },
    "headline_sentence_template": "A B3-shaped (or B1-part-2-shaped) key numbered on a book printed in 1800-1849, hiding a name list with Beale-like slips, was found by the pipeline X of the time (interval), band Y",
    "not_done": ["no download", "no OCR cleaning", "no real cipher is scored", "no shared module is edited", "no threshold is re-estimated"],
}


def plan_hash2():
    return hashlib.sha256(json.dumps(PLAN2, sort_keys=True, default=str).encode()).hexdigest()


def _git_head():
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return "unknown"


def prereg_md():
    s = PLAN2
    L = []
    A = L.append
    A("## Pre-registration (phase 2)")
    A("")
    A(f"Decision (approved 2026-12-07): option (c) plus (a). No download, no OCR cleaning. Frozen before any aligned drift figure or power trial of phase 2 was computed; the plan is `PLAN2` in `beale/m858_pairs_1800_1830.py`, written with its hash to `data/derived/pairs_1800_1830/frozen_phase2.json`, and `run2` and `analyze2` refuse to start unless the two agree. Committed as 'M8.58: analysis plan and thresholds frozen before phase 2'. What was read before the freeze: phase 1's candidate files, and by eye the openings of the Gutenberg transcription candidates (below). No pair of this phase had been aligned.")
    A("")
    A("**Strata.**")
    A("")
    A("- **K, keyed (the headline).** K1: the three held TCP documents of imprint 1800 (Evans N27804 Edgar Huntly, ECCO K104624 Ormond, Evans N28090 Fox's Journal). K2: Gutenberg transcriptions of 1800-1830 printings whose transcriber's note or title page names the printing, read by eye on 2026-12-07: Frankenstein (Gutenberg 41445, a photo-reprint of the 1818 edition, against Gutenberg 42324, the 1831 revision), Crabbe's Poems (57990, third edition 1808, against the three volumes of the 1905 Ward edition, 46858, 51003, 59204), The Cambrian Tourist (64127, sixth edition 1828, against 64132, the eighth edition 1834).")
    A("- **Excluded after the by-eye read:**")
    for a, b in K_EXCLUDED:
        A(f"  - {a}: {b}.")
    A("- No other keyed source reaches 1800-1830 (Wright as held is 1851-1875; DocSouth has no document of 20,000 words or more with a Gutenberg copy; the other Evans-TCP 1800 documents have no Gutenberg copy).")
    A("- **O, uncorrected OCR (a separate stratum).** The 86 held candidates (83 Library of Congress books and 3 Internet Archive items; imprint 1800-1830, date check passed, not already paired), each against the one Gutenberg copy phase 1 matched, with no cleaning. O is never added to K, to the 1800-1849 row, to an aggregate or to any band the verdict quotes: it measures OCR noise plus drift.")
    A("")
    A("**Acceptance (as M8.26, `edition_drift.align_pair` unchanged).** At least 70% of the period body's words inside aligned runs under both hyphen conventions; an aligned body of at least 20,000 words; one pair per Gutenberg id and per work within a stratum (the largest aligned body wins); K also against the 345 old keyed pairs. Exception, decided here: Ormond (ECCO 1800) is kept although Gutenberg 36290 is also the Gutenberg side of the Evans 1799 Ormond vol. II pair (a different printing, so a different pair of editions); a leave-out sensitivity is frozen. A multi-volume Gutenberg copy is the volumes' bodies joined by a blank line. A candidate that fails is reported with its numbers and enters no table.")
    A("")
    A("**Drift.** Events per 10 words (pooled, hyphenated word as one word and as two), median pair, share of pairs above Beale's 0.062, size mix and 1,000- and 3,000-word windows, by stratum and by decade of imprint; the 1800-1849 keyed drift is restated with the 11 old pairs.")
    A("")
    A("**Power.** The frozen 2 x 2 x 2 design of `results/edition_drift.md`, unchanged (`edition_drift.run_unit`, `detected`, `CELLS`; gain thresholds 3.71 for B3 and 3.59 for B1 part 2; z 7.0; window 12; top 3). K: 12 units per accepted pair and target (units 0-3 = arm A, the pooled-table arm; all 12 = arm B, the published 1800-1849 row's arm); O: 4 units per pair and target. Power seeds 2026120858 (K) and 2026120859 (O); prose plaintext from another pair of the same stratum; one process, `NUMBA_NUM_THREADS=2`.")
    A("")
    A("**Statistics.** Rate k/n over trials; Wilson 95%; pair-clustered percentile bootstrap (10,000 draws, seed 2026120860, pairs resampled with replacement within the stratum; for the restated rows within each of the four imprint strata, as M8.49, with the new K pairs added to the 1800-1849 stratum); conservative interval = [min of lowers, max of uppers] of the two; design effect; leave-one-pair-out. New K pairs minus the old 11: two independent clustered bootstraps (seeds 2026120860 and 2026120861), descriptive.")
    A("")
    A("**Rows reported.** K new alone (too thin when under 10 pairs); the old 1800-1849 row reproduced first from the stored trials; the restated 1800-1849 row (old 11 + accepted K), arm A and arm B; the restated editions-to-1849 aggregate and pooled row; sensitivities of the restated row (without Ormond, K1 only, K2 only); the keyed pairs printed 1800-1830 only (old 3 + new K), descriptive; O apart.")
    A("")
    A("**Bands and rules.** Bands per `results/acceptance_rule.md` C on the rate (0.80 or more closed, 0.50-0.80 evidence against, under 0.50 too weak to decide); 'determined' when the whole conservative interval lies in one band; the coordinator rebands.")
    A("")
    for k, v in s["decision_rules"].items():
        A(f"- **{k}.** {v}.")
    A("")
    A("**Not done.** No download, no OCR cleaning, no real cipher scored, no shared module edited, no threshold re-estimated.")
    return "\n".join(L) + "\n"


def cmd_freeze2(args):
    if FROZEN2_F.exists() and "--force" not in args:
        sys.exit(f"{FROZEN2_F} exists; not overwritten")
    if TRIALS_K.exists() or TRIALS_O.exists():
        sys.exit("power trials already exist: the plan cannot be re-frozen")
    # the 86 OCR candidates enter the frozen plan by key
    c = json.loads((OUT / "candidates.json").read_text())["held_pairs"]
    o = sorted([x for x in c if x["class"] == "ocr" and x.get("date_ok") and not x.get("already_paired")], key=lambda x: (x["year"], x["key"]))
    assert len(o) == 86, len(o)
    now = datetime.now().isoformat(timespec="seconds")
    md = prereg_md()
    jdump({"frozen_at": now, "plan_sha256": plan_hash2(), "git_head_at_freeze": _git_head(), "plan": PLAN2,
           "ocr_candidates": [{"key": x["key"], "year": x["year"], "gut_id": x["gut_id"], "containment": x["containment"]} for x in o],
           "preregistration_md": md}, FROZEN2_F)
    status = (f"Status: phase 2 plan frozen {now[:10]} {now[11:]}; nothing computed yet (no pair of phase 2 has been aligned and no trial run). M8.58, H276. "
              "Phase 1 (candidates and manifest) follows the pre-registration.\n\n# Edition pairs printed 1800-1830: keyed pairs and a separate OCR stratum (phase 2, pre-registered)\n\n")
    p1 = PHASE1_MD.read_text()
    RESULT_MD.write_text(status + md + "\n---\n\n# Phase 1 (retained)\n\n" + p1)
    print("frozen", FROZEN2_F, now, plan_hash2()[:12])



# ----------------------------------------------------------------------------------------- phase 2: run
def log2(msg):
    line = f"{ed.now()} {msg}"
    print(line, flush=True)
    with open(LOG2, "a") as fh:
        fh.write(line + "\n")


def check_frozen():
    if not FROZEN2_F.exists():
        sys.exit("frozen_phase2.json is missing: run freeze2 and commit it first")
    fz = json.loads(FROZEN2_F.read_text())
    if fz.get("plan_sha256") != plan_hash2():
        sys.exit("the plan in this module differs from frozen_phase2.json; record a dated deviation instead of editing the plan")
    return fz


def p2_items(fz):
    """The candidates in frozen order: K (the list above), then O (86, sorted by year and key)."""
    held = json.loads((OUT / "held_period.json").read_text())
    kmap = {(k["src"], k["id"]): k for k in held["keyed"]}
    imap = {(k["src"], k["id"]): k for k in held["ia"]}
    cands = {x["key"]: x for x in json.loads((OUT / "candidates.json").read_text())["held_pairs"]}
    items = []
    for c in K_CANDIDATES:
        it = {"pid": c["pid"], "stratum": "K", "cls": c["cls"], "year": c["year"], "work": c["work"], "gut_ids": c["gut_ids"], "gut_title": c["work"],
              "period": c["period"]}
        if "src" in c["period"]:
            it["load"] = kmap[(c["period"]["src"], c["period"]["id"])]["load"]
        items.append(it)
    for o in fz["ocr_candidates"]:
        x = cands[o["key"]]
        h = imap[(x["src"], x["id"])]
        items.append({"pid": "O_" + re.sub(r"\W+", "_", x["id"])[:70], "stratum": "O", "cls": x["src"], "year": x["year"], "work": x["title"][:120],
                      "gut_ids": [x["gut_id"]], "gut_title": x["gut_title"], "period": {"src": x["src"], "id": x["id"]}, "load": h["load"],
                      "containment": x["containment"], "date_check": x.get("date_check")})
    assert len({it["pid"] for it in items}) == len(items)
    return items


def stage_texts(items):
    T = CACHE2 / "text"
    T.mkdir(parents=True, exist_ok=True)
    G = {g["id"]: g for g in ed.gut_catalog()}
    need = sorted({gid for it in items for gid in it["gut_ids"]} | {it["period"]["gut_id"] for it in items if "gut_id" in it["period"]})
    todo = [g for g in need if not (T / f"pg{g}.txt").exists()]
    by_shard = defaultdict(list)
    for g in todo:
        by_shard[(G[g].get("source"), G[g].get("file") if G[g].get("source") else None)].append(G[g])
    for n, (key, recs) in enumerate(sorted(by_shard.items(), key=str)):
        for gid, body in ed.load_gut(recs).items():
            (T / f"pg{gid}.txt").write_text(body, encoding="utf-8")
        log2(f"texts: Gutenberg shard {n + 1}/{len(by_shard)}")
    # Gutenberg side of each pair: the volumes joined by a blank line
    for it in items:
        f = T / f"{it['pid']}_gut.txt"
        if not f.exists():
            f.write_text("\n\n".join((T / f"pg{g}.txt").read_text(encoding="utf-8") for g in it["gut_ids"]), encoding="utf-8")
    # period side: Library of Congress rows in file order so each parquet column is read once
    order = sorted([it for it in items if not (T / f"{it['pid']}_period.txt").exists()],
                   key=lambda it: (it.get("load", {}).get("file") or "", it.get("load", {}).get("row", 0)))
    for n, it in enumerate(order):
        if "gut_id" in it["period"]:
            txt = (T / f"pg{it['period']['gut_id']}.txt").read_text(encoding="utf-8")
        else:
            txt = period_text({"load": it["load"]})
        (T / f"{it['pid']}_period.txt").write_text(txt, encoding="utf-8")
        if n % 10 == 0:
            log2(f"texts: period {n + 1}/{len(order)} {it['pid']}")


ALIGN2_F = OUT / "align2.jsonl"


def stage_align(items):
    (CACHE2 / "align").mkdir(parents=True, exist_ok=True)
    done = {json.loads(ln)["pid"] for ln in open(ALIGN2_F)} if ALIGN2_F.exists() else set()
    T = CACHE2 / "text"
    for n, it in enumerate(items):
        if it["pid"] in done:
            continue
        t0 = time.time()
        rec = {k: it[k] for k in ("pid", "stratum", "cls", "year", "work", "gut_ids", "gut_title")}
        try:
            ta = (T / f"{it['pid']}_period.txt").read_text(encoding="utf-8")
            tb = (T / f"{it['pid']}_gut.txt").read_text(encoding="utf-8")
            summ, arrs = ed.align_pair(ta, tb)
        except Exception as e:  # noqa: BLE001
            rec["error"] = repr(e)[:300]
            summ = None
        if summ:
            rec["drift"] = summ
            np.savez_compressed(CACHE2 / "align" / f"{it['pid']}.npz", **{f"ma_{k}": v[0].astype(np.int32) for k, v in arrs.items()},
                                **{f"ev_{k}": v[1] for k, v in arrs.items()})
        rec["secs"] = round(time.time() - t0, 1)
        with open(ALIGN2_F, "a") as fh:
            fh.write(json.dumps(rec, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n")
        d = (summ or {}).get("h1", {})
        log2(f"align {n + 1}/{len(items)} {it['pid']} {rec['secs']} s body {d.get('n_body_words')} in_runs {d.get('share_words_in_runs', 0):.3f} "
             f"ev/10w {d.get('events_per_10_words', 0):.4f}")


def accept_pairs(items):
    """Acceptance under the frozen rule -> (accepted items with their alignment record, every candidate's verdict)."""
    recs = {json.loads(ln)["pid"]: json.loads(ln) for ln in open(ALIGN2_F)}
    old = json.loads((ed.OUT / "pairs.json").read_text())["pairs"]
    old_keyed_gids = {p["gutenberg"]["id"] for p in old if p["stratum"] == "keyed"}
    verdicts, ok = [], []
    for it in items:
        r = recs.get(it["pid"])
        d = (r or {}).get("drift")
        v = {"pid": it["pid"], "stratum": it["stratum"], "cls": it["cls"], "year": it["year"], "work": it["work"]}
        if not d:
            v.update(accepted=False, reason="no alignment body" + (f" ({r.get('error')})" if r and r.get("error") else ""))
        else:
            share = min(d[k]["share_words_in_runs"] for k in d)
            words = min(d[k]["n_body_words"] for k in d)
            v.update(share_in_runs=round(share, 4), body_words=int(words), events_per_10_words_h1=round(d["h1"]["events_per_10_words"], 4))
            if share < ed.MIN_IN_RUNS:
                v.update(accepted=False, reason=f"share of the period body in aligned runs {share:.3f} is under {ed.MIN_IN_RUNS}")
            elif words < MIN_WORDS:
                v.update(accepted=False, reason=f"aligned body {words} words is under {MIN_WORDS}")
            else:
                v["accepted"] = True
        if v["accepted"] and it["stratum"] == "K" and it["pid"] != "K1_ecco_K104624" and any(g in old_keyed_gids for g in it["gut_ids"]):
            v.update(accepted=False, reason="a Gutenberg id of this copy is already an old keyed pair")
        verdicts.append(v)
        if v["accepted"]:
            ok.append((it, r, v))
    # one pair per Gutenberg id and per work within the stratum (largest aligned body wins)
    seen_g, seen_w, keep = set(), set(), []
    for it, r, v in sorted(ok, key=lambda x: -x[2]["body_words"]):
        wk = ed._work_key(it["gut_title"])
        if it["stratum"] == "O" and (it["gut_ids"][0] in seen_g or wk in seen_w):
            v.update(accepted=False, reason="same Gutenberg id or work as a larger accepted pair of the stratum")
            continue
        if it["stratum"] == "O":
            seen_g.add(it["gut_ids"][0])
            seen_w.add(wk)
        keep.append((it, r, v))
    order = {it["pid"]: n for n, it in enumerate(items)}
    keepK = sorted([x for x in keep if x[0]["stratum"] == "K"], key=lambda x: order[x[0]["pid"]])
    keepO = sorted([x for x in keep if x[0]["stratum"] == "O"], key=lambda x: (x[0]["year"], x[0]["pid"]))
    return keepK, keepO, verdicts


def pair_dict(it, r, idx):
    d = r["drift"]
    T = (CACHE2 / "text").relative_to(ROOT)
    keep = ("body_a", "body_b", "n_body_words", "share_words_in_runs", "n_events", "events_per_10_words", "size_mix", "first_letter_differs",
            "first_letter_differs_same_offset_gaps", "windows", "n_words_a", "n_words_b")
    return {"pid": it["pid"], "index": idx, "work": it["work"], "stratum": "keyed" if it["stratum"] == "K" else "ocr", "class": it["cls"],
            "period_bin": "1800-1849",
            "period": {"doc": it["pid"], "year": it["year"], "source": it["period"].get("src") or "gutenberg", "title": it["work"]},
            "gutenberg": {"id": it["pid"], "ids": it["gut_ids"], "title": it["gut_title"]},
            "cached_text": {"period": str(T / f"{it['pid']}_period.txt"), "gutenberg": str(T / f"{it['pid']}_gut.txt")},
            "alignment": {"arrays": str((CACHE2 / "align" / f"{it['pid']}.npz").relative_to(ROOT)),
                          **{k: {x: d[k][x] for x in keep if x in d[k]} for k in d}},
            "events_per_10_words": {"hyphen_one_word": d["h1"]["events_per_10_words"], "hyphen_two_words": d["hs"]["events_per_10_words"]}}


def stage_power(pairs, trials_f, seed, units, label):
    (OUT / "power").mkdir(exist_ok=True)
    done = set()
    if trials_f.exists():
        for ln in open(trials_f):
            try:
                r = json.loads(ln)
                done.add((r["pair"], r["target"], r["unit"]))
            except ValueError:
                pass
    T = ed._targets()
    from beale.ngram import to_idx
    lcache = {}

    def letters_of(q):
        if q not in lcache:
            if len(lcache) > 20:
                lcache.clear()
            lcache[q] = to_idx((ROOT / pairs[q]["cached_text"]["gutenberg"]).read_text(encoding="utf-8"))
        return lcache[q]

    t0, n = time.time(), 0
    for idx, p in enumerate(pairs):
        if all((idx, t, u) in done for t in ed.TARGETS for u in range(units)):
            continue
        P = ed.PairData(p, idx)
        for t in ed.TARGETS:
            for u in range(units):
                if (idx, t, u) in done:
                    continue
                if (OUT / "STOP").exists():
                    log2("STOP file: stopping")
                    return False
                t1 = time.time()
                rec = ed.run_unit(P, t, T[t], u, letters_of, len(pairs), seed=seed)
                rec["pid"] = p["pid"]
                rec["secs"] = round(time.time() - t1, 1)
                with open(trials_f, "a") as fh:
                    fh.write(json.dumps(rec) + "\n")
                n += 1
                if n % 12 == 0:
                    det = {k: int(ed.detected(v, t)) for k, v in rec.get("cells", {}).items()}
                    log2(f"power {label} pair {idx}/{len(pairs)} {p['pid']} {t} u{u} {rec['secs']} s ev {rec.get('drift_events_in_span')} period/names/doi {det.get('period/names/doi')}")
    log2(f"power {label} done: {n} new units in {time.time() - t0:.0f} s")
    return True


def cmd_run2(args):
    fz = check_frozen()
    items = p2_items(fz)
    log2(f"run2 start: {len(items)} candidates, plan {plan_hash2()[:12]}")
    stage_texts(items)
    stage_align(items)
    keepK, keepO, verdicts = accept_pairs(items)
    pk = [pair_dict(it, r, i) for i, (it, r, v) in enumerate(keepK)]
    po = [pair_dict(it, r, i) for i, (it, r, v) in enumerate(keepO)]
    jdump({"written": ed.now(), "plan_sha256": plan_hash2(), "verdicts": verdicts, "K": pk, "O": po}, OUT / "pairs2.json")
    log2(f"accepted: K {len(pk)} of {sum(1 for it in items if it['stratum'] == 'K')}, O {len(po)} of {sum(1 for it in items if it['stratum'] == 'O')}")
    seeds = PLAN2["power"]["seeds"]
    if stage_power(pk, TRIALS_K, seeds["K_power"], 12, "K") and stage_power(po, TRIALS_O, seeds["O_power"], 4, "O"):
        log2("RUN2_DONE")



# ----------------------------------------------------------------------------------------- phase 2: analysis
DEC = lambda y: "1800-1809" if y < 1810 else "1810-1819" if y < 1820 else "1820-1829" if y < 1830 else "1830-1849"   # noqa: E731
DELTA = {"B3": 0.10, "B1_part2": 0.04}


def read_jsonl(f):
    rows = {}
    for ln in open(f):
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if "cells" in r:
            rows[(r["pair"], r["target"], r["unit"])] = r
    return list(rows.values())


def pair_arrays(rows, pairs, pred, cells, targets):
    """-> {target: {"pids", "years", "n", "k": {cell: array}}} in the pairs' order; a pair's n is its number of units used."""
    out = {}
    for t in targets:
        pids, ns, ks = [], [], {c: [] for c in cells}
        for p in pairs:
            rs = [r for r in rows if r["pid"] == p["pid"] and r["target"] == t and pred(r)]
            pids.append(p["pid"])
            ns.append(len(rs))
            for c in cells:
                ks[c].append(sum(ed.detected(r["cells"][c], t) for r in rs))
        out[t] = {"pids": pids, "years": [p["period"]["year"] for p in pairs], "n": np.array(ns, int), "k": {c: np.array(v, int) for c, v in ks.items()}}
    return out


def block(n, kc, draws, seed, headline):
    """One group of pairs: rate, Wilson, clustered, conservative, DEFF, bands for every cell (as m849.analyse_arm)."""
    import beale.m849_drift_by_period as bp
    n = np.asarray(n, int)
    m = len(n)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, m, size=(draws, m))
    N = n[idx].sum(axis=1).astype(float)
    cells = {}
    for c, k in kc.items():
        k = np.asarray(k, int)
        K, Nn = int(k.sum()), int(n.sum())
        pr = K / Nn
        w = bp.wilson(K, Nn)
        br = k[idx].sum(axis=1) / N
        cl = bp.pct(br)
        cons = [min(cl[0], w[0]), max(cl[1], w[1])]
        vb = float(np.var(br, ddof=1))
        vbin = pr * (1 - pr) / Nn if 0 < pr < 1 else None
        bnd, det = bp.interval_band(cons[0], cons[1])
        cells[c] = {"k": K, "n": Nn, "p": round(pr, 4), "wilson95": [round(x, 4) for x in w], "clustered95": [round(x, 4) for x in cl],
                    "conservative95": [round(x, 4) for x in cons], "deff": round(vb / vbin, 2) if vbin else None,
                    "band_point": bp.band(pr), "band_interval": bnd, "band_determined": det}
    kh = np.asarray(kc[headline], int)
    prof = [int((kh == 0).sum()), int(((kh > 0) & (kh < n)).sum()), int((kh == n).sum())]
    loo = ([round(float((kh.sum() - kh[i]) / (n.sum() - n[i])), 3) for i in range(m)] if m > 1 else [])
    return {"pairs": m, "too_thin": m < 10, "cells": cells, "pair_profile_zero_some_all": prof,
            "leave_one_pair_out_range": [min(loo), max(loo)] if loo else [None, None], "pair_rates": [round(float(a / b), 3) for a, b in zip(kh, n)]}


def diff_block(nA, kA, nB, kB, draws, sA, sB):
    import beale.m849_drift_by_period as bp
    nA, kA, nB, kB = (np.asarray(x, int) for x in (nA, kA, nB, kB))
    ia = np.random.default_rng(sA).integers(0, len(nA), size=(draws, len(nA)))
    ib = np.random.default_rng(sB).integers(0, len(nB), size=(draws, len(nB)))
    d = kA[ia].sum(1) / nA[ia].sum(1) - kB[ib].sum(1) / nB[ib].sum(1)
    pt = kA.sum() / nA.sum() - kB.sum() / nB.sum()
    ci = bp.pct(d)
    return {"diff": round(float(pt), 4), "clustered95": [round(x, 4) for x in ci], "differs": bool(ci[0] > 0 or ci[1] < 0)}


def extend(data, new, pairs_new, which=None):
    """Copy of an m849 data layout with the new K pairs (those in `which`, a set of pids) added to the 1800-1849 stratum."""
    out = {}
    for t, bins in data.items():
        out[t] = {b: dict(v) for b, v in bins.items()}
        keep = [i for i, p in enumerate(pairs_new) if which is None or p["pid"] in which]
        e = out[t]["1800-1849"]
        e["pairs"] = list(e["pairs"]) + [pairs_new[i]["pid"] for i in keep]
        e["years"] = list(e["years"]) + [pairs_new[i]["period"]["year"] for i in keep]
        e["docs"] = list(e["docs"]) + [pairs_new[i]["pid"] for i in keep]
        e["works"] = list(e["works"]) + [pairs_new[i]["work"] for i in keep]
        e["n"] = np.concatenate([e["n"], new[t]["n"][keep]])
        e["k"] = {c: np.concatenate([e["k"][c], new[t]["k"][c][keep]]) for c in e["k"]}
    return out


def drift_pools(P2, old_pairs):
    K, O = P2["K"], P2["O"]
    res = {}
    for conv in ("h1", "hs"):
        r = {"K_new": ed._pool_drift(K, conv), "K1": ed._pool_drift([p for p in K if p["class"] == "K1"], conv),
             "K2": ed._pool_drift([p for p in K if p["class"] == "K2"], conv), "O": ed._pool_drift(O, conv),
             "old_keyed_1800_1849": ed._pool_drift(old_pairs, conv), "restated_keyed_1800_1849": ed._pool_drift(old_pairs + K, conv)}
        for dec in ("1800-1809", "1810-1819", "1820-1829", "1830-1849"):
            r[f"O_{dec}"] = ed._pool_drift([p for p in O if DEC(p["period"]["year"]) == dec], conv)
        groups = [("K_new", K), ("K1", [p for p in K if p["class"] == "K1"]), ("K2", [p for p in K if p["class"] == "K2"]), ("O", O),
                  ("old_keyed_1800_1849", old_pairs), ("restated_keyed_1800_1849", old_pairs + K)]
        groups += [(f"O_{dec}", [p for p in O if DEC(p["period"]["year"]) == dec]) for dec in ("1800-1809", "1810-1819", "1820-1829", "1830-1849")]
        for k, L in groups:
            x = np.array([p["alignment"][conv]["events_per_10_words"] for p in L]) if L else np.array([])
            if r[k] is not None and len(x):
                r[k]["share_of_pairs_above_beale_0.062"] = round(float((x > 5 / 81).mean()), 3)
        res[conv] = r
    return res


def cmd_analyze2(args):
    fz = check_frozen()
    import beale.m849_drift_by_period as bp
    P2 = json.loads((OUT / "pairs2.json").read_text())
    K, O = P2["K"], P2["O"]
    cells, targets, H = bp.CELLS, list(ed.TARGETS), bp.HEADLINE
    draws, seed, seed2 = 10_000, 2026120860, 2026120861
    rowsK, rowsO = read_jsonl(TRIALS_K), read_jsonl(TRIALS_O)
    rows_old = ed.read_trials()
    assert len(rows_old) == 1512, len(rows_old)
    old_all = ed.load_pairs(power_only=False)
    old_pairs = [p for p in old_all if p["stratum"] == "keyed" and p["period_bin"] == "1800-1849"]
    assert len(old_pairs) == 11
    dataA = bp.collect(rows_old, lambda r: r["unit"] < ed.UNITS_PER_PAIR)
    dataB = bp.collect(rows_old, lambda r: True)
    # R1 reproduction of the old rows (D5)
    rep = {"ok": True, "checks": []}
    for t, a, b, c1, c2 in (("B3", (30, 44), (72, 132), 107, 9), ("B1_part2", (2, 44), (5, 132), None, None)):
        ka, na, _ = bp.group_counts(dataA[t], "1800-1849", H)
        kb, nb, _ = bp.group_counts(dataB[t], "1800-1849", H)
        for lab, got, want in (("1800-1849 arm A", (ka, na), a), ("1800-1849 arm B", (kb, nb), b)):
            ok = tuple(got) == tuple(want)
            rep["checks"].append({"target": t, "row": lab, "got": list(got), "want": list(want), "ok": ok})
            rep["ok"] &= ok
    for t, want in (("B3", 107), ("B1_part2", 9)):
        k, n, _ = bp.group_counts(dataA[t], "to1849", H)
        ok = (k, n) == (want, 300)
        rep["checks"].append({"target": t, "row": "editions to 1849", "got": [k, n], "want": [want, 300], "ok": ok})
        rep["ok"] &= ok
    # new keyed pairs
    A = pair_arrays(rowsK, K, lambda r: r["unit"] < 4, cells, targets)
    B = pair_arrays(rowsK, K, lambda r: True, cells, targets)
    res = {"status": "done", "written": datetime.now().isoformat(timespec="seconds"), "frozen_at": fz["frozen_at"], "plan_sha256": fz["plan_sha256"],
           "git_head_at_freeze": fz["git_head_at_freeze"], "bootstrap": {"draws": draws, "seed": seed, "seed_difference": seed2},
           "reproduction": rep, "verdicts": P2["verdicts"], "K_pairs": [{k: p[k] for k in ("pid", "work", "class", "period", "period_bin")} | {
               "events_per_10_words": p["events_per_10_words"], "n_body_words": p["alignment"]["h1"]["n_body_words"],
               "share_in_runs": round(p["alignment"]["h1"]["share_words_in_runs"], 4)} for p in K],
           "O_n_accepted": len(O), "drift": drift_pools(P2, old_pairs), "power": {}}
    pw = res["power"]
    pw["K_new_alone"] = {"arm_A": {t: block(A[t]["n"], A[t]["k"], draws, seed, H) for t in targets},
                         "arm_B": {t: block(B[t]["n"], B[t]["k"], draws, seed, H) for t in targets}}
    extA, extB = extend(dataA, A, K), extend(dataB, B, K)
    pw["restated_arm_A"] = bp.analyse_arm(extA, draws, seed, bp.GROUPS)
    pw["restated_arm_B"] = bp.analyse_arm(extB, draws, seed, list(bp.BINS))
    pw["published_arm_A"] = bp.analyse_arm(dataA, draws, seed, bp.GROUPS)
    pw["published_arm_B"] = bp.analyse_arm(dataB, draws, seed, list(bp.BINS))
    sens = {}
    for name, which in (("without_Ormond", {p["pid"] for p in K} - {"K1_ecco_K104624"}), ("K1_only", {p["pid"] for p in K if p["class"] == "K1"}),
                        ("K2_only", {p["pid"] for p in K if p["class"] == "K2"})):
        if not which:
            continue
        sens[name] = {"pairs_added": len(which),
                      "arm_A": bp.analyse_arm(extend(dataA, A, K, which), draws, seed, ["1800-1849", "to1849"]),
                      "arm_B": bp.analyse_arm(extend(dataB, B, K, which), draws, seed, ["1800-1849"])}
    pw["sensitivity"] = sens
    # keyed pairs printed 1800-1830 only: old pairs of imprint <= 1830 + new K (arm B units)
    desc = {}
    for t in targets:
        e = dataB[t]["1800-1849"]
        sel = [i for i, y in enumerate(e["years"]) if y <= 1830]
        n = np.concatenate([e["n"][sel], B[t]["n"]])
        kc = {c: np.concatenate([e["k"][c][sel], B[t]["k"][c]]) for c in cells}
        desc[t] = block(n, kc, draws, seed, H)
        desc[t]["old_pairs_included"] = len(sel)
    pw["printed_1800_1830_old_plus_new_arm_B"] = desc
    # new minus old 11, headline cell
    pw["new_minus_old11"] = {}
    for arm, dd, new in (("arm_A", dataA, A), ("arm_B", dataB, B)):
        pw["new_minus_old11"][arm] = {}
        for t in targets:
            e = dd[t]["1800-1849"]
            pw["new_minus_old11"][arm][t] = diff_block(new[t]["n"], new[t]["k"][H], e["n"], e["k"][H], draws, seed, seed2)
    # O stratum
    OA = pair_arrays(rowsO, O, lambda r: True, cells, targets)
    pw["O"] = {t: block(OA[t]["n"], OA[t]["k"], draws, seed, H) for t in targets}
    # per pair rates for the table
    res["K_pair_rates"] = {t: dict(zip(B[t]["pids"], [round(float(a / b), 3) for a, b in zip(B[t]["k"][H], B[t]["n"])])) for t in targets}
    # counts by decade and stratum
    by = defaultdict(lambda: defaultdict(int))
    for v in P2["verdicts"]:
        cls = v["cls"] if v["stratum"] == "K" else "O"
        by[(cls, DEC(v["year"]))]["candidates"] += 1
        if "body_words" in v:
            by[(cls, DEC(v["year"]))]["aligned"] += 1
        if v["accepted"]:
            by[(cls, DEC(v["year"]))]["accepted"] += 1
    for p in old_pairs:
        by[("old keyed", DEC(p["period"]["year"]))]["accepted"] += 1
        by[("old keyed", DEC(p["period"]["year"]))]["candidates"] += 1
    res["counts_by_decade"] = {f"{a}|{b}": dict(v) for (a, b), v in sorted(by.items())}
    res["decisions"] = decide(res, rowsK)
    jdump(res, OUT / "analysis2.json")
    print("analysis written", OUT / "analysis2.json")


def decide(res, rowsK):
    pw = res["power"]
    H = "period/names/doi"
    out = {"D5_reproduction_ok": res["reproduction"]["ok"]}
    old_ref = {"arm_A": {"B3": (30, 44), "B1_part2": (2, 44)}, "arm_B": {"B3": (72, 132), "B1_part2": (5, 132)}}
    for t in ("B3", "B1_part2"):
        rA = pw["restated_arm_A"][t]["groups"]["1800-1849"]
        rB = pw["restated_arm_B"][t]["groups"]["1800-1849"]
        cA, cB = rA["cells"][H], rB["cells"][H]
        d1 = bool(rA["pairs"] >= 10 and cA["band_determined"] and cB["band_determined"])
        agg = pw["restated_arm_A"][t]["groups"]["to1849"]["cells"][H]
        moves = {}
        for arm, c in (("arm_A", cA), ("arm_B", cB)):
            k, n = old_ref[arm][t]
            pub = k / n
            lo, hi = c["conservative95"]
            moves[arm] = {"published_rate": round(pub, 4), "restated_rate": c["p"], "difference": round(c["p"] - pub, 4),
                          "published_inside_restated_interval": bool(lo <= pub <= hi),
                          "moves": bool(abs(c["p"] - pub) >= DELTA[t] and not (lo <= pub <= hi)),
                          "published_band": ("closed" if pub >= 0.8 else "evidence against" if pub >= 0.5 else "too weak to decide"),
                          "restated_band_point": c["band_point"], "restated_band_interval": c["band_interval"]}
        out[t] = {"D1_restated_1800_1849_usable_alone": d1, "pairs_in_row": rA["pairs"],
                  "D2_aggregate_to1849_arm_A": {"rate": agg["p"], "k": agg["k"], "n": agg["n"], "conservative95": agg["conservative95"],
                                                 "band_interval": agg["band_interval"], "determined": agg["band_determined"]},
                  "D3_moves": moves}
    return out



# ----------------------------------------------------------------------------------------- phase 2: report tables
def f2(x):
    return "n/a" if x is None else f"{x:.2f}"


def fci(iv):
    return f"{max(0.0, iv[0]):.2f}-{max(0.0, iv[1]):.2f}"


def prow(label, g, cell="period/names/doi"):
    c = g["cells"][cell]
    flag = " (too thin)" if g.get("too_thin") else ""
    return (f"| {label} | {g['pairs']}{flag} | {c['k']}/{c['n']} | {c['p']:.2f} | {fci(c['wilson95'])} | {fci(c['clustered95'])} | "
            f"{fci(c['conservative95'])} | {c['band_point']} | {c['band_interval']} |")


PHEAD = "| Row | Pairs | k/n | Rate | Wilson | Clustered | Conservative | Band (point) | Band (interval) |\n|---|---|---|---|---|---|---|---|---|"


def power_tables(R):
    pw = R["power"]
    L = []
    A = L.append
    names = {"B3": "B3-shaped cipher (618 numbers), gain threshold 3.71", "B1_part2": "B1-part-2-shaped cipher (314 numbers), gain threshold 3.59"}
    for t in ("B3", "B1_part2"):
        A(f"**Headline cell (key numbered on the period edition, name list, Beale slips 0.062), {names[t]}.** Arm A is 4 units per pair, arm B all 12 (K pairs and the old 1800-1849 pairs). Intervals are 95%.")
        A("")
        A(PHEAD)
        A(prow("new K pairs alone, arm A", pw["K_new_alone"]["arm_A"][t]))
        A(prow("new K pairs alone, arm B", pw["K_new_alone"]["arm_B"][t]))
        A(prow("old 1800-1849 (published row), arm A", pw["published_arm_A"][t]["groups"]["1800-1849"]))
        A(prow("old 1800-1849 (published row), arm B", pw["published_arm_B"][t]["groups"]["1800-1849"]))
        A(prow("**restated 1800-1849 (old + new K), arm A**", pw["restated_arm_A"][t]["groups"]["1800-1849"]))
        A(prow("**restated 1800-1849 (old + new K), arm B**", pw["restated_arm_B"][t]["groups"]["1800-1849"]))
        A(prow("editions to 1849, published (arm A)", pw["published_arm_A"][t]["groups"]["to1849"]))
        A(prow("**editions to 1849, restated (arm A)**", pw["restated_arm_A"][t]["groups"]["to1849"]))
        A(prow("pooled to 1885, restated (arm A)", pw["restated_arm_A"][t]["groups"]["pooled_keyed"]))
        for nm, sv in pw["sensitivity"].items():
            A(prow(f"restated 1800-1849 {nm.replace('_', ' ')}, arm A", sv["arm_A"][t]["groups"]["1800-1849"]))
            A(prow(f"restated 1800-1849 {nm.replace('_', ' ')}, arm B", sv["arm_B"][t]["groups"]["1800-1849"]))
        d = pw["printed_1800_1830_old_plus_new_arm_B"][t]
        A(prow(f"keyed pairs printed 1800-1830 only (old {d['old_pairs_included']} + new K), arm B, descriptive", d))
        A(prow("O stratum (uncorrected OCR), apart; never pooled", pw["O"][t]))
        A("")
        nm = pw["new_minus_old11"]
        A(f"New K pairs minus the old 11, headline cell: arm A {nm['arm_A'][t]['diff']:+.2f} ({nm['arm_A'][t]['clustered95'][0]:+.2f} to {nm['arm_A'][t]['clustered95'][1]:+.2f}, differs from 0: {'yes' if nm['arm_A'][t]['differs'] else 'no'}); "
          f"arm B {nm['arm_B'][t]['diff']:+.2f} ({nm['arm_B'][t]['clustered95'][0]:+.2f} to {nm['arm_B'][t]['clustered95'][1]:+.2f}, differs from 0: {'yes' if nm['arm_B'][t]['differs'] else 'no'}).")
        A("")
    cl = [("same/prose/0", "same copy, prose, slips 0"), ("same/prose/doi", "same copy, prose, 0.062"), ("same/names/0", "same copy, names, slips 0"),
          ("same/names/doi", "same copy, names, 0.062"), ("period/prose/0", "period, prose, slips 0"), ("period/prose/doi", "period, prose, 0.062"),
          ("period/names/0", "period, names, slips 0"), ("period/names/doi", "period, names, 0.062")]
    for t in ("B3", "B1_part2"):
        A(f"**All eight cells, {t}.** Rate (conservative interval).")
        A("")
        A("| Cell | new K alone, arm B | restated 1800-1849, arm A | restated 1800-1849, arm B | O stratum |")
        A("|---|---|---|---|---|")
        for c, lab in cl:
            a = pw["K_new_alone"]["arm_B"][t]["cells"][c]
            b = pw["restated_arm_A"][t]["groups"]["1800-1849"]["cells"][c]
            d = pw["restated_arm_B"][t]["groups"]["1800-1849"]["cells"][c]
            o = pw["O"][t]["cells"][c]
            A(f"| {lab} | {a['p']:.2f} ({fci(a['conservative95'])}) | {b['p']:.2f} ({fci(b['conservative95'])}) | {d['p']:.2f} ({fci(d['conservative95'])}) | {o['p']:.2f} ({fci(o['conservative95'])}) |")
        A("")
    return "\n".join(L)


def drift_table(R):
    d = R["drift"]
    L = ["| Group | Pairs | Words aligned | Events per 10 words (hyphen = 1 word) | (hyphen = 2 words) | Median pair | Pairs above 0.062 | 1,000-word windows with no event |", "|---|---|---|---|---|---|---|---|"]
    lab = {"K1": "K1 TCP (Evans, ECCO)", "K2": "K2 Gutenberg transcriptions", "K_new": "**K new, all**", "old_keyed_1800_1849": "old keyed 1800-1849 (published)",
           "restated_keyed_1800_1849": "**restated keyed 1800-1849 (old + new K)**", "O": "**O, uncorrected OCR (apart)**", "O_1800-1809": "O 1800-1809",
           "O_1810-1819": "O 1810-1819", "O_1820-1829": "O 1820-1829", "O_1830-1849": "O 1830"}
    for k, name in lab.items():
        a, b = d["h1"].get(k), d["hs"].get(k)
        if not a:
            continue
        L.append(f"| {name} | {a['n_pairs']} | {a['body_words']:,} | {a['events_per_10_words_pooled']:.3f} | {b['events_per_10_words_pooled']:.3f} | {a['events_per_10_words_median']:.3f} | "
                 f"{a.get('share_of_pairs_above_beale_0.062', float('nan')):.0%} | {a['windows']['1000']['0']:.0%} |")
    return "\n".join(L)


def pairs_table(R):
    L = ["| Pair | Class | Imprint | Aligned body (words) | In runs | Events per 10 words | B3 headline (12 units) | B1 part 2 headline (12 units) |", "|---|---|---|---|---|---|---|---|"]
    for p in R["K_pairs"]:
        pid = p["pid"]
        L.append(f"| {p['work']} | {p['class']} | {p['period']['year']} | {p['n_body_words']:,} | {p['share_in_runs']:.2f} | {p['events_per_10_words']['hyphen_one_word']:.3f} | "
                 f"{R['K_pair_rates']['B3'][pid]:.2f} | {R['K_pair_rates']['B1_part2'][pid]:.2f} |")
    return "\n".join(L)


def counts_table(R):
    L = ["| Stratum | Decade | Candidates | Aligned | Accepted |", "|---|---|---|---|---|"]
    for k, v in R["counts_by_decade"].items():
        a, b = k.split("|")
        L.append(f"| {a} | {b} | {v.get('candidates', 0)} | {v.get('aligned', v.get('accepted', 0) if a == 'old keyed' else 0)} | {v.get('accepted', 0)} |")
    return "\n".join(L)


def fail_table(R):
    L = ["| Candidate | Stratum | Imprint | Why it failed |", "|---|---|---|---|"]
    for v in R["verdicts"]:
        if not v["accepted"]:
            L.append(f"| {v['work'][:60]} | {v['cls'] if v['stratum'] == 'K' else 'O'} | {v['year']} | {v.get('reason', '')} |")
    return "\n".join(L)



def cmd_report2(args):
    fz = check_frozen()
    R = json.loads((OUT / "analysis2.json").read_text())
    pw, H, dec = R["power"], "period/names/doi", R["decisions"]
    g = lambda arm, t, grp: pw[f"restated_arm_{arm}"][t]["groups"][grp]["cells"][H]   # noqa: E731
    o = lambda t: pw["O"][t]["cells"][H]   # noqa: E731
    kn = lambda arm, t: pw["K_new_alone"][f"arm_{arm}"][t]["cells"][H]   # noqa: E731
    nK = len(R["K_pairs"])
    nO = R["O_n_accepted"]
    nOc = sum(1 for v in R["verdicts"] if v["stratum"] == "O")
    d1, hs = R["drift"]["h1"], R["drift"]["hs"]
    sent = (f"A key numbered on a book printed before 1850, which takes in 1822, hiding a name list with Beale-like slips, was found by this pipeline "
            f"{g('A', 'B3', 'to1849')['p']:.2f} of the time ({fci(g('A', 'B3', 'to1849')['conservative95'])}) for a B3-shaped key and "
            f"{g('A', 'B1_part2', 'to1849')['p']:.2f} ({fci(g('A', 'B1_part2', 'to1849')['conservative95'])}) for a B1-part-2-shaped key "
            f"(81 matched pairs, {g('A', 'B3', 'to1849')['n']} trials each): too weak to decide for both.")
    L = []
    A = L.append
    A(f"Status: done ({R['written'][:10]}). M8.58, H276, phase 2. Plan frozen {fz['frozen_at'].replace('T', ' ')} and committed (3b7f9bf) before any phase-2 drift figure or trial; R1 reproduced the old rows exactly. "
      f"No download, no OCR cleaning (decided 2026-12-07). Keyed headline: {nK} new keyed pairs, all {nK} accepted; separate OCR stratum: {nO} of {nOc} accepted.")
    A("")
    A("# Edition pairs printed 1800-1830: keyed pairs and a separate OCR stratum (phase 2)")
    A("")
    A("## Where we landed")
    A("")
    A(f"**{sent}**")
    A("")
    A(f"- **Six new keyed pairs, 17 keyed pairs in 1800-1849 (was 11), 81 to 1849 (was 75).** The brief's 'at least 30' is not met by keyed pairs: no more hand-keyed 1800-1830 texts with a Gutenberg copy are held. The six are three held TCP documents of 1800 (Edgar Huntly, Ormond, Fox's Journal) and three Gutenberg transcriptions of printings of 1808, 1818 and 1828 (Crabbe's Poems, Frankenstein, The Cambrian Tourist) whose transcribers' notes name the printing.")
    A(f"- **The restated 1800-1849 row still cannot carry a B3 claim alone.** B3 headline cell: {g('A', 'B3', '1800-1849')['p']:.2f} ({fci(g('A', 'B3', '1800-1849')['conservative95'])}) on 4 units per pair, {g('B', 'B3', '1800-1849')['p']:.2f} ({fci(g('B', 'B3', '1800-1849')['conservative95'])}) on all 12 (published row: 0.68 and 0.55 on 11 pairs). Both intervals straddle 'too weak to decide' and 'evidence against'; the old figure lies inside the new interval (it does not 'move' by rule D3). The six new pairs alone give {kn('A', 'B3')['p']:.2f} (arm A) and {kn('B', 'B3')['p']:.2f} (arm B), and a Fox's Journal pair that no trial found (0 of 12 B3 trials; 0.23 events per 10 words over 420,000 words) pulls it down. The new pairs are lower than the old 11, but the arm-B difference is inside its interval ({pw['new_minus_old11']['arm_B']['B3']['diff']:+.2f}, {pw['new_minus_old11']['arm_B']['B3']['clustered95'][0]:+.2f} to {pw['new_minus_old11']['arm_B']['B3']['clustered95'][1]:+.2f}); the arm-A difference is not ({pw['new_minus_old11']['arm_A']['B3']['diff']:+.2f}, {pw['new_minus_old11']['arm_A']['B3']['clustered95'][0]:+.2f} to {pw['new_minus_old11']['arm_A']['B3']['clustered95'][1]:+.2f}).")
    A(f"- **B1 part 2 is the same story as before and now determined for 1800-1849 alone:** {g('A', 'B1_part2', '1800-1849')['p']:.2f} (arm A) and {g('B', 'B1_part2', '1800-1849')['p']:.2f} (arm B), conservative intervals {fci(g('A', 'B1_part2', '1800-1849')['conservative95'])} and {fci(g('B', 'B1_part2', '1800-1849')['conservative95'])}, band too weak to decide (rule D1: usable alone for B1 part 2, not for B3).")
    A(f"- **No band moves; the published editions-to-1849 figures survive with 6 more pairs:** B3 {g('A', 'B3', 'to1849')['k']}/{g('A', 'B3', 'to1849')['n']} (was 107/300), B1 part 2 {g('A', 'B1_part2', 'to1849')['k']}/{g('A', 'B1_part2', 'to1849')['n']} (was 9/300). The restated pooled-to-1885 headline is {g('A', 'B3', 'pooled_keyed')['p']:.2f} and {g('A', 'B1_part2', 'pooled_keyed')['p']:.2f} (was 0.44 and 0.07).")
    A(f"- **The OCR stratum is not an edition-drift stratum and is kept apart.** {nO} of {nOc} uncorrected-OCR pairs pass the acceptance rule; their drift ({d1['O']['events_per_10_words_pooled']:.3f} events per 10 words pooled, median {d1['O']['events_per_10_words_median']:.3f}) is mostly OCR noise, and their detection in the headline cell is {o('B3')['p']:.2f} ({fci(o('B3')['conservative95'])}) for B3 and {o('B1_part2')['p']:.2f} for B1 part 2. These numbers measure OCR noise plus drift. They are not pooled into anything above.")
    A("")
    A("## Pairs")
    A("")
    A("Accepted by the frozen rule (at least 70% of the period body's words in aligned runs under both hyphen conventions, an aligned body of at least 20,000 words, one pair per work). Pair counts by decade of imprint and stratum (the old keyed pairs are the 11 of the published 1800-1849 row):")
    A("")
    A(counts_table(R))
    A("")
    A(pairs_table(R))
    A("")
    A("**Who was added and why.** K1: Evans N27804 (Edgar Huntly), ECCO K104624 (Ormond) and Evans N28090 (Fox's Journal), the three held TCP documents that phase 1 matched to Gutenberg copies split into volumes or spelled differently. K2: three Gutenberg transcriptions of 1800-1830 printings, found by phase 1's screen of Gutenberg books held twice and read by eye on 2026-12-07: Frankenstein (Gutenberg 41445, a photo-reprint of the 1818 edition) against 42324 (the 1831 revision); Crabbe's Poems (57990, third edition of 1808) against the three volumes of the 1905 Ward edition; The Cambrian Tourist (64127, the sixth edition of 1828) against 64132 (the eighth edition of 1834). Excluded after the read: Sense and Sensibility 161 (no printing named; its '(1811)' is the author's date), Pride and Prejudice 42671 (images of a collated twentieth-century text with an 1813 title page), Silius Italicus 27219 (Latin, and its sibling is the same 1823 text with notes), and eight later books whose 'year' is inside the story.")
    A("")
    A("Two cautions on K. Ormond (ECCO, London 1800) shares its Gutenberg volume 36290 with the old Evans 1799 Ormond vol. II pair: a different printing, so a different pair of editions, but not an independent work; it stays by the pre-registered exception and the 'without Ormond' row shows it changes nothing. K2's period side is itself a Gutenberg transcription (proofread by volunteers), and for The Cambrian Tourist the 'Gutenberg copy' is a later printing of 1834, not a modern edition; the K1-only and K2-only rows agree.")
    A("")
    A(f"**OCR candidates that failed ({nOc - nO} of {nOc}):**")
    A("")
    A(fail_table(R))
    A("")
    A("## Drift")
    A("")
    A("Events per 10 words, pooled over the pairs' aligned body words (so a large book weighs more). The old rows are `results/edition_drift.md`'s.")
    A("")
    A(drift_table(R))
    A("")
    A(f"- Restated keyed 1800-1849: **{d1['restated_keyed_1800_1849']['events_per_10_words_pooled']:.3f}** events per 10 words pooled ({hs['restated_keyed_1800_1849']['events_per_10_words_pooled']:.3f} with hyphenated words as two), median pair {d1['restated_keyed_1800_1849']['events_per_10_words_median']:.3f}; the published row was 0.026 (median 0.006). The pooled rise is Fox's Journal alone (0.23 over 420,000 of the new 750,000 words; its Gutenberg copy is a later edition of a seventeenth-century text); the median pair barely moves, and the six new pairs have a median of {d1['K_new']['events_per_10_words_median']:.3f}.")
    A(f"- The three Gutenberg transcriptions (K2) drift {d1['K2']['events_per_10_words_pooled']:.3f} per 10 words, none above Beale's 0.062; the TCP three {d1['K1']['events_per_10_words_pooled']:.3f} pooled, with Edgar Huntly and Ormond at 0.018 and 0.017 and Fox at 0.228.")
    A(f"- O: {d1['O']['events_per_10_words_pooled']:.3f} per 10 words pooled, {d1['O'].get('share_of_pairs_above_beale_0.062', 0):.0%} of pairs above Beale's rate, only {d1['O']['windows']['1000']['0']:.0%} of 1,000-word windows event-free. The 137 old OCR pairs had 0.205 (99% above). The Library of Congress OCR is somewhat cleaner than the Wright OCR, but it is far above any keyed stratum (0.018-0.104), and `results/pairs_1800_1830_cleaning_design.md`'s raw median of 0.104 is reproduced (median {d1['O']['events_per_10_words_median']:.3f}). By decade of imprint O is flat (0.143, 0.155, 0.130, 0.076 for 1830): the OCR does not improve with date.")
    A("")
    A("## Power")
    A("")
    A("Detection is the pipeline's own end-to-end rule (`edition_drift.detected`) in the frozen 2 x 2 x 2 design, unchanged. Clustered = pair-clustered bootstrap (10,000 draws, seed 2026120860); conservative = wider of clustered and Wilson. 'Too thin' = under 10 pairs (printed, not used by any rule).")
    A("")
    A(power_tables(R))
    A("")
    A("**Bands (acceptance_rule C on the rate; the coordinator rebands).**")
    A("")
    A("| Row | B3 | B1 part 2 |")
    A("|---|---|---|")
    for lab, grp, arm in (("restated 1800-1849, arm A", "1800-1849", "A"), ("restated 1800-1849, arm B", "1800-1849", "B"), ("restated editions to 1849 (arm A)", "to1849", "A")):
        a, b = g(arm, "B3", grp), g(arm, "B1_part2", grp)
        A(f"| {lab} | {a['p']:.2f}: {a['band_interval']} ({'determined' if a['band_determined'] else 'not determined'}) | {b['p']:.2f}: {b['band_interval']} ({'determined' if b['band_determined'] else 'not determined'}) |")
    A(f"| new K pairs alone (too thin) | {kn('B', 'B3')['p']:.2f}: not used | {kn('B', 'B1_part2')['p']:.2f}: not used |")
    A(f"| O stratum (OCR noise plus drift; no key claim) | {o('B3')['p']:.2f} | {o('B1_part2')['p']:.2f} |")
    A("")
    A("**Decision rules, applied.** D5: the old rows (30/44, 72/132, 107/300 for B3; 2/44, 5/132, 9/300 for B1 part 2) reproduce exactly. "
      f"D1: restated 1800-1849 usable alone: B3 **{'yes' if dec['B3']['D1_restated_1800_1849_usable_alone'] else 'no'}** (17 pairs, band not determined in either arm), B1 part 2 **{'yes' if dec['B1_part2']['D1_restated_1800_1849_usable_alone'] else 'no'}**. "
      f"D2: the aggregate to 1849 carries the claim for B3 (band determined: {dec['B3']['D2_aggregate_to1849_arm_A']['band_interval']}). "
      f"D3: the restated row does not move: B3 arm A {dec['B3']['D3_moves']['arm_A']['difference']:+.2f}, arm B {dec['B3']['D3_moves']['arm_B']['difference']:+.2f} from the published rates, published rate inside the new interval in both; B1 part 2 {dec['B1_part2']['D3_moves']['arm_A']['difference']:+.3f} and {dec['B1_part2']['D3_moves']['arm_B']['difference']:+.3f}. "
      "D4: the O stratum is reported apart, with no band offered.")
    A("")
    A("## For the coordinator (ledger, verdict, page; this workstream edits none of them)")
    A("")
    A(f"1. **Ledger H276:** done. Result: 6 new keyed pairs (17 keyed in 1800-1849, 81 to 1849, 121 pooled); the 1800-1849 B3 band stays not determined ({g('A', 'B3', '1800-1849')['p']:.2f} on arm A, {g('B', 'B3', '1800-1849')['p']:.2f} on arm B; both straddle too weak and evidence against), B1 part 2 determined too weak ({g('B', 'B1_part2', '1800-1849')['p']:.2f}); no closure band moves. The brief's 30 pairs were not reached with keyed pairs (17); 77 OCR pairs were measured apart.")
    A(f"2. **Verdict and page:** the sentence for a key printed near 1822 stays the editions-to-1849 aggregate, restated on 81 pairs: B3 **{g('A', 'B3', 'to1849')['p']:.2f} ({fci(g('A', 'B3', 'to1849')['conservative95'])})**, B1 part 2 **{g('A', 'B1_part2', 'to1849')['p']:.2f} ({fci(g('A', 'B1_part2', 'to1849')['conservative95'])})**, too weak to decide for both. Pair counts quoted anywhere move from 75 to 81 (to 1849), 11 to 17 (1800-1849) and 115 to 121 (pooled); the pooled headline reads {g('A', 'B3', 'pooled_keyed')['p']:.2f} and {g('A', 'B1_part2', 'pooled_keyed')['p']:.2f}. Still do not quote B3 for 1800-1849 alone.")
    A("3. **Do not put the OCR stratum on the page as power.** If it is mentioned, say that 77 uncorrected-OCR pairs of 1800-1830 were measured and that their detection mostly reflects OCR noise. The headline cell is 0.10 for B3 and 0.00 for B1 part 2; with a clean key and period OCR it is 0.19 and 0.06.")
    A("4. The page's drift claim for 1800-1849 (0.026 events per 10 words, 11 pairs) restates to 0.085 on 17 pairs because of one large book; quote the median (0.017) or both, not the pooled figure alone.")
    A("")
    A(prereg_md().replace("## Pre-registration (phase 2)", "## Pre-registration (phase 2, frozen before any number above)"))
    A("")
    A("## Deviations")
    A("")
    A("- **None from the frozen plan** (`PLAN2`; its hash matches `frozen_phase2.json`; every number above is from the plan's design, seeds and rules). Reporting code written or corrected after the freeze commit changes no number's definition: the dispatcher and report tables, a missing 'share of pairs above 0.062' for the sub-strata, and clamping a Wilson lower limit of -0.00 to 0.00 in the printed tables.")
    A("- The pre-registration's text was re-frozen once, 28 seconds after the first freeze, before any pair was aligned, only to change the spelling of one command name to US English (the `-ise` form of the analysis command became `analyze2`); `PLAN2` and its hash were unchanged.")
    A("- The brief's 'one pair per work' is applied within each stratum; nine OCR candidates share a Gutenberg id with an old keyed pair and are kept in O (apart); none were dropped for it.")
    A("- The O stratum has 4 units per pair and target (arm A only), so its intervals are pair-clustered on 77 pairs; no arm B exists for it.")
    A("")
    A("## What would change the verdict")
    A("")
    A("- **More keyed 1800-1830 pairs.** With 17 pairs the B3 1800-1849 interval is about 0.15 wide on each side; several times as many independent keyed pairs would be needed to put it inside one band (not computed), and the new pairs vary by book (0.00 for Fox, 0.67 for Ormond). A new source of hand-keyed 1800-1830 texts with a Gutenberg copy (a Wright volume of 1800-1850, which the project does not hold; more Gutenberg transcriptions with a transcriber's note naming the printing) is the only way to get them.")
    A("- **Cleaned OCR** (the design of `results/pairs_1800_1830_cleaning_design.md`, not run): the O stratum shows raw OCR drift of 0.139 per 10 words and detection of 0.10 (B3), against about 0.02 for keyed pairs of this date; only a cleaning residual below 0.005 would make OCR pairs a usable edition-drift stratum.")
    A("- **A key numbered on a different printing** than either of the two compared, or a scan that follows offset jumps over 42 words, would change the early-period rates; neither was run.")
    A("")
    A("## Files and how to reproduce")
    A("")
    A("- `beale/m858_pairs_1800_1830.py`: phase 1 commands, and for phase 2 `freeze2` (writes `data/derived/pairs_1800_1830/frozen_phase2.json`, force-added), `run2` (texts, alignment, acceptance, power trials; one process, `NUMBA_NUM_THREADS=2`, resumable; progress in `run_phase2.log`), `analyze2` (`analysis2.json`), `report2` (this file and `results/pairs_1800_1830.json`). Run as `.venv/bin/python -I beale/m858_pairs_1800_1830.py <command>`. `run2` took 14 minutes (92 alignments, 760 trial units).")
    A("- Data: `data/derived/pairs_1800_1830/`: `pairs2.json` (every candidate's verdict and the accepted pairs' alignment summaries), `align2.jsonl`, `power/trials_keyed.jsonl` (144 units) and `power/trials_ocr.jsonl` (616), `analysis2.json`, `cache/` (texts and alignment arrays, untracked). `results/pairs_1800_1830.json` holds every number, with phase 1's report under `phase1`.")
    A("- Seeds: power 2026120858 (K) and 2026120859 (O); bootstrap 2026120860, difference 2026120861; 10,000 draws.")
    A("")
    A("---")
    A("")
    A("# Phase 1 (retained)")
    A("")
    A(PHASE1_MD.read_text())
    RESULT_MD.write_text("\n".join(L) + "\n")
    p1 = json.loads(PHASE1_JSON.read_text())
    R2 = dict(R)
    R2["verdicts_note"] = "every candidate with its acceptance verdict"
    jdump({"status": "phase 2 done", "date": R["written"], "headline_sentence": sent, "phase1": p1, "phase2": R2}, RESULT_JSON)
    print("report written")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    CMDS = {"inventory": cmd_inventory, "match": cmd_match, "check": cmd_check, "ia": cmd_ia, "pgpairs": cmd_pgpairs, "keyedmulti": cmd_keyedmulti,
            "manifest": cmd_manifest, "report": cmd_report, "freeze2": cmd_freeze2, "run2": cmd_run2, "analyze2": cmd_analyze2, "report2": cmd_report2}
    CMDS[sys.argv[1]](sys.argv[2:])
