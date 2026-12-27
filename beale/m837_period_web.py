"""M8.37 (ledger H253): key scan of the web-hosted period texts (source rows W005-W026).

Rows (data/raw/period_web/<row>/, listed in data/raw/period_web.files.tsv):
  W005 American State Papers, 38 volume text files (Library of Congress OCR)        OCR
  W006 Elliot's Debates, 5 volume text files                                         OCR
  W007 Journals of the Continental Congress, 34 (the 1904-37 edition)                OCR, reported apart
  W016 U.S. Statutes at Large vols. 1-3, 2,589 ALTO pages                            OCR, pages and lines
  W021 Richmond Daily Dispatch 1860-65, 1,375 TEI issues                             hand-keyed
  W023 Hening's Statutes, 13 volumes of hand-keyed HTML                              hand-keyed
  W024 the 1790 prayer book, a typeset PDF that keeps pages and lines                hand-keyed
  W025 the 1789 prayer book, 27 HTML pages                                           hand-keyed
  W026 Watts, Psalms and Hymns, one text file                                        hand-keyed

Order of work (nothing before `scan` and `oscan` scores a real cipher; both refuse to run before the
freeze commit is marked):
  step0     build every text (cached), words under both hyphen conventions, units, sections; samples
  refs      cache the clean copies and the sister copies as plain text
  align     align each text to the copies that share its words: OCR error (OCR rows), drift between
            copies (hand-keyed rows); alignment maps kept for the natural controls
  null      shuffled-cipher nulls: the sliding word and letter family, the unit families
  power     planted controls for the exact-count pipeline (natural, synthetic, drift, unit streams)
  oinv/onull/ocontrols   the OCR-tolerant matcher (M8.8's, as M8.36b applied it) on the OCR rows
  freeze    thresholds + control power + the statistic chosen per row -> frozen.json and the report
  scan      the real exact-count pass;  oscan  the real OCR-tolerant pass
  a2        held-out halves for any candidate at or above a threshold
  report    results/period_web.{md,json}

Run as  .venv/bin/python -I beale/m837_period_web.py <command>  (-I: the inputs are downloads).
HTML, TEI and ALTO are read with the standard library only (html.parser, regular expressions and
beale.period_tei's tokenizer); no XML parser that resolves entities is used.
"""
import argparse
import hashlib
import html
import json
import re
import subprocess
import sys
import time
import zlib
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DER = ROOT / "data/derived/period_web_scan"
RAW = ROOT / "data/raw/period_web"
FILES = ROOT / "data/raw/period_web.files.tsv"
FETCHED = ROOT / "data/raw/period_web.fetched.tsv"
RES_MD = ROOT / "results/period_web.md"
RES_JSON = ROOT / "results/period_web.json"
FROZEN = DER / "frozen.json"
FREEZE_MARK = DER / "FREEZE_COMMIT"
STOP = DER / "STOP"
LOG = DER / "run.log"
TEXT_DIR = DER / "text"
ROWS = ("W005", "W006", "W007", "W016", "W021", "W023", "W024", "W025", "W026")
OCR_ROWS = ("W005", "W006", "W007", "W016")
KEYED_ROWS = ("W021", "W023", "W024", "W025", "W026")
RNAME = {"W005": "American State Papers (OCR, printed 1832-61)", "W006": "Elliot's Debates (OCR, 1836)",
         "W007": "Journals of the Continental Congress (OCR of the 1904-37 edition)",
         "W016": "U.S. Statutes at Large vols. 1-3 (ALTO OCR, printed 1845-46)",
         "W021": "Richmond Daily Dispatch 1860-65 (hand-keyed TEI)", "W023": "Hening's Statutes (hand-keyed HTML)",
         "W024": "Prayer book, 1790 first edition (typeset PDF)", "W025": "Prayer book of 1789 (HTML, composite text)",
         "W026": "Watts, Psalms and Hymns (hand-keyed text)", "all": "All rows"}
SEED = 837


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
    tmp.write_text(json.dumps(obj, default=lambda o: o.item() if hasattr(o, "item") else str(o), **kw))
    tmp.replace(p)


def jload(p):
    return json.loads(Path(p).read_text())


def jl(p):
    p = Path(p)
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


def wilson(k, n, z=1.96):
    if not n:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(float(max(0.0, c - h)), 3), round(float(min(1.0, c + h)), 3)]


# =========================================================================== files and texts
def verified_files():
    """{row: [Path]} of the files that are usable: listed, `.ok` marker present, fetch log says
    'verified (size)'."""
    ok = set()
    for ln in FETCHED.read_text().splitlines()[1:]:
        c = ln.split("\t")
        if len(c) >= 8 and c[7].strip().startswith("verified (size)"):
            ok.add(c[3])
    out = defaultdict(list)
    for ln in FILES.read_text().splitlines()[1:]:
        c = ln.split("\t")
        if len(c) >= 4 and c[3] in ok and (ROOT / (c[3] + ".ok")).exists() and (ROOT / c[3]).exists():
            out[c[0]].append(ROOT / c[3])
    return out


BCP_ORDER = ["FrontMatter_1789", "Tables&Rules_1789", "MP_1789", "EP_1789", "Prayers&Thanks_1789", "Litany_1789",
             "collects_epistles_gospels_1789&1892", "Communion_1789", "Baptism_1789", "Catechism", "Confirmation_1789",
             "Marriage_1789", "Visitation_Sick_1789", "Burial_1789", "Churching_of_Women_1789", "Prayer_at_Sea_1789",
             "Visitation_Prisoners_1789", "Prayer&Thanksgiving_1789", "Family_Prayer_1789", "Psalter_1789", "Deacon_1789",
             "Priests_1789", "Bishops_1789", "Ordinal_Litany_1789", "Ordinal_Communion_1789", "Consecration_1789",
             "Institution_1789"]
_ITEMS = []


def items():
    """The texts, in a fixed order: id, row, title, files. A text is a volume (W005-W007, W016, W023),
    an issue (W021) or the whole book (W024-W026)."""
    if _ITEMS:
        return _ITEMS
    vf = verified_files()
    out = []
    for row in ("W005", "W006", "W007"):
        for p in sorted(vf.get(row, [])):
            out.append({"id": f"{row}.{p.name.split('.')[0]}", "row": row, "files": [p], "kind": "loc_txt",
                        "title": f"{RNAME[row].split(' (')[0]}, file {p.name.split('.')[0]}"})
    by = defaultdict(list)
    for p in vf.get("W016", []):
        by[p.parent.name].append(p)
    for d in sorted(by):
        out.append({"id": f"W016.v{int(d[-3:])}", "row": "W016", "files": sorted(by[d]), "kind": "alto",
                    "title": f"U.S. Statutes at Large, vol. {int(d[-3:])}"})
    for p in sorted(vf.get("W021", [])):
        out.append({"id": f"W021.{p.name.split('.')[0]}", "row": "W021", "files": [p], "kind": "tei",
                    "title": f"Daily Dispatch, issue {p.name.split('.')[0]}"})
    by = defaultdict(list)
    for p in vf.get("W023", []):
        m = re.match(r"vol(\d\d)-(\d\d)\.htm$", p.name)
        if m:
            by[m.group(1)].append(p)
    for v in sorted(by):
        out.append({"id": f"W023.v{v}", "row": "W023", "files": sorted(by[v]), "kind": "hening",
                    "title": f"Hening's Statutes at Large, vol. {int(v)}"})
    for p in vf.get("W024", []):
        out.append({"id": "W024", "row": "W024", "files": [p], "kind": "bcp_pdf", "title": "Book of Common Prayer, 1790 (PDF)"})
    fs = {p.name[:-4]: p for p in vf.get("W025", [])}
    if fs:
        order = [fs[n] for n in BCP_ORDER if n in fs] + [fs[n] for n in sorted(fs) if n not in BCP_ORDER]
        out.append({"id": "W025", "row": "W025", "files": order, "kind": "bcp_html", "title": "Book of Common Prayer of 1789 (HTML)"})
    for p in vf.get("W026", []):
        out.append({"id": "W026", "row": "W026", "files": [p], "kind": "watts", "title": "Watts, Psalms and Hymns"})
    _ITEMS.extend(out)
    return _ITEMS


# --------------------------------------------------------------------------- builders
# Every builder returns (text, info). The text is what the scans read: one printed line per line
# where the source keeps printed lines (W005-W007, W016, W024, W026), else one paragraph per line
# (W023, W025); a blank line between blocks; a form feed at the start of the first line of each
# printed page where pages are known (W016, W023, W024). info counts what was removed.
_HEIN = re.compile(r"William S\. Hein|acid-free paper|quality of this reprint|Card Number|ISBN ", re.I)


def build_loc_txt(paths):
    """Library of Congress volume text (derived from page OCR): kept as given, less the modern
    reprint notice at the head of a volume (the Hein reprint's title leaf, where there is one)."""
    raw = paths[0].read_text(encoding="utf-8", errors="replace").replace("\r", "").replace("\f", "\n")
    lines = raw.split("\n")
    cut = 0
    for i, ln in enumerate(lines[:80]):
        if _HEIN.search(ln):
            cut = i + 1
    return "\n".join(lines[cut:]), {"reprint_notice_lines": cut, "pages": None}


_ALTO_TAG = re.compile(r"<(/?)(Page|TextBlock|TextLine|String)\b([^>]*?)/?>")
_ATTR = re.compile(r'(\w+)="([^"]*)"')
_SAL_HEAD = re.compile(r"CONGRESS|SESS|STATUTE|RESOL|TREAT|\b1[78]\d\d\b", re.I)


def _f(a, k):
    try:
        return float(a.get(k, "nan"))
    except ValueError:
        return float("nan")


def alto_page(xml):
    """One ALTO page -> ([[(text, x0, x1, y0)] per line], page width, page height). Reading order is
    the file's (blocks, then lines, then strings), as newspapers_ocr.alto_text reads it."""
    lines, cur, W, H = [], [], float("nan"), float("nan")
    for m in _ALTO_TAG.finditer(xml):
        close, tag, attrs = m.group(1), m.group(2), m.group(3)
        if tag == "Page" and not close:
            a = dict(_ATTR.findall(attrs))
            W, H = _f(a, "WIDTH"), _f(a, "HEIGHT")
        elif tag == "String" and not close:
            a = dict(_ATTR.findall(attrs))
            x0 = _f(a, "HPOS")
            cur.append((html.unescape(a.get("CONTENT", "")), x0, x0 + _f(a, "WIDTH"), _f(a, "VPOS")))
        elif (tag == "TextLine" and close) or (tag == "TextBlock" and close):
            if cur:
                lines.append(cur)
                cur = []
            if tag == "TextBlock":
                lines.append(None)                    # block boundary
    if cur:
        lines.append(cur)
    return lines, W, H


def margin_gutter(lines, W):
    """The Statutes at Large print a column of side notes in the outer margin, and the OCR runs each
    note into the text line beside it. Find the empty vertical strip between the text column and the
    note column from the word boxes: the x in the outer 9-27% of the page, on either side, that the
    fewest word boxes cover. It is a gutter when at most 2% of the lines cross it, words lie on both
    sides and the outer side holds 2-30% of the page's words. -> (side, x) or None."""
    words = [w for ln in lines if ln for w in ln if w[1] == w[1] and w[2] == w[2]]
    nl = sum(1 for ln in lines if ln)
    if len(words) < 60 or nl < 12 or not W == W:
        return None
    x0 = np.array([w[1] for w in words])
    x1 = np.array([w[2] for w in words])
    lo, hi = float(x0.min()), float(x1.max())
    span = hi - lo
    best = None
    for side, a, b in (("right", lo + 0.73 * span, lo + 0.91 * span), ("left", lo + 0.09 * span, lo + 0.27 * span)):
        xs = np.arange(a, b, 4.0)
        cov = ((x0[None, :] < xs[:, None]) & (x1[None, :] > xs[:, None])).sum(1)
        k = int(np.argmin(cov))
        # the widest run of minimal coverage around the minimum: take its middle
        run = np.nonzero(cov == cov[k])[0]
        x = float(xs[run[len(run) // 2]])
        outer = (x0 >= x) if side == "right" else (x1 <= x)
        share = float(outer.mean())
        if cov[k] <= max(1, 0.02 * nl) and 0.02 <= share <= 0.30:
            if best is None or cov[k] < best[2]:
                best = (side, x, int(cov[k]), share)
    return best[:2] if best else None


def build_alto(paths, margins=False):
    """Statutes at Large volume: the pages in file order (the file name's first four digits are the
    image number). Per page: the running head (the first line, when it sits in the top 8% of the page
    and names the Congress, session, statute or year, or is at most 3 words) is dropped; the side
    notes are dropped where a gutter is found (margins=False) or kept in place (True); line-end
    hyphens are left for the scan's own rule (period_units.ocr_running_text)."""
    out, st = [], Counter()
    for p in paths:
        lines, W, H = alto_page(p.read_text(encoding="utf-8", errors="replace"))
        body = [ln for ln in lines if ln]
        if not body:
            st["empty_pages"] += 1
            continue
        first = body[0]
        ftxt = " ".join(w[0] for w in first)
        if H == H and first[0][3] < 0.08 * H and (_SAL_HEAD.search(ftxt) or len(first) <= 3) and len(first) <= 14:
            lines = lines[lines.index(first) + 1:]
            st["running_heads"] += 1
        g = None if margins else margin_gutter(lines, W)
        page, blank = [], False
        for ln in lines:
            if ln is None:
                blank = True
                continue
            ws = ln
            if g:
                side, x = g
                keep = [w for w in ln if (w[1] < x if side == "right" else w[2] > x)]
                st["margin_words"] += len(ln) - len(keep)
                ws = keep
            s = " ".join(w[0] for w in ws).strip()
            if not s:
                continue
            if blank and page:
                page.append("")
            blank = False
            page.append(s)
        if g:
            st["pages_with_gutter"] += 1
        if page:
            st["pages"] += 1
            page[0] = "\f" + page[0]
            out += page + [""]
    return "\n".join(out), dict(st)


class _Hening(HTMLParser):
    """Spradlin's transcription of Hening. Dropped as site furniture: the navigation tables
    (rules="all"), images, forms. Dropped as page furniture: the page-number anchor's digits and
    the running head that follows it (the <center> block before the page's table). Dropped from the
    running text and counted: the marginal notes (a top-aligned cell set in font size 1). Kept: the
    laws, their headings and titles, and the footnotes. One paragraph per line; a row, <p>, <br>,
    <center>, <hr> or table boundary ends a paragraph; cells of one row are joined."""
    BREAK = {"p", "br", "tr", "center", "hr", "table", "h1", "h2", "h3", "h4", "blockquote", "pre", "li"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.cur = [], []
        self.nav = 0                 # depth inside a navigation table
        self.tables = 0
        self.font = []
        self.cell_margin = None      # None: undecided for this top-aligned cell; True / False
        self.in_cell_top = False
        self.in_anchor_page = False
        self.expect_head = False
        self.in_head = False
        self.skip = 0                # form, script, style, title
        self.n = Counter()
        self.margin_buf = []
        self.dropped = defaultdict(list)

    def para(self):
        s = re.sub(r"\s+", " ", "".join(self.cur)).strip()
        self.cur = []
        if s:
            self.out.append(s)

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if tag in ("form", "script", "style", "title", "head"):
            self.skip += 1
            return
        if tag == "table":
            if self.nav or a.get("rules", "").lower() == "all":
                self.nav += 1
                return
            self.tables += 1
            self.expect_head = False
        if self.nav:
            return
        if tag in self.BREAK:
            self.para()
        if tag == "font":
            self.font.append(a.get("size", "").strip())
        elif tag in ("td", "th"):
            self.cur.append(" ")
            self.in_cell_top = a.get("valign", "").lower() == "top"
            self.cell_margin = None if self.in_cell_top else False
        elif tag == "a":
            m = re.match(r"page_?(\w+)$", a.get("name", ""), re.I)
            if m:
                self.para()
                self.out.append("\f")
                self.n["pages"] += 1
                self.in_anchor_page = True
                self.expect_head = True
        elif tag == "center" and self.expect_head and not self.tables_open():
            self.in_head = True
            self.expect_head = False

    def tables_open(self):
        return self.tables > 0

    def handle_endtag(self, tag):
        if tag in ("form", "script", "style", "title", "head"):
            self.skip = max(0, self.skip - 1)
            return
        if tag == "table":
            if self.nav:
                self.nav -= 1
                return
            self.tables = max(0, self.tables - 1)
        if self.nav:
            return
        if tag in self.BREAK:
            self.para()
        if tag == "font" and self.font:
            self.font.pop()
        elif tag in ("td", "th", "tr"):
            self.cell_margin, self.in_cell_top = False, False
            self.cur.append(" ")
        elif tag == "a":
            self.in_anchor_page = False
        elif tag == "center" and self.in_head:
            self.in_head = False

    def handle_data(self, data):
        if self.skip or self.nav:
            if self.nav and data.strip():
                self.n["nav_words"] += len(data.split())
                self.dropped["navigation"].append(data.strip())
            return
        if self.in_anchor_page:
            self.n["page_number_words"] += len(data.split())
            self.dropped["page number"].append(data.strip())
            return
        if self.in_head:
            self.n["running_head_words"] += len(data.split())
            if data.strip():
                self.dropped["running head"].append(data.strip())
            return
        if not data.strip():
            self.cur.append(" ")
            return
        if self.cell_margin is None:
            self.cell_margin = bool(self.font) and self.font[-1] == "1"
        if self.cell_margin:
            self.n["margin_note_words"] += len(data.split())
            self.margin_buf.append(data)
            return
        self.cur.append(data)


def build_hening(paths, show=False):
    out, st = [], Counter()
    for p in paths:
        h = _Hening()
        h.feed(p.read_text(encoding="cp1252", errors="replace"))
        h.close()
        h.para()
        st.update(h.n)
        out += h.out
    # a form feed line marks a page: attach it to the next paragraph
    lines, ff = [], False
    for s in out:
        if s == "\f":
            ff = True
            continue
        lines.append(("\f" if ff else "") + s)
        ff = False
    return "\n".join(lines), dict(st)


_BCP_NOTE_YEAR = re.compile(r"\b(?:1786|18[0-9]\d|19\d\d|20\d\d)\b")
_BCP_NOTE_WORD = re.compile(r"\bBCP\b|\bomitted\b|\badded\b|\buntil\b|\bprinted\b|\bappears?\b|\bedition\b|\bBooks?\b|"
                            r"\brubrics?\b|\bbrackets\b|\bpublished\b|\bfrom an?\b|\bLectionary\b|\bPrayer Book\b|\btype\b")


class _BCP(HTMLParser):
    """The 1789 prayer book pages of justus.anglican.org. Dropped as site furniture: everything inside
    a table, row or cell that carries a background color other than white (the shield and navigation
    bar, the title bar, the footer), the 'Return to ...' line, the web author's line. Kept: the
    service text, one paragraph per line (<p>, <br>, a heading, a list item or a table row)."""
    BREAK = {"p", "br", "tr", "h1", "h2", "h3", "h4", "h5", "li", "blockquote", "div", "hr", "table", "center", "dd", "dt"}
    WHITE = {"", "#ffffff", "white", "#fff"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.cur = [], []
        self.stack = []              # open table / tr / td elements: (tag, colored?)
        self.skip = 0
        self.n = Counter()
        self.notes = []
        self.site = []

    def skipping(self):
        return any(c for _, c in self.stack)

    def para(self):
        s = re.sub(r"\s+", " ", "".join(self.cur)).strip()
        self.cur = []
        if not s:
            return
        if re.match(r"Return to the\b|Web author\b", s):
            self.n["site_words"] += len(s.split())
            return
        if _BCP_NOTE_YEAR.search(s) and _BCP_NOTE_WORD.search(s) and len(s.split()) <= 120:
            self.n["web_author_note_words"] += len(s.split())    # the web author's collation notes and picture captions
            self.notes.append(s)
            return
        self.out.append(s)

    def _pop_to(self, tags):
        while self.stack and self.stack[-1][0] not in tags:
            self.stack.pop()

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if tag in ("script", "style", "title", "head"):
            self.skip += 1
            return
        if tag in self.BREAK:
            self.para()
        if tag in ("table", "tr", "td", "th"):
            if tag == "tr":
                self._pop_to(("table",))
            elif tag in ("td", "th"):
                self._pop_to(("tr", "table"))
                self.cur.append(" ")
            self.stack.append(("td" if tag == "th" else tag, a.get("bgcolor", "").strip().lower() not in self.WHITE))

    def handle_endtag(self, tag):
        if tag in ("script", "style", "title", "head"):
            self.skip = max(0, self.skip - 1)
            return
        if tag in self.BREAK:
            self.para()
        if tag in ("table", "tr", "td", "th"):
            t = "td" if tag == "th" else tag
            if any(x == t for x, _ in self.stack):
                while self.stack and self.stack[-1][0] != t:
                    self.stack.pop()
                self.stack.pop()

    def handle_data(self, data):
        if self.skip:
            return
        if self.skipping():
            self.n["site_words"] += len(data.split())
            if data.strip():
                self.site.append(data.strip())
            return
        self.cur.append(data)


def build_bcp_html(paths):
    out, st, secs, notes = [], Counter(), [], []
    for p in paths:
        h = _BCP()
        h.feed(p.read_bytes().decode("cp1252", errors="replace"))
        h.close()
        h.para()
        st.update(h.n)
        notes += h.notes
        if h.out:
            secs.append(len(out))
            out += h.out + [""]
            st["pages_with_text"] += 1
    return "\n".join(out), dict(st, section_lines=secs, notes_dropped=notes)


# the PDF sets the long-s ligatures of its Caslon as private-use glyphs
_PUA = {"": "st", "": "sh", "": "si", "": "ct", "": "ss", "": "ssi", "": "sl",
        "": "sk", "": "sb", "": "ffl", "ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi",
        "ﬄ": "ffl", "ſ": "s", "æ": "ae", "œ": "oe"}
_PUA_RE = re.compile("[" + "".join(_PUA) + "]")
_LIG = "\ue000-\uf8ff\ufb00-\ufb06\u017f"
_SPACED = re.compile(r"(?<![A-Za-z" + _LIG + r"])(?:[A-Z" + _LIG + r"]{1,2} ){2,}[A-Z" + _LIG + r"]{1,2}(?![A-Za-z" + _LIG + r"])")
_KERN_F = re.compile(r"\b([A-Za-z]*f) ([il][a-z]*)(-?)(?![A-Za-z])")
_KERN_CAP = re.compile(r"\b([A-Z]{2,}) ([A-Z])\b(?! [A-Z]\b)")
_LEX = []


def _lexicon():
    if not _LEX:
        p = ROOT / "data/derived/doi_printings/lexicon.txt"
        _LEX.append(frozenset(p.read_text().split()) if p.exists() else frozenset())
    return _LEX[0]


def unspace(s, x0, x1):
    """Letter-spaced capitals ('C O M M O N P R AY E R') -> words. s is a printed line as the PDF
    gives it, x0 / x1 the left and right edge of each character's box. Inside a letter-spaced run the
    gap between two letters is a word space when it is more than 1.75 times the run's median gap (and
    at least 0.8 pt wider); every other space of the run is removed."""
    out, last = [], 0
    for m in _SPACED.finditer(s):
        idx = [i for i in range(m.start(), m.end()) if s[i] != " "]
        gaps = [x0[j] - x1[i] for i, j in zip(idx, idx[1:])]
        med = float(np.median(gaps)) if gaps else 0.0
        w = s[idx[0]]
        for g, j in zip(gaps, idx[1:]):
            w += (" " if (g > 1.75 * med and g - med > 0.8) else "") + s[j]
        out.append(s[last:m.start()] + w)
        last = m.end()
    return "".join(out) + s[last:]


def unkern(s):
    """Spaces the PDF text layer puts inside a word where the type is kerned by hand: after an f
    before i or l ('f irst', 'chief ly', 'edif i-'), and before the last capital of a word in
    capitals ('LAIT Y'). Joined only when the joined form is a dictionary word, or (f) when neither
    piece is one."""
    L = _lexicon()

    def f(m):
        a, b = m.group(1), m.group(2)
        j = (a + b).lower()
        if j in L or (a.lower() not in L and b.lower() not in L and len(a) > 1):
            return a + b + m.group(3)
        return m.group(0)

    def c(m):
        return m.group(1) + m.group(2) if (m.group(1) + m.group(2)).lower() in L else m.group(0)
    return _KERN_CAP.sub(c, _KERN_F.sub(f, s))


def build_bcp_pdf(paths):
    """The 1790 prayer book as typeset by the web author, page for page and line for line. Per page:
    the head line (above the text block) is dropped, and the catchword or signature mark below the
    text when it is a prefix of the next page's first word or a signature (a letter and an optional
    digit); columns are read left then right, a full-width line closing the columns above it; pieces
    of one printed line are joined; a drop capital is joined to the line it opens. The letter-size
    cover note is not part of the book. Long s and the ligature glyphs are spelled out; letter-spaced
    capitals are closed up (unspace) and hand-kerned words rejoined (unkern)."""
    import warnings
    warnings.simplefilter("ignore")
    import pymupdf
    st = Counter()
    doc = pymupdf.open(str(paths[0]))
    pages = []
    for pg in doc:
        if abs(pg.rect.width - 288) > 2:
            st["cover_pages"] += 1
            continue
        mid = pg.rect.width / 2
        frs = []
        for b in pg.get_text("rawdict")["blocks"]:
            if b.get("type") != 0:
                continue
            for ln in b["lines"]:
                chars = [ch for sp in ln["spans"] for ch in sp["chars"]]
                s = "".join(ch["c"] for ch in chars)
                if not s.strip():
                    continue
                s = unspace(s, [ch["bbox"][0] for ch in chars], [ch["bbox"][2] for ch in chars])
                size = max(sp["size"] for sp in ln["spans"])
                x0, y0, x1, y1 = ln["bbox"]
                frs.append([x0, y0, x1, y1, size, s])
        if not frs:
            continue
        head = [f for f in frs if f[3] < 31 and f[4] < 15]
        st["head_lines"] += len(head)
        frs = [f for f in frs if not (f[3] < 31 and f[4] < 15)]
        # printed lines: fragments that share a baseline in one column; a drop capital opens its line
        caps = [f for f in frs if f[4] > 15 and len(f[5].strip()) == 1]
        rest = [f for f in frs if not (f[4] > 15 and len(f[5].strip()) == 1)]
        rows = []
        for f in sorted(rest, key=lambda f: (f[0] >= mid - 2, round(f[3]), f[0])):
            col = f[0] >= mid - 2
            if rows and rows[-1]["col"] == col and abs(rows[-1]["y1"] - f[3]) <= 2.5 and f[0] >= rows[-1]["x1"] - 3:
                r = rows[-1]
                r["s"] += ("" if r["s"].endswith(" ") else " ") + f[5]
                r["x1"] = max(r["x1"], f[2])
            else:
                rows.append({"col": col, "x0": f[0], "x1": f[2], "y0": f[1], "y1": f[3], "s": f[5]})
        for c in caps:
            ccol = c[0] >= mid - 2
            cand = [r for r in rows if r["col"] == ccol and c[1] - 1.5 <= r["y0"] <= c[3] and c[2] - 3 <= r["x0"] <= c[2] + 14]
            if cand:
                r = min(cand, key=lambda r: r["y0"])
                r["s"] = c[5] + r["s"].lstrip()
                r["x0"] = c[0]
                st["drop_caps"] += 1
            else:
                rows.append({"col": ccol, "x0": c[0], "x1": c[2], "y0": c[1], "y1": c[3], "s": c[5]})
        for r in rows:
            r["full"] = (r["x0"] < mid - 8 and r["x1"] > mid + 8)
        order, L, R = [], [], []
        for r in sorted(rows, key=lambda r: (r["y1"], r["x0"])):
            if r["full"]:
                order += L + R + [r]
                L, R = [], []
            elif r["col"]:
                R.append(r)
            else:
                L.append(r)
        order += L + R
        pages.append(order)
    out = []
    for k, rows in enumerate(pages):
        txt = [unkern(_PUA_RE.sub(lambda m: _PUA[m.group(0)], r["s"])).strip() for r in rows]
        # foot of the page: signature mark and catchword
        ys = sorted(r["y1"] for r in rows)
        nxt = ""
        if k + 1 < len(pages) and pages[k + 1]:
            nxt = re.sub(r"[^a-z]", "", _PUA_RE.sub(lambda m: _PUA[m.group(0)], pages[k + 1][0]["s"]).lower())
        drop = set()
        for i, r in enumerate(rows):
            if r["y1"] < ys[-1] - 12 and r["y1"] < ys[max(0, len(ys) - 3)]:
                continue
            t = txt[i]
            a = re.sub(r"[^a-z]", "", t.lower())
            if re.fullmatch(r"[A-Za-z]{1,2}( ?\d)?", t) and r["y1"] >= ys[-1] - 12 and len(t.split()) <= 2 and len(rows) > 3:
                drop.add(i)
                st["signature_marks"] += 1
            elif a and nxt and len(t.split()) <= 2 and r["y1"] >= ys[-1] - 0.5 and (nxt.startswith(a) or a.startswith(nxt[:len(a)])) \
                    and len(rows) > 3:
                drop.add(i)
                st["catchwords"] += 1
        page = [t for i, t in enumerate(txt) if i not in drop and t]
        if page:
            st["pages"] += 1
            page[0] = "\f" + page[0]
            out += page + [""]
    return "\n".join(out), dict(st)


def build_watts(paths):
    """CCEL's Watts: the catalog header and the site's back-matter indexes are dropped; the rule
    lines between pieces are dropped; verse lines stay one per line (the file double-spaces them) and
    a stanza break becomes one blank line."""
    raw = paths[0].read_text(encoding="utf-8", errors="replace").replace("\r", "")
    lines = raw.split("\n")
    a = next((i for i, ln in enumerate(lines) if ln.strip() == "THE PSALMS OF DAVID"), 0)
    b = next((i for i, ln in enumerate(lines) if ln.strip() == "Indexes and Tables" and i > a), len(lines))
    while b > a and (not lines[b - 1].strip() or set(lines[b - 1].strip()) == {"_"}):
        b -= 1
    out, blanks = [], 0
    for ln in lines[a:b]:
        s = ln.strip()
        if not s:
            blanks += 1
            continue
        if set(s) == {"_"}:
            blanks = 2
            continue
        if out and blanks >= 2:
            out.append("")
        blanks = 0
        out.append(s)
    return "\n".join(out), {"header_lines": a, "back_matter_lines": len(lines) - b}


def build(it, **kw):
    k = it["kind"]
    if k == "loc_txt":
        return build_loc_txt(it["files"])
    if k == "alto":
        return build_alto(it["files"], **kw)
    if k == "hening":
        return build_hening(it["files"])
    if k == "bcp_pdf":
        return build_bcp_pdf(it["files"])
    if k == "bcp_html":
        return build_bcp_html(it["files"])
    if k == "watts":
        return build_watts(it["files"])
    raise ValueError(k)


_TXT = {}


def item_text(it):
    """The built text of a non-TEI item (cached under text/), or the raw TEI of a Dispatch issue."""
    if it["id"] in _TXT:
        return _TXT[it["id"]]
    if it["kind"] == "tei":
        t = it["files"][0].read_text(encoding="utf-8", errors="replace")
    else:
        f = TEXT_DIR / f"{it['id']}.txt"
        if not f.exists():
            t, info = build(it)
            TEXT_DIR.mkdir(parents=True, exist_ok=True)
            f.write_text(t, encoding="utf-8")
            jdump(info, TEXT_DIR / f"{it['id']}.json")
        t = f.read_text(encoding="utf-8")
    if len(_TXT) > 6:
        _TXT.clear()
    _TXT[it["id"]] = t
    return t


def running(it, eol="join"):
    """The running text the word and letter scans read (line-end hyphens joined, or split for the
    third convention). For the Dispatch: period_tei's text of the issue."""
    from beale import period_corpora as PC
    from beale import period_units as PU
    if it["kind"] == "tei":
        return PC.prepare(item_text(it), "tei", eol, units=False)[0]
    return PU.ocr_running_text(item_text(it), eol=eol)


# --------------------------------------------------------------------------- units and sections
SEC_RE = {
    "W016": ("chapter", re.compile(r"^\W{0,3}(?:C[Hh][Aa][Pp]|CHAPTER|STATUTE)\b\.?\s*[IVXLCDMl1\d]{1,9}\b")),
    "W023": ("chapter", re.compile(r"^\W{0,3}(?:CHAP(?:TER)?\.?|ACT)\s+[IVXLCDM\d]{1,9}\b")),
    "W026": ("piece", re.compile(r"^(?:PSALM|HYMN|DOXOLOGY)\b\s*\d*")),
    "W024": ("psalm", re.compile(r"^\W{0,2}(?:PSALM|Psalm|PSAL\.?|Psal\.?)\s+[IVXLCivxlc\d]{1,8}\b")),
}
ENTRY_RE = {
    "W016": ("section", re.compile(r"^\W{0,2}S[EBe][Cc]\w{0,5}\.?\s*\d+\.?\s+(?=[A-Z])")),
    "W023": ("section", re.compile(r"^\W{0,2}(?:[IVXL]{1,7}\.|(?:Sect?|SECT?)\.?\s*[IVXL\d]+\.?|§\s*\d+\.?)\s+(?=[A-Z])")),
    "W024": ("verse", re.compile(r"^\W{0,2}\d{1,3}\W{0,2}\s+(?=[A-Z\"'])")),
}
PRINTED_LINES = {"loc_txt", "alto", "bcp_pdf", "watts"}


def build_units(it, text):
    """-> ({kind: [Unit]}, info). Kinds: line (the printed lines, where the source keeps them), para
    (blank-line blocks; for W023 and W025 the paragraphs themselves), entry (numbered statute
    sections; numbered verses of the 1790 Psalter). Section path of every unit: (top of the text, the
    printed page or None, the row's section or None): levels 0, 1 and 2 of a count that restarts."""
    from beale import period_units as PU
    sec = SEC_RE.get(it["row"])
    ent = ENTRY_RE.get(it["row"])
    para_lines = it["kind"] not in PRINTED_LINES
    top = ("top", None, "1", 0)
    units = {"para": []}
    if not para_lines:
        units["line"] = []
    if ent:
        units["entry"] = []
    page, k = -1, -1
    sec_lines, page_lines, block = [], [], []
    lines = text.split("\n")
    if it["kind"] == "bcp_html":
        info0 = jload(TEXT_DIR / f"{it['id']}.json") if (TEXT_DIR / f"{it['id']}.json").exists() else {}
        html_secs = set(info0.get("section_lines", []))
    else:
        html_secs = None

    def path():
        return (top, ("page", None, str(page + 1), page) if page >= 0 else None,
                ("sec", sec[0] if sec else "page", str(k + 1), k) if k >= 0 else None)
    bpath = [None]

    def flush():
        if block:
            u = PU._mk("\n".join(x for _, x in block), bpath[0], block[0][0])
            if u:
                units["para"].append(u)
            block.clear()
    for i, ln in enumerate(lines):
        if ln.startswith("\f"):
            page += 1
            page_lines.append(i)
            ln = ln[1:]
        s = ln.strip()
        if html_secs is not None and i in html_secs:
            flush()
            k += 1
            sec_lines.append(i)
        if not s:
            flush()
            continue
        if sec and sec[1].search(s) and len(s.split()) <= 40:
            flush()
            k += 1
            sec_lines.append(i)
        if para_lines:
            flush()
        if not block:
            bpath[0] = path()
        block.append((i, s))
        if not para_lines:
            u = PU._mk(s, path(), i)
            if u:
                units["line"].append(u)
        if ent:
            m = ent[1].match(s)
            if m:
                u = PU._mk(s[m.end():], path(), i)
                if u:
                    units["entry"].append(u)
    flush()
    info = {"section_kind": (sec[0] if sec else ("service" if html_secs is not None else None)), "n_sections": len(sec_lines),
            "section_lines": sec_lines, "n_pages": len(page_lines), "page_lines": page_lines,
            "entry_kind": ent[0] if ent else None}
    return units, info


LEVELS = (0, 1, 2)       # restart at: the top of the text, each printed page, each section


def word_cuts(it, text, info, hs):
    """Starts of the word counts that restart: the top of the text, each printed page, each section
    (its heading line and the line after it). -> [(label, word index, words to the next cut of its
    kind)] in the scan's own tokenization (m836_period_targets.word_sections, which counts the built
    text slice by slice)."""
    from beale import m836_period_targets as M1
    out = []
    ws, n = M1.word_sections(text, info["section_lines"], hs)
    out += ws
    if info["page_lines"]:
        wp, _ = M1.word_sections(text, info["page_lines"], hs)
        out += [("page" + lab[3:], a, b) for lab, a, b in wp if lab != "top" and not lab.endswith("after_head")]
    return out, n


# =========================================================================== step 0
def cmd_step0(args):
    """Inventory, no scoring: every text built, words under both hyphen conventions, letters, units,
    sections and what the builders removed."""
    from beale.gutenberg_scan import TARGETS, min_words
    from beale.letter_scan import letter_stream
    from beale.m6_keysearch import word_initials
    from beale import period_corpora as PC
    need = {t: int(c.max()) for t, c in TARGETS["quad"].items()}
    outp = DER / "step0.jsonl"
    done = {r["id"] for r in jl(outp)}
    t0 = time.time()
    with outp.open("a") as fo:
        for it in items():
            if it["id"] in done:
                continue
            if STOP.exists():
                log("step0: STOP")
                return
            r = {"id": it["id"], "row": it["row"], "title": it["title"], "n_files": len(it["files"]),
                 "bytes": int(sum(p.stat().st_size for p in it["files"]))}
            if it["kind"] == "tei":
                raw = item_text(it)
                text, doc, us, meta = PC.prepare(raw, "tei")
                t1 = text
                r["units"] = {k: len(v) for k, v in us.items()}
                r["meta"] = {k: meta.get(k) for k in ("title", "source_date")}
                r["n_words"], r["n_words_hs"] = len(word_initials(t1)), len(word_initials(t1, True))
                r["n_words_eol"] = r["n_words_hs"]
                secs = {lvl: [n for _, _, n in PC._word_sections(doc, False, lvl)] for lvl in PC.RESTART_LEVELS}
                r["sections"] = {str(lvl): len(v) for lvl, v in secs.items()}
                r["sections_long_enough"] = {t: sum(1 for v in secs.values() for n in v if n >= m) for t, m in need.items()
                                             if t in ("B3", "B1_part2")}
                r["builder"] = {"unknown_elements": int(sum(v for k, v in doc.stats.items() if k.startswith("unknown_element")))}
            else:
                text = item_text(it)
                t1, t3 = running(it), running(it, "split")
                r["n_words"], r["n_words_hs"] = len(word_initials(t1)), len(word_initials(t1, True))
                r["n_words_eol"] = len(word_initials(t3, True))
                units, info = build_units(it, text)
                r["units"] = {k: len(v) for k, v in units.items()}
                r["section_kind"], r["n_sections"], r["n_pages"] = info["section_kind"], info["n_sections"], info["n_pages"]
                r["entry_kind"] = info["entry_kind"]
                ws, n_sum = word_cuts(it, text, info, False)
                r["word_cut_count_check"] = n_sum - r["n_words"]
                r["sections_long_enough"] = {t: sum(1 for lab, _, n in ws if lab != "top" and not lab.endswith("after_head")
                                                    and n >= m) for t, m in need.items() if t in ("B3", "B1_part2")}
                r["builder"] = jload(TEXT_DIR / f"{it['id']}.json")
                r["builder"].pop("section_lines", None)
            r["n_letters"] = int(len(letter_stream(t1)))
            r["too_short_for_all"] = bool(r["n_words"] < min_words())
            r["long_enough"] = {t: bool(r["n_words"] >= m) for t, m in need.items()}
            fo.write(json.dumps(r) + "\n")
            fo.flush()
            if it["kind"] != "tei" or len(done) % 100 == 0:
                print(it["id"], r["n_words"], r["n_words_hs"], r["units"], r.get("n_sections"), r.get("n_pages"), flush=True)
            done.add(it["id"])
    rows = jl(outp)
    by = defaultdict(lambda: [0, 0, 0])
    for r in rows:
        by[r["row"]][0] += 1
        by[r["row"]][1] += r["n_words"]
        by[r["row"]][2] += r["n_words_hs"]
    log(f"step0: {len(rows)} texts, {sum(r['n_words'] for r in rows):,} words (hyphenated = 1) in {round(time.time() - t0)}s; "
        + "; ".join(f"{k} {v[0]} texts {v[1]:,} / {v[2]:,}" for k, v in sorted(by.items())))


def step0():
    return {r["id"]: r for r in jl(DER / "step0.jsonl")}


def cmd_show(args):
    """Print a built text slice next to nothing else: for checking a builder by eye."""
    it = next(i for i in items() if i["id"] == args.id)
    if args.rebuild and it["kind"] != "tei":
        f = TEXT_DIR / f"{it['id']}.txt"
        if f.exists():
            f.unlink()
    t = item_text(it) if it["kind"] != "tei" else running(it)
    lines = t.split("\n")
    a = args.line
    print(f"{it['id']}: {len(lines)} lines")
    for i in range(a, min(len(lines), a + args.n)):
        print(f"{i:6d} | {lines[i].replace(chr(12), '<FF>')[:args.width]}")


# =========================================================================== references and alignment
P1 = ROOT / "data/derived/period_targets_scan"        # M8.36's folder: read only
AVALON = ROOT / "data/raw/period_corpora/h097/avalon"
NEWS_REFS = ROOT / "data/derived/newspapers/refs"
CLEAN_REFS = ["ref:declaration", "ref:constitution", "ref:inaugurals", "ref:madison_annual", "ref:monroe_annual",
              "ref:jqadams_annual", "ref:richardson_madison", "ref:richardson_monroe"]
PAIR_PREF = {"W023": ("ia:",), "W024": ("web:W025",), "W025": ("web:W024",), "W026": ("pg:",)}
SHINGLE = 5


def ref_names(it):
    """The copies a text is compared with (the aligner decides what is really the same text)."""
    from beale import m836_period_targets as M1
    row = it["row"]
    if row in OCR_ROWS:
        return CLEAN_REFS + [f"avalon:{p.name}" for p in sorted(AVALON.glob("*.asp"))]
    if row == "W023":
        return [f"ia:{x['id']}" for x in M1.items() if x["group"] == "va_law"]
    if row == "W024":
        return ["web:W025", "pg:29622", "ia:T026", "ia:T027", "ref:kjv"]
    if row == "W025":
        return ["web:W024", "pg:29622", "ia:T026", "ia:T027", "ref:kjv"]
    if row == "W026":
        return ["pg:13166", "pg:13341", "evans:N14926", "ia:T024", "ia:T025"]
    return []


def ref_text(name):
    from beale import m836_period_targets as M1
    from beale import period_corpora as PC
    src, key = name.split(":", 1)
    if src == "ref":
        f = NEWS_REFS / f"{key}.txt"
        return f.read_text(errors="ignore") if f.exists() else None
    if src == "avalon":
        return PC.avalon_text((AVALON / key).read_text(encoding="utf-8", errors="replace"))
    if src in ("pg", "evans"):
        f = P1 / "refs" / f"{src}_{key}.txt"
        return f.read_text(encoding="utf-8") if f.exists() else None
    if src == "ia":
        x = next((i for i in M1.items() if i["id"] == key), None)
        return None if x is None else M1.running(M1.clean_raw(x["path"].read_text(encoding="utf-8", errors="replace"))[0])
    if src == "web":
        return running(next(i for i in items() if i["id"] == key))
    raise ValueError(name)


def ref_lines(name):
    src, key = name.split(":", 1)
    if src in ("pg", "evans"):
        f = P1 / "refs" / f"{src}_{key}.lines.txt"
        return f.read_text(encoding="utf-8").split("\n") if f.exists() else None
    return None


def _crc_ids(keys):
    return np.fromiter((zlib.crc32(k.encode("utf-8")) for k in keys), np.int64, len(keys))


_REF = {}


def ref_arrays(name):
    """-> (match keys, word initials, 5-gram hashes in order) of a reference, cached."""
    from beale import edition_drift as ED
    from beale.m6_keysearch import tokenize, word_initials
    if name not in _REF:
        big = [k for k in _REF if not k.startswith(("avalon:", "ref:"))]
        if len(big) > 6:
            for k in big:
                del _REF[k]
        t = ref_text(name)
        if t is None:
            _REF[name] = None
        else:
            keys = ED.match_keys(tokenize(t))
            _REF[name] = (keys, word_initials(t), ED._khash(_crc_ids(keys), SHINGLE))
    return _REF[name]


MIN_SEG_RUNS = 0.80     # an aligned stretch counts toward a rate only if 80% of its words sit in matched runs
#                         (two similar but different documents, such as successive treaties with one power, align worse)
CHUNK = 2000            # reference words per containment chunk
MIN_CONTAIN = 0.30      # share of a chunk's 5-grams found in the text needed to try the alignment


def shares_text(hb, ha):
    """Does the text (sorted unique 5-gram hashes ha) hold a stretch of the reference (5-gram hashes
    hb, in order)? True when the reference, or some 2,000-word chunk of it, has at least 30% of its
    5-grams in the text. Statutes share formulas, so a lower bar brings in texts that only share
    those. -> (bool, best share)."""
    if len(hb) < 40:
        return False, 0.0
    hit = np.isin(hb, ha)
    best = float(hit.mean())
    ok = best >= MIN_CONTAIN
    for a in range(0, len(hb), CHUNK):
        c = hit[a:a + CHUNK]
        if len(c) >= 150:
            m = float(c.mean())
            best = max(best, m)
            ok = ok or m >= MIN_CONTAIN
    return ok, round(best, 3)


def measure_seq(keys_a, Wa, keys_b, Wb, k=6):
    """m836_period_targets.measure_seq, with one correction: a stretch that aligns as a single
    unbroken run (no event at all) is kept with zero events. edition_drift.drift_stats needs two runs
    and returns nothing for it, which would leave the cleanest stretches out of the rate."""
    from beale import edition_drift as ED
    from beale import m836_period_targets as M1
    A, B = ED.to_ids(keys_a, keys_b)
    out = []
    for i0, i1, j0, j1, na in M1.find_segments(A, B, k):
        ma = ED.align_ids(A[i0:i1], B[j0:j1])
        st, ev = ED.drift_stats(ma, Wa[i0:i1], Wb[j0:j1])
        if st is None:
            ri, rj, rl = ED.runs_of(ma)
            big = np.nonzero(rl >= ED.BODY_RUN)[0]
            if len(big) == 1 and rl[big[0]] >= M1.SEG_MIN_REF:
                n = int(rl[big[0]])
                out.append({"i0": int(i0), "i1": int(i1), "j0": int(j0), "j1": int(j1), "anchors": int(na), "words": n,
                            "events": 0, "init_bad": 0.0, "in_runs": 1.0, "size_mix": {}, "ma": ma, "single_run": True})
            continue
        if st["share_words_in_runs"] < M1.SEG_MIN_RUNS:
            continue
        n = st["n_body_words"]
        out.append({"i0": int(i0), "i1": int(i1), "j0": int(j0), "j1": int(j1), "anchors": int(na), "words": int(n),
                    "events": int(st["n_events"]), "init_bad": float(st["first_letter_differs"] * n),
                    "in_runs": float(st["share_words_in_runs"]), "size_mix": st["size_mix"], "ma": ma})
    return out


def cmd_align(args):
    """Per text (hyphenated word = 1 word): 5-gram containment picks the copies that share its words;
    each is aligned stretch by stretch (m836_period_targets.measure_seq, edition_drift's aligner);
    events per word (changes of the running word offset) and words whose first letter differs. For the
    OCR rows the copies are clean texts, so the rates are OCR error plus edition differences; for the
    hand-keyed rows the other copy is named and the rates are the drift between the two copies. The
    alignment maps are kept for the natural controls (align/<id>.npz). Resumable; --part i/n."""
    from beale import edition_drift as ED
    from beale import m836_period_targets as M1
    from beale.m6_keysearch import tokenize, word_initials
    part, nparts = (int(x) for x in args.part.split("/"))
    outp = DER / f"align.part{part}.jsonl"
    done = {r["id"] for f in DER.glob("align.part*.jsonl") for r in jl(f)}
    (DER / "align").mkdir(parents=True, exist_ok=True)
    todo = [it for it in items() if it["row"] != "W021"]
    with outp.open("a") as fo:
        for n_it, it in enumerate(todo):
            if n_it % nparts != part or it["id"] in done:
                continue
            if STOP.exists():
                log("align: STOP")
                return
            t0 = time.time()
            text = running(it)
            ka, Wa = ED.match_keys(tokenize(text)), word_initials(text)
            hseq = ED._khash(_crc_ids(ka), SHINGLE)
            ha = np.unique(hseq)
            rec = {"id": it["id"], "row": it["row"], "n_words": len(ka), "refs": {}, "tried": 0}
            segs = []
            for name in ref_names(it):
                ra = ref_arrays(name)
                if ra is None:
                    rec["refs"][name] = {"status": "reference not held"}
                    continue
                ok, best = shares_text(ra[2], ha)
                if not ok:
                    continue
                rec["tried"] += 1
                # the stretch of the text that holds the reference's words: from the first to the last place
                # where 20 of 200 consecutive 5-grams are the reference's, with 1,000 words of margin
                hit = np.isin(hseq, ra[2]).astype(np.int32)
                dense = np.nonzero(np.convolve(hit, np.ones(200, np.int32), "same") >= 20)[0]
                if not len(dense):
                    continue
                a0, a1 = max(0, int(dense[0]) - 1000), min(len(ka), int(dense[-1]) + 1000)
                ss = measure_seq(ka[a0:a1], Wa[a0:a1], ra[0], ra[1])
                for x in ss:
                    x["i0"] += a0
                    x["i1"] += a0
                    x["ref"] = name
                rt = M1._rate(ss)
                if rt:
                    rt["best_chunk_share"] = best
                    rt["share_of_text"] = round(rt["words"] / max(1, len(ka)), 4)
                    rt["share_of_ref"] = round(rt["words"] / max(1, len(ra[0])), 4)
                    rec["refs"][name] = rt
                    segs += ss
            rec["segments_below_quality"] = sum(1 for x in segs if x["in_runs"] < MIN_SEG_RUNS)
            segs = [x for x in segs if x["in_runs"] >= MIN_SEG_RUNS]
            clean = M1._dedupe([x for x in segs if not x["ref"].startswith(("ia:", "web:"))])
            rec["clean"] = M1._rate(clean)
            for pre in ("ia:", "web:", "pg:"):
                rec[pre[:-1]] = M1._rate(M1._dedupe([x for x in segs if x["ref"].startswith(pre)]))
            if it["row"] in OCR_ROWS:
                use = clean
            else:
                use = M1._dedupe([x for x in segs if x["ref"].startswith(PAIR_PREF.get(it["row"], ("",)))])
            rec["control_pair"] = M1._rate(use)
            refn = sorted({x["ref"] for x in use})
            rec["control_refs"] = refn
            np.savez_compressed(DER / "align" / f"{it['id']}.npz",
                                seg=np.array([[x["i0"], x["i1"], x["j0"], x["j1"], refn.index(x["ref"]), x["words"], x["events"]]
                                              for x in use], np.int64).reshape(-1, 7),
                                ma=np.concatenate([x["ma"] for x in use]) if use else np.zeros(0, np.int64),
                                refs=np.array(refn))
            # verse lines, where a clean copy keeps them (Watts)
            rl = [(n, ref_lines(n)) for n in ref_names(it)] if it["row"] == "W026" else []
            lsegs = []
            if rl:
                la, Wla = M1.line_keys([ln.lstrip("\f") for ln in item_text(it).split("\n")])
                for name, lines in rl:
                    if lines is None:
                        continue
                    lb, Wlb = M1.line_keys(lines)
                    ss = measure_seq(la, Wla, lb, Wlb, k=4)
                    for x in ss:
                        x["ref"] = name
                    lsegs += ss
                rec["lines"] = M1._rate(M1._dedupe(lsegs))
                rec["n_lines"] = len(la)
            rec["secs"] = round(time.time() - t0, 1)
            fo.write(json.dumps(rec) + "\n")
            fo.flush()
            log(f"align {it['id']} tried={rec['tried']} clean={rec['clean']} pair={rec['control_pair']} {rec['secs']}s")


def align_rows():
    return {r["id"]: r for f in sorted(DER.glob("align.part*.jsonl")) for r in jl(f)}


def cmd_quality(args):
    """A rough OCR-quality figure for every OCR-row text, to compare the volumes that hold a clean
    reprint with those that hold none: the share of tokens of 2+ letters that are not dictionary words
    (m836_period_targets.nonlex_share, first 400,000 tokens). No scoring."""
    from beale import m836_period_targets as M1
    out = {}
    for it in ocr_items():
        out[it["id"]] = M1.nonlex_share(running(it))
    jdump(out, DER / "quality.json", indent=1)
    al = align_rows()
    for row in OCR_ROWS:
        m = [v for k, v in out.items() if k.startswith(row) and (al.get(k) or {}).get("clean") and al[k]["clean"]["words"] >= MIN_MEASURED_WORDS]
        u = [v for k, v in out.items() if k.startswith(row) and not ((al.get(k) or {}).get("clean") and al[k]["clean"]["words"] >= MIN_MEASURED_WORDS)]
        log(f"quality {row}: measured texts {len(m)} median non-dictionary share {np.median(m) if m else None}; "
            f"unmeasured {len(u)} median {np.median(u) if u else None}")


MIN_MEASURED_WORDS = 1000
M825_DRIFT10 = 0.033        # edition drift, events per 10 words, all keyed pairs (results/edition_drift.md)
M825_WRONG_INITIAL = 0.0015
ASSUMED_LINE = {"u": 0.0155, "basis": "M8.36's pooled line-event rate (1.55%), assumed: no clean copy keeps these lines"}


def rates():
    """Per text and per row: events per word r and wrong-initial rate g.
    OCR rows: measured against clean reprints where at least 1,000 words align in the text, else the
    row's pooled rate (marked unmeasured for that text). Hand-keyed rows: the drift to the row's other
    copy where one aligns; that copy's kind is named (for Hening it is an OCR copy, so its own OCR
    error is inside the figure)."""
    al = align_rows()
    pool = defaultdict(lambda: [0, 0.0, 0.0])
    out = {}
    for tid, r in al.items():
        c = r.get("clean") if r["row"] in OCR_ROWS else r.get("control_pair")
        if c and c["words"] >= MIN_MEASURED_WORDS:
            out[tid] = {"r": c["r"], "g": c["g"], "words": c["words"], "measured": True}
            a = pool[r["row"]]
            a[0] += c["words"]
            a[1] += c["r"] * c["words"]
            a[2] += c["g"] * c["words"]
    pooled = {k: {"r": round(a[1] / a[0], 5), "g": round(a[2] / a[0], 5), "words": a[0]} for k, a in pool.items() if a[0]}
    for it in items():
        if it["id"] not in out and it["row"] in pooled:
            out[it["id"]] = {"r": pooled[it["row"]]["r"], "g": pooled[it["row"]]["g"], "words": 0, "measured": False}
    return out, pooled


# =========================================================================== families, nulls, thresholds
ALPHA_FW = 0.01
STAT_GROUPS = ("sliding word and letter counts", "unit streams, continuous", "counts that restart (units and words)",
               "slip-refinement gain", "OCR-tolerant rz", "H235 item numbers")
ALPHA_G = ALPHA_FW / len(STAT_GROUPS)     # the workstream is one family: alpha 0.01 split equally over six statistic groups
STREAM_TARGETS = {"hs1": ("B3", "B1", "B1_in_key", "B1_part2"), "hs2": ("B3", "B1_part2"), "eol": ("B3", "B1_part2"),
                  "letters": ("B3", "B1_part2")}
TL_NAMES = ("B3", "B1_part2")
Z_FLOOR = 7.0
REFINE_MIN_WORDS = 20_000
REFINE_TOP = 3
NULL_EVERY = {"W005": 4, "W006": 1, "W007": 4, "W016": 1, "W021": 10, "W023": 3, "W024": 1, "W025": 1, "W026": 1}


def in_sample(it, every=NULL_EVERY):
    """The fixed sample of texts used for the nulls and (W021) the controls: every k-th text of a row."""
    rows = [x["id"] for x in items() if x["row"] == it["row"]]
    return rows.index(it["id"]) % every[it["row"]] == 0


def targets_quad():
    from beale.gutenberg_scan import TARGETS
    return {t: np.asarray(c, np.int64) for t, c in TARGETS["quad"].items()}


def word_streams(it):
    """hs1 (hyphenated word = 1 word), hs2 (= 2 words), eol (line-end pieces separate; only where the
    source keeps printed lines and the count differs), letters."""
    from beale.letter_scan import letter_stream
    from beale.m6_keysearch import word_initials
    from beale.period_tei import UNK
    t1 = running(it)
    out = {"hs1": word_initials(t1), "hs2": word_initials(t1, True)}
    if it["kind"] != "tei":
        w3 = word_initials(running(it, "split"), True)
        if len(w3) != len(out["hs2"]):
            out["eol"] = w3
    out["letters"] = letter_stream(t1.replace(UNK, "x"))
    return {k: np.ascontiguousarray(v, np.int64) for k, v in out.items()}


def tei_parts(it):
    from beale import period_corpora as PC
    return PC.prepare(item_text(it), "tei")


def unit_sets(it):
    """-> ({family stem: [Unit]}, info, doc). Non-TEI: line / para / entry (build_units). TEI: the kinds
    period_corpora.prepare gives (l, p, verse, item), with the div sections of the issue."""
    if it["kind"] == "tei":
        text, doc, us, meta = tei_parts(it)
        return us, None, doc
    units, info = build_units(it, item_text(it))
    return units, info, None


def restart_counts(it, us, info, doc, TL):
    """Number of restart hypotheses per family and target: for every unit kind, the sections (at every
    level) with at least max(c) units; for words, the cuts with at least max(c) words to the next cut."""
    from beale import period_corpora as PC
    from beale import period_units as PU
    out = defaultdict(lambda: {t: 0 for t in TL})
    levels = PC.RESTART_LEVELS if it["kind"] == "tei" else LEVELS
    for uk, units in us.items():
        if len(units) < 975:
            continue
        for t, c in TL.items():
            m = int(c.max())
            if len(units) >= m:
                out[f"unit_{uk}_cont"][t] += len(units) - m + 1
                for lvl in levels:
                    out[f"unit_{uk}_restart"][t] += sum(1 for k, _, n in PU.section_starts(units, lvl) if k is not None and n >= m)
    for hs in (False, True):
        if it["kind"] == "tei":
            secs = [n for lvl in PC.RESTART_LEVELS for _, _, n in PC._word_sections(doc, hs, lvl)]
        else:
            secs = [n for _, _, n in word_cuts(it, item_text(it), info, hs)[0]]
        for t, c in TL.items():
            out["word_restart"][t] += sum(1 for n in secs if n >= int(c.max()))
    return {k: dict(v) for k, v in out.items()}


def cmd_sizes(args):
    """Family sizes, every text (no scoring): sliding starts per stream and target, unit starts and
    restart hypotheses per family. Resumable; --part i/n."""
    q = targets_quad()
    TL = {t: q[t] for t in TL_NAMES}
    part, nparts = (int(x) for x in args.part.split("/"))
    outp = DER / f"sizes.part{part}.jsonl"
    done = {r["id"] for f in DER.glob("sizes.part*.jsonl") for r in jl(f)}
    with outp.open("a") as fo:
        for n_it, it in enumerate(items()):
            if n_it % nparts != part or it["id"] in done:
                continue
            if STOP.exists():
                log("sizes: STOP")
                return
            S_ = word_streams(it)
            rec = {"id": it["id"], "row": it["row"], "n_words": int(len(S_["hs1"])), "word": {}}
            for sname, tg in STREAM_TARGETS.items():
                if sname in S_:
                    for t in tg:
                        n = len(S_[sname]) - int(q[t].max()) + 1
                        if n > 0:
                            rec["word"][f"{sname}|{t}"] = int(n)
            us, info, doc = unit_sets(it)
            rec["units"] = restart_counts(it, us, info, doc, TL)
            fo.write(json.dumps(rec) + "\n")
            if it["kind"] != "tei" or n_it % 100 < nparts:
                log(f"sizes {it['id']} {sum(rec['word'].values()):,} sliding starts")


def sizes():
    return {r["id"]: r for f in sorted(DER.glob("sizes.part*.jsonl")) for r in jl(f)}


def _zhist(sc):
    from beale.letter_scan import ZBINS
    z = (sc - sc.mean()) / (sc.std() + 1e-12)
    return np.histogram(np.clip(z, ZBINS[0], ZBINS[-1] - 1e-6), ZBINS)[0], float(z.max()), len(z)


def cmd_null(args):
    """Shuffled-cipher nulls on the fixed sample of texts (no real cipher order survives a shuffle of
    its numbers, and no key can fit one). Word and letter family: one fresh shuffle of each target per
    stream and text; the per-start z histogram is kept per row and target. Unit families: per unit
    stream and target, k = clip(ceil(300,000 / starts), 1, 200) shuffles. State is checkpointed
    (null.part<i>.npz) and the pass resumes from it; `nullfit` merges the parts and fits."""
    from beale.letter_scan import ZBINS
    from beale.m6_keysearch import P4, slide_scores
    from beale import period_units as PU
    q = targets_quad()
    TL = {t: q[t] for t in TL_NAMES}
    part, nparts = (int(x) for x in args.part.split("/"))
    sf = DER / f"null.part{part}.npz"
    H, meta = {}, {"done": [], "n": {}, "max": {}}
    if sf.exists():
        z = np.load(sf, allow_pickle=False)
        meta = json.loads(str(z["meta"]))
        H = {k: z[k] for k in z.files if k != "meta"}
    nb = len(ZBINS) - 1
    sample = [it for it in items() if in_sample(it)]
    t0 = time.time()

    def add(key, sc):
        h, mx, n = _zhist(sc)
        H[key] = H.get(key, np.zeros(nb, np.int64)) + h
        meta["n"][key] = meta["n"].get(key, 0) + n
        meta["max"][key] = max(meta["max"].get(key, -9.0), mx)

    def save():
        np.savez_compressed(sf.with_suffix(".tmp.npz"), meta=np.array(json.dumps(meta)), **H)
        sf.with_suffix(".tmp.npz").replace(sf)
    for n_it, it in enumerate(sample):
        if n_it % nparts != part or it["id"] in meta["done"]:
            continue
        if STOP.exists():
            save()
            log("null: STOP")
            return
        rng = np.random.default_rng([SEED, 11, zlib.crc32(it["id"].encode())])
        S_ = word_streams(it)
        for sname, tg in STREAM_TARGETS.items():
            if sname not in S_:
                continue
            W = S_[sname]
            for t in tg:
                c = q[t]
                if len(W) < int(c.max()) + 10:
                    continue
                add(f"word|{it['row']}|{t}|{'letters' if sname == 'letters' else 'words'}", slide_scores(W, rng.permutation(c), P4))
        us, info, doc = unit_sets(it)
        for uk, units in us.items():
            if len(units) < 975:
                continue
            U = np.ascontiguousarray(PU.initials(units), np.int64)
            for t, c0 in TL.items():
                n = len(U) - int(c0.max()) + 1
                if n <= 0:
                    continue
                for _ in range(int(np.clip(np.ceil(300_000 / n), 1, 200))):
                    add(f"unit|unit_{uk}_cont|{t}", slide_scores(U, rng.permutation(c0), P4))
        meta["done"].append(it["id"])
        if len(meta["done"]) % 5 == 0 or it["kind"] != "tei":
            save()
            log(f"null {it['id']} part {part}: {len(meta['done'])} texts, {round(time.time() - t0)}s, "
                f"max z so far {max(meta['max'].values()):.2f}")
    save()
    log(f"null part {part} done: {len(meta['done'])} texts")


def cmd_lnull(args):
    """More letter-count null for the rows whose first null pass gave few letter starts: fresh shuffles
    of B3 and B1 part 2 through the letter streams of the row's sample texts until the row has at
    least 20 million null letter starts per target (at most 60 passes). Written as one more null part."""
    from beale.letter_scan import ZBINS
    from beale.m6_keysearch import P4, slide_scores
    q = targets_quad()
    nb = len(ZBINS) - 1
    have = Counter()
    for f in sorted(DER.glob("null.part[0-9]*.npz")):
        meta = json.loads(str(np.load(f, allow_pickle=False)["meta"]))
        for k, v in meta["n"].items():
            have[k] += v
    sf = DER / "null.partL.npz"
    H, meta = {}, {"done": [], "n": {}, "max": {}, "passes": {}}
    if sf.exists():
        z = np.load(sf, allow_pickle=False)
        meta = json.loads(str(z["meta"]))
        H = {k: z[k] for k in z.files if k != "meta"}
    for row in ROWS:
        if row in meta["passes"]:
            continue
        sample = [it for it in items() if it["row"] == row and in_sample(it)]
        n0 = min(have.get(f"word|{row}|{t}|letters", 0) for t in TL_NAMES)
        k = int(min(60, max(0, np.ceil((20_000_000 - n0) / max(1, n0)))))
        rng = np.random.default_rng([SEED, 12, ROWS.index(row)])
        for it in (sample if k else []):
            if STOP.exists():
                log("lnull: STOP")
                return
            L = word_streams(it)["letters"]
            for t in TL_NAMES:
                c = q[t]
                if len(L) < int(c.max()) + 10:
                    continue
                key = f"word|{row}|{t}|letters"
                for _ in range(k):
                    h, mx, n = _zhist(slide_scores(L, rng.permutation(c), P4))
                    H[key] = H.get(key, np.zeros(nb, np.int64)) + h
                    meta["n"][key] = meta["n"].get(key, 0) + n
                    meta["max"][key] = max(meta["max"].get(key, -9.0), mx)
        meta["passes"][row] = k
        np.savez_compressed(sf.with_suffix(".tmp.npz"), meta=np.array(json.dumps(meta)), **H)
        sf.with_suffix(".tmp.npz").replace(sf)
        log(f"lnull {row}: {k} more passes over {len(sample)} texts")


def cmd_nullfit(args):
    """Merge the null parts and write thresholds.json: every statistic group at alpha_g = 0.01 / 6.
    Sliding word counts (half of the group's alpha): per target, the rows' histograms are summed with
    weights (the row's family starts / the row's null starts), so the pooled tail is the family's;
    threshold = max(7.0, the largest Gaussian- or exponential-tail z at which the expected number of
    null exceedances in the whole word family is alpha_g / 2). Sliding letter counts (the other half,
    split equally over the nine rows): one threshold per row from the row's own letter null, because
    the letter streams of the rows differ (the State Papers' tables give a far heavier tail than
    prose). Unit streams, continuous: each family's own null, at the size of the whole group.
    Restarts: the null of the matching continuous family (words: the sliding word null), at the size
    of the whole restart group; floor 4.0."""
    from beale import period_corpora as PC
    from beale.letter_scan import ZBINS
    nb = len(ZBINS) - 1
    H, n, mx, done = {}, Counter(), {}, []
    for f in sorted(DER.glob("null.part*.npz")):
        if ".tmp" in f.name:
            continue
        z = np.load(f, allow_pickle=False)
        meta = json.loads(str(z["meta"]))
        done += meta["done"]
        for k in z.files:
            if k != "meta":
                H[k] = H.get(k, np.zeros(nb, np.int64)) + z[k]
        for k, v in meta["n"].items():
            n[k] += v
        for k, v in meta["max"].items():
            mx[k] = max(mx.get(k, -9.0), v)
    sample = [it["id"] for it in items() if in_sample(it)]
    SZ = sizes()
    if set(sample) - set(done) or len(SZ) < len(items()):
        raise SystemExit(f"null or sizes incomplete: {len(set(sample) - set(done))} null texts, {len(items()) - len(SZ)} sizes missing")
    fam_word = defaultdict(int)           # (row, target, kind) -> family starts
    fam_unit = defaultdict(lambda: {t: 0 for t in TL_NAMES})
    for r in SZ.values():
        for k, v in r["word"].items():
            sname, t = k.split("|")
            fam_word[(r["row"], t, "letters" if sname == "letters" else "words")] += v
        for fam, d in r["units"].items():
            for t, v in d.items():
                fam_unit[fam][t] += v
    a_words = ALPHA_G / 2
    a_letters_row = ALPHA_G / 2 / len(ROWS)
    N_word = int(sum(v for (row, t, kind), v in fam_word.items() if kind == "words"))
    pooled, rows_out = {}, {}
    for (row, t, kind), N in fam_word.items():
        key = f"word|{row}|{t}|{kind}"
        if key not in H or not n[key]:
            continue
        w = N / n[key]
        rows_out[key] = {"family_starts": int(N), "null_starts": int(n[key]), "weight": round(w, 3), "null_max_z": round(mx[key], 3)}
        if kind == "words":
            pooled[t] = pooled.get(t, np.zeros(nb)) + w * H[key]
    fit = {t: PC._thr_from({t: h}, N_word * (ALPHA_FW / a_words)) for t, h in pooled.items()}
    word = {"N_family_starts": N_word, "alpha": a_words,
            "null_starts": int(sum(v["null_starts"] for k, v in rows_out.items() if k.endswith("|words"))),
            "null_max_z": round(max(v["null_max_z"] for k, v in rows_out.items() if k.endswith("|words")), 3),
            "z_at_alpha_by_target": fit, "fitted": round(max(fit.values()), 3),
            "threshold": round(max(Z_FLOOR, max(fit.values())), 3), "per_row_target": rows_out}
    letters = {}
    for row in ROWS:
        N_row = int(sum(v for (rw, t, kind), v in fam_word.items() if rw == row and kind == "letters"))
        fits = {t: PC._thr_from({t: H[f"word|{row}|{t}|letters"]}, N_row * (ALPHA_FW / a_letters_row))
                for t in TL_NAMES if f"word|{row}|{t}|letters" in H}
        letters[row] = {"N_family_starts": N_row, "alpha": a_letters_row,
                        "null_starts": {t: int(n.get(f"word|{row}|{t}|letters", 0)) for t in TL_NAMES},
                        "null_max_z": round(max(mx.get(f"word|{row}|{t}|letters", -9.0) for t in TL_NAMES), 3),
                        "z_at_alpha_by_target": fits, "threshold": round(max(Z_FLOOR, max(fits.values())), 3) if fits else None}
    cont = {f: d for f, d in fam_unit.items() if f.endswith("_cont")}
    rest = {f: d for f, d in fam_unit.items() if not f.endswith("_cont")}
    N_cont = int(sum(sum(d.values()) for d in cont.values()))
    N_rest = int(sum(sum(d.values()) for d in rest.values()))
    scale = ALPHA_FW / ALPHA_G             # PC._thr_from solves for 0.01 expected exceedances in n
    fams = {}
    for f, d in sorted(fam_unit.items()):
        is_rest = not f.endswith("_cont")
        src = "sliding word null" if f == "word_restart" else f.replace("_restart", "_cont")
        thr = {}
        for t in TL_NAMES:
            h = pooled.get(t) if f == "word_restart" else H.get(f"unit|{src}|{t}")
            if h is None or not d[t] or h.sum() < 1000:
                thr[t] = None
                continue
            thr[t] = max(4.0, PC._thr_from({t: h}, (N_rest if is_rest else N_cont) * scale))
        fams[f] = {"n_hypotheses_or_starts": d, "N_family": int(sum(d.values())), "N_group": N_rest if is_rest else N_cont,
                   "null_from": src, "null_starts": {t: int(n.get(f"unit|{src}|{t}", 0)) for t in TL_NAMES} if f != "word_restart" else None,
                   "null_max_z": {t: round(mx.get(f"unit|{src}|{t}", float("nan")), 3) for t in TL_NAMES} if f != "word_restart" else None,
                   "threshold": thr, "kind": "restart" if is_rest else "continuous"}
    n_ref = sum(1 for r in SZ.values() if r["n_words"] >= REFINE_MIN_WORDS)
    K = {t: n_ref * REFINE_TOP * 2 for t in TL_NAMES}
    out = {"t": now(), "alpha_fw": ALPHA_FW, "alpha_group": ALPHA_G, "groups": STAT_GROUPS, "null_sample": NULL_EVERY,
           "null_texts": len(sample), "word": word, "letters": letters, "families": fams, "N_unit_continuous": N_cont,
           "N_restart": N_rest, "refine": {"K": K, "min_words": REFINE_MIN_WORDS, "top": REFINE_TOP, "gain": gain_threshold(K)},
           "rule": "every statistic group at alpha_g = 0.01 / 6; see cmd_nullfit"}
    jdump(out, DER / "thresholds.json", indent=1)
    log(f"nullfit: word N {N_word:,}, null max {word['null_max_z']}, fitted {word['fitted']} {fit}, threshold {word['threshold']}; "
        f"letters {({r: v['threshold'] for r, v in letters.items()})}; "
        f"units {({k: v['threshold'] for k, v in fams.items()})}; gain {out['refine']['gain']}")


def gain_threshold(K, alpha=None):
    """drift_refine's null tail (zconst >= 3.5) at K candidates; alpha_g split over the two targets."""
    from beale import drift_refine as D
    alpha = ALPHA_G / 2 if alpha is None else alpha
    cal = json.loads(D.CAL_PATH.read_text())
    return {t: round(float(D.tail_threshold(cal["null"]["targets"][t]["tail_zconst_ge_3.5"], max(1, K[t]), alpha)), 3)
            for t in D.TARGET_NAMES}


def thresholds():
    p = DER / "thresholds.json"
    return jload(p) if p.exists() else None


# =========================================================================== controls, exact-count pipeline
POWER_TARGETS = ("B3", "B1", "B1_part2")
SINGLE = ("W024", "W025", "W026")
MIN_NAT = 2               # a text's natural control is used when it has at least this many trials
N_ARM = {"ocr": {"natural": 4, "synthetic": 4, "noslip": 2, "exact": 1},
         "ocr_big": {"natural": 2, "synthetic": 2, "noslip": 1, "exact": 1},      # W005: 38 volumes of about a million words
         "keyed": {"natural": 4, "drift": 4, "slip": 4, "exact": 1},
         "single": {"natural": 24, "drift": 24, "slip": 24, "exact": 4},
         "issue": {"drift": 2, "slip": 2, "exact": 1}}
N_UNIT = {"ocr": 3, "ocr_big": 2, "keyed": 3, "single": 12, "issue": 2}
SLIDE_WIN, UNIT_WIN = 12, 3
R_CLOSE = 0.0125          # an OCR row supports a closure only at a measured event rate <= 1.25% (the M8.8 rule)
DRIFT_CLOSE10 = 0.033     # a hand-keyed row's natural control stands in for edition drift when the measured drift
#                           between its two copies is at least M8.25's 0.033 events per 10 words


def power_class(it):
    if it["row"] in OCR_ROWS:
        return "ocr_big" if it["row"] == "W005" else "ocr"
    if it["row"] == "W021":
        return "issue"
    return "single" if it["row"] in SINGLE else "keyed"


def power_items():
    return [it for it in items() if it["row"] != "W021" or in_sample(it)]


def unit_rates(it, rt, al):
    """Rates for the noisy unit-stream control: W026 measured on verse lines; otherwise assumed."""
    ln = (al or {}).get("lines")
    if ln and ln["words"] >= 300:
        return {"u": ln["r"], "gu": ln["g"], "u_measured": True, "u_basis": "verse lines of the Gutenberg copies"}
    g = rt["g"] if (rt and it["row"] in OCR_ROWS) else M825_WRONG_INITIAL
    return {"u": ASSUMED_LINE["u"], "gu": g, "u_measured": False, "u_basis": ASSUMED_LINE["basis"]}


def cmd_power(args):
    """Planted controls for the exact-count pipeline, per text and target (resumable; --part i/n).
    Every key is numbered Beale's way (drift_refine.slipped_numbering at his Declaration rate, 5 slips
    in 81 ten-word intervals) unless the arm says otherwise; homophones are weighted like the target's
    numbers; the plaintext is English. Every trial stores z and gain; found / not found is computed
    from them with the frozen thresholds.

    OCR rows       natural: numbered on the clean reprint, scanned in the OCR text; synthetic: numbered
                   on the text, the text re-noised at its measured rates (newspapers.ocr_noise);
                   noslip: the same with an exactly counted key; exact: no slips, no noise.
    hand-keyed     natural: numbered on the row's other copy, scanned in this one; drift: numbered on
                   an edition simulated from this copy at M8.25's drift (0.033 events per 10 words, its
                   size mix; m835_wikisource.apply_drift); slip: numbered on this copy; exact.
    unit streams   numbered on the text's own unit stream; `unit_<kind>_slip` scans the stream as it
                   is, `unit_<kind>_noisy` after unit_noise at the line rates.
    wrestart       a word count that starts at a section or page: numbered from a cut, then the text
                   re-noised (OCR rows) or the key's edition drifted (hand-keyed); z at the cut itself."""
    from beale import drift_refine as D
    from beale import m835_wikisource as M5
    from beale import m836_period_targets as M1
    from beale import newspapers as NP
    from beale import period_corpora as PC
    from beale import period_units as PU
    from beale.m6_keysearch import P4, slide_scores, word_initials
    q = targets_quad()
    q = {t: q[t] for t in POWER_TARGETS}
    Tg = {"B3": 0.0, "B1_part2": 0.0}       # provisional: every refinement gain is stored
    Tz = Z_FLOOR
    RT, pooled = rates()
    AL = align_rows()
    part, nparts = (int(x) for x in args.part.split("/"))
    PL = M1.plain_pool()
    outp = DER / f"power.part{part}.jsonl"
    done = {(r["id"], r["arm"], r["target"]) for f in DER.glob("power.part*.jsonl") for r in jl(f)}
    t0 = time.time()
    with outp.open("a") as fo:
        def emit(it, arm, t, rows, **kw):
            fo.write(json.dumps({"id": it["id"], "row": it["row"], "arm": arm, "target": t, "n": len(rows), "trials": rows, **kw}) + "\n")
            fo.flush()
        only = set(args.rows.split(",")) if args.rows else None
        for n_it, it in enumerate(power_items()):
            if n_it % nparts != part or (only and it["row"] not in only):
                continue
            if STOP.exists():
                log("power: STOP")
                return
            tid, cls = it["id"], power_class(it)
            if all((tid, "exact", t) in done for t in q) and (tid, "END", "-") in done:
                continue
            rt = RT.get(tid)
            text = running(it)
            A = NP.token_arrays(text)
            W0 = np.ascontiguousarray(A[0], np.int64)
            rng = np.random.default_rng([SEED, 21, zlib.crc32(tid.encode())])
            ap = DER / "align" / f"{tid}.npz"
            al = np.load(ap, allow_pickle=False) if ap.exists() else None
            refW = {}
            for t, c in q.items():
                nmax, n = int(c.max()), len(c)
                wts = D.number_weights(c, nmax)
                for arm, k_tr in N_ARM[cls].items():
                    if (tid, arm, t) in done:
                        continue
                    if len(W0) < nmax + 600:
                        emit(it, arm, t, [], note="too short")
                        continue
                    rows = []
                    if arm == "natural":
                        if al is None or not len(al["seg"]):
                            emit(it, arm, t, [], note="no aligned copy")
                            continue
                        seg, ma_all, refn = al["seg"], al["ma"], [str(x) for x in al["refs"]]
                        offs = np.concatenate([[0], np.cumsum(seg[:, 1] - seg[:, 0])])
                        cand = []
                        for si, (i0, i1, j0, j1, ri, _, _) in enumerate(seg):
                            ma = ma_all[offs[si]:offs[si + 1]]
                            ok = np.nonzero(ma >= 0)[0]
                            js = ma[ok] + j0
                            keep = js + nmax + 120 < j1
                            cand += [(si, int(i0 + a_), int(j)) for a_, j in zip(ok[keep][::7], js[keep][::7])]
                        if not cand:
                            emit(it, arm, t, [], note="no aligned stretch long enough for the key span")
                            continue
                        for _ in range(k_tr):
                            si, i_true, j_s = cand[int(rng.integers(len(cand)))]
                            name = refn[int(seg[si][4])]
                            if name not in refW:
                                refW[name] = np.ascontiguousarray(word_initials(ref_text(name)), np.int64)
                            Wb = refW[name]
                            nums, words, _ = D.slipped_numbering(nmax, D.DOI_SLIP_RATE, rng)
                            if j_s + int(words.max()) + 1 >= len(Wb):
                                continue
                            cs = D.encode(M1.draw_plain(PL, n, rng), Wb[j_s:], nums, words, wts, rng)
                            rows.append(dict(M1.detect(W0, cs, i_true, t, Tg, Tz), ref=name,
                                             seg_rate=round(int(seg[si][6]) / max(1, int(seg[si][5])), 5)))
                        emit(it, arm, t, rows)
                        continue
                    for _ in range(k_tr):
                        slip = 0.0 if arm in ("exact", "noslip") else D.DOI_SLIP_RATE
                        nums, words, _ = D.slipped_numbering(nmax, slip, rng)
                        need = int(words.max()) + 1
                        p0 = int(rng.integers(0, len(W0) - need - 300))
                        pl = M1.draw_plain(PL, n, rng)
                        if arm == "drift":
                            E, nev, big = M5.apply_drift(W0, p0, need, M825_DRIFT10, rng)
                            cs = D.encode(pl, E, nums, words, wts, rng)
                            rows.append(dict(M1.detect(W0, cs, p0, t, Tg, Tz), drift_events=int(nev)))
                        elif arm in ("synthetic", "noslip"):
                            cs = D.encode(pl, W0[p0:], nums, words, wts, rng)
                            W, pos = NP.ocr_noise(A, rt["r"], garble=rt["g"], seed=int(rng.integers(2 ** 31)))
                            rows.append(M1.detect(np.ascontiguousarray(W, np.int64), cs, int(pos[p0]), t, Tg, Tz))
                        else:
                            cs = D.encode(pl, W0[p0:], nums, words, wts, rng)
                            rows.append(M1.detect(W0, cs, p0, t, Tg, Tz))
                    emit(it, arm, t, rows, **({"r": rt["r"], "g": rt["g"], "measured": rt["measured"]} if rt else {}))
            # ---- unit streams and counts that restart
            us, info, doc = unit_sets(it)
            ur = unit_rates(it, rt, AL.get(tid))
            for uk, units in us.items():
                if len(units) < 975:
                    continue
                U = np.ascontiguousarray(PU.initials(units), np.int64)
                for t in TL_NAMES:
                    c = q[t]
                    nmax, n = int(c.max()), len(c)
                    if len(U) < nmax + 300:
                        continue
                    wts = D.number_weights(c, nmax)
                    for arm in (f"unit_{uk}_slip", f"unit_{uk}_noisy"):
                        if (tid, arm, t) in done:
                            continue
                        rows = []
                        for _ in range(N_UNIT[cls]):
                            nums, words, _ = D.slipped_numbering(nmax, D.DOI_SLIP_RATE, rng)
                            p0 = int(rng.integers(0, len(U) - int(words.max()) - 5))
                            cs = D.encode(M1.draw_plain(PL, n, rng), U[p0:], nums, words, wts, rng)
                            if arm.endswith("noisy"):
                                Un, pos = M1.unit_noise(U, ur["u"], ur["gu"], rng)
                                s_true = int(pos[p0])
                            else:
                                Un, s_true = U, p0
                            sc = slide_scores(Un, cs, P4)
                            lo, hi = max(0, s_true - UNIT_WIN), min(len(sc) - 1, s_true + UNIT_WIN)
                            zz = (float(sc[lo:hi + 1].max()) - float(sc.mean())) / (float(sc.std()) + 1e-12) if lo <= hi else -9.0
                            rows.append({"z": round(zz, 3)})
                        emit(it, arm, t, rows, **ur)
            if it["kind"] == "tei":
                cuts = [(str(k), s_, nn) for lvl in PC.RESTART_LEVELS for k, s_, nn in PC._word_sections(doc, False, lvl)]
            else:
                cuts = word_cuts(it, item_text(it), info, False)[0]
            for t in TL_NAMES:
                c = q[t]
                nmax, n = int(c.max()), len(c)
                el = [(lab, s_) for lab, s_, nn in cuts if nn >= nmax + 60 and s_ + nmax + 400 < len(W0)]
                if (tid, "wrestart", t) in done or not el:
                    continue
                wts = D.number_weights(c, nmax)
                rows = []
                for _ in range(N_UNIT[cls]):
                    lab, s_ = el[int(rng.integers(len(el)))]
                    nums, words, _ = D.slipped_numbering(nmax, D.DOI_SLIP_RATE, rng)
                    need = int(words.max()) + 1
                    if s_ + need >= len(W0):
                        continue
                    pl = M1.draw_plain(PL, n, rng)
                    if cls.startswith("ocr"):
                        cs = D.encode(pl, W0[s_:], nums, words, wts, rng)
                        W, pos = NP.ocr_noise(A, rt["r"], garble=rt["g"], seed=int(rng.integers(2 ** 31)))
                        W, st = np.ascontiguousarray(W, np.int64), int(pos[s_])
                    else:
                        E, _, _ = M5.apply_drift(W0, s_, need, M825_DRIFT10, rng)
                        cs = D.encode(pl, E, nums, words, wts, rng)
                        W, st = W0, s_
                    sc = slide_scores(W, cs, P4)
                    rows.append({"z": round((float(sc[st]) - float(sc.mean())) / (float(sc.std()) + 1e-12), 3) if st < len(sc) else -9.0,
                                 "cut": lab})
                emit(it, "wrestart", t, rows)
            emit(it, "END", "-", [])
            if it["kind"] != "tei" or n_it % 20 < nparts:
                log(f"power {tid} part {part} {round(time.time() - t0)}s")


LETTER_SLIPS = (0, 1, 2)          # slips of the letter count per 1,000 letters (as M8.35's letter controls)
LETTER_SLICE = 150_000            # letters of the text scanned around a planted letter key
N_LETTER = {"ocr": 1, "ocr_big": 1, "keyed": 1, "single": 6, "issue": 1}


def cmd_lpower(args):
    """Letter-count controls (one process; resumable per text). Number n -> the n-th letter from a
    start in the text's own letter stream, the count slipping by one letter (a letter skipped or
    counted twice) 0, 1 or 2 times per 1,000 letters; homophones weighted like the target's numbers;
    English plaintext. The key is scanned in a slice of 150,000 letters around it and z is taken
    against that slice's starts (the full pass takes z against the whole text's). Every trial stores
    the best z within 12 letters of the true start. For the Dispatch, every third sample issue."""
    from beale import drift_refine as D
    from beale import m836_period_targets as M1
    from beale.m6_keysearch import P4, slide_scores
    q = targets_quad()
    PL = M1.plain_pool()
    outp = DER / "lpower.jsonl"
    done = {r["id"] for r in jl(outp)}
    t0 = time.time()
    with outp.open("a") as fo:
        for n_it, it in enumerate(power_items()):
            if it["id"] in done or (it["row"] == "W021" and n_it % 3):
                continue
            if STOP.exists():
                log("lpower: STOP")
                return
            L = word_streams(it)["letters"]
            cls = power_class(it)
            rng = np.random.default_rng([SEED, 41, zlib.crc32(it["id"].encode())])
            rec = {"id": it["id"], "row": it["row"], "trials": []}
            for t in TL_NAMES:
                c = q[t]
                nmax, n = int(c.max()), len(c)
                if len(L) < nmax + 5000:
                    continue
                wts = D.number_weights(c, nmax)
                for sl in LETTER_SLIPS:
                    for _ in range(N_LETTER[cls]):
                        nums = np.arange(1, nmax + 1, dtype=np.int64)
                        ev = rng.random(nmax) < sl / 1000.0
                        step = np.where(ev, rng.choice([-1, 1], nmax), 0)
                        offs = np.maximum(0, nums - 1 + np.cumsum(step))
                        a0 = int(rng.integers(0, max(1, len(L) - LETTER_SLICE)))
                        S_ = L[a0:a0 + LETTER_SLICE]
                        p0 = int(rng.integers(100, len(S_) - int(offs.max()) - 200))
                        cs = D.encode(M1.draw_plain(PL, n, rng), S_[p0:], nums, offs, wts, rng)
                        sc = slide_scores(S_, cs, P4)
                        lo, hi = max(0, p0 - SLIDE_WIN), min(len(sc) - 1, p0 + SLIDE_WIN)
                        z = (float(sc[lo:hi + 1].max()) - float(sc.mean())) / (float(sc.std()) + 1e-12)
                        rec["trials"].append({"target": t, "slips_per_1000": sl, "z": round(z, 3), "n_slips": int(ev.sum())})
            fo.write(json.dumps(rec) + "\n")
            fo.flush()
            if it["kind"] != "tei" or n_it % 30 == 0:
                log(f"lpower {it['id']} {round(time.time() - t0)}s")
    log("lpower done")


def power_rows():
    rows, seen = [], set()
    for f in sorted(DER.glob("power.part*.jsonl")):
        for r in jl(f):
            k = (r["id"], r["arm"], r["target"])
            if k not in seen and r["arm"] != "END":
                seen.add(k)
                rows.append(r)
    return rows


# =========================================================================== OCR-tolerant matcher (OCR rows)
# M8.8's matcher as M8.36b applied it to book-length texts: scan units of 24,000 starts; in every
# window of 60 starts the best exact-count start is refined against word splits, merges, drops and
# insertions and Beale's marker slips; rz = the refined z standardized within the unit; threshold =
# GPD fit above the null's 0.99 quantile, bootstrap upper 95%, at alpha_g / 3 per cipher over K windows.
O_TARGETS = ("B3", "B1_part2", "B1")
O_CONVS = {"B3": ("hs1", "hs2"), "B1_part2": ("hs1",), "B1": ("hs1",)}      # streams the matcher's null is drawn from
O_SCAN_CONVS = {"B3": ("hs1",), "B1_part2": ("hs1",), "B1": ("hs1",)}        # streams the matcher scans: hyphenated word = 1.
# A count that takes a hyphenated word as two differs from it by one split per hyphenated word (0.3% of
# the words here), which is the kind of offset event the matcher follows; the exact-count pipeline scans
# both conventions.
O_NULL_SHARE = 0.10
O_NULL_EXTRA = {"B1": 0.20}   # a second draw for B1 (whole): at 10% its tail fit was unstable (upper bound 12.0 against a point
#                               estimate of 8.3 on the OCR rows), so its null was enlarged to 30% of the units before the freeze
O_ALPHA = ALPHA_G / len(O_TARGETS)
O_N_SYN, O_N_NAT = 3, 3
O_MIN_POWER = 0.10        # a cipher is scanned with the matcher only if its pooled control power reaches this
_OW = {}


def ocr_items():
    return [it for it in items() if it["row"] in OCR_ROWS]


def ostream(it, conv):
    from beale.m6_keysearch import word_initials
    key = (it["id"], conv)
    if key not in _OW:
        if len(_OW) > 3:
            _OW.clear()
        _OW[key] = np.ascontiguousarray(word_initials(running(it), conv == "hs2"), np.int64)
    return _OW[key]


def cmd_oinv(args):
    """Scan units and windows of the matcher per text, convention and cipher: every row."""
    from beale import m836b_ocr_tolerant as M2
    q = targets_quad()
    rows = []
    for it in items():
        r = {"id": it["id"], "row": it["row"], "n": {}}
        for conv in ("hs1", "hs2"):
            n = len(ostream(it, conv))
            r["n"][conv] = n
            for t in O_TARGETS:
                if conv in O_CONVS[t]:
                    us = M2.units(n, int(q[t].max()))
                    r[f"{t}|{conv}"] = {"units": len(us), "windows": int(sum(-(-x // 60) for _, x in us))}
        rows.append(r)
    K = {t: int(sum(r[f"{t}|{c}"]["windows"] for r in rows for c in O_SCAN_CONVS[t])) for t in O_TARGETS}
    NU = {t: int(sum(r[f"{t}|{c}"]["units"] for r in rows for c in O_SCAN_CONVS[t])) for t in O_TARGETS}
    by_row = {row: {t: int(sum(r[f"{t}|{c}"]["units"] for r in rows if r["row"] == row for c in O_SCAN_CONVS[t])) for t in O_TARGETS}
              for row in ROWS}
    jdump({"t": now(), "K": K, "units": NU, "units_by_row": by_row, "scan_convs": O_SCAN_CONVS, "items": rows}, DER / "oinv.json", indent=1)
    log(f"oinv: K {K}, units {NU}")


def cmd_onull(args):
    """Per cipher: synthetic ciphers shaped like it (newspapers_scan.synth_cipher: its length and
    number distribution, English plaintext, Beale-style slips, keyed on a pool book that is none of
    these texts) scanned over a random 10% of the (text, convention, unit) triples, drawn separately
    for the OCR rows (default) and for the hand-keyed rows (--rows keyed). Resumable per cipher and
    worker (--part i/n over the triples); `ofit` merges both strata and fits."""
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    from beale import newspapers_scan as NS
    q = targets_quad()
    keyed = args.rows == "keyed"          # the second stratum: the hand-keyed rows (the first is the OCR rows)
    its = [it for it in items() if it["row"] in KEYED_ROWS] if keyed else ocr_items()
    tag = "keyed.part" if keyed else "part"
    inv = {r["id"]: r for r in jload(DER / "oinv.json")["items"]}
    P = M2.pool(-5)
    part, nparts = (int(x) for x in args.part.split("/"))
    for t in (args.targets.split(",") if args.targets else O_TARGETS):
        ti = O_TARGETS.index(t)
        rng0 = np.random.default_rng([SEED, 31, ti] + ([7] if keyed else []))
        maxc = int(q[t].max())
        triples = [(i, conv, k) for i, it in enumerate(its) for conv in O_CONVS[t]
                   for k in range(inv[it["id"]][f"{t}|{conv}"]["units"])]
        pick = sorted(triples[j] for j in rng0.choice(len(triples), int(round(O_NULL_SHARE * len(triples))), replace=False))
        if O_NULL_EXTRA.get(t):      # appended after the first draw, so the first draw's units and seeds stay as they were
            first = set(pick)
            rest = [x for x in triples if x not in first]
            rng1 = np.random.default_rng([SEED, 35, ti] + ([7] if keyed else []))
            pick += sorted(rest[j] for j in rng1.choice(len(rest), min(len(rest), int(round(O_NULL_EXTRA[t] * len(triples)))), replace=False))
        outp = DER / f"onull_{t}.{tag}{part}.jsonl"
        done = {(r["i"], r["conv"], r["unit"]) for f in DER.glob(f"onull_{t}.{tag}*.jsonl") for r in jl(f)}
        t0 = time.time()
        with outp.open("a") as fo:
            for c, (i, conv, k) in enumerate(pick):
                if c % nparts != part or (i, conv, k) in done:
                    continue
                if STOP.exists():
                    log("onull: STOP")
                    return
                rng = np.random.default_rng([SEED, 32, ti, c] + ([7] if keyed else []))
                W = ostream(its[i], conv)
                a, n = M2.units(len(W), maxc)[k]
                cp = NP.OCRCipher(NS.synth_cipher(q[t], P, rng))
                r = NP.issue_scan(M2.unit_slice(W, a, n, cp.maxc), cp)
                kk = NP._dedupe(r)
                fo.write(json.dumps({"i": i, "id": its[i]["id"], "conv": conv, "unit": k,
                                     "rz": np.round(r["rz"][kk], 4).tolist(), "z_ref": np.round(r["z_ref"][kk], 3).tolist()}) + "\n")
                fo.flush()
                if c % 20 < nparts:
                    log(f"onull {t} part {part}: {c}/{len(pick)} units, {time.time() - t0:.0f}s")
        log(f"onull {t} part {part} done")


def cmd_ofit(args):
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers_scan as NS
    inv = jload(DER / "oinv.json")
    out = {}
    for t in O_TARGETS:
        rows = [r for f in sorted(DER.glob(f"onull_{t}.*jsonl")) for r in jl(f)]
        if not rows:
            continue
        rz = np.concatenate([np.asarray(r["rz"], float) for r in rows])
        g = NS.gpd_threshold(rz, inv["K"][t], alpha=O_ALPHA)
        out[t] = {"K": inv["K"][t], "alpha": O_ALPHA, "null_units": len(rows), "null_candidates": int(len(rz)),
                  "null_max": float(rz.max()), "rz_T_point": g["T_point"], "rz_T_up95": g["T_up95"], "gpd": g,
                  "units_by_row": dict(Counter(r["id"].split(".")[0] for r in rows))}
    jdump(out, DER / "othresholds.json", indent=1)
    log("ofit: " + json.dumps({t: [round(v["rz_T_point"], 3), round(v["rz_T_up95"], 3), round(v["null_max"], 3)] for t, v in out.items()}))


def cmd_ocontrols(args):
    """Planted keys for the matcher, per OCR text and cipher (resumable; --part i/n), hyphenated = 1.
    natural: numbered on the clean reprint the text aligns to, searched in the unit that holds its
    first word. synthetic: a clean pool-book slice numbered Beale's way, re-noised at the text's
    measured rates (newspapers.ocr_noise) and spliced into one of the text's units. Each trial stores
    the rz of the best candidate that recovers at least 25% of the plaintext (newspapers.KEY_ACC)."""
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    from beale.drift_refine import DOI_SLIP_RATE, encode, number_weights, slipped_numbering
    from beale.m6_keysearch import word_initials
    q = targets_quad()
    RT, pooled = rates()
    its = ocr_items()
    part, nparts = (int(x) for x in args.part.split("/"))
    P = M2.pool(-6)
    outp = DER / f"ocontrols.part{part}.jsonl"
    tg = args.targets.split(",") if args.targets else list(O_TARGETS)
    t0 = time.time()
    with outp.open("a") as fo:
        for n_it, it in enumerate(its):
            if n_it % nparts != part:
                continue
            done = {(r["id"], r["arm"], r["target"]) for f in sorted(DER.glob("ocontrols.part*.jsonl")) for r in jl(f)}
            if all((it["id"], "synthetic", t) in done for t in tg):
                continue
            if STOP.exists():
                log("ocontrols: STOP")
                return
            tid, rt = it["id"], RT[it["id"]]
            W0 = ostream(it, "hs1")
            ap = DER / "align" / f"{tid}.npz"
            al = np.load(ap, allow_pickle=False) if ap.exists() else None
            refW = {}
            for t in tg:
                c = q[t]
                n, nmax = len(c), int(c.max())
                wts = number_weights(c, nmax)
                us = M2.units(len(W0), nmax)
                rng = np.random.default_rng([SEED, 33, zlib.crc32(tid.encode()), O_TARGETS.index(t)])
                if (tid, "natural", t) not in done and al is not None and len(al["seg"]) and us:
                    seg, ma_all, refn = al["seg"], al["ma"], [str(x) for x in al["refs"]]
                    offs = np.concatenate([[0], np.cumsum(seg[:, 1] - seg[:, 0])])
                    cand = []
                    for si, (i0, i1, j0, j1, ri, _, _) in enumerate(seg):
                        ma = ma_all[offs[si]:offs[si + 1]]
                        ok = np.nonzero(ma >= 0)[0]
                        js = ma[ok] + j0
                        keep = js + nmax + 120 < j1
                        cand += [(si, int(i0 + a_), int(j)) for a_, j in zip(ok[keep][::7], js[keep][::7])]
                    rows = []
                    for trial in range(O_N_NAT if cand else 0):
                        si, i_true, j_s = cand[int(rng.integers(len(cand)))]
                        name = refn[int(seg[si][4])]
                        if name not in refW:
                            refW[name] = np.ascontiguousarray(word_initials(ref_text(name)), np.int64)
                        Wb = refW[name]
                        nums, words, _ = slipped_numbering(nmax, DOI_SLIP_RATE, rng)
                        k = M2.unit_of(us, i_true)
                        if j_s + int(words.max()) + 1 >= len(Wb) or k is None:
                            continue
                        L = P.letters(int(rng.integers(len(P))))
                        b = int(rng.integers(0, len(L) - n))
                        pl = L[b:b + n]
                        cs = encode(pl, Wb[j_s:], nums, words, wts, rng)
                        a, nn = us[k]
                        rows.append(dict(M2._key_stats(M2.unit_slice(W0, a, nn, nmax), NP.OCRCipher(cs), pl), ref=name,
                                         seg_rate=round(int(seg[si][6]) / max(1, int(seg[si][5])), 5)))
                    fo.write(json.dumps({"id": tid, "row": it["row"], "arm": "natural", "target": t, "n": len(rows), "trials": rows}) + "\n")
                    fo.flush()
                if (tid, "synthetic", t) not in done:
                    rows = []
                    for trial in range(O_N_SYN if us else 0):
                        while True:
                            ih, ip = (int(x) for x in rng.choice(len(P), 2, replace=False))
                            A = P.arrays(ih)
                            if len(A[0]) > nmax + 3000:
                                break
                        a0 = int(rng.integers(0, len(A[0]) - nmax - 500))
                        key = NP.sub(A, a0, a0 + nmax + 400)
                        L = P.letters(ip)
                        b = int(rng.integers(0, len(L) - n))
                        pl = L[b:b + n]
                        nums, words, _ = slipped_numbering(nmax, DOI_SLIP_RATE, rng)
                        if words.max() >= len(key[0]):
                            continue
                        cs = encode(pl, key[0], nums, words, wts, rng)
                        Wk, _ = NP.ocr_noise(key, rt["r"], garble=rt["g"], seed=int(rng.integers(2 ** 31)))
                        a, nn = us[int(rng.integers(len(us)))]
                        U = M2.unit_slice(W0, a, nn, nmax).copy()
                        if len(U) < len(Wk) + 1200:
                            continue
                        at = int(rng.integers(500, len(U) - len(Wk) - 500))
                        U = np.concatenate([U[:at], Wk, U[at + len(Wk):]])
                        rows.append(M2._key_stats(np.ascontiguousarray(U, np.int64), NP.OCRCipher(cs), pl))
                    fo.write(json.dumps({"id": tid, "row": it["row"], "arm": "synthetic", "target": t, "r": rt["r"], "g": rt["g"],
                                         "measured": rt["measured"], "n": len(rows), "trials": rows}) + "\n")
                    fo.flush()
            log(f"ocontrols {tid} part {part} {','.join(tg)} {round(time.time() - t0)}s")


O_N_KEYED = {"keyed": 4, "single": 12, "issue": 1}


def cmd_kcontrols(args):
    """Planted keys for the matcher on the hand-keyed rows (resumable; --part i/n), hyphenated = 1; the
    Dispatch on its control sample. Arms as in the exact-count controls: natural (numbered on the
    row's other copy, searched in the unit of this text that holds its first word), drift (numbered on
    an edition simulated from this text at M8.25's drift), slip (numbered on this text). Beale's slips
    in every arm. Each trial stores the rz of the best candidate that recovers at least 25% of the
    plaintext."""
    from beale import m835_wikisource as M5
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    from beale.drift_refine import DOI_SLIP_RATE, encode, number_weights, slipped_numbering
    from beale.m6_keysearch import word_initials
    q = targets_quad()
    its = [it for it in power_items() if it["row"] in KEYED_ROWS]
    part, nparts = (int(x) for x in args.part.split("/"))
    P = M2.pool(-6)
    outp = DER / f"ocontrols.keyed.part{part}.jsonl"
    done = {(r["id"], r["arm"], r["target"]) for f in sorted(DER.glob("ocontrols.keyed.part*.jsonl")) for r in jl(f)}
    t0 = time.time()
    with outp.open("a") as fo:
        for n_it, it in enumerate(its):
            if n_it % nparts != part or all((it["id"], "slip", t) in done for t in O_TARGETS):
                continue
            if STOP.exists():
                log("kcontrols: STOP")
                return
            tid, k_tr = it["id"], O_N_KEYED[power_class(it)]
            W0 = ostream(it, "hs1")
            ap = DER / "align" / f"{tid}.npz"
            al = np.load(ap, allow_pickle=False) if ap.exists() else None
            refW = {}
            for t in O_TARGETS:
                c = q[t]
                n, nmax = len(c), int(c.max())
                wts = number_weights(c, nmax)
                us = M2.units(len(W0), nmax)
                rng = np.random.default_rng([SEED, 34, zlib.crc32(tid.encode()), O_TARGETS.index(t)])

                def plain():
                    L = P.letters(int(rng.integers(len(P))))
                    b = int(rng.integers(0, len(L) - n))
                    return L[b:b + n]
                for arm in ("natural", "drift", "slip"):
                    rows = []
                    if (tid, arm, t) in done or not us or len(W0) < nmax + 700:
                        if (tid, arm, t) not in done:
                            fo.write(json.dumps({"id": tid, "row": it["row"], "arm": arm, "target": t, "n": 0, "trials": []}) + "\n")
                        continue
                    if arm == "natural":
                        cand = []
                        if al is not None and len(al["seg"]):
                            seg, ma_all, refn = al["seg"], al["ma"], [str(x) for x in al["refs"]]
                            offs = np.concatenate([[0], np.cumsum(seg[:, 1] - seg[:, 0])])
                            for si, (i0, i1, j0, j1, ri, _, _) in enumerate(seg):
                                ma = ma_all[offs[si]:offs[si + 1]]
                                ok = np.nonzero(ma >= 0)[0]
                                js = ma[ok] + j0
                                keep = js + nmax + 120 < j1
                                cand += [(si, int(i0 + a_), int(j)) for a_, j in zip(ok[keep][::7], js[keep][::7])]
                        for _ in range(k_tr if cand else 0):
                            si, i_true, j_s = cand[int(rng.integers(len(cand)))]
                            name = refn[int(seg[si][4])]
                            if name not in refW:
                                refW[name] = np.ascontiguousarray(word_initials(ref_text(name)), np.int64)
                            Wb = refW[name]
                            nums, words, _ = slipped_numbering(nmax, DOI_SLIP_RATE, rng)
                            k = M2.unit_of(us, i_true)
                            if j_s + int(words.max()) + 1 >= len(Wb) or k is None:
                                continue
                            pl = plain()
                            cs = encode(pl, Wb[j_s:], nums, words, wts, rng)
                            a, nn = us[k]
                            rows.append(dict(M2._key_stats(M2.unit_slice(W0, a, nn, nmax), NP.OCRCipher(cs), pl), ref=name))
                    else:
                        for _ in range(k_tr):
                            nums, words, _ = slipped_numbering(nmax, DOI_SLIP_RATE, rng)
                            need = int(words.max()) + 1
                            if len(W0) - need - 300 <= 0:
                                continue
                            p0 = int(rng.integers(0, len(W0) - need - 300))
                            k = M2.unit_of(us, p0)
                            if k is None:
                                continue
                            pl = plain()
                            if arm == "drift":
                                E, _, _ = M5.apply_drift(W0, p0, need, M825_DRIFT10, rng)
                                cs = encode(pl, E, nums, words, wts, rng)
                            else:
                                cs = encode(pl, W0[p0:], nums, words, wts, rng)
                            a, nn = us[k]
                            rows.append(M2._key_stats(M2.unit_slice(W0, a, nn, nmax), NP.OCRCipher(cs), pl))
                    fo.write(json.dumps({"id": tid, "row": it["row"], "arm": arm, "target": t, "n": len(rows), "trials": rows}) + "\n")
                    fo.flush()
            if it["kind"] != "tei" or n_it % 20 < nparts:
                log(f"kcontrols {tid} part {part} {round(time.time() - t0)}s")


def ocontrol_rows():
    rows, seen = [], set()
    for f in sorted(DER.glob("ocontrols.*jsonl")):
        for r in jl(f):
            if (r["id"], r["arm"], r["target"]) not in seen:
                seen.add((r["id"], r["arm"], r["target"]))
                rows.append(r)
    return rows


# =========================================================================== power tables and bands
def band(power, eligible=True):
    if power is None:
        return "not tested"
    if power >= 0.80:
        return "closed" if eligible else "evidence against"
    return "evidence against" if power >= 0.50 else "too weak to decide"


def _cell(k, n):
    return {"found": int(k), "trials": int(n), "power": round(k / n, 3), "ci95": wilson(k, n)} if n else None


def power_tables(thr=None, othr=None):
    """Control power by row, cipher and arm for both statistics, and the band rule's inputs."""
    thr = thr or thresholds()
    othr = othr if othr is not None else (jload(DER / "othresholds.json") if (DER / "othresholds.json").exists() else {})
    Tz, Tg, fams = thr["word"]["threshold"], thr["refine"]["gain"], thr["families"]
    S0 = step0()
    RT, pooled = rates()
    P = power_rows()
    LP = jl(DER / "lpower.jsonl")
    arms = defaultdict(lambda: [0, 0])                 # (row, arm, target) -> [found, trials]
    per_text = defaultdict(dict)
    for r in P:
        if not r.get("n"):
            continue
        arm, t = r["arm"], r["target"]
        if arm.startswith("unit_"):
            T = (fams.get(arm.rsplit("_", 1)[0] + "_cont") or {}).get("threshold", {}).get(t)
            if T is None:
                continue
            k = sum(1 for x in r["trials"] if x["z"] >= T)
        elif arm == "wrestart":
            T = (fams.get("word_restart") or {}).get("threshold", {}).get(t)
            if T is None:
                continue
            k = sum(1 for x in r["trials"] if x["z"] >= T)
        else:
            k = sum(1 for x in r["trials"] if (x["z"] is not None and x["z"] >= Tz)
                    or (x.get("gain") is not None and t in Tg and x["gain"] >= Tg[t]))
        for row in (r["row"], "all"):
            arms[(row, arm, t)][0] += k
            arms[(row, arm, t)][1] += r["n"]
        per_text[(r["id"], t)][arm] = (k, r["n"])
    exact = {}
    for row in ROWS:
        ids = [i for i, x in S0.items() if x["row"] == row]
        W = sum(S0[i]["n_words"] for i in ids)
        d = {"texts": len(ids), "words": W, "rate": pooled.get(row), "targets": {}, "units": {}}
        for t in POWER_TARGETS:
            by = {arm: _cell(*arms[(row, arm, t)]) for arm in ("natural", "synthetic", "noslip", "exact", "drift", "slip")
                  if arms[(row, arm, t)][1]}
            if row in OCR_ROWS:
                k = n = w_el = 0
                for i in ids:
                    a_ = per_text.get((i, t), {})
                    use = a_.get("natural") if (a_.get("natural") and a_["natural"][1] >= MIN_NAT) else a_.get("synthetic")
                    if use:
                        k += use[0]
                        n += use[1]
                        if (a_.get("natural") and a_["natural"][1] >= MIN_NAT) or (RT.get(i, {}).get("measured") and RT[i]["r"] <= R_CLOSE):
                            w_el += S0[i]["n_words"]
                main = _cell(k, n)
                elig = w_el >= 0.8 * W
                basis = "natural control where the text has one (2 or more trials), else synthetic at its rates"
            else:
                cands = [("drift", by.get("drift"))]
                if row in SINGLE and by.get("natural") and by["natural"]["trials"] >= 12:
                    cands.append(("natural", by["natural"]))
                cands = [c for c in cands if c[1]]
                name, main = min(cands, key=lambda c: c[1]["power"]) if cands else (None, None)
                elig = True
                basis = f"the lower of the drift arm and the natural arm between two hand-keyed copies (here: {name})"
            d["targets"][t] = {"arms": by, "main": main, "basis": basis, "closure_eligible": bool(elig),
                               "band_if_no_hit": band(main["power"] if main else None, elig),
                               "band_exact_copy": band(by["slip"]["power"]) if by.get("slip") else None}
        for (rw, arm, t), (k, n) in sorted(arms.items()):
            if rw == row and (arm.startswith("unit_") or arm == "wrestart") and n:
                d["units"][f"{arm}|{t}"] = dict(_cell(k, n), band_if_no_hit=band(k / n, not arm.endswith("noisy") or row == "W026"))
        TL_ = (thr.get("letters") or {}).get(row, {}).get("threshold")
        d["letters"] = {}
        if TL_ is not None:
            for t in TL_NAMES:
                for sl in LETTER_SLIPS:
                    zs = [x["z"] for r in LP if r["row"] == row for x in r["trials"] if x["target"] == t and x["slips_per_1000"] == sl]
                    if zs:
                        k = sum(1 for z in zs if z >= TL_)
                        d["letters"][f"{sl}|{t}"] = dict(_cell(k, len(zs)), band_if_no_hit=band(k / len(zs)))
        exact[row] = d
    # ---- the OCR-tolerant matcher
    tol = {}
    OC = ocontrol_rows()

    def ocell(rs, T):
        n = sum(r["n"] for r in rs)
        k = sum(1 for r in rs for x in r["trials"] if x["rz_key"] is not None and x["rz_key"] >= T)
        return dict(_cell(k, n), key_recovered=sum(1 for r in rs for x in r["trials"] if x["rz_key"] is not None)) if n else None
    for row in ROWS:
        ids = [i for i, x in S0.items() if x["row"] == row]
        d = {"rate": pooled.get(row), "targets": {}}
        W = sum(S0[i]["n_words"] for i in ids)
        w_meas = sum(S0[i]["n_words"] for i in ids if RT.get(i, {}).get("measured"))
        d["share_words_measured"] = round(w_meas / max(1, W), 3)
        for t in O_TARGETS:
            if t not in othr:
                continue
            T = othr[t]["rz_T_up95"]
            by = {arm: ocell([r for r in OC if r["row"] == row and r["arm"] == arm and r["target"] == t and r["n"]], T)
                  for arm in ("natural", "synthetic", "drift", "slip")}
            by = {a_: v for a_, v in by.items() if v}
            if row in OCR_ROWS:
                k_m = n_m = 0
                for i in ids:
                    nat = next((r for r in OC if r["id"] == i and r["arm"] == "natural" and r["target"] == t and r["n"] >= MIN_NAT), None)
                    use = nat or next((r for r in OC if r["id"] == i and r["arm"] == "synthetic" and r["target"] == t and r["n"]), None)
                    if use:
                        n_m += use["n"]
                        k_m += sum(1 for x in use["trials"] if x["rz_key"] is not None and x["rz_key"] >= T)
                main = _cell(k_m, n_m)
                rr = (pooled.get(row) or {}).get("r")
                elig = rr is not None and rr <= R_CLOSE and w_meas >= 0.8 * W
                exact_copy = None
            else:
                cands = [("drift", by.get("drift"))]
                if row in SINGLE and by.get("natural") and by["natural"]["trials"] >= 12:
                    cands.append(("natural", by["natural"]))
                cands = [c for c in cands if c[1]]
                main = min(cands, key=lambda c: c[1]["power"])[1] if cands else None
                elig = True
                exact_copy = band(by["slip"]["power"]) if by.get("slip") else None
            d["targets"][t] = {"arms": by, "main": main, "band_if_no_hit": band(main["power"] if main else None, elig),
                               "band_exact_copy": exact_copy}
        tol[row] = d
    # ---- the statistic each row's band rests on, per cipher: the one with the higher control power
    choice = {}
    for row in ROWS:
        choice[row] = {}
        for t in POWER_TARGETS:
            e = exact[row]["targets"].get(t, {})
            o = tol[row]["targets"].get(t, {})
            pe = e.get("main", {}).get("power") if e.get("main") else None
            po = o.get("main", {}).get("power") if o.get("main") else None
            use = "OCR-tolerant matcher" if (po is not None and (pe is None or po > pe)) else "exact count"
            src = o if use.startswith("OCR") else e
            be, bo = e.get("band_exact_copy"), o.get("band_exact_copy")
            order = ["too weak to decide", "evidence against", "closed"]
            best_copy = max([b_ for b_ in (be, bo) if b_ in order], key=order.index, default=None)
            choice[row][t] = {"exact_power": pe, "tolerant_power": po, "statistic": use, "band_if_no_hit": src.get("band_if_no_hit"),
                              "band_exact_copy": best_copy}
    pooled_o = {}
    for t in O_TARGETS:
        cs_ = [tol[r]["targets"][t]["main"] for r in ROWS if t in tol[r]["targets"] and tol[r]["targets"][t]["main"]]
        pooled_o[t] = _cell(sum(c["found"] for c in cs_), sum(c["trials"] for c in cs_))
    return {"exact": exact, "tolerant": tol, "choice": choice, "tolerant_pooled": pooled_o,
            "all_arms": {f"{arm}|{t}": _cell(k, n) for (rw, arm, t), (k, n) in sorted(arms.items()) if rw == "all" and n}}


# =========================================================================== freeze
BAND_RULE = (
    "Per row and cipher, if nothing survives the acceptance rule. OCR rows (W005, W006, W007, W016): the control is the "
    "natural one where the text has it (key numbered on the clean reprint, 2 or more trials), else the synthetic one at "
    "the text's rates; trials pooled over the row. Exact count: closed needs power >= 0.80 and at least 80% of the row's "
    "words in texts with a natural control or a measured event rate <= 1.25%. OCR-tolerant matcher: closed needs power "
    ">= 0.80, the row's measured event rate <= 1.25% (M8.8's rule) and at least 80% of the row's words in texts whose "
    "rate was measured on a clean reprint. The row takes the band of the statistic with the "
    "higher control power for that cipher. Hand-keyed rows (W021, W023, W024, W025, W026), either statistic: the band "
    "is that of the drift arm (Beale's slips and an edition that differs at M8.25's rate), or of the natural arm if that "
    "is lower and the row's other copy is hand-keyed (W024, W025, W026); the row takes the statistic with the higher "
    "power. The slip arm (Beale's slips, a key numbered on this very text) gives the band for a key made from this "
    "copy's text and is stated beside it. Power >= 0.80 without the "
    "closure condition, or 0.50-0.80: evidence against; below 0.50: too weak to decide. Unit rules: the slip arm for a "
    "key numbered on this copy's units; the noisy arm cannot close a rule where its rate is assumed. Any value at or "
    "above its threshold is a candidate, not a find: it is recorded with its decode and goes to acceptance rule A2 "
    "(held-out halves), then A3-A7.")


COVERAGE_NOTE = (
    "What a band covers. A hand-keyed row's band is for a key numbered on a printing whose text differs from this "
    "transcription at the rate M8.25 measured between hand-keyed editions (0.033 events per 10 words), with Beale's slips; "
    "for W024, W025 and W026 it is also held to the natural control between two hand-keyed copies (measured drift 0.06-0.08 "
    "events per 10 words). It does not cover a count that takes in what the builders left out: Hening's side notes, the "
    "running heads, the web author's notes. For Hening the natural control keyed on the Internet Archive OCR, which runs the "
    "side notes into the lines and has its own OCR error (0.32 events per 10 words between the two copies), is found far "
    "less often and is reported beside the band; it is a lower bound, not the band. An OCR row's band is for a key "
    "numbered on a clean printing of the same text and read through this OCR; no OCR row can be closed here, because the "
    "rate was measured on under 80% of the row's words or is above 1.25%.")


def cmd_freeze(args):
    if FROZEN.exists() and not args.force:
        raise SystemExit("already frozen")
    thr = thresholds()
    othr = jload(DER / "othresholds.json")
    pw = power_tables(thr, othr)
    RT, pooled = rates()
    al = align_rows()
    plan = {}
    for t in O_TARGETS:
        plan[t] = []
        for row in ROWS:
            c = pw["choice"][row].get(t) or {}
            po, pe = c.get("tolerant_power"), c.get("exact_power")
            if po is not None and po >= O_MIN_POWER and (pe is None or po > pe):
                plan[t].append(row)
    otargets = [t for t in O_TARGETS if plan[t]]
    S0 = step0()
    out = {"frozen_at": time.strftime("%Y-%m-%d %H:%M:%S %Z"), "workstream": "M8.37 (H253)",
           "texts": len(S0), "words_hs1": int(sum(r["n_words"] for r in S0.values())),
           "targets": {"B3": "618 numbers, max 975", "B1": "520 numbers, max 2906",
                       "B1_in_key": "B1's numbers <= 1312 (Beale's Declaration numbering ends at 1312)",
                       "B1_part2": "B1[206:], 314 numbers, max 2906; B1[207:] is the same sequence less its first number, so "
                                   "its decode at every start is B1 part 2's less one letter: not scanned separately",
                       "B1_part1": "B1[:206], alphabet-walk statistic only (as the Gutenberg scan)"},
           "alpha": {"family_wise": ALPHA_FW, "groups": STAT_GROUPS, "per_group": ALPHA_G},
           "thresholds": {"word_z": thr["word"]["threshold"], "word": thr["word"], "letters": thr["letters"],
                          "families": thr["families"],
                          "N_unit_continuous": thr["N_unit_continuous"], "N_restart": thr["N_restart"], "refine": thr["refine"],
                          "rz": othr, "h235": "p <= alpha_g / number of item-run tests in this pass",
                          "alphabet_walk": "No null was run for the alphabet-walk statistic on these texts; it takes the "
                                           "word threshold. Lists in alphabetical order (indexes, rosters, tables of "
                                           "names) produce alphabet walks by construction (acceptance rule A4 and B3). A "
                                           "value above the threshold is recorded with its tags as a possible construction "
                                           "source (claim type B, which needs rule B2, not run here) and is not a "
                                           "decipherment candidate."},
           "rates": {"per_row": pooled, "per_text": RT,
                     "align": {k: {x: v.get(x) for x in ("clean", "ia", "web", "pg", "control_pair", "control_refs", "lines", "tried")}
                               for k, v in al.items()}},
           "power": pw,
           "oscan_targets": otargets, "oscan_plan": plan,
           "statistic_rule": "Every row gets the exact-count pipeline (word counts under two or three hyphen conventions, "
                             "alphabet walk, letter counts, unit rules, slip refinement): the letter-count and unit rules exist "
                             "only there. A row is also scanned with M8.8's OCR-tolerant matcher for a cipher when the matcher's "
                             f"control power there is at least {O_MIN_POWER} and higher than the exact count's. The reason is the "
                             "measured power of the exact count: on the OCR rows it finds a slipped key about one time in eight "
                             "for B3 and almost never for B1; on the hand-keyed rows Beale's own slips and edition drift cost it "
                             "most of its power too, and the matcher follows offset events whatever their cause. Per row and "
                             "cipher the band is that of the statistic with the higher control power. The matcher's thresholds "
                             "are set for the windows of all rows, scanned or not.",
           "found_rule": f"Exact count: the best start within {SLIDE_WIN} words of the true start has z >= the word threshold, or "
                         f"is among the text's top {REFINE_TOP} raw starts and refines to gain >= the gain threshold (B3, B1 "
                         f"part 2; texts of >= {REFINE_MIN_WORDS:,} words). Units: z >= the family threshold within {UNIT_WIN} "
                         "units of the true start. Restart: z at the cut itself >= the restart threshold. Matcher: a candidate "
                         "that recovers at least 25% of the planted plaintext has rz >= the cipher's threshold in the unit "
                         "that holds the key.",
           "band_rule": BAND_RULE, "coverage_note": COVERAGE_NOTE,
           "module_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    jdump(out, FROZEN, indent=1)
    write_report()
    log(f"frozen at {out['frozen_at']}; matcher ciphers {otargets}")


def cmd_mark(args):
    h = subprocess.run(["git", "log", "-1", "--format=%H %cI", "--grep", "M8.37: threshold and control power frozen"],
                       cwd=ROOT, capture_output=True, text=True).stdout.strip()
    if not h:
        raise SystemExit("no freeze commit found")
    FREEZE_MARK.write_text(h + "\n")
    print(h)


def frozen_or_exit():
    if not FROZEN.exists() or not FREEZE_MARK.exists():
        raise SystemExit("freeze first (frozen.json and the freeze commit mark must exist)")
    return jload(FROZEN)


# =========================================================================== the real passes
def refine_top(W, c, Tg_t):
    """Slip refinement (drift_refine) of the text's top raw starts for one target and convention."""
    from beale import drift_refine as D
    from beale.m6_keysearch import P4, slide_scores
    sc = slide_scores(W, c, P4)
    cp = D.Cipher(c)
    mu, sd = float(sc.mean()), float(sc.std())
    st = np.argsort(sc)[::-1][:REFINE_TOP]
    out, profs = D.refine_batch(W, cp, st)
    rs = [D.summarise(W, cp, int(s_), out[j], profs[j], D.DEFAULTS["pen"], mu, sd) for j, s_ in enumerate(st)]
    best = max(rs, key=lambda r: r["gain"])
    return {**{k: (round(best[k], 3) if isinstance(best[k], float) else best[k]) for k in ("start", "z_raw", "z_const", "z_ref", "gain", "slips")},
            "decoded": best["decode"][:120], "above_threshold": bool(best["gain"] >= Tg_t)}


def scan_extra(it, fams, Tg):
    """What period_corpora.scan_doc does not run: the unit kinds beyond the plain line stream
    (continuous), every unit kind restarting at the top, per page and per section, word counts that
    restart at the same cuts (non-TEI), and slip refinement of the top raw starts (all texts)."""
    from beale import period_units as PU
    from beale.gutenberg_scan import triage
    from beale.m6_keysearch import P4, slide_scores, tokenize
    q = targets_quad()
    TL = {t: q[t] for t in TL_NAMES}
    rec, hits = {"units": {}, "word_restart": {}, "refine": {}}, []

    def T(fam, t):
        v = fams.get(fam, {}).get("threshold", {}).get(t)
        return v if v is not None else 7.0
    S_ = word_streams(it)
    if it["kind"] != "tei":
        text = item_text(it)
        units, info = build_units(it, text)
        pc_line = "line" if "line" in units else "para"        # the stream scan_doc scans as its line units
        for uk, us in units.items():
            if len(us) < 975:
                rec["units"][uk] = {"n": len(us)}
                continue
            U = PU.initials(us)
            ur = {"n": len(us), "cont": {}, "restart": {}}
            fc, fr = f"unit_{uk}_cont", f"unit_{uk}_restart"
            if uk != pc_line:
                for t, r in PU.scan_stream(U, TL)["quad"].items():
                    if r is None:
                        continue
                    dec = PU.decode_at(U, TL[t], r["start"])
                    ur["cont"][t] = {"z": r["z"], "start": r["start"], "n_starts": r["n_starts"], "decoded": PU.letters(dec[:120])}
                    if r["z"] >= min(T(fc, t), 5.0):
                        hits.append({"id": it["id"], "stat": fc, "target": t, "z": r["z"], "threshold": T(fc, t),
                                     "above_threshold": bool(r["z"] >= T(fc, t)), "start_unit": r["start"],
                                     "decoded": PU.letters(dec[:120]),
                                     "first_words": " ".join(u.first_word for u in us[r["start"] - 1: r["start"] + 19]),
                                     **PU.unit_triage(dec, U[r["start"] - 1: r["start"] - 1 + int(TL[t].max())])})
            for lvl in LEVELS:
                secs = [x for x in PU.section_starts(us, lvl) if x[0] is not None]
                for t, c in TL.items():
                    r = PU.restart_scan(U, c, secs) if secs else {}
                    if not r.get("n_sections"):
                        continue
                    dec = PU.decode_at(U, c, r["best_start"])
                    ur["restart"][f"L{lvl}_{t}"] = {**{k: r[k] for k in ("n_sections", "best_z", "best_section", "best_start")},
                                                    "decoded": PU.letters(dec[:120])}
                    if r["best_z"] >= T(fr, t):
                        hits.append({"id": it["id"], "stat": fr + f"_L{lvl}", "target": t, "z": r["best_z"], "threshold": T(fr, t),
                                     "above_threshold": True, "section": r["best_section"], "decoded": PU.letters(dec[:120]),
                                     **PU.unit_triage(dec, U[r["best_start"] - 1: r["best_start"] - 1 + int(c.max())])})
            rec["units"][uk] = ur
        t1 = running(it)
        for hs in (False, True):
            W = S_["hs2" if hs else "hs1"]
            ws, n_sum = word_cuts(it, text, info, hs)
            for t, c in TL.items():
                m = int(c.max())
                el = [(lab, s_) for lab, s_, n in ws if n >= m and s_ + m <= len(W)]
                if not el or len(W) < m:
                    continue
                sc = slide_scores(W, c, P4)
                zs = PU.z_at(sc, [s_ for _, s_ in el])
                b = int(np.argmax(zs))
                s0 = el[b][1]
                key = f"{'hs' if hs else 'h1'}_{t}"
                rec["word_restart"][key] = {"n_sections": len(el), "best_z": round(zs[b], 3), "best_start": s0 + 1,
                                            "section": el[b][0], "count_check": n_sum - len(W),
                                            "decoded": PU.letters(W[s0 + c - 1][:120])}
                if zs[b] >= T("word_restart", t):
                    hits.append({"id": it["id"], "stat": "word_restart", "hyphens": "split" if hs else "joined", "target": t,
                                 "z": round(zs[b], 3), "threshold": T("word_restart", t), "above_threshold": True,
                                 "start": s0 + 1, "section": el[b][0], "decoded": PU.letters(W[s0 + c - 1][:120]),
                                 **triage(W[s0 + c - 1], tokenize(t1, hs)[s0: s0 + m])})
    if len(S_["hs1"]) >= REFINE_MIN_WORDS:
        for hs in (False, True):
            W = S_["hs2" if hs else "hs1"]
            for t, c in TL.items():
                if len(W) < int(c.max()) + 50:
                    continue
                r = refine_top(W, c, Tg[t])
                rec["refine"][f"{'hs' if hs else 'h1'}_{t}"] = r
                if r["above_threshold"]:
                    hits.append({"id": it["id"], "stat": "refine", "hyphens": "split" if hs else "joined", "target": t,
                                 "gain": r["gain"], "threshold": Tg[t], "above_threshold": True, "start": r["start"],
                                 "z": r["z_ref"], "decoded": r["decoded"]})
    return rec, hits


def cmd_scan(args):
    """The real exact-count pass (resumable; --part i/n). --dry: shuffled targets, outputs under dry/,
    allowed at any time (no key can fit a shuffled cipher)."""
    from beale import m836_period_targets as M1
    from beale import period_corpora as PC
    if args.dry:
        M1._dry_targets()
        out = DER / "dry"
        thr = thresholds() or {"families": {}, "refine": {"gain": {"B3": 3.5, "B1_part2": 3.4}}}
        fams, Tg = thr["families"], thr["refine"]["gain"]
    else:
        fz = frozen_or_exit()
        out = DER / "scan"
        fams, Tg = fz["thresholds"]["families"], fz["thresholds"]["refine"]["gain"]
    out.mkdir(parents=True, exist_ok=True)
    part, nparts = (int(x) for x in args.part.split("/"))
    resf, hitf = out / f"results.part{part}.jsonl", out / f"hits.part{part}.jsonl"
    done = {r["id"] for f in out.glob("results.part*.jsonl") for r in jl(f)}
    only = set(args.rows.split(",")) if args.rows else None
    todo = items()
    if args.dry:
        todo = [it for it in todo if in_sample(it, {r: 12 * v for r, v in NULL_EVERY.items()})]
    for n_it, it in enumerate(todo):
        if n_it % nparts != part or it["id"] in done or (only and it["row"] not in only):
            continue
        if STOP.exists():
            log("scan: STOP")
            return
        t0 = time.time()
        try:
            if it["kind"] == "tei":
                rec, hits = PC.scan_doc(it["id"], item_text(it), "tei", thr={"families": fams})
            else:
                text = item_text(it)
                f2 = dict(fams)
                if it["kind"] not in PRINTED_LINES:      # scan_doc's line units are this row's paragraphs
                    f2["unit_line_cont"], f2["unit_line_restart"] = fams.get("unit_para_cont", {}), fams.get("unit_para_restart", {})
                rec, hits = PC.scan_doc(it["id"], text, "ia_txt", thr={"families": f2})
                if it["kind"] not in PRINTED_LINES and "line" in rec.get("units", {}):
                    rec["units"]["para"] = rec["units"].pop("line")
                    for h in hits:
                        if h.get("stat", "").startswith("unit_line"):
                            h["stat"] = h["stat"].replace("unit_line", "unit_para")
                for h in hits:                           # scan_doc restarts the line count per form feed only
                    h["from"] = "scan_doc"
                rec.get("units", {}).get("line", {}).pop("restart", None)
                rec.get("units", {}).get("para", {}).pop("restart", None)
                hits = [h for h in hits if "_restart" not in h.get("stat", "")]
            if rec.get("status") != "too_short":
                ex, hx = scan_extra(it, fams, Tg)
                rec["extra"] = ex
                hits += hx
        except Exception as e:  # noqa: BLE001  keep going; the record says why
            rec, hits = {"id": it["id"], "status": "error", "error": repr(e)[:300]}, []
        rec["row"], rec["secs"] = it["row"], round(time.time() - t0, 1)
        with resf.open("a") as f:
            f.write(json.dumps(rec, default=float) + "\n")
        with hitf.open("a") as f:
            for h in hits:
                f.write(json.dumps(dict(h, row=it["row"]), default=float) + "\n")
        if it["kind"] != "tei" or n_it % 50 < nparts:
            log(f"scan{' (dry)' if args.dry else ''} {it['id']} words={rec.get('n_words')} hits={len(hits)} {rec['secs']}s")
    log(f"scan part {part} done")


def cmd_oscan(args):
    """The real OCR-tolerant pass over every unit of every text, for the ciphers the freeze lists
    (resumable per text; --part i/n). Keeps each unit's top 3 candidates and all with rz >= 4."""
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    fz = frozen_or_exit()
    q = targets_quad()
    part, nparts = (int(x) for x in args.part.split("/"))
    plan = fz["oscan_plan"]
    for t in (args.targets.split(",") if args.targets else fz["oscan_targets"]):
        if t not in fz["oscan_targets"]:
            raise SystemExit(f"{t} is not a matcher cipher in the frozen design")
        thr = fz["thresholds"]["rz"][t]["rz_T_up95"]
        cp = NP.OCRCipher(q[t])
        for conv in O_SCAN_CONVS[t]:
            outp = DER / "oscan" / f"{t}.{conv}.part{part}.jsonl"
            outp.parent.mkdir(parents=True, exist_ok=True)
            done = {r["id"] for f in (DER / "oscan").glob(f"{t}.{conv}.part*.jsonl") for r in jl(f)}
            for n_it, it in enumerate([x for x in items() if x["row"] in plan[t]]):
                if n_it % nparts != part or it["id"] in done:
                    continue
                if STOP.exists():
                    log("oscan: STOP")
                    return
                t0 = time.time()
                W = ostream(it, conv)
                rec = {"id": it["id"], "row": it["row"], "target": t, "conv": conv, "units": []}
                for k, (a, n) in enumerate(M2.units(len(W), cp.maxc)):
                    U = M2.unit_slice(W, a, n, cp.maxc)
                    r = NP.issue_scan(U, cp)
                    order = np.argsort(r["rz"])[::-1]
                    keep = [int(j) for j in order[:3]] + [int(j) for j in order[3:] if r["rz"][j] >= 4.0]
                    cands = []
                    for j in keep:
                        dec = NP.decode_profile(U, cp, int(r["starts"][j]), r["profs"][j])
                        cands.append({"rz": round(float(r["rz"][j]), 3), "z_ref": round(float(r["z_ref"][j]), 3),
                                      "z_const": round(float(r["z_const"][j]), 3), "start": a + int(r["implied"][j]) + 1,
                                      "window_start": a + int(r["starts"][j]) + 1, "slips": float(r["out"][j, 1]),
                                      "decode": "".join(chr(97 + x) if x >= 0 else "?" for x in dec)})
                    rec["units"].append({"unit": k, "first_start": a + 1, "n_starts": n, "n_cand": int(len(r["rz"])),
                                         "rz_max": cands[0]["rz"], "hit": bool(cands[0]["rz"] >= thr), "top": cands})
                rec["rz_max"] = max(u["rz_max"] for u in rec["units"]) if rec["units"] else None
                rec["secs"] = round(time.time() - t0, 1)
                with outp.open("a") as f:
                    f.write(json.dumps(rec) + "\n")
                if it["kind"] != "tei" or n_it % 50 < nparts:
                    log(f"oscan {t} {conv} {it['id']} units={len(rec['units'])} rz_max={rec['rz_max']} {rec['secs']}s")
    log(f"oscan part {part} done")


# =========================================================================== summaries, A2, report
def cmd_samples(args):
    """What the builders strip, shown on three pages each of Hening and the prayer book, and a slice of
    every other builder's output (for the report; no scoring)."""
    vf = verified_files()
    out = {"hening": [], "bcp": [], "builders": {}}
    hp = {p.name: p for p in vf["W023"]}
    for name in ("vol01-05.htm", "vol07-12.htm", "vol12-05.htm"):
        h = _Hening()
        h.feed(hp[name].read_text(encoding="cp1252", errors="replace"))
        h.close()
        h.para()
        kept = [x for x in h.out if x != "\f"]
        out["hening"].append({"file": name, "counts": dict(h.n), "kept_words": sum(len(x.split()) for x in kept),
                              "kept_first": [x[:160] for x in kept[:3]],
                              "dropped": {k: [x[:90] for x in v[:3]] for k, v in h.dropped.items()},
                              "margin_notes": [re.sub(r"\s+", " ", x).strip()[:90] for x in h.margin_buf[:3]]})
    bp = {p.name: p for p in vf["W025"]}
    for name in ("MP_1789.htm", "Baptism_1789.htm", "Burial_1789.htm"):
        h = _BCP()
        h.feed(bp[name].read_bytes().decode("cp1252", errors="replace"))
        h.close()
        h.para()
        out["bcp"].append({"file": name, "counts": dict(h.n), "kept_words": sum(len(x.split()) for x in h.out),
                           "kept_first": [x[:160] for x in h.out[:3]], "site": [x[:70] for x in h.site[:6]],
                           "notes": [x[:120] for x in h.notes[:3]]})
    for tid, a in (("W005.llsp001", 2000), ("W016.v1", 43891), ("W024", 102), ("W026", 2), ("W023.v12", 300)):
        it = next(i for i in items() if i["id"] == tid)
        out["builders"][tid] = [x.replace("\f", "<page>")[:120] for x in item_text(it).split("\n")[a:a + 6]]
    it = next(i for i in items() if i["id"] == "W021.D_018_105")
    out["builders"]["W021.D_018_105"] = running(it)[:600].split("\n")[:6]
    jdump(out, DER / "samples.json", indent=1)
    print(json.dumps(out, indent=1)[:3000])


def real_summary():
    fz = jload(FROZEN)
    res = [r for f in sorted((DER / "scan").glob("results.part*.jsonl")) for r in jl(f)]
    hits = [r for f in sorted((DER / "scan").glob("hits.part*.jsonl")) for r in jl(f)]
    Tz, Tg = fz["thresholds"]["word_z"], fz["thresholds"]["refine"]["gain"]
    TL_ = {row: v["threshold"] for row, v in fz["thresholds"]["letters"].items()}
    mx, above, alpha_above = {}, [], []

    def upd(fam, t, z, r, extra=None):
        if z is None:
            return
        for row in (r["row"], "all"):
            k = (fam, t, row)
            if k not in mx or z > mx[k]["z"]:
                mx[k] = {"z": round(float(z), 3), "id": r["id"], **(extra or {})}
    for r in res:
        if r.get("status") in ("error", "too_short"):
            continue
        for fam in ("quad", "quad_hs", "quad_eol", "alpha", "alpha_hs", "alpha_eol", "letters"):
            for t, v in (r.get(fam) or {}).items():
                if not v or v.get("z") is None:
                    continue
                upd(fam, t, v["z"], r, {"start": v.get("start")})
                T_ = (TL_.get(r["row"]) or Tz) if fam == "letters" else Tz
                if v["z"] >= T_:
                    (alpha_above if fam.startswith("alpha") else above).append(
                        {"id": r["id"], "row": r["row"], "stat": fam, "target": t, "z": v["z"], "start": v.get("start"), "threshold": T_})
        for src in (r.get("units") or {}, (r.get("extra") or {}).get("units") or {}):
            for uk, ur in src.items():
                for t, v in (ur.get("cont") or {}).items():
                    upd(f"unit_{uk}_cont", t, v.get("z"), r, {"start": v.get("start"), "decoded": v.get("decoded")})
                for k, v in (ur.get("restart") or {}).items():
                    upd(f"unit_{uk}_restart", k.split("_", 1)[1], v.get("best_z"), r, {"decoded": v.get("decoded"), "section": v.get("best_section")})
        wr = dict(r.get("word_restart") or {})
        wr.update((r.get("extra") or {}).get("word_restart") or {})
        for k, v in wr.items():
            upd("word_restart", k.split("_", 1)[1], v["best_z"], r, {"decoded": v.get("decoded"), "section": v.get("section"), "start": v.get("best_start")})
        for k, v in ((r.get("extra") or {}).get("refine") or {}).items():
            upd("refine_gain", k.split("_", 1)[1], v["gain"], r, {"decoded": v.get("decoded"), "start": v.get("start")})
    for h in hits:
        st = h.get("stat", "")
        if (st.startswith("unit_") or st.startswith("word_restart") or st == "refine") and h.get("above_threshold"):
            above.append(h)
    h235 = []
    for r in res:
        for row in r.get("h235") or []:
            for k, v in row.items():
                if isinstance(v, dict) and "p" in v:
                    h235.append({"id": r["id"], "row": r["row"], "test": k, "n_items": row.get("n_items"), **v})
    p_star = ALPHA_G / max(1, len(h235))
    return {"n_scanned": len(res), "errors": [r["id"] for r in res if r.get("status") == "error"],
            "too_short": [r["id"] for r in res if r.get("status") == "too_short"],
            "maxima": [{"family": k[0], "target": k[1], "row": k[2], **v} for k, v in sorted(mx.items())],
            "above_threshold": above, "alpha_above_threshold": alpha_above, "n_hits_logged": len(hits),
            "h235": {"n_tests": len(h235), "p_star": p_star, "flagged": [x for x in h235 if x["p"] <= p_star],
                     "best": sorted(h235, key=lambda x: x["p"])[:5]},
            "thresholds": {"word": Tz, "letters": TL_, "gain": Tg}}


def oscan_summary():
    fz = jload(FROZEN)
    rows = [r for f in sorted((DER / "oscan").glob("*.jsonl")) for r in jl(f)] if (DER / "oscan").exists() else []
    out = {"done": {}, "best": {}, "hits": [], "n_units": {}, "row_max": {}}
    for t in fz["oscan_targets"]:
        thr = fz["thresholds"]["rz"][t]["rz_T_up95"]
        for conv in O_SCAN_CONVS[t]:
            rs = [r for r in rows if r["target"] == t and r["conv"] == conv]
            key = f"{t}|{conv}"
            out["done"][key] = len(rs)
            out["n_units"][key] = sum(len(r["units"]) for r in rs)
            best = None
            for r in rs:
                if r["rz_max"] is None:
                    continue
                rk = f"{key}|{r['row']}"
                out["row_max"][rk] = max(out["row_max"].get(rk, -9.0), r["rz_max"])
                for u in r["units"]:
                    c = u["top"][0]
                    if best is None or c["rz"] > best["rz"]:
                        best = dict(c, id=r["id"], row=r["row"], unit=u["unit"], conv=conv, target=t)
                    for c2 in u["top"]:
                        if c2["rz"] >= thr:
                            out["hits"].append(dict(c2, id=r["id"], row=r["row"], unit=u["unit"], first_start=u["first_start"],
                                                    n_starts=u["n_starts"], conv=conv, target=t, threshold=thr))
            out["best"][key] = best
    return out


def stream_of(it, stat, hyphens=None):
    from beale import period_units as PU
    S_ = None
    if stat.startswith("unit_"):
        us, info, doc = unit_sets(it)
        return np.ascontiguousarray(PU.initials(us[stat.split("_")[1]]), np.int64)
    S_ = word_streams(it)
    if stat.startswith("letters"):
        return S_["letters"]
    if stat in ("quad_eol", "alpha_eol") or hyphens == "split_eol":
        return S_.get("eol", S_["hs2"])
    if stat in ("quad_hs", "alpha_hs") or hyphens == "split":
        return S_["hs2"]
    return S_["hs1"]


def decode_candidate(tid, stat, target, start):
    """Decode of a candidate of the real pass (used only after the freeze commit is marked)."""
    if start is None or not (FROZEN.exists() and FREEZE_MARK.exists()):
        return None
    it = next(i for i in items() if i["id"] == tid)
    W = stream_of(it, stat)
    c = targets_quad().get(target)
    if c is None:
        return None
    idx = start - 1 + c - 1
    return "".join(chr(97 + int(x)) for x in W[idx[idx < len(W)]])


def cmd_a2(args):
    """Acceptance rule A2 (held-out halves) for every candidate at or above a frozen threshold."""
    from beale import m836b_ocr_tolerant as M2
    from beale import newspapers as NP
    from beale.scan_triage import a2, zshuf
    frozen_or_exit()
    q = targets_quad()
    its = {it["id"]: it for it in items()}
    rng = np.random.default_rng(2)
    rows = []
    for h in real_summary()["above_threshold"]:
        c = q.get(h["target"])
        if c is None:
            continue
        S_ = stream_of(its[h["id"]], h["stat"], h.get("hyphens"))
        r = a2(np.ascontiguousarray(S_, np.int64), np.asarray(c, np.int64), rng)
        rows.append({**h, "a2": r, "a2_pass": all(x["z_heldout"] >= 3.0 for x in r), "decode": decode_candidate(h["id"], h["stat"], h["target"], h.get("start"))})
        log(f"a2 {h['id']} {h['stat']} {h['target']} {r}")
    orows = []
    for h in oscan_summary()["hits"]:
        c = q[h["target"]]
        W = ostream(its[h["id"]], h["conv"])
        U = M2.unit_slice(W, h["first_start"] - 1, h["n_starts"], int(c.max()))
        s_ = h["window_start"] - h["first_start"]
        half, zs = len(c) // 2, []
        for fit, test in ((c[:half], c[half:]), (c[half:], c[:half])):
            cpf = NP.OCRCipher(fit)
            out, profs = NP.ocr_refine_batch(U, cpf, [s_])
            near = np.abs(test[:, None] - cpf.unum[None, :]).argmin(1)
            idx = s_ + test - 1 + profs[0][near]
            idx = idx[(idx >= 0) & (idx < len(U))]
            zs.append(round(float(zshuf(U[idx], rng)), 2))
        orows.append(dict(h, a2_z=zs, a2_pass=all(z >= 3.0 for z in zs)))
        log(f"a2 matcher {h['id']} {h['target']} {h['conv']} rz {h['rz']}: held-out z {zs}")
    jdump({"exact": rows, "matcher": orows}, DER / "a2.json", indent=1)


TNAME = {"B3": "B3", "B1": "B1 (whole)", "B1_part2": "B1 part 2", "B1_in_key": "B1 numbers <= 1312", "B1_part1": "B1 part 1"}
FAM_LABEL = {"unit_line_cont": "printed line, continuous", "unit_line_restart": "printed line, restart (top, page, section)",
             "unit_para_cont": "paragraph or stanza, continuous", "unit_para_restart": "paragraph or stanza, restart",
             "unit_entry_cont": "numbered section or verse, continuous", "unit_entry_restart": "numbered section or verse, restart",
             "unit_p_cont": "Dispatch paragraph, continuous", "unit_p_restart": "Dispatch paragraph, restart per section",
             "unit_item_cont": "Dispatch list item, continuous", "unit_item_restart": "Dispatch list item, restart",
             "unit_l_cont": "Dispatch verse line, continuous", "unit_l_restart": "Dispatch verse line, restart",
             "word_restart": "word count restarting (top, page, chapter, piece, article; both hyphen conventions)"}


def _pw(v):
    return "-" if not v else f"{v['found']}/{v['trials']} = {v['power']:.2f} ({v['ci95'][0]:.2f}-{v['ci95'][1]:.2f})"


def _pct(x):
    return "-" if x is None else f"{100 * x:.2f}%"


def step0_md(S0, samples):
    by = defaultdict(lambda: defaultdict(int))
    for r in S0.values():
        b = by[r["row"]]
        b["texts"] += 1
        for k in ("n_words", "n_words_hs", "n_words_eol", "n_letters"):
            b[k] += r[k]
        b["ge20k"] += r["n_words"] >= REFINE_MIN_WORDS
        b["short_b1"] += not r["long_enough"]["B1"]
        for k, v in r["units"].items():
            b["u_" + k] += v
        b["sec"] += r.get("n_sections") or 0
        b["pages"] += r.get("n_pages") or 0
        for k, v in (r.get("builder") or {}).items():
            if isinstance(v, (int, float)):
                b["b_" + k] += v
    L = ["## Step 0: the texts (no scoring)", "",
         f"{len(S0):,} texts, **{sum(r['n_words'] for r in S0.values()):,} words** with a hyphenated word counted as one "
         f"({sum(r['n_words_hs'] for r in S0.values()):,} counted as two), {sum(r['n_letters'] for r in S0.values()):,} letters. "
         "A text is a volume (W005, W006, W007, W016, W023), an issue (W021) or the whole book (W024, W025, W026).", "",
         "| Row | Texts | Words (hyphen = 1) | Words (hyphen = 2) | Line-end pieces separate | Texts of 20,000+ words | Too short for B1 | "
         "Units | Pages / sections |", "|---|---|---|---|---|---|---|---|---|"]
    for row in ROWS:
        b = by[row]
        units = ", ".join(f"{k[2:]} {v:,}" for k, v in sorted(b.items()) if k.startswith("u_") and v)
        L.append(f"| {row} {RNAME[row]} | {b['texts']:,} | {b['n_words']:,} | {b['n_words_hs']:,} | "
                 f"{(format(b['n_words_eol'], ',') if b['n_words_eol'] != b['n_words_hs'] else '-')} | {b['ge20k']:,} | {b['short_b1']:,} | "
                 f"{units} | {b['pages']:,} / {b['sec']:,} |")
    L += ["", "**Builders** (one per format, standard-library parsers only; each checked by eye on the files named in "
          "`data/derived/period_web_scan/samples.json`):", "",
          "- **W005, W006, W007 (volume text files).** Kept as the Library of Congress gives them, less the modern reprint "
          f"notice at the head of a volume ({by['W005']['b_reprint_notice_lines']:,} lines in W005). Running heads, page numbers "
          "inside lines, footnotes and (in the *Journals*) the editors' notes stay in: the files carry no page or block marks "
          "to remove them by. Their cost is inside the measured rates.",
          f"- **W016 (ALTO pages).** Reading order and words as `newspapers_ocr.alto_text` (file order; these files carry no "
          f"hyphenation marks, so line-end hyphens are joined by the scan's own rule). The running head is dropped "
          f"({by['W016']['b_running_heads']:,} pages). The OCR runs each side note into the text line beside it; the word boxes "
          f"show the empty strip between the text and the note column, and the notes are dropped where it is found "
          f"({by['W016']['b_pages_with_gutter']:,} of {by['W016']['b_pages']:,} pages, {by['W016']['b_margin_words']:,} words). Footnotes stay in.",
          "- **W021 (TEI).** `period_tei.clean`, as the period-corpora scans: the header is dropped, the issue's text kept in "
          "document order with its `div` sections (page, section, article or advertisement).",
          f"- **W023 (HTML).** Dropped as site furniture: the navigation tables ({by['W023']['b_nav_words']:,} words). Dropped as "
          f"page furniture: the page numbers ({by['W023']['b_page_number_words']:,}) and running heads "
          f"({by['W023']['b_running_head_words']:,} words). Dropped from the running text: the marginal notes "
          f"({by['W023']['b_margin_note_words']:,} words). Kept: laws, headings, titles, footnotes; {by['W023']['b_pages']:,} printed "
          "pages are marked. One paragraph per line.",
          f"- **W024 (PDF, PyMuPDF).** {by['W024']['b_pages']} pages, line for line: head lines ({by['W024']['b_head_lines']}), "
          f"catchwords ({by['W024']['b_catchwords']}) and signature marks ({by['W024']['b_signature_marks']}) dropped, columns "
          "read left then right, long s and ligature glyphs spelled out, letter-spaced capitals closed up, drop capitals "
          "joined. **The PDF ends with the Selections of Psalms: it holds no Psalter**, so the Psalter's verse lines could "
          "not be scanned.",
          f"- **W025 (HTML).** Dropped: everything inside a colored table, row or cell (navigation, title bar, footer; "
          f"{by['W025']['b_site_words']:,} words) and the web author's collation notes and picture captions "
          f"({by['W025']['b_web_author_note_words']:,} words; a paragraph that names a year from 1786 on and a word such as "
          "'omitted', 'added', 'BCP'). The Psalter and the collects pages of this set are short indexes only. The 27 pages are "
          "joined in the book's order; each page is a section.",
          f"- **W026 (text).** The catalog header ({by['W026']['b_header_lines']} lines) and the site's back-matter indexes "
          f"({by['W026']['b_back_matter_lines']:,} lines) dropped; one verse line per line, one blank line between stanzas.", ""]
    if samples:
        L += ["**The stripping, shown on three pages each:**", ""]
        for x in samples["hening"]:
            d = x["dropped"]
            L.append(f"- Hening `{x['file']}`: kept {x['kept_words']:,} words, e.g. \"{x['kept_first'][-1][:110]}\"; dropped navigation "
                     f"{x['counts'].get('nav_words', 0)} words (\"{(d.get('navigation') or [''])[0][:40]}\"), running heads "
                     f"{x['counts'].get('running_head_words', 0)} (\"{(d.get('running head') or [''])[0][:50]}\"), page numbers "
                     f"{x['counts'].get('page_number_words', 0)}, marginal notes {x['counts'].get('margin_note_words', 0)} "
                     f"(\"{(x['margin_notes'] or [''])[0][:60]}\").")
        for x in samples["bcp"]:
            L.append(f"- Prayer book `{x['file']}`: kept {x['kept_words']:,} words, e.g. \"{x['kept_first'][-1][:100]}\"; dropped site text "
                     f"{x['counts'].get('site_words', 0)} words (\"{' / '.join(x['site'][:3])[:80]}\"), web author's notes "
                     f"{x['counts'].get('web_author_note_words', 0)} words"
                     + (f" (\"{x['notes'][0][:80]}\")." if x["notes"] else "."))
        L.append("")
    return L


def rates_md(fz):
    al = fz["rates"]["align"]
    pooled = fz["rates"]["per_row"]
    S0 = step0()
    L = ["## OCR error and drift between copies (measured before any scoring)", "",
         "Each text is aligned, stretch by stretch, to the copies that share its words (`edition_drift`'s aligner). "
         "**Events** are changes of the running word offset between the two (a split or merged word, a dropped or added "
         "word, a running head, a footnote, an edition difference), per word of the text. **Wrong initials** are words "
         "whose first letter differs at the aligned position.", "",
         "**OCR rows**, against clean texts the project holds (the Declaration, the Constitution, the inaugural addresses, "
         "Madison's, Monroe's and J. Q. Adams's messages, and the 338 Avalon documents of S39; a copy is tried when 30% of "
         "the 5-word sequences of some 2,000-word stretch of it are in the text). Edition differences are inside both figures.", "",
         "| Row | Texts with 1,000+ aligned words | Words aligned | Events per word | Wrong initials | Range of events per word over texts |",
         "|---|---|---|---|---|---|"]
    for row in OCR_ROWS:
        ids = [i for i, x in S0.items() if x["row"] == row]
        ms = [al[i]["clean"] for i in ids if i in al and al[i].get("clean") and al[i]["clean"]["words"] >= MIN_MEASURED_WORDS]
        p_ = pooled.get(row)
        rng_ = f"{100 * min(m['r'] for m in ms):.2f}%-{100 * max(m['r'] for m in ms):.2f}%" if ms else "-"
        L.append(f"| {row} {RNAME[row]} | {len(ms)} of {len(ids)} | {p_['words']:,} | {_pct(p_['r'])} | {_pct(p_['g'])} | {rng_} |"
                 if p_ else f"| {row} {RNAME[row]} | 0 of {len(ids)} | 0 | unmeasured | unmeasured | - |")
    L += ["", "A text with fewer than 1,000 aligned words takes its row's pooled rate and counts as unmeasured for the "
          "closure rule. For comparison, M8.36 measured 2.07% events and 7.56% wrong initials on Internet Archive OCR."]
    qf = DER / "quality.json"
    if qf.exists():
        Q = jload(qf)
        bits = []
        for row in OCR_ROWS:
            ok = lambda k: bool((al.get(k) or {}).get("clean") and al[k]["clean"]["words"] >= MIN_MEASURED_WORDS)  # noqa: E731
            m = [v for k, v in Q.items() if k.startswith(row) and v is not None and ok(k)]
            u = [v for k, v in Q.items() if k.startswith(row) and v is not None and not ok(k)]
            if m or u:
                bits.append(f"{row} {('%.1f%%' % (100 * float(np.median(m)))) if m else '-'} ({len(m)} measured) against "
                            f"{('%.1f%%' % (100 * float(np.median(u)))) if u else '-'} ({len(u)} unmeasured)")
        L += ["", "**Are the unmeasured volumes like the measured ones?** Median share of tokens that are not dictionary words "
              "(a rough OCR-quality figure that needs no clean copy; names and figures count against it): " + "; ".join(bits)
              + ". Where the unmeasured volumes score worse (tables, lists of names, accounts), the pooled rate understates "
              "their error and the row's power is an upper bound for them."]
    L += ["",
          "**Hand-keyed rows**: no OCR error. Where the project holds another copy, the two are aligned and the drift "
          "between them reported; an OCR copy brings its own OCR error into the figure.", "",
          "| Row | Other copy | Words aligned | Events per word | Events per 10 words | Wrong initials |", "|---|---|---|---|---|---|"]
    def line(row, label, d):
        if d and d.get("words"):
            L.append(f"| {row} | {label} | {d['words']:,} | {_pct(d['r'])} | {10 * d['r']:.3f} | {_pct(d['g'])} |")
    hen = defaultdict(lambda: [0, 0.0, 0.0])
    for i, a in al.items():
        if i.startswith("W023") and a.get("ia"):
            hen["x"][0] += a["ia"]["words"]
            hen["x"][1] += a["ia"]["events"]
            hen["x"][2] += a["ia"]["g"] * a["ia"]["words"]
    if hen["x"][0]:
        n_ = hen["x"][0]
        hv = sorted(i for i, a in al.items() if i.startswith("W023") and a.get("ia") and a["ia"]["words"] >= 20_000)
        line("W023 Hening", f"Internet Archive OCR of the same volumes (M8.36; {len(hv)} of 13 volumes align over 20,000+ words; "
             "that OCR alone measured 1.62% events and 5.94% wrong initials, and it runs the side notes into the text)",
             {"words": n_, "r": hen["x"][1] / n_, "g": hen["x"][2] / n_})
    for row, key, label in (("W024", "web", "W025, the 1789 text collated from later printings (hand-keyed)"),
                            ("W024", "pg", "Gutenberg 29622, the Church of England prayer book (another book: shared services only)"),
                            ("W024", "ia", "Internet Archive OCR of the 1814 and 1819 printings (M8.36)"),
                            ("W025", "web", "W024, the 1790 first edition (hand-keyed)"),
                            ("W025", "ia", "Internet Archive OCR of the 1814 and 1819 printings (M8.36)"),
                            ("W026", "pg", "Gutenberg 13166 and 13341, Watts's Psalms and Hymns (hand-keyed)"),
                            ("W026", "ia", "Internet Archive OCR of the 1808 and 1817 printings (M8.36)"),
                            ("W026", "lines", "the same Gutenberg copies, verse lines (events per line)")):
        line(row, label, (al.get(row) or {}).get(key))
    no_copy = sorted(int(i[-2:]) for i, x in S0.items() if x["row"] == "W023"
                     and not ((al.get(i) or {}).get("ia") and al[i]["ia"]["words"] >= 20_000))
    L += ["", "- **W021 (the *Dispatch*)**: the project holds no second copy of any issue. Its drift control uses M8.25's "
          f"edition drift ({M825_DRIFT10} events per 10 words between hand-keyed pairs, `results/edition_drift.md`).",
          f"- **W023**: Hening volumes without an Internet Archive copy that aligns over 20,000 words: "
          f"{', '.join(str(v) for v in no_copy) or 'none'}. Evans-TCP holds only Barlow's 1785 revision of Watts's Psalms, a "
          "different text; it was aligned and is in the JSON, not in this table.", ""]
    return L


def prereg_md(fz):
    th = fz["thresholds"]
    w = th["word"]
    L = [f"## Pre-registration (frozen {fz['frozen_at']}, before any real cipher was scored on these texts)", "",
         "Frozen file: `data/derived/period_web_scan/frozen.json` (untracked folder; its content is in "
         "`results/period_web.json` under `frozen`). Targets: B3 (618 numbers, largest 975); B1 (520, largest 2,906); B1's "
         "numbers <= 1312, the length of Beale's Declaration numbering; B1 part 2 = `B1[206:]` (314 numbers). `B1[207:]` is "
         "the same sequence less its first number, so its decode at every start is B1 part 2's less one letter; it is not "
         "scanned separately. B1 part 1 = `B1[:206]` enters the alphabet-walk statistic only.", "",
         "### Which statistic each row gets, and why", "",
         "- **Every row: the exact-count pipeline.** `gutenberg_scan.score_body` (quadgram and alphabet walk; hyphenated "
         "word = 1 and = 2; line-end pieces separate where the source keeps printed lines), `letter_scan.score_letters`, the "
         "unit rules below, and slip refinement (`drift_refine`) of each text's top 3 starts for texts of 20,000 words or "
         "more. The letter-count and unit rules exist only in this pipeline.",
         "- **M8.8's OCR-tolerant matcher as well** (statistic rz, as M8.36b applied it: scan units of 24,000 starts), on "
         f"a row and cipher where its control power is at least {O_MIN_POWER} and higher than the exact count's: "
         + "; ".join(f"{TNAME[t]}: {', '.join(fz['oscan_plan'][t]) or 'no row'}" for t in O_TARGETS) + ". The brief gave the "
         "hand-keyed rows the exact-count pipeline and left the OCR rows to the measurement. The measurement says the exact "
         "count is weak on both: OCR noise on the first, Beale's own slips and edition drift on the second (tables below). "
         "The matcher follows offset events whatever their cause, so it is added to the hand-keyed rows too; they keep the "
         "exact-count pipeline.",
         "- Per row and cipher the band is that of the statistic with the higher control power:", "",
         "| Row | Measured events per word | Cipher | Exact-count power | Matcher power | Statistic the band rests on |",
         "|---|---|---|---|---|---|"]
    pw = fz["power"]
    for row in ROWS:
        rr = (fz["rates"]["per_row"].get(row) or {}).get("r")
        for t in POWER_TARGETS:
            c = pw["choice"][row][t]
            L.append(f"| {row} | {_pct(rr) if row in OCR_ROWS else (_pct(rr) + ' (drift to the other copy)' if rr is not None else 'no second copy')} | "
                     f"{TNAME[t]} | {'-' if c['exact_power'] is None else format(c['exact_power'], '.2f')} | "
                     f"{'-' if c['tolerant_power'] is None else format(c['tolerant_power'], '.2f')} | {final_band(fz, row, t)[2]} |")
    L += ["", "### Thresholds", "",
          f"The workstream is one family at family-wise alpha = {ALPHA_FW}: every text x target x statistic x convention x rule. "
          f"It is split equally over six statistic groups ({'; '.join(STAT_GROUPS)}), alpha = {ALPHA_G:.5f} each. None of "
          "these families matches M8.7's or M8.8's (other texts, other sizes), so every threshold is calibrated here with "
          "their methods (`period_corpora`'s null-family fit; M8.8's GPD fit), and none is reused.", "",
          f"- **Sliding word counts** ({w['N_family_starts']:,} starts over all texts, conventions and targets; half of the "
          f"group's alpha): z >= **{w['threshold']}**. Rule: max(7.0, the fitted z). Null: a fresh shuffle of each target per "
          f"stream on a fixed sample of the texts (every 4th volume of W005 and W007, every 10th issue of W021, every 3rd "
          f"Hening volume, all else; {w['null_starts']:,} null starts), the rows' histograms weighted to the family's "
          f"composition. Largest null z {w['null_max_z']}; fitted {w['fitted']} "
          f"({', '.join(f'{TNAME[t]} {v}' for t, v in w['z_at_alpha_by_target'].items())}).",
          "- **Sliding letter counts** (the other half, split equally over the nine rows): one threshold per row, from the "
          "row's own letter null. A first fit pooled words and letters and gave 9.6 for everything: the State Papers' letter "
          "streams (tables, columns of 'do.', rows of figures) have a far heavier null tail than any word stream, and one "
          "pooled threshold would have let them set the bar for the word counts of every row. No real cipher had been scored. "
          + "; ".join(f"{row} **{v['threshold']}** (null max {v['null_max_z']})" for row, v in th["letters"].items()) + ".",
          "- **Alphabet walk.** " + th["alphabet_walk"],
          f"- **Unit families** (continuous: {th['N_unit_continuous']:,} starts in the group; restart: {th['N_restart']:,} "
          "hypotheses in the group; each family's own null, at the size of its whole group; floor 4.0):", "",
          "| Family | Starts or hypotheses (B3 / B1 part 2) | Threshold B3 | Threshold B1 part 2 |", "|---|---|---|---|"]
    for k, v in th["families"].items():
        n = v["n_hypotheses_or_starts"]
        L.append(f"| {FAM_LABEL.get(k, k)} | {n['B3']:,} / {n['B1_part2']:,} | {v['threshold']['B3'] or '-'} | {v['threshold']['B1_part2'] or '-'} |")
    rf = th["refine"]
    L += ["", f"- **Slip refinement**: texts of >= {rf['min_words']:,} words, the top {rf['top']} raw starts per text, target and "
          f"hyphen convention (K = {rf['K']['B3']:,} per target); gain >= **{rf['gain']['B3']}** (B3), **{rf['gain']['B1_part2']}** "
          "(B1 part 2): `drift_refine`'s null tail at this K, alpha_g split over the two targets.",
          "- **OCR-tolerant matcher** (rz; GPD above the null's 0.99 quantile, bootstrap upper 95%, alpha_g / 3 per cipher over "
          "K windows; null: synthetic target-shaped ciphers keyed on books outside these texts, over a random 10% of the scan units "
          "(30% for B1 whole, whose tail fit was unstable at 10%), drawn separately for the OCR rows and the hand-keyed rows):", "",
          "| Cipher | K (windows, all rows) | Null units | Null candidates | Null maximum rz | GPD point | **Threshold (upper 95%)** | Rows scanned |",
          "|---|---|---|---|---|---|---|---|"]
    for t in O_TARGETS:
        v = th["rz"].get(t)
        if v:
            L.append(f"| {TNAME[t]} | {v['K']:,} | {v['null_units']} | {v['null_candidates']:,} | {v['null_max']:.2f} | {v['rz_T_point']:.2f} | "
                     f"**{v['rz_T_up95']:.2f}** | {', '.join(fz['oscan_plan'][t]) or 'no row'} |")
    L += ["", "- **H235 item numbers**: p <= alpha_g / number of item-run tests in this pass.", "",
          "### Control power, exact-count pipeline", "",
          "Planted keys numbered Beale's way (5 slips in 81 ten-word intervals), homophones weighted like the target's "
          "numbers, English plaintext. " + fz["found_rule"], "",
          "Arms: **natural** = key numbered on the other copy (the clean reprint for an OCR row; the row's second copy for a "
          "hand-keyed row), scanned in this text. **synthetic** = the text re-noised at its measured OCR rates. **noslip** = "
          "the same with an exactly counted key (OCR noise only). **drift** = the key's edition simulated from this text at "
          f"M8.25's edition drift ({M825_DRIFT10} events per 10 words). **slip** = Beale's slips, key numbered on this very "
          "text. **exact** = no slips, no noise.", "",
          "| Row | Cipher | natural | synthetic / drift | noslip / slip | exact | Band if nothing crosses | Band for a key numbered on this copy's text |",
          "|---|---|---|---|---|---|---|---|"]
    for row in ROWS:
        d = pw["exact"][row]
        for t in POWER_TARGETS:
            x = d["targets"].get(t)
            if not x:
                continue
            a = x["arms"]
            ocr = row in OCR_ROWS
            L.append(f"| {row} | {TNAME[t]} | {_pw(a.get('natural'))} | {_pw(a.get('synthetic' if ocr else 'drift'))} | "
                     f"{_pw(a.get('noslip' if ocr else 'slip'))} | {_pw(a.get('exact'))} | {x['band_if_no_hit']} | "
                     f"{x['band_exact_copy'] or ('-' if ocr else 'not tested')} |")
    L += ["", "For an OCR row the band rests on the natural control where a text has one, else the synthetic one; for a "
          "hand-keyed row on the drift arm, or the natural arm where that is lower and the other copy is hand-keyed. W023's "
          "natural arm is keyed on an OCR copy, so it understates what a clean second copy would give and does not set the band.", "",
          "### Control power, unit rules and counts that restart", "",
          "Key numbered on the text's own unit stream with Beale's slips; **slip** scans the stream as it is, **noisy** after "
          "1.55% of the units are lost or added (M8.36's measured line rate, assumed here; W026's is measured on verse lines) and "
          "initials misread at the row's rate. **wrestart**: a key counted from a page, chapter, piece or article start, with "
          "slips and the row's OCR noise or edition drift; found when z at that start reaches the restart threshold.", "",
          "| Row | Rule | B3 | B1 part 2 |", "|---|---|---|---|"]
    for row in ROWS:
        u = pw["exact"][row]["units"]
        for arm in sorted({k.split("|")[0] for k in u}):
            a, b = u.get(f"{arm}|B3"), u.get(f"{arm}|B1_part2")
            L.append(f"| {row} | {arm} | {_pw(a)}{' ' + a['band_if_no_hit'] if a else ''} | {_pw(b)}{' ' + b['band_if_no_hit'] if b else ''} |")
    L += ["", "### Control power, letter counts", "",
          "Number n -> the n-th letter from a start in the text's own letters, the count slipping by one letter 0, 1 or 2 "
          "times per 1,000 letters (M8.35's letter control); scanned in a slice of 150,000 letters around the key; found "
          "when z within 12 letters of the true start reaches the row's letter threshold. OCR letter errors are not "
          "simulated: for the OCR rows this is the power for a key counted on the OCR text itself.", "",
          "| Row | B3: 0 / 1 / 2 slips per 1,000 | B1 part 2: 0 / 1 / 2 slips per 1,000 |", "|---|---|---|"]
    for row in ROWS:
        lt = pw["exact"][row].get("letters") or {}
        if lt:
            L.append(f"| {row} | " + " | ".join(" / ".join((f"{lt[f'{sl}|{t}']['found']}/{lt[f'{sl}|{t}']['trials']}" if f"{sl}|{t}" in lt else "-")
                                                    for sl in LETTER_SLIPS) for t in TL_NAMES) + " |")
    L += ["", "### Control power, OCR-tolerant matcher", "",
          f"OCR rows: {O_N_NAT} natural and {O_N_SYN} synthetic trials per text and cipher. Hand-keyed rows: natural, drift and slip "
          "arms as above (4 trials each per Hening volume, 12 for W024, W025 and W026, 1 per sampled *Dispatch* issue). "
          "Hyphenated = 1. Found: a candidate that recovers at least 25% of the plaintext has rz at or above the cipher's "
          "threshold. In brackets: trials in which some candidate recovered the key, whatever its rz.", "",
          "| Row | Cipher | natural | synthetic / drift | slip | Row power | Band if nothing crosses | Band for a key numbered on this copy's text |",
          "|---|---|---|---|---|---|---|---|"]
    for row in ROWS:
        for t in O_TARGETS:
            x = pw["tolerant"][row]["targets"].get(t)
            if x:
                a = x["arms"]

                def c_(k):
                    return (_pw(a[k]) + f" [{a[k]['key_recovered']}]") if a.get(k) else "-"
                L.append(f"| {row} | {TNAME[t]} | {c_('natural')} | {c_('synthetic' if row in OCR_ROWS else 'drift')} | {c_('slip')} | "
                         f"{_pw(x['main'])} | {x['band_if_no_hit']} | {x.get('band_exact_copy') or '-'} |")
    L += ["", "**Band rule.** " + fz["band_rule"], "", "**" + fz["coverage_note"].split(". ", 1)[0] + ".** " + fz["coverage_note"].split(". ", 1)[1], ""]
    return L


def write_report():
    S0 = step0()
    fz = jload(FROZEN) if FROZEN.exists() else None
    samples = jload(DER / "samples.json") if (DER / "samples.json").exists() else None
    commit = FREEZE_MARK.read_text().split() if FREEZE_MARK.exists() else None
    summ = real_summary() if fz and (DER / "scan").exists() else None
    osum = oscan_summary() if fz and (DER / "oscan").exists() else None
    scanned = bool(summ) and summ["n_scanned"] >= len(S0) and \
        all((osum or {"done": {}})["done"].get(f"{t}|{c}", 0) >= sum(1 for r in S0.values() if r["row"] in fz["oscan_plan"][t])
            for t in fz["oscan_targets"] for c in O_SCAN_CONVS[t])
    a2 = jload(DER / "a2.json") if (DER / "a2.json").exists() else {"exact": [], "matcher": []}
    n_words = sum(r["n_words"] for r in S0.values())
    L = []
    if scanned:
        n_above = len(summ["above_threshold"]) + len(osum["hits"]) + len(summ["h235"]["flagged"])
        L.append(f"Status: done ({time.strftime('%Y-%m-%d %H:%M')}). {len(S0):,} texts, {n_words:,} words scanned; "
                 + ("no candidate at or above any frozen threshold." if not n_above else
                    f"{n_above} candidate(s) at or above a frozen threshold, recorded below with decodes and the held-out-halves "
                    "check; none is called a find here.")
                 + f" Thresholds frozen in commit {commit[0][:7]} ({commit[1]}).")
    elif fz:
        L.append(f"Status: pre-registered ({time.strftime('%Y-%m-%d %H:%M')}); thresholds and control power frozen {fz['frozen_at']}"
                 + (f" in commit {commit[0][:7]}" if commit else "") + "; the real pass "
                 + (f"is running ({summ['n_scanned']:,} of {len(S0):,} texts)." if summ else "has not been run."))
    else:
        L.append(f"Status: in progress ({time.strftime('%Y-%m-%d %H:%M')}). {len(S0):,} texts built, {n_words:,} words; no threshold "
                 "is frozen and no real cipher has been scored on these texts.")
    L += ["", "# M8.37 (H253): key scan of the web-hosted period texts", ""]
    if scanned:
        pw = fz["power"]
        L += ["## Bottom line", ""]
        if not (summ["above_threshold"] or osum["hits"]):
            L.append("- **No find.** Nothing in these texts reaches a frozen threshold in any family.")
        else:
            L.append(f"- **{len(summ['above_threshold']) + len(osum['hits'])} candidate(s) at or above a threshold**, listed under Result "
                     "with decodes and the held-out-halves check. None is a find under the acceptance rule as it stands here.")
        L.append("- **Bands** (B3 / B1 whole / B1 part 2): " + "; ".join(
            f"{row} " + " / ".join(final_band(fz, row, t)[0] for t in POWER_TARGETS) for row in ROWS) + ".")
        L.append("- **A key numbered on the very text scanned, with Beale's slips** (hand-keyed rows; B3 / B1 / B1 part 2): "
                 + "; ".join(f"{row} " + " / ".join(copy_band(fz, row, t) for t in POWER_TARGETS) for row in KEYED_ROWS) + ".")
        L.append("")
    L += ["## Question", "",
          "Is B3, B1 or B1 part 2 a book cipher keyed on one of the period texts fetched as sources S69-S73 (H253): the "
          "American State Papers, Elliot's *Debates*, the *Journals of the Continental Congress*, the first three volumes of "
          "the U.S. Statutes at Large, Hening's Virginia statutes, the Richmond *Daily Dispatch* of 1860-65, the 1789 prayer "
          "book and Watts's psalms and hymns? Five of the nine rows are hand-keyed, so the second question is how much more a "
          "scan can see there than on OCR, and what OCR-tolerant matching adds on the four OCR rows.", "",
          "## Design", "",
          "- **Texts**: built per format (below). W007 is the 1904-37 edition of the *Journals*: a text of the documents, not "
          "a period printing, and is reported apart in every table.",
          "- **Exact-count pipeline** (all rows): `gutenberg_scan.score_body` (quadgram z and alphabet walk for B3, B1, B1's "
          "numbers <= 1312, B1 part 2; hyphenated word = 1 and = 2; a third convention with line-end pieces separate where "
          "printed lines exist), `letter_scan.score_letters`, H235 item numbers, slip refinement of each text's top 3 starts "
          "(texts of 20,000+ words).",
          "- **Reading rules** (`period_units`): printed lines as units (W005-W007, W016, W024; verse lines in W026), "
          "continuous and restarting at the top, per printed page (W016, W024) and per section; paragraphs or stanzas; "
          "numbered statute sections (W016, W023); word counts restarting at the top, per printed page (W016, W023, W024), "
          "per statute chapter (W016, W023), per psalm or hymn (W026), per service (W025), and in the *Dispatch* per page, "
          "section and article (the TEI's three `div` levels) as well as by whole issue.",
          "- **OCR-tolerant matcher** (all rows): `newspapers.issue_scan` on units of 24,000 starts (a *Dispatch* issue is "
          "one unit), statistic rz, a hyphenated word counted as one. A count that takes it as two differs by one split per "
          "hyphenated word (0.3% of the words), an offset event of the kind the matcher follows; the exact-count pipeline "
          "scans both conventions.",
          f"- **Not scanned**: hymn and psalm *numbers* as a count of whole pieces (Watts has {S0['W026'].get('n_sections', 0):,} "
          "headed pieces, fewer than B3's largest number, 975); the Psalter's verse lines (neither prayer-book file holds the "
          "Psalter).", ""]
    L += step0_md(S0, samples)
    if fz:
        L += rates_md(fz)
        L += prereg_md(fz)
    if scanned:
        L += result_md(fz, summ, osum, a2)
    dev = DER / "deviations.md"
    L += ["## Deviations", "", dev.read_text().strip() if dev.exists() else "None.", "",
          "## What would change the verdict", "",
          "- A hand-corrected text of the OCR rows: with the OCR's 1-3 offset events per 100 words an exactly counted key is "
          "found, a slipped one mostly not (the noslip and synthetic arms).",
          "- For the hand-keyed rows the limit is Beale's own slips plus edition drift, not the text: the slip arm is the "
          "ceiling of a statistic on a perfect copy. B1 and B1 part 2 use numbers up to 2,906, so a key must hold its count "
          "over three times B3's span; that is where both statistics lose them.",
          "- The Psalter (not in either prayer-book file), Hening volumes 3 and 4 in a second copy, and a second copy of any "
          "*Dispatch* issue.",
          "- Any candidate above a frozen threshold that passes the acceptance rule A2-A7 on a second copy.", "",
          "## Files", "",
          "- Code: `beale/m837_period_web.py` (`step0`, `samples`, `align`, `sizes`, `null`, `nullfit`, `power`, `oinv`, `onull`, "
          "`ofit`, `ocontrols`, `freeze`, `mark`, `scan`, `oscan`, `a2`, `report`; run with `.venv/bin/python -I`); runner "
          "`beale/m837_run.sh <stage>`.",
          "- `results/period_web.json`: step 0, rates, the frozen thresholds and power, the real maxima, candidates.",
          "- `data/derived/period_web_scan/` (untracked): `text/`, `step0.jsonl`, `align*.jsonl`, `align/`, `sizes*.jsonl`, "
          "`null.part*.npz`, `thresholds.json`, `power.part*.jsonl`, `onull_*.jsonl`, `othresholds.json`, `ocontrols.part*.jsonl`, "
          "`frozen.json`, `scan/`, `oscan/`, `a2.json`, `run.log`.", ""]
    RES_MD.write_text("\n".join(L), encoding="utf-8")
    jdump({"status": L[0], "step0_by_row": {row: {"texts": sum(1 for r in S0.values() if r["row"] == row),
                                                  "words": sum(r["n_words"] for r in S0.values() if r["row"] == row)} for row in ROWS},
           "frozen": fz, "freeze_commit": commit, "real": summ, "matcher": osum, "a2": a2}, RES_JSON, indent=1)


def final_band(fz, row, t):
    """(band, power, statistic) for a row and cipher when nothing survives the acceptance rule."""
    pw = fz["power"]
    c = pw["choice"][row][t]
    if c["statistic"].startswith("OCR") and row not in fz["oscan_plan"].get(t, []):
        e = pw["exact"][row]["targets"][t]
        return e["band_if_no_hit"], (e["main"] or {}).get("power"), "exact count"
    p_ = c["tolerant_power"] if c["statistic"].startswith("OCR") else c["exact_power"]
    return c["band_if_no_hit"], p_, c["statistic"]


def copy_band(fz, row, t):
    """Band for a key numbered on this very text with Beale's slips (hand-keyed rows): the better of
    the two statistics' slip arms, the matcher's only if that cipher is scanned with it."""
    pw = fz["power"]
    e = pw["exact"][row]["targets"][t].get("band_exact_copy")
    o = (pw["tolerant"][row]["targets"].get(t) or {}).get("band_exact_copy") if row in fz["oscan_plan"].get(t, []) else None
    order = ["too weak to decide", "evidence against", "closed"]
    return max([b for b in (e, o) if b in order], key=order.index, default="-")


def result_md(fz, summ, osum, a2):
    th = fz["thresholds"]
    L = ["## Result", "",
         f"All {summ['n_scanned']:,} texts scanned ({len(summ['errors'])} errors, {len(summ['too_short'])} too short for every "
         f"target). **At or above a frozen threshold: {len(summ['above_threshold'])} (exact count), {len(osum['hits'])} (matcher)**; "
         f"H235 flags: {len(summ['h235']['flagged'])} of {summ['h235']['n_tests']} tests. Alphabet-walk values at or above the "
         f"word threshold (possible construction sources, not decipherment candidates): {len(summ['alpha_above_threshold'])}.", "",
         "Highest value per family and cipher over all rows, with the frozen threshold:", "",
         "| Family | Cipher | Best | Threshold | Text |", "|---|---|---|---|---|"]
    Tz, Tg = th["word_z"], th["refine"]["gain"]
    for m in summ["maxima"]:
        if m["row"] != "all":
            continue
        f, t = m["family"], m["target"]
        T = Tz if f in ("quad", "quad_hs", "quad_eol", "alpha", "alpha_hs", "alpha_eol") else \
            th["letters"][m["id"].split(".")[0]]["threshold"] if f == "letters" else \
            Tg.get(t) if f == "refine_gain" else (th["families"].get(f, {}).get("threshold", {}) or {}).get(t)
        L.append(f"| {f} | {TNAME.get(t, t)} | {m['z']} | {T if T is not None else '7.0 (no null in the sample)'} | {m['id']} |")
    L += ["", "Highest quadgram z per row (word counts, any convention; letters):", "",
          "| Row | B3 | B1 (whole) | B1 part 2 | Letters B3 | Letters B1 part 2 | Refinement gain B3 / B1 part 2 |", "|---|---|---|---|---|---|---|"]
    M = {(m["family"], m["target"], m["row"]): m for m in summ["maxima"]}
    def best(row, fams, t):
        v = [M[(f, t, row)]["z"] for f in fams if (f, t, row) in M]
        return max(v) if v else "-"
    for row in ROWS:
        L.append(f"| {row} | {best(row, ('quad', 'quad_hs', 'quad_eol'), 'B3')} | {best(row, ('quad',), 'B1')} | "
                 f"{best(row, ('quad', 'quad_hs', 'quad_eol'), 'B1_part2')} | {best(row, ('letters',), 'B3')} | "
                 f"{best(row, ('letters',), 'B1_part2')} | {best(row, ('refine_gain',), 'B3')} / {best(row, ('refine_gain',), 'B1_part2')} |")
    if fz["oscan_targets"]:
        L += ["", "OCR-tolerant matcher:", "", "| Cipher | Convention | Units scanned | Highest rz | Threshold | Text, unit |", "|---|---|---|---|---|---|"]
        for t in fz["oscan_targets"]:
            for conv in O_SCAN_CONVS[t]:
                b = osum["best"].get(f"{t}|{conv}")
                if b:
                    L.append(f"| {TNAME[t]} | {conv} | {osum['n_units'][f'{t}|{conv}']:,} | {b['rz']} | {th['rz'][t]['rz_T_up95']:.2f} | {b['id']}, unit {b['unit']} |")
    L += ["", "### Candidates at or above a threshold", ""]
    if not (summ["above_threshold"] or osum["hits"] or summ["h235"]["flagged"]):
        L += ["None.", ""]
    else:
        for x in a2.get("exact", []) or summ["above_threshold"]:
            r = x.get("a2")
            L.append(f"- {x['id']} ({x['row']}), {x['stat']}, {TNAME.get(x['target'], x['target'])}: "
                     f"{'gain ' + str(x['gain']) if x.get('gain') is not None else 'z ' + str(x.get('z'))} against {x.get('threshold')}"
                     + (f", start {x.get('start') or x.get('start_unit') or x.get('section')}" )
                     + f"; decode `{(x.get('decode') or x.get('decoded') or '')[:90]}`"
                     + (f"; tags {({k: x[k] for k in ('decode_ioc', 'index_like', 'cap_density', 'likely_artifact') if k in x})}" if any(k in x for k in ('decode_ioc', 'index_like')) else "")
                     + "; held-out halves (A2): " + (f"{[y['z_heldout'] for y in r]} -> {'pass' if x['a2_pass'] else 'fail'}" if r else "not run"))
        for x in a2.get("matcher", []) or osum["hits"]:
            L.append(f"- {x['id']} ({x['row']}), matcher, {TNAME[x['target']]}, {x['conv']}, unit {x['unit']}: rz {x['rz']} against "
                     f"{x['threshold']:.2f} (z_ref {x['z_ref']}, slips {x['slips']}), start word {x['start']}; decode `{x['decode'][:90]}`; "
                     "held-out halves (A2): " + (f"{x['a2_z']} -> {'pass' if x['a2_pass'] else 'fail'}" if "a2_z" in x else "not run"))
        for x in summ["h235"]["flagged"]:
            L.append(f"- H235 {x['id']} ({x['row']}): {x}")
        L.append("")
    if summ["alpha_above_threshold"]:
        L += ["Alphabet-walk values at or above the word threshold (construction-source records under the frozen rule):", ""]
        for x in summ["alpha_above_threshold"][:20]:
            L.append(f"- {x['id']} ({x['row']}), {x['stat']}, {TNAME.get(x['target'], x['target'])}: z {x['z']}")
        L.append("")
    L += ["### Best candidate below the thresholds, per cipher (word counts)", ""]
    for t in POWER_TARGETS:
        c = [m for m in summ["maxima"] if m["row"] == "all" and m["target"] == t and m["family"] in ("quad", "quad_hs", "quad_eol")]
        if c:
            b = max(c, key=lambda m: m["z"])
            dec = decode_candidate(b["id"], b["family"], t, b.get("start"))
            L.append(f"- {TNAME[t]}: z {b['z']} ({b['family']}) at word {b.get('start')} of {b['id']}; decode `{(dec or '')[:80]}`.")
    for t in fz["oscan_targets"]:
        bs = [osum["best"].get(f"{t}|{c}") for c in O_SCAN_CONVS[t]]
        bs = [b for b in bs if b]
        if bs:
            b = max(bs, key=lambda c: c["rz"])
            L.append(f"- {TNAME[t]}, matcher: rz {b['rz']} (z_ref {b['z_ref']}, {b['slips']:.0f} slips) at word {b['start']} of {b['id']}, "
                     f"{b['conv']}; decode `{b['decode'][:80]}`.")
    L += ["", "## Bands", "",
          "The frozen bands; they apply to a row and cipher in which no candidate survives the acceptance rule. Power in "
          "brackets, and the statistic the band rests on.", "",
          "| Row | B3 | B1 (whole) | B1 part 2 | A key numbered on this copy's text, with Beale's slips (B3 / B1 / B1 part 2) |", "|---|---|---|---|---|"]
    pw = fz["power"]
    for row in ROWS:
        cells = []
        for t in POWER_TARGETS:
            b, p_, st = final_band(fz, row, t)
            cells.append(f"{b} ({'-' if p_ is None else format(p_, '.2f')}; {st})")
        ex = " / ".join(copy_band(fz, row, t) for t in POWER_TARGETS) if row in KEYED_ROWS else "-"
        L.append(f"| {row} {RNAME[row]} | " + " | ".join(cells) + f" | {ex} |")
    nat = (pw["tolerant"]["W023"]["targets"].get("B3") or {}).get("arms", {}).get("natural")
    L += ["", "W007 is the 1904-37 edition: its bands say what this scan can see in that edition's text, not in a printing "
          "Beale or the pamphlet's author could have held.", "",
          fz["coverage_note"] + (f" (Hening, B3, natural control: {_pw(nat)}.)" if nat else ""), ""]
    return L


def cmd_report(args):
    write_report()
    print(RES_MD.read_text()[:1200])


# =========================================================================== main
def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in sorted(k[4:] for k in globals() if k.startswith("cmd_")):
        p = sp.add_parser(name)
        p.add_argument("--part", default="0/1")
        p.add_argument("--force", action="store_true")
        p.add_argument("--rows", default="")
        p.add_argument("--targets", default="")
        p.add_argument("--dry", action="store_true")
        if name == "show":
            p.add_argument("id")
            p.add_argument("--line", type=int, default=0)
            p.add_argument("-n", type=int, default=60)
            p.add_argument("--width", type=int, default=150)
            p.add_argument("--rebuild", action="store_true")
    args = ap.parse_args(argv)
    DER.mkdir(parents=True, exist_ok=True)
    return globals()["cmd_" + args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
