"""M8.83 (H301), phase 2: a fresh tesseract OCR of 22 Alexandria and Petersburg newspaper issues of
1801-1810, read in column order; its word-count error measured against the reference texts the
issues reprint; natural B3 and B1 part 2 power projected with M8.44's synthetic arm at that error.

A pilot: it measures and projects. It scores no real cipher. Pre-registration: results/news_reocr.md
and data/derived/news_reocr/preregistration.json (commit 1228715, before any OCR).

The JP2 zips and everything read from them are untrusted: run every command with -I. tesseract is
run from the shell (beale/m883_ocr.sh), never from here.

    .venv/bin/python -I beale/m883_news_reocr.py extract
    beale/m883_ocr.sh                                     # tesseract, 2 pages at a time
    .venv/bin/python -I beale/m883_news_reocr.py parse
    .venv/bin/python -I beale/m883_news_reocr.py text
    .venv/bin/python -I beale/m883_news_reocr.py measure
    .venv/bin/python -I beale/m883_news_reocr.py handcheck          # crops + aligned words for the eye
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m883_news_reocr.py project --arm <name> --part i/n
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m883_news_reocr.py natural --part i/n
    .venv/bin/python -I beale/m883_news_reocr.py report

Imports (never edits) M8.44 (beale/m844_virginia_imprints.py), M8.53 (beale/m853_news_columns.py),
M8.8's matcher (beale/newspapers.py, beale/m836b_ocr_tolerant.py).
Writes data/derived/news_reocr/ and results/news_reocr.{md,json}.
"""
import argparse
import csv
import gzip
import json
import re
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

DER = ROOT / "data/derived/news_reocr"
IMG = DER / "img"
HOCR = DER / "hocr"
LINES = DER / "lines"
TEXT = DER / "text"
LOG = DER / "run.log"
STOP = DER / "STOP"
MAN = ROOT / "data/raw/news_reocr.manifest.tsv"
PLANNED = ROOT / "data/raw/news_reocr.planned_manifest.tsv"
RES_MD = ROOT / "results/news_reocr.md"
RES_JSON = ROOT / "results/news_reocr.json"
PREREG = DER / "preregistration.json"

SEED = 883
MAX_MEMBER = 200_000_000
READERS = ("tess_cols", "tess_plain")
T_B3, T_B3_ALSO, T_B1P2 = 7.34, (6.52, 8.385), 7.77
GATE = 0.50
PETERSBURG = ("V3244", "V3246")
ARM_IDS = {"calib_archive": 1, "b3_point": 2, "b3_lo": 3, "b3_hi": 4, "b1p2_point": 5, "b3_hand": 6, "curve": 100}


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def log(msg):
    DER.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:
        f.write(f"{now()} {msg}\n")
    print(msg, flush=True)


def jdump(obj, p, **kw):
    tmp = Path(str(p) + ".tmp")
    tmp.write_text(json.dumps(obj, **kw))
    tmp.replace(p)


def jl(p):
    p = Path(p)
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


def _C():
    from beale import m853_news_columns as C
    return C


def _V():
    from beale import m844_virginia_imprints as V
    return V


def issues():
    """Rows of the planned manifest (id, issue_id, paper, year, ...), with the verified local zip if any."""
    with PLANNED.open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    got = {}
    if MAN.exists():
        with MAN.open() as f:
            got = {r["issue_id"]: r for r in csv.DictReader(f, delimiter="\t")}
    for r in rows:
        r["zip"] = ROOT / got[r["issue_id"]]["local_path"] if r["issue_id"] in got else None
    return rows


def ref_ids():
    return [r["issue_id"] for r in issues() if r["issue_id"] not in PETERSBURG]


# =========================================================================== extract
_NAME = re.compile(r"^[A-Za-z0-9._-]+\.jp2$")


def cmd_extract(args):
    """Each verified zip -> its page images, img/<issue>/<name>.jp2. Members are accepted only if they
    are regular files ending .jp2 whose last path part is a plain name, at most MAX_MEMBER bytes."""
    for r in issues():
        if r["zip"] is None:
            continue
        out = IMG / r["issue_id"]
        if (out / ".done").exists():
            continue
        out.mkdir(parents=True, exist_ok=True)
        n, skipped = 0, []
        with zipfile.ZipFile(r["zip"]) as z:
            for m in z.infolist():
                if m.is_dir():
                    continue
                base = m.filename.rsplit("/", 1)[-1]
                mode = (m.external_attr >> 16) & 0o170000
                if not _NAME.match(base) or ".." in m.filename or m.filename.startswith("/") \
                        or (mode and mode != stat.S_IFREG) or m.file_size > MAX_MEMBER or m.filename.count("/") > 1:
                    skipped.append(m.filename)
                    continue
                dst = out / base
                with z.open(m) as src, open(dst, "wb") as fo:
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
        log(f"extract {r['issue_id']}: {n} pages, {len(skipped)} members skipped {skipped[:3]}")


# =========================================================================== parse, text
def parse_hocr_plain(p):
    C = _C()
    h = C._HOCR()
    h.feed(p.read_text(encoding="utf-8", errors="replace"))
    h.close()
    return h.pages


def cmd_parse(args):
    LINES.mkdir(parents=True, exist_ok=True)
    for r in issues():
        tid = r["issue_id"]
        out = LINES / f"{tid}.json.gz"
        im = IMG / tid
        if out.exists() or not (im / ".done").exists():
            continue
        jp2 = sorted(im.glob("*.jp2"))
        hs = [HOCR / tid / (p.stem + ".hocr") for p in jp2]
        if not jp2 or not all(h.exists() and (HOCR / tid / (h.stem + ".ok")).exists() for h in hs):
            continue
        pages = []
        for h in hs:
            pg = parse_hocr_plain(h)
            for p in pg:
                p["file"] = h.stem
            pages += pg
        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump(pages, f)
        log(f"parse {tid}: {len(pages)} pages, {sum(len(ln['w']) for p in pages for ln in p['lines'])} words")


def load_pages(tid):
    with gzip.open(LINES / f"{tid}.json.gz", "rt", encoding="utf-8") as f:
        return json.load(f)


def issue_text(pages, reader):
    """M8.53's issue_text with tesseract's boxes: tess_cols = M8.53's frozen columns_fix reader,
    tess_plain = tesseract's own block order. -> (running text, info, lines with page and box)."""
    C = _C()
    from beale import period_units as PU
    lines, where, fix, S = [], [], None, None
    if reader == "tess_plain":
        for pi, p in enumerate(pages):
            ls = C.page_archive_text(p)
            lines += ls
            where += [(pi, None)] * len(ls)
    else:
        S = C.column_spacing([C.page_chains(p) for p in pages])
        for pi, p in enumerate(pages):
            ls, info = C.page_columns_text(p, S)
            bx = info.get("_boxes") or [None] * len(ls)
            lines += ls
            where += [(pi, b) for b in bx]
        lines, fix = C.repair_line_ends(lines)
    return PU.ocr_running_text("\n".join(lines)), {"spacing": S, "line_end_repairs": fix}, list(zip(lines, where))


def cmd_text(args):
    for rd in READERS:
        (TEXT / rd).mkdir(parents=True, exist_ok=True)
    for r in issues():
        tid = r["issue_id"]
        if not (LINES / f"{tid}.json.gz").exists():
            continue
        pages = None
        for rd in READERS:
            out = TEXT / rd / f"{tid}.txt"
            if out.exists():
                continue
            pages = pages or load_pages(tid)
            txt, info, lw = issue_text(pages, rd)
            out.write_text(txt, encoding="utf-8")
            if rd == "tess_cols":
                with gzip.open(TEXT / rd / f"{tid}.lines.json.gz", "wt", encoding="utf-8") as f:
                    json.dump([[ln, w[0], w[1]] for ln, w in lw], f)
            log(f"text {rd} {tid}: {len(txt.split())} tokens {info['line_end_repairs']}")


# =========================================================================== measure
def text_path(tid, reader):
    if reader in READERS:
        return TEXT / reader / f"{tid}.txt"
    return _C().TEXT / reader / f"{tid}.txt"          # M8.53's columns_fix / archive texts


def cmd_measure(args):
    """M8.53's cmd_order on tesseract's texts (and, for the record, recomputed on the archive's
    columns_fix text of the same issues, which must reproduce M8.53's stored windows)."""
    C, V = _C(), _V()
    from beale import newspapers_ocr as NO
    refs = C.m844_refs()
    ids = ref_ids()
    rt, index = V._news_index()
    lev, align = NO._align_kernels()
    for rd in READERS + ("columns_fix",):
        outp, winp = DER / f"order_{rd}.jsonl", DER / f"windows_{rd}.jsonl"
        done = {r["id"] for r in jl(outp)}
        with outp.open("a") as fo, winp.open("a") as fw:
            for tid in ids:
                tp = text_path(tid, rd)
                if tid in done or not tp.exists():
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
        log(f"measure {rd}: {len(jl(outp))} issues")
    summarize()


def _title(group):
    return group[2:].split("/")[0]


def cmd_summarize(args):
    summarize()


def summarize():
    """Pooled, per title, per title-year and per issue rates for tesseract (tess_cols, tess_plain) and
    the archive (M8.53's stored columns_fix and archive-order windows), on the same issues; order
    figures; the hand check if scored. -> measure.json."""
    C = _C()
    readers = {"tess_cols": "tess_cols", "tess_plain": "tess_plain", "columns_fix": "columns_fix",
               "archive": "archive", "columns_fix_recomputed": "columns_fix_re"}
    W = {k: windows(v) for k, v in readers.items()}
    have = sorted({r["id"] for r in jl(DER / "order_tess_cols.jsonl")})
    W = {k: [r for r in v if r["id"] in set(have)] for k, v in W.items()}
    out = {"t": now(), "issues_measured": have, "pooled": {}, "pooled_ci": {}, "by_title": {}, "by_title_year": {},
           "by_issue": {}, "order": {}}
    for k, rows in W.items():
        pr = pooled_rate(rows)
        if not pr:
            continue
        out["pooled"][k] = pr
        out["pooled_ci"][k] = bootstrap_rate(rows)
        for key, fn in (("by_title", lambda r: _title(r["group"])), ("by_title_year", lambda r: r["group"][2:]),
                        ("by_issue", lambda r: r["id"])):
            g = defaultdict(list)
            for r in rows:
                g[fn(r)].append(r)
            out[key][k] = {a: (lambda p: {x: p[x] for x in ("r", "g", "words")} if p else None)(pooled_rate(b))
                           for a, b in sorted(g.items())}
    for rd in READERS + ("columns_fix",):
        rows = [r for r in jl(DER / f"order_{rd}.jsonl") if r["id"] in set(have)]
        if rows:
            out["order"][rd] = C.order_summary(rows)
    m853 = [r for r in jl(C.DER / "order_columns_fix.jsonl") if r["id"] in set(have)]
    out["order"]["columns_fix_m853_stored"] = C.order_summary(m853) if m853 else None
    hp = DER / "handcheck" / "hand_counts.json"
    if hp.exists():
        H = json.loads(hp.read_text())
        rows = H["windows"]
        pw = sum(x["printed_ref_words"] for x in rows)
        aw = sum(x["auto_words"] for x in rows)
        hc = {k: sum(x[k] for x in rows) for k in ("hand_tess_events", "hand_archive_events", "auto_tess_events", "ref_vs_print_words")}
        hand_r, auto_r = hc["hand_tess_events"] / pw, hc["auto_tess_events"] / aw
        out["hand_check"] = {"windows": len(rows), "printed_ref_words": pw, "auto_words": aw, **hc,
                             "hand_tess_rate": round(hand_r, 5), "hand_archive_rate": round(hc["hand_archive_events"] / pw, 5),
                             "auto_tess_rate_same_windows": round(auto_r, 5),
                             "ratio_hand_over_auto": round(hand_r / auto_r, 3) if auto_r else None}
        ratio = out["hand_check"]["ratio_hand_over_auto"]
        if ratio is not None and abs(ratio - 1) > 0.25:
            out["hand_scaled"] = {"r": round(out["pooled"]["tess_cols"]["r"] * ratio, 5), "ratio": ratio}
    jdump(out, DER / "measure.json", indent=1)
    p = out["pooled"]
    print(json.dumps({k: (v["r"], v["g"], v["words"], out["pooled_ci"][k]) for k, v in p.items()}, indent=1))


def windows(reader):
    ids = set(ref_ids())
    if reader in READERS or reader == "columns_fix_re":
        p = DER / f"windows_{'columns_fix' if reader == 'columns_fix_re' else reader}.jsonl"
    else:
        p = _C().DER / f"windows_{reader}.jsonl"
    return [r for r in jl(p) if r["id"] in ids]


def _events(r):
    return sum(r.get(f, 0) for f in ("split", "merge", "drop", "insert", "drop_run", "insert_run"))


def pooled_rate(rows):
    """-> (r, g, mix, words) in M8.44's form (mix: run words split evenly between drop and insert)."""
    C = _C()
    s = C.rate_summary(rows)
    if not s.get("aligned_words"):
        return None
    m = s["mix"]
    tot = sum(m.values())
    runs = m["drop_run"] + m["insert_run"]          # as M8.44's item_rate
    mix = {"split": m["split"] / tot, "merge": m["merge"] / tot,
           "drop": (m["drop"] + runs / 2) / tot, "insert": (m["insert"] + runs / 2) / tot}
    return {"r": s["event_rate"], "g": s["wrong_first_letter"], "mix": mix, "words": s["aligned_words"], "summary": s}


def bootstrap_rate(rows, n=2000, seed=SEED):
    V = _V()
    by = defaultdict(lambda: [0.0, 0.0])
    for r in rows:
        if V._good(r):
            by[r["id"]][0] += _events(r)
            by[r["id"]][1] += r["n_true"]
    ids = sorted(by)
    if not ids:
        return None
    E = np.array([by[i][0] for i in ids])
    N = np.array([by[i][1] for i in ids])
    rng = np.random.default_rng([seed, 1])
    k = rng.integers(0, len(ids), (n, len(ids)))
    rr = E[k].sum(1) / np.maximum(N[k].sum(1), 1)
    return [round(float(np.quantile(rr, 0.025)), 5), round(float(np.quantile(rr, 0.975)), 5)]


# =========================================================================== hand check
def handcheck_windows(k=10):
    """Ten good tesseract windows (at most one per issue), drawn by seed 883."""
    V = _V()
    rows = [r for r in windows("tess_cols") if V._good(r) and r["n_true"] == 50]
    by = defaultdict(list)
    for r in rows:
        by[r["id"]].append(r)
    rng = np.random.default_rng([SEED, 7])
    ids = sorted(by)
    pick = [ids[j] for j in rng.permutation(len(ids))[:k]]
    out = [by[t].pop(int(rng.integers(len(by[t])))) for t in pick]
    # Deviation (recorded in the report): only 5 issues have good windows, so the draw goes round the
    # issues again, in the same order, until k windows are drawn (at most two per issue here).
    while len(out) < k and any(by[t] for t in pick):
        for t in pick:
            if len(out) < k and by[t]:
                out.append(by[t].pop(int(rng.integers(len(by[t])))))
    return out


def _window_ocr_span(tid, reader, ref, rstart, rend):
    """OCR tokens aligned to reference words [rstart, rend) by M8.44's aligner on the issue's segment."""
    V = _V()
    from beale import newspapers_ocr as NO
    rt, index = V._news_index()
    lev, align = NO._align_kernels()
    otoks = NO.norm_tokens(text_path(tid, reader).read_text(encoding="utf-8"), False)
    fot = V._fold(otoks)
    best = None
    for rf, cl in NO.find_reprints(fot, index):
        if rf != ref:
            continue
        i0, j0 = cl[0]
        i1, j1 = cl[-1][0] + NO.NG, cl[-1][1] + NO.NG
        if j0 <= rstart and j1 >= rend:
            best = (i0, i1, j0, j1)
            break
    if best is None:
        return None, rt[ref][rstart:rend]
    i0, i1, j0, j1 = best
    R, lR = NO._codes(rt[ref][j0:j1])
    O, lO = NO._codes(otoks[i0:i1])
    ops, ri, oi = align(R, lR, O, lO)
    bs = [int(b) for op, a, b in zip(ops, ri, oi) if rstart - j0 <= a < rend - j0 and b >= 0]
    if not bs:
        return None, rt[ref][rstart:rend]
    return otoks[i0 + min(bs): i0 + max(bs) + 1], rt[ref][rstart:rend]


def cmd_handcheck(args):
    """For each drawn window: the reference words, tesseract's and the archive's aligned tokens, and a
    crop of the page around tesseract's lines that hold them -> handcheck/<n>_<id>.png and .json."""
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = 400_000_000
    out = DER / "handcheck"
    out.mkdir(exist_ok=True)
    picks = handcheck_windows()
    for n, w in enumerate(picks):
        tid = w["id"]
        rs = w["ref_start"] + 50 * w["win"]
        tess, reft = _window_ocr_span(tid, "tess_cols", w["ref"], rs, rs + 50)
        arch, _ = _window_ocr_span(tid, "columns_fix", w["ref"], rs, rs + 50)
        rec = {"n": n, "id": tid, "ref": w["ref"], "ref_words": [rs, rs + 50], "reference": " ".join(reft),
               "tesseract": " ".join(tess or []), "archive_columns_fix": " ".join(arch or []),
               "auto_tesseract_window": {k: v for k, v in w.items() if k not in ("id", "group", "ref")}}
        # locate on the page: tesseract lines that contain the window's tokens (first, middle, last)
        with gzip.open(TEXT / "tess_cols" / f"{tid}.lines.json.gz", "rt", encoding="utf-8") as f:
            lw = json.load(f)
        toks = [t for t in (tess or []) if len(t) >= 4]
        hitl = []
        norm = lambda s: re.sub(r"[^a-z]", "", s.lower())
        want = {norm(t) for t in toks}
        for li, (ln, pi, bx) in enumerate(lw):
            if bx and len(want & {norm(x) for x in ln.split()}) >= 2:
                hitl.append(li)
        if hitl:
            # the longest run of nearby lines
            groups, cur = [], [hitl[0]]
            for a in hitl[1:]:
                if a - cur[-1] <= 3:
                    cur.append(a)
                else:
                    groups.append(cur)
                    cur = [a]
            groups.append(cur)
            g = max(groups, key=len)
            pi = lw[g[0]][1]
            bxs = [b for li in range(g[0], g[-1] + 1) for b in (lw[li][2] or []) if lw[li][1] == pi]
            x0, y0 = min(b[0] for b in bxs), min(b[1] for b in bxs)
            x1, y1 = max(b[2] for b in bxs), max(b[3] for b in bxs)
            pages = load_pages(tid)
            img = IMG / tid / f"{pages[pi]['file']}.jp2"
            im = Image.open(img)
            pad = 40
            crop = im.crop((max(0, x0 - pad), max(0, y0 - pad), x1 + pad, y1 + pad))
            if crop.width > 1600:
                crop = crop.resize((1600, int(crop.height * 1600 / crop.width)))
            crop.convert("L").save(out / f"{n}_{tid}.png")
            rec["crop"] = {"page_file": img.name, "box": [x0, y0, x1, y1], "lines": [g[0], g[-1]]}
        jdump(rec, out / f"{n}_{tid}.json", indent=1)
        log(f"handcheck {n} {tid}: crop {'yes' if hitl else 'no'}")


# =========================================================================== projection (M8.44's synthetic arm)
def cmd_archive_rates(args):
    """The archive OCR's rates on the 20 issues, from M8.53's stored windows (no tesseract involved)."""
    out = {rd: {k: v for k, v in pooled_rate(windows(rd)).items()} for rd in ("columns_fix", "archive")}
    for rd in out:
        out[rd]["ci95"] = bootstrap_rate(windows(rd))
    jdump(out, DER / "archive_rates.json", indent=1)
    print(json.dumps({k: (v["r"], v["g"], v["words"], v["ci95"]) for k, v in out.items()}))


def arms():
    """Projection arms; rates from archive_rates.json and, once measured, measure.json."""
    a = json.loads((DER / "archive_rates.json").read_text())["columns_fix"]
    out = {"calib_archive": ("B3", a["r"], a["g"], a["mix"], 100)}
    if not (DER / "measure.json").exists():
        return out
    M = json.loads((DER / "measure.json").read_text())
    t = M["pooled"]["tess_cols"]
    lo, hi = M["pooled_ci"]["tess_cols"]
    out.update({
        "b3_point": ("B3", t["r"], t["g"], t["mix"], 200),
        "b3_lo": ("B3", lo, t["g"], t["mix"], 100),
        "b3_hi": ("B3", hi, t["g"], t["mix"], 100),
        "b1p2_point": ("B1_part2", t["r"], t["g"], t["mix"], 200),
    })
    for r in (0.005, 0.01, 0.015, 0.02, 0.03, 0.04, 0.06):
        out[f"curve_{r}"] = ("B3", r, t["g"], t["mix"], 60)
    if M.get("hand_scaled"):
        h = M["hand_scaled"]
        out["b3_hand"] = ("B3", h["r"], t["g"], t["mix"], 200)
    return out


def cmd_project(args):
    """M8.44's m_syn arm (cmd_controls), with the noise parameters replaced by fixed measured ones."""
    V = _V()
    from beale import drift_refine as D
    from beale import m836_period_targets as M1
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    A = arms()
    tgt, rr, gg, mix, N = A[args.arm]
    ai = ARM_IDS[args.arm.split("_0.")[0] if args.arm.startswith("curve_") else args.arm] + \
        (int(round(float(args.arm.split("_")[1]) * 1000)) if args.arm.startswith("curve_") else 0)
    part, nparts = (int(x) for x in args.part.split("/"))
    T = V.targets()
    c = T[tgt]
    n, nmax = len(c), int(c.max())
    wts = D.number_weights(c, nmax)
    members = [r for r in V.items() if r["kind"] == "news"]
    el = [r for r in members if r["n1"] >= nmax + V.MATCH_SLACK + 1700]
    P = V.pool(-6)
    PL = M1.plain_pool()
    outp = DER / f"proj_{args.arm}.part{part}.jsonl"
    done = {r["trial"] for f in DER.glob(f"proj_{args.arm}.part*.jsonl") for r in jl(f)}
    t0 = time.time()
    with outp.open("a") as fo:
        for trial in range(N):
            if trial % nparts != part or trial in done:
                continue
            if STOP.exists():
                log("project: STOP")
                return
            rng = np.random.default_rng([SEED, 3, ai, trial])
            for _ in range(20):          # as M8.44: draw again when a draw does not fit
                r = V._pick_item(el, [x["n1"] - nmax for x in el], rng)
                W0 = V.W_of(r["id"], "hs1")
                us = V.munits(len(W0), nmax)
                while True:
                    ih = int(rng.integers(len(P)))
                    Ar = P.arrays(ih)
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
                fo.write(json.dumps({"trial": trial, "arm": args.arm, "target": tgt, "id": r["id"], "r": rr, "g": gg, **m}) + "\n")
                fo.flush()
                break
            if trial % 10 == part:
                log(f"project {args.arm} trial {trial} part {part} {time.time() - t0:.0f}s")


def cmd_natural(args):
    """M8.53's held-out natural trials in V1096 and V1365 (same seeds, same ciphers), searched in
    tesseract's column-order text."""
    C, V = _C(), _V()
    from beale import drift_refine as D
    from beale import m836_period_targets as M1
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    part, nparts = (int(x) for x in args.part.split("/"))
    stored = {r["trial"]: r for f in C.DER.glob("natural_held.part*.jsonl") for r in jl(f)}
    want = sorted(t for t, r in stored.items() if r["id"] in ("V1096", "V1365"))
    T = C.b3()
    n, nmax = len(T), int(T.max())
    wts = D.number_weights(T, nmax)
    occ, rt = C.natural_candidates("held")
    PL = M1.plain_pool()
    outp = DER / f"natural.part{part}.jsonl"
    done = {r["trial"] for f in DER.glob("natural.part*.jsonl") for r in jl(f)}
    Ws = {}
    with outp.open("a") as fo:
        for trial in want:
            if trial % nparts != part or trial in done:
                continue
            rng = np.random.default_rng([C.SEED, 2, 0, trial])
            tid, ref, ok = occ[int(rng.integers(len(occ)))]
            j0 = ok[int(rng.integers(len(ok)))]
            assert tid == stored[trial]["id"] and j0 == stored[trial]["ref_start"], trial
            kinit = np.array([ord(w[0]) - 97 if w else 23 for w in rt[ref][j0:j0 + nmax + 400]], np.int64)
            nums, words, _ = D.slipped_numbering(nmax, D.DOI_SLIP_RATE, rng)
            if words.max() >= len(kinit):
                continue
            pl = M1.draw_plain(PL, n, rng)
            cs = D.encode(pl, kinit, nums, words, wts, rng)
            if tid not in Ws:
                Ws[tid] = np.ascontiguousarray(NP.token_arrays(text_path(tid, "tess_cols").read_text(encoding="utf-8"))[0], np.int64)
            W = Ws[tid]
            best = None
            for a, nn in V.munits(len(W), nmax):
                m = M2._key_stats(M2.unit_slice(W, a, nn, nmax), NP.OCRCipher(cs), pl)
                if best is None or (m["rz_key"] or -9) > (best["rz_key"] or -9):
                    best = m
            fo.write(json.dumps({"trial": trial, "id": tid, "ref_start": j0, "tess_cols": best,
                                 "m853_columns_fix": stored[trial]["columns_fix"]}) + "\n")
            fo.flush()
            log(f"natural trial {trial} {tid}: rz_key {best['rz_key']} (M8.53 {stored[trial]['columns_fix']['rz_key']})")


def wilson(k, n):
    return _V().wilson(k, n)


def proj_summary():
    """Found / trials per projection arm at the pre-registered thresholds."""
    out = {}
    for arm in sorted(arms()):
        rows = [r for f in DER.glob(f"proj_{arm}.part*.jsonl") for r in jl(f)]
        if not rows:
            continue
        tgt = rows[0]["target"]
        ths = (T_B3,) + T_B3_ALSO if tgt == "B3" else (T_B1P2, 7.0)
        rz = [r["rz_key"] for r in rows]
        cell = {}
        for t in ths:
            k = sum(1 for x in rz if x is not None and x >= t)
            cell[str(t)] = {"found": k, "trials": len(rz), "power": round(k / len(rz), 3), "ci95": wilson(k, len(rz))}
        out[arm] = {"target": tgt, "r": rows[0]["r"], "g": rows[0]["g"], "trials": len(rows), "at": cell,
                    "key_recovered_at_any_rz": sum(1 for x in rz if x is not None),
                    "median_rz_recovered": round(float(np.median([x for x in rz if x is not None])), 3)
                    if any(x is not None for x in rz) else None}
    return out


def natural_summary():
    rows = [r for f in DER.glob("natural.part*.jsonl") for r in jl(f)]
    out = {"trials": len(rows)}
    for k in ("tess_cols", "m853_columns_fix"):
        rz = [r[k]["rz_key"] for r in rows]
        out[k] = {str(t): sum(1 for x in rz if x is not None and x >= t) for t in (T_B3,) + T_B3_ALSO}
        out[k]["recovered_at_any_rz"] = sum(1 for x in rz if x is not None)
        out[k]["median_rz_recovered"] = round(float(np.median([x for x in rz if x is not None])), 3) \
            if any(x is not None for x in rz) else None
    return out


def lexicon_share(text):
    C = _C()
    L = C.lexicon()
    toks = [re.sub(r"[^A-Za-z]", "", t) for t in text.split()]
    toks = [t for t in toks if len(t) >= 3]
    return round(sum(1 for t in toks if C._is_word(t, L)) / max(1, len(toks)), 4), len(toks)


def cmd_report(args):
    """results/news_reocr.json from the stored pieces (the Markdown is written by hand from it)."""
    M = json.loads((DER / "measure.json").read_text())
    P = proj_summary()
    gate = P.get("b3_point", {}).get("at", {}).get(str(T_B3), {}).get("power")
    lex = {}
    V = _V()
    for r in issues():
        tid = r["issue_id"]
        tp = text_path(tid, "tess_cols")
        if not tp.exists():
            continue
        raw = V.RAW / r["ia_identifier"] / f"{r['ia_identifier']}_djvu.txt"
        lex[tid] = {"paper": r["paper"], "year": r["year"], "tess_cols": lexicon_share(tp.read_text(encoding="utf-8")),
                    "archive_plain_layer": lexicon_share(raw.read_text(errors="replace")) if raw.exists() else None}
    out = {"workstream": "M8.83 (H301) phase 2", "t": now(), "preregistration": json.loads(PREREG.read_text()),
           "measure": {k: M[k] for k in M if k not in ("t",)}, "projection": P, "natural_check": natural_summary(),
           "dictionary_share": lex,
           "gate": {"statistic": f"projected B3 power at rz >= {T_B3}", "value": gate, "needed": GATE,
                    "met": gate is not None and gate >= GATE}}
    jdump(out, RES_JSON, indent=1)
    print(json.dumps({"gate": out["gate"], "projection": {k: (v["r"], v["at"]) for k, v in P.items()},
                      "natural": out["natural_check"]}, indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in ("extract", "parse", "text", "measure", "archive_rates", "handcheck", "summarize", "report"):
        sp.add_parser(name)
    p = sp.add_parser("project")
    p.add_argument("--arm", required=True)
    p.add_argument("--part", default="0/1")
    p = sp.add_parser("natural")
    p.add_argument("--part", default="0/1")
    a = ap.parse_args(argv)
    fn = globals()["cmd_" + a.cmd] if a.cmd != "report" else globals().get("cmd_report")
    fn(a)


if __name__ == "__main__":
    main()
