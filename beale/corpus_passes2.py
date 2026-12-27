"""M8.17 corpus passes II: new reading rules and conventions over the whole local corpus (ledger rows H099, H100,
H102-H109, H232 b).

Every pass is the same machine: a STREAM BUILDER (text -> array of letter codes, one per counted unit), a set of
TARGETS (each an offsets vector: the decode at start s is stream[s + off_i]) and a SCORING TABLE (quadgram log10
probabilities). For every start s the decode's mean quadgram score is computed; per book and test,
z = (best - mean over starts) / sd over starts (gutenberg_scan._stats). This is exactly the original word scan when
stream = word initials, off = c - 1 and table = P4 (`slide_tab` reproduces m6_keysearch.slide_scores bit for bit).

Alphabet. Letters are 0..25; code 26 marks a counted unit that carries no letter (a one-letter word's second
letter, a space or punctuation mark counted as a character). Tables over 27 symbols give a unit without a letter
the expected score of a random letter (English unigram frequencies), the convention of reading_rules.py.

Passes (stream keys in brackets; every test is one stream x one target):
  H103  last letter / second letter of word n                        [last, last_hs, second, second_hs]
  H104  counting backwards, W[s - n + 1] = the reversed stream         [rev, rev_hs]
  H105  initial of sentence / paragraph n; of line n in verse-like books [sent, para, line]
  H106  letter count with spaces / punctuation / digits and & / ae-oe as one letter / all printed characters
        (with and without spaces)                                    [c_sp, c_punct, c_digamp, c_ae1, c_print, c_print_sp]
  H107  apostrophe forms as two words (all apostrophes / contractions and elisions only); headings and notes skipped
                                                                     [apos, apos_hs, contr, contr_hs, nohead, nohead_hs]
  H108  B3 in segments with different keys: prefixes B3[:k] and suffixes B3[k:] for k = 618*j/12 (j = 2..10, which
        includes the halves and thirds) and the middle third        [w, wh] x 19 segments
  H109  whole B1 and B1 numbers <= 1312 with hyphenated words as two  [wh]
  H232b relative addressing: position_i = start + sum of the first i numbers (or of n - 1, counting the current word),
        wrapping round within the book                              [w, wh], wrap
  H102  non-English plaintext keyed to a book in the same language (es fr de it nl la; quadgram tables of
        other_languages.py, trained on pg-en books tagged with that one language)   [w, wh], language tables
Targets: B3 and B1 part 2 (B1[206:]) unless stated.

Thresholds (pre-registered here, before any real cipher is scored on these streams): for each ledger row the
family is every test x every book x every start of the full coverage. The null is the same scan with the target's
numbers shuffled (same numbers, no order). Per-start z exceedances above Z0 = 4 in the null sample are fitted with an
exponential tail; the threshold is the z at which the fitted tail expects 0.01 false alarms over the whole family's
projected starts, and never below the scans' standing 7.0. (`calibrate null`, then `thresholds`.)

Controls: a key planted in a real host under the pass's own rule (B2's plaintext or an English passage; numbers
drawn like the target's), 0% and 10% of numbers replaced at random; found = best start of the host is the true
start and z >= the row's threshold. (`calibrate control`.)

Running. Phase 1 (CPU, NUMBA_NUM_THREADS=2, one process): `calibrate` on a few hundred books. The full-corpus
passes run on the GPU (beale/cp2_gpu.py) once the M8.15 backend's parity gate has passed:
    .venv/bin/python -I beale/corpus_passes2.py calibrate [null|control|all]
    .venv/bin/python -I beale/corpus_passes2.py thresholds
    .venv/bin/python -I beale/corpus_passes2.py run --rows H103,... --backend gpu   (outside the command sandbox)
    .venv/bin/python -I beale/corpus_passes2.py report
Files read from data/raw/gutenberg_mirror/ are untrusted data and are only ever read (`-I`).
"""
import argparse
import json
import os
import re
import sys
import time
import unicodedata
from pathlib import Path

import numpy as np
from numba import njit, prange

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.gutenberg_scan import TARGETS, _stats  # noqa: E402
from beale.m6_keysearch import P4, WORD_RE, WORD_RE_HSPLIT, _Fold, clean_markup, tokenize, word_initials  # noqa: E402
from beale.ngram import NGram, strip_gutenberg  # noqa: E402

OUT = ROOT / "data/derived/corpus_passes2"
RES_JSON = ROOT / "results/corpus_passes2.json"
RES_MD = ROOT / "results/corpus_passes2.md"
MIRROR_DIR = ROOT / "data/raw/gutenberg_mirror"
A_MISS = 26
Z0 = 4.0
ALPHA = 0.01
Z_FLOOR = 7.0
LANGS = ("es", "fr", "de", "it", "nl", "la")
LANG_NAMES = {"es": "Spanish", "fr": "French", "de": "German", "it": "Italian", "nl": "Dutch", "la": "Latin"}


# ============================================================================================ tables
def _freq26(p1_log10):
    f = np.power(10.0, np.asarray(p1_log10, np.float64))
    return f / f.sum()


def table27(p4, freq):
    """26^4 log10 table -> 27^4: symbol 26 (a unit without a letter) takes the frequency-weighted mean over that
    position (any subset of positions; the weighted means along different axes commute)."""
    X = np.asarray(p4, np.float64).reshape(26, 26, 26, 26)
    for ax in range(4):
        m = np.expand_dims(np.tensordot(X, freq, axes=([ax], [0])), ax)
        X = np.concatenate([X, m], axis=ax)
    return np.ascontiguousarray(X.ravel())


_TABLES = {}


def table(key):
    """'en26' = m6_keysearch.P4; 'en27' = its 27-symbol extension; '<lang>26' = other_languages model."""
    if key not in _TABLES:
        if key == "en26":
            _TABLES[key] = (np.ascontiguousarray(P4, np.float64), 26)
        elif key == "en27":
            _TABLES[key] = (table27(P4, _freq26(NGram.load().p1)), 27)
        elif key[:2] in LANGS and key.endswith("26"):
            from beale.other_languages import lang
            _TABLES[key] = (np.ascontiguousarray(lang(key[:2]).p4, np.float64), 26)
        else:
            raise KeyError(key)
    return _TABLES[key]


# ============================================================================================ kernels (CPU)
@njit(parallel=True, cache=True)
def slide_tab(Sx, off, T, A):
    """Mean table score of the decode Sx[s + off_i] at every start s with s + max(off) < len(Sx).
    With A = 26, T = P4 and off = c - 1 this is m6_keysearch.slide_scores (same summation order)."""
    n = off.shape[0]
    maxo = 0
    for x in off:
        if x > maxo:
            maxo = x
    N = Sx.shape[0] - maxo
    out = np.full(max(N, 1), -9.0)
    if N <= 0:
        return out
    for s in prange(N):
        a = np.int64(Sx[s + off[0]])
        b = np.int64(Sx[s + off[1]])
        c = np.int64(Sx[s + off[2]])
        tot = 0.0
        for i in range(3, n):
            d = np.int64(Sx[s + off[i]])
            tot += T[((a * A + b) * A + c) * A + d]
            a = b
            b = c
            c = d
        out[s] = tot / (n - 3)
    return out


@njit(parallel=True, cache=True)
def slide_tab_wrap(Sx, off, T, A):
    """As slide_tab, but every s in [0, len) is a start and positions wrap round: Sx[(s + off_i) mod len]."""
    L = Sx.shape[0]
    n = off.shape[0]
    out = np.empty(L)
    for s in prange(L):
        a = np.int64(Sx[(s + off[0]) % L])
        b = np.int64(Sx[(s + off[1]) % L])
        c = np.int64(Sx[(s + off[2]) % L])
        tot = 0.0
        for i in range(3, n):
            d = np.int64(Sx[(s + off[i]) % L])
            tot += T[((a * A + b) * A + c) * A + d]
            a = b
            b = c
            c = d
        out[s] = tot / (n - 3)
    return out


def slide(Sx, off, tkey, wrap=False):
    T, A = table(tkey)
    Sx = np.ascontiguousarray(Sx, np.uint8)
    off = np.ascontiguousarray(off, np.int64)
    if wrap:
        return slide_tab_wrap(Sx, off, T, A) if len(Sx) > 0 else None
    if len(Sx) <= int(off.max()):
        return None
    return slide_tab(Sx, off, T, A)


def decode_at(Sx, off, s, wrap=False):
    idx = s + np.asarray(off, np.int64)
    if wrap:
        idx = idx % len(Sx)
    return np.asarray(Sx, np.int64)[idx]


# ============================================================================================ targets / tests
CIPH = {k: np.asarray(v, np.int64) for k, v in TARGETS["quad"].items()}  # B3, B1, B1_in_key, B1_part2
B3 = CIPH["B3"]
SEG_CUTS = tuple(int(round(618 * j / 12)) for j in range(2, 11))  # 103 154 206 258 309 360 412 464 515


def segments():
    seg = {}
    for k in SEG_CUTS:
        seg[f"B3[:{k}]"] = (0, k)
        seg[f"B3[{k}:]"] = (k, 618)
    seg["B3[206:412]"] = (206, 412)
    return seg


def rel_offsets(c, mode):
    c = np.asarray(c, np.int64)
    step = c if mode == "next" else c - 1
    cs = np.cumsum(step)
    return cs - cs[0]


def target_offsets(name):
    """Target name -> (offsets, the numbers themselves). Names: B3, B1_part2, B1, B1_in_key, 'B3[a:b]',
    '<target>:rel_next', '<target>:rel_incl'."""
    if ":rel_" in name:
        base, mode = name.split(":rel_")
        c = CIPH[base]
        return rel_offsets(c, mode), c
    if name.startswith("B3["):
        a, b = segments()[name]
        c = B3[a:b]
        return c - 1, c
    c = CIPH[name]
    return c - 1, c


ROWS = {
    "H103": {"streams": ("last", "last_hs", "second", "second_hs"), "targets": ("B3", "B1_part2"), "table": "en27"},
    "H104": {"streams": ("rev", "rev_hs"), "targets": ("B3", "B1_part2"), "table": "en26"},
    "H105": {"streams": ("sent", "para", "line"), "targets": ("B3", "B1_part2"), "table": "en26"},
    "H106": {"streams": ("c_sp", "c_punct", "c_digamp", "c_ae1", "c_print", "c_print_sp"),
             "targets": ("B3", "B1_part2"), "table": "en27"},
    "H107": {"streams": ("apos", "apos_hs", "contr", "contr_hs", "nohead", "nohead_hs"),
             "targets": ("B3", "B1_part2"), "table": "en26"},
    "H108": {"streams": ("w", "wh"), "targets": tuple(segments()), "table": "en26"},
    "H109": {"streams": ("wh",), "targets": ("B1", "B1_in_key"), "table": "en26"},
    "H232b": {"streams": ("w", "wh"), "targets": ("B3:rel_next", "B3:rel_incl", "B1_part2:rel_next",
                                                  "B1_part2:rel_incl"), "table": "en26", "wrap": True},
    "H102": {"streams": ("w", "wh"), "targets": ("B3", "B1_part2"), "table": "lang26"},
}
# a variant stream identical to this base stream (same targets, same table) was already scanned by the original pass
SAME_AS = {"apos": "w", "contr": "w", "nohead": "w", "apos_hs": "wh", "contr_hs": "wh", "nohead_hs": "wh",
           "c_sp": "L", "c_punct": "L", "c_digamp": "L", "c_ae1": "L", "c_print": "L", "c_print_sp": "L"}


def row_tests(row, lang=None):
    """-> list of (stream, target, tkey, wrap)."""
    r = ROWS[row]
    tkey = f"{lang}26" if r["table"] == "lang26" else r["table"]
    return [(s, t, tkey, bool(r.get("wrap"))) for s in r["streams"] for t in r["targets"]]


# ============================================================================================ stream builders
_F2 = _Fold()
_F2[ord("{")] = "{"


def _codes(s):
    """str of a-z (any case, non-ASCII letters folded as m6_keysearch._Fold does) and '{' (no letter) -> uint8."""
    if not s.isascii():
        s = s.translate(_F2)
    return (np.frombuffer(s.lower().encode("ascii", "replace"), np.uint8) - 97).astype(np.uint8)


_LET = re.compile(r"[^\W\d_]")


def last_letters(toks):
    return _codes("".join(w[-1] for w in toks))


def second_letters(toks):
    return _codes("".join((("".join(_LET.findall(w)))[1:2] or "{") for w in toks))


# --- H105: sentences, paragraphs, verse lines
def _first_letters(units):
    out = []
    for u in units:
        m = _LET.search(u)
        if m:
            out.append(m.group())
    return _codes("".join(out))


def sentence_units(clean):
    from beale.reading_rules import sentences
    return sentences(clean)


_PARA = re.compile(r"\n[ \t]*\n")


def paragraph_units(clean):
    return [p for p in _PARA.split(clean) if p.strip()]


VERSE_CAP = 0.6       # share of capitalized line starts in some window of VERSE_WIN letter-bearing lines
VERSE_SORTED = 0.75   # ... whose line initials are not sorted (indexes, directories: ~0.9)
VERSE_WIN = 975


def verse_lines(clean):
    """-> (letter-bearing non-blank lines, verse-like?) Verse-like: some window of VERSE_WIN consecutive such lines
    has >= VERSE_CAP of them starting with a capital (printed verse; Gutenberg's own wrapping of prose gives
    ~0.15-0.25) and < VERSE_SORTED of adjacent line initials in non-decreasing order (excludes indexes and
    directories, whose entries also start with capitals)."""
    lines, caps, ini = [], [], []
    for ln in clean.split("\n"):
        m = _LET.search(ln)
        if m:
            lines.append(ln)
            g = m.group()
            caps.append(g.isupper())
            ini.append(ord(g.lower()[:1]))  # some capitals lower-case to 2 characters (e.g. U+0130)
    if len(lines) < VERSE_WIN:
        return lines, False
    cs = np.concatenate([[0], np.cumsum(np.array(caps, np.int64))])
    w = (cs[VERSE_WIN:] - cs[:-VERSE_WIN]) / VERSE_WIN
    ini = np.array(ini)
    nd = np.concatenate([[0, 0], np.cumsum(ini[1:] >= ini[:-1])])  # nd[k] = sorted pairs among lines < k
    srt = (nd[VERSE_WIN:] - nd[1:-VERSE_WIN + 1 or None][:len(w)]) / (VERSE_WIN - 1)
    return lines, bool(((w >= VERSE_CAP) & (srt < VERSE_SORTED)).any())


# --- H106: character-count variants
_DROP = set("_*=#|~<>\\^`")
_ZW = {"­", "​", "‌", "‍", "﻿", "⁠"}


class _CharClass(dict):
    """str.translate table: letter -> its folded a-z letter(s) (as letter_scan.letter_stream), aE/oE -> \\x01/\\x02,
    digit -> '0', '&' -> '&', whitespace -> ' ', transcription markup and invisible characters -> '', any other
    punctuation or symbol -> '.'."""
    def __missing__(self, o):
        from beale.letter_scan import _LFOLD
        ch = chr(o)
        if ch in "æÆ":
            v = "\x01"
        elif ch in "œŒ":
            v = "\x02"
        elif ch.isalpha():
            v = ch.lower() if o < 128 else _LFOLD[o]
        elif ch.isspace():
            v = " "
        elif ch.isdigit() or unicodedata.decimal(ch, None) is not None:
            v = "0"
        elif ch == "&":
            v = "&"
        elif ch in _DROP or ch in _ZW:
            v = ""
        elif o < 128:
            v = "." if ch.isprintable() else ""
        else:
            cat = unicodedata.category(ch)
            v = "." if cat[0] in "PS" else ""
        self[o] = v
        return v


_CC = _CharClass()
_DASHES = re.compile(r"-{2,}")
_SPACES = re.compile(r" +")
CHAR_VARIANTS = {  # classes counted as a unit without a letter; ae1 = aE/oE count as one unit
    "L": dict(sp=False, punct=False, dig=False, amp=False, ae1=False),
    "c_sp": dict(sp=True, punct=False, dig=False, amp=False, ae1=False),
    "c_punct": dict(sp=False, punct=True, dig=False, amp=False, ae1=False),
    "c_digamp": dict(sp=False, punct=False, dig=True, amp=True, ae1=False),
    "c_ae1": dict(sp=False, punct=False, dig=False, amp=False, ae1=True),
    "c_print": dict(sp=False, punct=True, dig=True, amp=True, ae1=True),
    "c_print_sp": dict(sp=True, punct=True, dig=True, amp=True, ae1=True),
}


def char_classes(text):
    """Cleaned text (strip_gutenberg + clean_markup, as letter_scan) -> class string over {a-z 0 & space . \\x01 \\x02};
    a run of '-' counts as one dash; a run of whitespace as one space."""
    t = clean_markup(strip_gutenberg(text))
    t = _DASHES.sub("—", t)
    return _SPACES.sub(" ", t.translate(_CC))


def char_stream(cls, variant):
    f = CHAR_VARIANTS[variant]
    x = cls.replace("\x01", "{" if f["ae1"] else "ae").replace("\x02", "{" if f["ae1"] else "oe")
    keep = {" ": f["sp"], ".": f["punct"], "0": f["dig"], "&": f["amp"]}
    table_ = bytes.maketrans(b" .0&", b"{{{{")
    delete = "".join(k for k, v in keep.items() if not v).encode()
    b = x.encode("ascii").translate(table_, delete)
    return (np.frombuffer(b, np.uint8) - 97).astype(np.uint8)


# --- H107: apostrophes, contractions, headings and notes
_L = r"[^\W\d_]"
_APOS_ALL = re.compile(rf"(?<={_L})'(?={_L})")
_LEAD_T = re.compile(rf"(?<!{_L})'([tT])(?=(?:is|was|were|will|would|wixt|ain|other|en|IS|WAS|WERE|WILL|WOULD)\b)")
_NT = re.compile(r"(?<=[nN])'(?=[tT]\b)")
_SUF = re.compile(rf"(?<={_L})'(?=(?:ll|re|ve|m|LL|RE|VE|M)\b)")
_PRON = r"(?:I|you|he|she|it|we|they|who|that|there|here|what|where|how|let|You|He|She|It|We|They|Who|That|There|" \
        r"Here|What|Where|How|Let|YOU|HE|SHE|IT|WE|THEY|WHO|THAT|THERE|HERE|WHAT|WHERE|HOW|LET)"
_PRON_SD = re.compile(rf"(?<!{_L})({_PRON})'(?=[sSdD]\b)")
_PRE = re.compile(rf"(?<!{_L})(o|e|ne|th|O|E|Ne|NE|Th|TH)'(?={_L})")


def split_apostrophes_ref(clean, mode):
    """Reference (slow) form of split_apostrophes; kept for the equivalence check."""
    t = _LEAD_T.sub(r"\1 ", clean)
    if mode == "all":
        return _APOS_ALL.sub(" ", t)
    t = _NT.sub(" ", t)
    t = _SUF.sub(" ", t)
    t = _PRON_SD.sub(r"\1 ", t)
    return _PRE.sub(r"\1 ", t)


_LEAD_WORDS = ("is", "was", "were", "will", "would", "wixt", "ain", "other", "en", "IS", "WAS", "WERE", "WILL", "WOULD")
_PRON_SET = set(_PRON[3:-1].split("|"))
_PRE_SET = {"o", "e", "ne", "th", "O", "E", "Ne", "NE", "Th", "TH"}
_SUF_SET = ("ll", "re", "ve", "m", "LL", "RE", "VE", "M")
_ISL = re.compile(_L)
_W = re.compile(r"\w")


def _isl(t, i):
    return 0 <= i < len(t) and _ISL.match(t, i) is not None


def _bound(t, i):
    """\\b after position i - 1: t[i] is not a word character (or the end)."""
    return i >= len(t) or _W.match(t, i) is None


def split_apostrophes(clean, mode):
    """mode 'all': every apostrophe between letters splits the word (possessives too); 'contr': only contractions and
    elisions (n't, 'll, 're, 've, 'm; 's and 'd after pronouns; o'er, e'er, ne'er, th', o'). Both: 'tis, 'twas ... ->
    't + is. Returns text whose v3 tokens count those forms as two words. Same output as split_apostrophes_ref (checked
    on 25 books), visiting only the apostrophes."""
    t = clean
    out, last = [], 0
    i = t.find("'")
    while i >= 0:
        prev_letter = _isl(t, i - 1)
        if not prev_letter:  # 'tis, 'twas ...: 't + is
            if i + 1 < len(t) and t[i + 1] in "tT":
                for w in _LEAD_WORDS:
                    if t.startswith(w, i + 2) and _bound(t, i + 2 + len(w)):
                        out.append(t[last:i])
                        out.append(t[i + 1] + " ")
                        last = i + 2
                        break
        elif _isl(t, i + 1):
            split = mode == "all"
            if not split:
                k = i
                while k > 0 and _isl(t, k - 1) and i - k < 40:
                    k -= 1
                left = t[k:i]
                whole = not _isl(t, k - 1)
                if t[i - 1] in "nN" and t[i + 1] in "tT" and _bound(t, i + 2):
                    split = True
                elif any(t.startswith(x, i + 1) and _bound(t, i + 1 + len(x)) for x in _SUF_SET):
                    split = True
                elif whole and left in _PRON_SET and t[i + 1] in "sSdD" and _bound(t, i + 2):
                    split = True
                elif whole and left in _PRE_SET:
                    split = True
            if split:
                out.append(t[last:i])
                out.append(" ")
                last = i + 1
        i = t.find("'", i + 1)
    out.append(t[last:])
    return "".join(out)


_NOTE = re.compile(r"\[\s*(?:Footnote|Illustration|Sidenote|Side-note|Transcriber['’]?s?\s+Notes?|Note)\b[^\]]*\]",
                   re.I | re.S)
_ANCHOR_LET = re.compile(r"\[(?:[A-Za-z]{1,2}|\d+|\*+|[†‡§]+)\]")
_HEAD_KW = re.compile(r"^\s*(?:CHAPTER|Chapter|BOOK|Book|PART|Part|SECTION|Section|CANTO|Canto|STAVE|Stave|"
                      r"LETTER|Letter|ACT|Act|SCENE|Scene|VOLUME|Volume|VOL\.|PREFACE|Preface|INTRODUCTION|"
                      r"Introduction|CONTENTS|Contents|APPENDIX|Appendix|INDEX|FOOTNOTES|Footnotes|NOTES|EPILOGUE|"
                      r"Epilogue|PROLOGUE|Prologue)\b")
_ROMAN = re.compile(r"^\s*[\[(]?(?:[IVXLCDM]+|[ivxlcdm]+|\d+)[.):\]]?\s*$")


def is_heading(block):
    lines = [ln for ln in block.strip("\n").split("\n") if ln.strip()]
    if not lines or len(lines) > 3:
        return False
    words = WORD_RE.findall(block)
    if len(words) > 15:
        return False
    if _HEAD_KW.match(lines[0]) or all(_ROMAN.match(ln) for ln in lines):
        return True
    letters = _LET.findall(block)
    if len(letters) < 2:
        return not words  # a block of only numerals / punctuation: not text either
    return sum(ch.isupper() for ch in letters) / len(letters) >= 0.85


def strip_headings_notes(body):
    """Body -> body without bracketed notes ([Footnote ...], [Illustration ...], [Sidenote ...], transcriber's notes),
    note anchors ([A], [12], [*]) and heading blocks (blank-line separated blocks of <= 3 lines and <= 15 words that are
    all capitals, open with CHAPTER/BOOK/PART/..., or are a bare numeral)."""
    t = body.replace("\r\n", "\n")
    t = _NOTE.sub(" ", t)
    t = _ANCHOR_LET.sub(" ", t)
    blocks = re.split(r"(\n[ \t]*\n)", t)
    out = []
    for i, b in enumerate(blocks):
        if i % 2 == 0 and is_heading(b):
            continue
        out.append(b)
    return "".join(out)


# --- the per-book context: every stream, built lazily
class Book:
    def __init__(self, text, lang=None, has_header=True):
        self.text = text
        self.body = strip_gutenberg(text) if has_header else text
        self.lang = lang
        self._c = {}

    def _get(self, k, f):
        if k not in self._c:
            self._c[k] = f()
        return self._c[k]

    @property
    def clean(self):
        return self._get("clean", lambda: clean_markup(self.body))

    def toks(self, hs):
        return self._get(f"toks{hs}", lambda: (WORD_RE_HSPLIT if hs else WORD_RE).findall(self.clean))

    @property
    def cls(self):
        return self._get("cls", lambda: char_classes(self.body))

    def verse(self):
        return self._get("verse", lambda: verse_lines(self.clean))

    def stream(self, key):
        return self._get("S:" + key, lambda: self._build(key))

    def _build(self, key):
        if key == "w":
            return word_initials(self.body).astype(np.uint8)
        if key == "wh":
            return word_initials(self.body, split_hyphens=True).astype(np.uint8)
        if key in ("last", "last_hs"):
            return last_letters(self.toks(key.endswith("_hs")))
        if key in ("second", "second_hs"):
            return second_letters(self.toks(key.endswith("_hs")))
        if key == "rev":
            return self.stream("w")[::-1].copy()
        if key == "rev_hs":
            return self.stream("wh")[::-1].copy()
        if key == "sent":
            return _first_letters(sentence_units(self.clean))
        if key == "para":
            return _first_letters(paragraph_units(self.clean))
        if key == "line":
            lines, ok = self.verse()
            return _first_letters(lines) if ok else np.zeros(0, np.uint8)
        if key in CHAR_VARIANTS:
            return char_stream(self.cls, key)
        if key in ("apos", "apos_hs", "contr", "contr_hs"):
            mode = "all" if key.startswith("apos") else "contr"
            t = self._get("split_" + mode, lambda: split_apostrophes(self.clean, mode))  # noqa: B023
            return word_initials(t, split_hyphens=key.endswith("_hs")).astype(np.uint8)
        if key in ("nohead", "nohead_hs"):
            nb = self._get("nohead_body", lambda: strip_headings_notes(self.body))
            return word_initials(nb, split_hyphens=key.endswith("_hs")).astype(np.uint8)
        raise KeyError(key)

    def same_as_base(self, key):
        base = SAME_AS.get(key)
        if base is None:
            return False
        a, b = self.stream(key), self.stream(base)
        return len(a) == len(b) and bool(np.array_equal(a, b))


# ============================================================================================ scoring one book
def score_tests(book, tests, backend="cpu", keep_scores=False):
    """-> {f"{stream}|{target}": stats dict | None | "same_as_base"}."""
    out = {}
    for stream, target, tkey, wrap in tests:
        k = f"{stream}|{target}"
        if book.same_as_base(stream):
            out[k] = "same_as_base"
            continue
        Sx = book.stream(stream)
        off, _ = target_offsets(target)
        sc = slide(Sx, off, tkey, wrap) if len(Sx) > 3 else None
        if sc is None or len(sc) < 2:
            out[k] = None
            continue
        r = _stats(sc)
        if keep_scores:
            r["_sc"] = sc
        out[k] = r
    return out


# ============================================================================================ books for phase 1
def sample_books(n, shard_index=-1, source="manu", min_words=20_000, skip=0):
    from beale.drift_refine import hf_texts
    k = 0
    for name, body in hf_texts(n + skip, shard_index, source, min_words):
        k += 1
        if k <= skip:
            continue
        yield name, Book(body, has_header=False)


def lang_books(code, n, seed=0, min_chars=200_000):
    """n books from pg-en whose GUTINDEX tag is exactly that language (as other_languages' corpus), excluding the
    books used to train or hold out its model; read straight from the parquet row groups."""
    import pyarrow.parquet as pq
    from beale.other_languages import NAMES, _pgen_meta
    if not hasattr(lang_books, "_meta"):
        lang_books._meta = _pgen_meta()
    src, rows = lang_books._meta
    used = set()
    d = np.load(ROOT / f"data/derived/other_languages/{code}.npz")
    for k in ("books_train", "books_test"):
        if k in d:
            used |= {b[0] for b in json.loads(str(d[k]))}
    def tagged(r):
        return bool(r[3]) and any(NAMES[code] in t for t in r[3])
    cand = [r for r in rows if tagged(r) and r[2] is not None and r[2] not in used and r[4] > min_chars]
    rng = np.random.default_rng(seed)
    cand = [cand[i] for i in rng.permutation(len(cand))[:n]]
    files = src.files()
    out = []
    for fi, row, pid, tags, nchar, title, _ in cand:
        pf = pq.ParquetFile(files[fi])
        bounds = np.cumsum([0] + [pf.metadata.row_group(g).num_rows for g in range(pf.num_row_groups)])
        g = int(np.searchsorted(bounds, row, side="right") - 1)
        t = pf.read_row_group(g, columns=["text"]).column(0)[row - int(bounds[g])].as_py() or ""
        out.append((f"pgen{pid}", Book(t, lang=code), title))
    return out, len([r for r in rows if tagged(r)])


# ============================================================================================ null calibration
def _exceed(sc, z0=Z0):
    m, sd = sc.mean(), sc.std()
    z = (sc - m) / (sd + 1e-12)
    return z[z > z0 - 0.5].astype(np.float32), len(sc), float(z.max())


def _shuffled(target, rng):
    off, c = target_offsets(target)
    cs = rng.permutation(c)
    if ":rel_" in target:
        mode = target.split(":rel_")[1]
        return rel_offsets(cs, mode)
    return cs - 1


class NullAcc:
    def __init__(self):
        self.d = {}

    def add(self, row, stream, sc):
        e, n, zmax = _exceed(sc)
        r = self.d.setdefault(row, {"n": 0, "exc": [], "max": [], "by_stream": {}})
        r["n"] += n
        r["exc"].append(e)
        r["max"].append(zmax)
        bs = r["by_stream"].setdefault(stream, {"n": 0, "max": -9.0, "n_books": 0})
        bs["n"] += n
        bs["max"] = max(bs["max"], zmax)
        bs["n_books"] += 1

    def dump(self, path):
        obj = {}
        for row, r in self.d.items():
            exc = np.concatenate(r["exc"]) if r["exc"] else np.zeros(0, np.float32)
            obj[row] = {"n_starts": int(r["n"]), "exc_values": sorted(float(x) for x in exc if x > Z0 - 0.5),
                        "book_max": [round(float(x), 3) for x in r["max"]], "by_stream": r["by_stream"]}
        path.write_text(json.dumps(obj))
        return obj


def calibrate_null(n_en=120, n_char=40, n_lang=25, seed=7, log=print):
    """Shuffled-cipher scans on real books: per row, the per-start z exceedances above Z0 - 0.5 and the starts
    scanned. English rows on n_en manu books (H106 on the first n_char of them); H102 on n_lang books per language.
    One shuffled target per stream and book (B3 and B1 part 2 alternate; H108 draws one segment, H232b one relative
    variant)."""
    rng = np.random.default_rng(seed)
    acc = NullAcc()
    t0 = time.time()
    meta = {"books_en": [], "books_lang": {}}
    seg_names = list(segments())
    for bi, (name, book) in enumerate(sample_books(n_en, shard_index=-1)):
        meta["books_en"].append(name)
        tgt2 = ("B3", "B1_part2")[bi % 2]
        plan = []
        for st in ROWS["H103"]["streams"]:
            plan.append(("H103", st, tgt2, "en27", False))
        for st in ROWS["H104"]["streams"]:
            plan.append(("H104", st, tgt2, "en26", False))
        for st in ("sent", "para", "line"):
            plan.append(("H105", st, tgt2, "en26", False))
        for st in ROWS["H107"]["streams"]:
            plan.append(("H107", st, tgt2, "en26", False))
        plan.append(("H108", ("w", "wh")[bi % 2], seg_names[int(rng.integers(len(seg_names)))], "en26", False))
        plan.append(("H109", "wh", ("B1", "B1_in_key")[bi % 2], "en26", False))
        for st in ("w", "wh"):
            plan.append(("H232b", st, f"{tgt2}:rel_{('next', 'incl')[int(rng.integers(2))]}", "en26", True))
        if bi < n_char:
            for st in ROWS["H106"]["streams"]:
                plan.append(("H106", st, tgt2, "en27", False))
        for row, st, tg, tkey, wrap in plan:
            Sx = book.stream(st)
            off = _shuffled(tg, rng)
            if (not wrap and len(Sx) <= off.max() + 2) or len(Sx) < 1000:
                continue
            sc = slide(Sx, off, tkey, wrap)
            if sc is not None and len(sc) >= 100:
                acc.add(row, st, sc)
        if bi % 10 == 0:
            log(f"null en book {bi + 1}/{n_en} {name} {len(book.stream('w')):,} words  {time.time() - t0:.0f}s")
    for code in LANGS:
        books, n_all = lang_books(code, n_lang, seed=seed)
        meta["books_lang"][code] = {"sample": [b[0] for b in books], "n_tagged_in_pgen": n_all}
        for bi, (name, book, title) in enumerate(books):
            for st in ("w", "wh"):
                tg = ("B3", "B1_part2")[bi % 2]
                Sx = book.stream(st)
                off = _shuffled(tg, rng)
                if len(Sx) <= off.max() + 100:
                    continue
                acc.add("H102", f"{st}:{code}", slide(Sx, off, f"{code}26"))
        log(f"null {code}: {len(books)} books  {time.time() - t0:.0f}s")
    obj = acc.dump(OUT / "null_exceedances.json")
    (OUT / "null_meta.json").write_text(json.dumps(meta))
    return obj


# ============================================================================================ thresholds
def projected_starts():
    """Starts per test over the full coverage, per row: local copies (the main scan's snapshot, word counts with each
    hyphen convention), the mirror books (mirror-only ids added), and a 1.25 allowance for M8.7's period corpora.
    Letter streams: letters = 4.5 x words (letter_scan's figure) x the variant's extra units (spaces +22%,
    punctuation +3%); sentences = words / 18, paragraphs = words / 40, verse lines: 10% of the words / 7."""
    W = Wh = 0.0
    lang_words = {c: 0.0 for c in LANGS}
    from beale.gutenberg_scan import INDEX_PATH, parse_index
    tags = {e.id: e.langs for e in parse_index(INDEX_PATH)[0]}
    with open(ROOT / "data/derived/scan_final/results_final.jsonl", errors="replace") as f:
        for ln in f:
            r = json.loads(ln)
            if r.get("status") != "ok":
                continue
            W += r.get("n_words", 0)
            Wh += r.get("n_words_hs", r.get("n_words", 0))
            for c in LANGS:
                if any(LANG_NAMES[c] in t for t in (tags.get(int(r["id"])) or [])):
                    lang_words[c] += r.get("n_words", 0)
    k = 1.25
    words = k * (W + Wh) / 2
    letters = 4.5 * words
    per_test = {"w": words, "wh": words, "last": words, "last_hs": words, "second": words, "second_hs": words,
                "rev": words, "rev_hs": words, "apos": words, "apos_hs": words, "contr": words, "contr_hs": words,
                "nohead": words, "nohead_hs": words, "sent": words / 18, "para": words / 40, "line": 0.1 * words / 7,
                "c_sp": letters * 1.22, "c_punct": letters * 1.03, "c_digamp": letters * 1.005, "c_ae1": letters,
                "c_print": letters * 1.04, "c_print_sp": letters * 1.26}
    out = {}
    for row, r in ROWS.items():
        if row == "H102":
            out[row] = {c: 2 * len(r["targets"]) * k * lang_words[c] for c in LANGS}
            out[row]["total"] = sum(out[row].values())
            continue
        out[row] = sum(per_test[s] for s in r["streams"]) * len(r["targets"])
    return out, {"words_local": W, "words_local_hs": Wh, "lang_words": lang_words, "allowance": k}


def fit_threshold(exc, n_sample, n_family, z0=Z0, alpha=ALPHA):
    """Exponential tail above z0 fitted to the null exceedances; threshold where n_family * P(z > x) = alpha.
    Also the Gaussian value for reference."""
    from statistics import NormalDist
    e = np.asarray([x for x in exc if x > z0])
    out = {"n_sample_starts": int(n_sample), "n_exceed_z0": int(len(e)), "z0": z0, "n_family": float(n_family),
           "max_sample": float(max(exc)) if len(exc) else None}
    gx = NormalDist().inv_cdf(1 - alpha / n_family)
    out["gaussian"] = round(gx, 3)
    if len(e) >= 5:
        lam = 1.0 / float(np.mean(e - z0))
        p0 = len(e) / n_sample
        x = z0 + np.log(n_family * p0 / alpha) / lam
        out.update(lambda_=round(lam, 3), p0=p0, exponential=round(float(x), 3))
    else:
        out["exponential"] = None
    vals = [v for v in (out["exponential"], gx) if v is not None]
    out["threshold"] = round(max(Z_FLOOR, max(vals) if out["exponential"] is None else out["exponential"]), 2)
    return out


def thresholds(write=True):
    p = OUT / "thresholds.json"
    if p.exists():
        old = json.loads(p.read_text())
        if old.get("frozen_at"):  # never recomputed once frozen
            return old
    null = json.loads((OUT / "null_exceedances.json").read_text())
    proj, base = projected_starts()
    res = {"rule": "max(7.0, exponential-tail z at 0.01 expected false alarms over the row's projected starts)",
           "projection": base, "rows": {}}
    for row in ROWS:
        if row not in null:
            continue
        nf = proj[row]["total"] if row == "H102" else proj[row]
        res["rows"][row] = fit_threshold(null[row]["exc_values"], null[row]["n_starts"], nf)
        res["rows"][row]["null_book_max_max"] = max(null[row]["book_max"]) if null[row]["book_max"] else None
        res["rows"][row]["by_stream"] = null[row]["by_stream"]
        if row == "H102":
            res["rows"][row]["per_language_starts"] = {c: proj[row][c] for c in LANGS}
    if write:
        (OUT / "thresholds.json").write_text(json.dumps(res, indent=1))
    return res


def thr_of(row):
    p = OUT / "thresholds.json"
    if p.exists():
        return json.loads(p.read_text())["rows"][row]["threshold"]
    return Z_FLOOR


# ============================================================================================ controls
def plaintext(n, rng):
    """B2's plaintext (wrapped round) or an English passage (m7_alpha_bands.english), half each."""
    if rng.random() < 0.5:
        from beale.b2_plaintext import LETTERS
        a = np.frombuffer(LETTERS.encode(), np.uint8).astype(np.int64) - 97
        s = int(rng.integers(0, len(a)))
        return np.concatenate([a, a])[s: s + n] if n <= len(a) else np.resize(np.roll(a, -s), n)
    from beale.m7_alpha_bands import english
    return english(n, rng)


def number_weights(c, bin_=25):
    c = np.asarray(c, np.int64)
    h = np.bincount((c - 1) // bin_, minlength=int(c.max()) // bin_ + 1).astype(float)
    return h + 0.1 * h.mean()


def encode_plain(Sx, s0, c_ref, plain, rng):
    """Book-cipher encoding on stream Sx from start s0: each letter gets a number n <= max(c_ref) with
    Sx[s0 + n - 1] == letter, drawn with the reference cipher's number distribution; a letter absent from the span
    gets a random number."""
    maxc = int(np.max(c_ref))
    w = number_weights(c_ref)
    nums = np.arange(1, maxc + 1)
    wn = w[np.minimum((nums - 1) // 25, len(w) - 1)]
    span = np.asarray(Sx[s0: s0 + maxc], np.int64)
    out = np.empty(len(plain), np.int64)
    by = {}
    for L in range(26):
        m = np.flatnonzero(span == L)
        by[L] = (m, wn[m] / wn[m].sum()) if len(m) else None
    for i, L in enumerate(plain):
        e = by[int(L)]
        out[i] = (rng.integers(1, maxc + 1) if e is None else int(rng.choice(e[0], p=e[1])) + 1)
    return out


def encode_relative(Sx, s0, c_ref, plain, mode, rng, frac=0.0):
    """Relative addressing: position p_i = p_{i-1} + n_i (mode next) or p_{i-1} + n_i - 1 (mode incl), wrapping in
    Sx; n_i is the occurrence of the letter nearest a value drawn from the reference cipher's numbers. An error
    (probability frac) is a step that lands on an arbitrary word: the walk goes on from where it landed, as the
    numbers written record the encoder's actual walk. -> (numbers, true start = the first decoded position)."""
    L = len(Sx)
    S64 = np.asarray(Sx, np.int64)
    c_ref = np.asarray(c_ref, np.int64)
    out = np.empty(len(plain), np.int64)
    p = s0
    first = None
    for i, Lt in enumerate(plain):
        v = int(rng.choice(c_ref))
        best = v if rng.random() < frac else None
        for d in range(0, 4000 if best is None else 0):
            for n in ((v - d, v + d) if d else (v,)):
                if n < 1 or (mode == "incl" and n < 2):
                    continue
                q = (p + (n if mode == "next" else n - 1)) % L
                if S64[q] == Lt:
                    best = n
                    break
            if best is not None:
                break
        if best is None:
            best = v
        out[i] = best
        p = (p + (best if mode == "next" else best - 1)) % L
        if first is None:
            first = p
    return out, first


def corrupt(c, frac, maxc, rng):
    c = np.array(c, np.int64)
    k = int(round(frac * len(c)))
    if k:
        idx = rng.choice(len(c), k, replace=False)
        c[idx] = rng.integers(1, maxc + 1, k)
    return c


def _found(sc, true_start, thr):
    r = _stats(sc)
    return {"z": r["z"], "start": r["start"], "true": true_start + 1, "found": bool(r["start"] == true_start + 1
                                                                                     and r["z"] >= thr)}


def _scan_window(Sx, off, tkey, s0, half=60_000, wrap=False):
    """Scan Sx (or a window of +-half units round s0, as letter_scan's calibration did) -> (scores, s0 in window)."""
    if wrap or len(Sx) <= 2 * half + int(np.max(off)):
        return slide(Sx, off, tkey, wrap), s0
    a = max(0, s0 - half)
    b = min(len(Sx), s0 + half + int(np.max(off)))
    return slide(Sx[a:b], off, tkey, wrap), s0 - a


def control_trial(book, stream, target, tkey, wrap, frac, rng, thr, slips=0, base_stream=None):
    """Plant one key in `book` under (stream, target) and scan. slips: unit insertions/deletions the encoder's count
    had relative to the scanner's stream (segmentation or detector disagreement), placed at random in the span."""
    Sx = book.stream(stream)
    off, c_ref = target_offsets(target)
    span = int(off.max()) + 1
    if (len(Sx) < 1000) if wrap else (len(Sx) < span + 200):  # relative addressing wraps round the book
        return None
    plain = plaintext(len(c_ref), rng)
    if wrap:
        s0 = int(rng.integers(0, len(Sx)))
        mode = target.split(":rel_")[1]
        c, true0 = encode_relative(Sx, s0, c_ref, plain, mode, rng, frac)
        offp = rel_offsets(c, mode)
        sc = slide(Sx, offp, tkey, True)
        res = _found(sc, true0, thr)
    else:
        s0 = int(rng.integers(0, len(Sx) - span))
        Enc = Sx
        if slips:
            pos = np.sort(rng.integers(s0 + 1, s0 + span, slips))
            E = np.asarray(Sx, np.int64).tolist()
            for k, q in enumerate(pos[::-1]):  # from the end so earlier positions stay valid
                if rng.random() < 0.5:
                    del E[q]
                else:
                    E.insert(q, int(rng.integers(0, 26)))
            Enc = np.asarray(E, np.uint8)
        c = encode_plain(Enc, s0, c_ref, plain, rng)
        c = corrupt(c, frac, int(c_ref.max()), rng)
        offp = c - 1 if target in CIPH or target.startswith("B3[") else None
        sc, s_in = _scan_window(Sx, offp, tkey, s0)
        res = _found(sc, s_in, thr)
        if base_stream is not None:  # the original pass on the same planted key (its whole stream): blind spot?
            rb = _stats(slide(book.stream(base_stream), offp, "en26"))
            res["base_z"] = rb["z"]
            res["base_found"] = bool(rb["z"] >= Z_FLOOR)
    res.update(stream=stream, target=target, frac=frac, slips=slips)
    return res


def control_hosts(n=8, min_words=60_000):
    return [b for _, b in sample_books(n, shard_index=-2, min_words=min_words)]


def verse_hosts():
    out = []
    for f in sorted((ROOT / "data/corpus/gutenberg").glob("*.txt")) + sorted((ROOT / "data/corpus/keys").glob("*.txt")):
        b = Book(f.read_text(errors="ignore"))
        lines, ok = b.verse()
        if ok and len(lines) > 4000:
            out.append((f.stem, b))
    return out


def _summ(rows):
    out = {}
    for r in rows:
        if r is None:
            continue
        k = f"{r['stream']}|{r['target']}|{int(r['frac'] * 100)}%" + (f"|{r['slips']}slips" if r.get("slips") else "")
        e = out.setdefault(k, {"n": 0, "found": 0, "z": [], "base_found": 0, "base_n": 0})
        e["n"] += 1
        e["found"] += int(r["found"])
        e["z"].append(r["z"])
        if "base_found" in r:
            e["base_n"] += 1
            e["base_found"] += int(r["base_found"])
    for e in out.values():
        z = np.array(e.pop("z"))
        e["power"] = round(e["found"] / e["n"], 3)
        e["z_median"] = round(float(np.median(z)), 2)
        e["z_min"] = round(float(z.min()), 2)
        if not e["base_n"]:
            e.pop("base_n")
            e.pop("base_found")
    return out


def _pool(summ, pred):
    n = sum(v["n"] for k, v in summ.items() if pred(k))
    f = sum(v["found"] for k, v in summ.items() if pred(k))
    return {"n": n, "found": f, "power": round(f / n, 3) if n else None}


def calibrate_controls(seed=11, n_trials=6, log=print):
    rng = np.random.default_rng(seed)
    hosts = control_hosts()
    log(f"control hosts: {len(hosts)} ({', '.join(str(len(h.stream('w'))) for h in hosts)} words)")
    res = {}

    def run(row, specs, n, slips=(0,), base=None, hosts_=hosts):
        rows = []
        thr = thr_of(row)
        for stream, target, tkey, wrap in specs:
            for frac in (0.0, 0.10):
                for sl in slips:
                    for i in range(n):
                        h = hosts_[int(rng.integers(len(hosts_)))]
                        if isinstance(h, tuple):
                            h = h[1]
                        rows.append(control_trial(h, stream, target, tkey, wrap, frac, rng, thr, sl,
                                                  base_stream=(base or {}).get(stream)))
        s = _summ(rows)
        res[row] = {"threshold": thr, "cells": s,
                    "pooled_10pct": _pool(s, lambda k: "|10%" in k and "slips" not in k),
                    "pooled_0pct": _pool(s, lambda k: "|0%" in k and "slips" not in k)}
        log(f"{row}: thr {thr}  power 0% {res[row]['pooled_0pct']}  10% {res[row]['pooled_10pct']}")
        _save_controls(res)

    t0 = time.time()
    run("H103", row_tests("H103"), n_trials, base={s: ("wh" if s.endswith("_hs") else "w") for s in ROWS["H103"]["streams"]})
    run("H104", row_tests("H104"), n_trials, base={"rev": "w", "rev_hs": "wh"})
    long_hosts = control_hosts(n=6, min_words=180_000)  # B1 part 2 needs >= 2,906 sentences
    log(f"long hosts for H105: {[len(h.stream('w')) for h in long_hosts]} words")
    run("H105", [t for t in row_tests("H105") if t[0] == "sent"], n_trials, slips=(0, 2), hosts_=long_hosts)
    para_hosts = []  # paragraph-rich books (>= 3,400 paragraphs: B1 part 2's 2,906 plus room)
    for sh in (-2, -3, -4):
        for _, b in sample_books(150, shard_index=sh, min_words=60_000):
            if len(b.stream("para")) >= 3400:
                para_hosts.append(b)
            else:
                b._c.clear()
            if len(para_hosts) >= 8:
                break
        if len(para_hosts) >= 8:
            break
    log(f"paragraph hosts: {[len(h.stream('para')) for h in para_hosts]} paragraphs")
    sent_cells = res["H105"]["cells"]
    run("H105", [t for t in row_tests("H105") if t[0] == "para"], n_trials, slips=(0, 2), hosts_=para_hosts)
    res["H105"]["cells"].update(sent_cells)
    s5 = res["H105"]["cells"]
    res["H105"]["pooled_10pct"] = _pool(s5, lambda k: "|10%" in k and "slips" not in k)
    res["H105"]["pooled_0pct"] = _pool(s5, lambda k: "|0%" in k and "slips" not in k)
    res["H105"]["paragraph_hosts"] = [int(len(h.stream("para"))) for h in para_hosts]
    vh = verse_hosts()
    log(f"verse hosts: {[v[0] for v in vh]}")
    if vh:
        run_line = [t for t in row_tests("H105") if t[0] == "line"]
        rows = []
        thr = thr_of("H105")
        for stream, target, tkey, wrap in run_line:
            for frac in (0.0, 0.10):
                for sl in (0, 2):
                    for i in range(n_trials):
                        h = vh[int(rng.integers(len(vh)))][1]
                        rows.append(control_trial(h, stream, target, tkey, wrap, frac, rng, thr, sl))
        res["H105_line"] = {"threshold": thr, "hosts": [v[0] for v in vh], "cells": _summ(rows)}
    log(f"  {time.time() - t0:.0f}s")
    run("H106", row_tests("H106"), max(3, n_trials // 2), base={s: "L" for s in ROWS["H106"]["streams"]})
    run("H107", row_tests("H107"), max(4, n_trials // 2), slips=(0, 2),
        base={s: ("wh" if s.endswith("_hs") else "w") for s in ROWS["H107"]["streams"]})
    run("H109", row_tests("H109"), n_trials, base={"wh": "w"})
    run("H232b", row_tests("H232b"), max(4, n_trials // 2), base=None)
    log(f"  {time.time() - t0:.0f}s")
    res["H108"] = control_h108(rng, hosts, log=log)
    _save_controls(res)
    res["H102"] = control_h102(rng, n_trials, log=log)
    _save_controls(res)
    log(f"controls done {time.time() - t0:.0f}s")
    return res


def _save_controls(res):
    (OUT / "controls.json").write_text(json.dumps(res, indent=1))


def control_h108(rng, hosts, n_len=10, n_two=20, log=print):
    """(a) power per segment length: a key covering exactly one segment, scanned with that segment;
    (b) two keys: B3's numbers before a random change point k* (150..468) keyed in host A, the rest in host B;
    every segment of the family is scanned in both hosts; a key counts as found if some segment lying wholly on its
    side of k* finds it (true start, z >= threshold). The threshold is the row's (all 19 segments x 2 conventions)."""
    thr = thr_of("H108")
    seg = segments()
    per = {}
    for name in ("B3[:103]", "B3[:154]", "B3[:206]", "B3[206:412]", "B3[:309]", "B3[309:]", "B3[:412]"):
        rows = []
        for frac in (0.0, 0.10):
            for i in range(n_len):
                h = hosts[int(rng.integers(len(hosts)))]
                rows.append(control_trial(h, ("w", "wh")[i % 2], name, "en26", False, frac, rng, thr))
        per[name] = _summ(rows)
        log(f"H108 {name}: {per[name]}")
    two = []
    for i in range(n_two):
        frac = (0.0, 0.10)[i % 2]
        kstar = int(rng.integers(150, 469))
        ha, hb = rng.choice(len(hosts), 2, replace=False)
        st = ("w", "wh")[i % 2]
        SA, SB = hosts[ha].stream(st), hosts[hb].stream(st)
        plain = plaintext(618, rng)
        sa = int(rng.integers(0, len(SA) - 1000))
        sb = int(rng.integers(0, len(SB) - 1000))
        ca = encode_plain(SA, sa, B3[:kstar], plain[:kstar], rng)
        cb = encode_plain(SB, sb, B3[kstar:], plain[kstar:], rng)
        c = corrupt(np.concatenate([ca, cb]), frac, 975, rng)
        fa = fb = False
        best = {}
        for name, (a, b) in seg.items():
            cs = c[a:b]
            if b <= kstar:
                sc, s_in = _scan_window(SA, cs - 1, "en26", sa)
                r = _found(sc, s_in, thr)
                fa |= r["found"]
                best[name] = r["z"]
            elif a >= kstar:
                sc, s_in = _scan_window(SB, cs - 1, "en26", sb)
                r = _found(sc, s_in, thr)
                fb |= r["found"]
                best[name] = r["z"]
        two.append({"kstar": kstar, "frac": frac, "found_A": fa, "found_B": fb,
                    "best_z_A": max([v for k, v in best.items() if seg[k][1] <= kstar], default=None),
                    "best_z_B": max([v for k, v in best.items() if seg[k][0] >= kstar], default=None)})
    out = {"threshold": thr, "per_segment": per, "two_keys": two,
           "two_keys_power": {"key_A": round(np.mean([t["found_A"] for t in two]), 3),
                              "key_B": round(np.mean([t["found_B"] for t in two]), 3),
                              "both": round(np.mean([t["found_A"] and t["found_B"] for t in two]), 3)}}
    log(f"H108 two keys: {out['two_keys_power']}")
    return out


def control_h102(rng, n_trials, log=print):
    """A message in language L (held-out letters of other_languages' L corpus) keyed to a book tagged L, scanned with
    L's table (the H102 test) and, for comparison, with the English table (the original scan)."""
    thr = thr_of("H102")
    out = {"threshold": thr, "langs": {}}
    for code in LANGS:
        books, _ = lang_books(code, 8, seed=99, min_chars=100_000 if code == "la" else 200_000)
        test = np.load(ROOT / f"data/derived/other_languages/{code}.npz")["test"].astype(np.int64)
        rows = []
        for target in ("B3", "B1_part2"):
            off, c_ref = target_offsets(target)
            for frac in (0.0, 0.10):
                for i in range(n_trials):
                    name, book, title = books[int(rng.integers(len(books)))]
                    st = ("w", "wh")[i % 2]
                    Sx = book.stream(st)
                    if len(Sx) < int(c_ref.max()) + 500:
                        continue
                    s0 = int(rng.integers(0, len(Sx) - int(c_ref.max())))
                    p0 = int(rng.integers(0, len(test) - len(c_ref)))
                    plain = test[p0: p0 + len(c_ref)]
                    c = corrupt(encode_plain(Sx, s0, c_ref, plain, rng), frac, int(c_ref.max()), rng)
                    sc, s_in = _scan_window(Sx, c - 1, f"{code}26", s0)
                    r = _found(sc, s_in, thr)
                    sce, _ = _scan_window(Sx, c - 1, "en26", s0)
                    re_ = _found(sce, s_in, Z_FLOOR)
                    r.update(stream=st, target=target, frac=frac, base_z=re_["z"], base_found=re_["found"])
                    rows.append(r)
        out["langs"][code] = _summ(rows)
        out["langs"][code + "_pooled_10pct"] = _pool(out["langs"][code], lambda k: "|10%" in k)
        log(f"H102 {code}: {out['langs'][code + '_pooled_10pct']}")
    return out


# ============================================================================================ stream checks
def validate_streams(n=30, log=print):
    """Sanity checks of the builders on real books: the H106 'nothing extra' variant equals letter_scan's stream;
    the w stream equals m6_keysearch.word_initials; what each variant changes (units per 1,000 words)."""
    from beale.letter_scan import letter_stream
    out = {"books": 0, "L_equal_letter_stream": 0, "changes": {}, "verse_like": 0, "examples": {}}
    ch = {}
    for name, book in sample_books(n, shard_index=-3):
        out["books"] += 1
        out["L_equal_letter_stream"] += int(np.array_equal(char_stream(book.cls, "L"),
                                                           letter_stream(book.body).astype(np.uint8)))
        nw = len(book.stream("w"))
        for k in ("apos", "contr", "nohead", "apos_hs", "contr_hs", "nohead_hs", "sent", "para"):
            ref = len(book.stream("wh" if k.endswith("_hs") else "w"))
            ch.setdefault(k, []).append((len(book.stream(k)) - ref) / nw * 1000 if k not in ("sent", "para")
                                        else len(book.stream(k)) / nw * 1000)
        L = len(book.stream("L"))
        for k in CHAR_VARIANTS:
            if k != "L":
                ch.setdefault(k, []).append((len(book.stream(k)) - L) / L * 1000)
        ch.setdefault("second_missing_per_1000", []).append(float((book.stream("second") == A_MISS).mean() * 1000))
        out["verse_like"] += int(book.verse()[1])
        if name not in out["examples"] and len(out["examples"]) < 2:
            nb = strip_headings_notes(book.body)
            out["examples"][name] = {"removed_chars": len(book.body) - len(nb)}
    out["changes"] = {k: {"median": round(float(np.median(v)), 2), "max": round(float(np.max(v)), 2)}
                      for k, v in ch.items()}
    log(json.dumps(out, indent=1))
    (OUT / "validate_streams.json").write_text(json.dumps(out, indent=1))
    return out


def parity_original(n=5, log=print):
    """slide_tab(w, c - 1, P4) == m6_keysearch.slide_scores(w, c, P4) exactly, on n books."""
    from beale.m6_keysearch import slide_scores
    bad = 0
    for name, book in sample_books(n, shard_index=-3):
        W = book.stream("w")
        for t in ("B3", "B1_part2"):
            a = slide_scores(W.astype(np.int64), CIPH[t], P4)
            b = slide(W, CIPH[t] - 1, "en26")
            bad += int(not np.array_equal(a, b))
    log(f"parity with slide_scores: {bad} mismatches in {2 * n}")
    return bad


# ============================================================================================ CLI
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["calibrate", "thresholds", "validate", "report", "run", "rescan"])
    ap.add_argument("what", nargs="?", default="all")
    ap.add_argument("--n-en", type=int, default=120)
    ap.add_argument("--n-char", type=int, default=40)
    ap.add_argument("--n-lang", type=int, default=25)
    ap.add_argument("--n-trials", type=int, default=6)
    ap.add_argument("--rows", default=",".join(ROWS))
    ap.add_argument("--backend", default="gpu", choices=["gpu", "cpu"])
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--worker", type=int, default=0)
    ap.add_argument("--tag", default="all")
    ap.add_argument("--nworkers", type=int, default=1)
    a = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    logf = open(OUT / "run.log", "a")

    def log(m):
        line = f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {m}"
        logf.write(line + "\n")
        logf.flush()
        print(line, flush=True)

    if a.cmd == "validate":
        parity_original(log=log)
        validate_streams(log=log)
    elif a.cmd == "calibrate":
        if a.what in ("null", "all"):
            calibrate_null(a.n_en, a.n_char, a.n_lang, log=log)
            log(json.dumps({r: v["threshold"] for r, v in thresholds()["rows"].items()}))
        if a.what in ("control", "all"):
            calibrate_controls(n_trials=a.n_trials, log=log)
    elif a.cmd == "thresholds":
        if a.what == "freeze":
            p = OUT / "thresholds.json"
            th = json.loads(p.read_text())
            th["frozen_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
            th["frozen_note"] = "fixed before any real cipher was scored on the corpus_passes2 streams"
            p.write_text(json.dumps(th, indent=1))
            log(f"thresholds frozen at {th['frozen_at']}")
            return 0
        r = thresholds()
        log(json.dumps({k: {kk: vv for kk, vv in v.items() if kk not in ("by_stream",)} for k, v in r["rows"].items()},
                       indent=1))
    elif a.cmd == "run":
        from beale.cp2_run import run_rows
        return run_rows(a.rows.split(","), backend=a.backend, limit=a.limit, log=log, worker=a.worker,
                        nworkers=a.nworkers, tag=a.tag)
    elif a.cmd == "rescan":
        from beale.cp2_run import rescan_replacements
        return rescan_replacements(backend=a.backend, limit=a.limit, log=log)
    elif a.cmd == "report":
        from beale.cp2_report import report
        report(log=log)
    return 0


if __name__ == "__main__":
    sys.exit(main())
