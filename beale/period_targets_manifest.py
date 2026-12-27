"""Phase 1 manifests for two proposed source additions (no content files are downloaded).

    .venv/bin/python -m beale.period_targets_manifest find '<advancedsearch query>' [rows] [sort]
    .venv/bin/python -m beale.period_targets_manifest meta <identifier> [...]
    .venv/bin/python -m beale.period_targets_manifest manifest      # Part A -> data/raw/period_targets_ia.planned_manifest.tsv
    .venv/bin/python -m beale.period_targets_manifest partb         # Part B -> data/raw/ia_1801_1822.planned_manifest.tsv
    .venv/bin/python -m beale.period_targets_manifest virginia      # Virginia subset, exact -> data/raw/ia_virginia_1801_1822.planned_manifest.tsv

Part A: targeted period works (household staples, devotional books, Niles' Register, Virginia law,
western travel, Southern Historical Society Papers), one row per Internet Archive text layer, with
the exact size and md5 from the metadata API.
Part B: every Internet Archive book dated 1801-1822: exact counts from advancedsearch (rows=0) and
a size ESTIMATE from a systematic sample of 60 items.

Only two archive.org endpoints are used: advancedsearch.php (rows of metadata) and /metadata/<id>.
Every response is cached under data/derived/period_targets/ and never refetched; >= 3 s between
requests (enforced across processes with a stamp file, because another workstream queries the
same host), generic User-Agent, nothing personal in any request, TLS verification on.
"""
import hashlib
import re
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data/derived/period_targets"
UA = "research-metadata-check"
GAP = 3.0
FIELDS = ("identifier", "title", "creator", "date", "year", "publisher", "volume", "language", "imagecount", "collection")
STAMP = CACHE / "last_request.stamp"
LOG = CACHE / "requests.log"


# ------------------------------------------------------------------------------------- polite, cached requests
def _get(url, tries=6):
    """GET with a cross-process gap of GAP seconds; retries dropped connections, raises HTTP errors."""
    import http.client
    assert urllib.parse.urlparse(url).netloc == "archive.org", url
    CACHE.mkdir(parents=True, exist_ok=True)
    for k in range(tries):
        if STAMP.exists():
            wait = GAP - (time.time() - STAMP.stat().st_mtime)
            if wait > 0:
                time.sleep(wait)
        STAMP.write_text(str(time.time()))
        status = "ok"
        try:
            # gzip keeps the answers small: large uncompressed ones were often cut off in transit
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
            with urllib.request.urlopen(req, timeout=90) as r:
                data = r.read()
                if r.headers.get("Content-Encoding", "").lower() == "gzip":
                    import gzip
                    data = gzip.decompress(data)
                return data
        except urllib.error.HTTPError as ex:
            status = f"http {ex.code}"
            raise
        except (urllib.error.URLError, http.client.HTTPException, ConnectionError, TimeoutError) as ex:
            status = "error " + repr(ex)[:80]
            if k == tries - 1:
                raise
            time.sleep(6 * (k + 1))
        finally:
            STAMP.write_text(str(time.time()))
            with open(LOG, "a", encoding="utf-8") as f:
                f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\tGET\t{url}\t{status}\n")


def search_url(q, rows=50, page=1, sort="downloads desc", fields=FIELDS):
    p = [("q", q)] + [("fl[]", f) for f in fields] + [("rows", str(rows)), ("page", str(page)), ("output", "json")]
    if sort:
        p.append(("sort[]", sort))
    return "https://archive.org/advancedsearch.php?" + urllib.parse.urlencode(p)


def search(q, rows=50, page=1, sort="downloads desc", fields=FIELDS):
    """advancedsearch -> {"numFound", "docs", "url", "q"}; cached by the sha1 of the request URL."""
    url = search_url(q, rows, page, sort, fields)
    p = CACHE / "search" / (hashlib.sha1(url.encode()).hexdigest() + ".json")
    if not p.exists():
        data = _get(url)
        json.loads(data)  # refuse to cache a non-JSON answer
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    r = json.loads(p.read_bytes())["response"]
    return {"numFound": r["numFound"], "docs": r["docs"], "url": url, "q": q, "sort": sort, "rows": rows, "page": page}


def meta(identifier):
    """/metadata/<id> (item metadata plus the file list with size and md5); cached per identifier."""
    p = CACHE / "meta" / (identifier + ".json")
    if not p.exists():
        data = _get("https://archive.org/metadata/" + urllib.parse.quote(identifier))
        json.loads(data)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    return json.loads(p.read_bytes())


def files(identifier):
    """/metadata/<id>/files (the file list only: a smaller answer, used for the Part B sample); cached.
    Falls back to the full cached /metadata/<id> answer when that is already on disk."""
    full = CACHE / "meta" / (identifier + ".json")
    if full.exists():
        return json.loads(full.read_bytes())
    p = CACHE / "files" / (identifier + ".json")
    if not p.exists():
        data = _get("https://archive.org/metadata/" + urllib.parse.quote(identifier) + "/files")
        json.loads(data)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    return {"files": json.loads(p.read_bytes()).get("result", [])}


def djvu_txt(m):
    """-> (name, size, md5) of the item's _djvu.txt text layer, or None."""
    best = None
    for f in m.get("files", []):
        if f.get("name", "").endswith("_djvu.txt"):
            cand = (f["name"], int(f.get("size", 0) or 0), f.get("md5", ""))
            if best is None or cand[1] > best[1]:
                best = cand
    return best


def _s(v):
    return "; ".join(map(str, v)) if isinstance(v, list) else ("" if v is None else str(v))


# ------------------------------------------------------------------------------------- Part A: targeted works
TODAY = "2026-12-05"
MANIFEST_A = ROOT / "data/raw/period_targets_ia.planned_manifest.tsv"
COLUMNS_A = ["id", "group", "title", "author", "year", "place_printer", "ia_identifier", "url", "filename", "format",
             "exact_size_bytes", "md5", "size_source", "text_quality", "already_held", "notes"]
TERMS = "Terms: Internet Archive item, pre-1927 US imprint, public domain"
TERMS_UK = "Terms: Internet Archive item, British imprint before 1823, public domain"
EVANS = "Evans-TCP (data/raw/period_corpora/evans_P5, SOURCES S33)"
H097 = "data/raw/period_corpora/h097/ia (SOURCES S40; data/raw/period_corpora.fetched.tsv)"
GUT_NO = "Not in GUTINDEX.ALL (SOURCES S05)"


def _t(group, work, author, ident, year, note, held="", rec="fetch", terms=TERMS, title=None):
    return {"group": group, "work": work, "author": author, "ia": ident, "year": year, "note": note, "held": held,
            "rec": rec, "terms": terms, "title": title}


def _niles(v):
    months = "March-August" if v % 2 == 0 else "September-February"
    year = 1811 + v // 2 if v % 2 == 0 else f"{1810 + (v + 1) // 2}-{(1811 + (v + 1) // 2) % 100:02d}"
    return _t("niles", "Niles' Weekly Register", "Niles, Hezekiah (ed.)", f"nilesweeklyregis{v}18balt", str(year),
              f"Volume {v} ({months} {year}); Baltimore: H. Niles; the run whose volume field names the volume and year. The "
              "Internet Archive dates every volume of this run 1814 (a serial-level date). " + GUT_NO + ".",
              title=f"Niles' Weekly Register, vol. {v}")


def _hening(v, ident, year, extra=""):
    return _t("va_law", "Hening, Statutes at Large", "Hening, William Waller (ed.)", ident, year,
              f"Volume {v} of 13; imprint year {year} per the set's publication history, not checked against this scan's title "
              "page (the Internet Archive dates the whole set 1809; vols. 1-4 also exist in a second edition of 1820-23). Vols. 11-13 came out in 1823, just after the 1822 cut-off. " + extra + GUT_NO + ".",
              title=f"The Statutes at Large; being a Collection of all the Laws of Virginia, vol. {v}")


def _shsp(v, ident, year):
    return _t("shsp", "Southern Historical Society Papers", "Southern Historical Society", ident, str(year),
              f"Volume {v} ({year}), original Richmond volume; the run whose volume field names the volume and year. For a "
              "writer of about 1885. " + GUT_NO + ".", title=f"Southern Historical Society Papers, vol. {v}")


HENING_UNKNOWN = ("VOLUME NOT VERIFIED: the Internet Archive metadata of this Google scan names no volume. Listed as a "
                  "candidate for vols. 3 and 4, the two volumes with no identified copy; the title page decides after the fetch. ")
TARGETS = (
    # ---- staples named as missing in results/coverage_estimate.md
    [_t("staple", "Webster, The American Spelling Book", "Webster, Noah", "americanspelling00webs", "1809",
        "Hartford: Hudson & Goodwin. Already fetched for H097; no new download.", held=H097, rec="skip: already held"),
     _t("staple", "Webster, The American Spelling Book", "Webster, Noah", "americanspellin00websgoog", "1822",
        "Websters and Skinners (Albany). Already fetched for H097; no new download.", held=H097, rec="skip: already held"),
     _t("staple", "Murray, The English Reader", "Murray, Lindley", "englishreaderor09murrgoog", "1815",
        "Boston: Lincoln and Edmands; Google scan. Edition drift: only the 1799 and 1800 printings are held. (The 1812 New "
        "York Collins scan, englishreaderor10murrgoog, has no text layer.)",
        held="pre-1801 editions only: " + EVANS + " N26929 (1799), N28536 (1800)"),
     _t("staple", "Murray, The English Reader", "Murray, Lindley", "englishreaderorp1816inmurr", "1816",
        "Utica: Seward and Williams; library scan (not Google). Second period printing.",
        held="pre-1801 editions only: " + EVANS + " N26929 (1799), N28536 (1800)"),
     _t("staple", "Murray, English Grammar", "Murray, Lindley", "murraylindley00murrrich", "1810",
        "New York: Smith & Forman; library scan. Not held in any edition (no Evans-TCP or ECCO-TCP text). " + GUT_NO + "."),
     _t("staple", "Murray, English Grammar", "Murray, Lindley", "englishgrammara16murrgoog", "1817",
        "Philadelphia: D. Hogan; Google scan. Second period printing."),
     _t("staple", "Bingham, The Columbian Orator", "Bingham, Caleb", "columbianoratorc01bing", "1811",
        "Troy: Parker & Bliss. Edition drift: only the 1797 first edition is held.",
        held="pre-1801 edition only: " + EVANS + " N24063 (1797)"),
     _t("staple", "Bingham, The Columbian Orator", "Bingham, Caleb", "columbianoratorc00bing", "1817",
        "Boston: for Caleb Bingham and Co. Second period printing.", held="pre-1801 edition only: " + EVANS + " N24063 (1797)"),
     _t("staple", "Bingham, The American Preceptor", "Bingham, Caleb", "americanprecepto00bing", "1811",
        "Boston: Manning and Loring; library scan. Edition drift: only the 1794 edition is held.",
        held="pre-1801 edition only: " + EVANS + " N20339 (1794)"),
     _t("staple", "Bingham, The American Preceptor", "Bingham, Caleb", "americanprecept03binggoog", "1817",
        "New York: Evert Duyckinck; Google scan. Second period printing.", held="pre-1801 edition only: " + EVANS + " N20339 (1794)"),
     _t("staple", "Johnson's Dictionary in Miniature", "Johnson, Samuel", "johnsonsdictiona00jo", "1810",
        "Boston: West & Blake; the pocket 'in miniature' American printing. Only the Preface is on Gutenberg (#5430); the "
        "M8.18 dictionaries (SOURCES S48) are other works. M8.32 queues the full two-volume Philadelphia quarto of 1819 "
        "(dictionaryofengl18191john, dictionaryofengl18192john): a different, much longer text."),
     _t("staple", "Johnson, A Dictionary of the English Language (one-volume octavo abridgment)", "Johnson, Samuel",
        "dictionaryofengl00john", "1813", "Philadelphia: Johnson & Warner (who also sold in Richmond); one volume. Not the "
        "1819 two-volume quarto that M8.32 queues."),
     _t("staple", "The Whole Duty of Man", "[Allestree, Richard]", "wholedutyofmanla00alle", "1821",
        "London: F. C. and J. Rivington. No American printing of 1801-1822 with a text layer was found; this is the nearest "
        "period printing (a British import is what a Virginia household would have owned). Not held in any edition. "
        + GUT_NO + ".", terms=TERMS_UK),
     _t("staple", "The New Whole Duty of Man (a different, later work with a similar title)", "Anonymous",
        "newwholedutyofma00tren", "1809",
        "Trenton: James Oram; the only American 'Whole Duty' printing of 1801-1822 found. A DIFFERENT TEXT from Allestree's "
        "book: optional."),
     _t("staple", "Thomson, The Seasons", "Thomson, James", "season00tho", "1810",
        "Frederick-Town (Md.); the period printing nearest Virginia. Edition drift: held only in the 1788 Philadelphia and a "
        "1735 London edition.", held="pre-1801 editions only: " + EVANS + " N16715 (1788); ECCO-TCP K019862.000 (1735)"),
     _t("staple", "Thomson, The Seasons; with The Castle of Indolence", "Thomson, James", "seasonswithcastl00thom", "1817",
        "New York: W. B. Gilley. Second period printing.",
        held="pre-1801 editions only: " + EVANS + " N16715 (1788); ECCO-TCP K019862.000 (1735)"),
     _t("staple", "Jefferson, Notes on the State of Virginia", "Jefferson, Thomas", "notesonstateofvirg00jeff", "1801",
        "Philadelphia: R. T. Rawle. Edition drift: only the 1794 second American edition is held. No Virginia printing "
        "of 1801-1822 was found.", held="pre-1801 edition only: " + EVANS + " N20681 (1794)"),
     _t("staple", "Jefferson, Notes on the State of Virginia", "Jefferson, Thomas", "notesonstatevir02jeffgoog", "1803",
        "Trenton: Wilson & Blackwell for Mathew Carey; Google scan. Second period printing.",
        held="pre-1801 edition only: " + EVANS + " N20681 (1794)"),
     _t("staple", "Weems, The Life of George Washington", "Weems, Mason Locke", "lifeofgeo00weem", "1809",
        "Philadelphia: for Mathew Carey; the enlarged later version. Edition drift: the held 1800 text is the short first "
        "version, a different book in practice.", held="pre-1801 edition only: " + EVANS + " N29334 (1800)"),
     _t("staple", "Weems, The Life of George Washington", "Weems, Mason Locke", "lifeofgeorgewash00weem_0", "1816",
        "Philadelphia: Mathew Carey. Second period printing.", held="pre-1801 edition only: " + EVANS + " N29334 (1800)"),
     _t("staple", "Morse, The American Universal Geography, vol. 1", "Morse, Jedidiah", "americanuniversa01mors", "1812",
        "Boston. Already fetched for H097 (with vol. 2 and two printings of Geography Made Easy); no new download.",
        held=H097 + "; also " + EVANS + " N19780 (1793)", rec="skip: already held"),
     _t("staple", "Morse, The American Universal Geography, vol. 2", "Morse, Jedidiah", "americanuniversa02mors", "1812",
        "Boston. Already fetched for H097; no new download.", held=H097, rec="skip: already held"),
     _t("staple", "Daboll's Schoolmaster's Assistant (arithmetic)", "Daboll, Nathan", "dabollsschoolmas00dabo", "1817",
        "Albany: E. & E. Hosford; library scan. Chosen over Pike's Arithmetic, whose only text layers are of 1788-1798. "
        "Not held in any edition. " + GUT_NO + ".")]
    # ---- devotional books
    + [_t("devotional", "Watts, The Psalms of David imitated; with Hymns and Spiritual Songs", "Watts, Isaac", "psalmdavm00tt",
          "1808", "Boston: Manning & Loring. Edition drift: only a 1785 printing of the Psalms is held.",
          held="pre-1801 edition only: " + EVANS + " N14926 (1785, Psalms)"),
       _t("devotional", "Watts, Psalms carefully suited to the Christian worship in the United States (with Hymns)",
          "Watts, Isaac", "carefullys00watt", "1817",
          "Philadelphia: William W. Woodward; the American revision used by Presbyterians. Second period printing.",
          held="pre-1801 edition only: " + EVANS + " N14926 (1785, Psalms)"),
       _t("devotional", "The Book of Common Prayer (Protestant Episcopal Church, 1789 book)", "Protestant Episcopal Church",
          "bookofcommonpray01epis", "1814", "Hudson (N.Y.). Not held; Gutenberg has only the Church of "
          "England book (#29622)."),
       _t("devotional", "The Book of Common Prayer (Protestant Episcopal Church, 1789 book)", "Protestant Episcopal Church",
          "bookcommonpraye00firgoog", "1819", "New York: W. B. Gilley; Google scan. Second period printing."),
       _t("devotional", "The Doctrines and Discipline of the Methodist Episcopal Church", "Methodist Episcopal Church",
          "doctrinesdiscipl01meth", "1808", "New York: Wilson and Hitt. Edition drift: only the 1787 'Form of Discipline' is held.",
          held="pre-1801 edition only: " + EVANS + " N16033 (1787)"),
       _t("devotional", "The Doctrines and Discipline of the Methodist Episcopal Church", "Methodist Episcopal Church",
          "doctrinesdiscipl00inmeth", "1817", "New York: Soule and Mason. Second period printing.",
          held="pre-1801 edition only: " + EVANS + " N16033 (1787)"),
       _t("devotional", "The New-England Primer improved (with the Shorter Catechism)", "Anonymous; Westminster Assembly",
          "newenglandprimer00west", "1777",
          "Boston: Edward Draper. NO PRINTING OF 1801-1822 WITH A TEXT LAYER WAS FOUND; this is the nearest earlier American "
          "printing with the catechism (the held one is of 1727).", held="pre-1801 edition only: " + EVANS + " N02470 (1727)"),
       _t("devotional", "The New-England Primer; to which is added the Shorter Catechism", "Anonymous; Westminster Assembly",
          "newenglandprimer00inwest", "1830",
          "Pittsburgh: Luke Loomis. AFTER 1822: the nearest later printing, listed because none of 1801-1822 was found.",
          held="pre-1801 edition only: " + EVANS + " N02470 (1727)")]
    # ---- Niles' Weekly Register, vols. 12-22
    + [_niles(v) for v in range(12, 23)]
    # ---- Virginia law and legislature
    + [_hening(1, "statutesatlargeb01invirg", "1809"), _hening(2, "statutesatlargeb02virg", "1810"),
       _hening("3 or 4 (unverified)", "statutesatlarge01henigoog", "1819-1823", HENING_UNKNOWN
               + "Publisher field 'R. & W. & G. Bartow' marks it as one of vols. 1-4 of the second edition (1820-1823). "),
       _hening("unverified (a)", "statutesatlarge02henigoog", "1809-1823", HENING_UNKNOWN),
       _hening("unverified (b)", "statutesatlarge00virggoog", "1809-1823", HENING_UNKNOWN),
       _hening("unverified (c)", "statutesatlarge13unkngoog", "1809-1823", HENING_UNKNOWN),
       _hening(5, "statutesatlargeb05virg", "1819"), _hening(6, "statutesatlargeb06virg", "1819"),
       _hening(7, "statutesatlargeb07virg", "1820"), _hening(8, "statutesatlargeb08virg", "1821"),
       _hening(9, "statutesatlargeb09virg", "1821"), _hening(10, "statutesatlargeb10virg", "1822"),
       _hening(11, "statutesatlarge00henigoog", "1823", "Google scan (Harvard); no library scan of vol. 11 was found. "),
       _hening(12, "statutesatlargeb12virg", "1823"), _hening(13, "statutesatlargeb13virg", "1823")]
    + [_t("va_law", "Shepherd, Statutes at Large of Virginia (continuation)", "Shepherd, Samuel (ed.)", i, y,
          f"Volume {v} of 3, Richmond: S. Shepherd. AFTER 1822 (1835-36): relevant to a writer of about 1885 only. " + GUT_NO + ".",
          title=f"The Statutes at Large of Virginia, 1792-1806 (new series), vol. {v}")
       for v, i, y in ((1, "statutesatlargeo01virg", "1835"), (2, "statutesatlargeo02virg", "1835"),
                       (3, "statutesatlarge00shepgoog", "1836"))]
    + [_t("va_law", "Journal of the House of Delegates of the Commonwealth of Virginia", "Virginia. General Assembly",
          "bub_gb_jBpOAAAAYAAJ", "1818",
          "The only House journal the Internet Archive dates inside 1815-1822; the metadata does not say which session "
          "(1817-18 or 1818-19): SESSION NOT VERIFIED. No copy was found for the other seven sessions. " + GUT_NO + ".")]
    # ---- western travel in print by 1822
    + [_t("travel", "Pike, An Account of Expeditions to the Sources of the Mississippi", "Pike, Zebulon Montgomery", "b29318129",
          "1810", "Philadelphia: C. & A. Conrad; the first edition. Edition drift: held only as Coues's 1895 re-edition.",
          held="1895 Coues edition only: Gutenberg #43774-43776 (vol. 2 also at data/raw/m818/h214, SOURCES S54)"),
       _t("travel", "Pike, An Account of Expeditions to the Sources of the Mississippi", "Pike, Zebulon Montgomery", "cihm_46872",
          "1810", "Same 1810 Philadelphia edition (CIHM microfiche scan), meant as a second copy for rule A5; its text layer is within "
          "700 bytes of the other copy's size, so the two may come from one scan: check before counting it as independent.",
          held="1895 Coues edition only: Gutenberg #43774-43776"),
       _t("travel", "Brackenridge, Views of Louisiana; with a Journal of a Voyage up the Missouri", "Brackenridge, Henry Marie",
          "viewsoflouisian00brac", "1814", "Pittsburgh: Cramer, Spear and Eichbaum; the first edition. Gutenberg has only the "
          "Journal (#76209).", held="part only: Gutenberg #76209 (Journal of a Voyage)"),
       _t("travel", "Brackenridge, Views of Louisiana", "Brackenridge, Henry Marie", "viewsoflouisiana00brac", "1817",
          "Baltimore: Schaeffer & Maund; the 1817 edition.", held="part only: Gutenberg #76209 (Journal of a Voyage)"),
       _t("travel", "Bradbury, Travels in the Interior of America, 1809-1811", "Bradbury, John", "travelsininterio1817brad",
          "1817", "Liverpool: for the author; the first edition (there was no American printing). " + GUT_NO + ".", terms=TERMS_UK),
       _t("travel", "Bradbury, Travels in the Interior of America, 1809-1811", "Bradbury, John", "travelsininterio00brad",
          "1819", "London: Sherwood, Neely, and Jones; the second edition.", terms=TERMS_UK)]
    # ---- Southern Historical Society Papers, vols. 1-13
    + [_shsp(v, f"southernhistoric{v}{str(y)[:2 if v >= 10 else 3]}sout", y)
       for v, y in zip(range(1, 14), (1876, 1876, 1877, 1877, 1878, 1878, 1879, 1880, 1881, 1882, 1883, 1884, 1885))]
)
NOT_FOUND = [
    "Virginia: Acts Passed at a General Assembly, sessions 1815-1822: no item (the only session volume found is of 1805-06, "
    "actspassedatgene00virg; bub_gb_uAlAAAAAYAAJ is a later volume under the serial's 1776 date)",
    "Virginia: Journal of the House of Delegates, sessions 1815-1822: one volume dated 1818 (listed, session unverified); "
    "Google scans journalhousedel02delegoog, journalhousedel03delegoog and journalhousedel05delegoog carry only the serial "
    "date 1776 and no session year, so they could not be placed",
    "Hening's Statutes at Large, vols. 3 and 4: no copy whose metadata names the volume (four unlabeled Google scans listed "
    "as candidates)",
    "A Baptist hymn book or confession printed in Virginia: none found by title, subject or publisher search (nearest: Semple's History of the Baptists "
    "in Virginia, Richmond 1810, historyofrisepro00semp; Henkel's Lutheran Church Hymn Book, New Market 1816, "
    "churchhymnbookco00henk; neither listed)",
    "The New-England Primer in a printing of 1801-1822: none (1777 and 1830 printings listed instead)",
    "The Whole Duty of Man in an American printing of 1801-1822: none (London 1821 listed)",
    "Pike's Arithmetic in a printing of 1801-1822: none with a text layer (Daboll listed, as the brief allows either)",
]


def a_local_held():
    """identifier -> (size, md5) for items already fetched (data/raw/period_corpora.fetched.tsv)."""
    out = {}
    with open(ROOT / "data/raw/period_corpora.fetched.tsv", encoding="utf-8") as f:
        for line in f:
            c = line.rstrip("\n").split("\t")
            if len(c) > 3 and c[0].endswith("_djvu.txt") and "/ia/" in "/" + c[0]:
                out[c[0].split("/")[-2]] = (c[2], c[3])
    return out


def a_rows():
    held_local = a_local_held()
    rows, check = [], []
    for n, t in enumerate(TARGETS, 1):
        i = t["ia"]
        row = {c: "" for c in COLUMNS_A}
        row.update(id=f"T{n:03d}", group=t["group"], title=t["title"] or t["work"], author=t["author"], year=t["year"],
                   ia_identifier=i, format="DjVuTXT (OCR text layer)", text_quality="uncorrected OCR", already_held=t["held"])
        rec = "REC=" + t["rec"]
        if t["rec"].startswith("skip: already held"):
            size, md5 = held_local[i]
            name = i + "_djvu.txt"
            row.update(url=f"https://archive.org/download/{urllib.parse.quote(i)}/{urllib.parse.quote(name)}",
                       filename=f"{i}/{name}", exact_size_bytes=size, md5=md5, place_printer=t["note"].split(".")[0],
                       size_source="local copy, data/raw/period_corpora.fetched.tsv (fetched 2026-12-04)",
                       notes=f"{t['note']} {rec}. {t['terms']}.")
            rows.append(row)
            continue
        m = meta(i)
        md = m.get("metadata", {})
        tx = djvu_txt(m)
        if _s(md.get("access-restricted-item")).lower() == "true":
            rec = "REC=skip: access-restricted (lending) item, text layer not public"
        if tx is None:
            rec = "REC=skip: no _djvu.txt text layer"
        else:
            row.update(url=f"https://archive.org/download/{urllib.parse.quote(i)}/{urllib.parse.quote(tx[0])}",
                       filename=f"{i}/{tx[0]}", exact_size_bytes=tx[1], md5=tx[2], size_source=f"archive.org metadata API {TODAY}")
        row["place_printer"] = _s(md.get("publisher"))
        ia_date = _s(md.get("date"))
        date_note = "" if ia_date[:4] == str(t["year"])[:4] else f" Internet Archive date field: '{ia_date}'."
        row["notes"] = f"{t['note']}{date_note} {rec}. {t['terms']}."
        rows.append(row)
        check.append(f"{row['id']} {i} | want {t['year']} {t['work'][:40]} | IA: {ia_date} | {_s(md.get('volume'))} | "
                     f"{_s(md.get('publisher'))[:45]} | {_s(md.get('title'))[:60]} | {tx[1] if tx else None} | {rec}")
    return rows, check


def parta():
    rows, check = a_rows()
    with open(MANIFEST_A, "w", encoding="utf-8") as f:
        f.write("\t".join(COLUMNS_A) + "\n")
        for r in rows:
            f.write("\t".join(str(r[c]).replace("\t", " ").replace("\n", " ") for c in COLUMNS_A) + "\n")
    tot = {}
    for r in rows:
        k = "fetch" if "REC=fetch" in r["notes"] else "skip"
        g = tot.setdefault(r["group"], {"fetch_rows": 0, "fetch_bytes": 0, "skip_rows": 0})
        g[k + "_rows"] += 1
        if k == "fetch":
            g["fetch_bytes"] += int(r["exact_size_bytes"])
    summary = {"date": TODAY, "rows": len(rows), "by_group": tot,
               "fetch_rows": sum(g["fetch_rows"] for g in tot.values()),
               "fetch_bytes": sum(g["fetch_bytes"] for g in tot.values()), "not_found": NOT_FOUND}
    (CACHE / "parta_summary.json").write_text(json.dumps(summary, indent=1))
    print("\n".join(check))
    print(MANIFEST_A, len(rows), "rows")
    print(json.dumps(summary, indent=1))
    return 0


# ------------------------------------------------------------------------------------- Part B: all IA books dated 1801-1822
MANIFEST_B = ROOT / "data/raw/ia_1801_1822.planned_manifest.tsv"
B_BASE = "mediatype:texts AND language:(eng OR English)"
B_YEARS = list(range(1801, 1823))
VA_PLACES = ("Richmond", "Lynchburg", "Norfolk", "Petersburg", "Fredericksburg", "Winchester", "Staunton", "Alexandria",
             "Williamsburg")
B_ALL = f"{B_BASE} AND year:[1801 TO 1822]"
B_VA = f"{B_ALL} AND (publisher:({' OR '.join(VA_PLACES)}) OR title:({' OR '.join(VA_PLACES)}))"
B_SAMPLE_N = 60
B_SORT = "identifier asc"          # fixed sort of the sample draw
B_SORT_REV = "identifier desc"     # used only where an offset lies past the API's 10,000-result paging limit
B_PAGE_LIMIT = 10000
B_FETCH_GAP = 2.0                  # seconds per file in the polite-fetch estimate
# Read by hand from the metadata rows of the 60 sampled items (data/derived/period_targets/partb_summary.json), 2026-12-05.
B_SAMPLE_READING = (
    "What the sample holds (hand-read from the 60 metadata rows): 25 are single issues of periodicals or newspapers or "
    "single journal articles (21 microfilm serial issues, 3 JSTOR articles, 1 newspaper issue), 6 are manuscripts, a playbill "
    "or a letter, and several more are bound periodical volumes; fewer than half are books. At least 5 look dated outside "
    "1801-1822 on their own metadata: a Navy List of June 1943 filed under 1819, The American Journal of Science v.40 (1841) "
    "under the serial's start year 1818, an Edinburgh Review reprint by Leonard Scott under 1806, British and Foreign State "
    "Papers (HMSO) under 1814, and a botanical notebook of George Engelmann (born 1809) under 1820; those 5 hold about 27% "
    "of the sampled bytes, so the true 1801-1822 text is smaller than the estimate. Most of the books proper are London, "
    "Dublin or Glasgow imprints; 2 items are not in English despite the language filter. One text file is empty (0 bytes). "
    "The reverse error also exists: serial runs dated by their start year (Niles' Register under 1811 or 1814, Hening under "
    "1809, the House journals under 1776) hide volumes of 1801-1822 from a year query.")
COLUMNS_B = ["stratum", "query", "count_exact", "count_source", "sampled_n", "sampled_with_text", "mean_text_bytes",
             "median_text_bytes", "est_text_files", "est_total_bytes", "est_low95_bytes", "est_high95_bytes",
             "est_requests", "est_wall_hours", "notes"]


def b_year_query(y):
    return f"{B_BASE} AND year:[{y} TO {y}]"


def b_counts():
    """Exact numFound for the whole range, each year, and the Virginia-place subset (rows=0 requests)."""
    out = {"all": search(B_ALL, rows=0, sort=None, fields=("identifier",))["numFound"],
           "virginia": search(B_VA, rows=0, sort=None, fields=("identifier",))["numFound"], "years": {}}
    for y in B_YEARS:
        out["years"][y] = search(b_year_query(y), rows=0, sort=None, fields=("identifier",))["numFound"]
    return out


def b_allocation(counts, n=B_SAMPLE_N):
    """2 per year, the rest by largest remainders in proportion to the year counts."""
    alloc = {y: 2 for y in B_YEARS}
    extra = n - sum(alloc.values())
    total = sum(counts["years"].values())
    quota = {y: extra * counts["years"][y] / total for y in B_YEARS}
    for y in B_YEARS:
        alloc[y] += int(quota[y])
    left = n - sum(alloc.values())
    for y in sorted(B_YEARS, key=lambda y: (-(quota[y] - int(quota[y])), y))[:left]:
        alloc[y] += 1
    return alloc


def b_sample(counts):
    """Systematic sample inside each year: offsets floor((k + 0.5) * N / n) in identifier order, one
    advancedsearch row each (rows=1, page=offset+1), then the item's file list."""
    alloc = b_allocation(counts)
    out = []
    for y in B_YEARS:
        big_n, n = counts["years"][y], alloc[y]
        for k in range(n):
            off = int((k + 0.5) * big_n / n)
            sort, page = B_SORT, off + 1
            if off >= B_PAGE_LIMIT:
                sort, page = B_SORT_REV, big_n - off
                if page > B_PAGE_LIMIT:
                    raise SystemExit(f"offset {off} of {big_n} for {y} is out of reach of the paging limit from both ends")
            r = search(b_year_query(y), rows=1, page=page, sort=sort,
                       fields=("identifier", "title", "creator", "date", "year", "publisher", "language", "imagecount",
                               "collection", "volume"))
            if not r["docs"]:
                out.append({"year": y, "offset": off, "sort": sort, "page": page, "identifier": None})
                continue
            d = r["docs"][0]
            t = djvu_txt(files(d["identifier"]))
            out.append({"year": y, "offset": off, "sort": sort, "page": page, "identifier": d["identifier"],
                        "title": _s(d.get("title")), "creator": _s(d.get("creator")), "date": _s(d.get("date")),
                        "publisher": _s(d.get("publisher")), "imagecount": _s(d.get("imagecount")),
                        "collection": _s(d.get("collection")), "volume": _s(d.get("volume")),
                        "text_file": t[0] if t else None, "text_bytes": t[1] if t else 0})
    return alloc, out


def _t975(df):
    """0.975 quantile of Student's t (Cornish-Fisher expansion; exact to 3 decimals for df >= 10)."""
    z = 1.959964
    return z + (z ** 3 + z) / (4 * df) + (5 * z ** 5 + 16 * z ** 3 + 3 * z) / (96 * df ** 2)


def _median(v):
    v = sorted(v)
    return 0 if not v else (v[len(v) // 2] if len(v) % 2 else (v[len(v) // 2 - 1] + v[len(v) // 2]) / 2)


def b_estimate(counts, alloc, sample):
    """Stratified estimate of the total size of the text layers (items without one count as 0 bytes).
    Variance: pooled within-year variance (df = n - 22), Var(T) = s^2 * sum(N_h^2 / n_h)."""
    by = {y: [s for s in sample if s["year"] == y and s["identifier"]] for y in B_YEARS}
    n = sum(len(v) for v in by.values())
    big_n = sum(counts["years"].values())
    means = {y: sum(s["text_bytes"] for s in v) / len(v) for y, v in by.items()}
    total = sum(counts["years"][y] * means[y] for y in B_YEARS)
    ss = sum((s["text_bytes"] - means[y]) ** 2 for y, v in by.items() for s in v)
    df = n - len(B_YEARS)
    s2 = ss / df
    se = (s2 * sum(counts["years"][y] ** 2 / len(by[y]) for y in B_YEARS)) ** 0.5
    half = _t975(df) * se
    share = sum(counts["years"][y] * sum(1 for s in v if s["text_file"]) / len(v) for y, v in by.items()) / big_n
    k = sum(1 for v in by.values() for s in v if s["text_file"])
    z = 1.959964  # Wilson interval on the unweighted sample share
    c, h = (k + z * z / 2) / (n + z * z), z * ((k * (n - k) / n + z * z / 4) ** 0.5) / (n + z * z)
    return {"n": n, "N": big_n, "total_bytes": total, "se_bytes": se, "df": df, "low95": max(0.0, total - half),
            "high95": total + half, "mean_per_item": total / big_n, "half_per_item": half / big_n,
            "share_text_weighted": share, "share_text_unweighted": k / n, "share_wilson95": [c - h, c + h],
            "with_text": k, "by_year_mean": means}


def b_rows(counts, alloc, sample, est):
    rows = []
    src = f"archive.org advancedsearch numFound (rows=0) {TODAY}"
    for y in B_YEARS:
        v = [s for s in sample if s["year"] == y and s["identifier"]]
        tx = [s["text_bytes"] for s in v if s["text_file"]]
        cnt = counts["years"][y]
        files_est = cnt * len(tx) / len(v)
        rows.append({"stratum": str(y), "query": b_year_query(y), "count_exact": cnt, "count_source": src,
                     "sampled_n": len(v), "sampled_with_text": len(tx),
                     "mean_text_bytes": round(sum(tx) / len(tx)) if tx else "", "median_text_bytes": round(_median(tx)) if tx else "",
                     "est_text_files": round(files_est), "est_total_bytes": round(cnt * est["by_year_mean"][y]),
                     "est_low95_bytes": "", "est_high95_bytes": "", "est_requests": round(cnt + files_est),
                     "est_wall_hours": round((cnt + files_est) * B_FETCH_GAP / 3600, 1),
                     "notes": ("ESTIMATE, not an exact size: count is exact, bytes = count x mean text size of the "
                               f"{len(v)} sampled items (items with no text layer count as 0); a stratum of {len(v)} is far too "
                               "small for its own interval. Sample offsets (sort identifier asc): "
                               + ", ".join(f"{s['offset']}" + ("(desc page %d)" % s["page"] if s["sort"] != B_SORT else "") for s in v))})
    files_est = est["N"] * est["share_text_weighted"]
    lo, hi = est["share_wilson95"]
    rows.append({"stratum": "TOTAL", "query": B_ALL, "count_exact": counts["all"], "count_source": src, "sampled_n": est["n"],
                 "sampled_with_text": est["with_text"],
                 "mean_text_bytes": round(sum(s["text_bytes"] for s in sample if s.get("text_file")) / max(1, est["with_text"])),
                 "median_text_bytes": round(_median([s["text_bytes"] for s in sample if s.get("text_file")])),
                 "est_text_files": round(files_est), "est_total_bytes": round(est["total_bytes"]),
                 "est_low95_bytes": round(est["low95"]), "est_high95_bytes": round(est["high95"]),
                 "est_requests": round(est["N"] + files_est), "est_wall_hours": round((est["N"] + files_est) * B_FETCH_GAP / 3600, 1),
                 "notes": ("ESTIMATE, not an exact size. Count is exact (sum of the 22 year counts = "
                           f"{est['N']}). Bytes: stratified by year from a systematic sample of {est['n']} items "
                           f"(pooled within-year variance, t interval, df {est['df']}); sizes are heavy-tailed, so the interval is "
                           f"rough. Share with a _djvu.txt text layer: {est['share_text_weighted']:.0%} weighted "
                           f"({est['with_text']}/{est['n']} sampled; Wilson 95% {lo:.1%}-{hi:.1%}). est_requests = one metadata "
                           "call per item (to learn the text file's name, size and md5) + one download per text file; "
                           f"est_wall_hours = est_requests x {B_FETCH_GAP:g} s, transfer time not included. Listing the items "
                           "also needs the scraping API (advancedsearch pages stop at 10,000 results). The year field is the "
                           "Internet Archive's own date metadata, and mediatype:texts is wider than books. "
                           + B_SAMPLE_READING)})
    va = counts["virginia"]
    rows.append({"stratum": "VIRGINIA", "query": B_VA, "count_exact": va, "count_source": src, "sampled_n": 0, "sampled_with_text": "",
                 "mean_text_bytes": "", "median_text_bytes": "", "est_text_files": round(va * est["share_text_weighted"]),
                 "est_total_bytes": round(va * est["mean_per_item"]),
                 "est_low95_bytes": round(va * max(0.0, est["mean_per_item"] - est["half_per_item"])),
                 "est_high95_bytes": round(va * (est["mean_per_item"] + est["half_per_item"])),
                 "est_requests": round(va * (1 + est["share_text_weighted"])),
                 "est_wall_hours": round(va * (1 + est["share_text_weighted"]) * B_FETCH_GAP / 3600, 1),
                 "notes": ("ESTIMATE, not an exact size, and an extrapolation: the count is exact, but no Virginia item was "
                           "sampled on purpose; bytes = count x the overall sample mean per item, interval scaled the same way "
                           "(it does not cover the chance that Virginia items differ from the rest). The query matches the place "
                           "word anywhere in publisher or title, so it also catches Richmond (Surrey), Alexandria (Egypt), "
                           "Winchester (England), St. Petersburg and Norfolk (England), and misses Virginia imprints whose "
                           "publisher field has no place. A subset of TOTAL, not an addition to it.")})
    return rows


def partb():
    counts = b_counts()
    if sum(counts["years"].values()) != counts["all"]:
        print("note: year counts sum to", sum(counts["years"].values()), "but the range count is", counts["all"])
    alloc, sample = b_sample(counts)
    est = b_estimate(counts, alloc, sample)
    rows = b_rows(counts, alloc, sample, est)
    with open(MANIFEST_B, "w", encoding="utf-8") as f:
        f.write("\t".join(COLUMNS_B) + "\n")
        for r in rows:
            f.write("\t".join(str(r[c]).replace("\t", " ").replace("\n", " ") for c in COLUMNS_B) + "\n")
    (CACHE / "partb_summary.json").write_text(json.dumps(
        {"date": TODAY, "queries": {"all": B_ALL, "virginia": B_VA, "year": b_year_query("YYYY")}, "counts": counts,
         "allocation": alloc, "sample": sample, "estimate": est, "sample_reading": B_SAMPLE_READING}, indent=1))
    print(MANIFEST_B, len(rows), "rows")
    print(json.dumps({k: v for k, v in est.items() if k != "by_year_mean"}, indent=1))
    return 0


# ------------------------------------------------------------------------------------- Part B follow-up: the Virginia subset, exact
MANIFEST_V = ROOT / "data/raw/ia_virginia_1801_1822.planned_manifest.tsv"
V_DROPPED = CACHE / "virginia_dropped.tsv"
V_LIST = CACHE / "virginia_list.json"
V_FIELDS = ("identifier", "title", "creator", "publisher", "year", "date", "language", "collection", "mediatype")
V_ROWS = 20


def v_list():
    """Every item of the VIRGINIA query (B_VA), paged in identifier order; saved once to virginia_list.json."""
    if V_LIST.exists():
        return json.loads(V_LIST.read_text())
    docs, page = [], 1
    while True:
        r = search(B_VA, rows=V_ROWS, page=page, sort=B_SORT, fields=V_FIELDS)
        docs += r["docs"]
        if len(r["docs"]) < V_ROWS or len(docs) >= r["numFound"]:
            break
        page += 1
    seen, out = set(), []
    for d in docs:
        if d["identifier"] not in seen:
            seen.add(d["identifier"])
            out.append(d)
    V_LIST.write_text(json.dumps({"query": B_VA, "sort": B_SORT, "rows_per_page": V_ROWS, "pages": page,
                                  "numFound": r["numFound"], "date": TODAY, "docs": out}, indent=0))
    return json.loads(V_LIST.read_text())


# Classification from the search metadata alone (step 2). Virginia is taken with its 1801-1822 borders,
# so towns now in West Virginia count; Alexandria was then in the District of Columbia but is on the
# coordinator's list of Virginia places, so "Alexandria [D.C.]" is kept.
V_QUERY_PLACES = r"Richmond|Lynchburgh?|Norfolk|Petersburgh?|Fredericksburgh?|Winchester|Staunton|Alexandria|Williamsburgh?"
V_OTHER_VA = (r"Charlottesville|Abingdon|Leesburgh?|Harrisonburgh?|New[- ]Market|Wheeling|Wellsburgh?|Shepherd'?s[- ]?[Tt]own|"
              r"Martinsburgh?|Fincastle|Harper'?s[- ]Ferry|Kanawha|Morgantown|Clarksburgh?|Rockingham")
V_VA_MARK = r"\b(?:Va|Vir|Virg|Virga|Virginia)\b"
V_FOREIGN = (r"London|LONDON|Lond\b|Londres|Londini|Edinburgh|Dublin|Glasgow|Oxford|Paris|Bath|Bristol(?!,? ?\[?R)|"
             r"Liverpool|Manchester|Birmingham|"
             r"Norwich|Yarmouth|Lynn|Leeds|Newcastle|Cork|Belfast|Calcutta|Madras|Bombay|Leipzig|Berlin|Quebec|Québec|"
             r"Montreal|Halifax|Aberdeen|Perth|Bury|Ipswich|Salisbury|Southampton|Chichester|Canterbury|Sheffield|Hull|"
             r"Nottingham|Derby|Chester|Shrewsbury|Durham|Kingston|Toronto|Hamburg|Amsterdam|Rome|Roma|Milan|Napoli|"
             r"Vienna|Wien|Stockholm|Kj[øo]benhavn|England|Eng\b|Scotland|Ireland|Surrey|Yorkshire|Hants|Hampshire|"
             r"Sussex|Kent\b|Egypt|Russia|(?<!New[- ])(?<!New )\bYork\b(?! \[?Pa)|Cambridge(?!,? ?\[?Mass)|"
             r"Exeter(?!,? ?\[?N)|Thetford|Swaffham|Dereham|Winton|Burnham|Strand\b|Paternoster|Fleet[- ][Ss]treet|"
             r"Bridge[- ][Ss]treet|Pall[- ]Mall|Piccadilly|Longman|Rivington|Cadell|Hatchard|Sherwood|Vernor|"
             r"G\. ?(?:and|&) ?J\. ?Robinson|Richard Phillips|R\. Phillips|Nicol\b|W\. Miller|William Miller|"
             r"White and Cochran|Jacob and Johnson|Robbins|College[- ][Ss]treet")
V_US_ELSE = (r"Philadelphia|New[- ]York|Boston|Baltimore|Washington|George-?[Tt]own|Charleston|Hartford|New[- ]Haven|Albany|"
             r"Pittsburgh?|Cincinnati|Salem|Providence|Trenton|Burlington|Wilmington|Raleigh|Savannah|Frankfort|"
             r"Louisville|Nashville|Annapolis|Ded[h]?[ao]m|Worcester|Newburyport|Portland|Concord|Windsor|Middlebury|Utica|"
             r"Hudson|Brooklyn|Carlisle|Harrisburgh?|Lancaster|Easton|Frederick-?[Tt]own|Hagers-?[Tt]own|Lexington|"
             r"Chillicothe|Knoxville|Natchez|New[- ]Orleans|Newark|Brunswick|Poughkeepsie|Schenectady|Andover|Northampton|"
             r"Greenfield|Brattleborough?|Walpole|Portsmouth|Newport|Norristown|Reading|Kentucky|Ky\b|Mass\b|Conn\b|"
             r"District of Col|D\.? ?C\b|Flatbush|Whitehall|Penn\b|Pa\b|Ohio|Indiana|Ind\b|Tenn\b|Vt\b|Vermont|Maine|"
             r"Md\b|Maryland|R\.? ?I\b|Rhode|N\.? ?C\b|S\.? ?C\b|N\.? ?Y\b|N\.? ?H\b|N\.? ?J\b")
# a query place word followed by a marker of another state or country
V_CONTRA = (r"(?:Richmond|Winchester|Norfolk|Petersburgh?|Alexandria|Williamsburgh?|Staunton|Fredericksburgh?|Lynchburgh?)"
            r"[,.]? *[\[(]? *(?:Ky|K\.|Kentucky|Ind\b|Indiana|Surrey|Yorks|York\b|Eng|England|Mass|Conn|N\.? ?H\b|N\.? ?Y|"
            r"Ohio|O\.|Tenn|Pa\b|Penn|Me\b|Maine|Vt|La\b|Louisiana|Egypt|Hants|Hampshire|Russia|Canada|U\.? ?C\b|Ont)")
V_STPETE = r"S(?:ain)?t\.?[- ]*P[eé]t[e]?rsb|S\.[- ]?Peterb|P[ée]tersbourg|Sankt|Petropol|Court of Petersburg"
# a query place word used as a surname or a title of nobility
V_PERSON_PUB = (r"\b[A-Z]\. ?(?:[A-Z]\. ?)?(?:Richmond|Winchester|Norfolk|Staunton|Alexandria)\b|"
                r"\b(?:Richmond|Winchester|Staunton|Norfolk) (?:and|&) |(?:and|&|for|by) (?:Richmond|Winchester|Staunton)\b(?! *[:\[(,])")
V_PERSON_TITLE = (r"(?:Duke|Duchess|Earl|Countess|Marquis|Marquess|Bishop|Bp\.?|Dean|Lord|Lady|Archdeacon|Diocese|See|"
                  r"Cathedral|College|County|Co\.|Henry|Legh|Rev\.?|Mr\.?|Dr\.?|Sir|Clement|Cyril|Athanasius|Philo|"
                  r"Catherine|Hypatia) +(?:of +)?(?:the +)?(?:Richmond|Winchester|Norfolk|Alexandria|Staunton|Petersburgh?)\b")
V_FOREIGN_TITLE = (r"Egypt|Nile|Cairo|Russia|Neva\b|Baltic|Surrey|Thames|Yorkshire|Hants\b|Hampshire|Norwich|Yarmouth|"
                   r"Norfolk (?:and|&) (?:Suffolk|Norwich)|Suffolk|East Anglia|Wykeham|Cathedral|Abbey|Priory|"
                   r"Winchester (?:College|school|bushel|measure)|Richmond[- ](?:Hill|Park|Lodge|Green|Palace)|"
                   r"Alexandrian|Ptolem|Alexander the Great|tomb of Alexander|sarcophagus|Isle of Wight|"
                   r"English counties|Holkham|agriculture of the county|Staunton(?:'s| Harold)|Crimea|Constantinople|"
                   r"county of York|Historical Account of Winchester|antiquities of Winchester|History of Birds|"
                   r"Spanish prisoners|Bosworth")
V_SURNAME = r"^(?:Richmond|Winchester|Staunton|Norfolk|Alexandria|Petersburg)\b,"
V_JUNK_PUB = r"Connection Newspapers|Open Court|NAP Title Bucket|EP Microfilm|^\[?S\.? ?l\.?|^s\.n|^N\.?A\.?$"
V_LATER_YEAR = r"\b(18(?:2[3-9]|[3-9]\d)|19\d\d|20[0-2]\d)\b"
V_IN_RANGE_YEAR = r"\b(180[1-9]|181\d|182[0-2])\b"


def _first(pattern, text, flags=0):
    m = re.search(pattern, text, flags)
    return (m.start(), m.group(0)) if m else None


def v_classify(d):
    """-> (class, reason) with class in keep / unsure / drop, from one advancedsearch row."""
    ident = d["identifier"]
    pub, title, creator = _s(d.get("publisher")), _s(d.get("title")), _s(d.get("creator"))
    lang = _s(d.get("language")).lower()
    # ---- dated outside the range on the title's own evidence
    late = re.findall(V_LATER_YEAR, title)
    if late and not re.search(V_IN_RANGE_YEAR, title):
        return "drop", f"dated outside 1801-1822: title names {late[0]}"
    idate = re.search(r"(18(?:2[3-9]|[3-9]\d)|19\d\d)(0[1-9]|1[0-2])([0-3]\d)", ident)
    if idate and not ident.startswith("per_"):
        return "drop", f"dated outside 1801-1822: the identifier carries the date {idate.group(1)}-{idate.group(2)}-{idate.group(3)}"
    if re.search(r"Directory Company", pub):
        return "drop", "dated outside 1801-1822: a later serial filed under an early year (Hill Directory Company)"
    if re.search(r"W\. ?Winchester|Winchester and son", pub, re.I):
        return "drop", "foreign imprint: the publisher is W. Winchester and Son, London (a surname)"
    if re.search(r"citizens of Norfolk County", title, re.I):
        return "drop", "Norfolk County, Massachusetts (other copies of this title carry a Dedham imprint)"
    # ---- newspaper and periodical issues from microfilm (publisher field is the modern rights holder)
    if ident.startswith("per_alexandria-gazette-packet_"):
        return "keep", "Alexandria newspaper issue: title and collection name Alexandria (publisher field is the modern owner)"
    if ident.startswith("per_virginia-gazette"):
        return "keep", "Virginia newspaper issue: title and collection name Petersburg and Norfolk, Virginia"
    # ---- contradictions in the imprint itself
    if re.search(V_STPETE, pub + " " + title, re.I):
        return "drop", "St. Petersburg (Russia)"
    c = re.search(V_CONTRA, pub) or re.search(V_CONTRA, title)
    if c and not re.search(r"Alexandria[,.]? *[\[(]? *D\.? ?C", pub):
        return "drop", f"imprint elsewhere: '{c.group(0)}'"
    pub_np = re.sub(V_PERSON_PUB, " ", pub)                       # the publisher with surname uses blanked out
    va = _first(V_QUERY_PLACES + "|" + V_OTHER_VA, pub_np)
    mark = re.search(V_VA_MARK, pub) is not None
    foreign, us = _first(V_FOREIGN, pub_np), _first(V_US_ELSE, pub_np)
    british_title = _first(V_FOREIGN_TITLE + "|" + V_PERSON_TITLE, title, re.I)
    if va:
        if foreign and foreign[0] < va[0] and not mark:
            return "drop", f"foreign imprint: leads with {foreign[1]}; {va[1]} follows (an English place or a bookseller there)"
        if us and us[0] < va[0]:
            return "unsure", f"imprint leads with {us[1]}; {va[1]} is named later (a point of sale or a second place)"
        if mark:
            return "keep", f"imprint names {va[1]} with a Virginia marker"
        if re.match(V_OTHER_VA, va[1]) and not re.search(V_QUERY_PLACES, pub_np):
            return "unsure", f"imprint names {va[1]} (a Virginia town, but no state marker)"
        if foreign:
            return "drop", (f"imprint names {va[1]} with no state marker and also '{foreign[1]}' (a London or English "
                            "firm or address): the English place of that name")
        if british_title:
            return "drop", f"imprint {va[1]} without a state marker, and the title points elsewhere ('{british_title[1]}')"
        if "eng" not in lang:
            return "unsure", f"imprint names {va[1]} but the language field is '{lang}'"
        if re.match(r"Winchester|Norfolk", va[1]) and "virginia" not in title.lower():
            return "unsure", f"imprint names {va[1]} with no state marker (England, Virginia and other states have one)"
        return "keep", f"imprint names {va[1]}; nothing in the metadata contradicts Virginia"
    # ---- the place word is only in the title (or only a surname in the publisher)
    if foreign:
        return "drop", f"foreign imprint ({foreign[1]}); the place word is in the title or is a surname"
    if us:
        if re.search(V_VA_MARK, title + " " + creator) or re.search(
                r"Richmond|Alexandria|Fredericksburg|Lynchburg|Staunton|Williamsburg", title):
            return "unsure", (f"US imprint outside Virginia ({us[1]}), not a Virginia imprint; the title or author names "
                              "Virginia or a Virginia town (subject, not place of printing)")
        return "drop", f"US imprint outside Virginia ({us[1]}); the place word is only in the title"
    if re.search(V_SURNAME, creator) or re.search(r"\b(?:Legh|Leigh) Richmond|Elhanan Winchester|Staunton, (?:Sir )?George", creator + " " + title):
        return "drop", "the place word is a personal name (author)"
    if british_title:
        return "drop", f"title points elsewhere ('{british_title[1]}') and the imprint names no Virginia place"
    if re.search(V_VA_MARK, title) or re.search(r"Lynchburg|Fredericksburg|Staunton|Williamsburg", title):
        return "unsure", "no place in the publisher field; the title names Virginia or a Virginia town"
    return "unsure", "no place in the publisher field and no clear sign either way"


def v_classes():
    return [(d,) + v_classify(d) for d in v_list()["docs"]]


V_HELD_FILES = ("data/raw/period_targets_ia.planned_manifest.tsv", "data/raw/period_corpora.planned_manifest.tsv",
                "data/raw/period_corpora.fetched.tsv", "data/raw/doi_printings.planned_manifest.tsv",
                "data/raw/doi_printings.fetched.tsv", "data/raw/bookseller_keys.planned_manifest.tsv",
                "data/raw/bookseller_keys.fetched.tsv")
V_RUN_LOG = CACHE / "virginia_run.log"
V_KINDS = (  # judged from titles only, first match wins
    ("newspaper issue", r"^per_|\bGazette\b|\bEnquirer\b|\bIntelligencer\b|\bAdvertiser\b"),
    ("session laws, statutes, codes", r"\bacts\b|statutes|\blaws\b|\bcode\b|ordinances"),
    ("legislative and state documents", r"journal of the|house of delegates|general assembly|governor|board of public works|"
                                        r"report of|documents|memorial|convention|debates|constitution"),
    ("court reports and trials", r"reports of cases|\btrials?\b|arguments? of|court of appeals"),
    ("sermons and religious works", r"sermon|prayers?|baptis|discourse|synod|pastoral|christian|church|hymn|gospel|pilgrim"),
    ("almanacs and directories", r"almanac|directory|register"),
    ("history, biography and travel", r"history|historie|memoirs?|life of|travels|voyage|notes on the war|letters from"),
    ("medicine and farriery", r"medical|disease|fever|farriery|physician|dissertation|cholera|mercury"),
    ("speeches and political tracts", r"speech|address|letter to|oration|crisis|inquiry|construction construed|olive branch"),
    ("geography and reference", r"geograph|gazetteer|dictionary|book of trades|arithmetic"),
    ("poetry, fiction and magazines", r"poems?|novel|tale|magazine|fables|rainbow|old bachelor|minerva"),
)


def v_kind(d):
    text = d["identifier"] if d["identifier"].startswith("per_") else _s(d.get("title"))
    for name, pat in V_KINDS:
        if re.search(pat, text, re.I):
            return name
    return "other"


def v_held():
    """identifier -> the manifest that already holds or queues it (matched as a whole token)."""
    out = {}
    for rel in V_HELD_FILES:
        p = ROOT / rel
        if p.exists():
            for tok in set(re.split(r"[\t\n /]+", p.read_text(encoding="utf-8", errors="replace"))):
                out.setdefault(tok, rel)
    return out


def _vlog(msg):
    with open(V_RUN_LOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {msg}\n")


def _cached_date(identifier):
    for sub in ("meta", "files"):
        p = CACHE / sub / (identifier + ".json")
        if p.exists():
            return time.strftime("%Y-%m-%d", time.localtime(p.stat().st_mtime))
    return TODAY


def virginia():
    """Steps 1-4 for the Virginia subset. Resumable: every answer is cached, so a rerun only makes
    the calls that are still missing; progress and failures go to virginia_run.log."""
    cl = v_classes()
    held = v_held()
    todo = [(d, c, r) for d, c, r in cl if c != "drop"]
    _vlog(f"start: {len(cl)} listed; {sum(1 for x in cl if x[1] == 'keep')} keep, {sum(1 for x in cl if x[1] == 'unsure')} unsure, "
          f"{len(cl) - len(todo)} drop; {sum(1 for d, _, _ in todo if d['identifier'] in held)} already held or queued")
    info, failed = {}, []
    for rounds in range(3):                                   # the full pass, then up to two passes over failures
        pending = [d["identifier"] for d, _, _ in todo if d["identifier"] not in held and d["identifier"] not in info]
        if not pending:
            break
        failed = []
        for n, i in enumerate(pending, 1):
            try:
                fl = files(i).get("files", [])
            except Exception as ex:  # noqa: BLE001  (network trouble: logged, retried on the next pass or rerun)
                failed.append(i)
                _vlog(f"FAILED {i}: {repr(ex)[:120]}")
                continue
            best = None
            for f in fl:
                if f.get("name", "").endswith("_djvu.txt"):
                    cand = (f["name"], int(f.get("size", 0) or 0), f.get("md5", ""), str(f.get("private", "")).lower() == "true")
                    if best is None or cand[1] > best[1]:
                        best = cand
            info[i] = {"n_files": len(fl), "text": best}
            if n % 50 == 0 or n == len(pending):
                _vlog(f"pass {rounds + 1}: {n}/{len(pending)} items done, {len(failed)} failed")
    # ---- the manifest
    rows, dropped, n = [], [], 0
    for d, c, r in cl:
        i = d["identifier"]
        if c == "drop":
            dropped.append([i, _s(d.get("year")), _s(d.get("publisher")), _s(d.get("title")), _s(d.get("creator")), r])
            continue
        n += 1
        row = {k: "" for k in COLUMNS_A}
        row.update(id=f"V{n:04d}", group="va_imprint", title=_s(d.get("title"))[:300], author=_s(d.get("creator"))[:120],
                   year=_s(d.get("year")), place_printer=_s(d.get("publisher"))[:200], ia_identifier=i,
                   format="DjVuTXT (OCR text layer)", text_quality="uncorrected OCR")
        extra = ""
        if i.startswith("per_alexandria") and _s(d.get("year")) >= "1815":
            extra = (" POSSIBLE DUPLICATE: Chronicling America page OCR of the Alexandria Gazette for 1815-1822 is held "
                     "(SOURCES S41, data/raw/newspapers.planned_manifest.tsv); this is another scan of the same paper.")
        terms = TERMS if c == "keep" else "Terms: Internet Archive item; imprint as the metadata states it; pre-1927, public domain"
        if i in held:
            row["already_held"] = held[i]
            rec = f"REC=skip: already held or queued ({held[i]}); no metadata call made"
        elif i not in info:
            rec = "REC=skip: metadata call failed (rerun the virginia command to fill this row)"
        elif info[i]["text"] is None:
            rec = "REC=skip: no _djvu.txt text layer"
        else:
            name, size, md5, private = info[i]["text"]
            row.update(url=f"https://archive.org/download/{urllib.parse.quote(i)}/{urllib.parse.quote(name)}",
                       filename=f"{i}/{name}", exact_size_bytes=size, md5=md5,
                       size_source=f"archive.org metadata API {_cached_date(i)}")
            rec = ("REC=skip: text layer is marked private (not downloadable)" if private
                   else "REC=skip: text layer is empty (0 bytes)" if size == 0 else "REC=fetch")
        row["notes"] = f"class={c}; {r}.{extra} {rec}. {terms}."
        row["_class"], row["_kind"] = c, v_kind(d)
        rows.append(row)
    with open(MANIFEST_V, "w", encoding="utf-8") as f:
        f.write("\t".join(COLUMNS_A) + "\n")
        for row in rows:
            f.write("\t".join(str(row[k]).replace("\t", " ").replace("\n", " ").replace("\r", " ") for k in COLUMNS_A) + "\n")
    with open(V_DROPPED, "w", encoding="utf-8") as f:
        f.write("identifier\tyear\tpublisher\ttitle\tcreator\treason\n")
        for x in dropped:
            f.write("\t".join(v.replace("\t", " ").replace("\n", " ").replace("\r", " ") for v in x) + "\n")
    # ---- the summary
    import collections
    summ = {"date": TODAY, "listed": len(cl), "dropped": len(dropped), "failed_calls": failed, "classes": {}}
    for c in ("keep", "unsure"):
        rs = [x for x in rows if x["_class"] == c]
        fetch = [x for x in rs if "REC=fetch" in x["notes"]]
        dup = [x for x in fetch if "POSSIBLE DUPLICATE" in x["notes"]]
        summ["classes"][c] = {
            "rows": len(rs), "fetch_rows": len(fetch), "fetch_bytes": sum(int(x["exact_size_bytes"]) for x in fetch),
            "no_text_layer": sum(1 for x in rs if "no _djvu.txt" in x["notes"]),
            "empty_or_private": sum(1 for x in rs if "is empty" in x["notes"] or "marked private" in x["notes"]),
            "already_held_or_queued": sum(1 for x in rs if "already held" in x["notes"]),
            "failed": sum(1 for x in rs if "call failed" in x["notes"]),
            "possible_newspaper_duplicates": {"rows": len(dup), "bytes": sum(int(x["exact_size_bytes"]) for x in dup)},
            "kinds": {k: {"rows": v, "fetch_bytes": sum(int(x["exact_size_bytes"]) for x in fetch if x["_kind"] == k)}
                      for k, v in collections.Counter(x["_kind"] for x in rs).most_common()}}
    allfetch = sorted((x for x in rows if "REC=fetch" in x["notes"]), key=lambda x: -int(x["exact_size_bytes"]))
    summ["largest"] = [{"id": x["id"], "class": x["_class"], "ia_identifier": x["ia_identifier"], "bytes": int(x["exact_size_bytes"]),
                        "year": x["year"], "title": x["title"][:90]} for x in allfetch[:10]]
    summ["drop_reasons"] = collections.Counter(re.sub(r"'[^']*'|\([^)]*\)|leads with \S+|names \S+|; \S+ follows|date \S+$", "", x[5])[:80]
                                               for x in dropped).most_common()
    (CACHE / "virginia_summary.json").write_text(json.dumps(summ, indent=1))
    _vlog(f"done: {len(rows)} manifest rows, {len(dropped)} dropped, {len(failed)} failed calls -> {MANIFEST_V.name}")
    print(json.dumps(summ, indent=1))
    return 0 if not failed else 2


def main(argv):
    cmd = argv[0]
    if cmd == "virginia":
        return virginia()
    if cmd == "va-classify":
        import collections
        cl = v_classes()
        print(collections.Counter(c for _, c, _ in cl))
        for (c, r), n in sorted(collections.Counter((c, re.sub(r"'[^']*'|\([^)]*\)|leads with \S+|names \S+( first)?|; \S+ (is|follows)", "", r)[:70])
                                                    for _, c, r in cl).items()):
            print(f"{n:5} {c:6} {r}")
        if len(argv) > 1:
            for d, c, r in cl:
                if c == argv[1] and not d["identifier"].startswith("per_alex") and (len(argv) < 3 or argv[2] in r):
                    print(f"{d['identifier'][:24]:24} {_s(d.get('year'))} {_s(d.get('publisher'))[:46]:46} | {_s(d.get('title'))[:44]:44} | {r[:70]}")
        return 0
    if cmd == "va-list":
        v = v_list()
        print(v["numFound"], "found;", len(v["docs"]), "listed in", v["pages"], "pages")
        return 0
    if cmd == "manifest":
        return parta()
    if cmd == "partb":
        return partb()
    if cmd == "partb-counts":
        print(json.dumps(b_counts(), indent=1))
        return 0
    if cmd == "find":
        r = search(argv[1], int(argv[2]) if len(argv) > 2 else 40, 1, argv[3] if len(argv) > 3 else "downloads desc")
        print(r["numFound"], "found;", r["url"])
        for d in r["docs"]:
            print(f"{_s(d.get('identifier'))[:44]:44} {_s(d.get('year')):4} {_s(d.get('volume'))[:8]:8} "
                  f"{_s(d.get('imagecount')):>5} {_s(d.get('publisher'))[:38]:38} | {_s(d.get('title'))[:70]} | {_s(d.get('creator'))[:24]}")
        return 0
    if cmd == "meta":
        for i in argv[1:]:
            m = meta(i)
            md = m.get("metadata", {})
            t = djvu_txt(m)
            print(f"{i}\n   title: {_s(md.get('title'))[:150]}\n   creator: {_s(md.get('creator'))[:80]} | date: {_s(md.get('date'))} "
                  f"| publisher: {_s(md.get('publisher'))[:90]} | volume: {_s(md.get('volume'))} | lang: {_s(md.get('language'))}"
                  f"\n   collection: {_s(md.get('collection'))[:100]} | access-restricted: {_s(md.get('access-restricted-item'))}\n   djvu.txt: {t}")
        return 0
    raise SystemExit(cmd)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
