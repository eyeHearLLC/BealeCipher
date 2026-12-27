"""M8.32 phase 1: bookseller and book advertisements in the Virginia papers (1816-01 to 1822-04),
a deduplicated title list, and a download manifest for the texts the project does not hold.

No downloads. The only network traffic is Internet Archive / Biodiversity Heritage Library metadata
and HEAD requests (at least 1 s apart per host, generic User-Agent, TLS verification on).

Steps (run in order; each writes under data/derived/bookseller_keys/):
    .venv/bin/python -I beale/m832_bookseller_keys.py extract     # ads.jsonl from the issue OCR texts
    .venv/bin/python -I beale/m832_bookseller_keys.py sample      # the 30-issue recall sample (read by hand)
    .venv/bin/python -I beale/m832_bookseller_keys.py titles      # match the curated title list to the ads
    .venv/bin/python -I beale/m832_bookseller_keys.py resolve     # IA / BHL metadata lookups (network)
    .venv/bin/python -I beale/m832_bookseller_keys.py manifest    # planned manifest + results json

The issue texts (data/derived/newspapers/text/<lccn>/<date>_ed-N.txt) were written by
beale/newspapers_ocr.py from Chronicling America ALTO: pages are separated by '\\n\\f\\n' (in
sequence order) and ALTO text blocks by a blank line. Run with -I: the texts are downloaded data.
"""
import argparse
import hashlib
import json
import random
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DER = ROOT / "data/derived/bookseller_keys"
TEXT_DIR = ROOT / "data/derived/newspapers/text"
ALTO_DIR = ROOT / "data/raw/newspapers/alto"
ADS = DER / "ads.jsonl"
D0, D1 = "1816-01-01", "1822-04-30"

TITLES = {"sn83026162": "Herald of the Valley (Fincastle)", "sn83026170": "Alexandria Gazette & Daily Advertiser",
          "sn84038753": "The Alexandrian", "sn85025001": "Alexandria Gazette & Advertiser",
          "sn85025006": "Phenix Gazette (Alexandria)", "sn85025230": "Central Gazette (Charlottesville)",
          "sn85027015": "The Virginian (Lynchburg)", "sn84024014": "Alexandria Gazette, Commercial and Political",
          "sn84024710": "Virginia Argus (Richmond)", "sn84024735": "Richmond Enquirer",
          "sn84024736": "The Enquirer (Richmond)", "sn86071520": "The Alexandria Gazette (1822)",
          "sn86071587": "Fincastle Mirror", "sn85025815": "Norfolk Gazette and Publick Ledger",
          "sn84024627": "Winchester Republican", "sn84037834": "Harpers-Ferry Free Press",
          "sn84025997": "Winchester Gazette", "sn84024505": "Intelligencer & Petersburg Commercial Advertiser",
          "sn84024513": "The Alexandria Herald", "sn83045110": "Constitutional Whig (Richmond)"}

# ------------------------------------------------------------------------------------------ cues
# Cue rule v2 (revised 2026-12-05 after reading the development sample, seed 832; its recall is
# measured on a fresh sample, seed 833). v1 asked for a strong cue plus three book words and missed
# short notices ("New Books. For sale at the commission bookstore of R. Gray. A new work on Farriery;
# 1 vol. octavo"), because whole OCR columns are one ALTO block and three book words rarely fell in.
# The brief's cue list ("books", "for sale", "just received", "bookstore", "Cottom", "Ward",
# "Digges", "Mead", "Lynchburg", "Richmond") is kept; the generic words count only together with
# book words, and the booksellers found while reading are added.
STRONG_A = [   # enough on its own
    ("bookstore", r"book[\s\-]{0,2}stor[ea]|book[\s\-]{0,2}sel+ers?\b|book[\s\-]{0,2}binder|book\s*(and|&)\s*stationa?ry\s+store"),
    ("new_books", r"new\s+books|books\s*[,.]?\s*just\s+rec|just\s+published|lately\s+published|new\s+publications?|"
                  r"this\s+day\s+(is\s+)?published|new\s+works?\b"),
    ("proposals", r"proposals\s+for\s+(publishing|printing)|(publishing|printing)\s+by\s+subscription|"
                  r"subscribers?\s+to\s+(the\s+)?(above\s+)?work"),
    ("library", r"circulating\s+library|list\s+of\s+books|added\s+to\s+the\s+\w+\s+library"),
    ("copyright", r"title\s+of\s+a\s+book"),
    ("school_books", r"school\s*-?\s*books|almanacs?\s+for\s+18|stock\s+of\s+books|books\s*(and|&)\s*stationa?ry|"
                     r"new\s+edition|periodical\s+(publication|work)|for\s+publishing\b"),
]
STRONG_B = [   # needs at least one book word
    ("bookseller_name", r"\b(Cottom|COTTOM|Fitzwhyl+son+|FITZWHYL+SON+|Pollard|POLLARD|Digges|DIGGES|Mayo'?s|MAYO'?S|"
                        r"Milligan|MILLIGAN|J\.\s*H\.\s*Nash|Warrock|WARROCK|R(obert|OBERT|\.)\s+G(ray|RAY)|"
                        r"John\s+A\.\s*Stewart|JOHN\s+A\.\s*STEWART|Kennedy\s*(&|and|A)\s*Son|KENNEDY\s*(&|AND|A)\s*SON|"
                        r"Davis\s*(&|and)\s*Force|Shepherd\s*&\s*Pollard|Ward\b|WARD\b|Mead\b|MEAD\b)"),
    ("trade_words", r"almanacs?\b|stationers?\b|will\s+be\s+published|in\s+the\s+press\b|\bbooks\b"),
    ("just_received", r"\bjust\s+received\b"),
]
STRONG_A_RE = [(k, re.compile(p, re.I)) for k, p in STRONG_A]
STRONG_B_RE = [(k, re.compile(p, 0 if k == "bookseller_name" else re.I)) for k, p in STRONG_B]
GENERIC = re.compile(r"\bbooks\b|for\s+sale|just\s+received|\bLynchburg\b|\bRichmond\b|\bWard\b|\bMead\b", re.I)
VOCAB = [r"\bvols?\b", r"\bvolumes?\b", r"\beditions?\b", r"\b(8|12|18|24|32)\s*mo\b|\boctavo\b|\bduodecimo\b|\bquarto\b",
         r"\bboards\b", r"\bcalf\b|\bgilt\b|\bhalf\s+bound\b", r"\bby\s+the\s+author\s+of\b", r"\bhistory\s+of\b",
         r"\blife\s+of\b", r"\bmemoirs?\b", r"\btreatise\b", r"\bpoems?\b", r"\bsermons?\b", r"\bessays?\b", r"\bnovels?\b",
         r"\btales?\b", r"\bdictionar(y|ies)\b", r"\bgrammars?\b", r"\btravels\b", r"\breview\b", r"\bmagazine\b",
         r"\bengravings\b|\bplates\b", r"\bauthor\b", r"\bsketches\b", r"\bromance\b", r"\bbiography\b",
         r"\bgazetteer\b", r"\bbibles?\b", r"\bhymns?\b", r"\bspelling\b", r"\breports\b", r"\bdiscourses?\b",
         r"\bcyclop(a|ae|e)dia\b", r"\bnarrative\b", r"\bletters\s+(from|on|of|to)\b"]
VOCAB_RE = [re.compile(p, re.I) for p in VOCAB]
SALE = re.compile(r"for\s+sale|received|published|subscri|price|this\s+day", re.I)
NOT_BOOK = re.compile(r"book\s+muslins?|pocket\s*-?\s*books?|account\s+books?|blank\s+books?|on\s+(his|their|my|our)\s+books|"
                      r"books\s+(of|for)\s+(subscription|receiving)", re.I)
RULE_VERSION = "v2"


def cue_profile(text):
    text = NOT_BOOK.sub(" ", text)
    strong = [k for k, r in STRONG_A_RE if r.search(text)]
    weak = [k for k, r in STRONG_B_RE if r.search(text)]
    vocab = sum(1 for r in VOCAB_RE if r.search(text))
    generic = len({m.group(0).lower() for m in GENERIC.finditer(text)})
    return strong, weak, vocab, generic


def is_ad(text):
    """Cue rule v2: a book-trade phrase; or a bookseller's name with a book word; or a trade word
    with two book words ("just received" with three); or four book words with a sale word."""
    strong, weak, vocab, generic = cue_profile(text)
    if strong:
        return True
    if "bookseller_name" in weak and vocab >= 1:
        return True
    if "trade_words" in weak and vocab >= 2:
        return True
    if "just_received" in weak and vocab >= 3:
        return True
    return vocab >= 4 and bool(SALE.search(text))


def trim_unit(text, max_words=350):
    """A long ALTO block is usually a whole column of notices: keep the lines from a little before the
    first cue line to a little after the last."""
    if len(text.split()) <= max_words:
        return text
    lines = text.split("\n")
    cue = [i for i, ln in enumerate(lines)
           if any(r.search(ln) for _, r in STRONG_A_RE + STRONG_B_RE) or any(r.search(ln) for r in VOCAB_RE)]
    if not cue:
        return text
    return "\n".join(lines[max(0, cue[0] - 4): min(len(lines), cue[-1] + 12)])


def in_range(stem):
    return D0 <= stem[:10] <= D1


def issue_files():
    out = []
    for d in sorted(TEXT_DIR.iterdir()):
        if d.name not in TITLES:
            continue
        out += [f for f in sorted(d.glob("*.txt")) if in_range(f.stem)]
    return out


def page_seqs(lccn, stem):
    """Sequence numbers of the pages in an issue text, in the order they were joined."""
    seqs = []
    for p in ALTO_DIR.joinpath(lccn).glob(f"{stem}_seq-*.xml.gz"):
        seqs.append(int(p.name.split("_seq-")[1].split(".")[0]))
    return sorted(seqs)


def issue_blocks(f):
    """[(page_seq, block_index_on_page, text)] for one issue."""
    pages = f.read_text(errors="replace").split("\n\f\n")
    seqs = page_seqs(f.parent.name, f.stem)
    if len(seqs) != len(pages):
        seqs = list(range(1, len(pages) + 1))      # fall back to the page's position
    out = []
    for seq, pg in zip(seqs, pages):
        for j, b in enumerate(x for x in re.split(r"\n\s*\n", pg) if x.strip()):
            out.append((seq, j, b))
    return out


def find_ads(blocks):
    """Indices of ad blocks; an ad block is extended into following blocks on the same page that
    continue the list (two or more book-vocabulary cues, no strong cue of their own)."""
    hits, i = [], 0
    while i < len(blocks):
        seq, j, b = blocks[i]
        if is_ad(b):
            k = i + 1
            while (k < len(blocks) and blocks[k][0] == seq and k - i < 4 and cue_profile(blocks[k][2])[2] >= 2
                   and not is_ad(blocks[k][2])):
                k += 1
            hits.append((i, k))
            i = k
        else:
            i += 1
    return hits


def norm(s):
    return re.sub(r"[^a-z ]+", " ", s.lower())


def cmd_extract(args):
    DER.mkdir(parents=True, exist_ok=True)
    files = issue_files()
    n_issues = Counter()
    rows = []
    for f in files:
        lccn = f.parent.name
        n_issues[lccn] += 1
        blocks = issue_blocks(f)
        for i, k in find_ads(blocks):
            text = "\n\n".join(trim_unit(b[2]) for b in blocks[i:k])
            strong, weak, vocab, generic = cue_profile(text)
            rows.append({"ad": None, "lccn": lccn, "paper": TITLES[lccn], "issue": f.stem, "date": f.stem[:10],
                         "page_seq": blocks[i][0], "block": blocks[i][1], "n_blocks": k - i,
                         "rule": RULE_VERSION, "cues": {"strong": strong, "weak": weak, "vocab": vocab, "generic": generic},
                         "words": len(text.split()), "text": text})
    with ADS.open("w") as fo:
        for r in rows:
            fo.write(json.dumps(r, ensure_ascii=False) + "\n")
    (DER / "issues_in_range.json").write_text(json.dumps({TITLES[k]: v for k, v in n_issues.items()}, indent=1))
    cmd_dedupe(args)


def wordset(s):
    return {w for w in norm(s).split() if len(w) >= 4}


def cmd_dedupe(args):
    """Group repeated insertions of one ad: same paper, within 400 days, and word-set (words of 4+
    letters) Jaccard >= 0.40 or containment >= 0.70 with at least 15 shared words."""
    import datetime as dt
    rows = load_ads()
    ws = [wordset(r["text"]) for r in rows]
    day = [dt.date.fromisoformat(r["date"]).toordinal() for r in rows]
    idx = defaultdict(list)
    parent = list(range(len(rows)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for i, s in enumerate(ws):
        cand = Counter()
        for w in s:
            for j in idx[(rows[i]["lccn"], w)]:
                cand[j] += 1
        for j, c in cand.items():
            if abs(day[i] - day[j]) > 400 or c < 15:
                continue
            if c / len(s | ws[j]) >= 0.40 or c / min(len(s), len(ws[j])) >= 0.70:
                a_, b_ = find(i), find(j)
                if a_ != b_:
                    parent[max(a_, b_)] = min(a_, b_)
        for w in s:
            lst = idx[(rows[i]["lccn"], w)]
            if len(lst) < 400:
                lst.append(i)
    roots = {}
    for i, r in enumerate(rows):
        roots.setdefault(find(i), len(roots))
        r["ad"] = f"ad{i:05d}"
        r["cluster"] = f"c{roots[find(i)]:04d}"
    with ADS.open("w") as fo:
        for r in rows:
            fo.write(json.dumps(r, ensure_ascii=False) + "\n")
    n_issues = json.loads((DER / "issues_in_range.json").read_text())
    first = {}
    for r in rows:
        first.setdefault(r["cluster"], r)
    summ = {"window": [D0, D1], "issues_in_range": sum(n_issues.values()), "issues_by_paper": n_issues,
            "ad_insertions": len(rows), "distinct_ads": len(roots),
            "insertions_by_paper": dict(Counter(r["paper"] for r in rows)),
            "distinct_by_paper": dict(Counter(r["paper"] for r in first.values())),
            "issues_with_an_ad": len({(r["lccn"], r["issue"]) for r in rows})}
    (DER / "extract_summary.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))


def load_ads():
    return [json.loads(x) for x in ADS.read_text().splitlines()]


# ------------------------------------------------------------------------------------ recall sample
DEV_SEED, TEST_SEED = 832, 833     # 832: read while revising the rule (v1 -> v2); 833: the recall estimate
WIDE = re.compile(r"\bbooks?\b|\bvols?\b|\bvolumes?\b|\bedition\b|\bpublished\b|\bauthor\b|\bstationary\b|"
                  r"\bstationery\b|\bnovels?\b|\bpoems?\b|\bhistory\b|\bbibles?\b|\breview\b|\bmagazine\b|"
                  r"\bprinting\b|\bprinted\b|\bsubscri", re.I)


def cmd_sample(args):
    """Draw 30 issues (seeded, stratified by paper in proportion to issues) and write, for each, every
    block that the wide net flags, marked with whether the cue rule caught it. The blocks are then
    read by hand and judged (data/derived/bookseller_keys/recall_judgments.json)."""
    files = issue_files()
    dev = sorted(random.Random(DEV_SEED).sample(files, 30))
    if args.seed == DEV_SEED:
        pick = dev
    else:
        rest = [f for f in files if f not in set(dev)]
        pick = sorted(random.Random(args.seed).sample(rest, 30))
    ads = load_ads()
    caught = {(a["issue"], a["lccn"], a["page_seq"], a["block"]) for a in ads}
    caught_span = defaultdict(set)
    for a in ads:
        for j in range(a["block"], a["block"] + a["n_blocks"]):
            caught_span[(a["lccn"], a["issue"], a["page_seq"])].add(j)
    out = []
    for f in pick:
        blocks = issue_blocks(f)
        n_wide = 0
        for seq, j, b in blocks:
            hits = {m.group(0).lower() for m in WIDE.finditer(b)}
            in_ad = j in caught_span[(f.parent.name, f.stem, seq)]
            if len(hits) >= 1 or in_ad:
                n_wide += 1
                out.append({"issue": f"{f.parent.name}/{f.stem}", "page_seq": seq, "block": j, "caught": in_ad,
                            "wide_hits": sorted(hits), "text": b[:1500]})
    (DER / f"recall_sample_{args.seed}.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in out) + "\n")
    print(len(pick), "issues;", len(out), "wide-net blocks;", sum(x["caught"] for x in out), "caught by the cue rule")
    print("\n".join(f"{f.parent.name}/{f.stem}" for f in pick))


# ------------------------------------------------------------------------------- tiers A and C
# Tier A: Nelson's named texts not held (brief table N3, N4, N10, N13, N14, N17). Identifiers were
# found with ia_search (queries kept in `query`) and checked by hand against the metadata.
TIER_A = [
    {"n": "N3", "title": "The two principal arguments of William Wirt ... on the trial of Aaron Burr", "author": "William Wirt",
     "want": "Richmond 1808 (Nelson's edition)", "ids": ["twoprincipalargu00wirt"],
     "query": "creator:(wirt) AND title:(burr) AND mediatype:texts"},
    {"n": "N4", "title": "The letters of the British spy (6th ed.)", "author": "William Wirt",
     "want": "Baltimore: F. Lucas, 1817 (Nelson's edition)", "ids": ["lettersofbritish01will"],
     "query": "title:(british spy) AND year:[1800 TO 1822] AND mediatype:texts",
     "note": "The 1805 Richmond and 1813 Baltimore editions are held (H097: lettersbritishs04wirtgoog, lettersbritishs00wirtgoog)."},
    {"n": "N10", "title": "The Old Bachelor", "author": "William Wirt (with Dabney Carr, St. George Tucker)",
     "want": "Richmond: Enquirer Press, 1814 (Nelson's edition)", "ids": ["oldbachelor00enqugoog"],
     "alt": ["oldbachelor00carrgoog"], "query": "title:(old bachelor) AND creator:(wirt) AND mediatype:texts",
     "note": "Two Google scans of the 1814 Richmond printing; the second (oldbachelor00carrgoog, 616,783 bytes) is an alternate if the first's OCR is poor."},
    {"n": "N13", "title": "History of the wars of the French revolution, 1792-1815", "author": "Edward Baines",
     "want": "Nelson names Leeds 1815, 4 vols. (not on IA); US printing Philadelphia: M'Carty & Davis, 1819, 4 vols.",
     "ids": ["historyofwarsoff01bain", "historyofwarsoff02bain", "historyofwarsoff03bain", "historyofwarsoff04bain"],
     "query": "creator:(baines) AND title:(french revolution) AND year:[1800 TO 1830] AND mediatype:texts",
     "note": "London: Longman 1817-18 copies exist (historyofwarsoff01bainuoft, historywarsfren02baingoog) as alternates."},
    {"n": "N14", "title": "The American journal of science (Silliman's Journal), vols. 1-5, 1818-1822", "author": "ed. Benjamin Silliman",
     "want": "vol. 1 holds Atwater, 'On the prairies and barrens of the West'; BHL scans (mobot) hosted on IA",
     "ids": ["mobot31753002151824", "mobot31753002151832", "mobot31753002151840", "mobot31753002151857",
             "sim_american-journal-of-science_1822_5"],
     "query": "title:(american journal of science) AND year:[1818 TO 1822] AND mediatype:texts",
     "note": "vol. 5's BHL scan (mobot31753002151865) has no text layer; the Serials in Microfilm scan of vol. 5 is used."},
    {"n": "N17", "title": "The American star (songster)", "author": "comp. anon.; Richmond: Peter Cottom, 1817 (2nd ed.)",
     "want": "Richmond 1817", "ids": [], "query": "title:(american star) AND mediatype:texts",
     "note": "No copy on the Internet Archive (title, publisher and subject searches). Known in Shaw-Shoemaker (Readex, behind a sign-in) and library catalogs; left to obtain by hand if wanted."},
]
# Held already (not re-fetched): N1, N2 (Cabell 1856), N5, N8, N9, N12, N15, N16; see HELD_NELSON.
HELD_NELSON = [
    {"n": "N1", "title": "Inaugural and annual messages, Jefferson to Monroe", "where": "Gutenberg PG 10893, 10895, 10919 (gutenberg_scan); also M8.8 reference texts"},
    {"n": "N2", "title": "Jefferson's report on the University of Virginia (Rector's report)", "where": "Cabell, Early History of the University of Virginia (1856), data/raw/period_corpora/h097/ia/earlyhistoryofun00cabe (H097); M8.31"},
    {"n": "N4 (other editions)", "title": "The letters of the British spy, 1805 and 1813", "where": "data/raw/period_corpora/h097/ia/lettersbritishs04wirtgoog, lettersbritishs00wirtgoog (H097)"},
    {"n": "N5", "title": "Wirt, Sketches of the life and character of Patrick Henry", "where": "data/raw/period_corpora/h097/ia/sketcheslifeand07wirtgoog, sketchesoflifech00wirt3, sketchesoflifechara00wirt (H097)"},
    {"n": "N8", "title": "Scott, The Lady of the Lake", "where": "Gutenberg PG 3011, 28287 (gutenberg_scan)"},
    {"n": "N9", "title": "Scott, Ivanhoe", "where": "Gutenberg PG 82 (gutenberg_scan)"},
    {"n": "N12", "title": "Lewis and Clark, History of the expedition (1814) and journals", "where": "Gutenberg PG 16565, 8419 (gutenberg_scan)"},
    {"n": "N15", "title": "Paine, Age of Reason; Common Sense; writings", "where": "Gutenberg PG 3743, 147 and the Writings volumes (gutenberg_scan)"},
    {"n": "N16", "title": "Milton, Paradise Lost", "where": "Gutenberg PG 20, 26 (gutenberg_scan); TCP control text"},
]
# Tier C: the Edinburgh Review nos. 51-74 (Feb 1816 - Nov 1822) and the Quarterly Review nos. 28-55
# (Jan 1816 - Oct 1822), issue-level scans in IA's Serials in Microfilm (sim_) collection; issues
# missing there are looked up as volume scans (Google Books copies).
TIER_C_SERIES = [
    {"series": "Edinburgh Review", "prefix": "sim_edinburgh-review-critical-journal_", "nos": range(51, 75)},
    {"series": "Quarterly Review", "prefix": "sim_quarterly-review-1809_", "nos": range(28, 56)},
]


# ------------------------------------------------------------------------------------- network
UA = "Mozilla/5.0 (compatible; research-script/1.0)"
CACHE = DER / "net_cache"
NET_LOG = DER / "net_requests.log"
_last = {}


def http_json(url, min_gap=1.2):
    """GET a JSON metadata URL with curl, cached on disk; at least min_gap seconds between requests
    per host. TLS verification is on (curl's default)."""
    import urllib.parse
    CACHE.mkdir(parents=True, exist_ok=True)
    key = CACHE / (hashlib.sha1(url.encode()).hexdigest() + ".json")
    if key.exists():
        return json.loads(key.read_text())
    host = urllib.parse.urlsplit(url).netloc
    wait = _last.get(host, 0) + min_gap - time.time()
    if wait > 0:
        time.sleep(wait)
    import subprocess
    data, err = None, None
    for attempt in range(3):
        # curl (TLS verification on by default); urllib hit IncompleteRead on large chunked replies
        p = subprocess.run(["curl", "-sS", "--fail", "--compressed", "--max-time", "120", "-A", UA,
                            "-H", "Accept: application/json", url], capture_output=True)
        if p.returncode == 0:
            try:
                data = json.loads(p.stdout.decode("utf-8", "replace"))
                break
            except ValueError as e:
                err = f"bad json: {e}"
        else:
            err = f"curl exit {p.returncode}: {p.stderr.decode()[:200].strip()}"
        time.sleep(3 * (attempt + 1))
    _last[host] = time.time()
    with NET_LOG.open("a") as f:
        f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\tGET\t{url}\t{'ok' if data is not None else err}\n")
    if data is not None:
        key.write_text(json.dumps(data))
    return data


def ia_search(q, rows=60):
    import urllib.parse
    fl = ["identifier", "title", "creator", "date", "year", "publisher", "volume", "language", "imagecount",
          "collection"]
    url = ("https://archive.org/advancedsearch.php?q=" + urllib.parse.quote(q) + "".join(
        "&fl%5B%5D=" + f for f in fl) + f"&rows={rows}&page=1&output=json")
    d = http_json(url)
    return (d or {}).get("response", {}).get("docs", [])


def ia_files(identifier):
    """Metadata for one IA item: the _djvu.txt file's name, exact size, md5 and sha1."""
    d = http_json(f"https://archive.org/metadata/{identifier}")
    if not d or "metadata" not in d:
        return None
    md = d["metadata"]
    txt = [f for f in d.get("files", []) if f.get("name", "").endswith("_djvu.txt")]
    out = {"identifier": identifier, "title": md.get("title"), "creator": md.get("creator"), "date": md.get("date"),
           "publisher": md.get("publisher"), "volume": md.get("volume"), "language": md.get("language"),
           "restricted": str(md.get("access-restricted-item", "false")).lower() == "true",
           "imagecount": md.get("imagecount"), "server": d.get("server"), "djvu_txt": None}
    if txt:
        f = max(txt, key=lambda x: int(x.get("size", 0) or 0))
        out["djvu_txt"] = {"name": f["name"], "size": int(f["size"]) if f.get("size") else None,
                           "md5": f.get("md5"), "sha1": f.get("sha1"),
                           "url": f"https://archive.org/download/{identifier}/{f['name']}"}
    return out


# ------------------------------------------------------------------------------ held texts
PC = ROOT / "data/derived/period_corpora"


def held_index():
    """Every text already scanned: Gutenberg (full scan), the TCP and DocSouth corpora, the IA items
    of the period-corpora pass and H097. [(where, id, title, author, date)]"""
    out = []
    for ln in (ROOT / "data/derived/gutenberg_scan/results.jsonl").open():
        r = json.loads(ln)
        if r.get("status") == "ok":
            out.append(("gutenberg_scan", f"PG {r['id']}", r.get("title") or "", "", ""))
    for sub in ("evans", "ecco", "wright", "docsouth"):
        for ln in (PC / sub / "results.jsonl").open():
            r = json.loads(ln)
            m = r.get("meta") or {}
            out.append((f"period_corpora/{sub}", r["id"], m.get("title") or "", m.get("author") or "",
                        str(m.get("source_date") or "")))
    import csv
    for r in csv.DictReader((ROOT / "data/raw/period_corpora.planned_manifest.tsv").open(), delimiter="\t"):
        m = re.search(r"\[([^\]]+)\]\s*$", r["item_or_bundle"] or "")
        if m and "Internet Archive" in (r["source"] or ""):
            out.append(("period_corpora/" + ("h097_ia" if r["source"].startswith("H097") else "ia_txt"), m.group(1),
                        r["item_or_bundle"], "", r.get("date_range") or ""))
    return out


def held_matches(words, index, author=None):
    """Index rows whose title holds every word in `words` (and the author's surname, if given)."""
    ws = [w.lower() for w in words]
    out = []
    for row in index:
        t = (row[2] + " " + row[3]).lower()
        if all(re.search(r"\b" + re.escape(w), t) for w in ws) and (not author or author.lower() in t):
            out.append(row)
    return out


def tier_c_items():
    """Issue-level scans of the two Reviews, 1816-22; issues not in the sim_ collection are listed
    as missing (with any whole-volume alternative found in ALT_C)."""
    out, missing = [], []
    for s in TIER_C_SERIES:
        docs = ia_search(f"identifier:{s['prefix']}18*", rows=400)       # the two queries each miss some
        docs += ia_search(f'title:("{s["series"]}") AND year:[1815 TO 1823] AND mediatype:texts', rows=500)
        by_no = {}
        for d in docs:
            m = re.match(re.escape(s["prefix"]) + r"(\d{4}-\d{2})_(\d+)_(\d+)$", d["identifier"])
            if m:
                by_no[int(m.group(3))] = (d["identifier"], m.group(1), int(m.group(2)))
        for no in s["nos"]:
            if no in by_no:
                ident, ym, vol = by_no[no]
                out.append({"tier": "C", "series": s["series"], "no": no, "vol": vol, "date": ym, "identifier": ident})
            else:
                missing.append({"series": s["series"], "no": no})
    return out, missing


# Whole-volume scans that cover Review issues missing from the sim_ collection (found by hand with
# ia_search; checked against the metadata's title, date and volume).
ALT_C = {}


# ------------------------------------------------------------------------------------ titles
def cmd_titles(args):
    """Match the curated title list (CURATED_B, in m832_titles.py) to every ad; write titles.json."""
    from beale.m832_titles import CURATED_B
    ads = load_ads()
    index = held_index()
    out = []
    for t in CURATED_B:
        pats = [re.compile(p, re.I) for p in t["patterns"]]
        hit = [a for a in ads if any(p.search(a["text"]) for p in pats)]
        clusters = sorted({a["cluster"] for a in hit})
        held = t.get("held")
        if held is None and t.get("held_q"):
            cand = held_matches(t["held_q"], index, t.get("held_author"))
            held = [f"{w}: {i} ({ti[:80]})" for w, i, ti, *_ in cand[:5]] or None
        out.append({**{k: v for k, v in t.items() if k not in ("patterns",)}, "patterns": t["patterns"],
                    "n_insertions": len(hit), "n_distinct_ads": len(clusters),
                    "papers": sorted({a["paper"] for a in hit}),
                    "first_date": min((a["date"] for a in hit), default=None),
                    "last_date": max((a["date"] for a in hit), default=None),
                    "ads": [{"ad": a["ad"], "cluster": a["cluster"], "paper": a["paper"], "date": a["date"],
                             "page_seq": a["page_seq"]} for a in hit],
                    "held_matches": held})
    (DER / "titles.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    n0 = sum(1 for x in out if x["n_insertions"] == 0)
    print(len(out), "titles;", n0, "with no regex match (check patterns)")
    for x in out:
        if x["n_insertions"] == 0:
            print("  no match:", x["key"])


US_PLACES = re.compile(r"philad|new.?york|boston|baltimore|richmond|petersburg|alexandria|washington|george.?town|hartford|"
                       r"new.?haven|charleston|albany|fredericksburg|lexington|pittsburg|cincinnati|trenton|brookfield|salem|"
                       r"newburyport|worcester|middletown|providence|portland|norfolk|winchester|staunton|lynchburg|"
                       r"\bn\.\s*y\b|\bpa\b|\bmass\b|\bva\b|\bmd\b", re.I)
STOPW = set("the and of a an in on to by with for from its his her their being or new two vols edition series some "
            "into upon our that this which part".split())


def b_query(t):
    words = [w for w in re.findall(r"[A-Za-z]+", t.get("ia_title") or t["title"]) if len(w) >= 4 and w.lower() not in STOPW][:3]
    sur = t.get("ia_creator")
    if sur is None:
        names = [n for n in re.findall(r"[A-Z][a-z]{2,}", t["author"]) if n not in (
            "Sir", "Lord", "Lady", "John", "William", "James", "Mrs", "Robert", "Thomas", "Henry", "George", "Maria", "Anna",
            "Mary", "Jane", "Hannah", "Charles", "Samuel", "Walter", "Edward", "Francis", "Barbara", "Amelia", "Eugene",
            "Alexander", "Mathew", "David", "Daniel", "Joseph", "Basil", "Nathaniel", "Morris", "Richard", "Benjamin",
            "Christian", "Ignatius", "Isobel", "Lucien", "Lisle", "Kirke", "Stannard", "Eaton", "Archibald", "Gilbert",
            "Commonwealth", "Virginia", "Society", "Promoting", "Agriculture", "Convention", "Abraham", "Andreas",
            "Andersen", "Marie", "Jean", "Baptiste", "Manuel", "Palacio", "Michel", "Albert", "Redman", "Augustus",
            "Herbert", "Walker", "Lewis", "Otis", "Mercy", "Susannah", "Matthew", "Ezra", "Stiles", "Catherine")]
        sur = names[-1] if names else ""
    q = "title:(" + " ".join(words) + ")"
    if sur:
        q += f" AND creator:({sur})"
    return q + " AND year:[1800 TO 1822] AND mediatype:texts"


def b_score(d):
    y = int(str(d.get("year") or d.get("date") or "0")[:4] or 0)
    s = 0.0
    if 1800 <= y <= 1822:
        s += 2 + (y - 1800) / 22
    if US_PLACES.search(str(d.get("publisher") or "")):
        s += 1.5
    if d.get("imagecount"):
        s += 0.2
    return s


def cmd_candidates(args):
    """Search the Internet Archive for an 1800-1822 printing of each tier-B title (not held, not
    planned elsewhere); write the ranked candidates for checking by hand."""
    from beale.m832_titles import CURATED_B
    out = {}
    for t in CURATED_B:
        if t.get("held") or t.get("plan"):
            continue
        q = t.get("ia_q") or b_query(t)
        docs = ia_search(q, rows=40)
        docs.sort(key=b_score, reverse=True)
        out[t["key"]] = {"q": q, "cands": [{k: d.get(k) for k in ("identifier", "title", "year", "publisher", "volume", "imagecount")}
                                           | {"score": round(b_score(d), 2)} for d in docs[:12]]}
    (DER / "tier_b_candidates.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(len(out), "titles searched;", sum(1 for v in out.values() if not v["cands"]), "with no candidate")


def cmd_resolve(args):
    """Metadata for every planned identifier (tiers A, B, C). Network: archive.org only, cached."""
    from beale.m832_titles import CURATED_B
    rows = []
    for t in TIER_A:
        for i in t["ids"]:
            rows.append({"tier": "A", "key": t["n"], "title": t["title"], "author": t["author"], "identifier": i})
    for t in CURATED_B:
        if t.get("held") or not t.get("ids"):
            continue
        for i in t["ids"]:
            rows.append({"tier": "B", "key": t["key"], "title": t["title"], "author": t["author"], "identifier": i})
    c_items, c_missing = tier_c_items()
    for it in c_items:
        rows.append({"tier": "C", "key": f"{it['series']} no. {it['no']}", "title": f"{it['series']}, no. {it['no']} ({it['date']}), vol. {it['vol']}",
                     "author": "Edinburgh: Constable" if it["series"].startswith("Edin") else "London: John Murray",
                     "identifier": it["identifier"]})
    for r in rows:
        r["meta"] = ia_files(r["identifier"])
    (DER / "resolved.json").write_text(json.dumps({"rows": rows, "tier_c_missing": c_missing}, indent=1))
    bad = [r["identifier"] for r in rows if not r["meta"] or not r["meta"]["djvu_txt"] or not r["meta"]["djvu_txt"]["size"]]
    print(len(rows), "items;", len(bad), "without a sized text layer:", bad)


# ----------------------------------------------------------------------- recall judgments
# Read by hand on 2026-12-05. Indices are rows of recall_sample_<seed>.jsonl (every block of the 30
# issues that the wide net flags). An "ad" is one book or bookseller notice in one issue; blocks that
# continue the same notice are grouped. Counted as book-trade ads: bookseller stock lists, "just
# published" notices, proposals for publishing (books and magazines, not newspapers), almanacs,
# library lists and copyright notices. Not counted: stationery-only, music, lottery tickets sold at a
# bookstore, newspaper prospectuses, news items about books.
RECALL_833 = {
    "rule": "v2",
    "caught_ads": [[2], [6], [10], [11], [24], [25], [50], [69, 70], [71, "a"], [71, "b"], [72], [98, 99], [104, "a"],
                   [104, "b"], [117], [124, 125, 126], [135, "a"], [135, "b"], [148], [163, 164], [171], [176],
                   [187, 188], [195, 196], [202, "a"], [202, "b"], [203], [218], [225, 226], [234], [244], [254, 255],
                   [259], [275, 276], [286], [298, "a"], [298, "b"], [299], [329], [331], [350], [356, 357], [380],
                   [409], [424], [428], [447], [455], [481], [516], [536, 537], [550], [564], [592, 593], [621],
                   [635], [663]],
    "caught_blocks_without_book_ad": [21, 74, 122, 141, 177, 201, 245, 268, 412, 466, 472, 489, 577, 643, 645, 669,
                                      687, 700, 707, 708],
    "missed_ads": {"76-77": "code of laws for D.C., in the press (Davis & Force)", "231": "Byron, Don Juan; Kennedy & Son (OCR '4* SON')",
                   "402": "Analectic Magazine for the month", "492-493": "Burk's History of Virginia, now in the press",
                   "565": "Philadelphia book manufactory: almanacs", "235": "Stewart's almanacs and school books (OCR 'book*')",
                   "345": "proposals for a collection of songs (OCR 'ron ri Ri.isJung')", "438": "copyright notice, Cranch's Reports (OCR 'title «l a book')",
                   "47": "Bristed, Resources of the British Empire", "83": "Kennedy & Son: Porter, Fast of St. Magdalen (OCR 'ii SON')",
                   "105": "The Lady's Pocket-Book for 1819 (almanac)", "200": "Bowditch's Navigator, Blunt's Coast Pilot",
                   "307": "prospectus of a reference work", "355": "Burnet's Reformation at Stewart's (OCR 'beck' store')",
                   "607": "a work in the press at Richmond"},
}
DEV_832 = {"rule_v1": {"caught": 19, "missed": 27}, "rule_v2": {"caught": 42, "missed": 4},
           "note": "Development sample: read before rule v2 was written; v2's figure on it is not an estimate."}


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return round(c - h, 3), round(c + h, 3)


def recall_summary():
    k = len(RECALL_833["caught_ads"])
    m = len(RECALL_833["missed_ads"])
    sample = [json.loads(x) for x in (DER / "recall_sample_833.jsonl").read_text().splitlines()]
    nb = len(sample)
    caught_blocks = sum(1 for x in sample if x["caught"])
    fp = len(RECALL_833["caught_blocks_without_book_ad"])
    return {"sample": "30 issues, seed 833, drawn from the in-range issues not in the development sample",
            "wide_net_blocks_read": nb, "ads_found_by_reading": k + m, "caught": k, "missed": m,
            "recall": round(k / (k + m), 3), "recall_95ci_wilson": wilson(k, k + m),
            "caught_blocks": caught_blocks, "caught_blocks_without_book_ad": fp,
            "block_precision": round(1 - fp / caught_blocks, 3),
            "missed_ads": RECALL_833["missed_ads"], "development_sample_832": DEV_832,
            "limits": ["Ads with none of the wide-net words (book, vol, edition, published, author, novel, poem, history, "
                       "bible, review, magazine, printed, subscri...) were not read; recall is relative to what the wide "
                       "net shows.", "Repeat insertions make the 72 ads less than 72 independent trials; the interval is "
                       "optimistic.", "Most missed ads lost a cue to OCR (bookseller names and 'book' garbled)."]}


# ------------------------------------------------------------------------------ manifest
MANIFEST = ROOT / "data/raw/bookseller_keys.planned_manifest.tsv"
COLS = ["tier", "key", "identifier", "title", "author", "date", "publisher", "volume", "url", "filename",
        "exact_size_bytes", "md5", "sha1", "size_source", "access", "notes"]


def cmd_manifest(args):
    from beale.m832_titles import CURATED_B
    res = json.loads((DER / "resolved.json").read_text())
    rows, flagged = [], []
    notes_b = {t["key"]: t.get("plan_note") or t.get("note") or "" for t in CURATED_B}
    notes_a = {t["n"]: t.get("note", "") + (" " + t["want"] if t.get("want") else "") for t in TIER_A}
    for r in res["rows"]:
        m = r["meta"] or {}
        t = m.get("djvu_txt") or {}
        size = t.get("size")
        note = notes_a.get(r["key"], "") if r["tier"] == "A" else notes_b.get(r["key"], "") if r["tier"] == "B" else ""
        access = "restricted (lending)" if m.get("restricted") else ("open" if m else "metadata request failed")
        if not size or not t.get("md5") or m.get("restricted"):
            flagged.append({"tier": r["tier"], "key": r["key"], "identifier": r["identifier"],
                            "why": "restricted" if m.get("restricted") else "no text layer or size" if not size else "no checksum"})
        rows.append({"tier": r["tier"], "key": r["key"], "identifier": r["identifier"],
                     "title": (m.get("title") or r["title"]) if r["tier"] != "C" else r["title"],
                     "author": r["author"] if r["tier"] != "C" else r["author"],
                     "date": m.get("date") or "", "publisher": m.get("publisher") or "",
                     "volume": m.get("volume") or "", "url": t.get("url") or "", "filename": t.get("name") or "",
                     "exact_size_bytes": size if size else "", "md5": t.get("md5") or "", "sha1": t.get("sha1") or "",
                     "size_source": "archive.org metadata API (files[].size, md5, sha1), 2026-12-05",
                     "access": access, "notes": note.strip()})
    tiers = {}
    for tr in ("A", "B", "C"):
        ok = [x for x in rows if x["tier"] == tr and x["exact_size_bytes"] and x["access"] == "open"]
        tiers[tr] = {"items": sum(1 for x in rows if x["tier"] == tr), "items_with_size": len(ok),
                     "bytes": sum(int(x["exact_size_bytes"]) for x in ok)}
    with MANIFEST.open("w") as f:
        f.write("# M8.32 phase 1 planned manifest (no file fetched). Text layers (_djvu.txt) on the Internet Archive.\n")
        f.write("# Built by beale/m832_bookseller_keys.py manifest, 2026-12-05. Sizes and checksums from the archive.org metadata API.\n")
        f.write("# Tier A: Carl Nelson's named texts not held. Tier B: titles advertised by Virginia booksellers 1816-01..1822-04.\n")
        f.write("# Tier C: Edinburgh Review nos. 51-74 and Quarterly Review nos. 28-55 (1816-1822), issue scans.\n")
        for tr, v in tiers.items():
            f.write(f"# total tier {tr}: {v['items']} items, {v['items_with_size']} with an open sized text layer, {v['bytes']} bytes\n")
        f.write("# Terms: Internet Archive items; texts published before 1830 (public domain in the US); IA's terms of use apply to the site.\n")
        f.write("\t".join(COLS) + "\n")
        for x in rows:
            f.write("\t".join(str(x[c]).replace("\t", " ").replace("\n", " ") for c in COLS) + "\n")
    summ = {"tiers": tiers, "total_bytes": sum(v["bytes"] for v in tiers.values()), "flagged": flagged,
            "tier_c_missing": res.get("tier_c_missing", [])}
    (DER / "manifest_summary.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))
    write_results(rows, summ)


def write_results(rows, summ):
    """results/bookseller_keys.json (the report .md is written by hand from it)."""
    from beale.m832_titles import CURATED_B
    ext = json.loads((DER / "extract_summary.json").read_text())
    titles = json.loads((DER / "titles.json").read_text())
    tl = []
    for t in titles:
        tl.append({k: t.get(k) for k in ("key", "title", "author", "first", "conf", "n_insertions", "n_distinct_ads", "papers",
                                         "first_date", "last_date", "held", "plan", "ids", "unresolved", "note", "plan_note")}
                  | {"ads": sorted({a["ad"] for a in t["ads"]})})
    out = {"status": "phase 1 done, waiting on download approval (2026-12-05)",
           "workstream": "M8.32", "hypotheses": ["H247", "H244 (texts not held)"],
           "window": [D0, D1], "extraction": ext, "cue_rule": RULE_VERSION, "recall": recall_summary(),
           "titles": tl, "n_titles": len(tl),
           "held": [{"key": t["key"], "title": t["title"], "where": t["held"]} for t in tl if t.get("held")],
           "nelson_held": HELD_NELSON, "nelson_tier_a": TIER_A,
           "manifest": {"path": str(MANIFEST.relative_to(ROOT)), **summ}, "manifest_rows": rows}
    (ROOT / "results/bookseller_keys.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))


# ------------------------------------------------------------------ phase 2: OCR error estimate
# The fetched texts have no clean twin to align with, so each item's word-boundary error rate is
# estimated from the text itself and calibrated on the 112 Internet Archive volumes of M8.6 (DoI printings)
# (results/doi_printings.md) whose Declaration pages were aligned to the true text (splits + merges per
# 1,000 words measured there).
_LEX = None


def lex():
    global _LEX
    if _LEX is None:
        _LEX = frozenset((ROOT / "data/derived/doi_printings/lexicon.txt").read_text().split())
    return _LEX


def ocr_features(text, max_tokens=400_000):
    """Intrinsic OCR damage signals over the v3 tokens of a text:
    nonlex   share of alphabetic tokens of 2+ letters not in the lexicon (long s allowed: f -> s)
    split    share of adjacent pairs a, b where neither is a word and a+b is (a word broken in two)
    merge    share of tokens of 7+ letters, not words, that split into two words of 2+ letters
    junk     share of tokens with no letters or a single letter other than a, i, o"""
    from beale.m6_keysearch import tokenize as tk
    L = lex()
    toks = tk(text)[:max_tokens]
    al = [re.sub(r"[^a-z]", "", t.lower()) for t in toks]

    def isw(w):
        return w in L or w.replace("f", "s") in L
    n = max(1, len(al))
    long_ = [w for w in al if len(w) >= 2]
    nonlex = sum(1 for w in long_ if not isw(w)) / max(1, len(long_))
    split = sum(1 for a, b in zip(al, al[1:]) if a and b and not isw(a) and not isw(b) and isw(a + b)) / n
    merge = 0
    for w in al:
        if len(w) >= 7 and not isw(w):
            if any(isw(w[:k]) and isw(w[k:]) for k in range(2, len(w) - 1)):
                merge += 1
    junk = sum(1 for w in al if len(w) == 0 or (len(w) == 1 and w not in "aio")) / n
    return {"n_tokens": len(toks), "nonlex": round(nonlex, 5), "split": round(split, 5), "merge": round(merge / n, 5),
            "junk": round(junk, 5)}


def cmd_ocrcal(args):
    """Calibration set: M8.6 aligned DoI printings -> (features, measured splits + merges per word)."""
    summ = json.loads((ROOT / "data/derived/doi_printings/control_summary.json").read_text())
    files = {}
    for f in (ROOT / "data/raw/doi_printings").rglob("*_djvu.txt"):
        files[f.name.split("__")[0]] = f
    rows = []
    for x in summ:
        if x.get("ocr_split_merge_per_1000") is None or x.get("ia_id") not in files:
            continue
        txt = files[x["ia_id"]].read_text(errors="replace")
        rows.append({"id": x["printing_id"], "ia_id": x["ia_id"], "sm_per_word": x["ocr_split_merge_per_1000"] / 1000,
                     **ocr_features(txt)})
        print(rows[-1], flush=True)
    (DER / "ocr_calibration.json").write_text(json.dumps(rows, indent=1))


# --------------------------------------------------------------------------- phase 2: fetch
RAW = ROOT / "data/raw/bookseller_keys"
FETCHED = ROOT / "data/raw/bookseller_keys.fetched.tsv"
FETCH_LOG = ROOT / "data/raw/bookseller_keys.download.log"
APPROVAL = 'approved 2026-12-05'


def manifest_rows():
    import csv
    lines = [ln for ln in MANIFEST.read_text().splitlines() if not ln.startswith("#")]
    return list(csv.DictReader(lines, delimiter="\t"))


def file_hashes(p):
    md5, sha1 = hashlib.md5(), hashlib.sha1()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            md5.update(chunk)
            sha1.update(chunk)
    return md5.hexdigest(), sha1.hexdigest()


def cmd_fetch(args):
    """Fetch exactly the files of the approved manifest. Resumable (curl -C -), 1.5 s between requests,
    TLS verification on, size + md5 + sha1 checked; a file that fails verification twice is logged and
    skipped. Downloaded files are only hashed here, never parsed."""
    import subprocess
    rows = manifest_rows()
    done = set()
    if FETCHED.exists():
        for ln in FETCHED.read_text().splitlines()[1:]:
            c = ln.split("\t")
            if len(c) > 9 and c[9] == "ok":
                done.add(c[1])
    else:
        FETCHED.write_text("date_utc\tidentifier\turl\tlocal_path\tbytes\texpected_bytes\tmd5\tsha1\tapproval\tstatus\n")
    log = FETCH_LOG.open("a")
    n_ok = len(done)
    for r in rows:
        ident = r["identifier"]
        if ident in done:
            continue
        d = RAW / ident
        d.mkdir(parents=True, exist_ok=True)
        dest = d / r["filename"]
        status = "failed"
        for attempt in (1, 2):
            if dest.exists() and dest.stat().st_size > int(r["exact_size_bytes"]):
                dest.unlink()
            import urllib.parse
            url = urllib.parse.quote(r["url"], safe=":/")      # file names with spaces
            p = subprocess.run(["curl", "-sS", "-L", "--fail", "-C", "-", "--max-time", "600", "-A", UA,
                                "-o", str(dest), url], capture_output=True)
            time.sleep(1.5)
            if p.returncode not in (0, 33) and not dest.exists():
                log.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {ident} attempt {attempt}: curl {p.returncode} {p.stderr.decode()[:200]}\n")
                continue
            size = dest.stat().st_size if dest.exists() else 0
            md5, sha1 = file_hashes(dest) if size else ("", "")
            if size == int(r["exact_size_bytes"]) and md5 == r["md5"] and sha1 == r["sha1"]:
                status = "ok"
                break
            log.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {ident} attempt {attempt}: size {size} "
                      f"(want {r['exact_size_bytes']}) md5 {md5} (want {r['md5']}) curl {p.returncode}\n")
            if size >= int(r["exact_size_bytes"]):
                dest.unlink()          # complete but wrong: start over
        size = dest.stat().st_size if dest.exists() else 0
        md5, sha1 = file_hashes(dest) if size else ("", "")
        with FETCHED.open("a") as f:
            f.write("\t".join([time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()), ident, r["url"],
                               str(dest.relative_to(ROOT)), str(size), r["exact_size_bytes"], md5, sha1, APPROVAL,
                               status if status == "ok" else "failed: checksum or size mismatch twice"]) + "\n")
        n_ok += status == "ok"
        log.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {ident} {status} ({n_ok}/{len(rows)})\n")
        log.flush()
    log.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} pass finished: {n_ok}/{len(rows)} ok\n")
    print(n_ok, "of", len(rows), "verified")


# =========================================================================== phase 2: scan design
# Families (the period-corpora pipeline, beale/period_corpora.scan_doc, kind ia_txt, plus two passes):
#   word counts, sliding quadgram + alpha walk: hyphenated = 1 word (B3, B1, B1 numbers <= 1312,
#     B1 part 2 = B1[206:]), hyphenated = 2 words and line-end pieces separate (B3, B1 part 2);
#   letter counts (B3, B1 part 2); H235 item numbers; printed-line units (continuous, restart);
#   backwards word counts (our pass): the stream read from the end, same targets as forward, both
#     hyphen conventions;
#   slip refinement (our pass): drift_refine on every item's top 3 raw starts per target and hyphen
#     convention, items of >= 20,000 words only (B3, B1 part 2).
# Thresholds: z >= 7 (the Gutenberg-scan family threshold, reused: same statistics, a family over 400x
# smaller; checked against this corpus's own shuffled-cipher null), unit families from
# period_corpora.null_family on these texts, gain threshold from drift_refine's null tail at this K.
PC_OUT = DER / "pc"
SOURCE = "bookseller_keys"
FROZEN = DER / "frozen.json"
Z_WORD = 7.0
REFINE_MIN_WORDS = 20_000
REFINE_TOP = 3
# OCR model, frozen from data/derived/bookseller_keys/ocr_calibration.json (112 aligned IA volumes):
# by bin of the item's non-lexicon rate, the 75th percentile of the measured split + merge rate and of
# the initial-letter garble rate. r_total = (split + merge) / 0.71 (newspapers.EVENT_MIX).
OCR_BINS = [(0.0, 0.035, 0.0023, 0.0052), (0.035, 0.06, 0.0045, 0.0118), (0.06, 0.10, 0.0092, 0.0259),
            (0.10, 0.20, 0.0143, 0.0439), (0.20, 9.0, 0.0202, 0.0439)]
TRIALS = 4                 # planted keys per item and target
FOUND_SLIDE_WIN = 12       # words: a sliding hit counts if within this of the true start
FOUND_REFINE_WIN = 50


def ocr_model(nonlex):
    for lo, hi, sm, g in OCR_BINS:
        if lo <= nonlex < hi:
            return {"bin": f"{lo}-{hi}", "sm": sm, "r_total": round(sm / 0.71, 5), "g": g,
                    "extrapolated": lo >= 0.20}
    return None


def fetched_items():
    """[(identifier, tier, key, path)] for every verified file."""
    tier = {r["identifier"]: (r["tier"], r["key"]) for r in manifest_rows()}
    ok = {}
    for ln in FETCHED.read_text().splitlines()[1:]:
        c = ln.split("\t")
        if c[9] == "ok":
            ok[c[1]] = ROOT / c[3]
    return [(i, *tier[i], ok[i]) for i in sorted(ok)]


def item_text(path, eol="join"):
    from beale import period_units as PU
    return PU.ocr_running_text(path.read_text(encoding="utf-8", errors="replace"), eol=eol)


def targets_all():
    from beale.gutenberg_scan import TARGETS
    q = TARGETS["quad"]
    return {"hs1": q, "hs2": {k: q[k] for k in ("B3", "B1_part2")}}


def cmd_prep(args):
    """Per item: words under each convention, OCR features, the OCR model."""
    from beale.m6_keysearch import word_initials
    rows = []
    for ident, tier, key, path in fetched_items():
        t = item_text(path)
        f = ocr_features(t)
        rows.append({"identifier": ident, "tier": tier, "key": key, "n_words": int(len(word_initials(t))),
                     "n_words_hs": int(len(word_initials(t, True))), **f, "ocr": ocr_model(f["nonlex"])})
        print(ident, rows[-1]["n_words"], f["nonlex"], flush=True)
    (DER / "items.json").write_text(json.dumps(rows, indent=1))


def _z(sc):
    return (sc - sc.mean()) / (sc.std() + 1e-12)


def word_streams(path):
    """The forward and backward word streams the word family scans."""
    from beale.m6_keysearch import word_initials
    t = item_text(path)
    t3 = item_text(path, "split")
    s = {"hs1": word_initials(t), "hs2": word_initials(t, True), "eol": word_initials(t3, True)}
    s["back_hs1"], s["back_hs2"] = s["hs1"][::-1].copy(), s["hs2"][::-1].copy()
    return {k: np.ascontiguousarray(v, np.int64) for k, v in s.items()}


STREAM_TARGETS = {"hs1": ("B3", "B1", "B1_in_key", "B1_part2"), "hs2": ("B3", "B1_part2"), "eol": ("B3", "B1_part2"),
                  "back_hs1": ("B3", "B1", "B1_in_key", "B1_part2"), "back_hs2": ("B3", "B1_part2")}


def cmd_wordnull(args):
    """Shuffled ciphers through the whole word family (all items, streams and targets): the family
    maximum per round, to check that z >= 7 is not too low for this corpus."""
    from beale.gutenberg_scan import TARGETS
    from beale.m6_keysearch import P4, slide_scores
    q = TARGETS["quad"]
    rng = np.random.default_rng(832)
    items = fetched_items()
    rounds = []
    t0 = time.time()
    perm = [{t: rng.permutation(q[t]) for t in q} for _ in range(args.rounds)]
    fam_max = np.full(args.rounds, -np.inf)
    n_starts = 0
    for ident, tier, key, path in items:
        S_ = word_streams(path)
        for sname, tg in STREAM_TARGETS.items():
            W = S_[sname]
            for t in tg:
                c = q[t]
                if len(W) < int(c.max()) + 10:
                    continue
                for r in range(args.rounds):
                    z = _z(slide_scores(W, perm[r][t], P4))
                    fam_max[r] = max(fam_max[r], float(z.max()))
                    if r == 0:
                        n_starts += len(z)
        print(ident, round(time.time() - t0), [round(x, 2) for x in fam_max], flush=True)
    out = {"rounds": args.rounds, "family_starts_per_round": n_starts, "family_max_per_round": fam_max.round(3).tolist(),
           "max": round(float(fam_max.max()), 3), "secs": round(time.time() - t0)}
    (DER / "wordnull.json").write_text(json.dumps(out, indent=1))
    print(out)


def cmd_unitnull(args):
    """period_corpora.null_family on these texts (line units), written under our own folder."""
    from beale import period_corpora as PC
    PC.OUT = PC_OUT
    out = PC.null_family(SOURCE, str(RAW), kind="ia_txt")
    print(json.dumps(out["families"], indent=1))


def gain_threshold(K, alpha=0.01):
    from beale import drift_refine as D
    cal = json.loads(D.CAL_PATH.read_text())
    return {t: round(float(D.tail_threshold(cal["null"]["targets"][t]["tail_zconst_ge_3.5"], max(1, K[t]), alpha)), 3)
            for t in D.TARGET_NAMES}


def refine_K(items):
    n = sum(1 for x in items if x["n_words"] >= REFINE_MIN_WORDS)
    return {t: n * REFINE_TOP * 2 for t in ("B3", "B1_part2")}   # 2 hyphen conventions


def plain_pool():
    from beale.letter_scan import letter_stream
    txt = "".join((ROOT / f"data/corpus/gutenberg/{n}").read_text(errors="ignore") for n in ("pg1342.txt", "pg2701.txt"))
    return letter_stream(txt)


def cmd_power(args):
    """Planted B2-like keys at each item's own OCR rate. For each item and target: TRIALS keys keyed on
    the item's own text (taken as the printed truth) at a random start, Beale-style slips
    (drift_refine.DOI_SLIP_RATE), homophone choice weighted like the target's numbers, English
    plaintext; then the item's word stream is re-noised at its OCR model (newspapers.ocr_noise) and
    scanned as the real pass scans it (hyphenated = 1). Found: sliding z >= 7 within 12 words of the true
    start (its maximum), or (B3, B1 part 2, items >= 20,000 words) one of the top 3 raw starts within 50
    words of the true start refines to gain >= the frozen gain threshold."""
    from beale import drift_refine as D
    from beale import newspapers as NP
    from beale.gutenberg_scan import TARGETS
    from beale.letter_scan import _quad_mean, ENGLISH_MIN
    from beale.m6_keysearch import P4, slide_scores
    q = {"B3": TARGETS["quad"]["B3"], "B1": TARGETS["quad"]["B1"], "B1_part2": TARGETS["quad"]["B1_part2"]}
    items = json.loads((DER / "items.json").read_text())
    Tg = gain_threshold(refine_K(items))
    paths = {i: p for i, _, _, p in fetched_items()}
    PL = plain_pool()
    rng = np.random.default_rng(args.seed)
    slip = D.DOI_SLIP_RATE if args.slips else 0.0
    outp = DER / ("power.jsonl" if args.slips else "power_exact.jsonl")      # exact: no numbering slips
    done = set()
    if outp.exists():
        done = {(r["identifier"], r["target"]) for r in map(json.loads, outp.read_text().splitlines())}
    t0 = time.time()
    with outp.open("a") as fo:
        for it in items:
            ident = it["identifier"]
            m = it["ocr"]
            text = item_text(paths[ident])
            A = NP.token_arrays(text)
            for t, c in q.items():
                if (ident, t) in done:
                    continue
                nmax, n = int(c.max()), len(c)
                rows = []
                if len(A[0]) < nmax + 600:
                    fo.write(json.dumps({"identifier": ident, "target": t, "n": 0, "note": "too short"}) + "\n")
                    continue
                wts = D.number_weights(c, nmax)
                for k in range(TRIALS):
                    while True:
                        b = int(rng.integers(0, len(PL) - n))
                        if _quad_mean(PL[b:b + n]) >= ENGLISH_MIN:
                            break
                    pl = PL[b:b + n]
                    nums, words, _ = D.slipped_numbering(nmax, slip, rng)
                    p0 = int(rng.integers(0, len(A[0]) - int(words.max()) - 5))
                    cs = D.encode(pl, A[0][p0:], nums, words, wts, rng)
                    W, pos = NP.ocr_noise(A, m["r_total"], garble=m["g"], seed=int(rng.integers(2 ** 31)))
                    W = np.ascontiguousarray(W, np.int64)
                    s_true = int(pos[p0])
                    sc = slide_scores(W, cs, P4)
                    mu, sd = float(sc.mean()), float(sc.std())
                    z = (sc - mu) / (sd + 1e-12)
                    top = int(np.argmax(z))
                    f_slide = bool(z[top] >= Z_WORD and abs(top - s_true) <= FOUND_SLIDE_WIN)
                    f_ref, best_gain = False, None
                    if t in Tg and len(W) >= REFINE_MIN_WORDS:
                        st = np.argsort(sc)[::-1][:REFINE_TOP]
                        cp = D.Cipher(cs)
                        out, profs = D.refine_batch(W, cp, st)
                        gains = [D.summarise(W, cp, int(s_), out[j], profs[j], D.DEFAULTS["pen"], mu, sd)["gain"]
                                 for j, s_ in enumerate(st)]
                        near = [g for s_, g in zip(st, gains) if abs(int(s_) - s_true) <= FOUND_REFINE_WIN]
                        best_gain = max(near) if near else None
                        f_ref = bool(best_gain is not None and best_gain >= Tg[t])
                    rows.append({"z_top": round(float(z[top]), 3), "top_near_true": abs(top - s_true) <= FOUND_SLIDE_WIN,
                                 "z_true": round(float(z[max(0, s_true - 12): s_true + 13].max()), 3),
                                 "gain_near_true": best_gain, "found_slide": f_slide, "found_refine": f_ref,
                                 "found": f_slide or f_ref})
                fo.write(json.dumps({"identifier": ident, "tier": it["tier"], "target": t, "r_total": m["r_total"],
                                     "g": m["g"], "bin": m["bin"], "n": len(rows),
                                     "found": sum(r["found"] for r in rows), "trials": rows}) + "\n")
                fo.flush()
            print(ident, round(time.time() - t0), flush=True)


R_CLOSE = 0.0125           # closure needs measured OCR rate <= 1.25% (the M8.8 rule)


def band(power, r_ok):
    if power is None:
        return "not tested"
    if power >= 0.80:
        return "closed" if r_ok else "evidence against"
    return "evidence against" if power >= 0.50 else "too weak to decide"


def cmd_freeze(args):
    """Freeze thresholds, the OCR model, control power and the band rule before the real pass."""
    items = json.loads((DER / "items.json").read_text())
    wn = json.loads((DER / "wordnull.json").read_text())
    un = json.loads((PC_OUT / SOURCE / "thresholds.json").read_text())
    P = [json.loads(x) for x in (DER / "power.jsonl").read_text().splitlines()]
    K = refine_K(items)
    by_item = {(p["identifier"], p["target"]): p for p in P}
    words = {it["identifier"]: it["n_words"] for it in items}
    tiers = {}
    for tier in ("A", "B", "C", "all"):
        its = [it for it in items if tier == "all" or it["tier"] == tier]
        tiers[tier] = {"items": len(its), "words": sum(it["n_words"] for it in its),
                       "words_r_ok": sum(it["n_words"] for it in its if it["ocr"]["r_total"] <= R_CLOSE), "targets": {}}
        for t in ("B3", "B1", "B1_part2"):
            ps = [by_item[(it["identifier"], t)] for it in its if (it["identifier"], t) in by_item]
            n = sum(p["n"] for p in ps)
            k = sum(p.get("found", 0) for p in ps)
            ns = sum(1 for p in ps if p["n"] == 0)
            pw = k / n if n else None
            r_ok = tiers[tier]["words_r_ok"] >= 0.8 * tiers[tier]["words"]
            tiers[tier]["targets"][t] = {"trials": n, "found": k, "power": round(pw, 3) if pw is not None else None,
                                         "ci95": wilson(k, n) if n else None, "items_too_short": ns,
                                         "found_slide": sum(sum(r["found_slide"] for r in p["trials"]) for p in ps if p["n"]),
                                         "found_refine_only": sum(sum(r["found_refine"] and not r["found_slide"] for r in p["trials"])
                                                                  for p in ps if p["n"]),
                                         "band_if_no_hit": band(pw, r_ok)}
    exact = {}
    pe = DER / "power_exact.jsonl"
    if pe.exists():
        PE = [json.loads(x) for x in pe.read_text().splitlines()]
        for tier in ("A", "B", "C", "all"):
            for t in ("B3", "B1", "B1_part2"):
                ps = [p for p in PE if p["target"] == t and p["n"] and (tier == "all" or p["tier"] == tier)]
                n, k = sum(p["n"] for p in ps), sum(p["found"] for p in ps)
                exact.setdefault(tier, {})[t] = {"found": k, "trials": n, "power": round(k / n, 3) if n else None,
                                                 "ci95": wilson(k, n) if n else None}
    bins = {}
    for p in P:
        if not p["n"]:
            continue
        b = bins.setdefault(p["bin"], {}).setdefault(p["target"], [0, 0])
        b[0] += p["found"]
        b[1] += p["n"]
    out = {"frozen_at": time.strftime("%Y-%m-%d %H:%M:%S %Z"), "workstream": "M8.32 phase 2",
           "targets": {"B3": "618 numbers, max 975", "B1": "520 numbers, max 2906",
                       "B1_in_key": "B1's numbers <= 1312 (Beale's DoI length)",
                       "B1_part2": "B1[206:], 314 numbers, max 2906 (B1[207:] is the same sequence less its first number: "
                                   "at every start its decode is B1 part 2's less one letter, so it is not scanned separately)"},
           "thresholds": {"word_letter_alpha_backward_z": Z_WORD,
                          "word_family_null": wn,
                          "unit_families": {k: {"N_family": v["N_family"], "threshold": v["threshold"]}
                                            for k, v in un["families"].items()},
                          "refine": {"min_words": REFINE_MIN_WORDS, "top_starts": REFINE_TOP, "K": K,
                                     "gain_threshold_a0.01": gain_threshold(K)},
                          "h235": "p <= 0.01 / number of tests (M8.4b's pre-registered rule, as period_corpora)"},
           "ocr_model": {"bins": [{"nonlex_from": lo, "nonlex_to": hi, "split_merge_per_word": sm, "garble": g}
                                  for lo, hi, sm, g in OCR_BINS],
                         "calibration": "data/derived/bookseller_keys/ocr_calibration.json (112 IA volumes, M8.6 DoI printings)"},
           "power": {"per_tier": tiers, "per_ocr_bin": {b: {t: {"found": v[0], "n": v[1], "power": round(v[0] / v[1], 3)}
                                                            for t, v in d.items()} for b, d in sorted(bins.items())},
                     "trials_per_item_target": TRIALS,
                     "exact_count_no_slips": exact},
           "band_rule": "per tier and target: closed if pooled power >= 0.80 and >= 80% of the tier's words come from "
                        "items with modeled OCR r_total <= 1.25%; evidence against if power >= 0.50 (or >= 0.80 with "
                        "noisier OCR); too weak to decide below 0.50. Any z >= 7, unit z >= its family threshold, or "
                        "gain >= the gain threshold goes to acceptance rule A2 (held-out halves) and the rest of A1-A7.",
           "items": [{"identifier": it["identifier"], "tier": it["tier"], "n_words": it["n_words"],
                      "ocr": it["ocr"], "nonlex": it["nonlex"],
                      "power": {t: (by_item.get((it["identifier"], t)) or {}).get("found") for t in ("B3", "B1", "B1_part2")}}
                     for it in items]}
    FROZEN.write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps({k: v for k, v in out.items() if k not in ("items",)}, indent=1, default=float)[:6000])


def cmd_scan(args):
    """The real pass: period_corpora's per-document scan on every item (outputs under our folder)."""
    if not FROZEN.exists():
        raise SystemExit("freeze first")
    from beale import period_corpora as PC
    PC.OUT = PC_OUT
    PC.STOP = PC_OUT / "STOP"
    return PC.run_scan(SOURCE, str(RAW), kind="ia_txt")


def cmd_extra(args):
    """The real pass, our two families: backwards word counts and slip refinement (K = 0, top 3)."""
    if not FROZEN.exists():
        raise SystemExit("freeze first")
    from beale import drift_refine as D
    from beale.gutenberg_scan import TARGETS
    from beale.m6_keysearch import P4, slide_scores
    fz = json.loads(FROZEN.read_text())
    Tg = fz["thresholds"]["refine"]["gain_threshold_a0.01"]
    q = TARGETS["quad"]
    outp = DER / "extra.jsonl"
    done = {json.loads(x)["identifier"] for x in outp.read_text().splitlines()} if outp.exists() else set()
    with outp.open("a") as fo:
        for ident, tier, key, path in fetched_items():
            if ident in done:
                continue
            S_ = word_streams(path)
            rec = {"identifier": ident, "tier": tier, "backward": {}, "refine": {}, "flags": []}
            for sname in ("back_hs1", "back_hs2"):
                W = S_[sname]
                for t in STREAM_TARGETS[sname]:
                    c = q[t]
                    if len(W) < int(c.max()) + 10:
                        continue
                    z = _z(slide_scores(W, c, P4))
                    b = int(np.argmax(z))
                    rec["backward"][f"{sname}_{t}"] = {"z": round(float(z[b]), 3), "start_from_end": b + 1,
                                                       "decode": "".join(chr(97 + int(x)) for x in W[b + c - 1][:60])}
                    if z[b] >= Z_WORD:
                        rec["flags"].append({"family": "backward", "stream": sname, "target": t, "z": float(z[b])})
            for sname in ("hs1", "hs2"):
                W = S_[sname]
                if len(W) < REFINE_MIN_WORDS:
                    continue
                for t in ("B3", "B1_part2"):
                    cp = D.Cipher(q[t])
                    sc = slide_scores(W, cp.c, P4)
                    mu, sd = float(sc.mean()), float(sc.std())
                    st = np.argsort(sc)[::-1][:REFINE_TOP]
                    out, profs = D.refine_batch(W, cp, st)
                    rs = [D.summarise(W, cp, int(s_), out[j], profs[j], D.DEFAULTS["pen"], mu, sd) for j, s_ in enumerate(st)]
                    best = max(rs, key=lambda r: r["gain"])
                    rec["refine"][f"{sname}_{t}"] = {k: (round(best[k], 3) if isinstance(best[k], float) else best[k])
                                                     for k in ("start", "z_raw", "z_const", "z_ref", "gain", "slips")} | \
                        {"decode": best["decode"][:80]}
                    if best["gain"] >= Tg[t]:
                        rec["flags"].append({"family": "refine", "stream": sname, "target": t, "gain": best["gain"],
                                             "start": best["start"]})
            fo.write(json.dumps(rec) + "\n")
            fo.flush()
            print(ident, len(rec["flags"]), flush=True)


def prereg_md():
    """The Pre-registration section of results/bookseller_keys.md, from frozen.json."""
    fz = json.loads(FROZEN.read_text())
    th = fz["thresholds"]
    wn = th["word_family_null"]
    L = [f"## Pre-registration (frozen {fz['frozen_at']}, before any real cipher was scored on these texts)", "",
         f"Frozen file: `data/derived/bookseller_keys/frozen.json`. Targets: B3 (618 numbers, max 975), B1 (520, max 2,906), "
         f"B1 numbers <= 1312, B1 part 2 = `B1[206:]` (314 numbers, max 2,906). `B1[207:]` is the same sequence less its "
         f"first number: at every start its decode is B1 part 2's less one letter, so it is not scanned separately.", "",
         "**Thresholds** (family-wise alpha = 0.01):",
         f"- Word counts (sliding quadgram and alphabet walk; hyphenated = 1 and = 2 words; line-end pieces separate; "
         f"**backwards**), letter counts: **z >= {th['word_letter_alpha_backward_z']}**, the Gutenberg-scan threshold, reused: "
         f"same statistics on a family over 400 times smaller. Checked on this corpus: {wn['rounds']} rounds of shuffled B3, B1, "
         f"B1 part 2 through the whole word family ({wn['family_starts_per_round']:,} starts per round) give a family maximum of "
         f"{wn['max']} (per round: {', '.join(str(x) for x in wn['family_max_per_round'])}).",
         "- Printed-line units (`period_corpora.null_family` on these texts): " + "; ".join(
             f"{k}: N = {v['N_family']:,}, T = {v['threshold']}" for k, v in th["unit_families"].items()) + ".",
         f"- Slip refinement (`drift_refine`, items of >= {th['refine']['min_words']:,} words, top {th['refine']['top_starts']} raw "
         f"starts per target and hyphen convention, K = {th['refine']['K']}): gain >= {th['refine']['gain_threshold_a0.01']} "
         f"(drift_refine's null tail at this K).",
         "- H235 item numbers: p <= 0.01 / number of tests (M8.4b's rule).",
         "- Anything at or above a threshold goes to acceptance rule A2 (held-out halves) and then A1-A7 before it means anything.", "",
         "**OCR model** (each item's own error rate, estimated from its text): the share of non-lexicon words puts the item in a bin; "
         "the bin's 75th-percentile split + merge rate and initial-letter garble rate come from the 112 Internet Archive volumes "
         "whose Declaration pages M8.6 (DoI printings) aligned to the true text (`ocr_calibration.json`); r_total = (split + merge) / 0.71 "
         "(the newspapers event mix: split 0.50, merge 0.21, drop 0.15, insert 0.14).", "",
         "| Non-lexicon share | Split + merge per word | Initial garble |", "|---|---|---|"]
    for b in fz["ocr_model"]["bins"]:
        L.append(f"| {b['nonlex_from']}-{b['nonlex_to']} | {b['split_merge_per_word']} | {b['garble']} |")
    L += ["", f"**Control power** ({fz['power']['trials_per_item_target']} planted keys per item and target, keyed on the item's own "
          "text with Beale-style slips and B-cipher number weights, the item re-noised at its modeled OCR rate, scanned as the real "
          "pass scans: found = sliding z >= 7 within 12 words of the true start, or a top-3 start within 50 words refining to gain "
          ">= the threshold):", "", "| Tier | Items | Words | Target | Found / trials | Power (95% CI) | Band if no hit |",
          "|---|---|---|---|---|---|---|"]
    for tier, d in fz["power"]["per_tier"].items():
        for t, v in d["targets"].items():
            ci = v["ci95"] or ["-", "-"]
            L.append(f"| {tier} | {d['items']} | {d['words']:,} | {t} | {v['found']} / {v['trials']} | "
                     f"{v['power']} ({ci[0]}-{ci[1]}) | {v['band_if_no_hit']} |")
    ex = fz["power"].get("exact_count_no_slips") or {}
    if ex:
        L += ["", "For reference, the same trials with an exactly counted key (no numbering slips; OCR noise only): " + "; ".join(
            f"tier {tier}: " + ", ".join(f"{t} {v['found']}/{v['trials']} ({v['power']})" for t, v in d.items())
            for tier, d in ex.items()) + ". Bands use the slipped-key power above."]
    L += ["", "Power by OCR bin: " + "; ".join(f"{b}: " + ", ".join(f"{t} {v['found']}/{v['n']}" for t, v in d.items())
                                                for b, d in fz["power"]["per_ocr_bin"].items()) + ".", "",
          "**Band rule:** " + fz["band_rule"], ""]
    return "\n".join(L)


def cmd_report(args):
    """Real maxima per family and target, threshold crossings, bands per tier and target."""
    fz = json.loads(FROZEN.read_text())
    unit_thr = {k: v["threshold"] for k, v in fz["thresholds"]["unit_families"].items()}
    tier_of = {i: t for i, t, _, _ in fetched_items()}
    res = [json.loads(x) for x in (PC_OUT / SOURCE / "results.jsonl").read_text().splitlines()]
    hits = [json.loads(x) for x in (PC_OUT / SOURCE / "hits.jsonl").read_text().splitlines()] \
        if (PC_OUT / SOURCE / "hits.jsonl").exists() else []
    extra = [json.loads(x) for x in (DER / "extra.jsonl").read_text().splitlines()]
    mx = {}

    def upd(fam, t, z, ident):
        if z is None:
            return
        k = (fam, t)
        if k not in mx or z > mx[k][0]:
            mx[k] = (round(float(z), 3), ident, tier_of.get(ident))
    for r in res:
        for fam in ("quad", "quad_hs", "quad_eol", "alpha", "alpha_hs", "alpha_eol", "letters"):
            for t, v in (r.get(fam) or {}).items():
                upd(fam, t, (v or {}).get("z"), r["id"])
        for uk, ur in (r.get("units") or {}).items():
            for t, v in (ur.get("cont") or {}).items():
                upd(f"unit_{uk}_cont", t, v.get("z"), r["id"])
            for k, v in (ur.get("restart") or {}).items():
                upd(f"unit_{uk}_restart", k.split("_", 1)[1], v.get("best_z"), r["id"])
    for e in extra:
        for k, v in e["backward"].items():
            p_ = k.split("_")
            upd("_".join(p_[:2]), "_".join(p_[2:]), v["z"], e["identifier"])
        for k, v in e["refine"].items():
            upd("refine_gain_" + k.split("_")[0], k.split("_", 1)[1], v["gain"], e["identifier"])
    above = [h for h in hits if h.get("above_threshold") or (h.get("z", 0) >= Z_WORD and "above_threshold" not in h)]
    above += [dict(f, identifier=e["identifier"]) for e in extra for f in e["flags"]]
    h235 = [(r["id"], x) for r in res for x in (r.get("h235") or []) if isinstance(x, dict) and x.get("flag")]
    errs = [r["id"] for r in res if r.get("status") == "error"]
    out = {"n_scanned": len(res), "errors": errs, "maxima": {f"{k[0]}|{k[1]}": v for k, v in sorted(mx.items())},
           "unit_thresholds": unit_thr, "above_threshold": above, "h235_flags": h235, "n_hits_logged": len(hits)}
    (DER / "real_summary.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out, indent=1, default=float)[:8000])


def cmd_prereg(args):
    print(prereg_md())


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in ("extract", "dedupe", "sample", "titles", "candidates", "resolve", "manifest", "fetch", "ocrcal",
                 "prep", "wordnull", "unitnull", "power", "freeze", "scan", "extra", "report", "prereg"):
        q = sp.add_parser(name)
        if name == "sample":
            q.add_argument("--seed", type=int, default=TEST_SEED)
        if name == "wordnull":
            q.add_argument("--rounds", type=int, default=10)
        if name == "power":
            q.add_argument("--seed", type=int, default=8320)
            q.add_argument("--slips", type=int, default=1)
    a = ap.parse_args(argv)
    globals()["cmd_" + a.cmd](a)


if __name__ == "__main__":
    main()
