"""M8.67 (H285): the period-corpora pass re-refined from a longer shortlist (K = 3,000, and all English documents).

The pass refined the top K = 300 documents per target by scan z (beale.period_corpora.refine). M8.57 (results/period_planted.md)
found that this shortlist, not the scan or the refinement, limits the power to flag slipped B3- and B1-part-2-shaped keys.
This workstream (a) re-derives the power table from M8.57's stored planted trials under a longer shortlist and its higher
family-wise gain threshold (nothing is re-planted: each stored trial row carries the document's best scan z, its best
stream, the global best start, the refinement gain and the A2 halves), (b) states the claim ceiling from rule A2, and
(c) after freezing and committing, refines the real ciphers' candidates ranked 301..K and applies the new threshold.

    .venv/bin/python beale/m867_longer_shortlist.py freeze          # thresholds, cutoffs, power table -> frozen.json (no real cipher scored)
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m867_longer_shortlist.py real --worker 0 --of 2 --k 3000   # resumable
    .venv/bin/python beale/m867_longer_shortlist.py report          # merge + results/longer_shortlist.{md,json}-ready numbers

Imports (never edits) beale.m857_period_planted, beale.period_corpora, beale.drift_refine, beale.stats. Writes only
data/derived/longer_shortlist/ and results/longer_shortlist.{md,json}.
"""
import argparse
import json
import os
import sys
import time
import zipfile
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from beale import m857_period_planted as M57  # noqa: E402

OUT = Path(os.environ.get("M867_OUT", ROOT / "data/derived/longer_shortlist"))
FROZEN = OUT / "frozen.json"
PC = M57.PC
CORPORA, TARGETS, SLIPS = M57.CORPORA, M57.TARGETS, M57.SLIPS
POOL = M57.POOL
ALPHA = 0.01
K_PRIMARY = 3000
KS = (300, 1000, 3000, "all")
WINDOW = M57.WINDOW
jl_read, prop, band, wilson = M57.jl_read, M57.prop, M57.band, M57.wilson


def now():
    return datetime.now().isoformat(timespec="seconds")


# ------------------------------------------------------------------------------------------------ the real pass's candidate lists
def candidates():
    """Per target, every English-group stored result row's best stream (as beale.period_corpora.refine builds them), sorted by scan z."""
    cands = {t: [] for t in TARGETS}
    kinds = {}
    for src in POOL:
        thr = json.loads((PC / src / "thresholds.json").read_text()) if (PC / src / "thresholds.json").exists() else {}
        kinds[src] = thr.get("kind", "tei")
        for r in jl_read(PC / src / "results.jsonl"):
            if M57.doc_group(r) != "english":
                continue
            for t in TARGETS:
                best = None
                for stat in ("quad", "quad_hs", "quad_eol"):
                    v = (r.get(stat) or {}).get(t)
                    if v and (best is None or v["z"] > best["z_scan"]):
                        best = {"source": src, "id": r["id"], "target": t, "stat": stat, "start": v["start"], "z_scan": v["z"], "mean": v["mean"],
                                "sd": v["sd"], "n_words": r.get({"quad": "n_words", "quad_hs": "n_words_hs", "quad_eol": "n_words_eol"}[stat])}
                if best:
                    cands[t].append(best)
    for t in TARGETS:
        cands[t].sort(key=lambda c: -c["z_scan"])
    return cands, kinds


def thresholds(n_docs):
    from beale import drift_refine as DR
    cal = json.loads(DR.CAL_PATH.read_text())
    out = {}
    for t in TARGETS:
        tm = cal["null"]["targets"][t]["tail_zconst_ge_3.5"]
        out[t] = {str(K if K != "all" else "all"): round(float(DR.tail_threshold(tm, n_docs[t] if K == "all" else K, ALPHA)), 3) for K in KS}
    return out


# ------------------------------------------------------------------------------------------------ power from the stored plants
def derive(rows, t, cutoff, thr):
    """Re-apply M8.57's flag and claim rules with another shortlist cutoff and gain threshold. cutoff None = no cutoff (all English documents).
    The stored gain is the refinement gain from the in-window best start, which is the pass's start whenever the global best start is in the window."""
    out = []
    for r in rows:
        short = bool(r["cand_stream"] == r["conv"] and abs(r["global_start_off"]) <= WINDOW and (cutoff is None or r["z_scan_doc"] >= cutoff))
        f_ref = bool(short and r["gain"] >= thr)
        f_scan = bool(r["flag_scan"])
        if f_ref:
            assert r["gain"] >= M57.json.loads((PC / "refine.json").read_text())["lists"][f"english|{t}"]["gain_threshold_a0.01"] and "a2_ref" in r
        a2s = M57.a2_ok(r.get("a2_scan")) if f_scan else False
        a2r = M57.a2_ok(r.get("a2_ref")) if f_ref else False
        tag = bool((f_scan and a2s and r.get("ioc_scan") is not None and r["ioc_scan"] <= M57.IOC_MAX) or
                   (f_ref and a2r and r.get("ioc_ref") is not None and r["ioc_ref"] <= M57.IOC_MAX))
        out.append({"corpus": r["corpus"], "slip": r["slip"], "plain": r["plain"], "conv": r["conv"], "n_words": r["n_words"],
                    "flag_scan": f_scan, "flag_ref": f_ref, "flagged": bool(f_scan or f_ref), "claimed": bool((f_scan and a2s) or (f_ref and a2r)),
                    "claimed_tag": tag})
    return out


def cell(rows):
    n = len(rows)
    nf = sum(r["flagged"] for r in rows)
    nc = sum(r["claimed"] for r in rows)
    c = {"n": n, "flag": prop(nf, n), "claim": prop(nc, n), "a2_miss": prop(nf - nc, nf) if nf else prop(0, 0),
         "scan_only": prop(sum(r["flag_scan"] for r in rows), n), "refine_route": prop(sum(r["flag_ref"] for r in rows), n),
         "claim_tag": prop(sum(r["claimed_tag"] for r in rows), n)}
    c["band_claim"] = band(c["claim"]["p"]) if n else None
    c["band_claim_lower"] = band(c["claim"]["wilson"][0]) if n else None
    return c


def power_tables(cut, thr):
    """cut[t][K], thr[t][K] -> tables[K][t][slip][corpus or 'all']."""
    trials = [r for r in jl_read(M57.TRIALS) if "flagged" in r]
    assert len(trials) == 7200, len(trials)
    tabs = {}
    for K in KS:
        k = str(K)
        tabs[k] = {}
        for t in TARGETS:
            rows_t = [r for r in trials if r["target"] == t]
            d = derive(rows_t, t, cut[t][k], thr[t][k])
            tabs[k][t] = {}
            for sk, _ in SLIPS:
                sel = [r for r in d if r["slip"] == sk]
                tabs[k][t][sk] = {"all": cell(sel), **{c: cell([r for r in sel if r["corpus"] == c]) for c in CORPORA},
                                  "plain": {p: cell([r for r in sel if r["plain"] == p]) for p in ("prose", "names")},
                                  "length": {g: cell([r for r in sel if (r["n_words"] >= M57.LONG_HOST) == (g == "ge20k")]) for g in ("lt20k", "ge20k")}}
    return tabs, trials


def reproduce_m857(trials, cut, thr, ref_thr):
    """Gate: with M8.57's own cutoff and threshold the derivation must give M8.57's stored flagged and claimed for every trial."""
    bad = 0
    for t in TARGETS:
        rows = [r for r in trials if r["target"] == t]
        d = derive(rows, t, cut[t]["300"], ref_thr[t])
        for a, b in zip(rows, d):
            bad += (a["flagged"] != b["flagged"]) or (a["claimed"] != b["claimed"]) or (a["claimed_tag"] != b["claimed_tag"])
    return bad


def cmd_freeze(args):
    if FROZEN.exists() and not args.force:
        sys.exit(f"{FROZEN} exists; not overwritten")
    if list(OUT.glob("real_w*.jsonl")):
        sys.exit("real-pass rows exist: the design cannot be re-frozen")
    OUT.mkdir(parents=True, exist_ok=True)
    cands, kinds = candidates()
    n_docs = {t: len(cands[t]) for t in TARGETS}
    ref = json.loads((PC / "refine.json").read_text())
    for t in TARGETS:
        assert n_docs[t] == ref["lists"][f"english|{t}"]["n_docs"]
    thr = thresholds(n_docs)
    ref_thr = {t: ref["lists"][f"english|{t}"]["gain_threshold_a0.01"] for t in TARGETS}
    assert all(abs(thr[t]["300"] - ref_thr[t]) < 1e-3 for t in TARGETS), (thr, ref_thr)
    cut = {t: {str(K): (None if K == "all" else cands[t][K - 1]["z_scan"]) for K in KS} for t in TARGETS}
    trials = [r for r in jl_read(M57.TRIALS) if "flagged" in r]
    bad = reproduce_m857(trials, cut, thr, ref_thr)
    assert bad == 0, f"{bad} trial(s) differ from M8.57's stored flags"
    tabs, _ = power_tables(cut, thr)
    fz = {"frozen_at": now(), "module": "beale/m867_longer_shortlist.py", "m857_rows_reproduced": len(trials), "m857_mismatches": bad,
          "alpha_family_wise": ALPHA, "K_primary": K_PRIMARY, "K_values": [str(k) for k in KS], "n_english_docs": n_docs,
          "gain_threshold_by_K": thr, "shortlist_cutoff_z_by_K": cut, "power_by_K": tabs,
          "real_pass_rule": {"candidates": "English-group stored rows of the 10 sources, best stream per row, ranked by scan z (period_corpora.refine's list)",
                             "refine": "drift_refine.refine_batch from the stored start, pen = DEFAULTS, summarize against the stored mean and sd",
                             "flag": f"gain >= gain_threshold_by_K[target]['{K_PRIMARY}'] for ranks 1..{K_PRIMARY}; secondary: the 'all' threshold over all ranks",
                             "member_matching": "ids shared by several members of one source are matched by word count (a deviation from refine(), which kept the last member)",
                             "any_flag": "goes through acceptance rule A1-A7 in full; reported to the coordinator, run stopped"}}
    FROZEN.write_text(json.dumps(fz, indent=1))
    print("frozen", FROZEN)
    print("gain thresholds", thr)
    print("cutoffs", cut)
    for K in KS:
        for t in TARGETS:
            print(K, t, {sk: (tabs[str(K)][t][sk]["all"]["flag"]["p"], tabs[str(K)][t][sk]["all"]["claim"]["p"]) for sk, _ in SLIPS})
    return 0


# ------------------------------------------------------------------------------------------------ the real pass
_IDX = {}


def members(src, kind, doc_id):
    """Raw texts of every member of the source that carries this id, in the order beale.period_corpora.iter_docs yields them."""
    from beale import period_corpora as PCm
    if kind != "tei":
        if src not in _IDX:
            d = {}
            for i, raw in PCm.iter_docs(ROOT / (PC / src / "path.txt").read_text().strip(), kind):
                d.setdefault(i, []).append(raw)
            _IDX[src] = d
        return _IDX[src].get(doc_id, [])
    if src not in _IDX:
        p = ROOT / (PC / src / "path.txt").read_text().strip()
        files = [p] if p.is_file() else sorted(x for x in p.rglob("*") if x.is_file())
        idx = {}
        for f in files:
            if f.name.endswith(".part"):
                continue
            if f.suffix == ".zip":
                with zipfile.ZipFile(f) as z:
                    for nm in sorted(z.namelist()):
                        if nm.lower().endswith(".xml") and not nm.endswith("/"):
                            idx.setdefault(Path(nm).name.split(".")[0], []).append((str(f), nm))
            elif f.suffix.lower() == ".xml":
                idx.setdefault(f.stem.split(".")[0], []).append((str(f), None))
        _IDX[src] = idx
    out = []
    for f, nm in _IDX[src].get(doc_id, []):
        out.append(Path(f).read_text(encoding="utf-8", errors="replace") if nm is None else zipfile.ZipFile(f).read(nm).decode("utf-8", errors="replace"))
    return out


def ckey(c):
    return f"{c['source']}|{c['id']}|{c['target']}|{c['stat']}|{c['start']}|{c['n_words']}"


def cmd_real(args):
    from beale import drift_refine as DR
    from beale import period_corpora as PCm
    from beale.m6_keysearch import word_initials
    fz = json.loads(FROZEN.read_text())          # the freeze must exist and be committed before this runs
    cands, kinds = candidates()
    T = DR.targets()
    K = args.k if args.k else max(len(v) for v in cands.values())
    sel = []
    for t in TARGETS:
        for rank, c in enumerate(cands[t][:K], 1):
            sel.append({**c, "rank": rank})
    sel.sort(key=lambda c: (c["source"], c["id"], c["target"]))
    mine = [c for i, c in enumerate(sel) if i % args.of == args.worker]
    f_out = OUT / f"real_w{args.worker}.jsonl"
    done = {r["key"] for w in range(args.of) for r in jl_read(OUT / f"real_w{w}.jsonl")}
    log = open(OUT / f"run_w{args.worker}.log", "a")
    cps = {t: DR.Cipher(T[t]) for t in TARGETS}
    n = 0
    t0 = time.time()
    last = None
    for c in mine:
        if ckey(c) in done:
            continue
        if (OUT / "STOP").exists():
            log.write(f"{now()} STOP\n")
            log.flush()
            return 3
        t1 = time.time()
        try:
            eol = "split" if c["stat"] == "quad_eol" else "join"
            mem = members(c["source"], kinds[c["source"]], c["id"])
            W, matched = None, False
            for raw in mem:
                text = PCm.prepare(raw, kinds[c["source"]], eol, units=False)[0]
                W = np.ascontiguousarray(word_initials(text, c["stat"] != "quad"), np.int64)
                if c["n_words"] and len(W) == c["n_words"]:
                    matched = True
                    break
            if W is None:
                raise RuntimeError("no member")
            cp = cps[c["target"]]
            o, profs = DR.refine_batch(W, cp, [c["start"] - 1], pen=DR.DEFAULTS["pen"])
            sm = DR.summarise(W, cp, c["start"] - 1, o[0], profs[0], DR.DEFAULTS["pen"], c["mean"], c["sd"])  # us-english: ok (identifier)
            row = {"key": ckey(c), "source": c["source"], "id": c["id"], "target": c["target"], "stat": c["stat"], "start": c["start"], "rank": c["rank"],
                   "z_scan": c["z_scan"], "n_words_now": int(len(W)), "n_words_scan": c["n_words"], "n_members": len(mem), "matched": matched,
                   "gain": round(sm["gain"], 3), "z_ref": round(sm["z_ref"], 3), "slips": sm["slips"], "decode": sm["decode"][:100]}
        except Exception as ex:
            row = {"key": ckey(c), "source": c["source"], "id": c["id"], "target": c["target"], "rank": c["rank"], "error": repr(ex)[:300]}
        with open(f_out, "a") as f:
            f.write(json.dumps(row) + "\n")
        n += 1
        if n % 50 == 0:
            log.write(f"{now()} worker {args.worker}: {n} rows this session, last rank {c['rank']} {c['target']} {c['source']}/{c['id']}, {time.time() - t0:.0f}s\n")
            log.flush()
    log.write(f"{now()} worker {args.worker} done, {n} rows in {time.time() - t0:.0f}s\n")
    return 0


# ------------------------------------------------------------------------------------------------ report numbers
def cmd_report(args):
    fz = json.loads(FROZEN.read_text())
    rows = [r for w in range(args.of) for r in jl_read(OUT / f"real_w{w}.jsonl")]
    ok = {}
    for r in rows:
        ok[r["key"]] = r
    rows = list(ok.values())
    res = {"written": now(), "frozen": fz["frozen_at"], "n_rows": len(rows), "errors": [r for r in rows if "error" in r][:5],
           "n_errors": sum("error" in r for r in rows), "real": {}}
    ref = json.loads((PC / "refine.json").read_text())
    for t in TARGETS:
        allr = [r for r in rows if r["target"] == t and "gain" in r]
        degenerate = [r for r in allr if r["z_scan"] == 0.0]    # one scan start, sd 0: the gain divides by ~0 (stored pass: n_starts 1); not candidates
        R = sorted((r for r in allr if r["z_scan"] != 0.0), key=lambda r: r["rank"])
        thr = fz["gain_threshold_by_K"][t]
        info = {"degenerate_rows_excluded": [{k: r[k] for k in ("source", "id", "stat", "rank", "gain")} for r in degenerate], "n_refined": len(R), "max_rank": max((r["rank"] for r in R), default=0),
                "unmatched_members": sum(1 for r in R if r["n_members"] > 1 and not r["matched"]),
                "word_count_mismatches": sum(1 for r in R if r["n_words_scan"] and r["n_words_now"] != r["n_words_scan"]),
                "shared_id_rows": sum(1 for r in R if r["n_members"] > 1)}
        for K in ("300", "1000", "3000", "all"):
            lim = 10 ** 9 if K == "all" else int(K)
            sub = [r for r in R if r["rank"] <= lim]
            info[f"K{K}"] = {"n": len(sub), "threshold": thr[K], "n_flagged": sum(r["gain"] >= thr[K] for r in sub),
                             "max_gain": max((r["gain"] for r in sub), default=None),
                             "top": sorted(({k: r[k] for k in ("source", "id", "stat", "rank", "z_scan", "gain", "slips")} for r in sub), key=lambda x: -x["gain"])[:5]}
        r301 = [r for r in R if 300 < r["rank"] <= 3000]
        info["ranks_301_3000"] = {"n": len(r301), "max_gain": max((r["gain"] for r in r301), default=None),
                                  "n_ge_K300_threshold": sum(r["gain"] >= thr["300"] for r in r301)}
        # reproduce the stored pass on the rows of single-member ids (for shared ids the stored pass refined the wrong member)
        st = {(x["source"], x["id"], x["start"], x["stat"]): x["gain"] for x in ref["lists"][f"english|{t}"]["rows"]}
        cmp_ = [(st[(r["source"], r["id"], r["start"], r["stat"])], r["gain"]) for r in R
                if (r["source"], r["id"], r["start"], r["stat"]) in st and r["n_members"] == 1]
        info["reproduces_stored_top_rows"] = {"n": len(cmp_), "max_abs_diff": max((abs(a - b) for a, b in cmp_), default=None)}
        sh = [(st[(r["source"], r["id"], r["start"], r["stat"])], r["gain"]) for r in R if (r["source"], r["id"], r["start"], r["stat"]) in st and r["n_members"] > 1]
        info["stored_rows_of_shared_ids"] = {"n": len(sh), "max_stored_gain": max((a for a, _ in sh), default=None), "max_gain_matched_member": max((b for _, b in sh), default=None)}
        res["real"][t] = info
    out = ROOT / "results/longer_shortlist.json"
    keep = {"module": fz["module"], "frozen_at": fz["frozen_at"], "alpha_family_wise": ALPHA, "n_english_docs": fz["n_english_docs"],
            "gain_threshold_by_K": fz["gain_threshold_by_K"], "shortlist_cutoff_z_by_K": fz["shortlist_cutoff_z_by_K"], "power_by_K": fz["power_by_K"], **res}
    out.write_text(json.dumps(keep, indent=1))
    print(json.dumps(res["real"], indent=1)[:6000])
    print("rows", res["n_rows"], "errors", res["n_errors"])
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["freeze", "real", "report"])
    ap.add_argument("--worker", type=int, default=0)
    ap.add_argument("--of", type=int, default=2)
    ap.add_argument("--k", type=int, default=K_PRIMARY, help="real: rank limit per target (0 = every English document)")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    return {"freeze": cmd_freeze, "real": cmd_real, "report": cmd_report}[a.stage](a)


if __name__ == "__main__":
    sys.exit(main() or 0)
