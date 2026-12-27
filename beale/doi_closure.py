"""M8.3: DoI-family closure batch (report: results/doi_closure.md).

Seven period-documented ways of reading a number sequence against the Declaration of Independence
that M5 (results/M5_report.md) did not cover. Each is run on B1, B1 part 1 (B1[:206]), B1 part 2
(B1[206:]), B3 and, as a boundary check, B1[207:], under Beale's printed numbering (data/derived/doi_beale.json, 1312
words) and the plain running count (beale.doi.numbering("sequential"), 1321 printed tokens):

  F1 above_range  numbers above the key length N are nulls (drop), or wrap mod N, or reflect back
                  from the end (N+1 -> N, N+2 -> N-1, ...)
  F2 decimation   every n-th number, n = 2..10, every phase
  F3 baconian     5-bit groups of a binary feature per number (parity; above a threshold, scanned over
                  the cipher's 20-80% quantiles, which includes the median; decoded letter vowel /
                  consonant; decoded letter a-m / n-z; number on a printed marker word), 24- and
                  26-letter alphabets, both polarities, 5 phases
  F4 positional   first or last k numbers dropped (k = 1..20); a null at every m-th position
                  (m = 2..10, every phase)
  F5 periodic     cipher = key position + a[i mod p] (mod N), p = 1..12; the p offsets are solved by
                  coordinate ascent on the quadgram score (unigram start + restarts)
  F6 progressive  cipher = key position + a0 + d*i, or + a0 + d*floor(i/10) (rows of ten), mod N,
                  d = +-1..+-10; a0 slid over 0..N-1 (M6-style sliding z)
  F7 layout       counting on the recovered 1885 layout (data/derived/doi_layout.json): word index
                  within a fixed page (wrapping inside the page, or running on); line*r + word
                  (r = 10, 12, 14, 16; 0- or 1-based); word*100 + line; (line, word) pairs of
                  numbers; letter index within a page; line*r + letter (r = 10, 100)

Statistic. Every variant turns the cipher into a letter string (undefined letters dropped, as in M5).
F1-F4 and F7: its mean quadgram log10-prob (M5's score). F5: the best mean quadgram score after the
offset solve. F6: (best - mean) / sd of the score over all a0. Each variant statistic is then
standardized against order-shuffled copies of the target cipher (M5's shuffled-null z; tail-matched,
z = 2.576 (x - median) / (q99.5 - median), see null_model), and the family statistic is
T = max over the family's variants (both numberings). The family-wise threshold is the 99th
percentile of T over whole-family runs on order-shuffled copies of the same cipher.

Controls. English (random passages of the period corpus) is encoded with a B2-like encoder (homophone
rank weight exp(-0.17 r), marker words x2, as fitted to B2: mean homophone rank 5.4, 17% markers;
1% of numbers off by one) under each variant, at the target's length; power = share of planted
ciphers whose T reaches the target's threshold. B2 itself is re-encoded under representative variants
of each family and must be recovered.

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.doi_closure null   [--fams F1,F2] [--targets B3,...]
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.doi_closure ctrl   [--fams ...] [--targets ...]
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.doi_closure b2self [--fams ...]
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.doi_closure thresholds   # -> results/doi_closure.json
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.doi_closure score        # real ciphers (after thresholds)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.doi_closure all          # everything, resumable
Intermediate arrays: data/derived/doi_closure/ (each step skips work already saved).
"""
import argparse
import difflib
import warnings
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit, prange

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.doi import first_letter, load_tokens, numbering  # noqa: E402
from beale.m6_keysearch import LLR, P4  # noqa: E402
from beale.ngram import NGram  # noqa: E402

OUT = ROOT / "data/derived/doi_closure"
RES_JSON = ROOT / "results/doi_closure.json"
RES_MD = ROOT / "results/doi_closure.md"
LLR = np.asarray(LLR, np.float64)   # log2 P(letter in English) / P(letter as a word initial)


def _pair_llr():
    """log10 P_English(x, y) - log10 P_init(x) - log10 P_init(y): bigram evidence for English text
    over a pair of arbitrary word initials (the decode of a wrong offset)."""
    from beale.homophonic import ENG
    log10_init = np.log10(np.asarray(ENG, float)) - LLR * np.log10(2)
    return (NGram.load().p2.astype(np.float64).reshape(26, 26) - log10_init[:, None] - log10_init[None, :]).ravel()


P2 = _pair_llr()

MAXV = 4096                 # lookup tables cover numbers 0..MAXV (B1's largest is 2906)
MINLEN = 20                 # a variant needs >= 20 decoded letters to be scored
GAMMA, MU, ERR = 0.17, 2.0, 0.01   # B2-like encoder
ALPHA = 0.01
BACON24 = np.array([ord(ch) - 97 for ch in "abcdefghiklmnopqrstuwxyz"], np.int64)
FAMS = ["F1", "F2", "F3", "F4", "F5", "F6", "F7"]
FAM_NAMES = {"F1": "above-range nulls / wrap", "F2": "decimation", "F3": "Baconian", "F4": "positional nulls",
             "F5": "periodic additive", "F6": "progressive additive", "F7": "page / line counting"}
N_NULL = {"F1": 2000, "F2": 2000, "F3": 2000, "F4": 2000, "F5": 1000, "F6": 2000, "F7": 2000}
N_CTRL = {"F1": 60, "F2": 180, "F3": 160, "F4": 120, "F5": 120, "F6": 80, "F7": 138}
F5_M, F5_PMAX = 128, 12


# =============================================================================== numbering + layout
class Numb:
    """One numbering of the DoI: letters, the split-word index of each numbered word (word identity
    shared by both numberings), page / line from the 1885 layout, printed-marker words."""

    def __init__(self, name, N, letters, split, page, line, markers):
        self.name, self.N = name, N
        self.let = np.full(MAXV + 1, -1, np.int64)
        self.let[1:N + 1] = letters
        self.let0 = self.let[1:N + 1].copy()
        self.split = np.full(N + 1, -1, np.int64)
        self.split[1:] = split
        self.page = np.zeros(N + 1, np.int64)
        self.page[1:] = page
        self.line = np.full(N + 1, -1, np.int64)
        self.line[1:] = line
        self.marker = np.zeros(MAXV + 1, np.int64)
        self.marker[list(markers)] = 1
        self.lines = [np.nonzero(self.line == g)[0] for g in range(122)]
        self.page_first = {P: int(np.nonzero(self.page == P)[0][0]) for P in (17, 18, 19, 20)}
        self.page_len = {P: int((self.page == P).sum()) for P in (17, 18, 19, 20)}


def _build_numberings():
    lay = json.loads((ROOT / "data/derived/doi_layout.json").read_text())
    W, SW = lay["words"], lay["split_words"]
    L, _ = S.load_doi()
    toks = load_tokens()
    marker_vals = {m for _, m in toks if m is not None}
    beale = Numb("beale", 1312,
                 [ord(L[n]) - 97 for n in range(1, 1313)],
                 [w["split_index"] for w in W], [w["page"] for w in W], [w["line"] for w in W],
                 [m for m in marker_vals if m <= 1312])
    first_split = {}
    for s in SW:
        first_split.setdefault(s["printed_token"], s)
    seq = numbering("sequential")
    N = len(seq)
    plain = Numb("plain", N,
                 [ord(first_letter(seq[n])) - 97 for n in range(1, N + 1)],
                 [first_split[t]["j"] for t in range(N)], [first_split[t]["page"] for t in range(N)],
                 [first_split[t]["line"] for t in range(N)],
                 [i + 1 for i, (_, m) in enumerate(toks) if m is not None])
    # letter streams per page and per line (numbering-independent; a word belongs to the line it starts on)
    pl = {P: [] for P in (17, 18, 19, 20)}
    ll = {g: [] for g in range(122)}
    for t in range(N):
        s = first_split[t]
        a = [ord(ch) - 97 for ch in re.sub(r"[^a-z]", "", toks[t][0].lower())]
        pl[s["page"]] += a
        ll[s["line"]] += a
    streams = {"page": {P: np.array(v, np.int64) for P, v in pl.items()},
               "line": {g: np.array(v, np.int64) for g, v in ll.items()}}
    return {"beale": beale, "plain": plain}, streams


NB, STREAMS = _build_numberings()
NBS = ("beale", "plain")


# =============================================================================== lookup tables (VK)
def _vk_from(fn):
    """VK[n] = letter read for cipher number n (-1 undefined); PM[n] = split-word index (-1 if the
    variant reads letters, not words)."""
    vk = np.full(MAXV + 1, -1, np.int64)
    pm = np.full(MAXV + 1, -1, np.int64)
    for n in range(1, MAXV + 1):
        r = fn(n)
        if r is not None:
            vk[n], pm[n] = r
    return vk, pm


def _word(nb, i):
    return (int(nb.let[i]), int(nb.split[i])) if 1 <= i <= nb.N else None


def vk_build(label):
    """Single-number variants of F1 and F7."""
    kind = label[0]
    if kind in ("drop", "wrap", "reflect", "page_wrap", "page_runon", "linew", "wordline"):
        nb = NB[label[1]]
        N = nb.N
    if kind == "drop":
        return _vk_from(lambda n: _word(nb, n))
    if kind == "wrap":
        return _vk_from(lambda n: _word(nb, (n - 1) % N + 1))
    if kind == "reflect":
        def f(n):
            m = (n - 1) % (2 * N)
            return _word(nb, m + 1 if m < N else 2 * N - m)
        return _vk_from(f)
    if kind == "page_wrap":
        P = label[2]
        a, ln = nb.page_first[P], nb.page_len[P]
        return _vk_from(lambda n: _word(nb, a + (n - 1) % ln))
    if kind == "page_runon":
        a = nb.page_first[label[2]]
        return _vk_from(lambda n: _word(nb, a + n - 1))
    if kind == "linew":
        _, _, r, scheme, lb = label

        def f(n):
            L, w = (n // r, n % r) if scheme == "A" else ((n - 1) // r, (n - 1) % r)
            g = L - lb
            if 0 <= g < 122 and w < len(nb.lines[g]):
                return _word(nb, int(nb.lines[g][w]))
            return None
        return _vk_from(f)
    if kind == "wordline":
        _, _, wb, lb = label

        def f(n):
            w, g = n // 100 - wb, n % 100 - lb
            if w >= 0 and 0 <= g < 122 and w < len(nb.lines[g]):
                return _word(nb, int(nb.lines[g][w]))
            return None
        return _vk_from(f)
    if kind == "pletter_wrap":
        s = STREAMS["page"][label[1]]
        return _vk_from(lambda n: (int(s[(n - 1) % len(s)]), -1))
    if kind == "pletter_runon":
        s = np.concatenate([STREAMS["page"][P] for P in range(label[1], 21)])
        return _vk_from(lambda n: (int(s[n - 1]), -1) if n <= len(s) else None)
    if kind == "lletter":
        _, r, scheme, lb = label

        def f(n):
            L, k = (n // r, n % r) if scheme == "A" else ((n - 1) // r, (n - 1) % r)
            g = L - lb
            if 0 <= g < 122 and k < len(STREAMS["line"][g]):
                return int(STREAMS["line"][g][k]), -1
            return None
        return _vk_from(f)
    raise ValueError(label)


# =============================================================================== variant lists
def variants(fam):
    if fam == "F1":
        return [(k, nb) for nb in NBS for k in ("drop", "wrap", "reflect")]
    if fam == "F2":
        return [("dec", nb, n, ph) for nb in NBS for n in range(2, 11) for ph in range(n)]
    if fam == "F3":
        feats = ["parity", "high"] + [f"{f}:{nb}" for f in ("vowel", "am", "marker") for nb in NBS]
        return [("bacon", f, a, pol, ph) for f in feats for a in (26, 24) for pol in (0, 1) for ph in range(5)]
    if fam == "F4":
        out = []
        for nb in NBS:
            out += [("first", nb, k) for k in range(1, 21)] + [("last", nb, k) for k in range(1, 21)]
            out += [("every", nb, m, ph) for m in range(2, 11) for ph in range(m)]
        return out
    if fam == "F5":
        return [("periodic", nb, p) for nb in NBS for p in range(1, F5_PMAX + 1)]
    if fam == "F6":
        return [("prog", nb, mode, d) for nb in NBS for mode in ("num", "row10")
                for d in list(range(1, 11)) + list(range(-1, -11, -1))]
    if fam == "F7":
        out = []
        for nb in NBS:
            out += [("page_wrap", nb, P) for P in (17, 18, 19, 20)]
            out += [("page_runon", nb, P) for P in (18, 19, 20)]
            out += [("linew", nb, r, sc, lb) for r in (10, 12, 14, 16) for sc in ("A", "B") for lb in (0, 1)]
            out += [("wordline", nb, wb, lb) for wb in (0, 1) for lb in (0, 1)]
            # (line, word) pairs of numbers are tested structurally (see structural()): too few pairs
            # of any target even point inside the page for a decode to be scored
        out += [("pletter_wrap", P) for P in (17, 18, 19, 20)] + [("pletter_runon", P) for P in (18, 19, 20)]
        out += [("lletter", r, sc, lb) for r in (10, 100) for sc in ("A", "B") for lb in (0, 1)]
        return out
    raise ValueError(fam)


VK = {}


def vk(label):
    if label not in VK:
        VK[label] = vk_build(label)
    return VK[label]


def _lab(*a):
    return tuple(a)


def label_str(v):
    return ":".join(str(x) for x in v)


# =============================================================================== numba kernels
@njit(cache=True)
def _qm(t, p4):
    m = t.shape[0]
    s = 0.0
    for i in range(m - 3):
        s += p4[((t[i] * 26 + t[i + 1]) * 26 + t[i + 2]) * 26 + t[i + 3]]
    return s / (m - 3)


@njit(parallel=True, cache=True)
def qmean_batch(flat, starts, p4, minlen):
    """Mean quadgram log10-prob of each segment's defined letters (undefined dropped, as in M5);
    NaN if fewer than minlen letters."""
    V = starts.shape[0] - 1
    out = np.full(V, np.nan)
    for v in prange(V):
        s = qmean_or(flat[starts[v]:starts[v + 1]], p4, minlen)
        if s > -98.0:
            out[v] = s
    return out


@njit(cache=True)
def qmean_or(t, p4, minlen):
    m = 0
    for i in range(t.shape[0]):
        if t[i] >= 0:
            m += 1
    if m < minlen:
        return -99.0
    u = np.empty(m, np.int64)
    k = 0
    for i in range(t.shape[0]):
        if t[i] >= 0:
            u[k] = t[i]
            k += 1
    return _qm(u, p4)


@njit(cache=True)
def _solve_periodic(b, let0, N, p, p4, p2, llr, M):
    """Offsets a[0..p-1] (mod N) maximizing the quadgram score of let0[(b_i - a[i mod p]) mod N].
    1. Shortlist per class: the M offsets whose decoded letters look most like English text rather
       than word initials (summed LLR).
    2. Exact cyclic DP over the shortlists on the bigram score (class j's letters pair with class j+1's).
    3. Coordinate ascent on the summed quadgram score over all N offsets per class, until no change."""
    n = b.shape[0]
    nq = n - 3
    M = min(M, N)
    U = np.zeros((p, N))
    for i in range(n):
        j = i % p
        bi = b[i]
        for a in range(N):
            idx = bi - a
            if idx < 0:
                idx += N
            U[j, a] += llr[let0[idx]]
    cand = np.empty((p, M), np.int64)
    for j in range(p):
        o = np.argsort(-U[j])
        for k in range(M):
            cand[j, k] = o[k]
    a = np.zeros(p, np.int64)
    if p == 1:
        best, bx = -1e18, 0
        for x in range(M):
            s = 0.0
            for i in range(n - 1):
                i0 = b[i] - cand[0, x]
                if i0 < 0:
                    i0 += N
                i1 = b[i + 1] - cand[0, x]
                if i1 < 0:
                    i1 += N
                s += p2[let0[i0] * 26 + let0[i1]]
            if s > best:
                best, bx = s, x
        a[0] = cand[0, bx]
    else:
        B = np.zeros((p, M, M))
        for i in range(n - 1):
            j = i % p
            j1 = (i + 1) % p
            for x in range(M):
                i0 = b[i] - cand[j, x]
                if i0 < 0:
                    i0 += N
                l0 = let0[i0] * 26
                for y in range(M):
                    i1 = b[i + 1] - cand[j1, y]
                    if i1 < 0:
                        i1 += N
                    B[j, x, y] += p2[l0 + let0[i1]]
        bestT, bests = -1e18, 0
        V = np.empty(M)
        V2 = np.empty(M)
        for s0 in range(M):
            for y in range(M):
                V[y] = B[0, s0, y]
            for j in range(1, p - 1):
                for z in range(M):
                    m = -1e18
                    for y in range(M):
                        t = V[y] + B[j, y, z]
                        if t > m:
                            m = t
                    V2[z] = m
                for z in range(M):
                    V[z] = V2[z]
            tot = -1e18
            for y in range(M):
                t = V[y] + B[p - 1, y, s0]
                if t > tot:
                    tot = t
            if tot > bestT:
                bestT, bests = tot, s0
        # backtrack for the best start
        bp = np.zeros((p, M), np.int64)
        for y in range(M):
            V[y] = B[0, bests, y]
        for j in range(1, p - 1):
            for z in range(M):
                m, arg = -1e18, 0
                for y in range(M):
                    t = V[y] + B[j, y, z]
                    if t > m:
                        m, arg = t, y
                V2[z] = m
                bp[j, z] = arg
            for z in range(M):
                V[z] = V2[z]
        m, last = -1e18, 0
        for y in range(M):
            t = V[y] + B[p - 1, y, bests]
            if t > m:
                m, last = t, y
        idxs = np.zeros(p, np.int64)
        idxs[0] = bests
        idxs[p - 1] = last
        for j in range(p - 1, 1, -1):
            idxs[j - 1] = bp[j - 1, idxs[j]] if j - 1 >= 1 else bests
        for j in range(p):
            a[j] = cand[j, idxs[j]]
    # quadgram coordinate ascent over all offsets
    mark = np.zeros((p, nq), np.bool_)
    for i in range(n):
        for q in range(i - 3, i + 1):
            if 0 <= q < nq:
                mark[i % p, q] = True
    cnt = np.zeros(p, np.int64)
    for j in range(p):
        for q in range(nq):
            if mark[j, q]:
                cnt[j] += 1
    tq = np.zeros((p, cnt.max()), np.int64)
    for j in range(p):
        k = 0
        for q in range(nq):
            if mark[j, q]:
                tq[j, k] = q
                k += 1
    L = np.empty(n, np.int64)
    for i in range(n):
        idx = b[i] - a[i % p]
        if idx < 0:
            idx += N
        L[i] = let0[idx]
    for sweep in range(12):
        changed = False
        for j in range(p):
            old = 0.0
            for k in range(cnt[j]):
                q = tq[j, k]
                old += p4[((L[q] * 26 + L[q + 1]) * 26 + L[q + 2]) * 26 + L[q + 3]]
            bestd = 1e-9
            besta = a[j]
            for c in range(N):
                if c == a[j]:
                    continue
                for i in range(j, n, p):
                    idx = b[i] - c
                    if idx < 0:
                        idx += N
                    L[i] = let0[idx]
                new = 0.0
                for k in range(cnt[j]):
                    q = tq[j, k]
                    new += p4[((L[q] * 26 + L[q + 1]) * 26 + L[q + 2]) * 26 + L[q + 3]]
                if new - old > bestd:
                    bestd = new - old
                    besta = c
            if besta != a[j]:
                changed = True
            a[j] = besta
            for i in range(j, n, p):
                idx = b[i] - besta
                if idx < 0:
                    idx += N
                L[i] = let0[idx]
        if not changed:
            break
    tot = 0.0
    for q in range(nq):
        tot += p4[((L[q] * 26 + L[q + 1]) * 26 + L[q + 2]) * 26 + L[q + 3]]
    return tot / nq, a


@njit(parallel=True, cache=True)
def periodic_batch(C, let0s, Ns, pmax, p4, p2, llr, M):
    """C: (R, n) cipher rows -> (R, 2*pmax) best mean quadgram score per (numbering, period)."""
    R = C.shape[0]
    out = np.empty((R, 2 * pmax))
    for r in prange(R):
        for k in range(2):
            N = Ns[k]
            b = np.empty(C.shape[1], np.int64)
            for i in range(C.shape[1]):
                b[i] = (C[r, i] - 1) % N
            for p in range(1, pmax + 1):
                s, _ = _solve_periodic(b, let0s[k, :N], N, p, p4, p2, llr, M)
                out[r, k * pmax + p - 1] = s
    return out


@njit(cache=True)
def _prog_one(c, g, let0, N, p4):
    """Sliding z over a0 of the decode let0[(c_i - 1 - g_i - a0) mod N]."""
    n = c.shape[0]
    nq = n - 3
    base = np.empty(n, np.int64)
    for i in range(n):
        base[i] = (c[i] - 1 - g[i]) % N
    L = np.empty(n, np.int64)
    sc = np.empty(N)
    for a0 in range(N):
        for i in range(n):
            idx = base[i] - a0
            if idx < 0:
                idx += N
            L[i] = let0[idx]
        s = 0.0
        for q in range(nq):
            s += p4[((L[q] * 26 + L[q + 1]) * 26 + L[q + 2]) * 26 + L[q + 3]]
        sc[a0] = s / nq
    best = np.argmax(sc)
    mu = sc.mean()
    sd = sc.std()
    return (sc[best] - mu) / (sd + 1e-12), best


@njit(parallel=True, cache=True)
def progressive_batch(C, pos, let0s, Ns, ds, modes, p4):
    """C: (R, n) -> (R, 2*len(ds)) sliding z per (numbering, (mode, d))."""
    R = C.shape[0]
    V = ds.shape[0]
    out = np.empty((R, 2 * V))
    for r in prange(R):
        g = np.empty(C.shape[1], np.int64)
        for k in range(2):
            N = Ns[k]
            for v in range(V):
                for i in range(C.shape[1]):
                    g[i] = ds[v] * (pos[i] if modes[v] == 0 else pos[i] // 10)
                z, _ = _prog_one(C[r], g, let0s[k, :N], N, p4)
                out[r, k * V + v] = z
    return out


LET0S = np.full((2, max(NB[nb].N for nb in NBS)), 0, np.int64)
for _k, _nb in enumerate(NBS):
    LET0S[_k, :NB[_nb].N] = NB[_nb].let0
NS = np.array([NB[nb].N for nb in NBS], np.int64)
F6_VARS = [v for v in variants("F6") if v[1] == "beale"]
F6_DS = np.array([v[3] for v in F6_VARS], np.int64)
F6_MODES = np.array([0 if v[2] == "num" else 1 for v in F6_VARS], np.int64)


# =============================================================================== decoders
def _cl(c):
    return np.minimum(np.asarray(c, np.int64), MAXV)


def bacon_bits(c, feat, theta=None):
    c = _cl(c)
    if feat == "parity":
        return c % 2
    if feat == "high":
        return (c > theta).astype(np.int64)
    f, nb = feat.split(":")
    nb = NB[nb]
    if f == "marker":
        return nb.marker[c]
    let = nb.let[c]
    if f == "vowel":
        b = np.isin(let, [0, 4, 8, 14, 20]).astype(np.int64)
    else:  # am
        b = (let >= 13).astype(np.int64)
    b[let < 0] = -1
    return b


W5 = np.array([16, 8, 4, 2, 1], np.int64)


def bacon_letters(bits, alph, pol, ph):
    G = (len(bits) - ph) // 5
    M = bits[ph:ph + 5 * G].reshape(G, 5)
    v = M @ W5
    if pol:
        v = 31 - v
    bad = (M < 0).any(1)
    if alph == 26:
        out = np.where(v < 26, v, -1)
    else:
        out = np.where(v < 24, BACON24[np.clip(v, 0, 23)], -1)
    out[bad] = -1
    return out


def high_thetas(c):
    """Candidate thresholds for the 'high' feature: every distinct value between the 20% and 80% quantiles."""
    c = np.asarray(c)
    lo, hi = np.quantile(c, [0.2, 0.8])
    u = np.unique(c)
    return u[(u >= lo) & (u <= hi)]


@njit(cache=True)
def best_row(Lm, p4, minlen):
    best, bi = -1e9, 0
    for r in range(Lm.shape[0]):
        s = qmean_or(Lm[r], p4, minlen)
        if s > best:
            best, bi = s, r
    return bi


def bacon_high_theta(c, alph, pol, ph):
    """Threshold whose decode has the best raw quadgram score (a fitted parameter; the null calibrates it)."""
    c = np.asarray(c, np.int64)
    th = high_thetas(c)
    G = (len(c) - ph) // 5
    B = (c[None, ph:ph + 5 * G] > th[:, None]).astype(np.int64).reshape(len(th), G, 5)
    v = B @ W5
    if pol:
        v = 31 - v
    if alph == 26:
        Lm = np.where(v < 26, v, -1)
    else:
        Lm = np.where(v < 24, BACON24[np.clip(v, 0, 23)], -1)
    return th[best_row(np.ascontiguousarray(Lm), P4, MINLEN)]


def pair_letters(c, nb, order, ph):
    nb = NB[nb]
    c = np.asarray(c, np.int64)
    G = (len(c) - ph) // 2
    a, b = c[ph:ph + 2 * G:2], c[ph + 1:ph + 2 * G:2]
    Ln, Wn = (a, b) if order == "LW" else (b, a)
    out = np.full(G, -1, np.int64)
    for i in range(G):
        g, w = Ln[i] - 1, Wn[i] - 1
        if 0 <= g < 122 and 0 <= w < len(nb.lines[g]):
            out[i] = nb.let[nb.lines[g][w]]
    return out


def letters_for(fam, v, c, ctx=None):
    """Decoded letter array (with -1 for undefined) of cipher c under variant v (F1-F4, F7)."""
    c = np.asarray(c, np.int64)
    k = v[0]
    if fam in ("F1", "F7") and k not in ("pair",):
        return vk(v)[0][_cl(c)]
    if k == "pair":
        return pair_letters(c, v[1], v[2], v[3])
    if k == "dec":
        return NB[v[1]].let[_cl(c[v[3]::v[2]])]
    if k == "first":
        return NB[v[1]].let[_cl(c[v[2]:])]
    if k == "last":
        return NB[v[1]].let[_cl(c[:-v[2]])]
    if k == "every":
        m, ph = v[2], v[3]
        keep = (np.arange(len(c)) - ph) % m != 0
        return NB[v[1]].let[_cl(c[keep])]
    if k == "bacon":
        _, feat, alph, pol, ph = v
        if feat != "high":
            return bacon_letters(bacon_bits(c, feat), alph, pol, ph)
        th = bacon_high_theta(c, alph, pol, ph)
        if ctx is not None:
            ctx["theta"] = int(th)
        return bacon_letters(bacon_bits(c, "high", th), alph, pol, ph)
    raise ValueError(v)


VARS = {f: variants(f) for f in FAMS}


def fam_stats(fam, c, pos0=0):
    """Raw per-variant statistic vector (len = number of variants) for one cipher."""
    c = np.asarray(c, np.int64)
    if fam == "F5":
        return periodic_batch(c[None, :], LET0S, NS, F5_PMAX, P4, P2, LLR, F5_M)[0]
    if fam == "F6":
        pos = np.arange(pos0, pos0 + len(c), dtype=np.int64)
        return progressive_batch(c[None, :], pos, LET0S, NS, F6_DS, F6_MODES, P4)[0]
    segs = [letters_for(fam, v, c) for v in VARS[fam]]
    lens = np.array([len(s) for s in segs], np.int64)
    starts = np.zeros(len(segs) + 1, np.int64)
    starts[1:] = np.cumsum(lens)
    flat = np.concatenate(segs).astype(np.int64) if len(segs) else np.zeros(0, np.int64)
    return qmean_batch(flat, starts, P4, MINLEN)


def fam_stats_many(fam, rows, pos0=0):
    """Stats for many ciphers of equal length (F5/F6 batched in numba prange)."""
    if fam in ("F5", "F6") and len({len(r) for r in rows}) == 1:
        C = np.array(rows, np.int64)
        if fam == "F5":
            return periodic_batch(C, LET0S, NS, F5_PMAX, P4, P2, LLR, F5_M)
        pos = np.arange(pos0, pos0 + C.shape[1], dtype=np.int64)
        return progressive_batch(C, pos, LET0S, NS, F6_DS, F6_MODES, P4)
    return np.array([fam_stats(fam, r, pos0) for r in rows])


# =============================================================================== targets
def targets():
    C = S.load_ciphers()
    b1, b3 = np.array(C["B1"], np.int64), np.array(C["B3"], np.int64)
    return {"B1": (b1, 0), "B1p1": (b1[:206], 0), "B1p2": (b1[206:], 206), "B3": (b3, 0),
            "B1p2_207": (b1[207:], 207)}


# project convention (coordinator, 2026-12-04): part 1 = B1[:206], part 2 = B1[206:]; B1[207:] is a
# sensitivity check on the boundary
TARGETS = ["B1", "B1p1", "B1p2", "B3", "B1p2_207"]
TARGET_NAMES = {"B1": "B1 (520)", "B1p1": "B1 part 1 = B1[:206] (206)", "B1p2": "B1 part 2 = B1[206:] (314)",
                "B3": "B3 (618)", "B1p2_207": "B1[207:] (313; boundary sensitivity)"}


def _seed(*parts):
    import zlib
    return zlib.crc32(":".join(str(p) for p in parts).encode())


# =============================================================================== B2-like encoder
_CORPUS = None


def plaintext(rng, n):
    global _CORPUS
    if _CORPUS is None:
        from beale.m3_models import LETTERS
        _CORPUS = np.asarray(LETTERS, np.int64)
    s = int(rng.integers(0, len(_CORPUS) - n - 1))
    return _CORPUS[s:s + n].copy()


_TAB = {}


def enc_table(label):
    """Per letter: candidate numbers (ascending) under VK `label`, with B2-like weights."""
    if label not in _TAB:
        v = vk(label)[0]
        top = NB[label[1]].N if label[0] in ("drop", "wrap", "reflect") else MAXV
        tab = {}
        for L in range(26):
            nums = np.nonzero(v[1:top + 1] == L)[0] + 1
            if len(nums):
                w = np.exp(-GAMMA * np.arange(len(nums))) * np.where(nums % 10 == 0, MU, 1.0)
                tab[L] = (nums, w / w.sum())
        _TAB[label] = tab
    return _TAB[label]


def b2like(pt, label, rng, err=ERR):
    tab = enc_table(label)
    out = np.empty(len(pt), np.int64)
    prev = -1
    for i, L in enumerate(pt):
        e = tab.get(int(L))
        if e is None:  # letter absent from this key (e.g. z): a wrong number, as Beale would have to
            e = tab[min(tab, key=lambda k: abs(k - int(L)))]
        x = int(rng.choice(e[0], p=e[1]))
        if x == prev and len(e[0]) > 1:
            x = int(rng.choice(e[0], p=e[1]))
        out[i] = prev = x
    m = rng.random(len(out)) < err
    out[m] = np.maximum(1, out[m] + rng.choice([-1, 1], int(m.sum())))
    return out


def boot(rng, pool, k):
    return np.asarray(pool, np.int64)[rng.integers(0, len(pool), k)]


def bacon_encode(pt, feat, alph, pol, rng, pool_src, nbits_err=ERR, theta=None):
    """Numbers carrying the 5-bit Bacon codes of pt in feature `feat`, drawn from pool_src."""
    if alph == 26:
        v = pt.copy()
    else:
        m = {int(x): i for i, x in enumerate(BACON24)}
        m[9], m[21] = m[8], m[20]   # j -> i, v -> u
        v = np.array([m[int(x)] for x in pt], np.int64)
    if pol:
        v = 31 - v
    bits = ((v[:, None] >> np.arange(4, -1, -1)) & 1).ravel()
    flip = rng.random(len(bits)) < nbits_err
    bits[flip] = 1 - bits[flip]
    pool_src = np.asarray(pool_src, np.int64)
    fb = bacon_bits(pool_src, feat, theta)
    pools = []
    for b in (0, 1):
        pl = pool_src[fb == b]
        if len(pl) == 0:  # e.g. no marker numbers among the target's: any key number with the feature
            nb = NB[feat.split(":")[1]] if ":" in feat else NB["beale"]
            allv = np.arange(1, nb.N + 1)
            pl = allv[bacon_bits(allv, feat, theta) == b]
        pools.append(pl)
    return np.array([pools[b][rng.integers(0, len(pools[b]))] for b in bits], np.int64)


def pair_encode(pt, nb, order, rng):
    nb = NB[nb]
    cells = [(g, w) for g in range(122) for w in range(len(nb.lines[g]))]
    let = np.array([nb.let[nb.lines[g][w]] for g, w in cells])
    out = []
    for L in pt:
        idx = np.nonzero(let == L)[0]
        if len(idx) == 0:
            idx = np.arange(len(cells))
        w = np.exp(-GAMMA * np.arange(len(idx)))
        g, wd = cells[int(rng.choice(idx, p=w / w.sum()))]
        out += [g + 1, wd + 1] if order == "LW" else [wd + 1, g + 1]
    return np.array(out, np.int64)


# =============================================================================== planted controls
def plant(fam, i, n, tgt, pos0, rng):
    """i-th planted control of family `fam` at length n -> (cipher, planted label, plaintext)."""
    tgt = np.asarray(tgt, np.int64)
    nb = NBS[int(rng.integers(0, 2))]
    N = NB[nb].N
    if fam == "F1":
        kind = ("drop", "wrap", "reflect")[i % 3]
        k = max(1, int(round(n * 11 / 520)))
        if kind == "drop":
            pt = plaintext(rng, n - k)
            c = b2like(pt, ("drop", nb), rng)
            ins = np.sort(rng.choice(n, k, replace=False))
            out = np.empty(n, np.int64)
            mask = np.zeros(n, bool)
            mask[ins] = True
            out[mask] = rng.integers(N + 1, 3001, k)
            out[~mask] = c
            return out, (kind, nb), pt
        pt = plaintext(rng, n)
        c = b2like(pt, ("drop", nb), rng)
        j = rng.choice(n, k, replace=False)
        c[j] = c[j] + N if kind == "wrap" else 2 * N + 1 - c[j]
        return c, (kind, nb), pt
    if fam == "F2":
        dn = 2 + i % 9
        ph = int(rng.integers(0, dn))
        pos = np.arange(ph, n, dn)
        pt = plaintext(rng, len(pos))
        c = boot(rng, tgt, n)
        c[pos] = b2like(pt, ("drop", nb), rng)
        return c, ("dec", nb, dn, ph), pt
    if fam == "F3":
        feats = sorted({v[1] for v in VARS["F3"]})
        feat = feats[i % len(feats)]
        alph = (26, 24)[int(rng.integers(0, 2))]
        pol, ph = int(rng.integers(0, 2)), int(rng.integers(0, 5))
        G = (n - ph) // 5
        pt = plaintext(rng, G)
        theta = int(np.quantile(tgt, rng.uniform(0.35, 0.65))) if feat == "high" else None
        c = boot(rng, tgt, n)
        c[ph:ph + 5 * G] = bacon_encode(pt, feat, alph, pol, rng, tgt, theta=theta)
        return c, ("bacon", feat, alph, pol, ph), pt
    if fam == "F4":
        kind = ("first", "last", "every", "every")[i % 4]
        if kind in ("first", "last"):
            k = int(rng.integers(1, 21))
            pt = plaintext(rng, n - k)
            m = b2like(pt, ("drop", nb), rng)
            nul = boot(rng, tgt, k)
            c = np.concatenate([nul, m] if kind == "first" else [m, nul])
            return c, (kind, nb, k), pt
        m_, ph = int(rng.integers(2, 11)), 0
        ph = int(rng.integers(0, m_))
        keep = (np.arange(n) - ph) % m_ != 0
        pt = plaintext(rng, int(keep.sum()))
        c = boot(rng, tgt, n)
        c[keep] = b2like(pt, ("drop", nb), rng)
        return c, ("every", nb, m_, ph), pt
    if fam == "F5":
        p = 1 + i % F5_PMAX
        pt = plaintext(rng, n)
        t = b2like(pt, ("drop", nb), rng)
        a = rng.integers(0, N, p)
        c = (t - 1 + a[np.arange(n) % p]) % N + 1
        return c, ("periodic", nb, p), pt
    if fam == "F6":
        mode = ("num", "row10")[i % 2]
        d = int(rng.choice([x for x in range(-10, 11) if x]))
        pt = plaintext(rng, n)
        t = b2like(pt, ("drop", nb), rng)
        pos = np.arange(pos0, pos0 + n)
        g = d * (pos if mode == "num" else pos // 10)
        c = (t - 1 + int(rng.integers(0, N)) + g) % N + 1
        return c, ("prog", nb, mode, d), pt
    if fam == "F7":
        v = VARS["F7"][i % len(VARS["F7"])]
        if v[0] == "pair":
            ph = v[3]
            G = (n - ph) // 2
            pt = plaintext(rng, G)
            c = boot(rng, tgt, n)
            c[ph:ph + 2 * G] = pair_encode(pt, v[1], v[2], rng)
            return c, v, pt
        pt = plaintext(rng, n)
        return b2like(pt, v, rng), v, pt
    raise ValueError(fam)


def correct(fam, planted, got):
    """Is the best-scoring variant the planted one (or an equivalent reading)?"""
    if fam == "F1":
        return got[1] == planted[1]                       # drop / wrap / reflect differ only on ~2% of numbers
    if fam == "F4" and planted[0] in ("first", "last"):
        return got[1] == planted[1] and got[0] in ("first", "last")
    if fam == "F5":
        return got[1] == planted[1] and got[2] % planted[2] == 0
    if fam == "F7" and planted[0] in ("page_wrap", "page_runon", "linew", "wordline", "pair"):
        # both numberings put (almost) the same words on each line, and wrapping inside a page or running
        # on past it read the same words for numbers within the page: not identifiable from each other
        same_kind = got[0] == planted[0] or {got[0], planted[0]} == {"page_wrap", "page_runon"}
        return same_kind and tuple(got[2:]) == tuple(planted[2:])
    if fam == "F7" and {got[0], planted[0]} <= {"pletter_wrap", "pletter_runon"}:
        return got[1] == planted[1]
    return tuple(got) == tuple(planted)


def ctrl_group(fam, planted):
    if fam == "F1":
        return planted[0]
    if fam == "F2":
        return f"n={planted[2]}"
    if fam == "F3":
        return planted[1]
    if fam == "F4":
        return planted[0] if planted[0] != "every" else f"every m={planted[2]}"
    if fam == "F5":
        return f"p={planted[2]}"
    if fam == "F6":
        return planted[2]
    if fam == "F7":
        return planted[0]
    return "all"


# =============================================================================== B2 re-encoded (self-control)
def b2_data():
    from beale.b2_plaintext import LETTERS
    return np.array(S.load_ciphers()["B2"], np.int64), np.array([ord(ch) - 97 for ch in LETTERS], np.int64)


def b2_map(label, rng):
    """B2's own words re-numbered under a word-reading VK variant (same word where it can be
    represented, else the homophone nearest in the text)."""
    b2, _ = b2_data()
    sb = NB["beale"].split
    v, pm = vk(label)
    out = np.empty(len(b2), np.int64)
    for i, t in enumerate(b2):
        s = sb[t]
        hit = np.nonzero(pm == s)[0]
        if len(hit) and v[hit[0]] == NB["beale"].let[t]:
            out[i] = hit[0]
            continue
        cand = np.nonzero(v == NB["beale"].let[t])[0]
        cand = cand[pm[cand] >= 0] if (pm[cand] >= 0).any() else cand
        out[i] = cand[np.argmin(np.abs(pm[cand] - s))] if len(cand) else rng.integers(1, 1000)
    return out


B2SELF = {
    "F1": [("drop", "beale"), ("wrap", "beale"), ("drop", "plain")],
    "F2": [("dec", "beale", 3, 1), ("dec", "beale", 7, 4), ("dec", "plain", 5, 0)],
    "F3": [("bacon", "parity", 26, 0, 2), ("bacon", "vowel:beale", 24, 1, 0), ("bacon", "marker:plain", 26, 0, 3),
           ("bacon", "high", 24, 0, 1), ("bacon", "am:beale", 26, 1, 4)],
    "F4": [("first", "beale", 13), ("last", "plain", 7), ("every", "beale", 4, 1)],
    "F5": [("periodic", "beale", 5), ("periodic", "beale", 12), ("periodic", "plain", 7)],
    "F6": [("prog", "beale", "num", 3), ("prog", "beale", "row10", -7), ("prog", "plain", "num", -1)],
    "F7": [("page_wrap", "beale", 18), ("linew", "beale", 10, "A", 1), ("wordline", "beale", 1, 1),
           ("pletter_wrap", 19), ("lletter", 10, "B", 0)],
}


def b2_self_cipher(fam, v, rng):
    """B2 re-encoded under variant v -> (cipher, plaintext it must give)."""
    b2, pt = b2_data()
    if fam in ("F1", "F2", "F4", "F5", "F6"):
        nb = v[1]
        base = b2.copy() if nb == "beale" else b2_map(("drop", "plain"), rng)
        N = NB[nb].N
    if fam == "F1":
        k = int(round(len(b2) * 11 / 520))
        if v[0] == "drop":
            ins = np.sort(rng.choice(len(b2) + k, k, replace=False))
            out = np.empty(len(b2) + k, np.int64)
            mask = np.zeros(len(out), bool)
            mask[ins] = True
            out[mask] = rng.integers(N + 1, 3001, k)
            out[~mask] = base
            return out, pt
        j = rng.choice(len(b2), k, replace=False)
        base[j] = base[j] + N
        return base, pt
    if fam == "F2":
        _, _, dn, ph = v
        n = len(b2) * dn
        c = boot(rng, b2, n + dn)
        c[ph:ph + dn * len(b2):dn] = base
        return c[:n + ph], pt
    if fam == "F3":
        _, feat, alph, pol, ph = v
        theta = int(np.median(b2)) if feat == "high" else None
        c = bacon_encode(pt, feat, alph, pol, rng, b2, theta=theta)
        return np.concatenate([boot(rng, b2, ph), c]), pt
    if fam == "F4":
        if v[0] == "first":
            return np.concatenate([boot(rng, b2, v[2]), base]), pt
        if v[0] == "last":
            return np.concatenate([base, boot(rng, b2, v[2])]), pt
        m, ph = v[2], v[3]
        n = len(b2) + (len(b2) + m - 2) // (m - 1) + 1
        keep = (np.arange(n) - ph) % m != 0
        c = boot(rng, b2, n)
        idx = np.nonzero(keep)[0][:len(b2)]
        c[idx] = base
        return c[:idx[-1] + 1], pt
    if fam == "F5":
        p = v[2]
        a = rng.integers(0, N, p)
        return (base - 1 + a[np.arange(len(base)) % p]) % N + 1, pt
    if fam == "F6":
        _, _, mode, d = v
        pos = np.arange(len(base))
        g = d * (pos if mode == "num" else pos // 10)
        return (base - 1 + int(rng.integers(0, N)) + g) % N + 1, pt
    if fam == "F7":
        if v[0] == "pair":
            return pair_encode(pt, v[1], v[2], rng), pt
        if v[0] in ("pletter_wrap", "pletter_runon", "lletter"):
            return b2like(pt, v, rng), pt
        return b2_map(v, rng), pt
    raise ValueError(fam)


# =============================================================================== decoding with fitted parameters
def decode(fam, v, c, pos0=0):
    """Letters of c under variant v, with any free parameter (offsets, a0, threshold) fitted."""
    c = np.asarray(c, np.int64)
    if fam == "F5":
        nb = NB[v[1]]
        b = (c - 1) % nb.N
        _, a = _solve_periodic(b, nb.let0, nb.N, v[2], P4, P2, LLR, F5_M)
        return nb.let0[(b - a[np.arange(len(c)) % v[2]]) % nb.N], {"offsets": a.tolist()}
    if fam == "F6":
        nb = NB[v[1]]
        pos = np.arange(pos0, pos0 + len(c))
        g = v[3] * (pos if v[2] == "num" else pos // 10)
        _, a0 = _prog_one(c, g.astype(np.int64), nb.let0, nb.N, P4)
        return nb.let0[(c - 1 - g - a0) % nb.N], {"a0": int(a0)}
    ctx = {}
    L = letters_for(fam, v, c, ctx)
    return L, ctx


def _canon24(a):
    a = np.asarray(a).copy()
    a[a == 9] = 8
    a[a == 21] = 20
    return a


def accuracy(dec, pt, alph24=False):
    d = np.asarray(dec)
    d = d[d >= 0]
    p = np.asarray(pt)
    if alph24:
        d, p = _canon24(d), _canon24(p)
    a = "".join(chr(97 + int(x)) for x in d)
    b = "".join(chr(97 + int(x)) for x in p)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    return sum(bl.size for bl in sm.get_matching_blocks()) / len(b)


def to_str(L, k=80):
    return "".join(chr(97 + int(x)) if x >= 0 else "?" for x in np.asarray(L)[:k])


# =============================================================================== runners (resumable)
def _p(kind, fam, tgt, chunk=None):
    return OUT / (f"{kind}_{fam}_{tgt}" + (f"_c{chunk:03d}" if chunk is not None else "") + ".npy")


CHUNK = {"F5": 40, "F6": 200}


def run_null(fam, tgt):
    c, pos0 = targets()[tgt]
    N = N_NULL[fam]
    final = _p("null", fam, tgt)
    if final.exists():
        return np.load(final)
    rng = np.random.default_rng(_seed("null", fam, tgt))
    rows = [rng.permutation(c) for _ in range(N)]
    ch = CHUNK.get(fam, N)
    parts = []
    for k in range(0, N, ch):
        f = _p("null", fam, tgt, k // ch)
        if f.exists():
            parts.append(np.load(f))
            continue
        t0 = time.time()
        X = fam_stats_many(fam, rows[k:k + ch], pos0)
        np.save(f, X)
        parts.append(X)
        print(f"null {fam} {tgt} rows {k}-{k + len(X) - 1} {time.time() - t0:.1f}s", flush=True)
    X = np.concatenate(parts)
    np.save(final, X)
    for k in range(0, N, ch):
        f = _p("null", fam, tgt, k // ch)
        if f.exists():
            f.unlink()
    return X


def ctrl_ciphers(fam, tgt):
    c, pos0 = targets()[tgt]
    rng = np.random.default_rng(_seed("ctrl", fam, tgt))
    out = []
    for i in range(N_CTRL[fam]):
        cc, lab, pt = plant(fam, i, len(c), c, pos0, rng)
        assert len(cc) == len(c), (fam, lab, len(cc), len(c))
        out.append((cc, lab, pt))
    return out


def run_ctrl(fam, tgt):
    final = _p("ctrl", fam, tgt)
    if final.exists():
        return np.load(final)
    c, pos0 = targets()[tgt]
    cs = ctrl_ciphers(fam, tgt)
    rows = [x[0] for x in cs]
    ch = CHUNK.get(fam, len(rows))
    parts = []
    for k in range(0, len(rows), ch):
        f = _p("ctrl", fam, tgt, k // ch)
        if f.exists():
            parts.append(np.load(f))
            continue
        t0 = time.time()
        X = fam_stats_many(fam, rows[k:k + ch], pos0)
        np.save(f, X)
        parts.append(X)
        print(f"ctrl {fam} {tgt} rows {k}-{k + len(X) - 1} {time.time() - t0:.1f}s", flush=True)
    X = np.concatenate(parts)
    np.save(final, X)
    for k in range(0, len(rows), ch):
        f = _p("ctrl", fam, tgt, k // ch)
        if f.exists():
            f.unlink()
    return X


def run_b2self(fam):
    f = OUT / f"b2self_{fam}.json"
    if f.exists():
        return json.loads(f.read_text())
    rng = np.random.default_rng(_seed("b2self", fam))
    res = []
    for v in B2SELF[fam]:
        t0 = time.time()
        c, pt = b2_self_cipher(fam, v, rng)
        X = fam_stats(fam, c, 0)
        dec, info = decode(fam, v, c)
        acc = accuracy(dec, pt, alph24=(fam == "F3" and v[2] == 24))
        res.append({"variant": list(v), "length": int(len(c)), "stats": [None if np.isnan(x) else float(x) for x in X],
                    "accuracy_planted_variant": round(acc, 4), "decode_head": to_str(dec, 60),
                    "info": {k: (vv if not isinstance(vv, np.integer) else int(vv)) for k, vv in info.items()}})
        print(f"b2self {fam} {label_str(v)} len {len(c)} acc {acc:.3f} {time.time() - t0:.1f}s", flush=True)
    f.write_text(json.dumps(res))
    return res


# =============================================================================== thresholds, power, scoring
def standardise(X, mu, sd):
    Z = (np.atleast_2d(X) - mu) / sd
    Z[np.isnan(Z)] = -np.inf
    return Z


Z_TAIL = 2.5758  # standard-normal 99.5% point


def _fit(X, min_rows):
    """Tail-matched standardization per variant: z = Z_TAIL * (x - median) / (q99.5 - median) over the null
    rows where the variant is scorable. For a Gaussian null this is the usual z; for a skewed one (short,
    sparse decodes) it keeps a long right tail from dominating the family maximum."""
    med = np.nanmedian(X, 0)
    q = np.nanquantile(X, 0.995, axis=0)
    sc = (q - med) / Z_TAIL
    ok = np.isfinite(med) & (sc > 1e-9) & ((~np.isnan(X)).sum(0) >= min_rows)
    return med, sc, ok


def null_model(fam, tgt):
    """-> (center, scale, T_null). A variant is kept if >= 50 shuffles score it (>= MINLEN letters).
    T_null is cross-fitted: rows of one half of the shuffles are standardized with the other half's
    parameters, so no null row helps set its own scale. Real ciphers and controls use the full-sample fit."""
    return model_from(np.load(_p("null", fam, tgt)))


def model_from(X):
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    med, sc, ok = _fit(X, 50)
    A, B = X[0::2], X[1::2]
    mA, sA, okA = _fit(A, 25)
    mB, sB, okB = _fit(B, 25)
    keep = ok & okA & okB
    nan = np.full(len(med), np.nan)
    T = np.empty(len(X))
    T[0::2] = standardise(A, np.where(keep, mB, nan), np.where(keep, sB, nan)).max(1)
    T[1::2] = standardise(B, np.where(keep, mA, nan), np.where(keep, sA, nan)).max(1)
    return np.where(keep, med, nan), np.where(keep, sc, nan), T


def calibration():
    cal = {}
    for fam in FAMS:
        cal[fam] = {}
        for tgt in TARGETS:
            if not _p("null", fam, tgt).exists():
                continue
            mu, sd, T = null_model(fam, tgt)
            thr = float(np.quantile(T, 1 - ALPHA))
            e = {"n_null": int(len(T)), "n_variants": len(VARS[fam]), "n_variants_scorable": int(np.isfinite(mu).sum()),
                 "T_null_mean": round(float(T.mean()), 3), "T_null_sd": round(float(T.std()), 3),
                 "thr95": round(float(np.quantile(T, 0.95)), 3), "thr99": round(thr, 3),
                 "T_null_max": round(float(T.max()), 3)}
            if _p("ctrl", fam, tgt).exists():
                Xc = np.load(_p("ctrl", fam, tgt))
                Zc = standardise(Xc, mu, sd)
                Tc = Zc.max(1)
                am = Zc.argmax(1)
                cs = ctrl_ciphers(fam, tgt)
                thr05 = float(np.quantile(T, 0.95))
                groups = {}
                for (cc, lab, pt), t, a in zip(cs, Tc, am):
                    g = ctrl_group(fam, lab)
                    det = bool(t >= thr)
                    ok = correct(fam, lab, VARS[fam][a])
                    groups.setdefault(g, []).append((det, det and ok, float(t), bool(t >= thr05)))
                allr = [x for v in groups.values() for x in v]
                e["power"] = round(float(np.mean([x[0] for x in allr])), 3)
                e["power_correct_variant"] = round(float(np.mean([x[1] for x in allr])), 3)
                e["power_alpha0.05"] = round(float(np.mean([x[3] for x in allr])), 3)
                e["n_ctrl"] = len(allr)
                e["power_by_group"] = {g: {"n": len(v), "power": round(float(np.mean([x[0] for x in v])), 3),
                                           "power_correct": round(float(np.mean([x[1] for x in v])), 3),
                                           "power_alpha0.05": round(float(np.mean([x[3] for x in v])), 3),
                                           "T_median": round(float(np.median([x[2] for x in v])), 2)}
                                       for g, v in sorted(groups.items(), key=lambda kv: _gkey(kv[0]))}
                e["status_band"] = band(e["power"])
            cal[fam][tgt] = e
    return cal


def _gkey(g):
    m = re.search(r"(\d+)$", g)
    return (re.sub(r"\d+$", "", g), int(m.group(1)) if m else -1)


def band(p):
    return "closed" if p >= 0.8 else ("evidence against" if p >= 0.5 else "too weak to decide")


def b2self_summary(cal):
    out = {}
    for fam in FAMS:
        f = OUT / f"b2self_{fam}.json"
        if not f.exists() or not _p("null", fam, "B3").exists():
            continue
        mu, sd, _ = null_model(fam, "B3")
        thr = cal[fam]["B3"]["thr99"]
        rows = []
        for r in json.loads(f.read_text()):
            X = np.array([np.nan if x is None else x for x in r["stats"]])
            Z = standardise(X, mu, sd)[0]
            a = int(Z.argmax())
            v = tuple(r["variant"])
            ok = correct(fam, v, VARS[fam][a])
            zp = float(Z[VARS[fam].index(v)])
            rows.append({"variant": label_str(v), "length": r["length"], "T": round(float(Z[a]), 2),
                         "z_planted_variant": round(zp, 2),
                         "T_ge_B3_thr99": bool(Z[a] >= thr), "best_variant": label_str(VARS[fam][a]),
                         "best_is_planted": bool(ok), "accuracy": r["accuracy_planted_variant"],
                         "recovered": bool(zp >= thr and r["accuracy_planted_variant"] >= 0.9),
                         "decode_head": r["decode_head"]})
        out[fam] = rows
    return out


def score_real():
    res = {}
    for fam in FAMS:
        res[fam] = {}
        for tgt in TARGETS:
            if not _p("null", fam, tgt).exists():
                continue
            c, pos0 = targets()[tgt]
            mu, sd, T = null_model(fam, tgt)
            X = fam_stats(fam, c, pos0)
            np.save(_p("real", fam, tgt), X)
            Z = standardise(X, mu, sd)[0]
            order = np.argsort(-Z)
            Tr = float(Z[order[0]])
            top = []
            for j in order[:5]:
                if not np.isfinite(Z[j]):
                    continue
                v = VARS[fam][j]
                dec, info = decode(fam, v, c, pos0)
                top.append({"variant": label_str(v), "z": round(float(Z[j]), 2), "raw": round(float(X[j]), 4),
                            "decode_head": to_str(dec, 60),
                            "info": {k: (vv if not isinstance(vv, np.integer) else int(vv)) for k, vv in info.items()}})
            res[fam][tgt] = {"T": round(Tr, 3), "p_familywise": round(float((1 + (T >= Tr).sum()) / (len(T) + 1)), 4),
                             "top": top}
            print(f"real {fam} {tgt} T={Tr:.2f} p={res[fam][tgt]['p_familywise']}", flush=True)
    return res


# =============================================================================== structural facts
def structural():
    """Facts that settle some readings without decoding (pairs / triples of layout coordinates)."""
    out = {}
    for tgt, (c, _) in targets().items():
        c = np.asarray(c)
        e = {"n": int(len(c))}
        for ph in (0, 1):
            e[f"pair_phase{ph}_share_le16"] = round(float((c[ph::2] <= 16).mean()), 3)
            e[f"pair_phase{ph}_share_le122"] = round(float((c[ph::2] <= 122).mean()), 3)
        e["pairs_decodable_max_over_numbering_order_phase"] = int(max(
            (pair_letters(c, nb, o, ph) >= 0).sum() for nb in NBS for o in ("LW", "WL") for ph in (0, 1)))
        e["pairs_total"] = int(len(c) // 2)
        for feat in ["parity"] + [f"{f}:{nb}" for f in ("vowel", "am", "marker") for nb in NBS]:
            b = bacon_bits(c, feat)
            e[f"bacon_share1_{feat}"] = round(float((b == 1).sum() / max(1, (b >= 0).sum())), 3)
        e["share_in_17_20"] = round(float(np.isin(c, [17, 18, 19, 20]).mean()), 3)
        e["share_le4"] = round(float((c <= 4).mean()), 3)
        e["n_above_1312"] = int((c > 1312).sum())
        e["n_above_1321"] = int((c > 1321).sum())
        out[tgt] = e
    return out


def bacon_english_share():
    """Share of 1-bits in the Bacon codes of English text (period corpus), per alphabet; the other
    polarity gives 1 minus this."""
    rng = np.random.default_rng(0)
    pt = plaintext(rng, 200_000)
    out = {}
    for alph in (26, 24):
        bits = bacon_encode(pt[:20_000], "parity", alph, 0, rng, np.arange(1, 101), nbits_err=0.0) % 2
        out[str(alph)] = round(float(bits.mean()), 3)
    return out


# =============================================================================== report
def _fmt_power(e):
    if "power" not in e:
        return "–"
    return f"{e['power']:.2f} ({e['power_correct_variant']:.2f})"


SETTINGS = {"alpha_familywise": ALPHA, "minlen": MINLEN, "encoder": {"gamma": GAMMA, "marker_mult": MU,
            "off_by_one_rate": ERR}, "n_null": N_NULL, "n_ctrl": N_CTRL, "F5_shortlist_M": F5_M, "F5_pmax": F5_PMAX}


def write_json(cal=None, b2s=None, real=None, status=None):
    d = json.loads(RES_JSON.read_text()) if RES_JSON.exists() else {}
    d["settings"] = SETTINGS
    d["variants"] = {f: [label_str(v) for v in VARS[f]] for f in FAMS}
    d["structural"] = structural()
    d["bacon_english_share1"] = bacon_english_share()
    if status:
        d["status"] = status
    if cal is not None:
        d["calibration"] = cal
    if b2s is not None:
        d["b2_self_control"] = b2s
    if real is not None:
        d["real"] = real
    RES_JSON.write_text(json.dumps(d, indent=1))
    return d


def thresholds():
    cal = calibration()
    b2s = b2self_summary(cal)
    write_json(cal, b2s, status="thresholds frozen; real ciphers not scored")
    return cal, b2s


# =============================================================================== part 2: ledger rows H232-H237
# Added at the coordinator's request (2026-12-04): results/hypothesis_ledger.md, Gaps, "Added by the strategy
# review". Same rules: controls and a family-wise null first, thresholds frozen, then the real ciphers.
H_TARGETS = ["B1", "B1p1", "B1p2", "B3"]
H_FAMS = ["H232", "H233", "H234", "H237"]          # H236 is a separate likelihood test (h236())
H_N_NULL = {"H232": 1000, "H233": 1000, "H234": 2000, "H237": 2000}
H_N_CTRL = {"H232": 96, "H233": 96, "H234": 96, "H237": 120}
H232_PEN = 8.0              # log10 cost of one slip in the slip-tolerant relative decoder
DOI_LETTERS = np.concatenate([STREAMS["page"][P] for P in (17, 18, 19, 20)])


def _letters_of(text):
    return np.frombuffer(re.sub(r"[^a-z]", "", text.lower()).encode(), np.uint8).astype(np.int64) - 97


def _rk_keys():
    """Running-key candidates (H233): name:rule -> letter array."""
    from beale.b2_plaintext import LETTERS
    from beale.m6_keysearch import word_initials
    seg = json.loads((ROOT / "data/sources/beale_papers_text.json").read_text())["segments"]
    wiki = json.loads((ROOT / "data/sources/wikisource.json").read_text())
    doi_text = " ".join(t[0] for t in wiki["doi_tokens"])
    texts = {"doi": doi_text, "b2pt": wiki["b2_plaintext"]}
    for k in ("narrator", "morriss", "beale_jan4", "beale_jan5", "beale_may9"):
        texts[k] = seg[k]["text"]
    texts["pamphlet"] = " ".join(seg[k]["text"] for k in ("narrator", "morriss", "beale_all"))
    out = {}
    for k, t in texts.items():
        out[f"{k}:letters"] = _letters_of(t) if k != "b2pt" else np.array([ord(ch) - 97 for ch in LETTERS], np.int64)
        out[f"{k}:initials"] = word_initials(t).astype(np.int64)
    out["doi:letters"] = DOI_LETTERS.copy()
    return out


RK = _rk_keys()
RK_NAMES = list(RK)
RK_MAT = np.zeros((len(RK), max(len(v) for v in RK.values())), np.int64)
RK_LEN = np.array([len(RK[k]) for k in RK_NAMES], np.int64)
for _i, _k in enumerate(RK_NAMES):
    RK_MAT[_i, :len(RK[_k])] = RK[_k]
REL_KEYS = {"beale": NB["beale"].let0, "plain": NB["plain"].let0, "letters": DOI_LETTERS}
REL_MAT = np.zeros((3, len(DOI_LETTERS)), np.int64)
REL_LEN = np.array([len(REL_KEYS[k]) for k in ("beale", "plain", "letters")], np.int64)
for _i, _k in enumerate(("beale", "plain", "letters")):
    REL_MAT[_i, :REL_LEN[_i]] = REL_KEYS[_k]


def h_variants(fam, tgt=None):
    if fam == "H232":
        return [("rel", k, dr, de, st) for k in ("beale", "plain", "letters") for dr in (1, -1) for de in (0, -1)
                for st in ("exact", "slip")]
    if fam == "H233":
        return [("rk", k, m, nb) for k in RK_NAMES for m in ("vig", "beau", "vbeau") for nb in NBS]
    if fam == "H234":
        return ([("add", y, op, mode, nb) for y in H234_KEYPAPERS[tgt] for op in ("c-y", "y-c", "c+y")
                 for mode in ("wrap", "drop") for nb in NBS] +
                [("ind", "".join(ys), mode, nb) for ys in H234_SEQS for mode in ("drop", "wrap") for nb in NBS])
    if fam == "H237":
        return [("per", k, st) for k in range(2, 13) for st in ("kw", "bands", "digits")]
    raise ValueError(fam)


# ------------------------------------------------------------------ H232 relative addressing
@njit(cache=True)
def _rel_slip(C, key, L, p4, pen):
    """Best summed quadgram score when the start may shift by +-1 or +-10 key units between quadgrams
    (one cipher number miscounted shifts every later position), each shift costing `pen`; / n quadgrams."""
    n = C.shape[0]
    nq = n - 3
    Cm = np.empty(n, np.int64)
    for i in range(n):
        Cm[i] = C[i] % L
    prev = np.zeros(L)
    cur = np.zeros(L)
    for i in range(nq):
        for s in range(L):
            a = s + Cm[i]
            b = s + Cm[i + 1]
            c = s + Cm[i + 2]
            d = s + Cm[i + 3]
            q = p4[((key[a % L] * 26 + key[b % L]) * 26 + key[c % L]) * 26 + key[d % L]]
            if i == 0:
                cur[s] = q
            else:
                best = prev[s]
                v = prev[(s + 1) % L] - pen
                if v > best:
                    best = v
                v = prev[(s + L - 1) % L] - pen
                if v > best:
                    best = v
                v = prev[(s + 10) % L] - pen
                if v > best:
                    best = v
                v = prev[(s + L - 10) % L] - pen
                if v > best:
                    best = v
                cur[s] = q + best
        for s in range(L):
            prev[s] = cur[s]
    return prev.max() / nq


@njit(parallel=True, cache=True)
def h232_batch(Cn, keys, Ls, p4, pen):
    R, n = Cn.shape
    out = np.empty((R, 24))
    for r in prange(R):
        ones = np.ones(n, np.int64)
        C = np.empty(n, np.int64)
        g = np.empty(n, np.int64)
        v = 0
        for k in range(3):
            L = Ls[k]
            for dr in (1, -1):
                for de in (0, -1):
                    acc = 0
                    for i in range(n):
                        acc += dr * (Cn[r, i] + de)
                        C[i] = acc
                        g[i] = -acc
                    z, _ = _prog_one(ones, g, keys[k, :L], L, p4)
                    out[r, v] = z
                    out[r, v + 1] = _rel_slip(C, keys[k, :L], L, p4, pen)
                    v += 2
    return out


def rel_positions(c, key_name, dr, de):
    return np.cumsum(dr * (np.asarray(c, np.int64) + de))


def rel_encode(pt, key_name, dr, de, rng, err):
    """A relative encoder: from the current position, count on (dr = +1) or back to the k-th next word
    (or letter) with the wanted letter, k - 1 ~ Geometric(1/2) capped at 4; writes the count. With
    probability err a written number is off by one (every later position then shifts for the reader)."""
    key = REL_KEYS[key_name]
    L = len(key)
    present = set(np.unique(key).tolist())
    pos = int(rng.integers(0, L))
    out = []
    for letter in pt:
        letter = int(letter)
        if letter not in present:
            letter = min(present, key=lambda x: abs(x - letter))
        k = 1 + min(int(rng.geometric(0.5)) - 1, 3)
        steps, cnt, p = 0, 0, pos
        while True:
            p = (p + dr) % L
            steps += 1
            if key[p] == letter:
                cnt += 1
                if cnt == k:
                    break
        out.append(steps - de)
        pos = p
    out = np.array(out, np.int64)
    m = rng.random(len(out)) < err
    out[m] = np.maximum(1, out[m] + rng.choice([-1, 1], int(m.sum())))
    return out


def rel_decode(c, v):
    _, key_name, dr, de, st = v
    key = REL_KEYS[key_name]
    L = len(key)
    C = rel_positions(c, key_name, dr, de)
    _, a0 = _prog_one(np.ones(len(c), np.int64), -C, key, L, P4)
    return key[(C - a0) % L], {"start": int((-a0) % L)}


# ------------------------------------------------------------------ H233 running key
RK_TAB = np.zeros((3, 26, 26), np.int64)   # [mode, decoded letter, key letter] -> plaintext letter
for _d in range(26):
    for _k in range(26):
        RK_TAB[0, _d, _k] = (_d - _k) % 26      # Vigenere
        RK_TAB[1, _d, _k] = (_k - _d) % 26      # Beaufort
        RK_TAB[2, _d, _k] = (_d + _k) % 26      # variant Beaufort


@njit(cache=True)
def _rk_one(D, K, Lk, mode, p4, tab):
    """Sliding z over the offset o of running key K (cyclic): plaintext_i = tab[mode, D_i, K_(o+i)]."""
    n = D.shape[0]
    nq = n - 3
    KK = np.empty(Lk + n, np.int64)
    for i in range(Lk + n):
        KK[i] = K[i % Lk]
    P = np.empty(n, np.int64)
    sc = np.empty(Lk)
    T = tab[mode]
    for o in range(Lk):
        for i in range(n):
            P[i] = T[D[i], KK[o + i]]
        s = 0.0
        for q in range(nq):
            s += p4[((P[q] * 26 + P[q + 1]) * 26 + P[q + 2]) * 26 + P[q + 3]]
        sc[o] = s / nq
    b = np.argmax(sc)
    return (sc[b] - sc.mean()) / (sc.std() + 1e-12), b


@njit(parallel=True, cache=True)
def h233_batch(Db, Dp, keys, Ls, p4, tab):
    """Db / Dp: (R, n_b) / (R, n_p) DoI decodes (Beale / plain numbering, undefined dropped)."""
    R = Db.shape[0]
    K = keys.shape[0]
    out = np.empty((R, K * 3 * 2))
    for r in prange(R):
        v = 0
        for k in range(K):
            for m in range(3):
                z, _ = _rk_one(Db[r], keys[k], Ls[k], m, p4, tab)
                out[r, v] = z
                z, _ = _rk_one(Dp[r], keys[k], Ls[k], m, p4, tab)
                out[r, v + 1] = z
                v += 2
    return out


def doi_decode(c, nb):
    L = NB[nb].let[_cl(c)]
    return L[L >= 0]


def rk_decode(c, v):
    _, kname, mode, nb = v
    D = doi_decode(c, nb)
    K = RK[kname]
    _, o = _rk_one(D, K, len(K), ("vig", "beau", "vbeau").index(mode), P4, RK_TAB)
    k = K[(o + np.arange(len(D))) % len(K)]
    P = {"vig": (D - k) % 26, "beau": (k - D) % 26, "vbeau": (D + k) % 26}[mode]
    return P, {"offset": int(o)}


def rk_encipher(pt, K, o, mode):
    """Letters whose DoI encoding, decoded with key K at offset o and `mode`, give back pt."""
    k = K[(o + np.arange(len(pt))) % len(K)]
    return {"vig": (pt + k) % 26, "beau": (k - pt) % 26, "vbeau": (pt - k) % 26}[mode]


# ------------------------------------------------------------------ H234 papers keying each other
def papers():
    C = S.load_ciphers()
    return {k: np.array(C[k], np.int64) for k in ("B1", "B2", "B3")}


H234_KEYPAPERS = {"B1": ["B2", "B3"], "B1p1": ["B2", "B3", "B1p2"], "B1p2": ["B2", "B3", "B1p1"],
                  "B3": ["B1", "B2"]}
H234_SEQS = ([(a,) for a in ("B1", "B2", "B3")] + [(a, b) for a in ("B1", "B2", "B3") for b in ("B1", "B2", "B3") if a != b]
             + [(a, b, c) for a in ("B1", "B2", "B3") for b in ("B1", "B2", "B3") for c in ("B1", "B2", "B3")
                if len({a, b, c}) == 3])


def keypaper(name):
    if name in ("B1", "B2", "B3"):
        return papers()[name]
    return targets()[name][0]


def seqpaper(sname):
    P = papers()
    return np.concatenate([P[sname[i:i + 2]] for i in range(0, len(sname), 2)])


@njit(cache=True)
def _add_one(c, y, op, mode, let, let0, N, p4, minlen):
    """Sliding z over the cyclic alignment a of key paper y: t_i = c_i - y, y - c_i or c_i + y
    (op 0/1/2); wrap: t mod N; drop: t outside 1..N undefined."""
    n = c.shape[0]
    m = y.shape[0]
    sc = np.full(m, np.nan)
    L = np.empty(n, np.int64)
    for a in range(m):
        k = 0
        for i in range(n):
            yy = y[(i + a) % m]
            if op == 0:
                t = c[i] - yy
            elif op == 1:
                t = yy - c[i]
            else:
                t = c[i] + yy
            if mode == 0:
                L[k] = let0[(t - 1) % N]
                k += 1
            elif 1 <= t <= N:
                L[k] = let[t]
                k += 1
        if k >= minlen:
            s = 0.0
            for q in range(k - 3):
                s += p4[((L[q] * 26 + L[q + 1]) * 26 + L[q + 2]) * 26 + L[q + 3]]
            sc[a] = s / (k - 3)
    cnt = 0
    mu = 0.0
    for a in range(m):
        if not np.isnan(sc[a]):
            cnt += 1
            mu += sc[a]
    if cnt < 10:
        return np.nan, -1
    mu /= cnt
    var = 0.0
    best, ba = -1e9, -1
    for a in range(m):
        if not np.isnan(sc[a]):
            var += (sc[a] - mu) ** 2
            if sc[a] > best:
                best, ba = sc[a], a
    return (best - mu) / (np.sqrt(var / cnt) + 1e-12), ba


def ind_letters(c, sname, mode, nb):
    Y = seqpaper(sname)
    c = np.asarray(c, np.int64)
    idx = (c - 1) % len(Y) if mode == "wrap" else c - 1
    ok = (idx >= 0) & (idx < len(Y))
    t = np.where(ok, Y[np.clip(idx, 0, len(Y) - 1)], 0)
    L = NB[nb].let[_cl(t)]
    L[~ok] = -1
    return L


def h234_stats(c, tgt):
    c = np.asarray(c, np.int64)
    out = []
    for v in h_variants("H234", tgt):
        if v[0] == "add":
            _, y, op, mode, nb = v
            z, _ = _add_one(c, keypaper(y), ("c-y", "y-c", "c+y").index(op), 0 if mode == "wrap" else 1,
                            NB[nb].let, NB[nb].let0, NB[nb].N, P4, MINLEN)
            out.append(z)
        else:
            L = ind_letters(c, v[1], v[2], v[3])
            s = qmean_or(L, P4, MINLEN)
            out.append(np.nan if s < -98 else s)
    return np.array(out)


def h234_decode(c, v, tgt):
    c = np.asarray(c, np.int64)
    if v[0] == "add":
        _, y, op, mode, nb = v
        Y = keypaper(y)
        _, a = _add_one(c, Y, ("c-y", "y-c", "c+y").index(op), 0 if mode == "wrap" else 1,
                        NB[nb].let, NB[nb].let0, NB[nb].N, P4, MINLEN)
        yy = Y[(np.arange(len(c)) + a) % len(Y)]
        t = {"c-y": c - yy, "y-c": yy - c, "c+y": c + yy}[op]
        nbo = NB[nb]
        L = nbo.let0[(t - 1) % nbo.N] if mode == "wrap" else np.where((t >= 1) & (t <= nbo.N), nbo.let[np.clip(t, 0, MAXV)], -1)
        return L, {"alignment": int(a)}
    return ind_letters(c, v[1], v[2], v[3]), {}


# ------------------------------------------------------------------ H237 periodicity of the number distribution
def _wh(x, df):
    """Wilson-Hilferty: chi-square(df) statistic -> approximately standard normal z."""
    x = np.maximum(np.asarray(x, float), 1e-12)
    return ((x / df) ** (1 / 3) - (1 - 2 / (9 * df))) / np.sqrt(2 / (9 * df))


def _chi2_table(cat, grp, ncat, k):
    T = np.zeros((ncat, k))
    np.add.at(T, (cat, grp), 1)
    T = T[T.sum(1) > 0]
    E = T.sum(1, keepdims=True) * T.sum(0, keepdims=True) / T.sum()
    return float(((T - E) ** 2 / np.maximum(E, 1e-12)).sum()), (T.shape[0] - 1) * (k - 1)


def h237_stats(c):
    c = np.asarray(c, float)
    n = len(c)
    order = np.argsort(c, kind="mergesort")
    ranks = np.empty(n)
    # mid-ranks for ties
    sc = c[order]
    i = 0
    while i < n:
        j = i
        while j + 1 < n and sc[j + 1] == sc[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    _, tc = np.unique(c, return_counts=True)
    tie = 1 - (tc ** 3 - tc).sum() / (n ** 3 - n)
    qs = np.quantile(c, [0.2, 0.4, 0.6, 0.8])
    band = np.searchsorted(qs, c, side="right")
    digits = np.clip(np.floor(np.log10(np.maximum(c, 1))).astype(int), 0, 3)
    out = []
    pos = np.arange(n)
    for k in range(2, 13):
        g = pos % k
        Rs = np.bincount(g, ranks, k)
        ng = np.bincount(g, minlength=k)
        H = (12 / (n * (n + 1)) * (Rs ** 2 / ng).sum() - 3 * (n + 1)) / tie
        out.append(float(_wh(H, k - 1)))
        x, df = _chi2_table(band, g, 5, k)
        out.append(float(_wh(x, df)))
        x, df = _chi2_table(digits, g, 4, k)
        out.append(float(_wh(x, df)) if df > 0 else np.nan)
    return np.array(out)


def block_shuffle(c, rng, lo=5, hi=25):
    """Surrogate that keeps the drift: cut into blocks of random length lo..hi, permute the blocks."""
    c = np.asarray(c)
    cuts, i = [], 0
    while i < len(c):
        L = int(rng.integers(lo, hi + 1))
        cuts.append(c[i:i + L])
        i += L
    return np.concatenate([cuts[j] for j in rng.permutation(len(cuts))])


RECORD_TYPES = ["bearing_distance", "deg_min_distance", "date_mdy", "bearing_distance_mark_count"]


def record_sequence(kind, n, rng, noise, pool):
    def dist(k):
        return np.clip(np.round(np.exp(rng.normal(np.log(250), 0.8, k))), 1, 1300).astype(np.int64)
    m = n // {"bearing_distance": 2, "deg_min_distance": 3, "date_mdy": 3, "bearing_distance_mark_count": 4}[kind] + 1
    if kind == "bearing_distance":
        rec = np.stack([rng.integers(1, 91, m), dist(m)], 1)
    elif kind == "deg_min_distance":
        rec = np.stack([rng.integers(1, 91, m), rng.integers(1, 60, m), dist(m)], 1)
    elif kind == "date_mdy":
        rec = np.stack([rng.integers(1, 13, m), rng.integers(1, 32, m), rng.integers(1817, 1823, m)], 1)
    else:
        rec = np.stack([rng.integers(1, 91, m), dist(m), rng.integers(1, 101, m), rng.integers(1, 21, m)], 1)
    out = rec.ravel()[:n].copy()
    j = rng.random(n) < noise
    out[j] = boot(rng, pool, int(j.sum()))
    return out


# ------------------------------------------------------------------ dispatch
def h_stats_many(fam, rows, tgt):
    if fam == "H232":
        return h232_batch(np.array(rows, np.int64), REL_MAT, REL_LEN, P4, H232_PEN)
    if fam == "H233":
        Db = [doi_decode(r, "beale") for r in rows]
        Dp = [doi_decode(r, "plain") for r in rows]
        out = np.empty((len(rows), len(RK_NAMES) * 6))
        groups = {}
        for i, (a, b) in enumerate(zip(Db, Dp)):     # rows are batched by decode length (an off-by-one
            groups.setdefault((len(a), len(b)), []).append(i)   # can push a number past the key end)
        for idx in groups.values():
            out[idx] = h233_batch(np.array([Db[i] for i in idx], np.int64), np.array([Dp[i] for i in idx], np.int64),
                                  RK_MAT, RK_LEN, P4, RK_TAB)
        return out
    if fam == "H234":
        return np.array([h234_stats(r, tgt) for r in rows])
    if fam == "H237":
        return np.array([h237_stats(r) for r in rows])
    raise ValueError(fam)


def h_decode(fam, v, c, tgt):
    if fam == "H232":
        return rel_decode(c, v)
    if fam == "H233":
        return rk_decode(c, v)
    if fam == "H234":
        return h234_decode(c, v, tgt)
    raise ValueError(fam)


def h_null_rows(fam, tgt, rng):
    c = h_target(tgt)
    N = H_N_NULL[fam]
    if fam == "H237":
        return [block_shuffle(c, rng) for _ in range(N)]
    return [rng.permutation(c) for _ in range(N)]


def h_target(tgt):
    if tgt == "B2":
        return papers()["B2"]
    return targets()[tgt][0]


H_CHUNK = {"H232": 50, "H233": 50, "H234": 500, "H237": 2000}


def h_run_null(fam, tgt):
    final = _p("hnull", fam, tgt)
    if final.exists():
        return np.load(final)
    rng = np.random.default_rng(_seed("hnull", fam, tgt))
    rows = h_null_rows(fam, tgt, rng)
    ch = H_CHUNK[fam]
    parts = []
    for k in range(0, len(rows), ch):
        f = _p("hnull", fam, tgt, k // ch)
        if f.exists():
            parts.append(np.load(f))
            continue
        t0 = time.time()
        X = h_stats_many(fam, rows[k:k + ch], tgt)
        np.save(f, X)
        parts.append(X)
        print(f"hnull {fam} {tgt} rows {k}-{k + len(X) - 1} {time.time() - t0:.1f}s", flush=True)
    X = np.concatenate(parts)
    np.save(final, X)
    for k in range(0, len(rows), ch):
        f = _p("hnull", fam, tgt, k // ch)
        if f.exists():
            f.unlink()
    return X


def h_plant(fam, i, tgt, rng, err=ERR):
    """i-th planted control -> (cipher, planted variant, plaintext or None, group)."""
    c0 = h_target(tgt)
    n = len(c0)
    if fam == "H232":
        vs = [v for v in h_variants("H232") if v[4] == "exact"]
        v = vs[i % len(vs)]
        pt = plaintext(rng, n)
        return rel_encode(pt, v[1], v[2], v[3], rng, err), v, pt, f"{v[1]} err={err:g}"
    if fam == "H233":
        nb = NBS[int(rng.integers(0, 2))]
        kname = RK_NAMES[i % len(RK_NAMES)]
        mode = ("vig", "beau", "vbeau")[int(rng.integers(0, 3))]
        K = RK[kname]
        pt = plaintext(rng, n)
        D = rk_encipher(pt, K, int(rng.integers(0, len(K))), mode)
        return b2like(D, ("drop", nb), rng), ("rk", kname, mode, nb), pt, kname.split(":")[1]
    if fam == "H234":
        nb = NBS[int(rng.integers(0, 2))]
        pt = plaintext(rng, n)
        if i % 2 == 0:
            y = H234_KEYPAPERS[tgt][(i // 2) % len(H234_KEYPAPERS[tgt])]
            op = ("c-y", "y-c", "c+y")[(i // 2) % 3]
            mode = "drop" if (op == "c-y" and i % 4 == 0) else "wrap"
            Y = keypaper(y)
            N = NB[nb].N
            t = b2like(pt, ("drop", nb), rng)
            yy = Y[(np.arange(n) + int(rng.integers(0, len(Y)))) % len(Y)]
            if op == "c-y":
                c = t + yy if mode == "drop" else (t - 1 + yy) % N + 1
            elif op == "y-c":
                c = (yy - t - 1) % N + 1
            else:
                c = (t - yy - 1) % N + 1
            return c, ("add", y, op, mode, nb), pt, "additive"
        sname = "".join(H234_SEQS[(i // 2) % len(H234_SEQS)])
        Y = seqpaper(sname)
        lv = NB[nb].let[_cl(Y)]
        c = []
        for L in pt:
            idx = np.nonzero(lv == L)[0]
            if len(idx) == 0:
                idx = np.arange(len(Y))
            w = np.exp(-GAMMA * np.arange(len(idx)))
            c.append(int(rng.choice(idx, p=w / w.sum())) + 1)
        c = np.array(c, np.int64)
        m = rng.random(n) < err
        c[m] = np.maximum(1, c[m] + rng.choice([-1, 1], int(m.sum())))
        return c, ("ind", sname, "drop", nb), pt, "indirection"
    if fam == "H237":
        kind = RECORD_TYPES[i % len(RECORD_TYPES)]
        noise = (0.0, 0.3)[(i // len(RECORD_TYPES)) % 2]
        return record_sequence(kind, n, rng, noise, c0), None, None, f"{kind} noise={noise:g}"
    raise ValueError(fam)


def h_ctrl_list(fam, tgt):
    rng = np.random.default_rng(_seed("hctrl", fam, tgt))
    out = []
    errs = (0.0, ERR) if fam == "H232" else (ERR,)
    for err in errs:
        for i in range(H_N_CTRL[fam]):
            out.append(h_plant(fam, i, tgt, rng, err))
    return out


def h_run_ctrl(fam, tgt):
    final = _p("hctrl", fam, tgt)
    if final.exists():
        return np.load(final)
    cs = h_ctrl_list(fam, tgt)
    rows = [x[0] for x in cs]
    ch = H_CHUNK[fam]
    parts = []
    for k in range(0, len(rows), ch):
        f = _p("hctrl", fam, tgt, k // ch)
        if f.exists():
            parts.append(np.load(f))
            continue
        t0 = time.time()
        X = h_stats_many(fam, rows[k:k + ch], tgt)
        np.save(f, X)
        parts.append(X)
        print(f"hctrl {fam} {tgt} rows {k}-{k + len(X) - 1} {time.time() - t0:.1f}s", flush=True)
    X = np.concatenate(parts)
    np.save(final, X)
    for k in range(0, len(rows), ch):
        f = _p("hctrl", fam, tgt, k // ch)
        if f.exists():
            f.unlink()
    return X


def h_b2self():
    """B2 re-encoded under each ledger hypothesis; must be recovered (evaluated against B3's null)."""
    f = OUT / "hb2self.json"
    if f.exists():
        return json.loads(f.read_text())
    rng = np.random.default_rng(_seed("hb2self"))
    b2, pt = b2_data()
    P = papers()
    res = []
    cases = []
    # H232: B2's own words, re-numbered relatively (forward, count from the word after; and backward)
    for dr in (1, -1):
        s0 = int(rng.integers(1, 1313))
        t = np.concatenate([[s0], b2])
        n = (dr * np.diff(t)) % 1312
        n[n == 0] = 1312
        cases.append(("H232", n, ("rel", "beale", dr, 0, "exact"), pt))
    # H233: B2's plaintext through a running key from the pamphlet, then B2-like DoI encoding
    for kname, mode, nb, o in (("narrator:letters", "vig", "beale", 1000), ("beale_jan4:initials", "beau", "beale", 300)):
        D = rk_encipher(pt, RK[kname], o, mode)
        cases.append(("H233", b2like(D, ("drop", nb), rng), ("rk", kname, mode, nb), pt))
    # H234: B2's own numbers with B1's numbers added (aligned at 0); B2's plaintext by indirection into B1 + B3
    cases.append(("H234", b2 + P["B1"][np.arange(len(b2)) % 520], ("add", "B1", "c-y", "drop", "beale"), pt))
    Y = seqpaper("B1B3")
    lv = NB["beale"].let[_cl(Y)]
    c = np.array([int(np.nonzero(lv == L)[0][min(int(rng.geometric(0.3)) - 1, (lv == L).sum() - 1)]) + 1
                  if (lv == L).any() else 1 for L in pt], np.int64)
    cases.append(("H234", c, ("ind", "B1B3", "drop", "beale"), pt))
    for fam, c, v, ptx in cases:
        tgt = "B3"
        vs = h_variants(fam, tgt) if not (fam == "H234" and v[0] == "add") else h_variants(fam, "B3")
        X = h_stats_many(fam, [c], tgt)[0]
        dec, info = h_decode(fam, v, c, tgt)
        acc = accuracy(dec, ptx)
        res.append({"ledger": fam, "variant": label_str(v), "length": int(len(c)), "stats": [None if np.isnan(x) else float(x) for x in X],
                    "accuracy_planted_variant": round(acc, 4), "decode_head": to_str(dec, 60), "info": info})
        print(f"hb2self {fam} {label_str(v)} acc {acc:.3f}", flush=True)
    f.write_text(json.dumps(res))
    return res


# ------------------------------------------------------------------ H236 above-range numbers as printer's merges
def _splits(v):
    """All ways to read the digits of v as two numbers in 1..1312 (no leading zero)."""
    d = str(int(v))
    out = []
    for k in range(1, len(d)):
        a, b = d[:k], d[k:]
        if b[0] != "0" and 1 <= int(a) <= 1312 and 1 <= int(b) <= 1312:
            out.append((int(a), int(b)))
    return out


class WalkModel:
    """B1 part 1's fabrication model (beale/b1_fabrication_model.py, fitted values from
    results/B1_fabrication_model.json): letters follow an alphabet walk (next letter a, same letter s,
    else a DoI-initial-weighted random letter); a letter becomes one of B2's homophones for it with
    probability q, else any DoI word with that initial (Beale numbering)."""

    def __init__(self):
        from beale import b1_fabrication_model as FM
        fit = json.loads((ROOT / "results/B1_fabrication_model.json").read_text())["fitted"]
        a, s_, q = fit["a_next_letter"], fit["s_same_letter"], fit["q_b2_homophone"]
        pin = np.zeros(26)
        for k, l in enumerate(FM.LET):
            pin[ord(l) - 97] = FM.PINIT[k]
        T = np.tile((1 - a - s_) * pin, (26, 1))
        for x in range(26):
            T[x, x] += s_
            nxt = chr(97 + x + 1) if x < 25 else None
            if nxt and FM.POS.get(nxt):
                T[x, x + 1] += a
            else:
                T[x] += a * pin
        self.T, self.T2, self.pin = T, T @ T, pin
        self.lT = np.log(np.maximum(T, 1e-12))
        E = np.full(1313, 1e-6)
        self.letter = np.full(1313, -1, np.int64)
        for n in range(1, 1313):
            L = FM.L.get(n)
            if L is None:
                continue
            self.letter[n] = ord(L) - 97
            pos = FM.POS.get(L, [])
            e = 0.0
            if L in FM.B2H:
                e += q * (n in FM.B2H[L]) / len(FM.B2H[L]) + (1 - q) * (n in pos) / max(1, len(pos))
            else:
                e += (n in pos) / max(1, len(pos))
            E[n] = max(e, 1e-6)
        self.lE = np.log(E)
        self.params = {"a": a, "s": s_, "q": q}

    def delta(self, prevL, nextL, v):
        """log P(v read as two numbers x, y) - log P(v a null), best split; -inf if no split."""
        un = self.T2[prevL, nextL] if prevL >= 0 and nextL >= 0 else (
            (self.pin @ self.T)[nextL] if nextL >= 0 else 1.0)
        best, arg = -np.inf, None
        for x, y in _splits(v):
            Lx, Ly = self.letter[x], self.letter[y]
            sc = (self.lT[prevL, Lx] if prevL >= 0 else np.log(self.pin[Lx] + 1e-12)) + self.lE[x] + \
                self.lT[Lx, Ly] + self.lE[y] + (self.lT[Ly, nextL] if nextL >= 0 else 0.0)
            if sc > best:
                best, arg = sc, (x, y)
        return best - np.log(un), arg


def _context(seq, j, skip):
    """Letters of the nearest in-range numbers before and after position j, skipping positions in `skip`."""
    WM = _WM()
    prev = next_ = -1
    for i in range(j - 1, -1, -1):
        if i not in skip and 1 <= seq[i] <= 1312:
            prev = WM.letter[seq[i]]
            break
    for i in range(j + 1, len(seq)):
        if i not in skip and 1 <= seq[i] <= 1312:
            next_ = WM.letter[seq[i]]
            break
    return prev, next_


_WMC = []


def _WM():
    if not _WMC:
        _WMC.append(WalkModel())
    return _WMC[0]


def _delta_table(seq, j, skip, lo, hi):
    """Delta at position j for every candidate value lo..hi (for the position-preserving null)."""
    WM = _WM()
    pL, nL = _context(seq, j, skip)
    d = np.array([WM.delta(pL, nL, v)[0] for v in range(lo, hi + 1)])
    return d[np.isfinite(d)]          # only values that can be read as two numbers, like the real ones


def h236(n_null=20000, n_ctrl=200):
    f = OUT / "h236.json"
    if f.exists():
        return json.loads(f.read_text())
    WM = _WM()
    b1 = papers()["B1"]
    part1 = b1[:206]
    big = [i for i, x in enumerate(b1) if x > 1312]
    big1 = [i for i in big if i < 206]
    skip = set(big1)
    rng = np.random.default_rng(_seed("h236"))
    # real: Delta per above-range number of part 1
    rows, S_real = [], 0.0
    for j in big1:
        pL, nL = _context(part1, j, skip)
        dlt, arg = WM.delta(pL, nL, int(part1[j]))
        S_real += dlt
        allsp = []
        for x, y in _splits(part1[j]):
            allsp.append({"split": [x, y], "letters": chr(97 + WM.letter[x]) + chr(97 + WM.letter[y]),
                          "b2_homophones": [bool(WM.lE[x] > np.log(0.01)), bool(WM.lE[y] > np.log(0.01))]})
        rows.append({"position": j, "number": int(part1[j]), "context": (chr(97 + pL) if pL >= 0 else "-") + "_" +
                     (chr(97 + nL) if nL >= 0 else "-"), "best_split": list(arg) if arg else None,
                     "delta": round(float(dlt), 3), "splits": allsp})
    # null N1: same positions, random above-range 4-digit values 1313..2999 (the observed range)
    tabs = [_delta_table(part1, j, skip, 1313, 2999) for j in big1]
    for r, t in zip(rows, tabs):
        r["p_single_N1"] = round(float((1 + (t >= r["delta"]).sum()) / (len(t) + 1)), 4)
    N1 = sum(t[rng.integers(0, len(t), n_null)] for t in tabs)
    # null N2: random in-range part-1 numbers with a valid split, treated as merges
    cand = [i for i in range(206) if i not in skip and 1 <= part1[i] <= 1312 and _splits(part1[i])]
    dl = {}
    for i in cand:
        pL, nL = _context(part1, i, skip | {i})
        dl[i] = WM.delta(pL, nL, int(part1[i]))[0]
    N2 = np.array([sum(dl[i] for i in rng.choice(cand, len(big1), replace=False)) for _ in range(n_null)])
    res = {"model": WM.params, "positions_part1": big1, "positions_part2": [i for i in big if i >= 206],
           "S_real": round(float(S_real), 3), "per_number": rows,
           "N1": {"desc": "same positions, random values 1313-2999", "mean": round(float(N1.mean()), 3),
                  "q99": round(float(np.quantile(N1, 0.99)), 3), "p": round(float((1 + (N1 >= S_real).sum()) / (n_null + 1)), 4)},
           "N2": {"desc": "random in-range part-1 numbers split the same way", "n_candidates": len(cand),
                  "mean": round(float(N2.mean()), 3), "q99": round(float(np.quantile(N2, 0.99)), 3),
                  "p": round(float((1 + (N2 >= S_real).sum()) / (n_null + 1)), 4)}}
    # control: merge 6 known adjacent in-range pairs of part 1 whose digits run together to 1313..9999
    pairs = [i for i in range(205) if i not in skip and i + 1 not in skip and 1313 <= int(f"{part1[i]}{part1[i + 1]}") <= 9999]
    det, det2, rec, tot = 0, 0, 0, 0
    N2q = np.quantile(N2, 0.99)
    for _ in range(n_ctrl):
        ch = []
        for i in rng.permutation(pairs):
            if all(abs(i - k) > 2 for k in ch) and all(abs(i - k) > 2 for k in big1):
                ch.append(int(i))
            if len(ch) == len(big1):
                break
        ch.sort()
        seq, newpos, truth, sh = [], [], [], 0
        i = 0
        while i < 206:
            if i in ch:
                newpos.append(len(seq))
                truth.append((int(part1[i]), int(part1[i + 1])))
                seq.append(int(f"{part1[i]}{part1[i + 1]}"))
                i += 2
            else:
                seq.append(int(part1[i]))
                i += 1
        seq = np.array(seq)
        sk = set(newpos) | {k - sum(1 for c in ch if c < k) for k in big1}
        Sc, tabs_c = 0.0, []
        for j, tr in zip(newpos, truth):
            pL, nL = _context(seq, j, sk)
            dlt, arg = WM.delta(pL, nL, int(seq[j]))
            Sc += dlt
            rec += arg == tr
            tot += 1
            tc = _delta_table(seq, j, sk, 1313, 9999)
            tabs_c.append(tc[rng.integers(0, len(tc), 2000)])
        Nc = np.sum(tabs_c, axis=0)
        det += (1 + (Nc >= Sc).sum()) / (len(Nc) + 1) < ALPHA
        det2 += Sc > N2q
    res["control"] = {"n_sets": n_ctrl, "merges_per_set": len(big1), "n_candidate_pairs": len(pairs),
                      "power_N1_alpha0.01": round(det / n_ctrl, 3), "power_N2_alpha0.01": round(det2 / n_ctrl, 3),
                      "true_split_recovered": round(rec / tot, 3)}
    # value-range check: digits of adjacent in-range B1 pairs run together into a 4-digit number > 1312
    cc = [int(f"{x}{y}") for x, y in zip(b1[:-1], b1[1:]) if x <= 1312 and y <= 1312 and 1313 <= int(f"{x}{y}") <= 9999]
    fr = float(np.mean(np.array(cc) <= 2999))
    res["value_range"] = {"n_adjacent_concatenations_1313_9999": len(cc), "share_le_2999": round(fr, 3),
                          "observed_all_11_le_2906": True, "P_all_11_le_2999_if_random_merges": float(fr ** 11)}
    res["part2_variant_readings"] = [{"position": j, "number": int(b1[j]),
                                      "splits": [{"split": [x, y], "letters_beale": chr(97 + WM.letter[x]) + chr(97 + WM.letter[y])}
                                                 for x, y in _splits(b1[j])]} for j in big if j >= 206]
    f.write_text(json.dumps(res, indent=1))
    return res


# ------------------------------------------------------------------ part 2 thresholds, power, scoring
PAMPHLET_PARTS = {"narrator", "morriss", "beale_jan4", "beale_jan5", "beale_may9"}


def h_correct(fam, planted, got):
    if fam == "H232":
        return tuple(got[1:4]) == tuple(planted[1:4])
    if fam == "H233":
        pk, pr = planted[1].split(":")
        gk, gr = got[1].split(":")
        same_text = gk == pk or (gk == "pamphlet" and pk in PAMPHLET_PARTS)
        return same_text and gr == pr and tuple(got[2:]) == tuple(planted[2:])
    if fam == "H234":
        if planted[0] == "add":
            return got[0] == "add" and got[1:3] == planted[1:3] and got[4] == planted[4]
        # B2-like choices use small n, which all fall in the first paper of a join: joins starting with the
        # same paper read the same letters
        return got[0] == "ind" and got[1][:2] == planted[1][:2] and got[3] == planted[3]
    return True


def h_calibration():
    cal = {}
    for fam in H_FAMS:
        cal[fam] = {}
        for tgt in H_TARGETS + (["B2"] if fam == "H237" else []):
            if not _p("hnull", fam, tgt).exists():
                continue
            mu, sd, T = model_from(np.load(_p("hnull", fam, tgt)))
            thr = float(np.quantile(T, 1 - ALPHA))
            thr05 = float(np.quantile(T, 0.95))
            e = {"n_null": int(len(T)), "null": "block shuffles (blocks of 5-25)" if fam == "H237" else "order shuffles",
                 "n_variants": len(h_variants(fam, tgt if tgt != "B2" else "B3")),
                 "n_variants_scorable": int(np.isfinite(mu).sum()), "thr95": round(thr05, 3), "thr99": round(thr, 3),
                 "T_null_mean": round(float(T.mean()), 3), "T_null_max": round(float(T.max()), 3)}
            if tgt != "B2" and _p("hctrl", fam, tgt).exists():
                Xc = np.load(_p("hctrl", fam, tgt))
                Zc = standardise(Xc, mu, sd)
                vs = h_variants(fam, tgt)
                groups = {}
                for (cc, lab, pt, g), z in zip(h_ctrl_list(fam, tgt), Zc):
                    t = float(z.max())
                    ok = h_correct(fam, lab, vs[int(z.argmax())]) if lab is not None else True
                    groups.setdefault(g, []).append((t >= thr, t >= thr and ok, t >= thr05, t))
                main = [x for g, v in groups.items() for x in v if not g.endswith("err=0")]
                e["power"] = round(float(np.mean([x[0] for x in main])), 3)
                e["power_correct_variant"] = round(float(np.mean([x[1] for x in main])), 3)
                e["power_alpha0.05"] = round(float(np.mean([x[2] for x in main])), 3)
                e["n_ctrl"] = len(main)
                e["power_by_group"] = {g: {"n": len(v), "power": round(float(np.mean([x[0] for x in v])), 3),
                                           "power_correct": round(float(np.mean([x[1] for x in v])), 3),
                                           "T_median": round(float(np.median([x[3] for x in v])), 2)}
                                       for g, v in sorted(groups.items())}
                if fam == "H232":
                    ex = [x for g, v in groups.items() for x in v if g.endswith("err=0")]
                    e["power_exact_arithmetic"] = round(float(np.mean([x[0] for x in ex])), 3)
                e["status_band"] = band(e["power"])
            cal[fam][tgt] = e
    return cal


def h_b2self_summary(cal):
    rows = []
    for r in h_b2self():
        fam = r["ledger"]
        mu, sd, _ = model_from(np.load(_p("hnull", fam, "B3")))
        X = np.array([np.nan if x is None else x for x in r["stats"]])
        Z = standardise(X, mu, sd)[0]
        vs = [label_str(v) for v in h_variants(fam, "B3")]
        j = vs.index(r["variant"])
        thr = cal[fam]["B3"]["thr99"]
        rows.append({"ledger": fam, "variant": r["variant"], "length": r["length"], "z_planted_variant": round(float(Z[j]), 2),
                     "T": round(float(Z.max()), 2), "best_variant": vs[int(Z.argmax())],
                     "accuracy": r["accuracy_planted_variant"],
                     "recovered": bool(Z[j] >= thr and r["accuracy_planted_variant"] >= 0.9), "decode_head": r["decode_head"]})
    return rows


def h_score():
    res = {}
    for fam in H_FAMS:
        res[fam] = {}
        for tgt in H_TARGETS + (["B2"] if fam == "H237" else []):
            if not _p("hnull", fam, tgt).exists():
                continue
            c = h_target(tgt)
            mu, sd, T = model_from(np.load(_p("hnull", fam, tgt)))
            X = h_stats_many(fam, [c], tgt)[0]
            np.save(_p("hreal", fam, tgt), X)
            Z = standardise(X, mu, sd)[0]
            vs = h_variants(fam, tgt if tgt != "B2" else "B3")
            order = np.argsort(-Z)
            Tr = float(Z[order[0]])
            top = []
            for j in order[:5]:
                if not np.isfinite(Z[j]):
                    continue
                e = {"variant": label_str(vs[j]), "z": round(float(Z[j]), 2), "raw": round(float(X[j]), 4)}
                if fam != "H237":
                    dec, info = h_decode(fam, vs[j], c, tgt)
                    e["decode_head"] = to_str(dec, 60)
                    e["info"] = {k: (vv if not isinstance(vv, np.integer) else int(vv)) for k, vv in info.items()}
                top.append(e)
            res[fam][tgt] = {"T": round(Tr, 3), "p_familywise": round(float((1 + (T >= Tr).sum()) / (len(T) + 1)), 4),
                             "top": top}
            print(f"hreal {fam} {tgt} T={Tr:.2f} p={res[fam][tgt]['p_familywise']}", flush=True)
    return res


H_DESC = {
    "H232": ("Relative addressing on the DoI: position_i = position_(i-1) + dir * (n_i + delta), wrapping at the "
             "key length; keys: Beale's numbering (1312 words), plain count (1321), the DoI letter stream "
             "(6,527 letters); dir = +1 (count on) or -1 (count back); delta = 0 or -1 (the current word counts "
             "as 1); start slid over every key position. Two statistics per reading: exact (M6-style sliding z) "
             "and slip-tolerant (dynamic program letting the start shift by +-1 or +-10 between quadgrams, "
             f"each shift costing {H232_PEN:g} log10 units, since one miscounted number shifts every later position)."),
    "H233": ("Running key on the DoI decode (Beale / plain numbering, undefined letters dropped): plaintext = "
             "decode - key (Vigenere), key - decode (Beaufort) or decode + key (variant Beaufort), the key read "
             "from a local text at every offset (cyclic). Key texts, each as a letter stream and as word "
             "initials: the DoI, B2's plaintext, the narrator's text, Morriss's statement, Beale's three "
             "letters separately, and the whole pamphlet prose. Statistic: sliding z over offsets."),
    "H234": ("The papers key each other. Additive: t_i = c_i - y_(i+a), y_(i+a) - c_i or c_i + y_(i+a), y = another "
             "paper's numbers at cyclic alignment a (slid), then the DoI lookup with wrap or drop. Indirection: "
             "number n is replaced by the n-th number of B1, B2, B3 or any ordered join of two or three of them, "
             "which is then looked up in the DoI (drop or wrap past the end)."),
    "H237": ("Periodicity of the number distribution: for k = 2-12, Kruskal-Wallis on values, chi-square on "
             "quintile bands and chi-square on digit counts across position mod k (33 tests, each as a z by "
             "Wilson-Hilferty). Null: block shuffles (blocks of 5-25 numbers), which keep the drift. Controls: "
             "synthetic records (bearing <= 90 + distance; degrees, minutes, distance; month, day, year; "
             "bearing, distance, landmark, count), pure and with 30% of entries replaced by the cipher's own "
             "numbers."),
}
H_TITLE = {"H232": "H232(a) relative addressing on the DoI", "H233": "H233 running-key layer on the DoI decode",
           "H234": "H234 the papers keying each other", "H236": "H236 above-range numbers as printer's merges",
           "H237": "H237 periodicity (structured records)"}


def md_part2(lr, note=None):
    cal, b2s, real = lr.get("calibration", {}), lr.get("b2_self_control", []), lr.get("real")
    L = ["# Part 2: ledger rows H232-H237 (coordinator's addition, 2026-12-04)", "",
         "Five hypotheses from `results/hypothesis_ledger.md` (Gaps, 'Added by the strategy review'), tested "
         "under the same rules as part 1: controls and a family-wise null first, thresholds frozen, then the "
         "real ciphers. Targets B1, B1 part 1 = B1[:206], B1 part 2 = B1[206:], B3 (H237 also B2 as a "
         "reference). The per-variant standardization, family maximum and alpha = 0.01 threshold are as in "
         "part 1.", ""]
    if note:
        L += [note, ""]
    L += ["## Method", ""]
    L += [_tbl(["Row", "What is tested", "Variants"],
               [[H_TITLE[f], H_DESC[f], len(h_variants(f, "B1p1" if f == "H234" else "B3"))] for f in H_FAMS] +
               [[H_TITLE["H236"], "Each of part 1's six above-range numbers (positions 3, 8, 33, 153, 170, 171) is read "
                 "as two numbers run together (every split into two numbers 1-1312, no leading zero). Score: "
                 "log-likelihood of the best split minus that of the number being a null, under B1 part 1's "
                 "fitted alphabet-walk model (`beale/b1_fabrication_model.py`: next letter 0.15, same 0.12, "
                 "B2 homophone 0.6). Statistic: the sum over the six. Nulls: (N1) the same positions holding "
                 "random splittable values 1313-2999; (N2) six random in-range part-1 numbers split the same way. "
                 "Control: six known adjacent pairs of part 1 run together.", "1 sum (6 numbers)"]]), ""]
    L += ["## Controls", "", "### Thresholds and power (alpha = 0.01)", ""]
    rows = []
    for f in H_FAMS:
        for t in H_TARGETS:
            e = cal.get(f, {}).get(t)
            if not e:
                continue
            extra = f"; exact arithmetic {e['power_exact_arithmetic']:.2f}" if "power_exact_arithmetic" in e else ""
            rows.append([H_TITLE[f], TARGET_NAMES[t], e["n_null"], e["n_variants_scorable"], e["thr95"], e["thr99"],
                         e.get("n_ctrl", "-"), f"{e['power']:.2f} ({e['power_correct_variant']:.2f}){extra}",
                         e.get("power_alpha0.05", "-"), e.get("status_band", "-")])
    L += [_tbl(["Row", "Cipher", "Null runs", "Variants scored", "T95", "T99", "Controls",
                "Power at T99 (correct)", "Power at T95", "Band"], rows), ""]
    L += ["H232's power is for an encoder who miscounts 1% of numbers (each miscount shifts every later "
          "position); 'exact arithmetic' is the same with no miscounts.", ""]
    L += ["Power by control type:", ""]
    for f in H_FAMS:
        for t in H_TARGETS:
            e = cal.get(f, {}).get(t)
            if e and "power_by_group" in e:
                L.append(f"- {f} {TARGET_NAMES[t]}: " + ", ".join(
                    (f"**{g} {v['power']:.2f}**" if v["power"] < 0.8 else f"{g} {v['power']:.2f}")
                    for g, v in e["power_by_group"].items()))
    L += [""]
    if b2s:
        L += ["### B2 re-encoded under each row (must be recovered)", "",
              _tbl(["Row", "Planted", "Numbers", "z of planted variant", "Best variant", "Letters recovered", "Recovered"],
                   [[r["ledger"], r["variant"], r["length"], r["z_planted_variant"], r["best_variant"],
                     f"{r['accuracy']:.3f}", "yes" if r["recovered"] else "**no**"] for r in b2s]),
              "", "Standardized with B3's null; recovered = planted variant's z above B3's T99 and >= 90% of the "
              "plaintext read back.", ""]
    h = lr.get("H236")
    if h:
        L += ["### H236 (merged numbers): test, null and control", "",
              _tbl(["Position", "Number", "Letters around", "Best split", "Its letters", "Delta (log-lik.)",
                     "p (this number, N1)"],
                   [[r["position"], r["number"], r["context"].replace("_", " ... "), r["best_split"],
                     next(sp["letters"] for sp in r["splits"] if sp["split"] == r["best_split"]), r["delta"],
                     r["p_single_N1"]] for r in h["per_number"]]), "",
              f"- **Sum over the six:** {h['S_real']:.1f}. Null N1 (same positions, random splittable values "
              f"1313-2999): mean {h['N1']['mean']:.1f}, 99th percentile {h['N1']['q99']:.1f}, **p = {h['N1']['p']:.3f}**. "
              f"Null N2 (random in-range numbers split the same way): mean {h['N2']['mean']:.1f}, "
              f"99th percentile {h['N2']['q99']:.1f}, p = {h['N2']['p']:.2f}.",
              f"- **Control:** six known adjacent pairs of part 1 run together ({h['control']['n_sets']} sets) are "
              f"detected at alpha = 0.01 in {h['control']['power_N1_alpha0.01']:.0%} of sets against N1 "
              f"({h['control']['power_N2_alpha0.01']:.0%} against N2); the true split is the best split for "
              f"{h['control']['true_split_recovered']:.0%} of merged numbers. Power is in the 'evidence against' band "
              "for N1 (the walk model predicts letters only loosely).",
              f"- **Value range (no model):** all 11 above-range numbers lie in 1317-2906. Of B1's own adjacent "
              f"in-range pairs whose digits run together into 1313-9999, only {h['value_range']['share_le_2999']:.0%} "
              f"land at or below 2999 ({h['value_range']['n_adjacent_concatenations_1313_9999']} pairs), so 11 random "
              f"merges would all do so with probability {h['value_range']['P_all_11_le_2999_if_random_merges']:.1e}. "
              "At most a few of the 11 can be merges; B2's rate (1 merge in 763) predicts about 0.7 in 520.",
              "- **Part 2's five** (positions 390, 391, 442, 454, 495) cannot be scored with the walk model; their "
              "splits (Beale numbering) are listed in `results/doi_closure.json` (`ledger_rows.H236.part2_variant_readings`).",
              "- **Order of work:** the null definitions and the control were fixed in code before the first run, "
              "but this test computes its real statistic in the same run as its nulls. One correction came "
              "after that run: random values with no valid split were excluded from N1, as the real numbers all "
              "have one. It moved p from 0.761 to 0.766 in the run of 2026-12-04; on the corrected numbering the same "
              "statistic gives 0.765.", ""]
    L += ["## Results", ""]
    if real:
        rows = []
        for f in H_FAMS:
            for t in H_TARGETS + (["B2"] if f == "H237" else []):
                r = real.get(f, {}).get(t)
                e = cal.get(f, {}).get(t)
                if not r:
                    continue
                top = r["top"][0] if r["top"] else {}
                rows.append([H_TITLE[f], TARGET_NAMES.get(t, "B2 (763; reference)"), r["T"], e["thr99"], r["p_familywise"],
                             "**yes**" if r["T"] >= e["thr99"] else "no", top.get("variant", "-"),
                             f"`{top.get('decode_head', '')[:40]}`" if "decode_head" in top else "-"])
        L += [_tbl(["Row", "Cipher", "T real", "T99", "Family-wise p", "Over T99?", "Best variant",
                    "Its decode (first 40)"], rows), ""]
    else:
        L += ["Not scored yet.", ""]
    return L


FAM_DESC = {
    "F1": ("Numbers above the key length are nulls (dropped), wrap mod N, or reflect back from the end; N = 1312 "
           "(Beale) / 1321 (plain).", 6,
           "M5 dropped or wrapped numbers above 1312 under Beale's numbering only, for whole B1 and B3. New: the "
           "plain count (N = 1321), reflection, the B1 parts, and a family-wise threshold."),
    "F2": ("Every n-th number (n = 2-10, every phase) is the message; the rest are nulls.", 108, "not in M5"),
    "F3": ("5-bit groups of a binary feature: parity; above a threshold (scanned over the 20-80% quantiles, "
           "includes the median); decoded letter vowel; decoded letter in n-z; number on a printed marker word. "
           "24- and 26-letter alphabets, both polarities, 5 phases.", 160, "not in M5"),
    "F4": ("First or last k numbers dropped (k = 1-20); a null at every m-th position (m = 2-10, every phase).",
           188, "not in M5 (identity is M5's baseline)"),
    "F5": ("cipher = key position + a[i mod p] (mod N), p = 1-12; offsets solved (LLR shortlist of 128 per class, "
           "exact cyclic bigram DP, quadgram coordinate ascent over all N offsets).", 24,
           "M5: Vigenere on letters and constant offsets of +-30 words only"),
    "F6": ("cipher = key position + a0 + d*i, or + a0 + d*floor(i/10) (rows of ten), mod N; d = +-1..+-10; "
           "a0 slid over all N values.", 80, "not in M5"),
    "F7": ("1885 layout: word n of a fixed page (wrapping in the page, or running on); line*r + word "
           "(r = 10, 12, 14, 16; 0/1-based); word*100 + line; letter n of a fixed page; line*r + letter "
           "(r = 10, 100). (line, word) pairs: structural test.", 69,
           "M5 had the letter stream from word 1 only"),
}


def _tbl(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    out += ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]
    return "\n".join(out)


# Dated notes on regenerated results, printed under the report's title so that `report` keeps them.
CHANGES = [
    "**Regenerated 2026-12-10** on three corrected inputs: Beale's numbering of the Declaration (words 640 and 680), the 1885 layout rebuilt on it, and the pamphlet text checked against the printed pages (four of H233's key texts). With the earlier input files the stored values reproduce bit for bit (every real-cipher statistic and a sample of each kind of null and control block), so the differences come from the inputs. Earlier values: part 1 median p 0.47; F5 p 0.15-0.47, with B1 part 2 at T 2.50 against 3.70; F6 p 0.12-0.85; F7 p 0.39-0.71; F5 power on B1 part 1 0.99 (its p = 11 plants 9 of 10, now 7 of 10); H232 p 0.32-0.75; H234 p 0.04-0.80, with B3 at T 3.23; H236 p 0.77, and 35% against N2. Thresholds moved by at most 0.14 (H232 on B1, 3.83 to 3.97). No real score reaches its threshold, as frozen on 2026-12-04 or as regenerated; the closest are H234 on B3 (3.24 against 3.74) and F2 on B1 (3.14 against 3.82). F5 moved most because its offset solve is a local search: on B1 part 2 the earlier p = 7 offsets still score -5.65 on the corrected numbering, where the new solve stops at -5.80. No band and no conclusion changes.",
]


def write_md(status_line, bottom_line=None, results_note=None, part2_note=None):
    d = json.loads(RES_JSON.read_text())
    cal, b2s, real = d.get("calibration", {}), d.get("b2_self_control", {}), d.get("real")
    st, bes = d["structural"], d["bacon_english_share1"]
    L = [status_line, "", "# M8.3 DoI-family closure batch", ""]
    for note in CHANGES:
        L += [note, ""]
    L += ["## Bottom line", ""]
    L += [bottom_line or ("Thresholds and control power below were frozen before any real cipher was scored. "
                          "Results: pending."), ""]
    L += ["## Method", "",
          "**Targets.** B1 (520 numbers), B1 part 1 = B1[:206], B1 part 2 = B1[206:] (314) and B3 (618), plus "
          "B1[207:] as a check on the part boundary. **Numberings.** Beale's printed numbering "
          "(`data/derived/doi_beale.json`, key length N = 1312, his 811 -> y and 1005 -> x conventions kept) and "
          "the plain running count of printed tokens (`beale.doi.numbering(\"sequential\")`, N = 1321). "
          "B1 has 11 numbers above 1312 and 10 above 1321; B3 has none above 975.", "",
          _tbl(["Family", "What is read", "Variants", "Beyond M5"],
               [[f"{f} {FAM_NAMES[f]}", FAM_DESC[f][0], len(VARS[f]), FAM_DESC[f][2]] for f in FAMS]), "",
          "**Statistic.** Each variant turns the cipher into letters (undefined letters dropped, as in M5) and is "
          "scored by the mean quadgram log10-probability (M5's score; English about -4.15, DoI noise about -6.7). "
          "F5 scores the best decode after solving the offsets; F6 scores (best - mean) / sd over all start "
          "offsets a0 (M6-style sliding z). Every variant's score is standardized against "
          "order-shuffled copies of the same cipher (M5's shuffled-null z), tail-matched: z = 2.576 (x - median) / "
          "(q99.5 - median), so each variant's own 99.5th null percentile sits at z = 2.576 (for a Gaussian null "
          "this is the usual z; it stops a few short, skewed decodes - Bacon on marker words - from dominating "
          "the maximum). A family's statistic T is the maximum over all its variants and both numberings. Null "
          "rows are cross-fitted (each half of the shuffles standardized with the other half's parameters).", "",
          "**Family-wise threshold.** The whole family is rerun on order-shuffled copies of the cipher "
          f"(2,000 shuffles; F5 1,000). The threshold is the 99th percentile of T (alpha = {ALPHA}, the acceptance "
          "rule's family-wise level); the 95th is shown for comparison with older reports. Each "
          "(family, cipher) cell is its own family; across the 7 x 4 main cells about 0.3 false alarms are "
          "expected under the global null, so any cell over its threshold must also pass the acceptance "
          "rule's held-out-halves test (A2) before it means anything.", "",
          "**Positive controls.** Random passages of the period English corpus are encoded with a B2-like "
          "encoder under the planted variant, at the target's exact length: homophone of rank r chosen with "
          f"weight exp(-{GAMMA} r) (B2's mean homophone rank is 5.4), marker words weighted x{MU} (B2 uses 17% "
          f"marker words), {ERR:.0%} of numbers off by one. Nulls inserted by a variant are drawn from the target "
          "cipher's own numbers. A control counts as found when its T reaches the target's threshold; "
          "'(correct)' also requires the best variant to be the planted one or an equivalent reading. "
          "Sub-variants are planted in rotation (e.g. each n of F2, each p of F5). Status bands follow "
          "`results/acceptance_rule.md` section C: found >= 80% closed, 50-80% evidence against, < 50% too weak.", "",
          "**B2 self-control.** B2's own numbers (its true words; renumbered by word identity for the plain count) "
          "re-encoded under representative variants of every family; for the Baconian and letter-count readings, "
          "B2's plaintext is re-encoded. It must give back B2's plaintext.", ""]
    L += ["## Controls", "", "### Family-wise thresholds (T at alpha = 0.01) and power", ""]
    rows = []
    for f in FAMS:
        for t in TARGETS:
            e = cal.get(f, {}).get(t)
            if not e:
                continue
            rows.append([f"{f} {FAM_NAMES[f]}", TARGET_NAMES[t], e["n_null"], e["n_variants_scorable"],
                         e["thr95"], e["thr99"], e.get("n_ctrl", "-"),
                         f"{e['power']:.2f} ({e['power_correct_variant']:.2f})" if "power" in e else "-",
                         e.get("power_alpha0.05", "-"), e.get("status_band", "-")])
    L += [_tbl(["Family", "Cipher", "Null shuffles", "Variants scored", "T95", "T99", "Controls",
                "Power at T99 (correct)", "Power at T95", "Band"], rows), ""]
    if all(_p("null", "F5", t).exists() for t in TARGETS[:4]):
        L += ["### F5: how much the offset solve fits noise, per period (Beale numbering)", "",
              "Mean quadgram score of the best solve on shuffled ciphers (mean +- sd), and on the real cipher once "
              "scored. More free offsets fit noise better, which is why each period is standardized by its own "
              "null before the family maximum is taken.", ""]
        rows = []
        for t in TARGETS[:4]:
            X = np.load(_p("null", "F5", t))
            R = np.load(_p("real", "F5", t)) if _p("real", "F5", t).exists() else None
            rows.append([TARGET_NAMES[t]] + [f"{X[:, p - 1].mean():.2f}+-{X[:, p - 1].std():.2f}" +
                                             (f" ({R[p - 1]:.2f})" if R is not None else "")
                                             for p in (1, 2, 4, 6, 8, 10, 12)])
        L += [_tbl(["Cipher"] + [f"p={p}" for p in (1, 2, 4, 6, 8, 10, 12)], rows), "",
              "For scale: English scores about -4.15; B2-like English through a planted p = 12 additive is "
              "recovered at about -4.1 to -4.6.", ""]
    L += ["### Power by sub-variant (at T99; groups below 0.8 in bold)", ""]
    for f in FAMS:
        parts = []
        for t in TARGETS:
            e = cal.get(f, {}).get(t)
            if not e or "power_by_group" not in e:
                continue
            gs = ", ".join((f"**{g} {v['power']:.2f}**" if v["power"] < 0.8 else f"{g} {v['power']:.2f}")
                           for g, v in e["power_by_group"].items())
            parts.append(f"  - {TARGET_NAMES[t]}: {gs}")
        if parts:
            L += [f"- **{f} {FAM_NAMES[f]}**"] + parts
    L += ["", "### B2 re-encoded under each family (must be recovered)", ""]
    rows = []
    for f in FAMS:
        for r in b2s.get(f, []):
            rows.append([f, r["variant"], r["length"], r["z_planted_variant"], r["T"], r["best_variant"],
                         f"{r['accuracy']:.3f}", "yes" if r["recovered"] else "**no**"])
    L += [_tbl(["Family", "Planted variant", "Numbers", "z of planted variant", "T", "Best variant",
                "Letters recovered", "Recovered"], rows), "",
          "z and T use B3's null standardization; 'recovered' = planted variant's z above B3's T99 and >= 90% of "
          "B2's plaintext read back (B2 itself reads 759/763 = 0.995 under Beale's numbering, 0.978 when its "
          "words are renumbered by the plain count).", ""]
    L += ["### Structural tests (no decoding needed)", "",
          "- **(line, word) pairs of numbers.** For any pair reading, the word field (one phase) must be <= 16 "
          "(no printed line holds more than 16 words) and the line field <= 122. Share of numbers <= 16 in either "
          "phase: " + "; ".join(f"{TARGET_NAMES[t].split(' (')[0]} {st[t]['pair_phase0_share_le16']:.2f} / "
                                 f"{st[t]['pair_phase1_share_le16']:.2f}" for t in TARGETS) +
          ". At most " + ", ".join(f"{st[t]['pairs_decodable_max_over_numbering_order_phase']} of "
                                   f"{st[t]['pairs_total']}" for t in TARGETS) +
          " pairs point inside the page under any numbering, order or phase. A pair cipher is ruled out "
          "(a B2-like pair encoding has every word field <= 16). Page-line-word triples are ruled out the same "
          "way: only " + ", ".join(f"{st[t]['share_in_17_20']:.1%}" for t in TARGETS) +
          " of numbers are page numbers 17-20.",
          f"- **Bacon on marker words.** English Bacon codes have {bes['26']:.0%} 1-bits (26 letters) or "
          f"{bes['24']:.0%} (24 letters), and 1 minus that with the other polarity, so a Bacon cipher in marker "
          "words needs 36-64% of its numbers on marker words. Observed (Beale / plain numbering): " +
          "; ".join(f"{TARGET_NAMES[t].split(' (')[0]} {st[t]['bacon_share1_marker:beale']:.0%} / "
                    f"{st[t]['bacon_share1_marker:plain']:.0%}" for t in TARGETS) +
          ". Ruled out for every cipher regardless of decoding power. The other features' 1-bit shares "
          "(parity, vowel, n-z) fall inside or near the English range and are left to the decoding test.", ""]
    L += ["## Results", ""]
    if real:
        rows = []
        for f in FAMS:
            for t in TARGETS:
                r = real.get(f, {}).get(t)
                e = cal.get(f, {}).get(t)
                if not r:
                    continue
                top = r["top"][0] if r["top"] else {}
                rows.append([f"{f} {FAM_NAMES[f]}", TARGET_NAMES[t], r["T"], e["thr99"], r["p_familywise"],
                             "**yes**" if r["T"] >= e["thr99"] else "no", top.get("variant", "-"),
                             f"`{top.get('decode_head', '')[:40]}`"])
        L += [_tbl(["Family", "Cipher", "T real", "T99", "Family-wise p", "Over T99?", "Best variant",
                    "Its decode (first 40)"], rows), ""]
        L += [results_note or "", ""]
    else:
        L += ["Not scored yet.", ""]
    if "ledger_rows" in d:
        L += md_part2(d["ledger_rows"], part2_note)
    L += ["## Coverage", "",
          "- **Ciphers:** B1, B1[:206], B1[206:], B3; B1[207:] as a boundary check.",
          "- **Key:** the Declaration as printed in the 1885 pamphlet, under Beale's printed numbering (N = 1312) "
          "and the plain running count (N = 1321). Other editions and other key texts are not covered here "
          "(M6 / M8.6 cover them).",
          "- **Families and parameter ranges:** exactly the variants in the method table. F5 searches all N "
          "offsets per class for p <= 12 with wrap-around; F6 all a0 with d in +-1..+-10. F3 reads bits in "
          "cipher order, MSB first. F7 assigns a word to the printed line it starts on and counts letters of "
          "words in that line or page; hyphenated words broken across lines are not split.",
          "- **Detection model:** a decode must be English-like over the whole target (mean quadgram). "
          "Mixtures (some numbers read one way, some another) beyond those listed are not covered. Controls "
          "assume B2-like accuracy (1% of numbers off by one); M6 covers noisier encoders.",
          "- **Not repeated:** M5's 69 letter readings x 6 classical second layers.",
          "- **Part 2 (H232-H237):** H232 on the DoI only (part (b), relative addressing in an unknown book, is "
          "not done here); H233 with the 16 local key streams listed; H234 with the three papers as printed "
          "(B2 emended); H236 on part 1 only (part 2's five splits listed as variant readings); H237 for "
          "k = 2-12 on values, quintile bands and digit counts.", ""]
    L += ["## How to reproduce", "", "```bash",
          "NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.doi_closure all         # nulls, controls, B2 self, thresholds (~1 h)",
          "NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.doi_closure score       # real ciphers (needs thresholds)",
          "NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.doi_closure hcal        # part 2: nulls, controls, B2 self (~2 h)",
          "NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.doi_closure hthresholds # part 2 thresholds + H236",
          "NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.doi_closure hscore      # part 2 real ciphers",
          "NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.doi_closure report      # rewrite this file from the JSON",
          "```", "",
          "Arrays: `data/derived/doi_closure/` (`null_*`, `ctrl_*`, `real_*`, `b2self_*`, and `hnull_*`, `hctrl_*`, "
          "`hreal_*`, `hb2self.json`, `h236.json` for part 2; each step skips saved work, so an interrupted run "
          "resumes). The thresholds as frozen before scoring: "
          "`data/derived/doi_closure/preregistered_thresholds.{md,json}` (part 1) and "
          "`preregistered_thresholds_part2.{md,json}` (part 2). Numbers: `results/doi_closure.json`. "
          "Code: `beale/doi_closure.py`.",
          ""]
    RES_MD.write_text("\n".join(L))


# =============================================================================== report texts (written after scoring)
BOTTOM_PART1 = "**Part 1 (the seven M8.3 families): nothing.** None of the seven Declaration-based readings turns B1, B1 part 1, B1 part 2 or B3 into English, under Beale's numbering or the plain count. The readings are: above-range nulls, decimation, Baconian bits, positional nulls, periodic additives, progressive additives, and page or line counting on the 1885 layout. All 28 (family, cipher) cells sit inside their shuffled nulls: family-wise p from 0.11 to 0.995, median 0.48, with none near the alpha = 0.01 threshold. The B1[207:] boundary check agrees. The tests had the power to see a real message. English encoded the way B2 was encoded, then put through each variant at the cipher's own length, was found 85-100% of the time at the same thresholds (most cells 100%), and B2 itself came back (94-99.5% of its letters) under every one of 25 re-encodings. Each family is therefore **closed** for each cipher under the acceptance rule (control found >= 80%), over the coverage stated below. The weakest sub-case is Bacon on marker words in the 206-number part 1 (45-50% power). It is ruled out separately: a marker-word Bacon cipher needs 36-64% of its numbers on marker words, and these ciphers have 8-17%. (line, word) number pairs are ruled out the same way: at most 15 of the 309 pairs in any cipher even point inside the printed page."
RESULTS_NOTE_PART1 = "**No cell crosses its threshold**; the best real T in every family is at or below its null's typical maximum (null T means 0.5-3.4). The top decodes are DoI-initial noise ('tdwaitabipwataconpcthu...', 'tottidplafhtuabcrtaat...'). The highest raw score among the solved readings is F5 on B1 part 1 (p = 6, plain count): -5.42, against -5.67 +- 0.10 for the same solve on shuffles (z = 2.6, family-wise p = 0.16) and about -4.2 for English: six free offsets fitting noise. Full top-5 decodes per cell are in `results/doi_closure.json` (`real`)."
BOTTOM_PART2 = (
    "**Part 2 (ledger rows H232-H237, added by the coordinator): nothing either.** Every row was calibrated "
    "the same way: controls, then a family-wise null, then thresholds frozen, then the real ciphers. None "
    "reaches its alpha = 0.01 threshold on B1, B1 part 1, B1 part 2 or B3:\n"
    "- **H232(a) relative addressing on the DoI** (each number counts on or back from the previous position, "
    "Beale / plain words or letters, with or without slip tolerance): p = 0.31-0.75. Control power 1.0 even when "
    "the encoder miscounts 1% of numbers. **Closed** on the DoI. Part (b), an unknown book, is not done here.\n"
    "- **H233 running key on the DoI decode** (16 local key streams: the DoI, B2's plaintext, the narrator, "
    "Morriss, each Beale letter and the whole pamphlet, as letters and as word initials; Vigenere, Beaufort "
    "and variant Beaufort; every offset): p = 0.38-0.99. Power 1.0. **Closed** for those keys.\n"
    "- **H234 papers keying each other** (another paper's numbers added or subtracted at every alignment; or "
    "number n pointing into another paper or a join of papers): p = 0.04-0.81. Power 1.0. **Closed.** The "
    "lowest, B3 at p = 0.04 (T 3.24 against T99 3.74), is a tail of the alignment search: its decode reads "
    "279 of 618 letters at -6.34, DoI-noise level, and about 0.6 of the 16 cells would reach p <= 0.04 by "
    "chance.\n"
    "- **H236 above-range numbers as printer's merges:** splitting part 1's six makes the alphabet walk no more "
    "regular than splitting random values (p = 0.76; control power 0.58, so **evidence against**). "
    "Independently, all 11 lie in 1317-2906, while only 29% of B1's own adjacent pairs run together land "
    "that low (P = 1.3e-6 for 11 merges). At most a few can be merges; B2's rate predicts about 0.7.\n"
    "- **H237 periodicity** (distribution against position mod k, k = 2-12, against drift-keeping block "
    "shuffles): p = 0.35-0.96; B2's reference p = 0.42. Power 1.0 for record sequences, even with 30% "
    "noise. **Closed:** no fixed-period structured-record reading fits.")
PART2_NOTE = (
    "Not done here: H232(b), relative addressing in an unknown book. It needs a new gather inside the "
    "corpus scan, which belongs with the key-scan workstreams (M6 / M8.2).")


def final_report():
    d = json.loads(RES_JSON.read_text())
    done = bool(d.get("real")) and d.get("ledger_rows", {}).get("status") == "done"
    bl = BOTTOM_PART1 + ("\n\n" + BOTTOM_PART2 if BOTTOM_PART2 else "")
    write_md(f"Status: {'done' if done else 'running'} (2026-12-04)", bl, RESULTS_NOTE_PART1, PART2_NOTE)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["null", "ctrl", "b2self", "thresholds", "score", "report", "all",
                                     "hcal", "hthresholds", "hscore"])
    ap.add_argument("--fams", default=",".join(FAMS))
    ap.add_argument("--targets", default=",".join(TARGETS))
    a = ap.parse_args()
    fams, tgts = a.fams.split(","), a.targets.split(",")
    OUT.mkdir(parents=True, exist_ok=True)
    if a.step in ("null", "all"):
        for fam in sorted(fams, key=lambda f: f in ("F5", "F6")):     # cheap families first
            for tgt in tgts:
                run_null(fam, tgt)
    if a.step in ("ctrl", "all"):
        for fam in sorted(fams, key=lambda f: f in ("F5", "F6")):
            for tgt in tgts:
                run_ctrl(fam, tgt)
    if a.step in ("b2self", "all"):
        for fam in fams:
            run_b2self(fam)
    if a.step in ("thresholds", "all"):
        thresholds()
        print(json.dumps(json.loads(RES_JSON.read_text())["calibration"], indent=1)[:4000])
    if a.step == "hcal":          # part 2: nulls, controls and B2 self-controls for H232-H237
        hf = [f for f in ("H237", "H234", "H232", "H233") if f in a.fams.split(",")] if a.fams != ",".join(FAMS) \
            else ["H237", "H234", "H232", "H233"]
        ht = [t for t in tgts if t in H_TARGETS] + (["B2"] if "H237" in hf else [])
        for fam in hf:
            for tgt in ht:
                if tgt == "B2" and fam != "H237":
                    continue
                h_run_null(fam, tgt)
                if tgt != "B2":
                    h_run_ctrl(fam, tgt)
        h_b2self()
    if a.step == "hthresholds":
        hcal = h_calibration()
        d = json.loads(RES_JSON.read_text())
        d["ledger_rows"] = {"calibration": hcal, "b2_self_control": h_b2self_summary(hcal), "H236": h236(),
                            "status": "thresholds frozen; real ciphers not scored"}
        RES_JSON.write_text(json.dumps(d, indent=1))
        print(json.dumps(hcal, indent=1)[:3000])
    if a.step == "hscore":
        d = json.loads(RES_JSON.read_text())
        assert "ledger_rows" in d, "run hthresholds first"
        d["ledger_rows"]["real"] = h_score()
        d["ledger_rows"]["status"] = "done"
        RES_JSON.write_text(json.dumps(d, indent=1))
    if a.step == "report":
        final_report()
    if a.step == "score":
        d = json.loads(RES_JSON.read_text())
        assert "calibration" in d, "run thresholds first"
        real = score_real()
        write_json(real=real, status="done")
