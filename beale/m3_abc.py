"""M3: ABC model choice between genuine-encoder and hoax generators.

    .venv/bin/python -m beale.m3_abc build   # simulate reference tables (parallel)
    .venv/bin/python -m beale.m3_abc analyze # model posteriors, predictive checks, confusion matrix
"""
import json
import os
import sys

from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import m3_models as M  # noqa: E402
from beale import stats as S  # noqa: E402

N_PER_MODEL = int(os.environ.get("M3_N", 20000))
TARGETS = {"B1": (520, 3000), "B2": (763, 1312), "B3": (618, 1312)}  # (length, max key words in priors)
REF = ROOT / "data/derived/m3_ref_{}.npz"


def _chunk(args):
    model, n, top, seed, count = args
    rng = np.random.default_rng(seed)
    X, P = [], []
    for _ in range(count):
        p = M.PRIORS[model](rng, top)
        c = M.SIMS[model](rng, n, p)
        if len(c) < n * 0.9:
            continue
        X.append(M.stat_vector(c))
        P.append(json.dumps(p))
    return model, X, P


CHUNKS = ROOT / "data/derived/m3_chunks"
WORKERS = 9


def worker(k):
    """Worker k of WORKERS: simulates its share for every target and model (run as a process)."""
    CHUNKS.mkdir(parents=True, exist_ok=True)
    per = N_PER_MODEL // WORKERS + 1
    for ti, (tgt, (n, top)) in enumerate(TARGETS.items()):
        for mi, model in enumerate(M.SIMS):
            _, X, P = _chunk((model, n, top, 10_000 * mi + 100 * ti + k, per))
            np.savez_compressed(CHUNKS / f"{tgt}_{model}_{k}.npz", X=np.array(X), P=np.array(P))


def merge():
    for tgt in TARGETS:
        X, labels, params = [], [], []
        for model in M.SIMS:
            found = len(list(CHUNKS.glob(f"{tgt}_{model}_*.npz")))
            if found != WORKERS:
                # A worker that dies leaves its cells without a chunk; do not merge a short table in silence.
                raise SystemExit(f"m3_abc merge: {tgt} {model} has {found} of {WORKERS} chunks; rerun the missing worker(s)")
            for f in sorted(CHUNKS.glob(f"{tgt}_{model}_*.npz")):
                d = np.load(f)
                X.append(d["X"])
                labels += [model] * len(d["X"])
                params += list(d["P"])
        X = np.nan_to_num(np.concatenate(X), nan=0.0)
        np.savez_compressed(str(REF).format(tgt), X=X, labels=np.array(labels), params=np.array(params))
        print(tgt, X.shape, {m: labels.count(m) for m in M.SIMS})


def build():
    """Single-process fallback; prefer `beale/m3_build.sh` (parallel workers)."""
    for k in range(WORKERS):
        worker(k)
    merge()


def _scale(X):
    med = np.median(X, 0)
    mad = np.median(np.abs(X - med), 0) * 1.4826
    return np.where(mad > 0, mad, X.std(0) + 1e-9)


def abc(X, labels, obs, eps=0.0025, cols=None):
    cols = np.arange(X.shape[1]) if cols is None else np.asarray(cols)
    sc = _scale(X[:, cols])
    d = np.sqrt((((X[:, cols] - obs[cols]) / sc) ** 2).sum(1))
    k = max(20, int(len(d) * eps))
    idx = np.argsort(d)[:k]
    models = list(M.SIMS)
    counts = {m: int((labels[idx] == m).sum()) for m in models}
    nearest = {m: float(d[labels == m].min()) for m in models}
    return counts, nearest, idx, d


def analyze():
    obs_all = {k: M.stat_vector(v) for k, v in S.load_ciphers().items()}
    out = {"stat_names": M.STAT_NAMES}
    key_free = [i for i, s in enumerate(M.STAT_NAMES) if s != "next_occ_doi"]
    for tgt in TARGETS:
        f = np.load(str(REF).format(tgt))
        X, labels, params = f["X"], f["labels"], f["params"]
        obs = obs_all[tgt]
        res = {}
        for lab, cols in (("all_stats", None), ("key_free", key_free)):
            counts, nearest, idx, d = abc(X, labels, obs, cols=cols)
            tot = sum(counts.values())
            post = {m: counts[m] / tot for m in counts}
            # posterior predictive: z of observed vs accepted sims of the best model
            best = max(counts, key=counts.get)
            acc = idx[labels[idx] == best]
            Z = {}
            if len(acc) >= 5:
                mu, sd = X[acc].mean(0), X[acc].std(0) + 1e-9
                Z = {s: round(float((obs[i] - mu[i]) / sd[i]), 2) for i, s in enumerate(M.STAT_NAMES)}
            # per-model: best achievable fit = distance of nearest sim, and z on each stat for its 50 nearest
            per_model = {}
            for m in M.SIMS:
                mi = np.where(labels == m)[0]
                near = mi[np.argsort(d[mi])[:50]]
                mu, sd = X[near].mean(0), X[near].std(0) + 1e-9
                per_model[m] = {"nearest_distance": round(nearest[m], 2),
                                "worst_stats_of_50_nearest": sorted(
                                    ((s, round(float((obs[i] - mu[i]) / sd[i]), 1)) for i, s in enumerate(M.STAT_NAMES)),
                                    key=lambda t: -abs(t[1]))[:4],
                                "params_of_5_nearest": [json.loads(p) for p in params[near[:5]]]}
            res[lab] = {"accepted": counts, "posterior": post, "best_model": best,
                        "best_model_predictive_z": Z, "per_model": per_model}
        # confusion matrix: leave-one-out on 100 random sims per model
        rng = np.random.default_rng(0)
        conf = {}
        for m in M.SIMS:
            mi = np.where(labels == m)[0]
            picks = rng.choice(mi, 100, replace=False)
            row = {k: 0 for k in M.SIMS}
            for j in picks:
                mask = np.ones(len(X), bool)
                mask[j] = False
                counts, *_ = abc(X[mask], labels[mask], X[j])
                row[max(counts, key=counts.get)] += 1
            conf[m] = row
        res["confusion_matrix_true_rows"] = conf
        out[tgt] = res
        print(f"\n===== {tgt} =====")
        for lab in ("all_stats", "key_free"):
            r = res[lab]
            print(f" [{lab}] posterior:", {k: round(v, 3) for k, v in r["posterior"].items()}, " best:", r["best_model"])
            for m, pm in r["per_model"].items():
                print(f"    {m:8s} nearest d={pm['nearest_distance']:6.2f}  worst-fit stats {pm['worst_stats_of_50_nearest']}")
            print("    best-model predictive z:", r["best_model_predictive_z"])
        print(" confusion (rows=true):", conf)
    (ROOT / "results/M3_abc.json").write_text(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "worker":
        worker(int(sys.argv[2]))
    else:
        {"build": build, "merge": merge, "analyze": analyze}[cmd]()
