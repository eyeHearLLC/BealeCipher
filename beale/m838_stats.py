"""M8.38 helpers: Carl Hammer's CRYPTA signature statistics and CRYPTT decoding methods, reimplemented.

Source: C. Hammer, "Signature Simulation and Certain Cryptographic Codes", Third Annual Simulation
Symposium, Tampa, 14 Jan 1970 (NSA DOCID 656733, pp. 2-23; CACM 14(1):3-14, 1971). Every reading chosen
where his text is ambiguous is written next to the code and in results/hammer_replication.md (section 3).

CRYPTA (pp. 7-8, 15-17, Table 2 on p. 18)
  summary    N, mean, sigma (sample sd), range.
  runs       runs up and runs down by length; a run is a maximal stretch of consecutive steps with the same
             sign and its length is the number of steps (this reading reproduces B1's printed counts exactly).
  logsort    "logarithmic sort fit": ln x_(r) = ln A + B ln r over the sorted data (r = 1..N); A = exp(intercept),
             B = slope, S = residual standard deviation in ln units (ddof 2). Reproduces B1's and B2's printed
             A, B, S to the third decimal.
  autoreg    "significant frame sizes ... for autoregressive lags ranging from 2 to 30", with "averages and
             standard deviations for each frame position". Two readings are kept: (a) for frame size k the
             numbers are grouped by position i mod k and a one-way ANOVA F tests equal means across the k
             positions (closest to his description; Hammer's calls use it); (b) the autocorrelation at lag k.
             Neither, nor PACF or a periodogram, reproduces his printed cycles (B2 3, 5, 17); see the report.
  kasiski    "differenced position values": the distance from each occurrence of a number to its next
             occurrence; for each divisor d = 2..36, the count of distances divisible by d against the
             expectation (#distances)/d; "significantly abundant" when the binomial upper tail is below alpha.
  modulo     residues x mod m for m = 2..25, chi-square against uniform (m - 1 df).
  mod26_eng  x mod 26 read as letters (1 = A ... 26 = Z, 0 = Z), chi-square against Hammer's English table, at
             each of the 26 cyclic shifts; reported as the minimum over shifts.
  crosssum   digit sum of each number, mod 26 read as letters, chi-square against English (minimum over shifts).

CRYPTT (pp. 6, 19-21, Table 3 on p. 20)
  Method I    first letter of word n + lag, lags -5..+5 (11 pseudotexts)
  Method II   last letter of word n + lag, lags 0..2 (3)
  Method III  letter n + lag of the letter stream without spaces, lags -10..+10 (21)
  Method IV   character n + lag of the stream with one space between words, lags -2..+2 (5); a space or an
              out-of-range number is a blank
  Each pseudotext's letter counts are compared with Hammer's English frequencies (Cryptologia 1979, Table I,
  p. 36 of the NSA file) by Pearson chi-square over the non-blank letters; a method's value is the average
  over its lags. The letter-counting inference (p. 21) is the ratio mean chi2(I) / mean chi2(III).
"""
import math

import numpy as np
from numba import njit

# Hammer's "standard English letter frequency" (Cryptologia 3(1), 1979, Table I, column E; NSA p. 36).
ENG_HAMMER = np.array([.0781, .0128, .0293, .0411, .1305, .0288, .0139, .0585, .0677, .0023, .0042, .0360, .0262,
                       .0728, .0821, .0215, .0014, .0664, .0646, .0902, .0277, .0100, .0149, .0030, .0151, .0009])
ENG_HAMMER = ENG_HAMMER / ENG_HAMMER.sum()

RUN_MAX = 9          # Table 2 prints run lengths 1..9
FRAMES = np.arange(2, 31)
DIVISORS = np.arange(2, 37)
MODULI = np.arange(2, 26)
METHOD_LAGS = {"I": list(range(-5, 6)), "II": [0, 1, 2], "III": list(range(-10, 11)), "IV": [-2, -1, 0, 1, 2]}


# ---------------------------------------------------------------- special functions (no scipy in the venv)
def _betacf(a, b, x):
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
    h = d
    for m in range(1, 400):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1.0 + aa / c
        c = c if abs(c) > 1e-300 else 1e-300
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1.0 + aa / c
        c = c if abs(c) > 1e-300 else 1e-300
        de = d * c
        h *= de
        if abs(de - 1.0) < 1e-12:
            break
    return h


def betainc(a, b, x):
    """regularized incomplete beta I_x(a, b)"""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbt = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(lbt) * _betacf(a, b, x) / a
    return 1.0 - math.exp(lbt) * _betacf(b, a, 1 - x) / b


def gammaq(a, x):
    """regularized upper incomplete gamma Q(a, x)"""
    if x <= 0:
        return 1.0
    if x < a + 1:
        s, term, ap = 1.0 / a, 1.0 / a, a
        for _ in range(1000):
            ap += 1
            term *= x / ap
            s += term
            if abs(term) < abs(s) * 1e-14:
                break
        return 1.0 - s * math.exp(-x + a * math.log(x) - math.lgamma(a))
    b, c, d = x + 1 - a, 1e300, 1.0 / (x + 1 - a)
    h = d
    for i in range(1, 1000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = b + an / c
        c = c if abs(c) > 1e-300 else 1e-300
        de = d * c
        h *= de
        if abs(de - 1) < 1e-14:
            break
    return math.exp(-x + a * math.log(x) - math.lgamma(a)) * h


def chi2_sf(x, df):
    return gammaq(df / 2.0, x / 2.0)


def f_sf(F, d1, d2):
    if F <= 0:
        return 1.0
    return betainc(d2 / 2.0, d1 / 2.0, d2 / (d2 + d1 * F))


def binom_sf(k, n, p):
    """P(X >= k), X ~ Binomial(n, p)"""
    if k <= 0:
        return 1.0
    if k > n:
        return 0.0
    return betainc(k, n - k + 1, p)


def _inv(sf, alpha, lo, hi):
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if sf(mid) > alpha:
            lo = mid
        else:
            hi = mid
    return hi


def chi2_crit(df, alpha):
    return _inv(lambda x: chi2_sf(x, df), alpha, 0.0, 1000.0)


def f_crit(d1, d2, alpha):
    return _inv(lambda x: f_sf(x, d1, d2), alpha, 0.0, 1000.0)


# ---------------------------------------------------------------- CRYPTA statistics (numba, one sequence)
@njit(cache=True)
def runs_counts(a):
    """(up[1..RUN_MAX], down[1..RUN_MAX]); runs longer than RUN_MAX are counted at RUN_MAX. Equal neighbors end a
    run and start nothing (B1, B2 and B3 have no equal neighbors; their counts do not depend on this choice)."""
    up = np.zeros(RUN_MAX, np.int64)
    dn = np.zeros(RUN_MAX, np.int64)
    n = len(a)
    i = 0
    while i < n - 1:
        s = np.sign(a[i + 1] - a[i])
        if s == 0:
            i += 1
            continue
        j = i
        while j + 1 < n - 1 and np.sign(a[j + 2] - a[j + 1]) == s:
            j += 1
        L = j - i + 1
        if L > RUN_MAX:
            L = RUN_MAX
        if s > 0:
            up[L - 1] += 1
        else:
            dn[L - 1] += 1
        i = j + 1
    return up, dn


@njit(cache=True)
def logsort(a):
    x = np.sort(a.astype(np.float64))
    n = len(x)
    lr = np.log(np.arange(1, n + 1).astype(np.float64))
    lx = np.log(np.maximum(x, 1.0))
    mx, my = lr.mean(), lx.mean()
    sxy = 0.0
    sxx = 0.0
    for i in range(n):
        sxy += (lr[i] - mx) * (lx[i] - my)
        sxx += (lr[i] - mx) ** 2
    B = sxy / sxx
    a0 = my - B * mx
    ss = 0.0
    for i in range(n):
        r = lx[i] - a0 - B * lr[i]
        ss += r * r
    return math.exp(a0), B, math.sqrt(ss / (n - 2))


@njit(cache=True)
def frame_F(a):
    """one-way ANOVA F for each frame size k = 2..30 (groups = positions i mod k)."""
    x = a.astype(np.float64)
    n = len(x)
    gm = x.mean()
    sst = ((x - gm) ** 2).sum()
    out = np.zeros(29)
    for kk in range(29):
        k = kk + 2
        ssb = 0.0
        for p in range(k):
            s = 0.0
            c = 0
            for i in range(p, n, k):
                s += x[i]
                c += 1
            if c > 0:
                m = s / c
                ssb += c * (m - gm) ** 2
        ssw = sst - ssb
        out[kk] = (ssb / (k - 1)) / (ssw / (n - k)) if ssw > 0 else 0.0
    return out


@njit(cache=True)
def kasiski(a):
    """(number of repeat distances, counts divisible by d for d = 2..36). A distance is taken between each
    occurrence of a number and its next occurrence (consecutive repeats; this reading reproduces B1's
    empty list and B2's printed divisor 7; the all-pairs reading gives B2 5 and B3 14, 33)."""
    n = len(a)
    cnt = np.zeros(35, np.int64)
    tot = 0
    for i in range(n):
        for j in range(i + 1, n):
            if a[j] == a[i]:
                dist = j - i
                tot += 1
                for dd in range(35):
                    if dist % (dd + 2) == 0:
                        cnt[dd] += 1
                break
    return tot, cnt


@njit(cache=True)
def acf(a):
    """autocorrelation x sqrt(n) at lags 2..30 (the second reading of 'autoregression')."""
    x = a.astype(np.float64)
    n = len(x)
    x = x - x.mean()
    v = (x * x).sum()
    out = np.zeros(29)
    for kk in range(29):
        k = kk + 2
        s = 0.0
        for i in range(n - k):
            s += x[i] * x[i + k]
        out[kk] = s / v * math.sqrt(n) if v > 0 else 0.0
    return out


@njit(cache=True)
def modulo_chi2(a):
    out = np.zeros(24)
    n = len(a)
    for mm in range(24):
        m = mm + 2
        c = np.zeros(m)
        for i in range(n):
            c[a[i] % m] += 1
        e = n / m
        out[mm] = ((c - e) ** 2 / e).sum()
    return out


@njit(cache=True)
def eng_chi2_minshift(letters, eng):
    """letters: int array 0..25; chi-square against eng at each of 26 cyclic shifts; min."""
    n = len(letters)
    c = np.zeros(26)
    for i in range(n):
        c[letters[i]] += 1
    best = 1e18
    for s in range(26):
        v = 0.0
        for L in range(26):
            e = n * eng[L]
            o = c[(L + s) % 26]
            v += (o - e) ** 2 / e
        if v < best:
            best = v
    return best


@njit(cache=True)
def digit_sum(x):
    s = 0
    while x > 0:
        s += x % 10
        x //= 10
    return s


_R = 2 * RUN_MAX
N_FEAT = 3 + _R + 3 + 58 + 35 + 24 + 2
SIG_SLICES = {"summary": (0, 3), "runs": (3, 3 + _R), "logsort": (3 + _R, 6 + _R),
              "autoreg": (6 + _R, 64 + _R), "kasiski": (64 + _R, 99 + _R),
              "modulo": (99 + _R, 123 + _R), "mod26_cross": (123 + _R, 125 + _R)}
FRAME_SLICE = (6 + _R, 35 + _R)   # the frame-ANOVA half of "autoreg" (Hammer's calls use this half)


@njit(cache=True)
def features(a, eng):
    """Every CRYPTA statistic of one sequence as a flat vector (continuous values behind Hammer's
    significance calls). Layout: SIG_SLICES."""
    f = np.zeros(N_FEAT)
    x = a.astype(np.float64)
    n = len(a)
    f[0] = x.mean()
    f[1] = x.std() * math.sqrt(n / (n - 1.0))
    f[2] = x.max()
    up, dn = runs_counts(a)
    for i in range(RUN_MAX):
        f[3 + i] = up[i]
        f[3 + RUN_MAX + i] = dn[i]
    o = 3 + 2 * RUN_MAX
    A, B, S = logsort(a)
    f[o] = A
    f[o + 1] = B
    f[o + 2] = S
    o += 3
    fr = frame_F(a)
    ac = acf(a)
    for i in range(29):
        f[o + i] = fr[i]
        f[o + 29 + i] = ac[i]
    o += 58
    tot, cnt = kasiski(a)
    for i in range(35):  # excess over expectation, standardized by the binomial sd
        p = 1.0 / (i + 2)
        sd = math.sqrt(tot * p * (1 - p)) if tot > 0 else 1.0
        f[o + i] = (cnt[i] - tot * p) / sd if tot > 0 else 0.0
    o += 35
    mc = modulo_chi2(a)
    for i in range(24):
        f[o + i] = mc[i]
    o += 24
    let = np.zeros(n, np.int64)
    for i in range(n):
        let[i] = (a[i] - 1) % 26
    f[o] = eng_chi2_minshift(let, eng)
    for i in range(n):
        let[i] = (digit_sum(a[i]) - 1) % 26
    f[o + 1] = eng_chi2_minshift(let, eng)
    return f


def feature_names():
    nm = ["mean", "sigma", "max"]
    nm += [f"runs_up_{i}" for i in range(1, RUN_MAX + 1)] + [f"runs_down_{i}" for i in range(1, RUN_MAX + 1)]
    nm += ["logsort_A", "logsort_B", "logsort_S"]
    nm += [f"frameF_{k}" for k in FRAMES] + [f"acf_{k}" for k in FRAMES] + [f"kasiski_z_{d}" for d in DIVISORS] + [f"mod_chi2_{m}" for m in MODULI]
    nm += ["mod26_eng_chi2_min", "crosssum_eng_chi2_min"]
    return nm


def feature_matrix(X):
    X = [np.asarray(x, np.int64) for x in X]
    return np.array([features(x, ENG_HAMMER) for x in X])


# ---------------------------------------------------------------- Hammer's significance calls
class Calls:
    """Hammer's per-item significance calls at level alpha (his level is not printed; the report says which
    alpha reproduces his B2 column best and that one is used throughout)."""

    def __init__(self, n, alpha_ar=0.05, alpha_kas=0.05, alpha_mod=0.005):
        self.n = n
        self.fcrit = np.array([f_crit(k - 1, n - k, alpha_ar) for k in FRAMES])
        self.mcrit = np.array([chi2_crit(m - 1, alpha_mod) for m in MODULI])
        self.alpha_kas = alpha_kas
        self.alpha = (alpha_ar, alpha_kas, alpha_mod)

    def autoreg(self, fF):
        return [int(k) for k, v, c in zip(FRAMES, fF, self.fcrit) if v > c]

    def modulo(self, mc):
        return [int(m) for m, v, c in zip(MODULI, mc, self.mcrit) if v > c]

    def kasiski(self, a):
        tot, cnt = kasiski(np.asarray(a, np.int64))
        return [int(d) for d, k in zip(DIVISORS, cnt) if tot > 0 and binom_sf(int(k), int(tot), 1.0 / d) < self.alpha_kas]

    def counts(self, a, f=None):
        """Hammer's summary numbers: (# significant frames, # significant divisors, # significant moduli,
        # runs of length >= 7)"""
        a = np.asarray(a, np.int64)
        f = features(a, ENG_HAMMER) if f is None else f
        s = SIG_SLICES
        ar = len(self.autoreg(f[FRAME_SLICE[0]:FRAME_SLICE[1]]))
        mo = len(self.modulo(f[s["modulo"][0]:s["modulo"][1]]))
        ka = len(self.kasiski(a))
        up, dn = runs_counts(a)
        r7 = int(up[6:].sum() + dn[6:].sum())
        return ar, ka, mo, r7


_CALLS = {}


def calls_for(n):
    """cached Calls(n) at the default levels (the critical values take a while to compute)."""
    if n not in _CALLS:
        _CALLS[n] = Calls(n)
    return _CALLS[n]


def compress(lst):
    """[2,4,5,6,8] -> '2,4-6,8'"""
    lst = sorted(lst)
    out, i = [], 0
    while i < len(lst):
        j = i
        while j + 1 < len(lst) and lst[j + 1] == lst[j] + 1:
            j += 1
        out.append(f"{lst[i]}" if j == i else (f"{lst[i]},{lst[j]}" if j == i + 1 else f"{lst[i]}-{lst[j]}"))
        i = j + 1
    return ",".join(out) + f"({len(lst)})" if lst else "-(0)"


# ---------------------------------------------------------------- CRYPTT methods
def key_streams(words):
    """words: list of key words in numbering order. -> dict of int arrays (0..25, -1 blank):
    first letters (word n at index n-1), last letters, letter stream without spaces, with spaces."""
    import re
    cl = [re.sub(r"[^a-z]", "", w.lower()) for w in words]
    first = np.array([ord(w[0]) - 97 if w else -1 for w in cl], np.int64)
    last = np.array([ord(w[-1]) - 97 if w else -1 for w in cl], np.int64)
    s = "".join(cl)
    nosp = np.frombuffer(s.encode(), np.uint8).astype(np.int64) - 97
    ws = " ".join(w for w in cl if w)
    sp = np.array([(ord(ch) - 97) if ch != " " else -1 for ch in ws], np.int64)
    return {"I": first, "II": last, "III": nosp, "IV": sp}


@njit(cache=True)
def _decode_chi2(c, stream, lag, eng):
    cnt = np.zeros(26)
    n = 0
    L = len(stream)
    for i in range(len(c)):
        p = c[i] + lag - 1
        if 0 <= p < L:
            v = stream[p]
            if v >= 0:
                cnt[v] += 1
                n += 1
    if n == 0:
        return np.nan, 0
    s = 0.0
    for k in range(26):
        e = n * eng[k]
        s += (cnt[k] - e) ** 2 / e
    return s, n


def method_chi2(c, streams, eng=ENG_HAMMER, lags=None):
    """{method: (mean chi2 over its lags, [chi2 per lag], [letters per lag])}"""
    c = np.asarray(c, np.int64)
    out = {}
    for m, st in streams.items():
        lg = (lags or METHOD_LAGS)[m]
        vals = [_decode_chi2(c, st, lag, eng) for lag in lg]
        chis = [v[0] for v in vals]
        out[m] = (float(np.nanmean(chis)), chis, [v[1] for v in vals])
    return out


def ratio_I_III(c, streams, eng=ENG_HAMMER):
    r = method_chi2(c, {"I": streams["I"], "III": streams["III"]}, eng)
    return r["I"][0] / r["III"][0]


@njit(cache=True)
def ratio_batch(X, lens, s1, s3, eng):
    """ratio mean chi2(I, lags -5..5) / mean chi2(III, lags -10..10) for each row of a padded batch."""
    out = np.zeros(X.shape[0])
    for b in range(X.shape[0]):
        c = X[b, :lens[b]]
        m1 = 0.0
        k1 = 0
        for lag in range(-5, 6):
            v, n = _decode_chi2(c, s1, lag, eng)
            if n > 0:
                m1 += v
                k1 += 1
        m3 = 0.0
        k3 = 0
        for lag in range(-10, 11):
            v, n = _decode_chi2(c, s3, lag, eng)
            if n > 0:
                m3 += v
                k3 += 1
        out[b] = (m1 / k1) / (m3 / k3) if k1 > 0 and k3 > 0 else np.nan
    return out
