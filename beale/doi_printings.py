"""M8.6: Declaration printings read on into each book.

Phase 1 (this file as written): the method as code, testable on the local Declaration text. Phase 2
(after data/raw/doi_printings.planned_manifest.tsv is approved) feeds it the downloaded text
layers. Nothing here downloads anything.

Hypothesis
----------
B2 is a book cipher on a *printed* Declaration of a specific textual class: Stephen Matyas compared
321 printings of 1776-1822 with the Declaration reconstructed from B2 and found 26, all in books,
consistent with it (list: Matyas 2011, *Beale Treasure Story: The Hoax Theory Deflated*, App. 12).
If B1 or B3 were genuine, the most natural key is the same volume read on past the Declaration
(Trist's 1847 ciphers used two texts from one book). Gutenberg cannot reach these volumes.

Reference text R
----------------
The pamphlet's Declaration (data/sources/wikisource.json, hyphenated compounds split, as Beale
counted) with the two readings B2 shows Beale's copy had and the pamphlet lacks:
  word 95      'unalienable'  (pamphlet 'inalienable'; B2 uses 95 for u three times)
  words 509-10 'mean time'   (pamphlet 'meantime'; the 500-510 interval then has 10 words, Matyas)
Beale's numbering of R, n -> R index, comes from data/derived/doi_beale.json. Its offset
idx_R(n) - (n - 1) is Beale's clerical slip profile (a word missed in 240-250, 630-640 and 670-680;
the (480) marker written twice), which belongs to Beale's worksheet, not to any printing, so it is
transplanted unchanged onto every candidate printing.

Pipeline for one printing (phase 2)
-----------------------------------
1. text layer -> pages (IA _djvu.txt pages are separated by form feeds; hOCR gives page boxes)
2. clean: page furniture (running heads, folios, catchwords, signature marks), end-of-line
   hyphenation, long s, ligatures -> tokens counted Beale's way (hyphenated compound = 2 words)
3. locate the Declaration and align it word by word to R (banded DP with split / merge moves),
   which separates genuine text variants (insert / delete against R) from OCR splits and merges
4. CONTROL: decode B2 through R's numbering transplanted onto the printing; pass = >= 759/763
5. SEARCH (only printings that pass or whose failure is explained):
   H1 continuation: Beale's numbering run on past 'honor' (n > 1312) into the following text;
      decode B1's numbers above 1312 (B1 part 2 and B3 lie inside the Declaration otherwise,
      which M5 already closed).
   H2 same book, other text: sliding start over the whole volume (m6_keysearch.slide_scores),
      then miscount refinement (drift_refine.refine_batch) of every start (scan_stream with
      top_k=None; the selftest uses the top 50), for B3 and B1 part 2.
6. OCR robustness: the split/merge rate is measured on the printing's own Declaration against R;
   planted keys with that rate of word-boundary noise give the power (see `planted_control`).

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.doi_printings selftest [--quick]
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.doi_printings control PATH   (phase 2)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.doi_printings scan PATH       (phase 2)
    .venv/bin/python -m beale.doi_printings manifest                             (sizes, flags)
"""
import argparse
import csv
import difflib
import json
import re
import sys
import time
from functools import lru_cache
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.b2_plaintext import LETTERS as B2_PLAIN  # noqa: E402
from beale.doi import _split_hyph, first_letter  # noqa: E402

OUT_DIR = ROOT / "data/derived/doi_printings"
MANIFEST = ROOT / "data/raw/doi_printings.planned_manifest.tsv"
CONVENTIONS = {811: "y", 1005: "x"}   # Beale's fixed non-initial conventions (doi_beale.json)
PASS_RIGHT = 759                       # Beale's numbering on R gives 759/763 (4 misses are B2's own)
LAST_N = 1312                          # 'honor' = Beale's last numbered word
B1_PART2_FROM = 206                    # 0-based, as drift_refine.targets()

# Known textual variant points (Beale's word number n of the affected word) that Matyas names as
# discriminating (counts out of the 321 pre-1823 printings in his Checklist); the control reports
# what the printing has there and always takes its reading literally.
VARIANT_POINTS = {
    "95 unalienable/inalienable": 95,
    "148-149 'or to' abolish -> 'or'/'and' (64 of 321 printings)": 149,
    "155 'institute a new government' ('a' absent in 209 of 321)": 155,
    "509-510 'mean time' -> 'meantime' (16 of 321)": 509,
}


# Readings at the named variant points that count as a different text (not OCR garble).
KNOWN_ALTERNATIVES = {"unalienable": ("inalienable",), "to": (), "a": (), "mean": ("meantime",), "time": ()}


# ----------------------------------------------------------------------------------------- words
_LONG_S = str.maketrans({"ſ": "s", "ﬅ": "st", "ﬆ": "st"})
_LIG = {"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl", "æ": "ae",
        "œ": "oe"}


def norm(w: str) -> str:
    """Lower-case letters only, long s and ligatures expanded ('Struggle,' -> 'struggle')."""
    w = w.translate(_LONG_S)
    for k, v in _LIG.items():
        w = w.replace(k, v)
    return re.sub(r"[^a-z]", "", w.lower())


def words_beale(text: str) -> list:
    """Tokens counted Beale's way: a hyphenated compound is two words; apostrophes join."""
    from beale.m6_keysearch import tokenize
    return tokenize(text.translate(_LONG_S), split_hyphens=True)


# ------------------------------------------------------------------------------------- reference
@lru_cache(maxsize=1)
def reference():
    """-> (R tokens, idx: n -> 0-based R index, ambiguous n set).

    R = pamphlet Declaration (hyphen split) with 'inalienable' -> 'unalienable' and
    'meantime' -> 'mean time'. idx follows doi_beale.json by a monotone match of each n's word."""
    toks = [w for w, _ in _split_hyph(json.loads((ROOT / "data/sources/wikisource.json").read_text())["doi_tokens"])]
    R = []
    for w in toks:
        if norm(w) == "inalienable":
            R.append("unalienable")
        elif norm(w) == "meantime":
            R += ["mean", "time" + w[len(w.rstrip(",.;:")):]]
        else:
            R.append(w)
    _, ent = S.load_doi()
    idx, amb, p = {}, set(), 0
    for n in sorted(ent):
        e = ent[n]
        want = norm(e["word"])
        if n in (509, 510) and want == "meantime":
            want = "mean" if n == 509 else "time"
        for j in range(p, min(p + 25, len(R))):
            if norm(R[j]) == want:
                idx[n], p = j, j + 1
                break
        else:
            raise RuntimeError(f"reference: cannot place n={n} ({e['word']})")
        if e.get("ambiguous") and n not in (506, 507, 508, 509):   # 506-509 resolved by 'mean time'
            amb.add(n)
    return R, idx, amb


def slip_profile():
    """Beale's clerical offsets idx_R(n) - (n - 1), as [(first n, offset)] at each change."""
    _, idx, _ = reference()
    out, prev = [], None
    for n in sorted(idx):
        d = idx[n] - (n - 1)
        if d != prev:
            out.append((n, d))
            prev = d
    return out


# ------------------------------------------------------------------------------------- alignment
@lru_cache(maxsize=200_000)
def _sim(a: str, b: str) -> float:
    if a == b:
        return 1.0
    if not a or not b:
        return 0.0
    s = difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()
    if "f" in a or "f" in b:            # long s read as f ('fhould' = 'should'): compare with f -> s too
        s = max(s, difflib.SequenceMatcher(None, a.replace("f", "s"), b.replace("f", "s"), autojunk=False).ratio())
    return s


def _boundary_ok(x: str, y: str) -> bool:
    """A split or merge made by OCR moves a space and keeps (nearly) the letters: length within one,
    similarity >= 0.8 ('ri ights' = 'rights'). At the named variant points such a move is still taken
    literally by corrected_doi, so 'institutea' cannot hide a missing 'a'."""
    if len(x) == len(y):
        return _sim(x, y) >= 0.8
    return abs(len(x) - len(y)) == 1 and min(len(x), len(y)) >= 5 and _sim(x, y) >= 0.85


def align(ref: list, ocr: list, band: int = 80):
    """Banded word alignment of ref -> ocr tokens. Moves and costs:
       M  match / substitution  1 - sim (letters garbled: the word count is intact)
       S  split: one ref word = two OCR tokens          0.2 (OCR inserted a space; same letters)
       G  merge: two ref words = one OCR token          0.2 (OCR lost a space; same letters)
       I  OCR token with no ref word                    1.0 (text variant or furniture)
       D  ref word with no OCR token                    1.0 (text variant or dropped word)
    -> (map: ref index -> ocr index of its (first) token or None, ops: list of (op, i, j))."""
    a = [norm(w) for w in ref]
    b = [norm(w) for w in ocr]
    n, m = len(a), len(b)
    INF = 1e18
    # the diagonal: OCR text runs word for word with the reference except for local damage, and
    # ocr may run on past the reference's end (free end), so the band follows j = i
    lo = [max(0, i - band) for i in range(n + 1)]
    hi = [min(m, i + band) for i in range(n + 1)]
    cost = [dict() for _ in range(n + 1)]
    back = [dict() for _ in range(n + 1)]
    cost[0][0] = 0.0
    for i in range(n + 1):
        for j in range(lo[i], hi[i] + 1):
            c = cost[i].get(j, INF)
            if c >= INF:
                continue
            cand = []
            if i < n and j < m:
                cand.append(("M", i + 1, j + 1, 1.0 - _sim(a[i], b[j]) if a[i] != b[j] else 0.0))
            if i < n and j + 1 < m and _boundary_ok(a[i], b[j] + b[j + 1]):
                cand.append(("S", i + 1, j + 2, 0.2))
            if i + 1 < n and j < m and _boundary_ok(a[i] + a[i + 1], b[j]):
                cand.append(("G", i + 2, j + 1, 0.2))
            if j < m:
                cand.append(("I", i, j + 1, 1.0))
            if i < n:
                cand.append(("D", i + 1, j, 1.0))
            for op, i2, j2, w in cand:
                if not (lo[i2] <= j2 <= hi[i2]):
                    continue
                v = c + w
                if v < cost[i2].get(j2, INF):
                    cost[i2][j2] = v
                    back[i2][j2] = (op, i, j)
    j = min(cost[n], key=cost[n].get)       # free end in ocr (the volume goes on)
    ops, i = [], n
    while i > 0 or j > 0:
        if j not in back[i]:
            break
        op, pi, pj = back[i][j]
        ops.append((op, pi, pj))
        i, j = pi, pj
    ops.reverse()
    amap = {}
    for op, i, j in ops:
        if op in ("M", "S"):
            amap[i] = j
        elif op == "G":
            amap[i] = j
            amap[i + 1] = None            # the second word of a merged pair has no own token
        elif op == "D":
            amap[i] = None
    return amap, ops


def locate_doi(tokens: list, start_hint: int = None):
    """Index of 'When' in 'When in the course of human events' and the index after 'sacred honor',
    both fuzzy (each probe word may sit one place off, garbled, or be missing).
    -> (start, end) token indices, end exclusive (None if the end is not found), or None."""
    probe = ["when", "in", "the", "course", "of", "human", "events", "it", "becomes", "necessary"]
    t = [norm(w) for w in tokens]
    lo, hi = (0, len(t)) if start_hint is None else (max(0, start_hint - 3000), min(len(t), start_hint + 3000))
    best, bi = 0.0, None
    anchors = [j for j in range(lo, hi) if t[j][:4] in ("huma", "even", "cour", "eour", "conr")]
    cands = sorted({i for j in anchors for i in range(max(lo, j - 6), j)})
    for i in cands:
        if i + len(probe) > len(t):
            continue
        sc = 0
        for k, pw in enumerate(probe):
            sc += max((_sim(pw, y) for y in t[max(0, i + k - 1):i + k + 2]), default=0.0) >= 0.75
        if sc > best or (sc == best and bi is not None and _sim("when", t[i]) > _sim("when", t[bi])):
            best, bi = sc, i
    if bi is None or best < 0.7 * len(probe):
        return None
    for k in range(bi + 1100, min(len(t), bi + 1700)):
        if _sim(t[k], "honor") >= 0.7 or _sim(t[k], "honour") >= 0.7:
            if any(_sim(t[q], "sacred") >= 0.7 for q in range(k - 2, k)):
                return bi, k + 1
    return bi, None


# --------------------------------------------------------------------------------------- control
_FURNITURE = re.compile(r"^([ivxlcdm]+|[a-z]|\d+)$")


def corrected_doi(R: list, seg: list, ops: list, mode: str = "literal"):
    """The printing's Declaration as Beale would have counted it, OCR damage repaired.

    Always repaired as OCR damage: letters garbled inside a word (M with sim >= 0.6: R's spelling is
    used for the initial); a word split in two (S) or two words run together (G) with the same letters;
    inserted tokens that are not words (not in the lexicon), folios and signature letters, or runs of
    >= 2 inserted tokens (a running head or bleed-through left in); runs of >= 2 missing words, or a
    missing word next to a garbled token (OCR lost part of a line).
    'Candidate variants' are what is left: ONE inserted lexicon word, ONE missing word, or a different
    word (M with sim < 0.6). They may be the printing's own text, which changes Beale's count, or OCR.
    mode='literal' keeps them (a strict test), mode='repaired' repairs them too (the OCR reading).
    At the named variant points (VARIANT_POINTS, and 510) the OCR reading is taken literally in both
    modes, because those are the readings that separate printings.
    -> (tokens, events): events = [(kind, R index, seg index, R word, OCR word)]."""
    _, idx, _ = reference()
    literal = {idx[n] for n in VARIANT_POINTS.values()} | {idx[510]}
    sims = {}
    for k, (op, i, j) in enumerate(ops):
        if op == "M":
            sims[k] = _sim(norm(R[i]), norm(seg[j]))
    run = [1] * len(ops)
    for k in range(1, len(ops)):
        if ops[k][0] == ops[k - 1][0] and ops[k][0] in "ID":
            run[k] = run[k - 1] + 1
    for k in range(len(ops) - 2, -1, -1):
        if ops[k][0] == ops[k + 1][0] and ops[k][0] in "ID":
            run[k] = max(run[k], run[k + 1])
    def garbled(k):
        return 0 <= k < len(ops) and ops[k][0] == "M" and sims.get(k, 1.0) < 0.6
    out, ev = [], []
    for k, (op, i, j) in enumerate(ops):
        lit = i in literal or (op == "G" and i + 1 in literal)
        if op == "M":
            r, o = norm(R[i]), norm(seg[j])
            sim = sims[k]
            if r == o:
                out.append(R[i])
            elif lit and j > 0 and i > 0 and _sim(norm(seg[j - 1]) + o, norm(R[i - 1])) >= 0.6 and len(r) <= 2 < len(o):
                ev.append(("variant_point_delete", i, j, R[i], ""))   # 'offi tute new': the token is the tail
                                                                        # of the previous word; R[i] is absent
            elif lit and (o in KNOWN_ALTERNATIVES.get(r, ()) or r[:1] != o[:1] and sim >= 0.5):
                out.append(seg[j])                       # a recognisable other reading
                ev.append(("variant_point_word", i, j, R[i], seg[j]))
            elif lit:
                out.append(R[i])                         # garbled beyond reading: not evidence either way
                ev.append(("variant_point_unreadable", i, j, R[i], seg[j]))
            elif sim < 0.6:
                out.append(seg[j] if mode == "literal" else R[i])
                ev.append(("candidate_word", i, j, R[i], seg[j]))
            else:
                out.append(R[i])
                ev.append(("ocr_garble" if r[:1] == o[:1] else "ocr_garble_initial", i, j, R[i], seg[j]))
        elif op == "S":
            if lit:
                out += [seg[j], seg[j + 1]]
                ev.append(("variant_point_split", i, j, R[i], seg[j] + " " + seg[j + 1]))
            else:
                out.append(R[i])
                ev.append(("ocr_split", i, j, R[i], seg[j] + " " + seg[j + 1]))
        elif op == "G":
            if lit and norm(seg[j]) in (norm(R[i]), norm(R[i + 1])):
                out.append(seg[j])                       # one of the two words is simply absent
                ev.append(("variant_point_delete", i, j, R[i] + " " + R[i + 1], seg[j]))
            elif lit and norm(seg[j]) == norm(R[i]) + norm(R[i + 1]):
                out.append(seg[j])                       # e.g. 'meantime' printed as one word
                ev.append(("variant_point_merge", i, j, R[i] + " " + R[i + 1], seg[j]))
            elif lit:
                out += [R[i], R[i + 1]]
                ev.append(("variant_point_unreadable", i, j, R[i] + " " + R[i + 1], seg[j]))
            else:
                out += [R[i], R[i + 1]]
                ev.append(("ocr_merge", i, j, R[i] + " " + R[i + 1], seg[j]))
        elif op == "I":
            w = norm(seg[j])
            if lit:
                out.append(seg[j])
                ev.append(("variant_point_insert", i, j, "", seg[j]))
            elif ((_FURNITURE.match(w or "1") and w not in ("a", "i")) or not in_lex(w) or run[k] >= 2
                  or (len(w) <= 2 and w not in ("a", "i", "o", "to", "of", "in", "on", "by", "or", "be", "he", "it", "is", "as", "at", "an", "we", "us", "no", "so", "do", "my", "me", "up"))
                  or garbled(k - 1) or garbled(k + 1)):
                ev.append(("ocr_insert", i, j, "", seg[j]))
            else:
                if mode == "literal":
                    out.append(seg[j])
                ev.append(("candidate_insert", i, j, "", seg[j]))
        elif op == "D":
            if lit and not (garbled(k - 1) or garbled(k + 1) or run[k] >= 2):
                ev.append(("variant_point_delete", i, j, R[i], ""))   # cleanly missing: a real reading
            elif lit:
                out.append(R[i])
                ev.append(("variant_point_unreadable", i, j, R[i], ""))
            elif run[k] >= 2 or garbled(k - 1) or garbled(k + 1):
                out.append(R[i])
                ev.append(("ocr_delete", i, j, R[i], ""))
            else:
                if mode != "literal":
                    out.append(R[i])
                ev.append(("candidate_delete", i, j, R[i], ""))
    return out, ev


def beale_index(n: int) -> int:
    """0-based index, in a printing counted exactly like R, of Beale's word n (his slips included);
    beyond 'honor' the count simply runs on."""
    _, idx, _ = reference()
    return idx[n] if n in idx else idx[LAST_N] + (n - LAST_N)


def _decode_b2(C):
    b2 = S.load_ciphers()["B2"]
    dec = []
    for x in b2:
        k = beale_index(x)
        dec.append(CONVENTIONS[x] if x in CONVENTIONS else (first_letter(C[k]) if k < len(C) else "?"))
    dec = "".join(dec)
    return dec, sum(p == q for p, q in zip(dec, B2_PLAIN))


def b2_control(tokens: list, start: int = None, end: int = None):
    """Decode B2 at Beale's numbering counted on one printing's Declaration.
    right_literal: candidate variants kept (strict); right_repaired: candidates treated as OCR.
    Verdict: 'pass' (strict >= 759), 'pass if the candidate events are OCR' (only repaired >= 759; the
    events listed are what a page image would settle), 'fail' (even repaired < 759: the volume does not
    print Beale's text in full, or a named variant point differs). -> dict."""
    R, idx, amb = reference()
    if start is None:
        loc = locate_doi(tokens)
        if loc is None:
            return {"error": "Declaration not found", "right": None, "pass": False, "verdict": "no Declaration"}
        start, end = loc
    seg = tokens[start:(end if end else start + len(R) + 300)]
    if len(seg) < 0.85 * len(R):
        return {"start": start, "end": end, "right": None, "right_repaired": None, "pass": False, "coverage": None,
                "verdict": f"fail: the Declaration found is too short ({len(seg)} words; extract or truncated scan)"}
    try:
        _, ops = align(R, seg)
    except ValueError:
        return {"start": start, "end": end, "right": None, "right_repaired": None, "pass": False, "coverage": None,
                "verdict": "fail: alignment impossible (text diverges from the Declaration)"}
    C, ev = corrected_doi(R, seg, ops, "literal")
    Cr, _ = corrected_doi(R, seg, ops, "repaired")
    dec, right = _decode_b2(C)
    decr, rightr = _decode_b2(Cr)
    b2 = S.load_ciphers()["B2"]
    misses = [(i, int(b2[i]), B2_PLAIN[i], dec[i]) for i in range(len(b2)) if dec[i] != B2_PLAIN[i]]
    kinds = {}
    for e in ev:
        kinds[e[0]] = kinds.get(e[0], 0) + 1
    inv = {v: k for k, v in idx.items()}
    cand = [dict(kind=e[0], n=inv.get(e[1]), r=e[1], R=e[3], ocr=e[4], context=" ".join(seg[max(0, e[2] - 4):e[2] + 5]))
            for e in ev if e[0].startswith(("candidate", "variant_point"))]
    variants = {}
    for lab, nv in VARIANT_POINTS.items():
        r = idx[nv]
        near = [e for e in ev if e[0].startswith("variant_point") and abs(e[1] - r) <= 1 and norm(e[3]) != norm(e[4])]
        hit = [e for e in near if e[0] != "variant_point_unreadable"]
        variants[lab] = ("differs: " + "; ".join(f"{e[3]!r}->{e[4]!r}" for e in hit) if hit else
                         "unreadable (OCR): " + "; ".join(f"{e[3]!r}->{e[4]!r}" for e in near) if near else "as Beale")
    vp_bad = any(v.startswith("differs") for v in variants.values())
    aligned = sum(1 for op, i, j in ops if op in "SG" or (op == "M" and _sim(norm(R[i]), norm(seg[j])) >= 0.6)) + \
        sum(1 for op, i, j in ops if op == "G")
    coverage = aligned / len(R)
    verdict = ("pass" if right >= PASS_RIGHT else
               "fail: a named variant point differs" if vp_bad else
               "fail: the volume does not print the full text (coverage %.2f)" % coverage if coverage < 0.9 else
               "pass if the candidate events are OCR" if rightr >= PASS_RIGHT else
               "fail: not Beale's text in full")
    n_ocr = kinds.get("ocr_split", 0) + kinds.get("ocr_merge", 0)
    return {"start": start, "end": end, "n": len(b2), "right": right, "right_repaired": rightr, "coverage": round(coverage, 3),
            "pass": right >= PASS_RIGHT, "verdict": verdict,
            "n_misses": len(misses), "misses": misses[:40], "events": kinds,
            "ocr_split_merge_per_1000": round(1000 * n_ocr / len(R), 2),
            "ocr_word_loss_per_1000": round(1000 * (kinds.get("ocr_delete", 0) + kinds.get("ocr_insert", 0)) / len(R), 2),
            "candidate_events": cand[:80], "n_candidates": sum(1 for c in cand if c["kind"].startswith("candidate")),
            "variants": variants, "corrected_len": len(C), "decode_head": dec[:80]}


# ---------------------------------------------------------------------------------- the streams
def initials(tokens: list) -> np.ndarray:
    s = "".join((norm(w)[:1] or "x") for w in tokens)
    return np.frombuffer(s.encode("ascii"), np.uint8).astype(np.int64) - 97


def continuation_stream(tokens: list, start: int, end: int, n_max: int):
    """H1: Beale's numbering on the corrected Declaration, then counting on from the token after
    'honor' (n = 1313 is the next word: usually the first signer or a heading). -> initials, n-1 indexed."""
    R, _, _ = reference()
    seg = tokens[start:end]
    _, ops = align(R, seg)
    C, _ = corrected_doi(R, seg, ops, "repaired")
    stream = C[: beale_index(LAST_N) + 1] + list(tokens[end:])
    W = initials(stream)
    out = np.full(n_max, -1, np.int64)
    for n in range(1, n_max + 1):
        k = beale_index(n)
        if k < len(W):
            out[n - 1] = W[k]
    return out


def above_range_decode(stream: np.ndarray, c=None):
    """H1 for B1: the letters its numbers above 1312 name in the continuation."""
    c = S.load_ciphers()["B1"] if c is None else c
    hi = [(i, x) for i, x in enumerate(c) if x > LAST_N]
    return [(i, int(x), chr(97 + int(stream[x - 1])) if 0 <= x - 1 < len(stream) and stream[x - 1] >= 0 else "?")
            for i, x in hi]


# --------------------------------------------------------------------------------------- search
def targets():
    C = S.load_ciphers()
    return {"B3": np.asarray(C["B3"], np.int64), "B1_part2": np.asarray(C["B1"][B1_PART2_FROM:], np.int64)}


def gain_threshold(target: str, K: int, alpha: float = 0.01):
    """Family-wise refinement-gain threshold for K refined candidates (drift_refine null tail)."""
    from beale.drift_refine import CAL_PATH, tail_threshold
    cal = json.loads(Path(CAL_PATH).read_text())
    tm = cal["null"]["targets"][target]["tail_zconst_ge_3.5"]
    return float(tail_threshold(tm, K, alpha))


def scan_stream(W: np.ndarray, label: str, top_k: int = 50, pen: float = 30.0, tgs: dict = None):
    """H2 on one volume: sliding start for each target, then refine the top_k starts.
    -> rows with z (sliding), z_ref and gain at the best starts."""
    from beale.drift_refine import Cipher, refine_batch, summarise, text_stats
    W = np.asarray(W, np.int64)
    W = np.where(W < 0, 23, W)              # unknown -> 'x'
    rows = []
    for t, c in (tgs or targets()).items():
        if len(W) < int(c.max()) + 200:
            rows.append({"volume": label, "target": t, "skipped": "volume shorter than max number"})
            continue
        sc, mu, sd = text_stats(W, c)
        top = np.argsort(sc)[::-1][:top_k] if top_k else np.arange(len(sc))   # top_k=None: every start
        cp = Cipher(c)
        out, profs = refine_batch(W, cp, top, pen=pen)
        best = None
        for k, s in enumerate(top):
            r = summarise(W, cp, int(s), out[k], profs[k], pen, mu, sd)
            r["z_slide"] = float((sc[s] - mu) / sd)
            if best is None or r["gain"] > best["gain"]:
                best = r
        rows.append({"volume": label, "target": t, "n_starts": int(len(sc)),
                     "z_slide_max": float((sc.max() - mu) / sd), "start_slide": int(np.argmax(sc)) + 1,
                     "best_gain": round(best["gain"], 3), "best_gain_start": best["start"],
                     "best_gain_z_ref": round(best["z_ref"], 3), "decode": best["decode"][:120]})
    return rows


def scan_volume(W: np.ndarray, top_k: int = 2000, pen: float = 30.0, tgs: dict = None, keep: int = 5):
    """Phase 2 H2 scan of one volume, vectorized: sliding z for every start, refinement of the top_k
    sliding starts, gains computed from refine_batch's raw totals; summarize() only for the best `keep`.
    -> {target: {...}}."""
    from beale.drift_refine import Cipher, refine_batch, summarise, text_stats
    W = np.where(np.asarray(W, np.int64) < 0, 23, np.asarray(W, np.int64))
    res = {}
    for t, c in (tgs or targets()).items():
        if len(W) < int(c.max()) + 200:
            res[t] = {"skipped": "volume shorter than the largest number"}
            continue
        sc, mu, sd = text_stats(W, c)
        z = (sc - mu) / (sd + 1e-12)
        top = np.argsort(sc)[::-1][:top_k]
        cp = Cipher(c)
        out, profs = refine_batch(W, cp, top, pen=pen)
        nq = cp.nq
        zr = ((out[:, 0] - pen * out[:, 1]) / nq - mu) / sd
        zc = (out[:, 5] / nq - mu) / sd
        gain = zr - zc
        order = np.argsort(gain)[::-1][:keep]
        best = []
        for k in order:
            r = summarise(W, cp, int(top[k]), out[k], profs[k], pen, mu, sd)
            r["z_slide"] = round(float(z[top[k]]), 3)
            best.append({k2: (round(v, 3) if isinstance(v, float) else v) for k2, v in r.items()})
        res[t] = {"n_starts": int(len(sc)), "z_slide_max": round(float(z.max()), 3), "start_slide_max": int(np.argmax(z)) + 1,
                  "n_refined": int(len(top)), "gain_max": round(float(gain.max()), 3), "best": best}
    return res


def phase2_scan(top_k: int = 2000, only=None, null_seed=None):
    """H2 for every downloaded printing (Beale's hyphen convention, long s undone), plus H1 letters for
    printings whose control passes or passes if its candidate events are OCR. null_seed: scan shuffled
    ciphers instead (the empirical null). Writes data/derived/doi_printings/scan[_null]/<pid>.json."""
    d = OUT_DIR / ("scan" if null_seed is None else f"scan_null{null_seed}")
    d.mkdir(parents=True, exist_ok=True)
    tg = targets()
    if null_seed is not None:
        rng = np.random.default_rng(null_seed)
        tg = {t: rng.permutation(c) for t, c in tg.items()}
    for e, f in downloaded():
        pid = e["printing_id"]
        if (only and pid not in only) or (d / f"{pid}.json").exists():
            continue
        t0 = time.time()
        toks, _ = load_printing(f)
        res = {"printing_id": pid, "ia_id": e["ia_id"], "n_tokens": len(toks),
               "scan": scan_volume(initials(toks), top_k=top_k, tgs=tg)}
        cf = OUT_DIR / "control" / f"{pid}.json"
        if null_seed is None and cf.exists():
            ctl = json.loads(cf.read_text())
            if ctl.get("start") is not None and ctl.get("end") and ctl["verdict"].startswith("pass"):
                st = continuation_stream(toks, ctl["start"], ctl["end"], 3000)
                res["H1_B1_above_1312"] = above_range_decode(st)
        res["secs"] = round(time.time() - t0, 1)
        (d / f"{pid}.json").write_text(json.dumps(res, indent=1, default=str))
        s3, s1 = res["scan"].get("B3", {}), res["scan"].get("B1_part2", {})
        print(pid, len(toks), "B3", s3.get("z_slide_max"), s3.get("gain_max"), "B1p2", s1.get("z_slide_max"), s1.get("gain_max"),
              res.get("H1_B1_above_1312", ""), res["secs"], flush=True)


def review_controls():
    """Second pass over the control results: which candidate events are probably OCR and which are
    probably the printing's own text. A count-changing candidate (one word missing or extra) before
    Beale's word 1005 (the last number B2 uses) is 'clean' when the OCR words on both sides match R
    exactly (so nothing else is garbled there) and an inserted word is a lower-case lexicon word; a clean
    one is a probable text variant. A substitution is 'clean' likewise, and it matters only if B2 uses
    that number. Verdicts:
      class A  strict pass (>= 759 with every candidate kept);
      class B  passes once the non-clean (OCR-context) candidates are repaired, no clean count change;
      class C  a clean count change or a clean substitution at a number B2 uses: probably a different
               text, to be settled by the page image (listed);
      fail     coverage < 0.9, a named variant point differs, or no Declaration.
    Writes data/derived/doi_printings/control_review.json."""
    R, idx, _ = reference()
    b2 = set(S.load_ciphers()["B2"])
    last = max(x for x in b2 if x not in CONVENTIONS)       # the last word whose count B2 tests
    inv = {v: k for k, v in idx.items()}
    eq = lambda a, b: bool(a) and bool(b) and _sim(norm(a), norm(b)) >= 0.8  # noqa: E731
    out = []
    for f in sorted((OUT_DIR / "control").glob("*.json")):
        r = json.loads(f.read_text())
        v = r.get("verdict") or ""
        row = {"printing_id": r.get("printing_id"), "right": r.get("right"), "right_repaired": r.get("right_repaired"),
               "coverage": r.get("coverage"), "control_verdict": v, "clean": []}
        if v.startswith("pass") and not v.startswith("pass if"):
            row["class"] = "A"
        elif not v.startswith("pass"):
            row["class"] = "fail"
        else:
            for c in r.get("candidate_events", []):
                if not c["kind"].startswith("candidate"):
                    continue
                n = inv.get(c["r"]) if c["kind"] != "candidate_insert" else inv.get(c["r"], None)
                ri = c["r"]
                t = c["context"].split()
                if c["kind"] == "candidate_delete":
                    ok = len(t) >= 5 and 1 <= ri < len(R) - 1 and eq(t[3], R[ri - 1]) and eq(t[4], R[ri + 1])
                    if ok and len(t) >= 6 and ri >= 2:
                        ok = eq(t[2], R[ri - 2]) and eq(t[5], R[ri + 2])
                    matters = (n or 9999) <= last
                elif c["kind"] == "candidate_insert":
                    w = c["ocr"]
                    ok = (len(t) >= 6 and 1 <= ri < len(R) and eq(t[3], R[ri - 1]) and eq(t[5], R[ri])
                          and w == w.lower() and in_lex(norm(w)))
                    n = inv.get(ri)
                    matters = (n or 9999) <= last
                else:
                    ok = len(t) >= 6 and 1 <= ri < len(R) - 1 and eq(t[3], R[ri - 1]) and eq(t[5], R[ri + 1]) and in_lex(norm(c["ocr"]))
                    matters = n in b2 and norm(c["ocr"])[:1] != norm(c["R"])[:1]
                if ok and matters:
                    row["clean"].append({k: c[k] for k in ("kind", "n", "R", "ocr", "context")})
            row["class"] = "C" if row["clean"] else "B"
        out.append(row)
    (OUT_DIR / "control_review.json").write_text(json.dumps(out, indent=1, default=str))
    from collections import Counter
    print(Counter(x["class"] for x in out))
    for x in out:
        if x["class"] == "C":
            print(x["printing_id"], x["right"], [(c["kind"], c["n"], c["R"], c["ocr"]) for c in x["clean"]][:4])
    return out


def phase2_h1():
    """H1 letters (B1's numbers above 1312 read on past 'honor') for every class A or B printing, with the
    Declaration located on the current token stream; written into scan/<pid>.json."""
    rev = {x["printing_id"]: x for x in json.loads((OUT_DIR / "control_review.json").read_text())}
    for e, f in downloaded():
        pid = e["printing_id"]
        if rev.get(pid, {}).get("class") not in ("A", "B"):
            continue
        ctl = json.loads((OUT_DIR / "control" / f"{pid}.json").read_text())
        toks, _ = load_printing(f)
        st = continuation_stream(toks, ctl["start"], ctl["end"] or ctl["start"] + 1325, 3000)
        sf = OUT_DIR / "scan" / f"{pid}.json"
        d = json.loads(sf.read_text())
        d["H1_B1_above_1312"] = above_range_decode(st)
        d["H1_following_tokens"] = len(toks) - (ctl["end"] or ctl["start"] + 1325)
        sf.write_text(json.dumps(d, indent=1, default=str))
        print(pid, "".join(x[2] for x in d["H1_B1_above_1312"]), d["H1_following_tokens"], flush=True)


def phase2_h010_h210(min_coverage=0.9):
    """H010: what each located printing has at Beale's numbers 805-820 and 995-1015 (his count, slips
    included) and at the same plain counts; any word there that begins with or contains 'y' or 'x'.
    H210: B2's fit under the pamphlet's own printed Declaration (its markers, hyphen convention, the
    conventions 811 -> y and 1005 -> x) against its fit under each period printing counted Beale's way.
    Writes data/derived/doi_printings/h010_h210.json."""
    from beale import doi as DOI
    R, idx, _ = reference()
    b2 = S.load_ciphers()["B2"]
    pam = {}
    for v in ("printed_back_hyph2", "printed_fwd_hyph2", "sequential_hyph2"):
        num = DOI.numbering(v)
        dec = "".join(CONVENTIONS[n] if n in CONVENTIONS else (DOI.first_letter(num[n]) if n in num else "?") for n in b2)
        pam[v] = sum(a == b for a, b in zip(dec, B2_PLAIN))
    letters, _ = S.load_doi()
    pam["pamphlet_text_best_numbering"] = sum(a == b for a, b in zip("".join("i" if n == 95 else letters.get(n, "?") for n in b2), B2_PLAIN))
    rows = []
    for e, f in downloaded():
        cf = OUT_DIR / "control" / f"{e['printing_id']}.json"
        if not cf.exists():
            continue
        ctl = json.loads(cf.read_text())
        if not ctl.get("coverage") or ctl["coverage"] < min_coverage:
            continue
        toks, _ = load_printing(f)
        seg = toks[ctl["start"]:ctl["end"] or ctl["start"] + len(R) + 300]
        amap, ops = align(R, seg)
        C, _ = corrected_doi(R, seg, ops, "literal")
        j129 = amap.get(idx[129])                      # the pamphlet's 'when' (M8.18 / Wassmer lead)
        w129 = " ".join(seg[j129:j129 + 2]) if j129 is not None else None
        at = lambda k: C[k] if 0 <= k < len(C) else None  # noqa: E731
        beale = {n: at(beale_index(n)) for n in list(range(805, 821)) + list(range(995, 1016))}
        plain = {n: at(n - 1) for n in (811, 1005)}
        xy = {n: w for n, w in beale.items() if w and ("x" in norm(w) or norm(w).startswith("y"))}
        rows.append({"printing_id": e["printing_id"], "verdict": ctl["verdict"], "right": ctl["right"],
                     "right_repaired": ctl["right_repaired"], "coverage": ctl["coverage"],
                     "beale_807": beale.get(807), "beale_811": beale.get(811), "beale_813": beale.get(813), "beale_1005": beale.get(1005),
                     "plain_811": plain[811], "plain_1005": plain[1005], "x_or_y_words_near": xy,
                     "reading_129": w129, "reading_129_is_when": bool(w129) and norm(w129.split()[0]) == "when"})
    out = {"pamphlet": pam, "printings": rows}
    (OUT_DIR / "h010_h210.json").write_text(json.dumps(out, indent=1, default=str))
    print(pam)
    for r in rows:
        print(r["printing_id"], r["verdict"][:30], r["right"], r["beale_811"], r["beale_813"], r["beale_1005"], r["plain_811"], r["plain_1005"], r["x_or_y_words_near"], r["reading_129"])
    return out


def phase2_power(pids, trials=2, top_k=2000, k_family=None, seed=86):
    """Planted keys in the real volumes: a B3- or B1-part-2-shaped cipher keyed (Beale's slip rate) on
    the volume's own text after its Declaration, then word-boundary noise at the volume's MEASURED OCR
    rate (splits + merges + lost/inserted words per 1,000 on its own Declaration, from the control) added
    to the key region, then the same scan_volume. Found = a refined start within 50 words of the truth
    with gain >= the family threshold, or sliding z >= 7 within 12 words.
    Writes data/derived/doi_printings/power.json."""
    from beale.drift_refine import DOI_SLIP_RATE, encode, number_weights, slipped_numbering
    rng = np.random.default_rng(seed)
    T = targets()
    k_family = k_family or {t: top_k * len(downloaded()) for t in T}
    thr = {t: gain_threshold(t, k_family[t]) for t in T}
    rows = []
    for e, f in downloaded():
        if e["printing_id"] not in pids:
            continue
        ctl = json.loads((OUT_DIR / "control" / f"{e['printing_id']}.json").read_text())
        ev = ctl.get("events", {})
        rate = sum(ev.get(k, 0) for k in ("ocr_split", "ocr_merge", "ocr_delete", "ocr_insert")) / len(reference()[0])
        toks, _ = load_printing(f)
        lo = (ctl.get("end") or ctl.get("start") or 0) + 10
        for t, c in T.items():
            nmax = int(c.max())
            for trial in range(trials):
                span = nmax + 4000
                if len(toks) - lo < span + 1000:
                    continue
                p0 = int(rng.integers(lo, len(toks) - span))
                key = toks[p0:p0 + span]
                far = [norm(w) for w in toks[:max(1, lo - 1000)]] or [norm(w) for w in toks[p0 + span:]]
                letters = "".join(far)
                a = int(rng.integers(0, max(1, len(letters) - len(c) - 1)))
                plain = np.frombuffer(letters[a:a + len(c)].encode(), np.uint8).astype(np.int64) - 97
                nums, words, _ = slipped_numbering(nmax, DOI_SLIP_RATE, rng)
                cipher = encode(plain, initials(key), nums, words, number_weights(c, nmax), rng)
                for lab, r in (("measured", rate), ("clean", 0.0)):
                    noisy = simulate_ocr(key, rng, split=r / 2, merge=r / 2, garble=0.0) if r > 0 else key
                    W = initials(toks[:p0] + noisy + toks[p0 + span:])
                    res = scan_volume(W, top_k=top_k, tgs={t: cipher})[t]
                    truth = p0 + 1
                    near = [b for b in res["best"] if abs(b["start"] - truth) <= 50]
                    found_ref = any(b["gain"] >= thr[t] for b in near)
                    found_sl = abs(res["start_slide_max"] - truth) <= 12 and res["z_slide_max"] >= 7.0
                    rows.append({"printing_id": e["printing_id"], "target": t, "trial": trial, "noise": lab,
                                 "rate_per_word": round(r, 4), "found": bool(found_ref or found_sl),
                                 "found_refine": bool(found_ref), "found_slide": bool(found_sl),
                                 "best_gain_near": max([b["gain"] for b in near], default=None), "gain_max": res["gain_max"]})
                    print(rows[-1], flush=True)
    summ = {}
    for t in T:
        for lab in ("clean", "measured"):
            rs = [r for r in rows if r["target"] == t and r["noise"] == lab]
            summ[f"{t}_{lab}"] = {"n": len(rs), "found": sum(r["found"] for r in rs)}
    out = {"thresholds": thr, "k_family": k_family, "top_k": top_k, "summary": summ, "rows": rows}
    (OUT_DIR / "power.json").write_text(json.dumps(out, indent=1, default=str))
    print(summ)
    return out


# ----------------------------------------------------------------------------- OCR simulation
def simulate_ocr(tokens: list, rng, split=0.004, merge=0.004, garble=0.03, long_s=0.0, drop=0.0):
    """Word-boundary and letter noise of the kind page OCR makes. Splits and merges change the
    word count (the dangerous part); garbles only change letters (initials sometimes)."""
    out = []
    i = 0
    while i < len(tokens):
        w = tokens[i]
        u = rng.random()
        if u < drop:
            i += 1
            continue
        if long_s and w[:1] in "sS" and len(w) > 2 and rng.random() < long_s:
            w = "f" + w[1:]                 # long s read as f: the initial changes, count does not
        if u < drop + split and len(w) >= 4:
            k = int(rng.integers(1, len(w) - 1))
            out += [w[:k], w[k:]]
        elif u < drop + split + merge and i + 1 < len(tokens):
            out.append(w + tokens[i + 1])
            i += 1
        else:
            if rng.random() < garble and len(w) > 1:
                k = int(rng.integers(0, len(w)))
                w = w[:k] + chr(97 + int(rng.integers(0, 26))) + w[k + 1:]
            out.append(w)
        i += 1
    return out


def planted_control(host_tokens: list, rng, target="B3", ocr=None, rate=None, top_k=50):
    """Plant a B3-shaped cipher keyed (Beale's slips) on host text placed after a noisy R, then run
    scan_stream. -> (planted start, rows). ocr: kwargs for simulate_ocr applied to the whole volume."""
    from beale.drift_refine import DOI_SLIP_RATE, encode, number_weights, slipped_numbering
    R, _, _ = reference()
    c = targets()[target]
    nmax = int(c.max())
    rate = DOI_SLIP_RATE if rate is None else rate
    front = host_tokens[:3000]
    key = host_tokens[3000:3000 + nmax + 4000]
    plain_src = [norm(w) for w in host_tokens[20000:]]
    letters = "".join(plain_src)[: len(c) * 3]
    a = int(rng.integers(0, max(1, len(letters) - len(c))))
    plain = np.frombuffer(letters[a:a + len(c)].encode(), np.uint8).astype(np.int64) - 97
    nums, words, _ = slipped_numbering(nmax, rate, rng)
    Wkey = initials(key)
    cipher = encode(plain, Wkey, nums, words, number_weights(c, nmax), rng)
    pre = front + list(R)
    if ocr:                                  # noise before the key moves its start; noise inside
        pre = simulate_ocr(pre, rng, **ocr)  # the key shifts later numbers (the hard part)
        key = simulate_ocr(key, rng, **ocr)
    vol = pre + key
    true_start = len(pre) + 1
    W = initials(vol)
    rows = scan_stream(W, "planted", top_k=top_k, tgs={target: cipher})
    thr = gain_threshold(target, top_k)
    for r in rows:
        r["true_start"] = true_start
        r["found_slide"] = bool(abs(r["start_slide"] - true_start) <= 12 and r["z_slide_max"] >= 7.0)
        r["found_refine"] = bool(abs(r["best_gain_start"] - true_start) <= 42 and r["best_gain"] >= thr)
        r["gain_threshold_K"] = round(thr, 3)
    return true_start, rows, cipher


def true_start_check(host_tokens: list, rng, trials=8, target="B3", ocr=None, blocks=(10, 5)):
    """Is a planted key in OCR-noisy text lost by the refinement or by the shortlist? Refine at the
    true start and at the top-50 sliding starts more than 50 words from it."""
    from beale.drift_refine import (Cipher, DOI_SLIP_RATE, encode, number_weights, refine_batch,
                                    slipped_numbering, summarise, text_stats)
    ocr = ocr or dict(split=0.003, merge=0.003, garble=0.03)
    R, _, _ = reference()
    c = targets()[target]
    nmax = int(c.max())
    out = {b: [] for b in blocks}
    for t in range(trials):
        key = host_tokens[3000 + t * 7000: 3000 + t * 7000 + nmax + 4000]
        letters = "".join(norm(w) for w in host_tokens[60000 + t * 900: 61000 + t * 900])
        plain = np.frombuffer(letters[:len(c)].encode(), np.uint8).astype(np.int64) - 97
        nums, words, _ = slipped_numbering(nmax, DOI_SLIP_RATE, rng)
        cipher = encode(plain, initials(key), nums, words, number_weights(c, nmax), rng)
        pre = simulate_ocr(host_tokens[:3000] + list(R), rng, **ocr)
        W = initials(pre + simulate_ocr(key, rng, **ocr))
        ts = len(pre)
        sc, mu, sd = text_stats(W, cipher)
        starts = np.concatenate([[ts], np.argsort(sc)[::-1][:50]])
        for b in blocks:
            cp = Cipher(cipher, block=b)
            o, profs = refine_batch(W, cp, starts, pen=30.0)
            g = [summarise(W, cp, int(s), o[k], profs[k], 30.0, mu, sd)["gain"] for k, s in enumerate(starts)]
            far = [g[k] for k, s in enumerate(starts) if abs(int(s) - ts) > 50]
            out[b].append([round(float(g[0]), 2), round(float(max(far)), 2)])
    return out


# ---------------------------------------------------------------------------- phase 2 loaders
def load_djvu_pages(path: Path) -> list:
    """IA _djvu.txt: one string per page (form-feed separated)."""
    return Path(path).read_text(errors="ignore").split("\f")


_FOLIO = re.compile(r"^\s*[\[(]?\s*(\d{1,4}|[ivxlcdm]{1,7})\s*[\])]?\s*$", re.I)
_SIG = re.compile(r"^\s*[A-Z]{1,3}\s*\d?\s*$")


def clean_pages(pages: list, heads: int = 1) -> str:
    """Strip page furniture and rejoin end-of-line hyphenation. Running heads: the first `heads`
    non-empty lines of a page are dropped when they recur (case-folded, digits removed) on >= 3
    pages; folios and signature marks on the first or last line are dropped; a catchword (last
    line = one word equal to the next page's first word) is dropped."""
    lines_by_page = [[ln for ln in p.splitlines() if ln.strip()] for p in pages]
    key = lambda s: re.sub(r"[\d\W_]+", " ", s.lower()).strip()  # noqa: E731
    from collections import Counter
    cnt = Counter(key(ls[0]) for ls in lines_by_page if ls)
    out = []
    for pi, ls in enumerate(lines_by_page):
        ls = list(ls)
        for _ in range(heads):
            if ls and (cnt[key(ls[0])] >= 3 or _FOLIO.match(ls[0])):
                ls = ls[1:]
        while ls and (_FOLIO.match(ls[-1]) or _SIG.match(ls[-1])):
            ls = ls[:-1]
        if ls and pi + 1 < len(lines_by_page) and lines_by_page[pi + 1]:
            nxt = lines_by_page[pi + 1]
            nxt_first = nxt[1] if len(nxt) > 1 and cnt[key(nxt[0])] >= 3 else nxt[0]
            last = ls[-1].split()
            if len(last) == 1 and norm(last[0]) and norm(last[0]) == norm(nxt_first.split()[0]):
                ls = ls[:-1]
        out.append("\n".join(ls))
    text = "\n".join(out)
    return re.sub(r"(\w)[-¬]\s*\n\s*(\w)", r"\1\2", text)   # end-of-line hyphenation


# ------------------------------------------------------------------------- phase 2: OCR cleaning
LEX_PATH = OUT_DIR / "lexicon.txt"


@lru_cache(maxsize=1)
def lexicon() -> frozenset:
    """Word forms seen at least twice in the local period corpus (data/corpus), plus the system word list
    (/usr/share/dict/words) and its simple plurals; lower-case letters. Used only to tell OCR junk from
    words and to undo long s at word starts."""
    if LEX_PATH.exists():
        return frozenset(LEX_PATH.read_text().split())
    from collections import Counter
    cnt = Counter()
    for d in (ROOT / "data/corpus/gutenberg", ROOT / "data/corpus/keys"):
        for f in sorted(d.glob("*.txt")):
            cnt.update(norm(w) for w in words_beale(f.read_text(errors="ignore")))
    lex = {w for w, c in cnt.items() if c >= 2 and w}
    sysdict = Path("/usr/share/dict/words")            # system word list, if present (plain text, read only)
    if sysdict.exists():
        extra = {norm(w) for w in sysdict.read_text(errors="ignore").split() if len(norm(w)) >= 5}
        lex |= extra | {w + "s" for w in extra}          # long words and their plurals only: short obscure
                                                          # dictionary words ('lek') would let OCR junk pass
    lex = sorted(lex)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    LEX_PATH.write_text("\n".join(lex))
    return frozenset(lex)


def in_lex(w: str) -> bool:
    L = lexicon()
    return w in L or w.replace("f", "s") in L


_HEAD = re.compile(r"^\s*\d{0,4}\s*[A-Z][A-Z .,;:'’&-]{2,48}[.,]?\s*\d{0,4}\s*$")


def clean_ocr_text(text: str):
    """Line-level cleaning of an Internet Archive _djvu.txt (no page markers in these files).
    Drops, in order:
      running heads  - short all-capitals lines with or without a folio ('220 HISTORY OF THE', 'LATE WAR. 219'),
                       and any short line that recurs >= 4 times (letters only, case-folded);
      junk lines     - <= 4 tokens of which fewer than half are lexicon words of >= 2 letters (marginal
                       quote marks, bleed-through from the facing page: 'allcan lek', 'tn 2 sy');
      catchwords     - a one-word line whose word begins the next kept line;
    then joins end-of-line hyphenation across the removed lines ('dif-' ... 'folve').
    -> (text, counts of dropped lines by kind)."""
    from collections import Counter
    lines = text.replace("\f", "\n").splitlines()
    key = lambda s: re.sub(r"[^a-z]+", " ", s.lower()).strip()  # noqa: E731
    short = Counter(key(ln) for ln in lines if 0 < len(ln.split()) <= 6)
    kept, drop = [], Counter()
    for ln in lines:
        s = ln.strip()
        if not s:
            kept.append("")
            continue
        toks = s.split()
        k = key(s)
        allcaps = s.upper() == s and sum(ch.isalpha() for ch in s) >= 3
        recurring = (len(toks) >= 2 or any(ch.isdigit() for ch in s)) and len(toks) <= 6 and short[k] >= 4 and len(k) >= 4 \
            and not s.rstrip().endswith((";", ",", ".", ":"))
        if (len(toks) <= 7 and allcaps and _HEAD.match(s) and len(k) >= 3) or recurring:
            drop["running_head"] += 1
            continue
        if len(toks) <= 4:
            ws = [norm(t) for t in toks]
            good = sum(1 for w in ws if len(w) >= 2 and in_lex(w)) + sum(1 for w in ws if w in ("a", "i", "o"))
            para_end = bool(re.search(r"[A-Za-z\u017f]{3,}[.;:,!?]['\u201d\u2019\"]?$", s))   # last word of a paragraph
            if good < max(1, len(toks) / 2) and not (len(toks) == 1 and toks[0].endswith("-")) and not para_end:
                drop["junk"] += 1
                continue
        kept.append(s)
    nonblank = [i for i, s in enumerate(kept) if s]
    for a, b in zip(nonblank, nonblank[1:]):
        t = kept[a].split()
        if len(t) == 1 and norm(t[0]) and norm(kept[b].split()[0]) == norm(t[0]) and not t[0].endswith("-"):
            kept[a] = ""
            drop["catchword"] += 1
    out = "\n".join(kept)
    out = re.sub(r"(\w)[-¬][ \t]*\n\s*(\w)", r"\1\2", out)   # \s* spans blank lines; no nested quantifier
    return out, dict(drop)


def fix_long_s(tokens: list) -> list:
    """Word-initial OCR 'f' that stands for a long s ('fuch' -> 'such'), only where the f-form is not a
    word and the s-form is. Changes initials, never the count."""
    L = lexicon()
    out = []
    for w in tokens:
        n = norm(w)
        if n[:1] == "f" and n not in L and ("s" + n[1:]) in L:
            w = ("S" if w[:1] == "F" else "s") + w[1:]
        out.append(w)
    return out


def load_printing(path: Path):
    """Downloaded _djvu.txt -> (Beale-counted tokens with long s undone, cleaning counts). Read as data."""
    raw = Path(path).read_text(errors="ignore")
    text, drops = clean_ocr_text(raw)
    return fix_long_s(words_beale(text)), drops


def downloaded():
    """[(entry, path)] for the approved text layers that are on disk and verified."""
    exp = json.loads((RAW_DIR / "expected.json").read_text())
    out = []
    for e in exp:
        if not e["filename"].endswith("_djvu.txt"):
            continue
        f = RAW_DIR / e["tier"] / f"{e['ia_id']}__{e['filename']}"
        if f.exists() and f.stat().st_size == e["size"]:
            out.append((e, f))
    return out


def phase2_control(only=None):
    """Step 3 on every downloaded printing: locate the Declaration, align, decode B2. Writes
    data/derived/doi_printings/control/<printing_id>.json and control_summary.json."""
    d = OUT_DIR / "control"
    d.mkdir(parents=True, exist_ok=True)
    summ = []
    for e, f in downloaded():
        pid = e["printing_id"]
        if only and pid not in only:
            continue
        if not only and (d / f"{pid}.json").exists():
            summ.append(json.loads((d / f"{pid}.json").read_text()) | {"cached": True})
            continue
        toks, drops = load_printing(f)
        r = b2_control(toks)
        r.update({"printing_id": pid, "tier": e["tier"], "ia_id": e["ia_id"], "n_tokens": len(toks), "cleaning": drops})
        (d / f"{pid}.json").write_text(json.dumps(r, indent=1, default=str))
        row = {k: r.get(k) for k in ("printing_id", "tier", "ia_id", "n_tokens", "start", "end", "right", "right_repaired", "coverage",
                                      "verdict", "n_candidates", "ocr_split_merge_per_1000", "ocr_word_loss_per_1000",
                                      "events", "variants", "error")}
        summ.append(row)
        print(pid, e["tier"], r.get("right"), r.get("right_repaired"), r.get("coverage"), r.get("verdict"), r.get("n_candidates"), r.get("start"), r.get("end"), flush=True)
    (OUT_DIR / "control_summary.json").write_text(json.dumps(summ, indent=1, default=str))
    return summ


# ------------------------------------------------------------------------------------ selftest
def selftest(quick=False):
    t0 = time.time()
    rng = np.random.default_rng(86)
    R, idx, amb = reference()
    res = {"reference": {"tokens": len(R), "numbered": len(idx), "ambiguous_n": sorted(amb),
                         "slip_profile": slip_profile()}}
    # 1. R itself: Beale's numbering decodes B2 as doi_beale.json does
    res["R"] = b2_control(list(R), 0, len(R))
    # 2. the pamphlet's own text (inalienable, meantime): the control must see both variants
    pam = [w for w, _ in _split_hyph(json.loads((ROOT / "data/sources/wikisource.json").read_text())["doi_tokens"])]
    res["pamphlet_text"] = b2_control(pam, 0, len(pam))
    # 3. a printing without 'a' in 'institute a new government' (209 of 321 printings)
    noa = [w for i, w in enumerate(R) if i != idx[155]]
    res["no_a_155"] = b2_control(noa, 0, len(noa))
    # 4. R inside OCR noise: furniture before, splits / merges / garbles / long s inside
    host = words_beale((ROOT / "data/corpus/gutenberg/pg1404.txt").read_text(errors="ignore"))
    for lab, kw in (("ocr_mild", dict(split=0.003, merge=0.003, garble=0.03, long_s=0.3)),
                    ("ocr_bad", dict(split=0.01, merge=0.01, garble=0.08, long_s=0.5)),
                    ("ocr_dropped_words", dict(split=0.003, merge=0.003, garble=0.03, drop=0.002))):
        vol = simulate_ocr(host[:2000] + list(R) + host[2000:4000], rng, **kw)
        r = b2_control(vol)
        res[lab] = {k: r.get(k) for k in ("start", "right", "pass", "n_misses", "events", "ocr_split_merge_per_1000",
                                          "variants", "literal_events")}
    # 5. H1 stream: on R + host continuation, B1's numbers above 1312 land in the host
    vol = list(R) + host[:3000]
    st = continuation_stream(vol, 0, len(R), 3000)
    res["H1_B1_above_1312"] = above_range_decode(st)
    # 6. H2 planted keys (clean and OCR-noisy), B3 shape
    trials = 2 if quick else 6
    for lab, ocr in (("planted_clean", None), ("planted_ocr_mild", dict(split=0.003, merge=0.003, garble=0.03))):
        hits = []
        for tg in ("B3", "B1_part2"):
            for _ in range(trials):
                _, rows, _ = planted_control(host, rng, tg, ocr=ocr)
                r = rows[0]
                hits.append({k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items() if k != "decode"})
        res[lab] = hits
    # 7. where the loss is: refinement started AT the true start of an OCR-noisy planted key, vs the
    #    best of the top-50 sliding starts away from it (block 10 and block 5)
    res["true_start_refine"] = true_start_check(host, rng, trials=4 if quick else 8)
    res["gain_thresholds_K60000"] = {t: round(gain_threshold(t, 60_000), 3) for t in ("B3", "B1_part2")}
    res["secs"] = round(time.time() - t0, 1)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "selftest.json").write_text(json.dumps(res, indent=1, default=str))
    for k in ("R", "pamphlet_text", "no_a_155"):
        print(k, res[k]["right"], "/", res[k]["n"], "pass" if res[k]["pass"] else "FAIL", res[k]["variants"])
    for k in ("ocr_mild", "ocr_bad", "ocr_dropped_words"):
        print(k, res[k]["right"], res[k]["pass"], res[k]["events"], res[k]["ocr_split_merge_per_1000"])
    print("H1 B1 >1312:", res["H1_B1_above_1312"])
    for k in ("planted_clean", "planted_ocr_mild"):
        print(k, [(h["target"], h["found_slide"], h["found_refine"], h["z_slide_max"], h["best_gain"]) for h in res[k]])
    print("true-start refinement (gain at truth, best gain elsewhere):", res["true_start_refine"])
    print("secs", res["secs"])
    return res


# ------------------------------------------------------------------------------------ manifest
def manifest_summary(path=MANIFEST):
    """Totals by tier (from the start of `notes`: Required / Step 0 = core, Conditional, Optional, and the
    1826-1885 tier added for ledger row H230: 'Late tier' and 'Optional (late tier)')."""
    rows = list(csv.DictReader(open(path), delimiter="\t"))
    tiers = {}
    for r in rows:
        nt = r["notes"]
        t = ("required" if nt.startswith(("Required", "Step 0")) else "late (1826-1885)" if nt.startswith("Late tier")
             else "late optional" if nt.startswith("Optional (late") else nt.split()[0].rstrip(":.").lower())
        b = int(r["exact_size_bytes"]) if r["exact_size_bytes"].isdigit() else 0
        n, tb = tiers.get(t, (0, 0))
        tiers[t] = (n + 1, tb + b)
    unknown = [r["printing_id"] + ":" + r["filename"] for r in rows if not r["exact_size_bytes"].isdigit()]
    flagged = sorted({r["printing_id"] for r in rows if "SIGN-IN" in r["notes"] or "TERMS" in r["notes"]})
    tot = sum(b for _, b in tiers.values())
    for t, (n, b) in tiers.items():
        print(f"{t:12s} {n:4d} files {b:>15,d} bytes ({b / 1e6:8.1f} MB)")
    print(f"{'all':12s} {len(rows):4d} files {tot:>15,d} bytes ({tot / 1e6:8.1f} MB); unknown size: {unknown}")
    print("flagged (sign-in or restrictive terms):", flagged)
    return {"files": len(rows), "bytes": tot, "tiers": tiers, "unknown_size": unknown, "flagged": flagged}


RAW_DIR = ROOT / "data/raw/doi_printings"
UA = "Mozilla/5.0 (compatible; research-bot)"


def fetch(tiers=("ref", "early", "late"), gap=1.5):
    """Phase 2 download of the APPROVED files only (data/raw/doi_printings/expected.json, built from the
    manifest rows approved on 2026-12-04: Step 0 + Required + Late tier). One file at a time,
    >= `gap` s apart, resumable, size and IA md5 verified. Files are data: nothing in them is executed."""
    import hashlib
    import subprocess
    exp = json.loads((RAW_DIR / "expected.json").read_text())
    log = (RAW_DIR / "fetch.log").open("a")
    for e in exp:
        if e["tier"] not in tiers:
            continue
        d = RAW_DIR / e["tier"]
        d.mkdir(parents=True, exist_ok=True)
        f = d / (f"{e['ia_id']}__{e['filename']}" if e.get("ia_id") else e["filename"])
        ok = f.exists() and f.stat().st_size == e["size"]
        if not ok:
            r = subprocess.run(["curl", "-s", "-L", "--fail", "-C", "-", "--retry", "3", "--max-time", "900", "-A", UA,
                                "-o", str(f), e["url"]], capture_output=True, text=True)
            time.sleep(gap)
            if r.returncode not in (0, 33):
                msg = f"FAIL {e['printing_id']} {e['filename']} curl={r.returncode} {r.stderr.strip()[:200]}"
                print(msg, flush=True)
                log.write(msg + "\n")
                continue
        size = f.stat().st_size if f.exists() else -1
        md5 = hashlib.md5(f.read_bytes()).hexdigest() if f.exists() else None
        good = size == e["size"] and (e.get("md5") is None or md5 == e["md5"])
        msg = f"{'OK  ' if good else 'BAD '} {e['printing_id']} {f.name} size={size} md5={'match' if e.get('md5') and md5 == e['md5'] else ('n/a' if not e.get('md5') else 'MISMATCH')}"
        print(msg, flush=True)
        log.write(msg + "\n")
        log.flush()
        if not good and f.exists():
            f.rename(f.with_suffix(f.suffix + ".bad"))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["selftest", "control", "scan", "manifest", "fetch", "control-all", "scan-all", "null-all", "power", "h010", "review", "h1"])
    ap.add_argument("--top-k", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("path", nargs="?")
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "selftest":
        selftest(a.quick)
    elif a.cmd == "manifest":
        manifest_summary()
    elif a.cmd == "fetch":
        fetch()
    elif a.cmd == "control-all":
        phase2_control(a.path.split(",") if a.path else None)
    elif a.cmd == "scan-all":
        phase2_scan(a.top_k, a.path.split(",") if a.path else None)
    elif a.cmd == "h1":
        phase2_h1()
    elif a.cmd == "review":
        review_controls()
    elif a.cmd == "h010":
        phase2_h010_h210()
    elif a.cmd == "power":
        phase2_power(a.path.split(","), top_k=a.top_k)
    elif a.cmd == "null-all":
        phase2_scan(a.top_k, a.path.split(",") if a.path else None, null_seed=a.seed)
    elif a.cmd == "control":
        toks, _ = load_printing(Path(a.path))
        print(json.dumps(b2_control(toks), indent=1, default=str))
    elif a.cmd == "scan":
        toks, _ = load_printing(Path(a.path))
        print(json.dumps(scan_stream(initials(toks), Path(a.path).name), indent=1))


if __name__ == "__main__":
    main()
