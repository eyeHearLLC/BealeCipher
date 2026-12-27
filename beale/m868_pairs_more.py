"""M8.68 (H286), phase 1: more keyed edition pairs with a period edition printed 1800-1830. Manifest only.

Reads held files (the Gutenberg catalog and its local copies) and makes metadata and HEAD requests; it downloads no
book text. Phase 2 (the download, the alignment, the drift measure) waits for approval.

    .venv/bin/python -I beale/m868_pairs_more.py screen     # every held Gutenberg book >= 20,000 words: imprint 1800-1830 in its opening
    .venv/bin/python -I beale/m868_pairs_more.py siblings   # for each flagged book, other Gutenberg books of the same work; containment
    .venv/bin/python -I beale/m868_pairs_more.py web        # metadata/HEAD requests for outside keyed sources
    .venv/bin/python -I beale/m868_pairs_more.py manifest   # data/raw/pairs_more.planned_manifest.tsv + results/pairs_more.{md,json}

Writes only data/derived/pairs_more/, data/raw/pairs_more.planned_manifest.tsv and results/pairs_more.{md,json}.
Imports (never edits) beale.edition_drift.
"""
import hashlib
import html
import json
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import edition_drift as ed  # noqa: E402

OUT = ROOT / "data/derived/pairs_more"
Y0, Y1 = 1800, 1830
MIN_WORDS = ed.MIN_WORDS
OPEN = 9000          # characters of the Gutenberg body read for the imprint

ROMAN = re.compile(r"\bM\.?\s?DCCC\.?\s?([XVI]{0,5})\b", re.I)
PLACE = re.compile(r"printed|publish|london|edinburgh|dublin|boston|philadelphia|new[- ]york|oxford|cambridge|glasgow|"
                   r"paris|baltimore|richmond|hartford|edition|ed\.|vol|volume|impression|reprint|first|second|third|"
                   r"fourth|fifth|sixth|seventh|eighth|from the|transcriber|original", re.I)
YEAR = re.compile(r"\b(18[0-3]\d)\b")


def jdump(obj, path):
    ed._jdump(obj, path, indent=1)


def roman_year(s):
    """MDCCCXIV -> 1814 (the whole token, 1800-1839)."""
    m = ROMAN.search(s)
    if not m:
        return None
    tail = m.group(1).upper()
    vals = {"I": 1, "V": 5, "X": 10}
    n = 0
    for i, c in enumerate(tail):
        v = vals[c]
        n += -v if i + 1 < len(tail) and vals[tail[i + 1]] > v else v
    return 1800 + n


def imprint_evidence(body):
    """Lines of the opening that carry a year 1800-1830 next to imprint words. -> list of (year, line)."""
    ev = []
    for ln in body[:OPEN].splitlines():
        s = ln.strip()
        if not s or len(s) > 300:
            continue
        y = roman_year(s)
        if y is None:
            m = YEAR.search(s)
            if m and PLACE.search(s):
                y = int(m.group(1))
        if y is not None and Y0 <= y <= Y1:
            ev.append((y, s[:200]))
    return ev


# ----------------------------------------------------------------------------------------------- screen
def cmd_screen(args):
    G = [g for g in ed.gut_catalog() if (g["n_words"] or 0) >= MIN_WORDS]
    f = OUT / "screen.jsonl"
    OUT.mkdir(parents=True, exist_ok=True)
    done = set()
    if f.exists():
        for ln in f.read_text().splitlines():
            done.add(json.loads(ln)["id"])
    todo = [g for g in G if g["id"] not in done]
    by_shard = defaultdict(list)
    for g in todo:
        by_shard[(g.get("source"), g.get("file") if g.get("source") else None)].append(g)
    print(f"{ed.now()} {len(G)} books >= {MIN_WORDS} words, {len(todo)} to read, {len(by_shard)} shards", flush=True)
    t0 = time.time()
    with open(f, "a") as out:
        for n, (key, recs) in enumerate(sorted(by_shard.items(), key=str)):
            meta = {g["id"]: g for g in recs}
            for gid, body in ed.load_gut(recs).items():
                ev = imprint_evidence(body)
                out.write(json.dumps({"id": gid, "title": meta[gid]["title"], "n_words": meta[gid]["n_words"],
                                      "ev": ev[:4]}) + "\n")
            out.flush()
            if n % 10 == 0:
                print(f"{ed.now()} shard {n + 1}/{len(by_shard)} {time.time() - t0:.0f} s", flush=True)
    rows = [json.loads(x) for x in f.read_text().splitlines()]
    print(len(rows), "books read;", sum(1 for r in rows if r["ev"]), "with an imprint year 1800-1830 in the opening")


IMPRINT = re.compile(r"\b(printed|printer|published|publisher|london|edinburgh|dublin|boston|philadelphia|new[- ]york|"
                     r"baltimore|glasgow|oxford|cambridge|hartford|richmond|albany|charleston|edition|reprint|impression)\b", re.I)


def strict_ev(ev):
    """Keep only evidence that reads as an imprint: a Roman year with nothing after the C's but X, V, I; or a short
    line with an imprint word and the year at its end (not a range). The screen stored the loose matches."""
    out = []
    for y, s in ev:
        m = re.search(r"M\.?\s?DCCC\.?\s?([XVI.\s]*)([A-Za-z]?)", s, re.I)
        if m and not (m.group(2) and m.group(2).upper() in "LCDM"):
            out.append((y, s))
            continue
        if len(s) <= 110 and IMPRINT.search(s) and re.search(r"\b%d\b[\]).,;:]*\s*$" % y, s) \
                and not re.search(r"\b1[89]\d\d\s*[-\u2013\u2014]\s*\d", s):
            out.append((y, s))
    return out


# ----------------------------------------------------------------------------------------------- siblings
def _name_title(title):
    t = title or ""
    m = re.search(r",\s+by\s+(.*)$", t)
    au = set(w for w in ed._norm(m.group(1)).split() if len(w) > 3) if m else set()
    ti = re.sub(r"\b(vol|volume|part|book|volumes)\b.*$", "", ed._norm(t[:m.start()] if m else t)).strip()
    return au, set(ed._title_words(ti))


def cmd_siblings(args):
    """Each flagged book (an imprint year 1800-1830 in its opening) against other Gutenberg books by the same
    author with a similar title, whatever the exact title string: 5-word-sequence containment of the flagged
    book in the union of its siblings. Held files only."""
    rows = [json.loads(x) for x in (OUT / "screen.jsonl").read_text().splitlines()]
    for r in rows:
        r["ev"] = strict_ev(r["ev"])
    flagged = [r for r in rows if r["ev"]]
    G = ed.gut_catalog()
    meta = {g["id"]: g for g in G}
    nt = {g["id"]: _name_title(g["title"]) for g in G}
    by_au = defaultdict(list)
    for gid, (au, _) in nt.items():
        for w in au:
            by_au[w].append(gid)
    pairs = []
    for r in flagged:
        au, tw = nt[r["id"]]
        if not au or not tw:
            continue
        sib = set()
        for w in au:
            for gid in by_au[w]:
                if gid == r["id"]:
                    continue
                a2, t2 = nt[gid]
                if au & a2 and len(tw & t2) >= max(1, 0.5 * min(len(tw), len(t2))):
                    sib.add(gid)
        if sib:
            pairs.append((r, sorted(sib)))
    print(len(flagged), "flagged;", len(pairs), "with a same-author similar-title sibling", flush=True)
    need = sorted({r["id"] for r, _ in pairs} | {s for _, ss in pairs for s in ss})
    by_shard = defaultdict(list)
    for gid in need:
        g = meta[gid]
        by_shard[(g.get("source"), g.get("file") if g.get("source") else None)].append(g)
    sets, t0 = {}, time.time()
    for n, (key, recs) in enumerate(sorted(by_shard.items(), key=str)):
        for gid, body in ed.load_gut(recs).items():
            kb = ed.match_keys(ed.tokenize(body))
            sets[gid] = (kb, ed.shingles(kb))
        if n % 10 == 0:
            print(f"{ed.now()} shingles shard {n + 1}/{len(by_shard)} {len(sets)} books {time.time() - t0:.0f} s", flush=True)
    import numpy as np
    out = []
    for r, ss in pairs:
        if r["id"] not in sets:
            continue
        ss = [s for s in ss if s in sets]
        if not ss:
            continue
        union = np.unique(np.concatenate([sets[s][1] for s in ss]))
        c = ed.shingle_containment(sets[r["id"]][0], union)
        out.append({"id": r["id"], "title": r["title"], "n_words": r["n_words"], "ev": r["ev"],
                    "siblings": [[s, meta[s]["title"], meta[s]["n_words"]] for s in ss], "containment_in_union": round(c, 4)})
    out.sort(key=lambda o: -o["containment_in_union"])
    jdump(out, OUT / "siblings.json")
    print(len(out), "flagged books with a sibling checked;", sum(1 for o in out if o["containment_in_union"] >= 0.5), "at containment >= 0.5")


# ----------------------------------------------------------------------------------------------- web (metadata only)
UA = "beale-research-bot/1.0 (metadata and HEAD requests only)"
WS_API = "https://en.wikisource.org/w/api.php"
_last = {}


def polite(url, gap=1.1):
    host = urllib.parse.urlsplit(url).netloc
    wait = gap - (time.time() - _last.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    _last[host] = time.time()


def get_json(url, gap=1.1, tries=4):
    for k in range(tries):
        polite(url, gap)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:  # 429 and connection resets: back off, then retry
            print(f"{ed.now()} retry {k + 1} {url[:90]} {e}", flush=True)
            time.sleep(30 * (k + 1))
    return None


# Works first printed 1800-1830 for which Wikisource might hold the period edition in full. (author, title query)
WS_WORKS = [
    ("Wordsworth", "Poems 1815"), ("Wordsworth", "Poems in Two Volumes 1807"), ("Wordsworth", "The Excursion"),
    ("Keats", "Poems 1817"), ("Keats", "Endymion"), ("Keats", "Lamia, Isabella"), ("Shelley", "Prometheus Unbound"),
    ("Coleridge", "Biographia Literaria"), ("Coleridge", "Christabel"), ("Byron", "Childe Harold's Pilgrimage"),
    ("Byron", "Don Juan"), ("Scott", "Waverley"), ("Scott", "Ivanhoe"), ("Scott", "Marmion"), ("Scott", "The Lady of the Lake"),
    ("Austen", "Pride and Prejudice"), ("Austen", "Emma"), ("Austen", "Mansfield Park"), ("Austen", "Persuasion"),
    ("Austen", "Northanger Abbey"), ("Austen", "Sense and Sensibility"), ("Hazlitt", "Characters of Shakespear's Plays"),
    ("Hazlitt", "Table-Talk"), ("Hazlitt", "Lectures on the English Poets"), ("Lamb", "Essays of Elia"),
    ("De Quincey", "Confessions of an English Opium-Eater"), ("Irving", "The Sketch Book"), ("Irving", "A History of New York Knickerbocker"),
    ("Cooper", "The Spy"), ("Cooper", "The Pioneers"), ("Cooper", "The Last of the Mohicans"), ("Edgeworth", "Castle Rackrent"),
    ("Malthus", "An Essay on the Principle of Population"), ("Ricardo", "On the Principles of Political Economy and Taxation"),
    ("Moore", "Lalla Rookh"), ("Wyss", "The Swiss Family Robinson"), ("Grimm", "German Popular Stories"),
    ("Southey", "Life of Nelson"), ("Crabbe", "The Borough"), ("Peacock", "Nightmare Abbey"), ("Hogg", "Private Memoirs and Confessions of a Justified Sinner"),
    ("Galt", "Annals of the Parish"), ("Maturin", "Melmoth the Wanderer"), ("Franklin", "Autobiography"), ("Lewis", "History of the Expedition under the command of Captains Lewis and Clark"),
    ("Park", "Travels in the Interior Districts of Africa"), ("Lamb", "Tales from Shakespeare"), ("Burney", "The Wanderer"),
    ("Porter", "The Scottish Chiefs"), ("Ferrier", "Marriage"), ("Hamilton", "The Federalist"), ("Paine", "Age of Reason"),
]


WS_WORKS2 = [
    ("Scott", "Guy Mannering"), ("Scott", "The Antiquary"), ("Scott", "Rob Roy"), ("Scott", "Old Mortality"),
    ("Scott", "The Heart of Mid-Lothian"), ("Scott", "Kenilworth"), ("Scott", "Waverley"), ("Scott", "The Monastery"),
    ("Scott", "Redgauntlet"), ("Scott", "The Bride of Lammermoor"), ("Scott", "The Black Dwarf"), ("Scott", "The Abbot"),
    ("Hazlitt", "Lectures on the English Poets"), ("Lamb", "Elia"), ("Shelley", "The Last Man"), ("Edgeworth", "Belinda"),
    ("Edgeworth", "Patronage"), ("Peacock", "Headlong Hall"), ("Peacock", "Melincourt"), ("Walker", "Appeal to the Coloured Citizens"),  # us-english: ok (title of Walker's Appeal)
    ("Irving", "Salmagundi"), ("Irving", "Bracebridge Hall"), ("Child", "Hobomok"), ("Cooper", "The Pilot"), ("Cooper", "The Spy"),
    ("Brown", "Wieland"), ("Godwin", "Mandeville"), ("Southey", "Thalaba"), ("Byron", "The Corsair"), ("Hemans", "Records of Woman"),
    ("Cobbett", "Advice to Young Men"), ("Weems", "Life of Washington"), ("Marshall", "Life of George Washington"),
    ("Opie", "Adeline Mowbray"), ("Radcliffe", "Gaston de Blondeville"), ("Mackenzie", "Julia de Roubigne"), ("Bage", "Hermsprong"),
    ("Gaskell", "Mary Barton"), ("Shelley", "Frankenstein 1818"), ("Burney", "Camilla"), ("Austen", "Love and Freindship"),
]


def cmd_web2(args):
    """A second round of the Wikisource title search (same method as web)."""
    f = OUT / "ws_probe2.json"
    res = json.loads(f.read_text()) if f.exists() else {}
    for au, ti in WS_WORKS2:
        key = f"{au}|{ti}"
        if key in res:
            continue
        q = urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": f'intitle:"{ti}" {au}',
                                    "srnamespace": "0", "srlimit": 8, "srprop": "size|wordcount", "format": "json"})
        d = get_json(f"{WS_API}?{q}", gap=6.0)
        if d is None:
            continue
        res[key] = [[x["title"], x["size"], x.get("wordcount")] for x in d.get("query", {}).get("search", [])]
        jdump(res, f)
        print(f"{ed.now()} {key}: {len(res[key])}", flush=True)
    print(len(res), "works queried")


def cmd_web(args):
    """Wikisource search for each work (one request per work, 6 s apart); keeps titles with a year or an edition word."""
    f = OUT / "ws_probe.json"
    res = json.loads(f.read_text()) if f.exists() else {}
    for au, ti in WS_WORKS:
        key = f"{au}|{ti}"
        if key in res:
            continue
        q = urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": f'intitle:"{ti.split(",")[0]}" {au}',
                                    "srnamespace": "0|106", "srlimit": 10, "srprop": "size|wordcount", "format": "json"})
        d = get_json(f"{WS_API}?{q}", gap=6.0)
        if d is None:
            continue
        res[key] = [[x["title"], x["size"], x.get("wordcount")] for x in d.get("query", {}).get("search", [])]
        jdump(res, f)
        print(f"{ed.now()} {key}: {len(res[key])}", flush=True)
    print(len(res), "works queried")


WS_ROOTS = [
    "Pride and Prejudice (1813)", "Pride and Prejudice (1817)", "Ivanhoe (1820)", "Poems (Wordsworth, 1815)",
    "Keats; poems published in 1820", "The Wanderer (Burney)", "The Last of the Mohicans; a Narrative of 1757",
    "The Private Memoirs and Confessions of a Justified Sinner", "Nightmare Abbey", "Marriage (Ferrier)", "Table-Talk",
    "Confessions of an English Opium-Eater", "The Pioneers (Cooper)", "Emma (Austen)", "Mansfield Park", "Persuasion",
    "Northanger Abbey", "Sense and Sensibility", "The Lady of the Lake", "Marmion", "Lalla Rookh",
    "The Autobiography of Benjamin Franklin", "An Essay on the Principle of Population", "The Age of Reason",
    "Characters of Shakespear's Plays", "Castle Rackrent", "Biographia Literaria; or, Biographical Sketches of My Literary Life and Opinions",
    "The Excursion (Wordsworth)", "The Swiss Family Robinson - 1851", "German Popular Stories", "The Borough",
    "On the Principles of Political Economy, and Taxation", "Waverley Novels", "Don Juan (Byron)",
    "Guy Mannering", "Rob Roy (Scott)", "Old Mortality", "Kenilworth (Edinburgh, 1821)", "The Monastery (Scott, 1820)", "The Bride of Lammermoor", "The Last Man (Shelley), Second Edition", "The Last Man (Shelley)", "Belinda", "Headlong Hall", "Salmagundi (Irving)", "Bracebridge Hall", "Hobomok", "Pilot", "Thalaba the Destroyer", "Records of Woman: with Other Poems", "The Life of George Washington", "Wieland (McKay 1887)",
]


def cmd_wsdetail(args):
    """For each candidate Wikisource work: the first 1,500 characters of its root page (the header says which edition),
    and the number and total wikitext length of its subpages. Two requests per work, 6 s apart. Metadata only."""
    f = OUT / "ws_detail.json"
    res = json.loads(f.read_text()) if f.exists() else {}
    for root in WS_ROOTS:
        if root in res:
            continue
        q = urllib.parse.urlencode({"action": "query", "prop": "revisions|info", "rvprop": "content", "rvslots": "main",
                                    "titles": root, "format": "json", "redirects": 1})
        d = get_json(f"{WS_API}?{q}", gap=6.0)
        if d is None:
            continue
        pg = list(d["query"]["pages"].values())[0]
        txt = ""
        if pg.get("revisions"):
            txt = pg["revisions"][0]["slots"]["main"]["*"][:1500]
        title = pg.get("title", root)
        n, total, cont = 0, 0, {}
        while True:
            q = urllib.parse.urlencode({"action": "query", "generator": "allpages", "gapprefix": title + "/", "gapnamespace": 0,
                                        "gaplimit": 500, "prop": "info", "format": "json", **cont})
            d2 = get_json(f"{WS_API}?{q}", gap=6.0)
            if d2 is None:
                break
            for p_ in d2.get("query", {}).get("pages", {}).values():
                n += 1
                total += p_.get("length", 0)
            if "continue" in d2:
                cont = d2["continue"]
            else:
                break
        res[root] = {"title": title, "root_length": pg.get("length"), "root_head": txt, "n_subpages": n, "subpages_wikitext_bytes": total}
        jdump(res, f)
        print(f"{ed.now()} {root}: root {pg.get('length')} bytes, {n} subpages, {total} bytes", flush=True)
    print(len(res), "roots read")


# Works whose root page names no scan: the Index (scan) pages are looked up by a search of the Index namespace.
WS_INDEX_QUERIES = {
    "Pride and Prejudice (1813)": "intitle:Pride intitle:Prejudice 1813", "The Wanderer (Burney)": "intitle:Wanderer Burney",
    "Poems (Wordsworth, 1815)": "intitle:Wordsworth intitle:Poems 1815", "Castle Rackrent": "intitle:Castle intitle:Rackrent",
    "Table-Talk": "intitle:Table-Talk Hazlitt",
}
WS_WANT = ["Pride and Prejudice (1813)", "Pride and Prejudice (1817)", "Ivanhoe (1820)", "Poems (Wordsworth, 1815)",
           "The Wanderer (Burney)", "The Last of the Mohicans; a Narrative of 1757",
           "The Private Memoirs and Confessions of a Justified Sinner", "Nightmare Abbey", "Table-Talk",
           "Confessions of an English Opium-Eater", "The Pioneers (Cooper)", "Emma (Austen)", "Mansfield Park", "Persuasion",
           "Northanger Abbey", "Sense and Sensibility", "The Lady of the Lake", "Lalla Rookh", "Characters of Shakespear's Plays",
           "Castle Rackrent"]
WS_WANT2 = [r for r in WS_ROOTS[WS_ROOTS.index("Don Juan (Byron)") + 1:]]


def _api(params, gap=6.0):
    return get_json(f"{WS_API}?{urllib.parse.urlencode(params)}", gap=gap)


def _sum_pages(index_title):
    """Index:<name> -> (number of Page: pages, total wikitext bytes), by the API's page lengths (metadata only)."""
    name = index_title.split(":", 1)[1] if index_title.startswith("Index:") else index_title
    n, total, cont = 0, 0, {}
    while True:
        d = _api({"action": "query", "generator": "allpages", "gapprefix": name + "/", "gapnamespace": 104, "gaplimit": 500,
                  "prop": "info", "format": "json", **cont})
        if d is None:
            return None
        for p_ in d.get("query", {}).get("pages", {}).values():
            n += 1
            total += p_.get("length", 0)
        if "continue" in d:
            cont = d["continue"]
        else:
            return n, total


def cmd_wspages(args):
    """For the Wikisource works that name a scan: the Index pages of the same book (all volumes) and the total length
    of their Page: namespace wikitext, which is the transcribed text. Metadata requests only, 6 s apart."""
    det = json.loads((OUT / "ws_detail.json").read_text())
    f = OUT / "ws_pages.json"
    res = json.loads(f.read_text()) if f.exists() else {}
    for root in WS_WANT + WS_WANT2:
        if root in res:
            continue
        head = det.get(root, {}).get("root_head", "")
        names = set(m.strip() for m in re.findall(r'index\s*=\s*"?([^"|/]+?\.(?:djvu|pdf))"?', head))
        indexes = {}
        if root in WS_INDEX_QUERIES:
            d = _api({"action": "query", "list": "search", "srsearch": WS_INDEX_QUERIES[root], "srnamespace": 106, "srlimit": 20,
                      "format": "json"})
            for x in (d or {}).get("query", {}).get("search", []):
                names.add(x["title"].split(":", 1)[-1])
        stems = set()
        for nm in names:
            stems.add(re.split(r"[,(]?\s*(?:vol\.?|volume)\b", nm, flags=re.I)[0].strip(" ,.-") or nm)
        for st in sorted(stems):
            d = _api({"action": "query", "list": "allpages", "apprefix": st, "apnamespace": 106, "aplimit": 50, "format": "json"})
            for x in (d or {}).get("query", {}).get("allpages", []):
                indexes[x["title"]] = None
        for nm in names:
            indexes.setdefault("Index:" + nm, None)
        for t in sorted(indexes):
            r = _sum_pages(t)
            indexes[t] = r
        res[root] = {"indexes": {k: v for k, v in indexes.items()}}
        jdump(res, f)
        print(f"{ed.now()} {root}: {len(indexes)} index pages, {sum(v[1] for v in indexes.values() if v)} bytes", flush=True)
    print(len(res), "works done")


# ----------------------------------------------------------------------------------------------- manifest
# One row per candidate pair. ws_root: the Wikisource work page (read 2026-12-08); indexes: the scan (Index:) pages of
# the dated edition whose Page: wikitext would be fetched; gut: the held Gutenberg copy (a different or unverified
# edition); rel: what the transcriptions say about the editions (to be settled by the alignment in phase 2, not here).
CANDS = [
    dict(k="P01", work="Pride and Prejudice, by Jane Austen", year=1813, ws_root="Pride and Prejudice (1813)",
         indexes=["Index:Jane Austen, Pride and Prejudice (1st ed, 1813, vol 1).pdf", "Index:Jane Austen, Pride and Prejudice (1st ed, 1813, vol 2).pdf",
                  "Index:Jane Austen, Pride and Prejudice (1st ed, 1813, vol 3).pdf"], gut=[1342],
         rel="first edition 1813 against Gutenberg 1342 (a later, illustrated edition); the 1817 third edition is on Wikisource too (alternate, not counted)"),
    dict(k="P02", work="Ivanhoe, by Walter Scott", year=1820, ws_root="Ivanhoe (1820)",
         indexes=["Index:Ivanhoe (1820 Volume 1).pdf", "Index:Ivanhoe (1820 Volume 2).pdf", "Index:Ivanhoe (1820 Volume 3).pdf"], gut=[82],
         rel="first edition 1820 against Gutenberg 82 (later edition with notes); Gutenberg 63194 is a second later copy"),
    dict(k="P03", work="The Wanderer, by Fanny Burney", year=1814, ws_root="The Wanderer (Burney)",
         indexes=["Index:The Wanderer (1814 Volume %d).pdf" % i for i in range(1, 6)], gut=[37437, 37438, 37439, 37440, 37441],
         rel="first edition 1814; the five Gutenberg volumes may transcribe the same printing (two keyings of one edition: a floor on transcription drift, not an edition pair); check at alignment"),
    dict(k="P04", work="The Last of the Mohicans, by James Fenimore Cooper", year=1826, ws_root="The Last of the Mohicans; a Narrative of 1757",
         indexes=["Index:The last of the Mohicans (1826 Volume %d).djvu" % i for i in (1, 2, 3)], gut=[940, 27681],
         rel="London edition of 1826 (J. Miller) against two later Gutenberg copies"),
    dict(k="P05", work="The Private Memoirs and Confessions of a Justified Sinner, by James Hogg", year=1824, ws_root="The Private Memoirs and Confessions of a Justified Sinner",
         indexes=["Index:The private memoirs and confessions of a justified sinner (IA privatememoirsco00hoggrich)"], gut=[2276],
         rel="1824 printing against the Gutenberg copy (its edition not stated in the opening); may be the same text"),
    dict(k="P06", work="Nightmare Abbey, by Thomas Love Peacock", year=1818, ws_root="Nightmare Abbey",
         indexes=["Index:Nightmare Abbey (1818).djvu"], gut=[9909],
         rel="first edition 1818; Gutenberg 9909 states 1818 in its opening, so it may be the same printing"),
    dict(k="P07", work="Table-Talk, by William Hazlitt", year=1821, ws_root="Table-Talk",
         indexes=["Index:Table-Talk (1821).djvu", "Index:Table-Talk, vol. 2 (1822).djvu"], gut=[3020],
         rel="volume 1 of 1821 and volume 2 of 1822 against Gutenberg 3020 (a later edition)"),
    dict(k="P08", work="Confessions of an English Opium-Eater, by Thomas De Quincey", year=1823, ws_root="Confessions of an English Opium-Eater",
         indexes=["Index:Confessions of an English opium-eater (IA confessionsofeng00dequrich).pdf"], gut=[2040],
         rel="second edition of 1823 against Gutenberg 2040 (the London Magazine text of 1821, shorter)"),
    dict(k="P09", work="The Pioneers, by James Fenimore Cooper", year=1823, ws_root="The Pioneers (Cooper)",
         indexes=["Index:Pioneersorsource01cooprich.djvu"], gut=[2275],
         rel="1823 scan against Gutenberg 2275; only 472,316 bytes of Page: wikitext, under half the Gutenberg text's size: may be a partly transcribed first volume"),
    dict(k="P10", work="Emma, by Jane Austen", year=1816, ws_root="Emma (Austen)",
         indexes=["Index:Austen - Emma, vol. %s, 1816.djvu" % v for v in ("I", "II", "III")], gut=[158], rel="first edition 1816 against Gutenberg 158"),
    dict(k="P11", work="Mansfield Park, by Jane Austen", year=1814, ws_root="Mansfield Park",
         indexes=["Index:Austen - Mansfield Park, vol. %s, 1814.djvu" % v for v in ("I", "II", "III")], gut=[141],
         rel="first edition 1814 against Gutenberg 141 (its opening gives 1814 in a heading; edition not stated)"),
    dict(k="P12", work="Persuasion, by Jane Austen", year=1818, ws_root="Persuasion",
         indexes=["Index:Austen - Northanger Abbey. Persuasion, vol. III, 1818.djvu", "Index:Austen - Northanger Abbey. Persuasion, vol. IV, 1818.djvu"],
         gut=[105], rel="first edition 1818 (vols III-IV of the joint scan) against Gutenberg 105"),
    dict(k="P13", work="Northanger Abbey, by Jane Austen", year=1818, ws_root="Northanger Abbey",
         indexes=["Index:Austen - Northanger Abbey. Persuasion, vol. I, 1818.djvu", "Index:Austen - Northanger Abbey. Persuasion, vol. II, 1818.djvu"],
         gut=[121], rel="first edition 1818 (vols I-II of the joint scan) against Gutenberg 121"),
    dict(k="P14", work="Sense and Sensibility, by Jane Austen", year=1811, ws_root="Sense and Sensibility",
         indexes=["Index:Austen - Sense and Sensibility, vol. %s, 1811.djvu" % v for v in ("I", "II", "III")], gut=[161, 21839],
         rel="first edition 1811 against Gutenberg 21839 (1896 illustrated) and 161 (edition not stated)"),
    dict(k="P15", work="The Lady of the Lake, by Walter Scott", year=1810, ws_root="The Lady of the Lake",
         indexes=["Index:The Lady of the Lake - Scott (1810).djvu"], gut=[3011, 28287],
         rel="eighth edition 1810 (with Scott's notes) against two later school editions"),
    dict(k="P16", work="Lalla Rookh, by Thomas Moore", year=1817, ws_root="Lalla Rookh",
         indexes=["Index:Lalla Rookh - Moore - 1817.djvu"], gut=[76794], rel="first edition 1817 against Gutenberg 76794 (edition not stated)"),
    dict(k="P17", work="Characters of Shakespear's Plays, by William Hazlitt", year=1817, ws_root="Characters of Shakespear's Plays",
         indexes=["Index:William Hazlitt - Characters of Shakespear's Plays (1817).djvu"], gut=[5085],
         rel="1817 edition against Gutenberg 5085, which carries an 1817 title-page line and a modern introduction: may be the same printing"),
]
CANDS += [
    dict(k="P18", work="Old Mortality, by Walter Scott", year=1816, ws_root="Old Mortality",
         indexes=["Index:Tales of my landlord (Volume %d).djvu" % i for i in (2, 3, 4)], gut=[6941],
         rel="Tales of my Landlord, first series, volumes 2-4 of 1816 (volume 1 is The Black Dwarf, left out) against Gutenberg 6941 (a later edition with notes); which volumes hold Old Mortality is read from the novel's length, to be confirmed at alignment"),
    dict(k="P19", work="The Last Man, by Mary Shelley", year=1826, ws_root="The Last Man (Shelley), Second Edition",
         indexes=["Index:The last man (Second Edition 1826 Volume %d).djvu" % i for i in (1, 2, 3)], gut=[18247],
         rel="second edition 1826 (identical to the first apart from the title page, per Wikisource) against Gutenberg 18247"),
    dict(k="P20", work="Headlong Hall, by Thomas Love Peacock", year=1816, ws_root="Headlong Hall",
         indexes=["Index:Headlong Hall - Peacock (1816).djvu"], gut=[12803], rel="first edition 1816 against Gutenberg 12803 (edition not stated)"),
]
# Looked at and left out, with the reason.
LEFT_OUT = [
    ("Hobomok (1824, 316,543 bytes) and Records of Woman (1828, 248,891 bytes), Wikisource", "no held Gutenberg copy"),
    ("Guy Mannering 1815, Rob Roy 1818, Kenilworth 1821, The Monastery 1820, Wikisource", "root pages name no scan the API could resolve (some marked incomplete); worth a second look by hand"),
    ("The Bride of Lammermoor 1819, Wikisource", "four index pages that do not map cleanly onto volumes; left for a hand check"),
    ("The Life of George Washington (Marshall), Wikisource", "marked incomplete (volume 1 only)"),
    ("Poems, by William Wordsworth (1815), Wikisource, 2 volumes, 814,129 bytes of Page: wikitext", "no held Gutenberg book of the 1815 collection (8824 is the 1807 Poems in Two Volumes, 8905 and 8912 are Lyrical Ballads of 1800)"),
    ("Castle Rackrent, Wikisource (root dated 1800)", "its scan is the 1895 Macmillan edition, not a period printing"),
    ("Keats, poems published in 1820, Wikisource", "its scan is the 1909 Robertson edition"),
    ("Marmion, Wikisource", "its scan is the 1889 Bayne edition"),
    ("Marriage (Ferrier, 1818), Wikisource", "no scan named; text of unknown source"),
    ("An Essay on the Principle of Population, Wikisource (1798)", "printed before 1800"),
    ("Pride and Prejudice (1817), Wikisource", "same work as P01; kept as the alternate edition (715,066 bytes), not counted"),
    ("Gutenberg French Voltaire volumes of 1829 (4647 Zadig, 4650 Candide, 4651 L'Ingenu and others)", "French; 4650 is a volume of Beuchot's 1829 Oeuvres with its imprint, and its sibling copies are modern; held, not counted, listed as a reserve for a language-free stratum"),
]
# Pairs inside the held Gutenberg collection that the opening-imprint screen found (no download needed).
HELD = [dict(k="H01", work="Narrative of a Journey to the Shores of the Polar Sea, 1819-22, by John Franklin", year=1824,
             period_gut=[18979, 18985], other_gut=[13518], words=[84085, 90205, 173345],
             note="Gutenberg 18979 and 18985 print 'MDCCCXXIV' on their title pages (two volumes, 1824); the sibling 13518 (173,345 words) is a different Gutenberg book of the same work; its edition is not read; containment of the 1824 volumes in it is 0.96; an alignment may show the same printing")]

WS_BASE = "https://en.wikisource.org/wiki/"
LICENSE_WS = "Wikisource text: CC BY-SA 4.0 (Wikimedia Terms of Use); the underlying works are public domain (printed 1800-1830)"


def cmd_manifest(args):
    pages = json.loads((OUT / "ws_pages.json").read_text())
    G = {g["id"]: g for g in ed.gut_catalog()}
    rows, total_bytes, total_pages = [], 0, 0
    for c in CANDS:
        idx = pages[c["ws_root"]]["indexes"]
        sel = []
        for name in c["indexes"]:
            hit = [k for k in idx if k == name or (k.startswith(name) and "/" not in k[len(name):])]
            if len(hit) != 1 or idx[hit[0]] is None:
                raise SystemExit(f"index not found or not unique: {name} {hit}")
            sel.append((hit[0], idx[hit[0]][0], idx[hit[0]][1]))
        n = sum(x[1] for x in sel)
        b = sum(x[2] for x in sel)
        gw = sum(G[i]["n_words"] for i in c["gut"][:1] if c["k"] != "P03") or sum(G[i]["n_words"] for i in c["gut"])
        c.update(n_pages=n, bytes=b, requests=-(-n // 50) + len(sel), index_rows=sel, gut_words=gw, bytes_per_word=round(b / gw, 2),
                 gut_titles=[G[i]["title"] for i in c["gut"]])
        total_bytes += b
        total_pages += n
        rows.append(c)
    hdr = ["id", "work", "year", "source_site", "url", "filename", "format", "exact_size_bytes", "size_source", "n_page_pages",
           "n_requests", "text_quality", "align_against_gutenberg_ids", "edition_relation", "license", "notes"]
    lines = ["\t".join(hdr)]
    for c in rows:
        url = WS_BASE + urllib.parse.quote(c["ws_root"].replace(" ", "_"), safe="_(),;'-:")
        fmt = "MediaWiki wikitext of the Page: namespace pages of " + "; ".join(x[0] for x in c["index_rows"])
        lines.append("\t".join(str(v) for v in [
            c["k"], c["work"], c["year"], "en.wikisource.org", url, f"pairs_more/{c['k']}.json", fmt, c["bytes"],
            "MediaWiki API prop=info length summed over the Page: pages of the named Index pages, 2026-12-08 (wikitext bytes; the response adds JSON overhead)",
            c["n_pages"], c["requests"], "human-proofread from page scans (ProofreadPage); per-page quality levels not read",
            " ".join(str(i) for i in c["gut"]), c["rel"], LICENSE_WS,
            "fetch by action=query&prop=revisions&rvprop=content, 50 titles per request, 6 s apart; held Gutenberg copy needs no download"]))
    (ROOT / "data/raw/pairs_more.planned_manifest.tsv").write_text("\n".join(lines) + "\n")
    out = {"candidates": rows, "held_pairs": HELD, "left_out": LEFT_OUT, "total_bytes": total_bytes, "total_page_pages": total_pages,
           "total_requests": sum(c["requests"] for c in rows)}
    sib = OUT / "siblings.json"
    scr = OUT / "screen.jsonl"
    nread = sum(1 for _ in open(scr)) if scr.exists() else 0
    out["gutenberg_screen"] = {"books_read": nread, "books_with_20k_words": 53574,
                               "flagged_loose": sum(1 for x in open(scr) if json.loads(x)["ev"]) if scr.exists() else 0}
    if sib.exists():
        sj = json.loads(sib.read_text())
        out["gutenberg_screen"]["flagged_strict_with_sibling"] = len(sj)
        out["gutenberg_screen"]["sibling_containment_ge_0.5"] = [[o["id"], o["title"], o["containment_in_union"]] for o in sj if o["containment_in_union"] >= 0.5]
    jdump(out, ROOT / "results/pairs_more.json")
    print(len(rows), "candidate pairs;", total_page_pages if False else total_pages, "Page: pages;", total_bytes, "bytes")


RAW = ROOT / "data/raw/pairs_more"
FETCHED = ROOT / "data/raw/pairs_more.fetched.tsv"


def _log_fetch(row):
    new = not FETCHED.exists()
    with open(FETCHED, "a") as f:
        if new:
            f.write("date_utc\tid\turl\tlocal_path\tbytes\texpected_bytes\tsha256\tnote\n")
        f.write("\t".join(str(x) for x in row) + "\n")


def _get_raw(params, tries=6):
    url = f"{WS_API}?{urllib.parse.urlencode(params)}"
    for k in range(tries):
        polite(url, 6.0)
        r = subprocess.run(["curl", "-sS", "--compressed", "--max-time", "90", "-A", UA, url], capture_output=True)
        data = r.stdout
        if r.returncode == 0 and data[:1] == b"{" and data.rstrip()[-1:] == b"}":
            try:
                json.loads(data)
                return url, data, hashlib.sha256(data).hexdigest()
            except ValueError:
                pass
        print(f"{ed.now()} retry {k + 1} rc={r.returncode} {len(data)} bytes {r.stderr[:80]!r}", flush=True)
        time.sleep(8 * (k + 1))
    return url, None, None


def cmd_fetch(args):
    """Phase 2 download (approved 2026-12-08): the Page: wikitext of the 20 Wikisource works of the manifest.
    Page titles from the API (list=allpages), then 50 titles per request. Resumable: a batch file that exists is skipped."""
    d = json.loads((ROOT / "results/pairs_more.json").read_text())
    RAW.mkdir(parents=True, exist_ok=True)
    for c in d["candidates"]:
        if args and c["k"] not in args:
            continue
        wd = RAW / c["k"]
        wd.mkdir(exist_ok=True)
        tf = wd / "titles.json"
        if tf.exists():
            titles = json.loads(tf.read_text())
        else:
            titles = {}
            for name, n, b in c["index_rows"]:
                nm = name.split(":", 1)[1]
                cont, lst = {}, []
                while True:
                    url, data, sha = _get_raw({"action": "query", "list": "allpages", "apprefix": nm + "/", "apnamespace": 104,
                                               "aplimit": 500, "format": "json", **cont})
                    if data is None:
                        raise SystemExit("title list failed " + name)
                    j = json.loads(data)
                    lst += [x["title"] for x in j["query"]["allpages"]]
                    _log_fetch([ed.now(), c["k"], url[:200], "(title list)", len(data), "", sha, "list=allpages"])
                    if "continue" in j:
                        cont = j["continue"]
                    else:
                        break
                lst.sort(key=lambda t: int(re.search(r"/(\d+)$", t).group(1)) if re.search(r"/(\d+)$", t) else 10**9)
                titles[name] = lst
            tf.write_text(json.dumps(titles, indent=1))
        n_batch = 0
        for name, lst in titles.items():
            for i in range(0, len(lst), 50):
                bf = wd / f"{re.sub(r'[^A-Za-z0-9]+', '_', name)[-60:]}_{i // 50:03d}.json"
                if bf.exists():
                    continue
                url, data, sha = _get_raw({"action": "query", "prop": "revisions", "rvprop": "content", "rvslots": "main",
                                           "titles": "|".join(lst[i:i + 50]), "format": "json", "formatversion": 2})
                if data is None:
                    print("FAILED", c["k"], name, i, flush=True)
                    continue
                bf.write_bytes(data)
                _log_fetch([ed.now(), c["k"], url[:120] + "...", str(bf.relative_to(ROOT)), len(data), "", sha, f"{len(lst[i:i + 50])} titles"])
                n_batch += 1
        print(f"{ed.now()} {c['k']} done: {n_batch} new batches", flush=True)
    print("fetch done")



# ============================================================================================ phase 2
from datetime import datetime

import numpy as np

CACHE = OUT / "cache"
FROZEN3 = OUT / "frozen.json"
LOG3 = OUT / "run.log"
ALIGN3 = OUT / "align.jsonl"
TRIALS3 = OUT / "power" / "trials.jsonl"

# Pairs whose Gutenberg copy may be a second keying of the same printing (decided from the metadata of phase 1, before any
# alignment): they are reported as their own row and kept out of the primary new-pair row.
SAME_PRINTING_SUSPECT = ["P03", "P05", "P06", "P11", "P17"]
OWN_ROW = {"P09": "partly transcribed scan (472,316 bytes for a 172,360-word book)", "H01": "held Gutenberg pair, edition relation unchecked"}

PLAN3 = {
    "name": "M8.68 phase 2: the new keyed 1800-1830 pairs (Wikisource scans against held Gutenberg copies)",
    "approval": "approved 2026-12-08 (scope: the 20 Wikisource works of data/raw/pairs_more.planned_manifest.tsv)",
    "candidates": "P01-P20 of results/pairs_more.json (Wikisource Page: text of the scans named there, volumes in the manifest order, against the held Gutenberg ids; imprint year = the printing named) and H01 (Gutenberg 18979+18985 against 13518, held)",
    "period_text": "Page: wikitext of the named Index pages, pages in numeric order; text outside <noinclude>; <ref> notes, comments, tags and layout templates dropped; text-bearing templates keep their last positional argument; {{hws|a|b}} keeps b and {{hwe}} is dropped; [[a|b]] keeps b; HTML entities unescaped; pages joined by a newline, volumes by a blank line. The cleaner is clean_wikitext in beale/m868_pairs_more.py, frozen with this plan",
    "classes": {"primary": "accepted pairs not in same_printing_suspect and not in own_row",
                "same_printing_suspect": SAME_PRINTING_SUSPECT, "own_row": OWN_ROW,
                "rule": "suspects, The Pioneers (P09), H01 and every pair failing acceptance are reported as their own rows and never pooled into the primary new-pair row; sensitivity rows add the accepted suspects"},
    "acceptance": "as M8.26 and M8.58: at least 70% of the period body's words inside aligned runs under both hyphen conventions; an aligned body of at least 20,000 words; one pair per Gutenberg id and per work; a pair is dropped if a Gutenberg id of its copy is already an old keyed pair of results/edition_drift.md or of M8.58's accepted K pairs",
    "power": "the frozen 2 x 2 x 2 design of results/edition_drift.md, unchanged (edition_drift.run_unit, detected, CELLS; gain thresholds 3.71 B3 and 3.59 B1 part 2; z 7.0; window 12; top 3); 12 units per accepted pair and target (units 0-3 are arm A); seed 2026120868; pair index = position among the accepted pairs of the new list",
    "statistics": "as M8.58: rate k/n over trials, Wilson 95%, pair-clustered percentile bootstrap 10,000 draws seed 2026120870 (difference seed 2026120871), conservative = wider of the two; bands per results/acceptance_rule.md C (0.80 or more closed, 0.50-0.80 evidence against, under 0.50 too weak to decide); too thin = under 10 pairs",
    "rows": ["new primary pairs alone, arm A and B", "restated 1800-1849 = old 11 + M8.58's 6 + new primary, arm A and B, and the editions-to-1849 aggregate (arm A)",
             "sensitivity: restated plus the accepted suspects; suspects alone", "own rows: P09, H01, failures (alignment numbers only unless accepted)",
             "difference of the new primary pairs from the restated 17, headline cell", "drift (events per 10 words, both hyphen conventions) for each group"],
    "decision_rules": {
        "R1": "before anything else, the 17-pair restated row must reproduce from stored trials: B3 arm A 39/68 and arm B 103/204, B1 part 2 3/68 and 10/204; editions to 1849 116/324 and 10/324",
        "D1": "a restated row is usable alone for a target if it has at least 10 pairs and its band is determined (whole conservative interval in one band) in both arms",
        "D3": "the restated 1800-1849 headline rate moves for a target if it differs from the M8.58 restated rate (B3 0.57 arm A, 0.50 arm B; B1 part 2 0.04, 0.05) by at least 0.10 (B3) or 0.04 (B1 part 2) and that rate lies outside the new conservative interval",
        "B3_band_question": "report what the B3 1800-1849 arm A and arm B bands are with the new pairs, and the number of additional pairs at the observed spread that would put the whole interval in one band (descriptive, from the pair-clustered variance)"},
    "not_done": ["no real cipher is scored", "no shared module is edited", "no threshold is re-estimated", "no ledger, plan, verdict or page edit"],
}


def plan3_hash():
    return hashlib.sha256(json.dumps(PLAN3, sort_keys=True, default=str).encode()).hexdigest()


def log3(msg):
    line = f"{ed.now()} {msg}"
    print(line, flush=True)
    with open(LOG3, "a") as fh:
        fh.write(line + "\n")


_DROP_T = {"dhr", "ppb", "page break", "pagebreak", "rule", "hr", "clear", "nop", "brn", "-", "asterism", "smallrefs", "reflist", "rh", "rf",
           "ts", "bar", "tnav", "gap", "ditto", "dotted toc line", "dotted toc page listing", "toc", "anchor", "pbr", "padded page break",
           "default layout", "pd-old", "pd-us", "textquality", "incomplete", "similar", "other versions", "wikipedia", "wp link", "fqm", "lqm", "ellipsis"}
_FIRST_T = {"dropinitial", "di", "drop initial", "dropcap", "initial", "hws", "sic", "sp", "typo"}


def _tpl(m):
    parts = m.group(1).split("|")
    name = parts[0].strip().lower()
    args = [a for a in parts[1:] if "=" not in a.split("{")[0] or a.strip().startswith("=")]
    if name in _DROP_T or name.startswith("page"):
        return ""
    if name in ("hws", "hyphenated word start"):
        return parts[2].strip() if len(parts) > 2 else (parts[1].strip() if len(parts) > 1 else "")
    if name in ("hwe", "hyphenated word end"):
        return ""
    if name in _FIRST_T:
        return parts[1] if len(parts) > 1 else ""
    pos = [a for a in parts[1:] if "=" not in a]
    return pos[-1] if pos else ""


def clean_wikitext(wt):
    s = re.sub(r"<noinclude>.*?</noinclude>", "", wt, flags=re.S)
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    s = re.sub(r"<ref\b[^>]*?/>", "", s)
    s = re.sub(r"<ref\b[^>]*>.*?</ref>", "", s, flags=re.S)
    s = re.sub(r"<br\s*/?>", " ", s, flags=re.I)
    for _ in range(12):
        t = re.sub(r"\{\{([^{}]*)\}\}", _tpl, s)
        if t == s:
            break
        s = t
    s = re.sub(r"\[\[(?:File|Image|Category):[^\]]*\]\]", "", s, flags=re.I)
    s = re.sub(r"\[\[[^\]|]*\|([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"\[\[([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"\[https?://\S+ ([^\]]*)\]", r"\1", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"'{2,}", "", s)
    s = re.sub(r"^\{\|.*$|^\|[-}+].*$|^[|!]\s*", "", s, flags=re.M)
    s = html.unescape(s).replace(" ", " ")
    return re.sub(r"[ \t]+", " ", s).strip()


def read_batches(k):
    """-> {title: wikitext} from the raw batch files of pair k."""
    out = {}
    for f in sorted((RAW / k).glob("*.json")):
        if f.name == "titles.json":
            continue
        j = json.loads(f.read_text())
        for pg in j.get("query", {}).get("pages", []):
            rv = pg.get("revisions")
            if rv:
                out[pg["title"]] = rv[0]["slots"]["main"]["content"]
    return out


def build_texts(d):
    T = CACHE / "text"
    T.mkdir(parents=True, exist_ok=True)
    G = {g["id"]: g for g in ed.gut_catalog()}
    need = sorted({i for c in d["candidates"] for i in c["gut"]} | set(d["held_pairs"][0]["period_gut"]) | set(d["held_pairs"][0]["other_gut"]))
    todo = [i for i in need if not (T / f"pg{i}.txt").exists()]
    by_shard = defaultdict(list)
    for i in todo:
        by_shard[(G[i].get("source"), G[i].get("file") if G[i].get("source") else None)].append(G[i])
    for key, recs in sorted(by_shard.items(), key=str):
        for gid, body in ed.load_gut(recs).items():
            (T / f"pg{gid}.txt").write_text(body, encoding="utf-8")
    gj = lambda ids: "\n\n".join((T / f"pg{i}.txt").read_text(encoding="utf-8") for i in ids)  # noqa: E731
    stats = {}
    for c in d["candidates"]:
        pages = read_batches(c["k"])
        titles = json.loads((RAW / c["k"] / "titles.json").read_text())
        vols, miss = [], 0
        for name, _n, _b in c["index_rows"]:
            parts = []
            for t in titles[name]:
                if t in pages:
                    parts.append(clean_wikitext(pages[t]))
                else:
                    miss += 1
            vols.append("\n".join(x for x in parts if x))
        (T / f"{c['k']}_period.txt").write_text("\n\n".join(vols), encoding="utf-8")
        (T / f"{c['k']}_gut.txt").write_text(gj(c["gut"]), encoding="utf-8")
        stats[c["k"]] = {"pages_expected": c["n_pages"], "pages_with_text": sum(1 for n, *_ in c["index_rows"] for t in titles[n] if t in pages), "missing": miss,
                      "pagequality_levels": dict(Counter(re.findall(r'pagequality level="(\d)"', " ".join(pages.values()))))}
    h = d["held_pairs"][0]
    (T / "H01_period.txt").write_text(gj(h["period_gut"]), encoding="utf-8")
    (T / "H01_gut.txt").write_text(gj(h["other_gut"]), encoding="utf-8")
    return stats


def items3(d):
    its = [{"pid": c["k"], "work": c["work"], "year": c["year"], "gut_ids": c["gut"], "cls": "WS"} for c in d["candidates"]]
    h = d["held_pairs"][0]
    its.append({"pid": "H01", "work": h["work"], "year": h["year"], "gut_ids": h["other_gut"], "cls": "H"})
    return its


def check_frozen3():
    if not FROZEN3.exists():
        sys.exit("frozen.json missing: run freeze and commit it first")
    if json.loads(FROZEN3.read_text())["plan_sha256"] != plan3_hash():
        sys.exit("the plan differs from frozen.json: record a dated deviation instead of editing it")


def cmd_freeze(args):
    if FROZEN3.exists() and "--force" not in args:
        sys.exit("already frozen")
    if ALIGN3.exists() or TRIALS3.exists():
        sys.exit("alignment or trials exist: cannot freeze")
    now = datetime.now().isoformat(timespec="seconds")
    jdump({"frozen_at": now, "plan_sha256": plan3_hash(), "plan": PLAN3}, FROZEN3)
    print("frozen", now, plan3_hash()[:12])


def cmd_align(args):
    check_frozen3()
    d = json.loads((ROOT / "results/pairs_more.json").read_text())
    stats = build_texts(d)
    jdump(stats, OUT / "text_stats.json")
    (CACHE / "align").mkdir(parents=True, exist_ok=True)
    done = {json.loads(x)["pid"] for x in open(ALIGN3)} if ALIGN3.exists() else set()
    T = CACHE / "text"
    for it in items3(d):
        if it["pid"] in done:
            continue
        t0 = time.time()
        rec = {k: it[k] for k in ("pid", "work", "year", "gut_ids", "cls")}
        try:
            summ, arrs = ed.align_pair((T / f"{it['pid']}_period.txt").read_text(encoding="utf-8"), (T / f"{it['pid']}_gut.txt").read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            rec["error"] = repr(e)[:300]
            summ = None
        if summ:
            rec["drift"] = summ
            np.savez_compressed(CACHE / "align" / f"{it['pid']}.npz", **{f"ma_{k}": v[0].astype(np.int32) for k, v in arrs.items()},
                                **{f"ev_{k}": v[1] for k, v in arrs.items()})
        rec["secs"] = round(time.time() - t0, 1)
        with open(ALIGN3, "a") as fh:
            fh.write(json.dumps(rec, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n")
        dd = (summ or {}).get("h1", {})
        log3(f"align {it['pid']} {rec['secs']} s body {dd.get('n_body_words')} in_runs {dd.get('share_words_in_runs', 0):.3f} ev/10w {dd.get('events_per_10_words', 0):.4f}")
    print("align done")


def accept3(d):
    recs = {json.loads(x)["pid"]: json.loads(x) for x in open(ALIGN3)}
    old = json.loads((ed.OUT / "pairs.json").read_text())["pairs"]
    old_g = {p["gutenberg"]["id"] for p in old if p["stratum"] == "keyed"}
    p2 = json.loads((ROOT / "data/derived/pairs_1800_1830/pairs2.json").read_text())["K"]
    for p in p2:
        old_g |= set(p["gutenberg"].get("ids", []))
    verdicts, ok = [], []
    for it in items3(d):
        r = recs.get(it["pid"])
        dr = (r or {}).get("drift")
        v = {"pid": it["pid"], "work": it["work"], "year": it["year"]}
        if not dr:
            v.update(accepted=False, reason="no alignment body")
        else:
            share = min(dr[k]["share_words_in_runs"] for k in dr)
            words = min(dr[k]["n_body_words"] for k in dr)
            v.update(share_in_runs=round(share, 4), body_words=int(words), events_per_10_words_h1=round(dr["h1"]["events_per_10_words"], 4),
                     events_per_10_words_hs=round(dr["hs"]["events_per_10_words"], 4))
            if share < ed.MIN_IN_RUNS:
                v.update(accepted=False, reason=f"share of the period body in aligned runs {share:.3f} is under {ed.MIN_IN_RUNS}")
            elif words < MIN_WORDS:
                v.update(accepted=False, reason=f"aligned body {words} words is under {MIN_WORDS}")
            elif it["pid"] != "H01" and any(g in old_g for g in it["gut_ids"]):
                v.update(accepted=False, reason="a Gutenberg id of this copy is already a keyed pair")
            else:
                v["accepted"] = True
        v["class"] = ("own_row" if it["pid"] in OWN_ROW else "same_printing_suspect" if it["pid"] in SAME_PRINTING_SUSPECT else "primary")
        verdicts.append(v)
        if v["accepted"]:
            ok.append((it, r, v))
    # one pair per Gutenberg id and per work (largest aligned body wins)
    seen, keep = set(), []
    for it, r, v in sorted(ok, key=lambda x: -x[2]["body_words"]):
        key = (it["gut_ids"][0],)
        if key in seen:
            v.update(accepted=False, reason="same Gutenberg id as a larger accepted pair")
            continue
        seen.add(key)
        keep.append((it, r, v))
    order = {it["pid"]: n for n, it in enumerate(items3(d))}
    keep.sort(key=lambda x: order[x[0]["pid"]])
    return keep, verdicts


def pair_dict3(it, r, idx):
    dr = r["drift"]
    T = (CACHE / "text").relative_to(ROOT)
    keep = ("body_a", "body_b", "n_body_words", "share_words_in_runs", "n_events", "events_per_10_words", "size_mix", "first_letter_differs",
            "first_letter_differs_same_offset_gaps", "windows", "n_words_a", "n_words_b")
    return {"pid": it["pid"], "index": idx, "work": it["work"], "stratum": "keyed", "class": it["cls"], "period_bin": "1800-1849",
            "period": {"doc": it["pid"], "year": it["year"], "source": "wikisource" if it["cls"] == "WS" else "gutenberg", "title": it["work"]},
            "gutenberg": {"id": it["pid"], "ids": it["gut_ids"], "title": it["work"]},
            "cached_text": {"period": str(T / f"{it['pid']}_period.txt"), "gutenberg": str(T / f"{it['pid']}_gut.txt")},
            "alignment": {"arrays": str((CACHE / "align" / f"{it['pid']}.npz").relative_to(ROOT)),
                          **{k: {x: dr[k][x] for x in keep if x in dr[k]} for k in dr}},
            "events_per_10_words": {"hyphen_one_word": dr["h1"]["events_per_10_words"], "hyphen_two_words": dr["hs"]["events_per_10_words"]}}


def cmd_power(args):
    check_frozen3()
    from beale.ngram import to_idx
    d = json.loads((ROOT / "results/pairs_more.json").read_text())
    keep, verdicts = accept3(d)
    pairs = [pair_dict3(it, r, i) for i, (it, r, v) in enumerate(keep)]
    for p, (it, r, v) in zip(pairs, keep):
        p["row_class"] = v["class"]
    jdump({"written": ed.now(), "plan_sha256": plan3_hash(), "verdicts": verdicts, "pairs": pairs}, OUT / "pairs.json")
    log3(f"accepted {len(pairs)} of {len(verdicts)}: " + ", ".join(p["pid"] for p in pairs))
    (OUT / "power").mkdir(exist_ok=True)
    done = set()
    if TRIALS3.exists():
        for ln in open(TRIALS3):
            try:
                r = json.loads(ln)
                done.add((r["pair"], r["target"], r["unit"]))
            except ValueError:
                pass
    T = ed._targets()
    lc = {}

    def letters_of(q):
        if q not in lc:
            if len(lc) > 20:
                lc.clear()
            lc[q] = to_idx((ROOT / pairs[q]["cached_text"]["gutenberg"]).read_text(encoding="utf-8"))
        return lc[q]

    n = 0
    for idx, p in enumerate(pairs):
        P = None
        for t in ed.TARGETS:
            for u in range(12):
                if (idx, t, u) in done:
                    continue
                if (OUT / "STOP").exists():
                    log3("STOP file: stopping")
                    return
                P = P or ed.PairData(p, idx)
                t1 = time.time()
                rec = ed.run_unit(P, t, T[t], u, letters_of, len(pairs), seed=2026120868)
                rec["pid"] = p["pid"]
                rec["secs"] = round(time.time() - t1, 1)
                with open(TRIALS3, "a") as fh:
                    fh.write(json.dumps(rec) + "\n")
                n += 1
                if n % 12 == 0:
                    log3(f"power pair {idx}/{len(pairs)} {p['pid']} {t} u{u} {rec['secs']} s")
    log3(f"power done: {n} new units")



def _sub(arr, idx):
    return {"pids": [arr["pids"][i] for i in idx], "years": [arr["years"][i] for i in idx], "n": arr["n"][idx],
            "k": {c: v[idx] for c, v in arr["k"].items()}}


def cmd_analyze(args):
    check_frozen3()
    import beale.m849_drift_by_period as bp
    import beale.m858_pairs_1800_1830 as m8
    P = json.loads((OUT / "pairs.json").read_text())
    pairs, verdicts = P["pairs"], P["verdicts"]
    H, cells, targets = bp.HEADLINE, bp.CELLS, list(ed.TARGETS)
    draws, seed, seed2 = 10_000, 2026120870, 2026120871
    rows3 = m8.read_jsonl(TRIALS3)
    rows_old = ed.read_trials()
    assert len(rows_old) == 1512
    dataA = bp.collect(rows_old, lambda r: r["unit"] < ed.UNITS_PER_PAIR)
    dataB = bp.collect(rows_old, lambda r: True)
    P858 = json.loads((ROOT / "data/derived/pairs_1800_1830/pairs2.json").read_text())
    K858 = P858["K"]
    r858 = m8.read_jsonl(m8.TRIALS_K)
    A8 = m8.pair_arrays(r858, K858, lambda r: r["unit"] < 4, cells, targets)
    B8 = m8.pair_arrays(r858, K858, lambda r: True, cells, targets)
    base_A, base_B = m8.extend(dataA, A8, K858), m8.extend(dataB, B8, K858)
    rep = {"ok": True, "checks": []}
    for t, a, b, a2, b2 in (("B3", (39, 68), (103, 204), 116, 324), ("B1_part2", (3, 68), (10, 204), 10, 324)):
        ka, na, _ = bp.group_counts(base_A[t], "1800-1849", H)
        kb, nb, _ = bp.group_counts(base_B[t], "1800-1849", H)
        ke, ne, _ = bp.group_counts(base_A[t], "to1849", H)
        for lab, got, want in (("1800-1849 arm A", (ka, na), a), ("1800-1849 arm B", (kb, nb), b), ("editions to 1849 arm A", (ke, ne), (a2, b2))):
            ok = tuple(got) == tuple(want)
            rep["checks"].append({"target": t, "row": lab, "got": list(got), "want": list(want), "ok": ok})
            rep["ok"] &= ok
    A = m8.pair_arrays(rows3, pairs, lambda r: r["unit"] < 4, cells, targets)
    B = m8.pair_arrays(rows3, pairs, lambda r: True, cells, targets)
    cls = [p["row_class"] for p in pairs]
    ix = lambda c: [i for i, x in enumerate(cls) if x == c]  # noqa: E731
    pri, sus, own = ix("primary"), ix("same_printing_suspect"), ix("own_row")
    pid = [p["pid"] for p in pairs]
    res = {"status": "done", "written": datetime.now().isoformat(timespec="seconds"), "plan_sha256": plan3_hash(), "reproduction": rep,
           "verdicts": verdicts, "accepted": pid, "classes": {"primary": [pid[i] for i in pri], "suspect": [pid[i] for i in sus], "own": [pid[i] for i in own]},
           "bootstrap": {"draws": draws, "seed": seed, "seed_difference": seed2}, "power": {}, "drift": {}}
    pw = res["power"]

    def alone(idx, arr, t):
        if not idx:
            return None
        a = _sub(arr[t], idx)
        return m8.block(a["n"], a["k"], draws, seed, H)
    for name, idx in (("new_primary", pri), ("suspects", sus), ("primary_plus_suspects", pri + sus)):
        pw[name] = {"arm_A": {t: alone(idx, A, t) for t in targets}, "arm_B": {t: alone(idx, B, t) for t in targets}}
    pw["own_rows"] = {pid[i]: {t: alone([i], B, t) for t in targets} for i in own}
    which_pri = {pid[i] for i in pri}
    which_all = {pid[i] for i in pri + sus}
    for name, which in (("restated_primary", which_pri), ("restated_plus_suspects", which_all)):
        eA, eB = m8.extend(base_A, A, pairs, which), m8.extend(base_B, B, pairs, which)
        pw[name] = {"arm_A": bp.analyse_arm(eA, draws, seed, ["1800-1849", "to1849"]), "arm_B": bp.analyse_arm(eB, draws, seed, ["1800-1849"])}
    pw["restated_M858_17"] = {"arm_A": bp.analyse_arm(base_A, draws, seed, ["1800-1849", "to1849"]), "arm_B": bp.analyse_arm(base_B, draws, seed, ["1800-1849"])}
    pw["new_primary_minus_restated17"] = {}
    for arm, bb, new in (("arm_A", base_A, A), ("arm_B", base_B, B)):
        pw["new_primary_minus_restated17"][arm] = {}
        for t in targets:
            e = bb[t]["1800-1849"]
            a = _sub(new[t], pri) if pri else None
            if a is not None:
                pw["new_primary_minus_restated17"][arm][t] = m8.diff_block(a["n"], a["k"][H], e["n"], e["k"][H], draws, seed, seed2)
    # drift pools (events per 10 words), both conventions
    old_all = ed.load_pairs(power_only=False)
    old_pairs = [x for x in old_all if x["stratum"] == "keyed" and x["period_bin"] == "1800-1849"]
    grp = {"new_primary": [pairs[i] for i in pri], "suspects": [pairs[i] for i in sus], "own_rows": [pairs[i] for i in own],
           "M858_K": K858, "old_11": old_pairs, "restated_17": old_pairs + K858, "restated_17_plus_primary": old_pairs + K858 + [pairs[i] for i in pri],
           "restated_17_plus_primary_and_suspects": old_pairs + K858 + [pairs[i] for i in pri + sus]}
    for conv in ("h1", "hs"):
        res["drift"][conv] = {}
        for k, L in grp.items():
            r = ed._pool_drift(L, conv) if L else None
            if r is not None:
                x = np.array([q["alignment"][conv]["events_per_10_words"] for q in L])
                r["share_of_pairs_above_beale_0.062"] = round(float((x > 5 / 81).mean()), 3)
                r["median_pair"] = round(float(np.median(x)), 4)
                r["n_pairs"] = len(L)
            res["drift"][conv][k] = r
    res["per_pair"] = {"events_per_10_words_h1": {p["pid"]: round(p["events_per_10_words"]["hyphen_one_word"], 4) for p in pairs},
                       "B3_rate_arm_B": {pid[i]: round(float(B["B3"]["k"][H][i] / B["B3"]["n"][i]), 3) for i in range(len(pairs))},
                       "B1p2_rate_arm_B": {pid[i]: round(float(B["B1_part2"]["k"][H][i] / B["B1_part2"]["n"][i]), 3) for i in range(len(pairs))}}
    # decisions
    ref = {"arm_A": {"B3": 0.57, "B1_part2": 0.04}, "arm_B": {"B3": 0.50, "B1_part2": 0.05}}
    dec = {"R1_reproduction_ok": rep["ok"]}
    for t in targets:
        rA = pw["restated_primary"]["arm_A"][t]["groups"]["1800-1849"]
        rB = pw["restated_primary"]["arm_B"][t]["groups"]["1800-1849"]
        cA, cB = rA["cells"][H], rB["cells"][H]
        d = {"pairs_in_row": rA["pairs"], "D1_usable_alone": bool(rA["pairs"] >= 10 and cA["band_determined"] and cB["band_determined"])}
        for arm, c in (("arm_A", cA), ("arm_B", cB)):
            lo, hi = c["conservative95"]
            r0 = ref[arm][t]
            d[arm] = {"rate": c["p"], "conservative95": c["conservative95"], "band_interval": c["band_interval"], "determined": c["band_determined"],
                      "M858_rate": r0, "difference": round(c["p"] - r0, 4),
                      "moves": bool(abs(c["p"] - r0) >= DELTA3[t] and not (lo <= r0 <= hi))}
        # pairs needed to put the whole interval in one band (descriptive): per-pair rates of the restated row, arm A
        e = (extend_rates(base_A, A, pairs, which_pri, t, H))
        d["pairs_needed_for_one_band_arm_A"] = pairs_needed(e)
        e = (extend_rates(base_B, B, pairs, which_pri, t, H))
        d["pairs_needed_for_one_band_arm_B"] = pairs_needed(e)
        dec[t] = d
    res["decisions"] = dec
    jdump(res, OUT / "analysis.json")
    print("analysis written")


DELTA3 = {"B3": 0.10, "B1_part2": 0.04}


def extend_rates(base, new, pairs, which, t, H):
    e = base[t]["1800-1849"]
    keep = [i for i, p in enumerate(pairs) if p["pid"] in which]
    n = np.concatenate([e["n"], new[t]["n"][keep]])
    k = np.concatenate([e["k"][H], new[t]["k"][H][keep]])
    return n, k


def pairs_needed(nk):
    """Descriptive: with the pair-to-pair spread of this row, how many pairs of 12 (or 4) units would put the 95% interval
    on one side of the nearest band edge (0.5 or 0.8). Normal approximation on pair rates, not a bootstrap."""
    n, k = nk
    r = k / n
    m, p = len(r), float(k.sum() / n.sum())
    sd = float(np.std(r, ddof=1))
    edge = min((0.5, 0.8), key=lambda x: abs(p - x))
    gap = abs(p - edge)
    need = int(np.ceil((1.96 * sd / gap) ** 2)) if gap > 0 else None
    return {"pairs_now": m, "rate": round(p, 3), "pair_sd": round(sd, 3), "nearest_band_edge": edge, "gap": round(gap, 3), "pairs_for_interval_clear_of_edge": need}


def cmd_report(args):
    d = json.loads((ROOT / "results/pairs_more.json").read_text())
    g = d["gutenberg_screen"]
    L = []
    w = L.append
    nw = len(d["candidates"])
    w("Status: phase 1 done, manifest only (2026-12-08). M8.68, H286. Nothing was downloaded; awaiting approval for the Wikisource fetch below.")
    w("")
    w("# More keyed edition pairs printed 1800-1830: candidates and a download manifest (phase 1)")
    w("")
    w("## Where we landed")
    w("")
    w(f"- **{nw + len(d['held_pairs'])} new candidate pairs, which with the 17 already measured make {17 + nw + len(d['held_pairs'])}** (the brief asks for 30 or more). {nw} need a fetch from Wikisource; {len(d['held_pairs'])} sits wholly inside the held Gutenberg collection. These are candidates: the acceptance rule (70% of the period body in aligned runs, 20,000 aligned words, one pair per work) will drop some, and about five of the {nw} may be two keyings of one printing (see the table). With the 17 and a 25% loss the count is still about 30.".replace("{nw}", str(nw)))
    w(f"- **The fetch:** {nw} Wikisource works, {d['total_page_pages']:,} Page: namespace pages, **{d['total_bytes']:,} bytes** of wikitext by the API's own page lengths (14.1 MB), about {d['total_requests']} API requests at 6 s apart (about 30 minutes). Terms: CC BY-SA 4.0 for the transcriptions; the printed books are public domain. The Gutenberg copies are held, so they cost nothing.")
    w("- **Where the pairs came from.** Held Gutenberg alone gave almost nothing new: phase 1 of M8.58 found three real pairs there and a wider screen now (every held book of 20,000 words or more, imprint year in its opening, read 2026-12-08) adds one candidate (Franklin's Narrative). The supply is Wikisource, which has proofread transcriptions of dated first editions made from page scans. The Internet Archive and the Library of Congress hold more 1800-1830 printings, but as uncorrected OCR, which is the O stratum of `results/pairs_1800_1830.md` and not keyed.")
    w("- **Size is wikitext, not final text.** The 'exact size' is the sum of the MediaWiki `length` of the Page: pages of each named scan, which is what a fetch would return before JSON overhead. The Wikisource text is human-proofread from OCR, the same kind of keying as Gutenberg's (not retyped); per-page proofreading quality was not read.")
    w("")
    w("## What the screen read")
    w("")
    w(f"- Gutenberg catalog: 73,295 books; {g['books_with_20k_words']:,} of 20,000 words or more. The imprint screen (`screen`) had read **{g['books_read']:,}** of them when this report was written (the job finished; the other 491 books could not be opened or had no body). {g['flagged_loose']:,} showed a year 1800-1830 next to imprint words in the first 9,000 characters (most are false: French and Italian books with Roman-numeral years, birth years); {g['flagged_strict_with_sibling']} passed the stricter imprint test and have a same-author, similar-title sibling in the catalog; 12 of those have 5-word-sequence containment of 0.5 or more in the union of their siblings. By eye: one is a candidate (Franklin's Narrative, H01); the others are Victorian books with a year in the opening (Mopsa the Fairy, Goblin Market, Macaulay's Essays, Webster for Young Americans, an extract book), volume splits of one printing (Falkland, Peter Wilkins, Candide, Silius Italicus, already excluded in M8.58), a book of 1825 whose sibling is not a copy (Tales of the Wild and the Wonderful), or The Spy (Cooper), whose sibling is an extract.")
    w("- **Not covered:** the rest of the Gutenberg screen (about a third), a title-by-title search of Wikisource beyond the 93 works queried (52 roots read, 38 with Index pages), the Wright I volumes (1774-1850; the IU repository the project uses has only 1851-1875), A Celebration of Women Writers (University of Pennsylvania, keyed from period editions; not looked at), the Oxford Text Archive. Anything behind a sign-in is left to fetch by hand; none was touched.")
    w("")
    w("## The candidate pairs")
    w("")
    w("| Id | Work | Printing | Wikisource scan (Index pages) | Page: pages | Bytes | Gutenberg copy (held) | Words | Relation |")
    w("|---|---|---|---|---|---|---|---|---|")
    for c in d["candidates"]:
        ix = "; ".join(x[0].replace("Index:", "") for x in c["index_rows"])
        w(f"| {c['k']} | {c['work']} | {c['year']} | {ix} | {c['n_pages']:,} | {c['bytes']:,} | {', '.join(str(i) for i in c['gut'])} | {c['gut_words']:,} | {c['rel']} |")
    for h in d["held_pairs"]:
        w(f"| {h['k']} | {h['work']} | {h['year']} | held Gutenberg {h['period_gut']} | 0 (held) | 0 | {h['other_gut']} | {h['words'][2]:,} | {h['note']} |")
    w("")
    w(f"Total to fetch: {d['total_page_pages']:,} pages, {d['total_bytes']:,} bytes, {d['total_requests']} requests. Bytes per Gutenberg word is 5.5 to 6.4 for every pair but The Pioneers (2.7: the scan is a partly transcribed volume; kept in the list, expect it to fail the 70% rule).")
    w("")
    w("## Looked at and left out")
    w("")
    w("| Item | Why |")
    w("|---|---|")
    for a, b in d["left_out"]:
        w(f"| {a} | {b} |")
    w("")
    w("## What the manifest covers")
    w("")
    w(f"`data/raw/pairs_more.planned_manifest.tsv` lists {nw} fetches, one per work, from `en.wikisource.org` through the MediaWiki API (`action=query&prop=revisions&rvprop=content`, 50 titles per request, at least 6 s between requests, generic User-Agent, TLS verification on, no personal details): {d['total_page_pages']:,} pages, {d['total_bytes']:,} bytes. Nothing else needs a download. The phase 2 brief is to align each pair, apply the acceptance rule, add the accepted pairs to the keyed 1800-1849 row and rerun the power trials as in `results/pairs_1800_1830.md`.")
    w("")
    w("Two cautions for phase 2: Wikimedia's etiquette asks for contact details in the User-Agent, which the project does not send, and the API answered 429 to bursts in this phase (6 s spacing worked); and several Wikisource transcriptions may match their Gutenberg copy so closely (two keyings of one printing) that they measure transcription drift only, which the report should keep as its own row.")
    w("")
    w("## Method and files")
    w("")
    w("`beale/m868_pairs_more.py` (`screen`, `siblings`, `web`, `web2`, `wsdetail`, `wspages`, `manifest`, `report`). Requests: Wikisource search and page-info queries only, 6 s apart; no book text was downloaded. Data: `data/derived/pairs_more/` (screen rows, siblings, probe and page-length tables, logs); `results/pairs_more.json`; `data/raw/pairs_more.planned_manifest.tsv`; catalog row S81.")
    (ROOT / "results/pairs_more.md").write_text("\n".join(L) + "\n")
    print("report written")


def cmd_report2(args):
    """Phase 2 report: results/pairs_more.{md,json} from analysis.json, with the phase 1 text kept below."""
    A = json.load(open(OUT / "analysis.json"))
    ph1 = open(OUT / "phase1_report.md").read()
    ph1 = re.sub(r"^Status:.*\n+", "", ph1)
    H = "period/names/doi"
    pw = A["power"]
    def cell(name, arm, t):
        b = pw[name][arm][t]
        c = b["cells"][H]
        lo, hi = c["conservative95"]
        return "%d/%d = %.3f (%.3f to %.3f), %s" % (c["k"], c["n"], c["p"], lo, hi, c["band_interval"])
    D = A["decisions"]
    dr = A["drift"]["h1"]
    L = []
    L.append("Status: phase 2 done (2026-12-08). M8.68, H286. 20 Wikisource works fetched with approval; 21 pairs aligned and all accepted; power measured. Phase 1 text is kept below the line.")
    L.append("")
    L.append("# More keyed edition pairs printed 1800-1830: drift and power (phase 2)")
    L.append("")
    L.append("## Where we landed")
    L.append("")
    L.append("- **21 new pairs were aligned and all passed the frozen acceptance rule** (70% of the period body in aligned runs, 20,000 aligned words, one pair per work and Gutenberg id): 14 primary pairs, 5 likely same-printing pairs (P03, P05, P06, P11, P17) kept as their own row, and 2 own rows (P09 The Pioneers; H01 Franklin, inside held Gutenberg). With the 17 already measured the row holds 31 primary pairs, 36 with the suspects.")
    L.append("- **The new pairs drift more than the old ones, and the B3 rate for 1800-1849 falls.** Median drift of the 14 new primary pairs is %.4f events per 10 words (%.0f%% above Beale's 0.062) against 0.0063 for the old 11 pairs." % (dr["new_primary"]["median_pair"], 100*dr["new_primary"]["share_of_pairs_above_beale_0.062"]))
    L.append("- **Drift power for 1800-1830 on B3 (headline cell period/names/doi), new primary pairs:** arm A %s; arm B %s. On B1 part 2: arm A %s; arm B %s." % (cell("new_primary","arm_A","B3"), cell("new_primary","arm_B","B3"), cell("new_primary","arm_A","B1_part2"), cell("new_primary","arm_B","B1_part2")))
    for t in ("B3", "B1_part2"):
        d = D[t]
        a, b = d["arm_A"], d["arm_B"]
        L.append("- **Restated 1800-1849 row, %s, %d pairs:** arm A %.3f (%.3f to %.3f), %s; arm B %.3f (%.3f to %.3f), %s. Usable alone: %s." % (t, d["pairs_in_row"], a["rate"], a["conservative95"][0], a["conservative95"][1], a["band_interval"], b["rate"], b["conservative95"][0], b["conservative95"][1], b["band_interval"], "yes" if d["D1_usable_alone"] else "no"))
    n = D["B3"]
    L.append("- **What would change the B3 band for 1800-1849.** Arm B is determined at too weak to decide with 31 pairs; it would move only if the rate rose past 0.50. Arm A straddles the 0.50 edge. At the observed pair-to-pair spread, about %d pairs in all (%d now) would clear the edge for arm A and about %d for arm B (descriptive, not a promise; the rate itself may drift as pairs are added). The B1 part 2 band is already determined at too weak to decide." % (n["pairs_needed_for_one_band_arm_A"]["pairs_for_interval_clear_of_edge"], 31, n["pairs_needed_for_one_band_arm_B"]["pairs_for_interval_clear_of_edge"]))
    L.append("")
    L.append("## Pre-registration")
    L.append("")
    L.append("Plan, classes, acceptance rule, seeds (power 2026120868, bootstrap 2026120870, difference 2026120871) and band rules were frozen in `data/derived/pairs_more/frozen.json` and committed in 664001a before any alignment or power trial. Plan hash `%s`. The R1 check, restating the 17 old pairs with the same code, reproduced the earlier counts (B3 39/68 and 103/204; B1 part 2 3/68 and 10/204): %s." % (A["plan_sha256"], "passed" if A["reproduction"]["ok"] else "FAILED"))
    L.append("")
    L.append("## Fetch")
    L.append("")
    L.append("20 works, 15,095 Page: pages, none missing, by the MediaWiki API with curl, 6 s apart, a generic User-Agent, TLS verification on; every request is in `data/raw/pairs_more.fetched.tsv`. The manifest sizes (API `length`, 14,114,825) undercounted real wikitext: 15,432,972 UTF-8 bytes of wikitext (19,544,675 response bytes). Page quality is mostly levels 3 and 4 (proofread or validated), about 4% level 0.")
    L.append("")
    L.append("## Drift of the new pairs (hyphen counted as one word)")
    L.append("")
    L.append("| group | pairs | pooled events/10 words | median pair | share of pairs above 0.062 |")
    L.append("|---|---|---|---|---|")
    for k, v in dr.items():
        L.append("| %s | %d | %.4f | %.4f | %.3f |" % (k, v["n_pairs"], v.get("events_per_10_words_pooled", float("nan")) if "events_per_10_words_pooled" in v else float("nan"), v["median_pair"], v["share_of_pairs_above_beale_0.062"]))
    L.append("")
    L.append("## Power by class (headline cell period/names/doi, 12 units per pair and target)")
    L.append("")
    L.append("| class | target | arm A | arm B |")
    L.append("|---|---|---|---|")
    for name in ("new_primary", "suspects", "primary_plus_suspects"):
        for t in ("B3", "B1_part2"):
            L.append("| %s | %s | %s | %s |" % (name, t, cell(name, "arm_A", t), cell(name, "arm_B", t)))
    for k, v in pw["own_rows"].items():
        c3 = v["B3"]["cells"][H]; c1 = v["B1_part2"]["cells"][H]
        L.append("| own row %s | B3 / B1 part 2 | %d/%d and %d/%d (12 units) | not banded (one pair) |" % (k, c3["k"], c3["n"], c1["k"], c1["n"]))
    L.append("")
    L.append("New primary pairs minus the restated 17 (pair-clustered 95%):")
    L.append("")
    for arm in ("arm_A", "arm_B"):
        for t in ("B3", "B1_part2"):
            d = pw["new_primary_minus_restated17"][arm][t]
            L.append("- %s %s: %+.3f (%+.3f to %+.3f), %s" % (arm, t, d["diff"], d["clustered95"][0], d["clustered95"][1], "differs from zero" if d["differs"] else "no difference found"))
    L.append("")
    L.append("## Per pair")
    L.append("")
    L.append("| pair | work | year | class | share in runs | body words | events/10 words (h1) | B3 rate arm B |")
    L.append("|---|---|---|---|---|---|---|---|")
    for v in A["verdicts"]:
        L.append("| %s | %s | %s | %s | %.3f | %d | %.4f | %.3f |" % (v["pid"], v["work"], v["year"], v["class"], v["share_in_runs"], v["body_words"], v["events_per_10_words_h1"], A["per_pair"]["B3_rate_arm_B"][v["pid"]]))
    L.append("")
    L.append("## Deviations and cautions")
    L.append("")
    L.append("- The first fetch with urllib failed repeatedly (IncompleteRead through the proxy); it was stopped and resumed with curl. Finished batches were kept, no page was fetched twice by design, and the log shows retries.")
    L.append("- Wikisource text is proofread from OCR, not retyped; the 5 suspect pairs may be two keyings of one printing, which is why they stay in their own row and the primary row excludes them.")
    L.append("- Franklin (H01) was aligned and accepted but kept as an own row, as instructed. The Pioneers (P09) drifts most (0.156) and is kept as an own row.")
    L.append("- The pairs-needed figure is a plain normal-approximation estimate from the pair spread, not a frozen decision rule.")
    L.append("- Wikimedia asks for contact details in the User-Agent; the project sends none.")
    L.append("")
    L.append("---")
    L.append("")
    L.append("Phase 1 report, kept unchanged:")
    L.append("")
    L.append(ph1)
    open(ROOT / "results/pairs_more.md", "w").write("\n".join(L) + "\n")
    json.dump({"phase": 2, "date": "2026-12-08", "analysis": A, "text_stats": json.load(open(OUT / "text_stats.json")), "fetch_totals": json.load(open(OUT / "fetch_totals.json"))}, open(ROOT / "results/pairs_more.json", "w"), indent=1)
    print("report2 written")


COMMANDS = {"report2": cmd_report2, "analyze": cmd_analyze, "freeze": cmd_freeze, "align": cmd_align, "power": cmd_power, "fetch": cmd_fetch, "report": cmd_report, "screen": cmd_screen, "siblings": cmd_siblings, "web": cmd_web, "wsdetail": cmd_wsdetail, "wspages": cmd_wspages, "web2": cmd_web2,
            "manifest": cmd_manifest}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        sys.exit(__doc__)
    COMMANDS[sys.argv[1]](sys.argv[2:])
