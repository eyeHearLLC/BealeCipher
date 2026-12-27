"""M8.55 (H273): the unrefined part of the K = 0 shortlist (candidates from the Gutenberg mirror books).

The K = 0 refinement (`gpu_pass.refine_k0`, drift_refine's production procedure) counted 21,390 B3 and 20,634
B1 part 2 candidates in its family but never refined them: they come from the 3,604 scan records whose source is the
Gutenberg mirror, not a Hugging Face copy (`drift_refine.shortlist` skips them and `refine_k0` inherits that). Their
word streams are in the stream cache `data/derived/gpu_streams/mirror/`. This module

  1. `locate`   lists the candidates from the scan snapshot, checks them against the stored K = 0 candidate file
                (none of these books may be in it) and against the cached streams (read only);
  2. `estimate` times the production refinement on 200 of them (outputs discarded unseen);
  3. `freeze`   writes the analysis plan to data/derived/unrefined_shortlist/frozen.json and the report skeleton;
  4. `run`      refines every located candidate with the production procedure (resumable, one npz-free jsonl per shard);
  5. `report`   scores them with M8.52's frozen size-stratified thresholds and writes results/unrefined_shortlist.{md,json}.

The plan (PLAN below and the Pre-registration section of results/unrefined_shortlist.md) is frozen: `run` and `report`
refuse to start unless frozen.json holds exactly this plan and the threshold file is unchanged. Commit frozen.json
(git add -f) and the report draft before `run`.

    NUMBA_NUM_THREADS=2 .venv/bin/python beale/m855_unrefined_shortlist.py locate
    NUMBA_NUM_THREADS=2 .venv/bin/python beale/m855_unrefined_shortlist.py estimate
    NUMBA_NUM_THREADS=2 .venv/bin/python beale/m855_unrefined_shortlist.py freeze
    NUMBA_NUM_THREADS=2 .venv/bin/python beale/m855_unrefined_shortlist.py run        # resumable per shard
    NUMBA_NUM_THREADS=2 .venv/bin/python beale/m855_unrefined_shortlist.py report

One process. `touch data/derived/unrefined_shortlist/STOP` stops `run` after the current shard.
"""
import argparse
import hashlib
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import drift_refine as D  # noqa: E402  (read only)

OUT = Path(os.environ.get("M855_OUT", ROOT / "data/derived/unrefined_shortlist"))
FROZEN_F = OUT / "frozen.json"
RESULT_JSON = Path(os.environ.get("M855_RESULT_JSON", ROOT / "results/unrefined_shortlist.json"))
RESULT_MD = Path(os.environ.get("M855_RESULT_MD", ROOT / "results/unrefined_shortlist.md"))
SNAPSHOT = ROOT / "data/derived/scan_final/results_english_baseline.jsonl"
K0_FILE = ROOT / "results/drift_refine_candidates_english_k0.json"
THR_FILE = ROOT / "data/derived/gain_by_size/thresholds.json"          # M8.52's thresholds (read only)
M852_FROZEN = ROOT / "data/derived/gain_by_size/frozen.json"
MIRROR = ROOT / "data/derived/gpu_streams/mirror"
TARGETS = ("B3", "B1_part2")
STATS = ("quad", "quad_hs")           # quad: hyphenated word = 1 word (stream "w"); quad_hs: = 2 words (stream "wh")
STREAM = {"quad": "w", "quad_hs": "wh"}
STRATA = ("short", "mid", "large")
SEED = 20261207
PEN = 30.0                            # drift_refine.DEFAULTS["pen"]; window stays at the default 12
MIN_STARTS, SHORT_STARTS, LARGE_WORDS = 30, 1000, 20_000   # M8.52's strata
Z_TOL = 0.002                         # |z_raw - stored z| allowed when checking that the cached text is the scanned text
N_TIMING = 200
ALPHA = 0.01
# M8.52's primary thresholds as stored in its thresholds.json (rounded there to three decimals)
THRESHOLDS = {"B3": {"short": 6.512, "mid": 4.548, "large": 3.873},
              "B1_part2": {"short": 5.503, "mid": 4.102, "large": 3.549}}
THR_FILE_SHA256 = "68b3e4ca0e0e2be754a2d4064f03068fbcaff772cc6356259d09db42a435a305"
M852_COMMIT = "73d883a"
FAMILY_K = {"B3": 369773, "B1_part2": 361453}           # the K = 0 shortlist (scan snapshot, all sources)
STORED_REFINED = {"B3": 348383, "B1_part2": 340819}      # refined in the stored K = 0 file
UNREFINED_EXPECTED = {"B3": 21390, "B1_part2": 20634}

PLAN = {
    "workstream": "M8.55",
    "hypothesis": "H273",
    "question": ("Does any of the 21,390 B3 and 20,634 B1 part 2 candidates of the K = 0 shortlist that the K = 0 refinement counted in its "
                 "family but never refined (the books of the Gutenberg mirror) pass M8.52's size-stratified gain thresholds?"),
    "candidate_list": {
        "source": "data/derived/scan_final/results_english_baseline.jsonl, latest ok record per book id, books whose record has no 'hf:' source "
                  "(3,604 records, the mirror books); every top-3 start of each of the two hyphen conventions (stat quad: hyphenated word "
                  "counted once; quad_hs: counted twice) and each target (B3, B1 part 2), as drift_refine.shortlist(k = 0) lists them",
        "expected_counts": UNREFINED_EXPECTED,
        "check_against_stored": "the stored K = 0 candidate file holds no candidate of these books, and stored refined + these = the family size "
                                "(369,773 B3 and 361,453 B1 part 2)",
        "unit": "one candidate = (book id, stat, target, start), z_scan = the scan's z of the top-3 entry, mean and sd = the scan's slide-score "
                "mean and sd for that book, stat and target",
    },
    "text": {
        "source": "the cached word streams of the mirror books, data/derived/gpu_streams/mirror/ids_*/ (w.npy for quad, wh.npy for quad_hs), "
                  "built from data/raw/gutenberg_mirror/<id>.txt by gpu_streams.build_mirror with the scan's own tokenizer (tok v3)",
        "truncation": "the scan read some mirror books as a truncated download (record bytes a multiple of 4096 while the file on disk is longer), "
                      "so a cached stream can be longer than the scanned one (the stream is never shorter). The scanned text is taken to be the "
                      "first n_words (or n_words_hs) tokens of the cached stream: W = stream[:n_words under the stat]. A stream shorter than the "
                      "scanned count, or no stream, makes the book not located.",
        "reproduction_check": "after refinement, the candidate's z_raw (the plain decode at the given start, standardized with the scan's mean and sd) "
                              "must equal the stored z_scan to within 0.002 (the stored values are rounded to three decimals). A candidate that "
                              "does not reproduce is not scored: it is counted and listed as 'not reproduced' and stays outside the restated coverage.",
    },
    "procedure": {
        "refinement": "exactly gpu_pass.refine_k0 / drift_refine.candidates: D.refine_batch(W, Cipher(target), [start - 1 ...], pen = 30.0, window = None "
                      "(default 12; max_seg 8, max_iter 40, slack 30)), one call per (book, stat, target) with that group's starts, then "
                      "D.summarise(W, cipher, start - 1, row, profile, pen, mean, sd): z_raw, z_const, z_ref, gain = z_ref - z_const",  # us-english: ok (identifier)
        "targets": "B3 = the 618 numbers of Cipher 3; B1_part2 = B1[206:], as drift_refine.targets()",
        "code": "beale/drift_refine.py is imported and never edited; the run is beale/m855_unrefined_shortlist.py run",
    },
    "strata": {
        "unit": "one candidate, classified by its own n_starts (the scan's count for that stat and target) and n_words (the book's count under that stat), "
                "as M8.52 did",
        "untestable": "n_starts < 30: listed, never scored or flagged (z cannot exceed sqrt(n_starts - 1); stored gains reach 10^11)",
        "short": "30 <= n_starts < 1000",
        "mid": "n_starts >= 1000 and n_words < 20000",
        "large": "n_words >= 20000 (and n_starts >= 1000)",
    },
    "thresholds": {
        "source": "M8.52 (results/gain_by_size.md, data/derived/gain_by_size/thresholds.json, primary level q = 0.01 / K_t for the whole K = 0 family "
                  "of the target), plan frozen at commit 73d883a before any stratified number existed; used unchanged",
        "values": THRESHOLDS,
        "file_sha256": THR_FILE_SHA256,
        "family_K": FAMILY_K,
        "note": "the family size K_t already counts these candidates, so no level is changed by refining them; the family-wise rate over the "
                "whole K = 0 family stays 0.01",
    },
    "decision_rule": {
        "flag": "a testable, reproduced candidate is flagged if its gain >= the threshold of its (target, stratum). Strictly the values in "
                "thresholds.json (6.512 / 4.548 / 3.873 and 5.503 / 4.102 / 3.549); any candidate between the rounded values quoted in the "
                "plan (6.51, 4.55, 3.87, 5.50, 4.10, 3.55) and these is listed as well.",
        "survivor": "a flagged candidate is a survivor: reported to the coordinator at once, with book, start, gain, slips, profile and decode, and sent through "
                    "A1-A7 of results/acceptance_rule.md in full (A2 held-out halves, A3 coverage and the blind line-up, A4 tags, A5 second copy, A6 date, "
                    "A7 error rate and slip pattern) before anyone calls it anything",
        "degenerate": "a flag is logged as degenerate if |z_ref| > 50 or the book's sd is below 1e-4 (a numerically unstable standardization), "
                      "or the decode's index of coincidence exceeds 0.12 (A4 tag); the candidate is still listed, and A1-A7 still decide",
        "no_pass": "no flagged candidate: the K = 0 'no candidate passes' extends from the refined part of the shortlist to the refined part "
                   "plus the candidates scored here, restated per target; the verdict bands do not move because the power figures of M8.52 are unchanged "
                   "(B3 0.68 to 0.76, B1 part 2 0.30 to 0.40 at Beale's slip rate)",
        "also_reported": "best gain per stratum and target against the threshold; the count at or above 2.5; the count at or above M8.52's secondary "
                         "threshold (its own-family level); the expected number of flags by the primary level (0.01 x n / K_t); the gain "
                         "quantiles against the null's q99 and q99.9 in thresholds.json (are mirror books like the null books?)",
    },
    "timing": "200 candidates drawn at random (seed 20261207) from the located candidates are refined once with the production call, only the elapsed "
              "seconds are kept (the outputs are discarded unseen); the estimate for all candidates is the mean seconds per candidate times their number",
    "budget": "one process, NUMBA_NUM_THREADS=2; no download; no edit of the ledger, README.md, the verdict, the page, a shared module, "
              "or any other job's folder (data/derived/bulk_books/ untouched)",
}
PLAN_HASH = hashlib.sha256(json.dumps(PLAN, sort_keys=True).encode()).hexdigest()


# ------------------------------------------------------------------------------------------------ helpers
def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def log(*a):
    print(now(), *a, flush=True)


def sha256(path, block=1 << 22):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(block)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def stratum(n_starts, n_words):
    if n_starts is None:
        return None
    if n_starts < MIN_STARTS:
        return "untestable"
    if n_starts < SHORT_STARTS:
        return "short"
    return "large" if n_words >= LARGE_WORDS else "mid"


def need_frozen():
    if not FROZEN_F.exists():
        sys.exit("freeze first: beale/m855_unrefined_shortlist.py freeze (then commit frozen.json)")
    fz = json.loads(FROZEN_F.read_text())
    if fz.get("plan_hash") != PLAN_HASH:
        sys.exit("frozen.json holds a different plan than this module's PLAN: record a dated deviation instead of editing the plan")
    if sha256(THR_FILE) != THR_FILE_SHA256:
        sys.exit("the threshold file changed since the freeze")
    return fz


def read_snapshot_mirror():
    """Latest ok record per id; the mirror books (no 'hf:' in the source) -> {id: record}. Also the count of all ok books."""
    latest = {}
    for ln in open(SNAPSHOT, encoding="utf-8", errors="replace"):
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if r.get("status") == "ok":
            latest[int(r["id"])] = r
    return {i: r for i, r in latest.items() if "hf:" not in r.get("source", "")}, len(latest)


def list_candidates(mirror):
    """drift_refine.shortlist(k = 0) for the mirror books: one dict per top-3 start per (book, stat, target)."""
    out = []
    for i, r in sorted(mirror.items()):
        for st in STATS:
            nw = r.get("n_words_hs" if st == "quad_hs" else "n_words")
            for t in TARGETS:
                e = (r.get(st) or {}).get(t)
                if not e:
                    continue
                s = stratum(int(e["n_starts"]), nw)
                for start, z in e["top3"]:
                    out.append({"id": int(i), "stat": st, "target": t, "start": int(start), "z_scan": float(z), "mean": e["mean"], "sd": e["sd"],
                                "n_starts": int(e["n_starts"]), "n_words": int(nw), "stratum": s, "title": r.get("title", "")})
    return out


def cand_hash(cands):
    h = hashlib.sha256()
    for c in sorted(cands, key=lambda c: (c["target"], c["stat"], c["id"], c["start"])):
        h.update(f'{c["id"]},{c["stat"]},{c["target"]},{c["start"]},{c["z_scan"]}\n'.encode())
    return h.hexdigest()


class Mirror:
    """Read-only, memory-mapped access to the mirror stream cache."""

    def __init__(self):
        self.loc, self.offs, self.mm = {}, {}, {}
        for d in sorted(MIRROR.glob("ids_*")):
            if not (d / "index.json").exists():
                continue
            rows = json.loads((d / "index.json").read_text())["books"]
            self.offs[d] = {v: np.concatenate([[0], np.cumsum([r[f"len_{v}"] for r in rows], dtype=np.int64)]) for v in ("w", "wh")}
            for k, r in enumerate(rows):
                self.loc[int(r["id"])] = (d, k, r)

    def length(self, i, variant):
        d, k, r = self.loc[i]
        return int(r[f"len_{variant}"])

    def get(self, i, variant, n=None):
        d, k, r = self.loc[i]
        a = self.mm.get((d, variant))
        if a is None:
            a = self.mm[(d, variant)] = np.load(d / f"{variant}.npy", mmap_mode="r")
        o = self.offs[d][variant]
        lo, hi = o[k], o[k + 1]
        if n is not None:
            hi = min(hi, lo + n)
        return np.ascontiguousarray(a[lo:hi], np.int64)

    def shard_of(self, i):
        return self.loc[i][0].name


def read_cands():
    f = OUT / "candidates.jsonl"
    if not f.exists():
        sys.exit("run locate first")
    return [json.loads(ln) for ln in open(f)]


# ------------------------------------------------------------------------------------------------ locate
def cmd_locate(args):
    OUT.mkdir(parents=True, exist_ok=True)
    mirror, n_ok = read_snapshot_mirror()
    cands = list_candidates(mirror)
    n_by_t = {t: sum(1 for c in cands if c["target"] == t) for t in TARGETS}
    log("mirror books", len(mirror), "of", n_ok, "ok books; candidates", n_by_t, "expected", UNREFINED_EXPECTED)
    # the stored K = 0 file: no candidate of these books, and stored refined + these = family size
    k0 = json.loads(K0_FILE.read_text())
    stored_ids = {}
    for x in k0["candidates"]:
        stored_ids[x["target"]] = stored_ids.get(x["target"], 0) + 1
    in_stored = sum(1 for x in k0["candidates"] if x["id"] in mirror)
    sizes = {t: {"stored_refined": stored_ids.get(t, 0), "unrefined_listed": n_by_t[t], "sum": stored_ids.get(t, 0) + n_by_t[t],
                 "family_K": FAMILY_K[t]} for t in TARGETS}
    snapshot_total = {}
    allbooks = {}
    for ln in open(SNAPSHOT, encoding="utf-8", errors="replace"):
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if r.get("status") == "ok":
            allbooks[int(r["id"])] = r
    for t in TARGETS:
        snapshot_total[t] = sum(len(((r.get(st) or {}).get(t) or {}).get("top3", [])) for r in allbooks.values() for st in STATS)
    del k0
    # streams
    M = Mirror()
    status = {}
    for i, r in mirror.items():
        for st in STATS:
            nw = r.get("n_words_hs" if st == "quad_hs" else "n_words")
            if nw is None:
                continue
            if i not in M.loc:
                status[(i, st)] = "no stream"
                continue
            ln = M.length(i, STREAM[st])
            status[(i, st)] = "same length" if ln == nw else ("stream longer (truncated scan text)" if ln > nw else "stream shorter")
    for c in cands:
        c["text_status"] = status.get((c["id"], c["stat"]))
    with open(OUT / "candidates.jsonl", "w") as f:
        for c in cands:
            f.write(json.dumps(c) + "\n")
    cnt = {}
    for c in cands:
        k = (c["target"], c["stratum"], c["text_status"])
        cnt[k] = cnt.get(k, 0) + 1
    book_cnt = {}
    for (i, st), s in status.items():
        book_cnt[(st, s)] = book_cnt.get((st, s), 0) + 1
    meta = {"written": now(), "mirror_books": len(mirror), "ok_books_in_snapshot": n_ok, "candidates_by_target": n_by_t,
            "candidate_list_sha256": cand_hash(cands), "stored_file_candidates_in_mirror_books": in_stored,
            "family_check": sizes, "snapshot_candidates_total": snapshot_total,
            "text_status_by_book_and_stat": {f"{a}|{b}": v for (a, b), v in sorted(book_cnt.items())},
            "candidates_by_target_stratum_text": {f"{a}|{b}|{c}": v for (a, b, c), v in sorted(cnt.items(), key=lambda kv: str(kv[0]))},
            "books_without_stream": sorted(i for i in mirror if i not in M.loc),
            "snapshot_sha256": sha256(SNAPSHOT), "k0_file_sha256": sha256(K0_FILE)}
    (OUT / "locate.json").write_text(json.dumps(meta, indent=1))
    log(json.dumps(meta, indent=1)[:3000])


# ------------------------------------------------------------------------------------------------ refinement
def groups_of(cands):
    g = {}
    for c in cands:
        g.setdefault((c["id"], c["stat"], c["target"]), []).append(c)
    return g


def refine_group(M, cps, key, xs):
    """The production call for one (book, stat, target): refine the group's starts, summarize. Returns result dicts."""
    i, st, t = key
    nw = xs[0]["n_words"]
    W = M.get(i, STREAM[st], nw)
    if len(W) != nw:
        return [{**x, "status": "stream shorter than the scanned text"} for x in xs]
    out, profs = D.refine_batch(W, cps[t], [x["start"] - 1 for x in xs], pen=PEN, window=None)
    res = []
    for j, x in enumerate(xs):
        r = D.summarise(W, cps[t], x["start"] - 1, out[j], profs[j], PEN, x["mean"], x["sd"])  # us-english: ok (identifier)
        r["decode"] = r["decode"][:150]
        rec = {k: x[k] for k in ("id", "stat", "target", "start", "z_scan", "n_starts", "n_words", "stratum", "sd")}
        rec.update({k: r[k] for k in ("z_raw", "z_const", "z_ref", "gain", "slips", "n_changes", "best_const_offset", "profile", "decode")})
        rec["reproduced"] = bool(abs(r["z_raw"] - x["z_scan"]) <= Z_TOL)
        rec["status"] = "ok"
        res.append(rec)
    return res


def warm(cps):
    D.refine_batch(np.zeros(4000, np.int64), cps["B3"], [0], pen=PEN)


def cmd_estimate(args):
    cands = [c for c in read_cands() if c["text_status"] in ("same length", "stream longer (truncated scan text)")]
    rng = np.random.default_rng(SEED)
    pick = rng.choice(len(cands), size=N_TIMING, replace=False)
    sample = [cands[int(k)] for k in sorted(pick)]
    T = D.targets()
    cps = {t: D.Cipher(T[t]) for t in TARGETS}
    warm(cps)
    M = Mirror()
    t0 = time.time()
    n = 0
    for key, xs in groups_of(sample).items():
        res = refine_group(M, cps, key, xs)   # outputs discarded unseen
        n += len(res)
        del res
    secs = time.time() - t0
    n_all = len([c for c in cands])
    est = {"written": now(), "n_timed": n, "seconds": round(secs, 2), "seconds_per_candidate": round(secs / n, 5),
           "candidates_to_refine": n_all, "estimated_total_seconds": round(secs / n * n_all, 0),
           "estimated_total_minutes": round(secs / n * n_all / 60, 1), "note": "outputs discarded unseen; timing includes opening the memory-mapped streams"}
    (OUT / "timing_estimate.json").write_text(json.dumps(est, indent=1))
    log(json.dumps(est))


def cmd_run(args):
    fz = need_frozen()
    cands = read_cands()
    if cand_hash(cands) != fz["candidate_list_sha256"]:
        sys.exit("the candidate list differs from the frozen one")
    cands = [c for c in cands if c["text_status"] in ("same length", "stream longer (truncated scan text)")]
    T = D.targets()
    cps = {t: D.Cipher(T[t]) for t in TARGETS}
    warm(cps)
    M = Mirror()
    (OUT / "refined").mkdir(exist_ok=True)
    pf = OUT / "progress.json"
    prog = json.loads(pf.read_text()) if pf.exists() else {"done_shards": [], "n_refined": 0}
    by_shard = {}
    for c in cands:
        by_shard.setdefault(M.shard_of(c["id"]), []).append(c)
    shards = sorted(by_shard)
    log("shards", len(shards), "candidates", len(cands), "done shards", len(prog["done_shards"]))
    t_start = time.time()
    for si, sh in enumerate(shards):
        if sh in prog["done_shards"]:
            continue
        if (OUT / "STOP").exists():
            log("STOP file: stopping before", sh)
            break
        t0 = time.time()
        rows = []
        for key, xs in sorted(groups_of(by_shard[sh]).items()):
            rows.extend(refine_group(M, cps, key, xs))
        tmp = OUT / "refined" / f"{sh}.jsonl.tmp"
        with open(tmp, "w") as f:
            for r in rows:
                f.write(json.dumps(r, default=float) + "\n")
        os.replace(tmp, OUT / "refined" / f"{sh}.jsonl")
        prog["done_shards"].append(sh)
        prog["n_refined"] += len(rows)
        prog["last"] = now()
        pf.write_text(json.dumps(prog))
        log(f"{sh}: {len(rows)} candidates, {time.time() - t0:.1f} s; total {prog['n_refined']} in {time.time() - t_start:.0f} s "
            f"({len(prog['done_shards'])}/{len(shards)} shards)")
    if len(prog["done_shards"]) == len(shards):
        prog["finished"] = now()
        pf.write_text(json.dumps(prog))
        log("finished")


# ------------------------------------------------------------------------------------------------ freeze
def cmd_freeze(args):
    if FROZEN_F.exists() and not args.force:
        sys.exit("already frozen")
    loc = json.loads((OUT / "locate.json").read_text())
    est = json.loads((OUT / "timing_estimate.json").read_text())
    th = json.loads(THR_FILE.read_text())
    for t in TARGETS:
        for s in STRATA:
            assert th["targets"][t]["strata"][s]["primary"]["threshold"] == THRESHOLDS[t][s], (t, s)
    assert sha256(THR_FILE) == THR_FILE_SHA256
    fz = {"written": now(), "plan_hash": PLAN_HASH, "plan": PLAN,
          "candidate_list_sha256": loc["candidate_list_sha256"], "candidates_by_target": loc["candidates_by_target"],
          "locate": {k: loc[k] for k in ("family_check", "text_status_by_book_and_stat", "candidates_by_target_stratum_text", "books_without_stream",
                                          "stored_file_candidates_in_mirror_books", "snapshot_candidates_total")},
          "timing_estimate": est,
          "thresholds_file": {"path": str(THR_FILE.relative_to(ROOT)), "sha256": THR_FILE_SHA256, "primary": THRESHOLDS,
                              "m852_frozen_json_sha256": sha256(M852_FROZEN), "m852_commit": M852_COMMIT},
          "inputs": {str(p.relative_to(ROOT)): {"bytes": p.stat().st_size, "sha256": sha256(p)} for p in (SNAPSHOT, K0_FILE, ROOT / "beale/drift_refine.py")},
          "constants": {"seed": SEED, "pen": PEN, "window": "default (12)", "z_tol": Z_TOL, "min_starts": MIN_STARTS, "short_starts": SHORT_STARTS,
                        "large_words": LARGE_WORDS, "alpha": ALPHA, "n_timing": N_TIMING}}
    FROZEN_F.write_text(json.dumps(fz, indent=1))
    log("wrote", FROZEN_F)


# ------------------------------------------------------------------------------------------------ report
def quant(a, q):
    return round(float(np.quantile(a, q)), 3) if len(a) else None


def ioc(s):
    s = [ch for ch in s if ch.isalpha()]
    n = len(s)
    if n < 2:
        return None
    cnt = {}
    for ch in s:
        cnt[ch] = cnt.get(ch, 0) + 1
    return sum(v * (v - 1) for v in cnt.values()) / (n * (n - 1))


def cmd_report(args):
    fz = need_frozen()
    prog = json.loads((OUT / "progress.json").read_text())
    if "finished" not in prog:
        sys.exit("the run has not finished")
    th = json.loads(THR_FILE.read_text())
    rows = []
    for f in sorted((OUT / "refined").glob("*.jsonl")):
        rows += [json.loads(ln) for ln in open(f)]
    cands = read_cands()
    loc = json.loads((OUT / "locate.json").read_text())
    mirror, _ = read_snapshot_mirror()
    tab = {t: {s: {} for s in STRATA + ("untestable",)} for t in TARGETS}
    gains = {t: {s: [] for s in STRATA + ("untestable",)} for t in TARGETS}
    flagged, secondary, between, not_repro = [], [], [], []
    ok_rows = [r for r in rows if r.get("status") == "ok"]
    for t in TARGETS:
        for s in STRATA + ("untestable",):
            cc = [c for c in cands if c["target"] == t and c["stratum"] == s]
            rr = [r for r in ok_rows if r["target"] == t and r["stratum"] == s]
            rep = [r for r in rr if r["reproduced"]]
            e = tab[t][s]
            e.update({"listed": len(cc), "no_stream_or_shorter": sum(1 for c in cc if c["text_status"] not in ("same length", "stream longer (truncated scan text)")),
                      "refined": len(rr), "reproduced": len(rep), "not_reproduced": len(rr) - len(rep),
                      "books": len({c["id"] for c in cc})})
            g = np.array([r["gain"] for r in rep])
            gains[t][s] = g
            if s in STRATA:
                tt = th["targets"][t]["strata"][s]
                thr = THRESHOLDS[t][s]
                e["threshold"] = thr
                e["null_q99"], e["null_q999"], e["null_max"] = tt["gain"]["q99"], tt["gain"]["q999"], tt["gain"]["max"]
                e["secondary_threshold"] = tt["secondary"]["threshold"]
                e["gain_q50"], e["gain_q99"], e["gain_q999"] = quant(g, .5), quant(g, .99), quant(g, .999)
                e["max_gain"] = round(float(g.max()), 4) if len(g) else None
                e["ge_2.5"] = int((g >= 2.5).sum())
                e["ge_threshold"] = int((g >= thr).sum())
                e["ge_secondary"] = int((g >= e["secondary_threshold"]).sum())
                e["expected_flags_primary"] = round(ALPHA / FAMILY_K[t] * len(g), 5)
                e["max_gain_over_threshold"] = round(e["max_gain"] / thr, 3) if len(g) else None
                for r in rep:
                    if r["gain"] >= thr:
                        flagged.append(r)
                    elif r["gain"] >= e["secondary_threshold"]:
                        secondary.append(r)
                    elif r["gain"] >= round(thr - 0.0049, 2):
                        between.append(r)
            else:
                e["max_gain_reported_only"] = round(float(g.max()), 4) if len(g) else None
        for r in ok_rows:
            if r["target"] == t and not r["reproduced"]:
                not_repro.append(r)
    for r in flagged + secondary + between:
        r["title"] = mirror[r["id"]]["title"]
        r["ioc"] = ioc(r["decode"])
        r["degenerate"] = bool(abs(r["z_ref"]) > 50 or r["sd"] < 1e-4 or (r["ioc"] or 0) > 0.12)
    for r in not_repro:
        r["title"] = mirror[r["id"]]["title"]
    # untestable listing
    unt = {}
    for c in cands:
        if c["stratum"] == "untestable":
            e = unt.setdefault((c["target"], c["id"], c["stat"]), {"id": c["id"], "title": c["title"], "target": c["target"], "stat": c["stat"],
                                                                   "n_starts": c["n_starts"], "n_words": c["n_words"], "n_candidates": 0})
            e["n_candidates"] += 1
    unt_list = sorted(unt.values(), key=lambda e: (e["target"], e["id"], e["stat"]))
    # restated coverage
    cov = {}
    for t in TARGETS:
        listed = sum(1 for c in cands if c["target"] == t)
        scored = sum(tab[t][s]["reproduced"] for s in STRATA)
        unt_ref = tab[t]["untestable"]["refined"]
        refined = sum(tab[t][s]["refined"] for s in STRATA + ("untestable",))
        cov[t] = {"family_K": FAMILY_K[t], "stored_refined": STORED_REFINED[t], "unrefined_listed": listed, "refined_here": refined,
                  "scored_here_reproduced": scored, "untestable_here": tab[t]["untestable"]["listed"],
                  "not_reproduced": sum(tab[t][s]["not_reproduced"] for s in STRATA + ("untestable",)),
                  "no_stream_or_shorter": sum(tab[t][s]["no_stream_or_shorter"] for s in STRATA + ("untestable",)),
                  "reproduced_here_all_strata": sum(tab[t][s]["reproduced"] for s in STRATA + ("untestable",)),
                  "refined_total": STORED_REFINED[t] + refined,
                  "covered_total": STORED_REFINED[t] + sum(tab[t][s]["reproduced"] for s in STRATA + ("untestable",)),
                  "covered_share": round((STORED_REFINED[t] + sum(tab[t][s]["reproduced"] for s in STRATA + ("untestable",))) / FAMILY_K[t], 6)}
        cov[t]["uncovered"] = FAMILY_K[t] - cov[t]["covered_total"]
    res = {"status": "done", "written": now(), "plan_hash": PLAN_HASH, "frozen": fz["written"], "table": tab, "coverage": cov,
           "n_flagged": len(flagged), "flagged": flagged, "n_secondary_only": len(secondary), "secondary_only": secondary[:50],
           "n_between_rounded_and_stored": len(between), "between": between[:50],
           "n_not_reproduced": len(not_repro), "not_reproduced": not_repro[:200],
           "untestable_books": unt_list, "locate": {k: loc[k] for k in ("family_check", "text_status_by_book_and_stat", "books_without_stream")},
           "timing_estimate": fz["timing_estimate"], "progress": prog}
    RESULT_JSON.write_text(json.dumps(res, indent=1, default=float))
    log("wrote", RESULT_JSON, "flagged", len(flagged), "secondary-only", len(secondary), "not reproduced", len(not_repro))
    tb = tables_md(res)
    (OUT / "tables.md").write_text(tb)
    log("wrote", OUT / "tables.md")
    if RESULT_MD.exists():
        md = RESULT_MD.read_text()
        a, b = md.find("<!-- tables:start -->"), md.find("<!-- tables:end -->")
        if a >= 0 and b > a:
            RESULT_MD.write_text(md[:a] + "<!-- tables:start -->\n" + tb + md[b:])
            log("rewrote the tables block of", RESULT_MD)


def tables_md(res):
    tab, cov = res["table"], res["coverage"]
    L = ["### Candidates by stratum and what happened to them", "",
         "| Target | Stratum | books | listed | no stream | refined | reproduced the scan's z | not reproduced |", "|---|---|---|---|---|---|---|---|"]
    for t in TARGETS:
        for s in STRATA + ("untestable",):
            e = tab[t][s]
            L.append(f"| {t} | {s} | {e['books']:,} | {e['listed']:,} | {e['no_stream_or_shorter']:,} | {e['refined']:,} | {e['reproduced']:,} | {e['not_reproduced']:,} |")
    L += ["", "### Gain against M8.52's threshold (scored candidates only)", "",
          "| Target | Stratum | scored | gain q50 / q99 / q99.9 | null q99 / q99.9 (M8.52) | **max gain** | **threshold** | max / threshold | at or above 2.5 | at or above threshold | expected flags |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for t in TARGETS:
        for s in STRATA:
            e = tab[t][s]
            L.append(f"| {t} | {s} | {e['reproduced']:,} | {e['gain_q50']} / {e['gain_q99']} / {e['gain_q999']} | {e['null_q99']} / {e['null_q999']} | "
                     f"**{e['max_gain']}** | **{e['threshold']}** | {e['max_gain_over_threshold']} | {e['ge_2.5']} | {e['ge_threshold']} | {e['expected_flags_primary']} |")
    L += ["", "### Restated coverage of the K = 0 refinement", "",
          "Covered = refined by the stored run, or refined here with the scan's z reproduced (untestable books under 30 starts included: they are refined, never scored).", "",
          "| Target | shortlist (family K) | refined by the stored run | listed here | refined here and reproduced | of which untestable (under 30 starts) | not reproduced | no stream | **covered in all** | **share** | not covered |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for t in TARGETS:
        c = cov[t]
        L.append(f"| {t} | {c['family_K']:,} | {c['stored_refined']:,} | {c['unrefined_listed']:,} | {c['reproduced_here_all_strata']:,} | "
                 f"{c['untestable_here']:,} | {c['not_reproduced']:,} | {c['no_stream_or_shorter']:,} | **{c['covered_total']:,}** | **{c['covered_share'] * 100:.3f}%** | {c['uncovered']:,} |")
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------------------------------------ main
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["locate", "estimate", "freeze", "run", "report"])
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)
    {"locate": cmd_locate, "estimate": cmd_estimate, "freeze": cmd_freeze, "run": cmd_run, "report": cmd_report}[args.cmd](args)


if __name__ == "__main__":
    main()
