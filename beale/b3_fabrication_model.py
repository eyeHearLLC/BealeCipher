"""B3: is it better explained as a fabrication (a person inventing numbers) or as a genuine encoding?

ABC model choice on a pre-registered set of FIT statistics, then posterior-predictive checks on
HELD-OUT statistics that were fixed in this file before any simulation was run (see PREREG).

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.b3_fabrication_model          # everything (~20 min)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.b3_fabrication_model build    # B3 prior tables (~5 min)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.b3_fabrication_model analyze  # B3 main analysis (~8 min)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.b3_fabrication_model explore  # post-hoc extended models (~9 min)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.b3_fabrication_model b1p2     # same models on B1[206:]
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.b3_fabrication_model pilot    # timing / sanity run

Output: results/B3_fabrication_model.json (simulations cached in data/derived/b3_fabrication/).

Inference
---------
Stage 1: rejection ABC on 300k prior-predictive simulations per model (coarse tolerance).
Stage 2: importance-sampling ABC. For each model a proposal (defensive mixture: 20% prior, 80% a
multivariate t fitted to its 2000 nearest stage-1 draws in logit-unit-cube space) gives 300k draws with
weights prior/proposal; the evidence P_prior(distance < eps) is estimated for a grid of eps, which gives
the Bayes factor at much smaller tolerance than stage 1, with bootstrap Monte-Carlo error. The posterior
(draws within eps = 2.5, resampled by weight) feeds the posterior-predictive checks. The FIT-stat Bayes
factor is calibrated by scoring pseudo-data from each model's posterior predictive the same way.

Models
------
Every model writes the whole sequence one number at a time from a current position `pos` (the last
number written). F and the G_scan models share every habit and its parametrization; they differ only in
how the next number is found from the position.

Shared habits (F and G_scan):
  restart       w.p. p_r per number the writer leaves his place and starts again (also when he runs off
                the page / key). Habit drift: p_r = p_r1 for the first tau*n numbers, p_r2 afterwards.
  restart point the 'top region' U(1..R) or, w.p. q, anywhere on the page/key U(1..L).
  p_b           w.p. p_b a non-restart move goes backwards instead of forwards.
  dmin          a non-restart move is never <= dmin (minimum forward/backward step). Not applied after
                a restart, which is a fresh pick.
  a_rec         recency avoidance: a number used in the last 20 positions is rejected w.p. a_rec.
  a10           round-number avoidance: a multiple of 10 is rejected w.p. a10.
  rho           favorite re-use: w.p. rho the writer takes an already-used number within +-20 of the
                one he was about to write (F) / an already-used homophone of the letter within +-20 of
                where his scan starts (G_scan).
F        fabrication: 'eye drifting down a numbered page'. Non-restart move = lognormal step
         (median mu, log-sd sigma). No key, no letters.
G_scan_E genuine: scans a real key text (word initials of a random window of the 31-book period corpus,
         M3's INIT) for the plaintext letter. Non-restart move: skip dmin+1+U{0..m} words, then take the
         k-th next word with the right initial (k-1 ~ Geometric(pk), capped at 8). Plaintext = English.
G_scan_N the same encoder; plaintext = a list of names, relatives and residences (generator below).
G_table_E genuine table encoder like B2's: letter L's homophones are its positions in the key, rank r
         chosen with weight exp(-gamma r) (B2's preference for early words). To give it a chance at
         B3's drift it also has a sequential habit: w.p. p_s (p_s1 -> p_s2 at tau) take the first
         homophone after the last number + dmin. p_s = 0 is B2's encoder. a_rec, a10 as above.
G_table_N the same with the names-list plaintext.
Extended models (post hoc, `explore`): *_x = the same plus a hundred-mark jump habit (hm; F and G_scan) and
a novelty habit (rho < 0 for F / G_scan, nu for G_table: an already-used number is rejected w.p. |rho|).
Counterfactuals on the genuine posteriors: dmin = 0, and a letter-scrambled plaintext (English unigram
frequencies without bigram structure, as after a transposition of the letters).
"""
import os

os.environ.setdefault("NUMBA_NUM_THREADS", "2")

import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
from numba import njit, prange  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.m3_models import INIT, LETTERS  # noqa: E402

CACHE = ROOT / "data/derived/b3_fabrication"
OUT_JSON = ROOT / "results/B3_fabrication_model.json"
C = S.load_ciphers()
B3 = np.array(C["B3"], np.int64)
B1P2 = np.array(C["B1"][206:], np.int64)
KEY = INIT.astype(np.int8)
ENG = LETTERS.astype(np.int8)
SNAP = 20   # favorite re-use window (fixed, both families)
W_REC = 20  # recency window (fixed, both families)

# ============================================================================ pre-registration
# Fixed before any simulation was run. FIT stats are the only ones the ABC sees (model choice and
# parameter posterior). HELD stats are used only for posterior-predictive checks.
FIT_STATS = ["distinct_ratio", "sc_lag1", "sc_Q1", "frac_up", "frac_small_up", "run_median_log",
             "mult10_tokens", "value_median_log", "value_q90_log", "reuse_le20"]
HELD_STATS = ["acf_lag2", "acf_lag3", "sc_Q2", "sc_Q3", "sc_Q4", "run_P_le3", "run_P_le10",
              "tiny_steps_le3", "longest_inc_run", "n_rising_runs", "mult10_distinct", "repeated_pairs_R1",
              "top10_share", "singleton_share", "max_uses", "reuse_le5", "reuse_gap_median_log",
              "frac_big_down", "lastdigit_chi2_distinct", "tens_chi2_distinct", "value_max_log",
              "value_q25_log", "coverage_1_99"]
STAT_NAMES = FIT_STATS + HELD_STATS
NST = len(STAT_NAMES)
PREREG = {
    "fit_stats": FIT_STATS, "held_out_stats": HELD_STATS,
    "rationale": ("FIT = the coarse shape every model must match to be in the running (reuse level, drift "
                  "strength and its first-quarter absence, step balance and size, round-number rate, where on "
                  "the page the numbers lie, short-range reuse). HELD = finer structure none of the models was "
                  "tuned to: memory beyond lag 1, the later quarters, the tiny-step deficit (run_P_le3, "
                  "tiny_steps), run structure, which numbers get reused and how often (R1, top-10, singletons, "
                  "max uses, coverage of 1..99), reuse timescales, big backward jumps, digit patterns, tails."),
    "key_questions": {"run_P_le3": "rising runs never step <= 3 (B3: 0 of 220)",
                      "repeated_pairs_R1": "only 2 repeated consecutive pairs"},
    "fixed_before_simulation": True,
}


# ============================================================================ statistics
@njit(cache=True)
def _pearson(x, y):
    n = len(x)
    if n < 3:
        return 0.0
    mx = x.mean()
    my = y.mean()
    sxy = 0.0
    sxx = 0.0
    syy = 0.0
    for i in range(n):
        a = x[i] - mx
        b = y[i] - my
        sxy += a * b
        sxx += a * a
        syy += b * b
    if sxx <= 0 or syy <= 0:
        return 0.0
    return sxy / np.sqrt(sxx * syy)


@njit(cache=True)
def _q(sorted_a, p):
    """linear-interpolation quantile of a sorted array (numpy default)."""
    n = len(sorted_a)
    h = (n - 1) * p
    lo = int(np.floor(h))
    hi = min(lo + 1, n - 1)
    return sorted_a[lo] + (h - lo) * (sorted_a[hi] - sorted_a[lo])


@njit(cache=True)
def stat_vec(c):
    n = len(c)
    out = np.zeros(NST)
    mx = 0
    for x in c:
        if x > mx:
            mx = x
    cnt = np.zeros(mx + 1, np.int64)
    for x in c:
        cnt[x] += 1
    k = 0
    for v in range(mx + 1):
        if cnt[v] > 0:
            k += 1
    a = c.astype(np.float64)
    # ---------------- FIT
    out[0] = k / n
    out[1] = _pearson(a[:-1], a[1:])
    q = n // 4
    scq = np.zeros(4)
    for j in range(4):
        seg = a[j * q:(j + 1) * q]
        scq[j] = _pearson(seg[:-1], seg[1:])
    out[2] = scq[0]
    d = c[1:] - c[:-1]
    nup = 0
    nsmall = 0
    tiny = 0
    nbig = 0
    for x in d:
        if x > 0:
            nup += 1
            if x <= 30:
                nsmall += 1
        if abs(x) <= 3:
            tiny += 1
        if x < -100:
            nbig += 1
    out[3] = nup / (n - 1)
    out[4] = nsmall / (n - 1)
    # rising runs (>= 4 numbers) and their steps
    steps = np.empty(n, np.int64)
    ns = 0
    nruns = 0
    longest = 1
    start = 0
    for i in range(1, n + 1):
        if i < n and c[i] > c[i - 1]:
            continue
        ln = i - start
        if ln > longest:
            longest = ln
        if ln >= 4:
            nruns += 1
            for t in range(start + 1, i):
                steps[ns] = c[t] - c[t - 1]
                ns += 1
        start = i
    if ns == 0:
        steps[0] = 100
        ns = 1
    st = np.sort(steps[:ns])
    out[5] = np.log(_q(st.astype(np.float64), 0.5))
    m10 = 0
    for x in c:
        if x % 10 == 0:
            m10 += 1
    out[6] = m10 / n
    sa = np.sort(a)
    out[7] = np.log(_q(sa, 0.5))
    out[8] = np.log(_q(sa, 0.9))
    last = np.full(mx + 1, -1, np.int64)
    gaps = np.empty(n, np.int64)
    ng = 0
    for i in range(n):
        x = c[i]
        if last[x] >= 0:
            gaps[ng] = i - last[x]
            ng += 1
        last[x] = i
    r20 = 0
    r5 = 0
    for t in range(ng):
        if gaps[t] <= 20:
            r20 += 1
        if gaps[t] <= 5:
            r5 += 1
    out[9] = r20
    # ---------------- HELD
    out[10] = _pearson(a[:-2], a[2:])
    out[11] = _pearson(a[:-3], a[3:])
    out[12] = scq[1]
    out[13] = scq[2]
    out[14] = scq[3]
    le3 = 0
    le10 = 0
    for t in range(ns):
        if st[t] <= 3:
            le3 += 1
        if st[t] <= 10:
            le10 += 1
    out[15] = le3 / ns
    out[16] = le10 / ns
    out[17] = tiny
    out[18] = longest
    out[19] = nruns
    k10 = 0
    for v in range(10, mx + 1, 10):
        if cnt[v] > 0:
            k10 += 1
    out[20] = k10 / k
    keys = np.empty(n - 1, np.int64)
    for i in range(n - 1):
        keys[i] = c[i] * (mx + 1) + c[i + 1]
    keys = np.sort(keys)
    dup = 0
    for i in range(1, n - 1):
        if keys[i] == keys[i - 1]:
            dup += 1
    out[21] = dup
    cs = np.sort(cnt)[::-1]
    top = 0
    for t in range(min(10, len(cs))):
        top += cs[t]
    out[22] = top / n
    single = 0
    for v in range(mx + 1):
        if cnt[v] == 1:
            single += 1
    out[23] = single / k
    out[24] = cs[0]
    out[25] = r5
    if ng > 0:
        out[26] = np.log(_q(np.sort(gaps[:ng]).astype(np.float64), 0.5))
    else:
        out[26] = np.log(n)
    out[27] = nbig / (n - 1)
    ld = np.zeros(10)
    tens = np.zeros(10)
    nt = 0
    for v in range(1, mx + 1):
        if cnt[v] > 0:
            ld[v % 10] += 1
            if v >= 100:
                tens[(v % 100) // 10] += 1
                nt += 1
    e = k / 10.0
    chi = 0.0
    for j in range(10):
        chi += (ld[j] - e) ** 2 / e
    out[28] = chi
    chi = 0.0
    if nt > 0:
        e = nt / 10.0
        for j in range(10):
            chi += (tens[j] - e) ** 2 / e
    out[29] = chi
    out[30] = np.log(sa[-1])
    out[31] = np.log(_q(sa, 0.25))
    cov = 0
    for v in range(1, min(100, mx + 1)):
        if cnt[v] > 0:
            cov += 1
    out[32] = cov / 99.0
    return out


# ============================================================================ simulators
@njit(cache=True)
def _restart(R, q, L, hm):
    """restart point: the top region U(1..R), or w.p. q anywhere U(1..L). Exploratory habit hm (0 in the
    pre-registered models): an 'anywhere' jump lands on a hundred mark w.p. hm. Returns (point, is_mark)."""
    if np.random.random() < q:
        if hm > 0.0 and L >= 100 and np.random.random() < hm:
            return 100 * (1 + int(np.random.random() * (L // 100))), True
        return 1 + int(np.random.random() * L), False
    r = 1 + int(np.random.random() * R)
    return (r if r <= L else L), False


@njit(cache=True)
def _lnstep(lmu, sig, dmin):
    for _ in range(100):
        s = int(np.exp(lmu + sig * np.random.normal()) + 0.5)
        if s > dmin:
            return s
    return dmin + 1


@njit(cache=True)
def _habits_ok(out, i, y, a10, arec):
    if y % 10 == 0 and np.random.random() < a10:
        return False
    if arec > 0.0:
        j0 = i - W_REC
        if j0 < 0:
            j0 = 0
        for j in range(j0, i):
            if out[j] == y:
                return np.random.random() >= arec
    return True


@njit(cache=True)
def _nearest_used(used, y, L, pos, dmin, restart):
    for d in range(SNAP + 1):
        for sgn in range(2):
            s = y - d if sgn == 0 else y + d
            if 1 <= s <= L and used[s] == 1 and (restart or abs(s - pos) > dmin):
                return s
    return -1


@njit(cache=True)
def _nearest_used_letter(used, key, k0, ch, y, L, pos, dmin, restart):
    for d in range(SNAP + 1):
        for sgn in range(2):
            s = y - d if sgn == 0 else y + d
            if 1 <= s <= L and used[s] == 1 and key[k0 + s - 1] == ch and (restart or abs(s - pos) > dmin):
                return s
    return -1


@njit(cache=True)
def _subst(cnt):
    """letter -> nearest letter (alphabet distance) that occurs in the key window."""
    sub = np.zeros(26, np.int64)
    for c in range(26):
        best = -1
        for dd in range(26):
            for s in (c - dd, c + dd):
                if 0 <= s < 26 and cnt[s] > 0:
                    best = s
                    break
            if best >= 0:
                break
        sub[c] = best
    return sub


@njit(cache=True)
def sim_fab(n, th, seed, out):
    L = int(th[0])
    pr1 = th[1]
    pr2 = th[2]
    ich = int(th[3] * n)
    R = th[4]
    q = th[5]
    lmu = np.log(th[6])
    sig = th[7]
    pb = th[8]
    dmin = int(th[9])
    arec = th[10]
    a10 = th[11]
    rho = th[12]
    hm = th[13] if len(th) > 13 else 0.0
    np.random.seed(seed)
    used = np.zeros(L + 2, np.uint8)
    pos = 0
    for i in range(n):
        pr = pr1 if i < ich else pr2
        rs = (i == 0) or (np.random.random() < pr)
        y = 1
        for _ in range(100):
            restart = rs
            if restart:
                y, mark = _restart(R, q, L, hm)
            else:
                s = _lnstep(lmu, sig, dmin)
                y = pos - s if np.random.random() < pb else pos + s
                mark = False
                if y < 1 or y > L:  # off the page: start again
                    y, mark = _restart(R, q, L, hm)
                    restart = True
            if mark:  # landed on a hundred mark: move on from it
                y = y + _lnstep(lmu, sig, dmin)
                if y > L:
                    y = L
            if rho > 0.0 and np.random.random() < rho:
                u = _nearest_used(used, y, L, pos, dmin, restart)
                if u > 0:
                    y = u
            if (not restart) and abs(y - pos) <= dmin:
                continue
            if rho < 0.0 and used[y] == 1 and np.random.random() < -rho:  # novelty habit (extended models)
                continue
            if _habits_ok(out, i, y, a10, arec):
                break
        out[i] = y
        used[y] = 1
        pos = y


@njit(cache=True)
def sim_scan(n, th, key, k0, plain, p0, seed, out):
    L = int(th[0])
    pr1 = th[1]
    pr2 = th[2]
    ich = int(th[3] * n)
    R = th[4]
    q = th[5]
    m = int(th[6])
    pk = th[7]
    pb = th[8]
    dmin = int(th[9])
    arec = th[10]
    a10 = th[11]
    rho = th[12]
    hm = th[13] if len(th) > 13 else 0.0
    np.random.seed(seed)
    cnt = np.zeros(26, np.int64)
    for p in range(L):
        cnt[key[k0 + p]] += 1
    sub = _subst(cnt)
    first = np.full(26, -1, np.int64)
    for p in range(L, 0, -1):
        first[key[k0 + p - 1]] = p
    used = np.zeros(L + 2, np.uint8)
    pos = 0
    for i in range(n):
        ch = sub[plain[p0 + i]]
        pr = pr1 if i < ich else pr2
        restart = (i == 0) or (np.random.random() < pr)
        if restart:
            start, mark = _restart(R, q, L, hm)
            if mark:
                start += 1
            dirn = 1
        else:
            s = dmin + 1 + int(np.random.random() * (m + 1))
            if np.random.random() < pb:
                dirn = -1
                start = pos - s
            else:
                dirn = 1
                start = pos + s
        kth = 0
        while kth < 8 and np.random.random() > pk:
            kth += 1
        y = -1
        if rho > 0.0 and np.random.random() < rho:
            u = _nearest_used_letter(used, key, k0, ch, start, L, pos, dmin, restart)
            if u > 0 and _habits_ok(out, i, u, a10, arec):
                y = u
        if y < 0:
            p = start
            found = 0
            it = 0
            while it < 3 * L:
                it += 1
                if p < 1 or p > L:  # off the key: start again
                    p, mark = _restart(R, q, L, hm)
                    if mark:
                        p += 1
                    dirn = 1
                    restart = True
                    continue
                if key[k0 + p - 1] == ch:
                    if ((restart or abs(p - pos) > dmin) and not (rho < 0.0 and used[p] == 1 and np.random.random() < -rho)
                            and _habits_ok(out, i, p, a10, arec)):
                        if found == kth:
                            y = p
                            break
                        found += 1
                p += dirn
            if y < 0:
                y = first[ch]
        out[i] = y
        used[y] = 1
        pos = y


@njit(cache=True)
def _bsearch_right(a, lo, hi, x):
    """first index j in [lo, hi) with a[j] > x (hi if none)."""
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] <= x:
            lo = mid + 1
        else:
            hi = mid
    return lo


@njit(cache=True)
def _bsearch_left(a, lo, hi, x):
    """first index j in [lo, hi) with a[j] >= x (hi if none)."""
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] < x:
            lo = mid + 1
        else:
            hi = mid
    return lo


@njit(cache=True)
def sim_table(n, th, key, k0, plain, p0, seed, out):
    L = int(th[0])
    gam = th[1]
    ps1 = th[2]
    ps2 = th[3]
    ich = int(th[4] * n)
    dmin = int(th[5])
    arec = th[6]
    a10 = th[7]
    nu = th[8] if len(th) > 8 else 0.0  # novelty habit (extended models): reject a used homophone w.p. nu
    np.random.seed(seed)
    used = np.zeros(L + 2, np.uint8)
    cnt = np.zeros(26, np.int64)
    for p in range(L):
        cnt[key[k0 + p]] += 1
    sub = _subst(cnt)
    off = np.zeros(27, np.int64)
    for c in range(26):
        off[c + 1] = off[c] + cnt[c]
    P = np.empty(L, np.int64)
    idx = off[:26].copy()
    for p in range(1, L + 1):
        c = key[k0 + p - 1]
        P[idx[c]] = p
        idx[c] += 1
    CW = np.empty(L)
    for c in range(26):
        acc = 0.0
        for r in range(cnt[c]):
            acc += np.exp(-gam * r)
            CW[off[c] + r] = acc
    pos = 0
    for i in range(n):
        ch = sub[plain[p0 + i]]
        a = off[ch]
        b = off[ch + 1]
        ps = ps1 if i < ich else ps2
        y = -1
        if i > 0 and np.random.random() < ps:
            j = _bsearch_right(P, a, b, pos + dmin)
            while j < b:
                if not (nu > 0.0 and used[P[j]] == 1 and np.random.random() < nu) and _habits_ok(out, i, P[j], a10, arec):
                    y = P[j]
                    break
                j += 1
        if y < 0:
            tot = CW[b - 1]
            cand = P[a]
            for _ in range(30):
                u = np.random.random() * tot
                j = _bsearch_left(CW, a, b, u)
                if j >= b:
                    j = b - 1
                cand = P[j]
                if (cand != pos and not (nu > 0.0 and used[cand] == 1 and np.random.random() < nu)
                        and _habits_ok(out, i, cand, a10, arec)):
                    y = cand
                    break
            if y < 0:
                y = cand
        out[i] = y
        used[y] = 1
        pos = y


@njit(cache=True)
def _simulate(kind, n, th, seed, key, k0, plain, p0, out):
    if kind == 0:
        sim_fab(n, th, seed, out)
    elif kind == 1:
        sim_scan(n, th, key, k0, plain, p0, seed, out)
    else:
        sim_table(n, th, key, k0, plain, p0, seed, out)


@njit(parallel=True, cache=True)
def run_stats(kind, n, TH, seeds, key, k0s, plain, p0s):
    B = TH.shape[0]
    Sx = np.empty((B, NST))
    for b in prange(B):
        out = np.zeros(n, np.int64)
        _simulate(kind, n, TH[b], seeds[b], key, k0s[b], plain, p0s[b], out)
        Sx[b] = stat_vec(out)
    return Sx


@njit(parallel=True, cache=True)
def run_seqs(kind, n, TH, seeds, key, k0s, plain, p0s):
    B = TH.shape[0]
    X = np.zeros((B, n), np.int64)
    for b in prange(B):
        out = np.zeros(n, np.int64)
        _simulate(kind, n, TH[b], seeds[b], key, k0s[b], plain, p0s[b], out)
        X[b] = out
    return X


# ============================================================================ names-list plaintext
GIVEN_M = ("john william james george thomas charles joseph samuel henry david robert richard edward benjamin "
           "daniel andrew peter isaac jacob nathaniel jesse abraham elijah stephen michael patrick lewis "
           "alexander matthew moses francis hugh archibald littleberry pleasant wilson james john william "
           "thomas george john william james").split()
GIVEN_F = ("mary elizabeth sarah nancy ann margaret jane susan martha catherine frances lucy rebecca polly "
           "eliza ellen judith mildred agnes rachel mary elizabeth sarah nancy").split()
SURNAMES = ("smith johnson brown jones davis miller wilson taylor anderson thomas moore white harris martin "
            "thompson robinson walker allen wright clark hall lewis young turner scott morris baker carter "
            "mitchell campbell hunter graham buford hancock morriss saunders wade hatcher leftwich otey "
            "dickinson lowry burton callaway haden goode ewing preston breckinridge jackson green adams "
            "nelson roberts phillips parker evans edwards collins stewart rogers reed cook morgan bell bailey "
            "cooper ward watson brooks wood ross perry powell hughes butler foster russell hamilton wallace "
            "dudley fisher ellis gibson marshall lee king hill payne woodson rice tyler johnston").split()
COUNTIES = ("bedford botetourt campbell franklin amherst albemarle augusta rockbridge pittsylvania halifax "
            "buckingham nelson henry patrick montgomery fluvanna goochland roanoke appomattox charlotte "
            "prince edward lunenburg mecklenburg chesterfield hanover louisa orange culpeper fauquier "
            "loudoun frederick shenandoah rockingham greenbrier wythe washington").split()
TOWNS = ("lynchburg richmond fincastle liberty lexington staunton petersburg norfolk fredericksburg "
         "charlottesville stlouis louisville nashville baltimore philadelphia newyork natchez neworleans").split()
STATES = ("virginia virginia virginia kentucky tennessee missouri maryland northcarolina ohio georgia "
          "alabama mississippi").split()
RELS = "wife mother father brother sister son daughter uncle cousin".split()


def names_list(rng, nmin):
    """A list of parties with their nearest relatives and places of residence, in one consistent style.

    style 0: 'john smith wife mary smith bedford county virginia'  (pamphlet's description, full)
    style 1: 'john smith brother william bedford'                   (relative's first name only)
    style 2: 'john smith of bedford county'                        (name and residence)
    style 3: 'smith bedford'                                       (telegraphic)
    style 4: mixture of 0-3 per entry. Optional connecting words 'of', 'county', 'residence', 'next of kin'.
    """
    ch = lambda xs: xs[int(rng.integers(len(xs)))]  # noqa: E731
    style = int(rng.integers(5))
    verbose = rng.random() < 0.5
    words = []
    while sum(map(len, words)) < nmin:
        s = style if style < 4 else int(rng.integers(4))
        first, last = ch(GIVEN_M), ch(SURNAMES)
        rel = ch(RELS)
        rfirst = ch(GIVEN_F) if rel in ("wife", "mother", "sister", "daughter") else ch(GIVEN_M)
        rlast = last if rng.random() < 0.8 else ch(SURNAMES)
        place = ch(COUNTIES) if rng.random() < 0.7 else ch(TOWNS)
        if s == 0:
            words += [first, last] + (["next", "of", "kin"] if verbose else []) + [rel, rfirst, rlast]
            words += (["residence"] if verbose else []) + [place]
            if place in COUNTIES:
                words += ["county"] if verbose else []
            words += [ch(STATES)] if rng.random() < 0.5 else []
        elif s == 1:
            words += [first, last, rel, rfirst] + (["of"] if verbose else []) + [place]
        elif s == 2:
            words += [first, last] + (["of"] if verbose else []) + [place]
            if verbose and place in COUNTIES:
                words += ["county"]
        else:
            words += [last, place]
    t = "".join(words)
    return np.frombuffer(t.encode(), np.uint8)[:nmin].astype(np.int8) - 97


NMAX = 1000
N_LISTS = 4000


def names_pool():
    f = CACHE / "names_pool.npy"
    if f.exists():
        return np.load(f)
    CACHE.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(1885)
    pool = np.concatenate([names_list(rng, NMAX) for _ in range(N_LISTS)]).astype(np.int8)
    np.save(f, pool)
    return pool


NAMES = names_pool()
DUMMY = np.zeros(1, np.int8)


# ============================================================================ models and priors
P_SHARED = ["L", "p_r1", "p_r2", "tau", "R", "q"]
P_TAIL = ["p_b", "dmin", "a_rec", "a10", "rho"]
PARAMS = {"fab": P_SHARED + ["mu", "sigma"] + P_TAIL,
          "scan": P_SHARED + ["m", "pk"] + P_TAIL,
          "table": ["L", "gamma", "p_s1", "p_s2", "tau", "dmin", "a_rec", "a10"]}
PARAMS["fab_x"] = PARAMS["fab"] + ["hm"]      # extended: rho signed (< 0 = novelty), hundred-mark jumps
PARAMS["scan_x"] = PARAMS["scan"] + ["hm"]
PARAMS["table_x"] = PARAMS["table"] + ["nu"]  # extended: novelty habit
PRIOR_TEXT = {
    "L": "U{600..Lmax} (table: U{200..Lmax}); Lmax = 2000 for B3, 3500 for B1 part 2",
    "p_r1": "log-U(0.02, 1)", "p_r2": "log-U(0.02, 1)", "tau": "U(0, 1)", "R": "log-U(20, 1000), capped at L",
    "q": "U(0, 0.5)", "mu": "log-U(2, 200)", "sigma": "U(0.1, 1.5)", "m": "U{0..60}", "pk": "U(0.2, 1)",
    "p_b": "U(0, 0.5)", "dmin": "U{0..10}", "a_rec": "U(0, 1)", "a10": "U(0, 1)", "rho": "U(0, 0.9)",
    "gamma": "log-U(0.005, 1)", "p_s1": "U(0, 1)", "p_s2": "U(0, 1)",
    "hm": "U(0, 1) (extended models only)", "nu": "U(0, 1) (extended table models only)",
    "rho (extended models)": "U(-0.9, 0.9); rho < 0 = novelty: an already-used number is rejected w.p. -rho"}


def from_unit(kind, U, Lmax):
    """Unit-cube draws -> simulator parameters. The prior is uniform on the cube, so importance weights
    need only the proposal density in u-space. fab/scan return 14 columns (hm last, 0 unless an extended *_x kind)."""
    U = np.clip(U, 0.0, 1 - 1e-12)

    def lu(u, a, b):
        return np.exp(np.log(a) + u * (np.log(b) - np.log(a)))

    def ii(u, lo, hi):
        return lo + np.floor(u * (hi - lo + 1))

    if kind.startswith("table"):
        cols = [ii(U[:, 0], 200, Lmax), lu(U[:, 1], 0.005, 1.0), U[:, 2], U[:, 3], U[:, 4], ii(U[:, 5], 0, 10),
                U[:, 6], U[:, 7]]
        return np.column_stack(cols + ([U[:, 8]] if kind == "table_x" else []))
    L = ii(U[:, 0], 600, Lmax)
    cols = [L, lu(U[:, 1], 0.02, 1.0), lu(U[:, 2], 0.02, 1.0), U[:, 3], np.minimum(lu(U[:, 4], 20, 1000), L),
            0.5 * U[:, 5]]
    if kind.startswith("fab"):
        cols += [lu(U[:, 6], 2, 200), 0.1 + 1.4 * U[:, 7]]
    else:
        cols += [ii(U[:, 6], 0, 60), 0.2 + 0.8 * U[:, 7]]
    ext = kind.endswith("_x")
    cols += [0.5 * U[:, 8], ii(U[:, 9], 0, 10), U[:, 10], U[:, 11], (-0.9 + 1.8 * U[:, 12]) if ext else 0.9 * U[:, 12]]
    cols += [U[:, 13] if ext else np.zeros(len(U))]
    return np.column_stack(cols)


MODELS = {  # name: (simulator kind, parameter set, plaintext)
    "F": (0, "fab", None),
    "G_scan_E": (1, "scan", "E"),
    "G_scan_N": (1, "scan", "N"),
    "G_table_E": (2, "table", "E"),
    "G_table_N": (2, "table", "N"),
    # EXTENDED (post hoc, added after the pre-registered held-out checks). Two habits, given to both sides:
    #  - hundred-mark jumps (hm): an 'anywhere' jump lands on a multiple of 100 and the writer moves on
    #    from it (every pre-registered model failed tens_chi2_distinct);
    #  - novelty (rho < 0 for F / G_scan, nu for G_table): an already-used number is rejected with that
    #    probability, the strongest way for a genuine encoder to avoid repeated pairs (every genuine model
    #    failed repeated_pairs_R1).
    "F_x": (0, "fab_x", None),
    "G_scan_E_x": (1, "scan_x", "E"),
    "G_scan_N_x": (1, "scan_x", "N"),
    "G_table_E_x": (2, "table_x", "E"),
    "G_table_N_x": (2, "table_x", "N"),
}
MAIN = ["F", "G_scan_E", "G_scan_N", "G_table_E", "G_table_N"]
EXTENDED = ["F_x", "G_scan_E_x", "G_scan_N_x", "G_table_E_x", "G_table_N_x"]


def is_fab(m):
    return m.startswith("F")


def npar(m):
    return len(PARAMS[MODELS[m][1]])


_ENG_SHUF = None


def eng_shuffled():
    """English letters in random order (same unigram frequencies, no bigram structure): the plaintext of
    an encoder who transposed or scrambled his letters before encoding."""
    global _ENG_SHUF
    if _ENG_SHUF is None:
        _ENG_SHUF = np.random.default_rng(99).permutation(ENG)
    return _ENG_SHUF


def simulate_stats(model, TH, rng, n, seqs=False, plain_override=None):
    kind, _, pl = MODELS[model]
    pl = plain_override or pl
    B = len(TH)
    seeds = rng.integers(1, 2**31 - 1, B)
    k0s = np.array([int(rng.integers(0, len(KEY) - int(L) - 1)) for L in TH[:, 0]], np.int64)
    if pl == "E":
        plain, p0s = ENG, rng.integers(0, len(ENG) - n - 1, B)
    elif pl == "N":
        plain, p0s = NAMES, rng.integers(0, N_LISTS, B) * NMAX
    elif pl == "T":
        plain, p0s = eng_shuffled(), rng.integers(0, len(ENG) - n - 1, B)
    else:
        plain, p0s = DUMMY, np.zeros(B, np.int64)
    f = run_seqs if seqs else run_stats
    X = f(kind, n, np.ascontiguousarray(TH, np.float64), seeds.astype(np.int64), KEY, k0s.astype(np.int64),
          plain, p0s.astype(np.int64))
    return X if seqs else np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)


def _sim_batched(model, TH, rng, n, batch=50_000):
    X = np.empty((len(TH), NST), np.float32)
    for b in range(0, len(TH), batch):
        X[b:b + batch] = simulate_stats(model, TH[b:b + batch], rng, n)
    return X


def build_table(model, N, n, seed, Lmax, tag):
    """Prior-predictive reference table: (U unit-cube draws, TH parameters, X statistics)."""
    f = CACHE / f"ref_{tag}_{model}_{N}.npz"
    if f.exists():
        d = np.load(f)
        return d["U"], d["TH"], d["X"]
    CACHE.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    U = rng.random((N, npar(model)))
    TH = from_unit(MODELS[model][1], U, Lmax)
    t0 = time.time()
    X = _sim_batched(model, TH, rng, n)
    np.savez_compressed(f, U=U, TH=TH, X=X)
    print(f"  {tag} {model}: {N} prior sims in {time.time() - t0:.0f}s", flush=True)
    return U, TH, X


# ============================================================================ ABC machinery
FIT_IDX = np.array([STAT_NAMES.index(s) for s in FIT_STATS])
HELD_IDX = np.array([STAT_NAMES.index(s) for s in HELD_STATS])
ALL_IDX = np.arange(NST)
SI = {s: j for j, s in enumerate(STAT_NAMES)}


def _mad(X):
    med = np.median(X, 0)
    mad = np.median(np.abs(X - med), 0) * 1.4826
    return np.where(mad > 0, mad, X.std(0) + 1e-9)


class Abc:
    """Rejection ABC over pooled prior-predictive tables. Distance = Euclidean on the chosen statistics,
    each scaled by its sd among the 1% of pooled simulations nearest the data under a global-MAD
    pilot distance (a local scale, so the distance is in units of B3-region spread)."""

    def __init__(self, tables, obs, cols, pilot_frac=0.01):
        self.models = list(tables)
        self.labels = np.concatenate([[i] * len(tables[m][2]) for i, m in enumerate(self.models)])
        self.N = np.array([len(tables[m][2]) for m in self.models])
        self.offset = np.concatenate([[0], np.cumsum(self.N)])
        self.cols = np.asarray(cols)
        self.Xf = np.concatenate([tables[m][2][:, self.cols] for m in self.models]).astype(np.float32)
        o = obs[self.cols].astype(np.float32)
        s1 = _mad(self.Xf)
        d1 = np.sqrt((((self.Xf - o) / s1) ** 2).sum(1))
        k1 = int(len(d1) * pilot_frac)
        acc = np.argpartition(d1, k1)[:k1]
        self.scale = (self.Xf[acc].astype(np.float64).std(0) + 1e-9).astype(np.float32)
        self.scale_mad = s1.astype(np.float32)

    def dist_X(self, X, obs, scale=None):
        sc = self.scale if scale is None else scale
        o = obs[self.cols].astype(np.float32)
        return np.sqrt((((X[:, self.cols] - o) / sc) ** 2).sum(1, dtype=np.float64))

    def dist(self, obs, scale=None):
        sc = self.scale if scale is None else scale
        o = obs[self.cols].astype(np.float32)
        return np.sqrt((((self.Xf - o) / sc) ** 2).sum(1, dtype=np.float64))

    def choose(self, d, k):
        idx = np.argpartition(d, k)[:k]
        return np.bincount(self.labels[idx], minlength=len(self.models)), idx

    def nearest_of(self, d, mi, k):
        lo, hi = self.offset[mi], self.offset[mi + 1]
        loc = np.argsort(d[lo:hi])[:k]
        return loc, d[lo:hi][loc]


def family_bf(ev, models):
    """BF(fabrication : genuine). ev = per-model evidence (or acceptance rate). Genuine prior is split
    evenly over its sub-models ('avg'); 'best' compares with the single best genuine sub-model."""
    ev = np.asarray(ev, float)
    f = np.mean([ev[i] for i, m in enumerate(models) if is_fab(m)])
    g = [ev[i] for i, m in enumerate(models) if not is_fab(m)]
    gm, gb = np.mean(g), max(g)
    return (float(f / gm) if gm > 0 else float("inf")), (float(f / gb) if gb > 0 else float("inf"))


def logistic_adjusted_bf(abc, d, obs, k):
    """Diagnostic only: Beaumont-style local logistic regression of 'is fabrication' on (s - s_obs)
    among the k nearest (Epanechnikov weights), read off at s_obs."""
    idx = np.argpartition(d, k)[:k]
    h = d[idx].max()
    w = 1 - (d[idx] / h) ** 2
    Z = ((abc.Xf[idx] - obs[abc.cols]) / abc.scale).astype(np.float64)
    Z = np.column_stack([np.ones(len(idx)), Z])
    fi = [i for i, m in enumerate(abc.models) if is_fab(m)]
    y = np.isin(abc.labels[idx], fi).astype(float)
    beta = np.zeros(Z.shape[1])
    for _ in range(50):
        p = 1 / (1 + np.exp(-np.clip(Z @ beta, -30, 30)))
        Wt = w * p * (1 - p) + 1e-9
        g = Z.T @ (w * (y - p)) - 1e-3 * beta
        step = np.linalg.solve((Z * Wt[:, None]).T @ Z + 1e-3 * np.eye(Z.shape[1]), g)
        beta += step
        if np.abs(step).max() < 1e-8:
            break
    p0 = 1 / (1 + np.exp(-beta[0]))
    nf = sum(abc.N[i] for i in fi)
    return float(p0), float((p0 / max(1 - p0, 1e-12)) / (nf / (abc.N.sum() - nf)))


# ---------------------------------------------------------------------------- importance-sampling ABC
def _logit(u):
    return np.log(u) - np.log1p(-u)


def _mvt_logpdf(Z, mu, cov, nu):
    P = len(mu)
    Lc = np.linalg.cholesky(cov)
    sol = np.linalg.solve(Lc, (Z - mu).T)
    maha = (sol ** 2).sum(0)
    logdet = 2 * np.log(np.diag(Lc)).sum()
    from math import lgamma, pi
    return (lgamma((nu + P) / 2) - lgamma(nu / 2) - P / 2 * np.log(nu * pi) - 0.5 * logdet
            - (nu + P) / 2 * np.log1p(maha / nu))


def _fit_prop(U_pilot, inflate=2.0):
    Zp = _logit(np.clip(U_pilot, 1e-7, 1 - 1e-7))
    return Zp.mean(0), np.cov(Zp.T) * inflate + 1e-4 * np.eye(Zp.shape[1])


def _prop_sample(rng, N, P, mu, cov, defensive, nu):
    nt = int(rng.binomial(N, 1 - defensive))
    U = rng.random((N, P))
    Lc = np.linalg.cholesky(cov)
    g = rng.standard_normal((nt, P)) @ Lc.T * np.sqrt(nu / rng.chisquare(nu, nt))[:, None]
    U[:nt] = 1 / (1 + np.exp(-(mu + g)))
    return U


def _prop_density(U, mu, cov, defensive, nu):
    Uc = np.clip(U, 1e-7, 1 - 1e-7)
    logt = _mvt_logpdf(_logit(Uc), mu, cov, nu) - np.log(Uc * (1 - Uc)).sum(1)
    return defensive + (1 - defensive) * np.exp(np.minimum(logt, 700))


def is_draws(model, U_pilot, N, n, Lmax, tag, seed, abc, obs, defensive=0.2, nu=5.0):
    """Two-round adaptive importance-sampling ABC draws for one model (N/2 per round).
    Proposal of each round in u-space: w.p. `defensive` the prior (uniform cube), else a multivariate t
    (nu dof, covariance x2) fitted to the logit of a pilot: round 1 = the model's 2000 nearest prior
    simulations, round 2 = 1000 round-1 draws within eps = 3 resampled by importance weight. Pooled draws get balance-heuristic weights
    w = prior / mean_r q_r(u) = 1 / mean_r q_r(u) (<= 1/defensive). Returns (U, TH, X, w)."""
    rounds = []
    pilot = U_pilot
    for r in (1, 2):
        f = CACHE / f"is_{tag}_{model}_{N}_r{r}.npz"
        if f.exists():
            dd = np.load(f)
            rounds.append((dd["U"], dd["TH"], dd["X"], dd["mu"], dd["cov"]))
        else:
            rng = np.random.default_rng(seed + r)
            mu, cov = _fit_prop(pilot)
            U = _prop_sample(rng, N // 2, pilot.shape[1], mu, cov, defensive, nu)
            TH = from_unit(MODELS[model][1], U, Lmax)
            t0 = time.time()
            X = _sim_batched(model, TH, rng, n)
            np.savez_compressed(f, U=U, TH=TH, X=X, mu=mu, cov=cov)
            print(f"  {tag} {model}: IS round {r}, {N // 2} draws in {time.time() - t0:.0f}s", flush=True)
            rounds.append((U, TH, X, mu, cov))
        # next pilot: round-r draws within eps = 3 resampled by their importance weight (prior / q_r)
        Ur, Xr = rounds[-1][0], rounds[-1][2]
        dr = abc.dist_X(Xr, obs)
        acc = np.where(dr < 3.0)[0]
        if len(acc) < 200:
            acc = np.argsort(dr)[:200]
        wr = 1.0 / _prop_density(Ur[acc], rounds[-1][3], rounds[-1][4], defensive, nu)
        pilot = Ur[acc[np.random.default_rng(seed + 10 + r).choice(len(acc), 1000, p=wr / wr.sum())]]
    U = np.concatenate([r_[0] for r_ in rounds])
    TH = np.concatenate([r_[1] for r_ in rounds])
    X = np.concatenate([r_[2] for r_ in rounds])
    q = np.mean([_prop_density(U, r_[3], r_[4], defensive, nu) for r_ in rounds], axis=0)
    return U, TH, X, 1.0 / q


def is_evidence(d, w, eps):
    """Z(eps) = P_prior(distance < eps) estimated by importance sampling, its MC s.e., accepted ESS."""
    v = w * (d < eps)
    acc = v > 0
    ess = float(v.sum() ** 2 / (v ** 2).sum()) if acc.any() else 0.0
    return float(v.mean()), float(v.std() / np.sqrt(len(v))), int(acc.sum()), ess


def is_model_choice(ISD, abc, obs, models, eps_grid, cols=None, nboot=200, seed=0):
    """BF(F : G) from importance-sampling ABC over a grid of tolerances, with bootstrap MC error."""
    cols = abc.cols if cols is None else cols
    D = {m: abc.dist_X(ISD[m][2], obs) for m in models}
    out = {}
    rng = np.random.default_rng(seed)
    for eps in eps_grid:
        rows = {m: is_evidence(D[m], ISD[m][3], eps) for m in models}
        ev = [rows[m][0] for m in models]
        bfa, bfb = family_bf(ev, models)
        boots = []
        V = {m: ISD[m][3] * (D[m] < eps) for m in models}
        for _ in range(nboot):
            evb = [V[m][rng.integers(0, len(V[m]), len(V[m]))].mean() for m in models]
            boots.append(family_bf(evb, models))
        boots = np.array(boots)
        out[str(eps)] = {"evidence": {m: rows[m][0] for m in models},
                         "evidence_se": {m: rows[m][1] for m in models},
                         "n_accepted": {m: rows[m][2] for m in models},
                         "ESS_accepted": {m: rows[m][3] for m in models},
                         "posterior_equal_model_priors": dict(zip(models, (np.array(ev) / max(sum(ev), 1e-300)).tolist())),
                         "BF_avg": bfa, "BF_best": bfb,
                         "BF_avg_boot_q05_q50_q95": [float(np.quantile(boots[:, 0], q)) for q in (0.05, 0.5, 0.95)],
                         "BF_best_boot_q05_q50_q95": [float(np.quantile(boots[:, 1], q)) for q in (0.05, 0.5, 0.95)]}
    return out, D


# ---------------------------------------------------------------------------- predictive checks
def ppc_pvalues(obs, R):
    """two-sided posterior-predictive p = 2 min(P(T_rep <= T_obs), P(T_rep >= T_obs)), capped at 1."""
    res = {}
    for j, s in enumerate(STAT_NAMES):
        r = R[:, j]
        p_le = float((r <= obs[j]).mean())
        p_ge = float((r >= obs[j]).mean())
        res[s] = {"observed": float(obs[j]), "pred_mean": float(r.mean()), "pred_sd": float(r.std()),
                  "pred_q05": float(np.quantile(r, 0.05)), "pred_q95": float(np.quantile(r, 0.95)),
                  "P_le_obs": p_le, "P_ge_obs": p_ge, "p_two_sided": float(min(1.0, 2 * min(p_le, p_ge))),
                  "role": "fit" if s in FIT_STATS else "held_out"}
    return res


def joint_heldout_p(obs, R, idx):
    """Joint check over the held-out stats, calibrated on the replicates themselves:
    (a) sum of squared z; (b) the smallest two-sided p over the stats."""
    Rh = R[:, idx]
    mu, sd = Rh.mean(0), Rh.std(0) + 1e-9
    D_obs = (((obs[idx] - mu) / sd) ** 2).sum()
    D_rep = (((Rh - mu) / sd) ** 2).sum(1)
    n = len(Rh)
    P = np.empty_like(Rh)
    for j in range(Rh.shape[1]):
        srt = np.sort(Rh[:, j])
        lo = np.searchsorted(srt, Rh[:, j], side="right") / n
        hi = 1 - np.searchsorted(srt, Rh[:, j], side="left") / n
        P[:, j] = np.minimum(1, 2 * np.minimum(lo, hi))
    po = np.array([min(1.0, 2 * min((Rh[:, j] <= obs[idx][j]).mean(), (Rh[:, j] >= obs[idx][j]).mean()))
                   for j in range(Rh.shape[1])])
    return {"sum_z2_obs": float(D_obs), "sum_z2_rep_median": float(np.median(D_rep)),
            "p_sum_z2": float((D_rep >= D_obs).mean()), "min_p_obs": float(po.min()),
            "p_min_p": float((P.min(1) <= po.min()).mean()), "n_stats": int(len(idx)),
            "n_p_below_0.05": int((po < 0.05).sum()), "n_p_below_0.01": int((po < 0.01).sum()),
            "expected_n_below_0.05_in_replicates": float((P < 0.05).sum(1).mean())}


def wquant(v, w, q):
    o = np.argsort(v)
    cw = np.cumsum(w[o]) / w.sum()
    return float(v[o][min(np.searchsorted(cw, q), len(v) - 1)])


def posterior_summary(TH, w, names):
    return {p: {"median": wquant(TH[:, j], w, 0.5), "q05": wquant(TH[:, j], w, 0.05),
                "q95": wquant(TH[:, j], w, 0.95)} for j, p in enumerate(names)}


def _ppc(model, THs, rng, n, obs):
    R = simulate_stats(model, THs, rng, n)
    return R, ppc_pvalues(obs, R)


def key_fact_probs(R, obs):
    return {"P_run_P_le3_eq_0": float((R[:, SI["run_P_le3"]] == 0).mean()),
            "P_R1_le_obs": float((R[:, SI["repeated_pairs_R1"]] <= obs[SI["repeated_pairs_R1"]]).mean()),
            "P_tiny_steps_le_obs": float((R[:, SI["tiny_steps_le3"]] <= obs[SI["tiny_steps_le3"]]).mean()),
            "P_both_run_le3_0_and_R1_le_obs": float(((R[:, SI["run_P_le3"]] == 0) &
                                                    (R[:, SI["repeated_pairs_R1"]] <= obs[SI["repeated_pairs_R1"]])).mean())}


# ============================================================================ main analysis
def analyze_target(obs_c, tag, models, N_ref, N_is, Lmax=2000, eps_primary=2.5,
                   eps_grid=(1.75, 2.0, 2.25, 2.5, 3.0, 3.5), n_ppc=2000, n_calib=100, extra=True, seed=7):
    rng = np.random.default_rng(seed)
    n = len(obs_c)
    obs = stat_vec(np.asarray(obs_c, np.int64))
    tables = {m: build_table(m, N_ref, n, seed=1000 + 17 * list(MODELS).index(m), Lmax=Lmax, tag=tag)
              for m in models}
    abc = Abc(tables, obs, FIT_IDX)
    d = abc.dist(obs)
    k = int(len(d) * 0.001)
    counts, _ = abc.choose(d, k)
    res = {"n": n, "models": models, "observed_stats": {s: float(obs[j]) for j, s in enumerate(STAT_NAMES)},
           "prior_sims_per_model": int(N_ref), "importance_draws_per_model": int(N_is),
           "distance_scale_fit_stats": dict(zip(FIT_STATS, map(float, abc.scale)))}
    # ---- stage 1: plain rejection ABC on the prior tables (coarse tolerance)
    st1 = {"accepted_0.1pct": dict(zip(models, map(int, counts)))}
    st1["BF_avg"], st1["BF_best"] = family_bf(counts / abc.N, models)
    sweep = {}
    for kf in (0.0002, 0.0005, 0.001, 0.0025, 0.01):
        kk = max(20, int(len(d) * kf))
        cc, idx = abc.choose(d, kk)
        sweep[str(kf)] = {"k": kk, "eps": float(d[idx].max()), "counts": dict(zip(models, map(int, cc))),
                          "BF_avg": family_bf(cc / abc.N, models)[0], "BF_best": family_bf(cc / abc.N, models)[1]}
    st1["tolerance_sweep"] = sweep
    cc, _ = abc.choose(abc.dist(obs, abc.scale_mad), k)
    st1["global_MAD_scaling_BF_avg_best"] = family_bf(cc / abc.N, models)
    st1["logistic_regression_adjusted_diagnostic"] = dict(zip(("P_fab_at_obs", "BF_avg"),
                                                              logistic_adjusted_bf(abc, d, obs, int(len(d) * 0.01))))
    st1["nearest_distance"] = {m: float(abc.nearest_of(d, i, 1)[1][0]) for i, m in enumerate(models)}
    res["stage1_rejection"] = st1
    print(f"[{tag}] stage 1 rejection: {st1['accepted_0.1pct']} BF avg {st1['BF_avg']:.2f}", flush=True)

    # ---- stage 2: importance-sampling ABC (proposal fitted to each model's 2000 nearest prior sims)
    ISD = {}
    for i, m in enumerate(models):
        loc, _ = abc.nearest_of(d, i, 2000)
        ISD[m] = is_draws(m, tables[m][0][loc], N_is, n, Lmax, tag, seed=5000 + 17 * list(MODELS).index(m),
                          abc=abc, obs=obs)
    mc, D = is_model_choice(ISD, abc, obs, models, eps_grid)
    # validation: the IS estimate of P_prior(d < eps) must agree with the plain prior-table frequency
    eps_v = float(sweep["0.001"]["eps"])
    val = {}
    for i, m in enumerate(models):
        z_is = is_evidence(D[m], ISD[m][3], eps_v)
        dm = d[abc.offset[i]:abc.offset[i + 1]]
        val[m] = {"IS": z_is[0], "IS_se": z_is[1], "prior_table": float((dm < eps_v).mean()),
                  "prior_table_se": float(np.sqrt((dm < eps_v).mean() / len(dm)))}
    res["stage2_importance_sampling"] = {"eps_primary": eps_primary, "by_eps": mc,
                                         "validation_vs_prior_table_at_eps": {"eps": eps_v, "per_model": val}}
    p = mc[str(eps_primary)]
    print(f"[{tag}] stage 2 IS @eps={eps_primary}: n_acc {p['n_accepted']} ESS "
          f"{ {k2: round(v, 0) for k2, v in p['ESS_accepted'].items()} }\n    BF avg {p['BF_avg']:.3g} "
          f"{p['BF_avg_boot_q05_q50_q95']}  best {p['BF_best']:.3g}", flush=True)
    for e in eps_grid:
        print(f"    eps {e}: BF avg {mc[str(e)]['BF_avg']:.3g} best {mc[str(e)]['BF_best']:.3g}  post "
              f"{ {k2: round(v, 3) for k2, v in mc[str(e)]['posterior_equal_model_priors'].items()} }", flush=True)
    for m in models:
        print(f"    validation {m}: IS {val[m]['IS']:.2e}±{val[m]['IS_se']:.1e}  prior table "
              f"{val[m]['prior_table']:.2e}±{val[m]['prior_table_se']:.1e}", flush=True)

    # ---- posterior (IS draws within eps_primary, resampled by weight) and posterior-predictive checks
    per, REPS = {}, {}
    for m in models:
        U, TH, X, w = ISD[m]
        eps_m = eps_primary
        acc = np.where(D[m] < eps_m)[0]
        while (len(acc) == 0 or is_evidence(D[m], w, eps_m)[3] < 100) and eps_m < 6:
            eps_m += 0.25
            acc = np.where(D[m] < eps_m)[0]
        wa = w[acc] / w[acc].sum()
        pick = acc[rng.choice(len(acc), n_ppc, p=wa)]
        names = PARAMS[MODELS[m][1]]
        R, pv = _ppc(m, TH[pick], rng, n, obs)
        REPS[m] = R
        joint = joint_heldout_p(obs, R, HELD_IDX)
        joint_nt = joint_heldout_p(obs, R, np.array([SI[x] for x in HELD_STATS if x != "tens_chi2_distinct"]))
        per[m] = {"eps_used": eps_m, "n_accepted": int(len(acc)), "ESS": is_evidence(D[m], w, eps_m)[3],
                  "posterior": posterior_summary(TH[acc][:, :len(names)], w[acc], names),
                  "ppc": pv, "joint_heldout": joint,
                  "joint_heldout_without_tens_chi2_POST_HOC": joint_nt, "key_facts": key_fact_probs(R, obs)}
        # counterfactual: the same posterior writers, minimum-step rule switched off (dmin = 0)
        TH0 = TH[pick].copy()
        TH0[:, names.index("dmin")] = 0
        R0 = simulate_stats(m, TH0, rng, n)
        per[m]["counterfactual_dmin_0"] = {**key_fact_probs(R0, obs),
                                           "run_P_le3_mean": float(R0[:, SI["run_P_le3"]].mean()),
                                           "frac_small_up_mean": float(R0[:, SI["frac_small_up"]].mean())}
        # tail probabilities of the decisive held-out facts from 20,000 posterior-predictive replicates
        big = acc[rng.choice(len(acc), 20_000, p=wa)]
        RB = simulate_stats(m, TH[big], rng, n)
        r1 = RB[:, SI["repeated_pairs_R1"]]
        per[m]["tail_probs_20k"] = {
            **key_fact_probs(RB, obs),
            "P_R1_le_5": float((r1 <= 5).mean()), "R1_q01_q05_q50": [float(np.quantile(r1, x)) for x in (.01, .05, .5)],
            "P_coverage_ge_obs": float((RB[:, SI["coverage_1_99"]] >= obs[SI["coverage_1_99"]]).mean()),
            "P_top10_le_obs": float((RB[:, SI["top10_share"]] <= obs[SI["top10_share"]]).mean()),
            "P_R1_le_obs_and_coverage_ge_obs": float(((r1 <= obs[SI["repeated_pairs_R1"]]) &
                                                      (RB[:, SI["coverage_1_99"]] >= obs[SI["coverage_1_99"]])).mean())}
        # counterfactual for genuine models: the same posterior encoders with a letter-scrambled plaintext
        # (English letter frequencies, no bigram structure), e.g. a transposition before encoding
        if MODELS[m][2] in ("E", "N"):
            RT = simulate_stats(m, TH[pick], rng, n, plain_override="T")
            per[m]["counterfactual_scrambled_plaintext"] = {
                **key_fact_probs(RT, obs),
                **{f"{x}_mean": float(RT[:, SI[x]].mean()) for x in ("repeated_pairs_R1", "coverage_1_99",
                                                                     "top10_share", "distinct_ratio", "sc_lag1")},
                "p_two_sided": {x: ppc_pvalues(obs, RT)[x]["p_two_sided"] for x in
                                ("repeated_pairs_R1", "coverage_1_99", "top10_share", "reuse_gap_median_log",
                                 "distinct_ratio", "sc_lag1", "frac_up")}}
        # sub-posterior: accepted draws that already have dmin = 0
        z0 = acc[TH[acc, names.index("dmin")] == 0]
        if len(z0) >= 20:
            w0 = w[z0] / w[z0].sum()
            pk0 = z0[rng.choice(len(z0), min(n_ppc, 1000), p=w0)]
            R0b = simulate_stats(m, TH[pk0], rng, n)
            per[m]["subposterior_dmin_0"] = {"n_accepted": int(len(z0)),
                                             "posterior_mass": float(w[z0].sum() / w[acc].sum()),
                                             **key_fact_probs(R0b, obs)}
        else:
            per[m]["subposterior_dmin_0"] = {"n_accepted": int(len(z0))}
        # prior predictive rates of the two key facts
        Xr, THr = tables[m][2], tables[m][1]
        dz = THr[:, names.index("dmin")] == 0
        per[m]["prior_predictive"] = {
            "P_run_P_le3_eq_0": float((Xr[:, SI["run_P_le3"]] == 0).mean()),
            "P_run_P_le3_eq_0_given_dmin_0": float((Xr[dz, SI["run_P_le3"]] == 0).mean()),
            "P_R1_le_obs": float((Xr[:, SI["repeated_pairs_R1"]] <= obs[SI["repeated_pairs_R1"]]).mean())}
        bad = sorted(((s, v["p_two_sided"]) for s, v in pv.items() if s in HELD_STATS), key=lambda t: t[1])[:6]
        badf = sorted(((s, v["p_two_sided"]) for s, v in pv.items() if s in FIT_STATS), key=lambda t: t[1])[:3]
        print(f"  {m:12s} eps {eps_m} ESS {per[m]['ESS']:.0f}  joint held-out p(sum z2)={joint['p_sum_z2']:.3f} "
              f"p(min p)={joint['p_min_p']:.3f}  key {per[m]['key_facts']}\n"
              f"      worst held-out {[(a, round(b, 3)) for a, b in bad]}\n"
              f"      worst fit {[(a, round(b, 3)) for a, b in badf]}\n"
              f"      dmin->0 {per[m]['counterfactual_dmin_0']}", flush=True)
    res["per_model"] = per
    # predictive decomposition: BF(FIT + R1) = BF(FIT) x P(R1 <= obs | FIT, F) / P(R1 <= obs | FIT, G).
    # With 20,000 replicates a zero count is bounded by 3/20,000 (95%).
    pr = {m: max(per[m]["tail_probs_20k"]["P_R1_le_obs"], 0.0) for m in models}
    fabs = [m for m in models if is_fab(m)]
    gens = [m for m in models if not is_fab(m)]
    pf = np.mean([pr[m] for m in fabs])
    pg_bound = [max(pr[m], 3 / 20_000) for m in gens]
    res["predictive_factor_R1"] = {
        "P_R1_le_obs_given_FIT": pr,
        "factor_vs_genuine_avg_lower_bound": float(pf / np.mean(pg_bound)),
        "factor_vs_each_genuine_lower_bound": {m: float(pf / b) for m, b in zip(gens, pg_bound)},
        "note": "lower bounds when a genuine model has 0/20000 replicates with R1 <= obs (bounded by 3/20000)"}

    if not extra:
        return res
    # ---- local calibration of the FIT-stat Bayes factor: pseudo-data from each model's posterior
    # predictive, scored with the same importance draws and tolerance
    cal = {}
    for m in models:
        logbf = []
        for j in rng.choice(n_ppc, n_calib, replace=False):
            ev = [is_evidence(abc.dist_X(ISD[mm][2], REPS[m][j]), ISD[mm][3], eps_primary)[0] for mm in models]
            logbf.append(np.log10(np.clip(family_bf(ev, models)[0], 1e-4, 1e4)))
        logbf = np.array(logbf)
        cal[m] = {"log10_BF_avg_q05_q25_q50_q75_q95": [float(np.quantile(logbf, q)) for q in (.05, .25, .5, .75, .95)],
                  "frac_favouring_fabrication": float((logbf > 0).mean()), "n": int(len(logbf))}
        print(f"  calib {m:12s} log10 BF q05..q95 {np.round(cal[m]['log10_BF_avg_q05_q25_q50_q75_q95'], 2)} "
              f"frac>0 {cal[m]['frac_favouring_fabrication']:.2f}", flush=True)
    res["calibration_fit_stat_BF"] = cal
    # ---- SECONDARY model choice on FIT + HELD-OUT statistics (all 33), same importance draws
    abc_all = Abc(tables, obs, ALL_IDX)
    dall = {m: abc_all.dist_X(ISD[m][2], obs) for m in models}
    pooled = np.sort(np.concatenate([dall[m] for m in models]))
    sec = {}
    for kacc in (300, 1000, 3000):
        eps = float(pooled[kacc])
        ev = [is_evidence(dall[m], ISD[m][3], eps)[0] for m in models]
        sec[str(kacc)] = {"eps": eps, "BF_avg": family_bf(ev, models)[0], "BF_best": family_bf(ev, models)[1],
                          "ESS": {m: is_evidence(dall[m], ISD[m][3], eps)[3] for m in models}}
    res["secondary_BF_all_stats"] = sec
    print(f"  secondary (all stats) BF: { {k2: (round(v['BF_avg'], 3), round(v['BF_best'], 3)) for k2, v in sec.items()} }")
    return res


def fit_plus_tens(obs_c, models, N_ref, Lmax=2000, tag="B3"):
    """Post hoc: can any (extended) model match the FIT statistics AND the tens-digit clustering?
    Rejection ABC on the prior tables with tens_chi2_distinct added to the FIT statistics."""
    n = len(obs_c)
    obs = stat_vec(np.asarray(obs_c, np.int64))
    tables = {m: build_table(m, N_ref, n, seed=1000 + 17 * list(MODELS).index(m), Lmax=Lmax, tag=tag) for m in models}
    abc_fit = Abc(tables, obs, FIT_IDX)
    d_fit = abc_fit.dist(obs)
    ti = SI["tens_chi2_distinct"]
    a2 = Abc(tables, obs, np.concatenate([FIT_IDX, [ti]]))
    d2 = a2.dist(obs)
    X = np.concatenate([tables[m][2][:, ti] for m in models])
    out = {"tens_scale_in_distance": float(a2.scale[-1]), "by_k": {}}
    for kk in (300, 1000, 3000):
        cc, idx = a2.choose(d2, kk)
        out["by_k"][str(kk)] = {"counts": dict(zip(models, map(int, cc))), "BF_avg": family_bf(cc / a2.N, models)[0],
                                "accepted_tens_chi2_median": float(np.median(X[idx])),
                                "accepted_FIT_only_distance_median": float(np.median(d_fit[idx])),
                                "FIT_only_posterior_distance_for_reference": 2.5}
    out["prior_P_tens_ge_obs"] = {m: float((tables[m][2][:, ti] >= obs[ti]).mean()) for m in models}
    near = {}
    for i, m in enumerate(models):
        loc, _ = abc_fit.nearest_of(d_fit, i, 3000)
        near[m] = float((tables[m][2][loc, ti] >= obs[ti]).mean())
    out["P_tens_ge_obs_among_3000_nearest_on_FIT"] = near
    print("  FIT + tens_chi2:", out["by_k"], flush=True)
    return out


def pilot():
    rng = np.random.default_rng(0)
    obs = stat_vec(B3)
    for s, v in zip(STAT_NAMES, obs):
        print(f"  {s:24s} {v:.4f}")
    for m in MODELS:
        TH = from_unit(MODELS[m][1], rng.random((2000, npar(m))), 2000)
        t0 = time.time()
        simulate_stats(m, TH, rng, 618)
        t1 = time.time()
        simulate_stats(m, TH, rng, 618)
        print(f"{m}: first call {t1 - t0:.1f}s, then {2000 / (time.time() - t1):.0f} sims/s")


N_REF = int(os.environ.get("B3FAB_NREF", 300_000))
N_IS = int(os.environ.get("B3FAB_NIS", 300_000))


def _save(out):
    OUT_JSON.write_text(json.dumps(out, indent=1, default=float))


def main(which="all"):
    t0 = time.time()
    out = json.loads(OUT_JSON.read_text()) if OUT_JSON.exists() else {}
    out["preregistration"] = PREREG
    out["models"] = {m: {"parameters": PARAMS[MODELS[m][1]], "plaintext": MODELS[m][2],
                         "role": "pre-registered" if m in MAIN else "extended (post hoc)"} for m in MODELS}
    out["priors"] = PRIOR_TEXT
    out["fixed_constants"] = {"favourite_reuse_window": SNAP, "recency_window": W_REC,
                              "key_text": "random window of M3's INIT (word initials of the 31-book period corpus)",
                              "names_lists": f"{N_LISTS} generated lists, 5 styles (see names_list)"}
    if which in ("all", "build"):
        for m in MAIN:
            build_table(m, N_REF, len(B3), seed=1000 + 17 * list(MODELS).index(m), Lmax=2000, tag="B3")
    if which in ("all", "analyze"):
        out["B3"] = analyze_target(B3, "B3", MAIN, N_REF, N_IS)
        _save(out)
    if which in ("all", "explore"):
        out["B3_extended_models_post_hoc"] = analyze_target(B3, "B3", EXTENDED, N_REF, N_IS, n_calib=40)
        out["B3_extended_models_post_hoc"]["fit_plus_tens_chi2_POST_HOC"] = fit_plus_tens(B3, EXTENDED, N_REF)
        _save(out)
    if which in ("all", "b1p2"):
        out["B1_part2"] = analyze_target(B1P2, "B1P2", MAIN, N_REF // 2, N_IS // 2, Lmax=3500, n_calib=40)
        _save(out)
    print(f"wrote {OUT_JSON} ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "pilot":
        pilot()
    else:
        main(cmd)
