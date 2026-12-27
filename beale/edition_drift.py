"""Edition drift: how far does a Gutenberg transcription's word count wander from a period printing's,
and what does that do to the key scan's power?  Results: results/edition_drift.md.

The key scans number a book's words on the digital text they scan. A real encoder counted words in a
period printing. Wherever the two copies differ in word count (compound spelling, hyphenation,
wording, notes, headers), the numbering shifts: for the scan each such place is one more "slip".

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.edition_drift match               # author + title candidates, 5-gram check
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.edition_drift match --title-pass  # title-only candidates for the rest
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.edition_drift align      # word alignment and drift statistics (align.jsonl)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.edition_drift pairs      # accepted pairs -> pairs.json; texts of the power pairs cached
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.edition_drift events     # sample of events with context, for the by-eye read
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.edition_drift freeze     # design_frozen.json (before any power trial)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.edition_drift power --part i/n   # resumable trial workers (run_power.sh starts two)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.edition_drift report     # results/edition_drift.json + console tables

Every step is resumable; `touch data/derived/edition_drift/STOP` stops the power workers after the current unit.
The by-eye labels of the sampled events are in data/derived/edition_drift/events_labelled.json (made by hand
from events_sample.json); ocr_candidates.json (the Internet Archive scans tried) is hand-made too.

Reads (never writes) the scans' outputs: data/derived/gutenberg_scan/results.jsonl is the catalog of
which Gutenberg copy each book id was scanned from; data/derived/period_corpora/*/results.jsonl gives
the period documents' header metadata. The real ciphers are never scored: only their number
distributions are used as weights for synthetic ciphers, exactly as drift_refine.cal_synth does.
Writes only data/derived/edition_drift/ and results/edition_drift.{md,json}.
"""
import argparse
import bisect
import difflib
import json
import math
import os
import re
import sys
import time
import unicodedata
import zipfile
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale.m6_keysearch import _FOLD, tokenize, word_initials  # noqa: E402
from beale.ngram import strip_gutenberg  # noqa: E402

OUT = ROOT / "data/derived/edition_drift"
CACHE = OUT / "cache"
RES_JSON = ROOT / "results/edition_drift.json"
RES_MD = ROOT / "results/edition_drift.md"
SCAN_RESULTS = ROOT / "data/derived/gutenberg_scan/results.jsonl"   # read-only
PERIOD_RAW = ROOT / "data/raw/period_corpora"
PERIOD_DER = ROOT / "data/derived/period_corpora"                    # read-only
MIRROR = ROOT / "data/raw/gutenberg_mirror"

MIN_WORDS = 20_000        # period documents and aligned bodies shorter than this are not used
KEYED = ("evans", "ecco", "wright", "docsouth")
PERIODS = ((1640, 1749), (1750, 1799), (1800, 1849), (1850, 1885))   # by the period edition's imprint year


def now():
    return datetime.now().isoformat(timespec="seconds")


def _jdump(obj, path, **kw):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, default=lambda o: o.item() if hasattr(o, "item") else str(o), **kw))
    os.replace(tmp, path)


# =========================================================================== catalogs and loaders
def gut_catalog():
    """Every book the Gutenberg scan recorded as ok: id, title ("Title, by Author", from GUTINDEX), the
    copy it was scanned from (source label, shard, raw id) and its word counts. Cached."""
    f = OUT / "gut_catalog.json"
    if f.exists():
        return json.loads(f.read_text())
    G = {}
    with open(SCAN_RESULTS, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if r.get("status") == "ok":
                G[int(r["id"])] = {k: r.get(k) for k in ("id", "title", "source", "file", "raw_id", "n_words", "n_words_hs")}
    out = list(G.values())
    _jdump(out, f)
    return out


def load_gut(recs):
    """[catalog records] -> {id: body}, the body exactly as the scan scored it (strip_gutenberg of the
    same local copy). HF copies through drift_refine.load_books; mirror copies from data/raw/gutenberg_mirror."""
    from beale.drift_refine import load_books
    from beale.gutenberg_scan import decode_text
    needed, out = defaultdict(dict), {}
    for g in recs:
        if g.get("source") and "hf:" in g["source"]:
            needed[(g["source"], g["file"])][int(g["id"])] = g.get("raw_id")
        else:
            p = MIRROR / (g.get("file") or f"{g['id']}.txt")
            if p.exists():
                out[int(g["id"])] = strip_gutenberg(decode_text(p.read_bytes()))
    for key, want in needed.items():
        for (_, pg), t in load_books({key: want}).items():
            out[int(pg)] = strip_gutenberg(t)
    return out


def period_members():
    """Every TEI member of the keyed period corpora: {src, zip, member, id}. ECCO-TCP holds one member
    per volume (K008158.001, .002): each volume is its own document here."""
    rows, seen = [], set()
    spec = (("evans", "evans_P5"), ("ecco", "ecco_P5"), ("wright", "wright"), ("docsouth", "docsouth"))
    for src, d in spec:
        for z in sorted((PERIOD_RAW / d).glob("*.zip")):
            with zipfile.ZipFile(z) as zz:
                for nm in sorted(zz.namelist()):
                    if not nm.lower().endswith(".xml") or nm.endswith("/"):
                        continue
                    base = Path(nm).name
                    if (src, base) in seen:      # DocSouth repeats documents across its collections
                        continue
                    seen.add((src, base))
                    rows.append({"src": src, "zip": str(z.relative_to(ROOT)), "member": nm, "id": base.split(".")[0],
                                 "doc": base.rsplit(".xml", 1)[0]})
    return rows


def period_meta():
    """{(src, id): header metadata} from the period scan's own results (read-only)."""
    meta = {}
    for src in KEYED:
        f = PERIOD_DER / src / "results.jsonl"
        if not f.exists():
            continue
        for ln in open(f, encoding="utf-8", errors="replace"):
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            m = dict(r.get("meta") or {})
            m["n_words_max"] = max(m.get("n_words_max", 0), r.get("n_words") or 0, meta.get((src, r["id"]), {}).get("n_words_max", 0))
            meta[(src, r["id"])] = m
    return meta


def load_period(rec):
    """Period document -> the running text the period scan tokenized (period_corpora.prepare: front +
    body + back, notes excluded, printed line-end breaks joined), or the OCR running text."""
    from beale.period_corpora import prepare
    kind = rec.get("kind", "tei")
    if kind == "tei":
        with zipfile.ZipFile(ROOT / rec["zip"]) as z:
            raw = z.read(rec["member"]).decode("utf-8", errors="replace")
        text, doc, _, meta = prepare(raw, "tei", units=False)
        return text, meta
    p = ROOT / rec["file"]
    raw = p.read_text(encoding="utf-8", errors="replace")
    text, _, _, meta = prepare(raw, kind, units=False)
    return text, meta


def year_of(s):
    m = re.search(r"1[5-9]\d\d", s or "")
    return int(m.group(0)) if m else None


def period_bin(y):
    for lo, hi in PERIODS:
        if y is not None and lo <= y <= hi:
            return f"{lo}-{hi}"
    return "other"


# =========================================================================== metadata matching
_STOP = set("the a an of and or in to with by for on at from his her its being as that which is are into written new "
            "edition volume vol volumes containing electronic history life adventures story tale novel account letters "
            "works complete".split())


def _norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z ]+", " ", s)


def _title_words(s, n=None):
    w = [x for x in _norm(s).split() if x not in _STOP and len(x) > 2]
    return w[:n] if n else w


def metadata_candidates(max_cands=12):
    """Period document -> Gutenberg ids whose author shares a name word and whose title shares most of
    its content words. Loose on purpose: the shingle check and the alignment decide."""
    G = gut_catalog()
    by_name = defaultdict(list)
    for g in G:
        t = g["title"] or ""
        m = re.search(r",\s+by\s+(.*)$", t)
        if not m:
            continue
        g["_tt"] = set(_title_words(t[:m.start()]))
        for w in set(_norm(m.group(1)).split()):
            if len(w) > 3:
                by_name[w].append(g)
    meta = period_meta()
    out = []
    for rec in period_members():
        m = meta.get((rec["src"], rec["id"]))
        if not m or m.get("n_words_max", 0) < MIN_WORDS:
            continue
        au = m.get("author", "")
        names = _norm(au.split(",")[0] if ("," in au and rec["src"] != "docsouth") else au).split()
        tt = set(_title_words(m.get("title", ""), 8))
        if not tt:
            continue
        cands, seen = [], set()
        for w in set(x for x in names if len(x) > 3):
            for g in by_name.get(w, []):
                if g["id"] in seen or not g["_tt"]:
                    continue
                seen.add(g["id"])
                k = len(g["_tt"] & tt)
                sc = k / min(len(g["_tt"]), len(tt))
                if k >= 1 and sc >= 0.6 and (g["n_words"] or 0) >= MIN_WORDS:
                    cands.append((sc, k, g["id"]))
        cands.sort(reverse=True)
        if cands:
            out.append({**rec, "title": m.get("title", "")[:200], "author": au[:120], "date": m.get("source_date", ""),
                        "year": year_of(m.get("source_date", "")), "cands": [c[2] for c in cands[:max_cands]]})
    return out


def title_candidates(skip_docs=(), max_cands=6, y_max=1885):
    """Second pass, for period documents the author match missed ("Written by Himself", bracketed or
    absent authors): Gutenberg titles sharing most of the period title's first content words, weighted
    by how rare each word is among Gutenberg titles. The shingle check then decides."""
    G = gut_catalog()
    df, gt = Counter(), {}
    for g in G:
        t = g["title"] or ""
        m = re.search(r",\s+by\s+(.*)$", t)
        w = set(_title_words(t[:m.start()] if m else t))
        gt[g["id"]] = w
        df.update(w)
    idf = {w: math.log(len(G) / c) for w, c in df.items()}
    inv = defaultdict(list)
    for gid, w in gt.items():
        for x in w:
            inv[x].append(gid)
    nw = {g["id"]: g["n_words"] or 0 for g in G}
    meta, out = period_meta(), []
    for rec in period_members():
        m = meta.get((rec["src"], rec["id"]))
        if not m or m.get("n_words_max", 0) < MIN_WORDS or rec["doc"] in skip_docs:
            continue
        y = year_of(m.get("source_date", ""))
        if y is None or y > y_max:
            continue
        tt = [w for w in dict.fromkeys(_title_words(m.get("title", ""), 6)) if w in idf]
        tot = sum(idf[w] for w in tt)
        if len(tt) < 2 or tot <= 0:
            continue
        sc = Counter()
        for w in tt:
            if len(inv[w]) <= 3000:
                for gid in inv[w]:
                    sc[gid] += idf[w]
        cands = [(v / tot, gid) for gid, v in sc.items() if v / tot >= 0.6 and nw[gid] >= MIN_WORDS
                 and sum(idf[w] for w in gt[gid] & set(tt)) >= 0.5 * sum(idf[w] for w in gt[gid])]
        cands.sort(reverse=True)
        if cands:
            out.append({**rec, "title": m.get("title", "")[:200], "author": m.get("author", "")[:120],
                        "date": m.get("source_date", ""), "year": y, "cands": [c[1] for c in cands[:max_cands]],
                        "pass": "title"})
    return out


# =========================================================================== tokens and alignment
def match_keys(tokens):
    """Tokens -> keys used only to decide that two words are the same word: lower case, accents folded,
    apostrophes and hyphens dropped ("to-day" = "today", "don't" = "dont")."""
    out = []
    for t in tokens:
        k = t.replace("'", "").replace("-", "")
        k = k.lower() if k.isascii() else k.translate(_FOLD)
        out.append(k or "x")
    return out


def to_ids(ka, kb):
    voc = {}
    A = np.fromiter((voc.setdefault(k, len(voc)) for k in ka), np.int64, len(ka))
    B = np.fromiter((voc.setdefault(k, len(voc)) for k in kb), np.int64, len(kb))
    return A, B


def _khash(X, k):
    n = len(X) - k + 1
    if n <= 0:
        return np.zeros(0, np.uint64)
    h = np.zeros(n, np.uint64)
    with np.errstate(over="ignore"):
        for t in range(k):
            h = h * np.uint64(1000003) + X[t:n + t].astype(np.uint64) + np.uint64(12345)
    return h


def _lis(js):
    """Indices of a longest strictly increasing subsequence of js."""
    tails, tails_idx, prev = [], [], [-1] * len(js)
    for t, j in enumerate(js):
        p = bisect.bisect_left(tails, j)
        if p == len(tails):
            tails.append(j)
            tails_idx.append(t)
        else:
            tails[p] = j
            tails_idx[p] = t
        prev[t] = tails_idx[p - 1] if p else -1
    out, t = [], tails_idx[-1] if tails_idx else -1
    while t >= 0:
        out.append(t)
        t = prev[t]
    return out[::-1]


def _anchors(A, B, k):
    """Monotone anchors from k-grams that occur exactly once in each sequence. -> [(i, j)] (k-gram starts)."""
    ha, hb = _khash(A, k), _khash(B, k)
    if not len(ha) or not len(hb):
        return []
    ua, ia, ca = np.unique(ha, return_index=True, return_counts=True)
    ub, ib, cb = np.unique(hb, return_index=True, return_counts=True)
    ua, ia = ua[ca == 1], ia[ca == 1]
    ub, ib = ub[cb == 1], ib[cb == 1]
    _, xa, xb = np.intersect1d(ua, ub, assume_unique=True, return_indices=True)
    i, j = ia[xa], ib[xb]
    o = np.argsort(i)
    i, j = i[o], j[o]
    keep = _lis(j.tolist())
    return [(int(i[t]), int(j[t])) for t in keep]


DIFF_LIMIT = 4_000_000     # a gap is handed to difflib only when len_a * len_b is at most this


def _fill(A, B, i0, i1, j0, j1, ma, level=0):
    """Match A[i0:i1] to B[j0:j1] (both unmatched so far), writing ma[i] = j. Unique k-gram anchors
    (k = 6, 3, 1), recursing into the gaps; small gaps go to difflib (longest matching blocks)."""
    na, nb = i1 - i0, j1 - j0
    if na <= 0 or nb <= 0:
        return
    if na * nb <= DIFF_LIMIT and (level > 0 or na * nb <= 250_000):
        sm = difflib.SequenceMatcher(None, A[i0:i1].tolist(), B[j0:j1].tolist(), autojunk=False)
        for a, b, n in sm.get_matching_blocks():
            if n:
                ma[i0 + a:i0 + a + n] = np.arange(j0 + b, j0 + b + n)
        return
    for k in ((6, 3, 1) if level == 0 else (3, 1)):
        anc = _anchors(A[i0:i1], B[j0:j1], k)
        if len(anc) >= 2 or (anc and k == 1):
            break
    else:
        return
    # write the anchors (monotone; overlapping anchors must agree), then recurse into the gaps
    li, lj = i0 - 1, j0 - 1
    pts = []
    for a, b in anc:
        for t in range(k):
            i, j = i0 + a + t, j0 + b + t
            if i > li and j > lj:
                ma[i] = j
                li, lj = i, j
                pts.append((i, j))
    pi, pj = i0 - 1, j0 - 1
    for i, j in pts + [(i1, j1)]:
        if i - pi > 1 and j - pj > 1:
            _fill(A, B, pi + 1, i, pj + 1, j, ma, level + 1)
        pi, pj = i, j


def align_ids(A, B):
    """-> ma: for each index of A, the matched index of B or -1. Monotone."""
    ma = np.full(len(A), -1, np.int64)
    _fill(A, B, 0, len(A), 0, len(B), ma)
    return ma


MIN_RUN = 3        # a stretch of consecutive matched words counts as aligned text when at least this long
BODY_RUN = 10      # the body starts / ends at the first / last run at least this long


def runs_of(ma, min_run=MIN_RUN):
    """Maximal runs of consecutive matches (i+1 -> j+1). -> arrays (i_start, j_start, length), runs
    of at least min_run words only."""
    idx = np.nonzero(ma >= 0)[0]
    if not len(idx):
        z = np.zeros(0, np.int64)
        return z, z, z
    j = ma[idx]
    brk = np.nonzero((np.diff(idx) != 1) | (np.diff(j) != 1))[0] + 1
    st = np.concatenate([[0], brk])
    en = np.concatenate([brk, [len(idx)]])
    ln = en - st
    keep = ln >= min_run
    return idx[st][keep], j[st][keep], ln[keep]


def drift_stats(ma, Wa, Wb, windows=(1000, 3000)):
    """Drift of copy B against copy A over the aligned body.

    Offset d = j - i on each run of aligned words. An EVENT is a change of d between two consecutive
    runs; its size is the change (positive: copy B has that many more words there than copy A).
    Returns (summary dict, events array [i_end, j_end, i_next, j_next, size])."""
    ri, rj, rl = runs_of(ma)
    big = np.nonzero(rl >= BODY_RUN)[0]
    if len(big) < 2:
        return None, None
    r0, r1 = big[0], big[-1]
    ri, rj, rl = ri[r0:r1 + 1], rj[r0:r1 + 1], rl[r0:r1 + 1]
    d = rj - ri
    i_end, j_end = ri + rl - 1, rj + rl - 1
    body = (int(ri[0]), int(i_end[-1]) + 1)
    body_b = (int(rj[0]), int(j_end[-1]) + 1)
    n_body = body[1] - body[0]
    ch = np.nonzero(np.diff(d) != 0)[0]
    ev = np.stack([i_end[ch], j_end[ch], ri[ch + 1], rj[ch + 1], d[ch + 1] - d[ch]], 1) if len(ch) else np.zeros((0, 5), np.int64)
    size = ev[:, 4]
    # first letters under the best piecewise-constant offset: inside each gap between runs, the words
    # take the offset of the run before or after, whichever agrees better
    off = np.zeros(n_body, np.int64)
    aligned = np.zeros(n_body, bool)
    for k in range(len(ri)):
        a = ri[k] - body[0]
        off[a:a + rl[k]] = d[k]
        aligned[a:a + rl[k]] = True
    Wa_b = Wa[body[0]:body[1]]
    pos = np.arange(body[0], body[1])
    for k in range(len(ri) - 1):
        g0, g1 = i_end[k] + 1, ri[k + 1]
        if g1 <= g0:
            continue
        best = None
        for dd in ((d[k],) if d[k] == d[k + 1] else (d[k], d[k + 1])):
            jj = np.arange(g0, g1) + dd
            ok = (jj >= 0) & (jj < len(Wb))
            mis = int((~ok).sum() + (Wb[jj[ok]] != Wa[g0:g1][ok]).sum())
            if best is None or mis < best[0]:
                best = (mis, dd)
        off[g0 - body[0]:g1 - body[0]] = best[1]
    jj = pos + off
    ok = (jj >= 0) & (jj < len(Wb))
    diff = np.ones(n_body, bool)
    diff[ok] = Wb[jj[ok]] != Wa_b[ok]
    same_off_gap = ~aligned
    # the same, restricted to gaps where the offset does not change (substituted or respelt words)
    sub_gap = np.zeros(n_body, bool)
    for k in range(len(ri) - 1):
        if d[k] == d[k + 1]:
            sub_gap[i_end[k] + 1 - body[0]:ri[k + 1] - body[0]] = True
    summ = {
        "body_a": body, "body_b": body_b, "n_body_words": n_body, "n_body_words_b": body_b[1] - body_b[0],
        "share_words_in_runs": float(aligned.mean()),
        "n_events": int(len(ev)),
        "events_per_10_words": float(len(ev) / (n_body / 10)),
        "size_mix": {"+1": int((size == 1).sum()), "-1": int((size == -1).sum()), "+-2": int((np.abs(size) == 2).sum()),
                     "3..12": int(((np.abs(size) >= 3) & (np.abs(size) <= 12)).sum()),
                     "13..42": int(((np.abs(size) >= 13) & (np.abs(size) <= 42)).sum()),
                     ">42": int((np.abs(size) > 42).sum())},
        "net_offset_change": int(d[-1] - d[0]),
        "first_letter_differs": float(diff.mean()),
        "first_letter_differs_same_offset_gaps": float((diff & sub_gap).mean()),
        "words_outside_runs": float(same_off_gap.mean()),
        "windows": {},
    }
    ev_i = ev[:, 0] - body[0]
    for w in windows:
        nw = n_body // w
        if nw:
            cnt = np.bincount(np.minimum(ev_i // w, nw)[ev_i // w < nw], minlength=nw)[:nw]
            summ["windows"][str(w)] = {"n": int(nw), "0": int((cnt == 0).sum()), "1": int((cnt == 1).sum()),
                                       "2": int((cnt == 2).sum()), "3+": int((cnt >= 3).sum()),
                                       "mean": float(cnt.mean())}
    return summ, ev


def align_texts(text_a, text_b, split_hyphens):
    ta, tb = tokenize(text_a, split_hyphens), tokenize(text_b, split_hyphens)
    A, B = to_ids(match_keys(ta), match_keys(tb))
    ma = align_ids(A, B)
    return ta, tb, ma


_VOC = {}


def key_ids(keys):
    """Match keys -> integer ids from one process-wide vocabulary (so shingle hashes compare across books)."""
    v = _VOC
    return np.fromiter((v.setdefault(k, len(v)) for k in keys), np.int64, len(keys))


def _h32(keys, k):
    with np.errstate(over="ignore"):   # mix before truncating, so every word of the k-gram reaches the kept bits
        return ((_khash(key_ids(keys), k) * np.uint64(0x9E3779B97F4A7C15)) >> np.uint64(32)).astype(np.uint32)


def shingles(keys, k=5):
    """Sorted unique 32-bit hashes of the k-word sequences of a text."""
    return np.unique(_h32(keys, k))


def shingle_containment(keys, sh_b, k=5, n=3000, seed=0):
    """Share of a sample of A's k-word sequences that occur in B."""
    h = _h32(keys, k)
    if not len(h):
        return 0.0
    rng = np.random.default_rng(seed)
    h = h[rng.choice(len(h), min(n, len(h)), replace=False)]
    return float(np.isin(h, sh_b).mean())


# =========================================================================== step 1: match
OCR_MANUAL = OUT / "ocr_candidates.json"   # hand-made list: OCR file -> Gutenberg ids to try (no metadata to match on)


def cmd_match(args):
    """Metadata candidates, then the shingle check: for every period document, the Gutenberg copy
    holding the largest share of its 5-word sequences. Resumable (match_checked.jsonl)."""
    OUT.mkdir(parents=True, exist_ok=True)
    done_f = OUT / "match_checked.jsonl"
    prev = [json.loads(ln) for ln in open(done_f)] if done_f.exists() else []
    if args.title_pass:
        # only documents with no good candidate so far; their lines are appended with pass = "title"
        good = {r["doc"] for r in prev if r["checked"] and r["checked"][0][1] >= 0.5}
        tried = {r["doc"] for r in prev if r.get("pass") == "title"}
        cands = title_candidates(skip_docs=good | tried)
        done = set()
    else:
        cands = metadata_candidates()
        if OCR_MANUAL.exists():
            cands += json.loads(OCR_MANUAL.read_text())
        done = {r["doc"] for r in prev}
    if args.limit:
        cands = cands[:args.limit]
    G = {g["id"]: g for g in gut_catalog()}
    todo = [c for c in cands if c["doc"] not in done]
    print(f"{now()} match: {len(cands)} period documents with candidates, {len(todo)} to check", flush=True)
    # group the work by Gutenberg shard so each shard is read once: first load every needed book's keys
    need = sorted({g for c in todo for g in c["cands"]})
    by_shard = defaultdict(list)
    for gid in need:
        if gid in G:
            by_shard[(G[gid].get("source"), G[gid].get("file") if G[gid].get("source") else None)].append(G[gid])
    sets = {}
    t0 = time.time()
    for n, (key, recs) in enumerate(sorted(by_shard.items(), key=str)):
        for gid, body in load_gut(recs).items():
            kb = match_keys(tokenize(body))
            sets[gid] = (len(kb), shingles(kb))
        if n % 10 == 0:
            print(f"{now()} loaded {len(sets)} Gutenberg books ({n + 1}/{len(by_shard)} shards, {time.time() - t0:.0f} s)", flush=True)
        if len(sets) > 400:   # flush: check the documents whose candidates are all loaded
            _check(todo, sets, done, done_f, final=False)
    _check(todo, sets, done, done_f, final=True)


def _check(todo, sets, done, done_f, final):
    for c in todo:
        if c["doc"] in done:
            continue
        if not final and not all(g in sets for g in c["cands"]):
            continue
        try:
            text, meta = load_period(c)
        except Exception as e:  # noqa: BLE001
            print("period load failed", c["doc"], repr(e)[:200], flush=True)
            done.add(c["doc"])
            continue
        ka = match_keys(tokenize(text))
        res = []
        for g in c["cands"]:
            if g in sets:
                res.append([g, round(shingle_containment(ka, sets[g][1]), 4), sets[g][0]])
        res.sort(key=lambda r: -r[1])
        rec = {k: v for k, v in c.items() if k != "cands"}
        rec.update(n_words=len(ka), checked=res, lang=meta.get("lang"), n_notes=meta.get("n_notes"))
        with open(done_f, "a") as fh:
            fh.write(json.dumps(rec) + "\n")
        done.add(c["doc"])
    if not final:
        # drop sets no longer needed by any unchecked document
        live = {g for c in todo if c["doc"] not in done for g in c["cands"]}
        for g in list(sets):
            if g not in live:
                del sets[g]


# =========================================================================== step 2: align
ALIGN_F = OUT / "align.jsonl"
MIN_CONTAIN = 0.20     # shingle containment needed before a pair is aligned at all
MIN_IN_RUNS = 0.70     # share of the period body's words inside aligned runs needed to call it the same work


def gut_stated_year(body):
    """First imprint-like year in the opening of the Gutenberg body (its title page, when transcribed)."""
    m = re.search(r"\b(1[5-9]\d\d|20[0-2]\d)\b", body[:6000])
    return int(m.group(1)) if m else None


def align_pair(text_a, text_b):
    """Both hyphen conventions. -> ({"h1": summary, "hs": summary}, {"h1": (ma, events), "hs": ...})."""
    summ, arrs = {}, {}
    for lab, hs in (("h1", False), ("hs", True)):
        ta, tb, ma = align_texts(text_a, text_b, hs)
        Wa, Wb = word_initials(text_a, hs), word_initials(text_b, hs)
        st, ev = drift_stats(ma, Wa, Wb)
        if st is None:
            return None, None
        st["n_words_a"], st["n_words_b"] = len(ta), len(tb)
        summ[lab] = st
        arrs[lab] = (ma, ev)
    return summ, arrs


def cmd_align(args):
    """Align every checked pair above the containment floor; write one line per period document to
    align.jsonl and the alignment arrays to cache/align/. Resumable."""
    (CACHE / "align").mkdir(parents=True, exist_ok=True)
    rows = [json.loads(ln) for ln in open(OUT / "match_checked.jsonl")]
    done = set()
    if ALIGN_F.exists():
        done = {(x["doc"], x["gut_id"]) for x in (json.loads(ln) for ln in open(ALIGN_F))}
    G = {g["id"]: g for g in gut_catalog()}
    todo, seen = [], set()
    for r in rows:
        if r["checked"] and r["checked"][0][1] >= MIN_CONTAIN and (r["doc"], r["checked"][0][0]) not in done | seen:
            seen.add((r["doc"], r["checked"][0][0]))
            todo.append(r)
    if args.limit:
        todo = todo[:args.limit]
    by_shard = defaultdict(list)
    for r in todo:
        g = G[r["checked"][0][0]]
        by_shard[(g.get("source"), g.get("file") if g.get("source") else None)].append(r)
    print(f"{now()} align: {len(todo)} pairs in {len(by_shard)} shards", flush=True)
    n = 0
    for key, rs in sorted(by_shard.items(), key=str):
        bodies = load_gut([G[r["checked"][0][0]] for r in rs])
        for r in rs:
            gid = r["checked"][0][0]
            rec = {k: r[k] for k in ("src", "doc", "id", "title", "author", "date", "year", "lang") if k in r}
            rec.update({k: r[k] for k in ("zip", "member", "file", "kind") if k in r})
            rec.update(gut_id=gid, gut_title=G[gid]["title"], gut_source=G[gid].get("source"), gut_file=G[gid].get("file"),
                       gut_raw_id=G[gid].get("raw_id"), containment=r["checked"][0][1])
            t0 = time.time()
            try:
                body = bodies[gid]
                text, _ = load_period(r)
                summ, arrs = align_pair(text, body)
            except Exception as e:  # noqa: BLE001
                rec["error"] = repr(e)[:300]
                summ = None
            if summ:
                rec["gut_stated_year"] = gut_stated_year(body)
                rec["drift"] = summ
                np.savez_compressed(CACHE / "align" / f"{r['doc']}__pg{gid}.npz",
                                    **{f"ma_{k}": v[0].astype(np.int32) for k, v in arrs.items()},
                                    **{f"ev_{k}": v[1] for k, v in arrs.items()})
            rec["secs"] = round(time.time() - t0, 1)
            with open(ALIGN_F, "a") as fh:
                fh.write(json.dumps(rec, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n")
            n += 1
            d = (summ or {}).get("h1", {})
            print(f"{now()} {n}/{len(todo)} {r['src']} {r['doc']} pg{gid} {rec['secs']} s  body {d.get('n_body_words')} "
                  f"in_runs {d.get('share_words_in_runs', 0):.3f} ev/10w {d.get('events_per_10_words', 0):.4f}", flush=True)


# =========================================================================== step 3: pairs
PAIRS_F = OUT / "pairs.json"
N_PER_BIN = 40          # keyed pairs per period bin that go into the power test (all accepted pairs give the drift rate)
N_OCR_WRIGHT = 50       # uncorrected-OCR Wright volumes in the power test (plus every Internet Archive OCR pair)
PAIR_SEED = 20261205


def _work_key(title):
    m = re.search(r",\s+by\s+(.*)$", title or "")
    au = _norm(m.group(1)).split() if m else []
    return " ".join(_title_words((title or "")[:m.start()] if m else title, 4)) + "|" + (au[-1] if au else "")


def wright_classes():
    """Wright American Fiction is OCR; only part of it was proofread. The revision notes in each TEI
    header say which: {doc: [change notes]}. Cached."""
    f = OUT / "wright_revision_notes.json"
    if f.exists():
        return json.loads(f.read_text())
    out = {}
    with zipfile.ZipFile(PERIOD_RAW / "wright" / "wright_tei.zip") as z:
        for nm in z.namelist():
            if nm.endswith(".xml"):
                raw = z.read(nm).decode("utf-8", errors="replace")
                h = raw[:raw.find("</teiHeader>")]
                out[Path(nm).name[:-4]] = sorted({re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", x)).strip()[:80]
                                                  for x in re.findall(r"<change\b[^>]*>(.*?)</change>", h, re.S)})
    _jdump(out, f)
    return out


# The notes are of two kinds. "Finished OCR, rough encoding and error checking" (+ format conversions) alone =
# uncorrected OCR. Any of the words below = the volume was transcribed, proofread or fully encoded.
WRIGHT_EDITED = re.compile(r"transcription|proofread|final editing|TEI conversion|TEI encoding", re.I)


def stratum_of(r, wc=None):
    """keyed = TCP, DocSouth and the Wright volumes whose header records transcription, proofreading or
    final editing; ocr = Internet Archive OCR and the Wright volumes with OCR and rough encoding only."""
    if r["src"] == "ocr":
        return "ocr"
    if r["src"] == "wright":
        notes = " | ".join((wc or wright_classes()).get(r["doc"], []))
        return "keyed" if WRIGHT_EDITED.search(notes) else "ocr"
    return "keyed"


def accepted_pairs():
    """Aligned pairs that are the same work: both hyphen conventions have >= MIN_IN_RUNS of the period
    body inside aligned runs and a body of >= MIN_WORDS words; period edition dated within PERIODS (keyed
    sources) ; one pair per Gutenberg id and per work (the largest aligned body wins)."""
    rows = [json.loads(ln) for ln in open(ALIGN_F)]
    ok, wc = [], wright_classes()
    for r in rows:
        d = r.get("drift")
        if not d:
            continue
        if min(d[k]["share_words_in_runs"] for k in d) < MIN_IN_RUNS or min(d[k]["n_body_words"] for k in d) < MIN_WORDS:
            continue
        if period_bin(r.get("year")) == "other":
            continue
        r["stratum"] = stratum_of(r, wc)
        r["period"] = period_bin(r.get("year"))
        ok.append(r)
    ok.sort(key=lambda r: -r["drift"]["h1"]["n_body_words"])
    seen_g, seen_w, seen_d, out = set(), set(), set(), []
    for r in ok:
        wk = _work_key(r["gut_title"])
        if r["gut_id"] in seen_g or wk in seen_w or r["doc"] in seen_d:
            continue
        seen_g.add(r["gut_id"])
        seen_w.add(wk)
        seen_d.add(r["doc"])
        out.append(r)
    out.sort(key=lambda r: (r["stratum"], r["period"], r["doc"]))
    return out


def cmd_pairs(args):
    """Choose the power-test pairs (seeded, N_PER_BIN keyed pairs per period bin, every OCR pair), cache
    their two texts, and write pairs.json (every accepted pair, with how to load each copy)."""
    acc = accepted_pairs()
    rng = np.random.default_rng(PAIR_SEED)
    chosen = set()
    for lo, hi in PERIODS:
        b = [r["doc"] for r in acc if r["stratum"] == "keyed" and r["period"] == f"{lo}-{hi}"]
        chosen |= set(rng.choice(b, min(N_PER_BIN, len(b)), replace=False).tolist()) if b else set()
    b = [r["doc"] for r in acc if r["stratum"] == "ocr" and r["src"] == "wright"]
    chosen |= set(rng.choice(b, min(N_OCR_WRIGHT, len(b)), replace=False).tolist()) if b else set()
    chosen |= {r["doc"] for r in acc if r["src"] == "ocr"}
    (CACHE / "text").mkdir(parents=True, exist_ok=True)
    G = {g["id"]: g for g in gut_catalog()}
    out = []
    for r in acc:
        d = r["drift"]
        rec = {
            "work": r["gut_title"], "stratum": r["stratum"], "period_bin": r["period"],
            "period": {"source": r["src"], "doc": r["doc"], "title": r.get("title"), "author": r.get("author"),
                       "imprint": r.get("date"), "year": r.get("year"),
                       "load": ({"fn": "beale.edition_drift.load_period", "kind": "tei", "zip": r["zip"], "member": r["member"]}
                                if r["src"] != "ocr" else
                                {"fn": "beale.edition_drift.load_period", "kind": r.get("kind", "ia_txt"), "file": r["file"]})},
            "gutenberg": {"id": r["gut_id"], "title": r["gut_title"], "source": r["gut_source"] or "mirror",
                          "file": r["gut_file"], "raw_id": r.get("gut_raw_id"), "stated_year_in_opening": r.get("gut_stated_year"),
                          "load": {"fn": "beale.edition_drift.load_gut", "catalog_record": G[r["gut_id"]]}},
            "alignment": {"method": "unique k-gram anchors (6,3,1) + difflib in gaps; runs >= 3 words",
                          "arrays": f"data/derived/edition_drift/cache/align/{r['doc']}__pg{r['gut_id']}.npz",
                          "containment_5gram": r["containment"],
                          **{k: {x: d[k][x] for x in ("body_a", "body_b", "n_body_words", "share_words_in_runs", "n_events",
                                                      "events_per_10_words", "size_mix", "first_letter_differs",
                                                      "first_letter_differs_same_offset_gaps", "windows", "n_words_a", "n_words_b")}
                             for k in d}},
            "events_per_10_words": {"hyphen_one_word": d["h1"]["events_per_10_words"], "hyphen_two_words": d["hs"]["events_per_10_words"]},
            "in_power_test": r["doc"] in chosen,
        }
        if rec["in_power_test"]:
            fa, fb = CACHE / "text" / f"{r['doc']}.txt", CACHE / "text" / f"pg{r['gut_id']}.txt"
            if not fa.exists():
                fa.write_text(load_period(r)[0], encoding="utf-8")
            if not fb.exists():
                fb.write_text(load_gut([G[r["gut_id"]]])[r["gut_id"]], encoding="utf-8")
            rec["cached_text"] = {"period": str(fa.relative_to(ROOT)), "gutenberg": str(fb.relative_to(ROOT))}
        out.append(rec)
    _jdump({"written": now(), "tokenizer": "m6_keysearch.tokenize v3; period text = period_corpora.prepare(...)[0]; "
            "Gutenberg text = ngram.strip_gutenberg(copy the scan used)",
            "n_pairs": len(out), "n_in_power_test": sum(p["in_power_test"] for p in out), "pairs": out}, PAIRS_F, indent=1)
    c = Counter((p["stratum"], p["period_bin"], p["in_power_test"]) for p in out)
    print(json.dumps({str(k): v for k, v in sorted(c.items())}, indent=1))


def load_pairs(power_only=True):
    d = json.loads(PAIRS_F.read_text())["pairs"]
    return [p for p in d if p["in_power_test"]] if power_only else d


class PairData:
    """The two cached texts of a power-test pair, under both hyphen conventions, with the alignment."""

    def __init__(self, p, index):
        self.p, self.index = p, index
        self.ta = (ROOT / p["cached_text"]["period"]).read_text(encoding="utf-8")
        self.tb = (ROOT / p["cached_text"]["gutenberg"]).read_text(encoding="utf-8")
        z = np.load(ROOT / p["alignment"]["arrays"])
        self.Wa, self.Wb, self.ma, self.ev, self.body = {}, {}, {}, {}, {}
        for lab, hs in (("h1", False), ("hs", True)):
            self.Wa[lab], self.Wb[lab] = word_initials(self.ta, hs), word_initials(self.tb, hs)
            self.ma[lab], self.ev[lab] = z[f"ma_{lab}"].astype(np.int64), z[f"ev_{lab}"]
            self.body[lab] = tuple(p["alignment"][lab]["body_a"])
            assert len(self.ma[lab]) == len(self.Wa[lab]), "cached text and alignment disagree"
        from beale.drift_refine import hyphen_map
        self.hm = hyphen_map(self.tb)            # Gutenberg copy: index under h1 -> index under hs

    def convert(self, j, frm, to):
        if frm == to:
            return int(j)
        if frm == "h1":
            return int(self.hm[j])
        return int(np.searchsorted(self.hm, j, side="right") - 1)


# =========================================================================== step 4: events for the by-eye read
CAUSES = ("compound spelling", "hyphenation", "substantive wording", "notes/headers/apparatus", "transcription artifact")
EV_SAMPLE_F = OUT / "events_sample.json"
EV_LABEL_F = OUT / "events_labelled.json"
EV_PER_BIN = 60
EV_SEED = 7


def _guess(ga, gb, size):
    ja = "".join(match_keys(ga))
    jb = "".join(match_keys(gb))
    if ja == jb and ja:
        return "hyphenation" if any("-" in t for t in ga + gb) else "compound spelling"
    if abs(size) >= 6:
        return "notes/headers/apparatus"
    return "substantive wording"


def cmd_events(args):
    """A random sample of offset-change events (hyphen = one word convention) from the power-test pairs,
    EV_PER_BIN per period bin and per OCR stratum, with the words around them in both copies, for
    reading by eye. `guess` is a mechanical first label; the by-eye label goes into events_labelled.json."""
    pairs = load_pairs()
    rng = np.random.default_rng(EV_SEED)
    groups = defaultdict(list)
    for idx, p in enumerate(pairs):
        groups["ocr" if p["stratum"] == "ocr" else p["period_bin"]].append(idx)
    out = []
    for g, idxs in sorted(groups.items()):
        evs = []
        data = {}
        for idx in idxs:
            z = np.load(ROOT / pairs[idx]["alignment"]["arrays"])
            for e in z["ev_h1"]:
                evs.append((idx, e))
        take = rng.choice(len(evs), min(EV_PER_BIN, len(evs)), replace=False)
        for t in sorted(take.tolist()):
            idx, e = evs[t]
            if idx not in data:
                P = pairs[idx]
                data[idx] = (tokenize((ROOT / P["cached_text"]["period"]).read_text(encoding="utf-8")),
                             tokenize((ROOT / P["cached_text"]["gutenberg"]).read_text(encoding="utf-8")))
            ta, tb = data[idx]
            ie, je, inx, jnx, size = (int(x) for x in e)
            ga, gb = ta[ie + 1:inx], tb[je + 1:jnx]
            out.append({"n": len(out), "group": g, "doc": pairs[idx]["period"]["doc"], "pg": pairs[idx]["gutenberg"]["id"],
                        "year": pairs[idx]["period"]["year"], "size": size, "i": ie, "j": je,
                        "period": " ".join(ta[max(0, ie - 5):ie + 1]) + " [" + " ".join(ga[:40]) + ("…" if len(ga) > 40 else "") + "] " + " ".join(ta[inx:inx + 5]),
                        "gutenberg": " ".join(tb[max(0, je - 5):je + 1]) + " [" + " ".join(gb[:40]) + ("…" if len(gb) > 40 else "") + "] " + " ".join(tb[jnx:jnx + 5]),
                        "guess": _guess(ga, gb, size)})
    _jdump({"written": now(), "seed": EV_SEED, "per_group": EV_PER_BIN, "causes": CAUSES, "events": out}, EV_SAMPLE_F, indent=1)
    print(len(out), Counter(e["group"] for e in out))


# =========================================================================== step 5: frozen design
DESIGN_F = OUT / "design_frozen.json"
THR_GAIN = {"B3": 3.71, "B1_part2": 3.59}            # results/scan_triage.md section 3: thresholds used on the real ciphers
THR_GAIN_PUBLISHED = {"B3": 3.587, "B1_part2": 3.456}  # drift_refine calibration (K = 180k): what the published 0.70 / 0.37 used
Z_HIT = 7.0
WINDOW = 12
TOP = 3
UNITS_PER_PAIR = 4          # units 0-3 of every pair: the pooled tables
EXTRA_BIN, EXTRA_UNITS = "1800-1849", 12   # few pairs in this bin: units 4-11 as well, used only in its own by-period row
POWER_SEED = 2026120501
TARGETS = ("B3", "B1_part2")
CELLS = [(copy, pt, slip) for copy in ("same", "period") for pt in ("prose", "names") for slip in ("0", "doi")]


def design():
    from beale.drift_refine import DEFAULTS, DOI_SLIP_RATE, SLIP_MIX
    pairs = load_pairs()
    return {
        "frozen_at": now(),
        "question": "power of the key scan + slip refinement when the key was numbered on a period edition and a Gutenberg copy is scanned",
        "pairs": [{"index": i, "doc": p["period"]["doc"], "pg": p["gutenberg"]["id"], "stratum": p["stratum"],
                   "period_bin": p["period_bin"]} for i, p in enumerate(pairs)],
        "pair_selection": {"rule": f"accepted pairs (>= {MIN_IN_RUNS} of the period body in aligned runs under both hyphen conventions, "
                                   f"body >= {MIN_WORDS} words, one per Gutenberg id and per work); up to {N_PER_BIN} keyed pairs per period bin "
                                   f"and up to {N_OCR_WRIGHT} uncorrected-OCR Wright volumes drawn at random, every Internet Archive OCR pair",
                           "seed": PAIR_SEED, "bins": PERIODS,
                           "strata": "keyed = Evans-TCP, ECCO-TCP, DocSouth, Wright volumes whose header records transcription / proofreading / "
                                     "TEI encoding; ocr = Wright volumes with OCR and rough encoding only, Internet Archive OCR"},
        "alignment": {"keys": "lower case, accents folded, apostrophes and hyphens dropped",
                      "anchors": "k-grams unique in both copies (k = 6, then 3, then 1 inside gaps), longest increasing chain",
                      "gaps": f"difflib.SequenceMatcher(autojunk=False) when len_a*len_b <= {DIFF_LIMIT}",
                      "run": f">= {MIN_RUN} consecutive matched words; body = first to last run of >= {BODY_RUN}",
                      "event": "change of offset (j - i) between consecutive runs"},
        "targets": {"B3": "618 numbers, weights = B3's number distribution (bins of 25), max 975",
                    "B1_part2": "314 numbers, weights = B1[206:]'s number distribution, max 2906"},
        "cells": {"copy": {"same": "key numbered on the Gutenberg copy that is scanned, starting at the aligned position of the same word",
                           "period": "key numbered on the period edition; the Gutenberg copy is scanned"},
                  "plaintext": {"prose": "letters from another pair's Gutenberg body at a random offset (as drift_refine.cal_synth)",
                                "names": "b3_fabrication_model.names_list(rng, n): one call per trial, style drawn by the function (0-4)"},
                  "slips": {"0": 0.0, "doi": DOI_SLIP_RATE, "mix": SLIP_MIX, "fn": "drift_refine.slipped_numbering"}},
        "trial_unit": {"units_per_pair": UNITS_PER_PAIR,
                       "extra_units": f"pairs in the {EXTRA_BIN} bin also run units {UNITS_PER_PAIR}-{EXTRA_UNITS - 1}; these enter only that bin's by-period row",
                       "common_random_numbers": "within a unit the 8 cells share the key start (a random aligned word of the period body "
                                                "with room for the key span), the two plaintexts and the slip pattern",
                       "encoder_hyphen_convention": "hyphenated word = 1 word when (pair index + unit) is even, 2 words when odd; "
                                                    "the alignment of that convention gives the true start",
                       "seed": POWER_SEED, "rng": "np.random.default_rng([seed, pair index, target index, unit])"},
        "detection_rule": {
            "either_hyphen_convention": True,
            "scan": f"slide_scores z >= {Z_HIT} at the best raw start within +-{WINDOW} of the true start",
            "refine": f"that start is among the book's top {TOP} raw starts AND refinement gain >= threshold",
            "gain_thresholds": THR_GAIN, "source": "results/scan_triage.md section 3 (every book's top 3, pooled K)",
            "refine_params": DEFAULTS,
            "also_reported": {"published_thresholds": THR_GAIN_PUBLISHED,
                              "note": "the 0.70 / 0.37 in results/drift_refine.md used these (K = 180k) and one hyphen convention",
                              "loose_start": "secondary, descriptive: the same rule's scan part with the book's best start allowed "
                                             "anywhere within +-100 of the true start (edition drift near the key's first words can "
                                             "move the best start by more than 12)"}},
        "n_pairs": dict(Counter(f"{p['stratum']}_{p['period_bin']}" for p in pairs)),
        "trials_per_cell": {"keyed": UNITS_PER_PAIR * sum(1 for p in pairs if p["stratum"] == "keyed"),
                            "ocr": UNITS_PER_PAIR * sum(1 for p in pairs if p["stratum"] == "ocr")},
        "primary_table": "keyed pairs pooled; OCR pairs reported separately; by-period-bin tables are secondary",
        "interval": "exact (Clopper-Pearson) binomial 95%",
        "false_key_side": "not re-estimated: the thresholds are the frozen ones above",
        "real_ciphers": "never scored; only their number distributions are used as weights (drift_refine.number_weights)",
    }


def cmd_freeze(args):
    if DESIGN_F.exists() and not args.force:
        sys.exit(f"{DESIGN_F} exists (frozen at {json.loads(DESIGN_F.read_text())['frozen_at']}); not overwritten")
    if (OUT / "power").exists() and any((OUT / "power").glob("trials_*.jsonl")):
        sys.exit("power trials already exist: the design cannot be re-frozen")
    _jdump(design(), DESIGN_F, indent=1)
    print("frozen", DESIGN_F)


# =========================================================================== step 6: power trials
def _targets():
    from beale.drift_refine import targets
    T = targets()
    return {t: T[t] for t in TARGETS}


def run_unit(P, tname, c_target, unit, letters_of, n_pairs, seed=POWER_SEED):
    """One trial unit: 8 cells sharing key start, plaintexts and slip pattern. -> record."""
    from beale.b3_fabrication_model import names_list
    from beale.drift_refine import (DEFAULTS, DOI_SLIP_RATE, Cipher, encode, number_weights, refine_batch,
                                    slipped_numbering, text_stats)
    ti = TARGETS.index(tname)
    rng = np.random.default_rng([seed, P.index, ti, unit])
    lab = "hs" if (P.index + unit) % 2 else "h1"
    n, nmax = len(c_target), int(c_target.max())
    wts = number_weights(c_target, nmax)
    num = {"0": slipped_numbering(nmax, 0.0, rng), "doi": slipped_numbering(nmax, DOI_SLIP_RATE, rng)}
    span = max(int(v[1].max()) for v in num.values()) + 1
    ma, (b0, b1) = P.ma[lab], P.body[lab]
    Wa, Wb = P.Wa[lab], P.Wb[lab]
    cand = np.arange(b0, max(b0, b1 - span - 100))
    cand = cand[(ma[cand] >= 0) & (ma[cand] + span + 100 < len(Wb))]
    if not len(cand):
        return {"pair": P.index, "target": tname, "unit": unit, "skipped": "no room for the key span"}
    p0 = int(rng.choice(cand))
    j0 = int(ma[p0])
    q = int(rng.integers(0, n_pairs - 1))
    q += q >= P.index
    L = letters_of(q)
    a = int(rng.integers(0, len(L) - n))
    plain = {"prose": L[a:a + n], "names": names_list(rng, n).astype(np.int64)}
    ev = P.ev[lab]
    in_span = ev[(ev[:, 0] >= p0) & (ev[:, 0] < p0 + nmax)] if len(ev) else ev
    rec = {"pair": P.index, "doc": P.p["period"]["doc"], "pg": P.p["gutenberg"]["id"], "stratum": P.p["stratum"],
           "period_bin": P.p["period_bin"], "target": tname, "unit": unit, "enc_conv": lab, "p0": p0, "j0": j0,
           "plain_from_pair": q, "beale_slips": len(num["doi"][2]),
           "drift_events_in_span": int(len(in_span)),
           "drift_events_in_first_824": int(((ev[:, 0] >= p0) & (ev[:, 0] < p0 + 824)).sum()) if len(ev) else 0,
           "drift_max_abs_size_in_span": int(np.abs(in_span[:, 4]).max()) if len(in_span) else 0,
           "cells": {}}
    w = DEFAULTS["window"]
    for ci, (copy, pt, slip) in enumerate(CELLS):
        crng = np.random.default_rng([seed, P.index, ti, unit, ci + 1])
        nums, words, _ = num[slip]
        key = Wb[j0:] if copy == "same" else Wa[p0:]
        cs = encode(plain[pt], key, nums, words, wts, crng)
        cp = Cipher(cs)
        res = {}
        for slab in (lab, "hs" if lab == "h1" else "h1"):
            W = P.Wb[slab]
            if slab != lab and len(P.Wb["h1"]) == len(P.Wb["hs"]):
                res[slab] = dict(res[lab])        # the book has no hyphenated words: the two scans are one
                continue
            true = P.convert(j0, lab, slab)
            sc, mu, sd = text_stats(W, cs)
            lo, hi = max(0, true - w), min(len(sc) - 1, true + w)
            if lo > hi:
                res[slab] = {"z": None, "rank": None, "gain": None}
                continue
            s0 = lo + int(np.argmax(sc[lo:hi + 1]))
            rank = int((sc > sc[s0]).sum()) + 1
            out, _ = refine_batch(W, cp, [s0], pen=DEFAULTS["pen"])
            o = out[0]
            zf = lambda v: (v / cp.nq - mu) / (sd + 1e-12)  # noqa: E731
            zr, zc, z0 = zf(o[0] - DEFAULTS["pen"] * o[1]), zf(o[5]), zf(o[3])
            idx = true + cs - 1
            okm = idx < len(W)
            gb = int(np.argmax(sc))
            res[slab] = {"z": round(float(z0), 3), "rank": rank, "gain": round(float(zr - zc), 3), "z_ref": round(float(zr), 3),
                         "off": s0 - true, "acc": round(float((W[idx[okm]] == plain[pt][okm]).sum() / n), 3),
                         "slips_found": int(o[1]),
                         "gz": round(float((sc[gb] - mu) / (sd + 1e-12)), 3), "goff": gb - true}  # the book's best start, wherever it is
        rec["cells"]["/".join((copy, pt, slip))] = res
    return rec


def detected(cell, tname, thr=None, convs=("h1", "hs")):
    thr = (thr or THR_GAIN)[tname]
    for k in convs:
        r = cell.get(k)
        if not r or r["z"] is None:
            continue
        if r["z"] >= Z_HIT or (r["rank"] <= TOP and r["gain"] >= thr):
            return True
    return False


def cmd_power(args):
    """Run the frozen trial units for the pairs with index % n == i. Resumable: one JSON line per unit."""
    if not DESIGN_F.exists():
        sys.exit("freeze the design first")
    des = json.loads(DESIGN_F.read_text())
    pairs = load_pairs()
    assert [p["period"]["doc"] for p in pairs] == [x["doc"] for x in des["pairs"]], "pairs.json differs from the frozen design"
    i, n = (int(x) for x in (args.part or "0/1").split("/"))
    (OUT / "power").mkdir(exist_ok=True)
    f = OUT / "power" / f"trials_part{i}of{n}.jsonl"
    done = set()
    if f.exists():
        for ln in open(f):
            try:
                r = json.loads(ln)
                done.add((r["pair"], r["target"], r["unit"]))
            except ValueError:
                pass
    T = _targets()
    from beale.ngram import to_idx
    lcache = {}

    def letters_of(q):
        if q not in lcache:
            if len(lcache) > 40:
                lcache.clear()
            lcache[q] = to_idx((ROOT / pairs[q]["cached_text"]["gutenberg"]).read_text(encoding="utf-8"))
        return lcache[q]

    t0 = time.time()
    for idx, p in enumerate(pairs):
        units = range(args.units or (EXTRA_UNITS if p["period_bin"] == EXTRA_BIN and p["stratum"] == "keyed" else UNITS_PER_PAIR))
        if idx % n != i or all((idx, t, u) in done for t in TARGETS for u in units):
            continue
        if args.limit and idx >= args.limit:
            break
        P = PairData(p, idx)
        for t in TARGETS:
            for u in units:
                if (idx, t, u) in done:
                    continue
                if (OUT / "STOP").exists():
                    print("STOP file: stopping", flush=True)
                    return
                t1 = time.time()
                rec = run_unit(P, t, T[t], u, letters_of, len(pairs), seed=des["trial_unit"]["seed"])
                rec["secs"] = round(time.time() - t1, 1)
                with open(f, "a") as fh:
                    fh.write(json.dumps(rec) + "\n")
                det = {k: int(detected(v, t)) for k, v in rec.get("cells", {}).items()}
                print(f"{now()} pair {idx} {p['period']['doc']} {t} u{u} {rec['secs']} s ev {rec.get('drift_events_in_span')} {det}", flush=True)
    print(f"{now()} part {i}/{n} done in {time.time() - t0:.0f} s", flush=True)


# =========================================================================== step 7: report
def binom_ci(k, n, conf=0.95):
    """Exact (Clopper-Pearson) interval for a binomial proportion."""
    if n == 0:
        return [None, None]

    def cdf(x, p):          # P(X <= x)
        if x < 0:
            return 0.0
        if p <= 0:
            return 1.0
        if p >= 1:
            return 1.0 if x >= n else 0.0
        return min(1.0, sum(math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
                                     + i * math.log(p) + (n - i) * math.log1p(-p)) for i in range(0, x + 1)))

    al = (1 - conf) / 2
    lo, hi = 0.0, 1.0
    if k > 0:
        a, b = 0.0, k / n
        for _ in range(60):
            m = (a + b) / 2
            if 1 - cdf(k - 1, m) < al:
                a = m
            else:
                b = m
        lo = (a + b) / 2
    if k < n:
        a, b = k / n, 1.0
        for _ in range(60):
            m = (a + b) / 2
            if cdf(k, m) < al:
                b = m
            else:
                a = m
        hi = (a + b) / 2
    return [round(lo, 3), round(hi, 3)]


def _prop(k, n):
    return {"k": int(k), "n": int(n), "p": round(k / n, 3) if n else None, "ci95": binom_ci(int(k), int(n))}


def _pool_drift(pairs, conv):
    if not pairs:
        return None
    A = [p["alignment"][conv] for p in pairs]
    words = sum(a["n_body_words"] for a in A)
    ev = sum(a["n_events"] for a in A)
    mix = Counter()
    for a in A:
        mix.update(a["size_mix"])
    rates = np.array([a["events_per_10_words"] for a in A])
    small = mix["+1"] + mix["-1"] + mix["+-2"]
    out = {"n_pairs": len(A), "body_words": int(words), "events": int(ev),
           "events_per_10_words_pooled": round(ev / (words / 10), 4),
           "events_per_10_words_median": round(float(np.median(rates)), 4),
           "events_per_10_words_iqr": [round(float(np.quantile(rates, .25)), 4), round(float(np.quantile(rates, .75)), 4)],
           "events_per_10_words_min_max": [round(float(rates.min()), 4), round(float(rates.max()), 4)],
           "small_events_per_10_words_pooled": round(small / (words / 10), 4),
           "size_mix_share": {k: round(v / max(1, ev), 3) for k, v in mix.items()},
           "first_letter_differs_pooled": round(sum(a["first_letter_differs"] * a["n_body_words"] for a in A) / words, 4),
           "first_letter_differs_respelt_or_substituted": round(
               sum(a["first_letter_differs_same_offset_gaps"] * a["n_body_words"] for a in A) / words, 4),
           "share_words_in_runs_pooled": round(sum(a["share_words_in_runs"] * a["n_body_words"] for a in A) / words, 4),
           "windows": {}}
    for w in ("1000", "3000"):
        c = Counter()
        for a in A:
            for k in ("n", "0", "1", "2", "3+"):
                c[k] += a["windows"].get(w, {}).get(k, 0)
        out["windows"][w] = {"n_windows": c["n"], **{k: round(c[k] / max(1, c["n"]), 3) for k in ("0", "1", "2", "3+")}}
    return out


def drift_tables():
    allp = load_pairs(power_only=False)
    out = {}
    for conv in ("h1", "hs"):
        t = {"keyed_all": _pool_drift([p for p in allp if p["stratum"] == "keyed"], conv),
             "ocr_all": _pool_drift([p for p in allp if p["stratum"] == "ocr"], conv)}
        for lo, hi in PERIODS:
            b = f"{lo}-{hi}"
            t[f"keyed_{b}"] = _pool_drift([p for p in allp if p["stratum"] == "keyed" and p["period_bin"] == b], conv)
        for src in KEYED:
            t[f"source_{src}"] = _pool_drift([p for p in allp if p["period"]["source"] == src], conv)
        t["power_test_pairs_keyed"] = _pool_drift([p for p in allp if p["in_power_test"] and p["stratum"] == "keyed"], conv)
        t["power_test_pairs_ocr"] = _pool_drift([p for p in allp if p["in_power_test"] and p["stratum"] == "ocr"], conv)
        # descriptive: does the Gutenberg copy's own opening carry the period edition's imprint year?
        K = [p for p in allp if p["stratum"] == "keyed"]
        dy = lambda p: (p["gutenberg"]["stated_year_in_opening"] - p["period"]["year"]  # noqa: E731
                        if p["gutenberg"]["stated_year_in_opening"] and p["period"]["year"] else None)
        t["keyed_gutenberg_states_same_year"] = _pool_drift([p for p in K if dy(p) is not None and abs(dy(p)) <= 1], conv)
        t["keyed_gutenberg_states_later_year"] = _pool_drift([p for p in K if dy(p) is not None and dy(p) > 1], conv)
        t["keyed_gutenberg_states_earlier_year"] = _pool_drift([p for p in K if dy(p) is not None and dy(p) < -1], conv)
        t["keyed_gutenberg_states_no_year"] = _pool_drift([p for p in K if dy(p) is None], conv)
        for lo, hi in PERIODS:
            b = f"{lo}-{hi}"
            r = np.array([p["alignment"][conv]["events_per_10_words"] for p in K if p["period_bin"] == b])
            if t.get(f"keyed_{b}") is not None and len(r):
                t[f"keyed_{b}"]["share_of_pairs_above_beale_0.062"] = round(float((r > 5 / 81).mean()), 3)
                t[f"keyed_{b}"]["share_of_pairs_below_0.01"] = round(float((r < 0.01).mean()), 3)
        out[conv] = t
    return out


def read_trials():
    rows = {}
    for f in sorted((OUT / "power").glob("trials_*.jsonl")):
        for ln in open(f):
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if "cells" in r:
                rows[(r["pair"], r["target"], r["unit"])] = r
    return list(rows.values())


def power_tables(rows):
    out = {}
    for t in TARGETS:
        R = [r for r in rows if r["target"] == t]
        tt = {}
        base = [r for r in R if r["unit"] < UNITS_PER_PAIR]
        groups = {"keyed": [r for r in base if r["stratum"] == "keyed"], "ocr": [r for r in base if r["stratum"] == "ocr"]}
        for lo, hi in PERIODS:
            groups[f"keyed_{lo}-{hi}"] = [r for r in R if r["stratum"] == "keyed" and r["period_bin"] == f"{lo}-{hi}"]
        for g, rs in groups.items():
            cells = {}
            for copy, pt, slip in CELLS:
                ck = "/".join((copy, pt, slip))
                cs = [r["cells"][ck] for r in rs]
                e = {"detected": _prop(sum(detected(c, t) for c in cs), len(cs)),
                     "scan_z7_best_start_within_100": _prop(sum(any(c[k].get("gz") is not None and c[k]["gz"] >= Z_HIT
                                                                    and abs(c[k]["goff"]) <= 100 for k in c) for c in cs), len(cs)),
                     "scan_alone_z7": _prop(sum(any((c[k]["z"] or -9) >= Z_HIT for k in c) for c in cs), len(cs)),
                     "detected_published_thresholds": _prop(sum(detected(c, t, THR_GAIN_PUBLISHED) for c in cs), len(cs)),
                     "detected_encoder_convention_only_published_thresholds": _prop(
                         sum(detected(c, t, THR_GAIN_PUBLISHED, convs=(r["enc_conv"],)) for c, r in zip(cs, rs)), len(cs)),
                     "detected_encoder_convention_only": _prop(
                         sum(detected(c, t, convs=(r["enc_conv"],)) for c, r in zip(cs, rs)), len(cs)),
                     "letters_right_at_true_start_median": round(float(np.median(
                         [c[r["enc_conv"]]["acc"] for c, r in zip(cs, rs) if c[r["enc_conv"]].get("acc") is not None] or [np.nan])), 3),
                     "z_median": round(float(np.median(
                         [c[r["enc_conv"]]["z"] for c, r in zip(cs, rs) if c[r["enc_conv"]].get("z") is not None] or [np.nan])), 2)}
                cells[ck] = e
            # paired contrasts: same copy vs period edition, within unit
            contrasts = {}
            for pt in ("prose", "names"):
                for slip in ("0", "doi"):
                    a = np.array([detected(r["cells"][f"same/{pt}/{slip}"], t) for r in rs], bool)
                    b = np.array([detected(r["cells"][f"period/{pt}/{slip}"], t) for r in rs], bool)
                    contrasts[f"{pt}/{slip}"] = {"n": len(rs), "same_only": int((a & ~b).sum()), "period_only": int((~a & b).sum()),
                                                 "both": int((a & b).sum()), "neither": int((~a & ~b).sum()),
                                                 "difference": round(float(a.mean() - b.mean()), 3) if len(rs) else None}
            tt[g] = {"n_units": len(rs), "cells": cells, "paired_same_vs_period": contrasts}
        # descriptive: period-edition arm by number of drift events inside the key span
        K = groups["keyed"]
        by = {}
        key = "drift_events_in_span" if t == "B3" else "drift_events_in_first_824"
        for lab, lo, hi in (("0", 0, 0), ("1-2", 1, 2), ("3-5", 3, 5), ("6-10", 6, 10), ("11+", 11, 10 ** 9)):
            rs = [r for r in K if lo <= r[key] <= hi]
            by[lab] = {ck: _prop(sum(detected(r["cells"][ck], t) for r in rs), len(rs))
                       for ck in ("period/prose/0", "period/names/0", "period/prose/doi", "period/names/doi")}
        tt["descriptive_period_arm_by_drift_events"] = {"counted_over": "key span (975 words)" if t == "B3" else "first 824 words (90% of the numbers)",
                                                         "bins": by}
        out[t] = tt
    return out


def cause_table():
    if not EV_LABEL_F.exists():
        return None
    ev = json.loads(EV_LABEL_F.read_text())["events"]
    out = {}
    for g in sorted({e["group"] for e in ev}) + ["keyed_all"]:
        es = [e for e in ev if (e["group"] == g or (g == "keyed_all" and e["group"] != "ocr"))]
        c = Counter(e["cause"] for e in es)
        out[g] = {"n": len(es), **{k: c.get(k, 0) for k in CAUSES}}
    return out


def cmd_report(args):
    res = {"written": now(), "drift": drift_tables(), "causes_by_eye": cause_table()}
    if DESIGN_F.exists():
        res["design_frozen_at"] = json.loads(DESIGN_F.read_text())["frozen_at"]
    rows = read_trials() if (OUT / "power").exists() else []
    if rows:
        res["power"] = power_tables(rows)
        res["power_thresholds"] = {"z_hit": Z_HIT, "gain": THR_GAIN, "gain_published": THR_GAIN_PUBLISHED}
    res["pairs"] = [{"doc": p["period"]["doc"], "source": p["period"]["source"], "year": p["period"]["year"], "pg": p["gutenberg"]["id"],
                     "work": p["work"], "gutenberg_stated_year": p["gutenberg"]["stated_year_in_opening"],
                     "stratum": p["stratum"], "period_bin": p["period_bin"], "in_power_test": p["in_power_test"],
                     "body_words": p["alignment"]["h1"]["n_body_words"],
                     "events_per_10_words_h1": round(p["alignment"]["h1"]["events_per_10_words"], 4),
                     "events_per_10_words_hs": round(p["alignment"]["hs"]["events_per_10_words"], 4),
                     "first_letter_differs_h1": round(p["alignment"]["h1"]["first_letter_differs"], 4),
                     "share_in_runs_h1": round(p["alignment"]["h1"]["share_words_in_runs"], 4)} for p in load_pairs(False)]
    _jdump(res, RES_JSON, indent=1)
    # console tables
    for conv in ("h1", "hs"):
        print(f"\n== drift, hyphenated word = {'1 word' if conv == 'h1' else '2 words'}")
        for k, v in res["drift"][conv].items():
            if v:
                print(f"{k:26} pairs {v['n_pairs']:4} words {v['body_words']:10} ev/10w pooled {v['events_per_10_words_pooled']:.4f} "
                      f"median {v['events_per_10_words_median']:.4f} iqr {v['events_per_10_words_iqr']} small {v['small_events_per_10_words_pooled']:.4f} "
                      f"1st-letter {v['first_letter_differs_pooled']:.4f} w1000 {v['windows']['1000']} w3000 {v['windows']['3000']} mix {v['size_mix_share']}")
    if rows:
        for t in TARGETS:
            for g, tt in res["power"][t].items():
                if g.startswith("descr"):
                    print(t, g, json.dumps(tt))
                    continue
                print(f"\n== power {t} {g} ({tt['n_units']} units)")
                for ck, e in tt["cells"].items():
                    d = e["detected"]
                    print(f"  {ck:20} {d['k']:4}/{d['n']:4} = {d['p']} {d['ci95']}  scan-alone {e['scan_alone_z7']['p']}  "
                          f"published-thr {e['detected_published_thresholds']['p']}  enc-conv-only/pub {e['detected_encoder_convention_only_published_thresholds']['p']} "
                          f"acc {e['letters_right_at_true_start_median']} z {e['z_median']}")
                print("  paired:", json.dumps(tt["paired_same_vs_period"]))
    if res["causes_by_eye"]:
        print(json.dumps(res["causes_by_eye"], indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for nm in ("match", "align", "pairs", "events", "freeze", "power", "report"):
        a = sub.add_parser(nm)
        a.add_argument("--limit", type=int)
        if nm == "freeze":
            a.add_argument("--force", action="store_true")
        if nm == "match":
            a.add_argument("--title-pass", action="store_true")
        if nm == "power":
            a.add_argument("--part")
            a.add_argument("--units", type=int)
    args = ap.parse_args(argv)
    {"match": cmd_match, "align": cmd_align, "pairs": cmd_pairs, "events": cmd_events, "freeze": cmd_freeze,
     "power": cmd_power, "report": cmd_report}[args.cmd](args)


if __name__ == "__main__":
    main()
