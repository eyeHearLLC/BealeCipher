"""M8.70 (H288), phase 1: further keyed edition pairs for 1800-1849. Metadata and API requests only; no work text is
downloaded. A candidate pair is a dated 1800-1849 printing proofread on Wikisource (Index/Page namespaces, made from
page scans) against a second keying already held in the Gutenberg collection.

Commands: search (Index-namespace title search), pages (page counts, wikitext lengths and proofread quality per scan,
by the API), gutmatch (offline: held Gutenberg copies by author and title), manifest, report.
Politeness: one host at a time, at least GAP seconds between requests, generic User-Agent, TLS verification on.
"""
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import edition_drift as ed  # noqa: E402

OUT = ROOT / "data/derived/pairs_phase3"
OUT.mkdir(parents=True, exist_ok=True)
UA = "beale-research-bot/1.0 (metadata and HEAD requests only)"
WS_API = "https://en.wikisource.org/w/api.php"
GAP = 6.0
_last = {}


def jdump(obj, path):
    Path(path).write_text(json.dumps(obj, indent=1, ensure_ascii=False))


def log(msg):
    line = f"{ed.now()} {msg}"
    print(line, flush=True)
    with open(OUT / "run.log", "a") as fh:
        fh.write(line + "\n")


def get_json(url, tries=4):
    host = urllib.parse.urlsplit(url).netloc
    for k in range(tries):
        wait = GAP - (time.time() - _last.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        _last[host] = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:  # 429 and resets: back off, retry
            log(f"retry {k + 1} {url[:100]} {e}")
            time.sleep(30 * (k + 1))
    return None


def api(params):
    return get_json(f"{WS_API}?{urllib.parse.urlencode(params)}")


# (author, search words for Index titles). Works first printed 1800-1849 (or reprinted then) with likely Gutenberg copies.
WORKS = [
    ("Dickens", "Oliver Twist"), ("Dickens", "Nicholas Nickleby"), ("Dickens", "Old Curiosity Shop"), ("Dickens", "Christmas Carol"),
    ("Dickens", "Pickwick"), ("Dickens", "Barnaby Rudge"), ("Dickens", "Martin Chuzzlewit"), ("Dickens", "Dombey"),
    ("Dickens", "American Notes"), ("Dickens", "Pictures from Italy"), ("Dickens", "Sketches by Boz"), ("Dickens", "The Chimes"),
    ("Bronte", "Jane Eyre"), ("Bronte", "Wuthering Heights"), ("Bronte", "Agnes Grey"), ("Bronte", "Tenant of Wildfell Hall"),
    ("Bronte", "Shirley"), ("Thackeray", "Vanity Fair"), ("Thackeray", "Barry Lyndon"), ("Thackeray", "Book of Snobs"),
    ("Poe", "Tales of the Grotesque and Arabesque"), ("Poe", "Narrative of Arthur Gordon Pym"), ("Poe", "The Raven and Other Poems"),
    ("Poe", "Tales"), ("Hawthorne", "Twice-Told Tales"), ("Hawthorne", "Mosses from an Old Manse"), ("Melville", "Typee"),
    ("Melville", "Omoo"), ("Melville", "Mardi"), ("Emerson", "Essays"), ("Emerson", "Nature"), ("Emerson", "Poems"),
    ("Thoreau", "A Week on the Concord and Merrimack Rivers"), ("Longfellow", "Evangeline"), ("Longfellow", "Hyperion"),
    ("Longfellow", "Voices of the Night"), ("Tennyson", "Poems"), ("Tennyson", "The Princess"), ("Browning", "Pippa Passes"),
    ("Browning", "Poems"), ("Darwin", "Journal of Researches Beagle"), ("Macaulay", "Lays of Ancient Rome"),
    ("Carlyle", "Sartor Resartus"), ("Carlyle", "The French Revolution"), ("Carlyle", "Heroes and Hero-Worship"),
    ("Carlyle", "Past and Present"), ("Marx", "Manifesto of the Communist Party"), ("Mill", "Principles of Political Economy"),
    ("Cooper", "The Deerslayer"), ("Cooper", "The Pathfinder"), ("Cooper", "The Pilot"), ("Cooper", "The Spy"),
    ("Cooper", "The Prairie"), ("Cooper", "The Red Rover"), ("Irving", "The Sketch Book"), ("Irving", "The Alhambra"),
    ("Irving", "Tales of a Traveller"), ("Irving", "Bracebridge Hall"), ("Irving", "Knickerbocker History of New York"),
    ("Dana", "Two Years Before the Mast"), ("Lear", "Book of Nonsense"), ("Andersen", "Fairy Tales"),
    ("Grimm", "Household Stories"), ("Bulwer", "Last Days of Pompeii"), ("Bulwer", "Pelham"), ("Disraeli", "Sybil"),
    ("Disraeli", "Coningsby"), ("Gaskell", "Mary Barton"), ("Marryat", "Mr. Midshipman Easy"), ("Marryat", "Peter Simple"),
    ("Scott", "Guy Mannering"), ("Scott", "Rob Roy"), ("Scott", "Kenilworth"), ("Scott", "The Antiquary"),
    ("Scott", "Heart of Mid-Lothian"), ("Scott", "Bride of Lammermoor"), ("Scott", "Waverley"), ("Scott", "Redgauntlet"),
    ("Scott", "The Abbot"), ("Scott", "The Talisman"), ("Scott", "Quentin Durward"), ("Scott", "Marmion"),
    ("Scott", "Rokeby"), ("Edgeworth", "Belinda"), ("Edgeworth", "Ormond"), ("Edgeworth", "Castle Rackrent"),
    ("Galt", "Annals of the Parish"), ("Galt", "The Entail"), ("Hazlitt", "Spirit of the Age"), ("Hazlitt", "Lectures on the English Poets"),
    ("Lamb", "Essays of Elia"), ("Keats", "Poems"), ("Keats", "Endymion"), ("Shelley", "Prometheus Unbound"),
    ("Shelley", "Frankenstein"), ("Byron", "Don Juan"), ("Byron", "Childe Harold"), ("Wordsworth", "The Excursion"),
    ("Coleridge", "Biographia Literaria"), ("Coleridge", "Christabel"), ("Southey", "Life of Nelson"),
    ("Sedgwick", "Hope Leslie"), ("Simms", "The Yemassee"), ("Kennedy", "Swallow Barn"), ("Child", "Hobomok"),
    ("Hemans", "Records of Woman"), ("Wyss", "Swiss Family Robinson"), ("Martineau", "Society in America"),
    ("Trollope", "Domestic Manners of the Americans"), ("Cobbett", "Rural Rides"), ("Cobbett", "Advice to Young Men"),
    ("Tocqueville", "Democracy in America"), ("Douglass", "Narrative"), ("Prescott", "Conquest of Mexico"),
    ("Parkman", "The Oregon Trail"), ("Stephens", "Incidents of Travel"), ("Whittier", "Poems"), ("Bryant", "Poems"),
    ("Holmes", "Poems"), ("Lowell", "A Fable for Critics"), ("Kingsley", "Yeast"), ("Lever", "Harry Lorrequer"),
    ("Lover", "Handy Andy"), ("Carleton", "Traits and Stories of the Irish Peasantry"), ("Hood", "Poems"),
    ("Clare", "The Shepherd's Calendar"), ("Crabbe", "Tales"), ("Moore", "Irish Melodies"), ("Peacock", "Crotchet Castle"),
    ("Peacock", "Maid Marian"), ("Austen", "Persuasion"), ("Barham", "Ingoldsby Legends"), ("Lytton", "Eugene Aram"),
    ("Ainsworth", "Rookwood"), ("James", "Richelieu"), ("Smith", "Book of Mormon"), ("Pellico", "My Imprisonments"),
]


WORKS2 = [
    ("Scott", "Heart of Midlothian"), ("Scott", "The Black Dwarf"), ("Scott", "Legend of Montrose"), ("Scott", "Woodstock"),
    ("Scott", "The Pirate"), ("Scott", "Fortunes of Nigel"), ("Scott", "Peveril of the Peak"), ("Scott", "St. Ronan's Well"),
    ("Scott", "The Monastery"), ("Scott", "The Betrothed"), ("Scott", "Anne of Geierstein"), ("Scott", "Lay of the Last Minstrel"),
    ("Scott", "Tales of a Grandfather"), ("Cooper", "Home as Found"), ("Cooper", "The Water-Witch"), ("Cooper", "The Bravo"),
    ("Lytton", "Pelham"), ("Lytton", "Rienzi"), ("Lytton", "Last of the Barons"), ("Lytton", "Paul Clifford"),
    ("Marryat", "Jacob Faithful"), ("Hawthorne", "The Scarlet Letter"), ("Lamb", "Elia 1823"), ("De Quincey", "Confessions"),
    ("Galt", "The Provost"), ("Mary Shelley", "Valperga"), ("Hogg", "Queen's Wake"), ("Jerrold", "Story of a Feather"),
    ("Hood", "Whims and Oddities"), ("Smith", "Rejected Addresses"), ("Surtees", "Jorrocks"), ("Ainsworth", "Jack Sheppard"),
    ("Ainsworth", "The Tower of London"), ("Dickens", "Master Humphrey's Clock"), ("Dickens", "Hard Times"),
    ("Dickens", "Cricket on the Hearth"), ("Dickens", "Battle of Life"), ("Trollope", "The Warden"), ("Kingsley", "Alton Locke"),
    ("Brontë", "Poems 1846"), ("Thoreau", "Walden"), ("Poe", "Eureka"), ("Melville", "White-Jacket"), ("Irving", "Astoria"),
    ("Irving", "Life of Columbus"), ("Prescott", "Ferdinand and Isabella"), ("Bancroft", "History of the United States"),
    ("Lyell", "Principles of Geology"), ("Faraday", "Chemical History of a Candle"), ("Babbage", "Economy of Machinery"),
    ("Malthus", "Essay on Population 1803"), ("Bentham", "Principles of Morals and Legislation"), ("Coleridge", "Aids to Reflection"),
    ("Southey", "Life of Wesley"), ("Hallam", "Constitutional History"), ("Lockhart", "Life of Scott"), ("Pückler", "Tour in England"),
]


def cmd_search(args):
    """Index namespace (106) search per work; keeps title, size. 1 request per work."""
    f = OUT / "ws_index_search.json"
    res = json.loads(f.read_text()) if f.exists() else {}
    for au, ti in (WORKS2 if args and args[0] == "2" else WORKS):
        key = f"{au}|{ti}"
        if key in res:
            continue
        d = api({"action": "query", "list": "search", "srsearch": f"{ti} {au}", "srnamespace": 106, "srlimit": 15,
                 "srprop": "size", "format": "json"})
        if d is None:
            continue
        res[key] = [x["title"] for x in d.get("query", {}).get("search", [])]
        jdump(res, f)
        log(f"{key}: {len(res[key])} index hits")
    log(f"{len(res)} works searched")


def sum_pages(index_title):
    """Index:<name> -> dict(n, bytes, q: counts by quality), API metadata only (info|proofread), 500 per request."""
    name = index_title.split(":", 1)[1] if index_title.startswith("Index:") else index_title
    n, total, cont, q = 0, 0, {}, {}
    nreq = 0
    while True:
        d = api({"action": "query", "generator": "allpages", "gapprefix": name + "/", "gapnamespace": 104, "gaplimit": 500,
                 "prop": "info|proofread", "format": "json", **cont})
        nreq += 1
        if d is None:
            return None
        for p_ in d.get("query", {}).get("pages", {}).values():
            n += 1
            total += p_.get("length", 0)
            lv = str((p_.get("proofread") or {}).get("quality", "?"))
            q[lv] = q.get(lv, 0) + 1
        if "continue" in d:
            cont = d["continue"]
        else:
            return {"n": n, "bytes": total, "quality": q, "requests": nreq}


def cmd_pages(args):
    """pages <file with one Index title per line>: per scan page counts, lengths and quality."""
    names = [ln.strip() for ln in Path(args[0]).read_text().splitlines() if ln.strip() and not ln.startswith("#")]
    f = OUT / "ws_pages.json"
    res = json.loads(f.read_text()) if f.exists() else {}
    for nm in names:
        if nm in res:
            continue
        r = sum_pages(nm)
        if r is None:
            continue
        res[nm] = r
        jdump(res, f)
        log(f"{nm}: {r['n']} pages, {r['bytes']} bytes, quality {r['quality']}")
    log(f"{len(res)} scans measured")


# ----------------------------------------------------------------------------------------------- manifest
# id, work, printing year, class, [Index titles], [held Gutenberg ids], relation / caution (read from the held Gutenberg
# opening and the scan's Index page, 2026-12-08). Class: primary; moderate (the held copy is a larger collection than the
# period text, or the scan is partly transcribed; containment to be checked at alignment); suspect (the Gutenberg copy may
# transcribe the same printing: two keyings of one edition, a floor on drift, kept as its own row as in M8.68).
PAIRS = [
    ("R01", "Oliver Twist, by Charles Dickens", 1838, "primary", ["Oliver Twist (1838) vol. 1.djvu", "Oliver Twist (1838) vol. 2.djvu", "Oliver Twist (1838) vol. 3.djvu"], [730, 56586, 79042],
     "first edition 1838 against Gutenberg 730 (a later edition); Gutenberg 47529-47531 transcribe the 1839 second edition and are left out as nearer the same printing"),
    ("R02", "Nicholas Nickleby, by Charles Dickens", 1839, "primary", ["Nicholas Nickleby.djvu"], [967], "1839 printing (one scan, 732 pages) against Gutenberg 967 (edition not stated)"),
    ("R03", "Martin Chuzzlewit, by Charles Dickens", 1844, "primary", ["Martin Chuzzlewit.djvu"], [968], "1844 printing (one scan, 731 pages) against Gutenberg 968 (edition not stated)"),
    ("R04", "Pictures from Italy, by Charles Dickens", 1846, "primary", ["Pictures From Italy.djvu"], [650], "1846 printing against Gutenberg 650 (transcribed from a 1913 Chapman and Hall edition)"),
    ("R05", "Vanity Fair, by William Makepeace Thackeray", 1848, "primary", ["Vanity Fair 1848.djvu"], [599], "1848 printing against Gutenberg 599 (edition not stated)"),
    ("R06", "Jane Eyre, by Charlotte Bronte", 1847, "primary", ["Jane Eyre (1st edition), Volume 1.djvu", "Jane Eyre (1st edition), Volume 2.djvu", "Jane Eyre (1st edition), Volume 3.djvu"], [1260],
     "first edition 1847 against Gutenberg 1260 (an 1897 illustrated edition)"),
    ("R07", "Wuthering Heights, by Emily Bronte", 1847, "primary", ["Wuthering Heights and Agnes Grey (1st edition), Volume 1 (Wuthering Heights, Volume 1).djvu", "Wuthering Heights and Agnes Grey (1st edition), Volume 2 (Wuthering Heights, Volume 2).djvu"], [768],
     "first edition 1847, volumes 1-2 of the joint scan, against Gutenberg 768 (edition not stated)"),
    ("R08", "Shirley, by Charlotte Bronte", 1849, "primary", ["Shirley (1849 Volume 1).djvu", "Shirley (1849 Volume 2).djvu", "Shirley (1849 Volume 3).djvu"], [30486], "first edition 1849 against Gutenberg 30486 (illustrated, edition not stated)"),
    ("R09", "Twice-Told Tales, by Nathaniel Hawthorne", 1837, "primary", ["Twice-Told Tales.djvu"], [508], "1837 first collection (shorter) against Gutenberg 508 (a later, larger collection)"),
    ("R10", "A Week on the Concord and Merrimack Rivers, by Henry David Thoreau", 1849, "primary", ["A Week on the Concord and Merrimack Rivers.djvu"], [4232], "first edition 1849 against Gutenberg 4232 (edition not stated)"),
    ("R11", "Guy Mannering, by Walter Scott", 1815, "primary", ["Guy Mannering Vol 1.djvu", "Guy Mannering Vol 2.djvu", "Guy Mannering Vol 3.djvu"], [2590, 5355, 5999], "first edition 1815 against three Gutenberg copies (later editions)"),
    ("R12", "Kenilworth, by Walter Scott", 1821, "primary", ["Kenilworth, vol. 1 (Edinburgh, 1821).djvu", "Kenilworth, vol. 2 (Edinburgh, 1821).djvu", "Kenilworth, vol. 3 (Edinburgh, 1821).djvu"], [1606],
     "first edition 1821; volume 3 is only partly transcribed (125 pages), so the period text stops early and the aligned share counts the part that exists"),
    ("R13", "Eugene Aram, by Edward Bulwer-Lytton", 1832, "primary", ["Eugene Aram vol 1 - Lytton (1832).djvu", "Eugene Aram vol 2 - Lytton (1832).djvu", "Eugene Aram vol 3 - Lytton (1832).djvu"], [7614], "first edition 1832 against Gutenberg 7614 (edition not stated)"),
    ("R14", "Paul Clifford, by Edward Bulwer-Lytton", 1830, "primary", ["Paul Clifford Vol 1.djvu", "Paul Clifford Vol 2.djvu", "Paul Clifford Vol 3.djvu"], [7735], "first edition 1830 against Gutenberg 7735, which carries the preface of the 1840 edition"),
    ("R15", "Crotchet Castle, by Thomas Love Peacock", 1831, "primary", ["Crotchet Castle - Peacock (1831).djvu"], [2075], "first edition 1831 against Gutenberg 2075 (transcribed from a 1887 Cassell edition)"),
    ("R16", "Maid Marian, by Thomas Love Peacock", 1822, "primary", ["Maid Marian - Peacock (1822).djvu"], [966], "first edition 1822 against Gutenberg 966 (edition not stated)"),
    ("R17", "The Spirit of the Age, by William Hazlitt", 1825, "primary", ["The Spirit of the Age.djvu"], [11068], "first edition 1825 against Gutenberg 11068 (edition not stated)"),
    ("R18", "Democracy in America, by Alexis de Tocqueville (Reeve translation)", 1835, "primary", ["Democracy in America (Reeve, v. 1).djvu", "Democracy in America (Reeve, v. 2).djvu"], [815, 816],
     "volume 1 (1835) and volume 2 (1840) of Reeve's translation against Gutenberg 815-816 (815 opens with the 1835 title; the text's edition is not stated)"),
    ("R19", "On the Economy of Machinery and Manufactures, by Charles Babbage", 1846, "primary", ["On the economy of machinery and manufactures - Babbage - 1846.djvu"], [4238], "1846 printing against Gutenberg 4238 (edition not stated)"),
    ("R20", "Sketches by Boz, by Charles Dickens", 1836, "moderate", ["Sketches by Boz - Dickens (Volume 1, 1836).djvu", "Sketches by Boz - Dickens (Volume 2, 1836).djvu"], [882],
     "first series, volumes 1-2 of 1836 (volume 2 only partly transcribed, 165 pages) against Gutenberg 882, which also holds the second series: only the first series should align"),
    ("R21", "Essays, by Ralph Waldo Emerson (first series)", 1841, "moderate", ["Essays (1841).djvu"], [2944], "first series 1841 against Gutenberg 2944 (edition not stated; 74,419 words against about 37,000 in the scan)"),
    ("R22", "Poems, by Ralph Waldo Emerson", 1847, "moderate", ["Poems, Emerson, 1847.djvu"], [12843], "first edition 1847 against Gutenberg 12843, a household edition with later poems added; the alignment may fall short of 20,000 words"),
    ("R23", "The Bride of Lammermoor, by Walter Scott", 1819, "moderate", ["Scott - Tales of my Landlord - 3rd series, vol. 1 - 1819.djvu", "Scott - Tales of my Landlord - 3rd series, vol. 2 - 1819.djvu"], [471],
     "Tales of my Landlord, third series, volumes 1-2 of 1819, taken to hold the Bride (to be confirmed at alignment), against Gutenberg 471 (a later edition with introduction)"),
    ("R24", "A Christmas Carol, by Charles Dickens", 1843, "suspect", ["Christmascarol1843.djvu"], [46, 19337, 24022, 30368], "1843 first edition; Gutenberg 46 opens with the 1843 preface and may transcribe the same printing"),
    ("R25", "Agnes Grey, by Anne Bronte", 1847, "suspect", ["Wuthering Heights and Agnes Grey (1st edition), Volume 3 (Agnes Grey).djvu"], [767], "first edition 1847 (volume 3 of the joint scan); Gutenberg 767 gives the 1847 Newby title page and may transcribe the same printing"),
    ("R26", "Valperga, by Mary Shelley", 1823, "suspect", ["Valperga (1823) Shelley Vol 1.djvu", "Valperga (1823) Shelley Vol 2.djvu", "Valperga (1823) Shelley Vol 3.djvu"], [63337, 63338, 63339], "first edition 1823; the Gutenberg volumes give the 1823 title page, from Internet Archive images: probably the same printing"),
]


def _url(index_title):
    return "https://en.wikisource.org/wiki/" + urllib.parse.quote("Index:" + index_title.replace(" ", "_"), safe=":/(),.-_'")


def cmd_manifest(args):
    pages = json.loads((OUT / "ws_pages.json").read_text())
    gut = {int(ln.split("\t")[0]): (int(ln.split("\t")[1]), ln.split("\t")[2]) for ln in (OUT / "gut_20k.tsv").read_text().splitlines()}
    hdr = ["id", "title", "year", "class", "source_site", "source_urls", "scan_pages_n", "scan_pages_proofread_share", "exact_size_bytes", "size_source",
           "est_response_bytes", "n_api_requests", "gutenberg_ids_held", "gutenberg_words", "license", "notes"]
    rows, tot, totr, totreq, totp = [], 0, 0, 0, 0
    for pid, work, yr, cls, idx, gids, note in PAIRS:
        n = b = hi = 0
        for t in idx:
            r = pages["Index:" + t]
            n += r["n"]
            b += r["bytes"]
            hi += r["quality"].get("3", 0) + r["quality"].get("4", 0)
        resp = round(b * 19544675 / 14114825)
        req = -(-n // 50)
        tot, totr, totreq, totp = tot + b, totr + resp, totreq + req, totp + n
        gw = sum(gut[g][0] for g in gids if g in gut)
        rows.append([pid, work, yr, cls, "en.wikisource.org", " ".join(_url(t) for t in idx), n, f"{hi / n:.3f}", b,
                     "MediaWiki API prop=info length summed over the Page: pages of the named Index pages, 2026-12-08 (wikitext bytes)", resp, req,
                     ",".join(map(str, gids)), gw,
                     "transcriptions CC BY-SA 4.0 (Wikisource); the printed books are public domain", note])
    out = ROOT / "data/raw/pairs_phase3.planned_manifest.tsv"
    out.write_text("\n".join("\t".join(map(str, r)) for r in [hdr] + rows) + "\n")
    s = {"pairs": len(rows), "pages": totp, "exact_size_bytes": tot, "est_response_bytes": totr, "n_api_requests": totreq,
         "by_class": {c: sum(1 for r in rows if r[3] == c) for c in ("primary", "moderate", "suspect")},
         "per_pair": [{"id": r[0], "title": r[1], "year": r[2], "class": r[3], "pages": r[6], "bytes": r[8], "est_response_bytes": r[10]} for r in rows]}
    jdump(s, OUT / "manifest_totals.json")
    print(json.dumps({k: v for k, v in s.items() if k != "per_pair"}))
    for r in rows:
        print(r[0], r[1][:48], r[2], r[3], r[6], r[7], r[8], r[10])


if __name__ == "__main__":
    cmds = {"search": cmd_search, "pages": cmd_pages, "manifest": cmd_manifest}
    cmds[sys.argv[1]](sys.argv[2:])
