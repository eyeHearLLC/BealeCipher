"""Simple fixed number->symbol rules followed by a substitution (B1, B3; B2 as negative control).

Each rule turns the cipher numbers into a short symbol sequence (n mod m, last digit, floor(n/k),
digit-stream regrouping, ...).  The symbols are then solved as a substitution cipher:
  * <= 26 distinct symbols  -> strict one-to-one (monoalphabetic) annealer, objective = mean
                               quadgram log10 P;
  * >  26 distinct symbols  -> homophonic annealer (several symbols per letter), objective = mean
                               quadgram - LAM * L1(letter freq - English)  (no book-cipher prior);
  * affine rules            -> exhaustive over every key;
  * reversed digits -> DoI  -> zero-parameter lookup.

Statistics, per (rule, cipher):
  * null  = the same rule + solver on NSHUF order-shuffled copies of the cipher;
            z = (real - mean null) / sd null;
  * multiple-testing correction = max-z over all rules, compared with the same max over rules
            computed on each shuffle (leave-one-out z);  T95 = 95th pct of that null max;
  * power = positive controls: held-out English (data/corpus/keys, never seen by the n-gram model)
            of the length the rule yields on that cipher, encoded through the rule (a random
            number that maps to the needed symbol, symbol alphabet = the one the real cipher shows
            under that rule), solved the same way, z'd against shuffles of the controls themselves;
            power = share of controls with z > T95.
  * profile test (mono rules only, order-free): a one-to-one substitution preserves the sorted
            symbol-frequency profile, so the real profile is compared with English's.

Run:
  NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.number_maps             # all: workers + aggregate
  .venv/bin/python -m beale.number_maps calibrate                        # solver settings (controls only)
  .venv/bin/python -m beale.number_maps worker <i> <W>                   # one shard of the jobs
  .venv/bin/python -m beale.number_maps aggregate                        # -> results/number_maps.{json,md}

The rule list (RULES) was fixed in this file before any real-cipher result was computed.
"""
import json
import math
import os
import re
import subprocess
import sys
import time
import zlib
from pathlib import Path

import numpy as np
from numba import njit

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.ngram import NGram, strip_gutenberg, to_idx  # noqa: E402

OUTDIR = Path(os.environ.get("NM_OUTDIR", ROOT / "data/derived/number_maps"))
RES_JSON = ROOT / "results/number_maps.json"
RES_MD = ROOT / "results/number_maps.md"

_NG = NGram.load()
P4 = _NG.p4.astype(np.float64)
ENG = np.exp(_NG.p1.astype(np.float64) * np.log(10))
ENG /= ENG.sum()
ENG_ORDER = np.argsort(-ENG)  # letters, most frequent first

# --------------------------------------------------------------------------- experiment size
NSHUF = int(os.environ.get("NM_NSHUF", 24))   # order-shuffled copies of each real cipher
NCTRL = int(os.environ.get("NM_NCTRL", 10))   # positive controls per (rule, cipher)
NCSHUF = 2      # shuffles per control (control's own null)
LAM = 1.0       # homophonic frequency penalty (as in beale/homophonic.py)
TARGETS = ["B3", "B1", "B1p2", "B2"]
CTRL_TARGETS = ["B3", "B1", "B1p2"]          # B2 is the negative control: null only


def load_targets():
    C = S.load_ciphers()
    return {"B3": list(C["B3"]), "B1": list(C["B1"]), "B1p2": list(C["B1"][206:]), "B2": list(C["B2"])}


# =========================================================================== solvers
@njit(cache=True)
def _qsum(text, n, p4):
    s = 0.0
    for i in range(n - 3):
        s += p4[((text[i] * 26 + text[i + 1]) * 26 + text[i + 2]) * 26 + text[i + 3]]
    return s


@njit(cache=True)
def _mono(sym, n, k, occ_ptr, occ, p4, iters, t0, seed, init_map):
    """One-to-one substitution: k <= 26 symbols -> k distinct letters. Moves: reassign a symbol to
    another letter, swapping with the symbol that holds it (if any)."""
    np.random.seed(seed)
    mp = init_map.copy()
    inv = np.full(26, -1, np.int64)
    for s in range(k):
        inv[mp[s]] = s
    text = np.empty(n, np.int64)
    for i in range(n):
        text[i] = mp[sym[i]]
    nq = n - 3
    qsum = _qsum(text, n, p4)
    cur = qsum / nq
    best = cur
    best_map = mp.copy()
    stamp = np.zeros(n, np.int64)
    tick = 0
    starts = np.empty(n, np.int64)
    for it in range(iters):
        T = t0 * (1.0 - it / iters) + 1e-6
        s = np.random.randint(k)
        L = np.random.randint(26)
        old = mp[s]
        if L == old:
            continue
        t = inv[L]
        tick += 1
        m = 0
        for j in range(occ_ptr[s], occ_ptr[s + 1]):
            p = occ[j]
            for st in range(p - 3, p + 1):
                if st >= 0 and st < nq and stamp[st] != tick:
                    stamp[st] = tick
                    starts[m] = st
                    m += 1
        if t >= 0:
            for j in range(occ_ptr[t], occ_ptr[t + 1]):
                p = occ[j]
                for st in range(p - 3, p + 1):
                    if st >= 0 and st < nq and stamp[st] != tick:
                        stamp[st] = tick
                        starts[m] = st
                        m += 1
        d_old = 0.0
        for a in range(m):
            st = starts[a]
            d_old += p4[((text[st] * 26 + text[st + 1]) * 26 + text[st + 2]) * 26 + text[st + 3]]
        for j in range(occ_ptr[s], occ_ptr[s + 1]):
            text[occ[j]] = L
        if t >= 0:
            for j in range(occ_ptr[t], occ_ptr[t + 1]):
                text[occ[j]] = old
        d_new = 0.0
        for a in range(m):
            st = starts[a]
            d_new += p4[((text[st] * 26 + text[st + 1]) * 26 + text[st + 2]) * 26 + text[st + 3]]
        q_new = qsum - d_old + d_new
        cand = q_new / nq
        if cand >= cur or np.random.random() < np.exp((cand - cur) / T):
            mp[s] = L
            inv[L] = s
            if t >= 0:
                mp[t] = old
                inv[old] = t
            else:
                inv[old] = -1
            qsum = q_new
            cur = cand
            if cur > best:
                best = cur
                best_map[:] = mp
        else:
            for j in range(occ_ptr[s], occ_ptr[s + 1]):
                text[occ[j]] = old
            if t >= 0:
                for j in range(occ_ptr[t], occ_ptr[t + 1]):
                    text[occ[j]] = L
    return best, best_map


@njit(cache=True)
def _homo(sym, n, k, occ_ptr, occ, p4, eng, lam, iters, t0, seed, init_map):
    """Homophonic substitution (several symbols per letter); objective = mean quadgram
    - lam * sum_L |f_L - e_L|.  Same move set as beale/homophonic.py, without the prior."""
    np.random.seed(seed)
    mp = init_map.copy()
    text = np.empty(n, np.int64)
    for i in range(n):
        text[i] = mp[sym[i]]
    cnt = np.zeros(26)
    for i in range(n):
        cnt[text[i]] += 1
    nq = n - 3
    qsum = _qsum(text, n, p4)
    pen = 0.0
    for L in range(26):
        pen += abs(cnt[L] / n - eng[L])
    cur = qsum / nq - lam * pen
    best = cur
    best_map = mp.copy()
    stamp = np.zeros(n, np.int64)
    tick = 0
    starts = np.empty(n, np.int64)
    for it in range(iters):
        T = t0 * (1.0 - it / iters) + 1e-6
        s = np.random.randint(k)
        old = mp[s]
        new = np.random.randint(26)
        if new == old:
            continue
        tick += 1
        m = 0
        for j in range(occ_ptr[s], occ_ptr[s + 1]):
            p = occ[j]
            for st in range(p - 3, p + 1):
                if st >= 0 and st < nq and stamp[st] != tick:
                    stamp[st] = tick
                    starts[m] = st
                    m += 1
        d_old = 0.0
        for a in range(m):
            st = starts[a]
            d_old += p4[((text[st] * 26 + text[st + 1]) * 26 + text[st + 2]) * 26 + text[st + 3]]
        c = occ_ptr[s + 1] - occ_ptr[s]
        for j in range(occ_ptr[s], occ_ptr[s + 1]):
            text[occ[j]] = new
        d_new = 0.0
        for a in range(m):
            st = starts[a]
            d_new += p4[((text[st] * 26 + text[st + 1]) * 26 + text[st + 2]) * 26 + text[st + 3]]
        pen_new = pen - abs(cnt[old] / n - eng[old]) - abs(cnt[new] / n - eng[new])
        pen_new += abs((cnt[old] - c) / n - eng[old]) + abs((cnt[new] + c) / n - eng[new])
        q_new = qsum - d_old + d_new
        cand = q_new / nq - lam * pen_new
        if cand >= cur or np.random.random() < np.exp((cand - cur) / T):
            mp[s] = new
            cnt[old] -= c
            cnt[new] += c
            qsum, pen, cur = q_new, pen_new, cand
            if cur > best:
                best = cur
                best_map[:] = mp
        else:
            for j in range(occ_ptr[s], occ_ptr[s + 1]):
                text[occ[j]] = old
    return best, best_map


# solver settings (fixed by `calibrate`, which uses positive controls and shuffles only)
# Calibration (controls only): mono search saturates at 3 x 30k moves; homophonic needs ~20k moves
# per symbol and t0 = 0.02 to reach the true optimum for k ~ 30-130 (6k/symbol, t0 = 0.04 often did not).
MONO = dict(restarts=4, iters=40_000, t0=0.05)
HOMO = dict(restarts=4, iters_per_sym=20_000, min_iters=400_000, max_iters=3_000_000, t0=0.02)
# Cheaper homophonic setting for small alphabets. Checked on mod33 controls (B3, B1 part 2): identical
# recovery and control/shuffle scores to HOMO at ~1/5 of the cost. On last2 (k ~ 90) it lost recovery,
# so it is used only when the real cipher shows <= HOMO_SMALL_MAXK symbols under the rule. Within a
# rule the same setting is used for the real cipher, its shuffles and the controls (a weaker search on
# the shuffles alone would bias z upward).
HOMO_SMALL = dict(restarts=2, iters_per_sym=10_000, min_iters=200_000, max_iters=1_500_000, t0=0.02)
HOMO_SMALL_MAXK = 60


def _prepare(seq):
    vals, sym = np.unique(np.asarray(seq, dtype=np.int64), return_inverse=True)
    k = len(vals)
    occ = np.argsort(sym, kind="stable").astype(np.int64)
    occ_ptr = np.zeros(k + 1, np.int64)
    np.cumsum(np.bincount(sym, minlength=k), out=occ_ptr[1:])
    return vals, sym.astype(np.int64), k, occ_ptr, occ


def solve(seq, mode, seed=0, mono=None, homo=None):
    """Best substitution decryption of an integer symbol sequence. Returns dict(score, quad, text)."""
    mono = mono or MONO
    homo = homo or HOMO
    vals, sym, k, occ_ptr, occ = _prepare(seq)
    n = len(sym)
    if n < 8:
        return {"score": float("nan"), "quad": float("nan"), "text": "", "k": int(k), "n": int(n)}
    rng = np.random.default_rng(seed)
    best = (-1e9, None)
    if mode == "mono":
        assert k <= 26, k
        counts = np.bincount(sym, minlength=k)
        for r in range(mono["restarts"]):
            if r == 0:  # frequency-rank start
                init = np.empty(k, np.int64)
                init[np.argsort(-counts, kind="stable")] = ENG_ORDER[:k]
            else:
                init = rng.permutation(26)[:k].astype(np.int64)
            sc, mp = _mono(sym, n, k, occ_ptr, occ, P4, mono["iters"], mono["t0"],
                           int(rng.integers(1 << 30)), init)
            if sc > best[0]:
                best = (sc, mp)
    else:
        iters = int(min(homo["max_iters"], max(homo["min_iters"], homo["iters_per_sym"] * k)))
        for r in range(homo["restarts"]):
            init = rng.choice(26, size=k, p=ENG).astype(np.int64)
            sc, mp = _homo(sym, n, k, occ_ptr, occ, P4, ENG, LAM, iters, homo["t0"],
                           int(rng.integers(1 << 30)), init)
            if sc > best[0]:
                best = (sc, mp)
    mp = best[1]
    text = mp[sym]
    quad = _qsum(text, n, P4) / (n - 3)
    if mode == "mono":
        score = quad
    else:
        f = np.bincount(text, minlength=26) / n
        score = quad - LAM * float(np.abs(f - ENG).sum())
    return {"score": float(score), "quad": float(quad), "text": "".join(chr(97 + x) for x in text),
            "k": int(k), "n": int(n), "map": {int(v): chr(97 + int(mp[i])) for i, v in enumerate(vals)}}


def quad_arr(a):
    a = np.asarray(a, dtype=np.int64)
    return float(_qsum(a, len(a), P4) / (len(a) - 3)) if len(a) >= 8 else float("nan")


# =========================================================================== rules
ALPH24 = "abcdefghiklmnopqrstuwxyz"   # 18th-c. 24-letter alphabet: I=J, U=V
ALPH25 = "abcdefghiklmnopqrstuvwxyz"  # J omitted (I=J)
_DOI, _ = S.load_doi()


def _rev(n):
    return int(str(n)[::-1])


def _dsum(n):
    return sum(int(d) for d in str(n))


def _digits(c):
    return "".join(str(int(x)) for x in c)


class Rule:
    """kind: 'sub' (symbols -> substitution solver), 'affine' (exhaustive keys), 'doi' (zero-param).
    pos_fn: n -> symbol or None (dropped), for position-independent rules."""

    def __init__(self, name, family, desc, kind="sub", pos_fn=None, seq_fn=None, stream=None,
                 affine=None):
        self.name, self.family, self.desc, self.kind = name, family, desc, kind
        self.pos_fn, self.seq_fn, self.stream, self.affine = pos_fn, seq_fn, stream, affine

    def apply(self, c):
        c = [int(x) for x in c]
        if self.stream is not None:
            g, o = self.stream
            s = _digits(c)[o:]
            return np.array([int(s[i * g:(i + 1) * g]) for i in range(len(s) // g)], dtype=np.int64)
        if self.seq_fn is not None:
            return np.asarray(self.seq_fn(c), dtype=np.int64)
        out = [self.pos_fn(n) for n in c]
        return np.array([x for x in out if x is not None], dtype=np.int64)


def _mk_rules():
    R = []
    # 1. n mod m, then substitution
    for m in list(range(20, 41)) + [52]:
        R.append(Rule(f"mod{m}", "1 n mod m", f"n mod {m}", pos_fn=lambda n, m=m: n % m))
    # 2. Caesar / affine on n mod 26 (and the 25- and 24-letter alphabets), exhaustive over keys
    for m, al in ((26, "abcdefghijklmnopqrstuvwxyz"), (25, ALPH25), (24, ALPH24)):
        R.append(Rule(f"affine{m}", "2 affine", f"letter = alph{m}[(a*(n mod {m}) + b) mod {m}], all keys",
                      kind="affine", pos_fn=lambda n, m=m: n % m, affine=(m, al)))
    # 3. digits
    R.append(Rule("last1", "3 digits", "last digit (n mod 10)", pos_fn=lambda n: n % 10))
    R.append(Rule("last2", "3 digits", "last two digits (n mod 100)", pos_fn=lambda n: n % 100))
    R.append(Rule("dsum", "3 digits", "digit sum", pos_fn=_dsum))
    R.append(Rule("droot", "3 digits", "digital root", pos_fn=lambda n: 1 + (n - 1) % 9))
    R.append(Rule("firstlast", "3 digits", "(first digit, last digit) pair",
                  pos_fn=lambda n: int(str(n)[0]) * 10 + n % 10))

    # 4. Polybius coordinates on two-digit numbers whose digits fit
    def poly(n, g):
        if 10 <= n <= 99 and 1 <= n // 10 <= g and 1 <= n % 10 <= g:
            return (n // 10 - 1) * g + (n % 10 - 1)
        return None
    R.append(Rule("poly5", "4 Polybius", "two-digit n as (row, col) in 5x5, digits 1-5 (others dropped)",
                  pos_fn=lambda n: poly(n, 5)))
    R.append(Rule("poly6", "4 Polybius", "two-digit n as (row, col) in 6x6, digits 1-6 (others dropped)",
                  pos_fn=lambda n: poly(n, 6)))
    # 5. digit stream regrouped (pairs at offset 2 == offset 0 minus one pair: omitted)
    for g, offs in ((2, (0, 1)), (3, (0, 1, 2))):
        for o in offs:
            R.append(Rule(f"stream{g}o{o}", "5 digit stream",
                          f"all digits concatenated, regrouped in {'pairs' if g == 2 else 'triples'} from offset {o}",
                          stream=(g, o)))
    # 6. digits reversed.  Reversal + general substitution is the M4 model (reversal is ~injective);
    #    the low-dimensional version is reversal + the known key (DoI, first letters).
    R.append(Rule("rev_doi", "6 reversed digits", "digits reversed, then DoI word initial (zero parameters)",
                  kind="doi", pos_fn=lambda n: (ord(_DOI[_rev(n)]) - 97) if _rev(n) in _DOI else None))
    # 7. floor(n / k)
    for k in range(2, 11):
        R.append(Rule(f"div{k}", "7 floor(n/k)", f"floor(n / {k})", pos_fn=lambda n, k=k: n // k))
    # 8. other natural amateur rules
    R.append(Rule("diff26", "8 other", "(n_i - n_{i-1}) mod 26 (letters as increments)",
                  seq_fn=lambda c: [(b - a) % 26 for a, b in zip(c, c[1:])]))
    R.append(Rule("progminus26", "8 other", "(n_i - i) mod 26 (progressive shift)",
                  seq_fn=lambda c: [(x - i) % 26 for i, x in enumerate(c)]))
    R.append(Rule("progplus26", "8 other", "(n_i + i) mod 26 (progressive shift)",
                  seq_fn=lambda c: [(x + i) % 26 for i, x in enumerate(c)]))
    return R


RULES = _mk_rules()
RULE = {r.name: r for r in RULES}


# =========================================================================== affine / doi scorers
def _units(m):
    return [a for a in range(1, m) if math.gcd(a, m) == 1]


def affine_best(res, m, al):
    res = np.asarray(res, dtype=np.int64)
    if len(res) < 8:
        return {"score": float("nan"), "text": ""}
    lut = np.array([ord(ch) - 97 for ch in al], dtype=np.int64)
    best = (-1e9, None)
    for a in _units(m):
        for b in range(m):
            t = lut[(a * res + b) % m]
            s = float(_qsum(t, len(t), P4) / (len(t) - 3))
            if s > best[0]:
                best = (s, (a, b), t)
    t = best[2]
    return {"score": best[0], "quad": best[0], "key": best[1], "text": "".join(chr(97 + x) for x in t),
            "k": int(len(set(res.tolist()))), "n": int(len(res))}


def score_rule(rule, c, mode, seed, homo=None):
    seq = rule.apply(c)
    if rule.kind == "sub":
        return solve(seq, mode, seed=seed, homo=homo)
    if rule.kind == "affine":
        m, al = rule.affine
        return affine_best(seq, m, al)
    # doi: zero-parameter
    return {"score": quad_arr(seq), "quad": quad_arr(seq), "text": "".join(chr(97 + x) for x in seq),
            "k": 26, "n": int(len(seq))}


# =========================================================================== positive controls
_HELD = None


def heldout():
    """Letter streams from data/corpus/keys texts that are NOT in the n-gram training corpus."""
    global _HELD
    if _HELD is None:
        train = {p.name for p in (ROOT / "data/corpus/gutenberg").glob("pg*.txt")}
        arrs = []
        for f in sorted((ROOT / "data/corpus/keys").glob("pg*.txt")):
            if f.name in train:
                continue
            a = to_idx(strip_gutenberg(f.read_text(errors="ignore")))
            if len(a) >= 20_000:
                arrs.append(a[2000:-2000])  # skip front/back matter
        _HELD = arrs
    return _HELD


def sample_plain(L, rng):
    arrs = heldout()
    w = np.array([len(a) for a in arrs], float)
    a = arrs[rng.choice(len(arrs), p=w / w.sum())]
    s = int(rng.integers(0, len(a) - L))
    return a[s:s + L].copy()


def make_key(symbols, mode, rng):
    """Plaintext letter -> list of cipher symbols, over the symbol alphabet the real cipher shows.
    mono, k < 26: the 26-k rarest letters are merged into randomly chosen kept letters.
    homo, k > 26: every letter gets one symbol, the rest go to letters in proportion to frequency.
    Returns (key, rep): rep[L] = the letter a perfect decryption shows for plaintext letter L."""
    symbols = list(symbols)
    k = len(symbols)
    perm = [symbols[i] for i in rng.permutation(k)]
    key = {L: [] for L in range(26)}
    rep = np.arange(26)
    if k <= 26:
        kept = ENG_ORDER[:k]
        for i, L in enumerate(kept):
            key[int(L)].append(perm[i])
        for L in ENG_ORDER[k:]:
            host = int(kept[rng.integers(k)])
            key[int(L)] = key[host]
            rep[int(L)] = host
    else:
        for L in range(26):
            key[L].append(perm[L])
        extra = rng.choice(26, size=k - 26, p=ENG)
        for i, L in enumerate(extra):
            key[int(L)].append(perm[26 + i])
    return key, rep


def _pools(rule, symbols, N):
    pools = {s: [] for s in symbols}
    for n in range(1, N + 1):
        v = rule.pos_fn(n)
        if v is not None and v in pools:
            pools[v].append(n)
    return pools


def encode(rule, plain, key, ctx, rng):
    """Numbers whose rule-image is a substitution encipherment of `plain` (letter indices)."""
    N = ctx["N"]
    syms = [key[int(L)][rng.integers(len(key[int(L)]))] for L in plain]
    if rule.stream is not None:
        g, o = rule.stream
        codes = [str(s).zfill(g) for s in syms]
        if o == 0:
            while codes and codes[0][0] == "0":   # a number cannot start with 0
                L = int(plain[0])
                alt = [s for s in key[L] if str(s).zfill(g)[0] != "0"]
                if alt:
                    codes[0] = str(alt[rng.integers(len(alt))]).zfill(g)
                else:
                    codes, plain = codes[1:], plain[1:]
        stream = "".join(str(rng.integers(1, 10)) for _ in range(o)) + "".join(codes)
        lens, probs = ctx["len_dist"]
        out, i = [], 0
        while i < len(stream):
            j = min(len(stream), i + int(rng.choice(lens, p=probs)))
            while j < len(stream) and stream[j] == "0":
                j += 1
            out.append(int(stream[i:j]))
            i = j
        return out, plain
    if rule.seq_fn is not None:   # position-dependent rules (diff26, prog*26)
        allN = np.arange(1, N + 1)
        if rule.name == "diff26":
            out = [int(rng.integers(1, N + 1))]
            for s in syms:
                cand = allN[(allN - out[-1]) % 26 == s]
                out.append(int(cand[rng.integers(len(cand))]))
            return out, plain
        sign = -1 if rule.name == "progminus26" else 1
        out = []
        for i, s in enumerate(syms):
            cand = allN[(allN + sign * i) % 26 == s]
            out.append(int(cand[rng.integers(len(cand))]))
        return out, plain
    pools = ctx["pools"]
    return [pools[s][rng.integers(len(pools[s]))] for s in syms], plain


def control_cipher(rule, tgt, ctx, rng):
    """One positive control for (rule, target). Returns (numbers, rep_plain) or None."""
    L = ctx["L"]
    if rule.kind == "doi":
        byL = ctx["doi_by_letter"]
        plain = sample_plain(L + 50, rng)
        plain = np.array([x for x in plain if byL.get(int(x))], dtype=np.int64)[:L]
        nums = [_rev(byL[int(x)][rng.integers(len(byL[int(x)]))]) for x in plain]
        return nums, plain
    if rule.kind == "affine":
        m, al = rule.affine
        merge = {ord("j") - 97: ord("i") - 97}
        if m == 24:
            merge[ord("v") - 97] = ord("u") - 97
        plain = sample_plain(L, rng)
        plain = np.array([merge.get(int(x), int(x)) for x in plain], dtype=np.int64)
        pos = {ord(ch) - 97: i for i, ch in enumerate(al)}
        a = _units(m)[rng.integers(len(_units(m)))]
        b = int(rng.integers(m))
        ainv = pow(a, -1, m)
        pools = ctx["pools"]
        nums = [pools[((pos[int(x)] - b) * ainv) % m][rng.integers(len(pools[((pos[int(x)] - b) * ainv) % m]))]
                for x in plain]
        return nums, plain
    key, rep = make_key(ctx["symbols"], ctx["mode"], rng)
    plain = sample_plain(L, rng)
    nums, plain = encode(rule, plain, key, ctx, rng)
    return nums, rep[np.asarray(plain, dtype=np.int64)]


def make_ctx(rule, c):
    seq = rule.apply(c)
    symbols = sorted(set(seq.tolist()))
    k = len(symbols)
    mode = "mono" if k <= 26 else "homo"
    N = max(c)
    ctx = {"L": len(seq), "N": N, "symbols": symbols, "mode": mode, "k": k}
    lens = np.array([len(str(x)) for x in c])
    u, cnt = np.unique(lens, return_counts=True)
    ctx["len_dist"] = (u, cnt / cnt.sum())
    if rule.kind == "affine":
        m = rule.affine[0]
        ctx["pools"] = {r: [n for n in range(1, N + 1) if n % m == r] for r in range(m)}
    elif rule.kind == "doi":
        byL = {}
        for w, ch in _DOI.items():
            if w % 10 != 0:
                byL.setdefault(ord(ch) - 97, []).append(w)
        ctx["doi_by_letter"] = byL
    elif rule.pos_fn is not None and rule.stream is None:
        ctx["pools"] = _pools(rule, symbols, N)
    return ctx


# =========================================================================== profile test (mono)
def profile_stat(seq, k):
    """L1 distance between the sorted symbol-frequency profile and English's sorted letter profile
    with the 26-k rarest letters' mass folded into the kept letters (expected under make_key)."""
    cnt = np.sort(np.bincount(np.unique(seq, return_inverse=True)[1]))[::-1].astype(float)
    cnt = np.pad(cnt, (0, max(0, k - len(cnt))))[:k]
    f = cnt / cnt.sum()
    e = np.sort(ENG)[::-1].copy()
    ek = e[:k] * (1 + e[k:].sum() / e[:k].sum()) if k < 26 else e
    return float(np.abs(f - ek).sum())


def profile_test(rule, c, ctx, rng, nsim=400):
    seq = rule.apply(c)
    k = ctx["k"]
    obs = profile_stat(seq, k)
    sims = []
    for _ in range(nsim):
        key, rep = make_key(ctx["symbols"], "mono", rng)
        plain = sample_plain(len(seq), rng)
        s = [key[int(L)][0] for L in plain]
        sims.append(profile_stat(np.array(s), k))
    sims = np.array(sims)
    return {"stat": obs, "english_mean": float(sims.mean()), "english_sd": float(sims.std()),
            "p_english": float(((sims >= obs).sum() + 1) / (len(sims) + 1))}


# =========================================================================== jobs
def job_id(rule, tgt):
    return f"{rule.name}__{tgt}"


def run_job(rule, tgt, ciphers, seed=12345):
    c = ciphers[tgt]
    ctx = make_ctx(rule, c)
    mode = ctx["mode"]
    homo = HOMO_SMALL if ctx["k"] <= HOMO_SMALL_MAXK else HOMO
    t_start = time.time()
    base = (zlib.crc32(rule.name.encode()) % 10_000) * 1000 + TARGETS.index(tgt)
    rng = np.random.default_rng([seed, TARGETS.index(tgt), zlib.crc32(rule.name.encode())])
    out = {"rule": rule.name, "target": tgt, "mode": mode if rule.kind == "sub" else rule.kind,
           "k": ctx["k"], "L": ctx["L"], "n_numbers": len(c), "fit_share": ctx["L"] / len(c),
           "solver": (MONO if mode == "mono" else homo) if rule.kind == "sub" else rule.kind}
    real = score_rule(rule, c, mode, seed=base, homo=homo)
    out["real"] = {"score": real["score"], "quad": real.get("quad"), "text": real["text"][:120]}
    nulls = []
    for j in range(NSHUF):
        cs = list(np.random.default_rng([seed, 7, TARGETS.index(tgt), j]).permutation(c))
        nulls.append(score_rule(rule, cs, mode, seed=base + 17 * (j + 1), homo=homo)["score"])
    out["null"] = nulls
    if rule.kind == "sub" and mode == "mono":
        out["profile"] = profile_test(rule, c, ctx, np.random.default_rng([seed, 99, TARGETS.index(tgt)]))
    if tgt in CTRL_TARGETS:
        ctrls = []
        for i in range(NCTRL):
            nums, rep = control_cipher(rule, tgt, ctx, rng)
            seq = rule.apply(nums)
            assert len(seq) == len(rep), (rule.name, len(seq), len(rep))
            r = score_rule(rule, nums, mode, seed=base + 1000 + i, homo=homo)
            acc = float(np.mean(np.array([ord(ch) - 97 for ch in r["text"]]) == rep)) if r["text"] else float("nan")
            cn = []
            for j in range(NCSHUF):
                ns = list(rng.permutation(nums))
                cn.append(score_rule(rule, ns, mode, seed=base + 5000 + 10 * i + j, homo=homo)["score"])
            ctrls.append({"score": r["score"], "acc": acc, "null": cn, "true_quad": quad_arr(rep),
                          "text": r["text"][:60]})
        out["controls"] = ctrls
    out["seconds"] = time.time() - t_start
    return out


def all_jobs():
    return [(r, t) for r in RULES for t in TARGETS]


CHEAP_RULES = {f"mod{m}" for m in range(20, 27)} | {"affine26", "affine25", "affine24", "last1", "droot", "dsum",
                                                    "poly5", "diff26", "progminus26", "progplus26", "rev_doi"}
LOWK_HOMO = [f"mod{m}" for m in range(27, 41)] + ["mod52", "poly6", "stream2o0", "stream2o1", "last2", "firstlast"]


def priority(rule, tgt):
    """Job order: cheap one-to-one / affine / DoI rules everywhere; then low-alphabet homophonic rules
    for B3 and B1 part 2; then the same for B1 and B2; then floor(n/k) (k = 10 down to 2); digit
    triples last (most symbols, least power)."""
    ti = {"B3": 0, "B1p2": 1, "B1": 2, "B2": 3}[tgt]
    if rule.name in CHEAP_RULES:
        return (0, ti, RULES.index(rule))
    if rule.name in LOWK_HOMO:
        return (1 if tgt in ("B3", "B1p2") else 2, LOWK_HOMO.index(rule.name), ti)
    if rule.name.startswith("div"):
        return (3, ti // 2, -int(rule.name[3:]), ti)
    return (4, ti, RULES.index(rule))


def _claim(jid):
    try:
        fd = os.open(OUTDIR / f"{jid}.lock", os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.close(fd)
        return True
    except FileExistsError:
        return False


def worker(i, W):
    """Pull jobs from the shared priority queue (a lock file claims a job)."""
    OUTDIR.mkdir(parents=True, exist_ok=True)
    ciphers = load_targets()
    for r, t in sorted(all_jobs(), key=lambda rt: priority(*rt)):
        jid = job_id(r, t)
        f = OUTDIR / f"{jid}.json"
        if f.exists() or not _claim(jid):
            continue
        res = run_job(r, t, ciphers)
        f.write_text(json.dumps(res))
        (OUTDIR / f"{jid}.lock").unlink(missing_ok=True)
        print(f"[w{i}] {jid} {res['seconds']:.1f}s", flush=True)


# =========================================================================== drift-preserving null
# Plain order-shuffling destroys the ciphers' drift (B3's serial correlation 0.62, B1's 0.25). When
# consecutive numbers are close, n mod m changes slowly and the symbol sequence gains local repetitive
# structure a substitution solver can exploit with no language. Every rule that is flagged against
# plain shuffles is therefore re-tested against nulls that keep the drift (generators reused from
# beale/transposition_test.py): block shuffles (blocks of 10 and 20, random phase), IAAFT surrogates
# (same multiset, same autocorrelation spectrum) and a step-matched drift walk (same multiset, step
# distribution fitted to the cipher's own steps).
DRIFT_DIR = OUTDIR / "drift"
DRIFT_NULLS = ("block10", "block20", "iaaft", "stepwalk")
NDRIFT = int(os.environ.get("NM_NDRIFT", 24))
DRIFT_Z_FLAG = 2.5     # also re-test any rule with plain-shuffle z >= this, significant or not
_VOCAB = None


def vocab():
    """Words (>= 4 letters, >= 10 occurrences) of the n-gram training corpus."""
    global _VOCAB
    if _VOCAB is None:
        from collections import Counter
        cnt = Counter()
        for f in sorted((ROOT / "data/corpus/gutenberg").glob("pg*.txt")):
            cnt.update(re.findall(r"[a-z]+", strip_gutenberg(f.read_text(errors="ignore")).lower()))
        _VOCAB = {w for w, n in cnt.items() if len(w) >= 4 and n >= 10}
    return _VOCAB


def word_coverage(text, maxlen=14):
    """Greedy longest-match segmentation: share of letters inside dictionary words of >= 4 letters,
    and the words of >= 6 letters found."""
    V = vocab()
    i, cov, long_words = 0, 0, []
    while i < len(text):
        hit = 0
        for L in range(min(maxlen, len(text) - i), 3, -1):
            if text[i:i + L] in V:
                hit = L
                break
        if hit:
            cov += hit
            if hit >= 6:
                long_words.append(text[i:i + hit])
            i += hit
        else:
            i += 1
    return cov / max(1, len(text)), long_words


def drift_sequences(c, kind, rng, k):
    from beale import transposition_test as TT
    if kind == "block10":
        return TT.null_block(rng, c, k, b=10)
    if kind == "block20":
        return TT.null_block(rng, c, k, b=20)
    if kind == "iaaft":
        return TT.null_iaaft(rng, c, k)
    if kind == "stepwalk":
        return TT.null_stepwalk(rng, c, k)
    raise ValueError(kind)


def run_drift_job(rule, tgt, ciphers, seed=12345):
    c = ciphers[tgt]
    ctx = make_ctx(rule, c)
    mode = ctx["mode"]
    homo = HOMO_SMALL if ctx["k"] <= HOMO_SMALL_MAXK else HOMO
    base = (zlib.crc32(rule.name.encode()) % 10_000) * 1000 + TARGETS.index(tgt)
    t_start = time.time()
    real = score_rule(rule, c, mode, seed=base, homo=homo)     # same seed as the main job
    txt = real["text"]
    f = np.bincount([ord(ch) - 97 for ch in txt], minlength=26) / max(1, len(txt))
    cov, words = word_coverage(txt)
    out = {"rule": rule.name, "target": tgt, "real": real["score"], "text": txt,
           "letter_freq": {chr(97 + i): round(float(f[i]), 4) for i in np.argsort(-f)},
           "freq_L1_vs_english": float(np.abs(f - ENG).sum()), "coverage": cov, "long_words": words,
           "nulls": {}}
    for kind in DRIFT_NULLS:
        rng = np.random.default_rng([seed, 31, TARGETS.index(tgt), DRIFT_NULLS.index(kind)])
        X = drift_sequences(c, kind, rng, NDRIFT)
        sc, cv = [], []
        for j, x in enumerate(X):
            r = score_rule(rule, [int(v) for v in x], mode, seed=base + 7000 + 37 * j, homo=homo)
            sc.append(r["score"])
            cv.append(word_coverage(r["text"])[0])
        out["nulls"][kind] = {"scores": sc, "coverage": cv,
                              "lag1_corr": float(np.mean([np.corrcoef(x[:-1], x[1:])[0, 1] for x in X]))}
    if tgt in CTRL_TARGETS:   # word coverage of English sent through the rule, for scale
        rng = np.random.default_rng([seed, 32, TARGETS.index(tgt), zlib.crc32(rule.name.encode())])
        cc = []
        for i in range(3):
            nums, rep = control_cipher(rule, tgt, ctx, rng)
            cc.append(word_coverage(score_rule(rule, nums, mode, seed=base + 9000 + i, homo=homo)["text"])[0])
        out["ctrl_coverage"] = cc
    out["lag1_corr_real"] = float(np.corrcoef(c[:-1], c[1:])[0, 1])
    out["seconds"] = time.time() - t_start
    return out


def drift_selection():
    """(rule, target) pairs to re-test: every rule with plain-shuffle corrected p <= 0.05 or z >= 2.5
    on any cipher, run on all four ciphers (B2 = negative control)."""
    d = json.loads(RES_JSON.read_text())
    flagged = set()
    for tgt, t in d["targets"].items():
        for nm, r in t["rules"].items():
            if r["p_corrected"] <= 0.05 or r["z"] >= DRIFT_Z_FLAG:
                flagged.add(nm)
    return [(RULE[nm], tgt) for nm in sorted(flagged, key=lambda n: RULES.index(RULE[n])) for tgt in TARGETS]


def drift_worker(i, W):
    DRIFT_DIR.mkdir(parents=True, exist_ok=True)
    ciphers = load_targets()
    for r, t in drift_selection():
        jid = job_id(r, t)
        f = DRIFT_DIR / f"{jid}.json"
        if f.exists():
            continue
        try:
            fd = os.open(DRIFT_DIR / f"{jid}.lock", os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.close(fd)
        except FileExistsError:
            continue
        res = run_drift_job(r, t, ciphers)
        f.write_text(json.dumps(res))
        (DRIFT_DIR / f"{jid}.lock").unlink(missing_ok=True)
        print(f"[d{i}] drift {jid} {res['seconds']:.1f}s", flush=True)


def _spawn(cmd, W):
    env = dict(os.environ, NUMBA_NUM_THREADS="2")
    return [subprocess.Popen([sys.executable, "-m", "beale.number_maps", cmd, str(i), str(W)], cwd=ROOT, env=env)
            for i in range(W)]


# =========================================================================== aggregate
def _z(x, arr):
    arr = np.asarray(arr, float)
    sd = arr.std(ddof=1)
    return float((x - arr.mean()) / sd) if sd > 0 else 0.0


def aggregate():
    res = {}
    for f in OUTDIR.glob("*__*.json"):
        d = json.loads(f.read_text())
        res[(d["rule"], d["target"])] = d
    missing = [job_id(r, t) for r, t in all_jobs() if (r.name, t) not in res]
    out = {"rules": [{"name": r.name, "family": r.family, "desc": r.desc} for r in RULES],
           "settings": {"NSHUF": NSHUF, "NCTRL": NCTRL, "NCSHUF": NCSHUF, "LAM": LAM, "MONO": MONO, "HOMO": HOMO,
                        "HOMO_SMALL": HOMO_SMALL, "HOMO_SMALL_MAXK": HOMO_SMALL_MAXK},
           "missing": missing, "targets": {}}
    for tgt in TARGETS:
        rows = {r.name: res[(r.name, tgt)] for r in RULES if (r.name, tgt) in res}
        names = list(rows)
        if not names:
            continue
        # per-rule z of the real cipher, and leave-one-out z of every shuffle
        zr = {}
        zn = np.zeros((NSHUF, len(names)))
        for a, nm in enumerate(names):
            d = rows[nm]
            nl = np.array(d["null"], float)
            zr[nm] = _z(d["real"]["score"], nl)
            for j in range(NSHUF):
                zn[j, a] = _z(nl[j], np.delete(nl, j))
        maxnull = zn.max(1)
        T95 = float(np.quantile(maxnull, 0.95))
        best = max(zr, key=zr.get)
        tgt_out = {"n_rules_done": len(names), "T95_maxz": T95, "null_maxz": maxnull.tolist(), "real_maxz": zr[best], "real_best_rule": best,
                   "p_corrected": float(((maxnull >= zr[best]).sum() + 1) / (NSHUF + 1)), "rules": {}}
        for nm in names:
            d = rows[nm]
            nl = np.array(d["null"], float)
            row = {"mode": d["mode"], "k": d["k"], "L": d["L"], "fit_share": d["fit_share"],
                   "real": d["real"]["score"], "null_mean": float(nl.mean()), "null_sd": float(nl.std(ddof=1)),
                   "z": zr[nm], "p_corrected": float(((maxnull >= zr[nm]).sum() + 1) / (NSHUF + 1)),
                   "p_uncorrected": float(((nl >= d["real"]["score"]).sum() + 1) / (NSHUF + 1)),
                   "text": d["real"]["text"][:80]}
            if "profile" in d:
                row["profile"] = d["profile"]
            if "controls" in d:
                cn = np.array([x for c in d["controls"] for x in c["null"]], float)
                zc = [_z(c["score"], cn) for c in d["controls"]]
                row["ctrl_z"] = zc
                row["ctrl_z_median"] = float(np.median(zc))
                row["ctrl_acc_median"] = float(np.median([c["acc"] for c in d["controls"]]))
                row["ctrl_score_median"] = float(np.median([c["score"] for c in d["controls"]]))
                row["ctrl_null_mean"] = float(cn.mean())
                row["power"] = float(np.mean(np.array(zc) > T95))
                # H1 check: does the real cipher look like an English plaintext sent through this rule?
                row["ctrl_z_min"] = float(np.min(zc))
                row["below_all_ctrl"] = bool(zr[nm] < np.min(zc))
                sdz = float(np.std(zc, ddof=1)) or 1.0
                row["h1_gap_sd"] = float((np.mean(zc) - zr[nm]) / sdz)
                row["ctrl_text"] = d["controls"][0]["text"]
            row["T95"] = T95
            df = DRIFT_DIR / f"{nm}__{tgt}.json"
            if df.exists():
                dd = json.loads(df.read_text())
                dz = {k: _z(dd["real"], v["scores"]) for k, v in dd["nulls"].items()}
                row["drift"] = {
                    "z": dz, "min_z": float(min(dz.values())), "binding_null": min(dz, key=dz.get),
                    "p_emp": {k: float((np.sum(np.array(v["scores"]) >= dd["real"]) + 1) / (len(v["scores"]) + 1))
                              for k, v in dd["nulls"].items()},
                    "null_lag1": {k: v["lag1_corr"] for k, v in dd["nulls"].items()},
                    "lag1_real": dd["lag1_corr_real"], "coverage": dd["coverage"],
                    "null_coverage_mean": float(np.mean([x for v in dd["nulls"].values() for x in v["coverage"]])),
                    "null_coverage_max": float(np.max([x for v in dd["nulls"].values() for x in v["coverage"]])),
                    "ctrl_coverage": dd.get("ctrl_coverage"), "long_words": dd["long_words"],
                    "letter_freq": dd["letter_freq"], "freq_L1_vs_english": dd["freq_L1_vs_english"],
                    "text": dd["text"]}
            tgt_out["rules"][nm] = row
        out["targets"][tgt] = tgt_out
    RES_JSON.write_text(json.dumps(out, indent=1))
    write_md(out)
    return out


def verdict(r, tgt):
    """Pre-set rule: corrected-significant -> inspect; power >= 0.8 and not significant -> ruled out;
    one-to-one profile p < 0.01 -> ruled out by the order-free test alone.
    Amendments (added after the provisional results; see 'Decision rule' in the report):
      (a) significance must survive the drift-preserving nulls: a rule flagged against plain shuffles
          counts as significant only if its z against every drift null still exceeds T95;
      (b) a significant rule whose real z is below every English control's z is order structure, not
          English; with power >= 0.8 the rule + English hypothesis is still ruled out."""
    if r.get("fit_share", 1) < 0.5:
        return "dead: most numbers do not fit"
    sig_shuf = r["p_corrected"] <= 0.05
    dr = r.get("drift")
    drift_note = ""
    sig = sig_shuf
    if sig_shuf and dr is not None and dr["min_z"] <= r.get("T95", float("inf")):
        sig = False
        drift_note = "; shuffle-null lift explained by drift"
    elif sig_shuf and dr is None:
        drift_note = "; drift null not yet run"
    pw = r.get("power")
    prof = r.get("profile")
    prof_dead = prof is not None and prof["p_english"] < 0.01
    if pw is None:
        if sig:
            return "significant: non-random order beyond drift (B2 is a book cipher)" + drift_note
        return "null" + drift_note
    below = r.get("below_all_ctrl", False)
    if sig and not below:
        return "SIGNAL in the English range (inspect)" + drift_note
    if sig and pw >= 0.8:
        return "ruled out: order structure beyond drift, far below English" + (" + profile" if prof_dead else "")
    if sig:
        return "order structure beyond drift, not English-like; power low"
    if pw >= 0.8:
        return "ruled out (high power)" + (" + profile" if prof_dead else "") + drift_note
    if prof_dead:
        return "ruled out by profile only (sequence power low)" + drift_note
    if pw >= 0.5:
        return "disfavored (moderate power)" + drift_note
    return "no power: inconclusive" + drift_note


METHOD = """\
## What was tested

Each rule turns the cipher numbers into a symbol sequence; the symbols are then solved as a
substitution cipher with English quadgrams (23 M letters of 18th–19th-century prose,
`beale/ngram.py`):

* **≤ 26 distinct symbols:** strict one-to-one (monoalphabetic) annealer. Score = mean quadgram
  log10 P. Settings: 4 restarts × 40k moves. On controls this always reached the true decryption's score.
* **> 26 symbols:** homophonic annealer (several symbols per letter). Score = mean quadgram − 1.0 ×
  L1(letter frequencies − English), as in `beale/homophonic.py` but without the book-cipher prior.
  Settings: 4 restarts × 20k moves per symbol (0.4–3 M moves). Rules where the real cipher shows ≤ 60
  symbols use 2 restarts × 10k moves per symbol. On mod-33 controls this matched the full setting at
  about 1/5 of the cost. Within a rule, one setting serves the real cipher, its shuffles and its controls.
* **Affine rules:** every key is scored (312 / 500 / 192 keys for the 26-, 25- (I=J) and 24-letter
  (I=J, U=V) alphabets).
* **Reversed digits → DoI:** zero parameters (reverse each number's digits, take the initial of that
  Declaration word, Beale numbering).

Solver settings were chosen on positive controls before any real cipher was solved.

**Null.** For each cipher, the same rule and solver run on 24 order-shuffled copies, using the same
24 permutations for every rule. Per rule, z = (real − null mean) / null sd.
**Multiple-testing correction.** For each shuffle, take the maximum leave-one-out z over all 50 rules.
T95 is the 95th percentile of those maxima. "p corr" is the share of shuffles whose max-z over rules
reaches the rule's real z (single-step max-T). Its floor is 1/25 = 0.04.

**Power (positive controls).** Each control is held-out English: windows from `data/corpus/keys`
books that the n-gram model never saw. The window has the length the rule produces on that cipher.
It is enciphered through the rule over the same symbol alphabet the real cipher shows under the rule:
* each letter becomes a symbol;
* each symbol becomes a random number in 1..max(cipher) that the rule maps to it.

How letters become symbols:
* **Fewer than 26 symbols:** the 26 − k rarest letters merge into random kept letters.
* **More than 26 symbols:** every letter gets one symbol; the extra symbols go to letters in
  proportion to frequency; homophones are used uniformly.

Digit-stream controls are cut back into numbers using the cipher's own digit-length distribution, with
no number starting with 0.

Each control is solved exactly as the real cipher is. Its z is taken against shuffles of the controls
themselves (2 per control, pooled), because a control's symbol-frequency profile differs from the real
cipher's. **Power** = the share of the 10 controls with z > T95. **ctrl acc** = the median share of
letters recovered (against the merged alphabet when k < 26).

**Profile test (one-to-one rules only; it ignores order).** A one-to-one substitution keeps the
sorted symbol-frequency profile. The statistic is the L1 distance between the real sorted profile and
English's. It is compared with 400 enciphered English windows of the same length.
"p_english" is the share of those windows at least as far from English as the real cipher.
"""

DECISION = """\
## Decision rule (and two amendments made after the provisional results)

**Fixed before any real result:**
* corrected p ≤ 0.05 → signal, to be inspected;
* power ≥ 0.8 and not significant → the rule followed by a substitution of English is ruled out;
* for one-to-one rules, profile p < 0.01 → ruled out by the order-free test alone;
* fit share < 0.5 → dead.

**Amendment (a), drift-preserving null.** Requested after the provisional run flagged mod 20, mod 25,
last digit and digit triples (offset 1). A rule counts as significant only if its z still exceeds T95
against every drift-preserving null. A stronger null can only lower the real z, so a rule ruled out
against plain shuffles stays ruled out.

**Amendment (b), H1 check.** A significant rule whose real z lies below every English control's z is
labeled "order structure, not English". The real cipher then looks nothing like English sent through
that rule. Both amendments were added after seeing the provisional results, and they are reported as
such.
"""

CAVEATS = """\
## Caveats

* **Order-shuffled null.** The null removes all sequential structure, not just language. A
  significant z would need its decryption inspected, since B1 part 1 (the DoI alphabet walk) and
  B3's forward-scan habit are sequential non-language structure.
* **Plaintext type.** Power is measured on prose. B3's stated plaintext is a list of names and
  residences, which is less redundant, so its true power is somewhat lower. The ≥ 0.8 bar is meant
  to leave room for this.
* **Merging rare letters is optimistic.** With fewer than 26 symbols, the controls merge the rarest
  letters, which is the best case for the solver. A cruder letter-to-symbol scheme would lower power.
* **Reversal + general substitution is M4.** Digit reversal is almost injective, so following it with
  a general substitution is the M4 model (no power at B1's size, weak at B3's). Only the
  zero-parameter reversal + DoI version is tested here. Pairs at offset 2 give the same sequence as
  offset 0 minus one pair, so they are omitted.
* **Polybius.** The rule applies only to two-digit numbers whose digits fit the grid. The fit share
  is reported; at a fit share < 0.5 the hypothesis "the cipher is Polybius coordinates" is dead
  whatever the solver says.
"""


def _summary_table(out):
    T = out["targets"]
    L = ["## Summary: one row per rule", "",
         "z = real score against its own shuffles. p = corrected (max over all rules). pow = power at "
         "that cipher's length (share of English controls clearing the corrected T95). "
         "prof = one-to-one profile test p (English-consistent if large).", "",
         "| rule | what | B3 z / p / pow / prof | B3 verdict | B1 z / p / pow / prof | B1 verdict | "
         "B1 part 2 z / p / pow / prof | B1p2 verdict | B2 (neg. control) z / p |",
         "|---|---|---|---|---|---|---|---|---|"]
    desc = {r["name"]: r["desc"] for r in out["rules"]}
    for r in out["rules"]:
        nm = r["name"]
        cells = [f"`{nm}`", desc[nm]]
        for tgt in ("B3", "B1", "B1p2"):
            x = T.get(tgt, {}).get("rules", {}).get(nm)
            if not x:
                cells += ["-", "-"]
                continue
            pf = f"{x['profile']['p_english']:.3f}" if "profile" in x else "–"
            fit = f" (fit {x['fit_share']:.2f})" if x["fit_share"] < 0.99 and not nm.startswith("stream") else ""
            cells += [f"{x['z']:+.1f} / {x['p_corrected']:.2f} / {x.get('power', float('nan')):.1f} / {pf}{fit}",
                      verdict(x, tgt)]
        x = T.get("B2", {}).get("rules", {}).get(nm)
        cells.append(f"{x['z']:+.1f} / {x['p_corrected']:.2f}" if x else "-")
        L.append("| " + " | ".join(cells) + " |")
    L.append("")
    return L


def _verdict_lists(out):
    L = ["## Verdicts by cipher", ""]
    for tgt in ("B3", "B1", "B1p2"):
        t = out["targets"].get(tgt)
        if not t:
            continue
        groups = {}
        for nm, r in t["rules"].items():
            v = verdict(r, tgt).split(" +")[0]
            groups.setdefault(v, []).append(nm)
        L.append(f"**{tgt}** ({t.get('n_rules_done', '?')}/{len(RULES)} rules; best real rule `{t['real_best_rule']}`, z = {t['real_maxz']:+.2f}, "
                 f"corrected p = {t['p_corrected']:.2f}; T95 = {t['T95_maxz']:.2f})")
        L.append("")
        for v, nms in sorted(groups.items()):
            L.append(f"* {v} ({len(nms)}): " + ", ".join(f"`{n}`" for n in nms))
        L.append("")
    t = out["targets"].get("B2")
    if t:
        sig = [nm for nm, r in t["rules"].items() if r["p_corrected"] <= 0.05]
        L += [f"**B2** (negative control: its true scheme is a DoI book cipher, which none of these rules "
              f"is): best rule `{t['real_best_rule']}` z = {t['real_maxz']:+.2f}, corrected p = "
              f"{t['p_corrected']:.2f}; rules significant after correction: "
              + (", ".join(f"`{n}`" for n in sig) if sig else "none"), ""]
    return L


NOTES = """\
## Bottom line

**No signal survives.** Against plain order-shuffling, one rule reached corrected p = 0.04 (B3, n mod 25,
z = +3.7) and several more had z ≥ 2.5: mod 20 on B3, B1 and B1 part 2 (z +3.4 to +3.9), last digit on
B1 (+3.5), digit triples at offset 1 on B1 (+3.2), and ten rules on the negative control B2 (up to
+4.6). All 13 flagged rules were re-run on all four ciphers against drift-preserving nulls. None of the
52 (rule, cipher) pairs stays above the corrected threshold.

* **mod 20, mod 25, last digit.** The lift disappears under block shuffles (blocks of 10 or 20), where
  z falls to between −0.5 and +1.5. It does not disappear under IAAFT or the step-matched walk, even
  though both reproduce the lag-1 correlation. So the solver is exploiting fine local ordering of the
  numbers (runs of small forward steps), not the drift as such, and B2 shows exactly the same pattern.
* **The flagged decodes are not English.**
  * Score: the flagged one-to-one decodes score −5.6 to −7.3; English through the same rule scores −4.1
    to −5.0.
  * Word coverage: 0.08–0.16, the same as the drift-null decodes (0.07–0.15). English controls reach
    0.60–0.75 under mod 20/25, and about 0.25 under last digit, whose 10-letter alphabet caps coverage.
  * Words: none of ≥ 6 letters in any flagged one-to-one decode except one stray ("affect").
  * Letters: frequencies are 0.3–0.6 L1 from English, and the profile test rejects English for every
    n mod m with m = 20–26 (p ≤ 0.01).
  * z: every real z sits far below every English control's z (20–35 for mod 20/25, 8–16 for last digit).
* **Nearest miss: digit triples at offset 1 on B1.** z is +3.0 to +4.3 against all four drift nulls;
  the minimum, 3.04, is below T95 = 3.27. The rule has zero power: with 334 symbols in 445 positions
  the homophonic solver overfits, and English controls through it score *below* their own shuffles
  (z ≈ −12). Its English-looking decode ("andofthathebuttherestherewass…") is that overfitting: decodes
  of the drift nulls reach the same word coverage (mean 0.56, max 0.63, real 0.62). B1 part 1 alone shows
  no lift (z −0.5 / −0.2 vs block-10 / step-walk), part 2 alone only +1.5 to +2.5, and real B1 has fewer
  repeated triples than its block shuffles. Not evidence.

**Ruled out with high power** (power ≥ 0.8 at that cipher's length, real z below the corrected
threshold after the drift check, real z below every English control):
* **B3, 44 of 50 rules:**
  * n mod m for every m = 20–40 and 52;
  * Caesar/affine on n mod 26, 25 and 24 (I=J, U=V alphabets);
  * last digit, last two digits, digit sum, digital root, first+last digit;
  * digit stream regrouped in pairs (offsets 0 and 1);
  * reversed digits → DoI;
  * floor(n/k) for k = 3–10;
  * (n_i − n_{i−1}) mod 26 and (n_i ± i) mod 26.
* **B1, 41 rules:** the same list, except floor(n/k) only for k = 6–10.
* **B1 part 2, 33 rules:** n mod 20–40 and 52, the three affine rules, digit sum, digital root,
  first+last digit, reversed → DoI, floor(n/10), and the differences and progressive shifts mod 26.

For the one-to-one rules (n mod 20–26, differences, progressive shifts) the order-free profile test
alone rejects English on every cipher (p ≤ 0.01): the residues are far flatter than English letter
frequencies. Those rules are ruled out twice over.

**Too little power to say anything:**
* digits regrouped in triples (power 0 everywhere; the solver overfits);
* floor(n/2) on all three (power 0–0.6); floor(n/3) on B1 and B1 part 2;
* on B1, floor(n/4) and floor(n/5) (0.5, disfavored at best);
* on B1 part 2:
  * last two digits (0.2);
  * floor(n/k) for k = 2–7 (≤ 0.4);
  * last digit, digit pairs, floor(n/8), floor(n/9) (0.6–0.7, disfavored only).

**Polybius 5×5 / 6×6** is dead on fit alone: only 9–21% of the numbers are two-digit numbers with both
digits in range (B3: 14% and 21%).

**Two limits on "ruled out":**
* Power was measured on ordinary prose. B3's stated plaintext is a list of names, which is less
  redundant.
* With fewer than 26 symbols, the controls merge only the rarest letters, the easiest case for the
  solver.

Most high-power rules clear the bar by a wide margin: English controls reach z = 10–90 against a T95
of 3.3, so neither limit is likely to change those verdicts. The weakest high-power cases are last
digit and digital root (control z 6–16).
"""


def _drift_section(out):
    rows = [(tgt, nm, r) for tgt in TARGETS for nm, r in out["targets"].get(tgt, {}).get("rules", {}).items()
            if "drift" in r]
    if not rows:
        return []
    L = ["## Drift-preserving null (rules flagged against plain shuffles)", "",
         "Plain order-shuffling destroys each cipher's drift (lag-1 correlation: B3 0.62, B1 0.25). When "
         "consecutive numbers are close, the symbols change slowly, and the solver can exploit that local "
         "repetition without any language. Every rule with plain-shuffle corrected p ≤ 0.05 or z ≥ "
         f"{DRIFT_Z_FLAG} on any cipher was re-run on all four ciphers against four drift-preserving nulls "
         f"({NDRIFT} sequences each, generators from `beale/transposition_test.py`):",
         "* block shuffles of 10 and of 20 numbers (random phase);",
         "* IAAFT surrogates (same multiset, same autocorrelation spectrum);",
         "* a step-matched drift walk (same multiset, steps fitted to the cipher's own).",
         "",
         "z is taken against each null. **min z** is the z against the null that explains the most.",
         "A rule counts as significant only if min z still exceeds the corrected T95.",
         "**Word coverage** is the share of decoded letters inside corpus words of ≥ 4 letters, found by greedy longest match.",
         "For scale: B2's true plaintext 0.78, shuffled English letters 0.05, English sent through the same rule and solved 0.5–0.8.", "",
         "| cipher | rule | z vs shuffles (p corr) | z vs block10 / block20 / IAAFT / stepwalk | min z (T95) | "
         "survives? | word coverage: real / drift-null mean (max) / English ctrl | words ≥ 6 letters in real decode |",
         "|---|---|---|---|---|---|---|---|"]
    for tgt, nm, r in rows:
        d = r["drift"]
        z = d["z"]
        surv = d["min_z"] > r["T95"]
        cc = d.get("ctrl_coverage")
        ccs = f"{np.mean(cc):.2f}" if cc else "–"
        lw = ", ".join(d["long_words"][:6]) or "none"
        L.append(f"| {tgt} | `{nm}` | {r['z']:+.2f} ({r['p_corrected']:.2f}) | "
                 f"{z['block10']:+.1f} / {z['block20']:+.1f} / {z['iaaft']:+.1f} / {z['stepwalk']:+.1f} | "
                 f"{d['min_z']:+.2f} ({r['T95']:.2f}) | {'**yes**' if surv else 'no'} | "
                 f"{d['coverage']:.2f} / {d['null_coverage_mean']:.2f} ({d['null_coverage_max']:.2f}) / {ccs} | {lw} |")
    L.append("")
    nsurv = sum(1 for tgt, nm, r in rows if r["drift"]["min_z"] > r["T95"])
    L.append(f"**Rules that survive the drift-preserving null: {nsurv} of {len(rows)} (rule, cipher) pairs tested.**")
    L.append("")
    L += ["### Best decodes of the flagged rules", "",
          "These are the solver's best decryptions under each rule: the start of the text, the top letter "
          "frequencies, and the L1 distance of the full 26-letter frequency vector from English. For "
          "comparison, a 600-letter sample of English text sits at about 0.1–0.2 L1 from English.", ""]
    for tgt, nm, r in rows:
        if r["p_corrected"] > 0.05 and r["z"] < DRIFT_Z_FLAG:
            continue
        d = r["drift"]
        lf = ", ".join(f"{k} {v:.3f}" for k, v in list(d["letter_freq"].items())[:8])
        L += [f"**{tgt} `{nm}`** (z vs shuffles {r['z']:+.2f}; min drift z {d['min_z']:+.2f}; score {r['real']:.3f} "
              f"vs English controls ~{r.get('ctrl_score_median', float('nan')):.2f}):", "",
              f"`{d['text'][:240]}`", "",
              f"Top letters: {lf}. L1 from English {d['freq_L1_vs_english']:.2f}. Word coverage {d['coverage']:.2f}; "
              f"words of ≥ 6 letters: {', '.join(d['long_words']) or 'none'}.", ""]
    return L


def write_md(out):
    L = ["# Simple number-to-symbol rules followed by a substitution", "",
         "Generated by `.venv/bin/python -m beale.number_maps` (code: `beale/number_maps.py`; raw numbers in "
         "`results/number_maps.json`). The 50 rules and the decision rule were fixed in code before any "
         "real-cipher result was computed.", ""]
    if out.get("missing"):
        done = {t: v.get("n_rules_done", 0) for t, v in out["targets"].items()}
        L += [f"**PROVISIONAL ({time.strftime('%H:%M')}): {200 - len(out['missing'])}/200 jobs done "
              f"(rules done per cipher: {done}).** The corrected threshold T95 uses only the rules "
              "finished so far for each cipher, so it can only rise as more rules finish. Verdicts "
              "that depend on it may change.", ""]
    if NOTES:
        L += [NOTES, ""]
    L += _verdict_lists(out)
    L += _drift_section(out)
    L += _summary_table(out)
    L += [METHOD, DECISION, CAVEATS]
    L += ["## Detail per cipher", ""]
    for tgt in TARGETS:
        t = out["targets"].get(tgt)
        if not t:
            continue
        L += [f"### {tgt}", "",
              f"Best real rule: `{t['real_best_rule']}` z = {t['real_maxz']:+.2f}; corrected T95 = {t['T95_maxz']:.2f}; "
              f"corrected p = {t['p_corrected']:.3f}", ""]
        hdr = "| rule | mode | k | L | fit | real | null mean ± sd | z | p corr |"
        sep = "|---|---|---|---|---|---|---|---|---|"
        if tgt in CTRL_TARGETS:
            hdr += " ctrl z (min / med) | ctrl acc | power | profile p | verdict | real decryption (start) |"
            sep += "---|---|---|---|---|---|"
        else:
            hdr += " verdict | real decryption (start) |"
            sep += "---|---|"
        L += [hdr, sep]
        for nm, r in t["rules"].items():
            line = (f"| {nm} | {r['mode']} | {r['k']} | {r['L']} | {r['fit_share']:.2f} | {r['real']:.3f} | "
                    f"{r['null_mean']:.3f} ± {r['null_sd']:.3f} | {r['z']:+.2f} | {r['p_corrected']:.2f} |")
            if tgt in CTRL_TARGETS:
                pp = f"{r['profile']['p_english']:.3f}" if "profile" in r else "-"
                line += (f" {r.get('ctrl_z_min', float('nan')):+.1f} / {r.get('ctrl_z_median', float('nan')):+.1f} | "
                         f"{r.get('ctrl_acc_median', float('nan')):.2f} | "
                         f"{r.get('power', float('nan')):.1f} | {pp} | {verdict(r, tgt)} |")
            else:
                line += f" {verdict(r, tgt)} |"
            L.append(line + f" `{r['text'][:40]}` |")
        L.append("")
    RES_MD.write_text("\n".join(L))


# =========================================================================== calibrate
def calibrate():
    """Pick solver settings on positive controls only (no real cipher is solved here)."""
    ciphers = load_targets()
    rng = np.random.default_rng(1)
    for name in ["mod26", "mod22", "last1", "mod33", "mod52", "stream2o0", "div10", "div4"]:
        rule = RULE[name]
        for tgt in ("B3", "B1p2"):
            ctx = make_ctx(rule, ciphers[tgt])
            for i in range(2):
                nums, rep = control_cipher(rule, tgt, ctx, rng)
                t0 = time.time()
                r = score_rule(rule, nums, ctx["mode"], seed=i)
                dt = time.time() - t0
                acc = float(np.mean(np.array([ord(ch) - 97 for ch in r["text"]]) == rep))
                print(f"{name:10s} {tgt:5s} k={ctx['k']:3d} L={ctx['L']:4d} {ctx['mode']} score={r['score']:.3f} "
                      f"true_quad={quad_arr(rep):.3f} acc={acc:.2f} {dt:.2f}s | {r['text'][:50]}", flush=True)


def main():
    args = sys.argv[1:]
    if args and args[0] == "calibrate":
        calibrate()
    elif args and args[0] == "worker":
        worker(int(args[1]), int(args[2]))
    elif args and args[0] == "aggregate":
        aggregate()
    elif args and args[0] == "drift_worker":
        drift_worker(int(args[1]), int(args[2]))
    elif args and args[0] == "drift":
        W = int(args[1]) if len(args) > 1 else 6
        aggregate()
        for p in _spawn("drift_worker", W):
            p.wait()
        aggregate()
    else:
        W = int(args[0]) if args else 8
        OUTDIR.mkdir(parents=True, exist_ok=True)
        for lk in OUTDIR.glob("*.lock"):   # stale claims from an interrupted run
            lk.unlink()
        env = dict(os.environ, NUMBA_NUM_THREADS="2")
        procs = [subprocess.Popen([sys.executable, "-m", "beale.number_maps", "worker", str(i), str(W)],
                                  cwd=ROOT, env=env) for i in range(W)]
        while any(p.poll() is None for p in procs):   # provisional report every ~3 minutes
            for _ in range(36):
                if all(p.poll() is not None for p in procs):
                    break
                time.sleep(5)
            try:
                aggregate()
            except Exception as e:  # a partial report must never kill the run
                print("aggregate failed:", e, flush=True)
        aggregate()
        for p in _spawn("drift_worker", W):   # stage 2: drift-preserving nulls for flagged rules
            p.wait()
        aggregate()


if __name__ == "__main__":
    main()
