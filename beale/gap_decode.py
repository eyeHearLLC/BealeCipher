"""Gap decoding: a key-free attack on a book cipher whose encoder scanned forward through the key.

Premise. If the encoder, after writing number c[i], moved forward to a later word whose initial is
the next plaintext letter, the jump d = c[i+1] - c[i] carries information about that letter: a letter
that begins a fraction f_L of the key's words is reached after roughly Geometric(f_L) words (t: ~6
words, e: ~50, v: ~150). Skipping, taking the k-th suitable word, jumping back and restarting add
mixture components. Results and discussion: results/gap_decode.md.

Part 1  `test1`  The "no small steps" test. B3 has 220 steps inside rising runs (>= 4 increasing
        numbers) and none is <= 3 words. Four families of genuine forward scanners (keys = windows of
        real Gutenberg texts, word initials by m6_keysearch.word_initials; English or name-list
        plaintext) are fitted by ABC to B3's *other* step statistics; the posterior-predictive
        probability of zero run-steps <= 3 is reported per family:
          A  skip ~ U{0..2m} from the last word ("continue from where I was")
          B  the same with a hard floor: skip >= s0, s0 in 0..10 free
          C  skip ~ round(LogNormal)            ("move ahead about N words, then look")
          D  as A, but passes over words within e <= 6 of the last number with prob q
        Every family also takes the k-th suitable word (k-1 ~ Geometric), restarts near the start of
        the key, jumps back locally (LogNormal), avoids numbers used in the last `avoid` positions,
        and wraps at the key's end. `test1_joint` adds B3's repeated consecutive pairs as a side check.

Part 2  `fit`, `calib`  The gap-HMM decoder, calibrated.
        Unknowns: an assignment A (distinct number -> letter), i.e. homophone consistency is exact.
        score(A) = sum_i log P_LM(x_i | x_{i-2} x_{i-1})            trigram (prose, or name-list LM)
                 + sum_{distinct c} log F_c(A[c])                   gap likelihood, exact per window
        The key is fixed: with k = 1 (first suitable word after the start point s), landing on c with
        letter x means s >= prev_x(c), the last x-initial word before c; prev_x(c) is either an unused
        word (x-initial with prob f_x, iid) or the nearest used number below c that A assigns x. So
          F_c(x) = f_x * sum_w P(prev_x(c) = w | A) * prod_{i: c_i = c} P(s_i in [w, c-1])
        and the windows of different x-numbers never overlap. P(s_i <= t) is a start-point mixture
        (forward skips, back-jumps, restarts near the key's start; 56 log-spaced bins) fitted by EM to
        the cipher's own jumps with the letter mixture fixed at English frequencies. An approximate
        per-step HMM (independent gaps) with forward-backward over letter pairs initializes the search;
        simulated annealing (4 restarts x 1M moves) maximizes score(A). The independent-gap HMM alone
        degenerates (rare-initial letters such as e, v, r everywhere), which is why the exact
        window likelihood is used.
        Calibration: synthetic genuine scanners whose parameters are ABC-fitted (all 20 step
        statistics, families A-D pooled) to each target cipher, at its length, with held-out plaintext
        (H1); the same scanners with letters drawn iid from the plaintext's unigram frequencies (H0, no
        language); an "ideal" scanner (first suitable word after the last one) as an upper bound.
        Detection score (declared before calibration): d_Lambda = Lambda - mean Lambda over K
        order-shuffled copies, where Lambda = best score with the trigram LM - best score with a
        unigram LM (the language gain of the decode). Secondary: z of the decode's mean LM
        log-probability against the shuffles.

Part 3  `apply`  B3 (prose and name-list LMs), B1 part 2 (= B1[206:]), and B2 (a table encoding:
        not a scanner, should not look like one), each against 10 order-shuffled copies; `report`
        places them in the calibrated H1/H0 distributions.

    .venv/bin/python -m beale.gap_decode test1                 # part 1 (~6 min)
    .venv/bin/python -m beale.gap_decode fit                   # ABC fits of the calibration scanners (~7 min)
    .venv/bin/python -m beale.gap_decode calib B3_english H1 16 [seed]   # one calibration arm (<= ~12 min)
        configs: B3_english, B3_names, B1p2_english, B3_ideal, B1p2_ideal; kinds H1, H0, Hwalk
        (seed > 0 writes an extra batch that `report` pools with the first)
    .venv/bin/python -m beale.gap_decode apply                 # part 3 (~5 min)
    .venv/bin/python -m beale.gap_decode                       # (= report) merge -> results/gap_decode.json
    .venv/bin/python -m beale.gap_decode all                   # everything in sequence (~2 h)
Parts are cached in data/derived/gap_decode/.  NUMBA_NUM_THREADS defaults to 2.
"""
import os

os.environ.setdefault("NUMBA_NUM_THREADS", "2")

import json  # noqa: E402
import math  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
from numba import njit, prange  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.ngram import strip_gutenberg, to_idx  # noqa: E402
from beale.m6_keysearch import CORPUS_DIRS, word_initials  # noqa: E402

CACHE = ROOT / "data/derived/gap_decode"
CACHE.mkdir(parents=True, exist_ok=True)
OUT_JSON = ROOT / "results/gap_decode.json"

EXCLUDE = {"pg4300.txt", "pg300.txt"}       # Ulysses (too late); the DoI itself (tiny)
HELDOUT = {"pg1661.txt", "pg245.txt", "pg20203.txt", "pg33.txt"}   # synthetic plaintext only


# ====================================================================== corpus, f_L, language models
def corpus():
    """Word-initial streams of every corpus book (key texts) and letter streams split into
    LM-training books and held-out plaintext books."""
    f = CACHE / "corpus.npz"
    if f.exists():
        d = np.load(f)
        return {k: d[k] for k in d.files}
    seen, inits, bounds, train, held = set(), [], [0], [], []
    for d in CORPUS_DIRS:
        for p in sorted(d.glob("pg*.txt")):
            if p.name in seen or p.name in EXCLUDE:
                continue
            seen.add(p.name)
            t = strip_gutenberg(p.read_text(errors="ignore"))
            w = word_initials(t).astype(np.int8)
            inits.append(w)
            bounds.append(bounds[-1] + len(w))
            if d.name == "gutenberg":
                (held if p.name in HELDOUT else train).append(to_idx(t).astype(np.int8))
    out = {"inits": np.concatenate(inits), "bounds": np.array(bounds, np.int64),
           "train_letters": np.concatenate(train), "held_letters": np.concatenate(held)}
    np.savez_compressed(f, **out)
    return out


C = corpus()
INITS, BOUNDS = C["inits"], C["bounds"]
F_INIT = np.bincount(INITS, minlength=26).astype(float) + 1.0
F_INIT /= F_INIT.sum()                                       # f_L: word-initial frequencies
ENG = np.bincount(C["train_letters"], minlength=26).astype(float) + 1.0
ENG /= ENG.sum()                                             # English letter (unigram) frequencies


def names_stream(n=3_000_000, seed=777):
    """Long stream of B3-style name/residence lists (cycles_isomorphs generator)."""
    f = CACHE / f"names_{seed}.npy"
    if f.exists():
        return np.load(f)
    from beale.cycles_isomorphs import b3_like_plaintext
    rng = np.random.default_rng(seed)
    parts, tot = [], 0
    while tot < n:
        p = b3_like_plaintext(rng, 2000, "terse" if rng.random() < 0.4 else "full").astype(np.int8)
        parts.append(p)
        tot += len(p)
    s = np.concatenate(parts)[:n]
    np.save(f, s)
    return s


def train_lm(streams, order=3, lams=(0.75, 0.18, 0.06, 0.01)):
    """Interpolated n-gram: natural-log conditional table logP[(a*26+b)*26+c] = log P(c | a b)."""
    a = np.concatenate([np.asarray(s, np.int64) for s in streams])
    probs = []
    for n in range(1, order + 1):
        code = np.zeros(len(a) - n + 1, np.int64)
        for k in range(n):
            code = code * 26 + a[k: len(a) - n + 1 + k]
        cnt = np.bincount(code, minlength=26 ** n).astype(float).reshape(-1, 26)
        tot = cnt.sum(1, keepdims=True)
        probs.append(np.where(tot > 0, cnt / np.maximum(tot, 1), 1 / 26))
    # interpolate: highest order first
    P = np.full(26 ** order, lams[-1] / 26)
    for j, n in enumerate(range(order, 0, -1)):
        pn = probs[n - 1].ravel()
        P += lams[j] * np.tile(pn, 26 ** (order - n))
    return np.log(P)


def lms():
    f = CACHE / "lms.npz"
    if f.exists():
        d = np.load(f)
        return {k: d[k] for k in d.files}
    prose = train_lm([C["train_letters"]])
    nm = train_lm([names_stream(1_000_000, seed=4242)])
    names = np.log(0.7 * np.exp(nm) + 0.3 * np.exp(prose))
    out = {"prose": prose, "names": names}
    np.savez_compressed(f, **out)
    return out


LM = lms()


def lm_uni(order=3):
    """Unigram LM in trigram layout (no sequential information)."""
    return np.tile(np.log(ENG), 26 ** (order - 1))


# ====================================================================== synthetic scanning encoder
# parameter vector layout
P_L, P_S0, P_M, P_KIND, P_MUS, P_SIGS, P_PK, P_RESET, P_R0, P_BACK, P_MB, P_SB, P_AVOID, P_EXCL, P_QEXCL = range(15)
NPAR = 15
PAR_NAMES = ["L", "s0", "m", "kind", "mu_s", "sig_s", "pk", "p_reset", "R0", "p_back", "mb", "sb", "avoid",
             "excl", "q_excl"]


@njit(cache=True)
def scan_encode(key, plain, p, out):
    """Genuine forward scanner on key initials key[0..L-1] (= words 1..L).
    Each letter: optionally restart (start point u ~ U[0, R0]) or jump back (u = cur - LogNormal),
    else u = cur; skip s words (s0 + U{0..2m}, or round(LogNormal)); take the k-th word after u+s
    whose initial is the letter (k-1 ~ Geometric(pk), k <= 8), passing over numbers used in the last
    `avoid` positions and (with prob q_excl) over words within `excl` of the previous number;
    wrap at L. Letters absent from the key use the alphabetically nearest present
    letter. Returns the letters actually encoded in `out_letters` order (same as plain unless
    substituted)."""
    L = int(p[P_L])
    present = np.zeros(26, np.bool_)
    for j in range(L):
        present[key[j]] = True
    sub = np.empty(26, np.int64)
    for x in range(26):
        best, bd = 0, 100
        for y in range(26):
            if present[y] and abs(y - x) < bd:
                bd = abs(y - x)
                best = y
        sub[x] = best
    n = len(plain)
    cur = np.random.randint(0, max(2, int(p[P_R0])))
    s0, m, kind = int(p[P_S0]), int(p[P_M]), int(p[P_KIND])
    avoid = int(p[P_AVOID])
    excl = int(p[P_EXCL])
    for i in range(n):
        x = sub[plain[i]]
        prev = cur
        r = np.random.random()
        if r < p[P_RESET]:
            u = np.random.randint(0, max(2, int(p[P_R0])))
        elif r < p[P_RESET] + p[P_BACK]:
            b = int(round(math.exp(p[P_MB] + p[P_SB] * np.random.randn())))
            u = cur - max(1, b)
            if u < 0:
                u = 0
        else:
            u = cur
        if kind == 0:
            s = s0 + (np.random.randint(0, 2 * m + 1) if m > 0 else 0)
        else:
            s = s0 + int(round(math.exp(p[P_MUS] + p[P_SIGS] * np.random.randn())))
        k = 1
        while np.random.random() > p[P_PK] and k < 8:
            k += 1
        pos = (u + s) % L
        cnt = 0
        steps = 0
        while True:
            pos += 1
            if pos > L:
                pos = 1
            steps += 1
            if key[pos - 1] == x:
                ok = True
                if avoid > 0 and steps < L:
                    for j in range(max(0, i - avoid), i):
                        if out[j] == pos:
                            ok = False
                            break
                if ok and excl > 0 and i > 0 and steps < L and abs(pos - prev) <= excl:
                    if np.random.random() < p[P_QEXCL]:
                        ok = False
                if ok:
                    cnt += 1
                    if cnt >= k:
                        break
            if steps > 3 * L:
                break
        out[i] = pos
        cur = pos
    return sub


# ---------------------------------------------------------------------- statistics
STAT_NAMES = ["distinct_ratio", "serial_corr", "frac_up", "up_4_10", "up_11_30", "up_31_100",
              "log_med_up", "log_med_down", "down_le30", "run_frac", "run_4_10", "run_med_log",
              "top10_share", "recent20", "rep_pairs", "log_med_val", "log_q90_val", "log_max_val",
              "run_le3_share", "up_le3_share", "run_le3_count", "n_run_steps"]
NST = len(STAT_NAMES)
SI = {s: i for i, s in enumerate(STAT_NAMES)}
TARGET_STATS = ["run_le3_share", "up_le3_share"]          # the small-step statistics (test 1 target)
FIT_OTHER = [s for s in STAT_NAMES[:20] if s not in TARGET_STATS]
FIT_ALL = STAT_NAMES[:20]


@njit(cache=True)
def _median(a):
    if len(a) == 0:
        return 1.0
    b = np.sort(a)
    m = len(b)
    return 0.5 * (b[(m - 1) // 2] + b[m // 2])


@njit(cache=True)
def stat_vec(c, out):
    n = len(c)
    srt = np.sort(c)
    counts = np.empty(n, np.int64)
    k, run = 0, 1
    for i in range(1, n):
        if srt[i] == srt[i - 1]:
            run += 1
        else:
            counts[k] = run
            k += 1
            run = 1
    counts[k] = run
    k += 1
    out[0] = k / n
    cs = np.sort(counts[:k])[::-1]
    top = 0
    for j in range(min(10, k)):
        top += cs[j]
    out[12] = top / n
    # serial correlation
    ma = 0.0
    mb = 0.0
    for i in range(n - 1):
        ma += c[i]
        mb += c[i + 1]
    ma /= n - 1
    mb /= n - 1
    sab = 0.0
    saa = 0.0
    sbb = 0.0
    for i in range(n - 1):
        sab += (c[i] - ma) * (c[i + 1] - mb)
        saa += (c[i] - ma) ** 2
        sbb += (c[i + 1] - mb) ** 2
    out[1] = sab / math.sqrt(saa * sbb) if saa > 0 and sbb > 0 else 0.0
    ups = np.empty(n, np.float64)
    downs = np.empty(n, np.float64)
    nu = 0
    nd = 0
    u410 = 0
    u1130 = 0
    u31100 = 0
    ule3 = 0
    dle30 = 0
    for i in range(n - 1):
        d = c[i + 1] - c[i]
        if d > 0:
            ups[nu] = d
            nu += 1
            if d <= 3:
                ule3 += 1
            elif d <= 10:
                u410 += 1
            elif d <= 30:
                u1130 += 1
            elif d <= 100:
                u31100 += 1
        elif d < 0:
            downs[nd] = -d
            nd += 1
            if -d <= 30:
                dle30 += 1
    out[2] = nu / (n - 1)
    nu1 = max(nu, 1)
    out[3] = u410 / nu1
    out[4] = u1130 / nu1
    out[5] = u31100 / nu1
    out[6] = math.log(_median(ups[:nu]))
    out[7] = math.log(_median(downs[:nd]))
    out[8] = dle30 / max(nd, 1)
    out[19] = ule3 / nu1
    # rising runs (>= 4 numbers, each larger than the last)
    rs = np.empty(n, np.float64)
    nr = 0
    i = 0
    while i < n:
        j = i
        while j + 1 < n and c[j + 1] > c[j]:
            j += 1
        if j - i + 1 >= 4:
            for t in range(i, j):
                rs[nr] = c[t + 1] - c[t]
                nr += 1
        i = j + 1
    r3 = 0
    r410 = 0
    for t in range(nr):
        if rs[t] <= 3:
            r3 += 1
        elif rs[t] <= 10:
            r410 += 1
    out[9] = nr / (n - 1)
    out[10] = r410 / max(nr, 1)
    out[11] = math.log(_median(rs[:nr])) if nr > 0 else math.log(100.0)
    out[18] = r3 / max(nr, 1)
    out[20] = r3
    out[21] = nr
    # recent reuse within 20 positions
    rr = 0
    for i in range(n):
        for j in range(max(0, i - 20), i):
            if c[j] == c[i]:
                rr += 1
                break
    out[13] = rr / n
    # repeated consecutive pairs
    codes = np.empty(n - 1, np.int64)
    for i in range(n - 1):
        codes[i] = c[i] * 100000 + c[i + 1]
    codes = np.sort(codes)
    dup = 0
    for i in range(1, n - 1):
        if codes[i] == codes[i - 1]:
            dup += 1
    out[14] = dup
    out[15] = math.log(max(1.0, _median(srt.astype(np.float64))))
    out[16] = math.log(max(1.0, float(srt[int(0.9 * (n - 1))])))
    out[17] = math.log(max(1.0, float(srt[n - 1])))


def stats_of(c):
    out = np.zeros(NST)
    stat_vec(np.asarray(c, np.int64), out)
    return out


@njit(parallel=True, cache=True)
def sim_batch(inits, key_starts, plain_src, plain_starts, n, params, seeds, stats_out):
    N = params.shape[0]
    for t in prange(N):
        np.random.seed(seeds[t])
        p = params[t]
        L = int(p[P_L])
        key = inits[key_starts[t]: key_starts[t] + L].astype(np.int64)
        plain = plain_src[plain_starts[t]: plain_starts[t] + n].astype(np.int64)
        c = np.zeros(n, np.int64)
        scan_encode(key, plain, p, c)
        stat_vec(c, stats_out[t])


def key_starts(rng, N, Ls):
    """Random key windows of length L inside a single real book."""
    lens = np.diff(BOUNDS)
    out = np.empty(N, np.int64)
    for t in range(N):
        L = int(Ls[t])
        ok = np.nonzero(lens > L + 10)[0]
        b = int(rng.choice(ok, p=lens[ok] / lens[ok].sum()))
        out[t] = BOUNDS[b] + int(rng.integers(0, lens[b] - L))
    return out


def prior(rng, family, N, Lrange):
    P = np.zeros((N, NPAR))
    P[:, P_L] = rng.integers(Lrange[0], Lrange[1] + 1, N)
    P[:, P_PK] = rng.uniform(0.2, 1.0, N)
    P[:, P_RESET] = np.exp(rng.uniform(np.log(0.002), np.log(0.6), N))
    P[:, P_R0] = np.exp(rng.uniform(np.log(5), np.log(P[:, P_L])))
    P[:, P_BACK] = rng.uniform(0, 0.6, N)
    tot = P[:, P_RESET] + P[:, P_BACK]
    sc = np.where(tot > 0.95, 0.95 / tot, 1.0)
    P[:, P_RESET] *= sc
    P[:, P_BACK] *= sc
    P[:, P_MB] = rng.uniform(np.log(3), np.log(400), N)
    P[:, P_SB] = rng.uniform(0.1, 1.5, N)
    P[:, P_AVOID] = rng.integers(0, 31, N)
    if family == "A":
        P[:, P_KIND] = 0
        P[:, P_M] = rng.integers(0, 41, N)
    elif family == "B":
        P[:, P_KIND] = 0
        P[:, P_S0] = rng.integers(0, 11, N)
        P[:, P_M] = rng.integers(0, 41, N)
    elif family == "C":
        P[:, P_KIND] = 1
        P[:, P_MUS] = rng.uniform(np.log(1), np.log(80), N)
        P[:, P_SIGS] = rng.uniform(0.05, 1.5, N)
    elif family == "D":
        P[:, P_KIND] = 0
        P[:, P_M] = rng.integers(0, 41, N)
        P[:, P_EXCL] = rng.integers(0, 7, N)
        P[:, P_QEXCL] = rng.uniform(0, 1, N)
    return P


def plain_source(kind):
    return C["held_letters"] if kind == "english" else names_stream()


def simulate(rng, P, n, plain_kind="english"):
    src = plain_source(plain_kind)
    N = len(P)
    ks = key_starts(rng, N, P[:, P_L])
    ps = rng.integers(0, len(src) - n - 1, N)
    seeds = rng.integers(0, 2 ** 31 - 1, N)
    out = np.zeros((N, NST))
    sim_batch(INITS, ks, src, ps, n, P, seeds, out)
    return out


def encode_one(rng, p, n, plain_kind="english", plain=None):
    """One synthetic genuine cipher: (numbers, true letters actually encoded)."""
    L = int(p[P_L])
    ks = int(key_starts(rng, 1, [L])[0])
    key = INITS[ks: ks + L].astype(np.int64)
    if plain is None:
        src = plain_source(plain_kind)
        s = int(rng.integers(0, len(src) - n - 1))
        plain = src[s: s + n].astype(np.int64)
    c = np.zeros(n, np.int64)
    _seed(int(rng.integers(0, 2 ** 31 - 1)))
    sub = scan_encode(key, plain, p, c)
    return c, sub[plain], key


@njit(cache=True)
def _seed(s):
    np.random.seed(s)


# ---------------------------------------------------------------------- ABC
TARGETS = {"B3": dict(n=618, L=(975, 1400)), "B1p2": dict(n=314, L=(1000, 3200))}


def target_cipher(name):
    c = S.load_ciphers()
    return {"B3": c["B3"], "B1p2": c["B1"][206:], "B2": c["B2"]}[name]


def abc(obs, X, cols, eps):
    idx = [SI[s] for s in cols]
    Z = X[:, idx]
    med = np.median(Z, 0)
    mad = np.median(np.abs(Z - med), 0) * 1.4826
    mad = np.where(mad > 1e-9, mad, Z.std(0) + 1e-9)
    D = np.sqrt((((Z - obs[idx]) / mad) ** 2).sum(1))
    k = max(20, int(eps * len(D)))
    acc = np.argsort(D)[:k]
    return acc, D


def _jsonable(x):
    if isinstance(x, dict):
        return {str(k): _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    if isinstance(x, (np.floating, float)):
        return None if not np.isfinite(x) else round(float(x), 6)
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, np.ndarray):
        return _jsonable(x.tolist())
    return x


FIT_STEPS = ["distinct_ratio", "serial_corr", "frac_up", "up_4_10", "up_11_30", "up_31_100", "log_med_up",
             "log_med_down", "down_le30", "run_frac", "run_4_10", "run_med_log", "log_med_val", "log_q90_val",
             "log_max_val"]
FAMILY_LABEL = {"A": "skip U{0..2m} from the last word", "B": "skip s0 + U{0..2m}, hard floor s0 in 0..10",
                "C": "skip round(LogNormal)", "D": "skip U{0..2m}, avoids words within e<=6 of the last (prob q)"}


def _predict(rng, P, R, n, plain_kind):
    PP = np.repeat(P, R, axis=0)
    XX = simulate(rng, PP, n, plain_kind)
    return XX


def test1(N=150000, R=20, seed=11, eps_list=(0.001, 0.002, 0.005), main_eps=0.002):
    """Part 1: P(no run-steps <= 3) under genuine forward scanners fitted to B3's *other* statistics."""
    rng = np.random.default_rng(seed)
    tg = TARGETS["B3"]
    obs = stats_of(target_cipher("B3"))
    res = {"observed": dict(zip(STAT_NAMES, obs)), "stat_sets": {"other": FIT_OTHER, "steps_only": FIT_STEPS},
           "N_prior_sims_per_family": N, "resims_per_accepted": R, "main_eps": main_eps,
           "family_labels": FAMILY_LABEL, "fits": {}, "model_averaged": {}}
    t0 = time.time()
    for plain_kind in ("english", "names"):
        sims = {}
        for fam in ("A", "B", "C", "D"):
            P = prior(rng, fam, N, tg["L"])
            sims[fam] = (P, simulate(rng, P, tg["n"], plain_kind))
        for set_name, cols in (("other", FIT_OTHER), ("steps_only", FIT_STEPS)):
            # pooled ABC model choice (equal priors) -> model-averaged P0
            Xall = np.concatenate([sims[f][1] for f in sims])
            lab = np.concatenate([[f] * N for f in sims])
            for eps in eps_list:
                acc_all, _ = abc(obs, Xall, cols, eps / 4)      # same absolute acceptance count
                post = {f: float((lab[acc_all] == f).mean()) for f in sims}
                p0s, out = {}, {}
                for fam in sims:
                    P, X = sims[fam]
                    acc, D = abc(obs, X, cols, eps)
                    XX = _predict(rng, P[acc], R, tg["n"], plain_kind)
                    cnt = XX[:, SI["run_le3_count"]]
                    per = cnt.reshape(len(acc), R)
                    p0 = float((cnt == 0).mean())
                    p0s[fam] = p0
                    key = f"{fam}|{plain_kind}|{set_name}|{eps}"
                    entry = {"family": fam, "plaintext": plain_kind, "stat_set": set_name, "eps": eps,
                             "accepted": int(len(acc)), "abc_distance_median_accepted": float(np.median(D[acc])),
                             "expected_run_le3_count": float(cnt.mean()),
                             "P_zero_run_le3": p0, "P_zero_run_le3_poisson": float(np.exp(-per.mean(1)).mean()),
                             "n_predictive_sims": int(len(cnt)),
                             "P_up_le3_share_le_obs": float((XX[:, SI["up_le3_share"]] <= obs[SI["up_le3_share"]]).mean())}
                    if eps == main_eps:
                        mu, sd = XX.mean(0), XX.std(0) + 1e-12
                        entry["predictive_z"] = {s_: float((obs[SI[s_]] - mu[SI[s_]]) / sd[SI[s_]]) for s_ in FIT_ALL}
                        entry["posterior_quantiles_10_50_90"] = {
                            nm: [float(np.quantile(P[acc, j], q)) for q in (0.1, 0.5, 0.9)]
                            for j, nm in enumerate(PAR_NAMES)}
                        if fam == "B":
                            s0 = P[acc, P_S0].astype(int)
                            entry["s0_posterior"] = {int(v): float((s0 == v).mean()) for v in range(11)}
                            entry["P_zero_given_s0"] = {int(v): float((per[s0 == v] == 0).mean())
                                                        for v in range(11) if (s0 == v).any()}
                        if fam == "D":
                            e = P[acc, P_EXCL].astype(int)
                            entry["excl_posterior"] = {int(v): float((e == v).mean()) for v in range(7)}
                    res["fits"][key] = entry
                    out[fam] = p0
                avg = float(sum(post[f] * p0s[f] for f in sims))
                res["model_averaged"][f"{plain_kind}|{set_name}|{eps}"] = {"family_posterior": post,
                                                                            "P_zero_by_family": p0s,
                                                                            "P_zero_model_averaged": avg}
                print(f"[test1] {plain_kind:7s} {set_name:10s} eps={eps}: P0 " +
                      " ".join(f"{f}={p0s[f]:.4f}" for f in sims) + f"  post={post}  avg={avg:.4f} "
                      f"t={time.time() - t0:.0f}s", flush=True)
    (CACHE / "test1.json").write_text(json.dumps(_jsonable(res), indent=1))
    return res




def test1_joint(N=100000, eps=0.002, R=40, seed=12):
    """Side check: B3's two other step-pattern facts under the same fitted scanners: only 2 repeated
    consecutive number pairs, jointly with no run-steps <= 3 (fit on FIT_OTHER, which includes rep_pairs)."""
    rng = np.random.default_rng(seed)
    tg = TARGETS["B3"]
    obs = stats_of(target_cipher("B3"))
    out = {}
    for plain_kind in ("english", "names"):
        for fam in ("A", "B", "C", "D"):
            P = prior(rng, fam, N, tg["L"])
            X = simulate(rng, P, tg["n"], plain_kind)
            acc, _ = abc(obs, X, FIT_OTHER, eps)
            XX = _predict(rng, P[acc], R, tg["n"], plain_kind)
            rp = XX[:, SI["rep_pairs"]]
            r3 = XX[:, SI["run_le3_count"]]
            out[f"{fam}|{plain_kind}"] = {
                "n_predictive": int(len(rp)), "rep_pairs_quantiles_1_5_50": [float(np.quantile(rp, q)) for q in
                                                                              (0.01, 0.05, 0.5)],
                "P_rep_pairs_le2": float((rp <= 2).mean()), "P_zero_run_le3": float((r3 == 0).mean()),
                "P_joint": float(((rp <= 2) & (r3 == 0)).mean()),
                "recent20_pred_mean": float(XX[:, SI["recent20"]].mean())}
            print(f"[test1_joint] {fam} {plain_kind}: {out[f'{fam}|{plain_kind}']}", flush=True)
    out["observed"] = {"rep_pairs": float(obs[SI["rep_pairs"]]), "recent20": float(obs[SI["recent20"]])}
    (CACHE / "test1_joint.json").write_text(json.dumps(_jsonable(out), indent=1))
    return out


# ====================================================================== gap emission model (EM)
KMAX = 4                     # k-th suitable word, k = 1..KMAX
DMAX = 7000                  # largest |offset| tabulated


def _components():
    """Start-point components: ('rel', lo, hi) start = c_prev + J, J ~ U[lo, hi] (forward skips >= 0,
    back-jumps < 0); ('abs', lo, hi) restart: start = u ~ U[lo, hi] (absolute position)."""
    pos = list(range(0, 11)) + [11, 14, 18, 23, 30, 40, 52, 68, 90, 120, 160, 210, 280, 370, 500, 700,
                                 1000, 1400, 2000, 3001]
    comps = []
    for a, b in zip(pos[:-1], pos[1:]):
        comps.append((0, a, b - 1))
    neg = [1, 4, 8, 13, 21, 33, 51, 81, 126, 201, 321, 501, 801, 1301, 2001, 3001]
    for a, b in zip(neg[:-1], neg[1:]):
        comps.append((0, -(b - 1), -a))
    ab = [0, 5, 10, 20, 40, 80, 160, 320, 640, 1300, 3001]
    for a, b in zip(ab[:-1], ab[1:]):
        comps.append((1, a, b - 1))
    return np.array(comps, np.int64)


COMPS = _components()


def nb_cum(f):
    """CNB[k-1, x, t] = P(k-th x-initial word is within t words after the start), t = 0..DMAX."""
    t = np.arange(1, DMAX + 1, dtype=float)
    out = np.zeros((KMAX, 26, DMAX + 1))
    for x in range(26):
        fx = f[x]
        lq = np.log1p(-fx)
        for k in range(1, KMAX + 1):
            # log C(j-1, k-1) + k log f + (j-k) log(1-f), j >= k
            lc = np.zeros_like(t)
            for r in range(1, k):
                lc += np.log(np.maximum(t - r, 1e-300)) - np.log(r)
            lp = lc + k * np.log(fx) + (t - k) * lq
            pr = np.where(t >= k, np.exp(lp), 0.0)
            out[k - 1, x, 1:] = np.cumsum(pr)
    return out


CNB = nb_cum(F_INIT)


@njit(cache=True)
def _landing_table(c, comps, cnb):
    """A[i, comp, k, x] = P(landing on c[i] | component, k, letter x) (includes the landing f_x)."""
    n = len(c)
    nc = comps.shape[0]
    K = cnb.shape[0]
    T = cnb.shape[2] - 1
    A = np.zeros((n, nc, K, 26))
    for i in range(n):
        for j in range(nc):
            typ, lo, hi = comps[j, 0], comps[j, 1], comps[j, 2]
            if typ == 0:
                if i == 0:
                    continue
                d = c[i] - c[i - 1]
            else:
                d = c[i]
            w = hi - lo + 1
            a = d - lo
            b = d - hi - 1
            if a <= 0:
                continue
            if a > T:
                a = T
            if b > T:
                b = T
            for k in range(K):
                for x in range(26):
                    v = cnb[k, x, a] - (cnb[k, x, b] if b > 0 else 0.0)
                    A[i, j, k, x] = v / w
    return A


def fit_emissions(c, pi=None, iters=300, alpha=0.3):
    """EM for component weights w and k-weights q on the cipher's own jumps (letters ~ pi).
    Returns logE[i, x] = log( sum_{comp,k} w q A[i,comp,k,x] / f_x ) (gap-factor form) and the fit."""
    c = np.asarray(c, np.int64)
    pi = ENG if pi is None else pi
    A = _landing_table(c, COMPS, CNB)
    V = np.einsum("ijkx,x->ijk", A, pi)                 # marginal over letters
    nc = len(COMPS)
    isabs = COMPS[:, 0] == 1
    w = np.ones(nc) / nc
    q = np.array([0.6, 0.25, 0.1, 0.05])[:KMAX]
    q /= q.sum()
    rows = np.arange(1, len(c))
    for _ in range(iters):
        R = V[rows] * w[None, :, None] * q[None, None, :]
        tot = R.sum((1, 2), keepdims=True) + 1e-300
        R /= tot
        w = R.sum((0, 2)) + alpha
        w /= w.sum()
        q = R.sum((0, 1)) + alpha
        q /= q.sum()
    ll = float(np.log((V[rows] * w[None, :, None] * q[None, None, :]).sum((1, 2)) + 1e-300).sum())
    E = np.einsum("ijkx,j,k->ix", A, w, q)
    wa = np.where(isabs, w, 0.0)
    wa = wa / wa.sum() if wa.sum() > 0 else isabs / isabs.sum()
    E[0] = np.einsum("jkx,j,k->x", A[0], wa, q)
    E = E / F_INIT[None, :]
    logE = np.log(E + 1e-300)
    fit = {"w": w, "q": q, "loglik": ll, "P_forward_skip": float(w[(COMPS[:, 0] == 0) & (COMPS[:, 1] >= 0)].sum()),
           "P_back": float(w[(COMPS[:, 0] == 0) & (COMPS[:, 1] < 0)].sum()), "P_restart": float(w[isabs].sum()),
           "P_skip_le2": float(w[(COMPS[:, 0] == 0) & (COMPS[:, 1] >= 0) & (COMPS[:, 2] <= 2)].sum())}
    return logE, fit


# ====================================================================== decoder: forward-backward + annealing
def _prep(c):
    vals, sym = np.unique(np.asarray(c), return_inverse=True)
    k = len(vals)
    order = np.argsort(sym, kind="stable")
    occ_ptr = np.zeros(k + 1, np.int64)
    np.cumsum(np.bincount(sym, minlength=k), out=occ_ptr[1:])
    return vals, sym.astype(np.int64), k, occ_ptr, order.astype(np.int64)


@njit(cache=True)
def fb_trigram(logE, lm, logeng):
    """Posterior marginals gamma[i, x] of the trigram HMM (states = letter pairs) with emissions."""
    n = logE.shape[0]
    E = np.empty((n, 26))
    for i in range(n):
        m = logE[i].max()
        for x in range(26):
            E[i, x] = math.exp(logE[i, x] - m)
    T = np.empty((26, 26, 26))
    for a in range(26):
        for b in range(26):
            for x in range(26):
                T[a, b, x] = math.exp(lm[(a * 26 + b) * 26 + x])
    p0 = np.exp(logeng)
    al = np.zeros((n, 26, 26))
    for a in range(26):
        for b in range(26):
            al[1, a, b] = p0[a] * E[0, a] * p0[b] * E[1, b]
    al[1] /= al[1].sum()
    for i in range(2, n):
        for a in range(26):
            for b in range(26):
                s = 0.0
                for z in range(26):
                    s += al[i - 1, z, a] * T[z, a, b]
                al[i, a, b] = s * E[i, b]
        al[i] /= al[i].sum()
    be = np.ones((n, 26, 26))
    for i in range(n - 2, 0, -1):
        for z in range(26):
            for a in range(26):
                s = 0.0
                for b in range(26):
                    s += T[z, a, b] * E[i + 1, b] * be[i + 1, a, b]
                be[i, z, a] = s
        be[i] /= be[i].sum()
    g = np.zeros((n, 26))
    for i in range(1, n):
        for a in range(26):
            for b in range(26):
                g[i, b] += al[i, a, b] * be[i, a, b]
        g[i] /= g[i].sum()
    for a in range(26):
        for b in range(26):
            g[0, a] += al[1, a, b] * be[1, a, b]
    g[0] /= g[0].sum()
    return g


# ---------------------------------------------------------------------- exact local key marginalization
# Under the scan model with k = 1 (the first suitable word after the start point s), landing on c with
# letter x means: no x-initial word in (s, c). Equivalently s >= prev_x(c), the last x-initial word
# before c. Given an assignment A of letters to the used numbers, prev_x(c) is either an unused word
# (an x-initial with prob f_x each, iid) or the nearest used number below c assigned x. The key is
# fixed, so every use of number c shares that window. Per distinct number c with letter x:
#   F_c(x) = f_x * sum_w P(prev_x(c) = w | A) * prod_{i: c_i = c} P(s_i in [w, c-1])
# and the windows of different x-numbers do not overlap, so log P(c | A) = sum_c log F_c(A[c]).
# P(s_i <= t) comes from the EM-fitted start distribution (forward skips, back-jumps, restarts).
# Skipping suitable words (k >= 2) is absorbed by the start distribution (approximation).

@njit(cache=True)
def _cw_tables(c, comps, w, wabs0):
    """CW_i(t) = P(start_i <= t), t = -1..c_i-1, stored at cw[ptr[i] + t + 1]."""
    n = len(c)
    ptr = np.zeros(n + 1, np.int64)
    for i in range(n):
        ptr[i + 1] = ptr[i] + c[i] + 1
    cw = np.zeros(ptr[n])
    for i in range(n):
        ci = c[i]
        for jc in range(comps.shape[0]):
            typ, lo, hi = comps[jc, 0], comps[jc, 1], comps[jc, 2]
            if i == 0:
                if typ == 0:
                    continue
                wt = wabs0[jc]
            else:
                wt = w[jc]
            if wt <= 0:
                continue
            if typ == 0:
                a = c[i - 1] + lo
                b = c[i - 1] + hi
            else:
                a = lo
                b = hi
            width = b - a + 1
            for t in range(0, ci):
                v = (t - a + 1) / width
                if v > 1.0:
                    v = 1.0
                if v > 0:
                    cw[ptr[i] + t + 1] += wt * v
    return ptr, cw


@njit(cache=True)
def _num_factor(j, x, mp, vals, use_ptr, uses, cw_ptr, cw, f):
    c = vals[j]
    fx = f[x]
    q = 1.0 - fx
    m0 = use_ptr[j]
    m1 = use_ptr[j + 1]
    total = 0.0
    qu = 1.0
    jj = j - 1
    w = c - 1
    while w > 0:
        if jj >= 0 and vals[jj] == w:
            if mp[jj] == x:
                break
            jj -= 1
            w -= 1
            continue
        prod = 1.0
        for a in range(m0, m1):
            i = uses[a]
            prod *= cw[cw_ptr[i] + c] - cw[cw_ptr[i] + w]
        total += fx * qu * prod
        qu *= q
        w -= 1
        if qu < 1e-13:
            return fx * total + 1e-300
    wb = w if w > 0 else 0
    prod = 1.0
    for a in range(m0, m1):
        i = uses[a]
        prod *= cw[cw_ptr[i] + c] - cw[cw_ptr[i] + wb]
    total += qu * prod
    return fx * total + 1e-300


@njit(cache=True)
def _lm_term(text, t, lm, logeng):
    if t < 2:
        return logeng[text[t]]
    return lm[(text[t - 2] * 26 + text[t - 1]) * 26 + text[t]]


@njit(parallel=True, cache=True)
def anneal_exact(sym, k, occ_ptr, occ, vals, cw_ptr, cw, lm, logeng, f, eng, lam, use_gap, beta, init_maps,
                 iters, T0, T1, collect_from, seeds):
    """Simulated annealing over number->letter maps; score = LM + sum_c log F_c (or, with use_gap=0,
    LM + sum_c log f(A[c]) only). beta < 1 tempers the gap term towards the f prior."""
    R = init_maps.shape[0]
    n = len(sym)
    best_sc = np.full(R, -1e300)
    best_maps = init_maps.copy()
    counts = np.zeros((R, k, 26))
    logf = np.log(f)
    for r in prange(R):
        np.random.seed(seeds[r])
        mp = init_maps[r].copy()
        text = np.empty(n, np.int64)
        for i in range(n):
            text[i] = mp[sym[i]]
        cnt = np.zeros(26)
        for i in range(n):
            cnt[text[i]] += 1
        logF = np.empty(k)
        for j in range(k):
            if use_gap:
                logF[j] = beta * math.log(_num_factor(j, mp[j], mp, vals, occ_ptr, occ, cw_ptr, cw, f)) \
                    + (1 - beta) * logf[mp[j]]
            else:
                logF[j] = logf[mp[j]]
        cur = 0.0
        for t in range(n):
            cur += _lm_term(text, t, lm, logeng)
        for j in range(k):
            cur += logF[j]
        pen = 0.0
        for x in range(26):
            pen += abs(cnt[x] / n - eng[x])
        cur -= lam * n * pen
        best_sc[r] = cur
        stamp = np.zeros(n, np.int64)
        starts = np.empty(3 * n, np.int64)
        tick = 0
        lr = math.log(T1 / T0)
        for it in range(iters):
            T = T0 * math.exp(lr * it / iters)
            s = np.random.randint(k)
            old = mp[s]
            new = np.random.randint(25)
            if new >= old:
                new += 1
            tick += 1
            m = 0
            for jj in range(occ_ptr[s], occ_ptr[s + 1]):
                p = occ[jj]
                for t in range(p, min(p + 3, n)):
                    if stamp[t] != tick:
                        stamp[t] = tick
                        starts[m] = t
                        m += 1
            d_old = 0.0
            for a in range(m):
                d_old += _lm_term(text, starts[a], lm, logeng)
            for jj in range(occ_ptr[s], occ_ptr[s + 1]):
                text[occ[jj]] = new
            d_new = 0.0
            for a in range(m):
                d_new += _lm_term(text, starts[a], lm, logeng)
            # gap factors: this number, the next `old` number above it, the next `new` number above it
            jo = -1
            jn = -1
            nf_s = 0.0
            nf_o = 0.0
            nf_n = 0.0
            dF = 0.0
            if use_gap:
                for j2 in range(s + 1, k):
                    if jo < 0 and mp[j2] == old:
                        jo = j2
                    if jn < 0 and mp[j2] == new:
                        jn = j2
                    if jo >= 0 and jn >= 0:
                        break
                mp[s] = new
                nf_s = beta * math.log(_num_factor(s, new, mp, vals, occ_ptr, occ, cw_ptr, cw, f)) \
                    + (1 - beta) * logf[new]
                dF = nf_s - logF[s]
                if jo >= 0:
                    nf_o = beta * math.log(_num_factor(jo, old, mp, vals, occ_ptr, occ, cw_ptr, cw, f)) \
                        + (1 - beta) * logf[old]
                    dF += nf_o - logF[jo]
                if jn >= 0:
                    nf_n = beta * math.log(_num_factor(jn, new, mp, vals, occ_ptr, occ, cw_ptr, cw, f)) \
                        + (1 - beta) * logf[new]
                    dF += nf_n - logF[jn]
                mp[s] = old
            else:
                nf_s = logf[new]
                dF = nf_s - logF[s]
            c_ = occ_ptr[s + 1] - occ_ptr[s]
            dpen = 0.0
            if lam > 0:
                dpen = (abs((cnt[old] - c_) / n - eng[old]) + abs((cnt[new] + c_) / n - eng[new])
                        - abs(cnt[old] / n - eng[old]) - abs(cnt[new] / n - eng[new]))
            delta = d_new - d_old + dF - lam * n * dpen
            if delta >= 0 or np.random.random() < math.exp(delta / T):
                mp[s] = new
                logF[s] = nf_s
                if jo >= 0:
                    logF[jo] = nf_o
                if jn >= 0:
                    logF[jn] = nf_n
                cnt[old] -= c_
                cnt[new] += c_
                cur += delta
                if cur > best_sc[r]:
                    best_sc[r] = cur
                    best_maps[r, :] = mp
            else:
                for jj in range(occ_ptr[s], occ_ptr[s + 1]):
                    text[occ[jj]] = old
            if it >= collect_from and (it % 64) == 0:
                for j in range(k):
                    counts[r, j, mp[j]] += 1.0
    return best_sc, best_maps, counts


@njit(cache=True)
def score_map(sym, k, occ_ptr, occ, vals, cw_ptr, cw, lm, logeng, f, mp, use_gap, beta):
    n = len(sym)
    text = np.empty(n, np.int64)
    for i in range(n):
        text[i] = mp[sym[i]]
    s = 0.0
    for t in range(n):
        s += _lm_term(text, t, lm, logeng)
    for j in range(k):
        if use_gap:
            s += beta * math.log(_num_factor(j, mp[j], mp, vals, occ_ptr, occ, cw_ptr, cw, f)) \
                + (1 - beta) * math.log(f[mp[j]])
        else:
            s += math.log(f[mp[j]])
    return s


LOGENG = np.log(ENG)
LOGF = np.log(F_INIT)
# letters whose word-initial frequencies are alike cannot be told apart by jump lengths alone
F_CLASS = np.digitize(F_INIT, [0.003, 0.01, 0.017, 0.026, 0.033, 0.05, 0.1])


def lm_mean(text_idx, lm):
    t = np.asarray(text_idx, np.int64)
    return float(lm[(t[:-2] * 26 + t[1:-1]) * 26 + t[2:]].mean())


DEC = dict(restarts=4, iters=1_000_000, T0=3.0, T1=0.2, lam=0.0, beta=1.0)


def decode(c, lm_name="prose", gap=True, seed=0, restarts=None, iters=None, T0=None, T1=None, lam=None,
           truth=None, init="fb", return_detail=False, beta=None):
    """Gap-HMM decode of cipher c (exact local-window gap likelihood + trigram LM + homophone
    consistency). gap=False: LM + number prior only (no jump information) -> ablation."""
    restarts = restarts or DEC["restarts"]
    iters = iters or DEC["iters"]
    T0 = DEC["T0"] if T0 is None else T0
    T1 = DEC["T1"] if T1 is None else T1
    lam = DEC["lam"] if lam is None else lam
    beta = DEC["beta"] if beta is None else beta
    c = np.asarray(c, np.int64)
    n = len(c)
    lm = LM[lm_name] if isinstance(lm_name, str) else lm_name
    vals, sym, k, occ_ptr, occ = _prep(c)
    logE, fit = fit_emissions(c) if gap else (np.zeros((n, 26)), {})
    w = fit["w"] if gap else np.ones(len(COMPS)) / len(COMPS)
    isabs = COMPS[:, 0] == 1
    wa = np.where(isabs, w, 0.0)
    wa = wa / wa.sum() if wa.sum() > 0 else isabs / isabs.sum()
    cw_ptr, cw = _cw_tables(c, COMPS, w, wa)
    mult = np.bincount(sym, minlength=k)
    rng = np.random.default_rng(seed)
    inits = np.empty((restarts, k), np.int64)
    if init == "fb":
        g = fb_trigram(logE + LOGF[None, :] / mult[sym][:, None], lm, LOGENG)
        sc = np.zeros((k, 26))
        np.add.at(sc, sym, np.log(g + 1e-12))
        inits[0] = sc.argmax(1)
        for r in range(1, restarts):
            z = sc / (1.0 + r)
            pr = np.exp(z - z.max(1, keepdims=True))
            pr /= pr.sum(1, keepdims=True)
            inits[r] = [rng.choice(26, p=pr[jj]) for jj in range(k)]
    elif init == "truth":          # oracle start (diagnostic): the true map, then annealing from T0
        g = None
        tr = np.asarray(truth)
        for jj in range(k):
            inits[:, jj] = np.bincount(tr[sym == jj], minlength=26).argmax()
    else:
        g = None
        for r in range(restarts):
            inits[r] = rng.choice(26, size=k, p=ENG)
    seeds = rng.integers(0, 2 ** 31 - 1, restarts)
    bs, bm, cnts = anneal_exact(sym, k, occ_ptr, occ, vals, cw_ptr, cw, lm, LOGENG, F_INIT, ENG, lam, int(gap),
                                beta, inits, iters, T0, T1, int(0.8 * iters), seeds)
    r = int(np.argmax(bs))
    mp = bm[r]
    text = mp[sym]
    out = {"score": float(bs[r]), "score_per_letter": float(bs[r] / n), "lm_mean": lm_mean(text, lm),
           "text": "".join(chr(97 + x) for x in text), "restart_scores": [float(x) for x in bs],
           "restart_agreement": float(np.mean([(bm[a][sym] == text).mean() for a in range(restarts) if a != r]))
           if restarts > 1 else None}
    if gap:
        out["emission_fit"] = {kk: v for kk, v in fit.items() if kk not in ("w", "q")}
    if truth is not None:
        tr = np.asarray(truth)
        out["acc"] = float((text == tr).mean())
        out["acc_fclass"] = float((F_CLASS[text] == F_CLASS[tr]).mean())
        if g is not None:
            out["acc_fb_init"] = float((g.argmax(1) == tr).mean())
        tmap = np.zeros(k, np.int64)
        for jj in range(k):
            tmap[jj] = np.bincount(tr[sym == jj], minlength=26).argmax()
        out["true_score"] = float(score_map(sym, k, occ_ptr, occ, vals, cw_ptr, cw, lm, LOGENG, F_INIT, tmap,
                                            int(gap), beta))
        out["true_lm_mean"] = lm_mean(tmap[sym], lm)
        mpm = cnts.sum(0).argmax(1)
        out["acc_mpm"] = float((mpm[sym] == tr).mean())
    if return_detail:
        out["map"] = {int(v): chr(97 + mp[jj]) for jj, v in enumerate(vals)}
        out["counts"] = cnts.sum(0)
        out["sym"] = sym
    return out



# ====================================================================== scanners fitted to each cipher
def fit_scanners(target, plain_kind="english", N=120000, keep=400, seed=21):
    """ABC (all 20 step statistics incl. the small-step ones), families A-D pooled with equal
    priors -> accepted parameter sets used to simulate genuine scanners that look like `target`."""
    f = CACHE / f"fit_{target}_{plain_kind}.npz"
    if f.exists():
        d = np.load(f, allow_pickle=True)
        return d["P"], d["fam"], json.loads(str(d["info"]))
    rng = np.random.default_rng(seed)
    tg = TARGETS[target]
    obs = stats_of(target_cipher(target))
    Ps, Xs, fams = [], [], []
    for fam in ("A", "B", "C", "D"):
        P = prior(rng, fam, N, tg["L"])
        Ps.append(P)
        Xs.append(simulate(rng, P, tg["n"], plain_kind))
        fams += [fam] * N
    P, X, fams = np.concatenate(Ps), np.concatenate(Xs), np.array(fams)
    acc, D = abc(obs, X, FIT_ALL, keep / len(X))
    PP = P[acc]
    XX = _predict(rng, PP, 5, tg["n"], plain_kind)
    mu, sd = XX.mean(0), XX.std(0) + 1e-12
    info = {"target": target, "plaintext": plain_kind, "N_per_family": N, "accepted": int(len(acc)),
            "family_posterior": {fm: float((fams[acc] == fm).mean()) for fm in ("A", "B", "C", "D")},
            "predictive_z": {s_: float((obs[SI[s_]] - mu[SI[s_]]) / sd[SI[s_]]) for s_ in FIT_ALL},
            "posterior_median": {nm: float(np.median(PP[:, j])) for j, nm in enumerate(PAR_NAMES)},
            "P_zero_run_le3_predictive": float((XX[:, SI["run_le3_count"]] == 0).mean())}
    np.savez(f, P=PP, fam=fams[acc], info=json.dumps(_jsonable(info)))
    print(f"[fit] {target} {plain_kind}: {info['family_posterior']}", flush=True)
    return PP, fams[acc], info



# ====================================================================== calibration
def ideal_params(L=1130):
    """Reference scanner for an upper bound on power: first suitable word right after the last one."""
    p = np.zeros(NPAR)
    p[P_L], p[P_PK], p[P_R0], p[P_RESET] = L, 1.0, 60, 0.02
    return p


CONFIGS = {
    "B3_english": dict(target="B3", plain="english", lm="prose", source="fit"),
    "B3_names": dict(target="B3", plain="names", lm="names", source="fit"),
    "B1p2_english": dict(target="B1p2", plain="english", lm="prose", source="fit"),
    "B3_ideal": dict(target="B3", plain="english", lm="prose", source="ideal"),
    "B1p2_ideal": dict(target="B1p2", plain="english", lm="prose", source="ideal"),
}
K_SHUF = 3


def score_cipher(c, lm_name, rng, truth=None, k_shuf=K_SHUF, lm_only=False):
    """Decode c (trigram and unigram LM) and K order-shuffled copies; return the detection scores."""
    lmu = lm_uni()
    r = decode(c, lm_name, truth=truth, seed=int(rng.integers(1 << 30)))
    ru = decode(c, lmu, truth=truth, seed=int(rng.integers(1 << 30)))
    rec = {k_: r[k_] for k_ in ("score", "lm_mean", "text", "restart_agreement", "acc", "acc_fclass", "acc_mpm",
                                "true_score", "true_lm_mean", "emission_fit") if k_ in r}
    rec["score_uni"] = ru["score"]
    rec["Lambda"] = r["score"] - ru["score"]
    if truth is not None:
        rec["acc_gap_only"] = ru["acc"]
    if lm_only and truth is not None:
        rec["acc_lm_only"] = decode(c, lm_name, gap=False, truth=truth, seed=int(rng.integers(1 << 30)))["acc"]
    sh_lm, sh_L = [], []
    for _ in range(k_shuf):
        cs = rng.permutation(np.asarray(c))
        a = decode(cs, lm_name, seed=int(rng.integers(1 << 30)))
        b = decode(cs, lmu, seed=int(rng.integers(1 << 30)))
        sh_lm.append(a["lm_mean"])
        sh_L.append(a["score"] - b["score"])
    rec["shuf_lm_mean"] = sh_lm
    rec["shuf_Lambda"] = sh_L
    rec["z_lm"] = float((r["lm_mean"] - np.mean(sh_lm)) / (np.std(sh_lm, ddof=1) + 1e-9))
    rec["z_Lambda"] = float((rec["Lambda"] - np.mean(sh_L)) / (np.std(sh_L, ddof=1) + 1e-9))
    rec["d_Lambda"] = float(rec["Lambda"] - np.mean(sh_L))
    rec["d_lm"] = float(r["lm_mean"] - np.mean(sh_lm))
    return rec


def null_letters(rng, n, plain_kind):
    src = plain_source(plain_kind)
    fr = np.bincount(src[:2_000_000], minlength=26).astype(float) + 1e-3
    return rng.choice(26, n, p=fr / fr.sum())


def calib(config, kind, n_sims, seed=0):
    """kind H1: genuine scanner with real plaintext; H0: same scanner, letters iid (no language)."""
    cf = CONFIGS[config]
    tg = TARGETS[cf["target"]]
    n = tg["n"]
    rng = np.random.default_rng(1000 * seed + (1 if kind == "H1" else 2) + 17 * list(CONFIGS).index(config))
    if cf["source"] == "fit":
        P, fam, _ = fit_scanners(cf["target"], cf["plain"])
    if kind == "Hwalk":            # M3's keyless hoax walk, ABC-accepted for the target (extra null)
        return calib_hwalk(config, n_sims, rng, seed)
    out = []
    f = CACHE / (f"calib_{config}_{kind}.json" if seed == 0 else f"calib_{config}_{kind}_s{seed}.json")
    t0 = time.time()
    for t in range(n_sims):
        p = P[rng.integers(len(P))] if cf["source"] == "fit" else ideal_params()
        plain = None if kind == "H1" else null_letters(rng, n, cf["plain"])
        c, truth, _ = encode_one(rng, p, n, cf["plain"], plain=plain)
        rec = score_cipher(c, cf["lm"], rng, truth=truth, lm_only=(kind == "H1"))
        rec.update({"params": dict(zip(PAR_NAMES, p)), "distinct": int(len(set(c.tolist()))),
                    "stats": dict(zip(STAT_NAMES, stats_of(c)))})
        out.append(rec)
        print(f"[calib {config} {kind}] {t + 1}/{n_sims} acc={rec['acc']:.3f} fcls={rec['acc_fclass']:.3f} "
              f"Lambda={rec['Lambda']:.1f} zL={rec['z_Lambda']:.2f} zlm={rec['z_lm']:.2f} t={time.time() - t0:.0f}s",
              flush=True)
        f.write_text(json.dumps(_jsonable(out)))
    return out


def calib_hwalk(config, n_sims, rng, seed=0):
    """False-positive check on M3's H_walk hoax model (rising numbers written without any key),
    with parameters accepted by M3's ABC for the target cipher (cycles_isomorphs.abc_params)."""
    from beale import cycles_isomorphs as CI
    from beale import m3_models as M3
    cf = CONFIGS[config]
    tg = TARGETS[cf["target"]]
    n = tg["n"]
    ab = CI.abc_params(cf["target"], target_cipher(cf["target"]), n)
    walks = [p for m, p in ab["accepted"] if m == "H_walk"]
    f = CACHE / (f"calib_{config}_Hwalk.json" if seed == 0 else f"calib_{config}_Hwalk_s{seed}.json")
    out, t0 = [], time.time()
    for t in range(n_sims):
        while True:
            c = np.asarray(M3.sim_H_walk(rng, n, walks[int(rng.integers(len(walks)))]), np.int64)
            if len(c) == n and c.min() >= 1:
                break
        rec = score_cipher(c, cf["lm"], rng)
        rec.update({"distinct": int(len(set(c.tolist()))), "stats": dict(zip(STAT_NAMES, stats_of(c)))})
        out.append(rec)
        print(f"[calib {config} Hwalk] {t + 1}/{n_sims} Lambda={rec['Lambda']:.1f} dL={rec['d_Lambda']:.1f} "
              f"zlm={rec['z_lm']:.2f} t={time.time() - t0:.0f}s", flush=True)
        f.write_text(json.dumps(_jsonable(out)))
    return out


def apply_real(k_shuf=10, seed=5):
    rng = np.random.default_rng(seed)
    res = {}
    for name, lm_name in (("B3", "prose"), ("B3", "names"), ("B1p2", "prose"), ("B2", "prose")):
        c = np.asarray(target_cipher(name), np.int64)
        rec = score_cipher(c, lm_name, rng, k_shuf=k_shuf)
        rec["stats"] = dict(zip(STAT_NAMES, stats_of(c)))
        res[f"{name}|{lm_name}"] = rec
        print(f"[apply] {name} {lm_name}: Lambda={rec['Lambda']:.1f} zL={rec['z_Lambda']:.2f} "
              f"zlm={rec['z_lm']:.2f} lm={rec['lm_mean']:.3f} {rec['text'][:70]}", flush=True)
    (CACHE / "apply.json").write_text(json.dumps(_jsonable(res)))
    return res



# ====================================================================== report
SCORE_KEYS = ("d_Lambda", "Lambda", "z_Lambda", "z_lm", "d_lm", "lm_mean")


def _summ(v):
    v = np.asarray([x for x in v if x is not None], float)
    if len(v) == 0:
        return None
    return {"mean": float(v.mean()), "sd": float(v.std(ddof=1)) if len(v) > 1 else 0.0, "median": float(np.median(v)),
            "min": float(v.min()), "max": float(v.max()), "n": int(len(v))}


def summarize_calib(config):
    out = {"config": CONFIGS[config]}
    recs = {}
    for kind in ("H1", "H0"):
        for f in sorted(CACHE.glob(f"calib_{config}_{kind}*.json")):
            recs.setdefault(kind, []).extend(json.loads(f.read_text()))
    if "H1" not in recs or "H0" not in recs:
        return None
    H1, H0 = recs["H1"], recs["H0"]
    out["n_H1"], out["n_H0"] = len(H1), len(H0)
    out["accuracy_H1"] = {k: _summ([r.get(k) for r in H1]) for k in
                          ("acc", "acc_fclass", "acc_mpm", "acc_gap_only", "acc_lm_only")}
    out["accuracy_H0"] = {k: _summ([r.get(k) for r in H0]) for k in ("acc", "acc_fclass")}
    out["search_check_H1_score_minus_true"] = _summ([r["score"] - r["true_score"] for r in H1])
    # pooled shuffle SD of Lambda (within-cipher), for a less noisy z than K = 3 shuffles allow
    allsh = [np.asarray(r["shuf_Lambda"]) for r in H1 + H0]
    pooled = float(np.sqrt(np.mean([np.var(a, ddof=1) for a in allsh])))
    out["pooled_shuffle_sd_Lambda"] = pooled
    for r in H1 + H0:
        r["z_Lambda_pooled"] = r["d_Lambda"] / pooled
    shuf_z = []
    for a in allsh:
        for i in range(len(a)):
            shuf_z.append((a[i] - np.delete(a, i).mean()) / pooled)
    keys = SCORE_KEYS + ("z_Lambda_pooled",)
    out["scores_H1"] = {k: _summ([r[k] for r in H1]) for k in keys}
    out["scores_H0"] = {k: _summ([r[k] for r in H0]) for k in keys}
    pw = {}
    for k in keys:
        a1 = np.array([r[k] for r in H1])
        a0 = np.array([r[k] for r in H0])
        thr = float(np.quantile(a0, 0.95))
        # AUC: P(H1 score > H0 score)
        auc = float(np.mean([(x > y) + 0.5 * (x == y) for x in a1 for y in a0]))
        pw[k] = {"H0_q95": thr, "power_at_H0_q95": float((a1 > thr).mean()), "AUC_H1_vs_H0": auc}
    zp1 = np.array([r["z_Lambda_pooled"] for r in H1])
    zp0 = np.array([r["z_Lambda_pooled"] for r in H0])
    pw["shuffle_test_z_pooled_gt2"] = {"power_H1": float((zp1 > 2).mean()), "FPR_H0_scanner": float((zp0 > 2).mean()),
                                       "FPR_order_shuffled": float((np.array(shuf_z) > 2).mean()),
                                       "n_shuffle_draws": len(shuf_z)}
    out["power"] = pw
    hw = []
    for f in sorted(CACHE.glob(f"calib_{config}_Hwalk*.json")):
        hw.extend(json.loads(f.read_text()))
    if hw:
        dh = np.array([r["d_Lambda"] for r in hw])
        out["hoax_walk_null"] = {
            "n": len(hw), "d_Lambda": _summ(dh), "z_lm": _summ([r["z_lm"] for r in hw]),
            "FPR_d_Lambda_above_H0_q95": float((dh > pw["d_Lambda"]["H0_q95"]).mean()),
            "frac_d_Lambda_above_H1_median": float((dh > np.median([r["d_Lambda"] for r in H1])).mean()),
            "FPR_z_pooled_gt2": float((dh / pooled > 2).mean()),
            "emission_P_forward_skip": _summ([r["emission_fit"]["P_forward_skip"] for r in hw])}
    out["sim_records"] = {"H1": [{k: r.get(k) for k in ("acc", "acc_fclass", "acc_gap_only", "acc_lm_only",
                                                         "Lambda", "d_Lambda", "z_lm", "distinct")} for r in H1],
                          "H0": [{k: r.get(k) for k in ("acc", "Lambda", "d_Lambda", "z_lm", "distinct")} for r in H0]}
    out["example_H1_decode"] = {"decode": H1[0]["text"][:120], "acc": H1[0]["acc"]}
    return out, H1, H0, pooled


MATCH = {"B3|prose": "B3_english", "B3|names": "B3_names", "B1p2|prose": "B1p2_english"}


def _gauss_lr(x, a1, a0):
    def ll(v, a):
        m, sd = np.mean(a), np.std(a, ddof=1) + 1e-9
        return -0.5 * ((v - m) / sd) ** 2 - np.log(sd)
    return float(np.exp(ll(x, a1) - ll(x, a0)))


def report():
    res = {"method": {"decoder": DEC, "K_shuffles_calibration": K_SHUF, "K_shuffles_real": 10,
                      "f_init": dict(zip("abcdefghijklmnopqrstuvwxyz", F_INIT.round(4).tolist())),
                      "heldout_plaintext_books": sorted(HELDOUT), "n_key_books": int(len(BOUNDS) - 1)}}
    f = CACHE / "test1.json"
    if f.exists():
        res["test1_no_small_steps"] = json.loads(f.read_text())
    f = CACHE / "test1_joint.json"
    if f.exists():
        res["test1_repeated_pairs_side_check"] = json.loads(f.read_text())
    res["fitted_scanners"] = {}
    for t, k in (("B3", "english"), ("B3", "names"), ("B1p2", "english")):
        g = CACHE / f"fit_{t}_{k}.npz"
        if g.exists():
            res["fitted_scanners"][f"{t}_{k}"] = json.loads(str(np.load(g, allow_pickle=True)["info"]))
    res["calibration"] = {}
    cal = {}
    for config in CONFIGS:
        r = summarize_calib(config)
        if r is None:
            continue
        res["calibration"][config] = r[0]
        cal[config] = r[1:]
    f = CACHE / "apply.json"
    if f.exists():
        real = json.loads(f.read_text())
        for key, rec in real.items():
            cfg = MATCH.get(key)
            if cfg and cfg in cal:
                H1, H0, pooled = cal[cfg]
                d1 = np.array([r["d_Lambda"] for r in H1])
                d0 = np.array([r["d_Lambda"] for r in H0])
                l1 = np.array([r["Lambda"] for r in H1])
                l0 = np.array([r["Lambda"] for r in H0])
                rec["vs_calibration"] = {
                    "config": cfg,
                    "d_Lambda": rec["d_Lambda"],
                    "p_H0_d_Lambda_ge_real": float((np.sum(d0 >= rec["d_Lambda"]) + 1) / (len(d0) + 1)),
                    "frac_H1_d_Lambda_le_real": float((d1 <= rec["d_Lambda"]).mean()),
                    "LR_H1_vs_H0_d_Lambda_gauss": _gauss_lr(rec["d_Lambda"], d1, d0),
                    "p_H0_Lambda_ge_real": float((np.sum(l0 >= rec["Lambda"]) + 1) / (len(l0) + 1)),
                    "frac_H1_Lambda_le_real": float((l1 <= rec["Lambda"]).mean()),
                    "LR_H1_vs_H0_Lambda_gauss": _gauss_lr(rec["Lambda"], l1, l0),
                    "z_Lambda_pooled_sd": rec["d_Lambda"] / pooled,
                    "d_lm": rec["d_lm"],
                    "p_H0_d_lm_ge_real": float((np.sum(np.array([r["d_lm"] for r in H0]) >= rec["d_lm"]) + 1)
                                               / (len(H0) + 1)),
                    "frac_H1_d_lm_le_real": float((np.array([r["d_lm"] for r in H1]) <= rec["d_lm"]).mean()),
                    "LR_H1_vs_H0_d_lm_gauss": _gauss_lr(rec["d_lm"], [r["d_lm"] for r in H1],
                                                        [r["d_lm"] for r in H0]),
                }
        res["real"] = real
    OUT_JSON.write_text(json.dumps(_jsonable(res), indent=1))
    print(f"wrote {OUT_JSON}")
    return res


def main(argv):
    """No argument: merge the cached parts into results/gap_decode.json (seconds). `all` reruns
    everything in sequence (about 2 hours at 2 threads; each step is under ~20 minutes)."""
    cmd = argv[1] if len(argv) > 1 else "report"
    if cmd in ("test1", "all"):
        test1()
        test1_joint()
    if cmd in ("fit", "all"):
        for t, k in (("B3", "english"), ("B3", "names"), ("B1p2", "english")):
            fit_scanners(t, k)
    if cmd == "calib":
        config, kind, n = argv[2], argv[3], int(argv[4]) if len(argv) > 4 else 16
        calib(config, kind, n, seed=int(argv[5]) if len(argv) > 5 else 0)
    if cmd == "all":
        for config in CONFIGS:
            for kind in ("H1", "H0"):
                calib(config, kind, {"B3_names": 12, "B3_ideal": 10, "B1p2_ideal": 10}.get(config, 16))
        calib("B3_english", "H1", 16, seed=1)        # second batch for the main target
        calib("B3_english", "H0", 16, seed=1)
        calib("B3_english", "Hwalk", 12)
    if cmd in ("apply", "all"):
        apply_real()
    if cmd in ("report", "all"):
        report()


if __name__ == "__main__":
    main(sys.argv)
