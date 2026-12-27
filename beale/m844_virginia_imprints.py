"""M8.44 (ledger H262): key scan of the Virginia and Alexandria imprints of 1801-1822 from the
Internet Archive (source S76): 2,404 uncorrected OCR text layers under
data/raw/ia_virginia_1801_1822/<identifier>/<identifier>_djvu.txt (Alexandria newspaper issues of
1801-1810, Virginia books and pamphlets, and imprints of other cities sold in Virginia).

Two pipelines, both pre-registered, as M8.36 and M8.36b ran them on the same kind of OCR:
  exact    the exact-count scan (gutenberg_scan.score_body: quadgram and alphabet walk, a hyphenated
           word counted as one word and as two; letter_scan.score_letters; slip refinement of the top
           raw starts of items of 20,000 words or more)
  matcher  M8.8's OCR-tolerant matcher (beale.newspapers: in every window of 60 starts the best
           exact-count start is refined against word splits, merges, drops and insertions and Beale's
           marker slips; statistic rz, the refined z standardized within its scan unit; threshold a
           generalized Pareto fit above the null's 0.99 quantile, bootstrap upper 95%, family-wise
           alpha = 0.01 over the scan's windows). A newspaper issue is one scan unit; a book is cut
           into units of 24,000 starts.

Order of work (nothing before `scan` scores a real cipher; `scan` refuses to run before the freeze):
  step0      items, groups, words, imprint read from the first page, what is dropped; stream cache
  refs       clean copies the project already holds, cached as text (no download)
  ocr        measured OCR error: newspapers from reprints of the reference texts (the method of
             newspapers_ocr.measure), books against clean copies or a second scan of the same edition
  xnull      exact pipeline: shuffled ciphers through every item and stream
  mnull      matcher: synthetic target-shaped ciphers over a random share of the scan units
  controls   planted keys with Beale-like slips, per group and target, both pipelines
  freeze     thresholds + power + bands -> frozen.json and the report's Pre-registration
  mark       record the freeze commit
  scan       the real pass (xscan: exact pipeline; mscan: matcher)
  a2         held-out halves for any matcher candidate at or above its threshold
  report     results/virginia_imprints.{md,json}

Run as  .venv/bin/python -I beale/m844_virginia_imprints.py <command>  (-I: the inputs are downloads).
Writes only data/derived/virginia_imprints/ and results/virginia_imprints.{md,json}.
"""
import argparse
import csv
import hashlib
import html
import json
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DER = ROOT / "data/derived/virginia_imprints"
RAW = ROOT / "data/raw/ia_virginia_1801_1822"
MANIFEST = ROOT / "data/raw/ia_virginia_1801_1822.planned_manifest.tsv"
FETCHED = ROOT / "data/raw/ia_virginia_1801_1822.fetched.tsv"
RES_MD = ROOT / "results/virginia_imprints.md"
RES_JSON = ROOT / "results/virginia_imprints.json"
FROZEN = DER / "frozen.json"
FREEZE_MARK = DER / "FREEZE_COMMIT"
STOP = DER / "STOP"
LOG = DER / "run.log"
STREAMS = DER / "streams"
REF_DIR = DER / "refs"
ALIGN = DER / "align"

SEED = 844
ALPHA = 0.01
TARGETS = ("B3", "B1_part2", "B1")
TNAME = {"B3": "B3", "B1_part2": "B1 part 2", "B1": "B1 (whole)", "B1_in_key": "B1 numbers <= 1312", "B1_part1": "B1 part 1"}
CONVS = {"B3": ("hs1", "hs2"), "B1_part2": ("hs1",), "B1": ("hs1",)}      # matcher conventions, as M8.36b
MIN_ANY = 975             # gutenberg_scan.min_words(): below this no target can be keyed
MATCH_SLACK = 500         # the matcher scans a text only if it has the cipher's largest number + 500 words (M8.8)
ENG_MIN = 0.10            # share of tokens that are common English function words below which an item is dropped as not English
FUNC_WORDS = frozenset("the of and to in that is was it for with be by as a".split())
NULL_SHARE = 0.10         # share of the matcher's scan units that the null scans
XNULL_ROUNDS = 6
Z_WORD = 7.0
REFINE_MIN_WORDS = 20_000
REFINE_TOP = 3
R_CLOSE = 0.0125
MIN_MEASURED = 1000       # aligned words needed for a measured rate
N_NEWS, N_BOOK = 20, 48   # planted keys per group, target and arm (newspaper title-year; book group)
DROP_POOL = {"pg10", "pg171", "pg21"}   # pool books that the items reprint (King James Bible, Charlotte Temple, Aesop)

NEWS_TITLES = (("AACI", "Alexandria Advertiser and Commercial Intelligencer", re.compile(r"^Alexandria Advertiser and Commercial", re.I)),
               ("ADA", "Alexandria Daily Advertiser", re.compile(r"^Alexandria Daily Advertiser", re.I)),
               ("ADG", "Alexandria Daily Gazette, Commercial & Political", re.compile(r"^Alexandria Daily Gazette", re.I)),
               ("PI", "Petersburg Intelligencer", re.compile(r"^Petersburg Intelligencer", re.I)))
LAW_RE = re.compile(r"acts of the General Assembly|^Acts passed at a General Assembly|^The statutes at large|^Military laws", re.I)
BOOK_GROUPS = ("laws", "books", "unsure")
GNAME = {"laws": "Session laws and statutes", "books": "Other Virginia books and pamphlets (class keep)",
         "unsure": "Class unsure (imprints of other cities sold in Virginia)", "news": "All newspaper issues", "all": "All items"}
VA_TOWNS = ("Richmond", "Alexandria", "Petersburg", "Norfolk", "Winchester", "Fredericksburg", "Lynchburg", "Staunton",
            "Williamsburg", "Lexington", "Harrisonburg", "Abingdon", "Leesburg", "Charlottesville", "Wheeling",
            "Martinsburg", "Shepherdstown", "Fincastle", "Dumfries", "Charlestown", "Morgantown", "Woodstock")
OTHER_TOWNS = ("Philadelphia", "New-York", "New York", "Baltimore", "Boston", "London", "Washington", "Georgetown",
               "Charleston", "Hartford", "Albany", "Edinburgh", "Dublin", "Raleigh", "Trenton", "Wilmington", "Flatbush",
               "Brooklyn", "Bristol", "Newburyport", "Pittsburgh", "Lancaster", "Frederick", "Hagerstown", "Carlisle",
               "Windsor", "Burlington", "Portsmouth", "Salem", "Worcester", "Providence", "New-Haven", "New Haven")


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def log(msg):
    DER.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:
        f.write(f"{now()} {msg}\n")
    print(msg, flush=True)


def jdump(obj, p, **kw):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, default=lambda o: o.item() if hasattr(o, "item") else str(o), **kw))
    tmp.replace(p)


def jload(p):
    return json.loads(Path(p).read_text())


def jl(p):
    p = Path(p)
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


def wilson(k, n, z=1.96):
    if not n:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(float(max(0.0, c - h)), 3), round(float(min(1.0, c + h)), 3)]


def targets():
    from beale.gutenberg_scan import TARGETS as GT
    return {t: np.asarray(GT["quad"][t], np.int64) for t in TARGETS}


# =========================================================================== items and text
def manifest_items():
    """The manifest rows that the fetch log marks verified: id, identifier, title, year, class, path,
    kind (news / book), group."""
    ok = {}
    for r in csv.DictReader(FETCHED.open(encoding="utf-8"), delimiter="\t"):
        if r["note"].strip() == "verified":
            ok[r["id"]] = ROOT / r["local_path"]
    out = []
    for r in csv.DictReader(MANIFEST.open(encoding="utf-8"), delimiter="\t"):
        if r["id"] not in ok:
            continue
        p = ok[r["id"]]
        if not p.exists() or not Path(str(p) + ".ok").exists():
            continue
        m = re.match(r"class=(\w+)", r["notes"])
        it = {"id": r["id"], "ident": r["ia_identifier"], "title": r["title"], "year": r["year"], "author": r["author"],
              "printer": r["place_printer"], "cls": m.group(1) if m else "?", "path": p, "bytes": p.stat().st_size}
        nt = next((a for a, _, rx in NEWS_TITLES if rx.match(r["title"])), None)
        if nt and (re.search(r"\b1[78]\d\d-\d\d-\d\d\b", r["title"]) or r["ia_identifier"].startswith("alexandriadai")):
            it["kind"] = "news"
            it["group"] = "n:PI" if nt == "PI" else f"n:{nt}/{r['year']}"
            it["news_title"] = nt
        else:
            it["kind"] = "book"
            it["group"] = "unsure" if it["cls"] != "keep" else ("laws" if LAW_RE.search(r["title"]) else "books")
        out.append(it)
    return out


def raw_text(it):
    from beale import m836_period_targets as M1
    return M1.clean_raw(it["path"].read_text(encoding="utf-8", errors="replace"))[0]


def item_text(it):
    """The scanned text: Google's preface page and page stamps removed (m836's clean_raw), lines of
    numerals dropped and line-end hyphens joined (period_units.ocr_running_text)."""
    from beale import m836_period_targets as M1
    return M1.running(raw_text(it))


def step0():
    return jload(DER / "step0.json")


def items():
    """The family: step 0's kept items (dicts with n1, n2, nl, group, kind ...)."""
    return [r for r in step0()["items"] if r["keep"]]


_S = {}


def streams(tid):
    """Cached streams of one item: w1 / w2 word initials (hyphenated word = 1 / 2 words), let (letter
    stream), and the token arrays of w1 (tl letters, off offsets) that newspapers.ocr_noise needs."""
    if tid not in _S:
        if len(_S) > 6:
            _S.clear()
        z = np.load(STREAMS / f"{tid}.npz")
        _S[tid] = {k: np.ascontiguousarray(z[k], np.int64) for k in z.files}
    return _S[tid]


def W_of(tid, conv):
    return streams(tid)["w1" if conv == "hs1" else "w2"]


def arrays_of(tid):
    s = streams(tid)
    return s["w1"], s["tl"], s["off"]


def read_imprint(head):
    """First Virginia town and first other town named in the first page of text (case-insensitive,
    OCR spacing collapsed). -> (virginia town or None, its offset, other town or None, its offset)."""
    h = re.sub(r"\s+", " ", head)
    def first(names):
        best = (None, 10 ** 9)
        for n in names:
            m = re.search(re.escape(n).replace(r"\ ", r"\W?").replace(r"\-", r"\W?"), h, re.I)
            if m and m.start() < best[1]:
                best = (n, m.start())
        return best
    va, ot = first(VA_TOWNS), first(OTHER_TOWNS)
    return va[0], (va[1] if va[0] else None), ot[0], (ot[1] if ot[0] else None)


def english_share(raw):
    """Share of the first 50,000 alphabetic tokens that are common English function words (English
    prose, even in poor OCR: 0.2-0.35; French or German: under 0.05)."""
    toks = re.findall(r"[A-Za-z]+", raw[:400_000].lower())[:50_000]
    return round(sum(1 for t in toks if t in FUNC_WORDS) / max(1, len(toks)), 4)


# Title pages read by eye where the pattern match found no Virginia town on the first page (2026-12-06).
IMPRINT_EYE = {
    "V0019": ("virginia", "Winchester, Va., John Heiskell (OCR: 'iDincijegtcr, (c)a. JOHjY I1EISKELL')"),
    "V0026": ("virginia", "Alexandria, S. Snowden, 1812 (OCR: 'ALEX.iNDUIA : PRivtzD Br S. SJiO}VD')"),
    "V0038": ("virginia", "Winchester, 1820 (OCR: 'WIJVCHESTER')"),
    "V0065": ("virginia", "Richmond, Shepherd & Pollard (OCR: 'RICHMOJVD')"),
    "V0068": ("virginia", "Winchester, Va., J. Foster, 1818 (OCR: 'WINCflKSTER, Ya.')"),
    "V0073": ("virginia", "Richmond, Franklin Press, 1819 (OCR: 'ricumond')"),
    "V0083": ("virginia", "Richmond, Samuel Pleasants, 1812 (OCR: 'R IC HMO J^D')"),
    "V0125": ("virginia", "Richmond, 1804 (OCR: 'RICHMO/ID')"),
    "V3315": ("virginia", "Richmond, Franklin Press, 1819 (OCR: 'BIOHMOND')"),
    "V3316": ("virginia", "Richmond, Franklin Press (OCR: 'RiCHMoim')"),
    "V3317": ("virginia", "Richmond, Franklin Press, 1819 (OCR: 'MOAMOND')"),
    "V3309": ("not confirmed", "the first page names the printer (J. Foster) and no place"),
    "V0034": ("not confirmed", "no title page in the first pages of the text layer; the text names railroads, so the volume "
                               "holds reports later than 1822"),
    "V0056": ("not confirmed", "no title page in the text layer"),
    "V0075": ("not confirmed", "title page without an imprint line in the text layer"),
    "V0127": ("not confirmed", "no imprint line in the text layer"),
    "V0135": ("not confirmed", "the text layer opens with press notices; no imprint line found"),
    "V0136": ("not confirmed", "the text layer opens with press notices; no imprint line found"),
    "V3254": ("not confirmed", "title page without an imprint line in the text layer"),
    "V3306": ("not confirmed", "no legible title page in the text layer"),
    "V3293": ("contradicted", "title page: Philadelphia, Thomas DeSilver, 1823 (a later volume of Hening, after 1822)"),
    "V3322": ("contradicted", "the text layer is a French book (Google's French preface; not the novel of the catalog record)"),
    "V3323": ("contradicted", "the text layer is a French book (not the novel of the catalog record)"),
    "V3324": ("contradicted", "the text layer is a French book (not the novel of the catalog record)"),
}


def cmd_step0(args):
    """Inventory and stream cache. No scoring."""
    from beale import m836_period_targets as M1
    from beale import newspapers as NP
    from beale.letter_scan import letter_stream
    from beale.m6_keysearch import word_initials
    T = targets()
    STREAMS.mkdir(parents=True, exist_ok=True)
    prev = {r["id"]: r for r in (jload(DER / "step0.json")["items"] if (DER / "step0.json").exists() else [])}
    rows = []
    t0 = time.time()
    for k, it in enumerate(manifest_items()):
        f = STREAMS / f"{it['id']}.npz"
        if it["id"] in prev and f.exists():
            rows.append(prev[it["id"]])
            continue
        raw = raw_text(it)
        text = M1.running(raw)
        init, tl, off = NP.token_arrays(text)
        w2 = word_initials(text, True)
        let = letter_stream(text)
        np.savez_compressed(f, w1=init.astype(np.int8), w2=np.asarray(w2).astype(np.int8), let=np.asarray(let).astype(np.int8),
                            tl=tl.astype(np.int8), off=off.astype(np.int32))
        r = {k_: it[k_] for k_ in ("id", "ident", "title", "year", "author", "printer", "cls", "kind", "group", "bytes")}
        r.update(news_title=it.get("news_title"), n1=int(len(init)), n2=int(len(w2)), nl=int(len(let)))
        if it["kind"] == "book":
            r["nonlex"] = M1.nonlex_share(text, 60_000)
            head = raw[:6000]
            r["head"] = re.sub(r"\s+", " ", head)[:900]
            va, pva, ot, pot = read_imprint(head)
            r["imprint_va"], r["imprint_va_at"], r["imprint_other"], r["imprint_other_at"] = va, pva, ot, pot
        else:
            r["nonlex"] = None
        rows.append(r)
        if k % 200 == 0:
            log(f"step0 {k} items {time.time() - t0:.0f}s")
    paths = {it["id"]: it["path"] for it in manifest_items()}
    for r in rows:
        if "eng" not in r:
            r["eng"] = english_share(paths[r["id"]].read_text(encoding="utf-8", errors="replace"))
        why = None
        if r["n1"] < MIN_ANY:
            why = f"too short to key any target ({r['n1']} words; fewer than {MIN_ANY})"
        elif r["eng"] < ENG_MIN:
            why = f"not English text, or OCR too poor to read ({100 * r['eng']:.1f}% of tokens are common English function words)"
        if r["kind"] == "book":
            if r.get("imprint_va"):
                r["imprint"] = ("virginia", f"pattern match on the first page: {r['imprint_va']}")
            else:
                r["imprint"] = IMPRINT_EYE.get(r["id"], ("not confirmed", "no Virginia town matched on the first page; not read by eye"))
            if r["id"] in IMPRINT_EYE and IMPRINT_EYE[r["id"]][0] == "contradicted":
                r["imprint"] = IMPRINT_EYE[r["id"]]
        r["keep"], r["dropped_why"] = why is None, why
        r["long"] = {t: bool(r["n1"] >= int(T[t].max())) for t in TARGETS}
        r["matcher"] = {f"{t}|{c}": bool(r["n1" if c == "hs1" else "n2"] >= int(T[t].max()) + MATCH_SLACK)
                        for t in TARGETS for c in CONVS[t]}
    jdump({"t": now(), "items": rows}, DER / "step0.json")
    kept = [r for r in rows if r["keep"]]
    g = Counter(r["group"] for r in kept)
    log(f"step0: {len(rows)} verified items, {len(kept)} kept, {sum(r['n1'] for r in kept):,} words; groups {dict(sorted(g.items()))}; "
        f"dropped {[(r['id'], r['dropped_why']) for r in rows if not r['keep']]}")


def munits(n_words, maxc):
    """Matcher scan units of a text: one unit for a text of up to 32,000 starts (a newspaper issue),
    otherwise units of 24,000 starts with a short last piece joined to the unit before it (M8.36b)."""
    from beale import m836b_ocr_tolerant as M2
    if n_words < maxc + MATCH_SLACK:
        return []
    return M2.units(n_words, maxc)


# =========================================================================== clean copies (no download)
NEWS_REF_NP = ("madison_annual", "richardson_madison", "inaugurals", "constitution", "declaration", "kjv")
NEWS_REF_PG = {10893: "richardson_jefferson", 10894: "richardson_adams", 11314: "richardson_washington"}
BOOK_REF_PG = (58859, 58860, 58861, 58862, 171, 55199)
BOOK_REFS = ((re.compile(r"^Medical inquiries and observations", re.I), [f"pg_{i}" for i in (58859, 58860, 58861, 58862)]),
             (re.compile(r"^Charlotte Temple", re.I), ["pg_171"]),
             (re.compile(r"^The tr[uv]e travels", re.I), ["pg_55199"]),
             (re.compile(r"^The statutes at large", re.I), [f"hening_v{i}" for i in (1, 2, 3, 4)]))


def _html_text(raw):
    """Plain text of one hand-keyed HTML page (standard library only): scripts, styles and tags
    removed, entities decoded."""
    raw = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", raw)
    raw = re.sub(r"(?s)<!--.*?-->", " ", raw)
    raw = re.sub(r"(?i)<(br|p|tr|/td|/th|/h\d|/div|/li|/center)\b[^>]*>", "\n", raw)
    return html.unescape(re.sub(r"<[^>]+>", " ", raw))


def cmd_refs(args):
    """Cache the clean copies as plain text: the reprint references built for M8.8, three more volumes
    of Richardson's Messages and Papers (Washington, Adams, Jefferson) and four Gutenberg books from
    the local copies, and volumes 1-4 of Hening as hand-keyed for the web (source of M8.37, row W023)."""
    from beale import edition_drift as ED
    REF_DIR.mkdir(parents=True, exist_ok=True)
    for n in NEWS_REF_NP:
        f = REF_DIR / f"{n}.txt"
        if not f.exists():
            f.write_text((ROOT / f"data/derived/newspapers/refs/{n}.txt").read_text(errors="ignore"), encoding="utf-8")
    G = {g["id"]: g for g in ED.gut_catalog()}
    need = {i: (NEWS_REF_PG.get(i) or f"pg_{i}") for i in list(NEWS_REF_PG) + list(BOOK_REF_PG)}
    todo = [i for i, n in need.items() if not (REF_DIR / f"{n}.txt").exists() and i in G]
    if todo:
        for i, body in ED.load_gut([G[i] for i in todo]).items():
            (REF_DIR / f"{need[i]}.txt").write_text(body, encoding="utf-8")
    hd = ROOT / "data/raw/period_web/W023"
    for v in (1, 2, 3, 4):
        f = REF_DIR / f"hening_v{v}.txt"
        if f.exists():
            continue
        pages = sorted(p for p in hd.glob(f"vol{v:02d}-*.htm") if Path(str(p) + ".ok").exists())
        if pages:
            f.write_text("\n".join(_html_text(p.read_text(encoding="latin-1", errors="replace")) for p in pages), encoding="utf-8")
    have = sorted(f.stem for f in REF_DIR.glob("*.txt"))
    jdump({"t": now(), "cached": have, "pg_not_in_catalog": [i for i in need if i not in G]}, DER / "refs.json", indent=1)
    log(f"refs: {have}")


def news_refs():
    return list(NEWS_REF_NP) + list(NEWS_REF_PG.values())


# =========================================================================== OCR error
def _fold(toks):
    """Long s: these papers print it until about 1803 and the OCR reads it as f ('thofe', 'faid'). To
    find a reprint, f and s are treated as one letter; the alignment and every count use the tokens
    as they are, so a misread long s is counted as the error it is."""
    return [t.replace("f", "s") for t in toks]


def _news_index():
    """newspapers_ocr.build_index on this workstream's references, tokens counted with a hyphenated
    word as one word (the convention of the controls), n-grams compared with f = s (_fold).
    -> (reference tokens as they are, index of folded n-grams)."""
    from beale import newspapers_ocr as NO
    rt = {n: NO.norm_tokens((REF_DIR / f"{n}.txt").read_text(errors="ignore"), False) for n in news_refs()
          if (REF_DIR / f"{n}.txt").exists()}
    frt = {n: _fold(t) for n, t in rt.items()}
    cnt = defaultdict(int)
    for toks in frt.values():
        for j in range(len(toks) - NO.NG + 1):
            cnt[" ".join(toks[j:j + NO.NG])] += 1
    index = defaultdict(list)
    for name, toks in frt.items():
        for j in range(len(toks) - NO.NG + 1):
            k = " ".join(toks[j:j + NO.NG])
            if cnt[k] <= 2 and len(set(toks[j:j + NO.NG])) >= 3:
                index[k].append((name, j))
    return rt, index


HIT_MIN = 12          # unique shared 5-grams of one reference inside HIT_SPAN reference words: a reprint occurrence
HIT_SPAN = 1200


def _news_hits(fot, index):
    """Loose reprint detection, with no demand that the OCR keeps the printed order: per reference,
    every (OCR position, reference position) of a shared rare 5-gram, kept when some window of
    HIT_SPAN reference words holds at least HIT_MIN of them. -> {reference: [[i, j], ...]}."""
    from beale import newspapers_ocr as NO
    hits = defaultdict(list)
    for i in range(len(fot) - NO.NG + 1):
        for ref, j in index.get(" ".join(fot[i:i + NO.NG]), ()):
            hits[ref].append((i, j))
    out = {}
    for ref, hs in hits.items():
        if ref == "kjv" or len(hs) < HIT_MIN:
            continue
        js = np.sort(np.array([j for _, j in hs]))
        dense = (np.searchsorted(js, js + HIT_SPAN, "left") - np.arange(len(js))).max()
        if dense >= HIT_MIN:
            out[ref] = [[int(i), int(j)] for i, j in hs]
    return out


def _news_windows(it, otoks, fot, rt, index, lev, align, min_ref_words=150):
    """The body of newspapers_ocr.measure for one issue: every reprint aligned, counts per window of
    50 reference words (splits, merges, single drops / inserts, words in runs of 3 or more, 1:1 pairs,
    near matches, first letter right / wrong)."""
    from beale import newspapers_ocr as NO
    rows, segs = [], []
    for ref, cl in NO.find_reprints(fot, index):
        i0, j0 = cl[0]
        i1, j1 = cl[-1][0] + NO.NG, cl[-1][1] + NO.NG
        if j1 - j0 >= min_ref_words:
            segs.append((len(cl), ref, i0, i1, j0, j1))
    segs.sort(reverse=True)
    taken = []
    for hits, ref, i0, i1, j0, j1 in segs:
        if any(not (i1 <= a0 or i0 >= a1) for a0, a1 in taken):
            continue
        taken.append((i0, i1))
        R, lR = NO._codes(rt[ref][j0:j1])
        O, lO = NO._codes(otoks[i0:i1])
        ops, ri, oi = align(R, lR, O, lO)
        wins = defaultdict(lambda: defaultdict(int))
        st = {"op": -1, "len": 0, "w": 0}

        def flush():
            if st["op"] in (1, 2) and st["len"]:
                wins[st["w"]][("drop" if st["op"] == 1 else "insert") + ("_run" if st["len"] >= 3 else "")] += st["len"]
        for op, a_, b_ in zip(ops, ri, oi):
            w = int(max(a_, 0)) // NO.WIN
            if op in (1, 2):
                if op == st["op"]:
                    st["len"] += 1
                else:
                    flush()
                    st.update(op=op, len=1, w=w)
                continue
            flush()
            st.update(op=-1, len=0)
            W_ = wins[w]
            if op == 0:
                rw, ow = rt[ref][j0 + a_], otoks[i0 + b_]
                W_["pair"] += 1
                d = lev(R[a_], lR[a_], O[b_], lO[b_], O[b_], 0) / max(lR[a_], lO[b_], 1)
                if d <= NO.NEAR:
                    W_["near"] += 1
                W_["init_ok" if rw[:1] == ow[:1] else "init_bad"] += 1
                W_["exact"] += int(rw == ow)
            elif op == 3:
                L = lO[b_ - 1] + lO[b_]
                d = lev(R[a_], lR[a_], O[b_ - 1], lO[b_ - 1], O[b_], lO[b_]) / max(lR[a_], L, 1)
                W_["split" if d <= NO.SPLIT_NEAR else "split_bad"] += 1
            else:
                L = lR[a_ - 1] + lR[a_]
                d = lev(O[b_], lO[b_], R[a_ - 1], lR[a_ - 1], R[a_], lR[a_]) / max(lO[b_], L, 1)
                W_["merge" if d <= NO.SPLIT_NEAR else "merge_bad"] += 1
        flush()
        n_true = j1 - j0
        for w, c in sorted(wins.items()):
            nt = min(NO.WIN, n_true - w * NO.WIN)
            if nt > 0:
                rows.append({"id": it["id"], "group": it["group"], "ref": ref, "ref_start": int(j0), "ocr_start": int(i0),
                             "win": int(w), "n_true": int(nt), **{q: int(v) for q, v in c.items()}})
    return rows


def _title_key(t):
    return re.sub(r"[^a-z]", "", t.lower().replace("v", "u"))[:22]


def book_ref_names(it, its):
    names = []
    for rx, ns in BOOK_REFS:
        if rx.match(it["title"]):
            names += [n for n in ns if (REF_DIR / f"{n}.txt").exists()]
    k = _title_key(it["title"])
    names += [f"item:{o['id']}" for o in its if o["kind"] == "book" and o["id"] != it["id"] and _title_key(o["title"]) == k]
    return names


def ref_text(name, by_id):
    if name.startswith("item:"):
        return text_of(by_id[name.split(":")[1]])
    return (REF_DIR / f"{name}.txt").read_text(encoding="utf-8")


_PATHS = {}


def path_of(tid):
    if not _PATHS:
        _PATHS.update({it["id"]: it["path"] for it in manifest_items()})
    return _PATHS[tid]


def _fname(r):
    return path_of(r["id"]).name


def text_of(r):
    return item_text({"path": path_of(r["id"])})


def cmd_ocr(args):
    """Measured OCR error. Newspapers: reprints of the reference texts, aligned word by word
    (ocr_windows.jsonl). Books: each item against its clean copies and against other scans of the same
    title (m836's segment aligner; ocr_books.jsonl and the alignment maps for the natural controls)."""
    from beale import edition_drift as ED
    from beale import m836_period_targets as M1
    from beale import newspapers_ocr as NO
    from beale.m6_keysearch import tokenize, word_initials
    its = items()
    by_id = {r["id"]: r for r in its}
    # ---- newspapers
    donef = DER / "ocr_news_done.txt"
    done = set(donef.read_text().split()) if donef.exists() else set()
    news = [r for r in its if r["kind"] == "news" and r["id"] not in done]
    if news:
        rt, index = _news_index()
        lev, align = NO._align_kernels()
        t0 = time.time()
        with (DER / "ocr_windows.jsonl").open("a") as fo, donef.open("a") as fd, (DER / "news_hits.jsonl").open("a") as fh:
            for k, r in enumerate(news):
                otoks = NO.norm_tokens(text_of(r), False)
                fot = _fold(otoks)
                for row in _news_windows(r, otoks, fot, rt, index, lev, align):
                    fo.write(json.dumps(row) + "\n")
                for ref, hs in _news_hits(fot, index).items():
                    fh.write(json.dumps({"id": r["id"], "group": r["group"], "ref": ref, "n_tokens": len(otoks), "hits": hs}) + "\n")
                fd.write(r["id"] + "\n")
                if k % 200 == 0:
                    fo.flush()
                    fd.flush()
                    log(f"ocr news {k}/{len(news)} {time.time() - t0:.0f}s")
        log("ocr news done")
    # ---- books
    ALIGN.mkdir(parents=True, exist_ok=True)
    doneb = {r["id"] for r in jl(DER / "ocr_books.jsonl")}
    cache = {}

    def ref_arrays(name):
        if name not in cache:
            if len(cache) > 10:
                cache.clear()
            t = text_of(by_id[name.split(":")[1]]) if name.startswith("item:") else ref_text(name, by_id)
            cache[name] = (ED.match_keys(tokenize(t)), word_initials(t))
        return cache[name]
    with (DER / "ocr_books.jsonl").open("a") as fo:
        for r in its:
            if r["kind"] != "book" or r["id"] in doneb:
                continue
            t0 = time.time()
            names = book_ref_names(r, its)
            rec = {"id": r["id"], "group": r["group"], "refs": {}, "n_words": r["n1"]}
            if names:
                text = text_of(r)
                ka, Wa = ED.match_keys(tokenize(text)), word_initials(text)
                segs = []
                for name in names:
                    ra = ref_arrays(name)
                    ss = M1.measure_seq(ka, Wa, ra[0], ra[1])
                    for s in ss:
                        s["ref"] = name
                    rec["refs"][name] = M1._rate(ss) or {"status": "no aligned segment"}
                    segs += ss
                clean = M1._dedupe([s for s in segs if not s["ref"].startswith("item:")])
                pair = M1._dedupe([s for s in segs if s["ref"].startswith("item:")])
                rec["clean"], rec["pair"] = M1._rate(clean), M1._rate(pair)
                use = clean if (rec["clean"] and rec["clean"]["words"] >= MIN_MEASURED) else pair
                refn = sorted({s["ref"] for s in use})
                np.savez_compressed(ALIGN / f"{r['id']}.npz",
                                    seg=np.array([[s["i0"], s["i1"], s["j0"], s["j1"], refn.index(s["ref"]), s["words"],
                                                   s["events"]] for s in use], np.int64).reshape(-1, 7),
                                    ma=np.concatenate([s["ma"] for s in use]) if use else np.zeros(0, np.int64),
                                    refs=np.array(refn))
            rec["secs"] = round(time.time() - t0, 1)
            fo.write(json.dumps(rec) + "\n")
            fo.flush()
            if names:
                log(f"ocr book {r['id']} clean={rec.get('clean')} pair={rec.get('pair')} {rec['secs']}s")
    log("ocr books done")


def _good(r):
    units = r.get("pair", 0) + r.get("split", 0) + r.get("merge", 0) + r.get("split_bad", 0) + r.get("merge_bad", 0)
    return units >= 10 and (r.get("near", 0) + r.get("split", 0) + r.get("merge", 0)) / units >= 0.6


_RATES = {}


def rates():
    """-> {"groups": {group: rate dict}, "items": {book id: rate dict}, "news_pooled": ..., "book_pooled": ...}.
    Newspaper groups (title-year): newspapers_ocr.rates on the good windows; a title-year with fewer
    than 1,000 aligned words takes its title's pooled rate, then the pooled rate of all issues.
    Book items: the clean copy where at least 1,000 words align; else half the two-scan rate; else
    the pooled rate of the group's measured items (unmeasured). A book group's rate is the
    word-weighted rate of its measured items."""
    if _RATES:
        return _RATES
    its = items()
    F = ("split", "merge", "drop", "insert", "drop_run", "insert_run", "init_ok", "init_bad", "exact", "pair")
    agg = defaultdict(lambda: defaultdict(float))
    for r in jl(DER / "ocr_windows.jsonl"):
        for key in (r["group"], "t:" + r["group"][2:].split("/")[0], "news"):
            A = agg[key]
            A["n_all"] += r["n_true"]
            if _good(r):
                A["n"] += r["n_true"]
                for f in F:
                    A[f] += r.get(f, 0)

    def nrate(A):
        n = A["n"]
        runs = A["drop_run"] + A["insert_run"]
        single = A["split"] + A["merge"] + A["drop"] + A["insert"]
        return {"words": int(n), "split": A["split"] / n, "merge": A["merge"] / n, "drop": A["drop"] / n,
                "insert": A["insert"] / n, "run_words": runs / n, "r": round((single + runs) / n, 5),
                "g": round(A["init_bad"] / max(1.0, A["init_ok"] + A["init_bad"]), 5),
                "word_acc": round(A["exact"] / max(1.0, n), 4)}
    out = {"groups": {}, "items": {}}
    for g in sorted({r["group"] for r in its if r["kind"] == "news"}):
        tk = "t:" + g[2:].split("/")[0]
        if agg[g]["n"] >= MIN_MEASURED:
            out["groups"][g] = dict(nrate(agg[g]), measured=True, basis="title-year")
        elif agg[tk]["n"] >= MIN_MEASURED:
            out["groups"][g] = dict(nrate(agg[tk]), measured=True, basis="title pooled", own_words=int(agg[g]["n"]))
        elif agg["news"]["n"] >= MIN_MEASURED:
            out["groups"][g] = dict(nrate(agg["news"]), measured=False, own_words=int(agg[g]["n"]),
                                    basis="pooled rate of all newspaper issues (unmeasured)")
    if agg["news"]["n"] >= MIN_MEASURED:
        out["news_pooled"] = nrate(agg["news"])
        for tk in sorted(k for k in agg if k.startswith("t:")):
            if agg[tk]["n"] >= MIN_MEASURED:
                out.setdefault("title_pooled", {})[tk[2:]] = nrate(agg[tk])
    pool = defaultdict(lambda: [0, 0.0, 0.0])
    oc = {r["id"]: r for r in jl(DER / "ocr_books.jsonl")}
    grp = {r["id"]: r["group"] for r in its}
    for tid, r in oc.items():
        if tid not in grp:
            continue
        c, p = r.get("clean"), r.get("pair")
        if c and c["words"] >= MIN_MEASURED:
            out["items"][tid] = {"r": c["r"], "g": c["g"], "words": c["words"], "basis": "clean copy", "measured": True}
        elif p and p["words"] >= MIN_MEASURED:
            out["items"][tid] = {"r": round(p["r"] / 2, 5), "g": round(p["g"] / 2, 5), "words": p["words"],
                                 "basis": "two scans of one edition, halved", "measured": True}
        if tid in out["items"]:
            for key in (grp[tid], "book"):
                a = pool[key]
                a[0] += out["items"][tid]["words"]
                a[1] += out["items"][tid]["r"] * out["items"][tid]["words"]
                a[2] += out["items"][tid]["g"] * out["items"][tid]["words"]
    pooled = {k: {"r": round(a[1] / a[0], 5), "g": round(a[2] / a[0], 5), "words": int(a[0])} for k, a in pool.items() if a[0]}
    out["book_pooled"] = pooled.get("book")
    for g in BOOK_GROUPS:
        ids = [r for r in its if r["group"] == g]
        meas = [r for r in ids if r["id"] in out["items"]]
        src = g if g in pooled else "book"
        out["groups"][g] = dict(pooled[src], measured=g in pooled, items=len(ids), items_measured=len(meas),
                                words_of_measured_items=int(sum(r["n1"] for r in meas)),
                                share_of_words_in_measured_items=round(sum(r["n1"] for r in meas) / max(1, sum(r["n1"] for r in ids)), 3),
                                basis="word-weighted rate of the group's measured items" if g in pooled
                                else "pooled rate of all measured books (unmeasured)")
        for r in ids:
            if r["id"] not in out["items"]:
                out["items"][r["id"]] = {"r": pooled[src]["r"], "g": pooled[src]["g"], "words": 0, "measured": False,
                                         "basis": f"pooled rate of {'its group' if src == g else 'all measured books'} (unmeasured)"}
    _RATES.update(out)
    return out


def item_rate(r):
    """(event rate, wrong-initial rate, event mix) the synthetic controls apply to one item."""
    from beale import newspapers as NP
    R = rates()
    if r["kind"] == "news":
        m = R["groups"][r["group"]]
        tot = m["split"] + m["merge"] + m["drop"] + m["insert"] + m["run_words"]
        mix = {"split": m["split"] / tot, "merge": m["merge"] / tot, "drop": (m["drop"] + m["run_words"] / 2) / tot,
               "insert": (m["insert"] + m["run_words"] / 2) / tot} if tot > 0 else NP.EVENT_MIX
        return m["r"], m["g"], mix
    x = R["items"][r["id"]]
    return x["r"], x["g"], NP.EVENT_MIX


# =========================================================================== exact pipeline: null
STREAM_TARGETS = {"w1": ("B3", "B1", "B1_in_key", "B1_part2"), "w2": ("B3", "B1_part2"), "let": ("B3", "B1_part2")}


def cmd_xnull(args):
    """Word and letter family of the exact pipeline: XNULL_ROUNDS rounds of shuffled B3, B1,
    B1 <= 1312 and B1 part 2 through every item and stream that the real pass scores with the
    quadgram statistic; the family maximum per round and the pooled per-start z histogram, whose tail
    fit gives the z expected 0.01 times in a family of this size (m836's method). Resumable."""
    from beale import period_corpora as PC
    from beale.gutenberg_scan import TARGETS as GT
    from beale.letter_scan import ZBINS
    from beale.m6_keysearch import P4, slide_scores
    q = GT["quad"]
    rng = np.random.default_rng([SEED, 1])
    R = XNULL_ROUNDS
    perm = [{t: rng.permutation(q[t]) for t in q} for _ in range(R)]
    its = items()
    stf = DER / "xnull_state.npz"
    names = list(q)
    if stf.exists():
        z = np.load(stf)
        k0, fam_max, hist, n_starts = int(z["k"]), z["fam_max"], z["hist"], z["n_starts"]
    else:
        k0, fam_max = 0, np.full((2, R), -np.inf)
        hist, n_starts = np.zeros((len(names), len(ZBINS) - 1), np.int64), np.zeros(len(names), np.int64)
    t0 = time.time()
    for k in range(k0, len(its)):
        it = its[k]
        S = streams(it["id"])
        kind = 0 if it["kind"] == "news" else 1
        for sname, tg in STREAM_TARGETS.items():
            W = S[sname]
            for t in tg:
                ti = names.index(t)
                if len(W) < int(q[t].max()) + 10:
                    continue
                for r in range(R):
                    sc = slide_scores(W, perm[r][t], P4)
                    zz = (sc - sc.mean()) / (sc.std() + 1e-12)
                    fam_max[kind, r] = max(fam_max[kind, r], float(zz.max()))
                    hist[ti] += np.histogram(np.clip(zz, ZBINS[0], ZBINS[-1] - 1e-6), ZBINS)[0]
                    if r == 0:
                        n_starts[ti] += len(zz)
        if (k + 1) % 100 == 0 or k + 1 == len(its):
            np.savez(stf, k=k + 1, fam_max=fam_max, hist=hist, n_starts=n_starts)
            log(f"xnull {k + 1}/{len(its)} {time.time() - t0:.0f}s family max per round {np.round(fam_max.max(0), 2).tolist()}")
            if STOP.exists():
                log("xnull: STOP")
                return
    n_family = int(n_starts.sum())
    fit = {t: PC._thr_from({t: hist[i]}, n_family) for i, t in enumerate(names) if hist[i].sum() > 0}
    out = {"t": now(), "rounds": R, "family_starts_per_round": n_family,
           "starts_by_target": {t: int(n_starts[i]) for i, t in enumerate(names)},
           "family_max_per_round": np.round(fam_max.max(0), 3).tolist(),
           "max_per_round_newspapers": np.round(fam_max[0], 3).tolist(), "max_per_round_books": np.round(fam_max[1], 3).tolist(),
           "max": round(float(fam_max.max()), 3), "z_at_0.01_expected_exceedances_by_target": fit,
           "fitted_family_threshold": round(max(fit.values()), 3),
           "streams": {k: list(v) for k, v in STREAM_TARGETS.items()},
           "note": "quadgram statistic only; the alphabet-walk statistic keeps z >= 7 as in M8.7, M8.36 and the Gutenberg scan"}
    jdump(out, DER / "xnull.json", indent=1)
    log(f"xnull done: family {n_family:,} starts per round, max {out['max']}, fitted {out['fitted_family_threshold']}")


def word_threshold():
    return max(Z_WORD, float(jload(DER / "xnull.json")["fitted_family_threshold"]))


def refine_K():
    n = sum(1 for r in items() if r["n1"] >= REFINE_MIN_WORDS)
    return {t: n * REFINE_TOP * 2 for t in ("B3", "B1_part2")}


def gain_threshold():
    from beale import m836_period_targets as M1
    return M1.gain_threshold(refine_K())


# =========================================================================== matcher: inventory and null
def triples(t):
    """Every (item index, convention, unit) the matcher scans for target t, with K (windows of 60)."""
    T = targets()
    maxc = int(T[t].max())
    its = items()
    out, K = [], 0
    for i, r in enumerate(its):
        for conv in CONVS[t]:
            us = munits(r["n1" if conv == "hs1" else "n2"], maxc)
            out += [(i, conv, k) for k in range(len(us))]
            K += sum(-(-n // 60) for _, n in us)
    return out, K


def pool(shard):
    from beale import newspapers as NP
    p = NP.Pool(n_hf=40, hf_shard=shard)
    p.items = [x for x in p.items if x[0] not in DROP_POOL]
    return p


def cmd_mnull(args):
    """Per target: newspapers_scan.synth_cipher (the target's length and number distribution, English
    plaintext, Beale-style slips, keyed on a pool book that is not among the items) scanned over a
    random 10% of the (item, convention, unit) triples. rz of every deduplicated candidate."""
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    from beale import newspapers_scan as NS
    T = targets()
    its = items()
    P = pool(-5)
    for t in args.targets.split(","):
        outp = DER / f"mnull_{t}.json"
        if outp.exists():
            continue
        ti = TARGETS.index(t)
        rng = np.random.default_rng([SEED, 3, ti])
        maxc = int(T[t].max())
        tr, K = triples(t)
        pick = sorted(tr[j] for j in rng.choice(len(tr), int(round(NULL_SHARE * len(tr))), replace=False))
        rz_all, zr_all, per = [], [], []
        t0 = time.time()
        for c, (i, conv, k) in enumerate(pick):
            W = W_of(its[i]["id"], conv)
            a, n = munits(len(W), maxc)[k]
            cs = NS.synth_cipher(T[t], P, rng)
            cp = NP.OCRCipher(cs)
            r = NP.issue_scan(M2.unit_slice(W, a, n, cp.maxc), cp)
            kk = NP._dedupe(r)
            rz_all.append(r["rz"][kk])
            zr_all.append(r["z_ref"][kk])
            per.append({"id": its[i]["id"], "kind": its[i]["kind"], "conv": conv, "unit": k, "n": int(len(kk)),
                        "rz_max": float(r["rz"][kk].max())})
            if c % 50 == 0:
                log(f"mnull {t} {c}/{len(pick)} units, {sum(len(x) for x in rz_all)} candidates, {time.time() - t0:.0f} s")
        rz, zr = np.concatenate(rz_all), np.concatenate(zr_all)
        np.savez_compressed(DER / f"mnull_{t}.npz", rz=rz, z_ref=zr)
        res = {"target": t, "share": NULL_SHARE, "n_units_all": len(tr), "n_units": len(per), "n_candidates": int(len(rz)),
               "n_units_news": sum(1 for x in per if x["kind"] == "news"), "K": K, "secs": round(time.time() - t0),
               "rz": NS.gpd_threshold(rz, K), "z_ref": NS.gpd_threshold(zr, K),
               "rz_quantiles": {str(q_): float(np.quantile(rz, q_)) for q_ in (0.5, 0.9, 0.99, 0.999)},
               "rz_max_news": max((x["rz_max"] for x in per if x["kind"] == "news"), default=None),
               "rz_max_books": max((x["rz_max"] for x in per if x["kind"] == "book"), default=None),
               "pool": [nm for nm, _ in P.items], "per_unit": per}
        jdump(res, outp, indent=1)
        log(f"mnull {t} done: {len(rz)} candidates in {len(per)} units, K {K}, T_up95 {res['rz']['T_up95']:.3f} "
            f"(point {res['rz']['T_point']:.3f}, max {res['rz']['max']:.3f})")


def mthreshold(t):
    return float(jload(DER / f"mnull_{t}.json")["rz"]["T_up95"])


# =========================================================================== controls
def control_groups():
    return sorted({r["group"] for r in items() if r["kind"] == "news"}) + list(BOOK_GROUPS)


def _pick_item(cands, weights, rng):
    w = np.asarray(weights, float)
    return cands[int(rng.choice(len(cands), p=w / w.sum()))]


def cmd_controls(args):
    """Planted keys per group and target (resumable per cell; --part i/n splits the cells). Every key
    has Beale-style slips (drift_refine.DOI_SLIP_RATE, 5 in 81 ten-word intervals), homophones weighted
    like the target's numbers and an English plaintext; a hyphenated word counts as one word.
      m_syn   matcher, synthetic: a clean pool-book slice is numbered, re-noised at the item's measured
              rates and event mix and spliced into one scan unit of an item of the group (M8.8, M8.36b)
      x_syn   exact pipeline, synthetic: the key is numbered on the item's own stream, which is then
              re-noised at the item's rates (M8.36)
      x_exact the same with no slips and no noise (the pipeline must find these)
      nat     natural, both pipelines on one cipher: the key is numbered on the clean text and searched
              in the OCR text. Book: a clean copy or a second scan, from a word aligned by the OCR
              measurement. Newspaper issue: a reference text the issue reprints, from a shared 5-gram
              of a reprint occurrence (_news_hits) that also has shared 5-grams in each third of the
              key span, so that the issue is known to print the whole span; the OCR's order of the
              printed columns is whatever the text layer gives
    Every trial stores the key candidate's rz (matcher) and the z and refinement gain (exact
    pipeline); found / not found is computed from them once the thresholds exist."""
    from beale import drift_refine as D
    from beale import m836_period_targets as M1
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    from beale import newspapers_ocr as NO
    from beale.m6_keysearch import word_initials
    T = targets()
    its = items()
    by_id = {r["id"]: r for r in its}
    Tg = gain_threshold()
    part, nparts = (int(x) for x in args.part.split("/"))
    groups = control_groups()
    cells = [(g, t) for g in groups for t in args.targets.split(",")]
    P = pool(-6)
    PL = M1.plain_pool()
    outp = DER / f"controls.part{part}.jsonl"
    rt, refW = {}, {}

    def ref_tokens(name):
        if name not in rt:
            rt[name] = NO.norm_tokens((REF_DIR / f"{name}.txt").read_text(errors="ignore"), False)
        return rt[name]
    t0 = time.time()
    with outp.open("a") as fo:
        for ci, (g, t) in enumerate(cells):
            if ci % nparts != part:
                continue
            done = {(r["group"], r["target"], r["arm"]) for f in sorted(DER.glob("controls.part*.jsonl")) for r in jl(f)}
            if STOP.exists():
                log("controls: STOP")
                return
            c = T[t]
            n, nmax = len(c), int(c.max())
            wts = D.number_weights(c, nmax)
            gi = groups.index(g)
            rng = np.random.default_rng([SEED, 2, gi, TARGETS.index(t)])
            members = [r for r in its if r["group"] == g]
            N = N_BOOK if g in BOOK_GROUPS else N_NEWS

            def emit(arm, rows, **kw):
                fo.write(json.dumps({"group": g, "target": t, "arm": arm, "n": len(rows), "trials": rows, **kw}) + "\n")
                fo.flush()
            # ---- matcher, synthetic
            if (g, t, "m_syn") not in done:
                el = [r for r in members if r["n1"] >= nmax + MATCH_SLACK + 1700]
                rows, tries = [], 0
                while el and len(rows) < N and tries < 6 * N:
                    tries += 1
                    r = _pick_item(el, [x["n1"] - nmax for x in el], rng)
                    W0 = W_of(r["id"], "hs1")
                    us = munits(len(W0), nmax)
                    while True:
                        ih = int(rng.integers(len(P)))
                        A = P.arrays(ih)
                        if len(A[0]) > nmax + 3000:
                            break
                    a0 = int(rng.integers(0, len(A[0]) - nmax - 500))
                    key = NP.sub(A, a0, a0 + nmax + 400)
                    pl = M1.draw_plain(PL, n, rng)
                    nums, words, _ = D.slipped_numbering(nmax, D.DOI_SLIP_RATE, rng)
                    if words.max() >= len(key[0]):
                        continue
                    cs = D.encode(pl, key[0], nums, words, wts, rng)
                    rr, gg, mix = item_rate(r)
                    Wk, _ = NP.ocr_noise(key, rr, garble=gg, seed=int(rng.integers(2 ** 31)), mix=mix)
                    a, nn = us[M2.unit_of(us, int(rng.integers(0, len(W0) - nmax + 1)))]
                    U = M2.unit_slice(W0, a, nn, nmax).copy()
                    if len(U) < len(Wk) + 1200:
                        continue
                    at = int(rng.integers(500, len(U) - len(Wk) - 500))
                    U = np.concatenate([U[:at], Wk, U[at + len(Wk):]])
                    rows.append(dict(M2._key_stats(np.ascontiguousarray(U, np.int64), NP.OCRCipher(cs), pl), id=r["id"],
                                     r=rr, g=gg))
                emit("m_syn", rows, eligible_items=len(el))
            # ---- exact pipeline, synthetic and exact
            for arm, nn_ in (("x_syn", N), ("x_exact", max(4, N // 4))):
                if (g, t, arm) in done:
                    continue
                el = [r for r in members if r["n1"] >= nmax + 600]
                rows = []
                for _ in range(nn_ if el else 0):
                    r = _pick_item(el, [x["n1"] - nmax for x in el], rng)
                    A = arrays_of(r["id"])
                    W0 = A[0]
                    nums, words, _ = D.slipped_numbering(nmax, D.DOI_SLIP_RATE if arm == "x_syn" else 0.0, rng)
                    p0 = int(rng.integers(0, len(W0) - int(words.max()) - 5))
                    cs = D.encode(M1.draw_plain(PL, n, rng), W0[p0:], nums, words, wts, rng)
                    if arm == "x_syn":
                        rr, gg, mix = item_rate(r)
                        W, pos = NP.ocr_noise(A, rr, garble=gg, seed=int(rng.integers(2 ** 31)), mix=mix)
                        W, s_true = np.ascontiguousarray(W, np.int64), int(pos[p0])
                    else:
                        W, s_true = W0, p0
                    rows.append(dict(M1.detect(W, cs, s_true, t, Tg, Z_WORD), id=r["id"], n_words=r["n1"]))
                emit(arm, rows, eligible_items=len(el))
            # ---- natural, both pipelines
            if (g, t, "nat") not in done:
                rows = []
                if g in BOOK_GROUPS:
                    cand = []
                    for r in members:
                        ap = ALIGN / f"{r['id']}.npz"
                        if not ap.exists() or r["n1"] < nmax + MATCH_SLACK:
                            continue
                        al = np.load(ap, allow_pickle=False)
                        seg, ma_all = al["seg"], al["ma"]
                        if not len(seg):
                            continue
                        refn = [str(x) for x in al["refs"]]
                        offs = np.concatenate([[0], np.cumsum(seg[:, 1] - seg[:, 0])])
                        for si, (i0, i1, j0, j1, ri, _, _) in enumerate(seg):
                            ma = ma_all[offs[si]:offs[si + 1]]
                            ok = np.nonzero(ma >= 0)[0]
                            js = ma[ok] + j0
                            keep = js + nmax + 120 < j1
                            cand += [(r["id"], refn[int(ri)], int(i0 + a_), int(j)) for a_, j in zip(ok[keep][::29], js[keep][::29])]
                    for _ in range(N if cand else 0):
                        tid, name, i_true, j_s = cand[int(rng.integers(len(cand)))]
                        if name not in refW:
                            if len(refW) > 8:
                                refW.clear()
                            refW[name] = np.ascontiguousarray(word_initials(ref_text(name, by_id)), np.int64)
                        Wb = refW[name]
                        nums, words, _ = D.slipped_numbering(nmax, D.DOI_SLIP_RATE, rng)
                        W0 = W_of(tid, "hs1")
                        us = munits(len(W0), nmax)
                        k = M2.unit_of(us, i_true)
                        if j_s + int(words.max()) + 1 >= len(Wb) or k is None:
                            continue
                        pl = M1.draw_plain(PL, n, rng)
                        cs = D.encode(pl, Wb[j_s:], nums, words, wts, rng)
                        a, nn = us[k]
                        m = M2._key_stats(M2.unit_slice(W0, a, nn, nmax), NP.OCRCipher(cs), pl)
                        x = M1.detect(W0, cs, i_true, t, Tg, Z_WORD)
                        rows.append({"id": tid, "ref": name, "m": m, "x": x})
                else:
                    best = {}
                    for h in jl(DER / "news_hits.jsonl"):
                        if h["group"] == g and by_id.get(h["id"], {}).get("n1", 0) >= nmax + MATCH_SLACK \
                                and (h["id"] not in best or len(h["hits"]) > len(best[h["id"]]["hits"])):
                            best[h["id"]] = h
                    occ = []
                    for h in sorted(best.values(), key=lambda h: h["id"]):
                        H = np.array(h["hits"], np.int64)
                        js, L3 = H[:, 1], nmax / 3.0
                        ok = [(int(i), int(j)) for i, j in H
                              if j + nmax + 400 <= len(ref_tokens(h["ref"]))
                              and min(int(((js > j + q_ * L3) & (js <= j + (q_ + 1) * L3)).sum()) for q_ in range(3)) >= 3]
                        if ok:
                            occ.append((h["id"], h["ref"], ok))
                    cand = occ
                    for _ in range(N if occ else 0):
                        tid, ref, ok = occ[int(rng.integers(len(occ)))]
                        s_true, j0 = ok[int(rng.integers(len(ok)))]
                        W0 = W_of(tid, "hs1")
                        rtk = ref_tokens(ref)
                        kinit = np.array([ord(w[0]) - 97 if w else 23 for w in rtk[j0:j0 + nmax + 400]], np.int64)
                        nums, words, _ = D.slipped_numbering(nmax, D.DOI_SLIP_RATE, rng)
                        us = munits(len(W0), nmax)
                        k = M2.unit_of(us, s_true)
                        if words.max() >= len(kinit) or k is None:
                            continue
                        pl = M1.draw_plain(PL, n, rng)
                        cs = D.encode(pl, kinit, nums, words, wts, rng)
                        a, nn = us[k]
                        m = M2._key_stats(M2.unit_slice(W0, a, nn, nmax), NP.OCRCipher(cs), pl)
                        x = M1.detect(W0, cs, s_true, t, Tg, Z_WORD)
                        rows.append({"id": tid, "ref": ref, "ref_start": j0, "s_true": s_true, "m": m, "x": x})
                emit("nat", rows, candidates=len(cand))
            log(f"controls {g} {t} part {part} {round(time.time() - t0)}s")


def band(power, r, measured):
    if power is None:
        return "not tested"
    if not measured:
        return "too weak to decide (rate unmeasured)"
    if power >= 0.80:
        return "closed" if r <= R_CLOSE else "evidence against"
    return "evidence against" if power >= 0.50 else "too weak to decide"


def _cell(k, n):
    return {"found": int(k), "trials": int(n), "power": round(k / n, 3) if n else None, "ci95": wilson(k, n)}


NAT_MIN = 12       # natural trials a scope needs before the natural arm takes part in a band


def control_rows():
    rows, seen = [], set()
    for p in sorted(DER.glob("controls.part*.jsonl")):
        for r in jl(p):
            if (r["group"], r["target"], r["arm"]) not in seen:
                seen.add((r["group"], r["target"], r["arm"]))
                rows.append(r)
    return rows


CLOSE_SHARE = 0.80    # share of a book group's words that must lie in items measured at <= 1.25% for the group to be closed


def closure_items():
    """Book items whose own measured event rate is at most 1.25%: against a clean copy, or from two
    scans with the rate taken before halving (an upper bound on either scan's own rate)."""
    out = set()
    for tid, x in rates()["items"].items():
        if x["measured"] and (x["r"] if x["basis"] == "clean copy" else 2 * x["r"]) <= R_CLOSE:
            out.add(tid)
    return out


def power_tables(tm_override=None):
    """Per group and target, both pipelines and both arms, at the frozen thresholds; rollups by
    newspaper title, all newspapers and all items. Band power, per pipeline: the lower of the
    synthetic arm and the natural arm. The natural arm of a newspaper title-year is its own where it
    has at least NAT_MIN trials, else its title's, else that of all newspaper issues; a book group
    uses its own natural arm where it has at least NAT_MIN trials and otherwise the synthetic arm
    alone."""
    Tm = {t: mthreshold(t) for t in TARGETS}
    if tm_override:        # post hoc sensitivity only (posthoc_power); the frozen tables never pass this
        Tm.update(tm_override)
    Tz, Tg = word_threshold(), gain_threshold()
    R = rates()

    def xf(x, t):
        return bool(x.get("z") is not None and (x["z"] >= Tz or (x.get("gain") is not None and t in Tg and x["gain"] >= Tg[t])))

    def mf(m, t):
        return bool(m.get("rz_key") is not None and m["rz_key"] >= Tm[t])
    cnt = defaultdict(lambda: [0, 0])
    rec = defaultdict(int)
    nat_ids = defaultdict(set)
    qual = closure_items()
    sub = defaultdict(lambda: [0, 0])
    for r in control_rows():
        g, t = r["group"], r["target"]
        if r["arm"] == "nat":
            nat_ids[(g, t)] |= {x["id"] for x in r["trials"]}
            for x in r["trials"]:
                if x["id"] in qual:
                    sub[(g, t)][0] += int(mf(x["m"], t))
                    sub[(g, t)][1] += 1
        for x in r["trials"]:
            if r["arm"] == "m_syn":
                pairs = [("m_syn", mf(x, t))]
                rec[(g, t, "m_syn")] += x.get("rz_key") is not None
            elif r["arm"] in ("x_syn", "x_exact"):
                pairs = [(r["arm"], xf(x, t))]
            else:
                pairs = [("m_nat", mf(x["m"], t)), ("x_nat", xf(x["x"], t))]
                rec[(g, t, "m_nat")] += x["m"].get("rz_key") is not None
            for arm, f in pairs:
                cnt[(g, t, arm)][0] += int(f)
                cnt[(g, t, arm)][1] += 1
    groups = control_groups()
    scopes = {g: [g] for g in groups}
    scopes["news"] = [g for g in groups if g.startswith("n:")]
    for a, _, _ in NEWS_TITLES:
        gs = [g for g in groups if g.startswith(f"n:{a}")]
        if gs:
            scopes[f"title:{a}"] = gs
    scopes["all"] = groups

    def agg(name, t, arm):
        return (sum(cnt[(g, t, arm)][0] for g in scopes[name]), sum(cnt[(g, t, arm)][1] for g in scopes[name]))
    its = items()
    out = {"per_group": {}, "thresholds_used": {"matcher_rz": Tm, "exact_z": Tz, "exact_gain": Tg}, "nat_min": NAT_MIN}
    for name, gs in scopes.items():
        mem = [r for r in its if r["group"] in gs]
        if name in R["groups"]:
            rate = R["groups"][name]
        elif name == "news":
            rate = dict(R.get("news_pooled") or {}, measured=bool(R.get("news_pooled")), basis="all newspaper issues pooled")
        elif name.startswith("title:"):
            tp = (R.get("title_pooled") or {}).get(name[6:])
            rate = dict(tp or {}, measured=bool(tp), basis="title pooled")
        else:
            rate = {"measured": False, "basis": "mixed"}
        gd = {"items": len(mem), "words": int(sum(r["n1"] for r in mem)), "rate": rate, "targets": {}}
        if name.startswith("n:"):
            chain = [name, "title:" + name[2:].split("/")[0], "news"]
        else:
            chain = [name]
        for t in TARGETS:
            d = {}
            for arm in ("m_syn", "m_nat", "x_syn", "x_nat", "x_exact"):
                k, n = agg(name, t, arm)
                d[arm] = _cell(k, n)
                if arm in ("m_syn", "m_nat"):
                    d[arm]["key_recovered"] = int(sum(rec[(g, t, arm)] for g in gs))
            d["natural_distinct_items"] = len(set().union(*[nat_ids[(g, t)] for g in gs]))
            scope = next((c for c in chain if c in scopes and agg(c, t, "m_nat")[1] >= NAT_MIN), None)
            d["natural_scope"] = scope
            for pre, key in (("m", "band"), ("x", "exact")):
                pw = d[f"{pre}_syn"]["power"]
                arm = f"{pre}_syn"
                if scope:
                    k, n = agg(scope, t, f"{pre}_nat")
                    d[f"{pre}_nat_scope"] = _cell(k, n)
                    if pw is None or k / n < pw:
                        pw, arm = round(k / n, 3), f"{pre}_nat ({scope})"
                d[f"{key}_arm"], d[f"{key}_power"] = arm, pw
            d["long_enough_items"] = sum(1 for r in mem if r["long"][t])
            d["matcher_items"] = sum(1 for r in mem if r["matcher"][f"{t}|hs1"])
            if name != "all":
                d["band_if_no_hit"] = band(d["band_power"], rate.get("r", 1.0), bool(rate.get("measured")))
                d["exact_band_if_no_hit"] = band(d["exact_power"], rate.get("r", 1.0), bool(rate.get("measured")))
            if name in BOOK_GROUPS:
                qi = [r for r in mem if r["id"] in qual]
                share = sum(r["n1"] for r in qi) / max(1, sum(r["n1"] for r in mem))
                if d["band_if_no_hit"] == "closed" and share < CLOSE_SHARE:
                    d["band_if_no_hit"] = "evidence against"
                k, n = sub[(name, t)]
                sp = _cell(k, n)
                d["closure_subset"] = dict(sp, items=len(qi), words=int(sum(r["n1"] for r in qi)), share_of_group_words=round(share, 3),
                                           band_if_no_hit=("closed" if n >= NAT_MIN and k / n >= 0.80 else
                                                           band(k / n if n >= NAT_MIN else None, 1.0, True)))
            gd["targets"][t] = d
        out["per_group"][name] = gd
    return out


def news_order_stats():
    """How far the text layer of a newspaper issue keeps the printed order, from the reprint
    occurrences (_news_hits): the shared 5-grams of one occurrence are chained while the OCR and the
    reference advance together (newspapers_ocr.find_reprints' rule: OCR gap <= 250 words, offset
    change <= 40); a chain is an in-order stretch. -> counts and the share of chained reference words
    in stretches of at least 150, 975 and 2,906 words."""
    best = {}
    for h in jl(DER / "news_hits.jsonl"):
        if h["id"] not in best or len(h["hits"]) > len(best[h["id"]]["hits"]):
            best[h["id"]] = h
    lens, per = [], []
    for h in best.values():
        hs = sorted(map(tuple, h["hits"]))
        cur, mine = [hs[0]], []
        for x in hs[1:]:
            pi, pj = cur[-1]
            if 0 < x[0] - pi <= 250 and abs((x[1] - x[0]) - (pj - pi)) <= 40 and x[1] > pj:
                cur.append(x)
            else:
                mine.append(cur[-1][1] - cur[0][1] + 5)
                cur = [x]
        mine.append(cur[-1][1] - cur[0][1] + 5)
        lens += mine
        js = [j for _, j in hs]
        per.append({"id": h["id"], "group": h["group"], "ref": h["ref"], "hits": len(hs), "longest_stretch": int(max(mine)),
                    "stretches": len(mine)})
    L = np.array(lens, float)
    tot = float(L.sum()) or 1.0
    return {"occurrences": len(per), "issues_by_group": dict(Counter(x["group"] for x in per)),
            "stretches": int(len(L)), "reference_words_in_stretches": int(tot),
            "share_in_stretches_ge_150": round(float(L[L >= 150].sum()) / tot, 3),
            "share_in_stretches_ge_975": round(float(L[L >= 975].sum()) / tot, 3),
            "share_in_stretches_ge_2906": round(float(L[L >= 2906].sum()) / tot, 3),
            "median_longest_stretch_per_occurrence": float(np.median([x["longest_stretch"] for x in per])) if per else None,
            "occurrences_with_a_stretch_ge_975": sum(1 for x in per if x["longest_stretch"] >= 975),
            "per_occurrence": sorted(per, key=lambda x: -x["hits"])}


# =========================================================================== freeze
def cmd_freeze(args):
    if FROZEN.exists() and not args.force:
        raise SystemExit("already frozen")
    if FREEZE_MARK.exists():
        raise SystemExit("the freeze commit is already recorded; the frozen file cannot be rewritten")
    T = targets()
    its = items()
    xn = jload(DER / "xnull.json")
    nulls = {t: {k: v for k, v in jload(DER / f"mnull_{t}.json").items() if k != "per_unit"} for t in TARGETS}
    R = rates()
    inv = {t: {"units": len(triples(t)[0]), "K": triples(t)[1]} for t in TARGETS}
    out = {"frozen_at": time.strftime("%Y-%m-%d %H:%M:%S %Z"), "workstream": "M8.44 (H262)",
           "family": {"items": len(its), "words_hs1": int(sum(r["n1"] for r in its)), "words_hs2": int(sum(r["n2"] for r in its)),
                      "letters": int(sum(r["nl"] for r in its))},
           "targets": {"B3": "618 numbers, largest 975", "B1_part2": "B1[206:], 314 numbers, largest 2906; B1[207:] differs "
                       "by one number and is not scanned separately", "B1": "520 numbers, largest 2906",
                       "key_length": "the scans slide the ciphers' own numbers over each text; the exact pipeline also "
                                     "scores B1's numbers <= 1312 (Beale's Declaration numbering ends at 1312)"},
           "exact": {"statistics": "gutenberg_scan.score_body (quadgram z of B3, B1, B1 <= 1312, B1 part 2 with a hyphenated "
                                   "word = 1 word; B3 and B1 part 2 with = 2 words; alphabet walk of B3, B1 part 2, B1 part 1) "
                                   "and letter_scan.score_letters (B3, B1 part 2); slip refinement (drift_refine) of the top "
                                   f"{REFINE_TOP} raw starts, B3 and B1 part 2, both conventions, items of >= {REFINE_MIN_WORDS:,} words",
                     "null": xn, "z_threshold": word_threshold(), "alpha_walk_threshold": Z_WORD,
                     "refine": {"K": refine_K(), "gain_threshold_a0.01": gain_threshold(),
                                "rule": "drift_refine's null tail (zconst >= 3.5) at this K, alpha = 0.01"},
                     "found_rule": "the best start within 12 words of the true start has z >= the z threshold, or (B3, B1 "
                                   "part 2; items of >= 20,000 words) it is among the item's top 3 raw starts and its slip "
                                   "refinement gains >= the gain threshold (m836_period_targets.detect)"},
           "matcher": {"statistic": "rz: the refined z (newspapers.ocr_refine_batch on the best exact-count start of every "
                                    "window of 60 starts) standardized by the median and MAD of its scan unit's candidates",
                       "unit": "a text of up to 32,000 starts is one unit (every newspaper issue); longer texts are cut into "
                               "units of 24,000 starts, a last piece under 8,000 joined to the unit before it; a text is "
                               f"scanned for a target only if it has the target's largest number + {MATCH_SLACK} words",
                       "conventions": CONVS, "inventory": inv,
                       "thresholds": {t: {"rz_T_up95": nulls[t]["rz"]["T_up95"], "rz_T_point": nulls[t]["rz"]["T_point"],
                                          "null_candidates": nulls[t]["n_candidates"], "null_units": nulls[t]["n_units"],
                                          "null_units_news": nulls[t]["n_units_news"], "null_max": nulls[t]["rz"]["max"],
                                          "K": nulls[t]["K"], "gpd": nulls[t]["rz"]} for t in TARGETS},
                       "null": {"share": NULL_SHARE, "pool": nulls["B3"]["pool"], "dropped_from_pool": sorted(DROP_POOL),
                                "method": "newspapers_scan.synth_cipher (the target's length and number distribution, English "
                                          "plaintext, Beale-style slips, keyed on a pool book) scanned over a random "
                                          f"{int(100 * NULL_SHARE)}% of the (item, convention, unit) triples; GPD above q99, "
                                          "bootstrap upper 95%, alpha = 0.01 over K"},
                       "found_rule": "a candidate whose decode matches at least 25% of the planted plaintext "
                                     "(newspapers.KEY_ACC) has rz >= the target's threshold, in the unit that holds the key"},
           "rates": {k: v for k, v in R.items() if k != "items"},
           "rates_per_book": {k: v for k, v in R["items"].items()},
           "news_order": {k: v for k, v in news_order_stats().items() if k != "per_occurrence"},
           "power": power_tables(),
           "controls": {"n_per_newspaper_group": N_NEWS, "n_per_book_group": N_BOOK, "slips": "drift_refine.DOI_SLIP_RATE, 5 in "
                        "81 ten-word intervals", "hyphen_convention": "hyphenated word = 1"},
           "band_rule": "Per group and cipher (acceptance rule C with M8.8's rule), from the OCR-tolerant matcher's control "
                        "power: closed needs power >= 0.80 and the group's measured event rate <= 1.25%; power >= 0.80 with "
                        "a higher rate, or power 0.50-0.80: evidence against; below 0.50: too weak to decide; a group whose "
                        "rate is unmeasured is too weak to decide. The power is the lower of the synthetic and the natural "
                        f"arm; a newspaper title-year with fewer than {NAT_MIN} natural trials takes its title's natural arm, "
                        "then that of all newspaper issues; a book group with fewer than that uses the synthetic arm alone. "
                        f"A book group is closed only if at least {int(100 * CLOSE_SHARE)}% of its words lie in items whose own "
                        "measured rate is at most 1.25% (against a clean copy, or from two scans before halving); otherwise "
                        "it is evidence against at best, and the closed band is given for those items alone, from the "
                        f"natural trials placed in them (at least {NAT_MIN} trials and power >= 0.80; below that the "
                        "usual bands at a rate that does not allow closure). "
                        "The exact pipeline's power is reported beside it and gives the same kind of band for that "
                        "pipeline alone. A candidate at or above a threshold is recorded with its decode and reported to "
                        "the coordinator; it goes through acceptance rule A1-A7 and is not called a find here.",
           "seen_before_design": "No real cipher was scored on these texts before this freeze. The design is M8.36's and "
                                 "M8.36b's; what was seen first is the texts themselves (step 0), the OCR measurement and "
                                 "the nulls and planted controls.",
           "module_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    jdump(out, FROZEN, indent=1)
    write_report()
    log(f"frozen at {out['frozen_at']}: matcher " + json.dumps({t: round(v["rz_T_up95"], 3) for t, v in out["matcher"]["thresholds"].items()})
        + f"; exact z {out['exact']['z_threshold']}, gain {out['exact']['refine']['gain_threshold_a0.01']}")


def cmd_mark(args):
    h = subprocess.run(["git", "log", "-1", "--format=%H %cI", "--grep", "M8.44: threshold and control power frozen"],
                       cwd=ROOT, capture_output=True, text=True).stdout.strip()
    if not h:
        raise SystemExit("no freeze commit found")
    FREEZE_MARK.write_text(h + "\n")
    print(h)


def frozen_or_exit():
    if not FROZEN.exists() or not FREEZE_MARK.exists():
        raise SystemExit("freeze first (frozen.json and the freeze commit mark must exist)")
    return jload(FROZEN)


# =========================================================================== the real pass
def _lt(a):
    return "".join(chr(97 + int(x)) if 0 <= x < 26 else "?" for x in a)


def cmd_xscan(args):
    """Exact pipeline over every item (resumable; --part i/n)."""
    from beale import drift_refine as D
    from beale import gutenberg_scan as GS
    from beale import letter_scan as LS
    from beale.m6_keysearch import P4, slide_scores
    fz = frozen_or_exit()
    Tz, Tg = fz["exact"]["z_threshold"], fz["exact"]["refine"]["gain_threshold_a0.01"]
    q = GS.TARGETS["quad"]
    part, nparts = (int(x) for x in args.part.split("/"))
    outp = DER / "scan" / f"exact.part{part}.jsonl"
    outp.parent.mkdir(parents=True, exist_ok=True)
    done = {r["id"] for r in jl(outp)}
    t0 = time.time()
    for n_it, it in enumerate(items()):
        if n_it % nparts != part or it["id"] in done:
            continue
        if STOP.exists():
            log("xscan: STOP")
            return
        text = text_of(it)
        fields, hits = GS.score_body(it["id"], it["title"], text)
        S = streams(it["id"])
        rec = {"id": it["id"], "group": it["group"], "kind": it["kind"], "n_words": fields.get("n_words"),
               "n_words_hs": fields.get("n_words_hs"), "stats": {}, "refine": {}, "hits": []}
        for fam in ("quad", "alpha", "quad_hs", "alpha_hs"):
            for t, r in (fields.get(fam) or {}).items():
                if r is not None:
                    rec["stats"][f"{fam}|{t}"] = {"z": round(float(r["z"]), 3), "start": int(r["start"])}
        for t, r in LS.score_letters(S["let"])["quad"].items():
            if r is not None:
                rec["stats"][f"letters|{t}"] = {"z": round(float(r["z"]), 3), "start": int(r["start"])}
                if r["z"] >= Tz:
                    rec["hits"].append({"stat": "letters", "target": t, "z": r["z"], "start": r["start"], "threshold": Tz,
                                        "decoded": _lt(S["let"][r["start"] - 1 + LS.TARGETS_L[t] - 1][:120])})
        for h in hits:
            thr = Z_WORD if h["stat"] == "alpha" else Tz
            if h["z"] >= thr:
                rec["hits"].append({k: h.get(k) for k in ("stat", "target", "z", "start", "decoded", "key_words", "hyphens",
                                                           "decode_ioc", "index_like", "cap_density", "likely_artifact")}
                                   | {"threshold": thr})
        if S["w1"].shape[0] >= REFINE_MIN_WORDS:
            for conv in ("w1", "w2"):
                W = S[conv]
                for t in ("B3", "B1_part2"):
                    c = q[t]
                    sc = slide_scores(W, c, P4)
                    cp = D.Cipher(c)
                    mu, sd = float(sc.mean()), float(sc.std())
                    st = np.argsort(sc)[::-1][:REFINE_TOP]
                    out, profs = D.refine_batch(W, cp, st)
                    rs = [D.summarise(W, cp, int(s_), out[j], profs[j], D.DEFAULTS["pen"], mu, sd) for j, s_ in enumerate(st)]
                    best = max(rs, key=lambda r: r["gain"])
                    key = f"{'hs1' if conv == 'w1' else 'hs2'}|{t}"
                    rec["refine"][key] = {**{k: (round(float(best[k]), 3) if isinstance(best[k], float) else best[k])
                                             for k in ("start", "z_raw", "z_const", "z_ref", "gain", "slips")},
                                          "decoded": best["decode"][:80]}
                    if best["gain"] >= Tg[t]:
                        rec["hits"].append({"stat": "refine", "hyphens": key.split("|")[0], "target": t, "gain": round(float(best["gain"]), 3),
                                            "threshold": Tg[t], "start": best["start"], "z": round(float(best["z_ref"]), 3),
                                            "decoded": best["decode"][:120]})
        with outp.open("a") as f:
            f.write(json.dumps(rec, default=float) + "\n")
        if n_it % 100 == part:
            log(f"xscan part {part} item {n_it} {it['id']} hits={len(rec['hits'])} {time.time() - t0:.0f}s")
    log(f"xscan part {part} done")


def cmd_mscan(args):
    """A real target over every unit of every item with the matcher (resumable per item; --part i/n).
    Keeps each unit's top 3 candidates and every candidate with rz >= 4."""
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    fz = frozen_or_exit()
    T = targets()
    part, nparts = (int(x) for x in args.part.split("/"))
    its = items()
    for t in args.targets.split(","):
        thr = fz["matcher"]["thresholds"][t]["rz_T_up95"]
        cp = NP.OCRCipher(T[t])
        for conv in CONVS[t]:
            outp = DER / "scan" / f"{t}.{conv}.part{part}.jsonl"
            outp.parent.mkdir(parents=True, exist_ok=True)
            done = {r["id"] for r in jl(outp)}
            t0 = time.time()
            for n_it, it in enumerate(its):
                if n_it % nparts != part or it["id"] in done:
                    continue
                if STOP.exists():
                    log("mscan: STOP")
                    return
                W = W_of(it["id"], conv)
                rec = {"id": it["id"], "group": it["group"], "kind": it["kind"], "target": t, "conv": conv, "units": []}
                for k, (a, n) in enumerate(munits(len(W), cp.maxc)):
                    U = M2.unit_slice(W, a, n, cp.maxc)
                    r = NP.issue_scan(U, cp)
                    order = np.argsort(r["rz"])[::-1]
                    keep = [int(j) for j in order[:3]] + [int(j) for j in order[3:] if r["rz"][j] >= 4.0]
                    cands = []
                    for j in keep:
                        dec = NP.decode_profile(U, cp, int(r["starts"][j]), r["profs"][j])
                        cands.append({"rz": round(float(r["rz"][j]), 3), "z_ref": round(float(r["z_ref"][j]), 3),
                                      "z_const": round(float(r["z_const"][j]), 3), "start": a + int(r["implied"][j]) + 1,
                                      "window_start": a + int(r["starts"][j]) + 1, "slips": float(r["out"][j, 1]),
                                      "decode": _lt(dec)})
                    rec["units"].append({"unit": k, "first_start": a + 1, "n_starts": n, "n_cand": int(len(r["rz"])),
                                         "rz_max": cands[0]["rz"], "hit": bool(cands[0]["rz"] >= thr), "top": cands})
                rec["rz_max"] = max((u["rz_max"] for u in rec["units"]), default=None)
                with outp.open("a") as f:
                    f.write(json.dumps(rec) + "\n")
                if n_it % 100 == part:
                    log(f"mscan {t} {conv} part {part} item {n_it} {it['id']} units={len(rec['units'])} rz_max={rec['rz_max']} {time.time() - t0:.0f}s")
            log(f"mscan {t} {conv} part {part} done")


def scan_rows(prefix):
    rows = []
    for p in sorted((DER / "scan").glob(f"{prefix}*.jsonl")) if (DER / "scan").exists() else []:
        rows += jl(p)
    return rows


def _scope_of(group):
    out = [group, "all"]
    if group.startswith("n:"):
        out += ["news", "title:" + group[2:].split("/")[0]]
    return out


def real_summary():
    fz = jload(FROZEN)
    its = items()
    need = {f"{t}|{c}": sum(1 for r in its if r["matcher"][f"{t}|{c}"]) for t in TARGETS for c in CONVS[t]}
    out = {"matcher": {"done": {}, "need": need, "best": {}, "hits": [], "n_units": {}, "group_max": {}},
           "exact": {"done": 0, "need": len(its), "best": {}, "hits": [], "group_max": {}}}
    M = out["matcher"]
    for t in TARGETS:
        thr = fz["matcher"]["thresholds"][t]["rz_T_up95"]
        for conv in CONVS[t]:
            rs = [r for r in scan_rows(f"{t}.{conv}.")]
            key = f"{t}|{conv}"
            M["done"][key] = sum(1 for r in rs if r["units"])
            M["n_units"][key] = sum(len(r["units"]) for r in rs)
            best = None
            for r in rs:
                for u in r["units"]:
                    c = u["top"][0]
                    for sc in _scope_of(r["group"]):
                        gk = f"{t}|{sc}"
                        if c["rz"] > M["group_max"].get(gk, {"rz": -9})["rz"]:
                            M["group_max"][gk] = {"rz": c["rz"], "id": r["id"], "conv": conv, "unit": u["unit"]}
                    if best is None or c["rz"] > best["rz"]:
                        best = dict(c, id=r["id"], group=r["group"], unit=u["unit"], conv=conv, target=t)
                    for c2 in u["top"]:
                        if c2["rz"] >= thr:
                            M["hits"].append(dict(c2, id=r["id"], group=r["group"], unit=u["unit"], first_start=u["first_start"],
                                                  n_starts=u["n_starts"], conv=conv, target=t, threshold=thr))
            M["best"][key] = best
    uniq = {}
    for h in M["hits"]:        # two windows of one unit can refine to the same start: one candidate
        k = (h["id"], h["target"], h["conv"], h["unit"], h["start"])
        if k not in uniq or h["rz"] > uniq[k]["rz"]:
            uniq[k] = h
    M["hits"] = sorted(uniq.values(), key=lambda h: -h["rz"])
    X = out["exact"]
    Tz = fz["exact"]["z_threshold"]
    Tg = fz["exact"]["refine"]["gain_threshold_a0.01"]
    for r in scan_rows("exact."):
        X["done"] += 1
        for h in r["hits"]:
            X["hits"].append(dict(h, id=r["id"], group=r["group"]))
        vals = [(k, v["z"], v["start"], (Z_WORD if k.startswith("alpha") else Tz)) for k, v in r["stats"].items()]
        vals += [(f"refine_gain|{k}", v["gain"], v["start"], Tg[k.split("|")[1]]) for k, v in r["refine"].items()]
        for k, z, start, thr in vals:
            fam, t = k.rsplit("|", 1)
            fam = {"quad": "word z (hyphenated = 1)", "quad_hs": "word z (hyphenated = 2)", "alpha": "alphabet walk z (hyphenated = 1)",
                   "alpha_hs": "alphabet walk z (hyphenated = 2)", "letters": "letter z", "refine_gain|hs1": "refinement gain (hyphenated = 1)",
                   "refine_gain|hs2": "refinement gain (hyphenated = 2)"}[fam]
            bk = f"{fam}|{t}"
            if z > X["best"].get(bk, {"value": -9})["value"]:
                X["best"][bk] = {"value": z, "threshold": thr, "id": r["id"], "group": r["group"], "start": start}
            if not fam.startswith("alphabet") and not fam.startswith("refinement"):
                for sc in _scope_of(r["group"]):
                    gk = f"{t}|{sc}"
                    if z > X["group_max"].get(gk, {"z": -9})["z"]:
                        X["group_max"][gk] = {"z": z, "id": r["id"], "stat": fam}
    return out


def cmd_a2(args):
    """Held-out halves (acceptance rule A2) for every matcher candidate at or above its threshold, as
    m836b_ocr_tolerant.cmd_a2: the start and the offset profile are refined on one half of the
    cipher's numbers only; each number of the other half takes the offset of the nearest fitted
    number; its decode must score z >= 3 against its own shuffles."""
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    from beale.scan_triage import zshuf
    T = targets()
    rng = np.random.default_rng(2)
    res = []
    for h in real_summary()["matcher"]["hits"]:
        c = T[h["target"]]
        W = W_of(h["id"], h["conv"])
        U = M2.unit_slice(W, h["first_start"] - 1, h["n_starts"], int(c.max()))
        s = h["window_start"] - h["first_start"]
        half, zs = len(c) // 2, []
        for fit, test in ((c[:half], c[half:]), (c[half:], c[:half])):
            cpf = NP.OCRCipher(fit)
            out, profs = NP.ocr_refine_batch(U, cpf, [s])
            near = np.abs(test[:, None] - cpf.unum[None, :]).argmin(1)
            idx = s + test - 1 + profs[0][near]
            idx = idx[(idx >= 0) & (idx < len(U))]
            zs.append(round(float(zshuf(U[idx], rng)), 2))
        res.append(dict(h, a2_z=zs, a2_pass=all(z >= 3.0 for z in zs)))
        log(f"a2 {h['id']} {h['target']} {h['conv']} rz {h['rz']}: held-out z {zs}")
    jdump(res, DER / "a2.json", indent=1)



# =========================================================================== post hoc (after the real pass)
def cmd_posthoc(args):
    """Added after the real pass, when five unit candidates crossed the frozen B1 threshold: one
    shuffle of the real cipher's numbers (no key can fit a shuffled cipher) scanned over every unit
    exactly as the real pass scanned it. It shows how often the matcher's rz reaches the frozen
    threshold by chance over this whole family. It changes no threshold and no band."""
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    frozen_or_exit()
    T = targets()
    part, nparts = (int(x) for x in args.part.split("/"))
    its = items()
    for t in args.targets.split(","):
        c = np.random.default_rng([SEED, 9, TARGETS.index(t)]).permutation(T[t])
        cp = NP.OCRCipher(c)
        conv = "hs1"
        outp = DER / "posthoc" / f"shuffle_{t}.{conv}.part{part}.jsonl"
        outp.parent.mkdir(parents=True, exist_ok=True)
        done = {r["id"] for r in jl(outp)}
        t0 = time.time()
        for n_it, it in enumerate(its):
            if n_it % nparts != part or it["id"] in done:
                continue
            if STOP.exists():
                log("posthoc: STOP")
                return
            W = W_of(it["id"], conv)
            us = []
            for k, (a, n) in enumerate(munits(len(W), cp.maxc)):
                r = NP.issue_scan(M2.unit_slice(W, a, n, cp.maxc), cp)
                us.append(round(float(r["rz"].max()), 3))
            with outp.open("a") as f:
                f.write(json.dumps({"id": it["id"], "group": it["group"], "kind": it["kind"], "rz_max": us}) + "\n")
            if n_it % 400 == part:
                log(f"posthoc shuffle {t} part {part} item {n_it} {time.time() - t0:.0f}s")
        log(f"posthoc shuffle {t} part {part} done")


POSTHOC_T = (7.0, 7.5)


def posthoc_power():
    """Post hoc sensitivity: the matcher's band power and band per group at higher rz thresholds than
    the frozen ones, from the stored control trials (same arms and rule as the frozen table)."""
    fz = jload(FROZEN)
    out = {}
    for T in POSTHOC_T:
        ov = {t: T for t in TARGETS if fz["matcher"]["thresholds"][t]["rz_T_up95"] < T}
        pt = power_tables(ov)["per_group"]
        out[str(T)] = {g: {t: {"power": pt[g]["targets"][t]["band_power"], "band": pt[g]["targets"][t].get("band_if_no_hit"),
                               "subset_power": (pt[g]["targets"][t].get("closure_subset") or {}).get("power"),
                               "subset_band": (pt[g]["targets"][t].get("closure_subset") or {}).get("band_if_no_hit")}
                           for t in ov} for g in ("news",) + BOOK_GROUPS}
    return out


def posthoc_summary():
    d = DER / "posthoc"
    if not d.exists():
        return None
    fz = jload(FROZEN)
    out = {}
    for t in TARGETS:
        rows = [r for p in sorted(d.glob(f"shuffle_{t}.hs1.part*.jsonl")) for r in jl(p)]
        v = [(x, r["id"], r["kind"]) for r in rows for x in r["rz_max"]]
        if not v:
            continue
        thr = fz["matcher"]["thresholds"][t]["rz_T_up95"]
        real = [u["rz_max"] for r in scan_rows(f"{t}.hs1.") for u in r["units"]]
        out[t] = {"units": len(v), "items": len(rows), "threshold": thr, "max": max(v)[0], "max_item": max(v)[1],
                  "units_at_or_above_threshold": sum(1 for x in v if x[0] >= thr),
                  "of_them_newspaper_issues": sum(1 for x in v if x[0] >= thr and x[2] == "news"),
                  "top5": sorted((x[0] for x in v), reverse=True)[:5],
                  "real_units": len(real), "real_units_at_or_above_threshold": sum(1 for x in real if x >= thr),
                  "real_top5": sorted(real, reverse=True)[:5],
                  "quantiles_shuffle": {str(q_): round(float(np.quantile([x[0] for x in v], q_)), 3) for q_ in (0.5, 0.9, 0.99, 0.999)},
                  "quantiles_real": {str(q_): round(float(np.quantile(real, q_)), 3) for q_ in (0.5, 0.9, 0.99, 0.999)}}
    return out


# =========================================================================== coverage against M8.13's sample
def _tw(s):
    from beale import edition_drift as ED
    return ED._title_words(s, 8)


def cmd_coverage(args):
    """M8.13's sample of Virginia imprints (Rawson's index, 200 records of 1800-1820): candidates among
    this family by title words and year, for the by-eye decision recorded in COVERED below."""
    samp = jload(ROOT / "data/derived/m8_13/coverage_samples.json")["VA_1800_1820"]["items"]
    its = [r for r in items()]
    books = [(r, set(_tw(r["title"]))) for r in its if r["kind"] == "book"]
    out = []
    for srec in samp:
        w = set(_tw(srec["title"]))
        cands = []
        for r, wr in books:
            if not w or not wr:
                continue
            j = len(w & wr) / len(w | wr)
            if j >= 0.34:
                cands.append({"id": r["id"], "title": r["title"][:110], "year": r["year"], "jaccard": round(j, 2)})
        news = None
        m = re.search(r"Alexandria (Daily )?(Advertiser|Gazette)|Petersburg Intelligencer", srec["title"], re.I)
        if m:
            news = m.group(0)
        if cands or news:
            out.append({"sid": srec["sid"], "year": srec["year"], "title": srec["title"][:160],
                        "candidates": sorted(cands, key=lambda c: -c["jaccard"])[:4], "newspaper": news})
    jdump({"t": now(), "sample": len(samp), "with_candidates": out}, DER / "coverage_candidates.json", indent=1)
    for o in out:
        print(o["sid"], o["year"], o["title"][:90], "->", [(c["id"], c["year"], c["jaccard"], c["title"][:50]) for c in o["candidates"]], o["newspaper"])


# =========================================================================== report
def gname(g):
    if g in GNAME:
        return GNAME[g]
    full = {a: f for a, f, _ in NEWS_TITLES}
    if g == "n:PI":
        return "Petersburg Intelligencer, 1803-1805"
    if g.startswith("title:"):
        return f"*{full[g[6:]]}*, all years"
    a, y = g[2:].split("/")
    return f"*{full[a]}*, {y}"


def group_order(per_group):
    gs = [g for g in per_group if g.startswith("n:")]
    return sorted(gs) + [g for g in BOOK_GROUPS if g in per_group]


def _pw(v):
    if not v or not v.get("trials"):
        return "-"
    return f"{v['found']}/{v['trials']} = {v['power']:.2f} ({v['ci95'][0]:.2f}-{v['ci95'][1]:.2f})"


def _pct(x, d=2):
    return "-" if x is None else f"{100 * x:.{d}f}%"


# M8.13's sample of Virginia imprints (Rawson's index, 200 records of 1800-1820) against this family,
# decided by eye from `coverage` (title, year and place of each candidate pair), 2026-12-06.
COVERED = {
    "LVA1802.009": ("yes", "V3267", "Call's Reports, volume 2, Richmond 1802"),
    "LVA1804.053": ("yes", "V0108", "Justification of General Moreau, Norfolk 1804"),
    "LVA1805.024": ("yes", "V3263", "Call's Reports, volume 3"),
    "LVA1809.042": ("yes", "V3278", "Speece's sermon at the capitol, 1809"),
    "LVA1810.045": ("yes", "V0088", "Semple's history of the Baptists in Virginia, 1810"),
    "LVA1812.059": ("yes", "V0083", "Historical letters, Richmond 1812"),
    "LVA1813.098": ("yes", "V0091, V0092, V0094", "Campbell's history of Virginia, 1813"),
    "LVA1819.105": ("yes", "V0112", "Letter from the governor of Maryland, Richmond 1819"),
    "LVA1820.046": ("yes", "V3279", "Rice's sermon for the Young Men's Missionary Society, Richmond 1820"),
    "LVA1808.018": ("other printing", "V3266", "Hening and Munford's Reports, volume 1, in the Philadelphia printing of 1808"),
    "LVA1809.053": ("no", "V3322-V3324", "The Exile of Erin: the three scans cataloged under this title hold a French book and were dropped"),
}


def write_report():
    fz = jload(FROZEN)
    st = step0()
    its = [r for r in st["items"] if r["keep"]]
    allrows = st["items"]
    commit = FREEZE_MARK.read_text().split() if FREEZE_MARK.exists() else None
    summ = real_summary() if (DER / "scan").exists() else None
    M_, X_ = (summ["matcher"], summ["exact"]) if summ else (None, None)
    scanned = bool(summ) and X_["done"] >= X_["need"] and all(M_["done"].get(k, 0) >= n for k, n in M_["need"].items())
    a2 = jload(DER / "a2.json") if (DER / "a2.json").exists() else []
    pw, R = fz["power"]["per_group"], fz["rates"]
    mth, ex = fz["matcher"]["thresholds"], fz["exact"]
    Tz, Tg = ex["z_threshold"], ex["refine"]["gain_threshold_a0.01"]
    order = group_order(pw)
    news = [r for r in its if r["kind"] == "news"]
    books = [r for r in its if r["kind"] == "book"]
    n_hits = (len(M_["hits"]) + len(X_["hits"])) if summ else 0
    L = []
    if scanned:
        L.append(f"Status: done ({time.strftime('%Y-%m-%d %H:%M')}). {len(its):,} texts ({sum(r['n1'] for r in its):,} words) scanned "
                 "with the exact-count pipeline and the OCR-tolerant matcher for B3, B1 part 2 and B1; "
                 + ("no candidate at or above a frozen threshold." if not n_hits else
                    f"{n_hits} candidate(s) at or above a frozen threshold, recorded below; none is called a find here.")
                 + f" Thresholds frozen in commit {commit[0][:7]} ({commit[1]}).")
    else:
        L.append(f"Status: pre-registered ({time.strftime('%Y-%m-%d %H:%M')}); thresholds and control power frozen "
                 f"{fz['frozen_at']}; the real pass has not been run"
                 + (f" in full (exact pipeline {X_['done']}/{X_['need']} items; matcher {M_['done']})." if summ else "."))
    L += ["", "# M8.44 (H262): key scan of the Virginia and Alexandria imprints of 1801-1822 from the Internet Archive", ""]
    # ----------------------------------------------------------------------- bottom line
    if scanned:
        L += ["## Bottom line", ""]
        if not n_hits:
            b3 = max((M_["best"][k] for k in M_["best"] if k.startswith("B3") and M_["best"][k]), key=lambda c: c["rz"])
            L.append(f"- **No find.** Nothing in the {len(its):,} texts reaches a frozen threshold in either pipeline. The highest "
                     f"matcher value for B3 is rz {b3['rz']} ({b3['id']}, {b3['conv']}) against {mth['B3']['rz_T_up95']:.2f}.")
        else:
            ab_ = {(x["id"], x["target"], x["conv"], x["window_start"]): x for x in a2}
            n_pass = sum(1 for h in M_["hits"] if ab_.get((h["id"], h["target"], h["conv"], h["window_start"]), {}).get("a2_pass"))
            byc = Counter(TNAME[h["target"]] for h in M_["hits"])
            L.append(f"- **No find. {len(M_['hits'])} unit candidate(s) of the matcher are at or above a frozen threshold** ("
                     + ", ".join(f"{v} for {k}" for k, v in byc.items()) + f"; rz {min(h['rz'] for h in M_['hits'])} to "
                     f"{max(h['rz'] for h in M_['hits'])}), and {len(X_['hits'])} of the exact pipeline. They meet A1 as frozen; "
                     f"{n_pass} of {len(M_['hits'])} pass the held-out-halves check (A2), and the decodes do not read as English. "
                     "They are listed under Result for the coordinator; nothing here is called a find.")
            ph_ = posthoc_summary() or {}
            for t, v in sorted(ph_.items(), key=lambda kv: -kv[1]["units_at_or_above_threshold"]):
                if v["units_at_or_above_threshold"]:
                    L.append(f"- **The frozen {TNAME[t]} threshold of the matcher is too low for this family** (post hoc check, "
                             f"after the real pass): one shuffle of {TNAME[t]}'s numbers, which no key can fit, scanned over the "
                             f"same {v['units']:,} units gives {v['units_at_or_above_threshold']} unit(s) at or above "
                             f"{v['threshold']:.2f} (highest {v['max']}); the real cipher gives "
                             f"{v['real_units_at_or_above_threshold']} (highest {v['real_top5'][0]}). The threshold is kept as "
                             f"frozen; the crossings are what chance gives at it, and the frozen {TNAME[t]} bands overstate "
                             "what the scan shows (Result, post hoc table).")
                else:
                    L.append(f"- The same check gives no sign that the {TNAME[t]} threshold is too low: the shuffled cipher's "
                             f"highest rz over {v['units']:,} units is {v['max']} against {v['threshold']:.2f}.")
        for t in TARGETS:
            L.append(f"- **{TNAME[t]}:** " + "; ".join(
                f"{gname(g)} {pw[g]['targets'][t]['band_if_no_hit']} ({_fmt_p(pw[g]['targets'][t]['band_power'])})"
                for g in ("news",) + BOOK_GROUPS if g in pw) + ".")
        no = fz["news_order"]
        L.append(f"- **The newspaper text layers do not keep the printed order.** In {no['occurrences']} issues that reprint a "
                 f"reference text, no in-order stretch reaches 975 words (the longest: "
                 f"{max((x['longest_stretch'] for x in news_order_stats()['per_occurrence']), default=0)} words; the median of the "
                 f"longest per issue: {no['median_longest_stretch_per_occurrence']:.0f}), and inside the stretches the word count "
                 f"changes {_pct(R['news_pooled']['r'], 1)} of the time. A key counted down a printed column cannot be followed "
                 "in this text by either pipeline.")
        L.append("")
    # ----------------------------------------------------------------------- question and design
    L += ["## Question", "",
          "Is B3, B1 part 2 or B1 a book cipher keyed on a Virginia or Alexandria printing of 1801-1822 that the Internet "
          "Archive holds as a scan with an OCR text layer (source S76): the Alexandria daily papers of 1801-1810, Virginia "
          "books, pamphlets and session laws, and books of other cities that were sold in Virginia? The texts are uncorrected "
          "OCR, so the second question is how much such a scan can see, group by group.", "",
          "## Design", "",
          "- **Texts.** The `_djvu.txt` layer of each verified item. Removed before scanning: Google's preface page and page "
          "stamps (`m836_period_targets.clean_raw`), lines of numerals only; line-end hyphens are joined "
          "(`period_units.ocr_running_text`). Everything else stays as the OCR gives it, including the order in which it "
          "reads the columns of a newspaper page.",
          "- **Exact-count pipeline** (as M8.36): `gutenberg_scan.score_body` (quadgram z of B3, B1, B1's numbers <= 1312 and "
          "B1 part 2 with a hyphenated word counted as one word; B3 and B1 part 2 with it counted as two; alphabet walk), "
          f"`letter_scan.score_letters` (letter counts, B3 and B1 part 2), and slip refinement (`drift_refine`) of the top "
          f"{REFINE_TOP} raw starts of every item of {REFINE_MIN_WORDS:,} words or more. M8.36's unit reading rules (lines, "
          "sections, entries) are not part of this workstream.",
          "- **OCR-tolerant matcher** (as M8.8 and M8.36b; `beale/newspapers.py`, imported unchanged): in every window of 60 "
          "starts the best exact-count start is refined against word splits, merges, drops and insertions and Beale's marker "
          "slips; `rz` is the refined z standardized by the median and MAD of its scan unit's candidates. "
          + fz["matcher"]["unit"][0].upper() + fz["matcher"]["unit"][1:]
          + ". B3 is scanned with a hyphenated word counted as one word and as two; B1 part 2 and B1 as one.",
          "- **Targets**: B3; B1 part 2 = `B1[206:]`; B1 whole. `B1[207:]` is B1 part 2 less its first number and is not "
          "scanned separately. The scans slide the ciphers' own numbers (largest 975 and 2,906); the exact pipeline also scores "
          "B1's 509 numbers up to 1312, the end of Beale's Declaration numbering.",
          "- **OCR error** is measured before any scoring: newspapers from reprints of reference texts, books against clean "
          "copies or a second scan (next section but one).",
          "- **Controls**: synthetic and natural planted keys with Beale-like slips, per group and target, for both pipelines.", ""]
    # ----------------------------------------------------------------------- step 0
    dropped = [r for r in allrows if not r["keep"]]
    L += ["## Step 0: the texts", "",
          f"{len(allrows):,} verified files (data/raw/ia_virginia_1801_1822.fetched.tsv); **{len(its):,} kept**, "
          f"**{sum(r['n1'] for r in its):,} words** with a hyphenated word counted as one ({sum(r['n2'] for r in its):,} counted "
          f"as two), {sum(r['nl'] for r in its):,} letters. Newspaper issues: {len(news):,} ({sum(r['n1'] for r in news):,} words, "
          f"median {int(np.median([r['n1'] for r in news])):,} per issue); books and pamphlets: {len(books)} "
          f"({sum(r['n1'] for r in books):,} words).", "",
          "| Group | Items | Words | Long enough for B3 (975) | Long enough for B1 and B1 part 2 (2,906) | Scanned by the matcher: B3 / B1 |",
          "|---|---|---|---|---|---|"]
    for g in order + ["news", "all"]:
        mem = [r for r in its if g in _scope_of(r["group"])]
        L.append(f"| {gname(g)} | {len(mem):,} | {sum(r['n1'] for r in mem):,} | {sum(1 for r in mem if r['long']['B3']):,} | "
                 f"{sum(1 for r in mem if r['long']['B1']):,} | {sum(1 for r in mem if r['matcher']['B3|hs1']):,} / "
                 f"{sum(1 for r in mem if r['matcher']['B1|hs1']):,} |")
    L += ["", "Groups are from the catalog metadata: a newspaper issue by title and year; session laws and statutes (the "
          "collections of acts, the acts of one session, Hening's *Statutes at Large*, the militia laws); other books and "
          "pamphlets of class keep; class unsure (the imprint leads with another city, or names none). One issue of the "
          "*Alexandria Daily Gazette* cataloged as a book (V0032) and six issues of the *Petersburg Intelligencer* are "
          "counted with the newspapers.", "",
          f"**Dropped from the family ({len(dropped)}):**", ""]
    for r in dropped:
        L.append(f"- {r['id']} `{r['ident']}` ({r['bytes']:,} bytes, {r['n1']:,} words): {r['dropped_why']}.")
    kb = [r for r in allrows if r["kind"] == "book" and r["cls"] == "keep"]
    ic = Counter(r["imprint"][0] for r in kb)
    pat = sum(1 for r in kb if r["imprint"][0] == "virginia" and r["imprint"][1].startswith("pattern"))
    L += ["", f"**Imprints read from the first page of text.** Of the {len(kb)} books and pamphlets of class keep, "
          f"**{ic.get('virginia', 0)} name a Virginia or Alexandria place on the first page** ({pat} by a pattern match of the "
          f"town's name, {ic.get('virginia', 0) - pat} read by eye where the OCR garbles it), {ic.get('not confirmed', 0)} could "
          f"not be confirmed from the text layer (no title page or no imprint line in it), and {ic.get('contradicted', 0)} are "
          "contradicted:", ""]
    for r in kb:
        if r["imprint"][0] != "virginia":
            L.append(f"- {r['id']} `{r['ident']}` (*{r['title'][:60]}*; catalog: {r['printer'][:50] or 'no place'}): "
                     f"{r['imprint'][0]}; {r['imprint'][1]}.")
    L += ["", "The pattern match is on the town's name anywhere in the first 6,000 characters, so it confirms that the page "
          "names the town, not that no other city printed the book; the newspapers' mastheads were not read one by one.", ""]
    # ----------------------------------------------------------------------- OCR
    no = fz["news_order"]
    L += ["## Measured OCR error (before any scoring)", "",
          "**Newspapers.** As `newspapers_ocr.measure`: reprints of reference texts are found by shared rare 5-grams and "
          "aligned word by word; the rate counts splits, merges, drops, insertions and words in runs, per aligned reference "
          "word, in windows where the two are clearly the same text. References: the Declaration, the Constitution, the "
          "inaugural addresses, Madison's annual messages and the King James Bible (built for M8.8), plus Richardson's "
          "*Messages and Papers* for Washington, Adams and Jefferson from the local Gutenberg copies. These papers print the "
          "long s until about 1803 and the OCR reads it as f, so reprints are found with f and s treated as one letter; the "
          "counts use the words as the OCR gives them.", "",
          "| Group | Aligned words | Event rate per word | Wrong first letter | Words read exactly | Basis |", "|---|---|---|---|---|---|"]
    for g in [x for x in order if x.startswith("n:")]:
        v = R["groups"][g]
        L.append(f"| {gname(g)} | {v['words']:,} | {_pct(v['r'])} | {_pct(v['g'])} | {_pct(v.get('word_acc'), 0)} | {v['basis']} |")
    if R.get("news_pooled"):
        v = R["news_pooled"]
        L.append(f"| All newspaper issues | {v['words']:,} | {_pct(v['r'])} | {_pct(v['g'])} | {_pct(v['word_acc'], 0)} | pooled |")
    L += ["", f"**Order of the text.** The OCR reads across the columns of a page, so a column of print comes out in pieces. "
          f"Measured on the {no['occurrences']} issues that reprint one of the references ({no['reference_words_in_stretches']:,} "
          f"reference words in {no['stretches']:,} in-order stretches; a stretch ends where the OCR jumps): "
          f"{_pct(no['share_in_stretches_ge_150'], 0)} of those words lie in stretches of 150 words or more, "
          f"{_pct(no['share_in_stretches_ge_975'], 0)} in stretches of 975 or more and {_pct(no['share_in_stretches_ge_2906'], 0)} "
          f"in stretches of 2,906 or more; the median issue's longest stretch is {no['median_longest_stretch_per_occurrence']:.0f} "
          f"words and {no['occurrences_with_a_stretch_ge_975']} issues have one of 975. The event rate above is measured "
          "inside the stretches and does not include the jumps; the natural control below does.", "",
          "**Books.** Each book is aligned (m836's segment aligner) to the clean copies the project holds (Rush's *Medical "
          "Inquiries*, *Charlotte Temple* and Smith's *True Travels* from Gutenberg; Hening's volumes 1-4 as hand-keyed for "
          "the web, source of M8.37) and to any other scan of the same title in this set. An event is a change of the running "
          "word offset; edition differences count. A rate from two scans is halved. A book with fewer than 1,000 aligned "
          "words takes its group's pooled rate and is unmeasured.", "",
          "| Group | Items | Measured items (clean copy / two scans) | Share of the group's words in measured items | Event rate per "
          "word | Wrong first letter |", "|---|---|---|---|---|---|"]
    rb = fz["rates_per_book"]
    for g in BOOK_GROUPS:
        v = R["groups"][g]
        ids = [r["id"] for r in its if r["group"] == g]
        nc = sum(1 for i in ids if rb[i]["basis"] == "clean copy")
        n2 = sum(1 for i in ids if rb[i]["basis"].startswith("two scans"))
        L.append(f"| {gname(g)} | {v['items']} | {v['items_measured']} ({nc} / {n2}) | {_pct(v['share_of_words_in_measured_items'], 0)} | "
                 f"{_pct(v['r'])} | {_pct(v['g'])} |")
    L += ["", "Two-scan pairs are matched by title, so a pair can be two editions; their differences are then in the rate.", ""]
    # ----------------------------------------------------------------------- pre-registration
    xn = ex["null"]
    L += [f"## Pre-registration (frozen {fz['frozen_at']}, before any real cipher was scored on these texts)", "",
          "Frozen file: `data/derived/virginia_imprints/frozen.json` (untracked folder; its content is in "
          "`results/virginia_imprints.json` under `frozen`).", "",
          "**Seen before the freeze.** " + fz["seen_before_design"], "",
          "### Exact-count pipeline", "",
          f"- **Null**: {xn['rounds']} rounds of shuffled B3, B1, B1 <= 1312 and B1 part 2 through every item and stream "
          f"(words under both hyphen conventions, letters): {xn['family_starts_per_round']:,} starts per round; family maximum "
          f"per round {xn['family_max_per_round']} (newspaper issues {xn['max_per_round_newspapers']}, books "
          f"{xn['max_per_round_books']}); z expected 0.01 times in a family of this size, from the tail fit: "
          f"{xn['fitted_family_threshold']}.",
          f"- **Threshold, word and letter z: {Tz}** (the larger of the Gutenberg scan's 7.0 and the fitted value). Alphabet "
          f"walk: z >= {ex['alpha_walk_threshold']} as in M8.7 and M8.36.",
          f"- **Slip refinement**: K = {ex['refine']['K']} candidates; gain threshold {Tg} ({ex['refine']['rule']}).",
          f"- **Found**: {ex['found_rule']}.", "",
          "### OCR-tolerant matcher", "",
          f"**Null.** {fz['matcher']['null']['method']}. Pool: the local period corpus plus 40 books of one local Gutenberg "
          f"shard ({len(fz['matcher']['null']['pool'])} books, listed in the JSON), less the King James Bible and *Charlotte "
          "Temple*, which the items reprint.", "",
          "| Cipher | Conventions | Units in the scan | K (windows) | Null units (newspaper issues among them) | Null candidates | "
          "Null maximum rz | GPD point | **Threshold (upper 95%)** |", "|---|---|---|---|---|---|---|---|---|"]
    for t in TARGETS:
        v = mth[t]
        L.append(f"| {TNAME[t]} | {', '.join(CONVS[t])} | {fz['matcher']['inventory'][t]['units']:,} | {v['K']:,} | "
                 f"{v['null_units']} ({v['null_units_news']}) | {v['null_candidates']:,} | {v['null_max']:.2f} | "
                 f"{v['rz_T_point']:.2f} | **{v['rz_T_up95']:.2f}** |")
    L += ["", f"**Found.** {fz['matcher']['found_rule']}.", "",
          "### Controls", "",
          f"Every planted key has Beale-style slips (5 in 81 ten-word intervals), homophones weighted like the target's "
          f"numbers and an English plaintext; a hyphenated word counts as one. {fz['controls']['n_per_newspaper_group']} "
          f"trials per newspaper title-year, target and arm, {fz['controls']['n_per_book_group']} per book group.", "",
          "- **Synthetic, matcher**: a clean book slice is numbered, re-noised at the item's measured rates (the measured "
          "event mix for a newspaper; M8.8's mix for a book) and spliced into one scan unit of an item of the group, drawn in "
          "proportion to its starts. This arm knows the word-level error only: the spliced key is in order.",
          "- **Synthetic, exact pipeline**: the key is numbered on the item's own stream, which is then re-noised at the "
          "item's rates. `exact` is the same with no slips and no noise.",
          "- **Natural, both pipelines on one cipher**: the key is numbered on the clean text and searched in the OCR text. "
          "Book: on a clean copy or second scan, from a word the OCR measurement aligned. Newspaper issue: on a reference "
          "the issue reprints, starting at a shared 5-gram, where each third of the key span also has at least three shared "
          "5-grams, so the issue is known to print the whole span; the order of the OCR text is whatever the text layer gives.", "",
          "| Group | Event rate | Cipher | Matcher, synthetic | Matcher, natural | Exact, synthetic | Exact, natural | Exact, no "
          "slips or noise | **Matcher power for the band** | Band if nothing crosses |", "|---|---|---|---|---|---|---|---|---|---|"]
    titles = [x for x in pw if x.startswith("title:") and x != "title:PI"]
    for g in order + titles + ["news", "all"]:
        d = pw[g]
        rate = d["rate"]
        rs = (_pct(rate["r"]) + ("" if rate.get("measured") else " (unmeasured)")) if rate.get("r") is not None else "mixed"
        for t in TARGETS:
            v = d["targets"][t]
            L.append(f"| {gname(g)} | {rs} | {TNAME[t]} | {_pw(v['m_syn'])} | {_pw(v['m_nat'])} | {_pw(v['x_syn'])} | {_pw(v['x_nat'])} | "
                     f"{_pw(v['x_exact'])} | **{_fmt_p(v['band_power'])}** ({v['band_arm']}) | {v.get('band_if_no_hit', '-')} |")
    L += ["", "Book items with their own measured rate at or below 1.25% (the only ones a closed band can cover):", "",
          "| Group | Items | Words (share of the group) | Cipher | Matcher, natural trials in these items | Band for these items if "
          "nothing crosses |", "|---|---|---|---|---|---|"]
    for g in BOOK_GROUPS:
        for t in TARGETS:
            c = pw[g]["targets"][t]["closure_subset"]
            L.append(f"| {gname(g)} | {c['items']} | {c['words']:,} ({_pct(c['share_of_group_words'], 0)}) | {TNAME[t]} | {_pw(c)} | "
                     f"{c['band_if_no_hit']} |")
    L += ["", "The natural arm rests on few texts: its trials are placed in "
          + ", ".join(f"{pw['news']['targets'][t]['natural_distinct_items']} newspaper issues ({TNAME[t]})" for t in TARGETS)
          + " that reprint a whole key span, and in "
          + ", ".join(f"{sum(pw[g]['targets'][t]['natural_distinct_items'] for g in BOOK_GROUPS)} books ({TNAME[t]})" for t in TARGETS)
          + " with a clean copy or second scan; several keys start at different places of one text. In brackets in the "
          "JSON (`key_recovered`): the trials in which some candidate recovered the key, whatever its rz.", "",
          "**Band rule.** " + fz["band_rule"], ""]
    # ----------------------------------------------------------------------- result
    if scanned:
        L += ["## Result", "", "### OCR-tolerant matcher", "",
              "| Cipher | Convention | Items scanned | Units scanned | Highest rz | Threshold | Item, unit |", "|---|---|---|---|---|---|---|"]
        byid = {r["id"]: r for r in its}
        for t in TARGETS:
            for conv in CONVS[t]:
                b = M_["best"][f"{t}|{conv}"]
                L.append(f"| {TNAME[t]} | {conv} | {M_['done'][f'{t}|{conv}']:,} | {M_['n_units'][f'{t}|{conv}']:,} | {b['rz']} | "
                         f"{mth[t]['rz_T_up95']:.2f} | {b['id']} `{byid[b['id']]['ident'][:60]}` ({gname(b['group'])}), unit {b['unit']} |")
        L += ["", "### Exact-count pipeline", "", f"Items scanned: {X_['done']:,}.", "",
              "| Statistic | Cipher | Highest value | Threshold | Item |", "|---|---|---|---|---|"]
        for k in sorted(X_["best"]):
            fam, t = k.rsplit("|", 1)
            b = X_["best"][k]
            L.append(f"| {fam} | {TNAME.get(t, t)} | {b['value']} | {b['threshold']} | {b['id']} `{byid[b['id']]['ident'][:50]}` "
                     f"({gname(b['group'])}) |")
        L += ["", "### Candidates at or above a threshold", ""]
        if not n_hits:
            L += ["None.", ""]
        else:
            ab = {(x["id"], x["target"], x["conv"], x["window_start"]): x for x in a2}
            for h in M_["hits"]:
                x = ab.get((h["id"], h["target"], h["conv"], h["window_start"]))
                L.append(f"- Matcher: {h['id']} `{byid[h['id']]['ident']}` ({gname(h['group'])}), {TNAME[h['target']]}, {h['conv']}, "
                         f"unit {h['unit']}: rz {h['rz']} against {h['threshold']:.2f} (z_ref {h['z_ref']}, z_const {h['z_const']}, "
                         f"slips {h['slips']}), start word {h['start']}; decode `{h['decode'][:90]}` (index of coincidence "
                         f"{_ioc(h['decode']):.3f}); held-out halves (A2, z >= 3 needed in both): "
                         + (f"{x['a2_z']} -> {'pass' if x['a2_pass'] else 'fail'}" if x else "not run") + ".")
            for h in X_["hits"]:
                val = f"gain {h['gain']}" if h["stat"] == "refine" else f"z {h['z']}"
                L.append(f"- Exact pipeline: {h['id']} `{byid[h['id']]['ident']}` ({gname(h['group'])}), {h['stat']}"
                         f"{' (' + h['hyphens'] + ')' if h.get('hyphens') else ''}, {TNAME.get(h['target'], h['target'])}: {val} "
                         f"against {h['threshold']}, start {h['start']}; decode `{(h.get('decoded') or '')[:90]}`; triage tags: "
                         f"decode_ioc {h.get('decode_ioc')}, index_like {h.get('index_like')}, cap_density {h.get('cap_density')}, "
                         f"likely_artifact {bool(h.get('likely_artifact'))}.")
            L.append("")
        ph = posthoc_summary()
        if ph:
            L += ["### Post hoc check of a crossed threshold (run after the real pass; not part of the pre-registration)", "",
                  "A crossing can be a key or a threshold set too low. To tell them apart, the crossed target's numbers were "
                  "shuffled once (seeded; no key can fit a shuffled cipher) and scanned over every unit exactly as the real "
                  "pass scanned it (hyphenated = 1). This is one draw of the family's chance maximum; it changes no threshold "
                  "and no band.", "",
                  "| Cipher | Units | Frozen threshold | Shuffled cipher: units at or above it | Shuffled: five highest rz | Real "
                  "cipher: units at or above it | Real: five highest rz | 99.9% quantile of a unit's highest rz, shuffled / real |",
                  "|---|---|---|---|---|---|---|---|"]
            for t, v in ph.items():
                L.append(f"| {TNAME[t]} | {v['units']:,} | {v['threshold']:.2f} | {v['units_at_or_above_threshold']} "
                         f"({v['of_them_newspaper_issues']} newspaper issues) | {v['top5']} | {v['real_units_at_or_above_threshold']} | "
                         f"{v['real_top5']} | {v['quantiles_shuffle']['0.999']} / {v['quantiles_real']['0.999']} |")
            L += ["", "For B1 the null that set the threshold scanned 313 units (58,871 candidates) and its fitted point value "
                  "(4.90) lies below its own highest value (4.95): the generalized Pareto fit took the tail to be bounded, "
                  "and the family is eleven times the null sample. The frozen rule was followed as written; the lesson is for "
                  "the next workstream's null (a larger share, or a floor above the null's own maximum).", "",
                  "**What the control power would be at a higher threshold** (post hoc, from the stored control trials, same "
                  "arms and band rule; 7.0 is the first round value above both the shuffled and the real B1 maximum, not a "
                  "calibrated threshold). In brackets: the items measured at 1.25% or less.", "",
                  "| Cipher | rz threshold | " + " | ".join(gname(g) for g in ("news",) + BOOK_GROUPS) + " |", "|---|---|---|---|---|---|"]
            pp = posthoc_power()
            for t in TARGETS:
                d0 = {g: pw[g]["targets"][t] for g in ("news",) + BOOK_GROUPS}
                L.append(f"| {TNAME[t]} | {mth[t]['rz_T_up95']:.2f} (frozen) | " + " | ".join(
                    f"{_fmt_p(d0[g]['band_power'])} {d0[g]['band_if_no_hit']}"
                    + (f" [{_fmt_p(d0[g]['closure_subset']['power'])} {d0[g]['closure_subset']['band_if_no_hit']}]" if g in BOOK_GROUPS else "")
                    for g in d0) + " |")
                for T_ in pp:
                    if t in pp[T_]["news"]:
                        L.append(f"| {TNAME[t]} | {float(T_):.2f} | " + " | ".join(
                            f"{_fmt_p(pp[T_][g][t]['power'])} {pp[T_][g][t]['band']}"
                            + (f" [{_fmt_p(pp[T_][g][t]['subset_power'])} {pp[T_][g][t]['subset_band']}]" if g in BOOK_GROUPS else "")
                            for g in pp[T_]) + " |")
            L += ["", "B3's bands do not move between 6.52 and 7.5. B1's do: at 7.0 the class-unsure group falls from 'evidence "
                  "against' to 'too weak to decide' and its low-error items from 'closed' to 'evidence against'. Because the "
                  "frozen B1 threshold lets chance through, **the frozen B1 (whole) bands overstate what this scan shows**; the "
                  "rows at 7.0 are the ones to rely on until the threshold is calibrated again.", ""]
        L += ["### Best candidate per cipher (matcher)", ""]
        for t in TARGETS:
            b = max((M_["best"][f"{t}|{c}"] for c in CONVS[t]), key=lambda c: c["rz"])
            L.append(f"- {TNAME[t]}: rz {b['rz']} (z_ref {b['z_ref']}, {b['slips']:.0f} slips) at word {b['start']} of {b['id']} "
                     f"`{byid[b['id']]['ident'][:60]}`, {b['conv']}; decode `{b['decode'][:80]}`.")
        L += ["", "### Best candidate per cipher (exact pipeline, word and letter z)", ""]
        for t in TARGETS:
            ks = [k for k in X_["best"] if k.endswith("|" + t) and (k.startswith("word z") or k.startswith("letter z"))]
            if ks:
                k = max(ks, key=lambda k: X_["best"][k]["value"])
                b = X_["best"][k]
                L.append(f"- {TNAME[t]}: z {b['value']} ({k.rsplit('|', 1)[0]}) at start {b['start']} of {b['id']} "
                         f"`{byid[b['id']]['ident'][:60]}`; decode `{_decode_exact(b['id'], k, t, b['start'])}`.")
        L += ["", "### Highest value per group", "",
              "| Group | " + " | ".join(f"{TNAME[t]}: rz (threshold {mth[t]['rz_T_up95']:.2f})" for t in TARGETS) + " | "
              + " | ".join(f"{TNAME[t]}: exact z (threshold {Tz})" for t in TARGETS) + " |", "|---|" + "---|" * 6]
        for g in order + ["news", "all"]:
            L.append(f"| {gname(g)} | " + " | ".join(str(M_["group_max"].get(f"{t}|{g}", {}).get("rz", "-")) for t in TARGETS) + " | "
                     + " | ".join(str(X_["group_max"].get(f"{t}|{g}", {}).get("z", "-")) for t in TARGETS) + " |")
        L += ["", "## Bands", "",
              "From the matcher's control power (in brackets), by the frozen rule; the exact pipeline alone is 'too weak to "
              "decide' wherever its own power is below 0.50 (see the control table).", "",
              "| Group | Event rate | B3 | B1 part 2 | B1 (whole) |", "|---|---|---|---|---|"]
        for g in order + titles + ["news"]:
            tg = pw[g]["targets"]
            rate = pw[g]["rate"]
            rs = (_pct(rate["r"]) + ("" if rate.get("measured") else " (unmeasured)")) if rate.get("r") is not None else "-"
            L.append(f"| {gname(g)} | {rs} | " + " | ".join(f"{tg[t]['band_if_no_hit']} ({_fmt_p(tg[t]['band_power'])})" for t in TARGETS) + " |")
        L += ["", "Within the book groups, the items measured at 1.25% or less:", "",
              "| Group | Items (words) | B3 | B1 part 2 | B1 (whole) |", "|---|---|---|---|---|"]
        for g in BOOK_GROUPS:
            cs = {t: pw[g]["targets"][t]["closure_subset"] for t in TARGETS}
            L.append(f"| {gname(g)} | {cs['B3']['items']} ({cs['B3']['words']:,}) | "
                     + " | ".join(f"{cs[t]['band_if_no_hit']} ({_fmt_p(cs[t]['power'])})" for t in TARGETS) + " |")
        L += ["", "The bands are the frozen ones; they apply to a cipher and group in which no candidate survives the "
              "acceptance rule."]
        bad = [TNAME[t] for t, v in (posthoc_summary() or {}).items() if v["units_at_or_above_threshold"]]
        if bad:
            L += ["", f"**Caution for {', '.join(bad)}.** The post hoc check under Result shows that the frozen threshold lets "
                  "chance through, so the control power in these columns is counted at too easy a threshold. The table there "
                  "gives the bands at rz 7.0 and 7.5."]
        L.append("")
    # ----------------------------------------------------------------------- coverage
    L += ["## Coverage", "",
          f"- **Files**: {len(allrows):,} verified; {len(its):,} in the family ({len(news):,} newspaper issues, {len(books)} books "
          f"and pamphlets); {len(dropped)} dropped (listed in Step 0). One manifest row was not fetched (size or checksum "
          "mismatch; see the fetch log) and is not part of this workstream.",
          f"- **Words**: {sum(r['n1'] for r in its):,} (hyphenated = 1), {sum(r['n2'] for r in its):,} (hyphenated = 2); "
          f"{sum(r['nl'] for r in its):,} letters.",
          f"- **Too short for a target**: {sum(1 for r in its if not r['long']['B1'])} kept items have fewer than 2,906 words and "
          "are scanned for B3 only by the exact pipeline; the matcher scans an item for a target only where it has the "
          f"target's largest number + {MATCH_SLACK} words ({sum(1 for r in its if not r['matcher']['B3|hs1'])} items are left "
          f"out of the matcher's B3 pass and {sum(1 for r in its if not r['matcher']['B1|hs1'])} of its B1 passes).",
          "- **Conventions**: every start of every text; a hyphenated word as one word and as two (B3 in both pipelines; B1 "
          "part 2 in the exact pipeline; B1 part 2 and B1 as one word in the matcher); letter counts for B3 and B1 part 2.",
          "- **Not covered**: reading rules on units (printed lines, sections, entries, counts restarting per act or issue), "
          "which M8.36 ran; any reading of a newspaper page in its printed column order; the items of the manifest that "
          "were not approved or not fetched; key texts in other languages.",
          "- **Dates**: the family is what the catalog dates 1801-1822. The text layers show exceptions: one Hening volume is "
          "the Philadelphia printing of 1823, and the four volumes of the Board of Public Works reports name railroads, so "
          "they hold reports later than 1822. They are scanned and counted here; they add coverage outside the frame, not "
          "inside it."]
    cov = COVERED
    samp = jload(ROOT / "data/derived/m8_13/coverage_samples.json")["VA_1800_1820"]
    if cov:
        yes = {k: v for k, v in cov.items() if v[0] == "yes"}
        L.append(f"- **M8.13's sample of Virginia imprints** ({samp['frame']}; {len(samp['items'])} sampled records of "
                 f"{samp['frame_size']:,}): **{len(yes)} of {len(samp['items'])}** are now held and scanned in this family, at "
                 "the power of their group. Candidates were matched by title words and decided by eye from title, year and "
                 "place: " + "; ".join(f"{k} = {v[1]} ({v[2]})" for k, v in sorted(yes.items())) + ". Not counted: "
                 + "; ".join(f"{k} ({v[0]}: {v[2]})" for k, v in sorted(cov.items()) if v[0] != "yes")
                 + ". The sample holds no newspaper issue. A sampled record whose title is worded differently from the "
                 "catalog's could have been missed by the title match.")
    else:
        L.append(f"- **M8.13's sample of Virginia imprints** ({samp['frame']}; {len(samp['items'])} sampled records of "
                 f"{samp['frame_size']:,}): see `coverage` in the JSON.")
    L.append("")
    dev = DER / "deviations.md"
    L += ["## Deviations", "", dev.read_text().strip() if dev.exists() else "None after the freeze.", "",
          "## What would change the verdict", "",
          "- **A text of the newspapers in reading order.** The limit on the newspapers is the text layer, not the scan: the "
          "OCR reads across columns. The Internet Archive also serves word coordinates for these scans (the `_djvu.xml` and "
          "hOCR files; not fetched, so a new download to approve), from which columns can be rebuilt, or the page images can "
          "be read again with column segmentation. Either would have to bring the event rate down from about 10% as well.",
          "- **Clean copies for the unmeasured books.** The rates of the book groups rest on the items that have a clean copy "
          "or a second scan; a group's band moves with them.",
          "- **A candidate that survives A1-A7** in a later pass over the same texts (for example with unit reading rules) "
          "would replace the band of its group and cipher.", "",
          "## Files", "",
          "- Code: `beale/m844_virginia_imprints.py` (`step0`, `refs`, `ocr`, `xnull`, `mnull`, `controls`, `freeze`, `mark`, "
          "`xscan`, `mscan`, `a2`, `coverage`, `report`); runner `beale/m844_run.sh`.",
          "- `results/virginia_imprints.json`; `data/derived/virginia_imprints/` (untracked): `step0.json`, `streams/`, `refs/`, "
          "`ocr_windows.jsonl`, `news_hits.jsonl`, `ocr_books.jsonl`, `align/`, `xnull.json`, `mnull_<target>.{json,npz}`, "
          "`controls.part*.jsonl`, `frozen.json`, `scan/`, `run.log`.", ""]
    RES_MD.write_text("\n".join(L), encoding="utf-8")
    slim = [{k: v for k, v in r.items() if k not in ("head", "title", "author", "printer")} for r in allrows]   # titles: the manifest
    jdump({"status": L[0], "frozen": fz, "freeze_commit": commit, "real": summ, "a2": a2,
           "posthoc": posthoc_summary(), "posthoc_power": posthoc_power() if posthoc_summary() else None, "step0": {"items": slim}, "news_order_per_occurrence": news_order_stats()["per_occurrence"],
           "coverage": {"m8_13_VA_1800_1820": {"sample": len(samp["items"]), "frame_size": samp["frame_size"], "decided": COVERED,
                                                "covered": sum(1 for v in COVERED.values() if v[0] == "yes"),
                                                "candidates_file": "data/derived/virginia_imprints/coverage_candidates.json"}},
           "deviations": dev.read_text().strip() if dev.exists() else "None after the freeze."}, RES_JSON, indent=1)


def _ioc(dec):
    n = np.array([dec.count(chr(97 + i)) for i in range(26)], float)
    m = n.sum()
    return float((n * (n - 1)).sum() / max(1.0, m * (m - 1)))


def _fmt_p(p):
    return "-" if p is None else f"{p:.2f}"


def _decode_exact(tid, key, t, start):
    from beale.gutenberg_scan import TARGETS as GT
    S = streams(tid)
    W = S["let"] if key.startswith("letter") else (S["w2"] if "= 2" in key else S["w1"])
    idx = start - 1 + GT["quad"][t] - 1
    idx = idx[idx < len(W)]
    return _lt(W[idx][:80])


def cmd_report(args):
    write_report()
    print(RES_MD.read_text()[:1200])


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in ("step0", "refs", "ocr", "xnull", "mnull", "controls", "freeze", "mark", "xscan", "mscan", "a2", "report",
                 "coverage", "posthoc"):
        p = sp.add_parser(name)
        if name in ("mnull", "mscan", "controls", "posthoc"):
            p.add_argument("--targets", default=",".join(TARGETS))
        if name in ("controls", "xscan", "mscan", "ocr", "posthoc"):
            p.add_argument("--part", default="0/1")
        if name == "freeze":
            p.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)
    DER.mkdir(parents=True, exist_ok=True)
    return globals()["cmd_" + args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
