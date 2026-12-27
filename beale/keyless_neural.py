"""M8.9 / H171: does a neural character language model, used as the scorer, read B3?

CPU, small scale (no downloads; MLX/Metal is not visible inside the command sandbox, and the M8.15 GPU parity
gate has not been passed, so the GPU version is designed but not run here).

Model ("NPLM"): a fixed-context neural letter model, Bengio-style. The previous C = 20 letters (a start-of-text
pad below position 0) -> 16-dim embeddings -> 320 -> ReLU 512 -> ReLU 256 -> softmax over 26 letters. Trained
with Adam on random windows of the same pre-1890 training stream as the n-gram model (beale/keyless_lm.py
chunks; the held-out books are never seen). Hand-written backprop in numpy (float32). The fixed context makes
a letter change affect only the next C positions, so annealing needs only local re-scoring, and every candidate
change of one symbol can be scored in one batched forward pass (the shape a GPU port would batch further).

Solver (H171): the frozen n-gram solver (keyless_b3, screen32) gives its final restart maps; each is refined by
heat-bath annealing under
    J_N = neural LM log-likelihood (positions t >= 6) + CRP + ADJ      (CRP, ADJ as in keyless_b3)
For a random symbol, J_N is evaluated for all 26 letters at once and a letter drawn with P ~ exp(dJ / T),
T falling linearly to 0 over the sweeps; then greedy sweeps to a local optimum. The answer is the best J_N.

    NUMBA_NUM_THREADS=2 VECLIB_MAXIMUM_THREADS=2 .venv/bin/python -m beale.keyless_neural train
    ... -m beale.keyless_neural check          held-out bits per letter, vs the n-gram orders
    ... -m beale.keyless_neural run <phase>    phases: n_b2, n_ident, n_curve, n_power, n_null, n_target
Outputs: data/derived/keyless_b3/neural/ (weights, runs/*.jsonl).
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import keyless_b3 as K  # noqa: E402
from beale import stats as S  # noqa: E402
from beale.keyless_lm import CHUNKS, heldout_books  # noqa: E402

NDIR = K.OUT / "neural"
CTX, EMB, H1, H2 = 20, 16, 512, 256
PAD = 26


# ============================================================================================ model
class NPLM:
    def __init__(self, seed=0):
        r = np.random.default_rng(seed)
        D = CTX * EMB
        self.p = {"E": (r.standard_normal((27, EMB)) * 0.1).astype(np.float32),
                  "W1": (r.standard_normal((D, H1)) * math.sqrt(2 / D)).astype(np.float32),
                  "b1": np.zeros(H1, np.float32),
                  "W2": (r.standard_normal((H1, H2)) * math.sqrt(2 / H1)).astype(np.float32),
                  "b2": np.zeros(H2, np.float32),
                  "W3": (r.standard_normal((H2, 26)) * math.sqrt(1 / H2)).astype(np.float32),
                  "b3": np.zeros(26, np.float32)}

    def forward(self, ctx):
        """ctx (B, CTX) int -> log-probabilities (B, 26), plus the cache for backprop."""
        p = self.p
        x = p["E"][ctx].reshape(len(ctx), -1)
        a1 = x @ p["W1"] + p["b1"]
        h1 = np.maximum(a1, 0)
        a2 = h1 @ p["W2"] + p["b2"]
        h2 = np.maximum(a2, 0)
        z = h2 @ p["W3"] + p["b3"]
        z = z - z.max(1, keepdims=True)
        lp = z - np.log(np.exp(z).sum(1, keepdims=True))
        return lp, (ctx, x, h1, h2)

    def grads(self, ctx, y):
        lp, (ctx, x, h1, h2) = self.forward(ctx)
        B = len(y)
        loss = -float(lp[np.arange(B), y].mean())
        p = self.p
        dz = np.exp(lp)
        dz[np.arange(B), y] -= 1
        dz /= B
        g = {"W3": h2.T @ dz, "b3": dz.sum(0)}
        dh2 = (dz @ p["W3"].T) * (h2 > 0)
        g["W2"], g["b2"] = h1.T @ dh2, dh2.sum(0)
        dh1 = (dh2 @ p["W2"].T) * (h1 > 0)
        g["W1"], g["b1"] = x.T @ dh1, dh1.sum(0)
        dx = (dh1 @ p["W1"].T).reshape(B * CTX, EMB)
        idx = ctx.ravel()
        g["E"] = np.stack([np.bincount(idx, weights=dx[:, e], minlength=27) for e in range(EMB)], 1).astype(np.float32)
        return loss, g

    def save(self, f):
        np.savez(f, **self.p)

    @classmethod
    def load(cls, f):
        m = cls()
        d = np.load(f)
        m.p = {k: d[k] for k in d.files}
        return m


def contexts(a, pos):
    """Context windows (len(pos), CTX) of the letters before each position (PAD below index 0)."""
    off = np.arange(-CTX, 0)
    idx = pos[:, None] + off[None, :]
    out = np.where(idx >= 0, a[np.clip(idx, 0, None)], PAD)
    return out.astype(np.int64)


def text_logprob(model, a, start=6):
    pos = np.arange(start, len(a))
    if len(pos) == 0:
        return np.zeros(0)
    lp, _ = model.forward(contexts(a, pos))
    return lp[np.arange(len(pos)), a[pos]]


# ============================================================================================ training
def train(steps=100_000, batch=1024, lr=2e-3, n_chunks=6, seed=0):
    NDIR.mkdir(parents=True, exist_ok=True)
    files = sorted(CHUNKS.glob("*.train2.u8"))[:n_chunks // 2] + sorted(CHUNKS.glob("*.train1.u8"))[:n_chunks // 2]
    data = np.concatenate([np.fromfile(f, np.uint8) for f in files])  # uint8 (1 byte per letter)
    rng = np.random.default_rng(seed)
    m = NPLM(seed)
    mom = {k: np.zeros_like(v) for k, v in m.p.items()}
    vel = {k: np.zeros_like(v) for k, v in m.p.items()}
    b1, b2, eps = 0.9, 0.999, 1e-8
    log = []
    t0 = time.time()
    ema = None
    for it in range(1, steps + 1):
        pos = rng.integers(CTX, len(data), batch)
        loss, g = m.grads(contexts(data, pos), data[pos].astype(np.int64))
        ema = loss if ema is None else 0.98 * ema + 0.02 * loss
        a = lr * (0.5 * (1 + math.cos(math.pi * it / steps)))  # cosine decay
        for k in m.p:
            mom[k] = b1 * mom[k] + (1 - b1) * g[k]
            vel[k] = b2 * vel[k] + (1 - b2) * g[k] ** 2
            mh = mom[k] / (1 - b1 ** it)
            vh = vel[k] / (1 - b2 ** it)
            m.p[k] -= (a * mh / (np.sqrt(vh) + eps)).astype(np.float32)
        if it % 1000 == 0:
            log.append({"step": it, "train_bits_ema": ema / math.log(2), "secs": round(time.time() - t0)})
            print(log[-1], flush=True)
            m.save(NDIR / "nplm.npz")
    m.save(NDIR / "nplm.npz")
    meta = {"ctx": CTX, "emb": EMB, "h1": H1, "h2": H2, "steps": steps, "batch": batch, "lr": lr,
            "train_letters_pool": int(len(data)), "examples_seen": steps * batch, "chunk_files": [f.name for f in files],
            "log": log, "secs": round(time.time() - t0)}
    (NDIR / "nplm_meta.json").write_text(json.dumps(meta, indent=1))
    return meta


def check():
    m = NPLM.load(NDIR / "nplm.npz")
    ho = heldout_books()
    rng = np.random.default_rng(0)  # same 60 books and windows as keyless_lm.check()
    pick = rng.choice(len(ho), min(60, len(ho)), replace=False)
    tot, n = 0.0, 0
    for i in pick:
        a = ho[i][1][:20000].astype(np.int64)
        lp = text_logprob(m, a, start=6)
        tot += lp.sum()
        n += len(lp)
    res = {"nplm_bits_per_letter": round(-tot / n / math.log(2), 3), "n_test_letters": int(n)}
    xe = K.OUT / "lm/heldout_xent.json"
    if xe.exists():
        res["ngram"] = json.loads(xe.read_text())
    (NDIR / "heldout_xent.json").write_text(json.dumps(res, indent=1))
    print(res)
    return res


# ============================================================================================ solver
_M = None


def model():
    global _M
    if _M is None:
        _M = NPLM.load(NDIR / "nplm.npz")
    return _M


class State:
    """Symbol->letter map with cached per-position neural log-probs, CRP and ADJ pieces."""

    def __init__(self, cipher, mp, theta=None):
        M = K.lm()
        self.vals, self.sym, self.k, self.occ_ptr, self.occ, self.csz, self.prev_s, self.prev_g, self.next_s, \
            self.next_g = K.prepare(cipher)
        self.n = len(self.sym)
        self.A = M["A"]
        theta = theta or K.est_theta(self.n, self.k, M["pinit"], M["eng"])
        self.apL = theta * M["pinit"]
        self.logapL = np.log(self.apL)
        self.lgtab = np.array([[math.lgamma(a + m) for m in range(self.n + 2)] for a in self.apL])
        self.mp = np.asarray(mp, np.int64).copy()
        self.text = self.mp[self.sym]
        self.lp = np.zeros(self.n)
        self.lp[6:] = text_logprob(model(), self.text, 6)
        self.nL = np.bincount(self.text, minlength=26).astype(np.int64)
        self.kL = np.bincount(self.mp, minlength=26).astype(np.int64)
        # positions whose score depends on symbol s: p..p+CTX for each occurrence p (t >= 6)
        self.aff = []
        for s in range(self.k):
            P = self.occ[self.occ_ptr[s]:self.occ_ptr[s + 1]]
            t = np.unique((P[:, None] + np.arange(CTX + 1)[None, :]).ravel())
            self.aff.append(t[(t >= 6) & (t < self.n)])

    def crp_L(self, kL, nL, L):
        if kL <= 0:
            return 0.0
        return kL * self.logapL[L] + self.lgtab[L, 0] - self.lgtab[L, nL]

    def J(self):
        crp = sum(self.crp_L(self.kL[L], self.nL[L], L) for L in range(26))
        adj = sum(self.A[self.prev_g[s], self.mp[self.prev_s[s]], self.mp[s]] for s in range(self.k)
                  if self.prev_s[s] >= 0)
        return float(self.lp.sum() + crp + adj), float(self.lp.sum()), float(crp), float(adj)

    def deltas(self, s):
        """dJ for setting symbol s to each of the 26 letters (0 for the current one), and the new log-probs."""
        old = self.mp[s]
        t = self.aff[s]
        P = self.occ[self.occ_ptr[s]:self.occ_ptr[s + 1]]
        texts = np.repeat(self.text[None, :], 26, 0)
        texts[:, P] = np.arange(26)[:, None]
        ctx = np.concatenate([contexts(texts[L], t) for L in range(26)])
        tgt = texts[:, t].ravel()
        lp_all, _ = model().forward(ctx)
        newlp = lp_all[np.arange(len(tgt)), tgt].reshape(26, len(t))
        dLM = newlp.sum(1) - self.lp[t].sum()
        c = self.csz[s]
        base_old = self.crp_L(self.kL[old], self.nL[old], old)
        dC = np.zeros(26)
        dA = np.zeros(26)
        for L in range(26):
            if L == old:
                continue
            dC[L] = (self.crp_L(self.kL[old] - 1, self.nL[old] - c, old) + self.crp_L(self.kL[L] + 1, self.nL[L] + c, L)
                     - base_old - self.crp_L(self.kL[L], self.nL[L], L))
        ps, ns = self.prev_s[s], self.next_s[s]
        if ps >= 0:
            dA += self.A[self.prev_g[s], self.mp[ps], :] - self.A[self.prev_g[s], self.mp[ps], old]
        if ns >= 0:
            dA += self.A[self.next_g[s], :, self.mp[ns]] - self.A[self.next_g[s], old, self.mp[ns]]
        d = dLM + dC + dA
        d[old] = 0.0
        return d, newlp

    def apply(self, s, L, newlp):
        old = self.mp[s]
        if L == old:
            return
        c = self.csz[s]
        P = self.occ[self.occ_ptr[s]:self.occ_ptr[s + 1]]
        self.mp[s] = L
        self.text[P] = L
        self.lp[self.aff[s]] = newlp[L]
        self.nL[old] -= c
        self.nL[L] += c
        self.kL[old] -= 1
        self.kL[L] += 1


def refine(cipher, mp, sweeps=40, T0=1.0, greedy=4, seed=0, theta=None):
    """Heat-bath annealing under J_N from a starting map, then greedy sweeps."""
    rng = np.random.default_rng(seed)
    st = State(cipher, mp, theta)
    k = st.k
    total = sweeps * k
    for it in range(total):
        T = T0 * (1 - it / total)
        s = int(rng.integers(k))
        d, newlp = st.deltas(s)
        if T > 1e-6:
            w = np.exp((d - d.max()) / T)
            L = int(rng.choice(26, p=w / w.sum()))
        else:
            L = int(np.argmax(d))
        st.apply(s, L, newlp)
    for _ in range(greedy):
        changed = 0
        for s in rng.permutation(k):
            d, newlp = st.deltas(s)
            L = int(np.argmax(d))
            if d[L] > 1e-9:
                st.apply(s, L, newlp)
                changed += 1
        if not changed:
            break
    return st


NCFG = {"sweeps": 30, "T0": 1.0, "greedy": 4, "starts": 4}


def solve_n(cipher, seed=0, truth=None, cfg=None):
    """H171 solve: frozen n-gram solver (returning all final restart maps), then neural refinement of each."""
    cfg = {**NCFG, **(cfg or {})}
    fz = K.frozen()["base"]
    t0 = time.time()
    r0 = K.solve(cipher, {**fz, "return_maps": True}, seed=seed, truth=truth)
    maps = np.asarray(r0["maps"], np.int64)
    order = np.argsort(-np.asarray(r0["restart_full_scores"]))[:cfg["starts"]]
    best = None
    for j, i in enumerate(order):
        st = refine(cipher, maps[i], cfg["sweeps"], cfg["T0"], cfg["greedy"], seed=seed + 17 * j, theta=r0["theta"])
        Jn = st.J()
        if best is None or Jn[0] > best[1][0]:
            best = (st, Jn)
    st, (Jn, lmN, crp, adj) = best
    text = "".join(chr(97 + x) for x in st.text)
    out = {"n": st.n, "k": st.k, "theta": r0["theta"], "ngram_acc": r0.get("acc"), "ngram_text": r0["text"],
           "ngram_lm7_per_letter": r0["lm7_per_letter"], "score_n": Jn, "lmN": lmN, "crp": crp, "adj": adj,
           "lmN_per_letter": lmN / max(1, st.n - 6), "text": text, "secs": round(time.time() - t0, 1)}
    if truth is not None:
        tr = np.asarray(truth)
        out["acc"] = float((st.text == tr[:st.n]).mean())
        tm = np.array([np.bincount(tr[:st.n][st.sym == s], minlength=26).argmax() for s in range(st.k)])
        tJ = State(cipher, tm, r0["theta"]).J()
        out["truth_score_n"] = tJ[0]
        out["truth_lmN_per_letter"] = tJ[1] / max(1, st.n - 6)
        out["search_ok"] = bool(Jn >= tJ[0] - 1e-6)
    return out


# ============================================================================================ phases
def jobs(phase):
    J = []
    if phase == "n_b2":
        for n in (763, 618, 314):
            J.append({"id": f"n_b2_{n}_0", "target": "B2", "n": n})
    elif phase == "n_ident":  # does the neural scorer prefer the truth over the n-gram solver's decodes?
        for rep in range(4):
            J.append({"id": f"n_ident_prose_{rep}", "kind": "prose", "n": 618, "ratio": 0.426, "rep": rep})
    elif phase == "n_curve":
        for n in (314, 618, 800):
            for r in (0.30, 0.43, 0.68):
                for rep in range(2):
                    J.append({"id": f"n_curve_prose_{n}_{r}_{rep}", "kind": "prose", "n": n, "ratio": r, "rep": rep})
    elif phase == "n_power":
        for kind in ("prose", "names"):
            for rep in range(6):
                J.append({"id": f"n_power_{kind}_{rep}", "kind": kind, "n": 618, "ratio": 0.426, "rep": rep})
    elif phase == "n_null":
        for rep in range(10):
            J.append({"id": f"n_null_shufB3_{rep}", "target": "B3", "shuffle": True, "rep": rep})
            J.append({"id": f"n_null_fabB3_{rep}", "target": "fabB3", "rep": rep})
    elif phase == "n_target":
        J.append({"id": "n_target_B3_0", "target": "B3", "rep": 0})
    return J


def run_job(job):
    seed = K._seed(job["id"])
    rng = np.random.default_rng(seed)
    C = S.load_ciphers()
    truth = None
    rec = {"id": job["id"], "job": job}
    if "target" in job:
        t = job["target"]
        if t == "B2":
            from beale.b2_plaintext import LETTERS
            c = np.asarray(C["B2"][:job["n"]], np.int64)
            truth = np.array([ord(x) - 97 for x in LETTERS[:job["n"]]])
        elif t == "B3":
            c = np.asarray(C["B3"], np.int64)
        else:
            c = K.fabricated("B3")[100 + job["rep"]].astype(np.int64)  # draws not used by the n-gram nulls
        if job.get("shuffle"):
            c = c[rng.permutation(len(c))]
            truth = None
    else:
        cseed = K._seed(f"{job['id'].split('_')[1]}_{job['kind']}_{job['n']}_{job['ratio']}_{job['rep']}")
        c, truth, _ = K.synth_cipher(job["n"], job["ratio"], job["kind"], cseed)
    r = solve_n(c.tolist(), seed=seed, truth=truth)
    rec.update(r)
    rec["coverage"] = K.word_coverage(r["text"])
    return rec


def run_phase(phase, worker=0, nworkers=1):
    out_dir = NDIR / "runs"
    out_dir.mkdir(parents=True, exist_ok=True)
    if phase == "n_target" and not (NDIR / "thresholds.json").exists():
        raise SystemExit("neural thresholds.json missing: run n_power and n_null and freeze first")
    done = set()
    for f in out_dir.glob(f"{phase}.w*.jsonl"):
        done |= {json.loads(ln)["id"] for ln in f.read_text().splitlines() if ln.strip()}
    mine = [j for i, j in enumerate(jobs(phase)) if i % nworkers == worker and j["id"] not in done]
    for j in mine:
        if (K.OUT / "STOP").exists():
            return
        rec = run_job(j)
        rec["t"] = time.strftime("%Y-%m-%d %H:%M:%S")
        with open(out_dir / f"{phase}.w{worker}.jsonl", "a") as f:
            f.write(json.dumps(rec) + "\n")
        msg = f"acc {rec['acc']:.3f} (n-gram {rec['ngram_acc']:.3f}) " if "acc" in rec else ""
        print(f"[{phase}] {j['id']}: {msg}lmN/letter {rec['lmN_per_letter']:.3f} {rec['secs']:.0f}s {rec['text'][:50]}",
              flush=True)


def load_runs(phase):
    out = []
    for f in sorted((NDIR / "runs").glob(f"{phase}.w*.jsonl")):
        out += [json.loads(ln) for ln in f.read_text().splitlines() if ln.strip()]
    return out


def freeze_thresholds():
    """Same rule as the n-gram solver, one test (B3, neural config): statistic lmN_per_letter; threshold =
    max over the two nulls of mean + z* sd and of every null run; alpha 0.01 (z* = 2.326, one test)."""
    f = NDIR / "thresholds.json"
    if f.exists():
        raise SystemExit("frozen")
    nulls = {}
    for r in load_runs("n_null"):
        nulls.setdefault("shuffled" if r["job"].get("shuffle") else "fabricated", []).append(r["lmN_per_letter"])
    thr, parts = -1e9, {}
    for kind, v in nulls.items():
        v = np.asarray(v)
        parts[kind] = {"n": len(v), "mean": float(v.mean()), "sd": float(v.std(ddof=1)), "max": float(v.max())}
        thr = max(thr, parts[kind]["mean"] + 2.326 * parts[kind]["sd"], parts[kind]["max"])
    pw = {}
    for r in load_runs("n_power"):
        pw.setdefault(r["job"]["kind"], []).append(r["lmN_per_letter"])
    out = {"statistic": "lmN_per_letter", "z_star": 2.326, "threshold": thr, "nulls": parts,
           "control_power": {k: float(np.mean(np.asarray(v) > thr)) for k, v in pw.items()},
           "frozen_at": time.strftime("%Y-%m-%d %H:%M")}
    f.write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    if (NDIR / "SKIP_H171").exists():  # H171 was run on the GPU (results/gpu_backend.md section 7); no CPU duplicate
        print("H171 skipped: see results/gpu_backend.md section 7")
        sys.exit(0)
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["train", "check", "run", "freeze"])
    ap.add_argument("phase", nargs="?")
    ap.add_argument("--steps", type=int, default=100_000)
    ap.add_argument("--worker", type=int, default=0)
    ap.add_argument("--nworkers", type=int, default=1)
    a = ap.parse_args()
    if a.cmd == "train":
        print(train(steps=a.steps))
    elif a.cmd == "check":
        check()
    elif a.cmd == "freeze":
        print(json.dumps(freeze_thresholds(), indent=1))
    else:
        run_phase(a.phase, a.worker, a.nworkers)
