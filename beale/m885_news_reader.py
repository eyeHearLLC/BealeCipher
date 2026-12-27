"""M8.85 (H303), phase 1: does any reader other than tesseract read the 1801-1810 Alexandria and
Petersburg newspapers well enough for a key scan? Readers that need no download are measured on
M8.83's held page images only, in 30 windows of 50 reference words (M8.83's 10 hand-checked windows
and 20 more drawn by seed 885), with M8.83's error measure (M8.44's window counts). B3 and B1 part 2
power are projected with M8.44's synthetic arm as in M8.83. No real cipher is scored.

Pre-registration: results/news_reader.md and data/derived/news_reader/preregistration.json, committed
before any reader is measured.

Method of measuring a reader on a window ("substitution"): the window's lines of tesseract's
column-order text (M8.83's tess_cols lines) are cropped from the page image; the reader reads the crop;
its lines replace tesseract's lines in the issue's text; the issue's text is rebuilt exactly as M8.83
built it; and the 50 reference words are counted by a copy of M8.44's window loop with the window's
origin fixed at the drawn reference word. Substituting tesseract's own lines must reproduce M8.83's
stored window rows exactly (checked by `control`).

    .venv/bin/python -I beale/m885_news_reader.py draw          # the 30 windows (no reader involved)
    .venv/bin/python -I beale/m885_news_reader.py crops         # crops, full size and for viewing
    .venv/bin/python -I beale/m885_news_reader.py control       # identity substitution = M8.83's rows
    beale/m885_vision.sh                                         # Apple Vision, outside the sandbox
    .venv/bin/python -I beale/m885_news_reader.py measure
    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m885_news_reader.py project --reader <r> --arm <a>
    .venv/bin/python -I beale/m885_news_reader.py report

Imports (never edits) M8.83 (beale/m883_news_reocr.py), M8.44, M8.53 and M8.8's matcher.
Writes data/derived/news_reader/ and results/news_reader.json.
"""
import argparse
import gzip
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from beale import m883_news_reocr as M883  # noqa: E402

DER = ROOT / "data/derived/news_reader"
CROPS = DER / "crops"
VIEW = DER / "view"
READ = DER / "read"            # one file per reader: <reader>.json {crop name: [lines]}
LOG = DER / "run.log"
STOP = DER / "STOP"
PREREG = DER / "preregistration.json"
RES_JSON = ROOT / "results/news_reader.json"

SEED = 885
N_EXTRA = 20
VIEW_W = 1500
T_B3, T_B3_ALSO, T_B1P2 = M883.T_B3, M883.T_B3_ALSO, M883.T_B1P2
GATE = 0.50
TESS_POOLED = 0.078            # M8.83: tesseract column order, pooled over its 4,449 good-window words
READERS = ("claude_vision", "apple_vision", "apple_vision_lc")
ARM_IDS = {"b3_point": 2, "b3_hi": 4, "b1p2_point": 5}
READER_IDS = {"claude_vision": 1, "apple_vision": 2, "apple_vision_lc": 3}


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


# =========================================================================== draw
def draw():
    """M8.83's 10 hand-checked windows, then 20 more of tesseract's good 50-word windows, drawn by seed
    885 from those not already drawn. -> [{name, id, ref, rs, set, m883_row}]."""
    V = M883._V()
    hc = M883.handcheck_windows()
    key = lambda r: (r["id"], r["ref"], r["ref_start"] + 50 * r["win"])
    taken = {key(r) for r in hc}
    pool = sorted((r for r in M883.windows("tess_cols") if V._good(r) and r["n_true"] == 50 and key(r) not in taken),
                  key=key)
    rng = np.random.default_rng([SEED, 1])
    extra = [pool[i] for i in rng.permutation(len(pool))[:N_EXTRA]]
    out = []
    for k, r in enumerate(hc + extra):
        out.append({"name": f"w{k:02d}_{r['id']}", "id": r["id"], "ref": r["ref"], "rs": r["ref_start"] + 50 * r["win"],
                    "set": "handcheck" if k < len(hc) else "extra", "pool_size": len(pool) + len(hc),
                    "m883_row": {q: v for q, v in r.items() if q not in ("id", "group", "ref")}})
    return out


def cmd_draw(args):
    W = draw()
    jdump(W, DER / "windows.json", indent=1)
    for w in W:
        print(w["name"], w["ref"], w["rs"], w["set"])


def windows_drawn():
    return json.loads((DER / "windows.json").read_text())


# =========================================================================== text, alignment
def stored_lines(tid):
    with gzip.open(M883.TEXT / "tess_cols" / f"{tid}.lines.json.gz", "rt", encoding="utf-8") as f:
        return json.load(f)          # [[line, page index, [boxes] or None], ...]


def running_text(lines):
    """M8.83's issue_text for tess_cols, from its stored (already repaired) lines; reader lines inserted
    in place go through the same repair of line ends."""
    C = M883._C()
    from beale import period_units as PU
    lines, _ = C.repair_line_ends(list(lines))
    return PU.ocr_running_text("\n".join(lines))


def tokens(text):
    from beale import newspapers_ocr as NO
    return NO.norm_tokens(text, False)


_IDX = {}


def _index():
    if not _IDX:
        V = M883._V()
        from beale import newspapers_ocr as NO
        rt, index = V._news_index()
        _IDX.update(rt=rt, index=index, kern=NO._align_kernels())
    return _IDX["rt"], _IDX["index"], _IDX["kern"]


def _segment(otoks, ref, rs, re_):
    """The reprint segment (M8.44's find_reprints on folded tokens) of `ref` that holds [rs, re_)."""
    V = M883._V()
    from beale import newspapers_ocr as NO
    rt, index, _ = _index()
    best = None
    for rf, cl in NO.find_reprints(V._fold(otoks), index):
        if rf != ref:
            continue
        i0, j0 = cl[0]
        i1, j1 = cl[-1][0] + NO.NG, cl[-1][1] + NO.NG
        if j0 <= rs and j1 >= re_ and (best is None or len(cl) > best[0]):
            best = (len(cl), i0, i1, j0, j1)
    return best[1:] if best else None


def window_counts(otoks, ref, rs, seg=None):
    """M8.44's _news_windows loop (copied, unchanged in every count) for one window of 50 reference
    words starting at reference word rs, inside the reprint segment that holds it (found here, or
    given as seg = (i0, i1, j0, j1)). -> (counts, span) where span = (first, last) OCR token index
    aligned in the window."""
    from beale import newspapers_ocr as NO
    rt, index, (lev, align) = _index()
    if seg is None:
        seg = _segment(otoks, ref, rs, rs + NO.WIN)
    if seg is None:
        return None, None
    i0, i1, j0, j1 = seg
    R, lR = NO._codes(rt[ref][j0:j1])
    O, lO = NO._codes(otoks[i0:i1])
    ops, ri, oi = align(R, lR, O, lO)
    off = rs - j0
    W_ = defaultdict(int)
    st = {"op": -1, "len": 0, "w": 0}
    bs = []

    def flush():
        if st["op"] in (1, 2) and st["len"] and st["w"] == 0:
            W_[("drop" if st["op"] == 1 else "insert") + ("_run" if st["len"] >= 3 else "")] += st["len"]
    for op, a_, b_ in zip(ops, ri, oi):
        w = (int(max(a_, 0)) - off) // NO.WIN
        if w == 0 and b_ >= 0:
            bs.append(int(b_))
        if op in (1, 2):
            if op == st["op"]:
                st["len"] += 1
            else:
                flush()
                st.update(op=op, len=1, w=w)
            continue
        flush()
        st.update(op=-1, len=0)
        if w != 0:
            continue
        if op == 0:
            rw, ow = rt[ref][j0 + a_], otoks[i0 + b_]
            W_["pair"] += 1
            d = lev(R[a_], lR[a_], O[b_], lO[b_], O[b_], 0) / max(lR[a_], lO[b_], 1)
            if d <= NO.NEAR:
                W_["near"] += 1
            W_["init_ok" if rw[:1] == ow[:1] else "init_bad"] += 1
            W_["exact"] += int(rw == ow)
        elif op == 3:
            L = lO[b_ - 1] + lO[b_]
            d = lev(R[a_], lR[a_], O[b_ - 1], lO[b_ - 1], O[b_], lO[b_]) / max(lR[a_], L, 1)
            W_["split" if d <= NO.SPLIT_NEAR else "split_bad"] += 1
        else:
            L = lR[a_ - 1] + lR[a_]
            d = lev(O[b_], lO[b_], R[a_ - 1], lR[a_ - 1], R[a_], lR[a_]) / max(lO[b_], L, 1)
            W_["merge" if d <= NO.SPLIT_NEAR else "merge_bad"] += 1
    flush()
    W_["n_true"] = min(NO.WIN, j1 - rs)
    return dict(W_), ((i0 + min(bs), i0 + max(bs)) if bs else None)


def _line_of_token(lines, k):
    """Smallest line count L such that the running text of lines[:L] has more than k tokens."""
    lo, hi = 0, len(lines)
    while lo < hi:
        mid = (lo + hi) // 2
        if len(tokens(running_text([x[0] for x in lines[:mid]]))) > k:
            hi = mid
        else:
            lo = mid + 1
    return lo - 1


# =========================================================================== crops
def crop_plan(w):
    """Lines (tess_cols) that hold the window's aligned tokens, one line of margin each side, split
    into blocks of consecutive lines on one page with overlapping x ranges."""
    lw = stored_lines(w["id"])
    otoks = tokens(running_text([x[0] for x in lw]))
    cnt, span = window_counts(otoks, w["ref"], w["rs"])
    a = max(0, _line_of_token(lw, span[0]) - 1)
    b = min(len(lw) - 1, _line_of_token(lw, span[1]) + 1)
    blocks, cur = [], []
    for li in range(a, b + 1):
        ln, pi, bx = lw[li]
        if not bx:
            cur.append(li)          # a line with no box rides with its block
            continue
        x0, x1 = min(q[0] for q in bx), max(q[2] for q in bx)
        if cur:
            prev = [lw[j] for j in cur if lw[j][2]]
            if prev:
                p = prev[-1]
                px0, px1 = min(q[0] for q in p[2]), max(q[2] for q in p[2])
                if p[1] != pi or x1 < px0 or x0 > px1:
                    blocks.append(cur)
                    cur = []
        cur.append(li)
    if cur:
        blocks.append(cur)
    return {"lines": [a, b], "blocks": blocks, "control_counts": cnt}


def cmd_crops(args):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = 400_000_000
    CROPS.mkdir(parents=True, exist_ok=True)
    VIEW.mkdir(parents=True, exist_ok=True)
    plan = {}
    pages_cache = {}
    for w in windows_drawn():
        P = crop_plan(w)
        lw = stored_lines(w["id"])
        pages = pages_cache.setdefault(w["id"], M883.load_pages(w["id"]))
        P["crops"] = []
        for k, blk in enumerate(P["blocks"]):
            bxs = [q for li in blk for q in (lw[li][2] or [])]
            pi = next(lw[li][1] for li in blk if lw[li][2])
            # the column's extent: median line left/right, so a stray box does not widen the crop
            x0 = int(np.median([min(q[0] for q in lw[li][2]) for li in blk if lw[li][2]]))
            x1 = int(max(np.median([max(q[2] for q in lw[li][2]) for li in blk if lw[li][2]]),
                         np.percentile([q[2] for q in bxs], 90)))
            y0, y1 = min(q[1] for q in bxs), max(q[3] for q in bxs)
            box = [max(0, x0 - 60), max(0, y0 - 12), x1 + 60, y1 + 12]
            name = f"{w['name']}_{k}"
            im = Image.open(M883.IMG / w["id"] / f"{pages[pi]['file']}.jp2")
            c = im.crop(tuple(box)).convert("L")
            c.save(CROPS / f"{name}.png")
            v = c.resize((VIEW_W, max(1, int(c.height * VIEW_W / c.width)))) if c.width > VIEW_W else c
            v.save(VIEW / f"{name}.png")
            P["crops"].append({"name": name, "page": pi, "box": box, "lines": [blk[0], blk[-1]],
                               "size": [c.width, c.height], "view_size": [v.width, v.height]})
        plan[w["name"]] = P
        log(f"crops {w['name']}: lines {P['lines']} blocks {len(P['blocks'])}")
    jdump(plan, DER / "crops.json", indent=1)


# =========================================================================== substitution and measure
def substituted_tokens(w, plan, reader_lines):
    """Issue tokens with the window's crop lines replaced by the reader's lines (None = keep tesseract's)."""
    lw = stored_lines(w["id"])
    lines = [x[0] for x in lw]
    a, b = plan["lines"]
    if reader_lines is None:
        new = lines[a:b + 1]
    else:
        new = []
        for c in plan["crops"]:
            new += [ln for ln in reader_lines[c["name"]] if ln.strip()]
    return tokens(running_text(lines[:a] + new + lines[b + 1:]))


def cmd_control(args):
    """Identity substitution must reproduce M8.83's stored window rows for every drawn window."""
    plan = json.loads((DER / "crops.json").read_text())
    bad = 0
    keys = ("pair", "near", "init_ok", "init_bad", "exact", "split", "split_bad", "merge", "merge_bad",
            "drop", "insert", "drop_run", "insert_run", "n_true")
    out = []
    for w in windows_drawn():
        cnt, _ = window_counts(substituted_tokens(w, plan[w["name"]], None), w["ref"], w["rs"])
        m = w["m883_row"]
        same = all(int(cnt.get(k, 0)) == int(m.get(k, 0)) for k in keys)
        bad += not same
        out.append({"name": w["name"], "same": same})
        if not same:
            print(w["name"], {k: (cnt.get(k, 0), m.get(k, 0)) for k in keys if cnt.get(k, 0) != m.get(k, 0)})
    jdump({"t": now(), "windows": len(out), "reproduced": len(out) - bad, "rows": out}, DER / "control.json", indent=1)
    print(f"control: {len(out) - bad}/{len(out)} windows reproduce M8.83's rows")


EVENTS = ("split", "merge", "drop", "insert", "drop_run", "insert_run")
BROAD = EVENTS + ("split_bad", "merge_bad")


def summarize_rows(rows):
    n = sum(r["n_true"] for r in rows)
    ev = sum(r.get(k, 0) for r in rows for k in EVENTS)
    br = sum(r.get(k, 0) for r in rows for k in BROAD)
    io, ib = sum(r.get("init_ok", 0) for r in rows), sum(r.get("init_bad", 0) for r in rows)
    m = {k: sum(r.get(k, 0) for r in rows) for k in EVENTS}
    tot = sum(m.values())
    runs = m["drop_run"] + m["insert_run"]
    mix = ({"split": m["split"] / tot, "merge": m["merge"] / tot, "drop": (m["drop"] + runs / 2) / tot,
            "insert": (m["insert"] + runs / 2) / tot} if tot else {"split": 0.5, "merge": 0.5, "drop": 0.0, "insert": 0.0})
    return {"words": n, "events": ev, "rate": round(ev / n, 5) if n else None, "broad_events": br,
            "broad_rate": round(br / n, 5) if n else None,
            "wrong_first_letter": round(ib / (io + ib), 5) if io + ib else None,
            "exact": round(sum(r.get("exact", 0) for r in rows) / n, 4) if n else None,
            "good_windows": sum(1 for r in rows if M883._V()._good(r)), "windows": len(rows),
            "mix_counts": m, "mix": mix}


def boot(rows, by, n=2000, seed=SEED, key="rate"):
    """95% interval of the pooled rate, resampling windows or issues."""
    ks = EVENTS if key == "rate" else BROAD
    g = defaultdict(lambda: [0.0, 0.0])
    for i, r in enumerate(rows):
        u = r["id"] if by == "issue" else i
        g[u][0] += sum(r.get(k, 0) for k in ks)
        g[u][1] += r["n_true"]
    us = sorted(g)
    E = np.array([g[u][0] for u in us])
    N = np.array([g[u][1] for u in us])
    rng = np.random.default_rng([seed, 2, 0 if by == "issue" else 1])
    k = rng.integers(0, len(us), (n, len(us)))
    rr = E[k].sum(1) / N[k].sum(1)
    return [round(float(np.quantile(rr, 0.025)), 5), round(float(np.quantile(rr, 0.975)), 5)]


def boot_ratio(rows_a, rows_t, n=2000, seed=SEED):
    """95% interval (windows resampled, paired) of reader rate / tesseract rate on the same windows."""
    Ea = np.array([sum(r.get(k, 0) for k in EVENTS) for r in rows_a], float)
    Et = np.array([sum(r.get(k, 0) for k in EVENTS) for r in rows_t], float)
    rng = np.random.default_rng([seed, 3])
    k = rng.integers(0, len(Ea), (n, len(Ea)))
    rr = Ea[k].sum(1) / np.maximum(Et[k].sum(1), 1)
    return [round(float(np.quantile(rr, 0.025)), 4), round(float(np.quantile(rr, 0.975)), 4)]


def tess_segment(w, plan):
    """The reprint segment that holds the window in tesseract's own text (the identity substitution,
    which reproduces M8.83's rows), with its token count."""
    ot = substituted_tokens(w, plan, None)
    return _segment(ot, w["ref"], w["rs"], w["rs"] + 50), len(ot)


def reader_counts(w, plan, L):
    """Deviation 1 (see the report): the window is counted in M8.83's segment, not one found afresh
    in the reader's text. The reader's text differs from tesseract's only in the replaced lines, so
    the segment keeps its start and reference range, and its end moves by the change in token count."""
    (i0, i1, j0, j1), n_t = tess_segment(w, plan)
    ot = substituted_tokens(w, plan, L)
    return window_counts(ot, w["ref"], w["rs"], seg=(i0, i1 + len(ot) - n_t, j0, j1))


def reader_lines(reader):
    p = READ / f"{reader}.json"
    return json.loads(p.read_text()) if p.exists() else None


def cmd_measure(args):
    plan = json.loads((DER / "crops.json").read_text())
    W = windows_drawn()
    out = {"t": now(), "readers": {}}
    trows = [{"id": w["id"], "name": w["name"], **w["m883_row"]} for w in W]
    out["readers"]["tesseract"] = {"rows": trows, "summary": summarize_rows(trows)}
    for rd in READERS:
        L = reader_lines(rd)
        if not L:
            continue
        rows = []
        for w in W:
            if any(c["name"] not in L for c in plan[w["name"]]["crops"]):
                continue
            cnt, _ = reader_counts(w, plan[w["name"]], L)
            rows.append({"id": w["id"], "name": w["name"], "set": w["set"], **(cnt or {"n_true": 50, "unaligned": 1})})
        if not rows:
            continue
        names = {r["name"] for r in rows}
        tr = [r for r in trows if r["name"] in names]
        S = summarize_rows(rows)
        St = summarize_rows(tr)
        ratio = S["events"] / St["events"] if St["events"] else None
        out["readers"][rd] = {
            "rows": rows, "summary": S, "tesseract_same_windows": St,
            "ci95_windows": boot(rows, "window"), "ci95_issues": boot(rows, "issue"),
            "broad_ci95_windows": boot(rows, "window", key="broad"),
            "ratio_to_tesseract": round(ratio, 4) if ratio is not None else None,
            "ratio_ci95": boot_ratio(rows, tr),
            "by_set": {s: summarize_rows([r for r in rows if r["set"] == s]) for s in ("handcheck", "extra")},
            "rate_scaled": round(TESS_POOLED * ratio, 5) if ratio is not None else None,
        }
        out["readers"][rd]["gate_rate"] = max(S["rate"], out["readers"][rd]["rate_scaled"] or 0)
        print(rd, json.dumps({k: out["readers"][rd][k] for k in ("ci95_windows", "ratio_to_tesseract", "gate_rate")}),
              json.dumps({k: S[k] for k in ("words", "events", "rate", "broad_rate", "wrong_first_letter", "exact")}),
              "| tesseract same windows", St["rate"], St["broad_rate"], St["wrong_first_letter"])
    jdump(out, DER / "measure.json", indent=1)


# =========================================================================== projection (M8.83's arm)
def arms(reader):
    M = json.loads((DER / "measure.json").read_text())["readers"][reader]
    S = M["summary"]
    r = max(M["gate_rate"], 1e-4)
    hi = max(M["ci95_windows"][1], r)
    return {"b3_point": ("B3", r, S["wrong_first_letter"], S["mix"], 200),
            "b3_hi": ("B3", hi, S["wrong_first_letter"], S["mix"], 100),
            "b1p2_point": ("B1_part2", r, S["wrong_first_letter"], S["mix"], 200)}


def cmd_project(args):
    """M8.83's cmd_project (M8.44's m_syn arm) with this reader's rate, wrong-first-letter rate and mix;
    copied so that it reads and writes this workstream's files. Seeds default_rng([885, 3, reader, arm, trial])."""
    V = M883._V()
    from beale import drift_refine as D
    from beale import m836_period_targets as M1
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    tgt, rr, gg, mix, N = arms(args.reader)[args.arm]
    part, nparts = (int(x) for x in args.part.split("/"))
    T = V.targets()
    c = T[tgt]
    n, nmax = len(c), int(c.max())
    wts = D.number_weights(c, nmax)
    members = [r for r in V.items() if r["kind"] == "news"]
    el = [r for r in members if r["n1"] >= nmax + V.MATCH_SLACK + 1700]
    P = V.pool(-6)
    PL = M1.plain_pool()
    outp = DER / f"proj_{args.reader}_{args.arm}.part{part}.jsonl"
    done = {r["trial"] for f in DER.glob(f"proj_{args.reader}_{args.arm}.part*.jsonl") for r in jl(f)}
    t0 = time.time()
    with outp.open("a") as fo:
        for trial in range(N):
            if trial % nparts != part or trial in done:
                continue
            if STOP.exists():
                log("project: STOP")
                return
            rng = np.random.default_rng([SEED, 3, READER_IDS[args.reader], ARM_IDS[args.arm], trial])
            for _ in range(20):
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
                fo.write(json.dumps({"trial": trial, "reader": args.reader, "arm": args.arm, "target": tgt,
                                     "id": r["id"], "r": rr, "g": gg, **m}) + "\n")
                fo.flush()
                break
    log(f"project {args.reader} {args.arm} part {part}: {time.time() - t0:.0f}s")


def proj_summary():
    out = {}
    V = M883._V()
    for f in sorted(DER.glob("proj_*.part*.jsonl")):
        rows = jl(f)
        if not rows:
            continue
        k = f"{rows[0]['reader']}/{rows[0]['arm']}"
        out.setdefault(k, []).extend(rows)
    res = {}
    for k, rows in out.items():
        tgt = rows[0]["target"]
        ths = (T_B3,) + T_B3_ALSO if tgt == "B3" else (T_B1P2, 7.0)
        rz = [r["rz_key"] for r in rows]
        cell = {}
        for t in ths:
            n = sum(1 for x in rz if x is not None and x >= t)
            cell[str(t)] = {"found": n, "trials": len(rz), "power": round(n / len(rz), 3), "ci95": V.wilson(n, len(rz))}
        res[k] = {"target": tgt, "r": rows[0]["r"], "g": rows[0]["g"], "trials": len(rows), "at": cell,
                  "key_recovered_at_any_rz": sum(1 for x in rz if x is not None)}
    return res


N_ISSUES = 2213
N_PAGES = 8852                      # 4 pages per issue (M8.83's zips; the survey counted 8,852)
PAGE_PX = 10600 * 14700             # 800 dpi page, M8.83
IMAGES_BYTES = 352_960_619_781      # all 2,213 JP2 zips (M8.83 / manifests_m882_m884)
# Claude prices per million tokens (input, output), read by the survey from the provider's pricing page
# on 2026-12-10; the batch interface halves them.
PRICES = {"opus_5.5": (4.0, 20.0), "sonnet_5.5": (2.0, 10.0), "haiku_5.5": (0.10, 0.50)}


def cmd_cost(args):
    """Time and cost of reading all 2,213 issues, scaled from the 30 windows."""
    import math
    import statistics as st
    plan = json.loads((DER / "crops.json").read_text())
    crops = [c for v in plan.values() for c in v["crops"]]
    toks = [len(tokens(p.read_text(encoding="utf-8"))) for p in sorted((M883.TEXT / "tess_cols").glob("*.txt"))]
    words_issue = st.mean(toks)
    words_all = words_issue * N_ISSUES
    L = reader_lines("claude_vision")
    words = sum(len(" ".join(v).split()) for v in L.values())
    chars = sum(len(x) + 1 for v in L.values() for x in v)
    img_tok = sum(math.ceil(c["view_size"][0] / 28) * math.ceil(c["view_size"][1] / 28) for c in crops)
    scale = st.mean(c["view_size"][0] / c["size"][0] for c in crops)
    t = [int(x.split()[0]) for x in (READ / "claude_times.log").read_text().splitlines()]
    wall = int((READ / "claude_end.txt").read_text()) - int((READ / "claude_start.txt").read_text())
    out_tok_word = chars / 4 / words
    page_tok = PAGE_PX * scale ** 2 / 784
    in_all = {"by_words": words_all * img_tok / words, "by_area": page_tok * N_PAGES}
    out_all = words_all * out_tok_word * 1.1          # 10% for overlapping tiles
    cl = {"windows": 30, "crops": len(crops), "words_transcribed": words, "output_chars": chars,
          "image_tokens": img_tok, "image_tokens_per_word": round(img_tok / words, 2),
          "output_tokens_per_word": round(out_tok_word, 2), "wall_seconds": wall,
          "words_per_second_serial": round(words / wall, 1), "view_scale": round(scale, 3),
          "page_image_tokens_at_that_scale": round(page_tok),
          "full_run_input_tokens": {k: round(v) for k, v in in_all.items()}, "full_run_output_tokens": round(out_all),
          "full_run_serial_hours": round(words_all / (words / wall) / 3600),
          "full_run_usd": {m: {"standard": round(max(in_all.values()) / 1e6 * a + out_all / 1e6 * b),
                               "batch": round((max(in_all.values()) / 1e6 * a + out_all / 1e6 * b) / 2)}
                           for m, (a, b) in PRICES.items()},
          "note": "only Opus 5.5 was measured; Sonnet and Haiku prices are context, not measured readers"}
    av = {}
    for n in ("apple_vision", "apple_vision_lc"):
        d = json.loads((READ / f"{n}.raw.json").read_text())
        s = sorted(d["secs"].values())
        warm = st.median(s)
        av[n] = {"total_seconds": round(sum(s), 2), "median_seconds_per_crop": round(warm, 3),
                 "first_call_seconds": round(max(s), 2), "seconds_per_word_warm": round(warm * len(crops) / words, 5),
                 "full_run_hours_recognition": round(words_all * warm * len(crops) / words / 3600, 1)}
    out = {"t": now(), "issues": N_ISSUES, "pages": N_PAGES, "words_per_issue_mean": round(words_issue),
           "words_all_issues": round(words_all), "images_bytes": IMAGES_BYTES,
           "m883_fetch_rate_bytes_per_s": round(3_323_603_134 / (91 * 60)),
           "images_fetch_hours_at_m883_rate": round(IMAGES_BYTES / (3_323_603_134 / (91 * 60)) / 3600),
           "claude_vision": cl, "apple_vision": av}
    jdump(out, DER / "cost.json", indent=1)
    print(json.dumps(out, indent=1))


def cmd_report(args):
    M = json.loads((DER / "measure.json").read_text())
    P = proj_summary()
    gates = {}
    for rd in READERS:
        p = P.get(f"{rd}/b3_point", {}).get("at", {}).get(str(T_B3), {}).get("power")
        if p is not None:
            gates[rd] = {"power": p, "met": p >= GATE}
    cost = json.loads((DER / "cost.json").read_text()) if (DER / "cost.json").exists() else None
    out = {"workstream": "M8.85 (H303) phase 1", "t": now(), "preregistration": json.loads(PREREG.read_text()),
           "control": json.loads((DER / "control.json").read_text()) if (DER / "control.json").exists() else None,
           "measure": {rd: {k: v for k, v in d.items() if k != "rows"} for rd, d in M["readers"].items()},
           "per_window": {rd: d["rows"] for rd, d in M["readers"].items()},
           "projection": P, "gate": gates, "cost": cost}
    jdump(out, RES_JSON, indent=1)
    print(json.dumps({"gate": gates, "projection": {k: (v["r"], v["g"], v["at"]) for k, v in P.items()}}, indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in ("draw", "crops", "control", "measure", "cost", "report"):
        sp.add_parser(name)
    p = sp.add_parser("project")
    p.add_argument("--reader", required=True)
    p.add_argument("--arm", required=True)
    p.add_argument("--part", default="0/1")
    a = ap.parse_args(argv)
    globals()["cmd_" + a.cmd](a)


if __name__ == "__main__":
    main()
