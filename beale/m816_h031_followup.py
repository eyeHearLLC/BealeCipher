"""M8.16 / H031 follow-up A2: the held-out-halves check of B1's plaintext-autokey hit.

What it is. In the H031 family (beale/m816_h031.py) B1 crossed its family-wise threshold on one variant:
plaintext autokey with a primer of k = 1-7 letters, the chain re-anchored every 60 letters, on the DoI decode
under Beale's numbering ('ptakS/beale'). results/acceptance_rule.md asks every hit to hold up on held-out
halves (A2) before it counts. This module runs that check with the same solver, Ly.ptak_seg_best, and the
same settings as the family (segment 60, 3 restarts, 4 sweeps):

  full      the solver on the whole B1 decode, k = 1-7: best score, autokey kind and k.
  part1,    the same search on B1 part 1 (B1[:206]) and B1 part 2 (B1[206:]) alone, each standardized
  part2     against 40 order shuffles of that part's numbers (same search on each shuffle): where the
            peak comes from.
  halves    B1 is cut in the middle (260 / 260). The search on one half picks k; the other half is then
            scored with k fixed to that value and everything else re-solved (the primers of every segment
            and the autokey kind), and standardized against 60 order shuffles of the held-out half scored
            the same way. Both directions are done. The hit passes A2 only if the smaller z reaches 3.0.

Only k carries over from the fit half. The primers cannot (each 60-letter segment has its own), and the kind
is left free, so the check is lenient toward the hit: a failure is a failure of a generous test.

Post hoc. This is not part of the pre-registered H031 family. It was written and run on 2026-12-05, after
the real B1 score was known (h031_score.json, scored 2026-12-04 23:54), as the acceptance rule's follow-up
of a hit. It has no planted control of its own and no frozen threshold other than the rule's 3.0. Its
shuffle counts (40 and 60) and seeds are those of the original session script, kept here unchanged so that
the stored numbers can be rebuilt; the original script lived only in a session scratchpad.

Inputs: data/ciphers.json (B1), data/derived/doi_beale.json (Beale's numbering), data/derived/ngrams.npz.
The result depends on the numbering: a correction to doi_beale.json changes the decode and so the numbers.

Run time: about 5 seconds on one core (the solver is serial; measured 4 to 6 s, numba compilation included).

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m816_h031_followup               # -> data/derived/closures_m816/h031_followup_A2.json
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m816_h031_followup --out FILE    # write elsewhere (for checks)

beale.closures_m816 json merges the file into results/closures_m816.json as the row 'h031_followup_A2'.
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np

from beale import m816_common as K
from beale import m816_layers as Ly

NAME = "h031_followup_A2"
NUMBERING = "beale"                       # the hit was on 'ptakS/beale'
KMIN, KMAX = 1, 7                         # the primer lengths of group 'ptakS'
SEG, RESTARTS, SWEEPS = 60, 3, 4          # as group 'ptakS' in Ly.group_score
N_PART_NULL, N_HALF_NULL = 40, 60         # order shuffles per part / per held-out half
SEED_SOLVER = 1                           # solver seed for the real full / part searches and the fit halves
SEED_PART_SHUFFLES = 5                    # shuffle stream of each part (restarted for each part)
SEED_HELD_OUT_SOLVER = 3                  # solver seed for the real held-out half
SEED_HALF_SHUFFLES = 9                    # shuffle stream of each held-out half (restarted for each direction)
A2_PASS_Z = 3.0                           # results/acceptance_rule.md, A2


def solve(nums, kmin=KMIN, kmax=KMAX, seed=SEED_SOLVER):
    """Best segmented plaintext-autokey reading of the DoI decode of `nums` -> (score, kind, k)."""
    t = np.ascontiguousarray(K.decode(nums, NUMBERING))
    s, kind, k = Ly.ptak_seg_best(t, kmin, kmax, SEG, K.P4, K.LOG_ENG1, RESTARTS, SWEEPS, seed)
    return float(s), int(kind), int(k)


def part_check(nums):
    """The full k = 1-7 search on one part, standardized against the same search on its order shuffles
    (shuffle i is solved with seed i)."""
    s, kind, k = solve(nums)
    rng = np.random.default_rng(SEED_PART_SHUFFLES)
    nul = [solve(rng.permutation(nums), seed=i)[0] for i in range(N_PART_NULL)]
    return {"score": s, "kind": kind, "k": k, "z": float((s - np.mean(nul)) / np.std(nul))}


def held_out_check(fit_nums, test_nums):
    """k from the full search on the fit half; the held-out half scored with k fixed (primers and kind
    re-solved) against its order shuffles scored the same way (shuffle i is solved with seed i)."""
    k = solve(fit_nums)[2]
    real = solve(test_nums, k, k, SEED_HELD_OUT_SOLVER)[0]
    rng = np.random.default_rng(SEED_HALF_SHUFFLES)
    nul = [solve(rng.permutation(test_nums), k, k, i)[0] for i in range(N_HALF_NULL)]
    return {"k_fixed": k, "real": real, "null_mean": float(np.mean(nul)),
            "z": float((real - np.mean(nul)) / np.std(nul))}


def run(out_path):
    t0 = time.time()
    B1 = K.TARGETS["B1"]
    out = {}
    s, kind, k = solve(B1)
    out["full"] = {"score": s, "kind": kind, "k": k}
    print(f"[h031 A2] full B1 ({len(B1)} numbers): score {s:.4f}, kind {kind}, k {k} ({time.time() - t0:.0f}s)", flush=True)
    for name, sl in (("part1", slice(0, 206)), ("part2", slice(206, None))):
        out[name] = r = part_check(B1[sl])
        print(f"[h031 A2] {name} ({len(B1[sl])} numbers, {N_PART_NULL} shuffles): score {r['score']:.4f}, "
              f"kind {r['kind']}, k {r['k']}, z {r['z']:.2f} ({time.time() - t0:.0f}s)", flush=True)
    h = len(B1) // 2
    zs = []
    for fit, test in ((slice(0, h), slice(h, None)), (slice(h, None), slice(0, h))):
        key = f"fit{fit.start}-{fit.stop}_test{test.start}-{test.stop}"
        out[key] = r = held_out_check(B1[fit], B1[test])
        zs.append(r["z"])
        print(f"[h031 A2] {key} ({N_HALF_NULL} shuffles): k fixed {r['k_fixed']}, held-out score {r['real']:.4f}, "
              f"shuffle mean {r['null_mean']:.4f}, z {r['z']:.2f} ({time.time() - t0:.0f}s)", flush=True)
    verdict = "passes" if min(zs) >= A2_PASS_Z else "fails"
    print(f"[h031 A2] smaller held-out z {min(zs):.2f} against {A2_PASS_Z}: the hit {verdict} A2", flush=True)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=1))
    print(f"[h031 A2] wrote {out_path} ({time.time() - t0:.0f}s)", flush=True)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="H031 follow-up A2: held-out halves of B1's plaintext-autokey hit (post hoc).")
    ap.add_argument("--out", type=Path, default=K.OUT / f"{NAME}.json", help="output file (default: %(default)s)")
    run(ap.parse_args().out)
