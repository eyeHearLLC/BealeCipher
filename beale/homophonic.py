"""Key-free homophonic-substitution solver (simulated annealing, numba).

Treats every distinct cipher number as a symbol and searches for the symbol->letter mapping
that maximizes
    score = mean quadgram log10-prob of the decryption
            - lam  * sum_L |f_L - e_L|                 (letter-frequency penalty)
            + beta * mean_s log p_init(map[s])          (book-cipher prior: a symbol is a word
                                                         initial of some English key)
"""
import sys
from pathlib import Path

import numpy as np
from numba import njit

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale.ngram import NGram  # noqa: E402

_NG = NGram.load()
P4 = _NG.p4.astype(np.float64)
ENG = np.exp(_NG.p1.astype(np.float64) * np.log(10))
ENG /= ENG.sum()


def _init_freq():
    from beale.m3_models import INIT
    f = np.bincount(INIT[:2_000_000], minlength=26).astype(float) + 1
    return f / f.sum()


PINIT = _init_freq()
LOG_PINIT = np.log10(PINIT)


@njit(cache=True)
def _full_score(text, n, p4):
    s = 0.0
    for i in range(n - 3):
        s += p4[((text[i] * 26 + text[i + 1]) * 26 + text[i + 2]) * 26 + text[i + 3]]
    return s


@njit(cache=True)
def _anneal(sym, n, k, occ_ptr, occ, p4, eng, logpinit, lam, beta, iters, t0, seed, init_map):
    np.random.seed(seed)
    mp = init_map.copy()
    text = np.empty(n, np.int64)
    for i in range(n):
        text[i] = mp[sym[i]]
    cnt = np.zeros(26)
    for i in range(n):
        cnt[text[i]] += 1
    qsum = _full_score(text, n, p4)
    pen = 0.0
    for L in range(26):
        pen += abs(cnt[L] / n - eng[L])
    prior = 0.0
    for s in range(k):
        prior += logpinit[mp[s]]
    nq = n - 3

    def total(q, pe, pr):
        return q / nq - lam * pe + beta * pr / k

    cur = total(qsum, pen, prior)
    best = cur
    best_map = mp.copy()
    stamp = np.zeros(n, np.int64)
    tick = 0
    starts = np.empty(4 * n, np.int64)
    for it in range(iters):
        T = t0 * (1.0 - it / iters) + 1e-6
        s = np.random.randint(k)
        old = mp[s]
        new = np.random.randint(26)
        if new == old:
            continue
        tick += 1
        m = 0
        for j in range(occ_ptr[s], occ_ptr[s + 1]):
            p = occ[j]
            for st in range(p - 3, p + 1):
                if st >= 0 and st < nq and stamp[st] != tick:
                    stamp[st] = tick
                    starts[m] = st
                    m += 1
        d_old = 0.0
        for a in range(m):
            st = starts[a]
            d_old += p4[((text[st] * 26 + text[st + 1]) * 26 + text[st + 2]) * 26 + text[st + 3]]
        c = occ_ptr[s + 1] - occ_ptr[s]
        for j in range(occ_ptr[s], occ_ptr[s + 1]):
            text[occ[j]] = new
        d_new = 0.0
        for a in range(m):
            st = starts[a]
            d_new += p4[((text[st] * 26 + text[st + 1]) * 26 + text[st + 2]) * 26 + text[st + 3]]
        pen_new = pen - abs(cnt[old] / n - eng[old]) - abs(cnt[new] / n - eng[new])
        pen_new += abs((cnt[old] - c) / n - eng[old]) + abs((cnt[new] + c) / n - eng[new])
        prior_new = prior - logpinit[old] + logpinit[new]
        q_new = qsum - d_old + d_new
        cand = total(q_new, pen_new, prior_new)
        if cand >= cur or np.random.random() < np.exp((cand - cur) / T):
            mp[s] = new
            cnt[old] -= c
            cnt[new] += c
            qsum, pen, prior, cur = q_new, pen_new, prior_new, cand
            if cur > best:
                best = cur
                best_map[:] = mp
        else:
            for j in range(occ_ptr[s], occ_ptr[s + 1]):
                text[occ[j]] = old
    return best, best_map


def prepare(cipher):
    vals, sym = np.unique(np.asarray(cipher), return_inverse=True)
    k = len(vals)
    order = np.argsort(sym, kind="stable")
    occ = order.astype(np.int64)
    occ_ptr = np.zeros(k + 1, np.int64)
    np.cumsum(np.bincount(sym, minlength=k), out=occ_ptr[1:])
    return vals, sym.astype(np.int64), k, occ_ptr, occ


def solve(cipher, restarts=8, iters=400_000, lam=1.0, beta=0.15, t0=0.06, seed=0):
    vals, sym, k, occ_ptr, occ = prepare(cipher)
    n = len(sym)
    rng = np.random.default_rng(seed)
    best = (-1e9, None)
    for r in range(restarts):
        init = rng.choice(26, size=k, p=PINIT).astype(np.int64)
        sc, mp = _anneal(sym, n, k, occ_ptr, occ, P4, ENG, LOG_PINIT, lam, beta, iters, t0,
                         int(rng.integers(1 << 30)), init)
        if sc > best[0]:
            best = (sc, mp)
    sc, mp = best
    text = "".join(chr(97 + mp[s]) for s in sym)
    quad = _NG.score(text)
    return {"score": sc, "quadgram": quad, "text": text, "mapping": {int(v): chr(97 + mp[i]) for i, v in enumerate(vals)}}
