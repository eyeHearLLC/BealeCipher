"""M3: generative models for book-cipher number sequences + ABC model comparison.

Model families (each with a prior over its free parameters)
-----------------------------------------------------------
G_table : genuine encoder like B2's. Unknown English key (random passage of period prose),
          English plaintext. For each letter he works from the first occurrences of that
          letter in the key, choosing rank r with weight exp(-gamma*r); marker words
          (multiples of 10) get weight multiplier mu; never repeats the previous number.
G_scan  : genuine encoder scanning an unknown English key. From the previous number he
          skips ahead s ~ U{0..2m} words, then takes the k-th next occurrence of the letter
          (k-1 ~ Geometric), markers weighted by mu; resets to a random spot w.p. r;
          wraps at the key limit L.
H_doi   : hoaxer scanning the DoI (Beale numbering) for made-up letters: holarchic's model
          generalized with the same skip / k-th occurrence / reset / limit parameters.
          Letters uniform or DoI-initial-weighted.
H_walk  : hoaxer writing numbers without any key: a rising walk with log-normal steps,
          resets, re-use of earlier numbers, avoidance of round numbers.

The statistics vector is computed identically for every sequence (see `stat_vector`).
"""
import re
from bisect import bisect_right
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
import sys  # noqa: E402

sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.ngram import CORPUS, EXCLUDE, strip_gutenberg  # noqa: E402

LET, _ = S.load_doi()
CONV = {811, 1005}
DOI_INIT = np.array([ord(LET[n]) - 97 if n not in CONV else -1 for n in range(1, max(LET) + 1)])

_CACHE = ROOT / "data/derived/corpus_streams.npz"


def corpus_streams():
    """(word-initial letter stream, plaintext letter stream) from the period corpus."""
    if _CACHE.exists():
        d = np.load(_CACHE)
        return d["init"], d["letters"]
    inits, letters = [], []
    for f in sorted(CORPUS.glob("pg*.txt")):
        if f.name in EXCLUDE:
            continue
        t = strip_gutenberg(f.read_text(errors="ignore")).lower()
        words = re.findall(r"[a-z]+(?:['\-][a-z]+)*", t)
        inits.append(np.frombuffer("".join(w[0] for w in words).encode(), np.uint8) - 97)
        letters.append(np.frombuffer(re.sub(r"[^a-z]", "", t).encode(), np.uint8) - 97)
    init, lett = np.concatenate(inits).astype(np.int8), np.concatenate(letters).astype(np.int8)
    np.savez_compressed(_CACHE, init=init, letters=lett)
    return init, lett


INIT, LETTERS = corpus_streams()


def _positions(key_init, limit):
    """positions (1-based) of each letter in key words 1..limit."""
    k = key_init[:limit]
    return [np.nonzero(k == L)[0] + 1 for L in range(26)]


def _plaintext(rng, n):
    s = int(rng.integers(0, len(LETTERS) - n))
    return LETTERS[s:s + n]


def _proxy_key(rng, n_words):
    s = int(rng.integers(0, len(INIT) - n_words))
    return INIT[s:s + n_words]


# ------------------------------------------------------------------ simulators
def sim_G_table(rng, n, p):
    L = p["L"]
    pos = _positions(_proxy_key(rng, L), L)
    plain = _plaintext(rng, n)
    out, prev = [], -1
    cache = {}
    for ch in plain:
        if len(pos[ch]) == 0:  # letter absent from this key: use the nearest letter that exists
            ch = next(c for c in sorted(range(26), key=lambda c: abs(c - ch)) if len(pos[c]))
        P = pos[ch]
        if ch not in cache:
            r = np.arange(len(P))
            w = np.exp(-p["gamma"] * r) * np.where(P % 10 == 0, p["mu"], 1.0)
            cache[ch] = (P, w / w.sum())
        P, w = cache[ch]
        x = int(rng.choice(P, p=w))
        if x == prev and len(P) > 1:
            x = int(rng.choice(P, p=w))
        out.append(x)
        prev = x
    return out


def _scan(rng, n, p, pos, letters, L):
    out = []
    cur = int(rng.integers(1, L + 1))
    pk = p["pk"]
    for ch in letters:
        P = pos[ch]
        if len(P) == 0:
            continue
        if rng.random() < p["r"]:
            cur = int(rng.integers(1, L + 1))
        start = cur + int(rng.integers(0, 2 * p["m"] + 1))
        k = 0
        while rng.random() > pk and k < 8:
            k += 1
        j = bisect_right(P, start) + k
        if p["mu"] != 1.0 and j + 1 < len(P) and rng.random() < 0.5:
            # marker preference between the candidate and the following occurrence
            a, b = P[j % len(P)], P[(j + 1) % len(P)]
            wa = p["mu"] if a % 10 == 0 else 1.0
            wb = p["mu"] if b % 10 == 0 else 1.0
            if rng.random() < wb / (wa + wb):
                j += 1
        cur = int(P[j % len(P)])
        out.append(cur)
        if len(out) == n:
            break
    return out


def sim_G_scan(rng, n, p):
    L = p["L"]
    pos = _positions(_proxy_key(rng, L), L)
    return _scan(rng, n, p, pos, _plaintext(rng, n + 50), L)


def sim_H_doi(rng, n, p):
    L = min(p["L"], len(DOI_INIT))
    pos = _positions(DOI_INIT, L)
    avail = np.array([i for i in range(26) if len(pos[i])])
    if p["letters"] == "uniform":
        letters = rng.choice(avail, n + 50)
    else:
        f = np.array([len(pos[i]) for i in avail], float)
        letters = rng.choice(avail, n + 50, p=f / f.sum())
    return _scan(rng, n, p, pos, letters, L)


def sim_H_walk(rng, n, p):
    L = p["L"]
    out = []
    x = int(rng.integers(1, L // 3 + 2))
    for _ in range(n):
        if out and rng.random() < p["rho"]:
            x = int(out[int(rng.integers(0, len(out)))])
        elif rng.random() < p["r"]:
            x = int(rng.integers(1, L + 1))
        else:
            x = x + max(1, int(round(np.exp(rng.normal(np.log(p["m"]), p["sigma"])))))
            if x > L:
                x = int(rng.integers(1, max(2, L // 4)))
        if x % 10 == 0 and rng.random() < p["alpha"]:
            x = x + int(rng.choice([-3, -2, -1, 1, 2, 3]))
            x = max(1, x)
        out.append(x)
    return out


def _logu(rng, a, b):
    return float(np.exp(rng.uniform(np.log(a), np.log(b))))


PRIORS = {
    "G_table": lambda rng, top: {"L": int(rng.integers(200, top + 1)), "gamma": float(rng.uniform(0.02, 1.2)),
                                 "mu": _logu(rng, 0.25, 4)},
    "G_scan": lambda rng, top: {"L": int(rng.integers(200, top + 1)), "m": int(rng.integers(0, 61)),
                                "pk": float(rng.uniform(0.2, 1.0)), "r": _logu(rng, 0.002, 0.9),
                                "mu": _logu(rng, 0.25, 4)},
    "H_doi": lambda rng, top: {"L": int(rng.integers(200, min(top, 1312) + 1)), "m": int(rng.integers(0, 61)),
                               "pk": float(rng.uniform(0.2, 1.0)), "r": _logu(rng, 0.002, 0.9),
                               "mu": _logu(rng, 0.25, 4),
                               "letters": "uniform" if rng.random() < 0.5 else "doi"},
    "H_walk": lambda rng, top: {"L": int(rng.integers(200, top + 1)), "m": _logu(rng, 3, 300),
                                "sigma": float(rng.uniform(0.2, 1.5)), "r": _logu(rng, 0.005, 0.9),
                                "rho": float(rng.uniform(0.0, 0.6)), "alpha": float(rng.uniform(0, 1))},
}
SIMS = {"G_table": sim_G_table, "G_scan": sim_G_scan, "H_doi": sim_H_doi, "H_walk": sim_H_walk}


# ------------------------------------------------------------------ statistics
STAT_NAMES = ["distinct_ratio", "serial_corr", "frac_up", "frac_small_up", "run_P_le3", "run_P_le10",
              "run_median_log", "mult10_share", "fatigue_Q4_minus_Q1", "top10_share", "next_occ_doi",
              "last_digit_chi2_distinct"]


def stat_vector(c):
    c = list(c)
    a = np.asarray(c)
    d = np.diff(a)
    # run steps
    steps, cur = [], [c[0]]
    for x, y in zip(c, c[1:]):
        if y > x:
            cur.append(y)
        else:
            if len(cur) >= 4:
                steps += [v - u for u, v in zip(cur, cur[1:])]
            cur = [y]
    if len(cur) >= 4:
        steps += [v - u for u, v in zip(cur, cur[1:])]
    steps = np.asarray(steps) if steps else np.array([100])
    q = len(c) // 4
    sc = lambda z: float(np.corrcoef(z[:-1], z[1:])[0, 1]) if np.std(z) > 0 else 0.0  # noqa: E731
    vals, counts = np.unique(a, return_counts=True)
    top10 = np.sort(counts)[::-1][:10].sum() / len(a)
    inkey = [x for x in c]
    dec = "".join(LET.get(x, "?") for x in inkey)
    nocc = S.next_occurrence_rate(inkey, dec, LET)[0]
    ld = np.bincount(vals % 10, minlength=10)
    chi = float(((ld - len(vals) / 10) ** 2 / (len(vals) / 10)).sum())
    return np.array([
        len(vals) / len(a),
        sc(a.astype(float)),
        float((d > 0).mean()),
        float(((d > 0) & (d <= 30)).mean()),
        float((steps <= 3).mean()),
        float((steps <= 10).mean()),
        float(np.log(np.median(steps))),
        float((a % 10 == 0).mean()),
        sc(a[3 * q:].astype(float)) - sc(a[:q].astype(float)),
        float(top10),
        float(nocc),
        chi,
    ])
