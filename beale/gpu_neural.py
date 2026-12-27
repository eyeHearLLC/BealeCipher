"""M8.15 for M8.9 / H171: the neural character language model (beale/keyless_neural.py) trained and used on the GPU.

M8.9's design, code paths and gates are kept; only the arithmetic moves to the GPU (MLX):
  train    keyless_neural.NPLM (context 20, 16-dim embeddings, ReLU 512 -> 256, softmax 26), the same initial
           weights (NPLM(seed)), the same training stream and random windows (same numpy rng), the same Adam and
           cosine schedule (keyless_neural.train), in float32 on the GPU with MLX autodiff.
  check    held-out bits per letter on keyless_neural.check's 60 books / windows, by the CPU forward
           (keyless_neural.text_logprob) and the GPU forward (parity of the two).
  run      keyless_neural's phases and jobs (n_b2, n_ident, n_curve, n_power, n_null, n_target) and run_job's
           ciphers; solve = keyless_neural.solve_n: the frozen n-gram solver's final restart maps (keyless_b3.solve,
           CPU, M8.9's own code), then keyless_neural.refine on each of the 4 best, with the same per-chain random
           draws; the 26-letter candidate scoring of every chain of the phase is batched into one GPU forward pass.
  freeze   keyless_neural.freeze_thresholds' rule (statistic lmN_per_letter, z* = 2.326, max over the nulls of
           mean + z* sd and of every null run), written before n_target may run.

Nothing is written under data/derived/keyless_b3/; outputs go to data/derived/gpu_backend/h171/. Run outside the
Claude Code sandbox (Metal):
    .venv/bin/python -m beale.gpu_neural train [--steps 100000]
    .venv/bin/python -m beale.gpu_neural check
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.gpu_neural run n_b2      (then n_ident n_curve n_power n_null)
    .venv/bin/python -m beale.gpu_neural freeze
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.gpu_neural run n_target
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
from beale import keyless_neural as KN  # noqa: E402
from beale import stats as S  # noqa: E402
from beale.gpu_scan import mx  # noqa: E402

HDIR = ROOT / "data/derived/gpu_backend/h171"
WEIGHTS = HDIR / "nplm.npz"


# ============================================================================================ GPU model
class GPUNPLM:
    """keyless_neural.NPLM's forward pass in MLX (float32), from the same parameter dict."""
    retries = 0

    def __init__(self, p):
        self.chunk = 262_144
        m = mx()
        self.p = {k: m.array(np.asarray(v, np.float32)) for k, v in p.items()}

    @staticmethod
    def logits(p, ctx):
        m = mx()
        x = p["E"][ctx].reshape(ctx.shape[0], -1)
        h1 = m.maximum(x @ p["W1"] + p["b1"], 0)
        h2 = m.maximum(h1 @ p["W2"] + p["b2"], 0)
        return h2 @ p["W3"] + p["b3"]

    def logprob_of(self, ctx, tgt):
        """ctx (B, CTX) int, tgt (B,) int -> log P(tgt | ctx) as float64 numpy (B,)."""
        m = mx()
        out = []
        a = 0
        while a < len(ctx):
            ch = self.chunk
            c = m.array(np.ascontiguousarray(ctx[a:a + ch], np.int32))
            try:
                z = self.logits(self.p, c)
                lp = z - m.logsumexp(z, axis=1, keepdims=True)
                g = m.take_along_axis(lp, m.array(np.asarray(tgt[a:a + ch], np.int32))[:, None], axis=1)[:, 0]
                m.eval(g)
                g = np.asarray(g).astype(np.float64)
                if not (np.isfinite(g).all() and (g <= 1e-4).all()):   # a silently aborted call
                    raise RuntimeError("Command buffer incomplete: invalid log-probabilities")
            except RuntimeError as e:   # macOS GPU watchdog: the forward is pure, so repeat it in smaller chunks
                if ("Interactivity" not in str(e) and "Command buffer" not in str(e)) or ch <= 4096:
                    raise
                self.chunk = max(4096, ch // 2)
                GPUNPLM.retries += 1
                continue
            out.append(g)
            a += ch
        return np.concatenate(out) if out else np.zeros(0)


# ============================================================================================ training
def train(steps=100_000, batch=1024, lr=2e-3, n_chunks=6, seed=0):
    """keyless_neural.train on the GPU: same init, data, windows, optimizer and schedule."""
    m = mx()
    HDIR.mkdir(parents=True, exist_ok=True)
    files = (sorted(KN.CHUNKS.glob("*.train2.u8"))[:n_chunks // 2] + sorted(KN.CHUNKS.glob("*.train1.u8"))[:n_chunks // 2])
    data = np.concatenate([np.fromfile(f, np.uint8) for f in files])
    rng = np.random.default_rng(seed)
    p = {k: m.array(v) for k, v in KN.NPLM(seed).p.items()}
    mom = {k: m.zeros_like(v) for k, v in p.items()}
    vel = {k: m.zeros_like(v) for k, v in p.items()}
    b1, b2, eps = 0.9, 0.999, 1e-8

    def loss_fn(p, ctx, y):
        z = GPUNPLM.logits(p, ctx)
        lp = z - m.logsumexp(z, axis=1, keepdims=True)
        return -m.mean(m.take_along_axis(lp, y[:, None], axis=1))

    vg = m.value_and_grad(loss_fn)

    @m.compile
    def step(p, mom, vel, ctx, y, a, c1, c2):
        loss, g = vg(p, ctx, y)
        np_, nm, nv = {}, {}, {}
        for k in p:
            nm[k] = b1 * mom[k] + (1 - b1) * g[k]
            nv[k] = b2 * vel[k] + (1 - b2) * g[k] * g[k]
            np_[k] = p[k] - a * (nm[k] / c1) / (m.sqrt(nv[k] / c2) + eps)
        return loss, np_, nm, nv

    log, t0 = [], time.time()
    for it in range(1, steps + 1):
        pos = rng.integers(KN.CTX, len(data), batch)
        ctx = m.array(KN.contexts(data, pos).astype(np.int32))
        y = m.array(data[pos].astype(np.int32))
        a = lr * (0.5 * (1 + math.cos(math.pi * it / steps)))
        loss, p, mom, vel = step(p, mom, vel, ctx, y, m.array(a, m.float32), m.array(1 - b1 ** it, m.float32),
                                 m.array(1 - b2 ** it, m.float32))
        if it % 1000 == 0:
            m.eval(loss, p)
            lv = float(loss.item())
            log.append({"step": it, "train_bits": lv / math.log(2), "secs": round(time.time() - t0)})
            print(log[-1], flush=True)
            np.savez(WEIGHTS, **{k: np.asarray(v) for k, v in p.items()})
    np.savez(WEIGHTS, **{k: np.asarray(v) for k, v in p.items()})
    meta = {"ctx": KN.CTX, "emb": KN.EMB, "h1": KN.H1, "h2": KN.H2, "steps": steps, "batch": batch, "lr": lr,
            "train_letters_pool": int(len(data)), "examples_seen": steps * batch,
            "chunk_files": [f.name for f in files], "log": log, "secs": round(time.time() - t0), "device": "gpu (MLX)"}
    (HDIR / "nplm_meta.json").write_text(json.dumps(meta, indent=1))
    return meta


def train_parity(steps=300, batch=1024, lr=2e-3, n_chunks=6, seed=0):
    """The first `steps` steps of keyless_neural.train, run twice in memory from the same init and batches:
    numpy (NPLM.grads + the same Adam) and MLX. Nothing is saved. -> per-step losses of both."""
    m = mx()
    files = (sorted(KN.CHUNKS.glob("*.train2.u8"))[:n_chunks // 2] + sorted(KN.CHUNKS.glob("*.train1.u8"))[:n_chunks // 2])
    data = np.concatenate([np.fromfile(f, np.uint8) for f in files])
    rng = np.random.default_rng(seed)
    batches = [rng.integers(KN.CTX, len(data), batch) for _ in range(steps)]
    cpu = KN.NPLM(seed)
    mom = {k: np.zeros_like(v) for k, v in cpu.p.items()}
    vel = {k: np.zeros_like(v) for k, v in cpu.p.items()}
    b1, b2, eps = 0.9, 0.999, 1e-8
    lc = []
    for it, pos in enumerate(batches, 1):
        loss, g = cpu.grads(KN.contexts(data, pos), data[pos].astype(np.int64))
        lc.append(loss)
        a = lr * (0.5 * (1 + math.cos(math.pi * it / steps)))
        for k in cpu.p:
            mom[k] = b1 * mom[k] + (1 - b1) * g[k]
            vel[k] = b2 * vel[k] + (1 - b2) * g[k] ** 2
            cpu.p[k] -= (a * (mom[k] / (1 - b1 ** it)) / (np.sqrt(vel[k] / (1 - b2 ** it)) + eps)).astype(np.float32)
    p = {k: m.array(v) for k, v in KN.NPLM(seed).p.items()}
    gm_, gv_ = {k: m.zeros_like(v) for k, v in p.items()}, {k: m.zeros_like(v) for k, v in p.items()}

    def loss_fn(p, ctx, y):
        z = GPUNPLM.logits(p, ctx)
        return -m.mean(m.take_along_axis(z - m.logsumexp(z, axis=1, keepdims=True), y[:, None], axis=1))

    vg = m.value_and_grad(loss_fn)
    lg = []
    for it, pos in enumerate(batches, 1):
        loss, g = vg(p, m.array(KN.contexts(data, pos).astype(np.int32)), m.array(data[pos].astype(np.int32)))
        a = lr * (0.5 * (1 + math.cos(math.pi * it / steps)))
        for k in p:
            gm_[k] = b1 * gm_[k] + (1 - b1) * g[k]
            gv_[k] = b2 * gv_[k] + (1 - b2) * g[k] * g[k]
            p[k] = p[k] - a * (gm_[k] / (1 - b1 ** it)) / (m.sqrt(gv_[k] / (1 - b2 ** it)) + eps)
        m.eval(loss, p)
        lg.append(float(loss.item()))
    lc, lg = np.array(lc), np.array(lg)
    wd = max(float(np.abs(np.asarray(p[k]) - cpu.p[k]).max()) for k in p)
    res = {"steps": steps, "max_abs_loss_diff": float(np.abs(lc - lg).max()), "final_loss_cpu": float(lc[-10:].mean()),
           "final_loss_gpu": float(lg[-10:].mean()), "max_abs_weight_diff": wd}
    print(res, flush=True)
    HDIR.mkdir(parents=True, exist_ok=True)
    (HDIR / "train_parity.json").write_text(json.dumps(res, indent=1))
    return res


def cpu_model():
    """keyless_neural.NPLM (numpy) with the GPU-trained weights."""
    return KN.NPLM.load(WEIGHTS)


def check():
    """Held-out bits per letter (keyless_neural.check's books and windows), CPU and GPU forward."""
    from beale.keyless_lm import heldout_books
    cm, gm = cpu_model(), GPUNPLM(cpu_model().p)
    ho = heldout_books()
    rng = np.random.default_rng(0)
    pick = rng.choice(len(ho), min(60, len(ho)), replace=False)
    tc = tg = 0.0
    n = 0
    maxdiff = 0.0
    for i in pick:
        a = ho[i][1][:20000].astype(np.int64)
        lc = KN.text_logprob(cm, a, start=6)
        pos = np.arange(6, len(a))
        lg = gm.logprob_of(KN.contexts(a, pos), a[pos])
        maxdiff = max(maxdiff, float(np.abs(lc - lg).max()))
        tc += lc.sum(); tg += lg.sum(); n += len(lc)
    res = {"nplm_bits_per_letter_cpu_forward": round(float(-tc / n / math.log(2)), 4),
           "nplm_bits_per_letter_gpu_forward": round(float(-tg / n / math.log(2)), 4),
           "max_abs_logprob_diff_cpu_vs_gpu": maxdiff, "n_test_letters": int(n)}
    xe = K.OUT / "lm/heldout_xent.json"
    if xe.exists():
        res["ngram"] = json.loads(xe.read_text())
    (HDIR / "heldout_xent.json").write_text(json.dumps(res, indent=1))
    print(res, flush=True)
    return res


# ============================================================================================ batched refine
class _Chain:
    """keyless_neural.refine's loop state for one chain (its State, rng and schedule position)."""

    def __init__(self, cipher, mp, sweeps, T0, greedy, seed, theta):
        self.st = KN.State(cipher, mp, theta)       # initial log-probs by the CPU forward of the same weights
        self.rng = np.random.default_rng(seed)
        self.total = sweeps * self.st.k
        self.T0, self.greedy = T0, greedy
        self.it = 0
        self.phase = "anneal"
        self.perm, self.pi, self.changed, self.gsweep = None, 0, 0, 0
        self.done = self.total == 0 and greedy == 0

    def next_symbol(self):
        if self.phase == "anneal":
            if self.it < self.total:
                return int(self.rng.integers(self.st.k))
            self.phase = "greedy"
        if self.perm is None or self.pi >= len(self.perm):
            if self.perm is not None:
                self.gsweep += 1
                if not self.changed or self.gsweep >= self.greedy:
                    self.done = True
                    return None
            if self.greedy == 0:
                self.done = True
                return None
            self.perm, self.pi, self.changed = self.rng.permutation(self.st.k), 0, 0
        s = int(self.perm[self.pi])
        self.pi += 1
        return s

    def take(self, s, d, newlp):
        st = self.st
        if self.phase == "anneal":
            T = self.T0 * (1 - self.it / self.total)
            if T > 1e-6:
                w = np.exp((d - d.max()) / T)
                L = int(self.rng.choice(26, p=w / w.sum()))
            else:
                L = int(np.argmax(d))
            st.apply(s, L, newlp)
            self.it += 1
        else:
            L = int(np.argmax(d))
            if d[L] > 1e-9:
                st.apply(s, L, newlp)
                self.changed += 1


def _candidate_batch(st, s):
    t = st.aff[s]
    P = st.occ[st.occ_ptr[s]:st.occ_ptr[s + 1]]
    texts = np.repeat(st.text[None, :], 26, 0)
    texts[:, P] = np.arange(26)[:, None]
    ctx = np.concatenate([KN.contexts(texts[L], t) for L in range(26)])
    return ctx, texts[:, t].ravel(), len(t)


def _deltas_from(st, s, newlp):
    """keyless_neural.State.deltas given the 26 x |aff| new log-probs."""
    old = st.mp[s]
    t = st.aff[s]
    dLM = newlp.sum(1) - st.lp[t].sum()
    c = st.csz[s]
    base_old = st.crp_L(st.kL[old], st.nL[old], old)
    dC = np.zeros(26)
    dA = np.zeros(26)
    for L in range(26):
        if L == old:
            continue
        dC[L] = (st.crp_L(st.kL[old] - 1, st.nL[old] - c, old) + st.crp_L(st.kL[L] + 1, st.nL[L] + c, L)
                 - base_old - st.crp_L(st.kL[L], st.nL[L], L))
    ps, ns = st.prev_s[s], st.next_s[s]
    if ps >= 0:
        dA += st.A[st.prev_g[s], st.mp[ps], :] - st.A[st.prev_g[s], st.mp[ps], old]
    if ns >= 0:
        dA += st.A[st.next_g[s], :, st.mp[ns]] - st.A[st.next_g[s], old, st.mp[ns]]
    d = dLM + dC + dA
    d[old] = 0.0
    return d


def refine_batch(chains, gm):
    """Advance every chain to the end of keyless_neural.refine, one symbol per chain per step; the candidate
    scoring of all chains in a step is one GPU forward pass."""
    step = 0
    t0 = time.time()
    while True:
        live = []
        for ch in chains:
            if ch.done:
                continue
            s = ch.next_symbol()
            if s is not None:
                live.append((ch, s))
        if not live:
            break
        parts = [_candidate_batch(ch.st, s) for ch, s in live]
        lp = gm.logprob_of(np.concatenate([p[0] for p in parts]), np.concatenate([p[1] for p in parts]))
        o = 0
        for (ch, s), (ctx, tgt, nt) in zip(live, parts):
            newlp = lp[o: o + 26 * nt].reshape(26, nt)
            o += 26 * nt
            ch.take(s, _deltas_from(ch.st, s, newlp), newlp)
        step += 1
        if step % 2000 == 0:
            print(f"  refine step {step}: {len(live)} chains live, {time.time() - t0:.0f}s", flush=True)


# ============================================================================================ phases
def _ngram_stage(cipher, seed, truth, ngram):
    fz = K.frozen()["base"]
    if ngram == "cpu":
        return K.solve(cipher, {**fz, "return_maps": True}, seed=seed, truth=truth)
    raise ValueError(ngram)


def _job_cipher(job):
    """keyless_neural.run_job's cipher, truth and seed, unchanged."""
    seed = K._seed(job["id"])
    rng = np.random.default_rng(seed)
    C = S.load_ciphers()
    truth = None
    if "target" in job:
        t = job["target"]
        if t == "B2":
            from beale.b2_plaintext import LETTERS
            c = np.asarray(C["B2"][:job["n"]], np.int64)
            truth = np.array([ord(x) - 97 for x in LETTERS[:job["n"]]])
        elif t == "B3":
            c = np.asarray(C["B3"], np.int64)
        else:
            c = K.fabricated("B3")[100 + job["rep"]].astype(np.int64)
        if job.get("shuffle"):
            c = c[rng.permutation(len(c))]
            truth = None
    else:
        cseed = K._seed(f"{job['id'].split('_')[1]}_{job['kind']}_{job['n']}_{job['ratio']}_{job['rep']}")
        c, truth, _ = K.synth_cipher(job["n"], job["ratio"], job["kind"], cseed)
    return c.tolist(), truth, seed


def ngram_all(phases=("n_b2", "n_ident", "n_curve", "n_power", "n_null", "n_target"), ngram="cpu"):
    """Precompute (and cache in ngram/<id>.json) the n-gram stage of every job; it needs no neural weights."""
    (HDIR / "ngram").mkdir(parents=True, exist_ok=True)
    for ph in phases:
        for job in KN.jobs(ph):
            f = HDIR / "ngram" / f"{job['id']}.json"
            if f.exists():
                continue
            if (HDIR / "STOP").exists():
                return
            c, truth, seed = _job_cipher(job)
            t = time.time()
            r0 = _ngram_stage(c, seed, truth, ngram)
            r0["secs_ngram"] = round(time.time() - t, 1)
            f.write_text(json.dumps(r0))
            print(f"[{ph}] {job['id']}: n-gram stage {r0['secs_ngram']:.0f}s acc {r0.get('acc')}", flush=True)


def run_phase(phase, ngram="cpu"):
    """All jobs of a phase: n-gram stage per job (CPU, M8.9's code; cached in ngram/<id>.json so a restart does
    not redo it), then every job's neural refinements together on the GPU."""
    if phase == "n_target" and not (HDIR / "thresholds.json").exists():
        raise SystemExit("h171 thresholds.json missing: run n_power and n_null and freeze first")
    out_dir = HDIR / "runs"
    out_dir.mkdir(parents=True, exist_ok=True)
    (HDIR / "ngram").mkdir(parents=True, exist_ok=True)
    done = set()
    f_out = out_dir / f"{phase}.jsonl"
    if f_out.exists():
        done = {json.loads(ln)["id"] for ln in f_out.read_text().splitlines() if ln.strip()}
    todo = [j for j in KN.jobs(phase) if j["id"] not in done]
    if not todo:
        return
    cfg = dict(KN.NCFG)
    import beale.keyless_neural as kn_mod
    kn_mod._M = cpu_model()          # State() computes its initial log-probs with these (GPU-trained) weights
    gm = GPUNPLM(kn_mod._M.p)
    jobs_data, chains = [], []
    for job in todo:
        c, truth, seed = _job_cipher(job)
        f = HDIR / "ngram" / f"{job['id']}.json"
        if f.exists():
            r0 = json.loads(f.read_text())
        else:
            t = time.time()
            r0 = _ngram_stage(c, seed, truth, ngram)
            r0["secs_ngram"] = round(time.time() - t, 1)
            f.write_text(json.dumps(r0))
            print(f"[{phase}] {job['id']}: n-gram stage {r0['secs_ngram']:.0f}s acc {r0.get('acc')}", flush=True)
        maps = np.asarray(r0["maps"], np.int64)
        order = np.argsort(-np.asarray(r0["restart_full_scores"]))[:cfg["starts"]]
        mine = []
        for jj, i in enumerate(order):
            ch = _Chain(c, maps[i], cfg["sweeps"], cfg["T0"], cfg["greedy"], seed + 17 * jj, r0["theta"])
            chains.append(ch)
            mine.append(ch)
        jobs_data.append((job, c, truth, seed, r0, mine))
    t = time.time()
    refine_batch(chains, gm)
    secs_gpu = time.time() - t
    cm = kn_mod._M
    with open(f_out, "a") as fo:
        for job, c, truth, seed, r0, mine in jobs_data:
            best = None
            for ch in mine:
                st = ch.st
                st.lp[6:] = KN.text_logprob(cm, st.text, 6)   # final scores by the CPU forward (M8.9's scale)
                Jn = st.J()
                if best is None or Jn[0] > best[1][0]:
                    best = (st, Jn)
            st, (Jn, lmN, crp, adj) = best
            rec = {"id": job["id"], "job": job, "n": st.n, "k": st.k, "theta": r0["theta"], "ngram_acc": r0.get("acc"),
                   "ngram_text": r0["text"], "ngram_lm7_per_letter": r0["lm7_per_letter"], "score_n": Jn, "lmN": lmN,
                   "crp": crp, "adj": adj, "lmN_per_letter": lmN / max(1, st.n - 6),
                   "text": "".join(chr(97 + x) for x in st.text), "secs_ngram": r0.get("secs_ngram"),
                   "secs_gpu_batch": round(secs_gpu, 1), "batch_chains": len(chains)}
            if truth is not None:
                tr = np.asarray(truth)
                rec["acc"] = float((st.text == tr[:st.n]).mean())
                tm = np.array([np.bincount(tr[:st.n][st.sym == s], minlength=26).argmax() for s in range(st.k)])
                tJ = KN.State(c, tm, r0["theta"]).J()
                rec["truth_score_n"] = tJ[0]
                rec["truth_lmN_per_letter"] = tJ[1] / max(1, st.n - 6)
                rec["search_ok"] = bool(Jn >= tJ[0] - 1e-6)
            rec["coverage"] = K.word_coverage(rec["text"])
            rec["t"] = time.strftime("%Y-%m-%d %H:%M:%S")
            fo.write(json.dumps(rec) + "\n")
            msg = f"acc {rec['acc']:.3f} (n-gram {rec['ngram_acc']:.3f}) " if "acc" in rec else ""
            print(f"[{phase}] {job['id']}: {msg}lmN/letter {rec['lmN_per_letter']:.3f} | {rec['text'][:50]}", flush=True)


def load_runs(phase):
    f = HDIR / "runs" / f"{phase}.jsonl"
    return [json.loads(ln) for ln in f.read_text().splitlines() if ln.strip()] if f.exists() else []


def freeze():
    """keyless_neural.freeze_thresholds' rule on this run's n_null / n_power (refuses to overwrite)."""
    f = HDIR / "thresholds.json"
    if f.exists():
        raise SystemExit("frozen")
    nulls = {}
    for r in load_runs("n_null"):
        nulls.setdefault("shuffled" if r["job"].get("shuffle") else "fabricated", []).append(r["lmN_per_letter"])
    if sum(len(v) for v in nulls.values()) < len(KN.jobs("n_null")):
        raise SystemExit("n_null incomplete")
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
           "frozen_at": time.strftime("%Y-%m-%d %H:%M"), "rule": "keyless_neural.freeze_thresholds"}
    f.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["train", "train-parity", "check", "run", "freeze", "ngram-all"])
    ap.add_argument("phase", nargs="?")
    ap.add_argument("--steps", type=int, default=100_000)
    ap.add_argument("--ngram", default="cpu", choices=["cpu"])
    a = ap.parse_args(argv)
    if a.cmd == "train":
        print(json.dumps({k: v for k, v in train(steps=a.steps).items() if k != "log"}))
    elif a.cmd == "train-parity":
        train_parity(steps=min(a.steps, 2000))
    elif a.cmd == "ngram-all":
        ngram_all()
    elif a.cmd == "check":
        check()
    elif a.cmd == "freeze":
        freeze()
    else:
        run_phase(a.phase, a.ngram)


if __name__ == "__main__":
    main()
