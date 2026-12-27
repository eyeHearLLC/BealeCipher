"""Blind challenge, solver ("blue") side.

A separate agent (the planter, "red") writes data/derived/blind_challenge/challenges.json: synthetic ciphers shaped
like B3 or B1 part 2, some keyed to a book in the stream cache, some decoys. Its answers stay in
data/derived/blind_challenge/sealed/, which this module never reads except in `score`.

This module runs the same end-to-end pipeline the real ciphers got, with nothing chosen by hand:

  scan    word-initial sliding scan of every cached book, hyphens joined (w) and split (wh)   [GPU, gpu_pass.Pass]
  refine  slip-tolerant refinement of every English-baseline book's top 3 starts per stream   [CPU, drift_refine]
  report  A1 flags (scan z >= 7.0; refinement gain >= the alpha = 0.01 threshold for the number of candidates),
          the decode tag (decode_ioc <= 0.12) and held-out halves (A2, both >= 3.0) -> blue_report.json + its sha256
  score   compare blue_report.json with the sealed answers (run only after the report's hash is written)

Nothing here scores the real ciphers. Existing modules are imported, not changed.

  .venv/bin/python -m beale.blind_challenge scan            # outside the command sandbox (Metal)
  NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.blind_challenge refine [--part i/n]
  NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.blind_challenge report
  .venv/bin/python -m beale.blind_challenge score
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
BC = ROOT / "data/derived/blind_challenge"
CH = BC / "challenges.json"
PASSES = BC / "passes"
REFINE = BC / "refine"
REPORT = BC / "blue_report.json"
SEALED = BC / "sealed"
ENGLISH = ROOT / "data/derived/scan_final/results_english_baseline.jsonl"

Z_HIT = 7.0          # acceptance rule A1, sliding-start key scan
ALPHA = 0.01         # family-wise level for the refinement gain
A2_MIN = 3.0         # acceptance rule A2
IOC_MAX = 0.12       # acceptance rule A4, decode tag
NEAR = 12            # a start within +-NEAR words of the truth counts as the true start (refinement window)
KEEP_BELOW = 1.5     # refinement rows below this gain are stored compactly
STREAMS = (("w", "quad"), ("wh", "quad_hs"))


def load_challenges(path=CH):
    d = json.loads(Path(path).read_text())
    out = {}
    for k, v in d["challenges"].items():
        assert v["shape"] in ("B3", "B1_part2"), v["shape"]
        out[k] = {"numbers": np.asarray(v["numbers"], np.int64), "shape": v["shape"]}
    return out


def _jsonl(p):
    if not Path(p).exists():
        return
    with open(p, encoding="utf-8", errors="replace") as f:
        for ln in f:
            try:
                yield json.loads(ln)
            except ValueError:
                continue


# ------------------------------------------------------------------------------------------------ scan
def scan(path=CH, limit_shards=None, pass_dir=PASSES):
    from beale import gpu_pass as GP
    from beale import gpu_streams as GS
    GP.PASS_DIR = Path(pass_dir)
    ch = load_challenges(path)
    shards = list(GS.iter_shards())
    if limit_shards:
        shards = shards[:limit_shards]
    for st, _ in STREAMS:
        GP.run_pass(GP.Pass(name=f"scan_{st}", stream=st, targets={k: v["numbers"] for k, v in ch.items()},
                            stat="quad", z_hit=Z_HIT), shards=shards)


# ------------------------------------------------------------------------------------------------ refine
def english_set():
    return {(r.get("source", ""), int(r["id"])) for r in _jsonl(ENGLISH) if r.get("status") == "ok"}


def refine(path=CH, part=None, pass_dir=PASSES, out_dir=REFINE, english_only=True):
    from beale import drift_refine as D
    from beale import gpu_streams as GS
    ch = load_challenges(path)
    cps = {k: D.Cipher(v["numbers"]) for k, v in ch.items()}
    eng = english_set() if english_only else None
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tag = f".part{part[0]}of{part[1]}" if part else ""
    donef = out_dir / f"shards_done{tag}.txt"
    done = set(donef.read_text().split()) if donef.exists() else set()
    by_shard = {}
    for st, key in STREAMS:
        for r in _jsonl(Path(pass_dir) / f"scan_{st}" / "results.jsonl"):
            if eng is not None and (r["source"], int(r["id"])) not in eng:
                continue
            by_shard.setdefault((r["source"], r["file"]), {}).setdefault(int(r["id"]), {})[st] = r["quad"]
    dirs = sorted(GS.iter_shards())
    pen = D.DEFAULTS["pen"]
    t0 = time.time()
    for j, d in enumerate(dirs):
        key = f"{d.parent.name}/{d.name}"
        if key in done or (part and j % part[1] != part[0]):
            continue
        meta = json.loads((d / "index.json").read_text())
        books = by_shard.get((meta["source"], meta["file"]))
        rows_out = []
        if books:
            rows, arrs = GS.load_shard(d, ("w", "wh"))
            for k_, row in enumerate(rows):
                e = books.get(int(row["id"]))
                if not e:
                    continue
                for st, stat in STREAMS:
                    if st not in e:
                        continue
                    W = np.ascontiguousarray(arrs[st][k_], np.int64)
                    for t, cp in cps.items():
                        x = e[st].get(t)
                        if not x:
                            continue
                        starts = [int(s) - 1 for s, _ in x["top3"]]
                        out, profs = D.refine_batch(W, cp, starts, pen=pen)
                        for i, s in enumerate(starts):
                            r = D.summarise(W, cp, s, out[i], profs[i], pen, x["mean"], x["sd"])
                            rec = {"target": t, "stat": stat, "source": meta["source"], "file": meta["file"],
                                   "id": int(row["id"]), "title": row.get("title", ""), "start": s + 1,
                                   "z_scan": float(x["top3"][i][1]), "z_const": round(float(r["z_const"]), 3),
                                   "z_ref": round(float(r["z_ref"]), 3), "gain": round(float(r["gain"]), 3),
                                   "slips": r["slips"]}
                            if r["gain"] >= KEEP_BELOW:
                                rec["profile"], rec["decode"] = r["profile"], r["decode"][:200]
                            rows_out.append(rec)
        with open(out_dir / f"rows{tag}.jsonl", "a") as f:
            for rec in rows_out:
                f.write(json.dumps(rec) + "\n")
        with open(donef, "a") as f:
            f.write(key + "\n")
        print(f"refine {key}: {len(rows_out)} candidates, {time.time() - t0:.0f}s", flush=True)


# ------------------------------------------------------------------------------------------------ report
def _stream(source, file, book_id, st):
    from beale import gpu_streams as GS
    for d in GS.iter_shards():
        meta = json.loads((d / "index.json").read_text())
        if meta["source"] != source or meta["file"] != file:
            continue
        rows, arrs = GS.load_shard(d, (st,))
        for k_, row in enumerate(rows):
            if int(row["id"]) == int(book_id):
                return np.ascontiguousarray(arrs[st][k_], np.int64)
    raise KeyError((source, file, book_id))


def a2_plain(W, c, seed=0):
    from beale.scan_triage import a2
    return a2(W, c, np.random.default_rng(seed))


def a2_refined(W, c, seed=0, top=3):
    """A2 for a slipped key: with one half of the numbers only, slide over the book, refine its top 3 starts and
    keep the best penalized score; decode the other half with that start and slip profile (a decade the fitted
    half does not occupy takes the offset of the nearest fitted decade below it, or the first); z against shuffles."""
    from beale import drift_refine as D
    from beale.m6_keysearch import P4, slide_scores
    from beale.scan_triage import zshuf
    rng = np.random.default_rng(seed)
    c = np.asarray(c, np.int64)
    h = len(c) // 2
    out = []
    for fit, test in ((c[:h], c[h:]), (c[h:], c[:h])):
        cp = D.Cipher(fit)
        sc = np.asarray(slide_scores(W, fit, P4))
        k = min(top, len(sc))
        starts = np.argpartition(sc, len(sc) - k)[len(sc) - k:]
        o, profs = D.refine_batch(W, cp, starts, pen=D.DEFAULTS["pen"])
        b = int(np.argmax(o[:, 0] - D.DEFAULTS["pen"] * o[:, 1]))
        s, prof = int(starts[b]), profs[b]
        tb = (test - 1) // cp.block
        j = np.clip(np.searchsorted(cp.ublocks, tb, side="right") - 1, 0, cp.nbk - 1)
        idx = s + test - 1 + prof[j]
        dec = W[idx[(idx >= 0) & (idx < len(W))]]
        dec = dec[(dec >= 0) & (dec < 26)]
        out.append({"start_fit": s + 1, "z_heldout": round(float(zshuf(dec, rng)), 2)})
    return out


def _ioc(dec):
    n = np.bincount(dec, minlength=26).astype(float)
    return float((n * (n - 1)).sum() / max(1.0, len(dec) * (len(dec) - 1)))


def report(path=CH, pass_dir=PASSES, refine_dir=REFINE, out_path=REPORT):
    from beale import drift_refine as D
    ch = load_challenges(path)
    cal = json.loads(D.CAL_PATH.read_text())["null"]["targets"]
    flags = {t: [] for t in ch}
    n_books = {}
    # A1, scan hits (every cached book, as in the real scan)
    for st, stat in STREAMS:
        n_books[st] = sum(1 for _ in _jsonl(Path(pass_dir) / f"scan_{st}" / "results.jsonl"))
        for h in _jsonl(Path(pass_dir) / f"scan_{st}" / "hits.jsonl"):
            flags[h["target"]].append({"route": "scan", "stat": stat, "stream": st, "source": h["source"],
                                       "file": h["file"], "id": int(h["id"]), "start": int(h["start"]),
                                       "z": float(h["z"])})
    # A1, refinement flags
    K = {t: 0 for t in ch}
    best = {t: None for t in ch}
    rows = [r for f in sorted(Path(refine_dir).glob("rows*.jsonl")) for r in _jsonl(f)]
    for r in rows:
        K[r["target"]] += 1
    thr = {t: float(D.tail_threshold(cal[ch[t]["shape"]]["tail_zconst_ge_3.5"], max(1, K[t]), ALPHA)) for t in ch}
    for r in rows:
        t = r["target"]
        if best[t] is None or r["gain"] > best[t]["gain"]:
            best[t] = {k: r.get(k) for k in ("id", "title", "stat", "start", "z_scan", "z_ref", "gain", "slips")}
        if r["gain"] >= thr[t]:
            flags[t].append({"route": "refine", "stat": r["stat"], "stream": "wh" if r["stat"] == "quad_hs" else "w",
                             "source": r["source"], "file": r["file"], "id": r["id"], "title": r.get("title"),
                             "start": r["start"], "gain": r["gain"], "z_ref": r["z_ref"], "z_scan": r["z_scan"],
                             "slips": r["slips"], "decode": r.get("decode")})
    out = {"protocol": "data/derived/blind_challenge/protocol_frozen.md", "z_hit": Z_HIT, "alpha": ALPHA,
           "books_scanned": n_books, "challenges": {}}
    # tags and A2. A2 depends on (book copy, stream, challenge) only, so it is computed once per such triple, and
    # only where the decode tag passes (a claim needs both, so the claims are the same as computing it everywhere).
    from beale import gpu_streams as GS
    sdir = {}
    for d in GS.iter_shards():
        meta = json.loads((d / "index.json").read_text())
        sdir[(meta["source"], meta["file"])] = d
    groups = {}
    for t in ch:
        for f in flags[t]:
            f["target"] = t
            groups.setdefault((f["source"], f["file"]), []).append(f)
    a2c, n_a2, t0 = {}, 0, time.time()
    for gi, (sk, fs) in enumerate(sorted(groups.items())):
        rows, arrs = GS.load_shard(sdir[sk], tuple(sorted({f["stream"] for f in fs})))
        pos = {}
        for k_, row in enumerate(rows):
            pos.setdefault(int(row["id"]), k_)
        for f in fs:
            c = ch[f["target"]]["numbers"]
            W = np.ascontiguousarray(arrs[f["stream"]][pos[int(f["id"])]], np.int64)
            if f["route"] == "scan":
                idx = f["start"] - 1 + c - 1
                dec = W[idx[(idx >= 0) & (idx < len(W))]]
            else:
                dec = np.array([ord(x) - 97 for x in (f.get("decode") or "") if "a" <= x <= "z"], np.int64)
            dec = dec[(dec >= 0) & (dec < 26)]
            f["decode_ioc"] = round(_ioc(dec), 4) if len(dec) > 1 else None
            f["tag_ok"] = bool(f["decode_ioc"] is not None and f["decode_ioc"] <= IOC_MAX)
            f["a2"], f["a2_pass"] = None, False
            if f["tag_ok"]:
                key = (sk, int(f["id"]), f["stream"], f["target"], f["route"])
                if key not in a2c:
                    a2c[key] = a2_plain(W, c) if f["route"] == "scan" else a2_refined(W, c)
                    n_a2 += 1
                f["a2"] = a2c[key]
                f["a2_pass"] = bool(all(np.isfinite(x["z_heldout"]) and x["z_heldout"] >= A2_MIN for x in f["a2"]))
        if gi % 10 == 0:
            print(f"report: shard group {gi + 1}/{len(groups)}, {n_a2} A2 checks, {time.time() - t0:.0f}s", flush=True)
    for t, v in ch.items():
        fl = flags[t]
        ok = [f for f in fl if f["tag_ok"] and f["a2_pass"]]
        ok.sort(key=lambda f: -(f.get("z") or f.get("z_ref") or 0))
        out["challenges"][t] = {"shape": v["shape"], "n_refined": K[t], "gain_threshold": round(thr[t], 3),
                                "best_refined": best[t], "n_flags": len(fl), "flags": fl,
                                "claim": ({k: ok[0][k] for k in ("source", "file", "id", "stream", "start", "route")}
                                          if ok else None)}
    s = json.dumps(out, indent=1, default=float)
    Path(out_path).write_text(s)
    Path(str(out_path) + ".sha256").write_text(hashlib.sha256(s.encode()).hexdigest() + "\n")
    for t, r in out["challenges"].items():
        print(t, r["shape"], "flags", r["n_flags"], "claim", r["claim"], "best gain", (r["best_refined"] or {}).get("gain"),
              "thr", r["gain_threshold"])
    return out


# ------------------------------------------------------------------------------------------------ score
def score(out_path=None):
    """Unseal. Only after blue_report.json and its hash exist."""
    assert REPORT.exists() and Path(str(REPORT) + ".sha256").exists(), "write the report first"
    rep = json.loads(REPORT.read_text())
    ans = json.loads((SEALED / "answers.json").read_text())["answers"]
    res = {}
    for t, a in ans.items():
        r = rep["challenges"][t]
        keyed = a.get("gutenberg_id") is not None

        def hit(f):
            if not keyed or int(f["id"]) != int(a["gutenberg_id"]):
                return False
            slack = NEAR + int(a.get("start_slack", 0))
            ts = [x for x in a.get("true_starts", []) if x["stream"] == f["stream"]
                  and (x.get("source") in (None, f["source"])) and (x.get("file") in (None, f["file"]))]
            return any(abs(int(f["start"]) - int(x["start"])) <= slack for x in ts)
        fl = r["flags"]
        res[t] = {"tier": a.get("tier"), "shape": r["shape"], "keyed": keyed,
                  "a1_true_flag": any(hit(f) for f in fl),
                  "a1_true_flag_routes": sorted({f["route"] for f in fl if hit(f)}),
                  "true_flag_a2_pass": any(hit(f) and f["a2_pass"] and f["tag_ok"] for f in fl),
                  "claim_correct": bool(r["claim"] and hit(r["claim"])),
                  "false_flags": sum(1 for f in fl if not hit(f)),
                  "false_claim": bool(r["claim"] and not hit(r["claim"])),
                  "best_refined": r["best_refined"],
                  "answer": {k: v for k, v in a.items() if k != "plaintext"}}
    p = Path(out_path or (BC / "score.json"))
    p.write_text(json.dumps(res, indent=1, default=float))
    for t, x in res.items():
        print(t, x["tier"], x["shape"], "found(A1)" if x["a1_true_flag"] else "missed" if x["keyed"] else "decoy",
              x["a1_true_flag_routes"], "A2 ok" if x["true_flag_a2_pass"] else "", "false flags", x["false_flags"],
              "FALSE CLAIM" if x["false_claim"] else "")
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("scan")
    a.add_argument("--challenges", default=str(CH))
    a.add_argument("--shards", type=int, default=None)
    a.add_argument("--pass-dir", default=str(PASSES))
    a = sub.add_parser("refine")
    a.add_argument("--challenges", default=str(CH))
    a.add_argument("--part", default=None)
    a.add_argument("--pass-dir", default=str(PASSES))
    a.add_argument("--out-dir", default=str(REFINE))
    a.add_argument("--all-books", action="store_true")
    a = sub.add_parser("report")
    a.add_argument("--challenges", default=str(CH))
    a.add_argument("--pass-dir", default=str(PASSES))
    a.add_argument("--refine-dir", default=str(REFINE))
    a.add_argument("--out", default=str(REPORT))
    sub.add_parser("score")
    args = ap.parse_args(argv)
    if args.cmd == "scan":
        scan(args.challenges, args.shards, args.pass_dir)
    elif args.cmd == "refine":
        part = tuple(int(x) for x in args.part.split("/")) if args.part else None
        refine(args.challenges, part, args.pass_dir, args.out_dir, english_only=not args.all_books)
    elif args.cmd == "report":
        report(args.challenges, args.pass_dir, args.refine_dir, args.out)
    else:
        score()


if __name__ == "__main__":
    sys.exit(main())
