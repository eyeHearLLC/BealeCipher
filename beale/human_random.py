"""M8.5: human random-generation battery for B1 part 2 and B3.

Do B1 part 2 and B3 carry the known signatures of people producing "random" numbers (Towse & Neil 1998;
Ginsburg & Karpiuk 1994; Evans 1978; Wagenaar 1972; Angelike & Musch 2024/2025; Beber & Scacco 2012; Data
Colada 77), as opposed to a genuine encoder looking letters up in a key?

The pre-registration (indices, streams, signs, composite, threshold, positive control) is in
results/human_random.md section 1 and mirrored in PRIMARY / ALPHA below; it was written before any index
was computed on B1 part 2 or B3.

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.human_random validate  # implementations vs published values
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.human_random bench     # benchmark replicates (cached)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.human_random run       # battery on B2, B1p1, B1p2, B3
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.human_random nested    # optional eps/delta/beta variant of F
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.human_random posthoc   # post hoc decomposition and reduced composites
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.human_random tables    # markdown tables for the report
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/human_random.py realhuman  # real A&M human data (needs data/raw/osf_human_random/)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.human_random all       # everything except tables (~5 min)

Output: results/human_random.json; replicate caches in data/derived/human_random/.
Existing modules are only imported (b3_fabrication_model posteriors and simulators, b1_fabrication_model,
stats.load_ciphers); their behavior is unchanged.
"""
import os

os.environ.setdefault("NUMBA_NUM_THREADS", "2")

import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
from numba import njit  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402

CACHE = ROOT / "data/derived/human_random"
OUT_JSON = ROOT / "results/human_random.json"
C = S.load_ciphers()
# Project convention (coordinator, 2026-12-04): B1 part 1 = B1[:206], part 2 = B1[206:] (314 numbers, as in M7 and
# b3_fabrication_model). The pre-registration first used the b1_two_part change point (B1[:207] / B1[207:]); those
# are kept as boundary-sensitivity targets (*_207).
TARGETS = {"B2": np.array(C["B2"], np.int64),
           "B1p1": np.array(C["B1"][:206], np.int64), "B1p1_207": np.array(C["B1"][:207], np.int64),
           "B1p2": np.array(C["B1"][206:], np.int64), "B1p2_207": np.array(C["B1"][207:], np.int64),
           "B3": np.array(C["B3"], np.int64)}
FIT_TAG = {"B3": "B3", "B1p2": "B1p2", "B1p2_207": "B1p2"}  # posterior fitted to B3 / to B1[206:]
ORDER = ("B2", "B1p1", "B1p1_207", "B1p2", "B1p2_207", "B3")
ALPHA_FAMILY = 0.01  # acceptance rule: family-wise alpha = 0.01

# ============================================================================ index definitions
CAT = ["phi2", "phi3", "phi4", "phi5", "phi6", "phi7", "rg_mean", "rg_median", "rg_mode", "coupon", "R",
       "rng", "rng2", "H2", "H3", "cH1", "cH2", "tpi", "adj", "adj_up", "adj_down", "runs",
       "disp10", "disp20", "disp50"]
RAW = ["phi2", "phi3", "phi4", "phi5", "phi6", "phi7", "rg_mean", "rg_median", "adj", "tpi", "runs",
       "bs_rep", "bs_adj", "bs_dist", "bs_rep_distinct", "bs_adj_distinct", "bs_dist_distinct",
       "ld_chi2", "af", "af_excess"]
STREAMS = ["last", "hund", "bins"]
NAMES = [f"{s}.{i}" for s in STREAMS for i in CAT] + [f"raw.{i}" for i in RAW]
NIDX = len(NAMES)
IX = {n: j for j, n in enumerate(NAMES)}
NCAT, NRAW = len(CAT), len(RAW)

# Pre-registered primary composite (results/human_random.md section 1.7): (index, human-direction sign)
PRIMARY = [("last.phi2", -1), ("last.phi3", -1), ("last.phi4", -1), ("last.rg_median", +1),
           ("last.coupon", -1), ("last.adj", +1), ("last.rng", +1), ("last.H3", -1), ("last.disp20", -1),
           ("raw.bs_rep", -1), ("raw.bs_adj", +1)]
PRIM_IDX = np.array([IX[n] for n, _ in PRIMARY])
PRIM_SIGN = np.array([s for _, s in PRIMARY], float)
ALPHA_PER_TARGET = 0.005  # family-wise 0.01 over the two targets (B1 part 2, B3); must hold vs both genuine benchmarks
# Human direction for every index that has one (section 1.6); 0 = no pre-registered direction
HUMAN_SIGN = {"phi2": -1, "phi3": -1, "phi4": -1, "phi5": -1, "phi6": -1, "phi7": -1, "rg_mean": +1,
              "rg_median": +1, "rg_mode": +1, "coupon": -1, "R": -1, "rng": +1, "rng2": +1, "H2": -1, "H3": -1,
              "cH1": -1, "cH2": -1, "tpi": 0, "adj": +1, "adj_up": +1, "adj_down": +1, "runs": 0,
              "disp10": -1, "disp20": -1, "disp50": -1}
RAW_SIGN = {"bs_rep": -1, "bs_adj": +1, "bs_dist": -1, "bs_rep_distinct": -1, "bs_adj_distinct": +1,
            "bs_dist_distinct": -1, "af_excess": -1}
OVERLAP = {"raw.phi2", "raw.phi3", "raw.phi4", "raw.phi5", "raw.phi6", "raw.phi7", "raw.rg_mean",
           "raw.rg_median", "raw.ld_chi2", "raw.af", "raw.af_excess"}


@njit(cache=True)
def _H(c, tot):
    h = 0.0
    for v in c:
        if v > 0:
            p = v / tot
            h -= p * np.log2(p)
    return h


@njit(cache=True)
def _phi_rg(s, K, out, o):
    """phi2..phi7 (kappa-normalized repetition at distance 1..6, x100) and repetition-gap mean/median/mode
    into out[o:o+9]. s in 0..K-1."""
    N = len(s)
    cnt = np.zeros(K, np.int64)
    for v in s:
        cnt[v] += 1
    r0 = 0.0
    for v in range(K):
        r0 += cnt[v] * (cnt[v] - 1)
    r0 /= N * (N - 1.0)
    for d in range(1, 7):
        m = 0
        for i in range(N - d):
            if s[i] == s[i + d]:
                m += 1
        rd = m / (N - d)
        out[o + d - 1] = 100.0 * (rd - r0) / (1.0 - r0) if r0 < 1.0 else 0.0
    last = np.full(K, -1, np.int64)
    gaps = np.empty(N, np.int64)
    ng = 0
    for i in range(N):
        v = s[i]
        if last[v] >= 0:
            gaps[ng] = i - last[v]
            ng += 1
        last[v] = i
    if ng > 0:
        g = np.sort(gaps[:ng])
        out[o + 6] = g.mean()
        out[o + 7] = 0.5 * (g[(ng - 1) // 2] + g[ng // 2])
        best, bestc, cur, curc = g[0], 0, g[0], 0
        for x in g:
            if x == cur:
                curc += 1
            else:
                cur, curc = x, 1
            if curc > bestc:
                best, bestc = cur, curc
        out[o + 8] = best
    return cnt


@njit(cache=True)
def _seq_shape(a, out, o):
    """turning-point index, adjacency (+-1 steps; combined, up, down), ascending-run variance."""
    N = len(a)
    tp = 0
    for i in range(1, N - 1):
        if (a[i] > a[i - 1] and a[i] > a[i + 1]) or (a[i] < a[i - 1] and a[i] < a[i + 1]):
            tp += 1
    out[o] = 100.0 * tp / (2.0 * (N - 2) / 3.0)
    up = 0
    dn = 0
    for i in range(N - 1):
        d = a[i + 1] - a[i]
        if d == 1:
            up += 1
        elif d == -1:
            dn += 1
    out[o + 1] = 100.0 * (up + dn) / (N - 1)
    out[o + 2] = 100.0 * up / (N - 1)
    out[o + 3] = 100.0 * dn / (N - 1)
    lens = np.empty(N, np.int64)
    nl = 0
    ln = 1
    for i in range(1, N):
        if a[i] > a[i - 1]:
            ln += 1
        else:
            lens[nl] = ln
            nl += 1
            ln = 1
    lens[nl] = ln
    nl += 1
    out[o + 4] = lens[:nl].astype(np.float64).var()


@njit(cache=True)
def cat_indices(s, K, out, o):
    """All categorical-stream indices of CAT into out[o:o+NCAT]."""
    N = len(s)
    cnt = _phi_rg(s, K, out, o)
    # coupon over the alternatives that occur
    ku = 0
    for v in range(K):
        if cnt[v] > 0:
            ku += 1
    seen = np.zeros(K, np.uint8)
    ns = 0
    ln = 0
    tot = 0
    nsets = 0
    for i in range(N):
        ln += 1
        if seen[s[i]] == 0:
            seen[s[i]] = 1
            ns += 1
        if ns == ku:
            tot += ln
            nsets += 1
            ln = 0
            ns = 0
            seen[:] = 0
    out[o + 9] = tot / nsets if nsets > 0 else N + 1.0
    H1 = _H(cnt, N)
    out[o + 10] = 100.0 * (1.0 - H1 / np.log2(K))
    for lag in (1, 2):
        M = np.zeros((K, K))
        for i in range(N - lag):
            M[s[i], s[i + lag]] += 1
        num = 0.0
        den = 0.0
        for i in range(K):
            r = 0.0
            for j in range(K):
                if M[i, j] > 0:
                    num += M[i, j] * np.log(M[i, j])
                r += M[i, j]
            if r > 0:
                den += r * np.log(r)
        out[o + 10 + lag] = num / den if den > 0 else np.nan
    d2 = np.zeros(K * K, np.int64)
    for i in range(N - 1):
        d2[s[i] * K + s[i + 1]] += 1
    d3 = np.zeros(K * K * K, np.int64)
    for i in range(N - 2):
        d3[(s[i] * K + s[i + 1]) * K + s[i + 2]] += 1
    H2 = _H(d2, N - 1)
    H3 = _H(d3, N - 2)
    out[o + 13] = H2
    out[o + 14] = H3
    out[o + 15] = H2 - H1
    out[o + 16] = H3 - H2
    _seq_shape(s, out, o + 17)
    # window dispersion: mean over alternatives of var(count in window) / (w p (1 - p))
    for jw, w in enumerate((10, 20, 50)):
        W = N // w
        if W < 2:
            out[o + 22 + jw] = np.nan
            continue
        acc = 0.0
        na = 0
        for v in range(K):
            p = cnt[v] / N
            if p <= 0.0 or p >= 1.0:
                continue
            c = np.zeros(W)
            for b in range(W):
                for i in range(b * w, (b + 1) * w):
                    if s[i] == v:
                        c[b] += 1
            m = c.mean()
            var = ((c - m) ** 2).sum() / (W - 1)
            acc += var / (w * p * (1 - p))
            na += 1
        out[o + 22 + jw] = acc / na if na > 0 else np.nan


@njit(cache=True)
def _dense(x):
    """dense codes 0..K-1 for raw values, and K."""
    o = np.argsort(x, kind="mergesort")
    code = np.empty(len(x), np.int64)
    k = -1
    prev = -1
    for j in o:
        if x[j] != prev:
            k += 1
            prev = x[j]
        code[j] = k
    return code, k + 1


@njit(cache=True)
def _bs(x, out, o):
    """Beber-Scacco last-two-digit pairs among numbers >= 10: observed share minus the expectation under
    random re-pairing of units with the observed tens digits (x100: percentage points)."""
    m = np.zeros(10)
    n = np.zeros(10)
    rep = 0
    adj = 0
    N = 0
    for v in x:
        if v < 10:
            continue
        t = (v // 10) % 10
        u = v % 10
        m[t] += 1
        n[u] += 1
        N += 1
        if t == u:
            rep += 1
        elif abs(t - u) == 1:
            adj += 1
    if N == 0:
        out[o] = np.nan
        out[o + 1] = np.nan
        out[o + 2] = np.nan
        return
    erep = 0.0
    eadj = 0.0
    for t in range(10):
        erep += m[t] * n[t]
        if t > 0:
            eadj += m[t] * n[t - 1]
        if t < 9:
            eadj += m[t] * n[t + 1]
    erep /= N * N
    eadj /= N * N
    out[o] = 100.0 * (rep / N - erep)
    out[o + 1] = 100.0 * (adj / N - eadj)
    out[o + 2] = 100.0 * ((N - rep - adj) / N - (1.0 - erep - eadj))


@njit(cache=True)
def raw_indices(x, out, o):
    N = len(x)
    code, K = _dense(x)
    _phi_rg(code, K, out, o)  # writes o..o+8; rg_mode at o+8 is overwritten below
    tmp = np.empty(5)
    _seq_shape(x, tmp, 0)
    out[o + 8] = tmp[1]   # adj (+-1 steps between consecutive numbers)
    out[o + 9] = tmp[0]   # tpi
    out[o + 10] = tmp[4]  # runs
    _bs(x, out, o + 11)
    xd = np.unique(x)
    _bs(xd, out, o + 14)
    ld = np.zeros(10)
    for v in x:
        ld[v % 10] += 1
    e = N / 10.0
    out[o + 17] = ((ld - e) ** 2 / e).sum()
    # average frequency (Data Colada 77) and its expectation when last digits are shuffled across numbers
    cntK = np.zeros(K)
    for c in code:
        cntK[c] += 1
    af = (cntK ** 2).sum() / N
    gc, G = _dense(x // 10)
    mg = np.zeros(G)
    for c in gc:
        mg[c] += 1
    q = (ld * (ld - 1)).sum() / (N * (N - 1.0))
    eaf = 1.0 + q * (mg * (mg - 1)).sum() / N
    out[o + 18] = af
    out[o + 19] = af - eaf


@njit(cache=True)
def streams(x):
    N = len(x)
    last = x % 10
    hund = np.minimum(x // 100, 9)
    srt = np.sort(x)
    edges = np.empty(9, np.int64)
    for k in range(1, 10):
        edges[k - 1] = srt[min(N - 1, (k * N) // 10)]
    bins = np.empty(N, np.int64)
    for i in range(N):
        b = 0
        for k in range(9):
            if x[i] >= edges[k]:
                b += 1
        bins[i] = b
    return last, hund, bins


@njit(cache=True)
def seq_indices(x):
    out = np.full(NIDX, np.nan)
    last, hund, bins = streams(x)
    cat_indices(last, 10, out, 0)
    cat_indices(hund, 10, out, NCAT)
    cat_indices(bins, 10, out, 2 * NCAT)
    raw_indices(x, out, 3 * NCAT)
    return out


@njit(cache=True)
def batch_indices(X):
    B = X.shape[0]
    R = np.empty((B, NIDX))
    for b in range(B):
        R[b] = seq_indices(X[b])
    return R


@njit(cache=True)
def batch_ragged(flat, offs):
    B = len(offs) - 1
    R = np.empty((B, NIDX))
    for b in range(B):
        R[b] = seq_indices(flat[offs[b]:offs[b + 1]])
    return R


@njit(cache=True)
def shuffle_indices(x, nperm, seed):
    np.random.seed(seed)
    R = np.empty((nperm, NIDX))
    y = x.copy()
    for b in range(nperm):
        np.random.shuffle(y)
        R[b] = seq_indices(y)
    return R


@njit(cache=True)
def digit_stream_indices(D, K):
    """categorical indices for pure digit streams (rows of D, values 0..K-1)."""
    B = D.shape[0]
    R = np.empty((B, NCAT))
    for b in range(B):
        cat_indices(D[b], K, R[b], 0)
    return R


# ============================================================================ human RNG model (Angelike & Musch 2025)
AM_MEANS = (-0.41, -0.32, 0.77)  # repetition eps, distance delta, log-gap cycling beta (group means)
AM_SDS = (1.48, 0.69, 0.37)      # between-person SDs


@njit(cache=True)
def _am_step(prev, g, eps, dlt, beta, K, grid, allow0, wbuf):
    tot = 0.0
    for i in range(K):
        if not allow0 and i == 0:
            wbuf[i] = 0.0
            continue
        z = beta * np.log(g[i])
        if prev >= 0:
            if i == prev:
                z += eps
            if grid:  # digits 1..9 on a 3x3 keypad (index i = digit - 1)
                r1, c1 = i // 3, i % 3
                r0, c0 = prev // 3, prev % 3
                z += dlt * np.sqrt((r1 - r0) ** 2 + (c1 - c0) ** 2)
            else:     # digits 0..9 on a line, distance in thirds so its range (0-3) matches the keypad's (0-2.83)
                z += dlt * abs(i - prev) / 3.0
        wbuf[i] = np.exp(z)
        tot += wbuf[i]
    u = np.random.random() * tot
    acc = 0.0
    for i in range(K):
        acc += wbuf[i]
        if u <= acc and wbuf[i] > 0:
            return i
    for i in range(K - 1, -1, -1):
        if wbuf[i] > 0:
            return i
    return K - 1


@njit(cache=True)
def am_sequences(B, n, K, grid, P, seed):
    """B digit sequences from the softmax repetition/distance/log-gap model; P (B, 3) per-sequence parameters."""
    np.random.seed(seed)
    D = np.empty((B, n), np.int64)
    wbuf = np.empty(K)
    for b in range(B):
        g = np.ones(K)
        prev = -1
        for t in range(n):
            i = _am_step(prev, g, P[b, 0], P[b, 1], P[b, 2], K, grid, True, wbuf)
            for j in range(K):
                g[j] += 1.0
            g[i] = 1.0
            D[b, t] = i
            prev = i
    return D


@njit(cache=True)
def human_layer(X, P, seed):
    """Positive control / nested variant: a digit habit on top of a sequence. At each position the writer's
    proposed number keeps its last digit with probability w(d)/max w, where w(d) = exp(eps [d = previous last digit]
    + delta |d - previous|/3 + beta log gap_d) (A&M 2025 terms); otherwise the last digit is redrawn from
    w(d)/sum w, keeping floor(x/10). With uniform proposals the result is exactly the A&M softmax; with eps = delta
    = beta = 0 every number is kept, so the family nests the unmodified sequence. P (B, 3) parameters per row.
    (First version redrew every digit, which does not nest F at lambda = 0; replaced before results were read.)"""
    np.random.seed(seed)
    B, n = X.shape
    Y = np.empty_like(X)
    wbuf = np.empty(10)
    for b in range(B):
        g = np.ones(10)
        prev = -1
        for t in range(n):
            pre = X[b, t] // 10
            d0 = X[b, t] % 10
            allow0 = pre > 0
            tot = 0.0
            wmax = 0.0
            for i in range(10):
                if not allow0 and i == 0:
                    wbuf[i] = 0.0
                    continue
                z = P[b, 2] * np.log(g[i])
                if prev >= 0:
                    if i == prev:
                        z += P[b, 0]
                    z += P[b, 1] * abs(i - prev) / 3.0
                wbuf[i] = np.exp(z)
                tot += wbuf[i]
                if wbuf[i] > wmax:
                    wmax = wbuf[i]
            if np.random.random() * wmax < wbuf[d0]:
                i = d0
            else:
                u = np.random.random() * tot
                acc = 0.0
                i = 9
                for j in range(10):
                    acc += wbuf[j]
                    if u <= acc and wbuf[j] > 0:
                        i = j
                        break
            for j in range(10):
                g[j] += 1.0
            g[i] = 1.0
            Y[b, t] = pre * 10 + i
            prev = i
    return Y


def am_params(rng, B, scale=1.0, individual=True):
    M = np.array(AM_MEANS) * scale
    if not individual:
        return np.tile(M, (B, 1))
    return M + rng.standard_normal((B, 3)) * np.array(AM_SDS) * scale


# ============================================================================ benchmarks
def _cache(name):
    CACHE.mkdir(parents=True, exist_ok=True)
    return CACHE / name


def g_b2r(n, B, seed):
    """B2's encoder resampled: English letters from the period corpus; each letter -> a number drawn from the
    numbers B2 used for it (with B2's frequencies); q (absent from B2) -> DoI words with that initial; z (absent
    from both) -> the nearest letter's pool (y)."""
    from beale.b2_plaintext import LETTERS as B2L
    from beale.m3_models import LETTERS as ENG
    let, _ = S.load_doi()
    pools = []
    for c in range(26):
        ch = chr(97 + c)
        p = [x for x, l in zip(C["B2"], B2L) if l == ch]
        if not p:
            p = [k for k, v in let.items() if v == ch and k <= 1312]
        pools.append(np.array(p, np.int64))
    for c in range(26):  # a letter with no DoI word either (z): nearest letter that has a pool (as _subst in b3 model)
        if len(pools[c]) == 0:
            pools[c] = next(pools[c2] for c2 in sorted(range(26), key=lambda c2: abs(c2 - c)) if len(pools[c2]))
    flat = np.concatenate(pools)
    offs = np.concatenate([[0], np.cumsum([len(p) for p in pools])])
    rng = np.random.default_rng(seed)
    X = np.empty((B, n), np.int64)
    for b in range(B):
        p0 = int(rng.integers(0, len(ENG) - n - 1))
        L = ENG[p0:p0 + n].astype(np.int64)
        u = rng.random(n)
        X[b] = flat[offs[L] + (u * (offs[L + 1] - offs[L])).astype(np.int64)]
    return X


def posterior_TH(tag, model, n_draws=2000, seed=11):
    """Re-create the posterior of `model` (b3_fabrication_model, MAIN set) for target `tag` from the cached prior
    tables and importance-sampling draws, exactly as analyze_target does (eps 2.5, widened until ESS >= 100),
    and resample n_draws parameter rows by weight."""
    f = _cache(f"post_{tag}_{model}_{n_draws}.npy")
    if f.exists():
        return np.load(f)
    from beale import b3_fabrication_model as BF
    if tag == "B3":
        obs_c, Nref, Nis, Lmax = BF.B3, BF.N_REF, BF.N_IS, 2000
    else:
        obs_c, Nref, Nis, Lmax = BF.B1P2, BF.N_REF // 2, BF.N_IS // 2, 3500
    n = len(obs_c)
    obs = BF.stat_vec(np.asarray(obs_c, np.int64))
    key = (tag,)
    if key not in _ABC:
        tables = {m: BF.build_table(m, Nref, n, seed=1000 + 17 * list(BF.MODELS).index(m), Lmax=Lmax, tag=tag)
                  for m in BF.MAIN}
        abc = BF.Abc(tables, obs, BF.FIT_IDX)
        _ABC[key] = (tables, abc, abc.dist(obs))
    tables, abc, d = _ABC[key]
    i = BF.MAIN.index(model)
    loc, _ = abc.nearest_of(d, i, 2000)
    U, TH, X, w = BF.is_draws(model, tables[model][0][loc], Nis, n, Lmax, tag,
                              seed=5000 + 17 * list(BF.MODELS).index(model), abc=abc, obs=obs)
    D = abc.dist_X(X, obs)
    eps = 2.5
    acc = np.where(D < eps)[0]
    while (len(acc) == 0 or BF.is_evidence(D, w, eps)[3] < 100) and eps < 6:
        eps += 0.25
        acc = np.where(D < eps)[0]
    wa = w[acc] / w[acc].sum()
    rng = np.random.default_rng(seed)
    pick = acc[rng.choice(len(acc), n_draws, p=wa)]
    np.save(f, TH[pick])
    meta = {"eps": eps, "n_accepted": int(len(acc)), "ESS": BF.is_evidence(D, w, eps)[3],
            "posterior_median": {p: float(np.median(TH[pick][:, j])) for j, p in enumerate(BF.PARAMS[BF.MODELS[model][1]])}}
    f.with_suffix(".json").write_text(json.dumps(meta, indent=1))
    return TH[pick]


_ABC = {}


def post_sequences(tag, model, n_out, n_draws, seed):
    """posterior-predictive sequences of a fitted model at the fitted length (618 for B3, 314 for B1[206:]),
    cached; the last n_out numbers are returned (n_out = 313 drops the first number, for B1[207:])."""
    ft = FIT_TAG[tag]
    n_fit = 618 if ft == "B3" else 314
    f = _cache(f"seqs_{ft}_{model}_{n_draws}_n{n_fit}.npy")
    if f.exists():
        X = np.load(f)
    else:
        from beale import b3_fabrication_model as BF
        TH = posterior_TH(ft, model, n_draws)
        X = BF.simulate_stats(model, TH, np.random.default_rng(seed), n_fit, seqs=True)
        np.save(f, X)
    return np.ascontiguousarray(X[:, n_fit - n_out:])


def b1p1_model(B, seed, n=206):
    from beale import b1_fabrication_model as B1F
    fit = json.loads((ROOT / "results/B1_fabrication_model.json").read_text())["fitted"]
    rng = np.random.default_rng(seed)
    return np.array([B1F.simulate(rng, n, fit["a_next_letter"], fit["s_same_letter"], fit["q_b2_homophone"],
                                  fit["r_big_number"]) for _ in range(B)], np.int64)


GEN = ["G_scan_E", "G_scan_N", "G_table_E", "G_table_N"]
NREP = 2000


def benchmarks(tag):
    """dict name -> (B, NIDX) index matrix of benchmark replicates for target `tag` (cached)."""
    f = _cache(f"bench_{tag}.npz")
    if f.exists():
        d = np.load(f)
        return {k: d[k] for k in d.files}
    x = TARGETS[tag]
    n = len(x)
    out = {}
    t0 = time.time()
    out["shuffle"] = shuffle_indices(x, NREP, 101)
    out["G_B2r"] = batch_indices(g_b2r(n, NREP, 202))
    b2 = TARGETS["B2"]
    if n < len(b2):
        W = np.lib.stride_tricks.sliding_window_view(b2, n)
        out["B2_windows"] = batch_indices(np.ascontiguousarray(W))
    rng = np.random.default_rng(303)
    P = am_params(rng, NREP)
    out["human_model_K10"] = digit_stream_indices(am_sequences(NREP, n, 10, False, P, 304), 10)
    if tag in FIT_TAG:
        Xs = [post_sequences(tag, m, n, NREP // 4, 400 + j) [: NREP // 4] for j, m in enumerate(GEN)]
        # post_sequences caches per model at n_draws = NREP // 4
        out["G_post"] = batch_indices(np.concatenate(Xs))
        out["G_post_model"] = np.repeat(np.arange(len(GEN)), NREP // 4).astype(float)[:, None]
        XF = post_sequences(tag, "F", n, NREP, 500)
        out["F_post"] = batch_indices(XF)
        # positive control: F_post + human digit layer (group means), full and half strength
        out["F_human_full"] = batch_indices(human_layer(XF, am_params(rng, NREP, 1.0, False), 601))
        out["F_human_half"] = batch_indices(human_layer(XF, am_params(rng, NREP, 0.5, False), 602))
        out["F_human_indiv"] = batch_indices(human_layer(XF, am_params(rng, NREP, 1.0, True), 603))
        # genuine + human layer would be a person faking digits on top of a real encoding: not needed
    if tag.startswith("B1p1"):
        out["B1p1_model"] = batch_indices(b1p1_model(NREP, 701, n))
    np.savez_compressed(f, **out)
    print(f"  benchmarks {tag}: {sorted(out)} in {time.time() - t0:.0f}s", flush=True)
    return out


# ============================================================================ composite and summaries
def composite(Xref, Xeval, idx=PRIM_IDX, sign=PRIM_SIGN):
    mu = np.nanmean(Xref[:, idx], 0)
    sd = np.nanstd(Xref[:, idx], 0) + 1e-12
    Z = (Xeval[:, idx] - mu) / sd
    return np.nanmean(Z * sign, 1), Z


def comp_test(obs, Xref):
    s_obs, z_obs = composite(Xref, obs[None, :])
    s_ref, _ = composite(Xref, Xref)
    return {"S": float(s_obs[0]), "p_one_sided": float((np.sum(s_ref >= s_obs[0]) + 1) / (len(s_ref) + 1)),
            "ref_S_q50_q95_q995": [float(np.quantile(s_ref, q)) for q in (0.5, 0.95, 0.995)],
            "z_components": {n: float(z) for (n, _), z in zip(PRIMARY, z_obs[0])}}


def threshold(Xref, q=1 - ALPHA_PER_TARGET):
    s_ref, _ = composite(Xref, Xref)
    return float(np.quantile(s_ref, q))


def index_table(obs, B):
    """per index: observed, z vs own shuffles, and for each benchmark mean, sd, two-sided p and percentile."""
    res = {}
    for j, name in enumerate(NAMES):
        st, nm = name.split(".")
        sign = HUMAN_SIGN.get(nm, 0) if st != "raw" else RAW_SIGN.get(nm, 0)
        row = {"observed": float(obs[j]), "human_sign": sign, "overlap_with_earlier_results": name in OVERLAP}
        for k, X in B.items():
            if k == "G_post_model":
                continue
            if k == "human_model_K10":
                if st != "last":
                    continue
                v = X[:, CAT.index(nm)]
            else:
                v = X[:, j]
            v = v[np.isfinite(v)]
            if len(v) < 10 or not np.isfinite(obs[j]):
                continue
            le = float((v <= obs[j]).mean())
            ge = float((v >= obs[j]).mean())
            sd = float(v.std())
            row[k] = {"mean": float(v.mean()), "sd": sd, "q05": float(np.quantile(v, 0.05)),
                      "q95": float(np.quantile(v, 0.95)), "pct": float((v < obs[j]).mean() + 0.5 * (v == obs[j]).mean()),
                      "p_two_sided": min(1.0, 2 * min(le, ge)),
                      "z": float((obs[j] - v.mean()) / sd) if sd > 0 else 0.0}
        res[name] = row
    return res


# ============================================================================ validation against published values
def validate():
    """Our implementations of coupon, mean repetition gap and block entropy (3) on (a) iid uniform 1-9 sequences of
    200 (≈ A&M 2025's 'permuted' human sequences) and (b) the A&M three-parameter log-gap model with their
    group means and SDs, against the published values (A&M 2025, appendix)."""
    rng = np.random.default_rng(42)
    B = 830
    out = {"published": {
        "human": {"coupon": [16.00, 4.15], "rg_mean": [8.86, 0.22], "H3": [7.12, 0.38], "phi4_rgcalc": [-3.86, 1.11]},
        "three_param_model": {"coupon": [15.36, 6.59], "rg_mean": [8.83, 0.19], "H3": [7.27, 0.18],
                              "phi4_rgcalc": [-2.98, 0.97]},
        "permuted": {"coupon": [25.47, 2.83], "rg_mean": [8.62, 0.06], "H3": [7.37, 0.04], "phi4_rgcalc": [-0.28, 0.19]},
        "source": "Angelike & Musch (2025) PLOS ONE 10.1371/journal.pone.0324870; data of A&M (2024): 830 people, "
                  "digits 1-9 on a 3x3 grid, 200 responses at 1.5 s"}}
    iid = rng.integers(0, 9, (B, 200)).astype(np.int64)
    Ri = digit_stream_indices(iid, 9)
    Pm = am_params(rng, B, 1.0, True)
    Rm = digit_stream_indices(am_sequences(B, 200, 9, True, Pm, 7), 9)
    Rg = digit_stream_indices(am_sequences(B, 200, 9, True, am_params(rng, B, 1.0, False), 8), 9)
    # predictive hit rate of the model on its own sequences (A&M 2025: 26.5% on human data, chance 11.1%)
    ours = {}
    for lab, R in (("iid_uniform_1to9", Ri), ("am_model_individual", Rm), ("am_model_group_means", Rg)):
        ours[lab] = {k: [float(np.nanmean(R[:, CAT.index(k)])), float(np.nanstd(R[:, CAT.index(k)]))]
                     for k in ("coupon", "rg_mean", "rg_median", "H3", "phi2", "phi3", "phi4", "adj", "rng", "disp20")}
    out["ours_n200_K9"] = ours
    # effect sizes (in iid-sd units, per 200 responses) of the model, for scaling to the ciphers' lengths
    eff = {}
    for k in ("phi2", "phi3", "phi4", "rg_median", "coupon", "adj", "rng", "H3", "disp20"):
        j = CAT.index(k)
        eff[k] = float((np.nanmean(Rm[:, j]) - np.nanmean(Ri[:, j])) / np.nanstd(Ri[:, j]))
    out["am_model_effect_d_vs_iid_n200"] = eff
    out["published_classification_accuracy_A&M2024"] = {
        "phi_block4": 0.96, "rg_median": 0.94, "coupon": 0.92, "runs_tpi_adjacency_R_full": "0.44-0.59",
        "implied_d_equal_variance": {"phi_block4": 3.50, "rg_median": 3.11, "coupon": 2.81}}
    print(json.dumps(out, indent=1))
    return out


# ============================================================================ main battery
def run():
    res = {"preregistration": {
        "primary_composite": [{"index": n, "human_sign": int(s)} for n, s in PRIMARY],
        "alpha_per_target": ALPHA_PER_TARGET,
        "rule": "human signature if one-sided p < 0.005 against BOTH G_post and G_B2r; power from F_post + A&M digit "
                "layer (group means) against the same thresholds", "written": "results/human_random.md section 1"},
           "index_names": NAMES, "targets": {}}
    for tag in ORDER:
        x = TARGETS[tag]
        obs = seq_indices(x)
        B = benchmarks(tag)
        t = {"n": int(len(x)), "indices": index_table(obs, B), "composite": {}}
        for k in ("shuffle", "G_B2r", "G_post", "F_post", "B2_windows", "B1p1_model"):
            if k in B:
                t["composite"][k] = comp_test(obs, B[k])
        # human model: only the 9 last-digit components exist (no raw numbers): composite on those
        hm = B["human_model_K10"]
        cols = [CAT.index(n.split(".")[1]) for n, _ in PRIMARY if n.startswith("last.")]
        sg = np.array([s for n, s in PRIMARY if n.startswith("last.")], float)
        o9 = obs[[IX[n] for n, _ in PRIMARY if n.startswith("last.")]]
        mu, sd = hm[:, cols].mean(0), hm[:, cols].std(0) + 1e-12
        Xg = B["G_B2r"][:, [IX[n] for n, _ in PRIMARY if n.startswith("last.")]]
        t["human_model_K10_last_digit_components"] = {
            "z_of_cipher_vs_human_model": {n: float((o - m) / s) for (n, _), o, m, s in
                                           zip([p for p in PRIMARY if p[0].startswith("last.")], o9, mu, sd)},
            "z_of_human_model_mean_vs_G_B2r": {n: float((m - Xg[:, i].mean()) / (Xg[:, i].std() + 1e-12) * sg[i])
                                              for i, ((n, _), m) in enumerate(zip([p for p in PRIMARY if p[0].startswith("last.")], mu))}}
        if tag in FIT_TAG:
            thrG, thrB = threshold(B["G_post"]), threshold(B["G_B2r"])
            pw = {}
            for k in ("F_post", "F_human_half", "F_human_full", "F_human_indiv"):
                sG, _ = composite(B["G_post"], B[k])
                sB, _ = composite(B["G_B2r"], B[k])
                pw[k] = {"power_both": float(((sG > thrG) & (sB > thrB)).mean()),
                         "power_vs_G_post": float((sG > thrG).mean()), "power_vs_G_B2r": float((sB > thrB).mean()),
                         "S_vs_G_post_median": float(np.median(sG))}
            t["positive_control"] = {"thresholds": {"G_post": thrG, "G_B2r": thrB}, "by_variant": pw}
            # per-genuine-submodel composite (G_post is a pool of four fitted encoders)
            gm = B["G_post_model"][:, 0].astype(int)
            t["composite_by_genuine_submodel"] = {m: comp_test(obs, B["G_post"][gm == i]) for i, m in enumerate(GEN)}
            cG, cB = t["composite"]["G_post"]["p_one_sided"], t["composite"]["G_B2r"]["p_one_sided"]
            t["verdict"] = ("human signature" if (cG < ALPHA_PER_TARGET and cB < ALPHA_PER_TARGET)
                            else "no human signature at the pre-registered threshold")
            t["passes_per_target_alpha_0.01_both"] = bool(cG < ALPHA_FAMILY and cB < ALPHA_FAMILY)
            t["thresholds_S_at_alpha"] = {k: {str(a): threshold(B[k], 1 - a) for a in (ALPHA_PER_TARGET, ALPHA_FAMILY)}
                                          for k in ("G_post", "G_B2r")}
        res["targets"][tag] = t
        c = t["composite"]
        print(f"[{tag}] composite S / p: " + ", ".join(f"{k} {v['S']:+.2f} / {v['p_one_sided']:.3f}"
                                                        for k, v in c.items()), flush=True)
        if "positive_control" in t:
            print(f"    power: { {k: round(v['power_both'], 3) for k, v in t['positive_control']['by_variant'].items()} }"
                  f"  verdict: {t['verdict']}", flush=True)
    res["posterior_reconstruction"] = {f.stem: json.loads(f.read_text()) for f in sorted(CACHE.glob("post_*.json"))}
    return res


# ============================================================================ nested eps/delta/beta variant of F
LAMBDAS = (0.0, 0.25, 0.5, 1.0, 1.5, 2.0)            # pre-registered grid (full profile)
LAMBDAS_REP = (0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0)  # post hoc repetition-only profile


def _halves(X):
    n = X.shape[1]
    h = n // 2
    A = batch_indices(np.ascontiguousarray(X[:, :h]))[:, PRIM_IDX]
    Bh = batch_indices(np.ascontiguousarray(X[:, h:]))[:, PRIM_IDX]
    return A, Bh


def _mvn_logpdf(x, M):
    M = M[np.all(np.isfinite(M), 1)]
    mu = M.mean(0)
    cov = np.cov(M.T) + 1e-6 * np.eye(M.shape[1]) * np.diag(np.cov(M.T)).mean()
    L = np.linalg.cholesky(cov)
    z = np.linalg.solve(L, x - mu)
    return float(-0.5 * z @ z - np.log(np.diag(L)).sum() - 0.5 * len(x) * np.log(2 * np.pi))


def _layer_params(B, lam, profile):
    P = np.tile(np.array(AM_MEANS) * lam, (B, 1))
    if profile == "rep_only":  # POST HOC: repetition term only (delta = beta = 0)
        P[:, 1:] = 0.0
    return P


def nested(tag="B3", profile="full"):
    """profile 'full' = pre-registered (eps, delta, beta) x lambda; 'rep_only' = post hoc, eps x lambda only."""
    x = TARGETS[tag]
    n = len(x)
    XF = post_sequences(tag, "F", n, NREP, 500)
    rng = np.random.default_rng(808)
    lams = LAMBDAS if profile == "full" else LAMBDAS_REP
    tabs = {}
    for lam in lams:
        Xl = XF if lam == 0 else human_layer(XF, _layer_params(NREP, lam, profile), 900 + int(lam * 100))
        tabs[lam] = _halves(Xl)
    h = n // 2
    oA = seq_indices(x[:h])[PRIM_IDX]
    oB = seq_indices(x[h:])[PRIM_IDX]

    def gains(oA, oB):
        la = {lam: _mvn_logpdf(oA, tabs[lam][0]) for lam in lams}
        lb = {lam: _mvn_logpdf(oB, tabs[lam][1]) for lam in lams}
        a_hat = max(la, key=la.get)
        b_hat = max(lb, key=lb.get)
        return {"lambda_hat_half1": a_hat, "lambda_hat_half2": b_hat,
                "heldout_gain_half2": lb[a_hat] - lb[0.0], "heldout_gain_half1": la[b_hat] - la[0.0],
                "logSL_half1": la, "logSL_half2": lb}

    g_obs = gains(oA, oB)
    # null: pseudo-data from F_post itself (lambda = 0), fresh replicates
    from beale import b3_fabrication_model as BF
    TH = posterior_TH(FIT_TAG[tag], "F", NREP)
    n_fit = 618 if tag == "B3" else 314
    Xp = BF.simulate_stats("F", TH[rng.choice(len(TH), 200)], np.random.default_rng(809), n_fit, seqs=True)[:, n_fit - n:]
    null = []
    for xp in Xp:
        gp = gains(seq_indices(xp[:h])[PRIM_IDX], seq_indices(xp[h:])[PRIM_IDX])
        null.append(min(gp["heldout_gain_half1"], gp["heldout_gain_half2"]))
    null = np.array(null)
    # power: pseudo-data with the full-strength layer
    Xh = human_layer(Xp, _layer_params(len(Xp), 1.0, profile), 811)
    alt = []
    for xp in Xh:
        gp = gains(seq_indices(xp[:h])[PRIM_IDX], seq_indices(xp[h:])[PRIM_IDX])
        alt.append(min(gp["heldout_gain_half1"], gp["heldout_gain_half2"]))
    alt = np.array(alt)
    thr = float(np.quantile(null, 0.95))
    g_min = min(g_obs["heldout_gain_half1"], g_obs["heldout_gain_half2"])
    out = {"profile": profile, "lambdas": lams, "observed": g_obs, "min_heldout_gain": g_min,
           "null_min_gain_q50_q95": [float(np.median(null)), thr],
           "power_full_layer": float((alt > thr).mean()),
           "improves_heldout_fit": bool(g_obs["heldout_gain_half1"] > 0 and g_obs["heldout_gain_half2"] > 0 and g_min > thr)}
    print(f"[{tag}] nested ({profile}): lambda_hat {g_obs['lambda_hat_half1']}/{g_obs['lambda_hat_half2']} gains "
          f"{g_obs['heldout_gain_half2']:+.2f}/{g_obs['heldout_gain_half1']:+.2f}  null q95 {thr:.2f}  "
          f"power {out['power_full_layer']:.2f}  improves: {out['improves_heldout_fit']}", flush=True)
    return out


def _save(out):
    OUT_JSON.write_text(json.dumps(out, indent=1, default=float))


def tables(names=None, targets=("B3", "B1p2", "B1p2_207", "B2", "B1p1", "B1p1_207")):
    """Markdown tables for the report from results/human_random.json (python -m beale.human_random tables).
    B2-window p-values are not shown: overlapping windows are not independent replicates, only their 5-95% range."""
    d = json.loads(OUT_JSON.read_text())["battery"]["targets"]
    names = names or [n for n, _ in PRIMARY] + ["last.phi5", "last.rg_mean", "last.rg_mode", "last.R", "last.tpi",
                                                 "last.runs", "last.rng2", "last.cH1", "last.disp10", "last.disp50",
                                                 "raw.bs_dist", "raw.bs_rep_distinct", "raw.bs_adj_distinct",
                                                 "raw.ld_chi2", "raw.af", "raw.af_excess"]
    for tag in targets:
        T = d[tag]["indices"]
        sims = [c for c in ("G_post", "G_B2r", "F_post", "B1p1_model") if c in T[names[0]]]
        print(f"\n#### {tag} (n = {d[tag]['n']})\n")
        print("| index | human sign | observed | z vs own shuffles | " + " | ".join(f"{c}: mean (p)" for c in sims)
              + " | human model K10: mean | B2 windows: 5–95% |")
        print("|---|---|---|---|" + "---|" * len(sims) + "---|---|")
        for nm in names:
            r = T[nm]
            sh = r.get("shuffle", {})
            shz = f"{sh['z']:+.1f}" if sh and sh.get("sd", 0) > 1e-9 else "(order-free)"
            cells = [f"{r[c]['mean']:.3g} ({r[c]['p_two_sided']:.3f})" if c in r else "—" for c in sims]
            hm = f"{r['human_model_K10']['mean']:.3g}" if "human_model_K10" in r else "—"
            bw = f"{r['B2_windows']['q05']:.3g} – {r['B2_windows']['q95']:.3g}" if "B2_windows" in r else "—"
            sg = {1: "+", -1: "−", 0: "·"}[r["human_sign"]]
            print(f"| {nm}{' [overlap]' if r['overlap_with_earlier_results'] else ''} | {sg} | {r['observed']:.3g} | "
                  f"{shz} | " + " | ".join(cells) + f" | {hm} | {bw} |")


def posthoc():
    """POST HOC (added after the pre-registered composite was scored): (1) the composite without the short-repetition
    components; (2) the step-level source of the phi2 deficit (consecutive numbers sharing a last digit)."""
    drops = {"all11": [], "no_phi2_phi3": ["last.phi2", "last.phi3"],
             "no_phi2_phi3_disp20": ["last.phi2", "last.phi3", "last.disp20"]}
    comp = {}
    for tag in ("B3", "B1p2", "B1p2_207", "B2", "B1p1"):
        B = benchmarks(tag)
        obs = seq_indices(TARGETS[tag])
        comp[tag] = {}
        for lab, dr in drops.items():
            keep = [(n, sg) for n, sg in PRIMARY if n not in dr]
            idx = np.array([IX[n] for n, _ in keep])
            sgn = np.array([sg for _, sg in keep], float)
            row = {}
            for k in ("shuffle", "G_B2r", "G_post", "F_post"):
                if k in B:
                    so, _ = composite(B[k], obs[None], idx, sgn)
                    sr, _ = composite(B[k], B[k], idx, sgn)
                    row[k] = {"S": float(so[0]), "p": float((np.sum(sr >= so[0]) + 1) / (len(sr) + 1))}
            if "B2_windows" in B:
                for k in ("G_B2r", "G_post"):
                    if k in B:
                        sw, _ = composite(B[k], B["B2_windows"], idx, sgn)
                        row[f"B2_windows_S_vs_{k}_q05_q50_q95_max"] = [float(np.quantile(sw, q)) for q in (.05, .5, .95)] + [float(sw.max())]
            comp[tag][lab] = row

    def dec(x):
        d = np.diff(x)
        return int(((d % 10 == 0) & (d != 0)).sum()), int((d == 0).sum())

    lag1 = {}
    for tag in ("B3", "B1p2", "B1p2_207", "B2", "B1p1"):
        x = TARGETS[tag]
        n = len(x)
        o = dec(x)
        rng = np.random.default_rng(5)
        R = np.array([dec(rng.permutation(x))[0] for _ in range(NREP)])
        row = {"obs_lag1_same_last_digit": o[0], "obs_lag1_exact_repeats": o[1], "pairs": n - 1,
               "shuffle_mean_sd_Ple": [float(R.mean()), float(R.std()), float((R <= o[0]).mean())]}
        sims = {"G_B2r": g_b2r(n, NREP, 202)}
        if tag in FIT_TAG:
            sims["G_post"] = np.concatenate([post_sequences(tag, m, n, NREP // 4, 400 + j) for j, m in enumerate(GEN)])
            sims["F_post"] = post_sequences(tag, "F", n, NREP, 500)
        for k, X in sims.items():
            RR = np.array([dec(z)[0] for z in X])
            row[f"{k}_mean_sd_Ple"] = [float(RR.mean()), float(RR.std()), float((RR <= o[0]).mean())]
        base = row["shuffle_mean_sd_Ple"][0] / (n - 1)
        r = o[0] / (n - 1)
        row["implied_softmax_eps"] = float(np.log(r * (1 - base) / base / (1 - r) * 1.0)) if r > 0 else None
        a = np.abs(np.diff(x))
        row["abs_step_last_digit_counts"] = np.bincount(a % 10, minlength=10).tolist()
        up = np.diff(x)
        sm = up[(up > 0) & (up < 100)]
        row["small_rising_steps_multiple_of_10"] = [int((sm % 10 == 0).sum()), int(len(sm))]
        lag1[tag] = row
    out = {"note": "POST HOC: computed after the pre-registered composite was scored",
           "composite_without_short_repetition_components": comp, "lag1_same_last_digit_decomposition": lag1}
    for t, r in lag1.items():
        print(f"  {t}: same-last-digit {r['obs_lag1_same_last_digit']}/{r['pairs']}  shuffle {r['shuffle_mean_sd_Ple'][0]:.1f}"
              f"  eps {r['implied_softmax_eps']:.2f}", flush=True)
    return out


# ============================================================================ real human data (update, 2026-12-04)
OSF = ROOT / "data/raw/osf_human_random"
LAST9 = [(n, sg) for n, sg in PRIMARY if n.startswith("last.")]  # the 9 last-digit primary components
# published full-sequence values (A&M 2024 supplementary, corrected; 200 numbers, 1-9): (human M, SD, random M, SD)
AM_TABLE = {"H2": (5.79, 0.27, 6.01, 0.05), "H3": (7.12, 0.38, 7.37, 0.05), "rng": (40.76, 5.71, 35.87, 1.12),
            "rng2": (38.89, 4.80, 35.53, 1.12), "coupon": (16.00, 4.15, 25.46, 4.01),
            "rg_mean": (8.86, 0.22, 8.62, 0.13), "rg_median": (8.05, 0.79, 6.11, 0.53),
            "rg_mode": (6.50, 2.52, 1.73, 1.01), "adj": (22.11, 8.41, 19.67, 2.85), "tpi": (91.85, 14.10, 94.62, 4.48),
            "R": (0.95, 1.13, 0.93, 0.46), "phi2": (-2.73, 2.73, -0.17, 0.89), "phi3": (-3.56, 1.59, -0.32, 0.86),
            "phi4": (-3.86, 1.11, -0.24, 0.89), "phi5": (-3.54, 1.26, -0.34, 0.87), "phi6": (-3.06, 1.33, -0.16, 0.84),
            "phi7": (-2.38, 1.34, -0.41, 0.82)}


def load_osf():
    """The A&M (2024) sequences (untrusted downloaded data: parsed as integers and validated, nothing executed).
    Humans: rows with seriousness_check == 1 and 200 choices in 1..9. Returns (H, R) as 0-based int arrays."""
    import csv

    def ints(cells):
        v = [int(t.strip()) for t in cells]
        return v if len(v) == 200 and min(v) >= 1 and max(v) <= 9 else None

    with open(OSF / "data.csv", newline="") as f:
        r = csv.reader(f)
        hdr = next(r)
        i, j = hdr.index("number_choices"), hdr.index("seriousness_check")
        H = [v for v in (ints(x[i].split(",")) for x in r if x[j].strip() == "1") if v]
    with open(OSF / "true_random_sequences.csv", newline="") as f:
        r = csv.reader(f)
        next(r)
        R = [v for v in (ints(x) for x in r) if v]
    return np.array(H, np.int64) - 1, np.array(R, np.int64) - 1


@njit(cache=True)
def shuffle_z_cat(D, K, nperm, seed):
    """observed categorical indices of each row of D and their z against nperm shuffles of that row."""
    np.random.seed(seed)
    B, n = D.shape
    O = np.empty((B, NCAT))
    Z = np.empty((B, NCAT))
    tmp = np.empty((nperm, NCAT))
    for b in range(B):
        cat_indices(D[b], K, O[b], 0)
        y = D[b].copy()
        for k in range(nperm):
            np.random.shuffle(y)
            cat_indices(y, K, tmp[k], 0)
        for j in range(NCAT):
            m = 0.0
            for k in range(nperm):
                m += tmp[k, j]
            m /= nperm
            v = 0.0
            for k in range(nperm):
                v += (tmp[k, j] - m) ** 2
            sd = np.sqrt(v / (nperm - 1))
            Z[b, j] = (O[b, j] - m) / sd if sd > 1e-12 else 0.0
    return O, Z


def repeat_eps(D):
    """per-row log odds ratio of an immediate repeat against the shuffle expectation (0.5 continuity)."""
    out = np.empty(len(D))
    for b, s in enumerate(D):
        n = len(s)
        c = np.bincount(s)
        r0 = (c * (c - 1)).sum() / (n * (n - 1.0))
        m = int((s[1:] == s[:-1]).sum())
        r1 = (m + 0.5) / (n - 1 + 1.0)
        out[b] = np.log(r1 / (1 - r1)) - np.log(r0 / (1 - r0))
    return out


def _s9(Z):
    idx = [CAT.index(n.split(".")[1]) for n, _ in LAST9]
    sg = np.array([s for _, s in LAST9], float)
    return (Z[:, idx] * sg).mean(1), Z[:, idx] * sg


def real_human():
    """Benchmark the ciphers' last-digit stream against the 835 real human sequences (and the 830 random.org
    sequences) of A&M (2024), in shuffle-z units: each sequence's index is z-scored against its own shuffles, the
    human z (200 responses) is scaled by sqrt(n / 200) to each cipher's length (checked on the data), and the same
    shuffle-z composite of the 9 last-digit primary components is computed for ciphers and genuine replicates."""
    H, R = load_osf()
    out = {"n_human": int(len(H)), "n_random": int(len(R)),
           "selection": "data.csv rows with seriousness_check == 1 and 200 valid choices (A&M analyzed 830)"}
    # validation against the published table
    OH, ZH = shuffle_z_cat(H, 9, 200, 11)
    OR, ZR = shuffle_z_cat(R, 9, 200, 12)
    val = {}
    for k, (hm, hs, rm, rs) in AM_TABLE.items():
        j = CAT.index(k)
        sc = 100.0 if k in ("rng", "rng2") else 1.0
        val[k] = {"published_human": [hm, hs], "ours_human": [float(OH[:, j].mean() * sc), float(OH[:, j].std() * sc)],
                  "published_random": [rm, rs], "ours_random": [float(OR[:, j].mean() * sc), float(OR[:, j].std() * sc)]}
    out["validation_vs_published_table"] = val
    # stationarity: z on the first 100 vs all 200 responses (sqrt(2) = 1.41 if the habit is constant)
    _, ZH100 = shuffle_z_cat(np.ascontiguousarray(H[:, :100]), 9, 200, 13)
    s200, _ = _s9(ZH)
    s100, _ = _s9(ZH100)
    out["sqrt_n_check"] = {"S9_mean_200": float(s200.mean()), "S9_mean_first100": float(s100.mean()),
                           "ratio": float(s200.mean() / s100.mean()), "expected_if_stationary": float(np.sqrt(2))}
    eH, eR = repeat_eps(H), repeat_eps(R)
    out["eps_repeat"] = {"human_q05_q25_q50_q75_q95": [float(np.quantile(eH, q)) for q in (.05, .25, .5, .75, .95)],
                         "human_mean_sd": [float(eH.mean()), float(eH.std())],
                         "random_mean_sd": [float(eR.mean()), float(eR.std())],
                         "human_sd_deconvolved": float(np.sqrt(max(eH.var() - eR.var(), 0)))}
    tg = {}
    for tag in ORDER:
        x = TARGETS[tag]
        n = len(x)
        sc = np.sqrt(n / 200.0)
        _, Zc = shuffle_z_cat(np.ascontiguousarray((x % 10)[None, :]), 10, 2000, 21)
        Sc, Cc = _s9(Zc)
        ec = float(repeat_eps((x % 10)[None, :])[0])
        sH, cH = _s9(ZH * sc)
        sR, _ = _s9(ZR * sc)
        row = {"n": n, "S9_cipher": float(Sc[0]), "eps_cipher": ec,
               "components_cipher": {n_: float(v) for (n_, _), v in zip(LAST9, Cc[0])},
               "human_S9_q05_q50_q95": [float(np.quantile(sH, q)) for q in (.05, .5, .95)],
               "random_S9_q05_q50_q95": [float(np.quantile(sR, q)) for q in (.05, .5, .95)],
               "cipher_pct_among_humans": float((sH < Sc[0]).mean()),
               "cipher_pct_among_random": float((sR < Sc[0]).mean()),
               "human_component_medians": {n_: float(np.median(cH[:, i])) for i, (n_, _) in enumerate(LAST9)},
               "eps_pct_among_humans": float((eH < ec).mean()), "eps_pct_among_random": float((eR < ec).mean())}
        sims = {"G_B2r": g_b2r(n, NREP, 202)}
        if tag in FIT_TAG:
            sims["G_post"] = np.concatenate([post_sequences(tag, m, n, NREP // 4, 400 + j) for j, m in enumerate(GEN)])
            sims["F_post"] = post_sequences(tag, "F", n, NREP, 500)
        if tag.startswith("B1p1"):
            sims["B1p1_model"] = b1p1_model(NREP, 701, n)
        for k, X in sims.items():
            _, Zs = shuffle_z_cat(np.ascontiguousarray(X % 10), 10, 100, 31)
            sS, cS = _s9(Zs)
            row[k] = {"S9_q05_q50_q95": [float(np.quantile(sS, q)) for q in (.05, .5, .95)],
                      "cipher_pct": float((sS < Sc[0]).mean()),
                      "share_of_replicates_beyond_human_median": float((sS >= np.median(sH)).mean()),
                      "component_means": {n_: float(cS[:, i].mean()) for i, (n_, _) in enumerate(LAST9)}}
        tg[tag] = row
        print(f"  [{tag}] S9 {Sc[0]:+.2f}  humans q05/50/95 {np.round(row['human_S9_q05_q50_q95'], 2)}  pct among humans "
              f"{row['cipher_pct_among_humans']:.3f}  eps {ec:+.2f} (pct among humans {row['eps_pct_among_humans']:.2f})  "
              + "  ".join(f"{k} q50 {row[k]['S9_q05_q50_q95'][1]:+.2f} pct {row[k]['cipher_pct']:.3f}" for k in sims), flush=True)
    out["targets"] = tg
    return out


def main(cmd):
    t0 = time.time()
    out = json.loads(OUT_JSON.read_text()) if OUT_JSON.exists() else {}
    if cmd in ("validate", "all"):
        out["validation"] = validate()
        _save(out)
    if cmd in ("bench", "all"):
        for tag in ORDER:
            benchmarks(tag)
    if cmd in ("run", "all"):
        out["battery"] = run()
        _save(out)
    if cmd in ("nested", "all"):
        out["nested_human_terms_in_F"] = {t: nested(t) for t in ("B3", "B1p2", "B1p2_207")}
        out["nested_repetition_only_POST_HOC"] = {t: nested(t, "rep_only") for t in ("B3", "B1p2", "B1p2_207")}
        _save(out)
    if cmd in ("posthoc", "all"):
        out["post_hoc"] = posthoc()
        _save(out)
    if cmd in ("realhuman", "all") and (OSF / "data.csv").exists():
        out["real_human_update_2026_12_04"] = real_human()
        _save(out)
    print(f"wrote {OUT_JSON} ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "tables":
        tables()
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else "all")
