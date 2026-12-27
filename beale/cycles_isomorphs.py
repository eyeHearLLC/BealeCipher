"""Key-independent structural attacks from Zodiac-cipher practice, applied to B3 and B1 part 2.

(A) Homophone cycles. If an encoder rotates through the homophones of a letter (A B C A B C ...),
    the occurrences of two same-letter numbers interleave more regularly than chance. For every
    pair of numbers that each occur >= 2 times we merge their occurrence sequences and count
    adjacent repeats R (a perfect cycle has R = 0); under exchangeable labels R follows the
    Wald-Wolfowitz runs distribution (exact per-pair one-sided p). Cipher-level statistics:
        mean_lp     mean over pairs of -log10 P(R <= r_obs)                       (primary)
        mean_z      mean over pairs of (E[R] - R) / sd(R)
        perf_ratio  observed / expected perfectly alternating pairs (n_a + n_b >= 5)
        tri_ratio   observed / expected perfect 3-cycles (3 numbers, >= 7 occurrences)

(B) Isomorphs. A plaintext word repeated at lag d leaves coincidences on diagonal d: the same
    number at the same relative offset, or the same internal repeat at the same offsets.
        lr   likelihood-ratio local alignment per diagonal (coincidence on number s scores
             log(kappa/f_s), a miss log(1-kappa)), segments <= 25 letters, max over all
             diagonals, kappa in {0.05,0.1,0.2,0.3}                                  (primary)
        lr_uncapped  the same without the length cap (long-range lag-specific reuse, e.g. a
             second pass over the same key region; not word-specific)
        xy   fixed windows L in {5,6,8,10,12,15}: max over window pairs of X + Y
             (X = same number at same offset, Y = shared internal repeat)
        y    the same with Y only (classical pattern isomorph)
    Taking the max over all ~10^5 window pairs and comparing it with the null max corrects for
    the number of pairs examined; min-p over kappa (or L) is corrected Westfall-Young style.

Nulls (each statistic is recomputed on every null sample):
    shuffle            full permutation
    block20/50/100     order permuted only within blocks (keeps B3's upward drift)
    recency            MCMC over swaps, uniform over arrangements whose same-number reuse at gaps
                       <= 2, 5, 10, 20, 40 does not exceed the cipher's own (keeps the encoder's
                       habit of not reusing a number it just used)
    recency_local50    the same with swaps limited to |i - j| <= 50 (keeps drift as well)
    model_*            posterior-predictive sequences of the M3 generators accepted by ABC for the
                       cipher (H_walk, G_scan, H_doi)

    .venv/bin/python -m beale.cycles_isomorphs [all|abc|b2|power_cycles|power_iso|fpr_iso|power_b1p2|
                                                observe [B3|B1_part2]|b3_vs_alt|merge]
Each step takes 1-8 minutes on one core (`all` runs them in sequence, about 30 minutes; the steps
are independent after `abc`, so two can run side by side). Parts are cached in
data/derived/cycles_isomorphs/; `merge` writes results/cycles_isomorphs.json.
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import m3_abc as A  # noqa: E402
from beale import m3_models as M  # noqa: E402
from beale import stats as S  # noqa: E402

OUT_JSON = ROOT / "results/cycles_isomorphs.json"
NMAX = 64
LS = np.array([5, 6, 8, 10, 12, 15], np.int64)
ENG = np.bincount(M.LETTERS[:5_000_000], minlength=26).astype(float)
ENG /= ENG.sum()


def symbolize(c):
    vals, sym = np.unique(np.asarray(c), return_inverse=True)
    return sym.astype(np.int64), vals


# ====================================================================== runs distribution
def runs_tables(nmax=NMAX):
    """P(R <= r), E[R], sd(R) for R = adjacent repeats in a random arrangement of n1 a's, n2 b's."""
    Ple = np.ones((nmax + 1, nmax + 1, 2 * nmax + 1))
    ER = np.zeros((nmax + 1, nmax + 1))
    SD = np.ones((nmax + 1, nmax + 1))
    P0 = np.zeros((nmax + 1, nmax + 1))
    r = np.arange(2 * nmax + 1)
    for n1 in range(1, nmax + 1):
        for n2 in range(n1, nmax + 1):
            n = n1 + n2
            tot = math.comb(n, n1)
            pr = np.zeros(2 * nmax + 1)
            for u in range(2, n + 1):
                if u % 2 == 0:
                    k = u // 2
                    num = 2 * math.comb(n1 - 1, k - 1) * math.comb(n2 - 1, k - 1)
                else:
                    k = (u - 1) // 2
                    num = math.comb(n1 - 1, k) * math.comb(n2 - 1, k - 1) + math.comb(n1 - 1, k - 1) * math.comb(n2 - 1, k)
                pr[n - u] = num / tot
            for a, b in ((n1, n2), (n2, n1)):
                Ple[a, b] = np.minimum(np.cumsum(pr), 1.0)
                ER[a, b] = (r * pr).sum()
                SD[a, b] = max(np.sqrt((((r - ER[a, b]) ** 2) * pr).sum()), 1e-9)
                P0[a, b] = pr[0]
    return Ple, ER, SD, P0


PLE, ER, SD, P0 = runs_tables()


# ====================================================================== shared numba helpers
@njit(cache=True)
def occ_lists(sym, k):
    n = len(sym)
    cnt = np.zeros(k, np.int64)
    for i in range(n):
        cnt[sym[i]] += 1
    ptr = np.zeros(k + 1, np.int64)
    for s in range(k):
        ptr[s + 1] = ptr[s] + cnt[s]
    occ = np.empty(n, np.int64)
    fill = ptr[:-1].copy()
    for i in range(n):
        s = sym[i]
        occ[fill[s]] = i
        fill[s] += 1
    return cnt, ptr, occ


@njit(cache=True)
def shuffle_into(sym, w, out):
    """Copy sym into out, shuffled fully (w <= 0) or within blocks of w (random phase)."""
    n = len(sym)
    for i in range(n):
        out[i] = sym[i]
    if w <= 0 or w >= n:
        for i in range(n - 1, 0, -1):
            j = np.random.randint(i + 1)
            out[i], out[j] = out[j], out[i]
        return
    a = 0
    b = np.random.randint(1, w + 1)
    while a < n:
        if b > n:
            b = n
        for i in range(b - 1, a, -1):
            j = a + np.random.randint(i - a + 1)
            out[i], out[j] = out[j], out[i]
        a = b
        b = a + w


QG = np.array([2, 5, 10, 20, 40], np.int64)   # gap thresholds of the recency profile


@njit(cache=True)
def qprofile(arr, G):
    """Q_g = number of position pairs (i, i+h), 1 <= h <= g, holding the same number."""
    n = len(arr)
    q = np.zeros(len(G), np.int64)
    gmax = G[-1]
    for i in range(n):
        for h in range(1, gmax + 1):
            if i + h >= n:
                break
            if arr[i] == arr[i + h]:
                for t in range(len(G)):
                    if h <= G[t]:
                        q[t] += 1
    return q


@njit(cache=True)
def _qcontrib(arr, i, s, skip, G, out):
    """add to out[t] the number of positions within G[t] of i (excluding i and skip) holding s."""
    n = len(arr)
    gmax = G[-1]
    for h in range(1, gmax + 1):
        for j in (i - h, i + h):
            if j < 0 or j >= n or j == skip:
                continue
            if arr[j] == s:
                for t in range(len(G)):
                    if h <= G[t]:
                        out[t] += 1


@njit(cache=True)
def mcmc_recency(arr, G, qmax, w, n_prop):
    """Random swaps (any pair if w <= 0, else |i-j| <= w), uniform over arrangements whose
    recency profile Q_g stays <= qmax for every g. arr is modified in place (start must be valid)."""
    n = len(arr)
    nt = len(G)
    q = qprofile(arr, G)
    before = np.zeros(nt, np.int64)
    after = np.zeros(nt, np.int64)
    acc = 0
    for _ in range(n_prop):
        i = np.random.randint(n)
        if w <= 0:
            j = np.random.randint(n)
        else:
            j = i + np.random.randint(-w, w + 1)
            if j < 0 or j >= n:
                continue
        a, b = arr[i], arr[j]
        if a == b:
            continue
        before[:] = 0
        after[:] = 0
        _qcontrib(arr, i, a, j, G, before)
        _qcontrib(arr, j, b, i, G, before)
        _qcontrib(arr, i, b, j, G, after)
        _qcontrib(arr, j, a, i, G, after)
        ok = True
        for t in range(nt):
            if q[t] - before[t] + after[t] > qmax[t]:
                ok = False
                break
        if ok:
            arr[i], arr[j] = b, a
            for t in range(nt):
                q[t] += after[t] - before[t]
            acc += 1
    return acc


# ====================================================================== (A) cycles
@njit(cache=True)
def cycle_pairs(sym, k, nmax, Ple, ER, SD):
    cnt, ptr, occ = occ_lists(sym, k)
    elig = np.empty(k, np.int64)
    m = 0
    for s in range(k):
        if cnt[s] >= 2 and cnt[s] <= nmax:
            elig[m] = s
            m += 1
    P = m * (m - 1) // 2
    Aa = np.empty(P, np.int64)
    Bb = np.empty(P, np.int64)
    R = np.empty(P, np.int64)
    Z = np.empty(P)
    LP = np.empty(P)
    t = 0
    for ii in range(m):
        a = elig[ii]
        for jj in range(ii + 1, m):
            b = elig[jj]
            i, ie, j, je = ptr[a], ptr[a + 1], ptr[b], ptr[b + 1]
            last = -1
            r = 0
            while i < ie or j < je:
                if j >= je or (i < ie and occ[i] < occ[j]):
                    lab = 0
                    i += 1
                else:
                    lab = 1
                    j += 1
                if lab == last:
                    r += 1
                last = lab
            na, nb = cnt[a], cnt[b]
            Aa[t], Bb[t], R[t] = a, b, r
            Z[t] = (ER[na, nb] - r) / SD[na, nb]
            LP[t] = -np.log10(Ple[na, nb, r])
            t += 1
    return Aa, Bb, R, Z, LP, cnt


@njit(cache=True)
def _lmultinom(a, b, c):
    return math.lgamma(a + b + c + 1) - math.lgamma(a + 1) - math.lgamma(b + 1) - math.lgamma(c + 1)


@njit(cache=True)
def cycle_triples(sym, k):
    """(observed, expected) number of perfect 3-cycles among triples with counts within 1 of each
    other and >= 7 occurrences in total (expected under exchangeable labels)."""
    cnt, ptr, occ = occ_lists(sym, k)
    elig = np.empty(k, np.int64)
    m = 0
    for s in range(k):
        if cnt[s] >= 2 and cnt[s] <= 40:
            elig[m] = s
            m += 1
    lab = np.empty(130, np.int64)
    obs = 0
    exp = 0.0
    for x in range(m):
        a = elig[x]
        for y in range(x + 1, m):
            b = elig[y]
            if abs(cnt[a] - cnt[b]) > 1:
                continue
            for z in range(y + 1, m):
                c = elig[z]
                ns = (cnt[a], cnt[b], cnt[c])
                mx = max(ns[0], max(ns[1], ns[2]))
                mn = min(ns[0], min(ns[1], ns[2]))
                N = ns[0] + ns[1] + ns[2]
                if mx - mn > 1 or N < 7:
                    continue
                nvalid = 6.0 if mx == mn else 2.0
                exp += nvalid * math.exp(-_lmultinom(ns[0], ns[1], ns[2]))
                i, j, h = ptr[a], ptr[b], ptr[c]
                for t in range(N):
                    best = 1 << 40
                    who = -1
                    if i < ptr[a + 1] and occ[i] < best:
                        best, who = occ[i], 0
                    if j < ptr[b + 1] and occ[j] < best:
                        best, who = occ[j], 1
                    if h < ptr[c + 1] and occ[h] < best:
                        best, who = occ[h], 2
                    lab[t] = who
                    if who == 0:
                        i += 1
                    elif who == 1:
                        j += 1
                    else:
                        h += 1
                ok = True
                for t in range(N - 1):
                    if lab[t + 1] != (lab[t] + 1) % 3:
                        ok = False
                        break
                if not ok:
                    ok = True
                    for t in range(N - 1):
                        if lab[t + 1] != (lab[t] + 2) % 3:
                            ok = False
                            break
                if ok:
                    obs += 1
    return obs, exp


@njit(cache=True)
def cycle_summary(sym, k, nmax, Ple, ER, SD, P0, with_tri):
    Aa, Bb, R, Z, LP, cnt = cycle_pairs(sym, k, nmax, Ple, ER, SD)
    out = np.zeros(6)
    if len(R) == 0:
        return out
    out[0] = LP.mean()
    out[1] = Z.mean()
    po, pe = 0.0, 0.0
    for t in range(len(R)):
        na, nb = cnt[Aa[t]], cnt[Bb[t]]
        if na + nb >= 5 and abs(na - nb) <= 1:
            pe += P0[na, nb]
            if R[t] == 0:
                po += 1
    out[2] = po
    out[3] = pe
    if with_tri:
        to, te = cycle_triples(sym, k)
        out[4] = to
        out[5] = te
    return out



CYC_NAMES = ["mean_lp", "mean_z", "perf_ratio", "tri_ratio"]


def compare(obs, null):
    """upper-tail p, lower-tail p, z for each column (nan-safe)."""
    obs = np.asarray(obs, float)
    null = np.asarray(null, float)
    n = len(null)
    pu = (1 + (null >= obs - 1e-12).sum(0)) / (n + 1)
    pl = (1 + (null <= obs + 1e-12).sum(0)) / (n + 1)
    z = (obs - null.mean(0)) / (null.std(0) + 1e-12)
    return pu, pl, z


# ====================================================================== null samplers
@njit(cache=True)
def recency_samples(sym, G, w, reps, seed):
    np.random.seed(seed)
    n = len(sym)
    qmax = qprofile(sym, G)
    buf = sym.copy()
    mcmc_recency(buf, G, qmax, w, 30 * n)
    out = np.empty((reps, n), np.int64)
    for r in range(reps):
        mcmc_recency(buf, G, qmax, w, 5 * n)
        out[r] = buf
    return out


@njit(cache=True)
def shuffle_samples(sym, w, reps, seed):
    np.random.seed(seed)
    out = np.empty((reps, len(sym)), np.int64)
    buf = sym.copy()
    for r in range(reps):
        shuffle_into(sym, w, buf)
        out[r] = buf
    return out


# name -> (w, recency-matched?)   w = 0: global; w > 0: block size / swap range
NULL_KINDS = {"shuffle": (0, False), "block20": (20, False), "block50": (50, False), "block100": (100, False),
              "recency": (0, True), "recency_local50": (50, True)}


def null_samples(sym, kind, reps, seed):
    w, rec = NULL_KINDS[kind]
    return recency_samples(sym, QG, w, reps, seed) if rec else shuffle_samples(sym, w, reps, seed)

# ====================================================================== (B) isomorphs
@njit(cache=True)
def iso_diag(sym, k, L, wx, wy):
    """For each lag d >= L: max over window starts p of wx*X + wy*Y for windows [p, p+L) and
    [p+d, p+d+L). Returns (diag_max[d], diag_argp[d])."""
    n = len(sym)
    cnt, ptr, occ = occ_lists(sym, k)
    nx = 0
    for s in range(k):
        nx += cnt[s] * (cnt[s] - 1) // 2
    # internal coincidences with gap < L, grouped by gap
    ix = np.empty(n * L, np.int64)
    ig = np.empty(n * L, np.int64)
    ni = 0
    for x in range(n):
        for g in range(1, L):
            if x + g < n and sym[x] == sym[x + g]:
                ix[ni] = x
                ig[ni] = g
                ni += 1
    cap = nx + ni * ni + 1
    ed = np.empty(cap, np.int64)
    elo = np.empty(cap, np.int64)
    ehi = np.empty(cap, np.int64)
    ew = np.empty(cap)
    ne = 0
    if wx != 0.0:
        for s in range(k):
            for u in range(ptr[s], ptr[s + 1]):
                for v in range(u + 1, ptr[s + 1]):
                    x, y = occ[u], occ[v]
                    d = y - x
                    if d < L:
                        continue
                    lo = max(0, x - L + 1)
                    hi = min(x, n - L - d)
                    if lo <= hi:
                        ed[ne], elo[ne], ehi[ne], ew[ne] = d, lo, hi, wx
                        ne += 1
    if wy != 0.0:
        for a in range(ni):
            for b in range(ni):
                if ig[a] != ig[b] or ix[b] - ix[a] < L:
                    continue
                x1, g = ix[a], ig[a]
                d = ix[b] - x1
                lo = max(0, x1 + g - L + 1)
                hi = min(x1, n - L - d)
                if lo <= hi:
                    ed[ne], elo[ne], ehi[ne], ew[ne] = d, lo, hi, wy
                    ne += 1
    dmax = np.zeros(n)
    darg = -np.ones(n, np.int64)
    if ne == 0:
        return dmax, darg
    order = np.argsort(ed[:ne] * (n + 1) + elo[:ne])
    i = 0
    pos = np.empty(2 * ne, np.int64)
    val = np.empty(2 * ne)
    while i < ne:
        d = ed[order[i]]
        j = i
        while j < ne and ed[order[j]] == d:
            j += 1
        m = 0
        for t in range(i, j):
            e = order[t]
            pos[m] = elo[e] * 2 + 1      # additions after removals at the same position
            val[m] = ew[e]
            m += 1
            pos[m] = (ehi[e] + 1) * 2
            val[m] = -ew[e]
            m += 1
        o2 = np.argsort(pos[:m])
        cur = 0.0
        best = 0.0
        bp = -1
        for t in range(m):
            cur += val[o2[t]]
            if cur > best + 1e-12:
                best = cur
                bp = pos[o2[t]] // 2
        dmax[d] = best
        darg[d] = bp
        i = j
    return dmax, darg


@njit(cache=True)
def iso_window_max(sym, k, Ls, wx, wy):
    mx = np.empty(len(Ls))
    n3 = np.empty(len(Ls))
    for li in range(len(Ls)):
        dm, _ = iso_diag(sym, k, Ls[li], wx, wy)
        mx[li] = dm.max()
        n3[li] = (dm >= 3 - 1e-9).sum()
    return mx, n3


@njit(cache=True)
def lr_diag(sym, k, kappa, minlag, maxlen):
    """Local alignment along each diagonal d: a coincidence on number s scores log(kappa / f_s)
    (same letter re-encoded with the same homophone w.p. kappa vs chance f_s), a miss log(1-kappa).
    Best segment of length <= min(maxlen, d) per diagonal (prefix sums + sliding-window minimum).
    Returns (best[d], start[d], length[d])."""
    n = len(sym)
    cnt = np.zeros(k)
    for s in sym:
        cnt[s] += 1
    lf = np.log(cnt / n)
    miss = np.log(1 - kappa)
    lk = np.log(kappa)
    best = np.zeros(n)
    bp = np.zeros(n, np.int64)
    bl = np.zeros(n, np.int64)
    pre = np.zeros(n + 1)
    dq = np.empty(n + 1, np.int64)
    for d in range(minlag, n):
        m = n - d
        cap = min(maxlen, d)
        for x in range(m):
            pre[x + 1] = pre[x] + (lk - lf[sym[x]] if sym[x] == sym[x + d] else miss)
        h = 0
        t = 0
        for e in range(1, m + 1):          # segment [j, e) with e - cap <= j <= e - 1
            j = e - 1
            while t > h and pre[dq[t - 1]] >= pre[j]:
                t -= 1
            dq[t] = j
            t += 1
            while dq[h] < e - cap:
                h += 1
            v = pre[e] - pre[dq[h]]
            if v > best[d]:
                best[d] = v
                bp[d] = dq[h]
                bl[d] = e - dq[h]
    return best, bp, bl


KAPPAS = np.array([0.05, 0.1, 0.2, 0.3])
LR_MAXLEN = 25


@njit(cache=True)
def lr_max(sym, k, kappas, minlag, maxlen):
    out = np.empty(len(kappas))
    for i in range(len(kappas)):
        b, _, _ = lr_diag(sym, k, kappas[i], minlag, maxlen)
        out[i] = b.max()
    return out


def westfall_young(obs_max, null_max):
    """obs_max (m,), null_max (reps, m): per-column upper p, the min-p and its family-wise p."""
    reps = len(null_max)
    p_obs = (1 + (null_max >= obs_max - 1e-9).sum(0)) / (reps + 1)
    ranks = np.empty_like(null_max)
    for j in range(null_max.shape[1]):
        col = null_max[:, j]
        ranks[:, j] = ((col[None, :] >= col[:, None] - 1e-9).sum(1)) / reps
    minp_null = ranks.min(1)
    minp = p_obs.min()
    p_fw = (1 + (minp_null <= minp + 1e-12).sum()) / (reps + 1)
    return p_obs, float(minp), float(p_fw)


def top_windows(c, L, wx=1.0, wy=1.0, k=10, plain=None):
    c = np.asarray(c)
    sym, vals = symbolize(c)
    dm, da = iso_diag(sym, len(vals), L, wx, wy)
    out = []
    for d in np.argsort(-dm)[:k]:
        if dm[d] <= 0:
            break
        p = int(da[d])
        q = p + int(d)
        a, b = list(map(int, c[p:p + L])), list(map(int, c[q:q + L]))
        rec = {"p": p, "q": q, "lag": int(d), "score": float(dm[d]), "seg1": a, "seg2": b,
               "same_offsets": [i for i in range(L) if a[i] == b[i]]}
        if plain is not None:
            s1, s2 = plain[p:p + L], plain[q:q + L]
            rec["plain1"], rec["plain2"] = s1, s2
            rec["plain_agree"] = sum(x == y for x, y in zip(s1, s2)) / L
        out.append(rec)
    return out


def top_lr(c, kappa, k=10, plain=None, maxlen=LR_MAXLEN):
    c = np.asarray(c)
    sym, vals = symbolize(c)
    best, bp, bl = lr_diag(sym, len(vals), kappa, 3, maxlen)
    out = []
    for d in np.argsort(-best)[:k]:
        p, L = int(bp[d]), int(bl[d])
        q = p + int(d)
        a, b = list(map(int, c[p:p + L])), list(map(int, c[q:q + L]))
        rec = {"p": p, "q": q, "lag": int(d), "len": L, "score": float(best[d]), "seg1": a, "seg2": b,
               "same_offsets": [i for i in range(L) if a[i] == b[i]]}
        if plain is not None:
            s1, s2 = plain[p:p + L], plain[q:q + L]
            rec["plain1"], rec["plain2"] = s1, s2
            rec["plain_agree"] = sum(x == y for x, y in zip(s1, s2)) / max(L, 1)
        out.append(rec)
    return out


# ====================================================================== one statistic vector
SL = {"cyc": slice(0, 4), "lr": slice(4, 8), "xy": slice(8, 14), "y": slice(14, 20), "xy_n3": slice(20, 26),
      "lr_uncapped": slice(26, 30)}
NSTAT = 30


def stat_vec(sym, k, cyc=True, iso=True, tri=True):
    v = np.full(NSTAT, np.nan)
    if cyc:
        s = cycle_summary(sym, k, NMAX, PLE, ER, SD, P0, tri)
        v[0], v[1], v[2] = s[0], s[1], s[2] / max(s[3], 1e-9)
        if tri:
            v[3] = s[4] / max(s[5], 1e-9)
    if iso:
        v[SL["lr"]] = lr_max(sym, k, KAPPAS, 3, LR_MAXLEN)
        v[SL["lr_uncapped"]] = lr_max(sym, k, KAPPAS, 3, len(sym))
        mx, n3 = iso_window_max(sym, k, LS, 1.0, 1.0)
        v[SL["xy"]], v[SL["xy_n3"]] = mx, n3
        v[SL["y"]] = iso_window_max(sym, k, LS, 0.0, 1.0)[0]
    return v


def stat_vec_c(c, **kw):
    sym, vals = symbolize(c)
    return stat_vec(sym, len(vals), **kw)


def evaluate(obs, nul):
    out = {"n_null": len(nul)}
    for i, name in enumerate(CYC_NAMES):
        if np.isnan(obs[i]) or np.isnan(nul[:, i]).all():
            continue
        pu, pl, z = compare(obs[i], nul[:, i])
        out[f"cyc_{name}"] = {"obs": obs[i], "null_mean": nul[:, i].mean(), "null_sd": nul[:, i].std(),
                              "z": z, "p_more_cycling": pu, "p_less_cycling": pl}
    if not np.isnan(obs[SL["lr"]]).any():
        for fam in ("lr", "xy", "y", "lr_uncapped"):
            p_each, minp, pfw = westfall_young(obs[SL[fam]], nul[:, SL[fam]])
            out[f"iso_{fam}"] = {"obs": obs[SL[fam]], "null_mean": nul[:, SL[fam]].mean(0),
                                 "null_q95": np.quantile(nul[:, SL[fam]], 0.95, axis=0),
                                 "p_each": p_each, "min_p": minp, "p_familywise": pfw}
        pu, _, z = compare(obs[SL["xy_n3"]], nul[:, SL["xy_n3"]])
        out["iso_xy_n_lags_ge3"] = {"obs": obs[SL["xy_n3"]], "null_mean": nul[:, SL["xy_n3"]].mean(0),
                                    "z": z, "p_more": pu}
    return out

# ====================================================================== synthetic encoders
FIRST = ("john william james thomas george robert samuel charles henry joseph david richard edward "
         "benjamin daniel peter andrew nathaniel jacob isaac jesse lewis alexander archibald").split()
LAST = ("smith johnson brown davis miller wilson moore taylor anderson jackson white harris martin "
        "thompson clark lewis walker hall allen young king wright hill scott green adams baker nelson "
        "carter mitchell roberts turner phillips campbell parker evans edwards collins stewart morris "
        "rogers reed cook morgan bell bailey cooper ward watson brooks wood ross perry powell hughes "
        "butler foster russell hamilton graham wallace dudley fisher ellis gibson marshall").split()
COUNTY = "bedford botetourt campbell franklin amherst albemarle augusta rockbridge buckingham pittsylvania".split()
STATE = "virginia kentucky tennessee carolina missouri".split()
REL = "wife brother father mother son sister".split()
TOWN = "lynchburg richmond liberty fincastle lexington staunton".split()


def b3_like_plaintext(rng, n, style="full"):
    """A list of parties in the style claimed for B3 (letters only, length n)."""
    ch = lambda xs: xs[int(rng.integers(len(xs)))]  # noqa: E731
    words = []
    while sum(map(len, words)) < n + 40:
        f, s = ch(FIRST), ch(LAST)
        if style == "terse":
            words += [f, s, ch(COUNTY) if rng.random() < 0.7 else ch(TOWN)]
            continue
        t = rng.integers(4)
        if t == 0:
            words += [f, s, "of", ch(COUNTY), "county", ch(STATE)]
        elif t == 1:
            words += [f, s, "next", "of", "kin", ch(REL), ch(FIRST), s, "of", ch(COUNTY), "county"]
        elif t == 2:
            words += [f, s, "residence", ch(TOWN), ch(STATE)]
        else:
            words += [f, s, ch(COUNTY), "county"]
    t = "".join(words)[:n]
    return np.frombuffer(t.encode(), np.uint8).astype(np.int64) - 97


def english_plaintext(rng, n):
    return M._plaintext(rng, n).astype(np.int64)


def key_positions(rng, n_words):
    key = M._proxy_key(rng, n_words)
    return [np.nonzero(key == L)[0] + 1 for L in range(26)]


def _avail(pos, ch):
    if len(pos[ch]):
        return ch
    return next(c for c in sorted(range(26), key=lambda c: abs(c - ch)) if len(pos[c]))


def enc_table(rng, plain, pos, H, p_rot=0.0, gamma=0.0, avoid=0):
    """Stationary table encoder: letter L has the first h_L = round(H * f_L) key positions as
    homophones; with prob p_rot the encoder takes the next homophone in key order (cyclic),
    otherwise a random one (weight exp(-gamma * rank)) and continues the cycle from there.
    avoid > 0: never reuse a number used in the last `avoid` positions if the letter has another."""
    tables, weights, cur = {}, {}, {}
    out = np.empty(len(plain), np.int64)
    for i, ch in enumerate(plain):
        ch = _avail(pos, int(ch))
        if ch not in tables:
            h = max(1, min(len(pos[ch]), int(round(H * ENG[ch]))))
            tables[ch] = pos[ch][:h]
            w = np.exp(-gamma * np.arange(h))
            weights[ch] = w / w.sum()
            cur[ch] = int(rng.integers(h))
        T = tables[ch]
        recent = set(out[max(0, i - avoid):i].tolist()) if avoid else ()
        for t in range(30):
            if p_rot > 0 and rng.random() < p_rot:
                cand = (cur[ch] + 1 + t) % len(T)
            else:
                cand = int(rng.choice(len(T), p=weights[ch]))
            if len(T) == 1 or T[cand] not in recent:
                break
        cur[ch] = cand
        out[i] = T[cand]
    return out


def enc_scan(rng, plain, pos, p, Lk):
    """M3's G_scan encoder (forward scan with skip, k-th occurrence, resets, marker preference),
    keeping one cipher number per plaintext letter so positions stay aligned."""
    out = np.empty(len(plain), np.int64)
    cur = int(rng.integers(1, Lk + 1))
    for i, ch in enumerate(plain):
        P = pos[_avail(pos, int(ch))]
        if rng.random() < p["r"]:
            cur = int(rng.integers(1, Lk + 1))
        start = cur + int(rng.integers(0, 2 * p["m"] + 1))
        k = 0
        while rng.random() > p["pk"] and k < 8:
            k += 1
        j = int(np.searchsorted(P, start, side="right")) + k
        if p["mu"] != 1.0 and j + 1 < len(P) and rng.random() < 0.5:
            a, b = P[j % len(P)], P[(j + 1) % len(P)]
            wa = p["mu"] if a % 10 == 0 else 1.0
            wb = p["mu"] if b % 10 == 0 else 1.0
            if rng.random() < wb / (wa + wb):
                j += 1
        cur = int(P[j % len(P)])
        out[i] = cur
    return out


def tune_table(n, target_distinct, target_ioc=None, p_rot=0.0, seed=0, key_words=4000, avoid=0):
    """Pick H (and gamma if target_ioc) so the table encoder matches B3's distinct count (and IoC)."""
    rng = np.random.default_rng(seed)
    samples = [(english_plaintext(rng, n), key_positions(rng, key_words)) for _ in range(6)]

    def measure(H, g):
        d, io = [], []
        for pl, pos in samples:
            c = enc_table(np.random.default_rng(1), pl, pos, H, p_rot, g, avoid)
            _, cnts = np.unique(c, return_counts=True)
            d.append(len(cnts))
            io.append((cnts * (cnts - 1)).sum() / (n * (n - 1)))
        return np.mean(d), np.mean(io)

    gammas = [0.0] if target_ioc is None else [0.0, 0.02, 0.04, 0.06, 0.08, 0.1, 0.13, 0.16, 0.2, 0.25, 0.3]
    best = None
    for g in gammas:
        lo, hi = 20.0, 3000.0
        for _ in range(12):
            mid = (lo + hi) / 2
            dd, io = measure(mid, g)
            if dd < target_distinct:
                lo = mid
            else:
                hi = mid
        dd, io = measure(lo, g)
        err = abs(dd - target_distinct) / target_distinct + (0 if target_ioc is None else abs(io - target_ioc) / target_ioc)
        if best is None or err < best[0]:
            best = (err, lo, g, dd, io)
    return {"H": best[1], "gamma": best[2], "distinct": best[3], "ioc": best[4]}


# ====================================================================== ABC model nulls
def abc_params(target, c, n, eps_count=150, top=1312, n_ref=2500, seed=0):
    """Parameter sets of the M3 generators accepted by ABC (key-free stats) for cipher c."""
    obs = M.stat_vector(c)
    kf = [i for i, s in enumerate(M.STAT_NAMES) if s != "next_occ_doi"]
    if target == "B3":
        f = np.load(ROOT / "data/derived/m3_ref_B3.npz")
        X, labels, params = f["X"], f["labels"], f["params"]
    else:  # small fresh reference table at this length
        rng = np.random.default_rng(seed)
        X, labels, params = [], [], []
        for model in M.SIMS:
            for _ in range(n_ref):
                p = M.PRIORS[model](rng, top)
                s = M.SIMS[model](rng, n, p)
                if len(s) < n * 0.9:
                    continue
                X.append(M.stat_vector(s))
                labels.append(model)
                params.append(json.dumps(p))
        X, labels, params = np.nan_to_num(np.array(X)), np.array(labels), np.array(params)
    sc = A._scale(X[:, kf])
    d = np.sqrt((((X[:, kf] - obs[kf]) / sc) ** 2).sum(1))
    idx = np.argsort(d)[:eps_count]
    return {"radius": float(d[idx].max()), "obs": obs, "kf": kf, "scale": sc,
            "accepted": [(str(labels[i]), json.loads(params[i])) for i in idx],
            "counts": {m: int((labels[idx] == m).sum()) for m in M.SIMS}}


def abc_null_sims(abc, n, model, want, seed=0, max_tries=40):
    """Posterior-predictive sequences of one model, kept only if within the ABC radius."""
    rng = np.random.default_rng(seed)
    acc = [p for m, p in abc["accepted"] if m == model]
    out = []
    if not acc:
        return out
    for _ in range(want * max_tries):
        p = acc[int(rng.integers(len(acc)))]
        s = M.SIMS[model](rng, n, p)
        if len(s) < n:
            continue
        x = M.stat_vector(s)
        d = np.sqrt((((x[abc["kf"]] - abc["obs"][abc["kf"]]) / abc["scale"]) ** 2).sum())
        if d <= abc["radius"]:
            out.append(np.asarray(s[:n]))
            if len(out) >= want:
                break
    return out


# ====================================================================== experiments
PARTS = ROOT / "data/derived/cycles_isomorphs"


def r4(x):
    if isinstance(x, dict):
        return {str(k): r4(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [r4(v) for v in x]
    if isinstance(x, np.ndarray):
        return r4(x.tolist())
    if isinstance(x, (float, np.floating)):
        return None if np.isnan(x) else round(float(x), 4)
    if isinstance(x, (np.integer, np.bool_)):
        return x.item()
    return x


def save_part(name, obj):
    PARTS.mkdir(parents=True, exist_ok=True)
    (PARTS / f"{name}.json").write_text(json.dumps(r4(obj), indent=1))
    print(f"saved part {name}", flush=True)


def targets():
    C = S.load_ciphers()
    return {"B3": np.asarray(C["B3"]), "B1_part2": np.asarray(C["B1"][206:])}


# ---------------------------------------------------------------- model-based nulls (ABC)
def build_model_sims(n_each=300):
    C = S.load_ciphers()
    meta, sims = {}, {}
    for t, (c, n, top, eps) in {"B3": (list(C["B3"]), 618, 1312, 150),
                                "B1_part2": (list(C["B1"][206:]), 314, 3000, 100)}.items():
        t0 = time.time()
        abc = abc_params(t, c, n, eps_count=eps, top=top)
        meta[t] = {"accepted_counts": abc["counts"], "radius": abc["radius"],
                   "accepted_params": abc["accepted"]}
        for m in ("H_walk", "G_scan", "H_doi"):
            s = abc_null_sims(abc, n, m, n_each, seed=11)
            sims[f"{t}|{m}"] = np.array(s) if s else np.zeros((0, n), np.int64)
        meta[t]["model_null_sizes"] = {m: len(sims[f"{t}|{m}"]) for m in ("H_walk", "G_scan", "H_doi")}
        print(t, meta[t]["accepted_counts"], meta[t]["model_null_sizes"], f"{time.time() - t0:.0f}s", flush=True)
    PARTS.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(PARTS / "model_sims.npz", **{k.replace("|", "__"): v for k, v in sims.items()})
    save_part("abc", meta)


def load_model_sims(target):
    f = np.load(PARTS / "model_sims.npz")
    return {f"model_{k.split('__')[1]}": f[k] for k in f.files if k.startswith(target + "__")}


def b3_scan_params():
    meta = json.loads((PARTS / "abc.json").read_text())
    return [p for m, p in meta["B3"]["accepted_params"] if m == "G_scan"]


# ---------------------------------------------------------------- analysis of one cipher
def analyze_cipher(c, reps=1000, kinds=tuple(NULL_KINDS), model_sims=None, plain=None, tri=True, seed=0):
    sym, vals = symbolize(c)
    k = len(vals)
    obs = stat_vec(sym, k, tri=tri)
    res = {"n": len(c), "distinct": k, "nulls": {}}
    for kind in kinds:
        t0 = time.time()
        smp = null_samples(sym, kind, reps, seed + 17 * len(kind))
        nul = np.array([stat_vec(s, k, tri=tri) for s in smp])
        res["nulls"][kind] = evaluate(obs, nul)
        print(f"   null {kind}: {time.time() - t0:.0f}s", flush=True)
    for name, sims in (model_sims or {}).items():
        if len(sims) < 20:
            continue
        nul = np.array([stat_vec_c(s, tri=tri) for s in sims])
        res["nulls"][name] = evaluate(obs, nul)
    res["top_lr_kappa0.05"] = top_lr(c, 0.05, plain=plain)
    res["top_lr_kappa0.1"] = top_lr(c, 0.1, plain=plain)
    res["top_lr_kappa0.3"] = top_lr(c, 0.3, plain=plain)
    res["top_lr_uncapped_kappa0.05"] = top_lr(c, 0.05, k=5, plain=plain, maxlen=len(c))
    res["top_windows_L8"] = top_windows(c, 8, plain=plain)
    res["top_pattern_windows_L12"] = top_windows(c, 12, wx=0.0, plain=plain)
    return res


def b2_cycle_classes(reps=1000, kinds=("shuffle", "block50", "recency", "recency_local50")):
    """Did Beale rotate homophones in B2? Same-letter vs different-letter pairs (truth known)."""
    C = S.load_ciphers()
    letters, _ = S.load_doi()
    c = np.asarray(C["B2"])
    sym, vals = symbolize(c)
    k = len(vals)
    lab = np.array([letters.get(int(v), "?") for v in vals])
    names = ["z_same", "z_diff", "z_same_minus_diff", "lp_same", "lp_diff"]

    def classes(sy):
        Aa, Bb, R, Z, LP, cnt = cycle_pairs(sy, k, NMAX, PLE, ER, SD)
        same = lab[Aa] == lab[Bb]
        return np.array([Z[same].mean(), Z[~same].mean(), Z[same].mean() - Z[~same].mean(),
                         LP[same].mean(), LP[~same].mean()]), int(same.sum()), int((~same).sum())

    obs, ns, nd = classes(sym)
    res = {"n_pairs_same_letter": ns, "n_pairs_diff_letter": nd, "observed": dict(zip(names, obs)), "nulls": {}}
    for kind in kinds:
        nul = np.array([classes(s)[0] for s in null_samples(sym, kind, reps, 5 + len(kind))])
        pu, pl, z = compare(obs, nul)
        res["nulls"][kind] = {"null_mean": dict(zip(names, nul.mean(0))), "z": dict(zip(names, z)),
                              "p_more_cycling": dict(zip(names, pu)), "p_less_cycling": dict(zip(names, pl))}
    # re-encode B2's own plaintext with Beale's own homophone sets and usage frequencies, no rotation,
    # with and without a "do not reuse a number used in the last g positions" rule
    plain = S.decode(C["B2"], letters)
    use = {}
    for x, ch in zip(c, plain):
        use.setdefault(ch, {}).setdefault(int(x), 0)
        use[ch][int(x)] += 1
    lab_of = {v: lab[i] for i, v in enumerate(vals.tolist())}
    rng = np.random.default_rng(0)
    reenc = {}
    for g in (0, 2, 5, 10, 20):
        vals_ = []
        for _ in range(40):
            out = []
            for ch in plain:
                hs = list(use[ch])
                w = np.array([use[ch][h] for h in hs], float)
                w /= w.sum()
                for _t in range(50):
                    x = hs[rng.choice(len(hs), p=w)]
                    if g == 0 or len(hs) == 1 or x not in out[-g:]:
                        break
                out.append(x)
            sy = np.searchsorted(vals, np.array(out))
            vals_.append(classes(sy)[0])
        vals_ = np.array(vals_)
        reenc[f"avoid_last_{g}"] = {"mean": dict(zip(names, vals_.mean(0))), "sd": dict(zip(names, vals_.std(0)))}
    res["reencode_B2_plaintext_no_rotation"] = reenc
    return res


# ---------------------------------------------------------------- power / calibration
def power_eval(c, kinds, reps, seed, cyc, iso):
    sym, vals = symbolize(c)
    k = len(vals)
    obs = stat_vec(sym, k, cyc=cyc, iso=iso, tri=False)
    out = {}
    for kind in kinds:
        nul = np.array([stat_vec(s, k, cyc=cyc, iso=iso, tri=False) for s in null_samples(sym, kind, reps, seed)])
        d = {}
        if cyc:
            pu, pl, _ = compare(obs[:3], nul[:, :3])
            d["cyc_p_more"], d["cyc_p_less"] = pu, pl
        if iso:
            d["lr_pfw"] = westfall_young(obs[SL["lr"]], nul[:, SL["lr"]])[2]
            d["xy_pfw"] = westfall_young(obs[SL["xy"]], nul[:, SL["xy"]])[2]
            d["lru_pfw"] = westfall_young(obs[SL["lr_uncapped"]], nul[:, SL["lr_uncapped"]])[2]
        out[kind] = d
    return out


def _rates(evals, key, idx=None, alpha=0.05):
    v = [e[key] if idx is None else e[key][idx] for e in evals]
    return float(np.mean(np.asarray(v) < alpha))


def cycle_power(n=618, n_ciphers=40, reps=100, seed=0, target=263, part="cycles_power", models=True,
                kinds=("shuffle", "block50", "recency", "recency_local50")):
    rng = np.random.default_rng(seed)
    cfgs = {"random_choice": (0.0, 0), "random_avoid10": (0.0, 10),
            "rotate50_avoid10": (0.5, 10), "rotate80_avoid10": (0.8, 10), "rotate100": (1.0, 0)}
    out = {"n": n, "target_distinct": target}
    for name, (pr, av) in cfgs.items():
        t0 = time.time()
        tune = tune_table(n, target, p_rot=pr, avoid=av, seed=seed)
        evals, ds = [], []
        for i in range(n_ciphers):
            c = enc_table(rng, english_plaintext(rng, n), key_positions(rng, 4000), tune["H"], pr, 0.0, av)
            ds.append(len(set(c.tolist())))
            evals.append(power_eval(c, kinds, reps, 100 + i, True, False))
        out[name] = {"p_rot": pr, "avoid_last": av, "H": tune["H"], "mean_distinct": float(np.mean(ds)),
                     "n_ciphers": n_ciphers, "reps": reps,
                     "reject_more_cycling": {kd: {s: _rates([e[kd] for e in evals], "cyc_p_more", j)
                                                  for j, s in enumerate(CYC_NAMES[:3])} for kd in kinds},
                     "reject_less_cycling_mean_lp": {kd: _rates([e[kd] for e in evals], "cyc_p_less", 0) for kd in kinds}}
        print(f"  cycles {name} ({time.time() - t0:.0f}s): {json.dumps(r4(out[name]['reject_more_cycling']))}", flush=True)
    sims = load_model_sims("B3") if models else {}
    for m in ("model_G_scan", "model_H_walk"):
        S_ = sims.get(m, [])[:n_ciphers]
        evals = [power_eval(c, kinds, reps, 300 + i, True, False) for i, c in enumerate(S_)]
        if not evals:
            continue
        out[f"{m}_B3fit_no_rotation"] = {
            "n_ciphers": len(evals), "reps": reps,
            "reject_more_cycling": {kd: {s: _rates([e[kd] for e in evals], "cyc_p_more", j)
                                         for j, s in enumerate(CYC_NAMES[:3])} for kd in kinds},
            "reject_less_cycling_mean_lp": {kd: _rates([e[kd] for e in evals], "cyc_p_less", 0) for kd in kinds}}
        print(f"  cycles {m}: {json.dumps(r4(out[f'{m}_B3fit_no_rotation']['reject_more_cycling']))}", flush=True)
    save_part(part, out)


def plaintext_repeats(plain, minlen=6):
    """number of maximal aligned repeats (lag d, run of >= minlen equal letters)."""
    s = np.frombuffer(plain.encode(), np.uint8)
    n = len(s)
    reps = 0
    for d in range(minlen, n):
        eq = s[:n - d] == s[d:]
        run = 0
        for e in eq:
            if e:
                run += 1
            else:
                reps += run >= minlen
                run = 0
        reps += run >= minlen
    return reps


def iso_power(n=618, n_ciphers=40, reps=100, seed=1, target=263, ioc=0.00467, part="isomorphs_power",
              encoders=("table_B3reuse", "scan_B3fit"), real=True):
    kinds = ("shuffle", "recency_local50")
    rng = np.random.default_rng(seed)
    t_tab = tune_table(n, target, target_ioc=ioc, seed=seed)
    print("  table encoder tuned to distinct count and IoC:", t_tab, flush=True)
    out = {"n": n, "target_distinct": target, "target_ioc": ioc, "table_tuning": t_tab}
    scan_params = b3_scan_params()
    C = S.load_ciphers()
    letters, _ = S.load_doi()
    b2, b2p = np.asarray(C["B2"]), S.decode(C["B2"], letters)
    cfgs = [(f"{enc}/{style}", enc, style) for enc in encoders
            for style in ("names_full", "names_terse", "english")]
    if real:
        cfgs += [("B2_first618_real", "b2", None), ("B2_full_real", "b2full", None)]
    for name, kind, style in cfgs:
        t0 = time.time()
        nc = n_ciphers if kind in ("table_B3reuse", "scan_B3fit") else 1
        evals, ds, nrep, top_true = [], [], [], 0
        for i in range(nc):
            if nc > 1:
                if style == "english":
                    pl = english_plaintext(rng, n)
                else:
                    pl = b3_like_plaintext(rng, n, style.split("_")[1])
                if kind == "table_B3reuse":
                    c = enc_table(rng, pl, key_positions(rng, 4000), t_tab["H"], 0.0, t_tab["gamma"])
                else:
                    p = scan_params[int(rng.integers(len(scan_params)))]
                    c = enc_scan(rng, pl, key_positions(rng, p["L"]), p, p["L"])
                ptxt = "".join(chr(97 + x) for x in pl)
            elif kind == "b2":
                c, ptxt = b2[:n], b2p[:n]
            else:
                c, ptxt = b2, b2p
            nrep.append(plaintext_repeats(ptxt))
            ds.append(len(set(c.tolist())))
            evals.append(power_eval(c, kinds, reps if nc > 1 else 500, 500 + i, False, True))
            tl = top_lr(c, 0.1, k=1, plain=ptxt)
            top_true += bool(tl) and tl[0]["plain_agree"] >= 0.6 and tl[0]["len"] >= 3
        out[name] = {"n_ciphers": nc, "mean_distinct": float(np.mean(ds)),
                     "mean_aligned_repeats_ge6_letters": float(np.mean(nrep)),
                     "power_lr": {kd: _rates([e[kd] for e in evals], "lr_pfw") for kd in kinds},
                     "power_window_xy": {kd: _rates([e[kd] for e in evals], "xy_pfw") for kd in kinds},
                     "power_lr_uncapped": {kd: _rates([e[kd] for e in evals], "lru_pfw") for kd in kinds},
                     "top_lr_hit_is_true_repeat": top_true / nc}
        if nc == 1:
            out[name]["p_familywise"] = {kd: {"lr": evals[0][kd]["lr_pfw"], "xy": evals[0][kd]["xy_pfw"],
                                              "lr_uncapped": evals[0][kd]["lru_pfw"]} for kd in kinds}
        print(f"  iso {name} ({time.time() - t0:.0f}s): {json.dumps(r4(out[name]))}", flush=True)
    save_part(part, out)


def power_b1p2():
    """Power at B1 part 2's size (314 numbers, 215 distinct; table encoders only, no B3 fits)."""
    c = targets()["B1_part2"]
    _, cnt = np.unique(c, return_counts=True)
    ioc = float((cnt * (cnt - 1)).sum() / (len(c) * (len(c) - 1)))
    cycle_power(n=len(c), target=len(cnt), part="cycles_power_B1p2", models=False,
                kinds=("shuffle", "recency", "recency_local50"))
    iso_power(n=len(c), target=len(cnt), ioc=ioc, part="isomorphs_power_B1p2", encoders=("table_B3reuse",), real=False)


def iso_fpr(n=618, n_ciphers=40, reps=100, seed=2):
    """False-positive rate of the isomorph tests on sources with no plaintext word repeats:
    i.i.d. letters (English frequencies) through the B3-reuse table and the B3-fitted scan encoder,
    and the letter-free H_walk sequences accepted by ABC for B3."""
    kinds = ("shuffle", "recency_local50")
    rng = np.random.default_rng(seed)
    t_tab = tune_table(n, 263, target_ioc=0.00467, seed=1)
    scan_params = b3_scan_params()
    hwalk = load_model_sims("B3").get("model_H_walk", [])
    out = {}
    for name in ("table_B3reuse/iid_letters", "scan_B3fit/iid_letters", "model_H_walk_B3fit"):
        t0 = time.time()
        evals = []
        for i in range(n_ciphers):
            pl = rng.choice(26, size=n, p=ENG)
            if name.startswith("table"):
                c = enc_table(rng, pl, key_positions(rng, 4000), t_tab["H"], 0.0, t_tab["gamma"])
            elif name.startswith("scan"):
                p = scan_params[int(rng.integers(len(scan_params)))]
                c = enc_scan(rng, pl, key_positions(rng, p["L"]), p, p["L"])
            else:
                c = hwalk[i]
            evals.append(power_eval(np.asarray(c), kinds, reps, 700 + i, False, True))
        out[name] = {"n_ciphers": n_ciphers,
                     "reject_lr": {kd: _rates([e[kd] for e in evals], "lr_pfw") for kd in kinds},
                     "reject_window_xy": {kd: _rates([e[kd] for e in evals], "xy_pfw") for kd in kinds},
                     "reject_lr_uncapped": {kd: _rates([e[kd] for e in evals], "lru_pfw") for kd in kinds}}
        print(f"  iso FPR {name} ({time.time() - t0:.0f}s): {json.dumps(r4(out[name]))}", flush=True)
    save_part("isomorphs_fpr", out)


def b3_vs_alternatives(n=618, n_sims=200, seed=3):
    """Where does B3's isomorph statistic fall among B3-sized encodings of candidate plaintexts?
    Reports P(simulated statistic <= B3's) per kappa (lower tail: how often an encoder of that kind
    leaves isomorph evidence as weak as B3's) and P(max window X+Y at L=8 <= B3's)."""
    rng = np.random.default_rng(seed)
    b3 = targets()["B3"]
    obs = stat_vec_c(b3, cyc=False, tri=False)
    t_tab = tune_table(n, 263, target_ioc=0.00467, seed=1)
    scan_params = b3_scan_params()
    hwalk = load_model_sims("B3").get("model_H_walk", [])
    out = {"B3_lr": obs[SL["lr"]], "B3_xy": obs[SL["xy"]]}
    li8 = int(np.nonzero(LS == 8)[0][0])
    # table encoders that avoid recently used numbers (as B2's and, by its recency profile, B3's
    # encoder did) and that partly rotate homophones, tuned to B3's distinct count
    extra = {"table_avoid10": (0.0, 10), "table_rot50_avoid10": (0.5, 10), "table_rot80_avoid10": (0.8, 10)}
    tunes = {k: tune_table(n, 263, p_rot=pr, avoid=av, seed=1) for k, (pr, av) in extra.items()}
    out["extra_table_tuning"] = tunes
    for name in ("table_B3reuse/names_full", "table_B3reuse/names_terse", "table_B3reuse/english",
                 "table_avoid10/names_full", "table_avoid10/names_terse",
                 "table_rot50_avoid10/names_full", "table_rot80_avoid10/names_full",
                 "scan_B3fit/names_full", "scan_B3fit/names_terse", "scan_B3fit/english",
                 "scan_B3fit/iid_letters", "model_H_walk_B3fit"):
        V = []
        for i in range(n_sims if not name.startswith("model") else min(n_sims, len(hwalk))):
            enc, style = name.split("/") if "/" in name else (name, None)
            if style == "english":
                pl = english_plaintext(rng, n)
            elif style == "iid_letters":
                pl = rng.choice(26, size=n, p=ENG)
            elif style:
                pl = b3_like_plaintext(rng, n, style.split("_")[1])
            if enc == "table_B3reuse":
                c = enc_table(rng, pl, key_positions(rng, 4000), t_tab["H"], 0.0, t_tab["gamma"])
            elif enc in extra:
                pr, av = extra[enc]
                c = enc_table(rng, pl, key_positions(rng, 4000), tunes[enc]["H"], pr, 0.0, av)
            elif enc == "scan_B3fit":
                p = scan_params[int(rng.integers(len(scan_params)))]
                c = enc_scan(rng, pl, key_positions(rng, p["L"]), p, p["L"])
            else:
                c = hwalk[i]
            V.append(stat_vec_c(np.asarray(c), cyc=False, tri=False))
        V = np.array(V)
        out[name] = {"n": len(V), "sim_mean_lr": V[:, SL["lr"]].mean(0),
                     "P_sim_lr_le_B3": (V[:, SL["lr"]] <= obs[SL["lr"]] + 1e-9).mean(0),
                     "P_sim_lr_le_B3_all_kappas": float((V[:, SL["lr"]] <= obs[SL["lr"]] + 1e-9).all(1).mean()),
                     "P_sim_xyL8_le_B3": float((V[:, SL["xy"]][:, li8] <= obs[SL["xy"]][li8] + 1e-9).mean())}
        print(f"  {name}: {json.dumps(r4(out[name]))}", flush=True)
    save_part("isomorphs_B3_vs_alternatives", out)


def run_b2():
    C = S.load_ciphers()
    letters, _ = S.load_doi()
    res = {"cycle_classes": b2_cycle_classes()}
    print(json.dumps(r4(res["cycle_classes"]["observed"])), flush=True)
    res["analysis"] = analyze_cipher(np.asarray(C["B2"]), reps=500, kinds=("shuffle", "block50", "recency", "recency_local50"),
                                     plain=S.decode(C["B2"], letters))
    save_part("B2_control", res)


def run_observe(which=("B3", "B1_part2")):
    for t, c in targets().items():
        if t not in which:
            continue
        print(f"observing {t} ...", flush=True)
        save_part(f"observe_{t}", analyze_cipher(c, model_sims=load_model_sims(t)))


def merge():
    res = {"meta": {"B1_part2_slice": "C['B1'][206:]", "kappas": KAPPAS.tolist(), "window_lengths": LS.tolist(),
                    "recency_gaps": QG.tolist(), "null_kinds": {k: {"w": v[0], "recency_matched": v[1]} for k, v in NULL_KINDS.items()}}}
    for f in sorted(PARTS.glob("*.json")):
        d = json.loads(f.read_text())
        if f.stem == "abc":
            for t in d:
                d[t].pop("accepted_params", None)
        res[f.stem] = d
    OUT_JSON.write_text(json.dumps(res, indent=1))
    print("wrote", OUT_JSON)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    steps = {"abc": build_model_sims, "b2": run_b2, "power_cycles": cycle_power, "power_iso": iso_power,
             "fpr_iso": iso_fpr, "power_b1p2": power_b1p2, "observe": run_observe, "b3_vs_alt": b3_vs_alternatives,
             "merge": merge}
    if cmd == "all":
        for name in ("abc", "b2", "power_cycles", "power_iso", "fpr_iso", "power_b1p2", "observe", "b3_vs_alt", "merge"):
            print(f"== {name}", flush=True)
            steps[name]()
    elif cmd == "observe" and len(sys.argv) > 2:
        run_observe(tuple(sys.argv[2:]))
    else:
        steps[cmd]()


if __name__ == "__main__":
    main()
