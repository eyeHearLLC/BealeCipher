"""M8.66 (ledger H284): close the smaller measurement gaps.

Gap A  the 13 number rules M8.51 did not rerun (firstlast, stream2o0, stream2o1, stream3o0, stream3o1,
       div2..div9) rerun at M8.51's design (200 shuffles, 20 controls, 3 ciphers), so the null family
       is all 50 rules and the threshold needs no union-bound term for rules not rerun.
Gap B  H156, H160, H162, H165 (German B3, Spanish/German/Dutch joint B1 part 2 + B3) with 100 genuine
       simulations and 100 shuffles of the real cipher (20 each were stored), at alpha = 0.01.
Gap C  OCR rates (see the `ocr_*` stages added below).

Every stage is resumable. Stages that must be committed before the next one starts are marked FREEZE.

    .venv/bin/python -I beale/m866_gaps.py nm_null   [worker-tag]      # gap A stage 1 (nulls only)
    .venv/bin/python -I beale/m866_gaps.py nm_freeze                  # FREEZE: thresholds from the 50-rule null
    .venv/bin/python -I beale/m866_gaps.py nm_ctrl   [worker-tag]      # gap A stage 2 (controls)
    .venv/bin/python -I beale/m866_gaps.py nm_aggregate
    .venv/bin/python -I beale/m866_gaps.py ol_null   [worker-tag]      # gap B stage 1 (shuffled solves)
    .venv/bin/python -I beale/m866_gaps.py ol_freeze                  # FREEZE
    .venv/bin/python -I beale/m866_gaps.py ol_gen    [worker-tag]      # gap B stage 2 (genuine solves)
    .venv/bin/python -I beale/m866_gaps.py ol_aggregate

Use NUMBA_NUM_THREADS=2. `touch data/derived/gaps/STOP` stops every worker after its current unit.
Only this workstream's files are written; shared modules are imported, never edited.
"""
import json
import math
import os
import sys
import time
import zlib
from pathlib import Path
from statistics import NormalDist

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
DER = ROOT / "data/derived/gaps"
DESIGN = DER / "frozen_design.json"
FROZEN_NM = DER / "frozen_nm_thresholds.json"
FROZEN_OL = DER / "frozen_ol_thresholds.json"
RES_JSON = ROOT / "results/gaps.json"
STOP = DER / "STOP"
RB = ROOT / "data/derived/reband_alpha01"
N01 = NormalDist()
ALPHA = 0.01

CTRL3 = ["B3", "B1", "B1p2"]
RULES13 = ["firstlast", "stream2o0", "stream2o1", "stream3o0", "stream3o1"] + ["div%d" % k for k in range(2, 10)]
NM_SEED, NM_N_SHUF, NM_N_CTRL = 12345, 200, 20          # M8.51's design, unchanged

OL_ROWS = {  # ledger id -> (language, target, label)
    "H156": ("de", "B3", "German, B3"),
    "H160": ("es", "B1p2_B3", "Spanish, B1 part 2 + B3"),
    "H162": ("de", "B1p2_B3", "German, B1 part 2 + B3"),
    "H165": ("nl", "B1p2_B3", "Dutch, B1 part 2 + B3"),
}
OL_N_SIM, OL_N_SHUF = 100, 100       # totals; 20 of each are the stored ones


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S %Z")


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def need(path, what):
    if not path.exists():
        sys.exit(f"{path.name} missing: {what} must be committed before this stage")
    return json.loads(path.read_text())


# ================================================================================ gap A: number rules
def _m851():
    import beale.m851_reband as M
    return M


def _nm():
    os.environ.pop("NM_OUTDIR", None)
    from beale import number_maps as nm
    return nm


def cell_ctx(nm, ciphers, rn, tg):
    rule = nm.RULE[rn]
    c = ciphers[tg]
    ti = nm.TARGETS.index(tg)
    ctx = nm.make_ctx(rule, c)
    mode = ctx["mode"]
    homo = nm.HOMO_SMALL if ctx["k"] <= nm.HOMO_SMALL_MAXK else nm.HOMO
    crc = zlib.crc32(rn.encode())
    base = (crc % 10_000) * 1000 + ti
    return rule, c, ti, ctx, mode, homo, crc, base


def nm_cells(solvetimes):
    cells = [(r, t) for r in RULES13 for t in CTRL3]
    cells.sort(key=lambda rt: -solvetimes[f"{rt[0]}__{rt[1]}"][2])
    return cells


def _claim(d, name, tag):
    d.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(d / f"{name}.lock", os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, tag.encode())
        os.close(fd)
        return True
    except FileExistsError:
        return False


def _atomic(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj))
    tmp.replace(path)


def cmd_nm_stage(stage, tag):
    """stage 'null' or 'ctrl'. Cells are claimed with lock files; at a restart run `clear-locks` first."""
    nm = _nm()
    des = need(DESIGN, "frozen_design.json")
    if stage == "ctrl":
        need(FROZEN_NM, "frozen_nm_thresholds.json")
    ciphers = nm.load_targets()
    st = json.loads((RB / "solvetimes_input.json").read_text())
    cells = nm_cells(st)
    outd = DER / ("nm_null" if stage == "null" else "nm_ctrl")
    outd.mkdir(parents=True, exist_ok=True)
    for rn, tg in cells:
        name = f"{rn}__{tg}"
        if (outd / f"{name}.json").exists():
            continue
        if STOP.exists():
            log("STOP seen")
            return
        if not _claim(outd, name, tag):
            continue
        t0 = time.time()
        rule, c, ti, ctx, mode, homo, crc, base = cell_ctx(nm, ciphers, rn, tg)
        stored = json.loads((nm.OUTDIR / f"{name}.json").read_text())
        if stage == "null":
            nulls = list(stored["null"])
            assert len(nulls) == 24
            for j in range(24, NM_N_SHUF):
                cs = list(np.random.default_rng([NM_SEED, 7, ti, j]).permutation(c))
                nulls.append(nm.score_rule(rule, cs, mode, seed=base + 17 * (j + 1), homo=homo)["score"])
            res = {"rule": rn, "target": tg, "k": ctx["k"], "L": ctx["L"], "real_score": stored["real"]["score"],
                   "null": nulls, "seconds": round(time.time() - t0, 1)}
        else:
            ctrls = [{"score": x["score"], "acc": x["acc"], "null": x["null"], "new": False} for x in stored["controls"]]
            rng = np.random.default_rng([NM_SEED, 851, ti, crc])
            for i in range(len(ctrls), NM_N_CTRL):
                nums, rep = nm.control_cipher(rule, tg, ctx, rng)
                r = nm.score_rule(rule, nums, mode, seed=base + 1000 + i, homo=homo)
                acc = float(np.mean(np.array([ord(ch) - 97 for ch in r["text"]]) == rep)) if r["text"] else float("nan")
                cn = []
                for j in range(2):
                    ns = list(rng.permutation(nums))
                    cn.append(nm.score_rule(rule, ns, mode, seed=base + 5000 + 10 * i + j, homo=homo)["score"])
                ctrls.append({"score": r["score"], "acc": acc, "null": cn, "new": True})
            res = {"rule": rn, "target": tg, "controls": ctrls, "seconds": round(time.time() - t0, 1)}
        _atomic(outd / f"{name}.json", res)
        (outd / f"{name}.lock").unlink(missing_ok=True)
        done = len(list(outd.glob("*.json")))
        log(f"nm_{stage} {name} {res['seconds']}s  ({done}/39 cells)")
        (DER / f"nm_{stage}_progress.json").write_text(json.dumps({"cells_done": done, "of": 39, "updated": now()}))
    log(f"nm_{stage}: no unclaimed cell left for worker {tag}")


def cmd_clear_locks():
    for d in (DER / "nm_null", DER / "nm_ctrl", DER / "ol_null", DER / "ol_gen"):
        for f in d.glob("*.lock") if d.exists() else []:
            if not (d / (f.stem + ".json")).exists():
                f.unlink()
    log("locks cleared")


def _null_family(rn_all, null_by_rule):
    """null_by_rule: rule -> 200 shuffle scores. Returns (N, R) leave-one-out z and the maxima."""
    M = _m851()
    zn = M._z_loo_matrix([null_by_rule[r] for r in rn_all])
    return zn, zn.max(1)


def load_all_nulls(tg):
    nm = _nm()
    names = [r["name"] for r in json.loads((ROOT / "results/number_maps.json").read_text())["rules"]]
    out, real = {}, {}
    for rn in names:
        p = DER / "nm_null" / f"{rn}__{tg}.json"
        if not p.exists():
            p = RB / "nm" / f"{rn}__{tg}.json"
        if p.exists():
            d = json.loads(p.read_text())
            out[rn], real[rn] = d["null"], d["real_score"]
    return names, out, real


def t99_full(M, N=NM_N_SHUF, R=0):
    for t in np.arange(2.5, 9.0, 0.005):
        if (1 + int((M >= t).sum())) / (N + 1) + R * (1 - N01.cdf(t)) <= ALPHA:
            return float(t)


def cmd_nm_freeze():
    need(DESIGN, "frozen_design.json")
    if FROZEN_NM.exists():
        sys.exit("frozen_nm_thresholds.json exists; refusing to overwrite")
    out = {"frozen_at": now(), "rule": "T99 = smallest t on a 0.005 grid with (1 + #{shuffle maxima >= t})/201 <= 0.01, "
                                       "maxima over all 50 rules (R = 0, no union-bound term); computed from the 200 shuffles "
                                       "of every rule; controls were NOT yet read (stage 2 not started)",
           "thresholds": {}}
    for tg in CTRL3:
        names, nulls, real = load_all_nulls(tg)
        if len(nulls) != 50 or any(len(v) != NM_N_SHUF for v in nulls.values()):
            sys.exit(f"{tg}: null stage incomplete ({len(nulls)} rules)")
        zn, Mx = _null_family(names, nulls)
        t = t99_full(Mx)
        t_q = float(np.quantile(Mx, 0.99))
        zr = {r: float((real[r] - np.mean(nulls[r])) / np.std(nulls[r], ddof=1)) for r in names}
        out["thresholds"][tg] = {"T99_full_R0": t, "T99_quantile": t_q, "T95_quantile": float(np.quantile(Mx, 0.95)),
                                 "top5_null_max": [round(float(x), 3) for x in np.sort(Mx)[::-1][:5]],
                                 "n_rules": len(names), "real_z_max_rule": max(zr, key=zr.get),
                                 "real_z_max": round(max(zr.values()), 3)}
    FROZEN_NM.write_text(json.dumps(out, indent=1))
    log("wrote", FROZEN_NM)
    print(json.dumps(out["thresholds"], indent=1))


def cmd_nm_aggregate():
    M = _m851()
    fr = need(FROZEN_NM, "frozen_nm_thresholds.json")
    merged = DER / "nm_merged"
    merged.mkdir(exist_ok=True)
    for p in (RB / "nm").glob("*.json"):
        (merged / p.name).write_bytes(p.read_bytes())
    nm = _nm()
    for rn in RULES13:
        for tg in CTRL3:
            n = json.loads((DER / "nm_null" / f"{rn}__{tg}.json").read_text())
            c = json.loads((DER / "nm_ctrl" / f"{rn}__{tg}.json").read_text())
            (merged / f"{rn}__{tg}.json").write_text(json.dumps({
                "rule": rn, "target": tg, "real_score": n["real_score"], "null": n["null"], "controls": c["controls"]}))
    M.NMDIR = merged
    agg = M.nm_aggregate({})
    # checks
    chk = {}
    for tg in CTRL3:
        t = agg["targets"][tg]
        chk[tg] = {"T99_full_recomputed": t["T99_full"], "T99_frozen": fr["thresholds"][tg]["T99_full_R0"],
                   "match": abs(t["T99_full"] - fr["thresholds"][tg]["T99_full_R0"]) < 1e-9,
                   "n_rules_rerun": t["n_rules_rerun"]}
    agg["freeze_check"] = chk
    # compare with M8.51
    old = json.loads((ROOT / "results/reband_alpha01.json").read_text())["number_maps"]
    cmp = {}
    for hid, row in agg["rows"].items():
        o = old["rows"][hid]
        cmp[hid] = {"old_band": o["new_band_weakest_cell"], "old_weakest": o["weakest_cell"],
                    "new_band": row["new_band_weakest_cell"], "new_weakest": row["weakest_cell"],
                    "old_cells_supported": o["cells_with_interval_supporting_band"],
                    "new_cells_supported": row["cells_with_interval_supporting_band"], "n_cells": row["n_cells"],
                    "band_changed": o["new_band_weakest_cell"] != row["new_band_weakest_cell"]}
    agg["compare_with_m851"] = cmp
    old_t = {tg: old["targets"][tg]["T99_full"] for tg in CTRL3}
    agg["old_T99_full"] = old_t
    (DER / "nm_aggregate.json").write_text(json.dumps(agg, indent=1))
    log("wrote nm_aggregate.json")
    for hid, c in cmp.items():
        print(hid, c["old_band"], "->", c["new_band"], "| weakest", c["new_weakest"].get("rule"), c["new_weakest"].get("cipher"),
              c["new_weakest"].get("k"), "/", c["new_weakest"].get("n"), "| supported", c["old_cells_supported"], "->",
              c["new_cells_supported"], "/", c["n_cells"])


# ================================================================================ gap B: other languages
def ol_setup(tag_row):
    from beale import other_languages as OL
    lg, tn, _ = OL_ROWS[tag_row]
    stored = json.loads((OL.OUT / f"homophonic_{lg}.json").read_text())[tn]
    L = OL.lang(lg)
    INIT = OL._key_init()
    T = OL.targets()
    T["B1p2_B3"] = list(T["B1_part2"]) + list(T["B3"])
    return OL, lg, tn, stored, L, INIT, T[tn]


def ol_plan(OL, lg, tn, stored, L, INIT, real):
    """Deterministic new simulations (index 20..99): ciphertext, truth, and the permutation used for its shuffle,
    plus 80 permutations of the real cipher. Same on every call."""
    n = len(real)
    keylen = stored["key_length_for_matching_k"]
    rng = np.random.default_rng([ord(ch) for ch in lg + tn] + [866, 1])
    sims = []
    for i in range(20, OL_N_SIM):
        c, pt = OL.genuine(rng, n, keylen, L.test, INIT)
        sims.append((i, c, pt, list(rng.permutation(c))))
    rr = np.random.default_rng([ord(ch) for ch in lg + tn] + [866, 2])
    rsh = [list(rr.permutation(real)) for _ in range(20, OL_N_SHUF)]
    return sims, rsh


def cmd_ol_stage(stage, tag):
    des = need(DESIGN, "frozen_design.json")
    if stage == "gen":
        need(FROZEN_OL, "frozen_ol_thresholds.json")
    d = DER / ("ol_null" if stage == "null" else "ol_gen")
    d.mkdir(parents=True, exist_ok=True)
    for hid in OL_ROWS:
        OL, lg, tn, stored, L, INIT, real = ol_setup(hid)
        sims, rsh = ol_plan(OL, lg, tn, stored, L, INIT, real)
        units = [("sim", i) for i, *_ in sims] + ([("rsh", j) for j in range(20, OL_N_SHUF)] if stage == "null" else [])
        for kind, i in units:
            name = f"{hid}__{kind}{i:03d}"
            if (d / f"{name}.json").exists():
                continue
            if STOP.exists():
                log("STOP seen")
                return
            if not _claim(d, name, tag):
                continue
            t0 = time.time()
            if kind == "sim":
                _, c, pt, perm = sims[i - 20]
                if stage == "null":
                    sh = OL.solve(perm, L, seed=2000 + i, **OL.SOLVE)
                    res = {"shuffled_score": sh["score"]}
                else:
                    g = OL.solve(c, L, seed=1000 + i, **OL.SOLVE)
                    res = {"k": len(set(c)), "acc": float((g["dec"] == pt).mean()), "score": g["score"]}
            else:
                g = OL.solve(rsh[i - 20], L, seed=3000 + i, **OL.SOLVE)
                res = {"score": g["score"]}
            res["seconds"] = round(time.time() - t0, 1)
            _atomic(d / f"{name}.json", res)
            (d / f"{name}.lock").unlink(missing_ok=True)
        log(f"ol_{stage} {hid} units finished or claimed")
    log(f"ol_{stage}: done for worker {tag}")


def ol_collect(hid, with_gen):
    """All 100 sims / 100 real shuffles for a row: stored 20 + new 80."""
    from beale import other_languages as OL
    lg, tn, _ = OL_ROWS[hid]
    stored = json.loads((OL.OUT / f"homophonic_{lg}.json").read_text())[tn]
    shs = [s["shuffled_score"] for s in stored["sims"]]
    rsh = list(stored["real_shuffled_scores"])
    gen = [s["score"] for s in stored["sims"]]
    acc = [s["acc"] for s in stored["sims"]]
    for i in range(20, OL_N_SIM):
        shs.append(json.loads((DER / "ol_null" / f"{hid}__sim{i:03d}.json").read_text())["shuffled_score"])
        if with_gen:
            g = json.loads((DER / "ol_gen" / f"{hid}__sim{i:03d}.json").read_text())
            gen.append(g["score"])
            acc.append(g["acc"])
    for j in range(20, OL_N_SHUF):
        rsh.append(json.loads((DER / "ol_null" / f"{hid}__rsh{j:03d}.json").read_text())["score"])
    return stored, np.array(shs), np.array(rsh), np.array(gen), np.array(acc)


def cmd_ol_freeze():
    need(DESIGN, "frozen_design.json")
    if FROZEN_OL.exists():
        sys.exit("frozen_ol_thresholds.json exists; refusing to overwrite")
    M = _m851()
    z01 = N01.inv_cdf(1 - ALPHA)
    out = {"frozen_at": now(), "z": z01, "rule": "thr = z * sd_d, sd_d = sd0 * sqrt(1 + 1/100), sd0 = sqrt((var(100 real shuffles) + "
                                                 "var(100 paired sim shuffles))/2); genuine solves NOT yet read (stage 2 not started)",
           "rows": {}}
    for hid in OL_ROWS:
        stored, shs, rsh, _, _ = ol_collect(hid, False)
        sd0 = float(np.sqrt((rsh.var(ddof=1) + shs.var(ddof=1)) / 2))
        sd_d = sd0 * math.sqrt(1 + 1 / len(rsh))
        real = stored["real"]["score"]
        out["rows"][hid] = {"sd0": sd0, "sd_d": sd_d, "thr": z01 * sd_d, "n_shuffles_real": len(rsh), "n_shuffles_sims": len(shs),
                            "real_z": float((real - rsh.mean()) / sd_d),
                            "stored_sd_d_20": float(np.sqrt((np.var(stored["real_shuffled_scores"], ddof=1) +
                                                             np.var([s["shuffled_score"] for s in stored["sims"]], ddof=1)) / 2)
                                                    * math.sqrt(1 + 1 / 20))}
    FROZEN_OL.write_text(json.dumps(out, indent=1))
    log("wrote", FROZEN_OL)
    print(json.dumps(out["rows"], indent=1))


def cmd_ol_aggregate():
    M = _m851()
    fr = need(FROZEN_OL, "frozen_ol_thresholds.json")
    z01 = fr["z"]
    z01b = N01.inv_cdf(1 - ALPHA / 6)
    rows = {}
    for hid, (lg, tn, label) in OL_ROWS.items():
        stored, shs, rsh, gen, acc = ol_collect(hid, True)
        lift = gen - shs
        a = M._ol_core(lift, shs, rsh, stored["real"]["score"], z01)
        b = M._ol_core(lift, shs, rsh, stored["real"]["score"], z01b)
        boot = M.ol_boot({"sims": [{"score": g, "shuffled_score": s} for g, s in zip(gen, shs)],
                          "real_shuffled_scores": list(rsh), "real": stored["real"]}, z01)
        rows[hid] = {
            "label": label, "n_sims": len(gen), "n_real_shuffles": len(rsh),
            "threshold_matches_frozen": abs(a["thr"] - fr["rows"][hid]["thr"]) < 1e-12,
            "alpha01_family1": {"z": z01, "power_parametric": round(a["power_parametric"], 4),
                                "boot95": [round(x, 3) for x in boot], "band_parametric": M.band(a["power_parametric"]),
                                "empirical": M.rate_pack(a["k_empirical"], a["n_sims"])},
            "alpha01_bonferroni6": {"z": z01b, "power_parametric": round(b["power_parametric"], 4),
                                    "band_parametric": M.band(b["power_parametric"]),
                                    "empirical": M.rate_pack(b["k_empirical"], b["n_sims"])},
            "first20_only_check": None, "genuine_acc_mean": round(float(acc.mean()), 3),
            "real_z": round(a["real_z"], 3), "real_p_one_sided": round(float(1 - N01.cdf(a["real_z"])), 4),
            "exceeds_threshold": bool(a["real_z"] > z01)}
        a20 = M._ol_core(lift[:20], shs[:20], rsh[:20], stored["real"]["score"], z01)
        rows[hid]["first20_only_check"] = {"power_parametric": round(a20["power_parametric"], 4), "k": a20["k_empirical"]}
    (DER / "ol_aggregate.json").write_text(json.dumps(rows, indent=1))
    log("wrote ol_aggregate.json")
    for h, r in rows.items():
        e = r["alpha01_family1"]
        print(h, "parametric", e["power_parametric"], e["band_parametric"], "empirical", e["empirical"]["k"], "/", e["empirical"]["n"],
              e["empirical"]["wilson95"], "| bonf", r["alpha01_bonferroni6"]["power_parametric"], r["alpha01_bonferroni6"]["band_parametric"],
              "| first20", r["first20_only_check"])


# ================================================================================ gap C: OCR rates
# Which clean copies are already held? Besides the references M8.37 and M8.44 tried (Declaration, Constitution,
# inaugurals, messages, Avalon, three Gutenberg books, Hening 1-4 hand-keyed), the project holds the whole 2026
# Project Gutenberg snapshot (data/raw/hf_pgen, 50,000 books). Stage ocr_scan sweeps it with a sampled 8-gram index of
# every text whose OCR rate is unmeasured; stage ocr_align aligns the best candidates with the M8.37 aligner.
from numba import njit  # noqa: E402

OCR_K, OCR_MOD = 8, 16
OCR_MIN_HITS = 40            # sampled 8-gram hits (about 640 shared words) before an alignment is tried
OCR_TOP_PER_OWNER = 4        # alignment candidates per target text


@njit(cache=True)
def _word_hashes(b):
    out = np.empty(len(b) // 2 + 1, np.int64)
    n = 0
    h = np.int64(0)
    inw = False
    for i in range(len(b)):
        x = np.int64(b[i])
        if 65 <= x <= 90:
            x += 32
        if 97 <= x <= 122:
            if inw:
                h = (h ^ x) * np.int64(1099511628211)
            else:
                h = (np.int64(1469598103934665603) ^ x) * np.int64(1099511628211)
                inw = True
        else:
            if inw:
                out[n] = h
                n += 1
                inw = False
    if inw:
        out[n] = h
        n += 1
    return out[:n]


@njit(cache=True)
def _sampled_kgrams(w, k, mod):
    n = len(w) - k + 1
    out = np.empty(max(n, 0), np.int64)
    m = 0
    P = np.int64(-7046029254386353131)
    for i in range(n):
        g = np.int64(0)
        for j in range(k):
            g = g * P + w[i + j]
        g = g ^ (g >> 31)
        if (g & (mod - 1)) == 0:
            out[m] = g
            m += 1
    return out[:m]


@njit(cache=True)
def _count_hits(g, idx_h, idx_o, counts, cap):
    for x in g:
        a = np.searchsorted(idx_h, x)
        c = 0
        while a < len(idx_h) and idx_h[a] == x and c < cap:
            counts[idx_o[a]] += 1
            a += 1
            c += 1


def ocr_targets():
    """-> list of dicts {id, group, n_words, text}. Unmeasured texts of the three groups of the gap."""
    from beale import m836_period_targets as M1
    from beale import m837_period_web as W
    from beale import m844_virginia_imprints as V
    out = []
    al = W.align_rows()
    for it in W.items():
        if it["row"] != "W005":
            continue
        r = al.get(it["id"]) or {}
        if r.get("clean") and r["clean"]["words"] >= W.MIN_MEASURED_WORDS:
            continue
        out.append({"id": it["id"], "group": "asp", "text": W.running(it)})
    for x in M1.items():
        if x["group"] == "shsp":
            out.append({"id": x["id"], "group": "shsp",
                        "text": M1.running(M1.clean_raw(x["path"].read_text(encoding="utf-8", errors="replace"))[0])})
    R = V.rates()
    for r in V.items():
        if r["kind"] == "book" and not R["items"][r["id"]]["measured"]:
            out.append({"id": r["id"], "group": "va_" + r["group"], "text": V.text_of(r)})
    return out


def cmd_ocr_scan(tag):
    des = need(DESIGN, "frozen_design.json")
    from beale.hf_scan import Source
    from beale.ngram import strip_gutenberg
    d = DER / "ocr"
    d.mkdir(parents=True, exist_ok=True)
    T = ocr_targets()
    hs, os_ = [], []
    for o, t in enumerate(T):
        g = _sampled_kgrams(_word_hashes(np.frombuffer(t["text"].encode("utf-8", "ignore"), np.uint8)), OCR_K, OCR_MOD)
        g = np.unique(g)
        hs.append(g)
        os_.append(np.full(len(g), o, np.int32))
        t["n_sampled"] = int(len(g))
    H = np.concatenate(hs)
    O = np.concatenate(os_)
    ordr = np.argsort(H, kind="stable")
    H, O = H[ordr], O[ordr]
    (d / "targets.json").write_text(json.dumps([{k: v for k, v in t.items() if k != "text"} | {"n_words": len(t["text"].split())} for t in T]))
    log(f"ocr_scan: {len(T)} target texts, {len(H)} sampled 8-gram entries")
    src = Source("pgen")
    prog = d / "scan_done.txt"
    done = set(prog.read_text().split()) if prog.exists() else set()
    hits_path = d / "scan_hits.jsonl"
    t0 = time.time()
    nb = 0
    with open(hits_path, "a") as fh, open(prog, "a") as fp:
        for f in src.files():
            if f.name in done:
                continue
            if STOP.exists():
                log("STOP seen")
                return
            for pg, raw, text in src.iter_books(f):
                body = strip_gutenberg(text)
                if len(body) < 20000:
                    continue
                g = _sampled_kgrams(_word_hashes(np.frombuffer(body.encode("utf-8", "ignore"), np.uint8)), OCR_K, OCR_MOD)
                counts = np.zeros(len(T), np.int64)
                _count_hits(g, H, O, counts, 30)
                hit = np.nonzero(counts >= 15)[0]
                if len(hit):
                    fh.write(json.dumps({"pg": pg, "raw": str(raw), "file": f.name, "n_sampled": int(len(g)),
                                         "hits": {T[o]["id"]: int(counts[o]) for o in hit}}) + "\n")
                nb += 1
            fp.write(f.name + "\n")
            fp.flush()
            fh.flush()
            log(f"ocr_scan {f.name} done; {nb} books, {time.time() - t0:.0f}s")
    log("ocr_scan finished")


def cmd_ocr_align(tag):
    """Align the best Project Gutenberg candidates to each target text (the M8.37 aligner) and report events per word."""
    des = need(DESIGN, "frozen_design.json")
    from beale import edition_drift as ED
    from beale import m836_period_targets as M1
    from beale import m837_period_web as W
    from beale.hf_scan import Source
    from beale.m6_keysearch import tokenize, word_initials
    from beale.ngram import strip_gutenberg
    d = DER / "ocr"
    rows = [json.loads(ln) for ln in (d / "scan_hits.jsonl").read_text().splitlines() if ln.strip()]
    T = {t["id"]: t for t in ocr_targets()}
    cand = {}
    for r in rows:
        for tid, c in r["hits"].items():
            if c >= OCR_MIN_HITS:
                cand.setdefault(tid, []).append((c, r["pg"], r["raw"], r["file"]))
    for tid in cand:
        cand[tid].sort(key=lambda x: -x[0])
    out_path = d / "align.jsonl"
    done = {json.loads(ln)["id"] for ln in out_path.read_text().splitlines()} if out_path.exists() else set()
    src = Source("pgen")
    texts = {}                       # (file, raw) -> body, loaded only for the candidates
    need_keys = {(c[3], c[2]) for tid in cand for c in cand[tid][:OCR_TOP_PER_OWNER]}
    for f in sorted({k[0] for k in need_keys}):
        want = {k[1] for k in need_keys if k[0] == f}
        for pg, raw, text in src.iter_books(src.dir / f):
            if str(raw) in want:
                texts[(f, str(raw))] = strip_gutenberg(text)
    with open(out_path, "a") as fo:
        for tid, cs in sorted(cand.items()):
            if tid in done:
                continue
            if STOP.exists():
                return
            t0 = time.time()
            text = T[tid]["text"]
            ka, Wa = ED.match_keys(tokenize(text)), word_initials(text)
            segs, tried = [], []
            for c, pg, raw, f in cs[:OCR_TOP_PER_OWNER]:
                body = texts[(f, raw)]
                kb, Wb = ED.match_keys(tokenize(body)), word_initials(body)
                hseq = ED._khash(W._crc_ids(ka), W.SHINGLE)
                hb = ED._khash(W._crc_ids(kb), W.SHINGLE)
                hit = np.isin(hseq, hb).astype(np.int32)
                dense = np.nonzero(np.convolve(hit, np.ones(200, np.int32), "same") >= 20)[0]
                tried.append({"pg": pg, "hits": c, "dense_positions": int(len(dense))})
                if not len(dense):
                    continue
                a0, a1 = max(0, int(dense[0]) - 1000), min(len(ka), int(dense[-1]) + 1000)
                ss = W.measure_seq(ka[a0:a1], Wa[a0:a1], kb, Wb)
                for x in ss:
                    x["i0"] += a0
                    x["i1"] += a0
                    x["ref"] = f"pg:{pg}"
                segs += [x for x in ss if x["in_runs"] >= W.MIN_SEG_RUNS]
            clean = M1._dedupe(segs)
            rec = {"id": tid, "group": T[tid]["group"], "n_words": len(ka), "candidates": tried, "clean": M1._rate(clean),
                   "refs": sorted({x["ref"] for x in clean}), "secs": round(time.time() - t0, 1)}
            fo.write(json.dumps(rec) + "\n")
            fo.flush()
            log(f"ocr_align {tid} {rec['clean']} {rec['secs']}s")
    log("ocr_align finished")


def cmd_ocr_aggregate():
    """New rates for the texts whose rate was unmeasured, and what they do to each group's pooled rate and closure share."""
    from beale import m837_period_web as W
    from beale import m844_virginia_imprints as V
    d = DER / "ocr"
    al = [json.loads(ln) for ln in (d / "align.jsonl").read_text().splitlines() if ln.strip()]
    tg = {t["id"]: t for t in json.loads((d / "targets.json").read_text())}
    new = {r["id"]: r for r in al if r.get("clean") and r["clean"]["words"] >= W.MIN_MEASURED_WORDS}
    hits = [json.loads(ln) for ln in (d / "scan_hits.jsonl").read_text().splitlines() if ln.strip()]
    out = {"scan": {"books_scanned": None, "texts_searched": len(tg), "books_with_15_or_more_sampled_hits": len(hits),
                    "min_aligned_words_to_count_as_measured": W.MIN_MEASURED_WORDS}, "groups": {}, "texts": {}}
    # --- American State Papers
    asp_old = {}
    for r in W.align_rows().values():
        if r["row"] == "W005" and r.get("clean") and r["clean"]["words"] >= W.MIN_MEASURED_WORDS:
            asp_old[r["id"]] = (r["clean"]["r"], r["clean"]["g"], r["clean"]["words"], r["n_words"])
    asp_n = {i: W_ for i, W_ in tg.items() if W_["group"] == "asp"}
    asp_all_words = sum(r["n_words"] for r in W.align_rows().values() if r["row"] == "W005")

    def pooled(vals):          # vals: (r, g, aligned words, text words)
        w = sum(v[2] for v in vals)
        return {"texts": len(vals), "aligned_words": int(w), "r": round(sum(v[0] * v[2] for v in vals) / w, 5) if w else None,
                "g": round(sum(v[1] * v[2] for v in vals) / w, 5) if w else None}
    asp_new = {i: (r["clean"]["r"], r["clean"]["g"], r["clean"]["words"], r["n_words"]) for i, r in new.items() if i in asp_n}
    allv = list(asp_old.values()) + list(asp_new.values())
    out["groups"]["W005 American State Papers"] = {
        "texts": 38, "unmeasured_before": len(asp_n), "newly_measured": len(asp_new), "still_unmeasured": len(asp_n) - len(asp_new),
        "pooled_before": pooled(list(asp_old.values())), "pooled_after": pooled(allv),
        "range_r_before": [round(min(v[0] for v in asp_old.values()), 5), round(max(v[0] for v in asp_old.values()), 5)],
        "range_r_new": [round(min(v[0] for v in asp_new.values()), 5), round(max(v[0] for v in asp_new.values()), 5)] if asp_new else None,
        "share_of_words_in_measured_texts_before": round(sum(v[3] for v in asp_old.values()) / asp_all_words, 3),
        "share_of_words_in_measured_texts_after": round(sum(v[3] for v in allv) / asp_all_words, 3),
        "share_of_words_in_texts_measured_at_1.25pct_or_less_after": round(sum(v[3] for v in allv if v[0] <= 0.0125) / asp_all_words, 3),
        "share_of_words_in_texts_measured_at_1.25pct_or_less_before": round(sum(v[3] for v in asp_old.values() if v[0] <= 0.0125) / asp_all_words, 3),
        "closure_rule": "OCR-tolerant matcher: >= 80% of the row's words in texts measured on a clean reprint and the row's rate <= 1.25%"}
    # --- Southern Historical Society Papers
    sh = {i: r for i, r in new.items() if tg[i]["group"] == "shsp"}
    shv = [(r["clean"]["r"], r["clean"]["g"], r["clean"]["words"], r["n_words"]) for r in sh.values()]
    sh_words = sum(t["n_words"] for t in tg.values() if t["group"] == "shsp")
    out["groups"]["SHSP vols. 1-13"] = {
        "texts": 13, "unmeasured_before": 13, "newly_measured": len(sh), "pooled_after": pooled(shv) if shv else None,
        "share_of_words_in_measured_texts_after": round(sum(v[3] for v in shv) / sh_words, 3) if sh_words else None}
    # --- Virginia books
    its = [r for r in V.items() if r["kind"] == "book"]
    R = V.rates()
    for g in ("books", "unsure", "laws"):
        ids = [r for r in its if r["group"] == g]
        bef = {r["id"]: R["items"][r["id"]] for r in ids if R["items"][r["id"]]["measured"]}
        nw = {r["id"]: new[r["id"]] for r in ids if r["id"] in new}
        words = sum(r["n1"] for r in ids)
        n1 = {r["id"]: r["n1"] for r in ids}
        pb = pooled([(v["r"], v["g"], v["words"], n1[i]) for i, v in bef.items()])
        pa = pooled([(v["r"], v["g"], v["words"], n1[i]) for i, v in bef.items()] +
                    [(r["clean"]["r"], r["clean"]["g"], r["clean"]["words"], n1[i]) for i, r in nw.items()])
        low_b = sum(n1[i] for i, v in bef.items() if v["r"] <= 0.0125)
        low_a = low_b + sum(n1[i] for i, r in nw.items() if r["clean"]["r"] <= 0.0125)
        out["groups"][f"Virginia books, group '{g}'"] = {
            "items": len(ids), "unmeasured_before": len(ids) - len(bef), "newly_measured": len(nw),
            "still_unmeasured": len(ids) - len(bef) - len(nw), "pooled_before": pb, "pooled_after": pa,
            "share_of_words_in_measured_items_before": round(sum(n1[i] for i in bef) / words, 3),
            "share_of_words_in_measured_items_after": round(sum(n1[i] for i in list(bef) + list(nw)) / words, 3),
            "share_of_words_in_items_at_1.25pct_or_less_before": round(low_b / words, 3),
            "share_of_words_in_items_at_1.25pct_or_less_after": round(low_a / words, 3),
            "closure_rule": "book group closed only if >= 80% of its words lie in items whose own measured rate is <= 1.25%"}
    for i, r in sorted(new.items()):
        out["texts"][i] = {"group": tg[i]["group"], "n_words": r["n_words"], "aligned_words": r["clean"]["words"],
                           "events_per_word": r["clean"]["r"], "wrong_initial": r["clean"]["g"], "copies": r["refs"],
                           "share_of_text_aligned": round(r["clean"]["words"] / r["n_words"], 4)}
    out["not_measured"] = {i: {"group": tg[i]["group"], "n_words": tg[i]["n_words"]} for i in tg if i not in new}
    (DER / "ocr_aggregate.json").write_text(json.dumps(out, indent=1))
    log("wrote ocr_aggregate.json")
    for k, v in out["groups"].items():
        print(k, {a: b for a, b in v.items() if a != "closure_rule"})


# ================================================================================ design freeze
def design():
    st = json.loads((RB / "solvetimes_input.json").read_text())
    return {
        "workstream": "M8.66 (H284)", "frozen_at": now(), "alpha_family_wise": ALPHA,
        "wilson": "95%, z = 1.959964, on every control rate; band by table C on the point estimate; 'supported' = Wilson lower bound at or above the band's lower cutoff",
        "gap_A": {
            "what": "the 13 number rules M8.51 did not rerun, on B3, B1, B1 part 2 (39 cells), at M8.51's design",
            "rules": RULES13, "ciphers": CTRL3, "n_shuffles": NM_N_SHUF, "n_controls": NM_N_CTRL, "seed": NM_SEED,
            "reuse": "identical to M8.51's nm_cell: shuffles 0..23 and controls 0..9 are the stored ones (data/derived/number_maps); shuffles 24..199 use "
                     "rng([12345, 7, cipher index, j]) and solver seed base + 17(j+1); new controls 10..19 use rng([12345, 851, cipher index, crc32(rule)]) "
                     "and solver seeds base + 1000 + i, base + 5000 + 10i + j. Stage 1 runs the shuffles only, stage 2 the controls only.",
            "family": "all 50 rules per cipher now have 200 shuffles (37 from data/derived/reband_alpha01/nm, 13 new), so R = 0",
            "threshold": "T99 = smallest t on a 0.005 grid from 2.5 with (1 + #{max over 50 rules of the leave-one-out z of a shuffle >= t})/201 <= 0.01; "
                         "computed and committed (frozen_nm_thresholds.json) after stage 1 and before any control is solved or scored",
            "control_rate": "share of the cell's 20 controls with z > T99 (z against the pooled 40 control shuffles, ddof = 1), as M8.51",
            "row_band": "the band of the row's weakest cell, over all 50 rules' cells (the 37 rerun rules' 20 controls are M8.51's, unchanged, re-banded against the new T99)",
            "real_ciphers": "stored real scores compared with the new 200-shuffle nulls; corrected p = (1 + #{max >= z_real})/201, R = 0",
            "solve_time_s": {k: v[2] for k, v in st.items() if k.split('__')[0] in RULES13},
            "not_done": "B2 and the drift-preserving nulls (24 sequences each), named in PLAN 'Owed from M8.51 (b)' as well; the brief lists only the 13 rules",
        },
        "gap_B": {
            "rows": {k: list(v) for k, v in OL_ROWS.items()},
            "design": "100 genuine simulations and 100 shuffles of the real cipher per row (the stored 20 and 20 plus 80 and 80 new); "
                      "new simulations use the stored key length, English key text, held-out plaintext of the language, M4 solver settings, "
                      "rng([ord(code+target)] + [866, 1]); new real shuffles rng(... + [866, 2]); solver seeds 1000+i (genuine), 2000+i (paired shuffle), 3000+i (real shuffle) for i = 20..99",
            "statistic": "m851._ol_core: thr = z * sd_d, z = 2.3263 (family 1, one language per row; Bonferroni over 6 languages, z = 2.9352, as sensitivity); "
                         "parametric power sets the band; the empirical count (lift = genuine - one shuffle > thr) gets the Wilson interval; 5,000-draw bootstrap on the parametric power",
            "threshold": "from the 200 shuffled solves only (100 real shuffles, 100 paired sim shuffles); committed (frozen_ol_thresholds.json) after stage 1, before any genuine solve",
            "what_closed_needs": "parametric power >= 0.80 AND the empirical Wilson lower bound >= 0.80 ('supported'); otherwise the point-estimate band is reported as unsupported",
        },
        "gap_C": "see results/gaps.md; frozen in its own file before any OCR rate is computed",
    }


def cmd_design():
    if DESIGN.exists():
        sys.exit("frozen_design.json exists; refusing to overwrite")
    DER.mkdir(parents=True, exist_ok=True)
    DESIGN.write_text(json.dumps(design(), indent=1))
    log("wrote", DESIGN)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    c = sys.argv[1]
    tag = sys.argv[2] if len(sys.argv) > 2 else "w0"
    DER.mkdir(parents=True, exist_ok=True)
    {"design": cmd_design, "clear-locks": cmd_clear_locks, "nm_freeze": cmd_nm_freeze, "nm_aggregate": cmd_nm_aggregate,
     "ol_freeze": cmd_ol_freeze, "ol_aggregate": cmd_ol_aggregate}.get(c, lambda: None)() if c in (
        "design", "clear-locks", "nm_freeze", "nm_aggregate", "ol_freeze", "ol_aggregate") else None
    if c == "ocr_aggregate":
        cmd_ocr_aggregate()
    if c == "ocr_scan":
        cmd_ocr_scan(tag)
    elif c == "ocr_align":
        cmd_ocr_align(tag)
    if c == "nm_null":
        cmd_nm_stage("null", tag)
    elif c == "nm_ctrl":
        cmd_nm_stage("ctrl", tag)
    elif c == "ol_null":
        cmd_ol_stage("null", tag)
    elif c == "ol_gen":
        cmd_ol_stage("gen", tag)


# ================================================================================ report
def cmd_report():
    """results/gaps.json and results/gaps.md from the stage outputs (numbers only; run after every stage is done)."""
    M = _m851()
    nmA = json.loads((DER / "nm_aggregate.json").read_text())
    ol = json.loads((DER / "ol_aggregate.json").read_text())
    oc = json.loads((DER / "ocr_aggregate.json").read_text())
    fnm = json.loads(FROZEN_NM.read_text())
    fol = json.loads(FROZEN_OL.read_text())
    des = json.loads(DESIGN.read_text())
    old = json.loads((ROOT / "results/reband_alpha01.json").read_text())["number_maps"]
    ocr_old = json.loads((ROOT / "results/reband_alpha01.json").read_text())["other_languages"]["rows"]
    out = {"workstream": "M8.66 (H284)", "design_frozen": des["frozen_at"], "nm_thresholds_frozen": fnm["frozen_at"],
           "ol_thresholds_frozen": fol["frozen_at"], "number_rules": {"thresholds": {tg: {k: v for k, v in nmA["targets"][tg].items()
                                                                                       if k not in ("real",)} for tg in CTRL3},
                                                                       "old_T99_full": nmA["old_T99_full"], "rows": nmA["compare_with_m851"],
                                                                       "cells_13_rules": {k: v for k, v in nmA["cells"].items()
                                                                                          if k.split("__")[0] in RULES13},
                                                                       "real": {tg: nmA["targets"][tg]["real"] for tg in CTRL3},
                                                                       "freeze_check": nmA["freeze_check"]},
           "languages": ol, "ocr": oc}
    RES_JSON.write_text(json.dumps(out, indent=1))
    log("wrote", RES_JSON)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "report":
        cmd_report()
    else:
        main()
