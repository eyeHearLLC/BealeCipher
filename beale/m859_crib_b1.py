"""M8.59 (H277): Pilgrim's phrase as an anchor on Cipher 1, with a stronger solver.

M8.56 (beale/m856_crib_anchor.py) pinned "noesoonersedthandone" as the opening of B1 and B3 and asked whether
the keyless solver then reads the rest better than with a decoy anchor. On B3's shape the control power was 75%;
on B1's shape only 12.5%. This module repeats the B1 test with a stronger solver configuration (more screened
restarts, longer anneals), chosen on synthetic ciphers only (`pilot`), then frozen before the real B1 is scored.

Everything else follows M8.56: the pinned anneal (m856.solve_pinned), the statistic S (order-7 LM per letter at
positions 26..n-1 of the best restart), z against decoy anchors of held-out period prose, a threshold from the
pooled leave-one-out decoy z on control ciphers, and power from the true openings of control ciphers. One test
(B1 only), so the threshold is the 1 - 0.01 quantile.

Stages: pilot | build | run control|real --worker i --nworkers n | freeze | report
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import keyless_b3 as K  # noqa: E402
from beale import m856_crib_anchor as A  # noqa: E402

OUT = ROOT / "data/derived/crib_b1"
RUNS = OUT / "runs"
CRIB = A.CRIB
NPIN = A.NPIN
N_B1, KD_B1 = A.SHAPES["B1"]


def cfg(screen, keep, m4, m7, polish=3):
    c = A.cfg_base()
    c = json.loads(json.dumps(c))
    c["screen_restarts"], c["restarts"], c["polish"] = int(screen), int(keep), int(polish)
    c["stages"][0]["moves"], c["stages"][1]["moves"] = int(m4), int(m7)
    return c


PILOT_CONFIGS = {
    "base": cfg(32, 4, 2_000_000, 1_000_000),
    "x4": cfg(64, 8, 4_000_000, 2_000_000),
    "x12": cfg(128, 16, 6_000_000, 4_000_000),
}


def accuracy(text, plain, cipher):
    """Share of positions >= NPIN whose symbol is not pinned by the anchor that decode to the true letter."""
    pinned = set(int(x) for x in cipher[:NPIN])
    idx = [i for i in range(NPIN, len(cipher)) if int(cipher[i]) not in pinned]
    return float(np.mean([text[i] == plain[i] for i in idx]))


def pilot(worker, nworkers, n_ciphers=4):
    """Synthetic only: the M8.56 B1-shape control ciphers c0..c3, true anchor, three configurations."""
    OUT.mkdir(parents=True, exist_ok=True)
    spec = json.loads((A.OUT / "build.json").read_text())["shapes"]["B1"]["controls"][:n_ciphers]
    out = OUT / f"pilot.w{worker}.jsonl"
    done = set()
    for f in OUT.glob("pilot.w*.jsonl"):
        done |= {json.loads(x)["id"] for x in f.read_text().splitlines() if x.strip()}
    J = [(name, c) for name in PILOT_CONFIGS for c in spec]
    for j, (name, c) in enumerate(J):
        jid = f"{name}|{c['cid']}"
        if j % nworkers != worker or jid in done:
            continue
        cip = np.asarray(c["cipher"], np.int64)
        r = A.solve_pinned(cip, c["true"], seed=A._seed("m859|" + jid), cfg=PILOT_CONFIGS[name])
        acc = accuracy(r["text"], c["plain"], c["cipher"])
        rec = {"id": jid, "config": name, "cid": c["cid"], "S": r["S"], "acc": acc, "secs": r["secs"],
               "restart_agreement": r["restart_agreement"]}
        with out.open("a") as fh:
            fh.write(json.dumps(rec) + "\n")
        print(f"[{time.strftime('%H:%M:%S')}] {jid} acc={acc:.3f} S={r['S']:.4f} secs={r['secs']}", flush=True)


# ============================================================================================ main test
CHOSEN = None                 # pilot configuration used for the test; set from the pilot before `build`
N_CONTROL = 20                # fresh B1-shape control ciphers (new seeds; not the pilot's ciphers)
N_DECOY = 16                  # decoy anchors per cipher, control and real alike
ALPHA = 0.01                  # one test (B1)


def chosen_cfg():
    assert CHOSEN in PILOT_CONFIGS, "set CHOSEN from the pilot first"
    return PILOT_CONFIGS[CHOSEN]


def build():
    """Fresh control ciphers of B1's shape (seeds 'm859|...'), their true anchors, decoys; decoys for real B1."""
    OUT.mkdir(parents=True, exist_ok=True)
    RUNS.mkdir(exist_ok=True)
    ratio = round(KD_B1 / N_B1, 3)
    Kl, a = A.encoder(N_B1, ratio)
    ctl, i = [], 0
    while len(ctl) < N_CONTROL:
        rng = np.random.default_rng(A._seed(f"m859|B1|{i}"))
        i += 1
        p = K.plaintext(rng, N_B1, "prose")
        c = K.encode(rng, p, Kl, a)
        if abs(len(set(c.tolist())) / N_B1 - ratio) > 0.02 or len(set(c[:NPIN].tolist())) < NPIN:
            continue
        ctl.append({"cid": f"B1_m859_c{len(ctl)}", "cipher": c.tolist(), "plain": "".join(chr(97 + int(x)) for x in p),
                    "true": "".join(chr(97 + int(x)) for x in p[:NPIN]),
                    "decoys": A.decoy_anchors(np.random.default_rng(A._seed(f"m859|decoy|{len(ctl)}")), N_DECOY),
                    "distinct": len(set(c.tolist()))})
    spec = {"config": CHOSEN, "cfg": chosen_cfg(), "K": Kl, "alpha": a, "ratio": ratio, "controls": ctl,
            "real_decoys": A.decoy_anchors(np.random.default_rng(A._seed("m859|realdecoy|B1")), N_DECOY)}
    (OUT / "build.json").write_text(json.dumps(spec))
    print(CHOSEN, Kl, round(a, 2), len(ctl), "drawn from", i)


def jobs(stage):
    spec = json.loads((OUT / "build.json").read_text())
    J = []
    if stage == "control":
        for c in spec["controls"]:
            J.append({"id": f"{c['cid']}|true", "cid": c["cid"], "role": "true", "anchor": c["true"], "cipher": c["cipher"]})
            J += [{"id": f"{c['cid']}|d{d}", "cid": c["cid"], "role": "decoy", "anchor": x, "cipher": c["cipher"]}
                  for d, x in enumerate(c["decoys"])]
    elif stage == "real":
        assert (OUT / "frozen.json").exists(), "freeze first"
        b1 = A.ciphers()["B1"].tolist()
        J.append({"id": "B1|pilgrim", "cid": "B1", "role": "pilgrim", "anchor": CRIB, "cipher": b1})
        J += [{"id": f"B1|d{d}", "cid": "B1", "role": "decoy", "anchor": x, "cipher": b1}
              for d, x in enumerate(spec["real_decoys"])]
    return J


def load(stage):
    R = []
    for f in sorted(RUNS.glob(f"{stage}.w*.jsonl")):
        R += [json.loads(x) for x in f.read_text().splitlines() if x.strip()]
    return R


def run(stage, worker, nworkers):
    RUNS.mkdir(parents=True, exist_ok=True)
    spec = json.loads((OUT / "build.json").read_text())
    done = {r["id"] for r in load(stage)}
    out = RUNS / f"{stage}.w{worker}.jsonl"
    for j, job in enumerate(jobs(stage)):
        if j % nworkers != worker or job["id"] in done:
            continue
        r = A.solve_pinned(np.asarray(job["cipher"], np.int64), job["anchor"], seed=A._seed("m859|" + job["id"]),
                           cfg=spec["cfg"])
        rec = {k: job[k] for k in ("id", "cid", "role", "anchor")}
        rec["tag"] = "B1"
        rec.update(r)
        with out.open("a") as fh:
            fh.write(json.dumps(rec) + "\n")
        print(f"[{time.strftime('%H:%M:%S')}] {job['id']} S={r['S']:.4f} secs={r['secs']}", flush=True)


def freeze():
    spec = json.loads((OUT / "build.json").read_text())
    Z = A.zscores(load("control"))
    complete = [v for v in Z.values() if v["n_decoys"] == N_DECOY and v["z"] is not None]
    null = np.concatenate([v["loo"] for v in complete])
    thr = float(np.quantile(null, 1 - ALPHA))
    tz = np.array([v["z"] for v in complete])
    k = int((tz > thr).sum())
    power = k / len(tz)
    plain = {c["cid"]: (c["plain"], c["cipher"]) for c in spec["controls"]}
    acc = [accuracy(r["text"], *plain[r["cid"]]) for r in load("control") if r["role"] == "true"]
    fr = {"frozen_at": time.strftime("%Y-%m-%d %H:%M"), "alpha": ALPHA, "config": spec["config"], "cfg": spec["cfg"],
          "n_control": len(complete), "n_decoy": N_DECOY,
          "statistic": "S = order-7 LM per letter of the best decode at positions 26..n-1 (as M8.56)",
          "threshold_z": thr, "null_n": int(len(null)), "null_max": float(null.max()),
          "control_z": [round(float(x), 3) for x in tz], "power": power, "power_k": k,
          "power_ci95": A._wilson(k, len(tz)),
          "band_if_null": "closed" if power >= 0.8 else ("evidence against" if power >= 0.5 else "too weak to decide"),
          "control_accuracy_true_anchor": {"median": float(np.median(acc)), "min": float(min(acc)),
                                           "max": float(max(acc))}}
    (OUT / "frozen.json").write_text(json.dumps(fr, indent=1))
    print(json.dumps({k: v for k, v in fr.items() if k != "cfg"}, indent=1))


def report():
    fr = json.loads((OUT / "frozen.json").read_text())
    real = load("real")
    v = A.zscores(real)["B1"]
    p = [r for r in real if r["role"] == "pilgrim"][0]
    res = {"frozen": fr, "real": {"z": v["z"], "rank_p": v["rank_p"], "rank": int(round(v["rank_p"] * (1 + v["n_decoys"]))),
                                  "threshold_z": fr["threshold_z"], "passes": bool(v["z"] > fr["threshold_z"]),
                                  "S_pilgrim": v["S_main"], "S_decoy_mean": v["S_decoy_mean"], "n_decoys": v["n_decoys"],
                                  "restart_agreement": p["restart_agreement"], "text": p["text"],
                                  "band": "find candidate (A2+ needed)" if v["z"] > fr["threshold_z"] else fr["band_if_null"]},
           "secs_per_solve_median": float(np.median([r["secs"] for r in load("control") + real]))}
    (ROOT / "results/crib_b1.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: x for k, x in res["real"].items() if k != "text"}, indent=1))


def design_study():
    """Synthetic only. (1) pilot accuracy and time per configuration; (2) power of alternative statistics on
    M8.56's 16 B1-shape control ciphers (true anchor vs 24 decoys each, decodes already saved by M8.56), at
    alpha 0.01 and 0.005. Selection on the same ciphers flatters every row. Writes results/crib_b1.json."""
    import collections
    R = [json.loads(x) for f in sorted(OUT.glob("pilot.w*.jsonl")) for x in f.read_text().splitlines() if x.strip()]
    by = collections.defaultdict(list)
    for r in R:
        by[r["config"]].append(r)
    pilot_out = {k: {"cfg": {kk: PILOT_CONFIGS[k][kk] for kk in ("screen_restarts", "restarts", "polish")} |
                     {"moves": [st["moves"] for st in PILOT_CONFIGS[k]["stages"]]},
                     "acc": {r["cid"]: round(r["acc"], 3) for r in v}, "acc_mean": round(float(np.mean([r["acc"] for r in v])), 3),
                     "S": {r["cid"]: round(r["S"], 4) for r in v}, "secs_mean": round(float(np.mean([r["secs"] for r in v])), 1)}
                 for k, v in by.items()}
    M = K.lm()
    TB = K._TB(M)
    spec = json.loads((A.OUT / "build.json").read_text())["shapes"]["B1"]["controls"]
    ciph = {c["cid"]: np.asarray(c["cipher"], np.int64) for c in spec}

    def stats(r):
        c = ciph[r["cid"]]
        n = len(c)
        t = np.array([ord(x) - 97 for x in r["text"]], np.int64)
        pinned = set(int(x) for x in c[:NPIN])
        rec = [i for i in range(26, n) if int(c[i]) in pinned]
        o = {"S": r["S"], "J": r["J"], "restart_agreement": r["restart_agreement"]}
        for k in (2, 4, 7):
            pos = np.array(sorted({j for i in rec for j in range(i - k, i + k + 1) if 26 <= j < n}), np.int64)
            o[f"near_pinned_{k}"] = K._lm_sum(t, pos, len(pos), 7, TB) / len(pos)
        pos = np.array(sorted(set(range(26, n)) - {j for i in rec for j in range(i - 7, i + 8)}), np.int64)
        o["away_from_pinned_7"] = K._lm_sum(t, pos, len(pos), 7, TB) / len(pos)
        return o

    X = collections.defaultdict(list)
    for r in A.load("control"):
        if r["tag"] == "B1":
            X[r["cid"]].append((r["role"], stats(r)))
    st_out = {}
    for key in ("S", "J", "restart_agreement", "near_pinned_2", "near_pinned_4", "near_pinned_7", "away_from_pinned_7"):
        null, tz = [], []
        for cid, L in X.items():
            d = np.array([s[key] for ro, s in L if ro == "decoy"])
            tr = [s[key] for ro, s in L if ro == "true"][0]
            for i in range(len(d)):
                o = np.delete(d, i)
                null.append((d[i] - o.mean()) / o.std(ddof=1))
            tz.append((tr - d.mean()) / d.std(ddof=1))
        null, tz = np.array(null), np.array(tz)
        st_out[key] = {"median_true_z": round(float(np.median(tz)), 2),
                       **{f"alpha_{a}": {"threshold_z": round(float(np.quantile(null, 1 - a)), 2),
                                         "power": f"{int((tz > np.quantile(null, 1 - a)).sum())}/{len(tz)}"}
                          for a in (0.01, 0.005)}}
    res = {"pilot_configs_true_anchor_4_ciphers": pilot_out, "statistics_on_m856_b1_controls": st_out,
           "m856_b1_pilgrim_z": 1.22, "real_b1_scored": False}
    (ROOT / "results/crib_b1.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["pilot", "design_study", "build", "run", "freeze", "report"])
    ap.add_argument("which", nargs="?")
    ap.add_argument("--worker", type=int, default=0)
    ap.add_argument("--nworkers", type=int, default=1)
    a = ap.parse_args()
    if a.stage == "pilot":
        pilot(a.worker, a.nworkers)
    elif a.stage == "design_study":
        design_study()
    elif a.stage == "build":
        build()
    elif a.stage == "run":
        run(a.which, a.worker, a.nworkers)
    elif a.stage == "freeze":
        freeze()
    else:
        report()
