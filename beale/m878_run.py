"""M8.78 (H296): control power of M8.9's frozen key-free solver on period-spelled plaintexts; period scorer;
nulls; frozen thresholds; real pass only if the gate is met.

Design (fixed before any power was measured; see results/period_spelling.md):
  shapes   B3 (618 numbers, ratio 0.426), B1P2 (314, 0.685), DIAG (618, 0.30: a shape the solver can read,
           to show how much spelling costs where there is power to lose)
  kinds    prose (M8.9's held-out books, as word lists) and name lists (b3_fabrication_model's generator)
  spelling clean; A (channel A, measured rates); A3 (channel A at three times its rates, DIAG only)
  scorer   std (M8.9's frozen order-7 model and frozen configuration) or per (the mixed period model at the
           frozen lam, same configuration)
  encoder  M8.9's genuine encoder (keyless_b3.encode) with M8.9's tuned (K, alpha) per shape and kind, redrawn
           until the distinct-symbol ratio is within +-0.02; clean and spelled versions of one control share the
           passage and the encoder seed
  nulls    std: M8.9's own null runs (30 shuffled + 30 fabrication-model B3s; 20 + 20 for B1 part 2), read only;
           per: the same null designs rerun under the period scorer
  rule     statistic S = order-7 log-likelihood per letter of the best decode under the test's scorer; 4 tests
           ({std, per} x {B3, B1 part 2}), family-wise alpha 0.01, Bonferroni z* = 2.807; threshold = max over
           the test's two nulls of (mean + z* sd) and of every null run (M8.9's rule)
  gate     real pass only if the per scorer's power on period-spelled (A) B3-shaped controls is >= 0.50

    ./beale/m878_run.sh <phase> ...         phases: power null    (2 workers, resumable, logs/)
    .venv/bin/python -I beale/m878_run.py freeze     -> data/derived/period_spelling/thresholds.json
    .venv/bin/python -I beale/m878_run.py summary    -> results/period_spelling.json
    ./beale/m878_run.sh target              (refuses unless thresholds.json exists and the gate is met)
Stop after the current jobs: touch data/derived/period_spelling/STOP
"""
import argparse
import json
import math
import sys
import time
import zlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import keyless_b3 as KB  # noqa: E402
from beale import m878_channel as CH  # noqa: E402
from beale import m878_lm as PL  # noqa: E402
from beale import stats as S  # noqa: E402

OUT = PL.OUT
RUNS = OUT / "runs"
SHAPES = {"B3": (618, 0.426), "B1P2": (314, 0.685), "DIAG": (618, 0.3)}
ZSTAR = 2.807
STAT = "lm7_per_letter"
GATE = 0.50


def seed(s):
    return zlib.crc32(s.encode()) % (2 ** 31)


def lam():
    return json.loads((OUT / "lam.json").read_text())["lam"]


_MODELS = {}


def set_scorer(sc):
    if "std" not in _MODELS:
        KB._LM = None
        _MODELS["std"] = KB.lm()
    if sc == "per" and "per" not in _MODELS:
        M = dict(_MODELS["std"])
        T = PL.mixed_tables(lam())
        for k in T:
            M[k] = np.asarray(T[k])
        M["mixed_lam"] = lam()
        _MODELS["per"] = M
    KB._LM = _MODELS[sc]


def apply_scaled(words, g, rng, scale):
    if scale == 1:
        return CH.apply_channel(words, g, rng)
    ch = CH.channel(g)
    out, changed = [], 0
    for w in words:
        e = ch.get(w)
        if e:
            tot = sum(e["p"].values())
            f = min(scale, 0.95 / tot) if tot > 0 else 0
            r, acc = rng.random(), 0.0
            for v, p in e["p"].items():
                acc += p * f
                if r < acc:
                    out.append(v)
                    changed += 1
                    break
            else:
                out.append(w)
        else:
            out.append(w)
    return out, changed


def control(shape, kind, rep, spelling):
    """-> (cipher, plaintext letters, K, words changed share). Same passage for every spelling of (shape, kind, rep)."""
    n, ratio = SHAPES[shape]
    rng = np.random.default_rng(seed(f"m878_plain_{shape}_{kind}_{rep}"))
    words = CH.prose_words(rng, n) if kind == "prose" else CH.names_words(rng, n)
    crng = np.random.default_rng(seed(f"m878_chan_{shape}_{kind}_{rep}"))
    if spelling == "clean":
        w2, changed = words, 0
    else:
        w2, changed = apply_scaled(words, "A", crng, 3 if spelling == "A3" else 1)
    p = CH.letters(w2)[:n]
    cache = json.loads((KB.OUT / "encoder_cache.json").read_text())
    K, alpha = cache[f"{n}_{ratio}_{kind}"]
    erng = np.random.default_rng(seed(f"m878_enc_{shape}_{kind}_{rep}"))
    for _ in range(200):
        c = KB.encode(erng, p, int(K), alpha)
        if abs(len(set(c.tolist())) / n - ratio) <= 0.02:
            break
    return c, p, int(K), changed / max(1, len(words))


def jobs(phase):
    J = []
    if phase == "power":
        for sc in ("std", "per"):
            for shape, kinds, reps, spells in (("B3", ("prose", "names"), 10, ("clean", "A")),
                                               ("B1P2", ("prose", "names"), 8, ("clean", "A")),
                                               ("DIAG", ("prose",), 10, ("clean", "A", "A3"))):
                for kind in kinds:
                    for sp in spells:
                        for rep in range(reps):
                            J.append({"id": f"power_{sc}_{shape}_{kind}_{sp}_{rep}", "scorer": sc, "shape": shape,
                                      "kind": kind, "spelling": sp, "rep": rep})
    elif phase == "null":
        for tgt, nrep in (("B3", 30), ("B1P2", 20)):
            for rep in range(nrep):
                J.append({"id": f"null_per_shuf{tgt}_{rep}", "scorer": "per", "target": tgt, "shuffle": True,
                          "rep": rep})
                J.append({"id": f"null_per_fab{tgt}_{rep}", "scorer": "per", "target": "fab" + tgt, "rep": rep})
    elif phase == "target":
        for sc in ("std", "per"):
            for tgt in ("B3", "B1P2"):
                for rep in range(2):
                    J.append({"id": f"target_{sc}_{tgt}_{rep}", "scorer": sc, "target": tgt, "rep": rep})
    return J


def run_job(job):
    cfg = KB.job_cfg({"use_frozen": True})
    set_scorer(job["scorer"])
    sd = seed(job["id"])
    rec = {"id": job["id"], "job": job, "lam": lam() if job["scorer"] == "per" else 1.0}
    truth = None
    if "target" in job:
        C = S.load_ciphers()
        t = job["target"]
        if t == "B3":
            c = np.asarray(C["B3"], np.int64)
        elif t == "B1P2":
            c = np.asarray(C["B1"][206:], np.int64)
        else:
            c = KB.fabricated(t[3:])[job["rep"]].astype(np.int64)
        if job.get("shuffle"):
            c = c[np.random.default_rng(sd).permutation(len(c))]
    else:
        c, truth, K, chg = control(job["shape"], job["kind"], job["rep"], job["spelling"])
        rec["K"], rec["words_changed"] = K, chg
    rec["n"], rec["k"] = int(len(c)), int(len(set(c.tolist())))
    r = KB.solve(c.tolist(), cfg, seed=sd, truth=truth)
    r.pop("mapping", None)
    rec.update(r)
    if truth is not None:
        rec["truth_text"] = "".join(chr(97 + x) for x in truth)
        ctx, t7, t6 = KB._LM["ctx"], KB._LM["tab7"], KB._LM["tab6"]
        from beale.keyless_lm import text_logprob
        s_, m_ = text_logprob(np.asarray(truth, np.int64), ctx, t7, t6)
        rec["truth_text_lm7_per_letter"] = float(s_ / m_)
    return rec


def done_ids(phase):
    ids = set()
    for f in RUNS.glob(f"{phase}.w*.jsonl"):
        for ln in f.read_text().splitlines():
            try:
                ids.add(json.loads(ln)["id"])
            except ValueError:
                pass
    return ids


def load_runs(phase):
    out = []
    for f in sorted(RUNS.glob(f"{phase}.w*.jsonl")):
        for ln in f.read_text().splitlines():
            try:
                out.append(json.loads(ln))
            except ValueError:
                pass
    return out


def gate_status():
    f = OUT / "thresholds.json"
    if not f.exists():
        return None
    return json.loads(f.read_text())["gate"]


def run_phase(phase, worker, nworkers):
    RUNS.mkdir(parents=True, exist_ok=True)
    if phase == "target":
        g = gate_status()
        if g is None:
            raise SystemExit("thresholds.json missing: freeze first")
        if not g["met"]:
            raise SystemExit(f"gate not met (per-scorer power on period-spelled B3 controls {g['power']:.2f} < "
                             f"{GATE}); the real ciphers are not scored")
    J = jobs(phase)
    done = done_ids(phase)
    mine = [j for i, j in enumerate(J) if i % nworkers == worker and j["id"] not in done]
    # std jobs first, then per (one model switch per worker)
    mine.sort(key=lambda j: j["scorer"] != "std")
    out = RUNS / f"{phase}.w{worker}.jsonl"
    print(f"[{phase} w{worker}] {len(mine)} jobs to do ({len(J)} in phase, {len(done)} done)", flush=True)
    for j in mine:
        if (OUT / "STOP").exists():
            print("STOP file found", flush=True)
            return
        t0 = time.time()
        rec = run_job(j)
        rec["wall"] = round(time.time() - t0, 1)
        rec["t"] = time.strftime("%Y-%m-%d %H:%M:%S")
        with open(out, "a") as f:
            f.write(json.dumps(rec) + "\n")
        msg = f"acc {rec['acc']:.3f} " if "acc" in rec else ""
        print(f"[{phase} w{worker}] {j['id']}: {msg}S {rec[STAT]:.3f} k {rec['k']} {rec['wall']:.0f}s "
              f"{rec['text'][:50]}", flush=True)


# ------------------------------------------------------------------------------------------ freeze, summary
def wilson(k, n, z=2.5758):
    """Two-sided Wilson interval at 99% (z for alpha 0.01)."""
    if n == 0:
        return [0.0, 1.0]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [max(0.0, c - h), min(1.0, c + h)]


def null_values():
    """{(scorer, target): {"shuffled": [...], "fabricated": [...]}}; std from M8.9's null runs (base config)."""
    out = {}
    for r in KB.load_runs("null"):
        j = r["job"]
        if j["conf"] != "base":
            continue
        tgt = "B1P2" if "B1P2" in j["target"] else "B3"
        out.setdefault(("std", tgt), {}).setdefault("shuffled" if j.get("shuffle") else "fabricated",
                                                      []).append(r[STAT])
    for r in load_runs("null"):
        j = r["job"]
        tgt = "B1P2" if "B1P2" in j["target"] else "B3"
        out.setdefault(("per", tgt), {}).setdefault("shuffled" if j.get("shuffle") else "fabricated",
                                                      []).append(r[STAT])
    return out


def thresholds():
    th = {}
    for (sc, tgt), d in null_values().items():
        parts, thr = {}, -1e9
        for kind, v in d.items():
            v = np.asarray(v, float)
            parts[kind] = {"n": int(len(v)), "mean": float(v.mean()), "sd": float(v.std(ddof=1)),
                           "max": float(v.max()), "mean_plus_zstar_sd": float(v.mean() + ZSTAR * v.std(ddof=1))}
            thr = max(thr, parts[kind]["mean_plus_zstar_sd"], parts[kind]["max"])
        th[f"{sc}|{tgt}"] = {"threshold": thr, "nulls": parts}
    return th


def power_table(th):
    rows = {}
    for r in load_runs("power"):
        j = r["job"]
        key = f"{j['scorer']}|{j['shape']}|{j['kind']}|{j['spelling']}"
        rows.setdefault(key, []).append(r)
    tab = {}
    for key, rs in sorted(rows.items()):
        sc, shape, kind, sp = key.split("|")
        acc = [x["acc"] for x in rs]
        d = {"scorer": sc, "shape": shape, "kind": kind, "spelling": sp, "n": len(rs),
             "acc_mean": float(np.mean(acc)), "acc_max": float(np.max(acc)),
             "acc_ge_0.5": int(sum(a >= 0.5 for a in acc)), "acc_ge_0.8": int(sum(a >= 0.8 for a in acc)),
             "S_mean": float(np.mean([x[STAT] for x in rs])), "S_max": float(np.max([x[STAT] for x in rs])),
             "search_ok": int(sum(bool(x.get("search_ok")) for x in rs)),
             "words_changed_mean": float(np.mean([x.get("words_changed", 0) for x in rs]))}
        tk = f"{sc}|{shape}"
        if tk in th:
            k = int(sum(x[STAT] > th[tk]["threshold"] for x in rs))
            d.update({"threshold": th[tk]["threshold"], "above": k, "power": k / len(rs),
                      "wilson99": wilson(k, len(rs))})
        tab[key] = d
    # pooled over kinds, per (scorer, shape, spelling)
    pooled = {}
    for key, d in tab.items():
        if "above" not in d:
            continue
        pk = f"{d['scorer']}|{d['shape']}|{d['spelling']}"
        p = pooled.setdefault(pk, {"above": 0, "n": 0})
        p["above"] += d["above"]
        p["n"] += d["n"]
    for pk, p in pooled.items():
        p["power"] = p["above"] / p["n"]
        p["wilson99"] = wilson(p["above"], p["n"])
    return tab, pooled


def freeze():
    f = OUT / "thresholds.json"
    if f.exists():
        raise SystemExit(f"{f} exists; thresholds are frozen")
    th = thresholds()
    tab, pooled = power_table(th)
    g = pooled.get("per|B3|A", {"power": 0.0, "n": 0})
    out = {"rule": {"statistic": STAT, "tests": 4, "family_alpha": 0.01, "z_star": ZSTAR,
                    "threshold": "max over the test's nulls of (mean + z* sd) and of every null run",
                    "std_nulls": "M8.9's null runs (data/derived/keyless_b3/runs/null.*.jsonl, base config)"},
           "lam": lam(), "frozen_at": time.strftime("%Y-%m-%d %H:%M"), "tests": th, "power": tab, "pooled": pooled,
           "gate": {"rule": f"per-scorer power on period-spelled (channel A) B3-shaped controls >= {GATE}",
                    "power": g["power"], "n": g["n"], "met": bool(g["power"] >= GATE)}}
    f.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ("tests", "pooled", "gate")}, indent=1))


def summary():
    fz = json.loads((OUT / "thresholds.json").read_text())
    res = {"workstream": "M8.78", "hypothesis": "H296", "frozen": fz,
           "sources": json.loads((OUT / "channel_summary.json").read_text()),
           "selection": {k: v for k, v in json.loads((OUT / "rates.json").read_text()).items() if k == "cut"},
           "lam_tuning": json.loads((OUT / "lam.json").read_text())}
    res["selection"]["selected"] = [{k: r[k] for k in ("text_id", "title", "authors", "tokens", "variant_rate",
                                                         "lm_training")}
                                    for r in json.loads((OUT / "above_cut.json").read_text())]
    tg = load_runs("target")
    if tg:
        res["targets"] = [{k: r[k] for k in ("id", STAT, "k", "n", "text", "restart_agreement")} for r in tg]
    (ROOT / "results/period_spelling.json").write_text(json.dumps(res, indent=1))
    print("results/period_spelling.json written")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "freeze", "summary", "check"])
    ap.add_argument("phase", nargs="?")
    ap.add_argument("--worker", type=int, default=0)
    ap.add_argument("--nworkers", type=int, default=1)
    a = ap.parse_args()
    if a.cmd == "run":
        run_phase(a.phase, a.worker, a.nworkers)
    elif a.cmd == "freeze":
        freeze()
    elif a.cmd == "summary":
        summary()
    else:
        for shape in SHAPES:
            for kind in ("prose", "names"):
                c, p, K, chg = control(shape, kind, 0, "A")
                c0, p0, _, _ = control(shape, kind, 0, "clean")
                print(shape, kind, len(c), len(set(c.tolist())) / len(c), K, round(chg, 3),
                      int((p != p0).sum()), "".join(chr(97 + x) for x in p[:60]))
