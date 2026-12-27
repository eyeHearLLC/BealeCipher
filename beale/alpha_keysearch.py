"""Search for the key text of a *fabricated* cipher: under the right key, a sequence built by
walking the alphabet through a word table decodes into alphabetical runs (as B1 part 1 does
under the DoI) instead of English.

Score per start s: fraction of consecutive decoded letter pairs whose difference is 0 or +1
('alphabet-step rate'). z over all starts as in m6_keysearch.

    .venv/bin/python -m beale.alpha_keysearch calibrate
    .venv/bin/python -m beale.alpha_keysearch search
"""
import json
import sys
from pathlib import Path

import numpy as np
from numba import njit, prange

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.m6_keysearch import load_texts, word_initials  # noqa: E402
from beale.ngram import strip_gutenberg  # noqa: E402


@njit(parallel=True, cache=True)
def slide_alpha(W, c):
    n = len(c)
    maxc = 0
    for x in c:
        if x > maxc:
            maxc = x
    N = len(W) - maxc + 1
    out = np.full(max(N, 1), -1.0)
    if N <= 0:
        return out
    for s in prange(N):
        k = 0
        for i in range(n - 1):
            d = W[s + c[i + 1] - 1] - W[s + c[i] - 1]
            if d == 0 or d == 1:
                k += 1
        out[s] = k / (n - 1)
    return out


def nonprose_mask(W, win=100, ioc_max=0.20, step_max=0.40):
    """True where the surrounding `win` words don't look like running prose: word initials too
    concentrated (tables of contents, verse refrains) or adjacent words too often same/next
    letter (alphabetized glossaries, indexes). Prose: IoC ~0.07, adjacent same/next ~0.12."""
    n = len(W)
    if n < win:
        return np.zeros(n, bool)
    oh = np.zeros((n, 26))
    oh[np.arange(n), W] = 1
    cs = np.vstack([np.zeros(26), np.cumsum(oh, 0)])
    half = win // 2
    lo = np.clip(np.arange(n) - half, 0, n - win)
    counts = cs[lo + win] - cs[lo]
    ioc = (counts * (counts - 1)).sum(1) / (win * (win - 1))
    d = np.diff(W)
    adj = np.concatenate([((d == 0) | (d == 1)).astype(float), [0.0]])
    ca = np.concatenate([[0.0], np.cumsum(adj)])
    step = (ca[lo + win - 1] - ca[lo]) / (win - 1)
    return (ioc > ioc_max) | (step > step_max)


@njit(parallel=True, cache=True)
def _bad_fraction(bad, c):
    n = len(c)
    maxc = 0
    for x in c:
        if x > maxc:
            maxc = x
    N = len(bad) - maxc + 1
    out = np.zeros(max(N, 1))
    for s in prange(max(N, 0)):
        k = 0
        for i in range(n):
            if bad[s + c[i] - 1]:
                k += 1
        out[s] = k / n
    return out


def scan(W, c, max_bad=0.05, n_shuffle=8, seed=0):
    """Alphabet-step 'excess': rate for the cipher's true order minus the mean rate of
    `n_shuffle` shuffled orders at the same start (cancels regions whose letters are merely
    concentrated, e.g. lists of titles), restricted to prose-like windows. z over starts."""
    c = np.asarray(c, np.int64)
    sc = slide_alpha(W, c)
    if len(sc) < 2:
        return None
    rng = np.random.default_rng(seed)
    base = np.mean([slide_alpha(W, rng.permutation(c)) for _ in range(n_shuffle)], axis=0)
    ex = sc - base
    ok = _bad_fraction(nonprose_mask(W), c) <= max_bad
    if ok.sum() < 100:
        return None
    v = np.where(ok, ex, -9.0)
    b = int(np.argmax(v))
    m, sd = ex[ok].mean(), ex[ok].std()
    return {"best_rate": float(sc[b]), "best_excess": float(ex[b]), "start": b + 1,
            "z": float((ex[b] - m) / (sd + 1e-12)), "n_starts": int(ok.sum()), "excluded_starts": int((~ok).sum())}


alpha_scan = scan  # public name for other modules


def targets():
    C = S.load_ciphers()
    b1 = C["B1"]
    return {"B3": C["B3"], "B1_part2": b1[206:], "B1_part1": b1[:206], "B1": b1}


def calibrate():
    d = json.loads((ROOT / "data/derived/doi_beale.json").read_text())
    doi = np.array([ord(e["word"][0].lower()) - 97 for e in d["words"]])
    host = word_initials(strip_gutenberg((ROOT / "data/corpus/gutenberg/pg1404.txt").read_text(errors="ignore")))
    W = np.concatenate([host[:50_000], doi, host[50_000:]])
    res = {}
    for name, c in targets().items():
        c = [x for x in c if x <= len(doi)]
        r = scan(W, c)
        r["true_start"] = 50_001
        res[name] = r
        print(name, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
    (ROOT / "results/alpha_keysearch_calibration.json").write_text(json.dumps(res, indent=1))


def search():
    rows = []
    T = targets()
    for name, txt in load_texts():
        W = word_initials(txt)
        row = {"text": name, "words": int(len(W))}
        for t, c in T.items():
            row[t] = scan(W, c)
        rows.append(row)
        print(name, {t: (round(row[t]["z"], 2), round(row[t]["best_excess"], 3), row[t]["start"]) if row[t] else None
                     for t in T}, flush=True)
    (ROOT / "results/alpha_keysearch.json").write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    {"calibrate": calibrate, "search": search}[sys.argv[1]]()
