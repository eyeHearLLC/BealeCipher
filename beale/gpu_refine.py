"""M8.63: GPU (Apple MLX / Metal) port of the OCR-tolerant matcher's refine step.

Ports `newspapers.ocr_refine_batch` (iterated conditional modes with an exact Viterbi step, from the best
constant offset and from four context-free Viterbi profiles) and the strided scan built on it
(`newspapers.scan_text` / `issue_scan`: the sliding exact-count scores come from `gpu_scan`, the best start of
every window of `stride` starts is refined here, rz is the robust z of the refined scores).

One GPU thread refines one start. Everything the numba code decides on is integer here, so the refine is bit-identical to a numba reference:
  - quadgram scores: P4 (float32 values in [-9.4, -2.5]) is an int32 table in units of 2^-26; the numba
    float64 sums of these values are exact (36 bits), so total / cost / objective compare identically;
  - the Viterbi emission E = escale * (sum of quadgram scores) with escale = 0.5 is an exact right shift;
  - penalties 8, 30 (and the context-free 4, 6, 9, 14 with 15, 22.5, 33.75, 52.5) are dyadic and exact;
  - the context-free seeding chains use LLR10 (float64, irrational) rounded to a grid of 2^-38 (int64). Numba's
    own float64 sums of LLR10 carry rounding noise ~1e-13 that breaks mathematical ties arbitrarily; on the grid
    the sums are exact. The port equals numba run on grid-rounded LLR10 (`ocr_refine_batch_numba_q`) in every
    start tested; it differs from the unchanged numba in about 0.1-0.2% of starts, all in the context-free
    seeding chains (measured in data/derived/gpu_refine/parity.json). The gate and the statistic's definition for
    every null, control and real pass of M8.63 is the GPU port itself.
  - the quadgram-context Viterbi runs only on the +-band windows (and +-10 around decade crossings), which is the
    same recursion on the only states that can carry a finite value.
Per-thread scratch (the decode, the profiles, the Viterbi back-pointers) lives in GPU output buffers.

Parameters fixed by the kernel: R = 60 (121 offsets), escale = 0.5, at most 4 context-free penalties.
Metal is invisible inside the Claude Code command sandbox: run GPU jobs outside it. Kernel calls are short
(a batch of starts per call; on a watchdog abort the batch is halved and repeated, results do not change).

    .venv/bin/python -m beale.gpu_refine parity       # parity gate -> data/derived/gpu_refine/parity.json
    .venv/bin/python -m beale.gpu_refine speed        # GPU vs numba timing
"""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT_DIR = ROOT / "data/derived/gpu_refine"

from beale.gpu_scan import _check_tok, _nonce, mx  # noqa: E402

U = 2.0 ** 26          # quadgram / penalty units of the integer arithmetic
U_LLR = 2.0 ** 38      # units of the context-free emissions
SS = 121               # 2 * R + 1 with R = 60
NEG = -(1 << 50)
BATCH = [4096]         # starts per kernel call (halved on a watchdog abort)
_K = {}
BANDED = [1]

_HEADER = r"""
#define SS 121
#define NEGI (-(1L << 50))
struct Ctx {
  const device uint8_t* W; int lo; int len;
  int n; int nq; int nbk; int R; int band; int maxit;
  const device int* c; const device int* bpos; const device int* bptr; const device int* bidx;
  const device uint8_t* cross;
  const device int* p4; int floor_;
  const device int64_t* llr;
  int64_t pen; int64_t pen_m;
  int s; int banded;
  device int8_t* L; device int8_t* L2; device uint8_t* BP;
};

inline int letter_at(thread const Ctx& x, int pos) {
  return (pos < 0 || pos >= x.len) ? -1 : (int)x.W[x.lo + pos];
}

inline int qv_at(thread const Ctx& x, device const int8_t* L, int j) {
  int a = L[j], b = L[j + 1], cc = L[j + 2], d = L[j + 3];
  if (a < 0 || b < 0 || cc < 0 || d < 0) return x.floor_;
  return x.p4[((a * 26 + b) * 26 + cc) * 26 + d];
}

inline int64_t total_of(thread const Ctx& x, device const int8_t* prof, device int8_t* L) {
  for (int i = 0; i < x.n; ++i) L[i] = (int8_t)letter_at(x, x.s + x.c[i] - 1 + (int)prof[x.bpos[i]]);
  int64_t t = 0;
  for (int j = 0; j < x.nq; ++j) t += qv_at(x, L, j);
  return t;
}

inline int64_t cost_dl(int dl, bool cross, int64_t pen, int64_t pen_m) {
  int64_t a = (int64_t)abs(dl) * pen;
  if (cross) {
    int64_t b = pen_m + (int64_t)abs(dl - 10) * pen;
    if (b < a) a = b;
    b = pen_m + (int64_t)abs(dl + 10) * pen;
    if (b < a) a = b;
  }
  return a;
}

inline int64_t prof_cost(thread const Ctx& x, device const int8_t* prof) {
  int64_t c = 0;
  for (int k = 1; k < x.nbk; ++k) c += cost_dl((int)prof[k] - (int)prof[k - 1], x.cross[k] != 0, x.pen, x.pen_m);
  return c;
}

// emission row of block k. mode 0: quadgram context (current decode L), only within +-band of center[k];
// mode 1: context-free log-likelihood ratios.
inline void erow(thread Ctx& x, int mode, device const int8_t* center, int k, thread int64_t* E) {
  if (mode == 0) {
    int cen = (int)center[k];
    int olo = cen - x.band, ohi = cen + x.band;
    if (olo < -x.R) olo = -x.R;
    if (ohi > x.R) ohi = x.R;
    for (int o = olo; o <= ohi; ++o) E[o + x.R] = 0;
    for (int q = x.bptr[k]; q < x.bptr[k + 1]; ++q) {
      int i = x.bidx[q];
      int cx[7];
      for (int t = 0; t < 7; ++t) { int idx = i - 3 + t; cx[t] = (idx >= 0 && idx < x.n) ? (int)x.L[idx] : -1; }
      int j0 = i >= 3 ? i - 3 : 0;
      int j1 = i <= x.nq - 1 ? i : x.nq - 1;
      for (int o = olo; o <= ohi; ++o) {
        cx[3] = letter_at(x, x.s + x.c[i] - 1 + o);
        int64_t e = 0;
        for (int j = j0; j <= j1; ++j) {
          int t0 = j - i + 3;
          int a = cx[t0], b = cx[t0 + 1], cc = cx[t0 + 2], dd = cx[t0 + 3];
          e += (a < 0 || b < 0 || cc < 0 || dd < 0) ? x.floor_ : x.p4[((a * 26 + b) * 26 + cc) * 26 + dd];
        }
        E[o + x.R] += e;
      }
    }
    for (int o = olo; o <= ohi; ++o) E[o + x.R] >>= 1;
    return;
  }
  for (int d = 0; d < SS; ++d) {
    int o = d - x.R;
    int64_t e = 0;
    for (int q = x.bptr[k]; q < x.bptr[k + 1]; ++q) {
      int i = x.bidx[q];
      int xx = letter_at(x, x.s + x.c[i] - 1 + o);
      e += xx >= 0 ? x.llr[xx] : -(1L << 38);
    }
    E[d] = e;
  }
}

inline void viterbi(thread Ctx& x, int mode, device const int8_t* center, device int8_t* newp, int64_t pen, int64_t pen_m) {
  thread int64_t V[SS];
  thread int64_t V1[SS];
  thread int64_t E[SS];
  thread int src[SS];
  thread int af[SS];
  for (int k = 0; k < x.nbk; ++k) {
    if (mode == 0) for (int d = 0; d < SS; ++d) E[d] = NEGI;
    erow(x, mode, center, k, E);
    if (k == 0) {
      for (int d = 0; d < SS; ++d) V[d] = E[d];
      continue;
    }
    for (int d = 0; d < SS; ++d) { V1[d] = V[d]; src[d] = d; }
    if (x.cross[k]) {
      for (int d = 0; d < SS; ++d) {
        int d2 = d - 10;
        if (d2 >= 0 && V[d2] - pen_m > V1[d]) { V1[d] = V[d2] - pen_m; src[d] = d2; }
        d2 = d + 10;
        if (d2 < SS && V[d2] - pen_m > V1[d]) { V1[d] = V[d2] - pen_m; src[d] = d2; }
      }
    }
    for (int d = 0; d < SS; ++d) af[d] = d;
    for (int d = 1; d < SS; ++d)
      if (V1[d - 1] - pen > V1[d]) { V1[d] = V1[d - 1] - pen; af[d] = af[d - 1]; }
    for (int d = SS - 2; d >= 0; --d)
      if (V1[d + 1] - pen > V1[d]) { V1[d] = V1[d + 1] - pen; af[d] = af[d + 1]; }
    for (int d = 0; d < SS; ++d) { x.BP[(long)k * SS + d] = (uint8_t)src[af[d]]; V[d] = V1[d] + E[d]; }
  }
  int d = 0;
  for (int xi = 1; xi < SS; ++xi) if (V[xi] > V[d]) d = xi;
  for (int k = x.nbk - 1; k >= 0; --k) {
    newp[k] = (int8_t)(d - x.R);
    if (k > 0) d = (int)x.BP[(long)k * SS + d];
  }
}


// mode-0 Viterbi restricted to the band windows: the same recursion, evaluated only on states that can carry
// a finite value (those within +-band of the center profile at the block or the one before)
inline void viterbi0(thread Ctx& x, device const int8_t* center, device int8_t* newp) {
  thread int64_t V[SS];
  thread int64_t V1[SS];
  thread int64_t E[SS];
  thread int src[SS];
  thread int af[SS];
  const int64_t NEGV = -(1L << 48);
  int pl = 0, ph = -1;
  for (int k = 0; k < x.nbk; ++k) {
    int cen = (int)center[k];
    int wl = cen - x.band + x.R, wh = cen + x.band + x.R;
    if (wl < 0) wl = 0;
    if (wh > SS - 1) wh = SS - 1;
    erow(x, 0, center, k, E);
    // erow wrote E[o + R] for o in the window
    if (k == 0) {
      for (int d = 0; d < SS; ++d) V[d] = NEGV;
      for (int d = wl; d <= wh; ++d) V[d] = E[d];
      pl = wl; ph = wh;
      continue;
    }
    int a = pl < wl ? pl : wl;
    int b = ph > wh ? ph : wh;
    if (x.cross[k]) { a = a - 10 < 0 ? 0 : a - 10; b = b + 10 > SS - 1 ? SS - 1 : b + 10; }
    for (int d = a; d <= b; ++d) { V1[d] = (d >= pl && d <= ph) ? V[d] : NEGV; src[d] = d; }
    if (x.cross[k]) {
      for (int d = a; d <= b; ++d) {
        int d2 = d - 10;
        if (d2 >= pl && d2 <= ph && V[d2] - x.pen_m > V1[d]) { V1[d] = V[d2] - x.pen_m; src[d] = d2; }
        d2 = d + 10;
        if (d2 >= pl && d2 <= ph && V[d2] - x.pen_m > V1[d]) { V1[d] = V[d2] - x.pen_m; src[d] = d2; }
      }
    }
    for (int d = a; d <= b; ++d) af[d] = d;
    for (int d = a + 1; d <= b; ++d)
      if (V1[d - 1] - x.pen > V1[d]) { V1[d] = V1[d - 1] - x.pen; af[d] = af[d - 1]; }
    for (int d = b - 1; d >= a; --d)
      if (V1[d + 1] - x.pen > V1[d]) { V1[d] = V1[d + 1] - x.pen; af[d] = af[d + 1]; }
    for (int d = a; d <= b; ++d) {
      x.BP[(long)k * SS + d] = (uint8_t)src[af[d]];
      V[d] = V1[d] + ((d >= wl && d <= wh) ? E[d] : NEGI);
    }
    pl = wl; ph = wh;
  }
  int d = pl;
  for (int xi = pl + 1; xi <= ph; ++xi) if (V[xi] > V[d]) d = xi;
  for (int k = x.nbk - 1; k >= 0; --k) {
    newp[k] = (int8_t)(d - x.R);
    if (k > 0) d = (int)x.BP[(long)k * SS + d];
  }
}

// iterated conditional modes from prof (updated in place); -> iterations as numba counts them
inline int icm(thread Ctx& x, device int8_t* prof, device int8_t* newp, thread int64_t& tot, thread int64_t& cost) {
  tot = total_of(x, prof, x.L);
  cost = prof_cost(x, prof);
  int64_t obj = tot - cost;
  int it;
  bool broke = false;
  for (it = 0; it < x.maxit; ++it) {
    if (x.banded) viterbi0(x, prof, newp); else viterbi(x, 0, prof, newp, x.pen, x.pen_m);
    int64_t t2 = total_of(x, newp, x.L2);
    int64_t c2 = prof_cost(x, newp);
    if (t2 - c2 > obj) {
      for (int k = 0; k < x.nbk; ++k) prof[k] = newp[k];
      for (int i = 0; i < x.n; ++i) x.L[i] = x.L2[i];
      tot = t2; cost = c2; obj = t2 - c2;
    } else { broke = true; break; }
  }
  if (!broke && x.maxit > 0) it = x.maxit - 1;
  return it;
}
"""

_BODY = r"""
    uint t = thread_position_in_grid.x;
    int T = params[0];
    if ((int)t >= T) return;
    Ctx x;
    x.W = W; x.s = info[3 * t]; x.lo = info[3 * t + 1]; x.len = info[3 * t + 2];
    x.n = params[1]; x.nq = params[2]; x.nbk = params[3]; x.R = params[4]; x.band = params[5]; x.maxit = params[6];
    int w = params[7]; x.floor_ = params[8]; int npu = params[9]; x.banded = params[11];
    x.c = c; x.bpos = bpos; x.bptr = bptr; x.bidx = bidx; x.cross = cross; x.p4 = p4; x.llr = llr;
    x.pen = pp[0]; x.pen_m = pp[1];
    int n = x.n; int nbk = x.nbk;
    x.L = Lscr + (long)t * 2 * n; x.L2 = x.L + n;
    x.BP = bpa + (long)t * nbk * SS;
    device int8_t* prof = profs + (long)t * nbk;
    device int8_t* P2 = scrP + (long)t * 2 * nbk;
    device int8_t* newp = P2 + nbk;
    // best constant offset within +-w
    int64_t raw0 = 0, best_t = -(1L << 60);
    int best_o = 0;
    for (int o = -w; o <= w; ++o) {
      for (int i = 0; i < n; ++i) x.L[i] = (int8_t)letter_at(x, x.s + x.c[i] - 1 + o);
      int64_t tt = 0;
      for (int j = 0; j < x.nq; ++j) tt += qv_at(x, x.L, j);
      if (o == 0) raw0 = tt;
      if (tt > best_t) { best_t = tt; best_o = o; }
    }
    for (int b = 0; b < nbk; ++b) prof[b] = (int8_t)best_o;
    int64_t tot, cost;
    int it = icm(x, prof, newp, tot, cost);
    for (int ui = 0; ui < npu; ++ui) {
      viterbi(x, 1, prof, P2, pp[2 + 2 * ui], pp[3 + 2 * ui]);
      int64_t tot2, cost2;
      int it2 = icm(x, P2, newp, tot2, cost2);
      if (tot2 - cost2 > tot - cost) {
        for (int k = 0; k < nbk; ++k) prof[k] = P2[k];
        tot = tot2; cost = cost2; it = it2 + 1000 * (ui + 1);
      }
    }
    out[6 * t] = tot; out[6 * t + 1] = cost; out[6 * t + 2] = (int64_t)it;
    out[6 * t + 3] = raw0; out[6 * t + 4] = (int64_t)best_o; out[6 * t + 5] = best_t;
    tok[t] = (uint8_t)params[10];
"""


def _kernel():
    if "k" not in _K:
        m = mx()
        _K["k"] = m.fast.metal_kernel(
            name="beale_ocr_refine",
            input_names=["W", "info", "c", "bpos", "bptr", "bidx", "cross", "p4", "llr", "params", "pp"],
            output_names=["out", "profs", "Lscr", "scrP", "bpa", "tok"], source=_BODY, header=_HEADER)
    return _K["k"]


def _tables():
    if "p4" not in _K:
        from beale.newspapers import LLR10, P4
        t = np.asarray(P4, np.float64) * U
        assert np.all(t == np.round(t)), "P4 is not exact at 2^-26"
        _K["p4"] = mx().array(np.round(t).astype(np.int32))
        _K["floor"] = int(round(float(np.asarray(P4).min()) * U))
        _K["llr"] = mx().array(np.round(np.asarray(LLR10, np.float64) * U_LLR).astype(np.int64))
    return _K["p4"], _K["floor"], _K["llr"]


class Cip:
    """The cipher's arrays on the GPU (an OCRCipher, block = 1)."""

    def __init__(self, cp):
        m = mx()
        self.cp = cp
        self.n, self.nq, self.nbk = len(cp.c), cp.nq, cp.nbk
        self.arrs = [m.array(np.asarray(a, np.int32)) for a in (cp.c, cp.bpos, cp.bptr, cp.bidx)] + \
                    [m.array(np.asarray(cp.cross, np.uint8))]


def _pp(p):
    """Penalties in integer units: pen, pen_m, then (pu, pu * pen_m / pen) of each context-free chain."""
    pen, pen_m = float(p["pen"]), float(p["pen_marker"])
    if abs(float(p["escale"]) - 0.5) > 0 or int(p["R"]) != 60:
        raise ValueError("the GPU kernel is fixed to escale = 0.5 and R = 60")
    pus = [float(u) for u in np.asarray(p["pen_us"], np.float64)]
    if len(pus) > 4:
        raise ValueError("at most 4 context-free penalties")
    v = [int(round(pen * U)), int(round(pen_m * U))]
    for pu in pus:
        v += [int(round(pu * U_LLR)), int(round(pu * pen_m / pen * U_LLR))]
    return np.array(v, np.int64), len(pus)


def _watchdog(fn):
    import functools

    @functools.wraps(fn)
    def wrap(*a, **k):
        while True:
            try:
                return fn(*a, **k)
            except RuntimeError as e:
                if ("Interactivity" not in str(e) and "Command buffer" not in str(e)) or BATCH[0] <= 128:
                    raise
                BATCH[0] //= 2
                print(f"gpu_refine: GPU watchdog abort; batch now {BATCH[0]} starts", flush=True)
    return wrap


@_watchdog
def _call(Wd, info, cip, pp, npu, p):
    m = mx()
    T = len(info)
    p4, floor, llr = _tables()
    nonce = _nonce()
    params = np.array([T, cip.n, cip.nq, cip.nbk, int(p["R"]), int(p["band"]), int(p["max_iter"]), int(p["w"]), floor,
                       npu, nonce, BANDED[0]], np.int32)
    n, nbk = cip.n, cip.nbk
    out, profs, _, _, _, tok = _kernel()(
        inputs=[Wd, m.array(np.ascontiguousarray(info, np.int32).ravel()), *cip.arrs, p4, llr, m.array(params), m.array(pp)],
        grid=(T, 1, 1), threadgroup=(32, 1, 1),
        output_shapes=[(T * 6,), (T * nbk,), (T * 2 * n,), (T * 2 * nbk,), (T * nbk * SS,), (T,)],
        output_dtypes=[m.int64, m.int8, m.int8, m.int8, m.uint8, m.uint8])
    m.eval(out, profs, tok)
    _check_tok(tok, nonce)
    o = np.asarray(out).reshape(T, 6)
    return o, np.asarray(profs).reshape(T, nbk).astype(np.int64)


def refine_flat(Wflat, info, cip, **kw):
    """Refine starts. Wflat: one uint8 stream (books concatenated); info rows (s, lo, len) = the start (0-based, in
    its book), the book's offset in Wflat and its length. -> out (m, 6) float64 and profs (m, nbk) int64, as
    newspapers.ocr_refine_batch."""
    from beale.newspapers import _p
    p = _p(kw)
    pp, npu = _pp(p)
    m = mx()
    Wd = m.array(np.ascontiguousarray(Wflat, np.uint8))
    ppd = m.array(pp)
    M = len(info)
    outs, profs = [], []
    i = 0
    while i < M:
        b = BATCH[0]
        o, pr = _call(Wd, info[i:i + b], cip, ppd, npu, p)
        outs.append(o)
        profs.append(pr)
        i += b
    o = np.concatenate(outs) if outs else np.zeros((0, 6), np.int64)
    out = np.empty(o.shape, np.float64)
    out[:, 0] = o[:, 0] / U
    out[:, 1] = o[:, 1] / U
    out[:, 2] = o[:, 2]
    out[:, 3] = o[:, 3] / U
    out[:, 4] = o[:, 4]
    out[:, 5] = o[:, 5] / U
    return out, (np.concatenate(profs) if profs else np.zeros((0, cip.nbk), np.int64))


def ocr_refine_batch_numba_q(W, cp, starts, **kw):
    """newspapers.ocr_refine_batch with the context-free emissions' LLR10 rounded to the GPU's grid (2^-38):
    the reference the GPU port equals bit for bit (float64 sums of grid values are exact)."""
    from beale import newspapers as NP
    p = NP._p(kw)
    llr = np.round(np.asarray(NP.LLR10, np.float64) * U_LLR) / U_LLR
    return NP.ocr_refine_batch_core(np.asarray(W, np.int64), cp.c, np.asarray(starts, np.int64), NP.P4, NP.FLOOR, llr,
                                    cp.bpos, cp.bptr, cp.bidx, cp.nbk, cp.cross, int(p["w"]), int(p["R"]), float(p["pen"]),
                                    float(p["pen_marker"]), float(p["escale"]), np.asarray(p["pen_us"], np.float64),
                                    int(p["max_iter"]), int(p["band"]))


def ocr_refine_batch_gpu(W, cp, starts, **kw):
    """Drop-in for newspapers.ocr_refine_batch on one text (cp: an OCRCipher or a Cip)."""
    cip = cp if isinstance(cp, Cip) else Cip(cp)
    W = np.asarray(W)
    starts = np.asarray(starts, np.int64)
    info = np.stack([starts, np.zeros(len(starts), np.int64), np.full(len(starts), len(W), np.int64)], 1)
    return refine_flat(W.astype(np.uint8), info, cip, **kw)


# ============================================================================================ strided scan
def scan_texts_gpu(Ws, cp, stride=None, max_flat=12_000_000, **kw):
    """newspapers.issue_scan on many texts at once. Ws: list of int streams (word initials, values 0..25).
    -> list of result dicts (as issue_scan's; None for a text shorter than the cipher's longest number)."""
    from beale import newspapers as NP
    from beale.gpu_scan import slide_quad_batch
    p = NP._p(kw)
    stride = int(stride or p["stride"])
    cip = Cip(cp)
    res = [None] * len(Ws)
    scs = slide_quad_batch([np.asarray(w, np.uint8) for w in Ws], cp.c - 1)
    todo = []
    for i, (W, sc) in enumerate(zip(Ws, scs)):
        if sc is None or len(sc) < 1:
            continue
        mu, sd = float(sc.mean()), float(sc.std())
        N = len(sc)
        nwin = -(-N // stride)
        pad = np.full(nwin * stride, -1e9)
        pad[:N] = sc
        starts = np.arange(nwin) * stride + pad.reshape(nwin, stride).argmax(1)
        res[i] = {"starts": starts, "mu": mu, "sd": sd, "n_starts": N}
        todo.append(i)
    # chunk the texts so that one flat array stays under max_flat words
    j = 0
    while j < len(todo):
        grp, tot = [], 0
        while j < len(todo) and (not grp or tot + len(Ws[todo[j]]) <= max_flat):
            grp.append(todo[j])
            tot += len(Ws[todo[j]])
            j += 1
        offs = np.concatenate([[0], np.cumsum([len(Ws[i]) for i in grp])])[:-1]
        flat = np.concatenate([np.asarray(Ws[i], np.uint8) for i in grp])
        info = np.concatenate([np.stack([res[i]["starts"], np.full(len(res[i]["starts"]), o), np.full(len(res[i]["starts"]), len(Ws[i]))], 1)
                               for i, o in zip(grp, offs)]).astype(np.int64)
        out, profs = refine_flat(flat, info, cip, **kw)
        k = 0
        for i in grp:
            m_ = len(res[i]["starts"])
            r = res[i]
            r["out"], r["profs"] = out[k:k + m_], profs[k:k + m_]
            k += m_
            z_raw, z_c, z_ref, gain = NP.stats_rows(r["out"], cp.nq, r["mu"], r["sd"])
            r.update(z_raw=z_raw, z_const=z_c, z_ref=z_ref, gain=gain, rz=NP.robust_z(z_ref),
                     implied=r["starts"] + r["profs"][:, 0])
    return res


# ============================================================================================ parity gate
def _fields_equal(a, b):
    return bool(np.array_equal(a, b))


def _test_texts(n_texts=6, seed=0):
    """Word-initial streams for the gate: real period texts (hyphenated = 2 words), clean and OCR-noised,
    and texts with a planted B3-shaped key (so that refinement runs on solutions, not only on noise)."""
    from beale import newspapers as NP
    from beale import m833_bulk_books as MB
    from beale.m6_keysearch import word_initials
    rng = np.random.default_rng(seed)
    bodies = list(NP.corpus_bodies(20_000))
    rng.shuffle(bodies)
    texts = []
    shape = MB.ctrl_shape("B3")
    nmax = int(shape.max())
    for name, body in bodies[:n_texts]:
        W = np.ascontiguousarray(word_initials(body, True), np.int64)
        arrs = NP.token_arrays(body, True)
        Wn, _ = NP.ocr_noise(arrs, 0.03, seed=int(rng.integers(1 << 30)))
        texts.append((name + " clean", W, None))
        texts.append((name + " noised 3%", np.ascontiguousarray(Wn, np.int64), None))
        s0 = int(rng.integers(0, len(W) - nmax - 1))
        plain = MB.plain_letters(len(shape), rng)
        c = MB.plant(W[s0:s0 + nmax], shape, plain, rng, "shaped")
        Wn2, _ = NP.ocr_noise(arrs, 0.03, seed=int(rng.integers(1 << 30)), lo=0, hi=len(W))
        texts.append((name + " planted", W, (c, s0)))
    return texts


def parity(n_texts=6, n_random=400, seed=0):
    """Parity gate. Reference A: numba with the context-free emissions on the GPU's 2^-38 grid (the port must equal
    it bit for bit). Reference B: the unchanged numba ocr_refine_batch (the port may differ only where float64
    rounding decides a tie in the context-free seeding Viterbi; the rate is measured). Random starts and, for planted
    texts, the true start; then the strided scan end to end (issue_scan against scan_texts_gpu)."""
    from beale import newspapers as NP
    from beale import stats as S
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cp3 = NP.OCRCipher(np.asarray(S.load_ciphers()["B3"], np.int64))
    texts = _test_texts(n_texts, seed)
    rng = np.random.default_rng(seed + 1)
    rows = []
    tot = {"starts": 0, "gpu_vs_gridref_mismatch": 0, "gpu_vs_numba_mismatch": 0, "gridref_vs_numba_mismatch": 0}
    t_cpu = t_gpu = 0.0
    diffs = []
    for name, W, plant in texts:
        N = len(W) - cp3.maxc + 1
        starts = rng.integers(0, N, n_random)
        cpuse = cp3
        if plant is not None:
            c, s0 = plant
            cpuse = NP.OCRCipher(c)
            starts = np.concatenate([[s0], starts[:50]])
        t0 = time.time()
        o1, p1 = NP.ocr_refine_batch(W, cpuse, starts)
        t_cpu += time.time() - t0
        q1, r1 = ocr_refine_batch_numba_q(W, cpuse, starts)
        t0 = time.time()
        o2, p2 = ocr_refine_batch_gpu(W, cpuse, starts)
        t_gpu += time.time() - t0
        bad_q = np.any(q1 != o2, 1) | np.any(r1 != p2, 1)
        bad_n = np.any(o1 != o2, 1) | np.any(p1 != p2, 1)
        bad_gn = np.any(o1 != q1, 1) | np.any(p1 != r1, 1)
        diffs += list((o2[bad_n, 0] - o2[bad_n, 1]) - (o1[bad_n, 0] - o1[bad_n, 1]))
        rows.append({"text": name, "n_words": int(len(W)), "starts": int(len(starts)), "gpu_vs_gridref_mismatch": int(bad_q.sum()),
                     "gpu_vs_numba_mismatch": int(bad_n.sum()), "gridref_vs_numba_mismatch": int(bad_gn.sum())})
        for k in ("starts",):
            tot[k] += len(starts)
        tot["gpu_vs_gridref_mismatch"] += int(bad_q.sum())
        tot["gpu_vs_numba_mismatch"] += int(bad_n.sum())
        tot["gridref_vs_numba_mismatch"] += int(bad_gn.sum())
        print(rows[-1], flush=True)
    scan_rows = []
    for name, W, plant in texts:
        if plant is not None:
            continue
        r1 = NP.issue_scan(np.ascontiguousarray(W, np.int64), cp3, stride=60)
        r2 = scan_texts_gpu([W], cp3, stride=60)[0]
        q1, r1p = ocr_refine_batch_numba_q(W, cp3, r1["starts"])
        zr, zc, zref, gain = NP.stats_rows(q1, cp3.nq, r1["mu"], r1["sd"])
        scan_rows.append({"text": name, "windows": int(len(r1["starts"])),
                          "gpu_vs_gridref_equal": bool(np.array_equal(q1, r2["out"]) and np.array_equal(r1p, r2["profs"])
                                                       and np.array_equal(zref, r2["z_ref"])),
                          "starts_equal": bool(np.array_equal(r1["starts"], r2["starts"])),
                          "z_raw_equal": bool(np.array_equal(r1["z_raw"], r2["z_raw"])),
                          "z_const_equal": bool(np.array_equal(r1["z_const"], r2["z_const"])),
                          "windows_differing_from_numba": int(np.any(r1["out"] != r2["out"], axis=1).sum()),
                          "max_abs_rz_diff_vs_numba": float(np.abs(r1["rz"] - r2["rz"]).max())})
        print(scan_rows[-1], flush=True)
    res = {"t": time.strftime("%Y-%m-%d %H:%M:%S"), "totals": tot, "rows": rows, "scan_rows": scan_rows,
           "objective_diff_gpu_minus_numba_at_differing_starts": {"n": len(diffs), "values": [round(float(v), 4) for v in diffs]},
           "seconds_numba_batch": t_cpu, "seconds_gpu": t_gpu}
    (OUT_DIR / "parity.json").write_text(json.dumps(res, indent=1))
    print("TOTAL", tot, f"numba {t_cpu:.1f}s  gpu {t_gpu:.1f}s", flush=True)
    return res


def speed(n=4096, seed=0):
    from beale import newspapers as NP
    from beale import stats as S
    from beale.m6_keysearch import word_initials
    cp3 = NP.OCRCipher(np.asarray(S.load_ciphers()["B3"], np.int64))
    name, body = next(iter(NP.corpus_bodies(20_000)))
    W = np.ascontiguousarray(word_initials(body, True), np.int64)
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, len(W) - cp3.maxc, n)
    t0 = time.time()
    NP.ocr_refine_batch(W, cp3, starts[:200])
    t_cpu = (time.time() - t0) / 200
    cip = Cip(cp3)
    ocr_refine_batch_gpu(W, cip, starts[:64])        # compile
    t0 = time.time()
    ocr_refine_batch_gpu(W, cip, starts)
    t_gpu = (time.time() - t0) / n
    print(f"numba (NUMBA_NUM_THREADS={os.environ.get('NUMBA_NUM_THREADS')}) {1 / t_cpu:.0f} starts/s; gpu {1 / t_gpu:.0f} starts/s; x{t_cpu / t_gpu:.1f}")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print(__doc__)
        return
    if argv[0] == "parity":
        parity(int(argv[1]) if len(argv) > 1 else 6)
    elif argv[0] == "speed":
        speed()


if __name__ == "__main__":
    main()
