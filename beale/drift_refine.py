"""Miscount-tolerant refinement of key-text candidates (Beale-style numbering slips).

Model. Beale numbered his key text by writing a number every 10 words, and sometimes slipped: an
interval of 11 or 9 words, a marker written twice or skipped (see data/derived/doi_beale.json).
For a cipher number n, the word actually meant is

    t(n) = start + n - 1 + D(b(n)),     b(n) = (n - 1) // 10   (the interval after marker 10*b)

where D is piecewise constant over decades with few change points. A change point is a "slip";
its step d costs cost(d) = the least number of unit slips (+-1 = a word missed / counted twice,
+-10 = a marker duplicated / skipped) that compose d, e.g. cost(1) = cost(10) = 1, cost(9) = 2.
D at the first decade the cipher uses is free within +-window (the start is uncertain anyway).

Objective (penalized): sum of quadgram log10-probs of the decode  -  pen * sum of slip costs.
Search: best-improvement local search with exact rescoring. A move adds delta (+-1, +-2, +-9,
+-10, +-11) to D on a run of consecutive occupied decades: a suffix (= insert a slip), a prefix
(= move the start and insert a compensating slip) or a segment of <= max_seg decades (= a slip and
its correction, or a change point moved). Every move's exact score change is computed
incrementally (only the quadgrams touching the re-decoded letters), so a sweep of all moves costs
O(n_quadgrams * max_seg * n_steps) lookups. Numba; refine_batch runs many starts in parallel.

Statistics per candidate (standardized like the sliding search, with the text's mean / sd of
m6_keysearch.slide_scores over all starts): z_raw (plain decode at the given start), z_const (best
constant offset within +-window), z_ref (penalized refined score) and gain = z_ref - z_const, the
part due to slips. gain is what is calibrated against the null (results/drift_refine_calibration.json).

    .venv/bin/python -m beale.drift_refine calibrate [b2] [null] [synth] [--snapshot COPY] [--quick]
    .venv/bin/python -m beale.drift_refine candidates --snapshot COPY [--k 300] [--limit N]
                                   [--targets B3,B1_part2] [--part i/n] [--out PATH]

See results/drift_refine.md.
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
from beale.m6_keysearch import P4, slide_scores, tokenize, word_initials  # noqa: E402
from beale.ngram import strip_gutenberg  # noqa: E402

BLOCK = 10
FLOOR = float(P4.min())
DEFAULTS = {"window": 12, "pen": 30.0, "max_seg": 8, "max_iter": 40, "slack": 30}
MOVE_STEPS = np.array([1, -1, 10, -10, 2, -2, 9, -9, 11, -11], np.int64)


# ------------------------------------------------------------------------------------- numba core
@njit(cache=True)
def slip_cost(d):
    """Least number of unit slips (+-1, +-10) summing to d."""
    if d == 0:
        return 0
    best = 1 << 30
    for a in range(-6, 7):
        v = abs(a) + abs(d - 10 * a)
        if v < best:
            best = v
    return best


@njit(cache=True)
def _qv(p4, L, j, floor):
    a, b, c, d = L[j], L[j + 1], L[j + 2], L[j + 3]
    if a < 0 or b < 0 or c < 0 or d < 0:
        return floor
    return p4[((a * 26 + b) * 26 + c) * 26 + d]


@njit(cache=True)
def _letter(W, pos):
    if pos < 0 or pos >= W.shape[0]:
        return -1
    return W[pos]


@njit(cache=True)
def _prof_cost(prof):
    t = 0
    for b in range(1, prof.shape[0]):
        t += slip_cost(prof[b] - prof[b - 1])
    return t


@njit(cache=True)
def _apply_block(W, base, bptr, bidx, b, off, L, qv, n, p4, floor):
    """Re-decode the letters of occupied block b at offset `off`; update quadgram values in place.
    Returns the change in total."""
    for q in range(bptr[b], bptr[b + 1]):
        i = bidx[q]
        L[i] = _letter(W, base[i] + off)
    dt = 0.0
    for q in range(bptr[b], bptr[b + 1]):
        i = bidx[q]
        j0 = i - 3 if i >= 3 else 0
        j1 = i if i <= n - 4 else n - 4
        for j in range(j0, j1 + 1):
            v = _qv(p4, L, j, floor)
            dt += v - qv[j]
            qv[j] = v
    return dt


@njit(cache=True)
def _decode(W, base, bpos, prof, L):
    for i in range(base.shape[0]):
        L[i] = _letter(W, base[i] + prof[bpos[i]])


@njit(cache=True)
def refine_core(W, c, s, p4, floor, bpos, bptr, bidx, nbk, w, R, pen, steps, max_seg, max_iter, prof):
    """Penalized local search from the best constant offset in [-w, w] (or from `prof` if
    prof[0] > -10**8). Offsets stay within [-R, R]. Returns (total, cost, n_iter, raw0, best0,
    best_t) and leaves the final profile in `prof` (offset per occupied block).
    raw0 = total at offset 0 (the given start); best0, best_t = offset and total of the best
    constant profile in the window."""
    n = c.shape[0]
    nq = n - 3
    base = np.empty(n, np.int64)
    for i in range(n):
        base[i] = s + c[i] - 1
    L = np.empty(n, np.int64)
    qv = np.empty(nq)
    # best constant offset
    raw0 = 0.0
    best_t = -1e300
    best_o = 0
    for o in range(-w, w + 1):
        for i in range(n):
            L[i] = _letter(W, base[i] + o)
        t = 0.0
        for j in range(nq):
            t += _qv(p4, L, j, floor)
        if o == 0:
            raw0 = t
        if t > best_t:
            best_t = t
            best_o = o
    if prof[0] < -10 ** 8:
        for b in range(nbk):
            prof[b] = best_o
    _decode(W, base, bpos, prof, L)
    tot = 0.0
    for j in range(nq):
        qv[j] = _qv(p4, L, j, floor)
        tot += qv[j]
    cost = _prof_cost(prof)
    L2 = np.empty(n, np.int64)
    qv2 = np.empty(nq)
    it = 0
    for it in range(max_iter):
        bg = 1e-9
        mb1, mb2, md = -1, -1, 0
        for si in range(steps.shape[0]):
            dl = steps[si]
            # suffixes [b1, nbk), b1 = nbk-1 .. 0  (b1 = 0: global shift, no cost change)
            L2[:] = L
            qv2[:] = qv
            t2 = tot
            lo, hi = 1 << 30, -(1 << 30)
            for b1 in range(nbk - 1, -1, -1):
                o = prof[b1] + dl
                lo = min(lo, o)
                hi = max(hi, o)
                t2 += _apply_block(W, base, bptr, bidx, b1, o, L2, qv2, n, p4, floor)
                if lo < -R or hi > R:
                    break
                if b1 == 0:
                    if abs(o) > w:
                        continue
                    dc = 0
                else:
                    db = prof[b1] - prof[b1 - 1]
                    dc = slip_cost(db + dl) - slip_cost(db)
                g = (t2 - tot) - pen * dc
                if g > bg:
                    bg, mb1, mb2, md = g, b1, nbk, dl
            # prefixes [0, b2), b2 = 1 .. nbk-1 (moves the start, adds a slip at b2)
            if abs(prof[0] + dl) <= w:
                L2[:] = L
                qv2[:] = qv
                t2 = tot
                lo, hi = 1 << 30, -(1 << 30)
                for b2 in range(1, nbk):
                    o = prof[b2 - 1] + dl
                    lo = min(lo, o)
                    hi = max(hi, o)
                    t2 += _apply_block(W, base, bptr, bidx, b2 - 1, o, L2, qv2, n, p4, floor)
                    if lo < -R or hi > R:
                        break
                    db = prof[b2] - prof[b2 - 1]
                    dc = slip_cost(db - dl) - slip_cost(db)
                    g = (t2 - tot) - pen * dc
                    if g > bg:
                        bg, mb1, mb2, md = g, 0, b2, dl
            # inner segments [b1, b2), 1 <= b1 < b2 <= nbk-1, length <= max_seg
            for b1 in range(1, nbk - 1):
                t2 = tot
                db1 = prof[b1] - prof[b1 - 1]
                dc1 = slip_cost(db1 + dl) - slip_cost(db1)
                lo, hi = 1 << 30, -(1 << 30)
                top = min(nbk - 1, b1 + max_seg)
                last = b1
                for b2 in range(b1 + 1, top + 1):
                    o = prof[b2 - 1] + dl
                    lo = min(lo, o)
                    hi = max(hi, o)
                    t2 += _apply_block(W, base, bptr, bidx, b2 - 1, o, L, qv, n, p4, floor)
                    last = b2
                    if lo < -R or hi > R:
                        break
                    db2 = prof[b2] - prof[b2 - 1]
                    dc = dc1 + slip_cost(db2 - dl) - slip_cost(db2)
                    g = (t2 - tot) - pen * dc
                    if g > bg:
                        bg, mb1, mb2, md = g, b1, b2, dl
                # restore L, qv for blocks b1 .. last-1
                for b in range(b1, last):
                    _apply_block(W, base, bptr, bidx, b, prof[b], L, qv, n, p4, floor)
        if mb1 < 0:
            break
        for b in range(mb1, mb2):
            prof[b] += md
        _decode(W, base, bpos, prof, L)
        tot = 0.0
        for j in range(nq):
            qv[j] = _qv(p4, L, j, floor)
            tot += qv[j]
        cost = _prof_cost(prof)
    return tot, cost, it, raw0, best_o, best_t


@njit(parallel=True, cache=True)
def refine_batch_core(W, c, starts, p4, floor, bpos, bptr, bidx, nbk, w, R, pen, steps, max_seg, max_iter):
    m = starts.shape[0]
    out = np.empty((m, 6))
    profs = np.empty((m, nbk), np.int64)
    for k in prange(m):
        prof = np.full(nbk, -10 ** 9, np.int64)
        tot, cost, it, raw0, b0, bt = refine_core(W, c, starts[k], p4, floor, bpos, bptr, bidx, nbk, w, R,
                                                  pen, steps, max_seg, max_iter, prof)
        out[k, 0] = tot
        out[k, 1] = cost
        out[k, 2] = it
        out[k, 3] = raw0
        out[k, 4] = b0
        out[k, 5] = bt
        profs[k] = prof
    return out, profs


# ------------------------------------------------------------------------------------- python API
class Cipher:
    """Block structure of a cipher (occupied decades) for the refinement."""

    def __init__(self, c, block=BLOCK):
        self.c = np.asarray(c, np.int64)
        blk = (self.c - 1) // block
        self.ublocks = np.unique(blk)                        # occupied decades, ascending
        self.bpos = np.searchsorted(self.ublocks, blk).astype(np.int64)
        order = np.argsort(self.bpos, kind="stable")
        self.bidx = order.astype(np.int64)
        self.bptr = np.zeros(len(self.ublocks) + 1, np.int64)
        np.cumsum(np.bincount(self.bpos, minlength=len(self.ublocks)), out=self.bptr[1:])
        self.nbk = len(self.ublocks)
        self.nq = len(self.c) - 3
        self.maxc = int(self.c.max())
        self.block = block


def _params(kw):
    p = dict(DEFAULTS)
    p.update({k: v for k, v in kw.items() if v is not None})
    p["R"] = p["window"] + p["slack"]
    return p


def refine_batch(W, cipher, starts, **kw):
    """starts: 0-based word index of number 1 (s = start_1based - 1). -> (out, profiles); out[k] =
    (total, slip cost, iterations, total at the given start, best constant offset, its total)."""
    p = _params(kw)
    cp = cipher if isinstance(cipher, Cipher) else Cipher(cipher)
    starts = np.asarray(starts, np.int64)
    return refine_batch_core(np.asarray(W, np.int64), cp.c, starts, P4, FLOOR, cp.bpos, cp.bptr, cp.bidx,
                             cp.nbk, int(p["window"]), int(p["R"]), float(p["pen"]), MOVE_STEPS,
                             int(p["max_seg"]), int(p["max_iter"]))


def profile_changes(cp, prof):
    """[(decade_start_number, offset)] at the first decade and wherever the offset changes."""
    out = []
    for b in range(cp.nbk):
        if b == 0 or prof[b] != prof[b - 1]:
            out.append([int(cp.ublocks[b] * cp.block + 1), int(prof[b])])
    return out


def decode(W, cp, s, prof):
    W = np.asarray(W)
    idx = s + cp.c - 1 + np.asarray(prof)[cp.bpos]
    ok = (idx >= 0) & (idx < len(W))
    out = np.full(len(cp.c), ord("?") - 97)
    out[ok] = W[idx[ok]]
    return "".join(chr(97 + int(x)) if x >= 0 else "?" for x in out)


def refine(W, c, start, text_mean=None, text_sd=None, **kw):
    """Refine one candidate. start is 1-based (word number of cipher number 1), as in the scan.
    -> dict: penalized score, z (if text stats given), raw scores, slips, profile, decode."""
    cp = c if isinstance(c, Cipher) else Cipher(c)
    out, profs = refine_batch(W, cp, [start - 1], **kw)
    p = _params(kw)
    return summarise(W, cp, start - 1, out[0], profs[0], p["pen"], text_mean, text_sd)


def summarise(W, cp, s, row, prof, pen, text_mean=None, text_sd=None):
    """z_raw: plain decode at the given start; z_const: best constant offset within the window;
    z_ref: penalized refined score; gain = z_ref - z_const (the part due to slips: the statistic
    that is calibrated against the null)."""
    tot, cost, it, raw0, b0, bt = row
    nq = cp.nq
    r = {"start": int(s + 1), "pen_mean": (tot - pen * cost) / nq, "mean": tot / nq, "raw_mean": raw0 / nq,
         "const_mean": bt / nq, "slips": int(cost),
         "n_changes": int(sum(1 for b in range(1, cp.nbk) if prof[b] != prof[b - 1])),
         "best_const_offset": int(b0), "iters": int(it), "profile": profile_changes(cp, prof),
         "decode": decode(W, cp, s, prof)}
    if text_mean is not None:
        zf = lambda v: (v - text_mean) / (text_sd + 1e-12)  # noqa: E731
        r["z_raw"], r["z_const"], r["z_ref"] = zf(r["raw_mean"]), zf(r["const_mean"]), zf(r["pen_mean"])
        r["gain"] = r["z_ref"] - r["z_const"]
    return r


def text_stats(W, c):
    sc = slide_scores(np.asarray(W, np.int64), np.asarray(c, np.int64), P4)
    return sc, float(sc.mean()), float(sc.std())


def hyphen_map(text):
    """For the hyphen-as-one-word count W: index in W -> index in the hyphen-split count Wh."""
    toks = tokenize(text)
    extra = np.fromiter((t.count("-") for t in toks), np.int64, len(toks))
    return np.arange(len(toks)) + np.concatenate([[0], np.cumsum(extra)[:-1]])


# ------------------------------------------------------------------------------------- simulation
# Beale's slips in the DoI (data/derived/doi_beale.json, "irregular_intervals"), 81 marker intervals
# up to 810: three intervals of 11 words (+1), one of 9 (-1), one marker written twice (+10).
DOI_SLIP_RATE = 5 / 81
SLIP_MIX = {"+1": 0.6, "-1": 0.2, "+10": 0.15, "-10": 0.05}


def slipped_numbering(n_max, rate, rng, mix=SLIP_MIX):
    """Simulate numbering a text Beale's way: a marker every 10 counted words; each interval slips
    with probability `rate`: 11 words (a word missed, +1), 9 words (a word counted twice, -1), the
    marker written twice (+10: the interval's numbers name two runs of 10 words) or a marker skipped
    (-10: ten numbers never assigned). -> (numbers, true word offsets from the key start, events)."""
    kinds = list(mix)
    pk = np.array([mix[k] for k in kinds], float)
    pk /= pk.sum()
    nums, words, events = [], [], []
    t, k = 0, 0
    while 10 * k < n_max:
        base = 10 * k
        ev = kinds[rng.choice(len(kinds), p=pk)] if rng.random() < rate else None
        if ev is None:
            nums += range(base + 1, base + 11)
            words += range(t, t + 10)
            t += 10
        elif ev == "+1":
            u = int(rng.integers(0, 10))      # word t+u is missed
            nums += range(base + 1, base + 11)
            words += list(range(t, t + u)) + list(range(t + u + 1, t + 11))
            t += 11
        elif ev == "-1":
            u = int(rng.integers(0, 9))       # word t+u is counted twice
            nums += range(base + 1, base + 11)
            words += list(range(t, t + u + 1)) + list(range(t + u, t + 9))
            t += 9
        elif ev == "+10":
            nums += list(range(base + 1, base + 11)) * 2
            words += range(t, t + 20)
            t += 20
        else:  # "-10"
            k += 1
            nums += range(base + 11, base + 21)
            words += range(t, t + 10)
            t += 10
        if ev:
            events.append([base, ev])
        k += 1
    nums, words = np.array(nums, np.int64), np.array(words, np.int64)
    keep = nums <= n_max
    return nums[keep], words[keep], events


def number_weights(target, n_max, bin_=25):
    """Relative frequency with which a target cipher uses numbers near n (bins of 25), smoothed."""
    h = np.bincount((np.asarray(target) - 1) // bin_, minlength=n_max // bin_ + 1).astype(float)
    return h + 0.1 * h.mean()


def encode(plain_idx, Wkey, nums, words, weights, rng, bin_=25):
    """Pick for each plaintext letter one number whose (true) word starts with it, weighted like the
    target cipher's number distribution; letters with no such word get a random number."""
    init = Wkey[words]
    w_all = weights[np.minimum((nums - 1) // bin_, len(weights) - 1)]
    out = np.empty(len(plain_idx), np.int64)
    by = {}
    for L in range(26):
        m = np.nonzero(init == L)[0]
        by[L] = (m, w_all[m] / w_all[m].sum()) if len(m) else None
    for i, L in enumerate(plain_idx):
        e = by[int(L)]
        j = rng.choice(len(nums)) if e is None else rng.choice(e[0], p=e[1])
        out[i] = nums[j]
    return out


# ------------------------------------------------------------------------------------- calibration
CAL_PATH = ROOT / "results/drift_refine_calibration.json"
CAND_PATH = ROOT / "results/drift_refine_candidates.json"
TARGET_NAMES = ("B3", "B1_part2")
NULL_TOP = 20          # top raw starts per null text that are refined
MIN_WORDS = 20_000     # null / host texts shorter than this are skipped (few starts: "top" is not top)
K_LIST = (300, 3_000, 30_000, 180_000, 1_200_000)
COMPACT_BELOW = 1.5    # runs of > 5000 candidates store decode / profile only for gain >= this
ALPHAS = (0.01, 0.05)


def targets():
    C = S.load_ciphers()
    return {"B3": np.asarray(C["B3"], np.int64), "B1_part2": np.asarray(C["B1"][206:], np.int64),
            "B2": np.asarray(C["B2"], np.int64)}


def corpus_files():
    fs = sorted((ROOT / "data/corpus/gutenberg").glob("*.txt")) + sorted((ROOT / "data/corpus/keys").glob("*.txt"))
    return [f for f in fs if f.name != "pg1.txt"]  # pg1 = the Declaration itself


def corpus_texts():
    for f in corpus_files():
        yield f.stem, strip_gutenberg(f.read_text(errors="ignore"))


def hf_texts(n_books, shard_index=-1, source="manu", min_words=MIN_WORDS):
    """n_books texts (>= min_words) from one local Hugging Face shard (read-only)."""
    from beale.hf_scan import Source
    src = Source(source)
    k, seen = 0, set()
    for pg, raw, text in src.iter_books(src.files()[shard_index]):
        body = strip_gutenberg(text)
        if pg is None or pg in seen or len(body) < 6 * min_words:  # manu repeats some books
            continue
        seen.add(pg)
        yield f"hf{pg}", body
        k += 1
        if k >= n_books:
            return


def tail_model(g, q=0.95):
    """Exponential tail above the q-quantile: P(G > x) = (1-q) exp(-(x-u)/beta)."""
    g = np.asarray(g, float)
    u = float(np.quantile(g, q))
    ex = g[g > u] - u
    return {"u": u, "beta": float(ex.mean()) if len(ex) else 0.0, "p_u": 1 - q, "n": int(len(g))}


def tail_threshold(tm, K, alpha):
    """Gain threshold with family-wise false-positive rate alpha over K null candidates."""
    return tm["u"] + tm["beta"] * np.log(tm["p_u"] * K / alpha)


def _null_rows(name, W, cps, pen, top=NULL_TOP, window=None):
    rows = []
    for t, cp in cps.items():
        if len(W) < cp.maxc + 200:
            continue
        sc, mu, sd = text_stats(W, cp.c)
        st = np.argsort(sc)[::-1][:top]
        out, _ = refine_batch(W, cp, st, pen=pen, window=window)
        for k in range(len(st)):
            zf = lambda v: (v / cp.nq - mu) / sd  # noqa: E731
            zr, zc, z0 = zf(out[k, 0] - pen * out[k, 1]), zf(out[k, 5]), zf(out[k, 3])
            rows.append({"t": t, "text": name, "rank": k + 1, "z_raw": round(z0, 3), "z_const": round(zc, 3),
                         "z_ref": round(zr, 3), "gain": round(zr - zc, 3), "slips": int(out[k, 1])})
    return rows


def cal_null(pen, n_hf=150, quick=False):
    """Null: the real targets refined at the top raw starts of texts that are not their key."""
    T = targets()
    cps = {t: Cipher(T[t]) for t in TARGET_NAMES}
    rows, t0, n_txt = [], time.time(), 0
    srcs = [corpus_texts(), hf_texts(20 if quick else n_hf)]
    for it in srcs:
        for name, body in it:
            W = word_initials(body)
            if len(W) < MIN_WORDS:
                continue
            rows += _null_rows(name, W, cps, pen)
            n_txt += 1
            if quick and n_txt >= 30:
                break
    secs = time.time() - t0
    # starts within one window of each other converge to the same refined solution: keep one
    rows = list({(r["t"], r["text"], r["z_const"], r["z_ref"]): r for r in rows}.values())
    res = {"pen": pen, "n_texts": n_txt, "top_starts_per_text": NULL_TOP, "secs": round(secs, 1), "targets": {}}
    for t in TARGET_NAMES:
        R = [r for r in rows if r["t"] == t]
        g = np.array([r["gain"] for r in R])
        zc = np.array([r["z_const"] for r in R])
        hi = zc >= 3.5
        slope = float(np.polyfit(zc, g, 1)[0])
        bins = {}
        for lo in (2.5, 3.0, 3.5, 4.0, 4.5, 5.0):
            m = (zc >= lo) & (zc < lo + 0.5)
            if m.sum() >= 10:
                bins[f"{lo}-{lo + 0.5}"] = {"n": int(m.sum()), "gain_mean": round(float(g[m].mean()), 3),
                                            "gain_q99": round(float(np.quantile(g[m], .99)), 3)}
        tm_all, tm_hi = tail_model(g), tail_model(g[hi])
        thr = {f"K{K}_a{a}": round(float(tail_threshold(tm_hi, K, a)), 3) for K in K_LIST for a in ALPHAS}
        res["targets"][t] = {
            "n": int(len(g)), "n_zconst_ge_3.5": int(hi.sum()),
            "gain_mean": round(float(g.mean()), 3), "gain_sd": round(float(g.std()), 3),
            "gain_quantiles": {str(q): round(float(np.quantile(g, q)), 3) for q in (.5, .9, .99, .999)},
            "gain_max": round(float(g.max()), 3), "slope_gain_vs_zconst": round(slope, 3), "by_zconst": bins,
            "slips_mean": round(float(np.mean([r["slips"] for r in R])), 2),
            "tail_all": tm_all, "tail_zconst_ge_3.5": tm_hi, "thresholds": thr,
            "z_ref_max": round(float(max(r["z_ref"] for r in R)), 3),
            "top_gains": sorted(R, key=lambda r: -r["gain"])[:5]}
        print(f"null {t}: n={len(g)} gain mean {g.mean():.2f} sd {g.std():.2f} q99 {np.quantile(g, .99):.2f} "
              f"max {g.max():.2f} slope {slope:.2f} T300 {thr['K300_a0.01']:.2f} T180k {thr['K180000_a0.01']:.2f}",
              flush=True)
    # timing: refinements of the top 200 starts of one long text, per target
    W = word_initials(strip_gutenberg((ROOT / "data/corpus/gutenberg/pg2701.txt").read_text(errors="ignore")))
    res["secs_per_candidate"] = {}
    for t in TARGET_NAMES:
        sc, _, _ = text_stats(W, cps[t].c)
        st = np.argsort(sc)[::-1][:200]
        t0 = time.time()
        refine_batch(W, cps[t], st, pen=pen)
        res["secs_per_candidate"][t] = round((time.time() - t0) / 200, 5)
    res["numba_threads"] = int(os.environ.get("NUMBA_NUM_THREADS", 0)) or None
    return res


def _letters(text):
    from beale.ngram import to_idx
    return to_idx(text)


def cal_b2(pen, null_cal=None):
    """B2 against the plain-count Declaration: at the true start, and buried in the Federalist."""
    from beale.b2_plaintext import LETTERS
    pt = np.frombuffer(LETTERS.encode(), np.uint8).astype(np.int64) - 97
    b2 = targets()["B2"]
    cp = Cipher(b2)
    doi = " ".join(t[0] for t in json.loads((ROOT / "data/sources/wikisource.json").read_text())["doi_tokens"])
    bl, _ = S.load_doi()
    beale = np.array([ord(bl[n]) - 97 for n in range(1, 1313)])
    special = int(sum(1 for x in b2 if x in (811, 1005)))
    res = {"pen": pen, "n_letters": int(len(b2)),
           "beale_numbering_right": int((beale[b2 - 1] == pt).sum()),
           "special_numbers_811_1005": special,
           "note": "811 -> 'y' and 1005 -> 'x' are Beale's own conventions, not word initials: with initials "
                   "at most beale_numbering_right - special letters can be right"}
    host = word_initials(strip_gutenberg((ROOT / "data/corpus/gutenberg/pg1404.txt").read_text(errors="ignore")))
    for lab, hs in (("plain_count", False), ("hyphen_split", True)):
        Wd = word_initials(doi, split_hyphens=hs)
        r = refine(Wd, cp, 1, pen=pen)
        dec = np.frombuffer(r["decode"].encode(), np.uint8).astype(np.int64) - 97
        e = {"right_before": int((Wd[b2 - 1] == pt).sum()), "right_after": int((dec == pt).sum()),
             "slips": r["slips"], "profile": r["profile"], "mean_before": round(r["raw_mean"], 3),
             "mean_after": round(r["mean"], 3), "decode_head": r["decode"][:120]}
        # once a key is found, a lower penalty reads more of the plaintext (detection uses `pen`)
        for pl in (10.0, 20.0):
            rr = refine(Wd, cp, 1, pen=pl)
            dd = np.frombuffer(rr["decode"].encode(), np.uint8).astype(np.int64) - 97
            e[f"right_after_pen{pl:g}"] = int((dd == pt).sum())
            e[f"profile_pen{pl:g}"] = rr["profile"]
        # buried at word 50,001 of the Federalist; the start must come from the sliding search
        W = np.concatenate([host[:50_000], Wd, host[50_000:]])
        sc, mu, sd = text_stats(W, b2)
        true_s = 50_000
        rank = int((sc > sc[true_s]).sum()) + 1
        top = np.argsort(sc)[::-1][:300]
        cand = np.unique(np.concatenate([top, [true_s]]))
        t0 = time.time()
        out, profs = refine_batch(W, cp, cand, pen=pen)
        dt = time.time() - t0
        z_ref = ((out[:, 0] - pen * out[:, 1]) / cp.nq - mu) / sd
        z_c = (out[:, 5] / cp.nq - mu) / sd
        gain = z_ref - z_c
        ti = int(np.nonzero(cand == true_s)[0][0])
        others = np.arange(len(cand)) != ti
        near = np.abs(cand - true_s) <= DEFAULTS["window"]
        e["buried"] = {"true_start": true_s + 1, "z_raw_true": round(float((sc[true_s] - mu) / sd), 3),
                       "raw_rank_true": rank, "z_max_raw_other": round(float((np.delete(sc, true_s).max() - mu) / sd), 3),
                       "true_in_top3_raw": rank <= 3,
                       "z_ref_true": round(float(z_ref[ti]), 3), "gain_true": round(float(gain[ti]), 3),
                       "z_ref_max_other": round(float(z_ref[others & ~near].max()), 3),
                       "gain_max_other": round(float(gain[others & ~near].max()), 3),
                       "rank_true_by_z_ref": int((z_ref[~near] > z_ref[ti]).sum()) + 1,
                       "rank_true_by_gain": int((gain[~near] > gain[ti]).sum()) + 1,
                       "n_refined": int(len(cand)), "secs_per_candidate": round(dt / len(cand), 4)}
        res[lab] = e
        print("B2", lab, {k: v for k, v in e.items() if "profile" not in k and k != "decode_head"}, flush=True)
    # B2's own null: B2 refined at top starts of texts that are not the Declaration
    rows = []
    for name, body in corpus_texts():
        W = word_initials(body)
        if len(W) >= MIN_WORDS and "mutually pledge" not in body:  # texts holding the Declaration are out
            rows += _null_rows(name, W, {"B2": cp}, pen, top=10)
    g = np.array([r["gain"] for r in rows if r["z_const"] >= 3.5] or [0.0])
    tm = tail_model(g)
    res["null_B2"] = {"n": int(len(rows)), "n_zconst_ge_3.5": int(len(g)), "gain_mean": round(float(g.mean()), 3),
                      "gain_max": round(float(g.max()), 3), "tail": tm,
                      "T_K300_a0.01": round(float(tail_threshold(tm, 300, 0.01)), 3),
                      "T_K180000_a0.01": round(float(tail_threshold(tm, 180_000, 0.01)), 3)}
    print("B2 null", res["null_B2"], flush=True)
    return res


def _hosts(n_hf, min_words=MIN_WORDS):
    H = []
    for name, body in corpus_texts():
        W = word_initials(body)
        if len(W) >= min_words:
            H.append((name, body))
    for name, body in hf_texts(n_hf, shard_index=-2):
        H.append((name, body))
    return H


def shortlist_cut(snapshot, K=300, n_books_full=60_000, tgs=TARGET_NAMES):
    """z of the K-th best (book, start) candidate per target (quad + quad_hs top3 lists pooled), in the
    snapshot and projected to a full scan of n_books_full books (by rank scaling)."""
    out = {}
    if not snapshot or not Path(snapshot).exists():
        return out
    recs = list(read_snapshot(snapshot))
    nb = sum(1 for r in recs if r.get("status") == "ok")
    for t in tgs:
        zs = np.sort([z for r in recs for stat in ("quad", "quad_hs") if (r.get(stat) or {}).get(t)
                      for _, z in r[stat][t]["top3"]])[::-1]
        kk = max(1, int(round(K * nb / n_books_full)))
        out[t] = {"n_books_snapshot": nb, "n_candidates": int(len(zs)),
                  f"z_at_K{K}_snapshot": float(zs[min(K, len(zs)) - 1]),
                  f"z_at_K{K}_projected_{n_books_full}_books": float(zs[kk - 1]),
                  "z_max": float(zs[0]), "z_at_top1pct": float(zs[len(zs) // 100])}
    return out


def cal_synth(pen, null_res, n_trials=40, rates=(0.0, 0.03, DOI_SLIP_RATE, 0.09, 0.12, 0.18), n_hf=60,
              cuts=None, seed=2026):
    T = targets()
    rng = np.random.default_rng(seed)
    hosts = _hosts(n_hf)
    print(f"synth: {len(hosts)} host texts", flush=True)
    cache = {}

    def get(i):
        if i not in cache:
            cache[i] = (word_initials(hosts[i][1]), _letters(hosts[i][1]))
        return cache[i]

    res = {"pen": pen, "n_trials": n_trials, "n_hosts": len(hosts), "slip_mix": SLIP_MIX, "by_target": {}}
    for t in TARGET_NAMES:
        c = T[t]
        n, nmax = len(c), int(c.max())
        wts = number_weights(c, nmax)
        thr = null_res["targets"][t]["thresholds"]
        cut = (cuts or {}).get(t, {}).get("z_at_K300_projected_60000_books", 5.3)
        rows_t = {}
        cases = [(r, False) for r in rates] + [(DOI_SLIP_RATE, True)]
        for rate, hmis in cases:
            rows = []
            for trial in range(n_trials):
                while True:
                    ih, ip = rng.choice(len(hosts), 2, replace=False)
                    W, _ = get(ih)
                    if len(W) >= nmax + 5000:
                        break
                P = get(ip)[1]
                a = int(rng.integers(0, len(P) - n))
                pl = P[a:a + n]
                nums, words, ev = slipped_numbering(nmax, rate, rng)
                p0 = int(rng.integers(0, len(W) - words.max() - 100))
                if hmis:
                    # numbered Beale's way (hyphenated word = 2) but searched with hyphenated = 1 word
                    Wh = word_initials(hosts[ih][1], split_hyphens=True)
                    hm = hyphen_map(hosts[ih][1])
                    cs = encode(pl, Wh[hm[p0]:], nums, words, wts, rng)
                else:
                    cs = encode(pl, W[p0:], nums, words, wts, rng)
                cp = Cipher(cs)
                sc, mu, sd = text_stats(W, cs)
                # the candidate is the best raw start within one window of the true start (what the
                # scan would list); its rank among all starts of the host decides the shortlist
                w = DEFAULTS["window"]
                lo = max(0, p0 - w)
                s0 = lo + int(np.argmax(sc[lo:p0 + w + 1]))
                rank = int((sc > sc[s0]).sum()) + 1
                out, profs = refine_batch(W, cp, [s0], pen=pen)
                o = out[0]
                zf = lambda v: (v / cp.nq - mu) / sd  # noqa: E731
                zr, zc, z0 = zf(o[0] - pen * o[1]), zf(o[5]), zf(o[3])
                dec = np.frombuffer(decode(W, cp, s0, profs[0]).encode(), np.uint8).astype(np.int64) - 97
                rows.append({"z_raw": z0, "z_raw_true_start": float((sc[p0] - mu) / sd), "z_const": zc, "z_ref": zr,
                             "gain": zr - zc, "raw_rank": rank, "cand_offset": s0 - p0,
                             "acc_before": float((W[p0 + cs - 1] == pl).mean()), "acc_after": float((dec == pl).mean()),
                             "slips_true": len(ev), "slips_found": int(o[1]), "n_words_host": int(len(W))})
            g = np.array([r["gain"] for r in rows])
            z0 = np.array([r["z_raw"] for r in rows])
            rk = np.array([r["raw_rank"] for r in rows])
            hit = z0 >= 7.0
            summ = {
                "rate": rate, "hyphen_mismatch": hmis,
                "slips_true_mean": float(np.mean([r["slips_true"] for r in rows])),
                "slips_found_mean": float(np.mean([r["slips_found"] for r in rows])),
                "acc_before_mean": float(np.mean([r["acc_before"] for r in rows])),
                "acc_after_mean": float(np.mean([r["acc_after"] for r in rows])),
                "z_raw_median": float(np.median(z0)),
                "z_raw_true_start_median": float(np.median([r["z_raw_true_start"] for r in rows])),
                "cand_is_true_start": float(np.mean([r["cand_offset"] == 0 for r in rows])),
                "z_ref_median": float(np.median([r["z_ref"] for r in rows])),
                "gain_median": float(np.median(g)), "gain_q10": float(np.quantile(g, .1)),
                "scan_hit_z7": float(hit.mean()),
                "true_start_in_own_book_top3": float((rk <= 3).mean()),
                "true_start_in_own_book_top20": float((rk <= 20).mean()),
                # detection probabilities (alpha = 0.01 family-wise)
                "power_refined_at_true_start_K300": float(((g >= thr["K300_a0.01"]) | hit).mean()),
                "power_shortlist_K300": float((hit | ((rk <= 3) & (z0 >= cut) & (g >= thr["K300_a0.01"]))).mean()),
                "power_all_books_top3_K180k": float((hit | ((rk <= 3) & (g >= thr["K180000_a0.01"]))).mean()),
                "power_all_books_top20_K1.2M": float((hit | ((rk <= 20) & (g >= thr["K1200000_a0.01"]))).mean()),
                "power_scan_alone": float(hit.mean()),
            }
            key = f"{rate:.3f}" + ("_hyphen_mismatch" if hmis else "")
            rows_t[key] = summ
            print(t, key, {k: round(v, 3) if isinstance(v, float) else v for k, v in summ.items()}, flush=True)
        res["by_target"][t] = {"shortlist_cut_z": cut, "thresholds_used": {k: thr[k] for k in
                               ("K300_a0.01", "K180000_a0.01", "K1200000_a0.01")}, "rates": rows_t}
    # null check: synthetic ciphers (same number distribution) at top starts of non-key texts
    chk = {}
    for t in TARGET_NAMES:
        c = T[t]
        nmax = int(c.max())
        wts = number_weights(c, nmax)
        gs = []
        for j in range(6):
            ih, ip = rng.choice(len(hosts), 2, replace=False)
            W, _ = get(ih)
            P = get(ip)[1]
            a = int(rng.integers(0, len(P) - len(c)))
            nums, words, _ = slipped_numbering(nmax, 0.0, rng)
            cs = encode(P[a:a + len(c)], W, nums, words, wts, rng)
            for k in rng.choice(len(hosts), 5, replace=False):
                if k in (ih, ip):
                    continue
                Wn, _ = get(k)
                gs += [r["gain"] for r in _null_rows("x", Wn, {"s": Cipher(cs)}, pen) if r["z_const"] >= 3.5]
        gs = np.array(gs)
        chk[t] = {"n": int(len(gs)), "gain_mean": float(gs.mean()), "gain_q99": float(np.quantile(gs, .99)),
                  "gain_max": float(gs.max()), "real_target_gain_mean": null_res["targets"][t]["gain_mean"],
                  "real_target_gain_q99": null_res["targets"][t]["gain_quantiles"]["0.99"]}
        print("synthetic-cipher null", t, chk[t], flush=True)
    res["synthetic_cipher_null_check"] = chk
    return res


def _merge_write(key, val):
    d = json.loads(CAL_PATH.read_text()) if CAL_PATH.exists() else {}
    d[key] = val
    d["params"] = {**DEFAULTS, "block": BLOCK, "move_steps": MOVE_STEPS.tolist(), "null_top_starts": NULL_TOP,
                   "min_words": MIN_WORDS, "slip_mix": SLIP_MIX, "doi_slip_rate": DOI_SLIP_RATE}
    CAL_PATH.write_text(json.dumps(d, indent=1, default=float))


def calibrate(stages, pen, quick=False, snapshot=None):
    if "b2" in stages:
        _merge_write("b2", cal_b2(pen))
    if "null" in stages:
        _merge_write("null", cal_null(pen, quick=quick))
    if "synth" in stages:
        d = json.loads(CAL_PATH.read_text())
        cuts = shortlist_cut(snapshot) if snapshot else d.get("shortlist_cut")
        if cuts:
            _merge_write("shortlist_cut", cuts)
        _merge_write("synthetic", cal_synth(pen, d["null"], n_trials=10 if quick else 60, cuts=cuts,
                                            n_hf=10 if quick else 60))


# ------------------------------------------------------------------------------------- candidates
def read_snapshot(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        for ln in f:
            try:
                yield json.loads(ln)
            except ValueError:
                continue


def shortlist(path, k, tgs=TARGET_NAMES, stats=("quad", "quad_hs")):
    """Top-k (book, start) candidates per target from a snapshot of results.jsonl (latest record per
    book id; quad = hyphenated word counted once, quad_hs = counted twice). Mirror records (source
    without "hf:") are counted but skipped: their text is not on disk."""
    latest = {}
    for r in read_snapshot(path):
        if r.get("status") == "ok":
            latest[int(r["id"])] = r
    out, skipped = {}, {}
    for t in tgs:
        cands = []
        for r in latest.values():
            for st in stats:
                e = (r.get(st) or {}).get(t)
                if not e:
                    continue
                for s, z in e["top3"]:
                    cands.append({"target": t, "stat": st, "id": int(r["id"]), "title": r.get("title", ""),
                                  "source": r.get("source", ""), "file": r.get("file"), "raw_id": r.get("raw_id"),
                                  "n_words": r.get("n_words_hs" if st == "quad_hs" else "n_words"),
                                  "start": int(s), "z_scan": float(z), "mean": e["mean"], "sd": e["sd"]})
        cands.sort(key=lambda x: -x["z_scan"])
        top = cands[:k] if k else cands
        skipped[t] = sum(1 for x in top if "hf:" not in x["source"])
        out[t] = [x for x in top if "hf:" in x["source"]]
    return out, skipped, len(latest)


def _source_key(label):
    from beale.hf_scan import SOURCES
    for k, v in SOURCES.items():
        if f"hf:{v['repo']}@" in label:
            return k
    return None


def load_books(needed):
    """needed: {(source_label, shard_file): {pg_id: raw_id or None}} -> {(label, pg_id): text}.
    Reads only the row groups that hold the wanted rows."""
    import pyarrow.parquet as pq
    from beale.hf_scan import _PGMARK, Source
    texts, srcs = {}, {}
    for (label, shard), want in needed.items():
        key = _source_key(label)
        if key is None:
            continue
        src = srcs.setdefault(key, Source(key))
        path = src.dir / shard
        if not path.exists():
            print(f"missing shard {path}", flush=True)
            continue
        pf = pq.ParquetFile(path)
        ids = pf.read(columns=[src.cols[0]]).column(0).to_pylist()
        rows = {}
        for i, raw in enumerate(ids):
            pg = src.pg_id(raw)
            if pg in want and (want[pg] is None or str(raw) == want[pg]):
                rows.setdefault(pg, i)
        bounds = np.cumsum([0] + [pf.metadata.row_group(g).num_rows for g in range(pf.num_row_groups)])
        for pg, i in rows.items():
            g = int(np.searchsorted(bounds, i, side="right") - 1)
            tb = pf.read_row_group(g, columns=src.cols)
            t = tb.column(1)[i - int(bounds[g])].as_py() or ""
            if key == "sedthh" and "[Pg" in t:
                t = _PGMARK.sub(" ", t)
            texts[(label, pg)] = t
    return texts


def candidates(snapshot, k=300, pen=None, window=None, limit=None, tgs=TARGET_NAMES, out_path=CAND_PATH,
               part=None):
    """Refine the top-k scan candidates per target (k = 0: every book's top 3). part = (i, n): only the
    shards with index % n == i (to split a large k over several worker processes); the false-positive
    thresholds are always for the whole shortlist."""
    pen = pen or DEFAULTS["pen"]
    cal = json.loads(CAL_PATH.read_text()) if CAL_PATH.exists() else {}
    sl, skipped, n_books = shortlist(snapshot, k, tgs)
    K_total = {t: len(sl[t]) + skipped[t] for t in tgs}
    T = targets()
    allc = [x for t in tgs for x in (sl[t][:limit] if limit else sl[t])]
    if part:
        shards = sorted({(x["source"], x["file"]) for x in allc})
        keep = {sh for j, sh in enumerate(shards) if j % part[1] == part[0]}
        allc = [x for x in allc if (x["source"], x["file"]) in keep]
    cps = {t: Cipher(T[t]) for t in tgs}
    refine_batch(np.zeros(4000, np.int64), cps[tgs[0]], [0], pen=pen)  # JIT / cache load, not timed
    big = len(allc) > 5000
    by_shard = {}
    for x in allc:
        by_shard.setdefault((x["source"], x["file"]), []).append(x)
    res, n_ref, mism, t_core, t_load = [], 0, 0, 0.0, 0.0
    t1 = time.time()
    for si, (shard, xs_shard) in enumerate(sorted(by_shard.items(), key=lambda kv: str(kv[0]))):
        t0 = time.time()
        texts = load_books({shard: {x["id"]: x["raw_id"] for x in xs_shard}})  # one shard in memory at a time
        t_load += time.time() - t0
        groups = {}
        for x in xs_shard:
            groups.setdefault((x["source"], x["id"], x["stat"], x["target"]), []).append(x)
        for (label, pg, st, t), xs in groups.items():
            text = texts.get((label, pg))
            if text is None:
                for x in xs:
                    res.append({**x, "error": "text not found"})
                continue
            W = word_initials(strip_gutenberg(text), split_hyphens=(st == "quad_hs"))
            if xs[0]["n_words"] is not None and len(W) != xs[0]["n_words"]:
                mism += 1
            tc = time.time()
            out, profs = refine_batch(W, cps[t], [x["start"] - 1 for x in xs], pen=pen, window=window)
            t_core += time.time() - tc
            n_ref += len(xs)
            for j, x in enumerate(xs):
                r = summarise(W, cps[t], x["start"] - 1, out[j], profs[j], pen, x["mean"], x["sd"])
                r["decode"] = r["decode"][:150]
                rec = {**{k_: v for k_, v in x.items() if k_ not in ("mean", "sd")}, "n_words_now": int(len(W)), **r}
                if big and r["gain"] < COMPACT_BELOW:  # large runs: keep low-gain candidates compact
                    rec = {k_: rec[k_] for k_ in ("target", "stat", "id", "start", "z_scan", "z_ref", "gain", "slips")}
                res.append(rec)
        if len(by_shard) > 1:
            print(f"shard {si + 1}/{len(by_shard)} {shard[1]}: {n_ref} refined, {time.time() - t1:.0f} s", flush=True)
    t_ref = time.time() - t1 - t_load
    summary = {}
    for t in tgs:
        R = [r for r in res if r.get("target") == t and "gain" in r]
        K = max(1, K_total[t])
        thr = {}
        tm = ((cal.get("null") or {}).get("targets") or {}).get(t, {}).get("tail_zconst_ge_3.5")
        if tm:
            thr = {f"a{a}": round(float(tail_threshold(tm, K, a)), 3) for a in ALPHAS}
            for r in R:
                r["flag_a0.01"] = bool(r["gain"] >= thr["a0.01"])
        R.sort(key=lambda r: -r["gain"])
        summary[t] = {"n_refined": len(R), "shortlist_size": K_total[t], "mirror_candidates_skipped": skipped[t],
                      "z_scan_range": [min((r["z_scan"] for r in R), default=None),
                                       max((r["z_scan"] for r in R), default=None)],
                      "gain_thresholds": thr,
                      "n_flagged_a0.01": int(sum(r.get("flag_a0.01", False) for r in R)),
                      "top_by_gain": [{k_: r.get(k_) for k_ in ("id", "title", "stat", "start", "z_scan", "z_ref",
                                                                 "gain", "slips", "profile", "decode")} for r in R[:10]]}
    out = {"snapshot": str(snapshot), "n_books_in_snapshot": n_books, "k_per_target": k, "part": part, "pen": pen,
           "window": window or DEFAULTS["window"], "secs_loading_texts": round(t_load, 1),
           "secs_tokenize_and_refine": round(t_ref, 2), "secs_refine_only": round(t_core, 2),
           "secs_per_candidate_refine_only": round(t_core / max(1, n_ref), 4),
           "word_count_mismatches": mism, "summary": summary,
           "candidates": sorted(res, key=lambda r: (r.get("target", ""), -r.get("gain", -99)))}
    Path(out_path).write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps({k_: v for k_, v in out.items() if k_ != "candidates"}, indent=1, default=float)[:6000])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("calibrate")
    a.add_argument("stages", nargs="*", default=["b2", "null", "synth"])
    a.add_argument("--pen", type=float, default=DEFAULTS["pen"])
    a.add_argument("--quick", action="store_true")
    a.add_argument("--snapshot", help="copy of results.jsonl, for the projected shortlist cut")
    b = sub.add_parser("candidates")
    b.add_argument("--snapshot", required=True, help="a COPY of data/derived/gutenberg_scan/results.jsonl")
    b.add_argument("--k", type=int, default=300, help="candidates per target (0 = every book's top 3)")
    b.add_argument("--pen", type=float)
    b.add_argument("--window", type=int)
    b.add_argument("--limit", type=int, help="refine only the first N candidates per target (testing)")
    b.add_argument("--targets", default=",".join(TARGET_NAMES))
    b.add_argument("--part", help="i/n: only shards with index %% n == i (parallel workers; distinct --out)")
    b.add_argument("--out", default=str(CAND_PATH))
    args = ap.parse_args(argv)
    if args.cmd == "calibrate":
        calibrate(args.stages, args.pen, args.quick, args.snapshot)
    else:
        snap = Path(args.snapshot).resolve()
        if (ROOT / "data/derived/gutenberg_scan") in snap.parents:
            sys.exit("pass a COPY of results.jsonl (the scan appends to the original)")
        part = tuple(int(x) for x in args.part.split("/")) if args.part else None
        candidates(snap, args.k, args.pen, args.window, args.limit, tuple(args.targets.split(",")), args.out, part)


if __name__ == "__main__":
    main()
