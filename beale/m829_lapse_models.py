"""M8.29 / H188: can a lapse-mode (persistence) walk produce B1 part 1's 17-letter run without a deliberate alphabet?

Letter-level simulators (numba) for three families, with out-of-range numbers breaking runs at B1 part 1's rate:

  F1  the project walk (b1_fabrication_model.simulate): next letter w.p. a, same letter w.p. s, else a random initial.
  F2  holarchic's lapse model as published (generate_alphabet_plaintext): alphabet mode entered w.p. 0.3*alpha,
      stayed in w.p. alpha, uniform random letters over the 23 initials a..w of holarchic's Declaration word list.
      alpha in {0.3, 0.5, 0.7, 0.9}. (A finer alpha grid is reported for information only.)
  F3  generalized persistence: repeat the last letter w.p. s; otherwise, in alphabet mode stay w.p. t (next letter),
      in random mode enter w.p. e (next letter); else a random initial (DoI initial distribution).
      F3 contains F1 (t = e = a / (1 - s)). Stand-in for Hsieh's model (his code is not downloaded, not reproduced).

Statistics (b1_structure.runs definition): runs >= 6, letters in runs, longest run, next-letter rate, same-letter rate;
plus the flag "a run >= 17 letters with >= 15 distinct letters".
Joint predictive p: Monte Carlo p of the Mahalanobis distance of the observed 5-vector in the simulated 5-vector
cloud of one grid point (20,000 simulations; ridge 1e-3 on the standardized covariance).

Sub-commands (the real B1 is touched only by `score`, which refuses to run before the freeze commit):

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m829_lapse_models build     # simulate every grid point -> refs
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m829_lapse_models check      # code controls
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m829_lapse_models controls   # planted controls A, B and null sizes
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m829_lapse_models freeze     # write frozen.json + pre-registration report
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m829_lapse_models score      # real B1[:206] and B1[:207]
"""
import hashlib
import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from numba import njit, prange

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import b1_fabrication_model as FM  # noqa: E402
from beale.b1_structure import runs as py_runs  # noqa: E402

OUT = ROOT / "data/derived/lapse_models"
OUT.mkdir(parents=True, exist_ok=True)
LOG = OUT / "run.log"

# ---------------------------------------------------------------------------------------------- design (frozen)
NSIM = 20000
SEED = 829
RIDGE = 1e-3
ALPHA_FW = 0.01          # consistency threshold on the joint p
ACCEPT_FIT_P = 0.05      # ABC acceptance on the fit statistics (F3a, F3b)
NCTRL = 2000             # pseudo-B1s per control
LENGTHS = (206, 207)     # B1[:206] primary, B1[:207] boundary check
STAT_NAMES = ["runs_ge6", "letters_in_runs", "longest_run", "next_letter", "same_letter"]
FIT_A = [3, 4]           # F3a: fit on the two non-run statistics
FIT_B = [3, 4, 0, 1]     # F3b: fit on next, same, runs >= 6, letters in runs (longest run held out)

F1_GRID = [(round(a, 4), round(s, 4), 0.0) for a in np.arange(0.05, 0.3251, 0.025) for s in np.arange(0.0, 0.1801, 0.02)]
F2_GRID = [(0.3, 0.0, 0.0), (0.5, 0.0, 0.0), (0.7, 0.0, 0.0), (0.9, 0.0, 0.0)]
F2S_GRID = [(al, sm, 0.0) for al in (0.3, 0.5, 0.7, 0.9) for sm in (0.0, 0.04, 0.08, 0.12, 0.16, 0.2)]
F2FINE_GRID = [(round(x, 2), 0.0, 0.0) for x in np.arange(0.05, 0.951, 0.05)]
E_GRID = [0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.1, 0.15, 0.2, 0.3]
T_GRID = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.93, 0.96]
S_GRID = [0.0, 0.04, 0.08, 0.12, 0.16, 0.2]
F3_GRID = [(e, t, s) for e in E_GRID for t in T_GRID for s in S_GRID]
FAMILIES = {  # name: (model id, grid, first gidx)
    "F1": (1, F1_GRID, 0),
    "F2": (2, F2_GRID, 1000),
    "F2fine": (2, F2FINE_GRID, 1100),
    "F2s": (4, F2S_GRID, 1500),
    "F3": (3, F3_GRID, 2000),
}
R_OOR = {n: sum(x > 1312 for x in FM.B1[:n]) / n for n in LENGTHS}

# letters: 0..25; the project walk and F3 draw random initials from the DoI initial distribution (25 letters a..y)
INIT_LET = np.array([ord(c) - 97 for c in FM.LET], np.int64)
INIT_CDF = np.cumsum(FM.PINIT)
INIT_CDF[-1] = 1.0
HAS = np.zeros(27, np.bool_)
for _c in FM.POS:
    HAS[ord(_c) - 97] = True
AVAIL_HOL = np.arange(0, 23, dtype=np.int64)  # holarchic's word list has initials a..w only (checked on the file text)
Q_B2 = 0.6  # the project's fitted share of numbers taken from B2's own homophones (b1_fabrication_model); common to all families
_off, _flat = [0], []
for _i in range(26):
    _l = chr(97 + _i)
    for _n in FM.B2H.get(_l, []):
        _flat.append(ord(FM.L[_n]) - 97 if (_n in FM.L and FM.L[_n].isalpha()) else -1)
    _off.append(len(_flat))
B2_OFF = np.array(_off, np.int64)       # B2_OFF[l]..B2_OFF[l+1]: decoded letters of the numbers B2 used for plaintext letter l
B2_DEC = np.array(_flat, np.int64)      # (a B2 number whose Beale-numbering initial differs from l is a slip in B2 itself)
PLANT = np.array([0, 1, 2, 3, 4, 5, 6, 7, 8, 8, 9, 10, 11, 12, 12, 13, 14], np.int64)  # abcdefghiijklmmno


def log(msg):
    line = f"{datetime.now().strftime('%H:%M:%S')} {msg}"
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")


# ---------------------------------------------------------------------------------------------- numba kernels
@njit(cache=True)
def _u(st):
    st[0] = st[0] + np.uint64(0x9E3779B97F4A7C15)
    z = st[0]
    z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
    z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
    z = z ^ (z >> np.uint64(31))
    return (z >> np.uint64(11)) * 1.1102230246251565e-16


@njit(cache=True)
def _seed(seed, g, k):
    return (np.uint64(seed) * np.uint64(0x9E3779B97F4A7C15) + np.uint64(g) * np.uint64(0xD1B54A32D192ED03)
            + np.uint64(k) * np.uint64(0x8CB92BA72F3D8DD7) + np.uint64(12345))


@njit(cache=True)
def _init(st, letters, cdf):
    u = _u(st)
    k = 0
    while k < letters.shape[0] - 1 and u > cdf[k]:
        k += 1
    return letters[k]


@njit(cache=True)
def gen_walk(model, p0, p1, p2, n, st, letters, cdf, avail2, has, out):
    if model == 1:
        cur = _init(st, letters, cdf)
        for i in range(n):
            u = _u(st)
            if u < p0:
                if cur + 1 < 26 and has[cur + 1]:
                    cur = cur + 1
                else:
                    cur = _init(st, letters, cdf)
            elif u < p0 + p1:
                pass
            else:
                cur = _init(st, letters, cdf)
            out[i] = cur
    elif model == 3:
        cur = _init(st, letters, cdf)
        mode = 0
        for i in range(n):
            if _u(st) < p2:
                pass
            elif mode == 1:
                if _u(st) < p1 and cur + 1 < 26 and has[cur + 1]:
                    cur = cur + 1
                else:
                    mode = 0
                    cur = _init(st, letters, cdf)
            else:
                if _u(st) < p0 and cur + 1 < 26 and has[cur + 1]:
                    cur = cur + 1
                    mode = 1
                else:
                    cur = _init(st, letters, cdf)
            out[i] = cur
    else:  # model 2: holarchic generate_alphabet_plaintext; model 4: the same plus the project's same-letter step (w.p. p1)
        na = avail2.shape[0]
        in_alpha = False
        cursor = 0
        for i in range(n):
            if model == 4 and i > 0 and _u(st) < p1:
                out[i] = out[i - 1]
                continue
            if in_alpha:
                if _u(st) < p0:
                    out[i] = avail2[cursor % na]
                    cursor += 1
                else:
                    in_alpha = False
                    out[i] = avail2[int(_u(st) * na)]
            else:
                if _u(st) < p0 * 0.3:
                    in_alpha = True
                    cursor = int(_u(st) * na)
                    out[i] = avail2[cursor % na]
                    cursor += 1
                else:
                    out[i] = avail2[int(_u(st) * na)]


@njit(cache=True)
def apply_layer(out, n, r, q, st, lo, hi, b2_off, b2_dec):
    """Number layer as in b1_fabrication_model.simulate: w.p. r an out-of-range number (breaks runs);
    else w.p. q one of B2's own homophones for the letter (whose decoded initial can differ from it)."""
    for i in range(n):
        u = _u(st)
        v = _u(st)
        w = _u(st)
        if i >= lo and i < hi:
            continue
        if u < r:
            out[i] = -1
        else:
            c = out[i]
            cnt = b2_off[c + 1] - b2_off[c]
            if cnt > 0 and v < q:
                out[i] = b2_dec[b2_off[c] + int(w * cnt)]


@njit(cache=True)
def stats6(t, n):
    nr = 0
    letters = 0
    longest = 0
    flag = 0.0
    i = 0
    while i < n:
        j = i
        while j + 1 < n and t[j] >= 0 and t[j + 1] >= 0 and t[j + 1] >= t[j]:
            j += 1
        ln = j - i + 1
        if ln >= 6:
            nr += 1
            letters += ln
            if ln > longest:
                longest = ln
            if ln >= 17:
                mask = np.int64(0)
                for k in range(i, j + 1):
                    mask = mask | (np.int64(1) << np.int64(t[k]))
                cnt = 0
                for b in range(26):
                    if (mask >> b) & 1:
                        cnt += 1
                if cnt >= 15:
                    flag = 1.0
        i = j + 1
    pairs = 0
    nx = 0
    sm = 0
    for i in range(n - 1):
        if t[i] >= 0 and t[i + 1] >= 0:
            pairs += 1
            d = np.int64(t[i + 1]) - np.int64(t[i])
            if d == 1:
                nx += 1
            elif d == 0:
                sm += 1
    if pairs == 0:
        pairs = 1
    return nr, letters, longest, nx / pairs, sm / pairs, flag


@njit(parallel=True, cache=True)
def _sim_point(model, p0, p1, p2, n, r, q, nsim, seed, gidx, plant, letters, cdf, avail2, has, plant_pat, b2_off, b2_dec):
    res = np.empty((nsim, 6))
    for k in prange(nsim):
        st = np.empty(1, np.uint64)
        st[0] = _seed(seed, gidx, k)
        out = np.empty(n, np.int8)
        gen_walk(model, p0, p1, p2, n, st, letters, cdf, avail2, has, out)
        lo = -1
        hi = -1
        if plant:
            lo = int(_u(st) * (n - 17 + 1))
            off = int(_u(st) * 11)
            for q in range(17):
                out[lo + q] = plant_pat[q] + off
            hi = lo + 17
        apply_layer(out, n, r, q, st, lo, hi, b2_off, b2_dec)
        a, b, c, d, e, f = stats6(out, n)
        res[k, 0] = a
        res[k, 1] = b
        res[k, 2] = c
        res[k, 3] = d
        res[k, 4] = e
        res[k, 5] = f
    return res


def sim_point(model, params, n, r, nsim, gidx, plant=False, avail2=None, letters=None, cdf=None, q=None):
    q = Q_B2 if q is None else q
    avail2 = AVAIL_HOL if avail2 is None else avail2
    letters = INIT_LET if letters is None else letters
    cdf = INIT_CDF if cdf is None else cdf
    return _sim_point(model, float(params[0]), float(params[1]), float(params[2]), n, float(r), float(q), nsim, SEED, gidx,
                      plant, letters, cdf, avail2, HAS, PLANT, B2_OFF, B2_DEC)


def letters_to_arr(text):
    return np.array([ord(c) - 97 if c.isalpha() else -1 for c in text], np.int8)


def stats_of_numbers(c):
    t = letters_to_arr("".join(FM.L.get(x, "?") for x in c))
    return np.array(stats6(t, len(t)), float)


# ---------------------------------------------------------------------------------------------- reference clouds
def build_ref(X):
    """Mahalanobis reference of one simulated cloud X (N, k): mean, sd, inverse (ridged), sorted squared distances."""
    mu = X.mean(0)
    sd = np.maximum(X.std(0), 1e-3)
    Z = (X - mu) / sd
    C = np.cov(Z.T) + RIDGE * np.eye(X.shape[1])
    Minv = np.linalg.inv(C)
    d = np.einsum("ij,jk,ik->i", Z, Minv, Z)
    return mu, sd, Minv, np.sort(d.astype(np.float32))


def family_refs(fam, n, resume=True):
    path = OUT / f"refs_{fam}_{n}.npz"
    if resume and path.exists():
        return dict(np.load(path))
    model, grid, g0 = FAMILIES[fam]
    G = len(grid)
    sets = {"full": list(range(5))}
    if fam == "F3":
        sets["fitA"] = FIT_A
        sets["fitB"] = FIT_B
    refs = {"params": np.array(grid, float)}
    for nm, cols in sets.items():
        k = len(cols)
        refs[f"{nm}_mu"] = np.empty((G, k))
        refs[f"{nm}_sd"] = np.empty((G, k))
        refs[f"{nm}_Minv"] = np.empty((G, k, k))
        refs[f"{nm}_ds"] = np.empty((G, NSIM), np.float32)
    refs["tail17"] = np.empty(G)
    refs["tailflag"] = np.empty(G)
    t0 = time.time()
    for g, p in enumerate(grid):
        X = sim_point(model, p, n, R_OOR[n], NSIM, g0 + g)
        refs["tail17"][g] = float((X[:, 2] >= 17).mean())
        refs["tailflag"][g] = float(X[:, 5].mean())
        for nm, cols in sets.items():
            mu, sd, Minv, ds = build_ref(X[:, cols])
            refs[f"{nm}_mu"][g], refs[f"{nm}_sd"][g], refs[f"{nm}_Minv"][g], refs[f"{nm}_ds"][g] = mu, sd, Minv, ds
        if g % 100 == 0:
            log(f"  refs {fam} n={n}: {g + 1}/{G} ({time.time() - t0:.0f}s)")
    np.savez(path, **refs)
    return refs


def pvals(refs, name, cols, X):
    """(R, G) Monte Carlo p of the Mahalanobis distance of each row of X (R, 5) against each grid point's cloud."""
    mu, sd, Minv, ds = refs[f"{name}_mu"], refs[f"{name}_sd"], refs[f"{name}_Minv"], refs[f"{name}_ds"]
    G, N = ds.shape
    out = np.empty((X.shape[0], G))
    Xc = X[:, cols]
    for g in range(G):
        Z = (Xc - mu[g]) / sd[g]
        d = np.einsum("ij,jk,ik->i", Z, Minv[g], Z).astype(np.float32)
        cnt = N - np.searchsorted(ds[g], d, side="left")
        out[:, g] = (1 + cnt) / (N + 1)
    return out


def evaluate(allrefs, X):
    """Family decisions for each row of X (R, 5): best joint p and 'consistent' per family."""
    res = {}
    for fam in ("F1", "F2", "F2s", "F2fine"):
        p = pvals(allrefs[fam], "full", list(range(5)), X)
        res[fam] = {"best_p": p.max(1), "consistent": p.max(1) >= ALPHA_FW, "argbest": p.argmax(1)}
    r3 = allrefs["F3"]
    p5 = pvals(r3, "full", list(range(5)), X)
    pa = pvals(r3, "fitA", FIT_A, X)
    pb = pvals(r3, "fitB", FIT_B, X)
    res["F3c"] = {"best_p": p5.max(1), "consistent": p5.max(1) >= ALPHA_FW, "argbest": p5.argmax(1)}
    for nm, pf in (("F3a", pa), ("F3b", pb)):
        acc = pf >= ACCEPT_FIT_P
        best = np.where(acc, p5, -1.0)
        res[nm] = {"best_p": np.where(acc.any(1), best.max(1), 0.0), "consistent": (acc & (p5 >= ALPHA_FW)).any(1),
                   "argbest": best.argmax(1), "n_accepted": acc.sum(1)}
    res["_p5_F3"], res["_pfitA"], res["_pfitB"] = p5, pa, pb
    return res


def load_all(n):
    return {fam: family_refs(fam, n) for fam in FAMILIES}


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (float(c - h), float(c + h))


# ---------------------------------------------------------------------------------------------- code controls
def check_stats_equal(nt=300):
    """My numba statistics equal b1_fabrication_model.features on texts made by the project's own Python simulator."""
    rng = np.random.default_rng(7)
    bad = 0
    for _ in range(nt):
        a, s = rng.uniform(0.05, 0.35), rng.uniform(0.0, 0.2)
        c = FM.simulate(rng, 206, a, s, 0.5, R_OOR[206])
        f = FM.features(c)
        v = stats_of_numbers(c)
        d = "".join(FM.L.get(x, "?") for x in c)
        rr = py_runs(d)
        flag = float(any(len(x) >= 17 and len(set(x)) >= 15 for _, x in rr))
        ok = (v[0] == f["runs_ge6"] and v[1] == f["letters_in_runs"] and v[2] == f["longest_run"]
              and abs(v[3] - f["next_letter"]) < 1e-12 and abs(v[4] - f["same_letter"]) < 1e-12 and v[5] == flag)
        bad += not ok
    return {"texts": nt, "mismatches": int(bad)}


def check_json_table():
    """F1 at the project's fitted walk reproduces results/B1_fabrication_model.json's model means and sds."""
    js = json.loads((ROOT / "results/B1_fabrication_model.json").read_text())
    fit = js["fitted"]
    X = sim_point(1, (fit["a_next_letter"], fit["s_same_letter"], 0.0), 206, fit["r_big_number"], NSIM, 900000)
    keys = {"next_letter": 3, "same_letter": 4, "runs_ge6": 0, "letters_in_runs": 1, "longest_run": 2}
    rows, allok = {}, True
    for k, j in keys.items():
        m, sd = js["check"][k]["model_mean"], js["check"][k]["model_sd"]
        mine, mysd = float(X[:, j].mean()), float(X[:, j].std())
        tol = 4 * np.sqrt(sd ** 2 / 1000 + mysd ** 2 / NSIM)
        ok = abs(mine - m) <= tol
        allok &= bool(ok)
        rows[k] = {"json_mean": m, "json_sd": sd, "mine_mean": mine, "mine_sd": mysd, "tolerance_4se": float(tol),
                   "ok": bool(ok)}
    p17 = float((X[:, 2] >= 17).mean())
    return {"rows": rows, "P_longest_ge17": p17, "json_P_model_ge_obs_longest": js["check"]["longest_run"]["P_model_ge_obs"],
            "all_ok": bool(allok and p17 < 5e-4), "r_oor": fit["r_big_number"], "nsim": NSIM}


def check_python_walk(nsim=3000):
    """Numba F1 against the project's own Python simulator, both without the B2-homophone layer (q = 0), same r."""
    rng = np.random.default_rng(11)
    rows, allok = {}, True
    a, s = 0.15, 0.12
    py = np.array([[v for v in (lambda f: (f["runs_ge6"], f["letters_in_runs"], f["longest_run"], f["next_letter"],
                                           f["same_letter"]))(FM.features(FM.simulate(rng, 206, a, s, 0.0, R_OOR[206])))]
                   for _ in range(nsim)], float)
    X = sim_point(1, (a, s, 0.0), 206, R_OOR[206], NSIM, 900001, q=0.0)
    for j, k in enumerate(STAT_NAMES):
        m1, s1, m2, s2 = py[:, j].mean(), py[:, j].std(), X[:, j].mean(), X[:, j].std()
        tol = 4 * np.sqrt(s1 ** 2 / nsim + s2 ** 2 / NSIM)
        ok = abs(m1 - m2) <= tol
        allok &= bool(ok)
        rows[k] = {"python_mean": float(m1), "numba_mean": float(m2), "tolerance_4se": float(tol), "ok": bool(ok)}
    return {"rows": rows, "python_sims": nsim, "numba_sims": NSIM, "all_ok": bool(allok)}


def check_holarchic():
    """F2 at alpha = 0.7 and n = 520 without out-of-range numbers, against holarchic's published 'about 11%' for >= 17."""
    out = {}
    for al in (0.3, 0.5, 0.7, 0.9):
        X = sim_point(2, (al, 0, 0), 520, 0.0, NSIM, 910000 + int(al * 10), q=0.0)
        out[str(al)] = {"mean_longest_run": float(X[:, 2].mean()),
                        "P_longest_ge17": float((X[:, 2] >= 17).mean()),
                        "P_longest_ge11": float((X[:, 2] >= 11).mean()),
                        "SE_P17": float(np.sqrt((X[:, 2] >= 17).mean() * (1 - (X[:, 2] >= 17).mean()) / NSIM))}
    return out


# ---------------------------------------------------------------------------------------------- controls
CONTROLS = {  # name: (model, params, plant)
    "A_plant_in_project_walk": (1, (0.15, 0.12, 0.0), True),
    "B_lapse_0.5": (2, (0.5, 0.0, 0.0), False),
    "B_lapse_0.7": (2, (0.7, 0.0, 0.0), False),
    "B_lapse_0.9": (2, (0.9, 0.0, 0.0), False),
    "N1_project_walk": (1, (0.15, 0.12, 0.0), False),
    "N3_persistence_lapse": (3, (0.02, 0.9, 0.12), False),
}
DECISION_FAMS = ("F1", "F2", "F2s", "F3a", "F3b", "F3c")


def run_controls(allrefs, n=206):
    out = {}
    for ci, (name, (model, p, plant)) in enumerate(CONTROLS.items()):
        X = sim_point(model, p, n, R_OOR[n], NCTRL, 500000 + ci, plant=plant)[:, :5]
        ev = evaluate(allrefs, X)
        row = {}
        for fam in DECISION_FAMS + ("F2fine",):
            rej = int((~ev[fam]["consistent"]).sum())
            row[fam] = {"rejected": rej, "rate": rej / NCTRL, "wilson95": wilson(rej, NCTRL),
                        "median_best_p": float(np.median(ev[fam]["best_p"]))}
        row["stats_mean"] = [float(v) for v in X.mean(0)]
        row["P_longest_ge17"] = float((X[:, 2] >= 17).mean())
        out[name] = row
        log(f"  control {name}: " + ", ".join(f"{f} rej {row[f]['rate']:.3f}" for f in DECISION_FAMS))
    return out


# ---------------------------------------------------------------------------------------------- freeze
def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_head():
    try:
        return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    except Exception:
        return ""


def band_for(power):
    return "closed" if power >= 0.8 else ("evidence against" if power >= 0.5 else "too weak to decide")


def design_dict():
    return {
        "nsim_per_grid_point": NSIM, "seed": SEED, "ridge": RIDGE, "controls_per_scenario": NCTRL,
        "joint_p": "Monte Carlo p of the squared Mahalanobis distance of the observed (runs>=6, letters in runs, "
                   "longest run, next-letter rate, same-letter rate) in the simulated cloud of one grid point",
        "consistency_threshold_joint_p": ALPHA_FW, "abc_accept_fit_p": ACCEPT_FIT_P,
        "grid_sizes": {"F1": len(F1_GRID), "F2": len(F2_GRID), "F2s": len(F2S_GRID), "F3": len(F3_GRID),
                       "F2fine_info_only": len(F2FINE_GRID)},
        "grids": {"F1_a": sorted({g[0] for g in F1_GRID}), "F1_s": sorted({g[1] for g in F1_GRID}),
                  "F2_alpha": [g[0] for g in F2_GRID], "F2s_s": sorted({g[1] for g in F2S_GRID}), "F3_e": E_GRID, "F3_t": T_GRID, "F3_s": S_GRID},
        "lengths": list(LENGTHS), "oor_rate": {str(k): v for k, v in R_OOR.items()},
        "consistency_rule": {
            "F1": "max over 120 grid points of the joint p >= 0.01",
            "F2": "max over the 4 published alphas of the joint p >= 0.01",
            "F2s": "max over the 24 points (4 alphas x 6 same-letter rates) of the joint p >= 0.01",
            "F3c": "max over the 720 F3 grid points of the joint p >= 0.01 (fitted to all five statistics: the generous bound)",
            "F3a": "among F3 points whose fit-statistics p (next, same) >= 0.05, any with joint p >= 0.01",
            "F3b": "among F3 points whose fit-statistics p (next, same, runs >= 6, letters in runs) >= 0.05, any with joint p >= 0.01",
        },
        "band_rule_H188": "H188 claims a lapse/persistence walk reproduces the run without a deliberate alphabet. It is read from "
                          "F2s (holarchic's model plus the same-letter step it lacks) and F3a (fitted without the run). F2 as published "
                          "is reported but not used: it has no same-letter mechanism, so it is rejected on same-letter rate alone (see its "
                          "rejection rate on the run-free null N1). If both F2s and F3a are inconsistent with B1 part 1 the result is "
                          "a null for H188 and is banded by the lower of their powers to reject planted control A "
                          "(>= 0.8 closed, 0.5-0.8 evidence against, < 0.5 too weak to decide). If either is consistent, "
                          "H188 is not closed for that family. F1, F2, F3b and F3c are reported, not banded.",
    }


def freeze():
    t0 = datetime.now(timezone.utc)
    allrefs = {n: load_all(n) for n in LENGTHS}
    chk = {"stats_equal_to_project_features": check_stats_equal(), "json_table_reproduction": check_json_table(),
           "numba_walk_vs_python_walk_q0": check_python_walk(), "holarchic_published_check": check_holarchic()}
    log("checks: " + json.dumps({k: (v.get("mismatches", v.get("all_ok"))) for k, v in chk.items() if k != "holarchic_published_check"}))
    ctrl = run_controls(allrefs[206])
    power = {f: ctrl["A_plant_in_project_walk"][f]["rate"] for f in DECISION_FAMS}
    frozen = {
        "status": "frozen", "frozen_utc": t0.isoformat(timespec="seconds"), "git_head_before": git_head(),
        "design": design_dict(), "checks": chk, "controls": ctrl,
        "power_to_reject_on_control_A": power,
        "power_band_to_reject_on_control_A": {f: band_for(p) for f, p in power.items()},
        "refs_sha256": {f"{fam}_{n}": sha256(OUT / f"refs_{fam}_{n}.npz") for n in LENGTHS for fam in FAMILIES},
        "code_sha256": sha256(Path(__file__)),
    }
    (OUT / "frozen.json").write_text(json.dumps(frozen, indent=1))
    frozen["frozen_json_sha256"] = sha256(OUT / "frozen.json")
    (OUT / "frozen_sha256.txt").write_text(frozen["frozen_json_sha256"] + "\n")
    md = prereg_markdown(frozen)
    (OUT / "prereg_section.md").write_text(md)
    head = ("Status: pre-registered, real B1 pass pending (" + datetime.now().strftime("%Y-%m-%d") + ")\n\n"
            "# M8.29 (H188): lapse-mode walk models against B1 part 1's 17-letter run\n\n"
            "The real B1 part 1 has not been scored yet. This file holds the frozen design, the code controls and the "
            "planted-control power. The result sections are written after the commit that carries this file.\n\n")
    (ROOT / "results/lapse_models.md").write_text(head + md)
    log("frozen; frozen.json sha256 " + frozen["frozen_json_sha256"])
    return frozen


def fmt_rate(r):
    lo, hi = r["wilson95"]
    return f"{r['rate']:.3f} ({lo:.3f}-{hi:.3f})"


def prereg_markdown(fz):
    d, ck, ct = fz["design"], fz["checks"], fz["controls"]
    j = ck["json_table_reproduction"]
    lines = ["## Pre-registration (frozen " + fz["frozen_utc"] + " UTC, " + datetime.now().strftime("%Y-%m-%d %H:%M") + " local, before the real B1 part 1 was scored)\n"]
    lines.append("Everything here was fixed before `score` was run. The real B1 part 1 statistics (5 runs of 6 or more, 51 letters in "
                 "runs, longest run 17, next-letter 0.186, same-letter 0.149 on adjacent decoded pairs) were already known from M5 "
                 "when this design was written, so the design is not blind to them. What is frozen is the choice of families, "
                 "grids, statistic, threshold and the controls, none of which was tuned on the real scores (no real score exists yet). "
                 "Two design steps came after the first run of the controls on pseudo-B1s and before any real scoring: family F2s was added "
                 "because the control run showed F2 as published is rejected on a run-free null (it has no same-letter step), and the "
                 "project's B2-homophone number layer was added to every family so that the project walk reproduces its own JSON table.\n")
    lines.append("**Families and grids (family-wise counts of grid points).**\n")
    lines.append(f"| Family | Model | Grid | Points |\n|---|---|---|---|")
    lines.append(f"| F1 | project walk (next a, same s, else random DoI initial) | a in {d['grids']['F1_a'][0]}..{d['grids']['F1_a'][-1]} step 0.025 (12); s in 0..0.18 step 0.02 (10) | {d['grid_sizes']['F1']} |")
    lines.append(f"| F2 | holarchic lapse model as published (entry 0.3 alpha, stay alpha, uniform letters a..w) | alpha in 0.3, 0.5, 0.7, 0.9 | {d['grid_sizes']['F2']} |")
    lines.append(f"| F2s | F2 plus the project's same-letter step (repeat the last letter w.p. s, alpha-mode state unchanged) | alpha in 0.3, 0.5, 0.7, 0.9; s in 0, 0.04, ..., 0.2 (6) | {d['grid_sizes']['F2s']} |")
    lines.append(f"| F3 | persistence: entry e, stay t, same-letter s (contains F1 at t = e = a/(1-s)) | e in {E_GRID} (10); t in {T_GRID} (12); s in {S_GRID} (6) | {d['grid_sizes']['F3']} |")
    lines.append("")
    lines.append("F2 also has a finer alpha sweep (19 values) reported for information only; it is not part of any criterion. "
                 "Hsieh's code is not downloaded and is not reproduced; F3, which holds persistent lapses of any mean length, stands in for it.\n")
    lines.append("**Simulation.** 20,000 simulations per grid point at n = 206 (primary, B1[:206]) and n = 207 (boundary check, B1[:207]); "
                 f"out-of-range numbers break runs at B1's own rate (6 of 206 = {R_OOR[206]:.4f}; 6 of 207 = {R_OOR[207]:.4f}). "
                 "Letter level plus the project's number layer: each position is replaced by a break w.p. r, else w.p. q = 0.6 (the project's fitted value) "
                 "by the decoded initial of one of B2's own homophones for the letter, which differs from it when B2 itself slipped; "
                 "the same layer for every family, and not applied inside a planted alphabet. Random generator: splitmix64 seeded by "
                 "(829, grid index, simulation index), so every cloud is reproducible and independent of thread count.\n")
    lines.append("**Statistic and joint p.** Statistics are the definitions of `b1_structure.runs` (a run is a non-decreasing alphabetical "
                 "stretch of 6 or more decoded letters; an out-of-range number breaks it) and `b1_fabrication_model.features` (next-letter "
                 "and same-letter rates over adjacent pairs of decoded letters). The joint predictive p of an observed vector is the "
                 "Monte Carlo p of its squared Mahalanobis distance (mean and covariance of the 20,000 simulated vectors, ridge 1e-3 on the "
                 "standardized covariance) among the simulated distances. Two-sided in every coordinate.\n")
    lines.append("**Consistency criterion (frozen).** A family is consistent with B1 part 1 if the rule below holds, with joint p >= 0.01 at the best grid point:\n")
    for k, v in d["consistency_rule"].items():
        lines.append(f"- **{k}**: {v}.")
    lines.append("- F3a and F3b are the ABC fits: a grid point is accepted when the p of the fit statistics alone is at least 0.05; "
                 "the longest run is then predicted, not fitted (F3a fits next and same only; F3b adds runs >= 6 and letters in runs; "
                 "same-letter is added to the brief's list because s is otherwise unconstrained). "
                 "The sup over accepted points is generous to the lapse side.\n")
    lines.append("**Band rule for H188 (frozen).** " + d["band_rule_H188"] + "\n")
    lines.append("**Code controls.**\n")
    lines.append(f"- Statistics: my numba statistics against `b1_fabrication_model.features` on {ck['stats_equal_to_project_features']['texts']} texts made by the project's own Python simulator: **{ck['stats_equal_to_project_features']['mismatches']} mismatches**.")
    lines.append(f"- Project walk reproduces `results/B1_fabrication_model.json` (a = 0.15, s = 0.12, r = {j['r_oor']:.4f}; {j['nsim']} simulations against its 1,000): " + ("**all five model means within 4 standard errors**" if j["all_ok"] else "**NOT reproduced**") + f"; P(longest >= 17) = {j['P_longest_ge17']:.5f} (JSON: P = 0.0).\n")
    lines.append("| Statistic | JSON mean ± sd | Mine mean ± sd |\n|---|---|---|")
    for k, v in j["rows"].items():
        lines.append(f"| {k} | {v['json_mean']:.3f} ± {v['json_sd']:.3f} | {v['mine_mean']:.3f} ± {v['mine_sd']:.3f} |")
    lines.append("")
    h = ck["holarchic_published_check"]
    lines.append("- holarchic's published number: at alpha = 0.7, n = 520, no out-of-range numbers, my F2 gives P(longest >= 17) = "
                 f"{h['0.7']['P_longest_ge17']:.3f} (± {h['0.7']['SE_P17']:.3f}) against \"about 11%\" in their README (1,000 simulations, so ± 1%). "
                 "The check uses q = 0 (the published model has no number layer). Other alphas: " + "; ".join(f"{k}: {v['P_longest_ge17']:.3f}" for k, v in h.items()) + ".\n")
    lines.append("**Planted controls and null sizes** (2,000 pseudo-B1s each, n = 206, same out-of-range rate; rate = share of pseudo-B1s "
                 "for which the family is **rejected**, i.e. not consistent, with Wilson 95% interval):\n")
    lines.append("| Pseudo-B1 | what it is | F1 | F2 | F2s | F3a | F3b | F3c |\n|---|---|---|---|---|---|---|---|")
    what = {"A_plant_in_project_walk": "A: project walk (0.15, 0.12) with `abcdefghiijklmmno`-shaped 17-letter alphabet overwritten at a random position and start letter (positive control for rejecting lapse families)",
            "B_lapse_0.5": "B: holarchic lapse model, alpha 0.5 (how often is F1 rejected)",
            "B_lapse_0.7": "B (extra): lapse alpha 0.7", "B_lapse_0.9": "B (extra): lapse alpha 0.9",
            "N1_project_walk": "size: data from F1 (0.15, 0.12), no plant",
            "N3_persistence_lapse": "size/discrimination: data from F3 (e 0.02, t 0.9, s 0.12; mean lapse length 10)"}
    for name, row in ct.items():
        lines.append(f"| {name} | {what[name]} | " + " | ".join(fmt_rate(row[f]) for f in DECISION_FAMS) + " |")
    lines.append("")
    pa = fz["power_to_reject_on_control_A"]
    lines.append("**Control power frozen (control A, power to reject at the family's criterion):** " +
                 "; ".join(f"{f} {pa[f]:.3f} ({fz['power_band_to_reject_on_control_A'][f]})" for f in DECISION_FAMS) + ". "
                 f"F2's 1.000 is not power: F2 as published is rejected on the run-free null N1 just as often ({ct['N1_project_walk']['F2']['rate']:.3f}), "
                 "because it has no same-letter step; that is why the band reads F2s and F3a instead. "
                 "The family tests cannot separate a planted alphabet from a persistent lapse: F2s, F3a, F3b and F3c fail to reject "
                 "the planted data almost always. Only F1 (the walk with no lapse mechanism) rejects it, 75% of the time.\n")
    lines.append(f"Files: `data/derived/lapse_models/frozen.json` (sha256 at freeze time `" + fz["frozen_json_sha256"] + "`), reference clouds `refs_*.npz` (sha256 in frozen.json), `run.log`. `data/derived/` is untracked by design; this report and `beale/m829_lapse_models.py` are the committed proof.\n")
    return "\n".join(lines)


# ---------------------------------------------------------------------------------------------- real pass
def committed_freeze_ok():
    """The real pass runs only after the freeze commit: the committed report must carry the pre-registration."""
    r = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%H %ct", "--", "results/lapse_models.md"],
                       capture_output=True, text=True).stdout.strip()
    if not r:
        return False, "results/lapse_models.md is not committed"
    shown = subprocess.run(["git", "-C", str(ROOT), "show", "HEAD:results/lapse_models.md"], capture_output=True, text=True).stdout
    if "Pre-registration (frozen" not in shown:
        return False, "committed report lacks the pre-registration section"
    return True, r


def point_summary(fam, g, n, xobs, allrefs):
    model, grid, g0 = FAMILIES[fam]
    X = sim_point(model, grid[g], n, R_OOR[n], NSIM, g0 + g)
    S = X[:, :5]
    o = xobs
    return {
        "params": [float(v) for v in grid[g]],
        "sim_mean": [float(v) for v in S.mean(0)], "sim_sd": [float(v) for v in S.std(0)],
        "z": [float((o[i] - S[:, i].mean()) / max(S[:, i].std(), 1e-9)) for i in range(5)],
        "P_runs_ge_obs": float((S[:, 0] >= o[0]).mean()), "P_letters_ge_obs": float((S[:, 1] >= o[1]).mean()),
        "P_longest_ge_obs": float((S[:, 2] >= o[2]).mean()),
        "P_next_two_sided_tail": float(min(1.0, 2 * min((S[:, 3] >= o[3]).mean(), (S[:, 3] <= o[3]).mean()))),
        "P_same_two_sided_tail": float(min(1.0, 2 * min((S[:, 4] >= o[4]).mean(), (S[:, 4] <= o[4]).mean()))),
        "P_longest_ge14": float((S[:, 2] >= 14).mean()), "P_longest_ge17": float((S[:, 2] >= 17).mean()),
        "P_longest_ge17_and_ge15_distinct": float(X[:, 5].mean()),
        "P_joint_tail_runs_letters_longest": float(((S[:, 0] >= o[0]) & (S[:, 1] >= o[1]) & (S[:, 2] >= o[2])).mean()),
    }


def score_one(n, fz, cipher=None):
    allrefs = load_all(n)
    c = FM.B1[:n] if cipher is None else cipher
    xobs = stats_of_numbers(c)
    feats = FM.features(c)
    agree = (xobs[0] == feats["runs_ge6"] and xobs[1] == feats["letters_in_runs"] and xobs[2] == feats["longest_run"]
             and abs(xobs[3] - feats["next_letter"]) < 1e-12 and abs(xobs[4] - feats["same_letter"]) < 1e-12)
    ev = evaluate(allrefs, xobs[None, :5])
    out = {"n": n, "observed": dict(zip(STAT_NAMES + ["flag_run17_distinct15"], [float(v) for v in xobs])),
           "numba_equals_project_features": bool(agree), "families": {}}
    for fam in ("F1", "F2", "F2s", "F2fine", "F3c", "F3a", "F3b"):
        e = ev[fam]
        gfam = "F3" if fam.startswith("F3") else fam
        g = int(e["argbest"][0])
        row = {"consistent": bool(e["consistent"][0]), "best_joint_p": float(e["best_p"][0]), "best_point": g}
        if fam in ("F3a", "F3b"):
            pf = ev["_pfitA"] if fam == "F3a" else ev["_pfitB"]
            acc = pf[0] >= ACCEPT_FIT_P
            row["n_accepted"] = int(acc.sum())
            row["best_fit_point_by_fit_p"] = int(pf[0].argmax())
            row["best_fit_p"] = float(pf[0].max())
            if acc.any():
                idx = np.where(acc)[0]
                tail = np.array([allrefs["F3"]["tail17"][i] for i in idx])
                flag = np.array([allrefs["F3"]["tailflag"][i] for i in idx])
                row["abc_predictive_P_longest_ge17_mean_over_accepted"] = float(tail.mean())
                row["abc_predictive_P_run17_15distinct_mean_over_accepted"] = float(flag.mean())
                row["accepted_P_longest_ge17_range"] = [float(tail.min()), float(tail.max())]
                bf = int(pf[0].argmax())
                row["at_best_fit_point"] = point_summary("F3", bf, n, xobs, allrefs)
                row["at_best_fit_point"]["joint_p"] = float(ev["_p5_F3"][0, bf])
        if fam == "F3c" or fam == "F3a" or fam == "F3b":
            row["best_point_summary"] = point_summary("F3", g, n, xobs, allrefs) if (fam == "F3c" or e["consistent"][0] or row.get("n_accepted", 0) > 0) else None
        else:
            row["best_point_summary"] = point_summary(gfam, g, n, xobs, allrefs)
        if row["best_point_summary"] is not None:
            bp = row["best_point_summary"]
            if fam in ("F3a", "F3b", "F3c"):
                bp["joint_p"] = float(ev["_p5_F3"][0, g])
            else:
                bp["joint_p"] = float(e["best_p"][0])
        out["families"][fam] = row
    # per-alpha table for F2 and the whole F1 / F3 top lists (joint p)
    p_f2 = pvals(allrefs["F2"], "full", list(range(5)), xobs[None, :5])[0]
    out["F2_by_alpha"] = {str(g[0]): {"joint_p": float(p), "P_longest_ge17": float(allrefs["F2"]["tail17"][i])}
                          for i, (g, p) in enumerate(zip(F2_GRID, p_f2))}
    p_f2f = pvals(allrefs["F2fine"], "full", list(range(5)), xobs[None, :5])[0]
    out["F2fine_by_alpha"] = {str(g[0]): float(p) for g, p in zip(F2FINE_GRID, p_f2f)}
    p1 = pvals(allrefs["F1"], "full", list(range(5)), xobs[None, :5])[0]
    order = np.argsort(-p1)[:5]
    out["F1_top5"] = [{"a": F1_GRID[i][0], "s": F1_GRID[i][1], "joint_p": float(p1[i]),
                       "P_longest_ge17": float(allrefs["F1"]["tail17"][i])} for i in order]
    p3 = ev["_p5_F3"][0]
    order = np.argsort(-p3)[:8]
    out["F3_top8_by_joint_p"] = [{"e": F3_GRID[i][0], "t": F3_GRID[i][1], "s": F3_GRID[i][2], "joint_p": float(p3[i]),
                                   "mean_lapse_length": float(1 / (1 - F3_GRID[i][1])),
                                   "fit_p_next_same": float(ev["_pfitA"][0, i]),
                                   "fit_p_next_same_runs_letters": float(ev["_pfitB"][0, i]),
                                   "P_longest_ge17": float(allrefs["F3"]["tail17"][i]),
                                   "P_run17_15distinct": float(allrefs["F3"]["tailflag"][i])} for i in order]
    # how many F3 points are consistent, and the range of lapse lengths among them
    cons = np.where(p3 >= ALPHA_FW)[0]
    out["F3_consistent_points"] = {"count": int(len(cons)), "of": len(F3_GRID),
                                    "t_values": sorted({F3_GRID[i][1] for i in cons}),
                                    "e_values": sorted({F3_GRID[i][0] for i in cons}),
                                    "s_values": sorted({F3_GRID[i][2] for i in cons})}
    return out


def score():
    ok, info = committed_freeze_ok()
    if not ok:
        sys.exit("refusing to score the real B1: " + info)
    fz = json.loads((OUT / "frozen.json").read_text())
    # the reference clouds on disk must be the frozen ones
    for k, v in fz["refs_sha256"].items():
        fam, n = k.rsplit("_", 1)
        if sha256(OUT / f"refs_{fam}_{n}.npz") != v:
            sys.exit(f"reference cloud {k} changed since the freeze")
    if sha256(Path(__file__)) != fz["code_sha256"]:
        log("NOTE: module source differs from the frozen hash (the report must list this as a deviation)")
    res = {"scored_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "freeze_commit": info,
           "frozen": {"design": fz["design"], "power_to_reject_on_control_A": fz["power_to_reject_on_control_A"],
                      "power_band": fz["power_band_to_reject_on_control_A"], "controls": fz["controls"],
                      "checks": fz["checks"], "frozen_json_sha256": (OUT / "frozen_sha256.txt").read_text().strip()
                      if (OUT / "frozen_sha256.txt").exists() else sha256(OUT / "frozen.json")},
           "real": {str(n): score_one(n, fz) for n in LENGTHS}}
    # H188 band from the frozen rule on the primary slice
    fam = res["real"]["206"]["families"]
    pw = fz["power_to_reject_on_control_A"]
    rej = {f: (not fam[f]["consistent"]) for f in ("F2s", "F3a")}
    if all(rej.values()):
        pmin = min(pw["F2s"], pw["F3a"])
        res["H188_band"] = {"result": "null: F2s (holarchic plus same-letter) and F3a (fitted without the run) both inconsistent with B1[:206]",
                            "lower_power": pmin, "band": band_for(pmin)}
    else:
        res["H188_band"] = {"result": "not closed: " + ", ".join(f for f, r in rej.items() if not r) + " consistent with B1[:206]",
                            "band": "not closed (a lapse/persistence family is consistent)"}
    (ROOT / "results/lapse_models.json").write_text(json.dumps(res, indent=1))
    log("scored. " + json.dumps(res["H188_band"]))
    return res


def describe():
    """Descriptive tables added after the real pass (scoring code unchanged): joint p by mean lapse length, accepted-set spread,
    consistent F2s points. Reads the frozen reference clouds; adds the key 'descriptive' to results/lapse_models.json."""
    res = json.loads((ROOT / "results/lapse_models.json").read_text())
    desc = {}
    for n in LENGTHS:
        allrefs = load_all(n)
        xobs = stats_of_numbers(FM.B1[:n])[None, :5]
        ev = evaluate(allrefs, xobs)
        p5, pa, pb = ev["_p5_F3"][0], ev["_pfitA"][0], ev["_pfitB"][0]
        t3 = allrefs["F3"]["tail17"]
        f3 = allrefs["F3"]["tailflag"]
        by_t = []
        for t in T_GRID:
            idx = [i for i, g in enumerate(F3_GRID) if g[1] == t]
            j = max(idx, key=lambda i: p5[i])
            by_t.append({"t": t, "mean_lapse_length": 1 / (1 - t), "best_joint_p": float(p5[j]),
                         "at_e": F3_GRID[j][0], "at_s": F3_GRID[j][2], "P_longest_ge17": float(t3[j]),
                         "P_run17_15distinct": float(f3[j]), "fit_p_next_same": float(pa[j]),
                         "fit_p_next_same_runs_letters": float(pb[j]),
                         "n_consistent_points": int(sum(p5[i] >= ALPHA_FW for i in idx)), "of": len(idx)})
        def spread(mask):
            if not mask.any():
                return None
            q = lambda a: [float(v) for v in np.quantile(a[mask], [0, 0.25, 0.5, 0.75, 1])]
            return {"points": int(mask.sum()), "P_longest_ge17_quantiles_min_q1_med_q3_max": q(t3),
                    "P_run17_15distinct_quantiles": q(f3), "mean_P_run17_15distinct": float(f3[mask].mean())}
        cons = p5 >= ALPHA_FW
        p2s = pvals(allrefs["F2s"], "full", list(range(5)), xobs)[0]
        desc[str(n)] = {
            "F3_by_stay_probability": by_t,
            "F3_accepted_by_fit_next_same": spread(pa >= ACCEPT_FIT_P),
            "F3_accepted_by_fit_next_same_runs_letters": spread(pb >= ACCEPT_FIT_P),
            "F3_consistent_with_all_five": spread(cons),
            "F3_consistent_and_accepted_A": spread(cons & (pa >= ACCEPT_FIT_P)),
            "F2s_consistent_points": [{"alpha": g[0], "s": g[1], "joint_p": float(p2s[i]),
                                        "P_longest_ge17": float(allrefs["F2s"]["tail17"][i]),
                                        "P_run17_15distinct": float(allrefs["F2s"]["tailflag"][i])}
                                       for i, g in enumerate(F2S_GRID) if p2s[i] >= ALPHA_FW],
            "F2s_points_total": len(F2S_GRID),
        }
    res["descriptive"] = desc
    res["module_sha256_at_describe"] = sha256(Path(__file__))
    (ROOT / "results/lapse_models.json").write_text(json.dumps(res, indent=1))
    log("descriptive tables written")
    return desc


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "help"
    if cmd == "build":
        for n in LENGTHS:
            for fam in FAMILIES:
                family_refs(fam, n)
                log(f"refs {fam} n={n} ready")
    elif cmd == "check":
        print(json.dumps({"stats": check_stats_equal(), "json": check_json_table(), "walk_q0": check_python_walk(),
                          "holarchic": check_holarchic()}, indent=1))
    elif cmd == "controls":
        print(json.dumps(run_controls(load_all(206)), indent=1))
    elif cmd == "freeze":
        freeze()
    elif cmd == "score":
        score()
    elif cmd == "describe":
        describe()
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
