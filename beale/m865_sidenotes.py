"""M8.65 (ledger H283): counts that take in the side notes of the held Hening and Statutes at Large texts.

The held scans (M8.37, results/period_web.md) drop the side notes of Hening (W023: 144,267 words, the marginal
notes of the hand-keyed HTML) and of the Statutes at Large (W016: 128,897 words in the outer margin of 1,718 of 2,579
ALTO pages). A key numbered on the printed page would count them. Three arrangements of the notes are scanned for
each row (the reading order is unknown, so each is its own hypothesis):

  W023 Hening     row     the note follows the text of its row (the HTML's own cell order)
                  first   the note comes before the text of its row
                  pageend the notes of a page follow the page's last paragraph
  W016 Statutes   line    the OCR's own line order (note words run into the text line beside them)
                  pagestart  the notes of a page, line by line, before the page's text
                  pageend    the same notes after the page's text
Pages where the ALTO word boxes show no gutter keep their notes where the OCR put them in every arrangement.

Stages (all writes under data/derived/sidenotes/ and results/sidenotes.{md,json}):
  texts      build the six arrangements x 16 volumes, cache them, print word counts
  null       shuffled-cipher null (fresh shuffle of each target per stream): histograms of per-start z
  nullfit    thresholds (word z, slip-refinement gain) -> thresholds.json
  controls   planted keys numbered on the arrangement itself (Beale's slips; OCR noise on the Statutes, M8.25 drift on
             Hening) and keys numbered on another arrangement (the cost of guessing the order wrongly)
  freeze     frozen.json + pre-registration; commit it before `scan`
  scan       the real ciphers (refuses to run before the freeze mark)
  report     results/sidenotes.{md,json}

    NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m865_sidenotes.py <stage>      (-I: the inputs are downloads)
`touch data/derived/sidenotes/STOP` stops a stage after the current unit.
"""
import argparse
import html
import json
import re
import sys
import time
import zlib
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import m837_period_web as M37  # noqa: E402

DER = ROOT / "data/derived/sidenotes"
TEXT_DIR = DER / "text"
STOP = DER / "STOP"
LOG = DER / "run.log"
FROZEN = DER / "frozen.json"
MARK = DER / "FREEZE_COMMIT"
RES_MD = ROOT / "results/sidenotes.md"
RES_JSON = ROOT / "results/sidenotes.json"
SEED = 865
ALPHA_FW = 0.01
GROUPS = ("sliding word counts", "slip-refinement gain")
ALPHA_G = ALPHA_FW / len(GROUPS)
Z_FLOOR = 7.0
REFINE_MIN_WORDS = 20_000
REFINE_TOP = 3
SLIDE_WIN = 12
DRIFT10 = 0.033
TARGETS = ("B3", "B1", "B1_part2", "B1_in_key")
CTL_TARGETS = ("B3", "B1", "B1_part2")
VARIANTS = {"W023": ("row", "first", "pageend"), "W016": ("line", "pagestart", "pageend")}
ROWNAME = {"W023": "Hening's Statutes (hand-keyed HTML)", "W016": "U.S. Statutes at Large vols. 1-3 (ALTO OCR)"}
N_ARM = {"W023": {"slip": 3, "drift": 3, "exact": 1}, "W016": {"slip": 8, "noisy": 8, "exact": 2}}
BAND_ARM = {"W023": "drift", "W016": "noisy"}
N_CROSS = 2
NULL_SHUFFLES = 2


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def log(msg):
    DER.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:
        f.write(f"{now()} {msg}\n")
    print(msg, flush=True)


def jl(p):
    return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()] if Path(p).exists() else []


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def band(p):
    return "closed" if p >= 0.80 else "evidence against" if p >= 0.50 else "too weak to decide"


# ---------------------------------------------------------------------------------------------- builders
class _HeningN(M37._Hening):
    """M8.37's parser, with each marginal note put back into its paragraph between control characters."""

    def handle_data(self, data):
        n0 = len(self.margin_buf)
        super().handle_data(data)
        if len(self.margin_buf) > n0:
            self.cur.append(" \x01 " + self.margin_buf[-1].strip() + " \x02 ")


_NOTE = re.compile(r"\x01(.*?)\x02", re.S)


def build_hening_variant(paths, v):
    out, st = [], Counter()
    for p in paths:
        h = _HeningN()
        h.feed(p.read_text(encoding="cp1252", errors="replace"))
        h.close()
        h.para()
        st.update(h.n)
        out += h.out
    lines, ff, buf = [], False, []

    def flush():
        if buf:
            lines.append(re.sub(r"\s+", " ", " ".join(buf)).strip())
            buf.clear()
    for s in out:
        if s == "\f":
            if v == "pageend":
                flush()
            ff = True
            continue
        notes = [re.sub(r"\s+", " ", n).strip() for n in _NOTE.findall(s)]
        body = re.sub(r"\s+", " ", _NOTE.sub(" ", s)).strip()
        if v == "row":
            para = re.sub(r"\s+", " ", re.sub(r"[\x01\x02]", " ", s)).strip()
        elif v == "first":
            para = re.sub(r"\s+", " ", " ".join(notes) + " " + body).strip()
        else:
            para = body
            buf.extend(notes)
        if para:
            lines.append(("\f" if ff else "") + para)
            ff = False
    if v == "pageend":
        flush()
    return "\n".join(lines), dict(st)


def build_alto_variant(paths, v):
    """M8.37's build_alto, with the notes kept: where the page has a gutter, `line` keeps the OCR's line order,
    `pagestart` / `pageend` take the words beyond the gutter out of the lines and set them, line by line, before or
    after the page's text. A page with no gutter is unchanged in every arrangement."""
    out, st = [], Counter()
    for p in paths:
        lines, W, H = M37.alto_page(p.read_text(encoding="utf-8", errors="replace"))
        body = [ln for ln in lines if ln]
        if not body:
            st["empty_pages"] += 1
            continue
        first = body[0]
        ftxt = " ".join(w[0] for w in first)
        if H == H and first[0][3] < 0.08 * H and (M37._SAL_HEAD.search(ftxt) or len(first) <= 3) and len(first) <= 14:
            lines = lines[lines.index(first) + 1:]
            st["running_heads"] += 1
        g = M37.margin_gutter(lines, W) if v != "line" else None
        gg = M37.margin_gutter(lines, W)
        if gg:
            st["pages_with_gutter"] += 1
        page, notes, blank = [], [], False
        for ln in lines:
            if ln is None:
                blank = True
                continue
            ws = ln
            if g:
                side, x = g
                keep = [w for w in ln if (w[1] < x if side == "right" else w[2] > x)]
                gone = [w for w in ln if w not in keep]
                if gone:
                    notes.append(" ".join(w[0] for w in gone).strip())
                    st["note_words"] += len(gone)
                ws = keep
            s = " ".join(w[0] for w in ws).strip()
            if not s:
                continue
            if blank and page:
                page.append("")
            blank = False
            page.append(s)
        notes = [n for n in notes if n]
        if v == "pagestart":
            page = notes + [""] + page if notes else page
        elif v == "pageend":
            page = page + [""] + notes if notes else page
        if page:
            st["pages"] += 1
            page[0] = "\f" + page[0]
            out += page + [""]
    return "\n".join(out), dict(st)


def text_items():
    return [it for it in M37.items() if it["row"] in VARIANTS]


def variant_text(it, v):
    f = TEXT_DIR / f"{it['id']}.{v}.txt"
    if not f.exists():
        TEXT_DIR.mkdir(parents=True, exist_ok=True)
        t, info = build_hening_variant(it["files"], v) if it["row"] == "W023" else build_alto_variant(it["files"], v)
        f.write_text(t, encoding="utf-8")
        f.with_suffix(".json").write_text(json.dumps(info))
    return f.read_text(encoding="utf-8")


def running(it, v, eol="join"):
    from beale import period_units as PU
    return PU.ocr_running_text(variant_text(it, v), eol=eol)


def streams(it, v):
    from beale.m6_keysearch import word_initials
    t1 = running(it, v)
    out = {"hs1": word_initials(t1), "hs2": word_initials(t1, True)}
    if it["row"] == "W016":
        w3 = word_initials(running(it, v, "split"), True)
        if len(w3) != len(out["hs2"]):
            out["eol"] = w3
    return {k: np.ascontiguousarray(x, np.int64) for k, x in out.items()}


def units():
    """(item, variant) in a fixed order."""
    return [(it, v) for it in text_items() for v in VARIANTS[it["row"]]]


def cmd_texts(args):
    rows = []
    for it, v in units():
        S = streams(it, v)
        rows.append({"id": it["id"], "row": it["row"], "variant": v, **{k: int(len(x)) for k, x in S.items()}})
    base = {}
    for it in text_items():
        base[it["id"]] = int(len(M37.word_streams(it)["hs1"]))
    for r in rows:
        r["held_hs1"] = base[r["id"]]
        r["notes_hs1"] = r["hs1"] - base[r["id"]]
    (DER / "texts.json").write_text(json.dumps(rows, indent=1))
    for row in VARIANTS:
        for v in VARIANTS[row]:
            sel = [r for r in rows if r["row"] == row and r["variant"] == v]
            log(f"{row} {v}: {len(sel)} texts, hs1 {sum(r['hs1'] for r in sel):,} (held {sum(r['held_hs1'] for r in sel):,}, "
                f"notes {sum(r['notes_hs1'] for r in sel):,})")
    ex = {}
    for it in text_items()[:1] + text_items()[-1:]:
        for v in VARIANTS[it["row"]]:
            ex[f"{it['id']}.{v}"] = variant_text(it, v)[3000:3600]
    (DER / "samples.json").write_text(json.dumps(ex, indent=1))


# ---------------------------------------------------------------------------------------------- null and thresholds
def stream_targets(q, W):
    return [t for t in TARGETS if len(W) >= int(q[t].max()) + 10]


def cmd_null(args):
    from beale.letter_scan import ZBINS
    from beale.m6_keysearch import P4, slide_scores
    q = M37.targets_quad()
    sf = DER / "null.npz"
    nb = len(ZBINS) - 1
    H, meta = {}, {"done": [], "n": {}, "max": {}}
    if sf.exists():
        z = np.load(sf, allow_pickle=False)
        meta = json.loads(str(z["meta"]))
        H = {k: z[k] for k in z.files if k != "meta"}
    t0 = time.time()
    for it, v in units():
        key = f"{it['id']}.{v}"
        if key in meta["done"]:
            continue
        if STOP.exists():
            log("null: STOP")
            break
        rng = np.random.default_rng([SEED, 1, zlib.crc32(key.encode())])
        for sname, W in streams(it, v).items():
            for t in stream_targets(q, W):
                for _ in range(NULL_SHUFFLES):
                    h, mx, n = M37._zhist(slide_scores(W, rng.permutation(q[t]), P4))
                    H[t] = H.get(t, np.zeros(nb, np.int64)) + h
                    meta["n"][t] = meta["n"].get(t, 0) + n
                    meta["max"][t] = max(meta["max"].get(t, -9.0), mx)
        meta["done"].append(key)
        np.savez_compressed(sf.with_suffix(".tmp.npz"), meta=np.array(json.dumps(meta)), **H)
        sf.with_suffix(".tmp.npz").replace(sf)
        log(f"null {key}: {len(meta['done'])} done, {round(time.time() - t0)}s, max z {max(meta['max'].values()):.2f}")


def family_sizes():
    """Real-scan starts and refinement candidates, from the stream lengths alone."""
    q = M37.targets_quad()
    N = Counter()
    K = Counter()
    for it, v in units():
        for sname, W in streams(it, v).items():
            for t in TARGETS:
                n = len(W) - int(q[t].max()) + 1
                if n > 0:
                    N[t] += n
                    N["all"] += n
                    if t in ("B3", "B1_part2") and len(W) >= REFINE_MIN_WORDS:
                        K[t] += REFINE_TOP
    return N, K


def cmd_nullfit(args):
    from beale import period_corpora as PC
    z = np.load(DER / "null.npz", allow_pickle=False)
    meta = json.loads(str(z["meta"]))
    if len(meta["done"]) < len(units()):
        raise SystemExit("null incomplete")
    N, K = family_sizes()
    a_words = ALPHA_G
    fit = {t: PC._thr_from({t: z[t]}, N["all"] * (ALPHA_FW / a_words)) for t in TARGETS}
    gain = M37.gain_threshold({t: max(1, K[t]) for t in ("B3", "B1_part2")}, alpha=ALPHA_G / 2)
    out = {"t": now(), "alpha_fw": ALPHA_FW, "groups": GROUPS, "alpha_group": ALPHA_G, "family_starts": dict(N),
           "refine_candidates": dict(K), "null_starts": meta["n"], "null_max_z": {t: round(v, 3) for t, v in meta["max"].items()},
           "z_at_alpha_by_target": fit, "fitted": max(fit.values()), "word_threshold": round(max(Z_FLOOR, max(fit.values())), 3),
           "gain": gain, "null_shuffles_per_stream_target": NULL_SHUFFLES}
    (DER / "thresholds.json").write_text(json.dumps(out, indent=1))
    log(f"nullfit: {json.dumps({k: out[k] for k in ('family_starts', 'null_max_z', 'z_at_alpha_by_target', 'word_threshold', 'gain')})}")


def thresholds():
    p = DER / "thresholds.json"
    return json.loads(p.read_text()) if p.exists() else None


# ---------------------------------------------------------------------------------------------- controls
def cmd_controls(args):
    """Planted keys. Every key is numbered Beale's way (drift_refine.slipped_numbering at his Declaration's rate, 5
    slips in 81 ten-word intervals) unless the arm says otherwise; homophones weighted like the target's numbers;
    English plaintext. Every trial stores z and gain; found / not found is computed at freeze time.
      slip / exact   numbered on the arrangement itself, scanned in it
      drift          (Hening) the key's edition simulated from the text at M8.25's drift
      noisy          (Statutes) the text re-noised at its measured OCR rates (newspapers.ocr_noise)
      cross          (B3 only) numbered on one arrangement and scanned in another: found if any start reaches
                     the word threshold (the true start moves with the arrangement)."""
    from beale import drift_refine as D
    from beale import m835_wikisource as M5
    from beale import m836_period_targets as M1
    from beale import newspapers as NP
    from beale.m6_keysearch import P4, slide_scores
    q = M37.targets_quad()
    PL = M1.plain_pool()
    RT, _ = M37.rates()
    thr = thresholds()
    Tz = thr["word_threshold"]
    Tg = {"B3": 0.0, "B1_part2": 0.0}
    outp = DER / "controls.jsonl"
    done = {(r["id"], r["variant"], r["arm"], r["target"]) for r in jl(outp)}
    t0 = time.time()
    with outp.open("a") as fo:
        def emit(it, v, arm, t, rows, **kw):
            fo.write(json.dumps({"id": it["id"], "row": it["row"], "variant": v, "arm": arm, "target": t, "n": len(rows),
                                 "trials": rows, **kw}) + "\n")
            fo.flush()
        for it in text_items():
            rt = RT.get(it["id"])
            allW = {}
            for v in VARIANTS[it["row"]]:
                A = NP.token_arrays(running(it, v))
                allW[v] = (A, np.ascontiguousarray(A[0], np.int64))
            for v in VARIANTS[it["row"]]:
                if STOP.exists():
                    log("controls: STOP")
                    return
                A, W0 = allW[v]
                rng = np.random.default_rng([SEED, 2, zlib.crc32(f"{it['id']}.{v}".encode())])
                for t in CTL_TARGETS:
                    c = q[t]
                    nmax, n = int(c.max()), len(c)
                    wts = D.number_weights(c, nmax)
                    for arm, k_tr in N_ARM[it["row"]].items():
                        if (it["id"], v, arm, t) in done:
                            continue
                        rows = []
                        for _ in range(k_tr):
                            slip = 0.0 if arm == "exact" else D.DOI_SLIP_RATE
                            nums, words, _ = D.slipped_numbering(nmax, slip, rng)
                            need = int(words.max()) + 1
                            p0 = int(rng.integers(0, len(W0) - need - 300))
                            pl = M1.draw_plain(PL, n, rng)
                            if arm == "drift":
                                E, nev, big = M5.apply_drift(W0, p0, need, DRIFT10, rng)
                                cs = D.encode(pl, E, nums, words, wts, rng)
                                rows.append(dict(M1.detect(W0, cs, p0, t, Tg, Tz), drift_events=int(nev)))
                            elif arm == "noisy":
                                cs = D.encode(pl, W0[p0:], nums, words, wts, rng)
                                W, pos = NP.ocr_noise(A, rt["r"], garble=rt["g"], seed=int(rng.integers(2 ** 31)))
                                rows.append(M1.detect(np.ascontiguousarray(W, np.int64), cs, int(pos[p0]), t, Tg, Tz))
                            else:
                                cs = D.encode(pl, W0[p0:], nums, words, wts, rng)
                                rows.append(M1.detect(W0, cs, p0, t, Tg, Tz))
                        emit(it, v, arm, t, rows, **({"r": rt["r"], "g": rt["g"], "measured": rt["measured"]} if rt and arm == "noisy" else {}))
                # cross: B3 only
                c = q["B3"]
                nmax, n = int(c.max()), len(c)
                wts = D.number_weights(c, nmax)
                for v2 in VARIANTS[it["row"]]:
                    if v2 == v or (it["id"], v, f"cross>{v2}", "B3") in done:
                        continue
                    rows = []
                    for _ in range(N_CROSS):
                        nums, words, _ = D.slipped_numbering(nmax, D.DOI_SLIP_RATE, rng)
                        p0 = int(rng.integers(0, len(W0) - int(words.max()) - 301))
                        cs = D.encode(M1.draw_plain(PL, n, rng), W0[p0:], nums, words, wts, rng)
                        sc = slide_scores(allW[v2][1], cs, P4)
                        zt = float((sc.max() - sc.mean()) / (sc.std() + 1e-12))
                        rows.append({"z_top": round(zt, 3), "found": bool(zt >= Tz)})
                    emit(it, v, f"cross>{v2}", "B3", rows)
            log(f"controls {it['id']}: {round(time.time() - t0)}s")


def power_tables():
    """-> {(row, variant, arm, target): (k, n)} from controls.jsonl with the thresholds in thresholds.json."""
    thr = thresholds()
    Tz, Tg = thr["word_threshold"], thr["gain"]
    P = defaultdict(lambda: [0, 0])
    for r in jl(DER / "controls.jsonl"):
        for tr in r["trials"]:
            if r["arm"].startswith("cross"):
                f = tr["found"]
            else:
                f = tr.get("z") is not None and tr["z"] >= Tz
                g = tr.get("gain")
                if not f and g is not None and r["target"] in Tg and tr.get("rank", 99) <= REFINE_TOP:
                    f = g >= Tg[r["target"]]
            P[(r["row"], r["variant"], r["arm"], r["target"])][0] += int(bool(f))
            P[(r["row"], r["variant"], r["arm"], r["target"])][1] += 1
    return {k: tuple(v) for k, v in P.items()}


def cmd_freeze(args):
    thr = thresholds()
    P = power_tables()
    cells = {}
    for (row, v, arm, t), (k, n) in sorted(P.items()):
        lo, hi = wilson(k, n)
        cells[f"{row}|{v}|{arm}|{t}"] = {"k": k, "n": n, "power": round(k / n, 3) if n else None, "wilson": [round(lo, 3), round(hi, 3)]}
    bands = {}
    for row in VARIANTS:
        for v in VARIANTS[row]:
            for t in CTL_TARGETS:
                c = cells.get(f"{row}|{v}|{BAND_ARM[row]}|{t}")
                if c and c["n"]:
                    bands[f"{row}|{v}|{t}"] = {"power": c["power"], "arm": BAND_ARM[row], "band_if_nothing_crosses": band(c["power"])}
    out = {"frozen_at": now(), "thresholds": thr, "power": cells, "bands": bands,
           "rule": "found: best start within 12 words of the true start has z >= word_threshold, or (B3, B1 part 2) it is among the "
                   "text's top 3 raw starts and refines to gain >= gain threshold; band rests on the drift arm (Hening) or the noisy "
                   "arm (Statutes); closed >= 0.80, evidence against 0.50-0.80, too weak < 0.50 (acceptance rule C)"}
    FROZEN.write_text(json.dumps(out, indent=1))
    log(f"freeze: thresholds z {thr['word_threshold']}, gain {thr['gain']}; {len(cells)} power cells, {len(bands)} bands")
    for k, b in bands.items():
        log(f"  {k}: {b}")


# ---------------------------------------------------------------------------------------------- real scan
def cmd_scan(args):
    from beale.m6_keysearch import P4, slide_scores
    if not MARK.exists():
        raise SystemExit("refusing: data/derived/sidenotes/FREEZE_COMMIT is not marked (commit the frozen thresholds first)")
    fz = json.loads(FROZEN.read_text())
    Tz, Tg = fz["thresholds"]["word_threshold"], fz["thresholds"]["gain"]
    q = M37.targets_quad()
    if args.dry:
        rng = np.random.default_rng(1)
        q = {t: rng.permutation(c) for t, c in q.items()}
    outp = DER / ("scan_dry.jsonl" if args.dry else "scan.jsonl")
    done = {(r["id"], r["variant"]) for r in jl(outp)}
    with outp.open("a") as fo:
        for it, v in units():
            if (it["id"], v) in done:
                continue
            if STOP.exists():
                log("scan: STOP")
                return
            rec = {"id": it["id"], "row": it["row"], "variant": v, "cells": {}}
            for sname, W in streams(it, v).items():
                for t in stream_targets(q, W):
                    sc = slide_scores(W, q[t], P4)
                    mu, sd = float(sc.mean()), float(sc.std()) + 1e-12
                    s0 = int(np.argmax(sc))
                    cell = {"n": int(len(sc)), "z_top": round((float(sc[s0]) - mu) / sd, 3), "start": s0}
                    if t in Tg and len(W) >= REFINE_MIN_WORDS:
                        cell["refine"] = M37.refine_top(W, q[t], Tg[t])
                    rec["cells"][f"{sname}|{t}"] = cell
            fo.write(json.dumps(rec) + "\n")
            fo.flush()
            top = max(c["z_top"] for c in rec["cells"].values())
            log(f"scan {it['id']}.{v}: top z {top:.2f}")


def real_summary():
    fz = json.loads(FROZEN.read_text())
    Tz, Tg = fz["thresholds"]["word_threshold"], fz["thresholds"]["gain"]
    rows = jl(DER / "scan.jsonl")
    best = {}
    hits = []
    for r in rows:
        for k, c in r["cells"].items():
            sname, t = k.split("|")
            key = (r["row"], r["variant"], t)
            b = best.get(key, {"z": -9, "gain": -9})
            if c["z_top"] > b["z"]:
                b["z"], b["where"] = c["z_top"], f"{r['id']} {sname} start {c['start']}"
            g = c.get("refine", {}).get("gain")
            if g is not None and g > b["gain"]:
                b["gain"], b["gain_where"] = g, f"{r['id']} {sname}"
            best[key] = b
            if c["z_top"] >= Tz:
                hits.append({"id": r["id"], "variant": r["variant"], "stream": sname, "target": t, "z": c["z_top"], "start": c["start"], "stat": "z"})
            if g is not None and g >= Tg[t]:
                hits.append({"id": r["id"], "variant": r["variant"], "stream": sname, "target": t, "gain": g, "stat": "gain"})
    return {"n_records": len(rows), "best": {"|".join(k): v for k, v in best.items()}, "hits": hits}


# ---------------------------------------------------------------------------------------------- report
def cmd_report(args):
    fz = json.loads(FROZEN.read_text())
    thr = fz["thresholds"]
    summ = real_summary()
    texts = json.loads((DER / "texts.json").read_text())
    commit = MARK.read_text().strip() if MARK.exists() else "(not marked)"
    L = []
    P = fz["power"]
    nh = len(summ["hits"])
    n_units = len(units())
    L.append(f"Status: done ({time.strftime('%Y-%m-%d')}). {summ['n_records']} of {n_units} text arrangements scanned; "
             + ("no candidate at or above a frozen threshold." if nh == 0 else f"{nh} cell(s) at or above a frozen threshold: see Result.")
             + f" Thresholds frozen in commit {commit}.")
    L.append("")
    L.append("# M8.65 (H283): counts that take in the side notes of Hening and the Statutes at Large")
    L.append("")
    L.append("## Bottom line")
    L.append("")
    L.append(f"- **{'No find' if nh == 0 else 'Cells at or above threshold'}.** Word count threshold z >= {thr['word_threshold']}; slip-refinement gain >= {thr['gain']['B3']} (B3), {thr['gain']['B1_part2']} (B1 part 2).")
    for row in VARIANTS:
        parts = []
        for t in CTL_TARGETS:
            bs = [fz["bands"].get(f"{row}|{v}|{t}") for v in VARIANTS[row]]
            if all(bs):
                weakest = min(b["power"] for b in bs)
                parts.append(f"{t} {band(weakest)} (weakest arrangement {weakest:.2f})")
        L.append(f"- **{ROWNAME[row]}**: " + "; ".join(parts) + ".")
    best = [(b["power"], k) for k, b in fz["bands"].items()]
    top = sorted(best, reverse=True)[:3]
    L.append("- **Best single arrangement** (band if nothing crosses): " + "; ".join(f"{k.replace('|', ' ')} {band(p)} ({p:.2f})" for p, k in top) + ". Every other cell is too weak to decide; a null here closes nothing.")
    L.append("")
    L.append("## Question")
    L.append("")
    L.append("Is B3, B1 or B1 part 2 numbered on the Hening or Statutes at Large text with its side notes counted in? M8.37 dropped the notes "
             "(Hening 144,267 words; the Statutes 128,897 words, where a gutter could be found) because a key numbered on the printed page "
             "may have counted them, and the position of a note in the count is a guess. Three arrangements of the notes are tested per row; each is a separate hypothesis.")
    L.append("")
    L.append("## Design")
    L.append("")
    L.append("- **Arrangements.** Hening (hand-keyed HTML; each row of the page's table holds the law's text and, beside it, a marginal note in size-1 type): `row` (the note follows its row's text, the HTML's own cell order), `first` (before it), `pageend` (the page's notes after its last paragraph). Statutes (ALTO OCR; note words found by M8.37's gutter detection): `line` (the OCR's own line order), `pagestart`, `pageend` (the page's notes, line by line, before or after its text). A page where no gutter is found (861 of 2,579 Statutes pages) keeps its notes in the OCR's place in every arrangement.")
    L.append("- **Streams.** Hyphenated word = 1 word (hs1) and = 2 (hs2); for the Statutes also line-end pieces separate (eol). Targets: B3, B1, B1 numbers <= 1312, B1 part 2 (`B1[206:]`; `B1[207:]` is its decode less one letter and is not scanned). Key length: Beale's Declaration numbering, 1312.")
    L.append("- **Pipeline.** `m6_keysearch.slide_scores` (quadgram z) at every start; slip refinement (`drift_refine`) of the top 3 starts for B3 and B1 part 2.")
    L.append("- **Null.** A fresh shuffle of each target on every stream (" + str(thr['null_shuffles_per_stream_target']) + " per stream and target); no key can fit a shuffled cipher.")
    L.append("- **Planted controls.** English plaintext, homophones weighted like the target, numbered Beale's way (5 slips in 81 ten-word intervals), on the arrangement itself. Statutes: the text re-noised at each volume's measured OCR rate (M8.37; 1.08% events per word, pooled for the unmeasured volume). Hening: the key's edition simulated at M8.25's drift (0.033 events per 10 words). Also `slip` (no noise) and `exact` (no slips). **Cross** controls number B3 on one arrangement and scan another: they show what a wrong guess of the order costs.")
    L.append("")
    L.append("## Step 0: the texts")
    L.append("")
    L.append("| Row | Arrangement | Texts | Words (hs1) | Held text, notes dropped | Notes added |")
    L.append("|---|---|---|---|---|---|")
    for row in VARIANTS:
        for v in VARIANTS[row]:
            s = [r for r in texts if r["row"] == row and r["variant"] == v]
            L.append(f"| {ROWNAME[row]} | {v} | {len(s)} | {sum(r['hs1'] for r in s):,} | {sum(r['held_hs1'] for r in s):,} | {sum(r['notes_hs1'] for r in s):,} |")
    L.append("")
    L.append("## Pre-registration (frozen " + fz["frozen_at"] + ", before any real cipher was scored on these texts)")
    L.append("")
    L.append(f"Frozen file: `data/derived/sidenotes/frozen.json` (untracked folder; committed with `git add -f`). One family at family-wise alpha = {ALPHA_FW}, split equally over two statistic groups ({GROUPS[0]}, {GROUPS[1]}): alpha = {ALPHA_G} each.")
    L.append("")
    N = thr["family_starts"]
    L.append(f"- **Sliding word counts**: {N['all']:,} starts over every text, arrangement, stream and target; null {sum(thr['null_starts'].values()):,} starts; largest null z {max(thr['null_max_z'].values())}; fitted z by target {thr['z_at_alpha_by_target']}; threshold = max({Z_FLOOR}, fit) = **{thr['word_threshold']}**.")
    L.append(f"- **Slip refinement**: top {REFINE_TOP} raw starts per text, stream and target, K = {thr['refine_candidates']}; gain >= **{thr['gain']['B3']}** (B3), **{thr['gain']['B1_part2']}** (B1 part 2).")
    L.append("- **Found (controls)**: the best start within 12 words of the true start has z >= the word threshold, or is among the text's top 3 raw starts and refines to the gain threshold (B3, B1 part 2). The band rests on the drift arm (Hening) or the noisy arm (Statutes); closed >= 0.80, evidence against 0.50-0.80, too weak below 0.50.")
    L.append("- A hit at or above a threshold goes through the acceptance rule (A1-A7) before anyone calls it a find.")
    L.append("")
    L.append("### Control power (found / trials, Wilson 95%)")
    L.append("")
    L.append("| Row | Arrangement | Target | slip | exact | " + "drift / noisy |")
    L.append("|---|---|---|---|---|---|")

    def cell(row, v, arm, t):
        c = P.get(f"{row}|{v}|{arm}|{t}")
        return "-" if not c else f"{c['k']}/{c['n']} = {c['power']:.2f} ({c['wilson'][0]:.2f}-{c['wilson'][1]:.2f})"
    for row in VARIANTS:
        for v in VARIANTS[row]:
            for t in CTL_TARGETS:
                L.append(f"| {row} | {v} | {t} | {cell(row, v, 'slip', t)} | {cell(row, v, 'exact', t)} | {cell(row, v, BAND_ARM[row], t)} |")
    L.append("")
    L.append("### Cross controls (B3 numbered on one arrangement, scanned in another)")
    L.append("")
    L.append("A key numbered on one arrangement shares every stretch where the arrangements agree (pages without notes, gutterless Statutes pages), so a few cross trials are found by the stretch alone; found here means any start reaches the word threshold.")
    L.append("")
    L.append("| Row | Numbered on | Scanned in | Found |")
    L.append("|---|---|---|---|")
    for k, c in sorted(P.items()):
        pass
    for key, c in sorted(P.items()):
        row, v, arm, t = key.split("|")
        if arm.startswith("cross"):
            L.append(f"| {row} | {v} | {arm[6:]} | {c['k']}/{c['n']} |")
    L.append("")
    L.append("## Result")
    L.append("")
    L.append("Largest z and refinement gain per row, arrangement and target (all texts and streams):")
    L.append("")
    L.append("| Row | Arrangement | Target | Largest z | Where | Largest gain |")
    L.append("|---|---|---|---|---|---|")
    for k, b in sorted(summ["best"].items()):
        row, v, t = k.split("|")
        g = "-" if b["gain"] == -9 else f"{b['gain']:.2f}"
        L.append(f"| {row} | {v} | {t} | {b['z']:.2f} | {b.get('where', '')} | {g} |")
    L.append("")
    if summ["hits"]:
        L.append("At or above a frozen threshold:")
        L.append("")
        for h in summ["hits"]:
            L.append(f"- {h}")
    else:
        L.append("Nothing in any text, arrangement, stream or target reaches the word threshold or the gain threshold.")
    L.append("")
    L.append("## Bands")
    L.append("")
    L.append("| Row | Arrangement | " + " | ".join(CTL_TARGETS) + " |")
    L.append("|---|---|---|---|---|")
    for row in VARIANTS:
        for v in VARIANTS[row]:
            cells = []
            for t in CTL_TARGETS:
                b = fz["bands"].get(f"{row}|{v}|{t}")
                cells.append(f"{b['band_if_nothing_crosses']} ({b['power']:.2f})" if b else "-")
            L.append(f"| {row} | {v} | " + " | ".join(cells) + " |")
    L.append("")
    L.append("B1 numbers <= 1312 follow B1 (whole). The coordinator rebands.")
    L.append("")
    L.append("## Deviations and limits")
    L.append("")
    L.append("- Three arrangements are a sample of the possible orders of the notes: a key that numbered notes in another order (for example a note placed at the first line of the law it annotates, or notes skipped on some pages) is not covered, and the cross controls show a wrong order loses the key.")
    L.append("- Letter counts, unit streams and counts that restart were not rerun on the note-bearing texts; the held scans of M8.37 cover those on the notes-dropped texts.")
    L.append("- The Statutes' 861 gutterless pages and the pages whose gutter was misjudged keep the OCR's placement; the OCR's own reading order of note blocks is not verified page by page.")
    L.append("- Hening's side notes come from the hand-keyed HTML; the page numbers are those of the HTML, not checked against the printed book.")
    L.append("")
    L.append("## What would change the verdict")
    L.append("")
    L.append("Higher power for B1 and B1 part 2 needs a cleaner note-bearing text (a second copy of Hening's notes, or a corrected Statutes OCR); a hit would need the acceptance rule in full.")
    RES_MD.write_text("\n".join(L) + "\n", encoding="utf-8")
    RES_JSON.write_text(json.dumps({"status": "done", "frozen": fz, "summary": summ, "texts": texts, "freeze_commit": commit}, indent=1))
    log(f"report written: {RES_MD}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["texts", "null", "nullfit", "controls", "freeze", "scan", "report"])
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args(argv)
    DER.mkdir(parents=True, exist_ok=True)
    {"texts": cmd_texts, "null": cmd_null, "nullfit": cmd_nullfit, "controls": cmd_controls, "freeze": cmd_freeze,
     "scan": cmd_scan, "report": cmd_report}[a.stage](a)


if __name__ == "__main__":
    main()
