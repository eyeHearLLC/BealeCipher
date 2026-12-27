"""M8.35 (ledger H251): key scan of English Wikisource (dump of 2026-12-01).

Run every step as a script with -I (the dump is untrusted input):

    .venv/bin/python -I beale/m835_wikisource.py selftest              # parser and cleaner tests (no dump needed)
    .venv/bin/python -I beale/m835_wikisource.py extract               # one streaming pass over the dump -> raw shards
    .venv/bin/python -I beale/m835_wikisource.py build --part i/n      # clean, rebuild works, inventory
    .venv/bin/python -I beale/m835_wikisource.py inventory             # totals by tier, family sizes
    .venv/bin/python -I beale/m835_wikisource.py doicheck              # control 1: B2 on every copy of the Declaration
    .venv/bin/python -I beale/m835_wikisource.py null --part i/n       # synthetic target-shaped ciphers on the family's streams
    .venv/bin/python -I beale/m835_wikisource.py control --part i/n    # planted keys (word, letter, line, page rules)
    .venv/bin/python -I beale/m835_wikisource.py freeze                # thresholds + power -> frozen.json (then commit)
    .venv/bin/python -I beale/m835_wikisource.py scan --part i/n       # real B1 / B3 pass (refuses to run before the freeze commit)
    .venv/bin/python -I beale/m835_wikisource.py report                # results/wikisource_scan.json

Texts: (a) every namespace-0 page with its own wikitext, and each multi-page work as its pages
joined in reading order; (b) every Index: work rebuilt from its Page: pages (proofreading level 3
or 4) in index order, with printed lines and page boundaries kept.
Scans: gutenberg_scan.score_body (quad + alpha, both hyphen conventions), letter_scan.score_letters,
slip refinement of each long text's top 3 starts (drift_refine), and on (b) the reading rules of
period_units (line-initial continuous; restart per page for lines and for word counts).
Everything is written under data/derived/wikisource_scan/; `touch data/derived/wikisource_scan/STOP`
stops a job after the current unit; rerunning resumes.
"""
import argparse
import bz2
import gzip
import html
import json
import re
import subprocess
import sys
import time
import zlib
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DUMP = ROOT / "data/raw/wikisource_en/enwikisource-20261201-pages-articles.xml.bz2"
OUT = ROOT / "data/derived/wikisource_scan"
RES_JSON = ROOT / "results/wikisource_scan.json"
FROZEN = OUT / "frozen.json"
STOP = OUT / "STOP"
LOG = OUT / "run.log"
N_SHARDS = 64
ALPHA_FW = 0.01
MIN_REFINE_WORDS = 20_000   # open item from M8.26: the drift-refine gain threshold applies only to texts this long
TIERS = ("t1_to_1822", "t2_1823_1885", "later", "unknown")
SCAN_TIERS = ("t1_to_1822", "t2_1823_1885", "unknown")


def now():
    return datetime.now().isoformat(timespec="seconds")


def log(msg):
    OUT.mkdir(parents=True, exist_ok=True)
    line = f"{now()} {msg}"
    with open(LOG, "a") as f:
        f.write(line + "\n")
    print(line, flush=True)


def tier_of(year):
    if year is None:
        return "unknown"
    return "t1_to_1822" if year <= 1822 else ("t2_1823_1885" if year <= 1885 else "later")


# =========================================================================== dump parser
def iter_pages(stream):
    """Incremental parse of a MediaWiki XML export. -> (ns, title, page id, is_redirect, wikitext)
    for every <page>, latest revision. Memory stays flat: each page element is cleared when read."""
    import xml.etree.ElementTree as ET
    ctx = iter(ET.iterparse(stream, events=("start", "end")))
    _, root = next(ctx)
    for ev, el in ctx:
        if ev != "end" or el.tag.rsplit("}", 1)[-1] != "page":
            continue
        title, ns, pid, redirect, text = "", 0, 0, False, ""
        for ch in el:
            tag = ch.tag.rsplit("}", 1)[-1]
            if tag == "title":
                title = ch.text or ""
            elif tag == "ns":
                ns = int(ch.text or 0)
            elif tag == "id":
                pid = int(ch.text or 0)
            elif tag == "redirect":
                redirect = True
            elif tag == "revision":
                for r in ch:
                    if r.tag.rsplit("}", 1)[-1] == "text":
                        text = r.text or ""
        yield ns, title, pid, redirect, text
        root.clear()


# =========================================================================== wikitext cleaner
# The cleaner turns wikitext into the printed running text, one output line per wikitext line.
# Dropped: <noinclude> blocks (in the Page: namespace these hold the running head, the page number
# and the footer), comments, <ref> notes, tables, the {{header}} box, navigation, license and
# maintenance templates, images, categories and side notes. Kept: the text argument of formatting
# templates (centered, small caps, sizes, drop initials, hanging indents, ...), section headings as
# words, link labels, poems. A template the rule table does not know keeps its longest positional
# argument, or becomes a space if it has none (counted per text): on the project's own copy of The Beale Papers the title page, the
# letters' date lines and the numbered Declaration all sit inside templates.
# {{hws|con|contain}} gives "con-" and {{hwe|tain|contain}} gives "tain" (the printed pieces); the
# page joiner in book_text() then joins a word broken across two pages.
_QUAL = re.compile(r'<pagequality\s+level="(\d)"', re.I)
_COMMENT = re.compile(r"<!--.*?-->", re.S)
_NOINC = re.compile(r"<noinclude\b[^>]*>.*?</noinclude\s*>", re.S | re.I)
_REF1 = re.compile(r"<ref\b[^>]*/>", re.I)
_REF2 = re.compile(r"<ref\b[^>]*>.*?</ref\s*>", re.S | re.I)
_DROPTAG = re.compile(r"<(math|score|gallery|timeline|syntaxhighlight|source|imagemap|hiero|chem|ce|templatestyles|"
                      r"categorytree|inputbox)\b[^>]*>.*?</\1\s*>", re.S | re.I)
_PAGES = re.compile(r"<pages\b([^>]*)/?>", re.I)
_ATTR = re.compile(r"(\w+)\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s/>]+))")
_BR = re.compile(r"<br\s*/?>", re.I)
_TAG = re.compile(r"</?[A-Za-z][^<>]*>")
_PARAM = re.compile(r"\{\{\{[^{}]*\}\}\}")
_TPL = re.compile(r"\{\{([^{}]*)\}\}")
_LINK = re.compile(r"\[\[([^\[\]]*)\]\]")
_EXT1 = re.compile(r"\[(?:https?:|ftp:)?//[^\s\]]+\s+([^\]]*)\]")
_EXT2 = re.compile(r"\[(?:https?:|ftp:)?//[^\s\]]+\]")
_TBL = re.compile(r"\{\||\|\}")
_NAMED = re.compile(r"\s*([A-Za-z0-9_][A-Za-z0-9_ \-]{0,24}?)\s*=")
_HEADING = re.compile(r"^(={1,6})\s*(.*?)\s*\1\s*$")
_LISTMARK = re.compile(r"^[:*#;]+\s*")
_MAGIC = re.compile(r"__[A-Z]+__")
_QUOTES = re.compile(r"'{2,}")
_WORDISH = re.compile(r"[^\W\d_]+")
_SP = re.compile(r"[ \t ]+")

FIRST = set("""c center sc small-caps smallcaps asc csc larger smaller fine right left bc small sm di dropinitial
initial largeinitial dropcap bl blackletter uc lc capitalize i italic b bold u underline uline sp spaced wide nowrap nw
justify tooltip sic reconstruct greek grc polytonic hebrew s strike sup sub mono tt serif sans ppoem poem ditto
x-larger xx-larger xxx-larger xxxx-larger x-smaller xx-smaller plainlist rbstagedir stagedir linkable uppercase
lowercase overline ul noindent pseudoheading ph fraktur ib red green blue gray strikethrough al""".split())
FIRST |= {"float left", "float right", "block center", "block left", "block right", "center block",
          "fine block", "smaller block", "larger block", "x-larger block", "xx-larger block", "x-smaller block",
          "small block", "right block", "left block", "drop initial", "small caps", "no wrap", "over text",
          "old style", "old english", "sup-ib", "letter-spacing", "linkable phrase"}
FIRST |= {"centre", "block centre", "grey"}  # us-english: ok (Wikisource template names)
FIRST |= {"abbr"}
LONGEST = {"hi", "hanging indent", "hin", "ti", "text-indent", "text indent", "fs", "font-size", "font-size-x", "lang",
           "lang block", "lang-block", "color", "anchor+", "rotate", "lh", "line-height", "font", "ts",
           "class block", "class", "span", "div", "dent", "indent", "nodent",
           "p", "pp", "numbered div", "nd", "ld", "border", "dual"}
LONGEST |= {"colour"}  # us-english: ok (Wikisource template name)
ALLARGS = {"dtpl", "dotted toc page listing", "dotted toc line", "toc line", "toc link", "td", "side by side",
           "toc page listing", "simpletoc line", "subsec row", "dual line"}
NOTHING = set("""header author rh rvh runningheader rule separator asterism *** * sidenote marginnote lsn rsn fi fis
figure image pb clear - anon auxtoc smallrefs reflist references refs ref note anchor pagenum pg pn similar versions
disambiguation disambig textinfo edition engine incomplete featured wikipedia commons wikiquote wikisource 0 phantom
verse illegible wikilivres tocstyle interwiki-info locked pagequality nsl2 export nonexistent cite listen audio sister
tracked unsigned column-rule ruby dhr""".split())
NOTHING |= {"translation header", "process header", "portal header", "running header", "custom rule", "sidenotes begin",
            "sidenotes end", "left sidenote", "right sidenote", "outside l", "outside r", "outside rl", "margin note",
            "img float", "missing image", "raw image", "page break", "padded page break", "aux toc", "plain sister",
            "other versions", "authority control", "no source", "migrate to", "default layout", "greek missing",
            "hebrew missing", "arabic missing", "chinese missing", "symbol missing", "missing table", "missing score",
            "missing math", "double rule", "short rule", "thick rule", "user annotation", "centered rule"}
NOTHING |= {"standardise"}  # us-english: ok (Wikisource template name)
# added after the template tally of the first two shards (cleaner tuning, before any null or control)
NOTHING |= {"collier's", "textquality", "eb1911 shoulder heading", "eb1911 shoulder headingsmall", "outside lr", "refn",
            "brace", "brace2", "brace3", "redact", "redact2", "small scan link", "casecaption", "ussccase", "ussccase2",
            "parallel reporter", "potus-eo", "auto parents", "other translations", "translations",
            "auxiliary table of contents", "section", "multicol-break", "div col", "ts", "table style",
            "optional style", "pline", "namespace link"}
LITERAL = {"nop": "\n", "nopt": "\n", "dhr": "\n", "gap": " ", "em": " ", "en": " ", "nbsp": " ", "spaces": " ", "space": " ",
           "'": "'", '"': '"', "' \"": "'\"", "\" '": "\"'", "''": "'", "—": "—", "mdash": "—", "--": "—", "bar": "—",
           "...": "...", ". . .": "...", "…": "...", "ae": "æ", "oe": "œ", "ls": "s", "long s": "s", "ct": "ct",
           "st": "st", "!": "|", "!-": "|-", "!!": "||", "=": "=", "shy": "", "zwsp": "", "ditto-nothing": "",
           "and": "&", "&c.": "&c.", "&c": "&c", "etc.": "etc.", "ordinal": "", "double hyphen": "-",
           "br": "\n", "paragraph break": "\n", "pbr": "\n", "longdash": "—", "nnbsp": " ", "ne": " ", "“ ‘": "\"'"}
_HWS = {"hws", "hyphenated word start"}
_HWE = {"hwe", "hyphenated word end"}
_PREFIX_NOTHING = ("pd-", "pd/", "cc-", "gfdl", "license", "translation lic", "copyright", "populate",
                   "proofread", "index ", "export", "authority", "wikidata", "sister", "edition", "collaboration",
                   "maintenance", "delete", "sdelete", "lst", "page:", "#", "defaultsort", "displaytitle", "pagename",
                   "fullpagename", "subpagename", "basepagename", "namespace", "localurl", "fullurl", "int:", "ns:",
                   "rh/", "running header", "ppb", "raw:", "msg:", "subst:", "safesubst:", "wst-")
_PREFIX_ALL = ("toc row", "toc line", "dotted toc", "toc begin", "toc end", "tocrow", "dtpl")


class Info:
    """What the cleaner saw in one page: template names, unknown templates, tables, categories."""

    def __init__(self):
        self.tpl = Counter()
        self.unknown = Counter()
        self.unknown_words = 0
        self.tables = 0
        self.table_chars = 0
        self.cats = []
        self.pages_tags = []
        self.transclusions = 0


def _tname(s):
    s = s.strip().replace("_", " ")
    s = _SP.sub(" ", s)
    if s[:9].lower() == "template:":
        s = s[9:]
    return s.lower()


def _apply_template(body, info):
    parts = body.split("|")
    key = _tname(parts[0])
    if not key:
        return ""
    info.tpl[key] += 1
    if key in LITERAL:
        return LITERAL[key]
    if key.startswith(":") or key.startswith("#section") or key.startswith("#lst"):
        info.transclusions += 1
        return ""
    if key.startswith(_PREFIX_NOTHING) or key in NOTHING or "sidenote" in key or \
            key.endswith(("/s", "/e", "/m", " begin", " end", " start")):
        return ""
    pos = []
    for p in parts[1:]:
        m = _NAMED.match(p)
        if m and not m.group(1).strip().isdigit():
            continue
        pos.append(p[m.end():] if m else p)
    if key in _HWS:
        return (pos[0].strip() + "-") if pos else ""
    if key in _HWE:
        return pos[0].strip() if pos else ""
    if key in FIRST or re.fullmatch(r"(x+-)?(larger|smaller)( block)?", key):
        return pos[0] if pos else ""
    if key in LONGEST:
        return max(pos, key=len) if pos else ""
    if key in ALLARGS or key.startswith(_PREFIX_ALL):
        return " ".join(pos)
    # a template the rule table does not know: most are formatting wrappers, so its longest
    # positional argument is kept as text (dropping it would shift every later word); counted
    info.unknown[key] += 1
    best = max(pos, key=len) if pos else " "      # no argument: a separator of some kind, never a letter
    info.unknown_words += len(_WORDISH.findall(best))
    return best


def _apply_link(m, info):
    s = m.group(1)
    target, bar, label = s.partition("|")
    t = target.strip()
    tl = t.lower().lstrip(":")
    if not t.startswith(":"):
        if tl.startswith(("file:", "image:", "media:")):
            return ""
        if tl.startswith("category:"):
            info.cats.append(t[9:].strip())
            return ""
    if bar:
        if label.strip():
            return label
        t = t.lstrip(":").split(":", 1)[-1]          # the pipe trick
        return re.sub(r"\s*\([^)]*\)$", "", t)
    if re.match(r"^[a-z][a-z\-]{1,11}:", tl) and " " not in tl.split(":", 1)[0]:
        return t.lstrip(":").split(":", 1)[-1] if tl.split(":", 1)[0] in ("author", "portal", "wikisource", "w", "wikt") else ""
    return t.lstrip(":").split("#", 1)[0] if not t.startswith("#") else t[1:]


def _drop_tables(s, info):
    if "{|" not in s:
        return s
    out, depth, last = [], 0, 0
    for m in _TBL.finditer(s):
        if m.group() == "{|":
            if depth == 0:
                out.append(s[last:m.start()])
                last = m.start()
            depth += 1
        elif depth > 0:
            depth -= 1
            if depth == 0:
                info.tables += 1
                info.table_chars += m.end() - last
                out.append("\n")
                last = m.end()
    if depth == 0:
        out.append(s[last:])
    else:                      # a table opened and not closed on this page: drop to the end
        info.tables += 1
        info.table_chars += len(s) - last
    return "".join(out)


def clean_wikitext(wt, info=None):
    """Wikitext -> (printed text with the wikitext's line breaks, Info)."""
    info = info or Info()
    s = wt
    if "<" in s:
        s = _NOINC.sub("", s)
        s = _COMMENT.sub("", s)
        s = _REF1.sub("", s)
        s = _REF2.sub("", s)
        s = _DROPTAG.sub(" ", s)
        for m in _PAGES.finditer(s):
            info.pages_tags.append({k.lower(): (a or b or c) for k, a, b, c in _ATTR.findall(m.group(1))})
        s = _PAGES.sub("", s)
        s = _BR.sub("\n", s)
    for _ in range(12):        # links, innermost first (image captions may hold links)
        s, n = _LINK.subn(lambda m: _apply_link(m, info), s)
        if not n:
            break
    if "{" in s:
        s = _PARAM.sub("", s)
        for _ in range(40):    # templates innermost first; tables once no template is left to resolve
            s, n = _TPL.subn(lambda m: _apply_template(m.group(1), info), s)
            if n:
                continue
            t = _drop_tables(s, info)
            if t == s:
                break
            s = t
    if "<" in s:
        s = _TAG.sub("", s)
    s = _EXT1.sub(r"\1", s)
    s = _EXT2.sub("", s)
    s = _QUOTES.sub("", s)
    s = _MAGIC.sub("", s)
    if "&" in s:
        s = html.unescape(s)
    lines = []
    for ln in s.split("\n"):
        ln = _SP.sub(" ", ln).strip()
        if not ln:
            lines.append("")
            continue
        if ln[0] in "|!" or ln.startswith(("{|", "----")):
            if ln.startswith("----"):
                lines.append("")
            continue                                   # table rows left by a table split across pages
        h = _HEADING.match(ln)
        if h:
            ln = h.group(2)
        ln = _LISTMARK.sub("", ln)
        lines.append(ln)
    s = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip("\n")
    return s, info


def header_fields(wt):
    """Fields of the {{header}} box of a namespace-0 page (title, year, previous, next, ...)."""
    m = re.search(r"\{\{\s*(?:translation[ _]|process[ _])?header\s*\|", wt[:6000], re.I)
    if not m:
        return {}
    i, depth, start = m.end(), 2, m.end()
    link = 0
    cuts = []
    n = len(wt)
    while i < n and depth > 0 and i < start + 20000:
        two = wt[i:i + 2]
        if two == "{{":
            depth += 2
            i += 2
        elif two == "}}":
            depth -= 2
            i += 2
        elif two == "[[":
            link += 1
            i += 2
        elif two == "]]":
            link = max(0, link - 1)
            i += 2
        else:
            if wt[i] == "|" and depth == 2 and link == 0:
                cuts.append(i)
            i += 1
    body_end = i - 2 if depth == 0 else i
    out = {}
    for a, b in zip([start] + [c + 1 for c in cuts], cuts + [body_end]):
        k, eq, v = wt[a:b].partition("=")
        if eq:
            out[k.strip().lower()] = v.strip()
    return out


_YEAR = re.compile(r"(?<!\d)(1[0-9]{3}|20[0-2][0-9])(?!\d)")
_CATYEAR = re.compile(r"^(1[0-9]{3}|20[0-2][0-9]) (?:works|books|poems|documents|speeches|letters|plays|novels|essays)", re.I)


def parse_year(s):
    if not s:
        return None
    m = _YEAR.search(s)
    return int(m.group(1)) if m else None


def index_fields(wt):
    """Fields of an Index: page (the proofread-index template): Year, Title, Author, Pages, ..."""
    out = {}
    for m in re.finditer(r"^\|\s*([A-Za-z_ ]{2,30}?)\s*=(.*?)(?=^\||^\}\})", wt, re.S | re.M):
        out[m.group(1).strip().lower()] = m.group(2).strip()
    return out


def plain(s):
    """A short metadata value as plain text (links and templates resolved)."""
    return _SP.sub(" ", clean_wikitext(s or "")[0].replace("\n", " ")).strip()


# =========================================================================== texts from pages
_END_HYPH = re.compile(r"([^\W\d_])[-¬]\s*$")
_FIRST_TOK = re.compile(r"^\s*([a-z][^\W\d_]*)")
_HYPH_END = re.compile(r"([^\W\d_])[-¬][ \t]*\n[ \t]*([a-z])")     # as period_units._HYPH_END (eol = join)


def page_chunks(pages):
    """Printed pages -> text chunks, one per page, such that tokenizing the chunks one by one gives
    the same words as tokenizing their join: a word broken across two pages ("con-" / "tain") is
    joined and counted on the page where it starts; line-end hyphens inside a page are joined."""
    chunks = [_HYPH_END.sub(r"\1\2", p) for p in pages]
    for i in range(len(chunks) - 1):
        a = chunks[i].rstrip()
        m = _END_HYPH.search(a)
        if not m:
            continue
        t = _FIRST_TOK.match(chunks[i + 1])
        if not t:
            continue
        chunks[i] = a[:-1] + t.group(1)
        chunks[i + 1] = chunks[i + 1][t.end():]
    return chunks


def book_text(pages):
    return "\n".join(page_chunks(pages))


def natural_key(s):
    return [int(x) if x.isdigit() else x.lower() for x in re.split(r"(\d+)", s)]


def resolve_link(cur, target):
    """Title a header's previous / next link points to, from the page `cur`."""
    m = re.search(r"\[\[([^\]|]+)", target or "")
    if not m:
        return None
    t = m.group(1).strip().replace("_", " ")
    if t.startswith("../"):
        base = cur.rsplit("/", 1)[0] if "/" in cur else cur
        while t.startswith("../"):
            t = t[3:]
            if t.startswith("../") and "/" in base:
                base = base.rsplit("/", 1)[0]
        t = base + ("/" + t if t else "")
    elif t.startswith("/"):
        t = cur + t
    t = t.rstrip("/").split("#", 1)[0].strip()
    return (t[:1].upper() + t[1:]) if t else None


def reading_order(titles, nxt, root):
    """Subpages of one work in reading order: follow the headers' `next` links from the root (or
    from the first page in natural order), then append the pages the chain missed in natural order.
    -> (ordered titles, number placed by the chain)."""
    rest = sorted(titles, key=natural_key)
    have = set(titles)
    order, seen = [], set()
    cur = root if root in have else (rest[0] if rest else None)
    while cur is not None and cur in have and cur not in seen:
        order.append(cur)
        seen.add(cur)
        cur = nxt.get(cur)
    chained = len(order)
    order += [t for t in rest if t not in seen]
    return order, chained


# =========================================================================== step 1: extract
def shard_of(key):
    return zlib.crc32(key.encode("utf-8")) % N_SHARDS


def extract(dump=DUMP, out=None, require_marker=True):
    """One streaming pass (bz2 -> incremental XML parser). Writes gzip shards of the raw wikitext of
    the pages the workstream uses: namespace 0 (no redirects), Page: pages of proofreading level 3
    or 4, and the fields of every Index: page. Nothing is unpacked whole."""
    dump = Path(dump)
    out = Path(out or OUT / "raw")
    if require_marker and not Path(str(dump) + ".ok").exists():
        print(f"{dump.name}.ok is missing: the download is not complete", file=sys.stderr)
        return 2
    if (out / "DONE.json").exists():
        print("extract already done:", (out / "DONE.json").read_text()[:300])
        return 0
    tmp = out.with_name(out.name + ".part")
    if tmp.exists():
        for f in tmp.iterdir():
            f.unlink()
    tmp.mkdir(parents=True, exist_ok=True)
    fm = [gzip.open(tmp / f"m_{k:02d}.jsonl.gz", "wt", compresslevel=3, encoding="utf-8") for k in range(N_SHARDS)]
    fp = [gzip.open(tmp / f"p_{k:02d}.jsonl.gz", "wt", compresslevel=3, encoding="utf-8") for k in range(N_SHARDS)]
    floose = gzip.open(tmp / "p_loose.jsonl.gz", "wt", compresslevel=3, encoding="utf-8")
    fidx = gzip.open(tmp / "index.jsonl.gz", "wt", compresslevel=3, encoding="utf-8")
    cnt = Counter()
    levels = {}
    t0 = time.time()
    pat = re.compile(r"^(.*)/(\d+)$")
    with bz2.open(dump, "rb") as fh:
        for ns, title, pid, redirect, text in iter_pages(fh):
            cnt[f"ns{ns}"] += 1
            if redirect:
                cnt[f"ns{ns}_redirect"] += 1
                continue
            if ns == 0:
                fm[shard_of(title.split("/", 1)[0])].write(json.dumps([title, text], ensure_ascii=False) + "\n")
            elif ns == 104:
                name = title.split(":", 1)[1] if ":" in title else title
                q = _QUAL.search(text)
                lvl = int(q.group(1)) if q else -1
                m = pat.match(name)
                idx = m.group(1) if m else None
                if idx is not None:
                    lv = levels.setdefault(idx, [0, 0, 0, 0, 0, 0])
                    lv[lvl if 0 <= lvl <= 4 else 5] += 1
                cnt[f"page_level_{lvl}"] += 1
                if lvl in (3, 4):
                    if idx is not None:
                        fp[shard_of(idx)].write(json.dumps([idx, int(m.group(2)), lvl, text], ensure_ascii=False) + "\n")
                    else:
                        floose.write(json.dumps([name, lvl, text], ensure_ascii=False) + "\n")
                        cnt["page_loose"] += 1
            elif ns == 106:
                name = title.split(":", 1)[1] if ":" in title else title
                f = index_fields(text)
                rec = {"name": name, "year": f.get("year", ""), "title": f.get("title", "")[:400],
                       "author": f.get("author", "")[:200], "progress": f.get("progress", "")}
                if not re.search(r"\.(djvu|pdf)$", name, re.I):
                    rec["pages"] = re.findall(r"\[\[\s*Page:([^\]|]+)", f.get("pages", ""))
                fidx.write(json.dumps(rec, ensure_ascii=False) + "\n")
            n = sum(v for k, v in cnt.items() if re.fullmatch(r"ns-?\d+", k))
            if n % 200_000 == 0:
                log(f"extract {n} pages, {time.time() - t0:.0f} s, ns0 {cnt['ns0']}, Page {cnt['ns104']}, Index {cnt['ns106']}")
            if n % 20_000 == 0 and STOP.exists():
                log("extract: STOP file found; the pass is not resumable and starts over next time")
                STOP.unlink()
                return 3
    for f in fm + fp + [floose, fidx]:
        f.close()
    (tmp / "levels.json").write_text(json.dumps(levels))
    (tmp / "DONE.json").write_text(json.dumps({"t": now(), "secs": round(time.time() - t0), "dump": dump.name,
                                               "dump_bytes": dump.stat().st_size, "counts": dict(cnt)}, indent=1))
    tmp.rename(out)
    log(f"extract done in {time.time() - t0:.0f} s: {dict(cnt)}")
    return 0


# =========================================================================== step 2: build
_ASCII_NONLETTER = bytes(i for i in range(256) if not (65 <= i <= 90 or 97 <= i <= 122))
_DOI1 = re.compile(r"when,?\s+in\s+the\s+course\s+of\s+human\s+events", re.I)
_DOI2 = re.compile(r"our\s+sacred\s+hono", re.I)


def n_letters(text):
    return len(text.encode("ascii", "ignore").translate(None, _ASCII_NONLETTER))


def norm_title(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\s*\([^)]*\)\s*$", "", s)
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    s = re.sub(r"\b(volume|vol|part|book|tome)\s+[0-9ivxlc]+\b.*$", "", s)
    s = re.sub(r"^(the|a|an)\s+", "", _SP.sub(" ", s).strip())
    return _SP.sub(" ", s).strip()


def title_keys(s):
    full = norm_title(s)
    short = norm_title(re.split(r"[:;]|, or,? | or, ", s or "", maxsplit=1)[0])
    return {k for k in (full, short) if len(k) >= 4}


def gutenberg_titles():
    """Normalized titles of the books the Gutenberg scan scored (results.jsonl, read only)."""
    cache = OUT / "gutenberg_title_keys.json"
    if cache.exists():
        return set(json.loads(cache.read_text()))
    keys = set()
    with open(ROOT / "data/derived/gutenberg_scan/results.jsonl") as f:
        for ln in f:
            m = re.match(r'\{"id": \d+, "title": ("(?:[^"\\]|\\.)*")', ln)
            if not m or '"status": "ok"' not in ln[:600]:
                continue
            t = json.loads(m.group(1))
            t = re.split(r",? by ", t, maxsplit=1)[0]
            keys |= title_keys(t)
    OUT.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(sorted(keys)))
    return keys


def _inv_row(tid, kind, title, year, text, info_list, gut, extra=None):
    from beale.m6_keysearch import tokenize
    nw = len(tokenize(text))
    row = {"id": tid, "kind": kind, "title": title[:200], "year": year, "tier": tier_of(year), "nw": nw,
           "nw_hs": len(tokenize(text, split_hyphens=True)) if "-" in text else nw, "nlet": n_letters(text),
           "unk_tpl": sum(sum(i.unknown.values()) for i in info_list), "unk_words": sum(i.unknown_words for i in info_list),
           "tables": sum(i.tables for i in info_list), "table_chars": sum(i.table_chars for i in info_list),
           "gut": bool(title_keys(title) & gut)}
    if _DOI1.search(text):
        row["doi"] = 2 if _DOI2.search(text) else 1
    if extra:
        row.update(extra)
    return row


def _write_text(fh, rec):
    fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def build_shard(k, raw=None, out=None):
    """Shard k: clean every page, rebuild the works, write the texts to be scanned and one inventory
    row per text. (a) namespace-0 pages and multi-page works; (b) Index: works from Page: pages."""
    from beale.m6_keysearch import tokenize
    from beale.gutenberg_scan import min_words
    raw = Path(raw or OUT / "raw")
    out = Path(out or OUT)
    for sub in ("texts", "inv", "tpl"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    done = out / "inv" / f"{k:02d}.jsonl"
    if done.exists():
        return 0
    gut = gutenberg_titles()
    minw = min_words()
    tpl, unk = Counter(), Counter()
    rows = []
    ft = gzip.open(out / "texts" / f"{k:02d}.jsonl.gz.part", "wt", compresslevel=3, encoding="utf-8")
    fd = gzip.open(out / "texts" / f"doi_{k:02d}.jsonl.gz.part", "wt", compresslevel=3, encoding="utf-8")

    def keep(row, rec):
        rows.append(row)
        if row.get("doi"):
            _write_text(fd, rec)
        if row["tier"] != "later" and row["nw"] >= minw:
            _write_text(ft, rec)

    # ---- (a) namespace 0
    groups = {}
    with gzip.open(raw / f"m_{k:02d}.jsonl.gz", "rt", encoding="utf-8") as f:
        for ln in f:
            title, wt = json.loads(ln)
            groups.setdefault(title.split("/", 1)[0], []).append((title, wt))
    for root, pages in groups.items():
        parts, nxt, years = {}, {}, {}
        for title, wt in pages:
            hf = header_fields(wt)
            text, info = clean_wikitext(wt)
            tpl.update(info.tpl)
            unk.update(info.unknown)
            y = parse_year(hf.get("year"))
            if y is None:
                for c in info.cats:
                    m = _CATYEAR.match(c)
                    if m:
                        y = int(m.group(1))
                        break
            years[title] = y
            t = resolve_link(title, hf.get("next"))
            if t:
                nxt[title] = t
            parts[title] = (text, info)
        root_year = years.get(root)
        if root_year is None:
            ys = [y for y in years.values() if y is not None]
            root_year = Counter(ys).most_common(1)[0][0] if ys else None
        order, chained = reading_order(list(parts), nxt, root)
        with_text = 0
        for title in order:
            text, info = parts[title]
            y = years[title] if years[title] is not None else root_year
            extra = {"root": root, "pages_tags": len(info.pages_tags), "transcl": info.transclusions}
            row = _inv_row("P:" + title, "a_page", title, y, text, [info], gut, extra)
            row["gut"] = bool(title_keys(root) & gut)
            with_text += row["nw"] > 0
            keep(row, {"id": row["id"], "kind": "a_page", "title": title, "year": y, "tier": row["tier"], "text": text})
        if len(order) > 1 and with_text > 1:
            text = "\n\n".join(parts[t][0] for t in order if parts[t][0])
            row = _inv_row("W:" + root, "a_work", root, root_year, text, [parts[t][1] for t in order], gut,
                           {"root": root, "n_parts": with_text, "chained": chained})
            keep(row, {"id": row["id"], "kind": "a_work", "title": root, "year": root_year, "tier": row["tier"], "text": text})
    del groups
    # ---- (b) Index: works
    meta, loose_of = {}, {}
    with gzip.open(raw / "index.jsonl.gz", "rt", encoding="utf-8") as f:
        for ln in f:
            r = json.loads(ln)
            if shard_of(r["name"]) != k:
                continue
            meta[r["name"]] = r
            for i, p in enumerate(r.get("pages") or ()):
                loose_of[p.strip().replace("_", " ")] = (r["name"], i + 1)
    books = {}
    with gzip.open(raw / f"p_{k:02d}.jsonl.gz", "rt", encoding="utf-8") as f:
        for ln in f:
            idx, no, lvl, wt = json.loads(ln)
            books.setdefault(idx, []).append((no, lvl, wt))
    if loose_of:
        with gzip.open(raw / "p_loose.jsonl.gz", "rt", encoding="utf-8") as f:
            for ln in f:
                name, lvl, wt = json.loads(ln)
                hit = loose_of.get(name)
                if hit:
                    books.setdefault(hit[0], []).append((hit[1], lvl, wt))
    levels = json.loads((raw / "levels.json").read_text())
    for idx, pgs in books.items():
        pgs.sort(key=lambda t: t[0])
        m = meta.get(idx, {})
        year = parse_year(m.get("year"))
        title = plain(m.get("title")) or re.sub(r"\.(djvu|pdf)$", "", idx, flags=re.I)
        cleaned, infos = [], []
        for no, lvl, wt in pgs:
            text, info = clean_wikitext(wt)
            tpl.update(info.tpl)
            unk.update(info.unknown)
            infos.append(info)
            cleaned.append((no, lvl, text))
        chunks = page_chunks([t for _, _, t in cleaned])
        text = "\n".join(chunks)
        wpp = [len(tokenize(c)) for c in chunks]
        per_page = [[n for n in (len(_WORDISH.findall(ln)) for ln in t.split("\n")) if n] for _, _, t in cleaned]
        lines = [n for pl in per_page for n in pl]
        lv = levels.get(idx, [0] * 6)
        nos = [no for no, _, _ in cleaned]
        extra = {"n_pages": len(cleaned), "n_pages_l4": sum(1 for _, lvl, _ in cleaned if lvl == 4),
                 "index_pages_all_levels": int(sum(lv)), "index_pages_not_proofread": int(lv[1] + lv[2]),
                 "gaps": int(sum(1 for a, b in zip(nos, nos[1:]) if b - a > 1)), "n_lines": len(lines),
                 "line_words_median": float(np.median(lines)) if lines else 0.0,
                 "pages_ge975": int(sum(1 for n in wpp if n >= 975)), "pages_ge2906": int(sum(1 for n in wpp if n >= 2906)),
                 "pages_lines_ge975": int(sum(1 for pl in per_page if len(pl) >= 975)),
                 "pages_lines_ge2906": int(sum(1 for pl in per_page if len(pl) >= 2906)),
                 "has_index_page": bool(m)}
        row = _inv_row("I:" + idx, "b", title, year, text, infos, gut, extra)
        keep(row, {"id": row["id"], "kind": "b", "title": title, "year": year, "tier": row["tier"],
                   "pages": [[no, t] for no, _, t in cleaned]})
    ft.close()
    fd.close()
    for name in (f"{k:02d}.jsonl.gz", f"doi_{k:02d}.jsonl.gz"):
        (out / "texts" / (name + ".part")).rename(out / "texts" / name)
    (out / "tpl" / f"{k:02d}.json").write_text(json.dumps({"tpl": tpl.most_common(3000), "unknown": unk.most_common(3000)}))
    tmp = done.with_suffix(".part")
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    tmp.rename(done)
    return 0


def cmd_build(args):
    i, n = (int(x) for x in (args.part or "0/1").split("/"))
    if not (OUT / "raw" / "DONE.json").exists():
        print("run extract first", file=sys.stderr)
        return 2
    for k in range(N_SHARDS):
        if k % n != i:
            continue
        if STOP.exists():
            log("build: STOP")
            return 3
        t0 = time.time()
        if (OUT / "inv" / f"{k:02d}.jsonl").exists():
            continue
        build_shard(k)
        log(f"build shard {k:02d} done in {time.time() - t0:.0f} s")
    return 0


def load_inventory():
    rows = []
    for k in range(N_SHARDS):
        p = OUT / "inv" / f"{k:02d}.jsonl"
        if not p.exists():
            raise SystemExit(f"inventory shard {k:02d} missing: run build")
        with open(p) as f:
            for ln in f:
                r = json.loads(ln)
                r["shard"] = k
                rows.append(r)
    return rows


def iter_texts(k, doi=False):
    p = OUT / "texts" / (f"doi_{k:02d}.jsonl.gz" if doi else f"{k:02d}.jsonl.gz")
    with gzip.open(p, "rt", encoding="utf-8") as f:
        for ln in f:
            yield json.loads(ln)


def text_of(rec):
    """Running text of a stored text record ((b): pages joined as page_chunks)."""
    return rec["text"] if "text" in rec else book_text([t for _, t in rec["pages"]])


# =========================================================================== shared scanners (imported, never edited)
_K = {}
GROUPS = ("word", "alpha", "letters", "lines", "page_restart", "refine")
ALPHA_G = ALPHA_FW / len(GROUPS)        # the whole workstream is one family: alpha 0.01 split over six statistic groups
SIZE_BINS = ((975, 3_000), (3_000, 20_000), (20_000, 200_000), (200_000, 10 ** 12))
BIN_NAMES = ("lt3k", "3k_20k", "20k_200k", "ge200k")
DRIFTS = {"none": 0.0, "keyed_all_0.033": 0.033, "1750_1799_0.048": 0.048}   # events per 10 words (results/edition_drift.md)
DRIFT_SIZE_MIX = ((0.28, 1, 1), (0.44, -1, -1), (0.05, 2, 2), (0.05, -2, -2), (0.065, 3, 12), (0.065, -12, -3),
                  (0.0135, 13, 42), (0.0135, -42, -13), (0.0125, 43, 200), (0.0125, -200, -43))
WRONG_INITIAL = 0.0015   # words respelled or substituted at an unchanged offset (edition_drift.md, "First letters")
WINDOW = 12


def K():
    """Lazy imports of the shared scanners and encoders."""
    if not _K:
        from types import SimpleNamespace
        from beale import stats as S
        from beale import period_units as PU
        from beale import drift_refine as DR
        from beale.gutenberg_scan import TARGETS, TARGETS_HS, _alpha, _stats, find_hits, min_words, scan_words, score_body
        from beale.letter_scan import (TARGETS_L, ZBINS, encode_letters, find_letter_hits, letter_stream, miscount,
                                       replace_random, score_letters)
        from beale.m6_keysearch import P4, WORD_RE, clean_markup, slide_scores, tokenize, word_initials
        from beale.ngram import strip_gutenberg
        from beale.period_corpora import _fit
        _K["ns"] = SimpleNamespace(**dict(locals()))
    return _K["ns"]


def sel(tid, salt, frac):
    return zlib.crc32((salt + "|" + tid).encode("utf-8")) / 2 ** 32 < frac


def size_bin(nw):
    for name, (a, b) in zip(BIN_NAMES, SIZE_BINS):
        if a <= nw < b:
            return name
    return None


def zhist(z):
    k = K()
    return np.histogram(np.clip(z, k.ZBINS[0], k.ZBINS[-1] - 1e-6), k.ZBINS)[0]


def line_stream(rec):
    """(b) texts: initials of the printed lines (first word of each line that has a word) and the
    page sections [(page number, index of its first line, number of lines)]."""
    k = K()
    firsts, secs = [], []
    for no, t in rec["pages"]:
        a = len(firsts)
        for ln in t.split("\n"):
            m = k.WORD_RE.search(k.clean_markup(ln)) if ln else None
            if m:
                firsts.append(m.group())
        if len(firsts) > a:
            secs.append((no, a, len(firsts) - a))
    U = k.word_initials(" ".join(firsts)) if firsts else np.zeros(0, np.int64)
    if len(U) != len(firsts):          # a first word that the tokenizer splits differently when rejoined
        U = np.array([int(k.word_initials(w)[0]) for w in firsts], np.int64)
    return np.ascontiguousarray(U, np.int64), secs, firsts


def page_word_starts(rec, split_hyphens):
    """(b) texts: [(page number, index of the page's first word in the running text, words on the page)]."""
    k = K()
    out, n = [], 0
    for (no, _), ch in zip(rec["pages"], page_chunks([t for _, t in rec["pages"]])):
        m = len(k.tokenize(ch, split_hyphens))
        out.append((no, n, m))
        n += m
    return out


def refine_rows(W, cp, starts0, mu, sd):
    """drift_refine at the given 0-based starts -> [(z_raw, z_const, z_ref, slips)], profiles."""
    k = K()
    pen = k.DR.DEFAULTS["pen"]
    out, profs = k.DR.refine_batch(W, cp, np.asarray(starts0, np.int64), pen=pen)
    zf = lambda v: (v / cp.nq - mu) / (sd + 1e-12)  # noqa: E731
    return [(float(zf(o[3])), float(zf(o[5])), float(zf(o[0] - pen * o[1])), int(o[1])) for o in out], profs


# =========================================================================== step 3: inventory
def scanned(r):
    return r["tier"] in SCAN_TIERS and r["nw"] >= 975


def family_sizes(S_):
    """Family sizes of a set of scanned texts (inventory rows): starts, scans or hypotheses per
    statistic group, and texts and words by size bin."""
    k = K()
    tq = {t: int(c.max()) for t, c in k.TARGETS["quad"].items()}
    ta = {t: int(c.max()) for t, c in k.TARGETS["alpha"].items()}
    tl = {t: int(c.max()) for t, c in k.TARGETS_L.items()}
    N = Counter()
    bins = {b: Counter() for b in BIN_NAMES}
    for r in S_:
        nw, nh = r["nw"], r["nw_hs"]
        for t, m in tq.items():
            N["word"] += max(0, nw - m + 1)
            if t in ("B3", "B1_part2") and nh != nw:
                N["word"] += max(0, nh - m + 1)
        for t, m in ta.items():
            N["alpha"] += nw >= m
            if t in ("B3", "B1_part2") and nh != nw:
                N["alpha"] += nh >= m
        for t, m in tl.items():
            N["letters"] += max(0, r["nlet"] - m + 1)
            if r["kind"] == "b":
                N["lines"] += max(0, r["n_lines"] - m + 1)
                N["line_scans"] += r["n_lines"] >= m
        if r["kind"] == "b":
            N["page_restart"] += 2 * (r["pages_ge975"] + r["pages_ge2906"]) + r["pages_lines_ge975"] + r["pages_lines_ge2906"]
        if nw >= MIN_REFINE_WORDS:
            N["refine"] += 2 * 3 * (2 if nh != nw else 1)
        b = bins[size_bin(nw)]
        b["texts"] += 1
        b["words"] += nw
        b["texts_b"] += r["kind"] == "b"
    return N, bins


def cmd_inventory(args):
    k = K()
    rows = load_inventory()
    tq = {t: int(c.max()) for t, c in k.TARGETS["quad"].items()}
    ta = {t: int(c.max()) for t, c in k.TARGETS["alpha"].items()}
    tl = {t: int(c.max()) for t, c in k.TARGETS_L.items()}
    by = {}
    for r in rows:
        d = by.setdefault(r["kind"], {}).setdefault(r["tier"], Counter())
        d["texts"] += 1
        d["words"] += r["nw"]
        d["texts_too_short"] += r["nw"] < 975
        d["words_too_short"] += r["nw"] if r["nw"] < 975 else 0
        if r["nw"] >= 975:
            d["texts_ge975"] += 1
            d["words_ge975"] += r["nw"]
            d["texts_ge975_not_in_gutenberg_scan"] += not r["gut"]
            d["words_ge975_not_in_gutenberg_scan"] += 0 if r["gut"] else r["nw"]
        if r["kind"] == "a_page":
            d["pages_transclusion_only"] += bool(r.get("pages_tags")) and r["nw"] < 50
        if r["kind"] == "b":
            d["pages"] += r["n_pages"]
            d["lines"] += r["n_lines"]
            d["print_like_line_texts"] += 0 < r["line_words_median"] <= 14
    # works: a root counts once (the joined work where there is one, else its single page); every Index: work once
    has_work = {r["root"] for r in rows if r["kind"] == "a_work"}
    works = {}
    for r in rows:
        if r["kind"] == "a_page" and r["root"] in has_work:
            continue
        if r["nw"] < 975:
            continue
        d = works.setdefault("a" if r["kind"] != "b" else "b", {}).setdefault(r["tier"], Counter())
        d["works"] += 1
        d["words"] += r["nw"]
        d["works_not_in_gutenberg_scan"] += not r["gut"]
        d["words_not_in_gutenberg_scan"] += 0 if r["gut"] else r["nw"]
    S_ = [r for r in rows if scanned(r)]
    N, bins = family_sizes(S_)
    tot_words = sum(r["nw"] for r in S_)
    tot_lines = sum(r["n_lines"] for r in S_ if r["kind"] == "b")
    plan = {"f_word": min(1.0, 1.8e8 / max(tot_words, 1)), "f_alpha": min(1.0, 2000 / max(len(S_), 1)),
            "f_lines": min(1.0, 2e8 / max(tot_lines, 1)),
            "control_frac": {b: min(1.0, n / max(bins[b]["texts"], 1)) for b, n in zip(BIN_NAMES, (120, 120, 120, 40))},
            "letters_control_frac": min(1.0, 60 / max(bins["20k_200k"]["texts"], 1)),
            "lines_control_frac": min(1.0, 80 / max(sum(1 for r in S_ if r["kind"] == "b" and r["n_lines"] >= 3500), 1)),
            "page_control_frac": min(1.0, 60 / max(sum(1 for r in S_ if r["kind"] == "b" and r["pages_ge975"] > 0), 1))}
    plan["f_letters"] = plan["f_word"] / 4
    tpl, unk = Counter(), Counter()
    for kk in range(N_SHARDS):
        d = json.loads((OUT / "tpl" / f"{kk:02d}.json").read_text())
        tpl.update(dict(d["tpl"]))
        unk.update(dict(d["unknown"]))
    res = {"t": now(), "extract": json.loads((OUT / "raw" / "DONE.json").read_text()), "n_texts": len(rows),
           "by_kind_tier": {a: {t: dict(c) for t, c in d.items()} for a, d in by.items()},
           "works_ge975": {a: {t: dict(c) for t, c in d.items()} for a, d in works.items()},
           "scan_set": {"texts": len(S_), "words_sum_over_texts": tot_words,
                        "words_distinct": sum(r["nw"] for r in S_ if r["kind"] != "a_work"),
                        "letters": sum(r["nlet"] for r in S_), "lines_b": tot_lines,
                        "by_size_bin": {b: dict(c) for b, c in bins.items()},
                        "texts_refined": sum(1 for r in S_ if r["nw"] >= MIN_REFINE_WORDS)},
           "N_family": dict(N), "null_plan": plan,
           "doi_flagged": sum(1 for r in rows if r.get("doi")), "doi_full": sum(1 for r in rows if r.get("doi") == 2),
           "cleaner": {"template_uses": sum(tpl.values()), "unknown_template_uses": sum(unk.values()),
                       "unknown_words_kept": sum(r["unk_words"] for r in rows if r["kind"] != "a_work"),
                       "words_all": sum(r["nw"] for r in rows if r["kind"] != "a_work"),
                       "tables_dropped": sum(r["tables"] for r in rows if r["kind"] != "a_work"),
                       "table_chars_dropped": sum(r["table_chars"] for r in rows if r["kind"] != "a_work"),
                       "top_templates": tpl.most_common(60), "top_unknown": unk.most_common(120)}}
    (OUT / "inventory.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    print(json.dumps({kk: v for kk, v in res.items() if kk != "cleaner"}, indent=1)[:5000])
    print("unknown share", res["cleaner"]["unknown_template_uses"], "/", res["cleaner"]["template_uses"])
    print(res["cleaner"]["top_unknown"][:80])
    return 0


def inv_map():
    return {r["id"]: r for r in load_inventory()}


# =========================================================================== control 1: B2 on every copy of the Declaration
def cmd_doicheck(args):
    import difflib
    k = K()
    from beale.period_corpora import doi_beale_words
    B2 = np.asarray(k.S.load_ciphers()["B2"], np.int64)
    tq = {"quad": {"B2": B2}}
    def fold(w):
        return w.lower().replace("ſ", "s")
    bw = [fold(w) for w in k.tokenize(" ".join(doi_beale_words()), split_hyphens=True)]
    Wb = k.word_initials(" ".join(doi_beale_words()), split_hyphens=True)
    ok_b = B2 <= len(Wb)
    rows = []
    for kk in range(N_SHARDS):
        for rec in iter_texts(kk, doi=True):
            text = text_of(rec)
            toks = k.tokenize(text, split_hyphens=True)
            Wh = k.word_initials(text, split_hyphens=True)
            W1 = k.word_initials(text)
            row = {"id": rec["id"], "kind": rec["kind"], "title": rec["title"][:120], "year": rec["year"], "tier": rec["tier"],
                   "n_words": int(len(W1))}
            cpb = k.DR.Cipher(B2)
            for lab, WW in (("h1", W1), ("hs", Wh)):
                r = k.scan_words(WW, tq)["quad"]["B2"] if len(WW) >= int(B2.max()) else None
                row[lab] = {"z": r["z"], "start": r["start"], "n_starts": r["n_starts"]} if r else None
                if r:        # slip refinement at the best start, as the scan does for its top starts
                    rr, _ = refine_rows(np.ascontiguousarray(WW, np.int64), cpb, [r["start"] - 1], r["mean"], r["sd"])
                    row[lab].update(gain=round(rr[0][2] - rr[0][1], 3), z_ref=round(rr[0][2], 3), slips=rr[0][3])
            m = _DOI1.search(text)
            p = len(k.tokenize(text[:m.start()], split_hyphens=True)) if m else 0
            if row["hs"] and row["hs"]["z"] >= 6.0:
                p = row["hs"]["start"] - 1          # the scan's own start: the copy of the Declaration it found
            row["full_by_closing_words"] = bool(_DOI2.search(text))
            seg = [fold(w) for w in toks[p: p + 1500]]
            sm = difflib.SequenceMatcher(a=bw, b=seg, autojunk=False)
            blocks = [b for b in sm.get_matching_blocks() if b.size >= 3]
            row["full"] = False
            if blocks:
                offs = [b.b - b.a for b in blocks]
                last = blocks[-1]
                matched = int(sum(b.size for b in blocks))
                row["full"] = matched >= 0.6 * len(bw)
                row["drift"] = {"beale_words_matched": matched, "of": len(bw),
                                "offset_changes": int(sum(1 for x, y in zip(offs, offs[1:]) if x != y)),
                                "net_offset_at_last_match": int(offs[-1] - offs[0]),
                                "max_abs_offset": int(max(abs(o - offs[0]) for o in offs)),
                                "last_beale_word_matched": int(last.a + last.size)}
                s0 = p + offs[0]
                idx = s0 + B2 - 1
                good = ok_b & (idx < len(Wh)) & (idx >= 0)
                row["b2_letters_same_as_beale_numbering"] = round(float((Wh[idx[good]] == Wb[B2[good] - 1]).mean()), 3) if good.any() else None
                row["region_word_index_hs"] = int(p + 1)
            rows.append(row)
    rows.sort(key=lambda r: -(max((r[lab] or {}).get("z", -9) for lab in ("h1", "hs"))))
    (OUT / "doicheck.json").write_text(json.dumps({"t": now(), "n": len(rows), "rows": rows}, indent=1, ensure_ascii=False))
    for r in rows[:60]:
        print(r["id"][:60], r["tier"], r["n_words"], "full" if r["full"] else "part", (r["h1"] or {}).get("z"), (r["hs"] or {}).get("z"),
              (r["hs"] or {}).get("gain"), r.get("drift", {}).get("beale_words_matched"), r.get("drift", {}).get("offset_changes"),
              r.get("b2_letters_same_as_beale_numbering"))
    print(len(rows), "texts with the opening phrase")
    return 0


# =========================================================================== synthetic ciphers (no real cipher involved)
class Pool:
    """Local Gutenberg corpus books (not dump texts): keys and plaintexts for synthetic ciphers."""

    def __init__(self):
        k = K()
        self.W, self.L = [], []
        for f in sorted((ROOT / "data/corpus/gutenberg").glob("*.txt")):
            body = k.strip_gutenberg(f.read_text(errors="ignore"))
            W = k.word_initials(body)
            if len(W) >= 30_000:
                self.W.append(np.ascontiguousarray(W, np.int64))
                self.L.append(k.letter_stream(body))

    def prose(self, n, rng):
        L = self.L[int(rng.integers(len(self.L)))]
        a = int(rng.integers(0, len(L) - n))
        return L[a:a + n]

    def cipher(self, target, rng):
        """A target-shaped cipher that no text can key: English plaintext encoded on a random slice
        of a corpus book whose words have been put in random order, with the target's number
        distribution and Beale-style slips (newspapers_scan.synth_cipher, plus the shuffle, so that
        a dump copy of the same book cannot be a true key inside the null)."""
        k = K()
        nmax, n = int(target.max()), len(target)
        wts = k.DR.number_weights(target, nmax)
        nums, words, _ = k.DR.slipped_numbering(nmax, k.DR.DOI_SLIP_RATE, rng)
        A = self.W[int(rng.integers(len(self.W)))]
        span = int(words.max()) + 1
        p0 = int(rng.integers(0, len(A) - span - 10))
        return k.DR.encode(self.prose(n, rng), rng.permutation(A[p0:p0 + span]), nums, words, wts, rng)


def shapes_frozen():
    """shapes(), read once from the cipher file (independent of the scanners' target dictionaries)."""
    k = K()
    b1 = np.asarray(k.S.load_ciphers()["B1"], np.int64)
    b3 = np.asarray(k.S.load_ciphers()["B3"], np.int64)
    return {"B3": b3, "B1": b1, "B1_in_key": b1[b1 <= 1312], "B1_part2": b1[206:], "B1_part1": b1[:206]}


def shapes():
    """Target shapes: lengths and number distributions of the real targets, used only as weights."""
    return shapes_frozen()


# =========================================================================== step 4: null
FLAG_DELTA = 1.0  # a text where a keyless cipher reaches sqrt(2 ln n_words) + FLAG_DELTA at some start is "non-stationary"
FLAG_IOC = 0.12   # ... or whose word initials have an index of coincidence above this (lists, concordances, registers)
FLAG_X = 0.10     # ... or more than this share of initials that are not Latin letters
FLAG_K = 2        # keyless ciphers per shape (B3, B1 part 2) used for the flag
FLAG_RULE = (f"stratum A = texts whose word-initial stream passes three checks that involve no real cipher: the largest z of "
             f"{FLAG_K} keyless synthetic ciphers per shape (B3, B1 part 2) is below sqrt(2 ln max(words, 1000)) + {FLAG_DELTA}; "
             f"the index of coincidence of the word initials is at most {FLAG_IOC}; at most {FLAG_X:.0%} of the initials are "
             f"not Latin letters")
TAIL0 = 1500      # index of z = 3.0 in letter_scan.ZBINS (bins of 0.01 from -12)


def flag_text(tid, W, pool, sh):
    """Stream check that involves no real cipher: the largest z of FLAG_K keyless synthetic ciphers
    per shape on the text's word-initial stream (seeded by the text id, so every stage gets the same
    value), plus the share of unknown initials ('x') and the index of coincidence of the initials.
    A stationary English stream gives about 4 to 5; a stream that is mostly non-Latin script, a
    table or a word list with a few prose passages gives 10 to 30 for any cipher."""
    k = K()
    rng = np.random.default_rng([835, 9, zlib.crc32(tid.encode("utf-8"))])
    zs = []
    for t in ("B3", "B1_part2"):
        if len(W) <= int(sh[t].max()):
            continue
        for _ in range(FLAG_K):
            sc = k.slide_scores(W, pool.cipher(sh[t], rng), k.P4)
            zs.append(round(float((sc.max() - sc.mean()) / (sc.std() + 1e-12)), 3))
    n = np.bincount(W, minlength=26).astype(float)
    return {"z": zs, "x": round(float(n[23] / max(len(W), 1)), 4),
            "ioc": round(float((n * (n - 1)).sum() / max(1.0, len(W) * (len(W) - 1.0))), 4), "nw": int(len(W))}


def flag_cut(nw):
    return float(np.sqrt(2.0 * np.log(max(nw, 1000))) + FLAG_DELTA)


def flagged(f):
    return (bool(f["z"]) and max(f["z"]) >= flag_cut(f["nw"])) or f["ioc"] > FLAG_IOC or f["x"] > FLAG_X


def _tail(z):
    """Sparse upper tail of a per-start z array: [number of starts, bin indices >= z 3.0, counts]."""
    h = zhist(z)[TAIL0:]
    nz = np.nonzero(h)[0]
    return [int(len(z)), (nz + TAIL0).tolist(), h[nz].tolist()]


def null_shard(kk, plan, pool, sh):
    """Null of one shard. Every sampled text gets its stream flag and fresh keyless ciphers:
    per text, the sparse upper tail of the per-start z (word scans, letter scans), the null
    refinement gains of the top 3 starts and the per-scan alphabet-walk maxima. Texts are kept
    apart so that the thresholds can be computed for the unflagged stratum."""
    k = K()
    rng = np.random.default_rng([835, 1, kk])
    flags, texts = {}, []
    for rec in iter_texts(kk):
        tid = rec["id"]
        do_w, do_a = sel(tid, "null-word", plan["f_word"]), sel(tid, "null-alpha", plan["f_alpha"])
        do_l = sel(tid, "null-word", plan["f_letters"])
        if not (do_w or do_a):
            continue
        text = text_of(rec)
        W = np.ascontiguousarray(k.word_initials(text), np.int64)
        flags[tid] = flag_text(tid, W, pool, sh)
        Wh = np.ascontiguousarray(k.word_initials(text, True), np.int64)
        convs = (("h1", W),) + ((("hs", Wh),) if len(Wh) != len(W) else ())
        row = {"id": tid, "w": {}, "l": {}, "gains": [], "alpha": [], "wmax": []}
        if do_w:
            for t in ("B3", "B1", "B1_in_key", "B1_part2"):
                for lab, WW in convs:
                    if lab == "hs" and t not in ("B3", "B1_part2"):
                        continue
                    if len(WW) < int(sh[t].max()):
                        continue
                    c = pool.cipher(sh[t], rng)
                    sc = k.slide_scores(WW, c, k.P4)
                    mu, sd = float(sc.mean()), float(sc.std())
                    z = (sc - mu) / (sd + 1e-12)
                    row["w"].setdefault(t, []).append(_tail(z))
                    row["wmax"].append((t, lab, len(z), round(float(z.max()), 3)))
                    if len(WW) >= MIN_REFINE_WORDS and t in ("B3", "B1_part2"):
                        st = np.argsort(sc)[::-1][:3]
                        rr, _ = refine_rows(WW, k.DR.Cipher(c), st, mu, sd)
                        row["gains"] += [(t, round(zc, 3), round(zr - zc, 3)) for _, zc, zr, _ in rr]
        if do_a:
            for t in ("B3", "B1_part2", "B1_part1"):
                for lab, WW in convs:
                    if lab == "hs" and t == "B1_part1":
                        continue
                    if len(WW) < int(sh[t].max()):
                        continue
                    r = k._alpha(WW, pool.cipher(sh[t], rng))
                    if r is not None:
                        row["alpha"].append((t, lab, int(r["n_starts"]), round(float(r["z"]), 3)))
        if do_l:
            L = k.letter_stream(text)
            for t in ("B3", "B1_part2"):
                if len(L) >= int(sh[t].max()):
                    sc = k.slide_scores(L, pool.cipher(sh[t], rng), k.P4)
                    row["l"][t] = [_tail((sc - sc.mean()) / (sc.std() + 1e-12))]
        texts.append(row)
    return {"flags": flags, "texts": texts}


def _run_shards(args, name, fn):
    i, n = (int(x) for x in (args.part or "0/1").split("/"))
    d = OUT / name
    d.mkdir(parents=True, exist_ok=True)
    plan = json.loads((OUT / "inventory.json").read_text())["null_plan"]
    pool, sh = Pool(), shapes()
    for kk in range(N_SHARDS):
        if kk % n != i or (d / f"{kk:02d}.json").exists():
            continue
        if STOP.exists():
            log(f"{name}: STOP")
            return 3
        t0 = time.time()
        res = fn(kk, plan, pool, sh)
        tmp = d / f"{kk:02d}.part"
        tmp.write_text(json.dumps(res))
        tmp.rename(d / f"{kk:02d}.json")
        log(f"{name} shard {kk:02d} done in {time.time() - t0:.0f} s")
    return 0


def cmd_null(args):
    return _run_shards(args, "null", null_shard)


LINE_NULL_K = 20


def null_lines_shard(kk, plan, pool, sh):
    """Line-initial streams of the Index: works: LINE_NULL_K synthetic ciphers per text and target,
    the maximum z of each scan (the family is small, and a few list-like streams put lumps in the
    pooled per-start histogram, so the line threshold comes from the per-scan maxima)."""
    k = K()
    rng = np.random.default_rng([835, 3, kk])
    rows = []
    for rec in iter_texts(kk):
        if rec["kind"] != "b":
            continue
        U, _, _ = line_stream(rec)
        if len(U) < 975:
            continue
        for t in ("B3", "B1_part2"):
            if len(U) < int(sh[t].max()):
                continue
            mx = []
            for _ in range(LINE_NULL_K):
                sc = k.slide_scores(U, pool.cipher(sh[t], rng), k.P4)
                mx.append(round(float((sc.max() - sc.mean()) / (sc.std() + 1e-12)), 3))
            rows.append({"id": rec["id"], "target": t, "n_starts": int(len(U) - int(sh[t].max()) + 1),
                         "ioc": k.PU.stream_stats(U)["ioc"], "max_z": mx})
    return {"rows": rows}


def cmd_null_lines(args):
    return _run_shards(args, "null_lines", null_lines_shard)


# =========================================================================== step 5: planted controls
def apply_drift(W, p0, need, rate10, rng):
    """The encoder's edition, as word initials, made from the dump copy W from word p0 on: edition
    drift events at `rate10` per 10 words with M8.25's size mix (size d > 0: the dump copy has d
    words the encoder's edition lacks; d < 0: the encoder's edition has |d| more words), and
    WRONG_INITIAL of the words given another initial. -> (E, number of events, largest |d|)."""
    if rate10 <= 0:
        return W[p0:p0 + need].copy(), 0, 0
    pr = np.array([m[0] for m in DRIFT_SIZE_MIX])
    pr /= pr.sum()
    out, i, got, nev, big = [], p0, 0, 0, 0
    while got < need and i < len(W):
        gap = int(rng.geometric(rate10 / 10.0))
        seg = W[i:i + min(gap, need - got)]
        out.append(seg)
        i += len(seg)
        got += len(seg)
        if got >= need:
            break
        _, lo, hi = DRIFT_SIZE_MIX[int(rng.choice(len(pr), p=pr))]
        d = int(rng.integers(lo, hi + 1))
        nev += 1
        big = max(big, abs(d))
        if d > 0:
            i += d
        else:
            ins = W[rng.integers(0, len(W), -d)]
            out.append(ins)
            got += len(ins)
    E = np.concatenate(out) if out else W[:0].copy()
    if len(E) < need:
        E = np.concatenate([E, W[rng.integers(0, len(W), need - len(E))]])
    sub = rng.random(len(E)) < WRONG_INITIAL
    E[sub] = W[rng.integers(0, len(W), int(sub.sum()))]
    return E, nev, big


def _detect_cell(WW, cs, true, cp, do_refine):
    k = K()
    sc = k.slide_scores(WW, cs, k.P4)
    mu, sd = float(sc.mean()), float(sc.std())
    lo, hi = max(0, true - WINDOW), min(len(sc) - 1, true + WINDOW)
    if lo > hi:
        return None
    s0 = lo + int(np.argmax(sc[lo:hi + 1]))
    r = {"z": round(float((sc[s0] - mu) / (sd + 1e-12)), 3), "rank": int((sc > sc[s0]).sum()) + 1}
    if do_refine:
        rr, _ = refine_rows(WW, cp, [s0], mu, sd)
        r["gain"] = round(rr[0][2] - rr[0][1], 3)
    return r


def control_shard(kk, plan, pool, sh):
    k = K()
    from beale.b3_fabrication_model import names_list
    inv = {}
    with open(OUT / "inv" / f"{kk:02d}.jsonl") as f:
        for ln in f:
            r = json.loads(ln)
            inv[r["id"]] = r
    rows = []
    for rec in iter_texts(kk):
        tid = rec["id"]
        ir = inv[tid]
        b = size_bin(ir["nw"])
        if b is None:
            continue
        do_w = sel(tid, "ctl-word", plan["control_frac"][b])
        do_l = b == "20k_200k" and sel(tid, "ctl-letters", plan["letters_control_frac"])
        do_u = rec["kind"] == "b" and ir["n_lines"] >= 3500 and sel(tid, "ctl-lines", plan["lines_control_frac"])
        do_p = rec["kind"] == "b" and ir["pages_ge975"] > 0 and sel(tid, "ctl-page", plan["page_control_frac"])
        if not (do_w or do_l or do_u or do_p):
            continue
        rng = np.random.default_rng([835, 2, zlib.crc32(tid.encode("utf-8"))])
        text = text_of(rec)
        W = {"h1": np.ascontiguousarray(k.word_initials(text), np.int64),
             "hs": np.ascontiguousarray(k.word_initials(text, True), np.int64)}
        same = len(W["h1"]) == len(W["hs"])
        base = {"id": tid, "kind": rec["kind"], "tier": rec["tier"], "bin": b, "nw": int(len(W["h1"]))}
        if do_w:
            hmap = k.DR.hyphen_map(text)
            lab = "hs" if zlib.crc32(tid.encode("utf-8")) % 2 else "h1"
            for t in ("B3", "B1", "B1_part2"):
                tgt = sh[t]
                n, nmax = len(tgt), int(tgt.max())
                wts = k.DR.number_weights(tgt, nmax)
                num = {"0": k.DR.slipped_numbering(nmax, 0.0, rng), "doi": k.DR.slipped_numbering(nmax, k.DR.DOI_SLIP_RATE, rng)}
                need = max(int(v[1].max()) for v in num.values()) + 1
                Wk = W[lab]
                if len(Wk) < need + 300:
                    continue
                p0 = int(rng.integers(0, len(Wk) - need - 250))
                plain = {"prose": pool.prose(n, rng), "names": names_list(rng, n).astype(np.int64)}
                true = {lab: p0}
                other = "h1" if lab == "hs" else "hs"
                true[other] = int(hmap[p0]) if lab == "h1" else int(np.searchsorted(hmap, p0, side="right") - 1)
                row = dict(base, test="word", target=t, enc_conv=lab, p0=p0, cells={})
                for dname, rate in DRIFTS.items():
                    E, nev, big = apply_drift(Wk, p0, need, rate, rng)
                    for pt, slip in (("prose", "0"), ("prose", "doi"), ("names", "doi")):
                        nums, words, _ = num[slip]
                        cs = k.DR.encode(plain[pt], E, nums, words, wts, rng)
                        cp = k.DR.Cipher(cs)
                        cell = {"drift_events": nev, "drift_max": big}
                        for slab in (lab, other):
                            if slab == "hs" and t == "B1":
                                continue           # score_body scans the whole of B1 under one convention only
                            if slab != lab and same:
                                cell[slab] = cell.get(lab)
                                continue
                            cell[slab] = _detect_cell(W[slab], cs, true[slab], cp,
                                                      len(W[slab]) >= MIN_REFINE_WORDS and t in ("B3", "B1_part2"))
                        row["cells"]["/".join((pt, slip, dname))] = cell
                rows.append(row)
        if do_l:
            L = k.letter_stream(text)
            for t in ("B3", "B1_part2"):
                tgt = sh[t]
                nmax = int(tgt.max())
                if len(L) < nmax + 5000:
                    continue
                p0 = int(rng.integers(0, len(L) - nmax - 4000))
                c0, _ = k.encode_letters(L[p0:], pool.prose(len(tgt), rng), tgt, rng)
                row = dict(base, test="letters", target=t, cells={})
                for rate in (0, 1, 2):
                    c = k.miscount(c0, rate, rng, nmax)[0] if rate else c0
                    sc = k.slide_scores(L, np.ascontiguousarray(c, np.int64), k.P4)
                    lo, hi = max(0, p0 - 20), min(len(sc) - 1, p0 + 20)
                    row["cells"][f"miscount_{rate}_per_1000"] = {"z": round(float((sc[lo:hi + 1].max() - sc.mean()) / (sc.std() + 1e-12)), 3)}
                rows.append(row)
        if do_u:
            U, _, _ = line_stream(rec)
            for t in ("B3", "B1_part2"):
                tgt = sh[t]
                n, nmax = len(tgt), int(tgt.max())
                if len(U) < nmax + 300:
                    continue
                p0 = int(rng.integers(0, len(U) - nmax - 200))
                c0 = k.DR.encode(pool.prose(n, rng), U[p0:], np.arange(1, nmax + 1), np.arange(nmax),
                                 k.DR.number_weights(tgt, nmax), rng)
                row = dict(base, test="lines", target=t, n_lines=int(len(U)), line_words_median=ir["line_words_median"], cells={})
                for frac in (0.0, 0.1, 0.2):
                    c = k.replace_random(c0, frac, rng, nmax) if frac else c0
                    sc = k.slide_scores(U, np.ascontiguousarray(c, np.int64), k.P4)
                    lo, hi = max(0, p0 - 2), min(len(sc) - 1, p0 + 2)
                    row["cells"][f"replaced_{frac}"] = {"z": round(float((sc[lo:hi + 1].max() - sc.mean()) / (sc.std() + 1e-12)), 3)}
                rows.append(row)
        if do_p:
            lab = "hs" if zlib.crc32(tid.encode("utf-8")) % 2 else "h1"
            ps = [p for p in page_word_starts(rec, lab == "hs") if p[2] >= 975]
            tgt = sh["B3"]
            n, nmax = len(tgt), int(tgt.max())
            if ps:
                no, p0, m = ps[int(rng.integers(len(ps)))]
                row = dict(base, test="page_restart", target="B3", enc_conv=lab, page=no, page_words=m, cells={})
                for slip in ("0", "doi"):
                    nums, words, _ = k.DR.slipped_numbering(nmax, 0.0 if slip == "0" else k.DR.DOI_SLIP_RATE, rng)
                    if p0 + int(words.max()) + 1 > len(W[lab]):
                        continue
                    cs = k.DR.encode(pool.prose(n, rng), W[lab][p0:], nums, words, k.DR.number_weights(tgt, nmax), rng)
                    sc = k.slide_scores(W[lab], cs, k.P4)
                    row["cells"][f"slips_{slip}"] = {"z": round(float((sc[p0] - sc.mean()) / (sc.std() + 1e-12)), 3)}
                rows.append(row)
    return {"rows": rows}


def cmd_control(args):
    return _run_shards(args, "control", control_shard)


# =========================================================================== step 6: freeze
def wilson(x, n, z=1.959964):
    if n == 0:
        return [None, None]
    p = x / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(float(max(0.0, c - h)), 3), round(float(min(1.0, c + h)), 3)]


def band(p):
    return "closed" if p >= 0.80 else ("evidence against" if p >= 0.50 else "too weak to decide")


def _load_parts(name):
    out = []
    for kk in range(N_SHARDS):
        p = OUT / name / f"{kk:02d}.json"
        if not p.exists():
            raise SystemExit(f"{name} shard {kk:02d} missing")
        out.append(json.loads(p.read_text()))
    return out


def load_flags():
    """Stream flags of the null sample and of the control hosts (the scan computes every text's flag itself)."""
    flags = {}
    for p in _load_parts("null"):
        flags.update(p["flags"])
    hf = OUT / "control_flags.json"
    if hf.exists():
        flags.update(json.loads(hf.read_text()))
    return flags


def cmd_flag_hosts(args):
    """Stream flags of the control hosts that are not in the null sample."""
    k = K()
    have = load_flags()
    want = {}
    for p in _load_parts("control"):
        for r in p["rows"]:
            if r["id"] not in have:
                want[r["id"]] = None
    inv = inv_map()
    by_shard = {}
    for tid in want:
        by_shard.setdefault(inv[tid]["shard"], set()).add(tid)
    pool, sh = Pool(), shapes()
    out = {}
    for kk, ids in sorted(by_shard.items()):
        for rec in iter_texts(kk):
            if rec["id"] in ids:
                W = np.ascontiguousarray(k.word_initials(text_of(rec)), np.int64)
                out[rec["id"]] = flag_text(rec["id"], W, pool, sh)
    hf = OUT / "control_flags.json"
    old = json.loads(hf.read_text()) if hf.exists() else {}
    old.update(out)
    hf.write_text(json.dumps(old))
    print(len(out), "host flags added;", sum(flagged(f) for f in old.values()), "of", len(old), "flagged")
    return 0


def _pooled(rows, key, t):
    """Pooled per-start histogram (letter_scan.ZBINS) from the sparse per-text tails; the starts
    below z = 3 are put in the first bin (the tail fits use only the total and the tail)."""
    k = K()
    h = np.zeros(len(k.ZBINS) - 1, np.int64)
    for r in rows:
        for n, idx, cnt in r[key].get(t, ()):
            if idx:
                h[np.asarray(idx, np.int64)] += np.asarray(cnt, np.int64)
            h[0] += n - int(sum(cnt))
    return h


def thresholds(inv):
    """Family-wise thresholds for stratum A (texts that pass the stream checks, FLAG_RULE)."""
    k = K()
    parts = _load_parts("null")
    flags = load_flags()
    A = {tid for tid, f in flags.items() if not flagged(f)}
    # family sizes of stratum A: the whole scan set's sizes times the stratum-A share measured on the
    # uniform null sample (the word-null sample, a fraction f_word of the texts)
    f_w = inv["null_plan"]["f_word"]
    S_all = [r for r in load_inventory() if scanned(r)]
    samp = [r for r in S_all if sel(r["id"], "null-word", f_w)]
    samp_A = [r for r in samp if r["id"] in A]
    N_all, _ = family_sizes(S_all)
    N_s, _ = family_sizes(samp)
    N_sA, bins = family_sizes(samp_A)
    N = {g: int(round(N_all[g] * N_sA[g] / N_s[g])) if N_s.get(g) else 0 for g in N_all}
    rows_all = [r for p in parts for r in p["texts"]]
    rows = [r for r in rows_all if r["id"] in A]
    wA, wS = sum(r["nw"] for r in samp_A), sum(r["nw"] for r in samp)
    thr = {"alpha_fw": ALPHA_FW, "groups": len(GROUPS), "alpha_per_group": ALPHA_G, "N_family": N, "N_family_all_strata": dict(N_all),
           "N_family_note": "stratum-A sizes estimated from the null sample; the scan reports the actual sizes",
           "stratum_A": {"rule": FLAG_RULE, "sample_texts": len(samp_A), "sample_words": int(wA),
                         "share_of_texts": round(len(samp_A) / max(len(samp), 1), 4), "share_of_words": round(wA / max(wS, 1), 4),
                         "by_size_bin": {b: dict(c) for b, c in bins.items()}},
           "stratum_B": {"sample_texts": len(samp) - len(samp_A), "sample_words": int(wS - wA),
                         "rule": ("scanned and reported apart; not part of the calibrated family. A stratum-B candidate is "
                                  "listed only if its z is at least the stratum-A threshold and at least 2.0 above the "
                                  "text's own largest keyless-cipher z (uncalibrated; any such candidate goes to A2).")}}
    hists = {}
    for g, key in (("word", "w"), ("letters", "l")):
        per = {}
        hists[g] = {}
        for t in (("B3", "B1", "B1_in_key", "B1_part2") if g == "word" else ("B3", "B1_part2")):
            h = _pooled(rows, key, t)
            hists[g][t] = h
            if h.sum() < 10_000 or not N.get(g):
                continue
            f = k._fit(h, N[g] / ALPHA_G)
            top = k.ZBINS[int(np.nonzero(h)[0][-1])]
            per[t] = {"null_starts": int(h.sum()), "null_max_bin": round(float(top), 2), "gauss": f["gauss_fit"], "exp": f["exp_fit"],
                      "fit_range": f["fit_range"], "empirical": f["empirical"],
                      "z": round(max(f["gauss_fit"]["z_at_1_over_N"], f["exp_fit"]["z_at_1_over_N"]), 3)}
        thr[g] = {"per_target": per, "T": max(v["z"] for v in per.values()) if per else None,
                  "rule": "max over targets of max(Gaussian-tail, exponential-tail) z at alpha_g / N expected null exceedances"}
        hall = {t: _pooled(rows_all, key, t) for t in hists[g]}
        thr[g]["before_the_stream_filter"] = {t: {"null_starts": int(h.sum()), "null_max_bin": round(float(k.ZBINS[int(np.nonzero(h)[0][-1])]), 2)}
                                              for t, h in hall.items() if h.sum()}
    # lines: per-scan maxima of the Index: works in stratum A, exponential tail above their 99th percentile
    if N.get("line_scans"):
        B_known = {tid for tid, f in flags.items() if flagged(f)}      # line null: texts known to be stratum B are left out
        lrows = [r for p in _load_parts("null_lines") for r in p["rows"] if r["id"] not in B_known]
        lm = np.array([z for r in lrows for z in r["max_z"]], float)
        tm = k.DR.tail_model(lm, 0.99)
        thr["lines"] = {"line_scans": N["line_scans"], "null_scan_maxima": int(len(lm)), "tail_q99": tm,
                        "null_max": round(float(lm.max()), 3),
                        "T": round(float(k.DR.tail_threshold(tm, N["line_scans"], ALPHA_G)), 3),
                        "rule": "per-scan maxima, exponential tail above q99, K = line scans in the family"}
    else:
        thr["lines"] = {"T": None}
    # restart per page: page starts are a subset of the sliding starts of the same streams
    if N.get("page_restart"):
        per = {}
        for t in ("B3", "B1_part2"):
            f = k._fit(hists["word"][t], N["page_restart"] / ALPHA_G)
            per[t] = round(max(4.0, f["gauss_fit"]["z_at_1_over_N"], f["exp_fit"]["z_at_1_over_N"]), 3)
        thr["page_restart"] = {"per_target": per, "T": max(per.values()), "null_from": "word", "floor": 4.0}
    else:
        thr["page_restart"] = {"T": None, "note": "no page long enough"}
    # alpha: per-scan maxima, exponential tail above the 95th percentile, over the number of alpha scans; floor 7.0
    am = np.array([x[3] for r in rows for x in r["alpha"]], float)
    tm = k.DR.tail_model(am, 0.95)
    ta = float(k.DR.tail_threshold(tm, max(N.get("alpha", 1), 1), ALPHA_G))
    thr["alpha"] = {"null_scans": int(len(am)), "tail": tm, "calibrated": round(ta, 3), "null_max": round(float(am.max()), 3),
                    "T": round(max(7.0, ta), 3), "floor": 7.0}
    # refinement gain: drift_refine's frozen tail model and the dump's own null, whichever is higher
    cal = json.loads(k.DR.CAL_PATH.read_text())
    thr["refine"] = {"K": N.get("refine", 0), "per_target": {}}
    for t in ("B3", "B1_part2"):
        g = np.array([x[2] for r in rows for x in r["gains"] if x[0] == t and x[1] >= 3.5], float)
        tm_c = cal["null"]["targets"][t]["tail_zconst_ge_3.5"]
        a = float(k.DR.tail_threshold(tm_c, max(N.get("refine", 1) // 2, 1), ALPHA_G))
        tm_d = k.DR.tail_model(g, 0.95) if len(g) >= 200 else None
        b = float(k.DR.tail_threshold(tm_d, max(N.get("refine", 1) // 2, 1), ALPHA_G)) if tm_d else None
        thr["refine"]["per_target"][t] = {"drift_refine_calibration": round(a, 3), "dump_null": round(b, 3) if b else None,
                                          "dump_null_candidates": int(len(g)), "dump_null_max": round(float(g.max()), 3) if len(g) else None,
                                          "T": round(max(a, b or 0.0), 3)}
    wm = np.array([x[3] for r in rows for x in r["wmax"]], float)
    wm_all = np.array([x[3] for r in rows_all for x in r["wmax"]], float)
    thr["null_summary"] = {"texts_sampled": len(rows_all), "texts_sampled_stratum_A": len(rows), "word_scans": int(len(wm)),
                           "word_max_z_stratum_A": round(float(wm.max()), 3) if len(wm) else None,
                           "word_max_z_all": round(float(wm_all.max()), 3) if len(wm_all) else None,
                           "word_scans_all_ge7": int((wm_all >= 7).sum()), "word_scans_A_ge6": int((wm >= 6).sum())}
    return thr


def power(thr, inv):
    flags = load_flags()
    rows_all = [r for p in _load_parts("control") for r in p["rows"]]
    rows = [r for r in rows_all if not flagged(flags[r["id"]])]
    Tw = thr["word"]["T"]
    Tg = {t: v["T"] for t, v in thr["refine"]["per_target"].items()}
    wts = {b: thr["stratum_A"]["by_size_bin"][b].get("words", 0) for b in BIN_NAMES}

    def found(cell, t):
        for lab in ("h1", "hs"):
            r = cell.get(lab)
            if not r:
                continue
            if r["z"] >= Tw or ("gain" in r and r["rank"] <= 3 and r["gain"] >= Tg[t]):
                return True
        return False

    out = {"word": {}, "weights_words_by_bin": wts, "n_rows": len(rows), "n_rows_dropped_stratum_B_hosts": len(rows_all) - len(rows)}
    for t in ("B3", "B1", "B1_part2"):
        rt = [r for r in rows if r["test"] == "word" and r["target"] == t]
        cells = sorted({c for r in rt for c in r["cells"]})
        out["word"][t] = {}
        for c in cells:
            per, acc, wsum = {}, 0.0, 0.0
            for b in BIN_NAMES:
                rb = [r for r in rt if r["bin"] == b and c in r["cells"]]
                x = sum(found(r["cells"][c], t) for r in rb)
                per[b] = {"found": x, "n": len(rb), "power": round(x / len(rb), 3) if rb else None, "wilson95": wilson(x, len(rb))}
                if rb and wts[b]:
                    acc += wts[b] * x / len(rb)
                    wsum += wts[b]
            x, n = sum(v["found"] for v in per.values()), sum(v["n"] for v in per.values())
            pw = round(acc / wsum, 3) if wsum else None
            out["word"][t][c] = {"by_bin": per, "power_words_weighted": pw, "pooled_texts": round(x / n, 3) if n else None,
                                 "pooled_wilson95": wilson(x, n), "band": band(pw) if pw is not None else None}
    for test, T in (("letters", thr["letters"]["T"]), ("lines", thr["lines"]["T"]), ("page_restart", thr["page_restart"]["T"])):
        out[test] = {}
        for t in ("B3", "B1_part2"):
            rt = [r for r in rows if r["test"] == test and r["target"] == t]
            d = {}
            for c in sorted({c for r in rt for c in r["cells"]}):
                zs = [r["cells"][c]["z"] for r in rt if c in r["cells"]]
                x = sum(z >= T for z in zs) if T is not None else 0
                d[c] = {"found": int(x), "n": len(zs), "power": round(x / len(zs), 3) if zs else None, "wilson95": wilson(x, len(zs)),
                        "median_z": round(float(np.median(zs)), 2) if zs else None, "band": band(x / len(zs)) if zs else None}
            if d:
                out[test][t] = d
    return out


HEADLINE = {"B3": "names/doi/keyed_all_0.033", "B1": "prose/doi/keyed_all_0.033", "B1_part2": "prose/doi/keyed_all_0.033"}
CLEAN = "prose/0/none"


def cmd_freeze(args):
    if FROZEN.exists():
        print("already frozen:", FROZEN)
        return 1
    inv = json.loads((OUT / "inventory.json").read_text())
    thr = thresholds(inv)
    pw = power(thr, inv)
    fz = {"workstream": "M8.35", "ledger": "H251", "frozen_at": now(), "dump": inv["extract"]["dump"],
          "rule": ("One family: every scanned text x target x statistic x convention (x rule on Index: works), family-wise "
                   "alpha 0.01 split equally over six statistic groups. A candidate is any of: word-scan quadgram z >= word.T "
                   "(score_body: B3, B1, B1 within the key, B1 part 2; hyphenated = 1 and = 2 words); alphabet-walk z >= alpha.T; "
                   "letter-count z >= letters.T; line-initial continuous z >= lines.T; restart per page (word count or line "
                   "count from a page's first word or line) z >= page_restart.T; slip-refinement gain >= refine.T for one of "
                   f"the top 3 starts of a text of at least {MIN_REFINE_WORDS} words (B3, B1 part 2). Scanned tiers: dated to "
                   "1822, 1823-1885, undated; texts of at least 975 words. The calibrated family is stratum A ("
                   + FLAG_RULE + "). Stratum B (the "
                   "rest: streams on which any cipher scores high) is scanned and reported apart; there a quadgram, letter, "
                   "line or page candidate must also be 2.0 above the text's own keyless-cipher z, and a gain candidate 2.0 "
                   "above refine.T (uncalibrated). A candidate is not a find: it goes through results/acceptance_rule.md A2-A7."),
          "thresholds": thr, "power": pw, "headline_cells": HEADLINE, "clean_cell": CLEAN,
          "bands": {t: {"headline_cell": HEADLINE[t], "headline_power": pw["word"][t][HEADLINE[t]]["power_words_weighted"],
                        "headline_band": pw["word"][t][HEADLINE[t]]["band"],
                        "clean_power": pw["word"][t][CLEAN]["power_words_weighted"], "clean_band": pw["word"][t][CLEAN]["band"]}
                    for t in ("B3", "B1", "B1_part2")}}
    FROZEN.write_text(json.dumps(fz, indent=1))
    print(json.dumps({"T": {g: thr[g]["T"] if "T" in thr[g] else thr[g]["per_target"] for g in GROUPS}, "bands": fz["bands"]}, indent=1))
    return 0


def frozen_committed():
    """True only if frozen.json is tracked, unmodified, and in a commit (the pre-registration proof)."""
    if not FROZEN.exists():
        return False
    rel = str(FROZEN.relative_to(ROOT))
    a = subprocess.run(["git", "-C", str(ROOT), "log", "--oneline", "-1", "--", rel], capture_output=True, text=True)
    b = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", rel], capture_output=True, text=True)
    return bool(a.stdout.strip()) and not b.stdout.strip()


# =========================================================================== step 7: the real pass
def _dec(a):
    return "".join(chr(97 + int(x)) for x in a)


def scan_text(rec, thr):
    """One text against the real targets -> (record, candidates). Only called after the freeze commit."""
    k = K()
    t0 = time.time()
    text = text_of(rec)
    tid, title = rec["id"], rec["title"]
    fields, _ = k.score_body(tid, title, text)
    out = {"id": tid, "kind": rec["kind"], "tier": rec["tier"], "year": rec["year"], **fields}
    hits = []
    if fields.get("status") == "too_short":
        return out, hits
    Tw, Ta, near = thr["word"]["T"], thr["alpha"]["T"], 1.0     # candidates within `near` of a threshold are logged too
    Wc = {}

    def Wof(hs):
        if hs not in Wc:
            Wc[hs] = np.ascontiguousarray(k.word_initials(text, hs), np.int64)
        return Wc[hs]
    if "pool" not in _K:
        _K["pool"], _K["shapes"] = Pool(), shapes_frozen()
    fl = flag_text(tid, Wof(False), _K["pool"], _K["shapes"])
    fmax = max(fl["z"]) if fl["z"] else 0.0
    out["flag"] = fl
    out["stratum"] = strat = "B" if flagged(fl) else "A"

    def above(z, T, margin=2.0):
        """Stratum A: the frozen threshold. Stratum B: also `margin` above the text's own keyless-cipher z."""
        return bool(T is not None and z >= T and (strat == "A" or z >= fmax + margin))

    def log_it(z, T):
        return T is not None and z >= T - near and (strat == "A" or z >= fmax + 1.0)
    for key, hs, tg in (("quad", False, k.TARGETS), ("quad_hs", True, k.TARGETS_HS), ("alpha", False, k.TARGETS),
                        ("alpha_hs", True, k.TARGETS_HS)):
        stat = key.split("_")[0]
        T = Tw if stat == "quad" else Ta
        for t, r in (fields.get(key) or {}).items():
            if r is None or not (log_it(r["z"], T) if stat == "quad" else r["z"] >= T - near):
                continue
            hh = k.find_hits(tid, title, Wof(hs), {stat: {t: r}}, lambda hs=hs: k.tokenize(text, hs), targets=tg, z_hit=T - near)
            for h in hh:
                h.update(group="word" if stat == "quad" else "alpha", conv="hs" if hs else "h1", threshold=T, stratum=strat,
                         above=above(r["z"], T) if stat == "quad" else bool(r["z"] >= T))
            hits += hh
    # letter count
    L = k.letter_stream(text)
    out["n_letters"] = int(len(L))
    if len(L) >= 975:
        ls = k.score_letters(L)
        out["letters"] = ls["quad"]
        T = thr["letters"]["T"]
        for t, r in ls["quad"].items():
            if r is not None and log_it(r["z"], T):
                c = k.TARGETS_L[t]
                hits.append({"id": tid, "title": title, "group": "letters", "target": t, "z": r["z"], "start": r["start"], "threshold": T,
                             "stratum": strat, "above": above(r["z"], T), "decoded": _dec(L[r["start"] - 1 + c - 1][:120])})
    # slip refinement of the top 3 starts (texts of at least MIN_REFINE_WORDS words)
    if fields["n_words"] >= MIN_REFINE_WORDS:
        out["refine"] = {}
        for key, hs in (("quad", False), ("quad_hs", True)):
            for t in ("B3", "B1_part2"):
                r = (fields.get(key) or {}).get(t)
                if not r:
                    continue
                cp = k.DR.Cipher(k.TARGETS["quad"][t])
                st = [s - 1 for s, _ in r["top3"]]
                rr, profs = refine_rows(Wof(hs), cp, st, r["mean"], r["sd"])
                gs = [zr - zc for _, zc, zr, _ in rr]
                b = int(np.argmax(gs))
                T = thr["refine"]["per_target"][t]["T"]
                out["refine"][f"{key}_{t}"] = {"gain": round(gs[b], 3), "start": st[b] + 1, "z_raw": round(rr[b][0], 3),
                                               "z_ref": round(rr[b][2], 3), "slips": rr[b][3], "all": [round(g, 3) for g in gs]}
                if gs[b] >= T - 0.5:
                    hits.append({"id": tid, "title": title, "group": "refine", "target": t, "conv": "hs" if hs else "h1", "gain": round(gs[b], 3),
                                 "z_raw": round(rr[b][0], 3), "z_ref": round(rr[b][2], 3), "start": st[b] + 1, "threshold": T,
                                 "stratum": strat, "above": bool(gs[b] >= T + (0.0 if strat == "A" else 2.0)), "slips": rr[b][3],
                                 "decoded": k.DR.decode(Wof(hs), cp, st[b], profs[b])[:120]})
    # (b): printed lines as units, pages as sections
    if rec["kind"] == "b":
        U, secs, firsts = line_stream(rec)
        out["n_lines"] = int(len(U))
        un = {}
        if len(U) >= 975:
            T = thr["lines"]["T"]
            for t, r in k.PU.scan_stream(U, k.TARGETS_L)["quad"].items():
                if r is None:
                    continue
                un[f"cont_{t}"] = {"z": r["z"], "start": r["start"], "n_starts": r["n_starts"]}
                if log_it(r["z"], T):
                    c = k.TARGETS_L[t]
                    dec = k.PU.decode_at(U, c, r["start"])
                    hits.append({"id": tid, "title": title, "group": "lines", "target": t, "z": r["z"], "start_line": r["start"],
                                 "threshold": T, "stratum": strat, "above": above(r["z"], T), "decoded": _dec(dec[:120]),
                                 "first_words": " ".join(firsts[r["start"] - 1: r["start"] + 19]),
                                 **k.PU.unit_triage(dec, U[r["start"] - 1: r["start"] - 1 + int(c.max())])})
        Tp = thr["page_restart"]["T"]
        for t, c in k.TARGETS_L.items():
            m = int(c.max())
            if any(n >= m for _, _, n in secs):
                r = k.PU.restart_scan(U, c, secs)
                if r.get("n_sections"):
                    un[f"restart_lines_{t}"] = {kk: r[kk] for kk in ("n_sections", "best_z", "best_section", "best_start")}
                    if log_it(r["best_z"], Tp):
                        hits.append({"id": tid, "title": title, "group": "page_restart", "rule": "lines", "target": t, "z": r["best_z"],
                                     "page": r["best_section"], "threshold": Tp, "stratum": strat, "above": above(r["best_z"], Tp),
                                     "decoded": _dec(k.PU.decode_at(U, c, r["best_start"])[:120])})
        if any(len(t_) >= 2000 for _, t_ in rec["pages"]):
            for hs in (False, True):
                ps = page_word_starts(rec, hs)
                for t, c in k.TARGETS_L.items():
                    m = int(c.max())
                    el = [(no, s) for no, s, n in ps if n >= m]
                    if not el or len(Wof(hs)) < m:
                        continue
                    zs = k.PU.z_at(k.slide_scores(Wof(hs), c, k.P4), [s for _, s in el])
                    b = int(np.argmax(zs))
                    un[f"restart_words_{'hs' if hs else 'h1'}_{t}"] = {"n_pages": len(el), "best_z": round(zs[b], 3), "page": el[b][0],
                                                                      "start": el[b][1] + 1}
                    if log_it(zs[b], Tp):
                        s0 = el[b][1]
                        hits.append({"id": tid, "title": title, "group": "page_restart", "rule": "words", "conv": "hs" if hs else "h1",
                                     "target": t, "z": round(zs[b], 3), "page": el[b][0], "start": s0 + 1, "threshold": Tp,
                                     "stratum": strat, "above": above(zs[b], Tp), "decoded": _dec(Wof(hs)[s0 + c - 1][:120])})
        out["units"] = un
    out["secs"] = round(time.time() - t0, 2)
    return out, hits


def cmd_scan(args):
    if not frozen_committed():
        print("refusing: data/derived/wikisource_scan/frozen.json is not committed (pre-registration first)", file=sys.stderr)
        return 2
    thr = json.loads(FROZEN.read_text())["thresholds"]
    i, n = (int(x) for x in (args.part or "0/1").split("/"))
    d = OUT / "scan"
    d.mkdir(parents=True, exist_ok=True)
    for tier in SCAN_TIERS:                      # the dated tiers first, across all shards
        for kk in range(N_SHARDS):
            mark = d / f"{kk:02d}.{tier}.done"
            if kk % n != i or mark.exists():
                continue
            resf, hitf = d / f"{kk:02d}.jsonl", d / f"{kk:02d}.hits.jsonl"
            done = set()
            if resf.exists():
                for ln in resf.read_text().splitlines():
                    try:
                        done.add(json.loads(ln)["id"])
                    except (ValueError, KeyError):
                        pass
            t0, nw, nt = time.time(), 0, 0
            with open(resf, "a") as fr, open(hitf, "a") as fh:
                for rec in iter_texts(kk):
                    if rec["tier"] != tier or rec["id"] in done:
                        continue
                    if STOP.exists():
                        log(f"scan part {i}/{n}: STOP in shard {kk:02d}")
                        return 3
                    try:
                        out, hits = scan_text(rec, thr)
                    except Exception as ex:  # keep going; the record says why
                        out, hits = {"id": rec["id"], "kind": rec["kind"], "tier": rec["tier"], "status": "error",
                                     "error": repr(ex)[:300]}, []
                    fr.write(json.dumps(out) + "\n")
                    for h in hits:
                        fh.write(json.dumps(h, ensure_ascii=False) + "\n")
                    fr.flush()
                    fh.flush()
                    nw += out.get("n_words") or 0
                    nt += 1
            mark.write_text(now())
            log(f"scan {tier} shard {kk:02d} done: {nt} texts, {nw} words, {time.time() - t0:.0f} s")
    return 0


# =========================================================================== step 8: summary
def cmd_report(args):
    fz = json.loads(FROZEN.read_text())
    thr = fz["thresholds"]
    d = OUT / "scan"
    best, cnt, errors = {}, Counter(), []
    words = Counter()
    shards_done = {t: sum(1 for kk in range(N_SHARDS) if (d / f"{kk:02d}.{t}.done").exists()) for t in SCAN_TIERS}

    def upd(key, z, r, extra):
        if z is None:
            return
        cur = best.get(key)
        if cur is None or z > cur["z"]:
            best[key] = {"z": z, "id": r["id"], "tier": r["tier"], "kind": r["kind"], **extra}
    for kk in range(N_SHARDS):
        p = d / f"{kk:02d}.jsonl"
        if not p.exists():
            continue
        with open(p) as f:
            for ln in f:
                r = json.loads(ln)
                if r.get("status") == "error":
                    errors.append({"id": r["id"], "error": r.get("error")})
                    continue
                cnt[f"texts|{r['kind']}|{r['tier']}"] += 1
                if r.get("status") == "too_short":
                    cnt["too_short"] += 1
                    continue
                st_ = r.get("stratum", "A")
                cnt[f"texts_stratum_{st_}|{r['tier']}"] += 1
                words[f"stratum_{st_}|{r['tier']}"] += r["n_words"]
                words[f"{r['kind']}|{r['tier']}"] += r["n_words"]
                if st_ == "B":          # stratum B is reported apart: its best values are keyed with a B| prefix
                    for key in ("quad", "quad_hs", "letters"):
                        for t, v in (r.get(key) or {}).items():
                            if v:
                                upd(f"B|{key}|{t}", v["z"], r, {"start": v["start"], "flag_max": max(r["flag"]["z"])})
                    for key, v in (r.get("refine") or {}).items():
                        upd(f"B|refine|{key}", v["gain"], r, {"start": v["start"], "z_raw": v["z_raw"]})
                    for key in ("alpha", "alpha_hs"):
                        for t, v in (r.get(key) or {}).items():
                            if v:
                                upd(f"{key}|{t}", v["z"], r, {"start": v["start"]})
                    continue
                for key in ("quad", "quad_hs", "alpha", "alpha_hs", "letters"):
                    for t, v in (r.get(key) or {}).items():
                        if v:
                            upd(f"{key}|{t}", v["z"], r, {"start": v["start"]})
                            upd(f"{key}|{t}|{r['tier']}", v["z"], r, {"start": v["start"]})
                            cnt[f"scans|{key}"] += 1
                            cnt[f"starts|{key}"] += v.get("n_starts", 0)
                for key, v in (r.get("refine") or {}).items():
                    upd(f"refine|{key}", v["gain"], r, {"start": v["start"], "z_raw": v["z_raw"], "slips": v["slips"]})
                    cnt["refine_candidates"] += len(v["all"])
                for key, v in (r.get("units") or {}).items():
                    upd(f"units|{key}", v.get("z", v.get("best_z")), r, {kk_: vv for kk_, vv in v.items() if kk_ not in ("z", "best_z")})
                    if key.startswith("restart"):
                        cnt["page_restart_hypotheses"] += v.get("n_pages", v.get("n_sections", 0))
                    else:
                        cnt["line_starts"] += v.get("n_starts", 0)
    hits = []
    for kk in range(N_SHARDS):
        p = d / f"{kk:02d}.hits.jsonl"
        if p.exists():
            hits += [json.loads(ln) for ln in p.read_text().splitlines() if ln.strip()]
    above = [h for h in hits if h.get("above")]
    res = {"t": now(), "shards_done": shards_done, "of": N_SHARDS, "texts_and_words_scanned": {"texts": dict(cnt), "words": dict(words)},
           "thresholds": {g: thr[g].get("T", thr[g].get("per_target")) for g in GROUPS}, "best": best,
           "n_logged_near_threshold": len(hits), "n_above_threshold": len(above), "above_threshold": above,
           "near_threshold_top": sorted(hits, key=lambda h: -(h.get("z", h.get("gain", 0)) - h["threshold"]))[:25], "errors": errors[:50],
           "n_errors": len(errors)}
    (OUT / "scan_summary.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    print(json.dumps({kk: v for kk, v in res.items() if kk not in ("near_threshold_top",)}, indent=1, ensure_ascii=False)[:9000])
    return 0


def cmd_results(args):
    """Collect every stage's output into results/wikisource_scan.json."""
    def load(name):
        p = OUT / name
        return json.loads(p.read_text()) if p.exists() else None
    inv, doi, fz, summ, tri = load("inventory.json"), load("doicheck.json"), load("frozen.json"), load("scan_summary.json"), load("triage.json")
    res = {"workstream": "M8.35", "ledger": "H251", "updated": now(), "selftest": load("selftest.json"),
           "inventory": {k_: v for k_, v in (inv or {}).items() if k_ != "cleaner"} if inv else None,
           "cleaner": {k_: (v[:40] if isinstance(v, list) else v) for k_, v in inv["cleaner"].items()} if inv else None,
           "doi_check": doi, "frozen": fz, "scan": summ, "triage": tri, "best_candidate": load("best_candidate.json"),
           "triage_shuffle_check": load("triage_shuffle_check.json")}
    RES_JSON.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    print("wrote", RES_JSON, RES_JSON.stat().st_size, "bytes")
    return 0


def cmd_triage(args):
    """Acceptance rule, first checks, for every candidate above its threshold: the tags the scan
    recorded, A2 (held-out halves, beale.scan_triage.a2) on the stream it came from, and a keyless
    comparison: KEYLESS_N synthetic ciphers of the same shape through the same statistic on the same
    text (how often a cipher that cannot have a key there does as well)."""
    k = K()
    from beale.scan_triage import a2
    summ = json.loads((OUT / "scan_summary.json").read_text())
    inv = inv_map()
    rng = np.random.default_rng(2)
    pool, sh = Pool(), shapes_frozen()
    KEYLESS_N = 20
    rows, cache = [], {}
    by_shard = {}
    # also, for the record, stratum-A candidates below their frozen threshold but at or above the
    # Gutenberg scan's z >= 7.0 (they are not candidates under this workstream's rule)
    extra = [dict(h, below_frozen_threshold=True) for h in summ["near_threshold_top"]
             if not h.get("above") and h.get("stratum") == "A" and h.get("z", 0) >= 7.0]
    todo = summ["above_threshold"] + extra
    for h in todo:
        by_shard.setdefault(inv[h["id"]]["shard"], set()).add(h["id"])
    recs = {}
    for kk, ids in by_shard.items():
        for r in iter_texts(kk):
            if r["id"] in ids:
                recs[r["id"]] = r
    for h in todo:
        rec = recs.get(h["id"])
        if rec is None:
            continue
        text = text_of(rec)
        hs = h.get("conv") == "hs" or h.get("hyphens") == "split"
        if h["group"] == "letters":
            S_ = k.letter_stream(text)
        elif h["group"] == "lines" or h.get("rule") == "lines":
            S_ = line_stream(rec)[0]
        else:
            S_ = k.word_initials(text, hs)
        S_ = np.ascontiguousarray(S_, np.int64)
        c = k.TARGETS["quad"].get(h["target"], k.TARGETS["alpha"].get(h["target"]))
        res = a2(S_, np.asarray(c, np.int64), rng)
        if h.get("start") and h["group"] in ("letters", "word"):    # the full decode and its key text, for the report
            s0 = h["start"] - 1
            h = dict(h, decoded_full=_dec(S_[s0 + np.asarray(c, np.int64) - 1]))
            if h["group"] == "letters":
                h["key_text_start"] = re.sub(r"\s+", " ", text)[:0]
        key = (h["id"], h["group"], h["target"], hs)
        if key not in cache and h["group"] != "alpha":
            vals = []
            krng = np.random.default_rng([835, 7, zlib.crc32(repr(key).encode("utf-8"))])
            for _ in range(KEYLESS_N):
                cs = pool.cipher(sh[h["target"]], krng)
                sc = k.slide_scores(S_, cs, k.P4)
                mu, sd = float(sc.mean()), float(sc.std())
                if h["group"] == "refine":
                    st = np.argsort(sc)[::-1][:3]
                    rr, _ = refine_rows(S_, k.DR.Cipher(cs), st, mu, sd)
                    vals.append(max(zr - zc for _, zc, zr, _ in rr))
                else:
                    vals.append(float((sc.max() - mu) / (sd + 1e-12)))
            cache[key] = [round(v, 3) for v in vals]
        kv = cache.get(key)
        real = h.get("gain") if h["group"] == "refine" else h.get("z")
        n = np.bincount(np.array([ord(x) - 97 for x in h.get("decoded", "") if "a" <= x <= "z"], np.int64), minlength=26).astype(float)
        m = max(n.sum(), 2.0)
        rows.append({**h, "a2": res, "a2_pass": all(x["z_heldout"] >= 3.0 for x in res),
                     "decode_ioc_first_120": round(float((n * (n - 1)).sum() / (m * (m - 1))), 4),
                     "stream_flag": inv[h["id"]].get("flag"), "keyless": kv,
                     "keyless_at_or_above_real": int(sum(v >= real for v in kv)) if kv else None,
                     "keyless_max": max(kv) if kv else None})
    (OUT / "triage.json").write_text(json.dumps({"t": now(), "keyless_n": KEYLESS_N, "rows": rows}, indent=1, ensure_ascii=False))
    for r in rows:
        print(r["id"][:44], r["group"], r["target"], r.get("conv", ""), r.get("z", r.get("gain")), "A2", [x["z_heldout"] for x in r["a2"]],
              r["a2_pass"], "keyless>=real", r["keyless_at_or_above_real"], "of", KEYLESS_N, "max", r["keyless_max"], r.get("decoded", "")[:40])
    print(len(rows), "candidates above threshold;", sum(r["a2_pass"] for r in rows), "pass A2")
    return 0


# =========================================================================== selftest
SAMPLE_XML = """<mediawiki xmlns="http://www.mediawiki.org/xml/export-0.11/" version="0.11" xml:lang="en">
  <siteinfo><sitename>Wikisource</sitename><namespaces><namespace key="0" case="first-letter" /></namespaces></siteinfo>
  <page><title>A Work</title><ns>0</ns><id>1</id>
    <revision><id>11</id><text bytes="10" xml:space="preserve">{{header
 | title = A Work
 | author = [[Author:Some One|Some One]]
 | year = 1820
 | next = [[/Chapter 1/]]
 | notes = A note with {{sc|braces}} and a link [[x|y]].
}}
&lt;pages index="A Work.djvu" from=1 to=2 /&gt;
[[Category:1820 works]]</text></revision></page>
  <page><title>Old title</title><ns>0</ns><id>2</id><redirect title="A Work" />
    <revision><id>12</id><text xml:space="preserve">#REDIRECT [[A Work]]</text></revision></page>
  <page><title>Page:A Work.djvu/1</title><ns>104</ns><id>3</id>
    <revision><id>13</id><text xml:space="preserve">&lt;noinclude&gt;&lt;pagequality level="4" user="X" /&gt;{{rh|2|RUNNING HEAD|}}&lt;/noinclude&gt;{{c|{{larger|CHAPTER I.}}}}

{{di|T}}HE first line of the page
runs on to a second line&lt;ref&gt;A note that is not text.&lt;/ref&gt; and
ends with a bro-
ken word and a {{hws|hyphen|hyphenated}}&lt;noinclude&gt;{{smallrefs}}&lt;/noinclude&gt;</text></revision></page>
  <page><title>Page:A Work.djvu/2</title><ns>104</ns><id>4</id>
    <revision><id>14</id><text xml:space="preserve">&lt;noinclude&gt;&lt;pagequality level="3" user="X" /&gt;&lt;/noinclude&gt;{{hwe|ated|hyphenated}} word; it's ''italic'' and '''bold'''.
{| class="wikitable"
|-
| a table || cell
|}
After the table {{SIC|teh|the}} end&amp;mdash;done.</text></revision></page>
  <page><title>Page:A Work.djvu/3</title><ns>104</ns><id>5</id>
    <revision><id>15</id><text xml:space="preserve">&lt;noinclude&gt;&lt;pagequality level="1" user="X" /&gt;&lt;/noinclude&gt;raw ocr</text></revision></page>
  <page><title>Index:A Work.djvu</title><ns>106</ns><id>6</id>
    <revision><id>16</id><text xml:space="preserve">{{:MediaWiki:Proofreadpage_index_template
|Type=book
|Title=''[[A Work]]''
|Author=[[Author:Some One|Some One]]
|Year=1820
|Pages=&lt;pagelist /&gt;
|Remarks=
}}</text></revision></page>
</mediawiki>
"""


def selftest():
    import io
    from beale.m6_keysearch import tokenize
    ok, fails = 0, []

    def check(name, cond, detail=""):
        nonlocal ok
        if cond:
            ok += 1
        else:
            fails.append(f"{name}: {detail}")

    pages = list(iter_pages(io.BytesIO(SAMPLE_XML.encode())))
    check("parser page count", len(pages) == 6, len(pages))
    check("parser ns", [p[0] for p in pages] == [0, 0, 104, 104, 104, 106])
    check("parser redirect", [p[3] for p in pages] == [False, True, False, False, False, False])
    check("parser entity decoding", pages[0][4].count("<pages") == 1 and "&lt;" not in pages[0][4])
    hf = header_fields(pages[0][4])
    check("header year", parse_year(hf.get("year")) == 1820, hf)
    check("header notes keeps nested pipes", hf.get("notes", "").endswith("link [[x|y]]."), hf.get("notes"))
    check("header next", resolve_link("A Work", hf.get("next")) == "A Work/Chapter 1", resolve_link("A Work", hf.get("next")))
    check("relative next", resolve_link("A Work/Chapter 1", "[[../Chapter 2/]]") == "A Work/Chapter 2")
    t0, i0 = clean_wikitext(pages[0][4])
    check("ns0 transclusion only", t0.strip() == "" and len(i0.pages_tags) == 1 and i0.pages_tags[0].get("index") == "A Work.djvu",
          (t0, i0.pages_tags))
    check("category year", any(_CATYEAR.match(c) for c in i0.cats), i0.cats)
    check("quality", _QUAL.search(pages[2][4]).group(1) == "4")
    t1, _ = clean_wikitext(pages[2][4])
    check("page 1 lines", t1.split("\n") == ["CHAPTER I.", "", "THE first line of the page", "runs on to a second line and",
                                             "ends with a bro-", "ken word and a hyphen-"], t1.split("\n"))
    t2, i2 = clean_wikitext(pages[3][4])
    check("page 2 text", t2.split("\n") == ["ated word; it's italic and bold.", "", "After the table teh end—done."], t2.split("\n"))
    check("table counted", i2.tables == 1)
    bt = book_text([t1, t2])
    check("page join", tokenize(bt) == "CHAPTER I THE first line of the page runs on to a second line and ends with a broken word "
          "and a hyphenated word it's italic and bold After the table teh end done".split(), tokenize(bt))
    ch = page_chunks([t1, t2])
    check("chunk token counts add up", sum(len(tokenize(c)) for c in ch) == len(tokenize(bt)))
    check("chunk 2 starts after the joined word", tokenize(ch[1])[0] == "word", tokenize(ch[1])[:2])
    f = index_fields(pages[5][4])
    check("index fields", parse_year(f.get("year")) == 1820 and plain(f.get("title")) == "A Work", f)
    for wt, want in [("{{block center|{{fine|a b}}|width=20em}}", "a b"), ("{{hi|2em|some text here}}", "some text here"),
                     ("{{lang|fr|bon mot}}", "bon mot"), ("x{{nop}}y", "x\ny"), ("{{unknown thing|2|kept words}} too", "kept words too"),
                     ("[[File:A.png|thumb|A [[b|caption]] here]]text", "text"), ("a{{'}}s", "a's"), ("==Heading==", "Heading"),
                     (":indented", "indented"), ("[http://x.org label] z", "label z"), ("{{TOC row 1-1-1|I|The start|3}}", "I The start 3"),
                     ("a <!-- c -->b", "a b"), ("{{sc|Mr. {{larger|B}}eale}}", "Mr. Beale"), ("{{right|{{sc|Signed}}|2em}}", "Signed")]:
        got = clean_wikitext(wt)[0]
        check(f"cleaner {wt[:30]!r}", got == want, repr(got))
    # ---- The Beale Papers: the project's own copies (S08 raw Page: wikitext; S09 rendered page)
    s09 = json.loads((ROOT / "data/sources/beale_papers_text.wikisource.json").read_text())
    rendered = re.split(r"\[\[PAGE \d+\]\]", s09["text_raw"])[1:]
    bp, same, diffs, tot_r, tot_c = [], 0, [], 0, 0
    for n in range(1, 24):
        wt = (ROOT / f"data/raw/wikisource_text/page{n:02d}.txt").read_text()
        bp.append(clean_wikitext(wt)[0])
    import difflib
    for n, (mine, theirs) in enumerate(zip(bp, rendered), 1):
        a, b = tokenize(mine), tokenize(theirs)
        tot_c += len(a)
        tot_r += len(b)
        if a == b:
            same += 1
        else:
            sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
            diffs.append((n, [(tag, a[i1:i2][:6], b[j1:j2][:6]) for tag, i1, i2, j1, j2 in sm.get_opcodes() if tag != "equal"][:6]))
    a, b = tokenize(book_text(bp)), tokenize(s09["text_raw"])
    b = [w for w in b if w != "PAGE"]
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    ops = [(tag, a[i1:i2][:8], b[j1:j2][:8]) for tag, i1, i2, j1, j2 in sm.get_opcodes() if tag != "equal"]
    res = {"beale_papers": {"pages": 23, "pages_identical_tokens": same, "words_cleaner": len(a), "words_rendered": len(b),
                            "whole_text_differences": len(ops), "differences": [list(o) for o in ops[:40]],
                            "per_page_differences": diffs[:23]}}
    hf = header_fields(s09["wikitext"])
    tx, inf = clean_wikitext(s09["wikitext"])
    check("Beale Papers ns0 header year", parse_year(hf.get("year")) == 1885, hf.get("year"))
    check("Beale Papers ns0 is transclusion only", len(tokenize(tx)) == 0 and len(inf.pages_tags) == 3, (tx[:80], inf.pages_tags))
    res["passed"], res["failed"] = ok, fails
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "selftest.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    print(json.dumps(res, indent=1, ensure_ascii=False)[:6000])
    return 0 if not fails else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd")
    ap.add_argument("--part", default=None)
    ap.add_argument("--n", type=int, default=None)
    ap.add_argument("--dump", default=str(DUMP))
    args = ap.parse_args(argv)
    if args.cmd == "selftest":
        return selftest()
    if args.cmd == "extract":
        return extract(args.dump)
    if args.cmd == "build":
        return cmd_build(args)
    fn = globals().get("cmd_" + args.cmd.replace("-", "_"))
    if fn is None:
        ap.error(f"unknown command {args.cmd}")
    return fn(args)


if __name__ == "__main__":
    sys.exit(main())
