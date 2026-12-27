"""M8.23 prototype: partial-key ("wildcard") annealing. Synthetic B3-shaped controls only; B3 is never scored.

Diagnosis it targets (data/derived/keyless_next/basin, seed): wrong symbols poison every order-7 window around
them, so correct symbols near them are "repaired" into wrong ones (a 70%-correct map re-anneals to ~55%), while
a few exactly-correct anchors clamped in place let the ordinary schedule finish (10% of symbols -> 0.83 prose).

Objective over partial maps m: symbol -> {a..z, unassigned}:
    JW = sum_t>=6 [ unassigned(t) ? h : ln P_o(c_t | longest run of assigned letters before t, <= 6) ]
         + CRP over assigned symbols + hC per unassigned symbol + ADJ over pairs with both ends assigned
P_o is the order-o model (o = 1 + run length; orders 1-3 from keyless_lm's low tables, 4-7 as in keyless_b3);
this is Nuhn, Schamper & Ney's (2014) back-off rest cost, used inside annealing instead of a beam. A symbol
can leave the key (become unassigned), which removes its letters from every context instead of forcing a guess.

Pipeline (exp "wild"): R chains from the all-unassigned map, Metropolis over 27 values, T 1 -> 0.05; the best
partial map's assigned symbols are scored for precision against the planted map, then clamped and the rest
completed with M8.9's schedule (keyless_next_proto.complete).

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.keyless_next_wild [--reps 0,1,2] [--worker i --nworkers 2]
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit, prange

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import keyless_b3 as K  # noqa: E402
from beale import keyless_next_proto as X  # noqa: E402
from beale.keyless_b3 import _lp, _crp_L  # noqa: E402
from beale.keyless_next_proto import _collect, _set  # noqa: E402

U = 26  # unassigned
_LO = None


# held-out cross-entropy of orders 1..7 (bits per letter, results/keyless_b3.md); PEN[L] = beta * (H_{L+1} - H_7)
# in nats charges a letter scored with only L assigned letters of context for the information it lacks
HBITS = np.array([4.18, 3.64, 3.25, 2.84, 2.49, 2.24, 2.10])


def pen(beta):
    return beta * (HBITS - HBITS[6]) * math.log(2)


def low_tables():
    global _LO
    if _LO is None:
        from beale.keyless_lm import LM7
        L = LM7()
        _LO = tuple(np.log(np.maximum(L.low[n], 1e-30)).astype(np.float64) for n in (1, 2, 3))
    return _LO


@njit(cache=True)
def _lpw(text, t, TB, LO1, LO2, LO3, h, PEN):
    c = text[t]
    if c == 26:
        return h
    L = 0
    while L < 6 and text[t - 1 - L] != 26:
        L += 1
    code = 0
    for j in range(t - L, t + 1):
        code = code * 26 + text[j]
    if L == 6:
        return _lp(code, 7, TB)
    if L == 5:
        return _lp(code, 6, TB) - PEN[5]
    if L == 4:
        return _lp(code, 5, TB) - PEN[4]
    if L == 3:
        return _lp(code, 4, TB) - PEN[3]
    if L == 2:
        return LO3[code] - PEN[2]
    if L == 1:
        return LO2[code] - PEN[1]
    return LO1[code] - PEN[0]


@njit(cache=True)
def _wsum(text, starts, m, TB, LO1, LO2, LO3, h, PEN):
    s = 0.0
    for a in range(m):
        s += _lpw(text, starts[a], TB, LO1, LO2, LO3, h, PEN)
    return s


@njit(cache=True)
def _JW(mp, sym, n, k, csz, prev_s, prev_g, TB, A, apL, logapL, lgA, LO1, LO2, LO3, h, PEN, hC):
    text = np.empty(n, np.int64)
    for i in range(n):
        text[i] = mp[sym[i]]
    LM = 0.0
    for t in range(6, n):
        LM += _lpw(text, t, TB, LO1, LO2, LO3, h, PEN)
    nL = np.zeros(26)
    kL = np.zeros(26)
    nu = 0
    for s in range(k):
        if mp[s] == 26:
            nu += 1
        else:
            nL[mp[s]] += csz[s]
            kL[mp[s]] += 1
    CRP = hC * nu
    for L in range(26):
        CRP += _crp_L(kL[L], nL[L], apL[L], logapL[L], lgA[L])
    ADJ = 0.0
    for s in range(k):
        p = prev_s[s]
        if p >= 0 and mp[p] != 26 and mp[s] != 26:
            ADJ += A[prev_g[s], mp[p], mp[s]]
    return LM + CRP + ADJ


@njit(cache=True)
def _dcrpw(s, old, new, nL, kL, csz, apL, logapL, lgA, hC):
    c = csz[s]
    d = 0.0
    if old == 26:
        d -= hC
    else:
        d += (_crp_L(kL[old] - 1, nL[old] - c, apL[old], logapL[old], lgA[old])
              - _crp_L(kL[old], nL[old], apL[old], logapL[old], lgA[old]))
    if new == 26:
        d += hC
    else:
        d += (_crp_L(kL[new] + 1, nL[new] + c, apL[new], logapL[new], lgA[new])
              - _crp_L(kL[new], nL[new], apL[new], logapL[new], lgA[new]))
    return d


@njit(cache=True)
def _dadjw(s, old, new, mp, prev_s, prev_g, next_s, next_g, A):
    d = 0.0
    p = prev_s[s]
    if p >= 0 and mp[p] != 26:
        if new != 26:
            d += A[prev_g[s], mp[p], new]
        if old != 26:
            d -= A[prev_g[s], mp[p], old]
    q = next_s[s]
    if q >= 0 and mp[q] != 26:
        if new != 26:
            d += A[next_g[s], new, mp[q]]
        if old != 26:
            d -= A[next_g[s], old, mp[q]]
    return d


@njit(cache=True)
def _wchain(mp, free, nfree, allow_u, T0, T1, nmoves, seed, sym, n, k, occ_ptr, occ, csz, prev_s, prev_g, next_s, next_g, TB, A, apL,
            logapL, lgA, LO1, LO2, LO3, h, PEN, hC, best_map):
    np.random.seed(seed)
    text = np.empty(n, np.int64)
    for i in range(n):
        text[i] = mp[sym[i]]
    nL = np.zeros(26)
    kL = np.zeros(26)
    for s in range(k):
        if mp[s] != 26:
            nL[mp[s]] += csz[s]
            kL[mp[s]] += 1
    cur = _JW(mp, sym, n, k, csz, prev_s, prev_g, TB, A, apL, logapL, lgA, LO1, LO2, LO3, h, PEN, hC)
    best = cur
    best_map[:] = mp
    stamp = np.zeros(n, np.int64)
    starts = np.empty(7 * n, np.int64)
    tick = 0
    for it in range(nmoves):
        T = T0 + (T1 - T0) * it / nmoves
        s = free[np.random.randint(nfree)]
        old = mp[s]
        if allow_u:
            new = np.random.randint(26)
            if new >= old:
                new += 1
        else:
            new = np.random.randint(25)
            if new >= old:
                new += 1
        tick += 1
        m = _collect(s, occ_ptr, occ, n, stamp, tick, starts)
        d0 = _wsum(text, starts, m, TB, LO1, LO2, LO3, h, PEN)
        _set(s, new, text, occ_ptr, occ)
        d = (_wsum(text, starts, m, TB, LO1, LO2, LO3, h, PEN) - d0
             + _dcrpw(s, old, new, nL, kL, csz, apL, logapL, lgA, hC)
             + _dadjw(s, old, new, mp, prev_s, prev_g, next_s, next_g, A))
        if d > 0.0 or (T > 0.0 and np.random.random() < math.exp(d / T)):
            c = csz[s]
            if old != 26:
                nL[old] -= c
                kL[old] -= 1
            if new != 26:
                nL[new] += c
                kL[new] += 1
            mp[s] = new
            cur += d
            if cur > best:
                best = cur
                best_map[:] = mp
        else:
            _set(s, old, text, occ_ptr, occ)
    return cur, best


@njit(parallel=True, cache=True)
def _wchains(MP, free, nfree, allow_u, T0, T1, nmoves, seeds, sym, n, k, occ_ptr, occ, csz, prev_s, prev_g, next_s, next_g, TB, A, apL,
             logapL, lgA, LO1, LO2, LO3, h, PEN, hC, BEST):
    R = MP.shape[0]
    best = np.empty(R)
    for r in prange(R):
        _, b = _wchain(MP[r], free, nfree, allow_u, T0, T1, nmoves, seeds[r], sym, n, k, occ_ptr, occ, csz, prev_s, prev_g, next_s, next_g,
                       TB, A, apL, logapL, lgA, LO1, LO2, LO3, h, PEN, hC, BEST[r])
        best[r] = b
    return best


def wild(P, h, hC, beta=0.0, R=4, moves=2_000_000, T0=1.0, T1=0.05, seed=0, free=None):
    """free=None: every symbol may take any of the 27 values. free=array: only those symbols move, among the
    26 letters (they start from pinit-random letters); every other symbol stays unassigned."""
    LO = low_tables()
    MP = np.full((R, P.k), U, np.int64)
    allow_u = free is None
    if free is None:
        free = np.arange(P.k, dtype=np.int64)
    else:
        free = np.asarray(free, np.int64)
        MP[:, free] = np.random.default_rng(seed + 11).choice(26, size=(R, len(free)), p=P.pinit)
    BEST = MP.copy()
    seeds = np.random.default_rng(seed).integers(1, 2 ** 31 - 1, R).astype(np.int64)
    best = _wchains(MP, free, len(free), allow_u, T0, T1, int(moves), seeds, P.sym, P.n, P.k, P.occ_ptr, P.occ, P.csz, P.prev_s, P.prev_g,
                    P.next_s, P.next_g, P.TB, P.A, P.apL, P.logapL, P.lgA, *LO, h, pen(beta), hC, BEST)
    return BEST, best


def JW(P, mp, h, hC, beta=0.0):
    LO = low_tables()
    return _JW(np.asarray(mp, np.int64), P.sym, P.n, P.k, P.csz, P.prev_s, P.prev_g, P.TB, P.A, P.apL, P.logapL,
               P.lgA, *LO, h, pen(beta), hC)


def crp_per_symbol(P, mp):
    """CRP of a full map divided by k (used as hC, the CRP charge for an unassigned symbol)."""
    return (X._J(np.asarray(mp, np.int64), *P.st(), 7, X.NOFLOOR, 0.0, 1.0, 0.0)) / P.k


def exp_wild(reps, worker, nworkers, hs=(-1.9, -2.3, -2.7)):
    jobs = [(kind, rep, h) for kind in ("prose", "names") for rep in reps for h in hs]
    done = X._done("wild")
    for i, (kind, rep, h) in enumerate(jobs):
        jid = f"wild_{kind}_{rep}_{h}"
        if i % nworkers != worker or jid in done:
            continue
        c, p = X.control(kind, rep)
        P = X.Prob(c, p)
        seed = K._seed(jid)
        t0 = time.time()
        # hC from a quick order-4 map (no truth used)
        rng = np.random.default_rng(seed)
        init = rng.choice(26, size=(2, P.k), p=P.pinit).astype(np.int64)
        _, _, B4, _ = X.run_chains(P, init, 3.0, 0.05, 1_000_000, seed=seed + 1, order=4)
        hC = float(np.mean([crp_per_symbol(P, m) for m in B4]))
        BEST, best = wild(P, h, hC, seed=seed + 2)
        b = int(np.argmax(best))
        pm = BEST[b]
        asg = pm != U
        prec = float((pm[asg] == P.tmap[asg]).mean()) if asg.any() else float("nan")
        cov = float(asg[P.sym].mean())
        # truth-referenced checks of the objective: planted map, and planted map with 30% of symbols unassigned
        tm30 = P.tmap.copy()
        tm30[np.random.default_rng(seed + 9).random(P.k) < 0.3] = U
        jw = {"found": float(best[b]), "truth_full": float(JW(P, P.tmap, h, hC)),
              "truth_70pct_rest_unassigned": float(JW(P, tm30, h, hC)), "all_unassigned": float(
                  JW(P, np.full(P.k, U, np.int64), h, hC))}
        clamp = np.nonzero(asg)[0]
        mp, J, _, _ = X.complete(P, clamp, pm[clamp], seed + 3)
        rec = {"id": jid, "kind": kind, "rep": rep, "h": h, "hC": hC, "n_assigned": int(asg.sum()),
               "pos_assigned": cov, "precision_assigned": prec,
               "precision_per_chain": [float((m[m != U] == P.tmap[m != U]).mean()) if (m != U).any() else None
                                       for m in BEST],
               "JW": jw, "acc_after_completion": P.acc(mp), "J_after": J, "J_truth": P.J(P.tmap),
               "secs": round(time.time() - t0, 1)}
        X._write("wild", rec)
        print(jid, rec["n_assigned"], round(cov, 3), round(prec, 3), round(rec["acc_after_completion"], 3),
              json.dumps({k: round(v, 1) for k, v in jw.items()}), flush=True)


def exp_freqsub(reps, worker, nworkers, fracs=(0.1, 0.2)):
    """Reduced problem: anneal only the most frequent symbols (share f of k), every other symbol a wildcard,
    letters scored with back-off contexts; precision of the result, then clamp + complete (M8.9 schedule)."""
    jobs = [(kind, rep, f) for kind in ("prose", "names") for rep in reps for f in fracs]
    done = X._done("freqsub")
    for i, (kind, rep, f) in enumerate(jobs):
        jid = f"freqsub_{kind}_{rep}_{f}"
        if i % nworkers != worker or jid in done:
            continue
        c, p = X.control(kind, rep)
        P = X.Prob(c, p)
        seed = K._seed(jid)
        rng = np.random.default_rng(seed)
        t0 = time.time()
        sub = np.lexsort((rng.random(P.k), -P.csz))[:int(round(f * P.k))].astype(np.int64)
        BEST, best = wild(P, -2.3, -5.7, R=4, moves=1_000_000, seed=seed + 1, free=sub)
        b = int(np.argmax(best))
        pm = BEST[b]
        prec = [float((m[sub] == P.tmap[sub]).mean()) for m in BEST]
        tm = np.full(P.k, U, np.int64)
        tm[sub] = P.tmap[sub]
        mp, J, _, _ = X.complete(P, sub, pm[sub], seed + 3)
        rec = {"id": jid, "kind": kind, "rep": rep, "f": f, "n_sub": int(len(sub)),
               "pos_covered": float(np.isin(P.sym, sub).mean()), "precision_best": prec[b],
               "precision_chains": prec, "JW_found": float(best[b]), "JW_truth_on_sub": float(JW(P, tm, -2.3, -5.7)),
               "acc_after_completion": P.acc(mp), "J_after": J, "J_truth": P.J(P.tmap),
               "secs": round(time.time() - t0, 1)}
        X._write("freqsub", rec)
        print(jid, rec["n_sub"], round(rec["pos_covered"], 2), round(prec[b], 3), round(rec["JW_found"], 1),
              round(rec["JW_truth_on_sub"], 1), round(rec["acc_after_completion"], 3), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", default="0,1,2")
    ap.add_argument("--worker", type=int, default=0)
    ap.add_argument("--nworkers", type=int, default=1)
    ap.add_argument("--exp", default="freqsub")
    a = ap.parse_args()
    fn = exp_freqsub if a.exp == "freqsub" else exp_wild
    fn([int(x) for x in a.reps.split(",")], a.worker, a.nworkers)
