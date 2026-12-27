"""M8.4b: (c) reading rules on the 1885 pamphlet's own printed pages, and (d) numerals counted as words.

(c) Printed layout of the whole pamphlet
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules ocr-prep     # x4 page images for tesseract
    (cd data/derived/reading_rules/ocr && for f in p??_x4.png; do tesseract $f ${f%.png} --psm 4 tsv; done)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules layout       # -> data/derived/reading_rules/pamphlet_layout.json
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules calibrate    # nulls, thresholds, control power
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules score        # B3, B1 part 2, B1 (after calibrate)

(d) Numerals counted as words
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules numeral-control
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules numeral-sample      # density + speed -> run-time estimate
    data/derived/numeral_scan/run.sh                                                 # 2 background workers (resumable)
    .venv/bin/python -m beale.reading_rules numeral-status
    .venv/bin/python -m beale.reading_rules numeral-triage
Stop the rescan with `touch data/derived/numeral_scan/STOP`.

Tesseract cannot open files under $TMPDIR when launched from Python in this sandbox, so the OCR step is
run from the shell, inside data/derived/reading_rules/ocr/ (same approach as beale/page_layout.py).
"""
import os

os.environ.setdefault("NUMBA_NUM_THREADS", "2")

import json  # noqa: E402
import re  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from collections import Counter, defaultdict  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
from numba import njit, prange  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.m6_keysearch import P4, _FOLD, clean_markup, slide_scores, tokenize, word_initials  # noqa: E402,F401

SCAN_DIR = ROOT / "data/raw/wikisource_djvu/pdf_pages"
RR_DIR = ROOT / "data/derived/reading_rules"
OCR_DIR = RR_DIR / "ocr"
LAYOUT_JSON = RR_DIR / "pamphlet_layout.json"
OUT_JSON = ROOT / "results/reading_rules.json"
NUM_DIR = ROOT / "data/derived/numeral_scan"
PAGES = tuple(range(1, 24))
UPSCALE = 4


def _load_out():
    try:
        return json.loads(OUT_JSON.read_text())
    except (OSError, ValueError):
        return {}


def _save_out(key, val):
    d = _load_out()
    d[key] = val
    OUT_JSON.write_text(json.dumps(d, indent=1))


# ============================================================================ (c) OCR
def ocr_prep():
    """Upscale every page x4 (grayscale, Lanczos) into OCR_DIR; tesseract is then run from the shell."""
    from PIL import Image, ImageOps
    OCR_DIR.mkdir(parents=True, exist_ok=True)
    for p in PAGES:
        if (OCR_DIR / f"p{p:02d}_x4.tsv").exists():
            continue
        im = ImageOps.grayscale(Image.open(SCAN_DIR / f"p{p:02d}.png"))
        im = im.resize((im.width * UPSCALE, im.height * UPSCALE), Image.LANCZOS)
        im.save(OCR_DIR / f"p{p:02d}_x4.png")
    print(f"images in {OCR_DIR}; now run tesseract there from the shell")


# ============================================================================ (c) layout
def known_pages():
    """{page: known text} from the proofread Wikisource transcription (one [[PAGE n]] per scan page);
    the Wikisource license boilerplate after the last page is removed."""
    d = json.loads((ROOT / "data/sources/beale_papers_text.json").read_text())
    parts = re.split(r"\[\[PAGE (\d+)\]\]", d["text_raw"])
    pg = {int(parts[i]): parts[i + 1] for i in range(1, len(parts), 2)}
    pg[23] = pg[23].split("This work is in the public domain")[0]
    return pg


def atoms(text):
    """Whitespace tokens, also split after a dash (a printed line may break after 'circle—')."""
    out = []
    for t in text.split():
        out += [p for p in re.split(r"(?<=[—–])", t) if p]
    return out


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower().replace("ſ", "s"))


def letters_of(s):
    """The letters of a printed string, folded to a-z (what a letter-counting encoder would count)."""
    s = clean_markup(s)
    s = "".join(ch for ch in s if ch.isalpha())
    s = s.translate(_FOLD) if not s.isascii() else s
    return s.lower()


def read_ocr(page, suffix=""):
    """OCR lines of one page: [{top, bottom, left, right, words: [{text, left, right, conf}]}], reading order.
    Tesseract 'lines' that sit side by side on one baseline (e.g. a running head split in two) are merged."""
    rows = (OCR_DIR / f"p{page:02d}_x4{suffix}.tsv").read_text().splitlines()
    hdr = rows[0].split("\t")
    by = defaultdict(list)
    for r in rows[1:]:
        f = dict(zip(hdr, r.split("\t")))
        if f.get("level") != "5" or not f.get("text", "").strip():
            continue
        key = (int(f["block_num"]), int(f["par_num"]), int(f["line_num"]))
        L, T, W, H = (int(f[k]) / UPSCALE for k in ("left", "top", "width", "height"))
        by[key].append({"text": f["text"].strip(), "left": L, "right": L + W, "top": T, "bottom": T + H,
                        "conf": float(f["conf"])})
    lines = []
    for key in sorted(by):
        ws = sorted(by[key], key=lambda w: w["left"])
        lines.append({"top": float(np.median([w["top"] for w in ws])), "bottom": float(np.median([w["bottom"] for w in ws])),
                      "left": min(w["left"] for w in ws), "right": max(w["right"] for w in ws), "words": ws})
    lines.sort(key=lambda L_: L_["top"])
    merged = []
    for L_ in lines:
        if merged:
            P = merged[-1]
            h = max(3.0, min(P["bottom"] - P["top"], L_["bottom"] - L_["top"]))
            no_overlap = L_["left"] >= P["right"] - 2 or L_["right"] <= P["left"] + 2
            if abs(L_["top"] - P["top"]) < 0.5 * h and no_overlap:
                P["words"] = sorted(P["words"] + L_["words"], key=lambda w: w["left"])
                P["left"], P["right"] = min(P["left"], L_["left"]), max(P["right"], L_["right"])
                continue
        merged.append(L_)
    return merged


def ocr_tokens(lines):
    """OCR tokens with line-end hyphen joins: [(text, line, split, n_letters_first_fragment, conf)]."""
    toks, carry = [], None
    for li, L_ in enumerate(lines):
        ws = []
        for w in L_["words"]:
            ws += [(p, w["conf"]) for p in re.split(r"(?<=[—–])", w["text"]) if p]
        for k, (t, cf) in enumerate(ws):
            if carry is not None:
                ctext, cl, ccf = carry
                toks.append((ctext[:-1] + t, cl, True, len(letters_of(ctext[:-1])), min(ccf, cf)))
                carry = None
                continue
            if k == len(ws) - 1 and re.search(r"[a-zA-Z][-~¬]$", t) and li < len(lines) - 1:
                carry = (t, li, cf)
                continue
            if not norm(t):
                continue
            toks.append((t, li, False, 0, cf))
    if carry is not None:
        toks.append((carry[0], carry[1], False, 0, carry[2]))
    return toks


ALIGN_MIN = 0.34


def page_layout(page, suffix=""):
    """Align the known atoms of one page to its OCR tokens; return printed lines with their known text."""
    from beale.page_layout import _encode, _nw
    lines = read_ocr(page, suffix)
    O = ocr_tokens(lines)
    K = atoms(known_pages()[page])
    if not K:
        return {"page": page, "lines": [], "n_atoms": 0}
    KA, Kn = _encode([norm(a) for a in K])
    OA, On = _encode([norm(o[0]) for o in O])
    ali, sims = _nw(KA, Kn, np.zeros(len(K), np.int32), OA, On, np.zeros(len(O), np.int32), -1.0, -0.8)
    line_of = [None] * len(K)
    src = ["inferred"] * len(K)
    split = [0] * len(K)  # 0 = not split; else number of letters printed on the first line
    used = set()
    for i in range(len(K)):
        oi = int(ali[i])
        if oi >= 0 and sims[i] >= ALIGN_MIN:
            line_of[i], src[i] = O[oi][1], "ocr"
            used.add(oi)
            if O[oi][2]:
                n_let = len(letters_of(K[i]))
                split[i] = int(min(max(O[oi][3], 1), max(n_let - 1, 1))) if n_let > 1 else 0
    # unaligned atoms: same line as both aligned neighbors; at a line break, fill the earlier line's unused
    # OCR word slots first
    for i in range(len(K)):
        if line_of[i] is not None:
            continue
        a = next((j for j in range(i - 1, -1, -1) if src[j] == "ocr"), None)
        b = next((j for j in range(i + 1, len(K)) if src[j] == "ocr"), None)
        la = line_of[a] if a is not None else None
        lb = line_of[b] if b is not None else None
        if la is None and lb is None:
            continue
        if la == lb or lb is None:
            line_of[i] = la
        elif la is None:
            line_of[i] = lb
        else:
            oa = int(ali[a])
            free_a = sum(1 for j in range(oa + 1, len(O)) if O[j][1] == la and j not in used)
            k_in_run = sum(1 for j in range(a + 1, i) if src[j] != "ocr")
            line_of[i] = la if k_in_run < free_a else lb
    # build printed lines
    by = defaultdict(list)
    for i, l_ in enumerate(line_of):
        if l_ is not None:
            by[l_].append(i)
    phys = sorted(set(by) | {line_of[i] + 1 for i in range(len(K)) if split[i] and line_of[i] is not None})
    out = []
    carry = None  # (atom index, remaining letters) continuing onto the next line
    for l_ in phys:
        idx = by.get(l_, [])
        head = ""
        if carry is not None:
            head = carry[1]
            carry = None
        parts = [K[i] for i in idx]
        let = letters_of(head) + "".join(letters_of(K[i]) for i in idx)
        tail_cut = 0
        if idx and split[idx[-1]]:
            full = letters_of(K[idx[-1]])
            cut = split[idx[-1]]
            carry = (idx[-1], full[cut:])
            tail_cut = len(full) - cut
            let = let[: len(let) - tail_cut]
        words = []
        for i in idx:
            words += tokenize(K[i])
        words_hs = []
        for i in idx:
            words_hs += tokenize(K[i], split_hyphens=True)
        L_ = lines[l_]
        out.append({"ocr_line": int(l_), "top_px": round(L_["top"], 1), "left_px": round(L_["left"], 1),
                    "right_px": round(L_["right"], 1), "atoms": [int(i) for i in idx], "head_fragment": head,
                    "text": (head + " " if head else "") + " ".join(parts), "letters": let,
                    "words": words, "words_hs": words_hs,
                    "split_at_end": bool(idx and split[idx[-1]]),
                    "n_ocr_aligned": int(sum(src[i] == "ocr" for i in idx)),
                    "ocr_text": " ".join(w["text"] for w in L_["words"])})
    n_al = sum(s == "ocr" for s in src)
    return {"page": page, "lines": out, "n_atoms": len(K), "n_atoms_aligned": int(n_al),
            "n_ocr_lines": len(lines), "mean_sim_aligned": float(np.mean([sims[i] for i in range(len(K)) if src[i] == "ocr"]) if n_al else 0),
            "unassigned_atoms": [K[i] for i in range(len(K)) if line_of[i] is None]}


def doi_break_check(layout_pages):
    """Compare the line breaks recovered here for the DoI (pp. 17-20) with data/derived/doi_layout.json
    (beale.page_layout, validated against the printed markers). -> agreement statistics."""
    import difflib
    d = json.loads((ROOT / "data/derived/doi_layout.json").read_text())
    ref = [(norm(s["word"]), s["line"]) for s in d["split_words"] if norm(s["word"])]
    mine = []
    for p in (17, 18, 19, 20):
        for li, L_ in enumerate(layout_pages[p]["lines"]):
            for w in L_["words_hs"]:
                mine.append((norm(w), (p, li)))
    a, b = [w for w, _ in ref], [w for w, _ in mine]
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    pairs = []
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            pairs.append((blk.a + k, blk.b + k))
    # line-start flags on matched words: a word starts a line if the previous matched word is on another line
    n = dis = 0
    bad = []
    for (i0, j0), (i1, j1) in zip(pairs, pairs[1:]):
        if i1 != i0 + 1 or j1 != j0 + 1:
            continue
        r_new = ref[i1][1] != ref[i0][1]
        m_new = mine[j1][1] != mine[j0][1]
        n += 1
        if r_new != m_new:
            dis += 1
            bad.append(ref[i1][0])
    ref_breaks = sum(1 for (i0, _), (i1, _) in zip(pairs, pairs[1:]) if i1 == i0 + 1 and ref[i1][1] != ref[i0][1])
    return {"matched_words": len(pairs), "ref_words": len(ref), "adjacent_pairs_compared": n,
            "ref_line_breaks_compared": ref_breaks, "break_disagreements": dis, "examples": bad[:20]}


KEY_PAGES = tuple(range(3, 23))  # p1-2: title and copyright pages (display type); p23 was rebuilt in the 2011 PDF


def _line_record(p, k, L_):
    return {"page": p, "line_on_page": k + 1, "letters": L_["letters"], "words": L_["words"],
            "words_hs": L_["words_hs"], "text": L_["text"], "ocr_text": L_["ocr_text"],
            "split_at_end": L_["split_at_end"], "head_fragment": L_["head_fragment"],
            "n_atoms": len(L_["atoms"]), "n_ocr_aligned": L_["n_ocr_aligned"]}


def break_agreement(A, B):
    """Line-break agreement of two OCR readings over the same known atoms: share of atoms whose
    'starts a new line' flag agrees."""
    n = dis = 0
    for p in A:
        fa, fb = {}, {}
        for li, L_ in enumerate(A[p]["lines"]):
            for k, i in enumerate(L_["atoms"]):
                fa[i] = (li, k == 0)
        for li, L_ in enumerate(B[p]["lines"]):
            for k, i in enumerate(L_["atoms"]):
                fb[i] = (li, k == 0)
        for i in fa:
            if i in fb:
                n += 1
                dis += fa[i][1] != fb[i][1]
    return {"atoms_compared": n, "line_start_flag_disagreements": dis}


def build_layout():
    pages = {p: page_layout(p) for p in PAGES}
    pages6 = {p: page_layout(p, "_psm6") for p in PAGES}
    lines, lines6 = [], []
    for p in KEY_PAGES:
        lines += [_line_record(p, k, L_) for k, L_ in enumerate(pages[p]["lines"])]
        lines6 += [_line_record(p, k, L_) for k, L_ in enumerate(pages6[p]["lines"])]
    per_page = {p: {"lines": len(pages[p]["lines"]), "lines_psm6": len(pages6[p]["lines"]),
                    "letter_lines": sum(1 for L_ in pages[p]["lines"] if L_["letters"]),
                    "atoms": pages[p]["n_atoms"], "atoms_aligned": pages[p]["n_atoms_aligned"],
                    "mean_similarity_aligned": round(pages[p]["mean_sim_aligned"], 4),
                    "unassigned_atoms": len(pages[p].get("unassigned_atoms", []))} for p in PAGES}
    val = {"per_page": per_page,
           "doi_vs_doi_layout_psm4": doi_break_check(pages),
           "doi_vs_doi_layout_psm6": doi_break_check(pages6),
           "psm4_vs_psm6_key_pages": break_agreement({p: pages[p] for p in KEY_PAGES}, {p: pages6[p] for p in KEY_PAGES}),
           "n_lines": len(lines), "n_letter_lines": sum(1 for L_ in lines if L_["letters"]),
           "n_words": sum(len(L_["words"]) for L_ in lines), "n_words_hs": sum(len(L_["words_hs"]) for L_ in lines),
           "n_letters": sum(len(L_["letters"]) for L_ in lines)}
    LAYOUT_JSON.write_text(json.dumps({"description": "Printed lines of the 1885 pamphlet, pp. 3-22, recovered by "
                                       "tesseract (psm 4, x4) + alignment to the proofread Wikisource text "
                                       "(beale.reading_rules). Running heads excluded. 'lines_psm6' is a second "
                                       "OCR reading (psm 6) used only to measure OCR sensitivity.",
                                       "key_pages": list(KEY_PAGES), "validation": val, "lines": lines,
                                       "lines_psm6": lines6}, indent=0))
    print(json.dumps({k: v for k, v in val.items() if k != "per_page"}, indent=1))
    for p, v in per_page.items():
        print(p, v)
    return val


# ============================================================================ (c) streams and scoring
# A scheme maps a cipher number n, read from an origin o, to a slot t = stride * o + n of a slot array SA
# built from printed units (lines or pages). SA holds a letter 0-25, or -1 where no letter exists (a line
# with fewer words, a page with fewer lines, ...). The origin slides over units, so the key may start on
# any line (or page) and line/page numbers may be counted from any start.
#   kind     unit  stride  item                       base
SCHEMES = {
    "line_initial":      ("line", 1, "init", None),     # first letter of each printed line
    "line_final":        ("line", 1, "final", None),    # last letter of each printed line
    "line10_word_w1":    ("line", 10, "word", 1),       # n = 10 x line + word (words 1-10; word 10 -> next x0)
    "line10_word_w0":    ("line", 10, "word", 0),       # n = 10 x line + word (words counted from 0)
    "line10_word_w1_hs": ("line", 10, "word_hs", 1),    # same, hyphenated words = 2 (Beale's convention)
    "line10_word_w0_hs": ("line", 10, "word_hs", 0),
    "line10_letter_k1":  ("line", 10, "letter", 1),     # n = 10 x line + letter within the line
    "line10_letter_k0":  ("line", 10, "letter", 0),
    "line100_letter_k1": ("line", 100, "letter", 1),    # n = 100 x line + letter within the line
    "line100_letter_k0": ("line", 100, "letter", 0),
    "page_word":         ("page", 1000, "word", 1),     # word counting restarts on each page (n = word on page)
    "page_word_hs":      ("page", 1000, "word_hs", 1),
    "page100_word_w1":   ("page", 100, "word", 1),      # n = 100 x page + word on page
    "page100_word_w0":   ("page", 100, "word", 0),
    "page100_word_w1_hs": ("page", 100, "word_hs", 1),
    "page100_word_w0_hs": ("page", 100, "word_hs", 0),
    "page100_line_l1":   ("page", 100, "lineinit", 1),  # n = 100 x page + line on page -> line's first letter
    "page100_line_l0":   ("page", 100, "lineinit", 0),
}
LINE_SCHEMES = [k for k, v in SCHEMES.items() if v[0] == "line"]
PAGE_SCHEMES = [k for k, v in SCHEMES.items() if v[0] == "page"]
HOST_PAGE_LINES = 45
MIN_NUMBERS = 200  # as in m7_internal_keys: a test runs only if >= 200 cipher numbers fit in the key


def _lv(ch):
    return ord(ch) - 97 if "a" <= ch <= "z" else -1


def _initial(w):
    s = w[:1]
    s = s.translate(_FOLD) if not s.isascii() else s.lower()
    return _lv(s)


def text_lines(text):
    """Lines of a Gutenberg e-text as printed units (blank lines dropped), pages of HOST_PAGE_LINES lines."""
    out = []
    for k, ln in enumerate([ln for ln in text.splitlines() if ln.strip()]):
        out.append({"page": k // HOST_PAGE_LINES, "letters": letters_of(ln), "words": tokenize(ln),
                    "words_hs": tokenize(ln, split_hyphens=True)})
    return out


def doi_lines():
    """The DoI's printed lines from data/derived/doi_layout.json (control key). Words are Beale's split words
    (a hyphenated word = 2), so 'words' and 'words_hs' coincide; a word broken at a line end puts its first
    half (rounded up) on its line and the rest at the start of the next line."""
    d = json.loads((ROOT / "data/derived/doi_layout.json").read_text())
    by = defaultdict(list)
    for s in d["split_words"]:
        by[s["line"]].append(s)
    out, carry = [], ""
    for li in range(len(d["lines"])):
        ws = by.get(li, [])
        let = carry
        carry = ""
        for k, s in enumerate(ws):
            w = letters_of(s["word"])
            if k == len(ws) - 1 and s.get("split_at_line_end"):
                h = (len(w) + 1) // 2
                let += w[:h]
                carry = w[h:]
            else:
                let += w
        words = [s["word"] for s in ws if letters_of(s["word"])]
        out.append({"page": d["lines"][li]["page"], "letters": let, "words": words, "words_hs": words})
    return out


def key_lines(which="lines"):
    return json.loads(LAYOUT_JSON.read_text())[which]


PAD_LINES = 16  # stand-ins for the 16 printed lines of pp. 1-2 (title, copyright), letters unknown


def units_of(lines, unit, pad_pages=0, pad_lines=None):
    """Group lines into units. line units: [pad x pad_lines] + lines (pad_lines defaults to PAD_LINES when
    pad_pages > 0, i.e. for the pamphlet, so line counts may start on the title page); page units:
    [pad x pad_pages] + pages in order (pad_pages = 3 lets n // 100 be the printed page number)."""
    if unit == "line":
        if pad_lines is None:
            pad_lines = PAD_LINES if pad_pages else 1
        return [None] * pad_lines + list(lines)
    pages, cur, last = [], None, object()
    for L_ in lines:
        if L_["page"] != last:
            cur = []
            pages.append(cur)
            last = L_["page"]
        cur.append(L_)
    return [None] * pad_pages + pages


def _items(u, item):
    """Letters (0-25 or -1) of the items of one unit."""
    if u is None:
        return []
    if item == "init":
        return [_lv(u["letters"][0]) if u["letters"] else -1]
    if item == "final":
        return [_lv(u["letters"][-1]) if u["letters"] else -1]
    if item == "letter":
        return [_lv(ch) for ch in u["letters"]]
    if item in ("word", "word_hs"):
        if isinstance(u, list):  # a page
            return [_initial(w) for L_ in u for w in L_[item.replace("word", "words")]]
        return [_initial(w) for w in u[item.replace("word", "words")]]
    if item == "lineinit":  # a page: the first letter of each printed line on it (number-only lines: -1)
        return [_lv(L_["letters"][0]) if L_["letters"] else -1 for L_ in u]
    raise ValueError(item)


def slot_array(units, scheme):
    _, stride, item, base = SCHEMES[scheme]
    SA = -np.ones(stride * (len(units) + 1), np.int64)
    for ui, u in enumerate(units):
        its = _items(u, item)
        if stride == 1:
            if its:
                SA[ui] = its[0]
            continue
        top = stride if (base == 0 or stride == 10) else stride - 1  # w1/k1 at stride 10: item 10 -> next unit's x0
        for j, v in enumerate(its[:top], start=1):
            SA[stride * ui + (j if base == 1 else j - 1)] = v
    return SA[: stride * len(units)]


def pen_value(SA):
    """Quadgram log-prob credited to a quadgram with an empty slot: its expectation for random letters drawn
    from the slot array's own letter frequencies."""
    f = np.bincount(SA[SA >= 0], minlength=26).astype(float)
    f /= f.sum()
    q = P4.reshape(26, 26, 26, 26)
    return float(np.einsum("a,b,c,d,abcd->", f, f, f, f, q))


@njit(parallel=True, cache=True)
def strided_scores(SA, c, p4, stride, o_lo, o_hi, pen):
    """Mean quadgram log10-prob of the decode SA[stride*o + c_i] for origins o_lo <= o < o_hi; empty or
    out-of-range slots score `pen`. Also returns the number of cipher numbers landing on empty slots."""
    n = len(c)
    N = o_hi - o_lo
    out = np.empty(max(N, 0))
    bad = np.zeros(max(N, 0), np.int64)
    L = len(SA)
    for k in prange(N):
        base = stride * (o_lo + k)
        d = np.empty(n, np.int64)
        nb = 0
        for i in range(n):
            t = base + c[i]
            v = SA[t] if 0 <= t < L else -1
            d[i] = v
            if v < 0:
                nb += 1
        tot = 0.0
        for i in range(n - 3):
            if d[i] < 0 or d[i + 1] < 0 or d[i + 2] < 0 or d[i + 3] < 0:
                tot += pen
            else:
                tot += p4[((d[i] * 26 + d[i + 1]) * 26 + d[i + 2]) * 26 + d[i + 3]]
        out[k] = tot / (n - 3)
        bad[k] = nb
    return out, bad


class Buried:
    """A key slot array buried in a host slot array at a unit boundary (as m7_internal_keys.region_max)."""

    def __init__(self, scheme, key_units, host_units, insert_unit):
        self.scheme = scheme
        self.stride = SCHEMES[scheme][1]
        Sk = slot_array(key_units, scheme)
        Sh = slot_array(host_units, scheme)
        cut = self.stride * insert_unit
        self.SA = np.concatenate([Sh[:cut], Sk, Sh[cut:]]).astype(np.int64)
        self.A, self.B = cut, cut + len(Sk)  # key slots [A, B)
        self.key_len = len(Sk)
        self.pen = pen_value(self.SA)

    def numbers(self, c):
        c = np.asarray(c, np.int64)
        return c[c < self.key_len]

    def region(self, c):
        """Origins whose every slot lies inside the key."""
        s = self.stride
        lo = -(-(self.A - int(c.min())) // s)
        hi = (self.B - 1 - int(c.max())) // s
        return lo, hi + 1

    def host_origins(self, c):
        s = self.stride
        o_max = (len(self.SA) - 1 - int(c.max())) // s
        o = np.arange(0, o_max + 1)
        lo_slot, hi_slot = s * o + int(c.min()), s * o + int(c.max())
        return o[(hi_slot < self.A) | (lo_slot >= self.B)]

    def host_stats(self, c):
        sc, _ = strided_scores(self.SA, c, P4, self.stride, 0, (len(self.SA) - 1 - int(c.max())) // self.stride + 1, self.pen)
        ho = self.host_origins(c)
        h = sc[ho]
        return float(h.mean()), float(h.std()), (h - h.mean()) / h.std()

    def region_scores(self, c):
        lo, hi = self.region(c)
        if hi <= lo:
            return None
        sc, bad = strided_scores(self.SA, c, P4, self.stride, lo, hi, self.pen)
        return lo, sc, bad


# ---------------------------------------------------------------------------- tests, nulls, controls
INSERT_LINE = 4500   # host line (a page boundary: 100 host pages of 45 lines)
INSERT_PAGE = 100
N_SHUF_CONTROL = 300
N_SHUF_REAL = 1000
ALPHA = 0.01
Z_FLOOR = 5.5  # the pooled host tail is heavier than the fits beyond z = 5 (1 start in 5e5 at z >= 5.0)


def targets():
    C = S.load_ciphers()
    b1 = np.array(C["B1"], np.int64)
    return {"B3": np.array(C["B3"], np.int64), "B1_part2": b1[206:], "B1": b1}


_HOST = {}


def host_units(unit):
    if unit not in _HOST:
        from beale.ngram import strip_gutenberg
        t = strip_gutenberg((ROOT / "data/corpus/gutenberg/pg1404.txt").read_text(errors="ignore"))
        _HOST[unit] = units_of(text_lines(t), unit)
    return _HOST[unit]


def buried(scheme, lines, pad_pages=3):
    unit = SCHEMES[scheme][0]
    return Buried(scheme, units_of(lines, unit, pad_pages), host_units(unit),
                  INSERT_LINE if unit == "line" else INSERT_PAGE)


def gumbel_p(x, null):
    m, s = float(np.mean(null)), float(np.std(null))
    beta = max(s * np.sqrt(6) / np.pi, 1e-12)
    mu = m - 0.5772156649 * beta
    return float(-np.expm1(-np.exp(-(x - mu) / beta))), (x - m) / max(s, 1e-12)


def evaluate(bur, c, n_shuf, rng, true_origin=None, with_host=True):
    """Region maximum of the buried key: burying z (host-standardized), shuffled-cipher null (Gumbel p of the
    region maximum), empty-slot share. -> dict (None if the region is empty)."""
    r = bur.region_scores(c)
    if r is None:
        return None
    lo, sc, bad = r
    k = int(np.argmax(sc))
    out = {"n_numbers": int(len(c)), "max_number": int(c.max()), "n_origins": int(len(sc)),
           "best_origin": int(lo + k), "best_origin_in_key": int(lo + k - bur.A // bur.stride),
           "empty_share_at_best": round(float(bad[k] / len(c)), 4), "empty_share_min": round(float(bad.min() / len(c)), 4)}
    if with_host:
        mu, sd, _ = bur.host_stats(c)
        out["z"] = round(float((sc[k] - mu) / sd), 3)
        if true_origin is not None:
            out["z_true"] = round(float((sc[true_origin - lo] - mu) / sd), 3) if lo <= true_origin < lo + len(sc) else None
    null = np.empty(n_shuf)
    for i in range(n_shuf):
        s2, _ = strided_scores(bur.SA, rng.permutation(c), P4, bur.stride, lo, lo + len(sc), bur.pen)
        null[i] = s2.max()
    p, zs = gumbel_p(float(sc[k]), null)
    out["p_shuffle"], out["z_shuffle"] = p, round(float(zs), 3)
    if true_origin is not None:
        out["found_true"] = bool(lo + k == true_origin)
    return out


def test_list():
    return [(s, t) for s in SCHEMES for t in ("B3", "B1_part2", "B1")]


def plan_tests(lines):
    """Which tests run (>= MIN_NUMBERS numbers fit in the key, non-empty region), with their sizes. Uses only
    the numbers' values, not any decode."""
    tg, rows = targets(), []
    for s, t in test_list():
        bur = buried(s, lines)
        cc = bur.numbers(tg[t])
        lo, hi = bur.region(cc) if len(cc) else (0, 0)
        rows.append({"scheme": s, "target": t, "n_numbers": int(len(cc)), "dropped": int(len(tg[t]) - len(cc)),
                     "n_origins": int(max(hi - lo, 0)), "runs": bool(len(cc) >= MIN_NUMBERS and hi > lo)})
    return rows


def thresholds(lines, plan):
    """Burying z threshold: per-origin Bonferroni over every region origin of every test, alpha = 0.01, using
    the pooled host z distribution (Gaussian and exponential tail fits; the larger is used). Shuffle threshold:
    Gumbel p <= 0.01 / (number of tests). Uses host scores only, never the key region."""
    from beale.letter_scan import ZBINS, _tail_fit
    tg = targets()
    hist = np.zeros(len(ZBINS) - 1, np.int64)
    n_tot = 0
    for row in plan:
        if not row["runs"]:
            continue
        bur = buried(row["scheme"], lines)
        cc = bur.numbers(tg[row["target"]])
        _, _, z = bur.host_stats(cc)
        hist += np.histogram(np.clip(z, ZBINS[0], ZBINS[-1] - 1e-6), ZBINS)[0]
        n_tot += row["n_origins"]
    n_tests = sum(r["runs"] for r in plan)
    fit = _tail_fit(hist, n_tot / ALPHA)
    from statistics import NormalDist
    z_gauss = NormalDist().inv_cdf(1 - ALPHA / n_tot)
    z_star = max(z_gauss, fit["gauss_fit"]["z_at_1_over_N"], fit["exp_fit"]["z_at_1_over_N"], Z_FLOOR)
    return {"n_tests": int(n_tests), "n_region_origins_total": int(n_tot), "alpha": ALPHA,
            "z_star": round(float(z_star), 3), "z_gauss_bonferroni": round(float(z_gauss), 3),
            "tail_fit": fit, "p_star": ALPHA / n_tests,
            "rule": "flag = burying z >= z_star AND shuffle Gumbel p <= p_star AND best origin = the region maximum"}


# --- encoding controls
def b2_plain():
    C = S.load_ciphers()
    return np.array([ord(x) - 97 for x in S.decode(C["B2"], S.load_doi()[0]) if "a" <= x <= "z"], np.int64)


_ENG = []


def english_plain(n, rng):
    """A running-prose passage of n letters from Moby-Dick or Pride and Prejudice (not the host)."""
    from beale.letter_scan import ENGLISH_MIN, _quad_mean
    from beale.letter_scan import letter_stream
    from beale.ngram import strip_gutenberg
    if not _ENG:
        for f in ("pg2701.txt", "pg1342.txt"):
            _ENG.append(letter_stream(strip_gutenberg((ROOT / "data/corpus/gutenberg" / f).read_text(errors="ignore"))))
    while True:
        o = _ENG[int(rng.integers(len(_ENG)))]
        a = int(rng.integers(5000, len(o) - n - 1))
        p = o[a: a + n]
        if _quad_mean(p) >= ENGLISH_MIN:
            return p


def encode(bur, origin, plain, cap, rng):
    """Homophonic encoding under the scheme: each letter -> a random number n <= cap whose slot
    stride*origin + n holds that letter (absent letter -> a random number <= cap)."""
    base = bur.stride * origin
    n = np.arange(1, cap + 1)
    t = base + n
    ok = (t >= bur.A) & (t < bur.B)
    v = np.where(ok, bur.SA[np.clip(t, 0, len(bur.SA) - 1)], -1)
    pos = [n[v == k] for k in range(26)]
    out = np.empty(len(plain), np.int64)
    for i, ch in enumerate(plain):
        p = pos[int(ch)]
        out[i] = p[rng.integers(len(p))] if len(p) else rng.integers(1, cap + 1)
    return out


def replace_random(c, frac, cap, rng):
    c = c.copy()
    k = rng.random(len(c)) < frac
    c[k] = rng.integers(1, cap + 1, int(k.sum()))
    return c


def perturb_lines(lines, q, rng):
    """OCR line-break errors: at each line break (between lines on the same page, no word split at the
    break), with probability q move one word across the break (either direction)."""
    out = [dict(L_) for L_ in lines]
    for i in range(len(out) - 1):
        a, b = out[i], out[i + 1]
        if a["page"] != b["page"] or a.get("split_at_end") or rng.random() >= q:
            continue
        if rng.random() < 0.5 and len(a["words"]) > 1:
            w = a["words"][-1]
            lw = letters_of(w)
            if not a["letters"].endswith(lw):
                continue
            a["words"], b["words"] = a["words"][:-1], [w] + b["words"]
            a["letters"], b["letters"] = a["letters"][: len(a["letters"]) - len(lw)], lw + b["letters"]
        elif len(b["words"]) > 1 and not b.get("head_fragment"):
            w = b["words"][0]
            lw = letters_of(w)
            if not b["letters"].startswith(lw):
                continue
            a["words"], b["words"] = a["words"] + [w], b["words"][1:]
            a["letters"], b["letters"] = a["letters"] + lw, b["letters"][len(lw):]
        for L_ in (a, b):
            L_["words_hs"] = tokenize(" ".join(L_["words"]), split_hyphens=True)
    return out


def control_trial(scheme, enc_lines, dec_bur, ref_c, ptype, frac, rng, thr, pad_pages=3, enc_bur=None):
    """Plant a message in the key under `scheme` (encoded on enc_lines' layout), decode against dec_bur
    (the real pipeline), and report whether the true origin is recovered at the thresholds. The control
    copies the real test's number count, largest number and origin range."""
    if enc_bur is None:
        enc_bur = dec_bur if enc_lines is None else buried(scheme, enc_lines, pad_pages)
    cc = dec_bur.numbers(ref_c)
    cap = int(cc.max())
    lo, hi = dec_bur.region(cc)
    if hi <= lo or len(cc) < MIN_NUMBERS:
        return None
    # the planted key starts on printed text: not on the stand-ins for pp. 1-2 or the blank pages before p. 3
    unit = SCHEMES[scheme][0]
    first_real = dec_bur.A // dec_bur.stride + (PAD_LINES if unit == "line" else pad_pages)
    lo_c = max(lo, first_real - (1 if dec_bur.stride == 1 else 0))
    if hi <= lo_c:
        lo_c = hi - 1
    # ... and on printed text (not inside a block of cipher-number lines, where no letter can be encoded):
    # origins whose numbers 1..cap reach at least half as many letters as the best-supplied origin
    cand = np.arange(lo_c, hi)
    cs = np.concatenate([[0], np.cumsum(dec_bur.SA >= 0)])
    a = np.clip(dec_bur.stride * cand + 1, 0, len(dec_bur.SA))
    b = np.clip(dec_bur.stride * cand + cap + 1, 0, len(dec_bur.SA))
    nv = cs[b] - cs[a]
    cand = cand[nv >= 0.5 * nv.max()]
    origin = int(cand[rng.integers(len(cand))])
    n = len(cc)
    if ptype == "B2":
        b2 = b2_plain()
        a = int(rng.integers(0, max(1, len(b2) - n + 1)))
        plain = np.resize(b2[a:], n) if len(b2) - a < n else b2[a: a + n]
    else:
        plain = english_plain(n, rng)
    c = encode(enc_bur, origin, plain, cap, rng)
    c = replace_random(c, frac, cap, rng)
    r = evaluate(dec_bur, c, N_SHUF_CONTROL, rng, true_origin=origin)
    if r is None:
        return None
    r["detected"] = bool(r["found_true"] and r["z"] >= thr["z_star"] and r["p_shuffle"] <= thr["p_star"])
    r["frac_correct"] = round(float(np.mean(dec_bur.SA[np.clip(dec_bur.stride * origin + c, 0, len(dec_bur.SA) - 1)] == plain)), 3)
    return r


def doi_control_trial(scheme, dec_bur, n, ref_max, ptype, frac, rng, thr):
    """The DoI control: a message of n letters (B2's plaintext or English) encoded under `scheme` on the DoI's
    printed pages (data/derived/doi_layout.json), buried in the host, decoded by the same pipeline."""
    s = dec_bur.stride
    units = dec_bur.key_len // s
    need = min(ref_max, dec_bur.key_len - 1) // s  # units spanned by the numbers
    o_lo = dec_bur.A // s + (1 if SCHEMES[scheme][0] == "line" and s > 1 else 0)  # skip the single pad line
    o_hi = o_lo + max(1, units - need - 1)
    if SCHEMES[scheme][0] == "page":
        o_hi = o_lo + 1  # page schemes: count from the DoI's first page
    origin = int(rng.integers(o_lo, o_hi))
    cap = int(min(ref_max, dec_bur.B - 1 - s * origin))
    if ptype == "B2":
        b2 = b2_plain()
        plain = b2[:n]
    else:
        plain = english_plain(n, rng)
    c = encode(dec_bur, origin, plain, cap, rng)
    c = replace_random(c, frac, cap, rng)
    r = evaluate(dec_bur, c, N_SHUF_CONTROL, rng, true_origin=origin)
    if r is None:
        return None
    r["detected"] = bool(r["found_true"] and r["z"] >= thr["z_star"] and r["p_shuffle"] <= thr["p_star"])
    r["frac_correct"] = round(float(np.mean(dec_bur.SA[np.clip(s * origin + c, 0, len(dec_bur.SA) - 1)] == plain)), 3)
    r["cap"] = cap
    return r


CONTROL_DESIGN = {"f0.1": (0.1, 0.0, 20), "f0": (0.0, 0.0, 10), "f0.2": (0.2, 0.0, 10),
                  "f0.1_ocr0.01": (0.1, 0.01, 10), "f0.1_ocr0.05": (0.1, 0.05, 10)}


def calibrate(seed=11):
    """Plan, thresholds and control power for (c), written to results/reading_rules.json before scoring."""
    t0 = time.time()
    rng = np.random.default_rng(seed)
    K = key_lines()
    plan = plan_tests(K)
    thr = thresholds(K, plan)
    print("thresholds", {k: v for k, v in thr.items() if k != "tail_fit"}, flush=True)
    _save_out("c_plan", plan)
    _save_out("c_thresholds", thr)
    tg = targets()
    power, trials = [], []
    for row in plan:
        if not row["runs"]:
            continue
        s, t = row["scheme"], row["target"]
        bur = buried(s, K)
        for lab, (frac, q, n_tr) in CONTROL_DESIGN.items():
            det = []
            for k in range(n_tr):
                ptype = "B2" if k % 2 == 0 else "english"
                if q > 0:  # the printed layout differs from our OCR reading: encode on a perturbed layout
                    enc = buried(s, perturb_lines(K, q, rng))
                    r = control_trial(s, None, bur, tg[t], ptype, frac, rng, thr, enc_bur=enc)
                else:
                    r = control_trial(s, None, bur, tg[t], ptype, frac, rng, thr)
                if r is None:
                    continue
                r.update(scheme=s, target=t, design=lab, plain=ptype)
                trials.append(r)
                det.append(r["detected"])
            power.append({"scheme": s, "target": t, "design": lab, "n": len(det),
                          "power": round(float(np.mean(det)), 3) if det else None})
        pw = {p_["design"]: p_["power"] for p_ in power if p_["scheme"] == s and p_["target"] == t}
        print(f"{s:20s} {t:9s} {pw}  {time.time() - t0:.0f}s", flush=True)
    _save_out("c_control_pamphlet", {"design": {k: {"replace_frac": v[0], "ocr_break_move_rate": v[1], "trials": v[2]}
                                                for k, v in CONTROL_DESIGN.items()},
                                     "power": power, "trials": trials})
    # the DoI control: page-relative counting (and every other scheme) on the DoI's printed pages
    D = doi_lines()
    dpow, dtr = [], []
    for s in SCHEMES:
        bur = buried(s, D, pad_pages=0)
        for n, ref_max, lab in ((763, 1005, "B2_full"), (618, 975, "B3_len"), (314, 2906, "B1p2_len")):
            for frac in (0.0, 0.1):
                det = []
                for k in range(10):
                    ptype = "B2" if (lab == "B2_full" or k % 2 == 0) else "english"
                    r = doi_control_trial(s, bur, n, ref_max, ptype, frac, rng, thr)
                    if r is None:
                        continue
                    r.update(scheme=s, length=lab, frac=frac, plain=ptype)
                    dtr.append(r)
                    det.append(r["detected"])
                dpow.append({"scheme": s, "length": lab, "replace_frac": frac, "n": len(det),
                             "power": round(float(np.mean(det)), 3) if det else None})
        print(f"DoI control {s:20s} {[(p_['length'], p_['replace_frac'], p_['power']) for p_ in dpow if p_['scheme'] == s]}", flush=True)
    _save_out("c_control_doi", {"power": dpow, "trials": dtr})
    print(f"calibrate done in {time.time() - t0:.0f}s")


# ============================================================================ (d) numerals counted as words
# Variant tokenizer: as v3 (m6_keysearch.tokenize, same markup cleaning), but a run of digits ("1776", "4th",
# "1,000", "3:16", "1820-21") and "&" / "&c" also count as words. Hyphen conventions as in v3: with
# split_hyphens=False a hyphenated run is one word ("1820-21", "20-year"); with True each part counts.
_WORD = r"[^\W\d_]+(?:'[^\W\d_]+)*"
_NUM = r"\d+(?:[,.:]\d+)*[^\W\d_]*"
NUM_RE = re.compile(rf"(?:{_NUM}|{_WORD})(?:-(?:{_NUM}|{_WORD}))*|&c\b|&")
NUM_RE_HSPLIT = re.compile(rf"{_NUM}|{_WORD}|&c\b|&")
# the letter an encoder could take from a numeral: the initial of its leading digit's name ("1776" -> one)
_DIGIT_NAME = dict(zip("0123456789", "zottffssen"))


def numeral_tokenize(text, split_hyphens=False):
    return (NUM_RE_HSPLIT if split_hyphens else NUM_RE).findall(clean_markup(text))


_DIG = re.compile(r"\d")


def _tok_letter(t):
    ch = t[0]
    if _DIG.match(ch):
        import unicodedata
        return _DIGIT_NAME[str(unicodedata.decimal(ch, 0))]
    if ch == "&":
        return "e" if t == "&c" else "a"
    return ch


def is_numeral(t):
    return t[0] == "&" or bool(_DIG.match(t[0]))


def numeral_initials(text, split_hyphens=False, tokens=None):
    toks = numeral_tokenize(text, split_hyphens) if tokens is None else tokens
    s = "".join(_tok_letter(t) for t in toks)
    if not s.isascii():
        s = s.translate(_FOLD)
    return np.frombuffer(s.lower().encode("ascii"), np.uint8).astype(np.int64) - 97


NUM_WINDOW = 3000
NUM_MIN = 10  # >= 1 numeral or '&' per 300 words somewhere in the book


def numeral_density(tokens):
    """-> (number of numeral/& tokens, the largest count in any NUM_WINDOW-token window, positions)."""
    flag = np.fromiter((is_numeral(t) for t in tokens), bool, len(tokens))
    n = int(flag.sum())
    if n == 0:
        return 0, 0, flag
    if len(flag) <= NUM_WINDOW:
        return n, n, flag
    cs = np.concatenate([[0], np.cumsum(flag)])
    return n, int((cs[NUM_WINDOW:] - cs[:-NUM_WINDOW]).max()), flag


def _num_targets():
    from beale.gutenberg_scan import TARGETS
    quad = {k: TARGETS["quad"][k] for k in ("B3", "B1_part2", "B1")}
    alpha = {k: TARGETS["alpha"][k] for k in ("B3", "B1_part2", "B1_part1")}
    return {"quad": quad, "alpha": alpha}, {"quad": {k: quad[k] for k in ("B3", "B1_part2")},
                                            "alpha": {k: alpha[k] for k in ("B3", "B1_part2")}}


def _span_numerals(hits, flag, targets):
    for h in hits:
        c = targets[h["stat"]][h["target"]]
        s0 = h["start"] - 1
        h["numerals_in_span"] = int(flag[s0: s0 + int(c.max())].sum())


def score_body_numeral(book_id, title, body, measure_only=False, num_min=NUM_MIN):
    """score_body (beale.gutenberg_scan) on the numeral-counting word streams. Fields: numeral density, and
    if the book qualifies (>= NUM_MIN numerals in some NUM_WINDOW-word window): n_words, quad, alpha
    (hyphenated = 1 word) and n_words_hs, quad_hs, alpha_hs (hyphenated = 2) for B3, B1 part 2 and B1."""
    from beale.gutenberg_scan import find_hits, min_words, scan_words
    T1, T2 = _num_targets()
    toks = numeral_tokenize(body)
    n_num, wmax, flag = numeral_density(toks)
    fields = {"tok": "v3+numerals", "n_words": len(toks), "n_numerals": n_num, "max_numerals_in_3000": wmax,
              "n_words_v3": len(tokenize(body))}
    if wmax < num_min:
        fields["status"] = "sparse"
        return fields, []
    if measure_only:
        fields["status"] = "qualifies"
        return fields, []
    W = numeral_initials(body, tokens=toks)
    if len(W) < min_words(T1):
        fields["status"] = "too_short"
        return fields, []
    fields["status"] = "ok"
    scan = scan_words(W, T1)
    fields.update(scan)
    hits = find_hits(book_id, title, W, scan, lambda: toks, targets=T1)
    _span_numerals(hits, flag, T1)
    toks_h = numeral_tokenize(body, split_hyphens=True)
    if len(toks_h) != len(toks):
        Wh = numeral_initials(body, tokens=toks_h)
        flag_h = np.fromiter((is_numeral(t) for t in toks_h), bool, len(toks_h))
        fields["n_words_hs"] = int(len(Wh))
        sh = scan_words(Wh, T2)
        fields["quad_hs"], fields["alpha_hs"] = sh["quad"], sh["alpha"]
        hh = find_hits(book_id, title, Wh, sh, lambda: toks_h, targets=T2)
        _span_numerals(hh, flag_h, T2)
        for h in hh:
            h["hyphens"] = "split"
        hits += hh
    for h in hits:
        h["tok"] = "v3+numerals"
    return fields, hits


def main_scan_sources():
    """id -> source label of the main scan's latest ok record (the copy that scan used)."""
    out = {}
    for ln in (ROOT / "data/derived/gutenberg_scan/results.jsonl").read_text(errors="replace").splitlines():
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if r.get("status") == "ok":
            out[int(r["id"])] = r.get("source", "mirror")
        elif int(r.get("id", -1)) in out and r.get("status") in ("too_short",):
            out.pop(int(r["id"]))
    return out


def all_shards():
    from beale.hf_scan import Source
    out = []
    for key in ("manu", "pgen", "sedthh"):
        src = Source(key)
        out += [(src, p) for p in src.files()]
    return out


def numeral_sample(n_scan=12, seed=3):
    """Run-time estimate before the rescan: numeral density of every eligible book in 3 sample shards (one
    per source), and the full numeral scan timed on a sample of the qualifying ones."""
    from beale.ngram import strip_gutenberg
    rng = np.random.default_rng(seed)
    srcmap = main_scan_sources()
    shards = all_shards()
    picks = {}
    for i, (src, p) in enumerate(shards):
        picks.setdefault(src.key, []).append(i)
    chosen = [picks["manu"][7], picks["pgen"][11], picks["sedthh"][5]]
    rows, scan_rows = [], []
    t_tok = 0.0
    seen = set()
    for i in chosen:
        src, p = shards[i]
        for bid, raw, text in src.iter_books(p):
            if bid is None or srcmap.get(bid) != src.label or bid in seen:
                continue
            seen.add(bid)
            t = time.time()
            body = strip_gutenberg(text)
            f, _ = score_body_numeral(bid, "", body, measure_only=True)
            t_tok += time.time() - t
            f.update(id=bid, source=src.key, secs_measure=round(time.time() - t, 3))
            rows.append(f)
        print(f"sample shard {p.name}: {len(rows)} books so far", flush=True)
    q = [r for r in rows if r["status"] == "qualifies"]
    for r in rng.permutation(len(q))[:n_scan]:
        scan_rows.append(q[int(r)])
    # time the full scan on the chosen qualifying books (re-read them)
    want = {r["id"] for r in scan_rows}
    timed = []
    for i in chosen:
        src, p = shards[i]
        for bid, raw, text in src.iter_books(p):
            if bid in want and srcmap.get(bid) == src.label:
                want.discard(bid)
                body = strip_gutenberg(text)
                t = time.time()
                f, hits = score_body_numeral(bid, "", body)
                timed.append({"id": bid, "n_words": f["n_words"], "secs": round(time.time() - t, 2), "n_hits": len(hits)})
                print(timed[-1], flush=True)
    n_eligible = sum(1 for v in srcmap.values() if v.startswith("hf:"))
    frac_q = len(q) / len(rows)
    words_q = np.mean([r["n_words"] for r in q])
    sec_per_word = sum(t["secs"] for t in timed) / sum(t["n_words"] for t in timed)
    est = {"sample_books": len(rows), "qualifying": len(q), "qualifying_frac": round(frac_q, 4),
           "by_source": {k: {"n": sum(r["source"] == k for r in rows),
                             "qualifying_frac": round(float(np.mean([r["status"] == "qualifies" for r in rows if r["source"] == k])), 4)}
                         for k in ("manu", "pgen", "sedthh")},
           "mean_measure_secs_per_book": round(t_tok / len(rows), 4), "timed_scans": timed,
           "scan_secs_per_1000_words": round(1000 * sec_per_word, 4), "mean_words_qualifying": round(float(words_q)),
           "n_eligible_books": n_eligible,
           "est_qualifying_books": round(n_eligible * frac_q),
           "est_cpu_hours_measure": round(n_eligible * t_tok / len(rows) / 3600, 2),
           "est_cpu_hours_scan": round(n_eligible * frac_q * words_q * sec_per_word / 3600, 2)}
    est["est_wall_hours_2_workers"] = round((est["est_cpu_hours_measure"] + est["est_cpu_hours_scan"]) / 2, 2)
    est["max_numerals_in_3000_quantiles"] = {str(qq): float(np.quantile([r["max_numerals_in_3000"] for r in rows], qq))
                                             for qq in (0.1, 0.25, 0.5, 0.75, 0.9)}
    _save_out("d_runtime_estimate", est)
    print(json.dumps({k: v for k, v in est.items() if k != "timed_scans"}, indent=1))
    return est


# ---------------------------------------------------------------------------- (d) positive control
NUMERAL_POOL = ["1776", "1774", "1820", "1822", "4th", "2d", "3d", "1st", "13", "12", "3", "7", "10", "&", "&c", "1,000",
                "21", "5", "§", "IV"]


def numeral_control(n_trials=10, seed=5, rates=(0.0, 1 / 300, 1 / 100, 1 / 50), out_key="d_control"):
    """A DoI-like key containing numerals: the Declaration's words with numerals ('1776', '4th', '&', '&c', ...)
    inserted at a given rate, buried after word ~50,000 of the Federalist (as text, so both tokenizers see
    the same document). A message (B2's plaintext or English) is encoded counting numerals as words, with
    10% of numbers replaced at random (B2-like error) or none; the numbers follow the target cipher's
    distribution (letter_scan.encode_letters style). Scanned as the rescan scans: the main scan's v3 stream
    and the numeral stream, z >= 7.0 at the true start = found."""
    from beale.ngram import strip_gutenberg
    rng = np.random.default_rng(seed)
    host = strip_gutenberg((ROOT / "data/corpus/gutenberg/pg1404.txt").read_text(errors="ignore"))
    paras = host.split("\n\n")
    acc, cut = 0, 0
    for i, p_ in enumerate(paras):
        acc += len(tokenize(p_))
        if acc >= 50_000:
            cut = i + 1
            break
    before, after = "\n\n".join(paras[:cut]) + "\n\n", "\n\n" + "\n\n".join(paras[cut:])
    doi = [t[0] for t in json.loads((ROOT / "data/sources/wikisource.json").read_text())["doi_tokens"]]
    tg = targets()
    rows = []
    for rate in rates:
        for tname in ("B3", "B1_part2"):
            ref = tg[tname]
            for frac in (0.0, 0.1):
                for k in range(n_trials):
                    words = []
                    for w in doi:
                        words.append(w)
                        if rng.random() < rate:
                            nm = NUMERAL_POOL[int(rng.integers(len(NUMERAL_POOL) - 2))]  # not '§' / 'IV'
                            words.append(nm)
                    key = " ".join(words)
                    text = before + key + after
                    toks_v = numeral_tokenize(key)
                    kv = numeral_initials(key, tokens=toks_v)
                    isnum = np.array([is_numeral(t) for t in toks_v])
                    n = len(ref)
                    maxc = min(int(ref.max()), len(kv))
                    plain = b2_plain()[:n] if k % 2 == 0 else english_plain(n, rng)
                    pos = [np.flatnonzero((kv[:maxc] == L) & ~isnum[:maxc]) + 1 for L in range(26)]
                    c = np.empty(n, np.int64)
                    refc = ref[ref <= maxc]
                    for i, ch in enumerate(plain):
                        p = pos[int(ch)]
                        if len(p) == 0:
                            c[i] = rng.integers(1, maxc + 1)
                            continue
                        t = int(rng.choice(refc))
                        j = np.searchsorted(p, t)
                        cand = p[max(j - 1, 0): j + 1]
                        c[i] = cand[np.argmin(np.abs(cand - t))]
                    c = replace_random(c, frac, maxc, rng)
                    n_num_span = int(isnum[: int(c.max())].sum())
                    res = {"rate": round(rate, 5), "target": tname, "replace_frac": frac, "plain": "B2" if k % 2 == 0 else "english",
                           "numerals_in_span": n_num_span,
                           "frac_correct_variant": round(float(np.mean(kv[c - 1] == plain)), 3)}
                    for lab, W, s_true in (("v3", word_initials(text), len(tokenize(before)) + 1),
                                           ("numeral", numeral_initials(text), len(numeral_tokenize(before)) + 1)):
                        sc = slide_scores(W, c, P4)
                        mu, sd = sc.mean(), sc.std()
                        b = int(np.argmax(sc))
                        res[f"{lab}_z_best"] = round(float((sc[b] - mu) / sd), 3)
                        res[f"{lab}_z_true"] = round(float((sc[s_true - 1] - mu) / sd), 3)
                        res[f"{lab}_found"] = bool(b == s_true - 1 and (sc[b] - mu) / sd >= 7.0)
                    if rate > 0:  # what v3 reads at the true start: share of letters still right
                        kv3 = word_initials(key)
                        ok = c - 1 < len(kv3)
                        res["frac_correct_v3"] = round(float(np.mean(kv3[np.minimum(c - 1, len(kv3) - 1)] == plain)), 3)
                    rows.append(res)
                sub = [r for r in rows if r["rate"] == round(rate, 5) and r["target"] == tname and r["replace_frac"] == frac]
                print(f"rate {rate:.4f} {tname:9s} f={frac}: numerals in span {np.mean([r['numerals_in_span'] for r in sub]):.1f}; "
                      f"v3 found {np.mean([r['v3_found'] for r in sub]):.2f} (z_true {np.mean([r['v3_z_true'] for r in sub]):.1f}); "
                      f"numeral found {np.mean([r['numeral_found'] for r in sub]):.2f} (z_true {np.mean([r['numeral_z_true'] for r in sub]):.1f})",
                      flush=True)
    summ = []
    for rate in sorted({r["rate"] for r in rows}):
        for tname in ("B3", "B1_part2"):
            for frac in (0.0, 0.1):
                sub = [r for r in rows if r["rate"] == rate and r["target"] == tname and r["replace_frac"] == frac]
                summ.append({"rate_per_word": rate, "target": tname, "replace_frac": frac, "n": len(sub),
                             "mean_numerals_in_span": round(float(np.mean([r["numerals_in_span"] for r in sub])), 2),
                             "power_v3": round(float(np.mean([r["v3_found"] for r in sub])), 3),
                             "power_numeral": round(float(np.mean([r["numeral_found"] for r in sub])), 3),
                             "mean_z_true_v3": round(float(np.mean([r["v3_z_true"] for r in sub])), 2),
                             "mean_z_true_numeral": round(float(np.mean([r["numeral_z_true"] for r in sub])), 2)})
    _save_out(out_key, {"summary": summ, "trials": rows})
    return summ


# ---------------------------------------------------------------------------- (d) the rescan
class NumOut:
    def __init__(self, k=None):
        NUM_DIR.mkdir(parents=True, exist_ok=True)
        self.results, self.hits, self.logf = NUM_DIR / "results.jsonl", NUM_DIR / "hits.jsonl", NUM_DIR / "run.log"
        self.stop = NUM_DIR / "STOP"
        self.k = k

    @staticmethod
    def _append(path, line):
        import fcntl
        with open(path, "a", encoding="utf-8") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.write(line + "\n")
            f.flush()
            os.fsync(f.fileno())
            fcntl.flock(f, fcntl.LOCK_UN)

    def append_json(self, path, obj):
        self._append(path, json.dumps(obj, ensure_ascii=False))

    def log(self, msg):
        from beale.gutenberg_scan import now_iso
        line = f"{now_iso()} [w{self.k}] {msg}"
        self._append(self.logf, line)
        print(line, flush=True)

    def done_ids(self):
        st = set()
        if self.results.exists():
            for ln in self.results.read_text(encoding="utf-8", errors="replace").splitlines():
                try:
                    st.add(int(json.loads(ln)["id"]))
                except (ValueError, KeyError, TypeError):
                    continue
        return st


def aggregate_progress():
    ws = []
    for f in sorted(NUM_DIR.glob("progress_w*.json")):
        try:
            ws.append(json.loads(f.read_text()))
        except (OSError, ValueError):
            continue
    if not ws:
        return {}
    keys = ("books_this_run", "scanned_this_run", "sparse_this_run", "too_short_this_run", "errors_this_run",
            "hits_this_run", "words_scanned_this_run", "shards_done", "shards_total", "recorded_total")
    agg = {k: sum(w.get(k, 0) for w in ws) for k in keys}
    agg["recorded_total"] = max((w.get("recorded_total", 0) for w in ws), default=0)
    agg["eligible_total"] = ws[0].get("eligible_total")
    agg["workers"] = {w["worker"]: {"pid": w.get("pid"), "last_update": w.get("last_update"), "state": w.get("state"),
                                    "eta_at": w.get("eta_at"), "current_shard": w.get("current_shard"),
                                    "shards_done": w.get("shards_done"), "shards_total": w.get("shards_total")}
                      for w in ws}
    etas = [w.get("eta_at") for w in ws if w.get("eta_at")]
    agg["eta_at"] = max(etas) if etas else None
    from beale.gutenberg_scan import now_iso
    agg["last_update"] = now_iso()
    tmp = NUM_DIR / "progress.json.tmp"
    tmp.write_text(json.dumps(agg, indent=1))
    os.replace(tmp, NUM_DIR / "progress.json")
    return agg


def numeral_worker(k, n_workers):
    """Worker k of n: the shards with index % n == k (manu, then pg-en, then sedthh, as listed by
    hf_scan.Source.files()); each book is rescanned from the copy the main scan used. Every book gets a
    record (status ok | sparse | too_short | error), so a restart skips it. Stop: touch NUM_DIR/STOP."""
    import signal
    from datetime import datetime, timedelta
    from beale.gutenberg_scan import INDEX_PATH, now_iso, parse_index
    from beale.ngram import strip_gutenberg
    out = NumOut(k)
    term = {"flag": False}
    signal.signal(signal.SIGTERM, lambda *_: term.update(flag=True))
    should_stop = lambda: term["flag"] or out.stop.exists()  # noqa: E731
    entries, _ = parse_index(INDEX_PATH)
    titles = {e.id: e.title for e in entries}
    srcmap = main_scan_sources()
    eligible = {i for i, s in srcmap.items() if s.startswith("hf:")}
    done = out.done_ids()
    shards = all_shards()
    mine = [(i, src, p) for i, (src, p) in enumerate(shards) if i % n_workers == k]
    out.log(f"numeral worker {k}/{n_workers} start (pid {os.getpid()}): {len(mine)} shards, "
            f"{len(eligible)} eligible books overall, {len(done)} already recorded")
    t0, started = time.time(), now_iso()
    st = Counter()
    n_words = 0
    shards_done = 0
    seen = set()
    eligible_mine_est = len(eligible) / n_workers

    def progress(cur="", state="running"):
        el = time.time() - t0
        rate = st["books"] / el if el > 0 else None
        left = max(0.0, eligible_mine_est - (len(done & eligible) / n_workers) - st["books"])
        # scanning dominates; use the measured books/s of this run
        eta = left / rate if rate else None
        (NUM_DIR / f"progress_w{k}.json").write_text(json.dumps({
            "worker": k, "pid": os.getpid(), "state": state, "run_started_at": started, "last_update": now_iso(),
            "books_this_run": st["books"], "scanned_this_run": st["ok"], "sparse_this_run": st["sparse"],
            "too_short_this_run": st["too_short"], "errors_this_run": st["error"], "hits_this_run": st["hits"],
            "words_scanned_this_run": n_words, "shards_done": shards_done, "shards_total": len(mine),
            "current_shard": cur, "recorded_total": len(done) + st["books"], "eligible_total": len(eligible),
            "eta_at": (datetime.now() + timedelta(seconds=eta)).isoformat(timespec="seconds") if eta else None},
            indent=1))
        aggregate_progress()

    why = "all shards done"
    try:
        for i, src, p in mine:
            if should_stop():
                break
            progress(p.name)
            for bid, raw, text in src.iter_books(p):
                if should_stop():
                    break
                if bid is None or bid in seen or bid in done or srcmap.get(bid) != src.label:
                    continue
                seen.add(bid)
                t = time.time()
                rec = {"id": bid, "title": titles.get(bid, ""), "file": p.name, "source": src.label}
                if raw is not None and len(str(raw)) <= 64:
                    rec["raw_id"] = str(raw)
                hits = []
                try:
                    fields, hits = score_body_numeral(bid, rec["title"], strip_gutenberg(text))
                    rec.update(fields)
                except Exception as ex:  # recorded; rerun with numeral-worker --retry-errors is not needed often
                    rec.update(status="error", error=repr(ex)[:300])
                    out.log(f"ERROR id={bid}: {ex!r}")
                for h in hits:
                    h["source"] = src.label
                rec["n_hits"] = len(hits)
                rec["secs"] = round(time.time() - t, 2)
                rec["t"] = now_iso()
                out.append_json(out.results, rec)
                for h in hits:
                    out.append_json(out.hits, h)
                st["books"] += 1
                st[rec["status"]] += 1
                st["hits"] += len(hits)
                if rec["status"] == "ok":
                    n_words += rec["n_words"]
                    zs = " ".join(f"{s_}:{t_}={v['z']:.1f}" for s_ in ("quad", "alpha", "quad_hs", "alpha_hs")
                                  for t_, v in (rec.get(s_) or {}).items() if v)
                    out.log(f"id={bid} ok {rec['n_words']:,}w num={rec['n_numerals']} max3000={rec['max_numerals_in_3000']} "
                            f"{rec['secs']}s | {zs}" + (f" *** {len(hits)} HIT(S) ***" if hits else ""))
                if st["books"] % 25 == 0:
                    progress(p.name)
            if should_stop():
                break
            shards_done += 1
            out.log(f"shard done {p.name} ({shards_done}/{len(mine)})")
    except KeyboardInterrupt:
        why = "KeyboardInterrupt"
    if should_stop():
        why = "STOP file" if out.stop.exists() else "SIGTERM"
    progress("", state="stopped" if why != "all shards done" else "finished")
    out.log(f"numeral worker {k} end: {why}; {st['books']} books ({st['ok']} scanned, {st['sparse']} sparse), "
            f"{st['hits']} hits")
    return 0


def numeral_status():
    agg = aggregate_progress()
    res = NUM_DIR / "results.jsonl"
    if res.exists():  # exact count of books recorded (the workers' own counters only see their half)
        with open(res, "rb") as f:
            agg["books_recorded_in_results_jsonl"] = sum(1 for _ in f)
        agg["eligible_books_left_approx"] = agg.get("eligible_total", 0) - agg["books_recorded_in_results_jsonl"]
    print(json.dumps(agg, indent=1))
    return agg


# ---------------------------------------------------------------------------- (c) scoring the real ciphers
def _key_text_at(bur, scheme, lines, origin, pad_pages=3):
    """A short description of where an origin sits in the pamphlet."""
    unit = SCHEMES[scheme][0]
    units = units_of(lines, unit, pad_pages)
    u = origin - bur.A // bur.stride
    if not 0 <= u < len(units) or units[u] is None:
        return f"unit {u} (pad)"
    x = units[u]
    if unit == "line":
        return f"p{x['page']} line {x['line_on_page']}: {x['text'][:70]}"
    return f"p{x[0]['page']}: {x[0]['text'][:60]}"


def score(seed=21):
    """Score B3, B1 part 2 and B1 on every (c) test at the thresholds written in results/reading_rules.json."""
    d = _load_out()
    thr, plan = d["c_thresholds"], d["c_plan"]
    rng = np.random.default_rng(seed)
    K = key_lines()
    tg = targets()
    tg_extra = {"B1_part2_207": tg["B1"][207:]}
    rows = []
    for row in plan:
        if not row["runs"]:
            continue
        s, t = row["scheme"], row["target"]
        bur = buried(s, K)
        for tname, c in [(t, tg[t])] + ([("B1_part2_207", tg_extra["B1_part2_207"])] if t == "B1_part2" else []):
            cc = bur.numbers(c)
            r = evaluate(bur, cc, N_SHUF_REAL, rng)
            if r is None:
                continue
            o = r["best_origin"]
            dec = bur.SA[np.clip(bur.stride * o + cc, 0, len(bur.SA) - 1)]
            r.update(scheme=s, target=tname, in_family=tname == t,
                     flag=bool(r["z"] >= thr["z_star"] and r["p_shuffle"] <= thr["p_star"]),
                     decode="".join(chr(97 + int(x)) if x >= 0 else "." for x in dec[:80]),
                     where=_key_text_at(bur, s, K, o))
            rows.append(r)
            print(f"{s:20s} {tname:13s} n={r['n_numbers']:3d} origins={r['n_origins']:4d} z={r['z']:6.2f} "
                  f"p_shuf={r['p_shuffle']:.3g} empty@best={r['empty_share_at_best']:.2f} min_empty={r['empty_share_min']:.2f}"
                  f"{'  <-- FLAG' if r['flag'] else ''}", flush=True)
    fam = [r for r in rows if r["in_family"]]
    summ = {"n_tests": len(fam), "n_flags": sum(r["flag"] for r in fam),
            "max_z": max(r["z"] for r in fam), "max_z_test": max(fam, key=lambda r: r["z"])["scheme"] + "/" + max(fam, key=lambda r: r["z"])["target"],
            "min_p_shuffle": min(r["p_shuffle"] for r in fam),
            "min_p_test": min(fam, key=lambda r: r["p_shuffle"])["scheme"] + "/" + min(fam, key=lambda r: r["p_shuffle"])["target"],
            "n_incompatible_min_empty_gt_0.25": sum(r["empty_share_min"] > 0.25 for r in fam)}
    _save_out("c_results", {"summary": summ, "rows": rows})
    print(json.dumps(summ, indent=1))
    return summ


# ---------------------------------------------------------------------------- (d) triage
def _read_jsonl(path):
    rows = []
    if path.exists():
        for ln in path.read_text(errors="replace").splitlines():
            try:
                rows.append(json.loads(ln))
            except ValueError:
                continue
    return rows


def _pass_summary(last):
    st = Counter(r["status"] for r in last.values())
    by_src = defaultdict(Counter)
    for r in last.values():
        by_src[r["source"].split("@")[0]][r["status"]] += 1
    zmax = defaultdict(list)
    for r in last.values():
        if r["status"] != "ok":
            continue
        for stat in ("quad", "alpha", "quad_hs", "alpha_hs"):
            for k, v in (r.get(stat) or {}).items():
                if v:
                    zmax[f"{stat}:{k}"].append(v["z"])
    by_backend = defaultdict(Counter)
    for r in last.values():
        by_backend[r.get("backend", "cpu")][r["status"]] += 1
    return {"books_recorded": len(last), "status": dict(st), "by_source": {k: dict(v) for k, v in by_src.items()},
            "by_backend": {k: dict(v) for k, v in by_backend.items()},
            "words_scanned": int(sum(r.get("n_words", 0) for r in last.values() if r["status"] == "ok")),
            "z_max_by_stat": {k: {"n": len(v), "max": round(max(v), 3), "p99": round(float(np.quantile(v, 0.99)), 3),
                                  "n_ge_7": int(sum(x >= 7 for x in v))} for k, v in sorted(zmax.items())}}


def numeral_triage():
    """Summaries of both rescan passes and triage of their hits under the acceptance rule: hits whose key span
    holds no numeral duplicate a v3 start (main-scan triage); then the tags; the rest are listed for the by-eye
    A4 read (with the span's numeral share) and, if they survive, A2 (heldout_halves)."""
    from beale.gutenberg_scan import TARGETS
    main = {int(r["id"]): r for r in _read_jsonl(NUM_DIR / "results.jsonl")}
    fol = {int(r["id"]): r for r in _read_jsonl(NUM_DIR / "results_followup.jsonl")}
    hits = [dict(h, **{"pass": h.get("pass", "main")}) for h in _read_jsonl(NUM_DIR / "hits.jsonl")]
    hits += [dict(h, **{"pass": h.get("pass", FOLLOWUP_PASS)}) for h in _read_jsonl(NUM_DIR / "hits_followup.jsonl")]
    for h in hits:
        h["dup_of_main_scan"] = h.get("numerals_in_span", 0) == 0
        h["tag_artifact"] = bool(h.get("likely_artifact"))
        # aid for the by-eye A4 check (not a filter): share of the key span that is numerals; prose with
        # dates stays near 1-3%, tables and indexes run far higher
        span = int(TARGETS[h["stat"]][h["target"]].max())
        h["span_numeral_share"] = round(h.get("numerals_in_span", 0) / span, 3)
    open_hits = [h for h in hits if not h["dup_of_main_scan"] and not h["tag_artifact"]]
    # coverage: main-pass sparse books by their densest window, and what the follow-up took
    sparse = [r for r in main.values() if r["status"] == "sparse"]
    bins = Counter("0-4" if r["max_numerals_in_3000"] < FOLLOWUP_MIN else f"{FOLLOWUP_MIN}-{NUM_MIN - 1}" for r in sparse)
    srcmap = main_scan_sources()
    n_mirror = sum(1 for v in srcmap.values() if not v.startswith("hf:"))
    n_sedthh = sum(1 for v in srcmap.values() if v.startswith("hf:sedthh"))
    scanned = {i for i, r in main.items() if r["status"] == "ok"} | {i for i, r in fol.items() if r["status"] == "ok"}
    summ = {"main_pass": _pass_summary(main), "followup_pass": _pass_summary(fol) if fol else None,
            "coverage": {"eligible_hf_books": sum(1 for v in srcmap.values() if v.startswith("hf:")),
                         "recorded_main_pass": len(main), "scanned_either_pass": len(scanned),
                         "scanned_from_sedthh": sum(1 for i in scanned if main.get(i, fol.get(i, {})).get("source", "").startswith("hf:sedthh")),
                         "sparse_main_pass_by_max_window": dict(bins),
                         "followup_targets": len(followup_targets()) if (NUM_DIR / "results.jsonl").exists() else 0,
                         "main_scan_books_from_mirror_only": n_mirror, "main_scan_books_from_sedthh": n_sedthh},
            "n_hits": len(hits), "n_hits_by_pass": dict(Counter(h["pass"] for h in hits)),
            "n_hit_books": len({h["id"] for h in hits}),
            "n_dup_no_numeral_in_span": sum(h["dup_of_main_scan"] for h in hits),
            "n_tagged_artifact": sum(h["tag_artifact"] and not h["dup_of_main_scan"] for h in hits),
            "n_open_after_tags": len(open_hits),
            "open_hits": [{k: h.get(k) for k in ("pass", "id", "title", "stat", "target", "hyphens", "z", "start", "numerals_in_span",
                                                 "span_numeral_share", "decode_ioc", "index_like", "cap_density", "decoded",
                                                 "key_words", "source")}
                          for h in sorted(open_hits, key=lambda h: -h["z"])],
            "tagged_hit_books": sorted({(h["id"], h["title"][:60]) for h in hits if h["tag_artifact"]})}
    _save_out("d_triage", summ)
    print(json.dumps({k: v for k, v in summ.items() if k not in ("open_hits", "tagged_hit_books")}, indent=1))
    for h in summ["open_hits"][:80]:
        print(h["pass"], h["id"], h["stat"], h["target"], h.get("hyphens"), h["z"], h["numerals_in_span"], h["span_numeral_share"],
              h["title"][:50], "|", h["decoded"][:60], "|", (h["key_words"] or "")[:80])
    return summ


def heldout_halves(W, c, n_null=1000, seed=0):
    """Acceptance rule A2 for a sliding-start word-initial hit: fix the start with one half of the cipher
    (best start over the whole stream), decode the other half there, and z it against shuffles of that half
    at the same start. Both directions. -> [{fit_half, start, z_heldout}]."""
    rng = np.random.default_rng(seed)
    c = np.asarray(c, np.int64)
    h = len(c) // 2
    out = []
    for fit, test in (("first", (c[:h], c[h:])), ("second", (c[h:], c[:h]))):
        cf, ct = test
        sc = slide_scores(W, cf, P4)
        s0 = int(np.argmax(sc))

        def qm(cc):
            d = W[s0 + cc - 1]
            return float(P4[((d[:-3] * 26 + d[1:-2]) * 26 + d[2:-1]) * 26 + d[3:]].mean())
        obs = qm(ct)
        null = np.array([qm(rng.permutation(ct)) for _ in range(n_null)])
        out.append({"fit_half": fit, "start": s0 + 1, "z_heldout": round(float((obs - null.mean()) / null.std()), 3)})
    return out



# ---------------------------------------------------------------------------- (d) follow-up pass (lower cutoff)
# Coordinator decision 2026-12-04: after the main pass, rescan the books it recorded as `sparse` whose densest
# 3,000-word window holds FOLLOWUP_MIN-9 numerals (>= 1 per 600 words), with the same statistics and threshold.
# Outputs: results_followup.jsonl, hits_followup.jsonl (rows carry "pass": "followup_5to9"), progress_fw*.json.
FOLLOWUP_MIN = 5
FOLLOWUP_PASS = "followup_5to9"


def main_pass_finished():
    """0 = both main-pass workers report state 'finished'; 1 = not yet; 3 = a STOP file is present."""
    if (NUM_DIR / "STOP").exists():
        return 3
    states = []
    for k in (0, 1):
        try:
            states.append(json.loads((NUM_DIR / f"progress_w{k}.json").read_text()).get("state"))
        except (OSError, ValueError):
            states.append(None)
    return 0 if all(x == "finished" for x in states) else 1


def wait_main(poll=300.0):
    out = NumOut("q")
    out.log("follow-up queued: waiting for both main-pass workers to finish")
    t0, last_beat = time.time(), time.time()
    while True:
        r = main_pass_finished()
        if r != 1:
            out.log("main pass finished" if r == 0 else "STOP file present: follow-up not started")
            return r
        if time.time() - last_beat > 3600:
            out.log(f"follow-up still waiting ({(time.time() - t0) / 3600:.1f} h)")
            last_beat = time.time()
        time.sleep(poll)


def followup_targets():
    """id -> (source label, shard file) of main-pass `sparse` books with FOLLOWUP_MIN <= max window < NUM_MIN."""
    tg = {}
    for ln in (NUM_DIR / "results.jsonl").read_text(errors="replace").splitlines():
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if r.get("status") == "sparse" and FOLLOWUP_MIN <= r.get("max_numerals_in_3000", -1) < NUM_MIN:
            tg[int(r["id"])] = (r["source"], r["file"])
    return tg


def numeral_followup_worker(k, n_workers):
    import signal
    from beale.gutenberg_scan import INDEX_PATH, now_iso, parse_index
    from beale.ngram import strip_gutenberg
    out = NumOut(f"f{k}")
    out.results, out.hits = NUM_DIR / "results_followup.jsonl", NUM_DIR / "hits_followup.jsonl"
    term = {"flag": False}
    signal.signal(signal.SIGTERM, lambda *_: term.update(flag=True))
    should_stop = lambda: term["flag"] or out.stop.exists()  # noqa: E731
    titles = {e.id: e.title for e in parse_index(INDEX_PATH)[0]}
    targets_ = followup_targets()
    done = out.done_ids()
    files = sorted({f for _, f in targets_.values()})
    shards = [(src, p) for src, p in all_shards() if p.name in files]
    mine = [(src, p) for i, (src, p) in enumerate(shards) if i % n_workers == k]
    out.log(f"follow-up worker {k}/{n_workers} start (pid {os.getpid()}): {len(targets_)} target books in "
            f"{len(shards)} shards, {len(mine)} shards here, {len(done)} already recorded")
    st, shards_done, seen = Counter(), 0, set()

    def progress(state="running"):
        (NUM_DIR / f"progress_fw{k}.json").write_text(json.dumps({
            "worker": k, "pass": FOLLOWUP_PASS, "pid": os.getpid(), "state": state, "last_update": now_iso(),
            "books_this_run": st["books"], "scanned_this_run": st["ok"], "hits_this_run": st["hits"],
            "shards_done": shards_done, "shards_total": len(mine), "targets_total": len(targets_),
            "recorded_before_run": len(done)}, indent=1))

    why = "all shards done"
    for src, p in mine:
        if should_stop():
            break
        progress()
        for bid, raw, text in src.iter_books(p):
            if should_stop():
                break
            if bid is None or bid in seen or bid in done or bid not in targets_ or targets_[bid][0] != src.label:
                continue
            seen.add(bid)
            t = time.time()
            rec = {"id": bid, "title": titles.get(bid, ""), "file": p.name, "source": src.label, "pass": FOLLOWUP_PASS}
            hits = []
            try:
                fields, hits = score_body_numeral(bid, rec["title"], strip_gutenberg(text), num_min=FOLLOWUP_MIN)
                rec.update(fields)
            except Exception as ex:
                rec.update(status="error", error=repr(ex)[:300])
                out.log(f"ERROR id={bid}: {ex!r}")
            for h in hits:
                h["source"], h["pass"] = src.label, FOLLOWUP_PASS
            rec["n_hits"], rec["secs"], rec["t"] = len(hits), round(time.time() - t, 2), now_iso()
            out.append_json(out.results, rec)
            for h in hits:
                out.append_json(out.hits, h)
            st["books"] += 1
            st[rec["status"]] += 1
            st["hits"] += len(hits)
            if rec["status"] == "ok":
                out.log(f"id={bid} ok {rec['n_words']:,}w max3000={rec['max_numerals_in_3000']} {rec['secs']}s"
                        + (f" *** {len(hits)} HIT(S) ***" if hits else ""))
            if st["books"] % 25 == 0:
                progress()
        if should_stop():
            break
        shards_done += 1
    if should_stop():
        why = "STOP file" if out.stop.exists() else "SIGTERM"
    progress(state="finished" if why == "all shards done" else "stopped")
    out.log(f"follow-up worker {k} end: {why}; {st['books']} books ({st['ok']} scanned), {st['hits']} hits")
    return 0


def numeral_control_followup():
    """The same control at the follow-up band's density (1 numeral per 500 words, i.e. 6 per 3,000)."""
    if "d_control_followup" in _load_out():
        print("d_control_followup already in results/reading_rules.json")
        return
    numeral_control(rates=(1 / 500,), out_key="d_control_followup", seed=6)


# ============================================================================ H238: acrostics in the pamphlet's prose
PROSE_LABELS = ("narrator", "morriss", "beale_may9", "beale_jan4", "beale_jan5")
SUSPECTS = ("ward", "sherman", "hutter", "risque")
_ABBR = re.compile(r"\b(?:Mr|Mrs|Messrs|Dr|St|Va|Mo|Esq|Robt|Jas|Wm|Thos|Geo|Co|No|Vol|viz|vs|etc|[A-Z])\.$")


def sentences(text):
    """Sentence split: after . ! ? (optionally closed by a quote or bracket) followed by a capital or an opening
    quote; abbreviations (Mr., St., Va., single initials ...) do not end a sentence."""
    out, cur = [], []
    toks = text.split()
    for i, t in enumerate(toks):
        cur.append(t)
        nxt = toks[i + 1] if i + 1 < len(toks) else ""
        end = re.search(r"[.!?][\"'”’)\]]*$", t) and not _ABBR.search(t.rstrip("\"'”’)]"))
        if end and (not nxt or re.match(r"[\"'“‘(\[]?[A-Z]", nxt)):
            out.append(" ".join(cur))
            cur = []
    if cur:
        out.append(" ".join(cur))
    return out


def _first_letter(t):
    let = letters_of(t)
    return let[0] if let else ""


def acrostic_streams():
    """{name: letters} for line-initial / line-final (printed lines pp. 3-22), sentence- and paragraph-initial
    (the prose), page-initial / page-final, for the whole pamphlet and for each prose segment."""
    d = json.loads((ROOT / "data/sources/beale_papers_text.json").read_text())
    paras = [p_ for p_ in d["paragraphs"] if p_["label"] in PROSE_LABELS]
    out = {}
    for seg in ("all",) + PROSE_LABELS:
        ps = [p_ for p_ in paras if seg == "all" or p_["label"] == seg]
        out[f"paragraph_initial:{seg}"] = "".join(_first_letter(p_["text"]) for p_ in ps)
        out[f"sentence_initial:{seg}"] = "".join(_first_letter(x) for p_ in ps for x in sentences(p_["text"]))
    # printed lines -> segment label, by locating each line's letters in the labeled paragraph text
    allp = [p_ for p_ in d["paragraphs"] if p_["page"] >= 3]
    lab_text, lab = [], []
    for p_ in allp:
        t = letters_of(p_["text"])
        lab_text.append(t)
        lab += [p_["label"]] * len(t)
    big = "".join(lab_text)
    lines = [L_ for L_ in key_lines() if L_["letters"]]
    ptr, seg_of = 0, []
    for L_ in lines:
        k = big.find(L_["letters"][:30], ptr) if L_["letters"] else -1
        if k < 0:
            seg_of.append(None)
            continue
        seg_of.append(lab[k])
        ptr = k + 1
    for seg in ("all_pages",) + PROSE_LABELS:
        ls = [L_ for L_, g in zip(lines, seg_of) if seg == "all_pages" or g == seg]
        out[f"line_initial:{seg}"] = "".join(L_["letters"][0] for L_ in ls)
        out[f"line_final:{seg}"] = "".join(L_["letters"][-1] for L_ in ls)
    pages = defaultdict(list)
    for L_ in lines:
        pages[L_["page"]].append(L_)
    out["page_initial:all_pages"] = "".join(pages[p_][0]["letters"][0] for p_ in sorted(pages))
    out["page_final:all_pages"] = "".join(pages[p_][-1]["letters"][-1] for p_ in sorted(pages))
    return {k: v for k, v in out.items() if v}, {"lines_unlabelled": int(sum(g is None for g in seg_of))}


def _arr(sx):
    return np.frombuffer(sx.encode("ascii"), np.uint8).astype(np.int64) - 97


def _quads(a):
    return P4[((a[:-3] * 26 + a[1:-2]) * 26 + a[2:-1]) * 26 + a[3:]]


_NG = {}


def _ng():
    if not _NG:
        from beale.ngram import NGram
        ng = NGram.load()
        _NG.update(p1=ng.p1.astype(np.float64), p2=ng.p2.astype(np.float64), p3=ng.p3.astype(np.float64),
                   c4=ng.cond4.astype(np.float64))
    return _NG


def _cond_terms(a):
    """Per position: English log10 P(x_i | x_{i-k..i-1}) for k = 0..3 (unigram ... conditional quadgram)."""
    g = _ng()
    n = len(a)
    u = g["p1"][a]
    b = np.full(n, np.nan)
    t = np.full(n, np.nan)
    q = np.full(n, np.nan)
    if n > 1:
        b[1:] = g["p2"][a[:-1] * 26 + a[1:]] - g["p1"][a[:-1]]
    if n > 2:
        t[2:] = g["p3"][(a[:-2] * 26 + a[1:-1]) * 26 + a[2:]] - g["p2"][a[:-2] * 26 + a[1:-1]]
    if n > 3:
        q[3:] = g["c4"][((a[:-3] * 26 + a[1:-2]) * 26 + a[2:-1]) * 26 + a[3:]]
    return u, b, t, q


_DICTV = {}


def _cover_ends(sx, minlen=3, maxlen=16):
    """E[j, L] = the L letters ending at j form a dictionary word (keyless_b3's pre-1890 dictionary)."""
    if not _DICTV:
        from beale.keyless_b3 import dictionary
        _DICTV["V"] = dictionary()
    V = _DICTV["V"]
    n = len(sx)
    E = np.zeros((n + 1, maxlen + 1), np.bool_)
    for j in range(minlen, n + 1):
        for L in range(minlen, min(maxlen, j) + 1):
            if sx[j - L:j] in V:
                E[j, L] = True
    return E


@njit(cache=True)
def _window_cover(E, w):
    """Letters covered by dictionary words (best segmentation) inside every window of w letters."""
    n = E.shape[0] - 1
    out = np.zeros(max(n - w + 1, 0), np.int64)
    b = np.zeros(w + 1, np.int64)
    for i in range(n - w + 1):
        b[0] = 0
        for t in range(1, w + 1):
            v = b[t - 1]
            for L in range(3, min(t, E.shape[1] - 1) + 1):
                if E[i + t, L] and b[t - L] + L > v:
                    v = b[t - L] + L
            b[t] = v
        out[i] = b[w]
    return out


COVER_WEIGHT = 0.3  # log10 units per covered letter (about 1 bit): rewards windows made of whole words


def window_scores(sx, w, logf):
    """Score of every w-letter window: English log-likelihood ratio against the stream's own letter
    frequencies (unigram .. conditional quadgram inside the window) + COVER_WEIGHT x covered letters."""
    a = _arr(sx)
    if len(a) < w:
        return np.array([])
    u, b, t, q = _cond_terms(a)
    bg = logf[a]
    qq = np.nan_to_num(q)
    cq = np.concatenate([[0.0], np.cumsum(qq)])
    cb = np.concatenate([[0.0], np.cumsum(bg)])
    s0 = np.arange(len(a) - w + 1)
    llr = u[s0] + b[s0 + 1] + t[s0 + 2] + (cq[s0 + w] - cq[s0 + 3]) - (cb[s0 + w] - cb[s0])
    return llr + COVER_WEIGHT * _window_cover(_cover_ends(sx), w)


def _logf(sx):
    f = np.bincount(_arr(sx), minlength=26).astype(float) + 0.5
    return np.log10(f / f.sum())


def whole_llr(sx, logf):
    a = _arr(sx)
    u, b, t, q = _cond_terms(a)
    return float((np.nansum(q[3:]) + u[0] + b[1] + t[2] - logf[a].sum()) / len(a))


ACRO_WINDOWS = (12, 24)
ACRO_MIN_LEN = 30  # streams shorter than this get the name search only
N_SHUF_ACRO = 1000


def acrostic_tests(streams, rng, n_shuf=N_SHUF_ACRO, windows=ACRO_WINDOWS, dirs=("fwd", "bwd")):
    """For each stream and direction: the whole stream's English LLR per letter, and the best 12- and
    24-letter window (window_scores), each against n_shuf within-stream shuffles (Gaussian p for the whole
    stream, Gumbel p for the window maxima). The best window's word coverage is reported (keyless_b3)."""
    from statistics import NormalDist
    from beale.keyless_b3 import word_coverage
    rows = []
    for name, sx0 in streams.items():
        if len(sx0) < ACRO_MIN_LEN:
            continue
        logf = _logf(sx0)
        for direction in dirs:
            sx = sx0 if direction == "fwd" else sx0[::-1]
            sh = ["".join(rng.permutation(list(sx))) for _ in range(n_shuf)]
            obs = whole_llr(sx, logf)
            null = np.array([whole_llr(x, logf) for x in sh])
            z = (obs - null.mean()) / null.std()
            rows.append({"stream": name, "dir": direction, "stat": "whole_llr", "n": len(sx), "obs": round(obs, 4),
                         "z": round(float(z), 3), "p": float(1 - NormalDist().cdf(z))})
            for w in windows:
                if len(sx) < 2 * w:
                    continue
                sc = window_scores(sx, w, logf)
                j = int(np.argmax(sc))
                nl = np.array([window_scores(x, w, logf).max() for x in sh])
                p_, zz = gumbel_p(float(sc[j]), nl)
                txt = sx[j: j + w]
                rows.append({"stream": name, "dir": direction, "stat": f"window{w}", "n": len(sx),
                             "obs": round(float(sc[j]), 3), "z": round(float(zz), 3), "p": p_, "at": j, "text": txt,
                             "coverage": round(word_coverage(txt), 3)})
    return rows


def name_search(streams, rng, n_shuf=2000, names=SUSPECTS):
    """Occurrences of each suspect's name in every stream, forwards and backwards, against within-stream
    shuffles. Per-name p = share of shuffled sets with at least the observed count; family over the names."""
    def count(sts):
        c = Counter()
        for sx in sts.values():
            for nm in names:
                c[nm] += sx.count(nm) + sx[::-1].count(nm)
        return c
    obs = count(streams)
    nulls = [count({k: "".join(rng.permutation(list(v))) for k, v in streams.items()}) for _ in range(n_shuf)]
    where = [(k, nm, d_) for k, sx in streams.items() for nm in names
             for d_, t in (("fwd", sx), ("bwd", sx[::-1])) if nm in t]
    pn = {nm: (float((1 + sum(c[nm] >= obs[nm] for c in nulls)) / (n_shuf + 1)) if obs[nm] > 0 else 1.0) for nm in names}
    return {"observed": {nm: int(obs[nm]) for nm in names}, "found_in": where,
            "null_mean": {nm: float(np.mean([c[nm] for c in nulls])) for nm in names},
            "p_by_name": pn, "p_star_names": ALPHA / len(names)}


def plant(sx, msg, pos):
    return sx[:pos] + msg + sx[pos + len(msg):]


def ocr_noise(sx, rng, sub=0.02, indel=0.01):
    """Recognition and segmentation noise on a stream: each letter replaced at random with prob `sub`;
    with prob `indel` a unit is lost or an extra one appears (a misread line break or sentence end)."""
    out = []
    for ch in sx:
        r = rng.random()
        if r < indel / 2:
            continue
        if r < indel:
            out.append(chr(97 + int(rng.integers(26))))
        out.append(chr(97 + int(rng.integers(26))) if rng.random() < sub else ch)
    return "".join(out)


def _phrases(n_letters, k, rng):
    """k phrases of whole words totaling exactly n_letters, from Moby-Dick's running prose."""
    from beale.ngram import strip_gutenberg
    words = [letters_of(w) for w in tokenize(strip_gutenberg((ROOT / "data/corpus/gutenberg/pg2701.txt").read_text(errors="ignore")))]
    words = [w for w in words if w]
    out = []
    while len(out) < k:
        i = int(rng.integers(5000, len(words) - 50))
        ph = ""
        while len(ph) < n_letters:
            ph += words[i]
            i += 1
        if len(ph) == n_letters:
            out.append(ph)
    return out


ACRO_STREAMS = ("line_initial:all_pages", "line_final:all_pages", "sentence_initial:all", "paragraph_initial:all")


def _h238_plan(streams):
    """Three families, each at alpha = 0.01 (fixed before scoring):
    a) acrostic windows: the 4 whole-pamphlet streams (a window inside one letter is a window of these),
       forwards and backwards, best 12- and 24-letter window;
    b) whole streams read as one message: every stream of >= 30 letters (whole pamphlet and each segment),
       forwards and backwards;
    c) the suspects' names anywhere in any stream, forwards and backwards (per name)."""
    fam_a = [(k, d_, w) for k in ACRO_STREAMS for d_ in ("fwd", "bwd") for w in ACRO_WINDOWS if len(streams[k]) >= 2 * w]
    fam_b = [(k, d_) for k, v in streams.items() if len(v) >= ACRO_MIN_LEN for d_ in ("fwd", "bwd")]
    return fam_a, fam_b


def h238(seed=31, n_ctrl=12):
    """H238 thresholds and controls (nothing real is scored here)."""
    rng = np.random.default_rng(seed)
    streams, info = acrostic_streams()
    fam_a, fam_b = _h238_plan(streams)
    thr = {"family_a_windows": {"n_tests": len(fam_a), "p_star": ALPHA / len(fam_a)},
           "family_b_whole": {"n_tests": len(fam_b), "p_star": ALPHA / len(fam_b)},
           "family_c_names": {"names": list(SUSPECTS), "p_star": ALPHA / len(SUSPECTS)},
           "rule": "a: Gumbel p of the best window (vs 1,000 within-stream shuffles) <= p_star; b: Gaussian p of the "
                   "whole-stream English LLR <= p_star; c: per-name p (count >= observed in 2,000 shuffled sets) <= p_star",
           "window_score": "English LLR vs the stream's own letter frequencies + 0.3 log10 per letter covered by "
                           "dictionary words (keyless_b3.dictionary)",
           "stream_lengths": {k: len(v) for k, v in streams.items()}, **info}
    _save_out("h238_thresholds", thr)
    print("H238 thresholds", {k: v for k, v in thr.items() if k != "stream_lengths"}, flush=True)
    pa = thr["family_a_windows"]["p_star"]
    ctrl = []
    for L in (12, 18, 24):
        phs = _phrases(L, n_ctrl * len(ACRO_STREAMS), rng)
        w = 12 if L < 24 else 24
        for t, ph in enumerate(phs):
            k = ACRO_STREAMS[t % len(ACRO_STREAMS)]
            sx = streams[k]
            if len(sx) < 2 * w:
                continue
            pos = int(rng.integers(0, len(sx) - L))
            noisy = ocr_noise(plant(sx, ph, pos), rng)
            r = acrostic_tests({k: noisy}, rng, n_shuf=300, windows=(w,), dirs=("fwd",))
            r = [x for x in r if x["stat"] == f"window{w}"][0]
            ctrl.append({"stream": k, "length": L, "window": w, "msg": ph, "pos": pos, "found_at": r["at"],
                         "p": r["p"], "z": r["z"], "detected": bool(abs(r["at"] - pos) <= L - w + 3 and r["p"] <= pa)})
        print(f"control {L}-letter acrostic: power {np.mean([c['detected'] for c in ctrl if c['length'] == L]):.2f}", flush=True)
    # family b control: a segment's stream replaced by English of the same length (with noise)
    from beale.letter_scan import letter_stream
    from beale.ngram import strip_gutenberg
    eng = "".join(chr(97 + int(x)) for x in letter_stream(strip_gutenberg((ROOT / "data/corpus/gutenberg/pg1342.txt").read_text(errors="ignore"))))
    pb = thr["family_b_whole"]["p_star"]
    wctrl = []
    for k, v in streams.items():
        if len(v) < ACRO_MIN_LEN:
            continue
        a0 = int(rng.integers(5000, len(eng) - len(v) - 1))
        r = acrostic_tests({k: ocr_noise(eng[a0: a0 + len(v)], rng)}, rng, n_shuf=300, windows=(), dirs=("fwd",))[0]
        wctrl.append({"stream": k, "n": len(v), "p": r["p"], "z": r["z"], "detected": bool(r["p"] <= pb)})
    name_ctrl = []
    for t in range(4 * len(SUSPECTS)):
        k = ACRO_STREAMS[t % len(ACRO_STREAMS)]
        nm = SUSPECTS[t % len(SUSPECTS)]
        sx = ocr_noise(plant(streams[k], nm, int(rng.integers(0, len(streams[k]) - len(nm)))), rng)
        r = name_search({**streams, k: sx}, rng, n_shuf=400, names=(nm,))
        name_ctrl.append({"stream": k, "name": nm, "intact_after_noise": nm in sx, "p": r["p_by_name"][nm],
                          "detected": bool(r["p_by_name"][nm] <= thr["family_c_names"]["p_star"])})
    pw = {"acrostic_power_by_length": {L: round(float(np.mean([c["detected"] for c in ctrl if c["length"] == L])), 3)
                                       for L in (12, 18, 24)},
          "acrostic_power_by_stream_12": {k: round(float(np.mean([c["detected"] for c in ctrl if c["length"] == 12 and c["stream"] == k])), 2)
                                          for k in ACRO_STREAMS},
          "n_per_length": n_ctrl * len(ACRO_STREAMS),
          "whole_stream_power": round(float(np.mean([c["detected"] for c in wctrl])), 3), "n_whole": len(wctrl),
          "whole_stream_min_z": round(float(min(c["z"] for c in wctrl)), 2),
          "name_power": {nm: round(float(np.mean([c["detected"] for c in name_ctrl if c["name"] == nm])), 2) for nm in SUSPECTS},
          "n_names": len(name_ctrl)}
    _save_out("h238_control", {"power": pw, "trials": ctrl, "whole_trials": wctrl, "name_trials": name_ctrl,
                               "noise": {"substitution": 0.02, "indel": 0.01}})
    print("H238 control", json.dumps(pw, indent=1), flush=True)
    return thr, pw


def h238_score(seed=37):
    thr = _load_out()["h238_thresholds"]
    rng = np.random.default_rng(seed)
    streams, _ = acrostic_streams()
    fam_a, fam_b = _h238_plan(streams)
    rows_a = acrostic_tests({k: streams[k] for k in ACRO_STREAMS}, rng)
    rows_a = [r for r in rows_a if r["stat"].startswith("window")]
    for r in rows_a:
        r["flag"] = bool(r["p"] <= thr["family_a_windows"]["p_star"])
    rows_b = acrostic_tests(streams, rng, windows=())
    for r in rows_b:
        r["flag"] = bool(r["p"] <= thr["family_b_whole"]["p_star"])
    names = name_search(streams, rng)
    keep = ("stream", "dir", "stat", "n", "z", "p", "text", "coverage", "flag")
    summ = {"family_a": {"n_tests": len(rows_a), "n_flags": sum(r["flag"] for r in rows_a),
                         "rows": [{k: r.get(k) for k in keep} for r in sorted(rows_a, key=lambda r: r["p"])]},
            "family_b": {"n_tests": len(rows_b), "n_flags": sum(r["flag"] for r in rows_b),
                         "best": [{k: r.get(k) for k in keep} for r in sorted(rows_b, key=lambda r: r["p"])[:6]]},
            "family_c": {**names, "flags": [nm for nm, p_ in names["p_by_name"].items() if p_ <= thr["family_c_names"]["p_star"]]}}
    _save_out("h238_results", summ)
    print(json.dumps(summ, indent=1))
    return summ

# ============================================================================ shared: fetch one local book
CTRL_BOOKS = NUM_DIR / "control_books"


def load_book(book_id):
    """Body text (header stripped) of one book from the copy the main scan used; cached in CTRL_BOOKS."""
    from beale.hf_scan import Source
    from beale.ngram import strip_gutenberg
    f = CTRL_BOOKS / f"{book_id}.txt"
    if f.exists():
        return f.read_text()
    rec = None
    for ln in (ROOT / "data/derived/gutenberg_scan/results.jsonl").read_text(errors="replace").splitlines():
        if f'"id": {book_id},' in ln[:20]:
            r = json.loads(ln)
            if r.get("status") == "ok":
                rec = r
    key = next(k for pre, k in (("hf:manu", "manu"), ("hf:AdhyanshVerma", "pgen"), ("hf:sedthh", "sedthh"))
               if rec["source"].startswith(pre))
    src = Source(key)
    for bid, raw, text in src.iter_books(src.dir / rec["file"]):
        if bid == book_id:
            body = strip_gutenberg(text)
            CTRL_BOOKS.mkdir(parents=True, exist_ok=True)
            f.write_text(body)
            return body
    raise KeyError(book_id)


# ============================================================================ H231: numbers copied from printed numerals
# Claim type B-numeric (acceptance_rule.md, Amendment 1). Each book's numeral stream (the values of its digit runs,
# from numeral_tokenize with hyphens split: "1820-21" -> 1820, 21; "1,000" -> 1000; "775b" -> 775; "3:16" -> 3, 16)
# is searched for the cipher by local alignment (Smith-Waterman), scores in bits:
#   a match on value v          + min(16, log2(0.9 / p_book(v)))   (rare numerals count for more)
#   a mismatch (both advance)   - 4
#   a skipped text numeral      - 2      (short gaps in the text, e.g. other numbers of the index between)
#   a skipped cipher number     - 4      (a number the copier left out or garbled beyond recognition)
# S_adj = S - log2(m * n) (Karlin-Altschul scale for lambda = ln 2). Null (N1): the book's numerals shuffled within
# the book and the cipher order shuffled, one null per book and target; the threshold is the S_adj at which the
# fitted null tail expects 0.01 false alarms over all (book, target) pairs. N2: the alignment spans >= 31 numbers of
# B3 or >= 20 of B1 part 2.
H231_SCORES = {"match_p": 0.9, "match_cap": 16.0, "mismatch": -4.0, "gap_text": -2.0, "gap_cipher": -4.0}
_NUMVAL = re.compile(r"\d{1,3}(?:,\d{3})+(?!\d)|\d+")


def numeral_values(text):
    vals = []
    for t in numeral_tokenize(text, split_hyphens=True):
        if t[0] == "&":
            continue
        for g in _NUMVAL.findall(t):
            try:
                v = int(g.replace(",", ""))
            except ValueError:  # non-ASCII digits
                import unicodedata
                v = int("".join(str(unicodedata.decimal(ch, 0)) for ch in g.replace(",", "")))
            vals.append(v if v < 10_000_000 else -1)
    return np.array(vals, np.int64)


@njit(cache=True)
def local_align(A, T, sm, mis, gt, ga):
    """Smith-Waterman of cipher A (m) against text numerals T (n); sm[j] = match score for T[j].
    -> (best score, cipher start, cipher end, text start, text end, n matches)."""
    m, n = len(A), len(T)
    H = np.zeros(n + 1)
    Hs = np.zeros(n + 1, np.int64)  # cipher start index of the alignment ending here
    Ts = np.zeros(n + 1, np.int64)  # text start index
    Mc = np.zeros(n + 1, np.int64)  # matches
    best, bi0, bi1, bj0, bj1, bm = 0.0, 0, 0, 0, 0, 0
    for i in range(1, m + 1):
        diag, dS, dT, dM = 0.0, i - 1, 0, 0  # H[i-1][0]
        left, lS, lT, lM = 0.0, i, 0, 0       # H[i][0]
        a = A[i - 1]
        for j in range(1, n + 1):
            up, uS, uT, uM = H[j], Hs[j], Ts[j], Mc[j]  # H[i-1][j]
            if T[j - 1] == a:
                v, vS, vT, vM = diag + sm[j - 1], dS, dT, dM + 1
            else:
                v, vS, vT, vM = diag + mis, dS, dT, dM
            if diag <= 0.0:  # a fresh alignment starts at (i-1, j-1)
                vS, vT, vM = i - 1, j - 1, (1 if T[j - 1] == a else 0)
                v = sm[j - 1] if T[j - 1] == a else mis
            if up + ga > v:
                v, vS, vT, vM = up + ga, uS, uT, uM
            if left + gt > v:
                v, vS, vT, vM = left + gt, lS, lT, lM
            if v <= 0.0:
                v, vS, vT, vM = 0.0, i, j, 0
            diag, dS, dT, dM = up, uS, uT, uM
            H[j], Hs[j], Ts[j], Mc[j] = v, vS, vT, vM
            left, lS, lT, lM = v, vS, vT, vM
            if v > best:
                best, bi0, bi1, bj0, bj1, bm = v, vS, i, vT, j, vM
    return best, bi0, bi1, bj0, bj1, bm


def _match_scores(T):
    vals, inv, cnt = np.unique(T, return_inverse=True, return_counts=True)
    p_ = cnt[inv] / len(T)
    sc = np.minimum(H231_SCORES["match_cap"], np.log2(H231_SCORES["match_p"] / p_))
    sc[T < 0] = -1e9
    return sc


def align_book(T, c):
    """Best local alignment of cipher c with numeral stream T -> dict (S, S_adj, span, matches, positions)."""
    if len(T) < 5:
        return None
    sm = _match_scores(T)
    S_, i0, i1, j0, j1, nm = local_align(np.asarray(c, np.int64), T, sm, H231_SCORES["mismatch"],
                                         H231_SCORES["gap_text"], H231_SCORES["gap_cipher"])
    return {"S": round(float(S_), 3), "S_adj": round(float(S_ - np.log2(len(c) * len(T))), 3), "cipher_from": int(i0),
            "cipher_to": int(i1), "span": int(i1 - i0), "text_from": int(j0), "text_to": int(j1), "matches": int(nm),
            "n_text": int(len(T))}


H231_N2 = {"B3": 31, "B1_part2": 20}


def h231_book(T, rng, tg=None):
    """Observed and one null (numerals shuffled within the book, cipher order shuffled) per target."""
    tg = tg or {k: v for k, v in targets().items() if k in H231_N2}
    out = {}
    for k, c in tg.items():
        r = align_book(T, c)
        if r is None:
            continue
        nl = align_book(rng.permutation(T), rng.permutation(c))
        r["null_S_adj"] = nl["S_adj"]
        r["null_span"] = nl["span"]
        out[k] = r
    return out


H231_INDEX_BOOKS = (7778, 40175, 35125, 58529, 24200)  # books with back-of-book indexes (M6 / scan hits)


def _tail_threshold(null, n_tests, alpha=ALPHA, top=0.1):
    """Exponential fit to the upper `top` share of the null; the value expected to be exceeded alpha times in
    n_tests. Also the Karlin-Altschul form P = K 2^-x fitted on the same tail."""
    x = np.sort(np.asarray(null, float))
    k0 = int(len(x) * (1 - top))
    t = x[k0:]
    surv = 1 - (np.arange(k0, len(x)) / len(x))
    b, a = np.polyfit(t, np.log(surv), 1)
    x_exp = (np.log(alpha / n_tests) - a) / b
    logK = float(np.median(np.log2(surv) + t))
    x_ka = logK + np.log2(n_tests / alpha)
    return {"n_null": int(len(x)), "max_null": float(x[-1]), "p99": float(np.quantile(x, 0.99)),
            "exp_fit": {"a": float(a), "b": float(b), "x_star": float(x_exp)},
            "ka_fit": {"log2K": logK, "x_star": float(x_ka)}, "x_star": float(max(x_exp, x_ka))}


def slip_run(run, rng, off1=0.03, digit=0.02, drop=0.02, ins=0.01, maxv=2906):
    """B2-like copying slips on a run of numbers (rates per number)."""
    out = []
    for v in run:
        r = rng.random()
        if r < drop:
            continue
        if r < drop + off1:
            v = max(1, v + int(rng.choice([-1, 1])))
        elif r < drop + off1 + digit:
            s_ = list(str(v))
            k = int(rng.integers(len(s_)))
            s_[k] = str(int(rng.integers(10)))
            v = max(1, int("".join(s_)))
        out.append(v)
        if rng.random() < ins:
            out.append(int(rng.integers(1, maxv)))
    return np.array(out, np.int64)


def h231_calibrate(seed=41, sample_shard=("manu", 7), n_trials=12):
    """Before any real scoring: (1) the N1 null on one sample shard (every eligible book: its numerals shuffled,
    the cipher shuffled; the real cipher is never aligned here), giving the provisional threshold for the full
    pass's (book, target) count; (2) the N4 control: runs copied from real back-of-book indexes, with slips,
    planted in B3 / B1 part 2 and searched for in the whole book."""
    from beale.ngram import strip_gutenberg
    rng = np.random.default_rng(seed)
    srcmap = main_scan_sources()
    n_tests = 2 * sum(1 for v in srcmap.values() if v.startswith("hf:"))
    shards = all_shards()
    src, path = [(s_, p_) for s_, p_ in shards if s_.key == sample_shard[0]][sample_shard[1]]
    tg = {k: v for k, v in targets().items() if k in H231_N2}
    null, seen, t0 = [], set(), time.time()
    for bid, raw, text in src.iter_books(path):
        if bid is None or bid in seen or srcmap.get(bid) != src.label:
            continue
        seen.add(bid)
        T = numeral_values(strip_gutenberg(text))
        for k, c in tg.items():
            r = align_book(rng.permutation(T), rng.permutation(c))
            if r is not None:
                null.append(r["S_adj"])
    thr = _tail_threshold(null, n_tests)
    thr.update(n_books_sample=len(seen), n_tests_full_pass=n_tests, secs=round(time.time() - t0, 1),
               rule="flag = S_adj >= x_star (from the full pass's own nulls by this fit) AND span >= N2 "
                    "(B3 31, B1 part 2 20); then N3 (A5 second copy, A6 date)")
    print("H231 provisional threshold", {k: v for k, v in thr.items() if k not in ("exp_fit", "ka_fit")}, flush=True)
    ctrl = []
    for bid in H231_INDEX_BOOKS:
        T = numeral_values(load_book(bid))
        idx_region = T[int(0.8 * len(T)):]
        idx_region = idx_region[(idx_region > 0) & (idx_region <= 2906)]
        for tname, Ls in (("B3", (31, 40, 60)), ("B1_part2", (20, 30, 40))):
            c0 = tg[tname]
            for L in Ls:
                for _ in range(n_trials // 3 if L != Ls[0] else n_trials):
                    a0 = int(rng.integers(0, len(idx_region) - L))
                    run = slip_run(idx_region[a0: a0 + L], rng)
                    k = int(rng.integers(0, len(c0) - len(run)))
                    c = c0.copy()
                    c[k: k + len(run)] = run
                    r = align_book(T, c)
                    ov = min(r["cipher_to"], k + len(run)) - max(r["cipher_from"], k)
                    ctrl.append({"book": bid, "target": tname, "run_len": L, "S_adj": r["S_adj"], "span": r["span"],
                                 "matches": r["matches"], "overlap": int(ov),
                                 "detected": bool(r["S_adj"] >= thr["x_star"] and r["span"] >= H231_N2[tname]
                                                  and ov >= 0.8 * len(run))})
        print(f"control book {bid}: n numerals {len(T)}", flush=True)
    pw = {}
    for tname in H231_N2:
        for L in sorted({c["run_len"] for c in ctrl if c["target"] == tname}):
            sub = [c for c in ctrl if c["target"] == tname and c["run_len"] == L]
            pw[f"{tname}_run{L}"] = [round(float(np.mean([c["detected"] for c in sub])), 3), len(sub),
                                     round(float(np.median([c["S_adj"] for c in sub])), 1)]
    _save_out("h231_calibration", {"threshold": thr, "scores": H231_SCORES, "N2": H231_N2,
                                   "control_power": pw, "control_trials": ctrl,
                                   "slips": {"off_by_one": 0.03, "digit": 0.02, "drop": 0.02, "insert": 0.01}})
    print("H231 control power [power, n, median S_adj]", json.dumps(pw, indent=1), flush=True)
    return thr, pw


# ============================================================================ H235: keys with printed item numbers
# Detector: a line that opens with an item marker -- an optional prefix ("#", "No.", "Hymn", "Psalm", "Section",
# "Sect.", "Art.", "Article", "§") then an arabic number 1-9999 and a delimiter -- is a candidate item. Candidates
# are chained when each number is the previous + 1 (or + 2, + 3: an item lost to the transcription), within 600
# lines; stanza and verse numbers form short chains that are dropped. A chain of >= 300 items is an item run.
# Item initial, two rules: "same_line" = the first letter after the number on its line (else the next line);
# "first_text_line" = the first letter of the first following line with >= 3 words (a hymn's first line, after
# its number/metre line; a leading stanza number is skipped). Stream I[n] = initial of item n.
# Score: the decode I[c_i] (number n = item n, no offset, no slips), mean quadgram log-prob with empty items scored
# as random letters; null: 200 shuffles of the cipher (Gaussian p). Needs >= 200 cipher numbers <= the run's top.
ITEM_RE = re.compile(r"^\s*(?:#\s*|No\.?\s*|N[oº]\s+|Hymn\s+|HYMN\s+|Psalm\s+|PSALM\s+|Section\s+|SECTION\s+|Sect\.\s*|"
                     r"Art\.\s*|Article\s+|ARTICLE\s+|§\s*)?(\d{1,4})(?:[.:)\]]|\s|$)")
ITEM_MIN_RUN = 300
H235_RULES = ("same_line", "first_text_line")
N_SHUF_ITEMS = 200


def item_runs(text, min_run=ITEM_MIN_RUN, max_line_gap=600):
    lines = text.splitlines()
    chains = []          # each: [values], [line idx]
    open_by_last = {}    # last value -> list of chain ids still open
    for i, ln in enumerate(lines):
        m = ITEM_RE.match(ln)
        if not m:
            continue
        v = int(m.group(1))
        best = None
        for d in (1, 2, 3):
            for cid in open_by_last.get(v - d, []):
                ch = chains[cid]
                if i - ch[1][-1] <= max_line_gap and (best is None or len(ch[0]) > len(chains[best][0])):
                    best = cid
            if best is not None:
                break
        if best is None:
            chains.append(([v], [i], [m.end()]))
            cid = len(chains) - 1
        else:
            cid = best
            ch = chains[cid]
            open_by_last[ch[0][-1]].remove(cid)
            ch[0].append(v)
            ch[1].append(i)
            ch[2].append(m.end())
        open_by_last.setdefault(v, []).append(cid)
    runs = [ch for ch in chains if len(ch[0]) >= min_run]
    return lines, runs


def _item_initial(lines, i, col, rule):
    if rule == "same_line":
        let = letters_of(lines[i][col:])
        k = i + 1
        while not let and k < len(lines) and k <= i + 3:
            let = letters_of(lines[k])
            k += 1
        return let[:1]
    for k in range(i + 1, min(len(lines), i + 12)):
        t = re.sub(r"^\s*\d+\s*", "", lines[k])
        if len(tokenize(t)) >= 3:
            return letters_of(t)[:1]
    return ""


def item_stream(lines, run, rule):
    vals, idx, cols = run
    top = max(vals)
    I = -np.ones(top + 1, np.int64)
    for v, i, col in zip(vals, idx, cols):
        ch = _item_initial(lines, i, col, rule)
        if ch:
            I[v] = ord(ch) - 97
    return I


def score_items(I, c, rng, n_shuf=N_SHUF_ITEMS):
    from statistics import NormalDist
    c = np.asarray(c, np.int64)
    cc = c[c < len(I)]
    if len(cc) < MIN_NUMBERS:
        return None
    pen = pen_value(I) if (I >= 0).any() else -7.3
    sc, bad = strided_scores(I, cc, P4, 1, 0, 1, pen)
    null = np.array([strided_scores(I, rng.permutation(cc), P4, 1, 0, 1, pen)[0][0] for _ in range(n_shuf)])
    z = (sc[0] - null.mean()) / null.std()
    return {"n_numbers": int(len(cc)), "empty_share": round(float(bad[0] / len(cc)), 4), "score": round(float(sc[0]), 4),
            "z": round(float(z), 3), "p": float(1 - NormalDist().cdf(z)),
            "decode": "".join(chr(97 + int(I[x])) if I[x] >= 0 else "." for x in cc[:60])}


def h235_book(text, rng, tg=None, with_scores=True):
    tg = tg or {k: v for k, v in targets().items() if k in ("B3", "B1_part2")}
    lines, runs = item_runs(text)
    out = []
    for r in runs:
        row = {"line_from": int(r[1][0]), "line_to": int(r[1][-1]), "n_items": len(r[0]), "first": int(r[0][0]),
               "last": int(r[0][-1]), "first_line": lines[r[1][0]][:80]}
        if with_scores:
            for rule in H235_RULES:
                I = item_stream(lines, r, rule)
                for k, c in tg.items():
                    sc = score_items(I, c, rng)
                    if sc is not None:
                        row[f"{rule}:{k}"] = sc
        out.append(row)
    return out


H235_HYMNALS = (46041, 33180, 20476, 13341, 10681)  # hymnals with numbered hymns, Watts, and Roget's Thesaurus


def h235_calibrate(seed=43, sample_shard=("manu", 7), n_trials=8):
    """Before any real scoring: (1) how many item runs a sample shard holds (to size the family for the full
    pass); (2) the control: messages keyed to hymn numbers (and Roget's heads), each rule, 10% of numbers
    replaced, scored by re-detecting the runs in the whole book."""
    from beale.ngram import strip_gutenberg
    rng = np.random.default_rng(seed)
    srcmap = main_scan_sources()
    n_books = sum(1 for v in srcmap.values() if v.startswith("hf:"))
    src, path = [(s_, p_) for s_, p_ in all_shards() if s_.key == sample_shard[0]][sample_shard[1]]
    seen, n_runs, run_books = set(), 0, []
    for bid, raw, text in src.iter_books(path):
        if bid is None or bid in seen or srcmap.get(bid) != src.label:
            continue
        seen.add(bid)
        rr = h235_book(strip_gutenberg(text), rng, with_scores=False)
        if rr:
            n_runs += len(rr)
            run_books.append([bid, [x["n_items"] for x in rr]])
    est_runs = n_runs * n_books / max(1, len(seen))
    est_tests = max(1.0, est_runs * len(H235_RULES) * 2)
    thr = {"sample_books": len(seen), "sample_runs": n_runs, "sample_run_books": run_books,
           "est_runs_full_pass": round(est_runs), "est_tests": round(est_tests),
           "p_star_provisional": ALPHA / est_tests,
           "rule": "flag = Gaussian p (vs 200 cipher shuffles) <= 0.01 / (number of item-run tests in the full pass)"}
    print("H235 sample", {k: v for k, v in thr.items() if k != "sample_run_books"}, flush=True)
    ctrl = []
    tg = {k: v for k, v in targets().items() if k in ("B3", "B1_part2")}
    for bid in H235_HYMNALS:
        text = load_book(bid)
        lines, runs = item_runs(text)
        info = [(len(r[0]), r[0][0], r[0][-1]) for r in runs]
        print(f"book {bid}: runs {info}", flush=True)
        if not runs:
            ctrl.append({"book": bid, "runs": 0, "detected": False})
            continue
        r = max(runs, key=lambda x: len(x[0]))
        for rule in H235_RULES:
            I = item_stream(lines, r, rule)
            for tname, c0 in tg.items():
                cap = int(min(c0.max(), len(I) - 1))
                n = len(c0)
                pos = [np.flatnonzero(I[:cap + 1] == L) for L in range(26)]
                for k in range(n_trials):
                    plain = b2_plain()[:n] if k % 2 == 0 else english_plain(n, rng)
                    c = np.array([p_[rng.integers(len(p_))] if len(p_) else rng.integers(1, cap + 1) for p_ in (pos[int(ch)] for ch in plain)], np.int64)
                    c = replace_random(c, 0.1, cap, rng)
                    # the whole pipeline: re-detect the runs in the book, score every run and both rules
                    best = None
                    for rr in h235_book(text, rng, tg={tname: c}):
                        sc = rr.get(f"{rule}:{tname}")
                        if sc and (best is None or sc["p"] < best["p"]):
                            best = sc
                    ctrl.append({"book": bid, "rule": rule, "target": tname, "run_items": len(r[0]),
                                 "p": best["p"] if best else None, "z": best["z"] if best else None,
                                 "detected": bool(best and best["p"] <= thr["p_star_provisional"])})
    pw = {}
    for bid in H235_HYMNALS:
        sub = [c for c in ctrl if c["book"] == bid]
        pw[str(bid)] = [round(float(np.mean([c["detected"] for c in sub])), 3), len(sub)]
    pw["all"] = [round(float(np.mean([c["detected"] for c in ctrl])), 3), len(ctrl)]
    _save_out("h235_calibration", {"threshold": thr, "control_power": pw, "control_trials": ctrl,
                                   "detector": {"min_run": ITEM_MIN_RUN, "rules": list(H235_RULES)}})
    print("H235 control power", json.dumps(pw), flush=True)
    return thr, pw


# ============================================================================ H231 + H235 corpus pass (one read of the corpus)
def followup_finished():
    if (NUM_DIR / "STOP").exists():
        return 3
    st = []
    for k in (0, 1):
        try:
            st.append(json.loads((NUM_DIR / f"progress_fw{k}.json").read_text()).get("state"))
        except (OSError, ValueError):
            st.append(None)
    return 0 if all(x == "finished" for x in st) else 1


def wait_followup(poll=300.0):
    out = NumOut("q2")
    out.log("numeric pass (H231 + H235) queued: waiting for both follow-up workers to finish")
    t0, beat = time.time(), time.time()
    while True:
        r = followup_finished()
        if r != 1:
            out.log("follow-up finished" if r == 0 else "STOP file present: numeric pass not started")
            return r
        if time.time() - beat > 3600:
            out.log(f"numeric pass still waiting ({(time.time() - t0) / 3600:.1f} h)")
            beat = time.time()
        time.sleep(poll)


def numeric_worker(k, n_workers, h231=True):
    """Worker k of n over the same shards and copies as the numeral rescan: per book, the H231 alignment of B3 and
    B1 part 2 against its numeral stream (observed + one N1 null each) and the H235 item runs with their scores.
    -> h231_results.jsonl, h235_runs.jsonl (books with runs). Resumable; STOP file honored."""
    import signal
    from beale.gutenberg_scan import INDEX_PATH, now_iso, parse_index
    from beale.ngram import strip_gutenberg
    out = NumOut(f"n{k}")
    out.results = NUM_DIR / "h231_results.jsonl"
    runs_f = NUM_DIR / "h235_runs.jsonl"
    term = {"flag": False}
    signal.signal(signal.SIGTERM, lambda *_: term.update(flag=True))
    should_stop = lambda: term["flag"] or out.stop.exists()  # noqa: E731
    titles = {e.id: e.title for e in parse_index(INDEX_PATH)[0]}
    srcmap = main_scan_sources()
    done = out.done_ids()
    shards = all_shards()
    mine = [(src, p_) for i, (src, p_) in enumerate(shards) if i % n_workers == k]
    tg = {kk: v for kk, v in targets().items() if kk in ("B3", "B1_part2")}
    out.log(f"numeric worker {k}/{n_workers} start (pid {os.getpid()}): {len(mine)} shards, {len(done)} already recorded")
    st, seen, shards_done = Counter(), set(), 0

    def progress(state="running"):
        (NUM_DIR / f"progress_nw{k}.json").write_text(json.dumps({
            "worker": k, "pass": "h231_h235", "pid": os.getpid(), "state": state, "last_update": now_iso(),
            "books_this_run": st["books"], "item_run_books": st["runs"], "shards_done": shards_done,
            "shards_total": len(mine), "recorded_before_run": len(done)}, indent=1))

    why = "all shards done"
    for src, p_ in mine:
        if should_stop():
            break
        progress()
        for bid, raw, text in src.iter_books(p_):
            if should_stop():
                break
            if bid is None or bid in seen or bid in done or srcmap.get(bid) != src.label:
                continue
            seen.add(bid)
            t = time.time()
            rng = np.random.default_rng(bid)
            rec = {"id": bid, "title": titles.get(bid, ""), "file": p_.name, "source": src.label}
            try:
                body = strip_gutenberg(text)
                T = numeral_values(body) if h231 else np.zeros(0, np.int64)
                rec["n_numerals"] = int(len(T))
                if h231:
                    rec.update(h231_book(T, rng, tg))
                else:
                    rec["h231"] = "gpu_pass"
                runs = h235_book(body, rng, tg)
                rec["n_item_runs"] = len(runs)
                rec["status"] = "ok"
                if runs:
                    out.append_json(runs_f, {"id": bid, "title": rec["title"], "source": src.label, "file": p_.name,
                                             "runs": runs})
                    st["runs"] += 1
            except Exception as ex:
                rec.update(status="error", error=repr(ex)[:300])
                out.log(f"ERROR id={bid}: {ex!r}")
            rec["secs"], rec["t"] = round(time.time() - t, 2), now_iso()
            out.append_json(out.results, rec)
            st["books"] += 1
            if st["books"] % 200 == 0:
                out.log(f"{st['books']} books, {st['runs']} with item runs")
                progress()
        if should_stop():
            break
        shards_done += 1
    if should_stop():
        why = "STOP file" if out.stop.exists() else "SIGTERM"
    progress(state="finished" if why == "all shards done" else "stopped")
    out.log(f"numeric worker {k} end: {why}; {st['books']} books, {st['runs']} with item runs")
    return 0


def numeric_report():
    """Thresholds by the pre-registered rules from the full pass, flags, and the top candidates (H231, H235)."""
    srcmap = main_scan_sources()
    rows = {}
    gpu_f = ROOT / "data/derived/gpu_backend/passes/h231/h231_results.jsonl"
    for f, backend in ((NUM_DIR / "h231_results.jsonl", "cpu"), (gpu_f, "gpu_pass_h231")):
        for r in _read_jsonl(f):
            i = int(r["id"])
            if r.get("status") == "ok" and "B3" in r and i not in rows and srcmap.get(i) == r.get("source"):
                rows[i] = dict(r, backend=backend)
    null = [r[k]["null_S_adj"] for r in rows.values() for k in H231_N2 if k in r]
    n_tests = sum(1 for r in rows.values() for k in H231_N2 if k in r)
    thr = _tail_threshold(null, n_tests)
    cands = []
    for r in rows.values():
        for k in H231_N2:
            if k not in r:
                continue
            a = r[k]
            if a["S_adj"] >= min(thr["x_star"], 10.0) or a["span"] >= H231_N2[k]:
                cands.append({"id": r["id"], "title": r["title"][:70], "target": k, **{x: a[x] for x in
                              ("S", "S_adj", "span", "matches", "cipher_from", "cipher_to", "text_from", "text_to", "n_text")},
                              "flag": bool(a["S_adj"] >= thr["x_star"] and a["span"] >= H231_N2[k])})
    obs = [r[k]["S_adj"] for r in rows.values() for k in H231_N2 if k in r]
    eligible = sum(1 for v in srcmap.values() if v.startswith("hf:"))
    h231 = {"books": len(rows), "eligible_books": eligible, "by_backend": dict(Counter(r["backend"] for r in rows.values())),
            "n_tests": n_tests, "threshold": thr, "n_flags": sum(c["flag"] for c in cands),
            "max_S_adj": max(obs) if obs else None, "max_null_S_adj": max(null) if null else None,
            "candidates": sorted(cands, key=lambda c: -c["S_adj"])[:50]}
    runs = _read_jsonl(NUM_DIR / "h235_runs.jsonl")
    tests = []
    for b in runs:
        for ri, run in enumerate(b["runs"]):
            for rule in H235_RULES:
                for k in ("B3", "B1_part2"):
                    sc = run.get(f"{rule}:{k}")
                    if sc:
                        tests.append({"id": b["id"], "title": b["title"][:70], "run": ri, "n_items": run["n_items"],
                                      "first_line": run["first_line"], "rule": rule, "target": k, **sc})
    p_star = ALPHA / max(1, len(tests))
    for t in tests:
        if not t["p"] == t["p"]:  # every number on an empty item: no variance, no test
            t["p"], t["z"] = 1.0, None
        t["mostly_missing"] = bool(t["empty_share"] > 0.5)
        t["flag_shuffle"] = bool(t["p"] <= p_star)
        t["flag"] = False
        if t["p"] <= 1e-3:
            ri = t["run"]
            t["check"] = h235_check(t["id"], ri, t["rule"], t["target"])
            t["flag"] = bool(t["flag_shuffle"] and t["check"]["p_pattern"] <= p_star
                             and min(t["check"]["z_halves"]) >= 3.0)
    h235 = {"books_with_runs": len(runs), "n_runs": sum(len(b["runs"]) for b in runs), "n_tests": len(tests),
            "p_star": p_star, "n_flags": sum(t["flag"] for t in tests),
            "n_flag_shuffle_only": sum(t["flag_shuffle"] for t in tests), "n_mostly_missing": sum(t["mostly_missing"] for t in tests),
            "best": sorted(tests, key=lambda t: t["p"])[:25],
            "checked": [t for t in tests if "check" in t],
            "roget_10681": [t for t in tests if t["id"] in (22, 10681)]}
    _save_out("h231_results", h231)
    _save_out("h235_results", h235)
    print(json.dumps({"h231": {k: v for k, v in h231.items() if k != "candidates"},
                      "h235": {k: v for k, v in h235.items() if k not in ("best", "roget_10681")}}, indent=1))
    return h231, h235


# ---------------------------------------------------------------------------- merging the GPU backend's numeral pass
GPU_NUM = ROOT / "data/derived/gpu_backend/passes/numeral"


def merge_gpu_numeral():
    """Append the GPU backend's numeral-pass records (bit-identical scans, results/gpu_backend.md) for books the
    CPU rescan has not recorded, marked "backend": "gpu"; same for their hits. Idempotent; the first record of an
    id wins (the GPU file repeats 9 ids). Records whose copy differs from the main scan's are skipped. Run only
    while the CPU workers are stopped (they read the done set at start)."""
    out = NumOut("merge")
    have = out.done_ids()
    srcmap = main_scan_sources()
    add, skipped_src = {}, 0
    for r in _read_jsonl(GPU_NUM / "results.jsonl"):
        i = int(r["id"])
        if i in have or i in add:
            continue
        if srcmap.get(i) != r.get("source"):
            skipped_src += 1
            continue
        add[i] = dict(r, backend="gpu")
    hits = [dict(h, backend="gpu") for h in _read_jsonl(GPU_NUM / "hits.jsonl") if int(h["id"]) in add]
    seen_h = set()
    for r in add.values():
        out.append_json(out.results, r)
    for h in hits:
        key = (h["id"], h["stat"], h["target"], h.get("hyphens"), h["start"])
        if key in seen_h:
            continue
        seen_h.add(key)
        out.append_json(out.hits, h)
    out.log(f"merged {len(add)} GPU-backend records and {len(seen_h)} hits ({skipped_src} skipped: other copy)")
    print(len(add), len(seen_h), skipped_src)
    return len(add)


# H235 amendment (2026-12-05, before any H235 result was looked at; after M8.7's Tissot artifact): a run whose items
# are largely missing for the cipher's numbers (numbering starts far from 1, or big gaps) can score by the pattern of
# empty slots alone. So every H235 test with p <= 1e-3 is also checked against
#   (i) a pattern-keeping null: the same cipher order and the same empty slots, the run's present items refilled with
#       random letters (its own initial frequencies), 500 times -> z_pattern, Gumbel-free Gaussian p_pattern;
#  (ii) held-out halves (A2 for a zero-parameter rule): each half of the cipher against its own shuffles, z >= 3.
# A test is tagged `mostly_missing` when more than half of the cipher's numbers land on empty items. A flag must also
# pass (i) at the family threshold and (ii).
def h235_check(book_id, run_i, rule, target, rng=None, n_null=500):
    from statistics import NormalDist
    rng = rng or np.random.default_rng(book_id)
    lines, runs = item_runs(load_book(book_id))
    I = item_stream(lines, runs[run_i], rule)
    c = targets()[target]
    cc = c[c < len(I)]
    pen = pen_value(I)
    obs = strided_scores(I, cc, P4, 1, 0, 1, pen)[0][0]
    valid = np.flatnonzero(I >= 0)
    letters = I[valid]
    null = []
    for _ in range(n_null):
        J = I.copy()
        J[valid] = rng.permutation(letters)
        null.append(strided_scores(J, cc, P4, 1, 0, 1, pen)[0][0])
    null = np.array(null)
    zp = (obs - null.mean()) / null.std()
    halves = []
    for h in (cc[: len(cc) // 2], cc[len(cc) // 2:]):
        o = strided_scores(I, h, P4, 1, 0, 1, pen)[0][0]
        nl = np.array([strided_scores(I, rng.permutation(h), P4, 1, 0, 1, pen)[0][0] for _ in range(200)])
        halves.append(round(float((o - nl.mean()) / nl.std()), 3))
    return {"z_pattern": round(float(zp), 3), "p_pattern": float(1 - NormalDist().cdf(zp)), "z_halves": halves,
            "empty_share": round(float((I[cc] < 0).mean()), 3)}


# ============================================================================ CLI
def main(argv=None):
    a = (argv if argv is not None else sys.argv[1:]) or ["help"]
    cmd = a[0]
    if cmd == "ocr-prep":
        ocr_prep()
    elif cmd == "layout":
        build_layout()
    elif cmd == "calibrate":
        calibrate()
    elif cmd == "score":
        score()
    elif cmd == "numeral-control":
        numeral_control()
    elif cmd == "numeral-sample":
        numeral_sample()
    elif cmd == "numeral-worker":
        return numeral_worker(int(a[1]), int(a[2]))
    elif cmd == "numeral-status":
        numeral_status()
    elif cmd == "numeral-wait-main":
        return wait_main()
    elif cmd == "numeral-followup-worker":
        return numeral_followup_worker(int(a[1]), int(a[2]))
    elif cmd == "numeral-control-followup":
        numeral_control_followup()
    elif cmd == "h238":
        h238()
    elif cmd == "h238-score":
        h238_score()
    elif cmd == "h231-calibrate":
        h231_calibrate()
    elif cmd == "h235-calibrate":
        h235_calibrate()
    elif cmd == "wait-followup":
        return wait_followup()
    elif cmd == "numeric-worker":
        return numeric_worker(int(a[1]), int(a[2]), h231="--no-h231" not in a)
    elif cmd == "numeric-report":
        numeric_report()
    elif cmd == "numeral-merge-gpu":
        merge_gpu_numeral()
    elif cmd == "numeral-triage":
        numeral_triage()
    else:
        print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
