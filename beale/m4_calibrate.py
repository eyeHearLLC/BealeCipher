"""M4: can the key-free solver detect language at B1's / B3's size?

For each target (B1, B2, B3):
  * genuine simulations: English plaintext windows encoded by random homophone choice from a
    random period-prose key, key length tuned so the number of distinct symbols matches the
    real cipher -> solver accuracy and score;
  * order-shuffled controls (same symbols, no language) -> score distribution;
  * the real cipher and order-shuffled copies of it.
Detection power = how far genuine-simulation scores sit above shuffled scores.

Run one target per process:  .venv/bin/python -m beale.m4_calibrate B1
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import homophonic as H  # noqa: E402
from beale import stats as S  # noqa: E402
from beale.m3_models import INIT, LETTERS  # noqa: E402

SOLVE = dict(restarts=6, iters=3_000_000, lam=1.0, beta=0.15, t0=0.03)
N_SIM = 8


def genuine(rng, n, L):
    s = int(rng.integers(0, len(LETTERS) - n))
    plain = LETTERS[s:s + n]
    s = int(rng.integers(0, len(INIT) - L))
    key = INIT[s:s + L]
    pos = [np.nonzero(key == c)[0] + 1 for c in range(26)]
    c = []
    for ch in plain:
        P = pos[ch]
        if len(P) == 0:
            P = pos[int(np.argmax([len(p) for p in pos]))]
        c.append(int(rng.choice(P)))
    return c, "".join(chr(97 + x) for x in plain)


def tune_L(rng, n, k_target):
    lo, hi = 50, 20000
    for _ in range(18):
        mid = (lo + hi) // 2
        ks = [len(set(genuine(rng, n, mid)[0])) for _ in range(6)]
        if np.mean(ks) < k_target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) // 2


def main(tgt):
    rng = np.random.default_rng({"B1": 1, "B2": 2, "B3": 3}[tgt])
    real = S.load_ciphers()[tgt]
    n, k = len(real), len(set(real))
    L = tune_L(rng, n, k)
    out = {"target": tgt, "n": n, "k": k, "key_length_for_matching_k": L, "solver": SOLVE}
    sims = []
    for i in range(N_SIM):
        c, pt = genuine(rng, n, L)
        r = H.solve(c, seed=i, **SOLVE)
        acc = float(np.mean([a == b for a, b in zip(r["text"], pt)]))
        rs = H.solve(list(rng.permutation(c)), seed=100 + i, **SOLVE)
        sims.append({"k": len(set(c)), "acc": acc, "score": r["score"], "shuffled_score": rs["score"],
                     "text": r["text"][:80]})
        print(tgt, "sim", i, sims[-1], flush=True)
    out["genuine_sims"] = sims
    r = H.solve(real, seed=7, **SOLVE)
    out["real"] = {"score": r["score"], "quadgram": r["quadgram"], "text": r["text"]}
    out["real_shuffled_scores"] = [H.solve(list(rng.permutation(real)), seed=200 + i, **SOLVE)["score"]
                                   for i in range(N_SIM)]
    print(tgt, "real", out["real"]["score"], "shuffled", out["real_shuffled_scores"], flush=True)
    (ROOT / f"results/M4_calibration_{tgt}.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
