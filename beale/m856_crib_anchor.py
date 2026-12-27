"""M8.56 (H274): crib-anchored keyless solve of B1 and B3 with Peter Pilgrim's opening phrase.

Question
--------
Pilgrim (bealedeciphered.com, 2025-2026) says B1 and B3 both begin "noe sooner sed than done"
(20 letters: noesoonersedthandone). M8.39 found no key that gives it. Here the M8.9 keyless solver
(beale/keyless_b3.py, frozen configuration "base") is run with the 20 number->letter pairs of the
phrase pinned: every occurrence of those 20 numbers is fixed to its letter and the annealer searches only
the other symbols. If the phrase is the true opening, the anchor should help the solver find English in
the rest of the cipher more than an anchor made from a random 20-letter stretch of period prose (a decoy).

Statistic
---------
S = order-7 letter-model log-likelihood per letter of the solver's decode at positions 26..n-1 (beyond the
pinned opening and its 6-letter context), for the best of the restarts under the solver's objective J.
For one cipher and one anchor, z = (S_anchor - mean S_decoys) / sd S_decoys over D decoy anchors on the same
cipher. Null: leave-one-out z of every decoy on the control ciphers (pooled per cipher shape). Threshold:
the 1 - 0.005 quantile of that pooled null (family of two tests, B1 and B3, at family-wise alpha = 0.01).

Positive control
----------------
Synthetic book ciphers of each real shape (B1: 520 numbers, 298 distinct; B3: 618 numbers, 263 distinct)
from held-out period prose and held-out keys (keyless_b3.encode, Beale-like slips), redrawn until the first
20 numbers are all distinct, as in both real openings. The true first 20 letters are pinned; D decoys are
pinned in turn. Power = share of control ciphers whose true-anchor z exceeds the threshold.

Stages (resumable; each solve appends one line to data/derived/crib_anchor/runs/<stage>.w<i>.jsonl)
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m856_crib_anchor.py build
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m856_crib_anchor.py run control --worker 0 --nworkers 2  (and 1)
    .venv/bin/python -I beale/m856_crib_anchor.py freeze      (threshold and power -> frozen.json; commit)
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m856_crib_anchor.py run real --worker 0 --nworkers 2
    .venv/bin/python -I beale/m856_crib_anchor.py report
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit, prange

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import keyless_b3 as K  # noqa: E402
from beale.keyless_b3 import (_components, _crp_L, _lm_full, _lmw_full, _movew, _TB,  # noqa: E402
                              _stage_arrays, est_theta, prepare, word_tables)

OUT = ROOT / "data/derived/crib_anchor"
RUNS = OUT / "runs"
CRIB = "noesoonersedthandone"
NPIN = 20
CTX = 6                       # S starts after the anchor plus the model's 6-letter context
SHAPES = {"B1": (520, 298), "B3": (618, 263)}
N_CONTROL = 16                # control ciphers per shape
N_DECOY = 24                  # decoy anchors per cipher (control and real alike)
ALPHA_FW = 0.01
ALPHA_TEST = ALPHA_FW / 2     # two tests: B1, B3


def cfg_base():
    return json.loads((ROOT / "data/derived/keyless_b3/frozen_config.json").read_text())["base"]


def ciphers():
    c = json.loads((ROOT / "data/ciphers.json").read_text())
    return {"B1": np.asarray(c["b1"], np.int64), "B3": np.asarray(c["b3"], np.int64)}


# ============================================================================================ pinned anneal
@njit(cache=True)
def _anneal_pinned(sym, n, k, free, occ_ptr, occ, csz, prev_s, prev_g, next_s, next_g, TB, A, apL, logapL,
                   lgA, pref_ptr, pref_words, wlet, woff, wlen, wbonus, wcap, maxwl, wL, wC, wA, wG,
                   st_w, st_iters, st_T0, st_T1, seed, init_map, polish_sweeps):
    """keyless_b3._anneal restricted to the free symbols (single-symbol moves only; the frozen "base"
    configuration uses no block moves). Pinned symbols keep their letter from init_map throughout."""
    np.random.seed(seed)
    nf = len(free)
    mp = init_map.copy()
    text = np.empty(n, np.int64)
    nL = np.zeros(26)
    kL = np.zeros(26)
    W = len(wlen)
    use_g = (W > 0) and (wG != 0.0)
    wcnt = np.zeros(max(W, 1))
    dcnt = np.zeros(max(W, 1))
    mark = np.zeros(max(W, 1), np.int64)
    touched = np.empty(max(W, 1), np.int64)
    stamp = np.zeros(n, np.int64)
    gstamp = np.zeros(n, np.int64)
    starts = np.empty(7 * n, np.int64)
    gstarts = np.empty(maxwl * n + 1, np.int64)
    tickbox = np.zeros(1, np.int64)
    best_map = mp.copy()
    best = -1e300
    nst = len(st_iters)
    for stg in range(nst + 1):
        polish = stg == nst
        w = st_w[nst - 1] if polish else st_w[stg]
        iters = polish_sweeps * nf * 25 if polish else st_iters[stg]
        if stg > 0:
            mp[:] = best_map
        for i in range(n):
            text[i] = mp[sym[i]]
        nL[:] = 0
        kL[:] = 0
        for s in range(k):
            nL[mp[s]] += csz[s]
            kL[mp[s]] += 1
        LM = _lmw_full(text, n, w, TB)
        _, CRP, ADJ, G = _components(mp, sym, n, k, csz, prev_s, prev_g, 4, TB, A, apL, logapL, lgA,
                                     pref_ptr, pref_words, wlet, woff, wlen, wbonus, wcap)
        cur = wL * LM + wC * CRP + wA * ADJ + wG * G
        if polish or stg == nst - 1 or stg == 0:
            best = cur
            best_map[:] = mp
        for it in range(iters):
            if polish:
                T = 0.0
                s = free[(it // 25) % nf]
                old = mp[s]
                new = it % 25
                if new >= old:
                    new += 1
            else:
                T = st_T0[stg] + (st_T1[stg] - st_T0[stg]) * it / iters
                s = free[np.random.randint(nf)]
                old = mp[s]
                new = np.random.randint(25)
                if new >= old:
                    new += 1
            tickbox[0] += 1
            dLM, nt = _movew(s, new, text, n, occ_ptr, occ, w, TB, stamp, tickbox[0], starts, gstamp, gstarts,
                             use_g, maxwl, pref_ptr, pref_words, wlet, woff, wlen, dcnt, mark, touched)
            c = csz[s]
            dC = (_crp_L(kL[old] - 1, nL[old] - c, apL[old], logapL[old], lgA[old])
                  + _crp_L(kL[new] + 1, nL[new] + c, apL[new], logapL[new], lgA[new])
                  - _crp_L(kL[old], nL[old], apL[old], logapL[old], lgA[old])
                  - _crp_L(kL[new], nL[new], apL[new], logapL[new], lgA[new]))
            dA = 0.0
            ps = prev_s[s]
            if ps >= 0:
                dA += A[prev_g[s], mp[ps], new] - A[prev_g[s], mp[ps], old]
            ns = next_s[s]
            if ns >= 0:
                dA += A[next_g[s], new, mp[ns]] - A[next_g[s], old, mp[ns]]
            d = wL * dLM + wC * dC + wA * dA
            if d > 0.0 or (T > 0.0 and np.random.random() < math.exp(d / T)):
                mp[s] = new
                nL[old] -= c
                nL[new] += c
                kL[old] -= 1
                kL[new] += 1
                cur += d
                if cur > best:
                    best = cur
                    best_map[:] = mp
            else:
                for j in range(occ_ptr[s], occ_ptr[s + 1]):
                    text[occ[j]] = old
            for a in range(nt):
                dcnt[touched[a]] = 0.0
                mark[touched[a]] = 0
    w = st_w[nst - 1]
    text2 = np.empty(n, np.int64)
    for i in range(n):
        text2[i] = best_map[sym[i]]
    LM = _lmw_full(text2, n, w, TB)
    _, CRP, ADJ, G = _components(best_map, sym, n, k, csz, prev_s, prev_g, 4, TB, A, apL, logapL,
                                 lgA, pref_ptr, pref_words, wlet, woff, wlen, wbonus, wcap)
    return wL * LM + wC * CRP + wA * ADJ, best_map


@njit(parallel=True, cache=True)
def _multi_pinned(R, seeds, init_maps, sym, n, k, free, occ_ptr, occ, csz, prev_s, prev_g, next_s, next_g, TB,
                  A, apL, logapL, lgA, pref_ptr, pref_words, wlet, woff, wlen, wbonus, wcap, maxwl, wL, wC, wA, wG,
                  st_w, st_iters, st_T0, st_T1, polish_sweeps):
    scores = np.empty(R)
    maps = np.empty((R, k), np.int64)
    for r in prange(R):
        sc, mp = _anneal_pinned(sym, n, k, free, occ_ptr, occ, csz, prev_s, prev_g, next_s, next_g, TB, A,
                                apL, logapL, lgA, pref_ptr, pref_words, wlet, woff, wlen, wbonus, wcap, maxwl,
                                wL, wC, wA, wG, st_w, st_iters, st_T0, st_T1, seeds[r], init_maps[r],
                                polish_sweeps)
        scores[r] = sc
        maps[r] = mp
    return scores, maps


def pins_for(cipher, anchor):
    """symbol index -> letter for the anchor laid over cipher[:len(anchor)]; None if inconsistent."""
    vals, sym = np.unique(np.asarray(cipher, np.int64), return_inverse=True)
    pin = {}
    for i, ch in enumerate(anchor):
        s, L = int(sym[i]), ord(ch) - 97
        if pin.get(s, L) != L:
            return None
        pin[s] = L
    return pin


def solve_pinned(cipher, anchor, seed, cfg=None):
    """The M8.9 base solve (screened restarts, staged order 4 -> 7, greedy polish) with the anchor pinned."""
    cfg = cfg or cfg_base()
    M = K.lm()
    TB = _TB(M)
    vals, sym, k, occ_ptr, occ, csz, prev_s, prev_g, next_s, next_g = prepare(cipher)
    n = len(sym)
    pin = pins_for(cipher, anchor)
    pinned = np.zeros(k, bool)
    pinned[list(pin)] = True
    free = np.nonzero(~pinned)[0].astype(np.int64)
    pinit = M["pinit"]
    theta = est_theta(n, k, pinit, M["eng"])
    apL = theta * pinit
    logapL = np.log(apL)
    lgA = np.array([math.lgamma(a) for a in apL])
    pref_ptr, pref_words, wlet, woff, wlen, wbonus, wcap, maxwl = word_tables([])
    rng = np.random.default_rng(seed)

    def inits(R):
        m = rng.choice(26, size=(R, k), p=pinit).astype(np.int64)
        for s, L in pin.items():
            m[:, s] = L
        return m

    common = (sym, n, k, free, occ_ptr, occ, csz, prev_s, prev_g, next_s, next_g, TB, M["A"], apL, logapL, lgA,
              pref_ptr, pref_words, wlet, woff, wlen, wbonus, wcap, maxwl, cfg["wL"], cfg["wC"], cfg["wA"], 0.0)
    st = cfg["stages"]
    R, R1 = int(cfg["restarts"]), int(cfg["screen_restarts"])
    t0 = time.time()
    # screened restarts: R1 cheap first-stage runs, re-scored under the last stage's objective; best R go on
    sw, si, s0, s1, _, _ = _stage_arrays(st[:1])
    _, maps1 = _multi_pinned(R1, rng.integers(1, 2 ** 31 - 1, R1).astype(np.int64), inits(R1), *common,
                             sw, si, s0, s1, 0)
    wlast = np.asarray(st[-1]["w"], float)

    def J(m_):
        c = _components(m_, sym, n, k, csz, prev_s, prev_g, 4, TB, M["A"], apL, logapL, lgA,
                        pref_ptr, pref_words, wlet, woff, wlen, wbonus, wcap)
        return cfg["wL"] * _lmw_full(m_[sym], n, wlast, TB) + cfg["wC"] * c[1] + cfg["wA"] * c[2]

    keep = np.argsort(-np.array([J(m_) for m_ in maps1]))[:R]
    sw, si, s0, s1, _, _ = _stage_arrays(st[1:])
    scores, maps = _multi_pinned(R, rng.integers(1, 2 ** 31 - 1, R).astype(np.int64),
                                 np.ascontiguousarray(maps1[keep]), *common, sw, si, s0, s1, int(cfg["polish"]))
    b = int(np.argmax(scores))
    mp = maps[b]
    dec = mp[sym]
    full = float(_lm_full(dec, n, 7, TB))
    head = float(_lm_full(dec[:NPIN + CTX], NPIN + CTX, 7, TB))
    S = (full - head) / (n - NPIN - CTX)
    agree = float(np.mean([(maps[r][free] == mp[free]).mean() for r in range(R) if r != b]))
    return {"S": S, "J": float(scores[b]), "secs": round(time.time() - t0, 1), "n_free": int(len(free)),
            "n_pinned_positions": int(np.isin(sym, np.nonzero(pinned)[0]).sum()), "restart_agreement": agree,
            "text": "".join(chr(97 + x) for x in dec)}


# ============================================================================================ build
def _seed(s):
    import zlib
    return zlib.crc32(s.encode()) % (2 ** 31)


def encoder(n, ratio):
    """(key length, re-use alpha) for a shape; read from M8.9's cache if present, else tuned and cached here."""
    ck = f"{n}_{ratio}_prose"
    theirs = ROOT / "data/derived/keyless_b3/encoder_cache.json"
    mine = OUT / "encoder_cache.json"
    for f in (theirs, mine):
        if f.exists():
            c = json.loads(f.read_text())
            if ck in c:
                return int(c[ck][0]), float(c[ck][1])
    Kl, a = K.tune_encoder(n, ratio, "prose", seed=7919 * n + int(ratio * 1000))
    c = json.loads(mine.read_text()) if mine.exists() else {}
    c[ck] = [Kl, a]
    mine.write_text(json.dumps(c, indent=1))
    return Kl, a


def decoy_anchors(rng, D):
    """D random 20-letter stretches of held-out period prose (the same pool the synthetic plaintexts use)."""
    books, _ = K.heldout()
    out = []
    while len(out) < D:
        L = books[int(rng.integers(len(books)))][1]
        s = int(rng.integers(0, len(L) - NPIN))
        out.append("".join(chr(97 + int(x)) for x in L[s:s + NPIN]))
    return out


def build():
    """Control ciphers (per shape), their true anchors, and the decoy lists for control and real ciphers."""
    OUT.mkdir(parents=True, exist_ok=True)
    RUNS.mkdir(exist_ok=True)
    spec = {"shapes": {}, "real": {}}
    for tag, (n, kd) in SHAPES.items():
        ratio = round(kd / n, 3)
        Kl, a = encoder(n, ratio)
        ctl = []
        i = 0
        while len(ctl) < N_CONTROL:
            rng = np.random.default_rng(_seed(f"m856|{tag}|{i}"))
            i += 1
            p = K.plaintext(rng, n, "prose")
            c = K.encode(rng, p, Kl, a)
            if abs(len(set(c.tolist())) / n - ratio) > 0.02 or len(set(c[:NPIN].tolist())) < NPIN:
                continue
            true = "".join(chr(97 + int(x)) for x in p[:NPIN])
            dec = decoy_anchors(np.random.default_rng(_seed(f"m856|decoy|{tag}|{len(ctl)}")), N_DECOY)
            ctl.append({"cid": f"{tag}_c{len(ctl)}", "cipher": c.tolist(), "plain": "".join(chr(97 + int(x)) for x in p),
                        "true": true, "decoys": dec, "distinct": len(set(c.tolist()))})
        spec["shapes"][tag] = {"n": n, "distinct": kd, "ratio": ratio, "K": Kl, "alpha": a, "controls": ctl}
        spec["real"][tag] = {"decoys": decoy_anchors(np.random.default_rng(_seed(f"m856|realdecoy|{tag}")), N_DECOY)}
    (OUT / "build.json").write_text(json.dumps(spec))
    print({t: (s["K"], round(s["alpha"], 2), len(s["controls"])) for t, s in spec["shapes"].items()})


def jobs(stage):
    spec = json.loads((OUT / "build.json").read_text())
    J = []
    if stage == "control":
        # interleave shapes and ciphers so partial runs are balanced
        for i in range(N_CONTROL):
            for tag in SHAPES:
                c = spec["shapes"][tag]["controls"][i]
                J.append({"id": f"{c['cid']}|true", "tag": tag, "cid": c["cid"], "role": "true", "anchor": c["true"],
                          "cipher": c["cipher"]})
                for d, a in enumerate(c["decoys"]):
                    J.append({"id": f"{c['cid']}|d{d}", "tag": tag, "cid": c["cid"], "role": "decoy", "anchor": a,
                              "cipher": c["cipher"]})
    elif stage == "real":
        assert (OUT / "frozen.json").exists(), "freeze first"
        C = ciphers()
        for tag in SHAPES:
            J.append({"id": f"{tag}|pilgrim", "tag": tag, "cid": tag, "role": "pilgrim", "anchor": CRIB,
                      "cipher": C[tag].tolist()})
            for d, a in enumerate(spec["real"][tag]["decoys"]):
                J.append({"id": f"{tag}|d{d}", "tag": tag, "cid": tag, "role": "decoy", "anchor": a,
                          "cipher": C[tag].tolist()})
    elif stage == "timing":
        c = spec["shapes"]["B3"]["controls"][0]
        J.append({"id": "timing", "tag": "B3", "cid": c["cid"], "role": "true", "anchor": c["true"],
                  "cipher": c["cipher"]})
    return J


def done_ids(stage):
    ids = set()
    for f in RUNS.glob(f"{stage}.w*.jsonl"):
        for line in f.read_text().splitlines():
            if line.strip():
                ids.add(json.loads(line)["id"])
    return ids


def run(stage, worker, nworkers):
    RUNS.mkdir(parents=True, exist_ok=True)
    J = jobs(stage)
    done = done_ids(stage)
    out = RUNS / f"{stage}.w{worker}.jsonl"
    for j, job in enumerate(J):
        if j % nworkers != worker or job["id"] in done:
            continue
        r = solve_pinned(np.asarray(job["cipher"], np.int64), job["anchor"], seed=_seed(job["id"]))
        rec = {k: job[k] for k in ("id", "tag", "cid", "role", "anchor")}
        rec.update(r)
        with out.open("a") as fh:
            fh.write(json.dumps(rec) + "\n")
        print(f"[{time.strftime('%H:%M:%S')}] {job['id']} S={r['S']:.4f} secs={r['secs']}", flush=True)


# ============================================================================================ freeze / score
def load(stage):
    R = []
    for f in sorted(RUNS.glob(f"{stage}.w*.jsonl")):
        R += [json.loads(x) for x in f.read_text().splitlines() if x.strip()]
    return R


def zscores(recs):
    """Per cipher: z of the anchor of interest against all decoys, and leave-one-out z of each decoy."""
    by = {}
    for r in recs:
        by.setdefault(r["cid"], []).append(r)
    out = {}
    for cid, rs in by.items():
        d = np.array([r["S"] for r in rs if r["role"] == "decoy"])
        main = [r for r in rs if r["role"] != "decoy"]
        loo = []
        for i in range(len(d)):
            o = np.delete(d, i)
            loo.append((d[i] - o.mean()) / o.std(ddof=1))
        z = (main[0]["S"] - d.mean()) / d.std(ddof=1) if main and len(d) > 2 else None
        rank_p = (1 + int((d >= main[0]["S"]).sum())) / (1 + len(d)) if main else None
        out[cid] = {"tag": rs[0]["tag"], "z": z, "rank_p": rank_p, "loo": loo, "n_decoys": int(len(d)),
                    "S_main": main[0]["S"] if main else None, "S_decoy_mean": float(d.mean()) if len(d) else None}
    return out


def freeze():
    spec = json.loads((OUT / "build.json").read_text())
    Z = zscores(load("control"))
    fr = {"frozen_at": time.strftime("%Y-%m-%d %H:%M"), "alpha_fw": ALPHA_FW, "alpha_test": ALPHA_TEST,
          "n_control": N_CONTROL, "n_decoy": N_DECOY, "statistic": "S = order-7 LM per letter at positions 26..n-1",
          "config": "keyless_b3 frozen 'base' (screen 32, keep 4, order 4 then 7, polish 3)", "shapes": {}}
    for tag in SHAPES:
        zs = [v for v in Z.values() if v["tag"] == tag]
        complete = [v for v in zs if v["n_decoys"] == N_DECOY and v["z"] is not None]
        null = np.concatenate([v["loo"] for v in complete])
        thr = float(np.quantile(null, 1 - ALPHA_TEST))
        tz = np.array([v["z"] for v in complete])
        power = float((tz > thr).mean())
        lo, hi = _wilson(int((tz > thr).sum()), len(tz))
        fr["shapes"][tag] = {"threshold_z": thr, "null_n": int(len(null)), "null_max": float(null.max()),
                             "control_n": len(complete), "control_z": [round(float(x), 3) for x in tz],
                             "control_rank_p": [v["rank_p"] for v in complete],
                             "power": power, "power_ci95": [lo, hi],
                             "band_if_null": "closed" if power >= 0.8 else
                             ("evidence against" if power >= 0.5 else "too weak to decide"),
                             "ratio": spec["shapes"][tag]["ratio"]}
    (OUT / "frozen.json").write_text(json.dumps(fr, indent=1))
    print(json.dumps(fr["shapes"], indent=1))


def _wilson(k, n, z=1.96):
    if n == 0:
        return [0.0, 1.0]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 3), round(min(1.0, c + h), 3)]


def report():
    fr = json.loads((OUT / "frozen.json").read_text())
    ctl = load("control")
    real = load("real")
    Zr = zscores(real)
    res = {"frozen": fr, "real": {}}
    for tag in SHAPES:
        v = Zr.get(tag)
        if not v:
            continue
        p = [r for r in real if r["tag"] == tag and r["role"] == "pilgrim"][0]
        thr = fr["shapes"][tag]["threshold_z"]
        res["real"][tag] = {"z": v["z"], "rank_p": v["rank_p"], "threshold_z": thr, "passes": bool(v["z"] > thr),
                            "S_pilgrim": v["S_main"], "S_decoy_mean": v["S_decoy_mean"], "n_decoys": v["n_decoys"],
                            "restart_agreement": p["restart_agreement"], "text": p["text"],
                            "band": "find candidate (A2+ needed)" if v["z"] > thr else fr["shapes"][tag]["band_if_null"]}
    # control diagnostics: did the true anchor lead the solver to the plaintext?
    spec = json.loads((OUT / "build.json").read_text())
    plain = {c["cid"]: c["plain"] for s in spec["shapes"].values() for c in s["controls"]}
    acc = {}
    for r in ctl:
        if r["role"] == "true":
            t, p = r["text"], plain[r["cid"]]
            acc.setdefault(r["tag"], []).append(float(np.mean([a == b for a, b in zip(t[NPIN:], p[NPIN:])])))
    res["control_true_anchor_accuracy_beyond_anchor"] = {k: [round(x, 3) for x in v] for k, v in acc.items()}
    res["secs_per_solve_median"] = float(np.median([r["secs"] for r in ctl + real]))
    (ROOT / "results/crib_anchor.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "text"} for k, v in res["real"].items()}, indent=1))
    print(res["control_true_anchor_accuracy_beyond_anchor"])


def skeleton():
    """Descriptive, not a test: the letters Pilgrim's phrase forces wherever its 20 numbers recur.

    Writes results/crib_anchor_skeleton.json and prints each cipher in 78-letter lines ('.' = not fixed).
    """
    import collections
    c = json.loads((ROOT / "data/ciphers.json").read_text())
    out = {}
    for k in ("b1", "b3"):
        nums = c[k]
        m = {}
        for i, ch in enumerate(CRIB):
            m.setdefault(nums[i], ch)
        later = [m[n] for n in nums[len(CRIB):] if n in m]
        text = "".join(m.get(n, ".") for n in nums)
        out[k.upper()] = {
            "n": len(nums),
            "fixed_positions": sum(n in m for n in nums),
            "fixed_after_opening": len(later),
            "letters_after_opening": dict(collections.Counter(later).most_common()),
            "skeleton": text,
        }
        print(k.upper(), out[k.upper()]["fixed_positions"], "of", len(nums), "fixed;",
              out[k.upper()]["letters_after_opening"])
        for j in range(0, len(text), 78):
            print(text[j:j + 78])
    (ROOT / "results/crib_anchor_skeleton.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["build", "run", "freeze", "report", "skeleton"])
    ap.add_argument("which", nargs="?")
    ap.add_argument("--worker", type=int, default=0)
    ap.add_argument("--nworkers", type=int, default=1)
    a = ap.parse_args()
    if a.stage == "build":
        build()
    elif a.stage == "run":
        run(a.which, a.worker, a.nworkers)
    elif a.stage == "freeze":
        freeze()
    elif a.stage == "skeleton":
        skeleton()
    else:
        report()
