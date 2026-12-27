"""M8.42 (ledger H260): Viktor Wase's base-specific last-digit claim, tested against genuine encodings.

Wase 2020 (HistoCrypt, pp. 153-157) finds the last digits of all three ciphers uneven (discrete Kolmogorov-Smirnov
against uniform, Monte Carlo p-value, all tokens). He calls it damning that for Ciphers 1 and 3 the p-values are large
in every base prime to 10 except 10 itself, while genuine Cipher 2's are small in every base. He had no simulated
encoder and no planted control. This module rebuilds his statistic, measures how often genuine encodings shaped like
each cipher show a base-10-only pattern (the null), and how often fabricated sequences with a human digit habit do
(the planted control), freezes the thresholds, and only then scores the ciphers.

    .venv/bin/python -m beale.m842_wase sims     # null and control sets, S per sequence (no real cipher values)
    .venv/bin/python -m beale.m842_wase freeze   # thresholds and power -> data/derived/wase_base_specificity/frozen.json
    .venv/bin/python -m beale.m842_wase real     # score B1, B1[206:], B3, then B1[207:] and B2; Wase's own p-values

Brief: M8.42. Only n and the largest number of each target are read before the freeze (as in M8.38).
"""
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

from beale import m838_hammer as H

OUT = Path(__file__).resolve().parent.parent / "data" / "derived" / "wase_base_specificity"
OTHER_BASES = [3, 7, 13, 17, 19, 21, 23, 27, 29, 31]   # prime to 10, without 10's neighbors 9 and 11 (as Wase)
BASES = [10] + OTHER_BASES
N_KS = 20000          # uniform multinomial draws per (n, base) for the KS p-value
FAMILY = ["B1", "B1p2", "B3"]
CHECKS = ["B1p2_207", "B2"]
ALPHA = 0.01
N_CTRL, N_GPOST, N_FAB = 4000, 2000, 4000


def log(msg):
    OUT.mkdir(parents=True, exist_ok=True)
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {msg}"
    print(line, flush=True)
    with open(OUT / "run.log", "a") as f:
        f.write(line + "\n")


def seed(*parts):
    return int(hashlib.sha256("|".join(map(str, ("m842",) + parts)).encode()).hexdigest()[:8], 16)


# ------------------------------------------------------------------------------- Wase's statistic
def ks_dist(X, b):
    """discrete KS distance of (x mod b) against uniform on 0..b-1, per row of X (N x n)."""
    X = np.atleast_2d(np.asarray(X, np.int64))
    N, n = X.shape
    idx = (np.arange(N)[:, None] * b + X % b).ravel()
    C = np.bincount(idx, minlength=N * b).reshape(N, b)
    F = np.cumsum(C, 1) / n
    U = np.arange(1, b + 1) / b
    return np.abs(F - U).max(1)


_NULL = {}


def ks_null(n, b, draws=N_KS):
    key = (n, b, draws)
    if key not in _NULL:
        rng = np.random.default_rng(seed("ksnull", n, b, draws))
        C = rng.multinomial(n, np.full(b, 1.0 / b), size=draws)
        F = np.cumsum(C, 1) / n
        _NULL[key] = np.sort(np.abs(F - np.arange(1, b + 1) / b).max(1))
    return _NULL[key]


def ks_p(D, n, b, draws=N_KS):
    """Monte Carlo p-value: share of uniform draws with a distance at least D (with the +1 correction)."""
    null = ks_null(n, b, draws)
    ge = len(null) - np.searchsorted(null, np.asarray(D) - 1e-12, side="left")
    return (1 + ge) / (1 + len(null))


def profile(X):
    """-log10 p per base (columns in BASES order) and S = L10 - mean(L_other)."""
    X = np.atleast_2d(np.asarray(X, np.int64))
    n = X.shape[1]
    L = np.stack([-np.log10(ks_p(ks_dist(X, b), n, b)) for b in BASES], 1)
    return L, L[:, 0] - L[:, 1:].mean(1)


# ------------------------------------------------------------------------------- simulated sets
def sims():
    OUT.mkdir(parents=True, exist_ok=True)
    for t in FAMILY + CHECKS:
        f = OUT / f"sims_{t}.npz"
        if f.exists():
            log(f"sims {t}: exists, skipped")
            continue
        t0 = time.time()
        sets = {}
        Xc, lab_c = H.controls(t, N_CTRL, seed(t, "ctrl"))
        sets["ctrl"] = (Xc, lab_c)
        Xg, lab_g = H.gpost_seqs(t, N_GPOST, seed(t, "gpost") % 100000)
        sets["gpost"] = (Xg, lab_g)
        if t != "B2":
            for kind in ("F_human", "F_post"):
                Xf = H.null_seqs(t, kind, N_FAB, seed(t, kind) % 100000)
                sets[kind] = (Xf, np.array([kind] * len(Xf)))
        out = {}
        for k, (X, lab) in sets.items():
            L, S = profile(X)
            out[f"{k}_L"], out[f"{k}_S"], out[f"{k}_lab"] = L, S, lab
            out[f"{k}_X"] = X.astype(np.int32)
            log(f"sims {t}: {k} {len(X)} sequences (n {X.shape[1]}, max {X.max()}) ({time.time() - t0:.0f}s)")
        np.savez_compressed(f, **out)
        log(f"sims {t}: saved ({time.time() - t0:.0f}s)")


def _load(t):
    return dict(np.load(OUT / f"sims_{t}.npz", allow_pickle=False))


def wase_pattern(L):
    """Wase's verbal pattern: base 10 significant at 1% and no other base below 5%."""
    return (L[:, 0] >= 2) & (L[:, 1:].max(1) < -np.log10(0.05))


def freeze():
    a = ALPHA / len(FAMILY)
    fr = {"written": time.strftime("%Y-%m-%dT%H:%M:%S"), "bases": BASES, "other_bases": OTHER_BASES, "n_ks": N_KS,
          "alpha_familywise": ALPHA, "alpha_per_target": a, "family": FAMILY, "checks": CHECKS, "targets": {}}
    for t in FAMILY + CHECKS:
        d = _load(t)
        q = {k: float(np.quantile(d[f"{k}_S"], 1 - a)) for k in ("ctrl", "gpost")}
        thr = max(q.values())
        row = {"n": int(d["ctrl_X"].shape[1]), "threshold_S": thr, "quantiles": q,
               "genuine_S_median": {k: float(np.median(d[f"{k}_S"])) for k in ("ctrl", "gpost")},
               "genuine_wase_pattern_rate": {k: float(wase_pattern(d[f"{k}_L"]).mean()) for k in ("ctrl", "gpost")},
               "genuine_base10_p01_rate": {k: float((d[f"{k}_L"][:, 0] >= 2).mean()) for k in ("ctrl", "gpost")},
               "genuine_false_alarm": {k: float((d[f"{k}_S"] > thr).mean()) for k in ("ctrl", "gpost")}}
        cells = {}
        for lab in np.unique(d["ctrl_lab"]):
            m = d["ctrl_lab"] == lab
            cells[str(lab)] = {"S_q99": float(np.quantile(d["ctrl_S"][m], 0.99)),
                               "base10_p01_rate": float((d["ctrl_L"][m, 0] >= 2).mean())}
        row["ctrl_cells"] = cells
        if "F_human_S" in d:
            for k in ("F_human", "F_post"):
                row[f"power_{k}"] = float((d[f"{k}_S"] > thr).mean())
                row[f"{k}_S_median"] = float(np.median(d[f"{k}_S"]))
                row[f"{k}_wase_pattern_rate"] = float(wase_pattern(d[f"{k}_L"]).mean())
                row[f"{k}_base10_p01_rate"] = float((d[f"{k}_L"][:, 0] >= 2).mean())
            p = row["power_F_human"]
            row["band_if_null"] = "closed" if p >= 0.8 else "evidence against" if p >= 0.5 else "too weak to decide"
        fr["targets"][t] = row
        log(f"freeze {t}: threshold S {thr:.3f}; " + (f"power F_human {row.get('power_F_human', float('nan')):.3f}, "
                                                       f"F_post {row.get('power_F_post', float('nan')):.3f}"))
    (OUT / "frozen.json").write_text(json.dumps(fr, indent=1))
    log("frozen.json written")


def real():
    fr = json.loads((OUT / "frozen.json").read_text())
    T = H.targets()
    res = {"scored": time.strftime("%Y-%m-%dT%H:%M:%S"), "frozen_written": fr["written"], "targets": {}}
    for t in FAMILY + CHECKS:
        x = T[t]
        L, S = profile(x[None, :])
        L, S = L[0], float(S[0])
        d = _load(t)
        g = np.concatenate([d["ctrl_S"], d["gpost_S"]])
        row = {"n": len(x), "S": S, "threshold_S": fr["targets"][t]["threshold_S"],
               "above": bool(S > fr["targets"][t]["threshold_S"]),
               "minus_log10_p": dict(zip(map(str, BASES), map(float, L))),
               "p": {str(b): float(10 ** -v) for b, v in zip(BASES, L)},
               "wase_pattern": bool(wase_pattern(L[None, :])[0]),
               "genuine_share_at_or_above": {k: float((d[f"{k}_S"] >= S).mean()) for k in ("ctrl", "gpost")},
               "genuine_pooled_share_at_or_above": float((g >= S).mean())}
        if "F_human_S" in d:
            row["fabricated_share_at_or_above"] = {k: float((d[f"{k}_S"] >= S).mean()) for k in ("F_human", "F_post")}
        # Wase's base-10 p with 1,000,000 uniform draws (his iteration count), all tokens
        n = len(x)
        row["wase_base10_p_1e6"] = float(ks_p(ks_dist(x[None, :], 10), n, 10, draws=1_000_000)[0])
        row["even_share"] = float((x % 2 == 0).mean())
        row["last_digit_counts"] = np.bincount(x % 10, minlength=10).tolist()
        res["targets"][t] = row
        log(f"real {t}: S {S:.3f} vs {row['threshold_S']:.3f} -> {'ABOVE' if row['above'] else 'below'}; "
            f"p10 {row['p']['10']:.4g} (1e6: {row['wase_base10_p_1e6']:.4g}); wase pattern {row['wase_pattern']}")
    (OUT / "real.json").write_text(json.dumps(res, indent=1))
    log("real.json written")


# ------------------------------------------------------------------------------- power curve (added before the real pass)
SWEEP_Q = [0.05, 0.1, 0.2, 0.3, 0.5]
PREF = {"round_0_5": (0, 5), "even": (0, 2, 4, 6, 8)}


def digit_pref(X, q, pref, M, rng):
    """move each number, with probability q, to the nearest number (within 4, inside 1..M) whose last digit is in pref."""
    X = np.asarray(X, np.int64).copy()
    move = rng.random(X.shape) < q
    best = np.full(X.shape, 99, np.int64)
    tgt = X.copy()
    for k in sorted(range(-4, 5), key=lambda k: (abs(k), rng.random())):
        Y = X + k
        ok = np.isin(Y % 10, pref) & (Y >= 1) & (Y <= M) & (abs(k) < best)
        tgt = np.where(ok, Y, tgt)
        best = np.where(ok, abs(k), best)
    return np.where(move, tgt, X)


def sweep():
    fr = json.loads((OUT / "frozen.json").read_text())
    res = {"written": time.strftime("%Y-%m-%dT%H:%M:%S"), "note": "planted base-10 digit preference on the F_post fabrications; "
           "power at the frozen thresholds; written before any real cipher was scored", "targets": {}}
    for t in FAMILY + ["B1p2_207"]:
        d = _load(t)
        X = d["F_post_X"].astype(np.int64)
        M = int(X.max())
        thr = fr["targets"][t]["threshold_S"]
        rows = {}
        for name, pref in PREF.items():
            for q in SWEEP_Q:
                Y = digit_pref(X, q, pref, M, np.random.default_rng(seed(t, name, q)))
                L, S = profile(Y)
                rows[f"{name}|{q}"] = {"power": float((S > thr).mean()), "base10_p01_rate": float((L[:, 0] >= 2).mean()),
                                        "S_median": float(np.median(S))}
                log(f"sweep {t} {name} q {q}: power {rows[f'{name}|{q}']['power']:.3f}, base-10 p<0.01 {rows[f'{name}|{q}']['base10_p01_rate']:.3f}")
        res["targets"][t] = rows
    (OUT / "sweep.json").write_text(json.dumps(res, indent=1))
    log("sweep.json written")


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else ""
    {"sims": sims, "freeze": freeze, "sweep": sweep, "real": real}[step]()
