"""Stubbs's Select Charters, the 2nd-edition text (labeled 1874): its Magna Carta sections against the 1870 1st ed.
(M8.48) and the 1881 4th ed. (M8.47), word by word. A check, not a key scan: a full scan follows only if the
wording differs from both.

    .venv/bin/python -I beale/stubbs1874_compare.py

Reads data/raw/stubbs_early/row5/selectedcharters0002will_djvu.txt (S78), M8.47's and M8.48's clean texts (read
only); writes data/derived/stubbs_1874/ and results/stubbs_1874_drift.{md,json}. Reuses M8.40's text builder,
M8.47's and M8.48's section finders and drift measures, and difflib on M6 tokens.
"""
import difflib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from beale import m840_stubbs as S40
from beale import m847_stubbs_early as M47
from beale import m848_stubbs_1870 as M48
from beale import edition_drift as ED
from beale.m6_keysearch import tokenize

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/raw/stubbs_early/row5/selectedcharters0002will_djvu.txt"
OUT = ROOT / "data/derived/stubbs_1874"
RES = ROOT / "results/stubbs_1874_drift"
T1881 = ROOT / "data/derived/stubbs_early/texts/1881.txt"
T1870 = ROOT / "data/derived/stubbs_1870/texts/onb.txt"


_AD = r"A\.?\s?[DI][.,]?\s?"
_f = M47._find


def offsets_1874(t):
    """M8.47's anchors, loosened for this scan's small-capital headings ('Grear Caarter or LIBERTIES', 'Orprr ror
    Inquiry', 'First Cuarrer or Henry ITI', 'Suconp CHARTER or Henry IIL', 'Carrer or Tue Forest', 'Tuirp Cuarrer
    or Henry III'); the Latin anchors are M8.47's."""
    o = {}
    o["art_ista"], _ = _f(t, r"Ista sunt Capitula quae Barones")
    o["art_post"], _ = _f(t, r"1\.\s*Post decessum antecessorum", o["art_ista"])
    o["mc_head"], _ = _f(t, _AD + r"1215[.,]?\s+Gr\w+\s+C\w+\s+\w+\s+LIBERTIES", o["art_ista"])
    o["art_end"] = o["mc_head"]
    o["jc_start"], _ = _f(t, r"JOHANNES Dei gratia rex Angliae", o["mc_head"])
    o["jc_end"], _ = _f(t, _AD + r"1215[.,]?\s+\w+\s+\w+\s+Inquiry", o["jc_start"])
    o["h1216_head"], _ = _f(t, _AD + r"1216[.,]?\s+First\s+C\w+\s+\w+\s+Henry", o["jc_end"])
    o["h1216_start"], _ = _f(t, r"Dei gratia rex Angliae", o["h1216_head"])
    o["h1216_start"] = t.rfind(" ", 0, o["h1216_start"] - 1) + 1          # back to the king's name
    o["h1217_head"], _ = _f(t, _AD + r"1217[.,]?\s+S\w+\s+CHARTER\s+\w+\s+Henry", o["h1216_start"])
    o["h1216_end"] = o["h1217_head"]
    o["h1217_start"], _ = _f(t, r"\w{5,9},?\s+Dei gratia", o["h1217_head"])
    _, o["h1217_pre_end"] = _f(t, r"emendationem regni nostri", o["h1217_start"])
    o["h1217_end"], _ = _f(t, _AD + r"1217[.,]?\s+C\w+\s+\w+\s+T\w+\s+Forest", o["h1217_start"])
    o["h1225_head"], _ = _f(t, _AD + r"1225[.,]?\s+T\w+\s+C\w+\s+\w+\s+Henry", o["h1217_start"])
    o["h1225_start"], _ = _f(t, r"Henricus Dei gratia[\s.]*et\s+emendationem", o["h1225_head"])
    _, o["h1225_pre_end"] = _f(t, r"Angliae\W*in\W*perpetuum\s*\.", o["h1225_start"])
    _, o["h1225_end"] = _f(t, r"anno re\w+ nostri nono\s*\.", o["h1225_start"])
    return o


def offsets(t):
    return offsets_1874(t), "M8.47 anchors, headings loosened for this OCR"


def diffs(a, b):
    ta, tb = tokenize(a), tokenize(b)
    sm = difflib.SequenceMatcher(None, [x.lower() for x in ta], [x.lower() for x in tb], autojunk=False)
    return [(tag, " ".join(ta[i1:i2]), " ".join(tb[j1:j2])) for tag, i1, i2, j1, j2 in sm.get_opcodes()
            if tag != "equal"]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    raw = RAW.read_text(encoding="utf-8", errors="replace")
    t74, dropped = S40.build_text(raw)
    (OUT / "1874.txt").write_text(t74)
    t81, t70 = T1881.read_text(), T1870.read_text()
    o74, finder = offsets(t74)
    o81 = M48.section_offsets("1881", t81)
    o70 = M48.section_offsets("x", t70)
    res = {"source": str(RAW.relative_to(ROOT)), "bytes": RAW.stat().st_size, "running_heads_dropped": len(dropped),
           "words_h1": len(tokenize(t74)), "finder": finder, "sections": {}, "whole_book": {}}
    for name, a0, b0 in M47.SECS:
        s74 = t74[o74[a0]:o74[b0]]
        row = {"words": len(tokenize(s74))}
        for lab, t, o in (("1881", t81, o81), ("1870", t70, o70)):
            sb = t[o[a0]:o[b0]]
            d = M47._drift(s74, sb)
            row[f"vs_{lab}"] = {"words_other": d["words_b"], "word_events_per_100": 100 * d["h1"]["r"],
                                "letter_events_per_100": 100 * d["letters"]["r"], "diffs": diffs(s74, sb)}
        res["sections"][name] = row
    for lab, t in (("1881", t81), ("1870", t70)):
        summ, _ = ED.align_pair(t74, t)
        r = S40._rates(summ["h1"])
        res["whole_book"][f"vs_{lab}"] = {"word_events_per_100": 100 * r["r"], "words_1874": summ["h1"]["n_words_a"],
                                         "words_other": summ["h1"]["n_words_b"]}
    (OUT / "compare.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n")
    RES.with_suffix(".json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n")
    for name, row in res["sections"].items():
        print(name, row["words"], {k: (round(v["word_events_per_100"], 2), len(v["diffs"]))
                                   for k, v in row.items() if k.startswith("vs_")})
    print(res["whole_book"])


if __name__ == "__main__":
    main()
