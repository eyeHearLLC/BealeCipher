"""M8.33 (ledger H248, H249): key scans of the bulk OCR book collections.

  H248  Library of Congress Selected Digitized Books (data/raw/loc_pd_books, one row per book)
  H249  British Library books (data/raw/bl_books, one row per page; a volume is rebuilt from its pages)

Every English book dated 1885 or earlier is scanned with the Gutenberg scan's statistics
(gutenberg_scan.score_body: quadgram and alphabet-walk, hyphenated words as one and as two;
letter_scan.score_letters) and the slip refinement of drift_refine on each book's top three starts,
against family-wise thresholds calibrated on this family and frozen before any real cipher is scored.

Order of work (each step resumable; `--part i/n` splits the shards or the work list between workers):

    inventory   books and words by collection and tier (no scoring); lexicon; quality terciles
    timing      wall time of the scan on 200 books (order-shuffled targets, not the real ciphers)
    match       works also held clean (the Gutenberg scan's local copies): metadata, then shingles
    measure     align each pair; drift events, per-word indel rate and wrong-initial rate per stratum
    null        order-shuffled targets over a random sample of the family -> thresholds
    controls    planted keys: natural (clean copy -> OCR copy) and synthetic (re-noised clean text)
    freeze      thresholds and power into data/derived/bulk_books/frozen.json and the report
    scan        the real ciphers; refuses to run until frozen.json exists
    triage      candidates above threshold: decode, tags, held-out halves (A2)
    coverage    the 741 sampled records of M8.13 against the two collections
    report      results/bulk_books.{md,json}

A shard is used only when `<shard>.ok` exists. Python that reads the shards runs with -I:

    NUMBA_NUM_THREADS=2 .venv/bin/python -I -m beale.m833_bulk_books <command> [--part i/n]

Stop a running job after its current unit: touch data/derived/bulk_books/STOP
"""
import argparse
import json
import math
import os
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import drift_refine as DR  # noqa: E402
from beale import gutenberg_scan as GS  # noqa: E402
from beale import letter_scan as LS  # noqa: E402
from beale import period_units as PU  # noqa: E402
from beale.m6_keysearch import P4, WORD_RE, slide_scores, tokenize, word_initials  # noqa: E402

DER = ROOT / "data/derived/bulk_books"
INV = DER / "inventory"
RUNLOG = DER / "run.log"
STOP = DER / "STOP"
FROZEN = DER / "frozen.json"
RES_MD = ROOT / "results/bulk_books.md"
RES_JSON = ROOT / "results/bulk_books.json"
RAW = {"loc": ROOT / "data/raw/loc_pd_books/data", "bl": ROOT / "data/raw/bl_books/data"}
GLOB = {"loc": "train_*.parquet", "bl": "train-*-of-*.parquet"}
N_SHARDS = {"loc": 136, "bl": 61}      # the manifest's 137th row for the Library of Congress is the README
COLL_NAME = {"loc": "Library of Congress", "bl": "British Library"}

TIER_1_MAX = 1822          # tier t1: dated 1822 or earlier (the story's date)
TIER_2_MAX = 1885          # tier t2: 1823-1885 (the pamphlet's date); later or undated books are counted, not scanned
YEAR_MIN = 1400
MIN_WORDS = GS.min_words()             # 975: below this no target can be keyed
REFINE_MIN_WORDS = 20_000              # the drift-refine gain is applied only to texts at least this long (M8.26)
STOP_MIN = 0.12                        # share of English function words below which a text is not an English stream
ALPHA_FW = 0.01
SEED = 20261205


def now():
    return datetime.now().isoformat(timespec="seconds")


def log(msg):
    DER.mkdir(parents=True, exist_ok=True)
    line = f"{now()} {msg}"
    with open(RUNLOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(line, flush=True)


def stop_requested():
    return STOP.exists()


def jdump(obj, path, **kw):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, default=lambda o: o.item() if hasattr(o, "item") else str(o), **kw))
    os.replace(tmp, path)


def jload(path, default=None):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return default


def jsonl(path):
    out = []
    p = Path(path)
    if p.exists():
        with open(p, encoding="utf-8", errors="replace") as f:
            for ln in f:
                try:
                    out.append(json.loads(ln))
                except ValueError:
                    pass
    return out


def append_jsonl(path, obj):
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n")


def wilson(k, n, z=1.96):
    if n == 0:
        return [0.0, 1.0]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [max(0.0, c - h), min(1.0, c + h)]


# =========================================================================== shards and books
def shards(coll):
    """Verified shards only: `<shard>.ok` must exist next to the file."""
    d = RAW[coll]
    return [p for p in sorted(d.glob(GLOB[coll])) if Path(str(p) + ".ok").exists()] if d.exists() else []


def all_shards():
    return [(c, p) for c in ("loc", "bl") for p in shards(c)]


def part_of(items, part):
    if not part:
        return items
    i, n = (int(x) for x in part.split("/"))
    return items[i::n]


def shard_part(items, part):
    """As part_of, but by the number in the shard's name, so that a worker keeps its shards while
    new ones arrive."""
    if not part:
        return items
    i, n = (int(x) for x in part.split("/"))
    return [(c, p) for c, p in items if int(re.search(r"(\d+)", p.name).group(1)) % n == i]


def tier_of(year):
    if year is None or year < YEAR_MIN or year > 2030:
        return "t3"
    return "t1" if year <= TIER_1_MAX else "t2" if year <= TIER_2_MAX else "t3"


def _year_loc(y):
    try:
        y = int(y)
    except (TypeError, ValueError):
        return None
    return y if YEAR_MIN <= y <= 2030 else None


def _year_bl(d):
    if d is None:
        return None
    y = getattr(d, "year", None)
    if y is None:
        m = re.search(r"1[4-9]\d\d", str(d))
        y = int(m.group(0)) if m else None
    return y if y and YEAR_MIN <= y <= 2030 else None


class LocShard:
    """One Library of Congress shard: a book per row. Metadata is read first; a text is converted
    to a Python string only when asked for."""

    def __init__(self, path):
        import pyarrow.parquet as pq
        self.path, self.pf = Path(path), pq.ParquetFile(path)
        self.stem = self.path.stem

    def books(self, texts=True):
        """-> (meta, get_text) per book, one row group at a time. meta: row, id, title, author, year, n_chars."""
        import pyarrow.compute as pc
        row0 = 0
        for g in range(self.pf.num_row_groups):
            tb = self.pf.read_row_group(g, columns=["lccn", "title", "author", "year", "page_count", "filename"])
            md = tb.to_pylist()
            col = self.pf.read_row_group(g, columns=["text"]).column(0) if texts else None
            nch = pc.utf8_length(col).to_pylist() if texts else [None] * len(md)
            for i, m in enumerate(md):
                meta = {"coll": "loc", "shard": self.stem, "row": row0 + i,
                        "id": (m.get("filename") or "").replace("_djvu.txt", "") or f"{self.stem}:{row0 + i}",
                        "lccn": m.get("lccn"), "title": (m.get("title") or "")[:300], "author": (m.get("author") or "")[:160],
                        "year": _year_loc(m.get("year")), "n_pages": m.get("page_count"), "n_chars": nch[i], "lang": "English"}
                yield meta, (lambda i=i: (col[i].as_py() or "")) if texts else None
            row0 += len(md)


class BlShard:
    """One British Library shard: a row per page. A volume is a run of consecutive rows with one
    record_id and increasing page numbers; a page number that does not increase starts a new volume
    of the same record. Volumes are yielded whole; `carry` hands a volume cut by the shard boundary
    to the next shard (see bl_books)."""

    COLS = ["record_id", "date", "title", "place", "pg", "empty_pg", "mean_wc_ocr", "Language_1", "name"]

    def __init__(self, path):
        import pyarrow.parquet as pq
        self.path, self.pf = Path(path), pq.ParquetFile(path)
        self.stem = self.path.stem
        self.names = set(self.pf.schema_arrow.names)

    def volumes(self, texts=True, want=None):
        """-> (meta, pages or None) per volume, in file order. pages: list of page texts in pg order.
        want: {first row of a volume: its page count}; when given, the text column is read only for
        the row groups those volumes lie in (the other volumes get empty pages)."""
        cols = [c for c in self.COLS if c in self.names]
        cur, pages, row0 = None, [], 0
        for g in range(self.pf.num_row_groups):
            ng = self.pf.metadata.row_group(g).num_rows
            load = texts and (want is None or any(a < row0 + ng and a + n > row0 for a, n in want.items()))
            tb = self.pf.read_row_group(g, columns=cols + (["text"] if load else []))
            d = {c: tb.column(c).to_pylist() for c in cols}
            tx = tb.column("text").to_pylist() if load else ([""] * tb.num_rows if texts else None)
            for i in range(tb.num_rows):
                rid, pg = d["record_id"][i], d["pg"][i]
                if cur is None or rid != cur["record_id"] or pg <= cur["_last_pg"]:
                    if cur is not None:
                        yield self._close(cur), pages
                    vol = 0 if cur is None or rid != cur["record_id"] else cur["vol"] + 1
                    cur = {"record_id": rid, "vol": vol, "row": row0 + i, "title": d["title"][i], "date": d["date"][i],
                           "place": d.get("place", [None] * tb.num_rows)[i], "lang": d.get("Language_1", [None] * tb.num_rows)[i],
                           "author": d.get("name", [None] * tb.num_rows)[i], "_wc": [], "_n": 0, "_empty": 0}
                    pages = []
                cur["_last_pg"] = pg
                cur["_n"] += 1
                if d["empty_pg"][i]:
                    cur["_empty"] += 1
                else:
                    w = d["mean_wc_ocr"][i]
                    if w is not None and w == w:
                        cur["_wc"].append(float(w))
                if texts:
                    pages.append(tx[i] or "")
            row0 += tb.num_rows
        if cur is not None:
            yield self._close(cur), pages

    def _close(self, c):
        return {"coll": "bl", "shard": self.stem, "row": c["row"], "id": f"{c['record_id']}_{c['vol']}",
                "record_id": c["record_id"], "vol": c["vol"], "title": (c["title"] or "")[:300],
                "author": (c["author"] or "")[:160], "year": _year_bl(c["date"]), "place": c["place"], "lang": c["lang"],
                "n_pages": c["_n"], "n_empty_pages": c["_empty"],
                "wc_ocr": round(float(np.mean(c["_wc"])), 4) if c["_wc"] else None}


def bl_books(path, texts=True, want=None):
    """Volumes of one British Library shard as (meta, get_pages). A volume that starts in this shard
    and runs on into the next is completed from the next shard's leading rows (if that shard is
    verified; otherwise it is yielded as it stands and marked cut). A shard's leading rows that
    continue the previous shard's last volume are skipped here: they belong to that volume."""
    path = Path(path)
    sh = BlShard(path)
    allp = sorted(RAW["bl"].glob(GLOB["bl"]))
    k = allp.index(path)
    prev_tail = _bl_edge(allp[k - 1], "tail") if k > 0 and Path(str(allp[k - 1]) + ".ok").exists() else None
    nxt = allp[k + 1] if k + 1 < len(allp) and Path(str(allp[k + 1]) + ".ok").exists() else None
    vols = sh.volumes(texts, want)
    first = True
    last = None
    for meta, pages in vols:
        if last is not None:
            yield last[0], (lambda p=last[1]: p)
        if first:
            first = False
            if prev_tail and prev_tail["record_id"] == meta["record_id"] and meta["vol"] == 0 and \
                    _bl_edge(path, "head")["pg"] > prev_tail["pg"]:
                last = None        # continuation of the previous shard's last volume
                continue
        last = (meta, pages)
    if last is not None:
        meta, pages = last
        if nxt is not None:
            head = _bl_edge(nxt, "head")
            tail = _bl_edge(path, "tail")
            if head["record_id"] == meta["record_id"] and head["pg"] > tail["pg"]:
                for m2, p2 in BlShard(nxt).volumes(texts):
                    meta = dict(meta, n_pages=meta["n_pages"] + m2["n_pages"], spans_shards=True)
                    pages = (pages or []) + (p2 or [])
                    break
        elif k + 1 < len(allp):
            meta = dict(meta, maybe_cut=True)
        yield meta, (lambda p=pages: p)


def bl_ready(path):
    """A British Library shard is used once the next shard is verified too (its last volume may
    run on into it), or when it is the last of the 61."""
    allp = sorted(RAW["bl"].glob(GLOB["bl"]))
    k = allp.index(Path(path))
    last = re.search(r"-(\d+)-of-(\d+)", Path(path).name)
    if last and int(last.group(1)) == int(last.group(2)) - 1:
        return True
    return k + 1 < len(allp) and Path(str(allp[k + 1]) + ".ok").exists()


_EDGE = {}


def _bl_edge(path, which):
    """record_id and pg of a shard's first or last row."""
    import pyarrow.parquet as pq
    key = (str(path), which)
    if key not in _EDGE:
        pf = pq.ParquetFile(path)
        g = 0 if which == "head" else pf.num_row_groups - 1
        tb = pf.read_row_group(g, columns=["record_id", "pg"])
        i = 0 if which == "head" else tb.num_rows - 1
        _EDGE[key] = {"record_id": tb.column(0)[i].as_py(), "pg": tb.column(1)[i].as_py()}
    return _EDGE[key]


def iter_books(coll, path, texts=True):
    """-> (meta, get_raw). raw: the OCR text (Library of Congress) or the list of page texts (British Library)."""
    if coll == "loc":
        yield from LocShard(path).books(texts)
    else:
        yield from bl_books(path, texts)


_BL_PAGES = None


def iter_wanted(coll, path, rows):
    """Only the books whose first row is in `rows` (British Library: only their row groups' text is read)."""
    global _BL_PAGES
    rows = set(rows)
    if coll == "loc":
        for meta, get in LocShard(path).books(True):
            if meta["row"] in rows:
                yield meta, get
        return
    if _BL_PAGES is None:
        _BL_PAGES = {(r["shard"], r["row"]): r["n_pages"] for r in load_inventory() if r["coll"] == "bl"}
    stem = Path(path).stem
    want = {r: _BL_PAGES.get((stem, r), 10 ** 6) for r in rows}
    for meta, get in bl_books(path, True, want):
        if meta["row"] in rows:
            yield meta, get


# =========================================================================== text cleaning
_KEY = re.compile(r"[^a-z]+")
HEAD_MIN_REPEATS = 4        # a short standalone line is a running head when its letters repeat at least this often ...
HEAD_MIN_GAP = 500          # ... with a median gap of at least this many characters (page-like spacing, not speaker labels)
HEAD_MAX_WORDS = 8


def _head_key(line):
    return _KEY.sub("", line.lower())


def drop_repeated_lines(text):
    """Plain OCR text without page marks (the Library of Congress files): remove short standalone
    lines (a blank line before and after, at most 8 words) whose letters repeat at least 4 times in the
    book with page-like spacing. Page numbers attached to a head ("24 FAITH AT WORK") are ignored in
    the comparison. -> (text, lines removed)."""
    lines = text.split("\n")
    n = len(lines)
    occ = defaultdict(list)
    pos = 0
    blank = [not ln.strip() for ln in lines]
    for i, ln in enumerate(lines):
        if not blank[i] and len(ln) <= 90 and (i == 0 or blank[i - 1]) and (i == n - 1 or blank[i + 1]):
            s = ln.strip()
            if len(s.split()) <= HEAD_MAX_WORDS:
                k = _head_key(s)
                if len(k) >= 3:
                    occ[k].append((i, pos))
        pos += len(ln) + 1
    drop = set()
    for k, v in occ.items():
        if len(v) >= HEAD_MIN_REPEATS:
            gaps = np.diff([p for _, p in v])
            if float(np.median(gaps)) >= HEAD_MIN_GAP:
                drop.update(i for i, _ in v)
    if not drop:
        return text, 0
    return "\n".join(ln for i, ln in enumerate(lines) if i not in drop), len(drop)


_NUMISH = re.compile(r"^(?:[\W\dIVXLCivxlc]+|\S{0,3}\d\S{0,3})$")   # numerals, roman numerals, short tokens holding a digit
_TOK = re.compile(r"\S+")
_HYPH_BL = re.compile(r"([^\W\d_])[-¬]\s+([a-z])")
HEAD_LOOK = 9               # tokens at the start of a page that may belong to its running head
HEAD_KMAX = 5               # words of a head that are compared


def _page_head(page):
    """-> (token matches of the page's first HEAD_LOOK tokens, [(token index, letters)] of the first
    HEAD_KMAX word tokens among them; page numbers and roman numerals are skipped)."""
    toks = []
    for m in _TOK.finditer(page):
        toks.append(m)
        if len(toks) == HEAD_LOOK:
            break
    words = []
    for i, m in enumerate(toks):
        t = m.group()
        if _NUMISH.match(t):
            continue
        k = _head_key(t)
        if k:
            words.append((i, k))
            if len(words) == HEAD_KMAX:
                break
    return toks, words


def drop_page_heads(pages):
    """Pages known, each one a single line (the British Library rows keep no line breaks): the
    running head sits at the start of the page text, with the page number before, inside or after it.
    A page's first k words (k = 5 ... 2) are a head when the same k words open at least max(4, 2% of
    the pages); one word alone only when it is in capitals, has 4 or more letters and opens at least
    max(6, 3%) of the pages. The head and the numerals around it are removed; otherwise only a leading
    page number is. -> (page texts, heads removed)."""
    heads = [_page_head(p) for p in pages]
    cnt = Counter()
    for _, words in heads:
        ks = tuple(k for _, k in words)
        for j in range(1, len(ks) + 1):
            cnt[ks[:j]] += 1
    n = len(pages)
    need2, need1 = max(4, math.ceil(0.02 * n)), max(6, math.ceil(0.03 * n))
    out, removed = [], 0
    for page, (toks, words) in zip(pages, heads):
        cut = -1
        ks = tuple(k for _, k in words)
        for j in range(len(ks), 0, -1):
            if j >= 2 and cnt[ks[:j]] >= need2:
                cut = words[j - 1][0]
                break
            if j == 1 and cnt[ks[:1]] >= need1:
                t = toks[words[0][0]].group()
                if len(ks[0]) >= 4 and t.upper() == t:
                    cut = words[0][0]
                    break
        if cut >= 0:
            removed += 1
        while cut + 1 < len(toks) and _NUMISH.match(toks[cut + 1].group()):
            cut += 1
        out.append(page[toks[cut].end():] if cut >= 0 else page)
    return out, removed


_LTOK = re.compile(r"[^\W\d_]+")


def rejoin_broken_words(text):
    """The British Library page text keeps no line breaks, so a word broken at a line end without a
    hyphen arrives as two tokens ("num ber", "hus band"): 1.1-2.1% of its words, by far its largest
    source of word-count error. Two letter runs separated by one space are joined when the second is
    lower case, at least one of the two is not a word of the project's lexicon, and the joined form
    is. Two real words are never joined ("any thing" stays). Measured on 14 aligned pairs before the
    freeze: drift events per 10 words 0.150 -> 0.099, merges unchanged; no effect on the Library of
    Congress text (0.066 -> 0.066), which keeps its line structure and is left as it is.
    -> (text, joins made)."""
    L = lexicon()
    out, last, n = [], 0, 0
    pa, pe = None, -1
    for m in _LTOK.finditer(text):
        b = m.group()
        if pa is not None and m.start() == pe + 1 and text[pe] == " " and b.islower() and len(pa) + len(b) >= 4:
            al = pa.lower()
            if (al not in L or b not in L) and (al + b) in L:
                out.append(text[last:pe])
                last = m.start()
                n += 1
                pa, pe = pa + b, m.end()
                continue
        pa, pe = b, m.end()
    out.append(text[last:])
    return "".join(out), n


def clean_text(coll, raw):
    """Raw OCR -> (running text for the word and letter scans, pieces of furniture removed).
    Repeated running heads and page numbers are dropped; a line-end hyphen (or the OCR's own
    soft-hyphen mark) before a lower-case letter is undone (as period_units.ocr_running_text, M8.7)."""
    if coll == "loc":
        t, n = drop_repeated_lines(raw)
        return PU.ocr_running_text(t, eol="join"), n
    pages, n = drop_page_heads(raw)
    return rejoin_broken_words(_HYPH_BL.sub(r"\1\2", "\n".join(pages)))[0], n


# =========================================================================== lexicon and language
LEX_F = DER / "lexicon.txt"
STOPWORDS = frozenset("the of and to in a that is was he for it with as his".split())
_LEX = None


def lexicon():
    """Lower-case word forms seen at least 3 times in the project's clean local corpus
    (data/corpus/gutenberg and data/corpus/keys). Cached."""
    global _LEX
    if _LEX is None:
        if not LEX_F.exists():
            cnt = Counter()
            for d in ("data/corpus/gutenberg", "data/corpus/keys"):
                for f in sorted((ROOT / d).glob("*.txt")):
                    cnt.update(w.lower() for w in WORD_RE.findall(f.read_text(errors="ignore")))
            DER.mkdir(parents=True, exist_ok=True)
            LEX_F.write_text("\n".join(sorted(w for w, c in cnt.items() if c >= 3 and w.isascii())))
        _LEX = frozenset(LEX_F.read_text().split("\n"))
    return _LEX


def quality(tokens, max_tokens=30_000):
    """-> (lexicon-hit rate over tokens of 3 or more letters, share of English function words), on an
    evenly spaced sample of the tokens."""
    if len(tokens) > max_tokens:
        step = len(tokens) // max_tokens
        tokens = tokens[::step]
    L = lexicon()
    long_ = [t.lower() for t in tokens if len(t) >= 3]
    lex = sum(1 for t in long_ if t in L) / max(1, len(long_))
    stop = sum(1 for t in tokens if t.lower() in STOPWORDS) / max(1, len(tokens))
    return round(lex, 4), round(stop, 4)


def is_english(meta, stop):
    lang = (meta.get("lang") or "").strip().lower()
    return lang.startswith("eng") and stop is not None and stop >= STOP_MIN


# =========================================================================== step 0: inventory
def inv_file(coll, stem):
    return INV / f"{coll}_{stem}.jsonl"


def cmd_inventory(args):
    """One line per book: tier, words under both hyphen conventions (tiers t1 and t2: the cleaned
    text the scan will use), lexicon-hit rate, function-word share. Later or undated books: characters
    only (their words are estimated from the characters). No cipher is scored."""
    INV.mkdir(parents=True, exist_ok=True)
    lexicon()
    idle = 0
    while True:
        todo = [(c, p) for c, p in shard_part(all_shards(), args.part) if not Path(str(inv_file(c, p.stem)) + ".done").exists()
                and (c == "loc" or bl_ready(p))]
        n_done = len(list(INV.glob("*.done")))
        if todo or not args.wait or n_done >= sum(N_SHARDS.values()) or idle >= 45 or stop_requested():
            break
        idle += 1               # shards are still arriving: look again in 20 s (gives up after 15 idle minutes)
        time.sleep(20)
    if not todo:
        log(f"inventory part {args.part or 'all'}: nothing to do ({n_done} of {sum(N_SHARDS.values())} shards inventoried)")
        return 0
    log(f"inventory part {args.part or 'all'}: {len(todo)} shards to do")
    for coll, p in todo:
        if stop_requested():
            log("inventory: STOP")
            return 3
        t0 = time.time()
        rows = []
        for meta, get in iter_books(coll, p):
            meta["tier"] = tier_of(meta["year"])
            if coll == "bl" and meta.get("n_chars") is None and meta["tier"] == "t3":
                meta["n_chars"] = sum(len(x) for x in get())
            if meta["tier"] != "t3":
                raw = get()
                if coll == "bl":
                    meta["n_chars"] = sum(len(x) for x in raw)
                text, nfurn = clean_text(coll, raw)
                toks = tokenize(text)
                meta["n_words"] = len(toks)
                meta["n_words_hs"] = len(toks) + sum(t.count("-") for t in toks)
                meta["furniture_lines"] = nfurn
                meta["lex"], meta["stop"] = quality(toks)
                meta["english"] = is_english(meta, meta["stop"])
            rows.append(meta)
        f = inv_file(coll, p.stem)
        tmp = Path(str(f) + ".tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r, default=str) + "\n")
        os.replace(tmp, f)
        Path(str(f) + ".done").write_text(now())
        nt = Counter(r["tier"] for r in rows)
        log(f"inventory {coll} {p.stem}: {len(rows)} books, tiers {dict(nt)}, {time.time() - t0:.0f} s")
    return cmd_inventory(args) if args.wait else 0


def load_inventory():
    rows = []
    for f in sorted(INV.glob("*.jsonl")):
        if Path(str(f) + ".done").exists():
            rows += jsonl(f)
    return rows


def eligible(r):
    """In the scan family: dated 1885 or earlier, an English stream, long enough to key B3."""
    return r["tier"] in ("t1", "t2") and r.get("english") and (r.get("n_words") or 0) >= MIN_WORDS


def quality_value(r):
    """The OCR-quality measure of a book: the British Library's own mean word confidence where it
    is given, otherwise the lexicon-hit rate."""
    if r["coll"] == "bl" and r.get("wc_ocr") is not None:
        return r["wc_ocr"]
    return r.get("lex")


def tercile_cuts(rows):
    """Cut points of the quality measure per collection and tier, over the books in the scan family."""
    cuts = {}
    for coll in ("loc", "bl"):
        for tier in ("t1", "t2"):
            v = [quality_value(r) for r in rows if r["coll"] == coll and r["tier"] == tier and eligible(r)
                 and quality_value(r) is not None]
            if len(v) >= 3:
                cuts[f"{coll}|{tier}"] = [float(np.quantile(v, 1 / 3)), float(np.quantile(v, 2 / 3))]
    return cuts


def stratum_of(r, cuts):
    c = cuts.get(f"{r['coll']}|{r['tier']}")
    q = quality_value(r)
    if c is None or q is None:
        return f"{r['coll']}|{r['tier']}|q?"
    return f"{r['coll']}|{r['tier']}|{'q1' if q < c[0] else 'q2' if q < c[1] else 'q3'}"


def cmd_inventory_summary(args):
    rows = load_inventory()
    out = {"t": now(), "shards_done": {c: len(list(INV.glob(f"{c}_*.done"))) for c in ("loc", "bl")},
           "shards_expected": N_SHARDS, "by": {}}
    cpw = {}
    for coll in ("loc", "bl"):
        R = [r for r in rows if r["coll"] == coll]
        sc = [r for r in R if r["tier"] != "t3" and r.get("n_words")]
        cpw[coll] = sum(r["n_chars"] or 0 for r in sc) / max(1, sum(r["n_words"] for r in sc))
        for tier in ("t1", "t2", "t3"):
            T = [r for r in R if r["tier"] == tier]
            d = {"books": len(T)}
            if tier == "t3":
                d["undated"] = sum(1 for r in T if r["year"] is None)
                d["chars"] = int(sum(r["n_chars"] or 0 for r in T))
                d["words_est"] = int(d["chars"] / cpw[coll]) if cpw[coll] else None
            else:
                E = [r for r in T if eligible(r)]
                d.update(words=int(sum(r.get("n_words") or 0 for r in T)),
                         not_english=sum(1 for r in T if not r.get("english")),
                         english=sum(1 for r in T if r.get("english")),
                         english_too_short_B3=sum(1 for r in T if r.get("english") and (r.get("n_words") or 0) < 975),
                         english_too_short_B1_1312=sum(1 for r in T if r.get("english") and (r.get("n_words") or 0) < 1312),
                         english_too_short_B1_2906=sum(1 for r in T if r.get("english") and (r.get("n_words") or 0) < 2906),
                         scan_books=len(E), scan_words=int(sum(r["n_words"] for r in E)),
                         scan_words_hs=int(sum(r["n_words_hs"] for r in E)),
                         scan_books_ge_20000=sum(1 for r in E if r["n_words"] >= REFINE_MIN_WORDS),
                         furniture_lines=int(sum(r.get("furniture_lines") or 0 for r in T)))
            out["by"][f"{coll}|{tier}"] = d
    out["chars_per_word"] = cpw
    out["tercile_cuts"] = tercile_cuts(rows)
    cuts = out["tercile_cuts"]
    st = defaultdict(lambda: {"books": 0, "words": 0})
    for r in rows:
        if eligible(r):
            s = st[stratum_of(r, cuts)]
            s["books"] += 1
            s["words"] += r["n_words"]
    out["strata"] = dict(sorted(st.items()))
    jdump(out, DER / "inventory_summary.json", indent=1)
    print(json.dumps(out, indent=1))
    return 0


# =========================================================================== the scan of one text
def real_targets():
    """The Gutenberg scan's own target sets (the real ciphers)."""
    return {"h1": GS.TARGETS, "hs": GS.TARGETS_HS, "letters": LS.TARGETS_L}


def shuffled_targets(rng):
    """Order-shuffled copies of every target (same numbers, same length; no key can fit them), as
    period_corpora's null-family. One independent shuffle per target cell."""
    out = {}
    for conv, T in (("h1", GS.TARGETS), ("hs", GS.TARGETS_HS)):
        out[conv] = {stat: {k: rng.permutation(c) for k, c in tg.items()} for stat, tg in T.items()}
    out["letters"] = {k: rng.permutation(c) for k, c in LS.TARGETS_L.items()}
    return out


REFINE_TARGETS = ("B3", "B1_part2")
REFINE_TOP = 3


def _refine_top(W, c, st, pen=None):
    """Slip refinement of a book's top three raw starts for one target and convention.
    -> [{start, z_raw, z_const, z_ref, gain, slips}]"""
    cp = DR.Cipher(c)
    starts = np.array([s - 1 for s, _ in st["top3"]], np.int64)
    pen = pen or DR.DEFAULTS["pen"]
    o, profs = DR.refine_batch(W, cp, starts, pen=pen)
    rows = []
    for k in range(len(starts)):
        sm = DR.summarise(W, cp, int(starts[k]), o[k], profs[k], pen, st["mean"], st["sd"])
        rows.append({"start": int(starts[k]) + 1, "z_raw": round(sm["z_raw"], 3), "z_const": round(sm["z_const"], 3),
                     "z_ref": round(sm["z_ref"], 3), "gain": round(sm["gain"], 3), "slips": sm["slips"],
                     "decode": sm["decode"][:120]})
    return rows


def _ocr_top(W, c, st):
    """The OCR-tolerant matcher of M8.8 (beale.newspapers.ocr_refine_batch: the offset may change at
    any key position, 8 per change) on a book's top three raw starts. Its refined, penalized score is
    standardized like the sliding scan (z_ref). -> (cipher, starts, profiles, [{start, z_ref, z_const}])."""
    from beale import newspapers as NP
    cp = NP.OCRCipher(c)
    starts = np.array([s - 1 for s, _ in st["top3"]], np.int64)
    o, profs = NP.ocr_refine_batch(W, cp, starts)
    _, zc, zref, _ = NP.stats_rows(o, cp.nq, st["mean"], st["sd"])
    return cp, starts, profs, [{"start": int(starts[k]) + 1, "z_ref": round(float(zref[k]), 3), "z_const": round(float(zc[k]), 3)}
                               for k in range(len(starts))]


def scan_text(text, targets, do_letters=True, do_alpha=True, do_refine=True):
    """The whole scan of one cleaned text for one set of targets. Same computation as
    gutenberg_scan.score_body (scan_words under both hyphen conventions) and
    letter_scan.score_letters, plus the refinement of the top three starts of B3 and B1 part 2.
    -> record fields: n_words, quad, alpha, n_words_hs, quad_hs, alpha_hs, n_letters, letters, refine."""
    rec = {}
    W = np.ascontiguousarray(word_initials(text), np.int64)
    rec["n_words"] = int(len(W))
    if len(W) < MIN_WORDS:
        rec["status"] = "too_short"
        return rec
    T1 = targets["h1"] if do_alpha else {"quad": targets["h1"]["quad"]}
    s1 = GS.scan_words(W, T1)
    rec.update(s1)
    ref, ocr = {}, {}
    if do_refine:
        for t in REFINE_TARGETS:
            if s1["quad"].get(t):
                if len(W) >= OCR_MIN_WORDS:
                    ocr[f"h1|{t}"] = _ocr_top(W, targets["h1"]["quad"][t], s1["quad"][t])[3]
                if len(W) >= REFINE_MIN_WORDS:
                    ref[f"h1|{t}"] = _refine_top(W, targets["h1"]["quad"][t], s1["quad"][t])
    Wh = np.ascontiguousarray(word_initials(text, split_hyphens=True), np.int64)
    if len(Wh) != len(W):
        rec["n_words_hs"] = int(len(Wh))
        Th = targets["hs"] if do_alpha else {"quad": targets["hs"]["quad"]}
        sh = GS.scan_words(Wh, Th)
        rec["quad_hs"] = sh["quad"]
        if do_alpha:
            rec["alpha_hs"] = sh["alpha"]
        if do_refine:
            for t in REFINE_TARGETS:
                if sh["quad"].get(t):
                    if len(Wh) >= OCR_MIN_WORDS:
                        ocr[f"hs|{t}"] = _ocr_top(Wh, targets["hs"]["quad"][t], sh["quad"][t])[3]
                    if len(Wh) >= REFINE_MIN_WORDS:
                        ref[f"hs|{t}"] = _refine_top(Wh, targets["hs"]["quad"][t], sh["quad"][t])
    if ref:
        rec["refine"] = ref
    if ocr:
        rec["ocr"] = ocr
    if do_letters:
        L = LS.letter_stream(text)
        rec["n_letters"] = int(len(L))
        if len(L) >= LS.MIN_LETTERS:
            rec["letters"] = LS.score_letters(L, targets=targets["letters"])["quad"]
    return rec


def book_key(meta):
    return f"{meta['coll']}:{meta['shard']}:{meta['row']}"


# =========================================================================== timing (200 books)
def cmd_timing(args):
    """Wall time of the full per-book pipeline (read, clean, tokenize, all statistics, refinement)
    on 200 books of tiers t1 and t2, with order-shuffled targets. No real cipher is scored."""
    rng = np.random.default_rng(SEED + 1)
    n_want = args.n or 200
    inv = [r for r in load_inventory() if eligible(r)]
    by_shard = defaultdict(list)
    for r in inv:
        by_shard[(r["coll"], r["shard"])].append(r["row"])
    keys = sorted(by_shard)
    rng.shuffle(keys)
    rows, t_all = [], time.time()
    per = max(4, n_want // max(1, min(len(keys), 12)))
    for coll, stem in keys[:12]:
        p = RAW[coll] / f"{stem}.parquet"
        want = set(rng.choice(by_shard[(coll, stem)], min(per, len(by_shard[(coll, stem)])), replace=False).tolist())
        t_read = time.time()
        for meta, get in iter_books(coll, p):
            if meta["row"] not in want:
                continue
            t0 = time.time()
            text, _ = clean_text(coll, get())
            t1 = time.time()
            rec = scan_text(text, shuffled_targets(rng))
            t2 = time.time()
            rows.append({"key": book_key(meta), "coll": coll, "n_words": rec["n_words"], "clean_s": t1 - t0, "scan_s": t2 - t1})
        log(f"timing {coll} {stem}: {len(rows)} books so far, shard wall {time.time() - t_read:.0f} s")
        if len(rows) >= n_want:
            break
    rows = rows[1:] if len(rows) > 20 else rows      # the first book pays the numba start-up
    w = sum(r["n_words"] for r in rows)
    s = sum(r["scan_s"] + r["clean_s"] for r in rows)
    out = {"t": now(), "n_books": len(rows), "words": w, "scan_and_clean_secs": round(s, 1),
           "wall_secs_incl_read": round(time.time() - t_all, 1), "numba_threads": os.environ.get("NUMBA_NUM_THREADS"),
           "words_per_sec_one_process": round(w / s, 1),
           "words_per_sec_incl_read": round(w / (time.time() - t_all), 1), "rows": rows}
    jdump(out, DER / "timing.json", indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))
    return 0


# =========================================================================== works also held clean
MATCH = DER / "match"
PAIRS_F = DER / "pairs.jsonl"
PAIR_TEXTS = DER / "pair_texts"
CUTS_F = DER / "strata_cuts.json"
MATCH_MIN_WORDS = 20_000     # as edition_drift: shorter books are not paired
MIN_CONTAIN = 0.20           # shingle containment needed before a pair is aligned (edition_drift.MIN_CONTAIN)
MIN_IN_RUNS = 0.70           # share of the clean body's words inside aligned runs to call it the same work
PAIRS_PER_STRATUM = 80       # pairs aligned per stratum at most (drawn at random among the candidates)
SHINGLE_MOD = 8              # one 5-word sequence in 8 is kept (by hash) for the containment check
_CRC = {}


def frozen_cuts():
    c = jload(CUTS_F)
    if c is None:
        raise SystemExit(f"no {CUTS_F}: run `cuts` once the inventory is complete")
    return c["cuts"]


def cmd_cuts(args):
    """Freeze the quality-tercile cut points from the inventory (no scoring is involved)."""
    rows = load_inventory()
    done = {c: len(list(INV.glob(f"{c}_*.done"))) for c in ("loc", "bl")}
    out = {"t": now(), "shards_in_inventory": done, "shards_expected": N_SHARDS, "cuts": tercile_cuts(rows),
           "measure": {"loc": "lexicon-hit rate (tokens of 3+ letters found in the project's clean-corpus word list)",
                       "bl": "mean of the British Library's per-page mean word confidence (mean_wc_ocr), non-empty pages"}}
    jdump(out, CUTS_F, indent=1)
    print(json.dumps(out, indent=1))
    return 0


def _tok_ids(keys):
    """Match keys -> integers that are the same in every process (CRC-32), so shingle hashes can be
    cached on disk and compared between workers."""
    import zlib
    c = _CRC
    return np.fromiter((c.get(k) or c.setdefault(k, zlib.crc32(k.encode()) + 1) for k in keys), np.uint64, len(keys))


def shingle_sample(tokens, k=5):
    """Sorted unique 32-bit hashes of a text's k-word sequences, one in SHINGLE_MOD kept."""
    from beale import edition_drift as ED
    h = ED._khash(_tok_ids(ED.match_keys(tokens)), k)
    with np.errstate(over="ignore"):
        h = ((h * np.uint64(0x9E3779B97F4A7C15)) >> np.uint64(32)).astype(np.uint32)
    return np.unique(h[h % SHINGLE_MOD == 0])


def containment(sa, sb, n=3000, seed=0):
    """Share of (a sample of) A's kept shingles that occur in B."""
    if not len(sa):
        return 0.0
    if len(sa) > n:
        sa = np.random.default_rng(seed).choice(sa, n, replace=False)
    return float(np.isin(sa, sb).mean())


def _surname(author):
    from beale.edition_drift import _norm
    a = (author or "").split(",")[0]
    return [w for w in _norm(a).split() if len(w) >= 3]


def gut_index():
    """The Gutenberg scan's books (edition_drift.gut_catalog, read-only): by author-name word, and
    title-word statistics for the title-only pass."""
    from beale import edition_drift as ED
    G = ED.gut_catalog()
    by_name, df, inv = defaultdict(list), Counter(), defaultdict(list)
    for g in G:
        t = g["title"] or ""
        m = re.search(r",\s+by\s+(.*)$", t)
        g["_tt"] = set(ED._title_words(t[:m.start()] if m else t))
        df.update(g["_tt"])
        for x in g["_tt"]:
            inv[x].append(g["id"])
        if m:
            for w in set(ED._norm(m.group(1)).split()):
                if len(w) >= 3:
                    by_name[w].append(g)
    idf = {w: math.log(len(G) / c) for w, c in df.items()}
    return {"G": {g["id"]: g for g in G}, "by_name": by_name, "idf": idf, "inv": inv}


def candidates_for(title, author, idx, max_cands=12):
    """Gutenberg ids that may be the same work: the author's surname among the Gutenberg author's
    names and most title content words shared (edition_drift.metadata_candidates); failing that,
    the title-only pass weighted by word rarity (edition_drift.title_candidates). Loose on purpose:
    the shingle check and the alignment decide."""
    from beale import edition_drift as ED
    tt = set(ED._title_words(title, 8))
    if not tt:
        return []
    cands, seen = [], set()
    for w in set(_surname(author)):
        for g in idx["by_name"].get(w, []):
            if g["id"] in seen or not g["_tt"]:
                continue
            seen.add(g["id"])
            k = len(g["_tt"] & tt)
            sc = k / min(len(g["_tt"]), len(tt))
            if k >= 1 and sc >= 0.6 and (g["n_words"] or 0) >= MATCH_MIN_WORDS:
                cands.append((sc, k, g["id"]))
    if cands:
        cands.sort(reverse=True)
        return [c[2] for c in cands[:max_cands]]
    t6 = [w for w in dict.fromkeys(ED._title_words(title, 6)) if w in idx["idf"]]
    tot = sum(idx["idf"][w] for w in t6)
    if len(t6) < 3 or tot <= 0:      # (edition_drift asks for 2 words; 3 here: these catalogs' titles are short and generic)
        return []
    sc = Counter()
    for w in t6:
        if len(idx["inv"][w]) <= 3000:
            for gid in idx["inv"][w]:
                sc[gid] += idx["idf"][w]
    G = idx["G"]
    out = [(v / tot, gid) for gid, v in sc.items() if v / tot >= 0.6 and (G[gid]["n_words"] or 0) >= MATCH_MIN_WORDS
           and sum(idx["idf"][w] for w in G[gid]["_tt"] & set(t6)) >= 0.5 * sum(idx["idf"][w] for w in G[gid]["_tt"])]
    out.sort(reverse=True)
    return [c[1] for c in out[:6]]


def iter_gut(recs):
    """Gutenberg catalog records -> (id, body), the body as the Gutenberg scan scored it. Each local
    shard's needed row groups are read once."""
    import pyarrow.parquet as pq
    from beale import edition_drift as ED
    from beale.hf_scan import _PGMARK, Source
    from beale.ngram import strip_gutenberg
    by, srcs = defaultdict(dict), {}
    for g in recs:
        if g.get("source") and "hf:" in g["source"]:
            by[(g["source"], g["file"])][int(g["id"])] = g.get("raw_id")
        else:
            p = ED.MIRROR / (g.get("file") or f"{g['id']}.txt")
            if p.exists():
                yield int(g["id"]), strip_gutenberg(GS.decode_text(p.read_bytes()))
    for (label, shard), want in sorted(by.items()):
        key = DR._source_key(label)
        if key is None:
            continue
        src = srcs.setdefault(key, Source(key))
        path = src.dir / shard
        if not path.exists():
            continue
        pf = pq.ParquetFile(path)
        ids = pf.read(columns=[src.cols[0]]).column(0).to_pylist()
        rows = {}
        for i, raw in enumerate(ids):
            pg = src.pg_id(raw)
            if pg in want and (want[pg] is None or str(raw) == want[pg]):
                rows.setdefault(pg, i)
        bounds = np.cumsum([0] + [pf.metadata.row_group(g).num_rows for g in range(pf.num_row_groups)])
        by_group = defaultdict(list)
        for pg, i in rows.items():
            g = int(np.searchsorted(bounds, i, side="right") - 1)
            by_group[g].append((pg, i - int(bounds[g])))
        for g, lst in sorted(by_group.items()):
            col = pf.read_row_group(g, columns=[src.cols[1]]).column(0)
            for pg, j in lst:
                t = col[j].as_py() or ""
                if key == "sedthh" and "[Pg" in t:
                    t = _PGMARK.sub(" ", t)
                yield pg, strip_gutenberg(t)


MATCH_CHECK_PER_STRATUM = 400   # books with metadata candidates that go to the shingle check, per stratum (random)


def cmd_match_cands(args):
    """Metadata candidates for the books of the scan family with at least 20,000 words; per stratum
    a random 400 of the books with candidates go on to the shingle check (all, where fewer)."""
    MATCH.mkdir(parents=True, exist_ok=True)
    cuts = frozen_cuts()
    idx = gut_index()
    by, n = defaultdict(list), 0
    for r in sorted(load_inventory(), key=book_key):
        if not eligible(r) or r["n_words"] < MATCH_MIN_WORDS:
            continue
        n += 1
        c = candidates_for(r["title"], r["author"], idx)
        if c:
            by[stratum_of(r, cuts)].append((book_key(r), c))
    rng = np.random.default_rng(SEED + 4)
    out, per = {}, {}
    for s in sorted(by):
        lst = by[s]
        pick = sorted(rng.choice(len(lst), min(MATCH_CHECK_PER_STRATUM, len(lst)), replace=False).tolist())
        per[s] = {"with_candidates": len(lst), "checked": len(pick)}
        for i in pick:
            out[lst[i][0]] = lst[i][1]
    jdump({"t": now(), "n_books_tried": n, "per_stratum": per, "n_selected": len(out), "cands": out}, MATCH / "cands.json")
    need = {g for v in out.values() for g in v}
    log(f"match-cands: {n} books of 20,000+ words; {per}; {len(need)} Gutenberg books to load")
    return 0


def _gut_shard_groups():
    from beale import edition_drift as ED
    cands = jload(MATCH / "cands.json")["cands"]
    need = {g for v in cands.values() for g in v}
    G = {g["id"]: g for g in ED.gut_catalog()}
    groups = defaultdict(list)
    for gid in sorted(need):
        g = G.get(gid)
        if g:
            groups[f"{g.get('source') or 'mirror'}|{g.get('file') if g.get('source') else ''}"].append(g)
    return sorted(groups.items())


def cmd_match_gut(args):
    """Shingle samples of every candidate Gutenberg book, one cache file per local shard."""
    import zlib
    groups = part_of(_gut_shard_groups(), args.part)
    log(f"match-gut part {args.part or 'all'}: {len(groups)} shard groups")
    for name, recs in groups:
        f = MATCH / f"gut_{zlib.crc32(name.encode()):08x}.npz"
        if f.exists():
            continue
        if stop_requested():
            log("match-gut: STOP")
            return 3
        t0 = time.time()
        arrs = {}
        for gid, body in iter_gut(recs):
            arrs[str(gid)] = shingle_sample(tokenize(body))
        tmp = Path(str(f) + ".tmp.npz")
        np.savez(tmp, **arrs)
        os.replace(tmp, f)
        log(f"match-gut {name[-40:]}: {len(arrs)}/{len(recs)} books, {time.time() - t0:.0f} s")
    return 0


def cmd_match_check(args):
    """The shingle check: for every book with candidates, the share of its 5-word sequences found in
    each candidate. One output file per bulk shard."""
    cands = jload(MATCH / "cands.json")["cands"]
    sets = {}
    for f in sorted(MATCH.glob("gut_*.npz")):
        with np.load(f) as z:
            for k in z.files:
                sets[int(k)] = z[k]
    by_shard = defaultdict(dict)
    for key, c in cands.items():
        coll, stem, row = key.split(":")
        by_shard[(coll, stem)][int(row)] = c
    todo = [k for k in part_of(sorted(by_shard), args.part) if not (MATCH / f"checked_{k[0]}_{k[1]}.jsonl.done").exists()]
    log(f"match-check part {args.part or 'all'}: {len(todo)} shards, {len(sets)} Gutenberg shingle sets")
    for coll, stem in todo:
        if stop_requested():
            log("match-check: STOP")
            return 3
        p = RAW[coll] / f"{stem}.parquet"
        if not Path(str(p) + ".ok").exists():
            continue
        t0, rows = time.time(), []
        want = by_shard[(coll, stem)]
        for meta, get in iter_wanted(coll, p, want):
            text, _ = clean_text(coll, get())
            sa = shingle_sample(tokenize(text))
            res = sorted(([g, round(containment(sa, sets[g]), 4)] for g in want[meta["row"]] if g in sets), key=lambda r: -r[1])
            rows.append({"key": book_key(meta), "title": meta["title"][:120], "author": meta["author"][:80],
                         "year": meta["year"], "checked": res})
        f = MATCH / f"checked_{coll}_{stem}.jsonl"
        with open(f, "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")
        Path(str(f) + ".done").write_text(now())
        log(f"match-check {coll} {stem}: {len(rows)} books, "
            f"{sum(1 for r in rows if r['checked'] and r['checked'][0][1] >= MIN_CONTAIN)} above {MIN_CONTAIN}, {time.time() - t0:.0f} s")
    return 0


# =========================================================================== OCR error per stratum
WLEN = 200          # clean words per sampled alignment window (cut into sub-windows of newspapers_ocr.WIN = 50)
N_WIN = 30          # windows sampled per pair
_KERNELS = None


def ocr_windows(ctoks, otoks, ma, body, rng):
    """newspapers_ocr.measure's counts on sampled windows of an aligned pair. ctoks: clean (true)
    words; otoks: OCR tokens; ma: clean index -> OCR index or -1. A window is WLEN clean words whose
    first word and the word after its last are both aligned; the OCR tokens between those anchors
    are aligned word by word with splits and merges. -> one counts dict per sub-window of 50 words."""
    from beale import newspapers_ocr as NO
    global _KERNELS
    if _KERNELS is None:
        _KERNELS = NO._align_kernels()
    lev, align = _KERNELS
    idx = np.nonzero(ma >= 0)[0]
    idx = idx[(idx >= body[0]) & (idx + WLEN < body[1])]
    ok = idx[np.isin(idx + WLEN, np.nonzero(ma >= 0)[0])]
    if not len(ok):
        return [], 0
    starts, last = [], -WLEN
    for a in np.sort(rng.choice(ok, min(len(ok), 6 * N_WIN), replace=False)):
        if a - last >= WLEN:
            starts.append(int(a))
            last = a
    starts = [starts[i] for i in sorted(rng.choice(len(starts), min(N_WIN, len(starts)), replace=False))]
    out, skipped = [], 0
    for a in starts:
        i0, i1 = int(ma[a]), int(ma[a + WLEN])
        R, O = ctoks[a:a + WLEN], otoks[i0:i1]
        if abs(len(O) - WLEN) > 50 or len(O) < 20:
            skipped += 1
            continue
        Rc, lR = NO._codes(R)
        Oc, lO = NO._codes(O)
        ops, ri, oi = align(Rc, lR, Oc, lO)
        wins = defaultdict(lambda: defaultdict(int))
        run = [-1, 0, 0]

        def flush():
            if run[0] in (1, 2) and run[1]:
                wins[run[2]][("drop" if run[0] == 1 else "insert") + ("_run" if run[1] >= 3 else "")] += run[1]

        for op, a_, b_ in zip(ops, ri, oi):
            w = int(max(a_, 0)) // NO.WIN
            if op in (1, 2):
                if op == run[0]:
                    run[1] += 1
                else:
                    flush()
                    run[0], run[1], run[2] = op, 1, w
                continue
            flush()
            run[0], run[1] = -1, 0
            W_ = wins[w]
            if op == 0:
                rw, ow = R[a_], O[b_]
                W_["pair"] += 1
                d = lev(Rc[a_], lR[a_], Oc[b_], lO[b_], Oc[b_], 0) / max(lR[a_], lO[b_], 1)
                if d <= NO.NEAR:
                    W_["near"] += 1
                W_["init_ok" if rw[:1] == ow[:1] else "init_bad"] += 1
                W_["exact"] += int(rw == ow)
            elif op == 3:
                L = lO[b_ - 1] + lO[b_]
                d = lev(Rc[a_], lR[a_], Oc[b_ - 1], lO[b_ - 1], Oc[b_], lO[b_]) / max(lR[a_], L, 1)
                W_["split" if d <= NO.SPLIT_NEAR else "split_bad"] += 1
            else:
                L = lR[a_ - 1] + lR[a_]
                d = lev(Oc[b_], lO[b_], Rc[a_ - 1], lR[a_ - 1], Rc[a_], lR[a_]) / max(lO[b_], L, 1)
                W_["merge" if d <= NO.SPLIT_NEAR else "merge_bad"] += 1
        flush()
        for w, c in sorted(wins.items()):
            nt = min(NO.WIN, WLEN - w * NO.WIN)
            if nt > 0:
                out.append({"n_true": int(nt), **{q: int(v) for q, v in c.items()}})
    return out, skipped


RATE_FIELDS = ("split", "merge", "drop", "insert", "drop_run", "insert_run", "pair", "near", "exact", "init_ok", "init_bad")


def window_rates(wins, min_near=0.6):
    """newspapers_ocr.rates on a list of sub-window counts: only windows where the two copies are the
    same text (near-match share >= 0.6) count. -> counts and rates per true word."""
    A = defaultdict(float)
    for r in wins:
        units = r.get("pair", 0) + r.get("split", 0) + r.get("merge", 0) + r.get("split_bad", 0) + r.get("merge_bad", 0)
        A["n_true_all"] += r["n_true"]
        if not (units >= 10 and (r.get("near", 0) + r.get("split", 0) + r.get("merge", 0)) / units >= min_near):
            continue
        A["n_true"] += r["n_true"]
        for f in RATE_FIELDS:
            A[f] += r.get(f, 0)
    return {k: int(v) for k, v in A.items()}


def rates_from_counts(A):
    n = A.get("n_true", 0)
    if n <= 0:
        return None
    single = A.get("split", 0) + A.get("merge", 0) + A.get("drop", 0) + A.get("insert", 0)
    runs = A.get("drop_run", 0) + A.get("insert_run", 0)
    return {"n_true": int(n), "n_true_all": int(A.get("n_true_all", 0)),
            "split": A.get("split", 0) / n, "merge": A.get("merge", 0) / n, "drop": A.get("drop", 0) / n,
            "insert": A.get("insert", 0) / n, "run_words": runs / n, "r_single": single / n, "r_total": (single + runs) / n,
            "g": A.get("init_bad", 0) / max(1.0, A.get("init_ok", 0) + A.get("init_bad", 0)),
            "word_acc": A.get("exact", 0) / n}


def pair_candidates():
    """Checked pairs above the containment floor, with their stratum; at most PAIRS_PER_STRATUM per
    stratum, drawn at random with a fixed seed (not the best-matching ones: that would favor clean OCR)."""
    cuts = frozen_cuts()
    inv = {book_key(r): r for r in load_inventory() if eligible(r)}
    rows = []
    for f in sorted(MATCH.glob("checked_*.jsonl")):
        if not Path(str(f) + ".done").exists():
            continue
        for r in jsonl(f):
            if r["checked"] and r["checked"][0][1] >= MIN_CONTAIN and r["key"] in inv:
                rows.append({"key": r["key"], "gut_id": r["checked"][0][0], "contain": r["checked"][0][1],
                             "stratum": stratum_of(inv[r["key"]], cuts), "year": inv[r["key"]]["year"],
                             "title": r["title"]})
    rng = np.random.default_rng(SEED + 2)
    by = defaultdict(list)
    for r in sorted(rows, key=lambda r: r["key"]):
        by[r["stratum"]].append(r)
    out, seen_g = [], set()
    for s in sorted(by):
        lst = by[s]
        order = rng.permutation(len(lst))
        k = 0
        for i in order:
            r = lst[int(i)]
            if r["gut_id"] in seen_g:       # one pair per Gutenberg book
                continue
            seen_g.add(r["gut_id"])
            r["order"] = k
            out.append(r)
            k += 1
    return out


def save_pair_texts(key, clean, ocr):
    import gzip
    PAIR_TEXTS.mkdir(parents=True, exist_ok=True)
    with gzip.open(PAIR_TEXTS / (key.replace(":", "_") + ".json.gz"), "wt", encoding="utf-8") as f:
        json.dump({"clean": clean, "ocr": ocr}, f)


def load_pair_texts(key):
    import gzip
    with gzip.open(PAIR_TEXTS / (key.replace(":", "_") + ".json.gz"), "rt", encoding="utf-8") as f:
        d = json.load(f)
    return d["clean"], d["ocr"]


def cmd_measure(args):
    """Align each candidate pair (clean Gutenberg copy = the true words; OCR copy = the bulk book)
    under both hyphen conventions with edition_drift's aligner; keep it when at least 70% of the
    clean body's words lie in aligned runs and the body has 20,000 words; record edition_drift's
    drift events and newspapers_ocr's per-word rates. Stops per stratum at PAIRS_PER_STRATUM accepted
    or tried. Resumable (pairs.jsonl)."""
    from beale import edition_drift as ED
    from beale import newspapers_ocr as NO
    cand = pair_candidates()
    done = {r["key"] for r in jsonl(PAIRS_F)}
    todo = [c for c in cand if c["key"] not in done and c["order"] < PAIRS_PER_STRATUM]
    by_shard = defaultdict(list)
    for c in todo:
        coll, stem, row = c["key"].split(":")
        by_shard[(coll, stem)].append(c)
    G = {g["id"]: g for g in ED.gut_catalog()}
    keys = part_of(sorted(by_shard), args.part)
    log(f"measure part {args.part or 'all'}: {sum(len(by_shard[k]) for k in keys)} pairs in {len(keys)} shards")
    rng = np.random.default_rng(SEED + 3 + (int(args.part.split('/')[0]) if args.part else 0))
    for coll, stem in keys:
        if stop_requested():
            log("measure: STOP")
            return 3
        cs = {int(c["key"].split(":")[2]): c for c in by_shard[(coll, stem)]}
        gut = dict(iter_gut([G[c["gut_id"]] for c in cs.values() if c["gut_id"] in G]))
        for meta, get in iter_wanted(coll, RAW[coll] / f"{stem}.parquet", cs):
            c = cs.get(meta["row"])
            if c is None or c["gut_id"] not in gut:
                continue
            t0 = time.time()
            ocr, _ = clean_text(coll, get())
            clean = gut[c["gut_id"]]
            rec = dict(c, t=now())
            try:
                summ, arrs = ED.align_pair(clean, ocr)
            except Exception as ex:  # noqa: BLE001
                summ, arrs = None, None
                rec["error"] = repr(ex)[:200]
            if summ is None:
                rec["accepted"] = False
            else:
                rec["h1"] = {k: v for k, v in summ["h1"].items()}
                rec["hs"] = {k: v for k, v in summ["hs"].items()}
                rec["accepted"] = bool(min(summ["h1"]["share_words_in_runs"], summ["hs"]["share_words_in_runs"]) >= MIN_IN_RUNS
                                       and summ["h1"]["n_body_words"] >= MATCH_MIN_WORDS)
                if rec["accepted"]:
                    ct, ot = NO.norm_tokens(clean, True), NO.norm_tokens(ocr, True)
                    wins, skipped = ocr_windows(ct, ot, arrs["hs"][0], summ["hs"]["body_a"], rng)
                    rec["win_counts"] = window_rates(wins)
                    rec["win_skipped"] = skipped
                    rec["rates"] = rates_from_counts(rec["win_counts"])
                    save_pair_texts(c["key"], clean, ocr)
            rec["secs"] = round(time.time() - t0, 1)
            append_jsonl(PAIRS_F, rec)
            log(f"measure {c['key']} {c['stratum']} gut {c['gut_id']} accepted={rec['accepted']} "
                f"ev/10w={rec.get('hs', {}).get('events_per_10_words', float('nan')):.3f} "
                f"r={((rec.get('rates') or {}).get('r_total') or float('nan')):.4f} {rec['secs']} s")
    return 0


EXTRA_BELOW = 40      # strata with fewer accepted pairs than this get the second pass
EXTRA_PER_WORK = 3    # second pass: bulk books (different printings or scans) paired with one clean text, at most


def measure_pair(c, clean, ocr, rng):
    """One pair through the alignment, the acceptance rule and the error counts (as cmd_measure)."""
    from beale import edition_drift as ED
    from beale import newspapers_ocr as NO
    t0 = time.time()
    rec = dict(c, t=now())
    try:
        summ, arrs = ED.align_pair(clean, ocr)
    except Exception as ex:  # noqa: BLE001
        summ, arrs = None, None
        rec["error"] = repr(ex)[:200]
    if summ is None:
        rec["accepted"] = False
    else:
        rec["h1"], rec["hs"] = dict(summ["h1"]), dict(summ["hs"])
        rec["accepted"] = bool(min(summ["h1"]["share_words_in_runs"], summ["hs"]["share_words_in_runs"]) >= MIN_IN_RUNS
                               and summ["h1"]["n_body_words"] >= MATCH_MIN_WORDS)
        if rec["accepted"]:
            ct, ot = NO.norm_tokens(clean, True), NO.norm_tokens(ocr, True)
            wins, skipped = ocr_windows(ct, ot, arrs["hs"][0], summ["hs"]["body_a"], rng)
            rec["win_counts"] = window_rates(wins)
            rec["win_skipped"] = skipped
            rec["rates"] = rates_from_counts(rec["win_counts"])
            save_pair_texts(c["key"], clean, ocr)
    rec["secs"] = round(time.time() - t0, 1)
    append_jsonl(PAIRS_F, rec)
    log(f"measure {c['key']} {c['stratum']} clean {c['gut_id']} accepted={rec['accepted']} "
        f"ev/10w={rec.get('hs', {}).get('events_per_10_words', float('nan')):.3f} "
        f"r={((rec.get('rates') or {}).get('r_total') or float('nan')):.4f} {rec['secs']} s")
    return rec


def tcp_index():
    """The hand-keyed period texts the project holds (Evans-TCP, ECCO-TCP; edition_drift's loaders):
    the same index shape as gut_index. Ids are "tcp:<source>:<document>"."""
    from beale import edition_drift as ED
    meta = ED.period_meta()
    by_name, df, inv, G = defaultdict(list), Counter(), defaultdict(list), {}
    for rec in ED.period_members():
        if rec["src"] not in ("evans", "ecco"):
            continue
        m = meta.get((rec["src"], rec["id"]))
        if not m or m.get("n_words_max", 0) < MATCH_MIN_WORDS:
            continue
        g = {"id": f"tcp:{rec['src']}:{rec['doc']}", "title": m.get("title", ""), "n_words": m.get("n_words_max", 0),
             "_tt": set(ED._title_words(m.get("title", ""))), "rec": rec}
        G[g["id"]] = g
        df.update(g["_tt"])
        for x in g["_tt"]:
            inv[x].append(g["id"])
        for w in set(_surname(m.get("author", ""))):
            by_name[w].append(g)
    idf = {w: math.log(len(G) / c) for w, c in df.items()}
    return {"G": G, "by_name": by_name, "idf": idf, "inv": inv}


def cmd_measure_extra(args):
    """Second pass, for strata that the first pass left with fewer than 40 accepted pairs:
    (A) the remaining Gutenberg matches, now allowing up to 3 bulk books (different printings or
    scans) per Gutenberg text; (B) the hand-keyed period texts (Evans-TCP, ECCO-TCP) as the clean
    copy, through the same metadata candidates, shingle check, alignment and acceptance rule.
    Single process; resumable."""
    from beale import edition_drift as ED
    cuts = frozen_cuts()
    inv = {book_key(r): r for r in load_inventory() if eligible(r) and r["n_words"] >= MATCH_MIN_WORDS}
    acc = Counter(r["stratum"] for r in accepted_pairs())
    strata = sorted({stratum_of(r, cuts) for r in inv.values()})
    thin = {s_ for s_ in strata if acc[s_] < EXTRA_BELOW}
    tried = {r["key"] for r in jsonl(PAIRS_F)}
    log(f"measure-extra: accepted so far {dict(sorted(acc.items()))}; second pass for {sorted(thin)}")
    per_g = Counter(r["gut_id"] for r in accepted_pairs())
    todo = {}
    for f in sorted(MATCH.glob("checked_*.jsonl")):          # (A)
        for r in jsonl(f):
            k = r["key"]
            if k in tried or k not in inv or not r["checked"] or r["checked"][0][1] < MIN_CONTAIN:
                continue
            s_, g = stratum_of(inv[k], cuts), r["checked"][0][0]
            if s_ in thin and per_g[g] < EXTRA_PER_WORK:
                per_g[g] += 1
                todo[k] = {"key": k, "gut_id": g, "contain": r["checked"][0][1], "stratum": s_, "year": inv[k]["year"],
                           "title": r["title"], "pass": "extra", "clean_source": "gutenberg"}
    idx = tcp_index()                                         # (B)
    tcp_c = {}
    for k, r in sorted(inv.items()):
        if k in tried or k in todo or stratum_of(r, cuts) not in thin:
            continue
        c = candidates_for(r["title"], r["author"], idx)
        if c:
            tcp_c[k] = c
    need = sorted({g for v in tcp_c.values() for g in v})
    log(f"measure-extra: {len(todo)} further Gutenberg pairs; {len(tcp_c)} books with TCP candidates, {len(need)} TCP texts to load")
    tcp_text, tcp_set = {}, {}
    for g in need:
        try:
            tcp_text[g] = ED.load_period(idx["G"][g]["rec"])[0]
            tcp_set[g] = shingle_sample(tokenize(tcp_text[g]))
        except Exception as ex:  # noqa: BLE001
            log(f"measure-extra: TCP load failed {g} {ex!r}"[:200])
    G = {g["id"]: g for g in ED.gut_catalog()}
    by_shard = defaultdict(set)
    for k in list(todo) + list(tcp_c):
        coll, stem, row = k.split(":")
        by_shard[(coll, stem)].add(int(row))
    rng = np.random.default_rng(SEED + 5)
    n_tcp = 0
    for (coll, stem), rows in sorted(by_shard.items()):
        if stop_requested():
            log("measure-extra: STOP")
            return 3
        keys = [f"{coll}:{stem}:{r}" for r in rows]
        gut = dict(iter_gut([G[todo[k]["gut_id"]] for k in keys if k in todo and todo[k]["gut_id"] in G]))
        for meta, get in iter_wanted(coll, RAW[coll] / f"{stem}.parquet", rows):
            k = book_key(meta)
            ocr, _ = clean_text(coll, get())
            if k in todo:
                if todo[k]["gut_id"] in gut:
                    measure_pair(todo[k], gut[todo[k]["gut_id"]], ocr, rng)
                continue
            sa = shingle_sample(tokenize(ocr))
            res = sorted(([g, round(containment(sa, tcp_set[g]), 4)] for g in tcp_c[k] if g in tcp_set), key=lambda r: -r[1])
            append_jsonl(MATCH / "tcp_checked.jsonl", {"key": k, "title": meta["title"][:120], "year": meta["year"], "checked": res})
            if res and res[0][1] >= MIN_CONTAIN:
                n_tcp += 1
                c = {"key": k, "gut_id": res[0][0], "contain": res[0][1], "stratum": stratum_of(inv[k], cuts), "year": inv[k]["year"],
                     "title": meta["title"][:120], "pass": "extra", "clean_source": "tcp"}
                measure_pair(c, tcp_text[res[0][0]], ocr, rng)
    log(f"measure-extra: done; {n_tcp} TCP pairs aligned; accepted now {dict(sorted(Counter(r['stratum'] for r in accepted_pairs()).items()))}")
    return 0


def accepted_pairs():
    seen, out = set(), []
    for r in jsonl(PAIRS_F):
        if r.get("accepted") and r["key"] not in seen:
            seen.add(r["key"])
            out.append(r)
    return out


def stratum_rates():
    """Per stratum: pairs, pooled and median drift events per 10 clean words (edition_drift), pooled
    per-word rates and wrong-initial rate (newspapers_ocr). Strata with fewer than 30 pairs are
    marked thin; a stratum with no pair takes its collection-and-tier pool."""
    P = accepted_pairs()
    out = {}
    groups = defaultdict(list)
    for r in P:
        groups[r["stratum"]].append(r)
        groups["|".join(r["stratum"].split("|")[:2]) + "|all"].append(r)
    for s, rows in sorted(groups.items()):
        A = defaultdict(float)
        for r in rows:
            for k, v in (r.get("win_counts") or {}).items():
                A[k] += v
        rt = rates_from_counts(A) or {}
        ev = {}
        for conv in ("h1", "hs"):
            n_ev = sum(r[conv]["n_events"] for r in rows)
            n_w = sum(r[conv]["n_body_words"] for r in rows)
            ev[conv] = {"events_per_10_words_pooled": n_ev / max(1, n_w) * 10,
                        "events_per_10_words_median": float(np.median([r[conv]["events_per_10_words"] for r in rows])),
                        "first_letter_differs": float(np.mean([r[conv]["first_letter_differs"] for r in rows])),
                        "share_1000w_windows_no_event": (sum(r[conv]["windows"].get("1000", {}).get("0", 0) for r in rows)
                                                         / max(1, sum(r[conv]["windows"].get("1000", {}).get("n", 0) for r in rows)))}
        per = [r["rates"]["r_total"] for r in rows if r.get("rates")]
        out[s] = {"n_pairs": len(rows), "thin": len(rows) < 30, "words_aligned": int(sum(r["hs"]["n_body_words"] for r in rows)),
                  "drift": ev, "rates": rt, "r_total_median_pair": float(np.median(per)) if per else None,
                  "r_total_iqr_pair": [float(np.quantile(per, 0.25)), float(np.quantile(per, 0.75))] if per else None,
                  "windows_skipped": int(sum(r.get("win_skipped", 0) for r in rows))}
    return out


def cmd_rates(args):
    out = stratum_rates()
    tried = Counter(r["stratum"] for r in jsonl(PAIRS_F))
    for s in out:
        out[s]["pairs_tried"] = tried.get(s, 0)
    jdump({"t": now(), "strata": out}, DER / "ocr_rates.json", indent=1)
    for s, v in out.items():
        rt = v["rates"]
        print(f"{s:14s} pairs {v['n_pairs']:3d}  ev/10w hs {v['drift']['hs']['events_per_10_words_pooled']:.3f} "
              f"(median {v['drift']['hs']['events_per_10_words_median']:.3f})  r_total {rt.get('r_total', float('nan')):.4f} "
              f"g {rt.get('g', float('nan')):.4f}  1000w clean {v['drift']['hs']['share_1000w_windows_no_event']:.2f}")
    return 0


# =========================================================================== null and thresholds
NULL = DER / "null"
NULL_WORDS = 120_000_000      # words of the family sampled for the null (books drawn uniformly at random)
Z_FLOOR = 7.0                 # acceptance rule A1: no sliding-start threshold below the Gutenberg scan's
# One cell = statistic | hyphen convention | target. The family-wise alpha is split equally over the cells.
QUAD_CELLS = [f"quad|h1|{t}" for t in ("B3", "B1", "B1_in_key", "B1_part2")] + [f"quad|hs|{t}" for t in ("B3", "B1_part2")]
ALPHA_CELLS = [f"alpha|h1|{t}" for t in ("B3", "B1_part2", "B1_part1")] + [f"alpha|hs|{t}" for t in ("B3", "B1_part2")]
LETTER_CELLS = [f"letters|h1|{t}" for t in ("B3", "B1_part2")]
GAIN_CELLS = [f"gain|{c}|{t}" for c in ("h1", "hs") for t in REFINE_TARGETS]
OCR_CELLS = [f"ocr|{c}|{t}" for c in ("h1", "hs") for t in REFINE_TARGETS]
# M8.8's strided OCR-matcher scan (statistic rz) on B3, hyphenated = 2 words: in every window of `stride`
# starts the best exact-count start is refined. Stride 60 (M8.8's own) in the tier to 1822; stride 300 in
# 1823-1885, where stride 60 would take about 56 hours on 2 processes and stride 300 about 11.
RZ_CELL = "rz|hs|B3"
RZ300_CELL = "rz300|hs|B3"
# rz is a robust z over a book's own windows, so books with few windows are left out: 10,000 words at stride 60
# (150 windows); 31,000 words at stride 300 (100 windows: in the null, books with fewer gave rz up to 6.98,
# those with 100 or more at most 5.79).
RZ = {RZ_CELL: {"tier": "t1", "stride": 60, "null_fraction": 0.12, "field": "rz", "tag": "rz", "min_words": 10_000, "min_windows": 0},
      RZ300_CELL: {"tier": "t2", "stride": 300, "null_fraction": 0.05, "field": "rz300", "tag": "rz300", "min_words": 31_000,
                   "min_windows": 100}}
RZ_TIER = "t1"
RZ_MIN_WORDS = 10_000              # the null samples and the control scans were drawn at this floor for both cells
ALL_CELLS = QUAD_CELLS + ALPHA_CELLS + LETTER_CELLS + GAIN_CELLS + OCR_CELLS + [RZ_CELL, RZ300_CELL]
CAND_STATS = ("gain", "ocr", "rz", "rz300")  # cells whose statistic is taken on candidates, not on every start
N_OCR_SHUFFLES = 6                 # order shuffles per null book and cell for the OCR-matcher statistic
OCR_MIN_WORDS = 5_000              # the top-three OCR-matcher cells apply to texts at least this long: in shorter ones the
                                   # book's own mean and sd rest on few starts and the null z_ref runs high (9.2 in 1,000 words)
ALPHA_CELL = ALPHA_FW / len(ALL_CELLS)
ZB = LS.ZBINS


def _zhist(z):
    return np.histogram(np.clip(z, ZB[0], ZB[-1] - 1e-6), ZB)[0]


def alpha_per_start(W, c, max_bad=0.05, n_shuffle=8, seed=0):
    """alpha_keysearch.scan with the per-start z returned (the same arithmetic, line for line):
    -> (z over the prose-like starts, record as alpha_scan's) or (None, None)."""
    from beale import alpha_keysearch as AK
    c = np.asarray(c, np.int64)
    sc = AK.slide_alpha(W, c)
    if len(sc) < 2:
        return None, None
    rng = np.random.default_rng(seed)
    base = np.mean([AK.slide_alpha(W, rng.permutation(c)) for _ in range(n_shuffle)], axis=0)
    ex = sc - base
    ok = AK._bad_fraction(AK.nonprose_mask(W), c) <= max_bad
    if ok.sum() < 100:
        return None, None
    v = np.where(ok, ex, -9.0)
    b = int(np.argmax(v))
    m, sd = ex[ok].mean(), ex[ok].std()
    return (ex[ok] - m) / (sd + 1e-12), {"z": float((ex[b] - m) / (sd + 1e-12)), "start": b + 1, "n_starts": int(ok.sum())}


def alpha_per_start_segmented(W, c):
    """As gutenberg_scan._alpha: overlapping segments for very long books; z pooled over segments."""
    maxc = int(c.max())
    if len(W) <= 2 * GS.ALPHA_SEGMENT:
        return alpha_per_start(W, c)
    zs, best = [], None
    for off in range(0, len(W) - maxc + 1, GS.ALPHA_SEGMENT):
        z, r = alpha_per_start(W[off: off + GS.ALPHA_SEGMENT + maxc - 1], c)
        if z is None:
            continue
        zs.append(z)
        if best is None or r["z"] > best["z"]:
            best = dict(r, start=r["start"] + off)
    if best is None:
        return None, None
    best["n_starts"] = int(sum(len(z) for z in zs))
    return np.concatenate(zs), best


def null_scan(text, rng):
    """The scan of one text with order-shuffled targets, keeping the per-start z of every cell.
    -> (cells: {cell: {z, n} or {gains}}, hists: {cell: histogram})."""
    T = shuffled_targets(rng)
    cells, hists = {}, {}
    W = np.ascontiguousarray(word_initials(text), np.int64)
    Wh = np.ascontiguousarray(word_initials(text, split_hyphens=True), np.int64)
    out = {"n_words": int(len(W)), "n_words_hs": int(len(Wh))}
    for conv, Wc in (("h1", W), ("hs", Wh)):
        if conv == "hs" and len(Wh) == len(W):
            continue
        for t, c in T[conv]["quad"].items():
            if len(Wc) < int(c.max()):
                continue
            sc = slide_scores(Wc, c, P4)
            st = GS._stats(sc)
            cell = f"quad|{conv}|{t}"
            hists[cell] = _zhist((sc - st["mean"]) / (st["sd"] + 1e-12))
            cells[cell] = {"z": st["z"], "n": st["n_starts"]}
            if t in REFINE_TARGETS and len(Wc) >= REFINE_MIN_WORDS:
                rows = _refine_top(Wc, c, st)
                cells[f"gain|{conv}|{t}"] = {"gains": [r["gain"] for r in rows], "z_const": [r["z_const"] for r in rows]}
        for t, c in T[conv]["alpha"].items():
            if len(Wc) < int(c.max()):
                continue
            z, r = alpha_per_start_segmented(Wc, c)
            if z is None:
                continue
            cell = f"alpha|{conv}|{t}"
            hists[cell] = _zhist(z)
            cells[cell] = {"z": round(r["z"], 4), "n": r["n_starts"]}
    L = LS.letter_stream(text)
    out["n_letters"] = int(len(L))
    for t, c in T["letters"].items():
        if len(L) < int(c.max()):
            continue
        sc = slide_scores(L, c, P4)
        st = GS._stats(sc)
        cell = f"letters|h1|{t}"
        hists[cell] = _zhist((sc - st["mean"]) / (st["sd"] + 1e-12))
        cells[cell] = {"z": st["z"], "n": st["n_starts"]}
    out["cells"] = cells
    return out, hists


def null_sample():
    """The books of the null: drawn uniformly at random from the scan family (so every start of the
    family is equally likely to be in the null), about NULL_WORDS words. Fixed once (null/sample.json)."""
    f = NULL / "sample.json"
    d = jload(f)
    if d is None:
        inv = sorted((r for r in load_inventory() if eligible(r)), key=book_key)
        tot = sum(r["n_words"] for r in inv)
        frac = min(1.0, NULL_WORDS / max(1, tot))
        rng = np.random.default_rng(SEED + 10)
        pick = rng.random(len(inv)) < frac
        keys = [book_key(r) for r, k in zip(inv, pick) if k]
        d = {"t": now(), "family_books": len(inv), "family_words": tot, "fraction": frac, "n": len(keys),
             "words": int(sum(r["n_words"] for r, k in zip(inv, pick) if k)), "keys": keys}
        jdump(d, f)
    return d


def cmd_null(args):
    """Order-shuffled targets over the null sample. One unit = one bulk shard. Resumable."""
    NULL.mkdir(parents=True, exist_ok=True)
    smp = null_sample()
    by_shard = defaultdict(set)
    for k in smp["keys"]:
        coll, stem, row = k.split(":")
        by_shard[(coll, stem)].add(int(row))
    todo = [k for k in part_of(sorted(by_shard), args.part) if not (NULL / f"{k[0]}_{k[1]}.done").exists()]
    log(f"null part {args.part or 'all'}: {len(todo)} shards to do; sample {smp['n']} books, {smp['words']:,} words")
    for coll, stem in todo:
        if stop_requested():
            log("null: STOP")
            return 3
        t0 = time.time()
        rng = np.random.default_rng([SEED + 11, int.from_bytes(f"{coll}{stem}".encode(), "little") % (2 ** 32)])
        H = {c: np.zeros(len(ZB) - 1, np.int64) for c in ALL_CELLS if c.split("|")[0] not in CAND_STATS}
        rows = []
        for meta, get in iter_wanted(coll, RAW[coll] / f"{stem}.parquet", by_shard[(coll, stem)]):
            text, _ = clean_text(coll, get())
            rec, hists = null_scan(text, rng)
            for c, h in hists.items():
                H[c] += h
            rec["key"] = book_key(meta)
            rows.append(rec)
        np.savez(NULL / f"{coll}_{stem}.tmp.npz", **{c.replace("|", "__"): h for c, h in H.items()})
        os.replace(NULL / f"{coll}_{stem}.tmp.npz", NULL / f"{coll}_{stem}.npz")
        with open(NULL / f"{coll}_{stem}.jsonl", "w") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")
        (NULL / f"{coll}_{stem}.done").write_text(now())
        log(f"null {coll} {stem}: {len(rows)} books, {sum(r['n_words'] for r in rows):,} words, {time.time() - t0:.0f} s")
    return 0


def cmd_null_ocr(args):
    """Null of the OCR-matcher statistic (cells ocr|convention|target): for every book of the null
    sample and each cell, N_OCR_SHUFFLES order-shuffled targets; each gives the z_ref of the book's
    top three starts. One unit = one bulk shard. Resumable."""
    NULL.mkdir(parents=True, exist_ok=True)
    smp = null_sample()
    by_shard = defaultdict(set)
    for k in smp["keys"]:
        coll, stem, row = k.split(":")
        by_shard[(coll, stem)].add(int(row))
    todo = [k for k in part_of(sorted(by_shard), args.part) if not (NULL / f"ocr_{k[0]}_{k[1]}.done").exists()]
    log(f"null-ocr part {args.part or 'all'}: {len(todo)} shards to do")
    for coll, stem in todo:
        if stop_requested():
            log("null-ocr: STOP")
            return 3
        t0 = time.time()
        rng = np.random.default_rng([SEED + 12, int.from_bytes(f"{coll}{stem}".encode(), "little") % (2 ** 32)])
        rows = []
        for meta, get in iter_wanted(coll, RAW[coll] / f"{stem}.parquet", by_shard[(coll, stem)]):
            text, _ = clean_text(coll, get())
            W = np.ascontiguousarray(word_initials(text), np.int64)
            Wh = np.ascontiguousarray(word_initials(text, split_hyphens=True), np.int64)
            cells = {}
            for conv, Wc in (("h1", W), ("hs", Wh)):
                if conv == "hs" and len(Wh) == len(W):
                    continue
                for t in REFINE_TARGETS:
                    c0 = GS.TARGETS["quad"][t]
                    if len(Wc) < int(c0.max()):
                        continue
                    vals = []
                    for _ in range(N_OCR_SHUFFLES):
                        c = rng.permutation(c0)
                        st = GS._stats(slide_scores(Wc, c, P4))
                        vals.append([r["z_ref"] for r in _ocr_top(Wc, c, st)[3]])
                    cells[f"ocr|{conv}|{t}"] = vals
            rows.append({"key": book_key(meta), "n_words": int(len(W)), "cells": cells})
        with open(NULL / f"ocr_{coll}_{stem}.jsonl", "w") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")
        (NULL / f"ocr_{coll}_{stem}.done").write_text(now())
        log(f"null-ocr {coll} {stem}: {len(rows)} books, {time.time() - t0:.0f} s")
    return 0


def rz_family(cell=RZ_CELL, sample=False):
    """The books a strided pass covers: the scan family's books of its tier with at least the cell's
    minimum words. (The null sample was drawn at 10,000 words for both cells; null books below a
    cell's minimum are left out of its threshold.)"""
    tier = RZ[cell]["tier"]
    lo = RZ_MIN_WORDS if sample else RZ[cell]["min_words"]
    return sorted((r for r in load_inventory() if eligible(r) and r["tier"] == tier and r["n_words_hs"] >= lo), key=book_key)


def rz_null_sample(cell=RZ_CELL):
    f = NULL / f"{RZ[cell]['tag']}_sample.json"
    d = jload(f)
    if d is None:
        fam = rz_family(cell, sample=True)
        rng = np.random.default_rng(SEED + 13 + RZ[cell]["stride"])
        keys = [book_key(r) for r, k in zip(fam, rng.random(len(fam)) < RZ[cell]["null_fraction"]) if k]
        d = {"t": now(), "cell": cell, "family_books": len(fam), "fraction": RZ[cell]["null_fraction"], "n": len(keys), "keys": keys}
        jdump(d, f)
    return d


def cmd_null_rz(args):
    """Null of the strided passes: an order-shuffled B3 through newspapers.issue_scan (at the pass's
    stride) over a random sample of the books the pass covers (hyphenated = 2 words); every
    candidate's rz is kept (starts that converge to one solution count once, as M8.8). One unit = one
    bulk shard. Resumable."""
    from beale import newspapers as NP
    NULL.mkdir(parents=True, exist_ok=True)
    c0 = GS.TARGETS["quad"]["B3"]
    for cell, cfg in RZ.items():
        if args.cell and args.cell != cell:
            continue
        tag = cfg["tag"]
        smp = rz_null_sample(cell)
        by_shard = defaultdict(set)
        for k in smp["keys"]:
            coll, stem, row = k.split(":")
            by_shard[(coll, stem)].add(int(row))
        todo = [k for k in part_of(sorted(by_shard), args.part) if not (NULL / f"{tag}_{k[0]}_{k[1]}.done").exists()]
        log(f"null-rz {cell} part {args.part or 'all'}: {len(todo)} shards to do; sample {smp['n']} of {smp['family_books']} books")
        for coll, stem in todo:
            if stop_requested():
                log("null-rz: STOP")
                return 3
            t0 = time.time()
            rng = np.random.default_rng([SEED + 14 + cfg["stride"], int.from_bytes(f"{coll}{stem}".encode(), "little") % (2 ** 32)])
            rz, zr, per = [], [], []
            for meta, get in iter_wanted(coll, RAW[coll] / f"{stem}.parquet", by_shard[(coll, stem)]):
                text, _ = clean_text(coll, get())
                W = np.ascontiguousarray(word_initials(text, split_hyphens=True), np.int64)
                if len(W) < max(RZ_MIN_WORDS, int(c0.max()) + 500):
                    continue
                cp, r = rz_scan(W, rng.permutation(c0), cfg["stride"])
                k = NP._dedupe(r)
                rz.append(r["rz"][k])
                zr.append(r["z_ref"][k])
                per.append({"key": book_key(meta), "n_words_hs": int(len(W)), "n": int(len(k)), "rz_max": float(r["rz"][k].max())})
            np.savez_compressed(NULL / f"{tag}_{coll}_{stem}.tmp.npz", rz=np.concatenate(rz) if rz else np.zeros(0),
                                z_ref=np.concatenate(zr) if zr else np.zeros(0))
            os.replace(NULL / f"{tag}_{coll}_{stem}.tmp.npz", NULL / f"{tag}_{coll}_{stem}.npz")
            with open(NULL / f"{tag}_{coll}_{stem}.jsonl", "w") as fh:
                for r_ in per:
                    fh.write(json.dumps(r_) + "\n")
            (NULL / f"{tag}_{coll}_{stem}.done").write_text(now())
            log(f"null-rz {cell} {coll} {stem}: {len(per)} books, {sum(x['n'] for x in per):,} candidates, {time.time() - t0:.0f} s")
    return 0


def gpd_threshold(g, K, alpha, boot=400, seed=0):
    """newspapers_scan.gpd_threshold: generalized Pareto tail above the null's 99th percentile
    (probability-weighted moments); the threshold with family-wise rate alpha over K candidates, as
    the point estimate and as the bootstrap upper 95% (the pre-registered value, as M8.8)."""
    from beale import newspapers as NP
    rng = np.random.default_rng(seed)
    g = np.asarray(g, float)
    u = float(np.quantile(g, 0.99))
    y = g[g > u] - u
    pu = float((g > u).mean())
    p_ = alpha / K

    def T(yy):
        xi, sig = NP.gpd_pwm(yy)
        return u + (sig / xi) * ((p_ / pu) ** (-xi) - 1) if abs(xi) > 1e-6 else u + sig * np.log(pu / p_)
    Ts = [T(rng.choice(y, len(y))) for _ in range(boot)]
    xi, sig = NP.gpd_pwm(y)
    return {"n": int(len(g)), "u": u, "n_above_u": int(len(y)), "xi": float(xi), "sigma": float(sig), "T_point": float(T(y)),
            "T_up95": float(np.quantile(Ts, 0.95)), "K": int(K), "q999": float(np.quantile(g, 0.999)), "max": float(g.max())}


def family_sizes(tiers=("t1", "t2")):
    """Starts per cell over the whole scan family (both collections, the tiers given), from the
    inventory. Letter counts come from the words and the null sample's letters-per-word ratio."""
    inv = [r for r in load_inventory() if eligible(r) and r["tier"] in tiers]
    nul = [r for f in sorted(NULL.glob("*.jsonl")) if not f.name.startswith(("ocr_", "rz_", "rz300_")) for r in jsonl(f)]
    lpw = sum(r["n_letters"] for r in nul) / max(1, sum(r["n_words"] for r in nul)) if nul else 4.5
    mx = {t: int(c.max()) for t, c in GS.TARGETS["quad"].items()}
    mx.update({t: int(c.max()) for t, c in GS.TARGETS["alpha"].items()})
    N, K = {}, {}
    for cell in ALL_CELLS:
        stat, conv, t = cell.split("|")
        if cell in RZ:          # windows in the books of the tier the strided pass covers
            K[cell] = int(sum(-(-(r["n_words_hs"] - mx[t] + 1) // RZ[cell]["stride"]) for r in rz_family(cell)))
            continue
        nw = np.array([r["n_words_hs"] if conv == "hs" else r["n_words"] for r in inv], float)
        if conv == "hs":
            nw = np.where(np.array([r["n_words_hs"] != r["n_words"] for r in inv]), nw, 0)
        if stat == "letters":
            nw = nw * lpw
        if stat == "gain":
            K[cell] = int(REFINE_TOP * (nw >= REFINE_MIN_WORDS).sum())
        elif stat == "ocr":
            K[cell] = int(REFINE_TOP * (nw >= max(mx[t], OCR_MIN_WORDS)).sum())
        else:
            N[cell] = int(np.maximum(nw - mx[t] + 1, 0).sum())
            K[cell] = int((nw >= mx[t]).sum())
    return {"books": len(inv), "words": int(sum(r["n_words"] for r in inv)), "letters_per_word": lpw,
            "starts": N, "book_cells": K, "total_starts": int(sum(N.values()))}


def compute_thresholds():
    """Family-wise thresholds per cell at alpha = 0.01 / (number of cells).
    z cells: pooled per-start null z -> letter_scan._tail_fit (Gaussian tail of free scale and
    exponential tail, as period_corpora); threshold = max(7.0, the larger fitted z at which the expected
    null exceedances over the family's starts for that cell equal alpha_cell).
    gain cells: drift_refine's recipe: exponential tail above the null's 95th percentile, at
    alpha_cell over K = 3 x the family's books of 20,000+ words.
    ocr cells (the OCR matcher's z_ref on each of a book's top three starts) and the strided cells (rz):
    the larger of two tail fits, as for the z cells: M8.8's recipe (generalized Pareto tail above the
    null's 99th percentile, bootstrap upper 95%) and an exponential tail above the quantile that leaves
    about 500-700 null candidates (the 99th percentile for the ocr cells, the 99.9th for the strided
    cells). The null's own maxima (6.75 in 655,000 strided candidates) sit too close to the Pareto
    value for it to stand alone. The two hyphen conventions of one ocr target share one fit and one
    threshold: all their null candidates pooled, at 2 x alpha_cell over K = 3 x the family's books,
    both conventions; a strided cell's K is its family's windows."""
    from beale.period_corpora import _fit
    H, rows = {}, []
    orow = [r for f in sorted(NULL.glob("ocr_*.jsonl")) if (NULL / (f.stem + ".done")).exists() for r in jsonl(f)]
    for f in sorted(NULL.glob("*.npz")):
        if not (NULL / (f.stem + ".done")).exists() or f.name.startswith(("rz_", "rz300_", "ocr_")):
            continue
        with np.load(f) as z:
            for k in z.files:
                c = k.replace("__", "|")
                H[c] = H.get(c, 0) + z[k]
        rows += jsonl(NULL / (f.stem + ".jsonl"))
    fam = family_sizes()
    out = {"alpha_fw": ALPHA_FW, "n_cells": len(ALL_CELLS), "alpha_cell": ALPHA_CELL, "family": fam,
           "null_books": len(rows), "null_words": int(sum(r["n_words"] for r in rows)), "cells": {}}
    for cell in ALL_CELLS:
        stat = cell.split("|")[0]
        if cell in RZ:
            parts, n_books = [], 0
            for f in sorted(NULL.glob(f"{RZ[cell]['tag']}_*.npz")):
                if not (NULL / (f.stem + ".done")).exists():
                    continue
                a, off = np.load(f)["rz"], 0
                for r in jsonl(NULL / (f.stem + ".jsonl")):       # the arrays are stored book after book
                    if r["n_words_hs"] >= RZ[cell]["min_words"]:
                        parts.append(a[off:off + r["n"]])
                        n_books += 1
                    off += r["n"]
            g = np.concatenate(parts) if parts else np.zeros(0)
            if len(g) < 50_000:
                out["cells"][cell] = {"n_null": int(len(g)), "threshold": None}
                continue
            K = max(fam["book_cells"][cell], 1)
            gp = gpd_threshold(g, K, ALPHA_CELL)
            tm = DR.tail_model(g, 0.999)
            ex = float(DR.tail_threshold(tm, K, ALPHA_CELL))
            out["cells"][cell] = {"n_null": int(len(g)), "null_books": n_books, "K": K, "gpd": gp, "exp_tail": tm, "exp_tail_quantile": 0.999,
                                  "exp_tail_threshold": round(ex, 3), "null_q99": gp["u"], "null_max": gp["max"],
                                  "threshold": round(max(gp["T_up95"], ex), 3)}
            continue
        if stat == "ocr":
            t = cell.split("|")[2]
            both = [f"ocr|{cv}|{t}" for cv in ("h1", "hs")]
            g = np.array([x for r in orow if r["n_words"] >= OCR_MIN_WORDS for c2 in both for v in r["cells"].get(c2, []) for x in v], float)
            if len(g) < 5000:
                out["cells"][cell] = {"n_null": int(len(g)), "threshold": None}
                continue
            K = max(sum(fam["book_cells"][c2] for c2 in both), 1)
            gp = gpd_threshold(g, K, 2 * ALPHA_CELL)
            tm = DR.tail_model(g, 0.99)
            ex = float(DR.tail_threshold(tm, K, 2 * ALPHA_CELL))
            out["cells"][cell] = {"n_null": int(len(g)), "K": K, "pooled_with": both, "gpd": gp, "exp_tail": tm, "exp_tail_quantile": 0.99,
                                  "exp_tail_threshold": round(ex, 3), "null_q99": gp["u"], "null_max": gp["max"],
                                  "threshold": round(max(gp["T_up95"], ex), 3)}
            continue
        if stat == "gain":
            g = np.array([x for r in rows for x in r["cells"].get(cell, {}).get("gains", [])], float)
            if len(g) < 200:
                out["cells"][cell] = {"n_null": int(len(g)), "threshold": None}
                continue
            tm = DR.tail_model(g, 0.95)
            thr = float(DR.tail_threshold(tm, max(fam["book_cells"][cell], 1), ALPHA_CELL))
            out["cells"][cell] = {"n_null": int(len(g)), "K": fam["book_cells"][cell], "tail": tm,
                                  "null_q99": float(np.quantile(g, 0.99)), "null_max": float(g.max()),
                                  "threshold": round(thr, 3)}
            continue
        h = np.asarray(H.get(cell, np.zeros(len(ZB) - 1)), float)
        mxs = np.array([r["cells"][cell]["z"] for r in rows if cell in r["cells"]], float)
        if h.sum() < 1e5:
            out["cells"][cell] = {"null_starts": int(h.sum()), "threshold": None}
            continue
        f = _fit(h, max(fam["starts"][cell], 1) / ALPHA_CELL)
        fit_z = max(f["gauss_fit"]["z_at_1_over_N"], f["exp_fit"]["z_at_1_over_N"])
        out["cells"][cell] = {"null_starts": int(h.sum()), "family_starts": fam["starts"][cell],
                              "null_max_z": float(mxs.max()) if len(mxs) else None,
                              "null_book_max_q99": float(np.quantile(mxs, 0.99)) if len(mxs) else None,
                              "fit_range": f["fit_range"], "gauss_fit": f["gauss_fit"], "exp_fit": f["exp_fit"],
                              "empirical": f["empirical"], "fitted_z": round(fit_z, 3),
                              "threshold": round(max(Z_FLOOR, fit_z), 3)}
    return out


def cmd_thresholds(args):
    out = compute_thresholds()
    jdump(out, DER / "thresholds_preview.json", indent=1)
    for c, v in out["cells"].items():
        print(c, {k: v.get(k) for k in ("null_starts", "n_null", "null_max_z", "null_max", "fitted_z", "threshold")},
              (v.get("gauss_fit") or {}).get("z_at_1_over_N"), (v.get("exp_fit") or {}).get("z_at_1_over_N"),
              {k: round(x, 3) for k, x in (v.get("gpd") or {}).items() if k in ("xi", "T_point", "T_up95")}, v.get("exp_tail_threshold"))
    return 0


# =========================================================================== planted controls
CTRL = DER / "controls"
KEY_ACC = 0.25               # a candidate is the planted key when at least 25% of its decode is the plaintext
ERR_OFF_BY_ONE = 0.01        # M8.3: 1% of numbers off by one
MU_ROUND = 2.0               # M8.3: round-number words twice as likely
GAMMA_RANK = 0.17            # M8.3: homophone rank weight exp(-0.17 r) (the "m83" encoder only)
ALPHA_PLANT_Q = 0.24         # alphabet-walk plant: share of forced steps, so that about a third of adjacent pairs step
                             # by 0 or +1, as B1 part 1 does under the Declaration (0.33; prose 0.12)
N_REP = 2                    # natural trials per pair, target and encoder
N_SYNTH = 40                 # synthetic trials per stratum and target
CTRL_SHAPES = ("B3", "B1", "B1_part2")
_PLAIN = None


def ctrl_shape(name):
    return GS.TARGETS["quad"][name] if name in GS.TARGETS["quad"] else GS.TARGETS["alpha"][name]


def plain_letters(n, rng):
    """n letters of English prose from the project's clean corpus (a random passage)."""
    global _PLAIN
    from beale.ngram import strip_gutenberg, to_idx
    if _PLAIN is None:
        fs = [f for f in sorted((ROOT / "data/corpus/gutenberg").glob("pg*.txt")) if f.name != "pg1.txt"]
        _PLAIN = [to_idx(strip_gutenberg(f.read_text(errors="ignore"))) for f in fs[:12]]
    a = _PLAIN[int(rng.integers(len(_PLAIN)))]
    s = int(rng.integers(0, len(a) - n - 1))
    return a[s:s + n]


def walk_letters(n, rng):
    """A fabricated sequence: about a third of adjacent pairs repeat the letter or step to the next."""
    init = np.array([0.115, 0.045, 0.04, 0.03, 0.025, 0.04, 0.02, 0.07, 0.07, 0.006, 0.006, 0.027, 0.04, 0.023, 0.07, 0.035,
                     0.002, 0.02, 0.07, 0.165, 0.012, 0.007, 0.06, 0.0005, 0.016, 0.0005])
    init /= init.sum()
    out = np.empty(n, np.int64)
    out[0] = rng.choice(26, p=init)
    for i in range(1, n):
        if rng.random() < ALPHA_PLANT_Q:
            out[i] = (out[i - 1] + (1 if rng.random() < 0.55 else 0)) % 26
        else:
            out[i] = rng.choice(26, p=init)
    return out


def plant(key, shape, plain, rng, encoder="shaped"):
    """Encode `plain` on the key's word initials (key[0] = word 1).
    shaped: for each letter one of the key words starting with it, weighted like the target's own
            number distribution (bins of 25, drift_refine.number_weights), round numbers x2;
    m83:    M8.3's B2-like choice: rank weight exp(-0.17 r) over the letter's words in key order,
            round numbers x2 (this concentrates the numbers near the start of the key).
    Both: numbers up to the target's maximum; 1% of numbers off by one. A letter with no word in the
    span takes a random number."""
    nmax = int(shape.max())
    key = key[:nmax]
    nums = np.arange(1, len(key) + 1)
    wts = DR.number_weights(shape, nmax)
    w_all = wts[np.minimum((nums - 1) // 25, len(wts) - 1)] * np.where(nums % 10 == 0, MU_ROUND, 1.0)
    tab = {}
    for L in range(26):
        m = np.nonzero(key == L)[0]
        if len(m):
            w = w_all[m] if encoder == "shaped" else np.exp(-GAMMA_RANK * np.arange(len(m))) * np.where(nums[m] % 10 == 0, MU_ROUND, 1.0)
            tab[L] = (nums[m], w / w.sum())
    out = np.empty(len(plain), np.int64)
    for i, L in enumerate(plain):
        e = tab.get(int(L))
        out[i] = rng.integers(1, len(key) + 1) if e is None else rng.choice(e[0], p=e[1])
    m = rng.random(len(out)) < ERR_OFF_BY_ONE
    out[m] = np.clip(out[m] + rng.choice([-1, 1], int(m.sum())), 1, len(key))
    return out


def _acc(dec, plain):
    return float((np.asarray(dec) == plain).mean())


def detect_words(Wo, c, plain, refine=True):
    """The scan's word statistics for one planted cipher on one OCR stream: the book's best start
    (z, share of the decode equal to the plaintext) and the refinement of its top three starts."""
    if len(Wo) < int(c.max()) + 10:
        return None
    sc = slide_scores(Wo, c, P4)
    st = GS._stats(sc)
    b = st["start"] - 1
    r = {"z": st["z"], "acc": _acc(Wo[b + c - 1], plain), "n": int(len(Wo))}
    if refine and len(Wo) >= REFINE_MIN_WORDS:
        cp = DR.Cipher(c)
        starts = np.array([s - 1 for s, _ in st["top3"]], np.int64)
        o, profs = DR.refine_batch(Wo, cp, starts, pen=DR.DEFAULTS["pen"])
        top = []
        for k in range(len(starts)):
            sm = DR.summarise(Wo, cp, int(starts[k]), o[k], profs[k], DR.DEFAULTS["pen"], st["mean"], st["sd"])
            dec = np.frombuffer(sm["decode"].encode(), np.uint8).astype(np.int64) - 97
            top.append({"gain": round(sm["gain"], 3), "z_ref": round(sm["z_ref"], 3), "acc": _acc(dec, plain)})
        r["top"] = top
    if refine and len(Wo) >= OCR_MIN_WORDS:
        from beale import newspapers as NP
        cp, starts, profs, rows = _ocr_top(Wo, c, st)
        r["otop"] = [{"z_ref": rows[k]["z_ref"], "acc": _acc(NP.decode_profile(Wo, cp, int(starts[k]), profs[k]), plain)}
                     for k in range(len(starts))]
    return r


def rz_scan(W, c, stride=60):
    """M8.8's strided scan of one text (newspapers.issue_scan): in every window of `stride` starts the
    best exact-count start is refined by the OCR matcher; rz is its z_ref standardized by the median
    and MAD of the text's own candidates. -> (cipher, result arrays)."""
    from beale import newspapers as NP
    cp = NP.OCRCipher(c)
    return cp, NP.issue_scan(np.ascontiguousarray(W, np.int64), cp, stride=stride)


def rz_detect(W, c, plain, stride=60):
    """The strided scan for one planted cipher: the best rz among the candidates whose decode is the
    planted message."""
    from beale import newspapers as NP
    if len(W) < max(RZ_MIN_WORDS, int(c.max()) + 500):
        return None
    cp, r = rz_scan(W, c, stride)
    acc = np.array([_acc(NP.decode_profile(W, cp, int(s_), pr), plain) for s_, pr in zip(r["starts"], r["profs"])])
    k = acc >= KEY_ACC
    return {"rz_key": float(r["rz"][k].max()) if k.any() else None, "rz_max": float(r["rz"].max()),
            "acc": float(acc[k].max()) if k.any() else float(acc.max()), "n": int(len(acc))}


def natural_trials(pair, clean, ocr, rng):
    """All trials of one pair. Key numbered on the clean copy, searched in the OCR copy."""
    Wc = {"h1": np.ascontiguousarray(word_initials(clean), np.int64),
          "hs": np.ascontiguousarray(word_initials(clean, True), np.int64)}
    Wo = {"h1": np.ascontiguousarray(word_initials(ocr), np.int64),
          "hs": np.ascontiguousarray(word_initials(ocr, True), np.int64)}
    rows = []
    for shape_name in CTRL_SHAPES:
        shape = ctrl_shape(shape_name)
        nmax = int(shape.max())
        for enc in ("shaped", "m83"):
            for rep in range(N_REP):
                conv = "hs" if rep % 2 else "h1"
                b0, b1 = pair[conv]["body_a"]
                if b1 - b0 < nmax + 100:
                    continue
                s0 = int(rng.integers(b0, b1 - nmax - 1))
                plain = plain_letters(len(shape), rng)
                c = plant(Wc[conv][s0:s0 + nmax], shape, plain, rng, enc)
                row = {"key": pair["key"], "stratum": pair["stratum"], "kind": "word", "shape": shape_name, "enc": enc,
                       "conv_key": conv, "rep": rep, "s0": s0}
                if shape_name == "B1":      # the scan scores B1 whole and its numbers <= 1312, hyphenated = one word only
                    row["h1"] = detect_words(Wo["h1"], c, plain, refine=False)
                    k = c <= 1312
                    row["h1_in_key"] = detect_words(Wo["h1"], c[k], plain[k], refine=False)
                else:
                    for cv in ("h1", "hs"):
                        row[cv] = detect_words(Wo[cv], c, plain)
                    if enc == "shaped":     # ceiling: the same plant searched in the clean copy it was numbered on
                        row["same"] = detect_words(Wc[conv], c, plain)
                        if shape_name == "B3" and pair["stratum"].split("|")[1] == RZ_TIER:
                            row["rz"] = rz_detect(Wo["hs"], c, plain)     # the strided pass, where it will be run
                rows.append(row)
    # letter-count key (the letter scan), one trial per target
    Lc, Lo = LS.letter_stream(clean), LS.letter_stream(ocr)
    for shape_name in ("B3", "B1_part2"):
        shape = LS.TARGETS_L[shape_name]
        nmax = int(shape.max())
        if len(Lc) < nmax + 1000 or len(Lo) < nmax + 1000:
            continue
        s0 = int(rng.integers(int(0.1 * len(Lc)), int(0.9 * len(Lc)) - nmax))
        plain = plain_letters(len(shape), rng)
        c, _ = LS.encode_letters(Lc[s0:s0 + nmax], plain, shape, rng)
        m = rng.random(len(c)) < ERR_OFF_BY_ONE
        c[m] = np.clip(c[m] + rng.choice([-1, 1], int(m.sum())), 1, nmax)
        sc = slide_scores(Lo, c, P4)
        st = GS._stats(sc)
        rows.append({"key": pair["key"], "stratum": pair["stratum"], "kind": "letters", "shape": shape_name,
                     "z": st["z"], "acc": _acc(Lo[st["start"] - 1 + c - 1], plain)})
    # alphabet-walk plant (the construction-source statistic)
    for shape_name in ("B3", "B1_part1"):
        shape = ctrl_shape(shape_name)
        nmax = int(shape.max())
        b0, b1 = pair["h1"]["body_a"]
        if b1 - b0 < nmax + 100:
            continue
        s0 = int(rng.integers(b0, b1 - nmax - 1))
        plain = walk_letters(len(shape), rng)
        c = plant(Wc["h1"][s0:s0 + nmax], shape, plain, rng, "shaped")
        r = GS._alpha(Wo["h1"], c) if len(Wo["h1"]) >= nmax + 10 else None
        row = {"key": pair["key"], "stratum": pair["stratum"], "kind": "alpha", "shape": shape_name}
        if r is not None:
            row.update(z=round(r["z"], 4), acc=_acc(Wo["h1"][r["start"] - 1 + c - 1], plain))
        rows.append(row)
    return rows


def cmd_controls_natural(args):
    """Natural controls on every accepted pair. Resumable (controls/natural_<part>.jsonl)."""
    CTRL.mkdir(parents=True, exist_ok=True)
    tag = (args.part or "0/1").replace("/", "of")
    f = CTRL / f"natural_{tag}.jsonl"
    done = {r["key"] for g in CTRL.glob("natural_*.jsonl") for r in jsonl(g)}
    pairs = part_of(sorted(accepted_pairs(), key=lambda r: r["key"]), args.part)
    todo = [p for p in pairs if p["key"] not in done]
    log(f"controls-natural part {args.part or 'all'}: {len(todo)} pairs to do")
    for p in todo:
        if stop_requested():
            log("controls-natural: STOP")
            return 3
        t0 = time.time()
        rng = np.random.default_rng([SEED + 20, int.from_bytes(p["key"].encode()[-8:], "little") % (2 ** 32)])
        try:
            clean, ocr = load_pair_texts(p["key"])
        except OSError:
            continue
        rows = natural_trials(p, clean, ocr, rng)
        with open(f, "a") as fh:
            for r in rows:
                fh.write(json.dumps(r, default=float) + "\n")
        log(f"controls-natural {p['key']} {p['stratum']}: {len(rows)} trials, {time.time() - t0:.0f} s")
    return 0


def cmd_controls_rz300(args):
    """Second natural control set for the pairs of 1823-1885: two fresh B3-shaped plants per pair
    (target-shaped encoder), each through every route on the OCR copy: the word statistics with both
    top-three refinements under both conventions, and the stride-300 strided pass. These trials
    replace the first set's B3 target-shaped trials for those pairs, so that all routes are scored on
    the same plants. Resumable (controls/natural2_<part>.jsonl)."""
    CTRL.mkdir(parents=True, exist_ok=True)
    cfg = RZ[RZ300_CELL]
    tag = (args.part or "0/1").replace("/", "of")
    f = CTRL / f"natural2_{tag}.jsonl"
    done = {r["key"] for g in CTRL.glob("natural2_*.jsonl") for r in jsonl(g)}
    pairs = part_of(sorted((p_ for p_ in accepted_pairs() if p_["stratum"].split("|")[1] == cfg["tier"]), key=lambda r: r["key"]), args.part)
    todo = [p_ for p_ in pairs if p_["key"] not in done]
    log(f"controls-rz300 part {args.part or 'all'}: {len(todo)} pairs to do")
    shape = ctrl_shape("B3")
    nmax = int(shape.max())
    for p_ in todo:
        if stop_requested():
            log("controls-rz300: STOP")
            return 3
        t0 = time.time()
        rng = np.random.default_rng([SEED + 40, int.from_bytes(p_["key"].encode()[-8:], "little") % (2 ** 32)])
        try:
            clean, ocr = load_pair_texts(p_["key"])
        except OSError:
            continue
        Wc = {"h1": np.ascontiguousarray(word_initials(clean), np.int64), "hs": np.ascontiguousarray(word_initials(clean, True), np.int64)}
        Wo = {"h1": np.ascontiguousarray(word_initials(ocr), np.int64), "hs": np.ascontiguousarray(word_initials(ocr, True), np.int64)}
        rows = []
        for rep_ in range(N_REP):
            conv = "hs" if rep_ % 2 else "h1"
            b0, b1 = p_[conv]["body_a"]
            if b1 - b0 < nmax + 100:
                continue
            s0 = int(rng.integers(b0, b1 - nmax - 1))
            plain = plain_letters(len(shape), rng)
            c = plant(Wc[conv][s0:s0 + nmax], shape, plain, rng, "shaped")
            row = {"key": p_["key"], "stratum": p_["stratum"], "kind": "word", "shape": "B3", "enc": "shaped", "conv_key": conv,
                   "rep": rep_, "s0": s0, "set": 2}
            for cv in ("h1", "hs"):
                row[cv] = detect_words(Wo[cv], c, plain)
            row["same"] = detect_words(Wc[conv], c, plain)
            row[cfg["field"]] = rz_detect(Wo["hs"], c, plain, cfg["stride"])
            rows.append(row)
        with open(f, "a") as fh:
            for r in rows:
                fh.write(json.dumps(r, default=float) + "\n")
        log(f"controls-rz300 {p_['key']} {p_['stratum']}: {len(rows)} trials, {time.time() - t0:.0f} s")
    return 0


def _noise_mix(rt):
    """Measured rates -> the noise model's event mix and total rate (newspapers_scan._mix)."""
    from beale import newspapers as NP
    tot = rt["split"] + rt["merge"] + rt["drop"] + rt["insert"] + rt["run_words"]
    if tot <= 0:
        return NP.EVENT_MIX, 0.0
    return ({"split": rt["split"] / tot, "merge": rt["merge"] / tot, "drop": (rt["drop"] + rt["run_words"] / 2) / tot,
             "insert": (rt["insert"] + rt["run_words"] / 2) / tot}, tot)


def cmd_controls_synthetic(args):
    """Synthetic controls per stratum: a key in a clean book (the clean copy of a random accepted
    pair), the whole book re-noised at the stratum's measured per-word rates, event mix and
    wrong-initial rate (newspapers.ocr_noise), then scanned. Resumable per stratum and target."""
    from beale import newspapers as NP
    CTRL.mkdir(parents=True, exist_ok=True)
    rates = jload(DER / "ocr_rates.json")["strata"]
    pairs = sorted(accepted_pairs(), key=lambda r: r["key"])
    strata = part_of(sorted(s for s in rates if not s.endswith("|all") and rates[s].get("rates")), args.part)
    tag = (args.part or "0/1").replace("/", "of")
    f = CTRL / f"synthetic_{tag}.jsonl"
    done = Counter((r["stratum"], r["shape"]) for g in CTRL.glob("synthetic_*.jsonl") for r in jsonl(g))
    cache = {}
    for s in strata:
        mix, r_tot = _noise_mix(rates[s]["rates"])
        g = rates[s]["rates"]["g"]
        for shape_name in CTRL_SHAPES:
            if done.get((s, shape_name), 0) >= N_SYNTH:
                continue
            if stop_requested():
                log("controls-synthetic: STOP")
                return 3
            t0 = time.time()
            shape = ctrl_shape(shape_name)
            nmax = int(shape.max())
            rng = np.random.default_rng([SEED + 30, sum(ord(ch) * (i + 1) for i, ch in enumerate(s + shape_name))])
            n_ok = 0
            while n_ok < N_SYNTH - done.get((s, shape_name), 0):
                p = pairs[int(rng.integers(len(pairs)))]
                hs = bool(rng.integers(2))
                ck = (p["key"], hs)
                if ck not in cache:
                    if len(cache) > 40:
                        cache.clear()
                    cache[ck] = NP.token_arrays(load_pair_texts(p["key"])[0], hs)
                A = cache[ck]
                if len(A[0]) < nmax + 2000:
                    continue
                s0 = int(rng.integers(0, len(A[0]) - nmax - 1))
                plain = plain_letters(len(shape), rng)
                c = plant(A[0][s0:s0 + nmax], shape, plain, rng, "shaped")
                Wn, _ = NP.ocr_noise(A, r_tot, garble=g, seed=int(rng.integers(2 ** 31)), mix=mix)
                Wn = np.ascontiguousarray(Wn, np.int64)
                row = {"stratum": s, "kind": "synthetic", "shape": shape_name, "r_total": r_tot, "g": g, "hs": hs}
                if shape_name == "B1":
                    row["h1"] = detect_words(Wn, c, plain, refine=False)
                    k = c <= 1312
                    row["h1_in_key"] = detect_words(Wn, c[k], plain[k], refine=False)
                else:
                    row["hs" if hs else "h1"] = detect_words(Wn, c, plain)
                append_jsonl(f, row)
                n_ok += 1
            log(f"controls-synthetic {s} {shape_name}: r {r_tot:.4f} g {g:.4f}, {n_ok} trials, {time.time() - t0:.0f} s")
    return 0


def found(row, thr):
    """Is a control trial found at the thresholds `thr` ({cell: threshold})? Word keys: the book's
    best start reaches the cell's z threshold, or one of its top three starts reaches the gain
    threshold; in both cases the decode there must be the planted message (>= 25% of letters)."""
    kind = row["kind"]
    if kind == "letters":
        T = thr.get(f"letters|h1|{row['shape']}")
        return bool(T is not None and row["z"] >= T and row["acc"] >= KEY_ACC)
    if kind == "alpha":
        T = thr.get(f"alpha|h1|{row['shape']}")
        return bool(T is not None and row.get("z") is not None and row["z"] >= T and row["acc"] >= KEY_ACC)
    shape = row["shape"]
    for cell, cfg in RZ.items():
        Tz, rr = thr.get(cell), row.get(cfg["field"])
        if Tz is not None and rr and rr["n"] >= cfg["min_windows"] and rr["rz_key"] is not None and rr["rz_key"] >= Tz:
            return True
    if shape == "B1":
        for fld, cell in (("h1", "quad|h1|B1"), ("h1_in_key", "quad|h1|B1_in_key")):
            r, T = row.get(fld), thr.get(cell)
            if r and T is not None and r["z"] >= T and r["acc"] >= KEY_ACC:
                return True
        return False
    for cv in ("h1", "hs"):
        r = row.get(cv)
        if not r:
            continue
        T = thr.get(f"quad|{cv}|{shape}")
        if T is not None and r["z"] >= T and r["acc"] >= KEY_ACC:
            return True
        Tg = thr.get(f"gain|{cv}|{shape}")
        if Tg is not None and any(t["gain"] >= Tg and t["acc"] >= KEY_ACC for t in r.get("top", [])):
            return True
        To = thr.get(f"ocr|{cv}|{shape}")
        if To is not None and any(t["z_ref"] >= To and t["acc"] >= KEY_ACC for t in r.get("otop", [])):
            return True
    return False


def found_same(row, thr):
    """The same rule for the same-copy arm (the clean copy, the key's own hyphen convention)."""
    r, cv, shape = row.get("same"), row["conv_key"], row["shape"]
    if not r:
        return False
    T, Tg, To = thr.get(f"quad|{cv}|{shape}"), thr.get(f"gain|{cv}|{shape}"), thr.get(f"ocr|{cv}|{shape}")
    if T is not None and r["z"] >= T and r["acc"] >= KEY_ACC:
        return True
    if To is not None and any(t["z_ref"] >= To and t["acc"] >= KEY_ACC for t in r.get("otop", [])):
        return True
    return bool(Tg is not None and any(t["gain"] >= Tg and t["acc"] >= KEY_ACC for t in r.get("top", [])))


def power_tables(thr):
    """Power per stratum, kind, target shape (and encoder for the natural word controls), with
    Wilson 95% intervals, at the thresholds given."""
    nat = [r for g in sorted(CTRL.glob("natural_*.jsonl")) for r in jsonl(g)]
    nat2 = [r for g in sorted(CTRL.glob("natural2_*.jsonl")) for r in jsonl(g)]
    if nat2:    # the 1823-1885 pairs' B3 trials were redone with the stride-300 pass on the same plants
        nat = [r for r in nat if not (r["kind"] == "word" and r["shape"] == "B3" and r["enc"] == "shaped"
                                      and r["stratum"].split("|")[1] == RZ[RZ300_CELL]["tier"])] + nat2
    syn = [r for g in sorted(CTRL.glob("synthetic_*.jsonl")) for r in jsonl(g)]
    out = {}

    def add(label, rows):
        groups = defaultdict(list)
        for r in rows:
            s = r["stratum"]
            groups[s].append(r)
            groups["|".join(s.split("|")[:2]) + "|all"].append(r)
            groups["all"].append(r)
        for s, rr in groups.items():
            k = sum(found(r, thr) for r in rr)
            out.setdefault(s, {})[label] = {"k": int(k), "n": len(rr), "power": k / len(rr), "ci95": wilson(k, len(rr))}

    for shape in CTRL_SHAPES:
        for enc in ("shaped", "m83"):
            add(f"natural|word|{shape}|{enc}", [r for r in nat if r["kind"] == "word" and r["shape"] == shape and r["enc"] == enc])
        add(f"synthetic|word|{shape}|shaped", [r for r in syn if r["shape"] == shape])
    # what each route adds, for the target-shaped natural controls: the brief's own statistics (z and the
    # drift_refine gain); those plus the OCR matcher on the top three starts; all routes (with the strided pass)
    thr_std = {c: (t if c.split("|")[0] in ("quad", "gain") else None) for c, t in thr.items()}
    thr_top3 = {c: (None if c in RZ else t) for c, t in thr.items()}
    saved = thr
    for lab, th in (("standard", thr_std), ("top3", thr_top3)):
        thr = th
        for shape in ("B3", "B1_part2"):
            add(f"natural|word|{shape}|shaped|{lab}", [r for r in nat if r["kind"] == "word" and r["shape"] == shape and r["enc"] == "shaped"])
    thr = saved
    for shape in ("B3", "B1_part2"):        # same-copy ceiling
        rr = [r for r in nat if r["kind"] == "word" and r["shape"] == shape and r.get("same")]
        groups = defaultdict(list)
        for r in rr:
            groups[r["stratum"]].append(r)
            groups["|".join(r["stratum"].split("|")[:2]) + "|all"].append(r)
            groups["all"].append(r)
        for s_, g in groups.items():
            k = sum(found_same(r, thr) for r in g)
            out.setdefault(s_, {})[f"natural|same|{shape}"] = {"k": int(k), "n": len(g), "power": k / len(g), "ci95": wilson(k, len(g))}
    for shape in ("B3", "B1_part2"):
        add(f"natural|letters|{shape}", [r for r in nat if r["kind"] == "letters" and r["shape"] == shape])
    for shape in ("B3", "B1_part1"):
        add(f"natural|alpha|{shape}", [r for r in nat if r["kind"] == "alpha" and r["shape"] == shape])
    return dict(sorted(out.items()))


# =========================================================================== freeze
CLOSED_MAX_R = 0.0125        # M8.8's rule: a stratum closes only with measured per-word error <= 1.25%
BAND_RULE = ("Per cipher and stratum, if no candidate reaches a frozen threshold: closed when the control power is at least 0.80 "
             "and the stratum's measured per-word error r_total is at most 1.25% (M8.8's rule); evidence against when the power "
             "is 0.50-0.80, or at least 0.80 with r_total above 1.25%; too weak to decide when the power is below 0.50 or the "
             "stratum has no measured pairs. The power used is the lower of the natural control (target-shaped encoder) and the "
             "synthetic control for that stratum and target; for B3, where a strided OCR-matcher pass is also run and only the "
             "natural control exercises it, the natural control alone. A stratum with fewer than 30 pairs is marked thin and "
             "cannot close.")


def band(power, r_total, n_pairs):
    if power is None or r_total is None or not n_pairs:
        return "too weak to decide (unmeasured)"
    if power >= 0.80 and r_total <= CLOSED_MAX_R and n_pairs >= 30:
        return "closed"
    if power >= 0.50:
        return "evidence against"
    return "too weak to decide"


def band_table(power, rates):
    out = {}
    for s in sorted(k for k in rates if not k.endswith("|all")):
        rt = (rates[s].get("rates") or {}).get("r_total")
        row = {"n_pairs": rates[s]["n_pairs"], "r_total": rt}
        for shape in CTRL_SHAPES:
            a = power.get(s, {}).get(f"natural|word|{shape}|shaped")
            b = power.get(s, {}).get(f"synthetic|word|{shape}|shaped")
            ps = [x["power"] for x in (a, b) if x]
            if shape == "B3" and a:
                ps = [a["power"]]
            pw = min(ps) if ps else None
            row[shape] = {"natural": a, "synthetic": b, "power_used": pw, "band_if_null": band(pw, rt, rates[s]["n_pairs"])}
        out[s] = row
    return out


def _sha(path):
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def cmd_freeze(args):
    """Thresholds, family, strata, OCR rates, control power and the banding rule into frozen.json.
    Refuses to overwrite an existing freeze, and to freeze before every null and control unit is done."""
    if FROZEN.exists():
        print(f"{FROZEN} exists: the design is frozen; a change is a dated deviation in the report", file=sys.stderr)
        return 2
    inv_done = {c: len(list(INV.glob(f"{c}_*.done"))) for c in ("loc", "bl")}
    n_units = len({":".join(k.split(":")[:2]) for k in null_sample()["keys"]})
    n_null = len([f for f in NULL.glob("*.done") if not f.name.startswith(("ocr_", "rz_", "rz300_"))])
    n_ocr = len(list(NULL.glob("ocr_*.done")))
    n_nat = len({r["key"] for g in CTRL.glob("natural_*.jsonl") for r in jsonl(g)})
    n_rz_units = sum(len({":".join(k.split(":")[:2]) for k in rz_null_sample(c)["keys"]}) for c in RZ)
    n_rz = sum(len(list(NULL.glob(f"{cfg['tag']}_*.done"))) for cfg in RZ.values())
    n_t2 = sum(1 for p_ in accepted_pairs() if p_["stratum"].split("|")[1] == RZ[RZ300_CELL]["tier"])
    n_nat2 = len({r["key"] for g in CTRL.glob("natural2_*.jsonl") for r in jsonl(g)})
    if inv_done != N_SHARDS or n_null < n_units or n_ocr < n_units or n_rz < n_rz_units or n_nat < len(accepted_pairs()) or n_nat2 < n_t2:
        print(f"not ready: inventory {inv_done}, null {n_null}/{n_units}, null-ocr {n_ocr}/{n_units}, null-rz {n_rz}/{n_rz_units}, "
              f"natural controls {n_nat}/{len(accepted_pairs())} pairs, second set {n_nat2}/{n_t2}", file=sys.stderr)
        return 2
    thr = compute_thresholds()
    missing = [c for c, v in thr["cells"].items() if v.get("threshold") is None]
    if missing:
        print("cells without a threshold:", missing, file=sys.stderr)
        return 2
    T = {c: v["threshold"] for c, v in thr["cells"].items()}
    rates = stratum_rates()
    power = power_tables(T)
    out = {"frozen_at": now(), "workstream": "M8.33", "ledger": ["H248", "H249"],
           "code_sha256": _sha(__file__), "inventory_shards": inv_done, "shards_expected": N_SHARDS,
           "tiers": {"t1": f"dated <= {TIER_1_MAX}", "t2": f"{TIER_1_MAX + 1}-{TIER_2_MAX}"},
           "family": thr["family"], "alpha_fw": ALPHA_FW, "n_cells": len(ALL_CELLS), "alpha_cell": ALPHA_CELL,
           "thresholds": T, "threshold_detail": thr["cells"],
           "null": {"books": thr["null_books"], "words": thr["null_words"], "sample": {k: v for k, v in null_sample().items() if k != "keys"}},
           "strata_cuts": jload(CUTS_F), "ocr_rates": rates, "power": power, "bands_if_null": band_table(power, rates),
           "band_rule": BAND_RULE,
           "scan_rule": ("A book is a candidate when any cell's z reaches that cell's threshold; or, for B3 or B1 part 2 under "
                         "either hyphen convention, when one of its top three starts reaches the OCR-matcher threshold (z_ref) "
                         "or, in texts of 20,000+ words, the slip-refinement gain threshold. "
                         "Candidates go through the acceptance rule; none is a find before A1-A7."),
           "control_design": {"key_acc": KEY_ACC, "off_by_one": ERR_OFF_BY_ONE, "round_number_factor": MU_ROUND,
                              "n_rep_natural": N_REP, "n_synthetic": N_SYNTH, "alpha_plant_forced_step_share": ALPHA_PLANT_Q,
                              "ocr_null_shuffles_per_book_and_cell": N_OCR_SHUFFLES, "ocr_min_words": OCR_MIN_WORDS,
                              "rz_min_words": RZ_MIN_WORDS, "rz_cells": RZ, "refine_top": REFINE_TOP,
                              "refine_min_words_gain": REFINE_MIN_WORDS}}
    jdump(out, FROZEN, indent=1)
    log(f"FROZEN at {out['frozen_at']}: thresholds {T}")
    return 0


# =========================================================================== the real scan
SCAN = DER / "scan"
_KEEP = ("z", "start", "mean", "sd", "n_starts", "top3", "best_rate", "best_excess", "excluded_starts")


def require_freeze():
    """The real ciphers are scored only after frozen.json is committed and unchanged since."""
    import subprocess
    fz = jload(FROZEN)
    if fz is None:
        raise SystemExit("no frozen.json: run the null, the controls and `freeze` first")
    rel = str(FROZEN.relative_to(ROOT))
    h = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%H %cI", "--", rel], capture_output=True, text=True).stdout.strip()
    if not h:
        raise SystemExit("frozen.json is not committed: commit the freeze before the real pass")
    if subprocess.run(["git", "-C", str(ROOT), "diff", "--quiet", "HEAD", "--", rel]).returncode != 0:
        raise SystemExit("frozen.json differs from the committed freeze")
    return fz, h


def _slim(d):
    return {t: ({k: v[k] for k in _KEEP if k in v} if v else None) for t, v in (d or {}).items()}


def _letters(a):
    return "".join(chr(97 + int(x)) for x in a)


def scan_real(meta, text, thr):
    """One book against the real ciphers: gutenberg_scan.score_body, letter_scan.score_letters and
    the refinement of the top three starts. -> (record, candidate rows)."""
    t0 = time.time()
    rec = {"key": book_key(meta), "id": meta["id"], "title": meta["title"][:140], "year": meta["year"]}
    fields, _ = GS.score_body(rec["key"], meta["title"], text)
    rec["n_words"] = fields["n_words"]
    if fields.get("status") == "too_short":
        rec["status"] = "too_short"
        return rec, []
    rec["status"] = "ok"
    for k in ("quad", "alpha", "quad_hs", "alpha_hs"):
        if k in fields:
            rec[k] = _slim(fields[k])
    if "n_words_hs" in fields:
        rec["n_words_hs"] = fields["n_words_hs"]
    W = {"h1": np.ascontiguousarray(word_initials(text), np.int64)}
    if "quad_hs" in fields:
        W["hs"] = np.ascontiguousarray(word_initials(text, split_hyphens=True), np.int64)
    Tq = {"h1": GS.TARGETS, "hs": GS.TARGETS_HS}
    rec["dec"], rec["refine"], rec["ocr"] = {}, {}, {}
    from beale import newspapers as NP
    for cv, Wc in W.items():
        q = fields["quad" if cv == "h1" else "quad_hs"]
        for t, st in q.items():
            if st:
                rec["dec"][f"quad|{cv}|{t}"] = _letters(Wc[st["start"] - 1 + Tq[cv]["quad"][t] - 1][:60])
        for t in REFINE_TARGETS:
            if q.get(t) and len(Wc) >= OCR_MIN_WORDS:
                cp, starts, profs, rows = _ocr_top(Wc, Tq[cv]["quad"][t], q[t])
                for k, r_ in enumerate(rows):
                    d_ = NP.decode_profile(Wc, cp, int(starts[k]), profs[k])
                    r_["decode"] = "".join(chr(97 + int(x)) if x >= 0 else "?" for x in d_)[:120]
                rec["ocr"][f"{cv}|{t}"] = rows
                if len(Wc) >= REFINE_MIN_WORDS:
                    rec["refine"][f"{cv}|{t}"] = _refine_top(Wc, Tq[cv]["quad"][t], q[t])
    L = LS.letter_stream(text)
    rec["n_letters"] = int(len(L))
    if len(L) >= LS.MIN_LETTERS:
        ls = LS.score_letters(L)["quad"]
        rec["letters"] = _slim(ls)
        for t, st in ls.items():
            if st:
                rec["dec"][f"letters|h1|{t}"] = _letters(L[st["start"] - 1 + LS.TARGETS_L[t] - 1][:60])
    # candidates: any cell at or above its frozen threshold
    cands = []
    for cell, T in thr.items():
        stat, cv, t = cell.split("|")
        if stat == "gain":
            for r in rec["refine"].get(f"{cv}|{t}", []):
                if r["gain"] >= T:
                    cands.append({"cell": cell, "threshold": T, "value": r["gain"], **r})
            continue
        if stat == "ocr":
            for r in rec["ocr"].get(f"{cv}|{t}", []):
                if r["z_ref"] >= T:
                    cands.append({"cell": cell, "threshold": T, "value": r["z_ref"], **r})
            continue
        if cell in RZ:          # the strided passes have their own command (scan-rz)
            continue
        fld = {"quad": "quad", "alpha": "alpha", "letters": "letters"}[stat] + ("_hs" if cv == "hs" else "")
        st = (rec.get(fld) or {}).get(t)
        if st and st["z"] >= T:
            c = (LS.TARGETS_L[t] if stat == "letters" else Tq[cv][stat][t])
            S_ = L if stat == "letters" else W[cv]
            dec = S_[st["start"] - 1 + c - 1]
            row = {"cell": cell, "threshold": T, "value": st["z"], "start": st["start"], "decode": _letters(dec)}
            if stat != "letters":
                toks = tokenize(text, split_hyphens=(cv == "hs"))
                span = toks[st["start"] - 1: st["start"] - 1 + int(c.max())]
                row.update(GS.triage(dec, span), key_words=" ".join(span[:25]))
            else:
                row.update(GS.triage(dec, None))
            cands.append(row)
    for c in cands:
        c.update(key=rec["key"], id=rec["id"], title=rec["title"], year=rec["year"])
    rec["n_candidates"] = len(cands)
    rec["secs"] = round(time.time() - t0, 2)
    return rec, cands


def cmd_scan(args):
    """The real pass for one tier (t1 first). One unit = one bulk shard; resumable; honors STOP."""
    fz, commit = require_freeze()
    thr = fz["thresholds"]
    cuts = fz["strata_cuts"]["cuts"]
    tier = args.tier
    out = SCAN / tier
    out.mkdir(parents=True, exist_ok=True)
    inv = [r for r in load_inventory() if eligible(r) and r["tier"] == tier and (not args.coll or r["coll"] == args.coll)]
    by_shard = defaultdict(dict)
    for r in inv:
        by_shard[(r["coll"], r["shard"])][r["row"]] = stratum_of(r, cuts)
    todo = [k for k in part_of(sorted(by_shard), args.part) if not (out / f"{k[0]}_{k[1]}.done").exists()]
    log(f"scan {tier} {args.coll or 'both collections'} part {args.part or 'all'} (freeze commit {commit[:10]}): {len(todo)} shards to do")
    for coll, stem in todo:
        if stop_requested():
            log("scan: STOP")
            return 3
        p = RAW[coll] / f"{stem}.parquet"
        if not Path(str(p) + ".ok").exists():
            continue
        t0, rows, cands = time.time(), [], []
        want = by_shard[(coll, stem)]
        for meta, get in iter_wanted(coll, p, want):
            try:
                text, _ = clean_text(coll, get())
                rec, cs = scan_real(meta, text, thr)
            except Exception as ex:  # noqa: BLE001  keep going; the record says why
                rec, cs = {"key": book_key(meta), "id": meta["id"], "status": "error", "error": repr(ex)[:300]}, []
            rec["tier"], rec["stratum"] = tier, want[meta["row"]]
            for c in cs:
                c["tier"], c["stratum"] = tier, rec["stratum"]
            rows.append(rec)
            cands += cs
        tmp = out / f"{coll}_{stem}.jsonl.tmp"
        with open(tmp, "w") as fh:
            for r in rows:
                fh.write(json.dumps(r, default=float) + "\n")
        os.replace(tmp, out / f"{coll}_{stem}.jsonl")
        with open(out / f"cands_{coll}_{stem}.jsonl", "w") as fh:
            for c in cands:
                fh.write(json.dumps(c, default=float) + "\n")
        (out / f"{coll}_{stem}.done").write_text(now())
        log(f"scan {tier} {coll} {stem}: {len(rows)} books, {sum(r.get('n_words', 0) for r in rows):,} words, "
            f"{len(cands)} candidates, {time.time() - t0:.0f} s")
    return 0


def cmd_scan_rz(args):
    """The strided OCR-matcher pass on the real B3 (hyphenated = 2 words) over the tier to 1822,
    books of 10,000 words or more: per book the three best candidates and every candidate with
    rz >= 4, with decodes (as newspapers_scan). One unit = one bulk shard; resumable; honors STOP."""
    from beale import newspapers as NP
    fz, commit = require_freeze()
    cell = args.cell or RZ_CELL
    cfg = RZ[cell]
    T = fz["thresholds"][cell]
    cuts = fz["strata_cuts"]["cuts"]
    out = SCAN / f"{cfg['tag']}_{cfg['tier']}"
    out.mkdir(parents=True, exist_ok=True)
    by_shard = defaultdict(dict)
    for r in rz_family(cell):
        if not args.coll or r["coll"] == args.coll:
            by_shard[(r["coll"], r["shard"])][r["row"]] = stratum_of(r, cuts)
    todo = [k for k in part_of(sorted(by_shard), args.part) if not (out / f"{k[0]}_{k[1]}.done").exists()]
    log(f"scan-rz {cell} part {args.part or 'all'} (freeze commit {commit[:10]}, threshold {T}): {len(todo)} shards to do")
    c = GS.TARGETS_HS["quad"]["B3"]
    for coll, stem in todo:
        if stop_requested():
            log("scan-rz: STOP")
            return 3
        t0, rows = time.time(), []
        want = by_shard[(coll, stem)]
        for meta, get in iter_wanted(coll, RAW[coll] / f"{stem}.parquet", want):
            rec = {"key": book_key(meta), "id": meta["id"], "title": meta["title"][:140], "year": meta["year"],
                   "stratum": want[meta["row"]]}
            try:
                text, _ = clean_text(coll, get())
                W = np.ascontiguousarray(word_initials(text, split_hyphens=True), np.int64)
                rec["n_words_hs"] = int(len(W))
                if len(W) < max(cfg["min_words"], int(c.max()) + 500):
                    rec["status"] = "too_short"
                else:
                    cp, r = rz_scan(W, c, cfg["stride"])
                    order = np.argsort(r["rz"])[::-1]
                    keep = [int(j) for j in order[:3]] + [int(j) for j in order[3:] if r["rz"][j] >= 4.0]
                    top = []
                    for j in keep:
                        dec = NP.decode_profile(W, cp, int(r["starts"][j]), r["profs"][j])
                        top.append({"rz": round(float(r["rz"][j]), 3), "z_ref": round(float(r["z_ref"][j]), 3),
                                    "z_const": round(float(r["z_const"][j]), 3), "start": int(r["implied"][j]) + 1,
                                    "window_start": int(r["starts"][j]) + 1, "slips": float(r["out"][j, 1]),
                                    "decode": "".join(chr(97 + int(x)) if x >= 0 else "?" for x in dec)[:160]})
                    rec.update(status="ok", n_cand=int(len(r["rz"])), rz_max=top[0]["rz"], hit=bool(top[0]["rz"] >= T), top=top[:12])
            except Exception as ex:  # noqa: BLE001
                rec.update(status="error", error=repr(ex)[:300])
            rows.append(rec)
        tmp = out / f"{coll}_{stem}.jsonl.tmp"
        with open(tmp, "w") as fh:
            for r_ in rows:
                fh.write(json.dumps(r_, default=float) + "\n")
        os.replace(tmp, out / f"{coll}_{stem}.jsonl")
        (out / f"{coll}_{stem}.done").write_text(now())
        log(f"scan-rz {cell} {coll} {stem}: {len(rows)} books, {sum(x.get('n_cand', 0) for x in rows):,} windows, "
            f"{sum(1 for x in rows if x.get('hit'))} at or above the threshold, {time.time() - t0:.0f} s")
    return 0


def rz_summary(fz, cell=RZ_CELL):
    cfg = RZ[cell]
    d = SCAN / f"{cfg['tag']}_{cfg['tier']}"
    if not d.exists():
        return None
    recs = [r for f in sorted(d.glob("*.jsonl")) if (d / (f.stem + ".done")).exists() for r in jsonl(f)]
    ok = [r for r in recs if r.get("status") == "ok"]
    st = defaultdict(lambda: {"books": 0, "words": 0, "windows": 0})
    for r in ok:
        x = st[r["stratum"]]
        x["books"] += 1
        x["words"] += r["n_words_hs"]
        x["windows"] += r["n_cand"]
    best = sorted(ok, key=lambda r: -r["rz_max"])[:8]
    fam = rz_family(cell)
    return {"cell": cell, "stride": cfg["stride"], "tier": cfg["tier"],
            "threshold": fz["thresholds"][cell], "units_done": len(list(d.glob("*.done"))),
            "units_total": len({(r["coll"], r["shard"]) for r in fam}), "family_books": len(fam),
            "books_scanned": len(ok), "words_scanned": int(sum(r["n_words_hs"] for r in ok)),
            "windows": int(sum(r["n_cand"] for r in ok)), "errors": sum(1 for r in recs if r.get("status") == "error"),
            "by_stratum": dict(sorted(st.items())),
            "best": [{"rz": r["rz_max"], "z_ref": r["top"][0]["z_ref"], "key": r["key"], "id": r["id"], "title": r["title"][:80],
                      "year": r["year"], "stratum": r["stratum"], "start": r["top"][0]["start"], "decode": r["top"][0]["decode"][:60]}
                     for r in best],
            "candidates": [dict(cell=cell, threshold=fz["thresholds"][cell], value=r["rz_max"], key=r["key"], id=r["id"],
                                title=r["title"], year=r["year"], stratum=r["stratum"], tier=cfg["tier"], start=r["top"][0]["start"],
                                decode=r["top"][0]["decode"]) for r in ok if r.get("hit")]}


def _cell_value(rec, cell):
    stat, cv, t = cell.split("|")
    if stat == "gain":
        g = [r["gain"] for r in (rec.get("refine") or {}).get(f"{cv}|{t}", [])]
        return max(g) if g else None
    if stat == "ocr":
        g = [r["z_ref"] for r in (rec.get("ocr") or {}).get(f"{cv}|{t}", [])]
        return max(g) if g else None
    if cell in RZ:
        return None
    st = (rec.get(stat + ("_hs" if cv == "hs" else "")) or {}).get(t)
    return st["z"] if st else None


def cmd_scan_summary(args):
    """Counts and words scanned per tier and stratum, the best values per cell (with decodes), and
    every candidate at or above a frozen threshold."""
    fz = jload(FROZEN)
    thr = fz["thresholds"]
    out = {"t": now(), "tiers": {}}
    for tier in ("t1", "t2"):
        d = SCAN / tier
        if not d.exists():
            continue
        inv = [r for r in load_inventory() if eligible(r) and r["tier"] == tier]
        n_units = len({(r["coll"], r["shard"]) for r in inv})
        recs = [r for f in sorted(d.glob("*.jsonl")) if not f.name.startswith("cands_") and (d / (f.stem + ".done")).exists()
                for r in jsonl(f)]
        cands = [r for f in sorted(d.glob("cands_*.jsonl")) for r in jsonl(f)]
        st = defaultdict(lambda: {"books": 0, "words": 0, "too_short": 0, "errors": 0})
        best = {c: [] for c in thr}
        for r in recs:
            s = st[r.get("stratum", "?")]
            if r.get("status") == "ok":
                s["books"] += 1
                s["words"] += r["n_words"]
                for c in thr:
                    v = _cell_value(r, c)
                    if v is not None:
                        best[c].append((v, r["key"]))
            elif r.get("status") == "too_short":
                s["too_short"] += 1
            else:
                s["errors"] += 1
        byk = {r["key"]: r for r in recs}
        top = {}
        for c, lst in best.items():
            lst.sort(reverse=True)
            rows = []
            for v, k in lst[:5]:
                r = byk[k]
                stat, cv, t = c.split("|")
                dec = (r.get("dec") or {}).get(c)
                if stat == "gain":
                    g = max((r.get("refine") or {}).get(f"{cv}|{t}", []), key=lambda x: x["gain"])
                    dec = g.get("decode")
                if stat == "ocr":
                    g = max((r.get("ocr") or {}).get(f"{cv}|{t}", []), key=lambda x: x["z_ref"])
                    dec = g.get("decode")
                rows.append({"value": v, "key": k, "id": r["id"], "title": r["title"][:80], "year": r["year"],
                             "stratum": r.get("stratum"), "decode": (dec or "")[:60]})
            top[c] = {"threshold": thr[c], "n": len(lst), "best": rows}
        out["tiers"][tier] = {"units_done": len(list(d.glob("*.done"))), "units_total": n_units,
                              "family_books": len(inv), "family_words": int(sum(r["n_words"] for r in inv)),
                              "books_scanned": sum(v["books"] for v in st.values()),
                              "words_scanned": sum(v["words"] for v in st.values()),
                              "by_stratum": dict(sorted(st.items())), "top": top, "n_candidates": len(cands), "candidates": cands}
    out["rz"] = {c: rz_summary(fz, c) for c in RZ}
    jdump(out, DER / "scan_summary.json", indent=1)
    for c, v in out["rz"].items():
        if v:
            print(c, {k: v[k] for k in ("units_done", "units_total", "books_scanned", "windows", "threshold")},
                  "best", [(b["rz"], b["id"]) for b in v["best"][:3]], "candidates", len(v["candidates"]))
    for tier, v in out["tiers"].items():
        print(tier, {k: v[k] for k in ("units_done", "units_total", "books_scanned", "words_scanned", "n_candidates")})
        for c, t in v["top"].items():
            if t["best"]:
                b = t["best"][0]
                print(f"   {c:22s} T {t['threshold']:.2f}  best {b['value']:.2f}  {b['id'][:28]:28s} {b['decode'][:40]}")
    return 0


def cmd_triage(args):
    """Every candidate at or above a frozen threshold: tags, by-eye decode, and the held-out halves
    check (A2, beale.scan_triage.a2) on the stream it came from. Nothing here makes a find."""
    from beale.scan_triage import a2
    summ = jload(DER / "scan_summary.json")
    rng = np.random.default_rng(2)
    rows = []
    cands = [c for v in summ["tiers"].values() for c in v["candidates"]] + \
        [c for v in (summ.get("rz") or {}).values() if v for c in v["candidates"]]
    by_shard = defaultdict(list)
    for c in cands:
        coll, stem, row = c["key"].split(":")
        by_shard[(coll, stem)].append((int(row), c))
    for (coll, stem), lst in sorted(by_shard.items()):
        want = defaultdict(list)
        for row, c in lst:
            want[row].append(c)
        for meta, get in iter_wanted(coll, RAW[coll] / f"{stem}.parquet", want):
            text, _ = clean_text(coll, get())
            for c in want[meta["row"]]:
                stat, cv, t = c["cell"].split("|")
                if stat == "letters":
                    S_, tg = LS.letter_stream(text), LS.TARGETS_L[t]
                elif c["cell"] in RZ:
                    S_, tg = word_initials(text, split_hyphens=True), GS.TARGETS["quad"]["B3"]
                else:
                    S_ = word_initials(text, split_hyphens=(cv == "hs"))
                    tg = GS.TARGETS["alpha" if stat == "alpha" else "quad"][t]      # gain and ocr cells: the quad target
                res = a2(np.ascontiguousarray(S_, np.int64), np.asarray(tg, np.int64), rng)
                rows.append({**c, "a2": res, "a2_pass": all(x["z_heldout"] >= 3.0 for x in res)})
    jdump({"t": now(), "n": len(rows), "rows": rows}, DER / "triage.json", indent=1)
    for r in rows:
        print(r["cell"], r["value"], r["id"], r.get("likely_artifact"), r["a2"], r["decode"][:60])
    return 0


def cmd_selftest_scan(args):
    """Exercise the real pass's code path (scan_real, candidate rows, triage tags) WITHOUT scoring a
    real cipher: inside this process only, every target array is replaced in place by an
    order-shuffled copy before anything is scored, and the thresholds are set low so that the
    candidate branch runs. Nothing is written."""
    rng = np.random.default_rng(99)
    for d in (GS.TARGETS["quad"], GS.TARGETS["alpha"]):
        for k in d:
            d[k][:] = rng.permutation(d[k])        # TARGETS_HS and letter_scan.TARGETS_L share these arrays
    thr = {c: (0.3 if c.startswith("gain") else 4.3) for c in ALL_CELLS}      # low on purpose: the candidate branch must run
    inv = [r for r in load_inventory() if eligible(r) and 30_000 < r["n_words"] < 80_000]
    picks = [next(r for r in inv if r["coll"] == "loc"), next(r for r in inv if r["coll"] == "bl")]
    for r in picks:
        for meta, get in iter_wanted(r["coll"], RAW[r["coll"]] / f"{r['shard']}.parquet", [r["row"]]):
            text, _ = clean_text(r["coll"], get())
            rec, cands = scan_real(meta, text, thr)
            print(rec["key"], rec["status"], rec["n_words"], {k: (list(v) if isinstance(v, dict) else v) for k, v in rec.items()
                                                              if k not in ("dec", "title")}, flush=True)
            print("  dec", rec["dec"])
            for c in cands[:4]:
                print("  cand", {k: (v[:40] if isinstance(v, str) else v) for k, v in c.items()})
            print("  n candidates", len(cands), "cells", sorted({c["cell"] for c in cands}))
            break
    return 0


# =========================================================================== coverage estimate redone
COV_FRAMES = ("VA_1800_1820", "US_1801_1822", "US_1801_1822_b", "US_1823_1885_b", "VA_1823_1885_b")


def cmd_coverage(args):
    """How many of the 741 sampled records of M8.13 (data/derived/m8_13/coverage_samples.json) the
    two collections hold. A metadata match, not adjudicated by hand: the record's first six title
    content words, weighted by rarity, must be at least 90% present in the holding's title, the
    holding's title words at least 60% present in the record's, and the authors' surnames must not
    disagree where both sides give one. "Same printing": the imprint years differ by at most 2.
    "Other year": the title matches at another year (a later edition, or a different work with the
    same title; reported apart and not counted as held). A holding counts as scanned when it is in
    the scan family (English, dated 1885 or earlier, long enough to key B3)."""
    from beale import edition_drift as ED
    S_ = json.loads((ROOT / "data/derived/m8_13/coverage_samples.json").read_text())
    inv = load_inventory()
    df, tw = Counter(), []
    for r in inv:
        w = ED._title_words(r["title"], 8)
        tw.append(w)
        df.update(set(w))
    idf = {w: math.log(len(inv) / c) for w, c in df.items()}
    post = defaultdict(list)
    for i, w in enumerate(tw):
        for x in set(w):
            post[x].append(i)
    out = {"t": now(), "method": cmd_coverage.__doc__, "frames": {}, "matches": []}
    tot = Counter()
    for fr in COV_FRAMES:
        c = Counter()
        for it in S_[fr]["items"]:
            t6 = list(dict.fromkeys(ED._title_words(it.get("short_title") or it["title"], 6)))
            wsum = sum(idf.get(w, math.log(len(inv))) for w in t6)
            sc = Counter()
            for w in t6:
                if w in idf and len(post[w]) <= 8000:
                    for i in post[w]:
                        sc[i] += idf[w]
            sur = set(_surname(it.get("author")))
            try:
                y = int(str(it.get("year"))[:4])
            except ValueError:
                y = None
            best = None
            for i, v in sc.items():
                if len(t6) < 2 or v / wsum < 0.9:
                    continue
                r = inv[i]
                back = sum(idf[w] for w in set(tw[i]) & set(t6)) / max(1e-9, sum(idf[w] for w in set(tw[i])))
                if back < 0.6:
                    continue
                rs = set(_surname(r.get("author")))
                if sur and rs and not (sur & rs):
                    continue
                dy = abs(y - r["year"]) if (y and r["year"]) else 999
                cand = (dy <= 2, bool(eligible(r)), -dy, v / wsum, i)
                if best is None or cand > best:
                    best = cand
            c["n"] += 1
            if best:
                r = inv[best[4]]
                kind = "same_printing" if best[0] else "other_year"
                c[kind] += 1
                if best[0]:
                    c["same_printing_in_scan_family"] += int(best[1])
                    c[f"same_printing_{r['coll']}"] += 1
                out["matches"].append({"frame": fr, "sid": it["sid"], "kind": kind, "sample_title": it["title"][:120],
                                       "sample_year": it.get("year"), "key": book_key(r), "coll": r["coll"], "title": r["title"][:120],
                                       "author": r["author"][:60], "year": r["year"], "tier": r["tier"],
                                       "in_scan_family": bool(best[1]), "score": round(best[3], 2)})
        out["frames"][fr] = dict(c)
        tot.update(c)
    out["total"] = dict(tot)
    jdump(out, DER / "coverage.json", indent=1)
    print(json.dumps({"frames": out["frames"], "total": out["total"]}, indent=1))
    return 0


# =========================================================================== tables and results JSON
STRATUM_LABEL = {"q1": "lowest third", "q2": "middle third", "q3": "highest third", "all": "all", "q?": "no quality value"}
TIER_LABEL = {"t1": "to 1822", "t2": "1823-1885", "t3": "later or undated"}
SHAPE_LABEL = {"B3": "B3", "B1": "B1 whole", "B1_part2": "B1 part 2", "B1_part1": "B1 part 1"}


def _sl(s):
    if s == "all":
        return "All strata"
    coll, tier, q = s.split("|")
    return f"{COLL_NAME[coll]}, {TIER_LABEL[tier]}, OCR quality {STRATUM_LABEL[q]}"


def _pw(x):
    if not x:
        return "-"
    return f"{x['power']:.2f} ({x['ci95'][0]:.2f}-{x['ci95'][1]:.2f}; {x['k']}/{x['n']})"


def _cell_label(c):
    stat, cv, t = c.split("|")
    st = {"quad": "quadgram, word count", "alpha": "alphabet walk, word count", "letters": "quadgram, letter count",
          "gain": "slip-refinement gain (top 3 starts)", "ocr": "OCR-matcher z_ref (top 3 starts)",
          "rz": "OCR-matcher strided scan, rz, stride 60 (tier to 1822)",
          "rz300": "OCR-matcher strided scan, rz, stride 300 (1823-1885)"}[stat]
    return f"{st}; {'hyphenated = 2 words' if cv == 'hs' else 'hyphenated = 1 word' if stat != 'letters' else 'letters'}; {SHAPE_LABEL.get(t, t)}"


def md_inventory():
    inv = jload(DER / "inventory_summary.json")
    L = ["| Collection | Tier | Books | Words | English | In the scan family (books / words) | Of those, 20,000+ words | Too short for B3 (975) / B1 to 1312 / B1 whole (2906) | Not English |",
         "|---|---|---|---|---|---|---|---|---|"]
    for coll in ("loc", "bl"):
        for tier in ("t1", "t2", "t3"):
            d = inv["by"][f"{coll}|{tier}"]
            if tier == "t3":
                L.append(f"| {COLL_NAME[coll]} | {TIER_LABEL[tier]} | {d['books']:,} | about {d['words_est'] or 0:,} (from characters) | not checked | counted, not scanned | | | |")
            else:
                L.append(f"| {COLL_NAME[coll]} | {TIER_LABEL[tier]} | {d['books']:,} | {d['words']:,} | {d['english']:,} | {d['scan_books']:,} / {d['scan_words']:,} | "
                         f"{d['scan_books_ge_20000']:,} | {d['english_too_short_B3']:,} / {d['english_too_short_B1_1312']:,} / {d['english_too_short_B1_2906']:,} | {d['not_english']:,} |")
    L += ["", "| Stratum | Books | Words |", "|---|---|---|"]
    for s_, v in inv["strata"].items():
        L.append(f"| {_sl(s_)} | {v['books']:,} | {v['words']:,} |")
    return "\n".join(L)


def md_rates(rates):
    L = ["| Stratum | Pairs (tried) | Clean words aligned | Drift events per 10 words, pooled (median pair) | 1,000-word windows with no event | Per-word error r_total (median pair) | split / merge / drop / insert / in runs | Wrong first letter g |",
         "|---|---|---|---|---|---|---|---|"]
    for s_, v in rates.items():
        rt = v.get("rates") or {}
        d = v["drift"]["hs"]
        thin = " (thin)" if v["thin"] and not s_.endswith("|all") else ""
        if rt:
            mix = " / ".join(f"{100 * rt[k]:.2f}%" for k in ("split", "merge", "drop", "insert", "run_words"))
            r = f"{100 * rt['r_total']:.2f}% ({100 * (v['r_total_median_pair'] or 0):.2f}%)"
            g = f"{100 * rt['g']:.2f}%"
        else:
            mix, r, g = "-", "-", "-"
        L.append(f"| {_sl(s_)}{thin} | {v['n_pairs']} ({v.get('pairs_tried', '')}) | {v['words_aligned']:,} | {d['events_per_10_words_pooled']:.3f} ({d['events_per_10_words_median']:.3f}) | "
                 f"{100 * d['share_1000w_windows_no_event']:.0f}% | {r} | {mix} | {g} |")
    return "\n".join(L)


def md_thresholds(fz):
    L = ["| Cell (statistic; convention; target) | Family starts (or candidates K) | Null starts (or candidates) | Null maximum | Gaussian-tail z (or Pareto fit) | Exponential-tail value | **Threshold** |",
         "|---|---|---|---|---|---|---|"]
    for c in ALL_CELLS:
        v = fz["threshold_detail"][c]
        if c.startswith(("rz", "ocr")):
            L.append(f"| {_cell_label(c)} | K = {v['K']:,}{' windows' if c.startswith('rz') else ''} | {v['n_null']:,} | {v['null_max']:.2f} | "
                     f"Pareto: xi {v['gpd']['xi']:.2f}, point {v['gpd']['T_point']:.2f}, upper 95% {v['gpd']['T_up95']:.2f} | "
                     f"{v['exp_tail_threshold']:.2f} (above q{100 * v['exp_tail_quantile']:g}) | **{v['threshold']:.2f}** |")
        elif c.startswith("gain"):
            L.append(f"| {_cell_label(c)} | K = {v['K']:,} | {v['n_null']:,} | {v['null_max']:.2f} | | u {v['tail']['u']:.2f}, beta {v['tail']['beta']:.3f} | **{v['threshold']:.2f}** |")
        else:
            L.append(f"| {_cell_label(c)} | {v['family_starts']:,} | {v['null_starts']:,} | {v['null_max_z']:.2f} | {v['gauss_fit']['z_at_1_over_N']:.2f} | "
                     f"{v['exp_fit']['z_at_1_over_N']:.2f} | **{v['threshold']:.2f}** |")
    return "\n".join(L)


def md_power(power, rates):
    """Two tables: word-count keys by route and target; the other controls."""
    order = sorted(power, key=lambda k: (k == "all", k))

    def rt_(s_):
        rt = (rates.get(s_, {}).get("rates") or {}).get("r_total")
        return "-" if rt is None else f"{100 * rt:.2f}%"

    L = ["Word-count keys, natural control (key numbered on the clean copy, searched in the OCR copy), target-shaped encoder. "
         "Power (Wilson 95% interval; found/trials).", "",
         "| Stratum | r_total | B3: z and drift_refine gain only | B3: plus the OCR matcher on the top 3 starts | **B3: all routes** (with the strided pass in the tier to 1822) | "
         "B1 part 2: z and gain only | **B1 part 2: all routes** | **B1 whole** (z only) |", "|---|---|---|---|---|---|---|---|"]
    for s_ in order:
        pw = power[s_]
        L.append(f"| {_sl(s_)} | {rt_(s_)} | " + " | ".join(_pw(pw.get(k)) for k in (
            "natural|word|B3|shaped|standard", "natural|word|B3|shaped|top3", "natural|word|B3|shaped",
            "natural|word|B1_part2|shaped|standard", "natural|word|B1_part2|shaped", "natural|word|B1|shaped")) + " |")
    L += ["", "Other controls.", "",
          "| Stratum | Synthetic (re-noised clean text; no strided pass): B3 / B1 part 2 / B1 whole | Natural, M8.3 rank-weight encoder: B3 / B1 part 2 / B1 whole | "
          "Same copy (no OCR): B3 / B1 part 2 | Letter-count key: B3 / B1 part 2 | Alphabet walk: B3 / B1 part 1 |", "|---|---|---|---|---|---|"]
    for s_ in order:
        pw = power[s_]
        cells = [" / ".join(_pw(pw.get(f"synthetic|word|{t}|shaped")) for t in ("B3", "B1_part2", "B1")),
                 " / ".join(_pw(pw.get(f"natural|word|{t}|m83")) for t in ("B3", "B1_part2", "B1")),
                 " / ".join(_pw(pw.get(f"natural|same|{t}")) for t in ("B3", "B1_part2")),
                 " / ".join(_pw(pw.get(f"natural|letters|{t}")) for t in ("B3", "B1_part2")),
                 " / ".join(_pw(pw.get(f"natural|alpha|{t}")) for t in ("B3", "B1_part1"))]
        L.append(f"| {_sl(s_)} | " + " | ".join(cells) + " |")
    return "\n".join(L)


def md_bands(bands):
    L = ["| Stratum | Pairs | r_total | B3: power used, band | B1 whole: power used, band | B1 part 2: power used, band |", "|---|---|---|---|---|---|"]
    for s_, v in bands.items():
        cells = []
        for shape in CTRL_SHAPES:
            b = v[shape]
            cells.append(f"{'-' if b['power_used'] is None else format(b['power_used'], '.2f')}, **{b['band_if_null']}**")
        L.append(f"| {_sl(s_)} | {v['n_pairs']} | {'-' if v['r_total'] is None else f'{100 * v['r_total']:.2f}%'} | " + " | ".join(cells) + " |")
    return "\n".join(L)


def md_scan(summ):
    L = []
    for tier, v in summ["tiers"].items():
        L += [f"**Tier {TIER_LABEL[tier]}**: {v['units_done']} of {v['units_total']} shards done; {v['books_scanned']:,} books, {v['words_scanned']:,} words scanned "
              f"(family: {v['family_books']:,} books, {v['family_words']:,} words); {v['n_candidates']} candidates at or above a frozen threshold.", "",
              "| Stratum | Books scanned | Words | Too short / errors |", "|---|---|---|---|"]
        for s_, d in v["by_stratum"].items():
            L.append(f"| {_sl(s_) if s_.count('|') == 2 else s_} | {d['books']:,} | {d['words']:,} | {d['too_short']} / {d['errors']} |")
        L += ["", "| Cell | Threshold | Best value | Book (year) | Decode at the best start (first 60 letters) |", "|---|---|---|---|---|"]
        for c in ALL_CELLS:
            t = v["top"].get(c)
            if t and t["best"]:
                b = t["best"][0]
                L.append(f"| {_cell_label(c)} | {t['threshold']:.2f} | {b['value']:.2f} | {b['title'][:50]} ({b['year']}; {b['id']}) | `{b['decode']}` |")
        L.append("")
    for rz in (summ.get("rz") or {}).values():
        if not rz:
            continue
        L += [f"**Strided OCR-matcher pass (B3, hyphenated = 2 words, tier {TIER_LABEL[rz['tier']]}, stride {rz['stride']})**: {rz['units_done']} of {rz['units_total']} shards done; "
              f"{rz['books_scanned']:,} books, {rz['words_scanned']:,} words, {rz['windows']:,} windows; threshold rz {rz['threshold']:.2f}; "
              f"{len(rz['candidates'])} candidates at or above it.", "",
              "| rz | z_ref | Book (year) | Stratum | Decode (first 60 letters) |", "|---|---|---|---|---|"]
        for b in rz["best"]:
            L.append(f"| {b['rz']:.2f} | {b['z_ref']:.2f} | {b['title'][:50]} ({b['year']}; {b['id']}) | {_sl(b['stratum'])} | `{b['decode']}` |")
        L.append("")
    return "\n".join(L)


def cmd_tables(args):
    """Markdown tables for the report, from the files on disk (frozen.json when it exists)."""
    fz = jload(FROZEN)
    parts = ["## Inventory", md_inventory()]
    rates = (fz or {}).get("ocr_rates") or (jload(DER / "ocr_rates.json") or {}).get("strata")
    if rates:
        tried = Counter(r["stratum"] for r in jsonl(PAIRS_F))
        for s_ in rates:
            rates[s_].setdefault("pairs_tried", tried.get(s_, ""))
        parts += ["## OCR error", md_rates(rates)]
    if fz:
        parts += ["## Thresholds", md_thresholds(fz), "## Power", md_power(fz["power"], fz["ocr_rates"]), "## Bands if nothing is found",
                  md_bands(fz["bands_if_null"])]
    summ = jload(DER / "scan_summary.json")
    if summ:
        parts += ["## Scan", md_scan(summ)]
    out = "\n\n".join(parts) + "\n"
    (DER / "report_tables.md").write_text(out)
    print(out)
    return 0


def md_tier_result(summ, fz, tier):
    """The result paragraph and band table of one tier, from the scan summary, the triage file and
    the frozen bands. Written by the data, so that the report is right whenever it is assembled."""
    t = (summ or {}).get("tiers", {}).get(tier)
    if not t:
        return f"Tier {TIER_LABEL[tier]}: not started."
    cell = next(c for c, cfg in RZ.items() if cfg["tier"] == tier)
    rz = (summ.get("rz") or {}).get(cell)
    std_done = t["units_done"] >= t["units_total"]
    rz_done = bool(rz) and rz["units_done"] >= rz["units_total"]
    cands = list(t["candidates"]) + (list(rz["candidates"]) if rz else [])
    tri = {(r["key"], r["cell"]): r for r in (jload(DER / "triage.json") or {}).get("rows", [])}

    def best(stat):
        v = [(x["best"][0]["value"], x["threshold"]) for c, x in t["top"].items() if c.split("|")[0] == stat and x["best"]]
        if not v:
            return "-"
        b = max(v, key=lambda z: z[0] - z[1])
        return f"{b[0]:.2f} (threshold {b[1]:.2f})"

    L = [f"- Standard scan: {t['units_done']} of {t['units_total']} shards{'' if std_done else ' so far'}; {t['books_scanned']:,} books, "
         f"{t['words_scanned']:,} words; {sum(v['errors'] for v in t['by_stratum'].values())} errors. Value nearest its threshold, by statistic: quadgram z {best('quad')}, "
         f"alphabet-walk z {best('alpha')}, letter-count z {best('letters')}, `drift_refine` gain {best('gain')}, top-three matcher z_ref {best('ocr')}."]
    if rz:
        L.append(f"- Strided OCR-matcher pass for B3 (stride {rz['stride']}, hyphenated = 2 words): {rz['units_done']} of {rz['units_total']} shards"
                 f"{'' if rz_done else ' so far'}; {rz['books_scanned']:,} books, {rz['words_scanned']:,} words, {rz['windows']:,} windows; "
                 f"largest rz {rz['best'][0]['rz'] if rz['best'] else float('nan'):.2f} against {rz['threshold']:.2f}.")
    else:
        L.append("- Strided OCR-matcher pass for B3: not started.")
    done = std_done and rz_done
    if not cands:
        head = (f"**Tier {TIER_LABEL[tier]} (both collections): no candidate.**" if done
                else f"**Tier {TIER_LABEL[tier]}: in progress; no candidate so far.**")
        L.append("- Nothing reached a frozen threshold, so there was nothing to triage.")
    else:
        head = (f"**Tier {TIER_LABEL[tier]}: {len(cands)} candidate value(s) at or above a frozen threshold in "
                f"{len({c['key'] for c in cands})} book(s). None is a find: each is recorded with its decode and the held-out halves check (A2), "
                "and needs the whole acceptance rule (A1-A7).**")
        L += ["", "| Cell | Value (threshold) | Book (year) | Stratum | Tags | Held-out halves z (A2) | Decode (first 60 letters) |", "|---|---|---|---|---|---|---|"]
        for c in sorted(cands, key=lambda c: c["threshold"] - c["value"]):
            tr = tri.get((c["key"], c["cell"]))
            a2 = "not run yet" if not tr else ", ".join(f"{x['z_heldout']:.1f}" for x in tr["a2"]) + (" (pass)" if tr["a2_pass"] else " (fail)")
            tags = ("likely artifact" if c.get("likely_artifact") else "") + (f" IoC {c['decode_ioc']}" if "decode_ioc" in c else "")
            L.append(f"| {_cell_label(c['cell'])} | {c['value']:.2f} ({c['threshold']:.2f}) | {c['title'][:50]} ({c['year']}; {c['id']}) | "
                     f"{_sl(c['stratum'])} | {tags.strip() or '-'} | {a2} | `{(c.get('decode') or '')[:60]}` |")
    out = [head, ""] + L
    if done and not cands:
        out += ["", f"**Bands, tier {TIER_LABEL[tier]}** (frozen rule; word-count keys):", "",
                "| Stratum | Pairs | r_total | B3 | B1 whole | B1 part 2 |", "|---|---|---|---|---|---|"]
        for s_, v in fz["bands_if_null"].items():
            if s_.split("|")[1] != tier:
                continue
            cells = []
            for shape in CTRL_SHAPES:
                b = v[shape]
                iv = (b.get("natural") or {}).get("ci95")
                pw = "-" if b["power_used"] is None else f"{b['power_used']:.2f}"
                cells.append(f"**{b['band_if_null']}** (power {pw}" + (f", interval {iv[0]:.2f}-{iv[1]:.2f}" if iv and shape == "B3" else "") + ")")
            L2 = f"| {_sl(s_)} | {v['n_pairs']} | {100 * v['r_total']:.2f}% | " + " | ".join(cells) + " |"
            out.append(L2)
    elif done:
        out += ["", "Bands for this tier are withheld until the candidates above are resolved."]
    return "\n".join(out)


def md_status(summ, fz):
    parts, all_done, n_c = [], True, 0
    for tier in ("t1", "t2"):
        t = (summ or {}).get("tiers", {}).get(tier)
        cell = next(c for c, cfg in RZ.items() if cfg["tier"] == tier)
        rz = ((summ or {}).get("rz") or {}).get(cell)
        d1 = bool(t) and t["units_done"] >= t["units_total"]
        d2 = bool(rz) and rz["units_done"] >= rz["units_total"]
        n = (len(t["candidates"]) if t else 0) + (len(rz["candidates"]) if rz else 0)
        n_c += n
        all_done &= d1 and d2
        state = "done" if d1 and d2 else ("not started" if not t else
                                          f"running (standard scan {t['units_done']}/{t['units_total']} shards, strided pass "
                                          f"{rz['units_done'] if rz else 0}/{rz['units_total'] if rz else '?'})")
        parts.append(f"tier {TIER_LABEL[tier]}: {state}, {n} candidate value(s)")
    lead = "done" if all_done else "in progress"
    tail = ("No candidate in either tier." if all_done and not n_c else
            "Candidates are recorded in the Result section; none is a find before the acceptance rule." if n_c else "")
    return (f"Status: {lead} ({now()[:16].replace('T', ' ')}). " + "; ".join(parts) + ". " + tail +
            f" Thresholds and control power were frozen at {fz['frozen_at'].replace('T', ' ')} (commit 63b81c2) before any real cipher was scored."
            + ("" if all_done else " Progress: `data/derived/bulk_books/run.log`; every step resumes when rerun."))


US_MARK = "<!-- us-english: ok (period book title) -->"
TITLE_KEYS = ("title", "sample_title", "key_words")


def mark_period_titles_md(text):
    """Catalog titles keep their period spelling: a table row that the project's spelling checker
    would flag gets the checker's skip marker inside its last cell."""
    from beale import us_english as US
    out = []
    for line in text.split("\n"):
        if line.startswith("|") and US.SKIP_LINE not in line and any(True for _ in US.scan(line)):
            line = line.rstrip()
            line = (line[:-1].rstrip() + " " + US_MARK + " |") if line.endswith("|") else line + " " + US_MARK
        out.append(line)
    return "\n".join(out)


def mark_period_titles_json(x, key=None):
    """The same for the results JSON: a catalog title or key-text excerpt that the checker would flag
    carries the marker at its end (the checker reads every string value on its own)."""
    from beale import us_english as US
    if isinstance(x, str):
        if key in TITLE_KEYS and US.SKIP_LINE not in x and any(True for _ in US.scan(x)):
            return x + " " + US_MARK
        return x
    if isinstance(x, list):
        return [mark_period_titles_json(i, key) for i in x]
    if isinstance(x, dict):
        return {k: mark_period_titles_json(v, k) for k, v in x.items()}
    return x


def cmd_report(args):
    """results/bulk_books.md from the hand-written template (data/derived/bulk_books/report_template.md):
    {{INVENTORY}}, {{RATES}}, {{THRESHOLDS}}, {{POWER}}, {{BANDS}} and {{SCAN}} are replaced by the tables
    built from frozen.json and scan_summary.json."""
    fz = jload(FROZEN)
    t = (DER / "report_template.md").read_text()
    rates = dict(fz["ocr_rates"])
    tried = Counter(r["stratum"] for r in jsonl(PAIRS_F))
    for s_ in rates:
        rates[s_]["pairs_tried"] = tried.get(s_, "") or "all"
    summ = jload(DER / "scan_summary.json")
    rep = {"INVENTORY": md_inventory(), "RATES": md_rates(rates), "THRESHOLDS": md_thresholds(fz),
           "POWER": md_power(fz["power"], fz["ocr_rates"]), "BANDS": md_bands(fz["bands_if_null"]),
           "SCAN": md_scan(summ) if summ else "_The scan has not produced a summary yet._",
           "STATUS": md_status(summ, fz), "T2RESULT": md_tier_result(summ, fz, "t2")}
    for k, v in rep.items():
        t = t.replace("{{" + k + "}}", v)
    t = mark_period_titles_md(t)
    RES_MD.write_text(t)
    print(f"wrote {RES_MD} ({len(t):,} characters)")
    return 0


def cmd_results_json(args):
    """results/bulk_books.json: everything the report states, from the files on disk."""
    out = {"workstream": "M8.33", "ledger": ["H248", "H249"], "written": now(),
           "inventory": jload(DER / "inventory_summary.json"), "timing": {k: v for k, v in (jload(DER / "timing.json") or {}).items() if k != "rows"},
           "frozen": jload(FROZEN), "scan": jload(DER / "scan_summary.json"), "triage": jload(DER / "triage.json"),
           "coverage": jload(DER / "coverage.json"), "match": (jload(MATCH / "cands.json") or {}).get("per_stratum")}
    if out["coverage"]:
        out["coverage"] = {k: v for k, v in out["coverage"].items() if k != "method"}
    jdump(mark_period_titles_json(json.loads(json.dumps(out, default=lambda o: o.item() if hasattr(o, "item") else str(o)))),
          RES_JSON, indent=1)
    print(f"wrote {RES_JSON} ({RES_JSON.stat().st_size:,} bytes)")
    return 0


# =========================================================================== main
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd")
    ap.add_argument("--part", default=None, help="i/n: this worker takes items i, i+n, ...")
    ap.add_argument("--n", type=int, default=None)
    ap.add_argument("--tier", default="t1")
    ap.add_argument("--coll", default=None, help="scan: only this collection (loc or bl)")
    ap.add_argument("--cell", default=None, help="null-rz, scan-rz: the strided cell (rz|hs|B3 or rz300|hs|B3)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--wait", action="store_true", help="inventory: keep looking for newly verified shards")
    args = ap.parse_args(argv)
    cmds = {k[4:].replace("_", "-"): v for k, v in globals().items() if k.startswith("cmd_")}
    if args.cmd not in cmds:
        print("commands:", ", ".join(sorted(cmds)), file=sys.stderr)
        return 2
    return cmds[args.cmd](args) or 0


if __name__ == "__main__":
    sys.exit(main())
