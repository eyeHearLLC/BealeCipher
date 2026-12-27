"""M8.21: pamphlet page 23, read from a photo of Viemeister's 1997 facsimile, added to the
printed-layout reading rules of M8.4b part (c) and to H238.

The 2011 online scan rebuilt p. 23 in a modern typeface (and dropped a sentence), so M8.4b excluded it. The
photo `data/raw/viemeister_1997/book44_pamphlet23.jpg` shows the real facsimile page. This module

  1. corrects the photo's perspective (homography on the four corners of the printed frame), crops off
     Viemeister's typed note "Thus ends the pamphlet ..." (his addition), and writes a x4 grayscale image;
  2. (shell) runs tesseract inside data/derived/reading_rules/ocr_photo23/ (it cannot open files when
     launched from Python in this sandbox; see beale.reading_rules);
  3. aligns the OCR to the corrected pamphlet text (data/sources/beale_papers_text.json) with
     beale.reading_rules.page_layout, so OCR places only the line breaks and every letter comes from the text;
     pp. 3-22 are re-aligned the same way from their existing OCR (the 2011 scan) against the corrected text;
  4. writes data/derived/reading_rules/pamphlet_layout_p23.json (pp. 3-23; the original layout file is kept);
  5. re-runs part (c)'s calibrate/score and H238 on that layout, for B3 and B1 part 2 only, writing to
     results/reading_rules_p23.json (results/reading_rules.json is not touched).

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules_p23 ocr-prep
    (cd data/derived/reading_rules/ocr_photo23 && tesseract p23_x4.png p23_x4 --psm 4 tsv \
         && tesseract p23_x4.png p23_x4_psm6 --psm 6 tsv)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules_p23 layout
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules_p23 calibrate   # plan, thresholds, controls
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules_p23 score       # B3, B1 part 2
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules_p23 h238        # H238 thresholds + controls
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules_p23 h238-score
"""
import os

os.environ.setdefault("NUMBA_NUM_THREADS", "2")

import json  # noqa: E402
import re  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402

import numpy as np  # noqa: E402

from beale import reading_rules as R  # noqa: E402

ROOT = R.ROOT
PHOTO = ROOT / "data/raw/viemeister_1997/book44_pamphlet23.jpg"
OCR23 = R.RR_DIR / "ocr_photo23"
LAYOUT23 = R.RR_DIR / "pamphlet_layout_p23.json"
OUT23 = ROOT / "results/reading_rules_p23.json"
KEY_PAGES23 = tuple(range(3, 24))
TARGETS23 = ("B3", "B1_part2")

# Corners of the printed frame around the facsimile page, in the EXIF-rotated photo (1512 x 2016 px), read at
# 3x zoom: top-left, top-right, bottom-right, bottom-left.
FRAME = ((319, 268), (1195, 248), (1211, 1714), (279, 1669))
FRAME_OUT = (900 * 4, 1440 * 4)   # frame size after the warp (x4 the photo's ~900 px frame width)
CROP = (60, 60, 900 * 4 - 60, 4200)  # inside the frame lines; y = 4200 is below "mystery." and above the note

# The page as read by eye from the photo (line breaks and hyphens as printed). Used only to check the OCR
# layout; the layout itself comes from tesseract + alignment.
EYE_LINES = [
    "investigation, I have been reduced from comparative affluence",
    "to absolute penury, entailing suffering upon those it was my",
    "duty to protect, and this, too, in spite of their remonstrances.",
    "My eyes were at last opened to their condition, and I resolved",
    "to sever at once, and forever, all connection with the affair, and",
    "retrieve, if possible, my errors. To do this, as the best means",
    "of placing temptation beyond my reach, I determined to make",
    "public the whole matter, and shift from my shoulders my re-",
    "sponsibility to Mr. Morriss.",
    "I anticipate for these papers a large circulation, and, to avoid",
    "the multitude of letters with which I should be assailed from all",
    "sections of the Union, propounding all sorts of questions, and",
    "requiring answers which, if attended to, would absorb my entire",
    "time, and only change the character of my work, I have decided",
    "upon withdrawing my name from the publication, after assuring",
    "all interested that I have given all that I know of the matter,",
    "and that I cannot add one word to the statements herein con-",
    "tained.",
    "The gentleman whom I have selected as my agent, to publish",
    "and circulate these papers, was well-known to Mr. Morriss; it",
    "was at his house that Mrs. Morriss died, and he would have been",
    "one of the beneficiaries in the event of my success. Like every",
    "one else, he was ignorant of this episode in Mr. Morriss' career,",
    "until the manuscript was placed in his hands. Trusting that he",
    "will be benefited by the arrangement, which, I know, would",
    "have met the approval of Mr. Morriss, I have left the whole",
    "subject to his sole management and charge. All business com-",
    "munications should be addressed to him. It is needless to say",
    "that I shall await with much anxiety the development of the",
    "mystery.",
]


def _use_p23():
    """Point beale.reading_rules at the p. 3-23 layout, the B3/B1-part-2 family and the M8.21 results file."""
    R.LAYOUT_JSON = LAYOUT23
    R.OUT_JSON = OUT23
    R.test_list = lambda: [(s, t) for s in R.SCHEMES for t in TARGETS23]


# ---------------------------------------------------------------------------- 1. image
def ocr_prep():
    from PIL import Image, ImageOps
    OCR23.mkdir(parents=True, exist_ok=True)
    im = ImageOps.grayscale(ImageOps.exif_transpose(Image.open(PHOTO)))
    W, H = FRAME_OUT
    dst = [(0, 0), (W, 0), (W, H), (0, H)]
    A, b = [], []
    for (x, y), (u, v) in zip(dst, FRAME):  # output -> input homography (PIL's convention)
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        b.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y])
        b.append(v)
    h = np.linalg.solve(np.array(A, float), np.array(b, float))
    out = im.transform((W, H), Image.PERSPECTIVE, tuple(h), Image.BICUBIC).crop(CROP)
    out.save(OCR23 / "p23_x4.png")
    print(f"wrote {OCR23 / 'p23_x4.png'} {out.size}; now run tesseract there from the shell")


# ---------------------------------------------------------------------------- 2. layout
def _fix_line_end_hyphens(lines, known_atoms):
    """OCR read some printed line-end hyphens as '.' or ',' ('re.' / 'sponsibility'). Where the last OCR word
    of a line, with its final mark replaced by '-', joins the next line's first word into a word of the known
    text (and the stem alone is not a known word), restore the hyphen. -> list of fixes made."""
    kn = {R.norm(a) for a in known_atoms}
    fixes = []
    for i in range(len(lines) - 1):
        if not lines[i]["words"] or not lines[i + 1]["words"]:
            continue
        w = lines[i]["words"][-1]
        v = lines[i + 1]["words"][0]
        m = re.match(r"^(.*[a-zA-Z])[.,;:]$", w["text"])
        if not m:
            continue
        stem = m.group(1)
        if R.norm(stem + v["text"]) in kn and R.norm(stem) not in kn:
            fixes.append({"ocr_line": i, "was": w["text"], "now": stem + "-", "joins": stem + v["text"]})
            w["text"] = stem + "-"
    return fixes


def page23_layout(suffix=""):
    """page_layout for p. 23 from the photo's OCR (hyphen marks restored first)."""
    old = R.OCR_DIR
    R.OCR_DIR = OCR23
    orig_read = R.read_ocr
    fixes = []

    def read_fixed(page, suffix_=""):
        L = orig_read(page, suffix_)
        fixes.extend(_fix_line_end_hyphens(L, R.atoms(R.known_pages()[23])))
        return L

    R.read_ocr = read_fixed
    try:
        lay = R.page_layout(23, suffix)
    finally:
        R.OCR_DIR, R.read_ocr = old, orig_read
    lay["hyphen_fixes"] = fixes
    return lay


def _eye_check(lay):
    """Compare the OCR-derived lines of p. 23 with the by-eye reading: per line, do the words agree?"""
    # whole-word form of the eye lines: a broken word ('re-' / 'sponsibility') is written whole on its first
    # line and dropped from the next, as in the layout's 'text' once its head fragment is removed
    carry = ""
    ew = [ln.split() for ln in EYE_LINES]
    eye_whole = []
    for k, ws in enumerate(ew):
        ws = list(ws)
        if carry:
            ws = ws[1:]
            carry = ""
        if ws and ws[-1].endswith("-") and k + 1 < len(ew):
            ws[-1] = ws[-1][:-1] + ew[k + 1][0]
            carry = "x"
        eye_whole.append(R.norm("".join(ws)))
    # the layout's 'text' holds the head fragment (continuation letters) at the start of the next line
    got_whole = []
    for L in lay["lines"]:
        t = L["text"]
        if L["head_fragment"]:
            t = t[len(L["head_fragment"]):]
        got_whole.append(R.norm(t.replace(" ", "")))
    diffs = [{"line": k + 1, "eye": EYE_LINES[k], "layout": lay["lines"][k]["text"] if k < len(lay["lines"]) else None}
             for k in range(max(len(eye_whole), len(got_whole)))
             if k >= len(eye_whole) or k >= len(got_whole) or eye_whole[k] != got_whole[k]]
    # line-end splits: the eye reading's hyphenated words and the layout's split flags
    eye_split = [ln.endswith("-") for ln in EYE_LINES]
    lay_split = [bool(L["split_at_end"]) for L in lay["lines"]]
    return {"n_lines_eye": len(EYE_LINES), "n_lines_layout": len(lay["lines"]), "line_text_diffs": diffs,
            "split_flags_agree": eye_split == lay_split,
            "split_lines_eye": [k + 1 for k, s in enumerate(eye_split) if s],
            "split_lines_layout": [k + 1 for k, s in enumerate(lay_split) if s]}


def build_layout():
    """pp. 3-22: re-aligned from their 2011-scan OCR (psm 4 and psm 6) against the corrected text; p. 23: the
    photo's OCR. Compared line by line with the original pamphlet_layout.json."""
    old = json.loads(R.LAYOUT_JSON.read_text())
    pages = {p: R.page_layout(p) for p in range(3, 23)}
    pages6 = {p: R.page_layout(p, "_psm6") for p in range(3, 23)}
    pages[23] = page23_layout()
    pages6[23] = page23_layout("_psm6")
    lines, lines6 = [], []
    for p in KEY_PAGES23:
        lines += [R._line_record(p, k, L_) for k, L_ in enumerate(pages[p]["lines"])]
        lines6 += [R._line_record(p, k, L_) for k, L_ in enumerate(pages6[p]["lines"])]
    # what the text corrections changed on pp. 3-22, against the original layout
    oldL = [L for L in old["lines"]]
    newL = [L for L in lines if L["page"] <= 22]
    per_page_lines_same = all(sum(L["page"] == p for L in oldL) == sum(L["page"] == p for L in newL) for p in range(3, 23))
    changed = []
    if per_page_lines_same:
        for a, b in zip(oldL, newL):
            if a["words"] != b["words"] or a["letters"] != b["letters"]:
                changed.append({"page": b["page"], "line": b["line_on_page"], "old": a["text"], "new": b["text"]})
    eye = _eye_check(pages[23])
    p23 = pages[23]
    val = {"p23": {"n_lines": len(p23["lines"]), "n_atoms": p23["n_atoms"], "atoms_aligned_to_ocr": p23["n_atoms_aligned"],
                   "mean_similarity_aligned": round(p23["mean_sim_aligned"], 4), "unassigned_atoms": p23["unassigned_atoms"],
                   "hyphen_fixes": p23["hyphen_fixes"], "eye_check": eye,
                   "psm4_vs_psm6": R.break_agreement({23: pages[23]}, {23: pages6[23]}),
                   "n_lines_psm6": len(pages6[23]["lines"])},
           "pp3_22_vs_original_layout": {"lines_per_page_identical": per_page_lines_same, "lines_changed": changed},
           "psm4_vs_psm6_key_pages": R.break_agreement({p: pages[p] for p in KEY_PAGES23}, {p: pages6[p] for p in KEY_PAGES23}),
           "n_lines": len(lines), "n_letter_lines": sum(1 for L_ in lines if L_["letters"]),
           "n_words": sum(len(L_["words"]) for L_ in lines), "n_words_hs": sum(len(L_["words_hs"]) for L_ in lines),
           "n_letters": sum(len(L_["letters"]) for L_ in lines)}
    LAYOUT23.write_text(json.dumps({
        "description": "Printed lines of the 1885 pamphlet, pp. 3-23. pp. 3-22: tesseract (psm 4, x4) on the 2011 scan, "
                       "re-aligned to the corrected pamphlet text (data/sources/beale_papers_text.json, 2026-12-05). "
                       "p. 23: tesseract (psm 4) on a photo of Viemeister's 1997 facsimile "
                       "(data/raw/viemeister_1997/book44_pamphlet23.jpg), perspective-corrected, Viemeister's typed "
                       "note excluded, aligned to the same text. Running heads excluded. 'lines_psm6' is a second OCR "
                       "reading used only to measure OCR sensitivity. beale.reading_rules_p23 (M8.21).",
        "key_pages": list(KEY_PAGES23), "validation": val, "lines": lines, "lines_psm6": lines6}, indent=0))
    print(json.dumps(val, indent=1))
    return val


# ---------------------------------------------------------------------------- 3. tests
def calibrate():
    _use_p23()
    R.calibrate()


def score():
    _use_p23()
    R.score()


def h238():
    """As beale.reading_rules.h238, with one guard: in the whole-stream control, OCR-like indels can shorten a
    planted 31-letter stream (sentence initials of Morriss's statement) below ACRO_MIN_LEN = 30, and the
    original code then indexes an empty list. Such a control stream is scored anyway (the length rule is for
    choosing which real streams are tested, which is fixed before this point). Only control calls are affected."""
    _use_p23()
    orig = R.acrostic_tests
    n_guard = []

    def guarded(streams, rng, **kw):
        rows = orig(streams, rng, **kw)
        if not rows and len(streams) == 1 and kw.get("windows") == ():
            old_min = R.ACRO_MIN_LEN
            R.ACRO_MIN_LEN = 0
            try:
                rows = orig(streams, rng, **kw)
            finally:
                R.ACRO_MIN_LEN = old_min
            n_guard.append({k: len(v) for k, v in streams.items()})
        return rows

    R.acrostic_tests = guarded
    try:
        R.h238()
    finally:
        R.acrostic_tests = orig
    if n_guard:
        print("short control streams scored under the guard:", n_guard)
        d = R._load_out()
        d["h238_control"]["short_stream_guard"] = n_guard
        R.OUT_JSON.write_text(json.dumps(d, indent=1))


def h238_score():
    _use_p23()
    R.h238_score()


def main(argv=None):
    a = (argv if argv is not None else sys.argv[1:]) or ["help"]
    t0 = time.time()
    cmd = a[0]
    if cmd == "ocr-prep":
        ocr_prep()
    elif cmd == "layout":
        build_layout()
    elif cmd == "calibrate":
        calibrate()
    elif cmd == "score":
        score()
    elif cmd == "h238":
        h238()
    elif cmd == "h238-score":
        h238_score()
    else:
        print(__doc__)
        return 0
    print(f"[{cmd}] done in {time.time() - t0:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
