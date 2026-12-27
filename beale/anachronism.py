"""Systematic, calibrated anachronism test of the "Beale" letters (dated 1822) with Google Books
Ngram first-attestation years.

Question: do the letters use words that were not yet in (persistent) use in 1822? Nickell (1982) named
a few ("stampeding", "improvised", ...). Here EVERY word type of the letters is dated with the same
rule, and the resulting score (share of word types first in persistent use after the claimed date) is
calibrated on genuine American writing of 1816-1831 (H0: genuine) against American writing of 1879-1889
(H1: written in the 1880s), passages of the same length. Dating rule: see PRIMARY below (persistence
window + threshold relative to each word's 1880-1900 frequency, validated on words of known date).

Pipeline (each step caches its output; rerunning is cheap):

    .venv/bin/python -m beale.anachronism extract    # pull the control books from the local HF copies
    .venv/bin/python -m beale.anachronism passages   # clean them, cut equal-length passages
    .venv/bin/python -m beale.anachronism vocab      # word types to date (proper nouns removed)
    .venv/bin/python -m beale.anachronism fetch      # Google Books Ngram, polite + cached
    .venv/bin/python -m beale.anachronism fetch-extras  # related forms of the candidate words
    .venv/bin/python -m beale.anachronism analyze    # -> results/anachronism.json, .md

Ngram: https://books.google.com/ngrams/json, corpus=en (the current English corpus; en-2019 is the
older one), 1700-1900, smoothing=0, case_insensitive=true (we use the "<w> (All)" series, i.e. all
capitalizations summed). One request at a time, >= MIN_GAP s apart, BATCH words per request,
exponential backoff on 429/5xx; requests go through curl (urllib often got truncated bodies through the
sandbox proxy). Every response is stored gzip-compressed under data/derived/ngram_cache/responses/
(a few early ones as plain .json) and never fetched again.
"""
import argparse
import gzip
import hashlib
import http.client
import json
import math
import random
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale.ngram import strip_gutenberg  # noqa: E402

WORK_DIR = ROOT / "data/derived/anachronism"
TEXT_DIR = WORK_DIR / "texts"
PASSAGES = WORK_DIR / "passages.json"
VOCAB = WORK_DIR / "vocab.json"
CACHE_DIR = ROOT / "data/derived/ngram_cache"
BEALE_JSON = ROOT / "data/sources/beale_papers_text.json"
RES_JSON = ROOT / "results/anachronism.json"
RES_MD = ROOT / "results/anachronism.md"

CLAIMED_YEAR = 1822
YEAR0, YEAR1 = 1700, 1900
SEED = 1822

# ------------------------------------------------------------------------------- control corpus
# start/end: regex (first match; end searched after start) or fraction of the stripped book.
# year = date of composition/publication used as that passage's own "claimed" date.
# k = passages sampled from the work (non-overlapping windows, seeded).
EARLY, LATE = "early", "late"
WORKS = [
    # ---- genuine American writing, 1814-1831 (H0) ----
    dict(pg=56035, author="Thomas Jefferson", title="Letters 1816-1826 (Writings, ed. Washington, vol. 7)",
         year="letters", period=EARLY, genre="letters", start=r"\nTO FRANCIS W\. GILMER\.", end=r"\nBOOK III\.", k=6),
    dict(pg=16781, author="Thomas Jefferson", title="Autobiography (written 1821)", year=1821, period=EARLY,
         genre="memoir", start=0.085, end=r"APPENDIX TO THE MEMOIR", k=2),
    dict(pg=43751, author="Edwin James", title="Account of Long's Expedition, part I (1823)", year=1823,
         period=EARLY, genre="travel", start=r"\[PART I\.\]\s*\n+CHAPTER I\b",
         end=1.0, k=2),
    dict(pg=49071, author="Edwin James", title="Account of Long's Expedition, part II (1823)", year=1823,
         period=EARLY, genre="travel", start=r"\{209\} CHAPTER I", end=r"\n\s*ANIMALS\s*\n", k=2),
    dict(pg=46280, author="Edwin James", title="Account of Long's Expedition, part III (1823)", year=1823,
         period=EARLY, genre="travel", start=0.02, end=r"\n\s*FOOTNOTES:\s*\n(?![\s\S]*\nFOOTNOTES:)", k=2),
    dict(pg=48481, author="Edwin James / S. H. Long", title="Account of Long's Expedition, part IV (1823)",
         year=1823, period=EARLY, genre="travel", start=0.03, end=r"\n\s*FLETZ TRAP ROCKS", k=1),
    dict(pg=46110, author="James O. Pattie", title="Personal Narrative (1831)", year=1831, period=EARLY,
         genre="travel", start=r"COMMENCEMENT OF THE EXPEDITION", end=r"END OF THE NARRATIVE", k=3),
    dict(pg=75189, author="Estwick Evans", title="A Pedestrious Tour (1819)", year=1819, period=EARLY,
         genre="travel", start=0.200, end=r"\n\s*THE END\s*\n", k=3),
    dict(pg=75189, author="Tilly Buttrick Jr.", title="Voyages, Travels and Discoveries (1831)", year=1831,
         period=EARLY, genre="travel", start=r"PREFATORY REMARKS\s*\n\s*\n\s*In preparing", end=0.199, k=1),
    dict(pg=76209, author="H. M. Brackenridge", title="Journal of a Voyage up the Missouri (1816 ed.)",
         year=1816, period=EARLY, genre="travel", start=r"BRACKENRIDGE’S JOURNAL\s*\n\s*\n[\s\n]*CHAPTER I",
         end=r"\n\s*THE END\s*\n", k=2),
    dict(pg=71717, author="Hiram Paulding", title="Journal of a Cruise of the Dolphin (1831)", year=1831,
         period=EARLY, genre="travel", start=0.03, end=0.97, k=3),
    dict(pg=2048, author="Washington Irving", title="The Sketch Book (1819-20)", year=1820, period=EARLY,
         genre="essays", start=0.06, end=0.95, k=3),
    dict(pg=13515, author="Washington Irving", title="Bracebridge Hall (1822)", year=1822, period=EARLY,
         genre="essays", start=0.05, end=0.95, k=2),
    dict(pg=13514, author="Washington Irving", title="Tales of a Traveller (1824)", year=1824, period=EARLY,  # us-english: ok (book title)
         genre="fiction", start=0.05, end=0.95, k=2),
    dict(pg=9845, author="J. Fenimore Cooper", title="The Spy (1821)", year=1821, period=EARLY,
         genre="fiction", start=r"\nCHAPTER I\.?\s*\n", end=0.97, k=2),
    dict(pg=2275, author="J. Fenimore Cooper", title="The Pioneers (1823)", year=1823, period=EARLY,
         genre="fiction", start=r"\nCHAPTER I\.?\s*\n", end=0.97, k=2),
    dict(pg=940, author="J. Fenimore Cooper", title="The Last of the Mohicans (1826)", year=1826,
         period=EARLY, genre="fiction", start=r"\nCHAPTER I\.?\s*\n", end=0.97, k=2),
    dict(pg=6450, author="J. Fenimore Cooper", title="The Prairie (1827)", year=1827, period=EARLY,
         genre="fiction", start=r"\nCHAPTER I\.?\s*\n", end=0.97, k=3),
    dict(pg=31832, author="Catharine M. Sedgwick", title="The Travellers (1825)", year=1825, period=EARLY,  # us-english: ok (book title)
         genre="fiction", start=0.05, end=0.95, k=1),
    dict(pg=76028, author="Catharine M. Sedgwick", title="Hope Leslie, vol. 1 (1827)", year=1827,
         period=EARLY, genre="fiction", start=0.05, end=0.95, k=2),
    dict(pg=71766, author="John Neal", title="Rachel Dyer (1828)", year=1828, period=EARLY, genre="fiction",
         start=0.05, end=0.95, k=2),
    dict(pg=12606, author="Daniel Webster", title="First Settlement of New England (1820)", year=1820,
         period=EARLY, genre="oratory", start=r"\nFIRST SETTLEMENT OF NEW ENGLAND\.\s*\n",
         end=r"\nDEFENCE OF JUDGE JAMES PRESCOTT\.", k=1),
    dict(pg=12606, author="Daniel Webster", title="Bunker Hill Monument (1825)", year=1825, period=EARLY,
         genre="oratory", start=r"\nTHE BUNKER HILL MONUMENT\.\s*\n",
         end=r"\nTHE COMPLETION OF THE BUNKER HILL MONUMENT\.", k=1),
    dict(pg=12606, author="Daniel Webster", title="Adams and Jefferson (1826)", year=1826, period=EARLY,
         genre="oratory", start=r"\nADAMS AND JEFFERSON\.\s*\n", end=r"\nTHE CASE OF OGDEN AND SAUNDERS\.", k=1),
    # ---- American writing, 1879-1889 (H1: the decade of the pamphlet) ----
    dict(pg=119, author="Mark Twain", title="A Tramp Abroad (1880)", year=1880, period=LATE, genre="travel",
         start=0.04, end=r"\nAPPENDIX\s*\n", k=3),
    dict(pg=245, author="Mark Twain", title="Life on the Mississippi (1883)", year=1883, period=LATE,
         genre="travel", start=0.03, end=r"\nAPPENDIX\s*\n", k=3),
    dict(pg=154, author="W. D. Howells", title="The Rise of Silas Lapham (1885)", year=1885, period=LATE,
         genre="fiction", start=0.02, end=0.99, k=3),
    dict(pg=7359, author="W. D. Howells", title="Indian Summer (1886)", year=1886, period=LATE,
         genre="fiction", start=0.02, end=0.99, k=2),
    dict(pg=2870, author="Henry James", title="Washington Square (1880)", year=1880, period=LATE,
         genre="fiction", start=0.02, end=0.99, k=2),
    dict(pg=19717, author="Henry James", title="The Bostonians, vol. 1 (1886)", year=1886, period=LATE,
         genre="fiction", start=0.02, end=0.99, k=2),
    dict(pg=624, author="Edward Bellamy", title="Looking Backward (1888)", year=1888, period=LATE,
         genre="fiction", start=0.03, end=0.98, k=3),
    dict(pg=16321, author="John Hay", title="The Bread-winners (1883)", year=1883, period=LATE,
         genre="fiction", start=0.03, end=0.99, k=3),
    dict(pg=2802, author="Helen Hunt Jackson", title="Ramona (1884)", year=1884, period=LATE,
         genre="fiction", start=0.02, end=0.99, k=3),
    dict(pg=42009, author="Helen Hunt Jackson", title="Glimpses of Three Coasts (1886)", year=1886,
         period=LATE, genre="travel", start=0.03, end=0.98, k=3),
    dict(pg=4367, author="Ulysses S. Grant", title="Personal Memoirs (1885)", year=1885, period=LATE,
         genre="memoir", start=0.03, end=0.87, k=4),
    dict(pg=48972, author="Elizabeth B. Custer", title="Boots and Saddles (1885)", year=1885, period=LATE,
         genre="memoir", start=0.04, end=0.97, k=3),
    dict(pg=40731, author="Elizabeth B. Custer", title="Tenting on the Plains (1887)", year=1887,
         period=LATE, genre="memoir", start=0.03, end=0.98, k=3),
    dict(pg=3126, author="Charles Dudley Warner", title="On Horseback (1888)", year=1888, period=LATE,
         genre="travel", start=0.02, end=0.99, k=2),
    dict(pg=3102, author="Charles Dudley Warner", title="Their Pilgrimage (1886)", year=1886, period=LATE,
         genre="travel", start=0.02, end=0.99, k=2),
    dict(pg=11941, author="Theodore Roosevelt", title="The Winning of the West, vol. 1 (1889)", year=1889,
         period=LATE, genre="history", start=0.04, end=0.97, k=3),
    dict(pg=15294, author="Sarah Orne Jewett", title="A Country Doctor (1884)", year=1884, period=LATE,
         genre="fiction", start=0.02, end=0.61, k=2),
    dict(pg=10030, author="William F. Cody", title="The Life of Hon. William F. Cody (1879)", year=1879,
         period=LATE, genre="memoir", start=0.03, end=0.98, k=3),
]
SOURCES_ORDER = ("manu", "pgen", "sedthh")

# ------------------------------------------------------------------------------- text handling
TOK = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")
_SKIP_BACK = set(" \t\n\"'“”‘’()[]—–-*_")
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"


def extract(ids=None):
    """Copy the control books out of the local Hugging Face Gutenberg parquet files (no network)."""
    import pyarrow.parquet as pq
    from beale.hf_scan import Source
    TEXT_DIR.mkdir(parents=True, exist_ok=True)
    want = set(ids or {w["pg"] for w in WORKS})
    want -= {int(p.stem) for p in TEXT_DIR.glob("*.txt")}
    for key in SOURCES_ORDER:
        if not want:
            break
        src = Source(key)
        for f in src.files():
            if not want or not f.exists():
                continue
            ids_ = pq.ParquetFile(f).read(columns=[src.cols[0]]).column(0).to_pylist()
            if not any(src.pg_id(r) in want for r in ids_):
                continue
            for pg, raw, text in src.iter_books(f):
                if pg in want and len(text) > 1000:
                    (TEXT_DIR / f"{pg}.txt").write_text(text)
                    print(f"{key}: {pg} ({raw}) {len(text):,} chars", flush=True)
                    want.discard(pg)
    if want:
        print("missing:", sorted(want))


def _locate(b, spec, after=0, default=None):
    if spec is None:
        return default
    if isinstance(spec, float):
        return max(after, int(spec * len(b)))
    m = re.compile(spec).search(b, after)
    if not m:
        raise ValueError(f"marker not found: {spec!r}")
    return m.start()


def clean_text(b):
    """Strip editorial apparatus and normalize; returns paragraphs joined by blank lines."""
    b = b.replace("\r\n", "\n").replace("\r", "\n")
    single = len(re.findall(r"[^\n]\n[^\n]", b))
    double = len(re.findall(r"[^\n]\n\n[^\n]", b))
    if double > 10 * max(1, single):  # some HF copies double every line break: lines "\n\n", paragraphs "\n\n\n"
        b = re.sub(r"\n{3,}", "\x00", b).replace("\n\n", "\n").replace("\x00", "\n\n")
    b = re.sub(r"\[Illustration[^\]]*\]", " ", b, flags=re.S)
    b = re.sub(r"\{[0-9ivxlcdm]+\}", " ", b)                  # original-edition page numbers
    b = re.sub(r"\^\{[^}]*\}|\^", "", b)                       # superscripts
    b = re.sub(r"\[(\d{1,3}|[a-zA-Z*†‡§]|Footnote \d+)\]", " ", b)  # footnote anchors
    b = re.sub(r"\[Pg[ .]?\s*[0-9ivxlcdm]*\]", " ", b)
    b = b.replace("_", "").replace("=", " ")
    b = re.sub(r"CHAPTER [IVXLC]+\.\s+(?:[A-Z0-9'’,;:\-—.&]+\s+)+(?=[A-Z][a-z])", " ", b)  # inline headings
    out, in_fn = [], False
    for p in re.split(r"\n[ \t]*\n", b):
        s = re.sub(r"\s+", " ", p).strip()
        letters = [c for c in s if c.isalpha()]
        if not letters:
            continue
        upper = sum(c.isupper() for c in letters) / len(letters) > 0.6
        if re.match(r"^FOOT-?NOTES?:?$", s, re.I):
            in_fn = True
            continue
        if in_fn:
            if upper or re.match(r"^(CHAPTER|LETTER|PART|BOOK)\b", s):
                in_fn = False
            continue
        if upper:                                              # headings, running titles
            continue
        if re.match(r"^(CHAPTER|Chapter|BOOK|Book|PART|VOLUME|VOL\.)\s+[IVXLCDM\d]+\b", s):  # heading+synopsis
            continue
        if re.match(r"^\[(\d+|[A-Za-z]|Footnote|Note)", s):    # footnotes, bracketed editorial notes
            continue
        if re.search(r"(--|—|–)\s*ED\.?\]?\s*$", s) or re.search(r"Transcriber|Project Gutenberg", s):
            continue
        if re.match(r"^Comment by Ed", s) or re.search(r"\bour (volume|series)\b|preceding volume|\bnote \d+\b", s):
            continue                                           # Thwaites's (1904-05) editorial notes
        if len(s) < 100 and re.search(r"(\.\s*){3,}|\s\d+\s*$", s):  # table-of-contents lines
            continue
        if len(s.split()) < 8 and not re.search(r"[.!?:;,\"”’'—\-)]$", s):  # captions, by-lines
            continue
        out.append(s)
    return "\n\n".join(out)


_DIGITS = re.compile(r"\d+[^\W\d_]*")


def tok_iter(text):
    """Alphabetic tokens; numbers (and '19th', '4to') are masked out, offsets preserved."""
    return TOK.finditer(_DIGITS.sub(lambda m: " " * len(m.group()), text))


def work_text(w):
    b = strip_gutenberg((TEXT_DIR / f"{w['pg']}.txt").read_text())
    s = _locate(b, w.get("start"), 0, 0)
    e = _locate(b, w.get("end"), s + 1, len(b))
    return clean_text(b[s:e])


def is_sentence_initial(text, pos):
    i = pos - 1
    newlines = 0
    while i >= 0 and text[i] in _SKIP_BACK:
        newlines += text[i] == "\n"
        i -= 1
    return i < 0 or newlines >= 2 or text[i] in ".!?:;"


def norm_token(w):
    """-> lowercase word type to date, or None (contraction, non-ASCII, single letter)."""
    w = w.replace("’", "'")
    if "'" in w:
        base, suf = w.split("'", 1)
        if suf.lower() != "s":
            return None
        w = base
    if len(w) < 2 or not w.isascii():
        return None
    return w.lower()


def passage_types(text):
    """-> {type: {"n", "lower", "cap_init", "cap_mid"}} over the passage."""
    d = defaultdict(lambda: {"n": 0, "lower": 0, "cap_init": 0, "cap_mid": 0})
    for m in tok_iter(text):
        t = norm_token(m.group(0))
        if t is None:
            continue
        r = d[t]
        r["n"] += 1
        if m.group(0)[0].islower():
            r["lower"] += 1
        elif is_sentence_initial(text, m.start()):
            r["cap_init"] += 1
        else:
            r["cap_mid"] += 1
    return dict(d)


def n_tokens(text):
    return sum(1 for _ in tok_iter(text))


def load_beale():
    d = json.loads(BEALE_JSON.read_text())["segments"]
    return {k: (v["text"] if isinstance(v, dict) else v) for k, v in d.items()}


def build_passages():
    seg = load_beale()
    N = n_tokens(seg["beale_all"])
    out = {"n_tokens": N, "passages": [], "works": []}
    for w in WORKS:
        text = work_text(w)
        toks = list(tok_iter(text))
        nwin = len(toks) // N
        rng = random.Random(f"{SEED}-{w['pg']}-{w['title']}")
        pick = sorted(rng.sample(range(nwin), min(w["k"], nwin)))
        wi = {k: w[k] for k in ("pg", "author", "title", "year", "period", "genre")}
        wi.update(n_tokens=len(toks), n_windows=nwin, picked=pick)
        out["works"].append(wi)
        for j in pick:
            a, z = toks[j * N].start(), toks[(j + 1) * N - 1].end()
            ptxt = text[a:z]
            year = w["year"]
            if year == "letters":  # Jefferson: date of the latest letter in (or before) the window
                ys = [int(y) for y in re.findall(rf"(?:{MONTHS}) \d{{1,2}}, (18[12]\d)", ptxt)]
                if not ys:
                    ys = [int(y) for y in re.findall(rf"(?:{MONTHS}) \d{{1,2}}, (18[12]\d)", text[:a])][-1:]
                year = max(ys) if ys else 1826
            out["passages"].append(dict(id=f"{w['pg']}:{j}", pg=w["pg"], author=w["author"], title=w["title"],
                                        period=w["period"], genre=w["genre"], year=year, window=j, text=ptxt))
        print(f"{w['period']:5s} {w['pg']:>6} {w['title'][:50]:50s} tokens={len(toks):>7,} windows={nwin:>4} "
              f"picked={pick}", flush=True)
    PASSAGES.parent.mkdir(parents=True, exist_ok=True)
    PASSAGES.write_text(json.dumps(out, indent=1))
    ne = sum(p["period"] == EARLY for p in out["passages"])
    print(f"N={N} tokens per passage; {ne} early, {len(out['passages']) - ne} late passages -> {PASSAGES}")


# ------------------------------------------------------------------------------- vocabulary
CHECK_WORDS = ["stampede", "stampeding", "stampeded", "stampedo", "improvised", "improvise", "improvisation",
               "exhilarating", "exhilerating", "exhilaration", "advent", "appliances", "appliance",
               "reliable", "financially", "systematize", "outfits", "outfit", "incompetency", "objective"]
# words with well-known coinage/introduction dates: validate the dating rule
VALIDATION_WORDS = {  # word: approximate first OED/Merriam-Webster attestation (for orientation only)
    "telephone": 1835, "telegraph": 1792, "photograph": 1839, "railroad": 1757, "steamboat": 1785,
    "scientist": 1834, "anaesthetic": 1846, "dynamite": 1867, "typewriter": 1868, "bicycle": 1868,
    "revolver": 1835, "lager": 1853, "kerosene": 1852, "telegram": 1852, "caucus": 1763,
    "socialism": 1832, "ozone": 1840, "chloroform": 1838, "electrocute": 1889, "commuter": 1865,
}


VALIDATION_AMBIGUOUS = {"lager", "railroad", "steamboat", "caucus", "telephone"}  # older senses / words


def doc_records():
    """All texts to score: Beale segments + control passages. -> list of dicts with types."""
    P = json.loads(PASSAGES.read_text())
    seg = load_beale()
    recs = []
    for k in ("beale_all", "beale_jan4", "beale_may9", "beale_jan5", "narrator", "narrator_no_bio", "morriss"):
        recs.append(dict(id=k, period="target", text=seg[k], year=None))
    for p in P["passages"]:
        recs.append(dict(p))
    for r in recs:
        r["types"] = passage_types(r["text"])
        r["n_tok"] = n_tokens(r["text"])
    return recs, P


def build_vocab():
    recs, _ = doc_records()
    order, seen = [], set()

    def add(w):
        if w not in seen and re.fullmatch(r"[a-z]+", w):
            seen.add(w)
            order.append(w)
    for w in CHECK_WORDS + list(VALIDATION_WORDS):
        add(w)
    for r in recs:  # Beale segments first, then the controls
        for t, c in sorted(r["types"].items()):
            if not (c["lower"] == 0 and c["cap_mid"] > 0):  # proper-noun rule (a): skip
                add(t)
    VOCAB.write_text(json.dumps(order))
    print(f"{len(order):,} word types to date -> {VOCAB}")


# ------------------------------------------------------------------------------- Ngram client
NGRAM_URL = "https://books.google.com/ngrams/json"
NGRAM_PARAMS = dict(year_start=YEAR0, year_end=YEAR1, corpus="en", smoothing=0, case_insensitive="true")
UA = "BealeResearch/0.1"
BATCH = 8
MIN_GAP = 1.8
JITTER = 0.6
BACKOFF0, BACKOFF_CAP = 60.0, 1800.0


def _cache_path(words):
    key = json.dumps([sorted(words), NGRAM_PARAMS], sort_keys=True)
    return CACHE_DIR / "responses" / (hashlib.sha1(key.encode()).hexdigest()[:20] + ".json.gz")


def load_cache():
    """-> {word: {"total": np.array | None, "lower_share": float | None, "file": str}}"""
    out = {}
    d = CACHE_DIR / "responses"
    if not d.exists():
        return out
    for f in sorted(d.glob("*.json*")):
        rec = _read_cache(f)
        if rec.get("status") != 200:
            continue
        for w, v in parse_response(rec["words"], rec["body"]).items():
            v["file"] = f.name
            out[w] = v
    return out


def parse_response(words, body):
    groups = defaultdict(dict)  # base word -> {"all": series, "variants": {form: series}}
    for e in body:
        name = e["ngram"]
        ts = np.asarray(e["timeseries"], dtype=float)
        if name.endswith(" (All)"):
            groups[name[:-6].lower()]["all"] = ts
        elif e.get("parent", "").endswith(" (All)"):
            groups[e["parent"][:-6].lower()].setdefault("variants", {})[name] = ts
        else:
            groups[name.lower()].setdefault("variants", {})[name] = ts
    out = {}
    for w in words:
        g = groups.get(w)
        if not g:
            out[w] = {"total": None, "lower_share": None}
            continue
        var = g.get("variants", {})
        total = g.get("all")
        if total is None:
            total = np.sum(list(var.values()), axis=0) if var else None
        lw = var.get(w)
        if lw is None and "all" not in g and not var:
            lw = total
        sl = slice(1800 - YEAR0, YEAR1 - YEAR0 + 1)
        tot = float(total[sl].sum()) if total is not None else 0.0
        share = float(lw[sl].sum()) / tot if (lw is not None and tot > 0) else (0.0 if tot > 0 else None)
        out[w] = {"total": total, "lower_share": share}
    return out


def _get(url):
    """One GET via curl (Python's urllib suffered frequent truncated reads through the sandbox proxy)."""
    r = subprocess.run(["curl", "-sS", "--max-time", "120", "-A", UA, "-H", "Accept: application/json",
                        "-w", "\n%{http_code}", url], capture_output=True, text=True)
    if r.returncode != 0:
        raise OSError(f"curl exit {r.returncode}: {r.stderr.strip()[:200]}")
    body, _, code = r.stdout.rpartition("\n")
    if int(code) != 200:
        raise urllib.error.HTTPError(url, int(code), "HTTP error", hdrs={}, fp=None)
    return int(code), body


def _write_cache(cp, rec):
    with gzip.open(cp, "wt", encoding="utf-8") as fh:
        json.dump(rec, fh)


def _read_cache(f):
    if f.suffix == ".gz":
        with gzip.open(f, "rt", encoding="utf-8") as fh:
            return json.load(fh)
    return json.loads(f.read_text())


def fetch(words, max_requests=None, log=print):
    (CACHE_DIR / "responses").mkdir(parents=True, exist_ok=True)
    have = set(load_cache())
    todo = [w for w in words if w not in have]
    batches = [todo[i:i + BATCH] for i in range(0, len(todo), BATCH)]
    log(f"{len(have):,} words cached; {len(todo):,} to fetch in {len(batches):,} requests")
    backoff, last, n, neterr = BACKOFF0, 0.0, 0, 0
    for bi, batch in enumerate(batches):
        if max_requests is not None and n >= max_requests:
            break
        cp = _cache_path(batch)
        if cp.exists() or cp.with_suffix("").exists():
            continue
        url = NGRAM_URL + "?" + urllib.parse.urlencode(dict(content=",".join(batch), **NGRAM_PARAMS))
        while True:
            wait = last + MIN_GAP + random.uniform(0, JITTER) - time.time()
            if wait > 0:
                time.sleep(wait)
            last = time.time()
            n += 1
            try:
                status, txt = _get(url)
                body = json.loads(txt)
                _write_cache(cp, {"words": batch, "params": NGRAM_PARAMS, "url": url, "status": status,
                                  "fetched_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                  "body": body})
                backoff, neterr = BACKOFF0, 0
                break
            except urllib.error.HTTPError as e:
                if e.code == 429 or e.code >= 500:
                    ra = e.headers.get("Retry-After")
                    sl = min(BACKOFF_CAP, max(backoff, float(ra) if ra and ra.isdigit() else 0))
                    log(f"HTTP {e.code}; sleeping {sl:.0f}s")
                    time.sleep(sl)
                    backoff = min(BACKOFF_CAP, backoff * 2)
                    continue
                log(f"HTTP {e.code} for {batch}; recorded")
                _write_cache(cp, {"words": batch, "params": NGRAM_PARAMS, "url": url, "status": e.code,
                                  "fetched_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                  "body": None})
                break
            except (urllib.error.URLError, json.JSONDecodeError, http.client.HTTPException, OSError) as e:
                neterr += 1  # transient network error: short backoff
                sl = min(BACKOFF_CAP, 10.0 * 2 ** min(neterr - 1, 6))
                log(f"error {e!r}; sleeping {sl:.0f}s")
                time.sleep(sl)
                continue
        if (bi + 1) % 50 == 0:
            log(f"{datetime.now():%H:%M:%S} {bi + 1}/{len(batches)} requests")
    log(f"done: {n} requests this run")


PHRASES = ["objective point", "game is worth the candle"]


# ------------------------------------------------------------------------------- dating rules
YEARS = np.arange(YEAR0, YEAR1 + 1)
CASE_SHARE_MIN = 0.2   # proper-noun rule (b): word only capitalized in the passage and < 20 % lower case in Ngram
LATE_SPAN = (1850, 1900)  # rarity is judged on the mean frequency over these years (largest corpus years)

# The first-attestation (FA) rule. A word is "in use" in year y if its case-insensitive relative
# frequency f(y) >= T_w = max(T, rho * f_ref), f_ref = its mean frequency 1880-1900. FA = first year y
# that is in use AND in use in >= q of the W years [y, y+W-1] (window cut at 1900; >= 5 years needed).
# No such year -> "not in persistent use by 1900" (counted as post-dated).
# Why relative: misdated books (reprints, periodical runs, placeholder dates such as 1800) put every
# word into early years at a level PROPORTIONAL to its later frequency (typically 0.2-1 % of the
# 1880-1900 level, single-decade spikes to ~5-10 %). With an absolute floor alone (T = 3e-9, about two
# occurrences a year in the 1820s corpus) the validation words came out absurdly early (telephone 1787,
# photograph 1785, scientist 1790, telegram 1790). rho was chosen on the validation words only, before
# any control passage was scored: rho = 0.02 is the largest of {0.01, 0.02, 0.05, 0.1} with a median
# lag of a few years and no word more than 2 years before its reference date. T = 3e-9 ~ 2/N(1822)
# stays as an absolute floor; rarity floor R = 2T (mean 1850-1900).
PRIMARY = dict(name="primary (rho=0.02)", kind="persist", rho=0.02, T=3e-9, W=20, q=0.8, smooth=1, R=6e-9)
RULES = [
    PRIMARY,
    dict(name="naive (first f>0)", kind="naive", R=6e-9),
    dict(name="rho=0.01", kind="persist", rho=0.01, T=3e-9, W=20, q=0.8, smooth=1, R=6e-9),
    dict(name="rho=0.05", kind="persist", rho=0.05, T=3e-9, W=20, q=0.8, smooth=1, R=6e-9),
    dict(name="rho=0.10", kind="persist", rho=0.10, T=3e-9, W=20, q=0.8, smooth=1, R=6e-9),
    dict(name="primary, q=0.9", kind="persist", rho=0.02, T=3e-9, W=20, q=0.9, smooth=1, R=6e-9),
    dict(name="primary, W=10", kind="persist", rho=0.02, T=3e-9, W=10, q=0.8, smooth=1, R=6e-9),
    dict(name="primary, 5-yr smoothed", kind="persist", rho=0.02, T=3e-9, W=20, q=0.9, smooth=5, R=6e-9),
    dict(name="primary, no rarity floor", kind="persist", rho=0.02, T=3e-9, W=20, q=0.8, smooth=1, R=0.0),
    dict(name="primary, rarity floor 1e-7", kind="persist", rho=0.02, T=3e-9, W=20, q=0.8, smooth=1, R=1e-7),
    dict(name="absolute T=3e-9", kind="persist", rho=0.0, T=3e-9, W=20, q=0.8, smooth=1, R=6e-9),
    dict(name="absolute T=1e-8", kind="persist", rho=0.0, T=1e-8, W=20, q=0.8, smooth=1, R=2e-8),
    dict(name="absolute T=3e-8", kind="persist", rho=0.0, T=3e-8, W=20, q=0.8, smooth=1, R=6e-8),
]
RULE_ABS = RULES[10]
REF_SPAN = (1880, 1900)


def corpus_size_estimate():
    """N_y ~ 1 / smallest positive yearly frequency of any series in the cache (= one occurrence)."""
    mn = np.full(len(YEARS), np.inf)
    for f in (CACHE_DIR / "responses").glob("*.json*"):
        rec = _read_cache(f)
        if rec.get("status") != 200:
            continue
        for e in rec["body"]:
            ts = np.asarray(e["timeseries"], float)
            if len(ts) != len(YEARS):
                continue
            mn = np.minimum(mn, np.where(ts > 0, ts, np.inf))
    return np.where(np.isfinite(mn), 1.0 / mn, np.nan)


def _smooth(F, k):
    if k <= 1:
        return F
    ker = np.ones(k)
    num = np.apply_along_axis(lambda r: np.convolve(r, ker, "same"), 1, F)
    den = np.convolve(np.ones(F.shape[1]), ker, "same")
    return num / den


def first_attestation(F, rule):
    """F: (n_words, n_years) frequencies -> FA years (np.nan = no persistent use by 1900)."""
    n, Y = F.shape
    if rule["kind"] == "naive":
        pres = F > 0
        idx = np.where(pres.any(1), pres.argmax(1), -1)
    else:
        G = _smooth(F, rule.get("smooth", 1))
        fref = F[:, REF_SPAN[0] - YEAR0: REF_SPAN[1] - YEAR0 + 1].mean(1)
        thr = np.maximum(rule["T"], rule.get("rho", 0.0) * fref)[:, None]
        pres = G >= thr
        cs = np.concatenate([np.zeros((n, 1)), np.cumsum(pres, 1)], 1)
        i = np.arange(Y)
        end = np.minimum(i + rule["W"], Y)
        L = end - i
        cnt = cs[:, end] - cs[:, i]
        ok = pres & (cnt >= np.ceil(rule["q"] * L - 1e-9)) & (L >= 5)
        idx = np.where(ok.any(1), ok.argmax(1), -1)
    return np.where(idx >= 0, YEAR0 + idx, np.nan)


class Lexicon:
    """Ngram data for every cached word + derived quantities."""

    def __init__(self):
        cache = load_cache()
        self.words = sorted(w for w, v in cache.items() if v["total"] is not None and v["total"].sum() > 0)
        self.absent = sorted(w for w, v in cache.items() if not (v["total"] is not None and v["total"].sum() > 0))
        self.ix = {w: i for i, w in enumerate(self.words)}
        self.F = np.array([cache[w]["total"] for w in self.words]) if self.words else np.zeros((0, len(YEARS)))
        self.lower_share = {w: cache[w]["lower_share"] for w in self.words}
        a, b = LATE_SPAN[0] - YEAR0, LATE_SPAN[1] - YEAR0 + 1
        self.mean_late = dict(zip(self.words, self.F[:, a:b].mean(1)))
        self.n_files = len(list((CACHE_DIR / "responses").glob("*.json*")))
        self._fa = {}

    def fa(self, rule):
        key = json.dumps(rule, sort_keys=True)
        if key not in self._fa:
            self._fa[key] = dict(zip(self.words, first_attestation(self.F, rule)))
        return self._fa[key]

    def series(self, w):
        return self.F[self.ix[w]] if w in self.ix else None

    def mean(self, w, y0, y1):
        s = self.series(w)
        return None if s is None else float(s[y0 - YEAR0: y1 - YEAR0 + 1].mean())


def eligible(types, lex, R):
    """Word types of a passage that are dated: common nouns etc. attested in Ngram above the rarity floor."""
    out, dropped = [], Counter()
    for t, c in types.items():
        if not re.fullmatch(r"[a-z]{2,}", t):
            dropped["non-word"] += 1
        elif c["lower"] == 0 and c["cap_mid"] > 0:
            dropped["proper (capitalized mid-sentence)"] += 1
        elif t not in lex.ix:
            dropped["not in Ngram 1700-1900"] += 1
        elif c["lower"] == 0 and (lex.lower_share[t] or 0) < CASE_SHARE_MIN:
            dropped["proper (Ngram case)"] += 1
        elif lex.mean_late[t] < R:
            dropped["rare"] += 1
        else:
            out.append(t)
    return out, dropped


MARGINS = (0, 10, 20)


def score(types, D, lex, rule):
    el, dropped = eligible(types, lex, rule["R"])
    fa = lex.fa(rule)
    fas = np.array([fa[t] for t in el], float)
    fas = np.where(np.isnan(fas), YEAR1 + 1, fas)  # not in persistent use by 1900
    k = {m: int((fas > D + m).sum()) for m in MARGINS}
    late = sorted(((t, int(y)) for t, y in zip(el, fas) if y > D), key=lambda x: (-x[1], x[0]))
    return {"n": len(el), "k": k, "S": {m: (k[m] / len(el) if el else float("nan")) for m in MARGINS},
            "late_words": late, "dropped": dict(dropped)}


def truncate(text, L):
    toks = list(tok_iter(text))
    return text if len(toks) <= L else text[:toks[L - 1].end()]


def tail(text, L):
    toks = list(tok_iter(text))
    return text if len(toks) <= L else text[toks[-L].start():]


# ------------------------------------------------------------------------------- calibration stats
def bb_logpmf(k, n, a, b):
    lg = math.lgamma
    return (lg(n + 1) - lg(k + 1) - lg(n - k + 1) + lg(k + a) + lg(n - k + b) - lg(n + a + b)
            + lg(a + b) - lg(a) - lg(b))


def fit_betabinom(ks, ns):
    """ML beta-binomial (mu, phi=a+b) by Nelder-Mead on (logit mu, log phi)."""
    ks, ns = list(ks), list(ns)
    m0 = (sum(ks) + 0.5) / (sum(ns) + 1.0)

    def nll(x):
        x = np.clip(x, [-12.0, -2.0], [5.0, 14.0])  # keeps degenerate groups (all k = 0) finite
        mu, phi = 1 / (1 + math.exp(-x[0])), math.exp(x[1])
        a, b = mu * phi, (1 - mu) * phi
        return -sum(bb_logpmf(k, n, a, b) for k, n in zip(ks, ns))
    x0 = np.array([math.log(m0 / (1 - m0)), math.log(200.0)])
    simplex = [x0, x0 + [0.5, 0], x0 + [0, 1.0]]
    vals = [nll(x) for x in simplex]
    for _ in range(400):
        o = np.argsort(vals)
        simplex = [simplex[i] for i in o]
        vals = [vals[i] for i in o]
        if abs(vals[-1] - vals[0]) < 1e-9:
            break
        c = (simplex[0] + simplex[1]) / 2
        xr = c + (c - simplex[2])
        fr = nll(xr)
        if fr < vals[0]:
            xe = c + 2 * (c - simplex[2])
            fe = nll(xe)
            simplex[2], vals[2] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < vals[1]:
            simplex[2], vals[2] = xr, fr
        else:
            xc = c + 0.5 * (simplex[2] - c)
            fc = nll(xc)
            if fc < vals[2]:
                simplex[2], vals[2] = xc, fc
            else:
                simplex = [simplex[0]] + [simplex[0] + 0.5 * (s - simplex[0]) for s in simplex[1:]]
                vals = [vals[0]] + [nll(s) for s in simplex[1:]]
    x = np.clip(simplex[int(np.argmin(vals))], [-12.0, -2.0], [5.0, 14.0])
    mu, phi = 1 / (1 + math.exp(-x[0])), math.exp(x[1])
    return {"mu": mu, "phi": phi, "a": mu * phi, "b": (1 - mu) * phi}


def kde_density(xs, x):
    xs = np.asarray(xs, float)
    sd = xs.std(ddof=1)
    iqr = np.subtract(*np.percentile(xs, [75, 25]))
    h = 0.9 * min(sd, iqr / 1.34 if iqr > 0 else sd) * len(xs) ** -0.2
    h = max(h, 1e-4)
    z = (x - xs) / h
    dens = np.exp(-0.5 * z ** 2).sum() / (len(xs) * h * math.sqrt(2 * math.pi))
    z2 = (x + xs) / h  # reflection at 0 (shares are >= 0)
    return float(dens + np.exp(-0.5 * z2 ** 2).sum() / (len(xs) * h * math.sqrt(2 * math.pi)))


def midrank_pct(xs, x):
    xs = np.asarray(xs, float)
    return float(((xs < x).sum() + 0.5 * (xs == x).sum()) / len(xs) * 100)


def auc(neg, pos):
    neg, pos = np.asarray(neg, float), np.asarray(pos, float)
    gt = (pos[:, None] > neg[None, :]).sum() + 0.5 * (pos[:, None] == neg[None, :]).sum()
    return float(gt / (len(neg) * len(pos)))


def calibrate(target, early, late, margin=0):
    """target: (k, n); early/late: lists of score dicts (early at own date, late at 1822)."""
    ke, ne = [e["k"][margin] for e in early], [e["n"] for e in early]
    kl, nl = [e["k"][margin] for e in late], [e["n"] for e in late]
    se = [e["S"][margin] for e in early]
    sl = [e["S"][margin] for e in late]
    fe, fl = fit_betabinom(ke, ne), fit_betabinom(kl, nl)
    k, n = target
    s = k / n
    lle, lll = bb_logpmf(k, n, fe["a"], fe["b"]), bb_logpmf(k, n, fl["a"], fl["b"])
    de, dl = kde_density(se, s), kde_density(sl, s)
    return {
        "k": k, "n": n, "S": s,
        "pct_among_early": midrank_pct(se, s), "pct_among_late": midrank_pct(sl, s),
        "n_early_ge": int(sum(x >= s for x in se)), "n_late_le": int(sum(x <= s for x in sl)),
        "log10_LR_betabinom": (lll - lle) / math.log(10),
        "log10_LR_kde": math.log10(max(dl, 1e-300)) - math.log10(max(de, 1e-300)),
        # assumption-light: P(S >= s | 1880s) / P(S >= s | genuine), add-one smoothed counts
        "log10_tail_ratio": math.log10(((sum(x >= s for x in sl) + 1) / (len(sl) + 2))
                                       / ((sum(x >= s for x in se) + 1) / (len(se) + 2))),
        "fit_early": fe, "fit_late": fl,
    }


def dist_summary(xs):
    xs = np.asarray(xs, float)
    return {"n": len(xs), "mean": float(xs.mean()), "sd": float(xs.std(ddof=1)), "min": float(xs.min()),
            "p10": float(np.percentile(xs, 10)), "median": float(np.median(xs)),
            "p90": float(np.percentile(xs, 90)), "max": float(xs.max())}


# ------------------------------------------------------------------------------- analysis
TARGETS = {  # id: (segment, how to window it)
    "beale_all": ("beale_all", "full"),
    "beale_jan4": ("beale_jan4", "full"),
    "beale_may9": ("beale_may9", "full"),
    "narrator_first": ("narrator", "first"),
    "narrator_last": ("narrator", "last"),
    "morriss": ("morriss", "full"),
}
NEAR_FROM = 1810  # near misses: primary FA 1810-1822
KNOWN_CLAIMS = ["stampeding", "stampede", "improvised", "exhilerating", "exhilarating", "advent", "appliances"]


# Dated notes on regenerated results, printed under the report's first line so that `analyze` keeps them.
CHANGES = [
    "Regenerated 2026-12-10 on the pamphlet text as corrected against the printed pages on 2026-12-05 "
    "(`data/sources/beale_papers_text.json`). The letters hold one token fewer (2,700; the three letters were "
    "2,701), so every control passage is cut one token shorter and the windows drawn from each work shift; 51 word "
    "types new to the vocabulary were fetched from Google Books Ngram on 2026-12-10 (7 requests). First-run values "
    "(2026-12-04): 5 of 798 dated types, the same five words; percentile 100 among the genuine passages and 45 "
    "among the 1880s passages; log10 LR +3.31 (about 2,060 : 1); tail ratio 29 : 1; Jan. 4 letter alone 4/701, "
    "log10 LR +1.95; without Nickell's words 3/793, log10 LR +1.16; over the 12 rules log10 LR -0.02 to +4.08. "
    "No conclusion changes.",
]

UK_FORMS = ("favourably", "pretence")   # British spellings among the related forms; kept as data in the report


def _ordinal(x):
    """41 -> '41st', 45 -> '45th' (for percentiles in the report's prose)."""
    n = int(round(x))
    suf = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suf}"


# related forms shown next to a candidate (curated: a suffix-stripping heuristic produced unrelated
# words such as stamp-ed for stampede); multi-word entries are n-grams
FAMILIES = {
    "stampeding": ["stampede", "stampedes", "stampeded", "stampedo"],
    "grizzlies": ["grizzly", "grizzly bear", "grizzly bears"],
    "reliable": ["reliability", "reliably", "unreliable"],
    "financially": ["financial", "finances", "financier"],
    "improvised": ["improvise", "improvising", "improvisation"],
    "appliances": ["appliance"],
    "punctillio": ["punctilio", "punctilios"],
    "exhilerating": ["exhilarating", "exhilaration"],
    "everything": ["every thing"],
    "favorably": ["favourably"],
    "pretense": ["pretence"],
    "location": ["locations"],
    "buffalo": ["buffaloes"],
    "stampede": ["stampedo"],
}


def family_forms(w):
    return FAMILIES.get(w, [])


def corpus_counts(period):
    c = Counter()
    per_work = defaultdict(Counter)
    for w in WORKS:
        if w["period"] != period:
            continue
        txt = work_text(w)
        for m in tok_iter(txt):
            t = norm_token(m.group(0))
            if t:
                c[t] += 1
                per_work[t][f"{w['author']}, {w['title']}"] += 1
    return c, per_work


def _post(y, D=CLAIMED_YEAR):
    return bool(np.isnan(y) or y > D)


def candidate_words(lex, beale_types):
    """Eligible types of the letters dated after 1822 under ANY of the rules."""
    cands = set()
    for r in RULES:
        el, _ = eligible(beale_types, lex, r["R"])
        fa = lex.fa(r)
        cands |= {t for t in el if _post(fa[t])}
    return cands


def extra_words():
    lex = Lexicon()
    bt = passage_types(load_beale()["beale_all"])
    words = set()
    for t in candidate_words(lex, bt) | set(KNOWN_CLAIMS) | set(FAMILIES):
        words |= set(family_forms(t))
    return sorted(words)


def word_evidence(w, lex, Ny, rules_fa, early_counts, early_works, late_counts):
    s = lex.series(w)
    ev = {"word": w, "in_ngram": s is not None}
    if s is None:
        return ev
    pre = slice(1790 - YEAR0, CLAIMED_YEAR - YEAR0 + 1)
    occ = s[1800 - YEAR0: CLAIMED_YEAR - YEAR0 + 1] * np.nan_to_num(Ny[1800 - YEAR0: CLAIMED_YEAR - YEAR0 + 1])
    first_pos = int(np.argmax(s > 0)) + YEAR0 if (s > 0).any() else None
    ev.update({
        "fa": {k: (None if np.isnan(v[w]) else int(v[w])) for k, v in rules_fa.items()},
        "first_nonzero_year": first_pos,
        "years_present_1790_1822": int((s[pre] > 0).sum()),
        "est_occurrences_1800_1822": float(np.nansum(occ)),
        "mean_freq": {"1790-1822": lex.mean(w, 1790, 1822), "1823-1849": lex.mean(w, 1823, 1849),
                      "1850-1879": lex.mean(w, 1850, 1879), "1880-1900": lex.mean(w, 1880, 1900)},
        "decade_means": {f"{d}s": lex.mean(w, d, d + 9) for d in range(1760, 1900, 10)},
        "lower_case_share": lex.lower_share[w],
        "count_in_early_controls": int(early_counts.get(w, 0)),
        "early_control_works": dict(early_works.get(w, {})),
        "count_in_late_controls": int(late_counts.get(w, 0)),
    })
    return ev


def analyze():
    lex = Lexicon()
    P = json.loads(PASSAGES.read_text())
    N = P["n_tokens"]
    seg = load_beale()
    Ny = corpus_size_estimate()
    controls = P["passages"]
    print(f"{len(lex.words):,} words with Ngram data, {len(lex.absent):,} absent; {lex.n_files} cached responses")

    # texts to score, by length class
    tgt_text = {}
    for tid, (sname, how) in TARGETS.items():
        t = seg[sname]
        tgt_text[tid] = truncate(t, N) if how == "first" else tail(t, N) if how == "last" else t
    lengths = {tid: n_tokens(t) for tid, t in tgt_text.items()}
    ctrl_types = {}  # (passage id, L) -> types
    for p in controls:
        for L in sorted(set(min(N, l) for l in lengths.values()) | {N}):
            ctrl_types[(p["id"], L)] = passage_types(truncate(p["text"], L) if L < N else p["text"])
    tgt_types = {tid: passage_types(t) for tid, t in tgt_text.items()}

    def ctrl_scores(rule, L, fixed_D=None):
        e, l = [], []
        for p in controls:
            D = fixed_D or (p["year"] if p["period"] == EARLY else CLAIMED_YEAR)
            sc = score(ctrl_types[(p["id"], L)], D, lex, rule)
            sc.update(id=p["id"], period=p["period"], year=p["year"], author=p["author"], title=p["title"],
                      work=f"{p['pg']}|{p['title']}")
            (e if p["period"] == EARLY else l).append(sc)
        return e, l

    res = {"meta": {
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "ngram_endpoint": NGRAM_URL, "ngram_params": NGRAM_PARAMS, "batch_words_per_request": BATCH,
        "cached_responses": lex.n_files, "cache_dir": str(CACHE_DIR.relative_to(ROOT)),
        "words_with_data": len(lex.words), "words_absent": len(lex.absent),
        "passage_tokens": N, "claimed_year": CLAIMED_YEAR, "margins": list(MARGINS),
        "case_share_min": CASE_SHARE_MIN, "rarity_span": LATE_SPAN, "primary_rule": PRIMARY,
        "works": P["works"],
    }}
    res["corpus_size_estimate"] = {str(y): (None if np.isnan(Ny[y - YEAR0]) else float(Ny[y - YEAR0]))
                                   for y in (1750, 1780, 1800, 1810, 1815, 1820, 1822, 1825, 1830, 1840, 1850,
                                             1860, 1870, 1880, 1885, 1890, 1900)}

    # ---- validation of the dating rule on words with well-known introduction dates
    fa_p = lex.fa(PRIMARY)
    fa_n = lex.fa(RULES[1])

    def yr(d, w):
        v = d.get(w, np.nan)
        return None if np.isnan(v) else int(v)
    res["validation_words"] = [
        {"word": w, "reference_year_approx": ry, "fa_primary": yr(fa_p, w),
         **{f"fa_{r['name']}": yr(lex.fa(r), w) for r in RULES[2:5] + RULES[10:]},
         "first_nonzero": yr(fa_n, w)}
        for w, ry in VALIDATION_WORDS.items()]
    vs = {}
    for r in [PRIMARY] + RULES[2:5] + RULES[10:]:
        dev = [yr(lex.fa(r), w) - ry for w, ry in VALIDATION_WORDS.items()
               if w not in VALIDATION_AMBIGUOUS and yr(lex.fa(r), w) is not None]
        vs[r["name"]] = {"n": len(dev), "median_lag": float(np.median(dev)), "most_early": int(min(dev)),
                         "max_lag": int(max(dev))}
    res["validation_summary"] = vs

    # ---- primary + sensitivity calibrations
    sens = []
    primary_detail = None
    for rule in RULES:
        e, l = ctrl_scores(rule, N)
        row = {"rule": rule["name"], "params": rule, "auc": {}, "targets": {}}
        for m in MARGINS:
            row["auc"][m] = auc([x["S"][m] for x in e], [x["S"][m] for x in l])
        for tid in ("beale_all", "narrator_first", "narrator_last"):
            sc = score(tgt_types[tid], CLAIMED_YEAR, lex, rule)
            row["targets"][tid] = {m: calibrate((sc["k"][m], sc["n"]), e, l, m) for m in MARGINS}
        sens.append(row)
        if rule is PRIMARY:
            primary_detail = (e, l)
        print(f"{rule['name']:32s} AUC m0={row['auc'][0]:.3f} m10={row['auc'][10]:.3f}  Beale S={row['targets']['beale_all'][0]['S']:.4f} "
              f"pct_early={row['targets']['beale_all'][0]['pct_among_early']:.0f} pct_late={row['targets']['beale_all'][0]['pct_among_late']:.0f} "
              f"log10LR={row['targets']['beale_all'][0]['log10_LR_betabinom']:+.2f}")
    res["sensitivity"] = sens

    e, l = primary_detail
    # early passages scored against 1822 instead of their own dates (sensitivity)
    e22, _ = ctrl_scores(PRIMARY, N, fixed_D=CLAIMED_YEAR)
    e22 = [x for x in e22 if x["period"] == EARLY]
    prim = {"controls": [], "targets": {}, "distributions": {}}
    for x in e + l:
        prim["controls"].append({k: x[k] for k in ("id", "period", "year", "author", "title", "n", "k", "S",
                                                   "late_words", "dropped")})
    for m in MARGINS:
        prim["distributions"][m] = {"early_own_date": dist_summary([x["S"][m] for x in e]),
                                    "early_vs_1822": dist_summary([x["S"][m] for x in e22]),
                                    "late_vs_1822": dist_summary([x["S"][m] for x in l])}
    # leave-one-work-out classification of the controls (is the score informative at all?)
    loo = {"early_correct": 0, "late_correct": 0, "n_early": len(e), "n_late": len(l)}
    for x in e + l:
        e2 = [y for y in e if y["work"] != x["work"]]
        l2 = [y for y in l if y["work"] != x["work"]]
        c = calibrate((x["k"][0], x["n"]), e2, l2, 0)
        if (c["log10_LR_betabinom"] > 0) == (x["period"] == LATE):
            loo[f"{x['period']}_correct"] += 1
    prim["leave_one_work_out"] = loo

    # targets at their own lengths (controls truncated to the same length)
    for tid, txt in tgt_text.items():
        L = min(lengths[tid], N)
        eL, lL = (e, l) if L == N else ctrl_scores(PRIMARY, L)
        out = {"tokens": lengths[tid], "calibrated_at_tokens": L, "vs_1822": {}, "own_date": None}
        sc = score(tgt_types[tid], CLAIMED_YEAR, lex, PRIMARY)
        out["n_eligible"], out["dropped"] = sc["n"], sc["dropped"]
        out["late_words"] = sc["late_words"]
        for m in MARGINS:
            out["vs_1822"][m] = calibrate((sc["k"][m], sc["n"]), eL, lL, m)
        if tid.startswith("narrator") or tid == "morriss":
            # own date: narrator 1885; Morriss's statement as printed 1885 (purportedly 1862-63)
            sc85 = score(tgt_types[tid], 1885, lex, PRIMARY)
            eo, lo = [], []
            for p in controls:
                s2 = score(ctrl_types[(p["id"], L)], p["year"], lex, PRIMARY)
                (eo if p["period"] == EARLY else lo).append(s2)
            out["own_date"] = {"D": 1885, "k": sc85["k"][0], "n": sc85["n"],
                               "S": sc85["S"][0], "late_words": sc85["late_words"],
                               "pct_among_late_own_date": midrank_pct([x["S"][0] for x in lo], sc85["S"][0]),
                               "pct_among_early_own_date": midrank_pct([x["S"][0] for x in eo], sc85["S"][0])}
        prim["targets"][tid] = out
    # Beale without Nickell's words (does anything else carry the signal?)
    tt = {k: v for k, v in tgt_types["beale_all"].items() if k not in set(KNOWN_CLAIMS)}
    sc = score(tt, CLAIMED_YEAR, lex, PRIMARY)
    prim["beale_without_known_claims"] = {m: calibrate((sc["k"][m], sc["n"]), e, l, m) for m in MARGINS}
    res["primary"] = prim

    # ---- candidates and known claims
    rules_fa = {r["name"]: lex.fa(r) for r in RULES}
    ec, ew = corpus_counts(EARLY)
    lc, _ = corpus_counts(LATE)
    beale_types = tgt_types["beale_all"]
    cands = candidate_words(lex, beale_types)
    elig_by_rule = {r["name"]: set(eligible(beale_types, lex, r["R"])[0]) for r in RULES}
    near = []
    el, _ = eligible(beale_types, lex, PRIMARY["R"])
    for t in el:
        if not np.isnan(fa_p[t]) and NEAR_FROM <= fa_p[t] <= CLAIMED_YEAR:
            near.append(t)
    cand_rows = []
    for t in sorted(cands | set(near), key=lambda t: -(np.nan_to_num(fa_p.get(t, np.nan), nan=YEAR1 + 1))):
        ev = word_evidence(t, lex, Ny, rules_fa, ec, ew, lc)
        ev["n_rules_post_1822"] = sum(1 for r in RULES if t in elig_by_rule[r["name"]]
                                      and _post(rules_fa[r["name"]].get(t, np.nan)))
        ev["eligible_primary"] = t in el
        ev["family"] = {f: word_evidence(f, lex, Ny, rules_fa, ec, ew, lc).get("fa", {}).get(PRIMARY["name"])
                        for f in family_forms(t) if f in lex.ix}
        ev["contexts"] = [seg["beale_all"][max(0, m.start() - 60): m.end() + 40].replace("\n", " ")
                          for m in re.finditer(rf"\b{t}\b", seg["beale_all"], re.I)][:2]
        cand_rows.append(ev)
    res["candidates"] = cand_rows
    res["known_claims"] = []
    for t in KNOWN_CLAIMS + ["stampeded", "improvise", "improvisation", "exhilaration", "appliance"]:
        ev = word_evidence(t, lex, Ny, rules_fa, ec, ew, lc)
        ev["in_beale_letters"] = t in beale_types
        ev["eligible_primary"] = t in el
        res["known_claims"].append(ev)
    res["phrases"] = [word_evidence(p, lex, Ny, {"primary": fa_p, "naive": fa_n}, ec, ew, lc) for p in PHRASES]
    missing_family = sorted({f for t in cands for f in family_forms(t)} - set(lex.ix) - set(lex.absent))
    res["meta"]["family_forms_not_fetched"] = missing_family

    # ---- base rate: what genuine early passages look like
    early_late_words = Counter()
    for x in e:
        for t, y in x["late_words"]:
            early_late_words[t] += 1
    res["primary"]["early_controls_most_common_post_date_words"] = early_late_words.most_common(40)

    RES_JSON.write_text(json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    write_md(res)
    print(f"-> {RES_JSON}\n-> {RES_MD}")
    if missing_family:
        print(f"{len(missing_family)} family forms not fetched; `fetch-extras` would add them")
    return res


def _g(d, mg):
    return d.get(mg, d.get(str(mg)))


def summary_md(res):
    pr = res["primary"]
    T = pr["targets"]
    b = {mg: _g(T["beale_all"]["vs_1822"], mg) for mg in MARGINS}
    j0 = _g(T["beale_jan4"]["vs_1822"], 0)
    nf, nl = _g(T["narrator_first"]["vs_1822"], 0), _g(T["narrator_last"]["vs_1822"], 0)
    d0 = _g(pr["distributions"], 0)
    sp = res["sensitivity"][0]
    loo = pr["leave_one_work_out"]
    sens = [r for r in res["sensitivity"] if r["params"]["kind"] != "naive"]
    lrs = [_g(r["targets"]["beale_all"], 0)["log10_LR_betabinom"] for r in sens]
    pcts = [_g(r["targets"]["beale_all"], 0)["pct_among_early"] for r in sens]
    lw = T["beale_all"]["late_words"]
    wl = ", ".join(f"*{a}* ({'not persistent by 1900' if y > YEAR1 else y})" for a, y in lw) or "none"
    bw = _g(pr["beale_without_known_claims"], 0)
    lr0 = b[0]["log10_LR_betabinom"]
    out = []
    out.append(f"- **Letters (all three, {T['beale_all']['tokens']:,} tokens) against 1822:** {b[0]['k']} of "
               f"{b[0]['n']} dated word types are first in persistent use after 1822 (S = {b[0]['S']:.4f}): {wl}.")
    out.append(f"- **Calibration:** genuine 1816-31 passages (against their own dates) have mean S = "
               f"{d0['early_own_date']['mean']:.4f} (median {d0['early_own_date']['median']:.4f}, max "
               f"{d0['early_own_date']['max']:.4f}); 1879-89 passages (against 1822) mean S = "
               f"{d0['late_vs_1822']['mean']:.4f} (median {d0['late_vs_1822']['median']:.4f}). AUC = "
               f"{_g(sp['auc'], 0):.2f}; leave-one-work-out classification {loo['early_correct']}/{loo['n_early']} "
               f"genuine and {loo['late_correct']}/{loo['n_late']} late passages correct.")
    out.append(f"- **Where the letters fall:** percentile {b[0]['pct_among_early']:.0f} among the genuine passages "
               f"({b[0]['n_early_ge']} of {d0['early_own_date']['n']} have S >= the letters) and "
               f"{b[0]['pct_among_late']:.0f} among the 1880s passages; log10 LR (1880s : genuine) = "
               f"{lr0:+.2f} (LR = {10 ** lr0:.3g}) from beta-binomial fits; model-free smoothed tail ratio "
               f"{10 ** b[0]['log10_tail_ratio']:.0f} : 1. "
               f"Ignoring words up to 10 / 20 years late: k = {b[10]['k']} / {b[20]['k']}, percentile among genuine "
               f"{b[10]['pct_among_early']:.0f} / {b[20]['pct_among_early']:.0f}, among 1880s "
               f"{b[10]['pct_among_late']:.0f} / {b[20]['pct_among_late']:.0f}, log10 LR "
               f"{b[10]['log10_LR_betabinom']:+.2f} / {b[20]['log10_LR_betabinom']:+.2f}.")
    out.append(f"- **Jan. 4 letter alone** ({T['beale_jan4']['tokens']:,} tokens, calibrated on equal-length "
               f"prefixes): k/n = {j0['k']}/{j0['n']}, percentile {j0['pct_among_early']:.0f} among genuine, "
               f"{j0['pct_among_late']:.0f} among 1880s, log10 LR {j0['log10_LR_betabinom']:+.2f}.")
    out.append(f"- **Without Nickell's words** ({', '.join(KNOWN_CLAIMS)}): k/n = {bw['k']}/{bw['n']}, "
               f"percentile {bw['pct_among_early']:.0f} among genuine, log10 LR {bw['log10_LR_betabinom']:+.2f}.")
    out.append(f"- **Narrator (1885) against 1822:** first window k/n = {nf['k']}/{nf['n']} (percentile "
               f"{nf['pct_among_early']:.0f} among genuine, {nf['pct_among_late']:.0f} among 1880s, log10 LR "
               f"{nf['log10_LR_betabinom']:+.2f}); last window {nl['k']}/{nl['n']} ({nl['pct_among_early']:.0f}, "
               f"{nl['pct_among_late']:.0f}, {nl['log10_LR_betabinom']:+.2f}).")
    out.append(f"- **Robustness:** over the {len(sens)} persistence rules of the sensitivity table the letters' "
               f"log10 LR ranges from {min(lrs):+.2f} to {max(lrs):+.2f} and their percentile among genuine "
               f"passages from {min(pcts):.0f} to {max(pcts):.0f}.")
    ek = [_g(c["k"], 0) for c in pr["controls"] if c["period"] == EARLY]
    ek10 = [_g(c["k"], 10) for c in pr["controls"] if c["period"] == EARLY]
    rel = [r for r in sens if r["params"].get("rho", 0) > 0]
    lr_rel = [_g(r["targets"]["beale_all"], 0)["log10_LR_betabinom"] for r in rel]
    lr_abs = [_g(r["targets"]["beale_all"], 0)["log10_LR_betabinom"] for r in sens if not r["params"].get("rho", 0)]
    phr = {p["word"]: p for p in res.get("phrases", []) if p.get("in_ngram")}
    early_tokens = sum(wk["n_tokens"] for wk in res["meta"]["works"] if wk["period"] == EARLY)
    out.append("")
    out.append(
        f"**Verdict.** Measured systematically, the letters do contain post-1822 vocabulary, and more of it than "
        f"genuine American writing of the period: {b[0]['k']} dated types against at most {max(ek)} (median "
        f"{int(np.median(ek))}) in each of the {len(ek)} genuine 1816-31 passages, a count typical of 1880s prose "
        f"({_ordinal(b[0]['pct_among_late'])} percentile of the 1879-89 passages). The likelihood ratio favors an "
        f"1880s-type origin by about {10 ** lr0:,.0f} : 1 under the primary rule (beta-binomial; the model-free "
        f"tail ratio, which cannot exceed about 52 here, is {10 ** b[0]['log10_tail_ratio']:.0f} : 1), by "
        f"10^{min(lr_rel):.1f} to 10^{max(lr_rel):.1f} across the rules with a relative threshold, and by "
        f"10^{b[10]['log10_LR_betabinom']:.1f} when words dated within 10 years of 1822 are ignored ({b[10]['k']} "
        f"words left; no genuine passage has more than {max(ek10)}). The absolute-threshold rules, which fail the "
        f"validation (they date *telephone* to the 1780s), give log10 LR {min(lr_abs):+.2f} to {max(lr_abs):+.2f}, "
        f"but even they rank the letters at or above the 96th percentile of the genuine passages.")
    out.append("")
    out.append(
        "The evidence is a handful of words, so it is listed in full. Strongest: *stampeding* (verb; FA 1856, "
        f"the noun *stampede* itself ~1835-1845, no *stampede* form in the {early_tokens / 1e6:.1f} million words "
        "of the genuine control works); *grizzlies* "
        "as a noun (FA 1853; contemporaries wrote \"grizzly bear\", \"grizzly or white bear\" - James 1823, "
        "Pattie 1831, Cooper 1827); *reliable* (FA 1843; 1822 frequency under 1 % of its 1880s level). Weaker: "
        "*financially* (FA 1830, 1825-1848 depending on rho) and *improvised* (FA 1824, 1817-1832: within the "
        "dating noise). Of the words named by Nickell and others, *exhilarating* (also in the letters' "
        "spelling *exhilerating*), *advent* and *appliances* are not anachronisms: they were in print long before "
        "1822 and appear in the genuine controls (Irving 1820 and 1822, Cooper, James 1823). Outside the calibrated "
        "score (phrases, not word types): *objective point* "
        + (f"(FA {phr['objective point']['fa']['primary']}, 1790-1822 frequency ~1/"
           f"{phr['objective point']['mean_freq']['1880-1900'] / phr['objective point']['mean_freq']['1790-1822']:.0f}"
           f" of its 1880-1900 level)" if "objective point" in phr else "")
        + " looks late as well.")
    out.append("")
    out.append(
        f"So the systematic test supports Nickell's conclusion on better grounds than his anecdotal list, with two "
        f"qualifications. (1) It dates the printed wording, not necessarily the content: the letters are known "
        f"only from the 1885 pamphlet, and a few modernized words would produce the same result. (2) The "
        f"narrator, written about 1885, has almost no post-1822 vocabulary ({nf['k']} and {nl['k']} types in its "
        f"two windows, below every 1880s control): a low score would not have shown that a text is genuine, and the "
        f"1880s controls are not a model of Ward's own prose. If one author wrote both, the letters' late words "
        f"are topical (frontier and money words), not a general modern idiom.")
    return "\n".join(out)


def _f(x, nd=2):
    return "–" if x is None else (f"{x:.{nd}e}" if isinstance(x, float) and 0 < abs(x) < 1e-3 else f"{x:.{nd}f}"
                                  if isinstance(x, float) else str(x))


def write_md(res, verdict_md=None):
    m = res["meta"]
    pr = res["primary"]
    B = pr["targets"]["beale_all"]["vs_1822"]
    L = []
    w = L.append
    w("# Anachronism test of the Beale letters with Google Books Ngram first-attestation years\n")
    w(f"Generated by `beale/anachronism.py` ({m['created_utc']}); data in `results/anachronism.json`.\n")
    for note in CHANGES:
        w(note + "\n")
    w("## Summary\n")
    w((verdict_md or summary_md(res)) + "\n")
    # ---------------- data
    w("## Data\n")
    w(f"- **Letters**: `data/sources/beale_papers_text.json`, segments `beale_all` (letters of 4 Jan, 5 Jan and "
      f"9 May 1822 together, {pr['targets']['beale_all']['tokens']:,} alphabetic tokens), `beale_jan4` "
      f"({pr['targets']['beale_jan4']['tokens']:,}), `beale_may9` ({pr['targets']['beale_may9']['tokens']:,}). "
      f"For comparison: the 1885 `narrator` (scored as two {m['passage_tokens']:,}-token windows, first and last) "
      f"and `morriss` ({pr['targets']['morriss']['tokens']:,}).")
    ne = sum(1 for c in pr["controls"] if c["period"] == EARLY)
    nl = len(pr["controls"]) - ne
    w(f"- **Controls**: local Project Gutenberg copies (Hugging Face dumps), cleaned of headers, editors' "
      f"prefaces, footnotes and headings; contiguous passages of exactly {m['passage_tokens']:,} tokens "
      f"(= the letters), non-overlapping windows drawn at random (seed {SEED}) from each work. "
      f"**{ne} genuine American passages of 1816-1831** (H0: genuine) and **{nl} American passages of "
      f"1879-1889** (H1: the pamphlet's decade).\n")
    w("| period | author | work | date used | passages |")
    w("|---|---|---|---|---|")
    for wk in m["works"]:
        npass = len(wk["picked"])
        yr = "per letter (1816-26)" if wk["year"] == "letters" else wk["year"]
        w(f"| {'1816-31' if wk['period'] == EARLY else '1879-89'} | {wk['author']} | {wk['title']} (PG {wk['pg']}) "
          f"| {yr} | {npass} |")
    w("")
    w(f"- **Ngram**: `{m['ngram_endpoint']}` with `corpus=en` (the current English corpus; `en-2019` is the "
      f"previous release and gives different numbers; an unknown corpus value silently falls back to `en`), "
      f"`year_start={YEAR0}`, `year_end={YEAR1}`, `smoothing=0`, `case_insensitive=true` (the `(All)` series, "
      f"all capitalizations summed). {m['batch_words_per_request']} words per request, one request at a time "
      f">= {MIN_GAP} s apart, User-Agent `{UA}`. {m['cached_responses']:,} responses cached in "
      f"`{m['cache_dir']}/responses/` (gzip JSON, keyed by the word list; never refetched). "
      f"{m['words_with_data']:,} word types have data, {m['words_absent']:,} are absent from the corpus for "
      f"1700-1900.\n")
    # ---------------- method
    p = m["primary_rule"]
    w("## Method\n")
    w("**Word types.** Alphabetic tokens, lower-cased, exact forms (no lemmatization). Numbers are dropped, "
      "hyphenated compounds split (as Google tokenizes them), possessive 's stripped, other contractions and "
      "non-ASCII words dropped. Exact forms rather than lemmas because (i) the claims at issue are about forms "
      "(*stampeding* is a verb use of the noun *stampede*; a lemma would date the noun), (ii) Ngram's lemma "
      "search (`_INF`) relies on part-of-speech tagging of 19th-century OCR, and a home-made lemmatizer would "
      "merge forms with different histories, (iii) the extra rarity (hence later apparent dates) of inflected "
      "forms affects the genuine and the late controls alike, and the calibration absorbs it. For every "
      "candidate the report also gives the dates of the other forms of its family.\n")
    w(f"**Proper nouns** are skipped: (a) a type never written lower-case in the passage and capitalized at "
      f"least once mid-sentence; (b) a type capitalized only at sentence starts whose Ngram lower-case share "
      f"(1800-1900) is below {CASE_SHARE_MIN:.0%}. **Rare types** are skipped: mean frequency "
      f"{LATE_SPAN[0]}-{LATE_SPAN[1]} below the rarity floor R (types too rare to be dated even when the corpus "
      f"is largest; this also removes most misspellings and dialect forms), and types absent from Ngram.\n")
    ny = res["corpus_size_estimate"]
    vsum = res["validation_summary"]
    w(f"**First attestation (FA), primary rule.** f(y) = case-insensitive relative frequency in year y "
      f"(raw yearly values, smoothing=0). A word is *in use* in year y if f(y) >= T_w = max(T, rho x f_ref), "
      f"with f_ref = its mean frequency {REF_SPAN[0]}-{REF_SPAN[1]}, rho = {p['rho']}, T = {p['T']:.0e}. "
      f"FA = the first year y that is in use and in use in at least {p['q']:.0%} of the {p['W']} years "
      f"y..y+{p['W'] - 1} (window cut at 1900, >= 5 years). A word with no such year is \"not in persistent use "
      f"by 1900\" and counts as post-dated. Rarity floor R = {p['R']:.0e} (= 2T, on the mean "
      f"{LATE_SPAN[0]}-{LATE_SPAN[1]}).\n")
    w(f"*Why persistence and why a relative threshold.* Isolated early hits are everywhere: the first non-zero "
      f"year of *telephone*, *photograph* or *dynamite* is about 1700 (misdated reprints and periodical runs, "
      f"placeholder dates such as 1800, OCR confusions). This noise is proportional to a word's later frequency "
      f"(typically 0.2-1 % of its 1880-1900 level, with single-decade spikes to 5-10 %), so with an absolute "
      f"floor alone a frequent modern word is 'persistently' present long before it existed: with T = 3e-9 "
      f"(the first rule tried; about two occurrences a year in the 1820s corpus) *telephone* dates to 1787 and "
      f"*scientist* to 1790. rho was then chosen on the validation words below only, before any control "
      f"passage was scored. On the {vsum['rho=0.01']['n']} validation words with an unambiguous modern coinage "
      f"the median lag behind the reference year is {vsum['rho=0.01']['median_lag']:.0f} year(s) for rho = 0.01 "
      f"(earliest {vsum['rho=0.01']['most_early']:+d}), {vsum[PRIMARY['name']]['median_lag']:.0f} for 0.02 "
      f"(earliest {vsum[PRIMARY['name']]['most_early']:+d}), {vsum['rho=0.05']['median_lag']:.0f} for 0.05 and "
      f"{vsum['rho=0.10']['median_lag']:.0f} for 0.10; with the absolute floor T = 3e-9 alone it is "
      f"{vsum['absolute T=3e-9']['median_lag']:+.0f} (i.e. too early). 0.02 was taken. (*lager* is an old "
      f"word, 'camp', before it meant the beer; *railroad*, *steamboat*, *caucus* and *telephone* had older, "
      f"rarer senses.) The absolute rules are kept as sensitivity checks. Corpus size (smallest non-zero yearly "
      f"frequency in the cache = one occurrence): N(1800) ~ {ny['1800']:.1e}, N(1822) ~ {ny['1822']:.1e}, "
      f"N(1850) ~ {ny['1850']:.1e}, N(1885) ~ {ny['1885']:.1e} words a year; T = 3e-9 ~ 2/N(1822).\n")
    w("Operationally, then, a word counts as post-1822 when its 1822 frequency was below ~2 % of its "
      "1880-1900 frequency (or below ~2 occurrences a year) and it stayed there until after 1822: the test "
      "detects words that were absent *or very rare* in 1822 and became common later; it cannot separate "
      "'not yet coined' from 'coined but rare'.\n")
    w("Validation on words with well-known introduction dates (reference years are approximate first "
      "recorded English uses from standard etymological dictionaries, quoted from memory, for orientation "
      "only):\n")
    w("| word | reference (approx.) | FA primary (rho=0.02) | rho=0.01 | rho=0.05 | rho=0.10 | absolute T=3e-9 | absolute T=1e-8 | first non-zero year |")
    w("|---|---|---|---|---|---|---|---|---|")
    for v in res["validation_words"]:
        w(f"| {v['word']} | {v['reference_year_approx']} | {v['fa_primary']} | {v['fa_rho=0.01']} | {v['fa_rho=0.05']} "
          f"| {v['fa_rho=0.10']} | {v['fa_absolute T=3e-9']} | {v['fa_absolute T=1e-8']} | {v['first_nonzero']} |")
    w("")
    w(f"**Score.** For a passage with claimed date D: n = eligible types, k = types with FA > D (+ margin), "
      f"S = k/n. Genuine early passages are scored against their own dates (H0 = a genuine letter of its "
      f"date); the 1880s passages against 1822 (H1 = an 1880s writer claiming 1822); the letters against "
      f"{CLAIMED_YEAR}. Margins of 10 and 20 years (FA > D+10, D+20) ignore words that may be genuinely new "
      f"but slow to reach persistent use in the corpus. **Calibration**: mid-rank percentile of the letters "
      f"among each group; likelihood ratio LR = P(k | n, 1880s) / P(k | n, genuine) from beta-binomial fits "
      f"(k out of n) of each group (log10 LR > 0 favors the 1880s); a model-free smoothed tail ratio as a check; AUC = "
      f"P(S of a random 1880s passage > S of a random genuine passage); leave-one-work-out classification "
      f"of the controls with the beta-binomial LR.\n")
    # ---------------- results
    w("## Results\n")
    w("### Calibration distributions (primary rule, share S of post-dated types)\n")
    w("| margin | genuine 1816-31 vs own date: mean (sd) [p10, p90] | genuine vs 1822 | 1879-89 vs 1822 | AUC |")
    w("|---|---|---|---|---|")
    sp = res["sensitivity"][0]
    for mg in MARGINS:
        d = pr["distributions"][str(mg)] if str(mg) in pr["distributions"] else pr["distributions"][mg]
        f = lambda s: f"{s['mean']:.4f} ({s['sd']:.4f}) [{s['p10']:.4f}, {s['p90']:.4f}]"
        a = sp["auc"].get(str(mg), sp["auc"].get(mg))
        w(f"| +{mg} | {f(d['early_own_date'])} | {f(d['early_vs_1822'])} | {f(d['late_vs_1822'])} | {a:.3f} |")
    loo = pr["leave_one_work_out"]
    w(f"\nLeave-one-work-out classification of the controls by the sign of the LR (margin 0): "
      f"{loo['early_correct']}/{loo['n_early']} genuine and {loo['late_correct']}/{loo['n_late']} 1880s "
      f"passages correct.\n")
    w("### The letters and the comparison texts (primary rule)\n")
    w("| text | tokens | margin | k / n | S | percentile among genuine | percentile among 1880s | log10 LR (beta-binomial) | log10 tail ratio (smoothed) |")
    w("|---|---|---|---|---|---|---|---|---|")
    for tid, t in pr["targets"].items():
        for mg in MARGINS:
            c = t["vs_1822"].get(str(mg), t["vs_1822"].get(mg))
            w(f"| {tid} vs 1822 | {t['tokens']:,}{' (calibrated on ' + format(t['calibrated_at_tokens'], ',') + '-token prefixes)' if t['calibrated_at_tokens'] != m['passage_tokens'] else ''} "
              f"| +{mg} | {c['k']} / {c['n']} | {c['S']:.4f} | {c['pct_among_early']:.0f} | {c['pct_among_late']:.0f} "
              f"| {c['log10_LR_betabinom']:+.2f} | {c['log10_tail_ratio']:+.2f} |")
    w("")
    w("The tail ratio is P(S >= S_text | 1880s) / P(S >= S_text | genuine) with add-one smoothed counts: a "
      "model-free, coarse check of the beta-binomial LR (it cannot exceed about 52 with 51 genuine passages, "
      "and being one-sided it is only meaningful for texts with a high S, not for the narrator or Morriss). "
      "Beta-binomial LRs at margin +20 and for the short texts rest on almost empty genuine counts and are "
      "unstable (e.g. May 9 at +20). A Gaussian-KDE LR is also stored in the JSON but is not meaningful here: "
      "most genuine passages have S = 0, so the KDE bandwidth collapses.\n")
    for tid in ("narrator_first", "narrator_last", "morriss"):
        o = pr["targets"][tid].get("own_date")
        if o:
            w(f"- `{tid}` scored against its own date {o['D']}: k/n = {o['k']}/{o['n']} (S = {o['S']:.4f}); "
              f"percentile among the 1880s controls scored against their own dates: "
              f"{o['pct_among_late_own_date']:.0f}; post-1885 words: "
              f"{', '.join(f'{a} ({b})' for a, b in o['late_words']) or 'none'}.")
    w("")
    bw = pr["beale_without_known_claims"]
    c0 = bw.get("0", bw.get(0))
    w(f"Letters without Nickell's words ({', '.join(KNOWN_CLAIMS)}): k/n = {c0['k']}/{c0['n']}, S = "
      f"{c0['S']:.4f}, percentile among genuine {c0['pct_among_early']:.0f}, among 1880s "
      f"{c0['pct_among_late']:.0f}, log10 LR {c0['log10_LR_betabinom']:+.2f}.\n")
    w("### Sensitivity to the dating rule (letters, `beale_all`, against 1822)\n")
    w("| rule | AUC (m 0 / +10) | k / n | S | pct genuine | pct 1880s | log10 LR | +10: k, pct genuine, pct 1880s, log10 LR | narrator (first window) pct genuine / 1880s |")
    w("|---|---|---|---|---|---|---|---|---|")
    for row in res["sensitivity"]:
        tg = row["targets"]["beale_all"]
        c = tg.get("0", tg.get(0))
        c10 = tg.get("10", tg.get(10))
        nn = row["targets"]["narrator_first"]
        n0 = nn.get("0", nn.get(0))
        a0, a10 = row["auc"].get("0", row["auc"].get(0)), row["auc"].get("10", row["auc"].get(10))
        w(f"| {row['rule']} | {a0:.3f} / {a10:.3f} | {c['k']} / {c['n']} | {c['S']:.4f} | {c['pct_among_early']:.0f} "
          f"| {c['pct_among_late']:.0f} | {c['log10_LR_betabinom']:+.2f} | {c10['k']}, {c10['pct_among_early']:.0f}, "
          f"{c10['pct_among_late']:.0f}, {c10['log10_LR_betabinom']:+.2f} | {n0['pct_among_early']:.0f} / "
          f"{n0['pct_among_late']:.0f} |")
    w("")
    # ---------------- candidates
    w("## Anachronism candidates in the letters\n")
    w("All eligible types of the letters dated after 1822 by at least one rule, plus types the primary rule "
      "dates 1810-1822 (near misses). `est. occ. 1800-22` = sum over 1800-1822 of f(y) x N(y), i.e. the "
      "approximate number of occurrences in the corpus before the letters' date (case-insensitive; includes "
      "OCR noise and misdated books). `early controls` = occurrences in the full cleaned texts of the 1816-31 "
      "control works (genuine use by contemporaries, independent of Ngram). `rules post-1822` = number of the "
      f"{len(RULES)} rules under which the word is eligible (passes that rule's rarity floor) and dated after 1822. "
      "*punctillio* is the letters' misspelling of *punctilio* (eligible only without a rarity floor); "
      "*everything*, *favorably* and *pretense* are flagged only by the coarse rho = 0.05/0.10 rules and are "
      "spelling questions (in the 1820s *every thing* was usually printed as two words; -or/-se spellings are "
      "American), i.e. they concern the 1885 printing.\n")
    w("| word | FA primary | FA rho=0.01 / 0.05 | FA abs. T=3e-9 | first non-zero | years >0 1790-1822 | est. occ. 1800-22 | mean f 1790-1822 | 1823-49 | 1880-1900 | early controls | rules post-1822 | family (FA primary) |")
    w("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for cnd in res["candidates"]:
        if not cnd.get("in_ngram"):
            continue
        mf = cnd["mean_freq"]
        fam = ", ".join(f"{k} {v}" for k, v in cnd["family"].items())
        if any(k in UK_FORMS for k in cnd["family"]):
            fam += " <!-- us-english: ok -->"   # a British spelling looked up as a word form, not prose
        ewk = "; ".join(f"{k} ({v})" for k, v in list(cnd["early_control_works"].items())[:2])
        fa = cnd["fa"]
        w(f"| **{cnd['word']}** | {fa[PRIMARY['name']]} | {fa['rho=0.01']} / {fa['rho=0.05']} | {fa[RULE_ABS['name']]} | {cnd['first_nonzero_year']} "
          f"| {cnd['years_present_1790_1822']} | {cnd['est_occurrences_1800_1822']:.0f} | {_f(mf['1790-1822'])} "
          f"| {_f(mf['1823-1849'])} | {_f(mf['1880-1900'])} | {cnd['count_in_early_controls']}"
          f"{' — ' + ewk if ewk else ''} | {cnd['n_rules_post_1822']}/{len(RULES)} | {fam} |")
    w("")
    w("### The words named in the literature\n")
    w("| word | in letters | FA primary | FA rho=0.01 / 0.05 | FA abs. T=3e-9 | first non-zero | years >0 1790-1822 | est. occ. 1800-22 | mean f 1790-1822 | 1823-49 | 1880-1900 | early controls |")
    w("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for cnd in res["known_claims"]:
        if not cnd.get("in_ngram"):
            w(f"| {cnd['word']} | {cnd['in_beale_letters']} | not in Ngram |||||||||")
            continue
        mf = cnd["mean_freq"]
        fa = cnd["fa"]
        w(f"| {cnd['word']} | {'yes' if cnd['in_beale_letters'] else 'no'} | {fa[PRIMARY['name']]} | "
          f"{fa['rho=0.01']} / {fa['rho=0.05']} | {fa[RULE_ABS['name']]} | {cnd['first_nonzero_year']} | {cnd['years_present_1790_1822']} | "
          f"{cnd['est_occurrences_1800_1822']:.0f} | {_f(mf['1790-1822'])} | {_f(mf['1823-1849'])} | "
          f"{_f(mf['1880-1900'])} | {cnd['count_in_early_controls']} |")
    w("")
    if res.get("phrases"):
        w("Phrases (case-insensitive n-grams): " + "; ".join(
            f"*{p['word']}*: FA primary {p.get('fa', {}).get('primary')}, first non-zero {p.get('first_nonzero_year')}, "
            f"mean f 1790-1822 {_f(p.get('mean_freq', {}).get('1790-1822'))}, 1880-1900 "
            f"{_f(p.get('mean_freq', {}).get('1880-1900'))}" for p in res["phrases"] if p.get("in_ngram")) + "\n")
    w("### For comparison: post-dated words in the genuine passages\n")
    w("Types most often dated after their own passage's date in the 51 genuine 1816-31 passages (number of "
      "passages): " + ", ".join(f"{t} ({c})" for t, c in pr["early_controls_most_common_post_date_words"][:30]) + ".\n")
    w("Post-1822 types per text (primary rule):\n")
    for tid in ("beale_all", "narrator_first", "narrator_last", "morriss"):
        lw = pr["targets"][tid]["late_words"]
        w(f"- `{tid}`: " + (", ".join(f"{a} ({'none' if b > YEAR1 else b})" for a, b in lw) or "none"))
    w("")
    w("## Caveats\n")
    for c in CAVEATS:
        w(f"- {c}")
    w("")
    RES_MD.write_text("\n".join(L) + "\n")


CAVEATS = [
    "**Ngram dates are noisy.** OCR errors, misdated volumes (reprints and later editions cataloged under "
    "the first edition's year, periodical runs dated by their first volume, placeholder years such as 1800) "
    "and metadata errors put words into years where nobody wrote them; the first non-zero year is useless "
    "(about 1700 for *telephone*). The persistence window and the relative threshold suppress most of this, "
    "but every individual FA year is approximate (validation: typical lag 0-25 years after the dictionary "
    "date, occasionally a few years early). The candidate words must be checked by eye in dated sources "
    "(OED, digitized 1810s-1820s newspapers and books) before anything rests on them.",
    "**FA measures 'common in print', not 'coined'.** A word counts as post-1822 if its 1822 frequency was "
    "below ~2 % of its 1880-1900 level. Words that existed but were rare in 1822 and became common later "
    "(*reliable*, *financially*) are flagged although a well-read writer of 1822 could have used them. The "
    "calibration on genuine passages measures how often that happens, but only on average.",
    "**Forms, not senses.** Ngram counts strings: *advent* (arrival vs. the church season), *appliances* "
    "(apparatus vs. application), *improvised* cannot be dated by sense. A word with early attestations in "
    "another sense can still be anachronistic in the letters' sense; the test is blind to that.",
    "**Print lags speech, especially frontier speech.** The letters purport to be private letters of a "
    "plains hunter; Western slang (*stampede* from Mexican Spanish, *grizzly*) circulated orally before it "
    "reached books, and Ngram sees only books. A genuine 1822 writer could use a word that books record only "
    "later. Conversely the controls are printed books, mostly edited prose.",
    "**Transmission.** The letters exist only as printed in 1885. A late word shows that the printed wording "
    "is late, not that the content was invented: an editor (Ward or a printer) could have modernized a "
    "genuine original.",
    "**Controls.** Project Gutenberg texts, some from later editions (Cooper's and Irving's revised "
    "editions of 1848-51; Long's expedition and Pattie from the 1904-05 Thwaites reprints, whose footnotes "
    "were removed heuristically, so a little editorial prose may remain); genres differ (letters, travel, "
    "fiction, oratory vs. three private letters); passages from the same work are not independent "
    "(24 early and 18 late works). The Ngram 'en' corpus mixes British and American books.",
    "**Small numbers.** A 2,700-word passage has ~900 types of which only a handful are post-dated even in "
    "1880s prose, so the score is a small count and the likelihood ratio rests on the beta-binomial model "
    "and on a few words; one word more or less moves the LR noticeably. Proper-noun and rarity filters "
    "are heuristic.",
]


# ------------------------------------------------------------------------------- CLI
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["extract", "passages", "vocab", "fetch", "fetch-extras", "analyze"])
    ap.add_argument("--max-requests", type=int, default=None)
    ap.add_argument("--only-beale", action="store_true", help="fetch: only the Beale/narrator/check words")
    a = ap.parse_args(argv)
    if a.cmd == "extract":
        extract()
    elif a.cmd == "passages":
        build_passages()
    elif a.cmd == "vocab":
        build_vocab()
    elif a.cmd == "fetch":
        words = json.loads(VOCAB.read_text())
        if a.only_beale:
            recs, _ = doc_records()
            keep = set(CHECK_WORDS) | set(VALIDATION_WORDS)
            for r in recs:
                if r["period"] == "target":
                    keep |= set(r["types"])
            words = [w for w in words if w in keep]
        fetch(words + PHRASES, max_requests=a.max_requests,
              log=lambda s: print(s, flush=True))
    elif a.cmd == "fetch-extras":  # word families of the candidates (after the main fetch)
        fetch(extra_words(), max_requests=a.max_requests, log=lambda s: print(s, flush=True))
    elif a.cmd == "analyze":
        analyze()


if __name__ == "__main__":
    main()
