"""M8.18 / H003: collate printings of the ciphers that do not derive from the 2011 scan.

The 2011 cryptoclub scan (the source of Commons, Wikisource and every common web
copy) was made from Viemeister's 1997 book. Independent printings available
locally, all inside the NSA FOIA release (data/raw/nsa_zip/Beale Papers/):

  hart1964   doc656779 pp.33-39  G. L. Hart Sr. typescript (B1, B2, B3); B1/B3
             already collated blind in M1 (data/sources/nsa_typescript.json)
  saga1970   doc656743 pp.4-6    Al Masters, Saga, March 1970 (B1, B2, B3)
  wapo1979   doc656758 p.2       H. Burchard, Washington Post, 7 Sep 1979 (B1 opening)
  smith1981  doc656765 p.1       R. Daniloff, Smithsonian, April 1981 (B1)
  nelson1970 doc656725 p.21      C. Nelson, BCSC report, 7 Mar 1970 (B2 fragment)

Method (per page):
  1. extract the page's native scan image;
  2. OCR it with tesseract (TSV output, word boxes);
  3. align the OCR numbers to the canonical cipher (data/ciphers.json) by
     Needleman-Wunsch (match 0, mismatch 1, gap 1);
  4. every canonical position where OCR and canonical disagree, or where OCR
     has an unaligned token, is cropped from the image into a contact sheet
     and read by eye; the readings go in data/derived/m818/h003_readings.json;
  5. a position where OCR agrees with canonical is taken as agreeing.
     (OCR noise that happens to produce the canonical value is negligible.)

Commands:
    .venv/bin/python -I -m beale.m818_h003 ocr      # steps 1-3, writes flags + sheets
    .venv/bin/python -I -m beale.m818_h003 collate  # applies readings, writes JSON
"""
from __future__ import annotations

import csv
import io
import json
import os
import re
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NSA = os.path.join(ROOT, "data", "raw", "nsa_zip", "Beale Papers")
OUT = os.path.join(ROOT, "data", "derived", "m818", "h003")
READINGS = os.path.join(ROOT, "data", "derived", "m818", "h003_readings.json")

# witness, pdf, cipher, [(page index (0-based), crop box in native px or None)]
PAGES = [
    ("saga1970", "doc656743", "b1", [(3, None)]),
    ("saga1970", "doc656743", "b2", [(4, None)]),
    ("saga1970", "doc656743", "b3", [(5, None)]),
    ("smith1981", "doc656765", "b1", [(0, None)]),
    ("wapo1979", "doc656758", "b1", [(1, None)]),
    ("nelson1970", "doc656725", "b2", [(20, None)]),
]


def canon(cipher):
    c = json.load(open(os.path.join(ROOT, "data", "ciphers.json")))
    if cipher == "b2":
        return c["b2"]["as_printed"]
    return c[cipher]


def native_image(pdf, idx, path):
    import fitz  # PyMuPDF

    d = fitz.open(os.path.join(NSA, pdf + ".pdf"))
    pg = d[idx]
    xref = pg.get_images()[0][0]
    pix = fitz.Pixmap(d, xref)
    if pix.n > 1 or pix.alpha:
        pix = fitz.Pixmap(fitz.csGRAY, pix)
    pix.save(path)
    return pix.width, pix.height


def tesseract_tsv(img, psm=6):
    folder, name = os.path.split(img)
    base = name.rsplit(".", 1)[0] + f"_psm{psm}"
    subprocess.run(
        ["tesseract", name, base + "_ocr", "--psm", str(psm),
         "tsv"],
        cwd=folder, check=True, capture_output=True)
    rows = list(csv.DictReader(open(os.path.join(folder, base + "_ocr.tsv")), delimiter="\t",
                               quoting=csv.QUOTE_NONE))
    toks = []
    for r in rows:
        t = (r.get("text") or "").strip()
        for m in re.finditer(r"\d+", t):
            toks.append(dict(v=int(m.group()), s=m.group(), line=(int(r["block_num"]), int(r["par_num"]), int(r["line_num"])),
                             box=(int(r["left"]), int(r["top"]), int(r["width"]), int(r["height"])), conf=float(r["conf"])))
    return toks


def align(a, b):
    """Needleman-Wunsch between OCR values a and canonical values b. Returns pairs (i or None, j or None)."""
    n, m = len(a), len(b)
    D = np.zeros((n + 1, m + 1), dtype=np.int32)
    D[:, 0] = np.arange(n + 1)
    D[0, :] = np.arange(m + 1)
    for i in range(1, n + 1):
        ai = a[i - 1]
        for j in range(1, m + 1):
            D[i, j] = min(D[i - 1, j - 1] + (0 if ai == b[j - 1] else 1), D[i - 1, j] + 1, D[i, j - 1] + 1)
    i, j, out = n, m, []
    while i > 0 or j > 0:
        if i > 0 and j > 0 and D[i, j] == D[i - 1, j - 1] + (0 if a[i - 1] == b[j - 1] else 1):
            out.append((i - 1, j - 1)); i -= 1; j -= 1
        elif i > 0 and D[i, j] == D[i - 1, j] + 1:
            out.append((i - 1, None)); i -= 1
        else:
            out.append((None, j - 1)); j -= 1
    return out[::-1]


def trim_to_cipher(toks, ref):
    """Drop OCR tokens before the first and after the last plausible cipher token (headers, captions)."""
    vals = [t["v"] for t in toks]
    # locate start: first index where 3 of the next 4 tokens equal ref[0:4] in order-ish
    best = (0, -1)
    for s in range(len(vals)):
        sc = sum(1 for k in range(6) if s + k < len(vals) and k < len(ref) and vals[s + k] == ref[k])
        if sc > best[1]:
            best = (s, sc)
        if sc >= 4:
            break
    return toks[best[0]:]


def ocr_pass(img, mode):
    """mode: 'raw' psm 6, 'med' upscaled x1.5 + median filter psm 6, 'p4' raw psm 4."""
    from PIL import Image, ImageFilter
    if mode == "raw":
        return tesseract_tsv(img, psm=6), 1.0
    if mode == "p4":
        return tesseract_tsv(img, psm=4), 1.0
    im = Image.open(img).convert("L")
    im = im.resize((int(im.width * 1.5), int(im.height * 1.5)), Image.LANCZOS).filter(ImageFilter.MedianFilter(3))
    p2 = img.replace(".png", "_med.png")
    im.save(p2)
    return tesseract_tsv(p2, psm=6), 1.5


def run_ocr(only=None):
    from PIL import Image, ImageDraw

    os.makedirs(OUT, exist_ok=True)
    fpath = os.path.join(OUT, "flags.json")
    summary = json.load(open(fpath)) if (only and os.path.exists(fpath)) else {}
    for wit, pdf, cipher, pages in PAGES:
        if only and wit not in only:
            continue
        ref = canon(cipher)
        idx = pages[0][0]
        img = os.path.join(OUT, f"{wit}_{cipher}_p{idx + 1:02d}.png")
        if not os.path.exists(img):
            native_image(pdf, idx, img)
        agree, reads, ins_sets, base = set(), {}, [], None
        span_lo, span_hi = 10 ** 9, -1
        for mode in ("raw", "med", "p4"):
            toks, scale = ocr_pass(img, mode)
            for t in toks:
                t["box"] = tuple(int(round(v / scale)) for v in t["box"])
            toks = trim_to_cipher(toks, ref)
            pairs = align([t["v"] for t in toks], ref)
            ins = set()
            last_j = -1
            for i, j in pairs:
                if j is not None:
                    last_j = j
                    if i is not None:
                        reads.setdefault(j, {})[mode] = toks[i]["s"]
                        if toks[i]["v"] == ref[j]:
                            agree.add(j)
                elif i is not None:
                    ins.add(last_j)
            m = [j for i, j in pairs if i is not None and j is not None and toks[i]["v"] == ref[j]]
            if m:
                span_lo, span_hi = min(span_lo, min(m)), max(span_hi, max(m))
            ins_sets.append(ins)
            if mode == "raw":
                base = (toks, pairs)
        lo, hi = span_lo, span_hi
        flagged = [j for j in range(lo, hi + 1) if j not in agree]
        ins_all = set.intersection(*ins_sets) if ins_sets else set()
        ins_flags = sorted(g for g in ins_all if lo <= g <= hi and g in agree and (g + 1) in agree)
        # group flagged indices into runs
        runs = []
        for j in flagged:
            if runs and j == runs[-1][-1] + 1:
                runs[-1].append(j)
            else:
                runs.append([j])
        runs += [["ins", g] for g in ins_flags]
        toks, pairs = base
        j2i = {j: i for i, j in pairs if i is not None and j is not None}
        im = Image.open(img).convert("L")
        rows, flags = [], []
        for n_f, r in enumerate(runs):
            if r[0] == "ins":
                js = [r[1], r[1] + 1]
                label = f"#{n_f} INSERTION? between idx {r[1]} ({ref[r[1]]}) and {r[1]+1} ({ref[r[1]+1]})"
            else:
                js = r
                label = (f"#{n_f} idx {js[0]}..{js[-1]} canon {[ref[j] for j in js]} "
                         f"ocr {[reads.get(j, {}) for j in js]}")
            near = [j2i[j] for j in range(js[0] - 1, js[-1] + 2) if j in j2i]
            flags.append(dict(run=r, canon_vals=[ref[j] for j in js] if r[0] != "ins" else None,
                              ocr=[reads.get(j, {}) for j in js] if r[0] != "ins" else None, label=label))
            if not near:
                continue
            bx = [toks[i]["box"] for i in near]
            cy = sorted(b[1] for b in bx)[len(bx) // 2]
            bx = [b for b in bx if abs(b[1] - cy) < 80] or bx
            x0 = min(b[0] for b in bx) - 90; y0 = min(b[1] for b in bx) - 30
            x1 = max(b[0] + b[2] for b in bx) + 90; y1 = max(b[1] + b[3] for b in bx) + 30
            x0, y0, x1, y1 = max(0, x0), max(0, y0), min(im.width, x1), min(im.height, y1)
            if x1 - x0 > 1500:
                x1 = x0 + 1500
            rows.append((label, im.crop((x0, y0, x1, y1))))
        sheet_paths = []
        for s in range(0, len(rows), 14):
            chunk = rows[s:s + 14]
            W = max(max(c.width for _, c in chunk), 1100)
            Ht = sum(c.height + 34 for _, c in chunk)
            sh = Image.new("L", (W, Ht), 255)
            dr = ImageDraw.Draw(sh)
            y = 0
            for label, c in chunk:
                dr.text((4, y + 4), label[:180], fill=0)
                sh.paste(c, (0, y + 30))
                y += c.height + 34
            p = os.path.join(OUT, f"sheet_{wit}_{cipher}_{s // 14:02d}.png")
            sh.save(p)
            sheet_paths.append(os.path.relpath(p, ROOT))
        summary[f"{wit}:{cipher}"] = dict(canon_span=[lo, hi], n_agree=len(agree & set(range(lo, hi + 1))),
                                          n_flags=len(runs), flags=flags, sheets=sheet_paths)
        print(wit, cipher, "span", lo, hi, "agree", len(agree & set(range(lo, hi + 1))), "flag runs", len(runs),
              "flagged idx", len(flagged), "insertions", len(ins_flags))
    json.dump(summary, open(fpath, "w"), indent=1)


def collate():
    """Summarize the eye readings (data/derived/m818/h003_readings.json) into
    data/derived/m818/h003_collation.json, with a lineage test: how many of the Hart typescript's
    clear departures from the 1885 print each later printing shares."""
    R = json.load(open(READINGS))
    hart = {}
    for c in ("b1", "b3"):
        for d in R[f"hart1964:{c}"]["differences"]:
            if isinstance(d["idx"], int) and d.get("class") != "ambiguous":
                hart[(c, d["idx"])] = d["reads"]
    out = {}
    for key, v in R.items():
        if key.startswith("_") or key.startswith("hart1964") or not isinstance(v.get("differences"), list):
            continue
        wit, c = key.split(":")
        diffs = v["differences"]
        shared = [d for d in diffs if isinstance(d["idx"], int) and hart.get((c, d["idx"])) == d["reads"]]
        hart_here = [i for (cc, i) in hart if cc == c and v["span"][0] <= i <= v["span"][1]]
        own = [d for d in diffs if d not in shared]
        out[key] = dict(source=v["source"], url=v["url"], span=v["span"], n_differences=len(diffs),
                        shared_with_hart=len(shared), hart_variants_in_span=len(hart_here),
                        agrees_where_hart_differs=v.get("agrees_where_hart_differs", []),
                        own_differences=own, ambiguous=v.get("ambiguous", []), notes=v.get("notes", ""))
        print(f"{key:14s} differences {len(diffs)}  shared with Hart {len(shared)}/{len(hart_here)}  own {len(own)}")
    json.dump(out, open(os.path.join(ROOT, "data", "derived", "m818", "h003_collation.json"), "w"), indent=1)


def crop_indices(wit, cipher, indices, tag="probe"):
    """Contact sheet of the printing around the given canonical indices (raw OCR pass for location)."""
    from PIL import Image, ImageDraw
    pdf, idx = [(p, pg[0][0]) for w, p, c, pg in PAGES if w == wit and c == cipher][0]
    ref = canon(cipher)
    img = os.path.join(OUT, f"{wit}_{cipher}_p{idx + 1:02d}.png")
    toks = trim_to_cipher(tesseract_tsv(img, psm=6), ref)
    pairs = align([t["v"] for t in toks], ref)
    j2i = {j: i for i, j in pairs if i is not None and j is not None}
    im = Image.open(img).convert("L")
    rows = []
    for j in indices:
        near = [j2i[k] for k in range(j - 2, j + 3) if k in j2i]
        if not near:
            continue
        bx = [toks[i]["box"] for i in near]
        cy = sorted(b[1] for b in bx)[len(bx) // 2]
        bx = [b for b in bx if abs(b[1] - cy) < 80] or bx
        x0 = max(0, min(b[0] for b in bx) - 80); y0 = max(0, min(b[1] for b in bx) - 30)
        x1 = min(im.width, max(b[0] + b[2] for b in bx) + 80); y1 = min(im.height, max(b[1] + b[3] for b in bx) + 30)
        lab = f"idx {j}: canon context {ref[max(0, j - 2):j + 3]} -> center {ref[j]}"
        rows.append((lab, im.crop((x0, y0, x1, y1))))
    W = max(max(c.width for _, c in rows), 900)
    sh = Image.new("L", (W, sum(c.height + 34 for _, c in rows)), 255)
    dr = ImageDraw.Draw(sh)
    y = 0
    for lab, c in rows:
        dr.text((4, y + 4), lab, fill=0)
        sh.paste(c, (0, y + 30))
        y += c.height + 34
    p = os.path.join(OUT, f"{tag}_{wit}_{cipher}.png")
    sh.save(p)
    print(p, sh.size)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "ocr"
    if cmd == "ocr":
        run_ocr(sys.argv[2:] or None)
    else:
        collate()
