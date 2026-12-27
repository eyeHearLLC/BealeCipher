"""M8.16 / H031 (+ H126 on the DoI key): classical second layers on the DoI decode that M5 did not try.

Each solver takes a letter string t (int64, 0..25: the DoI word-initial decode of the numbers, numbers
with no word dropped) and returns the best mean quadgram log10-prob it can reach (M5's score; English
about -4.15 on the training corpus, -4.3..-4.5 on held-out prose; DoI noise about -6.7).

Layers (cipher letters c, plaintext p, key k; all mod 26):
  ctak   ciphertext autokey, primer length k = 1..25: Vigenere c_i = p_i + c_{i-k}, Beaufort c_i = c_{i-k} - p_i,
         variant Beaufort c_i = p_i - c_{i-k}. Exhaustive (the primer only affects the first k letters,
         which are not scored).
  ptak   plaintext autokey, the same three kinds with p_{i-k} in place of c_{i-k}. Each primer letter
         fixes one residue chain, so the primer is solved by coordinate ascent (unigram start per chain,
         then 26 values per chain with quadgram rescoring, restarts). A wrong cipher letter (a DoI slip,
         or a z, which no DoI word starts with) corrupts the rest of its chain, so two variants:
         ptakS, k = 1..7, chains re-anchored every 60 letters (each segment gets its own primer);
         ptakL, k = 8..20, one chain per residue.
  hill   Hill 2x2 over digraphs (alignment 0 and 1). Decryption rows (a, b) are ranked by the English
         unigram log-likelihood of the letters they produce; every invertible pair of the top 40 rows
         is scored by quadgrams.
  rail   rail fence, 2..10 rails, every starting phase of the zig-zag (2(r-1) phases).
  col    keyed columnar transposition, widths 9..12 (M5 did widths 2..8 exhaustively): columns read
         off in key order, top to bottom; uneven last row handled. Annealing over the column order.
  alt    keyed columnar with alternating column direction (a keyed boustrophedon route), widths 2..12:
         the j-th column read is read downwards if j is even, upwards if j is odd. Exhaustive for
         widths <= 7, annealing above.
  block  keyed block (periodic) permutation, period 2..12: every block of w letters permuted by the
         same key. Exhaustive for w <= 7, annealing above.
  pf     Playfair (I = J), 5x5 square by iterated simulated annealing (8 rounds x 40k moves, each round
         restarted from the best square after 4 random swaps); digraph alignment 0; a doubled letter inside
         a digraph (impossible in true Playfair ciphertext) is decrypted by the same-row rule.
"""
import numpy as np
from numba import njit, prange

from beale.m816_common import LOG_ENG1, P4

KMAX_CTAK, KMAX_PTAK = 25, 20
COL_W = (9, 10, 11, 12)
ALT_W = tuple(range(2, 13))
BLOCK_W = tuple(range(2, 13))
EXH_MAX = 8
PTAK_SEG = 60
GROUPS = ["pf", "ptakS", "ptakL", "ctak", "hill", "rail", "col", "alt", "block"]
GROUP_NAMES = {"pf": "Playfair", "ptakS": "plaintext autokey, primer k = 1-7 (chain re-anchored every 60 letters)",
               "ptakL": "plaintext autokey, primer k = 8-20 (one chain per residue)",
               "ctak": "ciphertext autokey (Vig/Beau/var-Beau, k<=25)", "hill": "Hill 2x2 (both alignments)",
               "rail": "rail fence (2-10 rails, all phases)", "col": "keyed columnar, widths 9-12",
               "alt": "keyed columnar, alternating column direction, widths 2-12",
               "block": "keyed block permutation, period 2-12"}


@njit(cache=True)
def qsum(t, n, p4):
    s = 0.0
    for i in range(n - 3):
        s += p4[((t[i] * 26 + t[i + 1]) * 26 + t[i + 2]) * 26 + t[i + 3]]
    return s


@njit(cache=True)
def qmean(t, n, p4):
    if n < 4:
        return -9.0
    return qsum(t, n, p4) / (n - 3)


# ======================================================================== autokey
@njit(cache=True)
def ctak_best(t, kmax, p4):
    n = len(t)
    out = np.empty(n, np.int64)
    best, bk, bkind = -99.0, 0, 0
    for kind in range(3):
        for k in range(1, kmax + 1):
            m = 0
            for i in range(k, n):
                a, b = t[i], t[i - k]
                if kind == 0:
                    out[m] = (a - b) % 26
                elif kind == 1:
                    out[m] = (b - a) % 26
                else:
                    out[m] = (a + b) % 26
                m += 1
            s = qmean(out, m, p4)
            if s > best:
                best, bk, bkind = s, k, kind
    return best, bkind, bk


@njit(cache=True)
def _ptak_seg_dec(t, K, k, kind, a, b, out):
    """Decrypt t[a:b] as one plaintext-autokey segment whose primer is K[0:k] (the k plaintext letters
    before position a). Re-anchoring each segment stops one wrong letter (a DoI slip) from corrupting the
    rest of its chain."""
    for i in range(a, b):
        prev = K[i - a] if i - k < a else out[i - k]
        if kind == 0:
            out[i] = (t[i] - prev) % 26
        elif kind == 1:
            out[i] = (prev - t[i]) % 26
        else:
            out[i] = (t[i] + prev) % 26


@njit(cache=True)
def _wsum(out, a, b, n, p4):
    s = 0.0
    lo = a - 3 if a >= 3 else 0
    hi = b if b <= n - 3 else n - 3
    for i in range(lo, hi):
        s += p4[((out[i] * 26 + out[i + 1]) * 26 + out[i + 2]) * 26 + out[i + 3]]
    return s


@njit(cache=True)
def ptak_seg_best(t, kmin, kmax, seg, p4, logeng, restarts, sweeps, seed):
    """Plaintext autokey with the chain re-anchored every `seg` letters (each segment has its own
    k-letter primer, solved by coordinate ascent on the quadgram score of its window)."""
    np.random.seed(seed)
    n = len(t)
    out = np.empty(n, np.int64)
    bestout = np.empty(n, np.int64)
    nseg = (n + seg - 1) // seg
    Ks = np.zeros((nseg, kmax), np.int64)
    best, bk, bkind = -99.0, 0, 0
    for kind in range(3):
        for k in range(kmin, kmax + 1):
            for r in range(restarts):
                for g in range(nseg):
                    a, b = g * seg, min(n, (g + 1) * seg)
                    for j in range(k):
                        if r == 0 and a + j < b:  # unigram start: each chain on its own
                            bv, bs = 0, -1e18
                            for v in range(26):
                                prev = v
                                s = 0.0
                                for i in range(a + j, b, k):
                                    if kind == 0:
                                        x = (t[i] - prev) % 26
                                    elif kind == 1:
                                        x = (prev - t[i]) % 26
                                    else:
                                        x = (t[i] + prev) % 26
                                    s += logeng[x]
                                    prev = x
                                if s > bs:
                                    bv, bs = v, s
                            Ks[g, j] = bv
                        else:
                            Ks[g, j] = np.random.randint(26)
                    _ptak_seg_dec(t, Ks[g], k, kind, a, b, out)
                for sw in range(sweeps):
                    changed = False
                    for g in range(nseg):
                        a, b = g * seg, min(n, (g + 1) * seg)
                        for j in range(k):
                            keep = Ks[g, j]
                            _ptak_seg_dec(t, Ks[g], k, kind, a, b, out)
                            bs = _wsum(out, a, b, n, p4)
                            bv = keep
                            for v in range(26):
                                if v == keep:
                                    continue
                                Ks[g, j] = v
                                _ptak_seg_dec(t, Ks[g], k, kind, a, b, out)
                                s = _wsum(out, a, b, n, p4)
                                if s > bs:
                                    bv, bs = v, s
                            Ks[g, j] = bv
                            _ptak_seg_dec(t, Ks[g], k, kind, a, b, out)
                            if bv != keep:
                                changed = True
                    if not changed:
                        break
                cur = qmean(out, n, p4)
                if cur > best:
                    best, bk, bkind = cur, k, kind
                    bestout[:] = out
    return best, bkind, bk


# ======================================================================== Hill 2x2
@njit(cache=True)
def _gcd(a, b):
    while b:
        a, b = b, a % b
    return a


@njit(cache=True)
def hill_best(t, p4, logeng, M):
    best, binfo = -99.0, 0
    for off in range(2):
        m = (len(t) - off) // 2
        if m < 4:
            continue
        x = t[off:off + 2 * m:2]
        y = t[off + 1:off + 2 * m:2]
        rs = np.empty(676)
        for a in range(26):
            for b in range(26):
                s = 0.0
                for i in range(m):
                    s += logeng[(a * x[i] + b * y[i]) % 26]
                rs[a * 26 + b] = s
        top = np.argsort(-rs)[:M]
        out = np.empty(2 * m, np.int64)
        for u in range(M):
            a1, b1 = top[u] // 26, top[u] % 26
            for v in range(M):
                a2, b2 = top[v] // 26, top[v] % 26
                det = (a1 * b2 - b1 * a2) % 26
                if _gcd(det, 26) != 1:
                    continue
                for i in range(m):
                    out[2 * i] = (a1 * x[i] + b1 * y[i]) % 26
                    out[2 * i + 1] = (a2 * x[i] + b2 * y[i]) % 26
                s = qmean(out, 2 * m, p4)
                if s > best:
                    best, binfo = s, off * 1000000 + top[u] * 1000 + top[v]
    return best, binfo


# ======================================================================== rail fence
@njit(cache=True)
def rail_order(n, r, o):
    """order[j] = plaintext index written at cipher position j."""
    cyc = 2 * (r - 1)
    rail = np.empty(n, np.int64)
    for i in range(n):
        ph = (i + o) % cyc
        rail[i] = ph if ph < r else cyc - ph
    order = np.empty(n, np.int64)
    m = 0
    for q in range(r):
        for i in range(n):
            if rail[i] == q:
                order[m] = i
                m += 1
    return order


@njit(cache=True)
def rail_best(t, p4, rmax):
    n = len(t)
    out = np.empty(n, np.int64)
    best, bi = -99.0, 0
    for r in range(2, rmax + 1):
        for o in range(2 * (r - 1)):
            order = rail_order(n, r, o)
            for j in range(n):
                out[order[j]] = t[j]
            s = qmean(out, n, p4)
            if s > best:
                best, bi = s, r * 100 + o
    return best, bi


# ======================================================================== keyed routes
@njit(cache=True)
def route_dec(t, perm, w, mode, out):
    """mode 0: keyed columnar; 1: keyed columnar, alternating column direction; 2: block permutation.
    perm[j] = the plaintext column (or in-block position) that cipher column j (block slot j) holds."""
    n = len(t)
    if mode == 2:
        nb = n // w
        for b in range(nb):
            for k in range(w):
                out[b * w + perm[k]] = t[b * w + k]
        for i in range(nb * w, n):
            out[i] = t[i]
        return
    rows = (n + w - 1) // w
    full = n % w
    start = np.zeros(w, np.int64)
    ln = np.zeros(w, np.int64)
    up = np.zeros(w, np.int64)
    acc = 0
    for j in range(w):
        c = perm[j]
        L = rows if (full == 0 or c < full) else rows - 1
        start[c] = acc
        ln[c] = L
        up[c] = (j % 2) if mode == 1 else 0
        acc += L
    for r in range(rows):
        for c in range(w):
            idx = r * w + c
            if idx < n:
                rr = r if up[c] == 0 else ln[c] - 1 - r
                out[idx] = t[start[c] + rr]


@njit(cache=True)
def _next_perm(a):
    n = len(a)
    i = n - 2
    while i >= 0 and a[i] >= a[i + 1]:
        i -= 1
    if i < 0:
        return False
    j = n - 1
    while a[j] <= a[i]:
        j -= 1
    a[i], a[j] = a[j], a[i]
    a[i + 1:] = a[i + 1:][::-1]
    return True


@njit(cache=True)
def route_exh(t, w, mode, p4):
    n = len(t)
    out = np.empty(n, np.int64)
    perm = np.arange(w)
    best = -99.0
    while True:
        route_dec(t, perm, w, mode, out)
        s = qmean(out, n, p4)
        if s > best:
            best = s
        if not _next_perm(perm):
            break
    return best


@njit(cache=True)
def route_anneal(t, w, mode, p4, restarts, iters, t0, seed):
    np.random.seed(seed)
    n = len(t)
    out = np.empty(n, np.int64)
    best = -99.0
    for r in range(restarts):
        perm = np.random.permutation(w)
        route_dec(t, perm, w, mode, out)
        cur = qmean(out, n, p4)
        if cur > best:
            best = cur
        for it in range(iters):
            T = t0 * (1.0 - it / iters) + 1e-6
            a = np.random.randint(w)
            b = np.random.randint(w)
            if a == b:
                continue
            cand = perm.copy()
            if np.random.random() < 0.6:
                cand[a], cand[b] = cand[b], cand[a]
            else:  # move element a to position b
                v = cand[a]
                if a < b:
                    cand[a:b] = perm[a + 1:b + 1]
                else:
                    cand[b + 1:a + 1] = perm[b:a]
                cand[b] = v
            route_dec(t, cand, w, mode, out)
            s = qmean(out, n, p4)
            if s >= cur or np.random.random() < np.exp((s - cur) / T):
                perm = cand
                cur = s
                if cur > best:
                    best = cur
    return best


ROUTE = dict(restarts=6, iters=8000, t0=0.04)


@njit(cache=True)
def route_best(t, mode, wlo, whi, seed, restarts, iters, t0, p4):
    best, bw = -99.0, 0
    for w in range(wlo, whi + 1):
        if len(t) < 3 * w:
            continue
        if w <= EXH_MAX:
            s = route_exh(t, w, mode, p4)
        else:
            s = route_anneal(t, w, mode, p4, restarts, iters, t0, seed + w)
        if s > best:
            best, bw = s, w
    return best, bw


# ======================================================================== Playfair
@njit(cache=True)
def _to25(L):
    if L == 9:
        L = 8
    return L if L < 9 else L - 1


@njit(cache=True)
def _to26(x):
    return x if x < 9 else x + 1


@njit(cache=True)
def pf_dec(t25, sq, pos, out):
    m = len(t25) // 2
    for i in range(m):
        a, b = t25[2 * i], t25[2 * i + 1]
        pa, pb = pos[a], pos[b]
        ra, ca, rb, cb = pa // 5, pa % 5, pb // 5, pb % 5
        if ra == rb:
            x, y = sq[ra * 5 + (ca + 4) % 5], sq[rb * 5 + (cb + 4) % 5]
        elif ca == cb:
            x, y = sq[((ra + 4) % 5) * 5 + ca], sq[((rb + 4) % 5) * 5 + cb]
        else:
            x, y = sq[ra * 5 + cb], sq[rb * 5 + ca]
        out[2 * i] = _to26(x)
        out[2 * i + 1] = _to26(y)


@njit(cache=True)
def pf_anneal(t, p4, restarts, iters, t0, seed):
    np.random.seed(seed)
    n = (len(t) // 2) * 2
    t25 = np.empty(n, np.int64)
    for i in range(n):
        t25[i] = _to25(t[i])
    out = np.empty(n, np.int64)
    best = -1e18
    for r in range(restarts):
        sq = np.random.permutation(25)
        pos = np.empty(25, np.int64)
        for c in range(25):
            pos[sq[c]] = c
        pf_dec(t25, sq, pos, out)
        cur = qsum(out, n, p4)
        if cur > best:
            best = cur
        for it in range(iters):
            T = t0 * (1.0 - it / iters) + 1e-3
            cand = sq.copy()
            u = np.random.random()
            if u < 0.9:
                a = np.random.randint(25)
                b = np.random.randint(25)
                cand[a], cand[b] = cand[b], cand[a]
            elif u < 0.95:
                a = np.random.randint(5)
                b = np.random.randint(5)
                for c in range(5):
                    cand[a * 5 + c], cand[b * 5 + c] = sq[b * 5 + c], sq[a * 5 + c]
            else:
                a = np.random.randint(5)
                b = np.random.randint(5)
                for c in range(5):
                    cand[c * 5 + a], cand[c * 5 + b] = sq[c * 5 + b], sq[c * 5 + a]
            for c in range(25):
                pos[cand[c]] = c
            pf_dec(t25, cand, pos, out)
            s = qsum(out, n, p4)
            if s >= cur or np.random.random() < np.exp((s - cur) / T):
                sq = cand
                cur = s
                if cur > best:
                    best = cur
            else:
                for c in range(25):
                    pos[sq[c]] = c
    return best / (n - 3)


@njit(cache=True)
def pf_ils(t, p4, rounds, iters, t0, kick, seed):
    """Iterated annealing: round 0 starts from a random square, every later round from the best square
    so far after `kick` random swaps, with the temperature schedule restarted (T0 -> 0 linearly).
    Moves: swap two cells (90%), swap two rows, swap two columns. Score: summed quadgram log10-prob."""
    np.random.seed(seed)
    n = (len(t) // 2) * 2
    t25 = np.empty(n, np.int64)
    for i in range(n):
        t25[i] = _to25(t[i])
    out = np.empty(n, np.int64)
    pos = np.empty(25, np.int64)
    best = -1e18
    bsq = np.random.permutation(25)
    for r in range(rounds):
        if r == 0:
            sq = bsq.copy()
        else:
            sq = bsq.copy()
            for _ in range(kick):
                a = np.random.randint(25)
                b = np.random.randint(25)
                sq[a], sq[b] = sq[b], sq[a]
        for c in range(25):
            pos[sq[c]] = c
        pf_dec(t25, sq, pos, out)
        cur = qsum(out, n, p4)
        if cur > best:
            best = cur
            bsq = sq.copy()
        T0 = t0 if r == 0 else 0.5 * t0
        for it in range(iters):
            T = T0 * (1.0 - it / iters) + 1e-3
            cand = sq.copy()
            u = np.random.random()
            if u < 0.9:
                a = np.random.randint(25)
                b = np.random.randint(25)
                cand[a], cand[b] = cand[b], cand[a]
            elif u < 0.95:
                a = np.random.randint(5)
                b = np.random.randint(5)
                for c in range(5):
                    cand[a * 5 + c], cand[b * 5 + c] = sq[b * 5 + c], sq[a * 5 + c]
            else:
                a = np.random.randint(5)
                b = np.random.randint(5)
                for c in range(5):
                    cand[c * 5 + a], cand[c * 5 + b] = sq[c * 5 + b], sq[c * 5 + a]
            for c in range(25):
                pos[cand[c]] = c
            pf_dec(t25, cand, pos, out)
            s = qsum(out, n, p4)
            if s >= cur or np.random.random() < np.exp((s - cur) / T):
                sq = cand
                cur = s
                if cur > best:
                    best = cur
                    bsq = sq.copy()
    return best / (n - 3)


PF = dict(rounds=8, iters=40_000, t0=30.0, kick=4)   # as used in group_score


# ======================================================================== encoders (controls)
def pf_encrypt(p, sq):
    """Playfair-encrypt letters p (0..25) with square sq (25 cells of 25-letter indices). Standard
    preparation: J -> I, a doubled letter inside a digraph is split with X (Q after an X), odd length
    padded with X."""
    s = [int(_to25(int(x))) for x in p]
    X, Q = 22, 15  # x, q in the 25-letter alphabet (a..i, k..z)
    prep, i = [], 0
    while i < len(s):
        a = s[i]
        b = s[i + 1] if i + 1 < len(s) else None
        if b is None:
            prep += [a, X if a != X else Q]
            i += 1
        elif a == b:
            prep += [a, X if a != X else Q]
            i += 1
        else:
            prep += [a, b]
            i += 2
    pos = np.empty(25, np.int64)
    for c in range(25):
        pos[sq[c]] = c
    out = []
    for k in range(0, len(prep), 2):
        a, b = prep[k], prep[k + 1]
        ra, ca, rb, cb = pos[a] // 5, pos[a] % 5, pos[b] // 5, pos[b] % 5
        if ra == rb:
            x, y = sq[ra * 5 + (ca + 1) % 5], sq[rb * 5 + (cb + 1) % 5]
        elif ca == cb:
            x, y = sq[((ra + 1) % 5) * 5 + ca], sq[((rb + 1) % 5) * 5 + cb]
        else:
            x, y = sq[ra * 5 + cb], sq[rb * 5 + ca]
        out += [int(_to26(x)), int(_to26(y))]
    return np.array(out, np.int64)


def ctak_encrypt(p, kind, k, rng):
    n = len(p)
    c = np.empty(n, np.int64)
    K = rng.integers(0, 26, k)
    for i in range(n):
        prev = K[i] if i < k else c[i - k]
        c[i] = (p[i] + prev) % 26 if kind == 0 else ((prev - p[i]) % 26 if kind == 1 else (p[i] - prev) % 26)
    return c


def ptak_encrypt(p, kind, k, rng):
    n = len(p)
    K = rng.integers(0, 26, k)
    c = np.empty(n, np.int64)
    for i in range(n):
        prev = K[i] if i < k else p[i - k]
        c[i] = (p[i] + prev) % 26 if kind == 0 else ((prev - p[i]) % 26 if kind == 1 else (p[i] - prev) % 26)
    return c


def hill_encrypt(p, rng):
    while True:
        Mx = rng.integers(0, 26, 4)
        det = (Mx[0] * Mx[3] - Mx[1] * Mx[2]) % 26
        if np.gcd(det, 26) == 1:
            break
    q = p[: (len(p) // 2) * 2]
    x, y = q[0::2], q[1::2]
    out = np.empty(len(q), np.int64)
    out[0::2] = (Mx[0] * x + Mx[1] * y) % 26
    out[1::2] = (Mx[2] * x + Mx[3] * y) % 26
    return out


def rail_encrypt(p, r, o):
    order = rail_order(len(p), r, o)
    return np.asarray(p, np.int64)[order]


def route_encrypt(p, perm, mode):
    """Inverse of route_dec: returns c such that route_dec(c, perm) == p."""
    n, w = len(p), len(perm)
    idx = np.arange(n, dtype=np.int64)
    pos = np.empty(n, np.int64)
    route_dec(idx, np.asarray(perm, np.int64), w, mode, pos)  # pos[i] = cipher index feeding plaintext i
    c = np.empty(n, np.int64)
    c[pos] = p
    return c


def layer_encrypt(group, p, rng):
    """(cipher letters, description) for a random key of the given layer group."""
    if group == "pf":
        sq = rng.permutation(25)
        return pf_encrypt(p, sq), "random square"
    if group == "ctak":
        kind, k = int(rng.integers(3)), int(rng.integers(1, KMAX_CTAK + 1))
        return ctak_encrypt(p, kind, k, rng), f"kind {kind} k {k}"
    if group in ("ptakS", "ptakL"):
        kind = int(rng.integers(3))
        k = int(rng.integers(1, 8)) if group == "ptakS" else int(rng.integers(8, KMAX_PTAK + 1))
        return ptak_encrypt(p, kind, k, rng), f"kind {kind} k {k}"
    if group == "hill":
        return hill_encrypt(p, rng), "random invertible"
    if group == "rail":
        r = int(rng.integers(2, 11))
        o = int(rng.integers(0, 2 * (r - 1)))
        return rail_encrypt(p, r, o), f"rails {r} phase {o}"
    widths = {"col": COL_W, "alt": ALT_W, "block": BLOCK_W}[group]
    w = int(rng.choice(widths))
    perm = rng.permutation(w)
    mode = {"col": 0, "alt": 1, "block": 2}[group]
    return route_encrypt(p, perm, mode), f"width {w}"


# ======================================================================== one family evaluation
NG_ = len(GROUPS)


@njit(cache=True)
def group_score(g, t, seed, p4, logeng):
    """g indexes GROUPS."""
    if g == 0:
        return pf_ils(t, p4, 8, 40_000, 30.0, 4, seed)
    if g == 1:
        return ptak_seg_best(t, 1, 7, 60, p4, logeng, 3, 4, seed)[0]
    if g == 2:
        return ptak_seg_best(t, 8, 20, 100000, p4, logeng, 3, 4, seed)[0]
    if g == 3:
        return ctak_best(t, 25, p4)[0]
    if g == 4:
        return hill_best(t, p4, logeng, 40)[0]
    if g == 5:
        return rail_best(t, p4, 10)[0]
    if g == 6:
        return route_best(t, 0, 9, 12, seed, 6, 8000, 0.04, p4)[0]
    if g == 7:
        return route_best(t, 1, 2, 12, seed, 6, 8000, 0.04, p4)[0]
    return route_best(t, 2, 2, 12, seed, 6, 8000, 0.04, p4)[0]


@njit(parallel=True, cache=True)
def batch_scores(T, lens, gs, seeds, p4, logeng):
    """T: (B, maxlen) letter rows, lens: (B,), gs: groups to score (G,). -> (B, G)."""
    B = T.shape[0]
    G = len(gs)
    out = np.empty((B, G))
    for b in prange(B):
        t = T[b, :lens[b]].copy()
        for j in range(G):
            out[b, j] = group_score(gs[j], t, seeds[b] + 7919 * j, p4, logeng)
    return out


def score_rows(rows, groups, seed0):
    """rows: list of letter arrays; groups: list of group names -> (len(rows), len(groups))."""
    L = max(len(r) for r in rows)
    T = np.zeros((len(rows), L), np.int64)
    for i, r in enumerate(rows):
        T[i, :len(r)] = r
    lens = np.array([len(r) for r in rows], np.int64)
    gs = np.array([GROUPS.index(g) for g in groups], np.int64)
    seeds = (seed0 + 104729 * np.arange(len(rows))).astype(np.int64)
    return batch_scores(T, lens, gs, seeds, P4, LOG_ENG1)


def layer_score(group, t, seed):
    return float(score_rows([np.asarray(t, np.int64)], [group], seed)[0, 0])
