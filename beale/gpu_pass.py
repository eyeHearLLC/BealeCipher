"""M8.15: corpus passes on the GPU from the stream cache (beale/gpu_streams.py), and how to run one.

    .venv/bin/python -m beale.gpu_pass check [--shards 2]
        end-to-end parity: cached streams + GPU kernels reproduce the main word scan's recorded results
        (data/derived/gutenberg_scan/results.jsonl, read only) for every book of the first shards
    .venv/bin/python -m beale.gpu_pass scan NAME --variant w|wh|n|nh|L --stat quad|alpha [--targets B3,B1_part2]
                                       [--addressing plain|relative] [--z-hit 7]
        one statistic over every cached book -> data/derived/gpu_backend/passes/NAME/results.jsonl (+ candidates
        with z >= z-hit in hits.jsonl; their decode and key text are re-derived from the source text, on the CPU,
        by gutenberg_scan.find_hits / letter_scan.find_letter_hits). Resumable per shard.
    .venv/bin/python -m beale.gpu_pass numeral [--compare] [--all]
        the numeral-tokenizer rescan (reading_rules.score_body_numeral) from cached n / nh streams on the GPU;
        by default only ids the CPU rescan has not recorded -> data/derived/gpu_backend/passes/numeral/
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.gpu_pass h231
        H231 alignments (reading_rules.h231_book, CPU) from cached numeral values; identical fields to
        reading_rules.numeric_worker's h231 records -> data/derived/gpu_backend/passes/h231/
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.gpu_pass refine-k0 --snapshot S [--out PATH] [--part i/n]
        drift_refine.candidates(k=0) (every book's top 3), with the word streams taken from the cache instead of
        re-reading and re-tokenizing every book; the refinement itself is drift_refine.refine_batch (CPU numba).

Python API (for new passes, e.g. M8.17):
    from beale.gpu_pass import Pass, run_pass
    run_pass(Pass(name="b3_segments", stream="wh", targets={"B3_1": B3[:309], "B3_2": B3[309:]}))
    run_pass(Pass(name="backwards", stream="w", targets=..., transform=lambda W: np.ascontiguousarray(W[::-1])))
    run_pass(Pass(name="german", stream="w", targets=..., table=german_quadgram_log10_table))
New streams: `gpu_streams add-variant --name X --builder module:function` (text -> int array), then stream="X".

Addressing: plain = number n is word s + n - 1 (the book cipher); relative = number i counts on from the word of
number i-1 (offsets cumsum(c) - 1), a starting point for M8.14 (H232 b), which still needs its own control.
GPU work must run outside the Claude Code command sandbox (Metal is not visible inside it).
"""
import argparse
import json
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import gpu_scan as G  # noqa: E402
from beale import gpu_streams as GS  # noqa: E402

PASS_DIR = ROOT / "data/derived/gpu_backend/passes"


def _recorded(ids):
    """Latest ok record of the main word scan per id (read only)."""
    out = {}
    with open(ROOT / "data/derived/gutenberg_scan/results.jsonl", errors="replace") as f:
        for ln in f:
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if r.get("id") in ids and r.get("status") == "ok":
                out[r["id"]] = r
    return out


def check(n_shards=2):
    """Cache + GPU vs the main scan's recorded quad / alpha results (start and z to 3 decimals)."""
    dirs = list(GS.iter_shards())[:n_shards]
    rep = {"books": 0, "compared": 0, "mismatches": []}
    for d in dirs:
        rows, arrs = GS.load_shard(d, ("w", "wh"))
        books = [{"W": np.asarray(w), "Wh": np.asarray(wh)} for w, wh in zip(arrs["w"], arrs["wh"])]
        t = time.time()
        fields = G.score_bodies_gpu(books)
        secs = time.time() - t
        rec = _recorded({r["id"] for r in rows})
        for row, f in zip(rows, fields):
            rep["books"] += 1
            r = rec.get(row["id"])
            if r is None or r.get("tok") != f.get("tok") or r.get("raw_id", row["raw_id"]) != row["raw_id"]:
                continue
            rep["compared"] += 1
            for stat in ("quad", "alpha", "quad_hs", "alpha_hs"):
                for name, v in (r.get(stat) or {}).items():
                    g = (f.get(stat) or {}).get(name)
                    if (v is None) != (g is None):
                        rep["mismatches"].append([row["id"], stat, name, "None"])
                    elif v is not None and (v["start"] != g["start"] or round(v["z"], 3) != round(g["z"], 3)):
                        rep["mismatches"].append([row["id"], stat, name, v["start"], g["start"], v["z"], g["z"]])
        print(f"{d.name}: {len(rows)} books scored on the GPU in {secs:.1f}s; compared so far {rep['compared']}, "
              f"mismatches {len(rep['mismatches'])}", flush=True)
    (ROOT / "data/derived/gpu_backend/pass_check.json").write_text(json.dumps(rep, indent=1))
    return rep


ADDRESSING = {
    "plain": lambda c: np.asarray(c, np.int64) - 1,              # number n -> word s + n - 1
    "relative": lambda c: np.cumsum(np.asarray(c, np.int64)) - 1,  # number i counts on from number i-1's word
}


def offsets_for(c, addressing):
    return (addressing if callable(addressing) else ADDRESSING[addressing])(c)


@dataclass
class Pass:
    """One corpus pass = (stream, targets, scoring), run in batch over every cached book.

    stream      a cached variant name: w, wh (word initials, hyphens joined / split), n, nh (numeral tokenizer),
                L (letters), or any variant added with `gpu_streams add-variant --name X --builder mod:fn`
    transform   optional run-time stream transform, stream -> stream (e.g. reverse for counting backwards:
                np.ascontiguousarray(W[::-1]); reported starts are then positions in the transformed stream)
    targets     {name: cipher numbers}; e.g. B3 segments as separate targets {"B3_a": B3[:300], ...}
    stat        "quad" (mean quadgram log-prob of the decode, z over starts) or "alpha" (alphabet walk)
    addressing  "plain", "relative" or a callable cipher -> int offsets (>= 0)
    table       26^4 log-prob table for quad (default English P4), e.g. a per-language quadgram table
    z_hit       candidates at or above this z also go to hits.jsonl
    """
    name: str
    stream: str = "w"
    targets: dict = field(default_factory=dict)
    stat: str = "quad"
    addressing: object = "plain"
    table: object = None
    transform: object = None
    z_hit: float = 7.0
    alpha_segment: int = 2_000_000

    def describe(self):
        return {"name": self.name, "stream": self.stream, "targets": {k: int(len(v)) for k, v in self.targets.items()},
                "stat": self.stat, "addressing": self.addressing if isinstance(self.addressing, str) else "custom",
                "table": "English P4" if self.table is None else "custom", "transform": bool(self.transform),
                "z_hit": self.z_hit}


def score_streams(p, streams):
    """Score a list of streams under pass p -> {target: [stats dict | None per stream]} (no I/O)."""
    if p.transform is not None:
        streams = [p.transform(x) for x in streams]
    res = {}
    for tname, c in p.targets.items():
        c = np.asarray(c, np.int64)
        if p.stat == "quad":
            sc = G.slide_quad_batch(streams, offsets_for(c, p.addressing), table=p.table)
            res[tname] = [G.quad_stats(x) if x is not None and len(x) > 0 else None for x in sc]
        elif p.stat == "alpha":
            if p.addressing != "plain":
                raise NotImplementedError("alpha statistic: plain addressing only")
            res[tname] = G.alpha_batch(streams, c, seg=p.alpha_segment)
        else:
            raise ValueError(p.stat)
    return res


def run_pass(p, shards=None, sources=None):
    """Run pass p over the cache (optionally only some shard dirs / sources) -> data/derived/gpu_backend/passes/
    <name>/results.jsonl (one record per book: id, raw_id, source, file, n, {stat: {target: stats}}), hits.jsonl,
    shards_done.txt (resume), meta.json."""
    out = PASS_DIR / p.name
    out.mkdir(parents=True, exist_ok=True)
    done = set((out / "shards_done.txt").read_text().split()) if (out / "shards_done.txt").exists() else set()
    (out / "meta.json").write_text(json.dumps({**p.describe(), "updated": time.strftime("%Y-%m-%dT%H:%M:%S")},
                                              indent=1))
    for d in (shards or GS.iter_shards()):
        key = f"{d.parent.name}/{d.name}"
        if key in done or (sources and d.parent.name not in sources):
            continue
        t = time.time()
        meta = json.loads((d / "index.json").read_text())
        rows, arrs = GS.load_shard(d, (p.stream,))
        streams = [np.ascontiguousarray(a) for a in arrs[p.stream]]
        res = score_streams(p, streams)
        with open(out / "results.jsonl", "a") as f, open(out / "hits.jsonl", "a") as fh:
            for j, row in enumerate(rows):
                rec = {"id": row["id"], "raw_id": row["raw_id"], "source": meta["source"], "file": meta["file"],
                       "n": int(len(streams[j])), p.stat: {tn: res[tn][j] for tn in p.targets}}
                f.write(json.dumps(rec) + "\n")
                for tn in p.targets:
                    r = res[tn][j]
                    if r is not None and r["z"] >= p.z_hit:
                        fh.write(json.dumps({**rec, "target": tn, "z": r["z"], "start": r["start"]}) + "\n")
        with open(out / "shards_done.txt", "a") as f:
            f.write(key + "\n")
        print(f"{p.name} {key}: {len(rows)} books, {sum(len(x) for x in streams):,} positions, "
              f"{time.time() - t:.1f}s", flush=True)


def scan(name, variant, stat, targets=None, addressing="plain", z_hit=7.0):
    """CLI wrapper: a Pass over named targets of gutenberg_scan.TARGETS."""
    from beale.gutenberg_scan import TARGETS
    pool = {**TARGETS["quad"], **TARGETS["alpha"]}
    names = targets or ["B3", "B1_part2"]
    run_pass(Pass(name=name, stream=variant, targets={t: pool[t] for t in names}, stat=stat, addressing=addressing,
                  z_hit=z_hit, alpha_segment=1_000_000 if variant == "L" else 2_000_000))


def refine_k0(snapshot, out_path, part=None, pen=None, window=None, k=0):
    """drift_refine.candidates(k) (default k = 0: every book's top 3) with cached word streams (same shortlist,
    refinement and thresholds). Candidates whose book is not cached are counted in not_in_cache."""
    from beale import drift_refine as D
    pen = pen or D.DEFAULTS["pen"]
    cal = json.loads(D.CAL_PATH.read_text()) if D.CAL_PATH.exists() else {}
    tgs = D.TARGET_NAMES
    sl, skipped, n_books = D.shortlist(snapshot, k, tgs)
    K_total = {t: len(sl[t]) + skipped[t] for t in tgs}
    T = D.targets()
    allc = [x for t in tgs for x in sl[t]]
    if part:
        shards = sorted({(x["source"], x["file"]) for x in allc})
        keep = {sh for j, sh in enumerate(shards) if j % part[1] == part[0]}
        allc = [x for x in allc if (x["source"], x["file"]) in keep]
    cps = {t: D.Cipher(T[t]) for t in tgs}
    index = {}
    for d in GS.iter_shards():
        meta = json.loads((d / "index.json").read_text())
        for k_, row in enumerate(meta["books"]):
            index[(meta["source"], row["id"])] = (d, k_)
    by_dir = {}
    missing = []
    for x in allc:
        loc = index.get((x["source"], x["id"]))
        if loc is None:
            missing.append(x)
            continue
        by_dir.setdefault(loc[0], []).append((loc[1], x))
    res, t1, n_ref = [], time.time(), 0
    for d, items in by_dir.items():
        rows, arrs = GS.load_shard(d, ("w", "wh"))
        groups = {}
        for k_, x in items:
            groups.setdefault((k_, x["stat"], x["target"]), []).append(x)
        for (k_, st, t), xs in groups.items():
            W = np.ascontiguousarray(arrs["wh" if st == "quad_hs" else "w"][k_], np.int64)
            out, profs = D.refine_batch(W, cps[t], [x["start"] - 1 for x in xs], pen=pen, window=window)
            n_ref += len(xs)
            for j, x in enumerate(xs):
                r = D.summarise(W, cps[t], x["start"] - 1, out[j], profs[j], pen, x["mean"], x["sd"])
                r["decode"] = r["decode"][:150]
                rec = {**{kk: v for kk, v in x.items() if kk not in ("mean", "sd")}, "n_words_now": int(len(W)), **r}
                if k == 0 and r["gain"] < D.COMPACT_BELOW:
                    rec = {kk: rec[kk] for kk in ("target", "stat", "id", "start", "z_scan", "z_ref", "gain", "slips")}
                res.append(rec)
        print(f"{d.parent.name}/{d.name}: {n_ref} refined, {time.time() - t1:.0f}s", flush=True)
    summary = {}
    for t in tgs:
        R = [r for r in res if r.get("target") == t and "gain" in r]
        K = max(1, K_total[t])
        thr = {}
        tm = ((cal.get("null") or {}).get("targets") or {}).get(t, {}).get("tail_zconst_ge_3.5")
        if tm:
            thr = {f"a{a}": round(float(D.tail_threshold(tm, K, a)), 3) for a in D.ALPHAS}
            for r in R:
                r["flag_a0.01"] = bool(r["gain"] >= thr["a0.01"])
        R.sort(key=lambda r: -r["gain"])
        summary[t] = {"n_refined": len(R), "shortlist_size": K_total[t], "gain_thresholds": thr,
                      "n_flagged_a0.01": int(sum(r.get("flag_a0.01", False) for r in R)),
                      "top_by_gain": [{kk: r.get(kk) for kk in ("id", "title", "stat", "start", "z_scan", "z_ref",
                                                                 "gain", "slips", "profile", "decode")} for r in R[:10]]}
    out = {"snapshot": str(snapshot), "n_books_in_snapshot": n_books, "k_per_target": k, "part": part, "pen": pen,
           "streams": "data/derived/gpu_streams (gpu_pass.refine_k0)", "not_in_cache": len(missing),
           "secs": round(time.time() - t1, 1), "summary": summary,
           "candidates": sorted(res, key=lambda r: (r.get("target", ""), -r.get("gain", -99)))}
    Path(out_path).write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps({k_: v for k_, v in out.items() if k_ != "candidates"}, indent=1, default=float)[:4000])
    return out


def h231(name="h231", limit_shards=None):
    """The H231 half of reading_rules.numeric_worker from cached numeral values: per book, rng = default_rng(id)
    and reading_rules.h231_book(nv, rng, {B3, B1_part2}), so every field equals the worker's (it draws H231
    first). CPU numba (the alignment is ~17 ms/book; tokenizing was ~170 ms/book). Resumable per shard."""
    from beale import reading_rules as RR
    out = PASS_DIR / name
    out.mkdir(parents=True, exist_ok=True)
    done = set((out / "shards_done.txt").read_text().split()) if (out / "shards_done.txt").exists() else set()
    tg = {k: v for k, v in RR.targets().items() if k in ("B3", "B1_part2")}
    for j, d in enumerate(GS.iter_shards()):
        if limit_shards is not None and j >= limit_shards:
            break
        key = f"{d.parent.name}/{d.name}"
        if key in done:
            continue
        t = time.time()
        meta = json.loads((d / "index.json").read_text())
        rows, arrs = GS.load_shard(d, ("nv",))
        with open(out / "h231_results.jsonl", "a") as f:
            for row, T in zip(rows, arrs["nv"]):
                rng = np.random.default_rng(row["id"])
                rec = {"id": row["id"], "title": row.get("title", ""), "file": meta["file"], "source": meta["source"],
                       "n_numerals": int(len(T))}
                rec.update(RR.h231_book(np.ascontiguousarray(T, np.int64), rng, tg))
                rec["status"] = "ok"
                f.write(json.dumps(rec) + "\n")
        with open(out / "shards_done.txt", "a") as f:
            f.write(key + "\n")
        print(f"{key}: {len(rows)} books, {time.time() - t:.1f}s", flush=True)


def numeral(name="numeral", skip_done=True, limit_shards=None, compare=False):
    """reading_rules.score_body_numeral for every cached book, from the cached n / nh streams and numeral-density
    fields, on the GPU; records in the numeral workers' format -> passes/<name>/results.jsonl. Books with a
    z >= 7 are re-scored from source text by score_body_numeral itself (CPU) to produce their hits exactly.
    skip_done: leave out ids already recorded in data/derived/numeral_scan/results.jsonl (read only).
    compare: instead of skipping them, compare the GPU records with the recorded ones (parity check)."""
    from beale import reading_rules as RR
    from beale.gutenberg_scan import min_words
    out = PASS_DIR / name
    out.mkdir(parents=True, exist_ok=True)
    T1, T2 = RR._num_targets()
    mw = min_words(T1)
    recorded = {}
    if skip_done or compare:
        with open(ROOT / "data/derived/numeral_scan/results.jsonl", errors="replace") as f:
            for ln in f:
                try:
                    r = json.loads(ln)
                    recorded[int(r["id"])] = r
                except (ValueError, KeyError):
                    pass
    done = set((out / "shards_done.txt").read_text().split()) if (out / "shards_done.txt").exists() else set()
    cmp = {"compared": 0, "mismatches": []}
    for j, d in enumerate(GS.iter_shards()):
        if limit_shards is not None and j >= limit_shards:
            break
        key = f"{d.parent.name}/{d.name}"
        if key in done and not compare:
            continue
        t = time.time()
        meta = json.loads((d / "index.json").read_text())
        rows, arrs = GS.load_shard(d, ("n", "nh"))
        recs, ok1, hs = [], [], []
        for k, row in enumerate(rows):
            if compare and row["id"] not in recorded:
                recs.append(None)
                continue
            if skip_done and not compare and row["id"] in recorded:
                recs.append(None)
                continue
            n = np.asarray(arrs["n"][k])
            f = {"id": row["id"], "title": row.get("title", ""), "file": meta["file"], "source": meta["source"],
                 "raw_id": row["raw_id"], "tok": "v3+numerals", "n_words": int(len(n)),
                 "n_numerals": row["n_numerals"], "max_numerals_in_3000": row["max_numerals_in_3000"],
                 "n_words_v3": row["n_words_v3"]}
            if row["max_numerals_in_3000"] < RR.NUM_MIN:
                f["status"] = "sparse"
            elif len(n) < mw:
                f["status"] = "too_short"
            else:
                f["status"] = "ok"
                ok1.append(k)
                if len(arrs["nh"][k]) != len(n):
                    hs.append(k)
            recs.append(f)
        r1 = G.scan_words_gpu([np.ascontiguousarray(arrs["n"][k]) for k in ok1], T1)
        for k, r in zip(ok1, r1):
            recs[k].update(r)
        r2 = G.scan_words_gpu([np.ascontiguousarray(arrs["nh"][k]) for k in hs], T2)
        for k, r in zip(hs, r2):
            recs[k]["n_words_hs"] = int(len(arrs["nh"][k]))
            recs[k]["quad_hs"], recs[k]["alpha_hs"] = r["quad"], r["alpha"]
        if compare:
            for rec in recs:
                if rec is None:
                    continue
                old = recorded[rec["id"]]
                cmp["compared"] += 1
                for fld in ("status", "n_words", "n_numerals", "max_numerals_in_3000", "n_words_v3", "n_words_hs"):
                    if old.get(fld) != rec.get(fld):
                        cmp["mismatches"].append([rec["id"], fld, old.get(fld), rec.get(fld)])
                for stat in ("quad", "alpha", "quad_hs", "alpha_hs"):
                    for tn, v in (old.get(stat) or {}).items():
                        g = (rec.get(stat) or {}).get(tn)
                        if (v is None) != (g is None) or (v is not None and (
                                v["start"] != g["start"] or round(v["z"], 3) != round(g["z"], 3))):
                            cmp["mismatches"].append([rec["id"], stat, tn, v and v["z"], g and g["z"]])
            print(f"{key}: compared {cmp['compared']}, mismatches {len(cmp['mismatches'])}", flush=True)
            continue
        hot = [rec for rec in recs if rec is not None and any(
            v and v["z"] >= 7.0 for stat in ("quad", "alpha", "quad_hs", "alpha_hs") for v in (rec.get(stat) or {}).values())]
        hits = []
        if hot:   # exact hit records from the source text, by the CPU function itself
            from beale.ngram import strip_gutenberg
            want = {rec["raw_id"]: rec for rec in hot}
            sub = {"books": [r for r in rows if r["raw_id"] in want], "file": meta["file"]}
            for kk, text in GS._texts_of_shard(d, sub):
                rec = want[sub["books"][kk]["raw_id"]]
                _, hh = RR.score_body_numeral(rec["id"], rec["title"], strip_gutenberg(text))
                for h in hh:
                    h["source"] = meta["source"]
                hits += hh
                rec["n_hits"] = len(hh)
        with open(out / "results.jsonl", "a") as f:
            for rec in recs:
                if rec is not None:
                    rec.setdefault("n_hits", 0)
                    rec["t"] = time.strftime("%Y-%m-%dT%H:%M:%S")
                    f.write(json.dumps(rec) + "\n")
        with open(out / "hits.jsonl", "a") as f:
            for h in hits:
                f.write(json.dumps(h) + "\n")
        with open(out / "shards_done.txt", "a") as f:
            f.write(key + "\n")
        print(f"{key}: {sum(r is not None for r in recs)} books, {len(hits)} hits, {time.time() - t:.1f}s", flush=True)
    if compare:
        (ROOT / "data/derived/gpu_backend/numeral_check.json").write_text(json.dumps(cmp, indent=1))
    return cmp


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("check")
    a.add_argument("--shards", type=int, default=2)
    a = sub.add_parser("scan")
    a.add_argument("name")
    a.add_argument("--variant", default="w")
    a.add_argument("--stat", default="quad", choices=["quad", "alpha"])
    a.add_argument("--targets", default="B3,B1_part2")
    a.add_argument("--addressing", default="plain", choices=["plain", "relative"])
    a.add_argument("--z-hit", type=float, default=7.0)
    a = sub.add_parser("numeral")
    a.add_argument("--name", default="numeral")
    a.add_argument("--all", action="store_true", help="do not skip ids the CPU rescan already recorded")
    a.add_argument("--compare", action="store_true", help="parity check against the CPU rescan's records")
    a.add_argument("--shards", type=int, default=None)
    a = sub.add_parser("h231")
    a.add_argument("--name", default="h231")
    a = sub.add_parser("refine-k0")
    a.add_argument("--snapshot", required=True)
    a.add_argument("--out", default=str(ROOT / "data/derived/gpu_backend/drift_refine_k0.json"))
    a.add_argument("--part", default=None)
    a.add_argument("--k", type=int, default=0)
    args = ap.parse_args(argv)
    if args.cmd == "check":
        check(args.shards)
    elif args.cmd == "numeral":
        numeral(args.name, skip_done=not args.all, limit_shards=args.shards, compare=args.compare)
    elif args.cmd == "h231":
        h231(args.name)
    elif args.cmd == "scan":
        scan(args.name, args.variant, args.stat, args.targets.split(","), args.addressing, args.z_hit)
    else:
        part = tuple(int(x) for x in args.part.split("/")) if args.part else None
        refine_k0(args.snapshot, args.out, part, k=args.k)


if __name__ == "__main__":
    main()
