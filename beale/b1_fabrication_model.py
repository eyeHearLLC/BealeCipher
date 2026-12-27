"""Can B1's first part (positions 0..205) be reproduced as a fabrication from B2's worksheet?

Generator: letters follow an 'alphabet walk' (next letter w.p. a, same letter w.p. s, else a
random letter drawn from the DoI initial distribution); each letter is turned into a number by
taking one of B2's own homophones for it w.p. q (uniform), else any DoI word with that initial
(Beale numbering, words <= 1312); w.p. r a large out-of-range number (> 1312) is written instead.

Fitted to two step rates + the B2-homophone share; then checked on statistics NOT used in
the fit: number of alphabetical runs >= 6 and letters in them, distinct ratio, serial
correlation, longest run.

    .venv/bin/python -m beale.b1_fabrication_model   -> results/B1_fabrication_model.json
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.b1_structure import NUMS, runs  # noqa: E402
from beale.b2_plaintext import LETTERS  # noqa: E402

L = NUMS["beale_printed"]
POS = defaultdict(list)
for n in sorted(L):
    if n not in (811, 1005) and n <= 1312:
        POS[L[n]].append(n)
B2H = defaultdict(set)
for n, l in zip(S.load_ciphers()["B2"], LETTERS):
    if n not in (811, 1005):
        B2H[l].add(n)
B2H = {k: sorted(v) for k, v in B2H.items()}
INIT = Counter(L[n] for n in L if n not in (811, 1005))
LET = sorted(k for k in INIT if POS.get(k))
PINIT = np.array([INIT[k] for k in LET], float)
PINIT /= PINIT.sum()
B1 = S.load_ciphers()["B1"]
PART1 = B1[:206]
BIG = [x for x in B1 if x > 1312]


def simulate(rng, n, a, s, q, r):
    out, cur = [], rng.choice(LET, p=PINIT)
    for _ in range(n):
        u = rng.random()
        if u < a:
            nxt = chr(ord(cur) + 1)
            cur = nxt if nxt in POS else rng.choice(LET, p=PINIT)
        elif u < a + s:
            pass
        else:
            cur = rng.choice(LET, p=PINIT)
        if rng.random() < r:
            out.append(int(rng.choice(BIG)))
            continue
        if cur in B2H and rng.random() < q:
            out.append(int(rng.choice(B2H[cur])))
        else:
            out.append(int(rng.choice(POS[cur])))
    return out


def features(c):
    d = "".join(L.get(x, "?") for x in c)
    pairs = [(d[i], d[i + 1]) for i in range(len(d) - 1) if d[i].isalpha() and d[i + 1].isalpha()]
    rr = runs(d)
    on_b2 = np.mean([x in B2H.get(L.get(x, "?"), []) for x in c if x in L])
    return {"next_letter": float(np.mean([ord(b) - ord(a) == 1 for a, b in pairs])),
            "same_letter": float(np.mean([a == b for a, b in pairs])),
            "on_b2_homophones": float(on_b2),
            "runs_ge6": len(rr), "letters_in_runs": sum(len(x) for _, x in rr),
            "longest_run": max([len(x) for _, x in rr], default=0),
            "distinct_ratio": S.distinct_ratio(c), "serial_corr": S.serial_correlation(c)}


def main():
    rng = np.random.default_rng(1885)
    obs = features(PART1)
    r = sum(x > 1312 for x in PART1) / len(PART1)
    print("observed B1[0:206]:", {k: round(v, 3) for k, v in obs.items()})
    # grid fit on the three fitted statistics
    best = None
    for a in np.arange(0.05, 0.35, 0.025):
        for s in np.arange(0.0, 0.2, 0.02):
            for q in (0.0, 0.2, 0.4, 0.6, 0.8):
                sims = [features(simulate(rng, len(PART1), a, s, q, r)) for _ in range(40)]
                m = {k: np.mean([x[k] for x in sims]) for k in ("next_letter", "same_letter", "on_b2_homophones")}
                d = sum(((m[k] - obs[k]) / 0.02) ** 2 for k in m)
                if best is None or d < best[0]:
                    best = (d, a, s, q)
    _, a, s, q = best
    sims = [features(simulate(rng, len(PART1), a, s, q, r)) for _ in range(1000)]
    check = {}
    for k in obs:
        v = np.array([x[k] for x in sims], float)
        check[k] = {"observed": obs[k], "model_mean": float(v.mean()), "model_sd": float(v.std()),
                    "z": float((obs[k] - v.mean()) / (v.std() + 1e-9)),
                    "P_model_ge_obs": float((v >= obs[k]).mean())}
    out = {"fitted": {"a_next_letter": float(a), "s_same_letter": float(s), "q_b2_homophone": float(q),
                      "r_big_number": float(r)}, "check": check}
    print("fitted:", out["fitted"])
    for k, v in check.items():
        tag = "fitted" if k in ("next_letter", "same_letter", "on_b2_homophones") else "PREDICTED"
        print(f"  {k:18s} [{tag:9s}] obs {v['observed']:.3f}  model {v['model_mean']:.3f}±{v['model_sd']:.3f}  z={v['z']:+.2f}")
    (ROOT / "results/B1_fabrication_model.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
