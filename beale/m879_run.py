"""M8.79 (H297) phase 2 runner: rerun the name-list tests with real-name plaintexts.

Each test keeps its statistic, null and encoders; only the plaintext generator is swapped, at run time, by
setting module attributes of the shared modules from this process (the shared files are never edited):

  arm A0   placeholder vocabulary, original structures (sanity: reproduces the originals)
  arm A1   real vocabulary (data/derived/real_names/vocab_real), original structures
  arm A2   real vocabulary, the pamphlet template (m879_names.party_list)
  arm A2b  A2 with period abbreviations (p_abbrev 0.3)

Tasks (each resumable: finished parts are cached under data/derived/real_names/, progress in run.log):

  pools                      build the 4,000 x 1,000 name pools of every arm (A0 must equal F.NAMES)
  fab_tables ARM             H177/H178: prior-predictive reference tables (no cipher involved)
  iso_power ARM              H133: control power of the isomorph LR test, table and scan encoders
  iso_sims ARM               H133: simulated name-list encodings for the posterior-predictive check
  gap ARM NSIM               H168: names LM + names stream swapped; scanners refitted; H1/H0 calibration
  kl_tune ARM                H150: M8.24 encoder tuned on the arm's name lists (B3 and B1P2 shapes)
  kl_power ARM W NW          H150: frozen M8.9 solver on the arm's B3-shaped name-list controls
  freeze                     thresholds + control power -> data/derived/real_names/frozen.json (refuses twice)
  --- only after the freeze commit ---
  fab_analyze ARM            H177/H178 on B3
  iso_score                  H133: B3's percentile among the simulated encodings
  gap_apply ARM              H168 on B3
  report                     results/real_names.json part 'phase2'

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m879_run <task> [args]
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("NUMBA_NUM_THREADS", "2")
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from beale import m879_names as NM  # noqa: E402

D = ROOT / "data/derived/real_names"
LOG = D / "run.log"
FROZEN = D / "frozen.json"
ARMS = ("A0", "A1", "A2", "A2b")
PARAMS = {"A2": {}, "A2b": {"p_abbrev": 0.3}}


def log(msg):
    D.mkdir(parents=True, exist_ok=True)
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} [{os.getpid()}] {msg}"
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def save(name, obj):
    f = D / "parts" / f"{name}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(obj, indent=1, default=float))
    log(f"saved {f.relative_to(ROOT)}")


def load(name):
    f = D / "parts" / f"{name}.json"
    return json.loads(f.read_text()) if f.exists() else None


def require_frozen():
    if not FROZEN.exists():
        raise SystemExit("frozen.json missing: freeze and commit before any real cipher is scored")


# ============================================================================ vocabularies and generators
_V = {}


def vocab(arm, kind="fab"):
    if arm == "A0":
        return NM.placeholder_vocab(kind)
    if "real" not in _V:
        _V["real"] = NM.load_vocab(D / "vocab_real")
    return _V["real"]


def gen_fab(arm):
    """Drop-in for b3_fabrication_model.names_list (rng, nmin) -> int8 letters."""
    v = vocab(arm, "fab")
    if arm in ("A0", "A1"):
        return lambda rng, n: NM.names_list(rng, n, v)
    p = PARAMS[arm]
    return lambda rng, n: NM.party_list(rng, n, v, p, np.int8)


def gen_iso(arm):
    """Drop-in for cycles_isomorphs.b3_like_plaintext (rng, n, style) -> int64 letters."""
    v = vocab(arm, "isomorph")
    if arm in ("A0", "A1"):
        return lambda rng, n, style="full": NM.b3_like_plaintext(rng, n, style, v)
    p = PARAMS[arm]
    return lambda rng, n, style="full": NM.party_list(rng, n, v, p, np.int64)


def styles(arm):
    return ("names_full", "names_terse") if arm in ("A0", "A1") else ("party",)


def name_pool(arm):
    """4,000 lists x 1,000 letters, seed 1885 (the layout of b3_fabrication_model.NAMES)."""
    f = D / f"pool_{arm}.npy"
    if f.exists():
        return np.load(f)
    g = gen_fab(arm)
    rng = np.random.default_rng(1885)
    out = np.concatenate([g(rng, 1000) for _ in range(4000)]).astype(np.int8)
    np.save(f, out)
    return out


def task_pools():
    from beale import b3_fabrication_model as F
    for a in ARMS:
        p = name_pool(a)
        log(f"pool {a}: {p.shape} letters; first list: {''.join(chr(97 + int(x)) for x in p[:120])}")
    same = bool(np.array_equal(name_pool("A0"), F.NAMES))
    log(f"A0 pool identical to b3_fabrication_model.NAMES: {same}")
    if not same:
        raise SystemExit("A0 pool differs from the original")


# ============================================================================ H177/H178: fabrication model
def fab_setup(arm):
    from beale import b3_fabrication_model as F
    F.NAMES = name_pool(arm)
    cache = D / f"fab_{arm}"
    cache.mkdir(parents=True, exist_ok=True)
    # tables of models without name plaintext are unchanged: link the original files (read only)
    for m in ("F", "G_scan_E", "G_table_E"):
        src = ROOT / f"data/derived/b3_fabrication/ref_B3_{m}_{F.N_REF}.npz"
        dst = cache / src.name
        if src.exists() and not dst.exists():
            os.symlink(src, dst)
    F.CACHE = cache
    return F


def task_fab_tables(arm):
    F = fab_setup(arm)
    t0 = time.time()
    out = {}
    for m in F.MAIN:
        _, TH, X = F.build_table(m, F.N_REF, 618, seed=1000 + 17 * list(F.MODELS).index(m), Lmax=2000, tag="B3")
        r1 = X[:, F.SI["repeated_pairs_R1"]]
        out[m] = {"N": int(len(X)), "prior_P_R1_le_2": float((r1 <= 2).mean()),
                  "prior_R1_q05_q50_q95": [float(np.quantile(r1, q)) for q in (.05, .5, .95)],
                  "prior_coverage_1_99_median": float(np.median(X[:, F.SI["coverage_1_99"]]))}
        log(f"fab {arm} {m}: prior P(R1<=2) {out[m]['prior_P_R1_le_2']:.4f}  R1 q05/50/95 "
            f"{out[m]['prior_R1_q05_q50_q95']}")
    save(f"fab_tables_{arm}", {"arm": arm, "prior_predictive": out, "seconds": time.time() - t0})


def task_fab_analyze(arm):
    require_frozen()
    F = fab_setup(arm)
    res = F.analyze_target(F.B3, "B3", F.MAIN, F.N_REF, F.N_IS)
    save(f"fab_analyze_{arm}", res)


# ============================================================================ H133: isomorphs
def iso_setup(arm):
    from beale import cycles_isomorphs as CI
    CI.b3_like_plaintext = gen_iso(arm)
    return CI


ISO_N, ISO_REPS, ISO_SIMS = 100, 200, 1000


def task_iso_power(arm, n_ciphers=ISO_N, reps=ISO_REPS):
    """As cycles_isomorphs.iso_power (encoders table_B3reuse and scan_B3fit; LR family-wise p by Westfall-Young
    under the shuffle and recency_local50 nulls), name-list styles of the arm only, more ciphers and null draws."""
    CI = iso_setup(arm)
    part = f"iso_power_{arm}"
    prev = load(part) or {}
    kinds = ("shuffle", "recency_local50")
    n = 618
    t_tab = CI.tune_table(n, 263, target_ioc=0.00467, seed=1)
    scan_params = CI.b3_scan_params()
    for enc in ("table_B3reuse", "scan_B3fit"):
        for style in styles(arm):
            name = f"{enc}/{style}"
            if name in prev:
                continue
            rng = np.random.default_rng(CI_SEED(enc, style))
            t0 = time.time()
            pf = {k: [] for k in kinds}
            for i in range(n_ciphers):
                pl = CI.b3_like_plaintext(rng, n, style.split("_")[-1])
                if enc == "table_B3reuse":
                    c = CI.enc_table(rng, pl, CI.key_positions(rng, 4000), t_tab["H"], 0.0, t_tab["gamma"])
                else:
                    p = scan_params[int(rng.integers(len(scan_params)))]
                    c = CI.enc_scan(rng, pl, CI.key_positions(rng, p["L"]), p, p["L"])
                e = CI.power_eval(c, kinds, reps, 500 + i, False, True)
                for k in kinds:
                    pf[k].append(e[k]["lr_pfw"])
            prev[name] = {"n_ciphers": n_ciphers, "null_reps": reps, "lr_pfw": pf,
                          "power_a01": {k: float(np.mean(np.array(v) < 0.01)) for k, v in pf.items()},
                          "power_a05": {k: float(np.mean(np.array(v) < 0.05)) for k, v in pf.items()},
                          "seconds": time.time() - t0}
            log(f"iso {arm} {name}: power a0.01 {prev[name]['power_a01']} a0.05 {prev[name]['power_a05']} "
                f"({time.time() - t0:.0f}s)")
            save(part, prev)


def CI_SEED(enc, style):
    import zlib
    return zlib.crc32(f"m879_iso_{enc}_{style}".encode()) % (2 ** 31)


ALT_ENC = ("table_B3reuse", "table_avoid10", "table_rot50_avoid10", "table_rot80_avoid10", "scan_B3fit")


def task_iso_sims(arm, n_sims=ISO_SIMS):
    """As cycles_isomorphs.b3_vs_alternatives, name-list styles of the arm: LR statistics of simulated encodings
    (B3 is not touched here; the comparison with B3 is iso_score, after the freeze)."""
    CI = iso_setup(arm)
    f = D / f"iso_sims_{arm}.npz"
    have = dict(np.load(f)) if f.exists() else {}
    n = 618
    t_tab = CI.tune_table(n, 263, target_ioc=0.00467, seed=1)
    extra = {"table_avoid10": (0.0, 10), "table_rot50_avoid10": (0.5, 10), "table_rot80_avoid10": (0.8, 10)}
    tunes = {k: CI.tune_table(n, 263, p_rot=pr, avoid=av, seed=1) for k, (pr, av) in extra.items()}
    scan_params = CI.b3_scan_params()
    for enc in ALT_ENC:
        for style in styles(arm):
            key = f"{enc}__{style}"
            if key in have:
                continue
            rng = np.random.default_rng(CI_SEED("alt_" + enc, style))
            t0 = time.time()
            V = []
            for i in range(n_sims):
                pl = CI.b3_like_plaintext(rng, n, style.split("_")[-1])
                if enc == "table_B3reuse":
                    c = CI.enc_table(rng, pl, CI.key_positions(rng, 4000), t_tab["H"], 0.0, t_tab["gamma"])
                elif enc in extra:
                    pr, av = extra[enc]
                    c = CI.enc_table(rng, pl, CI.key_positions(rng, 4000), tunes[enc]["H"], pr, 0.0, av)
                else:
                    p = scan_params[int(rng.integers(len(scan_params)))]
                    c = CI.enc_scan(rng, pl, CI.key_positions(rng, p["L"]), p, p["L"])
                V.append(CI.stat_vec_c(np.asarray(c), cyc=False, tri=False))
            have[key] = np.array(V)
            np.savez(f, **have)
            log(f"iso_sims {arm} {key}: {n_sims} sims ({time.time() - t0:.0f}s); mean LR "
                f"{np.round(have[key][:, CI.SL['lr']].mean(0), 2).tolist()}")


def task_iso_score():
    require_frozen()
    from beale import cycles_isomorphs as CI
    b3 = CI.targets()["B3"]
    obs = CI.stat_vec_c(b3, cyc=False, tri=False)
    out = {"B3_lr": obs[CI.SL["lr"]].tolist()}
    for arm in ARMS:
        f = D / f"iso_sims_{arm}.npz"
        if not f.exists():
            continue
        for key, V in np.load(f).items():
            le = (V[:, CI.SL["lr"]] <= obs[CI.SL["lr"]] + 1e-9)
            p_all = float(le.all(1).mean())
            out[f"{arm}|{key}"] = {"n": int(len(V)), "P_sim_lr_le_B3": le.mean(0).tolist(),
                                   "P_sim_lr_le_B3_all_kappas": p_all, "percentile_of_B3": 100 * (1 - p_all)}
            log(f"iso_score {arm} {key}: P(sim <= B3, all kappa) {p_all:.4f}")
    save("iso_score", out)


# ============================================================================ H168: gap decoding
def gap_setup(arm):
    from beale import gap_decode as GD
    cache = D / f"gap_{arm}"
    cache.mkdir(parents=True, exist_ok=True)
    g = gen_iso(arm)

    def names_stream(n=3_000_000, seed=777):
        f = cache / f"names_{seed}.npy"
        if f.exists():
            return np.load(f)
        rng = np.random.default_rng(seed)
        parts, tot = [], 0
        while tot < n:
            p = g(rng, 2000, "terse" if rng.random() < 0.4 else "full").astype(np.int8)
            parts.append(p)
            tot += len(p)
        s = np.concatenate(parts)[:n]
        np.save(f, s)
        return s

    GD.names_stream = names_stream
    GD.CACHE = cache
    f = cache / "lm_names.npy"
    if f.exists():
        GD.LM["names"] = np.load(f)
    else:
        nm = GD.train_lm([names_stream(1_000_000, seed=4242)])
        GD.LM["names"] = np.log(0.7 * np.exp(nm) + 0.3 * np.exp(GD.LM["prose"]))
        np.save(f, GD.LM["names"])
    return GD


def task_gap(arm, nsim):
    GD = gap_setup(arm)
    GD.fit_scanners("B3", "names")
    for kind in ("H1", "H0"):
        f = GD.CACHE / f"calib_B3_names_{kind}.json"
        done = len(json.loads(f.read_text())) if f.exists() else 0
        if done >= nsim:
            continue
        # calib() restarts from scratch; to stay resumable, extra batches use seeds 1, 2, ...
        b = 0
        while done < nsim:
            fb = GD.CACHE / (f"calib_B3_names_{kind}.json" if b == 0 else f"calib_B3_names_{kind}_s{b}.json")
            if fb.exists():
                b += 1
                continue
            log(f"gap {arm} {kind}: batch seed {b}, {min(8, nsim - done)} sims")
            GD.calib("B3_names", kind, min(8, nsim - done), seed=b)
            done = sum(len(json.loads(x.read_text())) for x in GD.CACHE.glob(f"calib_B3_names_{kind}*.json"))
            b += 1
    summ = GD.summarize_calib("B3_names")
    save(f"gap_calib_{arm}", gap_thresholds(summ))


def gap_thresholds(summ):
    out, H1, H0, pooled = summ
    res = {"summary": {k: out[k] for k in ("n_H1", "n_H0", "accuracy_H1", "power", "scores_H1", "scores_H0")}}
    from statistics import NormalDist
    zfw = float(NormalDist().inv_cdf(1 - 0.01 / 2))   # family of 2 statistics (d_Lambda, z_lm), alpha 0.01
    for k in ("d_Lambda", "z_lm"):
        a1 = np.array([r[k] for r in H1])
        a0 = np.array([r[k] for r in H0])
        q95 = float(np.quantile(a0, 0.95))
        thr = float(max(a0.mean() + zfw * a0.std(ddof=1), a0.max()))
        auc = float(np.mean([(x > y) + 0.5 * (x == y) for x in a1 for y in a0]))
        res[k] = {"H0_q95": q95, "power_at_H0_q95": float((a1 > q95).mean()),
                  "threshold_fw01": thr, "power_fw01": float((a1 > thr).mean()), "AUC": auc,
                  "n_H1": int(len(a1)), "n_H0": int(len(a0))}
    res["rule"] = ("threshold_fw01 = max(H0 mean + z sd, H0 max), z = 2.576 (alpha 0.01 over the 2 statistics "
                   "d_Lambda and z_lm, Gaussian fit to H0); power = share of H1 above")
    return res


def task_gap_apply(arm):
    require_frozen()
    GD = gap_setup(arm)
    rng = np.random.default_rng(5)
    c = np.asarray(GD.target_cipher("B3"), np.int64)
    rec = GD.score_cipher(c, "names", rng, k_shuf=10)
    fz = json.loads(FROZEN.read_text())["H168"][arm]
    rec["vs_frozen"] = {k: {"value": rec[k], "threshold_fw01": fz[k]["threshold_fw01"], "H0_q95": fz[k]["H0_q95"],
                            "above_fw01": bool(rec[k] > fz[k]["threshold_fw01"]),
                            "above_q95": bool(rec[k] > fz[k]["H0_q95"])} for k in ("d_Lambda", "z_lm")}
    save(f"gap_apply_{arm}", GD._jsonable(rec))


# ============================================================================ freeze
def band(power):
    return "closed" if power >= 0.8 else "evidence against" if power >= 0.5 else "too weak to decide"


DECISION_RULES = {
    "bands": "acceptance_rule.md C on control power at family-wise alpha 0.01: >= 0.8 closed, 0.5-0.8 evidence "
             "against, < 0.5 too weak to decide (a band applies only when the real cipher is not significant)",
    "which_arm": "each rerun row (H133, H150, H168) is banded under A1 (its own structure, real names); H297 is "
                 "banded under A2 (real names in the pamphlet's layout), the lower of the tests' bands deciding "
                 "nothing: H297's band is reported per test",
    "H133_power": "table_B3reuse encoder (H133's hypothesis: a list encoded with a table), LR family-wise p < 0.01, "
                  "power = the lower of the shuffle and recency_local50 nulls; A1 uses the terse style (H133's "
                  "'first last county'), A2/A2b the party template; scan_B3fit and the full style reported",
    "H133_ppc_moved": "B3's percentile is reported as moved if under A1 or A2 it falls below 99.5% for "
                      "table_B3reuse or scan_B3fit (any name style), i.e. P(sim LR <= B3 at every kappa) > 0.005 "
                      "over 1,000 simulated encodings",
    "H177_H178": "leave 'evidence against' only if the real-name family (G_scan_N for H177, G_table_N for H178) "
                 "fails at most 1 of the 23 held-out statistics (two-sided predictive p < 0.05) and P(R1 <= 2) "
                 ">= 0.05 in the 20,000 posterior-predictive replicates; A1 and A2 both reported; A1 decides the "
                 "rows, A2 the H297 reading",
    "H168": "B3 (names LM of the arm) is significant if d_Lambda or z_lm exceeds threshold_fw01; also reported "
            "against H0's 95th percentile as in the original",
    "H150": "M8.9 thresholds (thresholds.json, frozen 2026-12-05) unchanged; power = share of the arm's B3-shaped "
            "name-list controls (M8.24 encoder) above the threshold, per configuration; B3's score is unchanged "
            "(same solver, cipher and seeds) and is not re-run",
}


def task_freeze():
    if FROZEN.exists():
        raise SystemExit(f"{FROZEN} exists; thresholds are frozen")
    fz = {"frozen_at_local": time.strftime("%Y-%m-%d %H:%M:%S %Z"),
          "frozen_at_utc": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
          "note": "frozen before any real cipher was scored in M8.79 phase 2", "rules": DECISION_RULES,
          "H133": {}, "H177_H178": {}, "H168": {}, "H150": {}}
    for arm in ARMS:
        p = load(f"iso_power_{arm}")
        if p:
            fz["H133"][arm] = {k: {"power_a01": v["power_a01"], "power_a05": v["power_a05"],
                                   "power_a01_min_null": min(v["power_a01"].values()),
                                   "band_a01": band(min(v["power_a01"].values())), "n": v["n_ciphers"],
                                   "null_reps": v["null_reps"]} for k, v in p.items()}
        t = load(f"fab_tables_{arm}")
        if t:
            fz["H177_H178"][arm] = t["prior_predictive"]
        g = load(f"gap_calib_{arm}")
        if g:
            fz["H168"][arm] = {k: g[k] for k in ("d_Lambda", "z_lm", "rule")}
            for k in ("d_Lambda", "z_lm"):
                fz["H168"][arm][k]["band_a01"] = band(g[k]["power_fw01"])
        k = load(f"kl_power_{arm}")
        if k:
            fz["H150"][arm] = {t_: {**v, "band_a01": band(v["power"])} for t_, v in k.items()}
    h = load("h153_pre")
    if h:
        fz["H153"] = {"threshold": h["threshold"],
                      "power": {a: {**v, "band_a01": band(v["power"])} for a, v in h["power"].items()},
                      "rule": "pair B1[206:]+B3 (and B1[207:]+B3) solved by the frozen M8.9 solver (base); "
                              "significant if S > threshold (alpha 0.01 over the 2 variants)"}
    FROZEN.write_text(json.dumps(fz, indent=1, default=float))
    log(f"FROZEN {FROZEN.relative_to(ROOT)} at {fz['frozen_at_utc']}")
    print(json.dumps(fz, indent=1, default=float))


def prereg_md():
    """Markdown tables of frozen.json for the report's Pre-registration section."""
    fz = json.loads(FROZEN.read_text())
    L = [f"Frozen {fz['frozen_at_utc']} ({fz['frozen_at_local']}), `data/derived/real_names/frozen.json`.", ""]
    L += ["**H133, isomorph LR test: control power** (family-wise p < 0.01 / < 0.05; shuffle / recency_local50 "
          "nulls; 100 ciphers x 200 null draws each)", "",
          "| Encoder / plaintext | A0 | A1 | A2 | A2b |", "|---|---|---|---|---|"]
    rows = sorted({k for a in fz["H133"].values() for k in a}, key=lambda k: (k.split("/")[0], k))
    for k in rows:
        cells = []
        for arm in ARMS:
            v = fz["H133"].get(arm, {}).get(k)
            cells.append("" if v is None else "{:.2f} / {:.2f} (a0.05: {:.2f} / {:.2f})".format(
                v["power_a01"]["shuffle"], v["power_a01"]["recency_local50"], v["power_a05"]["shuffle"],
                v["power_a05"]["recency_local50"]))
        L.append(f"| {k} | " + " | ".join(cells) + " |")
    L += ["", "**H177/H178, prior predictive of repeated pairs** (P(R1 <= 2) in 300,000 prior simulations; "
          "B3 has R1 = 2)", "", "| Model | A0 | A1 | A2 | A2b |", "|---|---|---|---|---|"]
    for m in ("G_scan_N", "G_table_N", "F", "G_scan_E", "G_table_E"):
        L.append(f"| {m} | " + " | ".join("{:.4f}".format(fz["H177_H178"][a][m]["prior_P_R1_le_2"])
                                          if a in fz["H177_H178"] else "" for a in ARMS) + " |")
    L += ["", "**H168, gap decoding (B3_names): thresholds and power**", "",
          "| Arm | n H1/H0 | d_Lambda: H0 q95, power; threshold fw 0.01, power; AUC | z_lm: same |", "|---|---|---|---|"]
    for arm, g in fz["H168"].items():
        c = []
        for k in ("d_Lambda", "z_lm"):
            x = g[k]
            c.append(f"{x['H0_q95']:.2f}, {x['power_at_H0_q95']:.2f}; {x['threshold_fw01']:.2f}, "
                     f"{x['power_fw01']:.2f}; {x['AUC']:.2f}")
        L.append(f"| {arm} | {g['d_Lambda']['n_H1']}/{g['d_Lambda']['n_H0']} | {c[0]} | {c[1]} |")
    L += ["", "**H150, key-free solver (M8.9, frozen thresholds of 2026-12-05): control power on name-list "
          "controls**", "", "| Arm | Test | Kind | Above threshold | Power (Wilson 95%) | Mean / max accuracy | "
          "Threshold |", "|---|---|---|---|---|---|---|"]
    for arm, t in fz["H150"].items():
        for test, v in t.items():
            L.append(f"| {arm} | {test} | {v['kind']} | {v['n_above']}/{v['n']} | {v['power']:.2f} "
                     f"({v['wilson95'][0]:.2f}-{v['wilson95'][1]:.2f}) | {v['acc_mean']:.2f} / {v['acc_max']:.2f} | "
                     f"{v['threshold']:.3f} |")
    print("\n".join(L))


# ============================================================================ main
def main(argv):
    if not argv:
        print(__doc__)
        return 0
    t = argv[0]
    log(f"start {' '.join(argv)}")
    if t == "pools":
        task_pools()
    elif t == "fab_tables":
        task_fab_tables(argv[1])
    elif t == "fab_analyze":
        task_fab_analyze(argv[1])
    elif t == "iso_power":
        task_iso_power(argv[1])
    elif t == "iso_sims":
        task_iso_sims(argv[1])
    elif t == "iso_score":
        task_iso_score()
    elif t == "gap":
        task_gap(argv[1], int(argv[2]))
    elif t == "gap_apply":
        task_gap_apply(argv[1])
    elif t == "freeze":
        task_freeze()
    elif t == "prereg_md":
        prereg_md()
    elif t in ("kl_tune", "kl_power", "kl_report", "kl153_null", "kl153_tune", "kl153_power", "kl153_report",
               "kl153_target"):
        from beale import m879_keyless as K
        getattr(K, "task_" + t)(*argv[1:])
    else:
        raise SystemExit(f"unknown task {t}")
    log(f"done {' '.join(argv)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
