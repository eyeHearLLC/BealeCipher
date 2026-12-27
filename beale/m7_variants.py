"""M7b item: do the key results depend on the three disputed readings? B3[91] 154/151, B3[580] 63/73,
B1[416] 39/36 (index_printed is 0-based position in the printed cipher; see data/ciphers.json "variants").
Recomputes B3's reuse fingerprints and the B1 part 2 ~ B3 shared-number test for all 8 combinations.

    .venv/bin/python -m beale.m7_variants  -> results/M7_variants.json
"""
import collections
import itertools
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402

C = S.load_ciphers()
VAR = {"B3[91]": ("B3", 91, 154, 151), "B3[580]": ("B3", 580, 63, 73), "B1[416]": ("B1", 416, 39, 36)}


def fingerprints(b1, b3):
    pairs = sum(v - 1 for v in collections.Counter(zip(b3, b3[1:])).values() if v >= 2)
    last, recent = {}, 0
    for i, x in enumerate(b3):
        if x in last and i - last[x] <= 20:
            recent += 1
        last[x] = i
    a = {v for v in b1[206:] if 30 <= v <= 1000}
    b = {v for v in b3 if 30 <= v <= 1000}
    sh = np.array([len({v + k for v in a} & b) for k in range(-20, 21) if k])
    return {"B3_repeated_pairs": pairs, "B3_distinct": len(set(b3)), "B3_cov_1_99": round(len({x for x in b3 if x < 100}) / 99, 3),
            "B3_recent_reuse_20": recent, "B1p2_B3_shared_30_1000": len(a & b),
            "B1p2_B3_shared_z": round(float((len(a & b) - sh.mean()) / sh.std()), 2)}


def main():
    for k, (cn, i, canon, alt) in VAR.items():
        assert C[cn][i] == canon, (k, C[cn][i])
    out = {}
    for combo in itertools.product([0, 1], repeat=3):
        b1, b3 = list(C["B1"]), list(C["B3"])
        label = []
        for use_alt, (k, (cn, i, canon, alt)) in zip(combo, VAR.items()):
            if use_alt:
                (b1 if cn == "B1" else b3)[i] = alt
                label.append(f"{k}={alt}")
        name = ", ".join(label) or "canonical"
        out[name] = fingerprints(b1, b3)
        print(f"{name:40s} {out[name]}")
    (ROOT / "results/M7_variants.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
