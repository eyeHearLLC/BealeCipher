"""M8.77 (H295): the real pass of M8.73's every-stream refinement (beale/m873_all_streams.py, results/all_streams.md), with
Amendment 3's A2 (results/acceptance_rule.md): A2 may be met by the frozen a2_refined or by M8.75's slip-tolerant check
(beale/m875_slip_a2.py, variant lat_slide|ext, mark 3.0).

Nothing is fitted here: M8.73's gain thresholds (data/derived/all_streams/thresholds.json, K = 3,000 and K = all) and M8.67's
K = 3,000 shortlist cutoffs (data/derived/longer_shortlist/frozen.json) are used unchanged. No new null is drawn.

Real pass. Every English-group document of the pass's ten sources (beale.m874_slip_scan.real_docs, the K = all family that
M8.73's thresholds were charged for: 10,750 for B3, 10,004 for B1 part 2), streams rebuilt exactly as M8.74's real pass rebuilt
them (m874_slip_scan.real_streams). Per document and target, beale.m873_all_streams.stream_rows: every distinct stream scanned
and its best scan start refined (m = 1, drift_refine defaults). Degenerate streams (scan z exactly 0.0: a single full start, sd 0)
are dropped before the document statistic is taken, as in M8.74's report. Document statistic: the largest refinement gain over the
kept streams. Flag:
  K = all    gain >= M8.73's K = all threshold;
  K = 3,000  the document's stored best scan z (M8.67's candidates()) >= M8.67's K = 3,000 cutoff, and gain >= M8.73's K = 3,000
             threshold;
  scan route recomputed scan z >= 7.0 in any kept stream (M8.57's rule; its real pass flagged nothing).
A flag goes to A2 on the flagged stream by both routes (frozen a2_refined; M8.75's check at its frozen mark); A2 is met by either.
The top 5 documents per target (K = all ranking) get both A2 routes descriptively, whether flagged or not.

    .venv/bin/python -I beale/m877_all_streams_real.py smoke                                  # shuffled ciphers only, scratch output
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m877_all_streams_real.py real --worker 0 --of 2
    .venv/bin/python -I beale/m877_all_streams_real.py tally                                  # flags and top 5 -> tally.json
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m877_all_streams_real.py a2                 # A2 by both routes -> a2.json
    .venv/bin/python -I beale/m877_all_streams_real.py report                                 # -> results/all_streams_real.json

Imports (never edits) beale.m873_all_streams, beale.m874_slip_scan, beale.m875_slip_a2, beale.m869_start_rule,
beale.m867_longer_shortlist, beale.m857_period_planted, beale.drift_refine. Writes only data/derived/all_streams_real/ and
results/all_streams_real.json.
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
from beale import m873_all_streams as M73  # noqa: E402
from beale import m874_slip_scan as M74  # noqa: E402

OUT = Path(os.environ.get("M877_OUT", ROOT / "data/derived/all_streams_real"))
TALLY, A2F = OUT / "tally.json", OUT / "a2.json"
TARGETS = M57.TARGETS
KS = M73.KS
Z_HIT = M57.Z_HIT
A2_SEED = 2026120877
TOP = 5
jl_read, now = M57.jl_read, M69.now


def frozen_inputs():
    thr = json.loads(M73.THR_F.read_text())
    ls = json.loads((ROOT / "data/derived/longer_shortlist/frozen.json").read_text())
    s75 = json.loads((ROOT / "data/derived/slip_a2/frozen.json").read_text())
    return {"m873_thresholds_frozen_at": thr["frozen_at"],
            "gain_threshold": {t: {K: thr["targets"][t]["thr"][K]["threshold"] for K in KS} for t in TARGETS},
            "family_size": {t: {K: thr["targets"][t]["thr"][K]["family_size"] for K in KS} for t in TARGETS},
            "k3000_cutoff_stored_z": {t: ls["shortlist_cutoff_z_by_K"][t]["3000"] for t in TARGETS},
            "m875_variant": s75["chosen"], "m875_marks": s75["marks"], "m875_frozen_at": s75["frozen_at"], "z_hit": Z_HIT}


# ------------------------------------------------------------------------------------------------ real pass
def score_doc(S, T, cps):
    return {t: M73.stream_rows(S, T[t], cps[t]) for t in TARGETS}


def cmd_real(args):
    from beale import drift_refine as DR
    OUT.mkdir(parents=True, exist_ok=True)
    T = DR.targets()
    cps = {t: DR.Cipher(T[t]) for t in TARGETS}
    docs = M74.real_docs()
    mine = [d for i, d in enumerate(docs) if i % args.of == args.worker]
    f_out = OUT / f"real_w{args.worker}.jsonl"
    done = {(r["source"], r["id"], r.get("n_words")) for w in range(args.of) for r in jl_read(OUT / f"real_w{w}.jsonl")}
    log = open(OUT / f"run_real_w{args.worker}.log", "a")
    log.write(f"{now()} real worker {args.worker} start: {len(mine)} docs mine, {len(done)} rows done overall\n")
    log.flush()
    n, t0 = 0, time.time()
    for d in mine:
        if (d["source"], d["id"], d["n_words"]) in done:
            continue
        if (OUT / "STOP").exists():
            log.write(f"{now()} STOP\n")
            return 3
        try:
            S = M74.real_streams(d)
            row = {"source": d["source"], "id": d["id"], "n_words": d["n_words"], "stream_len": {k: int(len(v)) for k, v in S.items()},
                   "targets": score_doc(S, T, cps)}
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


def real_rows(of=2):
    d = {}
    for w in range(of):
        for r in jl_read(OUT / f"real_w{w}.jsonl"):
            d[(r["source"], r["id"], r.get("n_words"))] = r
    return list(d.values())


def stored_best_z():
    """(source, id, n_words) -> per target the stored best scan z over quad, quad_hs, quad_eol, read from each document's own stored
    result row (the rows M8.67's candidates() ranks for K = 3,000). Keyed with the word count because an id can carry several
    different members in a source (10,319 distinct ids for 10,667 distinct documents); identical duplicate rows give one key."""
    out = {}
    for src in M57.POOL:
        for r in jl_read(M57.PC / src / "results.jsonl"):
            if M57.doc_group(r) != "english":
                continue
            k = (src, r["id"], r.get("n_words"))
            for t in TARGETS:
                b = [v["z"] for st in ("quad", "quad_hs", "quad_eol") if (v := (r.get(st) or {}).get(t))]
                if b:
                    out.setdefault(k, {})
                    out[k][t] = max(out[k].get(t, -1e9), max(b))
    return out


def doc_entry(r, t, fi, zst):
    per = r["targets"][t]
    ok = {s: v for s, v in per.items() if v["z_scan"] != 0.0}
    if not ok:
        return None
    s_best = max(ok, key=lambda s: ok[s]["gain"])
    g = ok[s_best]["gain"]
    z_stored = zst.get((r["source"], r["id"], r["n_words"]), {}).get(t)
    in3000 = bool(z_stored is not None and z_stored >= fi["k3000_cutoff_stored_z"][t])
    z_rec = max(v["z_scan"] for v in ok.values())
    thr = fi["gain_threshold"][t]
    return {"source": r["source"], "id": r["id"], "n_words": r["n_words"], "gain": g, "stream": s_best, "start0": ok[s_best]["start"],
            "slips": ok[s_best]["slips"], "z_scan_stream": ok[s_best]["z_scan"], "z_doc_recomputed": z_rec, "z_doc_stored": z_stored,
            "in_k3000": in3000, "stream_len": r.get("stream_len", {}).get(s_best),
            "flag_all": bool(g >= thr["all"]), "flag_3000": bool(in3000 and g >= thr["3000"]), "flag_scan": bool(z_rec >= Z_HIT),
            "gains": {s: v["gain"] for s, v in per.items()}, "dropped": sorted(set(per) - set(ok))}


def cmd_tally(args):
    fi = frozen_inputs()
    rows = real_rows(args.of)
    zst = stored_best_z()
    res = {"written": now(), "frozen_inputs": fi, "n_rows": len(rows), "errors": [r for r in rows if "error" in r], "targets": {}}
    for t in TARGETS:
        E, n_drop, undropped = [], 0, []
        for r in rows:
            if "targets" not in r:
                continue
            per = r["targets"][t]
            n_drop += sum(1 for v in per.values() if v["z_scan"] == 0.0)
            gmax_all = max(v["gain"] for v in per.values())
            if gmax_all >= min(fi["gain_threshold"][t].values()) and any(v["z_scan"] == 0.0 and v["gain"] == gmax_all for v in per.values()):
                undropped.append({"source": r["source"], "id": r["id"], "n_words": r["n_words"], "gain_undropped": gmax_all,
                                  "degenerate_streams": sorted(s for s, v in per.items() if v["z_scan"] == 0.0)})
            e = doc_entry(r, t, fi, zst)
            if e is not None:
                E.append(e)
        E.sort(key=lambda e: -e["gain"])
        k3 = [e for e in E if e["in_k3000"]]
        zdiff = [abs(e["z_doc_recomputed"] - e["z_doc_stored"]) for e in E if e["z_doc_stored"] is not None]
        res["targets"][t] = {
            "n_docs_scored": len(E), "n_in_k3000": len(k3), "n_streams_dropped_degenerate": n_drop,
            "n_without_stored_z": sum(1 for e in E if e["z_doc_stored"] is None),
            "stored_vs_recomputed_z": {"n": len(zdiff), "max_abs_diff": round(max(zdiff), 4) if zdiff else None,
                                       "n_over_0.01": sum(1 for x in zdiff if x > 0.01)},
            "thresholds": fi["gain_threshold"][t],
            "n_flag_all": sum(e["flag_all"] for e in E), "n_flag_3000": sum(e["flag_3000"] for e in E),
            "n_flag_scan": sum(e["flag_scan"] for e in E),
            "flagged": [e for e in E if e["flag_all"] or e["flag_3000"] or e["flag_scan"]],
            "undropped_crossings_from_degenerate_streams": undropped,
            "top5_all": E[:TOP], "top5_k3000": k3[:TOP],
            "top5_four_corpora": [e for e in E if e["source"] in M57.CORPORA][:TOP],
            "n_docs_four_corpora": sum(1 for e in E if e["source"] in M57.CORPORA),
            "gain_quantiles": {q: round(float(np.quantile([e["gain"] for e in E], float(q))), 3) for q in ("0.5", "0.95", "0.99")},
            "max_gain_by_source": {s: max(e["gain"] for e in E if e["source"] == s) for s in sorted({e["source"] for e in E})},
            "n_by_source": {s: sum(1 for e in E if e["source"] == s) for s in sorted({e["source"] for e in E})},
        }
    TALLY.write_text(json.dumps(res, indent=1))
    for t in TARGETS:
        x = res["targets"][t]
        print(t, {k: x[k] for k in ("n_docs_scored", "n_in_k3000", "n_streams_dropped_degenerate", "n_flag_all", "n_flag_3000", "n_flag_scan")},
              x["stored_vs_recomputed_z"])
        for e in x["top5_all"]:
            print("  ", e["source"], e["id"], e["gain"], e["stream"], e["in_k3000"], e["z_doc_stored"])
    return 0


# ------------------------------------------------------------------------------------------------ A2 by both routes
def a2_both(W, c, ti, k, fi, t):
    from beale import m875_slip_a2 as M75
    from beale.blind_challenge import a2_refined
    W = np.ascontiguousarray(W, np.int64)
    c = np.asarray(c, np.int64)
    fz = a2_refined(W, c, seed=[A2_SEED, 1, ti, k])
    ch = M75.check(W, c, [A2_SEED, 2, ti, k])[fi["m875_variant"]]
    p_fz, p_ch = M57.a2_ok(fz), M75.passes(ch, fi["m875_marks"][t])
    return {"frozen_a2": fz, "frozen_a2_pass": bool(p_fz), "check": ch, "check_min_z": M75.stat_min(ch), "check_pass": bool(p_ch),
            "a2_either": bool(p_fz or p_ch)}


def cmd_a2(args):
    from beale import drift_refine as DR
    tl = json.loads(TALLY.read_text())
    fi = frozen_inputs()
    T = DR.targets()
    docs = {(d["source"], d["id"], d["n_words"]): d for d in M74.real_docs()}
    out = {"run_at": now(), "seed": A2_SEED, "targets": {}}
    for ti, t in enumerate(TARGETS):
        x = tl["targets"][t]
        sel, seen = [], set()
        for role, L in (("flagged", x["flagged"]), ("top5_all", x["top5_all"]), ("top5_k3000", x["top5_k3000"])):
            for e in L:
                key = (e["source"], e["id"], e["n_words"])
                if key not in seen:
                    seen.add(key)
                    sel.append((role, e))
        rows = []
        for k, (role, e) in enumerate(sel):
            S = M74.real_streams(docs[(e["source"], e["id"], e["n_words"])])
            W = S[e["stream"]]
            r = {"role": role, "source": e["source"], "id": e["id"], "stream": e["stream"], "gain": e["gain"],
                 "flag_all": e["flag_all"], "flag_3000": e["flag_3000"], "flag_scan": e["flag_scan"], **a2_both(W, T[t], ti, k, fi, t)}
            rows.append(r)
            print(t, role, e["source"], e["id"], e["gain"], e["stream"], "frozen", [h["z_heldout"] for h in r["frozen_a2"]],
                  "check", r["check_min_z"], "either", r["a2_either"], flush=True)
        out["targets"][t] = rows
    A2F.write_text(json.dumps(out, indent=1))
    return 0


def cmd_report(args):
    res = {"written": now(), "module": "beale/m877_all_streams_real.py", "frozen_inputs": frozen_inputs()}
    if TALLY.exists():
        res["tally"] = json.loads(TALLY.read_text())
    if A2F.exists():
        res["a2"] = json.loads(A2F.read_text())
    res["planted_power_m876"] = {"B3": {"claim_doi_K_all_either": 0.650, "band": "evidence against"},
                                 "B1_part2": {"claim_doi_K_all_either": 0.166, "band": "too weak to decide"},
                                 "source": "results/reband_a2.md (M8.76), M8.73 K = all, A2 by either route"}
    (ROOT / "results/all_streams_real.json").write_text(json.dumps(res, indent=1))
    return 0


# ------------------------------------------------------------------------------------------------ smoke test (shuffled ciphers only)
def cmd_smoke(args):
    """Runs the pipeline on 6 documents with each target's numbers permuted (never the real order); output to $TMPDIR only."""
    from beale import drift_refine as DR
    T = DR.targets()
    Tp = {t: np.random.default_rng([A2_SEED, 99, i]).permutation(T[t]) for i, t in enumerate(TARGETS)}
    cps = {t: DR.Cipher(Tp[t]) for t in TARGETS}
    docs = M74.real_docs()
    fi = frozen_inputs()
    t0 = time.time()
    for d in docs[::max(1, len(docs) // 6)][:6]:
        S = M74.real_streams(d)
        sr = score_doc(S, Tp, cps)
        print(d["source"], d["id"], d["n_words"], {t: {s: (v["z_scan"], v["gain"]) for s, v in sr[t].items()} for t in TARGETS}, f"{time.time() - t0:.1f}s")
    S = M74.real_streams(docs[0])
    t1 = time.time()
    r = a2_both(S["h1"], Tp["B3"], 0, 0, fi, "B3")
    print("a2 smoke", r["frozen_a2_pass"], r["check_min_z"], f"{time.time() - t1:.1f}s")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["smoke", "real", "tally", "a2", "report"])
    ap.add_argument("--worker", type=int, default=0)
    ap.add_argument("--of", type=int, default=2)
    a = ap.parse_args(argv)
    return globals()["cmd_" + a.stage](a)


if __name__ == "__main__":
    sys.exit(main() or 0)
