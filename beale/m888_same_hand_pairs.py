"""M8.88 (H306): does Beale's own hand avoid repeating number pairs when it encodes letters?

Why. The case that Cipher 3 is invented rests mainly on its repeated consecutive number pairs: B3
has 2, while every genuine encoder modeled predicts 30-38 (results/B3_fabrication_model.md). The
one rival that survives (H064) is a genuine encoder who deliberately never repeats a pair. No test
so far asked whether the pamphlet's author actually has that habit. Two of his number sequences
are letter-driven with a known letter under every number, because both were built on his numbered
Declaration: Cipher 2 (a real message) and Cipher 1 part 1 (the alphabet walk, B1[:206]). If the
habit is his, it should show in them.

Test. Condition on the letters. For each target, decode every number on Beale's numbering, then
shuffle the numbers among the positions that carry the same letter (a within-letter permutation).
That keeps the letter sequence, and every letter's exact set of numbers and use counts, and only
breaks how neighbouring choices go together. The statistic is R1, the number of consecutive pairs
that repeat an earlier pair (the same definition as `repeated_pairs_R1` in b3_fabrication_model).
A pair-avoider sits in the lower tail.

Discipline. `design` measures, on plants built on each target's own letter sequence, (a) the
false-alarm rate of the lower-tail call for genuine encoders without the habit and (b) the power to
see strict and partial pair avoidance. `freeze` writes those numbers, the thresholds and this
file's hash. Only `real` computes R1 on the real numbers. Nothing here reads B3 or B1 part 2.

Stages: python -I beale/m888_same_hand_pairs.py design | freeze | real | report
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402

OUT = ROOT / "data/derived/same_hand_pairs"
RES_JSON = ROOT / "results/same_hand_pairs.json"
FROZEN = OUT / "frozen_plan.json"

ALPHA = 0.005          # per target; two targets, family-wise 0.01 (Bonferroni)
N_PLANT = 200          # plants per (target, encoder, condition)
N_PERM_PLANT = 2000    # permutations per plant
N_PERM_REAL = 20000    # permutations for the real call
AVOID_LEVELS = {"none": 0.0, "partial": 0.5, "strict": 1.0}
SEED = 8880


# ------------------------------------------------------------------ data
def targets():
    C = S.load_ciphers()
    letters, _ = S.load_doi()
    out = {}
    for name, seq in (("B2", C["B2"]), ("B1_part1", C["B1"][:206])):
        seq = np.array(seq, np.int64)
        let = np.array([ord(letters[n]) - 97 if n in letters else -1 for n in seq], np.int64)
        out[name] = (seq, let)
    return out, letters


def homophones(letters, limit):
    H = [[] for _ in range(26)]
    for n in sorted(letters):
        if n <= limit:
            H[ord(letters[n]) - 97].append(n)
    return [np.array(h, np.int64) for h in H]


# ------------------------------------------------------------------ statistic and null
def r1(M):
    """R1 for each row of an (m, n) matrix of sequences."""
    M = np.atleast_2d(M)
    keys = M[:, :-1] * 10_000 + M[:, 1:]
    keys = np.sort(keys, axis=1)
    return (np.diff(keys, axis=1) == 0).sum(axis=1)


def perm_matrix(seq, let, nperm, rng):
    """Within-letter permutations; positions with no letter (above the key) stay fixed."""
    M = np.tile(seq, (nperm, 1))
    for c in range(26):
        idx = np.flatnonzero(let == c)
        k = len(idx)
        if k < 2:
            continue
        order = rng.permuted(np.tile(np.arange(k), (nperm, 1)), axis=1)
        M[:, idx] = seq[idx][order]
    return M


def lower_p(obs, null):
    return (1 + np.sum(null <= obs)) / (1 + len(null))


def upper_p(obs, null):
    return (1 + np.sum(null >= obs)) / (1 + len(null))


# ------------------------------------------------------------------ genuine encoders on a known letter sequence
def enc_table(seq, let, H, gam, avoid, rng):
    """Table encoder: each letter has a private preference order over its homophones; rank r is
    chosen with weight exp(-gam r). With avoid > 0, a candidate that would repeat an earlier pair is
    rejected with probability avoid (strict = 1: use any homophone that avoids it, if one exists)."""
    n = len(seq)
    pref = [rng.permutation(h) if len(h) else h for h in H]
    wts = [np.exp(-gam * np.arange(len(h))) for h in H]
    wts = [w / w.sum() if len(w) else w for w in wts]
    out = np.empty(n, np.int64)
    pairs = set()
    for i in range(n):
        c = let[i]
        if c < 0:
            out[i] = seq[i]
        else:
            h, w = pref[c], wts[c]
            y = h[rng.choice(len(h), p=w)]
            if avoid > 0 and i > 0 and (out[i - 1], y) in pairs and rng.random() < avoid:
                for _ in range(60):
                    z = h[rng.choice(len(h), p=w)]
                    if (out[i - 1], z) not in pairs:
                        y = z
                        break
                else:
                    free = [z for z in h if (out[i - 1], z) not in pairs]
                    if free:
                        y = free[0]
            out[i] = y
        if i > 0:
            pairs.add((out[i - 1], out[i]))
    return out


def enc_scan(seq, let, H, pr, avoid, rng):
    """Scanning encoder: from the last number, take the next homophone of the letter further on
    (wrapping); with probability pr start the search again from the top of the Declaration, which
    is what makes a scanner reuse numbers. Pair avoidance moves on to the next homophone."""
    n = len(seq)
    out = np.empty(n, np.int64)
    pairs = set()
    pos = 0
    for i in range(n):
        c = let[i]
        if c < 0:
            out[i] = seq[i]
        else:
            h = H[c]
            start = 0 if (i == 0 or rng.random() < pr) else pos
            j = int(np.searchsorted(h, start, side="right")) % len(h)
            y = h[j]
            if avoid > 0 and i > 0 and (out[i - 1], y) in pairs and rng.random() < avoid:
                for t in range(1, len(h)):
                    z = h[(j + t) % len(h)]
                    if (out[i - 1], z) not in pairs:
                        y = z
                        break
            out[i] = y
            pos = y
        if i > 0:
            pairs.add((out[i - 1], out[i]))
    return out


ENCODERS = {"table": enc_table, "scan": enc_scan}


def distinct_ratio(s):
    return len(set(s.tolist())) / len(s)


def tune(enc, seq, let, H, rng, lo, hi, increasing):
    """Bisect the encoder's reuse parameter so its mean distinct ratio matches the target's.
    The distinct ratio is a published, order-free statistic, not the statistic under test."""
    target = distinct_ratio(seq)
    for _ in range(18):
        mid = 0.5 * (lo + hi)
        dr = np.mean([distinct_ratio(ENCODERS[enc](seq, let, H, mid, 0.0, rng)) for _ in range(12)])
        # increasing: a larger parameter gives MORE reuse (lower distinct ratio)
        if (dr > target) == increasing:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi), target


# ------------------------------------------------------------------ stages
def design():
    OUT.mkdir(parents=True, exist_ok=True)
    T, letters = targets()
    rng = np.random.default_rng(SEED)
    res = {}
    for name, (seq, let) in T.items():
        limit = int(max(seq[let >= 0])) if (let >= 0).any() else 1312
        H = homophones(letters, max(limit, 1))
        params = {}
        params["table"], tgt = tune("table", seq, let, H, rng, 0.0, 3.0, True)
        params["scan"], _ = tune("scan", seq, let, H, rng, 0.0, 1.0, True)
        cell = {"n": int(len(seq)), "scored_positions": int((let >= 0).sum()), "key_limit": limit,
                "target_distinct_ratio": tgt, "params": params, "encoders": {}}
        for enc in ENCODERS:
            cell["encoders"][enc] = {}
            for cond, av in AVOID_LEVELS.items():
                calls, ps, drs, r1s = 0, [], [], []
                for _ in range(N_PLANT):
                    plant = ENCODERS[enc](seq, let, H, params[enc], av, rng)
                    null = r1(perm_matrix(plant, let, N_PERM_PLANT, rng))
                    o = int(r1(plant)[0])
                    p = lower_p(o, null)
                    ps.append(p)
                    r1s.append(o)
                    drs.append(distinct_ratio(plant))
                    calls += p <= ALPHA
                cell["encoders"][enc][cond] = {
                    "call_rate": float(calls / N_PLANT), "median_p_low": float(np.median(ps)),
                    "mean_R1": float(np.mean(r1s)), "mean_distinct_ratio": float(np.mean(drs))}
                print(name, enc, cond, cell["encoders"][enc][cond], flush=True)
        fa = float(max(cell["encoders"][e]["none"]["call_rate"] for e in ENCODERS))
        pw_strict = float(min(cell["encoders"][e]["strict"]["call_rate"] for e in ENCODERS))
        pw_partial = float(min(cell["encoders"][e]["partial"]["call_rate"] for e in ENCODERS))
        band = "decisive" if pw_strict >= 0.8 else ("evidence" if pw_strict >= 0.5 else "too weak")
        cell.update({"false_alarm_max": fa, "power_strict_min": pw_strict,
                     "power_partial_min": pw_partial, "power_band_strict": band,
                     "false_alarm_ok": bool(fa <= 0.05)})
        res[name] = cell
    (OUT / "design.json").write_text(json.dumps(res, indent=1))
    return res


def freeze():
    d = json.loads((OUT / "design.json").read_text())
    src = Path(__file__).read_bytes()
    plan = {
        "hypothesis": "H306: Beale's own letter-driven encodings repeat consecutive number pairs less often "
                      "than letter-preserving chance (the habit H064's pair-avoiding encoder needs; a call "
                      "cannot tell deliberate pair avoidance from homophone rotation, which lowers R1 too).",
        "upper_tail_note": "Scanning encoders without the habit sit far ABOVE the null (design: B2 scan, "
                           "none), so a high R1 says the hand works locally, not that it avoids pairs.",
        "statistic": "R1 (consecutive pairs repeating an earlier pair)",
        "null": "within-letter permutation of the numbers, letters by Beale's DoI numbering; "
                f"{N_PERM_REAL} permutations",
        "alpha_per_target": ALPHA, "family_alpha": 0.01, "targets": list(d),
        "call": "avoidance shown if lower-tail p <= alpha_per_target",
        "bands": {"if not called, strict avoidance in that target is": {
            "closed": "power_strict_min >= 0.8", "evidence against": "0.5-0.8", "too weak to decide": "< 0.5"},
            "valid only if": "false_alarm_max <= 0.05"},
        "design": d, "script_sha256": hashlib.sha256(src).hexdigest(),
        "real_numbers_scored": False,
    }
    FROZEN.write_text(json.dumps(plan, indent=1))
    print(json.dumps({k: (v["power_strict_min"], v["power_partial_min"], v["false_alarm_max"])
                      for k, v in d.items()}))


def real():
    plan = json.loads(FROZEN.read_text())
    T, _ = targets()
    rng = np.random.default_rng(SEED + 1)
    out = {"frozen_plan_sha256": hashlib.sha256(FROZEN.read_bytes()).hexdigest(), "targets": {}}
    for name, (seq, let) in T.items():
        null = r1(perm_matrix(seq, let, N_PERM_REAL, rng))
        o = int(r1(seq)[0])
        dsg = plan["design"][name]
        pl, pu = lower_p(o, null), upper_p(o, null)
        called = pl <= plan["alpha_per_target"]
        if called:
            verdict = "avoidance shown"
        elif not dsg["false_alarm_ok"]:
            verdict = "invalid (false alarms above 0.05)"
        elif dsg["power_strict_min"] >= 0.8:
            verdict = "closed (strict avoidance)"
        elif dsg["power_strict_min"] >= 0.5:
            verdict = "evidence against (strict avoidance)"
        else:
            verdict = "too weak to decide"
        out["targets"][name] = {
            "R1_observed": o, "null_mean": float(null.mean()), "null_sd": float(null.std()),
            "null_q": {q: float(np.quantile(null, q)) for q in (0.005, 0.05, 0.5, 0.95, 0.995)},
            "p_lower": float(pl), "p_upper": float(pu), "verdict": verdict,
            "power_strict_min": dsg["power_strict_min"], "power_partial_min": dsg["power_partial_min"],
            "false_alarm_max": dsg["false_alarm_max"]}
        print(name, out["targets"][name], flush=True)
    RES_JSON.write_text(json.dumps({"plan": plan, "real": out}, indent=1))


if __name__ == "__main__":
    {"design": design, "freeze": freeze, "real": real}[sys.argv[1]]()
