"""M8.16 shared helpers: targets, DoI decodes, held-out English, a B2-like encoder, family-wise
thresholds and the acceptance rule's status bands. Used by beale/closures_m816.py and beale/m816_*.py.

Conventions (the work plan, fixed 2026-12-04): B1 part 1 = B1[:206], B1 part 2 = B1[206:] (314 numbers);
Beale's DoI numbering ends at 1312 (data/derived/doi_beale.json; his 811 -> y and 1005 -> x kept);
the plain running count (beale.doi.numbering("sequential")) has 1321 words; alpha = 0.01 family-wise.
"""
import json
import os
import re
import time
import zlib
from pathlib import Path

import numpy as np

os.environ.setdefault("NUMBA_NUM_THREADS", "2")

ROOT = Path(__file__).resolve().parent.parent
import sys  # noqa: E402

sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.doi import first_letter, numbering  # noqa: E402
from beale.m6_keysearch import P4  # noqa: E402
from beale.ngram import NGram, strip_gutenberg  # noqa: E402

SMOKE = os.environ.get("M816_SMOKE") == "1"   # tiny runs for code checks, written to .../smoke/
OUT = ROOT / "data/derived/closures_m816" / ("smoke" if SMOKE else "")
OUT.mkdir(parents=True, exist_ok=True)
RES_JSON = ROOT / "results/closures_m816.json"
RES_MD = ROOT / "results/closures_m816.md"
ALPHA = 0.01
NG = NGram.load()
P4 = np.asarray(P4, np.float64)
ENG1 = np.exp(NG.p1.astype(np.float64) * np.log(10))
ENG1 /= ENG1.sum()
LOG_ENG1 = np.log(ENG1)

C = S.load_ciphers()
TARGETS = {"B1": np.array(C["B1"], np.int64), "B1p1": np.array(C["B1"][:206], np.int64),
           "B1p2": np.array(C["B1"][206:], np.int64), "B2": np.array(C["B2"], np.int64),
           "B3": np.array(C["B3"], np.int64)}
TARGET_NAMES = {"B1": "B1 (520)", "B1p1": "B1 part 1 = B1[:206] (206)", "B1p2": "B1 part 2 = B1[206:] (314)",
                "B2": "B2 (763)", "B3": "B3 (618)"}

MAXV = 4096
_L, _ = S.load_doi()
LET = {"beale": np.full(MAXV + 1, -1, np.int64), "plain": np.full(MAXV + 1, -1, np.int64)}
for _n, _c in _L.items():
    LET["beale"][_n] = ord(_c) - 97
_seq = numbering("sequential")
for _n, _w in _seq.items():
    _c = first_letter(_w)
    if "a" <= _c <= "z":
        LET["plain"][_n] = ord(_c) - 97
NKEY = {"beale": 1312, "plain": len(_seq)}
NUMBERINGS = ("beale", "plain")


def seed_of(*parts):
    return zlib.crc32(":".join(str(p) for p in parts).encode())


def decode(c, nb="beale"):
    """DoI word-initial decode; numbers with no word (above the key length) are dropped (M5 rule)."""
    v = LET[nb][np.clip(np.asarray(c, np.int64), 0, MAXV)]
    return v[v >= 0]


def to_str(a, k=None):
    s = "".join(chr(97 + int(x)) if 0 <= x < 26 else "?" for x in a)
    return s if k is None else s[:k]


def quad(a):
    a = np.asarray(a, np.int64)
    a = a[(a >= 0) & (a < 26)]
    if len(a) < 4:
        return -9.0
    code = ((a[:-3] * 26 + a[1:-2]) * 26 + a[2:-1]) * 26 + a[3:]
    return float(P4[code].mean())


# ------------------------------------------------------------------ held-out English
_HELD = None


def heldout_words():
    """Word streams (lower-case letters only) of data/corpus/keys texts that are NOT in the n-gram
    training corpus (data/corpus/gutenberg) and are not the DoI or the documents tested in H110."""
    global _HELD
    if _HELD is None:
        train = {p.name for p in (ROOT / "data/corpus/gutenberg").glob("pg*.txt")}
        skip = train | {"pg1.txt", "pg2.txt", "pg5.txt", "pg16780.txt"}
        out = []
        for f in sorted((ROOT / "data/corpus/keys").glob("pg*.txt")):
            if f.name in skip:
                continue
            w = re.findall(r"[a-z]+", strip_gutenberg(f.read_text(errors="ignore")).lower())
            if len(w) >= 20_000:
                out.append(w[400:-400])
        _HELD = out
    return _HELD


def english_words(rng, n_letters):
    """A random held-out passage as a list of words with >= n_letters letters in total."""
    arrs = heldout_words()
    w = np.array([len(a) for a in arrs], float)
    a = arrs[rng.choice(len(arrs), p=w / w.sum())]
    s = int(rng.integers(0, len(a) - n_letters))
    out, tot = [], 0
    while tot < n_letters:
        out.append(a[s])
        tot += len(a[s])
        s += 1
    return out


def english(rng, n):
    """n held-out English letters (indices 0..25)."""
    s = "".join(english_words(rng, n))[:n]
    return np.frombuffer(s.encode(), np.uint8).astype(np.int64) - 97


# ------------------------------------------------------------------ B2-like DoI encoder
GAMMA, MU, ERR = 0.17, 2.0, 0.01   # as fitted to B2 in beale/doi_closure.py
_TAB = {}


def enc_table(nb="beale"):
    if nb not in _TAB:
        v = LET[nb]
        tab = {}
        for L in range(26):
            nums = np.nonzero(v[1:NKEY[nb] + 1] == L)[0] + 1
            if len(nums):
                w = np.exp(-GAMMA * np.arange(len(nums))) * np.where(nums % 10 == 0, MU, 1.0)
                tab[L] = (nums, w / w.sum())
        _TAB[nb] = tab
    return _TAB[nb]


def b2like(pt, rng, nb="beale", err=ERR):
    """Encode letters through the DoI the way B2 was encoded (early-word preference, round-number
    words x2, 1% of numbers off by one). Letters with no DoI word (z) take the nearest letter's."""
    tab = enc_table(nb)
    out = np.empty(len(pt), np.int64)
    prev = -1
    for i, L in enumerate(pt):
        e = tab.get(int(L))
        if e is None:
            e = tab[min(tab, key=lambda k: abs(k - int(L)))]
        x = int(rng.choice(e[0], p=e[1]))
        if x == prev and len(e[0]) > 1:
            x = int(rng.choice(e[0], p=e[1]))
        out[i] = prev = x
    m = rng.random(len(out)) < err
    out[m] = np.maximum(1, out[m] + rng.choice([-1, 1], int(m.sum())))
    return out


# ------------------------------------------------------------------ family-wise machinery
def standardise_fit(X, floor=1e-9):
    """Per-variant location / scale from null rows X (n_null x n_var); nan-safe. `floor` bounds the sd
    from below (discrete statistics can be constant over a half of the shuffles)."""
    mu = np.nanmean(X, 0)
    sd = np.nanstd(X, 0)
    sd = np.where(sd > floor, sd, floor)
    return mu, sd


def family_null(X, seed=0, floor=1e-9):
    """Cross-fitted family maxima: the null rows are split in halves; each half is standardized with
    the other half's mean / sd, and T = max over variants. Returns (T_null, mu, sd) where mu, sd come
    from all rows (used for the real cipher and the controls)."""
    X = np.asarray(X, float)
    rng = np.random.default_rng(seed)
    idx = rng.permutation(len(X))
    a, b = idx[: len(X) // 2], idx[len(X) // 2:]
    T = np.empty(len(X))
    for p, q in ((a, b), (b, a)):
        mu, sd = standardise_fit(X[q], floor)
        T[p] = np.nanmax((X[p] - mu) / sd, 1)
    mu, sd = standardise_fit(X, floor)
    return T, mu, sd


def fam_T(x, mu, sd):
    z = (np.asarray(x, float) - mu) / sd
    j = int(np.nanargmax(z))
    return float(z[j]), j


def threshold(Tn, alpha=ALPHA):
    return float(np.quantile(Tn, 1 - alpha))


def band(power):
    if power is None or not np.isfinite(power):
        return "n/a"
    return "closed" if power >= 0.8 else ("evidence against" if power >= 0.5 else "too weak")


def emp_p(Tn, t):
    Tn = np.asarray(Tn)
    return float((np.sum(Tn >= t) + 1) / (len(Tn) + 1))


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def save(name, obj):
    f = OUT / f"{name}.json"
    f.write_text(json.dumps(obj, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
    return f


def load(name):
    f = OUT / f"{name}.json"
    return json.loads(f.read_text()) if f.exists() else None
