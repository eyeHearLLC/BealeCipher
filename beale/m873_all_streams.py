"""M8.73 (H291): refine every distinct stream of a period-corpus document (not only the one with the best scan z), for slipped
B3- and B1-part-2-shaped keys. Follow-up to M8.69 (results/start_rule.md), which found that the candidate stream is the encoder's in
only 65% (B3) and 54% (B1 part 2) of plants at Beale's slip rate.

Design: per document and target, scan every distinct stream (h1, hs, eol), refine each stream's best scan start (m = 1, drift_refine
defaults); the document statistic is the largest refinement gain over the streams. The family-wise (alpha 0.01) threshold comes from a
shuffled-cipher null over the same statistic; the family is the shortlist (K = 3,000 by the document's best scan z, the M8.67 cutoff) or
every English document (K = all). A planted key is credited when the encoder's stream, refined from its best scan start, lands within
+-12 of the true start and its gain reaches the threshold (a flag in another stream is not credited; the null already charges for it).
A2 is the frozen rule (beale.blind_challenge.a2_refined), run on the encoder's stream.

    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m873_all_streams.py null --worker 0 --of 2
    .venv/bin/python -I beale/m873_all_streams.py thresholds
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m873_all_streams.py plant --worker 0 --of 2
    .venv/bin/python -I beale/m873_all_streams.py freeze
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m873_all_streams.py real --worker 0 --of 2     # only if the gate is met
    .venv/bin/python -I beale/m873_all_streams.py report

Imports (never edits) beale.m869_start_rule, beale.m857_period_planted, beale.m867_longer_shortlist, beale.drift_refine.
Writes only data/derived/all_streams/ and results/all_streams.json.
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

OUT = Path(os.environ.get("M873_OUT", ROOT / "data/derived/all_streams"))
THR_F, FROZEN = OUT / "thresholds.json", OUT / "frozen.json"
CORPORA, TARGETS, SLIPS, WINDOW = M57.CORPORA, M57.TARGETS, M57.SLIPS, M57.WINDOW
ALPHA, Q_TAIL, GATE = 0.01, M69.Q_TAIL, 0.60
KS = ("3000", "all")
SEED = 2026120803
jl_read, prop, band, now = M57.jl_read, M57.prop, M57.band, M69.now


def stream_rows(S, c, cp):
    """Every distinct stream: scan, then refine its best scan start. -> {stream: {z_scan, start, gain, slips}}."""
    sc_all = M69.scan_streams(S, c)
    out = {}
    for s, (sc, mu, sd, z, g) in sc_all.items():
        pk = M69.refine_peaks(S[s], cp, sc, mu, sd, m=1)[0]
        out[s] = {"z_scan": round(z, 3), "start": int(g), "gain": pk["gain"], "slips": pk["slips"]}
    return out


# ------------------------------------------------------------------------------------------------ null
def cmd_null(args):
    from beale import drift_refine as DR
    OUT.mkdir(parents=True, exist_ok=True)
    T = DR.targets()
    cps = {t: DR.Cipher(T[t]) for t in TARGETS}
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
            sr = stream_rows(S, c, cps[t])
            z_doc = max(v["z_scan"] for v in sr.values())
            row = {"i": i, "target": t, "source": src, "id": doc, "n_words": nw, "z_doc": z_doc, "streams": sr,
                   "gain_all": max(v["gain"] for v in sr.values())}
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
    rows = null_rows()
    ndoc = json.loads((ROOT / "data/derived/longer_shortlist/frozen.json").read_text())["n_english_docs"]
    res = {"frozen_at": now(), "seed": SEED, "alpha": ALPHA, "q_tail": Q_TAIL, "n_null_docs": len({r["i"] for r in rows.values()}), "targets": {}}
    for t in TARGETS:
        R = [r for (i, tt), r in rows.items() if tt == t]
        zs = np.array([r["z_doc"] for r in R])
        zcut = float(np.quantile(zs, 1 - 3000 / ndoc[t]))
        e = {"n_docs": len(R), "null_quantile_cutoff_z": round(zcut, 3), "mean_distinct_streams": round(float(np.mean([len(r["streams"]) for r in R])), 3), "thr": {}}
        for K, pop in (("3000", [r for r in R if r["z_doc"] >= zcut]), ("all", R)):
            g = np.array([r["gain_all"] for r in pop])
            tm = DR.tail_model(g, Q_TAIL)
            nfam = 3000 if K == "3000" else ndoc[t]
            th = float(DR.tail_threshold(tm, nfam, ALPHA))
            e["thr"][K] = {"n_pop": len(g), "tail": tm, "family_size": nfam, "threshold": round(th, 3), "null_exceed_at_threshold": int((g >= th).sum()),
                           "gain_q99": round(float(np.quantile(g, .99)), 3), "gain_max": round(float(g.max()), 3)}
        res["targets"][t] = e
    THR_F.write_text(json.dumps(res, indent=1))
    for t in TARGETS:
        print(t, res["targets"][t]["null_quantile_cutoff_z"], {k: v["threshold"] for k, v in res["targets"][t]["thr"].items()})
    return 0


# ------------------------------------------------------------------------------------------------ planted
def plant_trial(m, sk, rate, T, letters_of, n_pairs, thr):
    """M8.57's trial, draw for draw (as M8.69). The refinement is applied to the encoder's stream at its best scan start, which is
    where the pass refines it once every stream is refined; the other streams only matter to the null."""
    from beale import drift_refine as DR
    from beale.b3_fabrication_model import names_list
    t, ci, ti = m["target"], CORPORA.index(m["corpus"]), TARGETS.index(m["target"])
    si = [k for k, _ in SLIPS].index(sk)
    c = T[t]
    n, nmax = len(c), int(c.max())
    S = M69.doc_streams(m["corpus"], m["doc"])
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
    sc_all = M69.scan_streams(S, cs)                     # every distinct stream; duplicates of another stream are dropped
    lab_key = lab if lab in sc_all else next(s for s in sc_all if np.array_equal(S[s], S[lab]))
    zs = {s: v[3] for s, v in sc_all.items()}
    cand = max(zs, key=lambda k: zs[k])
    sc, mu, sd, z_enc, g_enc = sc_all[lab_key]
    lo, hi = max(0, p0 - WINDOW), min(len(sc) - 1, p0 + WINDOW)
    s_win = lo + int(np.argmax(sc[lo:hi + 1]))
    z_win = float((sc[s_win] - mu) / (sd + 1e-12))
    r = {"n_stream": int(len(W)), "span": span, "p0": p0, "z_enc_window": round(z_win, 3), "z_enc_global": round(z_enc, 3),
         "global_start_off": g_enc - p0, "cand_stream": cand, "lab_key": lab_key, "z_scan_doc": round(zs[cand], 3),
         "n_streams": len(sc_all), "cand_is_enc": bool(cand == lab_key)}
    r["flag_scan"] = bool(z_win >= M57.Z_HIT)
    sd_ = [M57.SEED, ci, ti, m["hi"], si]
    if r["flag_scan"]:
        r["a2_scan"] = M57._a2_scan(W, cs, sd_ + [0])
    pk = M69.refine_peaks(W, cp, sc, mu, sd, m=1)[0]
    pk["near"] = bool(abs(pk["start"] - p0) <= WINDOW)
    r["peak"] = pk
    if pk["near"] and pk["gain"] >= min(v["threshold"] for v in thr["targets"][t]["thr"].values()):
        r["a2_base"] = M69.a2_base(W, cs, sd_ + [1])
    return r


def cmd_plant(args):
    from beale.m850_power_to_claim import _a2_scan
    M57._a2_scan = _a2_scan
    from beale import drift_refine as DR
    from beale.ngram import to_idx
    fz57 = json.loads((M57.OUT / "frozen.json").read_text())
    thr = json.loads(THR_F.read_text())
    T = DR.targets()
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
            if (m["corpus"], m["target"], m["hi"], sk) in done:
                continue
            if (OUT / "STOP").exists():
                log.write(f"{now()} STOP\n")
                return 3
            t1 = time.time()
            try:
                r = plant_trial(m, sk, rates[sk], T, letters_of, len(pairs), thr)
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


def outcome(r, t, K, thr, cutoff3000):
    T_ = thr["targets"][t]["thr"][K]["threshold"]
    pk = r["peak"]
    short = bool(K == "all" or r["z_scan_doc"] >= cutoff3000)
    f_ref = bool(short and pk["near"] and pk["gain"] >= T_)
    f_scan = bool(r["flag_scan"])
    a2s = M57.a2_ok(r.get("a2_scan")) if f_scan else False
    a2r = M57.a2_ok(r.get("a2_base")) if f_ref else False
    return {"flag_ref": f_ref, "flagged": bool(f_scan or f_ref), "claimed": bool((f_scan and a2s) or (f_ref and a2r)), "flag_scan": f_scan}


def power_cell(rows, t, K, thr, cut):
    o = [outcome(r, t, K, thr, cut) for r in rows]
    n = len(o)
    nf, nc = sum(x["flagged"] for x in o), sum(x["claimed"] for x in o)
    c = {"n": n, "flag": prop(nf, n), "claim": prop(nc, n), "a2_miss": prop(nf - nc, nf) if nf else prop(0, 0),
         "refine_route": prop(sum(x["flag_ref"] for x in o), n), "scan_route": prop(sum(x["flag_scan"] for x in o), n),
         "enc_stream_is_cand": prop(sum(1 for r in rows if r["cand_is_enc"]), n), "enc_peak_near": prop(sum(1 for r in rows if r["peak"]["near"]), n)}
    c["band_claim"] = band(c["claim"]["p"]) if n else None
    return c


def reproduction(rows, cut):
    """Gates: the keys are M8.57's (p0, scan z, scan flag, scan A2); the refinement reproduces M8.69's peak 1 gain wherever the candidate
    stream is the encoder's (same start, same gain)."""
    st = {(r["corpus"], r["target"], r["hi"], r["slip"]): r for r in jl_read(M57.TRIALS) if "flagged" in r}
    s69 = {(r["corpus"], r["target"], r["hi"], r["slip"]): r for w in range(2) for r in jl_read(M69.OUT / f"plant_w{w}.jsonl") if "z_enc_window" in r}
    bad = {"p0": 0, "z_scan_doc": 0, "flag_scan": 0, "a2_scan": 0, "m869_peak1_start": 0, "m869_peak1_gain": 0}
    cmp_n = {"a2_scan": 0, "m869_peak1": 0}
    for r in rows:
        k = (r["corpus"], r["target"], r["hi"], r["slip"])
        s = st.get(k)
        if s is not None:
            bad["p0"] += r["p0"] != s["p0"]
            bad["z_scan_doc"] += abs(r["z_scan_doc"] - s["z_scan_doc"]) > 1e-3
            bad["flag_scan"] += r["flag_scan"] != s["flag_scan"]
            if "a2_scan" in r and "a2_scan" in s:
                cmp_n["a2_scan"] += 1
                bad["a2_scan"] += r["a2_scan"] != s["a2_scan"]
        q = s69.get(k)
        if q is not None and q.get("peaks"):
            cmp_n["m869_peak1"] += 1
            bad["m869_peak1_start"] += q["peaks"][0]["start"] != r["peak"]["start"]
            bad["m869_peak1_gain"] += abs(q["peaks"][0]["gain"] - r["peak"]["gain"]) > 1e-3
    return {"n_rows": len(rows), "mismatches": {k: int(v) for k, v in bad.items()}, "compared": cmp_n}


def cmd_freeze(args):
    if FROZEN.exists() and not args.force:
        sys.exit(f"{FROZEN} exists; not overwritten")
    thr = json.loads(THR_F.read_text())
    rows = plant_rows()
    assert len(rows) == 7200, len(rows)
    cutf = json.loads((ROOT / "data/derived/longer_shortlist/frozen.json").read_text())["shortlist_cutoff_z_by_K"]
    cut = {t: cutf[t]["3000"] for t in TARGETS}
    rep = reproduction(rows, cut)
    tabs = {}
    for K in KS:
        tabs[K] = {t: {sk: {"all": power_cell([r for r in rows if r["target"] == t and r["slip"] == sk], t, K, thr, cut[t]),
                            **{c: power_cell([r for r in rows if r["target"] == t and r["slip"] == sk and r["corpus"] == c], t, K, thr, cut[t]) for c in CORPORA}}
                        for sk, _ in SLIPS} for t in TARGETS}
    ranked = sorted(KS, key=lambda K: (-tabs[K]["B3"]["doi"]["all"]["claim"]["p"], KS.index(K)))
    chosen = ranked[0]
    p = tabs[chosen]["B3"]["doi"]["all"]["claim"]["p"]
    fz = {"frozen_at": now(), "module": "beale/m873_all_streams.py",
          "gate_rule": f"claim power at Beale's slip rate (pooled, four corpora) for B3 above {GATE}, for the better of K = 3,000 and K = all (m = 1, every distinct stream, base A2)",
          "chosen": {"K": chosen}, "chosen_claim_B3_doi": tabs[chosen]["B3"]["doi"]["all"]["claim"], "gate_met": bool(p > GATE),
          "thresholds": {t: {K: thr["targets"][t]["thr"][K]["threshold"] for K in KS} for t in TARGETS}, "shortlist_cutoff_z_K3000": cut,
          "reproduction": rep, "power": tabs}
    FROZEN.write_text(json.dumps(fz, indent=1))
    print("repro", rep)
    print("chosen", chosen, "B3 doi claim", p, "gate met", fz["gate_met"])
    for K in KS:
        print(K, {t: {sk: (tabs[K][t][sk]["all"]["flag"]["p"], tabs[K][t][sk]["all"]["claim"]["p"]) for sk, _ in SLIPS} for t in TARGETS})
    return 0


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
