"""M8.31 (ledger H244 held part, H245, H246): Carl Nelson's key tests of 1970-72, replicated and extended.

Nelson reported to the Beale Cyphers Study Committee on 7 Mar 1970 and 15 Apr 1972 (NSA DOC656725,
DOC656726; OCR and page images in data/derived/nelson_replication/ocr/). His method: a key numbered from
the first word of a 200-300-word sample (2,560 units for British Spy Letter IX), B1 and B3 decoded by
hand, judged "negative" by eye. This module:

  (B) protocol  Nelson's exact protocol on the held texts (numbers beyond the sample undefined), its
                null (order-shuffled ciphers) and its power (B2-like plants whose key is the text that
                starts at the sample's first word), judged by score and "by eye".
  (C) H245      Jefferson's report of 29 Nov 1821 (Cabell 1856, App. no. III; printed in the Lynchburg
                Press 4 Jan 1822): Nelson's 289 initials (Attachment IV) aligned to it; every start,
                forwards and backwards, word and letter counts, wrapping or not; Nelson's rotations
                -5..+5; his vowel statistic with its null.
  (D) H246      the DoI recounted from a restart word under Beale's (1312), the plain (1321) and Hart's
                (1323) numberings, backwards and forwards, wrapping or not, word and letter counts, every
                restart, Nelson's restarts (Hart 994 'sexes', 822 'fundamentally'; Beale 983, 811) on
                their own.
  (H244)        power of the frozen full-text word scan (z >= 7.0, acceptance rule A1) on the held
                N-texts, with B2-like plants and 10% replaced numbers.

Commands (run as .venv/bin/python -I beale/m831_nelson.py <cmd>; -I because it reads downloaded files):
    prep        build key streams, samples and the Attachment IV alignment -> prep.json, streams.npz
    null        shuffled-cipher nulls for B, C, D (resumable, chunked .npy)
    ctrl        planted controls for B, C, D and the vowel null
    h244        H244 held-text power (plants scanned with the M6 sliding scan)
    freeze      thresholds and power from nulls and controls ONLY -> frozen.json
    score       (after freeze is committed) the real ciphers -> real.json
    vowel_joint (post hoc, after the real pass) joint vowel null for B1 and B3 -> vowel_joint_posthoc.json
    report      results/nelson_replication.{md,json}
    all         prep null ctrl h244 freeze
Log: data/derived/nelson_replication/run.log
"""
import json
import math
import os
import re
import sys
import time
import zlib
from datetime import datetime
from pathlib import Path

os.environ.setdefault("NUMBA_NUM_THREADS", "2")

import numpy as np  # noqa: E402
from numba import njit, prange  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.doi import first_letter, load_tokens, numbering  # noqa: E402
from beale.m6_keysearch import P4, slide_scores, tokenize  # noqa: E402
from beale.ngram import strip_gutenberg  # noqa: E402
from beale import doi_closure as DC  # noqa: E402  (imported, not edited)

OUT = ROOT / "data/derived/nelson_replication"
LOG = OUT / "run.log"
RES_MD = ROOT / "results/nelson_replication.md"
RES_JSON = ROOT / "results/nelson_replication.json"
IA = ROOT / "data/raw/period_corpora/h097/ia"
HF = ROOT / "data/raw/hf_manu_gutenberg"

ALPHA = 0.01
GAMMA = 0.17          # B2-like homophone rank weight exp(-0.17 r) (M8.3)
ERR = 0.01            # B2-like off-by-one rate
MINLEN = 20           # a decode needs >= 20 letters to be scored (M8.3)
MINFRAC = 0.5         # sliding readings: a start is scored only if >= 50% of the cipher's numbers are defined
N_NULL = {"B": 2000, "C": 1000, "D": 1000}
R_CTRL_CD = 120       # plants per target for H245 and H246
R_CTRL_B = 60         # plants per sample x target x encoder for the protocol
R_OFFSET = 20        # protocol plants per sample x target x start offset
R_H244 = 10           # plants per held text x target for H244
Z_A1 = 7.0            # the frozen sliding-scan threshold (acceptance rule A1, 2026-12-04)
VOWELS = np.array([0, 4, 8, 14, 20])   # a e i o u

# Nelson, 1970, Attachment IV p. 19: the initials of the first 289 words of Jefferson's report, as he wrote
# them (read from the page image, data/derived/nelson_replication/ocr/doc656725_p19.png). His hand writes U
# and V with one glyph (here 'u'); the faint glyph at 11 is that glyph ('u', where the text has V); 102 is
# illegible ('?'; the text has A).
NELSON_289 = ("IOTTAOTGAO" "URTTRAVOTU" "OVSMRATTPA" "DOTLFTBLBT" "LATSSEAFAO" "TDTFOHAGSO"
              "TCOTSUTSRA" "VMTFRATMIA" "LTAOTVWFDT" "TCOTAOTLGA" "W?TLBTLFTU" "OTUAFSOSTD"
              "FSMASTCTTH" "ATSVACTBOO" "TEAICURFTL" "BAAPFTAOTP" "ASOTUSFAAC" "OIASOAATFE"
              "STBINTCTAT" "CITBFTBOTI" "TOTSLAWAMT" "TLBASODWOA" "TFSODIESSA" "TROTBSETFI"
              "ITMTTBDIIT" "OAEAPACSOT" "ACOWWADAAP" "OOTSTBDEAT" "TENOTTITP")

TARGETS = ["B1", "B1p2", "B3", "B1p2_207"]
TNAME = {"B1": "B1 (520)", "B1p2": "B1 part 2 = B1[206:] (314)", "B3": "B3 (618)",
         "B1p2_207": "B1[207:] (313; boundary check)"}


def log(msg):
    OUT.mkdir(parents=True, exist_ok=True)
    line = f"{datetime.now().isoformat(timespec='seconds')} {msg}"
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def seed(*parts):
    return zlib.crc32(":".join(str(p) for p in parts).encode())


def targets():
    C = S.load_ciphers()
    b1, b3 = np.array(C["B1"], np.int64), np.array(C["B3"], np.int64)
    return {"B1": b1, "B1p2": b1[206:], "B3": b3, "B1p2_207": b1[207:]}


def letters_of(s):
    return np.frombuffer(re.sub(r"[^a-z]", "", s.lower()).encode(), np.uint8).astype(np.int64) - 97


def initials(words):
    out = []
    for w in words:
        m = re.search(r"[A-Za-z]", w)
        out.append(ord(m.group(0).lower()) - 97 if m else -1)
    return np.array(out, np.int64)


def to_str(a, k=None):
    a = a if k is None else a[:k]
    return "".join(chr(97 + x) if 0 <= x < 26 else "." for x in a)


# =============================================================================== text loaders
def clean_djvu(lines, extra_drop=()):
    """Drop running heads, page numbers, signatures and junk lines; join line-end hyphens."""
    keep = []
    pats = [re.compile(p, re.I) for p in (r"BRITISH\s*S\W?[PF]Y", r"^\W*PREFACE\W*[ivxlc\d]*\W*$",
                                          r"^\W*APPENDIX\W*\d*\W*$", r"^\W*\d+\W*APPENDIX", *extra_drop)]
    for ln in lines:
        if sum(ch.isalpha() for ch in ln) < 4:
            continue
        if any(p.search(ln) for p in pats):
            continue
        keep.append(ln.rstrip())
    txt = "\n".join(keep)
    return re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", txt)


def ia_lines(ident):
    return (IA / ident / f"{ident}_djvu.txt").read_text(errors="ignore").split("\n")


def pg_text(pgid):
    """A Gutenberg text from the local Hugging Face parquet copy (the copy the full scan read)."""
    cache = OUT / "texts" / f"pg{pgid}.txt"
    if cache.exists():
        return cache.read_text()
    import pyarrow.parquet as pq
    rec = None
    for ln in open(ROOT / "data/derived/gutenberg_scan/results.jsonl"):
        r = json.loads(ln)
        if r.get("id") == pgid and r.get("status") == "ok":
            rec = r
            break
    if rec is None or not str(rec.get("source", "")).startswith("hf:manu"):
        raise KeyError(pgid)
    t = pq.read_table(HF / rec["file"]).to_pydict()
    for i, x in zip(t["id"], t["text"]):
        if i == rec["raw_id"]:
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(x)
            return x
    raise KeyError(pgid)


def report_text():
    """Jefferson's report of 29 Nov 1821 (Cabell 1856, Appendix no. III, pp. 465-470): from 'In obedience'
    to 'with impunity.'"""
    raw = (IA / "earlyhistoryofun00cabe" / "earlyhistoryofun00cabe_djvu.txt").read_text(errors="ignore")
    a = raw.index("[no.    III.]")
    s = raw.index("In  obedience", a)
    e = raw.index("impunity.", s) + len("impunity.")
    lines = raw[s:e].split("\n")
    # page-signature '30' and running heads 'APPENDIX. 467' are dropped by clean_djvu
    return clean_djvu(lines)


def message_samples():
    """N1: each inaugural and annual message, Jefferson to Monroe (Richardson's Compilation, PG 10893 (Jefferson),
    10895 (Madison), 10919 (Monroe)). Body = the first line after the heading that has lower-case letters and
    is not the italic salutation."""
    out = []
    head = re.compile(r"^(FIRST|SECOND|THIRD|FOURTH|FIFTH|SIXTH|SEVENTH|EIGHTH) (INAUGURAL ADDRESS|ANNUAL MESSAGE)\.\s*$")
    for pres, pgid in (("Jefferson", 10893), ("Madison", 10895), ("Monroe", 10919)):
        body = strip_gutenberg(pg_text(pgid))
        lines = body.split("\n")
        idx = [i for i, ln in enumerate(lines) if head.match(ln.strip())]
        for i in idx:
            # paragraphs after the heading: skip the dateline and the italic salutation; the body is the
            # first paragraph of >= 15 words that does not start with '_'; an inline 'Fellow-Citizens:' is dropped
            j = i + 1
            while j < len(lines):
                if not lines[j].strip():
                    j += 1
                    continue
                k = j
                while k < len(lines) and lines[k].strip():
                    k += 1
                para = " ".join(lines[j:k])
                if not para.lstrip().startswith("_") and len(para.split()) >= 15:
                    break
                j = k
            cont = re.sub(r"^\s*Fellow-Citizens[^:]{0,60}:\s*", "", "\n".join(lines[j:]))
            name = f"N1 {pres} {lines[i].strip().rstrip('.').title()}"
            out.append({"name": name, "group": "N1", "words": tokenize(cont), "L": 300,
                        "copy": f"PG {pgid} (Richardson, Compilation, 1897)"})
    return out


SPY_START = {  # British Spy, 5th ed. (Lucas, Baltimore; IA lettersbritishs00wirtgoog): heading line (1-based)
    "I": 223, "II": 638, "III": 1534, "V": 2802, "VII": 3691, "X": 5242}
SPY_IX_BODY = 4529
# the OCR mangles each letter's drop capital (and Letter VII's dateline): (OCR tokens dropped, words put back)
SPY_FIX = {"I": (2, ["You"]), "II": (1, ["Almost"]), "III": (1, ["You"]), "V": (1, ["This"]),
           "VII": (3, ["I", "have"]), "X": (1, ["In"])}   # Letter IX has no surviving heading in this OCR; its body starts 'Talents, my dear S'


def spy_samples():
    lines = ia_lines("lettersbritishs00wirtgoog")
    out = []
    for name, ln in list(SPY_START.items()) + [("IX", None)]:
        if ln is None:
            j = SPY_IX_BODY - 1
            assert lines[j].startswith("Talents"), lines[j]
        else:
            assert "LET" in lines[ln - 1], lines[ln - 1]
            j = ln
            while not lines[j].strip():
                j += 1
            if re.search(r"ichm|Rir|R\w*mond", lines[j]):   # the dateline 'Richmond, September 1.'
                j += 1
        cont = tokenize(clean_djvu(lines[j:]))
        drop, fix = SPY_FIX.get(name, (0, []))
        cont = fix + cont[drop:]
        out.append({"name": f"N4 British Spy Letter {name}", "group": "N4", "words": cont,
                    "L": 2560 if name == "IX" else 300,
                    "copy": "IA lettersbritishs00wirtgoog (5th ed., Lucas, Baltimore; Nelson used the 6th, Lucas 1817)"})
    return out


def henry_samples():
    lines = ia_lines("sketchesoflifechara00wirt")
    i = next(k for k, ln in enumerate(lines) if ln.strip() == "PREFACE.")
    words = tokenize(clean_djvu(lines[i + 1:]))
    copy = "IA sketchesoflifechara00wirt (1st ed., Webster, Philadelphia 1817)"
    return [{"name": "N5 Patrick Henry Preface, words 1-300", "group": "N5", "words": words, "L": 300, "copy": copy},
            {"name": "N5 Patrick Henry Preface, words 301-600", "group": "N5", "words": words[300:], "L": 300,
             "copy": copy}]


def scott_samples():
    out = []
    lines = strip_gutenberg(pg_text(3011)).split("\n")
    roman = re.compile(r"^\s*[IVXL]+\.\s*$")
    for canto, title in (("CANTO FIRST.", "The Chase"), ("CANTO SECOND.", "The Island")):
        i = next(k for k, ln in enumerate(lines) if ln.strip() == canto)
        j = next(k for k in range(i + 1, len(lines)) if lines[k].strip().startswith(title)) + 1
        body = [ln for ln in lines[j:] if not roman.match(ln)]
        out.append({"name": f"N8 Lady of the Lake, {canto.title().rstrip('.')} ({title})", "group": "N8",
                    "words": tokenize("\n".join(body)), "L": 200, "copy": "PG 3011"})
    lines = strip_gutenberg(pg_text(82)).split("\n")
    i = [k for k, ln in enumerate(lines) if ln.strip() == "CHAPTER I"][0]
    out.append({"name": "N9 Ivanhoe, Chapter I (from the motto)", "group": "N9",
                "words": tokenize("\n".join(lines[i + 1:])), "L": 200, "copy": "PG 82"})
    return out


# =============================================================================== DoI numberings (H246)
def doi_streams():
    toks = load_tokens()
    plain_words = [w for w, _ in toks]
    hart_words = []
    for w in plain_words:
        for part in re.split("—", w):
            if not re.search(r"[A-Za-z]", part):
                continue
            if part.lower().startswith("fellow-citizens"):
                hart_words += part.split("-")
            else:
                hart_words.append(part)
    d = json.loads((ROOT / "data/derived/doi_beale.json").read_text())
    beale_words = {e["n"]: e["word"] for e in d["words"]}
    nb = max(beale_words)
    beale = np.array([ord(first_letter(beale_words[n])) - 97 for n in range(1, nb + 1)], np.int64)
    # Hart's renumbering of B2 (Hart 1964 typescript; Nelson 1970 p. 21), results/provenance_m818.md:
    checks = {818: "valuable", 822: "fundamentally", 994: "sexes", 159: "foundation", 195: "for",
              210: "disposed", 496: "elected", 520: "exposed", 549: "naturalization", 616: "new"}
    for n, w in checks.items():
        assert re.sub(r"\W", "", hart_words[n - 1]).lower() == w, (n, hart_words[n - 1])
    assert re.sub(r"\W", "", beale_words[983]).lower() == "sexes"
    assert re.sub(r"\W", "", beale_words[811]).lower() == "fundamentally"
    text_letters = letters_of(" ".join(plain_words))
    # letter offset of each plain word's first letter
    offs, k = [], 0
    for w in plain_words:
        offs.append(k)
        k += len(re.sub(r"[^A-Za-z]", "", w))
    p_sexes = plain_words.index("sexes")
    p_fund = [i for i, w in enumerate(plain_words) if w.lower().startswith("fundamentally")][0]
    return {"beale": beale, "plain": initials(plain_words), "hart": initials(hart_words), "letters": text_letters,
            "letter_pos": {"sexes": offs[p_sexes], "fundamentally": offs[p_fund]},
            "plain_pos": {"sexes": p_sexes + 1, "fundamentally": p_fund + 1}, "hart_words": hart_words}


# =============================================================================== numba kernels
@njit(cache=True)
def _q_read(Sx, c, s, d, wrap, p4, minlen, buf):
    """Mean quadgram log10-prob of the decode of c read from stream Sx at start s (0-based) in direction
    d (+1 forwards, -1 backwards); positions outside the stream wrap (wrap=1) or are undefined (dropped)."""
    M = Sx.shape[0]
    k = 0
    for i in range(c.shape[0]):
        p = s + d * (c[i] - 1)
        if wrap == 1:
            p = p % M
        elif p < 0 or p >= M:
            continue
        L = Sx[p]
        if L < 0:
            continue
        buf[k] = L
        k += 1
    if k < minlen:
        return np.nan
    tot = 0.0
    for i in range(k - 3):
        tot += p4[((buf[i] * 26 + buf[i + 1]) * 26 + buf[i + 2]) * 26 + buf[i + 3]]
    return tot / (k - 3)


@njit(cache=True)
def _q_gap(Sx, c, p4, minwin):
    """Gap-aware score for a key that is only a sample: the mean quadgram over windows of four consecutive
    cipher numbers that all fall inside the sample (what a reader sees: readable runs between gaps)."""
    M = Sx.shape[0]
    n = c.shape[0]
    t = np.empty(n, np.int64)
    for i in range(n):
        p = c[i] - 1
        t[i] = Sx[p] if 0 <= p < M else -1
    tot = 0.0
    m = 0
    for i in range(n - 3):
        if t[i] >= 0 and t[i + 1] >= 0 and t[i + 2] >= 0 and t[i + 3] >= 0:
            tot += p4[((t[i] * 26 + t[i + 1]) * 26 + t[i + 2]) * 26 + t[i + 3]]
            m += 1
    if m < minwin:
        return np.nan
    return tot / m


@njit(parallel=True, cache=True)
def slide_read(Sx, c, d, wrap, p4, minlen):
    M = Sx.shape[0]
    out = np.full(M, np.nan)
    for s in prange(M):
        buf = np.empty(c.shape[0], np.int64)
        out[s] = _q_read(Sx, c, s, d, wrap, p4, minlen, buf)
    return out


@njit(parallel=True, cache=True)
def proto_batch(C, flat, starts, p4):
    """Nelson's protocol for many ciphers (rows of C) and many samples: (q_drop, q_gap) per sample."""
    R = C.shape[0]
    K = starts.shape[0] - 1
    out = np.full((R, K, 2), np.nan)
    for r in prange(R):
        buf = np.empty(C.shape[1], np.int64)
        for k in range(K):
            Sx = flat[starts[k]:starts[k + 1]]
            out[r, k, 0] = _q_read(Sx, C[r], 0, 1, 0, p4, 20, buf)
            out[r, k, 1] = _q_gap(Sx, C[r], p4, 10)
    return out


def zslide(q):
    f = q[np.isfinite(q)]
    if len(f) < 10:
        return np.nan, -1
    i = int(np.nanargmax(q))
    return float((q[i] - f.mean()) / (f.std() + 1e-12)), i


def q_fixed(Sx, c, s, d, wrap, minlen=MINLEN):
    return _q_read(Sx, c, int(s), int(d), int(wrap), P4, minlen, np.empty(len(c), np.int64))


def decode(Sx, c, s, d, wrap):
    M = len(Sx)
    p = s + d * (np.asarray(c) - 1)
    if wrap:
        p = p % M
    ok = (p >= 0) & (p < M)
    out = np.full(len(c), -1, np.int64)
    out[ok] = Sx[p[ok]]
    return out


# =============================================================================== families
class Family:
    """A set of variants: sliding readings (statistic = M6-style z over all starts) and fixed readings
    (statistic = the decode's mean quadgram). Each variant is standardized against the shuffled null
    (tail-matched, cross-fitted: doi_closure.model_from) and the family statistic is the maximum."""

    def __init__(self, name, streams, sliding, fixed):
        self.name, self.streams, self.sliding, self.fixed = name, streams, sliding, fixed
        self.labels = [f"slide:{st}:{'fw' if d == 1 else 'bw'}:{'wrap' if w else 'nowrap'}" for st, d, w in sliding] + \
                      [lab for lab, *_ in fixed]

    def stats(self, c, detail=False):
        c = np.asarray(c, np.int64)
        minlen = max(MINLEN, int(math.ceil(MINFRAC * len(c))))
        vals, info = [], []
        for st, d, w in self.sliding:
            q = slide_read(self.streams[st], c, d, w, P4, minlen)
            z, i = zslide(q)
            vals.append(z)
            info.append({"start0": i, "raw": float(q[i]) if i >= 0 else None})
        for lab, st, s, d, w in self.fixed:
            v = q_fixed(self.streams[st], c, s, d, w)
            vals.append(v)
            info.append({"start0": s, "raw": None if np.isnan(v) else float(v)})
        vals = np.array(vals, float)
        return (vals, info) if detail else vals

    def reading_of(self, j):
        if j < len(self.sliding):
            return self.sliding[j]
        _, st, s, d, w = self.fixed[j - len(self.sliding)]
        return st, d, w


def h245_family(P):
    st = {"rw": P["report_words"], "rl": P["report_letters"], "nel": P["nelson289"]}
    sliding = [(s, d, w) for s in ("rw", "rl") for d in (1, -1) for w in (1, 0)]
    fixed = []
    M = len(st["rw"])
    for r in range(-5, 6):
        fixed.append((f"rot:cyclic:fw:{r:+d}", "rw", r % M, 1, 1))
    for r in range(-5, 6):
        fixed.append((f"rot:cyclic:bw:{r:+d}", "rw", r % M, -1, 1))
    for r in range(-5, 6):
        fixed.append((f"rot:sample289:fw:{r:+d}", "nel", r, 1, 0))
    return Family("H245", st, sliding, fixed)


H246_NEW_SLIDING = [("hart", 1, 1), ("hart", 1, 0), ("hart", -1, 1), ("hart", -1, 0),
                    ("beale", 1, 0), ("beale", -1, 1), ("beale", -1, 0),
                    ("plain", 1, 0), ("plain", -1, 1), ("plain", -1, 0),
                    ("letters", 1, 1), ("letters", 1, 0), ("letters", -1, 1), ("letters", -1, 0)]


def nelson_restarts(P):
    """(label, stream, start0) for Nelson's restart words in each numbering, and the letter stream."""
    lp = P["doi_letter_pos"]
    pp = P["doi_plain_pos"]
    return [("hart:994", "hart", 993), ("hart:822", "hart", 821), ("beale:983", "beale", 982),
            ("beale:811", "beale", 810), (f"plain:{pp['sexes']}", "plain", pp["sexes"] - 1),
            (f"plain:{pp['fundamentally']}", "plain", pp["fundamentally"] - 1),
            ("letters:sexes", "letters", lp["sexes"]), ("letters:fundamentally", "letters", lp["fundamentally"])]


def h246_family(P):
    st = {k: P["doi_" + k] for k in ("beale", "plain", "hart", "letters")}
    fixed = []
    for lab, s_name, s0 in nelson_restarts(P):
        for d in (1, -1):
            for w in (1, 0):
                for sh in (-1, 0, 1):
                    fixed.append((f"nelson:{lab}:{'fw' if d == 1 else 'bw'}:{'wrap' if w else 'nowrap'}:shift{sh:+d}",
                                  s_name, s0 + sh, d, w))
    return Family("H246", st, H246_NEW_SLIDING, fixed)


# =============================================================================== B2-like encoder
def letters_by_n(Sx, s, d, wrap, nmax):
    M = len(Sx)
    p = s + d * np.arange(nmax)
    if wrap:
        p = p % M
    ok = (p >= 0) & (p < M)
    out = np.full(nmax, -1, np.int64)
    out[ok] = Sx[p[ok]]
    return out


def enc_tables(lets, gamma):
    tabs = {}
    for L in range(26):
        nums = np.nonzero(lets == L)[0] + 1
        if len(nums):
            cw = np.cumsum(np.exp(-gamma * np.arange(len(nums))))
            tabs[L] = (nums, cw / cw[-1])
    return tabs


def encode(pt, tabs, rng, err=ERR):
    out = np.empty(len(pt), np.int64)
    keys = np.array(sorted(tabs))
    u = rng.random(len(pt))
    for L in np.unique(pt):
        m = pt == L
        LL = int(L) if int(L) in tabs else int(keys[np.argmin(np.abs(keys - L))])
        nums, cw = tabs[LL]
        out[m] = nums[np.minimum(np.searchsorted(cw, u[m]), len(nums) - 1)]
    flip = rng.random(len(out)) < err
    out[flip] = np.maximum(1, out[flip] + rng.choice([-1, 1], int(flip.sum())))
    return out


# =============================================================================== prep
def prep():
    OUT.mkdir(parents=True, exist_ok=True)
    rep = report_text()
    rw_words = tokenize(rep)
    rw = initials(rw_words)
    rl = letters_of(" ".join(rw_words))
    nel = np.array([ord(ch.lower()) - 97 if ch != "?" else -1 for ch in NELSON_289], np.int64)
    nel_cmp = np.where(nel == ord("u") - 97, -2, nel)   # Nelson's U/V glyph
    assert len(nel) == 289
    al = align_nelson(nel, rw, rw_words)
    doi = doi_streams()
    samples = message_samples() + spy_samples() + henry_samples() + scott_samples()
    # N2: Nelson's own 289 initials, and the report as printed in Cabell (first 289 words)
    samples.append({"name": "N2 Jefferson report, Nelson's 289 initials (Attachment IV)", "group": "N2",
                    "init": nel, "cont": np.resize(rw, 4000), "L": 289, "copy": "Nelson 1970 Att. IV p. 19"})
    samples.append({"name": "N2 Jefferson report, first 289 words (Cabell 1856)", "group": "N2",
                    "init": rw[:289], "cont": np.resize(rw, 4000), "L": 289, "copy": "IA earlyhistoryofun00cabe"})
    # N11: Nelson's 300-unit recounts of the DoI (Hart's numbering) from 994 and 822, word and letter counts,
    # forwards and backwards, shifted -1, 0, +1
    lp = doi["letter_pos"]
    for lab, key, s0 in (("words from 994 'sexes'", "hart", 993), ("words from 822 'fundamentally'", "hart", 821),
                         ("letters from 'sexes'", "letters", lp["sexes"])):
        for d in (1, -1):
            for sh in (-1, 0, 1):
                cont = letters_by_n(doi[key], s0 + sh, d, 1, 4000)
                samples.append({"name": f"N11 DoI (Hart), {lab}, {'forwards' if d == 1 else 'backwards'}, shift {sh:+d}",
                                "group": "N11", "init": cont[:300], "cont": cont, "L": 300,
                                "copy": "data/sources/wikisource.json (1885 pamphlet text), Hart's numbering"})
    flat, starts, conts, cstarts, meta = [], [0], [], [0], []
    for smp in samples:
        if "init" not in smp:
            w = smp.pop("words")
            ini = initials(w)
            smp["init"] = ini[:smp["L"]]
            smp["cont"] = ini[:20000]
            smp["first_words"] = " ".join(w[:12])
            smp["n_words_available"] = int(len(ini))
        smp["L"] = int(len(smp["init"]))
        flat.append(smp["init"])
        starts.append(starts[-1] + len(smp["init"]))
        conts.append(smp["cont"])
        cstarts.append(cstarts[-1] + len(smp["cont"]))
        meta.append({k: v for k, v in smp.items() if k not in ("init", "cont")})
    np.savez_compressed(OUT / "streams.npz", report_words=rw, report_letters=rl, nelson289=nel, nelson_cmp=nel_cmp,
                        doi_beale=doi["beale"], doi_plain=doi["plain"], doi_hart=doi["hart"],
                        doi_letters=doi["letters"], samp_flat=np.concatenate(flat), samp_starts=np.array(starts),
                        cont_flat=np.concatenate(conts), cont_starts=np.array(cstarts))
    prepj = {"report": {"n_words": int(len(rw)), "n_letters": int(len(rl)), "first_words": " ".join(rw_words[:30]),
                        "last_words": " ".join(rw_words[-12:]),
                        "words_287_289": rw_words[284:289], "source": "IA earlyhistoryofun00cabe, Appendix no. III"},
             "attachment_iv_alignment": al,
             "doi": {"n_beale": int(len(doi["beale"])), "n_plain": int(len(doi["plain"])), "n_hart": int(len(doi["hart"])),
                     "n_letters": int(len(doi["letters"])), "letter_pos": doi["letter_pos"], "plain_pos": doi["plain_pos"],
                     "hart_check": "818 valuable, 822 fundamentally, 994 sexes, 159 foundation, 195 for, 210 disposed, "
                                   "496 elected, 520 exposed, 549 naturalization, 616 new: all match"},
             "samples": meta}
    (OUT / "prep.json").write_text(json.dumps(prepj, indent=1))
    log(f"prep: report {len(rw)} words / {len(rl)} letters; {len(samples)} protocol samples; "
        f"Attachment IV agreement {al['agree']}/{al['n_nelson']}")


def align_nelson(nel, rw, rw_words):
    """Needleman-Wunsch of Nelson's 289 initials against the report's initials (U/V glyph matches u or v;
    '?' matches anything). Gap 1, mismatch 1."""
    a = nel
    b = rw[:330]
    n, m = len(a), len(b)

    def eq(x, y):
        if x == -1:
            return True
        if x == 20:   # Nelson's U/V glyph
            return y in (20, 21)
        return x == y
    D = np.zeros((n + 1, m + 1), np.int64)
    D[:, 0] = np.arange(n + 1)
    D[0, :] = np.arange(m + 1)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            D[i, j] = min(D[i - 1, j - 1] + (0 if eq(a[i - 1], b[j - 1]) else 1), D[i - 1, j] + 1, D[i, j - 1] + 1)
    # free end gap on the report side: best j for full a
    j = int(np.argmin(D[n, :]))
    i = n
    ops = []
    while i > 0 or j > 0:
        if i > 0 and j > 0 and D[i, j] == D[i - 1, j - 1] + (0 if eq(a[i - 1], b[j - 1]) else 1):
            ops.append(("m" if eq(a[i - 1], b[j - 1]) else "x", i - 1, j - 1))
            i, j = i - 1, j - 1
        elif i > 0 and D[i, j] == D[i - 1, j] + 1:
            ops.append(("n", i - 1, None))   # Nelson has a unit the Cabell text lacks
            i -= 1
        else:
            ops.append(("r", None, j - 1))   # the Cabell text has a word Nelson lacks
            j -= 1
    ops.reverse()
    agree = sum(1 for o in ops if o[0] == "m")
    diffs = []
    for k, (op, i, j) in enumerate(ops):
        if op == "m":
            continue
        ctx_j = j if j is not None else next((o[2] for o in ops[k:] if o[2] is not None), None)
        diffs.append({"kind": {"x": "different letter", "n": "unit in Nelson, not in Cabell",
                               "r": "word in Cabell, not in Nelson"}[op],
                      "nelson_pos": None if i is None else i + 1,
                      "nelson": None if i is None else NELSON_289[i],
                      "cabell_word_pos": None if j is None else j + 1,
                      "cabell_word": None if j is None else rw_words[j],
                      "context": " ".join(rw_words[max(0, (ctx_j or 0) - 3):(ctx_j or 0) + 3])})
    last_j = max(o[2] for o in ops if o[2] is not None)
    return {"n_nelson": int(n), "agree": int(agree), "n_cabell_words_spanned": int(last_j + 1),
            "nelson_289_ends_at_cabell_word": rw_words[last_j], "differences": diffs,
            "note": "U/V share one glyph in Nelson's hand; '?' = illegible (counted as agreeing only if aligned)"}


def load_prep():
    P = dict(np.load(OUT / "streams.npz"))
    pj = json.loads((OUT / "prep.json").read_text())
    P["doi_letter_pos"] = pj["doi"]["letter_pos"]
    P["doi_plain_pos"] = pj["doi"]["plain_pos"]
    P["samples"] = pj["samples"]
    return P, pj


# =============================================================================== nulls
def null_path(fam, tgt):
    return OUT / f"null_{fam}_{tgt}.npy"


def run_null_cd(fam_name, F, tgt, c, chunk=50):
    path = null_path(fam_name, tgt)
    n = N_NULL[fam_name[-1] if fam_name in ("C", "D") else fam_name]
    X = np.load(path) if path.exists() else np.empty((0, len(F.labels)))
    while len(X) < n:
        t0 = time.time()
        rows = []
        for k in range(len(X), min(n, len(X) + chunk)):
            rng = np.random.default_rng(seed("null", fam_name, tgt, k))
            rows.append(F.stats(rng.permutation(c)))
        X = np.vstack([X, np.array(rows)])
        np.save(path, X)
        log(f"null {fam_name} {tgt}: {len(X)}/{n} rows ({time.time() - t0:.1f}s for {len(rows)})")
    return X


def proto_arrays(P):
    return P["samp_flat"], P["samp_starts"]


def run_null_b(P, tgt, c):
    path = null_path("B", tgt)
    if path.exists() and len(np.load(path)) >= N_NULL["B"]:
        return np.load(path)
    rng = np.random.default_rng(seed("null", "B", tgt))
    C = np.array([rng.permutation(c) for _ in range(N_NULL["B"])], np.int64)
    flat, starts = proto_arrays(P)
    X = proto_batch(C, flat, starts, P4).reshape(len(C), -1)
    np.save(path, X)
    log(f"null B {tgt}: {len(X)} rows")
    return X


def cmd_null():
    P, _ = load_prep()
    T = targets()
    F5, F6 = h245_family(P), h246_family(P)
    for tgt in TARGETS:
        run_null_b(P, tgt, T[tgt])
    for tgt in TARGETS:
        run_null_cd("C", F5, tgt, T[tgt])
        run_null_cd("D", F6, tgt, T[tgt])


# =============================================================================== controls
def ctrl_path(fam, tgt):
    return OUT / f"ctrl_{fam}_{tgt}.json"


def plant_groups_c(P, F):
    g = [(f"slide:{st}:{'fw' if d == 1 else 'bw'}:{'wrap' if w else 'nowrap'}", st, d, w) for st, d, w in F.sliding]
    g += [("rot:cyclic:fw", "rw", 1, 1), ("rot:cyclic:bw", "rw", -1, 1)]
    return g


def plant_groups_d(P, F):
    g = [(f"slide:{st}:{'fw' if d == 1 else 'bw'}:{'wrap' if w else 'nowrap'}", st, d, w) for st, d, w in F.sliding]
    g += [("nelson_restart", None, None, None)]
    return g


def draw_start(rng, M, d, w, room):
    if w:
        return int(rng.integers(0, M))
    if d == 1:
        return int(rng.integers(0, max(1, M - room)))
    return int(rng.integers(min(room, M - 1), M))


def run_ctrl_cd(fam_name, F, P, tgt, c):
    path = ctrl_path(fam_name, tgt)
    done = json.loads(path.read_text()) if path.exists() else []
    groups = plant_groups_c(P, F) if fam_name == "C" else plant_groups_d(P, F)
    nmax = int(c.max())
    n = len(c)
    restarts = nelson_restarts(P) if fam_name == "D" else None
    t0 = time.time()
    for k in range(len(done), R_CTRL_CD):
        rng = np.random.default_rng(seed("ctrl", fam_name, tgt, k))
        gname, st, d, w = groups[k % len(groups)]
        if gname == "nelson_restart":
            lab, st, s = restarts[int(rng.integers(0, len(restarts)))]
            d, w = int(rng.choice([1, -1])), int(rng.integers(0, 2))
        elif gname.startswith("rot:"):
            r = int(rng.integers(-5, 6))
            s = r % len(F.streams[st])
        else:
            room = 300 if st != "letters" and st != "rl" else 1500
            s = draw_start(rng, len(F.streams[st]), d, w, room)
        lets = letters_by_n(F.streams[st], s, d, w, nmax)
        pt = DC.plaintext(rng, n)
        cip = encode(pt, enc_tables(lets, GAMMA), rng)
        vals = F.stats(cip)
        cip10 = cip.copy()
        rep = rng.random(n) < 0.10
        cip10[rep] = rng.choice(c, int(rep.sum()))
        vals10 = F.stats(cip10)
        dec = decode(F.streams[st], cip, s, d, w)
        ok = dec >= 0
        done.append({"k": k, "group": gname, "stream": st, "start0": int(s), "d": int(d), "wrap": int(w),
                     "vals": [None if np.isnan(v) else float(v) for v in vals],
                     "vals10": [None if np.isnan(v) else float(v) for v in vals10],
                     "acc": float((dec[ok] == pt[ok]).mean()) if ok.any() else None,
                     "defined": float(ok.mean())})
        if (k + 1) % 20 == 0 or k + 1 == R_CTRL_CD:
            path.write_text(json.dumps(done))
            log(f"ctrl {fam_name} {tgt}: {k + 1}/{R_CTRL_CD} ({time.time() - t0:.0f}s)")
    path.write_text(json.dumps(done))
    return done


def matched_gamma(cont, L, nmax, share_target, n, rng):
    grid = [0.005, 0.01, 0.02, 0.03, 0.05, 0.08, 0.12, 0.17, 0.25, 0.4, 0.6]
    lets = cont[:nmax] if len(cont) >= nmax else np.resize(cont, nmax)
    best = None
    for g in grid:
        tabs = enc_tables(lets, g)
        sh = np.mean([(encode(DC.plaintext(rng, n), tabs, rng) <= L).mean() for _ in range(8)])
        if best is None or abs(sh - share_target) < best[1]:
            best = (g, abs(sh - share_target), sh)
    return best[0], float(best[2])


def run_ctrl_b(P, tgt, c):
    path = ctrl_path("B", tgt)
    if path.exists():
        return json.loads(path.read_text())
    flat, starts = proto_arrays(P)
    cf, cs = P["cont_flat"], P["cont_starts"]
    nmax, n = int(c.max()), len(c)
    out = {"per_sample": []}
    t0 = time.time()
    for k, smp in enumerate(P["samples"]):
        cont = cf[cs[k]:cs[k + 1]]
        L = smp["L"]
        lets = cont[:nmax] if len(cont) >= nmax else np.concatenate([cont, np.full(nmax - len(cont), -1)])
        rng = np.random.default_rng(seed("ctrlB", tgt, k))
        share_real = float((c <= L).mean())
        gm, gm_share = matched_gamma(lets, L, nmax, share_real, n, rng)
        rec = {"k": k, "name": smp["name"], "L": L, "share_real": share_real, "gamma_matched": gm,
               "share_matched": gm_share}
        for enc_name, g in (("b2like", GAMMA), ("matched", gm)):
            tabs = enc_tables(lets, g)
            C, A = [], []
            for _ in range(R_CTRL_B):
                pt = DC.plaintext(rng, n)
                cip = encode(pt, tabs, rng)
                C.append(cip)
                ok = cip <= L
                A.append([float(ok.mean()), float((cont[cip[ok] - 1] == pt[ok]).mean()) if ok.any() else 0.0])
            X = proto_batch(np.array(C, np.int64), flat, starts, P4).reshape(R_CTRL_B, -1)
            rec[enc_name] = {"X": [[None if np.isnan(v) else float(v) for v in row] for row in X],
                             "share_defined": float(np.mean([a[0] for a in A])),
                             "acc_defined": float(np.mean([a[1] for a in A]))}
        # what one start cannot see: the true key starts k units after Nelson's first word
        rec["offset"] = {}
        for off in (1, 2, 5, 20):
            lk = cont[off:off + nmax]
            lk = lk if len(lk) >= nmax else np.concatenate([lk, np.full(nmax - len(lk), -1)])
            tabs = enc_tables(lk, GAMMA)
            acc = []
            for _ in range(R_OFFSET):
                pt = DC.plaintext(rng, n)
                cip = encode(pt, tabs, rng)
                ok = cip <= L
                acc.append(float((cont[cip[ok] - 1] == pt[ok]).mean()) if ok.any() else 0.0)
            # share of letters Nelson's decode gets right when the true key starts `off` units later
            rec["offset"][str(off)] = float(np.mean(acc))
        out["per_sample"].append(rec)
    path.write_text(json.dumps(out))
    log(f"ctrl B {tgt}: {len(P['samples'])} samples x 2 encoders x {R_CTRL_B} ({time.time() - t0:.0f}s)")
    return out


# ------------------------------------------------------------------------------- vowel statistic (Nelson's)
def vowel_share(dec):
    d = dec[dec >= 0]
    return float(np.isin(d, VOWELS).mean()) if len(d) else np.nan


def english_vowel_band(k, rng, reps=4000):
    v = [np.isin(DC.plaintext(rng, k), VOWELS).mean() for _ in range(reps)]
    return float(np.quantile(v, 0.025)), float(np.quantile(v, 0.975))


def vowel_null():
    """How often does a rotation of an unrelated 289-word sample give B1 or B3 an English-like vowel share?
    Samples: random 289-word windows of the 13 project corpus books (data/corpus/gutenberg)."""
    path = OUT / "vowel_null.json"
    if path.exists():
        return json.loads(path.read_text())
    T = targets()
    rng = np.random.default_rng(seed("vowel"))
    books = []
    for f in sorted((ROOT / "data/corpus/gutenberg").glob("pg*.txt")):
        W = initials(tokenize(strip_gutenberg(f.read_text(errors="ignore"))))
        if len(W) >= 5000:
            books.append(W)
    bands = {}
    res = {}
    for tgt in ("B1", "B3"):
        c = T[tgt]
        hits = {r: [] for r in (-1, 0, 1)}
        shares = {r: [] for r in (-1, 0, 1)}
        for _ in range(2000):
            W = books[int(rng.integers(0, len(books)))]
            s = int(rng.integers(5, len(W) - 300))
            for r in (-1, 0, 1):
                samp = W[s + r:s + r + 289]
                dec = decode(samp, c, 0, 1, 0)
                k = int((dec >= 0).sum())
                if k not in bands:
                    bands[k] = english_vowel_band(k, np.random.default_rng(seed("band", k)), 1500)
                v = vowel_share(dec)
                shares[r].append(v)
                hits[r].append(bands[k][0] <= v <= bands[k][1])
        h = {r: np.array(hits[r]) for r in hits}
        res[tgt] = {"p_english_like_single": float(h[0].mean()),
                    "p_either_rotation_pm1": float((h[-1] | h[1]).mean()),
                    "p_both_rotations_pm1": float((h[-1] & h[1]).mean()),
                    "vowel_share_mean": float(np.nanmean(shares[0])), "vowel_share_sd": float(np.nanstd(shares[0]))}
    res["n_windows"] = 2000
    res["band_rule"] = "English-like = vowel share (a e i o u) inside the central 95% of English letter samples of the same size"
    res["english_vowel_share_mean"] = float(np.mean([np.isin(DC.plaintext(rng, 300), VOWELS).mean() for _ in range(2000)]))
    path.write_text(json.dumps(res, indent=1))
    log(f"vowel null: {json.dumps(res)}")
    return res


def vowel_joint():
    """POST HOC (added after the real pass, 2026-12-05; a description of Nelson's impression, not a band test):
    the real decodes with Nelson's 289 units rotated -1 gave an English-like vowel share for B1 and B3 together.
    How often does one rotation (-1 or +1) of an unrelated 289-word window do that for both ciphers at once?"""
    path = OUT / "vowel_joint_posthoc.json"
    if path.exists():
        return json.loads(path.read_text())
    T = targets()
    rng = np.random.default_rng(seed("vowel_joint"))
    books = []
    for f in sorted((ROOT / "data/corpus/gutenberg").glob("pg*.txt")):
        W = initials(tokenize(strip_gutenberg(f.read_text(errors="ignore"))))
        if len(W) >= 5000:
            books.append(W)
    bands = {}
    both = {-1: [], 1: []}
    for _ in range(4000):
        W = books[int(rng.integers(0, len(books)))]
        st = int(rng.integers(5, len(W) - 300))
        for r in (-1, 1):
            ok = []
            for tgt in ("B1", "B3"):
                dec = decode(W[st + r:st + r + 289], T[tgt], 0, 1, 0)
                k = int((dec >= 0).sum())
                if k not in bands:
                    bands[k] = english_vowel_band(k, np.random.default_rng(seed("band", k)), 1500)
                ok.append(bands[k][0] <= vowel_share(dec) <= bands[k][1])
            both[r].append(ok[0] and ok[1])
    b = {r: np.array(v) for r, v in both.items()}
    res = {"n_windows": 4000, "p_both_ciphers_at_rotation_minus1": float(b[-1].mean()),
           "p_both_ciphers_at_one_of_pm1": float((b[-1] | b[1]).mean()), "status": "post hoc"}
    path.write_text(json.dumps(res, indent=1))
    log(f"vowel joint (post hoc): {res}")
    return res


def cmd_ctrl():
    P, _ = load_prep()
    T = targets()
    F5, F6 = h245_family(P), h246_family(P)
    vowel_null()
    for tgt in TARGETS:
        run_ctrl_b(P, tgt, T[tgt])
    for tgt in TARGETS:
        run_ctrl_cd("C", F5, P, tgt, T[tgt])
        run_ctrl_cd("D", F6, P, tgt, T[tgt])


# =============================================================================== H244 held-text power
H244_TEXTS = [("pg", 10893, "N1 Messages, Jefferson (Richardson)"), ("pg", 10895, "N1 Messages, Madison"),
              ("pg", 10919, "N1 Messages, Monroe"), ("ia", "earlyhistoryofun00cabe", "N2 Cabell 1856 (Jefferson's reports)"),
              ("ia", "lettersbritishs00wirtgoog", "N4 British Spy, 5th ed. (Lucas)"),
              ("ia", "lettersbritishs04wirtgoog", "N4 British Spy, 3rd ed. (Richmond)"),
              ("ia", "sketchesoflifechara00wirt", "N5 Patrick Henry, 1817"),
              ("ia", "sketchesoflifech00wirt3", "N5 Patrick Henry, 3rd ed. 1818"),
              ("ia", "sketcheslifeand07wirtgoog", "N5 Patrick Henry, later copy"),
              ("pg", 3011, "N8 Lady of the Lake"), ("pg", 28287, "N8 Lady of the Lake (2nd copy)"),
              ("pg", 82, "N9 Ivanhoe"), ("pg", 8419, "N12 Lewis and Clark, journals"),
              ("pg", 16565, "N12 Lewis and Clark, 1814 History"), ("pg", 52663, "N14 American Journal of Science vol. 1 (Silliman's, 1818)"),
              ("pg", 3743, "N15 Paine, Age of Reason"), ("pg", 147, "N15 Paine, Common Sense"),
              ("pg", 20, "N16 Paradise Lost"), ("pg", 26, "N16 Paradise Lost (2nd copy)")]


def h244_words(kind, ident):
    if kind == "pg":
        try:
            txt = strip_gutenberg(pg_text(ident))
        except KeyError:
            return None
    else:
        txt = clean_djvu(ia_lines(ident))
    return initials(tokenize(txt))


def cmd_h244():
    path = OUT / "h244_power.json"
    res = json.loads(path.read_text()) if path.exists() else {}
    T = targets()
    for kind, ident, label in H244_TEXTS:
        key = f"{kind}:{ident}"
        if key in res:
            continue
        W = h244_words(kind, ident)
        if W is None:
            res[key] = {"label": label, "status": "not readable from the local copy"}
            continue
        rec = {"label": label, "n_words": int(len(W))}
        t0 = time.time()
        for tgt in ("B3", "B1", "B1p2"):
            c = T[tgt]
            nmax, n = int(c.max()), len(c)
            zs, hit_start = [], []
            for k in range(R_H244):
                rng = np.random.default_rng(seed("h244", key, tgt, k))
                s = int(rng.integers(0, len(W) - nmax))
                lets = W[s:s + nmax]
                pt = DC.plaintext(rng, n)
                cip = encode(pt, enc_tables(lets, GAMMA), rng)
                rep = rng.random(n) < 0.10
                cip[rep] = rng.choice(c, int(rep.sum()))
                q = slide_scores(W, cip, P4)
                b = int(np.argmax(q))
                zs.append(float((q[b] - q.mean()) / (q.std() + 1e-12)))
                hit_start.append(b == s)
            zs = np.array(zs)
            rec[tgt] = {"z": [round(z, 2) for z in zs], "power": float((zs >= Z_A1).mean()),
                        "correct_start": float(np.mean(hit_start))}
        res[key] = rec
        path.write_text(json.dumps(res, indent=1))
        log(f"h244 {label}: " + ", ".join(f"{t} {rec[t]['power']:.2f}" for t in ('B3', 'B1', 'B1p2')) +
            f" ({time.time() - t0:.0f}s)")
    return res


# =============================================================================== freeze
def wilson(k, n, z=2.576):
    if n == 0:
        return (None, None)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (round(max(0, c - h), 3), round(min(1, c + h), 3))


def band(p):
    return "closed" if p >= 0.8 else ("evidence against" if p >= 0.5 else "too weak to decide")


def calib_cd(fam_name, F, tgt):
    X = np.load(null_path(fam_name, tgt))
    med, sc, Tn = DC.model_from(X)
    thr = float(np.quantile(Tn, 1 - ALPHA))
    ctrl = json.loads(ctrl_path(fam_name, tgt).read_text())
    V = np.array([[np.nan if v is None else v for v in r["vals"]] for r in ctrl], float)
    Z = DC.standardise(V, med, sc)
    Tc = Z.max(1)
    best = Z.argmax(1)
    found = Tc >= thr
    correct = []
    for r, b in zip(ctrl, best):
        st, d, w = F.reading_of(int(b))
        # the right kind of reading: same direction, and word counts vs letter counts (the DoI numberings and the
        # report's two word streams nearly coincide, and wrap/no-wrap agree wherever both are defined)
        kind = lambda x: "letters" if x in ("letters", "rl") else "words"  # noqa: E731
        correct.append(d == r["d"] and kind(st) == kind(r["stream"]))
    correct = np.array(correct) & found
    groups = {}
    for r, f, cc, t in zip(ctrl, found, correct, Tc):
        g = groups.setdefault(r["group"], {"n": 0, "found": 0, "correct": 0, "T": []})
        g["n"] += 1
        g["found"] += int(f)
        g["correct"] += int(cc)
        g["T"].append(float(t))
    for g in groups.values():
        g["power"] = round(g["found"] / g["n"], 3)
        g["T_median"] = round(float(np.median(g["T"])), 2)
        del g["T"]
    V10 = np.array([[np.nan if v is None else v for v in r["vals10"]] for r in ctrl], float)
    T10 = DC.standardise(V10, med, sc).max(1)
    n = len(ctrl)
    return {"n_null": int(len(X)),
            "power_10pct_replaced": round(float((T10 >= thr).mean()), 3),
            "T_median": round(float(np.median(Tc)), 2), "T_median_10pct": round(float(np.median(T10)), 2), "n_variants": len(F.labels), "n_variants_scorable": int(np.isfinite(med).sum()),
            "threshold_T": round(thr, 4), "thr95": round(float(np.quantile(Tn, 0.95)), 4),
            "T_null_mean": round(float(Tn.mean()), 3), "T_null_max": round(float(Tn.max()), 3),
            "n_ctrl": n, "power": round(float(found.mean()), 3), "power_ci99": wilson(int(found.sum()), n),
            "power_correct_reading": round(float(correct.mean()), 3),
            "power_alpha0.05": round(float((Tc >= np.quantile(Tn, 0.95)).mean()), 3),
            "plant_accuracy_median": round(float(np.median([r["acc"] for r in ctrl if r["acc"] is not None])), 3),
            "by_group": groups, "band_if_null": band(float(found.mean()))}


def calib_b(P, tgt):
    X = np.load(null_path("B", tgt))                 # rows x (K*2): (q_drop, q_gap) per sample
    K = len(P["samples"])
    med, sc, Tn = DC.model_from(X)
    thr_family = float(np.quantile(Tn, 1 - ALPHA))
    q99 = np.nanquantile(X, 1 - ALPHA, axis=0)       # per-sample, per-statistic 99th percentile ("by eye")
    ctrl = json.loads(ctrl_path("B", tgt).read_text())
    per = []
    for k, rec in enumerate(ctrl["per_sample"]):
        row = {"name": rec["name"], "L": rec["L"], "share_real": round(rec["share_real"], 3),
               "q99_drop": None if np.isnan(q99[2 * k]) else round(float(q99[2 * k]), 4),
               "q99_gap": None if np.isnan(q99[2 * k + 1]) else round(float(q99[2 * k + 1]), 4),
               "gamma_matched": rec["gamma_matched"]}
        for enc in ("b2like", "matched"):
            V = np.array([[np.nan if v is None else v for v in r] for r in rec[enc]["X"]], float)
            Z = DC.standardise(V, med, sc)
            by_score = Z.max(1) >= thr_family
            own = V[:, 2 * k:2 * k + 2]
            with np.errstate(invalid="ignore"):
                eye = (own[:, 0] >= q99[2 * k]) | (own[:, 1] >= q99[2 * k + 1])
            row[enc] = {"share_defined": round(rec[enc]["share_defined"], 3),
                        "acc_defined": round(rec[enc]["acc_defined"], 3),
                        "power_by_score": round(float(by_score.mean()), 3),
                        "power_by_eye": round(float(eye.mean()), 3),
                        "q_drop_median": None if np.all(np.isnan(own[:, 0])) else round(float(np.nanmedian(own[:, 0])), 3),
                        "q_gap_median": None if np.all(np.isnan(own[:, 1])) else round(float(np.nanmedian(own[:, 1])), 3)}
        row["offset_accuracy"] = {off: round(a, 3) for off, a in rec["offset"].items()}
        per.append(row)
    return {"n_null": int(len(X)), "n_samples": K, "threshold_T_family": round(thr_family, 4),
            "n_ctrl_per_sample_per_encoder": R_CTRL_B, "per_sample": per}


def cmd_freeze():
    P, pj = load_prep()
    F5, F6 = h245_family(P), h246_family(P)
    fr = {"frozen_at": datetime.now().isoformat(timespec="seconds"),
          "rule": "family-wise alpha = 0.01: threshold = 99th percentile of the cross-fitted family maximum over "
                  "order-shuffled ciphers (doi_closure.model_from); band by control power (>= 0.8 closed, "
                  "0.5-0.8 evidence against, < 0.5 too weak to decide); a crossing must then pass A2-A7",
          "settings": {"gamma": GAMMA, "err": ERR, "r_offset": R_OFFSET, "minlen": MINLEN, "minfrac_sliding": MINFRAC, "n_null": N_NULL,
                       "r_ctrl_cd": R_CTRL_CD, "r_ctrl_b": R_CTRL_B, "r_h244": R_H244, "z_a1": Z_A1},
          "H245": {"labels": F5.labels, **{t: calib_cd("C", F5, t) for t in TARGETS}},
          "H246": {"labels": F6.labels, **{t: calib_cd("D", F6, t) for t in TARGETS}},
          "protocol": {t: calib_b(P, t) for t in TARGETS},
          "vowel_null": json.loads((OUT / "vowel_null.json").read_text()),
          "H244": json.loads((OUT / "h244_power.json").read_text())}
    (OUT / "frozen.json").write_text(json.dumps(fr, indent=1))
    log("freeze: " + "; ".join(f"H245 {t} thr {fr['H245'][t]['threshold_T']} power {fr['H245'][t]['power']}"
                               for t in TARGETS) + " | " +
        "; ".join(f"H246 {t} thr {fr['H246'][t]['threshold_T']} power {fr['H246'][t]['power']}" for t in TARGETS))


# =============================================================================== real pass (after the freeze commit)
def cmd_score():
    import subprocess
    fz = OUT / "frozen.json"
    st = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", str(fz)], capture_output=True, text=True)
    lg = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%H %cI", "--", str(fz)], capture_output=True, text=True)
    if st.stdout.strip() or not lg.stdout.strip():
        sys.exit("frozen.json is not committed unchanged; commit the freeze before scoring the real ciphers")
    fr = json.loads(fz.read_text())
    P, pj = load_prep()
    T = targets()
    F5, F6 = h245_family(P), h246_family(P)
    real = {"freeze_commit": lg.stdout.strip(), "scored_at": datetime.now().isoformat(timespec="seconds")}
    for fam_name, F, key in (("C", F5, "H245"), ("D", F6, "H246")):
        real[key] = {}
        for tgt in TARGETS:
            X = np.load(null_path(fam_name, tgt))
            med, sc, Tn = DC.model_from(X)
            vals, info = F.stats(T[tgt], detail=True)
            Z = DC.standardise(vals, med, sc)[0]
            Tr = float(np.nanmax(Z))
            order = np.argsort(-np.where(np.isfinite(Z), Z, -1e9))[:5]
            top = []
            for j in order:
                st_, d, w = F.reading_of(int(j))
                s0 = info[j]["start0"]
                dec = decode(F.streams[st_], T[tgt], s0, d, w) if s0 is not None and s0 >= 0 else np.array([], np.int64)
                top.append({"variant": F.labels[j], "z": round(float(Z[j]), 3), "raw": None if np.isnan(vals[j]) else round(float(vals[j]), 4),
                            "start0": s0, "decode_head": to_str(dec[dec >= 0], 60)})
            fixed = {F.labels[j]: {"z": None if not np.isfinite(Z[j]) else round(float(Z[j]), 3),
                                   "raw": None if np.isnan(vals[j]) else round(float(vals[j]), 4)}
                     for j in range(len(F.sliding), len(F.labels))}
            slide = {F.labels[j]: {"z_std": None if not np.isfinite(Z[j]) else round(float(Z[j]), 3),
                                   "z_starts": None if np.isnan(vals[j]) else round(float(vals[j]), 3),
                                   "best_start0": info[j]["start0"]} for j in range(len(F.sliding))}
            thr = fr[key][tgt]["threshold_T"]
            real[key][tgt] = {"T": round(Tr, 4), "threshold_T": thr, "crosses": bool(Tr >= thr),
                              "p_familywise": round(float((Tn >= Tr).mean()), 4), "top": top,
                              "sliding": slide, "fixed": fixed}
            log(f"real {key} {tgt}: T {Tr:.3f} vs {thr} -> {'CROSSES' if Tr >= thr else 'no'}")
    # protocol on the real ciphers
    flat, starts = proto_arrays(P)
    real["protocol"] = {}
    for tgt in TARGETS:
        X = np.load(null_path("B", tgt))
        med, sc, Tn = DC.model_from(X)
        q99 = np.nanquantile(X, 1 - ALPHA, axis=0)
        R = proto_batch(T[tgt][None, :], flat, starts, P4).reshape(1, -1)
        Z = DC.standardise(R, med, sc)[0]
        rows = []
        for k, smp in enumerate(P["samples"]):
            Sx = flat[starts[k]:starts[k + 1]]
            dec = decode(Sx, T[tgt], 0, 1, 0)
            d = dec[dec >= 0]
            cnt = np.bincount(d, minlength=26) / max(1, len(d))
            top3 = [(chr(97 + i), round(float(cnt[i]), 3)) for i in np.argsort(-cnt)[:3]]
            qd, qg = R[0, 2 * k], R[0, 2 * k + 1]
            rows.append({"name": smp["name"], "L": smp["L"], "share_defined": round(float((T[tgt] <= smp["L"]).mean()), 3),
                         "n_letters": int(len(d)), "t_share": round(float(cnt[19]), 3), "top3": top3,
                         "vowel_share": round(vowel_share(dec), 3) if len(d) else None,
                         "q_drop": None if np.isnan(qd) else round(float(qd), 4),
                         "q_gap": None if np.isnan(qg) else round(float(qg), 4),
                         "above_q99": bool((not np.isnan(qd) and qd >= q99[2 * k]) or (not np.isnan(qg) and qg >= q99[2 * k + 1])),
                         "decode_head": to_str(dec, 60)})
        Tr = float(np.nanmax(Z))
        real["protocol"][tgt] = {"T": round(Tr, 4), "threshold_T_family": fr["protocol"][tgt]["threshold_T_family"],
                                 "crosses": bool(Tr >= fr["protocol"][tgt]["threshold_T_family"]),
                                 "p_familywise": round(float((Tn >= Tr).mean()), 4),
                                 "n_above_q99": int(sum(r["above_q99"] for r in rows)), "samples": rows}
        log(f"real protocol {tgt}: T {Tr:.3f}, {real['protocol'][tgt]['n_above_q99']} samples above their q99")
    # Nelson's vowel impression: B1 and B3 decoded with his 289 initials rotated -1, 0, +1
    nel = P["nelson289"]
    vn = {}
    for tgt in ("B1", "B3"):
        c = T[tgt]
        vn[tgt] = {}
        for r in (-1, 0, 1):
            dec = decode(nel, c, r, 1, 0)
            k = int((dec >= 0).sum())
            lo, hi = english_vowel_band(k, np.random.default_rng(seed("band", k)), 1500)
            v = vowel_share(dec)
            vn[tgt][f"{r:+d}"] = {"n_letters": k, "vowel_share": round(v, 3), "english_band95": [round(lo, 3), round(hi, 3)],
                                  "english_like": bool(lo <= v <= hi), "t_share": round(float((dec[dec >= 0] == 19).mean()), 3),
                                  "decode_head": to_str(dec[dec >= 0], 60)}
    real["vowel_real"] = vn
    (OUT / "real.json").write_text(json.dumps(real, indent=1))
    log("score: done")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "prep":
        prep()
    elif cmd == "null":
        cmd_null()
    elif cmd == "ctrl":
        cmd_ctrl()
    elif cmd == "h244":
        cmd_h244()
    elif cmd == "freeze":
        cmd_freeze()
    elif cmd == "score":
        cmd_score()
    elif cmd == "vowel_joint":
        vowel_joint()
    elif cmd == "report":
        from beale.m831_report import write_report
        write_report()
    elif cmd == "all":
        prep()
        cmd_null()
        cmd_ctrl()
        cmd_h244()
        cmd_freeze()
    else:
        sys.exit(__doc__)
