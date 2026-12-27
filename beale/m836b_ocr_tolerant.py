"""M8.36b (ledger H252, second pass): the 76 targeted Internet Archive texts scanned with M8.8's
OCR-tolerant matcher (beale.newspapers / beale.newspapers_scan: in every window of 60 starts the best
exact-count start is refined against word splits, merges, drops and insertions and against Beale's
marker slips; the statistic is rz, the refined z standardized within its scan unit; the threshold is
a generalized Pareto fit above the null's 0.99 quantile, bootstrap upper 95%, family-wise alpha = 0.01
over the scan's K windows).

A scan unit here is 24,000 consecutive starts of one text (M8.8's calibration unit, about one
four-page newspaper issue); a text's short last piece joins the unit before it.

Order of work (nothing before `scan` scores a real cipher; `scan` refuses to run before the freeze):
  inventory  units and K per target and hyphen convention
  null       synthetic target-shaped ciphers keyed on books that are not among the 76 texts, scanned
             over a random 20% of the units
  controls   natural (key numbered on the clean copy, searched in the OCR unit that holds it) and
             synthetic (a clean book slice re-noised at the item's measured rates and spliced into one
             of the item's units), Beale-like slips; every trial stores the key candidate's rz
  freeze     thresholds + power + bands -> frozen.json and the report's Pre-registration
  scan       the real pass (B3 under both hyphen conventions; B1 part 2 and B1 with hyphenated = 1)
  a2         held-out halves for any unit candidate at or above its threshold
  report     results/period_targets_ocr.{md,json}

Run as  .venv/bin/python -I beale/m836b_ocr_tolerant.py <command>  (-I: the inputs are downloads).
Reads, and never writes, the first pass's folder data/derived/period_targets_scan/.
"""
import argparse
import hashlib
import json
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DER = ROOT / "data/derived/period_targets_ocr"
P1 = ROOT / "data/derived/period_targets_scan"          # first pass: read only
RES_MD = ROOT / "results/period_targets_ocr.md"
RES_JSON = ROOT / "results/period_targets_ocr.json"
FROZEN = DER / "frozen.json"
FREEZE_MARK = DER / "FREEZE_COMMIT"
STOP = DER / "STOP"
LOG = DER / "run.log"
UNIT = 24_000            # starts per scan unit (newspapers.ISSUE_WORDS)
UNIT_MIN = 8_000         # a last piece with fewer starts joins the unit before it
SLACK = 100              # words kept beyond a unit's last key span, for the refinement's offsets
NULL_SHARE = 0.20
ALPHA = 0.01
TARGETS = ("B3", "B1_part2", "B1")
CONVS = {"B3": ("hs1", "hs2"), "B1_part2": ("hs1",), "B1": ("hs1",)}
N_SYN, N_NAT = 4, 4      # planted keys per item, target and arm
R_CLOSE = 0.0125
SEED = 8362
GROUPS = ("staple", "devotional", "niles", "va_law", "travel", "shsp")
GNAME = {"staple": "Staples", "devotional": "Devotional", "niles": "Niles' Weekly Register", "va_law": "Virginia statutes",
         "travel": "Western travel", "shsp": "Southern Historical Society Papers", "all": "All 76"}
TNAME = {"B3": "B3", "B1_part2": "B1 part 2", "B1": "B1 (whole)"}
DROP_POOL = {"pg10"}     # the King James Bible is reprinted inside the prayer books and Niles': not a non-member


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def log(msg):
    DER.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:
        f.write(f"{now()} {msg}\n")
    print(msg, flush=True)


def jdump(obj, p, **kw):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, default=lambda o: o.item() if hasattr(o, "item") else str(o), **kw))
    tmp.replace(p)


def jl(p):
    p = Path(p)
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


def wilson(k, n, z=1.96):
    if not n:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(float(max(0.0, c - h)), 3), round(float(min(1.0, c + h)), 3)]


def targets():
    from beale.gutenberg_scan import TARGETS as GT
    return {t: np.asarray(GT["quad"][t], np.int64) for t in TARGETS}


def first_pass():
    return json.loads((P1 / "frozen.json").read_text())


def items():
    from beale import m836_period_targets as M1
    return M1.items()


_W = {}


def stream(it, conv):
    """The item's word-initial stream as the first pass scanned it: Google's preface and stamps
    removed, line-end hyphens joined; hs1 = a hyphenated word is one word, hs2 = two."""
    from beale import m836_period_targets as M1
    from beale.m6_keysearch import word_initials
    key = (it["id"], conv)
    if key not in _W:
        if len(_W) > 3:
            _W.clear()
        text = M1.running(M1.item_text(it)[0])
        _W[key] = np.ascontiguousarray(word_initials(text, conv == "hs2"), np.int64)
    return _W[key]


def units(n_words, maxc):
    """[(first start, number of starts)] covering every start of a text of n_words."""
    n = n_words - maxc + 1
    if n <= 0:
        return []
    cuts = list(range(0, n, UNIT))
    if len(cuts) > 1 and n - cuts[-1] < UNIT_MIN:
        cuts.pop()
    return [(a, (cuts[i + 1] if i + 1 < len(cuts) else n) - a) for i, a in enumerate(cuts)]


def unit_slice(W, a, n, maxc):
    return W[a: a + n + maxc - 1 + SLACK]


def unit_of(us, s):
    for k, (a, n) in enumerate(us):
        if a <= s < a + n:
            return k
    return None


def cmd_inventory(args):
    T = targets()
    rows = []
    for it in items():
        r = {"id": it["id"], "group": it["group"], "n": {}}
        for conv in ("hs1", "hs2"):
            n = len(stream(it, conv))
            r["n"][conv] = n
            for t in TARGETS:
                if conv in CONVS[t]:
                    us = units(n, int(T[t].max()))
                    r[f"{t}|{conv}"] = {"units": len(us), "windows": int(sum(-(-x // 60) for _, x in us))}
        rows.append(r)
        print(r, flush=True)
    K = {t: int(sum(r[f"{t}|{c}"]["windows"] for r in rows for c in CONVS[t])) for t in TARGETS}
    NU = {t: int(sum(r[f"{t}|{c}"]["units"] for r in rows for c in CONVS[t])) for t in TARGETS}
    jdump({"t": now(), "K": K, "units": NU, "items": rows}, DER / "inventory.json", indent=1)
    log(f"inventory: K {K}, units {NU}")


def inventory():
    return json.loads((DER / "inventory.json").read_text())


def pool(shard):
    from beale import newspapers as NP
    p = NP.Pool(n_hf=40, hf_shard=shard)
    p.items = [x for x in p.items if x[0] not in DROP_POOL]
    return p


# =========================================================================== null
def cmd_null(args):
    """Per target: synthetic ciphers shaped like the target (its length and number distribution,
    English plaintext, Beale-style slips), each keyed on a random book of the pool, scanned over a
    random 20% of the (item, convention, unit) triples. rz of every deduplicated candidate."""
    from beale import newspapers as NP
    from beale import newspapers_scan as NS
    T = targets()
    its = items()
    P = pool(-5)
    for ti, t in enumerate(args.targets.split(",")):
        outp = DER / f"null_{t}.json"
        if outp.exists():
            continue
        rng = np.random.default_rng([SEED, 1, ti])
        maxc = int(T[t].max())
        triples = [(i, conv, k) for i, it in enumerate(its) for conv in CONVS[t]
                   for k in range(len(units(len(stream(it, conv)), maxc)))]
        pick = sorted(triples[j] for j in rng.choice(len(triples), int(round(NULL_SHARE * len(triples))), replace=False))
        rz_all, zr_all, per = [], [], []
        t0 = time.time()
        for c, (i, conv, k) in enumerate(pick):
            W = stream(its[i], conv)
            a, n = units(len(W), maxc)[k]
            cs = NS.synth_cipher(T[t], P, rng)
            cp = NP.OCRCipher(cs)
            r = NP.issue_scan(unit_slice(W, a, n, cp.maxc), cp)
            kk = NP._dedupe(r)
            rz_all.append(r["rz"][kk])
            zr_all.append(r["z_ref"][kk])
            per.append({"id": its[i]["id"], "conv": conv, "unit": k, "n": int(len(kk)), "rz_max": float(r["rz"][kk].max())})
            if c % 25 == 0:
                log(f"null {t} {c}/{len(pick)} units, {sum(len(x) for x in rz_all)} candidates, {time.time() - t0:.0f} s")
        rz, zr = np.concatenate(rz_all), np.concatenate(zr_all)
        K = inventory()["K"][t]
        np.savez_compressed(DER / f"null_{t}.npz", rz=rz, z_ref=zr)
        res = {"target": t, "share": NULL_SHARE, "n_units_all": len(triples), "n_units": len(per), "n_candidates": int(len(rz)),
               "K": K, "secs": round(time.time() - t0), "rz": NS.gpd_threshold(rz, K), "z_ref": NS.gpd_threshold(zr, K),
               "rz_quantiles": {str(q): float(np.quantile(rz, q)) for q in (0.5, 0.9, 0.99, 0.999)},
               "pool": [nm for nm, _ in P.items], "per_unit": per}
        jdump(res, outp, indent=1)
        log(f"null {t} done: {len(rz)} candidates in {len(per)} units, K {K}, T_up95 {res['rz']['T_up95']:.3f} "
            f"(point {res['rz']['T_point']:.3f}, max {res['rz']['max']:.3f})")


def threshold(t):
    return float(json.loads((DER / f"null_{t}.json").read_text())["rz"]["T_up95"])


# =========================================================================== controls
def _key_stats(W, cp, pl):
    """Scan one unit; -> rz of the best key candidate (>= 25% of the plaintext right), its accuracy,
    whether the unit's top candidate is the key."""
    from beale import newspapers as NP
    r = NP.issue_scan(W, cp)
    acc = np.array([(NP.decode_profile(W, cp, int(s_), pr) == pl).mean() for s_, pr in zip(r["starts"], r["profs"])])
    k = acc >= NP.KEY_ACC
    kv = float(r["rz"][k].max()) if k.any() else None
    return {"rz_key": None if kv is None else round(kv, 3), "acc": round(float(acc[k].max() if k.any() else acc.max()), 3),
            "top_is_key": bool(k[int(np.argmax(r["rz"]))]), "rz_top": round(float(r["rz"].max()), 3)}


def cmd_controls(args):
    """Planted keys per item and target (resumable; --part i/n splits the items). Hyphenated = 1."""
    from beale import m836_period_targets as M1
    from beale import newspapers as NP
    from beale.drift_refine import DOI_SLIP_RATE, encode, number_weights, slipped_numbering
    from beale.m6_keysearch import word_initials
    T = targets()
    fz1 = first_pass()
    RT = fz1["ocr"]["per_item"]
    its_all = items()
    its = {it["id"]: it for it in its_all}
    part, nparts = (int(x) for x in args.part.split("/"))
    P = pool(-6)
    outp = DER / f"controls.part{part}{'r' if args.reverse else ''}.jsonl"
    tg = args.targets.split(",")
    t0 = time.time()
    order = list(enumerate(its_all))
    if args.reverse:        # a helper working the same part from the other end; both skip what any worker has written
        order = order[::-1]
    with outp.open("a") as fo:
        for n_it, it in order:
            if n_it % nparts != part:
                continue
            done = {(r["id"], r["arm"], r["target"]) for f in sorted(DER.glob("controls.part*.jsonl")) for r in jl(f)}
            if all((it["id"], "synthetic", t) in done for t in tg):
                continue
            if STOP.exists():
                log("controls: STOP")
                return
            tid, rt = it["id"], RT[it["id"]]
            W0 = stream(it, "hs1")
            ap = P1 / "align" / f"{tid}.npz"
            al = np.load(ap, allow_pickle=False) if ap.exists() else None
            refW = {}
            for t in tg:
                c = T[t]
                n, nmax = len(c), int(c.max())
                wts = number_weights(c, nmax)
                us = units(len(W0), nmax)
                rng = np.random.default_rng([SEED, 2, int(tid[1:]), TARGETS.index(t)])
                # ---- synthetic: a clean book slice, numbered Beale's way, re-noised at the item's rates, spliced in
                if (tid, "synthetic", t) not in done:
                    rows = []
                    for trial in range(N_SYN):
                        while True:
                            ih, ip = (int(x) for x in rng.choice(len(P), 2, replace=False))
                            A = P.arrays(ih)
                            if len(A[0]) > nmax + 3000:
                                break
                        a0 = int(rng.integers(0, len(A[0]) - nmax - 500))
                        key = NP.sub(A, a0, a0 + nmax + 400)
                        L = P.letters(ip)
                        b = int(rng.integers(0, len(L) - n))
                        pl = L[b:b + n]
                        nums, words, _ = slipped_numbering(nmax, DOI_SLIP_RATE, rng)
                        if words.max() >= len(key[0]):
                            continue
                        cs = encode(pl, key[0], nums, words, wts, rng)
                        Wk, _ = NP.ocr_noise(key, rt["r"], garble=rt["g"], seed=int(rng.integers(2 ** 31)))
                        a, nn = us[int(rng.integers(len(us)))]
                        U = unit_slice(W0, a, nn, nmax).copy()
                        if len(U) < len(Wk) + 1200:
                            continue
                        at = int(rng.integers(500, len(U) - len(Wk) - 500))
                        U = np.concatenate([U[:at], Wk, U[at + len(Wk):]])
                        rows.append(_key_stats(np.ascontiguousarray(U, np.int64), NP.OCRCipher(cs), pl))
                    fo.write(json.dumps({"id": tid, "group": it["group"], "arm": "synthetic", "target": t, "r": rt["r"],
                                         "g": rt["g"], "measured": rt["measured"], "n": len(rows), "trials": rows}) + "\n")
                    fo.flush()
                # ---- natural: the key numbered on the clean copy, searched in the OCR unit that holds it
                if (tid, "natural", t) not in done and al is not None and len(al["seg"]):
                    seg, ma_all, refn = al["seg"], al["ma"], [str(x) for x in al["refs"]]
                    offs = np.concatenate([[0], np.cumsum(seg[:, 1] - seg[:, 0])])
                    cand = []
                    for si, (i0, i1, j0, j1, ri, _, _) in enumerate(seg):
                        ma = ma_all[offs[si]:offs[si + 1]]
                        ok = np.nonzero(ma >= 0)[0]
                        js = ma[ok] + j0
                        keep = js + nmax + 120 < j1
                        cand += [(si, int(i0 + a_), int(j)) for a_, j in zip(ok[keep][::7], js[keep][::7])]
                    rows = []
                    for trial in range(N_NAT if cand else 0):
                        si, i_true, j_s = cand[int(rng.integers(len(cand)))]
                        name = refn[int(seg[si][4])]
                        if name not in refW:
                            refW[name] = np.ascontiguousarray(word_initials(M1.ref_text(name, its)), np.int64)
                        Wb = refW[name]
                        nums, words, _ = slipped_numbering(nmax, DOI_SLIP_RATE, rng)
                        k = unit_of(us, i_true)
                        if j_s + int(words.max()) + 1 >= len(Wb) or k is None:
                            continue
                        L = P.letters(int(rng.integers(len(P))))
                        b = int(rng.integers(0, len(L) - n))
                        pl = L[b:b + n]
                        cs = encode(pl, Wb[j_s:], nums, words, wts, rng)
                        a, nn = us[k]
                        rows.append(dict(_key_stats(unit_slice(W0, a, nn, nmax), NP.OCRCipher(cs), pl), ref=name,
                                         seg_rate=round(int(seg[si][6]) / max(1, int(seg[si][5])), 5)))
                    fo.write(json.dumps({"id": tid, "group": it["group"], "arm": "natural", "target": t, "n": len(rows),
                                         "two_scans": all(x.startswith("item:") for x in refn), "trials": rows}) + "\n")
                    fo.flush()
            log(f"controls {tid} part {part} {','.join(tg)} {round(time.time() - t0)}s")


def band(power, r, measured):
    if power is None:
        return "not tested"
    if not measured:
        return "too weak to decide (rate unmeasured)"
    if power >= 0.80:
        return "closed" if r <= R_CLOSE else "evidence against"
    return "evidence against" if power >= 0.50 else "too weak to decide"


def power_tables():
    rows, seen = [], set()
    for p in sorted(DER.glob("controls.part*.jsonl")):
        for r in jl(p):
            if (r["id"], r["arm"], r["target"]) not in seen:      # two workers may both have run one item
                seen.add((r["id"], r["arm"], r["target"]))
                rows.append(r)
    Tt = {t: threshold(t) for t in TARGETS if (DER / f"null_{t}.json").exists()}
    fz1 = first_pass()
    pooled = fz1["ocr"]["pooled_by_group"]
    by = defaultdict(dict)
    for r in rows:
        if r["target"] not in Tt:
            continue
        r["found"] = sum(1 for x in r["trials"] if x["rz_key"] is not None and x["rz_key"] >= Tt[r["target"]])
        r["recovered"] = sum(1 for x in r["trials"] if x["rz_key"] is not None)
        by[(r["id"], r["target"])][r["arm"]] = r
    grp = {it["id"]: it["group"] for it in items()}
    out = {"per_group": {}, "by_arm": {}, "per_item": {}}
    for tid in grp:
        d = {}
        for t in Tt:
            arms = by.get((tid, t), {})
            nat, syn = arms.get("natural"), arms.get("synthetic")
            use = nat if (nat and nat["n"] >= 3) else syn
            if use and use["n"]:
                d[t] = {"arm": use["arm"], "n": use["n"], "found": use["found"],
                        "natural": [nat["found"], nat["n"]] if nat and nat["n"] else None,
                        "synthetic": [syn["found"], syn["n"]] if syn and syn["n"] else None}
        out["per_item"][tid] = d
    for g in GROUPS + ("all",):
        ids = [i for i, gg in grp.items() if g == "all" or gg == g]
        gd = {"items": len(ids), "rate": pooled.get(g), "measured": g in pooled and g != "all" or g == "all", "targets": {}}
        if g == "all":
            gd["measured"] = False      # a pooled rate over groups, one of them unmeasured: no band for the whole set
        for t in Tt:
            cells = [out["per_item"][i][t] for i in ids if t in out["per_item"][i]]
            n, k = sum(c["n"] for c in cells), sum(c["found"] for c in cells)
            if n:
                r_ = (pooled.get(g) or {}).get("r")
                gd["targets"][t] = {"trials": n, "found": k, "power": round(k / n, 3), "ci95": wilson(k, n),
                                    "items_natural": sum(1 for c in cells if c["arm"] == "natural"),
                                    "band_if_no_hit": band(k / n, r_ if r_ is not None else 1.0, gd["measured"]) if g != "all" else "-"}
        out["per_group"][g] = gd
        for arm in ("natural", "synthetic"):
            for t in Tt:
                rs = [r for r in rows if r["arm"] == arm and r["target"] == t and r["n"] and (g == "all" or r["group"] == g)]
                n, k = sum(r["n"] for r in rs), sum(r["found"] for r in rs)
                if n:
                    out["by_arm"].setdefault(g, {}).setdefault(arm, {})[t] = {
                        "found": k, "trials": n, "power": round(k / n, 3), "ci95": wilson(k, n),
                        "key_recovered": sum(r["recovered"] for r in rs)}
    return out


# =========================================================================== freeze
def cmd_freeze(args):
    if FROZEN.exists() and not args.force:
        raise SystemExit("already frozen")
    inv = inventory()
    fz1 = first_pass()
    nulls = {t: {k: v for k, v in json.loads((DER / f"null_{t}.json").read_text()).items() if k != "per_unit"} for t in TARGETS}
    out = {"frozen_at": time.strftime("%Y-%m-%d %H:%M:%S %Z"), "workstream": "M8.36b (H252, OCR-tolerant pass)",
           "statistic": "rz: the refined z (newspapers.ocr_refine_batch on the best exact-count start of every window of 60 "
                        "starts) standardized by the median and MAD of its scan unit's candidates",
           "unit": {"starts": UNIT, "min_last": UNIT_MIN, "slack_words": SLACK},
           "targets": {"B3": "618 numbers, max 975; hyphenated word = 1 and = 2 words",
                       "B1_part2": "B1[206:], 314 numbers, max 2906; hyphenated = 1. B1[207:] differs by one number and is not "
                                   "scanned separately", "B1": "520 numbers, max 2906; hyphenated = 1"},
           "K": inv["K"], "units": inv["units"],
           "thresholds": {t: {"rz_T_up95": nulls[t]["rz"]["T_up95"], "rz_T_point": nulls[t]["rz"]["T_point"],
                              "null_candidates": nulls[t]["n_candidates"], "null_units": nulls[t]["n_units"],
                              "null_max": nulls[t]["rz"]["max"], "gpd": nulls[t]["rz"]} for t in TARGETS},
           "null": {"share": NULL_SHARE, "pool": nulls["B3"]["pool"], "dropped_from_pool": sorted(DROP_POOL),
                    "method": "newspapers_scan.synth_cipher (the target's length and number distribution, English "
                              "plaintext, Beale-style slips, keyed on a pool book) scanned over a random 20% of the "
                              "(item, convention, unit) triples; GPD above q99, bootstrap upper 95%, alpha = 0.01 over K"},
           "rates_from_first_pass": {"per_item": fz1["ocr"]["per_item"], "pooled_by_group": fz1["ocr"]["pooled_by_group"],
                                     "event_mix": "newspapers.EVENT_MIX (split 0.50, merge 0.21, drop 0.15, insert 0.14): "
                                                  "the first pass measured the total event rate, not the mix"},
           "power": power_tables(),
           "found_rule": "a candidate whose decode matches at least 25% of the planted plaintext (newspapers.KEY_ACC) has "
                         "rz >= the target's threshold, in the unit that holds the key",
           "band_rule": "Per group and cipher (acceptance rule C with M8.8's rule): closed needs pooled control power >= "
                        "0.80 and the group's measured event rate <= 1.25%; power >= 0.80 with a higher rate, or power "
                        "0.50-0.80: evidence against; below 0.50: too weak to decide; a group whose rate is unmeasured "
                        "(the Southern Historical Society Papers) is too weak to decide whatever its power at the assumed "
                        "rate. Power per item is the natural control where the item has at least 3 natural trials, else "
                        "the synthetic one. A unit candidate with rz at or above the threshold is recorded with its "
                        "decode and checked on held-out halves (A2); it is not called a find here.",
           "seen_before_design": "The first pass's real maxima on these texts were seen before this design: best "
                                 "exact-count z 6.09 (letters, B3) and 6.05 (words, B3) against 7.863, nothing near a "
                                 "threshold. The statistic, the unit, the null method and the threshold rule are M8.8's, "
                                 "chosen for the matcher's measured power on OCR text there (B3 power 0.85 at 2% OCR events "
                                 "per word), not from those values.",
           "module_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    jdump(out, FROZEN, indent=1)
    write_report()
    log(f"frozen at {out['frozen_at']}: " + json.dumps({t: round(v["rz_T_up95"], 3) for t, v in out["thresholds"].items()}))
    print(json.dumps({g: {t: (v["found"], v["trials"], v["power"], v["band_if_no_hit"]) for t, v in d["targets"].items()}
                      for g, d in out["power"]["per_group"].items()}, indent=1))


def cmd_mark(args):
    h = subprocess.run(["git", "log", "-1", "--format=%H %cI", "--grep", "M8.36b: threshold and control power frozen"],
                       cwd=ROOT, capture_output=True, text=True).stdout.strip()
    if not h:
        raise SystemExit("no freeze commit found")
    FREEZE_MARK.write_text(h + "\n")
    print(h)


# =========================================================================== the real pass
def cmd_scan(args):
    """A real target over every unit of every item (resumable per item; --part i/n). Keeps each unit's
    top 3 candidates and every candidate with rz >= 4."""
    from beale import newspapers as NP
    if not FROZEN.exists() or not FREEZE_MARK.exists():
        raise SystemExit("freeze first (frozen.json and the freeze commit mark must exist)")
    fz = json.loads(FROZEN.read_text())
    T = targets()
    part, nparts = (int(x) for x in args.part.split("/"))
    for t in args.targets.split(","):
        thr = fz["thresholds"][t]["rz_T_up95"]
        cp = NP.OCRCipher(T[t])
        for conv in CONVS[t]:
            outp = DER / "scan" / f"{t}.{conv}.part{part}.jsonl"
            outp.parent.mkdir(parents=True, exist_ok=True)
            done = {r["id"] for r in jl(outp)}
            for n_it, it in enumerate(items()):
                if n_it % nparts != part or it["id"] in done:
                    continue
                if STOP.exists():
                    log("scan: STOP")
                    return
                t0 = time.time()
                W = stream(it, conv)
                rec = {"id": it["id"], "ident": it["ident"], "group": it["group"], "target": t, "conv": conv, "units": []}
                for k, (a, n) in enumerate(units(len(W), cp.maxc)):
                    U = unit_slice(W, a, n, cp.maxc)
                    r = NP.issue_scan(U, cp)
                    order = np.argsort(r["rz"])[::-1]
                    keep = [int(j) for j in order[:3]] + [int(j) for j in order[3:] if r["rz"][j] >= 4.0]
                    cands = []
                    for j in keep:
                        dec = NP.decode_profile(U, cp, int(r["starts"][j]), r["profs"][j])
                        cands.append({"rz": round(float(r["rz"][j]), 3), "z_ref": round(float(r["z_ref"][j]), 3),
                                      "z_const": round(float(r["z_const"][j]), 3), "start": a + int(r["implied"][j]) + 1,
                                      "window_start": a + int(r["starts"][j]) + 1, "slips": float(r["out"][j, 1]),
                                      "decode": "".join(chr(97 + x) if x >= 0 else "?" for x in dec)})
                    rec["units"].append({"unit": k, "first_start": a + 1, "n_starts": n, "n_cand": int(len(r["rz"])),
                                         "rz_max": cands[0]["rz"], "hit": bool(cands[0]["rz"] >= thr), "top": cands})
                rec["rz_max"] = max(u["rz_max"] for u in rec["units"])
                rec["secs"] = round(time.time() - t0, 1)
                with outp.open("a") as f:
                    f.write(json.dumps(rec) + "\n")
                log(f"scan {t} {conv} {it['id']} units={len(rec['units'])} rz_max={rec['rz_max']} {rec['secs']}s")


def scan_rows():
    rows = []
    for p in sorted((DER / "scan").glob("*.jsonl")) if (DER / "scan").exists() else []:
        rows += jl(p)
    return rows


def real_summary():
    fz = json.loads(FROZEN.read_text())
    rows = scan_rows()
    out = {"done": {}, "best": {}, "hits": [], "n_units": {}, "group_max": {}}
    for t in TARGETS:
        thr = fz["thresholds"][t]["rz_T_up95"]
        for conv in CONVS[t]:
            rs = [r for r in rows if r["target"] == t and r["conv"] == conv]
            key = f"{t}|{conv}"
            out["done"][key] = len(rs)
            out["n_units"][key] = sum(len(r["units"]) for r in rs)
            best = None
            for r in rs:
                gk = f"{key}|{r['group']}"
                out["group_max"][gk] = max(out["group_max"].get(gk, -9.0), r["rz_max"])
                for u in r["units"]:
                    c = u["top"][0]
                    if best is None or c["rz"] > best["rz"]:
                        best = dict(c, id=r["id"], ident=r["ident"], group=r["group"], unit=u["unit"], conv=conv, target=t)
                    for c2 in u["top"]:
                        if c2["rz"] >= thr:
                            out["hits"].append(dict(c2, id=r["id"], ident=r["ident"], group=r["group"], unit=u["unit"],
                                                    first_start=u["first_start"], n_starts=u["n_starts"], conv=conv,
                                                    target=t, threshold=thr))
            out["best"][key] = best
    return out


def cmd_a2(args):
    """Held-out halves for every unit candidate at or above its threshold: the start and the offset
    profile are refined on one half of the cipher's numbers only; each number of the other half takes
    the offset of the nearest fitted number; its decode must score z >= 3 against its own shuffles."""
    from beale import newspapers as NP
    from beale.scan_triage import zshuf
    T = targets()
    its = {it["id"]: it for it in items()}
    rng = np.random.default_rng(2)
    res = []
    for h in real_summary()["hits"]:
        c = T[h["target"]]
        W = stream(its[h["id"]], h["conv"])
        U = unit_slice(W, h["first_start"] - 1, h["n_starts"], int(c.max()))
        s = h["window_start"] - h["first_start"]
        half, zs = len(c) // 2, []
        for fit, test in ((c[:half], c[half:]), (c[half:], c[:half])):
            cpf = NP.OCRCipher(fit)
            out, profs = NP.ocr_refine_batch(U, cpf, [s])
            near = np.abs(test[:, None] - cpf.unum[None, :]).argmin(1)
            idx = s + test - 1 + profs[0][near]
            idx = idx[(idx >= 0) & (idx < len(U))]
            zs.append(round(float(zshuf(U[idx], rng)), 2))
        res.append(dict(h, a2_z=zs, a2_pass=all(z >= 3.0 for z in zs)))
        log(f"a2 {h['id']} {h['target']} {h['conv']} rz {h['rz']}: held-out z {zs}")
    jdump(res, DER / "a2.json", indent=1)


# =========================================================================== report
def _pw(v):
    return "-" if not v else f"{v['found']}/{v['trials']} = {v['power']:.2f} ({v['ci95'][0]:.2f}-{v['ci95'][1]:.2f})"


def write_report():
    fz = json.loads(FROZEN.read_text())
    inv = inventory()
    commit = FREEZE_MARK.read_text().split() if FREEZE_MARK.exists() else None
    summ = real_summary() if (DER / "scan").exists() else None
    n_need = {f"{t}|{c}": len(inv["items"]) for t in TARGETS for c in CONVS[t]}
    scanned = bool(summ) and all(summ["done"].get(k, 0) >= n for k, n in n_need.items())
    a2 = json.loads((DER / "a2.json").read_text()) if (DER / "a2.json").exists() else []
    th, pw = fz["thresholds"], fz["power"]
    L = []
    if scanned:
        L.append(f"Status: done ({time.strftime('%Y-%m-%d %H:%M')}). The 76 texts scanned with the OCR-tolerant matcher for "
                 f"B3, B1 part 2 and B1; " + ("no unit candidate at or above a frozen threshold." if not summ["hits"] else
                                              f"{len(summ['hits'])} unit candidate(s) at or above a frozen threshold, recorded "
                                              f"below with the held-out-halves check; none is called a find here.")
                 + f" Thresholds frozen in commit {commit[0][:7]} ({commit[1]}).")
    else:
        L.append(f"Status: pre-registered ({time.strftime('%Y-%m-%d %H:%M')}); thresholds and control power frozen "
                 f"{fz['frozen_at']}; the real pass has not been run"
                 + (f" in full ({summ['done']})." if summ and any(summ["done"].values()) else "."))
    L += ["", "# M8.36b (H252): the targeted period works, second pass with the OCR-tolerant matcher", ""]
    if scanned:
        L += ["## Bottom line", ""]
        if not summ["hits"]:
            b3 = max((summ["best"][k] for k in summ["best"] if k.startswith("B3")), key=lambda c: c["rz"])
            L.append(f"- **No find.** No unit candidate reaches its threshold for any cipher. The highest B3 value is rz "
                     f"{b3['rz']} ({b3['id']}, {b3['conv']}) against {th['B3']['rz_T_up95']:.2f}.")
        else:
            L.append(f"- **{len(summ['hits'])} candidate(s) at or above a threshold**, listed under Result with decodes and the "
                     f"held-out-halves check. None is a find under the acceptance rule as it stands here.")
        for t in TARGETS:
            a = pw["per_group"]["all"]["targets"].get(t)
            bands = {g: pw["per_group"][g]["targets"].get(t, {}).get("band_if_no_hit", "-") for g in GROUPS}
            L.append(f"- **{TNAME[t]}:** control power {_pw(a)} over all items; bands: "
                     + "; ".join(f"{GNAME[g]} {b}" for g, b in bands.items()) + ".")
        L.append("")
    L += ["## Question", "",
          "The first pass (`results/period_targets.md`) found nothing in these 76 uncorrected OCR texts and could decide "
          "nothing: with OCR noise at about 2 offset events per 100 words, an exact-count scan finds a slipped key 9% of "
          "the time for B3 and never for B1. Does M8.8's OCR-tolerant matcher, built for exactly this noise, find a key "
          "for B3, B1 part 2 or B1 in the same texts, and how much can it see?", "",
          "## Design", "",
          "- **Statistic and method**: as `beale/newspapers_scan.py` and `beale/newspapers.py`, imported unchanged. In "
          "every window of 60 starts the best exact-count start is refined (`ocr_refine_batch`: offsets that follow word "
          "splits, merges, drops and insertions, and Beale's marker slips); `rz` is the refined z standardized by the "
          "median and MAD of the candidates of its scan unit.",
          f"- **Scan unit**: {UNIT:,} consecutive starts of one text (M8.8's calibration unit, about one newspaper "
          f"issue), with the words its last key span and the refinement need; a last piece under {UNIT_MIN:,} starts "
          "joins the unit before it.",
          "- **Text**: the first pass's cleaned streams (Google's preface and page stamps removed, line-end hyphens "
          "joined). B3 is scanned with a hyphenated word counted as one word and as two; B1 part 2 and B1 as one.",
          "- **Targets**: B3; B1 part 2 = `B1[206:]`; B1 whole. `B1[207:]` is B1 part 2 less its first number and is "
          "not scanned separately. The key length plays no part (the matcher uses the cipher's own largest number: 975, "
          "2,906, 2,906).", ""]
    L += [f"## Pre-registration (frozen {fz['frozen_at']}, before any real cipher was scored with this matcher)", "",
          "Frozen file: `data/derived/period_targets_ocr/frozen.json` (untracked folder; its content is in "
          "`results/period_targets_ocr.json` under `frozen`).", "",
          "**Seen before this design.** " + fz["seen_before_design"], "",
          f"**Null.** {fz['null']['method']}. The pool is the local period corpus plus 40 books of one local Gutenberg "
          f"shard ({len(fz['null']['pool'])} books, listed in the JSON), less the King James Bible, which the prayer books "
          "and *Niles'* reprint.", "",
          "| Cipher | Conventions | Units in the scan | K (windows) | Null units (20%) | Null candidates | Null maximum rz | "
          "GPD point | **Threshold (upper 95%)** |", "|---|---|---|---|---|---|---|---|---|"]
    for t in TARGETS:
        v = th[t]
        L.append(f"| {TNAME[t]} | {', '.join(CONVS[t])} | {fz['units'][t]:,} | {fz['K'][t]:,} | {v['null_units']} | "
                 f"{v['null_candidates']:,} | {v['null_max']:.2f} | {v['rz_T_point']:.2f} | **{v['rz_T_up95']:.2f}** |")
    L += ["", "M8.8's B3 threshold on the newspapers was rz >= 6.24 to 7.45 depending on K; these are this corpus's own.", "",
          "**Controls** (Beale-style slips, 5 in 81 ten-word intervals; homophones weighted like the target's numbers; "
          f"English plaintext; {N_SYN} synthetic and {N_NAT} natural trials per item and target; hyphenated = 1). Natural: "
          "the key is numbered on the clean copy the first pass aligned (another edition for most items, a second scan "
          "for four Hening volumes) and searched in the OCR unit that holds its first word. Synthetic: a clean book slice "
          "is numbered, re-noised at the item's first-pass rates (`ocr_noise`, M8.8's event mix) and spliced into one of "
          "the item's units, as M8.8's controls. Found: " + fz["found_rule"] + ".", "",
          "| Group | Measured event rate | Cipher | Found / trials = power (95% interval) | Items with a natural control | "
          "Band if nothing crosses |", "|---|---|---|---|---|---|"]
    for g in GROUPS + ("all",):
        d = pw["per_group"][g]
        rate = f"{100 * d['rate']['r']:.2f}%" if d.get("rate") and g != "all" else ("unmeasured" if g != "all" else "mixed")
        for t in TARGETS:
            v = d["targets"].get(t)
            if v:
                L.append(f"| {GNAME[g]} | {rate} | {TNAME[t]} | {_pw(v)} | {v['items_natural']} of {d['items']} | "
                         f"{v['band_if_no_hit']} |")
    L += ["", "By arm, all items pooled (in brackets: trials in which some candidate recovered the key, whatever its rz):", "",
          "| Arm | B3 | B1 part 2 | B1 (whole) |", "|---|---|---|---|"]
    for arm in ("natural", "synthetic"):
        a = pw["by_arm"].get("all", {}).get(arm, {})
        L.append(f"| {arm} | " + " | ".join((_pw(a.get(t)) + f" [{a[t]['key_recovered']}]") if a.get(t) else "-" for t in TARGETS) + " |")
    L += ["", "The first pass's exact-count scan, same texts and slip rate: B3 0.09, B1 0.00, B1 part 2 0.00.", "",
          "**Band rule.** " + fz["band_rule"], ""]
    if scanned:
        L += ["## Result", "",
              "| Cipher | Convention | Units scanned | Highest rz | Threshold | Item, unit |", "|---|---|---|---|---|---|"]
        for t in TARGETS:
            for conv in CONVS[t]:
                b = summ["best"][f"{t}|{conv}"]
                L.append(f"| {TNAME[t]} | {conv} | {summ['n_units'][f'{t}|{conv}']:,} | {b['rz']} | {th[t]['rz_T_up95']:.2f} | "
                         f"{b['id']} `{b['ident']}` ({b['group']}), unit {b['unit']} |")
        L += ["", "### Candidates at or above a threshold", ""]
        if not summ["hits"]:
            L += ["None.", ""]
        else:
            ab = {(x["id"], x["target"], x["conv"], x["window_start"]): x for x in a2}
            for h in summ["hits"]:
                x = ab.get((h["id"], h["target"], h["conv"], h["window_start"]))
                L.append(f"- {h['id']} `{h['ident']}` ({h['group']}), {TNAME[h['target']]}, {h['conv']}, unit {h['unit']}: rz "
                         f"{h['rz']} against {h['threshold']:.2f} (z_ref {h['z_ref']}, z_const {h['z_const']}, slips "
                         f"{h['slips']}), start word {h['start']}; decode `{h['decode'][:90]}`; held-out halves (A2): "
                         + (f"{x['a2_z']} -> {'pass' if x['a2_pass'] else 'fail'}" if x else "not run"))
            L.append("")
        L += ["### Best candidate per cipher", ""]
        for t in TARGETS:
            b = max((summ["best"][f"{t}|{c}"] for c in CONVS[t]), key=lambda c: c["rz"])
            L.append(f"- {TNAME[t]}: rz {b['rz']} (z_ref {b['z_ref']}, {b['slips']:.0f} slips) at word {b['start']} of "
                     f"{b['id']} `{b['ident']}`, {b['conv']}; decode `{b['decode'][:80]}`.")
        L += ["", "### Highest rz per group", "", "| Group | " + " | ".join(f"{TNAME[t]} {c}" for t in TARGETS for c in CONVS[t]) + " |",
              "|---|" + "---|" * sum(len(CONVS[t]) for t in TARGETS)]
        for g in GROUPS:
            L.append(f"| {GNAME[g]} | " + " | ".join(str(summ["group_max"].get(f"{t}|{c}|{g}", "-")) for t in TARGETS for c in CONVS[t]) + " |")
        L += ["", "## Bands", "", "| Group | B3 | B1 part 2 | B1 (whole) |", "|---|---|---|---|"]
        for g in GROUPS:
            tg = pw["per_group"][g]["targets"]
            L.append(f"| {GNAME[g]} | " + " | ".join(f"{tg[t]['band_if_no_hit']} ({tg[t]['power']:.2f})" if t in tg else "-"
                                                    for t in TARGETS) + " |")
        L += ["", "The bands are the frozen ones; they apply to a cipher and group in which no candidate survives the "
              "acceptance rule.", ""]
    dev = DER / "deviations.md"
    L += ["## Deviations", "", dev.read_text().strip() if dev.exists() else "None.", "",
          "## Coverage and limits", "",
          "- The 76 texts of the first pass (17.8M words), every start, one or two hyphen conventions as stated. The unit "
          "rules of the first pass (lines, sections) are not part of this pass.",
          "- The synthetic control's noise model is M8.8's; the first pass measured the total event rate per item (often "
          "against another edition, so it includes edition differences and running heads), not the mix of event kinds.",
          "- The natural control uses the first pass's alignments under hyphenated = 1; B3's second convention has no "
          "control of its own.",
          "- 35 of the 76 items take a pooled rate; the Southern Historical Society Papers have no measured rate at all.", "",
          "## Files", "",
          "- Code: `beale/m836b_ocr_tolerant.py` (`inventory`, `null`, `controls`, `freeze`, `mark`, `scan`, `a2`, "
          "`report`); runner `beale/m836b_run.sh`.",
          "- `results/period_targets_ocr.json`; `data/derived/period_targets_ocr/` (untracked): `inventory.json`, "
          "`null_<target>.{json,npz}`, `controls.part*.jsonl`, `frozen.json`, `scan/`, `run.log`.", ""]
    RES_MD.write_text("\n".join(L), encoding="utf-8")
    jdump({"status": L[0], "frozen": fz, "freeze_commit": commit, "real": summ, "a2": a2}, RES_JSON, indent=1)


def cmd_report(args):
    write_report()
    print(RES_MD.read_text()[:1500])


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in ("inventory", "null", "controls", "freeze", "mark", "scan", "a2", "report"):
        p = sp.add_parser(name)
        if name in ("null", "controls", "scan"):
            p.add_argument("--targets", default=",".join(TARGETS))
        if name in ("controls", "scan"):
            p.add_argument("--part", default="0/1")
        if name == "controls":
            p.add_argument("--reverse", action="store_true")
        if name == "freeze":
            p.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)
    DER.mkdir(parents=True, exist_ok=True)
    return globals()["cmd_" + args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
