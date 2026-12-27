"""TEI (TCP P5 / P4) -> plain text with the word boundaries of the printed page, for the key scans.

A word-count key needs every word boundary right: one false split or merge shifts the numbering of
every later word. This cleaner therefore treats word boundaries as the thing to get right, and
keeps notes, front matter and editorial material apart from the printed running text.

    doc = clean(xml_string, eol="join")
    doc.text()                       # front + body + back (+ any text outside them), notes excluded
    doc.text(parts=("body",))        # body only
    doc.text(notes="inline")         # notes put back where they are anchored
    doc.notes, doc.spans, doc.markers, doc.meta, doc.stats

Conventions (results/period_corpora.md, section "TEI conventions"; tests in beale/period_tei_test.py):

* Milestones (pb, lb, cb, milestone): a word boundary, unless break="no" (TEI P5), in which case the
  word continues and a hyphen just before the milestone is a line-end hyphen (removed under
  eol="join"). Page breaks are recorded as markers (page-relative counts are possible later).
* TCP line-end marks: <g ref="char:EOLhyphen"/> = a printed line-end hyphen inside a word;
  <g ref="char:EOLunhyphen"/> = a word broken at a line end with no hyphen printed. Both join the
  word across any whitespace, <pb/>, <lb/> or <fw> that follows. P4/plain renderings use the
  characters U+2223 (∣) or U+00A6 (¦) between letters for the same thing.
  eol="join" (default) drops the printed hyphen; eol="hyphen" keeps it as "-"; eol="auto" keeps it
  only when the same word is printed with a hyphen elsewhere in the document (the TCP soft-hyphen
  rule); eol="split" (the third convention, approved 2026-12-04) separates the pieces of every
  encoded line-end break, hyphenated or not, as a reader counting printed pieces would.
* Block boundaries are written as newlines (one unit per line for line-based rules such as H235);
  this changes no token.
* Pretty-printing: the TCP P5 files are indented, so a whitespace-only text node between two tags
  can be an artifact. It is ignored when it sits between two character-level elements (a <g> or a
  <gap> of letters), or after a line-end mark; elsewhere it is a word boundary.
* <gap>: extent "N letter(s)/char(s)" -> N placeholder letters UNK inside the word (the word count is
  unchanged; an unknown initial decodes as 'x', which scores low, never high); "N word(s)" -> N
  placeholder words; anything else (span, line, page, leaf, "foreign" text, no extent) -> one
  placeholder word plus a "gap_unknown" marker, because the true number of words is unknown.
  The <desc> inside a gap (TCP's "•", "〈◊〉", "〈…〉") is editorial and dropped.
* Characters: long s (ſ, ẛ) -> s; ligatures æ œ ﬁ ﬂ ﬀ ﬃ ﬄ ﬅ ﬆ -> letters; þ -> th; ꝑ ꝓ -> p, ꝗ ꝙ -> q;
  combining marks (TCP's abbreviation stroke U+0304 etc.) dropped after NFC, so "cõmon"/"m̄" stay one
  word; soft hyphen U+00AD and zero-width characters removed; U+2010/2011/2E17 between letters -> "-";
  in text, "〈◊〉" -> one placeholder word, "〈…〉" -> unknown gap, "●"/"•" next to a letter -> UNK.
  "&" is kept (the v3 tokenizer does not count it as a word; the numerals/& variant can).
* Dropped (not printed running text): teiHeader (parsed into meta), figDesc, desc, fw (running
  heads, catchwords, signatures), interp, del, ex; corr/expan/reg inside <choice> (the printed
  sic/abbr/orig is kept); TCP's <label type="milestone"> (marginal verse/section numbers: recorded
  as a marker, its "verse N" text dropped: "verse" is TCP's, not the printer's).
* Kept: everything else, including head, label, speaker, stage, trailer, closer, signed, byline,
  sic, abbr, orig, supplied (text the printed copy had), add, hi and other phrase-level markup.
* Notes (<note>) go to doc.notes with their anchor offset; front/body/back are recorded as spans.
* Unknown element names are treated as word boundaries (safer) and counted in doc.stats.
"""
import html
import re
import unicodedata
from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass, field

UNK = "\u01c2"            # LATIN LETTER ALVEOLAR CLICK: an illegible letter / word (a letter for WORD_RE; folds to 'x' as an initial)
EOL_MARK = "\ue000"       # internal: a printed line-end hyphen, resolved by the eol mode at the end
EOL_UN = "\ue003"         # internal: a word broken at a line end with no hyphen printed
EOL_MODES = ("join", "hyphen", "auto", "split")

# ------------------------------------------------------------------------------- element classes
BLOCK = {
    "text", "group", "front", "body", "back", "div", "div0", "div1", "div2", "div3", "div4", "div5", "div6",
    "div7", "p", "l", "lg", "head", "list", "item", "table", "row", "cell", "ab", "note", "closer", "opener",
    "salute", "signed", "dateline", "byline", "doctitle", "titlepart", "docimprint", "docauthor", "docdate",
    "docedition", "titlepage", "epigraph", "argument", "trailer", "speaker", "stage", "sp", "bibl", "label",
    "figure", "imprimatur", "postscript", "castlist", "castitem", "castgroup", "role", "roledesc", "set",
    "entry", "entryfree", "sense", "def", "form", "lbl", "w", "floatingtext", "letter", "headnote", "list",
    "listbibl", "biblstruct", "address", "addrline", "space", "caesura",
}
INLINE = {
    "hi", "q", "quote", "name", "persname", "placename", "orgname", "rolename", "forename", "surname",
    "geogname", "foreign", "date", "time", "num", "measure", "term", "mentioned", "emph", "title", "ref",
    "seg", "unclear", "add", "supplied", "sic", "corr", "orig", "reg", "abbr", "expan", "am", "choice",
    "c", "pc", "g", "gloss", "rs", "soCalled", "socalled", "distinct", "said", "cit", "s", "phr", "cl",
    "damage", "restore", "subst", "app", "lem", "rdg", "handshift", "anchor", "ptr", "milestone", "pb",
    "lb", "cb", "gap", "fw", "desc", "figdesc", "interp", "del", "ex", "teiheader", "stamp", "metamark",
}
DROP = {"teiheader", "figdesc", "desc", "fw", "interp", "interpgrp", "del", "ex", "metamark", "stamp"}
DROP_IN_CHOICE = {"corr", "expan", "reg"}
EMPTY = {"pb", "lb", "cb", "milestone", "anchor", "ptr", "handshift", "caesura", "space"}
UNIT_TAGS = {"p", "l", "head", "item", "ab", "label", "speaker", "stage", "trailer", "closer", "opener",
             "signed", "byline", "dateline", "salute", "bibl", "titlepart", "doctitle", "docimprint",
             "docauthor", "docdate", "entry", "entryfree", "cell", "argument", "epigraph"}
SECTION_TAGS = {"div", "div0", "div1", "div2", "div3", "div4", "div5", "div6", "div7", "lg", "list", "table"}
PART_TAGS = {"front", "body", "back"}
CHAR_LEVEL = {"g", "gap"}  # elements that can sit inside a word (see the pretty-print rule)

# ------------------------------------------------------------------------------- characters
_CHARMAP = str.maketrans({
    "\u017f": "s", "\u1e9b": "s", "\u1e9e": "SS",
    "\u00e6": "ae", "\u00c6": "Ae", "\u0153": "oe", "\u0152": "Oe", "\u00fe": "th", "\u00de": "Th",
    "\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi", "\ufb04": "ffl", "\ufb05": "st", "\ufb06": "st",
    "\ua751": "p", "\ua750": "P", "\ua753": "p", "\ua752": "P", "\ua757": "q", "\ua756": "Q", "\ua759": "q",
    "\ua758": "Q", "\u204a": "&",
    "\u00ad": None, "\u200b": None, "\u200c": None, "\u200d": None, "\ufeff": None, "\u2060": None,
})
_HYPHEN_IN_WORD = re.compile(r"(?<=[^\W\d_])[\u2010\u2011\u2e17\u2e40](?=[^\W\d_])")
_EOL_BAR = re.compile(r"(?<=[^\W\d_])[\u2223\u00a6]\s*(?=[^\W\d_]|" + UNK + ")")
_ILLEG_WORD = re.compile(r"\u3008\s*\u25ca\s*\u3009")            # TCP's illegible-word sign
_ILLEG_SPAN = re.compile(r"\u3008[^\u3009]{0,40}\u3009")          # TCP's illegible-span sign and other bracketed notes
_ILLEG_LETTER = re.compile(r"(?<=[^\W\d_])[\u25cf\u2022]|[\u25cf\u2022](?=[^\W\d_])")
_EOL_BAR_END = re.compile(r"(?<=[^\W\d_])[\u2223\u00a6]\s*$")
GLUE_NEXT = "\ue002"     # internal: a text node ended in a line-end bar; the word goes on in the next node
_ENTITY = re.compile(r"&[A-Za-z][A-Za-z0-9]*;")
_P4_BRACE = re.compile(r"\{[A-Za-z][A-Za-z0-9]*\}")
HYPHEN_CHARS = "-\u00ac\u2010\u2011\u2e17="


def normalize_chars(s: str, stats: Counter, p4_braces: bool = False) -> str:
    """Character conventions for one text node (see the module docstring)."""
    if "&" in s:
        s = html.unescape(s)
        if _ENTITY.search(s):  # an SGML entity html does not know (TCP P3 leftovers): not printable here
            stats["unknown_entities"] += len(_ENTITY.findall(s))
            s = _ENTITY.sub("", s)
    if p4_braces and "{" in s:
        stats["p4_brace_strings"] += len(_P4_BRACE.findall(s))
        s = _P4_BRACE.sub("", s)
    if not s.isascii():
        s = s.translate(_CHARMAP)
        if "\u3008" in s:
            n0 = len(_ILLEG_WORD.findall(s))
            s = _ILLEG_WORD.sub(" " + UNK + " ", s)
            n1 = len(_ILLEG_SPAN.findall(s))
            s = _ILLEG_SPAN.sub(" " + UNK + "\ue001 ", s)  # \ue001 -> gap_unknown marker, resolved by the caller
            stats["text_illegible_words"] += n0
            stats["text_illegible_spans"] += n1
        if "\u25cf" in s or "\u2022" in s:
            k = len(_ILLEG_LETTER.findall(s))
            if k:
                stats["text_illegible_letters"] += k
                s = _ILLEG_LETTER.sub(UNK, s)
        if "\u2223" in s or "\u00a6" in s:
            if _EOL_BAR_END.search(s):
                stats["eol_bar"] += 1
                s = _EOL_BAR_END.sub(EOL_MARK + GLUE_NEXT, s)
            k = len(_EOL_BAR.findall(s))
            stats["eol_bar"] += k
            s = _EOL_BAR.sub(EOL_MARK, s)
            s = s.replace("\u2223", " ").replace("\u00a6", " ")
        s = _HYPHEN_IN_WORD.sub("-", s)
        s = unicodedata.normalize("NFC", s)
        if any(unicodedata.category(ch) == "Mn" for ch in s):
            stats["combining_marks_dropped"] += sum(unicodedata.category(ch) == "Mn" for ch in s)
            s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return s


# ------------------------------------------------------------------------------- markup tokenizer
_TOKEN = re.compile(
    r"<!--.*?-->|<!\[CDATA\[(?P<cdata>.*?)\]\]>|<\?.*?\?>|<!DOCTYPE[^\[>]*(?:\[.*?\])?\s*>|<!ENTITY[^>]*>"
    r"|<(?P<close>/?)(?P<name>[A-Za-z_][\w:.\-]*)(?P<attrs>(?:\s+[^\s=>/]+(?:\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s>]+))?)*)\s*(?P<empty>/?)>",
    re.S)
_ATTR = re.compile(r"([^\s=>/]+)\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)")


def _attrs(s):
    out = {}
    for k, v in _ATTR.findall(s or ""):
        if v[:1] in "\"'":
            v = v[1:-1]
        out[k.split(":")[-1].lower()] = html.unescape(v)
    return out


def events(xml: str):
    """-> list of ("start"|"end"|"empty", name, attrs) and ("text", str). Names: local, lower case."""
    out, pos = [], 0
    for m in _TOKEN.finditer(xml):
        if m.start() > pos:
            out.append(("text", xml[pos:m.start()]))
        pos = m.end()
        if m.group("cdata") is not None:
            out.append(("text", m.group("cdata")))
            continue
        name = m.group("name")
        if name is None:
            continue  # comment, PI, doctype
        name = name.split(":")[-1].lower()
        if m.group("close"):
            out.append(("end", name, None))
        elif m.group("empty") or name in EMPTY:
            out.append(("empty", name, _attrs(m.group("attrs"))))
        else:
            out.append(("start", name, _attrs(m.group("attrs"))))
    if pos < len(xml):
        out.append(("text", xml[pos:]))
    return out


# ------------------------------------------------------------------------------- output channel
class _Writer:
    def __init__(self):
        self.parts, self.n, self.last, self.glue = [], 0, " ", False

    def append(self, s):
        if s:
            self.parts.append(s)
            self.n += len(s)
            self.last = s[-1]

    def space(self, sep=" "):
        self.glue = False
        if not self.last.isspace():
            self.append(sep)

    def pop_hyphen(self):
        """Remove a trailing hyphen character (a line-end hyphen before <lb break="no"/>)."""
        if self.last in HYPHEN_CHARS and self.parts:
            p = self.parts[-1]
            self.parts[-1] = p[:-1]
            self.n -= 1
            while self.parts and not self.parts[-1]:
                self.parts.pop()
            self.last = self.parts[-1][-1] if self.parts else " "
            return True
        return False

    def text(self):
        return "".join(self.parts)


@dataclass
class CleanDoc:
    main: str
    parts: list = field(default_factory=list)     # (name, start, end, depth) for front/body/back
    notes: list = field(default_factory=list)     # {"text", "anchor", "place", "n", "part"}
    spans: list = field(default_factory=list)     # (tag, start, end, depth, attrs) unit / section elements
    markers: list = field(default_factory=list)   # (kind, offset, n): page, line, column, verse, gap_unknown, ...
    meta: dict = field(default_factory=dict)
    stats: Counter = field(default_factory=Counter)
    eol: str = "join"

    def part_labels(self):
        """Per-character part name (innermost front/body/back wins; 'other' outside them)."""
        lab = ["other"] * len(self.main)
        for name, a, b, _ in sorted(self.parts, key=lambda t: t[3]):
            lab[a:b] = [name] * (b - a)
        return lab

    def segments(self, parts=("front", "body", "back", "other")):
        """[(start, end)] of the main text whose part is in `parts`, merged."""
        if set(parts) >= {"front", "body", "back", "other"}:
            return [(0, len(self.main))]
        lab = self.part_labels()
        segs, a = [], None
        for i, x in enumerate(lab + ["#end"]):
            if x in parts and a is None:
                a = i
            elif x not in parts and a is not None:
                segs.append((a, i))
                a = None
        return segs

    def text(self, parts=("front", "body", "back", "other"), notes="separate"):
        """Running text. notes: "separate" (dropped here; see .notes) or "inline" (inserted at their
        anchors, which is how a reader who counts footnotes where they are referenced would see it)."""
        segs = self.segments(parts)
        if notes != "inline" or not self.notes:
            return " ".join(self.main[a:b] for a, b in segs)
        ins = sorted((n["anchor"], n["text"]) for n in self.notes)
        out = []
        for a, b in segs:
            cur = a
            for off, t in ins:
                if a <= off <= b and off >= cur:
                    out.append(self.main[cur:off])
                    out.append(" " + t + " ")
                    cur = off
            out.append(self.main[cur:b])
        return " ".join(out)


# ------------------------------------------------------------------------------- the cleaner
_EXTENT = re.compile(r"(\d+|one|two|three|four|five|six|seven|eight|nine|ten|a|an|several)?\s*([a-z]+)", re.I)
_NUMWORD = {"one": 1, "a": 1, "an": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
            "eight": 8, "nine": 9, "ten": 10}


def gap_extent(a):
    """-> ("letters"|"words"|"unknown", k)."""
    qty, unit = a.get("quantity"), (a.get("unit") or "").lower()
    if qty and unit:
        try:
            k = int(float(qty))
        except ValueError:
            k = None
        if k is not None:
            if unit.startswith(("char", "letter")):
                return "letters", k
            if unit.startswith("word"):
                return "words", k
    ext = (a.get("extent") or "").strip().lower()
    m = _EXTENT.fullmatch(ext) if ext else None
    if m:
        num, u = m.group(1), m.group(2)
        k = int(num) if num and num.isdigit() else _NUMWORD.get(num or "one")
        if k is not None and u.startswith(("letter", "char")):
            return "letters", k
        if k is not None and u.startswith("word"):
            return "words", k
    return "unknown", 1


def _is_char_level(ev):
    if ev is None or ev[0] == "text":
        return False
    name, a = ev[1], ev[2]
    if name == "g":
        return True
    if name == "gap" and a is not None:
        return gap_extent(a)[0] == "letters"
    return False


def _header_meta(xml):
    meta = {}
    m = re.search(r"<(?:\w+:)?teiHeader\b.*?</(?:\w+:)?teiHeader>", xml, re.S | re.I)
    h = m.group(0) if m else ""
    strip = lambda s: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()  # noqa: E731
    t = re.search(r"<(?:\w+:)?titleStmt\b.*?<(?:\w+:)?title\b[^>]*>(.*?)</(?:\w+:)?title>", h, re.S | re.I)
    if t:
        meta["title"] = strip(t.group(1))[:400]
    sd = re.search(r"<(?:\w+:)?sourceDesc\b.*?</(?:\w+:)?sourceDesc>", h, re.S | re.I)
    if sd:
        d = re.findall(r"<(?:\w+:)?date\b[^>]*>(.*?)</(?:\w+:)?date>", sd.group(0), re.S | re.I)
        if d:
            meta["source_date"] = strip(d[0])[:80]
        pp = re.findall(r"<(?:\w+:)?pubPlace\b[^>]*>(.*?)</(?:\w+:)?pubPlace>", sd.group(0), re.S | re.I)
        if pp:
            meta["pub_place"] = strip(pp[0])[:120]
        au = re.findall(r"<(?:\w+:)?author\b[^>]*>(.*?)</(?:\w+:)?author>", sd.group(0), re.S | re.I)
        if au:
            meta["author"] = strip(au[0])[:200]
    ids = re.findall(r"<(?:\w+:)?idno\b([^>]*)>(.*?)</(?:\w+:)?idno>", h, re.S | re.I)
    if ids:
        meta["idno"] = {(_attrs(a).get("type") or "idno"): strip(v) for a, v in ids}
    return meta


def clean(xml: str, eol: str = "join", p4_braces: bool = False) -> CleanDoc:
    """TEI (TCP P5 or P4, or any TEI-like XML/SGML) -> CleanDoc. See the module docstring."""
    if eol not in EOL_MODES:
        raise ValueError(eol)
    ev = events(xml)
    stats = Counter()
    main = _Writer()
    notes, note_writers = [], []
    spans, markers, part_spans = [], [], []
    sink = [main]                 # current output writer (None = dropped)
    stack = []                    # (name, attrs, writer, start_offset, kind)
    choice_depth = 0
    in_text = False               # outside <text> (e.g. teiHeader) nothing is emitted
    has_text_el = any(e[0] == "start" and e[1] == "text" for e in ev)
    if not has_text_el:
        in_text = True            # a fragment without <text>: treat everything as text

    def cur():
        return sink[-1]

    def boundary():
        w = cur()
        if w is not None:
            w.space("\n")  # block boundary: a new line (tokens are unaffected; line-based rules see units)

    def mark(kind, n=None):
        if cur() is main:
            markers.append((kind, main.n, n))

    for i, e in enumerate(ev):
        typ = e[0]
        if typ == "text":
            if not in_text:
                continue
            w = cur()
            if w is None:
                continue
            s = e[1]
            if not s.strip():
                prev_ev, next_ev = (ev[i - 1] if i else None), (ev[i + 1] if i + 1 < len(ev) else None)
                if w.glue:
                    continue
                if (prev_ev is not None and next_ev is not None and prev_ev[0] != "text"
                        and next_ev[0] in ("start", "empty") and _is_char_level(next_ev)):
                    pe = prev_ev if prev_ev[0] == "empty" else _start_of(ev, i - 1) if prev_ev[0] == "end" else None
                    if _is_char_level(pe):
                        stats["pretty_ws_joined"] += 1
                        continue
                w.append(" " if not w.last.isspace() else "")
                continue
            s = normalize_chars(s, stats, p4_braces)
            glue_after = s.endswith(GLUE_NEXT)
            if glue_after:
                s = s[:-1]
            if "\ue001" in s:  # \u3008\u2026\u3009 in running text: unknown-length gap
                pieces = s.split("\ue001")
                for j, pc in enumerate(pieces):
                    _emit(w, pc)
                    if j < len(pieces) - 1:
                        mark("gap_unknown")
            else:
                _emit(w, s)
            if glue_after:
                w.glue = True
            continue

        name, a = e[1], e[2]
        if typ == "start":
            if name == "text":
                in_text = True
            if not in_text:
                stack.append((name, a, None, 0, "pre"))
                continue
            w = cur()
            if name in PART_TAGS:
                boundary()
                stack.append((name, a, w, main.n, "part"))
                continue
            if name == "note":  # boundary-neutral: the surrounding text decides (a note can sit in a broken word)
                nw = _Writer()
                note_writers.append(nw)
                notes.append({"anchor": main.n, "place": a.get("place"), "n": a.get("n"), "writer": nw})
                sink.append(nw)
                stack.append((name, a, w, 0, "note"))
                continue
            if name == "choice":
                choice_depth += 1
                stack.append((name, a, w, 0, "inline"))
                continue
            capturing = getattr(w, "capture", False)
            drop = (name in DROP or (choice_depth and name in DROP_IN_CHOICE)
                    or (name == "seg" and (a.get("type") or "").lower() == "milestoneunit" and not capturing))
            if name == "label" and (a.get("type") or "").lower() == "milestone":
                cap = _Writer()
                cap.capture = True
                sink.append(cap)
                stack.append((name, a, w, 0, "label_milestone"))
                continue
            if drop:
                sink.append(None)
                stack.append((name, a, w, 0, "drop"))
                continue
            if name == "gap":
                _gap(a, w, mark, stats)
                sink.append(None)  # its <desc> is editorial
                stack.append((name, a, w, 0, "drop"))
                continue
            if name == "g":
                if _eol_g(a, w, stats):
                    sink.append(None)
                    stack.append((name, a, w, 0, "drop"))
                else:
                    stack.append((name, a, w, 0, "inline"))
                continue
            if name in INLINE:
                stack.append((name, a, w, 0, "inline"))
                continue
            if name not in BLOCK:
                stats["unknown_element:" + name] += 1
            boundary()
            kind = "unit" if name in UNIT_TAGS else "section" if name in SECTION_TAGS else "block"
            stack.append((name, a, w, (w.n if w is not None else 0), kind))
            continue

        if typ == "empty":
            if not in_text:
                continue
            w = cur()
            if name == "gap":
                _gap(a, w, mark, stats)
            elif name == "g":
                _eol_g(a, w, stats)
            elif name in ("pb", "lb", "cb", "milestone"):
                kind = {"pb": "page", "lb": "line", "cb": "column"}.get(name) or ("milestone:" + (a.get("unit") or "?").lower())
                if kind == "milestone:verse":
                    kind = "verse"
                if w is not None:
                    if (a.get("break") or "").lower() in ("no", "n", "false", "0") or (a.get("type") or "").lower() == "hyphenInWord".lower():
                        printed = w.pop_hyphen() or (a.get("rend") or "").lower() in ("hyphen", "-")
                        w.append(EOL_MARK if printed else EOL_UN)
                        w.glue = True
                        stats["break_no_" + name] += 1
                    elif not w.glue:
                        w.space("\n" if name in ("lb", "pb") else " ")
                    if w is main:
                        markers.append((kind, main.n, a.get("n")))
            elif name in ("space", "caesura"):
                boundary()
            elif name in ("anchor", "ptr", "handshift"):
                pass
            elif name not in INLINE and name not in BLOCK:
                stats["unknown_element:" + name] += 1
                boundary()
            elif name in BLOCK:
                boundary()
            continue

        # end tag
        if not stack:
            stats["unbalanced_end:" + name] += 1
            continue
        # tolerate unbalanced SGML-ish markup: pop to the matching name if it is open
        if stack[-1][0] != name:
            if any(s[0] == name for s in stack):
                while stack[-1][0] != name:
                    _close(stack.pop(), sink, main, spans, part_spans, markers, notes, stats)
                    stats["implicit_close"] += 1
            else:
                stats["unbalanced_end:" + name] += 1
                continue
        item = stack.pop()
        if item[0] == "choice":
            choice_depth -= 1
        if item[0] == "text" and not any(s[0] == "text" for s in stack):
            _close(item, sink, main, spans, part_spans, markers, notes, stats)
            in_text = False
            continue
        _close(item, sink, main, spans, part_spans, markers, notes, stats)
    while stack:
        _close(stack.pop(), sink, main, spans, part_spans, markers, notes, stats)

    for n in notes:
        n["text"] = n.pop("writer").text()
    part_spans = [(nm, a0, b0, sum(1 for _, a1, b1, _ in part_spans if a1 <= a0 and b0 <= b1 and (a1, b1) != (a0, b0)))
                  for nm, a0, b0, _ in part_spans]
    doc = CleanDoc(main=main.text(), parts=part_spans, notes=notes, spans=spans, markers=markers,
                   meta=_header_meta(xml), stats=stats, eol=eol)
    _resolve_eol(doc, eol)
    return doc


def _start_of(ev, j):
    """For an end event at index j, the matching start event (for the pretty-print rule)."""
    name, depth = ev[j][1], 0
    for k in range(j - 1, -1, -1):
        e = ev[k]
        if e[0] == "end" and e[1] == name:
            depth += 1
        elif e[0] == "start" and e[1] == name:
            if depth == 0:
                return e
            depth -= 1
    return None


def _emit(w, s):
    if not s:
        return
    if w.glue:
        s = s.lstrip()
        if not s:
            return
        w.glue = False
    w.append(s)


def _eol_g(a, w, stats):
    ref = (a.get("ref") or a.get("type") or "").lower()
    if ref.endswith("eolhyphen") or ref.endswith("eolunhyphen"):
        if w is not None:
            if ref.endswith("eolhyphen"):
                w.append(EOL_MARK)
                stats["eol_hyphen"] += 1
            else:
                w.append(EOL_UN)
                stats["eol_unhyphen"] += 1
            w.glue = True
        return True
    if ref:
        stats["g:" + ref.split(":")[-1]] += 1
    return False


def _gap(a, w, mark, stats):
    kind, k = gap_extent(a)
    reason = (a.get("reason") or "").lower()
    if w is None:
        return
    if kind == "letters" and not reason.startswith("foreign"):
        _emit(w, UNK * k)
        stats["gap_letters"] += k
    elif kind == "words" and not reason.startswith("foreign"):
        w.space()
        w.append(" ".join([UNK] * k) + " ")
        stats["gap_words"] += k
    else:
        w.space()
        w.append(UNK + " ")
        mark("gap_unknown")
        stats["gap_unknown"] += 1


def _close(item, sink, main, spans, part_spans, markers, notes, stats):
    name, a, w, start, kind = item
    if kind in ("drop", "note"):
        sink.pop()
        return
    if kind == "label_milestone":
        cap = sink.pop()
        txt = cap.text()
        num = re.findall(r"\d+", txt)
        unit = "verse" if "verse" in txt.lower() or not re.search(r"[a-z]", re.sub(r"\d+", "", txt.lower())) else \
            "milestone:" + re.sub(r"[^a-z]+", "", txt.lower())[:20]
        if w is main:
            markers.append((unit, main.n, num[0] if num else None))
        stats["label_milestone"] += 1
        return
    if kind in ("inline", "pre"):
        return
    if w is not None:
        w.space("\n")
    if kind == "part":
        part_spans.append((name, start, main.n, 0))  # depth is filled in after the pass
        return
    if w is main and kind in ("unit", "section"):
        spans.append((name, start, main.n, 0, {k: v for k, v in (a or {}).items() if k in ("type", "n", "unit", "place")}))


def _resolve_eol(doc: CleanDoc, eol: str):
    """Resolve the line-end markers by the eol mode, in the main text and notes, shifting offsets:
       join   printed hyphen dropped, unhyphenated break joined (one word);
       hyphen printed hyphen kept as "-", unhyphenated break joined;
       auto   printed hyphen kept only for a word printed hyphenated elsewhere; unhyphenated joined;
       split  every encoded line-end break separates the pieces (the third convention: a reader who
              counts the printed pieces at line ends as separate words)."""
    t = doc.main
    marks = EOL_MARK + EOL_UN
    if not any(m in t for m in marks) and not any(m in n["text"] for n in doc.notes for m in marks):
        return
    hyph_words = set()
    if eol == "auto":
        full = t + " " + " ".join(n["text"] for n in doc.notes)
        hyph_words = {w.lower() for w in re.findall(r"[^\W\d_]+(?:-[^\W\d_]+)+", full)}
    mre = re.compile("[" + marks + "]")

    def repl_text(s):
        out, removed, i = [], [], 0
        for m in mre.finditer(s):
            out.append(s[i:m.start()])
            ch = m.group()
            if eol == "split":
                r = " "
            elif ch == EOL_UN:
                r = ""
            elif eol == "hyphen":
                r = "-"
            elif eol == "auto":
                left = re.search(r"[^\W\d_]+$", s[max(0, m.start() - 80):m.start()])
                right = re.match(r"[^\W\d_]+", s[m.end():m.end() + 80])
                r = "-" if (left and right and (left.group(0) + "-" + right.group(0)).lower() in hyph_words) else ""
                if r:
                    doc.stats["eol_auto_kept_hyphen"] += 1
            else:
                r = ""
            if r:
                out.append(r)
            else:
                removed.append(m.start())
            i = m.end()
        out.append(s[i:])
        return "".join(out), removed

    new, removed = repl_text(t)
    if removed:
        def f(o):
            return o - bisect_right(removed, o - 1)
        doc.parts = [(n, f(a), f(b), d) for n, a, b, d in doc.parts]
        doc.spans = [(n, f(a), f(b), d, at) for n, a, b, d, at in doc.spans]
        doc.markers = [(k, f(o), n) for k, o, n in doc.markers]
        for n in doc.notes:
            n["anchor"] = f(n["anchor"])
    doc.main = new
    for n in doc.notes:
        n["text"] = repl_text(n["text"])[0]


# ------------------------------------------------------------------------------- convenience
def clean_file(path, eol="join"):
    from pathlib import Path
    raw = Path(path).read_bytes()
    try:
        xml = raw.decode("utf-8")
    except UnicodeDecodeError:
        xml = raw.decode("cp1252", errors="replace")
    p4 = bool(re.search(r"<TEI\.2|<ETS>|<EEBO>|<IDG\b", xml[:5000]))
    return clean(xml, eol=eol, p4_braces=p4)
