"""M8.17: full-coverage runner for the corpus_passes2 tests, and the H099 / H100 rescans of the books replaced by
mirror copies. Meant for the GPU backend (beale/cp2_gpu.py); the CPU backend exists for smoke tests only.

Coverage, one copy per book:
  * the local Hugging Face copy the main word scan used (data/derived/scan_final/results_final.jsonl: source, file,
    raw_id), except
  * ids with a mirror copy in data/raw/gutenberg_mirror/ (mirror-only ids, and sedthh-only ids, whose sedthh copy
    is replaced: H099, H100);
  * M8.7's period corpora (beale/period_corpora.iter_docs + prepare), where present.
Books are processed in batches; each test (stream x target x table) runs over the whole batch at once on the GPU.

Outputs in data/derived/corpus_passes2/run/: results_w<k>.jsonl (one record per book: units per stream and, per
row and test, the gutenberg_scan._stats fields), hits_w<k>.jsonl (z >= the row's threshold, with the decode, the
key units where the stream has words, and the triage tags), progress_w<k>.json. Resumable; stop with
`touch data/derived/corpus_passes2/STOP`.
Rescans (H099, H100) go to data/derived/corpus_passes2/rescan/.
"""
import json
import os
import re
import signal
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale.corpus_passes2 import (CIPH, LANG_NAMES, LANGS, MIRROR_DIR, OUT, ROWS, SAME_AS, Book,  # noqa: E402
                                  paragraph_units, row_tests, sentence_units, slide, strip_headings_notes,
                                  split_apostrophes, target_offsets)
from beale.gutenberg_scan import _stats, now_iso, triage  # noqa: E402
from beale.m6_keysearch import P4, tokenize  # noqa: E402

RUN = OUT / "run"
RESCAN = OUT / "rescan"
SNAP = ROOT / "data/derived/scan_final/results_final.jsonl"
PERIOD = [("evans_P5", "tei"), ("ecco_P5", "tei"), ("wright", "tei"), ("ia", "ia_xml"), ("ia", "ia_txt")]
BATCH_UNITS = 25_000_000   # words per batch (letter streams are ~4.5x)
N_DECODE = 120


# ============================================================================================ coverage
def mirror_fetched():
    """id -> path of the mirror copy (logged ok in the fetch TSV and present on disk)."""
    tsv = ROOT / "data/raw/gutenberg_mirror.fetched.tsv"
    out = {}
    if tsv.exists():
        for ln in tsv.read_text().splitlines()[1:]:  # latest row per id; only Content-Length-verified copies
            p = ln.split("\t")
            if len(p) > 3 and p[0].isdigit():
                ok = p[2] == "ok" and len(p) > 10 and p[10] == "1" and (MIRROR_DIR / f"{p[0]}.txt").exists()
                if ok:
                    out[int(p[0])] = MIRROR_DIR / f"{p[0]}.txt"
                else:
                    out.pop(int(p[0]), None)
    return out


def gut_tags():
    from beale.gutenberg_scan import INDEX_PATH, parse_index
    return {e.id: (e.title, e.langs) for e in parse_index(INDEX_PATH)[0]}


def book_langs(tags):
    return [c for c in LANGS if any(LANG_NAMES[c] in t for t in (tags or []))]


def iter_corpus(worker=0, nworkers=1, period=True, local=True, mirror=True, log=print):
    """-> (key, meta, Book). key is unique over the coverage: 'pg<id>' or 'period/<source>/<doc id>'.
    Ids in the mirror fetch plan (mirror-only and sedthh-only) are never read from a local copy here; at the mirror
    stage (after every local shard) the verified mirror copy is used, read again from the fetch log at that moment,
    and a sedthh-only id whose mirror copy is missing falls back to its sedthh copy."""
    from beale.cp2_fetch import plan
    from beale.reading_rules import all_shards
    tags = gut_tags()
    planned = {i: g for i, g, _ in plan()}
    want, sed_fallback = {}, {}
    with open(SNAP, errors="replace") as f:
        for ln in f:
            r = json.loads(ln)
            if r.get("status") not in ("ok", "too_short") or not str(r.get("source", "")).startswith("hf:"):
                continue
            if int(r["id"]) in planned:
                sed_fallback.setdefault((r["source"], r["file"]), {})[int(r["id"])] = r.get("raw_id")
                continue
            want.setdefault((r["source"], r["file"]), {})[int(r["id"])] = r.get("raw_id")
    units = []
    if local:
        for src, p in all_shards():
            if (src.label, p.name) in want:
                units.append(("shard", src, p, want[(src.label, p.name)]))
    if mirror:
        for k in range(nworkers):
            units.append(("mirror", k, None, None))
    if period:
        for name, kind in PERIOD:
            d = ROOT / "data/raw/period_corpora" / name
            if d.exists():
                units.append(("period", name, kind, None))
    for ui, u in enumerate(units):
        if u[0] != "mirror" and ui % nworkers != worker:
            continue
        if u[0] == "shard":
            _, src, p, w = u
            seen = set()
            for bid, raw, text in src.iter_books(p):
                if bid not in w or bid in seen or (w[bid] is not None and str(raw) != str(w[bid])):
                    continue
                seen.add(bid)
                title, lg = tags.get(bid, ("", []))
                yield f"pg{bid}", {"id": bid, "source": src.label, "title": title, "langs": book_langs(lg)}, \
                    Book(text, lang=None)
        elif u[0] == "mirror":
            if u[1] != worker:
                continue
            mir = mirror_fetched()
            ids = [i for i in sorted(planned) if i % nworkers == worker]
            missing = [i for i in ids if i not in mir]
            log(f"mirror stage: {len(ids) - len(missing)} verified copies, {len(missing)} missing")
            for bid in ids:
                if bid not in mir:
                    continue
                title, lg = tags.get(bid, ("", []))
                text = gs_decode(mir[bid].read_bytes())
                yield f"pg{bid}", {"id": bid, "source": "mirror", "title": title, "langs": book_langs(lg)}, Book(text)
            fb = {}
            for (label, shard), d in sed_fallback.items():
                for bid, raw in d.items():
                    if bid in missing:
                        fb.setdefault((label, shard), {})[bid] = raw
            if fb:
                from beale.drift_refine import load_books
                texts = load_books(fb)
                log(f"mirror stage: {len(texts)} sedthh fallbacks")
                for (label, bid), text in sorted(texts.items(), key=lambda x: x[0][1]):
                    title, lg = tags.get(bid, ("", []))
                    yield f"pg{bid}", {"id": bid, "source": label, "title": title, "langs": book_langs(lg)}, Book(text)
        else:
            from beale.period_corpora import iter_docs, prepare
            _, name, kind, _ = u
            for doc_id, raw in iter_docs(ROOT / "data/raw/period_corpora" / name, kind):
                try:
                    text, _, _, meta = prepare(raw, kind=kind, units=False)
                except Exception as e:  # noqa: BLE001
                    log(f"period {name}/{doc_id}: {e!r}")
                    continue
                yield f"period/{name}/{doc_id}", {"id": doc_id, "source": f"period:{name}", "title": "",
                                                   "langs": []}, Book(text, has_header=False)


def gs_decode(data):
    from beale.gutenberg_scan import decode_text
    return decode_text(data)


# ============================================================================================ key units for hits
def unit_texts(book, stream):
    """Text of each unit of a word- or sentence-level stream (None for character streams)."""
    if stream in ("w", "last", "second"):
        return tokenize(book.body)
    if stream in ("wh", "last_hs", "second_hs"):
        return tokenize(book.body, split_hyphens=True)
    if stream == "rev":
        return tokenize(book.body)[::-1]
    if stream == "rev_hs":
        return tokenize(book.body, split_hyphens=True)[::-1]
    if stream.startswith(("apos", "contr")):
        return tokenize(split_apostrophes(book.clean, "all" if stream.startswith("apos") else "contr"),
                        split_hyphens=stream.endswith("_hs"))
    if stream.startswith("nohead"):
        return tokenize(strip_headings_notes(book.body), split_hyphens=stream.endswith("_hs"))
    if stream == "sent":
        return [u for u in sentence_units(book.clean) if re.search(r"[^\W\d_]", u)]
    if stream == "para":
        return [u for u in paragraph_units(book.clean) if re.search(r"[^\W\d_]", u)]
    if stream == "line":
        return book.verse()[0]
    return None


WORD_STREAMS = {"w", "wh", "last", "last_hs", "second", "second_hs", "rev", "rev_hs", "apos", "apos_hs", "contr",
                "contr_hs", "nohead", "nohead_hs"}


def make_hit(key, meta, book, row, stream, target, tkey, wrap, r):
    off, _ = target_offsets(target)
    Sx = book.stream(stream)
    s0 = r["start"] - 1
    idx = s0 + off
    if wrap:
        idx = idx % len(Sx)
    dec = np.asarray(Sx, np.int64)[idx]
    h = {"key": key, "id": meta["id"], "title": meta["title"], "source": meta["source"], "row": row,
         "stream": stream, "target": target, "table": tkey, "wrap": wrap, "z": r["z"], "start": r["start"],
         "stats": {k: v for k, v in r.items() if not k.startswith("_")},
         "decoded": "".join(chr(97 + int(x)) if x < 26 else "_" for x in dec[:N_DECODE]), "t": now_iso()}
    ut = unit_texts(book, stream)
    span = None
    if ut is not None and len(ut) == len(Sx):
        if wrap:
            h["key_units"] = [ut[int(i)] for i in idx[:20]]
        else:
            span = ut[s0: s0 + int(off.max()) + 1]
            h["key_units"] = span[:20]
    d26 = dec[dec < 26]
    h.update(triage(d26, span if stream in WORD_STREAMS and not wrap else None))
    return h


# ============================================================================================ scoring backends
def score_batch(books, tests, backend):
    """books: [(key, meta, Book)]; tests: [(row, stream, target, tkey, wrap)].
    -> {book index: {row: {stream|target: stats | None | 'same_as_base'}}}."""
    out = {i: {} for i in range(len(books))}
    for row, st, tg, tkey, wrap in tests:
        off, _ = target_offsets(tg)
        idx, S_ = [], []
        for i, (key, meta, b) in enumerate(books):
            if row == "H102" and tkey[:2] not in meta["langs"]:
                continue
            if row == "H105" and st == "line" and not b.verse()[1]:
                continue
            if st in SAME_AS and b.same_as_base(st):
                out[i].setdefault(row, {})[f"{st}|{tg}"] = "same_as_base"
                continue
            x = b.stream(st)
            if (len(x) <= int(off.max()) + 1) if not wrap else len(x) < 1000:
                out[i].setdefault(row, {})[f"{st}|{tg}"] = None
                continue
            idx.append(i)
            S_.append(x)
        if not idx:
            continue
        if backend == "gpu":
            from beale.cp2_gpu import slide_table_batch
            scs = slide_table_batch(S_, off, tkey, wrap)
        else:
            scs = [slide(x, off, tkey, wrap) for x in S_]
        for i, sc in zip(idx, scs):
            out[i].setdefault(row, {})[f"{st}|{tg}"] = _stats(sc) if sc is not None and len(sc) > 1 else None
    return out


def all_tests(rows):
    tests = []
    for row in rows:
        if row == "H102":
            for c in LANGS:
                tests += [("H102", s, t, k, w) for s, t, k, w in row_tests("H102", lang=c)]
        else:
            tests += [(row, s, t, k, w) for s, t, k, w in row_tests(row)]
    return tests


def frozen_thresholds():
    p = OUT / "thresholds.json"
    if not p.exists():
        raise SystemExit("thresholds.json missing: run `calibrate null` and `thresholds` first")
    th = json.loads(p.read_text())
    if not th.get("frozen_at"):
        raise SystemExit("thresholds are not frozen (thresholds.json has no frozen_at): freeze before scoring")
    return {r: v["threshold"] for r, v in th["rows"].items()}


def run_rows(rows, backend="gpu", limit=None, log=print, worker=0, nworkers=1, smoke_null=False, tag="all"):
    """Score every book of the coverage on the given rows. smoke_null: shuffled targets, for testing the plumbing
    without scoring the real ciphers."""
    thr = frozen_thresholds() if not smoke_null else {r: 7.0 for r in rows}
    d = RUN if not smoke_null else OUT / "run_smoke"
    d.mkdir(parents=True, exist_ok=True)
    resf, hitf, progf = (d / f"results_{tag}_w{worker}.jsonl", d / f"hits_{tag}_w{worker}.jsonl",
                         d / f"progress_{tag}_w{worker}.json")
    done = set()
    if resf.exists():
        for ln in resf.read_text(errors="replace").splitlines():
            try:
                done.add(json.loads(ln)["key"])
            except (ValueError, KeyError):
                pass
    tests = all_tests(rows)
    if smoke_null:
        rng = np.random.default_rng(0)
        import beale.corpus_passes2 as cp
        for k in list(CIPH):
            CIPH[k] = rng.permutation(CIPH[k])
        cp.B3 = CIPH["B3"]  # segments (H108) read the module-level B3
    stop = OUT / "STOP"
    term = {"f": False}
    signal.signal(signal.SIGTERM, lambda *_: term.update(f=True))
    t0, n_books, n_hits = time.time(), 0, 0
    timing = {"tok": 0.0, "score": 0.0}
    batch, units = [], 0

    def flush():
        nonlocal n_books, n_hits
        ta = time.time()
        need = sorted({t[1] for t in tests})
        for key, meta, b in batch:  # build every stream first (CPU), so the timing splits tokenizing / scoring
            for st in need:
                if st == "line" and not b.verse()[1]:
                    continue
                b.stream(st)
                if st in SAME_AS:
                    b.stream(SAME_AS[st])
        tb = time.time()
        res = score_batch(batch, tests, backend)
        tc = time.time()
        timing["tok"] += tb - ta
        timing["score"] += tc - tb
        with open(resf, "a") as fr, open(hitf, "a") as fh:
            for i, (key, meta, b) in enumerate(batch):
                rec = {"key": key, "id": meta["id"], "source": meta["source"], "title": meta["title"][:120],
                       "langs": meta["langs"], "rows": rows, "t": now_iso(),
                       "n": {s: int(len(b.stream(s))) for s in sorted({t[1] for t in tests if t[0] != "H102"})},
                       "res": res[i]}
                fr.write(json.dumps(rec) + "\n")
                for row, rr in res[i].items():
                    for k, r in rr.items():
                        if isinstance(r, dict) and r["z"] >= thr[row]:
                            st, tg = k.split("|")
                            tkey = next(t[3] for t in tests if t[0] == row and t[1] == st and t[2] == tg
                                        and (row != "H102" or t[3][:2] in meta["langs"]))
                            fh.write(json.dumps(make_hit(key, meta, b, row, st, tg, tkey, ROWS[row].get("wrap", False),
                                                         r)) + "\n")
                            n_hits += 1
        n_books += len(batch)
        progf.write_text(json.dumps({"books": n_books, "hits": n_hits, "secs": round(time.time() - t0),
                                     "books_per_s": round(n_books / max(1, time.time() - t0), 3), "t": now_iso()}))
        log(f"{tag} w{worker}: {n_books} books, {n_hits} hits, {time.time() - t0:.0f}s "
            f"(tokenize {timing['tok']:.0f}s, score {timing['score']:.0f}s)")

    for key, meta, b in iter_corpus(worker, nworkers, log=log):
        if term["f"] or stop.exists():
            log("stop requested")
            break
        if key in done:
            continue
        batch.append((key, meta, b))
        units += len(b.body) // 6
        if units >= BATCH_UNITS or len(batch) >= 400:
            flush()
            batch, units = [], 0
        if limit and n_books + len(batch) >= limit:
            break
    if batch:
        flush()
    return 0


# ============================================================================================ held-out halves (A2)
def a2_generic(Sx, off, tkey, wrap, n_null=400, seed=0):
    """Acceptance rule A2 for any (stream, offsets, table): fix the start with one half of the numbers (offsets kept
    absolute, so relative addressing keeps its positions), decode the other half there, z against shuffles."""
    from beale.corpus_passes2 import table
    T, A = table(tkey)
    rng = np.random.default_rng(seed)
    off = np.asarray(off, np.int64)
    h = len(off) // 2
    out = []
    for fit, test in ((off[:h], off[h:]), (off[h:], off[:h])):
        sc = slide(Sx, fit - (0 if wrap else 0), tkey, wrap)
        s = int(np.argmax(sc))
        idx = s + test
        idx = idx % len(Sx) if wrap else idx[(idx >= 0) & (idx < len(Sx))]
        d = np.asarray(Sx, np.int64)[idx]

        def q(x):
            return float(T[((x[:-3] * A + x[1:-2]) * A + x[2:-1]) * A + x[3:]].mean())
        o = q(d)
        null = np.array([q(rng.permutation(d)) for _ in range(n_null)])
        out.append({"start_fit": s + 1, "z_heldout": round(float((o - null.mean()) / null.std()), 2)})
    return out


# ============================================================================================ H099 / H100 rescans
def rescan_replacements(backend="gpu", limit=None, log=print):
    """The original passes on every mirror copy fetched (mirror-only ids: never letter- or numeral-scanned;
    sedthh-only ids: better copies): word-initial pass (both hyphen conventions; gutenberg_scan.score_body), letter
    pass (letter_scan.score_letters), numeral pass (reading_rules.score_body_numeral). Thresholds: the standing
    z >= 7.0 of each pass. Hits are re-derived on the CPU with the passes' own hit functions."""
    from beale.gutenberg_scan import score_body
    from beale.letter_scan import TARGETS_L, find_letter_hits, letter_stream, score_letters
    from beale.reading_rules import score_body_numeral
    RESCAN.mkdir(parents=True, exist_ok=True)
    resf, hitf = RESCAN / "results.jsonl", RESCAN / "hits.jsonl"
    done = set()
    if resf.exists():
        for ln in resf.read_text().splitlines():
            try:
                done.add(json.loads(ln)["id"])
            except (ValueError, KeyError):
                pass
    tags = gut_tags()
    mir = mirror_fetched()
    grp = {}
    tsv = ROOT / "data/raw/gutenberg_mirror.fetched.tsv"
    for ln in tsv.read_text().splitlines()[1:]:
        p = ln.split("\t")
        grp[int(p[0])] = p[1]
    stop = OUT / "STOP"
    t0, n = time.time(), 0
    ids = [i for i in sorted(mir) if i not in done]
    if limit:
        ids = ids[:limit]
    B = 200 if backend == "gpu" else 1
    for k in range(0, len(ids), B):
        if stop.exists():
            log("stop requested")
            break
        chunk = ids[k: k + B]
        books = []
        for bid in chunk:
            text = gs_decode(mir[bid].read_bytes())
            books.append((bid, tags.get(bid, ("", []))[0], text))
        if backend == "gpu":
            recs = _rescan_gpu(books)
        else:
            recs = []
            for bid, title, text in books:
                body = Book(text).body
                f1, h1 = score_body(bid, title, body)
                L = letter_stream(text)
                f2 = score_letters(L) if len(L) >= 975 else None
                h2 = find_letter_hits(bid, title, text, L, f2) if f2 else []
                f3, h3 = score_body_numeral(bid, title, body)
                recs.append((bid, title, f1, h1, f2, h2, f3, h3))
        with open(resf, "a") as fr, open(hitf, "a") as fh:
            for bid, title, f1, h1, f2, h2, f3, h3 in recs:
                fr.write(json.dumps({"id": bid, "title": title, "group": grp.get(bid), "word": f1, "letter": f2,
                                     "numeral": f3, "t": now_iso()}) + "\n")
                for pass_, hs in (("word", h1), ("letter", h2), ("numeral", h3)):
                    for h in hs:
                        h["pass"] = pass_
                        h["group"] = grp.get(bid)
                        fh.write(json.dumps(h, default=str) + "\n")
        n += len(chunk)
        log(f"rescan: {n}/{len(ids)} books, {time.time() - t0:.0f}s")
    return 0


def _rescan_gpu(books):
    """GPU version of the three original passes for a batch; hits re-derived on the CPU (z >= 7)."""
    from beale.gpu_scan import score_bodies_gpu, scan_words_gpu
    from beale.gutenberg_scan import TARGETS, TARGETS_HS, find_hits
    from beale.letter_scan import TARGETS_L, Z_HIT, find_letter_hits, letter_stream
    from beale.m6_keysearch import word_initials
    from beale.reading_rules import (_num_targets, _span_numerals, is_numeral, numeral_density, numeral_initials,
                                     numeral_tokenize, NUM_MIN)
    bodies = [(bid, title, text, Book(text).body) for bid, title, text in books]
    W = [{"W": word_initials(b), "Wh": word_initials(b, split_hyphens=True)} for _, _, _, b in bodies]
    F1 = score_bodies_gpu(W)
    Ls = [letter_stream(t) for _, _, t, _ in bodies]
    F2 = scan_words_gpu([L if len(L) >= 975 else None for L in Ls], {"quad": TARGETS_L})
    T1, T2 = _num_targets()
    out = []
    for (bid, title, text, body), w, f1, L, f2 in zip(bodies, W, F1, Ls, F2):
        h1 = []
        if f1.get("status") != "too_short":
            f1["status"] = "ok"
            h1 = find_hits(bid, title, w["W"], {k: f1[k] for k in ("quad", "alpha")}, lambda: tokenize(body))
            if "quad_hs" in f1:
                hh = find_hits(bid, title, w["Wh"], {"quad": f1["quad_hs"], "alpha": f1["alpha_hs"]},
                               lambda: tokenize(body, split_hyphens=True), targets=TARGETS_HS)
                for h in hh:
                    h["hyphens"] = "split"
                h1 += hh
        h2 = find_letter_hits(bid, title, text, L, f2) if len(L) >= 975 else []
        # numeral pass (same qualification rule as reading_rules.score_body_numeral)
        toks = numeral_tokenize(body)
        n_num, wmax, flag = numeral_density(toks)
        f3 = {"tok": "v3+numerals", "n_words": len(toks), "n_numerals": n_num, "max_numerals_in_3000": wmax}
        h3 = []
        if wmax < NUM_MIN:
            f3["status"] = "sparse"
        else:
            Wn = numeral_initials(body, tokens=toks)
            r = scan_words_gpu([Wn], T1)[0]
            f3.update(r, status="ok")
            h3 = find_hits(bid, title, Wn, r, lambda: toks, targets=T1)
            _span_numerals(h3, flag, T1)
            toks_h = numeral_tokenize(body, split_hyphens=True)
            if len(toks_h) != len(toks):
                Wnh = numeral_initials(body, tokens=toks_h)
                r2 = scan_words_gpu([Wnh], T2)[0]
                f3["quad_hs"], f3["alpha_hs"] = r2["quad"], r2["alpha"]
                hh = find_hits(bid, title, Wnh, r2, lambda: toks_h, targets=T2)
                flag_h = np.fromiter((is_numeral(t) for t in toks_h), bool, len(toks_h))
                _span_numerals(hh, flag_h, T2)
                for h in hh:
                    h["hyphens"] = "split"
                h3 += hh
        out.append((bid, title, f1, h1, f2 if len(L) >= 975 else None, h2, f3, h3))
    return out


# ============================================================================================ token re-check (2026-12-05)
def recheck_sample(n=300, seed=5, tag="words", log=print):
    """Re-score a random sample of already-written books with the tokened GPU kernel (cp2_gpu, completion token) and
    compare every test row by row with the stored record (start exact; z, best, mean, sd within 1e-6).
    -> data/derived/corpus_passes2/token_recheck.json"""
    import glob
    from beale.cp2_triage import _book_for
    recs = []
    for f in sorted(glob.glob(str(RUN / f"results_{tag}_w*.jsonl"))):
        recs += [json.loads(x) for x in open(f)]
    rng = np.random.default_rng(seed)
    pick = [recs[i] for i in rng.choice(len(recs), min(n, len(recs)), replace=False)]
    rows = sorted({row for r in pick for row in r["rows"]})
    tests = all_tests(rows)
    books = []
    for r in pick:
        b = _book_for(r["key"])
        books.append((r["key"], {"id": r["id"], "langs": r["langs"], "title": r["title"], "source": r["source"]}, b))
        _book_for.__defaults__[0].clear()  # keep every book (the helper caches only one)
    new = score_batch(books, tests, "gpu")
    n_cmp, diffs = 0, []
    for i, r in enumerate(pick):
        for row, rr in r["res"].items():
            for k, v in rr.items():
                w = new[i].get(row, {}).get(k)
                if not isinstance(v, dict) or not isinstance(w, dict):
                    if (v if not isinstance(v, dict) else "stats") != (w if not isinstance(w, dict) else "stats"):
                        diffs.append([r["key"], row, k, str(v)[:40], str(w)[:40]])
                    continue
                n_cmp += 1
                if v["start"] != w["start"] or any(abs(v[x] - w[x]) > 1e-6 for x in ("z", "best", "mean", "sd")):
                    diffs.append([r["key"], row, k, v["z"], w["z"], v["start"], w["start"]])
    out = {"books": len(pick), "tests_compared": n_cmp, "n_diffs": len(diffs), "diffs": diffs[:50],
           "t": now_iso()}
    (OUT / "token_recheck.json").write_text(json.dumps(out, indent=1))
    log(f"token recheck: {len(pick)} books, {n_cmp} tests, {len(diffs)} differences")
    return out
