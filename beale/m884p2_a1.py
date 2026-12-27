"""M8.84 phase 2, part B (ledger H302): the 55 A1 second scans (Virginia-subject books of 1823-1885).

The files are fetched by beale/m884p2_fetch.sh (approved 2026-12-13, 55 files, 36,311,329 bytes, tier A1 rows of
data/raw/clean_bulk.planned_manifest.tsv). The whole part runs from beale/m884p2_chain.sh. Python that reads the
downloads runs with -I:

    .venv/bin/python -I beale/m884p2_a1.py measure            # OCR of each second scan against its bulk twin(s)
    .venv/bin/python -I beale/m884p2_a1.py null --part i/n    # order-shuffled ciphers on the 55 texts
    .venv/bin/python -I beale/m884p2_a1.py controls --part i/n  # planted keys at each text's measured OCR rate
    .venv/bin/python -I beale/m884p2_a1.py freeze             # thresholds + control power -> b/frozen_b.json
    .venv/bin/python -I beale/m884p2_a1.py scan               # the real ciphers (refuses before the freeze commit)
    .venv/bin/python -I beale/m884p2_a1.py report             # results/clean_bulk.json, key "part_b"

The plan (FROZEN_B_PLAN) was committed with part A's report, before any file was fetched. Every step resumes;
`touch data/derived/clean_bulk/STOP` stops a worker after its current unit.
"""
import argparse
import collections
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

RAWD = ROOT / "data/raw/clean_bulk"
PLANNED = ROOT / "data/raw/clean_bulk.planned_manifest.tsv"
MANIFEST = ROOT / "data/raw/clean_bulk.manifest.tsv"
DER = ROOT / "data/derived/clean_bulk"
B = DER / "b"
RUNLOG = DER / "run.log"
STOP = DER / "STOP"
FROZEN_B = B / "frozen_b.json"
RES_JSON = ROOT / "results/clean_bulk.json"

TARGETS = ("B3", "B1_part2")
CELLS = [f"{s}|{cv}|{t}" for t in TARGETS for s in ("quad", "gain") for cv in ("h1", "hs")] + \
        [f"ocr|both|{t}" for t in TARGETS] + [f"rz|hs|{t}" for t in TARGETS]

FROZEN_B_PLAN = {
    "workstream": "M8.84 phase 2, part B",
    "ledger": "H302",
    "approval": "approved 2026-12-13: tier A1 rows, 55 files, 36,311,329 bytes",
    "texts": "the 55 A1 _djvu.txt files, cleaned as the Library of Congress books (m833_bulk_books.clean_text('loc', raw)); "
             "a file that serves two bulk books is one text",
    "ocr_measure": {
        "chosen_before_fetch": True,
        "per_text": "M8.33's lexicon measure (m833_bulk_books.quality: share of tokens of 3+ letters in the project lexicon) on the "
                    "second scan and on its bulk twin, same cleaning; the second scan is cleaner when its share is higher",
        "pair_rate": "M8.71's two-scan method on the pair: edition_drift.align_pair(second scan, bulk twin); when at least 70% of the "
                     "second scan's body words lie in aligned runs under both conventions and the body has 2,000+ words, "
                     "m833_bulk_books.ocr_windows (seed 20261213) on the hs alignment -> window_rates -> rates_from_counts: "
                     "pair rate r_pair, its event mix and wrong-initial rate g (both scans' errors together)",
        "rate_for_controls": "r_pair itself (an upper bound on the second scan's own rate, since the pair rate counts both scans' "
                             "errors; M8.71's own rule would halve it); where the pair does not align, the bulk twin's stratum "
                             "rates from data/derived/bulk_books/ocr_rates.json",
        "a2_rule": "tier A2 is not approved: if A1 shows cleaner OCR, the report says so and stops",
    },
    "cells": CELLS,
    "cells_note": "quad: sliding quadgram z at every start (m6 slide_scores, gutenberg_scan._stats); gain: drift_refine "
                  "refinement of the text's top 3 starts (texts of 20,000+ words); ocr: M8.8's OCR matcher z_ref on the top 3 "
                  "starts, both conventions pooled into one cell (texts of 5,000+ words); rz: the strided OCR matcher at stride 60 "
                  "(M8.63's matcher; m833_bulk_books.rz_scan, the numba path, hs, texts of 10,000+ words). Targets B3 and B1 "
                  "part 2 = B1[206:]; B1[207:] is scored in the real pass for the record against the B1[206:] thresholds",
    "alpha": {"family_wise": 0.01, "cells": len(CELLS), "per_cell": 0.01 / len(CELLS)},
    "family_K": "quad: starts of the 55 texts per convention; gain: 3 x texts of 20,000+ words; ocr: 3 x texts of 5,000+ words x 2 "
                "conventions; rz: the texts' windows at stride 60",
    "null": {
        "design": "order-shuffled real ciphers (same numbers, no key can fit) on each of the 55 texts",
        "reps": {"quad_gain_ocr": 16, "rz": 3},
        "seed": "numpy default_rng([20261213, text index, rep])",
    },
    "thresholds": {
        "quad": "period_corpora._fit on the pooled per-start null z histogram at alpha_cell over the family's starts; threshold = "
                "max(7.0, the larger of the Gaussian and exponential tail values) (acceptance rule A1 floor)",
        "gain": "drift_refine.tail_model above the null's 95th percentile, tail_threshold at alpha_cell over K",
        "ocr": "max(generalized Pareto bootstrap upper 95% above the 99th percentile, exponential tail above the 99th) at alpha_cell over K",
        "rz": "max(generalized Pareto bootstrap upper 95% above the 99th percentile, exponential tail above the 99.9th) at alpha_cell over K "
              "(M8.63's recipe)",
    },
    "controls": {
        "design": "per text, target and slip arm, 3 planted keys: the key is numbered on the text's own word stream (as the "
                  "printing Beale counted), the text is re-noised with newspapers.ocr_noise at its rate_for_controls (event mix "
                  "and g as measured), and the noised stream is scanned with every cell; prose plaintext (m833 plain_letters)",
        "numbering": "drift_refine.slipped_numbering at rate 0 (exact; then 1% of numbers off by one, as M8.33) and at Beale's "
                     "rate 0.062 (DOI_SLIP_RATE, SLIP_MIX); drift_refine.encode with the target's number weights",
        "key_convention": "h1 for even trials, hs for odd",
        "found": "a cell reaches its frozen threshold and the decode there is the planted message (at least 25% of letters): "
                 "quad at the text's best start; gain or ocr at one of its top 3 starts; rz at the best candidate whose decode "
                 "is the message",
        "seed": "numpy default_rng([20261214, text index, target index, slip arm, trial])",
        "power": "found / trials per target and slip arm, Wilson 95%; also per OCR third of the bulk twins",
    },
    "band_rule": "results/acceptance_rule.md C on the exact-arm power (>= 0.80 closed, 0.50-0.80 evidence against, < 0.50 too "
                 "weak), Beale-slip arm reported beside it; coverage: the 55 texts only",
    "stop_rule": "any real value at or above its frozen threshold goes through acceptance rule A2 (Amendment 3's slip-tolerant "
                 "check for slip-tolerant cells) and A4, is reported, and the workstream stops; nothing is called a find",
}


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def log(msg):
    DER.mkdir(parents=True, exist_ok=True)
    line = f"{now()} B {msg}"
    with open(RUNLOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(line, flush=True)


def jdump(obj, p, **kw):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".part")
    tmp.write_text(json.dumps(obj, default=lambda o: o.item() if hasattr(o, "item") else str(o), **kw))
    os.replace(tmp, p)


def jload(p, default=None):
    try:
        return json.loads(Path(p).read_text())
    except (OSError, ValueError):
        return default


def jsonl(p):
    out = []
    if Path(p).exists():
        for ln in open(p, encoding="utf-8"):
            try:
                out.append(json.loads(ln))
            except ValueError:
                pass
    return out


def append_jsonl(p, obj):
    with open(p, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n")


def part_of(items, part):
    if not part:
        return items
    i, n = (int(x) for x in part.split("/"))
    return items[i::n]


def wilson(k, n, z=1.959964):
    if n == 0:
        return [0.0, 1.0]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5 / d
    return [max(0.0, c - h), min(1.0, c + h)]


def band(p):
    return "closed" if p >= 0.80 else "evidence against" if p >= 0.50 else "too weak to decide"


# ======================================================================= texts
def units():
    """-> list of {i, ident, file, local, books: [book_key, ...], strata}. Only files with a verified .ok marker."""
    rows = [ln.rstrip("\n").split("\t") for ln in PLANNED.read_text().splitlines()]
    h = rows[0]
    rows = [dict(zip(h, r)) for r in rows[1:]]
    a1 = [r for r in rows if r["tier"] == "A1"]
    files = {}
    for r in a1:
        if r["url"]:
            files[r["clean_id"]] = {"ident": r["clean_id"], "file": r["filename"], "bytes": int(r["exact_size_bytes"]),
                                    "md5": r["md5"], "books": [], "strata": []}
    for r in a1:
        f = files.get(r["clean_id"])
        if f is not None:
            f["books"].append(r["book_key"])
            f["strata"].append(r["ocr_stratum"])
    out = []
    for i, (ident, f) in enumerate(sorted(files.items())):
        f["i"] = i
        f["local"] = str(RAWD / f["file"])
        out.append(f)
    return out


def text_of(u):
    from beale import m833_bulk_books as BB
    raw = Path(u["local"]).read_text(encoding="utf-8", errors="replace")
    return BB.clean_text("loc", raw)[0]


def arrays(text):
    from beale.m6_keysearch import word_initials
    return {"h1": np.ascontiguousarray(word_initials(text), np.int64),
            "hs": np.ascontiguousarray(word_initials(text, True), np.int64)}


def require_plan():
    f = jload(B / "plan_b.json")
    if f is None or f.get("plan") != FROZEN_B_PLAN:
        raise SystemExit("b/plan_b.json missing or different from FROZEN_B_PLAN")


def cmd_plan(args):
    old = jload(B / "plan_b.json")
    if old is not None:
        if old.get("plan") != FROZEN_B_PLAN:
            raise SystemExit("plan_b.json exists with a different plan")
        return 0
    jdump({"written": now(), "plan": FROZEN_B_PLAN}, B / "plan_b.json", indent=1)
    return 0


# ======================================================================= measure
def cmd_measure(args):
    require_plan()
    from beale import edition_drift as ED
    from beale import m833_bulk_books as BB
    from beale import newspapers_ocr as NO
    from beale.m6_keysearch import tokenize
    U = units()
    missing = [u["ident"] for u in U if not Path(u["local"] + ".ok").exists()]
    if missing:
        raise SystemExit(f"{len(missing)} files not verified yet")
    keys = sorted({k for u in U for k in u["books"]})
    by = collections.defaultdict(dict)
    for k in keys:
        coll, stem, row = k.split(":")
        by[(coll, stem)][int(row)] = k
    bulk = {}
    for (coll, stem), want in sorted(by.items()):
        for meta, get in BB.iter_wanted(coll, BB.RAW[coll] / f"{stem}.parquet", want):
            bulk[want[meta["row"]]] = BB.clean_text(coll, get())[0]
    rates = jload(ROOT / "data/derived/bulk_books/ocr_rates.json")["strata"]
    out = []
    for u in U:
        t2 = text_of(u)
        lex2, stop2 = BB.quality(tokenize(t2))
        rec = {"i": u["i"], "ident": u["ident"], "n_words": int(len(tokenize(t2))), "lex_second": lex2, "twins": []}
        for k, s in zip(u["books"], u["strata"]):
            t1 = bulk.get(k)
            tw = {"key": k, "stratum": s}
            if t1 is None:
                tw["error"] = "bulk text not found"
                rec["twins"].append(tw)
                continue
            tw["lex_bulk"], _ = BB.quality(tokenize(t1))
            try:
                summ, arrs = ED.align_pair(t2, t1)
            except Exception as ex:  # noqa: BLE001
                summ, arrs = None, None
                tw["error"] = repr(ex)[:200]
            if summ is not None:
                tw["in_runs"] = [summ["h1"]["share_words_in_runs"], summ["hs"]["share_words_in_runs"]]
                tw["n_body"] = summ["hs"]["n_body_words"]
                tw["events_per_10_words"] = summ["hs"]["events_per_10_words"]
                if min(tw["in_runs"]) >= 0.70 and tw["n_body"] >= 2000:
                    rng = np.random.default_rng(20261213)
                    wins, _ = BB.ocr_windows(NO.norm_tokens(t2, True), NO.norm_tokens(t1, True), arrs["hs"][0],
                                             summ["hs"]["body_a"], rng)
                    tw["pair_rates"] = BB.rates_from_counts(BB.window_rates(wins))
            rec["twins"].append(tw)
        pr = [tw["pair_rates"] for tw in rec["twins"] if tw.get("pair_rates")]
        if pr:
            rec["rate_for_controls"] = dict(pr[0], source="pair rate (both scans)")
        else:
            st = rates[rec["twins"][0]["stratum"]]["rates"]
            rec["rate_for_controls"] = dict(st, source=f"stratum {rec['twins'][0]['stratum']} (pair did not align)")
        rec["cleaner"] = any(tw.get("lex_bulk") is not None and lex2 > tw["lex_bulk"] for tw in rec["twins"])
        out.append(rec)
        log(f"measure {u['ident']}: lex {lex2} vs {[tw.get('lex_bulk') for tw in rec['twins']]}, "
            f"r {rec['rate_for_controls'].get('r_total')}")
    jdump({"t": now(), "texts": out}, B / "measure.json", indent=1)
    return 0


# ======================================================================= scanning one stream
def _targets():
    from beale import gutenberg_scan as GS
    return {"h1": {t: GS.TARGETS["quad"][t] for t in TARGETS}, "hs": {t: GS.TARGETS_HS["quad"][t] for t in TARGETS}}


def scan_stream(W, c, do_rz, want_cands=False, plain=None):
    """All cells of one stream and one cipher. -> {quad: z, zs (per-start, optional), gain: [..], ocr: [..], rz: array}"""
    from beale import gutenberg_scan as GS
    from beale import m833_bulk_books as BB
    from beale import newspapers as NP
    from beale.m6_keysearch import P4, slide_scores
    r = {}
    if len(W) < int(c.max()) + 10:
        return r
    if plain is not None:                    # a planted key: M8.33's own detection code, unchanged
        d = BB.detect_words(W, c, plain)
        r = {"z": d["z"], "acc": d["acc"]}
        if d.get("top"):
            r["gain"], r["gain_acc"] = [x["gain"] for x in d["top"]], [x["acc"] for x in d["top"]]
        if d.get("otop"):
            r["ocr"], r["ocr_acc"] = [x["z_ref"] for x in d["otop"]], [x["acc"] for x in d["otop"]]
        if do_rz:
            z = BB.rz_detect(W, c, plain, 60)
            if z is not None:
                r["rz_key"], r["rz_max"] = z["rz_key"], z["rz_max"]
        return r
    sc = slide_scores(W, c, P4)
    st = GS._stats(sc)
    r["z"] = st["z"]
    r["start"] = st["start"]
    if want_cands:
        r["zs"] = (sc - st["mean"]) / (st["sd"] + 1e-12)
    if len(W) >= BB.REFINE_MIN_WORDS:
        r["gain"] = [x["gain"] for x in BB._refine_top(W, c, st)]
    if len(W) >= BB.OCR_MIN_WORDS:
        r["ocr"] = [x["z_ref"] for x in BB._ocr_top(W, c, st)[3]]
    if do_rz and len(W) >= max(BB.RZ_MIN_WORDS, int(c.max()) + 500):
        _, rr = BB.rz_scan(W, c, 60)
        r["rz_all"] = rr["rz"]
        r["rz_max"] = float(rr["rz"].max())
    return r


# ======================================================================= null
def cmd_null(args):
    require_plan()
    from beale import m833_bulk_books as BB
    (B / "null").mkdir(parents=True, exist_ok=True)
    T = _targets()
    U = part_of(units(), args.part)
    R, RZ = FROZEN_B_PLAN["null"]["reps"]["quad_gain_ocr"], FROZEN_B_PLAN["null"]["reps"]["rz"]
    for u in U:
        f = B / "null" / f"{u['i']:03d}.json"
        if f.exists():
            continue
        if STOP.exists():
            log("null: STOP")
            return 3
        t0 = time.time()
        A = arrays(text_of(u))
        hist = collections.defaultdict(lambda: np.zeros(len(BB.ZB) - 1, np.int64))
        rec = {"i": u["i"], "n_words": {cv: int(len(A[cv])) for cv in A}, "cells": collections.defaultdict(list)}
        rz_parts = collections.defaultdict(list)
        for rep in range(R):
            rng = np.random.default_rng([20261213, u["i"], rep])
            for t in TARGETS:
                for cv in ("h1", "hs"):
                    c = rng.permutation(T[cv][t])
                    r = scan_stream(A[cv], c, do_rz=(cv == "hs" and rep < RZ), want_cands=True)
                    if "zs" in r:
                        hist[f"quad|{cv}|{t}"] += BB._zhist(r["zs"])
                        rec["cells"][f"quad|{cv}|{t}"].append(r["z"])
                    if "gain" in r:
                        rec["cells"][f"gain|{cv}|{t}"] += r["gain"]
                    if "ocr" in r:
                        rec["cells"][f"ocr|both|{t}"] += r["ocr"]
                    if "rz_all" in r:
                        rz_parts[t].append(r["rz_all"])
        np.savez(B / "null" / f"{u['i']:03d}.npz", **{k.replace("|", "__"): v for k, v in hist.items()},
                 **{f"rz__{t}": np.concatenate(v) for t, v in rz_parts.items() if v})
        rec["cells"] = dict(rec["cells"])
        rec["secs"] = round(time.time() - t0, 1)
        jdump(rec, f)
        log(f"null {u['ident']}: {rec['n_words']['hs']} words, {rec['secs']} s")
    return 0


# ======================================================================= controls
def cmd_controls(args):
    require_plan()
    from beale import drift_refine as DR
    from beale import m833_bulk_books as BB
    from beale import newspapers as NP
    (B / "controls").mkdir(parents=True, exist_ok=True)
    M = {r["i"]: r for r in jload(B / "measure.json")["texts"]}
    T = _targets()
    U = part_of(units(), args.part)
    for u in U:
        f = B / "controls" / f"{u['i']:03d}.jsonl"
        if Path(str(f) + ".done").exists():
            continue
        if STOP.exists():
            log("controls: STOP")
            return 3
        t0 = time.time()
        text = text_of(u)
        rt = M[u["i"]]["rate_for_controls"]
        mix, r_tot = BB._noise_mix(rt)
        g = rt.get("g", NP.GARBLE)
        rows = []
        for ti, t in enumerate(TARGETS):
            for si, slip in enumerate(("0", "doi")):
                for k in range(3):
                    rng = np.random.default_rng([20261214, u["i"], ti, si, k])
                    cv = "hs" if k % 2 else "h1"
                    Arr = NP.token_arrays(text, cv == "hs")
                    Wt = np.ascontiguousarray(Arr[0], np.int64)
                    shape = T[cv][t]
                    nmax = int(shape.max())
                    nums, words, _ = DR.slipped_numbering(nmax, 0.0 if slip == "0" else DR.DOI_SLIP_RATE, rng)
                    span = int(words.max()) + 1
                    if len(Wt) < span + 2000:
                        continue
                    s0 = int(rng.integers(0, len(Wt) - span - 1))
                    plain = BB.plain_letters(len(shape), rng)
                    c = DR.encode(plain, Wt[s0:], nums, words, DR.number_weights(shape, nmax), rng)
                    if slip == "0":
                        m = rng.random(len(c)) < BB.ERR_OFF_BY_ONE
                        c[m] = np.clip(c[m] + rng.choice([-1, 1], int(m.sum())), 1, nmax)
                    Wn, _ = NP.ocr_noise(Arr, r_tot, garble=g, seed=int(rng.integers(2 ** 31)), mix=mix)
                    Wn = np.ascontiguousarray(Wn, np.int64)
                    r = scan_stream(Wn, c, do_rz=(cv == "hs"), plain=plain)
                    r.pop("rz_all", None)
                    rows.append({"i": u["i"], "target": t, "slip": slip, "trial": k, "conv": cv, "r_total": r_tot, "g": g, **r})
        with open(f, "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n")
        Path(str(f) + ".done").write_text(now())
        log(f"controls {u['ident']}: {len(rows)} trials, r {r_tot:.4f}, {time.time() - t0:.0f} s")
    return 0


# ======================================================================= thresholds, power, freeze
def family_K(U, M):
    from beale import m833_bulk_books as BB
    T = _targets()
    nw = {u["i"]: {"h1": M[u["i"]]["n_words_h1"], "hs": M[u["i"]]["n_words_hs"]} for u in U}
    K = {}
    for t in TARGETS:
        mx = int(T["h1"][t].max())
        for cv in ("h1", "hs"):
            K[f"quad|{cv}|{t}"] = int(sum(max(0, nw[i][cv] - mx + 1) for i in nw))
            K[f"gain|{cv}|{t}"] = int(3 * sum(nw[i][cv] >= BB.REFINE_MIN_WORDS for i in nw))
        K[f"ocr|both|{t}"] = int(3 * sum((nw[i][cv] >= BB.OCR_MIN_WORDS) for i in nw for cv in ("h1", "hs")))
        K[f"rz|hs|{t}"] = int(sum(-(-(nw[i]["hs"] - mx + 1) // 60) for i in nw if nw[i]["hs"] >= max(BB.RZ_MIN_WORDS, mx + 500)))
    return K


def thresholds():
    from beale import drift_refine as DR
    from beale import m833_bulk_books as BB
    from beale.period_corpora import _fit
    U = units()
    recs = [jload(B / "null" / f"{u['i']:03d}.json") for u in U]
    if any(r is None for r in recs):
        raise SystemExit("null incomplete")
    M = {r["i"]: {"n_words_h1": r["n_words"]["h1"], "n_words_hs": r["n_words"]["hs"]} for r in recs}
    K = family_K(U, M)
    a = FROZEN_B_PLAN["alpha"]["per_cell"]
    H, RZ = {}, collections.defaultdict(list)
    for u in U:
        with np.load(B / "null" / f"{u['i']:03d}.npz") as z:
            for k in z.files:
                if k.startswith("rz__"):
                    RZ[k[4:]].append(z[k])
                else:
                    c = k.replace("__", "|")
                    H[c] = H.get(c, 0) + z[k]
    out = {"K": K, "alpha_cell": a, "cells": {}}
    for cell in CELLS:
        stat, cv, t = cell.split("|")
        if stat == "quad":
            h = np.asarray(H[cell], float)
            f = _fit(h, max(K[cell], 1) / a)
            fz = max(f["gauss_fit"]["z_at_1_over_N"], f["exp_fit"]["z_at_1_over_N"])
            mxs = [x for r in recs for x in r["cells"].get(cell, [])]
            out["cells"][cell] = {"null_starts": int(h.sum()), "null_text_max": float(max(mxs)), "fitted_z": round(fz, 3),
                                  "threshold": round(max(7.0, fz), 3)}
        elif stat == "gain":
            g = np.array([x for r in recs for x in r["cells"].get(cell, [])], float)
            tm = DR.tail_model(g, 0.95)
            out["cells"][cell] = {"n_null": int(len(g)), "null_max": float(g.max()), "tail": tm,
                                  "threshold": round(float(DR.tail_threshold(tm, max(K[cell], 1), a)), 3)}
        else:
            g = (np.array([x for r in recs for x in r["cells"].get(cell, [])], float) if stat == "ocr"
                 else np.concatenate(RZ[t]))
            q = 0.99 if stat == "ocr" else 0.999
            gp = BB.gpd_threshold(g, max(K[cell], 1), a)
            tm = DR.tail_model(g, q)
            ex = float(DR.tail_threshold(tm, max(K[cell], 1), a))
            out["cells"][cell] = {"n_null": int(len(g)), "null_max": float(g.max()), "gpd": gp, "exp_tail": tm,
                                  "exp_tail_threshold": round(ex, 3), "threshold": round(max(gp["T_up95"], ex), 3)}
    return out


def found(r, thr):
    t = r["target"]
    cv = r["conv"]
    if r.get("z") is not None and r["z"] >= thr[f"quad|{cv}|{t}"] and r.get("acc", 0) >= 0.25:
        return True
    if any(g >= thr[f"gain|{cv}|{t}"] and a >= 0.25 for g, a in zip(r.get("gain", []), r.get("gain_acc", []))):
        return True
    if any(z >= thr[f"ocr|both|{t}"] and a >= 0.25 for z, a in zip(r.get("ocr", []), r.get("ocr_acc", []))):
        return True
    return bool(r.get("rz_key") is not None and r["rz_key"] >= thr[f"rz|hs|{t}"])


def power(thr):
    rows = [r for f in sorted((B / "controls").glob("*.jsonl")) if Path(str(f) + ".done").exists() for r in jsonl(f)]
    out = {}
    for t in TARGETS:
        for slip in ("0", "doi"):
            rs = [r for r in rows if r["target"] == t and r["slip"] == slip]
            k = sum(found(r, thr) for r in rs)
            out[f"{t}|{slip}"] = {"k": k, "n": len(rs), "power": k / max(1, len(rs)), "wilson95": wilson(k, len(rs))}
    return out


def cmd_freeze(args):
    require_plan()
    if FROZEN_B.exists():
        print("frozen_b.json exists:", jload(FROZEN_B)["frozen_at"])
        return 0
    th = thresholds()
    thr = {c: v["threshold"] for c, v in th["cells"].items()}
    pw = power(thr)
    bands = {t: {"exact": band(pw[f"{t}|0"]["power"]), "beale_slips": band(pw[f"{t}|doi"]["power"])} for t in TARGETS}
    jdump({"frozen_at": now(), "plan": FROZEN_B_PLAN, "thresholds": th, "threshold": thr, "power": pw, "bands_if_null": bands,
           "module_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}, FROZEN_B, indent=1)
    log(f"freeze: thresholds {thr}; power {{k: v['power'] for k, v in pw.items()}}")
    return 0


def frozen_committed():
    r = subprocess.run(["git", "-C", str(ROOT), "log", "--format=%H", "-1", "--", str(FROZEN_B.relative_to(ROOT))],
                       capture_output=True, text=True)
    return bool(r.stdout.strip())


# ======================================================================= the real pass
def cmd_scan(args):
    require_plan()
    fz = jload(FROZEN_B)
    if fz is None or not frozen_committed():
        raise SystemExit("frozen_b.json is not committed: freeze and commit before the real pass")
    from beale import gutenberg_scan as GS
    thr = fz["threshold"]
    T = _targets()
    # The cipher numbers are the same under both counting conventions (GS.TARGETS_HS only leaves B1 out).
    T207 = {"h1": GS.TARGETS["quad"]["B1"][207:], "hs": GS.TARGETS["quad"]["B1"][207:]}
    out_f = B / "scan.jsonl"
    done = {r["i"] for r in jsonl(out_f)}
    for u in units():
        if u["i"] in done:
            continue
        if STOP.exists():
            log("scan: STOP")
            return 3
        A = arrays(text_of(u))
        rec = {"i": u["i"], "ident": u["ident"], "cells": {}, "b1_207": {}}
        for t in TARGETS:
            for cv in ("h1", "hs"):
                r = scan_stream(A[cv], T[cv][t], do_rz=(cv == "hs"))
                rec["cells"][f"quad|{cv}|{t}"] = r.get("z")
                rec["cells"][f"gain|{cv}|{t}"] = max(r["gain"]) if r.get("gain") else None
                o = rec["cells"].get(f"ocr|both|{t}")
                if r.get("ocr"):
                    rec["cells"][f"ocr|both|{t}"] = max([x for x in (o, max(r["ocr"])) if x is not None])
                if cv == "hs":
                    rec["cells"][f"rz|hs|{t}"] = r.get("rz_max")
        for cv in ("h1", "hs"):
            r = scan_stream(A[cv], np.ascontiguousarray(T207[cv], np.int64), do_rz=(cv == "hs"))
            rec["b1_207"][cv] = {"z": r.get("z"), "gain": max(r["gain"]) if r.get("gain") else None,
                                 "ocr": max(r["ocr"]) if r.get("ocr") else None, "rz": r.get("rz_max")}
        rec["crossings"] = [c for c, v in rec["cells"].items() if v is not None and v >= thr[c]]
        append_jsonl(out_f, rec)
        log(f"scan {u['ident']}: crossings {rec['crossings']}")
    return 0


def cmd_report(args):
    fz = jload(FROZEN_B)
    M = jload(B / "measure.json")
    S = jsonl(B / "scan.jsonl")
    res = jload(RES_JSON, {})
    thr = fz["threshold"] if fz else {}
    best = {c: max([(r["cells"].get(c), r["ident"]) for r in S if r["cells"].get(c) is not None], default=(None, None)) for c in CELLS}
    res["part_b"] = {
        "written": now(), "frozen_at": fz and fz["frozen_at"], "threshold": thr, "power": fz and fz["power"],
        "bands_if_null": fz and fz["bands_if_null"], "texts_scanned": len(S),
        "largest_real_value_per_cell": {c: {"value": v, "ident": i, "threshold": thr.get(c)} for c, (v, i) in best.items()},
        "real_crossings": [{"ident": r["ident"], "cells": r["crossings"]} for r in S if r["crossings"]],
        "measure": {"texts": len(M["texts"]) if M else 0,
                    "second_scan_cleaner": sum(1 for r in M["texts"] if r["cleaner"]) if M else None,
                    "pairs_aligned": sum(1 for r in M["texts"] for tw in r["twins"] if tw.get("pair_rates")) if M else None,
                    "lex_second_median": float(np.median([r["lex_second"] for r in M["texts"]])) if M else None,
                    "lex_bulk_median": float(np.median([tw["lex_bulk"] for r in M["texts"] for tw in r["twins"]
                                                        if tw.get("lex_bulk") is not None])) if M else None},
    }
    jdump(res, RES_JSON, indent=1)
    write_md(res["part_b"], fz, M)
    log(f"report: part B written; crossings {res['part_b']['real_crossings']}")
    return 0


MD = ROOT / "results/clean_bulk.md"
MARK = ("<!-- PART_B:start -->", "<!-- PART_B:end -->")


def write_md(pb, fz, M):
    """The part B result section of results/clean_bulk.md, between the markers (written by the chain)."""
    L = [MARK[0], "", "## Part B result (written by beale/m884p2_a1.py report)", ""]
    if M:
        m = pb["measure"]
        L.append(f"- OCR: {m['texts']} texts; second scan cleaner than its bulk twin by the lexicon measure in "
                 f"{m['second_scan_cleaner']} of {m['texts']}; median lexicon share {m['lex_second_median']:.4f} (second scans) "
                 f"against {m['lex_bulk_median']:.4f} (bulk twins); {m['pairs_aligned']} pairs aligned for a two-scan rate.")
    if fz:
        L.append(f"- Frozen {fz['frozen_at']}: thresholds " + ", ".join(f"{c} {v}" for c, v in fz["threshold"].items()) + ".")
        L.append("- Control power (found / trials, Wilson 95%): " + "; ".join(
            f"{k.replace('|0', ' exact').replace('|doi', ' Beale slips')} {v['power']:.2f} ({v['wilson95'][0]:.2f}-{v['wilson95'][1]:.2f}, "
            f"{v['k']}/{v['n']})" for k, v in fz["power"].items()) + ".")
        L.append("- Bands if null: " + "; ".join(f"{t}: {b['exact']} (exact), {b['beale_slips']} (slips)" for t, b in fz["bands_if_null"].items()) + ".")
    if pb["texts_scanned"]:
        L.append(f"- Real pass: {pb['texts_scanned']} texts scanned; crossings: {pb['real_crossings'] or 'none'}.")
        L.append("- Largest real value per cell: " + "; ".join(
            f"{c} {v['value']:.2f} (threshold {v['threshold']})" for c, v in pb["largest_real_value_per_cell"].items() if v["value"] is not None) + ".")
        if pb["real_crossings"]:
            L.append("- **A value crossed a frozen threshold: acceptance rule A2 (Amendment 3) and A4 are owed before anything else; "
                     "nothing is a find.**")
    L += ["", MARK[1]]
    txt = MD.read_text()
    if MARK[0] in txt:
        a, b = txt.index(MARK[0]), txt.index(MARK[1]) + len(MARK[1])
        txt = txt[:a] + "\n".join(L) + txt[b:]
    else:
        txt = txt.rstrip("\n") + "\n\n" + "\n".join(L) + "\n"
    MD.write_text(txt)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("--part", default=None)
    a = ap.parse_args(argv)
    return {"plan": cmd_plan, "measure": cmd_measure, "null": cmd_null, "controls": cmd_controls, "freeze": cmd_freeze,
            "scan": cmd_scan, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
