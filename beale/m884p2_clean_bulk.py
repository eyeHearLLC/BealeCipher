"""M8.84 phase 2, part A (ledger H302): held clean copies of the 1823-1885 bulk books, confirmed and credited.

No download. A re-analysis of held texts and stored results; the plan is FROZEN_A below, written to
data/derived/clean_bulk/frozen_a.json and committed before any reported number is computed.

    .venv/bin/python -I beale/m884p2_clean_bulk.py freeze               # write frozen_a.json (refuses to change it)
    .venv/bin/python -I beale/m884p2_clean_bulk.py worklist             # books, groups, candidate clean copies
    .venv/bin/python -I beale/m884p2_clean_bulk.py sets --part i/n      # shingle samples of every candidate clean copy
    .venv/bin/python -I beale/m884p2_clean_bulk.py confirm --part i/n   # containment per bulk shard (OCR text read here)
    .venv/bin/python -I beale/m884p2_clean_bulk.py align --part i/n     # edition: pair alignment of each confirmed book
    .venv/bin/python -I beale/m884p2_clean_bulk.py check                # read check and logged crossings of each clean copy
    .venv/bin/python -I beale/m884p2_clean_bulk.py report               # credits, coverage, power -> results/clean_bulk.json

Every step resumes; `touch data/derived/clean_bulk/STOP` stops a worker after its current unit. Reads (never
writes) M8.33's inventory and caches (data/derived/bulk_books/), phase 1's local.json and manifest, the Gutenberg
scan's and M8.35's outputs. Writes only data/derived/clean_bulk/ and results/clean_bulk.json.
"""
import argparse
import collections
import gzip
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))   # runs under -I as a plain script

DER = ROOT / "data/derived/clean_bulk"
FROZEN_F = DER / "frozen_a.json"
WORK_F = DER / "worklist.json"
SETS = DER / "sets"
CONF = DER / "confirm"
OCR_T = DER / "ocr"
ALIGN = DER / "align"
CHECK_F = DER / "check.json"
RUNLOG = DER / "run.log"
STOP = DER / "STOP"
RES_JSON = ROOT / "results/clean_bulk.json"
BB_DER = ROOT / "data/derived/bulk_books"
WS_DER = ROOT / "data/derived/wikisource_scan"

FROZEN_A = {
    "workstream": "M8.84 phase 2, part A",
    "ledger": "H302",
    "kind": "re-analysis of held texts and stored results; no download; no cipher is scored",
    "inputs_read": [
        "data/raw/clean_bulk_meta/local.json (phase 1: candidates per book) and beale/m884_clean_bulk.prioritized() (groups)",
        "data/raw/clean_bulk.planned_manifest.tsv (H1, H2 rows; read only)",
        "data/derived/bulk_books/inventory/*.jsonl, strata_cuts.json, match/gut_*.npz, match/checked_*.jsonl, ocr_rates.json, frozen.json",
        "data/raw/loc_pd_books/data/*.parquet, data/raw/bl_books/data/*.parquet (the OCR texts, via m833_bulk_books.iter_wanted and clean_text)",
        "data/derived/edition_drift/gut_catalog.json and the Gutenberg copies it points to (m833_bulk_books.iter_gut)",
        "data/derived/gutenberg_scan/results.jsonl, hits.jsonl; data/derived/scan_triage/a2_untagged.json",
        "data/derived/wikisource_scan/texts/*.jsonl.gz, inv/*.jsonl, scan/*.jsonl, scan/*.hits.jsonl, triage.json, frozen.json",
        "results/power_to_claim.json (edition_drift cells), data/derived/stride60/frozen.json (power)",
    ],
    "groups": {
        "H1": "Gutenberg copy confirmed by M8.33's shingle check (containment >= 0.5); 1,167 books",
        "H2": "Wikisource work with matching title words and year within 1 (phase 1); 714 books",
        "L": "loose held candidates (metadata match only); 12,132 books",
        "S": "books of the phase 1 second-scan search that also have loose held candidates; 247 books; reported apart, "
             "counted in coverage (a held clean copy is one whatever group found it)",
    },
    "candidates": "per book: Gutenberg ids in gut_cands (at most 5) and in gut_checked (M8.33's checked ids); Wikisource ids in ws "
                  "(at most 3). Every group is checked against all of its candidates.",
    "confirmation": {
        "rule": "containment >= 0.50 (H1's rule)",
        "containment": "m833_bulk_books.containment(shingle_sample(tokenize(clean_text(OCR book))), shingle_sample(tokenize(clean copy)), "
                       "n=3000, seed=0): share of a sample of the bulk book's kept 5-word sequences found in the clean copy",
        "clean_text": "Gutenberg: the body as the Gutenberg scan scored it (m833_bulk_books.iter_gut); Wikisource: m835_wikisource.text_of "
                      "of the stored text record",
        "confirmed_copy": "the candidate with the highest containment (ties: Gutenberg before Wikisource, then lower id)",
        "threshold": 0.5,
        "reproduction_check": "for every H1 book, the recomputed containment of M8.33's confirmed Gutenberg id must equal the stored "
                              "value to 4 decimals; differences are listed before any other number is used",
    },
    "read_check": {
        "gutenberg": "the id has a status-ok record in gutenberg_scan/results.jsonl with quad z for B3 and B1_part2",
        "wikisource": "the id has a record without status 'error' in wikisource_scan/scan/*.jsonl (scanned tiers: to 1822, "
                      "1823-1885, undated; texts of 975 words or more)",
        "crossings": "Gutenberg: every row of gutenberg_scan/hits.jsonl for the id (stat, target, z, likely_artifact tag) with its "
                     "scan_triage A2 entry if any; Wikisource: every row of scan/*.hits.jsonl and triage.json for the id",
        "not_read": "a confirmed copy its scan did not read gets no clean-route credit (route power 0)",
    },
    "edition": {
        "alignment": "edition_drift.align_pair(clean copy, OCR book): A = clean copy, B = the bulk book's cleaned OCR text",
        "accepted": "share of the clean body's words inside aligned runs >= 0.70 under both hyphen conventions (M8.33's rule), and an "
                    "aligned clean body of at least 2,000 words (M8.33 used 20,000; Wikisource works and short books are included here)",
        "drift_rate": "events per 10 clean words, hyphenated = 2 words (hs), over the aligned body",
        "imprint": "Gutenberg: edition_drift.gut_stated_year(body) (first imprint-like year in the body's opening); Wikisource: the "
                   "inventory year",
        "same_text": "accepted AND imprint year within 1 of the bulk book's year AND drift rate <= the stratum cutoff",
        "cutoff_rule": "cutoff = M8.33's pooled hs drift rate of its accepted OCR-vs-Gutenberg pairs in the book's stratum "
                       "(data/derived/bulk_books/ocr_rates.json): the pair drifts no more than the stratum's typical OCR pair",
        "cutoff_per_10_words": {"loc|t2|q1": 0.0973, "loc|t2|q2": 0.0682, "loc|t2|q3": 0.0577,
                                "bl|t2|q1": 0.0868, "bl|t2|q2": 0.0953, "bl|t2|q3": 0.0897},
        "different_printing": "every other confirmed book (alignment not accepted, imprint not matching or unknown, or drift above "
                              "the cutoff)",
        "why_the_imprint": "against uncorrected OCR the alignment's event rate is mostly the OCR's own (0.06-0.10 per 10 words in "
                           "M8.33's pairs) and cannot resolve edition drift of 0.01-0.05; edition_drift measured that Gutenberg "
                           "copies carrying the period edition's own imprint year drift 0.013 per 10 words pooled against 0.051 "
                           "for a later year. The alignment rules out gross differences; the imprint decides the edition.",
    },
    "coverage_fraction": "f = (hs) words of the bulk book inside the aligned body / the bulk book's words, at most 1; 0 when there is "
                         "no alignment summary",
    "credits": {
        "rule": "P_book = f * max(P_route, P_ocr) + (1 - f) * P_ocr, per cipher; lower and upper bounds the same with each cell's "
                "Wilson 95% bounds. Never above a measured figure: every P is a stored measured cell.",
        "P_ocr_B3": "data/derived/stride60/frozen.json power[stratum].found_union (M8.63: word routes + stride 60), books of "
                    "10,000 words or more (hs); shorter books (secondary table only): found_old_no_rz (word routes alone)",
        "P_ocr_B1_part2": "data/derived/bulk_books/frozen.json bands_if_null[stratum].B1_part2.power_used (M8.33), with the Wilson "
                          "interval of the entry it was taken from",
        "P_route_gutenberg_same": "results/power_to_claim.json edition_drift B3/B1_part2 keyed same/prose/0 claim",
        "P_route_gutenberg_different": "results/power_to_claim.json keyed_1800-1849 (book dated to 1849) or keyed_1850-1885 "
                                       "period/prose/0 claim (the drift-by-period strata)",
        "P_route_wikisource_same": "data/derived/wikisource_scan/frozen.json power.word[target]['prose/0/none'] pooled (M8.35's own "
                                   "threshold; the Gutenberg cells were measured at the Gutenberg scan's thresholds)",
        "P_route_wikisource_different": "M8.35 power.word[target]['prose/0/keyed_all_0.033'] pooled (its only period-drift cell "
                                        "at or below 1850-1885 drift; conservative for later printings)",
        "not_read": "P_route = 0",
        "cells_are_no_slip_prose": "matching M8.63's plants (no Beale slips, prose plaintext, 1% off-by-one); Beale-slip cells are "
                                   "a sensitivity row for the clean route only (no slipped OCR power is measured)",
        "flag_vs_claim": "M8.63's and M8.33's OCR figures are power to flag; the clean-route cells are power to claim (A2 included)",
    },
    "aggregation": {
        "primary_population": "M8.63's family: 1823-1885 books in the scan family with at least 10,000 words (hs), per M8.63 "
                              "stratum (collection x OCR third)",
        "secondary_population": "the whole tier (58,426 books of 975 words or more), short books' B3 OCR credit from the word routes",
        "power": "mean of P_book over the books of the stratum; interval = mean of the per-book bounds",
        "coverage": "confirmed books / books, Wilson 95% (z = 1.959964); also word-weighted f",
        "strata": ["loc|t2|q1", "loc|t2|q2", "loc|t2|q3", "bl|t2|q1", "bl|t2|q2", "bl|t2|q3", "loc|t2|all", "bl|t2|all", "all"],
        "targets": "B3 (618 numbers) and B1 part 2 = B1[206:] (314 numbers); B1[207:]: coverage reported, power not separately "
                   "measured (every cell was measured on B1[206:]), so no figure is credited for it",
        "key_length": "1312 enters only through the stored cells",
    },
    "bands": {
        "rule": "results/acceptance_rule.md C on the point estimate: >= 0.80 closed, 0.50-0.80 evidence against, < 0.50 too weak to "
                "decide; 'determined' when the whole interval lies in one band",
        "m863_rule_also_reported": "M8.63 and M8.33 close an OCR stratum only with measured per-word OCR error <= 1.25% and >= 30 "
                                   "pairs; reported next to the C band for each stratum",
        "coordinator_rebands": True,
    },
    "sensitivity": [
        "every confirmed book as a different printing (lower bound of the edition decision)",
        "every confirmed book with an accepted alignment as the same text (upper bound)",
        "clean route at Beale slips (power_to_claim same/prose/doi, period/prose/doi by period; M8.35 has no slip cells for "
        "this, so Wikisource books take the Gutenberg cell): mean over confirmed books, clean route alone",
        "confirmation threshold 0.4 and 0.6 (count of confirmed books only)",
    ],
    "seeds": {"containment": 0},
    "not_done": "no cipher is scored; nothing is fetched; the stored cells are not re-estimated",
}


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def log(msg):
    DER.mkdir(parents=True, exist_ok=True)
    line = f"{now()} {msg}"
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


def stop_requested():
    return STOP.exists()


def require_frozen():
    f = jload(FROZEN_F)
    if f is None or f.get("plan") != FROZEN_A:
        raise SystemExit("frozen_a.json missing or different from FROZEN_A: run `freeze` and commit first")
    return f


def wilson(k, n, z=1.959964):
    if n == 0:
        return [0.0, 1.0]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5 / d
    return [max(0.0, c - h), min(1.0, c + h)]


# ======================================================================= freeze
def cmd_freeze(args):
    old = jload(FROZEN_F)
    if old is not None:
        if old.get("plan") != FROZEN_A:
            raise SystemExit("frozen_a.json exists with a different plan; a change is a dated deviation, not a re-freeze")
        print("frozen_a.json already holds this plan:", old["frozen_at"])
        return 0
    sha = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    jdump({"frozen_at": now(), "module_sha256_at_freeze": sha, "plan": FROZEN_A}, FROZEN_F, indent=1)
    log("freeze: frozen_a.json written")
    return 0


# ======================================================================= worklist
def cmd_worklist(args):
    require_frozen()
    from beale import m833_bulk_books as BB
    from beale import m884_clean_bulk as P
    inv = {BB.book_key(r): r for r in BB.load_inventory()}
    rows = P.prioritized()
    sel = {b["key"] for b in P.search_list(rows)}
    out = []
    for b in rows:
        same_ws = any(w["same_edition_year"] for w in b["ws"])
        if b["gut_confirmed"]:
            g = "H1"
        elif same_ws:
            g = "H2"
        elif b["key"] in sel:
            g = "S" if (b["gut_cands"] or b["ws"]) else None
        elif b["gut_cands"] or b["ws"]:
            g = "L"
        else:
            g = None
        r = inv[b["key"]]
        gut = list(dict.fromkeys([int(x) for x in b["gut_cands"]] + [int(x[0]) for x in (b["gut_checked"] or [])]))
        out.append({"key": b["key"], "group": g, "coll": b["coll"], "stratum": b["stratum"], "year": b["year"],
                    "n_words": r.get("n_words"), "n_words_hs": r.get("n_words_hs"),
                    "m863": bool((r.get("n_words_hs") or 0) >= 10_000),
                    "gut": gut if g else [], "ws": [w["ws_id"] for w in b["ws"]] if g else [],
                    "m833_confirmed": [[int(x[0]), x[1]] for x in b["gut_confirmed"]],
                    "title": (b["title"] or "")[:120]})
    c = collections.Counter(x["group"] for x in out)
    jdump({"t": now(), "books": out}, WORK_F)
    log(f"worklist: {len(out)} books; groups {dict(c)}")
    return 0


def worklist():
    return jload(WORK_F)["books"]


# ======================================================================= shingle sets of the clean copies
def _gut_groups(need):
    from beale import edition_drift as ED
    G = {g["id"]: g for g in ED.gut_catalog()}
    groups = collections.defaultdict(list)
    for gid in sorted(need):
        g = G.get(gid)
        if g:
            groups[f"{g.get('source') or 'mirror'}|{g.get('file') if g.get('source') else ''}"].append(g)
    return sorted(groups.items())


def m833_sets():
    out = {}
    for f in sorted((BB_DER / "match").glob("gut_*.npz")):
        with np.load(f) as z:
            for k in z.files:
                out[int(k)] = z[k]
    return out


def cmd_sets(args):
    require_frozen()
    import zlib
    from beale import m833_bulk_books as BB
    from beale import m835_wikisource as WS
    from beale.m6_keysearch import tokenize
    SETS.mkdir(parents=True, exist_ok=True)
    W = [b for b in worklist() if b["group"]]
    need_g = {g for b in W for g in b["gut"]}
    need_w = {w for b in W for w in b["ws"]}
    have = set(m833_sets())
    todo_g = need_g - have
    units = [("g", name, recs) for name, recs in _gut_groups(todo_g)] + [("w", k, None) for k in range(64)]
    units = part_of(units, args.part)
    log(f"sets part {args.part or 'all'}: {len(need_g)} Gutenberg ids ({len(have & need_g)} cached by M8.33), "
        f"{len(need_w)} Wikisource ids; {len(units)} units")
    for kind, name, recs in units:
        if stop_requested():
            log("sets: STOP")
            return 3
        f = SETS / (f"gut_{zlib.crc32(name.encode()):08x}.npz" if kind == "g" else f"ws_{name:02d}.npz")
        if f.exists():
            continue
        t0, arrs = time.time(), {}
        if kind == "g":
            for gid, body in BB.iter_gut(recs):
                arrs[str(gid)] = BB.shingle_sample(tokenize(body))
        else:
            for rec in WS.iter_texts(name):
                if rec["id"] in need_w:
                    arrs[rec["id"]] = BB.shingle_sample(tokenize(WS.text_of(rec)))
        names = list(arrs)
        tmp = f.with_name(f.stem + ".tmp.npz")
        np.savez(tmp, **{f"a{i}": arrs[k] for i, k in enumerate(names)}, __names__=np.array(names, dtype=object))
        os.replace(tmp, f)
        log(f"sets {kind} {str(name)[-40:]}: {len(arrs)} texts, {time.time() - t0:.0f} s")
    return 0


def load_sets():
    """-> {("gut", id) or ("ws", id): sorted uint32 shingle sample}."""
    out = {("gut", k): v for k, v in m833_sets().items()}
    for f in sorted(SETS.glob("*.npz")):
        with np.load(f, allow_pickle=True) as z:
            names = list(z["__names__"])
            kind = "gut" if f.name.startswith("gut_") else "ws"
            for i, k in enumerate(names):
                out[(kind, int(k) if kind == "gut" else str(k))] = z[f"a{i}"]
    return out


# ======================================================================= confirmation
def ocr_path(key):
    return OCR_T / (key.replace(":", "_") + ".txt.gz")


def cmd_confirm(args):
    require_frozen()
    from beale import m833_bulk_books as BB
    from beale.m6_keysearch import tokenize
    CONF.mkdir(parents=True, exist_ok=True)
    OCR_T.mkdir(parents=True, exist_ok=True)
    W = [b for b in worklist() if b["group"]]
    by = collections.defaultdict(dict)
    for b in W:
        coll, stem, row = b["key"].split(":")
        by[(coll, stem)][int(row)] = b
    keys = [k for k in part_of(sorted(by), args.part) if not (CONF / f"{k[0]}_{k[1]}.jsonl.done").exists()]
    sets = load_sets()
    log(f"confirm part {args.part or 'all'}: {len(keys)} shards to do; {len(sets)} clean-copy sets loaded")
    thr = FROZEN_A["confirmation"]["threshold"]
    for coll, stem in keys:
        if stop_requested():
            log("confirm: STOP")
            return 3
        t0, rows = time.time(), []
        want = by[(coll, stem)]
        for meta, get in BB.iter_wanted(coll, BB.RAW[coll] / f"{stem}.parquet", want):
            b = want[meta["row"]]
            text, _ = BB.clean_text(coll, get())
            sa = BB.shingle_sample(tokenize(text))
            res = []
            for g in b["gut"]:
                s = sets.get(("gut", g))
                res.append(["gut", g, None if s is None else round(BB.containment(sa, s), 4)])
            for w in b["ws"]:
                s = sets.get(("ws", w))
                res.append(["ws", w, None if s is None else round(BB.containment(sa, s), 4)])
            ok = [r for r in res if r[2] is not None]
            ok.sort(key=lambda r: (-r[2], r[0] != "gut", str(r[1])))
            best = ok[0] if ok else None
            conf = bool(best and best[2] >= thr)
            if conf or (best and best[2] >= 0.4):          # kept for the 0.4 sensitivity count and the alignment
                with gzip.open(ocr_path(b["key"]), "wt", encoding="utf-8") as fh:
                    fh.write(text)
            rows.append({"key": b["key"], "group": b["group"], "n_shingles": int(len(sa)), "checked": res,
                         "best": best, "confirmed": conf})
        f = CONF / f"{coll}_{stem}.jsonl"
        with open(f, "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")
        Path(str(f) + ".done").write_text(now())
        log(f"confirm {coll} {stem}: {len(rows)} books, {sum(r['confirmed'] for r in rows)} confirmed, {time.time() - t0:.0f} s")
    return 0


def confirmations():
    out = {}
    for f in sorted(CONF.glob("*.jsonl")):
        if Path(str(f) + ".done").exists():
            for r in jsonl(f):
                out[r["key"]] = r
    return out


# ======================================================================= edition (alignment)
def ws_years():
    out = {}
    for p in sorted((WS_DER / "inv").glob("*.jsonl")):
        for ln in open(p, encoding="utf-8"):
            d = json.loads(ln)
            out[d["id"]] = d.get("year")
    return out


def cmd_align(args):
    require_frozen()
    from beale import edition_drift as ED
    from beale import m833_bulk_books as BB
    from beale import m835_wikisource as WS
    ALIGN.mkdir(parents=True, exist_ok=True)
    C = {k: r for k, r in confirmations().items() if r["confirmed"]}
    done = set()
    for f in ALIGN.glob("part_*.jsonl"):
        done |= {r["key"] for r in jsonl(f)}
    todo = [r for k, r in sorted(C.items()) if k not in done]
    G = {g["id"]: g for g in ED.gut_catalog()}
    units = collections.defaultdict(list)
    for r in todo:
        kind, cid = r["best"][0], r["best"][1]
        if kind == "gut":
            g = G[int(cid)]
            units[("g", f"{g.get('source') or 'mirror'}|{g.get('file') if g.get('source') else ''}")].append(r)
        else:
            units[("w", None)].append(r)
    ulist = part_of(sorted(units, key=lambda u: (u[0], u[1] or "")), args.part)
    out_f = ALIGN / f"part_{(args.part or '0/1').replace('/', 'of')}.jsonl"
    wy = ws_years()
    log(f"align part {args.part or 'all'}: {sum(len(units[u]) for u in ulist)} confirmed books in {len(ulist)} units")
    for u in ulist:
        if stop_requested():
            log("align: STOP")
            return 3
        rs = units[u]
        if u[0] == "g":
            clean = dict(BB.iter_gut([G[int(r["best"][1])] for r in rs]))
            src = {r["key"]: clean.get(int(r["best"][1])) for r in rs}
        else:
            want = {r["best"][1] for r in rs}
            texts = {}
            for k in range(64):
                for rec in WS.iter_texts(k):
                    if rec["id"] in want:
                        texts[rec["id"]] = WS.text_of(rec)
            src = {r["key"]: texts.get(r["best"][1]) for r in rs}
        for r in rs:
            t0 = time.time()
            body = src.get(r["key"])
            rec = {"key": r["key"], "clean": r["best"][:2], "contain": r["best"][2]}
            if body is None:
                rec["error"] = "clean text not found"
            else:
                with gzip.open(ocr_path(r["key"]), "rt", encoding="utf-8") as fh:
                    ocr = fh.read()
                rec["imprint"] = ED.gut_stated_year(body) if r["best"][0] == "gut" else wy.get(r["best"][1])
                try:
                    summ, _ = ED.align_pair(body, ocr)
                except Exception as ex:  # noqa: BLE001
                    summ = None
                    rec["error"] = repr(ex)[:200]
                if summ is not None:
                    for c in ("h1", "hs"):
                        s = summ[c]
                        rec[c] = {k: s[k] for k in ("body_a", "body_b", "n_body_words", "n_body_words_b", "share_words_in_runs",
                                                    "n_events", "events_per_10_words", "size_mix", "net_offset_change",
                                                    "n_words_a", "n_words_b")}
            rec["secs"] = round(time.time() - t0, 1)
            append_jsonl(out_f, rec)
        log(f"align {u[0]} {str(u[1])[-40:]}: {len(rs)} books")
    return 0


def alignments():
    out = {}
    for f in sorted(ALIGN.glob("part_*.jsonl")):
        for r in jsonl(f):
            out[r["key"]] = r
    return out


# ======================================================================= read check and crossings
def cmd_check(args):
    require_frozen()
    C = {k: r for k, r in confirmations().items() if r["confirmed"]}
    gids = {int(r["best"][1]) for r in C.values() if r["best"][0] == "gut"}
    wids = {r["best"][1] for r in C.values() if r["best"][0] == "ws"}
    gread = {}
    with open(ROOT / "data/derived/gutenberg_scan/results.jsonl", encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            try:
                d = json.loads(ln)
            except ValueError:
                continue
            i = int(d.get("id", -1)) if str(d.get("id", "")).isdigit() else None
            if i in gids:
                q = d.get("quad") or {}
                ok = d.get("status") == "ok" and all(isinstance((q.get(t) or {}).get("z"), (int, float)) for t in ("B3", "B1_part2"))
                gread[i] = gread.get(i, False) or ok
    ghits = collections.defaultdict(list)
    for ln in open(ROOT / "data/derived/gutenberg_scan/hits.jsonl", encoding="utf-8"):
        d = json.loads(ln)
        if int(d["id"]) in gids:
            ghits[int(d["id"])].append({k: d.get(k) for k in ("stat", "target", "z", "hyphens", "likely_artifact", "decode_ioc",
                                                             "index_like", "cap_density")})
    a2 = collections.defaultdict(list)
    for d in jload(ROOT / "data/derived/scan_triage/a2_untagged.json", []):
        if int(d["id"]) in gids:
            a2[int(d["id"])].append({k: d.get(k) for k in ("target", "hyphens", "a2", "a2_pass")})
    wread, whits = {}, collections.defaultdict(list)
    for f in sorted((WS_DER / "scan").glob("*.jsonl")):
        hits = f.name.endswith(".hits.jsonl")
        for ln in open(f, encoding="utf-8"):
            d = json.loads(ln)
            if d.get("id") in wids:
                if hits:
                    whits[d["id"]].append({k: d.get(k) for k in ("stat", "target", "z", "group", "conv", "gain")})
                else:
                    wread[d["id"]] = wread.get(d["id"], False) or d.get("status") != "error"
    wtri = collections.defaultdict(list)
    for d in (jload(WS_DER / "triage.json", {}) or {}).get("rows", []):
        if d.get("id") in wids:
            wtri[d["id"]].append({k: d.get(k) for k in ("group", "target", "conv", "gain", "z_ref", "a2_pass", "decode_ioc_first_120")})
    out = {"t": now(), "gut": {str(i): {"read": gread.get(i, False), "hits": ghits.get(i, []), "a2": a2.get(i, [])} for i in sorted(gids)},
           "ws": {i: {"read": wread.get(i, False), "hits": whits.get(i, []), "triage": wtri.get(i, [])} for i in sorted(wids)}}
    jdump(out, CHECK_F, indent=1)
    log(f"check: {len(gids)} Gutenberg copies ({sum(gread.get(i, False) for i in gids)} read, {sum(1 for i in gids if ghits.get(i))} "
        f"with logged hits); {len(wids)} Wikisource ({sum(wread.get(i, False) for i in wids)} read, {sum(1 for i in wids if whits.get(i))} with hits)")
    return 0


# ======================================================================= credits and report
def cells():
    """Every stored cell the credits use: (point, lo, hi)."""
    ptc = jload(ROOT / "results/power_to_claim.json")["edition_drift"]["targets"]
    s60 = jload(ROOT / "data/derived/stride60/frozen.json")["power"]
    bb = jload(BB_DER / "frozen.json")["bands_if_null"]
    ws = jload(WS_DER / "frozen.json")["power"]["word"]

    def ptc_cell(t, g, c):
        x = ptc[t][g]["cells"][c]["claim"]
        return (x["p"], x["wilson"][0], x["wilson"][1])

    C = {"B3": {}, "B1_part2": {}}
    for t in C:
        C[t]["gut_same"] = ptc_cell(t, "keyed", "same/prose/0")
        C[t]["gut_diff_1800-1849"] = ptc_cell(t, "keyed_1800-1849", "period/prose/0")
        C[t]["gut_diff_1850-1885"] = ptc_cell(t, "keyed_1850-1885", "period/prose/0")
        C[t]["gut_same_slip"] = ptc_cell(t, "keyed", "same/prose/doi")
        C[t]["gut_diff_slip_1800-1849"] = ptc_cell(t, "keyed_1800-1849", "period/prose/doi")
        C[t]["gut_diff_slip_1850-1885"] = ptc_cell(t, "keyed_1850-1885", "period/prose/doi")
        for lab, cell in (("ws_same", "prose/0/none"), ("ws_diff", "prose/0/keyed_all_0.033")):
            v = ws[t][cell]
            C[t][lab] = (v["pooled_texts"], v["pooled_wilson95"][0], v["pooled_wilson95"][1])
    ocr = {"B3": {}, "B3_short": {}, "B1_part2": {}}
    for s in ("loc|t2|q1", "loc|t2|q2", "loc|t2|q3", "bl|t2|q1", "bl|t2|q2", "bl|t2|q3"):
        u = s60[s]["found_union"]
        ocr["B3"][s] = (u["power"], u["ci95"][0], u["ci95"][1])
        o = s60[s]["found_old_no_rz"]
        ocr["B3_short"][s] = (o["power"], o["ci95"][0], o["ci95"][1])
        b = bb[s]["B1_part2"]
        src = b["natural"] if abs(b["natural"]["power"] - b["power_used"]) < 1e-12 else b["synthetic"]
        ocr["B1_part2"][s] = (b["power_used"], src["ci95"][0], src["ci95"][1])
    return C, ocr


def band(p):
    return "closed" if p >= 0.80 else "evidence against" if p >= 0.50 else "too weak to decide"


def band_det(lo, hi):
    return band(lo) if band(lo) == band(hi) else "straddles"


def book_credit(b, conf, al, chk, C, ocr, mode="primary"):
    """-> per target (P, lo, hi), route label, f."""
    s = b["stratum"]
    out = {}
    route, f = "ocr only", 0.0
    if conf and conf["confirmed"]:
        kind, cid = conf["best"][0], conf["best"][1]
        read = (chk["gut"].get(str(cid), {}) if kind == "gut" else chk["ws"].get(cid, {})).get("read", False)
        a = al.get(b["key"], {})
        hs = a.get("hs")
        if hs:
            f = min(1.0, (hs["body_b"][1] - hs["body_b"][0]) / max(1, hs["n_words_b"]))
        acc = bool(hs and a.get("h1") and min(a["h1"]["share_words_in_runs"], hs["share_words_in_runs"]) >= 0.70
                   and hs["n_body_words"] >= 2000)
        imp = a.get("imprint")
        same = bool(acc and isinstance(imp, int) and isinstance(b["year"], int) and abs(imp - b["year"]) <= 1
                    and hs["events_per_10_words"] <= FROZEN_A["edition"]["cutoff_per_10_words"][s])
        if mode == "all_different":
            same = False
        elif mode == "all_same":
            same = acc
        route = ("not read" if not read else f"{kind} {'same text' if same else 'different printing'}")
        per = "1800-1849" if (b["year"] or 0) <= 1849 else "1850-1885"
        for t in ("B3", "B1_part2"):
            if not read:
                pr = (0.0, 0.0, 0.0)
            elif kind == "gut":
                pr = C[t]["gut_same"] if same else C[t][f"gut_diff_{per}"]
            else:
                pr = C[t]["ws_same"] if same else C[t]["ws_diff"]
            out[t] = pr
    res = {}
    for t in ("B3", "B1_part2"):
        po = ocr["B3" if b["m863"] else "B3_short"][s] if t == "B3" else ocr["B1_part2"][s]
        pr = out.get(t, (0.0, 0.0, 0.0))
        res[t] = tuple(f * max(pr[i], po[i]) + (1 - f) * po[i] for i in range(3))
    return res, route, f


def slip_route(b, conf, al, chk, C):
    """Clean route alone at Beale slips (sensitivity): per target point value, or None if not confirmed/read."""
    if not (conf and conf["confirmed"]):
        return None
    kind, cid = conf["best"][0], conf["best"][1]
    read = (chk["gut"].get(str(cid), {}) if kind == "gut" else chk["ws"].get(cid, {})).get("read", False)
    if not read:
        return {"B3": 0.0, "B1_part2": 0.0}
    a = al.get(b["key"], {})
    hs = a.get("hs")
    acc = bool(hs and a.get("h1") and min(a["h1"]["share_words_in_runs"], hs["share_words_in_runs"]) >= 0.70 and hs["n_body_words"] >= 2000)
    imp = a.get("imprint")
    same = bool(acc and isinstance(imp, int) and isinstance(b["year"], int) and abs(imp - b["year"]) <= 1
                and hs["events_per_10_words"] <= FROZEN_A["edition"]["cutoff_per_10_words"][b["stratum"]])
    per = "1800-1849" if (b["year"] or 0) <= 1849 else "1850-1885"
    return {t: (C[t]["gut_same_slip"] if same else C[t][f"gut_diff_slip_{per}"])[0] for t in ("B3", "B1_part2")}


STRATA = ("loc|t2|q1", "loc|t2|q2", "loc|t2|q3", "bl|t2|q1", "bl|t2|q2", "bl|t2|q3", "loc|t2|all", "bl|t2|all", "all")


def in_stratum(b, s):
    return s == "all" or b["stratum"] == s or (s.endswith("|all") and b["stratum"].startswith(s[:-3]))


def aggregate(W, CR, pop):
    """CR: key -> (credits, route, f, confirmed). -> per stratum table."""
    out = {}
    for s in STRATA:
        bs = [b for b in W if in_stratum(b, s) and (b["m863"] if pop == "m863" else True)]
        n = len(bs)
        k = sum(1 for b in bs if CR[b["key"]][3])
        words = sum(b["n_words_hs"] or 0 for b in bs)
        fw = sum((b["n_words_hs"] or 0) * CR[b["key"]][2] for b in bs)
        row = {"books": n, "confirmed": k, "coverage": k / max(1, n), "coverage_wilson95": wilson(k, n),
               "word_coverage": fw / max(1, words)}
        for t in ("B3", "B1_part2"):
            v = [CR[b["key"]][0][t] for b in bs]
            p, lo, hi = (float(np.mean([x[i] for x in v])) if v else 0.0 for i in range(3))
            base = [CR[b["key"]][4][t] for b in bs]
            pb = float(np.mean([x[0] for x in base])) if base else 0.0
            row[t] = {"power": p, "interval": [lo, hi], "band": band(p), "band_determined": band_det(lo, hi),
                      "ocr_only_power": pb, "gain": p - pb}
        out[s] = row
    return out


def cmd_report(args):
    fz = require_frozen()
    W = [b for b in worklist()]
    CF = confirmations()
    AL = alignments()
    CHK = jload(CHECK_F)
    C, ocr = cells()
    # reproduction check on H1
    repro = {"n": 0, "equal": 0, "diffs": []}
    for b in W:
        if b["group"] == "H1" and b["key"] in CF:
            m = {int(g): v for g, v in b["m833_confirmed"]}
            got = {int(r[1]): r[2] for r in CF[b["key"]]["checked"] if r[0] == "gut"}
            for g, v in m.items():
                repro["n"] += 1
                if got.get(g) is not None and abs(got[g] - v) < 5e-5:
                    repro["equal"] += 1
                else:
                    repro["diffs"].append([b["key"], g, v, got.get(g)])
    missing = [b["key"] for b in W if b["group"] and b["key"] not in CF]
    res = {"module": "beale/m884p2_clean_bulk.py", "written": now(), "frozen_at": fz["frozen_at"], "reproduction_H1": repro,
           "books_without_confirmation_record": len(missing), "cells": {t: {k: list(v) for k, v in C[t].items()} for t in C},
           "ocr_cells": {t: {k: list(v) for k, v in ocr[t].items()} for t in ocr}}
    # confirmation counts
    grp = collections.defaultdict(collections.Counter)
    for b in W:
        if not b["group"]:
            continue
        r = CF.get(b["key"])
        g = b["group"]
        grp[g]["books"] += 1
        if r is None:
            grp[g]["no record"] += 1
            continue
        best = r["best"][2] if r["best"] else None
        grp[g]["confirmed"] += int(r["confirmed"])
        grp[g]["confirmed_0.4"] += int(best is not None and best >= 0.4)
        grp[g]["confirmed_0.6"] += int(best is not None and best >= 0.6)
        if r["confirmed"]:
            grp[g]["by_" + r["best"][0]] += 1
        if best is None:
            grp[g]["no candidate set"] += 1
    res["confirmation"] = {g: dict(v) for g, v in grp.items()}
    # by tier of phase 1 (H1/H2/L/S) x clean source x stratum
    tiers = collections.defaultdict(collections.Counter)
    for b in W:
        r = CF.get(b["key"])
        if r and r["confirmed"]:
            tiers[b["group"]][b["stratum"]] += 1
    res["confirmed_by_group_and_stratum"] = {g: dict(v) for g, v in tiers.items()}
    # read check
    conf_keys = [b["key"] for b in W if CF.get(b["key"], {}).get("confirmed")]
    rd = collections.Counter()
    crossings = []
    for k in conf_keys:
        kind, cid = CF[k]["best"][0], CF[k]["best"][1]
        e = CHK["gut"].get(str(cid), {}) if kind == "gut" else CHK["ws"].get(cid, {})
        rd[(kind, e.get("read", False))] += 1
    for cid, e in CHK["gut"].items():
        if e["hits"]:
            crossings.append({"source": "gutenberg", "id": cid, "hits": e["hits"], "a2": e["a2"],
                              "books": [k for k in conf_keys if CF[k]["best"][0] == "gut" and str(CF[k]["best"][1]) == cid]})
    for cid, e in CHK["ws"].items():
        if e["hits"] or e["triage"]:
            crossings.append({"source": "wikisource", "id": cid, "hits": e["hits"], "triage": e["triage"],
                              "books": [k for k in conf_keys if CF[k]["best"][0] == "ws" and CF[k]["best"][1] == cid]})
    res["read_check"] = {f"{k[0]}|{'read' if k[1] else 'not read'}": v for k, v in rd.items()}
    res["read_check"]["distinct_clean_copies"] = {"gut": len(CHK["gut"]), "ws": len(CHK["ws"])}
    res["crossings"] = crossings
    # edition
    ed = collections.Counter()
    drift = collections.defaultdict(list)
    for k in conf_keys:
        a = AL.get(k, {})
        hs = a.get("hs")
        if not hs:
            ed["no alignment"] += 1
            continue
        drift[CF[k]["best"][0]].append(hs["events_per_10_words"])
    wk = {b["key"]: b for b in W}
    CR, CR_lo, CR_hi = {}, {}, {}
    routes = collections.Counter()
    sens = {}
    for mode in ("primary", "all_different", "all_same"):
        cr = {}
        for b in W:
            conf = CF.get(b["key"])
            credits, route, f = book_credit(b, conf, AL, CHK, C, ocr, mode)
            base, _, _ = book_credit(b, None, AL, CHK, C, ocr, mode)
            cr[b["key"]] = (credits, route, f, bool(conf and conf["confirmed"]), base)
            if mode == "primary" and conf and conf["confirmed"]:
                routes[route] += 1
        sens[mode] = {"m863": aggregate(W, cr, "m863"), "tier": aggregate(W, cr, "tier")}
        if mode == "primary":
            CR = cr
    res["routes"] = dict(routes)
    res["edition"] = {"confirmed": len(conf_keys), "no_alignment": ed["no alignment"],
                      "drift_per_10_words_median": {k: float(np.median(v)) for k, v in drift.items() if v},
                      "drift_per_10_words_quartiles": {k: [float(np.quantile(v, 0.25)), float(np.quantile(v, 0.75))] for k, v in drift.items() if v}}
    acc = sum(1 for k in conf_keys if AL.get(k, {}).get("hs") and min(AL[k]["h1"]["share_words_in_runs"], AL[k]["hs"]["share_words_in_runs"]) >= 0.70
              and AL[k]["hs"]["n_body_words"] >= 2000)
    imp_ok = sum(1 for k in conf_keys if isinstance(AL.get(k, {}).get("imprint"), int) and isinstance(wk[k]["year"], int)
                 and abs(AL[k]["imprint"] - wk[k]["year"]) <= 1)
    res["edition"].update(accepted_alignment=acc, imprint_within_1=imp_ok)
    res["f_median_confirmed"] = float(np.median([CR[k][2] for k in conf_keys])) if conf_keys else None
    res["primary"] = sens["primary"]
    res["sensitivity"] = {"all_different_printing": sens["all_different"], "all_same_text_if_aligned": sens["all_same"]}
    # slip sensitivity: clean route alone, mean over confirmed read books
    sl = [slip_route(wk[k], CF[k], AL, CHK, C) for k in conf_keys]
    sl = [x for x in sl if x is not None]
    res["sensitivity"]["clean_route_at_beale_slips_mean_over_confirmed"] = {t: float(np.mean([x[t] for x in sl])) if sl else None
                                                                            for t in ("B3", "B1_part2")}
    res["B1_207"] = "coverage as B1 part 2 (the same books); power not separately measured, so not credited"
    # per-book table (confirmed only), small
    res["confirmed_books"] = [{"key": k, "group": wk[k]["group"], "stratum": wk[k]["stratum"], "year": wk[k]["year"],
                               "title": wk[k]["title"], "clean": CF[k]["best"], "route": CR[k][1], "f": round(CR[k][2], 4),
                               "drift": (AL.get(k, {}).get("hs") or {}).get("events_per_10_words"),
                               "imprint": AL.get(k, {}).get("imprint"),
                               "B3": round(CR[k][0]["B3"][0], 4), "B1_part2": round(CR[k][0]["B1_part2"][0], 4)} for k in conf_keys]
    jdump(res, RES_JSON, indent=1)
    log(f"report: {len(conf_keys)} confirmed; repro {repro['equal']}/{repro['n']}; routes {dict(routes)}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("--part", default=None)
    a = ap.parse_args(argv)
    return {"freeze": cmd_freeze, "worklist": cmd_worklist, "sets": cmd_sets, "confirm": cmd_confirm, "align": cmd_align,
            "check": cmd_check, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
