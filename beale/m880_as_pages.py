"""M8.80 (ledger H298): American Stories read page by page, text boxes joined in column order.

M8.34 (results/american_stories.md, beale/m834_american_stories.py) scanned the release's articles,
which are single text boxes of at most 1,694 words: 1.24% of tier A's start words could hold B3, and
none could hold B1 or B1 part 2 (largest number 2,906). This workstream joins every page's boxes into
one stream in printed reading order and scans the streams with M8.34's matcher.

Commands (each reads the downloaded archives or text derived from them, so run with -I):

  ingest     Stream each tier A archive once; per page scan keep the boxes (id, class, x0, y0, x1,
             y1, legibility, text) and the release's article grouping -> boxes_<year>.jsonl.gz.
  validate   Reading-order rule against Chronicling America's ALTO order (M8.8's ALTO files of the 13
             shared Virginia titles), development half and held-out half of the issues; baselines:
             the release's article order (M8.34's unit order) and plain row-major order.
  streams    The frozen rule -> page streams (word initials and capitals) -> pages_<year>.npz/.json.
  inventory  Words, eligible pages and windows per title-year and target; groups; K.
  measure    OCR error per year and title-year from reprints of M8.8's reference texts in the page
             streams (M8.34's aligner, unchanged), so reading-order slips count as errors.
  null       Synthetic target-shaped ciphers over a random share of each group's pages.
  natural    Natural controls: a target-shaped cipher numbered on the clean text of a reprint that a
             page prints, scanned against that page's stream.
  controls   Synthetic controls per title-year at its measured rate.
  freeze     Thresholds and control power -> data/derived/as_pages/frozen.json (commit before scan).
  scan       The real ciphers (refuses to run unless frozen.json is committed and unchanged).
  recheck, a2, summary.

    .venv/bin/python -I beale/m880_as_pages.py ingest
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m880_as_pages.py null --part 1/2
"""
import argparse
import gzip
import hashlib
import json
import re
import subprocess
import sys
import tarfile
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from beale import m834_american_stories as M34  # noqa: E402

DER = ROOT / "data/derived/as_pages"
RES_MD = ROOT / "results/as_pages.md"
RES_JSON = ROOT / "results/as_pages.json"
ALTO_DIR = ROOT / "data/raw/newspapers/alto"
YEARS = list(range(1815, 1826))       # tier A only (pre-registered scope; tier B is ~20 times larger)
SEED = 880
ALPHA = 0.01
STRIDE = 60
G_MIN = 500
TARGET_NAMES = ("B3", "B1_part2", "B1_part2_207", "B1")
SPLIT_HYPHENS = True
_HYPH = M34._HYPH
TEXT_CLASSES = ("article", "headline", "author")


def log(*a):
    msg = time.strftime("%Y-%m-%d %H:%M:%S ") + " ".join(str(x) for x in a)
    print(msg, flush=True)
    DER.mkdir(parents=True, exist_ok=True)
    with (DER / "run.log").open("a") as f:
        f.write(msg + "\n")


def stop_requested():
    return (DER / "STOP").exists()


def jdump(obj, p, **kw):
    tmp = Path(str(p) + ".tmp")
    tmp.write_text(json.dumps(obj, default=float, **kw))
    tmp.rename(p)


# ------------------------------------------------------------------------------------- ingest
def _int(x):
    try:
        return int(x)
    except (TypeError, ValueError):
        return None


def ingest_year(year):
    """One archive -> boxes_<year>.jsonl.gz: one row per page scan with its boxes and articles."""
    out_p = DER / f"boxes_{year}.jsonl.gz"
    meta_p = DER / f"boxes_{year}.json"
    if out_p.exists() and meta_p.exists():
        return json.loads(meta_p.read_text())
    st, seen, t0 = defaultdict(int), set(), time.time()
    tmp = Path(str(out_p) + ".part")
    _s = M34._s
    with tarfile.open(M34.archive(year), "r|gz") as tf, gzip.open(tmp, "wt", compresslevel=5) as fo:
        for mem in tf:
            if not mem.isfile():
                continue
            m = M34.MEMBER.match(mem.name)
            if not m or mem.size > M34.MAX_MEMBER:
                st["skipped_name_or_size"] += 1
                continue
            try:
                d = json.loads(tf.extractfile(mem).read())
            except (ValueError, UnicodeDecodeError):
                st["bad_json"] += 1
                continue
            if not isinstance(d, dict):
                st["bad_json"] += 1
                continue
            sid = _s(d.get("id"), 120) or mem.name.rsplit("/", 1)[-1][:120]
            if sid in seen:
                st["duplicate_scans"] += 1
                continue
            seen.add(sid)
            lc = d.get("lccn") if isinstance(d.get("lccn"), dict) else {}
            ed = d.get("edition") if isinstance(d.get("edition"), dict) else {}
            sc = d.get("scan") if isinstance(d.get("scan"), dict) else {}
            boxes = []
            for b in d.get("bboxes") or []:
                if not isinstance(b, dict) or not isinstance(b.get("bbox"), dict):
                    st["box_without_coordinates"] += 1
                    continue
                bb = b["bbox"]
                xy = [_int(bb.get(k)) for k in ("x0", "y0", "x1", "y1")]
                if None in xy or _int(b.get("id")) is None:
                    st["box_without_coordinates"] += 1
                    continue
                boxes.append([int(b["id"]), _s(b.get("class"), 30), *xy, _s(b.get("legibility"), 20),
                              _s(b.get("raw_text"), 10 ** 7)])
                st["boxes"] += 1
            arts = []
            for a in d.get("full articles") or []:
                if isinstance(a, dict):
                    arts.append([i for i in (a.get("object_ids") or []) if isinstance(i, int)])
            fo.write(json.dumps({"sid": sid, "lccn": _s(lc.get("lccn"), 12) or m.group(4), "title": _s(lc.get("title")),
                                 "state": _s(lc.get("state"), 60), "date": _s(ed.get("date"), 10) or m.group(2),
                                 "ed": _s(ed.get("edition"), 10), "page": m.group(3),
                                 "W": _int(sc.get("width")), "H": _int(sc.get("height")),
                                 "boxes": boxes, "arts": arts}) + "\n")
            st["scans"] += 1
    tmp.rename(out_p)
    meta = {"year": year, **st, "secs": round(time.time() - t0)}
    jdump(meta, meta_p, indent=1)
    return meta


def cmd_ingest(args):
    for y in YEARS:
        if not M34.usable(y):
            log(f"ingest {y}: archive or its .ok marker is missing; skipped")
            continue
        m = ingest_year(y)
        log(f"ingest {y}: {json.dumps(m)}")
        if stop_requested():
            return


def pages(year):
    with gzip.open(DER / f"boxes_{year}.jsonl.gz", "rt") as f:
        for ln in f:
            yield json.loads(ln)


# ------------------------------------------------------------------------------------- reading order
# Rule parameters. Set on the development half of the validation pages only (see `validate`).
RULE = {"min_col_words": 15,       # article boxes with at least this many words define the columns
        "narrow": 1.6,             # a box wider than this many median column widths spans columns
        "col_gap": 0.5,            # x-centers more than this many column widths apart start a new column
        "full_cut": 0.6,           # a spanning box covering this share of the columns cuts the page in bands
        "top_cap": 150}            # boxes in a column are sorted by the middle of their top 150 px


def _nwords(text):
    return len(text.split())


def order_rule(pg, R=RULE):
    """Box ids of one page in reading order: the page is cut into horizontal bands by boxes that span
    most of the columns; inside a band the columns are read left to right, each top to bottom; a
    spanning box is read where it cuts. Boxes without words are left out."""
    bx = [b for b in pg["boxes"] if b[1] in TEXT_CLASSES and b[7].strip()]
    if not bx:
        return []
    widths = [b[4] - b[2] for b in bx if b[1] == "article" and _nwords(b[7]) >= R["min_col_words"]]
    if not widths:
        return [b[0] for b in sorted(bx, key=lambda b: (b[3], b[2]))]
    cw = float(np.median(widths))
    narrow = [b for b in bx if b[4] - b[2] <= R["narrow"] * cw]
    xs = sorted((b[2] + b[4]) / 2 for b in narrow)
    cols, cur = [], [xs[0]]
    for x in xs[1:]:
        if x - cur[-1] > R["col_gap"] * cw:
            cols.append(cur)
            cur = []
        cur.append(x)
    cols.append(cur)
    centers = np.array([float(np.median(c)) for c in cols])

    def col_of(b):
        return int(np.argmin(np.abs(centers - (b[2] + b[4]) / 2)))

    def key_y(b):
        return (b[3] + min(b[5], b[3] + R["top_cap"])) / 2

    cuts, rest = [], []
    for b in bx:
        if b[4] - b[2] > R["narrow"] * cw:
            span = int(((centers >= b[2]) & (centers <= b[4])).sum())
            if span >= max(2, R["full_cut"] * len(centers)):
                cuts.append(b)
                continue
        rest.append(b)
    cuts.sort(key=key_y)
    bands = [[] for _ in range(len(cuts) + 1)]
    edges = [key_y(c) for c in cuts]
    for b in rest:
        bands[int(np.searchsorted(edges, key_y(b)))].append(b)
    out = []
    for k, band in enumerate(bands):
        for b in sorted(band, key=lambda b: (col_of(b), key_y(b), b[2])):
            out.append(b[0])
        if k < len(cuts):
            out.append(cuts[k][0])
    return out


def order_articles(pg):
    """Baseline: the release's article order (M8.34's units, one after the other), then loose boxes."""
    by = {b[0]: b for b in pg["boxes"] if b[7].strip()}
    out, seen = [], set()
    for ids in pg["arts"]:
        for i in ids:
            if i in by and i not in seen:
                out.append(i)
                seen.add(i)
    return out + [i for i in sorted(by) if i not in seen]


def order_rowmajor(pg):
    """Baseline: boxes sorted by their top edge, then left edge."""
    return [b[0] for b in sorted((b for b in pg["boxes"] if b[7].strip()), key=lambda b: (b[3], b[2]))]


ORDERS = {"rule": order_rule, "articles": order_articles, "rowmajor": order_rowmajor}


def stream_text(pg, order):
    by = {b[0]: b[7] for b in pg["boxes"]}
    return _HYPH.sub("", "\n".join(by[i] for i in order))


# ------------------------------------------------------------------------------------- validation
N_GRAM = 5
GAP = 250          # M8.53's stretch rule: at most 250 words between anchors ...
DRIFT = 40         # ... and an offset change of at most 40
OUTLIERS = 2       # up to 2 isolated disagreeing anchors are skipped (added 2026-12-10 after dev v1, for every order)


def _anchors(a, b, n=N_GRAM):
    """(i, j) for word n-grams that occur exactly once in each token list (tokens of 1 letter and
    tokens with no letter are not used to start an n-gram)."""
    def grams(t):
        d = defaultdict(list)
        for i in range(len(t) - n + 1):
            g = tuple(t[i:i + n])
            if len(g[0]) > 1 and g[0] != "x":
                d[g].append(i)
        return {g: v[0] for g, v in d.items() if len(v) == 1}
    ga, gb = grams(a), grams(b)
    return sorted((i, gb[g]) for g, i in ga.items() if g in gb)


def stretches(anc):
    """In-order stretches of anchors: consecutive (in stream order) anchors continue a stretch when
    the stream advances by at most GAP words and the reference offset changes by at most DRIFT.
    -> list of (i_first, i_last, n_anchors), and the count of consistent / all consecutive pairs."""
    out, ok = [], 0
    if not anc:
        return out, 0, 0

    def fits(p, a):
        di, dj = a[0] - p[0], a[1] - p[1]
        return 0 < di <= GAP and abs(dj - di) <= DRIFT

    s0, prev, n, k = anc[0], anc[0], 1, 1
    while k < len(anc):
        a = anc[k]
        if fits(prev, a):
            ok += 1
            n += 1
            prev = a
            k += 1
            continue
        # an isolated false anchor (a phrase both OCRs garble alike elsewhere) is skipped when one of
        # the next OUTLIERS anchors continues the stretch
        nxt = next((m for m in range(k + 1, min(k + 1 + OUTLIERS, len(anc))) if fits(prev, anc[m])), None)
        if nxt is not None:
            k = nxt
            continue
        out.append((s0[0], prev[0] + N_GRAM, n, s0[1], prev[1]))
        s0, prev, n = a, a, 1
        k += 1
    out.append((s0[0], prev[0] + N_GRAM, n, s0[1], prev[1]))
    return out, ok, len(anc) - 1


def alto_path(pg):
    ed = _int(re.sub(r"\D", "", pg.get("ed") or "")) or 1
    seq = _int(pg["page"])
    if seq is None:
        return None
    p = ALTO_DIR / pg["lccn"] / f"{pg['date']}_ed-{ed}_seq-{seq}.xml.gz"
    return p if p.exists() else None


def _split_issue(key):
    """Development or held-out half, by issue (lccn, date), from a seeded hash fixed in advance."""
    h = hashlib.sha256(f"{SEED}:{key}".encode()).digest()[0]
    return "dev" if h % 2 == 0 else "held"


def cmd_validate(args):
    """Every page of the 13 shared Virginia titles that has an ALTO page in M8.8's files: anchors
    between each order's stream and the ALTO stream, in-order stretches, per half."""
    from beale import newspapers_ocr as NO
    half = args.half
    out_p = DER / f"validate_{half}_{args.tag}.json"
    acc = {o: defaultdict(float) for o in ORDERS}
    hist = {o: [] for o in ORDERS}
    alto_acc = defaultdict(float)
    n_pages, n_nomatch, t0 = 0, 0, time.time()
    worst = []
    for y in YEARS:
        if not (DER / f"boxes_{y}.jsonl.gz").exists():
            continue
        for pg in pages(y):
            if pg["lccn"] not in M34.VA_LCCNS or _split_issue(f"{pg['lccn']}/{pg['date']}") != half:
                continue
            ap = alto_path(pg)
            if ap is None:
                continue
            with gzip.open(ap, "rb") as g:
                alto_txt, _st = NO.alto_text(g.read().decode("utf-8", "replace"))
            at = NO.norm_tokens(alto_txt, SPLIT_HYPHENS)
            res = {}
            for o, fn in ORDERS.items():
                st_ = NO.norm_tokens(stream_text(pg, fn(pg)), SPLIT_HYPHENS)
                anc = _anchors(st_, at)
                res[o] = (st_, anc)
            if len(res["rule"][1]) < 20:
                n_nomatch += 1
                continue
            n_pages += 1
            alto_acc["words"] += len(at)
            for o, (st_, anc) in res.items():
                sts, ok, n = stretches(anc)
                A = acc[o]
                A["pages"] += 1
                A["words"] += len(st_)
                A["anchors"] += len(anc)
                A["pairs_ok"] += ok
                A["pairs"] += n
                A["breaks"] += len(sts) - 1
                for x, z in zip(sts, sts[1:]):
                    di, dj = z[0] - (x[1] - N_GRAM), z[3] - x[4]
                    A["break_alto_ahead" if dj > di + DRIFT and di <= GAP else
                      "break_gap" if di > GAP else "break_other_order"] += 1
                for a0, a1, k, _j0, _j1 in sts:
                    L = a1 - a0
                    hist[o].append(L)
                    for cut in (975, 2906):
                        if L >= cut:
                            A[f"in_ge{cut}"] += L
                            A[f"starts_ge{cut}"] += L - cut + 1
                A["longest_sum"] += max(x[1] - x[0] for x in sts)
            if args.tag and len(worst) < 400:
                sts, ok, n = stretches(res["rule"][1])
                worst.append({"page": f"{pg['lccn']}/{pg['date']}/{pg['ed']}/p{pg['page']}", "y": y,
                              "words": len(res["rule"][0]), "anchors": len(res["rule"][1]), "pairs_ok": ok,
                              "pairs": n, "stretches": [list(x) for x in sts if x[2] >= 3][:40]})
            if n_pages % 500 == 0:
                log(f"validate {half}: {n_pages} pages, {time.time() - t0:.0f} s")
        if args.max_year and y >= args.max_year:
            break
    summ = {}
    for o, A in acc.items():
        w = max(A["words"], 1)
        summ[o] = {"pages": int(A["pages"]), "words": int(A["words"]), "anchors": int(A["anchors"]),
                   "pairs_consistent_share": A["pairs_ok"] / max(A["pairs"], 1),
                   "breaks_per_1000_words": 1000 * A["breaks"] / w,
                   "share_words_in_stretches_ge975": A["in_ge975"] / w,
                   "share_words_in_stretches_ge2906": A["in_ge2906"] / w,
                   "share_start_words_975_in_order": A["starts_ge975"] / w,
                   "share_start_words_2906_in_order": A["starts_ge2906"] / w,
                   "mean_longest_stretch": A["longest_sum"] / max(A["pages"], 1),
                   "breaks_per_1000_words_by_kind": {k[6:]: 1000 * A[k] / w for k in
                                                     ("break_alto_ahead", "break_gap", "break_other_order")},
                   "stretch_quantiles": {str(q): float(np.quantile(hist[o], q)) for q in (0.5, 0.9, 0.99)}
                   if hist[o] else {}}
    out = {"half": half, "rule": RULE, "gap": GAP, "drift": DRIFT, "ngram": N_GRAM, "pages": n_pages,
           "pages_without_match": n_nomatch, "alto_words": int(alto_acc["words"]), "orders": summ,
           "secs": round(time.time() - t0), "pages_detail": worst}
    jdump(out, out_p, indent=1)
    log(f"validate {half} ({args.tag}): {n_pages} pages; " + "; ".join(
        f"{o}: ok {v['pairs_consistent_share']:.3f}, breaks/1k {v['breaks_per_1000_words']:.2f}, "
        f">=975 {v['share_words_in_stretches_ge975']:.3f}, >=2906 {v['share_words_in_stretches_ge2906']:.3f}"
        for o, v in summ.items()))


# ------------------------------------------------------------------------------------- streams
def rule_sha():
    import inspect
    src = inspect.getsource(order_rule) + json.dumps(RULE, sort_keys=True) + inspect.getsource(stream_text)
    return hashlib.sha256(src.encode()).hexdigest()


def _kit():
    from beale import newspapers_ocr as NO
    rt, index = NO.build_index()
    lev, align = NO._align_kernels()
    return NO, rt, index, lev, align


def streams_year(year, kit):
    """Page streams under the frozen rule -> pages_<year>.npz (W initials, C capitalized, off),
    pages_<year>.json (one row per page) and ocr_windows_<year>.jsonl (reprint alignment)."""
    from beale.m6_keysearch import tokenize, _FOLD
    NO, rt, index, lev, align = kit
    meta_p = DER / f"pages_{year}.json"
    if meta_p.exists():
        return json.loads(meta_p.read_text())
    Ws, Cs, meta, t0 = [], [], [], time.time()
    ocr_tmp = DER / f"ocr_windows_{year}.jsonl.part"
    with ocr_tmp.open("w") as fw:
        for pg in pages(year):
            text = stream_text(pg, order_rule(pg))
            toks = tokenize(text, SPLIT_HYPHENS)
            s = "".join(w[0] for w in toks)
            if not s.isascii():
                s = s.translate(_FOLD)
            W = np.frombuffer(s.lower().encode("ascii"), np.uint8).astype(np.int64) - 97
            C = np.array([w[:1].isupper() for w in toks], bool)
            pid = pg["sid"]
            if len(W) >= 120:
                otoks = NO.norm_tokens(text, SPLIT_HYPHENS)
                for w in M34._align_article(NO, rt, index, lev, align, otoks):
                    fw.write(json.dumps({"id": pid, "lccn": pg["lccn"], "date": pg["date"], **w}) + "\n")
            meta.append({"id": pid, "lccn": pg["lccn"], "title": pg["title"], "state": pg["state"], "year": year,
                         "date": pg["date"], "ed": pg["ed"], "page": pg["page"], "n": int(len(W)),
                         "boxes": len(pg["boxes"])})
            Ws.append(W.astype(np.int8))
            Cs.append(C)
            if len(meta) % 1000 == 0:
                log(f"streams {year}: {len(meta)} pages, {time.time() - t0:.0f} s")
    off = np.zeros(len(Ws) + 1, np.int64)
    np.cumsum([len(w) for w in Ws], out=off[1:])
    np.savez_compressed(DER / f"pages_{year}.npz", W=np.concatenate(Ws), C=np.concatenate(Cs), off=off)
    ocr_tmp.rename(DER / f"ocr_windows_{year}.jsonl")
    jdump(meta, meta_p)
    return meta


def cmd_streams(args):
    fz = DER / "rule_frozen.json"
    if not fz.exists() or json.loads(fz.read_text())["rule_sha256"] != rule_sha():
        log("streams: the reading-order rule is not frozen (rule_frozen.json missing or changed); nothing built")
        sys.exit(2)
    kit = _kit()
    ys = [int(y) for y in args.years.split(",")] if args.years else YEARS
    for y in ys:
        m = streams_year(y, kit)
        log(f"streams {y}: {len(m)} pages, {sum(r['n'] for r in m)} words")
        if stop_requested():
            return


def cmd_freeze_rule(args):
    """Record the reading-order rule (hash and parameters) before any held-out page is read by it."""
    fz = DER / "rule_frozen.json"
    jdump({"rule": RULE, "rule_sha256": rule_sha(), "frozen_at": time.strftime("%Y-%m-%d %H:%M:%S %z")}, fz,
          indent=1)
    log(f"rule frozen: {rule_sha()}")


class Pages:
    """Word initials and capitals of every page of the tier, with the per-page rows."""

    def __init__(self):
        Ws, Cs, offs, meta, tot = [], [], [np.zeros(1, np.int64)], [], 0
        for y in YEARS:
            p = DER / f"pages_{y}.npz"
            if not p.exists():
                continue
            d = np.load(p)
            Ws.append(d["W"])
            Cs.append(d["C"])
            offs.append(d["off"][1:] + tot)
            tot += int(d["off"][-1])
            meta += json.loads((DER / f"pages_{y}.json").read_text())
        self._W, self._C, self.off, self.meta = np.concatenate(Ws), np.concatenate(Cs), np.concatenate(offs), meta
        self.by_id = {m["id"]: i for i, m in enumerate(self.meta)}

    def __len__(self):
        return len(self.meta)

    def W(self, i):
        return self._W[self.off[i]:self.off[i + 1]].astype(np.int64)

    def C(self, i):
        return self._C[self.off[i]:self.off[i + 1]]

    def ty(self, i):
        return f"{self.meta[i]['lccn']}/{self.meta[i]['year']}"


# ------------------------------------------------------------------------------------- targets, inventory
def targets():
    T = M34.targets()
    from beale import stats as S
    T["B1_part2_207"] = np.asarray(S.load_ciphers()["B1"][207:], np.int64)
    return {t: T[t] for t in TARGET_NAMES}


def target_max():
    return {k: int(v.max()) for k, v in targets().items()}


def n_windows(n, cmax):
    k = n - cmax + 1
    return -(-k // STRIDE) if k > 0 else 0


def assign_groups(rows):
    """M8.34's rule: a title-year with >= G_MIN windows is its own group; smaller ones pool by year,
    and years still under G_MIN pool over the tier."""
    out = {}
    for t in TARGET_NAMES:
        g, small = {}, defaultdict(int)
        for r in rows:
            w = r.get(f"windows_{t}", 0)
            if w >= G_MIN:
                g[f"{r['lccn']}/{r['year']}"] = f"{r['lccn']}/{r['year']}"
            elif w > 0:
                small[r["year"]] += w
        for r in rows:
            w = r.get(f"windows_{t}", 0)
            if 0 < w < G_MIN:
                g[f"{r['lccn']}/{r['year']}"] = f"year/{r['year']}" if small[r["year"]] >= G_MIN else "tier/A"
        out[t] = g
    return out


def cmd_inventory(args):
    cmax = target_max()
    per = defaultdict(lambda: defaultdict(int))
    titles = {}
    hist = np.zeros(80, np.int64)
    for y in YEARS:
        p = DER / f"pages_{y}.json"
        if not p.exists():
            continue
        for m in json.loads(p.read_text()):
            P = per[(m["lccn"], y)]
            titles[m["lccn"]] = (m["title"], m["state"])
            P["pages"] += 1
            P["words"] += m["n"]
            hist[min(m["n"] // 250, 79)] += 1
            for t, c in cmax.items():
                if m["n"] >= c:
                    P[f"eligible_{t}"] += 1
                    P[f"eligible_words_{t}"] += m["n"]
                    P[f"starts_{t}"] += m["n"] - c + 1
                    P[f"windows_{t}"] += n_windows(m["n"], c)
    rows = [{"lccn": l, "year": y, "title": titles[l][0], "state": titles[l][1], "virginia_m88": l in M34.VA_LCCNS,
             **P} for (l, y), P in sorted(per.items())]
    words = sum(r["words"] for r in rows)
    inv = {"years": YEARS, "target_max": cmax, "stride": STRIDE, "g_min": G_MIN, "title_years": rows,
           "groups": assign_groups(rows), "K": {t: int(sum(r.get(f"windows_{t}", 0) for r in rows)) for t in cmax},
           "pages": int(sum(r["pages"] for r in rows)), "words": int(words),
           "eligible_pages": {t: int(sum(r.get(f"eligible_{t}", 0) for r in rows)) for t in cmax},
           "start_word_coverage": {t: sum(r.get(f"starts_{t}", 0) for r in rows) / max(words, 1) for t in cmax},
           "length_hist_250": [int(x) for x in hist]}
    jdump(inv, DER / "inventory.json", indent=1)
    log(f"inventory: {inv['pages']} pages, {words} words, K {inv['K']}, coverage {inv['start_word_coverage']}")


def load_inventory():
    return json.loads((DER / "inventory.json").read_text())


# ------------------------------------------------------------------------------------- OCR error
def ocr_windows():
    for y in YEARS:
        p = DER / f"ocr_windows_{y}.jsonl"
        if p.exists():
            with p.open() as f:
                for ln in f:
                    yield json.loads(ln)


def rates_by(keyfn):
    """M8.34's rates_by over the page streams' reprint windows."""
    agg = defaultdict(lambda: defaultdict(float))
    for r in ocr_windows():
        A = agg[keyfn(r)]
        A["n_true_all"] += r["n_true"]
        if not M34._window_good(r):
            continue
        A["n_true"] += r["n_true"]
        for f in M34._RATE_FIELDS:
            A[f] += r.get(f, 0)
    out = {}
    for k, A in sorted(agg.items()):
        n = A["n_true"]
        if n <= 0:
            out[k] = {"n_true": 0, "n_true_all": int(A["n_true_all"]), "enough": False}
            continue
        single = A["split"] + A["merge"] + A["drop"] + A["insert"]
        runs = A["drop_run"] + A["insert_run"]
        out[k] = {"n_true": int(n), "n_true_all": int(A["n_true_all"]),
                  "split": A["split"] / n, "merge": A["merge"] / n, "drop": A["drop"] / n, "insert": A["insert"] / n,
                  "run_words": runs / n, "r_single": single / n, "r_total": (single + runs) / n,
                  "g": A["init_bad"] / max(1.0, A["init_ok"] + A["init_bad"]),
                  "word_acc": A["exact"] / max(1.0, n), "enough": bool(n >= M34.MIN_MEASURED)}
    return out


def measured_rates():
    ty = rates_by(lambda r: f"{r['lccn']}/{r['date'][:4]}")
    ti = rates_by(lambda r: r["lccn"])
    yr = rates_by(lambda r: r["date"][:4])
    out = {}
    for r in load_inventory()["title_years"]:
        k = f"{r['lccn']}/{r['year']}"
        for src, v in (("title-year", ty.get(k)), ("title pooled", ti.get(r["lccn"])),
                       ("year pooled", yr.get(str(r["year"])))):
            if v and v.get("enough"):
                out[k] = {"source": src, **v}
                break
        else:
            out[k] = {"source": "unmeasured"}
    return out, {"title_year": ty, "title": ti, "year": yr}


def cmd_rates(args):
    m, raw = measured_rates()
    jdump({"by_title_year": m, **raw}, DER / "rates.json", indent=1)
    for k, v in raw["year"].items():
        if v["n_true"]:
            log(f"rate year {k}: n {v['n_true']} r_total {v['r_total']:.4f} g {v['g']:.4f} word_acc {v['word_acc']:.3f}")


# ------------------------------------------------------------------------------------- list-like windows
CAP_RULE = "cap_density > 0.5, index_like > 0.8, or cap_density > 0.35 and index_like > 0.55 (over the key span)"


def listlike_starts(C, W, starts, cmax):
    """M8.34 tier B's text rule for lists, taken over each candidate's key span [s, s + cmax)."""
    C = np.asarray(C, bool)
    starts = np.asarray(starts, np.int64)
    cc = np.concatenate([[0], np.cumsum(C)])
    hi = np.minimum(starts + cmax, len(C))
    lo = np.clip(starts, 0, len(C))
    n = np.maximum(hi - lo, 1)
    cap = (cc[hi] - cc[lo]) / n
    P = np.nonzero(C)[0]
    I = np.asarray(W)[P]
    flag = (I[1:] >= I[:-1]).astype(np.int64)
    fc = np.concatenate([[0], np.cumsum(flag)])
    k0 = np.searchsorted(P, lo)                   # first capital in span
    k1 = np.searchsorted(P, hi)                   # one past the last
    npair = np.maximum(k1 - k0 - 1, 0)
    pairs = np.where(npair > 0, fc[np.maximum(k1 - 1, k0)] - fc[k0], 0)
    idx = np.where((k1 - k0) > 20, pairs / np.maximum(npair, 1), 0.0)
    return (cap > 0.5) | (idx > 0.8) | ((cap > 0.35) & (idx > 0.55))


# ------------------------------------------------------------------------------------- null
def _members(Pg, groups, cmax):
    out = defaultdict(list)
    for i, m in enumerate(Pg.meta):
        if m["n"] >= cmax:
            out[groups[f"{m['lccn']}/{m['year']}"]].append(i)
    return out


def cmd_null(args):
    """Per replicate, target and group: one synthetic target-shaped cipher (newspapers_scan.synth_cipher)
    scanned over a random share of the group's pages. No real cipher is scored."""
    from beale import newspapers as NP
    from beale.newspapers_scan import synth_cipher
    T, inv, Pg = targets(), load_inventory(), Pages()
    part, nparts = (int(x) for x in args.part.split("/"))
    out_p = DER / f"null_part{part}of{nparts}.jsonl"
    done = {(r["rep"], r["target"], r["group"]) for r in null_rows()}
    pool = NP.Pool(n_hf=40, hf_shard=-5)
    t0, n_c, job = time.time(), 0, 0
    with out_p.open("a") as fo:
        for rep in range(args.rep0, args.rep0 + args.reps):
            for ti, t in enumerate(TARGET_NAMES):
                cmax = int(T[t].max())
                mem = _members(Pg, inv["groups"][t], cmax)
                for gi, g in enumerate(sorted(mem)):
                    job += 1
                    if job % nparts != part - 1 or (rep, t, g) in done:
                        continue
                    rng = np.random.default_rng([args.seed, rep, ti, gi])
                    cp = NP.OCRCipher(synth_cipher(T[t], pool, rng))
                    arts = mem[g]
                    k_ = min(len(arts), max(30, int(round(args.frac * len(arts)))))
                    arts = sorted(int(x) for x in rng.choice(np.asarray(arts), k_, replace=False))
                    z, art, uq, ll = [], [], [], []
                    for i in arts:
                        r = M34.article_scan(Pg.W(i), cp, cmax)
                        z += [round(float(x), 4) for x in r["z_ref"]]
                        uq += [bool(x) for x in r["uniq"]]
                        ll += [bool(x) for x in listlike_starts(Pg.C(i), Pg.W(i), r["starts"], cmax)]
                        art += [i] * len(r["z_ref"])
                    fo.write(json.dumps({"rep": rep, "target": t, "group": g, "frac": args.frac, "z_ref": z,
                                         "art": art, "uniq": uq, "listlike": ll}) + "\n")
                    fo.flush()
                    n_c += len(z)
                    if stop_requested():
                        log("null: STOP requested")
                        return
            log(f"null part {part}/{nparts} rep {rep}: {n_c} candidates so far, {time.time() - t0:.0f} s")
    log(f"null part {part}/{nparts} done")


def null_rows():
    seen = set()
    for p in sorted(DER.glob("null_part*.jsonl")):
        with p.open() as f:
            for ln in f:
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                k = (r["rep"], r["target"], r["group"])
                if k not in seen:
                    seen.add(k)
                    yield r


def _cool(r):
    keep = ~np.array(r["listlike"], bool)
    return np.array(r["z_ref"])[keep], np.array(r["uniq"], bool)[keep]


def null_group_stats(t):
    acc = defaultdict(list)
    for r in null_rows():
        if r["target"] == t:
            z, _u = _cool(r)
            if len(z) >= 20:
                acc[r["group"]].append(M34.med_mad(z))
    return {g: (float(np.mean([a for a, _ in v])), float(np.mean([b for _, b in v])),
                float(np.std([a for a, _ in v]))) for g, v in acc.items()}


def null_fit():
    """Per target: rz of the null candidates (within replicate and group, list-like windows out),
    threshold = max(GPD above q99 at its bootstrap upper 95%, largest null rz, exponential tail above
    q99.9), each at alpha / K with K = all windows of all four targets (M8.34 tier B's rule)."""
    from beale.newspapers_scan import gpd_threshold
    inv = load_inventory()
    K = int(sum(inv["K"].values()))
    rz, n_ll, n_all, reps = defaultdict(list), defaultdict(int), defaultdict(int), defaultdict(set)
    rep_max = defaultdict(lambda: defaultdict(lambda: -9.0))
    frac = 1.0
    for r in null_rows():
        frac = min(frac, r.get("frac", 1.0))
        n_all[r["target"]] += len(r["z_ref"])
        n_ll[r["target"]] += int(np.sum(r["listlike"]))
        z, u = _cool(r)
        if len(z) < 20:
            continue
        med, mad = M34.med_mad(z)
        v = (z - med) / mad
        rz[r["target"]].append(v[u])
        rep_max[r["target"]][r["rep"]] = max(rep_max[r["target"]][r["rep"]], float(v.max()))
        reps[r["target"]].add(r["rep"])
    out = {"K_all_targets": K, "K": inv["K"], "alpha": ALPHA, "frac": frac, "list_like_rule": CAP_RULE, "targets": {}}
    for t in TARGET_NAMES:
        if not rz[t]:
            continue
        g = np.concatenate(rz[t])
        fit = gpd_threshold(g, K)
        u9 = float(np.quantile(g, 0.999))
        y9 = g[g > u9] - u9
        fit["T_exp_q999"] = float(u9 + y9.mean() * np.log(float((g > u9).mean()) * K / ALPHA))
        fit["T_frozen"] = float(max(fit["T_up95"], fit["max"], fit["T_exp_q999"]))
        u_, xi, sig = fit["u"], fit["xi"], fit["sigma"]
        pu = float((g > u_).mean())
        out["targets"][t] = {
            "n_candidates": int(len(g)), "n_windows_scanned": n_all[t], "n_listlike_set_aside": n_ll[t],
            "reps": len(reps[t]), "rz": fit,
            "rz_quantiles": {str(q): float(np.quantile(g, q)) for q in (0.5, 0.9, 0.99, 0.999, 0.9999)},
            "max_rz_per_replicate": [round(rep_max[t][k], 3) for k in sorted(rep_max[t])],
            "tail_check": {str(x): {"observed": int((g >= x).sum()),
                                    "gpd_expected": float(len(g) * pu * max(0.0, 1 + xi * (x - u_) / sig) ** (-1 / xi))}
                           for x in (4.0, 4.5, 5.0, 5.5, 6.0, 6.5)}}
    jdump(out, DER / "null_fit.json", indent=1)
    return out


def cmd_null_fit(args):
    out = null_fit()
    for t, v in out["targets"].items():
        log(f"null fit {t}: n {v['n_candidates']} (list-like set aside {v['n_listlike_set_aside']}) K "
            f"{out['K_all_targets']} T {v['rz']['T_frozen']:.3f} (GPD up95 {v['rz']['T_up95']:.3f}, max "
            f"{v['rz']['max']:.3f}, exp {v['rz']['T_exp_q999']:.3f})")


# ------------------------------------------------------------------------------------- controls
REAL_SCALE = 1.13     # M8.34 tier B's pre-registered factor: a control's rz is divided by it


def cmd_natural(args):
    """Natural controls: a target-shaped cipher numbered (Beale-style slips) on the clean text of a
    reprint that a page stream prints, scanned against that page's stream; the key carries the
    release's OCR noise and the reading-order rule's slips."""
    from beale import newspapers as NP
    from beale import newspapers_ocr as NO
    from beale.drift_refine import DOI_SLIP_RATE, encode, number_weights, slipped_numbering
    T, inv, Pg = targets(), load_inventory(), Pages()
    segs = defaultdict(lambda: {"good": 0, "n": 0})
    for r in ocr_windows():
        key = (r["id"], r["ref"], r["ref_start"], r["ocr_start"])
        segs[key]["n"] += r["n_true"]
        segs[key]["good"] += r["n_true"] if M34._window_good(r) else 0
    rt = {f.stem: NO.norm_tokens(f.read_text(errors="ignore")) for f in NO.REF_DIR.glob("*.txt")}
    lev, align = NO._align_kernels()
    pool = NP.Pool(n_hf=0)
    out_p = DER / "controls_natural.json"
    res = json.loads(out_p.read_text()) if out_p.exists() else {}
    for ti, t in enumerate(TARGET_NAMES):
        c, nmax = T[t], int(T[t].max())
        wts = number_weights(c, nmax)
        cand = sorted(k for k, v in segs.items() if v["n"] >= nmax + 50 and v["good"] >= 0.9 * v["n"] and k[0] in Pg.by_id)
        rng = np.random.default_rng([args.seed, 200, ti])
        rng.shuffle(cand)
        cand = cand[:args.n_natural]
        R = res.setdefault(t, {"n_candidates": len(cand), "rows": []})
        done = {(r["id"], r["ref"], r["ref_start"]) for r in R["rows"]}
        want = {k[0] for k in cand}
        texts = {}
        for y in YEARS:
            if any(Pg.meta[Pg.by_id[i]]["year"] == y for i in want):
                for pg in pages(y):
                    if pg["sid"] in want:
                        texts[pg["sid"]] = stream_text(pg, order_rule(pg))
        for aid, ref, j0, i0 in cand:
            if (aid, ref, j0) in done:
                continue
            i = Pg.by_id[aid]
            W = Pg.W(i)
            otoks = NO.norm_tokens(texts[aid], SPLIT_HYPHENS)
            Rc, lR = NO._codes(rt[ref][j0:j0 + 200])
            Oc, lO = NO._codes(otoks[i0:i0 + 220])
            ops, _ri, oi = align(Rc, lR, Oc, lO)
            s_true = i0 + int(oi[0]) if ops[0] == 0 else i0
            seg_n = segs[(aid, ref, j0, i0)]["n"]
            kinit = np.array([ord(w[0]) - 97 if w and "a" <= w[0] <= "z" else 23 for w in rt[ref][j0:j0 + seg_n]],
                             np.int64)
            P = pool.letters(int(rng.integers(len(pool))))
            b = int(rng.integers(0, len(P) - len(c)))
            pl = P[b:b + len(c)]
            for _ in range(20):
                nums, words, _ev = slipped_numbering(nmax, DOI_SLIP_RATE, rng)
                if words.max() < len(kinit):
                    break
            else:
                continue
            cs = encode(pl, kinit, nums, words, wts, rng)
            ks = M34.key_stat(W, NP.OCRCipher(cs), nmax, pl)
            g = inv["groups"][t][Pg.ty(i)]
            R["rows"].append({"id": aid, "lccn": Pg.meta[i]["lccn"], "year": Pg.meta[i]["year"], "ref": ref,
                              "ref_start": int(j0), "s_true": int(s_true), "seg_words": int(seg_n), "group": g,
                              "acc_exact_true": float((W[np.clip(s_true + cs - 1, 0, len(W) - 1)] == pl).mean()),
                              **ks})
            jdump(res, out_p, indent=1)
            if stop_requested():
                return
        log(f"natural {t}: {len(R['rows'])} controls from {len(cand)} candidate reprints")


def cmd_controls(args):
    """Synthetic controls per title-year: a clean book slice as long as a real eligible page of that
    title-year, numbered from a random start, encoded target-shaped, re-noised at the title-year's
    measured rate and mix (page streams), scanned as a page."""
    from beale import newspapers as NP
    from beale.drift_refine import DOI_SLIP_RATE, encode, number_weights, slipped_numbering
    from beale.newspapers_scan import _mix
    T, inv, Pg = targets(), load_inventory(), Pages()
    rates, _raw = measured_rates()
    part, nparts = (int(x) for x in args.part.split("/"))
    out_p = DER / f"controls_synthetic_part{part}of{nparts}.json"
    res = json.loads(out_p.read_text()) if out_p.exists() else {}
    pool = NP.Pool(n_hf=40, hf_shard=-6)
    job = 0
    for ti, t in enumerate(TARGET_NAMES):
        c, nmax = T[t], int(T[t].max())
        wts = number_weights(c, nmax)
        n_trials = args.n_trials if t == "B3" else max(5, args.n_trials // 2)
        by_ty = defaultdict(list)
        for i, m in enumerate(Pg.meta):
            if m["n"] >= nmax:
                by_ty[Pg.ty(i)].append(i)
        R = res.setdefault(t, {})
        for si, ty in enumerate(sorted(by_ty)):
            job += 1
            m = rates.get(ty, {"source": "unmeasured"})
            if job % nparts != part - 1 or ty in R or m["source"] == "unmeasured":
                continue
            mix, r_tot = _mix(m)
            rng = np.random.default_rng([args.seed, 100, ti, si])
            trials, no_fit, t0 = [], 0, time.time()
            while len(trials) < n_trials and no_fit < 200:
                n = Pg.meta[int(rng.choice(by_ty[ty]))]["n"]
                nums, words, _ev = slipped_numbering(nmax, DOI_SLIP_RATE, rng)
                if int(words.max()) + 1 > n:
                    no_fit += 1
                    continue
                while True:
                    ih, ip = (int(x) for x in rng.choice(len(pool), 2, replace=False))
                    A = pool.arrays(ih)
                    if len(A[0]) > n + 1000:
                        break
                a0 = int(rng.integers(0, len(A[0]) - n - 10))
                key = NP.sub(A, a0, a0 + n)
                P = pool.letters(ip)
                b = int(rng.integers(0, len(P) - len(c)))
                pl = P[b:b + len(c)]
                p0 = int(rng.integers(0, n - int(words.max())))
                cs = encode(pl, key[0][p0:], nums, words, wts, rng)
                Wk, _pos = NP.ocr_noise(key, r_tot, garble=m["g"], seed=int(rng.integers(2 ** 31)), mix=mix)
                if len(Wk) < nmax:
                    trials.append({"z_key": None, "acc_after": 0.0})
                    continue
                ks = M34.key_stat(Wk, NP.OCRCipher(cs), nmax, pl)
                trials.append({"z_key": ks["z_key"], "acc_after": ks["acc_after"]})
            R[ty] = {"source": m["source"], "r_total": r_tot, "g": m["g"], "group": inv["groups"][t][ty],
                     "eligible_pages": len(by_ty[ty]), "n": len(trials), "no_fit_draws": no_fit,
                     "z_key": [x["z_key"] for x in trials], "acc_after": [x["acc_after"] for x in trials],
                     "secs": round(time.time() - t0)}
            jdump(res, out_p, indent=1)
            if stop_requested():
                return
        log(f"controls {t} part {part}/{nparts} done")


def load_controls():
    out = defaultdict(dict)
    for p in sorted(DER.glob("controls_synthetic_part*.json")):
        for t, v in json.loads(p.read_text()).items():
            out[t].update(v)
    return out


def band_of(power):
    if power is None:
        return "too weak to decide (unmeasured)"
    return "evidence against" if power >= 0.50 else "too weak to decide"


def power_tables(T_rz):
    """Per target: synthetic power per title-year and weighted by eligible pages; natural power."""
    ctl = load_controls()
    nat_p = DER / "controls_natural.json"
    nat = json.loads(nat_p.read_text()) if nat_p.exists() else {}
    out = {}
    for t in TARGET_NAMES:
        gs = null_group_stats(t)
        thr = T_rz[t]

        def rz_of(z, g):
            return None if z is None or g not in gs else (z - gs[g][0]) / (gs[g][1] * REAL_SCALE)

        ty_out, fw, w, kk, nn = {}, 0.0, 0, 0, 0
        for ty, v in sorted(ctl.get(t, {}).items()):
            rzk = [rz_of(z, v["group"]) for z in v["z_key"]]
            k = sum(1 for x in rzk if x is not None and x >= thr)
            pw = k / v["n"] if v["n"] else None
            ty_out[ty] = {"source": v["source"], "r_total": v["r_total"], "g": v["g"], "group": v["group"],
                          "eligible_pages": v["eligible_pages"], "n": v["n"], "found": k, "power": pw,
                          "key_recovered": sum(1 for x in rzk if x is not None), "wilson95": M34.wilson(k, v["n"]),
                          "status": M34.status(pw, v["r_total"], v["source"])}
            if v["n"]:
                fw += pw * v["eligible_pages"]
                w += v["eligible_pages"]
                kk += k
                nn += v["n"]
        rows = nat.get(t, {}).get("rows", [])
        for r in rows:
            r["rz_key"] = rz_of(r["z_key"], r["group"])
        nk = sum(1 for r in rows if r["rz_key"] is not None and r["rz_key"] >= thr)
        syn = fw / w if w else None
        natp = nk / len(rows) if rows else None
        # pre-registered band power: the lower of natural (if >= 20 controls) and synthetic
        cands = [x for x in (syn, natp if len(rows) >= 20 else None) if x is not None]
        out[t] = {"threshold_rz": thr, "synthetic_power_page_weighted": syn, "synthetic_found": kk,
                  "synthetic_n": nn, "synthetic_wilson95": M34.wilson(kk, nn),
                  "natural": {"n": len(rows), "found": nk, "power": natp, "wilson95": M34.wilson(nk, len(rows)),
                              "key_recovered": sum(1 for r in rows if r["rz_key"] is not None),
                              "rows": [{k: r.get(k) for k in ("id", "ref", "group", "seg_words", "acc_exact_true",
                                                               "acc_after", "rz_key")} for r in rows]},
                  "band_power": min(cands) if cands else None, "band_if_null": band_of(min(cands) if cands else None),
                  "title_years": ty_out,
                  "null_group_stats": {g: {"median": a, "mad": b, "sd_of_median": c} for g, (a, b, c) in gs.items()}}
    return out


# ------------------------------------------------------------------------------------- freeze, scan
def _sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def cmd_freeze(args):
    p = DER / "frozen.json"
    if p.exists():
        log("freeze: frozen.json exists; not rewritten")
        return
    nf = null_fit()
    T_rz = {t: v["rz"]["T_frozen"] for t, v in nf["targets"].items()}
    pw = power_tables(T_rz)
    inv = load_inventory()
    rates, raw = measured_rates()
    frozen = {"workstream": "M8.80", "ledger": "H298", "tier": "A", "years": YEARS,
              "frozen_at": time.strftime("%Y-%m-%d %H:%M:%S %z"),
              "rule": json.loads((DER / "rule_frozen.json").read_text()),
              "design": {"unit": "page stream: text boxes in column order (rule_frozen.json), line-end hyphens joined",
                         "word_count": "m6 v3 tokens, hyphenated words split", "stride": STRIDE, "g_min": G_MIN,
                         "matcher": "newspapers.ocr_refine_batch, DEFAULTS unchanged (via m834 article_scan)",
                         "statistic": "rz = (z_ref - group median) / group MAD; z_ref on the page ring",
                         "alpha_family_wise": ALPHA, "family": "all windows of all four targets",
                         "K": inv["K"], "K_family": nf["K_all_targets"], "list_like_rule": CAP_RULE,
                         "threshold_rule": "max(GPD above q99 at bootstrap upper 95%, largest null rz, exponential tail "
                                           "above q99.9), per target, at alpha / K_family",
                         "null_fraction_per_replicate": nf["frac"], "controls_real_scale_factor": REAL_SCALE,
                         "key_acc": M34.KEY_ACC, "band_power_rule": "min(synthetic page-weighted, natural if n >= 20)",
                         "recheck": "a crossing's page is rescanned with 10 fresh synthetic ciphers; if >= 3 reach "
                                    "rz >= 4.0 it is cipher-indifferent (logged, not a hit)",
                         "seed": args.seed},
              "threshold": {t: {"statistic": "rz", "value": v} for t, v in T_rz.items()},
              "null": {t: {k: v[k] for k in ("n_candidates", "n_listlike_set_aside", "reps", "rz_quantiles",
                                             "max_rz_per_replicate", "tail_check", "rz")}
                       for t, v in nf["targets"].items()},
              "power": pw, "rates": {"year": raw["year"], "title": raw["title"]},
              "inventory": {k: inv[k] for k in ("pages", "words", "K", "eligible_pages", "start_word_coverage")},
              "module_sha256": _sha256(__file__)}
    jdump(frozen, p, indent=1)
    log("freeze: " + "; ".join(f"{t} rz >= {T_rz[t]:.3f}, band power {pw[t]['band_power']}, natural "
                               f"{pw[t]['natural']['found']}/{pw[t]['natural']['n']}" for t in T_rz))


def _frozen_committed():
    rel = "data/derived/as_pages/frozen.json"
    if not (ROOT / rel).exists():
        return None
    r = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%H %cI", "--", rel], capture_output=True,
                       text=True)
    d = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", rel], capture_output=True, text=True)
    return r.stdout.strip() if r.stdout.strip() and not d.stdout.strip() else None


DECODE_Z = 6.5


def cmd_scan(args):
    from beale import newspapers as NP
    commit = _frozen_committed()
    if not commit:
        log("scan: frozen.json is missing, uncommitted or modified; nothing scored")
        sys.exit(2)
    T, Pg = targets(), Pages()
    part, nparts = (int(x) for x in args.part.split("/"))
    log(f"scan part {part}/{nparts}: frozen commit {commit}")
    for t in TARGET_NAMES:
        cmax = int(T[t].max())
        cp = NP.OCRCipher(T[t])
        out_p = DER / f"scan_{t}_part{part}of{nparts}.jsonl"
        done = set()
        if out_p.exists():
            for ln in out_p.open():
                try:
                    done.add(json.loads(ln)["id"])
                except ValueError:
                    pass
        t0 = time.time()
        with out_p.open("a") as fo:
            for i, m in enumerate(Pg.meta):
                if m["n"] < cmax or m["id"] in done or i % nparts != part - 1:
                    continue
                W = Pg.W(i)
                r = M34.article_scan(W, cp, cmax)
                ll = listlike_starts(Pg.C(i), W, r["starts"], cmax)
                row = {"id": m["id"], "lccn": m["lccn"], "year": m["year"], "date": m["date"], "page": m["page"],
                       "n": m["n"], "z_ref": [round(float(x), 4) for x in r["z_ref"]],
                       "start": [int(x) + 1 for x in r["implied"]], "window_start": [int(x) + 1 for x in r["starts"]],
                       "uniq": [bool(x) for x in r["uniq"]], "listlike": [bool(x) for x in ll], "decodes": {}}
                for j in np.nonzero(r["z_ref"] >= DECODE_Z)[0]:
                    row["decodes"][str(int(j))] = M34.decode_str(NP.decode_profile(W, cp, int(r["starts"][j]),
                                                                                   r["profs"][j]))
                fo.write(json.dumps(row) + "\n")
                if i % 2000 < nparts:
                    fo.flush()
                    log(f"scan {t} part {part}/{nparts}: page {i}/{len(Pg)}, {time.time() - t0:.0f} s")
                    if stop_requested():
                        log("scan: STOP requested")
                        return
        log(f"scan {t} part {part}/{nparts} done, {time.time() - t0:.0f} s")


def scan_table(t):
    """Every real candidate of target t with rz (z_ref standardized within its group over all of the
    group's non-list-like candidates)."""
    inv = load_inventory()
    rows, seen = [], set()
    for p_ in sorted(DER.glob(f"scan_{t}_part*.jsonl")):
        for ln in p_.open():
            try:
                a = json.loads(ln)
            except ValueError:
                continue
            if a["id"] in seen:
                continue
            seen.add(a["id"])
            g = inv["groups"][t][f"{a['lccn']}/{a['year']}"]
            for j in range(len(a["z_ref"])):
                if not a["uniq"][j]:
                    continue
                rows.append({"id": a["id"], "lccn": a["lccn"], "year": a["year"], "date": a["date"], "page": a["page"],
                             "n": a["n"], "group": g, "j": j, "z_ref": a["z_ref"][j], "start": a["start"][j],
                             "window_start": a["window_start"][j], "listlike": a["listlike"][j],
                             "decode": a["decodes"].get(str(j))})
    by_g = defaultdict(list)
    for r in rows:
        if not r["listlike"]:
            by_g[r["group"]].append(r["z_ref"])
    stats = {g: M34.med_mad(z) for g, z in by_g.items()}
    for r in rows:
        med, mad = stats.get(r["group"], (0.0, 1.0))
        r["rz"] = (r["z_ref"] - med) / mad
    return rows, {g: {"median": a, "mad": b, "n": len(by_g[g])} for g, (a, b) in stats.items()}


def _crossings():
    frozen = json.loads((DER / "frozen.json").read_text())
    out = {}
    for t in TARGET_NAMES:
        rows, gs = scan_table(t)
        thr = frozen["threshold"][t]["value"]
        out[t] = (rows, gs, thr, [r for r in rows if r["rz"] >= thr and not r["listlike"]])
    return frozen, out


def cmd_recheck(args):
    """Each page with a crossing is rescanned with 10 fresh synthetic ciphers of the target's shape."""
    from beale import newspapers as NP
    from beale.newspapers_scan import synth_cipher
    _fr, cr = _crossings()
    T, Pg = targets(), None
    pool, res = None, {}
    for ti, t in enumerate(TARGET_NAMES):
        hits = cr[t][3]
        if not hits:
            continue
        Pg = Pg or Pages()
        pool = pool or NP.Pool(n_hf=40, hf_shard=-5)
        gs = null_group_stats(t)
        for k, aid in enumerate(sorted({h["id"] for h in hits})):
            i = Pg.by_id[aid]
            g = cr[t][0][0]["group"] if False else load_inventory()["groups"][t][Pg.ty(i)]
            mx = []
            for j in range(10):
                rng = np.random.default_rng([args.seed, 777, ti, k, j])
                cp = NP.OCRCipher(synth_cipher(T[t], pool, rng))
                z = M34.article_scan(Pg.W(i), cp, int(T[t].max()))["z_ref"]
                mx.append(round(float((z.max() - gs[g][0]) / gs[g][1]), 3))
            res[f"{t}|{aid}"] = {"null_rz_max_per_cipher": mx, "cipher_indifferent": sum(v >= 4.0 for v in mx) >= 3}
            log(f"recheck {t} {aid}: {mx}")
    jdump(res, DER / "recheck.json", indent=1)
    log(f"recheck: {len(res)} pages")


def cmd_a2(args):
    """Acceptance rule A2 (frozen held-out halves, M8.34's implementation) for every crossing."""
    _fr, cr = _crossings()
    T, Pg, res = targets(), None, []
    for t in TARGET_NAMES:
        for h in cr[t][3]:
            Pg = Pg or Pages()
            a2 = M34.held_out_halves(Pg.W(Pg.by_id[h["id"]]), T[t], h["window_start"] - 1)
            res.append({"target": t, **{k: h[k] for k in ("id", "date", "page", "rz", "z_ref", "start")}, "a2": a2})
            log(f"a2 {t} {h['id']} rz {h['rz']:.2f}: pass both {a2['pass_both']}")
    jdump(res, DER / "a2.json", indent=1)
    log(f"a2: {len(res)} crossings")


def cmd_summary(args):
    frozen, cr = _crossings()
    rk_p = DER / "recheck.json"
    recheck = json.loads(rk_p.read_text()) if rk_p.exists() else {}
    a2_p = DER / "a2.json"
    out = json.loads(RES_JSON.read_text()) if RES_JSON.exists() else {}
    res = {}
    for t in TARGET_NAMES:
        rows, gs, thr, hits = cr[t]
        fam = [r for r in rows if not r["listlike"]]
        fam.sort(key=lambda r: -r["rz"])
        ll = sorted((r for r in rows if r["listlike"]), key=lambda r: -r["rz"])
        res[t] = {"threshold_rz": thr, "n_candidates": len(fam), "n_listlike": len(ll),
                  "rz_max": fam[0]["rz"] if fam else None,
                  "rz_quantiles": {str(q): float(np.quantile([r["rz"] for r in fam], q))
                                   for q in (0.5, 0.99, 0.999, 0.9999)} if fam else {},
                  "crossings": [h | {"recheck": recheck.get(f"{t}|{h['id']}")} for h in hits],
                  "top10": fam[:10], "listlike_top5": ll[:5], "group_stats": gs,
                  "band_power_frozen": frozen["power"][t]["band_power"],
                  "band_frozen_if_null": frozen["power"][t]["band_if_null"]}
    for t in TARGET_NAMES:          # post hoc (M8.34's sensitivity): controls on the real cipher's group scale
        ng = frozen["power"][t]["null_group_stats"]
        gs = res[t]["group_stats"]
        ratio = [gs[g]["mad"] / ng[g]["mad"] for g in gs if g in ng]
        thr = res[t]["threshold_rz"]
        nat = frozen["power"][t]["natural"]["rows"]
        nk = sum(1 for r in nat if r["rz_key"] is not None and
                 (r["rz_key"] * REAL_SCALE * ng[r["group"]]["mad"] + ng[r["group"]]["median"] - gs[r["group"]]["median"])
                 / gs[r["group"]]["mad"] >= thr)
        f = n = 0
        for v in load_controls().get(t, {}).values():
            f += sum(1 for z in v["z_key"] if z is not None and v["group"] in gs
                     and (z - gs[v["group"]]["median"]) / gs[v["group"]]["mad"] >= thr)
            n += v["n"]
        res[t]["post_hoc_real_scale"] = {"mad_ratio_real_over_null": {"min": min(ratio), "mean": float(np.mean(ratio)),
                                                                      "max": max(ratio)},
                                         "synthetic_power_pooled": f / n if n else None,
                                         "natural_found": nk, "natural_n": len(nat)}
    out["real_pass"] = res
    out["validation"] = {h: {k: v for k, v in json.loads((DER / f"validate_{h}.json").read_text()).items()
                             if k != "pages_detail"} for h in ("dev_v2", "held_final")}
    out["inventory"] = {k: v for k, v in load_inventory().items() if k not in ("title_years", "groups")}
    out["rates_year"] = measured_rates()[1]["year"]
    out["frozen"] = {k: v for k, v in frozen.items() if k != "power"}
    out["frozen_power"] = {t: {k: v for k, v in p.items() if k not in ("null_group_stats",)}
                           for t, p in frozen["power"].items()}
    out["a2"] = json.loads(a2_p.read_text()) if a2_p.exists() else []
    out["frozen_commit"] = _frozen_committed()
    jdump(out, RES_JSON, indent=1)
    log("summary: " + "; ".join(f"{t}: max rz {v['rz_max']:.3f} vs {v['threshold_rz']:.3f}, crossings "
                                f"{len(v['crossings'])}" for t, v in res.items()))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("--half", default="dev", choices=("dev", "held"))
    ap.add_argument("--tag", default="")
    ap.add_argument("--max-year", type=int, default=0)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--part", default="1/1")
    ap.add_argument("--frac", type=float, default=0.2)
    ap.add_argument("--reps", type=int, default=2)
    ap.add_argument("--rep0", type=int, default=0)
    ap.add_argument("--n-trials", type=int, default=20)
    ap.add_argument("--n-natural", type=int, default=200)
    ap.add_argument("--years", default="")
    a = ap.parse_args(argv)
    cmds = {k[4:].replace("_", "-"): v for k, v in globals().items() if k.startswith("cmd_")}
    cmds[a.cmd](a)


if __name__ == "__main__":
    main()
