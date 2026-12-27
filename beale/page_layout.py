"""The printed page layout of the Declaration of Independence in the 1885 pamphlet, and a test of whether
B3 and B1 part 2 were drawn from visible positions on those pages.

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.page_layout ocr       # tesseract on pp. 17-20 (cached TSV)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.page_layout layout    # -> data/derived/doi_layout.json
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.page_layout check     # per-line OCR vs assigned words
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.page_layout test      # pre-registered tests -> results/page_layout.json
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.page_layout explore   # post hoc: the x10-x19 crowding

Source
------
The only reproduction of the printed DoI pages available here is the 2011 cryptoclub PDF
(data/raw/wikisource_djvu/pdf_pages/p17.png ... p20.png, 500 px wide). Pages 17-20 are photographic images
of letterpress type (ink spread, broken sorts, uneven baselines, pencil marks), not a re-typesetting, and
carry the pamphlet's own marker irregularities (the doubled "(480)", the one-word markers 811-816, the last
marker "(816)"). The NSA typescripts and the 1949 Friedman letters are retyped and keep no line layout.

Layout reconstruction
---------------------
The text is known, so OCR only has to locate line breaks. Each page is upscaled x4 and read by tesseract
(psm 4) into word boxes grouped in lines. The OCR word stream (from the line after the title
"DECLARATION OF INDEPENDENCE." to "honor.") is aligned to the known printed token stream (data/sources/
wikisource.json, with the printed "(N)" markers as tokens) by global Needleman-Wunsch alignment with a
Levenshtein similarity score. A line-final OCR fragment ending in "-" is joined to the next line's first
fragment (the word belongs to the line where it starts and is flagged `split`). Unaligned known tokens
inherit the line of their aligned neighbors. Beale's numbering (data/derived/doi_beale.json) is then
mapped onto the printed tokens; inside the irregular marker intervals the default candidate word is used
and the alternative recorded.
"""
import os

os.environ.setdefault("NUMBA_NUM_THREADS", "2")

import json  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
from collections import Counter, defaultdict  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
from numba import njit  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale.doi import load_tokens  # noqa: E402

SCAN_DIR = ROOT / "data/raw/wikisource_djvu/pdf_pages"
OCR_DIR = ROOT / "data/derived/page_layout_ocr"
LAYOUT_JSON = ROOT / "data/derived/doi_layout.json"
OUT_JSON = ROOT / "results/page_layout.json"
PAGES = (17, 18, 19, 20)
UPSCALE = 4


# ============================================================================ OCR
def ocr(force=False):
    """Upscale pp. 17-20 x4 (Lanczos, grayscale) and run tesseract --psm 4 to TSV in OCR_DIR.
    If tesseract cannot be launched from Python here, run from the shell, in OCR_DIR:
        tesseract p17_x4.png p17_x4 --psm 4 tsv   (etc.)"""
    from PIL import Image, ImageOps
    OCR_DIR.mkdir(parents=True, exist_ok=True)
    for p in PAGES:
        tsv = OCR_DIR / f"p{p}_x4.tsv"
        if tsv.exists() and not force:
            continue
        im = ImageOps.grayscale(Image.open(SCAN_DIR / f"p{p}.png"))
        im = im.resize((im.width * UPSCALE, im.height * UPSCALE), Image.LANCZOS)
        im.save(OCR_DIR / f"p{p}_x4.png")
        subprocess.run(["tesseract", f"p{p}_x4.png", f"p{p}_x4", "--psm", "4", "tsv"], cwd=OCR_DIR,
                       check=True, capture_output=True)
        (OCR_DIR / f"p{p}_x4.png").unlink()
        print(f"OCR p{p} -> {tsv}")


def read_ocr_lines():
    """[{page, top, bottom, left, right, words: [{text, left, right, top, bottom, conf}]}] in reading order
    (coordinates in original 500-px page pixels)."""
    lines = []
    for p in PAGES:
        rows = (OCR_DIR / f"p{p}_x4.tsv").read_text().splitlines()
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
        for key in sorted(by):
            ws = sorted(by[key], key=lambda w: w["left"])
            lines.append({"page": p, "top": float(np.median([w["top"] for w in ws])),
                          "bottom": float(np.median([w["bottom"] for w in ws])),
                          "left": min(w["left"] for w in ws), "right": max(w["right"] for w in ws), "words": ws})
    # tesseract's block order is top-to-bottom for this single-column text; enforce it per page
    lines.sort(key=lambda L_: (L_["page"], L_["top"]))
    return lines


# ============================================================================ alignment
DIGIT_FIX = str.maketrans({"S": "5", "s": "5", "B": "8", "G": "6", "O": "0", "o": "0", "l": "1", "I": "1",
                           "i": "1", "|": "1", "Z": "2", "z": "2", "g": "9", "q": "9", "A": "4", "D": "0",
                           "T": "7", "t": "7", "J": "1", "j": "1"})


def norm_word(s):
    return re.sub(r"[^a-z]", "", s.lower())


def ocr_marker_digits(s):
    """'(310)' / '{S16)' / '(2704' -> '310' / '516' / '2704' if the token looks like a printed marker."""
    if not re.match(r"^[\(\{\[]", s) and not re.search(r"[\)\}\]][,;.:]?$", s):
        return None
    core = re.sub(r"[\(\)\{\}\[\],;.:'\"]", "", s).translate(DIGIT_FIX)
    d = re.sub(r"\D", "", core)
    return d if len(d) >= 2 and len(d) >= len(core) - 1 else None


def _encode(strs, width=24):
    A = np.zeros((len(strs), width), np.int32)
    n = np.zeros(len(strs), np.int32)
    for i, s in enumerate(strs):
        s = s[:width]
        n[i] = len(s)
        A[i, :len(s)] = [ord(c) for c in s]
    return A, n


@njit(cache=True)
def _lev_sim(a, la, b, lb):
    if la == 0 and lb == 0:
        return 1.0
    if la == 0 or lb == 0:
        return 0.0
    prev = np.arange(lb + 1)
    cur = np.zeros(lb + 1, np.int64)
    for i in range(1, la + 1):
        cur[0] = i
        for j in range(1, lb + 1):
            c = 0 if a[i - 1] == b[j - 1] else 1
            v = prev[j - 1] + c
            if prev[j] + 1 < v:
                v = prev[j] + 1
            if cur[j - 1] + 1 < v:
                v = cur[j - 1] + 1
            cur[j] = v
        for j in range(lb + 1):
            prev[j] = cur[j]
    return 1.0 - prev[lb] / max(la, lb)


@njit(cache=True)
def _nw(EA, En, Ek, OA, On, Ok, gap_e, gap_o):
    """Global alignment. Ek/Ok: 0 = word, 1 = marker. Returns for each expected token the aligned OCR index
    (-1 = gap) and the similarity."""
    ne, no = len(En), len(On)
    S = np.zeros((ne + 1, no + 1))
    P = np.zeros((ne + 1, no + 1), np.int8)  # 1 diag, 2 up (gap in OCR), 3 left (gap in expected)
    for i in range(1, ne + 1):
        S[i, 0] = S[i - 1, 0] + gap_e
        P[i, 0] = 2
    for j in range(1, no + 1):
        S[0, j] = S[0, j - 1] + gap_o
        P[0, j] = 3
    SIM = np.zeros((ne + 1, no + 1))
    for i in range(1, ne + 1):
        for j in range(1, no + 1):
            if Ek[i - 1] != Ok[j - 1]:
                sim = -0.5
                sc = -2.5
            else:
                sim = _lev_sim(EA[i - 1], En[i - 1], OA[j - 1], On[j - 1])
                sc = 3.0 * sim - 1.4
            SIM[i, j] = sim
            d = S[i - 1, j - 1] + sc
            u = S[i - 1, j] + gap_e
            lft = S[i, j - 1] + gap_o
            if d >= u and d >= lft:
                S[i, j] = d
                P[i, j] = 1
            elif u >= lft:
                S[i, j] = u
                P[i, j] = 2
            else:
                S[i, j] = lft
                P[i, j] = 3
    ali = -np.ones(ne, np.int64)
    sims = np.zeros(ne)
    i, j = ne, no
    while i > 0 or j > 0:
        if P[i, j] == 1:
            ali[i - 1] = j - 1
            sims[i - 1] = SIM[i, j]
            i -= 1
            j -= 1
        elif P[i, j] == 2:
            i -= 1
        else:
            j -= 1
    return ali, sims


def printed_stream():
    """Known printed stream: [(kind, text, token_index)] with kind 'w' (printed word token, unsplit) or 'm'
    (inline marker '(N)', N > 10; the numerals 1-10 are printed above the first line, not inline)."""
    toks = load_tokens()
    out = []
    for ti, (w, m) in enumerate(toks):
        out.append(("w", w, ti))
        if m is not None and m > 10:
            out.append(("m", str(m), ti))
    return toks, out


def ocr_stream(lines):
    """OCR tokens of the DoI region with line-end hyphen joins: [(kind, text, line_idx, left, right, split)]."""
    i0 = next(i for i, L in enumerate(lines) if L["page"] == 17 and
              re.search(r"DECLARATION", " ".join(w["text"] for w in L["words"])))
    i1 = next(i for i, L in enumerate(lines) if L["page"] == 20 and
              re.search(r"sacred|honor", " ".join(w["text"] for w in L["words"])))
    doi_lines = list(range(i0 + 1, i1 + 1))
    toks = []
    carry = None
    for li in doi_lines:
        ws = lines[li]["words"]
        for k, w in enumerate(ws):
            t = w["text"]
            if carry is not None:  # second half of a word broken at the previous line end
                kind, txt, cl, cleft, cright, _ = carry
                toks.append((kind, txt + t, cl, cleft, cright, True))
                carry = None
                continue
            dig = ocr_marker_digits(t)
            if dig is not None:
                toks.append(("m", dig, li, w["left"], w["right"], False))
                continue
            if k == len(ws) - 1 and re.search(r"[a-zA-Z][-—~]$", t) and li != doi_lines[-1]:
                carry = ("w", t[:-1], li, w["left"], w["right"], True)
                continue
            if not norm_word(t):  # punctuation / specks
                continue
            toks.append(("w", t, li, w["left"], w["right"], False))
    return doi_lines, toks


def align(lines):
    toks, E = printed_stream()
    doi_lines, O = ocr_stream(lines)
    e_str = [norm_word(t) if k == "w" else t for k, t, _ in E]
    o_str = [norm_word(t) if k == "w" else t for k, t, *_ in O]
    EA, En = _encode(e_str)
    OA, On = _encode(o_str)
    Ek = np.array([0 if k == "w" else 1 for k, *_ in E], np.int32)
    Ok = np.array([0 if t[0] == "w" else 1 for t in O], np.int32)
    ali, sims = _nw(EA, En, Ek, OA, On, Ok, -1.0, -0.8)
    return toks, E, doi_lines, O, ali, sims


# ============================================================================ layout
def _split_parts(w):
    parts = [p_ for p_ in re.split(r"[-—]", w) if re.search(r"[A-Za-z]", p_)]
    return parts if len(parts) > 1 else [w]


def beale_candidates(toks):
    """Printed split words (hyphenated compounds = 2 words, Beale's convention) and, for each Beale number n,
    the split-word indices consistent with the printed markers (2 inside irregular intervals and the doubled
    (480) block). Returns (sw, cand) with sw = [(printed token, part, n_parts, word, marker)]."""
    sw = []
    for ti, (w, m) in enumerate(toks):
        parts = _split_parts(w)
        for k, p_ in enumerate(parts):
            sw.append((ti, k, len(parts), p_, m if k == len(parts) - 1 else None))
    marks = [(i, s[4]) for i, s in enumerate(sw) if s[4] is not None]
    cand = defaultdict(list)
    prev_i, prev_m = -1, 0
    for i, m in marks:
        seg = list(range(prev_i + 1, i + 1))
        span = m - prev_m
        if len(seg) == span:
            for k, j in enumerate(seg):
                cand[prev_m + 1 + k].append(j)
        else:
            nums = range(prev_m + 1, m + 1) if span > 0 else range(m - len(seg) + 1, m + 1)
            for n in nums:
                kf, kb = n - (prev_m + 1), m - n
                if 0 <= kf < len(seg) and span > 0:
                    cand[n].append(seg[kf])
                if 0 <= kb < len(seg):
                    cand[n].append(seg[len(seg) - 1 - kb])
        prev_i, prev_m = i, m
    for k, j in enumerate(range(prev_i + 1, len(sw))):
        cand[prev_m + 1 + k].append(j)
    return sw, {n: list(dict.fromkeys(v)) for n, v in cand.items()}


def build_layout(write=True):
    lines = read_ocr_lines()
    toks, E, doi_lines, O, ali, sims = align(lines)
    ntok = len(toks)
    ALIGN_MIN = 0.34
    # ---------------------------------------------------------------- printed tokens -> OCR line / x
    tok_line, tok_x, tok_split, tok_src = [None] * ntok, [None] * ntok, [False] * ntok, ["inferred"] * ntok
    mk = []  # inline markers
    used_o = set()
    for ei, (k, txt, ti) in enumerate(E):
        oi = int(ali[ei])
        if k == "m":
            mk.append({"marker": int(txt), "after_printed_token": ti, "ocr_index": oi if oi >= 0 else None,
                       "ocr_text": O[oi][1] if oi >= 0 else None, "digits_exact": bool(oi >= 0 and O[oi][1] == txt)})
            if oi >= 0:
                used_o.add(oi)
            continue
        if oi >= 0 and sims[ei] >= ALIGN_MIN:
            tok_line[ti], tok_x[ti], tok_split[ti], tok_src[ti] = O[oi][2], (O[oi][3], O[oi][4]), O[oi][5], "ocr"
            used_o.add(oi)
    # unaligned printed tokens: same line as both aligned neighbors; at a line break, fill the unused OCR
    # word slots left on the earlier line first
    for ti in range(ntok):
        if tok_line[ti] is not None:
            continue
        a = next((j for j in range(ti - 1, -1, -1) if tok_src[j] == "ocr"), None)
        b = next((j for j in range(ti + 1, ntok) if tok_src[j] == "ocr"), None)
        la = tok_line[a] if a is not None else None
        lb = tok_line[b] if b is not None else None
        if la == lb or lb is None:
            tok_line[ti] = la
        elif la is None:
            tok_line[ti] = lb
        else:
            oa = next(i for i, o in enumerate(O) if o[2] == la and (o[3], o[4]) == tok_x[a])
            free_a = sum(1 for i in range(oa + 1, len(O)) if O[i][2] == la and i not in used_o and O[i][0] == "w")
            k_in_run = sum(1 for j in range(a + 1, ti) if tok_src[j] != "ocr")
            tok_line[ti] = la if k_in_run < free_a else lb
    # ---------------------------------------------------------------- physical lines
    phys = set(tok_line)
    for m in mk:
        if m["ocr_index"] is not None:
            phys.add(O[m["ocr_index"]][2])
    for ti in range(ntok):  # a word broken at the line end continues on the next OCR line
        if tok_split[ti]:
            nxt = [l_ for l_ in doi_lines if l_ > tok_line[ti]]
            phys.add(nxt[0])
    phys = sorted(phys)
    lid = {l_: i for i, l_ in enumerate(phys)}
    page_of = {lid[l_]: lines[l_]["page"] for l_ in phys}
    lines_on_page = Counter(page_of.values())
    line_on_page, cnt = {}, Counter()
    for l_ in phys:
        p = lines[l_]["page"]
        cnt[p] += 1
        line_on_page[lid[l_]] = cnt[p]
    text_left = {p: float(np.median([lines[l_]["left"] for l_ in phys if lines[l_]["page"] == p])) for p in PAGES}
    text_right = {p: float(np.percentile([lines[l_]["right"] for l_ in phys if lines[l_]["page"] == p], 90))
                  for p in PAGES}
    # x for printed tokens without an OCR box: interpolate between neighbors on the same line
    for ti in range(ntok):
        if tok_x[ti] is not None:
            continue
        same = [j for j in range(ntok) if tok_line[j] == tok_line[ti] and tok_x[j] is not None]
        bef, aft = [j for j in same if j < ti], [j for j in same if j > ti]
        if bef and aft:
            a, b = bef[-1], aft[0]
            c = tok_x[a][1] + (ti - a) / (b - a) * (tok_x[b][0] - tok_x[a][1])
        elif bef:
            c = tok_x[bef[-1]][1] + 12 * (ti - bef[-1])
        else:
            c = tok_x[aft[0]][0] - 12 * (aft[0] - ti)
        tok_x[ti] = (c - 4, c + 4)
    # ---------------------------------------------------------------- printed split words
    sw, cand = beale_candidates(toks)
    SW = []
    for j, (ti, k, K, w, m) in enumerate(sw):
        x0, x1 = tok_x[ti]
        if K > 1:
            wd = (x1 - x0) / K
            x0, x1 = x0 + k * wd, x0 + (k + 1) * wd
        li = lid[tok_line[ti]]
        p = page_of[li]
        SW.append({"j": j, "word": w, "printed_token": ti, "line": li, "page": p, "line_on_page": line_on_page[li],
                   "lines_on_page": lines_on_page[p], "xc": float(np.clip(((x0 + x1) / 2 - text_left[p]) /
                                                                          (text_right[p] - text_left[p]), 0, 1)),
                   "split_at_line_end": bool(tok_split[ti]), "src": tok_src[ti],
                   "marker_after": m if (m is not None and m > 10) else None,
                   "numeral_above": m if (m is not None and m <= 10) else None})
    by_line = defaultdict(list)
    for s in SW:
        by_line[s["line"]].append(s)
    line_tab = []
    for li in range(len(phys)):
        l_ = phys[li]
        ws = by_line.get(li, [])
        indented = lines[l_]["left"] - text_left[page_of[li]] > 6
        for k, s in enumerate(ws):
            s["pos_in_line"], s["words_in_line"] = k + 1, len(ws)
            s["line_first"], s["line_last"] = k == 0, k == len(ws) - 1
            s["para_start"] = bool(k == 0 and (indented or li == 0))
            s["page_top2"] = bool(s["line_on_page"] <= 2 and s["page"] != 17)
            s["page_bottom2"] = bool(s["line_on_page"] >= s["lines_on_page"] - 1 and s["page"] != 20)
        line_tab.append({"line": li, "page": page_of[li], "line_on_page": line_on_page[li],
                         "top_px": lines[l_]["top"], "left_px": lines[l_]["left"], "right_px": lines[l_]["right"],
                         "indented": bool(indented), "para_start": bool(indented or li == 0),
                         "first_split_word": ws[0]["j"] if ws else None, "last_split_word": ws[-1]["j"] if ws else None,
                         "n_words_starting": len(ws), "ocr_text": " ".join(w_["text"] for w_ in lines[l_]["words"])})
    for j, s in enumerate(SW):
        s["after_marker"] = SW[j - 1]["marker_after"] if j > 0 else None
    # ---------------------------------------------------------------- markers: where they sit
    for m in mk:
        j = max(jj for jj, s in enumerate(sw) if s[0] == m["after_printed_token"])
        m["word_split_index"] = j
        if m["ocr_index"] is None:
            continue
        oi = m["ocr_index"]
        ol = O[oi][2]
        same = [i for i, o in enumerate(O) if o[2] == ol and (o[0] == "m" or norm_word(o[1]))]
        m["line"] = lid[ol]
        m["page"] = page_of[lid[ol]]
        m["position_in_line"] = "line_start" if oi == same[0] else ("line_end" if oi == same[-1] else "interior")
        m["same_line_as_its_word"] = SW[j]["line"] == lid[ol]
        m["xc"] = float(np.clip(((O[oi][3] + O[oi][4]) / 2 - text_left[m["page"]]) /
                                (text_right[m["page"]] - text_left[m["page"]]), 0, 1))
    # ---------------------------------------------------------------- Beale numbers -> printed positions
    beale = {e["n"]: e for e in json.loads((ROOT / "data/derived/doi_beale.json").read_text())["words"]}
    FEATS = ("line_first", "line_last", "para_start", "page_top2", "page_bottom2")
    words = []
    for n in sorted(beale):
        e = beale[n]
        cj = cand[n]
        j0 = next((j for j in cj if sw[j][3] == e["word"]), cj[0])
        s = SW[j0]
        alt = [j for j in cj if j != j0]
        d = {"n": n, "word": e["word"], "split_index": j0, "alt_split_index": alt,
             **{k: s[k] for k in ("page", "line", "line_on_page", "lines_on_page", "pos_in_line", "words_in_line",
                                  "line_first", "line_last", "para_start", "page_top2", "page_bottom2",
                                  "marker_after", "after_marker", "numeral_above", "split_at_line_end", "xc", "src")}}
        d["alt_differs"] = sorted({k for j in alt for k in FEATS + ("line",) if SW[j][k] != s[k]})
        words.append(d)
    # ---------------------------------------------------------------- validation
    page_first = {p: min(w["n"] for w in words if w["page"] == p) for p in PAGES}
    full = []
    for li, L in enumerate(line_tab):
        nxt_para = li + 1 < len(line_tab) and line_tab[li + 1]["para_start"]
        if not nxt_para and li + 1 < len(line_tab) and line_tab[li + 1]["page"] == L["page"]:
            full.append(L["n_words_starting"])
    pos_counts = Counter(m.get("position_in_line") for m in mk)
    val = {"page_first_word": page_first,
           "page_breaks_after": [page_first[p + 1] - 1 for p in PAGES[:-1]],
           "expected_page_breaks_after_M5": [306, 756, 1261],
           "inline_markers": len(mk), "inline_markers_aligned_to_an_OCR_marker": sum(m["ocr_index"] is not None for m in mk),
           "inline_markers_digits_read_exactly": sum(m["digits_exact"] for m in mk),
           "marker_position_in_line": dict(pos_counts),
           "markers_printed_on_a_different_line_from_their_word": [
               {"marker": m["marker"], "word": sw[m["word_split_index"]][3], "marker_line": m.get("line"),
                "word_line": SW[m["word_split_index"]]["line"]} for m in mk if not m.get("same_line_as_its_word", True)],
           "printed_tokens": ntok, "printed_tokens_located_by_OCR": sum(s == "ocr" for s in tok_src),
           "printed_tokens_inferred_from_neighbours": [toks[ti][0] for ti in range(ntok) if tok_src[ti] != "ocr"],
           "split_words": len(SW), "physical_lines": len(line_tab), "lines_per_page": dict(lines_on_page),
           "paragraph_starts": sum(L["para_start"] for L in line_tab),
           "words_starting_per_full_line": {"mean": float(np.mean(full)), "sd": float(np.std(full)),
                                            "min": int(min(full)), "max": int(max(full)),
                                            "hist": dict(sorted(Counter(full).items()))},
           "beale_numbers_whose_alternative_position_changes_a_feature":
               [w["n"] for w in words if w["alt_differs"]]}
    out = {"description": __doc__.strip(), "validation": val, "lines": line_tab, "split_words": SW,
           "words": words, "markers": mk}
    if write:
        LAYOUT_JSON.write_text(json.dumps(out, indent=1))
        print(f"wrote {LAYOUT_JSON}")
        print(json.dumps(val, indent=1))
    return out


def check():
    lay = json.loads(LAYOUT_JSON.read_text())
    SW = lay["split_words"]
    nmap = defaultdict(list)
    for w in lay["words"]:
        nmap[w["split_index"]].append(w["n"])
    for L in lay["lines"]:
        if L["first_split_word"] is None:
            ws, rng_ = [], "   -   "
        else:
            js = range(L["first_split_word"], L["last_split_word"] + 1)
            ws = [SW[j]["word"] for j in js]
            n0 = nmap.get(L["first_split_word"], ["?"])
            n1 = nmap.get(L["last_split_word"], ["?"])
            rng_ = f"{n0[0]:>4}-{n1[-1]:>4}"
        print(f"p{L['page']} l{L['line_on_page']:2d} {'P' if L['para_start'] else ' '} {rng_} "
              f"({L['n_words_starting']:2d}) | {' '.join(ws)}\n{'':22s}OCR: {L['ocr_text']}")


# ============================================================================ pre-registration
# Written after the layout was reconstructed and validated (build_layout / check) and BEFORE any cipher
# number was looked up in it. Nothing below was changed after the first `test` run.
WIN = (30, 1000)
SHIFTS = [k for k in range(-20, 21) if k != 0]
COUNT_FEATURES = ["line_first", "line_last", "after_marker", "at_marker", "para_start", "page_top2", "page_bottom2"]
FEATURES = COUNT_FEATURES + ["column_concentration", "vertical_drift"]
DRIFT_MAX_STEP = 60
N_COL_BINS = 5
PREREG = {
    "registered": "2026-12-04, after layout validation, before any cipher-vs-layout statistic was computed",
    "targets": {"B3": "C['B3'] (618 numbers)", "B1p2": "C['B1'][206:] (314 numbers)"},
    "references": {"B2": "C['B2'] (emended; genuine, letter-constrained)", "B1p1": "C['B1'][:206] (made from B2's worksheet)"},
    "window": "only numbers 30 <= n <= 1000 (tokens kept by their unshifted value)",
    "unit": "primary: every token (occurrence) in the window; secondary: distinct numbers in the window",
    "mapping": "Beale number n -> printed word = doi_beale.json's default candidate; alternatives reported as sensitivity",
    "features": {
        "line_first": "n is the first word that begins on its printed line",
        "line_last": "n is the last word that begins on its printed line (incl. a word hyphenated across the line end)",
        "after_marker": "n is the first word printed after an inline marker '(N)'",
        "at_marker": "n is the word an inline marker '(N)' follows (the numbered word itself)",
        "para_start": "n is the first word of a printed paragraph (indented line, or the DoI's first line)",
        "page_top2": "n begins on one of the first two printed lines of p. 18, 19 or 20",
        "page_bottom2": "n begins on one of the last two printed lines of p. 17, 18 or 19",
        "column_concentration": f"chi2 of the words' horizontal positions in {N_COL_BINS} equal bins of the text width "
                                "(uniform expectation); larger = more concentrated in some columns",
        "vertical_drift": f"mean |x_b - x_a| (fraction of text width) over consecutive cipher numbers a -> b with "
                          f"1 <= b - a <= {DRIFT_MAX_STEP}, both in the window; smaller = the eye moves down the "
                          "page staying in one column",
    },
    "statistic": "share of window tokens with the feature (count features); the chi2 / mean |dx| (others)",
    "alternative": "over-representation (greater) for every feature except vertical_drift (less)",
    "nulls": {
        "shift": "add k = +-1..20 to every number (window fixed by the unshifted value); z = (obs - mean)/sd over "
                 "the 40 shifts, p_norm = one-sided normal tail; p_rank = (1 + #shifts at least as extreme)/41 "
                 "(floor 0.024). Applied to targets and references.",
        "F": "posterior predictive of the fitted fabrication model F of beale/b3_fabrication_model.py (B3 and B1 "
             "part 2 fits, IS-ABC draws within eps = 2.5, resampled by weight), 2000 sequences of the target's "
             "length; p = (1 + #sims at least as extreme)/2001. Targets only (F is not fitted to B2 / B1 part 1).",
    },
    "multiple_testing": "Holm over 9 features x 2 targets = 18 tests, separately for p_norm(shift) and p(F). "
                        "References are descriptive (uncorrected).",
    "known_before_registration": (
        "The B3 report lists B3's complete x10-x19 clusters 111-119, 211-219, 310-321. The layout shows 307-330 "
        "is the first two lines of p. 18, so page_top2 is NOT a blind test for B3 (it also replicates aramisbb's "
        "post hoc '307-328' claim). It is blind for B1 part 2 and the references. B3 avoids multiples of 10 "
        "(fitted a10 ~ 0.5), which bears on at_marker; F reproduces that habit, the shift null does not."),
}


def layout_arrays(alt=False):
    """Per-number feature arrays indexed by Beale number n (0..1312). alt=True uses the alternative candidate
    position where one exists (sensitivity)."""
    lay = json.loads(LAYOUT_JSON.read_text())
    SW = lay["split_words"]
    N = max(w["n"] for w in lay["words"]) + 1
    A = {f: np.zeros(N, bool) for f in COUNT_FEATURES}
    xc = np.full(N, np.nan)
    line = np.full(N, -1)
    after = {}
    for j, s in enumerate(SW):
        if s["marker_after"] is not None and j + 1 < len(SW):
            after[j + 1] = True
    for w in lay["words"]:
        j = w["alt_split_index"][0] if (alt and w["alt_split_index"]) else w["split_index"]
        s = SW[j]
        n = w["n"]
        A["line_first"][n] = s["line_first"]
        A["line_last"][n] = s["line_last"]
        A["after_marker"][n] = s["after_marker"] is not None
        A["at_marker"][n] = s["marker_after"] is not None
        A["para_start"][n] = s["para_start"]
        A["page_top2"][n] = s["page_top2"]
        A["page_bottom2"][n] = s["page_bottom2"]
        xc[n] = s["xc"]
        line[n] = s["line"]
    return A, xc, line


def feature_stats(seq, A, xc, shift=0, distinct=False):
    """The 9 pre-registered statistics for one number sequence (cipher order), optionally shifted."""
    seq = np.asarray(seq, np.int64)
    keep = (seq >= WIN[0]) & (seq <= WIN[1])
    v = seq[keep] + shift
    if distinct:
        v = np.unique(seq[keep]) + shift
    out = {f: float(A[f][v].mean()) if len(v) else np.nan for f in COUNT_FEATURES}
    h = np.histogram(xc[v], bins=N_COL_BINS, range=(0, 1))[0]
    e = len(v) / N_COL_BINS
    out["column_concentration"] = float(((h - e) ** 2 / e).sum()) if len(v) else np.nan
    a, b = seq[:-1], seq[1:]
    ok = ((a >= WIN[0]) & (a <= WIN[1]) & (b >= WIN[0]) & (b <= WIN[1]) & (b - a >= 1) & (b - a <= DRIFT_MAX_STEP))
    out["vertical_drift"] = float(np.abs(xc[b[ok] + shift] - xc[a[ok] + shift]).mean()) if ok.any() else np.nan
    out["n_window_tokens"] = int(keep.sum()) if not distinct else int(len(v))
    out["n_drift_pairs"] = int(ok.sum())
    return out


def _greater(f):
    return f != "vertical_drift"


def holm(ps):
    ps = np.asarray(ps, float)
    o = np.argsort(ps)
    adj = np.empty_like(ps)
    run = 0.0
    m = len(ps)
    for r, i in enumerate(o):
        run = max(run, min(1.0, (m - r) * ps[i]))
        adj[i] = run
    return adj


def shift_null(seq, A, xc, distinct=False):
    from math import erf, sqrt
    obs = feature_stats(seq, A, xc, 0, distinct)
    sh = [feature_stats(seq, A, xc, k, distinct) for k in SHIFTS]
    res = {}
    for f in FEATURES:
        nul = np.array([s[f] for s in sh])
        mu, sd = float(nul.mean()), float(nul.std(ddof=1))
        z = (obs[f] - mu) / sd if sd > 0 else 0.0
        zz = z if _greater(f) else -z
        p_norm = 0.5 * (1 - erf(zz / sqrt(2)))
        ext = (nul >= obs[f]) if _greater(f) else (nul <= obs[f])
        res[f] = {"observed": obs[f], "shift_mean": mu, "shift_sd": sd, "z": float(z), "p_norm": float(p_norm),
                  "p_rank": float((1 + ext.sum()) / (len(nul) + 1)),
                  "shifts_ge_obs" if _greater(f) else "shifts_le_obs": int(ext.sum())}
    return res, obs


def f_posterior_sequences(tag, n_seq=2000, seed=11):
    """Posterior-predictive sequences of the fitted fabrication model F, reproducing analyze_target's posterior
    (IS draws within eps = 2.5, widened until ESS >= 100, resampled by importance weight) from the cached draws
    and the stored ABC distance scale."""
    import beale.b3_fabrication_model as BF
    res = json.loads(BF.OUT_JSON.read_text())
    key = {"B3": "B3", "B1P2": "B1_part2"}[tag]
    scale = np.array([res[key]["distance_scale_fit_stats"][s] for s in BF.FIT_STATS])
    obs_c = BF.B3 if tag == "B3" else BF.B1P2
    obs = BF.stat_vec(obs_c)
    N = res[key]["importance_draws_per_model"]
    rr = [np.load(BF.CACHE / f"is_{tag}_F_{N}_r{r}.npz") for r in (1, 2)]
    U = np.concatenate([r["U"] for r in rr])
    TH = np.concatenate([r["TH"] for r in rr])
    X = np.concatenate([r["X"] for r in rr])
    q = np.mean([BF._prop_density(U, r["mu"], r["cov"], 0.2, 5.0) for r in rr], axis=0)
    w = 1.0 / q
    D = np.sqrt((((X[:, BF.FIT_IDX] - obs[BF.FIT_IDX]) / scale) ** 2).sum(1))
    eps = 2.5
    while True:
        acc = np.where(D < eps)[0]
        v = w[acc]
        ess = v.sum() ** 2 / (v ** 2).sum() if len(acc) else 0
        if ess >= 100 or eps >= 6:
            break
        eps += 0.25
    rng = np.random.default_rng(seed)
    pick = acc[rng.choice(len(acc), n_seq, p=v / v.sum())]
    seqs = BF.simulate_stats("F", TH[pick], rng, len(obs_c), seqs=True)
    names = BF.PARAMS["fab"]
    info = {"eps": eps, "n_accepted": int(len(acc)), "ESS": float(ess),
            "posterior_median_check": {nm: float(np.median(TH[pick][:, i])) for i, nm in enumerate(names)}}
    return seqs, info


def f_null(seq, seqs, A, xc, distinct=False):
    obs = feature_stats(seq, A, xc, 0, distinct)
    sims = [feature_stats(s, A, xc, 0, distinct) for s in seqs]
    res = {}
    for f in FEATURES:
        nul = np.array([s[f] for s in sims], float)
        nul = nul[np.isfinite(nul)]
        ext = (nul >= obs[f]) if _greater(f) else (nul <= obs[f])
        res[f] = {"observed": obs[f], "F_mean": float(nul.mean()), "F_sd": float(nul.std()),
                  "F_q05": float(np.quantile(nul, 0.05)), "F_q95": float(np.quantile(nul, 0.95)),
                  "p": float((1 + ext.sum()) / (len(nul) + 1))}
    return res


def ciphers():
    from beale import stats as S
    C = S.load_ciphers()
    return {"B3": C["B3"], "B1p2": C["B1"][206:], "B2": C["B2"], "B1p1": C["B1"][:206]}


def run_tests():
    A, xc, _ = layout_arrays()
    Aalt, xcalt, _ = layout_arrays(alt=True)
    C = ciphers()
    out = {"preregistration": PREREG,
           "feature_base_rates_in_window": {f: float(A[f][WIN[0]:WIN[1] + 1].mean()) for f in COUNT_FEATURES},
           "results": {}}
    fseqs = {}
    for name, tag in (("B3", "B3"), ("B1p2", "B1P2")):
        fseqs[name], info = f_posterior_sequences(tag)
        out.setdefault("F_posterior", {})[name] = info
        print(f"F posterior {name}: {info['eps']} {info['n_accepted']} ESS {info['ESS']:.0f} "
              f"mu {info['posterior_median_check']['mu']:.1f} R {info['posterior_median_check']['R']:.0f}", flush=True)
    for name, seq in C.items():
        r = {}
        for unit, dist in (("tokens", False), ("distinct", True)):
            sres, obs = shift_null(seq, A, xc, dist)
            r[unit] = {"n_window": obs["n_window_tokens"], "n_drift_pairs": obs["n_drift_pairs"], "shift": sres}
            if name in fseqs:
                r[unit]["F"] = f_null(seq, fseqs[name], A, xc, dist)
        alt_obs = feature_stats(seq, Aalt, xcalt)
        r["sensitivity_alternative_positions"] = {f: alt_obs[f] for f in FEATURES}
        out["results"][name] = r
    # Holm over the 18 target tests (primary unit = tokens)
    for null, pkey in (("shift", "p_norm"), ("F", "p")):
        keys = [(t, f) for t in ("B3", "B1p2") for f in FEATURES]
        ps = [out["results"][t]["tokens"][null][f][pkey] for t, f in keys]
        adj = holm(ps)
        for (t, f), a in zip(keys, adj):
            out["results"][t]["tokens"][null][f]["p_holm"] = float(a)
    out["layout_validation"] = json.loads(LAYOUT_JSON.read_text())["validation"]
    if OUT_JSON.exists():  # keep the post hoc block written by `explore`
        prev = json.loads(OUT_JSON.read_text())
        if "post_hoc_x10_x19" in prev:
            out["post_hoc_x10_x19"] = prev["post_hoc_x10_x19"]
    OUT_JSON.write_text(json.dumps(out, indent=1))
    print(f"wrote {OUT_JSON}")
    # summary table
    for name in C:
        print(f"\n{name}: n_window {out['results'][name]['tokens']['n_window']}")
        for f in FEATURES:
            s = out["results"][name]["tokens"]["shift"][f]
            line = (f"  {f:22s} obs {s['observed']:.4f}  shift {s['shift_mean']:.4f}±{s['shift_sd']:.4f} "
                    f"z {s['z']:+.2f} p_norm {s['p_norm']:.3f} p_rank {s['p_rank']:.3f}")
            if name in fseqs:
                F = out["results"][name]["tokens"]["F"][f]
                line += (f" | F {F['F_mean']:.4f}±{F['F_sd']:.4f} p {F['p']:.4f} "
                         f"holm(shift) {s.get('p_holm', np.nan):.3f} holm(F) {F.get('p_holm', np.nan):.3f}")
            print(line)
    return out


# ============================================================================ post hoc: x10-x19 crowding
def _tens(vals):
    c = Counter((x % 100) // 10 for x in vals)
    n = len(vals)
    e = n / 10 if n else np.nan
    chi = float(sum((c[i] - e) ** 2 / e for i in range(10))) if n else None
    return {"n": n, "tens_counts": [c[i] for i in range(10)], "x10_19": c[1],
            "x10_19_share": (c[1] / n) if n else None, "chi2": chi}


def explore():
    """POST HOC (after the pre-registered tests): can the printed layout explain why distinct numbers >= 100
    crowd into x10-x19 of their hundred?"""
    lay = json.loads(LAYOUT_JSON.read_text())
    W = {w["n"]: w for w in lay["words"]}
    Lt = lay["lines"]
    mk = {m["marker"]: m for m in lay["markers"]}
    A, xc, _ = layout_arrays()
    C = ciphers()
    out = {"note": "post hoc; not part of the pre-registered tests"}
    # 1. tens-digit profile of each layout feature over words 100-999
    r = np.arange(100, 1000)
    out["tens_profile_of_layout_features_100_999"] = {f: _tens(r[A[f][r]].tolist()) for f in COUNT_FEATURES}
    out["tens_profile_of_layout_features_100_999"]["all_words"] = _tens(r.tolist())
    # 2. where each hundred's x10-x19 block sits on the page
    blocks = {}
    for h in range(1, 10):
        H = 100 * h
        ls = sorted({W[n]["line"] for n in range(H + 10, H + 20)})
        m0, m1 = mk.get(H), mk.get(H + 10)
        nxt = [W[n]["n"] for n in W if m0 and W[n]["line"] == m0.get("line", -9) + 1 and W[n]["line_first"]]
        blocks[H] = {
            "marker_h00": None if not m0 else {k: m0.get(k) for k in ("page", "line", "position_in_line", "xc")},
            "marker_h10": None if not m1 else {k: m1.get(k) for k in ("page", "line", "position_in_line", "xc")},
            "x10_x19_lines": [{"line": l_, "page": Lt[l_]["page"], "line_on_page": Lt[l_]["line_on_page"],
                               "first_word": min(n for n in W if W[n]["line"] == l_)} for l_ in ls],
            "line_starts_in_h00_h29": [n for n in range(H, H + 30) if W[n]["line_first"]],
            "first_word_of_line_after_the_h00_marker_line": nxt[0] if nxt else None,
            "printed_markers_present": H + 10 <= 816}
    out["x10_x19_blocks_on_the_page"] = blocks
    # 3. per-hundred token counts by decade, and the within-decade profile of x10-x19
    per = {}
    for name in ("B3", "B1p2", "B2"):
        cnt = Counter(C[name])
        per[name] = {H: {"h00_09": sum(cnt[n] for n in range(H, H + 10)),
                         "h10_19": sum(cnt[n] for n in range(H + 10, H + 20)),
                         "h20_29": sum(cnt[n] for n in range(H + 20, H + 30))} for H in range(100, 1000, 100)}
        per[name]["within_decade_h10_to_h19_summed_over_hundreds"] = [
            sum(cnt[H + 10 + k] for H in range(100, 1000, 100)) for k in range(10)]
    out["tokens_per_decade"] = per
    # 4. top of p.18: first printed marker on the page is (310); words 307-309 precede it
    cnt3 = Counter(C["B3"])
    a, b = sum(cnt3[n] for n in (307, 308, 309)), sum(cnt3[n] for n in range(310, 322))
    out["p18_top_boundary_B3"] = {
        "tokens_307_309 (first 3 words of p.18, before the (310) marker)": a,
        "tokens_310_321": b,
        "P_0_of_(a+b)_in_307_309_if_uniform_over_307_321": float((12 / 15) ** (a + b)) if a == 0 else None,
        "p18_first_line_words": f"{Lt[[l_['line'] for l_ in Lt if l_['page'] == 18][0]]['ocr_text']}"}
    # 5. is the crowding carried by the page-top cluster? by the ranges with printed markers?
    rob = {}
    for name in ("B3", "B1p2", "B2", "B1p1"):
        d = sorted(set(x for x in C[name] if x >= 100))
        rob[name] = {"all_distinct_ge100_lt1000": _tens([x for x in d if x < 1000]),
                     "excluding_300_399": _tens([x for x in d if x < 1000 and not 300 <= x < 400]),
                     "excluding_page_top2_and_bottom2_words": _tens([x for x in d if x < 1000 and not
                                                                     (A["page_top2"][x] or A["page_bottom2"][x])]),
                     "range_100_816_printed_markers": _tens([x for x in d if x <= 816]),
                     "range_817_1312_no_printed_markers": _tens([x for x in d if 817 <= x <= 1312])}
    out["tens_chi2_robustness"] = rob
    # 6. page_top2 under F once x10-x19 numbers are set aside (does the page top add anything?)
    seqs, _ = f_posterior_sequences("B3")
    def ptop(seq):
        seq = np.asarray(seq)
        k = (seq >= WIN[0]) & (seq <= WIN[1]) & ~(((seq % 100) // 10 == 1) & (seq >= 100))
        return float(A["page_top2"][seq[k]].mean())
    o = ptop(C["B3"])
    sim = np.array([ptop(s_) for s_ in seqs])
    out["B3_page_top2_without_x10_x19_numbers_vs_F"] = {"observed": o, "F_mean": float(sim.mean()),
                                                         "p_greater": float((1 + (sim >= o).sum()) / (len(sim) + 1))}
    res = json.loads(OUT_JSON.read_text()) if OUT_JSON.exists() else {}
    res["post_hoc_x10_x19"] = out
    OUT_JSON.write_text(json.dumps(res, indent=1, default=int))
    print(json.dumps({k: out[k] for k in ("p18_top_boundary_B3", "B3_page_top2_without_x10_x19_numbers_vs_F")}, indent=1))
    for name, v in rob.items():
        print(name, {k: (v[k]["n"], v[k]["x10_19"], None if v[k]["chi2"] is None else round(v[k]["chi2"], 1)) for k in v})
    for name in per:
        print(name, "within-decade x10..x19:", per[name]["within_decade_h10_to_h19_summed_over_hundreds"])
        print("   ", {H: (v["h00_09"], v["h10_19"], v["h20_29"]) for H, v in per[name].items() if isinstance(H, int)})
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "layout"
    if cmd == "ocr":
        ocr()
    elif cmd == "layout":
        build_layout()
    elif cmd == "check":
        check()
    elif cmd == "test":
        run_tests()
    elif cmd == "explore":
        explore()
