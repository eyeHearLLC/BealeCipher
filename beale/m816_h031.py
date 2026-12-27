"""M8.16 / H031: further classical second layers on the DoI decode (Playfair, autokey, Hill 2x2, rail fence,
keyed routes), with an overfitting null and planted controls. Solvers: beale/m816_layers.py.

Family (per target): 9 layer groups on Beale's numbering (N = 1312) + the 8 non-Playfair groups on the plain
count (N = 1321) = 17 variants. Each variant's statistic is the best mean quadgram score its solver reaches on the DoI decode
(numbers with no word dropped). Null: the same solvers on order-shuffled copies of the target (the
'best score after this much searching' on noise, so the solvers' overfitting is built in). Each
variant is standardized by its null mean / sd; T = max z over the 17 variants; the family-wise
threshold is the 99th percentile of T over the shuffles (cross-fitted halves).

Controls: held-out English of the target's length, put through the layer with a random key, then
encoded through the DoI with the B2-like encoder (rank weight exp(-0.17 r), round-number words x2,
1% slips; a z, which no DoI word starts with, gets a y word). Each control is scored by its planted
variant only (Beale numbering), so the power reported is a lower bound on P(T >= threshold).

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m816_h031 null  [N]     # per target, resumable
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m816_h031 ctrl  [N]
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m816_h031 prereg        # thresholds + power (frozen)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m816_h031 score         # real ciphers, after prereg
"""
import sys
import time

import numpy as np

from beale import m816_common as K
from beale import m816_layers as Ly

TGTS = ["B1", "B1p2", "B3"]
GROUPS_PLAIN = [g for g in Ly.GROUPS if g != "pf"]   # Playfair (the costliest solver) on Beale's numbering only
VARS = [(g, "beale") for g in Ly.GROUPS] + [(g, "plain") for g in GROUPS_PLAIN]
VNAMES = [f"{g}/{nb}" for g, nb in VARS]


def family_scores(cs, seed0):
    """cs: list of number sequences -> (len(cs), 17) variant scores."""
    out = np.empty((len(cs), len(VARS)))
    G = len(Ly.GROUPS)
    out[:, :G] = Ly.score_rows([K.decode(c, "beale") for c in cs], Ly.GROUPS, seed0)
    out[:, G:] = Ly.score_rows([K.decode(c, "plain") for c in cs], GROUPS_PLAIN, seed0 + 17)
    return out


def run_null(N=150, chunk=10):
    for tgt in TGTS:
        f = K.OUT / f"h031_null_{tgt}.npy"
        X = np.load(f) if f.exists() else np.zeros((0, len(VARS)))
        rng = np.random.default_rng(K.seed_of("h031null", tgt))
        shuf = [rng.permutation(K.TARGETS[tgt]) for _ in range(N)]
        while len(X) < N:
            t0 = time.time()
            i = len(X)
            X = np.vstack([X, family_scores(shuf[i:i + chunk], K.seed_of("h031", tgt, i))])
            np.save(f, X)
            print(f"[h031 null] {tgt} {len(X)}/{N} ({time.time() - t0:.0f}s per {chunk})", flush=True)


def plant(group, n, rng, zconv=False):
    p = K.english(rng, n + 40 if group == "pf" else n)   # Playfair lengthens the text (X fillers)
    ct, desc = Ly.layer_encrypt(group, p, rng)
    ct = ct[:n]
    nums = K.b2like(ct, rng)
    t = K.decode(nums, "beale")
    if zconv:  # diagnostic: a z convention the reader knows (only the 1% slips remain)
        t = t.copy()
        t[(ct == 25) & (t == 24)] = 25
    return t, desc


def run_ctrl(N=30):
    for tgt in TGTS:
        f = K.OUT / f"h031_ctrl_{tgt}.npz"
        if f.exists():
            continue
        n = len(K.TARGETS[tgt])
        rng = np.random.default_rng(K.seed_of("h031ctrl", tgt))
        S, Z, D = {}, {}, {}
        for g in Ly.GROUPS:
            t0 = time.time()
            rows, descs, rows_z = [], [], []
            for i in range(N):
                t, d = plant(g, n, rng)
                rows.append(t)
                descs.append(d)
            S[g] = Ly.score_rows(rows, [g], K.seed_of("h031c", tgt, g))[:, 0]
            D[g] = descs
            if g in ("ptakS", "ptakL", "pf", "hill", "ctak"):
                rz = [plant(g, n, rng, zconv=True)[0] for _ in range(N // 2)]
                Z[g] = Ly.score_rows(rz, [g], K.seed_of("h031cz", tgt, g))[:, 0]
            print(f"[h031 ctrl] {tgt} {g}: median {np.median(S[g]):.3f} ({time.time() - t0:.0f}s)", flush=True)
        np.savez(f, **{f"s_{g}": S[g] for g in S}, **{f"z_{g}": Z[g] for g in Z},
                 **{f"d_{g}": np.array(D[g]) for g in D})


def prereg():
    out = {"row": "H031", "written": K.now(), "alpha": K.ALPHA, "variants": VNAMES,
           "group_names": Ly.GROUP_NAMES, "targets": {}}
    for tgt in TGTS:
        X = np.load(K.OUT / f"h031_null_{tgt}.npy")
        Tn, mu, sd = K.family_null(X, seed=K.seed_of("h031fn", tgt))
        thr = K.threshold(Tn)
        cz = np.load(K.OUT / f"h031_ctrl_{tgt}.npz")
        pw = {}
        for g in Ly.GROUPS:
            j = VNAMES.index(f"{g}/beale")
            z = (cz[f"s_{g}"] - mu[j]) / sd[j]
            e = {"n": int(len(z)), "power": float((z >= thr).mean()), "z_median": float(np.median(z)),
                 "score_median": float(np.median(cz[f"s_{g}"])), "null_mean": float(mu[j]), "null_sd": float(sd[j]),
                 "band": K.band(float((z >= thr).mean()))}
            if f"z_{g}" in cz:
                zz = (cz[f"z_{g}"] - mu[j]) / sd[j]
                e["power_z_convention_diagnostic"] = float((zz >= thr).mean())
            pw[g] = e
        out["targets"][tgt] = {"n": int(len(K.TARGETS[tgt])), "n_null": int(len(X)), "T99": thr,
                               "T95": float(np.quantile(Tn, 0.95)), "null_T_median": float(np.median(Tn)),
                               "mu": mu.tolist(), "sd": sd.tolist(), "power": pw}
        print(tgt, "T99", round(thr, 2), {g: round(v["power"], 2) for g, v in pw.items()}, flush=True)
    K.save("h031_prereg", out)


def score():
    pre = K.load("h031_prereg")
    assert pre is not None, "run prereg first"
    res = {"row": "H031", "scored": K.now(), "prereg_written": pre["written"], "targets": {}}
    for tgt in TGTS:
        P = pre["targets"][tgt]
        x = family_scores([K.TARGETS[tgt]], K.seed_of("h031real", tgt))[0]
        X = np.load(K.OUT / f"h031_null_{tgt}.npy")
        Tn, _, _ = K.family_null(X, seed=K.seed_of("h031fn", tgt))
        T, j = K.fam_T(x, np.array(P["mu"]), np.array(P["sd"]))
        res["targets"][tgt] = {"T": T, "best_variant": VNAMES[j], "threshold": P["T99"], "pass": bool(T >= P["T99"]),
                               "p_familywise": K.emp_p(Tn, T),
                               "scores": dict(zip(VNAMES, map(float, x))),
                               "z": dict(zip(VNAMES, map(float, (x - np.array(P["mu"])) / np.array(P["sd"]))))}
        print(tgt, f"T {T:.2f} @ {VNAMES[j]}  thr {P['T99']:.2f}  p {res['targets'][tgt]['p_familywise']:.3f}", flush=True)
    K.save("h031_score", res)


if __name__ == "__main__":
    cmd = sys.argv[1]
    arg = int(sys.argv[2]) if len(sys.argv) > 2 else None
    if cmd == "null":
        run_null(arg or 150)
    elif cmd == "ctrl":
        run_ctrl(arg or 30)
    elif cmd == "prereg":
        prereg()
    elif cmd == "score":
        score()
