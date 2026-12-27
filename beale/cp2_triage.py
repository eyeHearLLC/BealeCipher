"""M8.17 triage of the corpus_passes2 runs and the H099 / H100 rescans, under results/acceptance_rule.md.

Order (acceptance rule, Process): tags -> A4 (artifact, by eye on the key units) -> A2 (held-out halves) -> ...
  * hits = z >= the row's frozen threshold (corpus_passes2 runs) or z >= 7 (the original passes in the rescans);
  * tags: gutenberg_scan.triage on the decode and, for word-unit streams, the key span (decode_ioc, index_like,
    cap_density, likely_artifact);
  * A2 for every untagged hit: cp2_run.a2_generic (start fixed on one half of the numbers, the other half decoded
    there and scored against 400 shuffles; both directions must reach z >= 3.0);
  * slip refinement (drift_refine) where its slip model and calibration apply: word-count streams with plain
    addressing (H104 rev / rev_hs; H107 apos / contr / nohead and their _hs forms), targets B3 and B1 part 2.
    Candidates: every book's top start per test, ranked by z, top K = 300 per target, separately for books whose
    stream looks English (main-scan B3 baseline mean > -7.8) and other Latin-alphabet books (-9.0 < mean <= -7.8);
    non-Latin-script books are excluded (letters fold to x). Flag: gain >= drift_refine's calibrated family-wise
    threshold at the list's K (alpha 0.01).

    .venv/bin/python -I beale/cp2_triage.py [--k 300]   -> data/derived/corpus_passes2/triage.json
"""
import glob
import time
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale.corpus_passes2 import OUT, ROWS, target_offsets  # noqa: E402

REFINE_STREAMS = {"rev", "rev_hs", "apos", "apos_hs", "contr", "contr_hs", "nohead", "nohead_hs"}
ENGLISH_MEAN, NONLATIN_MEAN = -7.8, -9.0


def _jsonl(pattern):
    out = []
    for f in sorted(glob.glob(str(pattern))):
        for ln in open(f, errors="replace"):
            try:
                out.append(json.loads(ln))
            except ValueError:
                pass
    return out


def baseline_means():
    """id -> the main scan's B3 quad baseline mean (scan_triage's language split)."""
    m = {}
    with open(ROOT / "data/derived/scan_final/results_final.jsonl", errors="replace") as f:
        for ln in f:
            r = json.loads(ln)
            q = (r.get("quad") or {}).get("B3")
            if q:
                m[int(r["id"])] = q["mean"]
    for r in _jsonl(OUT / "rescan" / "results.jsonl"):
        q = ((r.get("word") or {}).get("quad") or {}).get("B3")
        if q:
            m[int(r["id"])] = q["mean"]
    return m


def lang_class(mean):
    if mean is None:
        return "unknown"
    return "english" if mean > ENGLISH_MEAN else ("other_latin" if mean > NONLATIN_MEAN else "non_latin")


_COPIES = {}


def _copies():
    if not _COPIES:
        with open(ROOT / "data/derived/scan_final/results_final.jsonl", errors="replace") as f:
            for ln in f:
                r = json.loads(ln)
                if str(r.get("source", "")).startswith("hf:") and r.get("status") in ("ok", "too_short"):
                    _COPIES[int(r["id"])] = (r["source"], r["file"], r.get("raw_id"))
    return _COPIES


def _book_for(key, cache={}):
    """Reload one book (by run key) from the copy the run used."""
    if key in cache:
        return cache[key]
    from beale.corpus_passes2 import Book
    from beale.cp2_run import gs_decode, mirror_fetched
    if not key.startswith("pg"):
        return None
    bid = int(key[2:])
    mir = mirror_fetched()
    if bid in mir:
        b = Book(gs_decode(mir[bid].read_bytes()))
    else:  # the local copy the main scan used (read only; reading_rules.load_book would write a cache file)
        from beale.drift_refine import load_books
        src, shard, raw = _copies()[bid]
        b = Book(load_books({(src, shard): {bid: raw}})[(src, bid)])
    cache.clear()
    cache[key] = b
    return b


def a2_hits(hits, log=print):
    from beale.cp2_run import a2_generic
    out = []
    for h in hits:
        if h.get("likely_artifact"):
            continue
        b = _book_for(h["key"])
        if b is None:
            out.append({**h, "a2": None, "a2_note": "period document: rerun from its source"})
            continue
        off, _ = target_offsets(h["target"])
        Sx = b.stream(h["stream"])
        a2 = a2_generic(Sx, off, h["table"], h["wrap"])
        rec = {k: h[k] for k in ("key", "title", "row", "stream", "target", "z", "start")}
        rec.update(a2=a2, a2_pass=all(x["z_heldout"] >= 3.0 for x in a2), decoded=h["decoded"][:80])
        out.append(rec)
        log(f"A2 {h['key']} {h['row']} {h['stream']}|{h['target']} z {h['z']}: "
            f"{a2[0]['z_heldout']:+.2f} / {a2[1]['z_heldout']:+.2f}")
    return out


def refine_lists(results, means, k=300, log=print):
    from beale import drift_refine as DR
    cal = json.loads(DR.CAL_PATH.read_text())
    cands = {}
    for r in results:
        if not r["key"].startswith("pg"):
            cls = "unknown"
        else:
            cls = lang_class(means.get(int(r["key"][2:])))
        if cls in ("non_latin",):
            continue
        for row in ("H104", "H107"):
            for kk, v in (r["res"].get(row) or {}).items():
                if not isinstance(v, dict):
                    continue
                st, tg = kk.split("|")
                if st not in REFINE_STREAMS or tg not in ("B3", "B1_part2"):
                    continue
                cands.setdefault((cls, tg), []).append({"key": r["key"], "title": r["title"], "row": row, "stream": st,
                                                        "target": tg, "start": v["start"], "z_scan": v["z"],
                                                        "mean": v["mean"], "sd": v["sd"]})
    out = {}
    for (cls, tg), xs in sorted(cands.items()):
        xs.sort(key=lambda x: -x["z_scan"])
        top = xs[:k]
        K = len(top)
        tm = cal["null"]["targets"][tg]["tail_zconst_ge_3.5"]
        thr = float(DR.tail_threshold(tm, max(1, K), 0.01))
        res = []
        cp = DR.Cipher(target_offsets(tg)[1])
        for x in sorted(top, key=lambda x: x["key"]):  # one book load per book
            b = _book_for(x["key"])
            if b is None:
                continue
            W = np.asarray(b.stream(x["stream"]), np.int64)
            r = DR.refine(W, cp, x["start"], x["mean"], x["sd"])
            res.append({**x, "gain": round(r["gain"], 3), "z_ref": round(r["z_ref"], 3), "slips": r["slips"],
                        "decode": r["decode"][:100], "flag": bool(r["gain"] >= thr)})
        res.sort(key=lambda x: -x["gain"])
        out[f"{cls}|{tg}"] = {"K": K, "n_candidates_all": len(xs), "gain_threshold_a0.01": round(thr, 3),
                             "n_flagged": sum(x["flag"] for x in res), "top": res[:10]}
        log(f"refine {cls} {tg}: K {K}, best gain {res[0]['gain'] if res else None}, thr {thr:.2f}, "
            f"flagged {out[f'{cls}|{tg}']['n_flagged']}")
    return out


def rescan_hits(log=print):
    """Hits of the original passes on the mirror copies: tags, then A2 (scan_triage's method) for untagged quad hits."""
    from beale.cp2_run import a2_generic
    hits = _jsonl(OUT / "rescan" / "hits.jsonl")
    out = []
    for h in hits:
        rec = {k: h.get(k) for k in ("id", "title", "pass", "group", "stat", "target", "z", "hyphens",
                                     "likely_artifact", "decode_ioc", "index_like", "cap_density")}
        if not h.get("likely_artifact") and h.get("stat") == "quad":
            b = _book_for(f"pg{h['id']}")
            if h["pass"] == "word":
                st = "wh" if h.get("hyphens") == "split" else "w"
                Sx = b.stream(st)
            elif h["pass"] == "letter":
                Sx = b.stream("L")
            else:
                from beale.reading_rules import numeral_initials
                Sx = numeral_initials(b.body, split_hyphens=h.get("hyphens") == "split").astype(np.uint8)
            off, _ = target_offsets(h["target"])
            rec["a2"] = a2_generic(Sx, off, "en26", False)
            rec["a2_pass"] = all(x["z_heldout"] >= 3.0 for x in rec["a2"])
            log(f"rescan A2 #{h['id']} {h['pass']} {h['target']} z {h['z']}: {rec['a2']}")
        out.append(rec)
    return out


def main(k=300, log=print):
    results = _jsonl(OUT / "run" / "results_*.jsonl")
    hits = _jsonl(OUT / "run" / "hits_*.jsonl")
    means = baseline_means()
    tri = {"n_book_records": len(results), "n_hits": len(hits),
           "hits_by_row": {r: sum(1 for h in hits if h["row"] == r) for r in ROWS},
           "tagged_artifacts": sum(1 for h in hits if h.get("likely_artifact")),
           "a2": a2_hits(hits, log), "refine": refine_lists(results, means, k, log), "rescan": rescan_hits(log)}
    (OUT / "triage.json").write_text(json.dumps(tri, indent=1, default=float))
    log(f"-> {OUT / 'triage.json'}")
    return tri


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=300)
    main(ap.parse_args().k)


# ============================================================================================ full triage (2026-12-05)
MISSING_MAX = 0.30  # A4: a decode with > 30% units that carry no letter comes from a table of numerals or punctuation


def _period_text(key, cache={}):
    """Reload a period document by run key 'period/<source>/<doc id>' (cleaned as the run did)."""
    if key in cache:
        return cache[key]
    from beale.cp2_run import PERIOD
    from beale.period_corpora import iter_docs, prepare
    _, name, doc_id = key.split("/", 2)
    kinds = [k for n, k in PERIOD if n == name]
    for kind in kinds:
        for d, raw in iter_docs(ROOT / "data/raw/period_corpora" / name, kind):
            if d == doc_id:
                cache.clear()
                cache[key] = prepare(raw, kind=kind, units=False)[0]
                return cache[key]
    return None


def full_triage(rows=None, log=print, name="triage_full.json"):
    """Every hit of the corpus_passes2 runs: script class -> tags -> A4 (missing-letter share) -> A2.
    Script class from the book's own word-initial baseline (mean quadgram score of its w / rev decodes):
    > -7.8 English, (-9.0, -7.8] other Latin, <= -9.0 non-Latin (letters fold to x: excluded, as in M8.2)."""
    from beale.corpus_passes2 import Book
    from beale.cp2_run import a2_generic
    means = json.loads((OUT / "book_baseline_means.json").read_text()) if (OUT / "book_baseline_means.json").exists() \
        else {}
    hits = _jsonl(OUT / "run" / "hits_*.jsonl")
    if rows:
        hits = [h for h in hits if h["row"] in rows]
    out, summary = [], {}
    by_book = {}
    for h in hits:
        cls = lang_class(means.get(h["key"]))
        miss = h["decoded"].count("_") / max(1, len(h["decoded"]))
        if cls == "non_latin":
            v = "excluded: non-Latin script"
        elif h.get("likely_artifact"):
            v = "tags (artifact)"
        elif miss > MISSING_MAX:
            v = "A4: numeral / punctuation table"
        else:
            v = "A2"
        rec = {k: h[k] for k in ("key", "title", "row", "stream", "target", "table", "wrap", "z", "start")}
        rec.update(cls=cls, verdict=v, missing_share=round(miss, 2), decoded=h["decoded"][:60],
                   key_units=" ".join(h.get("key_units") or [])[:100])
        out.append(rec)
        if v == "A2":
            by_book.setdefault(h["key"], []).append(rec)
    for key, recs in by_book.items():
        if key.startswith("period/"):
            t = _period_text(key)
            b = Book(t, has_header=False) if t else None
        else:
            b = _book_for(key)
        for rec in recs:
            if b is None:
                rec["a2"] = None
                continue
            off, _ = target_offsets(rec["target"])
            rec["a2"] = a2_generic(b.stream(rec["stream"]), off, rec["table"], rec["wrap"])
            rec["a2_pass"] = all(x["z_heldout"] >= 3.0 for x in rec["a2"])
            log(f"A2 {key} {rec['row']} {rec['stream']}|{rec['target']} z {rec['z']}: {rec['a2']}")
    for rec in out:
        s = summary.setdefault(rec["row"], {})
        k = rec["verdict"] if rec["verdict"] != "A2" else ("A2 pass" if rec.get("a2_pass") else "A2 fail")
        s[k] = s.get(k, 0) + 1
    res = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "n_hits": len(out), "summary": summary,
           "a2_tested": [r for r in out if r["verdict"] == "A2"]}
    (OUT / name).write_text(json.dumps(res, indent=1, default=float))
    log(json.dumps(summary, indent=1))
    return res
