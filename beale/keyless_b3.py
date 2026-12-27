"""M8.9: a stronger keyless homophonic solver, aimed at B3 (B1 part 2 for reference only).

Model (a Bayesian posterior for a book cipher, each term with a weight; all weights 1 = the plain model)
---------------------------------------------------------------------------------------------------------
Each distinct cipher number is a symbol s (a key position); the solver searches the map m: symbol -> letter.

  J(m) = wL * LM + wC * CRP + wA * ADJ + wG * WORDS

  LM    sum over t >= 6 of ln P(p_t | p_{t-6..t-1}): order-7 interpolated Witten-Bell letter model trained
        on ~10^10 weighted letters of 1720-1850-born authors' Gutenberg books (beale/keyless_lm.py).
  CRP   homophone-usage term. Encoder model: key positions carry word initials drawn from English; the
        encoder picks, for each plaintext letter L, among the key positions with initial L, re-using them
        Dirichlet-style. Integrating the key out gives a Chinese-restaurant term per letter,
            k_L ln(a_L) + lnG(a_L) - lnG(a_L + n_L),   a_L = theta * p_init(L),
        k_L = symbols mapped to L, n_L = cipher positions decoding to L, p_init = word-initial frequency.
        theta is estimated from the cipher alone (expected distinct symbols = observed). This term is what
        stops the classic overfit (gibberish that re-uses every symbol for e, t, a ...).
  ADJ   key-side adjacency prior: numbers n and n+d (d <= 6, no used number in between) index words d apart
        in the key, so their initials follow English word-initial skip-bigrams:
            sum over such pairs of ln T_d[m(n), m(n+d)] - ln p_init(m(n+d)).
  WORDS optional gazetteer / crib bonus: + bonus per letter for each occurrence of a listed word in the
        decode (capped per word).

Search: AZdecrypt-style simulated annealing over single-symbol letter changes, linear temperature, many
random restarts run in parallel (numba prange), then a greedy polish to a local optimum.

Phases (each resumable; results appended to data/derived/keyless_b3/runs/<phase>.w<i>.jsonl):
    tune    hyper-parameters on synthetic period-prose ciphers only (never B2 or B3)
    b2      gate 1: B2 without its key at 763, 618 and 314 numbers, + shuffled-B2 nulls
    curve   gate 2: solvability curve over length x distinct-symbol ratio (prose and name-list plaintexts)
    null    gate 3: shuffled B3 and fabrication-model B3s, per configuration
    target  B3 and B1 part 2 (only after the thresholds are written into results/keyless_b3.md)

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.keyless_b3 run <phase> --worker 0 --nworkers 2   (and 1)
    .venv/bin/python -m beale.keyless_b3 report
"""
import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit, prange

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.keyless_lm import LM7, lp7  # noqa: E402

OUT = ROOT / "data/derived/keyless_b3"
RUNS = OUT / "runs"
DMAX = 6

_LM = None


def lm():
    global _LM
    if _LM is None:
        from beale.keyless_lm import _quant_all
        L = LM7()
        ctx, tab7, tab6 = L.arrays()
        A = np.zeros((DMAX + 1, 26, 26))
        for d in range(1, DMAX + 1):
            A[d] = np.log(L.T[d]) - np.log(L.pinit)[None, :]
        tab5 = np.empty(26 ** 5, np.uint8)
        _quant_all(L.low[5].astype(np.float32), tab5)
        tab4 = np.empty(26 ** 4, np.uint8)
        _quant_all(L.low[4].astype(np.float32), tab4)
        _LM = {"ctx": ctx, "tab7": tab7, "tab6": tab6, "tab5": tab5, "tab4": tab4, "pinit": L.pinit, "eng": L.eng,
               "A": A, "meta": L.meta}
    return _LM


# ============================================================================================ numba core
# LM tables are passed as one tuple TB = (ctx, tab7, tab6, tab5, tab4). Every order scores the same positions
# t >= 6 (the letter at t given the previous order-1 letters), so stages of different order are comparable.
@njit(cache=True)
def _lp(code7, order, TB):
    if order == 7:
        return lp7(code7, TB[0], TB[1], TB[2])
    if order == 6:
        return -0.08 * TB[2][code7 % 308915776]
    if order == 5:
        return -0.08 * TB[3][code7 % 11881376]
    return -0.08 * TB[4][code7 % 456976]


@njit(cache=True)
def _lm_sum(text, starts, m, order, TB):
    s = 0.0
    for a in range(m):
        t = starts[a]
        c = 0
        for j in range(t - 6, t + 1):
            c = c * 26 + text[j]
        s += _lp(c, order, TB)
    return s


@njit(cache=True)
def _lm_full(text, n, order, TB):
    s = 0.0
    c = 0
    for t in range(n):
        c = (c % 308915776) * 26 + text[t]
        if t >= 6:
            s += _lp(c, order, TB)
    return s


@njit(cache=True)
def _crp_L(kL, nL, a, loga, lga):
    if kL == 0:
        return 0.0
    return kL * loga + lga - math.lgamma(a + nL)


@njit(cache=True)
def _gaz_at(text, n, i, pref_ptr, pref_words, wlet, woff, wlen, dcnt, touched, nt, mark, sign):
    if i < 0 or i + 3 >= n:
        return nt
    pc = (text[i] * 26 + text[i + 1]) * 26 + text[i + 2]
    for q in range(pref_ptr[pc], pref_ptr[pc + 1]):
        w = pref_words[q]
        L = wlen[w]
        if i + L > n:
            continue
        ok = True
        for j in range(3, L):
            if text[i + j] != wlet[woff[w] + j]:
                ok = False
                break
        if ok:
            dcnt[w] += sign
            if mark[w] == 0:
                mark[w] = 1
                touched[nt] = w
                nt += 1
    return nt


@njit(cache=True)
def _components(mp, sym, n, k, csz, prev_s, prev_g, order, TB, A, apL, logapL, lgA,
                pref_ptr, pref_words, wlet, woff, wlen, wbonus, wcap):
    text = np.empty(n, np.int64)
    for i in range(n):
        text[i] = mp[sym[i]]
    LM = _lm_full(text, n, order, TB)
    nL = np.zeros(26)
    kL = np.zeros(26)
    for s in range(k):
        nL[mp[s]] += csz[s]
        kL[mp[s]] += 1
    CRP = 0.0
    for L in range(26):
        CRP += _crp_L(kL[L], nL[L], apL[L], logapL[L], lgA[L])
    ADJ = 0.0
    for s in range(k):
        if prev_s[s] >= 0:
            ADJ += A[prev_g[s], mp[prev_s[s]], mp[s]]
    W = len(wlen)
    G = 0.0
    if W > 0:
        cnt = np.zeros(W)
        mark = np.zeros(W, np.int64)
        touched = np.empty(W, np.int64)
        for i in range(n):
            _gaz_at(text, n, i, pref_ptr, pref_words, wlet, woff, wlen, cnt, touched, 0, mark, 1)
        for w in range(W):
            G += wbonus[w] * min(cnt[w], wcap[w])
    return LM, CRP, ADJ, G


@njit(cache=True)
def _move(s, new, text, n, occ_ptr, occ, order, TB, stamp, tick, starts, gstamp, gstarts, use_g,
          maxwl, pref_ptr, pref_words, wlet, woff, wlen, dcnt, mark, touched):
    """Apply symbol s -> letter `new` to the text. Returns (delta LM, number of touched words; their count
    changes are in dcnt)."""
    m = 0
    for j in range(occ_ptr[s], occ_ptr[s + 1]):
        p = occ[j]
        lo = 6 if p < 6 else p
        hi = n - 1 if p + 6 > n - 1 else p + 6
        for t in range(lo, hi + 1):
            if stamp[t] != tick:
                stamp[t] = tick
                starts[m] = t
                m += 1
    d0 = _lm_sum(text, starts, m, order, TB)
    nt = 0
    mg = 0
    if use_g:
        for j in range(occ_ptr[s], occ_ptr[s + 1]):
            p = occ[j]
            lo = p - maxwl + 1
            if lo < 0:
                lo = 0
            for i in range(lo, p + 1):
                if gstamp[i] != tick:
                    gstamp[i] = tick
                    gstarts[mg] = i
                    mg += 1
        for a in range(mg):
            nt = _gaz_at(text, n, gstarts[a], pref_ptr, pref_words, wlet, woff, wlen, dcnt, touched, nt, mark, -1)
    for j in range(occ_ptr[s], occ_ptr[s + 1]):
        text[occ[j]] = new
    d1 = _lm_sum(text, starts, m, order, TB)
    if use_g:
        for a in range(mg):
            nt = _gaz_at(text, n, gstarts[a], pref_ptr, pref_words, wlet, woff, wlen, dcnt, touched, nt, mark, 1)
    return d1 - d0, nt


@njit(cache=True)
def _lmw_sum(text, starts, m, w, TB):
    s = 0.0
    for o in range(4):
        if w[o] != 0.0:
            s += w[o] * _lm_sum(text, starts, m, o + 4, TB)
    return s


@njit(cache=True)
def _lmw_full(text, n, w, TB):
    s = 0.0
    for o in range(4):
        if w[o] != 0.0:
            s += w[o] * _lm_full(text, n, o + 4, TB)
    return s


@njit(cache=True)
def _movew(s, new, text, n, occ_ptr, occ, w, TB, stamp, tick, starts, gstamp, gstarts, use_g,
           maxwl, pref_ptr, pref_words, wlet, woff, wlen, dcnt, mark, touched):
    """As _move, with a weighted mixture of orders 4..7."""
    m = 0
    for j in range(occ_ptr[s], occ_ptr[s + 1]):
        p = occ[j]
        lo = 6 if p < 6 else p
        hi = n - 1 if p + 6 > n - 1 else p + 6
        for t in range(lo, hi + 1):
            if stamp[t] != tick:
                stamp[t] = tick
                starts[m] = t
                m += 1
    d0 = _lmw_sum(text, starts, m, w, TB)
    nt = 0
    mg = 0
    if use_g:
        for j in range(occ_ptr[s], occ_ptr[s + 1]):
            p = occ[j]
            lo = p - maxwl + 1
            if lo < 0:
                lo = 0
            for i in range(lo, p + 1):
                if gstamp[i] != tick:
                    gstamp[i] = tick
                    gstarts[mg] = i
                    mg += 1
        for a in range(mg):
            nt = _gaz_at(text, n, gstarts[a], pref_ptr, pref_words, wlet, woff, wlen, dcnt, touched, nt, mark, -1)
    for j in range(occ_ptr[s], occ_ptr[s + 1]):
        text[occ[j]] = new
    d1 = _lmw_sum(text, starts, m, w, TB)
    if use_g:
        for a in range(mg):
            nt = _gaz_at(text, n, gstarts[a], pref_ptr, pref_words, wlet, woff, wlen, dcnt, touched, nt, mark, 1)
    return d1 - d0, nt


@njit(cache=True)
def _change(s, new, mp, text, n, nL, kL, wcnt, csz, occ_ptr, occ, prev_s, prev_g, next_s, next_g, w, TB, A, apL,
            logapL, lgA, pref_ptr, pref_words, wlet, woff, wlen, wbonus, wcap, stamp, tickbox, starts, gstamp,
            gstarts, dcnt, mark, touched, use_g, maxwl, wL, wC, wA, wG):
    """Apply symbol s -> new to the whole state; return the change in J."""
    old = mp[s]
    if new == old:
        return 0.0
    tickbox[0] += 1
    dLM, nt = _movew(s, new, text, n, occ_ptr, occ, w, TB, stamp, tickbox[0], starts, gstamp, gstarts, use_g,
                     maxwl, pref_ptr, pref_words, wlet, woff, wlen, dcnt, mark, touched)
    c = csz[s]
    dC = (_crp_L(kL[old] - 1, nL[old] - c, apL[old], logapL[old], lgA[old])
          + _crp_L(kL[new] + 1, nL[new] + c, apL[new], logapL[new], lgA[new])
          - _crp_L(kL[old], nL[old], apL[old], logapL[old], lgA[old])
          - _crp_L(kL[new], nL[new], apL[new], logapL[new], lgA[new]))
    dA = 0.0
    ps = prev_s[s]
    if ps >= 0:
        dA += A[prev_g[s], mp[ps], new] - A[prev_g[s], mp[ps], old]
    ns = next_s[s]
    if ns >= 0:
        dA += A[next_g[s], new, mp[ns]] - A[next_g[s], old, mp[ns]]
    dG = 0.0
    for a in range(nt):
        q = touched[a]
        dG += wbonus[q] * (min(wcnt[q] + dcnt[q], wcap[q]) - min(wcnt[q], wcap[q]))
        wcnt[q] += dcnt[q]
        dcnt[q] = 0.0
        mark[q] = 0
    mp[s] = new
    nL[old] -= c
    nL[new] += c
    kL[old] -= 1
    kL[new] += 1
    return wL * dLM + wC * dC + wA * dA + wG * dG


@njit(cache=True)
def _anneal(sym, n, k, occ_ptr, occ, csz, prev_s, prev_g, next_s, next_g, TB, A, apL, logapL,
            lgA, pref_ptr, pref_words, wlet, woff, wlen, wbonus, wcap, maxwl, wL, wC, wA, wG,
            st_w, st_iters, st_T0, st_T1, st_pblock, st_bmax, seed, init_map, polish_sweeps):
    """Staged annealing. Stage i scores letters with a log-linear mixture of orders 4..7 (weights st_w[i]),
    makes st_iters[i] moves at a linear temperature st_T0[i] -> st_T1[i], and starts from the previous stage's
    best state. A move is either one symbol's letter change, or (w.p. st_pblock[i]) a block move: 2..st_bmax[i]
    consecutive plaintext letters are resampled left to right from the stage's language model given the letters
    before them, every symbol involved changing with them; the block is accepted or rejected as a whole.
    The best state is tracked under the last stage's objective, then polished greedily."""
    np.random.seed(seed)
    mp = init_map.copy()
    text = np.empty(n, np.int64)
    nL = np.zeros(26)
    kL = np.zeros(26)
    W = len(wlen)
    use_g = (W > 0) and (wG != 0.0)
    wcnt = np.zeros(max(W, 1))
    dcnt = np.zeros(max(W, 1))
    mark = np.zeros(max(W, 1), np.int64)
    touched = np.empty(max(W, 1), np.int64)
    stamp = np.zeros(n, np.int64)
    gstamp = np.zeros(n, np.int64)
    starts = np.empty(7 * n, np.int64)
    gstarts = np.empty(maxwl * n + 1, np.int64)
    tickbox = np.zeros(1, np.int64)
    best_map = mp.copy()
    best = -1e300
    nst = len(st_iters)
    ch_s = np.empty(64, np.int64)
    ch_old = np.empty(64, np.int64)
    probs = np.empty(26)
    for stg in range(nst + 1):
        polish = stg == nst
        w = st_w[nst - 1] if polish else st_w[stg]
        iters = polish_sweeps * k * 25 if polish else st_iters[stg]
        pblock = 0.0 if polish else st_pblock[stg]
        bmax = 2 if polish else st_bmax[stg]
        if stg > 0:
            mp[:] = best_map
        for i in range(n):
            text[i] = mp[sym[i]]
        nL[:] = 0
        kL[:] = 0
        for s in range(k):
            nL[mp[s]] += csz[s]
            kL[mp[s]] += 1
        wcnt[:] = 0
        if use_g:
            for i in range(n):
                _gaz_at(text, n, i, pref_ptr, pref_words, wlet, woff, wlen, wcnt, touched, 0, mark, 1)
            for q in range(W):
                mark[q] = 0
        LM = _lmw_full(text, n, w, TB)
        _, CRP, ADJ, G = _components(mp, sym, n, k, csz, prev_s, prev_g, 4, TB, A, apL, logapL, lgA,
                                     pref_ptr, pref_words, wlet, woff, wlen, wbonus, wcap)
        cur = wL * LM + wC * CRP + wA * ADJ + wG * G
        if polish or stg == nst - 1 or stg == 0:
            best = cur
            best_map[:] = mp
        for it in range(iters):
            if polish:
                T = 0.0
            else:
                T = st_T0[stg] + (st_T1[stg] - st_T0[stg]) * it / iters
            if (not polish) and pblock > 0.0 and np.random.random() < pblock:
                # ---- block move
                L = 2 + np.random.randint(bmax - 1)
                t0 = 6 + np.random.randint(n - 6 - L + 1)
                nch = 0
                d = 0.0
                for j in range(L):
                    pos = t0 + j
                    c = 0
                    for q in range(pos - 6, pos):
                        c = c * 26 + text[q]
                    tot = 0.0
                    for g in range(26):
                        lp = 0.0
                        for o in range(4):
                            if w[o] != 0.0:
                                lp += w[o] * _lp(c * 26 + g, o + 4, TB)
                        probs[g] = math.exp(lp)
                        tot += probs[g]
                    u = np.random.random() * tot
                    g = 0
                    acc = probs[0]
                    while acc < u and g < 25:
                        g += 1
                        acc += probs[g]
                    s = sym[pos]
                    if mp[s] != g:
                        ch_s[nch] = s
                        ch_old[nch] = mp[s]
                        nch += 1
                        d += _change(s, g, mp, text, n, nL, kL, wcnt, csz, occ_ptr, occ, prev_s, prev_g, next_s,
                                     next_g, w, TB, A, apL, logapL, lgA, pref_ptr, pref_words, wlet, woff, wlen,
                                     wbonus, wcap, stamp, tickbox, starts, gstamp, gstarts, dcnt, mark, touched,
                                     use_g, maxwl, wL, wC, wA, wG)
                if nch == 0:
                    continue
                if d > 0.0 or (T > 0.0 and np.random.random() < math.exp(d / T)):
                    cur += d
                    if cur > best:
                        best = cur
                        best_map[:] = mp
                else:
                    for j in range(nch - 1, -1, -1):
                        _change(ch_s[j], ch_old[j], mp, text, n, nL, kL, wcnt, csz, occ_ptr, occ, prev_s, prev_g,
                                next_s, next_g, w, TB, A, apL, logapL, lgA, pref_ptr, pref_words, wlet, woff, wlen,
                                wbonus, wcap, stamp, tickbox, starts, gstamp, gstarts, dcnt, mark, touched, use_g,
                                maxwl, wL, wC, wA, wG)
                continue
            # ---- single-symbol move
            if polish:
                s = (it // 25) % k
                old = mp[s]
                new = it % 25
                if new >= old:
                    new += 1
            else:
                s = np.random.randint(k)
                old = mp[s]
                new = np.random.randint(25)
                if new >= old:
                    new += 1
            tickbox[0] += 1
            dLM, nt = _movew(s, new, text, n, occ_ptr, occ, w, TB, stamp, tickbox[0], starts, gstamp, gstarts,
                             use_g, maxwl, pref_ptr, pref_words, wlet, woff, wlen, dcnt, mark, touched)
            c = csz[s]
            dC = (_crp_L(kL[old] - 1, nL[old] - c, apL[old], logapL[old], lgA[old])
                  + _crp_L(kL[new] + 1, nL[new] + c, apL[new], logapL[new], lgA[new])
                  - _crp_L(kL[old], nL[old], apL[old], logapL[old], lgA[old])
                  - _crp_L(kL[new], nL[new], apL[new], logapL[new], lgA[new]))
            dA = 0.0
            ps = prev_s[s]
            if ps >= 0:
                dA += A[prev_g[s], mp[ps], new] - A[prev_g[s], mp[ps], old]
            ns = next_s[s]
            if ns >= 0:
                dA += A[next_g[s], new, mp[ns]] - A[next_g[s], old, mp[ns]]
            dG = 0.0
            for a in range(nt):
                q = touched[a]
                dG += wbonus[q] * (min(wcnt[q] + dcnt[q], wcap[q]) - min(wcnt[q], wcap[q]))
            d = wL * dLM + wC * dC + wA * dA + wG * dG
            if d > 0.0 or (T > 0.0 and np.random.random() < math.exp(d / T)):
                mp[s] = new
                nL[old] -= c
                nL[new] += c
                kL[old] -= 1
                kL[new] += 1
                for a in range(nt):
                    wcnt[touched[a]] += dcnt[touched[a]]
                cur += d
                if cur > best:
                    best = cur
                    best_map[:] = mp
            else:
                for j in range(occ_ptr[s], occ_ptr[s + 1]):
                    text[occ[j]] = old
            for a in range(nt):
                dcnt[touched[a]] = 0.0
                mark[touched[a]] = 0
    w = st_w[nst - 1]
    text2 = np.empty(n, np.int64)
    for i in range(n):
        text2[i] = best_map[sym[i]]
    LM = _lmw_full(text2, n, w, TB)
    _, CRP, ADJ, G = _components(best_map, sym, n, k, csz, prev_s, prev_g, 4, TB, A, apL, logapL,
                                 lgA, pref_ptr, pref_words, wlet, woff, wlen, wbonus, wcap)
    comps = np.array([LM, CRP, ADJ, G])
    return wL * LM + wC * CRP + wA * ADJ + wG * G, best_map, comps


@njit(parallel=True, cache=True)
def _multi(R, seeds, init_maps, sym, n, k, occ_ptr, occ, csz, prev_s, prev_g, next_s, next_g, TB,
           A, apL, logapL, lgA, pref_ptr, pref_words, wlet, woff, wlen, wbonus, wcap, maxwl, wL, wC, wA, wG,
           st_w, st_iters, st_T0, st_T1, st_pblock, st_bmax, polish_sweeps):
    scores = np.empty(R)
    maps = np.empty((R, k), np.int64)
    comps = np.empty((R, 4))
    for r in prange(R):
        sc, mp, cc = _anneal(sym, n, k, occ_ptr, occ, csz, prev_s, prev_g, next_s, next_g, TB, A,
                             apL, logapL, lgA, pref_ptr, pref_words, wlet, woff, wlen, wbonus, wcap, maxwl,
                             wL, wC, wA, wG, st_w, st_iters, st_T0, st_T1, st_pblock, st_bmax, seeds[r],
                             init_maps[r], polish_sweeps)
        scores[r] = sc
        maps[r] = mp
        comps[r] = cc
    return scores, maps, comps


# ============================================================================================ wrapper
GAZ_LISTS = None


def gazetteer():
    """Virginia counties and places, period given names and surnames, kin words (beale/m7_quick lists)."""
    from beale import m7_quick as Q
    words = [w.lower() for w in Q.GIVEN + Q.SUR + Q.PLACES + Q.KIN] + ["county", "virginia"]
    return sorted({w for w in words if len(w) >= 4 and w.isalpha()})


CRIBS = ["bedford", "buford", "county", "virginia"]


def word_tables(words):
    """words: list of (word, bonus_per_letter, cap) -> numba-friendly arrays."""
    words = [(w, b, c) for w, b, c in words if len(w) >= 4]
    W = len(words)
    wlen = np.array([len(w) for w, _, _ in words], np.int64)
    woff = np.concatenate([[0], np.cumsum(wlen)[:-1]]).astype(np.int64) if W else np.zeros(0, np.int64)
    wlet = np.array([ord(ch) - 97 for w, _, _ in words for ch in w], np.int64)
    wbonus = np.array([b * len(w) for w, b, _ in words], np.float64)
    wcap = np.array([c for _, _, c in words], np.float64)
    pc = np.array([((ord(w[0]) - 97) * 26 + ord(w[1]) - 97) * 26 + ord(w[2]) - 97 for w, _, _ in words], np.int64)
    order = np.argsort(pc, kind="stable")
    pref_words = order.astype(np.int64)
    pref_ptr = np.zeros(26 ** 3 + 1, np.int64)
    np.cumsum(np.bincount(pc, minlength=26 ** 3), out=pref_ptr[1:])
    maxwl = int(wlen.max()) if W else 1
    if W == 0:
        wlet = np.zeros(1, np.int64)
    return pref_ptr, pref_words, wlet, woff, wlen, wbonus, wcap, maxwl


def prepare(cipher):
    c = np.asarray(cipher, np.int64)
    vals, sym = np.unique(c, return_inverse=True)
    k = len(vals)
    occ = np.argsort(sym, kind="stable").astype(np.int64)
    csz = np.bincount(sym, minlength=k).astype(np.int64)
    occ_ptr = np.zeros(k + 1, np.int64)
    np.cumsum(csz, out=occ_ptr[1:])
    prev_s = np.full(k, -1, np.int64)
    prev_g = np.zeros(k, np.int64)
    next_s = np.full(k, -1, np.int64)
    next_g = np.zeros(k, np.int64)
    for i in range(1, k):
        g = int(vals[i] - vals[i - 1])
        if g <= DMAX:
            prev_s[i], prev_g[i] = i - 1, g
            next_s[i - 1], next_g[i - 1] = i, g
    return vals, sym.astype(np.int64), k, occ_ptr, occ, csz, prev_s, prev_g, next_s, next_g


def adjacency_counts(cipher):
    v = sorted(set(cipher))
    gaps = np.diff(v)
    return {f"gap{d}": int((gaps == d).sum()) for d in range(1, DMAX + 1)}


def expected_distinct(theta, n, pinit, eng):
    tot = 0.0
    for L in range(26):
        a = theta * pinit[L]
        m = int(round(n * eng[L]))
        if m > 0:
            tot += float(np.sum(a / (a + np.arange(m))))
    return tot


def est_theta(n, k, pinit, eng):
    lo, hi = 1e-2, 1e7
    for _ in range(80):
        mid = math.sqrt(lo * hi)
        if expected_distinct(mid, n, pinit, eng) < k:
            lo = mid
        else:
            hi = mid
    return math.sqrt(lo * hi)


def stage(order=None, moves=1_000_000, T0=3.0, T1=0.05, pblock=0.0, bmax=6, w=None):
    if w is None:
        w = [0.0, 0.0, 0.0, 0.0]
        w[order - 4] = 1.0
    return {"w": list(map(float, w)), "moves": int(moves), "T0": float(T0), "T1": float(T1), "pblock": float(pblock),
            "bmax": int(bmax)}


DEFAULT = dict(wL=1.0, wC=1.0, wA=1.0, restarts=8, polish=3, gaz=0.0, cribs=0.0,
               stages=[stage(4, 2_000_000, 3.0, 0.05), stage(7, 1_000_000, 1.0, 0.05)])


def _stage_arrays(stages):
    """stage = {"w": [w4, w5, w6, w7], "moves": int, "T0": float, "T1": float, "pblock": float, "bmax": int}"""
    w = np.array([st["w"] for st in stages], float)
    return (w, np.array([int(st["moves"]) for st in stages], np.int64), np.array([st["T0"] for st in stages], float),
            np.array([st["T1"] for st in stages], float), np.array([st.get("pblock", 0.0) for st in stages], float),
            np.array([int(st.get("bmax", 6)) for st in stages], np.int64))


def _TB(M):
    return (M["ctx"], M["tab7"], M["tab6"], M["tab5"], M["tab4"])


def solve(cipher, cfg=None, seed=0, truth=None, init=None):
    """Keyless solve. cfg keys: wL, wC, wA, restarts, stages ([order, moves, T0, T1] per stage), polish, gaz (bonus per letter for
    gazetteer words, cap 3 per word; 0 = off), cribs (bonus per letter for the 4 cribs, cap 1; 0 = off).
    truth: optional plaintext letters (array 0..25 or str) for accuracy."""
    cfg = {**DEFAULT, **(cfg or {})}
    M = lm()
    vals, sym, k, occ_ptr, occ, csz, prev_s, prev_g, next_s, next_g = prepare(cipher)
    n = len(sym)
    pinit, eng = M["pinit"], M["eng"]
    theta = cfg.get("theta") or est_theta(n, k, pinit, eng)
    apL = theta * pinit
    logapL = np.log(apL)
    lgA = np.array([math.lgamma(a) for a in apL])
    words = []
    if cfg["gaz"]:
        words += [(w, cfg["gaz"], 3.0) for w in gazetteer() if w not in CRIBS or not cfg["cribs"]]
    if cfg["cribs"]:
        words += [(w, cfg["cribs"], 1.0) for w in CRIBS]
    pref_ptr, pref_words, wlet, woff, wlen, wbonus, wcap, maxwl = word_tables(words)
    wG = 1.0 if words else 0.0
    rng = np.random.default_rng(seed)
    R = int(cfg["restarts"])
    if init is None:
        init = rng.choice(26, size=(R, k), p=pinit).astype(np.int64)
    else:
        init = np.ascontiguousarray(init, np.int64)
    seeds = rng.integers(1, 2 ** 31 - 1, R).astype(np.int64)
    t0 = time.time()
    common = (sym, n, k, occ_ptr, occ, csz, prev_s, prev_g, next_s, next_g, _TB(M), M["A"], apL, logapL, lgA,
              pref_ptr, pref_words, wlet, woff, wlen, wbonus, wcap, maxwl, cfg["wL"], cfg["wC"], cfg["wA"], wG)
    screen = None
    if cfg.get("screen_restarts"):
        # screened restarts: many cheap first-stage restarts; each result is re-scored under the last stage's
        # objective and only the best `screen_keep` continue through the remaining stages
        R1 = int(cfg["screen_restarts"])
        init1 = rng.choice(26, size=(R1, k), p=pinit).astype(np.int64)
        seeds1 = rng.integers(1, 2 ** 31 - 1, R1).astype(np.int64)
        sw, si, s0, s1, sp, sb = _stage_arrays(cfg["stages"][:1])
        _, maps1, _ = _multi(R1, seeds1, init1, *common, sw, si, s0, s1, sp, sb, 0)
        wlast = np.asarray(cfg["stages"][-1]["w"], float)
        sc1 = np.array([_lmw_full(m_[sym], n, wlast, _TB(M)) * cfg["wL"] +
                        sum(np.array(_components(m_, sym, n, k, csz, prev_s, prev_g, 4, _TB(M), M["A"], apL, logapL,
                                                 lgA, pref_ptr, pref_words, wlet, woff, wlen, wbonus, wcap)[1:])
                            * np.array([cfg["wC"], cfg["wA"], wG])) for m_ in maps1])
        keep = np.argsort(-sc1)[:R]
        init = maps1[keep]
        screen = {"restarts": R1, "kept": int(R), "screen_scores_top": [round(float(x), 1) for x in sc1[keep]]}
        stages = cfg["stages"][1:]
    else:
        stages = cfg["stages"]
    sw, si, s0, s1, sp, sb = _stage_arrays(stages)
    scores, maps, comps = _multi(R, seeds, init, *common, sw, si, s0, s1, sp, sb, int(cfg["polish"]))
    secs = time.time() - t0
    b = int(np.argmax(scores))
    mp = maps[b]
    text = "".join(chr(97 + mp[s]) for s in sym)
    out = {"n": int(n), "k": int(k), "theta": float(theta), "score": float(scores[b]),
           "lm": float(comps[b, 0]), "crp": float(comps[b, 1]), "adj": float(comps[b, 2]), "words": float(comps[b, 3]),
           "lm_per_letter": float(comps[b, 0] / max(1, n - 6)), "text": text,
           "lm7_per_letter": float(_lm_full(mp[sym], n, 7, _TB(M)) / max(1, n - 6)),
           "restart_scores": [round(float(x), 3) for x in scores],
           "restart_agreement": float(np.mean([(maps[r] == mp).mean() for r in range(R) if r != b])) if R > 1 else 1.0,
           "secs": round(secs, 1), "mapping": {int(v): chr(97 + mp[i]) for i, v in enumerate(vals)}}
    if screen:
        out["screen"] = screen
    if cfg.get("return_maps"):  # all final restart maps (H171 neural refinement starts from them)
        out["maps"] = maps.tolist()
        out["restart_full_scores"] = scores.tolist()
    if truth is not None:
        tr = np.array([ord(ch) - 97 for ch in truth]) if isinstance(truth, str) else np.asarray(truth)
        dec = mp[sym]
        out["acc"] = float((dec == tr[:n]).mean())
        # score of the planted mapping (majority truth letter per symbol): search error vs model error
        tm = np.array([np.bincount(tr[:n][sym == s], minlength=26).argmax() for s in range(k)], np.int64)
        tsc = score_map(cipher, tm, cfg, theta=theta)
        out["truth_score"] = tsc["score"]
        out["truth_lm_per_letter"] = tsc["lm_per_letter"]
        out["search_ok"] = bool(out["score"] >= tsc["score"] - 1e-6)
    return out


def score_map(cipher, mp, cfg=None, theta=None):
    """J and its components for a given symbol->letter map (symbols in sorted-value order)."""
    cfg = {**DEFAULT, **(cfg or {})}
    M = lm()
    vals, sym, k, occ_ptr, occ, csz, prev_s, prev_g, next_s, next_g = prepare(cipher)
    n = len(sym)
    theta = theta or est_theta(n, k, M["pinit"], M["eng"])
    apL = theta * M["pinit"]
    words = []
    if cfg["gaz"]:
        words += [(w, cfg["gaz"], 3.0) for w in gazetteer() if w not in CRIBS or not cfg["cribs"]]
    if cfg["cribs"]:
        words += [(w, cfg["cribs"], 1.0) for w in CRIBS]
    pref_ptr, pref_words, wlet, woff, wlen, wbonus, wcap, maxwl = word_tables(words)
    mp = np.asarray(mp, np.int64)
    _, CRP, ADJ, G = _components(mp, sym, n, k, csz, prev_s, prev_g, 4, _TB(M),
                                 M["A"], apL, np.log(apL), np.array([math.lgamma(a) for a in apL]),
                                 pref_ptr, pref_words, wlet, woff, wlen, wbonus, wcap)
    LM = float(_lmw_full(mp[sym], n, np.asarray(cfg["stages"][-1]["w"], float), _TB(M)))
    wG = 1.0 if words else 0.0
    return {"score": cfg["wL"] * LM + cfg["wC"] * CRP + cfg["wA"] * ADJ + wG * G, "lm": LM, "crp": CRP,
            "adj": ADJ, "words": G, "lm_per_letter": LM / max(1, n - 6),
            "lm7_per_letter": float(_lm_full(mp[sym], n, 7, _TB(M)) / max(1, n - 6))}


# ============================================================================================ synthetic
_HO = None


def heldout():
    """Held-out period books (never in the LM): [(record, letters)], and one stream of their word initials."""
    global _HO
    if _HO is None:
        from beale.keyless_lm import heldout_books
        bk = [(b, L, I) for b, L, I in heldout_books() if len(L) >= 20000]
        _HO = ([(b, L) for b, L, _ in bk], np.concatenate([I for _, _, I in bk]).astype(np.int64))
    return _HO


_NAMES = None


def names_pool():
    global _NAMES
    if _NAMES is None:
        from beale import b3_fabrication_model as F
        _NAMES = (F.NAMES.astype(np.int64), F.NMAX, F.N_LISTS)
    return _NAMES


def names_with_cribs(rng, n):
    """A names-and-residences list (b3_fabrication_model vocabulary) that contains each crib at least once:
    one entry lives in 'bedford county virginia', one party is a Buford."""
    from beale import b3_fabrication_model as F
    ch = lambda xs: xs[int(rng.integers(len(xs)))]  # noqa: E731
    entries = []
    while sum(map(len, entries)) < n + 200:
        first, last = ch(F.GIVEN_M), ch(F.SURNAMES)
        rel = ch(F.RELS)
        rf = ch(F.GIVEN_F) if rel in ("wife", "mother", "sister", "daughter") else ch(F.GIVEN_M)
        place = ch(F.COUNTIES)
        style = int(rng.integers(3))
        if style == 0:
            e = first + last + rel + rf + last + place + "county" + ch(F.STATES)
        elif style == 1:
            e = first + last + "of" + place + "county"
        else:
            e = first + last + rel + rf + place
        entries.append(e)
    i, j = rng.choice(min(len(entries), max(2, (n // 40))), 2, replace=False)
    entries[i] = ch(F.GIVEN_M) + ch(F.SURNAMES) + "ofbedfordcountyvirginia"
    entries[j] = ch(F.GIVEN_M) + "buford" + ch(F.RELS) + ch(F.GIVEN_F) + "buford" + ch(F.COUNTIES)
    t = "".join(entries)[:n]
    return np.frombuffer(t.encode(), np.uint8).astype(np.int64) - 97


def plaintext(rng, n, kind):
    if kind == "prose":
        books, _ = heldout()
        L = books[int(rng.integers(len(books)))][1]
        s = int(rng.integers(len(L) // 20, len(L) - n))
        return L[s:s + n].astype(np.int64)
    if kind == "names":
        P, NMAX, NL = names_pool()
        j = int(rng.integers(NL))
        return P[j * NMAX: j * NMAX + n].copy()
    if kind == "names_cribs":
        return names_with_cribs(rng, n)
    raise ValueError(kind)


def encode(rng, plain, K, alpha, slip=0.005):
    """Book-cipher encoding with a random held-out key of K words. For each plaintext letter the encoder
    re-uses one of the letter's homophones already used (chosen in proportion to past use) or, with weight
    alpha (the same for every letter, unlike the solver's model), takes a new key position with that initial
    uniformly at random. No position with that initial: a random position (an encoder error). Then Beale-like
    slips (number +-1) at rate `slip`. alpha = inf is uniform choice."""
    _, I = heldout()
    s = int(rng.integers(0, len(I) - K))
    key = I[s:s + K]
    pos = [list(np.nonzero(key == c)[0] + 1) for c in range(26)]
    used = [[] for _ in range(26)]      # used positions, with repetition (CRP tables by count)
    c = np.empty(len(plain), np.int64)
    for i, ch in enumerate(plain):
        P = pos[ch]
        if not P:
            c[i] = int(rng.integers(1, K + 1))
            continue
        if not np.isfinite(alpha):  # uniform choice among the letter's key positions
            c[i] = P[int(rng.integers(len(P)))]
            continue
        U = used[ch]
        su = set(U)
        nu = len(su)
        if nu < len(P) and (not U or rng.random() < alpha / (alpha + len(U))):
            fresh = [x for x in P if x not in su] if nu else P
            x = fresh[int(rng.integers(len(fresh)))]
        else:
            x = U[int(rng.integers(len(U)))]
        U.append(x)
        c[i] = x
    sl = rng.random(len(c)) < slip
    c[sl] = np.clip(c[sl] + rng.choice([-1, 1], sl.sum()), 1, K)
    return c


def _ratio(n, K, alpha, kind, rng, reps):
    return float(np.mean([len(set(encode(rng, plaintext(rng, n, kind), K, alpha).tolist())) / n
                          for _ in range(reps)]))


def tune_encoder(n, ratio, kind, seed=0, reps=6):
    """Key length K = 1.6 n (B3's density: 975 / 618), raised if uniform choice cannot reach the ratio; then
    the re-use concentration alpha is tuned (bisection on log alpha) to give the target distinct-symbol ratio."""
    rng = np.random.default_rng(seed)
    K = int(1.6 * n)
    while _ratio(n, K, np.inf, kind, rng, reps) < ratio + 0.01:
        K = int(K * 1.25)
    lo, hi = -6.0, 9.0
    for _ in range(14):
        mid = (lo + hi) / 2
        if _ratio(n, K, math.exp(mid), kind, rng, reps) < ratio:
            lo = mid
        else:
            hi = mid
    return K, math.exp((lo + hi) / 2)


_ENC_CACHE = {}


def synth_cipher(n, ratio, kind, seed):
    """A synthetic book cipher of length n whose distinct-symbol ratio is close to `ratio`."""
    key = (n, ratio, "prose" if kind == "names_cribs" else kind)
    if key not in _ENC_CACHE:
        f = OUT / "encoder_cache.json"
        cache = json.loads(f.read_text()) if f.exists() else {}
        ck = f"{key[0]}_{key[1]}_{key[2]}"
        if ck not in cache:
            cache[ck] = tune_encoder(n, ratio, key[2], seed=7919 * n + int(ratio * 1000))
            f.write_text(json.dumps(cache, indent=1))
        _ENC_CACHE[key] = tuple(cache[ck])
    K, alpha = _ENC_CACHE[key]
    rng = np.random.default_rng(seed)
    for _ in range(200):  # redraw until the distinct-symbol ratio is within +-0.02 of the target
        p = plaintext(rng, n, kind)
        c = encode(rng, p, int(K), alpha)
        if abs(len(set(c.tolist())) / n - ratio) <= 0.02:
            break
    return c, p, int(K)


# ============================================================================================ fabricated
def fabricated(tag="B3", N=200, seed=11):
    """Sequences from the fitted fabrication model F (beale/b3_fabrication_model.py): its importance-
    sampling ABC posterior at eps = 2.5 (as in that module's posterior-predictive checks), resampled by
    weight; one sequence per posterior draw. Cached in data/derived/keyless_b3/fab_<tag>.npy."""
    f = OUT / f"fab_{tag}.npy"
    if f.exists():
        return np.load(f)
    from beale import b3_fabrication_model as F
    C = S.load_ciphers()
    target = C["B3"] if tag == "B3" else C["B1"][206:]
    N_ref = F.N_REF if tag == "B3" else F.N_REF // 2
    N_is = F.N_IS if tag == "B3" else F.N_IS // 2
    Lmax = 2000 if tag == "B3" else 3500
    n = len(target)
    obs = F.stat_vec(np.asarray(target, np.int64))
    models = F.MAIN
    tables = {m: F.build_table(m, N_ref, n, seed=1000 + 17 * list(F.MODELS).index(m), Lmax=Lmax, tag=tag)
              for m in models}
    abc = F.Abc(tables, obs, F.FIT_IDX)
    d = abc.dist(obs)
    loc, _ = abc.nearest_of(d, models.index("F"), 2000)
    U, TH, X, w = F.is_draws("F", tables["F"][0][loc], N_is, n, Lmax, tag,
                             seed=5000 + 17 * list(F.MODELS).index("F"), abc=abc, obs=obs)
    D = abc.dist_X(X, obs)
    eps = 2.5
    acc = np.where(D < eps)[0]
    while len(acc) < 100:
        eps += 0.25
        acc = np.where(D < eps)[0]
    rng = np.random.default_rng(seed)
    pick = acc[rng.choice(len(acc), N, p=w[acc] / w[acc].sum())]
    seqs = F.simulate_stats("F", TH[pick], rng, n, seqs=True)
    OUT.mkdir(parents=True, exist_ok=True)
    np.save(f, seqs)
    (OUT / f"fab_{tag}.json").write_text(json.dumps({"eps": eps, "n_accepted": int(len(acc)), "N": N,
                                                     "distinct_ratio": [float(len(set(s)) / n) for s in seqs]}))
    return seqs


# ============================================================================================ word coverage
_DICT = None


def dictionary():
    """Words of >= 3 letters seen >= 10 times in the 31-book period corpus (pre-1890 prose)."""
    global _DICT
    if _DICT is None:
        import re
        from collections import Counter
        from beale.ngram import strip_gutenberg
        cnt = Counter()
        for f in sorted((ROOT / "data/corpus/gutenberg").glob("pg*.txt")):
            if f.name == "pg4300.txt":
                continue
            cnt.update(re.findall(r"[a-z]+", strip_gutenberg(f.read_text(errors="ignore")).lower()))
        _DICT = {w for w, c in cnt.items() if len(w) >= 3 and c >= 10}
    return _DICT


def word_coverage(text, maxlen=16):
    """Share of letters inside dictionary words of >= 3 letters under the segmentation that maximizes it."""
    V = dictionary()
    n = len(text)
    best = [0] * (n + 1)
    for i in range(1, n + 1):
        b = best[i - 1]
        for L in range(3, min(maxlen, i) + 1):
            if text[i - L:i] in V and best[i - L] + L > b:
                b = best[i - L] + L
        best[i] = b
    return best[n] / max(1, n)


# ============================================================================================ jobs
def frozen():
    f = OUT / "frozen_config.json"
    return json.loads(f.read_text()) if f.exists() else None


def _seed(s):
    import zlib
    return zlib.crc32(s.encode()) % (2 ** 31)


def jobs(phase):
    J = []
    if phase == "speed":
        for n, r in ((763, 0.24), (618, 0.43)):
            J.append({"id": f"speed_{n}_{r}", "kind": "prose", "n": n, "ratio": r, "rep": 0, "cfg": {}})
    elif phase == "tune":
        S0 = [stage(4, 2_000_000, 3.0), stage(7, 1_000_000, 1.0)]
        grid = {"ref": {"stages": S0},
                "noadj": {"stages": S0, "wA": 0.0},
                "wC2": {"stages": S0, "wC": 2.0},
                "blocks": {"stages": [stage(4, 2_000_000, 3.0, pblock=0.1), stage(7, 2_000_000, 1.5, pblock=0.2)]},
                "screen32": {"stages": S0, "screen_restarts": 32, "restarts": 4},
                "screen64": {"stages": S0, "screen_restarts": 64, "restarts": 8}}
        for tag, g in grid.items():
            for kind, n, r in (("prose", 763, 0.24), ("prose", 500, 0.30), ("prose", 618, 0.43), ("names", 618, 0.43)):
                for rep in range(3):
                    J.append({"id": f"tune_{tag}_{kind}_{n}_{r}_{rep}", "kind": kind, "n": n, "ratio": r,
                              "rep": rep, "cfg": g, "tag": tag})
    elif phase == "tune_words":
        for gz in (0.0, 0.25, 0.5, 1.0):
            for rep in range(6):
                J.append({"id": f"tunew_gaz{gz}_{rep}", "kind": "names", "n": 618, "ratio": 0.43, "rep": rep,
                          "cfg": {"gaz": gz}, "use_frozen": True})
        for cr in (0.0, 0.5, 1.0, 2.0):
            for rep in range(6):
                J.append({"id": f"tunew_crib{cr}_{rep}", "kind": "names_cribs", "n": 618, "ratio": 0.43,
                          "rep": rep, "cfg": {"cribs": cr}, "use_frozen": True})
    elif phase == "b2":
        for n in (763, 618, 314):
            for rep in range(3):
                J.append({"id": f"b2_{n}_{rep}", "target": "B2", "n": n, "rep": rep, "use_frozen": True})
            for rep in range(10):
                J.append({"id": f"b2shuf_{n}_{rep}", "target": "B2", "n": n, "rep": rep, "shuffle": True,
                          "use_frozen": True})
    elif phase == "curve":
        for n in (300, 400, 500, 618, 700, 800):
            for r in (0.30, 0.43, 0.55, 0.68):
                for rep in range(3):
                    J.append({"id": f"curve_prose_{n}_{r}_{rep}", "kind": "prose", "n": n, "ratio": r, "rep": rep,
                              "use_frozen": True})
                for rep in range(2):
                    J.append({"id": f"curve_names_{n}_{r}_{rep}", "kind": "names", "n": n, "ratio": r,
                              "rep": rep, "use_frozen": True})
                for rep in range(2):
                    J.append({"id": f"curve_shuf_{n}_{r}_{rep}", "kind": "prose", "n": n, "ratio": r,
                              "rep": rep, "shuffle": True, "use_frozen": True})
    elif phase == "power":  # B3-shaped positive controls for each configuration
        for conf in CONFIGS:
            kinds = ("prose", "names_cribs") if conf == "cribs" else ("prose", "names")
            for kind in kinds:
                for rep in range(10):
                    J.append({"id": f"power_{conf}_{kind}_{rep}", "kind": kind, "n": 618, "ratio": 0.426,
                              "rep": rep, "conf": conf, "use_frozen": True})
        for kind in ("prose", "names"):
            for rep in range(8):
                J.append({"id": f"power_b1p2_{kind}_{rep}", "kind": kind, "n": 314, "ratio": 0.685,
                          "rep": rep, "conf": "base", "use_frozen": True})
    elif phase == "null":
        for conf in CONFIGS:
            for rep in range(30):
                J.append({"id": f"null_{conf}_shufB3_{rep}", "target": "B3", "shuffle": True, "rep": rep,
                          "conf": conf, "use_frozen": True})
                J.append({"id": f"null_{conf}_fabB3_{rep}", "target": "fabB3", "rep": rep, "conf": conf,
                          "use_frozen": True})
        for rep in range(20):
            J.append({"id": f"null_base_shufB1P2_{rep}", "target": "B1P2", "shuffle": True, "rep": rep,
                      "conf": "base", "use_frozen": True})
            J.append({"id": f"null_base_fabB1P2_{rep}", "target": "fabB1P2", "rep": rep, "conf": "base",
                      "use_frozen": True})
    elif phase == "target":
        for conf in CONFIGS:
            for rep in range(2):
                J.append({"id": f"target_{conf}_B3_{rep}", "target": "B3", "rep": rep, "conf": conf,
                          "use_frozen": True})
        for rep in range(2):
            J.append({"id": f"target_base_B1P2_{rep}", "target": "B1P2", "rep": rep, "conf": "base",
                      "use_frozen": True})
    return J


CONFIGS = ("base", "gaz", "cribs")


def job_cfg(job):
    cfg = {}
    if job.get("use_frozen"):
        fz = frozen()
        if fz is None:
            raise SystemExit("frozen_config.json missing: run and freeze the tuning first")
        cfg.update(fz["base"])
        conf = job.get("conf", "base")
        if conf != "base":
            cfg.update(fz[conf])
    cfg.update(job.get("cfg", {}))
    return cfg


def run_job(job):
    cfg = job_cfg(job)
    seed = _seed(job["id"])
    rng = np.random.default_rng(seed)
    C = S.load_ciphers()
    truth = None
    rec = {"id": job["id"], "job": job, "cfg": cfg}
    if "target" in job:
        t = job["target"]
        if t == "B2":
            from beale.b2_plaintext import LETTERS
            c = np.asarray(C["B2"][:job["n"]], np.int64)
            truth = np.array([ord(x) - 97 for x in LETTERS[:job["n"]]])
        elif t == "B3":
            c = np.asarray(C["B3"], np.int64)
        elif t == "B1P2":
            c = np.asarray(C["B1"][206:], np.int64)
        elif t in ("fabB3", "fabB1P2"):
            c = fabricated(t[3:])[job["rep"]].astype(np.int64)
        else:
            raise ValueError(t)
        if job.get("shuffle"):
            perm = rng.permutation(len(c))
            c = c[perm]
            truth = truth[perm] if truth is not None else None
    else:
        cseed = _seed(f"{job['id'].split('_')[0]}_{job['kind']}_{job['n']}_{job['ratio']}_{job['rep']}")  # same cipher for every config
        c, p, K = synth_cipher(job["n"], job["ratio"], job["kind"], cseed)
        rec["K"] = int(K)
        truth = p
        if job.get("shuffle"):
            perm = rng.permutation(len(c))
            c, truth = c[perm], None
    rec["n"], rec["k"] = int(len(c)), int(len(set(c.tolist())))
    rec["adjacent_pairs"] = adjacency_counts(c.tolist())
    r = solve(c.tolist(), cfg, seed=seed, truth=truth)
    r.pop("mapping", None)
    rec.update(r)
    rec["coverage"] = word_coverage(r["text"])
    if truth is not None:
        rec["truth_text"] = "".join(chr(97 + x) for x in truth)
    return rec


# Pre-registered decision rule (fixed in code before any null or target run):
#   statistic   S = order-7 log-likelihood per scored letter (nats) of the solver's best decode (lm7_per_letter)
#   tests       4: B3 under the configurations base, gaz, cribs; B1 part 2 under base
#   family-wise alpha 0.01 -> per-test alpha 0.0025 (Bonferroni) -> one-sided z* = 2.807
#   threshold   per configuration: the largest of (mean + z* sd) over its two nulls (shuffled, fabrication-
#               model), and of every single null run (so a pass must beat all null runs as well)
#   power       share of B3-shaped genuine synthetic controls (prose; names lists) with S above the threshold
STAT = "lm7_per_letter"
ZSTAR = 2.807


def freeze_thresholds():
    """Write data/derived/keyless_b3/thresholds.json from the null and power phases (refuses to overwrite)."""
    f = OUT / "thresholds.json"
    if f.exists():
        raise SystemExit(f"{f} exists; thresholds are frozen")
    nulls, power = {}, {}
    for r in load_runs("null"):
        j = r["job"]
        key = (j["conf"], "B1P2" if "B1P2" in j["target"] else "B3")
        kind = "shuffled" if j.get("shuffle") else "fabricated"
        nulls.setdefault(key, {}).setdefault(kind, []).append(r[STAT])
    for r in load_runs("power"):
        j = r["job"]
        key = (j["conf"], "B1P2" if j["n"] == 314 else "B3")
        power.setdefault(key, {}).setdefault(j["kind"], []).append(r[STAT])
    out = {"rule": {"statistic": STAT, "tests": 4, "family_alpha": 0.01, "z_star": ZSTAR,
                    "threshold": "max over nulls of (mean + z* sd) and of every null run"},
           "frozen_at": time.strftime("%Y-%m-%d %H:%M"), "tests": {}}
    for key, d in nulls.items():
        conf, tgt = key
        parts = {}
        thr = -1e9
        for kind, v in d.items():
            v = np.asarray(v, float)
            parts[kind] = {"n": int(len(v)), "mean": float(v.mean()), "sd": float(v.std(ddof=1)),
                           "max": float(v.max()), "mean_plus_zstar_sd": float(v.mean() + ZSTAR * v.std(ddof=1))}
            thr = max(thr, parts[kind]["mean_plus_zstar_sd"], parts[kind]["max"])
        pw = {kind: {"n": len(v), "power": float(np.mean(np.asarray(v) > thr)), "median": float(np.median(v))}
              for kind, v in power.get(key, {}).items()}
        out["tests"][f"{conf}|{tgt}"] = {"threshold": thr, "nulls": parts, "control_power": pw}
    f.write_text(json.dumps(out, indent=1))
    return out


def half_agreement(cipher, cfg, seed):
    """A2 analogue for a keyless solve: solve the first and second halves independently (no shared parameter)
    and return the share of symbols occurring in both halves that the two solutions map to the same letter."""
    c = list(cipher)
    h = len(c) // 2
    a = solve(c[:h], cfg, seed=seed)["mapping"]
    b = solve(c[h:], cfg, seed=seed + 1)["mapping"]
    shared = sorted(set(a) & set(b))
    return {"shared_symbols": len(shared),
            "agreement": float(np.mean([a[v] == b[v] for v in shared])) if shared else float("nan")}


def a2_test(cipher, cfg, n_null=20, seed=0):
    """Agreement of independently solved halves, against the same statistic on order-shuffled copies.
    Run only for a target that passes A1 (acceptance rule, triage order)."""
    rng = np.random.default_rng(seed)
    real = half_agreement(cipher, cfg, seed)
    null = [half_agreement(list(rng.permutation(cipher)), cfg, seed + 10 + i)["agreement"] for i in range(n_null)]
    z = (real["agreement"] - np.mean(null)) / (np.std(null, ddof=1) + 1e-12)
    return {**real, "null": null, "z": float(z), "pass": bool(z >= 3.0)}


def done_ids(phase):
    ids = set()
    for f in RUNS.glob(f"{phase}.w*.jsonl"):
        for ln in f.read_text().splitlines():
            if ln.strip():
                try:
                    ids.add(json.loads(ln)["id"])
                except ValueError:
                    pass
    return ids


def load_runs(phase):
    out = []
    for f in sorted(RUNS.glob(f"{phase}.w*.jsonl")):
        for ln in f.read_text().splitlines():
            if ln.strip():
                try:
                    out.append(json.loads(ln))
                except ValueError:
                    pass
    return out


def run_phase(phase, worker, nworkers):
    RUNS.mkdir(parents=True, exist_ok=True)
    if phase == "target" and not (OUT / "thresholds.json").exists():
        raise SystemExit("thresholds.json missing: run the null and power phases and freeze the thresholds first")
    J = jobs(phase)
    done = done_ids(phase)
    out = RUNS / f"{phase}.w{worker}.jsonl"
    mine = [j for i, j in enumerate(J) if i % nworkers == worker and j["id"] not in done]
    print(f"[{phase} w{worker}] {len(mine)} jobs to do ({len(J)} in phase, {len(done)} done)", flush=True)
    for j in mine:
        if (OUT / "STOP").exists():
            print("STOP file found", flush=True)
            return
        t0 = time.time()
        rec = run_job(j)
        rec["wall"] = round(time.time() - t0, 1)
        rec["t"] = time.strftime("%Y-%m-%d %H:%M:%S")
        with open(out, "a") as f:
            f.write(json.dumps(rec) + "\n")
        msg = f"acc {rec['acc']:.3f} " if "acc" in rec else ""
        print(f"[{phase} w{worker}] {j['id']}: {msg}lm/letter {rec['lm_per_letter']:.3f} score {rec['score']:.1f} "
              f"k {rec['k']} {rec['wall']:.0f}s  {rec['text'][:60]}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "report", "fab", "freeze"])
    ap.add_argument("phase", nargs="?")
    ap.add_argument("--worker", type=int, default=0)
    ap.add_argument("--nworkers", type=int, default=1)
    a = ap.parse_args()
    if a.cmd == "run":
        run_phase(a.phase, a.worker, a.nworkers)
    elif a.cmd == "freeze":
        print(json.dumps(freeze_thresholds(), indent=1))
    elif a.cmd == "fab":
        for tag in ("B3", "B1P2"):
            x = fabricated(tag)
            print(tag, x.shape, np.mean([len(set(s)) / len(s) for s in x]))
    else:
        from beale.keyless_report import report
        report()
