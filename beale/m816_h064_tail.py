"""M8.16 / H064 resolution check: is the pre-registered joint check stable at 2,000 replicates?

Why. H064's decision rule (beale/m816_h064.py) calls a pair-avoiding genuine encoder a model that
"reproduces B3's fingerprint" unless the joint held-out check gives p < 0.01, on 2,000 posterior-predictive
replicates. For the two Declaration-key models the call turned out to rest on a single replicate: the worst
held-out statistic is coverage of 1-99 (B3 uses 92 of the 99), and the joint p is about 0.017 when exactly
one of the 2,000 replicates lies beyond B3 on it and 0 when none does. The run of 2026-12-04 had one such
replicate in each model (joint p 0.017, "reproduces"); the regeneration of 2026-12-10 on the corrected
numbering redrew the replicates and had none (joint p 0, "does not"). This module measures the tail with
enough replicates to say which side of the line the models are on, and how often a 2,000-replicate run
lands on each side.

What it does, per model (all four of H064, same tables and posterior as the pre-registered run):
  big       40,000 posterior-predictive replicates (posterior draws with the module's own seed stream), the
            joint held-out check over the same 22 statistics, computed two ways:
              as_scored      replicates passed through single precision first, as m816_h064.score reads
                             them from h064_reps_*.npy. A replicate that ties B3 exactly on a count
                             statistic then no longer compares equal to B3's double-precision value, so
                             ties are not counted in the tail.
              ties_counted   replicates kept in double precision, so that ">=" in
                             b3_fabrication_model.joint_heldout_p counts exact ties, as written.
  repeats   40 fresh 2,000-replicate runs: in how many the model "reproduces B3" (joint p >= 0.01), both ways,
            and how many replicates lie beyond B3 on coverage of 1-99 in each.

Post hoc. Written on 2026-12-10, after both real runs were known. It changes no threshold and no status:
H064's band rests on the generic-key models, whose call is the same in every run. The pre-registered
figures stay those of m816_h064 score; this check only says how much weight the Declaration-key call bears.

Inputs: the tables data/derived/closures_m816/h064_B3_<model>.npz (built by m816_h064 build; rebuilt here if
absent), results/B3_fabrication_model.json, data/derived/doi_beale.json (Declaration-key models).
Run time: about a minute in all (the tables are cached).

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m816_h064_tail      # -> data/derived/closures_m816/h064_tail.json

beale.closures_m816 json merges the file into results/closures_m816.json as the row 'h064_tail'.
"""
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import b3_fabrication_model as B   # noqa: E402
from beale import m816_common as K            # noqa: E402
from beale import m816_h064 as H              # noqa: E402

N_BIG = 40_000      # replicates of the large run
N_REPEATS = 40      # fresh runs at the pre-registered size
N_PREREG = 2_000    # the pre-registered number of replicates


def _single(R):
    """The round trip through single precision that the saved replicates go through."""
    return R.astype(np.float32).astype(np.float64)


def check(model, obs):
    jc = B.SI["coverage_1_99"]
    tab = H.build(model, len(B.B3), obs)
    rng = np.random.default_rng(K.seed_of("h064tail", model))
    po = H.posterior(model, tab, obs, rng, k=N_BIG)
    Rb = np.concatenate([H.simulate(model, po["TH"][b:b + 10000], rng, len(B.B3)) for b in range(0, N_BIG, 10000)])
    R32 = _single(Rb)
    n_above = int((R32[:, jc] > obs[jc]).sum())
    out = {"big": {"n": N_BIG,
                   "coverage_1_99_observed": float(obs[jc]),
                   "replicates_above_B3_coverage": n_above,
                   "replicates_tied_or_above_B3_coverage": int((Rb[:, jc] >= obs[jc] - 1e-9).sum()),
                   "joint_p_as_scored": B.joint_heldout_p(obs, R32, H.HELD22)["p_min_p"],
                   "joint_p_ties_counted": B.joint_heldout_p(obs, Rb, H.HELD22)["p_min_p"],
                   "P_no_replicate_above_in_2000": float((1 - n_above / N_BIG) ** N_PREREG)}}
    p32, p64, above = [], [], []
    for r in range(N_REPEATS):
        rr = np.random.default_rng(K.seed_of("h064rep", model, r))
        R = H.simulate(model, H.posterior(model, tab, obs, rr)["TH"], rr, len(B.B3))
        Rs = _single(R)
        p32.append(B.joint_heldout_p(obs, Rs, H.HELD22)["p_min_p"])
        p64.append(B.joint_heldout_p(obs, R, H.HELD22)["p_min_p"])
        above.append(int((Rs[:, jc] > obs[jc]).sum()))
    out["repeats"] = {"n_runs": N_REPEATS, "replicates_per_run": N_PREREG,
                      "reproduces_B3_as_scored": int(sum(p >= K.ALPHA for p in p32)),
                      "reproduces_B3_ties_counted": int(sum(p >= K.ALPHA for p in p64)),
                      "replicates_above_B3_coverage": above,
                      "joint_p_as_scored": p32, "joint_p_ties_counted": p64}
    return out


def run():
    t0 = time.time()
    obs = B.stat_vec(B.B3)
    res = {"row": "H064", "kind": "post hoc resolution check of the joint held-out call (2026-12-10)",
           "written": K.now(), "alpha": K.ALPHA, "models": {}}
    for m in H.MODELS:
        res["models"][m] = e = check(m, obs)
        b, r = e["big"], e["repeats"]
        print(f"[h064 tail] {m}: {b['n']} replicates, joint p {b['joint_p_as_scored']:.4f} as scored, "
              f"{b['joint_p_ties_counted']:.4f} with ties counted; reproduces B3 in {r['reproduces_B3_as_scored']} "
              f"(as scored) and {r['reproduces_B3_ties_counted']} (ties counted) of {r['n_runs']} runs of "
              f"{r['replicates_per_run']} ({time.time() - t0:.0f}s)", flush=True)
    K.save("h064_tail", res)
    print(f"[h064 tail] wrote {K.OUT / 'h064_tail.json'} ({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    run()
