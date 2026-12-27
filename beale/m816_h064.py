"""M8.16 / H064: the strongest genuine counter-model for B3. A letter-driven book-cipher encoder that
deliberately never repeats a number pair and avoids recent numbers, given every habit the fabricator F
has (restarts, top region, backward moves, minimum step, round-number avoidance, favorite re-use or
novelty, hundred-mark jumps), on the DoI (Beale's numbering, 1312 words) and on generic keys (windows of
the 31-book period corpus, as in beale/b3_fabrication_model.py).

Models (plaintext: English windows of the period corpus, M3's LETTERS):
  PA_scan_gen / PA_scan_doi    G_scan_x of b3_fabrication_model (scanner: skip dmin+1+U{0..m}, k-th next word
                               with the letter, restarts to U(1..R) or anywhere, hundred-mark jumps hm,
                               signed rho: favorite re-use (> 0) or novelty (< 0)) PLUS pair avoidance: a
                               candidate number y after the last number x is rejected w.p. p_pair if the
                               pair (x, y) was already written (p_pair ~ U(0.7, 1); 1 = never repeats a pair).
  PA_table_gen / PA_table_doi  G_table_x (B2-like table: rank weight exp(-gamma r), sequential habit p_s1 -> p_s2,
                               novelty nu) PLUS the same pair avoidance.
Recency avoidance (a number used in the last 20 positions rejected w.p. a_rec) and round-number
avoidance are in every model, as in the original.

Inference: rejection ABC on the 10 pre-registered FIT statistics (100k prior draws per model), then one
importance-sampling round (multivariate t in logit space fitted to the 2000 nearest, 20% defensive prior,
100k draws), distance in the B3 analysis's own units (results/B3_fabrication_model.json,
distance_scale_fit_stats), so tolerances and evidences are comparable with F's. Posterior = draws within
eps = 2.5 (widened until ESS >= 100). Posterior-predictive checks on the 23 HELD-OUT statistics fixed in
b3_fabrication_model.PREREG (repeated pairs, step sizes, tens-in-hundred crowding, reuse gaps, coverage...).

Decision rule (fixed here, before B3 is scored): a model "reproduces B3's fingerprint" unless the joint
held-out check (min-p over the 22 held-out statistics other than the tens-in-hundred chi^2, calibrated on its
own replicates) gives p < 0.01. The tens chi^2 (B3's x10-x19 crowding) is judged on its own: no model in
b3_fabrication_model, fabricator included, reproduces it, so inside the joint check it would reject every
model and decide nothing; here the hundred-mark habit (hm) gives the genuine encoder its chance at it.
Controls for that rule: size = pseudo-B3s drawn from the model's own posterior predictive (rejection
rate should be <= 0.01); power = pseudo-B3s drawn from F's posterior predictive (B3 fit, the cached
importance draws of b3_fabrication_model), rejection rate at alpha = 0.01.

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m816_h064 build      # prior + IS tables (cached)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m816_h064 prereg     # controls (size, power) -> frozen
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m816_h064 score      # B3's held-out checks
"""
import json
import sys
import time

import numpy as np
from numba import njit, prange

from beale import m816_common as K
from beale import b3_fabrication_model as B

DOI_KEY = np.array([ord(K._L[n]) - 97 for n in range(1, 1313)], np.int8)
GEN_KEY = B.KEY
ENG = B.ENG
W_REC = B.W_REC
SNAP = B.SNAP
SC = json.loads((K.ROOT / "results/B3_fabrication_model.json").read_text())
SCALE_B3 = np.array([SC["B3"]["distance_scale_fit_stats"][s] for s in B.FIT_STATS])
EV_F_B3 = {e: SC["B3"]["stage2_importance_sampling"]["by_eps"][e]["evidence"] for e in ("2.0", "2.5", "3.0")}
EPS = 2.5


# ============================================================================ pair bookkeeping
@njit(cache=True)
def _pair_used(out, i, prevocc, lastocc, a, b):
    j = lastocc[a]
    while j >= 0:
        if j + 1 < i and out[j + 1] == b:
            return True
        j = prevocc[j]
    return False


@njit(cache=True)
def _ok_pair(out, i, prevocc, lastocc, pos, y, pp):
    if i == 0 or pp <= 0.0:
        return True
    if _pair_used(out, i, prevocc, lastocc, pos, y):
        return np.random.random() >= pp
    return True


@njit(cache=True)
def _record(out, i, y, prevocc, lastocc):
    out[i] = y
    prevocc[i] = lastocc[y]
    lastocc[y] = i


# ============================================================================ simulators
@njit(cache=True)
def pa_scan(n, th, key, k0, plain, p0, seed, out):
    L = int(th[0])
    pr1, pr2 = th[1], th[2]
    ich = int(th[3] * n)
    R, q = th[4], th[5]
    m = int(th[6])
    pk, pb = th[7], th[8]
    dmin = int(th[9])
    arec, a10, rho, hm, pp = th[10], th[11], th[12], th[13], th[14]
    np.random.seed(seed)
    cnt = np.zeros(26, np.int64)
    for p in range(L):
        cnt[key[k0 + p]] += 1
    sub = B._subst(cnt)
    first = np.full(26, -1, np.int64)
    for p in range(L, 0, -1):
        first[key[k0 + p - 1]] = p
    used = np.zeros(L + 2, np.uint8)
    lastocc = np.full(L + 2, -1, np.int64)
    prevocc = np.full(n, -1, np.int64)
    pos = 0
    for i in range(n):
        ch = sub[plain[p0 + i]]
        pr = pr1 if i < ich else pr2
        restart = (i == 0) or (np.random.random() < pr)
        if restart:
            start, mark = B._restart(R, q, L, hm)
            if mark:
                start += 1
            dirn = 1
        else:
            s = dmin + 1 + int(np.random.random() * (m + 1))
            if np.random.random() < pb:
                dirn = -1
                start = pos - s
            else:
                dirn = 1
                start = pos + s
        kth = 0
        while kth < 8 and np.random.random() > pk:
            kth += 1
        y = -1
        if rho > 0.0 and np.random.random() < rho:
            u = B._nearest_used_letter(used, key, k0, ch, start, L, pos, dmin, restart)
            if u > 0 and B._habits_ok(out, i, u, a10, arec) and _ok_pair(out, i, prevocc, lastocc, pos, u, pp):
                y = u
        if y < 0:
            p = start
            found = 0
            it = 0
            while it < 3 * L:
                it += 1
                if p < 1 or p > L:
                    p, mark = B._restart(R, q, L, hm)
                    if mark:
                        p += 1
                    dirn = 1
                    restart = True
                    continue
                if key[k0 + p - 1] == ch:
                    if ((restart or abs(p - pos) > dmin)
                            and not (rho < 0.0 and used[p] == 1 and np.random.random() < -rho)
                            and B._habits_ok(out, i, p, a10, arec)
                            and _ok_pair(out, i, prevocc, lastocc, pos, p, pp)):
                        if found == kth:
                            y = p
                            break
                        found += 1
                p += dirn
            if y < 0:
                y = first[ch]
        _record(out, i, y, prevocc, lastocc)
        used[y] = 1
        pos = y


@njit(cache=True)
def pa_table(n, th, key, k0, plain, p0, seed, out):
    L = int(th[0])
    gam, ps1, ps2 = th[1], th[2], th[3]
    ich = int(th[4] * n)
    dmin = int(th[5])
    arec, a10, nu, pp = th[6], th[7], th[8], th[9]
    np.random.seed(seed)
    used = np.zeros(L + 2, np.uint8)
    lastocc = np.full(L + 2, -1, np.int64)
    prevocc = np.full(n, -1, np.int64)
    cnt = np.zeros(26, np.int64)
    for p in range(L):
        cnt[key[k0 + p]] += 1
    sub = B._subst(cnt)
    off = np.zeros(27, np.int64)
    for c in range(26):
        off[c + 1] = off[c] + cnt[c]
    P = np.empty(L, np.int64)
    idx = off[:26].copy()
    for p in range(1, L + 1):
        c = key[k0 + p - 1]
        P[idx[c]] = p
        idx[c] += 1
    CW = np.empty(L)
    for c in range(26):
        acc = 0.0
        for r in range(cnt[c]):
            acc += np.exp(-gam * r)
            CW[off[c] + r] = acc
    pos = 0
    for i in range(n):
        ch = sub[plain[p0 + i]]
        a = off[ch]
        b = off[ch + 1]
        ps = ps1 if i < ich else ps2
        y = -1
        if i > 0 and np.random.random() < ps:
            j = B._bsearch_right(P, a, b, pos + dmin)
            while j < b:
                cand = P[j]
                if (not (nu > 0.0 and used[cand] == 1 and np.random.random() < nu)
                        and B._habits_ok(out, i, cand, a10, arec)
                        and _ok_pair(out, i, prevocc, lastocc, pos, cand, pp)):
                    y = cand
                    break
                j += 1
        if y < 0:
            tot = CW[b - 1]
            cand = P[a]
            for _ in range(60):
                u = np.random.random() * tot
                j = B._bsearch_left(CW, a, b, u)
                if j >= b:
                    j = b - 1
                cand = P[j]
                if (cand != pos and not (nu > 0.0 and used[cand] == 1 and np.random.random() < nu)
                        and B._habits_ok(out, i, cand, a10, arec)
                        and _ok_pair(out, i, prevocc, lastocc, pos, cand, pp)):
                    y = cand
                    break
            if y < 0:
                y = cand
        _record(out, i, y, prevocc, lastocc)
        used[y] = 1
        pos = y


@njit(parallel=True, cache=True)
def run_batch(kind, n, TH, seeds, key, k0s, plain, p0s, seqs_out):
    Bn = TH.shape[0]
    Sx = np.empty((Bn, B.NST))
    for b in prange(Bn):
        out = np.zeros(n, np.int64)
        if kind == 1:
            pa_scan(n, TH[b], key, k0s[b], plain, p0s[b], seeds[b], out)
        else:
            pa_table(n, TH[b], key, k0s[b], plain, p0s[b], seeds[b], out)
        Sx[b] = B.stat_vec(out)
        if seqs_out.shape[0] == Bn:
            seqs_out[b] = out
    return Sx


# ============================================================================ models and priors
MODELS = {"PA_scan_gen": (1, "gen"), "PA_scan_doi": (1, "doi"), "PA_table_gen": (2, "gen"), "PA_table_doi": (2, "doi")}
PNAMES = {1: ["L", "p_r1", "p_r2", "tau", "R", "q", "m", "pk", "p_b", "dmin", "a_rec", "a10", "rho", "hm", "p_pair"],
          2: ["L", "gamma", "p_s1", "p_s2", "tau", "dmin", "a_rec", "a10", "nu", "p_pair"]}
PRIORS = {"L": "U{600..Lmax} (scan) / U{200..Lmax} (table); Lmax = 2000 (generic key), 1312 (DoI)",
          "p_pair": "U(0.7, 1): probability that a repeat of an already-written pair is refused",
          "rho": "U(-0.9, 0.9) (< 0 = novelty)", "hm": "U(0, 1) hundred-mark jumps", "nu": "U(0, 1) novelty (tables)",
          "other": "as in b3_fabrication_model.PRIOR_TEXT"}


def from_unit(kind, U, Lmax):
    U = np.clip(U, 0.0, 1 - 1e-12)

    def lu(u, a, b):
        return np.exp(np.log(a) + u * (np.log(b) - np.log(a)))

    def ii(u, lo, hi):
        return lo + np.floor(u * (hi - lo + 1))

    if kind == 2:
        return np.column_stack([ii(U[:, 0], 200, Lmax), lu(U[:, 1], 0.005, 1.0), U[:, 2], U[:, 3], U[:, 4],
                                ii(U[:, 5], 0, 10), U[:, 6], U[:, 7], U[:, 8], 0.7 + 0.3 * U[:, 9]])
    L = ii(U[:, 0], 600, Lmax)
    return np.column_stack([L, lu(U[:, 1], 0.02, 1.0), lu(U[:, 2], 0.02, 1.0), U[:, 3],
                            np.minimum(lu(U[:, 4], 20, 1000), L), 0.5 * U[:, 5], ii(U[:, 6], 0, 60),
                            0.2 + 0.8 * U[:, 7], 0.5 * U[:, 8], ii(U[:, 9], 0, 10), U[:, 10], U[:, 11],
                            -0.9 + 1.8 * U[:, 12], U[:, 13], 0.7 + 0.3 * U[:, 14]])


def simulate(model, TH, rng, n, seqs=False):
    kind, keyname = MODELS[model]
    Bn = len(TH)
    seeds = rng.integers(1, 2**31 - 1, Bn).astype(np.int64)
    if keyname == "doi":
        key, k0s = DOI_KEY, np.zeros(Bn, np.int64)
    else:
        key = GEN_KEY
        k0s = np.array([int(rng.integers(0, len(GEN_KEY) - int(L) - 1)) for L in TH[:, 0]], np.int64)
    p0s = rng.integers(0, len(ENG) - n - 1, Bn).astype(np.int64)
    so = np.zeros((Bn if seqs else 0, n), np.int64)
    X = run_batch(kind, n, np.ascontiguousarray(TH, np.float64), seeds, key, k0s, ENG, p0s, so)
    X = np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)
    return (X, so) if seqs else X


def dist(X, obs):
    return np.sqrt((((X[:, B.FIT_IDX] - obs[B.FIT_IDX]) / SCALE_B3) ** 2).sum(1))


NB1, NB2 = (4000, 4000) if K.SMOKE else (100_000, 100_000)


def build(model, n, obs, N1=NB1, N2=NB2, tag="B3"):
    f = K.OUT / f"h064_{tag}_{model}.npz"
    if f.exists():
        d = np.load(f)
        return {k: d[k] for k in d.files}
    kind, keyname = MODELS[model]
    Lmax = 1312 if keyname == "doi" else 2000
    P = len(PNAMES[kind])
    rng = np.random.default_rng(K.seed_of("h064", tag, model))
    t0 = time.time()
    U1 = rng.random((N1, P))
    X1 = np.concatenate([simulate(model, from_unit(kind, U1[b:b + 20000], Lmax), rng, n)
                         for b in range(0, N1, 20000)])
    d1 = dist(X1, obs)
    print(f"  {model}: {N1} prior sims in {time.time() - t0:.0f}s; nearest d {np.sort(d1)[:3]}", flush=True)
    mu, cov = B._fit_prop(U1[np.argsort(d1)[:2000]])
    U2 = B._prop_sample(rng, N2, P, mu, cov, 0.2, 5.0)
    X2 = np.concatenate([simulate(model, from_unit(kind, U2[b:b + 20000], Lmax), rng, n)
                         for b in range(0, N2, 20000)])
    w2 = 1.0 / B._prop_density(U2, mu, cov, 0.2, 5.0)
    out = dict(U1=U1, X1=X1.astype(np.float32), U2=U2, X2=X2.astype(np.float32), w2=w2, mu=mu, cov=cov)
    np.savez_compressed(f, **out)
    print(f"  {model}: IS round in {time.time() - t0:.0f}s total", flush=True)
    return out


def posterior(model, tab, obs, rng, k=2000):
    kind, keyname = MODELS[model]
    Lmax = 1312 if keyname == "doi" else 2000
    d2 = dist(tab["X2"].astype(np.float64), obs)
    w = tab["w2"]
    eps = EPS
    acc = np.where(d2 < eps)[0]
    while (len(acc) == 0 or B.is_evidence(d2, w, eps)[3] < 100) and eps < 6:
        eps += 0.25
        acc = np.where(d2 < eps)[0]
    wa = w[acc] / w[acc].sum()
    pick = acc[rng.choice(len(acc), k, p=wa)]
    TH = from_unit(kind, tab["U2"][pick], Lmax)
    THa = from_unit(kind, tab["U2"][acc], Lmax)
    ev = {e: B.is_evidence(d2, w, float(e))[0] for e in ("2.0", "2.5", "3.0")}
    d1 = dist(tab["X1"].astype(np.float64), obs)
    ev_prior = {e: float((d1 < float(e)).mean()) for e in ("2.0", "2.5", "3.0")}
    return {"eps_used": eps, "n_acc": int(len(acc)), "ESS": B.is_evidence(d2, w, eps)[3], "TH": TH,
            "post": B.posterior_summary(THa, w[acc], PNAMES[kind]), "evidence_IS": ev,
            "evidence_prior_table": ev_prior, "nearest_d": float(np.sort(d2)[0])}


def f_posterior_predictive(rng, k):
    """Pseudo-B3s from F's posterior predictive: the cached importance draws of b3_fabrication_model
    (each row's statistics were simulated from its own parameter draw) within eps = 2.5 of B3, resampled
    by importance weight."""
    rounds = [np.load(B.CACHE / f"is_B3_F_300000_r{r}.npz") for r in (1, 2)]
    U = np.concatenate([r["U"] for r in rounds])
    X = np.concatenate([r["X"] for r in rounds]).astype(np.float64)
    q = np.mean([B._prop_density(U, r["mu"], r["cov"], 0.2, 5.0) for r in rounds], axis=0)
    w = 1.0 / q
    obs = B.stat_vec(B.B3)
    d = dist(X, obs)
    acc = np.where(d < EPS)[0]
    return X[acc[rng.choice(len(acc), k, p=w[acc] / w[acc].sum())]]


HELD22 = np.array([B.SI[x] for x in B.HELD_STATS if x != "tens_chi2_distinct"])


def joint_p(obs, R, idx):
    return B.joint_heldout_p(obs, R, idx)["p_min_p"]


def run_build():
    obs = B.stat_vec(B.B3)
    for m in MODELS:
        build(m, len(B.B3), obs)


def prereg(n_ctrl=20 if K.SMOKE else 200):
    obs = B.stat_vec(B.B3)
    rng = np.random.default_rng(K.seed_of("h064prereg"))
    FX = f_posterior_predictive(rng, n_ctrl)
    out = {"row": "H064", "written": K.now(), "alpha": K.ALPHA, "decision_rule": (
        "a model reproduces B3's fingerprint unless its joint held-out check (min p over the 22 pre-registered "
        "held-out statistics of b3_fabrication_model other than tens_chi2_distinct, calibrated on its own "
        "posterior-predictive replicates) has p < 0.01; the x10-x19 crowding (tens_chi2_distinct) is reported "
        "separately (two-sided predictive p)"), "models": {}, "priors": PRIORS}
    for m in MODELS:
        tab = build(m, len(B.B3), obs)
        po = posterior(m, tab, obs, rng)
        R = simulate(m, po["TH"], rng, len(B.B3))
        np.save(K.OUT / f"h064_reps_{m}.npy", R.astype(np.float32))
        # size: pseudo-data from the model itself (leave-one-out against the other replicates)
        sz = np.array([joint_p(R[j], np.delete(R, j, 0), HELD22) for j in range(n_ctrl)])
        pw = np.array([joint_p(FX[j], R, HELD22) for j in range(len(FX))])
        pw23 = np.array([joint_p(FX[j], R, B.HELD_IDX) for j in range(len(FX))])
        bf = {e: (EV_F_B3[e]["F"] / po["evidence_IS"][e]) if po["evidence_IS"][e] > 0 else float("inf")
              for e in po["evidence_IS"]}
        out["models"][m] = {"eps_used": po["eps_used"], "n_accepted": po["n_acc"], "ESS": po["ESS"],
                            "nearest_distance": po["nearest_d"], "posterior": po["post"],
                            "evidence_IS": po["evidence_IS"], "evidence_prior_table": po["evidence_prior_table"],
                            "BF_F_over_model_FIT_stats": bf,
                            "size_rejection_rate_at_0.01": float((sz < K.ALPHA).mean()),
                            "power_vs_F_pseudo_B3_at_0.01": float((pw < K.ALPHA).mean()),
                            "power_vs_F_pseudo_B3_at_0.05": float((pw < 0.05).mean()),
                            "power_vs_F_all23_at_0.01_secondary": float((pw23 < K.ALPHA).mean()),
                            "band_power": K.band(float((pw < K.ALPHA).mean()))}
        print(m, {k: v for k, v in out["models"][m].items() if k not in ("posterior",)}, flush=True)
    K.save("h064_prereg", out)


def score():
    pre = K.load("h064_prereg")
    assert pre is not None
    obs = B.stat_vec(B.B3)
    res = {"row": "H064", "scored": K.now(), "prereg_written": pre["written"], "models": {}}
    for m in MODELS:
        R = np.load(K.OUT / f"h064_reps_{m}.npy").astype(np.float64)
        pv = B.ppc_pvalues(obs, R)
        jt = B.joint_heldout_p(obs, R, HELD22)
        j23 = B.joint_heldout_p(obs, R, B.HELD_IDX)
        held = {s: pv[s] for s in B.HELD_STATS}
        fails = sorted([(s, v["p_two_sided"]) for s, v in held.items() if v["p_two_sided"] < 0.05], key=lambda t: t[1])
        res["models"][m] = {"joint_heldout_22_primary": jt, "joint_heldout_all23": j23,
                            "reproduces_B3": bool(jt["p_min_p"] >= K.ALPHA),
                            "tens_chi2_p": pv["tens_chi2_distinct"]["p_two_sided"],
                            "heldout_failures_p_lt_0.05": fails, "ppc": pv,
                            "key": {s: {"obs": pv[s]["observed"], "pred_mean": pv[s]["pred_mean"],
                                        "pred_sd": pv[s]["pred_sd"], "p": pv[s]["p_two_sided"]}
                                    for s in ("repeated_pairs_R1", "coverage_1_99", "top10_share",
                                              "reuse_gap_median_log", "tens_chi2_distinct", "run_P_le3",
                                              "frac_big_down", "max_uses", "singleton_share")}}
        print(m, "joint p(min p)", round(jt["p_min_p"], 4), "fails", [(a, round(b, 3)) for a, b in fails], flush=True)
    K.save("h064_score", res)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "build":
        run_build()
    elif cmd == "prereg":
        prereg()
    elif cmd == "score":
        score()
    elif cmd == "all":
        run_build()
        prereg()
        score()
