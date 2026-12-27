import sys, json, numpy as np; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from numba import njit
from beale import stats as S
ROOT = str(Path(__file__).resolve().parent.parent)
C = S.load_ciphers()
T = {"B1_part1": C["B1"][:206], "B1_part2": C["B1"][206:], "B2": C["B2"], "B3": C["B3"]}

def ordered_pairs(a, b, w):
    """# of (x, y), x != y, with x then y within w positions in a, and also within w positions (same order) in b"""
    def pairs(c):
        s = set()
        for i in range(len(c)):
            for j in range(i + 1, min(len(c), i + w + 1)):
                if c[i] != c[j]: s.add((c[i], c[j]))
        return s
    return len(pairs(a) & pairs(b))

@njit(cache=True)
def sw(a, b, match=3, mis=-1, gap=-2):
    n, m = len(a), len(b); H = np.zeros((n + 1, m + 1), np.int64); best = 0
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d = H[i-1, j-1] + (match if a[i-1] == b[j-1] else mis)
            h = max(0, d, H[i-1, j] + gap, H[i, j-1] + gap)
            H[i, j] = h
            if h > best: best = h
    return best

def stats(a, b):
    a = np.array(a, np.int64); b = np.array(b, np.int64)
    return {"pairs_w1": ordered_pairs(list(a), list(b), 1), "pairs_w3": ordered_pairs(list(a), list(b), 3),
            "pairs_w3_rev": ordered_pairs(list(a), list(b[::-1]), 3), "sw": int(sw(a, b)), "sw_rev": int(sw(a, b[::-1]))}

def test(a, b, label):
    a = [x for x in a]; b = [x for x in b]
    obs = stats(a, b)
    # edge-safe shift null: shift a's values by k (|k| 1..20), keep order; only values that stay >= 1
    nulls = [stats([x + k for x in a if x + k >= 1], b) for k in range(-20, 21) if k]
    res = {}
    for key in obs:
        v = np.array([n[key] for n in nulls]); z = (obs[key] - v.mean()) / (v.std() + 1e-9)
        res[key] = {"obs": obs[key], "null_mean": round(float(v.mean()), 2), "null_sd": round(float(v.std()), 2),
                    "z": round(float(z), 2), "null_max": int(v.max())}
    print(f"{label:28s} " + " | ".join(f"{k} {r['obs']} vs {r['null_mean']}±{r['null_sd']} (z {r['z']:+.1f})" for k, r in res.items()))
    return res

rng = np.random.default_rng(0)
out = {}
# positive control: a cipher made by copying 40% of B3 in order (with gaps) into new random numbers
b3 = C["B3"]; keep = sorted(rng.choice(len(b3), int(0.4 * len(b3)), replace=False))
fake = []
for i in range(len(b3)):
    if i in set(keep): fake.append(b3[i])
    elif rng.random() < 0.6: fake.append(int(rng.integers(1, 976)))
out["control: 40% of B3 copied in order"] = test(fake[:314], b3, "control: copy of B3 (40%)")
for la, lb in (("B1_part2", "B3"), ("B1_part1", "B3"), ("B2", "B3"), ("B2", "B1_part2"), ("B2", "B1_part1")):
    out[f"{la}~{lb}"] = test(T[la], T[lb], f"{la} ~ {lb}")
json.dump(out, open(f"{ROOT}/results/M7_copying.json", "w"), indent=1)

# edge-safe version (values 30-1000 only), as reported in results/M7_report.md section 10
def pairs_range(c, w=3, lo=30, hi=1000):
    s = set()
    for i in range(len(c)):
        for j in range(i + 1, min(len(c), i + w + 1)):
            x, y = c[i], c[j]
            if x != y and lo <= x <= hi and lo <= y <= hi:
                s.add((x, y))
    return s

safe = {}
for la, lb in (("B1_part2", "B3"), ("B1_part1", "B3"), ("B2", "B3"), ("B2", "B1_part2"), ("B2", "B1_part1")):
    a, b = T[la], T[lb]
    pb = pairs_range(b)
    obs, rev = len(pairs_range(a) & pb), len(pairs_range(a[::-1]) & pb)
    nul = np.array([len(pairs_range([x + k for x in a]) & pb) for k in range(-20, 21) if k])
    safe[f"{la}~{lb}"] = {"obs": obs, "rev": rev, "null_mean": float(nul.mean()), "null_sd": float(nul.std()),
                          "z": float((obs - nul.mean()) / nul.std())}
    print(f"edge-safe {la} ~ {lb}: {obs} vs {nul.mean():.1f}±{nul.std():.1f}; reversed {rev}")
out["edge_safe_pairs_w3"] = safe
json.dump(out, open(f"{ROOT}/results/M7_copying.json", "w"), indent=1)
