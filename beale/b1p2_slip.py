"""M8.22: raise the power of the slipped-key search for B1 part 2 (B1[206:], 314 numbers, max 2906).

Diagnosis (where planted Beale-slipped keys are lost), a slip-tolerant candidate statistic, its null and
power, and the corpus run over the GPU stream cache (CPU numba only; read-only on the cache).

Candidate statistic "udp" (unigram decade DP). Number n names word s + n - 1 + D(decade of n) (the
drift_refine marker model). Each decoded letter carries independent evidence llr = log2 P(English letter) /
P(word initial) (m6_keysearch.LLR), so with letters grouped by the decade of their number, the best
cumulative offset path over the occupied decades,

    V_b(a) = U_b(a) + max_delta [ V_{b+1}(a + delta) - pen * slip_cost(delta) ],  U_b(a) = sum_{n in b} llr[W[a+n-1]]

is an exact Viterbi over every start at once (O(words x (letters + decades x steps))). A slip then costs
only the penalty, not every later letter. udp(s) = V_0(s). Unlike quadgrams, unigram evidence does not need
four consecutive cipher letters to share one offset, which is what a slip breaks.

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.b1p2_slip diag [--trials 200]
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.b1p2_slip null ...
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.b1p2_slip run --part i/n ...
See results/b1p2_slip_power.md.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit, prange

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import drift_refine as D  # noqa: E402
from beale.m6_keysearch import LLR, P4, slide_llr, slide_scores, word_initials  # noqa: E402

OUT = ROOT / "data/derived/b1p2_slip"
UDP_STEPS = np.array([0, 1, -1, 2, -2, 9, -9, 10, -10, 11, -11, 20, -20], np.int64)
UDP_COSTS = np.array([D.slip_cost(int(d)) for d in UDP_STEPS], np.float64)
LLR_F = np.asarray(LLR, np.float64)
OOR = -6.0     # llr of a letter that falls outside the book
PEN_UDP_DEFAULT = 12.0


class Blocks:
    """Cipher numbers grouped by occupied decade (ascending)."""

    def __init__(self, c):
        c = np.asarray(c, np.int64)
        blk = (c - 1) // 10
        order = np.argsort(blk, kind="stable")
        self.cvals = c[order]
        ub, cnt = np.unique(blk, return_counts=True)
        self.ptr = np.concatenate([[0], np.cumsum(cnt)]).astype(np.int64)
        self.nbk = len(ub)
        self.maxc = int(c.max())


@njit(parallel=True, cache=True)
def udp_core(W, cvals, ptr, llr, pen, steps, costs, oor):
    NW = W.shape[0]
    nbk = ptr.shape[0] - 1
    V = np.zeros(NW)
    V2 = np.empty(NW)
    for bb in range(nbk):
        b = nbk - 1 - bb
        for a in prange(NW):
            u = 0.0
            for q in range(ptr[b], ptr[b + 1]):
                j = a + cvals[q] - 1
                u += llr[W[j]] if j < NW else oor
            if bb == 0:
                best = 0.0
            else:
                best = -1e300
                for k in range(steps.shape[0]):
                    a2 = a + steps[k]
                    if a2 >= 0 and a2 < NW:
                        v = V[a2] - pen * costs[k]
                        if v > best:
                            best = v
            V2[a] = u + best
        for a in prange(NW):
            V[a] = V2[a]
    return V


def udp(W, blocks, pen):
    """udp(s) for s = 0 .. len(W) - maxc (0-based start of number 1), in bits."""
    W = np.ascontiguousarray(W, np.int64)
    V = udp_core(W, blocks.cvals, blocks.ptr, LLR_F, float(pen), UDP_STEPS, UDP_COSTS, OOR)
    N = len(W) - blocks.maxc + 1
    return V[:max(N, 1)]


def rank_of(sc, s0):
    return int((sc > sc[s0]).sum()) + 1


@njit(cache=True)
def peaks(sc, r):
    """Indices s with sc[s] = max(sc[s-r : s+r+1]) (first of ties), i.e. non-maximum suppression at radius r."""
    n = sc.shape[0]
    out = np.empty(n, np.int64)
    m = 0
    for s in range(n):
        v = sc[s]
        ok = True
        for t in range(max(0, s - r), min(n, s + r + 1)):
            if sc[t] > v or (sc[t] == v and t < s):
                ok = False
                break
        if ok:
            out[m] = s
            m += 1
    return out[:m]


def nms_rank(sc, s0, p0, pk=None, r=12):
    """Rank of sc[s0] among the peaks (radius r) that are not within r of the true start p0."""
    pk = peaks(sc, r) if pk is None else pk
    far = np.abs(pk - p0) > r
    return int((sc[pk[far]] > sc[s0]).sum()) + 1


def topk_peaks(sc, k, r=12):
    pk = peaks(sc, r)
    return pk[np.argsort(sc[pk])[::-1][:k]]


def best_near(sc, p, w=12):
    lo = max(0, p - w)
    return lo + int(np.argmax(sc[lo:p + w + 1]))


@njit(cache=True)
def udp_profile(W, c, s, bpos, nbk, llr, pen, w, R, oor):
    """Viterbi traceback of the udp path near start s: offset per occupied decade in [-R, R], the first one
    within [-w, w], transitions cost pen * slip_cost. -> profile (int64[nbk])."""
    nd = 2 * R + 1
    U = np.zeros((nbk, nd))
    NW = W.shape[0]
    for i in range(c.shape[0]):
        b = bpos[i]
        for k in range(nd):
            j = s + c[i] - 1 + k - R
            U[b, k] += llr[W[j]] if (j >= 0 and j < NW) else oor
    C = np.empty((nd, nd))
    for k in range(nd):
        for k2 in range(nd):
            C[k, k2] = pen * D.slip_cost(k2 - k)
    V = np.empty((nbk, nd))
    arg = np.zeros((nbk, nd), np.int64)
    for k in range(nd):
        V[0, k] = U[0, k] if abs(k - R) <= w else -1e300
    for b in range(1, nbk):
        for k2 in range(nd):
            best, bk = -1e301, 0
            for k in range(nd):
                v = V[b - 1, k] - C[k, k2]
                if v > best:
                    best, bk = v, k
            V[b, k2] = U[b, k2] + best
            arg[b, k2] = bk
    k = int(np.argmax(V[nbk - 1]))
    prof = np.empty(nbk, np.int64)
    for b in range(nbk - 1, -1, -1):
        prof[b] = k - R
        k = arg[b, k]
    return prof


@njit(cache=True)
def path_quad(W, c, s, prof, bpos, p4, floor):
    """Mean quadgram log10-prob of the decode along an offset profile."""
    n = c.shape[0]
    L = np.empty(n, np.int64)
    NW = W.shape[0]
    for i in range(n):
        j = s + c[i] - 1 + prof[bpos[i]]
        L[i] = W[j] if (j >= 0 and j < NW) else -1
    t = 0.0
    for j in range(n - 3):
        a, b, cc, d = L[j], L[j + 1], L[j + 2], L[j + 3]
        if a < 0 or b < 0 or cc < 0 or d < 0:
            t += floor
        else:
            t += p4[((a * 26 + b) * 26 + cc) * 26 + d]
    return t / (n - 3)


@njit(parallel=True, cache=True)
def path_scores(W, c, starts, bpos, nbk, llr, pen, w, R, oor, p4, floor):
    """For each start: the udp traceback profile and the quadgram mean of the decode along it."""
    m = starts.shape[0]
    out = np.empty(m)
    for k in prange(m):
        prof = udp_profile(W, c, starts[k], bpos, nbk, llr, pen, w, R, oor)
        out[k] = path_quad(W, c, starts[k], prof, bpos, p4, floor)
    return out


def path_z(W, cp, starts, sc, pen_udp=PEN_UDP_DEFAULT):
    p = D._params({})
    q = path_scores(np.ascontiguousarray(W, np.int64), cp.c, np.asarray(starts, np.int64), cp.bpos, cp.nbk, LLR_F,
                    float(pen_udp), p["window"], p["R"], OOR, P4, D.FLOOR)
    return (q - sc.mean()) / sc.std()


@njit(parallel=True, cache=True)
def refine_init_batch(W, c, starts, inits, p4, floor, bpos, bptr, bidx, nbk, w, R, pen, steps, max_seg, max_iter):
    """drift_refine.refine_core from given initial profiles (inits[k]) instead of the best constant offset."""
    m = starts.shape[0]
    out = np.empty((m, 6))
    profs = np.empty((m, nbk), np.int64)
    for k in prange(m):
        prof = inits[k].copy()
        tot, cost, it, raw0, b0, bt = D.refine_core(W, c, starts[k], p4, floor, bpos, bptr, bidx, nbk, w, R,
                                                    pen, steps, max_seg, max_iter, prof)
        out[k, 0] = tot
        out[k, 1] = cost
        out[k, 2] = it
        out[k, 3] = raw0
        out[k, 4] = b0
        out[k, 5] = bt
        profs[k] = prof
    return out, profs


def refine_two(W, cp, starts, pen_udp, pen=30.0):
    """Refine each start twice: from the best constant offset (drift_refine) and from the udp traceback profile.
    -> (out_const, out_udp) arrays as refine_batch's."""
    p = D._params({})
    W = np.ascontiguousarray(W, np.int64)
    starts = np.asarray(starts, np.int64)
    o1, _ = D.refine_batch(W, cp, starts, pen=pen)
    inits = np.empty((len(starts), cp.nbk), np.int64)
    for j, s in enumerate(starts):
        inits[j] = udp_profile(W, cp.c, int(s), cp.bpos, cp.nbk, LLR_F, float(pen_udp), p["window"], p["R"], OOR)
    o2, _ = refine_init_batch(W, cp.c, starts, inits, P4, D.FLOOR, cp.bpos, cp.bptr, cp.bidx, cp.nbk,
                              int(p["window"]), int(p["R"]), float(pen), D.MOVE_STEPS, int(p["max_seg"]),
                              int(p["max_iter"]))
    return o1, o2


def zs(x):
    return (x - x.mean()) / (x.std() + 1e-12)


# ------------------------------------------------------------------------------------- planted controls
def plant(rng, hosts, get, c_target, rate):
    """One synthetic key exactly as drift_refine.cal_synth plants it -> (W, cipher, plaintext, p0, events)."""
    n, nmax = len(c_target), int(c_target.max())
    wts = D.number_weights(c_target, nmax)
    while True:
        ih, ip = rng.choice(len(hosts), 2, replace=False)
        W, _ = get(ih)
        if len(W) >= nmax + 5000:
            break
    P = get(ip)[1]
    a = int(rng.integers(0, len(P) - n))
    pl = P[a:a + n]
    nums, words, ev = D.slipped_numbering(nmax, rate, rng)
    p0 = int(rng.integers(0, len(W) - words.max() - 100))
    cs = D.encode(pl, W[p0:], nums, words, wts, rng)
    return W, cs, pl, p0, ev


def host_pool(n_hf=60):
    hosts = D._hosts(n_hf)
    cache = {}

    def get(i):
        if i not in cache:
            cache[i] = (word_initials(hosts[i][1]), D._letters(hosts[i][1]))
        return cache[i]
    return hosts, get


def diag(trials=200, rate=D.DOI_SLIP_RATE, pens=(4.0, 8.0, 12.0), seed=8022, out=None):
    """Where are planted keys lost? Per trial: rank of the true start (best within +-12 of it) among all starts of
    its host under the plain quadgram score, plain unigram LLR, udp at several penalties and z-sum combinations;
    the refinement gain at the quadgram candidate (as drift_refine) and at the udp candidate, on the book's own
    and the pooled English scale."""
    T = D.targets()
    c_t = T["B1_part2"]
    rng = np.random.default_rng(seed)
    hosts, get = host_pool()
    pool = json.loads((OUT / "pooled_baseline.json").read_text())["B1_part2"]["quad"]
    rows = []
    t0 = time.time()
    for tr in range(trials):
        W, cs, pl, p0, ev = plant(rng, hosts, get, c_t, rate)
        cp = D.Cipher(cs)
        bl = Blocks(cs)
        sc = slide_scores(W, cs, P4)
        mu, sd = float(sc.mean()), float(sc.std())
        u = slide_llr(W, cs, LLR_F)
        r = {"trial": tr, "n_words": int(len(W)), "slips_true": len(ev), "p0": p0}
        s_q = best_near(sc, p0)
        r["rank_quad"] = rank_of(sc, s_q)
        r["nms_quad"] = nms_rank(sc, s_q, p0)
        r["z_quad"] = float((sc[s_q] - mu) / sd)
        r["rank_uni"] = rank_of(u, best_near(u, p0))
        zq = zs(sc)
        s_c = s_q
        for pen in pens:
            v = udp(W, bl, pen)[:len(sc)]
            s_u = best_near(v, p0)
            zv = zs(v)
            r[f"rank_udp{pen:g}"] = rank_of(v, s_u)
            r[f"nms_udp{pen:g}"] = nms_rank(v, s_u, p0)
            r[f"z_udp{pen:g}"] = float(zv[s_u])
            for wq in (0.5, 1.0, 2.0):
                comb = zv + wq * zq
                sb = best_near(comb, p0)
                r[f"rank_comb{pen:g}_{wq:g}"] = rank_of(comb, sb)
                r[f"nms_comb{pen:g}_{wq:g}"] = nms_rank(comb, sb, p0)
                if pen == pens[-1] and wq == 1.0:
                    s_c = sb
        # refinement gain at the quadgram candidate (as drift_refine) and at the comb candidate
        outs, _ = D.refine_batch(W, cp, [s_q, s_c])
        for lab, o in zip(("q", "u"), outs):
            r[f"gain_{lab}_own"] = float(((o[0] - 30 * o[1]) - o[5]) / cp.nq / sd)
            r[f"gain_{lab}_pool"] = float(((o[0] - 30 * o[1]) - o[5]) / cp.nq / pool["sd"])
            r[f"zref_{lab}_pool"] = float(((o[0] - 30 * o[1]) / cp.nq - pool["mean"]) / pool["sd"])
        rows.append(r)
        if (tr + 1) % 20 == 0:
            print(f"diag {tr + 1}/{trials} {time.time() - t0:.0f}s", flush=True)
    res = {"rate": rate, "trials": trials, "seed": seed, "pens": pens, "rows": rows}
    (out or OUT / "diag.json").write_text(json.dumps(res, indent=1))
    summarise_diag(rows, pens)
    return res


def summarise_diag(rows, pens):
    keys = sorted(k for k in rows[0] if k.startswith(("rank_", "nms_")))
    print("rank of the true start (fraction with rank <= k)")
    for k in keys:
        rk = np.array([r[k] for r in rows])
        print(f"  {k:14s}", " ".join(f"<={kk}:{(rk <= kk).mean():.2f}" for kk in (1, 3, 10, 30, 100, 300, 1000)),
              f"median {np.median(rk):.0f}")
    for lab in ("q", "u"):
        g = np.array([r[f"gain_{lab}_pool"] for r in rows])
        print(f"  gain_{lab}_pool: median {np.median(g):.2f}; >=3.46 {np.mean(g >= 3.46):.2f}; >=4.0 {np.mean(g >= 4.0):.2f};"
              f" >=4.5 {np.mean(g >= 4.5):.2f}")


# ------------------------------------------------------------------------------------- candidate features
PEN_UDP = 12.0      # design pilot: udp penalty (bits per unit slip)
TOPK = 10           # peaks per book and stream variant that are refined (pilot; frozen value in DESIGN)
NMS_R = 12


def cand_features(W, cp, bl, starts, sc, v, pool, pen_udp=PEN_UDP, resc=None):
    """Features of refined candidates (on the pooled English scale where they compare across books)."""
    o1, o2 = refine_two(W, cp, starts, pen_udp)
    mu_b, sd_b = float(sc.mean()), float(sc.std())
    mv, sv = float(v.mean()), float(v.std())
    nq = cp.nq
    rows = []
    for j, s in enumerate(starts):
        f = {"start": int(s) + 1, "zq_own": float((sc[s] - mu_b) / sd_b), "zudp_own": float((v[s] - mv) / sv),
             "resc": None if resc is None else float(resc[j])}
        for lab, o in (("c", o1[j]), ("u", o2[j])):
            pen_tot = o[0] - 30.0 * o[1]
            f[f"gain_{lab}"] = float((pen_tot - o[5]) / nq / pool["sd"])
            f[f"zref_{lab}"] = float((pen_tot / nq - pool["mean"]) / pool["sd"])
            f[f"slips_{lab}"] = int(o[1])
        f["zconst"] = float((o1[j][5] / nq - pool["mean"]) / pool["sd"])
        f["zraw"] = float((o1[j][3] / nq - pool["mean"]) / pool["sd"])
        f["gain_cu"] = max(f["gain_c"], f["gain_u"])
        f["zref_cu"] = max(f["zref_c"], f["zref_u"])
        rows.append(f)
    return rows


def score_book(W, c, pen_udp=PEN_UDP):
    """Plain sliding quadgram score, udp and the combined candidate score comb = z(udp) + z(quad) (book scale)."""
    W = np.ascontiguousarray(W, np.int64)
    sc = slide_scores(W, np.asarray(c, np.int64), P4)
    v = udp(W, Blocks(c), pen_udp)[:len(sc)]
    return sc, v, zs(v) + zs(sc)


TOPM = 200          # comb peaks per book and variant that are rescored along their udp path


def select(W, c, cp, pen_udp=PEN_UDP, topm=TOPM, topk=TOPK):
    """The candidate stage: comb peaks (radius 12) -> top-M -> rescored by z(path quad) + z(udp) -> order.
    -> (order of the top-M peaks by rescore, rescore values, comb-ordered peaks, sc, v)."""
    sc, v, comb = score_book(W, c, pen_udp)
    pk = peaks(comb, NMS_R)
    by_comb = pk[np.argsort(comb[pk])[::-1]]
    top = by_comb[:topm]
    resc = path_z(W, cp, top, sc, pen_udp) + (v[top] - v.mean()) / (v.std() + 1e-12)
    o = np.argsort(resc)[::-1]
    return top[o], resc[o], by_comb, sc, v


def control_trial(rng, hosts, get, c_t, rate, pool, topk=TOPK, pen_udp=PEN_UDP):
    W, cs, pl, p0, ev = plant(rng, hosts, get, c_t, rate)
    cp, bl = D.Cipher(cs), Blocks(cs)
    order, resc, by_comb, sc, v = select(W, cs, cp, pen_udp, TOPM, topk)
    near_c = np.abs(by_comb - p0) <= NMS_R
    rank_comb = int(np.argmax(near_c)) + 1 if near_c.any() else 10 ** 9
    near = np.abs(order - p0) <= NMS_R
    if near.any():
        rank = int(np.argmax(near)) + 1
        s_true = int(order[np.argmax(near)])
    else:
        rank = 10 ** 9
        s_true = int(by_comb[np.argmax(near_c)]) if near_c.any() else best_near(sc, p0)
    s_q = best_near(sc, p0)
    f = cand_features(W, cp, bl, [s_true], sc, v, pool, pen_udp,
                      [resc[rank - 1]] if rank <= len(order) else None)[0]
    oi = [j for j in range(min(topk, len(order))) if abs(int(order[j]) - p0) > NMS_R]
    fo = cand_features(W, cp, bl, [int(order[j]) for j in oi], sc, v, pool, pen_udp, resc[oi]) if oi else []
    return {"n_words": int(len(W)), "slips_true": len(ev), "rank_comb": rank, "rank_comb_only": rank_comb,
            "rank_quad_raw": rank_of(sc, s_q), "zq_true_own": float((sc[s_q] - sc.mean()) / sc.std()),
            "acc_before": float((W[p0 + cs - 1] == pl).mean()), **f,
            "others_max": {k: max((x[k] for x in fo), default=None) for k in ("gain_c", "gain_cu", "zref_cu")}}


def controls(trials, seed, rate=D.DOI_SLIP_RATE, out=None, topk=TOPK, pen_udp=PEN_UDP):
    c_t = D.targets()["B1_part2"]
    rng = np.random.default_rng(seed)
    hosts, get = host_pool()
    pool = json.loads((OUT / "pooled_baseline.json").read_text())["B1_part2"]["quad"]
    rows, t0 = [], time.time()
    for tr in range(trials):
        rows.append(control_trial(rng, hosts, get, c_t, rate, pool, topk, pen_udp))
        if (tr + 1) % 25 == 0:
            print(f"controls {tr + 1}/{trials} {time.time() - t0:.0f}s", flush=True)
    res = {"rate": rate, "trials": trials, "seed": seed, "topk": topk, "pen_udp": pen_udp, "rows": rows}
    Path(out).write_text(json.dumps(res, indent=1))
    return res


# ------------------------------------------------------------------------------------- the stream cache
def english_books(min_words=None):
    """English-stream books of the main scan (scan_final/results_english_baseline.jsonl, read only) with at
    least min_words words (default: B1 part 2's largest number + 99, i.e. >= 100 starting points)."""
    mw = min_words or (2906 + 99)
    out = []
    with open(ROOT / "data/derived/scan_final/results_english_baseline.jsonl") as f:
        for ln in f:
            r = json.loads(ln)
            if r.get("status") != "ok" or "hf:" not in r.get("source", ""):
                continue
            out.append({"id": int(r["id"]), "source": r["source"], "file": r.get("file"), "title": r.get("title", ""),
                        "n_words": r.get("n_words"), "n_words_hs": r.get("n_words_hs")})
    return [b for b in out if (b["n_words"] or 0) >= mw or (b["n_words_hs"] or 0) >= mw]


def cache_index():
    from beale import gpu_streams as GS
    index = {}
    for d in GS.iter_shards():
        meta = json.loads((d / "index.json").read_text())
        for k, row in enumerate(meta["books"]):
            index[(meta["source"], row["id"])] = (d, k)
    return index


def null_sample(n_books, seed, out, topk=TOPK, pen_udp=PEN_UDP):
    """Null: shuffled B1 part 2 (a fresh permutation per book and variant) on randomly drawn English-stream books
    from the cache; every one of the top-k comb peaks is refined, exactly as in the run."""
    from beale import gpu_streams as GS
    c_t = D.targets()["B1_part2"]
    rng = np.random.default_rng(seed)
    pool_all = json.loads((OUT / "pooled_baseline.json").read_text())["B1_part2"]
    books = english_books()
    idx = cache_index()
    books = [b for b in books if (b["source"], b["id"]) in idx]
    pick = rng.choice(len(books), n_books, replace=False)
    by_dir = {}
    for j in pick:
        d, k = idx[(books[j]["source"], books[j]["id"])]
        by_dir.setdefault(d, []).append((k, books[j]))
    rows, t0, nb = [], time.time(), 0
    for d, items in sorted(by_dir.items(), key=lambda kv: str(kv[0])):
        _, arrs = GS.load_shard(d, ("w", "wh"))
        for k, b in items:
            for var, st in (("w", "quad"), ("wh", "quad_hs")):
                W = np.ascontiguousarray(arrs[var][k], np.int64)
                if len(W) < 2906 + 99:
                    continue
                cs = rng.permutation(c_t)
                cp, bl = D.Cipher(cs), Blocks(cs)
                order, resc, _, sc, v = select(W, cs, cp, pen_udp, TOPM, topk)
                top = order[:topk]
                for r_, f in enumerate(cand_features(W, cp, bl, top, sc, v, pool_all[st], pen_udp, resc[:topk])):
                    rows.append({"id": b["id"], "var": var, "n_words": int(len(W)), "rank": r_ + 1, **f})
            nb += 1
        print(f"null {nb}/{n_books} books, {len(rows)} candidates, {time.time() - t0:.0f}s", flush=True)
    res = {"seed": seed, "n_books": n_books, "topk": topk, "pen_udp": pen_udp, "rows": rows}
    Path(out).write_text(json.dumps(res))
    return res


# ------------------------------------------------------------------------------------- the corpus run
RUN_DIR = OUT / "run"
DESIGN_PATH = OUT / "design_frozen.json"


NULL_DIR = OUT / "run_null"
NULL_SEED = 822022


def run(part, nparts, design_path=DESIGN_PATH, limit_shards=None, null=False):
    """Score every English-stream book (>= 100 starting points) in both stream variants with the frozen design:
    comb peaks -> top-k -> refine (both inits) -> features. Resumable per cache shard; shards with
    index % nparts == part. Thresholding is done by `finish` with the frozen threshold.
    null=True: the same pass with the cipher shuffled afresh for every book, variant and target
    (default_rng([NULL_SEED, id, variant, target])) -> run_null/, the corpus-wide null for the threshold."""
    from beale import gpu_streams as GS
    des = json.loads(Path(design_path).read_text())
    T = D.targets()
    tg = {t: np.asarray(T[t], np.int64) for t in des["targets"]}
    cps = {t: D.Cipher(tg[t]) for t in tg}
    bls = {t: Blocks(tg[t]) for t in tg}
    pool_all = json.loads((OUT / "pooled_baseline.json").read_text())
    books = english_books(min_words=min(int(c.max()) for c in tg.values()) + 99)
    idx = cache_index()
    by_dir = {}
    for b in books:
        loc = idx.get((b["source"], b["id"]))
        if loc:
            by_dir.setdefault(loc[0], []).append((loc[1], b))
    dirs = sorted(by_dir, key=str)
    rdir = NULL_DIR if null else RUN_DIR
    rdir.mkdir(parents=True, exist_ok=True)
    done_f = rdir / f"shards_done.part{part}.txt"
    done = set(done_f.read_text().split()) if done_f.exists() else set()
    t0, n_done = time.time(), 0
    for j, d in enumerate(dirs):
        key = f"{d.parent.name}/{d.name}"
        if j % nparts != part or key in done:
            continue
        if limit_shards is not None and n_done >= limit_shards:
            break
        if (OUT / "STOP").exists():
            print("STOP file found", flush=True)
            break
        ts = time.time()
        _, arrs = GS.load_shard(d, ("w", "wh"))
        recs = []
        for k, b in by_dir[d]:
            for vi, (var, st) in enumerate((("w", "quad"), ("wh", "quad_hs"))):
                W = np.ascontiguousarray(arrs[var][k], np.int64)
                for ti, (t, cfg) in enumerate(des["targets"].items()):
                    if len(W) < int(tg[t].max()) + 99:
                        continue
                    c_, cp_, bl_ = tg[t], cps[t], bls[t]
                    if null:
                        c_ = np.random.default_rng([NULL_SEED, b["id"], vi, ti]).permutation(tg[t])
                        cp_, bl_ = D.Cipher(c_), Blocks(c_)
                    order, resc, _, sc, v = select(W, c_, cp_, cfg["pen_udp"], cfg["topm"], cfg["topk"])
                    top = order[:cfg["topk"]]
                    fs = cand_features(W, cp_, bl_, top, sc, v, pool_all[t][st], cfg["pen_udp"], resc[:cfg["topk"]])
                    recs.append({"id": b["id"], "var": var, "target": t, "n_words": int(len(W)),
                                 "n_starts": int(len(sc)),
                                 "c": [[f["start"], round(f["gain_c"], 3), round(f["gain_u"], 3), round(f["zref_c"], 3),
                                        round(f["zref_u"], 3), round(f["zconst"], 3), round(f["zq_own"], 2),
                                        round(f["zudp_own"], 2), round(f["resc"], 3)] for f in fs]})
        with open(rdir / f"part{part}.jsonl", "a") as f:
            for r in recs:
                f.write(json.dumps(r) + "\n")
        with open(done_f, "a") as f:
            f.write(key + "\n")
        n_done += 1
        print(f"{key}: {len(by_dir[d])} books, {time.time() - ts:.0f}s; part {part}: {n_done} shards this session, "
              f"{time.time() - t0:.0f}s", flush=True)
    print(f"part {part} finished: {n_done} shards this session", flush=True)


C_FIELDS = ("start", "gain_c", "gain_u", "zref_c", "zref_u", "zconst", "zq_own", "zudp_own", "resc")


def stat_value(fd, a):
    """The frozen detection statistic S = max(gain_c, gain_u) + a * zconst (pooled English scale)."""
    return max(fd["gain_c"], fd["gain_u"]) + a * fd["zconst"]


def read_run(rdir):
    for f in sorted(Path(rdir).glob("part*.jsonl")):
        with open(f) as fh:
            for ln in fh:
                try:
                    yield json.loads(ln)
                except ValueError:
                    continue


def threshold_from_null(design_path=DESIGN_PATH, n_tail=1000, alpha=0.01):
    """Family-wise threshold from the corpus-wide null: exponential tail fitted to the n_tail largest null values
    of S (over all K candidates), T = u + beta * ln(n_tail / alpha), i.e. K * P(S > T) = alpha."""
    des = json.loads(Path(design_path).read_text())
    res = {}
    for t, cfg in des["targets"].items():
        vals, nbv, seen = [], 0, set()
        for r in read_run(NULL_DIR):
            if r["target"] != t or (r["id"], r["var"]) in seen:
                continue
            seen.add((r["id"], r["var"]))
            nbv += 1
            vals += [stat_value(dict(zip(C_FIELDS, c)), cfg["a_zconst"]) for c in r["c"]]
        g = np.sort(vals)[::-1]
        K = len(g)
        u = float(g[n_tail])
        beta = float((g[:n_tail] - u).mean())
        T = u + beta * np.log(n_tail / alpha)
        res[t] = {"K_null": int(K), "book_variants": nbv, "n_tail": n_tail, "u": u, "beta": beta,
                  "T_a0.01": round(float(T), 3), "T_a0.05": round(float(u + beta * np.log(n_tail / 0.05)), 3),
                  "null_max": float(g[0]), "null_top10": [round(float(x), 3) for x in g[:10]]}
    return res


def finish(design_path=DESIGN_PATH, thr_path=OUT / "threshold_frozen.json"):
    """Apply the frozen threshold to the real run -> data/derived/b1p2_slip/run_result.json."""
    des = json.loads(Path(design_path).read_text())
    thr = json.loads(Path(thr_path).read_text())
    titles = {b["id"]: b["title"] for b in english_books(min_words=1)}
    out = {}
    for t, cfg in des["targets"].items():
        T = thr[t]["T_a0.01"]
        allc, seen, nbv = [], set(), 0
        for r in read_run(RUN_DIR):
            if r["target"] != t or (r["id"], r["var"]) in seen:
                continue
            seen.add((r["id"], r["var"]))
            nbv += 1
            for rank, c in enumerate(r["c"]):
                fd = dict(zip(C_FIELDS, c))
                allc.append({"id": r["id"], "title": titles.get(r["id"], ""), "var": r["var"], "rank": rank + 1,
                             "n_starts": r["n_starts"], "S": round(stat_value(fd, cfg["a_zconst"]), 3), **fd})
        allc.sort(key=lambda x: -x["S"])
        out[t] = {"threshold": T, "book_variants": nbv, "candidates": len(allc),
                  "books": len({x["id"] for x in allc}), "n_flagged": sum(x["S"] >= T for x in allc),
                  "top20": allc[:20]}
    (OUT / "run_result.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({t: {k: v for k, v in o.items() if k != "top20"} for t, o in out.items()}, indent=1))
    for t, o in out.items():
        for x in o["top20"][:10]:
            print(t, x["id"], x["var"], x["S"], x["gain_c"], x["gain_u"], x["zconst"], x["title"][:50])
    return out


# ------------------------------------------------------------------------------------- triage of a flag
def load_book_stream(book_id, var):
    from beale import gpu_streams as GS
    for b in english_books(min_words=1):
        if b["id"] == book_id:
            d, k = cache_index()[(b["source"], b["id"])]
            _, arrs = GS.load_shard(d, (var,))
            return np.ascontiguousarray(arrs[var][k], np.int64), b
    raise KeyError(book_id)


def a2_slipped(W, c, pen_udp=PEN_UDP, n_shuf=400, seed=0):
    """A2 for a slipped key: on one half of the cipher only, run the whole frozen pipeline over the book (candidate
    stage + refinement) to fix the start and the slip profile; decode the other half with that start and profile
    (decades the fitted half does not occupy take the offset of the nearest fitted decade below, or the first);
    z of its quadgram mean against n_shuf shuffles of the same decode. Both directions must reach 3.0."""
    from beale.scan_triage import zshuf
    rng = np.random.default_rng(seed)
    c = np.asarray(c, np.int64)
    h = len(c) // 2
    out = []
    for fit, test in ((c[:h], c[h:]), (c[h:], c[:h])):
        cp = D.Cipher(fit)
        order, _, _, sc, v = select(W, fit, cp, pen_udp, TOPM, 1)
        s = int(order[0])
        o1, o2 = refine_two(W, cp, [s], pen_udp)
        # recover the better profile
        if (o2[0][0] - 30 * o2[0][1]) > (o1[0][0] - 30 * o1[0][1]):
            p = D._params({})
            init = udp_profile(W, cp.c, s, cp.bpos, cp.nbk, LLR_F, float(pen_udp), p["window"], p["R"], OOR)[None, :]
            _, profs = refine_init_batch(W, cp.c, np.array([s]), init, P4, D.FLOOR, cp.bpos, cp.bptr, cp.bidx,
                                         cp.nbk, int(p["window"]), int(p["R"]), 30.0, D.MOVE_STEPS,
                                         int(p["max_seg"]), int(p["max_iter"]))
        else:
            _, profs = D.refine_batch(W, cp, [s])
        prof = profs[0]
        ub = cp.ublocks
        tb = (test - 1) // 10
        j = np.clip(np.searchsorted(ub, tb, side="right") - 1, 0, len(ub) - 1)
        idx = s + test - 1 + prof[j]
        ok = (idx >= 0) & (idx < len(W))
        dec = W[idx[ok]]
        out.append({"start_fit": s + 1, "profile_fit": D.profile_changes(cp, prof),
                    "z_heldout": round(float(zshuf(dec, rng, n_shuf)), 2)})
    return out


def triage(book_id, var, start, target="B1_part2"):
    W, b = load_book_stream(book_id, var)
    c = D.targets()[target]
    cp = D.Cipher(c)
    r15 = D.refine(W, cp, start, pen=15)
    dec = r15["decode"]
    cnt = np.bincount([ord(x) - 97 for x in dec if "a" <= x <= "z"], minlength=26)
    ioc = float((cnt * (cnt - 1)).sum() / max(1, cnt.sum() * (cnt.sum() - 1)))
    res = {"id": book_id, "title": b["title"], "var": var, "start": start, "decode_pen15": dec,
           "profile_pen15": r15["profile"], "decode_ioc": round(ioc, 4), "a2": a2_slipped(W, c)}
    res["a2_pass"] = all(x["z_heldout"] >= 3.0 for x in res["a2"])
    return res


# ------------------------------------------------------------------------------------- edition drift (post hoc)
DRIFT_DIR = OUT / "edition_drift_power"
DRIFT_SEED = 822077
DRIFT_CELLS = [(copy, pt) for copy in ("same", "period") for pt in ("prose", "names")]


def drift_unit(P, unit, letters_of, n_pairs, T, a_z, pen_udp, topm, seed=DRIFT_SEED):
    """One unit of the edition_drift design for B1 part 2 at Beale's slip rate, scored by this frozen pipeline:
    the 4 cells (same copy / period edition x prose / name list) share the key start, both plaintexts and the slip
    pattern (as edition_drift.run_unit). Found = the true start (within 12) is the Gutenberg copy's top-1 candidate
    under either hyphen convention and S >= T there."""
    from beale.b3_fabrication_model import names_list
    c_t = D.targets()["B1_part2"]
    rng = np.random.default_rng([seed, P.index, unit])
    lab = "hs" if (P.index + unit) % 2 else "h1"
    n, nmax = len(c_t), int(c_t.max())
    wts = D.number_weights(c_t, nmax)
    nums, words, evs = D.slipped_numbering(nmax, D.DOI_SLIP_RATE, rng)
    span = int(words.max()) + 1
    ma, (b0, b1) = P.ma[lab], P.body[lab]
    Wa, Wb = P.Wa[lab], P.Wb[lab]
    cand = np.arange(b0, max(b0, b1 - span - 100))
    cand = cand[(ma[cand] >= 0) & (ma[cand] + span + 100 < len(Wb))]
    if not len(cand):
        return {"pair": P.index, "unit": unit, "skipped": "no room for the key span"}
    p0 = int(rng.choice(cand))
    j0 = int(ma[p0])
    q = int(rng.integers(0, n_pairs - 1))
    q += q >= P.index
    L = letters_of(q)
    a = int(rng.integers(0, len(L) - n))
    plain = {"prose": L[a:a + n], "names": names_list(rng, n).astype(np.int64)}
    ev = P.ev[lab]
    pool_all = json.loads((OUT / "pooled_baseline.json").read_text())["B1_part2"]
    rec = {"pair": P.index, "doc": P.p["period"]["doc"], "pg": P.p["gutenberg"]["id"], "period_bin": P.p["period_bin"],
           "unit": unit, "enc_conv": lab, "p0": p0, "j0": j0, "beale_slips": len(evs),
           "drift_events_in_first_824": int(((ev[:, 0] >= p0) & (ev[:, 0] < p0 + 824)).sum()) if len(ev) else 0,
           "cells": {}}
    for ci, (copy, pt) in enumerate(DRIFT_CELLS):
        crng = np.random.default_rng([seed, P.index, unit, ci + 1])
        key = Wb[j0:] if copy == "same" else Wa[p0:]
        cs = D.encode(plain[pt], key, nums, words, wts, crng)
        cp, bl = D.Cipher(cs), Blocks(cs)
        res = {}
        for slab, st in (("h1", "quad"), ("hs", "quad_hs")):
            W = np.ascontiguousarray(P.Wb[slab], np.int64)
            if slab != lab and len(P.Wb["h1"]) == len(P.Wb["hs"]) and lab in res:
                res[slab] = dict(res[lab])
                continue
            true = P.convert(j0, lab, slab)
            if len(W) < nmax + 99:
                res[slab] = {"found": False, "note": "fewer than 100 starting points"}
                continue
            order, resc, _, sc, v = select(W, cs, cp, pen_udp, topm, 1)
            top = int(order[0])
            f = cand_features(W, cp, bl, [top], sc, v, pool_all[st], pen_udp)[0]
            S = stat_value(f, a_z)
            res[slab] = {"top_off": top - true, "S": round(S, 3), "found": bool(abs(top - true) <= NMS_R and S >= T)}
        rec["cells"][f"{copy}/{pt}"] = res
    return rec


def drift_power(part, nparts, units=2):
    """Post-hoc power of the frozen detector on edition_drift's keyed power-test pairs (read only)."""
    from beale import edition_drift as E
    from beale.ngram import to_idx
    des = json.loads(DESIGN_PATH.read_text())["targets"]["B1_part2"]
    T = json.loads((OUT / "threshold_frozen.json").read_text())["B1_part2"]["T_a0.01"]
    pairs = E.load_pairs()
    DRIFT_DIR.mkdir(parents=True, exist_ok=True)
    f = DRIFT_DIR / f"trials_part{part}of{nparts}.jsonl"
    done = set()
    if f.exists():
        for ln in open(f):
            try:
                r = json.loads(ln)
                done.add((r["pair"], r["unit"]))
            except ValueError:
                pass
    lcache = {}

    def letters_of(q):
        if q not in lcache:
            if len(lcache) > 40:
                lcache.clear()
            lcache[q] = to_idx((ROOT / pairs[q]["cached_text"]["gutenberg"]).read_text(encoding="utf-8"))
        return lcache[q]

    t0 = time.time()
    for idx, p in enumerate(pairs):
        if idx % nparts != part or p["stratum"] != "keyed" or all((idx, u) in done for u in range(units)):
            continue
        P = E.PairData(p, idx)
        for u in range(units):
            if (idx, u) in done:
                continue
            t1 = time.time()
            rec = drift_unit(P, u, letters_of, len(pairs), T, des["a_zconst"], des["pen_udp"], des["topm"])
            rec["secs"] = round(time.time() - t1, 1)
            with open(f, "a") as fh:
                fh.write(json.dumps(rec) + "\n")
            print(f"pair {idx} u{u} {rec['secs']}s " + str({k: int(any(x.get("found") for x in v.values()))
                                                           for k, v in rec.get("cells", {}).items()}), flush=True)
    print(f"part {part}/{nparts} done in {time.time() - t0:.0f}s", flush=True)


def drift_summary():
    from beale.edition_drift import binom_ci
    recs = [json.loads(ln) for f in sorted(DRIFT_DIR.glob("trials_*.jsonl")) for ln in open(f) if ln.strip()]
    recs = [r for r in recs if "cells" in r]
    out = {"units": len(recs), "pairs": len({r["pair"] for r in recs}), "seed": DRIFT_SEED, "cells": {}, "by_period": {}}
    for copy, pt in DRIFT_CELLS:
        k = f"{copy}/{pt}"
        hits = [any(x.get("found") for x in r["cells"][k].values()) for r in recs]
        lo, hi = binom_ci(sum(hits), len(hits))
        out["cells"][k] = {"found": int(sum(hits)), "n": len(hits), "power": round(sum(hits) / len(hits), 3),
                           "ci95": [round(lo, 3), round(hi, 3)]}
        for b in sorted({r["period_bin"] for r in recs}):
            hb = [any(x.get("found") for x in r["cells"][k].values()) for r in recs if r["period_bin"] == b]
            lo, hi = binom_ci(sum(hb), len(hb))
            out["by_period"].setdefault(b, {})[k] = f"{sum(hb)}/{len(hb)} = {sum(hb) / len(hb):.2f} ({lo:.2f}-{hi:.2f})"
    (OUT / "edition_drift_power.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    return out


STATS = {
    "gain_c": lambda f: f["gain_c"],
    "gain_cu": lambda f: f["gain_cu"],
    "zref_c": lambda f: f["zref_c"],
    "zref_cu": lambda f: f["zref_cu"],
    "gain_cu+0.3zconst": lambda f: f["gain_cu"] + 0.3 * f["zconst"],
    "gain_cu+0.5zconst": lambda f: f["gain_cu"] + 0.5 * f["zconst"],
    "gain_cu+0.7zconst": lambda f: f["gain_cu"] + 0.7 * f["zconst"],
    "gain_c+0.5zconst": lambda f: f["gain_c"] + 0.5 * f["zconst"],
    "gain_u+0.5zconst": lambda f: f["gain_u"] + 0.5 * f["zconst"],
}


def design_table(ctrl, null, n_book_variants, topks=(1, 2, 3, 5, 10), stats=STATS, alpha=0.01):
    """Power at the family-wise threshold for each (statistic, top-k) on given controls / null samples."""
    res = []
    for name, fn in stats.items():
        for k in topks:
            g = np.array([fn(r) for r in null["rows"] if r["rank"] <= k])
            tm = D.tail_model(g)
            K = n_book_variants * k
            T = float(D.tail_threshold(tm, K, alpha))
            C = ctrl["rows"]
            inl = np.array([r["rank_comb"] <= k for r in C])
            sv = np.array([fn(r) for r in C])
            det = inl & (sv >= T)
            scan = np.array([r["zq_true_own"] >= 7.0 for r in C])
            res.append({"stat": name, "topk": k, "K": K, "T": round(T, 3), "null_n": int(len(g)),
                        "null_max": round(float(g.max()), 3), "in_list": round(float(inl.mean()), 3),
                        "power": round(float(det.mean()), 3), "power_with_scan": round(float((det | scan).mean()), 3),
                        "power_if_refined": round(float((sv >= T).mean()), 3)})
    return res


def pooled_baseline():
    """Median per-book mean / sd of the B1 part 2 (and B3) sliding quadgram scores over the English-stream books
    (data/derived/scan_final/results_english_baseline.jsonl, read only): the English-baseline scale."""
    acc = {}
    with open(ROOT / "data/derived/scan_final/results_english_baseline.jsonl") as f:
        for ln in f:
            r = json.loads(ln)
            for st in ("quad", "quad_hs"):
                for t in ("B1_part2", "B3"):
                    e = (r.get(st) or {}).get(t)
                    if e:
                        acc.setdefault((t, st), []).append((e["mean"], e["sd"]))
    res = {}
    for (t, st), v in acc.items():
        v = np.array(v)
        res.setdefault(t, {})[st] = {"mean": float(np.median(v[:, 0])), "sd": float(np.median(v[:, 1])),
                                     "n_books": int(len(v))}
    (OUT / "pooled_baseline.json").write_text(json.dumps(res, indent=1))
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("baseline")
    a = sub.add_parser("diag")
    a.add_argument("--trials", type=int, default=200)
    a.add_argument("--seed", type=int, default=8022)
    a.add_argument("--pens", default="4,8,12")
    a.add_argument("--out")
    a = sub.add_parser("controls")
    a.add_argument("--trials", type=int, default=150)
    a.add_argument("--seed", type=int, required=True)
    a.add_argument("--rate", type=float, default=D.DOI_SLIP_RATE)
    a.add_argument("--topk", type=int, default=TOPK)
    a.add_argument("--pen-udp", type=float, default=PEN_UDP)
    a.add_argument("--out", required=True)
    a = sub.add_parser("run")
    a.add_argument("--part", default="0/1")
    a.add_argument("--design", default=str(DESIGN_PATH))
    a.add_argument("--limit-shards", type=int)
    a.add_argument("--null", action="store_true", help="shuffled cipher per book: the corpus-wide null")
    sub.add_parser("threshold")
    sub.add_parser("finish")
    a = sub.add_parser("triage")
    a.add_argument("--top", type=int, default=5, help="triage the top N candidates of run_result.json (flags first)")
    a = sub.add_parser("drift-power")
    a.add_argument("--part", default="0/1")
    a.add_argument("--units", type=int, default=2)
    sub.add_parser("drift-summary")
    a = sub.add_parser("power")
    a.add_argument("controls", nargs="+")
    a = sub.add_parser("null")
    a.add_argument("--books", type=int, default=300)
    a.add_argument("--seed", type=int, required=True)
    a.add_argument("--topk", type=int, default=TOPK)
    a.add_argument("--pen-udp", type=float, default=PEN_UDP)
    a.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    if args.cmd == "baseline":
        print(json.dumps(pooled_baseline(), indent=1))
    elif args.cmd == "controls":
        controls(args.trials, args.seed, args.rate, args.out, args.topk, args.pen_udp)
    elif args.cmd == "run":
        i, n = (int(x) for x in args.part.split("/"))
        run(i, n, args.design, args.limit_shards, args.null)
    elif args.cmd == "threshold":
        thr = threshold_from_null()
        p = OUT / "threshold_frozen.json"
        if p.exists():
            sys.exit(f"{p} exists (frozen); not overwritten. Computed: {json.dumps(thr)}")
        p.write_text(json.dumps({**thr, "frozen": time.strftime("%Y-%m-%dT%H:%M:%S")}, indent=1))
        print(json.dumps(thr, indent=1))
    elif args.cmd == "finish":
        finish()
    elif args.cmd == "triage":
        rr = json.loads((OUT / "run_result.json").read_text())["B1_part2"]
        res = []
        for x in rr["top20"][:args.top]:
            t = triage(x["id"], x["var"], x["start"])
            t.update({"S": x["S"], "flagged": x["S"] >= rr["threshold"]})
            print(json.dumps({k: v for k, v in t.items() if k != "profile_pen15"})[:900], flush=True)
            res.append(t)
        (OUT / "triage.json").write_text(json.dumps(res, indent=1))
    elif args.cmd == "drift-power":
        i, n = (int(x) for x in args.part.split("/"))
        drift_power(i, n, args.units)
    elif args.cmd == "drift-summary":
        drift_summary()
    elif args.cmd == "power":
        des = json.loads(DESIGN_PATH.read_text())["targets"]["B1_part2"]
        thr = json.loads((OUT / "threshold_frozen.json").read_text())["B1_part2"]
        res = {}
        for f in args.controls:
            C = json.loads(Path(f).read_text())
            R = C["rows"]
            inl = np.array([r["rank_comb"] <= des["topk"] for r in R])
            S = np.array([stat_value(r, des["a_zconst"]) for r in R])
            det = inl & (S >= thr["T_a0.01"])
            det5 = inl & (S >= thr["T_a0.05"])
            scan = np.array([r["zq_true_own"] >= 7.0 for r in R])
            n = len(R)
            res[f] = {"rate": C["rate"], "trials": n, "in_list": float(inl.mean()),
                      "refined_pass": float((S >= thr["T_a0.01"]).mean()), "power_a0.01": float(det.mean()),
                      "se": float(np.sqrt(det.mean() * (1 - det.mean()) / n)), "power_a0.05": float(det5.mean()),
                      "power_with_scan_hits": float((det | scan).mean()),
                      "old_candidate_top3": float(np.mean([r["rank_quad_raw"] <= 3 for r in R]))}
        (OUT / "power_frozen.json").write_text(json.dumps(res, indent=1))
        print(json.dumps(res, indent=1))
    elif args.cmd == "null":
        null_sample(args.books, args.seed, args.out, args.topk, args.pen_udp)
    elif args.cmd == "diag":
        diag(args.trials, pens=tuple(float(x) for x in args.pens.split(",")), seed=args.seed,
             out=Path(args.out) if args.out else None)


if __name__ == "__main__":
    main()
