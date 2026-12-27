"""M8.8 phase 2: extract the Virginia 1815-1825 pages from the verified batch archives, and measure
the OCR error rates per title and year (before any B3 scoring).

extract  Stream each verified archive (tarfile 'r|bz2'; nothing is executed or written by member
         name: only members matching <lccn>/<yyyy>/<mm>/<dd>/ed-<e>/seq-<k>/ocr.xml for the 20
         Virginia LCCNs and 1815-1825 are read). From each page's ALTO:
           - reading order = TextBlock / TextLine / String document order;
           - line-end hyphenation is undone with ALTO's SUBS_TYPE=HypPart1/2 + SUBS_CONTENT (the
             full word), else by joining a line-final HypPart1 / HYP to the next line's first word;
         writes data/derived/newspapers/text/<lccn>/<date>_ed-<e>.txt (pages in seq order, "\\f"
         between pages), keeps the page ALTO gzipped in data/raw/newspapers/alto/, and an inventory
         data/derived/newspapers/pages.jsonl (one row per page: words, mean word confidence, ...).
refs     Reference texts the papers reprinted (presidential messages 1815-25, inaugurals, the
         Declaration, the Constitution, the KJV), from local copies only.
measure  Find reprints of the references in every issue (shared word 6-grams), align each reprint
         to its clean text word by word (edit distance with split / merge operations) and count,
         per true word: splits, merges, drops, insertions (= the indel rate r of the power curve)
         and wrong initials (g). Also a lexicon-based proxy for every title-year.

    .venv/bin/python -I beale/newspapers_ocr.py extract
    .venv/bin/python -I beale/newspapers_ocr.py refs
    .venv/bin/python -I beale/newspapers_ocr.py measure
"""
import gzip
import html
import json
import re
import sys
import tarfile
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
BATCHES = ROOT / "data/raw/newspapers/batches"
ALTO_DIR = ROOT / "data/raw/newspapers/alto"
DER = ROOT / "data/derived/newspapers"
TEXT_DIR = DER / "text"
PAGES = DER / "pages.jsonl"
VA_LCCNS = {"sn83026162", "sn83026170", "sn84038753", "sn85025001", "sn85025006", "sn85025230", "sn85027015",
            "sn84024014", "sn84024710", "sn84024735", "sn84024736", "sn86071520", "sn86071587", "sn85025815",
            "sn84024627", "sn84037834", "sn84025997", "sn84024505", "sn84024513", "sn83045110"}
MEMBER = re.compile(r"^(sn\d{8,10})/(\d{4})/(\d{2})/(\d{2})/ed-(\d{1,2})/seq-(\d{1,3})/ocr\.xml$")
TAG = re.compile(r"<(/?)(TextBlock|TextLine|String|HYP)\b([^>]*?)/?>")
ATTR = re.compile(r'(\w+)="([^"]*)"')


def alto_text(xml):
    """ALTO -> (text with lines '\\n' and blocks '\\n\\n', stats). Hyphenated line breaks are joined."""
    blocks, lines, words = [], [], []
    pending = None          # first part of a word hyphenated across a line break
    n_str, wc_sum, n_hyp = 0, 0.0, 0
    for m in TAG.finditer(xml):
        close, tag, attrs = m.group(1), m.group(2), m.group(3)
        if tag == "String" and not close:
            a = dict(ATTR.findall(attrs))
            content = html.unescape(a.get("CONTENT", ""))
            n_str += 1
            try:
                wc_sum += float(a.get("WC", "nan"))
            except ValueError:
                pass
            st = a.get("SUBS_TYPE")
            if st == "HypPart1":
                n_hyp += 1
                full = html.unescape(a.get("SUBS_CONTENT", ""))
                pending = ("full", full) if full else ("part", content)
                continue
            if st == "HypPart2" and pending is not None:
                kind, val = pending
                words.append(val if kind == "full" else val + content)
                pending = None
                continue
            if pending is not None:     # HypPart1 without a matching part 2: keep both pieces
                words.append(pending[1])
                pending = None
            words.append(content)
        elif tag == "HYP" and not close:
            # a bare HYP after the last String of a line: join that word with the next line's first
            if words and pending is None:
                n_hyp += 1
                pending = ("part", words.pop())
        elif tag == "TextLine" and close:
            if words:
                lines.append(" ".join(words))
                words = []
        elif tag == "TextBlock" and close:
            if words:
                lines.append(" ".join(words))
                words = []
            if lines:
                blocks.append("\n".join(lines))
                lines = []
    if pending is not None:
        words.append(pending[1])
    if words:
        lines.append(" ".join(words))
    if lines:
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks), {"strings": n_str, "mean_wc": (wc_sum / n_str) if n_str else None, "hyph_joined": n_hyp}


def period_spec(period):
    """'1815': the 20 Virginia titles, 1815-1825; '1880': the Virginia titles of 1880-1886 (H098)."""
    if period == "1815":
        return VA_LCCNS, 1815, 1825
    t = json.loads((DER / "meta/manifest_1880_summary.json").read_text())["titles"]
    return {x["lccn"] for x in t}, 1880, 1886


def extract(period="1815"):
    lccns, y0, y1 = period_spec(period)
    TEXT_DIR.mkdir(parents=True, exist_ok=True)
    ALTO_DIR.mkdir(parents=True, exist_ok=True)
    done = set()
    if PAGES.exists():
        for ln in PAGES.read_text().splitlines():
            r = json.loads(ln)
            if r.get("period", "1815") == period:
                done.add(r["batch"])
    pages = defaultdict(dict)          # (lccn, date, ed) -> {seq: text}
    import csv
    route = "B_chronam_batch_ocr" if period == "1815" else "B_chronam_batch_ocr_1880s"
    want = {r["url_or_file"].rsplit("/", 1)[1] for r in csv.DictReader(
        (ROOT / "data/raw/newspapers.planned_manifest.tsv").open(), delimiter="\t") if r["route"] == route}
    arcs = sorted((a for a in BATCHES.glob("*.tar.bz2") if a.name in want), key=lambda p: p.stat().st_size)
    for arc in arcs:
        b = arc.name[:-len(".tar.bz2")]
        if not (BATCHES / f"{b}.sha256_ok").exists():
            print(b, "not verified; skipped", flush=True)
            continue
        if b in done:
            print(b, "already extracted", flush=True)
            continue
        t0, n_in, n_all = time.time(), 0, 0
        rows = []
        with tarfile.open(arc, "r|bz2") as tf:
            for mem in tf:
                if not mem.isfile():
                    continue
                n_all += 1
                m = MEMBER.match(mem.name)
                if not m:
                    continue
                lccn, y, mo, d, ed, seq = m.groups()
                if lccn not in lccns or not (y0 <= int(y) <= y1) or mem.size > 50_000_000:
                    continue
                raw = tf.extractfile(mem).read()
                xml = raw.decode("utf-8", "replace")
                text, st = alto_text(xml)
                date = f"{y}-{mo}-{d}"
                (ALTO_DIR / lccn).mkdir(exist_ok=True)
                with gzip.open(ALTO_DIR / lccn / f"{date}_ed-{int(ed)}_seq-{int(seq)}.xml.gz", "wb", 6) as g:
                    g.write(raw)
                pages[(lccn, date, int(ed))][int(seq)] = text
                rows.append({"batch": b, "period": period, "lccn": lccn, "date": date, "ed": int(ed), "seq": int(seq),
                             "chars": len(text), **st})
                n_in += 1
        # write the issues touched by this batch (an issue never spans batches)
        for (lccn, date, ed), pg in list(pages.items()):
            (TEXT_DIR / lccn).mkdir(exist_ok=True)
            (TEXT_DIR / lccn / f"{date}_ed-{ed}.txt").write_text("\n\f\n".join(pg[k] for k in sorted(pg)))
        pages.clear()
        if not rows:
            rows.append({"batch": b, "period": period, "lccn": None, "note": "no in-range pages"})
        with PAGES.open("a") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        print(f"{b}: {n_in} in-range pages of {n_all} files, {time.time() - t0:.0f} s", flush=True)


# ------------------------------------------------------------------------------------- references
REF_DIR = DER / "refs"
# PG ids of texts the papers reprinted, all in the local Hugging Face copies (no download):
# 5013 / 5014 / 5015 annual messages of Madison, Monroe, J. Q. Adams; 10895 / 10919 Richardson's
# Messages and Papers (Madison; Monroe: messages, proclamations, special messages); 4938 inaugurals;
# 5 the Constitution; 10 the KJV. Plus the Declaration (data/sources/wikisource.json).
REF_IDS = {5013: ("sedthh", "madison_annual"), 5014: ("sedthh", "monroe_annual"), 5015: ("sedthh", "jqadams_annual"),
           10895: ("manu", "richardson_madison"), 10919: ("manu", "richardson_monroe"),
           4938: ("sedthh", "inaugurals"), 5: ("sedthh", "constitution"), 10: ("sedthh", "kjv"),
           # 1880-1886 (H098): annual messages of Hayes, Arthur, Cleveland
           5027: ("sedthh", "hayes_annual"), 5028: ("sedthh", "arthur_annual"), 5029: ("sedthh", "cleveland_annual")}


def refs():
    import pyarrow.parquet as pq
    have = {f.stem for f in REF_DIR.glob("*.txt")} if REF_DIR.exists() else set()
    from beale.hf_scan import Source
    from beale.ngram import strip_gutenberg
    REF_DIR.mkdir(parents=True, exist_ok=True)
    need = {k: v for k, v in REF_IDS.items() if v[1] not in have}
    for key in ("manu", "sedthh"):
        src = Source(key)
        for f in src.files():
            if not any(v[0] == key for v in need.values()):
                break
            t = pq.read_table(f, columns=src.cols)
            ids, texts = t.column(0).to_pylist(), None
            for i, raw in enumerate(ids):
                pid = src.pg_id(raw)
                if pid in need and need[pid][0] == key:
                    if texts is None:
                        texts = t.column(1).to_pylist()
                    (REF_DIR / f"{need[pid][1]}.txt").write_text(strip_gutenberg(texts[i]))
                    print("ref", pid, need[pid][1], len(texts[i]), flush=True)
                    del need[pid]
    doi = " ".join(t[0] for t in json.loads((ROOT / "data/sources/wikisource.json").read_text())["doi_tokens"])
    (REF_DIR / "declaration.txt").write_text(doi)
    print("missing:", need)


# ------------------------------------------------------------------------------------- measurement
NG = 5               # shared word n-gram used to find reprints
MAXLEN = 20          # letters kept per token for the character distance


def norm_tokens(text, split_hyphens=True):
    """v3 tokens (the scan's word count) -> lower-case letter strings."""
    from beale.m6_keysearch import tokenize, _FOLD
    out = []
    for t in tokenize(text, split_hyphens):
        w = t.lower()
        if not w.isascii():
            w = w.translate(_FOLD)
        out.append(re.sub(r"[^a-z]", "", w) or "x")
    return out


def _codes(toks):
    import numpy as np
    a = np.zeros((len(toks), MAXLEN), np.int8)
    ln = np.zeros(len(toks), np.int64)
    for i, w in enumerate(toks):
        w = w[:MAXLEN]
        ln[i] = len(w)
        a[i, :len(w)] = np.frombuffer(w.encode(), np.uint8) - 96
    return a, ln


def _align_kernels():
    import numpy as np
    from numba import njit

    @njit(cache=True)
    def lev(a, la, b, lb, c, lc):
        """Edit distance between a (len la) and b ++ c (lens lb, lc; lc = 0 for none)."""
        n = lb + lc
        if n > 2 * MAXLEN:
            n = 2 * MAXLEN
        prev = np.arange(n + 1)
        cur = np.zeros(n + 1, np.int64)
        for i in range(1, la + 1):
            cur[0] = i
            for j in range(1, n + 1):
                ch = b[j - 1] if j <= lb else c[j - 1 - lb]
                sub = prev[j - 1] + (0 if a[i - 1] == ch else 1)
                d = prev[j] + 1
                ins = cur[j - 1] + 1
                m = sub if sub < d else d
                cur[j] = m if m < ins else ins
            for j in range(n + 1):
                prev[j] = cur[j]
        return prev[n]

    @njit(cache=True)
    def align(R, lR, O, lO):
        """Global word alignment of reference R (true words) against OCR O. Ops: 1:1 (cost = normalized
        char distance), ref word missing (drop, 1), OCR token extra (insert, 1), one ref word -> two
        OCR tokens (split), two ref words -> one OCR token (merge), both costed by the char distance
        of the joined form + 0.25. -> op codes along the path (0 sub, 1 drop, 2 insert, 3 split,
        4 merge) and per-op ref / ocr indices."""
        n, m = R.shape[0], O.shape[0]
        INF = 1e18
        D = np.full((n + 1, m + 1), INF)
        B = np.zeros((n + 1, m + 1), np.int8)
        D[0, 0] = 0.0
        W = 60
        for i in range(n + 1):
            cj = (i * m) // max(n, 1)
            jlo = cj - W if cj - W > 0 else 0
            jhi = cj + W if cj + W < m else m
            for j in range(jlo, jhi + 1):
                if i == 0 and j == 0:
                    continue
                best, op = INF, -1
                if i > 0 and j > 0:
                    mx = lR[i - 1] if lR[i - 1] > lO[j - 1] else lO[j - 1]
                    c = D[i - 1, j - 1] + lev(R[i - 1], lR[i - 1], O[j - 1], lO[j - 1], O[j - 1], 0) / max(mx, 1)
                    if c < best:
                        best, op = c, 0
                if i > 0 and D[i - 1, j] + 1.0 < best:
                    best, op = D[i - 1, j] + 1.0, 1
                if j > 0 and D[i, j - 1] + 1.0 < best:
                    best, op = D[i, j - 1] + 1.0, 2
                if i > 0 and j > 1:
                    L = lO[j - 2] + lO[j - 1]
                    mx = lR[i - 1] if lR[i - 1] > L else L
                    c = D[i - 1, j - 2] + 0.25 + lev(R[i - 1], lR[i - 1], O[j - 2], lO[j - 2], O[j - 1], lO[j - 1]) / max(mx, 1)
                    if c < best:
                        best, op = c, 3
                if i > 1 and j > 0:
                    L = lR[i - 2] + lR[i - 1]
                    mx = lO[j - 1] if lO[j - 1] > L else L
                    c = D[i - 2, j - 1] + 0.25 + lev(O[j - 1], lO[j - 1], R[i - 2], lR[i - 2], R[i - 1], lR[i - 1]) / max(mx, 1)
                    if c < best:
                        best, op = c, 4
                D[i, j] = best
                B[i, j] = op
        ops = np.empty(n + m, np.int8)
        ri = np.empty(n + m, np.int64)
        oi = np.empty(n + m, np.int64)
        k = 0
        i, j = n, m
        while i > 0 or j > 0:
            op = B[i, j]
            if D[i, j] >= INF:
                break
            ops[k] = op
            ri[k] = i - 1
            oi[k] = j - 1
            k += 1
            if op == 0:
                i -= 1
                j -= 1
            elif op == 1:
                i -= 1
            elif op == 2:
                j -= 1
            elif op == 3:
                i -= 1
                j -= 2
            else:
                i -= 2
                j -= 1
        return ops[:k][::-1].copy(), ri[:k][::-1].copy(), oi[:k][::-1].copy()

    return lev, align


def find_reprints(otoks, index, min_hits=4, band=40, gap=250):
    """Clusters of shared n-grams lying on one diagonal band of one reference."""
    hits = defaultdict(list)
    for i in range(len(otoks) - NG + 1):
        key = " ".join(otoks[i:i + NG])
        for ref, j in index.get(key, ()):
            hits[ref].append((i, j))
    out = []
    for ref, hs in hits.items():
        hs.sort()
        cur = [hs[0]]
        for h in hs[1:]:
            pi, pj = cur[-1]
            if 0 < h[0] - pi <= gap and abs((h[1] - h[0]) - (pj - pi)) <= band and h[1] > pj:
                cur.append(h)
            else:
                if len(cur) >= min_hits:
                    out.append((ref, cur))
                cur = [h]
        if len(cur) >= min_hits:
            out.append((ref, cur))
    return out


def build_index():
    """n-gram -> [(ref, position)] for n-grams that occur at most twice in all references."""
    rt = {}
    for f in sorted(REF_DIR.glob("*.txt")):
        rt[f.stem] = norm_tokens(f.read_text(errors="ignore"))
    cnt = defaultdict(int)
    for name, toks in rt.items():
        for j in range(len(toks) - NG + 1):
            cnt[" ".join(toks[j:j + NG])] += 1
    index = defaultdict(list)
    for name, toks in rt.items():
        for j in range(len(toks) - NG + 1):
            k = " ".join(toks[j:j + NG])
            if cnt[k] <= 2 and len(set(toks[j:j + NG])) >= 3:
                index[k].append((name, j))
    return rt, index


WIN = 50             # reference words per measurement window
NEAR = 0.5           # a 1:1 pair is a near match if its normalized character distance is <= this
SPLIT_NEAR = 0.34    # a split / merge counts as an OCR event only if the joined form nearly matches


def _years(period):
    return (1815, 1825) if period == "1815" else (1880, 1886)


def measure(period="1815", min_ref_words=150):
    """Align every reprint and record per-window counts (windows of WIN reference words) along the
    alignment path: splits, merges, single drops / inserts, words in drop / insert runs of >= 3,
    1:1 pairs, near matches, exact matches, initial right / wrong (for 1:1 near-match pairs)."""
    rt, index = build_index()
    lev, align = _align_kernels()
    y0, y1 = _years(period)
    issues = [f for f in sorted(TEXT_DIR.glob("*/*.txt")) if y0 <= int(f.stem[:4]) <= y1]
    out = (DER / f"ocr_windows_{period}.jsonl").open("w")
    n_seg, t0 = 0, time.time()
    for k, f in enumerate(issues):
        lccn, date = f.parent.name, f.stem.split("_")[0]
        otoks = norm_tokens(f.read_text())
        segs = []
        for ref, cl in find_reprints(otoks, index):
            i0, j0 = cl[0]
            i1, j1 = cl[-1][0] + NG, cl[-1][1] + NG
            if j1 - j0 >= min_ref_words:
                segs.append((len(cl), ref, i0, i1, j0, j1))
        # overlapping OCR spans (the same printing matched to two references): keep the best-supported
        segs.sort(reverse=True)
        taken = []
        for hits, ref, i0, i1, j0, j1 in segs:
            if any(not (i1 <= a0 or i0 >= a1) for a0, a1 in taken):
                continue
            taken.append((i0, i1))
            R, lR = _codes(rt[ref][j0:j1])
            O, lO = _codes(otoks[i0:i1])
            ops, ri, oi = align(R, lR, O, lO)
            n_seg += 1
            wins = defaultdict(lambda: defaultdict(int))
            run_op, run_len, run_w = -1, 0, 0

            def flush():
                if run_op in (1, 2) and run_len:
                    key = ("drop" if run_op == 1 else "insert") + ("_run" if run_len >= 3 else "")
                    wins[run_w][key] += run_len

            for op, a_, b_ in zip(ops, ri, oi):
                w = int(max(a_, 0)) // WIN
                if op in (1, 2):
                    if op == run_op:
                        run_len += 1
                    else:
                        flush()
                        run_op, run_len, run_w = op, 1, w
                    continue
                flush()
                run_op, run_len = -1, 0
                W_ = wins[w]
                if op == 0:
                    rw, ow = rt[ref][j0 + a_], otoks[i0 + b_]
                    W_["pair"] += 1
                    d = lev(R[a_], lR[a_], O[b_], lO[b_], O[b_], 0) / max(lR[a_], lO[b_], 1)
                    if d <= NEAR:
                        W_["near"] += 1
                    W_["init_ok" if rw[:1] == ow[:1] else "init_bad"] += 1
                    W_["exact"] += int(rw == ow)
                elif op == 3:      # ref word a_ -> OCR tokens b_-1, b_
                    L = lO[b_ - 1] + lO[b_]
                    d = lev(R[a_], lR[a_], O[b_ - 1], lO[b_ - 1], O[b_], lO[b_]) / max(lR[a_], L, 1)
                    W_["split" if d <= SPLIT_NEAR else "split_bad"] += 1
                else:              # ref words a_-1, a_ -> OCR token b_
                    L = lR[a_ - 1] + lR[a_]
                    d = lev(O[b_], lO[b_], R[a_ - 1], lR[a_ - 1], R[a_], lR[a_]) / max(lO[b_], L, 1)
                    W_["merge" if d <= SPLIT_NEAR else "merge_bad"] += 1
            flush()
            n_true = j1 - j0
            for w, c in sorted(wins.items()):
                nt = min(WIN, n_true - w * WIN)
                if nt <= 0:
                    continue
                out.write(json.dumps({"lccn": lccn, "date": date, "issue": f.stem, "ref": ref, "ref_start": j0,
                                      "ocr_start": i0, "win": int(w), "n_true": int(nt), **{q: int(v) for q, v in c.items()}}) + "\n")
        if k % 250 == 0:
            out.flush()
            print(f"{k}/{len(issues)} issues, {n_seg} reprint segments, {time.time() - t0:.0f} s", flush=True)
    out.close()
    print(f"{n_seg} segments -> data/derived/newspapers/ocr_windows_{period}.jsonl", flush=True)


def rates(min_near=0.6, min_words=1000, period="1815"):
    """Per title-year OCR rates from the good windows (near-match share of 1:1 pairs >= min_near,
    i.e. the printing and the reference are the same text there)."""
    agg = defaultdict(lambda: defaultdict(float))
    for ln in (DER / f"ocr_windows_{period}.jsonl").open():
        r = json.loads(ln)
        units = r.get("pair", 0) + r.get("split", 0) + r.get("merge", 0) + r.get("split_bad", 0) + r.get("merge_bad", 0)
        good = units >= 10 and (r.get("near", 0) + r.get("split", 0) + r.get("merge", 0)) / units >= min_near
        key = (r["lccn"], r["date"][:4])
        A = agg[key]
        A["n_true_all"] += r["n_true"]
        if not good:
            continue
        A["n_true"] += r["n_true"]
        for f in ("split", "merge", "drop", "insert", "drop_run", "insert_run", "pair", "near", "exact",
                  "init_ok", "init_bad"):
            A[f] += r.get(f, 0)
    out = {}
    for (lccn, y), A in sorted(agg.items()):
        n = A["n_true"]
        if n <= 0:
            out[f"{lccn}/{y}"] = {"n_true": 0, "n_true_all": int(A["n_true_all"])}
            continue
        single = A["split"] + A["merge"] + A["drop"] + A["insert"]
        runs = A["drop_run"] + A["insert_run"]
        out[f"{lccn}/{y}"] = {
            "n_true": int(n), "n_true_all": int(A["n_true_all"]),
            "split": A["split"] / n, "merge": A["merge"] / n, "drop": A["drop"] / n, "insert": A["insert"] / n,
            "run_words": runs / n, "r_single": single / n, "r_total": (single + runs) / n,
            "g": A["init_bad"] / max(1.0, A["init_ok"] + A["init_bad"]),
            "word_acc": A["exact"] / max(1.0, n), "enough": bool(n >= min_words)}
    return out


if __name__ == "__main__":
    {"extract": extract, "refs": refs, "measure": measure}[sys.argv[1]](*sys.argv[2:])
