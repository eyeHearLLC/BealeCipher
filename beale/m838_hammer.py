"""M8.38 (ledger H254, H255): Carl Hammer's 1970 study (NSA DOCID 656733) replicated with nulls and planted controls.

Hammer (Third Annual Simulation Symposium, Tampa, 14 Jan 1970; CACM 14(1):3-14, 1971) concluded that (1) B1 and B3
are "for real", (2) they were very probably encoded by letter counting without spaces, and (3) the key is English,
not Latin. None of his tests had a null distribution or a planted control. This module rebuilds his statistics
(beale/m838_stats.py), puts each against fabricated sequences (the project's fitted fabrication model F and F with a
human digit layer) and genuine encodings (M3 encoders on Beale's DoI and on period books, by word and by letter
count; the fitted genuine encoders of results/B3_fabrication_model.md), freezes thresholds and power, and only then
scores B1, B1 part 2 and B3. H255 (his twelve Magna Carta keys) is in beale/m838_h255.py.

Commands (`NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m838_hammer <cmd>`):
    transcribe  hammer_printed.json (hand transcription, beale/m838_printed.py)
    reproduce   step 1: statistics on B2 and simulated RS, PS, S1-S3, then B1 and B3 (raw values only, to compare
                with his printed ones) -> reproduce.json
    sims        steps 2-3: null, control and fitted-genuine sets per target, features, Hammer's calls, ratios
                (resumable per target) -> sims/<target>.npz
    calib       thresholds and power from nulls and controls only -> calib.json, lda_<target>.npz
    freeze      calib + H255 calibration -> frozen.json (then commit, then score)
    score       (after the freeze commit) the real ciphers -> real.json
    report      results/hammer_replication.{md,json}
Log: data/derived/hammer_replication/run.log. Stop a long step with `touch data/derived/hammer_replication/STOP`.
"""
import hashlib
import json
import os
import sys
import time
import zlib
from datetime import datetime
from pathlib import Path

os.environ.setdefault("NUMBA_NUM_THREADS", "2")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import m838_stats as M  # noqa: E402
from beale import stats as S  # noqa: E402

OUT = ROOT / "data/derived/hammer_replication"
LOG = OUT / "run.log"
SIMS = OUT / "sims"
POST = OUT / "post"
RES_MD = ROOT / "results/hammer_replication.md"
RES_JSON = ROOT / "results/hammer_replication.json"

ALPHA = 0.01
ERR = 0.01           # B2-like off-by-one slip rate for planted controls (as M8.3, M8.31)
N_TRAIN = 3000       # per class, for the discriminant (null: half F, half F + human layer)
N_EVAL_NULL = 10000  # per null kind (F_post, F_human): 20,000 null sequences per target
N_EVAL_CTRL = 4000   # M3 genuine encodings per target (8 cells of 500: 4 keys x 2 encoders)
N_GPOST = 2000       # fitted genuine encoders per target (4 models x 500)
SIGNATURES = ["summary", "runs", "logsort", "autoreg", "kasiski", "modulo", "mod26_cross", "all"]
HAMMER_READ = ["H_autoreg", "H_kasiski", "H_modulo", "H_runs7"]
N_TESTS = len(SIGNATURES) + len(HAMMER_READ)   # 12 tests per target -> family-wise alpha / 12 each
KEYS = ["doi_word", "doi_letter", "book_word", "book_letter"]
ENCS = ["table", "scan"]
GEN = ["G_scan_E", "G_scan_N", "G_table_E", "G_table_N"]
TARGET_ORDER = ["B1", "B1p2", "B1p2_207", "B3", "B2"]
TNAME = {"B1": "B1 (520)", "B1p2": "B1 part 2 = B1[206:] (314)", "B1p2_207": "B1[207:] (313; boundary check)",
         "B3": "B3 (618)", "B2": "B2 (763; known genuine check)"}


def log(msg):
    OUT.mkdir(parents=True, exist_ok=True)
    line = f"{datetime.now().isoformat(timespec='seconds')} {msg}"
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def seed(*parts):
    return zlib.crc32(":".join(str(p) for p in parts).encode())


def stop_requested():
    return (OUT / "STOP").exists()


def targets():
    C = S.load_ciphers()
    b1 = np.array(C["B1"], np.int64)
    return {"B1": b1, "B1p2": b1[206:], "B1p2_207": b1[207:], "B3": np.array(C["B3"], np.int64),
            "B2": np.array(C["B2"], np.int64)}


def shape(t):
    """(length, key limit = the target's largest number) without touching the real values beyond n and max."""
    T = targets()[t]
    return len(T), int(T.max())


# =============================================================================== DoI streams (Beale's numbering)
def doi_words():
    d = json.loads((ROOT / "data/derived/doi_beale.json").read_text())
    return [e["word"] for e in d["words"]]


_DOI = None


def doi_streams():
    global _DOI
    if _DOI is None:
        _DOI = M.key_streams(doi_words())
    return _DOI


# =============================================================================== transcription
def transcribe():
    from beale.m838_printed import printed
    OUT.mkdir(parents=True, exist_ok=True)
    p = printed()
    (OUT / "hammer_printed.json").write_text(json.dumps(p, indent=1))
    log(f"transcribe: hammer_printed.json written ({len(p['table3']['rows'])} Table 3 rows, "
        f"{len(p['table1']['rows'])} Table 1 rows)")


# =============================================================================== CRYPTS options (S1, S2, S3)
def crypts(plain, init, option, rng):
    """Hammer's CRYPTS program (p. 8). init: key word initials (0..25) numbered from 1.
    1: always search from word 1 (lowest position); missing letter -> dummy numbers 1, 2, 3, ...
    2: per letter, resume after the position last used for that letter, wrapping; missing -> next letter.
    3: a uniformly random word with the letter; missing -> next letter."""
    pos = [np.nonzero(init == L)[0] + 1 for L in range(26)]
    out, last, dummy = [], {}, 0
    for L in plain:
        L = int(L)
        if option == 1:
            if len(pos[L]):
                out.append(int(pos[L][0]))
            else:
                dummy += 1
                out.append(dummy)
            continue
        while len(pos[L]) == 0:
            L = (L + 1) % 26
        P = pos[L]
        if option == 2:
            j = int(np.searchsorted(P, last.get(L, 0), side="right")) % len(P)
            out.append(int(P[j]))
            last[L] = int(P[j])
        else:
            out.append(int(P[rng.integers(0, len(P))]))
    return np.array(out, np.int64)


# =============================================================================== step 1: reproduce
def describe(a, calls):
    a = np.asarray(a, np.int64)
    f = M.features(a, M.ENG_HAMMER)
    up, dn = M.runs_counts(a)
    s = M.SIG_SLICES
    return {"N": len(a), "mean": round(float(f[0]), 1), "sigma": round(float(f[1]), 1),
            "range": f"{int(a.min())}-{int(a.max())}",
            "runs": [f"{u}/{d}" for u, d in zip(up, dn)],
            "logsort_A": round(float(f[s["logsort"][0]]), 3), "logsort_B": round(float(f[s["logsort"][0] + 1]), 3),
            "logsort_S": round(float(f[s["logsort"][0] + 2]), 3),
            "autoregression": calls.autoreg(f[M.FRAME_SLICE[0]:M.FRAME_SLICE[1]]),
            "kasiski": calls.kasiski(a),
            "modulo": calls.modulo(f[s["modulo"][0]:s["modulo"][1]])}


def _cmp_row(printed_t2, key, ours):
    return {"printed": {k: printed_t2[k][key] for k in ("N", "mean", "sigma", "range", "logsort_A", "logsort_B",
                                                         "logsort_S")} | {
        "runs": printed_t2["runs"][key], "autoregression": printed_t2["autoregression"][key],
        "kasiski": printed_t2["kasiski"][key], "modulo": printed_t2["modulo"][key]}, "ours": ours}


def sim_summary(rows):
    """median and 5-95% range of each numeric statistic over simulated replicates; list stats as the share of
    replicates calling each value, top 5."""
    out = {}
    for k in ("mean", "sigma", "logsort_A", "logsort_B", "logsort_S"):
        v = np.array([r[k] for r in rows], float)
        out[k] = [round(float(np.median(v)), 3), round(float(np.quantile(v, 0.05)), 3),
                  round(float(np.quantile(v, 0.95)), 3)]
    for k in ("autoregression", "kasiski", "modulo"):
        cnt = np.array([len(r[k]) for r in rows])
        out[k + "_count"] = [float(np.median(cnt)), int(np.quantile(cnt, 0.05)), int(np.quantile(cnt, 0.95))]
    r7 = np.array([sum(int(x.split("/")[0]) + int(x.split("/")[1]) for x in r["runs"][6:]) for r in rows])
    out["runs_ge7"] = [float(np.median(r7)), int(np.quantile(r7, 0.05)), int(np.quantile(r7, 0.95))]
    return out


def reproduce():
    from beale.m3_models import LETTERS
    pr = json.loads((OUT / "hammer_printed.json").read_text())
    t2 = pr["table2"]
    res = {"readings": {}, "table2": {}, "simulated": {}, "table3_line13": {}, "notes": []}
    T = targets()
    rng = np.random.default_rng(seed("reproduce"))
    st = doi_streams()
    init = st["I"]
    # --- B2 first (known genuine), then simulated sets, then B1 and B3 (raw values only)
    calls = {t: M.calls_for(len(T[t])) for t in ("B1", "B2", "B3")}
    res["table2"]["B2"] = _cmp_row(t2, "B2", describe(T["B2"], calls["B2"]))
    # Hammer's B2 had no 1005 (Hart's -11 correction): the same with 1005 -> 994
    b2h = np.where(T["B2"] == 1005, 994, T["B2"])
    res["table2"]["B2_1005_to_994"] = {"ours": describe(b2h, calls["B2"])}
    reps = 300
    sims = {"RS": lambda: rng.integers(1, 547, 500),
            "PS": lambda: np.maximum(1, np.round(rng.exponential(285, 500))).astype(np.int64)}
    for opt in (1, 2, 3):
        def mk(opt=opt):
            s0 = int(rng.integers(0, len(LETTERS) - 500))
            return crypts(np.asarray(LETTERS[s0:s0 + 424], np.int64), init, opt, rng)
        sims[f"S{opt}"] = mk
    for k, f in sims.items():
        rows = [describe(f(), M.calls_for(500 if k in ("RS", "PS") else 424)) for _ in range(reps)]
        res["simulated"][k] = {"how": {"RS": "uniform integers 1..546, n = 500",
                                       "PS": "exponential, mean 285, rounded, min 1, n = 500 (Hammer's 'Poisson' "
                                             "numbers: his sigma 298 ~ mean 285, the exponential's signature)",
                                       "S1": "CRYPTS option 1, 424 English letters (period corpus) on Beale's DoI",
                                       "S2": "CRYPTS option 2, same", "S3": "CRYPTS option 3, same"}[k],
                               "replicates": reps, "summary": sim_summary(rows),
                               "printed": {kk: (t2[kk][k] if kk in t2 and isinstance(t2[kk], dict) else None)
                                           for kk in ("mean", "sigma", "range", "logsort_A", "logsort_B",
                                                      "logsort_S", "autoregression", "kasiski", "modulo")}}
    # --- B1 and B3: raw statistic values only (Hammer's printed values were public before this design)
    for t in ("B1", "B3"):
        res["table2"][t] = _cmp_row(t2, t, describe(T[t], calls[t]))
    # --- CRYPTT methods I-IV on Beale's DoI (Table 3 line 13)
    t3 = {r["line"]: r for r in pr["table3"]["rows"]}
    for t in ("B2", "B1", "B3"):
        r = M.method_chi2(T[t], st)
        res["table3_line13"][t] = {"printed": t3["13"][t], "ours": {m: round(r[m][0], 1) for m in r},
                                   "per_lag": {m: [round(x, 1) for x in r[m][1]] for m in r},
                                   "letters_per_lag": {m: r[m][2] for m in r},
                                   "ratio_I_III": {"printed": round(t3["13"][t]["I"] / t3["13"][t]["III"], 2),
                                                   "ours": round(r["I"][0] / r["III"][0], 2)}}
    res["table3_line13"]["B2"]["known_solution_chi2"] = {"printed": 73,
                                                         "ours_lag0": round(M.method_chi2(T["B2"], st)["I"][1][5], 1)}
    ps = [M.ratio_I_III(np.maximum(1, np.round(rng.exponential(285, 500))).astype(np.int64), st) for _ in range(300)]
    res["table3_line13"]["PS_sim"] = {"printed_ratio": round(278 / 50, 2), "ours_median": round(float(np.median(ps)), 2),
                                      "ours_5_95": [round(float(np.quantile(ps, 0.05)), 2),
                                                    round(float(np.quantile(ps, 0.95)), 2)]}
    # --- printed pseudotexts (B1 against the DoI, unlagged)
    L1 = "".join(chr(97 + st["I"][x - 1]) if 1 <= x <= len(st["I"]) else " " for x in T["B1"][:60]).upper()
    L3 = "".join(chr(97 + st["III"][x - 1]) if 1 <= x <= len(st["III"]) else " " for x in T["B1"][:60]).upper()
    res["pseudotexts"] = {"B1_method_I": {"printed": pr["text"]["p12_B1_method_I_pseudotext"], "ours": L1},
                          "B1_method_III": {"printed": pr["text"]["p13_B1_method_III_pseudotext"], "ours": L3}}
    # --- DoI first-letter counts vs Cryptologia Table I; B2 plaintext counts; Table II (B2 elements)
    from beale.b2_plaintext import LETTERS as B2L
    ti = pr["cryptologia_1979"]["table_I"]
    ours_doi = {chr(97 + k): int((st["I"] == k).sum()) for k in range(26)}
    ours_b2c = {chr(97 + k): int(sum(1 for ch in B2L if ch == chr(97 + k))) for k in range(26)}
    res["cryptologia_table_I"] = {
        "DOI_total": {"printed": ti["DOI_n"]["total"], "ours": len(st["I"])},
        "DOI_diffs": {k: [ti["DOI_n"][k], ours_doi[k]] for k in ours_doi if ti["DOI_n"].get(k, 0) != ours_doi[k]},
        "B2C_diffs": {k: [ti["B2C_n"][k], ours_b2c[k]] for k in ours_b2c if ti["B2C_n"].get(k, 0) != ours_b2c[k]}}
    t2b = pr["cryptologia_1979"]["table_II"]
    first = {}
    for x, ch in zip(T["B2"], B2L):
        first.setdefault(ch, [])
        if int(x) not in first[ch]:
            first[ch].append(int(x))
    diffs = {}
    for ch, lst in t2b["sorted"].items():
        o = sorted(first.get(ch, []))
        if o != lst:
            diffs[ch] = {"printed_only": sorted(set(lst) - set(o)), "ours_only": sorted(set(o) - set(lst))}
    ev = sum(1 for v in {int(x) for x in T["B2"]} if v % 2 == 0)
    distinct = len({int(x) for x in T["B2"]})
    res["cryptologia_table_II"] = {"letters_differing": diffs, "distinct": {"printed": 179, "ours": distinct},
                                   "even_odd": {"printed": [95, 84], "ours": [ev, distinct - ev]},
                                   "tokens_below": {k: [v, int((T["B2"] < int(k)).sum())]
                                                    for k, v in pr["cryptologia_1979"]["text"]["tokens_below"].items()}}
    res["readings"] = {
        "runs": "maximal stretches of same-sign steps; length = number of steps (B1 exact)",
        "logsort": "ln x(r) = ln A + B ln r; A = e^intercept, S = residual sd in ln units (B1, B2 exact)",
        "autoreg": "frame ANOVA at alpha 0.05 (not reproduced; see report); ACF kept as second reading",
        "kasiski": "next-occurrence distances, binomial upper tail < 0.05 (B1, B2 exact; B3 19 of 14, 19)",
        "modulo": "x mod m, m = 2..25, chi-square vs uniform, alpha 0.005 (B3 exact, B1 one extra)",
        "cryptt": "Pearson chi-square vs Hammer's English table over non-blank letters, averaged over lags"}
    (OUT / "reproduce.json").write_text(json.dumps(res, indent=1, default=int))
    log("reproduce: reproduce.json written")
    return res


# =============================================================================== fitted models (posteriors)
_ABC = {}


def post_TH(tag, model, n_draws, rseed=11):
    """Posterior parameter draws of a b3_fabrication_model model fitted to `tag` ("B3" or "B1P2"), re-created exactly
    as beale.human_random.posterior_TH does (cached prior tables and importance-sampling draws of
    data/derived/b3_fabrication, read only), resampled n_draws times by weight; cached here."""
    POST.mkdir(parents=True, exist_ok=True)
    f = POST / f"post_{tag}_{model}_{n_draws}_{rseed}.npy"
    if f.exists():
        return np.load(f)
    from beale import b3_fabrication_model as BF
    if tag == "B3":
        obs_c, Nref, Nis, Lmax = BF.B3, BF.N_REF, BF.N_IS, 2000
    else:
        obs_c, Nref, Nis, Lmax = BF.B1P2, BF.N_REF // 2, BF.N_IS // 2, 3500
    for m in BF.MAIN:   # read-only: refuse to build tables that are not cached
        assert (BF.CACHE / f"ref_{tag}_{m}_{Nref}.npz").exists(), f"missing cached table for {tag} {m}"
    n = len(obs_c)
    obs = BF.stat_vec(np.asarray(obs_c, np.int64))
    if tag not in _ABC:
        tables = {m: BF.build_table(m, Nref, n, seed=1000 + 17 * list(BF.MODELS).index(m), Lmax=Lmax, tag=tag)
                  for m in BF.MAIN}
        abc = BF.Abc(tables, obs, BF.FIT_IDX)
        _ABC[tag] = (tables, abc, abc.dist(obs))
    tables, abc, d = _ABC[tag]
    i = BF.MAIN.index(model)
    loc, _ = abc.nearest_of(d, i, 2000)
    U, TH, X, w = BF.is_draws(model, tables[model][0][loc], Nis, n, Lmax, tag,
                              seed=5000 + 17 * list(BF.MODELS).index(model), abc=abc, obs=obs)
    D = abc.dist_X(X, obs)
    eps = 2.5
    acc = np.where(D < eps)[0]
    while (len(acc) == 0 or BF.is_evidence(D, w, eps)[3] < 100) and eps < 6:
        eps += 0.25
        acc = np.where(D < eps)[0]
    wa = w[acc] / w[acc].sum()
    rng = np.random.default_rng(rseed)
    pick = acc[rng.choice(len(acc), n_draws, p=wa)]
    np.save(f, TH[pick])
    (POST / f"post_{tag}_{model}_{n_draws}_{rseed}.json").write_text(json.dumps(
        {"eps": eps, "n_accepted": int(len(acc)), "ESS": float(BF.is_evidence(D, w, eps)[3])}, indent=1))
    return TH[pick]


def model_seqs(tag, model, n, B, rseed):
    from beale import b3_fabrication_model as BF
    TH = post_TH(tag, model, B, rseed)
    return np.asarray(BF.simulate_stats(model, TH, np.random.default_rng(rseed + 1), n, seqs=True), np.int64)


FIT_OF = {"B3": ("B3", 618), "B1p2": ("B1P2", 314), "B1p2_207": ("B1P2", 314), "B1": ("B1P2", 314),
          "B2": ("B3", 763)}


def _null_raw(t, kind, B, rseed):
    from beale import human_random as HR
    tag, n = FIT_OF[t]
    X = model_seqs(tag, "F", n, B, rseed)
    if t == "B1p2_207":
        X = np.ascontiguousarray(X[:, 1:])
    if t == "B1":
        P1 = HR.b1p1_model(B, rseed + 7, 206)
        X = np.ascontiguousarray(np.concatenate([P1, X], 1))
    if kind == "F_human":
        rng = np.random.default_rng(rseed + 3)
        X = HR.human_layer(X, HR.am_params(rng, B, 1.0, False), rseed + 5)
    return np.maximum(np.asarray(X, np.int64), 1)


def _conditioned(make, B, M, rseed):
    """draw batches from make(B, seed) until B rows have max <= M (the target's largest number)."""
    got, k = [], 0
    while sum(len(g) for g in got) < B:
        X = make(max(B, 500), rseed + 1000 * k)
        got.append(X[X.max(1) <= M])
        k += 1
        if k > 40:
            raise RuntimeError("range conditioning: acceptance too low")
    return np.concatenate(got)[:B]


def null_seqs(t, kind, B, rseed):
    """Fabricated sequences shaped like target t. F_post: posterior-predictive draws of the fitted fabrication model
    F (fitted to B3 for B3 and, unfitted, at B2's length for B2; fitted to B1[206:] for the part-2 targets; for B1,
    the fitted B1 part 1 alphabet-walk model (206) followed by F fitted to part 2 (314)). F_human: the same with the
    published-strength human digit layer of results/human_random.md (group means, full strength). Every set is
    conditioned on the target's range: rows whose largest number exceeds the target's are redrawn."""
    _, M = shape(t)
    return _conditioned(lambda b, s: _null_raw(t, kind, b, s), B, M, rseed)


def gpost_seqs(t, B, rseed):
    """genuine encoders fitted to the target (G_scan_E, G_scan_N, G_table_E, G_table_N; B/4 each), conditioned on
    the target's range. For B1 (no fitted genuine model of the whole cipher) the models fitted to B1[206:] are
    run at B1's length."""
    tag, n = FIT_OF[t]
    if t == "B1":
        n = 520
    _, M = shape(t)
    Xs, lab = [], []
    for j, m in enumerate(GEN):
        def make(b, s, m=m):
            X = model_seqs(tag, m, n, b, s)
            return np.maximum(X[:, 1:] if t == "B1p2_207" else X, 1)
        X = _conditioned(make, B // 4, M, rseed + 100 * j)
        Xs.append(X)
        lab += [m] * len(X)
    return np.concatenate(Xs), np.array(lab)


# =============================================================================== genuine controls (M3 encoders)
_KEYSRC = None


def key_sources():
    global _KEYSRC
    if _KEYSRC is None:
        from beale.m3_models import INIT, LETTERS
        st = doi_streams()
        _KEYSRC = {"doi_word": st["I"], "doi_letter": st["III"], "INIT": np.asarray(INIT, np.int64),
                   "LETTERS": np.asarray(LETTERS, np.int64)}
    return _KEYSRC


def key_stream(kind, L, rng):
    K = key_sources()
    if kind == "doi_word":
        return K["doi_word"][:min(L, len(K["doi_word"]))]
    if kind == "doi_letter":
        return K["doi_letter"][:L]
    src = K["INIT"] if kind == "book_word" else K["LETTERS"]
    s = int(rng.integers(0, len(src) - L - 1))
    return src[s:s + L]


def _table_encode(rng, plain, pos, gamma, mu):
    out, prev, cache = [], -1, {}
    for ch in plain:
        ch = int(ch)
        if len(pos[ch]) == 0:
            ch = next(c for c in sorted(range(26), key=lambda c: abs(c - ch)) if len(pos[c]))
        if ch not in cache:
            P = pos[ch]
            w = np.exp(-gamma * np.arange(len(P))) * np.where(P % 10 == 0, mu, 1.0)
            cache[ch] = (P, np.cumsum(w) / w.sum())
        P, cw = cache[ch]
        x = int(P[min(int(np.searchsorted(cw, rng.random())), len(P) - 1)])
        if x == prev and len(P) > 1:
            x = int(P[min(int(np.searchsorted(cw, rng.random())), len(P) - 1)])
        out.append(x)
        prev = x
    return out


def genuine(n, L, kind, enc, rng):
    """One genuine encoding: English plaintext (period corpus) encoded on a key of `kind` limited to L units, by the
    M3 table encoder (B2's habit: first occurrences weighted exp(-gamma r), marker words x mu) or the M3 scanning
    encoder (skip, k-th next occurrence, resets), with B2-like slips (1% off by one)."""
    from beale import m3_models as M3
    key = key_stream(kind, L, rng)
    Lk = len(key)
    pos = M3._positions(key, Lk)
    for _ in range(20):
        s0 = int(rng.integers(0, len(M3.LETTERS) - n - 60))
        plain = np.asarray(M3.LETTERS[s0:s0 + n + 50], np.int64)
        if enc == "table":
            p = M3.PRIORS["G_table"](rng, Lk)
            out = _table_encode(rng, plain[:n], pos, p["gamma"], p["mu"])
        else:
            p = M3.PRIORS["G_scan"](rng, Lk)
            p["L"] = Lk
            out = M3._scan(rng, n, p, pos, plain, Lk)
        if len(out) == n:
            break
    a = np.asarray(out, np.int64)
    flip = rng.random(n) < ERR
    a[flip] = np.clip(a[flip] + rng.choice([-1, 1], int(flip.sum())), 1, Lk)
    return a


def controls(t, B, rseed):
    n, L = shape(t)
    rng = np.random.default_rng(rseed)
    X, lab = [], []
    cells = [(k, e) for k in KEYS for e in ENCS]
    for i in range(B):
        k, e = cells[i % len(cells)]
        X.append(genuine(n, L, k, e, rng))
        lab.append(f"{k}|{e}")
    return np.array(X, np.int64), np.array(lab)


# =============================================================================== per-set statistics
def set_stats(X, n):
    """features, Hammer's four counts and the I/III ratio against Beale's DoI for every row."""
    X = np.ascontiguousarray(X, np.int64)
    F = np.array([M.features(x, M.ENG_HAMMER) for x in X])
    calls = M.calls_for(n)
    H = np.array([calls.counts(x, f) for x, f in zip(X, F)], np.int64)
    st = doi_streams()
    R = M.ratio_batch(X, np.full(len(X), X.shape[1], np.int64), st["I"], st["III"], M.ENG_HAMMER)
    return F, H, R


def sims(only=None):
    SIMS.mkdir(parents=True, exist_ok=True)
    for t in TARGET_ORDER:
        if only and t not in only:
            continue
        f = SIMS / f"{t}.npz"
        if f.exists():
            log(f"sims {t}: cached")
            continue
        if stop_requested():
            log("sims: STOP file found; stopping")
            return
        t0 = time.time()
        n, L = shape(t)
        out = {}
        nb = N_TRAIN // 2 + N_EVAL_NULL
        for kind in ("F_post", "F_human"):
            X = null_seqs(t, kind, nb, seed(t, kind) % 100000)
            F, H, R = set_stats(X, n)
            out[f"{kind}_F"], out[f"{kind}_H"], out[f"{kind}_R"] = F, H, R
            out[f"{kind}_max"] = X.max(1)
            log(f"sims {t}: {kind} {len(X)} sequences ({time.time() - t0:.0f}s)")
        X, lab = controls(t, N_TRAIN + N_EVAL_CTRL, seed(t, "ctrl"))
        F, H, R = set_stats(X, n)
        out["ctrl_F"], out["ctrl_H"], out["ctrl_R"], out["ctrl_lab"] = F, H, R, lab
        out["ctrl_max"] = X.max(1)
        log(f"sims {t}: controls {len(X)} ({time.time() - t0:.0f}s)")
        X, lab = gpost_seqs(t, N_GPOST, seed(t, "gpost") % 100000)
        F, H, R = set_stats(X, n)
        out["gpost_F"], out["gpost_H"], out["gpost_R"], out["gpost_lab"] = F, H, R, lab
        log(f"sims {t}: fitted genuine {len(X)} ({time.time() - t0:.0f}s)")
        # Hammer's own benchmarks at this length: pure random sequences (RS: uniform on 1..max; PS: exponential
        # with the fabricated null's mean)
        rng = np.random.default_rng(seed(t, "rand"))
        mu = float(np.mean(out["F_post_F"][:, 0]))
        RS = rng.integers(1, L + 1, (1000, n))
        PS = np.maximum(1, np.round(rng.exponential(mu, (1000, n)))).astype(np.int64)
        for k, X in (("RS", RS), ("PS", PS)):
            F, H, R = set_stats(X, n)
            out[f"{k}_F"], out[f"{k}_H"], out[f"{k}_R"] = F, H, R
        np.savez_compressed(f, **out)
        log(f"sims {t}: saved ({time.time() - t0:.0f}s)")


# =============================================================================== discriminants and thresholds
def transform(F):
    """features -> the scale the discriminant works on (logs for positive, skewed statistics)."""
    G = F.astype(np.float64).copy()
    s = M.SIG_SLICES
    G[:, 0:3] = np.log(np.maximum(G[:, 0:3], 1e-9))
    a, b = s["runs"]
    G[:, a:b] = G[:, a:b] / np.maximum(G[:, a:b].sum(1, keepdims=True), 1)
    a, b = s["logsort"]
    G[:, a] = np.log(np.maximum(G[:, a], 1e-9))
    a, b = M.FRAME_SLICE
    G[:, a:b] = np.log(np.maximum(G[:, a:b], 1e-6))
    a, b = s["modulo"]
    G[:, a:b] = np.log1p(np.maximum(G[:, a:b], 0))
    a, b = s["mod26_cross"]
    G[:, a:b] = np.log(np.maximum(G[:, a:b], 1e-6))
    return G


def sig_cols(sig):
    if sig == "all":
        return np.arange(M.N_FEAT)
    a, b = M.SIG_SLICES[sig]
    return np.arange(a, b)


def lda_fit(Gn, Gc, lam=0.2):
    mu = Gn.mean(0)
    sd = Gn.std(0) + 1e-9
    Zn, Zc = (Gn - mu) / sd, (Gc - mu) / sd
    keep = (Zn.std(0) > 1e-6)
    S_ = 0.5 * (np.cov(Zn[:, keep], rowvar=False) + np.cov(Zc[:, keep], rowvar=False))
    S_ = np.atleast_2d(S_)
    w = np.zeros(Gn.shape[1])
    w[keep] = np.linalg.solve(S_ + lam * np.eye(S_.shape[0]), Zc[:, keep].mean(0) - Zn[:, keep].mean(0))
    return mu, sd, w


def lda_score(G, mu, sd, w):
    return ((G - mu) / sd) @ w


def upper_thr(null, alpha):
    """smallest t with P_null(score > t) <= alpha (empirical)."""
    s = np.sort(null)
    k = int(np.ceil((1 - alpha) * len(s))) - 1
    return float(s[min(max(k, 0), len(s) - 1)])


def count_thr(null, alpha):
    """smallest integer c with P_null(count >= c) <= alpha."""
    for c in range(0, int(null.max()) + 2):
        if (null >= c).mean() <= alpha:
            return c
    return int(null.max()) + 1


def calib_target(t):
    d = dict(np.load(SIMS / f"{t}.npz", allow_pickle=False))
    h = N_TRAIN // 2
    Fn_tr = np.concatenate([d["F_post_F"][:h], d["F_human_F"][:h]])
    Fn_ev = np.concatenate([d["F_post_F"][h:], d["F_human_F"][h:]])
    Hn_ev = np.concatenate([d["F_post_H"][h:], d["F_human_H"][h:]])
    Rn_ev = np.concatenate([d["F_post_R"][h:], d["F_human_R"][h:]])
    nkind = np.array(["F_post"] * (len(d["F_post_F"]) - h) + ["F_human"] * (len(d["F_human_F"]) - h))
    Fc_tr, Fc_ev = d["ctrl_F"][:N_TRAIN], d["ctrl_F"][N_TRAIN:]
    Hc_ev, Rc_ev, lab_ev = d["ctrl_H"][N_TRAIN:], d["ctrl_R"][N_TRAIN:], d["ctrl_lab"][N_TRAIN:]
    has_g = "gpost_F" in d
    Gn_tr, Gc_tr = transform(Fn_tr), transform(Fc_tr)
    Gn_ev, Gc_ev = transform(Fn_ev), transform(Fc_ev)
    Gg = transform(d["gpost_F"]) if has_g else None
    a_fw = ALPHA / N_TESTS
    res = {"target": t, "n_null_eval": int(len(Fn_ev)), "n_ctrl_eval": int(len(Fc_ev)),
           "n_gpost": int(len(Gg)) if has_g else 0, "alpha_per_test_familywise": a_fw, "signatures": {}}
    lda = {}
    called_ctrl = np.zeros(len(Fc_ev), bool)
    called_null = np.zeros(len(Fn_ev), bool)
    called_g = np.zeros(len(Gg), bool) if has_g else None
    for sig in SIGNATURES:
        cols = sig_cols(sig)
        mu, sd, w = lda_fit(Gn_tr[:, cols], Gc_tr[:, cols])
        lda[sig] = (cols, mu, sd, w)
        sn, sc = lda_score(Gn_ev[:, cols], mu, sd, w), lda_score(Gc_ev[:, cols], mu, sd, w)
        thr1, thrf = upper_thr(sn, ALPHA), upper_thr(sn, a_fw)
        r = {"kind": "discriminant (shrinkage LDA, fabricated vs genuine training sets)",
             "n_features": int(len(cols)), "thr_alpha_0.01": thr1, "thr_familywise": thrf,
             "power_0.01": float((sc > thr1).mean()), "power_familywise": float((sc > thrf).mean()),
             "null_rate_familywise": float((sn > thrf).mean()),
             "power_familywise_by_cell": {c: float((sc[lab_ev == c] > thrf).mean()) for c in np.unique(lab_ev)},
             "null_rate_familywise_by_kind": {k: float((sn[nkind == k] > thrf).mean()) for k in ("F_post", "F_human")}}
        called_ctrl |= sc > thrf
        called_null |= sn > thrf
        if has_g:
            sg = lda_score(Gg[:, cols], mu, sd, w)
            r["power_gpost_familywise"] = float((sg > thrf).mean())
            r["power_gpost_by_model"] = {m: float((sg[d["gpost_lab"] == m] > thrf).mean()) for m in GEN}
            called_g |= sg > thrf
        res["signatures"][sig] = r
    for j, hr in enumerate(HAMMER_READ):
        cn, cc = Hn_ev[:, j], Hc_ev[:, j]
        c1, cf = count_thr(cn, ALPHA), count_thr(cn, a_fw)
        r = {"kind": "Hammer's own count, more = 'real'", "thr_alpha_0.01": c1, "thr_familywise": cf,
             "power_0.01": float((cc >= c1).mean()), "power_familywise": float((cc >= cf).mean()),
             "null_rate_familywise": float((cn >= cf).mean()),
             "null_median": float(np.median(cn)), "ctrl_median": float(np.median(cc)),
             "null_share_ge1": float((cn >= 1).mean()), "ctrl_share_ge1": float((cc >= 1).mean()),
             "RS_share_ge1": float((d["RS_H"][:, j] >= 1).mean()), "PS_share_ge1": float((d["PS_H"][:, j] >= 1).mean()),
             "power_familywise_by_cell": {c: float((cc[lab_ev == c] >= cf).mean()) for c in np.unique(lab_ev)}}
        called_ctrl |= cc >= cf
        called_null |= cn >= cf
        if has_g:
            cg = d["gpost_H"][:, j]
            r["power_gpost_familywise"] = float((cg >= cf).mean())
            called_g |= cg >= cf
        res["signatures"][hr] = r
    res["any_signature"] = {"null_rate": float(called_null.mean()), "power_M3": float(called_ctrl.mean()),
                            "power_M3_by_cell": {c: float(called_ctrl[lab_ev == c].mean()) for c in np.unique(lab_ev)},
                            "power_gpost": float(called_g.mean()) if has_g else None}
    best = max(SIGNATURES + HAMMER_READ, key=lambda s: res["signatures"][s]["power_familywise"])
    res["best_signature"] = best
    # ---- step 3: the I/III ratio
    rq1, rqf = upper_thr(Rn_ev, ALPHA), upper_thr(Rn_ev, ALPHA / 3)
    kind_of = np.array([c.split("|")[0] for c in lab_ev])
    res["ratio"] = {"null_median": float(np.median(Rn_ev)), "null_q99": rq1, "null_thr_familywise_3targets": rqf,
                    "null_5_95": [float(np.quantile(Rn_ev, 0.05)), float(np.quantile(Rn_ev, 0.95))],
                    "by_key": {k: {"median": float(np.median(Rc_ev[kind_of == k])),
                                   "above_q99": float((Rc_ev[kind_of == k] > rq1).mean()),
                                   "above_familywise": float((Rc_ev[kind_of == k] > rqf).mean())} for k in KEYS},
                    "RS_median": float(np.median(d["RS_R"])), "PS_median": float(np.median(d["PS_R"]))}
    rr = res["ratio"]["by_key"]
    res["ratio"]["power_book_letter_familywise"] = rr["book_letter"]["above_familywise"]
    res["ratio"]["false_rate_book_word_familywise"] = rr["book_word"]["above_familywise"]
    res["ratio"]["discrimination"] = rr["book_letter"]["above_familywise"] - rr["book_word"]["above_familywise"]
    if has_g:
        res["ratio"]["gpost_median"] = float(np.median(d["gpost_R"]))
    return res, lda


def calib():
    out = {}
    for t in TARGET_ORDER:
        if not (SIMS / f"{t}.npz").exists():
            log(f"calib: {t} sims missing")
            continue
        res, lda = calib_target(t)
        np.savez_compressed(OUT / f"lda_{t}.npz", **{f"{s}_{k}": v for s, (c, mu, sd, w) in lda.items()
                                                      for k, v in (("cols", c), ("mu", mu), ("sd", sd), ("w", w))})
        out[t] = res
        log(f"calib {t}: any-signature power M3 {res['any_signature']['power_M3']:.2f}, gpost "
            f"{res['any_signature']['power_gpost']}, null {res['any_signature']['null_rate']:.4f}; ratio letter "
            f"{res['ratio']['power_book_letter_familywise']:.2f} word {res['ratio']['false_rate_book_word_familywise']:.2f}")
    (OUT / "calib.json").write_text(json.dumps(out, indent=1))
    return out


def band(power):
    return "closed" if power >= 0.8 else ("evidence against" if power >= 0.5 else "too weak to decide")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]


def freeze():
    from beale import m838_h255 as H
    cal = json.loads((OUT / "calib.json").read_text())
    h255 = json.loads((OUT / "h255_calib.json").read_text()) if (OUT / "h255_calib.json").exists() else None
    fz = {"frozen_at": datetime.now().isoformat(timespec="seconds"),
          "rule": "Thresholds and control power below were computed from nulls and controls only; no null rank, "
                  "p-value or band of B1, B1 part 2 or B3 had been computed. Step 1 computed B1's and B3's raw "
                  "statistic values only, to compare with Hammer's printed values (public since 1970).",
          "alpha": ALPHA, "n_tests_per_target": N_TESTS,
          "decision_H254_1": "target T is 'called real' by signature s if its score exceeds s's family-wise "
                             "threshold (alpha 0.01/12 per test). Band if not called: by the weaker of the two "
                             "controls' any-signature power (M3 encoders; fitted genuine encoders where they exist).",
          "decision_H254_2": "the I/III ratio of T on Beale's DoI is 'letter-count-like' if it exceeds the fabricated "
                             "null's 1 - 0.01/3 quantile; band by book-letter-count power; the inference stands "
                             "only if T exceeds the threshold and power minus the book-word-count rate >= 0.5.",
          "decision_H254_3": "see h255 (Latin-minus-English chi-square difference D against its English-key null)",
          "targets": {}, "lda_files": {t: sha(OUT / f"lda_{t}.npz") for t in cal},
          "sims_files": {t: sha(SIMS / f"{t}.npz") for t in cal}}
    for t, r in cal.items():
        pw = r["any_signature"]["power_M3"]
        pg = r["any_signature"]["power_gpost"]
        weak = min(pw, pg) if pg is not None else pw
        fz["targets"][t] = {
            "signatures": {s: {k: v for k, v in r["signatures"][s].items()
                               if k in ("thr_alpha_0.01", "thr_familywise", "power_0.01", "power_familywise",
                                        "power_gpost_familywise", "null_rate_familywise")}
                           for s in r["signatures"]},
            "any_signature": r["any_signature"], "band_if_not_called": band(weak), "band_power": weak,
            "ratio": {k: r["ratio"][k] for k in ("null_q99", "null_thr_familywise_3targets",
                                                 "power_book_letter_familywise", "false_rate_book_word_familywise",
                                                 "discrimination")},
            "ratio_band_if_not_exceeded": band(r["ratio"]["power_book_letter_familywise"])}
    if h255:
        fz["h255"] = H.frozen_part(h255)
    (OUT / "frozen.json").write_text(json.dumps(fz, indent=1))
    log("freeze: frozen.json written")
    return fz


# =============================================================================== the real pass
def score():
    fz = json.loads((OUT / "frozen.json").read_text())
    cal = json.loads((OUT / "calib.json").read_text())
    T = targets()
    real = {"scored_at": datetime.now().isoformat(timespec="seconds"), "targets": {}}
    st = doi_streams()
    for t in TARGET_ORDER:
        if t not in fz["targets"]:
            continue
        x = T[t]
        d = dict(np.load(SIMS / f"{t}.npz", allow_pickle=False))
        L = dict(np.load(OUT / f"lda_{t}.npz"))
        h = N_TRAIN // 2
        Fn_ev = np.concatenate([d["F_post_F"][h:], d["F_human_F"][h:]])
        Hn_ev = np.concatenate([d["F_post_H"][h:], d["F_human_H"][h:]])
        Rn_ev = np.concatenate([d["F_post_R"][h:], d["F_human_R"][h:]])
        Fc_ev = d["ctrl_F"][N_TRAIN:]
        f = M.features(x, M.ENG_HAMMER)
        g = transform(f[None, :])
        hc = M.calls_for(len(x)).counts(x, f)
        Gn, Gc = transform(Fn_ev), transform(Fc_ev)
        rec = {"signatures": {}, "called_by": []}
        for s in SIGNATURES:
            cols, mu, sd, w = L[f"{s}_cols"], L[f"{s}_mu"], L[f"{s}_sd"], L[f"{s}_w"]
            sc = float(lda_score(g[:, cols], mu, sd, w)[0])
            sn = lda_score(Gn[:, cols], mu, sd, w)
            sg = lda_score(Gc[:, cols], mu, sd, w)
            thr = fz["targets"][t]["signatures"][s]["thr_familywise"]
            rec["signatures"][s] = {"score": sc, "thr_familywise": thr, "called_real": bool(sc > thr),
                                    "p_vs_fabricated": float((np.sum(sn >= sc) + 1) / (len(sn) + 1)),
                                    "pct_of_genuine": float((sg < sc).mean())}
            if sc > thr:
                rec["called_by"].append(s)
        for j, s in enumerate(HAMMER_READ):
            v = int(hc[j])
            thr = fz["targets"][t]["signatures"][s]["thr_familywise"]
            rec["signatures"][s] = {"count": v, "thr_familywise": thr, "called_real": bool(v >= thr),
                                    "p_vs_fabricated": float((np.sum(Hn_ev[:, j] >= v) + 1) / (len(Hn_ev) + 1))}
            if v >= thr:
                rec["called_by"].append(s)
        rr = M.ratio_I_III(x, st)
        rq = fz["targets"][t]["ratio"]["null_thr_familywise_3targets"]
        rec["ratio"] = {"value": rr, "thr_familywise": rq, "exceeds": bool(rr > rq),
                        "p_vs_fabricated": float((np.sum(Rn_ev >= rr) + 1) / (len(Rn_ev) + 1)),
                        "pct_of_book_letter_plants": float((d["ctrl_R"][N_TRAIN:][np.char.startswith(
                            d["ctrl_lab"][N_TRAIN:], "book_letter")] < rr).mean()),
                        "pct_of_book_word_plants": float((d["ctrl_R"][N_TRAIN:][np.char.startswith(
                            d["ctrl_lab"][N_TRAIN:], "book_word")] < rr).mean())}
        # shuffles of the target: Hammer's own i.i.d. benchmark, for the order-dependent counts (descriptive)
        rng = np.random.default_rng(seed(t, "shuffle"))
        sh = np.array([M.calls_for(len(x)).counts(p, None) for p in (rng.permutation(x) for _ in range(200))])
        rec["hammer_counts_vs_own_shuffles"] = {s: {"count": int(hc[j]), "shuffle_median": float(np.median(sh[:, j])),
                                                    "p": float((np.sum(sh[:, j] >= hc[j]) + 1) / 201)}
                                                for j, s in enumerate(HAMMER_READ)}
        cr = cal[t]
        called = len(rec["called_by"]) > 0
        rec["H254_1"] = ("called real by " + ", ".join(rec["called_by"])) if called else \
            f"not called real; band {fz['targets'][t]['band_if_not_called']} (power {fz['targets'][t]['band_power']:.2f})"
        disc = cr["ratio"]["discrimination"]
        rec["H254_2"] = ("ratio exceeds the fabricated null" + ("" if disc >= 0.5 else
                         " but the statistic does not discriminate letter from word counting")) if rr > rq else \
            f"ratio within the fabricated null; band {fz['targets'][t]['ratio_band_if_not_exceeded']}"
        real["targets"][t] = rec
        log(f"score {t}: called_by={rec['called_by']} ratio={rr:.2f} (thr {rq:.2f})")
    (OUT / "real.json").write_text(json.dumps(real, indent=1))
    return real


# =============================================================================== post hoc (after the real pass)
def posthoc():
    """POST HOC, run after the real pass and labeled so in the report: what drives the calls on B1 and B1 part 2.
    (1) a fabricator with a parity habit: F (and F + human layer) sequences shaped like the target in which each odd
    number is moved to an even neighbor with probability q, q set so the expected even share equals the target's;
    share called 'real' by the frozen modulo, all and H_modulo tests. (2) the summary call on B1 part 2: share of
    fabricated and genuine sets whose largest number reaches 95% of the target's."""
    fz = json.loads((OUT / "frozen.json").read_text())
    T = targets()
    out = {}
    for t in ("B1", "B1p2", "B1p2_207"):
        x = T[t]
        n, Mx = shape(t)
        ev = float((x % 2 == 0).mean())
        L = dict(np.load(OUT / f"lda_{t}.npz"))
        rec = {"target_even_share": ev}
        for kind in ("F_post", "F_human"):
            X = null_seqs(t, kind, 2000, seed(t, kind, "posthoc") % 100000)
            base = float((X % 2 == 0).mean())
            q = max(0.0, (ev - base) / max(1e-9, 1 - base))
            rng = np.random.default_rng(seed(t, kind, "parity"))
            Y = X.copy()
            odd = (Y % 2 == 1) & (rng.random(Y.shape) < q)
            Y[odd] = np.clip(Y[odd] + rng.choice([-1, 1], int(odd.sum())), 2, Mx)
            Y[odd & (Y % 2 == 1)] += 1
            Y = np.minimum(Y, Mx)
            F, H, _ = set_stats(Y, n)
            G = transform(F)
            r = {"q": q, "even_share_after": float((Y % 2 == 0).mean())}
            for s in ("modulo", "all", "summary"):
                cols, mu, sd, w = L[f"{s}_cols"], L[f"{s}_mu"], L[f"{s}_sd"], L[f"{s}_w"]
                r[f"called_{s}"] = float((lda_score(G[:, cols], mu, sd, w) > fz["targets"][t]["signatures"][s]
                                          ["thr_familywise"]).mean())
            r["called_H_modulo"] = float((H[:, 2] >= fz["targets"][t]["signatures"]["H_modulo"]["thr_familywise"]).mean())
            rec[kind] = r
        d = dict(np.load(SIMS / f"{t}.npz", allow_pickle=False))
        rec["max_ge_95pct"] = {"target_max": int(x.max()),
                               "null": float(np.mean(np.concatenate([d["F_post_max"], d["F_human_max"]]) >= 0.95 * Mx)),
                               "M3_controls": float(np.mean(d["ctrl_max"] >= 0.95 * Mx))}
        out[t] = rec
        log(f"posthoc {t}: parity-habit fabricator called by modulo {rec['F_post']['called_modulo']:.2f} "
            f"(F) / {rec['F_human']['called_modulo']:.2f} (F+human)")
    (OUT / "posthoc.json").write_text(json.dumps(out, indent=1))
    return out


# =============================================================================== main
def main(cmd):
    if cmd == "transcribe":
        transcribe()
    elif cmd == "reproduce":
        reproduce()
    elif cmd == "sims":
        sims(sys.argv[2:] or None)
    elif cmd == "calib":
        calib()
    elif cmd == "freeze":
        freeze()
    elif cmd == "score":
        score()
    elif cmd == "posthoc":
        posthoc()
    elif cmd == "report":
        from beale import m838_report
        m838_report.report()
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
