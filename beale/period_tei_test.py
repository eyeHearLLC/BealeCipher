"""Hand-written TEI samples mimicking TCP markup, and the word-boundary tests of beale.period_tei and
beale.period_units. Run: NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.period_corpora selftest

The P5 samples copy the conventions seen in real TCP P5 files (Evans N00001, the Bay Psalm Book,
read on GitHub 2026-12-04): pretty-printed indentation, <g ref="char:EOLhyphen"/>,
<g ref="char:EOLunhyphen"/>, <g ref="char:cmbAbbrStroke">&#x304;</g>, <g ref="char:punc">&#x25aa;</g>,
<gap reason="illegible" extent="1 letter"><desc>&#x2022;</desc></gap> (also "1 word" with
<desc>&#x3008;&#x25ca;&#x3009;</desc> and "1 span" with <desc>&#x3008;&#x2026;&#x3009;</desc>), <pb facs=.../> on its own
line, and <label type="milestone"><seg type="milestoneunit">verse </seg>2</label> for marginal verse numbers.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale.m6_keysearch import tokenize  # noqa: E402
from beale.period_tei import UNK, clean  # noqa: E402
from beale import period_units as PU  # noqa: E402

U = UNK

# --------------------------------------------------------------------------------- sample 1: TCP P5
P5_SERMON = """<?xml version="1.0" encoding="UTF-8"?>
<TEI xmlns="http://www.tei-c.org/ns/1.0">
   <teiHeader>
      <fileDesc>
         <titleStmt><title>A sermon preached in Christ-Church, Philadelphia</title></titleStmt>
         <sourceDesc>
            <biblFull>
               <titleStmt><title>A sermon</title><author>Smith, William, 1727-1803.</author></titleStmt>
               <publicationStmt><pubPlace>Philadelphia :</pubPlace><date>1783.</date></publicationStmt>
            </biblFull>
         </sourceDesc>
      </fileDesc>
      <encodingDesc><p>header words must never be counted</p></encodingDesc>
   </teiHeader>
   <text xml:lang="eng">
      <front>
         <div type="title_page">
            <pb facs="tcp:1:1"/>
            <p>A SERMON PREACHED IN CHRIST-CHURCH</p>
         </div>
      </front>
      <body>
         <div type="sermon">
            <pb facs="tcp:1:2" n="5"/>
            <head>ACTS xvii. 26.</head>
            <p>WHereas it hath pleaſed Almighty God to de<g ref="char:EOLhyphen"/>clare his will, the peo<g ref="char:EOLhyphen"/>
<pb facs="tcp:1:3" n="6"/>
ple<note place="margin">Gen. 3. 15.</note> of this Com<g ref="char:EOLunhyphen"/>monwealth are bound by a ſelf-evident truth; yet the k<gap reason="illegible" resp="#PDCC" extent="1 letter">
                  <desc>•</desc>
               </gap>ng hath <gap reason="illegible: missing" extent="2 words">
                  <desc>〈◊〉</desc>
               </gap> &amp; <hi>Lords</hi> co<g ref="char:cmbAbbrStroke">̄</g>mon<g ref="char:punc">▪</g> and y<hi rend="sup">e</hi> people.</p>
            <p>The ſecond <choice><sic>tbe</sic><corr>the</corr></choice> paragraph<note n="*" place="foot">
                  <p>A foot-note of five words.</p>
               </note>, with <fw type="catch">catch-</fw> a running <gap reason="illegible" resp="#PDCC" extent="1 span">
                  <desc>〈…〉</desc>
               </gap> rest, extraordin<g ref="char:EOLunhyphen"/>
               <gap reason="illegible" resp="#PDCC" extent="1 letter">
                  <desc>•</desc>
               </gap>ry m<gap reason="illegible" extent="1 letter">
                  <desc>•</desc>
               </gap>
               <gap reason="illegible" extent="1 letter">
                  <desc>•</desc>
               </gap>t.</p>
            <lg>
               <l>
                  <label type="milestone">
                     <seg type="milestoneunit">verse </seg>2</label>
But in the law of Iehovah,</l>
               <l>is his longing delight:</l>
            </lg>
            <figure>
               <figDesc>woodcut of a ship</figDesc>
               <head>The SHIP</head>
            </figure>
         </div>
      </body>
      <back>
         <div type="errata">
            <p>ERRATA. Page 5, line 3.</p>
         </div>
      </back>
   </text>
</TEI>
"""

P5_SERMON_BODY = ("ACTS xvii WHereas it hath pleased Almighty God to declare his will the people of this "
                  "Commonwealth are bound by a self-evident truth yet the k" + U + "ng hath " + U + " " + U +
                  " Lords comon and ye people The second tbe paragraph with a running " + U + " rest extraordin" + U +
                  "ry m" + U + U + "t But in the law of Iehovah is his longing delight The SHIP").split()

# --------------------------------------------------------------------------------- sample 2: lb / P4 / misc
LB_SAMPLE = """<TEI><text><body><div type="chapter" n="1">
<p>exhort-<lb break="no"/>ing one an<lb break="no"/>other<lb/>and all<lb/>men; Mar∣riage and Com∣
<pb n="7"/>
monwealth, the <choice><abbr>Mr</abbr><expan>Mister</expan></choice> <orig>ſhall</orig> æther ﬁnd
<unknownTag>alpha</unknownTag>beta &lt;gamma&gt; don’t o'clock Gentle<pb n="8" break="no"/>men.</p>
<p>fellow-<lb break="no"/>citizens self-<lb break="no"/>evident, a self-evident truth. <milestone unit="verse" n="3"/>Then the
k●ng 〈◊〉 said 〈…〉 nought.</p>
</div></body></text></TEI>"""

LB_TOKENS_JOIN = ("exhorting one another and all men Marriage and Commonwealth the Mr shall aether find alpha beta "
                  "gamma don't o'clock Gentlemen fellowcitizens selfevident a self-evident truth Then the k" + U + "ng " + U + " said " + U +
                  " nought").split()

KJV_TEI = """<TEI><text><body>
<div type="book" n="1"><head>GENESIS</head>
 <div type="chapter" n="1">
  <p><label type="milestone"><seg type="milestoneunit">verse </seg>1</label>In the beginning God created the heaven.
  <label type="milestone"><seg type="milestoneunit">verse </seg>2</label>And the earth was without form.
  <label type="milestone"><seg type="milestoneunit">verse </seg>3</label>12 And God said.</p>
 </div>
 <div type="chapter" n="2">
  <p><milestone unit="verse" n="1"/>Thus the heavens were finished.<milestone unit="verse" n="2"/>
  Seventh day.</p>
 </div>
</div>
<div type="book" n="2"><head>EXODUS</head>
 <div type="chapter" n="1"><p><milestone unit="verse" n="1"/>Now these are the names.</p></div>
</div>
</body></text></TEI>"""

POEM_TEI = """<TEI><text><front><p>PREFACE in prose.</p></front><body>
<div type="book" n="1"><head>BOOK I.</head>
<lg><l>Of Mans First Disobedience, and the Fruit</l>
<l>Of that Forbidden Tree, whose mortal taſt</l>
<l>  <hi>Brought</hi> Death into the World, and all our woe,</l>
<l>1234</l></lg></div>
<div type="book" n="2"><head>BOOK II.</head><lg><l>High on a Throne of Royal State</l></lg></div>
</body></text></TEI>"""

DJVU_XML = """<DjVuXML><BODY>
<OBJECT data="file://localhost/x_0001.djvu" height="3000" type="image/x.djvu" usemap="x_0001.djvu" width="2000">
<HIDDENTEXT><PAGECOLUMN><REGION><PARAGRAPH>
<LINE><WORD coords="1,2,3,4">12</WORD><WORD coords="1,2,3,4">THE</WORD><WORD coords="1">MONITOR.</WORD></LINE>
<LINE><WORD coords="1">Masonry</WORD><WORD coords="1">is</WORD><WORD coords="1">an</WORD><WORD coords="1">art-</WORD></LINE>
<LINE><WORD coords="1">ful</WORD><WORD coords="1">science</WORD></LINE>
</PARAGRAPH></REGION></PAGECOLUMN></HIDDENTEXT></OBJECT>
<OBJECT data="file://localhost/x_0002.djvu"><HIDDENTEXT>
<LINE><WORD>Second</WORD><WORD>page</WORD><WORD>line.</WORD></LINE>
<LINE><WORD>13</WORD></LINE>
</HIDDENTEXT></OBJECT></BODY></DjVuXML>"""


def _check(name, got, want, out):
    ok = got == want
    d = {"name": name, "ok": ok}
    if not ok:
        n = next((i for i, (a, b) in enumerate(zip(got, want)) if a != b), min(len(got), len(want)))
        d["first_diff_at"] = n
        d["got"] = got[max(0, n - 3): n + 5] if isinstance(got, list) else got
        d["want"] = want[max(0, n - 3): n + 5] if isinstance(want, list) else want
    out.append(d)
    return ok


def run():
    out = []
    # ---- sample 1
    d = clean(P5_SERMON)
    _check("P5 body tokens (eol=join, hyphenated=1 word)", tokenize(d.text(parts=("body",))), P5_SERMON_BODY, out)
    hs = []
    for t in P5_SERMON_BODY:
        hs += t.split("-")
    _check("P5 body tokens, hyphenated = 2 words", tokenize(d.text(parts=("body",)), split_hyphens=True), hs, out)
    _check("P5 front kept separately", tokenize(d.text(parts=("front",))), "A SERMON PREACHED IN CHRIST-CHURCH".split(), out)
    _check("P5 back kept separately", tokenize(d.text(parts=("back",))), "ERRATA Page line".split(), out)
    _check("P5 whole text = front + body + back", tokenize(d.text()),
           "A SERMON PREACHED IN CHRIST-CHURCH".split() + P5_SERMON_BODY + "ERRATA Page line".split(), out)
    _check("P5 notes kept apart", [n["text"].split() for n in d.notes],
           [["Gen.", "3.", "15."], ["A", "foot-note", "of", "five", "words."]], out)
    inl = tokenize(d.text(parts=("body",), notes="inline"))
    _check("P5 notes inline at their anchors", inl[inl.index("people") + 1: inl.index("people") + 2] + inl[inl.index("paragraph") + 1: inl.index("paragraph") + 6],
           ["Gen", "A", "foot-note", "of", "five", "words"], out)
    _check("P5 header metadata", (d.meta.get("title", "")[:8], d.meta.get("source_date"), d.meta.get("pub_place")),
           ("A sermon", "1783.", "Philadelphia :"), out)
    _check("P5 markers: pages, verse label, unknown gap", sorted({k for k, _, _ in d.markers}),
           ["gap_unknown", "page", "verse"], out)
    _check("P5 verse label number", [n for k, _, n in d.markers if k == "verse"], ["2"], out)
    dh = clean(P5_SERMON, eol="hyphen")
    t_h = tokenize(dh.text(parts=("body",)), split_hyphens=True)
    _check("P5 eol=hyphen: printed line-end hyphens count as pieces", t_h[t_h.index("to") + 1: t_h.index("to") + 3] + t_h[t_h.index("the") + 1: t_h.index("the") + 3],
           ["de", "clare", "peo", "ple"], out)
    _check("P5 eol=hyphen: unhyphenated line break still joins", "Commonwealth" in t_h, True, out)
    ds = clean(P5_SERMON, eol="split")
    t_s = tokenize(ds.text(parts=("body",)))
    _check("P5 eol=split (third convention): every encoded line-end break separates the pieces",
           [t for t in t_s if t in ("de", "clare", "peo", "ple", "Com", "monwealth", "extraordin")] + [len(t_s) - len(P5_SERMON_BODY)],
           ["de", "clare", "peo", "ple", "Com", "monwealth", "extraordin", 4], out)
    _check("eol=split on lb break=no, P4 bars and pb break=no",
           tokenize(clean(LB_SAMPLE, eol="split").text())[:16] + tokenize(clean(LB_SAMPLE, eol="split").text())[23:25],
           ["exhort", "ing", "one", "an", "other", "and", "all", "men", "Mar", "riage", "and", "Com", "monwealth", "the",
            "Mr", "shall", "Gentle", "men"], out)
    # ---- sample 2
    d2 = clean(LB_SAMPLE)
    _check("lb break=no, P4 bars, choice, orig, ligatures, entities, unknown element, apostrophes",
           tokenize(d2.text()), LB_TOKENS_JOIN, out)
    _check("unknown element counted", d2.stats.get("unknown_element:unknowntag"), 1, out)
    d2a = clean(LB_SAMPLE, eol="auto")
    ta = tokenize(d2a.text(), split_hyphens=True)
    _check("eol=auto keeps a line-end hyphen only for a word printed hyphenated elsewhere",
           ("fellowcitizens" in ta, "selfevident" in ta, ta.count("self"), ta.count("evident")), (True, False, 2, 2), out)
    # ---- units: verses (TCP labels and TEI milestones), restart per book
    k = clean(KJV_TEI)
    vu = PU.units_from_doc(k, "verse")
    _check("verse units from labels and milestones", [u.first_word for u in vu], ["In", "And", "And", "Thus", "Seventh", "Now"], out)
    _check("verse sections (book, chapter)", [(u.section[0][2], u.section[1][2]) for u in vu],
           [("1", "1"), ("1", "1"), ("1", "1"), ("1", "2"), ("1", "2"), ("2", "1")], out)
    _check("restart sections at book level", [(s[0][2], s[1], s[2]) for s in PU.section_starts(vu, 0)], [("1", 0, 5), ("2", 5, 1)], out)
    ws = PU.word_section_starts(k, level=0)
    toks = tokenize(k.text(parts=("body",)))
    _check("word restart starts: each book's first word, and its first word after the heading",
           [toks[w0] for _, w0, _ in ws], ["GENESIS", "In", "EXODUS", "Now"], out)
    # ---- units: verse lines
    pm = clean(POEM_TEI)
    lu = PU.units_from_doc(pm, "l")
    _check("line units (numeral-only line skipped, front excluded)", [u.first_word for u in lu], ["Of", "Of", "Brought", "High"], out)
    _check("line units restart per book", [(s[1], s[2]) for s in PU.section_starts(lu, 0)], [(0, 3), (3, 1)], out)
    # ---- OCR
    pages = PU.djvu_xml_pages(DJVU_XML)
    _check("djvu.xml pages and lines", pages, [["12 THE MONITOR.", "Masonry is an art-", "ful science"], ["Second page line.", "13"]], out)
    _check("OCR running text: furniture dropped, line-end hyphen joined",
           tokenize(PU.ocr_running_text(pages)), "Masonry is an artful science Second page line".split(), out)
    _check("OCR line units", [u.first_word for u in PU.units_from_djvu_xml(DJVU_XML)], ["Masonry", "ful", "Second"], out)
    n_ok = sum(r["ok"] for r in out)
    return {"n_tests": len(out), "n_passed": n_ok, "tests": out}


if __name__ == "__main__":
    import json
    r = run()
    print(json.dumps(r, indent=1, ensure_ascii=False))
