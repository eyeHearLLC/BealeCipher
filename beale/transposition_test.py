"""Key-independent test for a hidden transposition layer in B3 and B1 (repeated bigrams by period).

This is the statistic that exposed the period-19 transposition in the Zodiac 340. A homophonic
or book cipher keeps some plaintext bigrams as repeated *number* bigrams (the same two words used
for the same two letters). If the letters, or the numbers, were transposed, those repeats move
away from lag 1 to the transposition's period or grid route.

Statistics (computed for every period / route):
  R(p)      repeated number bigrams among the pairs (c[i], c[i+p]) = #pairs - #distinct pairs
  Eq(p)     #{i : c[i] == c[i+p]}  (a doubled plaintext letter written twice with the same word)
  R(route)  R(1) of the cipher re-read along a grid route: widths 2..40; rows->columns,
            rows->snake columns, rows->diagonals, rows->anti-diagonals, and each inverse
            (cipher written into the grid along that route, read back row-wise)
  ACF(p)    rank serial correlation at lag p. If numbers were written in a drifting order and THEN
            transposed ("case A"), the drift would show up as an ACF peak at the period.

Correction for trying ~600 periods / routes: each member is standardized against a calibration
null ensemble (z = (x - mu) / sd), the maximum z over a family is taken, and its p-value is its
rank among the maxima of an independent null ensemble.

Nulls:
  shuffle  uniform permutation (destroys B3's drift: serial correlation 0.62)
  block    shuffle of blocks of 20 consecutive numbers, random phase (keeps lags < 20 partly)
  iaaft    IAAFT surrogate: the same multiset of numbers, same autocorrelation spectrum (drift)
  stepwalk drift model: the same multiset of numbers laid out as a walk whose step distribution is
           fitted to the cipher's own steps (reproduces B3's steps and ACF)
  model    posterior-predictive simulations of the M3 ABC fit (genuine table / scan encoders of an
           unknown English key, DoI-scanning and random-walk hoaxers), kept when serial correlation
           and distinct ratio match the cipher's; no transposition. Reuses numbers more heavily than
           B3, so it is conservative (reported, not relied on).
  block, iaaft and stepwalk are the structure-preserving nulls.

Controls: B2 as is (must peak at lag 1), B2 transposed with known periods / grid routes (must be
recovered), and synthetic book ciphers of English at each target's length and reuse level,
transposed with random known periods / routes (detection power and false-positive rate).

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.transposition_test          # ~11 min
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.transposition_test --quick  # smoke test (~4 min)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.transposition_test --md     # rewrite the .md from the .json

Results: results/transposition_test.json, results/transposition_test.md
"""
import json
import sys
import time
from math import floor, gcd
from pathlib import Path
from statistics import NormalDist

import numpy as np
from numba import njit, prange, get_num_threads

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import m3_abc as A  # noqa: E402
from beale import m3_models as M  # noqa: E402
from beale import stats as S  # noqa: E402

OUT_JSON = ROOT / "results/transposition_test.json"
OUT_MD = ROOT / "results/transposition_test.md"

WMAX = 40          # grid widths 2..WMAX
BLOCK = 20         # block-shuffle block length
SD_FLOOR = 0.3     # floor on the per-member null sd (discrete small counts)
ALPHA = 0.05
QUICK = "--quick" in sys.argv
# real ciphers: calibration / null-max ensembles per null family
N_CAL, N_NULL = (100, 200) if QUICK else (400, 1000)
# power runs: per synthetic cipher
P_CAL, P_NULL = (60, 100) if QUICK else (120, 200)
N_POWER = 8 if QUICK else 40   # synthetic ciphers per scenario and transposition type
N_POWER_SCAN = 6 if QUICK else 25   # the same for the (slower) drift-encoder scenarios
B1_SPLIT = 206
SKEW_GAMMA = 0.1   # early-homophone preference (weight exp(-gamma*rank)) of the "table_ranked" encoder
PMAX_POWER = 100   # synthetic period transpositions use p in 2..100 (the test still scans 2..n/2)
MODEL_SIZES = (200, 500) if QUICK else (300, 700)   # model null is slow (conditioned simulation)


# ============================================================== statistics (numba kernel)
@njit(parallel=True, cache=True)
def _kernel(X, m, pmax, perms, nchunks):
    """X: (nseq, n) dense codes 0..m-1. Returns R[s, p], Eq[s, p] for p = 1..pmax and the route
    repeat counts RR[s, t]. Repeats are counted with a stamped m*m table (O(n) per lag)."""
    nseq, n = X.shape
    nr = perms.shape[0]
    R = np.zeros((nseq, pmax + 1), np.int32)
    Q = np.zeros((nseq, pmax + 1), np.int32)
    RR = np.zeros((nseq, nr), np.int32)
    for ch in prange(nchunks):
        table = np.zeros(m * m, np.int32)
        stamp = 0
        for s in range(ch, nseq, nchunks):
            x = X[s]
            for p in range(1, pmax + 1):
                stamp += 1
                r = 0
                q = 0
                for i in range(n - p):
                    a = x[i]
                    b = x[i + p]
                    if a == b:
                        q += 1
                    k = a * m + b
                    if table[k] == stamp:
                        r += 1
                    else:
                        table[k] = stamp
                R[s, p] = r
                Q[s, p] = q
            for t in range(nr):
                stamp += 1
                r = 0
                for i in range(n - 1):
                    k = x[perms[t, i]] * m + x[perms[t, i + 1]]
                    if table[k] == stamp:
                        r += 1
                    else:
                        table[k] = stamp
                RR[s, t] = r
    return R, Q, RR


def _dense(X):
    X = np.asarray(X)
    out = np.empty(X.shape, np.int64)
    m = 1
    for s in range(len(X)):
        u, inv = np.unique(X[s], return_inverse=True)
        out[s] = inv
        m = max(m, len(u))
    return out, m


def _avg_ranks(x):
    u, inv, cnt = np.unique(x, return_inverse=True, return_counts=True)
    start = np.concatenate([[0], np.cumsum(cnt)[:-1]])
    return (start + (cnt + 1) / 2.0)[inv]


def acf_profile(X, pmax):
    """Rank (Spearman-type) autocorrelation at lags 1..pmax: robust to B3's few very large numbers,
    which dominate a Pearson ACF."""
    X = np.array([_avg_ranks(x) for x in np.atleast_2d(X)])
    Z = (X - X.mean(1, keepdims=True)) / (X.std(1, keepdims=True) + 1e-12)
    n = X.shape[1]
    out = np.zeros((len(X), pmax + 1))
    for p in range(1, pmax + 1):
        out[:, p] = (Z[:, :-p] * Z[:, p:]).sum(1) / (n - p)
    return out


def profiles(X, routes):
    """All statistics for a batch of equal-length sequences."""
    X = np.atleast_2d(np.asarray(X))
    n = X.shape[1]
    pmax = n // 2
    D, m = _dense(X)
    R, Q, RR = _kernel(D, m, pmax, routes["perms"], max(1, get_num_threads()))
    return {"R": R, "Q": Q, "RR": RR, "ACF": acf_profile(X, pmax), "pmax": pmax}


# ============================================================== routes
def make_routes(n, wmax=WMAX):
    """Grid re-reading orders for length n. 'rows>cols w' = write the cipher row-wise in width w,
    read it column-wise; 'cols>rows w' = the inverse (write it into w columns, read rows), which
    undoes a plain columnar transposition of width w. Routes whose adjacent pairs are mostly
    adjacent in the original (in-order reading) are dropped, as are duplicates."""
    idx = np.arange(n)
    names, perms, seen = [], [], set()
    for w in range(2, wmax + 1):
        r, col = idx // w, idx % w
        base = {
            "cols": np.lexsort((r, col)),
            "snake": np.lexsort((np.where(col % 2 == 0, r, -r), col)),
            "diag": np.lexsort((r, r - col)),
            "anti": np.lexsort((r, r + col)),
        }
        for nm, perm in base.items():
            for name, P in ((f"rows>{nm} w={w}", perm), (f"{nm}>rows w={w}", np.argsort(perm))):
                if (np.abs(np.diff(P)) == 1).mean() > 0.5:
                    continue
                key = P.tobytes()
                if key in seen:
                    continue
                seen.add(key)
                names.append(name)
                perms.append(P)
    return {"names": names, "perms": np.array(perms, np.int64), "index": {m: i for i, m in enumerate(names)}}


# ============================================================== families and the corrected test
def families(P, routes):
    """{family: (values (nseq, members), member names)}."""
    pmax = P["pmax"]
    per = [f"p={p}" for p in range(2, pmax + 1)]
    return {
        "all_R": (np.hstack([P["R"][:, 2:], P["RR"]]).astype(float), per + routes["names"]),
        "period_R": (P["R"][:, 2:].astype(float), per),
        "route_R": (P["RR"].astype(float), routes["names"]),
        "period_Eq": (P["Q"][:, 2:].astype(float), per),
        "acf": (P["ACF"][:, 2:], per),
        "lag1_R": (P["R"][:, 1:2].astype(float), ["p=1"]),
    }


def corrected_test(obs, cal, null, names, sd_floor=SD_FLOOR):
    mu = cal.mean(0)
    sd = np.maximum(cal.std(0, ddof=1), sd_floor)
    if obs.ndim == 1:
        obs = obs[None, :]
    zo = (obs - mu) / sd                      # (k, members)
    zn = ((null - mu) / sd).max(1)            # null distribution of the family max
    out = []
    for z in zo:
        zmax = float(z.max())
        ties = np.flatnonzero(z >= zmax - 1e-9)
        p = (1 + int((zn >= zmax - 1e-9).sum())) / (1 + len(zn))
        out.append({
            "max_z": round(zmax, 3),
            "argmax": [names[j] for j in ties[:6]],
            "n_tied": int(len(ties)),
            "p_corrected": round(p, 5),
            "z_corrected": round(NormalDist().inv_cdf(1 - min(p, 1 - 0.5 / (1 + len(zn)))), 2),
            "z_vs_null_max": round(float((zmax - zn.mean()) / zn.std(ddof=1)), 2),
            "null_max_mean": round(float(zn.mean()), 3),
            "null_max_q95": round(float(np.quantile(zn, 0.95)), 3),
            "null_max_q99": round(float(np.quantile(zn, 0.99)), 3),
            "_z": z,
        })
    return out


# ============================================================== null generators
def null_shuffle(rng, c, k):
    c = np.asarray(c)
    return np.array([rng.permutation(c) for _ in range(k)])


def null_block(rng, c, k, b=BLOCK):
    c = np.asarray(c)
    n = len(c)
    out = np.empty((k, n), c.dtype)
    for s in range(k):
        o = int(rng.integers(0, b))
        cuts = [0] + list(range(o if o else b, n, b)) + [n]
        blocks = [c[a:z] for a, z in zip(cuts, cuts[1:]) if z > a]
        out[s] = np.concatenate([blocks[j] for j in rng.permutation(len(blocks))])
    return out


def null_iaaft(rng, c, k, iters=60):
    x = np.asarray(c, float)
    n = len(x)
    amp = np.abs(np.fft.rfft(x))
    xs = np.sort(x)
    s = np.array([rng.permutation(x) for _ in range(k)])
    xb = np.broadcast_to(xs, s.shape)
    for _ in range(iters):
        F = np.fft.rfft(s, axis=1)
        s = np.fft.irfft(amp * np.exp(1j * np.angle(F)), n=n, axis=1)
        r = np.empty_like(s)
        np.put_along_axis(r, np.argsort(s, axis=1), xb, axis=1)   # rank-remap onto the multiset
        s = r
    return s.astype(np.int64)


@njit(cache=True)
def _stepwalk(vals, counts, wgrid, off, n, k, seed):
    """k sequences that use exactly the multiset (vals, counts), built as a walk whose next value is
    drawn from the remaining numbers with weight wgrid[step + off] (the cipher's step density)."""
    np.random.seed(seed)
    m = len(vals)
    out = np.empty((k, n), np.int64)
    w = np.empty(m)
    for s in range(k):
        rem = counts.copy()
        tot = 0.0
        for j in range(m):
            w[j] = rem[j]
            tot += w[j]
        for t in range(n):
            if t > 0:
                cur = out[s, t - 1]
                tot = 0.0
                for j in range(m):
                    w[j] = rem[j] * wgrid[vals[j] - cur + off] if rem[j] > 0 else 0.0
                    tot += w[j]
                if tot <= 0.0:
                    for j in range(m):
                        w[j] = rem[j]
                        tot += w[j]
            u = np.random.random() * tot
            acc = 0.0
            pick = m - 1
            for j in range(m):
                acc += w[j]
                if w[j] > 0 and acc >= u:
                    pick = j
                    break
            while rem[pick] == 0:
                pick -= 1
            out[s, t] = vals[pick]
            rem[pick] -= 1
    return out


def _step_density(steps, off, bw):
    h = np.bincount(np.asarray(steps).ravel() + off, minlength=2 * off + 1).astype(float)
    r = int(4 * bw) + 1
    kern = np.exp(-0.5 * (np.arange(-r, r + 1) / bw) ** 2)
    return np.convolve(h, kern, mode="same") / h.sum()


def null_stepwalk(rng, c, k, iters=5, n_fit=150):
    """Drift model matched to the cipher's step distribution: the same multiset of numbers, laid
    out as a walk whose next number is drawn from the numbers not yet used with weight w(step).
    w starts as a kernel density of the cipher's own steps (Silverman bandwidth) and is refitted
    `iters` times (w *= observed / realized step density), because the numbers are not uniformly
    spread (B3's median is 94), so the realized steps differ from w. A step of 0 is allowed only
    if the cipher has one."""
    c = np.asarray(c, np.int64)
    vals, counts = np.unique(c, return_counts=True)
    vals, counts = vals.astype(np.int64), counts.astype(np.int64)
    d = np.diff(c)
    off = int(vals.max() - vals.min())
    iqr = np.subtract(*np.percentile(d, [75, 25]))
    bw = max(2.0, 0.9 * min(d.std(), iqr / 1.34) * len(d) ** -0.2)
    f_obs = _step_density(d, off, bw)
    w = f_obs / f_obs.max() + 1e-4
    no_zero = not (d == 0).any()
    seed = lambda: int(rng.integers(0, 2**31 - 1))  # noqa: E731
    for _ in range(iters):
        if no_zero:
            w[off] = 0.0
        X = _stepwalk(vals, counts, w, off, len(c), n_fit, seed())
        f_real = _step_density(np.diff(X, axis=1), off, bw)
        w = w * ((f_obs + 1e-5) / (f_real + 1e-5)) ** 0.8
        w = np.clip(w / w.max(), 1e-6, 1.0)
    if no_zero:
        w[off] = 0.0
    return _stepwalk(vals, counts, w, off, len(c), k, seed())


def null_stepwalk_fast(rng, c, k):
    return null_stepwalk(rng, c, k, iters=3, n_fit=100)


_ABC_CACHE = {}


def abc_accepted(label, c, seed=11):
    """(model, params) pairs accepted by ABC for sequence c. B3 and B1 use the M3 reference tables;
    other targets (B1 part 2) get a small dedicated table at their own length."""
    if label in _ABC_CACHE:
        return _ABC_CACHE[label]
    obs = M.stat_vector(c)
    ref = ROOT / f"data/derived/m3_ref_{label}.npz"
    if label in ("B3", "B1") and ref.exists() and len(c) == {"B3": 618, "B1": 520}[label]:
        f = np.load(ref)
        X, labels, params = f["X"], f["labels"], f["params"]
        counts, _, idx, _ = A.abc(X, labels, obs)
        source = f"M3 reference table {ref.name} ({len(X)} sims), nearest 0.25%"
    else:
        rng = np.random.default_rng(seed)
        n, top = len(c), 3000
        per = 1000 if QUICK else 4000
        X, labels, params = [], [], []
        for model in M.SIMS:
            for _ in range(per):
                p = M.PRIORS[model](rng, top)
                s = M.SIMS[model](rng, n, p)
                if len(s) < n * 0.9:
                    continue
                X.append(M.stat_vector(s))
                labels.append(model)
                params.append(json.dumps(p))
        X = np.nan_to_num(np.array(X))
        labels, params = np.array(labels), np.array(params)
        counts, _, idx, _ = A.abc(X, labels, obs, eps=0.01)
        source = f"dedicated ABC table at n={n} ({len(X)} sims), nearest 1%"
    acc = [(str(labels[j]), json.loads(params[j])) for j in idx]
    _ABC_CACHE[label] = (acc, counts, source)
    return _ABC_CACHE[label]


MODEL_TOL = {"serial_corr": 0.06, "distinct_ratio": 0.04}
MODEL_STATS = {}


def null_model(rng, accepted, c, k, tol=MODEL_TOL):
    """Posterior-predictive simulations from the ABC-accepted (model, params), kept only when the
    sequence's serial correlation and distinct ratio are within `tol` of the cipher's (the two
    properties that set the chance level of repeated bigrams: drift and reuse)."""
    c = np.asarray(c)
    n = len(c)
    sc0, dr0 = S.serial_correlation(c.tolist()), len(set(c.tolist())) / n
    out, tried, by_model = [], 0, {}
    while len(out) < k:
        m, p = accepted[int(rng.integers(len(accepted)))]
        s = M.SIMS[m](rng, n, p)
        tried += 1
        if len(s) < n:
            continue
        s = np.asarray(s[:n])
        if s.std() == 0:
            continue
        sc = float(np.corrcoef(s[:-1], s[1:])[0, 1])
        if abs(sc - sc0) <= tol["serial_corr"] and abs(len(np.unique(s)) / n - dr0) <= tol["distinct_ratio"]:
            out.append(s)
            by_model[m] = by_model.get(m, 0) + 1
    MODEL_STATS[n] = {"simulated": tried, "kept": k, "kept_by_model": by_model, "tolerance": tol}
    return np.array(out, np.int64)


# ============================================================== synthetic book ciphers
def table_encode(rng, letters, L, gamma=0.0):
    """Homophone choice among the key words 1..L with the right initial (key = a random window of
    period-prose word initials). gamma = 0: uniform; gamma > 0: the r-th occurrence of a letter in
    the key has weight exp(-gamma r), i.e. a B2-like preference for early words (more reuse of a
    few favorites at the same distinct ratio)."""
    s = int(rng.integers(0, len(M.INIT) - L))
    key = M.INIT[s:s + L]
    pos = [np.nonzero(key == ch)[0] + 1 for ch in range(26)]
    big = int(np.argmax([len(p) for p in pos]))
    wts = [np.exp(-gamma * np.arange(len(p))) / np.exp(-gamma * np.arange(len(p))).sum() if len(p) else None
           for p in pos]
    out = np.empty(len(letters), np.int64)
    for i, ch in enumerate(letters):
        ch = ch if len(pos[ch]) else big
        out[i] = pos[ch][rng.choice(len(pos[ch]), p=wts[ch])] if gamma > 0 else rng.choice(pos[ch])
    return out


def plaintext(rng, n):
    s = int(rng.integers(0, len(M.LETTERS) - n))
    return M.LETTERS[s:s + n]


def tune_L(rng, n, k_target, gamma=0.0):
    lo, hi = 30, 20000
    for _ in range(16):
        mid = (lo + hi) // 2
        k = np.mean([len(set(table_encode(rng, plaintext(rng, n), mid, gamma).tolist())) for _ in range(8)])
        lo, hi = (mid, hi) if k < k_target else (lo, mid)
    return (lo + hi) // 2


def scan_encode(rng, letters, params):
    """M3 G_scan encoder (scans an unknown English key with skips / resets) on a given letter
    sequence. Letters with no word in the key are replaced by the commonest key initial (as in
    M3's G_table), so the output has exactly one number per letter."""
    L = params["L"]
    pos = M._positions(M._proxy_key(rng, L), L)
    fallback = int(np.argmax([len(q) for q in pos]))
    let = np.array([ch if len(pos[ch]) else fallback for ch in letters])
    out = M._scan(rng, len(let), params, pos, let, L)
    assert len(out) == len(let)
    return np.array(out, np.int64)


def decimate(x, p):
    """Period-p transposition: plaintext index k goes to cipher position k*p mod n (gcd(p, n)=1),
    so plaintext neighbors sit p apart in the cipher."""
    n = len(x)
    out = np.empty_like(x)
    out[(np.arange(n) * p) % n] = x
    return out


def columnar(x, w):
    """Plain columnar transposition: write row-wise in width w, read off column by column."""
    n = len(x)
    idx = np.arange(n)
    return np.asarray(x)[np.lexsort((idx // w, idx % w))]


def plaintext_positions(n, kind, param):
    """Cipher position of each plaintext index under the transposition."""
    k = np.arange(n)
    if kind == "period":
        return (k * param) % n
    if kind == "columnar":
        return np.argsort(np.lexsort((k // param, k % param)))
    return k


def truth_pairs(n, kind, param):
    """Unordered cipher-position pairs that are plaintext neighbors."""
    if kind == "none":
        return None
    pos = plaintext_positions(n, kind, param)
    a, b = pos[:-1], pos[1:]
    return set((np.minimum(a, b) * n + np.maximum(a, b)).tolist())


def member_overlap(name, n, routes, tset):
    """Share of a member's pairs that are true plaintext neighbors. A detection counts as correct
    when this is >= 0.5 (so equivalent members count: period 19 = 'rows>diag w=18' = 'rows>cols w=19')."""
    if name.startswith("p="):
        p = int(name[2:])
        a = np.arange(n - p)
        b = a + p
    else:
        P = routes["perms"][routes["index"][name]]
        a, b = P[:-1], P[1:]
    keys = (np.minimum(a, b) * n + np.maximum(a, b)).tolist()
    return float(np.mean([x in tset for x in keys]))


def correct_hit(t, n, routes, tset):
    if tset is None or t["n_tied"] > 6:
        return False
    return any(member_overlap(m, n, routes, tset) >= 0.5 for m in t["argmax"])


def random_transposition(rng, n):
    """Period p in 2..PMAX_POWER coprime with n (a hand-made period), or columnar width 2..WMAX."""
    kind = "period" if rng.random() < 0.5 else "columnar"
    if kind == "period":
        while True:
            p = int(rng.integers(2, min(PMAX_POWER, n // 2) + 1))
            if gcd(p, n) == 1:
                return kind, p
    return kind, int(rng.integers(2, WMAX + 1))


def apply_transposition(x, kind, param):
    return decimate(x, param) if kind == "period" else columnar(x, param)


# ============================================================== analysis drivers
def analyse(c, routes, nulls, rng, fams=("all_R", "period_R", "route_R", "period_Eq", "acf", "lag1_R"),
            n_cal=N_CAL, n_null=N_NULL, keep_profile=False, sizes=None):
    """Corrected tests of one sequence against each null family. sizes: {null: (n_cal, n_null)}."""
    c = np.asarray(c, np.int64)
    Po = profiles(c[None, :], routes)
    Fo = families(Po, routes)
    res = {}
    for nname, gen in nulls.items():
        nc, nn = (sizes or {}).get(nname, (n_cal, n_null))
        Xn = gen(rng, c, nc + nn)
        Pn = profiles(Xn, routes)
        Fn = families(Pn, routes)
        res[nname] = {"n_cal": nc, "n_null": nn}
        for f in fams:
            vals, names = Fn[f]
            floor = 1e-6 if f == "acf" else SD_FLOOR
            t = corrected_test(Fo[f][0][0], vals[:nc], vals[nc:], names, sd_floor=floor)[0]
            t.pop("_z")
            if f == "lag1_R":   # single member: also the lower tail and the null's mean / sd
                v, o = vals[:, 0], Fo[f][0][0][0]
                t.update({"observed": int(o), "null_mean": round(float(v.mean()), 2),
                          "null_sd": round(float(v.std(ddof=1)), 2),
                          "p_upper": round((1 + int((v >= o).sum())) / (1 + len(v)), 4),
                          "p_lower": round((1 + int((v <= o).sum())) / (1 + len(v)), 4)})
            res[nname][f] = t
        if keep_profile:
            mu = Fn["period_R"][0][:nc].mean(0)
            res[nname]["_period_R_null_mean"] = mu
    out = {"tests": res}
    if keep_profile:
        out["profile"] = {"R": Po["R"][0].tolist(), "Eq": Po["Q"][0].tolist(),
                          "ACF": [round(float(v), 3) for v in Po["ACF"][0]]}
    return out


def detect(c, routes, rng, tset, nulls, fams=("all_R", "acf")):
    """Per-synthetic-cipher test (smaller ensembles); returns significance and location hits."""
    r = analyse(c, routes, nulls, rng, fams=fams, n_cal=P_CAL, n_null=P_NULL)["tests"]
    out = {}
    for nname in nulls:
        for f in fams:
            t = r[nname][f]
            sig = t["p_corrected"] < ALPHA
            hit = sig and correct_hit(t, len(c), routes, tset)
            out[f"{nname}/{f}"] = (sig, hit, t["max_z"])
    return out


def lag1_z(c, rng, k=200):
    """In-order language signal: z of R(1) against shuffles."""
    c = np.asarray(c)
    obs = repeats_at(c, 1)
    null = np.array([repeats_at(rng.permutation(c), 1) for _ in range(k)])
    return (obs - null.mean()) / max(null.std(ddof=1), SD_FLOOR), float(null.mean())


def repeats_at(c, p):
    a = np.asarray(c)
    pairs = a[:-p] * 100000 + a[p:]
    return len(pairs) - len(np.unique(pairs))


def power_scenario(name, rng, n, make_plain_cipher, nulls, n_sims=N_POWER, fams=("all_R", "acf")):
    """make_plain_cipher(rng, kind, param) -> transposed (or untransposed, kind='none') cipher."""
    routes = make_routes(n)
    rows = {"none": [], "period": [], "columnar": []}
    distinct, l1, scs, top10, shuf_r1 = [], [], [], [], []
    for kind in rows:
        for _ in range(n_sims):
            if kind == "none":
                param = None
            else:
                while True:
                    k2, param = random_transposition(rng, n)
                    if k2 == kind:
                        break
            c = make_plain_cipher(rng, kind, param)
            distinct.append(len(set(c.tolist())) / n)
            scs.append(float(np.corrcoef(c[:-1], c[1:])[0, 1]))
            top10.append(np.sort(np.unique(c, return_counts=True)[1])[::-1][:10].sum() / n)
            if kind == "none":
                z1, m1 = lag1_z(c, rng)
                l1.append(z1)
                shuf_r1.append(m1)
            d = detect(c, routes, rng, truth_pairs(n, kind, param), nulls, fams)
            rows[kind].append({"param": param, **{k: v for k, v in d.items()}})
    summ = {"n": n, "n_sims_per_kind": n_sims, "mean_distinct_ratio": round(float(np.mean(distinct)), 3),
            "mean_serial_corr": round(float(np.mean(scs)), 3), "mean_top10_share": round(float(np.mean(top10)), 3),
            "mean_shuffle_R1": round(float(np.mean(shuf_r1)), 2),
            "untransposed_lag1_z_mean": round(float(np.mean(l1)), 2),
            "untransposed_lag1_z_sd": round(float(np.std(l1)), 2),
            "untransposed_lag1_frac_z_gt_1.645": round(float(np.mean(np.array(l1) > 1.645)), 2)}
    keys = [k for k in rows["none"][0] if k != "param"]
    for kind, rs in rows.items():
        summ[kind] = {}
        for key in keys:
            sig = np.mean([r[key][0] for r in rs])
            hit = np.mean([r[key][1] for r in rs])
            summ[kind][key] = {"frac_significant": round(float(sig), 3),
                               "power_correct_location": round(float(hit), 3),
                               "mean_max_z": round(float(np.mean([r[key][2] for r in rs])), 2)}
    print(f"  [{name}] distinct={summ['mean_distinct_ratio']} lag1 z={summ['untransposed_lag1_z_mean']}"
          f"  " + "  ".join(f"{k}:{key} sig={summ[k][key]['frac_significant']} hit={summ[k][key]['power_correct_location']}"
                            for k in rows for key in keys), flush=True)
    return summ


# ============================================================== main
def main():
    t0 = time.time()
    rng = np.random.default_rng(20261204)
    C = S.load_ciphers()
    letters, _ = S.load_doi()
    out = {"settings": {"WMAX": WMAX, "BLOCK": BLOCK, "N_CAL": N_CAL, "N_NULL": N_NULL, "P_CAL": P_CAL,
                        "P_NULL": P_NULL, "N_POWER": N_POWER, "N_POWER_SCAN": N_POWER_SCAN,
                        "PMAX_POWER": PMAX_POWER, "MODEL_SIZES": MODEL_SIZES, "ALPHA": ALPHA, "SD_FLOOR": SD_FLOOR,
                        "quick": QUICK, "B1_part2": f"B1[{B1_SPLIT}:]"}}
    shuffle_only = {"shuffle": null_shuffle}

    # ---------------------------------------------------------------- controls: B2
    print("== B2 controls", flush=True)
    b2 = np.asarray(C["B2"], np.int64)
    n2 = len(b2)
    r2 = make_routes(n2)
    a = analyse(b2, r2, shuffle_only, rng, fams=("all_R", "lag1_R"), keep_profile=True)
    R = np.array(a["profile"]["R"])
    t = a["tests"]["shuffle"]
    t.pop("_period_R_null_mean")
    b2_ctrl = {"as_is": {"R1": int(R[1]), "R_argmax_over_all_p": int(np.argmax(R[1:]) + 1),
                         "R_max_over_p>=2": int(R[2:].max()), "lag1": t["lag1_R"],
                         "transposition_family_all_R": t["all_R"],
                         "peaks_at_lag1": bool(t["lag1_R"]["max_z"] > t["all_R"]["max_z"]),
                         "plaintext_check": S.decode(C["B2"], letters)[:40]}}
    print("  B2 as is: R(1) =", int(R[1]), "max R(p>=2) =", int(R[2:].max()), "lag1 z =", t["lag1_R"]["max_z"],
          " all_R family max z =", t["all_R"]["max_z"], "p_corr =", t["all_R"]["p_corrected"], flush=True)
    a_s = analyse(b2, r2, {"block": null_block, "iaaft": null_iaaft, "stepwalk": null_stepwalk}, rng,
                  fams=("all_R", "lag1_R"))["tests"]
    b2_ctrl["as_is"]["structure_nulls"] = {nn: {"all_R": v["all_R"], "lag1_R": v["lag1_R"]} for nn, v in a_s.items()}
    print("  B2 as is, structure-preserving nulls:", {nn: (v["all_R"]["max_z"], v["all_R"]["argmax"][0],
                                                         v["all_R"]["p_corrected"]) for nn, v in a_s.items()}, flush=True)
    known = [("period", 19), ("period", 101), ("columnar", 7), ("columnar", 23)]
    b2_ctrl["known"] = []
    for kind, param in known:
        x = apply_transposition(b2, kind, param)
        t = analyse(x, r2, shuffle_only, rng, fams=("all_R", "period_R", "route_R"))["tests"]["shuffle"]
        tset = truth_pairs(n2, kind, param)
        row = {"kind": kind, "param": param,
               "top_member_overlap_with_true_neighbours": round(member_overlap(t["all_R"]["argmax"][0], n2, r2, tset), 3),
               **{f: t[f] for f in ("all_R", "period_R", "route_R")},
               "recovered": bool(t["all_R"]["p_corrected"] < ALPHA and correct_hit(t["all_R"], n2, r2, tset))}
        b2_ctrl["known"].append(row)
        print(f"  B2 {kind} {param}: all_R max z={t['all_R']['max_z']} at {t['all_R']['argmax'][:3]}"
              f" p_corr={t['all_R']['p_corrected']} recovered={row['recovered']}", flush=True)
    # random transpositions of B2
    hits = []
    for kind in ("period", "columnar"):
        for _ in range(N_POWER // 2):
            while True:
                k2, param = random_transposition(rng, n2)
                if k2 == kind:
                    break
            d = detect(apply_transposition(b2, kind, param), r2, rng, truth_pairs(n2, kind, param),
                       shuffle_only, fams=("all_R",))
            hits.append((kind, param, *d["shuffle/all_R"]))
    b2_ctrl["random"] = {kind: {"n": sum(h[0] == kind for h in hits),
                                "frac_significant": round(float(np.mean([h[2] for h in hits if h[0] == kind])), 3),
                                "recovered": round(float(np.mean([h[3] for h in hits if h[0] == kind])), 3)}
                         for kind in ("period", "columnar")}
    print("  B2 random transpositions:", b2_ctrl["random"], flush=True)
    out["B2_controls"] = b2_ctrl
    print(f"   ({time.time() - t0:.0f}s)", flush=True)

    # ---------------------------------------------------------------- power: synthetic book ciphers
    print("== power (synthetic book ciphers of English)", flush=True)
    targets = {"B3": np.asarray(C["B3"], np.int64), "B1_part2": np.asarray(C["B1"][B1_SPLIT:], np.int64),
               "B1": np.asarray(C["B1"], np.int64)}
    power = {}
    nk = {"B3": (618, len(set(C["B3"]))), "B1_part2": (len(targets["B1_part2"]), len(set(targets["B1_part2"].tolist()))),
          "B2": (n2, len(set(C["B2"])))}
    levels = [("table", "B3", 0.0), ("table_ranked", "B3", SKEW_GAMMA), ("table", "B1_part2", 0.0), ("table", "B2", 0.0)]
    for enc, lab, gamma in levels:
        n, k = nk[lab]
        L = tune_L(rng, n, k, gamma)

        def mk(rng, kind, param, n=n, L=L, gamma=gamma):
            x = table_encode(rng, plaintext(rng, n), L, gamma)
            return x if kind == "none" else apply_transposition(x, kind, param)

        power[f"{enc}@{lab}"] = {"key_words_L": L, "gamma": gamma, "target_distinct_ratio": round(k / n, 3),
                                 **power_scenario(f"{enc}@{lab}", rng, n, mk, shuffle_only,
                                                  fams=("all_R", "period_Eq"))}
    # drift encoder matched to B3 (M3 G_scan posterior): case B = letters transposed, then encoded
    acc, _, _ = abc_accepted("B3", targets["B3"])
    gscan = [p for m, p in acc if m == "G_scan"]

    def mk_scan_B(rng, kind, param, n=618):
        let = plaintext(rng, n)
        if kind != "none":
            let = apply_transposition(let, kind, param)
        return scan_encode(rng, let, gscan[int(rng.integers(len(gscan)))])

    def mk_scan_A(rng, kind, param, n=618):
        x = scan_encode(rng, plaintext(rng, n), gscan[int(rng.integers(len(gscan)))])
        return x if kind == "none" else apply_transposition(x, kind, param)

    power["scan@B3_caseB(letters transposed, then drift-encoded)"] = {
        "n_gscan_param_sets": len(gscan),
        **power_scenario("scan@B3 case B", rng, 618, mk_scan_B,
                         {"shuffle": null_shuffle, "iaaft": null_iaaft, "stepwalk": null_stepwalk_fast},
                         n_sims=N_POWER_SCAN)}
    power["scan@B3_caseA(drift-encoded, then numbers transposed)"] = power_scenario(
        "scan@B3 case A", rng, 618, mk_scan_A,
        {"shuffle": null_shuffle, "block": null_block, "stepwalk": null_stepwalk_fast}, n_sims=N_POWER_SCAN)
    out["power"] = power
    print(f"   ({time.time() - t0:.0f}s)", flush=True)

    # ---------------------------------------------------------------- the real ciphers
    print("== B3, B1 part 2, B1", flush=True)
    real = {}
    for lab, c in targets.items():
        acc, counts, source = abc_accepted(lab, c.tolist())
        nulls = {"shuffle": null_shuffle, "block": null_block, "iaaft": null_iaaft, "stepwalk": null_stepwalk,
                 "model": lambda rng, c, k, acc=acc: null_model(rng, acc, c, k)}
        routes = make_routes(len(c))
        a = analyse(c, routes, nulls, rng, keep_profile=True, sizes={"model": MODEL_SIZES})
        for nn in a["tests"]:
            a["tests"][nn].pop("_period_R_null_mean", None)
        real[lab] = {"n": len(c), "distinct": len(set(c.tolist())), "n_routes": len(routes["names"]),
                     "n_periods": len(c) // 2 - 1, "model_null_source": source, "model_null_abc_accepted": counts,
                     "model_null_conditioning": MODEL_STATS.get(len(c)), **a}
        for nn, t in a["tests"].items():
            print(f"  {lab:8s} {nn:7s} " + "  ".join(
                f"{f}: z={t[f]['max_z']:.2f}@{t[f]['argmax'][0]} p={t[f]['p_corrected']:.3f}"
                for f in ("all_R", "period_Eq", "acf", "lag1_R")), flush=True)
    out["real"] = real
    out["runtime_s"] = round(time.time() - t0, 1)
    OUT_JSON.write_text(json.dumps(out, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
    print(f"wrote {OUT_JSON}  ({out['runtime_s']}s)", flush=True)
    write_md(out)


# ============================================================== report
STRUCT_NULLS = ("block", "iaaft", "stepwalk")


def _fmt_member(t):
    a = t["argmax"][0] + (f" (+{t['n_tied'] - 1} tied)" if t["n_tied"] > 1 else "")
    return f"{t['max_z']:.2f} @ {a}"


# Dated notes printed under the report's first line, so that a regenerated report keeps them.
CHANGES = [
    "Regenerated 2026-12-09 with the complete M3 reference tables (all nine build workers: 80006 simulations for B3 and 80018 for B1, where the first run read 71118 and 77795) and the photo-corrected numbering of 2026-12-05 (two letters, at words 640 and 680). The B2 controls, the four table-encoder power rows and every observed statistic are unchanged. The scan power rows and all the nulls of the real ciphers were redrawn, because one random stream runs through the module and the scan rows draw their parameters from the M3 table. First-run values: B3's best period or route z = 2.7–3.1 (corrected p 0.89–0.99); B1 part 2 3.6–4.1 (0.71–0.85); B1 3.9–4.1 (0.57–0.66); B3's ACF family corrected p 0.54 / 0.13 / 0.45 under block / iaaft / stepwalk; case A power 64%–80%; the lag-1 lower-tail p against the drift walk 0.054 (now 0.036). No corrected p crosses 0.05 or 0.01 and no conclusion changes.",
]


def write_md(out):
    st = out["settings"]
    b2 = out["B2_controls"]
    pw = out["power"]
    real = out["real"]
    L = []
    w = L.append
    w("# Transposition test: repeated number bigrams by period and grid route (Z340 method)\n")
    w(f"Run: `NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.transposition_test` ({out['runtime_s'] / 60:.0f} min). "
      "Full numbers: `results/transposition_test.json`. Code: `beale/transposition_test.py`.\n")
    for note in CHANGES:
        w(note + "\n")
    w("## Method\n")
    w("- **Statistic.** R(p) = repeated number bigrams among the pairs (c[i], c[i+p]) (#pairs − #distinct pairs). "
      "A homophonic or book cipher keeps some plaintext bigrams as repeated number pairs at lag 1. A transposition "
      "moves them to its period. This is the statistic that found the Zodiac 340's period 19.")
    w(f"- **Candidate orders.** Periods p = 2…n/2. Grid routes for widths 2…{st['WMAX']}: rows→columns, rows→snake columns, "
      "rows→diagonals and rows→anti-diagonals, each also inverted. 'cols>rows w' undoes a plain columnar transposition "
      "of width w. Routes that mostly keep the original neighbors are dropped. "
      + "; ".join(f"{lab}: {r['n_periods']} periods + {r['n_routes']} routes" for lab, r in real.items()) + ". "
      "Two extra statistics: Eq(p) = #{c[i] = c[i+p]} (doubled letters), and the rank autocorrelation ACF(p), for the "
      "case where numbers were written in a drifting order and then transposed, which would move the drift to the period.")
    w("- **Correction.** Each member is standardized against a calibration null ensemble. The test statistic is the "
      "family maximum, and its p-value is its rank among the maxima of a separate null ensemble "
      f"({st['N_CAL']} + {st['N_NULL']} sequences per null; {st['MODEL_SIZES'][0]} + {st['MODEL_SIZES'][1]} for the model null). "
      "`all_R` is the main family (periods ∪ routes).")
    w("- **Nulls.**")
    w("  - `shuffle`: plain permutation.")
    w(f"  - `block`: blocks of {st['BLOCK']} with a random phase, shuffled.")
    w("  - `iaaft`: the same multiset of numbers with the same autocorrelation spectrum.")
    w("  - `stepwalk`: a drift model. It uses the same multiset of numbers, laid out as a walk whose step "
      "distribution is fitted to the cipher's own steps. For B3 it reproduces the step percentiles and the Pearson "
      "ACF at lags 1–3: 0.62, 0.42, 0.29 in the walk against 0.61, 0.44, 0.31 in B3.")
    w("  - `model`: posterior-predictive simulations of the M3 ABC fit (genuine table/scan encoders and hoax "
      "generators), kept when the serial correlation is within ±0.06 and the distinct ratio within ±0.04 of the cipher's. "
      "Kept by model: " + "; ".join(f"{lab}: " + ", ".join(f"{m} {k}" for m, k in r['model_null_conditioning']['kept_by_model'].items())
                                     for lab, r in real.items()) + ".")
    w("  - `block`, `iaaft` and `stepwalk` are the structure-preserving nulls. `model` reuses numbers more "
      "heavily than B3 does: in a side check its shuffle-level R(1) was about twice B3's. That makes it "
      "conservative for the transposition families, so it is reported but not relied on.\n")

    w("## Controls\n")
    a = b2["as_is"]
    l1 = a["lag1"]
    sn = a.get("structure_nulls", {})
    tf = a["transposition_family_all_R"]
    w(f"**B2 as is** (n = 763, distinct ratio 0.24): R(1) = {a['R1']}. Shuffle mean {l1['null_mean']}, "
      f"z = {l1['max_z']:.1f}. The highest R over all periods is at p = {a['R_argmax_over_all_p']}. "
      f"{'So B2 peaks at lag 1, as it should.' if a['peaks_at_lag1'] else 'B2 does NOT peak at lag 1.'} "
      f"The transposition family (p ≥ 2 and routes) reaches max z = {tf['max_z']:.2f} @ {tf['argmax'][0]}, "
      f"corrected p = {tf['p_corrected']:.3f} against the shuffle null"
      + (f"; against block / iaaft / stepwalk it is "
         + " / ".join(f"{sn[k]['all_R']['p_corrected']:.2f}" for k in STRUCT_NULLS if k in sn) if sn else "")
      + ".")
    if tf["p_corrected"] < ALPHA:
        w("\n**An untransposed genuine cipher can therefore reach nominal corrected significance at some lag.** "
          "In B2 the repeated pairs at that lag are scattered pairs of the encoder's favorite numbers "
          "(7, 10, 20, 52, 140 …), not a repeated phrase. Most likely they come from the favorites changing over "
          "the text, which none of the nulls models. So a corrected p of 0.02–0.05 on its own does not show a "
          "transposition. A real positive should be as strong as the transposed controls below "
          "(z 5–7, p ≤ 0.004), and it should exceed the lag-1 signal.")
    w("")
    w("**B2 with a known transposition** (shuffle null):\n")
    w("| Transposition | max z @ member (all_R) | corrected p | recovered |")
    w("|---|---|---|---|")
    for r in b2["known"]:
        w(f"| {r['kind']} {r['param']} | {_fmt_member(r['all_R'])} | {r['all_R']['p_corrected']:.4f} | {'yes' if r['recovered'] else 'no'} |")
    rr = b2["random"]
    w(f"\nRandom transpositions of B2 (periods 2–{st['PMAX_POWER']}, widths 2–{st['WMAX']}): "
      f"recovered {rr['period']['recovered']:.0%} of {rr['period']['n']} periods and "
      f"{rr['columnar']['recovered']:.0%} of {rr['columnar']['n']} columnar transpositions at the right place "
      f"(corrected p < {st['ALPHA']}, smaller per-cipher ensembles of {st['P_CAL']} + {st['P_NULL']}).\n")

    w("**Power on synthetic book ciphers of English.** Plaintext and key are random windows of period prose. "
      "In the `table` rows each letter is encoded by a uniformly chosen key word with that initial, and the "
      "key length is tuned so the distinct ratio matches the target. `table_ranked` weights the r-th key word "
      f"with that initial by exp(−{SKEW_GAMMA}·r), a B2-like preference for early words. It needs a longer key, "
      "and its reuse is less concentrated, which matches B3 better: its chance repeat count R(1) under a shuffle "
      "is closer to B3's (see the 'chance R(1)' column). The `scan` rows use M3's G_scan encoder "
      "with B3's ABC-posterior parameters. Each cell is the share of ciphers with corrected p < 0.05 whose top "
      "member is the true period or route. The FP column is the share of untransposed ciphers with "
      f"corrected p < 0.05. {st['N_POWER']} ciphers per cell ({st['N_POWER_SCAN']} for scan).\n")
    b3r = out["real"]["B3"]["tests"]["shuffle"]["lag1_R"]
    w(f"For reference, B3 has distinct ratio 0.43, top-10 share 0.14, serial correlation 0.62 and chance R(1) = "
      f"{b3r['null_mean']}. B1 part 2 has 0.68, 0.15, 0.33 and {out['real']['B1_part2']['tests']['shuffle']['lag1_R']['null_mean']}.\n")
    w("| Scenario | n | distinct | top-10 share | ser. corr | chance R(1) | in-order lag-1 z | null / family | FP | power: period | power: columnar |")
    w("|---|---|---|---|---|---|---|---|---|---|---|")
    for name, sc in pw.items():
        keys = [k for k in sc["none"] if "/" in k]
        for i, k in enumerate(keys):
            head = (f"| {name} | {sc['n']} | {sc['mean_distinct_ratio']:.2f} | {sc['mean_top10_share']:.2f} | "
                    f"{sc['mean_serial_corr']:.2f} | {sc['mean_shuffle_R1']:.1f} | "
                    f"{sc['untransposed_lag1_z_mean']:.1f} ± {sc['untransposed_lag1_z_sd']:.1f} ")
            if i:
                head = "| | | | | | | "
            w(head + f"| {k} | {sc['none'][k]['frac_significant']:.2f} | {sc['period'][k]['power_correct_location']:.2f} | "
              f"{sc['columnar'][k]['power_correct_location']:.2f} |")
    w("")

    w("## Results\n")
    w("Each cell gives the family max z @ member, then the corrected p (rank among the null maxima). "
      "The lag-1 column compares the observed R(1) with the null mean and gives the lower-tail p.\n")
    w("| Cipher | Null | all_R (periods + routes) | p | period_Eq | p | rank ACF | p | lag-1 R: obs / null mean (p_low) |")
    w("|---|---|---|---|---|---|---|---|---|")
    for lab, r in real.items():
        for i, (nn, t) in enumerate(r["tests"].items()):
            c0 = f"{lab} (n={r['n']}, {r['distinct']} distinct)" if i == 0 else ""
            l1 = t["lag1_R"]
            w(f"| {c0} | {nn} | {_fmt_member(t['all_R'])} | {t['all_R']['p_corrected']:.3f} | "
              f"{_fmt_member(t['period_Eq'])} | {t['period_Eq']['p_corrected']:.3f} | "
              f"{_fmt_member(t['acf'])} | {t['acf']['p_corrected']:.3f} | "
              f"{l1['observed']} / {l1['null_mean']} ({l1['p_lower']:.3f}) |")
    w("")
    for line in VERDICT(out):
        w(line)
    OUT_MD.write_text("\n".join(L) + "\n")
    print(f"wrote {OUT_MD}")


def _floor2(x):
    """x rounded down to two decimals, so that a sentence saying 'at least' stays true."""
    return floor(x * 100 + 1e-9) / 100


def VERDICT(out):
    """Verdict and caveats, derived from the numbers."""
    real, pw = out["real"], out["power"]
    fams = ("all_R", "period_Eq", "acf")
    hits = []
    for lab, r in real.items():
        for f in fams:
            ps = {nn: r["tests"][nn][f]["p_corrected"] for nn in r["tests"]}
            if all(ps[nn] < ALPHA for nn in STRUCT_NULLS):
                hits.append((lab, f, ps, r["tests"]["stepwalk"][f]))
    tb3 = pw["table@B3"]
    k = "shuffle/all_R"
    pwr3 = (tb3["period"][k]["power_correct_location"], tb3["columnar"][k]["power_correct_location"])
    tr3 = pw["table_ranked@B3"]
    pwr3r = (tr3["period"][k]["power_correct_location"], tr3["columnar"][k]["power_correct_location"])
    tb2 = pw["table@B2"]
    pwr2 = (tb2["period"][k]["power_correct_location"], tb2["columnar"][k]["power_correct_location"])
    tb1 = pw["table@B1_part2"]
    pwr1 = (tb1["period"][k]["power_correct_location"], tb1["columnar"][k]["power_correct_location"])
    caseA = pw["scan@B3_caseA(drift-encoded, then numbers transposed)"]
    caseB = pw["scan@B3_caseB(letters transposed, then drift-encoded)"]
    L = ["## Verdict\n"]
    if hits:
        L.append("Families that beat the corrected null under every structure-preserving null:")
        for lab, f, ps, t in hits:
            L.append(f"- {lab} {f}: max z {t['max_z']} @ {t['argmax'][:3]}, corrected p {ps}")
    else:
        b3a = {nn: real["B3"]["tests"][nn]["all_R"] for nn in STRUCT_NULLS}
        L.append("**No period or grid route beats the corrected, structure-preserving null in B3, B1 part 2 or "
                 "B1.** The same holds for the Eq and rank-ACF families. The only significant entry in the "
                 "table is B3's ACF under the plain shuffle, at lag 2. That is B3's known drift, and it vanishes "
                 "under the nulls that keep drift. "
                 f"B3's best period or route reaches z = {min(t['max_z'] for t in b3a.values()):.1f}–"
                 f"{max(t['max_z'] for t in b3a.values()):.1f}. That is below the typical null maximum of "
                 f"{min(t['null_max_mean'] for t in b3a.values()):.1f}–{max(t['null_max_mean'] for t in b3a.values()):.1f} "
                 f"(corrected p {min(t['p_corrected'] for t in b3a.values()):.2f}–{max(t['p_corrected'] for t in b3a.values()):.2f}). "
                 f"B1 part 2 and B1 also have corrected p ≥ {_floor2(min(t['all_R']['p_corrected'] for lab in ('B1_part2', 'B1') for t in real[lab]['tests'].values())):.2f} under every null.")
    L.append("")
    L.append(f"**This null result is weak evidence for the repeated-bigram test, because the test has little power at "
             f"B3's and B1's reuse levels.** With 618 numbers at B3's distinct ratio (0.43), an English book cipher "
             f"transposed with a known period or columnar width is found in only {pwr3[0]:.0%} / {pwr3[1]:.0%} of "
             f"cases (period / columnar) with uniform homophones, and in {pwr3r[0]:.0%} / {pwr3r[1]:.0%} with the "
             f"ranked encoder, whose chance repeat level is closer to B3's. The false-positive rate is "
             f"{tb3['none'][k]['frac_significant']:.0%} (nominal 5%, 40 trials), so power at B3's level is "
             f"indistinguishable from chance. At B2's reuse level (0.24) the figures are {pwr2[0]:.0%} / {pwr2[1]:.0%}, "
             f"and B2 itself, transposed, is recovered (see Controls). At B1 part 2's level (314 numbers, 0.68) they "
             f"are {pwr1[0]:.0%} / {pwr1[1]:.0%}, so the test is blind there. Even untransposed, a B3-level table "
             f"cipher shows its lag-1 language signal at only z ≈ {tb3['untransposed_lag1_z_mean']:.1f} "
             f"(ranked: {tr3['untransposed_lag1_z_mean']:.1f}). After a transposition that signal is spread over "
             "~600 candidate orders. "
             "The bigram method cannot exclude a transposition layer in B3 or B1.")
    L.append("")
    kA = "block/acf"
    b3acf = out["real"]["B3"]["profile"]["ACF"]
    b3t = out["real"]["B3"]["tests"]
    acf_ps = " / ".join(f"{b3t[nn]['acf']['p_corrected']:.2f}" for nn in STRUCT_NULLS)
    acf_ok = all(b3t[nn]["acf"]["p_corrected"] >= ALPHA for nn in STRUCT_NULLS)
    L.append("**The ACF scan is the stronger check for one sub-case: a drift encoder whose numbers were "
             "transposed afterwards (case A).** For such a cipher the rank-ACF family finds the true period or "
             f"route in {caseA['period'][kA]['power_correct_location']:.0%} / "
             f"{caseA['columnar'][kA]['power_correct_location']:.0%} of cases (block null; stepwalk null "
             f"{caseA['period']['stepwalk/acf']['power_correct_location']:.0%} / "
             f"{caseA['columnar']['stepwalk/acf']['power_correct_location']:.0%}). B3's rank ACF decays from lag 1 "
             f"({', '.join(f'{v:.2f}' for v in b3acf[1:6])} at lags 1–5). "
             + (f"No later lag stands out: the corrected p for the ACF family is {acf_ps} under block / iaaft / "
                f"stepwalk, and its largest value is at {b3t['block']['acf']['argmax'][0]}. "
                "So B3's drift was most likely produced in the order we read it. Case A is disfavored for the "
                "periods and routes scanned, though not excluded, given "
                f"{min(caseA[kk][nn + '/acf']['power_correct_location'] for kk in ('period', 'columnar') for nn in ('block', 'stepwalk')):.0%}–"
                f"{max(caseA[kk][nn + '/acf']['power_correct_location'] for kk in ('period', 'columnar') for nn in ('block', 'stepwalk')):.0%} power. "
                if acf_ok else
                f"The ACF family reaches corrected p {acf_ps} under block / iaaft / stepwalk; see the table. ")
             + "If there is a transposition, it was applied to the letters before encoding (case B). There the "
             f"bigram test's power is {caseB['period']['shuffle/all_R']['power_correct_location']:.0%} / "
             f"{caseB['columnar']['shuffle/all_R']['power_correct_location']:.0%} (shuffle null) and "
             f"{caseB['period']['stepwalk/all_R']['power_correct_location']:.0%} / "
             f"{caseB['columnar']['stepwalk/all_R']['power_correct_location']:.0%} (stepwalk null), so it is "
             "essentially blind.")
    L.append("")
    b3 = out["real"]["B3"]["tests"]
    L.append(f"**A side observation, which is not about transposition.** B3's in-order R(1) is "
             f"{b3['shuffle']['lag1_R']['observed']}: two pairs of consecutive numbers each occur twice, (181, 203) and (89, 96). The expected values are "
             f"{b3['shuffle']['lag1_R']['null_mean']} for a shuffle (lower-tail p {b3['shuffle']['lag1_R']['p_lower']:.2f}), "
             f"{b3['iaaft']['lag1_R']['null_mean']} for iaaft (p {b3['iaaft']['lag1_R']['p_lower']:.3f}), "
             f"{b3['stepwalk']['lag1_R']['null_mean']} for the step-matched drift walk (p {b3['stepwalk']['lag1_R']['p_lower']:.3f}) "
             f"and {b3['model']['lag1_R']['null_mean']} for the M3 generators matched to B3's drift and reuse "
             f"(p {b3['model']['lag1_R']['p_lower']:.3f}; mostly H_walk). Untransposed synthetic encodings of English "
             f"show lag-1 excesses of z ≈ {tb3['untransposed_lag1_z_mean']:.1f} (table) and "
             f"{caseB['untransposed_lag1_z_mean']:.1f} (G_scan). So whatever produced B3 almost never reused a pair "
             "of consecutive numbers, fewer times even than drift alone predicts. This is a constraint on any "
             "generating model, whether genuine or hoax. It is one statistic chosen after the fact, so treat it as a lead, "
             "not a result.")
    L.append("")
    L.append("## Caveats\n")
    L.append("- **Power.** This is the main caveat; see the power table. The verdict above is "
             "'nothing detectable', not 'no transposition'.")
    L.append("- **Synthetic encoders.** Two homophone rules bracket B3's reuse. Uniform choice is more "
             f"concentrated than B3 (chance R(1) {tb3['mean_shuffle_R1']:.1f} against B3's "
             f"{out['real']['B3']['tests']['shuffle']['lag1_R']['null_mean']}). Rank-weighted choice "
             f"({tr3['mean_shuffle_R1']:.1f}) is closer. Both give power near the false-positive rate. The signal "
             "depends on how often the same pair of words is reused for the same pair of letters, and B3 reuses "
             "little, so a different realistic encoder is unlikely to change this. The scan scenarios use M3's "
             "G_scan posterior, which matches B3's distinct ratio and serial correlation only loosely (see the table).")
    L.append("- **Transposition types.** Only periodic (decimation) and unkeyed grid routes are covered. A keyed "
             "columnar transposition (columns in a secret order), a route with a short key, or a "
             "transposition of B1's alphabet-walk part with its other part would put plaintext neighbors at "
             "irregular offsets that no single period or route collects.")
    L.append("- **Discreteness.** B3's per-lag repeat counts are about 4 under the null, and B1 part 2's under 1. "
             "z values of single members are coarse, and ties are common. The corrected p-values come from the "
             "null maxima and remain valid.")
    L.append("- **Nulls.** `model` is conservative (see Method), and `block` hides signal at lags under 20. "
             "`stepwalk` and `iaaft` are the most relevant nulls for B3.")
    return L


if __name__ == "__main__":
    if "--md" in sys.argv:
        write_md(json.loads(OUT_JSON.read_text()))
    else:
        main()
