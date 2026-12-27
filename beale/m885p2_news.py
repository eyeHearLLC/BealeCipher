"""M8.85 phase 2 (H303): the 2,213 Alexandria and Petersburg newspaper issues of 1801-1810 read with
Apple Vision, in column order; error measured on the reference-text issues; natural check; null;
frozen thresholds; real pass.

Pre-registration: results/news_reader_p2.md and data/derived/news_reader_p2/preregistration.json.
The page images are untrusted: every Python process runs with -I. Apple Vision runs from the shell,
outside the command sandbox (beale/m885p2_vision.swift, built by beale/m885p2_read.sh). No image
leaves this Mac.

Layout decision (the 22 issues already held, M8.83's img/; nothing else is read first):
    .venv/bin/python -I beale/m885p2_news.py rects            # tess_av: crop rectangles from tesseract's lines
    beale/m885p2_pilot.sh                                     # Vision: page mode (av_cols), crops mode (tess_av)
    .venv/bin/python -I beale/m885p2_news.py layout_text
    .venv/bin/python -I beale/m885p2_news.py layout_measure   # -> layout.json (the choice, by the frozen rule)

Bulk (after the fetch flag; resumable):
    beale/m885p2_fetch.sh                                     # one request at a time, md5 checked
    beale/m885p2_read.sh                                      # extract -> Vision -> text -> delete images

Imports (never edits) M8.83 (beale/m883_news_reocr.py), M8.53 (beale/m853_news_columns.py), M8.44,
period_units and newspapers_ocr. Writes data/derived/news_reader_p2/ and results/news_reader_p2.*.
"""
import argparse
import csv
import gzip
import json
import re
import shutil
import stat
import sys
import time
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from beale import m883_news_reocr as M883  # noqa: E402

DER = ROOT / "data/derived/news_reader_p2"
LOG = DER / "run.log"
STOP = DER / "STOP"
PREREG = DER / "preregistration.json"
PILOT = DER / "pilot"                  # layout decision on the 22 held issues
VIS = DER / "vision"                   # Vision page JSONs, bulk: vision/<issue>/<page>.json.gz
TEXT = DER / "text"                    # text/<reader>/<issue>.txt
IMG = DER / "img"                      # one issue's extracted pages at a time, deleted after reading
RAW = ROOT / "data/raw/news_reader_p2"
PLANNED = ROOT / "data/raw/news_reader_p2.planned_manifest.tsv"
FETCHED = ROOT / "data/raw/news_reader_p2.manifest.tsv"
RES_JSON = ROOT / "results/news_reader_p2.json"

SEED = 8852
LAYOUTS = ("av_cols", "tess_av")
BLOCK_MAX_LINES = 20                   # tess_av: at most this many tesseract lines per crop
MAX_MEMBER = 400_000_000


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def log(msg):
    DER.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:
        f.write(f"{now()} {msg}\n")
    print(msg, flush=True)


def jdump(obj, p, **kw):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, **kw))
    tmp.replace(p)


def jl(p):
    p = Path(p)
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


def _C():
    return M883._C()


def _V():
    return M883._V()


# =========================================================================== text from Vision pages
def columns_text(pages):
    """M8.53's frozen columns_fix reader on pages in its cache shape (here: Apple Vision's word boxes).
    -> (running text, info)."""
    C = _C()
    from beale import period_units as PU
    S = C.column_spacing([C.page_chains(p) for p in pages])
    lines, gut = [], []
    for p in pages:
        ls, info = C.page_columns_text(p, S)
        lines += ls
        gut.append(len(info.get("_gut") or []))
    lines, fix = C.repair_line_ends(lines)
    return PU.ocr_running_text("\n".join(lines)), {"spacing": S, "line_end_repairs": fix, "gutters_per_page": gut}


def lines_text(lines):
    """Lines already in reading order -> running text (M8.53's line-end repair, M8.44's join)."""
    C = _C()
    from beale import period_units as PU
    lines, fix = C.repair_line_ends([x for x in lines if x.strip()])
    return PU.ocr_running_text("\n".join(lines)), {"line_end_repairs": fix}


def load_vision_page(p):
    p = Path(p)
    if p.suffix == ".gz":
        with gzip.open(p, "rt", encoding="utf-8") as f:
            page = json.load(f)
    else:
        page = json.loads(p.read_text())
    return dedupe_tiles(page)


def dedupe_tiles(page):
    """Deviation 1 (found on V0236 before any measurement): Vision sometimes returns the same words in two
    overlapping observations (within one tile, or from two tiles at a boundary), so they would be kept
    twice ("of of our our"). A word whose box overlaps a word already kept from another observation by
    half the smaller box or more is dropped (the earlier observation's word is kept)."""
    if not page.get("tiles"):
        return page
    from collections import defaultdict as dd
    grid = dd(list)                       # coarse grid of kept boxes: (x // 1000, y // 1000) -> [(box, line)]
    lines = []
    for li, ln in enumerate(page["lines"]):
        keep = []
        for w in ln["w"]:
            x0, y0, x1, y1 = w[1:5]
            a = max(1, (x1 - x0) * (y1 - y0))
            dup = False
            for gx in range(x0 // 1000, x1 // 1000 + 1):
                for gy in range(y0 // 1000, y1 // 1000 + 1):
                    for (b, t) in grid[(gx, gy)]:
                        if t == li:
                            continue
                        ix = min(x1, b[2]) - max(x0, b[0])
                        iy = min(y1, b[3]) - max(y0, b[1])
                        if ix > 0 and iy > 0 and ix * iy >= 0.5 * min(a, max(1, (b[2] - b[0]) * (b[3] - b[1]))):
                            dup = True
            if dup:
                page.setdefault("_dropped_dups", 0)
                page["_dropped_dups"] += 1
                continue
            keep.append(w)
            for gx in range(x0 // 1000, x1 // 1000 + 1):
                for gy in range(y0 // 1000, y1 // 1000 + 1):
                    grid[(gx, gy)].append(((x0, y0, x1, y1), li))
        if keep:
            lines.append(dict(ln, w=keep, box=[min(q[1] for q in keep), min(q[2] for q in keep),
                                               max(q[3] for q in keep), max(q[4] for q in keep)]))
    page["lines"] = lines
    return page


# =========================================================================== layout B: tesseract's lines
def tess_blocks(tid):
    """Blocks of M8.83's tess_cols lines (M8.53's reader on tesseract's boxes), in reading order:
    consecutive lines on one page whose x ranges overlap, at most BLOCK_MAX_LINES lines each. A crop
    per block, cut as phase 1 cut its crops (median line extents, 60 px each side, 12 px above and below).
    -> [(name, page index, [x0, y0, x1, y1], first line, last line)]."""
    lw = M883.TEXT / "tess_cols" / f"{tid}.lines.json.gz"
    with gzip.open(lw, "rt", encoding="utf-8") as f:
        L = json.load(f)
    blocks, cur = [], []
    for li, (ln, pi, bx) in enumerate(L):
        if not bx:
            if cur:
                cur.append(li)
            continue
        x0, x1 = min(q[0] for q in bx), max(q[2] for q in bx)
        if cur:
            prev = [L[j] for j in cur if L[j][2]]
            p = prev[-1]
            px0, px1 = min(q[0] for q in p[2]), max(q[2] for q in p[2])
            if p[1] != pi or x1 < px0 or x0 > px1 or len(cur) >= BLOCK_MAX_LINES:
                blocks.append(cur)
                cur = []
        cur.append(li)
    if cur:
        blocks.append(cur)
    out = []
    for k, blk in enumerate(blocks):
        bl = [L[li] for li in blk if L[li][2]]
        if not bl:
            continue
        pi = bl[0][1]
        bxs = [q for x in bl for q in x[2]]
        x0 = int(np.median([min(q[0] for q in x[2]) for x in bl]))
        x1 = int(max(np.median([max(q[2] for q in x[2]) for x in bl]), np.percentile([q[2] for q in bxs], 90)))
        y0, y1 = min(q[1] for q in bxs), max(q[3] for q in bxs)
        out.append((f"b{k:05d}", pi, [max(0, x0 - 60), max(0, y0 - 12), x1 + 60, y1 + 12], blk[0], blk[-1]))
    return out


def cmd_rects(args):
    """tess_av crop rectangles for the 22 held issues, one rects file per page image."""
    out = PILOT / "rects"
    out.mkdir(parents=True, exist_ok=True)
    plan = {}
    for r in M883.issues():
        tid = r["issue_id"]
        pages = M883.load_pages(tid)
        B = tess_blocks(tid)
        plan[tid] = B
        per = defaultdict(list)
        for name, pi, box, a, b in B:
            per[pages[pi]["file"]].append([name, *box])
        for f, rects in per.items():
            (out / f"{tid}__{f}.json").write_text(json.dumps(rects))
        log(f"rects {tid}: {len(B)} blocks on {len(per)} pages")
    jdump(plan, PILOT / "blocks.json")


def tess_av_text(tid, plan):
    """Vision's lines for each block, in the blocks' reading order (crops mode output)."""
    pages = M883.load_pages(tid)
    got = {}
    for p in pages:
        q = PILOT / "crops" / f"{tid}__{p['file']}.json"
        if q.exists():
            d = json.loads(q.read_text())
            for name, ws in d["words"].items():          # deviation 1 applies here too
                pg = dedupe_tiles({"tiles": 1, "lines": [{"b": 0, "w": w} for w in ws if w]})
                got[name] = [" ".join(w[0] for w in ln["w"]) for ln in pg["lines"]]
    lines = []
    for name, pi, box, a, b in plan[tid]:
        lines += got.get(name, [])
    return lines_text(lines)


def cmd_layout_text(args):
    plan = json.loads((PILOT / "blocks.json").read_text())
    for rd in LAYOUTS:
        (PILOT / "text" / rd).mkdir(parents=True, exist_ok=True)
    meta = {}
    for r in M883.issues():
        tid = r["issue_id"]
        files = sorted(p.stem for p in (M883.IMG / tid).glob("*.jp2"))
        pj = [PILOT / "pages" / f"{tid}__{f}.json" for f in files]
        if all(p.exists() for p in pj):
            pages = [load_vision_page(p) for p in pj]
            txt, info = columns_text(pages)
            (PILOT / "text" / "av_cols" / f"{tid}.txt").write_text(txt, encoding="utf-8")
            meta[f"av_cols/{tid}"] = {"tokens": len(txt.split()), "secs": [p.get("secs") for p in pages], **info}
        if all((PILOT / "crops" / f"{tid}__{f}.json").exists() for f in files):
            txt, info = tess_av_text(tid, plan)
            (PILOT / "text" / "tess_av" / f"{tid}.txt").write_text(txt, encoding="utf-8")
            secs = [json.loads((PILOT / "crops" / f"{tid}__{f}.json").read_text())["secs"] for f in files]
            meta[f"tess_av/{tid}"] = {"tokens": len(txt.split()), "secs": secs, **info}
        log(f"layout_text {tid}: {[k for k in meta if k.endswith(tid)]}")
    jdump(meta, PILOT / "text_meta.json", indent=1)


# =========================================================================== the error measure (M8.83's)
def measure_texts(textdir, ids, tag, outdir):
    """M8.83's cmd_measure (M8.44's _news_windows, M8.53's stretches) on texts in textdir.
    -> order_<tag>.jsonl, windows_<tag>.jsonl under outdir (resumable)."""
    C, V = _C(), _V()
    from beale import newspapers_ocr as NO
    refs = C.m844_refs()
    rt, index = V._news_index()
    lev, align = NO._align_kernels()
    outp, winp = outdir / f"order_{tag}.jsonl", outdir / f"windows_{tag}.jsonl"
    done = {r["id"] for r in jl(outp)}
    with outp.open("a") as fo, winp.open("a") as fw:
        for tid in ids:
            tp = textdir / f"{tid}.txt"
            if tid in done or not tp.exists() or tid not in refs:
                continue
            otoks = NO.norm_tokens(tp.read_text(encoding="utf-8"), False)
            fot = V._fold(otoks)
            hits = V._news_hits(fot, index)
            ref = refs[tid]["ref"]
            hs = hits.get(ref, [])
            for row in V._news_windows({"id": tid, "group": refs[tid]["group"]}, otoks, fot, rt, index, lev, align):
                fw.write(json.dumps(row) + "\n")
            fo.write(json.dumps({"id": tid, "group": refs[tid]["group"], "ref": ref, "n_tokens": len(otoks),
                                 "n_hits": len(hs), "stretches": C.stretches(hs), "runs": C.runs(hs),
                                 "ref_words_hit": len({j for _, j in hs})}) + "\n")
            fo.flush()
            fw.flush()


def rate_block(rows, ids=None):
    """Pooled rate (M8.83's pooled_rate) with the bootstrap over issues (M8.83's, seed 883)."""
    if ids is not None:
        rows = [r for r in rows if r["id"] in set(ids)]
    pr = M883.pooled_rate(rows)
    if not pr:
        return None
    return {"r": pr["r"], "g": pr["g"], "mix": pr["mix"], "words": pr["words"],
            "exact": pr["summary"]["words_read_exactly"], "ci95_issues": M883.bootstrap_rate(rows),
            "issues_with_good_windows": len({r["id"] for r in rows if _V()._good(r)})}


def cmd_layout_measure(args):
    """Both layouts on the 20 reference issues of the 22 held; the choice by the frozen rule."""
    C = _C()
    ids = M883.ref_ids()
    out = {"t": now(), "issues": ids, "layouts": {}}
    for rd in LAYOUTS:
        measure_texts(PILOT / "text" / rd, ids, rd, PILOT)
        wins = jl(PILOT / f"windows_{rd}.jsonl")
        order = [r for r in jl(PILOT / f"order_{rd}.jsonl") if r["id"] in set(ids)]
        out["layouts"][rd] = {"rate": rate_block(wins, ids), "order": C.order_summary(order) if order else None,
                              "issues_measured": len(order)}
    # tesseract (M8.83) on the same issues, for the record
    out["tess_cols_m883"] = {"rate": rate_block(M883.windows("tess_cols"), ids)}
    a, b = out["layouts"]["av_cols"]["rate"], out["layouts"]["tess_av"]["rate"]
    choice = "tess_av" if (b and a and b["r"] < a["r"]) or (b and not a) else "av_cols"
    out["choice"] = choice
    out["rule"] = json.loads(PREREG.read_text())["layout"]["rule"]
    jdump(out, DER / "layout.json", indent=1)
    print(json.dumps({k: (v["rate"] and {q: v["rate"][q] for q in ("r", "g", "words", "ci95_issues")}, v["order"] and
                          {q: v["order"].get(q) for q in ("longest_stretch", "share_in_975")})
                      for k, v in out["layouts"].items()}, indent=1, default=str))
    print("tesseract M8.83:", out["tess_cols_m883"]["rate"] and out["tess_cols_m883"]["rate"]["r"])
    print("choice:", choice)


# =========================================================================== bulk: extract, text, clean
_NAME = re.compile(r"^[A-Za-z0-9._-]+\.jp2$")


def fetched_rows():
    """Verified rows of the fetch manifest (written by m885p2_fetch.sh), by issue id."""
    if not FETCHED.exists():
        return {}
    return {r["issue_id"]: r for r in csv.DictReader(FETCHED.open(encoding="utf-8"), delimiter="\t")}


def cmd_extract(args):
    """One issue's zip -> IMG/<issue>/<page>.jp2 (plain .jp2 names only, regular files, size-capped)."""
    tid = args.issue
    if tid in {r["issue_id"] for r in M883.issues()}:
        z = M883.issues()
        z = next(r["zip"] for r in z if r["issue_id"] == tid)
    else:
        z = ROOT / fetched_rows()[tid]["local_path"]
    out = IMG / tid
    if (out / ".done").exists():
        return
    out.mkdir(parents=True, exist_ok=True)
    n, skipped = 0, []
    with zipfile.ZipFile(z) as zf:
        for m in zf.infolist():
            if m.is_dir():
                continue
            base = m.filename.rsplit("/", 1)[-1]
            mode = (m.external_attr >> 16) & 0o170000
            if not _NAME.match(base) or ".." in m.filename or m.filename.startswith("/") \
                    or (mode and mode != stat.S_IFREG) or m.file_size > MAX_MEMBER or m.filename.count("/") > 1:
                skipped.append(m.filename)
                continue
            with zf.open(m) as src, open(out / base, "wb") as fo:
                left = MAX_MEMBER + 1
                while True:
                    b = src.read(1 << 20)
                    if not b:
                        break
                    left -= len(b)
                    if left < 0:
                        raise SystemExit(f"{m.filename}: larger than declared")
                    fo.write(b)
            n += 1
    (out / ".done").write_text(json.dumps({"pages": n, "skipped": skipped}))
    log(f"extract {tid}: {n} pages, {len(skipped)} skipped {skipped[:3]}")


def cmd_issue_text(args):
    """One issue's Vision pages -> text/av_cols/<issue>.txt (layout chosen on the pilot)."""
    tid = args.issue
    vd = VIS / tid
    files = sorted(vd.glob("*.json.gz"))
    pages = [load_vision_page(p) for p in files]
    txt, info = columns_text(pages)
    (TEXT / "av_cols").mkdir(parents=True, exist_ok=True)
    (TEXT / "av_cols" / f"{tid}.txt").write_text(txt, encoding="utf-8")
    with (DER / "text_meta.jsonl").open("a") as f:
        f.write(json.dumps({"id": tid, "pages": len(pages), "tokens": len(txt.split()),
                            "secs": [p.get("secs") for p in pages], **info}) + "\n")
    log(f"text {tid}: {len(pages)} pages, {len(txt.split())} tokens")


# =========================================================================== family, streams
SRC = ROOT / "data/raw/ia_va_news_chocr.planned_manifest.tsv"
TARGETS = ("B3", "B1_part2", "B1")
CONVS = ("hs1", "hs2")
READER = "av_cols"                     # set from layout.json; tess_av would need tesseract in bulk
N_NULL_ISSUES = 300
NULL_ROUNDS = 2
N_PROJ = 200
N_NATURAL = 200
ARM_IDS = {"B3": 1, "B1_part2": 2, "B1": 3}
FROZEN = DER / "frozen.json"


def family():
    """All 2,213 issues: [{id, tier, title, year, ident}] sorted by id."""
    rows = list(csv.DictReader(SRC.open(encoding="utf-8"), delimiter="\t"))
    return sorted(({"id": r["id"], "tier": r["tier"], "title": r["title"], "year": r["year"], "ident": r["ia_identifier"]}
                   for r in rows), key=lambda r: r["id"])


def text_path(tid):
    return TEXT / READER / f"{tid}.txt"


def read_ids():
    return sorted(p.stem for p in (TEXT / READER).glob("V*.txt"))


_W = {}


def W_of(tid, conv):
    """Word initials of the new text: hs1 (a hyphenated word is one word) or hs2 (two)."""
    k = (tid, conv)
    if k not in _W:
        from beale import newspapers as NP
        from beale.m6_keysearch import word_initials
        text = text_path(tid).read_text(encoding="utf-8")
        if conv == "hs1":
            _W[k] = np.ascontiguousarray(NP.token_arrays(text)[0], np.int64)
        else:
            _W[k] = np.ascontiguousarray(word_initials(text, True), np.int64)
        if len(_W) > 64:
            _W.pop(next(iter(_W)))
    return _W[k]


def cmd_pilot_into_family(args):
    """The 22 pilot issues' Vision pages and text (chosen layout) into the family's folders."""
    L = json.loads((DER / "layout.json").read_text())
    if L["choice"] != READER:
        sys.exit(f"layout chosen is {L['choice']}; the bulk pipeline is written for {READER}")
    (TEXT / READER).mkdir(parents=True, exist_ok=True)
    for r in M883.issues():
        tid = r["issue_id"]
        src = PILOT / "text" / READER / f"{tid}.txt"
        shutil.copyfile(src, text_path(tid))
        vd = VIS / tid
        vd.mkdir(parents=True, exist_ok=True)
        for q in sorted(PILOT.glob(f"pages/{tid}__*.json")):
            out = vd / (q.name.split("__", 1)[1] + ".gz")
            if not out.exists():
                with gzip.open(out, "wt", encoding="utf-8") as f:
                    f.write(q.read_text())
        (DER / "read_done").mkdir(parents=True, exist_ok=True)
        (DER / "read_done" / tid).write_text("pilot\n")
    log("pilot issues copied into the family folders")


# =========================================================================== step 4: error rate
def cmd_measure_ref(args):
    """M8.83's measure on every reference-text issue read (tier pilot), with the archive (M8.53
    columns_fix) and tesseract (M8.83) on the same issues where they exist. -> measure.json."""
    C = _C()
    fam = {r["id"]: r for r in family()}
    ids = [t for t in read_ids() if fam[t]["tier"] == "pilot"]
    measure_texts(TEXT / READER, ids, READER, DER)
    wins = [r for r in jl(DER / f"windows_{READER}.jsonl") if r["id"] in set(ids)]
    order = [r for r in jl(DER / f"order_{READER}.jsonl") if r["id"] in set(ids)]
    out = {"t": now(), "issues": len(ids), "ids": ids, "pooled": rate_block(wins), "order": C.order_summary(order)}
    g = defaultdict(list)
    for r in wins:
        g[r["group"][2:]].append(r)
    out["by_title_year"] = {k: (lambda b: b and {q: b[q] for q in ("r", "g", "words", "issues_with_good_windows")})(rate_block(v))
                            for k, v in sorted(g.items())}
    arch = [r for r in jl(C.DER / "windows_columns_fix.jsonl") if r["id"] in set(ids)]
    out["archive_columns_fix_same_issues"] = rate_block(arch)
    good = {r["id"] for r in wins if _V()._good(r)}
    out["archive_on_issues_with_good_new_windows"] = rate_block([r for r in arch if r["id"] in good])
    out["tesseract_m883_same_issues"] = rate_block([r for r in M883.windows("tess_cols") if r["id"] in set(ids)])
    jdump(out, DER / "measure.json", indent=1)
    P = out["pooled"]
    print(json.dumps({"issues": len(ids), "rate": P and {k: P[k] for k in ("r", "g", "words", "ci95_issues", "issues_with_good_windows")},
                      "archive": out["archive_columns_fix_same_issues"] and out["archive_columns_fix_same_issues"]["r"],
                      "order": {k: out["order"].get(k) for k in ("longest_stretch", "share_in_975")}}, indent=1, default=str))


# =========================================================================== projection (M8.83's arm)
def cmd_project(args):
    """M8.83's cmd_project (M8.44's m_syn arm), copied, with the measured rate, wrong-first-letter rate
    and mix; seeds default_rng([8852, 3, arm, trial])."""
    V = _V()
    from beale import drift_refine as D
    from beale import m836_period_targets as M1
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    M = json.loads((DER / "measure.json").read_text())["pooled"]
    rr, gg, mix = M["r"], M["g"], M["mix"]
    tgt = args.target
    part, nparts = (int(x) for x in args.part.split("/"))
    c = V.targets()[tgt]
    n, nmax = len(c), int(c.max())
    wts = D.number_weights(c, nmax)
    el = [r for r in V.items() if r["kind"] == "news" and r["n1"] >= nmax + V.MATCH_SLACK + 1700]
    P = V.pool(-6)
    PL = M1.plain_pool()
    outp = DER / f"proj_{tgt}.part{part}.jsonl"
    done = {r["trial"] for f in DER.glob(f"proj_{tgt}.part*.jsonl") for r in jl(f)}
    for trial in range(N_PROJ):
        if trial % nparts != part or trial in done:
            continue
        if STOP.exists():
            log("project: STOP")
            return
        rng = np.random.default_rng([SEED, 3, ARM_IDS[tgt], trial])
        for _ in range(20):
            r = V._pick_item(el, [x["n1"] - nmax for x in el], rng)
            W0 = V.W_of(r["id"], "hs1")
            us = V.munits(len(W0), nmax)
            while True:
                Ar = P.arrays(int(rng.integers(len(P))))
                if len(Ar[0]) > nmax + 3000:
                    break
            a0 = int(rng.integers(0, len(Ar[0]) - nmax - 500))
            key = NP.sub(Ar, a0, a0 + nmax + 400)
            pl = M1.draw_plain(PL, n, rng)
            nums, words, _ = D.slipped_numbering(nmax, D.DOI_SLIP_RATE, rng)
            if words.max() >= len(key[0]):
                continue
            cs = D.encode(pl, key[0], nums, words, wts, rng)
            Wk, _ = NP.ocr_noise(key, rr, garble=gg, seed=int(rng.integers(2 ** 31)), mix=mix)
            a, nn = us[M2.unit_of(us, int(rng.integers(0, len(W0) - nmax + 1)))]
            U = M2.unit_slice(W0, a, nn, nmax).copy()
            if len(U) < len(Wk) + 1200:
                continue
            at = int(rng.integers(500, len(U) - len(Wk) - 500))
            U = np.concatenate([U[:at], Wk, U[at + len(Wk):]])
            m = M2._key_stats(np.ascontiguousarray(U, np.int64), NP.OCRCipher(cs), pl)
            with outp.open("a") as fo:
                fo.write(json.dumps({"trial": trial, "target": tgt, "id": r["id"], "r": rr, "g": gg, **m}) + "\n")
            break
    log(f"project {tgt} part {part} done")


# =========================================================================== natural check (M8.53's design)
def natural_candidates(nmax):
    """M8.53's natural_candidates('held') with the key length as a parameter (B3: identical)."""
    C, V = _C(), _V()
    from beale import newspapers_ocr as NO
    refs = C.m844_refs()
    rt, occ = {}, []
    for tid in C.half_ids("held"):
        h = refs[tid]
        if h["ref"] not in rt:
            rt[h["ref"]] = NO.norm_tokens((V.REF_DIR / f"{h['ref']}.txt").read_text(errors="ignore"), False)
        H = np.array(h["hits"], np.int64)
        js, L3 = H[:, 1], nmax / 3.0
        ok = sorted({int(j) for j in js if j + nmax + 400 <= len(rt[h["ref"]])
                     and min(int(((js > j + q_ * L3) & (js <= j + (q_ + 1) * L3)).sum()) for q_ in range(3)) >= 3})
        if ok:
            occ.append((tid, h["ref"], ok))
    return occ, rt


def cmd_natural(args):
    """B3: M8.53's 200 held-out trials, same seeds (so the same ciphers and starts), searched in the new
    text. B1 part 2 and B1: the same design with their key length, seeds [8852, 2, arm, trial]."""
    V = _V()
    C = _C()
    from beale import drift_refine as D
    from beale import m836_period_targets as M1
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    tgt = args.target
    part, nparts = (int(x) for x in args.part.split("/"))
    T = V.targets()[tgt]
    n, nmax = len(T), int(T.max())
    wts = D.number_weights(T, nmax)
    occ, rt = natural_candidates(nmax)
    missing = sorted({o[0] for o in occ if not text_path(o[0]).exists()})
    if missing:
        sys.exit(f"natural: new text missing for {missing}")
    PL = M1.plain_pool()
    outp = DER / f"natural_{tgt}.part{part}.jsonl"
    done = {r["trial"] for f in DER.glob(f"natural_{tgt}.part*.jsonl") for r in jl(f)}
    stored = {r["trial"]: r for f in C.DER.glob("natural_held.part*.jsonl") for r in jl(f)} if tgt == "B3" else {}
    for trial in range(N_NATURAL):
        if trial % nparts != part or trial in done or not occ:
            continue
        if STOP.exists():
            log("natural: STOP")
            return
        rng = np.random.default_rng([C.SEED, 2, 0, trial] if tgt == "B3" else [SEED, 2, ARM_IDS[tgt], trial])
        tid, ref, ok = occ[int(rng.integers(len(occ)))]
        j0 = ok[int(rng.integers(len(ok)))]
        if tgt == "B3" and trial in stored:
            assert tid == stored[trial]["id"] and j0 == stored[trial]["ref_start"], trial
        kinit = np.array([ord(w[0]) - 97 if w else 23 for w in rt[ref][j0:j0 + nmax + 400]], np.int64)
        nums, words, _ = D.slipped_numbering(nmax, D.DOI_SLIP_RATE, rng)
        if words.max() >= len(kinit):
            continue
        pl = M1.draw_plain(PL, n, rng)
        cs = D.encode(pl, kinit, nums, words, wts, rng)
        W = W_of(tid, "hs1")
        best = None
        for a, nn in V.munits(len(W), nmax):
            m = M2._key_stats(M2.unit_slice(W, a, nn, nmax), NP.OCRCipher(cs), pl)
            if best is None or (m["rz_key"] or -9) > (best["rz_key"] or -9):
                best = m
        row = {"trial": trial, "target": tgt, "id": tid, "ref_start": j0, "new": best}
        if tgt == "B3" and trial in stored:
            row["m853_columns_fix"] = stored[trial].get("columns_fix")
        with outp.open("a") as fo:
            fo.write(json.dumps(row) + "\n")
    log(f"natural {tgt} part {part} done ({len(occ)} eligible issues)")


# =========================================================================== null, shuffle check, family size
def null_ids():
    ids = [r["id"] for r in family()]
    rng = np.random.default_rng([SEED, 5])
    return sorted(ids[i] for i in rng.permutation(len(ids))[:N_NULL_ISSUES])


def cmd_null(args):
    """Synthetic ciphers shaped like each target over the 300 sampled issues (resumable per issue)."""
    V = _V()
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    from beale import newspapers_scan as NS
    part, nparts = (int(x) for x in args.part.split("/"))
    T = V.targets()
    P = V.pool(-5)
    out = DER / "null"
    out.mkdir(parents=True, exist_ok=True)
    for k, tid in enumerate(null_ids()):
        if k % nparts != part or (out / f"{tid}.npz").exists():
            continue
        if STOP.exists():
            log("null: STOP")
            return
        rz, per = {}, []
        for ti, t in enumerate(TARGETS):
            acc = []
            for ci, conv in enumerate(CONVS):
                W = W_of(tid, conv)
                for a, n in V.munits(len(W), int(T[t].max())):
                    for rnd in range(NULL_ROUNDS):
                        rng = np.random.default_rng([SEED, 4, k, ti, ci, a, rnd])
                        cp = NP.OCRCipher(NS.synth_cipher(T[t], P, rng))
                        r = NP.issue_scan(M2.unit_slice(W, a, n, cp.maxc), cp)
                        kk = NP._dedupe(r)
                        acc.append(r["rz"][kk])
                        per.append({"target": t, "conv": conv, "unit_start": int(a), "round": rnd,
                                    "n": int(len(kk)), "rz_max": float(r["rz"][kk].max())})
            rz[t] = np.concatenate(acc) if acc else np.zeros(0)
        np.savez_compressed(out / f"{tid}.tmp.npz", **rz)
        (out / f"{tid}.tmp.npz").replace(out / f"{tid}.npz")
        with (DER / f"null.part{part}.jsonl").open("a") as fo:
            fo.write(json.dumps({"id": tid, "scans": per}) + "\n")
        log(f"null {tid} part {part}: {len(per)} unit scans")


def cmd_shuffle(args):
    """Pre-registered shuffle check: one seeded shuffle of each real cipher over every unit."""
    V = _V()
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    part, nparts = (int(x) for x in args.part.split("/"))
    T = V.targets()
    ids = [r["id"] for r in family()]
    outp = DER / f"shuffle.part{part}.jsonl"
    done = {(r["id"], r["target"]) for r in jl(outp)}
    for ti, t in enumerate(TARGETS):
        c = np.random.default_rng([SEED, 9, ti]).permutation(T[t])
        cp = NP.OCRCipher(c)
        for k, tid in enumerate(ids):
            if k % nparts != part or (tid, t) in done:
                continue
            if STOP.exists():
                log("shuffle: STOP")
                return
            rec = {"id": tid, "target": t}
            for conv in CONVS:
                W = W_of(tid, conv)
                rec[conv] = [round(float(NP.issue_scan(M2.unit_slice(W, a, n, cp.maxc), cp)["rz"].max()), 3)
                             for a, n in V.munits(len(W), cp.maxc)]
            with outp.open("a") as fo:
                fo.write(json.dumps(rec) + "\n")
        log(f"shuffle {t} part {part} done")


def family_K():
    """Per target: issues read, units and K (windows of 60 starts, M8.53's count) over both conventions."""
    V = _V()
    T = V.targets()
    out = {}
    for t in TARGETS:
        maxc = int(T[t].max())
        units = K = 0
        for tid in read_ids():
            for conv in CONVS:
                for _, x in V.munits(len(W_of(tid, conv)), maxc):
                    units += 1
                    K += -(-x // 60)
        out[t] = {"units": units, "K": int(K)}
    return out


def wilson(k, n):
    return _V().wilson(k, n)


def power_at(rows, key, thr):
    rz = [(r[key] or {}).get("rz_key") if key else r.get("rz_key") for r in rows]
    k = sum(1 for x in rz if x is not None and x >= thr)
    return {"found": k, "trials": len(rz), "power": round(k / len(rz), 3) if rz else None, "ci95": wilson(k, len(rz))}


def band(p):
    if p is None:
        return "too weak to decide"
    return "closed" if p >= 0.80 else ("evidence against" if p >= 0.50 else "too weak to decide")


def cmd_freeze(args):
    """Thresholds (by the pre-registered rule), natural and synthetic power, K -> frozen.json. Refuses
    if any issue is unread, the shuffle check or the null is incomplete, or a real scan exists."""
    from beale import newspapers_scan as NS
    if FROZEN.exists():
        sys.exit("already frozen")
    if list((DER / "scan").glob("*.jsonl")) if (DER / "scan").exists() else []:
        sys.exit("a real scan exists; the freeze must come first")
    ids = [r["id"] for r in family()]
    missing = sorted(set(ids) - set(read_ids()))
    if missing and not args.allow_missing:
        sys.exit(f"{len(missing)} issues not read yet, e.g. {missing[:5]}")
    fam = family_K()
    nulls = {t: [] for t in TARGETS}
    for f in sorted((DER / "null").glob("V*.npz")):
        if ".tmp" in f.name:
            continue
        z = np.load(f)
        for t in TARGETS:
            nulls[t].append(z[t])
    sh = [r for f in DER.glob("shuffle.part*.jsonl") for r in jl(f)]
    out = {"t": now(), "issues_read": len(read_ids()), "issues_missing": missing, "family": fam,
           "null_issues": len(nulls["B3"]), "thresholds": {}, "power": {}}
    for t in TARGETS:
        rz = np.concatenate(nulls[t])
        g = NS.gpd_threshold(rz, fam[t]["K"])
        s = [x for r in sh if r["target"] == t for conv in CONVS for x in r.get(conv, [])]
        shmax = max(s) if s else None
        if len({r["id"] for r in sh if r["target"] == t}) < len(read_ids()):
            sys.exit(f"shuffle check incomplete for {t}")
        thr = max(g["T_up95"], g["max"], shmax if shmax is not None else -9)
        out["thresholds"][t] = {"threshold": round(float(thr), 3), "gpd": g, "null_max": g["max"],
                                "null_candidates": int(len(rz)), "shuffle_max": shmax,
                                "shuffle_units_at_or_above_gpd": sum(1 for x in s if x >= g["T_up95"]),
                                "shuffle_units": len(s)}
        nat = [r for f in DER.glob(f"natural_{t}.part*.jsonl") for r in jl(f)]
        prj = [r for f in DER.glob(f"proj_{t}.part*.jsonl") for r in jl(f)]
        pw = {"natural": power_at(nat, "new", thr) if nat else None, "synthetic": power_at(prj, None, thr) if prj else None}
        if t == "B3":
            pw["natural_at_7.34"] = power_at(nat, "new", 7.34) if nat else None
            pw["synthetic_at_7.34"] = power_at(prj, None, 7.34) if prj else None
        ps = [x["power"] for x in (pw["natural"], pw["synthetic"]) if x]
        pw["band_power"] = min(ps) if ps else None
        pw["band_if_no_find"] = band(pw["band_power"])
        out["power"][t] = pw
    out["module_sha256"] = __import__("hashlib").sha256(Path(__file__).read_bytes()).hexdigest()
    jdump(out, FROZEN, indent=1)
    print(json.dumps({t: (out["thresholds"][t]["threshold"], out["power"][t]["band_power"], out["power"][t]["band_if_no_find"])
                      for t in TARGETS}, indent=1))


# =========================================================================== real pass, A2
def cmd_scan(args):
    """Each real cipher over every unit, both conventions (resumable; --part i/n). Needs frozen.json,
    committed."""
    V = _V()
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    if not FROZEN.exists():
        sys.exit("not frozen")
    fz = json.loads(FROZEN.read_text())
    part, nparts = (int(x) for x in args.part.split("/"))
    T = V.targets()
    ids = [r["id"] for r in family()]
    outp = DER / "scan" / f"real.part{part}.jsonl"
    outp.parent.mkdir(parents=True, exist_ok=True)
    done = {(r["id"], r["target"], r["conv"]) for r in jl(outp)}
    for t in TARGETS:
        thr = fz["thresholds"][t]["threshold"]
        cp = NP.OCRCipher(T[t])
        for k, tid in enumerate(ids):
            if k % nparts != part:
                continue
            for conv in CONVS:
                if (tid, t, conv) in done:
                    continue
                if STOP.exists():
                    log("scan: STOP")
                    return
                W = W_of(tid, conv)
                rec = {"id": tid, "target": t, "conv": conv, "units": []}
                for u, (a, n) in enumerate(V.munits(len(W), cp.maxc)):
                    U = M2.unit_slice(W, a, n, cp.maxc)
                    r = NP.issue_scan(U, cp)
                    j = int(np.argmax(r["rz"]))
                    dec = NP.decode_profile(U, cp, int(r["starts"][j]), r["profs"][j])
                    rec["units"].append({"unit": u, "first_start": a + 1, "n_starts": n, "n_cand": int(len(r["rz"])),
                                         "rz_max": round(float(r["rz"][j]), 3), "z_ref": round(float(r["z_ref"][j]), 3),
                                         "window_start": a + int(r["starts"][j]) + 1, "slips": float(r["out"][j, 1]),
                                         "hit": bool(r["rz"][j] >= thr), "decode": V._lt(dec)[:200]})
                with outp.open("a") as fo:
                    fo.write(json.dumps(rec) + "\n")
        log(f"scan {t} part {part} done")


def cmd_a2(args):
    """M8.44's cmd_a2 for every unit maximum at or above its frozen threshold."""
    V = _V()
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    from beale.scan_triage import zshuf
    T = V.targets()
    rng = np.random.default_rng(2)
    res = []
    for f in sorted((DER / "scan").glob("real.part*.jsonl")):
        for rec in jl(f):
            for u in rec["units"]:
                if not u["hit"]:
                    continue
                c = T[rec["target"]]
                W = W_of(rec["id"], rec["conv"])
                U = M2.unit_slice(W, u["first_start"] - 1, u["n_starts"], int(c.max()))
                s = u["window_start"] - u["first_start"]
                half, zs = len(c) // 2, []
                for fit, test in ((c[:half], c[half:]), (c[half:], c[:half])):
                    cpf = NP.OCRCipher(fit)
                    _, profs = NP.ocr_refine_batch(U, cpf, [s])
                    near = np.abs(test[:, None] - cpf.unum[None, :]).argmin(1)
                    idx = s + test - 1 + profs[0][near]
                    idx = idx[(idx >= 0) & (idx < len(U))]
                    zs.append(round(float(zshuf(U[idx], rng)), 2))
                res.append({"id": rec["id"], "target": rec["target"], "conv": rec["conv"], **u, "a2_z": zs,
                            "a2_pass": all(z >= 3.0 for z in zs)})
                log(f"a2 {rec['id']} {rec['target']} {rec['conv']} rz {u['rz_max']}: {zs}")
    jdump(res, DER / "a2.json", indent=1)


def cmd_status(args):
    fam = family()
    rd = set(read_ids())
    fetched = fetched_rows()
    print(json.dumps({"issues": len(fam), "read": len(rd), "read_tier_pilot": sum(1 for r in fam if r["id"] in rd and r["tier"] == "pilot"),
                      "fetched": len(fetched), "fetched_bytes": sum(int(r["size_bytes"]) for r in fetched.values()),
                      "null_issues": len(list((DER / "null").glob("V*.npz"))) if (DER / "null").exists() else 0,
                      "frozen": FROZEN.exists()}, indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in ("rects", "layout_text", "layout_measure", "pilot_into_family", "measure_ref", "a2", "status"):
        sp.add_parser(name)
    for name in ("project", "natural"):
        p = sp.add_parser(name)
        p.add_argument("--target", required=True, choices=TARGETS)
        p.add_argument("--part", default="0/1")
    for name in ("null", "shuffle", "scan"):
        p = sp.add_parser(name)
        p.add_argument("--part", default="0/1")
    p = sp.add_parser("freeze")
    p.add_argument("--allow-missing", action="store_true")
    for name in ("extract", "issue_text"):
        p = sp.add_parser(name)
        p.add_argument("issue")
    a = ap.parse_args(argv)
    globals()["cmd_" + a.cmd](a)


if __name__ == "__main__":
    main()
