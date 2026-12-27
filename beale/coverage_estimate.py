"""M8.13 (b), ledger H239: what share of plausible key texts do the scanned corpora hold?

Catalog metadata only (no corpus downloads). Samples of period titles are drawn from published lists and
library catalogs, matched against Project Gutenberg's own catalog (data/raw/gutenberg_index/GUTINDEX.ALL) and
the scan's id list, and against the M8.6 / M8.7 manifests; candidate matches are adjudicated by hand in
data/derived/m8_13/coverage_adjudication.tsv.

    .venv/bin/python -m beale.coverage_estimate samples     # build the title samples (LVA list local; IA metadata API)
    .venv/bin/python -m beale.coverage_estimate candidates  # Gutenberg candidate matches for adjudication
    .venv/bin/python -m beale.coverage_estimate estimate    # coverage with Wilson intervals -> results/coverage_estimate.json

Sampling frames
---------------
VA_1800_1820  Rawson's Index of Virginia Printing (Library of Virginia): 3,366 imprints 1730-1820, of which 2,101
              are dated 1800-1820. Parsed from the public chronological page into lva_rawson_imprints.tsv.
              Random sample, seed fixed.
US_1801_1822  Internet Archive 'americana' texts (digitized holdings of North American research libraries) with
US_1823_1885  imprint dates in range and a US place in the imprint, English; random result pages of a fixed
VA_1823_1885  sort order (identifier), metadata only (advancedsearch API; archive.org's robots.txt allows it).
BEST_SELLERS  Hackett, 60 Years of Best Sellers (1956), 'Early best sellers': the 97 titles published before 1895
              that sold a million copies or more (prayer books, hymn books and textbooks excluded), split by
              American publication date (<= 1822, 1823-1885).
STAPLES       The categories Hackett excludes, as owned in Virginia households (my selection, flagged as such).
"""
import csv
import json
import math
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data/derived/m8_13"
GUTINDEX = ROOT / "data/raw/gutenberg_index/GUTINDEX.ALL"
SCAN_RESULTS = ROOT / "data/derived/scan_final/results_final.jsonl"
LVA_TSV = OUT_DIR / "lva_rawson_imprints.tsv"
SAMPLES = OUT_DIR / "coverage_samples.json"
CANDS = OUT_DIR / "coverage_candidates.tsv"
ADJ = OUT_DIR / "coverage_adjudication.tsv"
OUT_JSON = ROOT / "results/coverage_estimate.json"
UA = "Mozilla/5.0 (compatible; research-metadata-check)"
SEED = 20261204

# ============================================================================ polite metadata requests
_LAST = {}


def _get_json(url, min_gap=1.5, timeout=90, tries=4):
    host = url.split("/")[2]
    for attempt in range(tries):
        wait = _LAST.get(host, 0) + min_gap * (1 + 3 * attempt) - time.time()
        if wait > 0:
            time.sleep(wait)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except (OSError, ValueError) as e:   # dropped connections, 5xx, bad JSON: back off and retry
            if attempt == tries - 1:
                raise
            print(f"  retry {attempt + 1} after {e!r}", flush=True)
        finally:
            _LAST[host] = time.time()


# ============================================================================ Gutenberg catalog
STOP = set("""a an the of and or in on to for by with from at as into upon its it his her their our your my this that
these those be is are was were been being not no all any some other such than then so very more most also both each
which who whom whose what when where how vol volume volumes part parts book books edition new containing being
together added whole written author late esq etc viz one two three four five six seven eight nine ten first second
third fourth fifth sixth seventh eighth ninth tenth complete works selected select collection collected life letters
de la le les des du et""".split())


def words(s):
    return [w for w in re.findall(r"[a-z]+", s.lower().replace("'", "")) if len(w) >= 3 and w not in STOP]


def parse_gutindex(path=GUTINDEX):
    """GUTINDEX.ALL -> [{id, title, author, attrs, english}]. An entry starts with 'Title, by Author   12345' and
    may wrap; attribute lines start with ' ['."""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    out, cur = [], None
    head = re.compile(r"^(\S.*?)\s{2,}(\d{1,6})[A-Z]?\s*$")
    in_body = False
    for ln in lines:
        if ln.startswith("TITLE and AUTHOR"):
            in_body = True
            continue
        if not in_body:
            continue
        if ln.startswith("~ ~ ~") or ln.startswith("<==") or ln.startswith("GUTINDEX"):
            continue
        m = head.match(ln)
        if m:
            if cur:
                out.append(cur)
            cur = {"id": int(m.group(2)), "text": m.group(1), "attrs": []}
            continue
        if cur is None:
            continue
        if not ln.strip():
            out.append(cur)
            cur = None
            continue
        if ln.startswith(" ["):
            cur["attrs"].append(ln.strip())
        elif ln.startswith(" ") and cur["attrs"]:
            cur["attrs"][-1] += " " + ln.strip()
        else:
            cur["text"] += " " + ln.strip()
    if cur:
        out.append(cur)
    res = {}
    for e in out:
        t = e["text"]
        title, author = (t.rsplit(", by ", 1) + [""])[:2] if ", by " in t else (t, "")
        attrs = " ".join(e["attrs"])
        lang = re.search(r"\[Language:\s*([^\]]+)\]", attrs)
        sub = re.search(r"\[Subtitle:\s*([^\]]+)\]", attrs)
        res[e["id"]] = {"id": e["id"], "title": title.strip(), "author": author.strip(),
                        "subtitle": sub.group(1).strip() if sub else "",
                        "english": (lang is None) or ("English" in lang.group(1))}
    return list(res.values())


def scanned_ids():
    ids = set()
    with SCAN_RESULTS.open() as f:
        for line in f:
            m = re.match(r'\{"id": (\d+),.*?"status": "(\w+)"', line)
            if m and m.group(2) == "ok":
                ids.add(int(m.group(1)))
    return ids


class Matcher:
    """Candidate Gutenberg entries for a period title: Gutenberg title words contained in the period title
    (period titles are long, Gutenberg's short), with an author-surname bonus."""

    def __init__(self, entries):
        self.E = [e for e in entries if e["english"]]
        self.df = Counter()
        self.inv = defaultdict(list)
        self.tw = []
        for j, e in enumerate(self.E):
            ws = set(words(e["title"]))
            self.tw.append(ws)
            for w in ws:
                self.df[w] += 1
                self.inv[w].append(j)

    @staticmethod
    def surnames(author):
        """Surnames from 'Surname, Forenames, dates; ...' (catalog style) or 'Forenames Surname' (Gutenberg)."""
        out = set()
        for a in re.split(r";| and ", author or ""):
            a = re.sub(r"\(.*?\)|\[.*?\]|\d{3,4}\??-?\d{0,4}\??|approximately|former owner.*", "", a).strip(" ,.")
            if not a:
                continue
            if "," in a:
                sn = a.split(",")[0]
            else:
                sn = a.split()[-1] if a.split() else ""
            sn = re.sub(r"[^a-z]", "", sn.lower())
            if len(sn) >= 3:
                out.add(sn)
        return out

    def candidates(self, title, author="", k=3):
        sw = set(words(title)[:40])
        aw = self.surnames(author)
        cand = Counter()
        for w in sw:
            if self.df[w] <= 3000:
                for j in self.inv[w]:
                    cand[j] += 1
        out = []
        for j, nshared in cand.items():
            T = self.tw[j]
            if not T:
                continue
            contain = nshared / len(T)
            gauth = self.surnames(self.E[j]["author"])
            amatch = bool(aw & gauth) if aw else False
            score = contain + (0.5 if amatch else 0) + 0.05 * min(nshared, 4)
            if (contain >= 0.6 and nshared >= 2) or (amatch and nshared >= 1) or (contain == 1 and nshared >= 1
                                                                                   and len(T) == 1 and amatch):
                out.append((score, self.E[j]["id"], self.E[j]["title"], self.E[j]["author"], round(contain, 2),
                            amatch))
        out.sort(reverse=True)
        return out[:k]


# ============================================================================ samples
HACKETT = [  # Hackett (1956) 'Early best sellers', in order of American publication; year = first US publication
    # (my dating, approximate to +-1 year; it decides only the <=1822 / 1823-1885 / later split)
    ("The Holy Bible", "", 1663), ("The Pilgrim's Progress", "Bunyan", 1681), ("Mother Goose", "", 1719),
    ("Aesop's Fables", "Aesop", 1777), ("The Vicar of Wakefield", "Goldsmith", 1772), ("Robinson Crusoe", "Defoe", 1774),
    ("Poems", "Burns", 1788), ("Gulliver's Travels", "Swift", 1793), ("Arabian Nights", "", 1794),
    ("Autobiography", "Franklin", 1794), ("Plays", "Shakespeare", 1795), ("The Sketch Book", "Irving", 1819),
    ("Ivanhoe", "Scott", 1820), ("Kenilworth", "Scott", 1821), ("The Spy", "Cooper", 1821),
    ("The Last of the Mohicans", "Cooper", 1826), ("The Swiss Family Robinson", "Wyss", 1832),
    ("The Last Days of Pompeii", "Bulwer-Lytton", 1834), ("Oliver Twist", "Dickens", 1838), ("Tales", "Poe", 1845),
    ("Two Years Before the Mast", "Dana", 1840), ("The Deerslayer", "Cooper", 1841),
    ("The Old Curiosity Shop", "Dickens", 1841), ("Essays", "Emerson", 1841), ("Poems", "Tennyson", 1842),
    ("A Christmas Carol", "Dickens", 1844), ("The Three Musketeers", "Dumas", 1846),
    ("The Count of Monte Cristo", "Dumas", 1846), ("Poems", "Longfellow", 1846), ("Fairy Tales", "Andersen", 1846),
    ("Jane Eyre", "Bronte", 1847), ("Vanity Fair", "Thackeray", 1848), ("Wuthering Heights", "Bronte", 1848),
    ("The Oregon Trail", "Parkman", 1849), ("Poems", "Whittier", 1849), ("David Copperfield", "Dickens", 1850),
    ("Reveries of a Bachelor", "Marvel", 1850), ("The Scarlet Letter", "Hawthorne", 1850),
    ("The Wide, Wide World", "Warner", 1850), ("The House of the Seven Gables", "Hawthorne", 1851),
    ("Moby-Dick", "Melville", 1851), ("Bleak House", "Dickens", 1853), ("Uncle Tom's Cabin", "Stowe", 1852),
    ("Hard Times", "Dickens", 1854), ("Tempest and Sunshine", "Holmes", 1854), ("Walden", "Thoreau", 1854),
    ("The Age of Fable", "Bulfinch", 1855), ("Leaves of Grass", "Whitman", 1855),
    ("The Prince of the House of David", "Ingraham", 1855), ("Lena Rivers", "Holmes", 1856),
    ("John Halifax, Gentleman", "Mulock", 1856), ("The Autocrat of the Breakfast-Table", "Holmes", 1858),
    ("A Tale of Two Cities", "Dickens", 1859), ("East Lynne", "Wood", 1861), ("Fairy Tales", "Grimm", 1862),
    ("Silas Marner", "Eliot", 1861), ("Les Miserables", "Hugo", 1862), ("Lady Audley's Secret", "Braddon", 1863),
    ("Ishmael", "Southworth", 1864), ("Self-Raised", "Southworth", 1864),
    ("Hans Brinker, or the Silver Skates", "Dodge", 1865), ("St. Elmo", "Evans", 1866),
    ("The Man Without a Country", "Hale", 1865), ("Alice's Adventures in Wonderland", "Carroll", 1866),
    ("Little Women", "Alcott", 1868), ("Rubaiyat of Omar Khayyam", "FitzGerald", 1870),
    ("The Story of a Bad Boy", "Aldrich", 1870), ("Little Men", "Alcott", 1871),
    ("Barriers Burned Away", "Roe", 1872), ("Science and Health", "Eddy", 1875),
    ("The Adventures of Tom Sawyer", "Twain", 1876), ("The Faith of Our Fathers", "Gibbons", 1876),
    ("Ben-Hur", "Wallace", 1880), ("Nana", "Zola", 1880), ("Madame Bovary", "Flaubert", 1881),
    ("Five Little Peppers and How They Grew", "Sidney", 1881), ("Poems", "Riley", 1883), ("Heidi", "Spyri", 1884),
    ("Treasure Island", "Stevenson", 1884), ("A Child's Garden of Verses", "Stevenson", 1885),
    ("Adventures of Huckleberry Finn", "Twain", 1885), ("War and Peace", "Tolstoy", 1886),
    ("The Birds' Christmas Carol", "Wiggin", 1887), ("She", "Haggard", 1887), ("Thelma", "Corelli", 1887),
    ("Robert Elsmere", "Ward", 1888), ("Stories", "Maupassant", 1888), ("Barrack-Room Ballads", "Kipling", 1890),
    ("Black Beauty", "Sewell", 1890), ("Plain Tales from the Hills", "Kipling", 1890),
    ("Three Men in a Boat", "Jerome", 1890), ("The Adventures of Sherlock Holmes", "Doyle", 1892),
    ("Steps to Christ", "White", 1892), ("Beautiful Joe", "Saunders", 1894),
    ("Coin's Financial School", "Harvey", 1894), ("The Christian's Secret of a Happy Life", "Smith", 1883),
    ("Trilby", "du Maurier", 1894),
]

STAPLES = [  # what Hackett excludes (prayer books, hymn books, textbooks), as commonly owned c. 1800-1885
    ("The Book of Common Prayer", "", "prayer book"),
    ("Psalms of David imitated / Hymns and Spiritual Songs", "Watts", "hymn book"),
    ("The American Spelling Book / Elementary Spelling Book", "Webster", "textbook"),
    ("The English Reader", "Murray", "textbook"),
    ("English Grammar", "Murray", "textbook"),
    ("McGuffey's Eclectic Readers", "McGuffey", "textbook"),
    ("A Dictionary of the English Language", "Johnson", "reference"),
    ("Commentaries on the Laws of England", "Blackstone", "law"),
    ("The Federalist", "Hamilton", "politics"),
    ("Common Sense", "Paine", "politics"),
    ("The Columbian Orator", "Bingham", "textbook"),
    ("The Whole Duty of Man", "Allestree", "devotional"),
    ("The Saints' Everlasting Rest", "Baxter", "devotional"),
    ("The Rise and Progress of Religion in the Soul", "Doddridge", "devotional"),
    ("Paradise Lost", "Milton", "poetry"),
    ("The Spectator", "Addison", "essays"),
    ("The Seasons", "Thomson", "poetry"),
    ("Night Thoughts", "Young", "poetry"),
    ("Rasselas", "Johnson", "fiction"),
    ("Charlotte Temple", "Rowson", "fiction"),
    ("Notes on the State of Virginia", "Jefferson", "history"),
    ("The Life of Washington", "Weems", "biography"),
    ("The History of England", "Hume", "history"),
    ("The Decline and Fall of the Roman Empire", "Gibbon", "history"),
    ("The Wealth of Nations", "Smith", "economics"),
]

US_PLACE = re.compile(
    r"\b(Philadelphia|New[- ]York|N\.\s?Y\.|Boston|Baltimore|Richmond|Charleston|Hartford|Albany|New[- ]Haven|"
    r"Washington|Georgetown|Lexington|Pittsburgh?|Cincinnati|Norfolk|Petersburg|Alexandria|Lynchburg|Trenton|"
    r"Worcester|Salem|Portsmouth|Providence|Newburyport|Brattleboro|Windsor|Middlebury|Concord|Portland|"
    r"Savannah|Augusta|Raleigh|Fayetteville|New[- ]Orleans|Louisville|Nashville|Knoxville|St\.? Louis|Chicago|"
    r"Cambridge,? Mass|Mass\.|Conn\.|Penn|Pa\.|Va\.|Virginia|Md\.|Ky\.|Ohio|Tenn\.|Vt\.|N\.\s?H\.|N\.\s?J\.|"
    r"N\.\s?C\.|S\.\s?C\.|Ga\.|R\.\s?I\.|Me\.|Ill\.|Ind\.|Mo\.|La\.|Utica|Rochester|Buffalo|Troy|Hudson|"
    r"Poughkeepsie|Springfield|Northampton|Haverhill|Exeter|Walpole|Dedham|Wilmington|Lancaster|Harrisburg|"
    r"Reading|Carlisle|Frederick|Hagerstown|Staunton|Winchester|Fredericksburg|Charlottesville|Wheeling|Columbus|"
    r"Detroit|Milwaukee|San Francisco|Andover|Plymouth|Newark|Elizabethtown|Burlington|Bennington|Canandaigua)\b")
NON_US = re.compile(r"\b(London|Edinburgh|Dublin|Glasgow|Oxford|Paris|Leipzig|Berlin|Eng\.|England|Scotland|"
                    r"Ireland|Calcutta|Toronto|Montreal|Quebec|Halifax, N\.S|Liverpool|Manchester|Bath|York, Eng)\b")
VA_PLACE = re.compile(r"\b(Va\.?|Virginia|Lynchburg|Petersburg|Staunton|Fredericksburg|Charlottesville|"
                      r"Winchester|Alexandria|Norfolk|Richmond)\b")
NON_VA = re.compile(r"\b(Ind\.|Indiana|Ky\.|Kentucky|Eng|England|Surrey|Yorkshire|St\.? Petersburg|Egypt|"
                    r"Conn|Mass|N\.\s?Y\.|Me\.|Ohio|N\.\s?H\.|Vt\.|Mo\.|Ill\.|Tenn|Calif|Scotland|Tas)\b")


def is_us(pub):
    return bool(pub) and bool(US_PLACE.search(pub)) and not NON_US.search(pub)


def is_va(pub):
    if not pub or not VA_PLACE.search(pub) or NON_VA.search(pub):
        return False
    if re.search(r"\b(Richmond|Norfolk|Alexandria|Winchester)\b", pub) and not re.search(r"\b(Va\.?|Virginia)\b",
                                                                                          pub):
        return bool(re.search(r"\b(Lynchburg|Petersburg|Staunton|Fredericksburg|Charlottesville)\b", pub)) or \
            bool(re.search(r"Richmond\s*[:\[,]", pub))   # bare 'Richmond :' in American cataloging = Richmond, Va.
    return True


def ia_page(q, page, rows):
    fl = ["identifier", "title", "creator", "date", "publisher", "imagecount", "language"]
    qs = urllib.parse.urlencode([("q", q)] + [("fl[]", f) for f in fl] +
                                [("sort[]", "identifier asc"), ("rows", rows), ("page", page), ("output", "json")])
    return _get_json("https://archive.org/advancedsearch.php?" + qs)["response"]


IA_FRAMES = {  # (query, place filter, year range, pages of 5 to draw; small pages limit clustering of volumes)
    "US_1801_1822": ("mediatype:texts AND collection:americana AND language:(eng OR English)", "us", (1801, 1822), 90),
    "US_1823_1885": ("mediatype:texts AND collection:americana AND language:(eng OR English)", "us", (1823, 1885), 90),
    "VA_1823_1885": ("mediatype:texts AND collection:americana AND publisher:(Richmond OR Lynchburg OR Petersburg OR "
                     "Norfolk OR Alexandria OR Staunton OR Fredericksburg OR Winchester OR Charlottesville OR "
                     "Virginia OR Va)", "va", (1823, 1885), 20),
}
DEEP_LIMIT = 10_000   # archive.org advancedsearch refuses start >= 10,000 ([DEEP_PAGING])
ID_GROUPS = ["0123456789", "ab", "cd", "efg", "hijk", "lm", "nop", "qrs", "tuvwxyz"]  # identifier initials


def ia_strata(q, y0, y1):
    """Strata small enough to page through: one per year, split by the identifier's first character when a year
    has more than 10,000 items. Returns [(query, count)]."""
    out = []
    for y in range(y0, y1 + 1):
        qy = f"{q} AND date:[{y}-01-01 TO {y}-12-31]"
        n = ia_page(qy, 1, 0)["numFound"]
        if n <= DEEP_LIMIT:
            if n:
                out.append((qy, n))
            continue
        for grp in ID_GROUPS:
            qc = f"{qy} AND identifier:(" + " OR ".join(f"{ch}*" for ch in grp) + ")"
            nc = ia_page(qc, 1, 0)["numFound"]
            if nc:
                out.append((qc, min(nc, DEEP_LIMIT)))   # a group above 10,000 is capped (logged in the report)
    return out


def build_samples(n_lva=200, rows=5, suffix=""):
    """suffix '' = first pass (pages of 25, 2026-12-04); '_b' = second pass (pages of 5, new seed). Both passes are
    random page samples of the same strata; estimate() pools them and counts each distinct work once."""
    rng = np.random.default_rng(SEED)
    S = json.loads(SAMPLES.read_text()) if SAMPLES.exists() else {}
    rng_ia = np.random.default_rng(SEED + 1) if suffix else None   # first pass: continues the LVA generator
    # LVA Virginia imprints 1800-1820 (local list)
    rows_lva = [r for r in csv.DictReader(LVA_TSV.open(), delimiter="\t") if 1800 <= int(r["year"]) <= 1820]
    pick = sorted(rng.choice(len(rows_lva), n_lva, replace=False).tolist())
    S["VA_1800_1820"] = {"frame": "Rawson, Index of Virginia Printing (LVA), imprints dated 1800-1820",
                         "frame_size": len(rows_lva),
                         "items": [{"sid": f"LVA{rows_lva[i]['record_id']}", "title": rows_lva[i]["title"],
                                    "short_title": rows_lva[i]["short_title"], "author": "",
                                    "year": int(rows_lva[i]["year"])} for i in pick]}
    for name0, (q, filt, (y0, y1), npages) in IA_FRAMES.items():
        name = name0 + suffix
        if name in S:
            continue
        if not suffix:
            npages, rows = {"VA_1823_1885": 20}.get(name0, 28), 25   # the first pass as run on 2026-12-04
        rng = rng_ia if rng_ia is not None else rng
        sc = OUT_DIR / f"ia_strata_{name0}.json"
        if sc.exists():
            strata = [tuple(x) for x in json.loads(sc.read_text())]
        else:
            strata = ia_strata(q, y0, y1)
            sc.write_text(json.dumps(strata))
        counts = np.array([c for _, c in strata], float)
        draws, items, seen_raw = set(), [], 0
        while len(draws) < npages:
            j = int(rng.choice(len(strata), p=counts / counts.sum()))
            pg = int(rng.integers(0, max(1, math.ceil(counts[j] / rows))))
            draws.add((j, pg))
        for j, pg in sorted(draws):
            for d in ia_page(strata[j][0], pg + 1, rows)["docs"]:
                seen_raw += 1
                pub = d.get("publisher") or ""
                pub = pub if isinstance(pub, str) else "; ".join(pub)
                if (filt == "us" and not is_us(pub)) or (filt == "va" and not is_va(pub)):
                    continue
                cr = d.get("creator") or ""
                cr = cr if isinstance(cr, str) else "; ".join(cr)
                title = d.get("title") or ""
                title = title if isinstance(title, str) else " ".join(title)
                items.append({"sid": "IA:" + d["identifier"], "title": title, "author": cr, "publisher": pub,
                              "year": int(str(d.get("date", "0"))[:4] or 0), "imagecount": d.get("imagecount")})
        S[name] = {"frame": f"Internet Archive advancedsearch: {q}, imprint years {y0}-{y1}; place filter '{filt}'",
                   "frame_numFound": int(counts.sum()), "n_strata": len(strata),
                   "pages_sampled": [[strata[j][0][-40:], pg + 1] for j, pg in sorted(draws)],
                   "rows_per_page": rows, "raw_docs": seen_raw, "items": items,
                   "retrieved": time.strftime("%Y-%m-%d")}
        SAMPLES.write_text(json.dumps(S, indent=1))
        print(f"{name}: numFound {int(counts.sum())} in {len(strata)} strata, {len(items)} kept of {seen_raw}",
              flush=True)
    S["BEST_SELLERS"] = {"frame": "Hackett 1956, Early best sellers (97 titles)",
                         "items": [{"sid": f"H{j + 1:02d}", "title": t, "author": a, "year": y}
                                   for j, (t, a, y) in enumerate(HACKETT)]}
    S["STAPLES"] = {"frame": "categories Hackett excludes; my selection of standard titles",
                    "items": [{"sid": f"S{j + 1:02d}", "title": t, "author": a, "genre": g}
                              for j, (t, a, g) in enumerate(STAPLES)]}
    SAMPLES.write_text(json.dumps(S, indent=1))
    return S


def write_candidates():
    S = json.loads(SAMPLES.read_text())
    M = Matcher(parse_gutindex())
    with CANDS.open("w", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["frame", "sid", "year", "title", "author", "cand_rank", "score", "pg_id", "pg_title", "pg_author",
                    "contain", "author_match"])
        for fr, d in S.items():
            for it in d["items"]:
                cs = M.candidates(it["title"], it.get("author", ""))
                if not cs:
                    w.writerow([fr, it["sid"], it.get("year", ""), it["title"][:200], it.get("author", "")[:80],
                                0, "", "", "", "", "", ""])
                for r, c in enumerate(cs, 1):
                    w.writerow([fr, it["sid"], it.get("year", ""), it["title"][:200], it.get("author", "")[:80], r,
                                round(c[0], 3), c[1], c[2][:120], c[3][:60], c[4], c[5]])


# ============================================================================ published catalog counts
CATALOGUE = {  # as read 2026-12-04; 'derived' = computed from item-number ranges of adjacent volumes
    "evans_1639_1800": {"entries": 39162, "note": "books, pamphlets, periodicals; excludes tickets, circulars, "
                        "blank forms; ghosts and duplicates included",
                        "source": "Harner, Literary Research Guide, https://lib.ecu.edu/catalog/literary-research-guide/ch17s04.html"},
    "bristol_supplement": {"entries_approx": 11200, "note": "Readex numbers 39163-49197 mostly Bristol items",
                           "source": "Harner (as above); https://guides.library.cornell.edu/earlyimprints/americanimprints"},
    "shaw_shoemaker_1801_1819": {"entries": 51960, "note": "22 vols incl. addenda; yearly volumes items 1-50192; "
                                 "based entirely on secondary sources; duplicates and ghosts included",
                                 "source": "Harner ch17s05; https://find.library.upenn.edu/catalog/9978876102303681",
                                 "per_year": {"1801": 1702, "1802": 1905, "1803": 2030, "1804": 2181, "1805": 1967,
                                              "1806": 2133, "1807": 2332, "1808": 2531, "1809": 2511, "1810": 2841,
                                              "1811": 2379, "1812": 3131, "1813": 2962, "1814": 3156, "1815": 2904,
                                              "1816": 3241, "1817": 3087, "1818": 3919, "1819": 3280},
                                 "per_year_source": "item ranges of the yearly volumes (Open Library records; 1806, "
                                                    "1808, 1815, 1819 derived)"},
    "shoemaker_1820_1829": {"1820": 4390, "1821_derived": 3336, "1822": 3790, "1823": 3491, "1829": 4291,
                            "items_1820_1829": 41633, "note": "excludes serials; mostly from secondary sources",
                            "source": "Wikipedia 'Shaw and Shoemaker'; https://openlibrary.org/books/OL48572773M "
                                      "(1822: items 7727-11516)"},
    "american_imprints_1830_1846": {"1832": 6432, "1840": 7198, "1846": 7783,
                                    "note": "Cooper, Bruntjen, Rinderknecht et al.; series suspended after 1846"},
    "sabin": {"entries": 106413, "note": "books about America, not US imprints",
              "source": "https://en.wikipedia.org/wiki/Joseph_Sabin"},
    "aas_naip": {"records_pre1801": ">40,000", "records_1801_1819_microform": "about 37,000",
                 "source": "https://www.americanantiquarian.org/naip (search excerpts; page refused direct reading)"},
    "virginia_rawson_1730_1820": {"imprints": 3367, "parsed": 3366, "dated_1800_1820": 2101,
                                  "source": "Library of Virginia, Index of Virginia Printing (David Rawson), "
                                            "https://www.lva.virginia.gov/collections/virginia-print/imprints/chronological"},
    "publishers_weekly_new_titles": {"1880": 2076, "1890": 4559,
                                     "source": "Tebbel via https://www.encyclopedia.com/history/culture-magazines/literary-marketplace"},
    "hackett_early_best_sellers": {"titles": 97, "criterion": "published before 1895, sold >= 1,000,000 copies; "
                                   "prayer books, hymn books, textbooks excluded",
                                   "source": "Hackett, 60 Years of Best Sellers 1895-1955 (1956), pp. 217-221; "
                                             "Project Gutenberg #79660"},
    "m87_corpora": {"evans_tcp_texts": 4977, "ecco_tcp_texts": 2473, "wright_fiction_titles_1851_1875": 2887,
                    "ia_targeted_files": 81, "source": "results/period_corpora.md"},
    "m86_doi_printings": {"candidate_editions_1776_1822": 39, "candidate_editions_1826_1885": 80,
                          "source": "results/doi_printings.md"},
}


# ============================================================================ estimates
def wilson(k, n, z=1.959964):
    if n == 0:
        return [0.0, 1.0]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [max(0.0, c - h), min(1.0, c + h)]


def work_key(it):
    """One unit per work: volumes, issues and repeat scans of a title count once."""
    sn = sorted(Matcher.surnames(it.get("author", "")))[:1]
    return " ".join(words(re.sub(r"\b(vol|no|v|pt|part)\b.*$", "", it["title"], flags=re.I))[:4] + sn)


def load_adjudication():
    if not ADJ.exists():
        return {}
    return {r["sid"]: r for r in csv.DictReader(ADJ.open(), delimiter="\t")}


EPHEMERA = re.compile(r"\b(broadside|notice|petition|ticket|advertis|circular|will stand|proclamation|handbill|"
                      r"to the (freeholders|public|citizens|voters)|lottery|subscription|prospectus|for sale|"
                      r"to be sold|reward|runaway|card\b|ballot|bill of|address(ed)? to the)", re.I)


def keyable(it, frame):
    """Long enough to key both B3 (needs >= 975 words) and B1 (>= 2,906): IA items with >= 16 page images;
    LVA items unless the title marks ephemera (no pagination in the LVA list); title lists: yes."""
    if frame.startswith("VA_1800"):
        return not EPHEMERA.search(it["title"] + " " + it.get("short_title", ""))
    if it.get("imagecount") is not None:
        try:
            return int(it["imagecount"]) >= 16
        except (TypeError, ValueError):
            return True
    return True


def other_corpora_ids():
    """IA identifiers in the M8.7 manifest (targeted items) and the M8.6 DoI-printing manifest."""
    ids = {}
    for path, tag in ((ROOT / "data/raw/period_corpora.planned_manifest.tsv", "M8.7"),
                      (ROOT / "data/raw/doi_printings.planned_manifest.tsv", "M8.6")):
        if not path.exists():
            continue
        for r in csv.DictReader(path.open(), delimiter="\t"):
            for m in re.finditer(r"archive\.org/(?:download|details)/([^/\s]+)", r.get("url", "")):
                ids[m.group(1)] = tag
    return ids


def estimate():
    S = json.loads(SAMPLES.read_text())
    A = load_adjudication()
    scanned = scanned_ids()
    oc = other_corpora_ids()
    out = {"frames": {}, "unadjudicated": []}
    pooled = {}
    for fr, d in S.items():
        base = re.sub(r"_b$", "", fr)
        if base in pooled:
            pooled[base]["items"] = pooled[base]["items"] + d["items"]
            pooled[base]["frame"] += " + second pass (pages of 5)"
        else:
            pooled[base] = dict(d)
    for fr, d in pooled.items():
        rows = []
        seen = set()
        for it in d["items"]:
            wk = work_key(it) if it["sid"].startswith("IA:") else it["sid"]   # LVA records are distinct imprints
            if wk in seen:
                continue
            seen.add(wk)
            a = A.get(it["sid"])
            if a is None:
                out["unadjudicated"].append(it["sid"])
                continue
            v = a["verdict"].strip()
            ids = [int(x) for x in re.findall(r"\d+", a.get("pg_ids", ""))]
            in_pg = 1.0 if v == "yes" else (0.5 if v == "partial" else 0.0)
            in_scan = in_pg if (in_pg and any(i in scanned for i in ids)) else 0.0
            ia_id = it["sid"][3:] if it["sid"].startswith("IA:") else ""
            other = a.get("other_corpus", "").strip() or oc.get(ia_id, "")
            rows.append({"sid": it["sid"], "keyable": keyable(it, fr), "in_pg": in_pg, "in_scan": in_scan,
                         "other": other, "year": it.get("year"), "genre": a.get("genre", "")})
        if not rows:
            continue
        res = {"frame": d["frame"], "n": len(rows)}
        for sub, R in (("all", rows), ("keyable", [r for r in rows if r["keyable"]])):
            n = len(R)
            k_pg = sum(r["in_pg"] for r in R)
            k_scan = sum(r["in_scan"] for r in R)
            k_any = sum(max(r["in_scan"], 1.0 if r["other"] else 0.0) for r in R)
            k_yes = sum(1 for r in R if r["in_scan"] == 1.0)
            k_part = sum(1 for r in R if r["in_scan"] == 0.5)
            res[sub] = {"n": n, "in_gutenberg": k_pg, "in_scan": k_scan, "in_scan_or_m86_m87": k_any,
                        "scan_whole_work": k_yes, "scan_partial": k_part,
                        "share_scan_bounds": [k_yes / n if n else None, (k_yes + k_part) / n if n else None],
                        "wilson95_lower_of_yes_upper_of_yes_plus_partial": [wilson(k_yes, n)[0],
                                                                             wilson(k_yes + k_part, n)[1]],
                        "share_scan": k_scan / n if n else None,
                        "share_scan_wilson95": wilson(round(k_scan), n),
                        "share_scan_or_other_wilson95": wilson(round(k_any), n),
                        "share_gutenberg_wilson95": wilson(round(k_pg), n)}
        g = Counter(r["genre"] for r in rows if r["genre"])
        res["genres"] = dict(g)
        res["by_genre_scan"] = {k: {"n": v, "in_scan": sum(r["in_scan"] for r in rows if r["genre"] == k)}
                                for k, v in g.items()}
        if fr == "BEST_SELLERS":
            for lab, (y0, y1) in (("<=1822", (0, 1822)), ("1823-1885", (1823, 1885)), ("1886-1894", (1886, 1894))):
                R = [r for r in rows if y0 <= (r["year"] or 0) <= y1]
                k = sum(r["in_scan"] for r in R)
                res[lab] = {"n": len(R), "in_scan": k, "wilson95": wilson(round(k), len(R))}
        out["frames"][fr] = res
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "estimate"
    if cmd == "samples":
        build_samples(suffix=sys.argv[2] if len(sys.argv) > 2 else "")
    elif cmd == "candidates":
        write_candidates()
    elif cmd == "estimate":
        d = json.loads(OUT_JSON.read_text()) if OUT_JSON.exists() else {}
        d["estimate"] = estimate()
        d["catalogue_counts"] = CATALOGUE
        d["updated"] = time.strftime("%Y-%m-%d")
        OUT_JSON.write_text(json.dumps(d, indent=1))
        print(json.dumps({k: v.get("keyable") for k, v in d["estimate"]["frames"].items()}, indent=1))
