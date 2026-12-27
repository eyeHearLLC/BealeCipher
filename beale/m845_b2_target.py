"""M8.45 (ledger H263): the B3 fabrication-versus-genuine analysis run unchanged on B2, a known-genuine cipher.

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m845_b2_target <command> [variant] [arm]

Commands (in the order they are run)
    setup                    link the cached B3 tables and importance draws into this workstream's cache
    repro                    control for this code: rerun the stored B3 analysis through the wrapper and compare
    prep <variant>           FIT stage for the real B2 of that variant: prior tables and importance-sampling
                             draws only. No Bayes factor, no held-out check and no verdict is computed or printed
                             (the held-out verdict is scored only after the freeze).
    prep_fab <variant>       the same for the fabrication arm's tailored draws (target = B3, or the arm's centroid)
    pseudo <variant>         draw the pseudo-ciphers of both arms (genuine posterior fitted to B2; fabrication
                             posterior fitted to B3) and save them
    score <variant> <arm>    score the pseudo-ciphers of one arm with the light pipeline (resumable, jsonl)
    controls <variant>       size and power from the scored arms, with Wilson intervals
    freeze                   write data/derived/b2_known_genuine/frozen.json (rule, K, seeds, size, power)
    real <variant>           after the freeze: the full B3 pipeline (`analyze_target`) on the real B2, and the rule
    report                   assemble results/b2_known_genuine.json

Variants: c618 = B2[:618], corpus key (B3's cached prior tables); c763 = full B2, corpus key (new tables);
          d618 / d763 = the same with B2's true key (Beale's Declaration numbering, 1312 words) for every
          genuine model. Details in results/b2_known_genuine.md.

Light pipeline (used for the pseudo-ciphers, and on the real data as a concordance check): the importance-sampling
draws of a target of the same kind are reweighted by the distance to the pseudo-cipher (the same device as the
calibration step of b3_fabrication_model.analyze_target, which scores pseudo-data with the draws of the real target),
the posterior is the draws within eps = 2.5 (widened by 0.25 until the effective sample size reaches 100, at most 6),
2,000 replicates per model are simulated from it, and the 23 held-out statistics are checked exactly as in B3.
"""
import os

os.environ.setdefault("NUMBA_NUM_THREADS", "2")

import contextlib  # noqa: E402
import copy  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import b3_fabrication_model as B  # noqa: E402
from beale import stats as S  # noqa: E402

OUT = ROOT / "data/derived/b2_known_genuine"
CACHE = OUT / "cache"
RUNLOG = OUT / "run.log"
B3_CACHE = ROOT / "data/derived/b3_fabrication"
B3_JSON = ROOT / "results/B3_fabrication_model.json"
REPORT_JSON = ROOT / "results/b2_known_genuine.json"

MODELS = list(B.MAIN)  # F, G_scan_E, G_scan_N, G_table_E, G_table_N
GEN = [m for m in MODELS if not B.is_fab(m)]
C = S.load_ciphers()
B2_FULL = np.array(C["B2"], np.int64)
B3C = np.array(C["B3"], np.int64)
LET, _ = S.load_doi()
DOIKEY = np.array([ord(LET[k]) - 97 for k in range(1, 1313)], np.int8)  # the true key: 1312 word initials
LMAX = 2000
N_REF, N_IS = B.N_REF, B.N_IS
EPS = 2.5
N_PPC = 2000

VARIANTS = {
    "c618": dict(n=618, key="corpus", tag="B2c618", desc="B2[:618], unknown corpus key (B3's cached prior tables)"),
    "c763": dict(n=763, key="corpus", tag="B2c763", desc="full B2 (763), unknown corpus key"),
    "d618": dict(n=618, key="doi", tag="B2d618", desc="B2[:618], genuine models keyed on B2's true key (Declaration)"),
    "d763": dict(n=763, key="doi", tag="B2d763", desc="full B2 (763), genuine models keyed on B2's true key"),
}
for v in VARIANTS.values():
    v["fab_tag"] = v["tag"] + "fab"
VARIANTS["c618"]["fab_tag"] = "B3"  # the fabrication arm at n = 618 with the corpus key is tailored to B3: its own cached draws


def log(msg):
    OUT.mkdir(parents=True, exist_ok=True)
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
    print(line, flush=True)
    with open(RUNLOG, "a") as f:
        f.write(line + "\n")


# ============================================================================ variant plumbing
_orig = dict(simulate_stats=B.simulate_stats, from_unit=B.from_unit, CACHE=B.CACHE)


def _from_unit_doi(kind, U, Lmax):
    TH = _orig["from_unit"](kind, U, Lmax)
    if not kind.startswith("fab"):  # genuine models: the key is the Declaration, L = 1312 words, k0 = 0
        TH = np.array(TH, np.float64)
        TH[:, 0] = 1312
        if kind.startswith("scan"):
            TH[:, 4] = np.minimum(TH[:, 4], 1312)
    return TH


def _simulate_stats_doi(model, TH, rng, n, seqs=False, plain_override=None):
    """b3_fabrication_model.simulate_stats with the Declaration as the key of every genuine model."""
    kind, _, pl = B.MODELS[model]
    pl = plain_override or pl
    Bn = len(TH)
    seeds = rng.integers(1, 2**31 - 1, Bn)
    k0s = np.zeros(Bn, np.int64)
    if pl == "E":
        plain, p0s = B.ENG, rng.integers(0, len(B.ENG) - n - 1, Bn)
    elif pl == "N":
        plain, p0s = B.NAMES, rng.integers(0, B.N_LISTS, Bn) * B.NMAX
    elif pl == "T":
        plain, p0s = B.eng_shuffled(), rng.integers(0, len(B.ENG) - n - 1, Bn)
    else:
        plain, p0s = B.DUMMY, np.zeros(Bn, np.int64)
    f = B.run_seqs if seqs else B.run_stats
    X = f(kind, n, np.ascontiguousarray(TH, np.float64), seeds.astype(np.int64), DOIKEY, k0s, plain,
          p0s.astype(np.int64))
    return X if seqs else np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)


@contextlib.contextmanager
def use(variant):
    """Point the unchanged b3_fabrication_model code at this workstream's cache (and, for d*, at the true key)."""
    key = "corpus" if variant is None else VARIANTS[variant]["key"] if variant in VARIANTS else variant
    try:
        B.CACHE = CACHE
        CACHE.mkdir(parents=True, exist_ok=True)
        if key == "doi":
            B.simulate_stats, B.from_unit = _simulate_stats_doi, _from_unit_doi
        yield
    finally:
        B.simulate_stats, B.from_unit, B.CACHE = _orig["simulate_stats"], _orig["from_unit"], _orig["CACHE"]


def link(src, dst):
    if dst.exists() or dst.is_symlink():
        return
    dst.symlink_to(src)


def setup():
    """Read-only links to the B3 caches (tables and importance draws of the real B3), under this workstream's cache."""
    CACHE.mkdir(parents=True, exist_ok=True)
    for m in MODELS:
        link(B3_CACHE / f"ref_B3_{m}_{N_REF}.npz", CACHE / f"ref_B3_{m}_{N_REF}.npz")
        for r in (1, 2):
            link(B3_CACHE / f"is_B3_{m}_{N_IS}_r{r}.npz", CACHE / f"is_B3_{m}_{N_IS}_r{r}.npz")
    # B2[:618] with the corpus key has B3's length, so B3's prior tables are valid for it (they do not depend on the target)
    for m in MODELS:
        link(B3_CACHE / f"ref_B3_{m}_{N_REF}.npz", CACHE / f"ref_B2c618_{m}_{N_REF}.npz")
    # F does not use a key: its tables at n = 618 serve the true-key variant too
    link(B3_CACHE / f"ref_B3_F_{N_REF}.npz", CACHE / f"ref_B2d618_F_{N_REF}.npz")
    log("setup: cache links made")


def real_obs(variant):
    n = VARIANTS[variant]["n"]
    return B2_FULL[:n].copy()


# ============================================================================ fit stage (no verdicts)
def prepare(obs_vec, tag, n, models=MODELS, seed=7):
    """The stage-1 / stage-2 prelude of b3_fabrication_model.analyze_target: prior tables, the distance, the
    importance-sampling draws. Prints nothing about model choice. obs_vec: statistic vector of the target."""
    t0 = time.time()
    tables = {m: B.build_table(m, N_REF, n, seed=1000 + 17 * list(B.MODELS).index(m), Lmax=LMAX, tag=tag)
              for m in models}
    abc = B.Abc(tables, obs_vec, B.FIT_IDX)
    d = abc.dist(obs_vec)
    ISD = {}
    for i, m in enumerate(models):
        loc, _ = abc.nearest_of(d, i, 2000)
        ISD[m] = B.is_draws(m, tables[m][0][loc], N_IS, n, LMAX, tag, seed=5000 + 17 * list(B.MODELS).index(m),
                            abc=abc, obs=obs_vec)
    D = {m: abc.dist_X(ISD[m][2], obs_vec) for m in models}
    log(f"prepare {tag}: tables + importance draws ready ({time.time() - t0:.0f}s)")
    return dict(tables=tables, abc=abc, ISD=ISD, D=D, n=n, obs=obs_vec, tag=tag)


def local_scale(abc, o, pilot_frac=0.01):
    """Abc.__init__'s distance scale for another target: the sd of the 1% of pooled prior simulations nearest it."""
    o32 = o[abc.cols].astype(np.float32)
    d1 = np.sqrt((((abc.Xf - o32) / abc.scale_mad) ** 2).sum(1))
    k1 = int(len(d1) * pilot_frac)
    acc = np.argpartition(d1, k1)[:k1]
    return (abc.Xf[acc].astype(np.float64).std(0) + 1e-9).astype(np.float32)


def posterior_pick(D, w, rng, n_pick, eps=EPS):
    """b3_fabrication_model.analyze_target's rule: draws within eps, eps widened by 0.25 until ESS >= 100 (cap 6)."""
    eps_m = eps
    acc = np.where(D < eps_m)[0]
    while (len(acc) == 0 or B.is_evidence(D, w, eps_m)[3] < 100) and eps_m < 6:
        eps_m += 0.25
        acc = np.where(D < eps_m)[0]
    wa = w[acc] / w[acc].sum()
    return eps_m, acc, wa, acc[rng.choice(len(acc), n_pick, p=wa)]


# ============================================================================ scoring (light pipeline)
def count_calibration(obs, R, idx):
    """Calibrated count test on the held-out statistics: the number of them with two-sided p < 0.05, compared with
    the same count over the model's own replicates (each replicate's p taken within the replicate cloud, as in
    b3_fabrication_model.joint_heldout_p). Returns (count, p = P_rep(count >= observed), 99th percentile, mean)."""
    Rh = R[:, idx]
    n = len(Rh)
    P = np.empty_like(Rh)
    for j in range(Rh.shape[1]):
        srt = np.sort(Rh[:, j])
        lo = np.searchsorted(srt, Rh[:, j], side="right") / n
        hi = 1 - np.searchsorted(srt, Rh[:, j], side="left") / n
        P[:, j] = np.minimum(1, 2 * np.minimum(lo, hi))
    cnt_rep = (P < 0.05).sum(1)
    po = np.array([min(1.0, 2 * min((Rh[:, j] <= obs[idx][j]).mean(), (Rh[:, j] >= obs[idx][j]).mean()))
                   for j in range(Rh.shape[1])])
    c_obs = int((po < 0.05).sum())
    return c_obs, float((cnt_rep >= c_obs).mean()), float(np.quantile(cnt_rep, 0.99)), float(cnt_rep.mean())


def score_light(obs, prep, rng, n_ppc=N_PPC):
    """Held-out check of every model for one target `obs` (a statistic vector), with the draws of `prep`."""
    abc = copy.copy(prep["abc"])
    abc.scale = local_scale(abc, obs)
    n = prep["n"]
    per, ev = {}, []
    for m in MODELS:
        U, TH, X, w = prep["ISD"][m]
        D = abc.dist_X(X, obs)
        eps_m, acc, wa, pick = posterior_pick(D, w, rng, n_ppc)
        ev.append(B.is_evidence(D, w, EPS)[0])
        R = B.simulate_stats(m, TH[pick], rng, n)
        pv = B.ppc_pvalues(obs, R)
        jt = B.joint_heldout_p(obs, R, B.HELD_IDX)
        c_obs, p_count, c_q99, c_mean = count_calibration(obs, R, B.HELD_IDX)
        per[m] = {"eps_used": eps_m, "p_count": p_count, "count_q99": c_q99, "count_rep_mean": c_mean, "ESS": B.is_evidence(D, w, eps_m)[3], "n_accepted": int(len(acc)),
                  "p_sum_z2": jt["p_sum_z2"], "p_min_p": jt["p_min_p"], "n_p05": jt["n_p_below_0.05"],
                  "n_p01": jt["n_p_below_0.01"],
                  "heldout_p": [round(pv[s]["p_two_sided"], 4) for s in B.HELD_STATS]}
    bf = B.family_bf(ev, MODELS)
    return {"models": per, "BF_avg_eps2.5": bf[0], "BF_best_eps2.5": bf[1]}


# ============================================================================ decision rules (frozen)
ALPHA = 0.01
RULES = {
    "Q": "family-wise alpha = 0.01, calibrated count: a model is rejected if the number of its held-out statistics with "
         "two-sided p < 0.05 is at least as large as in fewer than 1% of its own 2,000 posterior-predictive replicates "
         "(each replicate's p taken within the replicate cloud). fabrication, genuine, both_adequate and neither are "
         "defined as for P.",
    "P": "family-wise alpha = 0.01: a model is adequate if its joint held-out check (sum of squared z over the 23 "
         "held-out statistics, calibrated on its own 2,000 posterior-predictive replicates) has p >= 0.01. "
         "fabrication = F adequate and all four genuine models rejected; genuine = F rejected and at least one "
         "genuine model adequate; both_adequate = F and at least one genuine model adequate; neither = all rejected.",
    "C": "the report's own count rule: n = number of the 23 held-out statistics with two-sided posterior-predictive "
         "p < 0.05 (about 1 expected by chance). fabrication = n_F <= 2 and every genuine model has n >= 4; "
         "genuine = the best genuine model has n <= 2 and n_F >= 4; both_adequate = n_F <= 2 and the best genuine "
         "model has n <= 2; unclear = anything else.",
}


def verdict_P(p):
    ad_f = p["F"] >= ALPHA
    ad_g = [p[m] >= ALPHA for m in GEN]
    if ad_f and not any(ad_g):
        return "fabrication"
    if (not ad_f) and any(ad_g):
        return "genuine"
    if ad_f and any(ad_g):
        return "both_adequate"
    return "neither"


def verdict_Q(p):
    return verdict_P(p)  # same logic on the calibrated count p (a model is adequate if p >= 0.01)


def verdict_C(nf):
    n_f, n_g = nf["F"], min(nf[m] for m in GEN)
    if n_f <= 2 and n_g >= 4:
        return "fabrication"
    if n_g <= 2 and n_f >= 4:
        return "genuine"
    if n_f <= 2 and n_g <= 2:
        return "both_adequate"
    return "unclear"


def verdicts(per):
    out = {"P": verdict_P({m: per[m]["p_sum_z2"] for m in MODELS}),
           "C": verdict_C({m: per[m]["n_p05"] for m in MODELS})}
    if all("p_count" in per[m] for m in MODELS):
        out["Q"] = verdict_Q({m: per[m]["p_count"] for m in MODELS})
    return out


def wilson(k, n, z=1.959964):
    if n == 0:
        return (float("nan"),) * 3
    ph = k / n
    den = 1 + z * z / n
    c = (ph + z * z / (2 * n)) / den
    h = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / den
    return ph, max(0.0, c - h), min(1.0, c + h)


# ============================================================================ pseudo-ciphers
K_DEFAULT = {"c618": 500, "d618": 500, "c763": 500, "d763": 500}
SEEDS = {"c618": 845_100, "d618": 845_200, "c763": 845_300, "d763": 845_400}  # + 1 gen arm, + 2 fab arm, + 3 scoring


def b3_posterior_f(prepB3, rng, k):
    """K parameter sets of the fabrication posterior fitted to B3 (the draws within eps = 2.5, by weight)."""
    U, TH, X, w = prepB3["ISD"]["F"]
    D = prepB3["D"]["F"]
    eps_m, acc, wa, pick = posterior_pick(D, w, rng, k)
    return TH[pick], eps_m


def genuine_posterior(prep, rng, k):
    """K (model, parameter set) draws of the genuine family fitted to the real B2 of this variant: the model by its
    evidence within the genuine family at eps = 2.5, the parameters by importance weight within eps."""
    ev = np.array([B.is_evidence(prep["D"][m], prep["ISD"][m][3], EPS)[0] for m in GEN])
    pm = ev / ev.sum()
    which = rng.choice(len(GEN), k, p=pm)
    TH_by, info = [], {"genuine_model_weights": dict(zip(GEN, map(float, pm)))}
    out = []
    for j, m in enumerate(GEN):
        cnt = int((which == j).sum())
        if cnt == 0:
            continue
        U, TH, X, w = prep["ISD"][m]
        eps_m, acc, wa, pick = posterior_pick(prep["D"][m], w, rng, cnt)
        info[m] = {"eps_used": eps_m, "n_draws": cnt}
        out += [(m, TH[i]) for i in pick]
    order = rng.permutation(len(out))
    return [out[i] for i in order], info


def simulate_seqs(model, TH_rows, rng, n):
    return B.simulate_stats(model, np.array(TH_rows), rng, n, seqs=True)


def gen_pseudo(variant, prepB2, k, seed):
    rng = np.random.default_rng(seed)
    draws, info = genuine_posterior(prepB2, rng, k)
    n = VARIANTS[variant]["n"]
    seqs, gm = [], []
    for m in GEN:
        rows = [t for mm, t in draws if mm == m]
        if rows:
            X = simulate_seqs(m, rows, rng, n)
            seqs += list(X)
            gm += [m] * len(rows)
    return np.array(seqs), gm, info


def gen_pseudo_fab(variant, prepB3, k, seed):
    rng = np.random.default_rng(seed)
    TH, eps_m = b3_posterior_f(prepB3, rng, k)
    n = VARIANTS[variant]["n"]
    X = B.simulate_stats("F", TH, rng, n, seqs=True)
    return np.array(X), {"F_posterior_eps_used": eps_m}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def decision_code_hash():
    """Hash of the source of everything that turns a pipeline output into a verdict, so that a later edit of this
    file that touched the rule would show."""
    import inspect
    src = "".join(inspect.getsource(f) for f in (verdict_P, verdict_Q, verdict_C, verdicts, count_calibration,
                                                  score_light, posterior_pick, local_scale, wilson))
    src += json.dumps(RULES, sort_keys=True) + repr(ALPHA) + repr((EPS, N_PPC))
    return hashlib.sha256(src.encode()).hexdigest()


def pseudo_path(variant, arm):
    return OUT / f"pseudo_{variant}_{arm}.npz"


def scores_path(variant, arm):
    return OUT / f"scores2_{variant}_{arm}.jsonl"


def load_prep(variant, which):
    """Prepared draws: which = 'real' (target = the real B2 of the variant) or 'fab' (the fabrication arm's)."""
    v = VARIANTS[variant]
    n = v["n"]
    if which == "fab" and v["fab_tag"] != "B3":  # same prior tables as the variant's real target
        for m in MODELS:
            src = CACHE / f"ref_{v['tag']}_{m}_{N_REF}.npz"
            if src.exists() or src.is_symlink():
                link(src.resolve(), CACHE / f"ref_{v['fab_tag']}_{m}_{N_REF}.npz")
    with use(variant):
        if which == "real":
            obs = B.stat_vec(real_obs(variant))
            return prepare(obs, v["tag"], n)
        cen = OUT / f"centroid_{variant}.npy"
        if variant.endswith("618"):
            obs = B.stat_vec(B3C)
        else:
            obs = np.load(cen)
        return prepare(obs, v["fab_tag"], n)


def prep_fab_obs(variant, prepB3_n618):
    """Statistic vector the fabrication arm's draws are tailored to: B3 itself at n = 618; at n = 763 the
    centroid (elementwise median) of the arm's pseudo-ciphers."""
    n = VARIANTS[variant]["n"]
    if n == 618:
        return B.stat_vec(B3C)
    p = pseudo_path(variant, "fab")
    X = np.load(p)["X"]
    cen = np.median(np.array([B.stat_vec(np.asarray(x, np.int64)) for x in X]), 0)
    np.save(OUT / f"centroid_{variant}.npy", cen)
    return cen


# ============================================================================ commands
def cmd_setup():
    setup()


def _b3_prep():
    """The real B3's cached tables and importance draws (target = B3), read through this workstream's links."""
    with use("c618"):  # key irrelevant for F; tables and draws are the cached B3 ones
        obs = B.stat_vec(B3C)
        return prepare(obs, "B3", 618)


def cmd_repro():
    """Control for this code: the stored B3 analysis, rerun through the wrapper from the cached draws."""
    setup()
    stored = json.loads(B3_JSON.read_text())["B3"]
    t0 = time.time()
    with use("c618"):
        res = B.analyze_target(B3C, "B3", MODELS, N_REF, N_IS)
    (OUT / "repro_B3.json").write_text(json.dumps(res, indent=1, default=float))
    cmp = {"BF_by_eps": {}, "joint_heldout": {}, "ppc_max_abs_diff": {}, "calibration": {}}
    for e, v in stored["stage2_importance_sampling"]["by_eps"].items():
        r = res["stage2_importance_sampling"]["by_eps"][e]
        cmp["BF_by_eps"][e] = {"stored_avg": v["BF_avg"], "rerun_avg": r["BF_avg"], "stored_best": v["BF_best"],
                               "rerun_best": r["BF_best"], "stored_avg_boot": v["BF_avg_boot_q05_q50_q95"],
                               "rerun_avg_boot": r["BF_avg_boot_q05_q50_q95"]}
    worst = 0.0
    for m in MODELS:
        sj, rj = stored["per_model"][m]["joint_heldout"], res["per_model"][m]["joint_heldout"]
        cmp["joint_heldout"][m] = {k: [sj[k], rj[k]] for k in ("p_sum_z2", "p_min_p", "n_p_below_0.05")}
        d = max(abs(stored["per_model"][m]["ppc"][s]["p_two_sided"] - res["per_model"][m]["ppc"][s]["p_two_sided"])
                for s in B.STAT_NAMES)
        dm = max(abs(stored["per_model"][m]["ppc"][s]["pred_mean"] - res["per_model"][m]["ppc"][s]["pred_mean"])
                 for s in B.STAT_NAMES)
        cmp["ppc_max_abs_diff"][m] = {"p_two_sided": d, "pred_mean": dm}
        worst = max(worst, d)
    for m in MODELS:
        cmp["calibration"][m] = {"stored": stored["calibration_fit_stat_BF"][m]["log10_BF_avg_q05_q25_q50_q75_q95"],
                                 "rerun": res["calibration_fit_stat_BF"][m]["log10_BF_avg_q05_q25_q50_q75_q95"]}
    cmp["factor_R1_lower_bound"] = [stored["predictive_factor_R1"]["factor_vs_genuine_avg_lower_bound"],
                                    res["predictive_factor_R1"]["factor_vs_genuine_avg_lower_bound"]]
    cmp["largest_abs_diff_in_any_held_out_or_fit_p"] = worst
    cmp["verdicts_from_stored"] = verdicts({m: {"p_sum_z2": stored["per_model"][m]["joint_heldout"]["p_sum_z2"],
                                                 "n_p05": stored["per_model"][m]["joint_heldout"]["n_p_below_0.05"]}
                                            for m in MODELS})
    cmp["verdicts_from_rerun"] = verdicts({m: {"p_sum_z2": res["per_model"][m]["joint_heldout"]["p_sum_z2"],
                                                "n_p05": res["per_model"][m]["joint_heldout"]["n_p_below_0.05"]}
                                           for m in MODELS})
    cmp["seconds"] = time.time() - t0
    (OUT / "repro_B3_comparison.json").write_text(json.dumps(cmp, indent=1, default=float))
    log(f"repro: done in {cmp['seconds']:.0f}s; largest |dp| = {worst:.3g}; verdicts {cmp['verdicts_from_rerun']}")


def cmd_prep(variant):
    setup()
    load_prep(variant, "real")  # builds / loads tables and draws only; no model choice is computed


def cmd_prep_fab(variant):
    setup()
    n = VARIANTS[variant]["n"]
    if n == 618:
        obs = B.stat_vec(B3C)
    else:
        if not pseudo_path(variant, "fab").exists():
            raise SystemExit("run `pseudo` first: the n = 763 fabrication arm is tailored to its pseudo-ciphers")
        obs = prep_fab_obs(variant, None)
    v = VARIANTS[variant]
    for m in MODELS:  # same prior tables as the variant's real target
        src = CACHE / f"ref_{v['tag']}_{m}_{N_REF}.npz"
        if v["fab_tag"] != "B3" and (src.exists() or src.is_symlink()):
            link(src.resolve(), CACHE / f"ref_{v['fab_tag']}_{m}_{N_REF}.npz")
    with use(variant):
        prepare(obs, v["fab_tag"], n)


def cmd_pseudo(variant):
    setup()
    v = VARIANTS[variant]
    K = K_DEFAULT[variant]
    base = SEEDS[variant]
    t0 = time.time()
    # genuine arm: posterior fitted to the real B2 of this variant (fit stage only; no held-out verdict is looked at)
    if not pseudo_path(variant, "gen").exists():
        prepB2 = load_prep(variant, "real")
        with use(variant):
            seqs, gm, info = gen_pseudo(variant, prepB2, K, base + 1)
        np.savez_compressed(pseudo_path(variant, "gen"), X=seqs, model=np.array(gm))
        (OUT / f"pseudo_{variant}_gen.info.json").write_text(json.dumps(info, indent=1))
        log(f"pseudo {variant} gen arm: {len(seqs)} sequences ({time.time() - t0:.0f}s) {info['genuine_model_weights']}")
        del prepB2
    if not pseudo_path(variant, "fab").exists():
        prepB3 = _b3_prep()
        with use(variant):
            seqs, info = gen_pseudo_fab(variant, prepB3, K, base + 2)
        np.savez_compressed(pseudo_path(variant, "fab"), X=seqs)
        (OUT / f"pseudo_{variant}_fab.info.json").write_text(json.dumps(info, indent=1))
        log(f"pseudo {variant} fab arm: {len(seqs)} sequences ({time.time() - t0:.0f}s) {info}")


def cmd_score(variant, arm, limit=None):
    v = VARIANTS[variant]
    n = v["n"]
    X = np.load(pseudo_path(variant, arm))["X"]
    gm = np.load(pseudo_path(variant, arm))["model"] if arm == "gen" else None
    f = scores_path(variant, arm)
    done = set()
    if f.exists():
        for line in f.read_text().splitlines():
            done.add(json.loads(line)["i"])
    prep = load_prep(variant, "real" if arm == "gen" else "fab")
    stop = OUT / "STOP"
    t0 = time.time()
    with use(variant):
        for i in range(len(X)):
            if i in done:
                continue
            if stop.exists() or (limit is not None and i >= limit):
                log(f"score {variant} {arm}: stopped at {i}")
                return
            obs = B.stat_vec(np.asarray(X[i], np.int64))
            rng = np.random.default_rng([SEEDS[variant] + 3, 1 if arm == "gen" else 2, i])
            res = score_light(obs, prep, rng)
            res["i"] = i
            res["verdict"] = verdicts(res["models"])
            if gm is not None:
                res["generating_model"] = str(gm[i])
            with open(f, "a") as fh:
                fh.write(json.dumps(res, default=float) + "\n")
            if (i + 1) % 20 == 0:
                log(f"score {variant} {arm}: {i + 1}/{len(X)} ({(time.time() - t0) / (i + 1 - len(done)):.1f}s each)")
    log(f"score {variant} {arm}: finished")


def read_scores(variant, arm):
    f = scores_path(variant, arm)
    return [json.loads(x) for x in f.read_text().splitlines()] if f.exists() else []


def summarize_arm(rows):
    out = {"K": len(rows)}
    for rule in ("P", "C", "Q"):
        cls = {}
        for r in rows:
            cls[r["verdict"][rule]] = cls.get(r["verdict"][rule], 0) + 1
        out[rule] = {"counts": cls}
        for k in ("fabrication", "genuine", "both_adequate", "neither", "unclear"):
            if k in cls or k in ("fabrication", "genuine"):
                p, lo, hi = wilson(cls.get(k, 0), len(rows))
                out[rule][f"rate_{k}"] = {"rate": p, "wilson95": [lo, hi], "k": cls.get(k, 0)}
    # adequacy of each model (p >= 0.01 under the joint check) and mean counts
    out["adequate_rate_P"] = {m: float(np.mean([r["models"][m]["p_sum_z2"] >= ALPHA for r in rows])) for m in MODELS}
    out["adequate_rate_Q"] = {m: float(np.mean([r["models"][m]["p_count"] >= ALPHA for r in rows])) for m in MODELS}
    out["mean_n_p05"] = {m: float(np.mean([r["models"][m]["n_p05"] for r in rows])) for m in MODELS}
    out["BF_avg_median"] = float(np.median([r["BF_avg_eps2.5"] for r in rows]))
    out["frac_BF_gt1"] = float(np.mean([r["BF_avg_eps2.5"] > 1 for r in rows]))
    return out


def cmd_controls(variant):
    gen, fab = read_scores(variant, "gen"), read_scores(variant, "fab")
    res = {"variant": variant, "desc": VARIANTS[variant]["desc"], "pseudo_genuine_arm": summarize_arm(gen),
           "pseudo_fabrication_arm": summarize_arm(fab)}
    if gen:
        by = {}
        for m in GEN:
            rr = [r for r in gen if r.get("generating_model") == m]
            if rr:
                by[m] = {"K": len(rr), "P_rate_fabrication": wilson(sum(r["verdict"]["P"] == "fabrication" for r in rr), len(rr)),
                         "C_rate_fabrication": wilson(sum(r["verdict"]["C"] == "fabrication" for r in rr), len(rr)),
                         "Q_rate_fabrication": wilson(sum(r["verdict"]["Q"] == "fabrication" for r in rr), len(rr))}
        res["pseudo_genuine_by_generating_model"] = by
    (OUT / f"controls_{variant}.json").write_text(json.dumps(res, indent=1, default=float))
    log(f"controls {variant}: false-fabrication P {res['pseudo_genuine_arm']['P']['rate_fabrication']} "
        f"C {res['pseudo_genuine_arm']['C']['rate_fabrication']}; detection P "
        f"{res['pseudo_fabrication_arm']['P']['rate_fabrication']} C {res['pseudo_fabrication_arm']['C']['rate_fabrication']}")
    return res


def band(power):
    return "closed" if power >= 0.8 else "evidence against" if power >= 0.5 else "too weak to decide"


def cmd_freeze(variants):
    """Write the frozen decision record: rule, K, seeds, measured size and power, hashes of the pseudo-cipher files."""
    rec = {"frozen_at": time.strftime("%Y-%m-%d %H:%M:%S %z"), "workstream": "M8.45 (H263)",
           "decision_rules": RULES, "alpha": ALPHA, "headline_rule": "C",
           "band_rule": ("band by the detection rate of the rule on pseudo-ciphers from the fabrication posterior fitted "
                         "to B3 (the planted control): >= 0.80 closed, 0.50-0.80 evidence against, < 0.50 too weak to "
                         "decide; B2 'not called a fabrication' is the null result."),
           "posterior_eps": EPS, "eps_widen_rule": "by 0.25 until ESS >= 100, cap 6 (as analyze_target)",
           "n_replicates_per_model": N_PPC, "real_pipeline_seed": 7, "N_ref": N_REF, "N_is": N_IS,
           "K": {v: K_DEFAULT[v] for v in variants}, "seeds": {v: SEEDS[v] for v in variants},
           "variants": {v: VARIANTS[v] for v in variants}, "controls": {}, "pseudo_file_sha256": {}}
    for v in variants:
        rec["controls"][v] = json.loads((OUT / f"controls_{v}.json").read_text())
        for arm in ("gen", "fab"):
            rec["pseudo_file_sha256"][f"{v}_{arm}"] = sha(pseudo_path(v, arm))
    rec["script_sha256"] = sha(__file__)
    rec["decision_code_sha256"] = decision_code_hash()
    (OUT / "frozen.json").write_text(json.dumps(rec, indent=1, default=float))
    log("freeze: frozen.json written for " + ",".join(variants))


def git_ok_frozen():
    r = subprocess.run(["git", "-C", str(ROOT), "ls-files", "--error-unmatch", str(OUT / "frozen.json")],
                       capture_output=True, text=True)
    d = subprocess.run(["git", "-C", str(ROOT), "diff", "--quiet", "--", str(OUT / "frozen.json")])
    return r.returncode == 0 and d.returncode == 0


def cmd_real(variant):
    if not (OUT / "frozen.json").exists() or not git_ok_frozen():
        raise SystemExit("frozen.json is not committed: freeze and commit before scoring the real B2")
    if json.loads((OUT / "frozen.json").read_text())["decision_code_sha256"] != decision_code_hash():
        raise SystemExit("the decision code differs from the frozen record")
    v = VARIANTS[variant]
    n = v["n"]
    obs_c = real_obs(variant)
    t0 = time.time()
    with use(variant):
        res = B.analyze_target(obs_c, v["tag"], MODELS, N_REF, N_IS)
    per = res["per_model"]
    ver = verdicts({m: {"p_sum_z2": per[m]["joint_heldout"]["p_sum_z2"], "n_p05": per[m]["joint_heldout"]["n_p_below_0.05"]}
                    for m in MODELS})
    out = {"variant": variant, "desc": v["desc"], "n": n, "verdict_full_pipeline": ver, "analysis": res,
           "seconds": time.time() - t0}
    # concordance check: the light pipeline on the real B2 with the same draws
    prep = load_prep(variant, "real")
    with use(variant):
        lt = score_light(B.stat_vec(obs_c), prep, np.random.default_rng([SEEDS[variant] + 3, 0, 0]))
    out["light_pipeline"] = {**lt, "verdict": verdicts(lt["models"])}
    (OUT / f"real_{variant}.json").write_text(json.dumps(out, indent=1, default=float))
    log(f"real {variant}: verdict (full pipeline) {ver}; light {out['light_pipeline']['verdict']}")


def cmd_real_b3_light():
    """B3 itself through the light pipeline and the two rules, for reference (B3 is already scored)."""
    prep = _b3_prep()
    with use("c618"):
        lt = score_light(B.stat_vec(B3C), prep, np.random.default_rng(845_001))
    lt["verdict"] = verdicts(lt["models"])
    (OUT / "light_B3.json").write_text(json.dumps(lt, indent=1, default=float))
    log(f"light pipeline on B3: {lt['verdict']} p_sum_z2 { {m: lt['models'][m]['p_sum_z2'] for m in MODELS} } "
        f"n_p05 { {m: lt['models'][m]['n_p05'] for m in MODELS} }")


def cmd_validate(variant, n_each):
    """Check on the light pipeline: for the first `n_each` pseudo-ciphers of each arm, redo the importance-sampling stage
    with draws tailored to that pseudo-cipher itself (the full per-target pipeline, as for a real cipher) and score it
    again; compare with the light-pipeline row of the same pseudo-cipher."""
    v = VARIANTS[variant]
    n = v["n"]
    out = []
    for arm in ("gen", "fab"):
        X = np.load(pseudo_path(variant, arm))["X"]
        rows = {r["i"]: r for r in read_scores(variant, arm)}
        for i in range(n_each):
            obs = B.stat_vec(np.asarray(X[i], np.int64))
            tag = f"{v['tag']}val{arm}{i}"
            for m in MODELS:
                src = CACHE / f"ref_{v['tag']}_{m}_{N_REF}.npz"
                link(src.resolve(), CACHE / f"ref_{tag}_{m}_{N_REF}.npz")
            with use(variant):
                prep = prepare(obs, tag, n)
                res = score_light(obs, prep, np.random.default_rng([SEEDS[variant] + 3, 1 if arm == "gen" else 2, i]))
            res["verdict"] = verdicts(res["models"])
            light = rows.get(i)
            out.append({"arm": arm, "i": i, "fresh": {"verdict": res["verdict"], "p_sum_z2": {m: res["models"][m]["p_sum_z2"] for m in MODELS},
                                                       "n_p05": {m: res["models"][m]["n_p05"] for m in MODELS},
                                                       "p_count": {m: res["models"][m]["p_count"] for m in MODELS}},
                        "light": None if light is None else {"verdict": light["verdict"],
                                                             "p_sum_z2": {m: light["models"][m]["p_sum_z2"] for m in MODELS},
                                                             "n_p05": {m: light["models"][m]["n_p05"] for m in MODELS},
                                                             "p_count": {m: light["models"][m]["p_count"] for m in MODELS}}})
            for f in CACHE.glob(f"is_{tag}_*"):  # free the disk: only the comparison is kept
                f.unlink()
            for f in CACHE.glob(f"ref_{tag}_*"):
                f.unlink()
            (OUT / f"validate_{variant}.json").write_text(json.dumps(out, indent=1, default=float))
            log(f"validate {variant} {arm} {i}: fresh {res['verdict']} light {None if light is None else light['verdict']}")


HELD_ONLY = [s for s in B.HELD_STATS]


def cmd_report():
    """Assemble results/b2_known_genuine.json from the stored outputs (reads only)."""
    frozen = json.loads((OUT / "frozen.json").read_text())
    rep = json.loads((OUT / "repro_B3_comparison.json").read_text())
    out = {"status": "done (2026-12-06)", "workstream": "M8.45 (H263)",
           "frozen": {k: frozen[k] for k in ("frozen_at", "decision_rules", "headline_rule", "band_rule", "alpha", "K", "seeds",
                                             "pseudo_file_sha256", "script_sha256", "decision_code_sha256")},
           "frozen_json_git_blob_sha": "411690ca5420dda14f731507a684c5ed9c3476a6", "freeze_commit": "84d509c",
           "repro_B3": {"largest_abs_diff_in_any_p": rep["largest_abs_diff_in_any_held_out_or_fit_p"],
                        "BF_by_eps": rep["BF_by_eps"], "joint_heldout": rep["joint_heldout"],
                        "verdicts_from_rerun": rep["verdicts_from_rerun"]},
           "light_B3": json.loads((OUT / "light_B3.json").read_text()),
           "controls": {v: json.loads((OUT / f"controls_{v}.json").read_text()) for v in VARIANTS}, "real": {}}
    b3_obs = json.loads(B3_JSON.read_text())["B3"]
    b3_counts = {m: b3_obs["per_model"][m]["joint_heldout"]["n_p_below_0.05"] for m in MODELS}
    out["B3_reference"] = {"n_p_below_0.05": b3_counts,
                           "verdicts": verdicts({m: {"p_sum_z2": b3_obs["per_model"][m]["joint_heldout"]["p_sum_z2"],
                                                     "n_p05": b3_counts[m]} for m in MODELS})}
    for v in VARIANTS:
        r = json.loads((OUT / f"real_{v}.json").read_text())
        a, lt = r["analysis"], r["light_pipeline"]
        pm = a["per_model"]
        gen_rows = read_scores(v, "gen")
        d = {"desc": VARIANTS[v]["desc"], "n": r["n"], "verdict_full_pipeline": r["verdict_full_pipeline"],
             "verdict_light_pipeline": lt["verdict"],
             "observed_FIT_stats": {s: a["observed_stats"][s] for s in B.FIT_STATS},
             "observed_held_out_stats": {s: a["observed_stats"][s] for s in B.HELD_STATS},
             "stage1_accepted_0.1pct": a["stage1_rejection"]["accepted_0.1pct"], "stage1_BF_avg": a["stage1_rejection"]["BF_avg"],
             "nearest_prior_distance": a["stage1_rejection"]["nearest_distance"],
             "BF": {e: {"BF_avg": x["BF_avg"], "BF_avg_boot_q05_q50_q95": x["BF_avg_boot_q05_q50_q95"], "BF_best": x["BF_best"],
                        "evidence": x["evidence"], "n_accepted": x["n_accepted"], "ESS": x["ESS_accepted"]}
                    for e, x in a["stage2_importance_sampling"]["by_eps"].items()},
             "BF_calibration_log10_q05_q25_q50_q75_q95": {m: c["log10_BF_avg_q05_q25_q50_q75_q95"]
                                                          for m, c in a["calibration_fit_stat_BF"].items()},
             "secondary_BF_all_stats": a["secondary_BF_all_stats"], "R1_factor_lower_bound":
                 a["predictive_factor_R1"]["factor_vs_genuine_avg_lower_bound"], "models": {}}
        for m in MODELS:
            j = pm[m]["joint_heldout"]
            ppc = pm[m]["ppc"]
            held_bad = {s: round(x["p_two_sided"], 4) for s, x in ppc.items() if x["role"] == "held_out" and x["p_two_sided"] < 0.05}
            fit_bad = {s: round(x["p_two_sided"], 4) for s, x in ppc.items() if x["role"] == "fit" and x["p_two_sided"] < 0.05}
            d["models"][m] = {"eps_used": pm[m]["eps_used"], "ESS": pm[m]["ESS"], "n_accepted": pm[m]["n_accepted"],
                              "n_held_out_p_below_0.05": j["n_p_below_0.05"], "n_held_out_p_below_0.01": j["n_p_below_0.01"],
                              "p_sum_z2": j["p_sum_z2"], "p_min_p": j["p_min_p"], "held_out_failures": held_bad,
                              "fit_failures_p_below_0.05": fit_bad,
                              "n_held_out_p_below_0.05_without_mult10_distinct_POST_HOC": sum(
                                  1 for s, p in held_bad.items() if s != "mult10_distinct"),
                              "light": {k: lt["models"][m][k] for k in ("p_sum_z2", "p_count", "n_p05", "eps_used", "ESS")},
                              "pseudo_B2_arm_mean_count": float(np.mean([x["models"][m]["n_p05"] for x in gen_rows])),
                              "pseudo_B2_arm_P_count_ge_real": float(np.mean([x["models"][m]["n_p05"] >= j["n_p_below_0.05"]
                                                                              for x in gen_rows]))}
        cph = {m: d["models"][m]["n_held_out_p_below_0.05_without_mult10_distinct_POST_HOC"] for m in MODELS}
        d["post_hoc_rule_C_without_mult10_distinct"] = {"counts": cph, "call": verdict_C(cph)}
        ming = np.array([min(x["models"][m]["n_p05"] for m in GEN) for x in gen_rows])
        d["pseudo_B2_arm_P_best_genuine_count_ge_real"] = float((ming >= min(d["models"][m]["n_held_out_p_below_0.05"] for m in GEN)).mean())
        out["real"][v] = d
    vf = OUT / "validate_c618.json"
    if vf.exists():
        out["validation_light_vs_fresh_c618"] = json.loads(vf.read_text())
    REPORT_JSON.write_text(json.dumps(out, indent=1, default=float))
    log(f"report: wrote {REPORT_JSON}")


def fmt_rate(t):
    return f"{t['rate']:.3f} ({t['wilson95'][0]:.3f}-{t['wilson95'][1]:.3f}; {t['k']}/{int(round(t['k'] / t['rate'])) if t['rate'] else '-'})"


def cmd_tables(variants):
    """Markdown tables for the report from controls_*.json (printed, not written)."""
    print("| Variant | Rule | False-fabrication rate (pseudo-B2) | Detection rate (pseudo-B3-type fabrications) |")
    print("|---|---|---|---|")
    for v in variants:
        c = json.loads((OUT / f"controls_{v}.json").read_text())
        for rule in ("P", "C", "Q"):
            g, f = c["pseudo_genuine_arm"], c["pseudo_fabrication_arm"]
            gk, fk = g[rule]["rate_fabrication"], f[rule]["rate_fabrication"]
            print(f"| {v} | {rule} | {gk['k']}/{g['K']} = {gk['rate']:.3f} ({gk['wilson95'][0]:.3f}-{gk['wilson95'][1]:.3f}) "
                  f"| {fk['k']}/{f['K']} = {fk['rate']:.3f} ({fk['wilson95'][0]:.3f}-{fk['wilson95'][1]:.3f}) |")


if __name__ == "__main__":
    a = sys.argv[1:]
    cmd = a[0] if a else "help"
    if cmd == "setup":
        cmd_setup()
    elif cmd == "repro":
        cmd_repro()
    elif cmd == "prep":
        cmd_prep(a[1])
    elif cmd == "prep_fab":
        cmd_prep_fab(a[1])
    elif cmd == "pseudo":
        cmd_pseudo(a[1])
    elif cmd == "score":
        cmd_score(a[1], a[2], int(a[3]) if len(a) > 3 else None)
    elif cmd == "controls":
        cmd_controls(a[1])
    elif cmd == "freeze":
        cmd_freeze(a[1:])
    elif cmd == "real":
        cmd_real(a[1])
    elif cmd == "light_b3":
        cmd_real_b3_light()
    elif cmd == "tables":
        cmd_tables(a[1:])
    elif cmd == "validate":
        cmd_validate(a[1], int(a[2]))
    elif cmd == "report":
        cmd_report()
    else:
        print(__doc__)
