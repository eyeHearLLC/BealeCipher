"""M8.19 (ledger H083) and M8.20 (ledger H101): two follow-up key searches on the GPU stream cache.

H083  Was B3 or B1 part 2 (= B1[206:]) produced by an ALPHABET WALK through some book's LETTER stream
      (number n = the n-th letter of the key text)? Statistic: alpha_keysearch's alphabet-step excess on the cached
      letter stream `L` (gpu_scan.alpha_batch, 1-million-letter segments, exactly letter_scan._alpha), one GPU pass
      `gpu_pass scan h083_alpha_L --variant L --stat alpha` over every cached book.
H101  Is the plaintext of B3 or B1 part 2 in Spanish, French, German, Latin, Italian or Dutch, under an unknown
      ENGLISH book key (word initials)? Statistic: the usual sliding-start quadgram z, with that language's quadgram
      table (other_languages.lang(code).p4), one GPU pass per language and hyphen convention (streams w, wh).
      Scope: English-stream books (scan_triage's rule: English quadgram baseline mean > -7.8, measured here with a
      shuffled B3 so that no target is scored before the thresholds are frozen).

Pre-registration (both): threshold rule of corpus_passes2 (M8.17): per-start z of shuffled-cipher scans on real
books; exponential tail fitted above z0 = 4; threshold = the z at which the fitted tail expects alpha false alarms
over the family's starts (counted exactly from the cache index), never below 7.0.
  H083: per target, alpha = 0.005 (Bonferroni over the 2 targets: family-wise 0.01).
  H101: per language x target, alpha = 0.01 / 12 (6 languages x 2 targets); the family of each cell is both hyphen
        conventions' starts over the English-stream books.
Controls (planted in real cached books, scanned exactly as the pass scans; found = best start is the true start and
z >= the frozen threshold):
  H083: an alphabet walk encoded as a letter-count cipher with letter_scan.encode_letters (numbers drawn from the
        target's own distribution, nearest occurrence in the host's letters). Walks: "b1p1" = B1 part 1's decode under
        Beale's DoI (a real walk with Beale's errors; letter_scan's calibrate --part alpha control), tiled from a
        random phase; "model" = the B1 fabrication model's fitted generator (next letter 0.15, same letter 0.12, else
        a letter drawn from the host span's letter frequencies). 0% and 10% of numbers replaced at random.
  H101: held-out text of the language (other_languages' held-out split, never used in training) encoded on an
        English-stream host's word initials (corpus_passes2.encode_plain: numbers drawn like the target's), 0% and
        10% replaced; w and wh.
Headline power: 10% replaced (B2-like), pooled over walk types (H083) / hyphen conventions (H101).

    .venv/bin/python -m beale.h083_h101 null19            # GPU (outside the command sandbox)
    .venv/bin/python -m beale.h083_h101 control19         # GPU
    .venv/bin/python -m beale.h083_h101 freeze19          # CPU: thresholds + power, frozen
    .venv/bin/python -m beale.gpu_pass scan h083_alpha_L --variant L --stat alpha --z-hit 6.0   # GPU, the pass
    .venv/bin/python -m beale.h083_h101 triage19          # hits >= threshold, decode + key text + tags
    .venv/bin/python -m beale.h083_h101 class20           # GPU: English-stream classification (shuffled B3)
    .venv/bin/python -m beale.h083_h101 null20            # GPU
    .venv/bin/python -m beale.h083_h101 control20         # GPU
    .venv/bin/python -m beale.h083_h101 freeze20          # CPU
    .venv/bin/python -m beale.h083_h101 scan20 [--langs es,fr]   # GPU: 12 passes h101_<lang>_<w|wh>
    .venv/bin/python -m beale.h083_h101 triage20
Outputs: data/derived/h083_h101/ and data/derived/gpu_backend/passes/<name>/.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import gpu_scan as G  # noqa: E402
from beale import gpu_streams as GS  # noqa: E402
from beale.gpu_pass import PASS_DIR, Pass, run_pass  # noqa: E402
from beale.gutenberg_scan import TARGETS  # noqa: E402

OUT = ROOT / "data/derived/h083_h101"
T = {"B3": np.asarray(TARGETS["quad"]["B3"], np.int64), "B1_part2": np.asarray(TARGETS["quad"]["B1_part2"], np.int64)}
Z0 = 4.0
Z_FLOOR = 7.0
LANGS = ["es", "fr", "de", "la", "it", "nl"]
STREAMS20 = ("w", "wh")
EN_MIN = -7.8          # scan_triage: English stream if the B3 English quadgram baseline mean > -7.8
ALPHA19 = 0.01 / 2
ALPHA20 = 0.01 / (len(LANGS) * 2)
SEG_L = 1_000_000      # gpu_pass.scan's alpha segment for the letter stream (= letter_scan.ALPHA_SEGMENT)
PASS19 = "h083_alpha_L"
CLASS20 = "h101_class_en"


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def log(msg):
    print(f"[{now()}] {msg}", flush=True)


def _save(name, obj):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(obj, indent=1, default=float))


def _load(name):
    return json.loads((OUT / name).read_text())


# ============================================================================================ cache helpers
def cache_rows():
    """[(shard dir, row index, book row)] for every cached book."""
    rows = []
    for d in GS.iter_shards():
        meta = json.loads((d / "index.json").read_text())
        for k, b in enumerate(meta["books"]):
            rows.append((d, k, b))
    return rows


def load_streams(picks, variant):
    """picks: [(dir, k, row)] -> list of uint8 arrays (copies), in the order given."""
    by = {}
    for j, (d, k, _) in enumerate(picks):
        by.setdefault(d, []).append((j, k))
    out = [None] * len(picks)
    for d, items in by.items():
        _, arrs = GS.load_shard(d, (variant,))
        for j, k in items:
            out[j] = np.ascontiguousarray(np.asarray(arrs[variant][k]), np.uint8)
    return out


def family_starts(rows, variant, keep=None):
    """Exact starts per target: sum over books of max(0, len - max(c) + 1)."""
    out = {}
    for t, c in T.items():
        mc = int(c.max())
        out[t] = int(sum(max(0, b[f"len_{variant}"] - mc + 1) for d, k, b in rows
                         if keep is None or (d.parent.name, d.name, b["id"]) in keep))
    return out


def fit_threshold(exc, n_sample, n_family, alpha, z0=Z0):
    """corpus_passes2.fit_threshold (M8.17's rule) with an explicit alpha; floor 7.0."""
    from statistics import NormalDist
    e = np.asarray([x for x in exc if x > z0])
    out = {"n_sample_starts": int(n_sample), "n_exceed_z0": int(len(e)), "z0": z0, "n_family": float(n_family),
           "alpha": alpha, "max_sample": float(max(exc)) if len(exc) else None}
    out["gaussian"] = round(NormalDist().inv_cdf(1 - alpha / n_family), 3)
    if len(e) >= 5:
        lam = 1.0 / float(np.mean(e - z0))
        p0 = len(e) / n_sample
        out.update(lambda_=round(lam, 3), p0=p0, exponential=round(float(z0 + np.log(n_family * p0 / alpha) / lam), 3))
        # observed vs fitted exceedances, as a fit check
        out["fit_check"] = {f"{x:.1f}": [int((e > x).sum()), round(float(len(e) * np.exp(-lam * (x - z0))), 1)]
                            for x in (4.5, 5.0, 5.5, 6.0, 6.5)}
        out["threshold"] = round(max(Z_FLOOR, out["exponential"]), 2)
    else:
        out["exponential"] = None
        out["threshold"] = round(max(Z_FLOOR, out["gaussian"]), 2)
    return out


def _guard_frozen(name):
    p = OUT / name
    if p.exists() and json.loads(p.read_text()).get("frozen_at"):
        raise SystemExit(f"{name} is frozen; refusing to recompute")


# ============================================================================================ H083 (M8.19)
@G._watchdog_retry
def alpha_exceed(streams, c, seg=SEG_L, max_bad=0.05, n_shuffle=8, seed=0, win=100, ioc_max=0.20, step_max=0.40,
                 z0=Z0):
    """gpu_scan.alpha_batch, but returning per stream the per-start z (over each unit's prose starts, exactly the z
    of alpha_keysearch.scan) above z0 - 0.5, the number of prose starts and the maximum z."""
    m = G.mx()
    c = np.asarray(c, np.int64)
    n = len(c)
    maxc = int(c.max())
    offs = np.ascontiguousarray(np.stack([c] + G.shuffles(c, n_shuffle, seed)) - 1, np.int32)
    units = G._alpha_units(streams, c, seg)
    out = [{"n_ok": 0, "exc": [], "zmax": None} for _ in streams]
    for g in G.chunk_by_size([len(u[2]) for u in units]):
        F = G.Flat([units[i][2] for i in g], maxc + 1)
        ustart = np.repeat(F.offs, F.lens).astype(np.int32)
        ulen = np.repeat(F.lens, F.lens).astype(np.int32)
        X, STEP = G._kernel("mask")(inputs=[F.arr, m.array(ustart), m.array(ulen), m.array(np.array([F.n, win], np.int32))],
                                    grid=(F.n, 1, 1), threadgroup=(256, 1, 1), output_shapes=[(F.n,), (F.n,)],
                                    output_dtypes=[m.int32, m.int32])
        m.eval(X, STEP)
        X = np.asarray(X).astype(np.float64)
        STEP = np.asarray(STEP).astype(np.float64)
        bad = (X / (win * (win - 1)) > ioc_max) | (STEP / (win - 1) > step_max)
        for j in range(len(g)):
            if F.lens[j] < win:
                bad[F.offs[j]: F.offs[j] + F.lens[j]] = False
        badh = np.zeros(F.n + maxc + 1, np.uint8)
        badh[:F.n] = bad
        K = offs.shape[0]
        nonce = G._nonce()
        cnt, nbad, tok = G._kernel("alpha")(inputs=[F.arr, m.array(badh), m.array(offs.ravel()),
                                                    m.array(np.array([F.n, n, K, nonce], np.int32))],
                                            grid=(F.n, 1, 1), threadgroup=(256, 1, 1),
                                            output_shapes=[(K * F.n,), (F.n,), (F.n,)],
                                            output_dtypes=[m.int32, m.int32, m.uint8])
        m.eval(cnt, nbad, tok)
        G._check_tok(tok, nonce)
        cnt = np.asarray(cnt).reshape(K, F.n)
        nbad = np.asarray(nbad)
        for j, ui in enumerate(g):
            N = int(F.lens[j]) - maxc + 1
            if N < 2:
                continue
            o = int(F.offs[j])
            cc = cnt[:, o: o + N].astype(np.float64)
            sc = cc[0] / (n - 1)
            base = np.mean([cc[q] / (n - 1) for q in range(1, K)], axis=0)
            ex = sc - base
            ok = nbad[o: o + N] / n <= max_bad
            if ok.sum() < 100:
                continue
            e = ex[ok]
            z = (e - e.mean()) / (e.std() + 1e-12)
            r = out[units[ui][0]]
            r["n_ok"] += int(ok.sum())
            r["exc"].append(z[z > z0 - 0.5].astype(np.float32))
            zm = float(z.max())
            r["zmax"] = zm if r["zmax"] is None else max(r["zmax"], zm)
    return out


def null19(n_books=600, n_shuf=2, batch=25, seed=19):
    """Shuffled B3 / B1 part 2 on the letter streams of n_books random cached books (all sources)."""
    rng = np.random.default_rng(seed)
    rows = [r for r in cache_rows() if r[2]["len_L"] >= 3000]
    picks = [rows[i] for i in rng.choice(len(rows), n_books, replace=False)]
    t0 = time.time()
    res = {t: {"n_starts": 0, "exc": [], "book_max": [], "n_books": 0} for t in T}
    for b0 in range(0, n_books, batch):
        grp = picks[b0: b0 + batch]
        S = load_streams(grp, "L")
        for t, c in T.items():
            for _ in range(n_shuf):
                cs = rng.permutation(c)
                for r in alpha_exceed(S, cs, seed=int(rng.integers(1 << 30))):
                    if r["n_ok"] == 0:
                        continue
                    a = res[t]
                    a["n_starts"] += r["n_ok"]
                    a["exc"] += [float(x) for x in np.concatenate(r["exc"])]
                    a["book_max"].append(round(r["zmax"], 3))
                    a["n_books"] += 1
        log(f"null19 {b0 + len(grp)}/{n_books} books, {sum(len(x) for x in S):,} letters in batch, "
            f"{time.time() - t0:.0f}s")
    _save("null19.json", {"created": now(), "n_books": n_books, "n_shuffles_per_book_target": n_shuf, "seed": seed,
                          "books": [[d.parent.name, d.name, b["id"]] for d, k, b in picks],
                          "targets": res, "secs": round(time.time() - t0, 1)})


def b1p1_walk():
    from beale import stats as S
    C = S.load_ciphers()
    return np.array([ord(x) - 97 for x in S.decode(C["B1"][:206], S.load_doi()[0]) if "a" <= x <= "z"])


def model_walk(n, span, rng, a=0.15, s=0.12):
    """B1 fabrication model (results/B1_fabrication_model.json): next letter w.p. a, same w.p. s, else a letter drawn
    from the key span's own letter frequencies."""
    f = np.bincount(np.asarray(span, np.int64), minlength=26).astype(float)
    f /= f.sum()
    out = np.empty(n, np.int64)
    x = int(rng.choice(26, p=f))
    for i in range(n):
        u = rng.random()
        if i and u < a:
            x = (x + 1) % 26
        elif i and u < a + s:
            pass
        else:
            x = int(rng.choice(26, p=f))
        out[i] = x
    return out


def corrupt(c, frac, maxc, rng):
    c = np.array(c, np.int64)
    k = int(round(frac * len(c)))
    if k:
        idx = rng.choice(len(c), k, replace=False)
        c[idx] = rng.integers(1, maxc + 1, k)
    return c


def control19(n_trials=50, seed=1919):
    """Plant alphabet-walk letter-count ciphers in whole cached letter streams; scan each host exactly as the pass
    (gpu_scan.alpha_batch, seg 1e6). Records z and whether the best start is the true start."""
    from beale.letter_scan import encode_letters
    rng = np.random.default_rng(seed)
    null_books = {tuple(x) for x in _load("null19.json")["books"]}
    rows = [r for r in cache_rows() if r[2]["len_L"] >= 100_000
            and (r[0].parent.name, r[0].name, r[2]["id"]) not in null_books]
    walk = b1p1_walk()
    trials = []
    t0 = time.time()
    for t, ref in T.items():
        maxc, n = int(ref.max()), len(ref)
        for wt in ("b1p1", "model"):
            hosts = [rows[i] for i in rng.choice(len(rows), n_trials, replace=False)]
            Hs = load_streams(hosts, "L")
            for (d, k, b), H in zip(hosts, Hs):
                s0 = int(rng.integers(0, len(H) - maxc))
                span = H[s0: s0 + maxc]
                plain = (np.resize(np.roll(walk, -int(rng.integers(len(walk)))), n) if wt == "b1p1"
                         else model_walk(n, span, rng))
                c0, miss = encode_letters(np.asarray(H[s0:], np.int64), plain, ref, rng)
                for frac in (0.0, 0.1):
                    c = corrupt(c0, frac, maxc, rng)
                    r = G.alpha_batch([H], c, seg=SEG_L)[0]
                    dec = np.asarray(H[s0 + c - 1], np.int64)
                    dd = np.diff(dec)
                    trials.append({"target": t, "walk": wt, "frac": frac, "host": [d.parent.name, d.name, b["id"]],
                                   "n_letters": int(len(H)), "true_start": s0 + 1, "absent": int(miss),
                                   "step_rate": round(float(((dd == 0) | (dd == 1)).mean()), 4),
                                   "z": None if r is None else round(r["z"], 3),
                                   "start": None if r is None else int(r["start"])})
            log(f"control19 {t} {wt}: {len(trials)} trials, {time.time() - t0:.0f}s")
    _save("control19.json", {"created": now(), "seed": seed, "n_trials": n_trials, "trials": trials,
                             "secs": round(time.time() - t0, 1)})


def _power(trials, thr_of, key):
    out = {}
    for r in trials:
        k = key(r)
        e = out.setdefault(k, {"n": 0, "found": 0, "found_start_only": 0, "z": []})
        e["n"] += 1
        z = r["z"] if r["z"] is not None else -99.0
        ok_start = r["start"] == r["true_start"]
        e["found_start_only"] += int(ok_start)
        e["found"] += int(ok_start and z >= thr_of(r))
        e["z"].append(z)
    for e in out.values():
        z = np.array(e.pop("z"))
        e["power"] = round(e["found"] / e["n"], 3)
        e["z_median"] = round(float(np.median(z)), 2)
        e["z_p10"] = round(float(np.quantile(z, 0.1)), 2)
    return out


def band(p):
    return "closed" if p >= 0.8 else ("evidence against" if p >= 0.5 else "too weak to decide")


def freeze19():
    _guard_frozen("thresholds19.json")
    null = _load("null19.json")
    rows = cache_rows()
    fam = family_starts(rows, "L")
    thr = {}
    for t in T:
        a = null["targets"][t]
        thr[t] = fit_threshold(a["exc"], a["n_starts"], fam[t], ALPHA19)
        thr[t]["null_book_max"] = {"max": max(a["book_max"]), "median": float(np.median(a["book_max"])),
                                   "n_books": a["n_books"]}
    ctl = _load("control19.json")["trials"]
    pw = _power(ctl, lambda r: thr[r["target"]]["threshold"], lambda r: f"{r['target']}|{r['walk']}|{int(r['frac'] * 100)}%")
    head = _power([r for r in ctl if r["frac"] == 0.1], lambda r: thr[r["target"]]["threshold"], lambda r: r["target"])
    obj = {"frozen_at": now(), "rule": "max(7.0, exponential-tail z at alpha = 0.005 expected false alarms over the "
                                       "target's exact starts in the cache (letter stream)), per target",
           "family_starts": fam, "n_books_cache": len(rows), "n_distinct_ids": len({b["id"] for _, _, b in rows}),
           "thresholds": thr, "power": pw,
           "headline_power_10pct": {t: {**v, "band_if_nothing_found": band(v["power"])} for t, v in head.items()},
           "targets_scored": False}
    _save("thresholds19.json", obj)
    print(json.dumps({k: v for k, v in obj.items() if k != "thresholds"}, indent=1))
    print({t: (v["threshold"], v.get("exponential"), v["gaussian"], v["max_sample"]) for t, v in thr.items()})


def _iter_pass(name):
    with open(PASS_DIR / name / "results.jsonl") as f:
        for ln in f:
            yield json.loads(ln)


def _shard_dir(source, file):
    for d in GS.iter_shards():   # pass records carry the index's source label (e.g. "hf:manu/...", "mirror")
        meta = json.loads((d / "index.json").read_text())
        if meta["source"] == source and meta["file"] == file:
            return d, meta
    raise KeyError((source, file))


def _text_of(source, file, book_id):
    d, meta = _shard_dir(source, file)
    k = next(i for i, b in enumerate(meta["books"]) if b["id"] == book_id)
    sub = {"books": [meta["books"][k]], "file": meta["file"]}
    for _, text in GS._texts_of_shard(d, sub):
        return d, k, meta["books"][k], text
    return d, k, meta["books"][k], None


def triage19():
    """Every book with alpha z >= its target's frozen threshold: decode, key text and triage tags from the source
    text (letter_scan.find_letter_hits), plus the pass's statistics; and the top of the distribution."""
    from beale.letter_scan import find_letter_hits, letter_stream
    from beale.gutenberg_scan import triage
    thr = _load("thresholds19.json")
    th = {t: thr["thresholds"][t]["threshold"] for t in T}
    recs, n_books, ids, starts, n_none = [], 0, set(), {t: 0 for t in T}, {t: 0 for t in T}
    zs = {t: [] for t in T}
    for r in _iter_pass(PASS19):
        n_books += 1
        ids.add(r["id"])
        for t in T:
            v = (r.get("alpha") or {}).get(t)
            if v is None:
                n_none[t] += 1
                continue
            starts[t] += v["n_starts"]
            zs[t].append((v["z"], r["id"], r["source"], r["file"], v))
    out = {"pass": PASS19, "n_records": n_books, "n_distinct_ids": len(ids), "prose_starts": starts,
           "no_result": n_none, "thresholds": th, "targets": {}}
    for t in T:
        zs[t].sort(key=lambda x: -x[0])
        out["targets"][t] = {"max_z": zs[t][0][0], "n_ge_threshold": sum(z >= th[t] for z, *_ in zs[t]),
                             "n_ge_7": sum(z >= 7 for z, *_ in zs[t]),
                             "quantiles_book_max": {q: round(float(np.quantile([z for z, *_ in zs[t]], q)), 3)
                                                    for q in (0.5, 0.99, 0.999)},
                             "top10": [{"id": i, "source": s, "z": z, "start": v["start"]} for z, i, s, f, v in zs[t][:10]]}
    hits = []
    for t in T:
        for z, bid, src, fil, v in zs[t]:
            if z < min(th[t], 7.0):   # every book at the frozen threshold, or at the scans' standing 7.0 floor
                break
            d, k, row, text = _text_of(src, fil, bid)
            if text is None:
                hits.append({"id": bid, "target": t, "z": z, "error": "text not found"})
                continue
            L = letter_stream(text)
            if len(L) != row["len_L"]:
                hits.append({"id": bid, "target": t, "z": z, "error": f"letter stream length {len(L)} != {row['len_L']}"})
            hh = find_letter_hits(bid, row.get("title", ""), text, L, {"alpha": {t: v}},
                                  targets={t: T[t]}) if z >= 7.0 else []
            if not hh:  # below letter_scan's own 7.0: build the record directly
                c, s0 = T[t], v["start"] - 1
                dec = L[s0 + c - 1]
                hh = [{"id": bid, "title": row.get("title", ""), "stat": "alpha", "target": t, "z": z,
                       "start_letter": v["start"], "decoded": "".join(chr(97 + int(x)) for x in dec[:120]),
                       **triage(dec, None)}]
            for h in hh:
                h.update(source=src, file=fil, threshold=th[t], above_threshold=bool(z >= th[t]),
                         n_letters=int(len(L)), stats=v)
                hits.append(h)
    out["hits"] = hits
    _save("triage19.json", out)
    print(json.dumps({k: v for k, v in out.items() if k != "hits"}, indent=1))
    for h in hits:
        print(h.get("id"), h.get("target"), h.get("z"), h.get("title", "")[:60], h.get("decoded", "")[:60],
              {k: h.get(k) for k in ("decode_ioc", "cap_density", "index_like", "likely_artifact")},
              (h.get("key_text") or "")[:200])


# ============================================================================================ H101 (M8.20)
def lang_table(code):
    from beale.other_languages import lang
    return np.asarray(lang(code).p4, np.float64)


def class20(seed=2020):
    """English-stream classification without scoring a target: a shuffled B3 under the English table on the w stream;
    per-book baseline mean (mean over starts)."""
    rng = np.random.default_rng(seed)
    run_pass(Pass(name=CLASS20, stream="w", targets={"B3_shuffled": rng.permutation(T["B3"])}, z_hit=1e9))


def english_rows():
    """Cache rows of English-stream books, keyed (source, shard dir name, id)."""
    eng = {}
    for r in _iter_pass(CLASS20):
        v = r["quad"]["B3_shuffled"]
        eng[(r["source"], r["file"], r["id"])] = v is not None and v["mean"] > EN_MIN
    rows, keys = [], set()
    for d in GS.iter_shards():
        meta = json.loads((d / "index.json").read_text())
        for k, b in enumerate(meta["books"]):
            if eng.get((meta["source"], meta["file"], b["id"])):
                rows.append((d, k, b))
                keys.add((d.parent.name, d.name, b["id"]))
    return rows, keys, eng


def null20(n_books=500, batch=50, seed=2021):
    rng = np.random.default_rng(seed)
    rows, _, eng = english_rows()
    rows = [r for r in rows if r[2]["len_w"] >= 5000]
    picks = [rows[i] for i in rng.choice(len(rows), n_books, replace=False)]
    tabs = {code: lang_table(code) for code in LANGS}
    res = {}
    t0 = time.time()
    for st in STREAMS20:
        for b0 in range(0, n_books, batch):
            grp = picks[b0: b0 + batch]
            S = load_streams(grp, st)
            for code in LANGS:
                for t, c in T.items():
                    cs = rng.permutation(c)
                    sc = G.slide_quad_batch(S, cs - 1, table=tabs[code])
                    a = res.setdefault(f"{code}|{t}", {"n_starts": 0, "exc": [], "book_max": [], "book_mean": [],
                                                      "book_sd": [], "by_stream": {}})
                    for x in sc:
                        if x is None or len(x) < 100:
                            continue
                        m, sd = float(x.mean()), float(x.std())
                        z = (x - m) / (sd + 1e-12)
                        a["n_starts"] += len(x)
                        a["exc"] += [float(v) for v in z[z > Z0 - 0.5]]
                        a["book_max"].append(round(float(z.max()), 3))
                        a["book_mean"].append(m)
                        a["book_sd"].append(sd)
                        bs = a["by_stream"].setdefault(st, {"n_starts": 0, "max": -9.0})
                        bs["n_starts"] += len(x)
                        bs["max"] = max(bs["max"], float(z.max()))
            log(f"null20 {st} {b0 + len(grp)}/{n_books}, {time.time() - t0:.0f}s")
    _save("null20.json", {"created": now(), "seed": seed, "n_books": n_books,
                          "books": [[d.parent.name, d.name, b["id"]] for d, k, b in picks], "cells": res,
                          "n_english_rows": len(rows), "secs": round(time.time() - t0, 1)})


def control20(n_trials=30, n_hosts=120, seed=2022):
    """Plant a held-out passage of each language, encoded on an English-stream host's word initials (numbers drawn
    like the target's), in the host's whole stream; scan with the language table on the GPU."""
    from beale.corpus_passes2 import encode_plain
    from beale.other_languages import lang
    from beale.gpu_scan import quad_stats
    rng = np.random.default_rng(seed)
    rows, _, _ = english_rows()
    null_books = {tuple(x) for x in _load("null20.json")["books"]}
    rows = [r for r in rows if r[2]["len_w"] >= 20_000 and (r[0].parent.name, r[0].name, r[2]["id"]) not in null_books]
    hosts = [rows[i] for i in rng.choice(len(rows), n_hosts, replace=False)]
    HS = {st: load_streams(hosts, st) for st in STREAMS20}
    trials = []
    t0 = time.time()
    for code in LANGS:
        tab = lang_table(code)
        test = np.asarray(lang(code).test, np.int64)
        for t, ref in T.items():
            maxc, n = int(ref.max()), len(ref)
            for st in STREAMS20:
                for j in range(n_trials):
                    hi = int(rng.integers(n_hosts))
                    Sx = HS[st][hi]
                    if len(Sx) < maxc + 200:
                        continue
                    s0 = int(rng.integers(0, len(Sx) - maxc))
                    a = int(rng.integers(0, len(test) - n))
                    plain = test[a: a + n]
                    c0 = encode_plain(Sx, s0, ref, plain, rng)
                    for frac in (0.0, 0.1):
                        c = corrupt(c0, frac, maxc, rng)
                        sc = G.slide_quad_batch([Sx], c - 1, table=tab)[0]
                        q = quad_stats(sc)
                        trials.append({"lang": code, "target": t, "stream": st, "frac": frac,
                                       "host": [hosts[hi][0].parent.name, hosts[hi][0].name, hosts[hi][2]["id"]],
                                       "true_start": s0 + 1, "z": q["z"], "start": q["start"], "best": q["best"],
                                       "frac_correct": round(float(np.mean(np.asarray(Sx[s0 + c - 1]) == plain)), 3)})
            log(f"control20 {code}: {len(trials)} trials, {time.time() - t0:.0f}s")
    _save("control20.json", {"created": now(), "seed": seed, "n_trials": n_trials, "n_hosts": n_hosts,
                             "trials": trials, "secs": round(time.time() - t0, 1)})


def freeze20():
    _guard_frozen("thresholds20.json")
    null = _load("null20.json")
    rows, keys, eng = english_rows()
    fam_st = {st: family_starts(rows, st) for st in STREAMS20}
    thr, pooled = {}, {}
    for code in LANGS:
        for t in T:
            a = null["cells"][f"{code}|{t}"]
            nf = fam_st["w"][t] + fam_st["wh"][t]
            k = f"{code}|{t}"
            thr[k] = fit_threshold(a["exc"], a["n_starts"], nf, ALPHA20)
            thr[k]["null_book_max"] = {"max": max(a["book_max"]), "median": float(np.median(a["book_max"])),
                                       "n": len(a["book_max"])}
            thr[k]["by_stream"] = a["by_stream"]
            pooled[k] = {"median_mean": float(np.median(a["book_mean"])), "median_sd": float(np.median(a["book_sd"]))}
    ctl = _load("control20.json")["trials"]
    th = lambda r: thr[f"{r['lang']}|{r['target']}"]["threshold"]  # noqa: E731
    pw = _power(ctl, th, lambda r: f"{r['lang']}|{r['target']}|{r['stream']}|{int(r['frac'] * 100)}%")
    head = _power([r for r in ctl if r["frac"] == 0.1], th, lambda r: f"{r['lang']}|{r['target']}")
    obj = {"frozen_at": now(),
           "rule": "per language x target: max(7.0, exponential-tail z at alpha = 0.01/12 expected false alarms over "
                   "the cell's exact starts (w + wh) in the English-stream cached books)",
           "scope": f"English-stream books: shuffled-B3 English baseline mean > {EN_MIN} (scan_triage's rule)",
           "n_english_rows": len(rows), "n_english_distinct_ids": len({b['id'] for _, _, b in rows}),
           "n_class_rows": len(eng), "family_starts": fam_st, "thresholds": thr, "pooled_baseline": pooled,
           "power": pw,
           "headline_power_10pct": {k: {**v, "band_if_nothing_found": band(v["power"])} for k, v in head.items()},
           "targets_scored": False}
    _save("thresholds20.json", obj)
    print(json.dumps(obj["headline_power_10pct"], indent=1))
    print({k: (v["threshold"], v.get("exponential"), v["gaussian"], v["max_sample"]) for k, v in thr.items()})


def scan20(langs=None):
    if not (OUT / "thresholds20.json").exists():
        raise SystemExit("freeze20 first")
    for code in langs or LANGS:
        tab = lang_table(code)
        for st in STREAMS20:
            run_pass(Pass(name=f"h101_{code}_{st}", stream=st, targets=dict(T), table=tab, z_hit=6.0))


def a2_quad(Sx, c, tab, n_shuf=400, seed=0):
    """Held-out halves (acceptance rule A2) for a word-stream hit under a table: start fitted on one half of the
    cipher (best over every start), the other half decoded there and scored against n_shuf shuffles."""
    from beale.gpu_scan import quad_stats
    rng = np.random.default_rng(seed)
    h = len(c) // 2
    out = {}
    for name, fit, held in (("fit_first", c[:h], c[h:]), ("fit_second", c[h:], c[:h])):
        q = quad_stats(G.slide_quad_batch([Sx], fit - 1, table=tab)[0])
        s0 = q["start"] - 1
        if s0 + int(held.max()) > len(Sx):
            out[name] = {"start": q["start"], "z": None}
            continue
        dec = np.asarray(Sx[s0 + held - 1], np.int64)

        def sc(a):
            return float(tab[((a[:-3] * 26 + a[1:-2]) * 26 + a[2:-1]) * 26 + a[3:]].mean())
        v = sc(dec)
        nul = np.array([sc(rng.permutation(dec)) for _ in range(n_shuf)])
        out[name] = {"start": q["start"], "fit_z": q["z"], "heldout_score": v,
                     "z": round(float((v - nul.mean()) / (nul.std() + 1e-12)), 3)}
    zz = [v["z"] for v in out.values() if v.get("z") is not None]
    out["pass"] = bool(len(zz) == 2 and min(zz) >= 3.0)
    return out


def triage20():
    from beale.m6_keysearch import tokenize
    from beale.gutenberg_scan import triage
    from beale.ngram import strip_gutenberg
    thr = _load("thresholds20.json")
    rows, keys, eng = english_rows()
    out = {"cells": {}, "flagged": []}
    for code in LANGS:
        tab = lang_table(code)
        for st in STREAMS20:
            name = f"h101_{code}_{st}"
            if not (PASS_DIR / name / "results.jsonl").exists():
                continue
            cells = {t: {"n_books": 0, "starts": 0, "z": [], "z_all": []} for t in T}
            flagged = []
            for r in _iter_pass(name):
                english = eng.get((r["source"], r["file"], r["id"]), False)
                for t in T:
                    v = r["quad"].get(t)
                    if v is None:
                        continue
                    cells[t]["z_all"].append(v["z"])
                    if not english:
                        continue
                    cells[t]["n_books"] += 1
                    cells[t]["starts"] += v["n_starts"]
                    cells[t]["z"].append((v["z"], r["id"]))
                    k = f"{code}|{t}"
                    if v["z"] >= thr["thresholds"][k]["threshold"]:
                        flagged.append((r, t, v))
            for t in T:
                c = cells[t]
                zz = sorted(c["z"], reverse=True)
                k = f"{code}|{t}"
                pb = thr["pooled_baseline"][k]
                out["cells"][f"{code}|{t}|{st}"] = {
                    "english_books": c["n_books"], "english_starts": c["starts"], "threshold": thr["thresholds"][k]["threshold"],
                    "max_z_english": zz[0][0] if zz else None, "top5_english": zz[:5],
                    "n_ge_threshold_english": sum(z >= thr["thresholds"][k]["threshold"] for z, _ in zz),
                    "n_ge_7_all_books": int(sum(z >= 7 for z in c["z_all"])), "n_all_books": len(c["z_all"])}
            for r, t, v in flagged:
                k = f"{code}|{t}"
                pb = thr["pooled_baseline"][k]
                d, kk, row, text = _text_of(r["source"], r["file"], r["id"])
                S = load_streams([(d, kk, row)], st)[0]
                c = T[t]
                s0 = v["start"] - 1
                dec = np.asarray(S[s0 + c - 1], np.int64)
                body = strip_gutenberg(text) if text else ""
                toks = tokenize(body, split_hyphens=(st == "wh")) if text else []
                span = toks[s0: s0 + int(c.max())] if len(toks) == len(S) else []
                rec = {"lang": code, "stream": st, "target": t, "id": r["id"], "source": r["source"],
                       "title": row.get("title", ""), "z": v["z"], "start": v["start"], "n_starts": v["n_starts"],
                       "z_pooled": round((v["best"] - pb["median_mean"]) / pb["median_sd"], 3),
                       "decode": "".join(chr(97 + int(x)) for x in dec[:150]),
                       "key_text": " ".join(span[:120]), "tokens_match_stream": len(toks) == len(S),
                       **triage(dec, span)}
                rec["a2"] = a2_quad(S, c, tab)
                out["flagged"].append(rec)
            log(f"triage20 {name}: {len(flagged)} flagged English-stream books")
    _save("triage20.json", out)
    for k, v in out["cells"].items():
        print(k, {kk: v[kk] for kk in ("english_books", "threshold", "max_z_english", "n_ge_threshold_english",
                                       "n_ge_7_all_books")})
    for f in out["flagged"]:
        print(json.dumps({k: f[k] for k in ("lang", "stream", "target", "id", "title", "z", "z_pooled", "decode",
                                            "a2")})[:600])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["null19", "control19", "freeze19", "triage19", "class20", "null20", "control20",
                                    "freeze20", "scan20", "triage20"])
    ap.add_argument("--langs", default=None)
    ap.add_argument("--n", type=int, default=None)
    a = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    if a.cmd == "null19":
        null19(**({"n_books": a.n} if a.n else {}))
    elif a.cmd == "control19":
        control19(**({"n_trials": a.n} if a.n else {}))
    elif a.cmd == "freeze19":
        freeze19()
    elif a.cmd == "triage19":
        triage19()
    elif a.cmd == "class20":
        class20()
    elif a.cmd == "null20":
        null20(**({"n_books": a.n} if a.n else {}))
    elif a.cmd == "control20":
        control20(**({"n_trials": a.n} if a.n else {}))
    elif a.cmd == "freeze20":
        freeze20()
    elif a.cmd == "scan20":
        scan20(a.langs.split(",") if a.langs else None)
    elif a.cmd == "triage20":
        triage20()


if __name__ == "__main__":
    main()
