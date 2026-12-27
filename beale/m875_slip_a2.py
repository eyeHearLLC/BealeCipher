"""M8.75 (H293): a slip-tolerant held-out-halves check (a candidate variant of rule A2) for slipped B3- and B1-part-2-shaped
keys in the period corpora (the bottleneck M8.74, results/slip_scan.md, named: the frozen A2 fails 28% (B3) and 68% (B1 part 2)
of the lattice scan's flags at Beale's slip rate).

Check. For each direction of the half split (c[:h] fits, c[h:] is held out; then the reverse), as rule A2 requires:
  fit   on the fitting half only, over every start of the flagged stream: M8.74's lattice scan (PEN 16 bits, top 3 peaks more than
        12 starts apart, plus the fixed scan's best start), each candidate refined with drift_refine's local search from the traced
        lattice profile and from the best constant offset (DEFAULTS); "lat_slide" also refines the fixed scan's top 3 starts as the
        frozen A2 does. The candidate with the best penalized quadgram total gives the start s and a slip profile over the fitting
        half's occupied decades.
  test  the held-out half is decoded at s through the profile extended to its own decades:
          below  a decade the fitting half does not occupy takes the offset of the nearest fitted decade below it (the frozen A2's rule);
          near   ... of the nearest fitted decade (ties below);
          ext    bounded extension: where the two fitted decades around a gap disagree (the fitted profile implies a slip inside the
                 gap), the slip's position inside the gap is chosen to maximize the held-out quadgram total (coordinate ascent,
                 2 sweeps); nothing else is fitted on the held-out half.
  score the held-out decode's quadgram z against 400 shuffles of itself (scan_triage.zshuf). Statistic: the smaller z of the
        two directions. Pass: statistic >= the pass mark.
Pass mark (per target and variant): the smallest value on a 0.25 grid from 3.0 at which the shuffled-key null (M8.74's 9,038
null documents and shuffles, the stream that carries the document's statistic) passes no more documents than the frozen A2
(blind_challenge.a2_refined, both halves >= 3.0) passes on the same documents.

    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m875_slip_a2.py null  --worker 0 --of 2          # shuffled-key null
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m875_slip_a2.py pilot --worker 0 --of 2          # own seeds and hosts, slips 0.03 / 0.09
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m875_slip_a2.py plant --slips 0.03 --worker 0 --of 2
    .venv/bin/python -I beale/m875_slip_a2.py choose                       # pass marks, the variant -> frozen.json (COMMIT before the next step)
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m875_slip_a2.py plant --slips 0,doi --worker 0 --of 2
    .venv/bin/python -I beale/m875_slip_a2.py power                        # reproduction gate, claim power, the gate -> power.json
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m875_slip_a2.py real     # only if the gate is met: M8.74's top real candidates
    .venv/bin/python -I beale/m875_slip_a2.py report                       # -> results/slip_a2.json

Imports (never edits) beale.m874_slip_scan, beale.m869_start_rule, beale.m857_period_planted, beale.drift_refine,
beale.blind_challenge, beale.scan_triage, beale.m6_keysearch. Writes only data/derived/slip_a2/ and results/slip_a2.json.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from beale import m857_period_planted as M57  # noqa: E402
from beale import m869_start_rule as M69  # noqa: E402
from beale import m874_slip_scan as M74  # noqa: E402

OUT = Path(os.environ.get("M875_OUT", ROOT / "data/derived/slip_a2"))
FROZEN, POWER, REAL = OUT / "frozen.json", OUT / "power.json", OUT / "real.json"
CORPORA, TARGETS, SLIPS, WINDOW = M57.CORPORA, M57.TARGETS, M57.SLIPS, M57.WINDOW
A2_SEED = 2026120876          # this module's shuffles for z_heldout
PILOT_SEED = 2026120875       # pilot hosts, plants and draws (apart from M8.57's 2026120701 and M8.74's pilot 2026120805)
NULL_SEED = M74.SEED          # M8.74's null shuffles, reused draw for draw
LAT_PEN, LAT_M = 16.0, 3      # M8.74's frozen lattice configuration
FITS = ("lat", "lat_slide")
DECODES = ("below", "near", "ext")
VARIANTS = tuple(f"{f}|{d}" for f in FITS for d in DECODES)   # tie order: simpler first
MARK_GRID = [round(3.0 + 0.25 * i, 2) for i in range(0, 41)]
PILOT_RATES = (("0.03", 0.03), ("0.09", 0.09))                  # Beale's rate (0.0617) is not used before the freeze
N_PILOT = 100                 # plants per target x pilot rate
GATE = 0.70
jl_read, prop, band, now = M57.jl_read, M57.prop, M57.band, M69.now


# ------------------------------------------------------------------------------------------------ the check
def _q_sum(d):
    from beale.m6_keysearch import P4
    if len(d) < 4:
        return -1e9
    return float(P4[((d[:-3] * 26 + d[1:-2]) * 26 + d[2:-1]) * 26 + d[3:]].sum())


def _refine(W, cpf, t0, init_prof, p, R):
    """drift_refine.refine_core from start t0 (init_prof None = the best constant offset, as refine_batch). -> (penalized total, cost, profile)."""
    from beale import drift_refine as DR
    from beale.m6_keysearch import P4
    prof = np.ascontiguousarray(init_prof, np.int64).copy() if init_prof is not None else np.full(cpf.nbk, -10 ** 9, np.int64)
    tot, cost, _, _, _, _ = DR.refine_core(W, cpf.c, int(t0), P4, DR.FLOOR, cpf.bpos, cpf.bptr, cpf.bidx, cpf.nbk, int(p["window"]),
                                           int(R), float(p["pen"]), DR.MOVE_STEPS, int(p["max_seg"]), int(p["max_iter"]), prof)
    return float(tot - p["pen"] * cost), int(cost), prof


def fit_half(W, f):
    """Fit start and slip profile on one half (f) over every start of W. -> {fit name: (pen_total, s, profile, cost, how)}."""
    from beale import drift_refine as DR
    from beale.m6_keysearch import LLR
    cpf = DR.Cipher(f)
    p = dict(DR.DEFAULTS)
    R = p["window"] + p["slack"]
    sc, _, _ = DR.text_stats(W, f)
    g_scan = int(np.argmax(sc))
    llr = np.ascontiguousarray(LLR, np.float64)
    V = M74.lattice_v0(W, cpf.c, cpf.bptr, cpf.bidx, cpf.nbk, llr, M74.OOR, LAT_PEN, M74.STEPS, M74.COSTS)
    nst = len(W) - cpf.maxc + 1
    lat = []
    starts = (M69.top_peaks(V[:nst], LAT_M) if nst > 0 else []) + [g_scan]
    for k, t0 in enumerate(starts):
        _, prof_lat = M74.trace_anchored(W, cpf.c, cpf.bptr, cpf.bidx, cpf.nbk, llr, M74.OOR, LAT_PEN, M74.STEPS, M74.COSTS, int(t0), int(R))
        for init in ("lattice", "const"):
            pt, cost, prof = _refine(W, cpf, t0, prof_lat if init == "lattice" else None, p, R)
            lat.append((pt, int(t0), prof, cost, f"{'scan' if k == len(starts) - 1 else 'peak'}:{init}"))
    kk = min(3, len(sc))
    sl = [int(x) for x in np.argpartition(sc, len(sc) - kk)[len(sc) - kk:]]
    slide = []
    for t0 in sl:
        pt, cost, prof = _refine(W, cpf, t0, None, p, R)
        slide.append((pt, t0, prof, cost, "slide:const"))
    best = lambda xs: max(xs, key=lambda x: x[0])  # noqa: E731
    return cpf, {"lat": best(lat), "lat_slide": best(lat + slide)}


def test_offsets(cpf, prof, test, rule, W=None, s=None):
    """Offsets of the held-out numbers through the fitted profile extended to their decades."""
    F = cpf.ublocks
    nb = cpf.nbk
    tb = (np.asarray(test) - 1) // cpf.block
    jb = np.searchsorted(F, tb, side="right") - 1                # fitted decade at or below (-1: none)
    inF = (jb >= 0) & (F[np.clip(jb, 0, nb - 1)] == tb)
    below = prof[np.clip(jb, 0, nb - 1)]
    if rule == "below":
        return below
    ja = np.clip(jb + 1, 0, nb - 1)
    above = prof[ja]
    has_above = (jb + 1) <= nb - 1
    if rule == "near":
        db = np.where(jb >= 0, tb - F[np.clip(jb, 0, nb - 1)], 10 ** 9)
        da = np.where(has_above, F[ja] - tb, 10 ** 9)
        off = np.where(da < db, above, below)
        return np.where(inF, below, off)
    # ext: interior gaps whose two fitted neighbors disagree; choose the slip's position inside the gap
    off = below.copy()
    gap = (~inF) & (jb >= 0) & has_above & (below != above)
    gaps = {}
    for i in np.nonzero(gap)[0]:
        gaps.setdefault(int(jb[i]), set()).add(int(tb[i]))
    gaps = {g: sorted(v) for g, v in gaps.items()}

    def decode(o):
        idx = s + test - 1 + o
        d = W[idx[(idx >= 0) & (idx < len(W))]]
        return d[(d >= 0) & (d < 26)]
    cut = {g: len(v) for g, v in gaps.items()}               # start: every gap decade takes the offset below (= "below")

    def apply(cut_):
        o = below.copy()
        for g, ds in gaps.items():
            hi_set = set(ds[cut_[g]:])
            if hi_set:
                m = gap & (jb == g) & np.isin(tb, list(hi_set))
                o[m] = above[m]
        return o
    cur = _q_sum(decode(apply(cut)))
    for _ in range(2):
        changed = False
        for g, ds in gaps.items():
            for k in range(len(ds) + 1):
                if k == cut[g]:
                    continue
                trial = dict(cut)
                trial[g] = k
                v = _q_sum(decode(apply(trial)))
                if v > cur + 1e-9:
                    cur, cut, changed = v, trial, True
        if not changed:
            break
    return apply(cut) if gaps else off


def check(W, c, seed, near_p0=None):
    """Every variant on both directions. -> {variant: [ {start_fit, p0_fit, slips, z_heldout, n_dec}, ... ] }."""
    from beale.scan_triage import zshuf
    W = np.ascontiguousarray(W, np.int64)
    c = np.asarray(c, np.int64)
    h = len(c) // 2
    res = {v: [] for v in VARIANTS}
    for d, (f, test) in enumerate(((c[:h], c[h:]), (c[h:], c[:h]))):
        cpf, fits = fit_half(W, f)
        for fi, fn in enumerate(FITS):
            pt, s, prof, cost, how = fits[fn]
            for di, dn in enumerate(DECODES):
                off = test_offsets(cpf, prof, test, dn, W, s)
                idx = s + test - 1 + off
                dec = W[idx[(idx >= 0) & (idx < len(W))]]
                dec = dec[(dec >= 0) & (dec < 26)]
                z = float(zshuf(dec, np.random.default_rng(list(seed) + [d, fi, di]))) if len(dec) > 8 else float("nan")
                x = {"start_fit": s + 1, "p0_fit": int(s + prof[0]), "slips": cost, "how": how,
                     "z_heldout": round(z, 3) if np.isfinite(z) else None, "n_dec": int(len(dec))}
                if near_p0 is not None:
                    x["near"] = bool(abs(s + prof[0] - near_p0) <= WINDOW)
                res[f"{fn}|{dn}"].append(x)
    return res


def stat_min(halves):
    if not halves or any(x["z_heldout"] is None for x in halves):
        return None
    return min(x["z_heldout"] for x in halves)


def passes(halves, mark):
    m = stat_min(halves)
    return bool(m is not None and m >= mark)


# ------------------------------------------------------------------------------------------------ null (M8.74's shuffled-key null)
def null_stream(row74):
    """The stream that carries M8.74's document statistic (where a flag would be)."""
    cfg = M74.load_cfg()
    return max(row74["streams"], key=lambda s: M74.cand_stat(row74["streams"][s]["cands"], cfg["m"], cfg["stat"], cfg["with_scan"]))


def cmd_null(args):
    from beale import drift_refine as DR
    from beale.blind_challenge import a2_refined
    OUT.mkdir(parents=True, exist_ok=True)
    T = DR.targets()
    docs, _ = M69.null_docs()
    r74 = M74.null_rows()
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
        S = M69.doc_streams(src, doc)
        for ti, t in enumerate(TARGETS):
            if (i, t) in done:
                continue
            c = np.random.default_rng([NULL_SEED, 2, i, ti]).permutation(T[t])
            st = null_stream(r74[(i, t)])
            W = np.ascontiguousarray(S[st], np.int64)
            row = {"i": i, "target": t, "source": src, "id": doc, "stream": st, "stat74": r74[(i, t)]["stat"],
                   "frozen": a2_refined(W, c, seed=[A2_SEED, 1, i, ti]), "var": check(W, c, [A2_SEED, 2, i, ti])}
            with open(f_out, "a") as f:
                f.write(json.dumps(row) + "\n")
        n += 1
        if n % 100 == 0:
            log.write(f"{now()} null worker {args.worker}: {n} docs, last i={i}, {time.time() - t0:.0f}s\n")
            log.flush()
    log.write(f"{now()} null worker {args.worker} done, {n} docs in {time.time() - t0:.0f}s\n")
    return 0


def null_rows(of=2):
    d = {}
    for w in range(of):
        for r in jl_read(OUT / f"null_w{w}.jsonl"):
            d[(r["i"], r["target"])] = r
    return d


# ------------------------------------------------------------------------------------------------ pilot (own seeds and hosts)
def pilot_manifest():
    docs, _ = M69.null_docs()
    rng = np.random.default_rng([PILOT_SEED, 1])
    plants = []
    for t in TARGETS:
        for rk, _ in PILOT_RATES:
            for k, h in enumerate(rng.choice(len(docs), size=N_PILOT, replace=False)):
                plants.append({"target": t, "slip": rk, "k": k, "doc_i": int(h), "plain": ["prose", "names"][k % 2],
                               "conv_draw": int(rng.integers(0, 3))})
    return docs, plants


def flag_encoder(W, cs, p0, t, thr, cfg):
    """M8.74's frozen flag on the encoder's stream: scan route (window z >= 7) or lattice route (a candidate near the truth >= threshold)."""
    from beale import drift_refine as DR
    cp = DR.Cipher(cs)
    sc, mu, sd = DR.text_stats(W, cs)
    lo, hi = max(0, p0 - WINDOW), min(len(sc) - 1, p0 + WINDOW)
    z_win = float((sc[lo:hi + 1].max() - mu) / (sd + 1e-12))
    _, _, _, _, cands = M74.stream_candidates(W, cp, (cfg["pen"],), m=cfg["m"], sc_stats=(sc, mu, sd))
    sel = M74.cand_sel(cands[cfg["pen"]], cfg["m"], cfg["with_scan"])
    near = [c for c in sel if abs(c["start"] - p0) <= WINDOW]
    return {"z_win": round(z_win, 3), "flag_scan": bool(z_win >= M57.Z_HIT),
            "flag_lat": bool(any(c[cfg["stat"]] >= thr[t] for c in near)), "near_any": bool(near)}


def cmd_pilot(args):
    from beale import drift_refine as DR
    from beale.m850_power_to_claim import _a2_scan
    OUT.mkdir(parents=True, exist_ok=True)
    T = DR.targets()
    cfg = M74.load_cfg()
    thr = {t: v["threshold"] for t, v in json.loads(M74.THR_F.read_text())["targets"].items()}
    docs, plants = pilot_manifest()
    letters_of, n_pairs = M74._letters_loader()
    rates = dict(PILOT_RATES)
    f_out = OUT / f"pilot_w{args.worker}.jsonl"
    done = {r["key"] for w in range(args.of) for r in jl_read(OUT / f"pilot_w{w}.jsonl")}
    log = open(OUT / f"run_pilot_w{args.worker}.log", "a")
    mine = [p for k, p in enumerate(plants) if k % args.of == args.worker]
    n, t0 = 0, time.time()
    for j in mine:
        key = f"{j['target']}|{j['slip']}|{j['k']}"
        if key in done:
            continue
        if (OUT / "STOP").exists():
            return 3
        t1 = time.time()
        src, doc, nw = docs[j["doc_i"]]
        S = M69.doc_streams(src, doc)
        labs = list(S)
        lab = labs[j["conv_draw"] % len(labs)]
        ti, ri = TARGETS.index(j["target"]), [r for r, _ in PILOT_RATES].index(j["slip"])
        sd_ = [PILOT_SEED, 2, ti, ri, j["k"]]
        pl = M74.make_plant(S, lab, j["target"], rates[j["slip"]], (sd_ + [0], sd_ + [1], sd_ + [2]), T, letters_of, n_pairs, j["plain"])
        if pl is None:
            row = {"key": key, "skipped": True}
        else:
            W, cs, p0 = pl["W"], pl["cs"], pl["p0"]
            fl = flag_encoder(W, cs, p0, j["target"], thr, cfg)
            row = {"key": key, "target": j["target"], "slip": j["slip"], "src": src, "doc": doc, "conv": lab, "p0": p0,
                   "n_events": pl["n_events"], **fl,
                   "a2_scan": _a2_scan(W, cs, sd_ + [3]) if fl["flag_scan"] else None,
                   "a2_base": M69.a2_base(W, cs, sd_ + [4]) if fl["flag_lat"] else None,
                   "var": check(W, cs, sd_ + [5], near_p0=p0)}
        row["secs"] = round(time.time() - t1, 2)
        with open(f_out, "a") as f:
            f.write(json.dumps(row) + "\n")
        n += 1
        if n % 20 == 0:
            log.write(f"{now()} pilot worker {args.worker}: {n} plants, {time.time() - t0:.0f}s\n")
            log.flush()
    log.write(f"{now()} pilot worker {args.worker} done, {n} plants in {time.time() - t0:.0f}s\n")
    return 0


def pilot_rows(of=2):
    d = {}
    for w in range(of):
        for r in jl_read(OUT / f"pilot_w{w}.jsonl"):
            if "var" in r:
                d[r["key"]] = r
    return list(d.values())


# ------------------------------------------------------------------------------------------------ M8.57's planted trials (via M8.74)
def cmd_plant(args):
    from beale import drift_refine as DR
    from beale.m850_power_to_claim import _a2_scan
    M57._a2_scan = _a2_scan
    slips = args.slips.split(",")
    assert all(s in dict(SLIPS) for s in slips), slips
    if "doi" in slips or "0" in slips:
        assert FROZEN.exists(), "Beale's-rate and slip-0 plants are scored only after the freeze"
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = M74.load_cfg()
    fz57 = json.loads((M57.OUT / "frozen.json").read_text())
    thr = json.loads(M74.THR_F.read_text())
    T = DR.targets()
    letters_of, n_pairs = M74._letters_loader()
    rates = {"0": 0.0, "0.03": 0.03, "doi": DR.DOI_SLIP_RATE}
    f_out = OUT / f"plant_w{args.worker}.jsonl"
    done = {(r["corpus"], r["target"], r["hi"], r["slip"]) for w in range(args.of) for r in jl_read(OUT / f"plant_w{w}.jsonl")}
    log = open(OUT / f"run_plant_w{args.worker}.log", "a")
    order = sorted(fz57["manifest"], key=lambda m: (m["hi"], CORPORA.index(m["corpus"]), m["target"]))
    mine = [m for i, m in enumerate(order) if i % args.of == args.worker]
    n, t0 = 0, time.time()
    for m in mine:
        for sk in slips:
            if (m["corpus"], m["target"], m["hi"], sk) in done:
                continue
            if (OUT / "STOP").exists():
                log.write(f"{now()} STOP\n")
                return 3
            t1 = time.time()
            try:
                r = M74.plant_trial(m, sk, rates[sk], T, letters_of, n_pairs, thr, cfg)
                if "p0" in r:
                    # the same plant again (make_plant is deterministic in its seeds) for the check on the encoder's stream
                    t, ci, ti = m["target"], CORPORA.index(m["corpus"]), TARGETS.index(m["target"])
                    si = [k for k, _ in SLIPS].index(sk)
                    S = M69.doc_streams(m["corpus"], m["doc"])
                    base = [M57.SEED, ci, ti, m["hi"]]
                    pl = M74.make_plant(S, m["conv"], t, rates[sk], (base, base + [si, 1], base + [si, 2]), T, letters_of, n_pairs, m["plain"])
                    assert pl["p0"] == r["p0"]
                    r["var"] = check(pl["W"], pl["cs"], [A2_SEED, 3, ci, ti, m["hi"], si], near_p0=pl["p0"])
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
    log.write(f"{now()} plant worker {args.worker} done ({args.slips}), {n} trials in {time.time() - t0:.0f}s\n")
    return 0


def plant_rows(of=2, slips=None):
    d = {}
    for w in range(of):
        for r in jl_read(OUT / f"plant_w{w}.jsonl"):
            if "z_enc_window" in r and (slips is None or r["slip"] in slips):
                d[(r["corpus"], r["target"], r["hi"], r["slip"])] = r
    return list(d.values())


REPRO_KEYS = ("p0", "z_enc_window", "z_scan_doc", "flag_scan", "flag_lat", "near_any", "a2_scan", "a2_base")


def reproduction(rows):
    """Gate: M8.74's stored rows (flags, starts, scan z, both stored A2 results, the candidates' starts and statistics) reproduce."""
    st = {(r["corpus"], r["target"], r["hi"], r["slip"]): r for r in M74.plant_rows()}
    bad = {k: 0 for k in ("missing",) + REPRO_KEYS + ("cands",)}
    for r in rows:
        s = st.get((r["corpus"], r["target"], r["hi"], r["slip"]))
        if s is None:
            bad["missing"] += 1
            continue
        for k in REPRO_KEYS:
            a, b = r.get(k), s.get(k)
            if isinstance(a, float) and isinstance(b, float):
                bad[k] += abs(a - b) > 1e-3
            else:
                bad[k] += a != b
        ca = [(c["start"], c["z_ref"]) for c in r["cands"]]
        cb = [(c["start"], c["z_ref"]) for c in s["cands"]]
        bad["cands"] += ca != cb
    return {"n_rows": len(rows), "mismatches": {k: int(v) for k, v in bad.items()}, "ok": bool(sum(bad.values()) == 0)}


# ------------------------------------------------------------------------------------------------ power and the choice
def flagged(r):
    return bool(r["flag_scan"] or r["flag_lat"])


def frozen_claim(r):
    """M8.74's claim: flagged and the frozen A2 passes by that route."""
    return bool((r["flag_scan"] and M57.a2_ok(r.get("a2_scan"))) or (r["flag_lat"] and M57.a2_ok(r.get("a2_base"))))


def cell(rows, v, mark):
    n = len(rows)
    fl = [flagged(r) for r in rows]
    cl = [f and passes(r["var"][v], mark) for f, r in zip(fl, rows)]
    fz = [frozen_claim(r) for r in rows]
    un = [a or b for a, b in zip(cl, fz)]
    nf = sum(fl)
    c = {"n": n, "flag": prop(nf, n), "claim": prop(sum(cl), n), "check_miss": prop(nf - sum(cl), nf) if nf else prop(0, 0),
         "claim_frozen_a2": prop(sum(fz), n), "claim_either": prop(sum(un), n),
         "fit_near_truth_both_halves": prop(sum(1 for r in rows if all(x.get("near") for x in r["var"][v])), n)}
    c["band_claim"] = band(c["claim"]["p"]) if n else None
    c["band_claim_lower"] = band(c["claim"]["wilson"][0]) if n else None
    return c


def null_marks(N):
    """Per target and variant: the frozen A2's null pass count, and the smallest grid mark whose null pass count is no higher."""
    out = {}
    for t in TARGETS:
        R = [r for (i, tt), r in N.items() if tt == t]
        f_pass = sum(M57.a2_ok(r["frozen"]) for r in R)
        e = {"n_null_docs": len(R), "frozen_a2_null_pass": int(f_pass), "variants": {}}
        for v in VARIANTS:
            mins = np.array([stat_min(r["var"][v]) if stat_min(r["var"][v]) is not None else -99.0 for r in R])
            mark = next(m for m in MARK_GRID if int((mins >= m).sum()) <= f_pass)
            either = sum(1 for r, x in zip(R, mins) if x >= mark or M57.a2_ok(r["frozen"]))
            e["variants"][v] = {"mark": mark, "null_pass_at_mark": int((mins >= mark).sum()), "null_pass_at_3.0": int((mins >= 3.0).sum()),
                                "null_max": round(float(mins.max()), 3),
                                "null_q": {str(q): round(float(np.quantile(mins, q)), 3) for q in (0.5, 0.9, 0.99, 0.999)},
                                "null_pass_either_with_frozen": int(either)}
        out[t] = e
    return out


def cmd_choose(args):
    """Choose the variant from planted trials only at slip 0.03 (M8.57's, pooled over the four corpora) and the pilot (own seeds and
    hosts, slips 0.03 and 0.09): the mean, over the six cells (two targets x M8.57 0.03, pilot 0.03, pilot 0.09), of claim power
    (flagged by M8.74's frozen rule and the variant passes at its null pass mark). Ties: the order of VARIANTS (simpler first)."""
    if FROZEN.exists() and not args.force:
        sys.exit(f"{FROZEN} exists; not overwritten")
    N = null_rows()
    docs, _ = M69.null_docs()
    assert len(N) == len(docs) * len(TARGETS), ("null incomplete", len(N))
    P = pilot_rows()
    assert len(P) >= 0.95 * len(TARGETS) * len(PILOT_RATES) * N_PILOT, ("pilot incomplete", len(P))
    R = plant_rows(slips=("0.03",))
    assert len(R) == 2400, ("plant 0.03 incomplete", len(R))
    rep = reproduction(R)
    marks = null_marks(N)
    table = []
    for v in VARIANTS:
        e = {"variant": v, "marks": {t: marks[t]["variants"][v]["mark"] for t in TARGETS}, "cells": {}}
        for t in TARGETS:
            mk = e["marks"][t]
            e["cells"][f"{t}|m857_0.03"] = cell([r for r in R if r["target"] == t], v, mk)
            for rk, _ in PILOT_RATES:
                e["cells"][f"{t}|pilot_{rk}"] = cell([r for r in P if r["target"] == t and r["slip"] == rk], v, mk)
        e["score"] = round(float(np.mean([c["claim"]["p"] for c in e["cells"].values()])), 4)
        table.append(e)
    ranked = sorted(table, key=lambda e: (-e["score"], VARIANTS.index(e["variant"])))
    ch = ranked[0]
    fz = {"frozen_at": now(), "module": "beale/m875_slip_a2.py", "rule": cmd_choose.__doc__.strip(),
          "mark_rule": "per target and variant, the smallest value on a 0.25 grid from 3.0 at which the shuffled-key null passes no more "
                       "documents than the frozen A2 (both halves >= 3.0) passes on the same documents",
          "gate_rule": f"reproduction of M8.74's stored plant rows with 0 mismatches, and claim power (flagged by M8.74's frozen rule and the "
                       f"chosen check passes at its frozen mark) for B3 at Beale's slip rate, pooled over the four corpora, above {GATE}",
          "bands": "closed >= 0.80, evidence against 0.50-0.80, too weak to decide < 0.50 (point estimate; lowest cell for a mixed row)",
          "chosen": ch["variant"], "marks": ch["marks"], "null": marks, "reproduction_0.03": rep,
          "n_pilot": len(P), "n_null_rows": len(N), "table": ranked, "seeds": {"a2": A2_SEED, "pilot": PILOT_SEED, "null_shuffles": NULL_SEED}}
    FROZEN.write_text(json.dumps(fz, indent=1))
    print("repro 0.03", rep)
    for t in TARGETS:
        print(t, "frozen A2 null pass", marks[t]["frozen_a2_null_pass"], {v: (x["mark"], x["null_max"]) for v, x in marks[t]["variants"].items()})
    for e in ranked:
        print(e["variant"], e["score"], e["marks"], {k: (c["claim"]["p"], c["claim_frozen_a2"]["p"]) for k, c in e["cells"].items()})
    print("chosen", ch["variant"], ch["marks"])
    return 0


def cmd_power(args):
    if POWER.exists() and not args.force:
        sys.exit(f"{POWER} exists; not overwritten")
    fz = json.loads(FROZEN.read_text())
    v, marks = fz["chosen"], fz["marks"]
    rows = plant_rows()
    assert len(rows) == 7200, len(rows)
    rep = reproduction(rows)
    tabs = {t: {sk: {"all": cell([r for r in rows if r["target"] == t and r["slip"] == sk], v, marks[t]),
                     **{c: cell([r for r in rows if r["target"] == t and r["slip"] == sk and r["corpus"] == c], v, marks[t]) for c in CORPORA}}
                for sk, _ in SLIPS} for t in TARGETS}
    others = {w: {t: {sk: cell([r for r in rows if r["target"] == t and r["slip"] == sk], w, fz["null"][t]["variants"][w]["mark"])["claim"]["p"]
                      for sk, _ in SLIPS} for t in TARGETS} for w in VARIANTS}
    p = tabs["B3"]["doi"]["all"]["claim"]["p"]
    # where the chosen check fails a flagged plant: was the fitted start near the truth on both halves?
    diag = {}
    for t in TARGETS:
        for sk, _ in SLIPS:
            F = [r for r in rows if r["target"] == t and r["slip"] == sk and flagged(r)]
            fail = [r for r in F if not passes(r["var"][v], marks[t])]
            diag[f"{t}|{sk}"] = {"flagged": len(F), "check_fails": len(fail),
                                 "fails_with_fit_near_truth_both": sum(1 for r in fail if all(x.get("near") for x in r["var"][v])),
                                 "fails_with_fit_far_one_or_both": sum(1 for r in fail if not all(x.get("near") for x in r["var"][v]))}
    res = {"frozen_at": now(), "chosen": v, "marks": marks, "reproduction": rep, "claim_B3_doi": tabs["B3"]["doi"]["all"]["claim"],
           "gate_met": bool(rep["ok"] and p > GATE), "power": tabs, "other_variants_claim_descriptive": others, "failure_diagnostic": diag}
    POWER.write_text(json.dumps(res, indent=1))
    print("repro", rep)
    print("B3 doi claim", p, "gate met", res["gate_met"])
    for t in TARGETS:
        print(t, {sk: (tabs[t][sk]["all"]["flag"]["p"], tabs[t][sk]["all"]["claim"]["p"], tabs[t][sk]["all"]["claim_frozen_a2"]["p"],
                       tabs[t][sk]["all"]["claim_either"]["p"]) for sk, _ in SLIPS})
    print(json.dumps(diag))
    return 0


# ------------------------------------------------------------------------------------------------ real (only if the gate is met)
def cmd_real(args):
    from beale import drift_refine as DR
    from beale.blind_challenge import a2_refined
    pw = json.loads(POWER.read_text())
    if not pw["gate_met"]:
        sys.exit("the frozen gate is not met: no real step")
    fz = json.loads(FROZEN.read_text())
    v, marks = fz["chosen"], fz["marks"]
    T = DR.targets()
    r74 = json.loads((ROOT / "results/slip_scan.json").read_text())["real"]
    docs = {(d["source"], d["id"]): d for d in M74.real_docs()}
    cfg = M74.load_cfg()
    out = {"run_at": now(), "chosen": v, "marks": marks, "targets": {}}
    for ti, t in enumerate(TARGETS):
        rows = []
        for k, x in enumerate(r74[t]["top5"]):
            d = docs[(x["source"], x["id"])]
            S = M74.real_streams(d)
            per = M74.all_stream_cands(S, DR.Cipher(T[t]), cfg)
            ok = {s: q for s, q in per.items() if q["z_scan"] != 0.0}
            st = max(ok, key=lambda s: M74.cand_stat(ok[s]["cands"], cfg["m"], cfg["stat"], cfg["with_scan"]))
            W = np.ascontiguousarray(S[st], np.int64)
            res = check(W, T[t], [A2_SEED, 4, ti, k])
            rows.append({"source": x["source"], "id": x["id"], "stat74": x["stat"], "threshold74": r74[t]["threshold"], "stream": st,
                         "stat74_recomputed": M74.cand_stat(ok[st]["cands"], cfg["m"], cfg["stat"], cfg["with_scan"]),
                         "check": res[v], "check_min_z": stat_min(res[v]), "check_pass": passes(res[v], marks[t]),
                         "frozen_a2": a2_refined(W, T[t], seed=[A2_SEED, 5, ti, k])})
        out["targets"][t] = rows
        for r in rows:
            print(t, r["source"], r["id"], r["stat74"], r["stat74_recomputed"], r["stream"], r["check_min_z"], r["check_pass"],
                  [x["z_heldout"] for x in r["frozen_a2"]])
    REAL.write_text(json.dumps(out, indent=1))
    return 0


def cmd_report(args):
    fz = json.loads(FROZEN.read_text())
    res = {"written": now(), "module": "beale/m875_slip_a2.py", "frozen": {k: v for k, v in fz.items() if k != "table"},
           "choice_table": [{"variant": e["variant"], "score": e["score"], "marks": e["marks"],
                             "claim": {k: c["claim"] for k, c in e["cells"].items()},
                             "claim_frozen_a2": {k: c["claim_frozen_a2"]["p"] for k, c in e["cells"].items()}} for e in fz["table"]]}
    if POWER.exists():
        res["power"] = json.loads(POWER.read_text())
    if REAL.exists():
        res["real"] = json.loads(REAL.read_text())
    (ROOT / "results/slip_a2.json").write_text(json.dumps(res, indent=1))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["null", "pilot", "plant", "choose", "power", "real", "report"])
    ap.add_argument("--worker", type=int, default=0)
    ap.add_argument("--of", type=int, default=2)
    ap.add_argument("--slips", default="0.03")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    return globals()["cmd_" + a.stage](a)


if __name__ == "__main__":
    sys.exit(main() or 0)
