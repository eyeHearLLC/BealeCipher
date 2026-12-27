"""M8.65 part B: the Psalter text of the Justus pages (data/raw/psalter/Psalms1-3.htm; downloads, so run with python -I).
-> verses [(psalm, verse number, text)], and the sidebar count (words whose 1789-era wording differs)."""
import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/raw/psalter"
FILES = ("Psalms1.htm", "Psalms2.htm", "Psalms3.htm")
_SIDE = re.compile(r'<td width="200"[^>]*>.*?</td>', re.S | re.I)
_HEAD = re.compile(r"^Psalm\s+(\d+)\.")
_SKIP = re.compile(r"^(?:The (?:\w+ ){0,2}Day\.|(?:Morning|Evening) Prayer\.|BOOK [IVX]+\.|The Psalter or Psalms of David|[A-Z][a-z]+\.?(?: [A-Z][a-z]+)?\.?)$")


_FURN = re.compile(r"The (?:First|Second|Third|Fourth|Fifth|Sixth|Seventh|Eighth|Ninth|Tenth|Eleventh|Twelfth|Thirteenth|Fourteenth|"
                   r"Fifteenth|Sixteenth|Seventeenth|Eighteenth|Nineteenth|Twentieth|Twenty-\w+|Thirtieth) Day\.|(?:Morning|Evening) Prayer\.|"
                   r"BOOK [IVX]+\.|The Psalter or Psalms of David|The End of the Psalter\.")
_PH = re.compile(r"Psalm (\d{1,3})\. [^.?!]{1,60}[.?!]")


_SEC = re.compile(r"\b[IVX]{1,5} ?\. [A-Z][a-z]+[^.?!]{0,50}[.?!]")


def _clean(t):
    t = re.sub(r"\bL ORD\b", "LORD", t)
    t = re.sub(r"\bG OD\b", "GOD", t)
    return re.sub(r"\s+", " ", t).strip()


def parse():
    """-> (verses [[psalm, n, text]], sidebar count, stats). A sidebar is a footnote cell that gives an earlier wording."""
    sidebars, verses, seen, st = 0, [], set(), {"psalms": 0, "short": []}
    for f in FILES:
        t = (RAW / f).read_text(encoding="cp1252", errors="replace")
        sidebars += len(_SIDE.findall(t))
        t = _SIDE.sub(" ", t)
        t = re.sub(r"<sup>.*?</sup>", "", t, flags=re.S | re.I)
        t = re.sub(r"<[^>]+>", " ", t)
        t = html.unescape(t).replace("\xa0", " ")
        t = re.sub(r"\s+", " ", t)
        t = re.split(r"Return to the U\. S\. Book", t)[0]
        t = re.sub(r"Psalms \d+-\d+ ;[^P]*$", "", t)
        t = _FURN.sub(" ", t)
        for seg in re.split(r"(?=Psalm \d{1,3}\. )", t):
            m = _PH.match(seg)
            if not m or int(m.group(1)) in seen:
                continue
            ps = int(m.group(1))
            seen.add(ps)
            body = seg[m.end():]
            if ps == 119:
                body = _SEC.sub(" \u00a7 ", body)
            body = _clean(body)
            k, pos, cuts = 2, 0, []
            while True:
                pat = r"(?:(?<=\s)%d (?=[A-Z\"'(\[])%s)" % (k, r"|\u00a7 " if ps == 119 and k % 8 == 1 else "")
                mm = re.compile(pat).search(body, pos)
                if not mm:
                    break
                cuts.append((k, mm.start(), mm.end()))
                pos, k = mm.end(), k + 1
            bounds = [(1, 0, 0)] + cuts
            for j, (n, a, b) in enumerate(bounds):
                e = bounds[j + 1][1] if j + 1 < len(bounds) else len(body)
                v = body[b:e].replace("\u00a7", "").strip()
                verses.append([ps, n, re.sub(r"^([IOA]) ([A-Z]) (?=[a-z])", r"\1\2 ", re.sub(r"^([B-HJ-NP-Z]) ([A-Z]+)\b", r"\1\2", _clean(v)))])   # drop capital: "B LESSED"
            st["psalms"] += 1
    return verses, sidebars, st
