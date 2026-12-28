"""M8.90 / H309: is there any statistic that tells planted invented numbers from genuine encodings near Cipher 3?

M8.89 showed that the project's model comparison calls the invented-numbers model's own pseudo-ciphers
"genuine" (gate failed), so no comparison of Cipher 3 can be read until something separates the two near B3.
This searches for one. The plan, candidates, split and gate are frozen in
data/derived/recognizer/frozen_plan.md before any run; Cipher 3 is scored only if the gate passes.

Pseudo-B3s: the six models of reviews/2026-12/b3_letter_key.py (F, Fx invented; WT, LT, LS pair-avoiding
genuine encoders; LT0 control), fitted to B3 the same way (100k prior draws, importance proposal on the 2,000
nearest, 300k proposal draws), keeping every draw within distance 3.5 of B3 on the 12 statistics, with its
sequence. Candidates: the 33 project statistics plus 30 new ones (Angelike and Musch's measures of human
random generation, adapted to Beale numbers: on drift-removed local deciles and on last digits; block reuse).

    python3 reviews/2026-12/b3_letter_key.py SCRATCH setup          # NLTK keys (design); or copy the 31-book npz
    python3 beale/m890_recognizer.py SCRATCH sim F                  # and Fx WT LT LS
    python3 beale/m890_recognizer.py SCRATCH gate                   # design/test split, frozen selection, gate
    python3 beale/m890_recognizer.py SCRATCH stage2                 # on the 31-book corpus: fixed choice, gate again
    python3 beale/m890_recognizer.py SCRATCH score                  # Cipher 3: refuses unless stage 2 passed
"""
import json
import sys
import types
import zlib
from pathlib import Path

import numpy as np

W = Path(sys.argv[1]).resolve()
CMD = sys.argv[2]
sys.path.insert(0, str(W))
import beale  # noqa: E402
from beale import stats as S  # noqa: E402

K = types.ModuleType("beale.m816_common")
K.ROOT, K.OUT, K.SMOKE, K.ALPHA, K._L = W, W / "data/derived", False, 0.01, S.load_doi()[0]
sys.modules["beale.m816_common"] = beale.m816_common = K
from beale import b3_fabrication_model as B  # noqa: E402
from beale import m816_h064 as H  # noqa: E402

SMOKE = bool(__import__("os").environ.get("M890_SMOKE"))  # plumbing check only, never reported
N, DRAWS, TOL = 618, (5_000 if SMOKE else 100_000), 3.5
MAX_EXTRA = 4  # extra rounds of 300k proposal draws if fewer than KEEP accepted
KEEP = 60 if SMOKE else 600
INVENTED, GENUINE = ["F", "Fx"], ["WT", "LT", "LS"]
GATE = 0.80
MIN_TEST = 100  # fewer test pseudo-ciphers for any model = too few to decide, gate not passed
OBS = B.stat_vec(B.B3)
R1, COV = B.SI["repeated_pairs_R1"], B.SI["coverage_1_99"]
IDX = np.concatenate([B.FIT_IDX, [R1, COV]])
SCALE = np.concatenate([H.SCALE_B3, [4.4, 0.05]])


def dist(X, o):
    return np.sqrt((((X - o) / SCALE) ** 2).sum(1))


# ------------------------------------------------------------------ new statistics (frozen list)
def local_deciles(x, half=25):
    """Drift removed: each number's rank among its neighbors within +-half positions, as a decile 0..9."""
    n = len(x)
    d = np.empty(n, np.int64)
    for i in range(n):
        w = x[max(0, i - half):i + half + 1]
        r = (w < x[i]).sum() + 0.5 * ((w == x[i]).sum() - 1)
        d[i] = min(9, int(10 * r / max(len(w) - 1, 1)))
    return d


def rng_measures(s, k):
    """Angelike and Musch's family on a symbol sequence over k symbols."""
    s = np.asarray(s)
    n = len(s)
    last, gaps = {}, []
    for i, v in enumerate(s):
        if v in last:
            gaps.append(i - last[v])
        last[v] = i
    rep_gap = float(np.median(gaps)) if gaps else float(n)
    seen, cnt, lens = set(), 0, []
    for v in s:
        cnt += 1
        seen.add(v)
        if len(seen) == k:
            lens.append(cnt)
            seen, cnt = set(), 0
    coupon = float(np.mean(lens)) if lens else float(n)
    lag = [float((s[g:] == s[:-g]).mean() * k) for g in range(1, 7)]  # repeat rate at lag g / chance
    comp = len(zlib.compress(bytes((s % 256).astype(np.uint8)), 9)) / n
    pairs = np.bincount(s[:-1] * k + s[1:], minlength=k * k) / (n - 1)
    p = pairs[pairs > 0]
    redund = 1 - (-(p * np.log2(p)).sum()) / np.log2(k * k)
    step = np.diff(s)
    adj = float((np.abs(step) == 1).mean())
    turn = float(((step[1:] * step[:-1]) < 0).mean())
    return [rep_gap, coupon] + lag + [comp, redund, adj, turn]


def block_measures(x, b):
    blk = x // b
    last, gaps = {}, []
    for i, v in enumerate(blk):
        if v in last:
            gaps.append(i - last[v])
        last[v] = i
    k = len(np.unique(blk))
    seen, cnt, lens = set(), 0, []
    for v in blk:
        cnt += 1
        seen.add(v)
        if len(seen) == k:
            lens.append(cnt)
            seen, cnt = set(), 0
    return [float(np.median(gaps)) if gaps else float(len(x)), float((blk[1:] == blk[:-1]).mean()),
            float(lens[0]) if lens else float(len(x))]


RM = ["rep_gap_median", "coupon", "lag1", "lag2", "lag3", "lag4", "lag5", "lag6", "zlib", "redundancy",
      "adjacency", "turning"]
NEW_NAMES = ([f"dec_{m}" for m in RM] + [f"last_{m}" for m in RM]
             + [f"blk{b}_{m}" for b in (10, 25) for m in ("gap_median", "same_block", "coupon_first")])
NAMES = list(B.STAT_NAMES) + NEW_NAMES


def features(x):
    x = np.asarray(x, np.int64)
    return (list(B.stat_vec(x)) + rng_measures(local_deciles(x), 10) + rng_measures(x % 10, 10)
            + block_measures(x, 10) + block_measures(x, 25))


# ------------------------------------------------------------------ pseudo-B3s with their sequences
def model_sim(m, rng):
    if m in ("F", "Fx"):
        kind = "fab" if m == "F" else "fab_x"
        P = len(B.PARAMS[kind])

        def sim(U, seqs=False):
            z = np.zeros(len(U), np.int64)
            TH = np.ascontiguousarray(B.from_unit(kind, U, 2000))
            sd = rng.integers(1, 2**31 - 1, len(U))
            X = np.nan_to_num(B.run_stats(0, N, TH, sd, B.KEY, z, B.ENG, z))
            return (X, B.run_seqs(0, N, TH, sd, B.KEY, z, B.ENG, z)) if seqs else X
    else:
        kind = 1 if m[1] == "S" else 2
        P = len(H.PNAMES[kind])
        H.MODELS[m] = (kind, "gen")
        H.GEN_KEY = B.ENG if m[0] == "L" else B.KEY

        def sim(U, seqs=False):
            TH = H.from_unit(kind, U, 2000)
            if m.endswith("0"):
                TH[:, -1] = 0
            return H.simulate(m, TH, rng, N, seqs=seqs)
    return sim, P


def simulate(m):
    rng = np.random.default_rng(zlib.crc32(f"m890:{m}".encode()))
    sim, P = model_sim(m, rng)
    U1 = rng.random((DRAWS, P))
    mu, cov = B._fit_prop(U1[np.argsort(dist(sim(U1)[:, IDX], OBS[IDX]))[:2000]])
    keepX, keepS, keepW, total = [], [], [], 0
    for _ in range(1 + MAX_EXTRA):
        U2 = B._prop_sample(rng, 3 * DRAWS, P, mu, cov, 0.2, 5.0)
        w = 1 / B._prop_density(U2, mu, cov, 0.2, 5.0)
        for i in range(0, len(U2), 25_000):
            X, Q = sim(U2[i:i + 25_000], seqs=True)
            a = dist(X[:, IDX], OBS[IDX]) < TOL
            keepX.append(X[a]), keepS.append(Q[a]), keepW.append(w[i:i + 25_000][a])
        total += len(U2)
        if sum(len(k) for k in keepX) >= KEEP:
            break
    X, Q, w = np.concatenate(keepX), np.concatenate(keepS), np.concatenate(keepW)
    sel = rng.permutation(len(X))[:KEEP]
    F = np.array([features(q) for q in Q[sel]])
    np.savez(W / f"m890_{m}.npz", F=F, w=w[sel], n_accepted=len(X), n_draws=total)
    print(m, "accepted", len(X), "of", total, "kept", len(sel))


# ------------------------------------------------------------------ frozen selection and gate
def load():
    D = {m: np.load(W / f"m890_{m}.npz") for m in INVENTED + GENUINE}
    rng = np.random.default_rng(890)
    half = {}
    for m, d in D.items():
        idx = rng.permutation(len(d["F"]))
        half[m] = (d["F"][idx[: len(idx) // 2]], d["F"][idx[len(idx) // 2:]])
    return D, half


def per_model_acc(score_fn, part, half):
    """Share classified correctly, per model; score > 0 means 'invented'."""
    return {m: float(((score_fn(half[m][part]) > 0) == (m in INVENTED)).mean()) for m in half}


def single_rules(half):
    rules = []
    for j, nm in enumerate(NAMES):
        vals = np.unique(np.quantile(np.concatenate([half[m][0][:, j] for m in half]), np.linspace(0.01, .99, 99)))
        best = (-1, None, None)
        for t in vals:
            for sgn in (1, -1):
                f = (lambda X, j=j, t=t, sgn=sgn: sgn * (X[:, j] - t) + 1e-12 * sgn)
                acc = per_model_acc(f, 0, half)
                if min(acc.values()) > best[0]:
                    best = (min(acc.values()), t, sgn)
        rules.append((best[0], f"{nm} {'>' if best[2] > 0 else '<'} {best[1]:.4g}", j, best[1], best[2]))
    return sorted(rules, key=lambda r: -r[0])


def learned_cv(half, kind, folds=5):
    """Design-half accuracy of a learned classifier by 5-fold cross-validation (a fitted model's own
    training accuracy would always win the selection)."""
    rng = np.random.default_rng(8901)
    fold = {m: rng.integers(0, folds, len(half[m][0])) for m in half}
    hit = {m: np.zeros(len(half[m][0]), bool) for m in half}
    for k in range(folds):
        tr = {m: (half[m][0][fold[m] != k], None) for m in half}
        _, f = learned(tr, kind)
        for m in half:
            te = half[m][0][fold[m] == k]
            if len(te):
                hit[m][fold[m] == k] = (f(te) > 0) == (m in INVENTED)
    return min(float(h.mean()) for h in hit.values())


def learned(half, kind):
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    X = np.concatenate([half[m][0] for m in half])
    y = np.concatenate([np.full(len(half[m][0]), m in INVENTED) for m in half])
    sw = np.concatenate([np.full(len(half[m][0]), 1 / (len(INVENTED) if m in INVENTED else len(GENUINE)))
                         for m in half])
    if kind == "logistic":
        clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000))
        clf.fit(X, y, logisticregression__sample_weight=sw)
    else:
        clf = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, random_state=890)
        clf.fit(X, y, sample_weight=sw)
    return clf, (lambda Z: clf.predict_proba(Z)[:, 1] - 0.5)


def gate():
    D, half = load()
    rules = single_rules(half)
    cands = [(r[0], r[1], (lambda X, r=r: r[4] * (X[:, r[2]] - r[3]) + 1e-12 * r[4])) for r in rules[:5]]
    for kind in ("logistic", "boosted"):
        clf, f = learned(half, kind)
        cands.append((learned_cv(half, kind), f"{kind} on all {len(NAMES)}", f))
    best = max(cands, key=lambda c: c[0])
    test = per_model_acc(best[2], 1, half)
    out = {"accepted": {m: int(D[m]["n_accepted"]) for m in D}, "draws": {m: int(D[m]["n_draws"]) for m in D},
           "top_single_design_min_acc": [[round(r[0], 3), r[1]] for r in rules[:10]],
           "learned_design_min_acc": {c[1]: round(c[0], 3) for c in cands[5:]},
           "chosen": best[1], "chosen_design_min_acc": round(best[0], 3),
           "test_acc_per_model": {m: round(v, 3) for m, v in test.items()},
           "test_n_per_model": {m: len(half[m][1]) for m in half},
           "gate_pass": bool(min(test.values()) >= GATE and min(len(half[m][1]) for m in half) >= MIN_TEST)}
    (W / "m890_gate.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def stage2():
    """Stage 2: the stage-1 choice fixed (logistic regression on all 63), refit on this machine's design
    half, gated once on its test half. Writes m890_stage2.json; B3 is not touched here."""
    D, half = load()
    _, f = learned(half, "logistic")
    test = per_model_acc(f, 1, half)
    out = {"accepted": {m: int(D[m]["n_accepted"]) for m in D}, "draws": {m: int(D[m]["n_draws"]) for m in D},
           "chosen_fixed_from_stage1": f"logistic on all {len(NAMES)}",
           "test_acc_per_model": {m: round(v, 3) for m, v in test.items()},
           "test_n_per_model": {m: len(half[m][1]) for m in half},
           "gate_pass": bool(min(test.values()) >= GATE and min(len(half[m][1]) for m in half) >= MIN_TEST)}
    (W / "m890_stage2.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def heldout():
    """Amendment 2 (before Cipher 3 is scored): models the recognizer never saw. Inventors H_walk (numbers
    with no key) and H_doi (holarchic's hoaxer scanning the Declaration); genuine G_table, G_scan (M3, no pair
    avoidance) and LT0. 50,000 prior draws each (LT0: proposal draws as in sim); the 300 nearest to Cipher 3
    on the 12 statistics are classified by the recognizer fitted on this machine's design half."""
    from beale import m3_models as M3
    D, half = load()
    _, f = learned(half, "logistic")
    out = {}
    for m in ("H_walk", "H_doi", "G_table", "G_scan", "LT0"):
        rng = np.random.default_rng(zlib.crc32(f"m890h:{m}".encode()))
        if m == "LT0":
            sim, P = model_sim(m, rng)
            X, Q = sim(rng.random((50_000, P)), seqs=True)
        else:
            Q = [M3.SIMS[m](rng, N, M3.PRIORS[m](rng, 2000)) for _ in range(50_000)]
            Q = np.array([q for q in Q if len(q) == N], np.int64)  # a scan can run out of letters: drop short ones
            X = np.array([B.stat_vec(q) for q in Q])
        d = dist(np.nan_to_num(X)[:, IDX], OBS[IDX])
        near = np.argsort(d)[:300]
        Fh = np.array([features(q) for q in Q[near]])
        inv = f(Fh) > 0
        right = inv if m.startswith("H") else ~inv
        out[m] = {"n_draws_full_length": len(Q), "truth": "invented" if m.startswith("H") else "genuine", "correct": round(float(right.mean()), 3),
                  "n_within_tol_3.5": int((d < TOL).sum()),
                  "distance_of_300_nearest_q50_max": [round(float(np.median(d[near])), 2), round(float(d[near].max()), 2)]}
    (W / "m890_heldout.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def score():
    """Only after a stage-2 pass (frozen plan). Amendment 1 (before Cipher 3 is scored): also report how
    typical Cipher 3 is of the pseudo-ciphers, and make no call if its score lies outside every test score."""
    g = json.loads((W / "m890_stage2.json").read_text())
    if not g["gate_pass"]:
        sys.exit("stage-2 gate failed: Cipher 3 is not scored (frozen plan)")
    D, half = load()
    clf, f = learned(half, "logistic")
    b3 = np.array([features(np.asarray(B.B3[:N], np.int64))])
    s3 = float(f(b3)[0])
    T = {m: f(half[m][1]) for m in half}
    p_gen = float(np.mean([(T[m] >= s3).mean() for m in GENUINE]))
    p_inv = float(np.mean([(T[m] <= s3).mean() for m in INVENTED]))
    allt = np.concatenate([half[m][1] for m in half])
    lo, hi = np.quantile(allt, 0.005, axis=0), np.quantile(allt, 0.995, axis=0)
    outside = [NAMES[j] for j in range(len(NAMES)) if not lo[j] <= b3[0, j] <= hi[j]]
    sc = np.concatenate(list(T.values()))
    in_range = bool(sc.min() <= s3 <= sc.max())
    lr = clf.named_steps["logisticregression"]
    top = np.argsort(-np.abs(lr.coef_[0]))[:8]
    if not in_range:
        call = "out of range: no call"
    elif p_gen <= 0.05:
        call = "Cipher 3 looks invented to the recognizer (p_gen <= 0.05)"
    elif p_inv <= 0.05:
        call = "Cipher 3 looks genuine to the recognizer (p_inv <= 0.05)"
    else:
        call = "no call (neither p at or below 0.05)"
    out = {"b3_score": round(s3, 4), "p_gen": round(p_gen, 4), "p_inv": round(p_inv, 4), "call": call,
           "b3_in_range_of_test_scores": in_range, "features_outside_central_99pct": outside,
           "test_score_quantiles": {m: np.round(np.quantile(T[m], [.05, .5, .95]), 3).tolist() for m in T},
           "largest_standardized_weights": {NAMES[j]: round(float(lr.coef_[0][j]), 3) for j in top},
           "b3_values_of_those": {NAMES[j]: round(float(b3[0, j]), 4) for j in top}}
    (W / "m890_score.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


{"sim": lambda: simulate(sys.argv[3]), "gate": gate, "stage2": stage2, "heldout": heldout, "score": score}[CMD]()
