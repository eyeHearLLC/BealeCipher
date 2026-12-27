"""M5: sweep B1 (and B3) over DoI-derived extraction rules x second-layer ciphers.

Stage 1 (extraction): number n -> letter, using Beale's DoI numbering (doi_beale.json)
    first / last / 2nd / 3rd letter of word n; letter n of the DoI letter stream;
    word counted from the end; constant offsets n+k (k in -30..30, first-letter rule);
    numbers above the key length wrapped (mod) or dropped.
Stage 2 (second layer) applied to each intermediate text:
    identity; reversal; Caesar/affine (312 keys); Vigenere & Beaufort periods 1..25
    (per-column chi^2 key); monoalphabetic substitution (annealing); columnar transposition
    widths 2..8 (all column orders, read by rows or columns).
Score: mean quadgram log10-prob. The same pipeline on order-shuffled ciphers gives the null
for "best score after this much searching".

    .venv/bin/python -m beale.m5_doi_variants B1 [n_null]
"""
import itertools
import json
import sys
from pathlib import Path

import numpy as np
from numba import njit

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import homophonic as H  # noqa: E402
from beale import stats as S  # noqa: E402
from beale.ngram import NGram  # noqa: E402

NG = NGram.load()
P4 = NG.p4.astype(np.float64)
ENG = H.ENG

D = json.loads((ROOT / "data/derived/doi_beale.json").read_text())
WORDS = {e["n"]: e["word"] for e in D["words"]}
LETTER = {e["n"]: e["letter"] for e in D["words"]}  # includes 811->y, 1005->x conventions
NKEY = max(WORDS)
CLEAN = {n: "".join(ch for ch in w.lower() if ch.isalpha()) for n, w in WORDS.items()}
STREAM = "".join(CLEAN[n] for n in range(1, NKEY + 1))


def _w(n):
    return CLEAN.get(n, "")


def extractions(c):
    """yield (name, intermediate letter-index array with -1 for undefined)."""
    def arr(chars):
        return np.array([ord(ch) - 97 if ch and "a" <= ch <= "z" else -1 for ch in chars])

    yield "first", arr([LETTER.get(n, "") for n in c])
    yield "first_wrap", arr([LETTER.get((n - 1) % NKEY + 1, "") for n in c])
    yield "first_drop_big", arr([LETTER.get(n, "") for n in c if n <= NKEY])
    yield "last", arr([(_w(n)[-1:] or "") for n in c])
    yield "second", arr([(_w(n)[1:2] or "") for n in c])
    yield "third", arr([(_w(n)[2:3] or "") for n in c])
    yield "from_end", arr([LETTER.get(NKEY + 1 - n, "") if n <= NKEY else "" for n in c])
    yield "letter_stream", arr([STREAM[n - 1] if n <= len(STREAM) else "" for n in c])
    yield "letter_stream_wrap", arr([STREAM[(n - 1) % len(STREAM)] for n in c])
    for k in range(-30, 31):
        if k:
            yield f"first_offset{k:+d}", arr([LETTER.get(n + k, "") for n in c])


# ------------------------------------------------------------------ second layers
@njit(cache=True)
def _q(t, p4):
    s, m = 0.0, 0
    for i in range(len(t) - 3):
        a, b, c, d = t[i], t[i + 1], t[i + 2], t[i + 3]
        if a >= 0 and b >= 0 and c >= 0 and d >= 0:
            s += p4[((a * 26 + b) * 26 + c) * 26 + d]
            m += 1
    return s / m if m else -9.0


@njit(cache=True)
def _columnar_best(t, w, perms, p4):
    n = len(t)
    rows = (n + w - 1) // w
    best, bi, bmode = -99.0, -1, 0
    out = np.empty(n, np.int64)
    for pi in range(perms.shape[0]):
        perm = perms[pi]
        # mode 0: write by rows, read columns in perm order (standard columnar decryption inverse)
        # mode 1: text was read in columns of perm order -> rebuild rows
        for mode in range(2):
            m = 0
            if mode == 0:
                # standard columnar decryption: ciphertext = columns read in `perm` order;
                # columns c < n % w are one longer when the last row is incomplete
                full = n % w
                start = np.zeros(w, np.int64)
                acc = 0
                for j in range(w):
                    c = perm[j]
                    start[c] = acc
                    acc += rows if (full == 0 or c < full) else rows - 1
                for r in range(rows):
                    for c in range(w):
                        if r * w + c < n:
                            out[m] = t[start[c] + r]
                            m += 1
            else:
                for j in range(w):
                    for r in range(rows):
                        idx = r * w + perm[j]
                        if idx < n:
                            out[m] = t[idx]
                            m += 1
            s = _q(out[:m], p4)
            if s > best:
                best, bi, bmode = s, pi, mode
    return best, bi, bmode


PERMS = {w: np.array(list(itertools.permutations(range(w))), np.int64) for w in range(2, 9)}


def vigenere_best(t, maxp=25):
    best = (-99.0, None)
    tv = t[t >= 0]
    for p in range(1, maxp + 1):
        for kind in ("vig", "beau"):
            key = []
            for j in range(p):
                col = tv[j::p]
                if len(col) == 0:
                    key.append(0)
                    continue
                cnt = np.bincount(col, minlength=26)
                scores = []
                for s in range(26):
                    dec = (np.arange(26) - s) % 26 if kind == "vig" else (s - np.arange(26)) % 26
                    f = np.zeros(26)
                    np.add.at(f, dec, cnt)
                    scores.append((f * np.log(ENG)).sum())
                key.append(int(np.argmax(scores)))
            key = np.array(key)
            ks = key[np.arange(len(tv)) % p]
            dec = (tv - ks) % 26 if kind == "vig" else (ks - tv) % 26
            s = _q(dec.astype(np.int64), P4)
            if s > best[0]:
                best = (s, f"{kind} p={p}")
    return best


def affine_best(t):
    best = (-99.0, None)
    tv = t[t >= 0].astype(np.int64)
    for a in (1, 3, 5, 7, 9, 11, 15, 17, 19, 21, 23, 25):
        for b in range(26):
            s = _q(((a * tv + b) % 26).astype(np.int64), P4)
            if s > best[0]:
                best = (s, f"a={a} b={b}")
    return best


def mono_best(t, seed=0):
    tv = t[t >= 0]
    if len(set(tv.tolist())) < 2:
        return (-99.0, None)
    r = H.solve(tv.tolist(), restarts=3, iters=400_000, lam=1.0, beta=0.0, t0=0.03, seed=seed)
    return (NG.score(r["text"]), r["text"][:60])


def layers(t, seed=0):
    tv = t[t >= 0].astype(np.int64)
    res = {"identity": (_q(tv, P4), None), "reverse": (_q(tv[::-1].copy(), P4), None)}
    res["affine"] = affine_best(t)
    res["vigenere/beaufort"] = vigenere_best(t)
    res["mono_substitution"] = mono_best(t, seed)
    best = (-99.0, None)
    for w, perms in PERMS.items():
        s, pi, mode = _columnar_best(tv, w, perms, P4)
        if s > best[0]:
            best = (s, f"w={w} perm={perms[pi].tolist()} mode={mode}")
    res["columnar"] = best
    return res


def sweep(c, seed=0):
    out = {}
    for name, t in extractions(c):
        if (t >= 0).sum() < 50:
            continue
        out[name] = {k: (float(v[0]), v[1]) for k, v in layers(t, seed).items()}
    return out


def summarize(sw):
    """best score per layer over all extractions."""
    by = {}
    for ext, L in sw.items():
        for layer, (s, info) in L.items():
            if layer not in by or s > by[layer][0]:
                by[layer] = (s, ext, info)
    return by


def main(tgt, n_null=10):
    c = S.load_ciphers()[tgt]
    real = sweep(c)
    best_real = summarize(real)
    rng = np.random.default_rng(5)
    nulls = []
    for i in range(n_null):
        nulls.append({k: v[0] for k, v in summarize(sweep(list(rng.permutation(c)), seed=i)).items()})
        print(tgt, "null", i, {k: round(v, 3) for k, v in nulls[-1].items()}, flush=True)
    rep = {}
    for layer, (s, ext, info) in best_real.items():
        ns = np.array([nl[layer] for nl in nulls])
        rep[layer] = {"best_real": s, "extraction": ext, "detail": info,
                      "null_mean": float(ns.mean()), "null_sd": float(ns.std()), "null_max": float(ns.max()),
                      "z": float((s - ns.mean()) / (ns.std() + 1e-9))}
    english_ref = NG.score("".join(chr(97 + x) for x in np.random.default_rng(0).integers(0, 26, 10)))  # placeholder
    out = {"target": tgt, "per_layer": rep, "n_null": n_null,
           "reference": {"english_B2_plaintext": NG.score(__import__("beale.b2_plaintext", fromlist=["x"]).LETTERS)},
           "all_real": real}
    (ROOT / f"results/M5_{tgt}.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 10)
