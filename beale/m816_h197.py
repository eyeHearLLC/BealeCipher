"""M8.16 / H197: a fabricator with a second page (a longer range) for B1 part 2 (B1[206:], 314 numbers).

F (beale/b3_fabrication_model.py) writes on one numbered page of length L; refitted to B1 part 2 it fails 5
held-out statistics, among them the maximum (2906): B1 part 2 has 5 numbers above 1312 (1496, 1817 at
positions 184-185, 1431 at 236, 1706 at 248, 2906 at 289; 11 in all of B1).

F2 = F plus a second range: at a restart the writer goes, w.p. q2, to a uniform point of a second page
(L+1 .. L+L2) and drifts there with the same step law until his next restart or until he runs off it.
Priors: L ~ U{600..1400}, L2 ~ U{100..2500}, q2 ~ U(0, 0.3); the rest as F's (b3_fabrication_model.PRIOR_TEXT).

Fit: the 10 pre-registered FIT statistics plus the count of numbers above 1312 (the second range exists to
explain them), rejection + one importance-sampling round (100k + 100k), distance in the B1-part-2 analysis's
own units (results/B3_fabrication_model.json) and, for the count, sqrt(5) (its Poisson sd).
Held out: the 23 pre-registered statistics (incl. the 5 that F failed) and 4 statistics of the above-range
numbers fixed here before B1 part 2 was scored: adjacent above-range pairs (B1p2: 1), span of their positions
/ n (0.33), median above-range value (1706), the largest value (2906, also value_max_log).
Decision rule (fixed before scoring): F2 reproduces B1 part 2 unless the joint held-out check (min p over
the 26 held-out statistics other than the tens-in-hundred chi^2, calibrated on its own replicates) gives
p < 0.01. The tens chi^2 (x10-x19 crowding), which no model reproduces, is reported on its own (as in H064).
Controls: size = F2's own posterior-predictive pseudo-data (leave-one-out); power = pseudo-data from the
genuine long-key scanner G_scan_E fitted to B1 part 2 (Lmax 3500; cached importance draws of
b3_fabrication_model), rejection rate at alpha = 0.01.

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m816_h197 run
"""
import json
import time

import numpy as np
from numba import njit, prange

from beale import m816_common as K
from beale import b3_fabrication_model as B
from beale.m816_h064 import joint_p

SC = json.loads((K.ROOT / "results/B3_fabrication_model.json").read_text())["B1_part2"]
SCALE10 = np.array([SC["distance_scale_fit_stats"][s] for s in B.FIT_STATS])
OBS_C = np.array(K.TARGETS["B1p2"], np.int64)
N = len(OBS_C)
EXTRA = ["n_above_1312", "adjacent_above", "span_above", "median_above_log"]
EPS = 2.5


@njit(cache=True)
def extra_stats(c):
    n = len(c)
    k = 0
    adj = 0
    first = -1
    last = -1
    vals = np.empty(n)
    for i in range(n):
        if c[i] > 1312:
            vals[k] = c[i]
            k += 1
            if first < 0:
                first = i
            last = i
            if i + 1 < n and c[i + 1] > 1312:
                adj += 1
    out = np.zeros(4)
    out[0] = k
    out[1] = adj
    out[2] = (last - first) / n if k >= 2 else 0.0
    out[3] = np.log(np.median(vals[:k])) if k >= 1 else 0.0
    return out


@njit(cache=True)
def _restart2(R, q, L, L2, q2, hm):
    if L2 > 0 and np.random.random() < q2:
        return L + 1 + int(np.random.random() * L2), 2
    y, mark = B._restart(R, q, L, hm)
    return y, 1


@njit(cache=True)
def sim_fab2(n, th, seed, out):
    L = int(th[0])
    pr1, pr2 = th[1], th[2]
    ich = int(th[3] * n)
    R, q = th[4], th[5]
    lmu = np.log(th[6])
    sig, pb = th[7], th[8]
    dmin = int(th[9])
    arec, a10, rho = th[10], th[11], th[12]
    q2 = th[13]
    L2 = int(th[14])
    np.random.seed(seed)
    LT = L + L2
    used = np.zeros(LT + 2, np.uint8)
    pos = 0
    page = 1
    for i in range(n):
        pr = pr1 if i < ich else pr2
        rs = (i == 0) or (np.random.random() < pr)
        y = 1
        for _ in range(100):
            restart = rs
            if restart:
                y, pg = _restart2(R, q, L, L2, q2, 0.0)
            else:
                s = B._lnstep(lmu, sig, dmin)
                y = pos - s if np.random.random() < pb else pos + s
                lo, hi = (1, L) if page == 1 else (L + 1, LT)
                pg = page
                if y < lo or y > hi:
                    y, pg = _restart2(R, q, L, L2, q2, 0.0)
                    restart = True
            if rho > 0.0 and np.random.random() < rho:
                u = B._nearest_used(used, y, LT, pos, dmin, restart)
                if u > 0:
                    y = u
            if (not restart) and abs(y - pos) <= dmin:
                continue
            if B._habits_ok(out, i, y, a10, arec):
                break
        out[i] = y
        used[y] = 1
        pos = y
        page = 1 if y <= L else 2


@njit(parallel=True, cache=True)
def run_batch(n, TH, seeds):
    Bn = TH.shape[0]
    S = np.empty((Bn, B.NST + 4))
    for b in prange(Bn):
        out = np.zeros(n, np.int64)
        sim_fab2(n, TH[b], seeds[b], out)
        S[b, :B.NST] = B.stat_vec(out)
        S[b, B.NST:] = extra_stats(out)
    return S


def from_unit(U):
    U = np.clip(U, 0.0, 1 - 1e-12)

    def lu(u, a, b):
        return np.exp(np.log(a) + u * (np.log(b) - np.log(a)))

    def ii(u, lo, hi):
        return lo + np.floor(u * (hi - lo + 1))

    L = ii(U[:, 0], 600, 1400)
    return np.column_stack([L, lu(U[:, 1], 0.02, 1.0), lu(U[:, 2], 0.02, 1.0), U[:, 3],
                            np.minimum(lu(U[:, 4], 20, 1000), L), 0.5 * U[:, 5], lu(U[:, 6], 2, 200),
                            0.1 + 1.4 * U[:, 7], 0.5 * U[:, 8], ii(U[:, 9], 0, 10), U[:, 10], U[:, 11],
                            0.9 * U[:, 12], 0.3 * U[:, 13], ii(U[:, 14], 100, 2500)])


PNAMES = ["L", "p_r1", "p_r2", "tau", "R", "q", "mu", "sigma", "p_b", "dmin", "a_rec", "a10", "rho", "q2", "L2"]
NP = 15


def simulate(TH, rng):
    X = run_batch(N, np.ascontiguousarray(TH, np.float64), rng.integers(1, 2**31 - 1, len(TH)).astype(np.int64))
    return np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)


def full_stats(c):
    c = np.asarray(c, np.int64)
    return np.concatenate([B.stat_vec(c), extra_stats(c)])


OBS = full_stats(OBS_C)
FIT_COLS = np.concatenate([B.FIT_IDX, [B.NST]])
HELD_ALL = np.concatenate([B.HELD_IDX, [B.NST + 1, B.NST + 2, B.NST + 3]])
HELD_COLS = np.array([c for c in HELD_ALL if c != B.SI["tens_chi2_distinct"]])
NAMES = B.STAT_NAMES + EXTRA


def run(N1=100_000, N2=100_000):
    res = K.load("h197") or {"row": "H197"}
    rng = np.random.default_rng(K.seed_of("h197"))
    f = K.OUT / "h197_tables.npz"
    t0 = time.time()
    if f.exists():
        d = np.load(f)
        U1, X1, U2, X2, mu, cov = d["U1"], d["X1"], d["U2"], d["X2"], d["mu"], d["cov"]
    else:
        U1 = rng.random((N1, NP))
        X1 = np.concatenate([simulate(from_unit(U1[b:b + 20000]), rng) for b in range(0, N1, 20000)])
        print(f"prior table {time.time() - t0:.0f}s", flush=True)
    # distance: the 10 FIT stats in the B1-part-2 analysis's units + the above-range count in local units
    s_cnt = float(np.sqrt(5.0))   # Poisson sd of B1 part 2's count of 5 (fixed before scoring)
    scale = np.concatenate([SCALE10, [s_cnt]])

    def dist(X):
        return np.sqrt((((X[:, FIT_COLS] - OBS[FIT_COLS]) / scale) ** 2).sum(1))

    if not f.exists():
        mu, cov = B._fit_prop(U1[np.argsort(dist(X1))[:2000]])
        U2 = B._prop_sample(rng, N2, NP, mu, cov, 0.2, 5.0)
        X2 = np.concatenate([simulate(from_unit(U2[b:b + 20000]), rng) for b in range(0, N2, 20000)])
        np.savez_compressed(f, U1=U1, X1=X1, U2=U2, X2=X2, mu=mu, cov=cov)
        print(f"IS round {time.time() - t0:.0f}s", flush=True)
    w = 1.0 / B._prop_density(U2, mu, cov, 0.2, 5.0)
    d2 = dist(X2)
    eps = EPS
    acc = np.where(d2 < eps)[0]
    while (len(acc) == 0 or B.is_evidence(d2, w, eps)[3] < 100) and eps < 6:
        eps += 0.25
        acc = np.where(d2 < eps)[0]
    wa = w[acc] / w[acc].sum()
    TH = from_unit(U2[acc[rng.choice(len(acc), 2000, p=wa)]])
    Rp = simulate(TH, rng)
    np.save(K.OUT / "h197_reps.npy", Rp)
    # ---- controls: size (own pseudo-data) and power (genuine long-key scanner G_scan_E for B1 part 2)
    sz = np.array([joint_p(Rp[j], np.delete(Rp, j, 0), HELD_COLS) for j in range(200)])
    rounds = [np.load(B.CACHE / f"is_B1P2_G_scan_E_150000_r{r}.npz") for r in (1, 2)]
    Ug = np.concatenate([r["U"] for r in rounds])
    THg = np.concatenate([r["TH"] for r in rounds])
    Xg = np.concatenate([r["X"] for r in rounds]).astype(np.float64)
    wg = 1.0 / np.mean([B._prop_density(Ug, r["mu"], r["cov"], 0.2, 5.0) for r in rounds], axis=0)
    dg = np.sqrt((((Xg[:, B.FIT_IDX] - OBS[B.FIT_IDX]) / SCALE10) ** 2).sum(1))
    ag = np.where(dg < EPS)[0]
    pick = ag[rng.choice(len(ag), 200, p=wg[ag] / wg[ag].sum())]
    seqs = B.simulate_stats("G_scan_E", THg[pick], rng, N, seqs=True)
    G = np.array([full_stats(s) for s in seqs])
    pw = np.array([joint_p(G[j], Rp, HELD_COLS) for j in range(len(G))])
    res.update({"prereg_written": K.now(), "eps_used": eps, "n_accepted": int(len(acc)),
                "ESS": B.is_evidence(d2, w, eps)[3], "count_scale": s_cnt,
                "posterior": B.posterior_summary(from_unit(U2[acc]), w[acc], PNAMES),
                "size_rejection_rate_at_0.01": float((sz < K.ALPHA).mean()),
                "power_vs_G_scan_E_long_key_at_0.01": float((pw < K.ALPHA).mean()),
                "band_power": K.band(float((pw < K.ALPHA).mean())),
                "evidence_IS": {e: B.is_evidence(d2, w, float(e))[0] for e in ("2.5", "3.0")},
                "prior_P_any_above_1312": float((X1[:, B.NST] > 0).mean())})
    K.save("h197", res)
    print({k: v for k, v in res.items() if k != "posterior"}, flush=True)
    # ---- score B1 part 2 (after the controls above were saved)
    pv = {}
    for j, s in enumerate(NAMES):
        r = Rp[:, j]
        pv[s] = {"observed": float(OBS[j]), "pred_mean": float(r.mean()), "pred_sd": float(r.std()),
                 "p_two_sided": float(min(1.0, 2 * min((r <= OBS[j]).mean(), (r >= OBS[j]).mean())))}
    jt = B.joint_heldout_p(OBS, Rp, HELD_COLS)
    jall = B.joint_heldout_p(OBS, Rp, HELD_ALL)
    fails = sorted([(s, pv[s]["p_two_sided"]) for s in [NAMES[c] for c in HELD_ALL] if pv[s]["p_two_sided"] < 0.05],
                   key=lambda t: t[1])
    res.update({"scored": K.now(), "joint_heldout_26_primary": jt, "joint_heldout_all27": jall,
                "tens_chi2_p": pv["tens_chi2_distinct"]["p_two_sided"],
                "reproduces_B1p2": bool(jt["p_min_p"] >= K.ALPHA), "heldout_failures_p_lt_0.05": fails, "ppc": pv,
                "F_original_failures": ["tens_chi2_distinct", "acf_lag3", "lastdigit_chi2_distinct", "value_max_log",
                                        "mult10_distinct"]})
    K.save("h197", res)
    print("joint p(min p)", round(jt["p_min_p"], 4), "fails", fails, flush=True)


if __name__ == "__main__":
    run(4000, 4000) if K.SMOKE else run()
