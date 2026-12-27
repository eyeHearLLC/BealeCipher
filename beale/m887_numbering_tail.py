"""M8.87 (ledger H305): does B1's tie to Beale's printed numbering survive a family-wise null resolved
finely enough for Amendment 5's "very strong" (p <= 0.001)?

The label "B1 part 1 was built with Beale's numbered Declaration in hand" rested on z 9.5-10.7 against
30 to 100 order shuffles (results/M5_report.md section 2b; results/methods_audit.md section 1.2), which
resolve an empirical p no finer than 0.03 or 0.01. Amendment 5 (results/acceptance_rule.md) asks for at
least 10/alpha draws, so 10,000 shuffles here.

Statistic: the alphabet-step rate of beale/b1_two_part.py (share of adjacent decoded letters that are
both letters and step 0 or +1 in the alphabet), decoding number n as the letter of word n+k under a
numbering. Family: 3 numberings (beale/b1_structure.NUMS) x offsets -60..+60 = 363 combinations.
Null: the target's numbers in random order (multiset kept), seed 887.

    .venv/bin/python -m beale.m887_numbering_tail freeze   # writes the frozen plan (no statistic computed)
    (commit the frozen plan)
    .venv/bin/python -m beale.m887_numbering_tail run      # refuses unless the frozen plan is committed
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.b1_structure import NUMS  # noqa: E402

OUT = ROOT / "data" / "derived" / "b1_numbering_tail"
FROZEN = OUT / "frozen.json"
RESULT = ROOT / "results" / "b1_numbering_tail.json"

PLAN = {
    "workstream": "M8.87", "ledger": "H305",
    "targets": {"B1[:206]": [0, 206], "B1[:207]": [0, 207], "B1 whole": [0, 520]},
    "numberings": ["beale_printed", "plain_count", "plain_count_hyphen_split"],
    "offsets": [-60, 60],
    "statistic": "alphabet-step rate: share of adjacent decoded pairs (a, b), both letters, with 0 <= b - a <= 1",
    "point": ["beale_printed", 0],
    "null": "order shuffles of the target's numbers (multiset kept)",
    "n_shuffles": 10000, "seed": 887,
    "standardize": "each combination's rate as z against that combination's own null mean and sd (the same 10,000 shuffles), as M5 section 2b did",
    "p_point": "(1 + #{null z at beale_printed, offset 0 >= observed z there}) / (N + 1)",
    "p_familywise": "(1 + #{null max of z over all 363 combinations >= observed z at beale_printed, offset 0}) / (N + 1)",
    "unique_peak": "the observed maximum of z over the 363 combinations is at beale_printed, offset 0",
    "label_rule": ("Amendment 5, weakest stated variant governs: every target's p_familywise <= 0.001 and a unique "
                   "peak at beale_printed offset 0 -> 'very strong' stands; <= 0.01 -> 'strong'; <= 0.05 -> "
                   "'moderate'; otherwise 'weak'. B1[:206] and B1[:207] are post-selected splits (the split was "
                   "chosen from this statistic); B1 whole is not, so it is the variant free of that selection."),
    "known_case": "B2 decodes 759 of 763 under beale_printed at offset 0 (results/M1_report.md section 3); cited, not recomputed",
}


def tables():
    combos = [(lab, k) for lab in PLAN["numberings"] for k in range(PLAN["offsets"][0], PLAN["offsets"][1] + 1)]
    nmax = 3000
    lut = np.full((len(combos), nmax + 1), -1, dtype=np.int16)
    for i, (lab, k) in enumerate(combos):
        L = NUMS[lab]
        for n in range(1, nmax + 1):
            ch = L.get(n + k, "")
            if ch and ch.isalpha():
                lut[i, n] = ord(ch.lower()) - 97
    return combos, lut


def rates(lut, seq):
    c = lut[:, seq]                                    # combos x len
    a, b = c[:, :-1], c[:, 1:]
    d = b.astype(np.int32) - a
    ok = (a >= 0) & (b >= 0) & (d >= 0) & (d <= 1)
    return ok.mean(axis=1)


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    plan = dict(PLAN, frozen_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    FROZEN.write_text(json.dumps(plan, indent=1) + "\n")
    print(f"wrote {FROZEN}; commit it (git add -f) before `run`")


def committed():
    r = subprocess.run(["git", "log", "-1", "--format=%h %cI", "--", str(FROZEN.relative_to(ROOT))],
                       cwd=ROOT, capture_output=True, text=True)
    d = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", str(FROZEN.relative_to(ROOT))], cwd=ROOT)
    return r.stdout.strip() if r.stdout.strip() and d.returncode == 0 else None


def run():
    commit = committed()
    if not commit:
        sys.exit("the frozen plan is not committed (or differs from HEAD); refusing to compute")
    plan = json.loads(FROZEN.read_text())
    B1 = np.array(S.load_ciphers()["B1"], dtype=np.int64)
    combos, lut = tables()
    ip = combos.index(tuple(plan["point"]))
    rng = np.random.default_rng(plan["seed"])
    N = plan["n_shuffles"]
    out = {"module": "beale/m887_numbering_tail.py", "frozen_commit": commit, "combinations": len(combos),
           "computed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "targets": {}}
    for name, (s, e) in plan["targets"].items():
        seq = B1[s:e]
        obs = rates(lut, seq)
        R = np.empty((N, len(combos)))
        for j in range(N):
            R[j] = rates(lut, rng.permutation(seq))
        mu, sd = R.mean(axis=0), R.std(axis=0, ddof=1)
        sd[sd == 0] = np.inf                           # a combination with no variation can never peak
        zo = (obs - mu) / sd
        Z = (R - mu) / sd
        zmax = Z.max(axis=1)
        o = float(zo[ip])
        order = np.argsort(zo)[::-1]
        top, second = int(order[0]), int(order[1])
        out["targets"][name] = {
            "n": int(len(seq)), "observed_rate": float(obs[ip]), "z_point": o,
            "observed_peak_at": list(combos[top]), "unique_peak": bool(top == ip and o > zo[second]),
            "second_best": {"at": list(combos[second if top == ip else top]),
                            "z": float(zo[second] if top == ip else zo[top])},
            "null_max_z_mean": float(zmax.mean()), "null_max_z_sd": float(zmax.std(ddof=1)),
            "null_max_z_largest": float(zmax.max()),
            "exceed_point": int((Z[:, ip] >= o).sum()), "exceed_familywise": int((zmax >= o).sum()),
            "p_point": float((1 + (Z[:, ip] >= o).sum()) / (N + 1)),
            "p_familywise": float((1 + (zmax >= o).sum()) / (N + 1)),
        }
        print(name, json.dumps(out["targets"][name]))
    worst = max(t["p_familywise"] for t in out["targets"].values())
    peaks = all(t["unique_peak"] for t in out["targets"].values())
    label = ("very strong" if worst <= 0.001 and peaks else "strong" if worst <= 0.01 and peaks
             else "moderate" if worst <= 0.05 else "weak")
    out["weakest_p_familywise"] = worst
    out["all_unique_peaks"] = peaks
    out["label_under_amendment_5"] = label
    RESULT.write_text(json.dumps(out, indent=1) + "\n")
    print("label:", label, "weakest p_fw:", worst)


if __name__ == "__main__":
    {"freeze": freeze, "run": run}[sys.argv[1]]()
