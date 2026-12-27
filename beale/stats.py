"""Plaintext-free and key-aware statistics for book-cipher number sequences."""
import json
import math
from bisect import bisect_right
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent


def load_ciphers():
    c = json.loads((ROOT / "data/ciphers.json").read_text())
    return {"B1": c["b1"], "B2": c["b2"]["emended"], "B3": c["b3"]}


def load_doi():
    """Return {n: letter} under Beale's numbering (conventions applied, ambiguous -> default)."""
    d = json.loads((ROOT / "data/derived/doi_beale.json").read_text())
    return {e["n"]: e["letter"] for e in d["words"]}, {e["n"]: e for e in d["words"]}


# ---------------------------------------------------------------- order-free
def distinct_ratio(c):
    return len(set(c)) / len(c)


def reuse_profile(c):
    cnt = Counter(c)
    return {
        "singletons": sum(1 for v in cnt.values() if v == 1),
        "max_uses": max(cnt.values()),
        "top10_share": sum(v for _, v in cnt.most_common(10)) / len(c),
    }


def last_digit_chi2(c):
    obs = np.bincount([x % 10 for x in c], minlength=10)
    exp = len(c) / 10
    return float(((obs - exp) ** 2 / exp).sum()), obs.tolist()


# ---------------------------------------------------------------- order-dependent
def serial_correlation(c):
    a = np.asarray(c, float)
    return float(np.corrcoef(a[:-1], a[1:])[0, 1])


def spearman_serial(c):
    a = np.asarray(c, float)
    r1 = np.argsort(np.argsort(a[:-1]))
    r2 = np.argsort(np.argsort(a[1:]))
    return float(np.corrcoef(r1, r2)[0, 1])


def step_profile(c, small=30):
    d = np.diff(np.asarray(c))
    return {
        "frac_up": float((d > 0).mean()),
        "frac_small_up": float(((d > 0) & (d <= small)).mean()),
        "frac_repeat": float((d == 0).mean()),
        "median_abs_step": float(np.median(np.abs(d))),
    }


def longest_increasing_run(c):
    best = cur = 1
    for a, b in zip(c, c[1:]):
        cur = cur + 1 if b > a else 1
        best = max(best, cur)
    return best


def quarter_sc(c):
    q = len(c) // 4
    return [serial_correlation(c[i * q:(i + 1) * q]) for i in range(4)]


def permutation_p(stat_fn, c, n=2000, seed=0):
    rng = np.random.default_rng(seed)
    obs = stat_fn(c)
    arr = np.asarray(c)
    ge = sum(stat_fn(rng.permutation(arr).tolist()) >= obs for _ in range(n))
    return obs, (ge + 1) / (n + 1)


# ---------------------------------------------------------------- key-aware
def decode(c, letters):
    return "".join(letters.get(n, "?") for n in c)


def positions_by_letter(letters, limit=None):
    pos = defaultdict(list)
    for n in sorted(letters):
        if limit is None or n <= limit:
            pos[letters[n]].append(n)
    return pos


def next_occurrence_rate(c, plain, letters, limit=None):
    """Fraction of i where c[i] is exactly the first word AFTER c[i-1] whose letter is plain[i].

    This is what a person scanning forward through the key from where they left off produces.
    Also returns the fraction where c[i] lies within the next 3 occurrences.
    """
    pos = positions_by_letter(letters, limit)
    hit = near = tot = 0
    for i in range(1, len(c)):
        L = plain[i]
        P = pos.get(L)
        if not P or L == "?":
            continue
        k = bisect_right(P, c[i - 1])
        tot += 1
        if k < len(P) and P[k] == c[i]:
            hit += 1
        if c[i] in P[k:k + 3]:
            near += 1
    if tot == 0:
        # No number of c falls on a letter the key holds (a degenerate simulated cipher):
        # there is nothing to count, so the rate is 0 and not a division by zero.
        return 0.0, 0.0, 0
    return hit / tot, near / tot, tot


def homophone_rank_profile(c, plain, letters):
    """For each position: rank of the chosen number among all key positions with that letter
    (0 = first occurrence in the key). Summarizes whether the encoder favored early words."""
    pos = positions_by_letter(letters)
    ranks, rel = [], []
    for n, L in zip(c, plain):
        P = pos.get(L)
        if not P or n not in P:
            continue
        r = P.index(n)
        ranks.append(r)
        rel.append(r / max(1, len(P) - 1))
    return {"median_rank": float(np.median(ranks)), "mean_relative_rank": float(np.mean(rel)),
            "frac_first_5": float(np.mean(np.array(ranks) < 5))}


def homophones_per_letter(c, plain):
    by = defaultdict(set)
    use = defaultdict(int)
    for n, L in zip(c, plain):
        by[L].add(n)
        use[L] += 1
    return {L: (len(by[L]), use[L]) for L in sorted(by, key=lambda x: -use[x])}


def ioc(text):
    t = [ch for ch in text if ch.isalpha()]
    n = len(t)
    cnt = Counter(t)
    return sum(v * (v - 1) for v in cnt.values()) / (n * (n - 1))


def longest_alpha_run(text, allow_equal=True):
    """Longest run where each letter is >= (or >) the previous one (Gillogly-style)."""
    best, start, cur = 1, 0, 1
    best_span = (0, 1)
    for i in range(1, len(text)):
        a, b = text[i - 1], text[i]
        ok = a.isalpha() and b.isalpha() and (b >= a if allow_equal else b > a)
        cur = cur + 1 if ok else 1
        if cur > best:
            best, best_span = cur, (i - cur + 1, i + 1)
    return best, best_span
