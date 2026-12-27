"""M8.78 (H296), stage A part 1: choose the period-spelling sources from held texts (no download).

Selection rule (written into results/period_spelling.md before any power was measured):
  1. Candidates: books of the local Hugging Face Gutenberg copy (sedthh) whose title or LoC subjects name a
     diary, journal, letters, correspondence, orderly book or personal narrative; with an author born 1700-1815
     or a subject date range that overlaps 1750-1840; not LoC class P (literature: dialect fiction is not
     manuscript spelling); at least 5,000 word tokens.
  2. Measure each candidate's variant rate: the share of its lowercase word tokens (>= 3 letters) that are not
     in the standard lexicon but lie within edit distance 1 (2 for words of >= 6 letters) of a common lexicon
     word. The standard lexicon is the set of words seen >= 10 times in a fixed sample of 2,500 training books
     of the M8.9 language model (what the standard scorer has learned as spelling).
  3. Calibration: the same rate on 400 random training books of the same era (not candidates). A candidate is
     selected when its rate exceeds the calibration's 99th percentile and 3 times its median.
  4. Each selected book is read by eye (first 40 flagged variants and a sample paragraph) and dropped only for a
     stated reason: OCR noise, a foreign language, dialect or phonetic fiction, or an editor's modernization.
     Pilgrim's phrase and spellings are never used; any book containing them would be dropped.

    .venv/bin/python -I beale/m878_sources.py meta        # metadata pass -> candidates
    .venv/bin/python -I beale/m878_sources.py lexicon     # standard lexicon from training books
    .venv/bin/python -I beale/m878_sources.py measure     # variant rates, calibration, selection
Outputs: data/derived/period_spelling/{candidates.json, lexicon.json.gz, rates.json, selected.json}
"""
import argparse
import gzip
import json
import re
import sys
import unicodedata
import zlib
from collections import Counter
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale.hf_scan import _PGMARK, Source  # noqa: E402
from beale.keyless_lm import book_class  # noqa: E402

OUT = ROOT / "data/derived/period_spelling"
KIND = re.compile(r"\b(diar(y|ies)|journals?|letters|correspondence|orderly[- ]books?|personal narratives?)\b", re.I)
YEAR = re.compile(r"(?<!\d)(1[0-9]{3})(?!\d)")
RANGE = re.compile(r"(?<!\d)(1[5-9]\d\d)\s*-\s*(1[5-9]\d\d)(?!\d)")
WORD = re.compile(r"[A-Za-z]+")


def norm(text):
    return unicodedata.normalize("NFKD", text.replace("’", "'").replace("ſ", "s")).encode("ascii", "ignore").decode()


def all_meta():
    src = Source("sedthh")
    out = []
    for fi, f in enumerate(src.files()):
        t = pq.read_table(f, columns=["METADATA"])
        for row, m in enumerate(t.column(0).to_pylist()):
            d = json.loads(m)
            d["_file"], d["_row"] = fi, row
            out.append(d)
    return out


def is_candidate(d):
    title, subj = d.get("title", "") or "", d.get("subjects", "") or ""
    if not (KIND.search(title) or KIND.search(subj)):
        return False
    locc = [x.strip() for x in (d.get("locc", "") or "").split(";") if x.strip()]
    if any(c[:1] == "P" for c in locc):
        return False
    years = [int(y) for y in YEAR.findall(d.get("authors", "") or "")]
    born_ok = bool(years) and 1700 <= min(years) <= 1815
    rng_ok = any(int(a) <= 1840 and int(b) >= 1750 for a, b in RANGE.findall(subj + " " + title))
    return born_ok or rng_ok


def texts(rows):
    """rows: list of meta dicts -> {text_id: text}"""
    src = Source("sedthh")
    files = src.files()
    want = {}
    for d in rows:
        want.setdefault(d["_file"], set()).add(d["_row"])
    out = {}
    for fi, rs in sorted(want.items()):
        t = pq.read_table(files[fi], columns=["METADATA", "TEXT"])
        M, T = t.column(0).to_pylist(), t.column(1).to_pylist()
        for r in rs:
            tx = T[r] or ""
            if "[Pg" in tx:
                tx = _PGMARK.sub(" ", tx)
            out[json.loads(M[r])["text_id"]] = norm(tx)
    return out


def cmd_meta():
    OUT.mkdir(parents=True, exist_ok=True)
    meta = all_meta()
    cands = [d for d in meta if is_candidate(d)]
    (OUT / "all_meta.json").write_text(json.dumps(meta))
    (OUT / "candidates.json").write_text(json.dumps(cands, indent=0))
    print(len(meta), "books;", len(cands), "candidates")


def cmd_lexicon(nbooks=2500):
    meta = json.loads((OUT / "all_meta.json").read_text())
    cand = {d["text_id"] for d in json.loads((OUT / "candidates.json").read_text())}
    train = [d for d in meta if d["text_id"] not in cand and book_class(d)[0] and not book_class(d)[2]]
    train.sort(key=lambda d: zlib.crc32(f"m878lex{d['text_id']}".encode()))
    pick = train[:nbooks]
    cnt = Counter()
    for tid, tx in texts(pick).items():
        cnt.update(w.lower() for w in WORD.findall(tx))
    lex = {w: c for w, c in cnt.items() if c >= 10}
    with gzip.open(OUT / "lexicon.json.gz", "wt") as f:
        json.dump({"n_books": len(pick), "book_ids": sorted(d["text_id"] for d in pick), "min_count": 10,
                   "words": lex}, f)
    print(len(pick), "books;", len(lex), "lexicon words")


# ------------------------------------------------------------------------------------------ variant detection
def load_lexicon():
    with gzip.open(OUT / "lexicon.json.gz", "rt") as f:
        return json.load(f)["words"]


def deletes(w, d):
    out = {w}
    frontier = {w}
    for _ in range(d):
        nxt = set()
        for x in frontier:
            for i in range(len(x)):
                nxt.add(x[:i] + x[i + 1:])
        out |= nxt
        frontier = nxt
    return out


VOW = set("aeiouy")
SOFT = {frozenset("cs"), frozenset("ck"), frozenset("sz"), frozenset("ij"), frozenset("uv"), frozenset("uw")}


def wdist(a, b, cap=3.0):
    """Spelling-weighted optimal string alignment: vowel for vowel, c/s, c/k, s/z, i/j, u/v, u/w cost 0.5;
    inserting or deleting a vowel, or a letter equal to its neighbor (doubling), costs 0.5; anything else 1."""
    la, lb = len(a), len(b)
    INF = 99.0
    d = [[INF] * (lb + 1) for _ in range(la + 1)]
    d[0][0] = 0.0

    def indel(s, i):  # cost of inserting/deleting s[i]
        ch = s[i]
        if ch in VOW or (i > 0 and s[i - 1] == ch) or (i + 1 < len(s) and s[i + 1] == ch):
            return 0.5
        return 1.0
    for i in range(1, la + 1):
        d[i][0] = d[i - 1][0] + indel(a, i - 1)
    for j in range(1, lb + 1):
        d[0][j] = d[0][j - 1] + indel(b, j - 1)
    for i in range(1, la + 1):
        row_min = INF
        for j in range(1, lb + 1):
            x, y = a[i - 1], b[j - 1]
            if x == y:
                c = 0.0
            elif (x in VOW and y in VOW) or frozenset((x, y)) in SOFT:
                c = 0.5
            else:
                c = 1.0
            v = min(d[i - 1][j] + indel(a, i - 1), d[i][j - 1] + indel(b, j - 1), d[i - 1][j - 1] + c)
            if i > 1 and j > 1 and x == b[j - 2] and a[i - 2] == y:
                v = min(v, d[i - 2][j - 2] + 1.0)
            d[i][j] = v
            row_min = min(row_min, v)
        if row_min > cap:
            return INF
    return d[la][lb]


def skeleton(w):
    """Consonant skeleton with doubled letters collapsed: 'butifull' and 'beautiful' -> 'btfl'."""
    out = []
    for ch in w:
        if ch in VOW:
            continue
        if not out or out[-1] != ch:
            out.append(ch)
    return "".join(out)


def max_cost(n):
    return 1.0 if n <= 4 else (1.5 if n == 5 else (2.0 if n <= 7 else 2.5))


class Matcher:
    """Nearest common lexicon word (count >= 100) under the spelling-weighted distance, within max_cost(len);
    first letters equal or both vowels. Candidates: symmetric deletes (up to 2) and equal consonant skeletons."""

    def __init__(self, lex, common_min=100):
        self.lex = lex
        self.common = {w: c for w, c in lex.items() if c >= common_min and len(w) >= 2}
        self.idx, self.sk = {}, {}
        for w in self.common:
            for x in deletes(w, 2 if len(w) >= 5 else 1):
                self.idx.setdefault(x, []).append(w)
            self.sk.setdefault(skeleton(w), []).append(w)
        self.cache = {}

    def nearest(self, v):
        if v in self.cache:
            return self.cache[v]
        cap = max_cost(len(v))
        cands = set(self.sk.get(skeleton(v), ()))
        for x in deletes(v, 2 if len(v) >= 6 else 1):
            cands.update(self.idx.get(x, ()))
        best, bk = None, None
        for w in cands:
            if not (w[0] == v[0] or (w[0] in VOW and v[0] in VOW)) or abs(len(w) - len(v)) > 2:
                continue
            dd = wdist(v, w, cap)
            if dd <= cap:
                key = (dd, -self.common[w])
                if bk is None or key < bk:
                    best, bk = w, key
        r = (best, bk[0]) if best else (None, None)
        self.cache[v] = r
        return r


def lower_tokens(tx):
    """Lowercase-initial word tokens of >= 3 letters (capitalized tokens skipped: names, sentence starts)."""
    return [w for w in WORD.findall(tx) if len(w) >= 3 and w[0].islower() and w.islower()]


def variant_stats(tx, lex, mt):
    toks = lower_tokens(tx)
    oov = [w for w in toks if w not in lex]
    var = []
    for w in oov:
        s, d = mt.nearest(w)
        if s:
            var.append((w, s))
    n = max(1, len(toks))
    return {"tokens": len(toks), "oov_rate": len(oov) / n, "variant_rate": len(var) / n}, var


def cmd_measure(ncal=400):
    meta = json.loads((OUT / "all_meta.json").read_text())
    cands = json.loads((OUT / "candidates.json").read_text())
    cid = {d["text_id"] for d in cands}
    lexd = load_lexicon()
    with gzip.open(OUT / "lexicon.json.gz", "rt") as f:
        lexbooks = set(json.load(f)["book_ids"])
    lex = set(lexd)
    mt = Matcher(lexd)
    # calibration: training books of the same era (earliest author 1700-1815), not candidates, not lexicon books
    cal = []
    for d in meta:
        if d["text_id"] in cid or d["text_id"] in lexbooks:
            continue
        ok, _, held, lo = book_class(d)
        if ok and not held and lo is not None and 1720 <= lo <= 1815:
            cal.append(d)
    cal.sort(key=lambda d: zlib.crc32(f"m878cal{d['text_id']}".encode()))
    cal = cal[:ncal]
    rates = {"calibration": [], "candidates": []}
    for d, tx in ((d, t) for d_t in [texts(cal)] for d in cal for t in [d_t.get(d["text_id"], "")]):
        st, _ = variant_stats(tx, lex, mt)
        if st["tokens"] >= 5000:
            rates["calibration"].append({"text_id": d["text_id"], "title": d["title"][:80], **st})
    T = texts(cands)
    examples = {}
    for d in cands:
        st, var = variant_stats(T.get(d["text_id"], ""), lex, mt)
        if st["tokens"] < 5000:
            continue
        rec = {"text_id": d["text_id"], "title": d["title"].replace("\r\n", " ")[:120], "authors": d["authors"],
               "locc": d.get("locc", ""), "lm_training": bool(book_class(d)[0] and not book_class(d)[2]), **st}
        rates["candidates"].append(rec)
        examples[d["text_id"]] = Counter(f"{v}>{s}" for v, s in var).most_common(40)
    cr = np.array([r["variant_rate"] for r in rates["calibration"]])
    p99, med = float(np.quantile(cr, 0.99)), float(np.median(cr))
    cut = max(p99, 3 * med)
    rates["cut"] = {"p99": p99, "median": med, "cut": cut, "n_calibration": len(cr)}
    sel = sorted([r for r in rates["candidates"] if r["variant_rate"] > cut], key=lambda r: -r["variant_rate"])
    for r in sel:
        r["top_variants"] = examples[r["text_id"]]
    (OUT / "rates.json").write_text(json.dumps(rates, indent=1))
    (OUT / "above_cut.json").write_text(json.dumps(sel, indent=1))
    print(f"calibration n={len(cr)} median={med:.4f} p99={p99:.4f} cut={cut:.4f}; candidates "
          f"{len(rates['candidates'])}; above cut {len(sel)}")
    for r in sel:
        print(f"{r['text_id']:>6} {r['variant_rate']:.4f} {r['tokens']:>7} {r['title'][:70]} | {r['authors'][:40]}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["meta", "lexicon", "measure"])
    a = ap.parse_args()
    {"meta": cmd_meta, "lexicon": cmd_lexicon, "measure": cmd_measure}[a.cmd]()
