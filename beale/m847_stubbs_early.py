"""M8.47, ledger H265: Stubbs's *Select Charters*, 4th ed. (Oxford 1881), as a key; the 6th ed. (1888) as second copy.

Inputs (catalog S75, md5 verified in data/raw/stubbs_early.fetched.tsv; untrusted, so every process that reads them
runs with `python -I`):
  1881  data/raw/stubbs_early/row1/selectchartersot00stubrich_djvu.txt   (4th ed., 1881; primary)
  1888  data/raw/stubbs_early/row2/selectchartersot00stubiala_djvu.txt   (6th ed., 1888; second copy, A5)
Read only: M8.40's clean text of the 9th edition (data/derived/stubbs_select_charters/texts/row4.txt) for the
edition drift, and M8.38's clean McKechnie Latin (via m840_stubbs.mckechnie_texts).

M8.40's design and code (beale/m840_stubbs.py) are reused by import: its module globals (paths, copies) are rebound
to this workstream's files and its section finder is replaced by one that tolerates this OCR's misread headings.
m840_stubbs.py itself is not changed. Its accepted deviations 3 (pooled word-stream matcher null) and 4 (keys planted
at the primary copy's own rate against McKechnie; copy-vs-copy rate as a sensitivity arm) are adopted from the start,
with the matcher on words and letters (its deviations 1 and 2) and the alphabet-walk family separate.

Steps (all writes under data/derived/stubbs_early/ and results/stubbs_early.{md,json}):
  texts     clean each copy (running heads off, line-end hyphens joined), page map from the running heads
  sections  find the Articles, John 1215, Henry III 1216, 1217, 1225; their pages; Hammer's word and letter counts
  ocr       error against McKechnie (1215 charter, Articles), copy against copy (1881 vs 1888), and the word-level
            drift of each section from the 9th edition
  null G / mnull / controls G   calibration (beale/m847_run.sh: two worker processes, resumable, run.log)
  freeze    frozen.json + the report's pre-registration (then commit, before any real score)
  score     the real pass: B1, B1 part 2 (B1[206:], and B1[207:]), B3 on the 1881 copy; the 1888 copy for A5
  report    results/stubbs_early.{md,json}

    .venv/bin/python -I beale/m847_stubbs_early.py texts|sections|ocr|null G|mnull|controls G|freeze|score|report
`touch data/derived/stubbs_early/STOP` stops the calibration workers after the current unit.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import m840_stubbs as S40  # noqa: E402

OUT = ROOT / "data/derived/stubbs_early"
TEXTS = OUT / "texts"
RES_MD = ROOT / "results/stubbs_early.md"
RES_JSON = ROOT / "results/stubbs_early.json"
FROZEN = OUT / "frozen.json"
RAW = {"1881": ROOT / "data/raw/stubbs_early/row1/selectchartersot00stubrich_djvu.txt",
       "1888": ROOT / "data/raw/stubbs_early/row2/selectchartersot00stubiala_djvu.txt"}
NINTH = ROOT / "data/derived/stubbs_select_charters/texts/row4.txt"      # M8.40's 9th ed. (1913 printing): read only
NINTH_SEC = ROOT / "data/derived/stubbs_select_charters/sections.json"
PRIMARY, SECOND = "1881", "1888"
EDITION = {"1881": "4th ed., Oxford 1881", "1888": "6th ed., Oxford 1888"}

# ---- rebind M8.40's module globals to this workstream (its functions read them at call time)
S40.OUT, S40.TEXTS, S40.LOG, S40.STOP = OUT, TEXTS, OUT / "run.log", OUT / "STOP"
S40.RES_MD, S40.RES_JSON, S40.FROZEN, S40.RAW = RES_MD, RES_JSON, FROZEN, RAW
S40.PRIMARY, S40.SECOND = PRIMARY, SECOND
log, jdump, jload, load_text = S40.log, S40.jdump, S40.jload, S40.load_text


# =============================================================================== sections
_AD = r"A\.?\s?[DI][.,]?\s?"         # 'A.D.', 'AD.', 'A.D' and OCR variants


def _find(t, pat, start=0):
    m = re.compile(pat, re.I).search(t, start)
    if not m:
        raise ValueError(f"not found: {pat}")
    return m.start(), m.end()


def section_offsets(copy, t=None):
    """Char offsets (clean text) of the Magna Carta documents, tolerant of this OCR's misread headings
    ('AETICLES OF THE BAKOXS', 'OBDER FOR INQUIRY', 'FIKST CHARTER', 'HEXRY', 'CHABTER OP HESRY HI')."""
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
    o["h1225_start"], _ = _find(t, r"HE\w+\s+Dei gratia\s*\.\s*\.\s*\.", o["h1225_head"])
    _, o["h1225_pre_end"] = _find(t, r"Angliae\s*\.?\s*in\W*perpetuum\s*\.", o["h1225_start"])
    _, o["h1225_end"] = _find(t, r"anno re\w+ nostri nono\.", o["h1225_start"])
    return o


S40.section_offsets = section_offsets   # used by M8.40's keytexts_of, section_ranges, natural_maps

# (label, pattern in the raw djvu text, pattern it must follow)
_ADR = r"A\.?\s*[DI][.,]?\s*"      # the same in the raw text (two spaces between words)
PAGE_MARKS = (
    ("Articles of the Barons: heading", _ADR + r"1215\.?\s+A\w+\s+OF\s+THE\s+BA\w+(?=\.?\s+On\s+the\s+feast)", None),
    ("Articles of the Barons: Latin 'Ista sunt Capitula'", r"Ista\s+sunt\s+Capitula", None),
    ("Great Charter 1215: heading", _ADR + r"1215\.?\s+GREAT\s+CHARTER", r"Ista\s+sunt\s+Capitula"),
    ("Great Charter 1215: Latin 'JOHANNES Dei gratia'", r"JOHANNES\s+Dei\s+gratia", r"GREAT\s+CHARTER\s+OF\s+LIB"),
    ("First Charter of Henry III 1216: heading", _ADR + r"1216\.?\s+F\w+\s+CH\w+\s+O\w\s+H\w+", None),
    ("First Charter of Henry III 1216: Latin", r"HE\w{4,8}\s+Dei\s+gratia", _ADR + r"1216\.?\s+F\w+\s+CH\w+"),
    ("Second Charter of Henry III 1217: heading", _ADR + r"1217\.?\s+SECOND\s+CH\w+", None),
    ("Second Charter of Henry III 1217: Latin", r"HE\w{4,8}\s+Dei\s+gratia", _ADR + r"1217\.?\s+SECOND\s+CH\w+"),
    ("Third Charter of Henry III 1225: heading", _ADR + r"1225\.?\s+TH\w+\s+CH\w+\s+O\w\s+H\w+", None),
    ("Third Charter of Henry III 1225: Latin 'HENRICUS Dei gratia'", r"HE\w+\s+Dei\s+gratia\s+\.",
     _ADR + r"1225\.?\s+TH\w+\s+CH\w+"),
    ("Order for Inquiry 1215: heading (end of the first section range)", _ADR + r"1215\.?\s+\w+\s+FOR\s+INQUIRY",
     r"GREAT\s+CHARTER\s+OF\s+LIB"),
    ("Third Charter of Henry III 1225: last line (end of the second range)", r"anno\s+re\w+\s+nostri\s+nono",
     _ADR + r"1225\.?\s+TH\w+\s+CH\w+"),
)
HAMMER_PAGE = {"Articles of the Barons: heading": 284, "Great Charter 1215: Latin 'JOHANNES Dei gratia'": 292,
               "Third Charter of Henry III 1225: Latin 'HENRICUS Dei gratia'": 350}


def pages_of_sections(copy):
    raw = S40.read_raw(copy)
    P = {}
    for key, pat, after in PAGE_MARKS:
        ma = re.search(after, raw) if after else None
        if after and not ma:
            P[key] = {"raw_line": None, "page": None}
            continue
        s0 = ma.start() if ma else 0
        m = re.search(pat, raw[s0:])
        ln = raw[:s0 + m.start()].count("\n") if m else None
        P[key] = {"raw_line": ln, "page": S40.page_of_line(copy, ln) if ln is not None else None}
    return P


def contents_pages(copy):
    """The table of contents' page numbers for the documents (a check on the page map)."""
    raw = S40.read_raw(copy)
    out = {}
    for key, pat in (("Articles of the Barons", r"Articles\s+of\s+the\s+Barons[\s.]+(\d{3})"),
                     ("Great Charter of Liberties", r"Great\s+Charter\s+of\s+Liberties[\s.]+(\d{3})"),
                     ("First Charter of Henry III", r"First\s+Charter\s+of\s+Henry\s+III[\s.]+(\S{3,4})"),
                     ("Second Charter of Henry III", r"Second\s+Charter\s+of\s+Henry\s+III[\s.]+(\d{3})"),
                     ("Third Charter of Henry III", r"Third\s+Charter\s+of\s+Henry\s+III[\s.]+(\d{3})")):
        m = re.search(pat, raw[:60000])
        out[key] = m.group(1) if m else None
    return out


def span_fit(copy):
    """Hammer's letter counts on the same stretch of text: for his keytexts 2, 4a, 4b, the copy's words are aligned
    with the 9th edition's (difflib on lower-cased tokens) and the copy's letters are counted up to the word aligned
    with the 9th edition's word number N (Hammer's N). This removes the OCR's split and joined words from the
    comparison and leaves the edition's own spelling (abbreviated names, 'optinuimus') and any added words."""
    import difflib
    from beale.m6_keysearch import tokenize
    t, o = load_text(copy), section_offsets(copy)
    t9 = NINTH.read_text()
    o9 = section_offsets("ninth", t9)
    out = {}
    for k, a, nw in (("2", "jc_start", 363), ("4a", "art_ista", 344), ("4b", "art_post", 344)):
        b = "jc_end" if k == "2" else "art_end"
        w, w9 = tokenize(t[o[a]:o[b]]), tokenize(t9[o9[a]:o9[b]])
        sm = difflib.SequenceMatcher(None, [x.lower() for x in w], [x.lower() for x in w9], autojunk=False)
        j = None
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if j1 <= nw <= j2:
                j = i1 + (nw - j1 if tag == "equal" else (i2 - i1 if nw == j2 else 0))
                break
        L = lambda ws: sum(len(re.sub(r"[^A-Za-z]", "", x)) for x in ws)  # noqa: E731
        out[k] = {"words_here_for_9th_words": j, "letters_here": L(w[:j]) if j is not None else None,
                  "letters_9th": L(w9[:nw]), "hammer_letters": S40.HAMMER_STUBBS[int(k[0])][2]}
    return out


def cmd_sections():
    res = {}
    for copy in RAW:
        o = section_offsets(copy)
        kt = S40.keytexts_of(copy)
        res[copy] = {"offsets": o, "pages": pages_of_sections(copy), "contents": contents_pages(copy),
                     "span_fit": span_fit(copy),
                     "keytexts": {k: {kk: vv for kk, vv in v.items() if kk != "words"} for k, v in kt.items()}}
        log(f"sections {copy} span fit: {res[copy]['span_fit']}")
        for k, v in res[copy]["keytexts"].items():
            log(f"sections {copy} {k}: letters in Hammer's {v['hammer_words']} words {v['letters_in_hammer_words']} "
                f"(Hammer {v['hammer_letters']}); words to his letter count {v['words_to_hammer_letters']}")
        for k, v in res[copy]["pages"].items():
            log(f"sections {copy} {k}: page {v['page']}")
        log(f"sections {copy} contents: {res[copy]['contents']}")
    jdump(res, OUT / "sections.json")
    return res


# =============================================================================== OCR error and edition drift
SECS = (("Articles of the Barons", "art_ista", "art_end"), ("Great Charter 1215", "jc_start", "jc_end"),
        ("First Charter of Henry III 1216", "h1216_start", "h1216_end"),
        ("Second Charter of Henry III 1217", "h1217_start", "h1217_end"),
        ("Third Charter of Henry III 1225", "h1225_start", "h1225_end"))


def ninth_offsets():
    """Section offsets in M8.40's clean 9th-edition text (row4, the 1913 printing), found with the same finder."""
    t9 = NINTH.read_text()
    return t9, section_offsets("ninth", t9)


def _drift(a, b):
    from beale import edition_drift as ED
    summ, _ = ED.align_pair(a, b)
    lr, na, nb = S40.letter_align(a, b)
    return {"h1": S40._rates(summ["h1"]), "hs": S40._rates(summ["hs"]), "letters": lr,
            "words_a": summ["h1"]["n_words_a"], "words_b": summ["h1"]["n_words_b"]}


def cmd_ocr():
    """(i) each copy's 1215 charter and Articles against McKechnie's Latin (OCR plus edition drift), pooled per copy;
    (ii) 1881 against 1888 over the whole book (two scans; the sum of both copies' OCR error plus any revision
    between the 4th and 6th editions); (iii) each Magna Carta section of each copy against the 9th edition (M8.40's
    row4 text), and 1881 against 1888 section by section; (iv) 1881 against the 9th edition over the whole book."""
    from beale import edition_drift as ED
    mk = S40.mckechnie_texts()
    res = {"charters": {}, "copies": {}, "sections_vs_9th": {}, "sections_copies": {}}
    T = {c: load_text(c) for c in RAW}
    O = {c: section_offsets(c) for c in RAW}
    for copy in RAW:
        t, o = T[copy], O[copy]
        for name, a, b in (("1215 charter", t[o["jc_start"]:o["jc_end"]], mk["L1215"]),
                           ("Articles of the Barons", t[o["art_ista"]:o["art_end"]], mk["ART"])):
            d = _drift(a, b)
            res["charters"][f"{copy}|{name}"] = {**d, "words_stubbs": d["words_a"], "words_mckechnie": d["words_b"]}
            log(f"ocr {copy} {name}: words r {d['h1']['r']:.4f} g {d['h1']['g']:.4f}; letters r "
                f"{d['letters']['r']:.4f}")
    summ, _ = ED.align_pair(T["1881"], T["1888"])
    res["copies"]["h1"], res["copies"]["hs"] = S40._rates(summ["h1"]), S40._rates(summ["hs"])
    lr, _, _ = S40.letter_align(T["1881"], T["1888"])
    res["copies"]["letters"] = lr
    log(f"ocr copies 1881 vs 1888: words r {res['copies']['h1']['r']:.4f} g {res['copies']['h1']['g']:.4f}; "
        f"letters r {lr['r']:.4f}")
    res["pooled"] = {}
    for copy in RAW:
        for conv in ("h1", "hs", "letters"):
            rows = [v[conv] for k, v in res["charters"].items() if k.startswith(copy)]
            n = sum(r["n"] for r in rows)
            res["pooled"][f"{copy}|{conv}"] = {"n": n, "events": sum(r["events"] for r in rows),
                                               "r": sum(r["events"] for r in rows) / n,
                                               "g": sum(r["g"] * r["n"] for r in rows) / n}
    t9, o9 = ninth_offsets()
    res["ninth_offsets"] = o9
    for name, a0, b0 in SECS:
        for copy in RAW:
            d = _drift(T[copy][O[copy][a0]:O[copy][b0]], t9[o9[a0]:o9[b0]])
            res["sections_vs_9th"][f"{copy}|{name}"] = d
            log(f"drift {copy} vs 9th {name}: words {d['words_a']} vs {d['words_b']}; r {d['h1']['r']:.4f} "
                f"g {d['h1']['g']:.4f}; letters r {d['letters']['r']:.4f}")
        d = _drift(T["1881"][O["1881"][a0]:O["1881"][b0]], T["1888"][O["1888"][a0]:O["1888"][b0]])
        res["sections_copies"][name] = d
        log(f"drift 1881 vs 1888 {name}: words {d['words_a']} vs {d['words_b']}; r {d['h1']['r']:.4f}")
    summ, _ = ED.align_pair(T["1881"], t9)
    res["whole_vs_9th"] = {"h1": S40._rates(summ["h1"]), "words_a": summ["h1"]["n_words_a"],
                           "words_b": summ["h1"]["n_words_b"]}
    log(f"drift 1881 vs 9th, whole book: r {res['whole_vs_9th']['h1']['r']:.4f} in-runs "
        f"{res['whole_vs_9th']['h1']['in_runs']:.3f}")
    jdump(res, OUT / "ocr.json")
    return res


# =============================================================================== report (placeholder until written)
def write_report():
    from beale import m847_report as R
    R.write_report()


S40.write_report = write_report


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "texts":
        S40.cmd_texts()
    elif cmd == "sections":
        cmd_sections()
    elif cmd == "ocr":
        cmd_ocr()
    elif cmd == "null":
        S40.cmd_null(sys.argv[2].split(","))
    elif cmd == "controls":
        S40.cmd_controls(sys.argv[2].split(","))
    elif cmd == "mnull":
        S40.cmd_mnull()
    elif cmd == "freeze":
        S40.cmd_freeze()
    elif cmd == "score":
        S40.cmd_score()
    elif cmd == "report":
        write_report()
    else:
        raise SystemExit(__doc__)
