"""What can be told from what the bealedeciphered.com page reveals. Rules frozen in results/seller_claim.md before running.

A. Placement: can "noe sooner sed than done" sit in Cipher 1 or 3 with every number keeping one letter, and how often do
   other 20-letter phrases sit there as easily?
B. Repeats: the page says the location is "encoded multiple times within the cipher". Would a passage written out more than
   once, word for word, leave repeated numbers at a fixed distance, and are they there?
C. Value: the pamphlet's weights at a day's prices, against the page's $100m.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
QUOTE = "noesoonersedthandone"
SEED = 20261228


def letters(s):
    return re.sub(r"[^a-z]", "", s.lower())


def prose():
    d = json.loads((ROOT / "data/sources/beale_papers_text.json").read_text())
    out = []

    def walk(x):
        if isinstance(x, str):
            out.append(x)
        elif isinstance(x, dict):
            [walk(v) for v in x.values()]
        elif isinstance(x, list):
            [walk(v) for v in x]
    walk(d)
    t = " ".join(s for s in out if len(s) > 200 and sum(c.isalpha() for c in s) > .7 * len(s))
    return letters(t)


def fits(window, phrase):
    seen = {}
    return all(seen.setdefault(n, ch) == ch for n, ch in zip(window, phrase))


def starts(c, phrase):
    return [i for i in range(len(c) - len(phrase) + 1) if fits(c[i:i + len(phrase)], phrase)]


def placement(c, text, rng, n=5000):
    L = len(QUOTE)
    ctrl = [text[i:i + L] for i in rng.integers(0, len(text) - L, n)]
    alpha = list(text)
    junk = ["".join(rng.choice(alpha, L)) for _ in range(n)]
    q = starts(c, QUOTE)
    rows = {}
    for name, ps in (("pamphlet_prose", ctrl), ("random_letters", junk)):
        k = np.array([len(starts(c, p)) for p in ps])
        rows[name] = {"fit_somewhere": float((k > 0).mean()), "fit_at_opening": float(np.mean([fits(c[:L], p) for p in ps])),
                      "median_places": float(np.median(k)), "share_with_as_many_places_as_quote": float((k >= len(q)).mean())}
    return {"numbers": len(c), "opening_distinct": len(set(c[:L])), "quote_places": len(q), "places": len(c) - L + 1,
            "quote_fits_opening": 0 in q, **rows}


def pairs(c):
    c = np.asarray(c)
    i, j = np.nonzero(np.triu(c[:, None] == c[None, :], 1))
    return i, j, len(c)


def lag_max(i, j, n, lo=20):
    d = np.abs(i - j)
    return int(np.bincount(d[(d >= lo) & (d <= n - 20)], minlength=1).max(initial=0))


def lag_stat(c):
    return lag_max(*pairs(c))


def null_lags(c, k, rng):
    i, j, n = pairs(c)
    out = []
    for _ in range(k):
        p = rng.permutation(n)
        out.append(lag_max(p[i], p[j], n))
    return np.array(out)


def beats_own_shuffles(c, rng, k=400):
    return lag_stat(c) > np.quantile(null_lags(c, k, rng), .99)


def key_pool():
    from beale.doi import first_letter, numbering
    pool = {}
    for n, w in numbering("printed_back").items():
        pool.setdefault(first_letter(w), []).append(n)
    return pool


def encode(msg, pool, a, rng):
    out, w = [], {}
    for ch in msg:
        p = pool.get(ch) or pool["a"]
        if ch not in w:
            order = rng.permutation(len(p))
            k = (np.arange(len(p)) + 1.0) ** -a
            w[ch] = (np.array(p)[order], k / k.sum())
        out.append(int(rng.choice(w[ch][0], p=w[ch][1])))
    return out


def repeats(c, text, rng, trials=300, shuffles=2000):
    n, distinct, pool = len(c), len(set(c)), key_pool()

    def msg(m=None):
        i = int(rng.integers(0, len(text) - n))
        t = text[i:i + n]
        return t if m is None else m(t)
    grid = np.arange(0, 2.01, .1)
    a = float(min(grid, key=lambda g: abs(np.mean([len(set(encode(msg(), pool, g, rng))) for _ in range(12)]) - distinct)))

    obs, null = lag_stat(c), null_lags(c, shuffles, rng)
    out = {"tuned_exponent": a, "observed": obs, "p": float((1 + (null >= obs).sum()) / (1 + shuffles)), "threshold_99": float(np.quantile(null, .99)), "power": {}}
    for L in (60, 100, 150, 200):
        for k in (2, 3):
            if L * k > n:
                continue

            def plant(t, L=L, k=k):
                p, rest = t[:L], t[L:]
                gap = (n - L * k) // k
                s = "".join(p + rest[j * gap:(j + 1) * gap] for j in range(k))
                return (s + rest[k * gap:])[:n]
            hit = [beats_own_shuffles(encode(msg(plant), pool, a, rng), rng) for _ in range(trials)]
            out["power"][f"{L} letters x{k}"] = float(np.mean(hit))
    out["false_alarm"] = float(np.mean([beats_own_shuffles(encode(msg(), pool, a, rng), rng) for _ in range(trials)]))
    return out


def value(gold_oz, silver_oz, gold_lb=2921, silver_lb=5100):
    r = {}
    for name, oz in (("avoirdupois", 14.5833), ("troy", 12.0)):
        r[name] = round(gold_lb * oz * gold_oz + silver_lb * oz * silver_oz)
    return r


def family_power(trials=300, shuffles=1000):
    """B again at family-wise 0.01 over the two ciphers (0.005 each), for the ledger. Added after the real result was known; it moves no result."""
    rng, text, pool = np.random.default_rng(20261229), prose(), key_pool()
    d = json.loads((ROOT / "data/ciphers.json").read_text())
    tuned = json.loads((ROOT / "results/seller_claim.json").read_text())["B"]
    out = {}
    for name in ("b1", "b3"):
        c, n = d[name], len(d[name])
        out[name] = {"observed": lag_stat(c), "threshold": float(np.quantile(null_lags(c, 4000, rng), .995)), "power": {}}
        for L, k in ((None, 0), (60, 2), (60, 3), (100, 2), (100, 3), (150, 2), (150, 3)):
            hit = []
            for _ in range(trials):
                i = int(rng.integers(0, len(text) - n))
                t = text[i:i + n]
                if L:
                    p, rest, gap = t[:L], t[L:], (n - L * k) // k
                    t = ("".join(p + rest[j * gap:(j + 1) * gap] for j in range(k)) + rest[k * gap:])[:n]
                e = encode(t, pool, tuned[name]["tuned_exponent"], rng)
                hit.append(lag_stat(e) > np.quantile(null_lags(e, shuffles, rng), .995))
            out[name]["power"][f"{L} letters x{k}" if L else "nothing repeated"] = round(float(np.mean(hit)), 3)
    print(json.dumps(out, indent=1))


def main():
    rng = np.random.default_rng(SEED)
    d = json.loads((ROOT / "data/ciphers.json").read_text())
    text = prose()
    res = {"prose_letters": len(text), "A": {}, "B": {}}
    for k in ("b1", "b3"):
        res["A"][k] = placement(d[k], text, rng)
        res["B"][k] = repeats(d[k], text, rng)
    (ROOT / "results/seller_claim.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    family_power() if sys.argv[1:] == ["family"] else main()
