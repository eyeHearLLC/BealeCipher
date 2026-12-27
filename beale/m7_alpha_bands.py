"""M7c item: the ALPHABETICAL-KEY ("dictionary") test.

If the key were a dictionary, a word list or any alphabetically ordered text, the letter for number n
(the initial of key word n) can only rise with n: each letter owns one band of numbers. Then the
cipher is solved by choosing 25 cut points c_1 <= ... <= c_25 (letter = number of cuts <= n). This
tests every alphabetical key (any dictionary edition, any index) at once, without the book.

Search: simulated annealing over the cut points, objective = mean quadgram log10-prob of the decode
minus lam * L1(decoded letter frequencies, English initial-free letter frequencies) (as in M4, to stop
degenerate all-'e' solutions). Null: the same search on order-shuffled copies of the cipher (same
numbers, so the same bands are available). Positive control: English plaintext encoded with an
alphabetical key (sorted word list; random homophone among key words with the needed initial).

    .venv/bin/python -m beale.m7_alpha_bands  -> results/M7_alpha_bands.json
"""
import glob
import json
import re
import sys
from pathlib import Path

import numpy as np
from numba import njit

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.m6_keysearch import P4  # noqa: E402
from beale.ngram import strip_gutenberg  # noqa: E402

OUT = ROOT / "results/M7_alpha_bands.json"
ENG = np.array([8.2, 1.5, 2.8, 4.3, 12.7, 2.2, 2.0, 6.1, 7.0, 0.15, 0.77, 4.0, 2.4, 6.7, 7.5, 1.9, 0.095, 6.0,
                6.3, 9.1, 2.8, 0.98, 2.4, 0.15, 2.0, 0.074]) / 100


@njit(cache=True)
def _decode(c, cuts):
    out = np.empty(len(c), np.int64)
    for i in range(len(c)):
        k = 0
        while k < 25 and cuts[k] <= c[i]:
            k += 1
        out[i] = k
    return out


@njit(cache=True)
def _score(dec, p4, eng, lam):
    n = len(dec)
    s = 0.0
    for i in range(n - 3):
        s += p4[((dec[i] * 26 + dec[i + 1]) * 26 + dec[i + 2]) * 26 + dec[i + 3]]
    s /= max(1, n - 3)
    f = np.zeros(26)
    for x in dec:
        f[x] += 1.0
    l1 = 0.0
    for k in range(26):
        l1 += abs(f[k] / n - eng[k])
    return s - lam * l1


@njit(cache=True)
def _anneal(c, p4, eng, lam, iters, t0, seed, maxv):
    np.random.seed(seed)
    cuts = np.sort(np.random.randint(1, maxv + 2, 25)).astype(np.int64)
    cur = _score(_decode(c, cuts), p4, eng, lam)
    best, bcuts = cur, cuts.copy()
    for it in range(iters):
        t = t0 * (1.0 - it / iters) + 1e-4
        k = np.random.randint(0, 25)
        old = cuts[k]
        step = np.random.randint(1, 60) * (1 if np.random.random() < 0.5 else -1)
        lo = cuts[k - 1] if k > 0 else 1
        hi = cuts[k + 1] if k < 24 else maxv + 1
        nv = min(max(old + step, lo), hi)
        if nv == old:
            continue
        cuts[k] = nv
        sc = _score(_decode(c, cuts), p4, eng, lam)
        if sc >= cur or np.random.random() < np.exp((sc - cur) / t):
            cur = sc
            if sc > best:
                best, bcuts = sc, cuts.copy()
        else:
            cuts[k] = old
    return best, bcuts


def solve(c, lam=1.0, restarts=8, iters=150_000, t0=0.05, seed=0):
    c = np.asarray(c, np.int64)
    best, bc = -1e9, None
    for r in range(restarts):
        s, cuts = _anneal(c, P4, ENG, lam, iters, t0, seed * 100 + r, int(c.max()))
        if s > best:
            best, bc = s, cuts
    dec = _decode(c, bc)
    return float(best), bc, "".join(chr(97 + int(x)) for x in dec)


def alpha_key(n_words, rng):
    files = sorted(glob.glob(str(ROOT / "data/corpus/gutenberg/*.txt")))
    words = set()
    for f in files[:10]:
        words.update(w.lower() for w in re.findall(r"[A-Za-z]{2,}", strip_gutenberg(open(f, errors="ignore").read())))
    words = sorted(words)
    idx = np.sort(rng.choice(len(words), n_words, replace=False))
    return np.array([ord(words[i][0]) - 97 for i in idx], np.int64)


def english(n, rng):
    f = sorted(glob.glob(str(ROOT / "data/corpus/keys/*.txt")))[int(rng.integers(0, 20))]
    t = re.sub(r"[^a-z]", "", strip_gutenberg(open(f, errors="ignore").read()).lower())
    s = int(rng.integers(0, len(t) - n))
    return np.frombuffer(t[s:s + n].encode(), np.uint8).astype(np.int64) - 97


def encode(plain, key, rng):
    pos = {L: np.flatnonzero(key == L) + 1 for L in range(26)}
    return np.array([rng.choice(pos[L]) if len(pos[L]) else rng.integers(1, len(key) + 1) for L in plain], np.int64)


def main(n_shuffle=20, n_ctrl=12):
    rng = np.random.default_rng(0)
    C = S.load_ciphers()
    targets = {"B3": C["B3"], "B1": C["B1"], "B1_part2": C["B1"][206:], "B2 (negative control)": C["B2"]}
    res = {"controls": {}, "real": {}}
    for name, n, span in (("B3-like", 618, 975), ("B1-like", 520, 2906), ("B1p2-like", 314, 2906)):
        rows = []
        for i in range(n_ctrl):
            key = alpha_key(span, rng)
            pt = english(n, rng)
            c = encode(pt, key, rng)
            s, cuts, dec = solve(c, seed=i)
            acc = float(np.mean(np.frombuffer(dec.encode(), np.uint8) - 97 == pt))
            sh = [solve(rng.permutation(c), seed=1000 + i * 10 + j, restarts=4)[0] for j in range(4)]
            rows.append({"acc": acc, "score": s, "shuffled_mean": float(np.mean(sh)), "lift": s - float(np.mean(sh))})
            print(f"control {name} {i}: acc {acc:.2f} score {s:.3f} shuffled {np.mean(sh):.3f}", flush=True)
        res["controls"][name] = {"rows": rows, "acc_mean": float(np.mean([r["acc"] for r in rows])),
                                 "lift_mean": float(np.mean([r["lift"] for r in rows])),
                                 "lift_min": float(np.min([r["lift"] for r in rows]))}
    for name, c in targets.items():
        s, cuts, dec = solve(c, seed=7)
        sh = np.array([solve(rng.permutation(np.asarray(c)), seed=2000 + j, restarts=4)[0] for j in range(n_shuffle)])
        res["real"][name] = {"score": s, "shuffled_mean": float(sh.mean()), "shuffled_sd": float(sh.std()),
                             "z": float((s - sh.mean()) / (sh.std() + 1e-12)), "lift": float(s - sh.mean()),
                             "cuts": [int(x) for x in cuts], "decode": dec[:200]}
        print(f"REAL {name}: score {s:.3f} vs shuffled {sh.mean():.3f}±{sh.std():.3f} z {res['real'][name]['z']:+.2f} | {dec[:80]}", flush=True)
    OUT.write_text(json.dumps(res, indent=1))
    print(f"-> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
