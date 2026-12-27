"""M8.69 (H287): a start rule that refines several top starts per document, and an A2 that refits slips per half,
for slipped B3- and B1-part-2-shaped keys in the period corpora (follow-up to M8.67, results/longer_shortlist.md).

M8.67 found the claim ceiling for slipped keys: refinement starts from the scan's best start, which for a slipped key is
usually not the true start, and rule A2 fits a constant start per half. This module tests two repairs, planted and nulled:

  start rule  m = 1, 3, 10: refine the top m scan peaks of the document's best stream (peaks more than 12 starts apart);
              the document statistic is the largest refinement gain among them.
  shortlist   K = 3,000 (the M8.67 cutoff z) or K = all English documents.
  A2          "base" = the frozen rule (beale.blind_challenge.a2_refined: start and slip profile fitted on one half, the other
              half decoded); "refit" = the start is fitted on one half as in base, and the other half's slips are refit
              with drift_refine from that start (slip-tolerant A2; its z_heldout threshold is set from the null, per target).

    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m869_start_rule.py null --worker 0 --of 2     # shuffled-cipher null, resumable
    .venv/bin/python -I beale/m869_start_rule.py thresholds                                    # gain thresholds and the refit-A2 cutoff -> thresholds.json
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m869_start_rule.py plant --worker 0 --of 2    # planted controls (M8.57's hosts), resumable
    .venv/bin/python -I beale/m869_start_rule.py freeze                                        # power, the gate, the chosen rule -> frozen.json
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m869_start_rule.py real --worker 0 --of 2     # only if the gate is met
    .venv/bin/python -I beale/m869_start_rule.py report

Imports (never edits) beale.m857_period_planted, beale.m867_longer_shortlist, beale.drift_refine, beale.blind_challenge,
beale.scan_triage. Writes only data/derived/start_rule/ and results/start_rule.{md,json}. Metal/GPU is not used: the numba refinement
costs about 5 ms per start, and beale/gpu_refine.py ports the OCR-tolerant matcher, not drift_refine.
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from beale import m857_period_planted as M57  # noqa: E402

OUT = Path(os.environ.get("M869_OUT", ROOT / "data/derived/start_rule"))
THR_F = OUT / "thresholds.json"
FROZEN = OUT / "frozen.json"
PC = M57.PC
CORPORA, TARGETS, SLIPS = M57.CORPORA, M57.TARGETS, M57.SLIPS
WINDOW = M57.WINDOW
ALPHA = 0.01
MMAX = 10
MS = (1, 3, 10)
KS = ("3000", "all")
A2S = ("base", "refit")
PEAK_RAD = 12
SEED = 2026120801
N_NULL_DOCS = 10000          # more than the pool (9,038): every eligible document
Q_TAIL = 0.95
T_GRID = [3.0 + 0.25 * i for i in range(0, 41)]     # candidate cutoffs for the refit A2's z_heldout
jl_read, prop, band, wilson = M57.jl_read, M57.prop, M57.band, M57.wilson
GATE = 0.60


def now():
    return datetime.now().isoformat(timespec="seconds")


# ------------------------------------------------------------------------------------------------ core
def doc_streams(src, doc):
    """Host streams of a document of the four keyed corpora: M8.57's cache if present, else built in memory (nothing written there)."""
    f = M57.HOSTS / f"{src}_{doc}.npz"
    if f.exists():
        z = np.load(f)
        return {k: z[k] for k in z.files}
    from beale import period_corpora as PCm
    from beale.m6_keysearch import word_initials
    raw = M57.read_raw(src, doc)
    text = PCm.prepare(raw, "tei", "join", units=False)[0]
    out = {"h1": word_initials(text), "hs": word_initials(text, True)}
    t3 = PCm.prepare(raw, "tei", "split", units=False)[0]
    out["eol"] = word_initials(t3, split_hyphens=True)
    return out


def scan_streams(S, c):
    """The pass's scan: every distinct stream, z of the best start against the stream's own mean and sd. -> {stream: (sc, mu, sd, z, start)}."""
    from beale import drift_refine as DR
    out, seen = {}, []
    for s, W in S.items():
        if any(len(W) == len(S[x]) and np.array_equal(W, S[x]) for x in seen):
            continue
        seen.append(s)
        sc, mu, sd = DR.text_stats(np.ascontiguousarray(W, np.int64), c)
        g = int(np.argmax(sc))
        out[s] = (sc, mu, sd, float((sc[g] - mu) / (sd + 1e-12)), g)
    return out


def top_peaks(sc, m=MMAX, rad=PEAK_RAD):
    """Greedy peak picking: the m highest scan scores that are more than rad starts from every earlier pick."""
    sc = np.asarray(sc, float)
    work = sc.copy()
    out = []
    for _ in range(m):
        g = int(np.argmax(work))
        if not np.isfinite(work[g]):
            break
        out.append(g)
        work[max(0, g - rad):g + rad + 1] = -np.inf
    return out


def refine_peaks(W, cp, sc, mu, sd, m=MMAX):
    """Refine the top m peaks (drift_refine defaults). -> list of dicts in peak order: start (0-based), z_scan, z_const, gain, slips."""
    from beale import drift_refine as DR
    pk = top_peaks(sc, m)
    out, _ = DR.refine_batch(np.ascontiguousarray(W, np.int64), cp, pk, pen=DR.DEFAULTS["pen"])
    pen = DR.DEFAULTS["pen"]
    rows = []
    for k, g in enumerate(pk):
        zf = lambda v: (v / cp.nq - mu) / (sd + 1e-12)  # noqa: E731
        zr, zc = zf(out[k, 0] - pen * out[k, 1]), zf(out[k, 5])
        rows.append({"start": int(g), "z_scan": round(float((sc[g] - mu) / (sd + 1e-12)), 3), "z_const": round(float(zc), 3),
                     "gain": round(float(zr - zc), 3), "slips": int(out[k, 1])})
    return rows


def a2_base(W, c, seed):
    from beale.blind_challenge import a2_refined
    return a2_refined(np.ascontiguousarray(W, np.int64), np.asarray(c, np.int64), seed=seed)


def a2_refit(W, c, seed, top=3):
    """Slip-tolerant A2. Per half: fit the start on that half exactly as a2_refined does (slide, refine the top 3 starts, best
    penalized score); then refit the OTHER half's slips with drift_refine from that start (its own window and slack, penalty 30) and
    score its decode against shuffles (z_heldout as in A2). The start comes only from the fitted half; slips are refit on the test half."""
    from beale import drift_refine as D
    from beale.m6_keysearch import P4, slide_scores
    from beale.scan_triage import zshuf
    W = np.ascontiguousarray(W, np.int64)
    rng = np.random.default_rng(seed)
    c = np.asarray(c, np.int64)
    h = len(c) // 2
    out = []
    for fit, test in ((c[:h], c[h:]), (c[h:], c[:h])):
        cp = D.Cipher(fit)
        sc = np.asarray(slide_scores(W, fit, P4))
        k = min(top, len(sc))
        starts = np.argpartition(sc, len(sc) - k)[len(sc) - k:]
        o, _ = D.refine_batch(W, cp, starts, pen=D.DEFAULTS["pen"])
        b = int(np.argmax(o[:, 0] - D.DEFAULTS["pen"] * o[:, 1]))
        s = int(starts[b])
        ct = D.Cipher(test)
        o2, p2 = D.refine_batch(W, ct, [s], pen=D.DEFAULTS["pen"])
        idx = s + test - 1 + p2[0][ct.bpos]
        dec = W[idx[(idx >= 0) & (idx < len(W))]]
        dec = dec[(dec >= 0) & (dec < 26)]
        out.append({"start_fit": s + 1, "z_heldout": round(float(zshuf(dec, rng)), 2)})
    return out


def a2_min(a2):
    if not a2 or any(x["z_heldout"] is None or not np.isfinite(x["z_heldout"]) for x in a2):
        return None
    return min(x["z_heldout"] for x in a2)


def pass_a2(a2, cut):
    m = a2_min(a2)
    return bool(m is not None and m >= cut)


# ------------------------------------------------------------------------------------------------ shuffled null
def null_docs():
    """A fixed random sample of English-group documents of the four keyed corpora (unique ids, long enough for the largest key)."""
    rng = np.random.default_rng([SEED, 1])
    pool = []
    nmax = 2906
    for src in CORPORA:
        dups = M57.dup_ids(src)
        idx = M57.source_index(src)
        for i, r in sorted(M57.stored_records(src).items()):
            if i in dups or i not in idx or r.get("status", "ok") != "ok" or M57.doc_group(r) != "english":
                continue
            if (r.get("n_words") or 0) >= nmax + M57.EXTRA_SPAN:
                pool.append((src, i, int(r["n_words"])))
    sel = rng.choice(len(pool), size=min(N_NULL_DOCS, len(pool)), replace=False)
    return [pool[j] for j in sorted(sel)], len(pool)


def cmd_null(args):
    from beale import drift_refine as DR
    OUT.mkdir(parents=True, exist_ok=True)
    T = DR.targets()
    cps = {t: DR.Cipher(T[t]) for t in TARGETS}
    docs, _ = null_docs()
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
            S = doc_streams(src, doc)
        except Exception as ex:
            for t in TARGETS:
                with open(f_out, "a") as f:
                    f.write(json.dumps({"i": i, "target": t, "source": src, "id": doc, "error": repr(ex)[:200]}) + "\n")
            continue
        for ti, t in enumerate(TARGETS):
            if (i, t) in done:
                continue
            rng = np.random.default_rng([SEED, 2, i, ti])
            c = rng.permutation(T[t])                       # a shuffled key: same numbers, order destroyed
            cp = DR.Cipher(c)
            sc_all = scan_streams(S, c)
            cand = max(sc_all, key=lambda k: sc_all[k][3])
            sc, mu, sd, zdoc, g0 = sc_all[cand]
            pk = refine_peaks(S[cand], cp, sc, mu, sd)
            row = {"i": i, "target": t, "source": src, "id": doc, "n_words": nw, "stream": cand, "z_doc": round(zdoc, 3), "peaks": pk}
            row["a2_base"] = a2_base(S[cand], c, [SEED, 3, i, ti, 0])
            row["a2_refit"] = a2_refit(S[cand], c, [SEED, 3, i, ti, 1])
            with open(f_out, "a") as f:
                f.write(json.dumps(row) + "\n")
        n += 1
        if n % 25 == 0:
            log.write(f"{now()} null worker {args.worker}: {n} docs, last i={i}, {time.time() - t0:.0f}s\n")
            log.flush()
    log.write(f"{now()} null worker {args.worker} done, {n} docs in {time.time() - t0:.0f}s\n")
    return 0


def null_rows(of=2):
    rows = {}
    for w in range(of):
        for r in jl_read(OUT / f"null_w{w}.jsonl"):
            if "peaks" in r:
                rows[(r["i"], r["target"])] = r
    return rows


def gmax(r, m):
    return max(p["gain"] for p in r["peaks"][:m])


def cmd_thresholds(args):
    """Family-wise (alpha 0.01) gain thresholds per (target, K, m) from the shuffled null, and the refit-A2 cutoff per target. Written once."""
    from beale import drift_refine as DR
    if THR_F.exists() and not args.force:
        sys.exit(f"{THR_F} exists; not overwritten")
    rows = null_rows()
    cut = json.loads((ROOT / "data/derived/longer_shortlist/frozen.json").read_text())
    ndoc = cut["n_english_docs"]
    res = {"frozen_at": now(), "seed": SEED, "alpha": ALPHA, "n_null_docs": len({r["i"] for r in rows.values()}), "q_tail": Q_TAIL,
           "targets": {}}
    for t in TARGETS:
        R = [r for (i, tt), r in rows.items() if tt == t]
        zs = np.array([r["z_doc"] for r in R])
        frac = 3000 / ndoc[t]
        zcut_null = float(np.quantile(zs, 1 - frac))          # the null's own top-K/n quantile
        short = [r for r in R if r["z_doc"] >= zcut_null]
        e = {"n_docs": len(R), "n_english_docs_pass": ndoc[t], "shortlist_fraction": round(frac, 4), "null_quantile_cutoff_z": round(zcut_null, 3),
             "real_cutoff_z_K3000": cut["shortlist_cutoff_z_by_K"][t]["3000"],
             "null_share_above_real_cutoff": round(float((zs >= cut["shortlist_cutoff_z_by_K"][t]["3000"]).mean()), 4), "thr": {}}
        for K, pop in (("3000", short), ("all", R)):
            for m in MS:
                g = np.array([gmax(r, m) for r in pop])
                tm = DR.tail_model(g, Q_TAIL)
                nfam = 3000 if K == "3000" else ndoc[t]
                e["thr"][f"{K}|{m}"] = {"n_pop": len(g), "tail": tm, "family_size": nfam,
                                        "threshold": round(float(DR.tail_threshold(tm, nfam, ALPHA)), 3),
                                        "null_exceed_at_threshold": int((g >= DR.tail_threshold(tm, nfam, ALPHA)).sum()),
                                        "gain_q99": round(float(np.quantile(g, .99)), 3), "gain_max": round(float(g.max()), 3)}
        # refit-A2 cutoff: the smallest cutoff on min(z_heldout over the halves) with no null document passing (all null docs)
        base_pass = sum(pass_a2(r["a2_base"], 3.0) for r in R)
        mins = np.array([a2_min(r["a2_refit"]) if a2_min(r["a2_refit"]) is not None else -99 for r in R])
        t_r = next((x for x in T_GRID if int((mins >= x).sum()) == 0), None)
        e["a2"] = {"null_docs": len(R), "base_pass_at_3.0": int(base_pass), "refit_min_quantiles": {str(q): round(float(np.quantile(mins, q)), 2) for q in (.5, .9, .99, .999)},
                   "refit_pass_at_3.0": int((mins >= 3.0).sum()), "refit_cutoff": t_r, "refit_null_max": round(float(mins.max()), 2),
                   "refit_rule": "smallest cutoff in 3.0, 3.25, ... such that no null document has both halves at or above it"}
        res["targets"][t] = e
    THR_F.write_text(json.dumps(res, indent=1))
    for t in TARGETS:
        e = res["targets"][t]
        print(t, "null z cut", e["null_quantile_cutoff_z"], "real", e["real_cutoff_z_K3000"], {k: v["threshold"] for k, v in e["thr"].items()}, e["a2"])
    return 0


# ------------------------------------------------------------------------------------------------ planted controls
def load_thr():
    return json.loads(THR_F.read_text())


def min_thr(thr, t):
    return min(v["threshold"] for v in thr["targets"][t]["thr"].values())


def plant_trial(fz57, m, sk, rate, T, cps, letters_of, n_pairs, thr):
    """M8.57's trial, draw for draw (same seeds, same hosts, same key), with the refinement applied to the top MMAX peaks of the
    candidate stream and both A2 variants computed whenever a refined flag is possible under any configuration."""
    from beale import drift_refine as DR
    from beale.b3_fabrication_model import names_list
    t, ci, ti = m["target"], CORPORA.index(m["corpus"]), TARGETS.index(m["target"])
    si = [k for k, _ in SLIPS].index(sk)
    c = T[t]
    n, nmax = len(c), int(c.max())
    S = doc_streams(m["corpus"], m["doc"])
    lab = m["conv"]
    W = np.ascontiguousarray(S[lab], np.int64)
    rng = np.random.default_rng([M57.SEED, ci, ti, m["hi"]])
    wts = DR.number_weights(c, nmax)
    nrng = np.random.default_rng([M57.SEED, ci, ti, m["hi"], si, 1])
    nums, words, _ = DR.slipped_numbering(nmax, rate, nrng)
    span = int(max(words)) + 1
    if len(W) < span + 101:
        return {"skipped": "no room for the key span", "n_stream": int(len(W)), "span": span}
    p0 = int(rng.integers(0, len(W) - span - 100))
    q = int(rng.integers(0, n_pairs))
    L = letters_of(q)
    a = int(rng.integers(0, len(L) - n))
    plain = {"prose": L[a:a + n], "names": names_list(rng, n).astype(np.int64)}[m["plain"]]
    erng = np.random.default_rng([M57.SEED, ci, ti, m["hi"], si, 2])
    cs = DR.encode(plain, W[p0:], nums, words, wts, erng)
    cp = DR.Cipher(cs)
    best, enc = {}, None
    for s in S:
        if s != lab and len(S[s]) == len(S[lab]) and np.array_equal(S[s], S[lab]):
            continue
        Ws = np.ascontiguousarray(S[s], np.int64)
        sc, mu, sd = DR.text_stats(Ws, cs)
        g = int(np.argmax(sc))
        best[s] = {"z": float((sc[g] - mu) / (sd + 1e-12)), "start": g, "st": (sc, mu, sd)}
        if s == lab:
            enc = (sc, mu, sd)
    if enc is None:
        s0 = next(s for s in S if np.array_equal(S[s], S[lab]))
        enc = DR.text_stats(np.ascontiguousarray(S[s0], np.int64), cs)
        g = int(np.argmax(enc[0]))
        best[lab] = {"z": float((enc[0][g] - enc[1]) / (enc[2] + 1e-12)), "start": g, "st": enc}
    sc, mu, sd = enc
    lo, hi = max(0, p0 - WINDOW), min(len(sc) - 1, p0 + WINDOW)
    s_win = lo + int(np.argmax(sc[lo:hi + 1]))
    z_win = float((sc[s_win] - mu) / (sd + 1e-12))
    cand = max(best, key=lambda k: best[k]["z"])
    r = {"n_stream": int(len(W)), "span": span, "p0": p0, "z_enc_window": round(z_win, 3), "z_enc_global": round(best[lab]["z"], 3),
         "global_start_off": best[lab]["start"] - p0, "cand_stream": cand, "z_scan_doc": round(best[cand]["z"], 3), "peaks": None}
    f_scan = z_win >= M57.Z_HIT
    r["flag_scan"] = bool(f_scan)
    idx = p0 + cs - 1
    okm = idx < len(W)
    sd_ = [M57.SEED, ci, ti, m["hi"], si]
    if f_scan:
        r["a2_scan"] = M57._a2_scan(W, cs, sd_ + [0]) if hasattr(M57, "_a2_scan") else None
    if cand == lab:
        pk = refine_peaks(W, cp, sc, mu, sd)
        for p in pk:
            p["near"] = bool(abs(p["start"] - p0) <= WINDOW)
        r["peaks"] = pk
        tmin = min_thr(thr, t)
        if any(p["near"] and p["gain"] >= tmin for p in pk):
            r["a2_base"] = a2_base(W, cs, sd_ + [1])
            r["a2_refit"] = a2_refit(W, cs, sd_ + [2])
    return r


def cmd_plant(args):
    from beale import drift_refine as DR
    from beale.m850_power_to_claim import _a2_scan
    M57._a2_scan = _a2_scan
    from beale.ngram import to_idx
    fz57 = json.loads((M57.OUT / "frozen.json").read_text())
    thr = load_thr()
    T = DR.targets()
    cps = {t: DR.Cipher(T[t]) for t in TARGETS}
    pairs = [p for p in json.loads((ROOT / "data/derived/edition_drift/pairs.json").read_text())["pairs"] if p["in_power_test"]]
    lc = {}

    def letters_of(q):
        if q not in lc:
            if len(lc) > 40:
                lc.clear()
            lc[q] = to_idx((ROOT / pairs[q]["cached_text"]["gutenberg"]).read_text(encoding="utf-8"))
        return lc[q]

    rates = {"0": 0.0, "0.03": 0.03, "doi": DR.DOI_SLIP_RATE}
    f_out = OUT / f"plant_w{args.worker}.jsonl"
    done = {(r["corpus"], r["target"], r["hi"], r["slip"]) for w in range(args.of) for r in jl_read(OUT / f"plant_w{w}.jsonl")}
    log = open(OUT / f"run_plant_w{args.worker}.log", "a")
    order = sorted(fz57["manifest"], key=lambda m: (m["hi"], CORPORA.index(m["corpus"]), m["target"]))
    mine = [m for i, m in enumerate(order) if i % args.of == args.worker]
    n, t0 = 0, time.time()
    for m in mine:
        for sk, _ in SLIPS:
            key = (m["corpus"], m["target"], m["hi"], sk)
            if key in done:
                continue
            if (OUT / "STOP").exists():
                log.write(f"{now()} STOP\n")
                return 3
            t1 = time.time()
            try:
                r = plant_trial(fz57, m, sk, rates[sk], T, cps, letters_of, len(pairs), thr)
            except Exception as ex:
                r = {"error": repr(ex)[:300]}
            row = {"corpus": m["corpus"], "target": m["target"], "hi": m["hi"], "slip": sk, "doc": m["doc"], "n_words": m["n_words"],
                   "plain": m["plain"], "conv": m["conv"], **r, "secs": round(time.time() - t1, 2)}
            with open(f_out, "a") as f:
                f.write(json.dumps(row) + "\n")
            n += 1
            if n % 100 == 0:
                log.write(f"{now()} plant worker {args.worker}: {n} trials, {time.time() - t0:.0f}s, last {m['corpus']} {m['target']} h{m['hi']} {sk}\n")
                log.flush()
            if args.limit and n >= args.limit:
                return 0
    log.write(f"{now()} plant worker {args.worker} done, {n} trials in {time.time() - t0:.0f}s\n")
    return 0


# ------------------------------------------------------------------------------------------------ power from the planted rows
def plant_rows(of=2):
    d = {}
    for w in range(of):
        for r in jl_read(OUT / f"plant_w{w}.jsonl"):
            if "z_enc_window" in r:
                d[(r["corpus"], r["target"], r["hi"], r["slip"])] = r
    return list(d.values())


def outcome(r, t, K, m, a2v, thr, cutoff3000):
    """Flag and claim of one planted trial under one configuration."""
    T_ = thr["targets"][t]["thr"][f"{K}|{m}"]["threshold"]
    pk = r.get("peaks")
    short = bool(pk is not None and r["cand_stream"] == r["conv"] and (K == "all" or r["z_scan_doc"] >= cutoff3000))
    f_ref = bool(short and any(p["near"] and p["gain"] >= T_ for p in pk[:m]))
    f_scan = bool(r["flag_scan"])
    a2s = M57.a2_ok(r.get("a2_scan")) if f_scan else False
    if f_ref:
        a2 = r.get("a2_base") if a2v == "base" else r.get("a2_refit")
        a2r = M57.a2_ok(a2) if a2v == "base" else pass_a2(a2, thr["targets"][t]["a2"]["refit_cutoff"])
    else:
        a2r = False
    return {"flag_scan": f_scan, "flag_ref": f_ref, "flagged": bool(f_scan or f_ref), "claimed": bool((f_scan and a2s) or (f_ref and a2r))}


def power_cell(rows, t, K, m, a2v, thr, cut):
    o = [outcome(r, t, K, m, a2v, thr, cut) for r in rows]
    n = len(o)
    nf, nc = sum(x["flagged"] for x in o), sum(x["claimed"] for x in o)
    c = {"n": n, "flag": prop(nf, n), "claim": prop(nc, n), "a2_miss": prop(nf - nc, nf) if nf else prop(0, 0),
         "refine_route": prop(sum(x["flag_ref"] for x in o), n), "scan_route": prop(sum(x["flag_scan"] for x in o), n)}
    c["band_claim"] = band(c["claim"]["p"]) if n else None
    c["band_claim_lower"] = band(c["claim"]["wilson"][0]) if n else None
    return c


def power_tables(rows, thr, cut):
    tabs = {}
    for K in KS:
        for m in MS:
            for a2v in A2S:
                key = f"{K}|{m}|{a2v}"
                tabs[key] = {}
                for t in TARGETS:
                    tabs[key][t] = {}
                    for sk, _ in SLIPS:
                        sel = [r for r in rows if r["target"] == t and r["slip"] == sk]
                        tabs[key][t][sk] = {"all": power_cell(sel, t, K, m, a2v, thr, cut[t]),
                                            **{c: power_cell([r for r in sel if r["corpus"] == c], t, K, m, a2v, thr, cut[t]) for c in CORPORA}}
    return tabs


def reproduction(rows, thr, cut):
    """Gates: (1) the planted keys are M8.57's (p0, scan z, scan flag, A2 halves, base refined A2); (2) with M8.67's K = 3,000 thresholds,
    m = 1 reproduces M8.67's refined flag for every trial."""
    st = {(r["corpus"], r["target"], r["hi"], r["slip"]): r for r in jl_read(M57.TRIALS) if "flagged" in r}
    bad = {"p0": 0, "z_scan_doc": 0, "flag_scan": 0, "a2_scan": 0, "a2_base": 0, "m867_flag_ref": 0}
    cmp_n = {"a2_scan": 0, "a2_base": 0}
    m67 = json.loads((ROOT / "data/derived/longer_shortlist/frozen.json").read_text())["gain_threshold_by_K"]
    for r in rows:
        s = st.get((r["corpus"], r["target"], r["hi"], r["slip"]))
        if s is None:
            continue
        bad["p0"] += r["p0"] != s["p0"]
        bad["z_scan_doc"] += abs(r["z_scan_doc"] - s["z_scan_doc"]) > 1e-3
        bad["flag_scan"] += r["flag_scan"] != s["flag_scan"]
        if "a2_scan" in r and "a2_scan" in s:
            cmp_n["a2_scan"] += 1
            bad["a2_scan"] += r["a2_scan"] != s["a2_scan"]
        if "a2_base" in r and "a2_ref" in s:
            cmp_n["a2_base"] += 1
            bad["a2_base"] += r["a2_base"] != s["a2_ref"]
        t = r["target"]
        short67 = bool(s["cand_stream"] == s["conv"] and abs(s["global_start_off"]) <= WINDOW and s["z_scan_doc"] >= cut[t])
        f67 = bool(short67 and s["gain"] >= m67[t]["3000"])
        pk = r.get("peaks")
        mine = bool(pk is not None and r["cand_stream"] == r["conv"] and r["z_scan_doc"] >= cut[t] and pk[0]["near"] and pk[0]["gain"] >= m67[t]["3000"])
        bad["m867_flag_ref"] += mine != f67
    return {"n_rows": len(rows), "mismatches": {k: int(v) for k, v in bad.items()}, "compared": cmp_n}


def cmd_freeze(args):
    if FROZEN.exists() and not args.force:
        sys.exit(f"{FROZEN} exists; not overwritten")
    thr = load_thr()
    rows = plant_rows()
    cutf = json.loads((ROOT / "data/derived/longer_shortlist/frozen.json").read_text())["shortlist_cutoff_z_by_K"]
    cut = {t: cutf[t]["3000"] for t in TARGETS}
    assert len(rows) == 7200, len(rows)
    rep = reproduction(rows, thr, cut)
    tabs = power_tables(rows, thr, cut)
    # the gate: the configuration with the highest pooled claim power for B3 at Beale's slip rate (ties: smaller m, base A2, K = 3000)
    order = [(K, m, a) for K in KS for m in MS for a in A2S]
    ranked = sorted(order, key=lambda x: (-tabs["|".join(map(str, x))]["B3"]["doi"]["all"]["claim"]["p"], x[1], A2S.index(x[2]), KS.index(x[0])))
    chosen = ranked[0]
    ck = "|".join(map(str, chosen))
    p = tabs[ck]["B3"]["doi"]["all"]["claim"]["p"]
    fz = {"frozen_at": now(), "module": "beale/m869_start_rule.py", "gate_rule": f"claim power at Beale's slip rate (pooled, four corpora) for B3 above {GATE}, "
          "for the configuration with the highest such power among K in {3000, all}, m in {1, 3, 10}, A2 in {base, refit}",
          "chosen": {"K": chosen[0], "m": chosen[1], "a2": chosen[2]}, "chosen_claim_B3_doi": tabs[ck]["B3"]["doi"]["all"]["claim"], "gate_met": bool(p > GATE),
          "thresholds": {t: {k: v["threshold"] for k, v in thr["targets"][t]["thr"].items()} for t in TARGETS},
          "refit_cutoff": {t: thr["targets"][t]["a2"]["refit_cutoff"] for t in TARGETS}, "shortlist_cutoff_z_K3000": cut,
          "reproduction": rep, "power": tabs,
          "ranking_B3_doi": [{"config": "|".join(map(str, x)), "claim": tabs["|".join(map(str, x))]["B3"]["doi"]["all"]["claim"]["p"]} for x in ranked]}
    FROZEN.write_text(json.dumps(fz, indent=1))
    print("repro", rep)
    print("chosen", chosen, "claim B3 doi", p, "gate met", fz["gate_met"])
    for x in ranked[:6]:
        k = "|".join(map(str, x))
        print(k, {t: {sk: tabs[k][t][sk]["all"]["claim"]["p"] for sk, _ in SLIPS} for t in TARGETS})
    return 0


# ------------------------------------------------------------------------------------------------ real pass
def cmd_real(args):
    from beale import drift_refine as DR
    from beale import m867_longer_shortlist as M67
    from beale import period_corpora as PCm
    from beale.m6_keysearch import word_initials
    fz = json.loads(FROZEN.read_text())          # frozen (and committed) before this runs
    if not fz["gate_met"]:
        sys.exit("the frozen gate is not met: no real pass")
    ch = fz["chosen"]
    cands, kinds = M67.candidates()
    T = DR.targets()
    sel = []
    for t in TARGETS:
        lst = cands[t][:3000] if ch["K"] == "3000" else cands[t]
        sel += [{**c, "rank": rk} for rk, c in enumerate(lst, 1)]
    sel.sort(key=lambda c: (c["source"], c["id"], c["target"]))
    mine = [c for i, c in enumerate(sel) if i % args.of == args.worker]
    f_out = OUT / f"real_w{args.worker}.jsonl"
    done = {r["key"] for w in range(args.of) for r in jl_read(OUT / f"real_w{w}.jsonl")}
    log = open(OUT / f"run_real_w{args.worker}.log", "a")
    cps = {t: DR.Cipher(T[t]) for t in TARGETS}
    n, t0 = 0, time.time()
    for c in mine:
        key = M67.ckey(c)
        if key in done:
            continue
        if (OUT / "STOP").exists():
            log.write(f"{now()} STOP\n")
            return 3
        try:
            eol = "split" if c["stat"] == "quad_eol" else "join"
            mem = M67.members(c["source"], kinds[c["source"]], c["id"])
            W = None
            for raw in mem:
                text = PCm.prepare(raw, kinds[c["source"]], eol, units=False)[0]
                W = np.ascontiguousarray(word_initials(text, c["stat"] != "quad"), np.int64)
                if c["n_words"] and len(W) == c["n_words"]:
                    break
            if W is None:
                raise RuntimeError("no member")
            cp = cps[c["target"]]
            sc, mu, sd = DR.text_stats(W, T[c["target"]])
            g = int(np.argmax(sc))
            pk = refine_peaks(W, cp, sc, mu, sd)
            row = {"key": key, "source": c["source"], "id": c["id"], "target": c["target"], "stat": c["stat"], "rank": c["rank"], "z_scan": c["z_scan"],
                   "z_now": round(float((sc[g] - mu) / (sd + 1e-12)), 3), "start_now": g + 1, "start_stored": c["start"], "n_words_now": int(len(W)),
                   "n_words_scan": c["n_words"], "n_members": len(mem), "peaks": pk}
        except Exception as ex:
            row = {"key": key, "source": c["source"], "id": c["id"], "target": c["target"], "rank": c["rank"], "error": repr(ex)[:300]}
        with open(f_out, "a") as f:
            f.write(json.dumps(row) + "\n")
        n += 1
        if n % 100 == 0:
            log.write(f"{now()} real worker {args.worker}: {n} rows, {time.time() - t0:.0f}s, last rank {c['rank']} {c['target']}\n")
            log.flush()
    log.write(f"{now()} real worker {args.worker} done, {n} rows in {time.time() - t0:.0f}s\n")
    return 0


def cmd_report(args):
    fz = json.loads(FROZEN.read_text())
    thr = load_thr()
    res = {"written": now(), "frozen_at": fz["frozen_at"], "thresholds_frozen_at": thr["frozen_at"], "gate_met": fz["gate_met"], "chosen": fz["chosen"]}
    if fz["gate_met"]:
        rows = {}
        for w in range(args.of):
            for r in jl_read(OUT / f"real_w{w}.jsonl"):
                rows[r["key"]] = r
        ch = fz["chosen"]
        m = ch["m"]
        real = {}
        for t in TARGETS:
            R = [r for r in rows.values() if r["target"] == t and "peaks" in r and r["z_scan"] != 0.0]
            T_ = fz["thresholds"][t][f"{ch['K']}|{m}"]
            gm = [(max(p["gain"] for p in r["peaks"][:m]), r) for r in R]
            gm.sort(key=lambda x: -x[0])
            fl = [(g, r) for g, r in gm if g >= T_]
            real[t] = {"n_refined": len(R), "threshold": T_, "n_flagged": len(fl),
                       "flagged": [{"gain": g, **{k: r[k] for k in ("source", "id", "stat", "rank", "z_scan")}, "peaks": r["peaks"][:m]} for g, r in fl],
                       "top5": [{"gain": g, **{k: r[k] for k in ("source", "id", "stat", "rank", "z_scan")}} for g, r in gm[:5]],
                       "errors": sum(1 for r in rows.values() if r["target"] == t and "error" in r),
                       "scan_reproduced": sum(1 for r in R if r["start_now"] == r["start_stored"] and abs(r["z_now"] - r["z_scan"]) < 5e-3 and r["n_words_now"] == r["n_words_scan"]),
                       "gain_at_m1_max": max(r["peaks"][0]["gain"] for r in R) if R else None}
        res["real"] = real
    Path(ROOT / "results/start_rule.json").write_text(json.dumps({**res, "frozen": fz, "null": thr}, indent=1))
    print(json.dumps(res.get("real", {}), indent=1)[:3000])
    return 0


# ------------------------------------------------------------------------------------------------ main
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["null", "thresholds", "plant", "freeze", "real", "report"])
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
