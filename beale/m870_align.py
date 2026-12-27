"""M8.70 phase 2, stages after the fetch: texts, freeze, align, accept, power, analyze (the band stage).
WRITTEN, NOT RUN. Nothing here touches the network. Run the stages in this order, committing after `freeze` and before `align`
(the frozen plan and its timestamp are the pre-registration):

  .venv/bin/python -I beale/m870_align.py texts      period text from the raw batches, Gutenberg text from held copies (cache)
  .venv/bin/python -I beale/m870_align.py freeze     writes data/derived/pairs_phase3/frozen.json; commit it before align
  .venv/bin/python -I beale/m870_align.py align      aligns each pair (edition_drift.align_pair), resumable, one line per pair in align.jsonl
  .venv/bin/python -I beale/m870_align.py accept     applies the frozen acceptance rule, writes pairs.json (accepted pairs and verdicts)
  .venv/bin/python -I beale/m870_align.py power      12 units per accepted pair and target (edition_drift.run_unit), resumable, STOP file honored
  .venv/bin/python -I beale/m870_align.py analyze    the bands: new pairs alone, restated 1800-1849 row of 31 + new, differences, drift, pairs needed

Same design as beale/m868_pairs_more.py (its cleaner, acceptance rule, power design and statistics are reused unchanged); the
differences are the pair list (R01-R26 of results/pairs_phase3.md), the restated base (the 31 primary pairs of M8.68 plus any
new primary pairs) and the seeds. GPU is not used; numba jobs: NUMBA_NUM_THREADS=2, one heavy process at a time.
"""
import hashlib
import json
import re
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import edition_drift as ed  # noqa: E402
from beale import m868_pairs_more as m68  # noqa: E402  (clean_wikitext, jdump, power helpers: not modified)
from beale.m870_fetch import RAWDIR, slug  # noqa: E402
from beale.m870_pairs_phase3 import PAIRS  # noqa: E402

OUT = ROOT / "data/derived/pairs_phase3"
CACHE = OUT / "cache"
FROZEN = OUT / "frozen.json"
LOG = OUT / "run.log"
ALIGN = OUT / "align.jsonl"
TRIALS = OUT / "power" / "trials.jsonl"
STOP = OUT / "STOP"
MIN_WORDS = ed.MIN_WORDS
H = "period/names/doi"

# The Gutenberg text(s) each pair is aligned against: volumes of one copy are joined, alternative copies are not. Fixed here,
# before any alignment, from the held titles ("Complete", "Vol. 1 of 2"): R01 730, R11 5355 (complete), R24 46.
GUT_USE = {"R01": [730], "R11": [5355], "R24": [46]}
ITEMS = [{"pid": pid, "work": work, "year": yr, "cls": cls, "index": idx, "gut_ids": GUT_USE.get(pid, gids)}
         for pid, work, yr, cls, idx, gids, note in PAIRS]
SUSPECT = [i["pid"] for i in ITEMS if i["cls"] == "suspect"]
MODERATE = [i["pid"] for i in ITEMS if i["cls"] == "moderate"]

PLAN = {
    "name": "M8.70 phase 2: R01-R26, Wikisource scans printed 1800-1849 against held Gutenberg copies",
    "approval": "approved 2026-12-08 (all 26 rows of data/raw/pairs_phase3.planned_manifest.tsv, moderate and suspect included)",
    "candidates": [{"pid": i["pid"], "work": i["work"], "year": i["year"], "class": i["cls"], "gut_ids": i["gut_ids"]} for i in ITEMS],
    "period_text": "as results/pairs_more.md: clean_wikitext of beale/m868_pairs_more.py (frozen there), Page: pages in numeric order, pages joined by a newline, volumes by a blank line",
    "acceptance": "unchanged from M8.68: 70% of the period body inside aligned runs under both hyphen conventions, an aligned body of at least 20,000 words, one pair per Gutenberg id and per work, dropped if a Gutenberg id is already a keyed pair (old keyed pairs, M8.58 K, M8.68 accepted)",
    "classes": {"primary": "accepted pairs of class primary", "moderate": MODERATE, "suspect": SUSPECT,
                "rule": "suspects are reported as their own row and never pooled into the primary row; moderate pairs are pooled with primary only in a sensitivity row; every pair failing acceptance gets its alignment numbers only"},
    "power": "the frozen 2 x 2 x 2 design of results/edition_drift.md, unchanged (edition_drift.run_unit, gain thresholds 3.71 B3 and 3.59 B1 part 2; z 7.0; window 12; top 3); 12 units per accepted pair and target (units 0-3 are arm A); seed 2026120872",
    "statistics": "as M8.68: Wilson 95%, pair-clustered percentile bootstrap 10,000 draws seed 2026120873 (difference seed 2026120874), conservative = wider; bands per results/acceptance_rule.md C; too thin = under 10 pairs",
    "rows": ["new primary alone (arm A, B)", "restated 1800-1849 = M8.68's 31 primary + new primary (arm A, B; editions to 1849 arm A)",
             "sensitivity: plus the accepted moderate pairs; plus the accepted suspects; suspects alone",
             "difference of the new primary pairs from the 31 (headline cell)", "drift (events per 10 words, both hyphen conventions) per group"],
    "decision_rules": {
        "R1": "before anything else the 31-pair restated row must reproduce from stored M8.68 trials: B3 arm A 52/124, and the arm B and B1 part 2 counts of data/derived/pairs_more/analysis.json",
        "D1": "a restated row is usable alone for a target if it has at least 10 pairs and its band is determined in both arms",
        "D3": "the restated headline rate moves if it differs from the M8.68 restated 31-pair rate by at least 0.10 (B3) or 0.04 (B1 part 2) and that rate lies outside the new conservative interval",
        "B3_band_question": "report the B3 1800-1849 arm A and arm B bands with the new pairs and the extra pairs that would put the whole interval in one band (descriptive)"},
    "not_done": ["no real cipher is scored", "no shared module is edited", "no threshold is re-estimated", "no ledger, plan, verdict or page edit"],
}


def plan_hash():
    return hashlib.sha256(json.dumps(PLAN, sort_keys=True, default=str).encode()).hexdigest()


def log(msg):
    line = f"{ed.now()} {msg}"
    print(line, flush=True)
    with open(LOG, "a") as fh:
        fh.write(line + "\n")


def check_frozen():
    if not FROZEN.exists():
        sys.exit("frozen.json missing: run freeze and commit it first")
    if json.loads(FROZEN.read_text())["plan_sha256"] != plan_hash():
        sys.exit("the plan differs from frozen.json: record a dated deviation instead of editing it")


def read_scan(pid, index_title):
    """{title: wikitext} from the saved batches of one scan."""
    out = {}
    for f in sorted((RAWDIR / pid / slug(index_title)).glob("b[0-9][0-9][0-9].json")):
        for pg in json.loads(f.read_text()).get("query", {}).get("pages", []):
            rv = pg.get("revisions")
            if rv:
                out[pg["title"]] = rv[0]["slots"]["main"]["content"]
    return out


def pageno(t):
    m = re.search(r"/(\d+)$", t)
    return int(m.group(1)) if m else 10 ** 9


def cmd_texts(args):
    T = CACHE / "text"
    T.mkdir(parents=True, exist_ok=True)
    G = {g["id"]: g for g in ed.gut_catalog()}
    need = sorted({g for i in ITEMS for g in i["gut_ids"]})
    by_shard = defaultdict(list)
    for g in need:
        if not (T / f"pg{g}.txt").exists():
            by_shard[(G[g].get("source"), G[g].get("file") if G[g].get("source") else None)].append(G[g])
    for key, recs in sorted(by_shard.items(), key=str):
        for gid, body in ed.load_gut(recs).items():
            (T / f"pg{gid}.txt").write_text(body, encoding="utf-8")
    stats = {}
    for it in ITEMS:
        vols, got, exp, levels = [], 0, 0, defaultdict(int)
        for t in it["index"]:
            if not (RAWDIR / it["pid"] / slug(t) / "DONE.json").exists():
                sys.exit(f"{it['pid']} {t}: fetch not finished")
            pages = read_scan(it["pid"], t)
            exp += json.loads((RAWDIR / it["pid"] / slug(t) / "DONE.json").read_text())["pages_expected"]
            got += len(pages)
            for v in pages.values():
                for lv in re.findall(r'pagequality level="(\d)"', v):
                    levels[lv] += 1
            vols.append("\n".join(x for x in (m68.clean_wikitext(pages[k]) for k in sorted(pages, key=pageno)) if x))
        (T / f"{it['pid']}_period.txt").write_text("\n\n".join(vols), encoding="utf-8")
        (T / f"{it['pid']}_gut.txt").write_text("\n\n".join((T / f"pg{g}.txt").read_text(encoding="utf-8") for g in it["gut_ids"]), encoding="utf-8")
        stats[it["pid"]] = {"pages_expected": exp, "pages_with_text": got, "pagequality_levels": dict(levels)}
    m68.jdump(stats, OUT / "text_stats.json")
    log(f"texts built for {len(ITEMS)} pairs")


def cmd_freeze(args):
    if FROZEN.exists() and "--force" not in args:
        sys.exit("already frozen")
    if ALIGN.exists() or TRIALS.exists():
        sys.exit("alignment or trials exist: cannot freeze")
    now = datetime.now().isoformat(timespec="seconds")
    m68.jdump({"frozen_at": now, "plan_sha256": plan_hash(), "plan": PLAN}, FROZEN)
    print("frozen", now, plan_hash()[:12], "- record the hash and timestamp in a tracked file (the report) and commit before running align")


def cmd_align(args):
    check_frozen()
    (CACHE / "align").mkdir(parents=True, exist_ok=True)
    T = CACHE / "text"
    done = {json.loads(x)["pid"] for x in open(ALIGN)} if ALIGN.exists() else set()
    for it in ITEMS:
        if it["pid"] in done:
            continue
        if STOP.exists():
            log("STOP file: stopping")
            return
        t0 = time.time()
        rec = {k: it[k] for k in ("pid", "work", "year", "gut_ids", "cls")}
        try:
            summ, arrs = ed.align_pair((T / f"{it['pid']}_period.txt").read_text(encoding="utf-8"), (T / f"{it['pid']}_gut.txt").read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            rec["error"] = repr(e)[:300]
            summ = None
        if summ:
            rec["drift"] = summ
            np.savez_compressed(CACHE / "align" / f"{it['pid']}.npz", **{f"ma_{k}": v[0].astype(np.int32) for k, v in arrs.items()},
                                **{f"ev_{k}": v[1] for k, v in arrs.items()})
        rec["secs"] = round(time.time() - t0, 1)
        with open(ALIGN, "a") as fh:
            fh.write(json.dumps(rec, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n")
        dd = (summ or {}).get("h1", {})
        log(f"align {it['pid']} {rec['secs']} s body {dd.get('n_body_words')} in_runs {dd.get('share_words_in_runs', 0):.3f} ev/10w {dd.get('events_per_10_words', 0):.4f}")
    print("align done")


def used_gutenberg_ids():
    old = json.loads((ed.OUT / "pairs.json").read_text())["pairs"]
    used = {p["gutenberg"]["id"] for p in old if p["stratum"] == "keyed"}
    for p in json.loads((ROOT / "data/derived/pairs_1800_1830/pairs2.json").read_text())["K"]:
        used |= set(p["gutenberg"].get("ids", []))
    for p in json.loads((ROOT / "data/derived/pairs_more/pairs.json").read_text())["pairs"]:
        used |= set(p["gutenberg"].get("ids", []))
    return {int(x) for x in used if str(x).isdigit()}


def accept():
    recs = {json.loads(x)["pid"]: json.loads(x) for x in open(ALIGN)}
    used = used_gutenberg_ids()
    verdicts, ok = [], []
    for it in ITEMS:
        r = recs.get(it["pid"])
        dr = (r or {}).get("drift")
        v = {"pid": it["pid"], "work": it["work"], "year": it["year"], "class": it["cls"]}
        if not dr:
            v.update(accepted=False, reason="no alignment body")
        else:
            share = min(dr[k]["share_words_in_runs"] for k in dr)
            words = min(dr[k]["n_body_words"] for k in dr)
            v.update(share_in_runs=round(share, 4), body_words=int(words), events_per_10_words_h1=round(dr["h1"]["events_per_10_words"], 4),
                     events_per_10_words_hs=round(dr["hs"]["events_per_10_words"], 4))
            if share < ed.MIN_IN_RUNS:
                v.update(accepted=False, reason=f"share of the period body in aligned runs {share:.3f} is under {ed.MIN_IN_RUNS}")
            elif words < MIN_WORDS:
                v.update(accepted=False, reason=f"aligned body {words} words is under {MIN_WORDS}")
            elif any(g in used for g in it["gut_ids"]):
                v.update(accepted=False, reason="a Gutenberg id of this copy is already a keyed pair")
            else:
                v["accepted"] = True
        verdicts.append(v)
        if v["accepted"]:
            ok.append((it, r, v))
    seen, keep = set(), []
    for it, r, v in sorted(ok, key=lambda x: -x[2]["body_words"]):
        key = it["gut_ids"][0]
        if key in seen:
            v.update(accepted=False, reason="same Gutenberg id as a larger accepted pair")
            continue
        seen.add(key)
        keep.append((it, r, v))
    order = {it["pid"]: n for n, it in enumerate(ITEMS)}
    keep.sort(key=lambda x: order[x[0]["pid"]])
    return keep, verdicts


def pair_dict(it, r, idx, cls):
    dr = r["drift"]
    T = (CACHE / "text").relative_to(ROOT)
    keep = ("body_a", "body_b", "n_body_words", "share_words_in_runs", "n_events", "events_per_10_words", "size_mix", "first_letter_differs",
            "first_letter_differs_same_offset_gaps", "windows", "n_words_a", "n_words_b")
    return {"pid": it["pid"], "index": idx, "work": it["work"], "stratum": "keyed", "class": "WS", "row_class": cls, "period_bin": "1800-1849",
            "period": {"doc": it["pid"], "year": it["year"], "source": "wikisource", "title": it["work"]},
            "gutenberg": {"id": it["pid"], "ids": it["gut_ids"], "title": it["work"]},
            "cached_text": {"period": str(T / f"{it['pid']}_period.txt"), "gutenberg": str(T / f"{it['pid']}_gut.txt")},
            "alignment": {"arrays": str((CACHE / "align" / f"{it['pid']}.npz").relative_to(ROOT)),
                          **{k: {x: dr[k][x] for x in keep if x in dr[k]} for k in dr}},
            "events_per_10_words": {"hyphen_one_word": dr["h1"]["events_per_10_words"], "hyphen_two_words": dr["hs"]["events_per_10_words"]}}


def cmd_accept(args):
    check_frozen()
    keep, verdicts = accept()
    pairs = [pair_dict(it, r, i, it["cls"]) for i, (it, r, v) in enumerate(keep)]
    m68.jdump({"written": ed.now(), "plan_sha256": plan_hash(), "verdicts": verdicts, "pairs": pairs}, OUT / "pairs.json")
    log(f"accepted {len(pairs)} of {len(verdicts)}: " + ", ".join(p["pid"] for p in pairs))
    for v in verdicts:
        if not v["accepted"]:
            log(f"  not accepted {v['pid']}: {v['reason']}")


def cmd_power(args):
    check_frozen()
    from beale.ngram import to_idx
    pairs = json.loads((OUT / "pairs.json").read_text())["pairs"]
    (OUT / "power").mkdir(exist_ok=True)
    done = set()
    if TRIALS.exists():
        for ln in open(TRIALS):
            try:
                r = json.loads(ln)
                done.add((r["pair"], r["target"], r["unit"]))
            except ValueError:
                pass
    T = ed._targets()
    lc = {}

    def letters_of(q):
        if q not in lc:
            if len(lc) > 20:
                lc.clear()
            lc[q] = to_idx((ROOT / pairs[q]["cached_text"]["gutenberg"]).read_text(encoding="utf-8"))
        return lc[q]

    n = 0
    for idx, p in enumerate(pairs):
        P = None
        for t in ed.TARGETS:
            for u in range(12):
                if (idx, t, u) in done:
                    continue
                if STOP.exists():
                    log("STOP file: stopping")
                    return
                P = P or ed.PairData(p, idx)
                t1 = time.time()
                rec = ed.run_unit(P, t, T[t], u, letters_of, len(pairs), seed=2026120872)
                rec["pid"] = p["pid"]
                rec["secs"] = round(time.time() - t1, 1)
                with open(TRIALS, "a") as fh:
                    fh.write(json.dumps(rec) + "\n")
                n += 1
                if n % 12 == 0:
                    log(f"power pair {idx}/{len(pairs)} {p['pid']} {t} u{u} {rec['secs']} s")
    log(f"power done: {n} new units")


def cmd_analyze(args):
    """Bands. Base row = old 11 + M8.58 K 6 (restated 17) + M8.68 primary (31); new pairs are added to it."""
    check_frozen()
    import beale.m849_drift_by_period as bp
    import beale.m858_pairs_1800_1830 as m8
    P = json.loads((OUT / "pairs.json").read_text())
    pairs, verdicts = P["pairs"], P["verdicts"]
    cells, targets = bp.CELLS, list(ed.TARGETS)
    draws, seed, seed2 = 10_000, 2026120873, 2026120874
    rows_old = ed.read_trials()
    assert len(rows_old) == 1512
    dataA = bp.collect(rows_old, lambda r: r["unit"] < ed.UNITS_PER_PAIR)
    dataB = bp.collect(rows_old, lambda r: True)
    K858 = json.loads((ROOT / "data/derived/pairs_1800_1830/pairs2.json").read_text())["K"]
    r858 = m8.read_jsonl(m8.TRIALS_K)
    base17_A = m8.extend(dataA, m8.pair_arrays(r858, K858, lambda r: r["unit"] < 4, cells, targets), K858)
    base17_B = m8.extend(dataB, m8.pair_arrays(r858, K858, lambda r: True, cells, targets), K858)
    P68 = json.loads((ROOT / "data/derived/pairs_more/pairs.json").read_text())["pairs"]
    r68 = m8.read_jsonl(m68.TRIALS3)
    pri68 = {p["pid"] for p in P68 if p["row_class"] == "primary"}
    base_A = m8.extend(base17_A, m8.pair_arrays(r68, P68, lambda r: r["unit"] < 4, cells, targets), P68, pri68)
    base_B = m8.extend(base17_B, m8.pair_arrays(r68, P68, lambda r: True, cells, targets), P68, pri68)
    # R1: the 31-pair restated row must reproduce M8.68's stored result
    stored = json.loads((ROOT / "data/derived/pairs_more/analysis.json").read_text())["power"]["restated_primary"]
    rep = {"ok": True, "checks": []}
    for arm, base in (("arm_A", base_A), ("arm_B", base_B)):
        for t in targets:
            k, n, _ = bp.group_counts(base[t], "1800-1849", H)
            want = stored[arm][t]["groups"]["1800-1849"]["cells"][H]
            ok = (int(k), int(n)) == (want["k"], want["n"])
            rep["checks"].append({"arm": arm, "target": t, "got": [int(k), int(n)], "want": [want["k"], want["n"]], "ok": ok})
            rep["ok"] &= ok
    if not rep["ok"]:
        log("R1 FAILED: the 31-pair row does not reproduce; stopping")
        m68.jdump({"reproduction": rep}, OUT / "analysis.json")
        return
    A = m8.pair_arrays(read_trials(), pairs, lambda r: r["unit"] < 4, cells, targets)
    B = m8.pair_arrays(read_trials(), pairs, lambda r: True, cells, targets)
    cls = [p["row_class"] for p in pairs]
    ix = lambda c: [i for i, x in enumerate(cls) if x == c]  # noqa: E731
    pri, mod, sus = ix("primary"), ix("moderate"), ix("suspect")
    pid = [p["pid"] for p in pairs]
    res = {"status": "done", "written": datetime.now().isoformat(timespec="seconds"), "plan_sha256": plan_hash(), "reproduction": rep,
           "verdicts": verdicts, "accepted": pid, "classes": {"primary": [pid[i] for i in pri], "moderate": [pid[i] for i in mod], "suspect": [pid[i] for i in sus]},
           "bootstrap": {"draws": draws, "seed": seed, "seed_difference": seed2}, "power": {}, "drift": {}}
    pw = res["power"]

    def alone(idx, arr, t):
        if not idx:
            return None
        a = m68._sub(arr[t], idx)
        return m8.block(a["n"], a["k"], draws, seed, H)
    for name, idx in (("new_primary", pri), ("moderate", mod), ("suspects", sus), ("primary_plus_moderate", pri + mod)):
        pw[name] = {"arm_A": {t: alone(idx, A, t) for t in targets}, "arm_B": {t: alone(idx, B, t) for t in targets}}
    rows = {"restated_31_plus_primary": {pid[i] for i in pri}, "restated_31_plus_primary_moderate": {pid[i] for i in pri + mod},
            "restated_31_plus_primary_moderate_suspects": {pid[i] for i in pri + mod + sus}}
    for name, which in rows.items():
        eA, eB = m8.extend(base_A, A, pairs, which), m8.extend(base_B, B, pairs, which)
        pw[name] = {"arm_A": bp.analyse_arm(eA, draws, seed, ["1800-1849", "to1849"]), "arm_B": bp.analyse_arm(eB, draws, seed, ["1800-1849"])}
    pw["restated_31"] = {"arm_A": bp.analyse_arm(base_A, draws, seed, ["1800-1849", "to1849"]), "arm_B": bp.analyse_arm(base_B, draws, seed, ["1800-1849"])}
    pw["new_primary_minus_restated31"] = {}
    for arm, bb, new in (("arm_A", base_A, A), ("arm_B", base_B, B)):
        pw["new_primary_minus_restated31"][arm] = {}
        for t in targets:
            e = bb[t]["1800-1849"]
            if pri:
                a = m68._sub(new[t], pri)
                pw["new_primary_minus_restated31"][arm][t] = m8.diff_block(a["n"], a["k"][H], e["n"], e["k"][H], draws, seed, seed2)
    old_all = ed.load_pairs(power_only=False)
    old_pairs = [x for x in old_all if x["stratum"] == "keyed" and x["period_bin"] == "1800-1849"]
    p68 = [p for p in P68 if p["pid"] in pri68]
    grp = {"new_primary": [pairs[i] for i in pri], "moderate": [pairs[i] for i in mod], "suspects": [pairs[i] for i in sus],
           "restated_31": old_pairs + K858 + p68, "restated_31_plus_primary": old_pairs + K858 + p68 + [pairs[i] for i in pri]}
    for conv in ("h1", "hs"):
        res["drift"][conv] = {}
        for k, L in grp.items():
            r = ed._pool_drift(L, conv) if L else None
            if r is not None:
                x = np.array([q["alignment"][conv]["events_per_10_words"] for q in L])
                r["share_of_pairs_above_beale_0.062"] = round(float((x > 5 / 81).mean()), 3)
                r["median_pair"] = round(float(np.median(x)), 4)
                r["n_pairs"] = len(L)
            res["drift"][conv][k] = r
    dec = {"R1_reproduction_ok": True}
    which_pri = rows["restated_31_plus_primary"]
    for t in targets:
        rA = pw["restated_31_plus_primary"]["arm_A"][t]["groups"]["1800-1849"]
        rB = pw["restated_31_plus_primary"]["arm_B"][t]["groups"]["1800-1849"]
        cA, cB = rA["cells"][H], rB["cells"][H]
        d = {"pairs_in_row": rA["pairs"], "D1_usable_alone": bool(rA["pairs"] >= 10 and cA["band_determined"] and cB["band_determined"])}
        for arm, c in (("arm_A", cA), ("arm_B", cB)):
            r0 = stored[arm][t]["groups"]["1800-1849"]["cells"][H]["p"]
            lo, hi = c["conservative95"]
            d[arm] = {"rate": c["p"], "conservative95": c["conservative95"], "band_interval": c["band_interval"], "determined": c["band_determined"],
                      "M868_rate": r0, "difference": round(c["p"] - r0, 4),
                      "moves": bool(abs(c["p"] - r0) >= m68.DELTA3[t] and not (lo <= r0 <= hi))}
        d["pairs_needed_for_one_band_arm_A"] = m68.pairs_needed(m68.extend_rates(base_A, A, pairs, which_pri, t, H))
        d["pairs_needed_for_one_band_arm_B"] = m68.pairs_needed(m68.extend_rates(base_B, B, pairs, which_pri, t, H))
        dec[t] = d
    res["decisions"] = dec
    m68.jdump(res, OUT / "analysis.json")
    print("analysis written")


def read_trials():
    return m8_read(TRIALS)


def m8_read(f):
    import beale.m858_pairs_1800_1830 as m8
    return m8.read_jsonl(f)


if __name__ == "__main__":
    {"texts": cmd_texts, "freeze": cmd_freeze, "align": cmd_align, "accept": cmd_accept, "power": cmd_power, "analyze": cmd_analyze}[sys.argv[1]](sys.argv[2:])
