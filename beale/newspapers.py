"""M8.8: an OCR-tolerant book-cipher matcher, calibrated for Virginia newspapers 1815-1825.

Why. A book-cipher number n names word n of the key as the encoder counted it. In newspaper OCR a
true word is sometimes split in two ("Vir ginia"), two words are run together ("ofthe"), a word is
lost, or a noise token appears ("i", "_"). Each such event shifts the OCR word count of everything
after it by +-1, so the exact-count sliding search (m6_keysearch) and the decade-slip refinement
(drift_refine, which allows a few +-1 / +-10 changes at Beale's decade markers) lose the key after the
first few events.

Model. Cipher number n names OCR word  s + n - 1 + D(n),  where D is a step function of the key
position n (not of the cipher order). D changes by +-1 at every OCR split / merge / drop / insertion
(cost `pen` per unit, anywhere), and by +-10 at a decade boundary (Beale's marker slips, cost
`pen_marker`). The decode is scored with quadgrams in cipher order, as everywhere else in the project.

Search (iterated conditional modes with an exact Viterbi step). Quadgram context couples letters far
apart in key order, so no exact DP exists. Starting from the best constant offset, each iteration
  1. fixes the current decode as context and computes, for every occupied key position and every
     offset d in [-R, R], the quadgram score its letter(s) would get there (emission E[k, d]);
  2. finds the best offset profile under the indel / marker-slip costs by Viterbi (an L1 distance
     transform makes each step O(R));
  3. accepts the new profile only if the exact penalized score (total quadgram log10 - costs)
     improves; otherwise stops.
Statistics, as in drift_refine (standardized with the text's own mean / sd of the exact-count sliding
score, so they are on the scan's z scale): z_raw, z_const (best constant offset within +-w), z_ref
(penalized refined score) and gain = z_ref - z_const.

Noise simulator. `ocr_noise` applies per-true-word split / merge / drop / insert events at a total
rate r with a fixed mix, plus garbling of word initials, and returns the OCR word-initial stream and
the true-word -> OCR-token map (ground truth for the injected-key calibration).

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.newspapers null --rate 0.05 --n-issues 400 --n-hf 100
                                    # null of the real targets over OCR-noised non-key issues (~26 min)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.newspapers power --n-trials 40 --n-hf 60
                                    # injected keys vs indel rate (~40 min)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.newspapers b2 --n-trials 10 --n-issues 100 --n-hf 40
                                    # B2's key (the Declaration) buried in an OCR-noised issue (~20 min)
Phase 2 entry point for a real issue: issue_scan(W, OCRCipher(c)) -> rz per strided candidate.
The pre-registered threshold (GPD above q99 of a null, bootstrap upper 95%, alpha = 0.01 over K) and
the parameters (DEFAULTS) are fixed in results/newspapers.md section 3. See results/newspapers.md.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit, prange

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.drift_refine import (Cipher, FLOOR, DOI_SLIP_RATE, _letter, _qv, encode, hf_texts,  # noqa: E402
                                number_weights, slipped_numbering, tail_model, tail_threshold)
from beale.drift_refine import refine_batch as drift_refine_batch  # noqa: E402
from beale.m6_keysearch import LLR, P4, _FOLD, slide_scores, tokenize  # noqa: E402

LLR10 = (LLR * np.log10(2.0)).astype(np.float64)   # per-letter log10 P(English letter) / P(word initial)
from beale.ngram import strip_gutenberg, to_idx  # noqa: E402

RES_JSON = ROOT / "results/newspapers.json"
DER = ROOT / "data/derived/newspapers"

# ------------------------------------------------------------------------------------- parameters
# pen / pen_marker / escale fixed on the pilot (separate seeds) before the power and null runs.
DEFAULTS = {"block": 1, "R": 60, "w": 12, "pen": 8.0, "pen_marker": 30.0, "escale": 0.5, "pen_us": (4.0, 6.0, 9.0, 14.0),
            "max_iter": 30, "band": 8, "stride": 60}

# OCR event mix per event (sums to 1). Splits outnumber run-ons about 2.4 : 1 among word-boundary
# errors (Nguyen et al. 2019, via Lin & Ledolter 2021); drops (blots, folds, garbled-to-non-letters)
# and inserted noise tokens are given roughly equal smaller shares.
EVENT_MIX = {"split": 0.50, "merge": 0.21, "drop": 0.15, "insert": 0.14}
# indel rate r = events per true word; garble g = P(word initial misread), see results/newspapers.md
RATES = (0.0, 0.01, 0.02, 0.03, 0.05, 0.08, 0.12)
GARBLE = 0.09
BRACKET = {"low": (0.02, 0.03), "central": (0.05, 0.09), "high": (0.12, 0.17)}

# noise tokens: mostly thin letters, which is what specks and rules turn into
_JUNK = "iltjfrsaenoucwm"
_JUNK_P = np.array([20, 15, 10, 8, 7, 7, 7, 6, 5, 5, 4, 2, 2, 1, 1], float)
JUNK_IDX = np.array([ord(ch) - 97 for ch in _JUNK], np.int64)
JUNK_CDF = np.cumsum(_JUNK_P / _JUNK_P.sum())
# initial-letter confusions (common OCR substitutions); otherwise a random letter
_CONF = {"a": "oes", "b": "hl", "c": "eo", "d": "cl", "e": "co", "f": "tls", "g": "qy", "h": "bl", "i": "ljt",
         "j": "i", "k": "h", "l": "it", "m": "nr", "n": "ur", "o": "ce", "p": "q", "q": "g", "r": "nt", "s": "af",
         "t": "lfi", "u": "nv", "v": "yw", "w": "v", "x": "k", "y": "vg", "z": "s"}
CONF = np.full((26, 3), -1, np.int64)
for _a, _bs in _CONF.items():
    for _j, _b in enumerate(_bs):
        CONF[ord(_a) - 97, _j] = ord(_b) - 97


# ------------------------------------------------------------------------------------- text -> arrays
def token_arrays(text, split_hyphens=False):
    """v3 tokens -> (initials, letters CSR, offsets). letters holds every token's folded letters
    (non-letters -1) so a split can expose a real interior letter."""
    toks = tokenize(text, split_hyphens)
    s = "".join(toks).lower()
    if not s.isascii():
        s = s.translate(_FOLD)
    b = np.frombuffer(s.encode("ascii", "replace"), np.uint8).astype(np.int64) - 97
    b[(b < 0) | (b > 25)] = -1
    lens = np.fromiter((len(t) for t in toks), np.int64, len(toks))
    off = np.zeros(len(toks) + 1, np.int64)
    np.cumsum(lens, out=off[1:])
    init = b[off[:-1]].copy()
    init[init < 0] = 23  # m6 folds letters with no ASCII base to 'x'
    return init, b, off


@njit(cache=True)
def _draw(cdf):
    u = np.random.random()
    for i in range(cdf.shape[0]):
        if u < cdf[i]:
            return i
    return cdf.shape[0] - 1


@njit(cache=True)
def _garble(x, conf):
    if np.random.random() < 0.7:
        k = 0
        while k < 3 and conf[x, k] >= 0:
            k += 1
        if k > 0:
            return conf[x, np.random.randint(0, k)]
    return np.random.randint(0, 26)


@njit(cache=True)
def _ocr_noise(init, letters, off, lo, hi, p_split, p_merge, p_drop, p_ins, p_garble, junk, junk_cdf, conf,
               seed):
    """Noise words lo..hi-1 (outside: copied clean). -> OCR initials, pos (true word -> OCR index;
    a dropped word maps to the next token's index, the second word of a merge to the merged token)."""
    np.random.seed(seed)
    n = init.shape[0]
    out = np.empty(2 * n + 4, np.int64)
    pos = np.empty(n, np.int64)
    m = 0
    t = 0
    while t < n:
        if t < lo or t >= hi:
            out[m] = init[t]
            pos[t] = m
            m += 1
            t += 1
            continue
        u = np.random.random()
        if u < p_drop:
            pos[t] = m
            t += 1
            continue
        u -= p_drop
        x = init[t]
        if np.random.random() < p_garble:
            x = _garble(x, conf)
        if u < p_merge and t + 1 < n:
            out[m] = x
            pos[t] = m
            pos[t + 1] = m
            m += 1
            t += 2
            continue
        u -= p_merge
        ln = off[t + 1] - off[t]
        if u < p_split and ln >= 2:
            out[m] = x
            pos[t] = m
            m += 1
            k = off[t] + 1 + np.random.randint(0, ln - 1)
            while k < off[t + 1] - 1 and letters[k] < 0:
                k += 1
            y = letters[k]
            out[m] = y if y >= 0 else junk[_draw(junk_cdf)]
            m += 1
            t += 1
            continue
        u -= p_split
        out[m] = x
        pos[t] = m
        m += 1
        if u < p_ins:
            out[m] = junk[_draw(junk_cdf)]
            m += 1
        t += 1
    return out[:m].copy(), pos


def ocr_noise(arrs, rate, garble=GARBLE, seed=0, lo=0, hi=None, mix=EVENT_MIX):
    """Apply OCR noise at `rate` events per true word (mix of split / merge / drop / insert) and
    initial-letter garbling with probability `garble`, to words lo..hi-1 (default: all)."""
    init, letters, off = arrs
    hi = len(init) if hi is None else hi
    p = {k: rate * v for k, v in mix.items()}
    return _ocr_noise(init, letters, off, lo, hi, p["split"], p["merge"], p["drop"], p["insert"], garble,
                      JUNK_IDX, JUNK_CDF, CONF, int(seed) % (2 ** 31))


# ------------------------------------------------------------------------------------- matcher core
@njit(cache=True)
def _cost(dl, cross, pen, pen_m):
    a = abs(dl) * pen
    if cross:
        b = pen_m + abs(dl - 10) * pen
        if b < a:
            a = b
        b = pen_m + abs(dl + 10) * pen
        if b < a:
            a = b
    return a


@njit(cache=True)
def _total(W, base, bpos, prof, L, qv, p4, floor):
    n = base.shape[0]
    for i in range(n):
        L[i] = _letter(W, base[i] + prof[bpos[i]])
    t = 0.0
    for j in range(n - 3):
        qv[j] = _qv(p4, L, j, floor)
        t += qv[j]
    return t


@njit(cache=True)
def _viterbi(E, cross, R, pen, pen_m, newp, V, V1, src, af, BP):
    """Best offset profile (index d - R per occupied block) for emissions E under unit-step cost `pen`
    and decade-crossing +-10 cost `pen_m`; the first offset is free. Result in newp."""
    nbk, S_ = E.shape
    for d in range(S_):
        V[d] = E[0, d]
    for k in range(1, nbk):
        for d in range(S_):
            V1[d] = V[d]
            src[d] = d
        if cross[k]:
            for d in range(S_):
                d2 = d - 10
                if d2 >= 0 and V[d2] - pen_m > V1[d]:
                    V1[d] = V[d2] - pen_m
                    src[d] = d2
                d2 = d + 10
                if d2 < S_ and V[d2] - pen_m > V1[d]:
                    V1[d] = V[d2] - pen_m
                    src[d] = d2
        for d in range(S_):
            af[d] = d
        for d in range(1, S_):
            if V1[d - 1] - pen > V1[d]:
                V1[d] = V1[d - 1] - pen
                af[d] = af[d - 1]
        for d in range(S_ - 2, -1, -1):
            if V1[d + 1] - pen > V1[d]:
                V1[d] = V1[d + 1] - pen
                af[d] = af[d + 1]
        for d in range(S_):
            BP[k, d] = src[af[d]]
            V[d] = V1[d] + E[k, d]
    d = 0
    for x in range(1, S_):
        if V[x] > V[d]:
            d = x
    for k in range(nbk - 1, -1, -1):
        newp[k] = d - R
        if k > 0:
            d = BP[k, d]


@njit(cache=True)
def _prof_cost(prof, cross, pen, pen_m):
    c = 0.0
    for k in range(1, prof.shape[0]):
        c += _cost(prof[k] - prof[k - 1], cross[k], pen, pen_m)
    return c


@njit(cache=True)
def _icm(W, base, p4, floor, bpos, bptr, bidx, cross, R, pen, pen_m, escale, max_iter, band, prof):
    """Iterated conditional modes from profile `prof` (updated in place). With band > 0 each block's
    emissions are computed only within +-band of its current offset (others -inf), so one iteration
    moves a block by at most `band`. -> (total, cost, iterations)."""
    n = base.shape[0]
    nq = n - 3
    nbk = prof.shape[0]
    S_ = 2 * R + 1
    L = np.empty(n, np.int64)
    qv = np.empty(nq)
    tot = _total(W, base, bpos, prof, L, qv, p4, floor)
    cost = _prof_cost(prof, cross, pen, pen_m)
    obj = tot - cost
    E = np.empty((nbk, S_))
    V = np.empty(S_)
    V1 = np.empty(S_)
    src = np.empty(S_, np.int64)
    af = np.empty(S_, np.int64)
    BP = np.empty((nbk, S_), np.int64)
    newp = np.empty(nbk, np.int64)
    L2 = np.empty(n, np.int64)
    qv2 = np.empty(nq)
    it = 0
    for it in range(max_iter):
        for k in range(nbk):
            for d in range(S_):
                o = d - R
                if band > 0 and abs(o - prof[k]) > band:
                    E[k, d] = -1e18
                    continue
                e = 0.0
                for q in range(bptr[k], bptr[k + 1]):
                    i = bidx[q]
                    old = L[i]
                    L[i] = _letter(W, base[i] + o)
                    j0 = i - 3 if i >= 3 else 0
                    j1 = i if i <= nq - 1 else nq - 1
                    for j in range(j0, j1 + 1):
                        e += _qv(p4, L, j, floor)
                    L[i] = old
                E[k, d] = e * escale
        _viterbi(E, cross, R, pen, pen_m, newp, V, V1, src, af, BP)
        t2 = _total(W, base, bpos, newp, L2, qv2, p4, floor)
        c2 = _prof_cost(newp, cross, pen, pen_m)
        if t2 - c2 > obj + 1e-9:
            for k in range(nbk):
                prof[k] = newp[k]
            for i in range(n):
                L[i] = L2[i]
            for j in range(nq):
                qv[j] = qv2[j]
            tot, cost, obj = t2, c2, t2 - c2
        else:
            break
    return tot, cost, it


@njit(cache=True)
def ocr_refine_core(W, c, s, p4, floor, llr, bpos, bptr, bidx, nbk, cross, w, R, pen, pen_m, escale, pen_us,
                    max_iter, band, prof):
    """Refine one start s (0-based word index of number 1); offsets in [-R, R]. Two chains, the better
    penalized score is kept: (a) ICM from the best constant offset within +-w; (b) for each step cost
    pen_u in pen_us, ICM from a context-free Viterbi profile (emission = per-letter log10 P(English) /
    P(word initial)) - this bootstraps keys whose constant-offset decode is mostly wrong.
    -> (total, cost, iterations, raw0, best constant offset, its total); profile in `prof`."""
    n = c.shape[0]
    nq = n - 3
    S_ = 2 * R + 1
    base = np.empty(n, np.int64)
    for i in range(n):
        base[i] = s + c[i] - 1
    L = np.empty(n, np.int64)
    raw0 = 0.0
    best_t = -1e300
    best_o = 0
    for o in range(-w, w + 1):
        t = 0.0
        for i in range(n):
            L[i] = _letter(W, base[i] + o)
        for j in range(nq):
            t += _qv(p4, L, j, floor)
        if o == 0:
            raw0 = t
        if t > best_t:
            best_t = t
            best_o = o
    for b in range(nbk):
        prof[b] = best_o
    tot, cost, it = _icm(W, base, p4, floor, bpos, bptr, bidx, cross, R, pen, pen_m, escale, max_iter, band,
                         prof)
    if pen_us.shape[0] > 0:
        E = np.zeros((nbk, S_))
        for k in range(nbk):
            for d in range(S_):
                e = 0.0
                for q in range(bptr[k], bptr[k + 1]):
                    x = _letter(W, base[bidx[q]] + d - R)
                    e += llr[x] if x >= 0 else -1.0
                E[k, d] = e
        prof2 = np.empty(nbk, np.int64)
        V = np.empty(S_)
        V1 = np.empty(S_)
        src = np.empty(S_, np.int64)
        af = np.empty(S_, np.int64)
        BP = np.empty((nbk, S_), np.int64)
        for ui in range(pen_us.shape[0]):
            pu = pen_us[ui]
            _viterbi(E, cross, R, pu, pu * pen_m / pen, prof2, V, V1, src, af, BP)
            tot2, cost2, it2 = _icm(W, base, p4, floor, bpos, bptr, bidx, cross, R, pen, pen_m, escale, max_iter,
                                    band, prof2)
            if tot2 - cost2 > tot - cost:
                for k in range(nbk):
                    prof[k] = prof2[k]
                tot, cost, it = tot2, cost2, it2 + 1000 * (ui + 1)
    return tot, cost, it, raw0, best_o, best_t


@njit(parallel=True, cache=True)
def ocr_refine_batch_core(W, c, starts, p4, floor, llr, bpos, bptr, bidx, nbk, cross, w, R, pen, pen_m, escale,
                          pen_us, max_iter, band):
    m = starts.shape[0]
    out = np.empty((m, 6))
    profs = np.empty((m, nbk), np.int64)
    for k in prange(m):
        prof = np.zeros(nbk, np.int64)
        tot, cost, it, raw0, b0, bt = ocr_refine_core(W, c, starts[k], p4, floor, llr, bpos, bptr, bidx, nbk, cross,
                                                      w, R, pen, pen_m, escale, pen_us, max_iter, band, prof)
        out[k, 0] = tot
        out[k, 1] = cost
        out[k, 2] = it
        out[k, 3] = raw0
        out[k, 4] = b0
        out[k, 5] = bt
        profs[k] = prof
    return out, profs


@njit(parallel=True, cache=True)
def uni_path_core(W, starts, llr, ucnt, unum, cross, R, pen_u, pen_m):
    """Stage-1 screen: for each start, the best context-free path score max_D sum_k ucnt[k] *
    llr[W[s + unum[k] - 1 + D_k]] - unit-step / marker-slip costs (blocks of one key position)."""
    m = starts.shape[0]
    nbk = unum.shape[0]
    S_ = 2 * R + 1
    out = np.empty(m)
    for j in prange(m):
        s = starts[j]
        V = np.empty(S_)
        V1 = np.empty(S_)
        for d in range(S_):
            x = _letter(W, s + unum[0] - 1 + d - R)
            V[d] = ucnt[0] * (llr[x] if x >= 0 else -1.0)
        for k in range(1, nbk):
            for d in range(S_):
                V1[d] = V[d]
            if cross[k]:
                for d in range(S_):
                    if d >= 10 and V[d - 10] - pen_m > V1[d]:
                        V1[d] = V[d - 10] - pen_m
                    if d + 10 < S_ and V[d + 10] - pen_m > V1[d]:
                        V1[d] = V[d + 10] - pen_m
            for d in range(1, S_):
                if V1[d - 1] - pen_u > V1[d]:
                    V1[d] = V1[d - 1] - pen_u
            for d in range(S_ - 2, -1, -1):
                if V1[d + 1] - pen_u > V1[d]:
                    V1[d] = V1[d + 1] - pen_u
            for d in range(S_):
                x = _letter(W, s + unum[k] - 1 + d - R)
                V[d] = V1[d] + ucnt[k] * (llr[x] if x >= 0 else -1.0)
        b = V[0]
        for d in range(1, S_):
            if V[d] > b:
                b = V[d]
        out[j] = b
    return out


class OCRCipher(Cipher):
    """Cipher with blocks of `block` key positions (1 = every occupied number) and the decade-crossing
    flags used for marker slips."""

    def __init__(self, c, block=1):
        super().__init__(c, block)
        first = self.ublocks * block          # (first number in block) - 1
        dec = first // 10
        self.cross = np.zeros(self.nbk, np.bool_)
        self.cross[1:] = dec[1:] != dec[:-1]
        if block == 1:
            self.unum = (self.ublocks + 1).astype(np.int64)          # the occupied numbers
            self.ucnt = np.diff(self.bptr).astype(np.float64)        # letters per number


def uni_path_scores(W, cp, starts, pen_u=6.0, **kw):
    """Context-free Viterbi path score per start (stage-1 screen; cp must have block = 1)."""
    p = _p(kw)
    return uni_path_core(np.asarray(W, np.int64), np.asarray(starts, np.int64), LLR10, cp.ucnt, cp.unum, cp.cross,
                         int(p["R"]), float(pen_u), float(pen_u) * float(p["pen_marker"]) / float(p["pen"]))


def _p(kw):
    p = dict(DEFAULTS)
    p.update({k: v for k, v in kw.items() if v is not None})
    return p


def ocr_refine_batch(W, cp, starts, **kw):
    """starts: 0-based. -> out[k] = (total, cost, iterations, total at start, best const offset, its total), profiles."""
    p = _p(kw)
    return ocr_refine_batch_core(np.asarray(W, np.int64), cp.c, np.asarray(starts, np.int64), P4, FLOOR, LLR10,
                                 cp.bpos, cp.bptr, cp.bidx, cp.nbk, cp.cross, int(p["w"]), int(p["R"]),
                                 float(p["pen"]), float(p["pen_marker"]), float(p["escale"]), np.asarray(p["pen_us"], np.float64),
                                 int(p["max_iter"]), int(p["band"]))


def stats_rows(out, nq, mu, sd):
    """-> z_raw, z_const, z_ref, gain arrays (penalized total, standardized like the sliding scan)."""
    zf = lambda v: (v / nq - mu) / (sd + 1e-12)  # noqa: E731
    z_ref = zf(out[:, 0] - out[:, 1])
    z_c = zf(out[:, 5])
    return zf(out[:, 3]), z_c, z_ref, z_ref - z_c


def decode_profile(W, cp, s, prof):
    W = np.asarray(W)
    idx = s + cp.c - 1 + np.asarray(prof)[cp.bpos]
    ok = (idx >= 0) & (idx < len(W))
    out = np.full(len(cp.c), -1)
    out[ok] = W[idx[ok]]
    return out


def text_stats(W, c):
    sc = slide_scores(np.asarray(W, np.int64), np.asarray(c, np.int64), P4)
    return sc, float(sc.mean()), float(sc.std())


def scan_text(W, cp, stride=None, sc=None, **kw):
    """Exhaustive strided scan of one text: in every window of `stride` starts the best exact-count
    start is refined (its own +-w constant search, then the free profile). -> dict of arrays."""
    p = _p(kw)
    stride = int(stride or p["stride"])
    W = np.asarray(W, np.int64)
    if sc is None:
        sc = slide_scores(W, cp.c, P4)
    mu, sd = float(sc.mean()), float(sc.std())
    N = len(sc)
    nwin = -(-N // stride)
    pad = np.full(nwin * stride, -1e9)
    pad[:N] = sc
    starts = np.arange(nwin) * stride + pad.reshape(nwin, stride).argmax(1)
    out, profs = ocr_refine_batch(W, cp, starts, **p)
    z_raw, z_c, z_ref, gain = stats_rows(out, cp.nq, mu, sd)
    return {"starts": starts, "out": out, "profs": profs, "z_raw": z_raw, "z_const": z_c, "z_ref": z_ref,
            "gain": gain, "mu": mu, "sd": sd, "n_starts": N}


# ------------------------------------------------------------------------------------- texts
def _targets():
    C = S.load_ciphers()
    return {"B3": np.asarray(C["B3"], np.int64), "B1_part2": np.asarray(C["B1"][206:], np.int64),
            "B2": np.asarray(C["B2"], np.int64)}


TARGETS = ("B3", "B1_part2")


def corpus_bodies(min_words=20_000):
    """Local period texts (data/corpus/{gutenberg,keys}) except the Declaration itself."""
    fs = sorted((ROOT / "data/corpus/gutenberg").glob("*.txt")) + sorted((ROOT / "data/corpus/keys").glob("*.txt"))
    for f in fs:
        if f.name == "pg1.txt":
            continue
        body = strip_gutenberg(f.read_text(errors="ignore"))
        if "mutually pledge" in body or len(body) < 6 * min_words:
            continue
        yield f.stem, body


def hf_bodies(n, shard_index=-3, min_words=20_000):
    yield from hf_texts(n, shard_index=shard_index, min_words=min_words)


def _merge_write(key, val):
    d = json.loads(RES_JSON.read_text()) if RES_JSON.exists() else {}
    d[key] = val
    d["params"] = {**DEFAULTS, "event_mix": EVENT_MIX, "rates": list(RATES), "garble": GARBLE, "bracket": BRACKET}
    RES_JSON.write_text(json.dumps(d, indent=1, default=float))


def _jsonable(x):
    if isinstance(x, dict):
        return {k: _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    if isinstance(x, (np.floating, float)):
        return round(float(x), 4)
    if isinstance(x, (np.integer,)):
        return int(x)
    return x


# ------------------------------------------------------------------------------------- calibration
ISSUE_WORDS = 24_000           # scan unit for calibration: about one 4-page issue (phase 2 uses real issues)
TOKENS_TOTAL = 100_000_000     # planned scan size in OCR tokens (Virginia 1815-25, ~21k pages; see manifest)
KEY_ACC = 0.25                 # a candidate "is the key" if >= 25% of its decode is the plaintext (noise ~6%)
K_LIST = (10_000, 100_000, 1_000_000, 1_700_000, 3_000_000)
ALPHA = 0.01
STATS = ("z_ref", "rz")        # rz = z_ref standardized within its issue (median / MAD of all candidates)


def sub(arrs, lo, hi):
    init, letters, off = arrs
    return init[lo:hi], letters[off[lo]:off[hi]], off[lo:hi + 1] - off[lo]


def cat_arrays(parts):
    init = np.concatenate([p[0] for p in parts])
    letters = np.concatenate([p[1] for p in parts])
    offs, tot = [np.zeros(1, np.int64)], 0
    for p in parts:
        offs.append(p[2][1:] + tot)
        tot += int(p[2][-1])
    return init, letters, np.concatenate(offs)


class Pool:
    """Host / plaintext texts: the local period corpus plus `n_hf` books from one local HF shard."""

    def __init__(self, n_hf=40, hf_shard=-3, min_words=ISSUE_WORDS + 4000):
        self.items = [(nm, b) for nm, b in corpus_bodies(min_words)]
        if n_hf:
            # texts that print the Declaration are left out (they would be genuine B2 keys)
            self.items += [(nm, b) for nm, b in hf_bodies(n_hf, shard_index=hf_shard, min_words=min_words)
                           if "mutually pledge" not in b]
        self._arr, self._let = {}, {}

    def __len__(self):
        return len(self.items)

    def arrays(self, i):
        if i not in self._arr:
            self._arr[i] = token_arrays(self.items[i][1])
        return self._arr[i]

    def letters(self, i):
        if i not in self._let:
            self._let[i] = to_idx(self.items[i][1])
        return self._let[i]

    def issue(self, i, rng, words=ISSUE_WORDS):
        a = self.arrays(i)
        lo = int(rng.integers(0, max(1, len(a[0]) - words)))
        return sub(a, lo, min(len(a[0]), lo + words))


def robust_z(x):
    med = float(np.median(x))
    mad = float(np.median(np.abs(x - med))) * 1.4826 + 1e-9
    return (x - med) / mad


def issue_scan(W, cp, **kw):
    r = scan_text(W, cp, **kw)
    r["rz"] = robust_z(r["z_ref"])
    r["implied"] = r["starts"] + r["profs"][:, 0]
    return r


def _dedupe(r):
    """Starts that converge to the same refined solution count once."""
    key = np.round(r["z_ref"], 6) * 1e7 + r["implied"]
    _, idx = np.unique(key, return_index=True)
    return np.sort(idx)


def null_stats(pool, cps, rate, garble, n_issues, seed, idx=None, **kw):
    """Real targets scanned over OCR-noised issues of non-key texts. -> {target: {stat: array}}."""
    rng = np.random.default_rng(seed)
    idx = list(range(len(pool))) if idx is None else list(idx)
    out = {t: {s: [] for s in STATS + ("z_const",)} for t in cps}
    for j in range(n_issues):
        i = idx[int(rng.integers(len(idx)))]
        iss = pool.issue(i, rng)
        W, _ = ocr_noise(iss, rate, garble, seed=int(rng.integers(2 ** 31)))
        for t, cp in cps.items():
            if len(W) < cp.maxc + 500:
                continue
            r = issue_scan(W, cp, **kw)
            k = _dedupe(r)
            for s in STATS + ("z_const",):
                out[t][s].append(r[s][k])
    return {t: {s: np.concatenate(v) if v else np.zeros(0) for s, v in d.items()} for t, d in out.items()}


def thresholds(null, ks=K_LIST, alpha=ALPHA):
    res = {}
    for s in STATS:
        g = null[s]
        tm = tail_model(g, 0.95)
        res[s] = {"n": int(len(g)), "mean": float(g.mean()), "q99": float(np.quantile(g, .99)),
                  "max": float(g.max()), "tail": tm,
                  "T": {str(K): float(tail_threshold(tm, K, alpha)) for K in ks}}
    return res


def _drift_thresholds():
    p = ROOT / "results/drift_refine_calibration.json"
    d = json.loads(p.read_text()) if p.exists() else {}
    th = {t: d.get("null", {}).get("targets", {}).get(t, {}).get("thresholds", {}).get("K180000_a0.01")
          for t in TARGETS}
    return {t: (v if v is not None else 3.6) for t, v in th.items()}


def key_trial(pool, c, rate, garble, rng, beale_rate=DOI_SLIP_RATE, baselines=True, **kw):
    """Bury a synthetic key shaped like cipher c (its length and number distribution; English plaintext
    from another text; Beale-style numbering slips at beale_rate) in an issue-sized host, apply OCR noise,
    scan the whole issue. -> dict (statistics of the best key candidate, rank, accuracy, baselines)."""
    c = np.asarray(c, np.int64)
    n, nmax = len(c), int(c.max())
    wts = number_weights(c, nmax)
    while True:
        ih, ip = (int(x) for x in rng.choice(len(pool), 2, replace=False))
        if len(pool.arrays(ih)[0]) >= ISSUE_WORDS:
            break
    iss = pool.issue(ih, rng)
    P = pool.letters(ip)
    b = int(rng.integers(0, len(P) - n))
    pl = P[b:b + n]
    nums, words, ev = slipped_numbering(nmax, beale_rate, rng)
    p0 = int(rng.integers(100, len(iss[0]) - int(words.max()) - 100))
    cs = encode(pl, iss[0][p0:], nums, words, wts, rng)
    W, pos = ocr_noise(iss, rate, garble, seed=int(rng.integers(2 ** 31)))
    s_true = int(pos[p0])
    cp = OCRCipher(cs)
    sc = slide_scores(np.asarray(W, np.int64), cp.c, P4)
    r = issue_scan(W, cp, sc=sc, **kw)
    acc = np.array([(decode_profile(W, cp, int(s), pr) == pl).mean() for s, pr in zip(r["starts"], r["profs"])])
    is_key = acc >= KEY_ACC
    row = {"rate": rate, "garble": garble, "n_events_beale": len(ev), "s_true": s_true,
           "acc_exact_true_start": float((W[np.clip(s_true + cs - 1, 0, len(W) - 1)] == pl).mean()),
           "n_key_cands": int(is_key.sum())}
    for s in STATS:
        v = r[s]
        kv = float(v[is_key].max()) if is_key.any() else float("-inf")
        row[f"{s}_key"] = kv
        row[f"{s}_top_is_key"] = bool(is_key[int(np.argmax(v))])
        row[f"{s}_rank"] = int((v[~is_key] > kv).sum()) + 1 if is_key.any() else None
    row["acc_after"] = float(acc[is_key].max()) if is_key.any() else float(acc.max())
    if baselines:
        mu, sd = r["mu"], r["sd"]
        lo = max(0, s_true - 12)
        s0 = lo + int(np.argmax(sc[lo:s_true + 13]))
        row["z_exact_true"] = float((sc[s0] - mu) / sd)
        o, _ = drift_refine_batch(W, Cipher(cs), [s0])
        row["drift_gain"] = float(((o[0, 0] - 30 * o[0, 1]) / cp.nq - mu) / sd - (o[0, 5] / cp.nq - mu) / sd)
    return row


def summarise_power(rows, thr, t=None, drift_thr=None):
    """thr: {stat: {label: threshold}}. Power = share of trials whose best key candidate reaches it."""
    out = {"n": len(rows), "acc_exact_true_start_mean": float(np.mean([r["acc_exact_true_start"] for r in rows])),
           "acc_after_mean": float(np.mean([r["acc_after"] for r in rows])),
           "key_recovered": float(np.mean([r["n_key_cands"] > 0 for r in rows]))}
    for s in STATS:
        kv = np.array([r[f"{s}_key"] for r in rows])
        out[f"{s}_key_median"] = float(np.median(kv))
        out[f"{s}_key_q25"] = float(np.quantile(kv, 0.25))
        out[f"{s}_top_is_key"] = float(np.mean([r[f"{s}_top_is_key"] for r in rows]))
        for lab, T in thr.get(s, {}).items():
            out[f"power_{s}_{lab}"] = float((kv >= T).mean())
    if rows and "z_exact_true" in rows[0]:
        ze = np.array([r["z_exact_true"] for r in rows])
        dg = np.array([r["drift_gain"] for r in rows])
        out["z_exact_true_median"] = float(np.median(ze))
        out["power_exact_scan_z7"] = float((ze >= 7.0).mean())
        if drift_thr is not None:
            out["power_drift_refine_K180k"] = float(((ze >= 7.0) | (dg >= drift_thr)).mean())
    return out


def gpd_pwm(y):
    """Generalized Pareto fit to exceedances y > 0 by probability-weighted moments (Hosking & Wallis
    1987). -> (xi, sigma); xi < 0 is a light (bounded) tail, xi = 0 exponential."""
    y = np.sort(np.asarray(y, float))
    n = len(y)
    a0 = y.mean()
    a1 = float(np.sum((n - np.arange(1, n + 1)) / (n - 1) * y) / n)
    k = a0 / (a0 - 2 * a1) - 2
    sigma = 2 * a0 * a1 / (a0 - 2 * a1)
    return -k, sigma


def tail_fits(g, ks=K_LIST, alpha=ALPHA, qs=(0.95, 0.99, 0.995)):
    """Family-wise thresholds over K candidates from the null sample g: exponential tails above several
    quantiles, and a GPD (PWM) above the 0.99 quantile."""
    g = np.asarray(g, float)
    out = {"n": int(len(g)), "mean": float(g.mean()), "sd": float(g.std()),
           "quantiles": {str(q): float(np.quantile(g, q)) for q in (0.5, 0.9, 0.99, 0.999, 0.9999) if len(g) * (1 - q) >= 5},
           "max": float(g.max())}
    for q in qs:
        tm = tail_model(g, q)
        out[f"exp_q{q}"] = {"u": tm["u"], "beta": tm["beta"],
                            "T": {str(K): float(tail_threshold(tm, K, alpha)) for K in ks}}
    u = float(np.quantile(g, 0.99))
    y = g[g > u] - u
    xi, sig = gpd_pwm(y)
    pu = float((g > u).mean())
    T = {}
    for K in ks:
        p = alpha / K
        T[str(K)] = float(u + (sig / xi) * ((p / pu) ** (-xi) - 1) if abs(xi) > 1e-6 else u + sig * np.log(pu / p))
    out["gpd_q0.99"] = {"u": u, "xi": float(xi), "sigma": float(sig), "T": T}
    return out


def cmd_null(args):
    T = _targets()
    tg = args.targets.split(",")
    cps = {t: OCRCipher(T[t]) for t in tg}
    pool = Pool(n_hf=args.n_hf)
    t0 = time.time()
    res = {"rate": args.rate, "garble": args.garble, "n_issues": args.n_issues, "issue_words": ISSUE_WORDS,
           "n_texts": len(pool), "targets": {}}
    nul = null_stats(pool, cps, args.rate, args.garble, args.n_issues, seed=args.seed)
    DER.mkdir(parents=True, exist_ok=True)
    for t in tg:
        np.savez_compressed(DER / f"null_{t}_r{args.rate:g}.npz", **nul[t])
        res["targets"][t] = {s: tail_fits(nul[t][s]) for s in STATS}
        res["targets"][t]["z_const_max"] = float(nul[t]["z_const"].max())
        print(t, json.dumps(_jsonable({s: {k: v for k, v in res["targets"][t][s].items() if k in ("n", "mean", "sd", "max", "quantiles")}
                                       for s in STATS})), flush=True)
    res["secs"] = round(time.time() - t0, 1)
    res["numba_threads"] = int(os.environ.get("NUMBA_NUM_THREADS", 0)) or None
    _merge_write(f"null_r{args.rate:g}", _jsonable(res))


PLANNED_K = 1_700_000          # = TOKENS_TOTAL / stride 60, per target


def load_thresholds(rate_key="null_r0.05", K=PLANNED_K):
    """{stat: {label: T}} for the planned K from the stored null fits."""
    d = json.loads(RES_JSON.read_text())[rate_key]
    out = {}
    for t, dt in d["targets"].items():
        out[t] = {}
        for s in STATS:
            f = dt[s]
            out[t][s] = {"exp95": f["exp_q0.95"]["T"][str(K)], "exp995": f["exp_q0.995"]["T"][str(K)],
                         "gpd99": f["gpd_q0.99"]["T"][str(K)]}
    return out


def conditions():
    cs = [(f"r{r:g}", r, GARBLE if r > 0 else 0.0, DOI_SLIP_RATE) for r in RATES]
    cs += [(f"bracket_{k}", r, g, DOI_SLIP_RATE) for k, (r, g) in BRACKET.items() if k != "central"]
    cs += [("r0.05_no_beale_slips", 0.05, GARBLE, 0.0)]
    return cs


def cmd_power(args):
    T = _targets()
    thr_all = load_thresholds()
    drift_thr = _drift_thresholds()
    pool = Pool(n_hf=args.n_hf, hf_shard=-4)
    res = {"n_trials": args.n_trials, "issue_words": ISSUE_WORDS, "key_acc": KEY_ACC, "planned_K": PLANNED_K,
           "thresholds": thr_all, "drift_thresholds_K180k": drift_thr, "by_target": {}}
    rows_all = {}
    for t in args.targets.split(","):
        rng = np.random.default_rng(args.seed + (0 if t == "B3" else 1))
        res["by_target"][t] = {}
        for lab, rate, garble, br in conditions():
            t0 = time.time()
            rows = [key_trial(pool, T[t], rate, garble, rng, beale_rate=br) for _ in range(args.n_trials)]
            sm = summarise_power(rows, thr_all[t], t, drift_thr[t])
            sm.update({"rate": rate, "garble": garble, "beale_slip_rate": br, "secs": round(time.time() - t0, 1)})
            res["by_target"][t][lab] = _jsonable(sm)
            rows_all.setdefault(t, {})[lab] = _jsonable(rows)
            (DER / "power_rows.json").write_text(json.dumps(rows_all, default=float))
            print(t, lab, json.dumps(_jsonable({k: v for k, v in sm.items() if k.startswith(("power", "z_ref_key_med", "rz_key_med", "acc", "key_rec"))})), flush=True)
            _merge_write("power", res)


def doi_arrays():
    """B2's key two ways: Beale's own numbering (his letters, incl. 811 = y, 1005 = x) and the plain
    word count of the Wikisource text (Beale's slips then show up as offsets)."""
    d = json.loads((ROOT / "data/derived/doi_beale.json").read_text())
    beale = list(token_arrays(" ".join(e["word"] for e in d["words"])))
    beale[0] = np.array([ord(e["letter"]) - 97 for e in d["words"]], np.int64)
    doi = " ".join(t[0] for t in json.loads((ROOT / "data/sources/wikisource.json").read_text())["doi_tokens"])
    return {"beale_numbering": tuple(beale), "plain_count": token_arrays(doi)}


def cmd_b2(args):
    """Control: B2's key (the Declaration) buried in an issue-sized host, OCR noise over the whole
    issue, full strided scan; B2 must come out on top at its true start, above B2's own null threshold."""
    from beale.b2_plaintext import LETTERS
    pt = np.frombuffer(LETTERS.encode(), np.uint8).astype(np.int64) - 97
    b2 = _targets()["B2"]
    cp = OCRCipher(b2)
    pool = Pool(n_hf=args.n_hf, hf_shard=-3)
    # B2's own null (B2 over non-Declaration issues)
    nul = null_stats(pool, {"B2": cp}, 0.05, GARBLE, args.n_issues, seed=args.seed + 11)["B2"]
    fits = {s: tail_fits(nul[s]) for s in STATS}
    thr = {s: {"exp95": fits[s]["exp_q0.95"]["T"][str(PLANNED_K)], "exp995": fits[s]["exp_q0.995"]["T"][str(PLANNED_K)],
               "gpd99": fits[s]["gpd_q0.99"]["T"][str(PLANNED_K)]} for s in STATS}
    host = token_arrays(strip_gutenberg((ROOT / "data/corpus/gutenberg/pg1404.txt").read_text(errors="ignore")))
    P0, H0 = 8_000, 30_000
    res = {"null_B2": _jsonable(fits), "thresholds": _jsonable(thr), "true_word": P0 + 1, "by_variant": {}}
    b2_rows = {}
    for var, da in doi_arrays().items():
        A = cat_arrays([sub(host, H0, H0 + P0), da, sub(host, H0 + P0, H0 + ISSUE_WORDS)])
        res["by_variant"][var] = {}
        for lab, rate, garble, _ in conditions():
            if lab.endswith("no_beale_slips"):
                continue
            rows = []
            for seed in range(args.n_trials):
                W, pos = ocr_noise(A, rate, garble, seed=1000 * seed + 17)
                s_true = int(pos[P0])
                r = issue_scan(W, cp)
                acc = np.array([(decode_profile(W, cp, int(s), pr) == pt).mean() for s, pr in zip(r["starts"], r["profs"])])
                row = {"acc_exact": float((W[np.clip(s_true + b2 - 1, 0, len(W) - 1)] == pt).mean())}
                for s in STATS:
                    top = int(np.argmax(r[s]))
                    row[f"{s}_top"] = float(r[s][top])
                    row[f"{s}_top_is_B2_at_true_start"] = bool(acc[top] >= KEY_ACC and abs(int(r["implied"][top]) - s_true) <= 3)
                    row[f"{s}_found"] = {lab2: bool(row[f"{s}_top_is_B2_at_true_start"] and r[s][top] >= T2)
                                         for lab2, T2 in thr[s].items()}
                    row[f"acc_top_{s}"] = float(acc[top])
                rows.append(row)
            sm = {"rate": rate, "garble": garble, "n": len(rows),
                  "acc_exact_true_start_mean": float(np.mean([x["acc_exact"] for x in rows]))}
            for s in STATS:
                sm[f"{s}_top_median"] = float(np.median([x[f"{s}_top"] for x in rows]))
                sm[f"{s}_top_is_B2_at_true_start"] = float(np.mean([x[f"{s}_top_is_B2_at_true_start"] for x in rows]))
                sm[f"acc_after_mean_{s}"] = float(np.mean([x[f"acc_top_{s}"] for x in rows]))
                for lab2 in thr[s]:
                    sm[f"found_{s}_{lab2}"] = float(np.mean([x[f"{s}_found"][lab2] for x in rows]))
            res["by_variant"][var][lab] = _jsonable(sm)
            b2_rows.setdefault(var, {})[lab] = _jsonable(rows)
            (DER / "b2_rows.json").write_text(json.dumps(b2_rows, default=float))
            np.savez_compressed(DER / "null_B2_r0.05.npz", **nul)
            print("B2", var, lab, json.dumps(_jsonable(sm)), flush=True)
            _merge_write("b2_control", res)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("--targets", default="B3,B1_part2")
    ap.add_argument("--rate", type=float, default=0.05)
    ap.add_argument("--garble", type=float, default=GARBLE)
    ap.add_argument("--n-issues", type=int, default=400)
    ap.add_argument("--n-hf", type=int, default=100)
    ap.add_argument("--n-trials", type=int, default=40)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args(argv)
    {"null": cmd_null, "power": cmd_power, "b2": cmd_b2}[args.cmd](args)


if __name__ == "__main__":
    main()
