"""M8.16 / H062: a straddling checkerboard on the digit stream.

The numbers' decimal digits are concatenated (B3: 1,733 digits; B1: 1,672; B1 part 2: 1,027) and parsed as
a straddling checkerboard for each of the 45 pairs of row digits {r1 < r2}: a digit other than r1, r2 is a
one-digit letter; r1 or r2 followed by any digit is a two-digit letter (8 + 20 = 28 cells, i.e. 26 letters +
2 punctuation cells). If the parse shows more than 26 distinct symbols, the rarest are dropped as
punctuation. The symbol string is then solved as a one-to-one substitution (beale/number_maps._mono:
annealing on the mean quadgram score, frequency-rank start + 1 random restart, 12k moves each).

Family: the 45 row-digit pairs. Statistic per pair: the solved quadgram score; standardized by its null
mean / sd; T = max z over the 45 pairs. Null: the same pipeline on order-shuffled copies of the cipher
(the same numbers, so the same digit multiset and length). Threshold: 99th percentile of T (cross-fitted).
Control: held-out English enciphered with a random straddling checkerboard (random row digits, random
cell assignment), digit stream cut to the target's digit length.

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m816_h062 run      # null, controls, prereg, then score
"""
import sys
import time

import numpy as np
from numba import njit, prange

from beale import m816_common as K
from beale.number_maps import _mono

TGTS = ["B1", "B1p2", "B3"]
PAIRS = [(a, b) for a in range(10) for b in range(a + 1, 10)]
RESTARTS, ITERS, T0 = 2, 12_000, 0.05
ENG_ORDER = np.argsort(-K.ENG1)


def digits(c):
    return np.frombuffer("".join(str(int(x)) for x in c).encode(), np.uint8).astype(np.int64) - 48


@njit(cache=True)
def parse(dig, r1, r2):
    out = np.empty(len(dig), np.int64)
    m = 0
    i = 0
    n = len(dig)
    while i < n:
        d = dig[i]
        if d == r1 or d == r2:
            if i + 1 >= n:
                break
            out[m] = (10 if d == r1 else 20) + dig[i + 1]
            i += 2
        else:
            out[m] = d
            i += 1
        m += 1
    return out[:m]


@njit(cache=True)
def solve_sym(sym30, p4, eng_order, seed):
    """sym30: symbols 0..29. Drop the rarest beyond 26 distinct, relabel, run the mono annealer."""
    cnt = np.bincount(sym30, minlength=30)
    order = np.argsort(-cnt, kind="mergesort")
    k = 0
    for j in range(30):
        if cnt[j] > 0:
            k += 1
    keep = min(k, 26)
    lab = np.full(30, -1, np.int64)
    for r in range(keep):
        lab[order[r]] = r
    m = 0
    sym = np.empty(len(sym30), np.int64)
    for x in sym30:
        if lab[x] >= 0:
            sym[m] = lab[x]
            m += 1
    sym = sym[:m]
    n = m
    if n < 20:
        return -9.0
    occ_ptr = np.zeros(keep + 1, np.int64)
    c2 = np.zeros(keep, np.int64)
    for x in sym:
        c2[x] += 1
    for j in range(keep):
        occ_ptr[j + 1] = occ_ptr[j] + c2[j]
    occ = np.empty(n, np.int64)
    fill = occ_ptr[:keep].copy()
    for i in range(n):
        occ[fill[sym[i]]] = i
        fill[sym[i]] += 1
    np.random.seed(seed)
    best = -99.0
    for r in range(RESTARTS):
        if r == 0:
            init = eng_order[:keep].copy()   # symbol rank r -> r-th commonest English letter
        else:
            init = np.random.permutation(26)[:keep].astype(np.int64)
        sc, mp = _mono(sym, n, keep, occ_ptr, occ, p4, ITERS, T0, seed + r, init)
        if sc > best:
            best = sc
    return best


@njit(parallel=True, cache=True)
def pair_scores(dig, p4, eng_order, seed):
    out = np.empty(45)
    for j in prange(45):
        a = 0
        r1 = 0
        r2 = 0
        for x in range(10):
            for y in range(x + 1, 10):
                if a == j:
                    r1, r2 = x, y
                a += 1
        out[j] = solve_sym(parse(dig, r1, r2), p4, eng_order, seed + 31 * j)
    return out


def scores(c, seed):
    return pair_scores(digits(c), K.P4, ENG_ORDER.astype(np.int64), seed)


def checkerboard_digits(p, rng):
    """Encipher letters p with a random straddling checkerboard -> (digit array, (r1, r2))."""
    r1, r2 = sorted(rng.choice(10, 2, replace=False).tolist())
    cells = [str(d) for d in range(10) if d not in (r1, r2)] + [f"{r}{d}" for r in (r1, r2) for d in range(10)]
    assign = rng.permutation(28)  # letter L -> cell assign[L]; cells 26, 27 punctuation (unused)
    code = {L: cells[assign[L]] for L in range(26)}
    s = "".join(code[int(x)] for x in p)
    return np.frombuffer(s.encode(), np.uint8).astype(np.int64) - 48, (r1, r2)


def control(nd, rng):
    p = K.english(rng, nd)          # more letters than needed (>= 1 digit each)
    dig, rr = checkerboard_digits(p, rng)
    return dig[:nd], rr


def run(n_null=100, n_ctrl=30):
    res = K.load("h062") or {"row": "H062", "targets": {}}
    for tgt in TGTS:
        c = K.TARGETS[tgt]
        nd = len(digits(c))
        f = K.OUT / f"h062_null_{tgt}.npy"
        X = np.load(f) if f.exists() else np.zeros((0, 45))
        rng = np.random.default_rng(K.seed_of("h062", tgt))
        t0 = time.time()
        while len(X) < n_null:
            X = np.vstack([X, scores(rng.permutation(c), K.seed_of("h062n", tgt, len(X)))])
            if len(X) % 25 == 0:
                np.save(f, X)
                print(f"[h062 null] {tgt} {len(X)} ({time.time() - t0:.0f}s)", flush=True)
        np.save(f, X)
        Tn, mu, sd = K.family_null(X, seed=K.seed_of("h062fn", tgt))
        thr = K.threshold(Tn)
        crng = np.random.default_rng(K.seed_of("h062c", tgt))
        Tc, corr = [], []
        for i in range(n_ctrl):
            dig, (r1, r2) = control(nd, crng)
            x = pair_scores(dig, K.P4, ENG_ORDER.astype(np.int64), K.seed_of("h062cs", tgt, i))
            T, j = K.fam_T(x, mu, sd)
            Tc.append(T)
            corr.append(PAIRS[j] == (r1, r2))
        Tc = np.array(Tc)
        power = float((Tc >= thr).mean())
        res["targets"][tgt] = {"n_numbers": int(len(c)), "n_digits": int(nd), "n_null": int(len(X)), "T99": thr,
                               "T95": float(np.quantile(Tn, 0.95)), "control_n": n_ctrl, "power": power,
                               "power_correct_pair": float(((Tc >= thr) & np.array(corr)).mean()),
                               "control_T_median": float(np.median(Tc)), "band": K.band(power),
                               "mu": mu.tolist(), "sd": sd.tolist(), "prereg_written": K.now()}
        print(tgt, f"T99 {thr:.2f} power {power:.2f} (ctrl median T {np.median(Tc):.1f})", flush=True)
        K.save("h062", res)
    # ---- score the real ciphers (thresholds above are frozen in data/derived/closures_m816/h062.json first)
    for tgt in TGTS:
        P = res["targets"][tgt]
        x = scores(K.TARGETS[tgt], K.seed_of("h062real", tgt))
        X = np.load(K.OUT / f"h062_null_{tgt}.npy")
        Tn, _, _ = K.family_null(X, seed=K.seed_of("h062fn", tgt))
        T, j = K.fam_T(x, np.array(P["mu"]), np.array(P["sd"]))
        P.update({"scored": K.now(), "T": T, "best_pair": PAIRS[j], "best_quad": float(x[j]),
                  "pass": bool(T >= P["T99"]), "p_familywise": K.emp_p(Tn, T),
                  "real_quad_max": float(x.max()), "null_quad_max_median": float(np.median(X.max(1)))})
        print(tgt, f"T {T:.2f} @ {PAIRS[j]} thr {P['T99']:.2f} p {P['p_familywise']:.3f}", flush=True)
    K.save("h062", res)


if __name__ == "__main__":
    run(4, 3) if K.SMOKE else run()
