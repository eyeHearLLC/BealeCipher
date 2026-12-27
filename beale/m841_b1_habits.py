"""M8.41 (ledger H259): do Hammer's calls on B1 come from a fabricator's number habits?

M8.38 (results/hammer_replication.md) found that Hammer's modulo test and the pooled discriminant call B1 genuine
against the project's fitted fabrication null, that B1 part 2 = B1[206:] is called by the summary statistics (its
single 2,906) and by modulo, and B1[207:] by summary only. B1 is 59% even and prefers multiples of 10 and 20. This
module puts M8.38's frozen tests, unchanged, against fabricated sequences that share B1's number habits:

    parity     each odd number moves to an even neighbor (x - 1 or x + 1, equally likely) with probability q
    round      each number moves to the nearest multiple of 10 with probability r10, else to the nearest multiple
               of 5 with probability r5 (ties at x = ...5 for the multiple of 10 broken at random; 0 -> 5 or 10)
    far-out    each number is replaced, with probability f, by a uniform draw on 1313..3000 (above Beale's key
               length of 1312)

applied in the order far-out, parity, round, on top of M8.38's null (F_post: the fitted fabrication model; F_human:
the same with the human digit layer; for B1 the fitted part-1 alphabet walk followed by F fitted to part 2), and
conditioned on the target's range exactly as M8.38's null was (a sequence whose largest number exceeds the
target's is redrawn). Seven habit models: P, R, F, PR, PF, RF, PRF (k = 1, 2, 1, 3, 2, 3, 4 parameters).

Fit (habit shares only, never Hammer's statistics): per target and base kind, minimize the simulated -2 log
likelihood of the target's habit shares,
    D = (s - mu)' Sigma^-1 (s - mu) + ln det Sigma - 2 ln p_c,
s = (even share, multiples of 5, of 10, of 20), mu and Sigma their mean and covariance over the habit model's
range-conditioned sequences, and p_c the share of those sequences whose count above 1312 lies within w of the
target's (w = max(1, round(0.2 c))). The count enters as an empirical probability because the base null's count is
bimodal (most part-2 fakes have none, some have dozens), so a Gaussian term would be meaningless. Common random
numbers, coordinate search on shrinking grids. Best-fitting model per target: smallest AIC = D + 2k summed over
the two base kinds.

Commands (`NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m841_b1_habits <cmd>`):
    base     base null pools per target and kind (fit pool 2,000; null pool 9,000), resumable
    fit      habit fits -> fits.json
    sims     10,000 habit-null sequences per model per target (5,000 per base kind); features and Hammer's
             counts -> sims/<target>_<model>.npz (resumable)
    calib    call rates under M8.38's frozen tests; new family-wise thresholds; power -> calib.json
    source   habit shares in B2, in M8.38's DoI-keyed genuine encodings, in a plain DoI encoder and in the DoI's
             numbering -> source.json
    freeze   frozen.json (then commit, then score)
    score    (after the freeze commit) B1, B1 part 2, B1[207:] -> real.json
    report   results/b1_number_habits.{md,json} (beale/m841_report.py)
Log: data/derived/b1_number_habits/run.log. Stop with `touch data/derived/b1_number_habits/STOP`.
"""
import hashlib
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

os.environ.setdefault("NUMBA_NUM_THREADS", "2")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import m838_hammer as H  # noqa: E402
from beale import m838_stats as M  # noqa: E402

OUT = ROOT / "data/derived/b1_number_habits"
LOG = OUT / "run.log"
BASE = OUT / "base"
SIMS = OUT / "sims"
H38 = ROOT / "data/derived/hammer_replication"
# M8.38's posterior cache lives in its own folder; this workstream writes its own draws here instead.
H.POST = OUT / "post"

ALPHA = 0.01
TARGETS = ["B1", "B1p2", "B1p2_207"]
KINDS = ["F_post", "F_human"]
N_FIT = 2000
N_POOL = 9000
N_PER_KIND = 5000          # 10,000 habit-null sequences per model per target
FAR_LO, FAR_HI = 1313, 3000
KEYLEN = 1312
PARAMS = ["q", "r5", "r10", "f"]
MODELS = {"P": ["q"], "R": ["r5", "r10"], "F": ["f"], "PR": ["q", "r5", "r10"], "PF": ["q", "f"],
          "RF": ["r5", "r10", "f"], "PRF": ["q", "r5", "r10", "f"]}
BOUNDS = {"q": (0.0, 0.6), "r5": (0.0, 0.4), "r10": (0.0, 0.4), "f": (0.0, 0.08)}
SHARE_NAMES = ["even", "mult5", "mult10", "mult20", "count_gt1312"]


def log(msg):
    OUT.mkdir(parents=True, exist_ok=True)
    line = f"{datetime.now().isoformat(timespec='seconds')} {msg}"
    print(line, flush=True)
    with open(LOG, "a") as fh:
        fh.write(line + "\n")


def stop_requested():
    return (OUT / "STOP").exists()


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]


def rs(*parts):
    return H.seed("m841", *parts) % 100000


# =============================================================================== habit shares
def shares(X):
    """per-row habit shares: (even, mult5, mult10, mult20) as fractions and the count above 1312."""
    X = np.atleast_2d(np.asarray(X, np.int64))
    return (np.stack([(X % 2 == 0).mean(1), (X % 5 == 0).mean(1), (X % 10 == 0).mean(1), (X % 20 == 0).mean(1)], 1),
            (X > KEYLEN).sum(1))


def target_shares(t):
    s, c = shares(H.targets()[t])
    return s[0], int(c[0])


def count_window(c):
    return max(1, int(round(0.2 * c)))


# =============================================================================== the habit layers
def draws(shape_, seed):
    """common random numbers for the layers (same draws for every parameter value)."""
    rng = np.random.default_rng(seed)
    return {"u_far": rng.random(shape_), "v_far": rng.integers(FAR_LO, FAR_HI + 1, shape_),
            "u_par": rng.random(shape_), "s_par": rng.choice(np.array([-1, 1]), shape_),
            "u_round": rng.random(shape_), "s_tie": rng.choice(np.array([-1, 1]), shape_)}


def apply_habit(X, p, U):
    """far-out, then parity, then round (see the module docstring). p: dict with q, r5, r10, f (missing = 0)."""
    Y = np.array(X, np.int64, copy=True)
    f, q, r5, r10 = (float(p.get(k, 0.0)) for k in ("f", "q", "r5", "r10"))
    if f > 0:
        m = U["u_far"] < f
        Y[m] = U["v_far"][m]
    if q > 0:
        m = (Y % 2 == 1) & (U["u_par"] < q)
        Z = Y + U["s_par"]
        Z = np.where(Z < 1, 2, Z)
        Y[m] = Z[m]
    if r10 > 0 or r5 > 0:
        m10 = U["u_round"] < r10
        m5 = (~m10) & (U["u_round"] < r10 + r5)
        d = Y % 10
        up10 = np.where(d > 5, 1, np.where(d < 5, 0, (U["s_tie"] > 0).astype(np.int64)))
        R10 = (Y // 10 + up10) * 10
        R10 = np.where(R10 < 10, 10, R10)
        d5 = Y % 5
        R5 = (Y // 5 + (d5 >= 3)) * 5
        R5 = np.where(R5 < 5, 5, R5)
        Y = np.where(m10, R10, np.where(m5, R5, Y))
    return Y


def conditioned_rows(Y, Mx):
    return Y.max(1) <= Mx


# =============================================================================== base pools
def base_path(t, kind, which):
    return BASE / f"{t}_{kind}_{which}.npy"


def base():
    BASE.mkdir(parents=True, exist_ok=True)
    for t in TARGETS:
        for kind in KINDS:
            for which, B in (("fit", N_FIT), ("null", N_POOL)):
                f = base_path(t, kind, which)
                if f.exists():
                    continue
                if stop_requested():
                    log("base: STOP file found; stopping")
                    return
                t0 = time.time()
                X = H.null_seqs(t, kind, B, rs(t, kind, which))
                np.save(f, X)
                log(f"base {t} {kind} {which}: {len(X)} sequences ({time.time() - t0:.0f}s)")


def load_base(t, kind, which):
    return np.load(base_path(t, kind, which))


# =============================================================================== fit
def objective(X, U, p, s_t, c_t, Mx):
    Y = apply_habit(X, p, U)
    keep = conditioned_rows(Y, Mx)
    Y = Y[keep]
    if len(Y) < 200:
        return np.inf, None
    S, C = shares(Y)
    mu = S.mean(0)
    Sig = np.cov(S, rowvar=False) + 1e-10 * np.eye(4)
    dlt = s_t - mu
    sign, logdet = np.linalg.slogdet(Sig)
    w = count_window(c_t)
    pc = max(float(np.mean(np.abs(C - c_t) <= w)), 0.5 / len(C))
    D = float(dlt @ np.linalg.solve(Sig, dlt) + logdet - 2 * np.log(pc))
    return D, {"mu": mu.tolist(), "count_mean": float(C.mean()), "count_median": float(np.median(C)),
               "p_count_window": pc, "accept": float(keep.mean()),
               "z": (dlt / np.sqrt(np.diag(Sig))).tolist()}


def fit_one(X, U, names, s_t, c_t, Mx):
    p = {k: 0.0 for k in PARAMS}
    best, info = objective(X, U, p, s_t, c_t, Mx)
    if not names:
        return p, best, info
    width = {k: BOUNDS[k][1] - BOUNDS[k][0] for k in names}
    for rnd in range(6):
        changed = False
        for k in names:
            lo, hi = BOUNDS[k]
            c0 = p[k]
            a, b = (lo, hi) if rnd == 0 else (max(lo, c0 - width[k]), min(hi, c0 + width[k]))
            grid = np.linspace(a, b, 25 if rnd == 0 else 17)
            for v in grid:
                pp = dict(p, **{k: float(v)})
                D, inf = objective(X, U, pp, s_t, c_t, Mx)
                if D < best - 1e-9:
                    best, info, p, changed = D, inf, pp, True
            width[k] = (grid[1] - grid[0]) * 2
        if not changed and rnd > 0:
            break
    return p, best, info


def fit():
    out = {"rule": "habit parameters fitted to the target's habit shares only (even, multiples of 5, 10, 20; count "
                   "above 1312), never to Hammer's test statistics; D = simulated -2 log likelihood; AIC = D + 2k "
                   "summed over the two base kinds; best-fitting model = smallest AIC",
           "targets": {}}
    for t in TARGETS:
        s_t, c_t = target_shares(t)
        _, Mx = H.shape(t)
        rec = {"target_shares": s_t.tolist() + [c_t], "count_window": count_window(c_t), "models": {}}
        for kind in KINDS:
            X = load_base(t, kind, "fit")
            U = draws(X.shape, rs(t, kind, "fit_draws"))
            D0, inf0 = objective(X, U, {}, s_t, c_t, Mx)
            rec.setdefault("base", {})[kind] = {"D": D0, **inf0}
            for m, names in MODELS.items():
                t0 = time.time()
                p, D, inf = fit_one(X, U, names, s_t, c_t, Mx)
                rec["models"].setdefault(m, {"k": len(names), "kinds": {}})["kinds"][kind] = {
                    "params": {k: p[k] for k in names}, "D": D, **inf}
                log(f"fit {t} {kind} {m}: {', '.join(f'{k}={p[k]:.3f}' for k in names)} D={D:.2f} "
                    f"({time.time() - t0:.0f}s)")
        rec["base_AIC"] = sum(rec["base"][k]["D"] for k in KINDS)
        for m, r in rec["models"].items():
            r["AIC"] = sum(r["kinds"][k]["D"] for k in KINDS) + 2 * r["k"] * len(KINDS)
        rec["best_model"] = min(rec["models"], key=lambda m: rec["models"][m]["AIC"])
        out["targets"][t] = rec
        log(f"fit {t}: best {rec['best_model']} (AIC {rec['models'][rec['best_model']]['AIC']:.1f}; "
            f"no habit {rec['base_AIC']:.1f})")
    (OUT / "fits.json").write_text(json.dumps(out, indent=1))
    return out


# =============================================================================== habit-null sequences and stats
def stats_of(X, n):
    X = np.ascontiguousarray(X, np.int64)
    F = np.array([M.features(x, M.ENG_HAMMER) for x in X])
    calls = M.calls_for(n)
    Hc = np.array([calls.counts(x, f) for x, f in zip(X, F)], np.int64)
    return F, Hc


def habit_null(t, model, fits):
    """N_PER_KIND range-conditioned habit sequences per base kind for target t under model (fitted parameters)."""
    _, Mx = H.shape(t)
    Xs, kinds = [], []
    for kind in KINDS:
        X = load_base(t, kind, "null")
        U = draws(X.shape, rs(t, kind, "null_draws"))
        p = fits["targets"][t]["models"][model]["kinds"][kind]["params"]
        Y = apply_habit(X, p, U)
        Y = Y[conditioned_rows(Y, Mx)]
        if len(Y) < N_PER_KIND:
            raise RuntimeError(f"{t} {model} {kind}: only {len(Y)} sequences after range conditioning")
        Xs.append(Y[:N_PER_KIND])
        kinds += [kind] * N_PER_KIND
    return np.concatenate(Xs), np.array(kinds)


def sims():
    SIMS.mkdir(parents=True, exist_ok=True)
    fits = json.loads((OUT / "fits.json").read_text())
    for t in TARGETS:
        n, _ = H.shape(t)
        for model in MODELS:
            f = SIMS / f"{t}_{model}.npz"
            if f.exists():
                continue
            if stop_requested():
                log("sims: STOP file found; stopping")
                return
            t0 = time.time()
            X, kinds = habit_null(t, model, fits)
            F, Hc = stats_of(X, n)
            S, C = shares(X)
            np.savez_compressed(f, F=F, H=Hc, kinds=kinds, S=S, C=C, max=X.max(1))
            log(f"sims {t} {model}: {len(X)} sequences ({time.time() - t0:.0f}s)")


# =============================================================================== calibration
def frozen38():
    return json.loads((H38 / "frozen.json").read_text())


def lda38(t):
    fz = frozen38()
    p = H38 / f"lda_{t}.npz"
    assert sha(p) == fz["lda_files"][t], f"M8.38 discriminant for {t} changed since its freeze"
    return dict(np.load(p))


def ctrl38(t):
    """M8.38's planted genuine encodings for target t (evaluation part of the M3 controls; fitted genuine)."""
    fz = frozen38()
    p = H38 / "sims" / f"{t}.npz"
    assert sha(p) == fz["sims_files"][t], f"M8.38 sims for {t} changed since its freeze"
    d = dict(np.load(p, allow_pickle=False))
    return {"ctrl_F": d["ctrl_F"][H.N_TRAIN:], "ctrl_H": d["ctrl_H"][H.N_TRAIN:], "ctrl_lab": d["ctrl_lab"][H.N_TRAIN:],
            "gpost_F": d["gpost_F"], "gpost_H": d["gpost_H"], "gpost_lab": d["gpost_lab"]}


TESTS = H.SIGNATURES + H.HAMMER_READ


def test_scores(F, Hc, L):
    """(rows x 12) scores: the 8 discriminant scores (M8.38's LDA, unchanged) and Hammer's 4 counts."""
    G = H.transform(F)
    cols = [H.lda_score(G[:, L[f"{s}_cols"]], L[f"{s}_mu"], L[f"{s}_sd"], L[f"{s}_w"]) for s in H.SIGNATURES]
    return np.column_stack(cols + [Hc[:, j].astype(float) for j in range(len(H.HAMMER_READ))])


def called(Sc, thr):
    """(rows x 12) bool: discriminants call when score > thr, counts when count >= thr."""
    out = np.zeros(Sc.shape, bool)
    for j, s in enumerate(TESTS):
        out[:, j] = Sc[:, j] >= thr[s] if s in H.HAMMER_READ else Sc[:, j] > thr[s]
    return out


def calib():
    fz38 = frozen38()
    fits = json.loads((OUT / "fits.json").read_text())
    a_fw = ALPHA / H.N_TESTS
    out = {"alpha": ALPHA, "alpha_per_test": a_fw, "targets": {}}
    for t in TARGETS:
        L = lda38(t)
        C = ctrl38(t)
        Sc_c = test_scores(C["ctrl_F"], C["ctrl_H"], L)
        Sc_g = test_scores(C["gpost_F"], C["gpost_H"], L)
        thr38 = {s: fz38["targets"][t]["signatures"][s]["thr_familywise"] for s in TESTS}
        rec = {"best_model": fits["targets"][t]["best_model"], "models": {}}
        for model in MODELS:
            d = dict(np.load(SIMS / f"{t}_{model}.npz", allow_pickle=False))
            Sc = test_scores(d["F"], d["H"], L)
            c38 = called(Sc, thr38)
            r = {"call_rate_frozen38": {s: float(c38[:, j].mean()) for j, s in enumerate(TESTS)},
                 "call_rate_frozen38_any": float(c38.any(1).mean()),
                 "call_rate_frozen38_by_kind": {k: {s: float(c38[d["kinds"] == k, j].mean())
                                                    for j, s in enumerate(TESTS)} | {
                     "any": float(c38[d["kinds"] == k].any(1).mean())} for k in KINDS},
                 "habit_shares_mean": d["S"].mean(0).tolist() + [float(d["C"].mean())]}
            thr = {}
            for j, s in enumerate(TESTS):
                thr[s] = int(H.count_thr(Sc[:, j], a_fw)) if s in H.HAMMER_READ else H.upper_thr(Sc[:, j], a_fw)
            cn = called(Sc, thr)
            cc = called(Sc_c, thr)
            cg = called(Sc_g, thr)
            r["thr_familywise"] = thr
            r["null_rate_any"] = float(cn.any(1).mean())
            r["power_M3"] = {s: float(cc[:, j].mean()) for j, s in enumerate(TESTS)}
            r["power_gpost"] = {s: float(cg[:, j].mean()) for j, s in enumerate(TESTS)}
            r["power_M3_any"] = float(cc.any(1).mean())
            r["power_gpost_any"] = float(cg.any(1).mean())
            r["power_M3_any_by_cell"] = {c: float(cc[C["ctrl_lab"] == c].any(1).mean()) for c in np.unique(C["ctrl_lab"])}
            r["power_gpost_any_by_model"] = {g: float(cg[C["gpost_lab"] == g].any(1).mean()) for g in H.GEN}
            r["band_power"] = min(r["power_M3_any"], r["power_gpost_any"])
            r["band_if_not_called"] = H.band(r["band_power"])
            rec["models"][model] = r
            log(f"calib {t} {model}: frozen-test any-call rate {r['call_rate_frozen38_any']:.3f} "
                f"(modulo {r['call_rate_frozen38']['modulo']:.3f}); new-threshold power M3 {r['power_M3_any']:.2f} "
                f"gpost {r['power_gpost_any']:.2f}")
        rec["frozen38_power"] = {"M3": fz38["targets"][t]["any_signature"]["power_M3"],
                                 "gpost": fz38["targets"][t]["any_signature"]["power_gpost"]}
        out["targets"][t] = rec
    (OUT / "calib.json").write_text(json.dumps(out, indent=1))
    return out


# =============================================================================== the habit's source
def doi_letters():
    d = json.loads((ROOT / "data/derived/doi_beale.json").read_text())
    return np.array([ord(e["letter"]) - 97 for e in d["words"]], np.int64)


def plain_doi_encoder(n, B, seed):
    """a genuine DoI word-count encoder with no number habit: English letters (period corpus), each encoded by a
    uniformly chosen DoI word (Beale's numbering, 1..1312) with that initial; letters with no such word take the
    nearest letter that has one (as M8.38's table encoder); 1% off-by-one slips."""
    from beale import m3_models as M3
    init = doi_letters()
    pos = [np.nonzero(init == c)[0] + 1 for c in range(26)]
    for c in range(26):
        if len(pos[c]) == 0:
            pos[c] = pos[next(c2 for c2 in sorted(range(26), key=lambda c2: abs(c2 - c)) if len(pos[c2]))]
    rng = np.random.default_rng(seed)
    Lt = np.asarray(M3.LETTERS, np.int64)
    out = np.empty((B, n), np.int64)
    for b in range(B):
        s0 = int(rng.integers(0, len(Lt) - n - 1))
        for i, ch in enumerate(Lt[s0:s0 + n]):
            P = pos[int(ch)]
            out[b, i] = P[rng.integers(0, len(P))]
    flip = rng.random(out.shape) < H.ERR
    out[flip] = np.clip(out[flip] + rng.choice([-1, 1], int(flip.sum())), 1, KEYLEN)
    return out


def dist(S, C):
    q = lambda v: [float(np.quantile(v, 0.05)), float(np.median(v)), float(np.quantile(v, 0.95))]  # noqa: E731
    return {SHARE_NAMES[i]: q(S[:, i]) for i in range(4)} | {"count_gt1312": q(C)}


def source():
    T = H.targets()
    res = {}
    # B2 (genuine, DoI by word count, Beale's numbering) and B3, for reference
    for t in ("B2", "B3"):
        s, c = shares(T[t])
        res[t] = {"shares": s[0].tolist() + [int(c[0])], "n": int(len(T[t])),
                  "distinct_even_share": float(np.mean([v % 2 == 0 for v in set(T[t].tolist())]))}
    # B2's numbers that are printed marker words (multiples of 10 up to 810)
    b2 = T["B2"]
    res["B2"]["marker_share"] = float(np.mean((b2 % 10 == 0) & (b2 <= 810)))
    # the DoI's numbering: shares among positions per initial, and weighted by English letter frequencies
    init = doi_letters()
    pos = np.arange(1, len(init) + 1)
    per = {}
    for c in range(26):
        P = pos[init == c]
        if len(P):
            per[chr(97 + c)] = {"words": int(len(P)), "even": float((P % 2 == 0).mean()),
                                "mult5": float((P % 5 == 0).mean()), "mult10": float((P % 10 == 0).mean()),
                                "mult20": float((P % 20 == 0).mean())}
    from beale.b2_plaintext import LETTERS as B2L
    b2freq = np.array([sum(1 for ch in B2L if ch == chr(97 + c)) for c in range(26)], float)
    b2freq /= b2freq.sum()
    wexp = {}
    for nm, fr in (("Hammer_English", M.ENG_HAMMER), ("B2_plaintext", b2freq)):
        e = {k: 0.0 for k in ("even", "mult5", "mult10", "mult20")}
        tot = 0.0
        for ch, r in per.items():
            w = fr[ord(ch) - 97]
            tot += w
            for k in e:
                e[k] += w * r[k]
        wexp[nm] = {k: v / tot for k, v in e.items()}
    res["doi_numbering"] = {"n_words": int(len(init)), "all_positions": {"even": float((pos % 2 == 0).mean()),
                                                                        "mult5": float((pos % 5 == 0).mean()),
                                                                        "mult10": float((pos % 10 == 0).mean()),
                                                                        "mult20": float((pos % 20 == 0).mean())},
                            "per_initial": per, "uniform_choice_expected": wexp,
                            "common_initials": sorted(per, key=lambda ch: -per[ch]["words"])[:10]}
    # M8.38's planted genuine encodings, regenerated exactly (same seeds), by key and encoder, at B1's and part 2's shape
    for t in ("B1", "B1p2"):
        n, Lk = H.shape(t)
        X, lab = H.controls(t, H.N_TRAIN + H.N_EVAL_CTRL, H.seed(t, "ctrl"))
        d38 = np.load(H38 / "sims" / f"{t}.npz", allow_pickle=False)
        same = bool(np.allclose(np.array([M.features(x, M.ENG_HAMMER) for x in X[:5]]), d38["ctrl_F"][:5]) and
                    np.array_equal(lab, d38["ctrl_lab"]) and np.array_equal(X.max(1), d38["ctrl_max"]))
        assert same, f"regenerated M8.38 controls for {t} differ from its frozen simulation file"
        S, C = shares(X)
        res[f"M3_controls_{t}"] = {c: dist(S[lab == c], C[lab == c]) for c in np.unique(lab)}
        res[f"M3_controls_{t}"]["_n_per_cell"] = int((lab == lab[0]).sum())
        P = plain_doi_encoder(n, 2000, rs(t, "plain_doi"))
        S2, C2 = shares(P)
        res[f"plain_doi_{t}"] = dist(S2, C2)
        np.savez_compressed(OUT / f"source_{t}.npz", ctrl_S=S, ctrl_C=C, ctrl_lab=lab, plain_S=S2, plain_C=C2)
        log(f"source {t}: M3 controls {len(X)}, plain DoI encodings {len(P)}")
    (OUT / "source.json").write_text(json.dumps(res, indent=1))
    return res


# =============================================================================== freeze
def freeze():
    fits = json.loads((OUT / "fits.json").read_text())
    cal = json.loads((OUT / "calib.json").read_text())
    fz = {"frozen_at": datetime.now().isoformat(timespec="seconds"),
          "rule": "Fits, thresholds and power below were computed from the targets' habit shares, M8.38's frozen "
                  "discriminants and its planted genuine encodings only; no test statistic, null rank or call of B1, "
                  "B1 part 2 or B1[207:] against a habit null had been computed.",
          "alpha": ALPHA, "alpha_per_test": ALPHA / H.N_TESTS, "n_tests_per_target": H.N_TESTS,
          "layers": {"order": "far-out, parity, round", "parity": "odd x -> x - 1 or x + 1 (equally likely; 1 -> 2) "
                     "with probability q", "round": "x -> nearest multiple of 10 with probability r10, else nearest "
                     "multiple of 5 with probability r5 (ties random; 0 -> 10 or 5)",
                     "far_out": f"x -> uniform on {FAR_LO}..{FAR_HI} with probability f",
                     "conditioning": "rows whose largest number exceeds the target's are dropped (as M8.38)"},
          "models": MODELS, "fit_rule": fits["rule"],
          "decision": "B1 is 'called' against a habit null when any of M8.38's 12 tests (discriminants unchanged) "
                      "exceeds its family-wise threshold (alpha 0.01/12 per test) set on that habit null. Decision "
                      "rule (brief): if B1 is not called against the best-fitting habit null, the modulo call is "
                      "explained by those habits, band by power (the weaker of the M3 and fitted-genuine "
                      "any-test power at those thresholds); if it is still called, the modulo excess is not "
                      "explained by these habits, and whether genuine DoI encodings share B1's habit shares decides "
                      "what it means. The same rule is applied to B1 part 2 and B1[207:]. Results against all seven "
                      "habit nulls are reported; where the AIC-best model and the fullest model (parity + round + "
                      "far-out) disagree, both are stated and the decision follows the AIC-best.",
          "targets": {}, "sims_files": {p.name: sha(p) for p in sorted(SIMS.glob("*.npz"))},
          "m838_frozen": sha(H38 / "frozen.json")}
    for t in TARGETS:
        ft = fits["targets"][t]
        ct = cal["targets"][t]
        fz["targets"][t] = {
            "target_habit_shares": ft["target_shares"], "best_model": ft["best_model"],
            "fits": {m: {"params": {k: r["kinds"][k]["params"] for k in KINDS}, "AIC": r["AIC"]}
                     for m, r in ft["models"].items()} | {"none": {"AIC": ft["base_AIC"]}},
            "models": {m: {"thr_familywise": r["thr_familywise"], "power_M3_any": r["power_M3_any"],
                           "power_gpost_any": r["power_gpost_any"], "band_power": r["band_power"],
                           "band_if_not_called": r["band_if_not_called"], "null_rate_any": r["null_rate_any"],
                           "call_rate_frozen38_any": r["call_rate_frozen38_any"],
                           "call_rate_frozen38": r["call_rate_frozen38"]}
                       for m, r in ct["models"].items()}}
    (OUT / "frozen.json").write_text(json.dumps(fz, indent=1))
    log("freeze: frozen.json written")
    return fz


# =============================================================================== the real pass
def score():
    fz = json.loads((OUT / "frozen.json").read_text())
    T = H.targets()
    real = {"scored_at": datetime.now().isoformat(timespec="seconds"), "targets": {}}
    for t in TARGETS:
        x = T[t]
        L = lda38(t)
        f = M.features(x, M.ENG_HAMMER)
        hc = np.array(M.calls_for(len(x)).counts(x, f), np.int64)
        sc = test_scores(f[None, :], hc[None, :], L)[0]
        rec = {"scores": {s: float(v) for s, v in zip(TESTS, sc)}, "models": {}}
        for model in MODELS:
            d = dict(np.load(SIMS / f"{t}_{model}.npz", allow_pickle=False))
            Sn = test_scores(d["F"], d["H"], L)
            thr = fz["targets"][t]["models"][model]["thr_familywise"]
            c = called(sc[None, :], thr)[0]
            rec["models"][model] = {
                "called_by": [s for s, v in zip(TESTS, c) if v],
                "p_vs_habit_null": {s: float((np.sum(Sn[:, j] >= sc[j]) + 1) / (len(Sn) + 1))
                                    for j, s in enumerate(TESTS)},
                "thr": thr}
        bm = fz["targets"][t]["best_model"]
        cb = rec["models"][bm]["called_by"]
        bp = fz["targets"][t]["models"][bm]["band_power"]
        rec["best_model"] = bm
        rec["decision"] = (f"called against the best-fitting habit null ({bm}) by {', '.join(cb)}: not explained by "
                           f"these habits") if cb else \
            (f"not called against the best-fitting habit null ({bm}): the calls are explained by these habits; "
             f"band {H.band(bp)} (power {bp:.2f})")
        real["targets"][t] = rec
        log(f"score {t}: best {bm}; called by {cb}")
    # B1's habit shares among genuine DoI encodings and the plain DoI encoder (descriptive)
    for t in ("B1", "B1p2"):
        d = dict(np.load(OUT / f"source_{t}.npz", allow_pickle=False))
        s_t, c_t = target_shares(t)
        pc = {}
        for c in np.unique(d["ctrl_lab"]):
            S = d["ctrl_S"][d["ctrl_lab"] == c]
            pc[c] = {SHARE_NAMES[i]: float((S[:, i] >= s_t[i]).mean()) for i in range(4)}
        pc["plain_doi"] = {SHARE_NAMES[i]: float((d["plain_S"][:, i] >= s_t[i]).mean()) for i in range(4)}
        real.setdefault("source_upper_tail", {})[t] = pc
    (OUT / "real.json").write_text(json.dumps(real, indent=1))
    return real


def main(cmd):
    if cmd == "base":
        base()
    elif cmd == "fit":
        fit()
    elif cmd == "sims":
        sims()
    elif cmd == "calib":
        calib()
    elif cmd == "source":
        source()
    elif cmd == "freeze":
        freeze()
    elif cmd == "score":
        score()
    elif cmd == "report":
        from beale import m841_report
        m841_report.report()
    elif cmd == "all_pre":
        base()
        fit()
        sims()
        calib()
        source()
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
