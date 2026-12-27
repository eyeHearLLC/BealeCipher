"""M8.74 (H292): a slip-tolerant scan statistic for slipped B3- and B1-part-2-shaped keys in the period corpora (the repair that
M8.73, results/all_streams.md, named: a slipped key's fixed-offset scan peak is often not at the true start in any stream).

Statistic. For every start t of a stream, a lattice over the cipher's occupied decades (as drift_refine.Cipher orders them): decade b
is read at word offset D(b) relative to t, D(first decade) = 0, and D may change between consecutive occupied decades by 0, +-1 or
+-10 words (one unit slip, Beale's kinds), each change costing PEN bits. A decade's emission is the sum, over its cipher numbers, of
the per-letter log-likelihood ratio m6_keysearch.LLR (English text against word initials; an out-of-range word scores OOR bits).
Letter scores decompose over decades, so the best path for every start at once is one backward dynamic program over (decade,
absolute word position): V(t) = the best penalized path score from start t. The top M lattice peaks of the stream (more than 12
starts apart) are traced back (anchored, offsets within +-R = drift_refine's window + slack) and refined with drift_refine's
quadgram local search twice, from the traced profile and from the best constant offset; the better penalized total is kept. The
candidate's statistic is the refined quadgram score (STAT: z_ref or gain = z_ref - z_const) against the stream's fixed-offset scan
mean and sd, exactly as drift_refine standardizes it; its start is t + the refined profile's first offset.

Document statistic: the largest candidate statistic over every distinct stream (h1, hs, eol) and the M peaks. Family: every
English document (K = all; 10,750 for B3, 10,004 for B1 part 2), alpha 0.01 family-wise, tail model as drift_refine. A planted key
is flagged when a candidate of the encoder's stream starts within +-12 of the true start with statistic at or above the threshold,
or by the scan route (M8.57); claimed when flagged and the frozen A2 passes by that route.

    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m874_slip_scan.py tune --worker 0 --of 2      # pilot: tuning seeds, slips 0.03 / 0.09
    .venv/bin/python -I beale/m874_slip_scan.py choose                                         # PEN, M, STAT from the pilot -> config.json
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m874_slip_scan.py null --worker 0 --of 2      # shuffled null, every English document
    .venv/bin/python -I beale/m874_slip_scan.py thresholds                                     # -> thresholds.json (commit before plant)
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m874_slip_scan.py plant --worker 0 --of 2     # M8.57's 7,200 trials, draw for draw
    .venv/bin/python -I beale/m874_slip_scan.py freeze                                         # power, reproduction gate, the gate
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m874_slip_scan.py real --worker 0 --of 2      # only if the gate is met
    .venv/bin/python -I beale/m874_slip_scan.py report

Imports (never edits) beale.m857_period_planted, beale.m869_start_rule, beale.m873_all_streams, beale.drift_refine,
beale.m6_keysearch. Writes only data/derived/slip_scan/ and results/slip_scan.json.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit, prange

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from beale import m857_period_planted as M57  # noqa: E402
from beale import m869_start_rule as M69  # noqa: E402

OUT = Path(os.environ.get("M874_OUT", ROOT / "data/derived/slip_scan"))
CONFIG, THR_F, FROZEN = OUT / "config.json", OUT / "thresholds.json", OUT / "frozen.json"
CORPORA, TARGETS, SLIPS, WINDOW = M57.CORPORA, M57.TARGETS, M57.SLIPS, M57.WINDOW
ALPHA, Q_TAIL, GATE = 0.01, M69.Q_TAIL, 0.60
SEED = 2026120804            # the frozen null's shuffles
TUNE_SEED = 2026120805       # pilot only: its own null shuffles, hosts and plants
OOR = -4.0                   # bits for a cipher number that falls past the end of the stream
STEPS = np.array([0, 1, -1, 10, -10], np.int64)
COSTS = np.array([0, 1, 1, 1, 1], np.float64)
PEN_GRID = (4.0, 8.0, 16.0, 32.0)        # bits per slip, tried in the pilot
M_GRID = (1, 3)
STAT_GRID = ("z_ref", "gain")
SCAN_GRID = (False, True)     # also refine the fixed scan's best start (M8.73's candidate)
MMAX = max(M_GRID)
TUNE_RATES = (("0.03", 0.03), ("0.09", 0.09))   # Beale's rate (0.0617) is not used in the pilot
N_TUNE_PLANTS = 100          # per target x tuning rate
N_TUNE_NULL = 400            # pilot null documents
jl_read, prop, band, now = M57.jl_read, M57.prop, M57.band, M69.now


# ------------------------------------------------------------------------------------------------ numba core
@njit(cache=True)
def _emit(W, c, bptr, bidx, b, t, llr, oor):
    n = W.shape[0]
    e = 0.0
    for q in range(bptr[b], bptr[b + 1]):
        p = t + c[bidx[q]] - 1
        if p < 0 or p >= n:
            e += oor
        else:
            x = W[p]
            e += llr[x] if 0 <= x < 26 else oor
    return e


@njit(parallel=True, cache=True)
def lattice_v0(W, c, bptr, bidx, nbk, llr, oor, pen, steps, costs):
    """Backward DP over occupied decades and absolute word positions: V[t] = best penalized LLR path whose first decade is read
    at position t (decade b read at t_b; t_{b+1} - t_b in steps)."""
    n = W.shape[0]
    V = np.empty(n)
    Vn = np.empty(n)
    for t in prange(n):
        V[t] = _emit(W, c, bptr, bidx, nbk - 1, t, llr, oor)
    for b in range(nbk - 2, -1, -1):
        for t in prange(n):
            best = -1e300
            for k in range(steps.shape[0]):
                u = t + steps[k]
                if u < 0 or u >= n:
                    continue
                v = V[u] - pen * costs[k]
                if v > best:
                    best = v
            Vn[t] = _emit(W, c, bptr, bidx, b, t, llr, oor) + best
        for t in prange(n):
            V[t] = Vn[t]
    return V


@njit(cache=True)
def trace_anchored(W, c, bptr, bidx, nbk, llr, oor, pen, steps, costs, t0, R):
    """Best path from start t0 with every offset within [-R, R] (D(first decade) = 0). -> (score, profile)."""
    no = 2 * R + 1
    V = np.full((nbk, no), -1e300)
    ptr = np.zeros((nbk, no), np.int64)
    for o in range(no):
        V[nbk - 1, o] = _emit(W, c, bptr, bidx, nbk - 1, t0 + o - R, llr, oor)
    for b in range(nbk - 2, -1, -1):
        for o in range(no):
            best, bk = -1e300, 0
            for k in range(steps.shape[0]):
                u = o + steps[k]
                if u < 0 or u >= no:
                    continue
                v = V[b + 1, u] - pen * costs[k]
                if v > best:
                    best, bk = v, k
            V[b, o] = _emit(W, c, bptr, bidx, b, t0 + o - R, llr, oor) + best
            ptr[b, o] = bk
    prof = np.empty(nbk, np.int64)
    o = R
    for b in range(nbk):
        prof[b] = o - R
        if b < nbk - 1:
            o = o + steps[ptr[b, o]]
    return V[0, R], prof


# ------------------------------------------------------------------------------------------------ the statistic
def refine_cand(W, cp, t0, pen, R, p, llr, mu, sd, v, vmu, vsd):
    """Refine from start t0 twice (traced lattice profile; best constant offset) and keep the better penalized total."""
    from beale import drift_refine as DR
    from beale.m6_keysearch import P4
    _, prof_lat = trace_anchored(W, cp.c, cp.bptr, cp.bidx, cp.nbk, llr, OOR, float(pen), STEPS, COSTS, int(t0), int(R))
    best = None
    for init in ("lattice", "const"):
        prof = prof_lat.copy() if init == "lattice" else np.full(cp.nbk, -10 ** 9, np.int64)
        tot, cost, it, raw0, b0, bt = DR.refine_core(W, cp.c, int(t0), P4, DR.FLOOR, cp.bpos, cp.bptr, cp.bidx, cp.nbk,
                                                     int(p["window"]), int(R), float(p["pen"]), DR.MOVE_STEPS, int(p["max_seg"]),
                                                     int(p["max_iter"]), prof)
        pent = tot - p["pen"] * cost
        if best is None or pent > best[0]:
            best = (pent, cost, bt, int(prof[0]), init)
    pent, cost, bt, p0f, init = best
    zr = float((pent / cp.nq - mu) / (sd + 1e-12))
    zc = float((bt / cp.nq - mu) / (sd + 1e-12))
    zl = float((v[t0] - vmu) / (vsd + 1e-12)) if t0 < len(v) else None
    return {"t0": int(t0), "start": int(t0) + p0f, "z_lat": None if zl is None else round(zl, 3),
            "lat_changes": int(np.count_nonzero(np.diff(prof_lat))), "z_ref": round(zr, 3), "z_const": round(zc, 3),
            "gain": round(zr - zc, 3), "slips": int(cost), "init": init}


def stream_candidates(W, cp, pens, m=MMAX, sc_stats=None):
    """For one stream and cipher: fixed-offset scan stats, then per lattice penalty the top m lattice peaks, each refined from the
    traced profile and from the best constant offset (drift_refine.refine_core, DEFAULTS). -> (mu, sd, z_scan, g_scan, {pen: [cands]})."""
    from beale import drift_refine as DR
    from beale.m6_keysearch import LLR, P4
    W = np.ascontiguousarray(W, np.int64)
    sc, mu, sd = sc_stats if sc_stats is not None else DR.text_stats(W, cp.c)
    g_scan = int(np.argmax(sc))
    z_scan = float((sc[g_scan] - mu) / (sd + 1e-12))
    nst = len(W) - cp.maxc + 1
    p = dict(DR.DEFAULTS)
    R = p["window"] + p["slack"]
    llr = np.ascontiguousarray(LLR, np.float64)
    out = {}
    for pen in pens:
        V = lattice_v0(W, cp.c, cp.bptr, cp.bidx, cp.nbk, llr, OOR, float(pen), STEPS, COSTS)
        if nst <= 0:
            out[pen] = []
            continue
        v = V[:nst]
        vmu, vsd = float(v.mean()), float(v.std())
        cands = [refine_cand(W, cp, t0, pen, R, p, llr, mu, sd, v, vmu, vsd) for t0 in M69.top_peaks(v, m)]
        cands.append({**refine_cand(W, cp, g_scan, pen, R, p, llr, mu, sd, v, vmu, vsd), "scan_start": True})
        out[pen] = cands
    return mu, sd, z_scan, g_scan, out


def cand_sel(cands, m, with_scan):
    """The candidates a configuration uses: the first m lattice peaks, plus the scan's best start if with_scan."""
    lat = [c for c in cands if not c.get("scan_start")][:m]
    return lat + ([c for c in cands if c.get("scan_start")] if with_scan else [])


def cand_stat(cands, m, stat, with_scan):
    return max((c[stat] for c in cand_sel(cands, m, with_scan)), default=-99.0)


# ------------------------------------------------------------------------------------------------ planted trial (generic)
def make_plant(S, lab, t, rate, seeds, T, letters_of, n_pairs, plain_kind):
    """M8.57's construction with the given seed tuple: seeds = (host rng seed list, numbering seed list, encoding seed list)."""
    from beale import drift_refine as DR
    from beale.b3_fabrication_model import names_list
    c = T[t]
    n, nmax = len(c), int(c.max())
    W = np.ascontiguousarray(S[lab], np.int64)
    rng = np.random.default_rng(seeds[0])
    wts = DR.number_weights(c, nmax)
    nums, words, ev = DR.slipped_numbering(nmax, rate, np.random.default_rng(seeds[1]))
    span = int(max(words)) + 1
    if len(W) < span + 101:
        return None
    p0 = int(rng.integers(0, len(W) - span - 100))
    q = int(rng.integers(0, n_pairs))
    L = letters_of(q)
    a = int(rng.integers(0, len(L) - n))
    plain = {"prose": L[a:a + n], "names": names_list(rng, n).astype(np.int64)}[plain_kind]
    cs = DR.encode(plain, W[p0:], nums, words, wts, np.random.default_rng(seeds[2]))
    return {"W": W, "cs": cs, "p0": p0, "span": span, "n_events": len(ev)}


def _letters_loader():
    from beale.ngram import to_idx
    pairs = [p for p in json.loads((ROOT / "data/derived/edition_drift/pairs.json").read_text())["pairs"] if p["in_power_test"]]
    lc = {}

    def letters_of(q):
        if q not in lc:
            if len(lc) > 40:
                lc.clear()
            lc[q] = to_idx((ROOT / pairs[q]["cached_text"]["gutenberg"]).read_text(encoding="utf-8"))
        return lc[q]
    return letters_of, len(pairs)


def enc_stream_key(S, lab):
    """The stream label under which the encoder's stream is scanned (an identical earlier stream is scanned once)."""
    for s in S:
        if len(S[s]) == len(S[lab]) and np.array_equal(S[s], S[lab]):
            return s
    return lab


# ------------------------------------------------------------------------------------------------ pilot (tuning seeds only)
def tune_manifest():
    docs, _ = M69.null_docs()
    rng = np.random.default_rng([TUNE_SEED, 1])
    null_sel = sorted(rng.choice(len(docs), size=N_TUNE_NULL, replace=False).tolist())
    plants = []
    for ti, t in enumerate(TARGETS):
        for ri, (rk, _) in enumerate(TUNE_RATES):
            hs = rng.choice(len(docs), size=N_TUNE_PLANTS, replace=False)
            for k, h in enumerate(hs):
                plants.append({"target": t, "slip": rk, "k": k, "doc_i": int(h), "plain": ["prose", "names"][k % 2],
                               "conv_draw": int(rng.integers(0, 3))})
    return docs, null_sel, plants


def cmd_tune(args):
    from beale import drift_refine as DR
    OUT.mkdir(parents=True, exist_ok=True)
    T = DR.targets()
    cps = {t: DR.Cipher(T[t]) for t in TARGETS}
    docs, null_sel, plants = tune_manifest()
    letters_of, n_pairs = _letters_loader()
    f_out = OUT / f"tune_w{args.worker}.jsonl"
    done = {(r["kind"], r["key"]) for w in range(args.of) for r in jl_read(OUT / f"tune_w{w}.jsonl")}
    log = open(OUT / f"run_tune_w{args.worker}.log", "a")
    jobs = [("plant", p) for p in plants] + [("null", i) for i in null_sel]
    mine = [j for k, j in enumerate(jobs) if k % args.of == args.worker]
    n, t0 = 0, time.time()
    rates = dict(TUNE_RATES)
    for kind, j in mine:
        key = f"{j['target']}|{j['slip']}|{j['k']}" if kind == "plant" else str(j)
        if (kind, key) in done:
            continue
        if (OUT / "STOP").exists():
            return 3
        t1 = time.time()
        if kind == "plant":
            src, doc, nw = docs[j["doc_i"]]
            S = M69.doc_streams(src, doc)
            labs = list(S)
            lab = labs[j["conv_draw"] % len(labs)]
            ti = TARGETS.index(j["target"])
            sd_ = [TUNE_SEED, 2, ti, [r for r, _ in TUNE_RATES].index(j["slip"]), j["k"]]
            pl = make_plant(S, lab, j["target"], rates[j["slip"]], (sd_ + [0], sd_ + [1], sd_ + [2]), T, letters_of, n_pairs, j["plain"])
            if pl is None:
                row = {"kind": kind, "key": key, "skipped": True}
            else:
                cp = DR.Cipher(pl["cs"])
                sc, mu, sd = DR.text_stats(pl["W"], pl["cs"])
                lo, hi = max(0, pl["p0"] - WINDOW), min(len(sc) - 1, pl["p0"] + WINDOW)
                z_win = float((sc[lo:hi + 1].max() - mu) / (sd + 1e-12))
                _, _, z_scan, g_scan, cands = stream_candidates(pl["W"], cp, PEN_GRID, sc_stats=(sc, mu, sd))
                for pen in cands:
                    for cnd in cands[pen]:
                        cnd["near"] = bool(abs(cnd["start"] - pl["p0"]) <= WINDOW)
                row = {"kind": kind, "key": key, "target": j["target"], "slip": j["slip"], "src": src, "doc": doc, "conv": lab,
                       "p0": pl["p0"], "n_events": pl["n_events"], "z_win": round(z_win, 3), "z_scan": round(z_scan, 3),
                       "g_scan_off": g_scan - pl["p0"], "cands": {str(k): v for k, v in cands.items()}}
        else:
            src, doc, nw = docs[j]
            S = M69.doc_streams(src, doc)
            row = {"kind": kind, "key": key, "src": src, "doc": doc, "n_words": nw, "targets": {}}
            seen = []
            for ti, t in enumerate(TARGETS):
                c = np.random.default_rng([TUNE_SEED, 3, j, ti]).permutation(T[t])
                cp = DR.Cipher(c)
                per = {}
                for s, Ws in S.items():
                    if any(len(Ws) == len(S[x]) and np.array_equal(Ws, S[x]) for x in per):
                        continue
                    _, _, z_scan, _, cands = stream_candidates(Ws, cp, PEN_GRID)
                    per[s] = {"z_scan": round(z_scan, 3), "cands": {str(k): v for k, v in cands.items()}}
                row["targets"][t] = per
            del seen
        row["secs"] = round(time.time() - t1, 2)
        with open(f_out, "a") as f:
            f.write(json.dumps(row) + "\n")
        n += 1
        if n % 10 == 0:
            log.write(f"{now()} tune worker {args.worker}: {n} jobs, {time.time() - t0:.0f}s\n")
            log.flush()
    log.write(f"{now()} tune worker {args.worker} done, {n} jobs in {time.time() - t0:.0f}s\n")
    return 0


def tune_rows(of=2):
    P, N = {}, {}
    for w in range(of):
        for r in jl_read(OUT / f"tune_w{w}.jsonl"):
            if r["kind"] == "plant" and "cands" in r:
                P[r["key"]] = r
            elif r["kind"] == "null" and "targets" in r:
                N[r["key"]] = r
    return list(P.values()), list(N.values())


def cmd_choose(args):
    """Pick (PEN, M, STAT) from the pilot only: flag power (scan route or lattice route) at the pilot-null threshold for the full
    family, averaged over the two targets and the two tuning slip rates (0.03, 0.09). Ties: larger PEN, smaller M, z_ref, without the scan start."""
    from beale import drift_refine as DR
    if CONFIG.exists() and not args.force:
        sys.exit(f"{CONFIG} exists; not overwritten")
    P, N = tune_rows()
    ndoc = json.loads((ROOT / "data/derived/longer_shortlist/frozen.json").read_text())["n_english_docs"]
    grid = []
    for pen in PEN_GRID:
        for m in M_GRID:
            for st in STAT_GRID:
              for ws in SCAN_GRID:
                e = {"pen": pen, "m": m, "stat": st, "with_scan": ws, "thr": {}, "power": {}}
                for t in TARGETS:
                    g = np.array([max(cand_stat(v["cands"][str(pen)], m, st, ws) for v in r["targets"][t].values()) for r in N])
                    tm = DR.tail_model(g, Q_TAIL)
                    thr = float(DR.tail_threshold(tm, ndoc[t], ALPHA))
                    e["thr"][t] = round(thr, 3)
                    for rk, _ in TUNE_RATES:
                        R = [r for r in P if r["target"] == t and r["slip"] == rk]
                        fl = [bool(r["z_win"] >= M57.Z_HIT or any(c["near"] and c[st] >= thr for c in cand_sel(r["cands"][str(pen)], m, ws))) for r in R]
                        lat = [bool(any(c["near"] for c in cand_sel(r["cands"][str(pen)], m, ws))) for r in R]
                        e["power"][f"{t}|{rk}"] = {"flag": round(float(np.mean(fl)), 3), "near": round(float(np.mean(lat)), 3), "n": len(R)}
                e["score"] = round(float(np.mean([v["flag"] for v in e["power"].values()])), 4)
                grid.append(e)
    grid.sort(key=lambda e: (-e["score"], -e["pen"], e["m"], STAT_GRID.index(e["stat"]), e["with_scan"]))
    ch = grid[0]
    base = {t: {rk: round(float(np.mean([r["z_win"] >= M57.Z_HIT for r in P if r["target"] == t and r["slip"] == rk])), 3) for rk, _ in TUNE_RATES} for t in TARGETS}
    cfg = {"chosen_at": now(), "rule": cmd_choose.__doc__.strip(), "chosen": {"pen": ch["pen"], "m": ch["m"], "stat": ch["stat"], "with_scan": ch["with_scan"]},
           "n_pilot_null_docs": len(N), "n_pilot_plants": len(P), "scan_route_only_flag": base, "grid": grid,
           "steps": STEPS.tolist(), "step_costs": COSTS.tolist(), "oor_bits": OOR, "refine": "drift_refine.DEFAULTS"}
    CONFIG.write_text(json.dumps(cfg, indent=1))
    for e in grid[:8]:
        print(e["pen"], e["m"], e["stat"], e["with_scan"], e["score"], e["thr"], {k: v["flag"] for k, v in e["power"].items()})
    print("scan only", base)
    print("chosen", cfg["chosen"])
    return 0


# ------------------------------------------------------------------------------------------------ frozen configuration
def load_cfg():
    return json.loads(CONFIG.read_text())["chosen"]


def doc_stat(per_stream, cfg):
    """Document statistic: the largest candidate statistic over every distinct stream."""
    return max(cand_stat(v["cands"], cfg["m"], cfg["stat"], cfg["with_scan"]) for v in per_stream.values())


def all_stream_cands(S, cp, cfg):
    per = {}
    for s, Ws in S.items():
        if any(len(Ws) == len(S[x]) and np.array_equal(Ws, S[x]) for x in per):
            continue
        _, _, z_scan, g_scan, cands = stream_candidates(Ws, cp, (cfg["pen"],), m=cfg["m"])
        per[s] = {"z_scan": round(z_scan, 3), "g_scan": g_scan, "cands": cands[cfg["pen"]]}
    return per


# ------------------------------------------------------------------------------------------------ null (frozen family)
def cmd_null(args):
    from beale import drift_refine as DR
    cfg = load_cfg()
    T = DR.targets()
    docs, _ = M69.null_docs()
    mine = [(i, d) for i, d in enumerate(docs) if i % args.of == args.worker]
    f_out = OUT / f"null_w{args.worker}.jsonl"
    done = {(r["i"], r["target"]) for w in range(args.of) for r in jl_read(OUT / f"null_w{w}.jsonl")}
    log = open(OUT / f"run_null_w{args.worker}.log", "a")
    n, t0 = 0, time.time()
    for i, (src, doc, nw) in mine:
        if all((i, t) in done for t in TARGETS):
            continue
        if (OUT / "STOP").exists():
            log.write(f"{now()} STOP\n")
            return 3
        try:
            S = M69.doc_streams(src, doc)
        except Exception as ex:
            with open(f_out, "a") as f:
                f.write(json.dumps({"i": i, "target": "ERR", "source": src, "id": doc, "error": repr(ex)[:200]}) + "\n")
            continue
        for ti, t in enumerate(TARGETS):
            if (i, t) in done:
                continue
            c = np.random.default_rng([SEED, 2, i, ti]).permutation(T[t])
            per = all_stream_cands(S, DR.Cipher(c), cfg)
            row = {"i": i, "target": t, "source": src, "id": doc, "n_words": nw, "streams": per, "stat": doc_stat(per, cfg)}
            with open(f_out, "a") as f:
                f.write(json.dumps(row) + "\n")
        n += 1
        if n % 100 == 0:
            log.write(f"{now()} null worker {args.worker}: {n} docs, last i={i}, {time.time() - t0:.0f}s\n")
            log.flush()
    log.write(f"{now()} null worker {args.worker} done, {n} docs in {time.time() - t0:.0f}s\n")
    return 0


def null_rows(of=2):
    rows = {}
    for w in range(of):
        for r in jl_read(OUT / f"null_w{w}.jsonl"):
            if "streams" in r:
                rows[(r["i"], r["target"])] = r
    return rows


def cmd_thresholds(args):
    from beale import drift_refine as DR
    if THR_F.exists() and not args.force:
        sys.exit(f"{THR_F} exists; not overwritten")
    cfg = load_cfg()
    rows = null_rows()
    docs, _ = M69.null_docs()
    assert len({r["i"] for r in rows.values()}) == len(docs), "null incomplete"
    ndoc = json.loads((ROOT / "data/derived/longer_shortlist/frozen.json").read_text())["n_english_docs"]
    res = {"frozen_at": now(), "seed": SEED, "alpha": ALPHA, "q_tail": Q_TAIL, "config": cfg, "n_null_docs": len(docs), "targets": {}}
    for t in TARGETS:
        g = np.array([r["stat"] for (i, tt), r in rows.items() if tt == t])
        tm = DR.tail_model(g, Q_TAIL)
        th = float(DR.tail_threshold(tm, ndoc[t], ALPHA))
        res["targets"][t] = {"n_docs": int(len(g)), "family_size": ndoc[t], "tail": tm, "threshold": round(th, 3),
                             "null_exceed_at_threshold": int((g >= th).sum()), "stat_q99": round(float(np.quantile(g, .99)), 3),
                             "stat_max": round(float(g.max()), 3),
                             "mean_distinct_streams": round(float(np.mean([len(r["streams"]) for (i, tt), r in rows.items() if tt == t])), 3)}
    THR_F.write_text(json.dumps(res, indent=1))
    for t in TARGETS:
        print(t, {k: v for k, v in res["targets"][t].items() if k != "tail"})
    return 0


# ------------------------------------------------------------------------------------------------ planted (M8.57's trials)
def plant_trial(m, sk, rate, T, letters_of, n_pairs, thr, cfg):
    """M8.57's trial, draw for draw (as M8.69 and M8.73); the slip-tolerant candidates of the encoder's stream are credited."""
    from beale import drift_refine as DR
    t, ci, ti = m["target"], CORPORA.index(m["corpus"]), TARGETS.index(m["target"])
    si = [k for k, _ in SLIPS].index(sk)
    S = M69.doc_streams(m["corpus"], m["doc"])
    lab = m["conv"]
    base = [M57.SEED, ci, ti, m["hi"]]
    pl = make_plant(S, lab, t, rate, (base, base + [si, 1], base + [si, 2]), T, letters_of, n_pairs, m["plain"])
    if pl is None:
        return {"skipped": "no room for the key span"}
    W, cs, p0 = pl["W"], pl["cs"], pl["p0"]
    cp = DR.Cipher(cs)
    sc_all = M69.scan_streams(S, cs)
    lab_key = enc_stream_key(S, lab)
    zs = {s: v[3] for s, v in sc_all.items()}
    cand = max(zs, key=lambda k: zs[k])
    sc, mu, sd, z_enc, g_enc = sc_all[lab_key]
    lo, hi = max(0, p0 - WINDOW), min(len(sc) - 1, p0 + WINDOW)
    z_win = float((sc[lo:hi + 1].max() - mu) / (sd + 1e-12))
    r = {"n_stream": int(len(W)), "span": pl["span"], "n_events": pl["n_events"], "p0": p0, "z_enc_window": round(z_win, 3),
         "z_enc_global": round(z_enc, 3), "global_start_off": g_enc - p0, "cand_stream": cand, "lab_key": lab_key,
         "z_scan_doc": round(zs[cand], 3), "flag_scan": bool(z_win >= M57.Z_HIT)}
    sd_ = [M57.SEED, ci, ti, m["hi"], si]
    if r["flag_scan"]:
        r["a2_scan"] = M57._a2_scan(W, cs, sd_ + [0])
    _, _, _, _, cands = stream_candidates(W, cp, (cfg["pen"],), m=cfg["m"], sc_stats=(sc, mu, sd))
    cl = cands[cfg["pen"]]
    for c in cl:
        c["near"] = bool(abs(c["start"] - p0) <= WINDOW)
    r["cands"] = cl
    sel = cand_sel(cl, cfg["m"], cfg["with_scan"])
    r["flag_lat"] = bool(any(c["near"] and c[cfg["stat"]] >= thr["targets"][t]["threshold"] for c in sel))
    r["near_any"] = bool(any(c["near"] for c in sel))
    if r["flag_lat"]:
        r["a2_base"] = M69.a2_base(W, cs, sd_ + [1])
    return r


def cmd_plant(args):
    from beale import drift_refine as DR
    from beale.m850_power_to_claim import _a2_scan
    M57._a2_scan = _a2_scan
    cfg = load_cfg()
    fz57 = json.loads((M57.OUT / "frozen.json").read_text())
    thr = json.loads(THR_F.read_text())
    T = DR.targets()
    letters_of, n_pairs = _letters_loader()
    rates = {"0": 0.0, "0.03": 0.03, "doi": DR.DOI_SLIP_RATE}
    f_out = OUT / f"plant_w{args.worker}.jsonl"
    done = {(r["corpus"], r["target"], r["hi"], r["slip"]) for w in range(args.of) for r in jl_read(OUT / f"plant_w{w}.jsonl")}
    log = open(OUT / f"run_plant_w{args.worker}.log", "a")
    order = sorted(fz57["manifest"], key=lambda m: (m["hi"], CORPORA.index(m["corpus"]), m["target"]))
    mine = [m for i, m in enumerate(order) if i % args.of == args.worker]
    n, t0 = 0, time.time()
    for m in mine:
        for sk, _ in SLIPS:
            if (m["corpus"], m["target"], m["hi"], sk) in done:
                continue
            if (OUT / "STOP").exists():
                log.write(f"{now()} STOP\n")
                return 3
            t1 = time.time()
            try:
                r = plant_trial(m, sk, rates[sk], T, letters_of, n_pairs, thr, cfg)
            except Exception as ex:
                r = {"error": repr(ex)[:300]}
            row = {"corpus": m["corpus"], "target": m["target"], "hi": m["hi"], "slip": sk, "doc": m["doc"], "n_words": m["n_words"],
                   "plain": m["plain"], "conv": m["conv"], **r, "secs": round(time.time() - t1, 2)}
            with open(f_out, "a") as f:
                f.write(json.dumps(row) + "\n")
            n += 1
            if n % 100 == 0:
                log.write(f"{now()} plant worker {args.worker}: {n} trials, {time.time() - t0:.0f}s\n")
                log.flush()
            if args.limit and n >= args.limit:
                return 0
    log.write(f"{now()} plant worker {args.worker} done, {n} trials in {time.time() - t0:.0f}s\n")
    return 0


def plant_rows(of=2):
    d = {}
    for w in range(of):
        for r in jl_read(OUT / f"plant_w{w}.jsonl"):
            if "z_enc_window" in r:
                d[(r["corpus"], r["target"], r["hi"], r["slip"])] = r
    return list(d.values())


def outcome(r):
    f_scan, f_lat = bool(r["flag_scan"]), bool(r["flag_lat"])
    a2s = M57.a2_ok(r.get("a2_scan")) if f_scan else False
    a2l = M57.a2_ok(r.get("a2_base")) if f_lat else False
    return {"flag_scan": f_scan, "flag_lat": f_lat, "flagged": f_scan or f_lat, "claimed": bool((f_scan and a2s) or (f_lat and a2l))}


def power_cell(rows):
    o = [outcome(r) for r in rows]
    n = len(o)
    nf, nc = sum(x["flagged"] for x in o), sum(x["claimed"] for x in o)
    c = {"n": n, "flag": prop(nf, n), "claim": prop(nc, n), "a2_miss": prop(nf - nc, nf) if nf else prop(0, 0),
         "lattice_route": prop(sum(x["flag_lat"] for x in o), n), "scan_route": prop(sum(x["flag_scan"] for x in o), n),
         "candidate_near_truth": prop(sum(1 for r in rows if r["near_any"]), n)}
    c["band_claim"] = band(c["claim"]["p"]) if n else None
    c["band_claim_lower"] = band(c["claim"]["wilson"][0]) if n else None
    return c


def reproduction(rows):
    """Gate: the planted keys are M8.57's: p0, the encoder window's scan z, the document's best scan z, the scan flag and scan-route A2."""
    st = {(r["corpus"], r["target"], r["hi"], r["slip"]): r for r in jl_read(M57.TRIALS) if "flagged" in r}
    bad = {"missing": 0, "p0": 0, "z_enc_window": 0, "z_scan_doc": 0, "flag_scan": 0, "a2_scan": 0}
    cmp_n = {"rows": 0, "a2_scan": 0}
    for r in rows:
        s = st.get((r["corpus"], r["target"], r["hi"], r["slip"]))
        if s is None:
            bad["missing"] += 1
            continue
        cmp_n["rows"] += 1
        bad["p0"] += r["p0"] != s["p0"]
        bad["z_enc_window"] += abs(r["z_enc_window"] - s["z_enc_window"]) > 1e-3
        bad["z_scan_doc"] += abs(r["z_scan_doc"] - s["z_scan_doc"]) > 1e-3
        bad["flag_scan"] += r["flag_scan"] != s["flag_scan"]
        if "a2_scan" in r or "a2_scan" in s:
            cmp_n["a2_scan"] += 1
            bad["a2_scan"] += r.get("a2_scan") != s.get("a2_scan")
    return {"n_rows": len(rows), "n_stored": len(st), "mismatches": {k: int(v) for k, v in bad.items()}, "compared": cmp_n,
            "ok": bool(sum(bad.values()) == 0 and len(rows) == len(st))}


def cmd_freeze(args):
    if FROZEN.exists() and not args.force:
        sys.exit(f"{FROZEN} exists; not overwritten")
    thr = json.loads(THR_F.read_text())
    rows = plant_rows()
    assert len(rows) == 7200, len(rows)
    rep = reproduction(rows)
    tabs = {t: {sk: {"all": power_cell([r for r in rows if r["target"] == t and r["slip"] == sk]),
                     **{c: power_cell([r for r in rows if r["target"] == t and r["slip"] == sk and r["corpus"] == c]) for c in CORPORA}}
                for sk, _ in SLIPS} for t in TARGETS}
    p = tabs["B3"]["doi"]["all"]["claim"]["p"]
    fz = {"frozen_at": now(), "module": "beale/m874_slip_scan.py", "config": thr["config"],
          "gate_rule": f"reproduction of M8.57's stored rows with 0 mismatches, and claim power at Beale's slip rate (pooled, four corpora) for B3 above {GATE}",
          "claim_B3_doi": tabs["B3"]["doi"]["all"]["claim"], "reproduction": rep, "gate_met": bool(rep["ok"] and p > GATE),
          "thresholds": {t: thr["targets"][t]["threshold"] for t in TARGETS}, "power": tabs}
    FROZEN.write_text(json.dumps(fz, indent=1))
    print("repro", rep)
    print("B3 doi claim", p, "gate met", fz["gate_met"])
    for t in TARGETS:
        print(t, {sk: (tabs[t][sk]["all"]["flag"]["p"], tabs[t][sk]["all"]["claim"]["p"], tabs[t][sk]["all"]["candidate_near_truth"]["p"]) for sk, _ in SLIPS})
    return 0


# ------------------------------------------------------------------------------------------------ real pass (only if the gate is met)
def real_docs():
    """Every English-group document of the pass's ten sources (the K = all family), with its stored stream word counts."""
    out = []
    for src in M57.POOL:
        thr = json.loads((M57.PC / src / "thresholds.json").read_text()) if (M57.PC / src / "thresholds.json").exists() else {}
        kind = thr.get("kind", "tei")
        for r in jl_read(M57.PC / src / "results.jsonl"):
            if M57.doc_group(r) == "english":
                out.append({"source": src, "kind": kind, "id": r["id"], "n_words": r.get("n_words"), "n_words_hs": r.get("n_words_hs"),
                            "n_words_eol": r.get("n_words_eol")})
    return out


def real_streams(d):
    from beale import m867_longer_shortlist as M67
    from beale import period_corpora as PCm
    from beale.m6_keysearch import word_initials
    for raw in M67.members(d["source"], d["kind"], d["id"]):
        text = PCm.prepare(raw, d["kind"], "join", units=False)[0]
        h1 = word_initials(text)
        if d["n_words"] and len(h1) != d["n_words"]:
            continue
        S = {"h1": h1, "hs": word_initials(text, True)}
        if d["n_words_eol"]:
            S["eol"] = word_initials(PCm.prepare(raw, d["kind"], "split", units=False)[0], split_hyphens=True)
        return S
    raise RuntimeError("no member with the stored word count")


def cmd_real(args):
    from beale import drift_refine as DR
    fz = json.loads(FROZEN.read_text())          # frozen (and committed) before this runs
    if not fz["gate_met"]:
        sys.exit("the frozen gate is not met: no real pass")
    cfg = fz["config"]
    T = DR.targets()
    cps = {t: DR.Cipher(T[t]) for t in TARGETS}
    docs = real_docs()
    mine = [d for i, d in enumerate(docs) if i % args.of == args.worker]
    f_out = OUT / f"real_w{args.worker}.jsonl"
    done = {(r["source"], r["id"], r.get("n_words")) for w in range(args.of) for r in jl_read(OUT / f"real_w{w}.jsonl")}
    log = open(OUT / f"run_real_w{args.worker}.log", "a")
    n, t0 = 0, time.time()
    for d in mine:
        if (d["source"], d["id"], d["n_words"]) in done:
            continue
        if (OUT / "STOP").exists():
            return 3
        try:
            S = real_streams(d)
            row = {"source": d["source"], "id": d["id"], "n_words": d["n_words"], "targets": {}}
            for t in TARGETS:
                per = all_stream_cands(S, cps[t], cfg)
                row["targets"][t] = {"stat": doc_stat(per, cfg), "streams": per}
        except Exception as ex:
            row = {"source": d["source"], "id": d["id"], "n_words": d["n_words"], "error": repr(ex)[:300]}
        with open(f_out, "a") as f:
            f.write(json.dumps(row) + "\n")
        n += 1
        if n % 100 == 0:
            log.write(f"{now()} real worker {args.worker}: {n} docs, {time.time() - t0:.0f}s\n")
            log.flush()
    log.write(f"{now()} real worker {args.worker} done, {n} docs in {time.time() - t0:.0f}s\n")
    return 0


def cmd_report(args):
    fz = json.loads(FROZEN.read_text())
    thr = json.loads(THR_F.read_text())
    cfg = json.loads(CONFIG.read_text())
    res = {"written": now(), "module": "beale/m874_slip_scan.py", "config_chosen_at": cfg["chosen_at"], "thresholds_frozen_at": thr["frozen_at"],
           "frozen_at": fz["frozen_at"], "gate_met": fz["gate_met"], "pilot": cfg, "null": thr, "frozen": fz}
    if fz["gate_met"]:
        # Deviation (2026-12-08, after the real pass): a stream with a single full start has scan sd 0 and an undefined z; such
        # streams are dropped, as M8.69's report drops z_scan == 0.0 rows (5 documents had astronomically large values from them).
        cfg_ = fz["config"]
        rows = [r for w in range(args.of) for r in jl_read(OUT / f"real_w{w}.jsonl")]
        real = {}
        for t in TARGETS:
            T_ = fz["thresholds"][t]
            sc, n_drop, raw_big = [], 0, []
            for r in rows:
                if "targets" not in r:
                    continue
                per = r["targets"][t]["streams"]
                ok = {k: v for k, v in per.items() if v["z_scan"] != 0.0}
                n_drop += len(per) - len(ok)
                if r["targets"][t]["stat"] >= T_:
                    raw_big.append({"source": r["source"], "id": r["id"], "n_words": r["n_words"], "stat_undropped": r["targets"][t]["stat"],
                                    "degenerate_streams": sorted(set(per) - set(ok))})
                if ok:
                    sc.append((doc_stat(ok, cfg_), r))
            sc.sort(key=lambda x: -x[0])
            fl = [(g, r) for g, r in sc if g >= T_]
            real[t] = {"n_docs_scored": len(sc), "n_streams_dropped_degenerate": n_drop, "errors": sum(1 for r in rows if "error" in r),
                       "threshold": T_, "n_flagged": len(fl),
                       "flagged": [{"source": r["source"], "id": r["id"], "n_words": r["n_words"], "stat": g} for g, r in fl],
                       "undropped_crossings_from_degenerate_streams": raw_big,
                       "top5": [{"source": r["source"], "id": r["id"], "n_words": r["n_words"], "stat": g,
                                 "z_scan": {k: v["z_scan"] for k, v in r["targets"][t]["streams"].items()}} for g, r in sc[:5]],
                       "n_docs_below_3156_words": sum(1 for g, r in sc if r["n_words"] < 3156)}
        res["real"] = real
    (ROOT / "results/slip_scan.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res.get("real", {}), indent=1)[:3000])
    return 0


# ------------------------------------------------------------------------------------------------ main
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["tune", "choose", "null", "thresholds", "plant", "freeze", "real", "report"])
    ap.add_argument("--worker", type=int, default=0)
    ap.add_argument("--of", type=int, default=2)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)
    fn = globals().get("cmd_" + a.stage)
    if fn is None:
        sys.exit(f"stage {a.stage} not implemented yet")
    return fn(a)


if __name__ == "__main__":
    sys.exit(main() or 0)
