"""M8.23: synthetic-only feasibility prototypes for a stronger key-free solver (B3 is never scored here).

Everything runs on the B3-shaped positive-control ciphers of M8.9's power phase (618 numbers, ratio 0.426,
prose and name lists; `keyless_b3.synth_cipher` with the power-phase seeds, held-out books only). B2, B3 and
B1 part 2 are never loaded by this module.

The objective is M8.9's J = LM7 + CRP + ADJ (no gazetteer), re-implemented in lean numba kernels so that a
symbol subset can be clamped and moves can be Metropolis, heat-bath, or run inside replica exchange. Optional
per-window floor F on the LM log-probability (AZdecrypt / Lasry "resilient score"): each scored letter
contributes max(ln P, F).

Experiments (each appends JSON lines to data/derived/keyless_next/<exp>.jsonl; resumable):
    basin    start from the planted map with a fraction x of symbols randomized; anneal (several schedules)
    seed     clamp a fraction f of symbols to the planted letter (most frequent first, or random);
             solve the rest from random with the M8.9 schedule (order 4, then 7)
    melt     fixed-temperature heat-bath chains from the planted map and from the M8.9 answer
    base     M8.9 frozen config (screen32) re-run through this module's kernels (sanity, timing)
    floor    screen32, then a floored order-7 stage, then a plain order-7 stage
    pt       screen32 (keep 4), then replica exchange with heat-bath moves at order 7
    lns      screen32 (keep 4), then iterated ruin-and-recreate (window ruins, local low-T re-anneal)

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.keyless_next_proto <exp> [--reps ...] [--worker i --nworkers 2]
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit, prange

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import keyless_b3 as K  # noqa: E402
from beale.keyless_b3 import _lp, _crp_L  # noqa: E402

OUT = ROOT / "data/derived/keyless_next"
NOFLOOR = -1e9


# ============================================================================================ test set
def control(kind, rep):
    """The M8.9 power-phase control cipher (identical to power_base_<kind>_<rep>)."""
    cseed = K._seed(f"power_{kind}_618_0.426_{rep}")
    c, p, Kk = K.synth_cipher(618, 0.426, kind, cseed)
    return np.asarray(c, np.int64), np.asarray(p, np.int64)


def synth(n, ratio, kind, seed):
    """As keyless_b3.synth_cipher, but the tuned encoder is cached under data/derived/keyless_next/."""
    f = OUT / "encoder_cache.json"
    OUT.mkdir(parents=True, exist_ok=True)
    cache = json.loads(f.read_text()) if f.exists() else {}
    ck = f"{n}_{ratio}_{kind}"
    if ck not in cache:
        cache[ck] = K.tune_encoder(n, ratio, kind, seed=7919 * n + int(ratio * 1000))
        f.write_text(json.dumps(cache, indent=1))
    Kk, alpha = cache[ck]
    rng = np.random.default_rng(seed)
    for _ in range(200):
        p = K.plaintext(rng, n, kind)
        c = K.encode(rng, p, int(Kk), alpha)
        if abs(len(set(c.tolist())) / n - ratio) <= 0.02:
            break
    return np.asarray(c, np.int64), np.asarray(p, np.int64)


def m89_baseline():
    """acc of M8.9's frozen solver on the same controls (from its power phase; read only)."""
    out = {}
    for r in K.load_runs("power"):
        j = r["job"]
        if j.get("conf") == "base" and j["n"] == 618:
            out[(j["kind"], j["rep"])] = {"acc": r["acc"], "score": r["score"], "truth_score": r["truth_score"],
                                         "secs": r["secs"]}
    return out


class Prob:
    """Static arrays for one cipher."""

    def __init__(self, cipher, truth=None):
        M = K.lm()
        self.M = M
        (self.vals, self.sym, self.k, self.occ_ptr, self.occ, self.csz, self.prev_s, self.prev_g, self.next_s,
         self.next_g) = K.prepare(cipher)
        self.n = len(self.sym)
        self.theta = K.est_theta(self.n, self.k, M["pinit"], M["eng"])
        self.apL = self.theta * M["pinit"]
        self.logapL = np.log(self.apL)
        self.lgA = np.array([math.lgamma(a) for a in self.apL])
        self.TB = K._TB(M)
        self.A = M["A"]
        self.pinit = M["pinit"]
        self.cipher = np.asarray(cipher, np.int64)
        if truth is not None:
            tr = np.asarray(truth, np.int64)[:self.n]
            self.truth = tr
            self.tmap = np.array([np.bincount(tr[self.sym == s], minlength=26).argmax() for s in range(self.k)],
                                 np.int64)

    def st(self):
        return (self.sym, self.n, self.k, self.occ_ptr, self.occ, self.csz, self.prev_s, self.prev_g, self.next_s,
                self.next_g, self.TB, self.A, self.apL, self.logapL, self.lgA)

    def J(self, mp, order=7, F=NOFLOOR, wC=1.0, wA=1.0):
        return _J(np.asarray(mp, np.int64), *self.st(), order, F, 1.0, wC, wA)

    def acc(self, mp):
        return float((np.asarray(mp)[self.sym] == self.truth).mean())


# ============================================================================================ numba kernels
@njit(cache=True)
def _win_sum(text, starts, m, order, TB, F):
    s = 0.0
    for a in range(m):
        t = starts[a]
        c = 0
        for j in range(t - 6, t + 1):
            c = c * 26 + text[j]
        v = _lp(c, order, TB)
        if v < F:
            v = F
        s += v
    return s


@njit(cache=True)
def _collect(s, occ_ptr, occ, n, stamp, tick, starts):
    m = 0
    for j in range(occ_ptr[s], occ_ptr[s + 1]):
        p = occ[j]
        lo = 6 if p < 6 else p
        hi = n - 1 if p + 6 > n - 1 else p + 6
        for t in range(lo, hi + 1):
            if stamp[t] != tick:
                stamp[t] = tick
                starts[m] = t
                m += 1
    return m


@njit(cache=True)
def _set(s, g, text, occ_ptr, occ):
    for j in range(occ_ptr[s], occ_ptr[s + 1]):
        text[occ[j]] = g


@njit(cache=True)
def _dCA(s, old, new, mp, nL, kL, csz, prev_s, prev_g, next_s, next_g, A, apL, logapL, lgA, wC, wA):
    c = csz[s]
    dC = (_crp_L(kL[old] - 1, nL[old] - c, apL[old], logapL[old], lgA[old])
          + _crp_L(kL[new] + 1, nL[new] + c, apL[new], logapL[new], lgA[new])
          - _crp_L(kL[old], nL[old], apL[old], logapL[old], lgA[old])
          - _crp_L(kL[new], nL[new], apL[new], logapL[new], lgA[new]))
    dA = 0.0
    ps = prev_s[s]
    if ps >= 0:
        dA += A[prev_g[s], mp[ps], new] - A[prev_g[s], mp[ps], old]
    ns = next_s[s]
    if ns >= 0:
        dA += A[next_g[s], new, mp[ns]] - A[next_g[s], old, mp[ns]]
    return wC * dC + wA * dA


@njit(cache=True)
def _commit(s, old, new, mp, nL, kL, csz):
    c = csz[s]
    mp[s] = new
    nL[old] -= c
    nL[new] += c
    kL[old] -= 1
    kL[new] += 1


@njit(cache=True)
def _J(mp, sym, n, k, occ_ptr, occ, csz, prev_s, prev_g, next_s, next_g, TB, A, apL, logapL, lgA, order, F,
       wL, wC, wA):
    c = 0
    LM = 0.0
    for t in range(n):
        c = (c % 308915776) * 26 + mp[sym[t]]
        if t >= 6:
            v = _lp(c, order, TB)
            if v < F:
                v = F
            LM += v
    nL = np.zeros(26)
    kL = np.zeros(26)
    for s in range(k):
        nL[mp[s]] += csz[s]
        kL[mp[s]] += 1
    CRP = 0.0
    for L in range(26):
        CRP += _crp_L(kL[L], nL[L], apL[L], logapL[L], lgA[L])
    ADJ = 0.0
    for s in range(k):
        if prev_s[s] >= 0:
            ADJ += A[prev_g[s], mp[prev_s[s]], mp[s]]
    return wL * LM + wC * CRP + wA * ADJ


@njit(cache=True)
def _chain(mp, free, nfree, T0, T1, nmoves, mode, seed, order, F, wC, wA,
           sym, n, k, occ_ptr, occ, csz, prev_s, prev_g, next_s, next_g, TB, A, apL, logapL, lgA, best_map):
    """Anneal mp in place over the symbols free[:nfree], temperature linear T0 -> T1 over nmoves moves.
    mode 0: Metropolis, uniform random new letter. mode 1: heat-bath (all 26 letters scored, one drawn
    with P ~ exp(dJ/T); argmax at T = 0). Returns (final J, best J); best_map receives the best state."""
    np.random.seed(seed)
    text = np.empty(n, np.int64)
    for i in range(n):
        text[i] = mp[sym[i]]
    nL = np.zeros(26)
    kL = np.zeros(26)
    for s in range(k):
        nL[mp[s]] += csz[s]
        kL[mp[s]] += 1
    cur = _J(mp, sym, n, k, occ_ptr, occ, csz, prev_s, prev_g, next_s, next_g, TB, A, apL, logapL, lgA, order, F,
             1.0, wC, wA)
    best = cur
    best_map[:] = mp
    stamp = np.zeros(n, np.int64)
    starts = np.empty(7 * n, np.int64)
    tick = 0
    dd = np.empty(26)
    for it in range(nmoves):
        T = T0 + (T1 - T0) * it / nmoves
        s = free[np.random.randint(nfree)]
        old = mp[s]
        tick += 1
        m = _collect(s, occ_ptr, occ, n, stamp, tick, starts)
        base = _win_sum(text, starts, m, order, TB, F)
        if mode == 0:
            new = np.random.randint(25)
            if new >= old:
                new += 1
            _set(s, new, text, occ_ptr, occ)
            d = (_win_sum(text, starts, m, order, TB, F) - base
                 + _dCA(s, old, new, mp, nL, kL, csz, prev_s, prev_g, next_s, next_g, A, apL, logapL, lgA, wC, wA))
            if d > 0.0 or (T > 0.0 and np.random.random() < math.exp(d / T)):
                _commit(s, old, new, mp, nL, kL, csz)
                cur += d
            else:
                _set(s, old, text, occ_ptr, occ)
                continue
        else:
            mx = 0.0
            for g in range(26):
                if g == old:
                    dd[g] = 0.0
                    continue
                _set(s, g, text, occ_ptr, occ)
                dd[g] = (_win_sum(text, starts, m, order, TB, F) - base
                         + _dCA(s, old, g, mp, nL, kL, csz, prev_s, prev_g, next_s, next_g, A, apL, logapL, lgA,
                                wC, wA))
                if dd[g] > mx:
                    mx = dd[g]
            if T > 0.0:
                tot = 0.0
                for g in range(26):
                    dd[g] = math.exp((dd[g] - mx) / T)
                    tot += dd[g]
                u = np.random.random() * tot
                new = 0
                acc = dd[0]
                while acc < u and new < 25:
                    new += 1
                    acc += dd[new]
                d = mx + T * math.log(dd[new])
            else:
                new = old
                for g in range(26):
                    if dd[g] >= mx and dd[g] > 0.0:
                        new = g
                        break
                d = mx if new != old else 0.0
            if new == old:
                _set(s, old, text, occ_ptr, occ)
                continue
            _set(s, new, text, occ_ptr, occ)
            _commit(s, old, new, mp, nL, kL, csz)
            cur += d
        if cur > best:
            best = cur
            best_map[:] = mp
    return cur, best


@njit(parallel=True, cache=True)
def _chains(MP, free, nfree, T0, T1, nmoves, mode, seeds, order, F, wC, wA,
            sym, n, k, occ_ptr, occ, csz, prev_s, prev_g, next_s, next_g, TB, A, apL, logapL, lgA, BEST):
    """Independent chains in parallel (one per row of MP; per-row T0/T1 arrays). MP rows end in the final
    state, BEST rows in the best state; returns (final J, best J)."""
    R = MP.shape[0]
    cur = np.empty(R)
    best = np.empty(R)
    for r in prange(R):
        a, b = _chain(MP[r], free, nfree, T0[r], T1[r], nmoves, mode, seeds[r], order, F, wC, wA, sym, n, k,
                      occ_ptr, occ, csz, prev_s, prev_g, next_s, next_g, TB, A, apL, logapL, lgA, BEST[r])
        cur[r] = a
        best[r] = b
    return cur, best


def polish(P, mp, free=None, F=NOFLOOR, wC=1.0, wA=1.0):
    """Greedy heat-bath (T = 0) sweeps to a local optimum."""
    mp = np.array(mp, np.int64)
    free = np.arange(P.k, dtype=np.int64) if free is None else np.asarray(free, np.int64)
    prev = -1e300
    for sweep in range(20):
        MP = mp[None].copy()
        BEST = MP.copy()
        _, b = _chains(MP, free, len(free), np.zeros(1), np.zeros(1), 3 * len(free), 1,
                       np.array([1000 + sweep], np.int64), 7, F, wC, wA, *P.st(), BEST)
        mp = BEST[0]
        if b[0] <= prev + 1e-9:
            break
        prev = b[0]
    return mp


def run_chains(P, maps, T0, T1, nmoves, mode=0, seed=0, order=7, F=NOFLOOR, free=None, wC=1.0, wA=1.0):
    MP = np.ascontiguousarray(np.array(maps, np.int64))
    R = MP.shape[0]
    BEST = MP.copy()
    free = np.arange(P.k, dtype=np.int64) if free is None else np.asarray(free, np.int64)
    T0 = np.broadcast_to(np.asarray(T0, float), (R,)).copy()
    T1 = np.broadcast_to(np.asarray(T1, float), (R,)).copy()
    seeds = np.random.default_rng(seed).integers(1, 2 ** 31 - 1, R).astype(np.int64)
    cur, best = _chains(MP, free, len(free), T0, T1, int(nmoves), mode, seeds, order, F, wC, wA, *P.st(), BEST)
    return MP, cur, BEST, best


# ============================================================================================ M8.9 stages
def screen(P, R1=32, keep=4, seed=0, moves=2_000_000):
    """M8.9 screen32 first stage: R1 order-4 anneals (T 3 -> 0.05) from pinit-random maps; keep the best
    `keep` by order-7 J."""
    rng = np.random.default_rng(seed)
    init = rng.choice(26, size=(R1, P.k), p=P.pinit).astype(np.int64)
    _, _, BEST, _ = run_chains(P, init, 3.0, 0.05, moves, mode=0, seed=seed + 1, order=4)
    sc = np.array([P.J(m) for m in BEST])
    o = np.argsort(-sc)[:keep]
    return BEST[o], sc[o]


def solve_base(P, seed=0, R1=32, keep=4, moves7=1_000_000):
    maps, _ = screen(P, R1, keep, seed)
    _, _, BEST, best = run_chains(P, maps, 1.0, 0.05, moves7, mode=0, seed=seed + 2, order=7)
    out = [polish(P, m) for m in BEST]
    sc = [P.J(m) for m in out]
    b = int(np.argmax(sc))
    return out[b], sc[b], {"restart_J": [round(x, 1) for x in sc]}


def solve_floor(P, seed=0, F=-5.0, R1=32, keep=4, moves_f=1_000_000, moves7=300_000, T0f=1.0):
    maps, _ = screen(P, R1, keep, seed)
    _, _, BEST, _ = run_chains(P, maps, T0f, 0.05, moves_f, mode=0, seed=seed + 2, order=7, F=F)
    _, _, BEST, _ = run_chains(P, BEST, 0.3, 0.02, moves7, mode=0, seed=seed + 3, order=7)
    out = [polish(P, m) for m in BEST]
    sc = [P.J(m) for m in out]
    b = int(np.argmax(sc))
    return out[b], sc[b], {"restart_J": [round(x, 1) for x in sc]}


def solve_pt(P, seed=0, R1=32, keep=4, nrep=16, Tlo=0.2, Thi=3.0, rounds=400, sweep=2000, mode=1, F=NOFLOOR,
             init=None):
    """Replica exchange. `keep` screened maps seed the replicas (cyclically). Ladder geometric Tlo..Thi.
    Each round: every replica runs `sweep` moves at its own fixed temperature (in parallel); then
    neighbor swaps are attempted on alternating even/odd pairs."""
    if init is None:
        maps, _ = screen(P, R1, keep, seed)
    else:
        maps = np.asarray(init, np.int64)
    rng = np.random.default_rng(seed + 5)
    ladder = Tlo * (Thi / Tlo) ** (np.arange(nrep) / max(1, nrep - 1))
    MP = np.ascontiguousarray(np.array([maps[i % len(maps)] for i in range(nrep)], np.int64))
    pos = np.arange(nrep)  # pos[r] = ladder index of replica r
    free = np.arange(P.k, dtype=np.int64)
    BESTALL = MP[0].copy()
    bestall = -1e300
    cur = np.array([P.J(m, F=F) for m in MP])
    nacc = np.zeros(nrep - 1)
    ntry = np.zeros(nrep - 1)
    trace = []
    for rd in range(rounds):
        T = ladder[pos]
        seeds = rng.integers(1, 2 ** 31 - 1, nrep).astype(np.int64)
        BEST = MP.copy()
        cur, best = _chains(MP, free, len(free), T, T, sweep, mode, seeds, 7, F, 1.0, 1.0, *P.st(), BEST)
        b = int(np.argmax(best))
        if best[b] > bestall:
            bestall = best[b]
            BESTALL = BEST[b].copy()
        inv = np.argsort(pos)  # inv[i] = replica at ladder index i
        for i in range(rd % 2, nrep - 1, 2):
            a, c = inv[i], inv[i + 1]
            ntry[i] += 1
            x = (cur[c] - cur[a]) * (1 / ladder[i] - 1 / ladder[i + 1])
            if x >= 0 or rng.random() < math.exp(x):
                pos[a], pos[c] = pos[c], pos[a]
                nacc[i] += 1
        if rd % 50 == 49:
            trace.append({"round": rd + 1, "best": round(float(bestall), 1),
                          "acc_best": P.acc(BESTALL) if hasattr(P, "truth") else None,
                          "cold_J": round(float(cur[np.argsort(pos)[0]]), 1)})
    mp = polish(P, BESTALL)
    return mp, P.J(mp), {"swap_rate": (nacc / np.maximum(ntry, 1)).round(3).tolist(), "ladder":
                         ladder.round(3).tolist(), "trace": trace}


def solve_lns(P, seed=0, R1=32, keep=4, iters=3000, wmin=10, wmax=30, local_moves=150, T0=0.4, T1=0.02,
              accept_slack=0.0, init=None):
    """Iterated ruin-and-recreate from each screened map (chains in sequence; each iteration's local anneal is
    one numba call). Ruin: every symbol occurring in a random text window [p, p+w) gets a fresh random letter
    (pinit); recreate: Metropolis at T0 -> T1 over those symbols only (local_moves per ruined symbol), then a
    greedy heat-bath pass over them. Accept if J does not drop by more than accept_slack."""
    if init is None:
        maps, _ = screen(P, R1, keep, seed)
    else:
        maps = np.asarray(init, np.int64)
    rng = np.random.default_rng(seed + 7)
    R = len(maps)
    MPc = np.ascontiguousarray(np.array([polish(P, m) for m in maps], np.int64))  # current state per restart
    cur = np.array([P.J(m) for m in MPc])
    nacc = np.zeros(R, int)
    for it in range(iters):
        # same ruin window for every restart in this iteration, so they run as one parallel call
        w = int(rng.integers(wmin, wmax + 1))
        p = int(rng.integers(0, P.n - w))
        ss = np.unique(P.sym[p:p + w]).astype(np.int64)
        cand = MPc.copy()
        cand[:, ss] = rng.choice(26, size=(R, len(ss)), p=P.pinit)
        BEST = cand.copy()
        _chains(cand, ss, len(ss), np.full(R, T0), np.full(R, T1), local_moves * len(ss), 0,
                rng.integers(1, 2 ** 31 - 1, R).astype(np.int64), 7, NOFLOOR, 1.0, 1.0, *P.st(), BEST)
        MP2 = BEST.copy()
        BEST2 = MP2.copy()
        _, b = _chains(MP2, ss, len(ss), np.zeros(R), np.zeros(R), 2 * len(ss), 1,
                       rng.integers(1, 2 ** 31 - 1, R).astype(np.int64), 7, NOFLOOR, 1.0, 1.0, *P.st(), BEST2)
        ok = b >= cur - accept_slack
        nacc += (b > cur + 1e-9) & ok
        MPc[ok] = BEST2[ok]
        cur[ok] = b[ok]
    outs = [polish(P, m) for m in MPc]
    sc = [P.J(m) for m in outs]
    bi = int(np.argmax(sc))
    return outs[bi], sc[bi], {"restart_J": [round(x, 1) for x in sc], "improvements": nacc.tolist()}


# ============================================================================================ experiments
def _out(exp):
    OUT.mkdir(parents=True, exist_ok=True)
    return OUT / f"{exp}.jsonl"


def _done(exp):
    f = _out(exp)
    ids = set()
    if f.exists():
        for ln in f.read_text().splitlines():
            if ln.strip():
                ids.add(json.loads(ln)["id"])
    return ids


def _write(exp, rec):
    with open(_out(exp), "a") as f:
        f.write(json.dumps(rec) + "\n")


def exp_basin(reps, worker, nworkers):
    """Planted map with a fraction x of symbols re-drawn at random; three schedules."""
    jobs = [(kind, rep, x) for kind in ("prose", "names") for rep in reps for x in (0.1, 0.3, 0.5, 0.7)]
    done = _done("basin")
    for i, (kind, rep, x) in enumerate(jobs):
        jid = f"basin_{kind}_{rep}_{x}"
        if i % nworkers != worker or jid in done:
            continue
        c, p = control(kind, rep)
        P = Prob(c, p)
        rng = np.random.default_rng(K._seed(jid))
        start = P.tmap.copy()
        pick = rng.random(P.k) < x
        start[pick] = rng.choice(26, size=int(pick.sum()), p=P.pinit)
        rec = {"id": jid, "kind": kind, "rep": rep, "x": x, "acc_start": P.acc(start), "J_start": P.J(start),
               "J_truth": P.J(P.tmap)}
        t0 = time.time()
        g = polish(P, start)
        rec["greedy"] = {"acc": P.acc(g), "J": P.J(g)}
        for tag, T0, T1, mv in (("lowT", 0.3, 0.02, 300_000), ("m89", 1.0, 0.05, 1_000_000)):
            _, _, BEST, _ = run_chains(P, np.repeat(start[None], 2, 0), T0, T1, mv, seed=K._seed(jid + tag))
            res = [polish(P, m) for m in BEST]
            rec[tag] = {"acc": [P.acc(m) for m in res], "J": [P.J(m) for m in res]}
        rec["secs"] = round(time.time() - t0, 1)
        _write("basin", rec)
        print(jid, json.dumps({k: rec[k] for k in ("acc_start", "greedy", "lowT", "m89")}), flush=True)


def exp_seed(reps, worker, nworkers):
    """Clamp a fraction f of symbols to the planted letters (most frequent symbols first, or random);
    the rest from random with M8.9's schedule (order 4 x 2M, keep best of 8 by order-7 J, order 7 x 1M)."""
    jobs = [(kind, rep, f, how) for kind in ("prose", "names") for rep in reps
            for f in (0.1, 0.2, 0.3, 0.45) for how in ("freq", "random")]
    done = _done("seed")
    for i, (kind, rep, f, how) in enumerate(jobs):
        jid = f"seed_{kind}_{rep}_{f}_{how}"
        if i % nworkers != worker or jid in done:
            continue
        c, p = control(kind, rep)
        P = Prob(c, p)
        rng = np.random.default_rng(K._seed(jid))
        nc = int(round(f * P.k))
        if how == "freq":
            order = np.lexsort((rng.random(P.k), -P.csz))
        else:
            order = rng.permutation(P.k)
        clamp = order[:nc]
        free = np.setdiff1d(np.arange(P.k), clamp).astype(np.int64)
        t0 = time.time()
        init = rng.choice(26, size=(8, P.k), p=P.pinit).astype(np.int64)
        init[:, clamp] = P.tmap[clamp]
        _, _, B4, _ = run_chains(P, init, 3.0, 0.05, 2_000_000, seed=K._seed(jid + "4"), order=4, free=free)
        sc = np.array([P.J(m) for m in B4])
        top = B4[np.argsort(-sc)[:2]]
        _, _, B7, _ = run_chains(P, top, 1.0, 0.05, 1_000_000, seed=K._seed(jid + "7"), order=7, free=free)
        res = [polish(P, m, free=free) for m in B7]
        J = [P.J(m) for m in res]
        b = int(np.argmax(J))
        mp = res[b]
        clamped_pos = np.isin(P.sym, clamp)
        rec = {"id": jid, "kind": kind, "rep": rep, "f": f, "how": how, "n_clamped": nc,
               "pos_covered": float(clamped_pos.mean()), "acc": P.acc(mp),
               "acc_free_pos": float((mp[P.sym] == P.truth)[~clamped_pos].mean()),
               "J": J[b], "J_truth": P.J(P.tmap), "secs": round(time.time() - t0, 1)}
        _write("seed", rec)
        print(jid, rec["pos_covered"], rec["acc"], rec["acc_free_pos"], rec["J"], rec["J_truth"], flush=True)


def complete(P, clamp, letters, seed, n4=8, keep=2, moves4=2_000_000, moves7=1_000_000):
    """M8.9's schedule with the symbols `clamp` fixed to `letters`: n4 order-4 anneals, best `keep` by
    order-7 J go on to order 7, greedy polish. Returns (best map, its J, all final maps, their J)."""
    rng = np.random.default_rng(seed)
    clamp = np.asarray(clamp, np.int64)
    free = np.setdiff1d(np.arange(P.k), clamp).astype(np.int64)
    init = rng.choice(26, size=(n4, P.k), p=P.pinit).astype(np.int64)
    init[:, clamp] = letters
    _, _, B4, _ = run_chains(P, init, 3.0, 0.05, moves4, seed=seed + 1, order=4, free=free)
    sc = np.array([P.J(m) for m in B4])
    top = B4[np.argsort(-sc)[:keep]]
    _, _, B7, _ = run_chains(P, top, 1.0, 0.05, moves7, seed=seed + 2, order=7, free=free)
    res = [polish(P, m, free=free) for m in B7]
    J = np.array([P.J(m) for m in res])
    b = int(np.argmax(J))
    return res[b], float(J[b]), res, J


def exp_seed2(reps, worker, nworkers):
    """Lower end of the seed curve (random clamps, all correct), and noisy seeds: 10% of symbols clamped,
    of which only a share q carry the planted letter (the rest a wrong letter drawn from pinit)."""
    jobs = [(kind, rep, f, q) for kind in ("prose", "names") for rep in reps
            for f, q in ((0.02, 1.0), (0.05, 1.0), (0.1, 0.7), (0.1, 0.4), (0.1, 0.0))]
    done = _done("seed2")
    for i, (kind, rep, f, q) in enumerate(jobs):
        jid = f"seed2_{kind}_{rep}_{f}_{q}"
        if i % nworkers != worker or jid in done:
            continue
        c, p = control(kind, rep)
        P = Prob(c, p)
        rng = np.random.default_rng(K._seed(jid))
        nc = max(1, int(round(f * P.k)))
        clamp = rng.permutation(P.k)[:nc]
        letters = P.tmap[clamp].copy()
        wrong = rng.random(nc) >= q
        for j in np.nonzero(wrong)[0]:
            while letters[j] == P.tmap[clamp[j]]:
                letters[j] = rng.choice(26, p=P.pinit)
        t0 = time.time()
        mp, J, _, _ = complete(P, clamp, letters, K._seed(jid + "c"))
        cp = np.isin(P.sym, clamp)
        rec = {"id": jid, "kind": kind, "rep": rep, "f": f, "q": q, "n_clamped": int(nc),
               "n_correct_clamps": int((~wrong).sum()), "pos_covered": float(cp.mean()), "acc": P.acc(mp),
               "acc_free_pos": float((mp[P.sym] == P.truth)[~cp].mean()), "J": J, "J_truth": P.J(P.tmap),
               "secs": round(time.time() - t0, 1)}
        _write("seed2", rec)
        print(jid, rec["n_correct_clamps"], nc, round(rec["acc"], 3), round(J, 1), round(rec["J_truth"], 1),
              flush=True)


def exp_consensus(reps, worker, nworkers):
    """Can agreement between independent solves pick correct anchors without the truth? R = 16 independent
    M8.9-style solves (order 4, then order 7; no screening); per symbol, the modal letter and its share.
    Records the precision of the top-m symbols by agreement (m = 5%, 10%, 20% of k), then runs one round of
    anchor bootstrapping: clamp the top 10% by agreement to their modal letters and complete."""
    jobs = [(kind, rep) for kind in ("prose", "names") for rep in reps]
    done = _done("consensus")
    for i, (kind, rep) in enumerate(jobs):
        jid = f"consensus_{kind}_{rep}"
        if i % nworkers != worker or jid in done:
            continue
        c, p = control(kind, rep)
        P = Prob(c, p)
        seed = K._seed(jid)
        rng = np.random.default_rng(seed)
        t0 = time.time()
        R = 16
        init = rng.choice(26, size=(R, P.k), p=P.pinit).astype(np.int64)
        _, _, B4, _ = run_chains(P, init, 3.0, 0.05, 2_000_000, seed=seed + 1, order=4)
        _, _, B7, _ = run_chains(P, B4, 1.0, 0.05, 1_000_000, seed=seed + 2, order=7)
        maps = np.array([polish(P, m) for m in B7])
        J = np.array([P.J(m) for m in maps])
        acc = [P.acc(m) for m in maps]
        cnt = np.zeros((P.k, 26))
        for m in maps:
            cnt[np.arange(P.k), m] += 1
        modal = cnt.argmax(1)
        share = cnt.max(1) / R
        correct = modal == P.tmap
        order = np.lexsort((-P.csz, -share))
        prec = {}
        for fr in (0.05, 0.1, 0.2):
            m_ = int(round(fr * P.k))
            prec[str(fr)] = float(correct[order[:m_]].mean())
        # bootstrapping round: clamp top 10% by agreement
        m_ = int(round(0.1 * P.k))
        clamp = order[:m_]
        mp, Jc, _, _ = complete(P, clamp, modal[clamp], seed + 3)
        rec = {"id": jid, "kind": kind, "rep": rep, "R": R, "acc_runs": acc, "J_runs": J.round(1).tolist(),
               "acc_bestJ": acc[int(np.argmax(J))], "share_mean": float(share.mean()),
               "modal_precision_all": float(correct.mean()), "precision_top": prec,
               "boot_acc": P.acc(mp), "boot_J": Jc, "J_truth": P.J(P.tmap), "secs": round(time.time() - t0, 1)}
        _write("consensus", rec)
        print(jid, json.dumps({k: rec[k] for k in ("acc_bestJ", "modal_precision_all", "precision_top",
                                                    "boot_acc", "boot_J", "J_truth")}), flush=True)


def exp_crib(reps, worker, nworkers):
    """Upper bound of a crib-anchored solve (positions known): on M8.9's names_cribs controls, clamp the symbols
    under (one) the single 'bedfordcountyvirginia' occurrence, or (all) every occurrence of the four cribs, to
    the crib letters, and complete with M8.9's schedule."""
    jobs = [(rep, mode) for rep in reps for mode in ("one", "all")]
    done = _done("crib")
    for i, (rep, mode) in enumerate(jobs):
        jid = f"crib_{rep}_{mode}"
        if i % nworkers != worker or jid in done:
            continue
        c, p = control("names_cribs", rep)
        P = Prob(c, p)
        txt = "".join(chr(97 + x) for x in P.truth)
        words = ["bedfordcountyvirginia"] if mode == "one" else list(K.CRIBS)
        pos = np.zeros(P.n, bool)
        nocc = 0
        for w in words:
            st = 0
            while True:
                j = txt.find(w, st)
                if j < 0:
                    break
                pos[j:j + len(w)] = True
                nocc += 1
                st = j + 1
                if mode == "one":
                    break
        clamp = np.unique(P.sym[pos])
        # a symbol under the crib takes the crib letter (majority over its crib positions)
        letters = np.array([np.bincount(P.truth[pos & (P.sym == s)], minlength=26).argmax() for s in clamp], np.int64)
        t0 = time.time()
        mp, J, _, _ = complete(P, clamp, letters, K._seed(jid))
        rec = {"id": jid, "rep": rep, "mode": mode, "occurrences": nocc, "crib_letters": int(pos.sum()),
               "n_clamped": int(len(clamp)), "share_symbols": float(len(clamp) / P.k),
               "share_positions": float(np.isin(P.sym, clamp).mean()), "acc": P.acc(mp), "J": J,
               "J_truth": P.J(P.tmap), "secs": round(time.time() - t0, 1)}
        _write("crib", rec)
        print(jid, rec["occurrences"], rec["n_clamped"], round(rec["share_symbols"], 3), round(rec["acc"], 3),
              round(J - rec["J_truth"], 1), flush=True)


def exp_melt(reps, worker, nworkers):
    """Fixed-T heat-bath chains from the planted map: where does it melt?"""
    jobs = [(kind, rep) for kind in ("prose", "names") for rep in reps]
    done = _done("melt")
    for i, (kind, rep) in enumerate(jobs):
        jid = f"melt_{kind}_{rep}"
        if i % nworkers != worker or jid in done:
            continue
        c, p = control(kind, rep)
        P = Prob(c, p)
        Ts = np.array([0.1, 0.2, 0.3, 0.4, 0.5, 0.7, 1.0])
        t0 = time.time()
        rec = {"id": jid, "kind": kind, "rep": rep, "T": Ts.tolist(), "J_truth": P.J(P.tmap)}
        for tag, start in (("truth", P.tmap),):
            MP = np.repeat(start[None], len(Ts), 0)
            MPf, cur, _, _ = run_chains(P, MP, Ts, Ts, 400_000, mode=0, seed=K._seed(jid + tag))
            rec[tag] = {"acc_final": [P.acc(m) for m in MPf], "J_final": [round(float(x), 1) for x in cur]}
        rand = np.random.default_rng(K._seed(jid)).choice(26, size=(len(Ts), P.k), p=P.pinit)
        MPf, cur, _, _ = run_chains(P, rand, Ts, Ts, 400_000, mode=0, seed=K._seed(jid + "rand"))
        rec["random"] = {"acc_final": [P.acc(m) for m in MPf], "J_final": [round(float(x), 1) for x in cur]}
        rec["secs"] = round(time.time() - t0, 1)
        _write("melt", rec)
        print(jid, json.dumps(rec), flush=True)


def exp_small(reps, worker, nworkers):
    """Scale check: Z340-section-sized book ciphers (153 letters, ratio 0.41, i.e. ~63 symbols), and 300
    letters at 0.43, solved with M8.9's schedule (this module's kernels)."""
    jobs = [(n, r, kind, rep) for (n, r) in ((153, 0.41), (300, 0.43)) for kind in ("prose",) for rep in reps]
    done = _done("small")
    for i, (n, r, kind, rep) in enumerate(jobs):
        jid = f"small_{n}_{r}_{kind}_{rep}"
        if i % nworkers != worker or jid in done:
            continue
        c, p = synth(n, r, kind, K._seed(jid))
        P = Prob(c, p)
        t0 = time.time()
        mp, J, info = solve_base(P, K._seed(jid + "s"))
        rec = {"id": jid, "n": n, "ratio": r, "k": int(P.k), "kind": kind, "rep": rep, "acc": P.acc(mp), "J": J,
               "J_truth": P.J(P.tmap), "secs": round(time.time() - t0, 1),
               "text": "".join(chr(97 + x) for x in mp[P.sym][:80])}
        _write("small", rec)
        print(jid, rec["k"], rec["acc"], J, rec["J_truth"], flush=True)


SOLVERS = {
    "base": lambda P, s: solve_base(P, s),
    "floor5": lambda P, s: solve_floor(P, s, F=-5.0),
    "floor4": lambda P, s: solve_floor(P, s, F=-4.0),
    "floor3": lambda P, s: solve_floor(P, s, F=-3.0),
    "pt": lambda P, s: solve_pt(P, s),
    "pt_metro": lambda P, s: solve_pt(P, s, mode=0, sweep=20000),
    "lns": lambda P, s: solve_lns(P, s),
}


def exp_solver(tag, reps, kinds, worker, nworkers):
    exp = f"solver_{tag}"
    jobs = [(kind, rep) for kind in kinds for rep in reps]
    done = _done(exp)
    base = m89_baseline()
    for i, (kind, rep) in enumerate(jobs):
        jid = f"{exp}_{kind}_{rep}"
        if i % nworkers != worker or jid in done:
            continue
        c, p = control(kind, rep)
        P = Prob(c, p)
        seed = K._seed(jid)
        t0 = time.time()
        mp, J, info = SOLVERS[tag](P, seed)
        secs = time.time() - t0
        b = base.get((kind, rep), {})
        rec = {"id": jid, "solver": tag, "kind": kind, "rep": rep, "seed": seed, "acc": P.acc(mp), "J": J,
               "J_truth": P.J(P.tmap), "search_ok": bool(J >= P.J(P.tmap) - 1e-6), "secs": round(secs, 1),
               "m89_acc": b.get("acc"), "m89_secs": b.get("secs"), "info": info,
               "text": "".join(chr(97 + x) for x in mp[P.sym][:80])}
        _write(exp, rec)
        print(f"{jid}: acc {rec['acc']:.3f} (M8.9 {rec['m89_acc']}) J {J:.1f} truth {rec['J_truth']:.1f} "
              f"{secs:.0f}s", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("exp")
    ap.add_argument("--reps", default="0,1,2")
    ap.add_argument("--kinds", default="prose,names")
    ap.add_argument("--worker", type=int, default=0)
    ap.add_argument("--nworkers", type=int, default=1)
    a = ap.parse_args()
    reps = [int(x) for x in a.reps.split(",")]
    if a.exp == "basin":
        exp_basin(reps, a.worker, a.nworkers)
    elif a.exp == "seed":
        exp_seed(reps, a.worker, a.nworkers)
    elif a.exp == "melt":
        exp_melt(reps, a.worker, a.nworkers)
    elif a.exp == "seed2":
        exp_seed2(reps, a.worker, a.nworkers)
    elif a.exp == "consensus":
        exp_consensus(reps, a.worker, a.nworkers)
    elif a.exp == "crib":
        exp_crib(reps, a.worker, a.nworkers)
    elif a.exp == "small":
        exp_small(reps, a.worker, a.nworkers)
    else:
        exp_solver(a.exp, reps, a.kinds.split(","), a.worker, a.nworkers)
