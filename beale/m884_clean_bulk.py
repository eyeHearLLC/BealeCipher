"""M8.84 (ledger H302), phase 1: cleaner copies of the 1823-1885 bulk books (manifest only).

    .venv/bin/python -I beale/m884_clean_bulk.py local      # books, quality, priority, held matches (no requests)
    .venv/bin/python -I beale/m884_clean_bulk.py places     # LoC books' publisher field, 100 ids per request
    .venv/bin/python -I beale/m884_clean_bulk.py search     # a second Internet Archive scan, 1 request per book
    .venv/bin/python -I beale/m884_clean_bulk.py size       # /files of each chosen second scan
    .venv/bin/python -I beale/m884_clean_bulk.py write      # data/raw/clean_bulk.planned_manifest.tsv + summary

Books: the 1823-1885 tier of M8.33/M8.63 (Library of Congress and British Library books, English, at least
975 words; `beale/m833_bulk_books.py` inventory, read only). OCR error: the stratum measure M8.33 froze
(LoC: share of 3+-letter tokens in the project lexicon; BL: the library's mean word confidence), in thirds
q1 (worst) to q3. Clean copies looked for, in this order:
  held Gutenberg (the copy the Gutenberg scan read: M8.33's metadata candidates, and its shingle
  containment where M8.33 measured it), held English Wikisource (dump of 2026-12-01; M8.35 inventory,
  title and year), then a second Internet Archive scan (advancedsearch on title words, author surname
  and year; never the LoC item itself, which is the same scan).
Priority (frozen here before any request): plausibility points (Virginia subject 3; American imprint 2;
school or devotional staple 2; dated 1823-1835 1) plus OCR-error points (q1 2, q2 1, q3 0).
Requests: see beale/m882_ia.py (shared gap with M8.82 and M8.83). Cache: data/raw/clean_bulk_meta/.
"""
import collections
import json
import re
import sys
import time
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # runs under -I as a plain script
from beale import m882_ia as ia  # noqa: E402

ROOT = ia.ROOT
RAW = ROOT / "data/raw"
CACHE = RAW / "clean_bulk_meta"
REQLOG = CACHE / "requests.log"
RUNLOG = RAW / "clean_bulk.run.log"
MANIFEST = RAW / "clean_bulk.planned_manifest.tsv"
SUMMARY = RAW / "clean_bulk.summary.tsv"
INV = ROOT / "data/derived/bulk_books/inventory"
MATCHDIR = ROOT / "data/derived/bulk_books/match"
WS_INV = ROOT / "data/derived/wikisource_scan/inv"
SEARCH_CAP = 700          # second-scan searches, highest priority first

VIRGINIA = (r"Virginia|Lynchburg|Blue Ridge|Shenandoah|Fredericksburg|Williamsburg|Staunton|Jamestown|Monticello|"
            r"Patrick Henry|Chesapeake|James River|Old Dominion|Bedford County|Roanoke|Mount Vernon|Richmond,? Va|"
            r"Peaks of Otter|Natural Bridge|Buford")
US_PLACE = (r"Philadelphia|New[- ]York|Boston|Baltimore|Washington|Charleston|Hartford|New[- ]Haven|Albany|Pittsburgh?|"
            r"Cincinnati|Salem|Providence|Richmond|Lynchburg|Norfolk|Petersburg|Alexandria|Savannah|Louisville|Nashville|"
            r"New[- ]Orleans|Chicago|St\.? Louis|Lexington|Frankfort|Raleigh|Columbia|Augusta|Mobile|Concord|Portland|"
            r"Worcester|Springfield|Utica|Rochester|Buffalo|Troy|Andover|Cambridge,? ?\[?Mass|Princeton|Trenton|Newark|"
            r"Wilmington|Annapolis|Detroit|Cleveland|Columbus|Indianapolis|Milwaukee|San Francisco|United States|U\.S\.|"
            r"America\b|Mass\b|Conn\b|Va\b|Penn\b|Pa\b|N\.Y\b|Ohio|Ky\b|Md\b|Vt\b|N\.H\b|N\.J\b|Tenn\b")
STAPLE = (r"grammar|spelling|speller|reader\b|readers\b|arithmetic|geography|catechism|primer|dictionary|elocution|"
          r"orator|lessons|school|class[- ]book|hymn|psalm|prayer|sermon|bible|testament|devotion|pilgrim|christian|"
          r"almanac|gazetteer|history of the united states|constitution")


def log(msg):
    with open(RUNLOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}\n")


def jdump(obj, p):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".part")
    tmp.write_text(json.dumps(obj))
    tmp.rename(p)


# ------------------------------------------------------------------------------------- local step
def books():
    from beale import m833_bulk_books as BB
    cuts = BB.frozen_cuts()
    out = []
    for r in BB.load_inventory():
        if r["tier"] != "t2" or not BB.eligible(r):
            continue
        r["stratum"] = BB.stratum_of(r, cuts)
        r["q"] = BB.quality_value(r)
        r["key"] = BB.book_key(r)
        out.append(r)
    return out


def m833_checked():
    """book key -> [(gut_id, containment)] where M8.33 ran its shingle check."""
    out = {}
    for p in sorted(MATCHDIR.glob("checked_*.jsonl")):
        for line in open(p, encoding="utf-8"):
            d = json.loads(line)
            out[d["key"]] = d["checked"]
    return out


def ws_index():
    from beale import edition_drift as ED
    works = []
    for p in sorted(WS_INV.glob("*.jsonl")):
        for line in open(p, encoding="utf-8"):
            d = json.loads(line)
            if d["kind"] in ("b", "a_work") or (d["kind"] == "a_page" and d.get("nw", 0) >= 10000):
                if d.get("nw", 0) >= 975:
                    works.append({"id": d["id"], "title": d["title"], "year": d.get("year"), "nw": d["nw"],
                                  "gut": d.get("gut"), "tw": set(ED._title_words(d["title"]))})
    inv = collections.defaultdict(list)
    for k, w in enumerate(works):
        for t in w["tw"]:
            inv[t].append(k)
    return works, inv


def ws_candidates(title, year, works, inv):
    from beale import edition_drift as ED
    tt = set(ED._title_words(title, 8))
    if len(tt) < 2:
        return []
    sc = collections.Counter()
    for t in tt:
        if len(inv.get(t, ())) <= 2000:
            for k in inv.get(t, ()):
                sc[k] += 1
    out = []
    for k, n in sc.items():
        w = works[k]
        if n >= 2 and n / min(len(w["tw"]) or 1, len(tt)) >= 0.75 and n / max(len(w["tw"]), 1) >= 0.5:
            same = isinstance(w["year"], int) and isinstance(year, int) and abs(w["year"] - year) <= 1
            out.append({"ws_id": w["id"], "ws_title": w["title"][:100], "ws_year": w["year"], "nw": w["nw"],
                        "same_edition_year": same})
    out.sort(key=lambda x: (not x["same_edition_year"], -x["nw"]))
    return out[:3]


def plaus(r, place=""):
    t = r["title"] or ""
    pts, why = 0, []
    if re.search(VIRGINIA, t):
        pts += 3
        why.append("Virginia subject")
    pl = place or r.get("place") or ""
    if re.search(US_PLACE, re.sub(r"Frankfort[- ]on|Richmond[,;]? *(?:Yorks|Surrey)|Boston,? *Linc", " ", pl)):
        pts += 2
        why.append(f"American imprint ({pl[:30]})")
    if re.search(STAPLE, t, re.I):
        pts += 2
        why.append("school or devotional staple")
    if isinstance(r["year"], int) and r["year"] <= 1835:
        pts += 1
        why.append("dated 1823-1835")
    return pts, why


def err_pts(stratum):
    return {"q1": 2, "q2": 1, "q3": 0}.get(stratum.rsplit("|", 1)[-1], 0)


def cmd_local():
    from beale import m833_bulk_books as BB
    bs = books()
    log(f"local: {len(bs)} books of 1823-1885")
    idx = BB.gut_index()
    chk = m833_checked()
    works, winv = ws_index()
    out = []
    for n, r in enumerate(bs):
        g = BB.candidates_for(r["title"], r["author"], idx)
        c = chk.get(r["key"])
        conf = [x for x in (c or []) if x[1] >= 0.5]
        out.append({k: r.get(k) for k in ("key", "coll", "id", "record_id", "title", "author", "year", "place", "n_words",
                                         "stratum", "q", "lex", "wc_ocr")}
                   | {"gut_cands": g[:5], "gut_checked": c, "gut_confirmed": conf,
                      "ws": ws_candidates(r["title"], r["year"], works, winv)})
        if n % 5000 == 0:
            log(f"local: {n}/{len(bs)}")
    jdump({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "books": out}, CACHE / "local.json")
    c = collections.Counter((b["coll"], bool(b["gut_cands"]), bool(b["gut_confirmed"]), bool(b["ws"])) for b in out)
    print(len(out), c.most_common())
    return 0


def local():
    return json.loads((CACHE / "local.json").read_text())["books"]


# ------------------------------------------------------------------------------------- LoC publisher field
def cmd_places():
    """Only the LoC books in OCR thirds q1 and q2 (the second-scan search needs err >= 1); 50 quoted
    identifiers per request (100 unquoted gave HTTP 400)."""
    bs = [b for b in local() if b["coll"] == "loc" and err_pts(b["stratum"]) >= 1]
    ids = sorted({b["id"] for b in bs})
    log(f"places: {len(ids)} LoC identifiers (q1, q2), 50 per request")
    for k in range(0, len(ids), 50):
        chunk = ids[k:k + 50]
        q = "identifier:(" + " OR ".join('"' + i.replace('"', '') + '"' for i in chunk) + ")"
        try:
            ia.advancedsearch(q, ("identifier", "publisher", "year", "date"), CACHE, REQLOG, rows=50)
        except Exception as ex:  # noqa: BLE001
            log(f"places FAILED chunk {k}: {repr(ex)[:100]}")
        if k % 2500 == 0:
            log(f"places: {k}/{len(ids)}")
    return 0


def loc_places():
    out = {}
    for p in (CACHE / "search").glob("*.json"):
        d = json.loads(p.read_bytes()).get("response", {})
        for doc in d.get("docs", []):
            if "publisher" in doc or "date" in doc:
                out[doc["identifier"]] = ia.s(doc.get("publisher"))
    return out


# ------------------------------------------------------------------------------------- priority + second scan
def prioritized():
    places = loc_places()
    rows = []
    for b in local():
        pl = places.get(b["id"], "") if b["coll"] == "loc" else (b.get("place") or "")
        p, why = plaus(b, pl)
        e = err_pts(b["stratum"])
        b.update(place_used=pl, plaus=p, why=why, err=e, priority=p + e,
                 held=bool(b["gut_confirmed"] or any(w["same_edition_year"] for w in b["ws"])),
                 held_loose=bool(b["gut_cands"] or b["ws"]))
        rows.append(b)
    rows.sort(key=lambda b: (-b["priority"], b["q"] if b["q"] is not None else 9, b["key"]))
    return rows


def search_list(rows):
    """Second-scan searches: books with plausibility 2+ in q1 or q2 and no confirmed held copy, by priority."""
    sel = [b for b in rows if b["plaus"] >= 2 and b["err"] >= 1 and not b["held"]]
    return sel[:SEARCH_CAP]


def search_query(b):
    from beale import edition_drift as ED
    tw = [w for w in ED._title_words(b["title"], 5) if len(w) >= 4][:4]
    sur = [w for w in ED._norm((b["author"] or "").split(",")[0]).split() if len(w) >= 3][:1]
    if not tw:
        return None
    q = "mediatype:texts AND " + " AND ".join(f"title:{w}" for w in tw)
    if sur:
        q += f" AND creator:{sur[0]}"
    if isinstance(b["year"], int):
        q += f" AND year:[{b['year'] - 1} TO {b['year'] + 1}]"
    return q


SFIELDS = ("identifier", "title", "creator", "year", "publisher", "collection", "imagecount", "access-restricted-item")


def cmd_search():
    rows = prioritized()
    sel = search_list(rows)
    log(f"search: {len(sel)} books")
    for n, b in enumerate(sel, 1):
        q = search_query(b)
        if not q:
            continue
        try:
            ia.advancedsearch(q, SFIELDS, CACHE, REQLOG, rows=20, sort="downloads desc")
        except Exception as ex:  # noqa: BLE001
            log(f"search FAILED {b['key']}: {repr(ex)[:100]}")
        if n % 50 == 0:
            log(f"search: {n}/{len(sel)}")
    return 0


def best_second_scan(b):
    """The best other Internet Archive item for a book, from the cached search: same year +-1, not the
    LoC item itself, not lending-restricted; most title words shared, then most pages."""
    from beale import edition_drift as ED
    q = search_query(b)
    if not q:
        return None, "no title words"
    try:
        res = ia.advancedsearch(q, SFIELDS, CACHE, REQLOG, rows=20, sort="downloads desc") if _cached(q) else None
    except Exception:  # noqa: BLE001
        res = None
    if res is None:
        return None, "not searched"
    tt = set(ED._title_words(b["title"], 8))
    best, held_copy = None, None
    loc_ids = _loc_ids()
    for d in res.get("docs", []):
        i = d["identifier"]
        if b["coll"] == "loc" and i == b["id"]:
            continue
        if i in loc_ids:                                  # another LoC-PD book: held and already scanned
            held_copy = i
            continue
        if ia.s(d.get("access-restricted-item")).lower() == "true":
            continue
        ot = set(ED._title_words(ia.s(d.get("title")), 8))
        k = len(tt & ot) / max(1, min(len(tt), len(ot)))
        if k < 0.6:
            continue
        cand = (k, int(d.get("imagecount") or 0), d)
        if best is None or cand[:2] > best[:2]:
            best = cand
    if best is None and held_copy:
        return None, f"other scan is a held LoC-PD book ({held_copy})"
    if best is None:
        return None, f"no other scan found ({res.get('numFound', 0)} hits, none matching)"
    return best[2], f"title overlap {best[0]:.2f}"


_LOC_IDS = None


def _loc_ids():
    global _LOC_IDS
    if _LOC_IDS is None:
        _LOC_IDS = set()
        for p in sorted(INV.glob("loc_*.jsonl")):
            for line in open(p, encoding="utf-8"):
                _LOC_IDS.add(json.loads(line)["id"])
    return _LOC_IDS


def _cached(q):
    import hashlib
    p = [("q", q)] + [("fl[]", f) for f in SFIELDS] + [("rows", "20"), ("page", "1"), ("output", "json"),
                                                         ("sort[]", "downloads desc")]
    url = "https://archive.org/advancedsearch.php?" + urllib.parse.urlencode(p)
    return (CACHE / "search" / (hashlib.sha1(url.encode()).hexdigest() + ".json")).exists()


def cmd_size():
    rows = prioritized()
    sel = search_list(rows)
    n = 0
    for b in sel:
        d, _ = best_second_scan(b)
        if d is None:
            continue
        n += 1
        try:
            ia.files(d["identifier"], CACHE, REQLOG)
        except Exception as ex:  # noqa: BLE001
            log(f"size FAILED {d['identifier']}: {repr(ex)[:100]}")
    log(f"size: {n} second scans")
    return 0


# ------------------------------------------------------------------------------------- write
COLS = ["id", "tier", "priority", "book_key", "coll", "book_id", "title", "author", "year", "place", "ocr_stratum",
        "ocr_measure", "clean_source", "clean_id", "clean_title", "url", "filename", "format", "exact_size_bytes", "md5",
        "size_source", "already_held", "notes"]


def clean(v, n=200):
    return ia.s(v).replace("\t", " ").replace("\n", " ").replace("\r", " ").replace('"', "'")[:n]  # csv-safe


def cmd_write():
    rows = prioritized()
    sel = {b["key"] for b in search_list(rows)}
    out, n = [], 0
    stats = collections.Counter()
    by = collections.defaultdict(collections.Counter)
    seen_files = {}

    def add(b, tier, **kw):
        nonlocal n
        n += 1
        row = dict.fromkeys(COLS, "")
        row.update(id=f"C{n:05d}", tier=tier, priority=b["priority"], book_key=b["key"], coll=b["coll"],
                   book_id=b["id"] or b.get("record_id") or "", title=clean(b["title"], 160), author=clean(b["author"], 60),
                   year=b["year"], place=clean(b["place_used"], 60), ocr_stratum=b["stratum"],
                   ocr_measure=("lexicon %.4f" % b["lex"]) if b["coll"] == "loc" else ("wc_ocr %.4f" % (b["wc_ocr"] or 0)))
        row.update(kw)
        out.append(row)

    for b in rows:
        why = "; ".join(b["why"]) or "no plausibility points"
        if b["gut_confirmed"]:
            g = b["gut_confirmed"][0]
            add(b, "H1", clean_source="Project Gutenberg (held; read by the Gutenberg scan)", clean_id=f"PG {g[0]}",
                format="plain text (held)", already_held="yes",
                notes=f"Shingle containment {g[1]} (M8.33 check). {why}. No download needed.")
            by["H1"]["books"] += 1
            continue
        same_ws = [w for w in b["ws"] if w["same_edition_year"]]
        if same_ws:
            w = same_ws[0]
            add(b, "H2", clean_source="English Wikisource (held dump 2026-12-01; read by M8.35)", clean_id=w["ws_id"],
                clean_title=clean(w["ws_title"], 100), format="proofread wikitext (held)", already_held="yes",
                notes=f"Title match, Wikisource year {w['ws_year']} (same edition year +-1). {why}. No download needed.")
            by["H2"]["books"] += 1
            continue
        if b["key"] in sel:
            d, how = best_second_scan(b)
            stats["searched"] += 1
            if d is None:
                stats[how.split(" (")[0]] += 1
                continue
            i = d["identifier"]
            p = CACHE / "files" / (i + ".json")
            if not p.exists():
                stats["not sized"] += 1
                continue
            t = ia.djvu_txt(json.loads(p.read_bytes()).get("result", []))
            if not t or t[1] == 0 or t[3]:
                stats["second scan without a usable text layer"] += 1
                continue
            tier = "A1" if "Virginia subject" in b["why"] else "A2"
            if i in seen_files:                           # one file serves two bulk books (e.g. two printings)
                add(b, tier, clean_source="Internet Archive, another scan", clean_id=i, already_held="",
                    notes=f"Same file as row {seen_files[i]} (listed once; no extra bytes). {why}.")
                by[tier]["books"] += 1
                continue
            seen_files[i] = f"C{n + 1:05d}"
            add(b, tier, clean_source="Internet Archive, another scan", clean_id=i, clean_title=clean(d.get("title"), 100),
                url=f"https://archive.org/download/{urllib.parse.quote(i)}/{urllib.parse.quote(t[0])}",
                filename=f"{i}/{t[0]}", format="DjVuTXT (OCR text layer)", exact_size_bytes=t[1], md5=t[2],
                size_source=f"archive.org metadata API {time.strftime('%Y-%m-%d', time.gmtime(p.stat().st_mtime))}",
                notes=(f"{how}; other scan year {ia.s(d.get('year'))}, publisher {clean(d.get('publisher'), 50)}, "
                       f"collection {clean(d.get('collection'), 40)}. {why}. OCR quality of the other scan unmeasured "
                       "until fetched. REC=fetch. Terms: Internet Archive item; pre-1927, public domain."))
            by[tier]["books"] += 1
            by[tier]["files"] += 1
            by[tier]["bytes"] += t[1]
            continue
        if b["gut_cands"] or b["ws"]:
            by["L"]["books"] += 1                           # loose held candidates: listed in the summary only
    with open(MANIFEST, "w", encoding="utf-8") as f:
        f.write("\t".join(COLS) + "\n")
        for row in out:
            f.write("\t".join(clean(row[k], 400) for k in COLS) + "\n")
    allb = collections.Counter((b["stratum"].rsplit("|", 1)[-1], b["plaus"] >= 2) for b in rows)
    summ = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "books": len(rows), "tiers": {k: dict(v) for k, v in by.items()},
            "search": dict(stats), "searched_cap": SEARCH_CAP, "strata_x_plausible": {f"{k[0]}|{k[1]}": v for k, v in allb.items()},
            "gut_cands_any": sum(1 for b in rows if b["gut_cands"]), "gut_checked": sum(1 for b in rows if b["gut_checked"]),
            "ws_any": sum(1 for b in rows if b["ws"]), "plaus_ge2": sum(1 for b in rows if b["plaus"] >= 2),
            "plaus_ge2_q12_not_held": sum(1 for b in rows if b["plaus"] >= 2 and b["err"] >= 1 and not b["held"]),
            "loc_places_known": sum(1 for b in rows if b["coll"] == "loc" and b["place_used"]),
            "american_by_place": sum(1 for b in rows if any(w.startswith("American") for w in b["why"]))}
    jdump(summ, CACHE / "summary.json")
    with open(SUMMARY, "w", encoding="utf-8") as f:
        f.write("tier\tbooks\texact_bytes\tfetch_requests\tfetch_hours_1rps\n")
        for k in ("H1", "H2", "A1", "A2"):
            v = by.get(k, {})
            req = v.get("files", 0) if k.startswith("A") else 0
            f.write(f"{k}\t{v.get('books', 0)}\t{v.get('bytes', 0)}\t{req}\t{req / 3600:.2f}\n")
    print(json.dumps(summ, indent=1))
    return 0


def main(argv):
    cmd = argv[0] if argv else "write"
    return {"local": cmd_local, "places": cmd_places, "search": cmd_search, "size": cmd_size, "write": cmd_write}[cmd]()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
