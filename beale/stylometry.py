"""Stylometry: did the narrator of "The Beale Papers" (1885) also write the "Beale" letters?

    .venv/bin/python -m beale.stylometry                 # full run (~8 min, one core)
    .venv/bin/python -m beale.stylometry report          # rewrite results/stylometry.md from the JSON
    .venv/bin/python -m beale.stylometry --quick         # fewer trials, for testing
    .venv/bin/python -m beale.stylometry fetch [--from-file RESPONSE.json]

Inputs
  data/sources/beale_papers_text.json  the pamphlet as transcribed on Wikisource (one MediaWiki
        action=parse request; `fetch` makes it, or rebuilds the JSON from a saved API response with
        --from-file). It holds the raw HTML and wikitext, a cleaned text, every paragraph with its
        segment label, and the segments (narrator / Beale letters / Morriss statement; the cipher
        numbers, the Declaration of Independence and the B2 plaintext are excluded).
  Control texts: local Project Gutenberg copies (data/raw/hf_manu_gutenberg, filled from hf_pgen
        and hf_sedthh where manu lacks a book). Cleaned copies are cached in
        data/derived/stylometry/texts/. No network access.

Methods (all on words; punctuation is reported descriptively only, because the letters and the
narrative were set by the same 1885 compositor and, by the pamphlet's own account, copied by the
narrator, so punctuation and spelling cannot separate the two writers)
  * Burrows' Delta and Cosine Delta (Smith & Aldridge 2011; Evert et al. 2017) on the most
    frequent function words, z-scored against 2,500-word chunks of the control pool;
    rank of the narrator among the control authors (each represented by a narrator-sized sample).
  * General Impostors (Koppel & Winter 2014): 100 iterations, random 50% of the features and 20
    random impostor samples per iteration, cosine similarity on z-scores; score = share of
    iterations in which the candidate beats every impostor; both directions averaged.
    Feature sets: (A, primary) the 100 most frequent function words without personal pronouns;
    (B) character 4-grams on text in which every word outside the 300 most frequent (and every
    personal pronoun) is masked letter by letter ("text distortion", Stamatatos 2017).
  * Simple profiles: sentence length, punctuation rates, word length, selected word preferences.
  * Calibration: the same decision rules applied to same-author and different-author pairs from
    the control pool at exactly the Beale sizes (questioned = letters' length, known = narrator's
    length), giving false-positive / false-negative rates; plus a size curve.
  * Framed-letter controls: five editions in which an editor's narrative surrounds another
    person's letters (Lee, Jefferson/Randolph, Lawrence, Mitchell, Twain/Paine) - different
    writers, same document and subject: the closest analogue of a genuine Beale.
  * A local word-history check of words called anachronistic ("stampede" etc.) in dated texts.

Outputs: results/stylometry.json, results/stylometry.md
"""
import argparse
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

SRC_JSON = ROOT / "data/sources/beale_papers_text.json"
CACHE = ROOT / "data/derived/stylometry"
OUT_JSON = ROOT / "results/stylometry.json"
OUT_MD = ROOT / "results/stylometry.md"
PAGE_URL = "https://en.wikisource.org/wiki/The_Beale_Papers"
API = "https://en.wikisource.org/w/api.php"
API_PARAMS = {"action": "parse", "page": "The_Beale_Papers", "prop": "text|revid|wikitext|templates",
              "format": "json", "formatversion": "2", "redirects": "1"}
UA = "BealeResearch/0.1"
SEED = 20261204

# =============================================================================================
# 1. The pamphlet: fetch, HTML -> text, segmentation
# =============================================================================================
_BLOCK = {"p", "div", "br", "h1", "h2", "h3", "h4", "li", "tr", "table", "dd", "dt", "center"}


class _Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []

    def handle_starttag(self, tag, attrs):
        if tag in _BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in _BLOCK:
            self.out.append("\n")

    def handle_data(self, d):
        self.out.append(d)


def html_to_text(h: str) -> str:
    """Rendered Wikisource HTML -> plain text; page breaks of the scan become '[[PAGE n]]' lines."""
    i = h.find("prp-pages-output")  # skip the Wikisource header box
    h = h[i:] if i >= 0 else h
    h = h[h.find(">") + 1:] if i >= 0 else h
    h = re.sub(r"<style.*?</style>", "", h, flags=re.S)
    h = re.sub(r'<span><span class="pagenum ws-pagenum" id="(\d+)".*?</span></span></span>',
               lambda m: f"\n[[PAGE {m.group(1)}]]\n", h, flags=re.S)
    p = _Text()
    p.feed(h)
    t = "".join(p.out).replace("​", "")
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r" *\n *", "\n", t)
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def paragraphs(text_raw: str):
    """-> list of (page, text): blank-line separated paragraphs; a paragraph broken by a page
    marker (no blank line around it) is rejoined."""
    out, page = [], None
    for block in re.split(r"\n\s*\n", text_raw):
        b = block.strip()
        m = re.fullmatch(r"\[\[PAGE (\d+)\]\]", b)
        if m:
            page = int(m.group(1))
            continue
        lead = re.match(r"\[\[PAGE (\d+)\]\]\n", b)
        if lead:
            page = int(lead.group(1))
            b = b[lead.end():]
        start = page
        for mm in re.finditer(r"\[\[PAGE (\d+)\]\]", b):
            page = int(mm.group(1))
        b = re.sub(r"\s*\[\[PAGE \d+\]\]\s*", " ", b)
        b = re.sub(r"\s+", " ", b).strip()
        if b:
            out.append((start, b))
    return out


# Segmentation: a paragraph starting with an anchor switches the label; the label persists until
# the next anchor. Every anchor must match exactly one paragraph. Paragraphs before the first
# anchor are front matter (title page, copyright line, running title).
ANCHORS = [
    ("THE following details", "narrator"),
    ("THE LATE ROBERT MORRISS.", "heading"),
    ("Robert Morriss, the custodian", "narrator"),
    ("It was in the month of January, 1820", "morriss"),
    ("Such, in substance, was the statement", "narrator"),
    ("St. Louis, Mo., May 9th, 1822.", "dateline"),
    ("Robt. Morris, Esq.:", "dateline"),
    ("My Esteemed Friend:", "beale_may9"),
    ("After the reception of this letter", "narrator"),
    ("Lynchburg, January 4th, 1822.", "dateline"),
    ("My Dear Friend Morriss:", "beale_jan4"),
    ("Lynchburg, Va, January 5th, 1822.", "dateline"),
    ("Dear Mr. Morriss.", "beale_jan5"),
    ("The two letters given above", "narrator"),
    ("Declaration of Independence.", "doi"),
    ("The letter, or paper, so often alluded to", "narrator"),
    ("115, 73, 24, 807", "cipher_b2"),
    ("By comparing the foregoing numbers", "narrator"),
    ("I have deposited, in the county of Bedford", "b2_plaintext"),
    ("The following is the paper which, according to Beale", "narrator"),
    ("THE LOCALITY OF THE VAULT", "heading"),
    ("71, 194, 38, 1701", "cipher_b1"),
    ("The following paper is marked", "narrator"),
    ("NAMES AND RESIDENCES.", "heading"),
    ("317, 8, 92, 73", "cipher_b3"),
    ("The papers given above were all", "narrator"),
    ("This work is in the public domain", "boilerplate"),
]
ANALYSED = ("narrator", "morriss", "beale_jan4", "beale_jan5", "beale_may9")


def segment(text_raw: str):
    paras = paragraphs(text_raw)
    label, hits, rows = "front_matter", {a: 0 for a, _ in ANCHORS}, []
    for page, p in paras:
        key = p.lstrip("“\"' ")
        for a, lab in ANCHORS:
            if key.startswith(a):
                label, hits[a] = lab, hits[a] + 1
                break
        rows.append({"i": len(rows), "page": page, "label": label, "n_words": len(tokens(p)), "text": p})
    bad = {a: n for a, n in hits.items() if n != 1}
    if bad:
        raise RuntimeError(f"segmentation anchors not matched exactly once: {bad}")
    return rows


def seg_text(rows, labels):
    t = "\n\n".join(r["text"] for r in rows if r["label"] in labels)
    return t.replace("“", "").replace("”", "") if "morriss" in labels else t


def build_source(raw: bytes, fetched_utc: str):
    d = json.loads(raw)["parse"]
    text_raw = html_to_text(d["text"])
    rows = segment(text_raw)
    segs = {}
    for lab in ANALYSED:
        segs[lab] = seg_text(rows, {lab})
    segs["beale_all"] = "\n\n".join(segs[k] for k in ("beale_jan4", "beale_jan5", "beale_may9"))
    # robustness variant: narrator without the biography of Morriss (pages 5-7, "THE LATE ROBERT MORRISS")
    i0 = next(r["i"] for r in rows if r["text"].startswith("Robert Morriss, the custodian"))
    i1 = next(r["i"] for r in rows if r["text"].startswith("It was the unblemished character"))
    bio_ids = set(range(i0, i1 + 1))
    segs["narrator_no_bio"] = "\n\n".join(r["text"] for r in rows if r["label"] == "narrator" and r["i"] not in bio_ids)
    excluded = {}
    for r in rows:
        if r["label"] not in ANALYSED:
            excluded[r["label"]] = excluded.get(r["label"], 0) + r["n_words"]
    text_clean = "\n\n".join(r["text"] for r in rows if r["label"] != "boilerplate")
    return {
        "source": {"page_url": PAGE_URL, "api_url": API + "?" + urllib.parse.urlencode(API_PARAMS),
                   "title": d.get("title"), "pageid": d.get("pageid"), "revid": d.get("revid"),
                   "fetched_utc": fetched_utc, "user_agent": UA,
                   "note": ("revid is the revision of the main-namespace page, which transcludes "
                            "Page:Beale Papers.djvu/1-23 (proofread level 4, validated); the rendered "
                            "HTML stored here is exactly what was analyzed.")},
        "segmentation_rules": [{"anchor": a, "label": lab} for a, lab in ANCHORS],
        "segments": {k: {"n_words": len(tokens(v)), "text": v} for k, v in segs.items()},
        "excluded_words_by_label": excluded,
        "paragraphs": rows,
        "text_clean": text_clean,
        "text_raw": text_raw,
        "wikitext": d.get("wikitext"),
        "html": d["text"],
    }


def fetch(from_file=None):
    if from_file:
        raw = Path(from_file).read_bytes()
        fetched = datetime.fromtimestamp(Path(from_file).stat().st_mtime, timezone.utc).isoformat(timespec="seconds")
    else:
        url = API + "?" + urllib.parse.urlencode(API_PARAMS)
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
        fetched = datetime.now(timezone.utc).isoformat(timespec="seconds")
    src = build_source(raw, fetched)
    SRC_JSON.write_text(json.dumps(src, indent=1, ensure_ascii=False))
    print(f"-> {SRC_JSON.relative_to(ROOT)}  revid {src['source']['revid']}")
    for k, v in src["segments"].items():
        print(f"   {k:16s} {v['n_words']:6d} words")
    print("   excluded:", src["excluded_words_by_label"])
    return src


def load_source():
    if not SRC_JSON.exists():
        return fetch()
    return json.loads(SRC_JSON.read_text())


# =============================================================================================
# 2. Control pool
# =============================================================================================
# (pg id, year(s) of writing/publication, genre, topic). genre: fiction | narrative (travel,
# memoir, history, biography) | letters | diary | essay. topic "west" = plains / Santa Fe /
# Rocky Mountain / fur-trade material (closest in subject to Beale's letters).
POOL = [
    # --- Virginia and the South ---
    ("poe", "Edgar Allan Poe", "VA/MD", "1809-1849", [(2148, "1830s-40s", "fiction", ""), (2149, "1830s-40s", "fiction", ""),
                                                     (2150, "1830s-40s", "fiction", ""), (51060, "1838", "fiction", "")]),
    ("jefferson", "Thomas Jefferson", "VA", "1743-1826", [(16781, "1821 memoir; letters 1775-87", "letters", ""),
                                                          (16784, "letters to 1826", "letters", "")]),
    ("kennedy", "John Pendleton Kennedy", "MD", "1795-1870", [(33478, "1835", "fiction", ""), (37369, "1838", "fiction", ""),
                                                              (39245, "1840", "fiction", "")]),
    ("caruthers", "William A. Caruthers", "VA", "1802-1846", [(36613, "1834", "fiction", ""), (36753, "1834", "fiction", "")]),
    ("stgtucker", "St. George Tucker (1828-63)", "VA", "1828-1863", [(31866, "1857", "fiction", "")]),
    ("jecooke", "John Esten Cooke", "VA", "1830-1886", [(10560, "1856", "fiction", ""), (8424, "1869", "fiction", ""),
                                                       (10692, "1871", "narrative", "")]),
    ("tnpage", "Thomas Nelson Page", "VA", "1853-1922", [(26725, "1888", "fiction", ""), (55910, "1897", "essay", "")]),
    ("mosby", "John S. Mosby", "VA", "1833-1916", [(45436, "1887", "narrative", "")]),
    ("mccarthy", "Carlton McCarthy", "VA", "fl. 1860s-1900s", [(25603, "1882", "narrative", "")]),
    ("bagby", "George W. Bagby", "VA", "1828-1883", [(62708, "1879", "narrative", "")]),
    ("harland", "Marion Harland (M. V. Terhune)", "VA", "1830-1922", [(48461, "1863", "fiction", ""), (5622, "1870", "fiction", ""),
                                                                      (36414, "1873", "fiction", "")]),
    ("conway", "Moncure D. Conway", "VA", "1832-1907", [(40686, "1879", "essay", ""), (42571, "1882", "narrative", "")]),
    ("jbjones", "John Beauchamp Jones", "MD/VA", "1810-1866", [(31087, "1861-66", "diary", "")]),
    ("alfriend", "Frank H. Alfriend", "VA", "fl. 1860s", [(43329, "1868", "narrative", "")]),
    ("cchharrison", "Constance Cary Harrison", "VA", "1843-1920", [(41591, "1895", "fiction", "")]),
    ("geggleston", "George Cary Eggleston", "IN/VA", "1839-1911", [(51211, "1874", "narrative", "")]),
    ("simms", "William Gilmore Simms", "SC", "1806-1870", [(6059, "1841", "fiction", ""), (6012, "1856", "fiction", "")]),
    ("chesnut", "Mary Boykin Chesnut", "SC", "1823-1886", [(60908, "1861-65", "diary", "")]),
    ("jdavis", "Jefferson Davis", "MS", "1808-1889", [(19831, "1881", "narrative", "")]),
    ("jlongstreet", "James Longstreet", "SC/GA", "1821-1904", [(38418, "1896", "narrative", "")]),
    ("cable", "George W. Cable", "LA", "1844-1925", [(12280, "1880", "fiction", ""), (12577, "1889", "narrative", "")]),
    ("jcharris", "Joel Chandler Harris", "GA", "1848-1908", [(31160, "1887", "fiction", ""), (24728, "1896", "narrative", "")]),
    ("crockett", "David Crockett", "TN", "1786-1836", [(37925, "1834", "narrative", "")]),
    ("lanier", "Sidney Lanier", "GA", "1842-1881", [(39200, "1881", "essay", "")]),
    # --- North and national ---
    ("irving", "Washington Irving", "NY", "1783-1859", [(2048, "1819-20", "fiction", ""), (1371, "1836", "narrative", "west"),
                                                       (1372, "1837", "narrative", "west")]),
    ("cooper", "James Fenimore Cooper", "NY", "1789-1851", [(9845, "1821", "fiction", ""), (6450, "1827", "fiction", "west"),
                                                           (12990, "1836", "letters", ""), (19983, "1837", "letters", "")]),
    ("hawthorne", "Nathaniel Hawthorne", "MA", "1804-1864", [(33, "1850", "fiction", ""), (77, "1851", "fiction", "")]),
    ("melville", "Herman Melville", "NY", "1819-1891", [(1900, "1846", "narrative", ""), (8118, "1849", "fiction", "")]),
    ("twain", "Mark Twain", "MO", "1835-1910", [(3176, "1869", "narrative", ""), (3177, "1872", "narrative", "west"),
                                               (245, "1883", "narrative", "")]),
    ("harte", "Bret Harte", "CA", "1836-1902", [(1312, "1868-90s", "fiction", "west"), (2180, "1895", "fiction", "west")]),
    ("parkman", "Francis Parkman", "MA", "1823-1893", [(1015, "1849", "narrative", "west"), (39253, "1851", "narrative", "")]),
    ("dana", "Richard Henry Dana Jr.", "MA", "1815-1882", [(2055, "1840", "narrative", "")]),
    ("thoreau", "Henry David Thoreau", "MA", "1817-1862", [(4232, "1849", "narrative", ""), (205, "1854", "narrative", ""),
                                                          (43523, "1830s-62", "letters", "")]),
    ("stowe", "Harriet Beecher Stowe", "CT/OH", "1811-1896", [(203, "1852", "fiction", ""), (13945, "1854", "letters", "")]),
    ("holmes", "Oliver Wendell Holmes Sr.", "MA", "1809-1894", [(751, "1858", "essay", ""), (2696, "1861", "fiction", "")]),
    ("douglass", "Frederick Douglass", "MD", "1818-1895", [(23, "1845", "narrative", ""), (202, "1855", "narrative", "")]),
    ("grant", "Ulysses S. Grant", "OH", "1822-1885", [(13471, "1857-78", "letters", ""), (4367, "1885", "narrative", "")]),
    ("sherman", "William T. Sherman", "OH", "1820-1891", [(4361, "1875", "narrative", "")]),
    ("lincoln", "Abraham Lincoln", "KY/IL", "1809-1865", [(14721, "1832-65", "letters", "")]),
    ("bryant", "William Cullen Bryant", "MA/NY", "1794-1878", [(11013, "1834-50", "letters", "")]),
    ("willis", "Nathaniel Parker Willis", "ME/NY", "1806-1867", [(39179, "1835", "letters", ""), (48264, "1835", "letters", "")]),
    ("btaylor", "Bayard Taylor", "PA", "1825-1878", [(11535, "1846", "narrative", ""), (25371, "1857", "narrative", "")]),
    ("fuller", "Margaret Fuller", "MA", "1810-1850", [(11526, "1844", "narrative", ""), (16327, "1846-50", "letters", "")]),
    ("howells", "William Dean Howells", "OH", "1837-1920", [(154, "1885", "fiction", "")]),
    ("eeggleston", "Edward Eggleston", "IN", "1837-1902", [(15099, "1871", "fiction", ""), (12195, "1873", "fiction", "")]),
    # --- the West / plains / Santa Fe ---
    ("gregg", "Josiah Gregg", "TN/MO", "1806-1850", [(44205, "1844", "narrative", "west")]),
    ("pattie", "James O. Pattie (ed. Timothy Flint)", "KY/MO", "c. 1804-?", [(46110, "1831", "narrative", "west")]),
    ("catlin", "George Catlin", "PA", "1796-1872", [(68768, "1832-41", "letters", "west")]),
    ("fremont", "John C. Fremont", "GA/SC", "1813-1890", [(9294, "1845", "narrative", "west")]),
    ("marcy", "Randolph B. Marcy", "MA", "1812-1887", [(23066, "1859", "narrative", "west")]),
    ("inman", "Henry Inman", "NY/KS", "1837-1899", [(7984, "1897", "narrative", "west")]),
    ("peters", "DeWitt C. Peters", "NY", "1829-1876", [(16274, "1858", "narrative", "west")]),
    ("ingraham", "Joseph Holt Ingraham", "ME/MS", "1809-1860", [(35133, "1835", "letters", ""), (35156, "1835", "letters", "")]),
    ("deforest", "John William De Forest", "CT", "1826-1906", [(12335, "1871", "fiction", "west")]),
]
# Cuts applied to the raw Gutenberg text before cleaning (start marker, end marker); None = keep.
CUTS = {46110: ("PATTIE'S PERSONAL NARRATIVE OF A VOYAGE", "INLAND TRADE WITH NEW MEXICO")}
MAX_WORK_TOKENS = 150_000  # longer works: keep a central slice of this many tokens


def _source_indexes():
    import pyarrow as pa
    import pyarrow.parquet as pq
    from beale.hf_scan import Source
    pa.set_cpu_count(2)
    pa.set_io_thread_count(2)
    idx = {}
    for key in ("manu", "pgen", "sedthh"):
        try:
            s = Source(key)
        except FileNotFoundError:
            continue
        m = {}
        for f in s.files():
            if not Path(str(f) + ".ok").exists():
                continue
            pf = pq.ParquetFile(f)
            for rg in range(pf.metadata.num_row_groups):
                for r, raw in enumerate(pf.read_row_group(rg, columns=[s.cols[0]]).column(0).to_pylist()):
                    if key == "manu":
                        mm = re.fullmatch(r"(\d+)(?:-(\d+))?", str(raw))
                        if not mm:
                            continue
                        pid, rank = int(mm.group(1)), {"0": 0, "8": 1, None: 2}.get(mm.group(2), 3)
                    else:
                        pid, rank = s.pg_id(raw), 0
                        if pid is None:
                            continue
                    if pid not in m or rank < m[pid][0]:
                        m[pid] = (rank, f, rg, r, str(raw))
        idx[key] = (s, m)
    return idx


def _read_book(idx, pid):
    import pyarrow.parquet as pq
    for key in ("manu", "pgen", "sedthh"):
        if key not in idx or pid not in idx[key][1]:
            continue
        s, m = idx[key]
        _, f, rg, r, raw = m[pid]
        t = pq.ParquetFile(f).read_row_group(rg, columns=s.cols).column(1)[r].as_py() or ""
        if key == "sedthh" and "[Pg" in t:
            from beale.hf_scan import _PGMARK
            t = _PGMARK.sub(" ", t)
        return t, f"{s.label}:{raw}"
    return None, None


def clean_pg(text: str, pid: int) -> str:
    from beale.ngram import strip_gutenberg
    t = strip_gutenberg(text).replace("\r\n", "\n").replace("\r", "\n")
    runs = re.findall(r"\n+", t)
    if runs and sum(len(r) == 2 for r in runs) > 0.6 * len(runs):
        # some sedthh copies double every line break: "\n\n" joins wrapped lines, a single "\n" or
        # three or more end a paragraph
        t = re.sub(r"\n+", lambda m: " " if len(m.group(0)) == 2 else "\n\n", t)
    if pid in CUTS:
        a, b = CUTS[pid]
        ia = [m.start() for m in re.finditer(re.escape(a), t)]
        t = t[ia[-1] if ia else 0:]
        ib = t.find(b)
        t = t[:ib] if ib > 0 else t
    t = re.sub(r"\{[^{}\n]{0,20}\}", " ", t)                    # {77} page numbers
    t = re.sub(r"\[[^\[\]]{0,3000}\]", " ", t, flags=re.S)       # [Illustration], [Footnote ...], [editorial notes]
    keep = []
    for p in re.split(r"\n\s*\n", t):
        lines = [ln.strip() for ln in p.strip().split("\n") if ln.strip()]
        if not lines:
            continue
        if len(lines) >= 3 and np.mean([len(ln) for ln in lines]) < 45:
            continue                                               # verse, tables, lists
        q = " ".join(lines)
        if re.search(r"(--|—)\s*ED\.", q):
            continue                                               # editor's notes (Thwaites)
        w = q.split()
        if len(w) < 15 or q.upper() == q:
            continue                                               # headings, datelines, signatures
        if sum(x[0].isalpha() or x[0] in "\"'“‘(" for x in w) / len(w) < 0.8:
            continue                                               # indexes, tables of figures
        keep.append(re.sub(r"[_=]", "", q))
    n = len(keep)
    keep = keep[int(n * 0.05): n - int(n * 0.05)]                  # prefaces, appendices, indexes
    return "\n\n".join(keep)


@dataclass
class Work:
    author: str
    pid: int
    year: str
    genre: str
    topic: str
    source: str
    text: str
    tok: np.ndarray = None
    n: int = 0


def load_pool(refresh=False):
    tdir = CACHE / "texts"
    tdir.mkdir(parents=True, exist_ok=True)
    idx = None
    works, missing = [], []
    for key, name, region, life, ws in POOL:
        for pid, year, genre, topic in ws:
            p, pm = tdir / f"{pid}.txt", tdir / f"{pid}.json"
            if p.exists() and pm.exists() and not refresh:
                text, src = p.read_text(), json.loads(pm.read_text())["source"]
            else:
                if idx is None:
                    idx = _source_indexes()
                raw, src = _read_book(idx, pid)
                if raw is None:
                    missing.append(pid)
                    continue
                text = clean_pg(raw, pid)
                p.write_text(text)
                pm.write_text(json.dumps({"pid": pid, "source": src, "author": key}))
            works.append(Work(key, pid, year, genre, topic, src, text))
    if missing:
        print("missing from local copies:", missing)
    return works


# "Framed letters": editions in which an editor's narrative surrounds another person's letters.
# They are the closest available analogue of the Beale situation if the letters were genuine:
# different writers, same document, same subject, letters copied by the narrator. Quoted
# letters are recognized by layout (every line indented, or the paragraph opens with a quotation
# mark); the rest is the editor's narrative. ("Q" = the quoted part holds the letters; "N" = the
# plain part does, as in Paine's edition of Twain, where Paine's own commentary is indented.)
FRAMED = [
    ("lee", [2323], "Q", "Robert E. Lee, letters 1850s-70", "Capt. Robert E. Lee Jr., 1904", ["jecooke"]),
    ("randolph", [43331], "Q", "Thomas Jefferson and family, letters", "Sarah N. Randolph, 1871", ["jefferson"]),
    ("lawrence", [42522], "Q", "Amos Lawrence, letters and diary", "William R. Lawrence, 1855", []),
    ("mitchell", [10202], "Q", "Maria Mitchell, letters and journals", "Phebe Mitchell Kendall, 1896", []),
    ("paine_twain", [3193, 3194, 3195], "N", "Mark Twain, letters 1853-85", "Albert Bigelow Paine, 1917", ["twain"]),
]


def split_framed(raw):
    from beale.ngram import strip_gutenberg
    t = strip_gutenberg(raw).replace("\r\n", "\n").replace("\r", "\n")
    t = re.sub(r"\[[^\[\]]{0,3000}\]", " ", t, flags=re.S)
    rows = []
    for p in re.split(r"\n\s*\n", t):
        lines = [ln for ln in p.split("\n") if ln.strip()]
        if not lines:
            continue
        q = " ".join(ln.strip() for ln in lines)
        w = q.split()
        if len(w) < 15 or q.upper() == q or (len(lines) >= 3 and np.mean([len(ln.strip()) for ln in lines]) < 45):
            continue
        quoted = all(re.match(r"^\s{3,}", ln) for ln in lines) or q[0] in "\"“"
        rows.append(("Q" if quoted else "N", re.sub(r"[_=]", "", q)))
    n = len(rows)
    rows = rows[int(n * 0.05): n - int(n * 0.05)]
    return ("\n\n".join(q for k, q in rows if k == "Q"), "\n\n".join(q for k, q in rows if k == "N"))


def load_framed():
    d = CACHE / "framed"
    d.mkdir(parents=True, exist_ok=True)
    out, idx = [], None
    for key, pids, lpart, writer, editor, excl in FRAMED:
        p = d / f"{key}.json"
        if p.exists():
            rec = json.loads(p.read_text())
        else:
            if idx is None:
                idx = _source_indexes()
            qs, ns, srcs = [], [], []
            for pid in pids:
                raw, src = _read_book(idx, pid)
                if raw is None:
                    break
                a, b = split_framed(raw)
                qs.append(a)
                ns.append(b)
                srcs.append(src)
            else:
                Q, N = "\n\n".join(qs), "\n\n".join(ns)
                rec = {"key": key, "pg_ids": pids, "sources": srcs, "letters_writer": writer, "narrator": editor,
                       "letters": Q if lpart == "Q" else N, "narrative": N if lpart == "Q" else Q}
                p.write_text(json.dumps(rec))
            if not p.exists():
                print("framed document missing locally:", key)
                continue
        rec["exclude"] = excl
        out.append(rec)
    return out


# Dated local texts for the word-history check (texts first published 1818-1847, reprinted in
# Thwaites' Early Western Travels, whose 1904-07 editorial notes are removed by clean_pg; and the
# Southern Literary Messenger, Richmond 1834-36).
DATED = [(48119, "1818-22", "EWT X: Hulme, Flower, Woods"), (42364, "1821-23", "EWT XII: Faux, Welby"),
         (43751, "1823", "EWT XIV: James, Long's Expedition I"), (49071, "1823", "EWT XV: James II"),
         (46280, "1823", "EWT XVI: James III"), (48481, "1823", "EWT XVII: James IV"),
         (45238, "1833-39", "EWT XXI: Wyeth, Townsend"), (42322, "1838", "EWT XXVI: Flagg I"),
         (42090, "1838", "EWT XXVII: Flagg II"), (47392, "1843", "EWT XXIII: Maximilian II (transl.)"),
         (48235, "1843", "EWT XXIV: Maximilian III (transl.)"), (48046, "1843", "EWT XXVIII: Farnham"),
         (46906, "1847", "EWT XXX: Palmer"),
         (51424, "1834", "Southern Literary Messenger"), (52411, "1834", "Southern Literary Messenger"),
         (53501, "1834", "Southern Literary Messenger"), (53753, "1834", "Southern Literary Messenger"),
         (53943, "1835", "Southern Literary Messenger"), (54451, "1835", "Southern Literary Messenger"),
         (57433, "1835", "Southern Literary Messenger"), (57732, "1835", "Southern Literary Messenger"),
         (57871, "1835", "Southern Literary Messenger"), (58283, "1835", "Southern Literary Messenger"),
         (58497, "1835", "Southern Literary Messenger"), (58729, "1835", "Southern Literary Messenger"),
         (59383, "1835", "Southern Literary Messenger"), (64767, "1835", "Southern Literary Messenger"),
         (67718, "1836", "Southern Literary Messenger"), (68141, "1836", "Southern Literary Messenger"),
         (68653, "1836", "Southern Literary Messenger"), (68785, "1836", "Southern Literary Messenger"),
         (68997, "1836", "Southern Literary Messenger"), (69867, "1836", "Southern Literary Messenger")]


def load_dated():
    tdir = CACHE / "texts"
    tdir.mkdir(parents=True, exist_ok=True)
    out, idx = [], None
    for pid, year, label in DATED:
        p = tdir / f"{pid}.txt"
        if not p.exists():
            if idx is None:
                idx = _source_indexes()
            raw, src = _read_book(idx, pid)
            if raw is None:
                continue
            p.write_text(clean_pg(raw, pid))
            (tdir / f"{pid}.json").write_text(json.dumps({"pid": pid, "source": src, "label": label}))
        out.append(Work(label, pid, year, "dated", "", "", p.read_text()))
    return out


# =============================================================================================
# 3. Tokens and features
# =============================================================================================
_WORD = re.compile(r"[a-z]+(?:'[a-z]+)*")


def norm(text: str) -> str:
    t = text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return t.replace("--", "—")


def tokens(text: str):
    return _WORD.findall(norm(text).lower())


PERSONAL = set("""i me my mine myself we us our ours ourselves you your yours yourself yourselves thou thee thy
thine thyself ye he him his himself she her hers herself they them their theirs themselves""".split())
FUNCTION = set("""a an the this that these those such what which whatever whichever each every either neither any
some no all both few many much more most less least other another same several own enough one none
it its itself who whom whose where when why how whether whither whence wherein whereby whereof whereas
wherever whenever whoever whatsoever
of to in for on with at by from as into upon about after before between through during without within
under over above below against among amongst around along across behind beyond near toward towards till
until since unto throughout beside besides except like off out up down concerning notwithstanding amid
amidst ere onto
and or but nor so yet if because though although unless while whilst lest than however therefore thus
hence then else otherwise moreover furthermore nevertheless still accordingly consequently indeed
be is am are was were been being have has had having do does did shall should will would may might can
could must ought
not never ever always often sometimes very too also only even just quite rather almost already again
once now here there perhaps soon far ago away forth hitherto thereafter therein thereby herewith
therewith doubtless""".split()) | PERSONAL


class Space:
    """Feature spaces over the whole pool vocabulary."""

    def __init__(self, works, extra_texts):
        from collections import Counter
        self.vocab = {}
        for w in works:
            w.tok = self.ids(tokens(w.text), grow=True)
            if len(w.tok) > MAX_WORK_TOKENS:
                a = (len(w.tok) - MAX_WORK_TOKENS) // 2
                w.tok = w.tok[a: a + MAX_WORK_TOKENS]
            w.n = len(w.tok)
        for t in extra_texts:
            self.ids(tokens(t), grow=True)
        self.inv = np.array(sorted(self.vocab, key=self.vocab.get), dtype=object)
        # pool frequencies, each author weighted equally
        V = len(self.vocab)
        freq = np.zeros(V)
        by_author = {}
        for w in works:
            by_author.setdefault(w.author, []).append(w)
        for a, ws in by_author.items():
            c = np.bincount(np.concatenate([w.tok for w in ws]), minlength=V).astype(float)
            freq += c / c.sum()
        self.freq = freq
        order = np.argsort(-freq)
        self.mfw = [self.inv[i] for i in order[:1000]]
        fw_rank = [x for x in self.mfw if x in FUNCTION]
        self.sets = {
            "fw100": [x for x in fw_rank if x not in PERSONAL][:100],        # primary
            "fw50": [x for x in fw_rank if x not in PERSONAL][:50],
            "fw150": [x for x in fw_rank if x not in PERSONAL][:150],
            "fw100+pron": fw_rank[:100],
            "mfw100": self.mfw[:100],                                       # plain MFW incl. content words
        }
        self.keep300 = set(x for x in self.mfw[:300] if x not in PERSONAL)
        self.fmap = {}
        for k, lst in self.sets.items():
            m = np.full(V + 1, -1, dtype=np.int32)
            for j, x in enumerate(lst):
                m[self.vocab[x]] = j
            self.fmap[k] = m
        self.works = works

    def ids(self, toks, grow=False):
        out = np.empty(len(toks), dtype=np.int32)
        for i, t in enumerate(toks):
            j = self.vocab.get(t)
            if j is None:
                if not grow:
                    j = -1
                else:
                    j = self.vocab[t] = len(self.vocab)
            out[i] = j
        return out

    # --- character 4-grams on distorted text --------------------------------------------------
    def build_chars(self, n_grams=1000):
        V = len(self.vocab)
        keep = np.zeros(V, dtype=bool)
        for x in self.keep300:
            keep[self.vocab[x]] = True
        self._keep = keep
        lens = np.array([len(x) for x in self.inv], dtype=np.int32)
        self._lens = lens
        # distorted string per work, as symbol codes: ' '=0, a-z=1..26, '*'=27, "'"=28
        tab = np.zeros(256, dtype=np.int64)
        for i, ch in enumerate("abcdefghijklmnopqrstuvwxyz"):
            tab[ord(ch)] = i + 1
        tab[ord("*")], tab[ord("'")] = 27, 28
        self._tab = tab
        counts = np.zeros(29 ** 4, dtype=np.int64)
        for w in self.works:
            w.codes, w.off = self._distort(w.tok)
            g = self._grams(w.codes)
            counts += np.bincount(g, minlength=29 ** 4)
        top = np.argsort(-counts)[:n_grams]
        self.gmap = np.full(29 ** 4, -1, dtype=np.int32)
        self.gmap[top] = np.arange(n_grams)
        self.gram_names = [self._name(g) for g in top]
        for w in self.works:
            w.gid = self.gmap[self._grams(w.codes)]

    def _distort(self, tok):
        words = [self.inv[i] if (i >= 0 and self._keep[i]) else "*" * (self._lens[i] if i >= 0 else 3) for i in tok]
        s = " ".join(words) + " "
        codes = self._tab[np.frombuffer(s.encode("ascii", "replace"), dtype=np.uint8)]
        off = np.zeros(len(tok) + 1, dtype=np.int64)
        off[1:] = np.cumsum([len(x) + 1 for x in words])
        return codes, off

    @staticmethod
    def _grams(c):
        if len(c) < 4:
            return np.zeros(0, dtype=np.int64)
        return ((c[:-3] * 29 + c[1:-2]) * 29 + c[2:-1]) * 29 + c[3:]

    @staticmethod
    def _name(g):
        s = ""
        for _ in range(4):
            s = " abcdefghijklmnopqrstuvwxyz*'"[g % 29] + s
            g //= 29
        return s

    # --- feature vectors -----------------------------------------------------------------------
    def vec_tokens(self, tok, fs):
        m = self.fmap[fs][tok]
        F = len(self.sets[fs])
        return np.bincount(m[m >= 0], minlength=F) / max(len(tok), 1)

    def vec_chars(self, gid):
        g = gid[gid >= 0]
        return np.bincount(g, minlength=len(self.gram_names)) / max(len(gid), 1)

    def prepare(self, w):
        """Tokens and distorted-character n-grams for a work outside the pool (framed documents)."""
        w.tok = self.ids(tokens(w.text))
        w.n = len(w.tok)
        w.codes, w.off = self._distort(w.tok)
        w.gid = self.gmap[self._grams(w.codes)]
        return w

    def text_doc(self, text):
        """Pamphlet segment -> doc dict (same representation as a pool block)."""
        tok = self.ids(tokens(text))
        codes, _ = self._distort(tok)
        return {"tok": tok, "gid": self.gmap[self._grams(codes)], "n": len(tok)}

    def block(self, w, s, n):
        e = s + n
        return {"tok": w.tok[s:e], "gid": w.gid[w.off[s]: max(w.off[e] - 3, w.off[s])], "n": n}

    def vec(self, doc, fs):
        return self.vec_chars(doc["gid"]) if fs == "char4" else self.vec_tokens(doc["tok"], fs)


# =============================================================================================
# 4. Methods
# =============================================================================================
class Scaler:
    """z-scores: mean and sd of each feature over 2,500-token chunks of the pool (up to 12 per
    author, so every author weighs about the same)."""

    def __init__(self, sp, by_author, fs, rng, chunk=2500, per_author=12):
        rows = []
        for a, ws in by_author.items():
            spots = [(w, s) for w in ws for s in range(0, w.n - chunk + 1, chunk)]
            for k in rng.permutation(len(spots))[:per_author]:
                w, s = spots[k]
                rows.append(sp.vec(sp.block(w, s, chunk), fs))
        X = np.array(rows)
        self.mu, self.sd = X.mean(0), X.std(0, ddof=1)
        self.sd[self.sd == 0] = 1.0

    def z(self, X):
        return (X - self.mu) / self.sd


def burrows(a, B):
    return np.abs(B - a).mean(-1)


def cosdist(a, B):
    na = np.linalg.norm(a)
    nb = np.linalg.norm(B, axis=-1)
    return 1 - (B @ a) / (na * nb + 1e-12)


def gi_score(anchor, target, bank, rng, n_iter=100, frac=0.5, n_imp=20):
    """General Impostors, one direction: share of iterations in which `target` is more similar
    (cosine on z-scores, random half of the features) to `anchor` than all of `n_imp` impostors."""
    F, m = len(anchor), len(bank)
    M = np.zeros((n_iter, F), dtype=bool)
    k = int(round(F * frac))
    for i in range(n_iter):
        M[i, rng.choice(F, k, replace=False)] = True
    Mf = M.astype(float)

    def sim(B):  # B: (r, F) -> (n_iter, r)
        num = Mf @ (anchor[None, :] * B).T
        na = np.sqrt(Mf @ (anchor ** 2))
        nb = np.sqrt(Mf @ (B ** 2).T)
        return num / (na[:, None] * nb + 1e-12)

    st = sim(target[None, :])[:, 0]
    si = sim(bank)
    sel = rng.random((n_iter, m)).argsort(1)[:, : min(n_imp, m)]
    best = np.take_along_axis(si, sel, 1).max(1)
    return float(np.mean(st > best))


# =============================================================================================
# 5. Sampling from the pool
# =============================================================================================
class Sampler:
    def __init__(self, sp, works, rng):
        self.sp, self.rng = sp, rng
        self.by_author = {}
        for w in works:
            self.by_author.setdefault(w.author, []).append(w)
        self.authors = sorted(self.by_author)

    def works_with(self, a, n, genre=None, topic=None, exclude=None):
        return [w for w in self.by_author[a] if w.n >= n and (genre is None or genre(w)) and
                (topic is None or w.topic == topic) and w is not exclude]

    def block_from(self, w, n, avoid=None):
        """Random contiguous n-token block of work w (not overlapping `avoid`=(s,e) if given)."""
        for _ in range(200):
            s = int(self.rng.integers(0, w.n - n + 1))
            if avoid is None or s + n <= avoid[0] or s >= avoid[1]:
                return self.sp.block(w, s, n), (s, s + n)
        return None, None

    def author_block(self, a, n):
        ws = self.works_with(a, n)
        if not ws:
            return None
        p = np.array([w.n for w in ws], dtype=float)
        w = ws[self.rng.choice(len(ws), p=p / p.sum())]
        return self.block_from(w, n)[0]

    def bank(self, authors, n, per_author=4):
        """Impostor samples: per_author random n-token blocks from each author that has them."""
        docs, owner = [], []
        for a in authors:
            for _ in range(per_author):
                d = self.author_block(a, n)
                if d is not None:
                    docs.append(d)
                    owner.append(a)
        return docs, owner


# =============================================================================================
# 6. One comparison (used for the Beale case and for every calibration trial)
# =============================================================================================
FEATURE_SETS = ("fw100", "char4")       # GI and Delta, primary + secondary
DELTA_ONLY_SETS = ("fw50", "fw150", "fw100+pron", "mfw100")


def compare(sp, scalers, smp, q, k, imp_authors, rng, sets=FEATURE_SETS, gi_iter=100):
    """q (questioned) vs k (known), impostors/competitors from imp_authors.
    -> {fs: {"rank_cos", "rank_burrows", "n_cand", "d_cos", "d_burrows", "gi_qk", "gi_kq", "gi"}}"""
    nq, nk = q["n"], k["n"]
    bank_k, own_k = smp.bank(imp_authors, nk)       # impostors the size of k
    bank_q, _ = smp.bank(imp_authors, nq)           # impostors the size of q
    out = {}
    for fs in sets:
        sc = scalers[fs]
        zq, zk = sc.z(sp.vec(q, fs)), sc.z(sp.vec(k, fs))
        Zk = sc.z(np.array([sp.vec(d, fs) for d in bank_k]))
        Zq = sc.z(np.array([sp.vec(d, fs) for d in bank_q]))
        # Delta rank: k against one nk-sized block per competing author (the first one in the bank)
        first = {}
        for i, a in enumerate(own_k):
            first.setdefault(a, i)
        C = Zk[list(first.values())]
        dc, db = cosdist(zq, zk[None, :])[0], burrows(zq, zk[None, :])[0]
        rc = 1 + int(np.sum(cosdist(zq, C) < dc))
        rb = 1 + int(np.sum(burrows(zq, C) < db))
        r = {"rank_cos": rc, "rank_burrows": rb, "n_cand": 1 + len(C), "d_cos": float(dc), "d_burrows": float(db),
             "d_cos_comp_median": float(np.median(cosdist(zq, C)))}
        if fs in FEATURE_SETS:
            g1 = gi_score(zq, zk, Zk, rng, n_iter=gi_iter)
            g2 = gi_score(zk, zq, Zq, rng, n_iter=gi_iter)
            r.update(gi_qk=g1, gi_kq=g2, gi=(g1 + g2) / 2)
        out[fs] = r
    return out


# =============================================================================================
# 7. Profiles (descriptive)
# =============================================================================================
_ABBR = re.compile(r"\b(Mr|Mrs|Messrs|Dr|St|Mo|Va|Esq|Jr|Sr|Gen|Col|Capt|Lieut|Gov|Hon|Rev|No|Mt|Ft|viz|vs|etc|&c|[A-Z])\.")
PREF_WORDS = ["upon", "which", "that", "such", "however", "therefore", "thus", "doubtless", "perhaps", "whilst",
              "while", "among", "amongst", "towards", "toward", "shall", "will", "would", "should", "being",
              "having", "very", "only", "all", "it", "but", "this", "there", "so", "as", "not"]


def profile(text):
    t = norm(text).replace("\n", " ")
    toks = tokens(t)
    n = max(len(toks), 1)
    s = _ABBR.sub(lambda m: m.group(0)[:-1] + "§", t)
    sents = [x for x in re.split(r"(?<=[.!?])[\"')\]]*\s+(?=[\"'(\[]?[A-Z0-9])", s) if tokens(x)]
    sl = np.array([len(tokens(x)) for x in sents]) if sents else np.array([n])
    cnt = {w: 0 for w in PREF_WORDS}
    for x in toks:
        if x in cnt:
            cnt[x] += 1
    out = {
        "n_words": len(toks), "n_sentences": int(len(sl)),
        "sent_len_mean": float(sl.mean()), "sent_len_median": float(np.median(sl)), "sent_len_sd": float(sl.std()),
        "commas_per_100w": 100 * t.count(",") / n, "semicolons_per_1000w": 1000 * t.count(";") / n,
        "colons_per_1000w": 1000 * t.count(":") / n, "dashes_per_1000w": 1000 * t.count("—") / n,
        "parens_per_1000w": 1000 * t.count("(") / n,
        "word_len_mean": float(np.mean([len(x) for x in toks])) if toks else 0.0,
        "long_words_pct": 100 * float(np.mean([len(x) >= 7 for x in toks])) if toks else 0.0,
        "mattr500": mattr(toks, 500),
    }
    for w in PREF_WORDS:
        out[f"per1000_{w}"] = 1000 * cnt[w] / n
    return out


def mattr(toks, win):
    if len(toks) <= win:
        return len(set(toks)) / max(len(toks), 1)
    vals = [len(set(toks[i:i + win])) / win for i in range(0, len(toks) - win + 1, 50)]
    return float(np.mean(vals))


def para_block(w, n, rng):
    """~n words of whole paragraphs from a random point of work w (for punctuation profiles)."""
    paras = w.text.split("\n\n")
    i = int(rng.integers(0, len(paras)))
    out, c = [], 0
    while c < n and i < len(paras):
        out.append(paras[i])
        c += len(paras[i].split())
        i += 1
    return "\n\n".join(out) if c >= 0.8 * n else None


# =============================================================================================
# 8. Calibration
# =============================================================================================
def letters(w):
    return w.genre == "letters"


def not_letters(w):
    return w.genre != "letters"


def calib_trials(sp, scalers, smp, nq, nk, kind, T, rng, sets=FEATURE_SETS, gi_iter=100):
    """kind: same_xwork | same_work | diff | same_xgenre | diff_xgenre | diff_west
    Returns list of compare() outputs (+ meta)."""
    res, tries = [], 0
    A = smp.authors
    while len(res) < T and tries < T * 50:
        tries += 1
        if kind in ("same_xwork", "same_work", "same_xgenre"):
            x = A[rng.integers(len(A))]
            if kind == "same_xwork":
                wq = smp.works_with(x, nq)
                if not wq:
                    continue
                w1 = wq[rng.integers(len(wq))]
                wk = smp.works_with(x, nk, exclude=w1)
            elif kind == "same_xgenre":
                wq = smp.works_with(x, nq, genre=letters)
                wk = smp.works_with(x, nk, genre=not_letters)
                if not wq:
                    continue
                w1 = wq[rng.integers(len(wq))]
            else:
                wq = smp.works_with(x, nq + nk + 2000)
                if not wq:
                    continue
                w1 = wq[rng.integers(len(wq))]
                wk = [w1]
            if not wk:
                continue
            w2 = wk[rng.integers(len(wk))]
            q, span = smp.block_from(w1, nq)
            k, _ = smp.block_from(w2, nk, avoid=span if w2 is w1 else None)
            if q is None or k is None:
                continue
            y = x
        else:
            x, y = A[rng.integers(len(A))], A[rng.integers(len(A))]
            if x == y:
                continue
            gq = letters if kind == "diff_xgenre" else None
            gk = not_letters if kind == "diff_xgenre" else None
            tp = "west" if kind == "diff_west" else None
            wq, wk = smp.works_with(y, nq, genre=gq, topic=tp), smp.works_with(x, nk, genre=gk, topic=tp)
            if not wq or not wk:
                continue
            q = smp.block_from(wq[rng.integers(len(wq))], nq)[0]
            k = smp.block_from(wk[rng.integers(len(wk))], nk)[0]
        others = [a for a in A if a not in (x, y)]
        if kind.startswith("same"):  # keep the number of competitors equal to the different-author case
            others = list(rng.permutation(others)[: len(A) - 2])
        r = compare(sp, scalers, smp, q, k, others, rng, sets=sets, gi_iter=gi_iter)
        r["meta"] = {"known": x, "questioned": y}
        res.append(r)
    return res


def summarize(trials, fs):
    if not trials:
        return None
    g = np.array([t[fs]["gi"] for t in trials]) if "gi" in trials[0][fs] else None
    rc = np.array([t[fs]["rank_cos"] for t in trials])
    rb = np.array([t[fs]["rank_burrows"] for t in trials])
    dc = np.array([t[fs]["d_cos"] for t in trials])
    out = {"n": len(trials), "p_rank1_cos": float(np.mean(rc == 1)), "p_rank1_burrows": float(np.mean(rb == 1)),
           "p_rank_le3_cos": float(np.mean(rc <= 3)), "median_rank_cos": float(np.median(rc)),
           "n_cand": int(np.median([t[fs]["n_cand"] for t in trials])),
           "d_cos_quantiles": [float(x) for x in np.quantile(dc, [0.05, 0.25, 0.5, 0.75, 0.95])]}
    if g is not None:
        out.update({"gi_mean": float(g.mean()), "gi_quantiles": [float(x) for x in np.quantile(g, [0.05, 0.25, 0.5, 0.75, 0.95])],
                    "p_gi_ge_0.5": float(np.mean(g >= 0.5)), "p_gi_ge_0.8": float(np.mean(g >= 0.8)),
                    "p_gi_ge_0.95": float(np.mean(g >= 0.95))})
    return out


def roc(same, diff):
    """AUC and equal-error threshold for GI scores."""
    same, diff = np.asarray(same), np.asarray(diff)
    auc = float(np.mean(same[:, None] > diff[None, :]) + 0.5 * np.mean(same[:, None] == diff[None, :]))
    best = None
    for th in np.unique(np.concatenate([same, diff, [0.5]])):
        fnr, fpr = float(np.mean(same < th)), float(np.mean(diff >= th))
        if best is None or abs(fnr - fpr) < abs(best[1] - best[2]):
            best = (float(th), fnr, fpr)
    return {"auc": auc, "eer_threshold": best[0], "eer_fnr": best[1], "eer_fpr": best[2],
            "at_0.5": {"fnr": float(np.mean(same < 0.5)), "fpr": float(np.mean(diff >= 0.5))}}


def lr_at(same, diff, x, h=0.1):
    """Likelihood ratio f_same(x)/f_diff(x) from calibration scores (Gaussian kernel, bandwidth h,
    with a floor of half an observation so an empty tail does not give infinity)."""
    same, diff = np.asarray(same, float), np.asarray(diff, float)

    def dens(v):
        return np.sum(np.exp(-0.5 * ((v - x) / h) ** 2)) / (len(v) * h * np.sqrt(2 * np.pi))

    floor = 0.5 / (len(diff) * h * np.sqrt(2 * np.pi))
    return float(dens(same) / max(dens(diff), floor))


def tail(v, x):
    return float(np.mean(np.asarray(v) >= x))


def binom_upper(k, n, conf=0.95):
    """One-sided Clopper-Pearson upper confidence bound for a rate seen k times in n trials."""
    from math import exp, lgamma, log

    def cdf(p):
        if p <= 0:
            return 1.0
        if p >= 1:
            return 0.0 if k < n else 1.0
        return sum(exp(lgamma(n + 1) - lgamma(i + 1) - lgamma(n - i + 1) + i * log(p) + (n - i) * log(1 - p))
                   for i in range(k + 1))

    lo, hi = k / n, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if cdf(mid) > 1 - conf:
            lo = mid
        else:
            hi = mid
    return hi


# =============================================================================================
# 9. Main analysis
# =============================================================================================
def run(quick=False):
    t0 = time.time()
    rng = np.random.default_rng(SEED)
    src = load_source()
    seg = {k: v["text"] for k, v in src["segments"].items()}
    works = load_pool()
    framed = load_framed()
    sp = Space(works, list(seg.values()) + [f[p] for f in framed for p in ("letters", "narrative")])
    sp.build_chars()
    smp = Sampler(sp, works, rng)
    for f in framed:
        f["w_letters"] = sp.prepare(Work("framed", 0, "", "letters", "", "", f["letters"]))
        f["w_narr"] = sp.prepare(Work("framed", 0, "", "narrative", "", "", f["narrative"]))
    print(f"pool: {len(smp.authors)} authors, {len(works)} works, {sum(w.n for w in works):,} tokens  ({time.time() - t0:.0f}s)")
    scalers = {fs: Scaler(sp, smp.by_author, fs, rng) for fs in FEATURE_SETS + DELTA_ONLY_SETS}
    docs = {k: sp.text_doc(v) for k, v in seg.items()}
    nB, nN, nM, nJ = docs["beale_all"]["n"], docs["narrator"]["n"], docs["morriss"]["n"], docs["beale_jan4"]["n"]
    R = 40 if quick else 100            # repetitions of the real comparison (fresh impostor samples)
    T = 60 if quick else 300            # calibration trials per condition
    TS = 40 if quick else 150           # size-curve trials per point
    all_sets = FEATURE_SETS + DELTA_ONLY_SETS
    A = smp.authors

    def real(qkey, kkey, sets=all_sets, reps=R):
        rows = []
        for _ in range(reps):
            others = list(rng.permutation(A)[: len(A) - 2])
            rows.append(compare(sp, scalers, smp, docs[qkey], docs[kkey], others, rng, sets=sets))
        out = {}
        for fs in sets:
            rc = np.array([r[fs]["rank_cos"] for r in rows])
            rb = np.array([r[fs]["rank_burrows"] for r in rows])
            o = {"d_cos": rows[0][fs]["d_cos"], "d_burrows": rows[0][fs]["d_burrows"],
                 "p_rank1_cos": float(np.mean(rc == 1)), "p_rank1_burrows": float(np.mean(rb == 1)),
                 "median_rank_cos": float(np.median(rc)), "median_rank_burrows": float(np.median(rb)),
                 "mean_rank_cos": float(rc.mean()), "n_cand": rows[0][fs]["n_cand"],
                 "d_cos_competitors_median": float(np.median([r[fs]["d_cos_comp_median"] for r in rows]))}
            if "gi" in rows[0][fs]:
                g = np.array([r[fs]["gi"] for r in rows])
                o.update(gi_mean=float(g.mean()), gi_sd=float(g.std()),
                         gi_qk_mean=float(np.mean([r[fs]["gi_qk"] for r in rows])),
                         gi_kq_mean=float(np.mean([r[fs]["gi_kq"] for r in rows])))
            out[fs] = o
        return out

    results = {"sizes": {k: docs[k]["n"] for k in docs}, "pool": [], "real": {}, "calibration": {},
               "nearest": {}, "profiles": {}, "params": {"R": R, "T": T, "TS": TS, "seed": SEED, "gi_iter": 100,
                                                       "gi_feature_frac": 0.5, "gi_impostors_per_iter": 20,
                                                       "impostor_samples_per_author": 4,
                                                       "zscore_chunk": 2500, "max_work_tokens": MAX_WORK_TOKENS}}
    for key, name, region, life, ws in POOL:
        for w in smp.by_author.get(key, []):
            results["pool"].append({"author": key, "name": name, "region": region, "life": life, "pg_id": w.pid,
                                    "year": w.year, "genre": w.genre, "topic": w.topic, "tokens_used": w.n,
                                    "source": w.source})
    results["feature_sets"] = {k: v for k, v in sp.sets.items()}
    results["feature_sets"]["char4_top20"] = sp.gram_names[:20]

    # ---- the real comparisons ---------------------------------------------------------------
    print(f"sizes: letters {nB}, Jan-4 letter {nJ}, narrator {nN}, Morriss {nM}")
    pairs = {"beale_all~narrator": ("beale_all", "narrator"), "beale_jan4~narrator": ("beale_jan4", "narrator"),
             "beale_may9~narrator": ("beale_may9", "narrator"), "morriss~narrator": ("morriss", "narrator"),
             "beale_all~narrator_no_bio": ("beale_all", "narrator_no_bio"), "narrator~beale_all": ("narrator", "beale_all"),
             "beale_all~morriss": ("beale_all", "morriss")}
    for name, (a, b) in pairs.items():
        results["real"][name] = real(a, b)
        r = results["real"][name]["fw100"]
        print(f"  {name:28s} cosΔ {r['d_cos']:.3f} rank1 {r['p_rank1_cos']:.2f} medrank {r['median_rank_cos']:.0f}"
              f"  GI {r['gi_mean']:.2f}   char4 GI {results['real'][name]['char4']['gi_mean']:.2f}  ({time.time() - t0:.0f}s)")
    # which function words carry the similarity: z-scores (vs the pool) of letters and narrator
    sc = scalers["fw100"]
    zb, zn = sc.z(sp.vec(docs["beale_all"], "fw100")), sc.z(sp.vec(docs["narrator"], "fw100"))
    zm = sc.z(sp.vec(docs["morriss"], "fw100"))
    names = sp.sets["fw100"]
    shared = [(names[i], float(zb[i]), float(zn[i]), float(zm[i])) for i in range(len(names)) if zb[i] * zn[i] > 0]
    shared.sort(key=lambda x: -min(abs(x[1]), abs(x[2])))
    diverg = sorted([(names[i], float(zb[i]), float(zn[i]), float(zm[i])) for i in range(len(names))],
                    key=lambda x: -abs(x[1] - x[2]))
    results["markers"] = {"shared": shared[:15], "divergent": diverg[:10],
                          "corr_z_letters_narrator": float(np.corrcoef(zb, zn)[0, 1]),
                          "corr_z_letters_morriss": float(np.corrcoef(zb, zm)[0, 1]),
                          "corr_z_morriss_narrator": float(np.corrcoef(zm, zn)[0, 1])}
    # narrator halves (internal consistency of the narrator at these sizes)
    narr_paras = seg["narrator"].split("\n\n")
    cum = np.cumsum([len(tokens(p)) for p in narr_paras])
    cut = int(np.searchsorted(cum, cum[-1] / 2))
    h1, h2 = "\n\n".join(narr_paras[:cut + 1]), "\n\n".join(narr_paras[cut + 1:])
    docs["narrator_h1"], docs["narrator_h2"] = sp.text_doc(h1), sp.text_doc(h2)
    results["sizes"]["narrator_h1"], results["sizes"]["narrator_h2"] = docs["narrator_h1"]["n"], docs["narrator_h2"]["n"]
    results["real"]["narrator_h2~narrator_h1"] = real("narrator_h2", "narrator_h1")

    # ---- nearest authors to the letters (mean cosine Delta to nN-sized samples) ------------
    for qkey, nref in (("beale_all", nN), ("morriss", nN), ("narrator", nB)):
        sc = scalers["fw100"]
        zq = sc.z(sp.vec(docs[qkey], "fw100"))
        rows = []
        for a in A:
            ds = [cosdist(zq, sc.z(sp.vec(d, "fw100"))[None, :])[0] for d in (smp.author_block(a, nref) for _ in range(20)) if d is not None]
            if ds:
                rows.append((a, float(np.mean(ds))))
        ref = "beale_all" if qkey == "narrator" else "narrator"
        rows.append((f"[{ref}]", float(cosdist(zq, sc.z(sp.vec(docs[ref], "fw100"))[None, :])[0])))
        rows.sort(key=lambda x: x[1])
        results["nearest"][qkey] = rows

    # ---- calibration at the Beale sizes -----------------------------------------------------
    cal = results["calibration"]
    conds = {
        "letters_vs_narrator": (nB, nN, ["same_xwork", "same_work", "diff", "same_xgenre", "diff_xgenre", "diff_west"]),
        "morriss_vs_narrator": (nM, nN, ["same_xwork", "same_work", "diff"]),
        "jan4_vs_narrator": (nJ, nN, ["same_xwork", "same_work", "diff"]),
        "letters_vs_morriss": (nB, nM, ["same_xwork", "same_work", "diff"]),
    }
    raw_scores = {}
    for cname, (nq, nk, kinds) in conds.items():
        cal[cname] = {"nq": nq, "nk": nk}
        sets = all_sets if cname == "letters_vs_narrator" else FEATURE_SETS
        for kind in kinds:
            tt = calib_trials(sp, scalers, smp, nq, nk, kind, T, rng, sets=sets)
            raw_scores[(cname, kind)] = tt
            cal[cname][kind] = {fs: summarize(tt, fs) for fs in sets}
            s = cal[cname][kind]["fw100"]
            print(f"  calib {cname:20s} {kind:12s} n={s['n'] if s else 0:4d}  rank1 {s['p_rank1_cos'] if s else float('nan'):.2f}"
                  f"  GI≥.5 {s['p_gi_ge_0.5'] if s else float('nan'):.2f}  ({time.time() - t0:.0f}s)")
        for fs in FEATURE_SETS:
            diff = [t[fs]["gi"] for t in raw_scores[(cname, "diff")]]
            for kind in ("same_xwork", "same_work"):
                if (cname, kind) in raw_scores:
                    cal[cname][f"roc_{kind}_{fs}"] = roc([t[fs]["gi"] for t in raw_scores[(cname, kind)]], diff)

    # ---- framed letters: different writer, same document and subject -------------------------
    fr = {}
    TF = 20 if quick else 100
    for f in framed:
        wl, wn = f["w_letters"], f["w_narr"]
        if wl.n < nB or wn.n < nN:
            continue
        excl = set(f["exclude"])
        tt = []
        for _ in range(TF):
            q, k = smp.block_from(wl, nB)[0], smp.block_from(wn, nN)[0]
            others = [a for a in A if a not in excl]
            others = list(rng.permutation(others)[: len(A) - 2])
            tt.append(compare(sp, scalers, smp, q, k, others, rng, sets=all_sets))
        raw_scores[("framed", f["key"])] = tt
        fr[f["key"]] = {"letters_writer": f["letters_writer"], "narrator": f["narrator"], "pg_ids": f["pg_ids"],
                        "letters_tokens": wl.n, "narrative_tokens": wn.n, "excluded_impostors": sorted(excl),
                        "n_gi_ge_beale": {fs: int(sum(t[fs]["gi"] >= results["real"]["beale_all~narrator"][fs]["gi_mean"]
                                                      for t in tt)) for fs in FEATURE_SETS},
                        **{fs: summarize(tt, fs) for fs in all_sets}}
        s = fr[f["key"]]["fw100"]
        print(f"  framed {f['key']:12s} n={s['n']}  rank1 {s['p_rank1_cos']:.2f}  GI mean {s['gi_mean']:.2f}"
              f"  GI≥.5 {s['p_gi_ge_0.5']:.2f}  char4 GI {fr[f['key']]['char4']['gi_mean']:.2f}  ({time.time() - t0:.0f}s)")
    pooled = [t for (c, _), v in raw_scores.items() if c == "framed" for t in v]
    fr["_pooled"] = {fs: summarize(pooled, fs) for fs in all_sets}
    raw_scores[("letters_vs_narrator", "diff_framed")] = pooled
    cal["framed_letters"] = fr

    # interpretation of the observed scores against the calibration distributions
    interp = {}
    for pname, cname in (("beale_all~narrator", "letters_vs_narrator"), ("morriss~narrator", "morriss_vs_narrator"),
                         ("beale_jan4~narrator", "jan4_vs_narrator"), ("beale_all~morriss", "letters_vs_morriss")):
        interp[pname] = {}
        for fs in FEATURE_SETS:
            obs = results["real"][pname][fs]["gi_mean"]
            obs_d = results["real"][pname][fs]["d_cos"]
            d = {"observed_gi": obs, "observed_d_cos": obs_d}
            for kind in ("same_xwork", "same_work", "same_xgenre", "diff", "diff_xgenre", "diff_west", "diff_framed"):
                v = raw_scores.get((cname, kind))
                if v:
                    d[f"P(GI>=obs|{kind})"] = tail([t[fs]["gi"] for t in v], obs)
                    d[f"P(dcos<=obs|{kind})"] = float(np.mean([t[fs]["d_cos"] <= obs_d for t in v]))
                    d[f"P(rank1|{kind})"] = float(np.mean([t[fs]["rank_cos"] == 1 for t in v]))
                    d[f"n|{kind}"] = len(v)
            for ref in ("diff", "diff_framed"):
                if raw_scores.get((cname, ref)):
                    diff = [t[fs]["gi"] for t in raw_scores[(cname, ref)]]
                    for kind in ("same_xwork", "same_work"):
                        if (cname, kind) in raw_scores:
                            d[f"LR_GI_{kind}_vs_{ref}"] = lr_at([t[fs]["gi"] for t in raw_scores[(cname, kind)]], diff, obs)
            interp[pname][fs] = d
    results["interpretation"] = interp

    # ---- size curve (primary features, cross-work same-author vs different-author) ----------
    curve = []
    for nq in (600, 1300, 2600, 5000, 10000):
        same = calib_trials(sp, scalers, smp, nq, nN, "same_xwork", TS, rng, sets=("fw100",))
        diff = calib_trials(sp, scalers, smp, nq, nN, "diff", TS, rng, sets=("fw100",))
        r = roc([t["fw100"]["gi"] for t in same], [t["fw100"]["gi"] for t in diff])
        curve.append({"nq": nq, "nk": nN, "same": summarize(same, "fw100"), "diff": summarize(diff, "fw100"), "roc": r})
        print(f"  size {nq:6d}: AUC {r['auc']:.2f}  FNR@.5 {r['at_0.5']['fnr']:.2f}  FPR@.5 {r['at_0.5']['fpr']:.2f}"
              f"  rank1 same {curve[-1]['same']['p_rank1_cos']:.2f} diff {curve[-1]['diff']['p_rank1_cos']:.2f}  ({time.time() - t0:.0f}s)")
    results["size_curve"] = curve

    # ---- profiles ---------------------------------------------------------------------------
    prof = {k: profile(seg[k]) for k in ("narrator", "beale_all", "beale_jan4", "beale_may9", "morriss")}
    pool_prof = []
    for _ in range(60 if quick else 300):
        a = A[rng.integers(len(A))]
        ws = smp.by_author[a]
        w = ws[rng.integers(len(ws))]
        b = para_block(w, nB, rng)
        if b:
            p = profile(b)
            p["author"] = a
            pool_prof.append(p)
    keys = [k for k in prof["narrator"] if k not in ("n_words", "n_sentences")]
    pct = {}
    for seg_k, p in prof.items():
        pct[seg_k] = {k: float(np.mean([q[k] <= p[k] for q in pool_prof])) for k in keys}
    # same- vs different-author absolute differences of profile features at letters/narrator sizes
    pdiff = {k: {"same": [], "diff": []} for k in keys}
    for _ in range(60 if quick else 300):
        x = A[rng.integers(len(A))]
        y = A[rng.integers(len(A))]
        for kind, yy in (("same", x), ("diff", y if y != x else None)):
            if yy is None:
                continue
            wx = smp.by_author[x][rng.integers(len(smp.by_author[x]))]
            wy = smp.by_author[yy][rng.integers(len(smp.by_author[yy]))]
            bq, bk = para_block(wy, nB, rng), para_block(wx, nN, rng)
            if bq and bk:
                pq_, pk_ = profile(bq), profile(bk)
                for k in keys:
                    pdiff[k][kind].append(abs(pq_[k] - pk_[k]))
    obs_d = {k: abs(prof["beale_all"][k] - prof["narrator"][k]) for k in keys}
    results["profiles"] = {
        "segments": prof, "pool_percentile": pct,
        "pool_quantiles": {k: [float(x) for x in np.quantile([q[k] for q in pool_prof], [0.05, 0.5, 0.95])] for k in keys},
        "letters_vs_narrator_absdiff": {k: {"observed": obs_d[k],
                                            "P(absdiff<=obs|same)": float(np.mean(np.array(pdiff[k]["same"]) <= obs_d[k])),
                                            "P(absdiff<=obs|diff)": float(np.mean(np.array(pdiff[k]["diff"]) <= obs_d[k]))}
                                        for k in keys},
    }

    # ---- word-level look at the claimed anachronisms (local, dated pool only) ----------------
    results["anachronisms"] = anachronism_check(works + load_dated(), seg)

    results["runtime_s"] = round(time.time() - t0, 1)
    results["generated"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    OUT_JSON.write_text(json.dumps(results, indent=1))
    print(f"-> {OUT_JSON.relative_to(ROOT)}  ({results['runtime_s']}s)")
    return results


ANACHRONISM_TERMS = {
    "stampede/stampeding": r"\bstamped(e|es|ed|ing|o|os)\b",
    "improvised": r"\bimprovis(ed|e|ing)\b",
    "appliances": r"\bappliances?\b",
    "exhilarating": r"\bexhil[ae]rating\b",
    "advent (of weather etc.)": r"\badvent\b",
    "game is worth the candle": r"worth the candle",
}


def anachronism_check(works, seg):
    """Where do words that have been called anachronistic occur in the pamphlet, and which dated
    local texts use them? Local evidence only: a small, non-random sample of dated texts; absence
    proves nothing; Gutenberg editions may postdate the first edition."""
    out = {}
    for label, pat in ANACHRONISM_TERMS.items():
        rx = re.compile(pat, re.I)
        in_pamphlet = []
        for k in ("narrator", "beale_jan4", "beale_jan5", "beale_may9", "morriss"):
            for m in rx.finditer(seg[k]):
                in_pamphlet.append({"segment": k, "context": seg[k][max(0, m.start() - 60): m.end() + 30]})
        hits = []
        for w in works:
            m = rx.findall(w.text)
            if m:
                ctx = rx.search(w.text)
                hits.append({"source": w.author, "pg_id": w.pid, "year": w.year, "n": len(m),
                             "example": w.text[max(0, ctx.start() - 60): ctx.end() + 40].replace("\n", " ")})
        hits.sort(key=lambda h: (int(h["year"][:4]), h["year"]))
        n_before = {str(y): sum(1 for w in works if w.year[:4].isdigit() and int(w.year[:4]) < y) for y in (1823, 1830, 1840)}
        out[label] = {"in_pamphlet": in_pamphlet, "dated_hits": hits,
                      "earliest_local": hits[0]["year"] if hits else None,
                      "n_local_texts_dated_before": n_before}
    return out


# =============================================================================================
# 10. Report
# =============================================================================================
def _p(x):
    return "–" if x is None else f"{100 * x:.0f}%"


def _f(x, d=2):
    return "–" if x is None else f"{x:.{d}f}"


def _cnt(p, n):
    return f"{round(p * n)}/{n}"


KIND_LABEL = {
    "same_work": "same author, same work (two separate passages)",
    "same_xwork": "same author, different works",
    "same_xgenre": "same author, letters vs. a non-letter work",
    "diff": "different authors (random pairs)",
    "diff_xgenre": "different authors, letters vs. non-letter work",
    "diff_west": "different authors, both on Western/plains subjects",
    "diff_framed": "different writers in one document (framed letters)",
}


# Dated notes printed under the report's first line, so that a regenerated report keeps them.
CHANGES = [
    'Regenerated 2026-12-10 on the pamphlet text corrected against the printed pages (12 fixes of 2026-12-05, `results/viemeister_photo_check.md`). The run of 2026-12-04, on the uncorrected Wikisource transcription, had 3,960 words of narrator and 2,702 of letters. It gave GI 0.85, with 0 of 900 different-author pairs and 6 of 500 framed-letter trials (5 mitchell, 1 paine_twain) at or above it, and likelihood ratios against framed letters of about 20 (at least 10) and about 3. The calibration passages are redrawn when the text lengths change, so the small counts moved much more than the Beale score did. The verdict is unchanged.',
]


def write_report(res, src):
    S, real, cal, it = res["sizes"], res["real"], res["calibration"], res["interpretation"]
    so = src["source"]
    L = []
    add = L.append
    lv = cal["letters_vs_narrator"]
    b = real["beale_all~narrator"]
    ib = it["beale_all~narrator"]["fw100"]
    ib4 = it["beale_all~narrator"]["char4"]
    fr = cal["framed_letters"]
    fdocs = [k for k in fr if not k.startswith("_")]
    fmax = max(fr[k]["fw100"]["gi_mean"] for k in fdocs)
    fmax_q95 = max(fr[k]["fw100"]["gi_quantiles"][4] for k in fdocs)
    nearest = [x for x in res["nearest"]["beale_all"] if not x[0].startswith("[")]
    name = {p["author"]: p["name"] for p in res["pool"]}
    n_auth = len({p["author"] for p in res["pool"]})
    n_pool_diff = ib["n|diff"] + ib["n|diff_xgenre"] + ib["n|diff_west"]
    k_pool_diff = round(ib["P(GI>=obs|diff)"] * ib["n|diff"] + ib["P(GI>=obs|diff_xgenre)"] * ib["n|diff_xgenre"] +
                        ib["P(GI>=obs|diff_west)"] * ib["n|diff_west"])
    n_fr, k_fr = ib["n|diff_framed"], round(ib["P(GI>=obs|diff_framed)"] * ib["n|diff_framed"])
    n_diff_total, k_diff_total = n_pool_diff + n_fr, k_pool_diff + k_fr
    fr_hits = ", ".join(f"{fr[k]['n_gi_ge_beale']['fw100']} {k}" for k in fdocs if fr[k].get("n_gi_ge_beale", {}).get("fw100"))
    up_pool, up_fr = binom_upper(k_pool_diff, n_pool_diff), binom_upper(k_fr, n_fr)
    pool_closer = f"all {n_pool_diff}" if k_pool_diff == 0 else f"{n_pool_diff - k_pool_diff} of {n_pool_diff}"
    co = src.get("corrections") or {}
    corrected = (f" The analyzed text (`text_clean`, the segments and the paragraphs) carries {len(co['fixes'])} "
                 f"corrections against the printed pages, made on {co['date']} and listed in that file's "
                 f"`corrections` block; the transcription as fetched is kept in `{co['original_backup']}`."
                 ) if co.get("fixes") else ""
    p_sw, p_sx = ib["P(GI>=obs|same_work)"], ib["P(GI>=obs|same_xwork)"]
    fpr_fr_05 = fr["_pooled"]["fw100"]["p_gi_ge_0.5"]
    roc_x, roc_w = lv["roc_same_xwork_fw100"], lv["roc_same_work_fw100"]
    h = real["narrator_h2~narrator_h1"]["fw100"]
    m = real["morriss~narrator"]["fw100"]
    bm = real["beale_all~morriss"]["fw100"]

    add("# Stylometry: did the narrator of *The Beale Papers* write the Beale letters?")
    add("")
    add(f"Generated by `beale/stylometry.py` (`.venv/bin/python -m beale.stylometry`, seed {res['params']['seed']}, "
        f"{res['generated']}); every number below is in `results/stylometry.json`.")
    add("")
    for note in CHANGES:
        add(note)
        add("")
    add("## Bottom line")
    add("")
    add(f"* **The letters are closer to the narrator than to any of {n_auth} control authors.** On the 100 most frequent "
        f"function words (personal pronouns excluded), the three Beale letters ({S['beale_all']:,} words) are at cosine "
        f"Delta {_f(b['fw100']['d_cos'])} from the narrator's text ({S['narrator']:,} words). Among the narrator and "
        f"{b['fw100']['n_cand'] - 1} control authors, each represented by a sample of the narrator's length, the narrator "
        f"ranks first in {_p(b['fw100']['p_rank1_cos'])} of {res['params']['R']} draws. The nearest real author is "
        f"{name.get(nearest[0][0], nearest[0][0])}, at a mean distance of {_f(nearest[0][1])}. A typical control "
        f"author is at {_f(b['fw100']['d_cos_competitors_median'])}.")
    add(f"* **General Impostors** gives a score of {_f(b['fw100']['gi_mean'])} ± {_f(b['fw100']['gi_sd'])} on function "
        f"words and {_f(b['char4']['gi_mean'])} on masked character 4-grams (1 = the narrator beats every impostor in "
        f"every iteration).")
    add(f"* **The calibration explains what that score means.** At exactly these sizes, {k_pool_diff} of "
        f"{n_pool_diff} different-author pairs from the pool reached a GI of {_f(ib['observed_gi'])} or more. These "
        f"were random pairs, letters-versus-narrative pairs, and same-subject (West/plains) pairs. Among genuine "
        f"letters framed by a different narrator in the same book, {k_fr} of {n_fr} trials reached it"
        f"{' (' + fr_hits + ')' if fr_hits else ''}. Those {n_fr} trials come from only {len(fdocs)} editions; their "
        f"means run from {_f(min(fr[k]['fw100']['gi_mean'] for k in fdocs))} to {_f(fmax)}. Same-author pairs "
        f"reach the Beale score in {_p(p_sw)} of cases when both passages come from one work, and in {_p(p_sx)} "
        f"when they come from different works.")
    add(f"* **The method is weak at these sizes, but in only one direction.** A rule that says 'same author if GI ≥ 0.5' "
        f"has a false-positive rate of {_p(roc_x['at_0.5']['fpr'])} on random different-author pairs and "
        f"{_p(fpr_fr_05)} on framed letters. Its false-negative rate is {_p(roc_x['at_0.5']['fnr'])} for passages "
        f"from different works by one author, and {_p(roc_w['at_0.5']['fnr'])} for passages from the same work. The "
        f"ROC AUC is {_f(roc_x['auc'])} across works and {_f(roc_w['auc'])} within a work. A low score would "
        f"therefore have proved nothing. A score this high is rare unless the author is the same.")
    add(f"* **Verdict: on word choice, the Beale letters are the narrator's writing.** They are closer to his "
        f"narrative than {_p(1 - p_sw)} of same-author passage pairs taken from one book. They are also closer than "
        f"{pool_closer} different-author pairs from the pool and {n_fr - k_fr} of {n_fr} framed-letter trials. "
        f"Measured against the most relevant alternative, genuine letters framed by someone else, the likelihood "
        f"ratio is about {p_sw / max(k_fr / n_fr, 1e-9):.0f} (at least {p_sw / up_fr:.0f}), taking same-book "
        f"passage pairs as the same-author reference. Taking passages from different works as the reference, it is "
        f"about {p_sx / max(k_fr / n_fr, 1e-9):.0f}. The narrator either wrote them or rewrote "
        f"them thoroughly; the letters show no trace of a separate writer of the 1820s. That supports the hoax "
        f"reading, in which the story is fiction and the unsolved ciphers probably carry no message. It is not "
        f"proof. This is one short pair of texts, the framed-letter control rests on five books, and stylometry "
        f"cannot exclude a narrator who rewrote genuine letters in his own words. Whether the ciphers are empty has "
        f"to be settled by their own statistics.")
    add(f"* **Morriss's statement** ({S['morriss']} words) is also closest to the narrator: GI {_f(m['gi_mean'])}, "
        f"ranked first in {_p(m['p_rank1_cos'])} of draws. That proves little, because the narrator says he 'reduced "
        f"[it] to writing'.")
    add("")

    # ---- 1. source ------------------------------------------------------------------------
    add("## 1. Source and segmentation")
    add("")
    add(f"* Text: Wikisource, [{so['title']}]({so['page_url']}), main-page revision {so['revid']} (page id "
        f"{so['pageid']}). It was fetched with one MediaWiki `action=parse` request (User-Agent `{so['user_agent']}`, "
        f"about {so['fetched_utc']}). The page transcludes the validated (proofread level 4) transcription of the 1885 "
        f"Lynchburg print, `Page:Beale Papers.djvu/1-23`. The rendered HTML, the wikitext, a cleaned text and every "
        f"paragraph with its label are stored in `data/sources/beale_papers_text.json`.{corrected}")
    add("* Segmentation uses fixed anchor phrases (listed in the JSON). Each anchor must match exactly once, and a "
        "label lasts until the next anchor.")
    add("")
    add("| segment | words | pages | content |")
    add("|---|---:|---|---|")
    pages = {}
    for r in src["paragraphs"]:
        pages.setdefault(r["label"], set()).add(r["page"])
    desc = {"narrator": "the anonymous author's own text, including the sketch of Morriss's life (pp. 5–6)",
            "beale_jan4": "letter dated Lynchburg, 4 Jan 1822 (body only, no dateline)",
            "beale_jan5": "letter dated Lynchburg, 5 Jan 1822",
            "beale_may9": "letter dated St. Louis, 9 May 1822 (addressed 'Robt. Morris')",
            "morriss": "Morriss's statement in quotation marks (pp. 8–9), 'reduced to writing' by the narrator"}
    for k in ("narrator", "beale_jan4", "beale_jan5", "beale_may9", "morriss"):
        pg = sorted(pages.get(k, []))
        add(f"| {k} | {S[k]:,} | {pg[0]}–{pg[-1]} | {desc[k]} |")
    add(f"| **beale_all** | **{S['beale_all']:,}** | | the three letters together |")
    ex = src["excluded_words_by_label"]
    add("")
    add(f"Excluded from the analysis: the Declaration of Independence ({ex.get('doi', 0):,} words), the three cipher "
        f"number blocks, the B2 plaintext ({ex.get('b2_plaintext', 0)} words, which is Beale's text but was produced by "
        f"decipherment), headings, datelines, the title page and the Wikisource license notes. A variant narrator text "
        f"without the Morriss biography ({S['narrator_no_bio']:,} words) checks that the biography, which some readers "
        f"attribute to the publisher, does not drive the result.")
    add("")
    add("Two facts in the pamphlet limit what any style test can show. First, the narrator says the papers 'were "
        "carefully copied'. Second, everything was set in type by one compositor in 1885. Spelling and punctuation "
        "therefore reflect the 1885 printing, not the writers. Only word choice is used as evidence; punctuation is "
        "shown for description only.")
    add("")

    # ---- 2. controls ----------------------------------------------------------------------
    add("## 2. Controls")
    add("")
    nw = len(res["pool"])
    ntok = sum(p["tokens_used"] for p in res["pool"])
    add(f"**Impostor and calibration pool:** {n_auth} American authors, {nw} works and {ntok / 1e6:.1f} M words, all "
        "taken from the local Project Gutenberg copies (`hf_manu_gutenberg`, gaps filled from `hf_pgen` and "
        "`hf_sedthh`). The pool favors Virginia and the South, people writing roughly 1820–1890, letters and travel "
        "narratives, and Western plains or Santa Fe subjects. Each text was cleaned as follows: Gutenberg header "
        "stripped; bracketed notes, footnotes, editor's notes ('--ED.'), headings, verse and tables removed; 5% "
        "trimmed at each end; long works cut to their central 150,000 words.")
    add("")
    add("| author | region | life | works used (PG id, date, genre) |")
    add("|---|---|---|---|")
    byA = {}
    for p in res["pool"]:
        byA.setdefault(p["author"], []).append(p)
    for key, nm, region, life, _ in POOL:
        if key not in byA:
            continue
        ws = "; ".join(f"{p['pg_id']} ({p['year']}, {p['genre']}{', West' if p['topic'] else ''})" for p in byA[key])
        add(f"| {nm} | {region} | {life} | {ws} |")
    add("")
    add("**Framed letters.** These are the closest available analogue of the pamphlet if Beale were real. In each "
        "edition below, an editor's narrative surrounds another person's letters: different writers, one document, "
        "one subject, and letters copied by the narrator. Quoted letters were separated by layout (indentation or "
        "opening quotation marks).")
    add("")
    add("| document (PG) | letters by | narrative by | letters / narrative words | impostors left out |")
    add("|---|---|---|---|---|")
    for k in fdocs:
        f = fr[k]
        add(f"| {k} ({', '.join(map(str, f['pg_ids']))}) | {f['letters_writer']} | {f['narrator']} | "
            f"{f['letters_tokens']:,} / {f['narrative_tokens']:,} | {', '.join(f['excluded_impostors']) or '–'} |")
    add("")

    # ---- 3. methods -----------------------------------------------------------------------
    fs = res["feature_sets"]
    add("## 3. Methods")
    add("")
    add(f"* **Features.** The primary set is the 100 most frequent function words in the pool, each author weighted "
        f"equally, with personal pronouns excluded: `{' '.join(fs['fw100'][:30])} …`. Pronouns are dropped because "
        "letters ('you', 'we') and narrative ('I', 'he') differ in them by genre. The secondary set is the 1,000 "
        "most frequent character 4-grams after 'text distortion': every word outside the 300 most frequent, and "
        "every personal pronoun, is masked letter by letter. That keeps function words and word-length patterns but "
        "hides topic. Delta-only variants: 50 and 150 function words, function words including pronouns, and the "
        "plain 100 most frequent words.")
    add("* **Burrows' Delta and cosine Delta.** Features are z-scored with means and SDs from 2,500-word chunks of "
        "the pool, up to 12 per author. The questioned text is compared with the narrator and with one "
        "narrator-sized sample from each control author. Two authors are dropped at random each time, so that the "
        "candidate count matches the calibration trials. This is repeated with fresh samples; we report the "
        "narrator's rank.")
    add("* **General Impostors** (Koppel & Winter 2014). There are 100 iterations. Each uses a random half of the "
        "features and 20 random impostor samples, drawn from 4 samples per control author and sized like the text "
        "they stand in for. Similarity is the cosine on z-scores. The score is the share of iterations in which the "
        "narrator is closer to the letters than every impostor. It is computed in both directions and averaged. The "
        "parameters were fixed in advance and not tuned on the Beale texts.")
    add("* **Calibration.** The same procedure was run on pairs drawn from the pool, with the questioned text the "
        "length of the letters and the known text the length of the narrator. The author or authors of each pair "
        "are excluded from the impostors, so the true author is never among them (the open-set situation of the "
        "Beale case). Conditions: " + "; ".join(f"*{v}*" for v in KIND_LABEL.values()) +
        f". There are {res['params']['T']} trials per condition and 100 per framed document. Repeated at the "
        "sizes of the Morriss statement and of the 4 January letter, and as a size curve.")
    add("* **Profiles:** sentence length, punctuation rates, word length, MATTR, and rates of selected words. "
        "These are descriptive only.")
    add("")

    # ---- 4. calibration -------------------------------------------------------------------
    add(f"## 4. Calibration: what these methods can do with {S['beale_all']:,} vs. {S['narrator']:,} words")
    add("")
    add("| condition | pairs | narrator-equivalent ranked 1st (cos Δ) | GI median [5–95%] | GI ≥ 0.5 | GI ≥ 0.8 | "
        f"GI ≥ Beale ({_f(ib['observed_gi'])}) |")
    add("|---|---:|---:|---|---:|---:|---:|")
    for kind in ("same_work", "same_xwork", "same_xgenre", "diff", "diff_xgenre", "diff_west", "diff_framed"):
        s = fr["_pooled"]["fw100"] if kind == "diff_framed" else lv.get(kind, {}).get("fw100")
        if not s:
            continue
        q = s["gi_quantiles"]
        add(f"| {KIND_LABEL[kind]} | {s['n']} | {_p(s['p_rank1_cos'])} | {_f(q[2])} [{_f(q[0])}–{_f(q[4])}] | "
            f"{_p(s['p_gi_ge_0.5'])} | {_p(s['p_gi_ge_0.8'])} | {_p(ib[f'P(GI>=obs|{kind})'])} |")
    add("")
    add(f"Error rates of the rule 'same author if GI ≥ 0.5' (function words) at the Beale sizes:")
    add("")
    add("| same-author reference | AUC | FPR at 0.5 | FNR at 0.5 | equal-error threshold | EER (FNR / FPR) |")
    add("|---|---:|---:|---:|---:|---|")
    for lab, r in (("same work", roc_w), ("different works", roc_x)):
        add(f"| {lab} | {_f(r['auc'])} | {_p(r['at_0.5']['fpr'])} | {_p(r['at_0.5']['fnr'])} | {_f(r['eer_threshold'])} "
            f"| {_p(r['eer_fnr'])} / {_p(r['eer_fpr'])} |")
    add("")
    add("Delta as an attribution rule ('the narrator wrote the letters if he ranks first'), cosine Delta, function words:")
    add("")
    add("| condition | P(rank 1) |")
    add("|---|---:|")
    for kind in ("same_work", "same_xwork", "diff", "diff_framed"):
        add(f"| {KIND_LABEL[kind]} | {_p(ib[f'P(rank1|{kind})'])} |")
    add("")
    add("Framed letters, edition by edition (function words; questioned = letters, known = narrative):")
    add("")
    add(f"| document | GI mean | GI 95th pct | trials ≥ Beale ({_f(ib['observed_gi'])}) | ranked 1st | char-4gram GI mean |")
    add("|---|---:|---:|---:|---:|---:|")
    for k in fdocs:
        f = fr[k]
        add(f"| {k} | {_f(f['fw100']['gi_mean'])} | {_f(f['fw100']['gi_quantiles'][4])} | "
            f"{f.get('n_gi_ge_beale', {}).get('fw100', '–')}/{f['fw100']['n']} | {_p(f['fw100']['p_rank1_cos'])} "
            f"| {_f(f['char4']['gi_mean'])} |")
    add("")
    add("Size curve: questioned text of n words against a known text the length of the narrator; same author from a "
        "different work vs. different authors; function-word GI.")
    add("")
    add("| questioned words | AUC | FPR at 0.5 | FNR at 0.5 | same author ranked 1st | different author ranked 1st |")
    add("|---:|---:|---:|---:|---:|---:|")
    for c in res["size_curve"]:
        add(f"| {c['nq']:,} | {_f(c['roc']['auc'])} | {_p(c['roc']['at_0.5']['fpr'])} | {_p(c['roc']['at_0.5']['fnr'])} "
            f"| {_p(c['same']['p_rank1_cos'])} | {_p(c['diff']['p_rank1_cos'])} |")
    add("")
    add("**How weak is it?** At these sizes the test misses most same-author pairs. Two passages by one author from "
        "different books usually look like strangers, because genre, subject and date move function-word rates as "
        "much as authorship does. Two passages from the same book are recognized (GI ≥ 0.5) only "
        f"{_p(1 - roc_w['at_0.5']['fnr'])} of the time. False "
        "alarms are rare, because different authors almost never produce the kind of similarity that the letters "
        "and the narrator show. The evidence is therefore asymmetric: an unusually high score means something; a low "
        "one would not.")
    add("")

    # ---- 5. results -----------------------------------------------------------------------
    add("## 5. Results")
    add("")
    add("| questioned ~ known | words | cos Δ | Burrows Δ | known ranked 1st | median rank | GI (function words) | GI (char 4-grams) |")
    add("|---|---|---:|---:|---:|---:|---:|---:|")
    rows = [("beale_all~narrator", "beale_all", "narrator"), ("beale_jan4~narrator", "beale_jan4", "narrator"),
            ("beale_may9~narrator", "beale_may9", "narrator"), ("beale_all~narrator_no_bio", "beale_all", "narrator_no_bio"),
            ("narrator~beale_all", "narrator", "beale_all"), ("morriss~narrator", "morriss", "narrator"),
            ("beale_all~morriss", "beale_all", "morriss"), ("narrator_h2~narrator_h1", "narrator_h2", "narrator_h1")]
    for pn, a, bb in rows:
        r, r4 = real[pn]["fw100"], real[pn]["char4"]
        add(f"| {pn} | {S[a]:,} / {S[bb]:,} | {_f(r['d_cos'])} | {_f(r['d_burrows'])} | {_p(r['p_rank1_cos'])} | "
            f"{r['median_rank_cos']:.0f} of {r['n_cand']} | {_f(r['gi_mean'])} | {_f(r4['gi_mean'])} |")
    add("")
    add(f"For scale, the narrator's two halves ({S['narrator_h1']:,} and {S['narrator_h2']:,} words) score GI "
        f"{_f(h['gi_mean'])} against each other, ranked first in {_p(h['p_rank1_cos'])} of draws. The halves are "
        f"smaller and therefore noisier, but the letters are at least as close to the narrator as one half of his "
        f"own text is to the other. The 4 January letter alone ({S['beale_jan4']:,} words) gives GI "
        f"{_f(real['beale_jan4~narrator']['fw100']['gi_mean'])}. The St. Louis letter ({S['beale_may9']} words) and "
        f"the 5 January letter ({S['beale_jan5']} words) are too short to judge alone.")
    add("")
    add("Against the calibration (function words; the share of pairs at least as extreme as the Beale pair):")
    add("")
    add("| condition | GI ≥ observed | cos Δ ≤ observed |")
    add("|---|---:|---:|")
    for kind in ("same_work", "same_xwork", "same_xgenre", "diff", "diff_xgenre", "diff_west", "diff_framed"):
        n = ib[f"n|{kind}"]
        add(f"| {KIND_LABEL[kind]} | {_cnt(ib[f'P(GI>=obs|{kind})'], n)} | {_cnt(ib[f'P(dcos<=obs|{kind})'], n)} |")
    add("")
    add(f"**Different-author pairs from the pool:** {k_pool_diff} of {n_pool_diff} reached the Beale score. The 95% "
        f"upper bound on that rate is {up_pool * 100:.1f}%. Against it, the likelihood ratio is at least "
        f"{p_sw / up_pool:.0f} with same-book pairs as the same-author reference, and at least {p_sx / up_pool:.0f} "
        f"with passages from different works.")
    add("")
    add(f"**Framed letters:** {k_fr} of {n_fr} trials reached the Beale score"
        f"{' (' + fr_hits + ')' if fr_hits else ''}. That is {100 * k_fr / n_fr:.1f}%, with a 95% upper bound of "
        f"{up_fr * 100:.1f}%. The likelihood ratio is about {p_sw / max(k_fr / n_fr, 1e-9):.0f} (at least "
        f"{p_sw / up_fr:.0f}) with same-book pairs as the reference, and about {p_sx / max(k_fr / n_fr, 1e-9):.0f} "
        f"(at least {p_sx / up_fr:.1f}) with passages from different works. Those trials come from only "
        f"{len(fdocs)} documents and are not independent; the per-document means run up to {_f(fmax)}. The "
        f"exceedances come from two editions with known contamination. In the Mitchell volume, the editor (Maria "
        f"Mitchell's sister) quotes Maria's journal without indentation in places, so the 'narrative' side is "
        f"partly Maria's own words. In Paine's edition of Twain, some indented passages are Twain's. The layout "
        f"split was not corrected by hand, so these controls err on the side of making different writers look "
        f"alike.")
    add("")
    add("**Robustness (cosine Delta; share of draws in which the narrator ranks first for the letters):**")
    add("")
    add("| feature set | letters ~ narrator: cos Δ | ranked 1st | same-author pairs ranked 1st: same work | same author, letters vs. other genre | different-author pairs ranked 1st |")
    add("|---|---:|---:|---:|---:|---:|")
    for fsn in ("fw100", "fw50", "fw150", "fw100+pron", "mfw100", "char4"):
        r = b[fsn]
        add(f"| {fsn} | {_f(r['d_cos'])} | {_p(r['p_rank1_cos'])} | {_p(lv['same_work'][fsn]['p_rank1_cos'])} | "
            f"{_p(lv['same_xgenre'][fsn]['p_rank1_cos'])} | {_p(lv['diff'][fsn]['p_rank1_cos'])} |")
    add("")
    add(f"With personal pronouns included, the narrator ranks first in {_p(b['fw100+pron']['p_rank1_cos'])} of "
        f"draws; on the plain 100 most frequent words, in {_p(b['mfw100']['p_rank1_cos'])}. That is well above the "
        f"different-author rate but below the rate for same-book passages. This is the weakest point of the result. "
        f"The letters are written to 'you' about 'our' enterprise, while the narrative speaks of 'I', 'he' and "
        f"'Mr. Morriss', and pronouns separate texts by genre. Same-author pairs that cross genres rank first only "
        f"{_p(lv['same_xgenre']['fw100+pron']['p_rank1_cos'])} of the time on that feature set. Pronouns were left "
        f"out of the primary set for this reason when the method was designed, before any Beale result was seen.")
    add("")
    add("**Nearest authors to the letters** (mean cosine Δ to 20 narrator-sized samples per author; function words):")
    add("")
    add(" · ".join(f"{('**' + x[0] + '**') if x[0].startswith('[') else name.get(x[0], x[0])} {_f(x[1])}"
                   for x in res["nearest"]["beale_all"][:10]))
    add("")
    add("**Nearest authors to the narrator** (letter-sized samples): " +
        " · ".join(f"{('**' + x[0] + '**') if x[0].startswith('[') else name.get(x[0], x[0])} {_f(x[1])}"
                   for x in res["nearest"]["narrator"][:10]))
    add("")
    mk = res["markers"]
    add(f"**What the letters and the narrator share.** The correlation of their z-score profiles over the 100 "
        f"function words is {_f(mk['corr_z_letters_narrator'])} (Morriss–narrator {_f(mk['corr_z_morriss_narrator'])}, "
        f"letters–Morriss {_f(mk['corr_z_letters_morriss'])}). The strongest shared deviations from the pool, as z "
        f"for letters / narrator, are: " + ", ".join(f"*{w}* {zb:+.1f}/{zn:+.1f}" for w, zb, zn, _ in mk["shared"][:12]) +
        ". The largest divergences: " + ", ".join(f"*{w}* {zb:+.1f}/{zn:+.1f}" for w, zb, zn, _ in mk["divergent"][:6]) + ".")
    add("")
    P = res["profiles"]
    add("**Profiles** (descriptive; the pool 5–50–95% range is for letter-sized passages; punctuation reflects the 1885 compositor):")
    add("")
    add("| feature | narrator | letters | 4 Jan | 9 May | Morriss | pool 5% / 50% / 95% |")
    add("|---|---:|---:|---:|---:|---:|---|")
    for k in ("sent_len_mean", "sent_len_median", "commas_per_100w", "semicolons_per_1000w", "dashes_per_1000w",
              "word_len_mean", "long_words_pct", "mattr500", "per1000_upon", "per1000_which", "per1000_such",
              "per1000_this", "per1000_very", "per1000_doubtless", "per1000_however", "per1000_will", "per1000_that"):
        seg = P["segments"]
        q = P["pool_quantiles"][k]
        add(f"| {k} | {_f(seg['narrator'][k])} | {_f(seg['beale_all'][k])} | {_f(seg['beale_jan4'][k])} | "
            f"{_f(seg['beale_may9'][k])} | {_f(seg['morriss'][k])} | {_f(q[0])} / {_f(q[1])} / {_f(q[2])} |")
    add("")
    add("Both the narrator and the letters use long sentences, *this* and *upon* and *which* above the pool median, "
        "and *very* rarely. *doubtless* is rare in the pool but occurs in both. Each such feature on its own is weak "
        "evidence. The function-word tests above combine them.")
    add("")

    # ---- 6. Morriss ----------------------------------------------------------------------------
    im = it["morriss~narrator"]["fw100"]
    ibm = it["beale_all~morriss"]["fw100"]
    add("## 6. Morriss's statement")
    add("")
    add(f"Morriss's quoted statement ({S['morriss']} words) is closest to the narrator: cosine Δ {_f(m['d_cos'])}, "
        f"ranked first in {_p(m['p_rank1_cos'])} of draws, GI {_f(m['gi_mean'])}. At this size, GI reaches "
        f"{_f(im['observed_gi'])} in {_p(im['P(GI>=obs|diff)'])} of different-author pairs, "
        f"{_p(im['P(GI>=obs|same_work)'])} of same-work pairs and {_p(im['P(GI>=obs|same_xwork)'])} of cross-work "
        f"pairs. The narrator says he 'reduced to writing' what Morriss told him, so the result fits either story "
        f"and says nothing about Beale. The letters and Morriss's statement score GI {_f(bm['gi_mean'])} against each "
        f"other: {_p(ibm['P(GI>=obs|diff)'])} of different-author and {_p(ibm['P(GI>=obs|same_work)'])} of same-work "
        f"pairs reach that at these sizes ({S['beale_all']:,} vs. {S['morriss']} words). That is compatible with one "
        f"writer behind all three voices, but the statement is too short to add much.")
    add("")

    # ---- 7. anachronisms -----------------------------------------------------------------------
    an = res["anachronisms"]
    add("## 7. Words called anachronistic (local check only)")
    add("")
    add("Nickell (1982) is usually cited for 'stampede' in the 4 January 1822 letter. The other words below were "
        "checked for completeness; whether each has been claimed as an anachronism is not verified here. The only "
        "dated evidence available locally is the pool, Thwaites' *Early Western Travels* reprints of texts from "
        "1818–1847 (the 1904–07 editorial notes removed), and the *Southern Literary Messenger* for 1834–36. "
        f"Only {an['stampede/stampeding']['n_local_texts_dated_before']['1823']} local texts date from before 1823, "
        f"and {an['stampede/stampeding']['n_local_texts_dated_before']['1830']} from before 1830.")
    add("")
    add("| word (where in the pamphlet) | earliest local dated use | local uses before 1830 |")
    add("|---|---|---|")
    for k, v in an.items():
        where = ", ".join(sorted({x["segment"] for x in v["in_pamphlet"]})) or "–"
        early = [x for x in v["dated_hits"] if int(x["year"][:4]) < 1830]
        first = v["dated_hits"][0] if v["dated_hits"] else None
        add(f"| {k} ({where}) | {(first['year'] + ': ' + first['source']) if first else 'none'} | "
            f"{', '.join(x['source'] + ' ' + x['year'] for x in early) or 'none'} |")
    add("")
    add("In this small local sample, 'stampede' first appears in Gregg's *Commerce of the Prairies* (1844). It is "
        "absent from James's 1823 account of Long's 1819–20 plains expedition, Pattie (1831), Catlin's letters "
        "(1830s) and Irving's Western books (1836–37). That fits the claim but cannot establish it: only a dated "
        "historical dictionary or a large dated corpus can, and this run had neither. 'Exhilarating', 'advent' and "
        "'appliances' occur before 1823 in the local texts, and 'the game is worth the candle' is an old proverb. "
        "None of these supports an anachronism claim. All anachronism claims remain **unverified** here.")
    add("")

    # ---- 8. caveats --------------------------------------------------------------------------
    add("## 8. Caveats")
    add("")
    add(f"1. **Size.** {S['beale_all']:,} words of letters against {S['narrator']:,} of narrative is below the range "
        "where function-word stylometry is reliable, usually reckoned at 5,000 or more words a side. The calibration "
        "measures the cost: most true same-author pairs are missed. The positive finding rests on the score being "
        "far out in the tail.")
    add("2. **One pair.** This is a single observation. The tail probabilities rest on a few hundred simulated "
        "pairs. The framed-document control rests on only 5 documents, whose trials are not independent, and two "
        "of them (Mitchell, Twain/Paine) mix some of the letter-writer's words into the 'narrative' side. Tail "
        "probabilities of 1% or less cannot be pinned down with this many cases.")
    add("3. **'Wrote' vs. 'rewrote'.** The test measures who chose the printed words. A narrator who rewrote "
        "genuine letters in his own idiom would produce the same signal. That would still mean the letters as "
        "printed are not Beale's, but it does not by itself prove the ciphers empty.")
    add("4. **Same printing.** Punctuation and spelling are the compositor's and are not used as evidence. Shared "
        "1885 house style cannot explain function-word choice.")
    add("5. **Topic and register.** Function words are not entirely free of topic. The same-subject (West) and "
        "framed-letter controls address this, but no control matches the pamphlet exactly: a short, single-topic "
        "text whose parts quote and paraphrase each other.")
    add("6. **Pool.** The pool is 54 published authors from Project Gutenberg, not a sample of 1820s or 1880s "
        "Virginians. It includes no writing by James B. Ward or other suggested authors. The test asks 'narrator or "
        "someone else'; it cannot name the narrator.")
    add("7. **Choices.** The features, GI parameters and pool were fixed before the full run. The primary feature "
        "set excludes pronouns for the genre reason given above. A quick development run was inspected before the "
        "framed-letter control and the report were added. The variants in §5 show the conclusion does not hinge "
        "on one setting.")
    add("")
    OUT_MD.write_text("\n".join(L) + "\n")
    print(f"-> {OUT_MD.relative_to(ROOT)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", default="run", choices=["run", "fetch", "pool", "report"])
    ap.add_argument("--from-file", help="fetch: build the JSON from a saved API response instead of requesting it")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--refresh-pool", action="store_true", help="re-read and re-clean the control texts")
    a = ap.parse_args()
    if a.cmd == "fetch":
        fetch(a.from_file)
    elif a.cmd == "report":
        write_report(json.loads(OUT_JSON.read_text()), json.loads(SRC_JSON.read_text()))
    elif a.cmd == "pool":
        ws = load_pool(refresh=a.refresh_pool)
        for w in ws:
            print(w.author, w.pid, len(w.text.split()), w.source)
    else:
        if a.refresh_pool:
            load_pool(refresh=True)
        res = run(quick=a.quick)
        write_report(res, json.loads(SRC_JSON.read_text()))


if __name__ == "__main__":
    main()
