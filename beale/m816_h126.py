"""M8.16 / H126: keyed transposition (columns in a secret order, width <= 12; a route with a short key;
exchange between B1's parts).

(a) On the DoI key. Transposing the numbers and then reading them on the DoI is the same as transposing
    the decoded letters, so keyed columnar transposition of width <= 12 on the DoI is covered by M5
    (widths 2-8, every column order) plus H031's 'col' (widths 9-12), 'alt' (alternating column direction,
    2-12) and 'block' (periodic block permutation, 2-12) groups. The one new DoI test here is the exchange
    between B1's two parts: the message is the two parts merged letter by letter (interleaved; either part
    first; either part reversed; cut at 206 or 207). Statistic: mean quadgram of the merged decode (Beale's
    numbering and the plain count); family T = max z; null: B1 order-shuffled and cut the same way.
    Control: held-out English of B1's length, de-interleaved into the two parts by a random member of the
    family, encoded B2-like through the DoI.

(b) With an unknown key (keyless). A homophonic / book cipher keeps a few plaintext bigrams as repeated
    number pairs R(p) (the transposition_test statistic). A keyed columnar transposition of width w (rows =
    ceil(n/w)) moves plaintext neighbors to lags m*rows - e (1 <= m <= w-1, 0 <= e <= m), a different lag for
    each pair of adjacent key columns; a block permutation of period k moves them to lags 2..2k-1. The
    statistic S_w (S'_k) is the sum of R over that lag set; standardized against shuffles of the same
    sequence; T = max over w = 2..12 and k = 2..12 (22 variants); threshold = 99th percentile of T over
    shuffles (and, for B3, over the step-matched drift walk of transposition_test). Power: synthetic English
    book ciphers (B2-like table encoder on a window of period-prose word initials, key length tuned to the
    target's distinct ratio; uniform and early-word-ranked homophone choice), transposed with a random keyed
    columnar (w = 2..12) or block permutation (k = 2..12); and the same at B2's reuse level as the detector's
    own positive control.

(b2) Keyless key search (the stronger keyless detector): for each width w = 2..12, the column order (keyed
    columnar) or block key (block permutation) that maximizes R(1), the repeated adjacent number pairs of
    the un-transposed sequence (exhaustive for w <= 7, annealing above). Family: 22 variants, each
    standardized by shuffles of the target; T = max z; threshold = 99th percentile over 100 shuffles (the
    search's overfitting is in the null). Power: synthetic ciphers as in (b), scored against the target's
    own standardization and threshold; B2's reuse level is the detector's positive control.

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m816_h126
"""
import time

import numpy as np
from numba import njit, prange

from beale import m816_common as K
from beale import m816_layers as Ly
from beale import transposition_test as TT

W_RANGE = range(2, 13)
N_NULL = 30 if K.SMOKE else 1000
N_POW = 3 if K.SMOKE else 40
N_SELF = 5 if K.SMOKE else 100


# ============================================================================ (b) keyless lag-set statistic
@njit(cache=True)
def r_all(c, pmax):
    n = len(c)
    mx = 0
    for x in c:
        if x > mx:
            mx = x
    R = np.zeros(pmax + 1)
    keys = np.empty(n, np.int64)
    for p in range(1, pmax + 1):
        m = n - p
        if m < 2:
            break
        for i in range(m):
            keys[i] = c[i] * (mx + 1) + c[i + p]
        s = np.sort(keys[:m])
        d = 0
        for i in range(1, m):
            if s[i] == s[i - 1]:
                d += 1
        R[p] = d
    return R


def lag_sets(n):
    sets = []
    for w in W_RANGE:
        rows = -(-n // w)
        L = sorted({m * rows - e for m in range(1, w) for e in range(m + 1) if 1 < m * rows - e < n})
        sets.append((f"col{w}", np.array(L, np.int64)))
    for k in W_RANGE:
        sets.append((f"block{k}", np.arange(2, min(2 * k, n), dtype=np.int64)))
    return sets


def stat_vec(c, sets):
    R = r_all(np.asarray(c, np.int64), len(c) - 1)
    return np.array([R[L].sum() for _, L in sets])


def standardised_T(c, rng, sets, n_cal=100, null="shuffle"):
    gen = TT.null_shuffle if null == "shuffle" else TT.null_stepwalk_fast
    X = np.array([stat_vec(s, sets) for s in gen(rng, c, n_cal)])
    mu, sd = X.mean(0), X.std(0) + 0.3
    return mu, sd


def keyed_transpose(x, rng):
    n = len(x)
    if rng.random() < 0.5:
        w = int(rng.integers(2, 13))
        perm = rng.permutation(w)
        return Ly.route_encrypt(np.asarray(x, np.int64), perm, 0), f"col{w}"
    k = int(rng.integers(2, 13))
    return Ly.route_encrypt(np.asarray(x, np.int64), rng.permutation(k), 2), f"block{k}"


def power_scenario(n, ratio, gamma, rng, n_sims=N_POW):
    L = TT.tune_L(rng, n, ratio * n, gamma)
    sets = lag_sets(n)
    Tt, Tu, Tn_pool = [], [], []
    for i in range(n_sims):
        x = TT.table_encode(rng, TT.plaintext(rng, n), L, gamma)
        y, _ = keyed_transpose(x, rng)
        for seq, store in ((y, Tt), (x, Tu)):
            mu, sd = standardised_T(seq, rng, sets, 60)
            store.append(float(((stat_vec(seq, sets) - mu) / sd).max()))
            if store is Tt and i < 20:   # this cipher's own shuffle maxima feed the scenario threshold
                for s in TT.null_shuffle(rng, seq, 25):
                    Tn_pool.append(float(((stat_vec(s, sets) - mu) / sd).max()))
    thr = float(np.quantile(Tn_pool, 0.99))
    Tt, Tu = np.array(Tt), np.array(Tu)
    return {"key_length": int(L), "threshold_T99": thr, "power": float((Tt >= thr).mean()),
            "false_positive_untransposed": float((Tu >= thr).mean()), "n": n_sims,
            "band": K.band(float((Tt >= thr).mean()))}


# ============================================================================ (b2) keyless key search
@njit(cache=True)
def r1(c, mx):
    n = len(c)
    keys = np.empty(n - 1, np.int64)
    for i in range(n - 1):
        keys[i] = c[i] * (mx + 1) + c[i + 1]
    keys.sort()
    d = 0
    for i in range(1, n - 1):
        if keys[i] == keys[i - 1]:
            d += 1
    return d


@njit(cache=True)
def best_r1_width(c, w, mode, seed, restarts, iters):
    """Best R(1) (repeated adjacent number pairs) over every keyed columnar (mode 0) or block (mode 2)
    un-transposition of width w: exhaustive for w <= 7, annealing above."""
    n = len(c)
    mx = c.max()
    out = np.empty(n, np.int64)
    best = -1
    if w <= 7:
        perm = np.arange(w)
        while True:
            Ly.route_dec(c, perm, w, mode, out)
            v = r1(out, mx)
            if v > best:
                best = v
            if not Ly._next_perm(perm):
                break
        return best
    np.random.seed(seed)
    for r in range(restarts):
        perm = np.random.permutation(w)
        Ly.route_dec(c, perm, w, mode, out)
        cur = r1(out, mx)
        if cur > best:
            best = cur
        for it in range(iters):
            T = 1.0 * (1.0 - it / iters) + 1e-3
            a = np.random.randint(w)
            b = np.random.randint(w)
            if a == b:
                continue
            cand = perm.copy()
            cand[a], cand[b] = cand[b], cand[a]
            Ly.route_dec(c, cand, w, mode, out)
            v = r1(out, mx)
            if v >= cur or np.random.random() < np.exp((v - cur) / T):
                perm = cand
                cur = v
                if cur > best:
                    best = cur
    return best


@njit(cache=True)
def search_vec(c, seed):
    """[col w = 2..12, block k = 2..12] best R(1) after the un-transposition."""
    out = np.zeros(22)
    j = 0
    for mode in (0, 2):
        for w in range(2, 13):
            out[j] = best_r1_width(c, w, mode, seed + 101 * j, 2, 800)
            j += 1
    return out


@njit(parallel=True, cache=True)
def search_batch(C, seeds):
    Bn = C.shape[0]
    X = np.empty((Bn, 22))
    for b in prange(Bn):
        X[b] = search_vec(C[b], seeds[b])
    return X


SEARCH_NAMES = [f"col{w}" for w in range(2, 13)] + [f"block{w}" for w in range(2, 13)]


def search_null(c, rng, k):
    C = np.array([rng.permutation(c) for _ in range(k)], np.int64)
    return search_batch(C, rng.integers(1, 2**30, k).astype(np.int64))


# ============================================================================ (a) exchange between B1's parts
def merges(a, b):
    """Interleavings of two letter strings: (name, merged)."""
    out = []
    for nm1, x in (("A", a), ("Arev", a[::-1])):
        for nm2, y in (("B", b), ("Brev", b[::-1])):
            for first in (0, 1):
                p, q = (x, y) if first == 0 else (y, x)
                m = min(len(p), len(q))
                z = np.empty(2 * m, np.int64)
                z[0::2], z[1::2] = p[:m], q[:m]
                rest = p[m:] if len(p) > m else q[m:]
                out.append((f"{nm1 if first == 0 else nm2}|{nm2 if first == 0 else nm1}",
                            np.concatenate([z, rest])))
    return out


def exchange_vec(c):
    v, names = [], []
    for cut in (206, 207):
        for nb in K.NUMBERINGS:
            a, b = K.decode(c[:cut], nb), K.decode(c[cut:], nb)
            for nm, z in merges(a, b):
                v.append(K.quad(z))
                names.append(f"cut{cut}/{nb}/{nm}")
    return np.array(v), names


def exchange_control(rng, i):
    p = K.english(rng, 520)
    cut = 206 if i % 2 == 0 else 207
    m = min(cut, 520 - cut)
    # de-interleave: the message's letters alternate between the parts
    firstA = (i // 2) % 2 == 0
    idx = np.arange(520)
    inter = idx[:2 * m]
    pa = inter[0::2] if firstA else inter[1::2]
    pb = np.concatenate([inter[1::2] if firstA else inter[0::2], idx[2 * m:]])
    A, Bp = p[pa], p[pb]
    if (i // 4) % 2 == 1:
        A = A[::-1]
    nums = np.concatenate([K.b2like(A, rng), K.b2like(Bp, rng)])
    return nums


def run():
    res = K.load("h126") or {"row": "H126"}
    # ---- (a) exchange between B1's parts on the DoI
    if "exchange" not in res:
        rng = np.random.default_rng(K.seed_of("h126x"))
        B1 = K.TARGETS["B1"]
        X = np.array([exchange_vec(rng.permutation(B1))[0] for _ in range(N_NULL)])
        Tn, mu, sd = K.family_null(X, K.seed_of("h126xf"))
        thr = K.threshold(Tn)
        Tc = np.array([K.fam_T(exchange_vec(exchange_control(rng, i))[0], mu, sd)[0] for i in range(N_SELF)])
        ex = {"prereg_written": K.now(), "n_null": N_NULL, "T99": thr, "power": float((Tc >= thr).mean()),
              "band": K.band(float((Tc >= thr).mean())), "n_ctrl": N_SELF}
        res["exchange"] = ex
        K.save("h126", res)
        x, names = exchange_vec(B1)
        T, j = K.fam_T(x, mu, sd)
        ex.update({"scored": K.now(), "T": T, "best": names[j], "best_quad": float(x[j]), "pass": bool(T >= thr),
                   "p_familywise": K.emp_p(Tn, T), "n_variants": len(names)})
        K.save("h126", res)
        print("exchange:", {k: v for k, v in ex.items()}, flush=True)
    # ---- (b) keyless power
    if "keyless_power" not in res:
        rng = np.random.default_rng(K.seed_of("h126p"))
        pw = {}
        for nm, n, ratio, gamma in (("B3_uniform", 618, 0.426, 0.0), ("B3_ranked", 618, 0.426, 0.1),
                                    ("B1p2_uniform", 314, 0.685, 0.0), ("B1_uniform", 520, 0.573, 0.0),
                                    ("B2level_ranked", 763, 0.235, 0.1)):
            t0 = time.time()
            pw[nm] = power_scenario(n, ratio, gamma, rng)
            print("power", nm, pw[nm], f"{time.time() - t0:.0f}s", flush=True)
        res["keyless_power"] = pw
        res["keyless_power_written"] = K.now()
        K.save("h126", res)
    # ---- (b) keyless scoring of the real ciphers (after the power table above is saved)
    if "keyless" not in res:
        out = {}
        for tgt in ("B1", "B1p2", "B3"):
            c = K.TARGETS[tgt]
            sets = lag_sets(len(c))
            rng = np.random.default_rng(K.seed_of("h126k", tgt))
            out[tgt] = {}
            for null in (("shuffle", "stepwalk") if tgt == "B3" else ("shuffle",)):
                mu, sd = standardised_T(c, rng, sets, 300, null)
                gen = TT.null_shuffle if null == "shuffle" else TT.null_stepwalk_fast
                Tn = np.array([((stat_vec(s, sets) - mu) / sd).max() for s in gen(rng, c, N_NULL)])
                thr = K.threshold(Tn)
                z = (stat_vec(c, sets) - mu) / sd
                j = int(z.argmax())
                out[tgt][null] = {"T99": thr, "T": float(z[j]), "best": sets[j][0], "pass": bool(z[j] >= thr),
                                  "p_familywise": K.emp_p(Tn, float(z[j])), "n_null": N_NULL}
                print(tgt, null, out[tgt][null], flush=True)
        res["keyless"] = out
        res["keyless_scored"] = K.now()
        K.save("h126", res)


def run_search():
    """(b2) keyless key search: thresholds from shuffles of each target (and B2 for the detector's own
    control), power from synthetic ciphers at the target's reuse level scored against the target's
    standardization and threshold."""
    res = K.load("h126") or {"row": "H126"}
    if "search" in res and "scored" in res["search"]:
        return
    NS = 20 if K.SMOKE else 100
    NP = 3 if K.SMOKE else 25
    out = {"prereg_written": K.now(), "n_null": NS, "targets": {}}
    rng = np.random.default_rng(K.seed_of("h126s"))
    nulls = {}
    for tgt in ("B1", "B1p2", "B3", "B2"):
        t0 = time.time()
        X = search_null(K.TARGETS[tgt], rng, NS)
        Tn, mu, sd = K.family_null(X, K.seed_of("h126sf", tgt), floor=0.5)
        nulls[tgt] = (Tn, mu, sd)
        out["targets"][tgt] = {"T99": K.threshold(Tn)}
        print("search null", tgt, round(K.threshold(Tn), 2), f"{time.time() - t0:.0f}s", flush=True)
    for nm, tgt, ratio, gamma in (("B3_uniform", "B3", 0.426, 0.0), ("B3_ranked", "B3", 0.426, 0.1),
                                  ("B1p2_uniform", "B1p2", 0.685, 0.0), ("B1_uniform", "B1", 0.573, 0.0),
                                  ("B2level_ranked", "B2", 0.235, 0.1)):
        n = len(K.TARGETS[tgt])
        L = TT.tune_L(rng, n, ratio * n, gamma)
        Tn, mu, sd = nulls[tgt]
        thr = K.threshold(Tn)
        xs = [TT.table_encode(rng, TT.plaintext(rng, n), L, gamma) for _ in range(NP)]
        ys = [keyed_transpose(x, rng)[0] for x in xs]
        Xt = search_batch(np.array(ys, np.int64), rng.integers(1, 2**30, NP).astype(np.int64))
        Xu = search_batch(np.array(xs, np.int64), rng.integers(1, 2**30, NP).astype(np.int64))
        Tt = ((Xt - mu) / sd).max(1)
        Tu = ((Xu - mu) / sd).max(1)
        out[nm] = {"key_length": int(L), "power": float((Tt >= thr).mean()),
                   "false_positive_untransposed": float((Tu >= thr).mean()), "n": NP,
                   "band": K.band(float((Tt >= thr).mean()))}
        print("search power", nm, out[nm], flush=True)
    res["search"] = out
    K.save("h126", res)
    for tgt in ("B1", "B1p2", "B3"):
        Tn, mu, sd = nulls[tgt]
        x = search_batch(K.TARGETS[tgt][None, :].astype(np.int64), np.array([7], np.int64))[0]
        T, j = K.fam_T(x, mu, sd)
        out["targets"][tgt].update({"T": T, "best": SEARCH_NAMES[j], "best_R1": float(x[j]),
                                    "pass": bool(T >= out["targets"][tgt]["T99"]), "p_familywise": K.emp_p(Tn, T)})
        print("search real", tgt, out["targets"][tgt], flush=True)
    out["scored"] = K.now()
    K.save("h126", res)


if __name__ == "__main__":
    run()
    run_search()
