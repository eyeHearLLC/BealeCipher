"""Reading-rule streams for structured texts (M8.7): number n -> the first letter of the n-th verse,
line or entry, instead of the n-th word.

Two counting rules are scanned:
  continuous  number n -> unit s + n - 1 for every start s (the sliding scan of m6_keysearch, on the
              stream of unit initials instead of word initials): a key that starts anywhere;
  restart     number n -> unit n of one section (book, chapter, poem, title of a code...): only the
              first unit of each section is a hypothesis, so the family is small and its threshold
              low (the counting restarts at each section; sections shorter than the cipher's largest
              number cannot hold the key and are skipped).
The same restart rule is offered for word counts (word n of a section), which is a subset of the
sliding word scan's starts with a much smaller family.

Unit sources:
  units_from_doc(CleanDoc, kind)   TEI after beale.period_tei.clean: kind "l" (verse lines), "p"
                                   (paragraphs), "item" (list entries), "head", "verse" (verse
                                   milestones / TCP <label type="milestone">), "unit" (every leaf
                                   unit element in order)
  units_from_kjv_pg(text)          Project Gutenberg KJV (pg10: "c:v text" paragraphs; 31,102 verses)
  units_from_djvu_xml(xml)         Internet Archive OCR (_djvu.xml): one unit per printed line,
                                   section = page; optional removal of running heads / page numbers
  units_from_lines(text)           plain text, one unit per non-blank line (e.g. _djvu.txt)
"""
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale.gutenberg_scan import _stats  # noqa: E402
from beale.m6_keysearch import P4, slide_scores, tokenize, word_initials  # noqa: E402

SECTION_DIVS = {"div", "div0", "div1", "div2", "div3", "div4", "div5", "div6", "div7"}
LEAF_UNITS = {"p", "l", "head", "item", "ab", "label", "speaker", "stage", "trailer", "closer", "opener",
              "signed", "byline", "dateline", "salute", "bibl", "titlepart", "entry", "entryfree", "cell",
              "argument", "epigraph"}


@dataclass
class Unit:
    text: str
    initial: int          # 0..25 (an unknown / non-Latin initial folds to 23 = 'x', as in word_initials)
    first_word: str
    section: tuple        # outer -> inner section keys, e.g. (("div", "book", "1", 120), ("div", "chapter", "3", 900))
    start: int = 0        # offset in the source text (TEI main text / page index for OCR)


def _first(text):
    toks = tokenize(text)
    if not toks:
        return None
    return toks[0], int(word_initials(toks[0])[0])


def _mk(text, section, start):
    f = _first(text)
    if f is None:
        return None
    return Unit(text=text, initial=f[1], first_word=f[0], section=section, start=start)


# ------------------------------------------------------------------------------- TEI documents
def _section_paths(doc, offsets):
    """For each offset (ascending), the tuple of enclosing div spans (outer -> inner)."""
    secs = sorted(((a, b, tag, at) for tag, a, b, _, at in doc.spans if tag in SECTION_DIVS),
                  key=lambda t: (t[0], -t[1]))
    out, stack, j = [], [], 0
    for off in offsets:
        while j < len(secs) and secs[j][0] <= off:
            a, b, tag, at = secs[j]
            while stack and stack[-1][1] <= a:
                stack.pop()
            stack.append((a, b, tag, at))
            j += 1
        while stack and stack[-1][1] <= off:
            stack.pop()
        out.append(tuple((tag, at.get("type"), at.get("n"), a) for a, b, tag, at in stack if a <= off < b))
    return out


def _in_parts(doc, parts):
    segs = doc.segments(parts)
    return lambda off: any(a <= off < b for a, b in segs)


def units_from_doc(doc, kind="l", parts=("body",)):
    """Units of a CleanDoc (beale.period_tei) in document order. Units without any word (a line of
    numerals or rules) are not counted (they could not carry a letter)."""
    inside = _in_parts(doc, parts)
    main = doc.main
    if kind == "verse":
        vm = sorted(o for k, o, _ in doc.markers if k in ("verse", "milestone:verse"))
        if not vm:
            return []
        paths = _section_paths(doc, vm)
        sec_end = {(tag, a): b for tag, a, b, _, _ in doc.spans if tag in SECTION_DIVS}
        out = []
        for k, (o, path) in enumerate(zip(vm, paths)):
            if not inside(o):
                continue
            end = vm[k + 1] if k + 1 < len(vm) else len(main)
            if path:  # a verse ends with its innermost section (chapter)
                inner = path[-1]
                end = min(end, sec_end.get((inner[0], inner[3]), end))
            u = _mk(main[o:end], path, o)
            if u:
                out.append(u)
        return out
    if kind == "unit":
        tags = LEAF_UNITS
    elif kind == "p":
        tags = {"p", "ab"}
    else:
        tags = {kind}
    sp = sorted((a, b, tag) for tag, a, b, _, _ in doc.spans if tag in tags)
    if kind == "unit":  # leaves only: drop a unit that contains another unit
        leaf = []
        for i, (a, b, tag) in enumerate(sp):
            if i + 1 < len(sp) and sp[i + 1][0] < b and sp[i + 1][0] >= a:
                continue
            leaf.append((a, b, tag))
        sp = leaf
    paths = _section_paths(doc, [a for a, _, _ in sp])
    out = []
    for (a, b, _), path in zip(sp, paths):
        if inside(a):
            u = _mk(main[a:b], path, a)
            if u:
                out.append(u)
    return out


# ------------------------------------------------------------------------------- KJV (Gutenberg)
_VERSE = re.compile(r"(?:^|(?<=\s))(\d{1,3}):(\d{1,3})\s")


def units_from_kjv_pg(text, strip=True):
    """Project Gutenberg KJV (#10) -> verse units with section (("book", k, title), ("chapter", c)).
    A verse runs to the next "c:v" marker or the end of its paragraph (the book titles between books
    are not part of any verse)."""
    if strip:
        from beale.ngram import strip_gutenberg
        text = strip_gutenberg(text)
    it = list(_VERSE.finditer(text))
    out, book, title, prev_end = [], 0, "", 0
    for k, m in enumerate(it):
        c, v = int(m.group(1)), int(m.group(2))
        if c == 1 and v == 1:
            book += 1
            gap = text[prev_end:m.start()].strip().splitlines()
            title = gap[-1].strip() if gap else ""
        end = it[k + 1].start() if k + 1 < len(it) else len(text)
        seg = text[m.end():end]
        para = seg.find("\n\n")
        if para >= 0:
            seg = seg[:para]
        prev_end = m.end() + len(seg)
        u = _mk(seg, (("div", "book", str(book), book), ("div", "chapter", f"{book}:{c}", book * 1000 + c)), m.start())
        if u:
            u.title = title
            out.append(u)
    return out


_VPL = re.compile(r"^\s*([1-4]?[A-Z]{2,3}[A-Z0-9]?)\s+(\d+):(\d+)\s+(.*\S)\s*$")


def units_from_vpl(text):
    """Verse-per-line Bible text ("GEN 1:1 In the beginning ..."; eBible.org VPL) -> verse units,
    sections (book, chapter). The line format is assumed from eBible's documentation and must be
    checked on the downloaded file (phase 2)."""
    out, books = [], {}
    for ln in text.splitlines():
        m = _VPL.match(ln)
        if not m:
            continue
        b, c = m.group(1), int(m.group(2))
        k = books.setdefault(b, len(books) + 1)
        t = m.group(4).replace("[", "").replace("]", "").replace("\u00b6", " ")  # [italic supplied words] are printed
        u = _mk(t, (("div", "book", b, k), ("div", "chapter", f"{b}:{c}", k * 1000 + c)), len(out))
        if u:
            out.append(u)
    return out


# ------------------------------------------------------------------------------- OCR
_LINE = re.compile(r"<LINE\b[^>]*>(.*?)</LINE>", re.S | re.I)
_WORD = re.compile(r"<WORD\b[^>]*>(.*?)</WORD>", re.S | re.I)
_OBJ = re.compile(r"<OBJECT\b[^>]*>(.*?)</OBJECT>", re.S | re.I)
_FURNITURE = re.compile(r"^[\W\dIVXLCDMivxlcdm]*$")


def djvu_xml_pages(xml):
    """Internet Archive _djvu.xml -> [[line text, ...] per page]."""
    import html
    pages = []
    for po in _OBJ.finditer(xml):
        lines = []
        for lm in _LINE.finditer(po.group(1)):
            ws = [html.unescape(w).strip() for w in _WORD.findall(lm.group(1))]
            lines.append(" ".join(w for w in ws if w))
        pages.append(lines)
    return pages


def drop_furniture(lines):
    """Remove a page's running head / page number (first line: only numerals and punctuation, or
    <= 6 words with a numeral, or all capitals with <= 6 words) and a trailing page number line.
    -> (kept lines, n removed)."""
    out, n = list(lines), 0
    while out and not out[0].strip():
        out.pop(0)
    if out:
        f = out[0].strip()
        words = f.split()
        if (_FURNITURE.match(f) or (len(words) <= 6 and re.search(r"\d", f))
                or (len(words) <= 6 and f.upper() == f and re.search(r"[A-Z]", f))):
            out.pop(0)
            n += 1
    while out and not out[-1].strip():
        out.pop()
    if out and _FURNITURE.match(out[-1].strip()):
        out.pop()
        n += 1
    return out, n


def units_from_djvu_xml(xml, furniture=True):
    out = []
    for p, lines in enumerate(djvu_xml_pages(xml)):
        if furniture:
            lines, _ = drop_furniture(lines)
        for ln in lines:
            u = _mk(ln, (("page", None, str(p + 1), p),), p)
            if u:
                out.append(u)
    return out


def units_from_lines(text):
    out = []
    page = 0
    for ln in text.splitlines():
        if "\f" in ln:
            page += ln.count("\f")
            ln = ln.replace("\f", "")
        u = _mk(ln, (("page", None, str(page + 1), page),), page)
        if u:
            out.append(u)
    return out


_HYPH_END = re.compile(r"([^\W\d_])[-¬]\s*\n\s*([a-z])")


def ocr_running_text(pages_or_text, eol="join", furniture=True):
    """OCR pages (list of line lists, from djvu_xml_pages) or plain _djvu.txt -> running text for a
    word scan: line-end hyphens before a lower-case letter are joined (eol="join") or kept ("hyphen");
    page furniture removed when pages are known; lines of numerals only are dropped."""
    if isinstance(pages_or_text, str):
        lines = [ln for ln in pages_or_text.splitlines() if not _FURNITURE.match(ln.strip()) or not ln.strip()]
        txt = "\n".join(lines)
    else:
        chunks = []
        for lines in pages_or_text:
            if furniture:
                lines, _ = drop_furniture(lines)
            chunks.append("\n".join(lines))
        txt = "\n".join(chunks)
    rep = {"join": r"\1\2", "hyphen": r"\1-\2", "split": r"\1 \2"}.get(eol, r"\1\2")
    return _HYPH_END.sub(rep, txt)


# ------------------------------------------------------------------------------- streams and scans
def initials(units):
    return np.fromiter((u.initial for u in units), np.int64, len(units))


def section_starts(units, level=0, min_len=1):
    """-> [(section key, index of its first unit, number of units)] for sections at `level` of the
    section path (0 = outermost), in order; sections with fewer than min_len units are skipped."""
    out, cur, first, n = [], None, 0, 0
    for i, u in enumerate(units):
        key = u.section[level] if len(u.section) > level else None
        if key != cur:
            if cur is not None and n >= min_len:
                out.append((cur, first, n))
            cur, first, n = key, i, 0
        n += 1
    if cur is not None and n >= min_len:
        out.append((cur, first, n))
    return out


def word_section_starts(doc, text_parts=("body",), level=0, split_hyphens=False):
    """Restart-per-section rule for word counts: -> [(section key, index of its first word in the
    tokenized doc.text(text_parts), number of words)] for the div sections at nesting `level`.
    Uses the scans' tokenizer; the text is tokenized once, slice by slice between section edges."""
    segs = doc.segments(text_parts)
    secs = sorted(((a, b, tag, at) for tag, a, b, _, at in doc.spans if tag in SECTION_DIVS), key=lambda t: (t[0], -t[1]))
    if not secs:
        return []
    lvl = [sum(1 for a2, b2, _, _ in secs if a2 <= a and b <= b2 and (a2, b2) != (a, b)) for a, b, _, _ in secs]
    # main offset -> offset in the joined text (doc.text joins the segments with one space)
    starts, base = [], 0
    for a, b in segs:
        starts.append((a, b, base))
        base += (b - a) + 1
    joined = doc.text(text_parts)

    def jpos(o):
        for a, b, j in starts:
            if a <= o <= b:
                return j + (o - a)
        return None
    heads = sorted((a, b) for tag, a, b, _, _ in doc.spans if tag == "head")
    sel = []
    for k, (a, b, _, _) in enumerate(secs):
        if lvl[k] != level:
            continue
        sel.append((k, jpos(a), jpos(b), ""))
        # a second start after the section's opening heading (a count that begins with the text proper)
        h = [(ha, hb) for ha, hb in heads if a <= ha < b and not doc.main[a:ha].strip()]
        if h:
            sel.append((k, jpos(h[0][1]), jpos(b), "after_head"))
    sel = [t for t in sel if t[1] is not None and t[2] is not None]
    cuts = sorted({x for _, a, b, _ in sel for x in (a, b)})
    count, prev, n = {}, 0, 0
    for x in cuts:
        n += len(tokenize(joined[prev:x], split_hyphens))
        count[x] = n
        prev = x
    return [((secs[k][2], secs[k][3].get("type"), secs[k][3].get("n"), secs[k][0]) + ((v,) if v else ()), count[a], count[b] - count[a])
            for k, a, b, v in sel]


def z_at(sc, starts):
    """z of the given starts (0-based) relative to all starts of the same slide (mean / sd)."""
    m, s = float(sc.mean()), float(sc.std()) + 1e-12
    return [(float(sc[i]) - m) / s if 0 <= i < len(sc) else None for i in starts]


def restart_scan(U, c, sections):
    """Restart-per-section rule: the decode of cipher c with numbering restarting at each section's
    first unit; only sections with at least max(c) units qualify. -> dict with the best section,
    its z (vs all starts of the stream), the number of qualifying sections, and all section z."""
    c = np.asarray(c, np.int64)
    maxc = int(c.max())
    elig = [(k, s, n) for k, s, n in sections if n >= maxc]
    if len(U) < maxc or not elig:
        return {"n_sections": 0}
    sc = slide_scores(np.ascontiguousarray(U, np.int64), c, P4)
    zs = z_at(sc, [s for _, s, _ in elig])
    best = int(np.argmax(zs))
    return {"n_sections": len(elig), "best_z": round(zs[best], 4), "best_section": str(elig[best][0]),
            "best_start": int(elig[best][1]) + 1, "z": [round(z, 3) for z in zs], "sections": [str(k) for k, _, _ in elig]}


def scan_stream(U, targets, alpha=False):
    """Continuous rule: sliding scan of a unit-initial stream (same statistic as the word scan)."""
    from beale.letter_scan import score_letters
    return score_letters(np.ascontiguousarray(U, np.int64), targets=targets, alpha=alpha)


def unit_triage(dec, span_initials):
    """Triage tags for a unit-stream hit. decode_ioc as in gutenberg_scan.triage; index_like = share
    of consecutive unit initials in the key span that do not go down alphabetically (a sorted list,
    index or dictionary ~0.9+; running verse ~0.55). cap_density does not apply: every verse / line
    / entry starts with a capital."""
    dec = np.asarray(dec)
    n = np.bincount(dec, minlength=26).astype(float)
    t = {"decode_ioc": round(float((n * (n - 1)).sum() / max(1.0, len(dec) * (len(dec) - 1))), 4)}
    si = np.asarray(span_initials)
    if len(si) > 20:
        t["index_like"] = round(float((np.diff(si) >= 0).mean()), 3)
    if t["decode_ioc"] > 0.12 or t.get("index_like", 0) > 0.8:
        t["likely_artifact"] = True
    return t


def decode_at(U, c, start1):
    c = np.asarray(c, np.int64)
    return U[start1 - 1 + c - 1]


def letters(a):
    return "".join(chr(97 + int(x)) for x in a)


def stream_stats(U):
    """Letter distribution of a unit-initial stream (for the report: verse initials are skewed)."""
    n = np.bincount(np.asarray(U, np.int64), minlength=26)
    top = np.argsort(n)[::-1][:5]
    return {"n": int(len(U)), "top_initials": {chr(97 + int(k)): round(float(n[k] / max(1, len(U))), 3) for k in top},
            "ioc": round(float((n * (n - 1)).sum() / max(1, len(U) * (len(U) - 1))), 4)}


__all__ = ["Unit", "units_from_doc", "units_from_kjv_pg", "units_from_vpl", "units_from_djvu_xml", "units_from_lines", "djvu_xml_pages",
           "ocr_running_text", "initials", "section_starts", "word_section_starts", "restart_scan", "scan_stream",
           "unit_triage", "z_at", "decode_at", "letters", "stream_stats", "_stats"]
