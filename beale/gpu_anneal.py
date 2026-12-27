"""M8.15 step 3: batched simulated annealing on the GPU (Apple MLX / Metal), one GPU thread per chain.

Two kernels, each a line-by-line port of a CPU annealer's move set, acceptance rule and schedule:

  ms     closure_extra._anneal_ms: alphabetical keys in S sections (boundaries + 25 cuts per section), objective
         m7_alpha_bands._score (mean quadgram log10-prob - lam * L1 letter-frequency distance).
         solve_ms_batch() = closure_extra.solve_ms for many ciphers at once (same grid / random starts, same
         restarts and iterations); every chain of every problem runs in one GPU call.
  kl     keyless_b3._anneal: staged annealing of a symbol -> letter map under J = wL LM + wC CRP + wA ADJ,
         LM a log-linear mixture of the order 4..7 quantized letter models (order 7 with order-6 back-off),
         single-symbol moves, optional LM-sampled block moves, then a greedy polish. solve_kl() = keyless_b3.solve
         (without the gazetteer / crib term, which every DEFAULT and tuned configuration leaves at 0).

Parity is statistical (the GPU random streams differ from numba's Mersenne Twister): the same score
distributions on the existing controls and nulls. Every reported score is re-computed on the CPU, in float64, by
the CPU modules' own scoring functions, from the map / cuts the GPU chain returns.

Metal is not visible inside the Claude Code command sandbox: run GPU jobs outside it.

    .venv/bin/python -m beale.gpu_anneal ms-parity        # vs data/derived/closure_extra/alpha_{null,ctrl}.jsonl
    .venv/bin/python -m beale.gpu_anneal kl-parity        # vs keyless_b3 CPU solves on the same ciphers
"""
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT_DIR = ROOT / "data/derived/gpu_backend"

from beale.gpu_scan import mx  # noqa: E402

_K = {}

_RNG = """
inline uint rnd32(thread ulong &s) {
    s ^= s >> 12; s ^= s << 25; s ^= s >> 27;
    return (uint)((s * 0x2545F4914F6CDD1DUL) >> 32);
}
inline float runif(thread ulong &s) { return (float)(rnd32(s) >> 8) * (1.0f / 16777216.0f); }
inline int randint(thread ulong &s, int lo, int hi) { return lo + (int)(rnd32(s) % (uint)(hi - lo)); }
"""

def splitmix64(seeds):
    """Scramble integer seeds (splitmix64) so neighboring chain seeds give unrelated xorshift streams."""
    z = np.asarray(seeds, np.uint64) + np.uint64(0x9E3779B97F4A7C15)
    with np.errstate(over="ignore"):
        z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
        z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
        z = z ^ (z >> np.uint64(31))
    z[z == 0] = np.uint64(1)
    return z


# ================================================================================================ ms kernel
# One 32-lane SIMD group (= one threadgroup) per chain. All lanes hold the same random state, so every decision
# is uniform; the work inside a move is split over the lanes: the 615 quadgrams of the score, the 26 letter
# frequencies (each lane k sums the cipher-value counts inside letter k's intervals, from a prefix-count table
# PM[v] = #{i: c_i < v}), the 25 cuts of a section, and the decode-table updates. The decode table T[v] and the
# boundaries / cuts (current and best) live in threadgroup memory.
_MS_HDR = _RNG + """
inline int letter_at(int v, threadgroup int* B, threadgroup int* C, int S) {
    int s = 0;
    while (s + 1 < S && B[s + 1] <= v) s++;
    int k = 0;
    while (k < 25 && C[s * 25 + k] <= v) k++;
    return k;
}
inline float ms_score(uint lane, const device int* c, int n, threadgroup uint8_t* T, threadgroup int* B,
                      threadgroup int* C, int S, const device int* PM, const device int* p4, const device float* eng,
                      float lam) {
    int nq = n - 3;
    int per = (nq + 31) / 32;
    int i0 = (int)lane * per;
    int i1 = min(nq, i0 + per);
    int tot = 0;
    if (i0 < i1) {
        int a = T[c[i0]], b = T[c[i0 + 1]], cc = T[c[i0 + 2]];
        for (int i = i0; i < i1; ++i) {
            int d = T[c[i + 3]];
            tot += p4[((a * 26 + b) * 26 + cc) * 26 + d];
            a = b; b = cc; cc = d;
        }
    }
    tot = simd_sum(tot);
    float l = 0.0f;
    if (lane < 26) {
        int f = 0;
        for (int s = 0; s < S; ++s) {
            int lo = lane == 0 ? B[s] : max(B[s], C[s * 25 + lane - 1]);
            int hi = lane == 25 ? B[s + 1] : min(B[s + 1], C[s * 25 + lane]);
            if (hi > lo) f += PM[hi] - PM[lo];
        }
        l = fabs((float)f / (float)n - eng[lane]);
    }
    l = simd_sum(l);
    return (float)tot * (1.0f / 65536.0f) / (float)nq - lam * l;
}
"""

_MS_SRC = """
    uint lane = thread_position_in_threadgroup.x;
    uint r = threadgroup_position_in_grid.x;
    int R = ip[0], S = ip[1], iters = ip[2], minspan = ip[3];
    if ((int)r >= R) return;
    threadgroup uint8_t T[TL];
    threadgroup int Bs[8];
    threadgroup int Cs[100];
    threadgroup int bBs[8];
    threadgroup int bCs[100];
    float t0 = fp[0], pbound = fp[1], ptemp = fp[2], lam = fp[3];
    int prob = cprob[r];
    const device int* c = cdata + coff[prob];
    const device int* PM = pmdata + pmoff[prob];
    int n = clen[prob];
    int maxv = cmax[prob];
    int it0 = ip[4], it1 = ip[5], first = ip[6];
    ulong rs = ((ulong)seeds[2 * r] << 32) ^ (ulong)seeds[2 * r + 1];
    if (first) {
        if (rs == 0) rs = 0x9E3779B97F4A7C15UL;
        for (int w = 0; w < 8; ++w) rnd32(rs);
        if ((int)lane <= S) Bs[lane] = B0[r * (S + 1) + lane];
        threadgroup_barrier(mem_flags::mem_threadgroup);
        if (lane < 25)
            for (int s_ = 0; s_ < S; ++s_) Cs[s_ * 25 + lane] = Bs[s_] + (int)(F[lane] * (float)(Bs[s_ + 1] - Bs[s_]) + 0.5f);
    } else {
        if ((int)lane <= S) { Bs[lane] = B0[r * (S + 1) + lane]; bBs[lane] = bB_in[r * (S + 1) + lane]; }
        for (int q = lane; q < S * 25; q += 32) { Cs[q] = C_in[r * S * 25 + q]; bCs[q] = bC_in[r * S * 25 + q]; }
    }
    threadgroup_barrier(mem_flags::mem_threadgroup);
    for (int v = 1 + (int)lane; v < maxv + 1; v += 32) T[v] = (uint8_t)letter_at(v, Bs, Cs, S);
    threadgroup_barrier(mem_flags::mem_threadgroup);
    float cur, best;
    if (first) {
        cur = ms_score(lane, c, n, T, Bs, Cs, S, PM, p4, eng, lam);
        best = cur;
        if ((int)lane <= S) bBs[lane] = Bs[lane];
        for (int q = lane; q < S * 25; q += 32) bCs[q] = Cs[q];
    } else {
        cur = cb_in[2 * r];
        best = cb_in[2 * r + 1];
    }
    threadgroup_barrier(mem_flags::mem_threadgroup);
    for (int it = it0; it < it1; ++it) {
        float t = t0 * (1.0f - (float)it / (float)iters) + 1e-4f;
        float u = runif(rs);
        if (S > 1 && u < pbound) {
            int j = randint(rs, 1, S);
            int old = Bs[j];
            int bm = Bs[j - 1], bp = Bs[j + 1];
            bool reset = u < ptemp;
            int nb;
            if (reset || runif(rs) < 0.1f) {
                nb = randint(rs, bm + minspan, bp - minspan + 1);
            } else {
                int step = randint(rs, 1, 60) * (runif(rs) < 0.5f ? 1 : -1);
                nb = min(max(old + step, bm + minspan), bp - minspan);
            }
            if (nb == old && !reset) continue;
            int o1 = 0, o2 = 0;
            if (lane < 25) { o1 = Cs[(j - 1) * 25 + lane]; o2 = Cs[j * 25 + lane]; }
            threadgroup_barrier(mem_flags::mem_threadgroup);
            if (lane == 0) Bs[j] = nb;
            int lo, hi;
            if (reset) {
                lo = bm; hi = bp;
                if (lane < 25) {
                    Cs[(j - 1) * 25 + lane] = bm + (int)(F[lane] * (float)(nb - bm) + 0.5f);
                    Cs[j * 25 + lane] = nb + (int)(F[lane] * (float)(bp - nb) + 0.5f);
                }
            } else {
                lo = min(old, nb); hi = max(old, nb);
                if (lane < 25) {
                    if (o1 >= old || o1 > nb) Cs[(j - 1) * 25 + lane] = nb;
                    if (o2 <= old || o2 < nb) Cs[j * 25 + lane] = nb;
                }
            }
            threadgroup_barrier(mem_flags::mem_threadgroup);
            for (int v = lo + (int)lane; v < hi; v += 32) T[v] = (uint8_t)letter_at(v, Bs, Cs, S);
            threadgroup_barrier(mem_flags::mem_threadgroup);
            float sc = ms_score(lane, c, n, T, Bs, Cs, S, PM, p4, eng, lam);
            if (sc >= cur || runif(rs) < exp((sc - cur) / t)) {
                cur = sc;
                if (sc > best) {
                    best = sc;
                    if ((int)lane <= S) bBs[lane] = Bs[lane];
                    for (int q = lane; q < S * 25; q += 32) bCs[q] = Cs[q];
                }
            } else {
                threadgroup_barrier(mem_flags::mem_threadgroup);
                if (lane == 0) Bs[j] = old;
                if (lane < 25) { Cs[(j - 1) * 25 + lane] = o1; Cs[j * 25 + lane] = o2; }
                threadgroup_barrier(mem_flags::mem_threadgroup);
                for (int v = lo + (int)lane; v < hi; v += 32) T[v] = (uint8_t)letter_at(v, Bs, Cs, S);
            }
            threadgroup_barrier(mem_flags::mem_threadgroup);
        } else {
            int s_ = randint(rs, 0, S);
            int k = randint(rs, 0, 25);
            int old = Cs[s_ * 25 + k];
            int step = randint(rs, 1, 60) * (runif(rs) < 0.5f ? 1 : -1);
            int lo = k > 0 ? Cs[s_ * 25 + k - 1] : Bs[s_];
            int hi = k < 24 ? Cs[s_ * 25 + k + 1] : Bs[s_ + 1];
            int nv = min(max(old + step, lo), hi);
            if (nv == old) continue;
            int d = nv > old ? -1 : 1;
            int a = min(old, nv), b = max(old, nv);
            threadgroup_barrier(mem_flags::mem_threadgroup);
            if (lane == 0) Cs[s_ * 25 + k] = nv;
            for (int v = a + (int)lane; v < b; v += 32) T[v] = (uint8_t)((int)T[v] + d);
            threadgroup_barrier(mem_flags::mem_threadgroup);
            float sc = ms_score(lane, c, n, T, Bs, Cs, S, PM, p4, eng, lam);
            if (sc >= cur || runif(rs) < exp((sc - cur) / t)) {
                cur = sc;
                if (sc > best) {
                    best = sc;
                    if ((int)lane <= S) bBs[lane] = Bs[lane];
                    for (int q = lane; q < S * 25; q += 32) bCs[q] = Cs[q];
                }
            } else {
                threadgroup_barrier(mem_flags::mem_threadgroup);
                if (lane == 0) Cs[s_ * 25 + k] = old;
                for (int v = a + (int)lane; v < b; v += 32) T[v] = (uint8_t)((int)T[v] - d);
            }
            threadgroup_barrier(mem_flags::mem_threadgroup);
        }
    }
    if (lane == 0) {
        cb_out[2 * r] = cur;
        cb_out[2 * r + 1] = best;
        seeds_out[2 * r] = (uint)(rs >> 32);
        seeds_out[2 * r + 1] = (uint)(rs & 0xFFFFFFFFUL);
    }
    if ((int)lane <= S) { B_out[r * (S + 1) + lane] = Bs[lane]; bB_out[r * (S + 1) + lane] = bBs[lane]; }
    for (int q = lane; q < S * 25; q += 32) { C_out[r * S * 25 + q] = Cs[q]; bC_out[r * S * 25 + q] = bCs[q]; }
    if (lane == 0) tok_out[r] = ip[7];   // completion token: the host checks every chain finished this call
"""


_NONCE = [0]


def _nonce():
    """A fresh per-call token (never 0), written by every chain at the end of a call."""
    _NONCE[0] += 1
    return int((_NONCE[0] * 2654435761 + 12345) % 2_147_483_647) or 1


class SilentAbort(RuntimeError):
    pass


def _check_tokens(tok, nonce, scores):
    """An aborted command buffer does not always raise: some chains then never write their outputs. Every chain
    must have written this call's token, and every score must be finite, or the call is treated as aborted."""
    t = np.asarray(tok)
    bad = int((t != nonce).sum())
    nf = int((~np.isfinite(scores)).sum())
    if bad or nf:
        raise SilentAbort(f"Command buffer incomplete: {bad} chains without token, {nf} non-finite scores")


MAX_RETRIES = 200


def _retryable(e, fn):
    """Watchdog aborts (raised or silent) are retried from the host snapshot; anything else is raised."""
    msg = str(e)
    if not (isinstance(e, SilentAbort) or "Interactivity" in msg or "Command buffer" in msg):
        return False
    fn.retries = getattr(fn, "retries", 0) + 1
    if isinstance(e, SilentAbort):
        fn.silent = getattr(fn, "silent", 0) + 1
    if fn.retries > MAX_RETRIES:
        raise RuntimeError(f"{fn.__name__}: more than {MAX_RETRIES} aborted GPU calls") from e
    return True


def _ms_kernel():
    if "ms" not in _K:
        _K["ms"] = mx().fast.metal_kernel(
            name="beale_ms_anneal",
            input_names=["cdata", "coff", "clen", "cmax", "cprob", "pmdata", "pmoff", "B0", "C_in", "bB_in", "bC_in",
                         "cb_in", "F", "p4", "eng", "seeds", "ip", "fp"],
            output_names=["cb_out", "seeds_out", "B_out", "C_out", "bB_out", "bC_out", "tok_out"], source=_MS_SRC,
            header=_MS_HDR)
    return _K["ms"]


_P4_16 = None


def p4_fixed16():
    global _P4_16
    if _P4_16 is None:
        from beale.m6_keysearch import P4
        _P4_16 = mx().array(np.round(np.asarray(P4, np.float64) * 65536.0).astype(np.int32))
    return _P4_16


def ms_anneal_chains(ciphers, chain_prob, B0s, seeds, S, iters, t0=0.01, minspan=20, pbound=0.1, ptemp=0.02,
                     lam=1.0, seg_moves=10_000_000):
    """Run len(chain_prob) chains; chain r anneals ciphers[chain_prob[r]] from boundaries B0s[r].
    -> (gpu best scores, best boundaries (R, S+1), best cuts (R, S, 25))."""
    from beale.closure_extra import dict_template, ENG
    m = mx()
    R = len(chain_prob)
    lens = np.array([len(c) for c in ciphers], np.int32)
    offs = np.concatenate([[0], np.cumsum(lens)])[:-1].astype(np.int32)
    cmax = np.array([int(np.max(c)) for c in ciphers], np.int32)
    TL = int(-(-(int(cmax.max()) + 2) // 256) * 256)
    cdata = np.concatenate([np.asarray(c, np.int32) for c in ciphers])
    pms = []
    for c, mv in zip(ciphers, cmax):
        cnt = np.bincount(np.asarray(c, np.int64), minlength=int(mv) + 2)[: int(mv) + 2]
        pms.append(np.concatenate([[0], np.cumsum(cnt)])[: int(mv) + 2].astype(np.int32))
    pmoff = np.concatenate([[0], np.cumsum([len(p) for p in pms])])[:-1].astype(np.int32)
    sd = splitmix64(seeds)
    seeds32 = np.stack([(sd >> np.uint64(32)).astype(np.uint32), (sd & np.uint64(0xFFFFFFFF)).astype(np.uint32)],
                       1).ravel()
    static = [m.array(cdata), m.array(offs), m.array(lens), m.array(cmax), m.array(np.asarray(chain_prob, np.int32)),
              m.array(np.concatenate(pms)), m.array(pmoff)]
    tail = [m.array(dict_template().astype(np.float32)), p4_fixed16(), m.array(np.asarray(ENG, np.float32))]
    fp = m.array(np.array([t0, pbound, ptemp, lam], np.float32))
    B = m.array(np.ascontiguousarray(B0s, np.int32).ravel())
    C = m.zeros((R * S * 25,), m.int32)
    bB, bC = m.zeros((R * (S + 1),), m.int32), m.zeros((R * S * 25,), m.int32)
    cb = m.zeros((2 * R,), m.float32)
    sdm = m.array(seeds32)
    # each GPU call runs <= ~seg_moves chain-moves in all (macOS aborts very long command buffers)
    seg = max(500, min(50_000, int(seg_moves // max(R, 1))))
    it0 = 0
    while it0 < iters:
        it1 = min(iters, it0 + seg)
        nonce = _nonce()
        ip = m.array(np.array([R, S, iters, minspan, it0, it1, 1 if it0 == 0 else 0, nonce], np.int32))
        snap = [np.array(x) for x in (B, C, bB, bC, cb, sdm)]   # host copy: a retry restarts from it
        try:
            res = _ms_kernel()(
                inputs=static + [B, C, bB, bC, cb] + tail + [sdm, ip, fp],
                template=[("TL", TL)], grid=(R * 32, 1, 1), threadgroup=(32, 1, 1),
                output_shapes=[(2 * R,), (2 * R,), (R * (S + 1),), (R * S * 25,), (R * (S + 1),), (R * S * 25,), (R,)],
                output_dtypes=[m.float32, m.uint32, m.int32, m.int32, m.int32, m.int32, m.int32])
            m.eval(*res)
            _check_tokens(res[-1], nonce, np.asarray(res[0]))
        except RuntimeError as e:   # macOS GPU watchdog (raised, or a call that did not finish): retry shorter
            if not _retryable(e, ms_anneal_chains):
                raise
            seg = max(500, seg // 2)
            B, C, bB, bC, cb, sdm = [m.array(x) for x in snap]
            continue
        cb, sdm, B, C, bB, bC = res[:6]
        it0 = it1
    best = np.asarray(cb).reshape(R, 2)[:, 1].astype(np.float64)
    return (best, np.asarray(bB).reshape(R, S + 1).astype(np.int64),
            np.asarray(bC).reshape(R, S, 25).astype(np.int64))



# ================================================================================================ kl kernel
# keyless_b3._anneal, one GPU thread per chain, 32 chains per threadgroup. Chain state: the symbol -> letter map and
# the best map in device memory (copied in -> out at each call), the decoded text in threadgroup memory (rebuilt at
# each call), letter counts nL / kL in registers. LM deltas are exact integer sums of the quantized levels (lp =
# -0.08 * level), per order; CRP from per-problem tables CR[L][m] = lgamma(a_L) - lgamma(a_L + m); ADJ from A.
# Iterations run in segments (one kernel call each); at every segment start the text, counts and the current J are
# recomputed from the map, so the float32 running total cannot drift across segments.
_KL_HDR = _RNG + """
inline int lpq(uint ctx6, int g, int order, const device int* ctx, const device uint8_t* tab7,
               const device uint8_t* tab6, const device uint8_t* tab5, const device uint8_t* tab4) {
    if (order == 7) {
        int i = ctx[ctx6];
        if (i >= 0) return tab7[(uint)i * 26u + (uint)g];
        return tab6[(ctx6 % 11881376u) * 26u + (uint)g];
    }
    if (order == 6) return tab6[(ctx6 % 11881376u) * 26u + (uint)g];
    if (order == 5) return tab5[(ctx6 % 456976u) * 26u + (uint)g];
    return tab4[(ctx6 % 17576u) * 26u + (uint)g];
}
inline uint ctx_at(threadgroup uint8_t* tx, int t) {
    uint c = 0;
    for (int j = t - 6; j < t; ++j) c = c * 26u + (uint)tx[j];
    return c;
}
// integer LM level sums over the positions touched by symbol s's occurrences (occ sorted ascending)
inline void win_q(threadgroup uint8_t* tx, int n, const device int* occ, int o0, int o1, thread const float* w,
                  thread int* q, const device int* ctx, const device uint8_t* tab7, const device uint8_t* tab6,
                  const device uint8_t* tab5, const device uint8_t* tab4) {
    int last = -1;
    for (int j = o0; j < o1; ++j) {
        int p = occ[j];
        int lo = max(max(6, p), last + 1);
        int hi = min(n - 1, p + 6);
        for (int t = lo; t <= hi; ++t) {
            uint c6 = ctx_at(tx, t);
            int g = tx[t];
            for (int o = 0; o < 4; ++o)
                if (w[o] != 0.0f) q[o] += lpq(c6, g, o + 4, ctx, tab7, tab6, tab5, tab4);
        }
        if (hi > last) last = hi;
    }
}
inline float crp(int L, int kL, int nL, const device float* logap, const device float* CR, int n1) {
    if (kL <= 0) return 0.0f;
    return (float)kL * logap[L] + CR[L * n1 + nL];
}
"""

_KL_SRC = """
    uint lane = thread_position_in_threadgroup.x;
    uint r = thread_position_in_grid.x;
    threadgroup uint8_t TXA[32 * NM];
    int R = ip[0];
    if ((int)r >= R) return;
    int it0 = ip[1], it1 = ip[2], iters = ip[3], stage_start = ip[4], polish = ip[5], reset_best = ip[6];
    int bmax = ip[7], KM = ip[8];
    float w[4] = {fp[0], fp[1], fp[2], fp[3]};
    float T0 = fp[4], T1 = fp[5], pblock = fp[6], wL = fp[7], wC = fp[8], wA = fp[9];
    threadgroup uint8_t* tx = TXA + lane * NM;
    int pr = cprob[r];
    const device int* pm = pmeta + pr * 12;
    int n = pm[0], k = pm[1], n1 = n + 1;
    const device int* sym = pint + pm[2];
    const device int* occ = pint + pm[3];
    const device int* optr = pint + pm[4];
    const device int* csz = pint + pm[5];
    const device int* prv = pint + pm[6];
    const device int* prg = pint + pm[7];
    const device int* nxs = pint + pm[8];
    const device int* nxg = pint + pm[9];
    const device float* logap = pflt + pm[10];
    const device float* CR = pflt + pm[11];
    device uint8_t* mp = mp_out + (ulong)r * KM;
    device uint8_t* bm = bm_out + (ulong)r * KM;
    for (int s = 0; s < k; ++s) { mp[s] = mp_in[(ulong)r * KM + s]; bm[s] = bm_in[(ulong)r * KM + s]; }
    if (stage_start && ip[9] > 0) for (int s = 0; s < k; ++s) mp[s] = bm[s];   // stage > 0 starts from the best map
    int nL[26], kL[26];
    for (int L = 0; L < 26; ++L) { nL[L] = 0; kL[L] = 0; }
    for (int i = 0; i < n; ++i) tx[i] = mp[sym[i]];
    for (int s = 0; s < k; ++s) { nL[mp[s]] += csz[s]; kL[mp[s]] += 1; }
    // full J under this stage's weights
    int Q[4] = {0, 0, 0, 0};
    for (int t = 6; t < n; ++t) {
        uint c6 = ctx_at(tx, t);
        int g = tx[t];
        for (int o = 0; o < 4; ++o) if (w[o] != 0.0f) Q[o] += lpq(c6, g, o + 4, ctx, tab7, tab6, tab5, tab4);
    }
    float LM = 0.0f;
    for (int o = 0; o < 4; ++o) LM += w[o] * (-0.08f * (float)Q[o]);
    float CRP = 0.0f;
    for (int L = 0; L < 26; ++L) CRP += crp(L, kL[L], nL[L], logap, CR, n1);
    float ADJ = 0.0f;
    for (int s = 0; s < k; ++s) if (prv[s] >= 0) ADJ += A[(prg[s] * 26 + mp[prv[s]]) * 26 + mp[s]];
    float cur = wL * LM + wC * CRP + wA * ADJ;
    float comp = 0.0f;   // Kahan compensation for cur
    float best;
    if (stage_start && reset_best) {
        best = cur;
        for (int s = 0; s < k; ++s) bm[s] = mp[s];
    } else {
        best = best_in[r];
    }
    ulong rs = ((ulong)rng_in[2 * r] << 32) ^ (ulong)rng_in[2 * r + 1];
    if (rs == 0) rs = 0x9E3779B97F4A7C15UL;
    if (stage_start && ip[9] == 0) for (int w2 = 0; w2 < 8; ++w2) rnd32(rs);   // warm-up of small seeds
    int chs[16], cho[16];
    float probs[26];
    int psw = ip[10];
    for (int it = it0; it < it1; ++it) {
        if (polish && it >= psw * k * 25) break;
        float T = polish ? 0.0f : T0 + (T1 - T0) * (float)it / (float)iters;
        if (!polish && pblock > 0.0f && runif(rs) < pblock) {
            int Lb = 2 + randint(rs, 0, bmax - 1);
            int tb = 6 + randint(rs, 0, n - 6 - Lb + 1);
            int nch = 0;
            float d = 0.0f;
            for (int j = 0; j < Lb; ++j) {
                int pos = tb + j;
                uint c6 = ctx_at(tx, pos);
                float tot = 0.0f;
                for (int g = 0; g < 26; ++g) {
                    float lp = 0.0f;
                    for (int o = 0; o < 4; ++o)
                        if (w[o] != 0.0f) lp += w[o] * (-0.08f * (float)lpq(c6, g, o + 4, ctx, tab7, tab6, tab5, tab4));
                    probs[g] = exp(lp);
                    tot += probs[g];
                }
                float u = runif(rs) * tot;
                int g = 0;
                float acc = probs[0];
                while (acc < u && g < 25) { g += 1; acc += probs[g]; }
                int s = sym[pos];
                int old = mp[s];
                if (old != g) {
                    chs[nch] = s; cho[nch] = old; nch++;
                    // apply s -> g (as keyless_b3._change)
                    int q0[4] = {0, 0, 0, 0}, q1[4] = {0, 0, 0, 0};
                    win_q(tx, n, occ, optr[s], optr[s + 1], w, q0, ctx, tab7, tab6, tab5, tab4);
                    for (int j2 = optr[s]; j2 < optr[s + 1]; ++j2) tx[occ[j2]] = (uint8_t)g;
                    win_q(tx, n, occ, optr[s], optr[s + 1], w, q1, ctx, tab7, tab6, tab5, tab4);
                    float dLM = 0.0f;
                    for (int o = 0; o < 4; ++o) dLM += w[o] * (-0.08f * (float)(q1[o] - q0[o]));
                    int c = csz[s];
                    float dC = crp(old, kL[old] - 1, nL[old] - c, logap, CR, n1) + crp(g, kL[g] + 1, nL[g] + c, logap, CR, n1)
                             - crp(old, kL[old], nL[old], logap, CR, n1) - crp(g, kL[g], nL[g], logap, CR, n1);
                    float dA = 0.0f;
                    if (prv[s] >= 0) dA += A[(prg[s] * 26 + mp[prv[s]]) * 26 + g] - A[(prg[s] * 26 + mp[prv[s]]) * 26 + old];
                    if (nxs[s] >= 0) dA += A[(nxg[s] * 26 + g) * 26 + mp[nxs[s]]] - A[(nxg[s] * 26 + old) * 26 + mp[nxs[s]]];
                    mp[s] = (uint8_t)g;
                    nL[old] -= c; nL[g] += c; kL[old] -= 1; kL[g] += 1;
                    d += wL * dLM + wC * dC + wA * dA;
                }
            }
            if (nch == 0) continue;
            if (d > 0.0f || (T > 0.0f && runif(rs) < exp(d / T))) {
                float y = d - comp; float tt = cur + y; comp = (tt - cur) - y; cur = tt;
                if (cur > best) { best = cur; for (int s2 = 0; s2 < k; ++s2) bm[s2] = mp[s2]; }
            } else {
                for (int j = nch - 1; j >= 0; --j) {
                    int s = chs[j], g = cho[j], old = mp[s];
                    for (int j2 = optr[s]; j2 < optr[s + 1]; ++j2) tx[occ[j2]] = (uint8_t)g;
                    int c = csz[s];
                    mp[s] = (uint8_t)g;
                    nL[old] -= c; nL[g] += c; kL[old] -= 1; kL[g] += 1;
                }
            }
            continue;
        }
        int s, old, nw;
        if (polish) {
            s = (it / 25) % k; old = mp[s]; nw = it % 25; if (nw >= old) nw += 1;
        } else {
            s = randint(rs, 0, k); old = mp[s]; nw = randint(rs, 0, 25); if (nw >= old) nw += 1;
        }
        int q0[4] = {0, 0, 0, 0}, q1[4] = {0, 0, 0, 0};
        win_q(tx, n, occ, optr[s], optr[s + 1], w, q0, ctx, tab7, tab6, tab5, tab4);
        for (int j2 = optr[s]; j2 < optr[s + 1]; ++j2) tx[occ[j2]] = (uint8_t)nw;
        win_q(tx, n, occ, optr[s], optr[s + 1], w, q1, ctx, tab7, tab6, tab5, tab4);
        float dLM = 0.0f;
        for (int o = 0; o < 4; ++o) dLM += w[o] * (-0.08f * (float)(q1[o] - q0[o]));
        int c = csz[s];
        float dC = crp(old, kL[old] - 1, nL[old] - c, logap, CR, n1) + crp(nw, kL[nw] + 1, nL[nw] + c, logap, CR, n1)
                 - crp(old, kL[old], nL[old], logap, CR, n1) - crp(nw, kL[nw], nL[nw], logap, CR, n1);
        float dA = 0.0f;
        if (prv[s] >= 0) dA += A[(prg[s] * 26 + mp[prv[s]]) * 26 + nw] - A[(prg[s] * 26 + mp[prv[s]]) * 26 + old];
        if (nxs[s] >= 0) dA += A[(nxg[s] * 26 + nw) * 26 + mp[nxs[s]]] - A[(nxg[s] * 26 + old) * 26 + mp[nxs[s]]];
        float d = wL * dLM + wC * dC + wA * dA;
        if (d > 0.0f || (T > 0.0f && runif(rs) < exp(d / T))) {
            mp[s] = (uint8_t)nw;
            nL[old] -= c; nL[nw] += c; kL[old] -= 1; kL[nw] += 1;
            float y = d - comp; float tt = cur + y; comp = (tt - cur) - y; cur = tt;
            if (cur > best) { best = cur; for (int s2 = 0; s2 < k; ++s2) bm[s2] = mp[s2]; }
        } else {
            for (int j2 = optr[s]; j2 < optr[s + 1]; ++j2) tx[occ[j2]] = (uint8_t)old;
        }
    }
    best_out[r] = best;
    rng_out[2 * r] = (uint)(rs >> 32);
    rng_out[2 * r + 1] = (uint)(rs & 0xFFFFFFFFUL);
    tok_out[r] = ip[11];   // completion token
"""


def _kl_kernel():
    if "kl" not in _K:
        _K["kl"] = mx().fast.metal_kernel(
            name="beale_kl_anneal",
            input_names=["pint", "pflt", "pmeta", "A", "cprob", "mp_in", "bm_in", "best_in", "rng_in",
                         "ctx", "tab7", "tab6", "tab5", "tab4", "ip", "fp"],
            output_names=["mp_out", "bm_out", "best_out", "rng_out", "tok_out"], source=_KL_SRC, header=_KL_HDR)
    return _K["kl"]


_LMGPU = None


def lm_gpu():
    """The keyless LM tables as GPU arrays (about 2.1 GB, uploaded once per process)."""
    global _LMGPU
    if _LMGPU is None:
        from beale.keyless_b3 import lm
        M = lm()
        m = mx()
        _LMGPU = {"ctx": m.array(np.asarray(M["ctx"], np.int32)), "tab7": m.array(np.asarray(M["tab7"], np.uint8)),
                  "tab6": m.array(np.asarray(M["tab6"], np.uint8)), "tab5": m.array(np.asarray(M["tab5"], np.uint8)),
                  "tab4": m.array(np.asarray(M["tab4"], np.uint8)),
                  "A": m.array(np.asarray(M["A"], np.float32).ravel())}
        m.eval(*_LMGPU.values())
    return _LMGPU


class KLProblems:
    """Per-problem arrays (keyless_b3.prepare + CRP tables) packed for the kernel."""

    def __init__(self, ciphers, thetas=None):
        from beale.keyless_b3 import est_theta, lm, prepare
        M = lm()
        self.P = []
        ints, flts, meta = [], [], []
        oi = of = 0
        pn, pk = [], []
        for j, c in enumerate(ciphers):
            vals, sym, k, occ_ptr, occ, csz, prev_s, prev_g, next_s, next_g = prepare(c)
            n = len(sym)
            theta = (thetas[j] if thetas is not None and thetas[j] else est_theta(n, k, M["pinit"], M["eng"]))
            apL = theta * M["pinit"]
            CR = np.array([[math.lgamma(a) - math.lgamma(a + mm) for mm in range(n + 1)] for a in apL])
            self.P.append({"vals": vals, "sym": sym, "k": k, "n": n, "theta": theta, "csz": csz, "prev_s": prev_s,
                           "prev_g": prev_g, "apL": apL})
            row = [n, k]
            for v in (sym, occ, occ_ptr, csz, prev_s, prev_g, next_s, next_g):
                row.append(oi)
                ints.append(np.asarray(v, np.int32))
                oi += len(v)
            for v in (np.log(apL), CR.ravel()):
                row.append(of)
                flts.append(np.asarray(v, np.float32))
                of += len(v)
            meta.append(row)
            pn.append(n); pk.append(k)
        m = mx()
        self.arr = [m.array(np.concatenate(ints)), m.array(np.concatenate(flts)),
                    m.array(np.array(meta, np.int32).ravel())]
        self.NM = int(-(-max(pn) // 32) * 32)
        self.KM = int(max(pk))


def kl_anneal_chains(probs, chain_prob, init_maps, seeds, stages, wL=1.0, wC=1.0, wA=1.0, polish_sweeps=3,
                     seg_moves=4_000_000):
    """keyless_b3._multi on the GPU for chains of several problems: chain r anneals problem chain_prob[r] from
    init_maps[r] (length k of that problem) through `stages` (keyless_b3.stage dicts), then the greedy polish.
    -> list of best maps (np.int64 arrays)."""
    m = mx()
    LM = lm_gpu()
    R = len(chain_prob)
    KM, NM = probs.KM, probs.NM
    mp0 = np.zeros((R, KM), np.uint8)
    for r, mm in enumerate(init_maps):
        mp0[r, :len(mm)] = mm
    mp = m.array(mp0.ravel())
    bm = m.array(mp0.ravel())
    best = m.full((R,), -3.0e38, m.float32)
    sd = splitmix64(seeds)
    rng = m.array(np.stack([(sd >> np.uint64(32)).astype(np.uint32), (sd & np.uint64(0xFFFFFFFF)).astype(np.uint32)],
                           1).ravel())
    cprob = m.array(np.asarray(chain_prob, np.int32))
    ks = [probs.P[p]["k"] for p in chain_prob]
    nst = len(stages)
    for stg in range(nst + 1):
        pol = stg == nst
        st = stages[nst - 1] if pol else stages[stg]
        if pol:
            iters_by_chain = [polish_sweeps * k * 25 for k in ks]
            iters = max(iters_by_chain)
        else:
            iters = int(st["moves"])
        reset = 1 if (pol or stg == nst - 1 or stg == 0) else 0
        seg = max(500, min(20_000, int(seg_moves // max(R, 1))))   # short calls: other GPU jobs interleave
        it0 = 0
        first = True
        while first or it0 < iters:
            it1 = min(iters, it0 + seg)
            nonce = _nonce()
            ip = np.array([R, it0, it1, max(iters, 1), 1 if first else 0, 1 if pol else 0, reset,
                           int(st.get("bmax", 6)), KM, stg, polish_sweeps, nonce], np.int32)
            fp = np.array(list(st["w"]) + [st["T0"], st["T1"], 0.0 if pol else st.get("pblock", 0.0), wL, wC, wA],
                          np.float32)
            snap = [np.array(x) for x in (mp, bm, best, rng)]   # host copy: a retry restarts from it
            try:
                res = _kl_kernel()(
                    inputs=probs.arr + [LM["A"]] + [cprob, mp, bm, best, rng, LM["ctx"], LM["tab7"],
                                                    LM["tab6"], LM["tab5"], LM["tab4"], m.array(ip), m.array(fp)],
                    template=[("NM", NM)], grid=(R, 1, 1), threadgroup=(32, 1, 1),
                    output_shapes=[(R * KM,), (R * KM,), (R,), (2 * R,), (R,)],
                    output_dtypes=[m.uint8, m.uint8, m.float32, m.uint32, m.int32])
                m.eval(*res)
                _check_tokens(res[-1], nonce, np.asarray(res[2]))
            except RuntimeError as e:   # macOS GPU watchdog (raised, or a call that did not finish): retry shorter
                if not _retryable(e, kl_anneal_chains):
                    raise
                seg = max(500, seg // 2)
                mp, bm, best, rng = [m.array(x) for x in snap]
                continue
            mp, bm, best, rng = res[:4]
            first = False
            it0 = it1
    bmh = np.asarray(bm).reshape(R, KM)
    kl_anneal_chains.last_best = np.asarray(best).astype(np.float64)
    return [bmh[r, :ks[r]].astype(np.int64) for r in range(R)]


def solve_kl(ciphers, cfg=None, seeds=(0,), truths=None, restart_mult=1, **kw):
    """keyless_b3.solve for several ciphers in one GPU run (gazetteer / cribs off). The random init maps and the
    screening follow solve() exactly (same numpy rng calls); restart_mult > 1 adds independent chains from fresh
    random maps. Scores and components are re-computed on the CPU by keyless_b3's own functions."""
    from beale.keyless_b3 import DEFAULT, _TB, _components, _lm_full, _lmw_full, lm, score_map
    cfg = {**DEFAULT, **(cfg or {})}
    if cfg.get("gaz") or cfg.get("cribs"):
        raise NotImplementedError("gazetteer / crib terms are not ported")
    M = lm()
    pinit = M["pinit"]
    P = KLProblems(ciphers, thetas=[cfg.get("theta")] * len(ciphers))
    R = int(cfg["restarts"])
    stages = cfg["stages"]
    plan = []   # per problem: (init maps, seeds)
    screen_inits = []
    for j, (c, sd) in enumerate(zip(ciphers, seeds)):
        k = P.P[j]["k"]
        rng = np.random.default_rng(sd)
        init = rng.choice(26, size=(R, k), p=pinit).astype(np.int64)
        sds = rng.integers(1, 2 ** 31 - 1, R).astype(np.int64)
        if restart_mult > 1:
            extra = np.random.default_rng(sd + 7_777_777)
            init = np.concatenate([init, extra.choice(26, size=(R * (restart_mult - 1), k), p=pinit)])
            sds = np.concatenate([sds, extra.integers(1, 2 ** 31 - 1, R * (restart_mult - 1))])
        if cfg.get("screen_restarts"):
            R1 = int(cfg["screen_restarts"]) * restart_mult
            screen_inits.append((rng.choice(26, size=(R1, k), p=pinit).astype(np.int64),
                                 rng.integers(1, 2 ** 31 - 1, R1).astype(np.int64)))
        plan.append([init, sds])
    t0 = time.time()
    common = dict(wL=cfg["wL"], wC=cfg["wC"], wA=cfg["wA"], **kw)
    if cfg.get("screen_restarts"):
        cp, im, sd_ = [], [], []
        for j, (i1, s1) in enumerate(screen_inits):
            cp += [j] * len(i1); im += list(i1); sd_ += list(s1)
        maps1 = kl_anneal_chains(P, cp, im, sd_, stages[:1], polish_sweeps=0, **common)
        wlast = np.asarray(stages[-1]["w"], float)
        cp = np.asarray(cp)
        for j in range(len(ciphers)):
            pj = P.P[j]
            idx = np.flatnonzero(cp == j)
            sc1 = []
            for r in idx:
                m_ = maps1[r]
                lmv = _lmw_full(m_[pj["sym"]], pj["n"], wlast, _TB(M))
                sc1.append(lmv * cfg["wL"] + _comp_score(m_, pj, M, cfg))
            keep = idx[np.argsort(-np.asarray(sc1))[:len(plan[j][0])]]
            plan[j][0] = np.array([maps1[r] for r in keep])
        stages = stages[1:]
    cp, im, sd_ = [], [], []
    for j, (init, sds) in enumerate(plan):
        cp += [j] * len(init); im += list(init); sd_ += list(sds)
    maps = kl_anneal_chains(P, cp, im, sd_, stages, polish_sweeps=int(cfg["polish"]), **common)
    secs = time.time() - t0
    cp = np.asarray(cp)
    out = []
    wlast = np.asarray(cfg["stages"][-1]["w"], float)
    for j in range(len(ciphers)):
        pj = P.P[j]
        idx = np.flatnonzero(cp == j)
        scores = []
        for r in idx:
            m_ = maps[r]
            scores.append(_lmw_full(m_[pj["sym"]], pj["n"], wlast, _TB(M)) * cfg["wL"] + _comp_score(m_, pj, M, cfg))
        scores = np.asarray(scores)
        b = int(np.argmax(scores))
        mp = maps[idx[b]]
        rec = {"n": pj["n"], "k": pj["k"], "theta": pj["theta"], "score": float(scores[b]),
               "lm7_per_letter": float(_lm_full(mp[pj["sym"]], pj["n"], 7, _TB(M)) / max(1, pj["n"] - 6)),
               "text": "".join(chr(97 + mp[s_]) for s_ in pj["sym"]),
               "restart_scores": [round(float(x), 3) for x in scores], "secs_batch": round(secs, 1)}
        if truths is not None and truths[j] is not None:
            tr = np.asarray(truths[j])
            rec["acc"] = float((mp[pj["sym"]] == tr[:pj["n"]]).mean())
            tm = np.array([np.bincount(tr[:pj["n"]][pj["sym"] == s_], minlength=26).argmax() for s_ in range(pj["k"])],
                          np.int64)
            rec["truth_score"] = score_map(list(ciphers[j]), tm, cfg, theta=pj["theta"])["score"]
        out.append(rec)
    return out


def _comp_score(m_, pj, M, cfg):
    """wC * CRP + wA * ADJ by keyless_b3._components (float64)."""
    from beale.keyless_b3 import _TB, _components, word_tables
    apL = pj["apL"]
    pref_ptr, pref_words, wlet, woff, wlen, wbonus, wcap, maxwl = word_tables([])
    _, CRP, ADJ, _ = _components(np.asarray(m_, np.int64), pj["sym"], pj["n"], pj["k"], pj["csz"], pj["prev_s"],
                                 pj["prev_g"], 4, _TB(M), M["A"], apL, np.log(apL),
                                 np.array([math.lgamma(a) for a in apL]), pref_ptr, pref_words, wlet, woff, wlen,
                                 wbonus, wcap)
    return cfg["wC"] * CRP + cfg["wA"] * ADJ


def kl_parity(tags=("ref", "blocks", "screen32"), restart_mult=1):
    """Statistical parity vs the CPU tune runs (data/derived/keyless_b3/runs/tune.w*.jsonl): the same synthetic
    ciphers, configurations and seeds (so the same random init maps), solved on the GPU; compares the best score,
    accuracy and search success (score >= the planted map's score) per configuration."""
    from beale.keyless_b3 import _seed, load_runs, synth_cipher
    rows = [r for r in load_runs("tune") if r["job"].get("tag") in tags]
    rep = {"rows": [], "summary": {}}
    for tag in tags:
        rr = sorted([r for r in rows if r["job"]["tag"] == tag], key=lambda r: r["id"])
        if not rr:
            continue
        cs, truths, seeds = [], [], []
        for r in rr:
            job = r["job"]
            cseed = _seed(f"{job['id'].split('_')[0]}_{job['kind']}_{job['n']}_{job['ratio']}_{job['rep']}")
            c, p, K = synth_cipher(job["n"], job["ratio"], job["kind"], cseed)
            assert len(c) == r["n"] and len(set(c.tolist())) == r["k"], r["id"]
            cs.append(c.tolist()); truths.append(p); seeds.append(_seed(job["id"]))
        t = time.time()
        res = solve_kl(cs, rr[0]["cfg"], seeds=seeds, truths=truths, restart_mult=restart_mult)
        secs = time.time() - t
        for r, g in zip(rr, res):
            rep["rows"].append({"id": r["id"], "tag": tag, "cpu_score": r["score"], "gpu_score": g["score"],
                                "cpu_acc": r.get("acc"), "gpu_acc": g.get("acc"), "truth_score": r.get("truth_score"),
                                "gpu_truth_score": g.get("truth_score"), "cpu_secs": r["secs"]})
        cz = np.array([r["score"] for r in rr]); gz = np.array([g["score"] for g in res])
        ca = np.array([r["acc"] for r in rr]); ga = np.array([g["acc"] for g in res])
        tz = np.array([r["truth_score"] for r in rr])
        rep["summary"][tag] = {"n": len(rr), "gpu_secs": round(secs, 1), "cpu_secs": round(float(sum(r["secs"] for r in rr)), 1),
                               "cpu_mean_acc": float(ca.mean()), "gpu_mean_acc": float(ga.mean()),
                               "cpu_search_ok": int((cz >= tz - 1e-6).sum()), "gpu_search_ok": int((gz >= tz - 1e-6).sum()),
                               "mean_score_diff": float((gz - cz).mean()), "signflip_p_score": signflip_p(gz - cz),
                               "signflip_p_acc": signflip_p(ga - ca), "restart_mult": restart_mult}
        print(tag, rep["summary"][tag], flush=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / f"kl_parity{'' if restart_mult == 1 else f'_x{restart_mult}'}.json").write_text(json.dumps(rep, indent=1))
    return rep


def kl_replicates(tags=("ref",), reps=8):
    """Parity by replication: each CPU tune cipher is solved `reps` times on the GPU (fresh seeds, same config);
    for every cipher the CPU run's score is placed in the GPU runs' distribution (mid-rank PIT). Under parity
    the PITs are uniform; also compares accuracy and search success rates over all runs."""
    from beale.keyless_b3 import _seed, load_runs, synth_cipher
    rows = [r for r in load_runs("tune") if r["job"].get("tag") in tags]
    rep = {"tags": {}, "reps": reps}
    for tag in tags:
        rr = sorted([r for r in rows if r["job"]["tag"] == tag], key=lambda r: r["id"])
        cs, truths, seeds, owner = [], [], [], []
        for i, r in enumerate(rr):
            job = r["job"]
            cseed = _seed(f"{job['id'].split('_')[0]}_{job['kind']}_{job['n']}_{job['ratio']}_{job['rep']}")
            c, p, K = synth_cipher(job["n"], job["ratio"], job["kind"], cseed)
            for k in range(reps):
                cs.append(c.tolist()); truths.append(p); seeds.append(_seed(job["id"]) + 1_000_003 * (k + 1))
                owner.append(i)
        t = time.time()
        res = solve_kl(cs, rr[0]["cfg"], seeds=seeds, truths=truths)
        secs = time.time() - t
        owner = np.asarray(owner)
        pits, per = [], []
        for i, r in enumerate(rr):
            g = [res[j] for j in np.flatnonzero(owner == i)]
            gz = np.array([x["score"] for x in g])
            pit = (float((gz < r["score"]).sum()) + 0.5 * float((gz == r["score"]).sum()) + 0.5) / (len(gz) + 1)
            pits.append(pit)
            per.append({"id": r["id"], "cpu_score": r["score"], "cpu_acc": r["acc"], "truth_score": r["truth_score"],
                        "gpu_scores": [round(float(x), 2) for x in gz], "gpu_accs": [round(x["acc"], 3) for x in g],
                        "pit": pit})
        ga = np.array([x["acc"] for x in res]); gz = np.array([x["score"] for x in res])
        gt = np.array([x["truth_score"] for x in res])
        ca = np.array([r["acc"] for r in rr]); cz = np.array([r["score"] for r in rr])
        ct = np.array([r["truth_score"] for r in rr])
        pits = np.array(pits)
        ks_d, ks_p = ks_2samp(pits, np.linspace(0.5 / 1000, 1 - 0.5 / 1000, 1000))
        rep["tags"][tag] = {"n_ciphers": len(rr), "gpu_runs": len(res), "gpu_secs": round(secs, 1),
                            "cpu_secs_per_run": round(float(np.mean([r["secs"] for r in rr])), 1),
                            "cpu_mean_acc": float(ca.mean()), "gpu_mean_acc": float(ga.mean()),
                            "cpu_search_ok_rate": float(np.mean(cz >= ct - 1e-6)),
                            "gpu_search_ok_rate": float(np.mean(gz >= gt - 1e-6)),
                            "cpu_solved_rate_acc0.9": float(np.mean(ca >= 0.9)), "gpu_solved_rate_acc0.9": float(np.mean(ga >= 0.9)),
                            "pit_mean": float(pits.mean()), "pit_ks_uniform_p": ks_p, "per_cipher": per}
        print(tag, {k: v for k, v in rep["tags"][tag].items() if k != "per_cipher"}, flush=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "kl_replicates.json").write_text(json.dumps(rep, indent=1))
    return rep


# ================================================================================================ tests (numpy only)
def ks_2samp(x, y):
    """Two-sample Kolmogorov-Smirnov statistic and asymptotic p-value."""
    x, y = np.sort(np.asarray(x, float)), np.sort(np.asarray(y, float))
    z = np.concatenate([x, y])
    d = float(np.max(np.abs(np.searchsorted(x, z, "right") / len(x) - np.searchsorted(y, z, "right") / len(y))))
    ne = len(x) * len(y) / (len(x) + len(y))
    lam = (math.sqrt(ne) + 0.12 + 0.11 / math.sqrt(ne)) * d
    p = 2 * sum((-1) ** (k - 1) * math.exp(-2 * k * k * lam * lam) for k in range(1, 101))
    return d, float(min(1.0, max(0.0, p)))


def signflip_p(d, n_perm=20000, seed=0):
    """Two-sided paired sign-flip permutation p-value for mean(d) = 0."""
    d = np.asarray(d, float)
    rng = np.random.default_rng(seed)
    obs = abs(d.mean())
    sims = np.abs((rng.choice([-1.0, 1.0], size=(n_perm, len(d))) * d).mean(1))
    return float((1 + (sims >= obs - 1e-15).sum()) / (n_perm + 1))


def perm_p(x, y, n_perm=20000, seed=0):
    """Two-sided permutation p-value for a difference in means of two independent samples."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    z = np.concatenate([x, y])
    rng = np.random.default_rng(seed)
    obs = abs(x.mean() - y.mean())
    cnt = 0
    for _ in range(n_perm):
        q = rng.permutation(z)
        cnt += abs(q[:len(x)].mean() - q[len(x):].mean()) >= obs - 1e-15
    return float((1 + cnt) / (n_perm + 1))


def ms_starts(c, S, seed, restarts, minspan=20, npos=40):
    """closure_extra.solve_ms's start boundaries and seeds (identical construction)."""
    from beale.closure_extra import ENG, LAM, _grid_starts, _random_bounds, dict_template
    from beale.m6_keysearch import P4
    c = np.ascontiguousarray(c, np.int64)
    maxv = int(c.max())
    F = dict_template()
    rng = np.random.default_rng(seed)
    gs, gB = _grid_starts(c, S, F, P4, ENG, LAM, maxv, minspan, npos)
    order = np.argsort(-gs)
    starts = []
    for i in order:
        if gs[i] <= -1e8 or len(starts) >= restarts // 2:
            break
        starts.append(gB[i])
    while len(starts) < restarts:
        starts.append(_random_bounds(S, maxv, rng, minspan))
    return np.array(starts, np.int64), np.array([seed * 1000 + r for r in range(restarts)], np.int64)


def solve_ms_batch(ciphers, S, seeds, restarts=None, iters=None, chain_mult=1, **kw):
    """closure_extra.solve_ms for every cipher (problem p uses seed seeds[p]): best of `restarts` chains (times
    chain_mult extra chains from the same starts, if asked). -> list of (score, B, cuts, decode) with the score
    re-computed in float64 by m7_alpha_bands._score."""
    from beale.closure_extra import ENG, ITERS_PER_SECTION, LAM, RESTARTS, decode_ms
    from beale.m6_keysearch import P4
    from beale.m7_alpha_bands import _score
    restarts = restarts or RESTARTS
    iters = iters or ITERS_PER_SECTION * S
    B0, sds, prob = [], [], []
    for p, (c, sd) in enumerate(zip(ciphers, seeds)):
        b, s_ = ms_starts(c, S, sd, restarts)
        for rep in range(chain_mult):
            B0.append(b)
            sds.append(s_ * 7919 + rep * 104729 + 1)
            prob += [p] * restarts
    B0 = np.concatenate(B0)
    sds = np.concatenate(sds)
    _, Bs, Cs = ms_anneal_chains(ciphers, prob, B0, sds, S, iters, **kw)
    out = []
    prob = np.asarray(prob)
    for p, c in enumerate(ciphers):
        c = np.ascontiguousarray(c, np.int64)
        best = None
        for r in np.flatnonzero(prob == p):
            dec = decode_ms(c, Bs[r], Cs[r], S)
            sc = float(_score(dec, P4, ENG, LAM))
            if best is None or sc > best[0]:
                best = (sc, Bs[r], Cs[r], "".join(chr(97 + int(x)) for x in dec))
        out.append(best)
    return out


def ms_parity(n_ctrl_max=None):
    """Statistical parity vs closure_extra's CPU rows: the 720 nulls (identical shuffled ciphers, same seeds for
    the starts) and the finished positive controls (identical control ciphers)."""
    from beale.closure_extra import (DER, N_CTRL_SHUF, SPAN, TARGETS, _rows, _stable_seed, register_letters,
                                     sectioned_key)
    from beale.m7_alpha_bands import encode as alpha_encode, english
    rep = {"null": {}, "ctrl": []}
    t_all = time.time()
    nulls = _rows(DER / "alpha_null.jsonl")
    for S_ in (2, 3, 4):
        for tgt in ["B3", "B1_part2", "B1", "B2"]:
            rows = sorted([r for r in nulls if r["S"] == S_ and r["target"] == tgt], key=lambda r: r["j"])
            if not rows:
                continue
            cs, seeds = [], []
            for r in rows:
                j = r["j"]
                rng = np.random.default_rng(10_000 + 97 * j + 7 * S_ + len(tgt))
                cs.append(rng.permutation(TARGETS[tgt]))
                seeds.append(50_000 + j)
            t = time.time()
            res = solve_ms_batch(cs, S_, seeds)
            secs = time.time() - t
            g = np.array([x[0] for x in res])
            cpu = np.array([r["score"] for r in rows])
            ks_d, ks_p = ks_2samp(g, cpu)
            row = {"n": len(g), "cpu_mean": float(cpu.mean()), "gpu_mean": float(g.mean()), "cpu_sd": float(cpu.std()),
                   "gpu_sd": float(g.std()), "mean_paired_diff": float((g - cpu).mean()),
                   "sd_paired_diff": float((g - cpu).std()), "ks_d": ks_d, "ks_p": ks_p,
                   "signflip_p": signflip_p(g - cpu),
                   "gpu_secs": round(secs, 1), "cpu_secs": round(float(sum(r["sec"] for r in rows)), 1)}
            rep["null"][f"{tgt}_S{S_}"] = row
            print(tgt, S_, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in row.items()}, flush=True)
    ctrl = _rows(DER / "alpha_ctrl.jsonl")
    if n_ctrl_max:
        ctrl = ctrl[:n_ctrl_max]
    by_S = {}
    for r in ctrl:
        by_S.setdefault(r["S_fit"], []).append(r)
    for S_fit, rows in by_S.items():
        cs, seeds, pts, shuf_cs, shuf_seeds = [], [], [], [], []
        for r in rows:
            kind, S_true, L, i = r["kind"], r["S_true"], r["n"], r["i"]
            rng = np.random.default_rng(_stable_seed(kind, S_true, S_fit, L, i))
            key, bounds = sectioned_key(SPAN[L], S_true, rng)
            pt = english(L, rng) if kind == "english" else register_letters(L, rng)
            c = alpha_encode(pt, key, rng)
            seed0 = 1 + i + 100 * S_true + 10_000 * S_fit + (0 if kind == "english" else 777)
            cs.append(c)
            seeds.append(seed0)
            pts.append(pt)
            for j in range(N_CTRL_SHUF):
                shuf_cs.append(rng.permutation(c))
                shuf_seeds.append(seed0 * 7 + 3 + j)
        t = time.time()
        res = solve_ms_batch(cs + shuf_cs, S_fit, seeds + shuf_seeds)
        secs = time.time() - t
        for k, r in enumerate(rows):
            sc, B, cuts, dec = res[k]
            acc = float(np.mean(np.frombuffer(dec.encode(), np.uint8).astype(np.int64) - 97 == pts[k]))
            sh = [res[len(rows) + k * N_CTRL_SHUF + j][0] for j in range(N_CTRL_SHUF)]
            rep["ctrl"].append({"kind": r["kind"], "S_true": r["S_true"], "S_fit": S_fit, "n": r["n"], "i": r["i"],
                                "cpu_acc": r["acc"], "gpu_acc": acc, "cpu_score": r["score"], "gpu_score": sc,
                                "cpu_shuf": r["shuf"], "gpu_shuf": sh, "cpu_fit_bounds": r["fit_bounds"],
                                "gpu_fit_bounds": [int(x) for x in B[1:-1]]})
        print(f"controls S_fit={S_fit}: {len(rows)} in {secs:.0f}s (cpu {sum(r['sec'] for r in rows):.0f}s)", flush=True)
    if rep["ctrl"]:
        ca = np.array([r["cpu_acc"] for r in rep["ctrl"]])
        ga = np.array([r["gpu_acc"] for r in rep["ctrl"]])
        cz = np.array([r["cpu_score"] for r in rep["ctrl"]])
        gz = np.array([r["gpu_score"] for r in rep["ctrl"]])
        rep["ctrl_summary"] = {"n": len(ca), "cpu_mean_acc": float(ca.mean()), "gpu_mean_acc": float(ga.mean()),
                               "cpu_solved_0.9": int((ca >= 0.9).sum()), "gpu_solved_0.9": int((ga >= 0.9).sum()),
                               "mean_score_diff": float((gz - cz).mean()), "signflip_p": signflip_p(gz - cz),
                               "acc_signflip_p": signflip_p(ga - ca)}
        print(rep["ctrl_summary"], flush=True)
    rep["total_gpu_secs"] = round(time.time() - t_all, 1)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "ms_parity.json").write_text(json.dumps(rep, indent=1))
    return rep


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["ms-parity", "kl-parity", "kl-replicates"])
    ap.add_argument("--n", type=int, default=None)
    ap.add_argument("--tags", default="ref,blocks,screen32")
    ap.add_argument("--mult", type=int, default=1)
    a = ap.parse_args(argv)
    if a.cmd == "ms-parity":
        ms_parity(a.n)
    elif a.cmd == "kl-parity":
        kl_parity(tuple(a.tags.split(",")), restart_mult=a.mult)
    else:
        kl_replicates(tuple(a.tags.split(",")), reps=a.n or 8)


if __name__ == "__main__":
    main()
