"""Recompute the columnar-transposition layer of M5 with the corrected decoder (the first M5 run
mishandled incomplete last rows). Uses the same null permutations as m5_doi_variants.main
(rng seed 5) and rewrites per_layer['columnar'] in results/M5_<target>.json.

    .venv/bin/python -m beale.m5_fix_columnar B1
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import m5_doi_variants as V  # noqa: E402
from beale import stats as S  # noqa: E402


def best_columnar(c):
    best = (-99.0, None, None)
    for name, t in V.extractions(c):
        tv = t[t >= 0].astype(np.int64)
        if len(tv) < 50:
            continue
        for w, perms in V.PERMS.items():
            s, pi, mode = V._columnar_best(tv, w, perms, V.P4)
            if s > best[0]:
                best = (float(s), name, f"w={w} perm={perms[pi].tolist()} mode={mode}")
    return best


def main(tgt):
    f = ROOT / f"results/M5_{tgt}.json"
    res = json.loads(f.read_text())
    c = S.load_ciphers()[tgt]
    real = best_columnar(c)
    rng = np.random.default_rng(5)
    nulls = [best_columnar(list(rng.permutation(c)))[0] for _ in range(res["n_null"])]
    ns = np.array(nulls)
    res["per_layer"]["columnar"] = {"best_real": real[0], "extraction": real[1], "detail": real[2],
                                    "null_mean": float(ns.mean()), "null_sd": float(ns.std()),
                                    "null_max": float(ns.max()), "z": float((real[0] - ns.mean()) / (ns.std() + 1e-9)),
                                    "note": "recomputed with corrected decoder (m5_fix_columnar.py)"}
    f.write_text(json.dumps(res, indent=1))
    print(tgt, res["per_layer"]["columnar"])


if __name__ == "__main__":
    main(sys.argv[1])
