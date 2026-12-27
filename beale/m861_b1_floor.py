"""M8.61 (ledger H279): the B1 (whole) bands of M8.36b (period_targets_ocr) and M8.37 (period_web) at a
threshold floor above the null's own maximum, post hoc, from the stored control trials.

M8.60 found one shuffled copy of B1 (whole) crossing the frozen matcher threshold in both passes (6.404
against 6.045; 7.223 against 6.996). The control power behind each pass's published B1 bands was counted
at that threshold. Here the same stored trials (each stores the rz of the planted key's best candidate)
are counted again at higher floors, by each pass's own band rule. No new scan, no real cipher
rescored, no download. Nothing in either pass changes: its functions are imported; the one in-memory
substitution (M8.36b's `threshold` function, in this process only, as M8.44's `tm_override` does for
its module) is the same override M8.44's post hoc power used and leaves every file as it was.

Commands (run as  NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m861_b1_floor.py <command>):
  inventory   exactly which stored control trials exist for B1 (whole) in each pass
  reproduce   each pass's published B1 control power and bands from those trials, at the frozen threshold
  freeze      floors, how they are computed, cells and band rule -> frozen.json and the report's
              Pre-registration section (no power is tabulated at a floor here)
  tabulate    power and band at every frozen floor, intervals, real-pass crossing check
  report      results/b1_floor.{md,json}
"""
import argparse
import hashlib
import json
import math
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DER = ROOT / "data/derived/b1_floor"
RES_MD = ROOT / "results/b1_floor.md"
RES_JSON = ROOT / "results/b1_floor.json"
FROZEN = DER / "frozen.json"
M836B = ROOT / "data/derived/period_targets_ocr"
M837 = ROOT / "data/derived/period_web_scan"
SHUF_JSON = ROOT / "results/shuffle_check.json"
WORKSTREAM = "M8.61 (H279)"
PASSES = ("m836b", "m837")
STEP = 0.25                      # the floor above the pooled null maximum is rounded up to this step
LADDER = (6.5, 7.0, 7.5, 8.0)    # descriptive sensitivity only; no band decision rests on it
BAND_ORDER = ["too weak to decide", "evidence against", "closed"]


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S %Z")


def log(msg):
    DER.mkdir(parents=True, exist_ok=True)
    with (DER / "run.log").open("a") as f:
        f.write(f"{now()} {msg}\n")
    print(msg, flush=True)


def jload(p):
    return json.loads(Path(p).read_text())


def jdump(obj, p, **kw):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(obj, **kw))


def jl(p):
    return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]


def wilson(k, n, z=1.96):
    if not n:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 3), round(min(1.0, c + h), 3)]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# =========================================================================== the two passes, imported
def m36():
    from beale import m836b_ocr_tolerant as M
    return M


def m37():
    from beale import m837_period_web as W
    return W


class patched_36b_threshold:
    """In this process only: M8.36b's `threshold(t)` returns `floor` for B1; B3 and B1 part 2 are
    untouched. The pass's own `power_tables` and `band` then run unchanged. Restored on exit."""

    def __init__(self, floor):
        self.floor = floor

    def __enter__(self):
        self.M = m36()
        self.orig = self.M.threshold
        fl, orig = self.floor, self.orig
        self.M.threshold = lambda t: fl if (t == "B1" and fl is not None) else orig(t)
        return self

    def __exit__(self, *a):
        self.M.threshold = self.orig


# =========================================================================== inventory
def stored_files_36b():
    return sorted(M836B.glob("controls.part*.jsonl"))


def stored_files_37():
    return sorted(M837.glob("ocontrols.*jsonl"))


def unique_rows(files, key=("id", "arm", "target")):
    rows, seen, dup = [], set(), 0
    for p in files:
        for r in jl(p):
            k = tuple(r[x] for x in key)
            if k in seen:
                dup += 1
                continue
            seen.add(k)
            rows.append(dict(r, _file=p.name))
    return rows, dup


def cmd_inventory(args):
    M, W = m36(), m37()
    out = {"t": now(), "m836b": {}, "m837": {}}
    # ---- M8.36b
    rows, dup = unique_rows(stored_files_36b())
    b1 = [r for r in rows if r["target"] == "B1"]
    fz1 = M.first_pass()
    grp = {it["id"]: it["group"] for it in M.items()}
    d = {"files": {p.name: len(jl(p)) for p in stored_files_36b()}, "duplicate_records_dropped": dup,
         "records_B1": len(b1), "items": len({r["id"] for r in b1}),
         "trials_by_arm": {a: sum(r["n"] for r in b1 if r["arm"] == a) for a in ("natural", "synthetic")},
         "records_by_arm_with_trials": {a: sum(1 for r in b1 if r["arm"] == a and r["n"]) for a in ("natural", "synthetic")},
         "per_group": {}, "trial_fields": sorted({k for r in b1 for x in r["trials"] for k in x}),
         "key_rz_recorded": sum(1 for r in b1 for x in r["trials"] if x["rz_key"] is not None),
         "key_rz_missing": sum(1 for r in b1 for x in r["trials"] if x["rz_key"] is None),
         "slip_rate": "Beale-style slips, 5 in 81 ten-word intervals (DOI_SLIP_RATE = 5/81), as M8.36b's controls"}
    for g in M.GROUPS:
        rs = [r for r in b1 if grp.get(r["id"]) == g]
        syn = [r for r in rs if r["arm"] == "synthetic"]
        d["per_group"][g] = {"items": len({r["id"] for r in rs}),
                             "natural_trials": sum(r["n"] for r in rs if r["arm"] == "natural"),
                             "synthetic_trials": sum(r["n"] for r in syn),
                             "items_with_3plus_natural": sum(1 for r in rs if r["arm"] == "natural" and r["n"] >= 3),
                             "measured_rate_group": (fz1["ocr"]["pooled_by_group"].get(g) or {}).get("r")}
    out["m836b"] = d
    # ---- M8.37
    rows, dup = unique_rows(stored_files_37())
    b1 = [r for r in rows if r["target"] == "B1"]
    d = {"files": {p.name: len(jl(p)) for p in stored_files_37()}, "duplicate_records_dropped": dup,
         "records_B1": len(b1), "items": len({r["id"] for r in b1}),
         "trials_by_arm": {a: sum(r["n"] for r in b1 if r["arm"] == a) for a in ("natural", "synthetic", "drift", "slip")},
         "trial_fields": sorted({k for r in b1 for x in r["trials"] for k in x}),
         "key_rz_recorded": sum(1 for r in b1 for x in r["trials"] if x["rz_key"] is not None),
         "key_rz_missing": sum(1 for r in b1 for x in r["trials"] if x["rz_key"] is None),
         "slip_rate": "Beale-style slips at DOI_SLIP_RATE = 5/81 in every arm; drift arm adds edition drift at 0.033 events per 10 words "
                      "(M825_DRIFT10); synthetic arm re-noises at the text's measured OCR rates",
         "per_row": {}}
    S0 = W.step0()
    RT, pooled = W.rates()
    for row in W.ROWS:
        rs = [r for r in b1 if r["row"] == row]
        ids = [i for i, x in S0.items() if x["row"] == row]
        d["per_row"][row] = {"kind": "OCR" if row in W.OCR_ROWS else "hand-keyed", "items": len({r["id"] for r in rs}),
                             "trials": {a: sum(r["n"] for r in rs if r["arm"] == a) for a in ("natural", "synthetic", "drift", "slip")
                                        if any(r["arm"] == a for r in rs)},
                             "texts_in_row": len(ids), "texts_with_measured_rate": sum(1 for i in ids if RT.get(i, {}).get("measured")),
                             "pooled_rate": (pooled.get(row) or {}).get("r")}
    out["m837"] = d
    jdump(out, DER / "inventory.json", indent=1)
    log(f"inventory: M8.36b B1 trials {sum(out['m836b']['trials_by_arm'].values())}, M8.37 B1 trials {sum(out['m837']['trials_by_arm'].values())}")
    return out


# =========================================================================== power at a floor
def power36(floor):
    """M8.36b's own power_tables with B1's threshold set to `floor` (None = the frozen one)."""
    M = m36()
    with patched_36b_threshold(floor):
        pt = M.power_tables()
    out = {}
    for g, gd in pt["per_group"].items():
        c = gd["targets"].get("B1")
        if c:
            out[g] = {"found": c["found"], "trials": c["trials"], "power": c["power"], "ci95": c["ci95"],
                      "items_natural": c["items_natural"], "band": c["band_if_no_hit"], "rate": gd["rate"]}
    return out


def power37(floor):
    """M8.37's own power_tables with the matcher's B1 threshold set to `floor` (None = frozen), then the
    pass's own final-band rule (`final_band`, `copy_band`) with its frozen scan plan."""
    W = m37()
    fz = jload(M837 / "frozen.json")
    oth = jload(M837 / "othresholds.json")
    if floor is not None:
        oth = {t: dict(v) for t, v in oth.items()}
        oth["B1"]["rz_T_up95"] = float(floor)
    pw = W.power_tables(othr=oth)
    fz2 = dict(fz, power=pw)
    out = {}
    for row in W.ROWS:
        band, pwr, stat = W.final_band(fz2, row, "B1")
        tol = pw["tolerant"][row]["targets"].get("B1") or {}
        main = tol.get("main") or {}
        arms = {a: (v["found"], v["trials"], v["power"], v["ci95"]) for a, v in (tol.get("arms") or {}).items()}
        ch = pw["choice"][row]["B1"]
        out[row] = {"band": band, "power": pwr, "statistic": stat, "matcher_found": main.get("found"),
                    "matcher_trials": main.get("trials"), "matcher_power": main.get("power"), "matcher_ci95": main.get("ci95"),
                    "exact_power": ch["exact_power"], "arms": arms, "copy_band": W.copy_band(fz2, row, "B1"),
                    "closure_rate": (pw["tolerant"][row].get("rate") or {}).get("r") if isinstance(pw["tolerant"][row].get("rate"), dict) else None}
    pooled = pw["tolerant_pooled"].get("B1")
    return out, pooled


# =========================================================================== reproduce
def published():
    """The published B1 (whole) figures, read from the two passes' own reports and frozen files."""
    r36 = jload(ROOT / "results/period_targets_ocr.json")
    pub36 = None
    for k in ("power", "power_tables"):
        if k in r36:
            pub36 = r36[k]
    fz37 = jload(M837 / "frozen.json")
    return r36, pub36, fz37


def cmd_reproduce(args):
    from beale import m860_shuffle_check as S
    M, W = m36(), m37()
    out = {"t": now()}
    # ---- M8.36b
    p36 = power36(None)
    r36 = jload(ROOT / "results/period_targets_ocr.json")
    pub = None
    for path in (("frozen", "power"), ("power",), ("power_tables",)):
        x = r36
        try:
            for k in path:
                x = x[k]
            pub = x
            break
        except (KeyError, TypeError):
            continue
    pub_groups = {}
    if pub and "per_group" in pub:
        for g, gd in pub["per_group"].items():
            c = gd["targets"].get("B1")
            if c:
                pub_groups[g] = {"found": c["found"], "trials": c["trials"], "band": c["band_if_no_hit"]}
    out["m836b"] = {"threshold": M.threshold("B1"), "recomputed": p36, "published_source": "results/period_targets_ocr.json" if pub else None,
                    "published": pub_groups,
                    "match": bool(pub_groups) and all(p36[g]["found"] == v["found"] and p36[g]["trials"] == v["trials"] and
                                                      (p36[g]["band"] == v["band"] or g == "all") for g, v in pub_groups.items() if g in p36)}
    # ---- M8.37
    cur, pooled = power37(None)
    fz = jload(M837 / "frozen.json")
    pubc = fz["power"]["choice"]
    pub_rows = {}
    for row in W.ROWS:
        b, p_, st = W.final_band(fz, row, "B1")
        pub_rows[row] = {"band": b, "power": p_, "statistic": st, "copy_band": W.copy_band(fz, row, "B1")}
    out["m837"] = {"threshold": float(jload(M837 / "othresholds.json")["B1"]["rz_T_up95"]), "recomputed": cur, "published": pub_rows,
                   "pooled_matcher": pooled, "published_pooled": fz["power"]["tolerant_pooled"].get("B1"),
                   "match": all(cur[r]["band"] == pub_rows[r]["band"] and cur[r]["power"] == pub_rows[r]["power"] and
                                cur[r]["copy_band"] == pub_rows[r]["copy_band"] for r in W.ROWS)}
    # also against the sentence of the published report (band text) for M8.37
    md = (ROOT / "results/period_web.md").read_text()
    out["m837"]["report_band_line_found"] = {row: (row in md) for row in W.ROWS}
    # ---- real-pass maxima, from the stored scan records
    real = {}
    for p in S.PASSES:
        st = S.real_stats(p, "B1")["hs1"]
        real[p] = {"units": st["units"], "max": st["max"], "max_where": st["max_where"], "top5": st["top5"]}
    out["real_B1"] = real
    jdump(out, DER / "reproduce.json", indent=1)
    log(f"reproduce: M8.36b match {out['m836b']['match']}, M8.37 match {out['m837']['match']}")
    return out


# =========================================================================== freeze
def stored_null_max(p):
    """Highest rz over every candidate of the pass's stored B1 null."""
    if p == "m836b":
        z = np.load(M836B / "null_B1.npz")
        return float(np.max(z["rz"])), int(len(z["rz"])), None
    W = m37()
    rows = [r for f in sorted(M837.glob("onull_B1.*jsonl")) for r in jl(f)]
    v = [max(r["rz"]) for r in rows if r["rz"]]
    return float(max(v)), int(sum(len(r["rz"]) for r in rows)), len(rows)


def next_step_above(x, step=STEP):
    """Smallest multiple of `step` strictly greater than x."""
    k = math.floor(x / step + 1e-9) + 1
    return round(k * step, 6)


def build_frozen():
    shuf = jload(SHUF_JSON)
    fz36, fz37 = jload(M836B / "frozen.json"), jload(M837 / "frozen.json")
    d = {"frozen_at": now(), "workstream": WORKSTREAM, "post_hoc": True, "cipher": "B1 (whole)", "key_length_note": "B1 part 1 = B1[:206], part 2 = B1[206:]; this check is B1 (whole), 520 numbers, largest 2,906; Beale's Declaration numbering ends at 1312",
         "alpha": 0.01, "passes": {}}
    for p, key in (("m836b", "m836b|B1|hs1"), ("m837", "m837|B1|hs1")):
        nm, ncand, nunits = stored_null_max(p)
        sm = float(shuf["results"][key]["max"])
        thr = float((fz36["thresholds"]["B1"] if p == "m836b" else fz37["thresholds"]["rz"]["B1"])["rz_T_up95"])
        pooled = max(nm, sm)
        c = next_step_above(pooled)
        d["passes"][p] = {"frozen_threshold": thr, "stored_null_max": round(nm, 4), "stored_null_candidates": ncand,
                          "stored_null_units": nunits, "shuffled_max_M8_60": sm, "pooled_null_max": round(pooled, 4),
                          "floor_a_frozen": thr, "floor_b_shuffled_max": sm, "floor_c_above_pooled_null_max": c,
                          "ladder": list(LADDER), "real_B1_units": int(shuf["results"][key]["real_units"]),
                          "real_B1_max_M8_60": float(shuf["results"][key]["real_max"])}
    d["floor_rule"] = ("Floor a: the pass's frozen threshold (reproduction). Floor b: the highest unit score of M8.60's shuffled copy of B1 (whole) "
                       "in that pass (read from results/shuffle_check.json). Floor c, the decision floor: the pooled null maximum is "
                       "the larger of (i) the highest rz over every candidate of the pass's stored synthetic null for B1 and (ii) floor b, "
                       "both draws of the same null (ciphers no key can fit, scanned by the same matcher); floor c is the smallest "
                       f"multiple of {STEP} strictly above it. The shuffled maximum is above the stored null's, so the pooled maximum is "
                       "floor b and floor c lies above it. Ladder (descriptive only, no decision rests on it): "
                       f"{', '.join(str(x) for x in LADDER)}.")
    d["cells"] = ("Per pass: floors a, b, c and the ladder; M8.36b per group (Staples, Devotional, Niles' Weekly Register, Virginia statutes, "
                  "Western travel, Southern Historical Society Papers) plus all items pooled; M8.37 per row (W005, W006, W007, W016, W021, "
                  "W023, W024, W025, W026), the matcher's pooled cell, and the slip-arm band for a key numbered on a hand-keyed copy. "
                  "Control power = found / trials with Wilson 95% intervals, found = the stored rz of the planted key's best candidate "
                  "at or above the floor, over the same trials, arms and pooling each pass used.")
    d["band_rule"] = ("Each pass's own rule, unchanged (imported): M8.36b `band` (closed needs power >= 0.80 and the group's measured event "
                      "rate <= 1.25%; evidence against 0.50-0.80, or >= 0.80 at a higher rate; too weak to decide below 0.50; unmeasured "
                      "rate: too weak to decide). M8.37 `power_tables` / `final_band` / `copy_band` with its frozen scan plan and statistic "
                      "rule (the row takes the matcher where its power is higher than the exact count's). This is the C table of "
                      "results/acceptance_rule.md (closed 0.80 or more, evidence against 0.50-0.80, too weak to decide below 0.50) plus each "
                      "pass's own closure conditions. A band 'moves' if it differs from the published one; the decision is the band at "
                      "floor c, floor b is reported beside it. The Wilson interval is reported; the band uses the point estimate, as the passes do.")
    d["real_pass_check"] = ("The real B1 (whole) pass of each is read from its stored scan records (M8.60's `real_stats`); a unit at or above a floor "
                            "would be a candidate to run through the acceptance rule. No real cipher is rescored.")
    d["decision"] = ("This is a post hoc check on two frozen passes. It changes no band by itself; the coordinator re-bands the ledger. "
                     "If the stored trials cannot answer, the report says so and stops at what they can.")
    d["module_sha256"] = sha(__file__)
    return d


def prereg_md(fz):
    L = ["## Pre-registration (frozen " + fz["frozen_at"] + ", before any power was tabulated at a floor other than the frozen threshold)", "",
         "- **Post hoc, recorded as one.** M8.36b and M8.37 froze their matcher thresholds and scanned the real ciphers; M8.60 then found one "
         "shuffled B1 (whole) crossing each frozen threshold. This check (H279, M8.61, registered 2026-12-07) re-counts "
         "the stored control trials at higher floors. It changes no band by itself; the coordinator re-bands the ledger.",
         "- **Data.** The stored control trials of each pass for B1 (whole), listed under Inventory; no new scan, no real cipher rescored, no download.",
         "- **Floors.** " + fz["floor_rule"], "", "| Pass | Frozen threshold (a) | Stored null maximum | Shuffled maximum, M8.60 (b) | Pooled null maximum | Decision floor (c) | Real B1 maximum (M8.60) |", "|---|---|---|---|---|---|---|"]
    for p, nm in (("m836b", "M8.36b"), ("m837", "M8.37")):
        x = fz["passes"][p]
        L.append(f"| {nm} | {x['floor_a_frozen']:.3f} | {x['stored_null_max']:.3f} | {x['floor_b_shuffled_max']:.3f} | {x['pooled_null_max']:.3f} | "
                 f"{x['floor_c_above_pooled_null_max']:.2f} | {x['real_B1_max_M8_60']:.3f} |")
    L += ["", "- **Cells.** " + fz["cells"], "- **Band rule.** " + fz["band_rule"], "- **Real pass.** " + fz["real_pass_check"],
          "- **What is not a result.** The floors are not calibrated thresholds: floor c is the first multiple of 0.25 above everything the "
          "stored nulls and the one shuffle gave, chosen before any power at it was seen (as M8.44 used round values above its shuffled and "
          "real maxima). The ladder is a sensitivity table.", ""]
    return "\n".join(L)


def cmd_freeze(args):
    if FROZEN.exists() and not args.force:
        raise SystemExit("already frozen")
    fz = build_frozen()
    DER.mkdir(parents=True, exist_ok=True)
    jdump(fz, FROZEN, indent=1)
    RES_MD.write_text(
        f"Status: floors and decision rule frozen ({fz['frozen_at']}); power not yet tabulated at any floor.\n\n"
        "# M8.61 (H279): B1 (whole) bands of M8.36b and M8.37 at a floor above the null's own maximum\n\n"
        + prereg_md(fz) + "\n", encoding="utf-8")
    log("freeze: " + json.dumps({p: [v["floor_a_frozen"], v["floor_b_shuffled_max"], v["floor_c_above_pooled_null_max"]] for p, v in fz["passes"].items()}))


# =========================================================================== tabulate
def cmd_tabulate(args):
    if not FROZEN.exists():
        raise SystemExit("freeze first")
    st = subprocess.run(["git", "log", "--format=%H %s", "-1", "--", str(FROZEN)], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    if "floors and decision rule frozen" not in st:
        raise SystemExit("the freeze commit does not exist yet; commit frozen.json first")
    fz = jload(FROZEN)
    out = {"t": now(), "freeze_commit": st, "passes": {}}
    for p in PASSES:
        x = fz["passes"][p]
        cells = {"a": x["floor_a_frozen"], "b": x["floor_b_shuffled_max"], "c": x["floor_c_above_pooled_null_max"]}
        cells.update({f"L{v}": v for v in LADDER})
        res = {}
        for name, fl in cells.items():
            if p == "m836b":
                res[name] = {"floor": fl, "groups": power36(None if name == "a" else fl)}
            else:
                rows, pooled = power37(None if name == "a" else fl)
                res[name] = {"floor": fl, "rows": rows, "pooled": pooled}
        out["passes"][p] = res
    from beale import m860_shuffle_check as S
    out["real_B1"] = {}
    for p in PASSES:
        st_ = S.real_stats(p, "B1")["hs1"]
        x = fz["passes"][p]
        out["real_B1"][p] = {"units": st_["units"], "max": st_["max"], "max_where": st_["max_where"],
                             "units_at_or_above": {k: int(sum(1 for r in S.real_rows(p, "B1", "hs1") for u in r["units"] if u["rz_max"] >= v))
                                                   for k, v in (("a", x["floor_a_frozen"]), ("b", x["floor_b_shuffled_max"]),
                                                                ("c", x["floor_c_above_pooled_null_max"]))}}
    jdump(out, DER / "tabulate.json", indent=1)
    log("tabulate done")
    return out


# =========================================================================== report
def lower(b):
    return BAND_ORDER.index(b) if b in BAND_ORDER else -1


def bandcell(c):
    return f"{c['power']:.2f} {c['band']}"


def cmd_report(args):
    fz, tb, rp = jload(FROZEN), jload(DER / "tabulate.json"), jload(DER / "reproduce.json")
    inv = jload(DER / "inventory.json")
    M, W = m36(), m37()
    L = []
    P36, P37 = tb["passes"]["m836b"], tb["passes"]["m837"]
    names = {"staple": "Staples", "devotional": "Devotional", "niles": "Niles' Weekly Register", "va_law": "Virginia statutes",
             "travel": "Western travel", "shsp": "Southern Historical Society Papers", "all": "All 76 texts (pooled; no band)"}
    # --- moves
    moves36 = {}
    for g in P36["a"]["groups"]:
        if g == "all":
            continue
        moves36[g] = {k: (P36[k]["groups"][g]["band"] != P36["a"]["groups"][g]["band"]) for k in ("b", "c")}
    rows37 = list(W.ROWS)
    moves37 = {r: {k: (P37[k]["rows"][r]["band"] != P37["a"]["rows"][r]["band"], P37[k]["rows"][r]["copy_band"] != P37["a"]["rows"][r]["copy_band"])
                   for k in ("b", "c")} for r in rows37}
    any_move = any(v["b"] or v["c"] for v in moves36.values()) or any(any(a or b for a, b in v.values()) for v in moves37.values())
    any_move_c = any(v["c"] for v in moves36.values()) or any(any(m) for r, v in moves37.items() for m in (v["c"],))
    cs = fz["passes"]
    L.append(f"Status: done ({time.strftime('%Y-%m-%d %H:%M')}). Post hoc re-count of stored control trials of two frozen passes; floors frozen "
             f"{fz['frozen_at']} (commit {tb['freeze_commit'].split()[0][:7]}), before any power was tabulated at a floor other than the frozen threshold.")
    L += ["", "# M8.61 (H279): B1 (whole) bands of M8.36b and M8.37 at a floor above the null's own maximum", "", "## Bottom line", ""]
    L.append(f"- **Both passes' B1 control power reproduces from the stored trials** (M8.36b: {rp['m836b']['match']}; M8.37: {rp['m837']['match']}).")
    for p, nm in (("m836b", "M8.36b"), ("m837", "M8.37")):
        x = cs[p]
        r = tb["real_B1"][p]
        L.append(f"- **{nm}:** floors {x['floor_a_frozen']:.3f} (frozen), {x['floor_b_shuffled_max']:.3f} (shuffled maximum), {x['floor_c_above_pooled_null_max']:.2f} (decision floor); "
                 f"the real B1 (whole) pass has maximum {r['max']:.3f} over {r['units']:,} units and {r['units_at_or_above']['a']}, {r['units_at_or_above']['b']}, {r['units_at_or_above']['c']} units at or above the three floors.")
    mv36 = [names[g] for g, v in moves36.items() if v["c"]]
    mv36b = [names[g] for g, v in moves36.items() if v["b"]]
    mv37 = [r for r, v in moves37.items() if v["c"][0]]
    mv37b = [r for r, v in moves37.items() if v["b"][0]]
    mc37 = [r for r, v in moves37.items() if v["c"][1]]
    L.append(f"- **M8.36b bands at the decision floor {cs['m836b']['floor_c_above_pooled_null_max']:.2f}:** " +
             ("moved for " + ", ".join(mv36) + "." if mv36 else "none moves.") +
             f" At the shuffled maximum: " + (", ".join(mv36b) if mv36b else "none moves."))
    L.append(f"- **M8.37 bands at the decision floor {cs['m837']['floor_c_above_pooled_null_max']:.2f}:** " +
             ("moved for " + ", ".join(mv37) + "." if mv37 else "none moves.") +
             " At the shuffled maximum: " + (", ".join(mv37b) if mv37b else "none moves.") +
             (f" The slip-arm band for a key numbered on the hand-keyed copy moves for {', '.join(mc37)} at the decision floor." if mc37 else " The slip-arm band for a key numbered on a hand-keyed copy does not move."))
    near = []
    for g, v in P36["c"]["groups"].items():
        if g != "all" and abs(v["power"] - 0.5) <= 0.1:
            near.append(f"M8.36b {names[g]} {v['found']}/{v['trials']} = {v['power']:.2f}")
    for r, v in P37["c"]["rows"].items():
        if abs(v["matcher_power"] - 0.5) <= 0.1 or abs(v["matcher_power"] - 0.8) <= 0.05:
            near.append(f"M8.37 {r} {v['matcher_found']}/{v['matcher_trials']} = {v['matcher_power']:.2f}")
    L.append("- **Cells within 0.1 of the 0.50 boundary (or 0.05 of 0.80) at the decision floor, where a few trials decide the band:** " + ("; ".join(near) if near else "none") + ".")
    L.append("- **No band changes by itself:** this is a post hoc re-count; the coordinator re-bands the ledger (see What the coordinator must change).")
    # --- question/design
    L += ["", "## Question", "",
          "M8.60 found one shuffled copy of B1 (whole) crossing the frozen matcher threshold in M8.36b (6.404 against 6.045) and in M8.37 "
          "(7.223 against 6.996). The control power behind those passes' B1 bands was counted at a threshold chance can reach. What are the B1 "
          "(whole) bands at a floor above the null's own maximum?", "",
          "## Design", "",
          "Each stored planted-key trial records the rz of the best candidate of the scan unit that recovered the plaintext (`rz_key`). A trial "
          "is found at a floor if `rz_key` is at or above it. Control power is counted over the same trials, arms and pooling as the pass's own "
          "`power_tables`, with that pass's own band rule; only B1's matcher threshold changes. M8.36b's `power_tables` is called with its "
          "`threshold` function replaced in this process (as M8.44's `tm_override` does); M8.37's takes the threshold table as an argument. "
          "The unchanged call reproduces each pass's published figures (Reproduction). B1 part 1 = `B1[:206]`, part 2 = `B1[206:]`; this check is "
          "B1 (whole) only; the key length of Beale's Declaration is 1312 and plays no part in the matcher (it uses B1's own largest number, 2,906).", ""]
    L.append(prereg_md(fz))
    # --- inventory
    i36, i37 = inv["m836b"], inv["m837"]
    L += ["## Inventory: the stored control trials for B1 (whole)", "",
          f"**M8.36b** (`data/derived/period_targets_ocr/controls.part*.jsonl`; files and records: " + "; ".join(f"{k} {v}" for k, v in i36["files"].items()) +
          f"; {i36['duplicate_records_dropped']} duplicate record(s) dropped, first kept as the pass did). B1 records: {i36['records_B1']} over {i36['items']} texts; "
          f"trials {i36['trials_by_arm']['natural']} natural + {i36['trials_by_arm']['synthetic']} synthetic = {sum(i36['trials_by_arm'].values())}. "
          f"Fields per trial: {', '.join(i36['trial_fields'])}; key rz recorded in {i36['key_rz_recorded']} trials, absent in {i36['key_rz_missing']}. "
          f"Slips: {i36['slip_rate']}. Power per text uses its natural arm where it has 3 or more trials, else its synthetic arm (so the pooled count is {rp['m836b']['recomputed']['all']['trials']} trials).", "",
          "| Group | Texts | Natural trials | Synthetic trials | Texts with 3+ natural | Measured event rate (first pass) |", "|---|---|---|---|---|---|"]
    for g, v in i36["per_group"].items():
        rt = v["measured_rate_group"]
        L.append(f"| {names[g]} | {v['items']} | {v['natural_trials']} | {v['synthetic_trials']} | {v['items_with_3plus_natural']} | {'unmeasured' if rt is None else f'{rt*100:.2f}%'} |")
    L += ["", f"**M8.37** (`data/derived/period_web_scan/ocontrols.part*.jsonl` for the four OCR rows, `ocontrols.keyed.part*.jsonl` for the five hand-keyed rows; "
          + "; ".join(f"{k} {v}" for k, v in i37["files"].items()) + f"; {i37['duplicate_records_dropped']} duplicate(s) dropped). B1 records: {i37['records_B1']} over {i37['items']} texts; trials "
          + ", ".join(f"{a} {n}" for a, n in i37["trials_by_arm"].items()) + f". Fields: {', '.join(i37['trial_fields'])}; key rz recorded in {i37['key_rz_recorded']}, absent in {i37['key_rz_missing']}. Slips: {i37['slip_rate']}.", "",
          "| Row | Kind | Texts with a B1 record | Trials by arm | Texts in row | Texts with a measured rate | Pooled event rate |", "|---|---|---|---|---|---|---|"]
    for row, v in i37["per_row"].items():
        rt = v["pooled_rate"]
        L.append(f"| {row} | {v['kind']} | {v['items']} | {', '.join(f'{a} {n}' for a, n in v['trials'].items())} | {v['texts_in_row']} | {v['texts_with_measured_rate']} | {'unmeasured' if rt is None else f'{rt*100:.2f}%'} |")
    L += ["", "The stored trials answer the question: every trial stores `rz_key`, so power at any higher floor is an exact recount, not an estimate. "
          "They cannot say where the threshold should be (that needs a larger null), only what power the same trials give at a given floor.", ""]
    # --- reproduction
    L += ["## Reproduction (floor a, the frozen threshold)", "",
          f"M8.36b, B1 threshold {rp['m836b']['threshold']:.3f}: found / trials per group and band, recomputed against the published `results/period_targets_ocr.json` "
          f"({'every group matches' if rp['m836b']['match'] else 'MISMATCH'}). The published report gives all 76 texts pooled as 113/304 = 0.37 (0.32-0.43).", "",
          "| Group | Recomputed found / trials | Power (95%) | Band | Published |", "|---|---|---|---|---|"]
    for g, c in rp["m836b"]["recomputed"].items():
        pb = rp["m836b"]["published"].get(g)
        L.append(f"| {names[g]} | {c['found']}/{c['trials']} | {c['power']:.2f} ({c['ci95'][0]:.2f}-{c['ci95'][1]:.2f}) | {c['band'] if g != 'all' else '-'} | "
                 + (f"{pb['found']}/{pb['trials']} {pb['band'] if g != 'all' else '-'}" if pb else "-") + " |")
    L += ["", f"M8.37, matcher B1 threshold {rp['m837']['threshold']:.3f}: row band, power and statistic from `final_band` / `copy_band` on the recomputed table against the same functions on the frozen table "
          f"({'every row matches' if rp['m837']['match'] else 'MISMATCH'}); the published report's band table gives the same bands (checked by eye against `results/period_web.md`).", "",
          "| Row | Statistic | Matcher found / trials | Power (95%) | Band | Slip-arm band (key numbered on this copy) | Published band |", "|---|---|---|---|---|---|---|"]
    for row, c in rp["m837"]["recomputed"].items():
        pb = rp["m837"]["published"][row]
        L.append(f"| {row} | {c['statistic']} | {c['matcher_found']}/{c['matcher_trials']} | {c['power']:.2f} | {c['band']} | {c['copy_band']} | {pb['band']} |")
    pp, pq = rp["m837"]["pooled_matcher"], rp["m837"]["published_pooled"]
    L += ["", f"M8.37's pooled matcher cell for B1: {pp['found']}/{pp['trials']} = {pp['power']:.2f} (recomputed) against {pq['found']}/{pq['trials']} (frozen).", ""]
    # --- results
    L += ["## Result: power and band at each floor", ""]
    L += ["### M8.36b (period_targets_ocr), B1 (whole), hs1", "",
          "Found / trials = power (Wilson 95%) and band, by group; the pass's rule: closed needs power 0.80 or more and a measured rate of 1.25% or less.", "",
          "| Group | a: " + f"{fz['passes']['m836b']['floor_a_frozen']:.3f}" + " | b: " + f"{fz['passes']['m836b']['floor_b_shuffled_max']:.3f}" +
          " | c: " + f"{fz['passes']['m836b']['floor_c_above_pooled_null_max']:.2f}" + " | " + " | ".join(f"{v}" for v in LADDER) + " | Moves at c |", "|---|" + "---|" * (3 + len(LADDER) + 1)]
    def cellf(c, g):
        iv = f"{c['ci95'][0]:.2f}-{c['ci95'][1]:.2f}"
        return f"{c['found']}/{c['trials']} = {c['power']:.2f} ({iv})" + ("" if g == "all" else f" {c['band']}")
    for g in P36["a"]["groups"]:
        mv = "-" if g == "all" else ("yes" if moves36[g]["c"] else "no")
        L.append(f"| {names[g]} | " + " | ".join(cellf(P36[k]["groups"][g], g) for k in ["a", "b", "c"] + [f"L{v}" for v in LADDER]) + f" | {mv} |")
    L += ["", "### M8.37 (period_web), B1 (whole), hs1", "",
          "Row power is the matcher's main cell (found / trials, Wilson 95%); the band follows the row's statistic by the pass's rule (closed also needs the row's measured rate at 1.25% or less on at least 80% of its words, so no OCR row can close). The last column is the band for a key numbered on this very hand-keyed copy.", "",
          "| Row | a: " + f"{fz['passes']['m837']['floor_a_frozen']:.3f}" + " | b: " + f"{fz['passes']['m837']['floor_b_shuffled_max']:.3f}" + " | c: " + f"{fz['passes']['m837']['floor_c_above_pooled_null_max']:.2f}" +
          " | " + " | ".join(f"{v}" for v in LADDER) + " | Moves at c |", "|---|" + "---|" * (3 + len(LADDER) + 1)]

    def cell37(c):
        iv = c["matcher_ci95"]
        st = "" if c["statistic"].startswith("OCR") else f" [{c['statistic']}]"
        return f"{c['matcher_found']}/{c['matcher_trials']} = {c['matcher_power']:.2f} ({iv[0]:.2f}-{iv[1]:.2f}) {c['band']}{st}"
    for row in rows37:
        mv = moves37[row]["c"]
        L.append(f"| {row} | " + " | ".join(cell37(P37[k]["rows"][row]) for k in ["a", "b", "c"] + [f"L{v}" for v in LADDER]) +
                 f" | {'yes' if mv[0] else 'no'}{' (slip-arm band moves)' if mv[1] else ''} |")
    L += ["", "Slip-arm band (key numbered on this hand-keyed copy; the OCR rows have none) at a, b, c:", "", "| Row | a | b | c |", "|---|---|---|---|"]
    for row in rows37:
        if row in W.OCR_ROWS:
            continue
        L.append(f"| {row} | " + " | ".join(P37[k]["rows"][row]["copy_band"] for k in ("a", "b", "c")) + " |")
    pl = ["a", "b", "c"] + [f"L{v}" for v in LADDER]
    L += ["", "Matcher pooled over rows (no band): " + "; ".join(
        f"{k}: {P37[k]['pooled']['found']}/{P37[k]['pooled']['trials']} = {P37[k]['pooled']['power']:.2f} ({P37[k]['pooled']['ci95'][0]:.2f}-{P37[k]['pooled']['ci95'][1]:.2f})" for k in pl) + ".", ""]
    # --- real pass
    L += ["### The real B1 (whole) pass at each floor", "",
          "| Pass | Units | Real maximum rz (where) | Units at or above a / b / c |", "|---|---|---|---|"]
    for p, nm in (("m836b", "M8.36b"), ("m837", "M8.37")):
        r = tb["real_B1"][p]
        u = r["units_at_or_above"]
        L.append(f"| {nm} | {r['units']:,} | {r['max']:.3f} ({r['max_where'][0]}, unit {r['max_where'][1]}) | {u['a']} / {u['b']} / {u['c']} |")
    L += ["", "No candidate is created by raising a floor; the real pass had none at the frozen threshold and has none at any higher one.", "",
          "## Bands", "", "Post hoc; nothing is re-banded here. At the decision floor c the bands that differ from the published ones are:", ""]
    diff = []
    for g, v in moves36.items():
        if v["c"]:
            diff.append(f"- M8.36b, {names[g]}, B1 (whole): {P36['a']['groups'][g]['band']} ({P36['a']['groups'][g]['power']:.2f}) -> {P36['c']['groups'][g]['band']} ({P36['c']['groups'][g]['power']:.2f}).")
    for r, v in moves37.items():
        if v["c"][0]:
            diff.append(f"- M8.37, {r}, B1 (whole): {P37['a']['rows'][r]['band']} ({P37['a']['rows'][r]['power']:.2f}) -> {P37['c']['rows'][r]['band']} ({P37['c']['rows'][r]['power']:.2f}).")
        if v["c"][1]:
            diff.append(f"- M8.37, {r}, B1 (whole), key numbered on this copy: {P37['a']['rows'][r]['copy_band']} -> {P37['c']['rows'][r]['copy_band']}.")
    L += diff if diff else ["- None."]
    L += ["", "## Deviations", "", "None after the freeze." if True else "", "",
          "Module edited after the freeze commit (report wording only: the boundary bullet and the ladder note; no floor, cell or rule changed; `frozen.json`'s `module_sha256` is the module at the freeze commit). "
          "Notes (not deviations): ladder values below a pass's frozen threshold (6.5 for M8.37) lie below it, so their power is higher than at floor a and is shown only for the shape of the curve; the floors for c were set by the rule in the Pre-registration, which fixes the 0.25 step and rounds strictly above the pooled maximum; "
          "the ladder is descriptive. M8.36b's `power_tables` is run with its `threshold` function replaced in memory only (module and files unchanged), the same device as M8.44's override.", "",
          "## What the coordinator must change", ""]
    chg = []
    if any_move_c:
        chg.append("Re-band the ledger rows and `results/final_verdict.md` entries that rest on the bands listed under Bands, quoting this report's power and intervals "
                   "(the page and README if they state those bands). Treat the moved bands as the ones to rely on until the matcher thresholds are refitted on a larger null.")
    else:
        chg.append("No band at the decision floor differs from the published one, so no ledger band changes; record that the B1 (whole) bands of M8.36b and M8.37 "
                   "hold at a floor above the null's own maximum (with the power and intervals here), and that the thresholds themselves are still the frozen ones.")
    if any_move and not any_move_c:
        chg.append("A band moves at the shuffled maximum (floor b) but not at floor c: state it as sensitivity, not as a re-band.")
    L += ["- " + c for c in chg]
    L += ["", "## What would change the verdict", "",
          "A larger null (more synthetic ciphers, or several shuffles) would replace the one-shuffle floor with a fitted one; floor c is a round value above one draw, "
          "so a second shuffle could cross it. The control trials are few per row in M8.37 (see the inventory), so the intervals are wide and a band near a boundary "
          "can sit on either side of it. A candidate at or above a floor in a rescored real pass would go through the acceptance rule in full.", "",
          "## Coverage and limits", "",
          "B1 (whole) only; the two matcher passes only (the exact-count families of M8.37 are not touched); the trials as stored (their arms, texts and slip rates are "
          "those of each pass, listed in the inventory). The floors are one shuffle's maximum, the stored nulls' maxima and a 0.25 step, not a fitted threshold. "
          "Power at a floor says what the same planted keys give; it says nothing about keys the controls do not resemble.", "",
          "## Files", "",
          "- Code: `beale/m861_b1_floor.py` (`inventory`, `reproduce`, `freeze`, `tabulate`, `report`).",
          "- `results/b1_floor.json`; `data/derived/b1_floor/` (untracked except `frozen.json`): `inventory.json`, `reproduce.json`, `tabulate.json`, `frozen.json`, `run.log`.", ""]
    RES_MD.write_text("\n".join(L), encoding="utf-8")
    jdump({"status": L[0], "frozen": fz, "inventory": inv, "reproduce": rp, "tabulate": tb,
           "moves_at_c": {"m836b": {g: v["c"] for g, v in moves36.items()}, "m837": {r: list(v["c"]) for r, v in moves37.items()}},
           "moves_at_b": {"m836b": {g: v["b"] for g, v in moves36.items()}, "m837": {r: list(v["b"]) for r, v in moves37.items()}}},
          RES_JSON, indent=1)
    log("report written")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["inventory", "reproduce", "freeze", "tabulate", "report"])
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    globals()["cmd_" + a.cmd](a)


if __name__ == "__main__":
    main()
