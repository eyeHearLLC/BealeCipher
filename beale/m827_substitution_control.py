"""M8.27 (ledger H014): planted control and family-wise threshold for M5's simple-substitution layer.

M5 (beale/m5_doi_variants.py) swept 69 extraction variants of Beale's DoI numbering over B1 and B3 and
ran a simple-substitution annealer (`mono_best`: 3 restarts x 400,000 iterations; it allows many-to-one
maps, so it overfits) on every intermediate text. M5 had no planted control for that layer. This module
supplies it, importing M5's functions unchanged.

Statistic: the best mono_best quadgram score over the 69 variants (the same maximum M5 reports).

Tasks (each is one 69-variant sweep, one JSON file, resumable):
    null   an order-shuffled copy of the target
    plant  English plaintext (held out of the n-gram training set) put through a random permutation
           of the alphabet and encoded with numbers of one random variant, at the target's length,
           number range and out-of-range rate.

Commands (run as .venv/bin/python -m beale.m827_substitution_control <cmd>):
    time                      time one mono_best solve and one sweep
    worker K NWORKERS         run tasks k, k+NWORKERS, ... (skips finished ones; log: run.log)
    status                    count finished tasks
    freeze [main|b1p2]        compute thresholds and power from nulls and plants ONLY, write frozen.json
    real [main|b1p2]          (after freeze, and only then) compare M5's real best scores
    report                    write results/substitution_control.{md,json}
"""
import hashlib
import json
import math
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

os.environ.setdefault("NUMBA_NUM_THREADS", "2")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import m5_doi_variants as M  # noqa: E402
from beale import stats as S  # noqa: E402
from beale.ngram import strip_gutenberg  # noqa: E402

SMOKE = os.environ.get("M827_SMOKE") == "1"
OUT = ROOT / "data/derived/substitution_control" / ("smoke" if SMOKE else "")
TASKS = OUT / "tasks"
LOG = OUT / "run.log"
FROZEN = OUT / "frozen.json"
RES_JSON = ROOT / "results/substitution_control.json"
RES_MD = ROOT / "results/substitution_control.md"
ALPHA = 0.01

# Design constants, fixed before any task ran.
# Sizing revised 2026-12-05 22:25, before any threshold was frozen: machine load (other workstreams, load average
# about 40) slowed one sweep from 40 s to 160-180 s, so the planned 150 nulls + 80 plants per target became
# 100 nulls + 40 plants (the minimum of the brief; k = 1, threshold = the null maximum, p = 1/101).
N_NULL = {"B1": 100, "B3": 100, "B1p2": 100}
N_PLANT = {"B1": 40, "B3": 40, "B1p2": 30}
MIN_PLAIN_QUAD = -4.6   # a plant's plaintext must read as ordinary English to the n-gram model (B2 plaintext: -4.15)
if SMOKE:
    N_NULL = {"B1": 2, "B3": 2, "B1p2": 2}
    N_PLANT = {"B1": 2, "B3": 2, "B1p2": 2}
TARGETS = ["B1", "B3", "B1p2"]          # B1p2 = B1[206:], an extension beyond M5's coverage
KIND_CODE = {"null": 1, "plant": 2}
TGT_CODE = {"B1": 1, "B3": 2, "B1p2": 3}
FIRST_GROUP = {"first", "first_wrap", "first_drop_big"}   # identical for in-range numbers
NKEY = M.NKEY

_C = S.load_ciphers()


def cipher(target):
    if target == "B1p2":
        return list(_C["B1"][206:])
    return list(_C[target])


def log(msg):
    OUT.mkdir(parents=True, exist_ok=True)
    line = f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} {msg}"
    with open(LOG, "a") as f:
        f.write(line + "\n")
    print(line, flush=True)


# ------------------------------------------------------------------ held-out English
_HELD = None


def heldout():
    """Word streams of data/corpus/keys texts that are not in the n-gram training set
    (data/corpus/gutenberg) and are not the Declaration, Constitution or other documents tested elsewhere
    (the exclusion rule of beale/m816_common.heldout_words plus pg100, the verse of the complete
    Shakespeare with its speaker tags; re-implemented here so that this module
    writes nothing outside its own folder)."""
    global _HELD
    if _HELD is None:
        train = {p.name for p in (ROOT / "data/corpus/gutenberg").glob("pg*.txt")}
        skip = train | {"pg1.txt", "pg2.txt", "pg5.txt", "pg16780.txt",
                        "pg100.txt", "pg1279.txt"}   # complete Shakespeare and a play: speaker tags, verse
        out = {}
        for f in sorted((ROOT / "data/corpus/keys").glob("pg*.txt")):
            if f.name in skip:
                continue
            w = re.findall(r"[a-z]+", strip_gutenberg(f.read_text(errors="ignore")).lower())
            if len(w) >= 20_000:
                out[f.name] = w[400:-400]
        _HELD = out
    return _HELD


def english_letters(rng, n):
    """n consecutive letters (indices) from a random held-out passage; returns (letters, source file)."""
    h = heldout()
    names = sorted(h)
    wts = np.array([len(h[k]) for k in names], float)
    name = names[rng.choice(len(names), p=wts / wts.sum())]
    ws = h[name]
    s = int(rng.integers(0, len(ws) - n))
    txt, tot = [], 0
    while tot < n:
        txt.append(ws[s])
        tot += len(ws[s])
        s += 1
    return np.frombuffer("".join(txt)[:n].encode(), np.uint8).astype(np.int64) - 97, name


# ------------------------------------------------------------------ sweep (M5's, with a solve cache)
def sweep(c, seed):
    """{variant: (score, text60)} over M5's 69 variants; identical intermediate texts are solved once
    (mono_best is deterministic for a given text and seed, so this only saves time)."""
    inter, cache = {}, {}
    res = {}
    for name, t in M.extractions(c):
        tv = t[t >= 0]
        if len(tv) < 50:
            continue
        inter[name] = tv
        key = hashlib.md5(tv.tobytes()).hexdigest()
        if key not in cache:
            cache[key] = M.mono_best(t, seed)
        res[name] = (float(cache[key][0]), cache[key][1])
    return res, inter


def variant_names():
    return [n for n, _ in M.extractions(np.arange(1, 50))]


def tables(maxn):
    """tab[variant][n-1] = letter index (or -1) for n = 1..maxn (maxn <= NKEY)."""
    c = np.arange(1, maxn + 1)
    return {name: np.asarray(t) for name, t in M.extractions(c)}


# ------------------------------------------------------------------ one task
def make_plant(target, rng):
    c = cipher(target)
    n = len(c)
    a = np.asarray(c)
    inr = a[a <= NKEY]
    out_vals = a[a > NKEY]
    maxn = int(inr.max())
    n_out = len(out_vals)
    names = variant_names()
    v = names[int(rng.integers(len(names)))]
    tab = tables(maxn)[v]
    while True:     # redraw (passage and permutation) until the plaintext that is actually encoded reads as English
        sigma = rng.permutation(26)
        cand = {q: np.where(tab == q)[0] + 1 for q in range(26)}
        letters, src = english_letters(rng, 2 * n)       # surplus: unencodable letters are skipped
        plain, nums, skipped = [], [], 0
        for p in letters:
            cs = cand[int(sigma[p])]
            if len(cs) == 0:
                skipped += 1
                continue
            plain.append(int(p))
            nums.append(int(rng.choice(cs)))
            if len(plain) == n:
                break
        if len(plain) == n and M.NG.score("".join(chr(97 + x) for x in plain)) >= MIN_PLAIN_QUAD:
            break
    pos = []
    if n_out:
        pos = rng.choice(n, size=n_out, replace=False)
        for ps in pos:
            nums[int(ps)] = int(rng.choice(out_vals))
    plain_text = "".join(chr(97 + p) for p in plain)
    return nums, {"variant": v, "sigma": [int(x) for x in sigma], "source": src, "skipped_letters": skipped,
                  "n_out": n_out, "out_positions": [int(x) for x in pos], "maxn": maxn,
                  "plain_quad": float(M.NG.score(plain_text)), "plain_head": plain_text[:60]}


def run_task(kind, target, idx):
    f = TASKS / f"{kind}_{target}_{idx:04d}.json"
    if f.exists():
        return
    rng = np.random.default_rng(np.random.SeedSequence([827, KIND_CODE[kind], TGT_CODE[target], idx]))
    t0 = time.time()
    rec = {"kind": kind, "target": target, "idx": idx}
    if kind == "null":
        c = [int(x) for x in rng.permutation(cipher(target))]
        meta = {}
    else:
        c, meta = make_plant(target, rng)
    res, inter = sweep(c, seed=idx)
    rec["scores"] = {k: v[0] for k, v in res.items()}
    best = max(res, key=lambda k: res[k][0])
    rec["best_variant"], rec["best_score"], rec["best_text"] = best, res[best][0], res[best][1]
    if kind == "plant":
        v = meta["variant"]
        eq = [k for k in inter
              if np.array_equal(inter[k], inter[v]) or (k in FIRST_GROUP and v in FIRST_GROUP)]
        rec["planted"] = meta
        rec["equivalent"] = eq
        rec["planted_score"] = rec["scores"][v]
        non = [rec["scores"][k] for k in rec["scores"] if k not in eq]
        rec["best_nonequivalent"] = max(non)
    rec["seconds"] = round(time.time() - t0, 1)
    TASKS.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(rec))
    tmp.rename(f)
    log(f"done {kind} {target} {idx} best={rec['best_score']:.3f} ({rec['best_variant']}) {rec['seconds']}s"
        + (f" planted={rec['planted_score']:.3f} plain={meta['plain_quad']:.3f}" if kind == "plant" else ""))


def task_list():
    """Order: main-target nulls and plants interleaved by target, then the B1 part 2 extension."""
    lst = []
    for kind, counts in (("null", N_NULL), ("plant", N_PLANT)):
        for i in range(max(counts["B1"], counts["B3"])):
            for t in ("B1", "B3"):
                if i < counts[t]:
                    lst.append((kind, t, i))
    for kind, counts in (("null", N_NULL), ("plant", N_PLANT)):
        for i in range(counts["B1p2"]):
            lst.append((kind, "B1p2", i))
    return lst


def worker(k, nw):
    log(f"worker {k}/{nw} start (NUMBA_NUM_THREADS={os.environ.get('NUMBA_NUM_THREADS')})")
    lst = task_list()
    for i, (kind, t, idx) in enumerate(lst):
        if i % nw == k:
            run_task(kind, t, idx)
    log(f"worker {k}/{nw} finished its share")


# ------------------------------------------------------------------ analysis
def load_tasks():
    out = {}
    for f in sorted(TASKS.glob("*.json")):
        r = json.loads(f.read_text())
        out.setdefault((r["kind"], r["target"]), []).append(r)
    return out


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def band(power):
    return "closed" if power >= 0.8 else ("evidence against" if power >= 0.5 else "too weak to decide")


def threshold(maxes, alpha=ALPHA):
    """Exact-rank family-wise threshold: with N null maxima, a real maximum strictly above the k-th
    largest has permutation p <= k/(N+1); k = floor(alpha (N+1)), at least 1 (and then p = 1/(N+1))."""
    s = np.sort(np.asarray(maxes))[::-1]
    N = len(s)
    k = max(1, int(math.floor(alpha * (N + 1))))
    return {"N": N, "rank_k": k, "threshold": float(s[k - 1]), "p_at_threshold": k / (N + 1),
            "null_max": float(s[0]), "null_mean": float(s.mean()), "null_sd": float(s.std(ddof=1)),
            "null_q50": float(np.quantile(s, 0.5)), "null_q99_interpolated": float(np.quantile(s, 0.99)),
            "gumbel_q99": gumbel_q(s, 0.99), "normal_q99": float(s.mean() + 2.3263 * s.std(ddof=1))}


def gumbel_q(s, q):
    """99th percentile of a Gumbel (max-type) fit by moments: a smooth cross-check on the rank threshold."""
    beta = s.std(ddof=1) * math.sqrt(6) / math.pi
    mu = s.mean() - 0.5772156649 * beta
    return float(mu - beta * math.log(-math.log(q)))


def power_table(tasks, thr):
    rows = {}
    for t in thr:
        pl = tasks.get(("plant", t), [])
        n = len(pl)
        if n == 0:
            continue
        thr_t = thr[t]["threshold"]
        found = [p for p in pl if p["best_variant"] in p["equivalent"] and p["best_score"] > thr_t]
        any_ex = [p for p in pl if p["best_score"] > thr_t]
        pl_ex = [p for p in pl if p["planted_score"] > thr_t]
        wrong = [p for p in pl if p["best_nonequivalent"] > thr_t]
        right_var = [p for p in pl if p["best_variant"] in p["equivalent"]]
        r = {"R": n, "found": len(found), "power": len(found) / n, "power_ci95": wilson(len(found), n),
             "detected_any_variant": len(any_ex), "detected_any_frac": len(any_ex) / n,
             "planted_variant_exceeds": len(pl_ex), "best_is_planted_class": len(right_var),
             "wrong_variant_exceeds": len(wrong), "wrong_variant_exceeds_frac": len(wrong) / n,
             "wrong_variant_ci95": wilson(len(wrong), n),
             "planted_score_mean": float(np.mean([p["planted_score"] for p in pl])),
             "planted_score_min": float(min(p["planted_score"] for p in pl)),
             "plain_quad_mean": float(np.mean([p["planted"]["plain_quad"] for p in pl])),
             "nonequiv_best_mean": float(np.mean([p["best_nonequivalent"] for p in pl])),
             "skipped_letters_mean": float(np.mean([p["planted"]["skipped_letters"] for p in pl])),
             "band": band(len(found) / n)}
        by = {}
        for p in pl:
            by.setdefault(p["planted"]["variant"], []).append(p["best_variant"] in p["equivalent"]
                                                              and p["best_score"] > thr_t)
        r["by_variant_found_total"] = {v: [int(sum(x)), len(x)] for v, x in sorted(by.items())}
        r["misses"] = [{"idx": p["idx"], "variant": p["planted"]["variant"], "planted_score": p["planted_score"],
                        "best_variant": p["best_variant"], "best_score": p["best_score"],
                        "plain_quad": p["planted"]["plain_quad"]}
                       for p in pl if not (p["best_variant"] in p["equivalent"] and p["best_score"] > thr_t)]
        rows[t] = r
    return rows


GROUPS = {"main": (["B1", "B3"], FROZEN), "b1p2": (["B1p2"], OUT / "frozen_B1p2.json")}


def freeze(group="main"):
    targets, fpath = GROUPS[group]
    if fpath.exists():
        sys.exit(f"{fpath.name} already exists; the threshold is not recomputed (record a dated deviation instead)")
    tasks = load_tasks()
    thr, null_info = {}, {}
    for t in targets:
        nl = tasks.get(("null", t), [])
        if len(nl) < N_NULL[t] or len(tasks.get(("plant", t), [])) < N_PLANT[t]:
            print(f"{t}: incomplete ({len(nl)} nulls, {len(tasks.get(('plant', t), []))} plants); skipped")
            continue
        thr[t] = threshold([r["best_score"] for r in nl])
        by = {}
        for r in nl:
            by[r["best_variant"]] = by.get(r["best_variant"], 0) + 1
        thr[t]["null_winners_top"] = dict(sorted(by.items(), key=lambda kv: -kv[1])[:8])
    pw = power_table(tasks, thr)
    pw = {t: v for t, v in pw.items() if t in thr}
    out = {"group": group, "frozen_utc": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
           "frozen_local": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
           "alpha_family_wise": ALPHA, "statistic": "max over 69 variants of mono_best quadgram score",
           "mono_best": "3 restarts x 400,000 iterations, lam=1.0, beta=0, t0=0.03 (M5, unchanged)",
           "threshold": thr, "power": pw, "N_null": N_NULL, "R_plant": N_PLANT,
           "real_ciphers_scored_before_this_file": False,
           "note": "Computed from null and planted sweeps only. M5's real best scores were NOT read by this step."}
    fpath.write_text(json.dumps(out, indent=1))
    print(json.dumps({t: {"thr": thr[t]["threshold"], "k": thr[t]["rank_k"], "N": thr[t]["N"],
                          "power": pw[t]["power"], "ci": pw[t]["power_ci95"]} for t in thr}, indent=1))


def real(group="main"):
    """After the group's freeze: M5's real best scores (main group) and a reproduction of the real sweep
    (seed 0, as M5). The b1p2 group has no M5 values (M5 never ran B1 part 2), so only the fresh sweep."""
    targets, fpath = GROUPS[group]
    if not fpath.exists():
        sys.exit(f"no {fpath.name}: refusing to score the real ciphers before the threshold is frozen")
    fz = json.loads(fpath.read_text())
    out = {"group": group, "scored_utc": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"), "targets": {}}
    for t in targets:
        if t == "B1p2":
            continue
        m5 = json.loads((ROOT / f"results/M5_{t}.json").read_text())
        mono = m5["per_layer"]["mono_substitution"]
        allr = {k: v["mono_substitution"][0] for k, v in m5["all_real"].items()}
        best_v = max(allr, key=allr.get)
        thr = fz["threshold"][t]
        nulls = np.array([r["best_score"] for r in load_tasks()[("null", t)]])
        rank = int((nulls >= mono["best_real"]).sum()) + 1
        out["targets"][t] = {"m5_best_real": mono["best_real"], "m5_variant": mono["extraction"],
                             "max_over_variants_from_all_real": allr[best_v], "variant_from_all_real": best_v,
                             "threshold": thr["threshold"], "exceeds_threshold": bool(mono["best_real"] > thr["threshold"]),
                             "margin": mono["best_real"] - thr["threshold"],
                             "null_mean": thr["null_mean"], "null_sd": thr["null_sd"],
                             "z_vs_new_null": (mono["best_real"] - thr["null_mean"]) / thr["null_sd"],
                             "m5_z_n10": mono["z"], "p_rank": rank / (len(nulls) + 1), "n_null": len(nulls),
                             "n_variants_scored": len(allr)}
    for t in targets:
        res, _ = sweep(cipher(t), seed=0)
        sc = {k: v[0] for k, v in res.items()}
        b = max(sc, key=sc.get)
        nulls = np.array([r["best_score"] for r in load_tasks()[("null", t)]])
        out.setdefault("reproduction", {})[t] = {
            "best_score": sc[b], "best_variant": b, "threshold": fz["threshold"][t]["threshold"],
            "exceeds_threshold": bool(sc[b] > fz["threshold"][t]["threshold"]), "text": res[b][1],
            "z_vs_null": (sc[b] - fz["threshold"][t]["null_mean"]) / fz["threshold"][t]["null_sd"],
            "p_rank": (int((nulls >= sc[b]).sum()) + 1) / (len(nulls) + 1),
            "top5": sorted(sc.items(), key=lambda kv: -kv[1])[:5]}
        log(f"real {t} reproduction best {sc[b]:.3f} {b}")
    (OUT / ("real.json" if group == "main" else f"real_{group}.json")).write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def report():
    """Numbers for results/substitution_control.json; the prose of the .md is written by hand from them."""
    fz = {"main": json.loads(FROZEN.read_text())}
    rl = {"main": json.loads((OUT / "real.json").read_text())}
    if (OUT / "frozen_B1p2.json").exists():
        fz["b1p2"] = json.loads((OUT / "frozen_B1p2.json").read_text())
    if (OUT / "real_b1p2.json").exists():
        rl["b1p2"] = json.loads((OUT / "real_b1p2.json").read_text())
    tasks = load_tasks()
    diff = OUT / "m5_diff.json"
    out = {"m5_vs_fresh_sweep": json.loads(diff.read_text()) if diff.exists() else None,
           "n_tasks": {f"{k[0]}_{k[1]}": len(v) for k, v in sorted(tasks.items())},
           "task_seconds_mean": float(np.mean([r["seconds"] for v in tasks.values() for r in v])),
           "frozen": fz, "real": rl, "null_best_scores": {t: sorted(r["best_score"] for r in tasks[("null", t)])
                                                           for t in TARGETS if ("null", t) in tasks}}
    RES_JSON.write_text(json.dumps(out, indent=1))
    print("wrote", RES_JSON)


def status():
    tasks = load_tasks()
    for t in TARGETS:
        print(t, "null", len(tasks.get(("null", t), [])), "/", N_NULL[t],
              "plant", len(tasks.get(("plant", t), [])), "/", N_PLANT[t])


def timing():
    c = _C["B1"]
    t0 = time.time()
    M.mono_best(next(iter(M.extractions(c)))[1], 0)
    print("compile+solve", time.time() - t0)
    t0 = time.time()
    r, _ = sweep(c, 0)
    print("sweep", time.time() - t0, max(v[0] for v in r.values()))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "worker":
        worker(int(sys.argv[2]), int(sys.argv[3]))
    elif cmd == "status":
        status()
    elif cmd == "freeze":
        freeze(sys.argv[2] if len(sys.argv) > 2 else "main")
    elif cmd == "report":
        report()
    elif cmd == "real":
        real(sys.argv[2] if len(sys.argv) > 2 else "main")
    elif cmd == "time":
        timing()
    elif cmd == "heldout":
        print({k: len(v) for k, v in heldout().items()})
    else:
        sys.exit(__doc__)
