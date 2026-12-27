"""M8.71 (H289) phase 2: two-scan OCR rate of 12 American State Papers volumes.

LOC text (first scan, 1998 reprint) against the Internet Archive text (second scan, 1832-34 printing),
whole volume, with M8.37's aligner (m837_period_web.measure_seq); rate = pair rate / 2 as M8.44 did.
Rule frozen in results/asp_ocr.md before this ran. No downloads; reads files held locally.
  .venv/bin/python beale/m871_measure.py align llsp011      (one volume; resumable, appends data/derived/asp_ocr/align.jsonl)
  .venv/bin/python beale/m871_measure.py aggregate          (row pooled rate, closure line; writes results/asp_ocr.json)
"""
import json, os, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DER = ROOT / "data/derived/asp_ocr"
LOC = ROOT / "data/raw/period_web/W005"
IA = ROOT / "data/raw/asp_ocr"


def manifest():
    rows = [ln.rstrip("\n").split("\t") for ln in (ROOT / "data/raw/asp_ocr.planned_manifest.tsv").read_text().splitlines()]
    return {r[0]: r[1] for r in rows[1:]}


def cmd_align(vol):
    from beale import edition_drift as ED
    from beale import m836_period_targets as M1
    from beale import m837_period_web as W
    from beale.m6_keysearch import tokenize, word_initials
    DER.mkdir(parents=True, exist_ok=True)
    out = DER / "align.jsonl"
    if out.exists() and any(json.loads(ln)["volume"] == vol for ln in out.read_text().splitlines()):
        print(vol, "done already")
        return
    ident = manifest()[vol]
    t0 = time.time()
    a = (LOC / f"{vol}.text.txt").read_text(errors="replace")
    b = (IA / f"{ident}_djvu.txt").read_text(errors="replace")
    ka, Wa = ED.match_keys(tokenize(a)), word_initials(a)
    kb, Wb = ED.match_keys(tokenize(b)), word_initials(b)
    segs = [x for x in W.measure_seq(ka, Wa, kb, Wb) if x["in_runs"] >= W.MIN_SEG_RUNS]
    pair = M1._rate(M1._dedupe(segs))
    rec = {"volume": vol, "identifier": ident, "n_words_loc": int(len(ka)), "n_words_ia": int(len(kb)), "pair": pair,
           "r": round(pair["r"] / 2, 5) if pair else None, "g": round(pair["g"] / 2, 5) if pair else None,
           "share_of_loc_aligned": round(pair["words"] / len(ka), 4) if pair else None, "secs": round(time.time() - t0, 1)}
    with open(out, "a") as f:
        f.write(json.dumps(rec) + "\n")
    print(rec)


def cmd_aggregate():
    from beale import m837_period_web as W
    al = [json.loads(ln) for ln in (DER / "align.jsonl").read_text().splitlines()]
    new = {r["volume"]: r for r in al if r["pair"] and r["pair"]["words"] >= W.MIN_MEASURED_WORDS}
    old = {}
    for r in W.align_rows().values():
        if r["row"] == "W005" and r.get("clean") and r["clean"]["words"] >= W.MIN_MEASURED_WORDS:
            old[r["id"]] = (r["clean"]["r"], r["clean"]["g"], r["clean"]["words"], r["n_words"])
    gaps = json.loads((ROOT / "data/derived/gaps/ocr_aggregate.json").read_text())
    for i, t in gaps["texts"].items():
        if t["group"] == "asp":
            old[i] = (t["events_per_word"], t["wrong_initial"], t["aligned_words"], t["n_words"])
    allw = {r["id"]: r["n_words"] for r in W.align_rows().values() if r["row"] == "W005"}
    tot_words = sum(allw.values())
    nv = {"W005." + v: (r["r"], r["g"], r["pair"]["words"], allw["W005." + v]) for v, r in new.items()}
    nv_unh = {"W005." + v: (r["pair"]["r"], r["pair"]["g"], r["pair"]["words"], allw["W005." + v]) for v, r in new.items()}

    def pooled(vals):
        w = sum(v[2] for v in vals)
        return {"texts": len(vals), "aligned_words": int(w), "r": round(sum(v[0] * v[2] for v in vals) / w, 5),
                "g": round(sum(v[1] * v[2] for v in vals) / w, 5)}
    res = {"volumes": {v: {"pair_r": r["pair"]["r"], "pair_g": r["pair"]["g"], "r": r["r"], "g": r["g"], "aligned_words": r["pair"]["words"],
                           "n_words_loc": r["n_words_loc"], "n_words_ia": r["n_words_ia"], "share_aligned": r["share_of_loc_aligned"],
                           "identifier": r["identifier"]} for v, r in sorted(new.items())},
           "old_ids_sample": sorted(old)[:3], "n_old_measured": len(old), "n_new_measured": len(new),
           "pooled_old": pooled(list(old.values())), "pooled_new_two_scan_halved": pooled(list(nv.values())),
           "pooled_new_unhalved": {"r": round(sum(r["pair"]["r"] * r["pair"]["words"] for r in new.values()) / sum(r["pair"]["words"] for r in new.values()), 5)},
           "pooled_row_after": pooled(list(old.values()) + list(nv.values()))}
    allv = list(old.values()) + list(nv.values())
    res["row_total_words"] = tot_words
    res["words_in_new_volumes"] = sum(v[3] for v in nv.values())
    res["share_of_row_words_in_new_volumes"] = round(res["words_in_new_volumes"] / tot_words, 3)
    res["share_words_measured_any_basis_after"] = round(sum(v[3] for v in allv) / tot_words, 3)
    res["share_words_measured_clean_reprint_only"] = round(sum(v[3] for v in old.values()) / tot_words, 3)
    res["share_words_in_volumes_at_1.25pct_or_less_after"] = round(sum(v[3] for v in allv if v[0] <= 0.0125) / tot_words, 3)
    res["share_words_in_volumes_at_1.25pct_or_less_before"] = round(sum(v[3] for v in old.values() if v[0] <= 0.0125) / tot_words, 3)
    res["sensitivity_unhalved_pair_rates"] = {
        "volumes_over_1.25pct": sorted(k for k, v in nv_unh.items() if v[0] > 0.0125),
        "pooled_row_after": pooled(list(old.values()) + list(nv_unh.values())),
        "share_words_in_volumes_at_1.25pct_or_less_after": round(sum(v[3] for v in list(old.values()) + list(nv_unh.values()) if v[0] <= 0.0125) / tot_words, 3)}
    res["words_in_volumes_over_1.25pct_after_halved"] = sum(v[3] for v in allv if v[0] > 0.0125)
    res["old_volumes_over_1.25pct"] = sorted(k for k, v in old.items() if v[0] > 0.0125)
    # same pooled rate with volumes weighted by their text words instead of aligned words
    res["pooled_row_after_by_text_words"] = round(sum(v[0] * v[3] for v in allv) / sum(v[3] for v in allv), 5)
    json.dump(res, open(DER / "aggregate.json", "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "align":
        cmd_align(sys.argv[2])
    else:
        cmd_aggregate()
