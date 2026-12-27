"""M8.53 (H271), stage A: the Alexandria and Petersburg newspaper issues read in printed column order.

The Internet Archive's chOCR files (hOCR with word and character boxes, one per issue) give every
OCR line its box on the page. This module rebuilds the reading order from those boxes: columns from
the gutters between line boxes, columns left to right, lines top to bottom, pages in order, line-end
hyphens joined. Stage A scores NO real cipher: it measures, on a held-out half of the 135 issues that
reprint a reference text (tier pilot), how well the rebuilt text follows the reference, and the
OCR-tolerant matcher's power for a planted B3-shaped key against a provisional null.

The hOCR files are untrusted input: parsed with html.parser from the standard library (no DTD, no
external entities, no network), and every process that reads them runs with -I.

    .venv/bin/python -I beale/m853_news_columns.py split
    .venv/bin/python -I beale/m853_news_columns.py parse   [--part i/n]
    .venv/bin/python -I beale/m853_news_columns.py text    --reader columns|archive
    .venv/bin/python -I beale/m853_news_columns.py order   --reader ... --half dev|held|all
    .venv/bin/python -I beale/m853_news_columns.py null    [--part i/n]
    .venv/bin/python -I beale/m853_news_columns.py natural --reader ... --half held [--part i/n]
    .venv/bin/python -I beale/m853_news_columns.py report

Reference texts, reprint detection, the alignment and the natural-control design are M8.44's
(beale/m844_virginia_imprints.py, imported, never edited); the matcher is M8.8's (beale/newspapers.py
through beale/newspapers_scan.py and beale/m836b_ocr_tolerant.py).
"""
import argparse
import csv
import gzip
import json
import re
import sys
import time
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DER = ROOT / "data/derived/news_columns"
RAW = ROOT / "data/raw/ia_va_news_chocr"
MANIFEST = ROOT / "data/raw/ia_va_news_chocr.planned_manifest.tsv"
FETCHED = ROOT / "data/raw/ia_va_news_chocr.fetched.tsv"
RES_MD = ROOT / "results/news_columns.md"
RES_JSON = ROOT / "results/news_columns.json"
LINES = DER / "lines"
TEXT = DER / "text"
LOG = DER / "run.log"
STOP = DER / "STOP"

SEED = 853
ALPHA = 0.01
TIER = "pilot"            # stage A reads this tier only
GATE = 0.50               # held-out natural B3 power needed for stage B
N_ISSUES_FAMILY = 2213    # issues stage B would scan (the manifest's two tiers)
LINE_CLASSES = ("ocr_line", "ocr_caption", "ocr_header", "ocr_textfloat")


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
    tmp.write_text(json.dumps(obj, default=lambda o: o.item() if hasattr(o, "item") else str(o), **kw))
    tmp.replace(p)


def jload(p):
    return json.loads(Path(p).read_text())


def jl(p):
    p = Path(p)
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


# =========================================================================== items and the split
def pilot_items():
    """Tier pilot rows of the manifest that the fetch log marks verified and whose file and .ok
    marker exist: [{id, ident, title, year, path}], sorted by id."""
    ok = {}
    for r in csv.DictReader(FETCHED.open(encoding="utf-8"), delimiter="\t"):
        if r["note"].strip() == "verified" and r["tier"] == TIER:
            ok[r["id"]] = ROOT / r["local_path"]
    out = []
    for r in csv.DictReader(MANIFEST.open(encoding="utf-8"), delimiter="\t"):
        if r["tier"] != TIER or r["id"] not in ok:
            continue
        p = ok[r["id"]]
        if p.exists() and Path(str(p) + ".ok").exists():
            out.append({"id": r["id"], "ident": r["ia_identifier"], "title": r["title"], "year": r["year"], "path": str(p)})
    return sorted(out, key=lambda r: r["id"])


def cmd_split(args):
    """Seeded random split of the pilot issues into a development half and a held-out half."""
    p = DER / "split.json"
    if p.exists():
        print("split exists; not redrawn")
        return
    ids = [r["id"] for r in pilot_items()]
    rng = np.random.default_rng([SEED, 0])
    perm = [ids[i] for i in rng.permutation(len(ids))]
    n_dev = (len(ids) + 1) // 2
    jdump({"t": now(), "seed": [SEED, 0], "n": len(ids), "dev": sorted(perm[:n_dev]), "held": sorted(perm[n_dev:]),
           "rule": "numpy default_rng([853, 0]).permutation of the verified pilot ids in sorted order; the first "
                   "ceil(n/2) are the development half"}, p, indent=1)
    log(f"split: {len(ids)} pilot issues -> {n_dev} development, {len(ids) - n_dev} held out")


def split():
    return jload(DER / "split.json")


def half_ids(half):
    s = split()
    return {"dev": s["dev"], "held": s["held"], "all": sorted(s["dev"] + s["held"])}[half]


# =========================================================================== hOCR parsing
_BBOX = re.compile(r"bbox (-?\d+) (-?\d+) (-?\d+) (-?\d+)")
_CONF = re.compile(r"x_wconf (\d+)")
_SIZE = re.compile(r"x_size ([\d.]+)")
_CBOX = re.compile(r"x_bboxes (-?\d+) -?\d+ (-?\d+) -?\d+")


class _HOCR(HTMLParser):
    """Pages -> blocks (ocr_carea) -> lines -> words, with boxes, in document order. Standard library
    only; html.parser reads no DTD and resolves no external entity."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.pages = []
        self.stack = []          # one entry per open element: "page", "block", "line", "word" or ""
        self.block = -1
        self.line = None
        self.word = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = (a.get("class") or "").split()
        kind = ""
        title = a.get("title") or ""
        if "ocr_page" in cls:
            m = _BBOX.search(title)
            self.pages.append({"box": [int(x) for x in m.groups()] if m else None, "lines": [], "blocks": []})
            self.block = -1
            kind = "page"
        elif not self.pages:
            pass
        elif "ocr_carea" in cls:
            m = _BBOX.search(title)
            self.pages[-1]["blocks"].append([int(x) for x in m.groups()] if m else None)
            self.block = len(self.pages[-1]["blocks"]) - 1
            kind = "block"
        elif any(c in LINE_CLASSES for c in cls):
            m = _BBOX.search(title)
            s = _SIZE.search(title)
            self.line = {"k": next(c for c in cls if c in LINE_CLASSES)[4:], "b": self.block,
                         "box": [int(x) for x in m.groups()] if m else None,
                         "xs": round(float(s.group(1)), 1) if s else None, "w": []}
            kind = "line"
        elif "ocrx_word" in cls and self.line is not None:
            m = _BBOX.search(title)
            c = _CONF.search(title)
            self.word = {"box": [int(x) for x in m.groups()] if m else None, "c": int(c.group(1)) if c else -1, "t": [],
                         "cx": []}
            kind = "word"
        elif "ocrx_cinfo" in cls and self.word is not None:
            m = _CBOX.search(title)
            self.word["cx"].append((int(m.group(1)) + int(m.group(2))) // 2 if m else None)
            self.word["t"].append("")
            kind = "char"
        if tag not in ("br", "meta", "link", "img", "hr", "input"):
            self.stack.append(kind)

    def handle_startendtag(self, tag, attrs):
        return

    def handle_endtag(self, tag):
        if tag in ("br", "meta", "link", "img", "hr", "input") or not self.stack:
            return
        kind = self.stack.pop()
        if kind == "word" and self.word is not None:
            t = "".join(self.word["t"]).strip()
            if t and self.word["box"]:
                w = [t, *self.word["box"], self.word["c"]]
                cx, ps = self.word["cx"], self.word["t"]
                if len(cx) >= 2 and len(cx) == len(ps) and None not in cx and "".join(ps) == t:
                    w.append([[a, b] for a, b in zip(ps, cx)])      # characters with the middle of their boxes
                self.line["w"].append(w)
            self.word = None
        elif kind == "line" and self.line is not None:
            if self.line["w"] and self.line["box"]:
                self.pages[-1]["lines"].append(self.line)
            self.line = None
        elif kind == "block":
            self.block = -1

    def handle_data(self, data):
        if self.word is not None and data.strip():
            if self.stack and self.stack[-1] == "char" and self.word["t"]:
                self.word["t"][-1] += data.strip()
            else:
                self.word["t"].append(data.strip())


def parse_hocr(path):
    """One chOCR file -> [{box, blocks, lines: [{k, b, box, xs, w: [[text, x0, y0, x1, y1, conf, chars]]}]}];
    chars = [[character, middle x of its box]], present when the file gives a box for every character."""
    with gzip.open(path, "rt", encoding="utf-8", errors="replace") as f:
        p = _HOCR()
        while True:
            chunk = f.read(1 << 20)
            if not chunk:
                break
            p.feed(chunk)
        p.close()
    return p.pages


def cmd_parse(args):
    """Cache the page, block, line and word boxes of every pilot issue (resumable)."""
    part, nparts = (int(x) for x in args.part.split("/"))
    LINES.mkdir(parents=True, exist_ok=True)
    its = pilot_items()
    t0 = time.time()
    for k, it in enumerate(its):
        if k % nparts != part:
            continue
        out = LINES / f"{it['id']}.json.gz"
        if out.exists():
            continue
        if STOP.exists():
            log("parse: STOP")
            return
        pages = parse_hocr(it["path"])
        tmp = out.with_suffix(".tmp")
        with gzip.open(tmp, "wt", encoding="utf-8") as f:
            json.dump(pages, f)
        tmp.replace(out)
        log(f"parse {it['id']} part {part}: {len(pages)} pages, {sum(len(p['lines']) for p in pages)} lines, "
            f"{sum(len(ln['w']) for p in pages for ln in p['lines'])} words, {time.time() - t0:.0f}s")


def load_pages(tid):
    with gzip.open(LINES / f"{tid}.json.gz", "rt", encoding="utf-8") as f:
        return json.load(f)


# =========================================================================== the column reader
# Every constant below was set on the development half only (see results/news_columns.md).
BIN = 4               # pixels per bin of the white-space profile
BAND_WORDS_H = 8.0    # a band is this many median word heights tall (about six printed lines)
RUN_MIN = 8           # narrowest white run (pixels) that can be a piece of a gutter
ANCHOR_MAX_H = 3.0    # widest such run, in median word heights
LINK_TOL = (12.0, 0.04)   # a run joins a chain if within 12 px + 0.04 x the vertical distance of its forecast
LINK_SKIP = 10        # bands a chain may skip (a headline or a table across the gutter)
CHAIN_MIN_SHARE = 0.30    # a strong chain holds this share of the page's bands that have text (and at least 4)
CHAIN_MIN_EXTENT = 0.40   # and spans this share of the height of the page's text
SPACING_RANGE = (0.12, 0.28)  # column spacing as a share of the page width (four to eight columns)
SPACING_TOL = 0.05    # a spacing between two gutters fits k columns if within this share of k spacings
GUTTER_MIN_SPACING = 0.55     # gutters closer than this share of the column spacing: the weaker one is dropped
SEARCH = 0.08         # a gutter the chains missed is looked for within this share of a spacing of its expected place
OFF_GRID = 0.12       # two strong gutters whose distance misses a whole number of spacings by more than this share
BEYOND_MIN = 5        # words lying beyond the next expected gutter that make the reader place it
CUT_MARGIN = 12       # a word box reaching this many pixels past a gutter on both sides is cut there, between characters
SAME_LINE = 0.5       # two line pieces of one column are one line if they overlap this much in height
FAR = 1e5


def _alnum(t):
    return sum(ch.isalnum() for ch in t)


def page_chains(page):
    """White-space chains of one page from its word boxes. The page is cut into horizontal bands about
    six lines tall; in each band the x-positions that no word covers form white runs; narrow runs that
    line up from band to band form a chain. A chain long enough is a strong chain: a gutter followed
    down the page, so that a skewed or bowed page is still cut along its gutters.
    -> {"strong": [(members, x at mid-height, slope, ys, xs)], geometry ...} or None for an empty page."""
    W = [w for ln in page["lines"] for w in ln["w"] if _alnum(w[0]) >= 2]
    if len(W) < 40 or not page["box"]:
        return None
    A = np.array([w[1:5] for w in W], float)
    mh = float(np.median(A[:, 3] - A[:, 1]))
    A = A[(A[:, 3] - A[:, 1] >= 0.4 * mh) & (A[:, 3] - A[:, 1] <= 2.5 * mh)]
    hb = BAND_WORDS_H * mh
    yc = (A[:, 1] + A[:, 3]) / 2
    y_lo, y_hi = float(np.percentile(yc, 0.5)), float(np.percentile(yc, 99.5))
    nb = max(1, int(np.ceil((y_hi - y_lo) / hb)))
    band = np.clip(((yc - y_lo) // hb).astype(int), 0, nb - 1)
    width = int(page["box"][2]) // BIN + 2
    anchors, text_bands = [], 0
    for b in range(nb):
        S = A[band == b]
        if len(S) < 6:
            continue
        text_bands += 1
        occ = np.zeros(width + 1, np.int32)
        np.add.at(occ, np.clip((S[:, 0] // BIN).astype(int), 0, width), 1)
        np.add.at(occ, np.clip(((S[:, 2] - 1) // BIN).astype(int) + 1, 0, width), -1)
        white = np.cumsum(occ)[:width] == 0
        x_lo, x_hi = int(S[:, 0].min() // BIN), int(S[:, 2].max() // BIN)
        d = np.diff(np.concatenate([[0], white[x_lo:x_hi + 1].astype(np.int8), [0]]))
        for s, e in zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]):
            wpx = (e - s) * BIN
            if RUN_MIN <= wpx <= ANCHOR_MAX_H * mh:
                anchors.append((b, y_lo + (b + 0.5) * hb, (x_lo + (s + e) / 2.0) * BIN))
    chains = []
    for b, y, x in anchors:                           # anchors come band by band, top to bottom
        best, bd = None, None
        for c in chains:
            lb, ly, lx = c[-1]
            if lb == b or b - lb > LINK_SKIP:
                continue
            slope = (c[-1][2] - c[0][2]) / (c[-1][1] - c[0][1]) if len(c) >= 3 else 0.0
            dist = abs(x - (lx + slope * (y - ly)))
            if dist <= LINK_TOL[0] + LINK_TOL[1] * (y - ly) and (bd is None or dist < bd):
                best, bd = c, dist
        if best is None:
            chains.append([(b, y, x)])
        else:
            best.append((b, y, x))
    y_mid = (y_lo + y_hi) / 2
    strong = []
    for c in chains:
        if len(c) < max(4, CHAIN_MIN_SHARE * text_bands) or c[-1][1] - c[0][1] < CHAIN_MIN_EXTENT * (y_hi - y_lo):
            continue
        ys, xs = np.array([m[1] for m in c]), np.array([m[2] for m in c])
        b1, a1 = np.polyfit(ys, xs, 1)
        keep = np.abs(xs - (a1 + b1 * ys)) <= 60
        if 3 <= keep.sum() < len(ys):
            ys, xs = ys[keep], xs[keep]
            b1, a1 = np.polyfit(ys, xs, 1)
        strong.append((len(c), float(a1 + b1 * y_mid), float(b1), ys, xs))
    strong.sort(key=lambda f: -f[0])
    return {"strong": strong, "A": A, "y_lo": y_lo, "y_hi": y_hi, "y_mid": y_mid, "mh": mh, "text_bands": text_bands,
            "n_chains": len(chains), "pw": float(page["box"][2])}


def _fits(d, s):
    k = int(round(d / s))
    return k if k >= 1 and abs(d - k * s) <= SPACING_TOL * k * s else 0


def column_spacing(chain_pages):
    """Column spacing (gutter to gutter) of one issue, from the strong chains of all its pages: the
    spacing s, between 12% and 28% of the page width, that explains the most distances between
    neighboring strong chains as k columns (each counted 1/k, so that half a column never wins).
    None when no page has two strong chains."""
    ds, pw = [], []
    for cp in chain_pages:
        if not cp:
            continue
        pw.append(cp["pw"])
        xs = sorted(f[1] for f in cp["strong"])
        ds += [b - a for a, b in zip(xs, xs[1:]) if b - a >= 0.08 * cp["pw"]]
    if not ds:
        return None
    P = float(np.median(pw))
    best, bs = None, 0.0
    for s in np.arange(SPACING_RANGE[0] * P, SPACING_RANGE[1] * P, 8.0):
        sc = sum(1.0 / k for k in (_fits(d, s) for d in ds) if k)
        if sc > bs + 1e-9:
            best, bs = s, sc
    if best is None:
        return None
    one = [d / _fits(d, best) for d in ds if _fits(d, best)]
    return float(np.median(one))


def _curve(ys, xs, slope):
    """A gutter as points for np.interp, continued beyond its ends along its slope."""
    return (np.concatenate([[ys[0] - FAR], ys, [ys[-1] + FAR]]),
            np.concatenate([[xs[0] - FAR * slope], xs, [xs[-1] + FAR * slope]]))


def _best_cut(A, base_y, base_x, S):
    """A gutter the chains missed: the curve (base_y, base_x) is moved sideways, within SEARCH x S, to
    where the fewest word boxes straddle it; among equally good places the one nearest the expected
    place, at the middle of its white strip. -> (curve, straddling words)."""
    yc = (A[:, 1] + A[:, 3]) / 2
    bx = np.interp(yc, base_y, base_x)
    half = int(SEARCH * S // BIN)
    n = 2 * half + 1
    diff = np.zeros(n + 1, np.int32)
    lo = np.clip(np.floor((A[:, 0] - bx) / BIN).astype(int) + 1 + half, 0, n)     # first bin strictly inside the word
    hi = np.clip(np.ceil((A[:, 2] - bx) / BIN).astype(int) + half, 0, n)          # one past the last such bin
    ok = hi > lo
    np.add.at(diff, lo[ok], 1)
    np.add.at(diff, hi[ok], -1)
    cnt = np.cumsum(diff)[:n]
    m = int(cnt.min())
    idx = np.nonzero(cnt == m)[0]
    runs = np.split(idx, np.nonzero(np.diff(idx) > 1)[0] + 1)
    r = min(runs, key=lambda r_: min(abs(int(r_[0]) - half), abs(int(r_[-1]) - half)) if not (r_[0] <= half <= r_[-1]) else -1)
    delta = ((int(r[0]) + int(r[-1])) / 2.0 - half) * BIN
    return (base_y, base_x + delta), m


def page_gutters(page, S, cp=None):
    """Gutters of one page, left to right, given the issue's column spacing S: strong chains at least
    0.55 S apart; where two neighbors lie k >= 2 spacings apart, or words lie beyond the place of the
    next gutter outside the outermost one (a further column, or the edge of the facing page), the
    missing gutters are placed by _best_cut. -> ([curve], slope, info)."""
    cp = cp or page_chains(page)
    info = {"gutters": 0, "strong": 0, "added": 0}
    if not cp or not S:
        return [], 0.0, info
    A = cp["A"]
    acc = []
    for f in cp["strong"]:
        if all(abs(f[1] - g[1]) >= GUTTER_MIN_SPACING * S for g in acc):
            acc.append(f)
    acc.sort(key=lambda f: f[1])
    info.update(strong=len(acc), text_bands=cp["text_bands"], members=[int(f[0]) for f in acc])
    if not acc:
        return [], 0.0, info
    slope = float(np.median([f[2] for f in acc]))
    gut = [_curve(f[3], f[4], f[2]) for f in acc]
    xm = [f[1] for f in acc]
    grid = np.concatenate([[cp["y_lo"] - FAR], np.linspace(cp["y_lo"], cp["y_hi"], 24), [cp["y_hi"] + FAR]])
    out, straddle = [gut[0]], []
    for i in range(1, len(gut)):                       # between two strong gutters
        frac = (xm[i] - xm[i - 1]) / S
        k = int(round(frac))
        bases = []
        if abs(frac - k) <= OFF_GRID or 1 < i < len(gut) - 1 or len(gut) == 2:
            for j in range(1, k):                      # k columns apart: k - 1 gutters at equal steps
                t = j / k
                bases.append((1 - t) * np.interp(grid, *gut[i - 1]) + t * np.interp(grid, *gut[i]))
        else:
            # the outermost strong chain is off the grid (white inside the edge of the facing page):
            # whole spacings are counted from the inner gutter, and the remainder is a strip of its own
            inner, side = (gut[i - 1], 1) if i == len(gut) - 1 else (gut[i], -1)
            steps = [m_ for m_ in range(1, int(frac) + 1) if frac - m_ >= OFF_GRID]
            bases = sorted((np.interp(grid, *inner) + side * m_ * S for m_ in steps), key=lambda b_: b_[1])
        for bx in bases:
            c, m = _best_cut(A, grid, bx, S)
            out.append(c)
            straddle.append(m)
        out.append(gut[i])
    yc, xc = (A[:, 1] + A[:, 3]) / 2, (A[:, 0] + A[:, 2]) / 2
    for side in (-1, 1):                               # outward, while words lie beyond the next expected gutter:
        for _ in range(8):                             # a further column, or the edge of the facing page
            g = out[0] if side < 0 else out[-1]
            lim = np.interp(yc, *g) + side * (1 + SEARCH) * S
            if int((xc < lim).sum() if side < 0 else (xc > lim).sum()) < BEYOND_MIN:
                break
            c, m = _best_cut(A, grid, np.interp(grid, *g) + side * S, S)
            straddle.append(m)
            out = [c] + out if side < 0 else out + [c]
    info.update(gutters=len(out), added=len(out) - len(acc), straddling_words_at_added=straddle, slope=round(slope, 5),
                x_mid=[round(float(np.interp(cp["y_mid"], *g))) for g in out])
    return out, slope, info


def page_columns_text(page, S):
    """One page in column order -> (list of text lines, info). Words are assigned to the column
    between two gutters by the middle of their box; what lies beyond the outermost column (the edge
    of the facing page, the binding) is cut off by a gutter of its own and read as a column, so that
    it cannot mix into the lines of a real column. Inside a
    column the pieces of the OCR's lines are ordered top to bottom after the page's skew is taken
    out; pieces that share a height are one line, read left to right."""
    gut, slope, info = page_gutters(page, S)
    words, n_cut = [], 0
    for li, ln in enumerate(page["lines"]):
        for w in ln["w"]:
            parts = [w]
            if gut and len(w) > 6 and w[3] - w[1] > 2 * CUT_MARGIN:
                # a word box that straddles a gutter is two words run together: cut between its characters
                gx = sorted(float(np.interp((w[2] + w[4]) / 2, *g)) for g in gut)
                gx = [x for x in gx if w[1] + CUT_MARGIN < x < w[3] - CUT_MARGIN]
                if gx:
                    groups = [[] for _ in range(len(gx) + 1)]
                    for ch, cx in w[6]:
                        groups[sum(cx >= x for x in gx)].append((ch, cx))
                    for i in range(1, len(groups)):          # a hyphen or stop that hangs into the gutter stays with its word
                        while groups[i] and groups[i - 1] and groups[i][0][0] in "-.,;:'\u2014\u2019":
                            groups[i - 1].append(groups[i].pop(0))
                    edges = [w[1]] + gx + [w[3]]
                    cut = [["".join(c for c, _ in g_), edges[i], w[2], edges[i + 1], w[4]] for i, g_ in enumerate(groups)]
                    if all(_alnum(q[0]) >= 2 for q in cut):  # two real words run together; anything less is left whole
                        parts = cut
                        n_cut += 1
            for q in parts:
                words.append((li, q[0], q[1], q[2], q[3], q[4]))
    info["words_cut_at_a_gutter"] = n_cut
    if not words:
        return [], info
    X = np.array([(w[2] + w[4]) / 2 for w in words], float)
    Y = np.array([(w[3] + w[5]) / 2 for w in words], float)
    bounds = [np.interp(Y, *g) for g in gut]
    col = np.zeros(len(words), int)
    for bx in bounds:
        col += (X >= bx).astype(int)
    lean = slope * (X - X.mean())                 # a gutter leaning dx/dy = slope means lines leaning dy/dx = -slope
    Yd = Y + lean
    Y0 = np.array([w[3] for w in words], float) + lean
    Y1 = np.array([w[5] for w in words], float) + lean
    pieces = defaultdict(list)
    for k, w in enumerate(words):
        pieces[(int(col[k]), w[0])].append(k)
    lines_out, line_col, boxes, ncol = [], [], [], len(bounds) + 1
    info["words_per_column"] = [int((col == c).sum()) for c in range(ncol)]
    by_col = defaultdict(list)
    for (cc, li), ks in pieces.items():
        by_col[cc].append([float(np.median(Yd[ks])), float(np.median(Y0[ks])), float(np.median(Y1[ks])), ks])
    for c in range(ncol):
        merged = []
        for p in sorted(by_col.get(c, []), key=lambda p_: p_[0]):
            if merged:
                m = merged[-1]
                ov = min(m[2], p[2]) - max(m[1], p[1])
                if ov > 0 and ov >= SAME_LINE * min(m[2] - m[1], p[2] - p[1]):
                    m[3] = m[3] + p[3]
                    continue
            merged.append(p)
        for m in merged:
            toks = [words[k][1] for k in sorted(m[3], key=lambda k_: X[k_])]
            while toks and not _alnum(toks[0]):       # a column rule read as "|" or "!" beside a line would stop
                toks.pop(0)                           # the join of a word hyphenated at the end of a line
            while toks and not _alnum(toks[-1]) and toks[-1] not in ("-", "\u00ac"):
                toks.pop()
            if len(toks) >= 2 and toks[-1] in ("-", "\u00ac") and _alnum(toks[-2]):
                toks[-2:] = [toks[-2] + "-"]
            if toks:
                lines_out.append(" ".join(toks))
                line_col.append(c)
                boxes.append([[words[k][2], words[k][3], words[k][4], words[k][5]] for k in m[3]])
    info["_line_col"], info["_boxes"], info["_gut"] = line_col, boxes, gut
    return lines_out, info


def cmd_render(args):
    """Check by eye: draw pages from their word boxes (the page images are not part of the download).
    Each word is a box colored by its column, gutters are red lines, and every tenth line carries
    its number in the reading order. --pages "ID:page,ID:page"; PNG files under eye/, with the
    first and last lines of every column in a text file beside them."""
    from PIL import Image, ImageDraw
    out = DER / "eye"
    out.mkdir(parents=True, exist_ok=True)
    colors = [(31, 119, 180), (255, 127, 14), (44, 160, 44), (148, 103, 189), (140, 86, 75), (23, 190, 207), (127, 127, 127)]
    for spec in args.pages.split(","):
        tid, pi = spec.split(":")
        pages = load_pages(tid)
        S = column_spacing([page_chains(p) for p in pages])
        page = pages[int(pi)]
        lines, info = page_columns_text(page, S)
        pw, ph = page["box"][2], page["box"][3]
        sc = 1500.0 / pw
        im = Image.new("RGB", (1500, int(ph * sc) + 1), "white")
        d = ImageDraw.Draw(im)
        for n, (c, bx) in enumerate(zip(info["_line_col"], info["_boxes"])):
            for x0, y0, x1, y1 in bx:
                d.rectangle([x0 * sc, y0 * sc, x1 * sc, y1 * sc], fill=colors[c % len(colors)])
            if n % 10 == 0:
                x0, y0 = min(b[0] for b in bx), min(b[1] for b in bx)
                d.text((x0 * sc + 1, y0 * sc - 2), str(n), fill=(0, 0, 0))
        for ys, xs in info["_gut"]:
            yy = np.linspace(0, ph, 60)
            xx = np.interp(yy, ys, xs)
            d.line([(float(x) * sc, float(y) * sc) for x, y in zip(xx, yy)], fill=(220, 0, 0), width=2)
        im.save(out / f"{tid}_p{pi}.png")
        with (out / f"{tid}_p{pi}.txt").open("w", encoding="utf-8") as f:
            f.write(json.dumps({k: v for k, v in info.items() if not k.startswith("_")}) + "\n")
            for c in sorted(set(info["_line_col"])):
                idx = [i for i, cc in enumerate(info["_line_col"]) if cc == c]
                f.write(f"--- column {c}: lines {idx[0]}-{idx[-1]}\n")
                for i in (idx[:4] + (["..."] if len(idx) > 8 else []) + idx[-4:] if len(idx) > 8 else idx):
                    f.write("...\n" if i == "..." else f"{i:5d} {lines[i]}\n")
        print(out / f"{tid}_p{pi}.png")


def page_archive_text(page):
    """The baseline: the archive's own order (blocks, lines and words as the hOCR file lists them)."""
    return [" ".join(w[0] for w in ln["w"]) for ln in page["lines"]]


READERS = ("archive", "columns", "columns_fix")
LEXICON = ROOT / "data/derived/doi_printings/lexicon.txt"
_TRAIL = re.compile(r"[^0-9A-Za-z]+$")
_LEAD = re.compile(r"^[^0-9A-Za-z]+")
_lex = []


def lexicon():
    if not _lex:
        _lex.append(frozenset(LEXICON.read_text().split()))
    return _lex[0]


def _is_word(w, L):
    w = w.lower()
    return w in L or w.replace("f", "s") in L         # the long s is read as f


def repair_line_ends(lines):
    """Reader columns_fix: a word broken at the end of a line whose hyphen the OCR lost or misread.
    For each line and the next one: (a) if the last token ends in a hyphen followed or preceded by
    other marks ("-.", ".-", "--"), the marks are dropped, and marks before the first letter of the
    next line are dropped too, so that the ordinary join applies; (b) if there is no hyphen (nothing,
    or a stop, comma or colon), the two pieces are joined when the next line begins with a lower-case
    letter, the joined form is a dictionary word of five letters or more, and the two pieces are not
    both dictionary words themselves. -> (lines, counts)."""
    L = lexicon()
    out = [ln.split(" ") for ln in lines]
    n = Counter()
    for a, b in zip(out, out[1:]):
        if not a or not b or not a[-1] or not b[0]:
            continue
        t, u = a[-1], b[0]
        trail = _TRAIL.search(t)
        trail = trail.group(0) if trail else ""
        core = t[:len(t) - len(trail)] if trail else t
        lead = _LEAD.sub("", u)
        if not core or not core[-1].isalpha() or not lead or not lead[0].islower():
            continue
        if "-" in trail or "\u00ac" in trail:
            if trail != "-" or lead != u:
                n["hyphen_with_marks"] += 1
            a[-1], b[0] = core + "-", lead
            continue
        if trail not in ("", ".", ",", ":", ";", "'", "\u2019", "\u2018"):
            continue
        w1 = re.sub(r"[^A-Za-z]", "", core)
        w2 = re.match(r"[A-Za-z]+", lead)
        w2 = w2.group(0) if w2 else ""
        if not w1 or not w2 or w1 != core[-len(w1):] or not core.isalpha():
            continue
        if len(w1) + len(w2) >= 5 and _is_word(w1 + w2, L) and not (_is_word(w1, L) and _is_word(w2, L)):
            a[-1], b[0] = core + "-", lead
            n["hyphen_lost" if not trail else "hyphen_read_as_a_mark"] += 1
    return [" ".join(x) for x in out], dict(n)


def issue_text(tid, reader):
    """-> (running text, info). Pages in file order; lines of numerals only dropped and line-end
    hyphens joined exactly as M8.44 did (period_units.ocr_running_text)."""
    from beale import period_units as PU
    pages = load_pages(tid)
    lines, infos, S = [], [], None
    fix = None
    if reader == "archive":
        for p in pages:
            lines += page_archive_text(p)
    else:
        S = column_spacing([page_chains(p) for p in pages])
        for p in pages:
            ls, info = page_columns_text(p, S)
            lines += ls
            infos.append(info)
        if reader == "columns_fix":
            lines, fix = repair_line_ends(lines)
    return PU.ocr_running_text("\n".join(lines)), {"spacing": S, "line_end_repairs": fix, "pages": infos}


def cmd_text(args):
    """Write the rebuilt text of the issues of one half for one reader (resumable)."""
    out = TEXT / args.reader
    out.mkdir(parents=True, exist_ok=True)
    meta_p = DER / f"text_{args.reader}.jsonl"
    done = {r["id"] for r in jl(meta_p)}
    with meta_p.open("a") as fo:
        for tid in half_ids(args.half):
            if tid in done:
                continue
            txt, info = issue_text(tid, args.reader)
            for pinfo in info["pages"]:
                for k_ in ("_line_col", "_boxes", "_gut"):
                    pinfo.pop(k_, None)
            (out / f"{tid}.txt").write_text(txt, encoding="utf-8")
            fo.write(json.dumps({"id": tid, **info}) + "\n")
            fo.flush()
    log(f"text {args.reader} {args.half}: {len(list(out.glob('*.txt')))} issues written so far")


# =========================================================================== order of the text (M8.44's measures)
def _v():
    from beale import m844_virginia_imprints as V
    return V


def m844_refs():
    """The reference each pilot issue reprints, as M8.44 chose it: the reference with the most shared
    rare 5-grams in the issue's plain text layer. -> {id: {"ref", "group", "hits": [[i, j]]}}."""
    V = _v()
    best = {}
    for h in jl(V.DER / "news_hits.jsonl"):
        if h["id"] not in best or len(h["hits"]) > len(best[h["id"]]["hits"]):
            best[h["id"]] = h
    return best


def stretches(hits):
    """M8.44's news_order_stats rule on one issue's shared 5-grams with one reference: sorted by OCR
    position, a stretch goes on while the OCR and the reference advance together (OCR gap <= 250
    words, offset change <= 40). -> lengths in reference words."""
    hs = sorted(map(tuple, hits))
    if not hs:
        return []
    cur, out = [hs[0]], []
    for x in hs[1:]:
        pi, pj = cur[-1]
        if 0 < x[0] - pi <= 250 and abs((x[1] - x[0]) - (pj - pi)) <= 40 and x[1] > pj:
            cur.append(x)
        else:
            out.append(cur[-1][1] - cur[0][1] + 5)
            cur = [x]
    out.append(cur[-1][1] - cur[0][1] + 5)
    return [int(x) for x in out]


def runs(hits):
    """A second measure, less brittle than M8.44's: the same limits (OCR gap <= 250 words, offset
    change <= 40), but a run is not ended by a shared 5-gram that points elsewhere in the reference
    (a phrase the reference uses twice): each 5-gram continues the run that reaches furthest back
    among those it can follow, and every 5-gram belongs to one run. -> lengths in reference words."""
    hs = sorted(set(map(tuple, hits)))
    n = len(hs)
    if not n:
        return []
    first, prev = [h[1] for h in hs], [-1] * n
    for b in range(n):
        for a in range(b - 1, -1, -1):
            if hs[b][0] - hs[a][0] > 250:
                break
            if hs[b][0] > hs[a][0] and hs[b][1] > hs[a][1] and abs((hs[b][1] - hs[b][0]) - (hs[a][1] - hs[a][0])) <= 40 \
                    and first[a] < first[b]:
                first[b], prev[b] = first[a], a
    used, out = [False] * n, []
    for b in sorted(range(n), key=lambda b_: -(hs[b_][1] - first[b_])):
        if used[b]:
            continue
        k, last = b, b
        while k != -1 and not used[k]:
            used[k] = True
            last, k = k, prev[k]
        out.append(int(hs[b][1] - hs[last][1] + 5))
    return out


def order_summary(rows):
    """Pooled order figures of a set of per-issue rows (each with "stretches")."""
    L = np.array([x for r in rows for x in r["stretches"]], float)
    tot = float(L.sum()) or 1.0
    longest = [max(r["stretches"]) if r["stretches"] else 0 for r in rows]
    return {"issues": len(rows), "stretches": int(len(L)), "reference_words_in_stretches": int(L.sum()),
            "share_in_stretches_ge_150": round(float(L[L >= 150].sum()) / tot, 3),
            "share_in_stretches_ge_975": round(float(L[L >= 975].sum()) / tot, 3),
            "share_in_stretches_ge_2906": round(float(L[L >= 2906].sum()) / tot, 3),
            "longest_stretch": int(max(longest)) if longest else 0,
            "median_longest_stretch_per_issue": float(np.median(longest)) if longest else None,
            "issues_with_a_stretch_ge_975": int(sum(1 for x in longest if x >= 975)),
            "issues_with_a_stretch_ge_2906": int(sum(1 for x in longest if x >= 2906)),
            "runs": _runs_summary(rows)}


def _runs_summary(rows):
    L = np.array([x for r in rows for x in r.get("runs", [])], float)
    tot = float(L.sum()) or 1.0
    longest = [max(r["runs"]) if r.get("runs") else 0 for r in rows]
    return {"reference_words_in_runs": int(L.sum()),
            "share_in_runs_ge_975": round(float(L[L >= 975].sum()) / tot, 3),
            "share_in_runs_ge_2906": round(float(L[L >= 2906].sum()) / tot, 3),
            "longest_run": int(max(longest)) if longest else 0,
            "median_longest_run_per_issue": float(np.median(longest)) if longest else None,
            "issues_with_a_run_ge_975": int(sum(1 for x in longest if x >= 975))}


RATE_F = ("split", "merge", "drop", "insert", "drop_run", "insert_run", "init_ok", "init_bad", "exact", "pair")


def rate_summary(win_rows):
    """M8.44's rates() on a set of 50-word alignment windows: events per aligned reference word in the
    windows where the two are clearly the same text."""
    V = _v()
    A = defaultdict(float)
    for r in win_rows:
        A["n_all"] += r["n_true"]
        if V._good(r):
            A["n"] += r["n_true"]
            for f in RATE_F:
                A[f] += r.get(f, 0)
    n = A["n"]
    if n <= 0:
        return {"aligned_words": 0}
    ev = A["split"] + A["merge"] + A["drop"] + A["insert"] + A["drop_run"] + A["insert_run"]
    return {"aligned_words": int(n), "aligned_words_all_windows": int(A["n_all"]), "event_rate": round(ev / n, 5),
            "wrong_first_letter": round(A["init_bad"] / max(1.0, A["init_ok"] + A["init_bad"]), 5),
            "words_read_exactly": round(A["exact"] / n, 4),
            "mix": {f: round(A[f] / n, 5) for f in ("split", "merge", "drop", "insert", "drop_run", "insert_run")}}


def cmd_order(args):
    """Per issue of one half and one reader: shared 5-grams with the reference M8.44 named, the
    in-order stretches, and the alignment windows for the event rate (M8.44's code, imported)."""
    V = _v()
    from beale import newspapers_ocr as NO
    refs = m844_refs()
    ids = half_ids(args.half)
    outp = DER / f"order_{args.reader}.jsonl"
    winp = DER / f"windows_{args.reader}.jsonl"
    done = {r["id"] for r in jl(outp)}
    todo = [t for t in ids if t not in done]
    if todo:
        rt, index = V._news_index()
        lev, align = NO._align_kernels()
        with outp.open("a") as fo, winp.open("a") as fw:
            for k, tid in enumerate(todo):
                text = (TEXT / args.reader / f"{tid}.txt").read_text(encoding="utf-8")
                otoks = NO.norm_tokens(text, False)
                fot = V._fold(otoks)
                hits = V._news_hits(fot, index)
                ref = refs[tid]["ref"]
                hs = hits.get(ref, [])
                best = max(hits, key=lambda r_: len(hits[r_])) if hits else None
                for row in V._news_windows({"id": tid, "group": refs[tid]["group"]}, otoks, fot, rt, index, lev, align):
                    fw.write(json.dumps(row) + "\n")
                fo.write(json.dumps({"id": tid, "group": refs[tid]["group"], "ref": ref, "n_tokens": len(otoks), "n_hits": len(hs),
                                     "ref_with_most_hits_here": best, "stretches": stretches(hs),
                                     "runs": runs(hs), "ref_words_hit": len({j for _, j in hs})}) + "\n")
                fo.flush()
                fw.flush()
                if k % 20 == 0:
                    log(f"order {args.reader} {k}/{len(todo)}")
    rows = [r for r in jl(outp) if r["id"] in set(ids)]
    wins = [r for r in jl(winp) if r["id"] in set(ids)]
    print(json.dumps({"reader": args.reader, "half": args.half, **order_summary(rows), **rate_summary(wins)}, indent=1))


# =========================================================================== reader freeze
FINAL_READER = "columns_fix"
READER_FROZEN = DER / "reader_frozen.json"


def reader_sha():
    import hashlib
    src = Path(__file__).read_text(encoding="utf-8")
    a = src.index("# =========================================================================== the column reader")
    b = src.index("# =========================================================================== order of the text")
    return hashlib.sha256(src[a:b].encode("utf-8")).hexdigest()


def cmd_freeze_reader(args):
    """Record the reader (its code hash and its development figures) before any held-out issue is
    read by it. The held-out commands refuse to run without this file or with a changed reader."""
    if READER_FROZEN.exists():
        print("reader already frozen")
        return
    ids = set(half_ids("dev"))
    dev = {}
    for rd in READERS:
        rows = [r for r in jl(DER / f"order_{rd}.jsonl") if r["id"] in ids]
        wins = [r for r in jl(DER / f"windows_{rd}.jsonl") if r["id"] in ids]
        dev[rd] = {**order_summary(rows), **rate_summary(wins)}
    held_seen = [f.stem for rd in READERS for f in (TEXT / rd).glob("*.txt") if f.stem in set(half_ids("held"))]
    jdump({"t": now(), "final_reader": FINAL_READER, "reader_sha256": reader_sha(), "development": dev,
           "held_out_texts_built_before_freeze": sorted(set(held_seen))}, READER_FROZEN, indent=1)
    log(f"reader frozen: {FINAL_READER} {reader_sha()[:12]}")


def need_frozen_reader():
    if not READER_FROZEN.exists():
        sys.exit("the reader is not frozen (freeze_reader); held-out issues are not read before that")
    if jload(READER_FROZEN)["reader_sha256"] != reader_sha():
        sys.exit("the reader's code changed after its freeze")


# =========================================================================== streams, family size
def W_of(tid, reader, conv):
    """Word initials of one rebuilt issue text: hs1 (a hyphenated word is one word, as the controls
    of M8.44) or hs2 (two words)."""
    from beale import newspapers as NP
    from beale.m6_keysearch import word_initials
    text = (TEXT / reader / f"{tid}.txt").read_text(encoding="utf-8")
    if conv == "hs1":
        return np.ascontiguousarray(NP.token_arrays(text)[0], np.int64)
    return np.ascontiguousarray(word_initials(text, True), np.int64)


def b3():
    V = _v()
    return V.targets()["B3"]


def family_K():
    """Stage B's B3 family, sized without reading tier rest: every newspaper issue of M8.44's step 0
    (its word counts are those of the same OCR words in another order), both hyphen conventions,
    M8.44's scan units, windows of 60 starts."""
    V = _v()
    maxc = int(b3().max())
    units = K = issues = 0
    for r in V.items():
        if r["kind"] != "news":
            continue
        issues += 1
        for n in (r["n1"], r["n2"]):
            us = V.munits(n, maxc)
            units += len(us)
            K += sum(-(-x // 60) for _, x in us)
    return {"issues": issues, "units": units, "K": int(K)}


# =========================================================================== provisional null
NULL_ROUNDS = 5       # synthetic ciphers per pilot issue and hyphen convention


def cmd_null(args):
    """Provisional null for B3 (no real cipher): newspapers_scan.synth_cipher (B3's length and number
    distribution, English plaintext, Beale-style slips, keyed on a pool book that the issues do not
    reprint) scanned over the rebuilt text of every pilot issue, both hyphen conventions, NULL_ROUNDS
    different ciphers each. Resumable per issue."""
    need_frozen_reader()
    V = _v()
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    from beale import newspapers_scan as NS
    part, nparts = (int(x) for x in args.part.split("/"))
    T = b3()
    maxc = int(T.max())
    P = V.pool(-5)
    out = DER / "null"
    out.mkdir(parents=True, exist_ok=True)
    ids = half_ids("all")
    t0 = time.time()
    for k, tid in enumerate(ids):
        if k % nparts != part or (out / f"{tid}.npz").exists():
            continue
        if STOP.exists():
            log("null: STOP")
            return
        rz_all, per = [], []
        for ci, conv in enumerate(("hs1", "hs2")):
            W = W_of(tid, FINAL_READER, conv)
            for (a, n) in V.munits(len(W), maxc):
                for rnd in range(NULL_ROUNDS):
                    rng = np.random.default_rng([SEED, 3, k, ci, a, rnd])
                    cp = NP.OCRCipher(NS.synth_cipher(T, P, rng))
                    r = NP.issue_scan(M2.unit_slice(W, a, n, cp.maxc), cp)
                    kk = NP._dedupe(r)
                    rz_all.append(r["rz"][kk])
                    per.append({"conv": conv, "unit_start": int(a), "round": rnd, "n": int(len(kk)),
                                "rz_max": float(r["rz"][kk].max())})
        np.savez_compressed(out / f"{tid}.tmp.npz", rz=np.concatenate(rz_all) if rz_all else np.zeros(0))
        (out / f"{tid}.tmp.npz").replace(out / f"{tid}.npz")
        with (DER / f"null.part{part}.jsonl").open("a") as fo:
            fo.write(json.dumps({"id": tid, "scans": per}) + "\n")
        log(f"null {tid} part {part}: {len(per)} unit scans, {time.time() - t0:.0f}s")


def null_summary():
    from beale import newspapers_scan as NS
    V = _v()
    fam = family_K()
    rz = [np.load(f)["rz"] for f in sorted((DER / "null").glob("V*.npz")) if ".tmp" not in f.name]
    scans = [x for f in sorted(DER.glob("null.part*.jsonl")) for r in jl(f) for x in r["scans"]]
    issues = len(rz)
    rz = np.concatenate(rz)
    g = NS.gpd_threshold(rz, fam["K"])
    maxes = sorted((x["rz_max"] for x in scans), reverse=True)
    thr = max(g["T_up95"], g["max"])
    return {"issues": issues, "unit_scans": len(scans), "candidates": int(len(rz)), "rounds_per_issue_and_convention": NULL_ROUNDS,
            "family": fam, "share_of_family_units": round(len(scans) / fam["units"], 3), "gpd": g,
            "null_maximum_rz": g["max"], "five_highest_unit_maxima": [round(x, 3) for x in maxes[:5]],
            "threshold": round(float(thr), 3), "threshold_rule": "the larger of the GPD upper 95% value at alpha = 0.01 over K and the null's own maximum",
            "m844_threshold_B3": V.mthreshold("B3")}


# =========================================================================== natural control
N_NATURAL = 200


def natural_candidates(half):
    """M8.44's rule for where a natural key may start, from M8.44's own record of shared 5-grams in the
    plain text layer (so that the trials do not depend on this reader): the issue's reference with
    the most shared 5-grams; a start is a shared 5-gram whose following key span (975 reference
    words) holds at least three shared 5-grams in each third and ends 400 words before the
    reference does. -> [(id, reference, [reference start, ...])]."""
    V = _v()
    from beale import newspapers_ocr as NO
    nmax = int(b3().max())
    refs = m844_refs()
    rt = {}
    occ = []
    for tid in half_ids(half):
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
    """Natural control for B3 on one half (the gate uses the held-out half): a B3-shaped key numbered
    on the reference an issue reprints, with Beale-style slips, homophones weighted like B3's numbers
    and an English plaintext (M8.44's natural arm), searched by the OCR-tolerant matcher in the
    issue's rebuilt text and, the same cipher, in the archive-order text. Each trial stores the key
    candidate's rz; found / not found is computed from it once the threshold exists."""
    need_frozen_reader()
    V = _v()
    from beale import drift_refine as D
    from beale import m836_period_targets as M1
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    part, nparts = (int(x) for x in args.part.split("/"))
    T = b3()
    n, nmax = len(T), int(T.max())
    wts = D.number_weights(T, nmax)
    occ, rt = natural_candidates(args.half)
    PL = M1.plain_pool()
    outp = DER / f"natural_{args.half}.part{part}.jsonl"
    done = {r["trial"] for f in DER.glob(f"natural_{args.half}.part*.jsonl") for r in jl(f)}
    N = args.n or N_NATURAL
    t0 = time.time()
    with outp.open("a") as fo:
        for trial in range(N):
            if trial % nparts != part or trial in done or not occ:
                continue
            if STOP.exists():
                log("natural: STOP")
                return
            rng = np.random.default_rng([SEED, 2, 0 if args.half == "held" else 1, trial])
            tid, ref, ok = occ[int(rng.integers(len(occ)))]
            j0 = ok[int(rng.integers(len(ok)))]
            kinit = np.array([ord(w[0]) - 97 if w else 23 for w in rt[ref][j0:j0 + nmax + 400]], np.int64)
            nums, words, _ = D.slipped_numbering(nmax, D.DOI_SLIP_RATE, rng)
            if words.max() >= len(kinit):
                continue
            pl = M1.draw_plain(PL, n, rng)
            cs = D.encode(pl, kinit, nums, words, wts, rng)
            row = {"trial": trial, "id": tid, "ref": ref, "ref_start": j0}
            for rd in (FINAL_READER, "archive"):
                W = W_of(tid, rd, "hs1")
                best = None
                for a, nn in V.munits(len(W), nmax):
                    m = M2._key_stats(M2.unit_slice(W, a, nn, nmax), NP.OCRCipher(cs), pl)
                    if best is None or (m["rz_key"] or -9) > (best["rz_key"] or -9):
                        best = m
                row[rd] = best
            fo.write(json.dumps(row) + "\n")
            fo.flush()
            if trial % 10 == part:
                log(f"natural {args.half} trial {trial} part {part} {time.time() - t0:.0f}s")


def natural_summary(half, thr):
    V = _v()
    rows = sorted((r for f in DER.glob(f"natural_{half}.part*.jsonl") for r in jl(f)), key=lambda r: r["trial"])
    occ, _ = natural_candidates(half)
    out = {"half": half, "trials": len(rows), "issues_eligible": len(occ), "starts_eligible": int(sum(len(o[2]) for o in occ)),
           "issues_with_a_trial": len({r["id"] for r in rows}), "threshold": thr}
    for rd in (FINAL_READER, "archive"):
        got = [r for r in rows if r.get(rd)]
        rzk = [r[rd]["rz_key"] for r in got]

        def cell(t):
            k = sum(1 for x in rzk if x is not None and x >= t)
            return {"found": k, "trials": len(rzk), "power": round(k / len(rzk), 3) if rzk else None, "ci95": V.wilson(k, len(rzk))}
        per = defaultdict(lambda: [0, 0])
        for r in got:
            per[r["id"]][1] += 1
            per[r["id"]][0] += int(r[rd]["rz_key"] is not None and r[rd]["rz_key"] >= thr)
        out[rd] = {**cell(thr), "at_m844_threshold_6.52": cell(6.52), "at_7.0": cell(7.0),
                   "key_recovered_at_any_rz": sum(1 for x in rzk if x is not None),
                   "median_rz_of_recovered_keys": round(float(np.median([x for x in rzk if x is not None])), 3) if any(x is not None for x in rzk) else None,
                   "per_issue_found_of_trials": {k: v for k, v in sorted(per.items())}}
    return out


def m844_same_half(half):
    """M8.44's own figures for the plain text layer, restricted to the issues of one half, from its
    stored files: order (its record of shared 5-grams), event rate (its alignment windows) and its
    natural B3 trials placed in these issues, at its frozen threshold."""
    V = _v()
    ids = set(half_ids(half))
    refs = m844_refs()
    rows = [{"id": t, "stretches": stretches(refs[t]["hits"]), "runs": runs(refs[t]["hits"])} for t in sorted(ids)]
    wins = [r for r in jl(V.DER / "ocr_windows.jsonl") if r["id"] in ids]
    thr = V.mthreshold("B3")
    tr = [x for f in sorted(V.DER.glob("controls.part*.jsonl")) for r in jl(f)
          if r["arm"] == "nat" and r["target"] == "B3" and r["group"].startswith("n:") for x in r["trials"] if x["id"] in ids]
    k = sum(1 for x in tr if x["m"]["rz_key"] is not None and x["m"]["rz_key"] >= thr)
    return {"half": half, **order_summary(rows), **rate_summary(wins),
            "natural_B3": {"found": k, "trials": len(tr), "power": round(k / len(tr), 3) if tr else None, "ci95": V.wilson(k, len(tr)),
                           "threshold": thr, "issues_with_a_trial": len({x["id"] for x in tr})}}


# =========================================================================== report
EYE_NOTES = {
    "V0731:1": "development; five columns and a sliver of the facing page at the left. Three gutters come from chains and two "
               "from the best-cut rule; all five red lines run down the white between the columns for the whole height, and "
               "the sliver is a column of its own (38 words). The line numbers run down each column in turn.",
    "V1408:0": "development; a front page, four columns under a masthead, with the facing page's edge at the left (327 words, "
               "its own column). Two gutters from chains, three placed by best cut (17, 23 and 3 word boxes straddle them, of "
               "about 600 words per column); the cuts follow the gutters, and the few masthead words are cut into the columns "
               "they stand over.",
    "V2024:2": "development; four columns on a page that leans (the gutters move about 25 px to the left from top to bottom "
               "of the drawing); one gutter from a chain, two by best cut. The lines follow the lean. Near the top a few wide "
               "word boxes of the third column reach over the line into the fourth.",
    "V0256:3": "held out; four columns and a strip at the right edge; all four gutters from chains, in the white for the "
               "whole height; reading order column by column.",
    "V1866:0": "held out; a front page, and a failure. Two weak chains (six and four pieces) gave a lean of 0.038, about ten "
               "times the usual, and the two gutters placed from them at the left lean with it: they cut through the first "
               "and second columns over part of the height, so lines of those two columns are mixed. The two gutters at the "
               "right are sound. The reader was already frozen and was not changed.",
    "V2114:2": "held out; four columns and the facing page's edge at the left; four gutters from chains, straight and in the "
               "white for the whole height; reading order column by column.",
}


def _fmt(x, d=3):
    return "-" if x is None else (f"{x:,}" if isinstance(x, int) else f"{x:.{d}f}")


def _pct(x, d=1):
    return "-" if x is None else f"{100 * x:.{d}f}%"


def build_results():
    V = _v()
    sp = split()
    fz = jload(READER_FROZEN)
    res = {"workstream": "M8.53", "ledger_row": "H271", "stage": "A", "written": now(),
           "no_real_cipher_scored": True, "tier_read": TIER,
           "split": {"seed": sp["seed"], "rule": sp["rule"], "development": sp["dev"], "held_out": sp["held"]},
           "reader": {"final": FINAL_READER, "frozen_at": fz["t"], "sha256_of_reader_code": fz["reader_sha256"],
                      "held_out_texts_built_before_freeze": fz["held_out_texts_built_before_freeze"],
                      "constants": {k: globals()[k] for k in ("BIN", "BAND_WORDS_H", "RUN_MIN", "ANCHOR_MAX_H", "LINK_TOL", "LINK_SKIP",
                                                              "CHAIN_MIN_SHARE", "CHAIN_MIN_EXTENT", "SPACING_RANGE", "SPACING_TOL",
                                                              "GUTTER_MIN_SPACING", "SEARCH", "OFF_GRID", "BEYOND_MIN", "CUT_MARGIN",
                                                              "SAME_LINE")}},
           "order": {}, "m844": {}}
    for half in ("dev", "held"):
        ids = set(half_ids(half))
        res["order"][half] = {}
        for rd in READERS:
            rows = [r for r in jl(DER / f"order_{rd}.jsonl") if r["id"] in ids]
            wins = [r for r in jl(DER / f"windows_{rd}.jsonl") if r["id"] in ids]
            res["order"][half][rd] = {**order_summary(rows), **rate_summary(wins)}
        res["m844"][half] = m844_same_half(half)
    res["m844"]["all_135"] = m844_same_half("all")
    # pages of the final reader
    g, added, strong, cut = Counter(), 0, 0, 0
    lean = []
    for r in jl(DER / f"text_{FINAL_READER}.jsonl"):
        for p in r["pages"]:
            g[str(p.get("gutters", 0))] += 1
            added += p.get("added", 0)
            strong += p.get("strong", 0)
            cut += p.get("words_cut_at_a_gutter", 0)
            if p.get("slope") is not None:
                lean.append(abs(p["slope"]))
    res["reader"]["pages"] = {"pages": int(sum(g.values())), "gutters_per_page": dict(sorted(g.items())), "gutters_from_chains": strong,
                              "gutters_placed_by_best_cut": added, "words_cut_at_a_gutter": cut,
                              "pages_leaning_more_than_0.02": int(sum(1 for x in lean if x > 0.02))}
    rep_n = Counter()
    for r in jl(DER / f"text_{FINAL_READER}.jsonl"):
        for k, v in (r.get("line_end_repairs") or {}).items():
            rep_n[k] += v
    res["reader"]["line_end_repairs"] = dict(rep_n)
    eye = jload(DER / "eye_pages.json")
    res["eye_check"] = {"pages": eye, "basis": "drawings of the word boxes (data/derived/news_columns/eye/*.png) and the first and last "
                        "lines of every column; the page images are not part of the approved download",
                        "notes": EYE_NOTES, "sound": 5, "failed": 1}
    null = null_summary()
    res["null"] = null
    thr = null["threshold"]
    res["natural_B3"] = {"held": natural_summary("held", thr), "dev": natural_summary("dev", thr)}
    pw = res["natural_B3"]["held"][FINAL_READER]
    res["deviations"] = [
        "gutters from word boxes, not line boxes (the OCR's lines cross columns on many pages)",
        "line-end repair with the project's lexicon added to the reader (chosen on the development half)",
        "provisional null without a shuffled real cipher; each pilot issue scanned ten times with different synthetic ciphers",
        "natural trials placed from M8.44's record of the plain layer; 200 per half; hyphenated = 1",
        "check by eye on drawings of the word boxes (page images not downloaded)",
        "a second order measure (runs) beside M8.44's stretches",
        "stage B's family size from M8.44's word counts, tier rest not read",
        "box cache built twice from the pilot tier (second time with character positions)"]
    res["measured_vs_inferred"] = {
        "measured": ["order", "m844", "null", "natural_B3", "gate", "reader.pages", "eye_check"],
        "inferred": "the section 'What would raise it' of the report beyond its first two points; the cause of the higher split rate"}
    res["gate"] = {"rule": f"held-out natural B3 power >= {GATE} at family-wise alpha = {ALPHA}", "power": pw["power"], "found": pw["found"],
                   "trials": pw["trials"], "ci95": pw["ci95"], "threshold_rz": thr, "met": bool(pw["power"] is not None and pw["power"] >= GATE),
                   "band_if_stopped_here": "too weak to decide"}
    return res


def cmd_report(args):
    R = build_results()
    jdump(R, RES_JSON, indent=1)
    H, D = R["order"]["held"], R["order"]["dev"]
    M, MA = R["m844"]["held"], R["m844"]["all_135"]
    N, G = R["null"], R["gate"]
    nat, natd = R["natural_B3"]["held"], R["natural_B3"]["dev"]
    f, a = nat[FINAL_READER], nat["archive"]
    L = []
    w = L.append
    w(f"Status: stage A done ({time.strftime('%Y-%m-%d')}); gate NOT met: held-out natural B3 power {f['found']}/{f['trials']} = "
      f"{_fmt(f['power'], 2)} against the 0.50 needed; stopped before stage B; no real cipher scored.")
    w("")
    w("# M8.53 (H271), stage A: the Alexandria and Petersburg newspapers of 1801-1810 read in column order")
    w("")
    w("## Bottom line")
    w("")
    w(f"- **The column reader restores the reading order on most pages, and the gate is not met.** Read from the archive's word boxes, the 67 held-out issues follow "
      f"their reference text in order: the longest in-order stretch is {H[FINAL_READER]['longest_stretch']:,} words (plain text layer, "
      f"same issues: {M['longest_stretch']:,}), {_pct(H[FINAL_READER]['share_in_stretches_ge_975'])} of the reference words in stretches "
      f"lie in stretches of 975 or more (plain layer: {_pct(M['share_in_stretches_ge_975'])}), and none in a stretch of 2,906.")
    w(f"- **Natural B3 power on the held-out half: {f['found']}/{f['trials']} = {_fmt(f['power'], 2)}** (95% interval "
      f"{f['ci95'][0]:.2f}-{f['ci95'][1]:.2f}) at the provisional threshold rz >= {G['threshold_rz']}; the same ciphers in the "
      f"archive's own order: {a['found']}/{a['trials']} = {_fmt(a['power'], 2)}; M8.44's natural arm in these issues: "
      f"{M['natural_B3']['found']}/{M['natural_B3']['trials']} = {_fmt(M['natural_B3']['power'], 2)}. The gate asks for 0.50.")
    w(f"- **What holds the power down is the OCR of the words, not their order any more.** Inside the stretches the word count still "
      f"changes {_pct(H[FINAL_READER]['event_rate'], 2)} of the time (plain layer {_pct(M['event_rate'], 2)}), "
      f"{_pct(1 - H[FINAL_READER]['words_read_exactly'], 0)} of the aligned words are not read exactly, and whole passages of 100 to 300 "
      f"words at the head and foot of columns are unreadable in the OCR.")
    w("- **Band if the workstream stops here: too weak to decide**, for B3 and, with it, B1 and B1 part 2 (their keys are longer). "
      "The gate decision is the coordinator's to record.")
    w("")
    w("## Question")
    w("")
    w("M8.44 scanned the plain text layer of 2,213 issues of the Alexandria and Petersburg papers of 1801-1810 and found that the "
      "layer reads across the columns of a page, so that a key counted down a printed column could not be followed (natural power "
      "0.00-0.01). The Internet Archive also serves, for every issue, the OCR's word and character boxes (chOCR, source S79). "
      "Stage A asks: can the printed reading order be rebuilt from those boxes, and does the OCR-tolerant matcher then see a "
      "B3-shaped key planted on a text the issue really prints? Stage B (the scan of the real ciphers) starts only if held-out "
      "natural B3 power is at least 0.50.")
    w("")
    w("## Design")
    w("")
    w(f"- **Input.** The 135 chOCR files of tier pilot (the issues in which M8.44 found a reprint of a reference text), all marked "
      "verified in the fetch log. Tier rest was not read. The files are parsed with the standard library's `html.parser` (no DTD, "
      "no external entity, no network), in processes started with `-I`.")
    w(f"- **Split.** {R['split']['rule']}: {len(R['split']['development'])} development issues, {len(R['split']['held_out'])} held out "
      "(the ids are in the JSON).")
    w("- **Reader** (built and tuned on the development half only):")
    w("  1. *Gutters from word boxes.* The brief names line boxes; on many pages, above all in 1807-1810, the OCR's own lines run "
      "across two to five columns (seen in development issues of 1807-1810), so the gutters are taken from the word boxes instead. A page is cut into bands about six lines "
      "tall; in each band the x-positions that no word covers form white runs; runs of 8 px up to three word heights that line up "
      "from band to band form a chain; a chain that holds 30% of the page's bands and spans 40% of its height is a gutter. A gutter "
      "is followed through its own pieces, so a leaning or bowed page is cut along its gutters, not along a vertical.")
    w("  2. *Column spacing per issue.* The gutter-to-gutter spacing that explains the most distances between neighboring chains of "
      "all pages of the issue (18% to 22% of the page width in every development issue). Chains closer than 0.55 spacings to a "
      "stronger one are dropped. Where two chains lie two or more spacings apart, or words lie beyond the place of the next gutter "
      "outside the outermost chain, the missing gutter is put where the fewest word boxes straddle a line parallel to its "
      "neighbors, within 8% of a spacing of its expected place. The edge of the facing page and the binding so become columns of "
      "their own and cannot mix into the lines of a real column.")
    w("  3. *Order.* Words go to the column that holds the middle of their box; a word box that reaches over a gutter is cut between "
      "its characters (the chOCR file gives every character's box) when both parts are words. Inside a column the pieces of the "
      "OCR's lines are sorted top to bottom after the page's lean is taken out; pieces at one height are one line, read left to "
      "right. Columns left to right, pages in file order.")
    w("  4. *Line ends.* Marks without a letter or digit before the first or after the last word of a line (column rules read as "
      "`|` or `!`) are dropped, since they stop the hyphen join. Line-end hyphens are joined and lines of numerals dropped exactly "
      "as in M8.44 (`period_units.ocr_running_text`).")
    w("  5. *Line-end repair* (reader `columns_fix`, the final one): a hyphen followed or preceded by other marks is read as a "
      "hyphen; where the OCR lost the hyphen or read it as a stop, comma or colon, the two pieces are joined if the next line "
      "starts in lower case, the joined form is a dictionary word of five letters or more (the project's lexicon, "
      "`data/derived/doi_printings/lexicon.txt`; f also tried as long s) and the two pieces are not both words.")
    w("- **Baseline.** `archive`: blocks, lines and words in the order of the hOCR file, with the same hyphen join. `columns` is the "
      "reader without step 5.")
    w("- **Measures**, each against the reference M8.44 named for the issue (the one with the most shared rare 5-grams in the plain "
      "layer), with M8.44's code imported unchanged: shared 5-grams (`_news_hits`, f and s as one letter), in-order stretches "
      "(`news_order_stats`' rule: OCR gap of at most 250 words, offset change of at most 40), event rate per aligned reference "
      "word in the windows where the two are clearly the same text (`_news_windows`, `rates`). M8.44's stretch rule ends a "
      "stretch at any shared 5-gram that points elsewhere in the reference (a phrase used twice), so a second measure, `runs`, "
      "applies the same limits but lets such a 5-gram pass.")
    w("- **Reader freeze.** The reader's code hash and its development figures were written to "
      f"`data/derived/news_columns/reader_frozen.json` at {R['reader']['frozen_at']} and committed (2737606) before any held-out "
      f"issue was read by it (held-out texts built before the freeze: {len(R['reader']['held_out_texts_built_before_freeze'])}). "
      "The held-out commands refuse to run if that code changes.")
    w("")
    w("## The reader on the pages")
    w("")
    pg = R["reader"]["pages"]
    w(f"All 135 pilot issues, {pg['pages']} pages: gutters per page {pg['gutters_per_page']} (a page with no gutter is read as one "
      f"column, top to bottom); {pg['gutters_from_chains']:,} gutters "
      f"from chains and {pg['gutters_placed_by_best_cut']:,} placed by the best-cut rule; {pg['words_cut_at_a_gutter']:,} word boxes "
      f"cut at a gutter; {pg['pages_leaning_more_than_0.02']} page(s) with a measured lean above 0.02 (a lean that large is more "
      f"likely a bad chain than a real one, see the check by eye). Line-end repairs: {R['reader']['line_end_repairs']}.")
    w("")
    w("### Check by eye of six pages")
    w("")
    w("Six pages drawn by seed (three issues of each half, one page each). The page images are not part of the approved download, "
      "so the check is of drawings made from the word boxes (each word a box colored by its column, gutters as red lines, every "
      "tenth line numbered in reading order; `data/derived/news_columns/eye/`) and of the first and last lines of every column. "
      "**Five of six pages are sound; one fails.**")
    w("")
    for half in ("dev", "held"):
        for pgid in R["eye_check"]["pages"][half]:
            w(f"- `{pgid}` (issue:page): {EYE_NOTES[pgid]}")
    w("")
    w("What the drawings cannot show: whether the OCR read the words rightly, and whether an article jumps to another page. The "
      "sample lines are poor OCR throughout (for example `ee A mont onthe iy & for approved i mf idorsea't eeed`).")
    w("")
    w("## Held-out figures")
    w("")
    w("67 held-out issues, each against the reference it reprints. \"Plain layer (M8.44)\" is M8.44's own stored record for these "
      "67 issues; \"archive order\" is the same OCR read from the hOCR file in the archive's block order, and reproduces it.")
    w("")
    w("| Measure | M8.44, all 135 issues (as published) | Plain layer (M8.44), held-out 67 | Archive order, held-out | Columns, held-out | "
      "**Columns with line-end repair, held-out** |")
    w("|---|---|---|---|---|---|")

    def row(name, key, fmt, sub=None):
        def get(d):
            x = d[sub][key] if sub else d[key]
            return fmt(x)
        w(f"| {name} | {get(MA)} | {get(M)} | {get(H['archive'])} | {get(H['columns'])} | **{get(H[FINAL_READER])}** |")
    row("Longest in-order stretch (words)", "longest_stretch", _fmt)
    row("Median over issues of the longest stretch", "median_longest_stretch_per_issue", lambda x: _fmt(x, 0))
    row("Reference words in stretches", "reference_words_in_stretches", _fmt)
    row("Share of them in stretches of 150+", "share_in_stretches_ge_150", _pct)
    row("Share in stretches of 975+", "share_in_stretches_ge_975", _pct)
    row("Share in stretches of 2,906+", "share_in_stretches_ge_2906", _pct)
    row("Issues with a stretch of 975+", "issues_with_a_stretch_ge_975", _fmt)
    row("Longest run (second measure)", "longest_run", _fmt, "runs")
    row("Share of run words in runs of 975+", "share_in_runs_ge_975", _pct, "runs")
    row("Issues with a run of 975+", "issues_with_a_run_ge_975", _fmt, "runs")
    row("Aligned words in clear windows", "aligned_words", _fmt)
    row("Event rate inside stretches", "event_rate", lambda x: _pct(x, 2))
    row("Wrong first letter", "wrong_first_letter", lambda x: _pct(x, 2))
    row("Words read exactly", "words_read_exactly", lambda x: _pct(x, 0))
    w("")
    hm, mm = H[FINAL_READER]["mix"], M["mix"]
    w(f"Event mix per aligned word, final reader (plain layer in brackets): splits {_pct(hm['split'], 2)} ({_pct(mm['split'], 2)}), "
      f"merges {_pct(hm['merge'], 2)} ({_pct(mm['merge'], 2)}), single drops {_pct(hm['drop'], 2)} ({_pct(mm['drop'], 2)}), single "
      f"insertions {_pct(hm['insert'], 2)} ({_pct(mm['insert'], 2)}), words in runs of three or more dropped or inserted "
      f"{_pct(hm['drop_run'] + hm['insert_run'], 2)} ({_pct(mm['drop_run'] + mm['insert_run'], 2)}). The drops and runs of the plain "
      "layer were column jumps and are gone; the splits and merges are the OCR's and remain. The split rate is higher than in the "
      "plain layer; in the one development issue traced, that was because a word broken at a line end is now followed by its own "
      "second half, where the plain layer followed it with a word of the next column (counted there as a drop or a merge).")
    w("")
    w(f"**Why the median longest stretch stays low ({_fmt(H[FINAL_READER]['median_longest_stretch_per_issue'], 0)} words).** Most of "
      "the 135 issues reprint only a short passage of their reference (a quotation, a paragraph of a message). On the held-out "
      f"half {nat['issues_eligible']} of 67 issues print a passage long enough to hold a B3 key (975 words with shared 5-grams in "
      f"each third); on the development half {natd['issues_eligible']} of 68. M8.44's median of 64 measured the length of the "
      "reprints as much as the order of the columns.")
    w("")
    w("**What still breaks a stretch** (seen on the development half, by tracing stretches to page and column): the text now runs "
      "from column to column in reference order, but at the foot of one column and the head of the next the OCR is often "
      "unreadable, and 100 to 300 reference words are missing between the last shared 5-gram of one column and the first of the "
      "next; and inside a column the word count changes at the event rate above.")
    w("")
    w("Development half, for comparison (the reader was tuned on it): longest stretch "
      f"{D[FINAL_READER]['longest_stretch']:,} (archive order {D['archive']['longest_stretch']:,}), share in stretches of 975+ "
      f"{_pct(D[FINAL_READER]['share_in_stretches_ge_975'])} ({_pct(D['archive']['share_in_stretches_ge_975'])}), event rate "
      f"{_pct(D[FINAL_READER]['event_rate'], 2)} ({_pct(D['archive']['event_rate'], 2)}).")
    w("")
    w("## Provisional null and threshold (B3-shaped synthetic ciphers; no real cipher)")
    w("")
    g = N["gpd"]
    w(f"- **How it was built.** `newspapers_scan.synth_cipher` (B3's length and number distribution, an English plaintext, "
      f"Beale-style slips, keyed on a pool book that the issues do not reprint; M8.44's null pool) scanned by the matcher over "
      f"the rebuilt text of each of the {N['issues']} pilot issues, with a hyphenated word counted as one word and as two, "
      f"{N['rounds_per_issue_and_convention']} different ciphers each.")
    w(f"- **Size.** {N['unit_scans']:,} unit scans, {N['candidates']:,} candidates. Stage B's B3 family would be "
      f"{N['family']['issues']:,} issues x 2 conventions = {N['family']['units']:,} units, K = {N['family']['K']:,} windows (sized "
      f"from M8.44's word counts of the same issues; tier rest was not read). The null is {_pct(N['share_of_family_units'], 0)} of "
      f"that unit count, but drawn from 135 issue texts, each scanned ten times with different ciphers. M8.44's B3 null was 632 "
      f"units for 6,318.")
    w(f"- **Threshold.** GPD above the 99th percentile, alpha = 0.01 over K: point {g['T_point']:.2f}, bootstrap upper 95% "
      f"{g['T_up95']:.2f}; the null's own highest rz is {g['max']:.2f} (five highest unit maxima {N['five_highest_unit_maxima']}). "
      f"**Provisional threshold: rz >= {N['threshold']}**, the larger of the upper 95% value and the null's maximum (M8.44's lesson: "
      f"its B1 threshold came out below chance where the fitted value lay below the null's own maximum; here it lies above). "
      f"M8.44's frozen B3 threshold was {N['m844_threshold_B3']:.2f}.")
    w("- **Provisional** because the stage-B rule also asks for one seeded shuffle of each real cipher over every unit, with the "
      "threshold raised to its maximum. That scan was left out here: stage A was told to score no cipher, shuffled or not, "
      "against these texts.")
    w("")
    w("## Natural control for B3 (the gate)")
    w("")
    w(f"M8.44's natural arm: a B3-shaped key (B3's length, homophones weighted like B3's numbers, an English plaintext, slips at 5 "
      f"in 81 ten-word intervals) is numbered on the reference text from a place where the issue is known to print the whole key "
      f"span, and searched in the issue's text. Starts are taken from M8.44's stored record of shared 5-grams in the plain layer, "
      f"so the trials do not depend on this reader: {nat['issues_eligible']} held-out issues with {nat['starts_eligible']:,} "
      f"possible starts. {nat['trials']} trials, each an issue drawn at random and then a start; hyphenated = 1. Found: a candidate "
      f"whose decode matches at least 25% of the planted plaintext has rz at or above the threshold. The same cipher is searched "
      f"in the archive-order text of the issue.")
    w("")
    w("| Text | Found / trials at the provisional threshold | Power (95% interval) | At M8.44's 6.52 | At 7.0 | Key recovered at any rz | "
      "Median rz of recovered keys |")
    w("|---|---|---|---|---|---|---|")
    for name, d in (("**Columns with line-end repair, held-out (the gate)**", f), ("Archive order, held-out, same ciphers", a)):
        w(f"| {name} | {d['found']}/{d['trials']} | {_fmt(d['power'], 2)} ({d['ci95'][0]:.2f}-{d['ci95'][1]:.2f}) | "
          f"{d['at_m844_threshold_6.52']['found']}/{d['trials']} = {_fmt(d['at_m844_threshold_6.52']['power'], 2)} | "
          f"{d['at_7.0']['found']}/{d['trials']} = {_fmt(d['at_7.0']['power'], 2)} | {d['key_recovered_at_any_rz']}/{d['trials']} | "
          f"{_fmt(d['median_rz_of_recovered_keys'], 2)} |")
    mn = M["natural_B3"]
    w(f"| Plain layer, M8.44's own trials in these issues | {mn['found']}/{mn['trials']} (at 6.52) | {_fmt(mn['power'], 2)} "
      f"({mn['ci95'][0]:.2f}-{mn['ci95'][1]:.2f}) | {mn['found']}/{mn['trials']} | - | - | - |")
    fd, ad = natd[FINAL_READER], natd["archive"]
    w(f"| Columns with line-end repair, development half (not the gate) | {fd['found']}/{fd['trials']} | {_fmt(fd['power'], 2)} "
      f"({fd['ci95'][0]:.2f}-{fd['ci95'][1]:.2f}) | {fd['at_m844_threshold_6.52']['found']}/{fd['trials']} | "
      f"{fd['at_7.0']['found']}/{fd['trials']} | {fd['key_recovered_at_any_rz']}/{fd['trials']} | "
      f"{_fmt(fd['median_rz_of_recovered_keys'], 2)} |")
    w(f"| Archive order, development half | {ad['found']}/{ad['trials']} | {_fmt(ad['power'], 2)} ({ad['ci95'][0]:.2f}-{ad['ci95'][1]:.2f}) | "
      f"{ad['at_m844_threshold_6.52']['found']}/{ad['trials']} | {ad['at_7.0']['found']}/{ad['trials']} | "
      f"{ad['key_recovered_at_any_rz']}/{ad['trials']} | {_fmt(ad['median_rz_of_recovered_keys'], 2)} |")
    w("")
    per = f["per_issue_found_of_trials"]
    w("Per held-out issue, found / trials (final reader): " + ", ".join(f"{k} {v[0]}/{v[1]}" for k, v in per.items()) +
      f". The power rests on {nat['issues_with_a_trial']} issues, and the trials within an issue share its pages, so the interval "
      "above (which treats the trials as independent) is too narrow.")
    w("")
    w("## Gate")
    w("")
    w(f"**Not met.** Held-out natural B3 power is {G['found']}/{G['trials']} = {_fmt(G['power'], 2)} at rz >= {G['threshold_rz']} "
      f"(family-wise alpha = 0.01 over K = {N['family']['K']:,}); the gate asks for at least {GATE:.2f}. No choice of threshold "
      f"changes this: with no threshold at all, the key is among the candidates in {f['key_recovered_at_any_rz']} of {f['trials']} "
      f"trials ({_fmt(f['key_recovered_at_any_rz'] / max(1, f['trials']), 2)}). Stage B was "
      "not started. By the brief the workstream stops at **too weak to decide**; the coordinator records the decision.")
    w("")
    w("## What would raise it")
    w("")
    w("Measured here:")
    w("")
    w(f"- Column order alone moved the natural power from {_fmt(a['power'], 2)} to {_fmt(f['power'], 2)} and the share of keys "
      f"recovered at any rz from {a['key_recovered_at_any_rz']}/{a['trials']} to {f['key_recovered_at_any_rz']}/{f['trials']}. "
      "Order is no longer the main loss.")
    w(f"- The event rate inside stretches is {_pct(H[FINAL_READER]['event_rate'], 2)}. M8.44's synthetic arm (a key in perfect "
      "order, re-noised at 6.4% to 13.6%) found 0.05 to 0.45 of B3 keys per title-year of these papers, 0.19 pooled; its book "
      "groups reach 0.73 and 0.92 in the natural arm at event rates of 1.4% and 0.8%, and 0.17 at 2.2%. So even a perfect reader "
      "would leave this OCR below the gate.")
    w("")
    w("Inferred, not measured:")
    w("")
    w(f"- **Word repair with a dictionary.** Splits and merges are {_pct((hm['split'] + hm['merge']) / H[FINAL_READER]['event_rate'], 0)} "
      "of the remaining events. Joining two neighboring "
      "tokens that are not words but form one, and cutting a token that is two words, could remove a large part of them; the "
      "line-end repair here did that for line ends only and took the rate from "
      f"{_pct(H['columns']['event_rate'], 2)} to {_pct(H[FINAL_READER]['event_rate'], 2)}. Whether the rate can reach the 1% to 1.5% "
      f"at which the matcher has shown power is not known; the wrong-first-letter rate ({_pct(H[FINAL_READER]['wrong_first_letter'], 1)}) "
      "would stay.")
    w("- **A matcher that re-synchronizes.** The unreadable passages at column ends cost a key its count for good. A statistic "
      "that scores the part of a key lying inside one column, or that allows one free offset per column break, would not need "
      "975 words in a row. That is a new statistic with its own null, not a setting of the present one.")
    w("- **The leaning-gutter failure** seen on one of six pages can be fixed (take the lean of a placed gutter from the page's "
      "strong chains only when they agree, else zero). It would help the pages it spoils and is small beside the two points above.")
    w("- A second OCR of the page images would address all of it; by the brief it is not proposed (about 240 MB per issue).")
    w("")
    w("## Deviations from the brief")
    w("")
    w("1. **Gutters from word boxes, not line boxes.** The OCR's lines cross columns on many pages; the brief's line-box "
      "distribution would have found no gutter there. Line boxes are used only to keep the words of one OCR line together inside "
      "a column.")
    w("2. **A fifth step, line-end repair with the project's lexicon**, beyond \"line-end hyphens joined\". It was built and chosen "
      "on the development half; the reader without it is reported beside it.")
    w("3. **The provisional null has no shuffled real cipher** (see above), and scans each pilot issue ten times with different "
      "synthetic ciphers because only the 135 pilot issues may be read in this stage.")
    w("4. **Natural trials are placed from M8.44's record** of the plain layer, 200 on the held-out half, drawn per issue and then "
      "per start; hyphenated = 1 only. A development-half run of the same design is reported and is not part of the gate.")
    w("5. **The check by eye is of drawings of the boxes**, since the page images were not downloaded.")
    w("6. **A second order measure (`runs`)** is reported beside M8.44's stretches.")
    w("7. **Stage B's family size** is taken from M8.44's word counts of the plain layer, not from tier rest.")
    w("8. The hOCR cache was built twice (the second time keeping character positions); both times from the pilot tier only. No "
      "network request was made and the running download was not touched.")
    w("")
    w("## What would change the verdict")
    w("")
    w("- A text of these issues with an event rate near 1% (a new OCR, or a repair that is shown on held-out reprints to get "
      "there), read in column order by this reader.")
    w("- A matcher statistic that survives a lost passage at each column break, with a null and a natural control of its own.")
    w("- More natural trials would narrow the interval but not move the estimate across 0.50: the key is recovered at all in "
      f"{f['key_recovered_at_any_rz']} of {f['trials']} trials.")
    w("")
    w("## Files")
    w("")
    w("- Code: `beale/m853_news_columns.py` (`split`, `parse`, `text`, `order`, `freeze_reader`, `render`, `null`, `natural`, "
      "`report`); runner `beale/m853_run.sh` (two workers).")
    w("- `results/news_columns.json`: every figure above, the split, the reader's constants, the null, the trials' summary.")
    w("- `data/derived/news_columns/` (untracked): `split.json` and `reader_frozen.json` (both committed by force), `lines/` (box "
      "cache), `text/<reader>/` (rebuilt texts), `order_<reader>.jsonl`, `windows_<reader>.jsonl`, `null/`, `null.part*.jsonl`, "
      "`natural_<half>.part*.jsonl`, `eye/`, `run.log`.")
    w("- To reproduce: `split`, `beale/m853_run.sh parse`, `text` and `order` for each reader and half, `freeze_reader`, "
      "`beale/m853_run.sh natural --half held`, `beale/m853_run.sh null`, `beale/m853_run.sh natural --half dev`, `report`; "
      "every Python process with `-I`.")
    RES_MD.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(L[0])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("--part", default="0/1")
    ap.add_argument("--reader", default="columns")
    ap.add_argument("--half", default="dev")
    ap.add_argument("--n", type=int, default=0)
    ap.add_argument("--pages", default="")
    a = ap.parse_args(argv)
    cmds = {k[4:]: v for k, v in globals().items() if k.startswith("cmd_")}
    cmds[a.cmd](a)


if __name__ == "__main__":
    main()
