"""M8.48, ledger H266: Stubbs's *Select Charters*, 1st ed. (Oxford 1870), as a key.

Inputs (catalog S77, sizes and md5 in data/raw/stubbs_1870_{onb,bsb}.fetched.tsv; untrusted, so every process that
reads them runs with `python -I`):
  onb  data/raw/stubbs_early/row3/<00000001..00000556>.txt   Austrian National Library copy, plain-text OCR per page
                                                              (primary)
  bsb  data/raw/stubbs_early/row4/<1..586>.hocr              Bavarian State Library copy, hOCR per page (second
                                                              copy, A5)
Read only: M8.47's clean 1881 text (data/derived/stubbs_early/texts/1881.txt) and M8.40's 9th edition
(data/derived/stubbs_select_charters/texts/row4.txt) for the edition drift; M8.38's McKechnie Latin.

The design and code are M8.47's (beale/m847_stubbs_early.py), which are M8.40's (beale/m840_stubbs.py), reused by
import: M8.40's module globals (paths, copies) are rebound to this workstream's files after M8.47's import has bound
them to its own. Only the text builder is new, because the inputs are page files (plain text and hOCR) rather than
one djvu text: binding, flyleaves and end blanks outside the book (title page to the last printed page) are left
out, library stamps are dropped, each page's running head (its first block: page number, part, title) is dropped,
and line-end hyphens are joined across lines and pages. A variant with the running heads kept (`onb_heads`) is
built for the primary copy and scored in the real pass against the same thresholds (supplementary, no band).

Steps (all writes under data/derived/stubbs_1870/ and results/stubbs_1870.{md,json}):
  texts     clean each copy, page map from the running heads; title page check
  sections  the Articles, John 1215, Henry III 1216, 1217, 1225; their pages; Hammer's word and letter counts
  ocr       error against McKechnie, copy against copy (Vienna vs Munich), drift of each section from 1881 and 9th
  null G / mnull / controls G   calibration (beale/m848_run.sh: two worker processes, resumable, run.log)
  freeze    frozen.json + the report's pre-registration (then commit, before any real score)
  score     the real pass: B1, B1 part 2 (B1[206:], and B1[207:]), B3 on the Vienna copy; Munich for A5; the
            heads-kept variant as a supplement
  report    results/stubbs_1870.{md,json}

    .venv/bin/python -I beale/m848_stubbs_1870.py texts|sections|ocr|null G|mnull|controls G|freeze|score|report
`touch data/derived/stubbs_1870/STOP` stops the calibration workers after the current unit.
"""
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import m847_stubbs_early as M47  # noqa: E402  (binds S40 to M8.47's files; rebound below)
from beale import m840_stubbs as S40  # noqa: E402

OUT = ROOT / "data/derived/stubbs_1870"
TEXTS = OUT / "texts"
RES_MD = ROOT / "results/stubbs_1870.md"
RES_JSON = ROOT / "results/stubbs_1870.json"
FROZEN = OUT / "frozen.json"
RAWDIR = {"onb": ROOT / "data/raw/stubbs_early/row3", "bsb": ROOT / "data/raw/stubbs_early/row4"}
FETCHED = {"onb": ROOT / "data/raw/stubbs_1870_onb.fetched.tsv", "bsb": ROOT / "data/raw/stubbs_1870_bsb.fetched.tsv"}
T1881 = ROOT / "data/derived/stubbs_early/texts/1881.txt"     # M8.47's clean 4th-edition text: read only
PRIMARY, SECOND, HEADS = "onb", "bsb", "onb_heads"
EDITION = {"onb": "1st ed., Oxford 1870, Austrian National Library copy (Vienna)",
           "bsb": "1st ed., Oxford 1870, Bavarian State Library copy (Munich)"}

# ---- rebind M8.40's module globals to this workstream (its functions read them at call time)
S40.OUT, S40.TEXTS, S40.LOG, S40.STOP = OUT, TEXTS, OUT / "run.log", OUT / "STOP"
S40.RES_MD, S40.RES_JSON, S40.FROZEN, S40.RAW = RES_MD, RES_JSON, FROZEN, RAWDIR
S40.PRIMARY, S40.SECOND = PRIMARY, SECOND
S40._ST.clear()
log, jdump, jload, load_text = S40.log, S40.jdump, S40.jload, S40.load_text


# =============================================================================== page files
class _HOCR(HTMLParser):
    """hOCR page -> lines (text of each ocr_line, the spacing between ocrx_word spans kept); a blank line between
    blocks and paragraphs, as in the plain-text OCR of the other copy."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lines, self.cur, self.stack = [], None, []

    def handle_starttag(self, tag, attrs):
        cls = dict(attrs).get("class") or ""
        self.stack.append(cls)
        if cls in ("ocrx_block", "ocr_par", "ocr_carea"):
            self.lines.append("")
        elif cls == "ocr_line":
            self.cur = []

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        cls = self.stack.pop() if self.stack else ""
        if cls == "ocr_line" and self.cur is not None:
            self.lines.append(re.sub(r"\s+", " ", "".join(self.cur)).strip())
            self.cur = None

    def handle_data(self, d):
        if self.cur is not None:
            self.cur.append(d)


def page_files(copy):
    d = RAWDIR[copy]
    if copy == "onb":
        return sorted(d.glob("*.txt"))
    return sorted(d.glob("*.hocr"), key=lambda p: int(p.stem))


def page_lines(copy, f):
    raw = f.read_text(encoding="utf-8", errors="replace")
    if copy == "onb":
        return [ln.rstrip() for ln in raw.split("\n")]
    p = _HOCR()
    p.feed(raw)
    return p.lines


_PG = re.compile(r"^\[?\s*([0-9Il°oO]{1,3})\s*[.,]?\s*\]?$")
_ROM = re.compile(r"^[ivxlc]{1,7}\s*[.,]?$")
# library stamps and shelfmarks on the pages inside the book (title page of the Vienna copy: '119091- B')
STAMP = re.compile(r"119091\s*-?\s*B|NATIONALBIBLIOTHEK|Nationalbibliothek|Z25954000X|Staatsbibliothek|"
                   r"BIBLIOTHECA|MONACENSIS|Bayerische|München|Muenchen", re.I)


def _num(s):
    m = _PG.match(s)
    if not m or not re.search(r"\d", m.group(1)):
        return None
    return int(m.group(1).translate(str.maketrans("Il°oO", "11000")))


def split_head(lines):
    """The running head is the page's first block (lines up to the first blank line): at most 4 short lines, one of
    them a page number (arabic, or roman in the front matter). -> (first line, end line, printed number or None)."""
    i = next((k for k, ln in enumerate(lines) if ln.strip()), None)
    if i is None:
        return None
    j = i
    while j < len(lines) and lines[j].strip():
        j += 1
    blk = [ln.strip() for ln in lines[i:j]]
    if len(blk) > 4 or any(len(x) > 50 for x in blk):
        return None
    nums = [n for n in (_num(x) for x in blk) if n is not None]
    if nums or any(_ROM.match(x) for x in blk):
        return i, j, (nums[0] if nums else None)
    return None


CATALOGUE = re.compile(r"BOOKS\s+PRINTED\s+AT|CATALOGUE\s+OF\s+BOOKS")


def book_range(pages):
    """Title page (the first page with 'SELECT CHARTERS' and 'CLARENDON PRESS') to the last page with 40 or more
    letters before the publisher's catalog (bound in at the end of the Munich copy, dated January 1871, paged
    separately); everything outside is binding, flyleaves, the catalog and end blanks."""
    t0 = next(k for k, L in enumerate(pages)
              if re.search(r"SELECT\s+CHARTERS", " ".join(L)) and re.search(r"CLARENDON\s+PRESS", " ".join(L), re.I))
    cat = next((k for k in range(t0 + 100, len(pages)) if CATALOGUE.search(" ".join(pages[k]))), len(pages))
    t1 = max(k for k in range(t0, cat)
             if len(re.sub(r"[^A-Za-z]", "", " ".join(x for x in pages[k] if not STAMP.search(x)))) >= 40)
    return t0, t1


def build(copy, keep_heads=False):
    """-> clean text, page records [(file number, char offset of the page's first kept character, printed number
    read from the head or None)], counts."""
    files = page_files(copy)
    pages = [page_lines(copy, f) for f in files]
    t0, t1 = book_range(pages)
    pieces, n, recs = [], 0, []
    prev_hyph, gap = False, False
    n_heads = n_stamps = 0
    for k in range(t0, t1 + 1):
        L = pages[k]
        h = split_head(L)
        recs.append([k + 1, n, h[2] if h else None])
        if h:
            n_heads += 1
        gap, seen = False, False
        for i, ln in enumerate(L):
            if h and h[0] <= i < h[1] and not keep_heads:
                continue
            s = re.sub(r"\s+", " ", ln).strip()
            s = re.sub(r"([A-Za-z])- (?=[a-z])", r"\1-", s)   # the Vienna export puts a space after an in-word hyphen
            if s and STAMP.search(s):
                n_stamps += 1
                s = STAMP.sub(" ", s).strip()
            if not s:
                if seen:
                    gap = True
                continue
            seen = True
            if prev_hyph and not gap and s[0].islower():
                pieces[-1] = pieces[-1][:-1]
                n -= 1
                pieces.append(s)
                n += len(s)
            else:
                if pieces:
                    pieces.append(" ")
                    n += 1
                pieces.append(s)
                n += len(s)
            prev_hyph = bool(re.search(r"[A-Za-z]-$", s))
            gap = False
    text = "".join(pieces)
    return text, recs, {"files": len(files), "book_files": [t0 + 1, t1 + 1], "heads_found": n_heads,
                        "stamp_lines": n_stamps}


def page_numbers(recs):
    """Printed page of every file in the book: the chain of heads whose numbers rise with the file number (M8.40's
    page_chain), then each file takes the page of the chain head before it plus the files between (a plate or a
    blank leaf without a number shifts this by one until the next head)."""
    heads = [(r[0], r[2], "") for r in recs if r[2] is not None]
    chain = S40.page_chain(heads)
    out = {}
    for fno, _, _ in recs:
        above = [(f, p) for f, p in chain if f <= fno]
        below = [(f, p) for f, p in chain if f > fno]
        if above:
            out[fno] = above[-1][1] + (fno - above[-1][0])
        elif below:
            out[fno] = below[0][1] - (below[0][0] - fno)
        else:
            out[fno] = None
    return out, chain


def page_of_offset(copy, off):
    """(file number, printed page) of a char offset in the clean text."""
    pm = jload(TEXTS / f"{copy}.pages.json")
    recs = pm["recs"]
    j = max(i for i, r in enumerate(recs) if r[1] <= off)
    fno = recs[j][0]
    return fno, pm["printed"].get(str(fno))


def title_page(copy):
    pages = [page_lines(copy, f) for f in page_files(copy)]
    t0, _ = book_range(pages)
    txt = re.sub(r"\s+", " ", " ".join(x for x in pages[t0] if x.strip()))
    return {"file": t0 + 1, "text": STAMP.sub("[stamp]", txt),
            "date_1870": bool(re.search(r"M\s*\.?\s*DCCC\s*\.?\s*LXX\b(?!\s*[IVX])", txt)),
            "no_edition_statement": not re.search(r"(second|third|fourth|new)\s+edition|edition", txt, re.I)}


def cmd_texts():
    from beale.letter_scan import letter_stream
    from beale.m6_keysearch import tokenize
    info = {}
    TEXTS.mkdir(parents=True, exist_ok=True)
    for copy, src, keep in ((PRIMARY, PRIMARY, False), (SECOND, SECOND, False), (HEADS, PRIMARY, True)):
        text, recs, cnt = build(src, keep_heads=keep)
        printed, chain = page_numbers(recs)
        (TEXTS / f"{copy}.txt").write_text(text)
        jdump({"recs": recs, "printed": printed, "chain": chain}, TEXTS / f"{copy}.pages.json")
        nb = sum(int(p.stat().st_size) for p in page_files(src))
        info[copy] = {**cnt, "bytes": nb, "running_heads_dropped": 0 if keep else cnt["heads_found"],
                      "page_chain": len(chain), "first_page": chain[0][1], "last_page": chain[-1][1],
                      "words_h1": len(tokenize(text)), "words_hs": len(tokenize(text, True)),
                      "letters": int(len(letter_stream(text))),
                      "off_chain_heads": [[r[0], r[2], printed.get(r[0])] for r in recs
                                          if r[2] is not None and printed.get(r[0]) != r[2]][:60]}
        if copy != HEADS:
            info[copy]["title_page"] = title_page(src)
        log(f"texts {copy}: " + str({k: v for k, v in info[copy].items() if k not in ('off_chain_heads', 'title_page')}))
    jdump(info, TEXTS / "texts.json")
    return info


# =============================================================================== sections
_AD = M47._AD
_find = M47._find
_M47_FINDER = M47.section_offsets


def section_offsets(copy, t=None):
    """M8.47's tolerant finder for its own texts ('1881', 'ninth'); for the 1870 copies the same finder with three
    patterns loosened for this edition's OCR: the elided 1225 preamble is printed 'HENRICUS Dei gratia.. et
    emendationem' (Vienna) or 'HENRICUS Dei gratia et emendationem' (Munich), the 1225 preamble ends 'Angliae, in
    perpetuum.' and the charter 'anno regni nostri nono .-'."""
    if copy in ("1881", "1888", "ninth"):
        return _M47_FINDER(copy, t)
    t = load_text(copy) if t is None else t
    o = {}
    o["art_ista"], _ = _find(t, r"Ista sunt Capitula quae Barones")
    o["art_post"], _ = _find(t, r"1\.\s*Post decessum antecessorum", o["art_ista"])
    o["mc_head"], _ = _find(t, _AD + r"1215[.,]?\s+GREAT\s+CH\w+\s+OF\s+LIBERTIES", o["art_ista"])
    o["art_end"] = o["mc_head"]
    o["jc_start"], _ = _find(t, r"JOHANNES Dei gratia rex Angliae", o["mc_head"])
    o["jc_end"], _ = _find(t, _AD + r"1215[.,]?\s+\w+\s+FOR\s+INQUIRY", o["jc_start"])
    o["h1216_head"], _ = _find(t, _AD + r"1216[.,]?\s+F\w+\s+CH\w+\s+O\w\s+H\w+\s+[IiHl]{2,3}\b", o["jc_end"])
    o["h1216_start"], _ = _find(t, r"HE\w{4,8}\s+Dei gratia", o["h1216_head"])
    o["h1217_head"], _ = _find(t, _AD + r"1217[.,]?\s+SECOND\s+CH\w+\s+O\w\s+H\w+", o["h1216_start"])
    o["h1216_end"] = o["h1217_head"]
    o["h1217_start"], _ = _find(t, r"HE\w{4,8}\s+Dei gratia", o["h1217_head"])
    _, o["h1217_pre_end"] = _find(t, r"emendationem regni nostri", o["h1217_start"])
    o["h1217_end"], _ = _find(t, _AD + r"1217[.,]?\s+CH\w+\s+O\w\s+THE\s+FOREST", o["h1217_start"])
    o["h1225_head"], _ = _find(t, _AD + r"1225[.,]?\s+TH\w+\s+CH\w+\s+O\w\s+H\w+", o["h1217_start"])
    o["h1225_start"], _ = _find(t, r"HE\w+\s+Dei gratia[\s.]*et\s+emendationem", o["h1225_head"])
    _, o["h1225_pre_end"] = _find(t, r"Angliae\s*[.,]?\s*in\W*perpetuum\s*\.", o["h1225_start"])
    _, o["h1225_end"] = _find(t, r"anno re\w+ nostri nono\s*\.", o["h1225_start"])
    return o


S40.section_offsets = section_offsets
M47.section_offsets = section_offsets    # M8.47's span_fit and ninth_offsets look it up in their own module

PAGE_MARKS = (
    ("Articles of the Barons: heading", r"A\.?\s?[DI][.,]?\s?12\.?15[.,]?\s+A\w+\s+OF\s+THE\s+BA\w+", None),
    ("Articles of the Barons: Latin 'Ista sunt Capitula'", r"Ista\s+sunt\s+Capitula", None),
    ("Great Charter 1215: heading", r"A\.?\s?[DI][.,]?\s?1215[.,]?\s+GREAT\s+CH\w+", "art_ista"),
    ("Great Charter 1215: Latin 'JOHANNES Dei gratia'", None, "jc_start"),
    ("First Charter of Henry III 1216: heading", None, "h1216_head"),
    ("First Charter of Henry III 1216: Latin", None, "h1216_start"),
    ("Second Charter of Henry III 1217: heading", None, "h1217_head"),
    ("Second Charter of Henry III 1217: Latin", None, "h1217_start"),
    ("Third Charter of Henry III 1225: heading", None, "h1225_head"),
    ("Third Charter of Henry III 1225: Latin 'HENRICUS Dei gratia'", None, "h1225_start"),
    ("Order for Inquiry 1215: heading (end of the first section range)", None, "jc_end"),
    ("Third Charter of Henry III 1225: last line (end of the second range)", None, "h1225_end"),
)
P1881 = {"Articles of the Barons: heading": 289, "Articles of the Barons: Latin 'Ista sunt Capitula'": 290,
         "Great Charter 1215: heading": 296, "Great Charter 1215: Latin 'JOHANNES Dei gratia'": 296,
         "First Charter of Henry III 1216: heading": 339, "First Charter of Henry III 1216: Latin": 340,
         "Second Charter of Henry III 1217: heading": 344, "Second Charter of Henry III 1217: Latin": 344,
         "Third Charter of Henry III 1225: heading": 353,
         "Third Charter of Henry III 1225: Latin 'HENRICUS Dei gratia'": 353,
         "Order for Inquiry 1215: heading (end of the first section range)": 306,
         "Third Charter of Henry III 1225: last line (end of the second range)": 354}
P9TH = {"Articles of the Barons: heading": 284, "Articles of the Barons: Latin 'Ista sunt Capitula'": 285,
        "Great Charter 1215: heading": 291, "Great Charter 1215: Latin 'JOHANNES Dei gratia'": 292,
        "Second Charter of Henry III 1217: Latin": 344, "Third Charter of Henry III 1225: heading": 349,
        "Third Charter of Henry III 1225: Latin 'HENRICUS Dei gratia'": 350}


def pages_of_sections(copy):
    t, o = load_text(copy), section_offsets(copy)
    P = {}
    for key, pat, ref in PAGE_MARKS:
        if pat:
            s0 = o[ref] if ref else 0
            m = re.compile(pat, re.I).search(t, s0)
            off = m.start() if m else None
        else:
            off = o[ref]
        fno, pg = page_of_offset(copy, off) if off is not None else (None, None)
        P[key] = {"offset": off, "file": fno, "page": pg}
    return P


def cmd_sections():
    res = {}
    for copy in (PRIMARY, SECOND, HEADS):
        o = section_offsets(copy)
        kt = S40.keytexts_of(copy)
        res[copy] = {"offsets": o, "pages": pages_of_sections(copy), "span_fit": M47.span_fit(copy),
                     "keytexts": {k: {kk: vv for kk, vv in v.items() if kk != "words"} for k, v in kt.items()}}
        log(f"sections {copy} span fit: {res[copy]['span_fit']}")
        for k, v in res[copy]["keytexts"].items():
            log(f"sections {copy} {k}: letters in Hammer's {v['hammer_words']} words {v['letters_in_hammer_words']} "
                f"(Hammer {v['hammer_letters']}); words to his letter count {v['words_to_hammer_letters']}; "
                f"first words: {v['first_words']}")
        for k, v in res[copy]["pages"].items():
            log(f"sections {copy} {k}: file {v['file']} page {v['page']}")
    # Hammer's keytexts: are they the same words in 1870 as in 1881? (word-level comparison of the cut keytexts)
    import difflib
    k70, k81 = S40.keytexts_of(PRIMARY), None
    S40_TEXTS = S40.TEXTS
    try:
        S40.TEXTS = T1881.parent
        k81 = S40.keytexts_of("1881")
    finally:
        S40.TEXTS = S40_TEXTS
    cmp = {}
    for k in S40.KEYTEXTS:
        a = [x.lower() for x in k70[k]["words"]]
        b = [x.lower() for x in k81[k]["words"]]
        sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
        diffs = [(tag, " ".join(k70[k]["words"][i1:i2]), " ".join(k81[k]["words"][j1:j2]))
                 for tag, i1, i2, j1, j2 in sm.get_opcodes() if tag != "equal"]
        cmp[k] = {"ratio": sm.ratio(), "same_words": sum(i2 - i1 for tag, i1, i2, _, _ in sm.get_opcodes()
                                                           if tag == "equal"), "n": len(a), "diffs": diffs[:40]}
        log(f"keytext {k} 1870 vs 1881: {cmp[k]['same_words']}/{cmp[k]['n']} words the same; {len(diffs)} diffs")
    res["keytexts_vs_1881"] = cmp
    jdump(res, OUT / "sections.json")
    return res


# =============================================================================== OCR error and edition drift
SECS = M47.SECS


def cmd_ocr():
    """(i) each copy's 1215 charter and Articles against McKechnie's Latin (OCR plus edition drift), pooled per copy;
    (ii) Vienna against Munich over the whole book (two scans of one edition: the sum of both copies' OCR error);
    (iii) each Magna Carta section of each copy against the 1881 text (M8.47) and the 9th edition (M8.40), and
    Vienna against Munich section by section; (iv) Vienna against 1881 over the whole book."""
    from beale import edition_drift as ED
    mk = S40.mckechnie_texts()
    res = {"charters": {}, "copies": {}, "sections_vs_1881": {}, "sections_vs_9th": {}, "sections_copies": {}}
    T = {c: load_text(c) for c in (PRIMARY, SECOND)}
    O = {c: section_offsets(c) for c in T}
    for copy in T:
        t, o = T[copy], O[copy]
        for name, a, b in (("1215 charter", t[o["jc_start"]:o["jc_end"]], mk["L1215"]),
                           ("Articles of the Barons", t[o["art_ista"]:o["art_end"]], mk["ART"])):
            d = M47._drift(a, b)
            res["charters"][f"{copy}|{name}"] = {**d, "words_stubbs": d["words_a"], "words_mckechnie": d["words_b"]}
            log(f"ocr {copy} {name}: words r {d['h1']['r']:.4f} g {d['h1']['g']:.4f}; letters r "
                f"{d['letters']['r']:.4f}")
    summ, _ = ED.align_pair(T[PRIMARY], T[SECOND])
    res["copies"]["h1"], res["copies"]["hs"] = S40._rates(summ["h1"]), S40._rates(summ["hs"])
    lr, _, _ = S40.letter_align(T[PRIMARY], T[SECOND])
    res["copies"]["letters"] = lr
    log(f"ocr copies onb vs bsb: words r {res['copies']['h1']['r']:.4f} g {res['copies']['h1']['g']:.4f}; "
        f"letters r {lr['r']:.4f} g {lr['g']:.4f}")
    res["pooled"] = {}
    for copy in T:
        for conv in ("h1", "hs", "letters"):
            rows = [v[conv] for k, v in res["charters"].items() if k.startswith(copy + "|")]
            n = sum(r["n"] for r in rows)
            res["pooled"][f"{copy}|{conv}"] = {"n": n, "events": sum(r["events"] for r in rows),
                                               "r": sum(r["events"] for r in rows) / n,
                                               "g": sum(r["g"] * r["n"] for r in rows) / n}
    t81 = T1881.read_text()
    o81 = section_offsets("1881", t81)
    t9, o9 = M47.ninth_offsets()
    res["offsets_1881"], res["offsets_9th"] = o81, o9
    for name, a0, b0 in SECS:
        for copy in T:
            sa = T[copy][O[copy][a0]:O[copy][b0]]
            d = M47._drift(sa, t81[o81[a0]:o81[b0]])
            res["sections_vs_1881"][f"{copy}|{name}"] = d
            d9 = M47._drift(sa, t9[o9[a0]:o9[b0]])
            res["sections_vs_9th"][f"{copy}|{name}"] = d9
            log(f"drift {copy} vs 1881 {name}: words {d['words_a']} vs {d['words_b']}; r {d['h1']['r']:.4f} "
                f"g {d['h1']['g']:.4f}; letters r {d['letters']['r']:.4f}; vs 9th r {d9['h1']['r']:.4f}")
        d = M47._drift(T[PRIMARY][O[PRIMARY][a0]:O[PRIMARY][b0]], T[SECOND][O[SECOND][a0]:O[SECOND][b0]])
        res["sections_copies"][name] = d
        log(f"drift onb vs bsb {name}: words {d['words_a']} vs {d['words_b']}; r {d['h1']['r']:.4f}")
    summ, _ = ED.align_pair(T[PRIMARY], t81)
    res["whole_vs_1881"] = {"h1": S40._rates(summ["h1"]), "words_a": summ["h1"]["n_words_a"],
                            "words_b": summ["h1"]["n_words_b"]}
    log(f"drift onb vs 1881, whole book: r {res['whole_vs_1881']['h1']['r']:.4f} in-runs "
        f"{res['whole_vs_1881']['h1']['in_runs']:.3f}")
    jdump(res, OUT / "ocr.json")
    return res


def section_diffs(copy=PRIMARY, against="1881"):
    """Word-level differences (difflib on lower-cased tokens) between this copy's sections and the 1881 text: the
    list a reader checks to tell edition changes from OCR misreads."""
    import difflib
    from beale.m6_keysearch import tokenize
    t, o = load_text(copy), section_offsets(copy)
    tb = T1881.read_text() if against == "1881" else load_text(against)
    ob = section_offsets(against, tb)
    out = {}
    for name, a0, b0 in SECS:
        a, b = tokenize(t[o[a0]:o[b0]]), tokenize(tb[ob[a0]:ob[b0]])
        sm = difflib.SequenceMatcher(None, [x.lower() for x in a], [x.lower() for x in b], autojunk=False)
        out[name] = [(tag, " ".join(a[i1:i2]), " ".join(b[j1:j2])) for tag, i1, i2, j1, j2 in sm.get_opcodes()
                     if tag != "equal"]
    return out


def cmd_diffs():
    res = {"onb_vs_1881": section_diffs(PRIMARY, "1881"), "onb_vs_bsb": section_diffs(PRIMARY, SECOND)}
    jdump(res, OUT / "section_diffs.json")
    for k, v in res.items():
        for name, d in v.items():
            log(f"diffs {k} {name}: {len(d)}")
    return res


# =============================================================================== extra control arm (sensitivity)
def letter_hi_rate():
    """The Vienna copy's letter error against M8.47's 1881 text, pooled over the five Magna Carta sections: OCR of
    both scans plus any edition change, so an upper bound on this copy's own letter error (the frozen letter rate,
    Vienna vs Munich, is a lower one if the two OCR runs share an engine's habits)."""
    o = jload(OUT / "ocr.json")
    rows = [v["letters"] for k, v in o["sections_vs_1881"].items() if k.startswith(PRIMARY + "|")]
    n = sum(r["n"] for r in rows)
    return {"r": sum(r["events"] for r in rows) / n, "g": sum(r["g"] * r["n"] for r in rows) / n, "n": n}


def cmd_controls_extra(groups, n_tr=50):
    """Arm 'letter_hi': letter-count keys planted as M8.40's 'letter' arm but re-noised at letter_hi_rate();
    appended to controls_<group>.jsonl (resumable), so M8.40's power() scores it with the frozen thresholds."""
    from beale.m6_keysearch import slide_scores
    T = S40.all_targets()
    S = S40.streams(PRIMARY)
    rr = letter_hi_rate()
    for g in groups:
        f = OUT / f"controls_{g}.jsonl"
        if "letter_hi" in {r["arm"] for r in S40.jl(f)}:
            continue
        if S40.STOP.exists():
            log(f"controls_extra {g}: STOP")
            return
        t0 = S40.time.time()
        shp = T[S40.POWER_SHAPE[g]]
        nmax = int(shp.max())
        rng = np.random.default_rng(S40.seed_of("ctrl", g, "letter_hi"))
        W0, rows = S["L"], []
        for _ in range(n_tr):
            p0 = int(rng.integers(0, len(W0) - nmax - 60))
            c, span = S40.plant(W0, p0, shp, rng)
            if p0 + span >= len(W0):
                continue
            Wn, pos = S40.stream_noise(W0, rr["r"], rr["g"], rng)
            s_true = int(pos[p0])
            sc = slide_scores(Wn, c, S40.p4("en"))
            z, b = S40.z_near(sc, s_true)
            row = {"z": z, "start": s_true, "best": b,
                   "z_top": round(float((sc.max() - sc.mean()) / (sc.std() + 1e-12)), 3)}
            row["m_zref"], row["m_zref_any"] = S40.matcher_at(Wn, c, s_true, sc)
            rows.append(row)
        with open(f, "a") as fo:
            fo.write(json.dumps({"group": g, "arm": "letter_hi", "family": "whole", "stream": "L", "rows": rows,
                                 "rate": rr}) + "\n")
        log(f"controls_extra {g} letter_hi: {len(rows)} rows at r {rr['r']:.4f} g {rr['g']:.4f} "
            f"({S40.time.time() - t0:.0f}s)")
    log(f"controls_extra {','.join(groups)}: done")


# =============================================================================== the real pass, supplement
def cmd_score_heads():
    """The heads-kept variant of the Vienna copy, every family, against the frozen thresholds (supplementary)."""
    fz = jload(FROZEN)
    if fz is None:
        raise SystemExit("no frozen.json")
    T = S40.all_targets()
    copy = HEADS
    ranges = S40.section_ranges(copy)
    keytexts, cl = S40.protocol_setup(copy)
    ref = S40.protocol_ref(copy, T)
    S = S40.streams(copy)
    out = {"scored_at": S40.now(), "copy": copy, "groups": {}}
    for g in S40.GROUPS:
        th = fz["thresholds"][g]
        r = S40.scan_group(copy, g, T, ranges, keytexts, cl, ref)
        mt = S40.MATCH_T[list(S40.GROUPS).index(g)]
        mres = {st: S40.matcher_scan(S[st], T[mt])[3] for st in S40.MATCH_ST}
        best = {"slide": {"z": r["max_whole"], "thr": th["slide"]["thr"]},
                "sec": {"z": r["max_sec"], "thr": th["sec"]["thr"]},
                "proto": {"z": r["max_proto"], "thr": th["proto"]["thr"]},
                "alpha": {"z": r["max_alpha"], "thr": th["alpha"]["thr"]}}
        tb = th["matcher"]["by_stream"]
        mb = max(mres, key=lambda k: mres[k]["rz"] - tb[k])
        best["matcher"] = {"z": mres[mb]["rz"], "thr": tb[mb], "stream": mb, "all": mres}
        for f, v in best.items():
            v["crosses"] = bool(v["z"] is not None and (any(mres[k]["rz"] >= tb[k] for k in mres) if f == "matcher"
                                                        else v["z"] >= v["thr"]))
        out["groups"][g] = best
        log(f"score {copy} {g}: " + "; ".join(f"{f} {v['z']:.2f} vs {v['thr']:.2f}" for f, v in best.items()))
    jdump(out, OUT / "real_heads.json")
    write_report()
    return out


# =============================================================================== triage of a crossing
def _alpha_profile(W, c, seed=0, n_shuffle=8, max_bad=0.05):
    """alpha_keysearch.scan's statistic at every start: (excess, prose-ok mask)."""
    from beale import alpha_keysearch as AK
    c = np.asarray(c, np.int64)
    sc = AK.slide_alpha(W, c)
    rng = np.random.default_rng(seed)
    base = np.mean([AK.slide_alpha(W, rng.permutation(c)) for _ in range(n_shuffle)], axis=0)
    ok = AK._bad_fraction(AK.nonprose_mask(W), c) <= max_bad
    return sc - base, ok, sc


def _z_at(W, c, s0, win=S40.WIN):
    """z (as alpha_scan) of the best start within win of word s0 (1-based), and the step rate there."""
    ex, ok, sc = _alpha_profile(np.ascontiguousarray(W, np.int64), c)
    m, sd = ex[ok].mean(), ex[ok].std() + 1e-12
    lo, hi = max(0, s0 - 1 - win), min(len(ex), s0 + win)
    v = np.where(ok[lo:hi], ex[lo:hi], -9.0)
    b = lo + int(np.argmax(v))
    return {"start": b + 1, "z": round(float((ex[b] - m) / sd), 3), "step_rate": round(float(sc[b]), 4),
            "excess": round(float(ex[b]), 4), "prose_ok": bool(ok[b])}


def _word_start(copy_text, phrase, hs):
    from beale.m6_keysearch import tokenize
    i = copy_text.find(phrase)
    return None if i < 0 else len(tokenize(copy_text[:i], hs)) + 1, i


def cmd_triage():
    """The alpha-walk crossing for B1 part 2 (B1[207:], Vienna, words h1, start 181170) through acceptance rule B:
    tags and span (A4), held-out halves at the same start, the Munich copy (A5) and the 1881 edition at the same
    passage (a third copy of the text)."""
    from beale.m6_keysearch import word_initials
    T = S40.all_targets()
    c = np.asarray(T["B1p2_207"], np.int64)
    phrase = "ipsi diligenter, studiose et corditer laborent"
    out = {"target": "B1p2_207", "phrase": phrase, "copies": {}}
    texts = {PRIMARY: load_text(PRIMARY), SECOND: load_text(SECOND), "1881": T1881.read_text()}
    for copy, t in texts.items():
        row = {}
        for st, hs in (("w1", False), ("ws", True)):
            s0, off = _word_start(t, phrase, hs)
            W = word_initials(t, hs)
            row[st] = {"word": s0, **_z_at(W, c, s0), "halves": [
                _z_at(W, c[:len(c) // 2], s0), _z_at(W, c[len(c) // 2:], s0)]}
        if copy in (PRIMARY, SECOND):
            row["page"] = page_of_offset(copy, off)
        out["copies"][copy] = row
        log(f"triage {copy}: " + "; ".join(f"{st} z {v['z']:.2f} at {v['start']} (halves {v['halves'][0]['z']:.2f}, "
                                            f"{v['halves'][1]['z']:.2f})" for st, v in row.items() if st != "page"))
    thr = jload(FROZEN)["thresholds"]["B1p2"]["alpha"]["thr"]
    out["threshold"] = thr
    jdump(out, OUT / "triage.json")
    write_report()
    return out


# =============================================================================== report
def write_report():
    from beale import m848_report as R
    R.write_report()


S40.write_report = write_report


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "texts":
        cmd_texts()
    elif cmd == "sections":
        cmd_sections()
    elif cmd == "ocr":
        cmd_ocr()
    elif cmd == "diffs":
        cmd_diffs()
    elif cmd == "null":
        S40.cmd_null(sys.argv[2].split(","))
    elif cmd == "controls":
        S40.cmd_controls(sys.argv[2].split(","))
    elif cmd == "controls_extra":
        cmd_controls_extra(sys.argv[2].split(","))
    elif cmd == "mnull":
        S40.cmd_mnull()
    elif cmd == "freeze":
        S40.cmd_freeze()
    elif cmd == "score":
        S40.cmd_score()
        cmd_score_heads()
    elif cmd == "triage":
        cmd_triage()
    elif cmd == "report":
        write_report()
    else:
        raise SystemExit(__doc__)
