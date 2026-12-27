"""What Americans read in 1880-1886 about buried treasure, ciphers, puzzles and treasure pamphlets.

Background research for the Beale pamphlet (Lynchburg, April 1885, fifty cents). This is a search of
texts already on disk; nothing is scored against the ciphers.

Stages (each run with -I, because the texts are untrusted downloads):

  scan [--years 1880,1881]  American Stories archives (S62), streamed; one gzip JSONL of candidate
                            articles per archive plus a JSON of denominators. Resumable per archive.
  va                        The Virginia pages of Chronicling America's own OCR (S41), which, unlike
                            American Stories, include the advertisements.
  extra                     The X_ categories (follow-up questions) over what was scanned before they existed.
  books                     Library of Congress (S63) and British Library (S65) books to 1890: titles, and
                            passages that describe a book cipher or join a treasure with a cipher.
  counts                    Machine counts per year for every category (all titles; Virginia titles).
  show CAT                  Print candidates of a category, one per reprint cluster, for reading
                            (--sample draws the clusters at random, --seed 1885).
  strict                    The same for the strict buried-treasure filter.
  joined                    Strict passages with a map, letter, cipher or old paper near the treasure.
  grep REGEX                Search the candidate texts.

The unit is the American Stories "article", which is a text box or a group of boxes: often one story,
sometimes a whole column of short items. Matches are therefore passages, and the reading is of the
passage around the match.
"""
import argparse
import gzip
import json
import random
import re
import sys
import tarfile
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/raw/american_stories"
VA_TEXT = ROOT / "data/derived/newspapers/text"
VA_META = ROOT / "data/derived/newspapers/meta/manifest_1880_summary.json"
OUT = ROOT / "data/derived/pamphlet_context"
YEARS = range(1880, 1887)
MEMBER = re.compile(r"^faro_(\d{4})/(\d{4}-\d{2}-\d{2})_p([0-9A-Za-z]{1,6})_([a-z]{0,3}\d{8,10})_[0-9A-Za-z_]+\.json$")
MAX_MEMBER = 50_000_000
LOWER = {i: i + 32 for i in range(65, 91)}
_HYPH = re.compile(r"-[ \t]*\n\s*(?=[a-z])")


def log(*a):
    msg = time.strftime("%Y-%m-%d %H:%M:%S ") + " ".join(str(x) for x in a)
    print(msg, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "run.log").open("a") as f:
        f.write(msg + "\n")


def norm(s):
    return " ".join((_HYPH.sub("", s) if "-" in s else s).split())


def low(s):
    l = s.lower()
    return l if len(l) == len(s) else s.translate(LOWER)   # offsets in the two strings must agree


# --------------------------------------------------------------------------------- patterns
# (category, stems of which one must be present, regex). All run on lower-cased text.
TRS = r"trea[s5][nu][rn]es?(?!r|y)"
HID = (r"(?:buried|bury|burying|hidden|hid|hide|hiding|conceal\w*|secret(?:ed|e|ing)|unearth\w*|bur[il1]ed|exhum\w*|"
       r"cach[eé]d?|dug|digg\w+|excavat\w+|plow\w*|plough\w*)")
MONEY = (r"(?:gold|silver|money|coins?|doubloons?|specie|bullion|fortune|wealth|riches|dollars|guineas|sovereigns|"
         r"jewels|pieces of eight|pot of|chest|\$ ?\d[\d,]+)")
CIPH = r"(?:(?<!de)c[iyl1]p(?:h|b|li)[ec]rs?\b|cr[yv]ptogra\w*|cr[yv]ptonym\w*|steganogra\w*)"


def near(a, b, n):
    return f"(?:{a}).{{0,{n}}}?(?:{b})|(?:{b}).{{0,{n}}}?(?:{a})"


BEALE = r"\bbea[il1t]e?[e]?[s']{0,2}\b"
CATS = [
    # the pamphlet itself
    ("P_beale", ("beal", "beai", "beate", "bea1"),
     near(r"\bbea(?:le|ie|te|1e|ll|l)(?:'?s)?\b",
          r"papers?\b(?! mill)|treasure\b|ciph|cypher|pamphlet|buried|\bmss\b|manuscript|hidden|\bvault", 80)),
    ("P_buford", ("buford", "bnford", "bufoid", "burford"),
     near(r"\bb[un]r?fo[ri]d'?s?\b", r"treasure\b|ciph|cypher|buried|\bbury|hidden|\bvault|\bgold\b|tavern|pamphlet", 150)),
    ("P_morriss", ("morris",),
     near(r"\bmorriss?\b", r"treasure\b|ciph[eo]r|cypher|pamphlet|buried (?:gold|silver|money)", 120)),
    ("P_ward", ("b. ward", "b ward", "b, ward", "b.ward"),
     near(r"\bj(?:as|ames)?[.,]? ?b[.,]? ward\b", r"treasure|ciph|pamphlet|lynchburg|fifty cents|50 cents|campbell", 400)),
    ("P_bedford", ("bedford",),
     near(r"\bbedford\b", r"treasure\b|ciph[eo]r\b|cypher|(?:buried|hidden) (?:gold|silver|money|wealth|fortune)", 200)),
    ("P_otter", ("otter", "blue ridge", "goose creek"),
     near(r"peaks? of otter|blue ridge|goose creek", r"treasure\b|(?:buried|hidden) (?:gold|silver|money|wealth|fortune)", 300)),
    ("P_lynchburg", ("lynchburg", "lynchbnrg"),
     near(r"lynchb[un]rg", r"treasure\b|ciph[eo]r\b|cypher|pamphlet|(?:buried|hidden) (?:gold|silver|money|wealth|fortune)", 250)),
    ("P_doi", ("declaration of independence",),
     near(r"declaration of independence", r"ciph[eo]rs?\b|cypher|cryptogra|secret writing|treasure\b", 400)),
    ("P_1819", ("1819", "1821", "eighteen"),
     r"treasure.{0,60}(?:1819|1821)|1819 and 1821|buried in 18(?:19|20|21|22)\b"),
    # buried treasure
    ("T_treasure", ("treas",), near(TRS, HID + r"|lost|sunken|pirate\w*|kidd|lafitte|spanish|spaniard\w*|indian|aztec|"
                                    r"search|seek\w*|hunt\w*|finder|trove|found|discover\w*|recover\w*|map|chart|legend", 80)),
    ("T_phrase", ("treasur",), r"(?:buried|hidden|sunken|concealed|lost|secret|pirates?'?s?|kidd'?s|spanish|indian|old) treasures?\b|"
                               r"treasure(?:[- ](?:trove|seek\w*|hunt\w*|digg\w*|find\w*|ship|chest|box|vault|cave))"),
    ("T_money", ("buri", "hidden", "dug", "digging", "unearth", "plow", "plough", "conceal", "secreted"),
     r"(?:buried|hidden|concealed|secreted|unearthed|dug up|digging for|plowed up|ploughed up|digging up) "
     r"(?:\w+[ ,]+){0,6}?" + MONEY + r"|" + MONEY + r" (?:\w+[ ,]+){0,6}?(?:buried|hidden|concealed|secreted|unearthed|dug up|plowed up|ploughed up)"),
    ("T_kidd", ("kidd", "lafitte", "laffitte", "lafite", "blackbeard", "black beard"),
     r"capt(?:ain|\.|,)? (?:\w+ )?kidd\b|\bkidd'?s? (?:buried|treasure|gold|money|chest)|robert kidd|\blaf+it+e\b|black ?beard"),
    ("T_confed", ("confederate",), r"confederate (?:gold|specie|treasure\b|treasury|coin)|" + near(r"confederate|jeff(?:erson)?\.? davis", r"(?:buried|hidden) (?:\w+ ){0,3}(?:gold|silver|money|specie|treasure\b|coin)", 200)),
    ("T_mine", ("lost ",), r"\blost (?:\w+ ){0,3}(?:mines?|lode|ledge|diggings|cabin|bonanza)\b"),
    ("T_moneydig", ("money dig", "money-dig", "gold dig", "divining", "mineral rod", "treasure"),
     r"money[- ]digg\w+|divining[- ]rod|mineral[- ]rod|(?:spirit|medium|clairvoyant|seance|dream\w*|ghost).{0,200}(?:treasure\b|buried (?:gold|silver|money))|"
     r"(?:treasure\b|buried (?:gold|silver|money)).{0,200}(?:spirit medium|spiritualist|clairvoyant|seance|dreamed|dreamt|ghost|fortune[- ]teller|divin)"),
    # ciphers
    ("C_cipher", ("ciph", "cyph", "cryp", "clph", "steganog"), CIPH),
    ("C_code", ("secret", "code"), r"secret (?:writing|alphabet|code|language|characters)|(?:telegraph\w*|cable|private|secret) code\b|code (?:book|word|message|telegram|dispatch)"),
    ("C_book", ("ciph", "cyph", "cryptog", "secret writing", "secret correspondence", "secret code"),
     near(CIPH + r"|secret (?:writing|correspondence|code)", r"(?:dictionary|bible|testament|(?:the|same|a|certain|some) (?:book|volume)|edition).{0,200}\b(?:page|line|word)s?\b|"
          r"\b(?:page|line|word)s?\b.{0,200}(?:dictionary|bible|testament|book|volume|edition)|numbers? (?:of|each|every|the) (?:the )?words?|number(?:ed|ing) the words", 400)),
    ("C_poe", ("gold bug", "gold-bug", "goldbug"), r"(?:poe'?s?|legrand|cipher|cryptogr\w+|edgar).{0,300}gold[- ]?bug|gold[- ]?bug.{0,300}(?:poe\b|legrand|cipher|cryptogr|edgar|treasure)"),
    # treasure joined to a cipher or an old paper
    ("J_cipher", ("treas", "buri", "gold", "hidden"),
     near(TRS + r"|(?:buried|hidden) (?:\w+ ){0,3}(?:gold|silver|money|wealth|fortune|coin)",
          CIPH + r"|hieroglyph\w*|secret writing|strange characters|mysterious (?:characters|marks|writing|figures)|decipher\w*", 700)),
    ("J_paper", ("treas", "buri", "hidden"),
     near(TRS + r"|(?:buried|hidden) (?:\w+ ){0,3}(?:gold|silver|money|wealth|fortune|coin)",
          r"parchment|\b(?:old|rude|rough|faded|musty|mysterious|yellow|ancient) (?:\w+ ){0,2}(?:map|chart|papers?|letters?|documents?|manuscript|diagram|memorandum|diary)|"
          r"\b(?:chart|map|diagram|plat|drawing) (?:of|showing|giving|marking|locating|describing|indicating|purporting)|dying (?:sailor|pirate|spaniard|mexican|man|confession)|"
          r"(?:written )?directions (?:for|to|how) (?:\w+ )?(?:find|locat)\w*|papers? (?:describing|giving|showing|telling|locating)", 400)),
    # treasure for sale, companies, swindles
    ("S_sale", ("treas",), near(r"(?:buried|hidden|lost|pirate'?s?|sunken|kidd'?s) (?:\w+ ){0,2}treasures?|treasure[- ]?(?:trove|seek\w*|hunt\w*|digg\w*)",
                                r"pamphlet|\bcents\b|\bcts\b|per copy|a copy|for sale|\bcircular|\bshares?\b|stock ?holders?|capital stock|incorporat\w+|joint[- ]stock|compan(?:y|ies)\b|subscri\w+|certificate", 300)),
    ("S_spanish", ("spanish", "spain", "madrid", "barcelona"), r"spanish (?:prisoner|swindle|bank|dodge|treasure)|"
     + near(r"spain|spanish|madrid|barcelona|cuba", r"swindl\w+|bunco|bunko|confidence (?:game|man|men|trick)", 250) + r".{0,400}(?:treasure|buried|prison|trunk|daughter)"),
    ("S_swindle", ("swindl", "bunko", "bunco", "fraud", "sharper", "duped", "victim", "hoax"),
     near(TRS + r"|buried (?:gold|silver|money)", r"swindl\w+|bun[ck]o|fraud\w*|sharpers?|dupe[ds]?|hoax\w*|humbug|fleec\w+|confidence (?:game|man|men|trick)", 300)),
    # pamphlets and prices
    ("M_pamphlet", ("pamphlet", "brochure", "booklet", "page book"),
     near(r"pamphlets?|brochures?|booklets?|page book", r"(?:\b\d{1,2}|\bfive|\bten|\bfifteen|\btwenty|\btwenty[- ]five|\bthirty|\bfifty|\bseventy[- ]five) ?(?:cents?\b|cts?\b|c\b)|\bone dollar|\$ ?1\b|per copy|a copy", 200)),
    ("M_fifty", ("fifty cents", "50 cents", "50 cts", "50 ct", "50c"),
     near(r"pamphlets?|\bbooks?\b|brochures?|booklets?|paper covers?|\bpages\b|by mail|postpaid|post[- ]paid", r"fifty cents|\b50 ?(?:cents|cts?\b|c\b)", 150)),
    # puzzles
    ("Z_column", ("puzzl", "enigma", "charade", "rebus", "anagram", "acrostic", "riddle", "conundrum", "cryptogram"),
     r"(?:our |the )?puzzle (?:column|box|corner|department|drawer|page|editor|book)|puzzledom|puzzlers?\b|(?:numerical|geographical|biblical|historical|literary|charade|hidden|cross[- ]word|crossword) enigma|"
     r"enigma no|puzzle no|answers? to (?:last week'?s |the )?(?:puzzle|enigma|charade|riddle|conundrum)\w*|double acrostic|word[- ]square|decapitations?\b|"
     r"i am composed of \w+[- ]?\w* letters|composed of \w+ letters"),
    ("Z_prize", ("puzzl", "enigma", "rebus", "guess", "word contest", "largest number of words", "longest verse"),
     near(r"puzzles?\b|enigma|rebus|largest (?:number|list) of (?:english )?words|word contest|guess(?:ing|es)?|longest verse",
          r"\bprizes?\b|\$ ?\d+ (?:in )?(?:cash|gold|reward)|gold watch|will be (?:paid|given|awarded) to the", 200)),
    ("Z_fifteen", ("fifteen", "15 puzzle", "gem puzzle", "13-15", "15-14", "13 15 14"),
     r"(?:fifteen|gem|15|boss)[- ]puzzle|puzzle of (?:fifteen|15)|13[-, ]+15[-, ]+14|13[-, ]+14[-, ]+15 puzzle|\"fifteen\""),
    ("Z_pigs", ("pigs in clover", "puzzle"), r"pigs in clover|(?:toy|new|chinese|ring|wire|block|picture|dissected|trade|advertising) puzzles?\b"),
]
RX = [(c, s, re.compile(p)) for c, s, p in CATS]

# Added 2026-12-22 for the coordinator's follow-up questions. Archives scanned before these existed
# (1880-1882) and the Virginia pages get them in a second, shorter pass (stage `extra`).
X_CATS = [
    ("X_donnelly", ("donnelly", "donnely", "baconian"),
     near(r"donnell?y", r"shak[es]*p[a-z]*r\w*|bacon\b|baconian|ciph[eo]r|cypher|cryptogra\w*", 500)
     + r"|baconian (?:theory|cipher|cypher|authorship)"),
    ("X_notice", ("pick and shovel", "bufords", "buford's", "or starve", "coomes", "watts", "treasure buried in", "buried treasure", "the beale"),
     r"strike (?:out )?for b[un]f[oe]rd|grow rich or|rich or starve|buy a (?:book|pamphlet|copy).{0,80}(?:pick|shovel|dig)|pick and shovel.{0,120}(?:book|pamphlet|buford|treasure|bedford)|"
     r"treasure buried in (?:bedford|virginia|the blue)|buried treasure.{0,300}(?:bedford|lynchburg)|(?:bedford|lynchburg).{0,300}buried treasure|"
     r"\bj[.,]? ?r[.,]? coomes|\bw[.,]? ?w[.,]? watts.{0,200}(?:pamphlet|treasure|book|cents|cts)|the beale (?:papers|treasure|pamphlet|cipher|story|letters)"),
    ("X_lockkey", ("lock and key", "speight"),
     r"speight.{0,200}lock and key|lock and key.{0,200}speight|[\"'\u201c]under lock and key|under lock and key[\"'\u201d]|"
     r"lock and key.{0,80}(?:a novel|by t|serial|library|seaside|author of|cents|chapter)|(?:novel|story|serial|library|seaside|entitled|chapter).{0,80}under lock and key"),
    ("X_places", ("dungeon rock", "oak island", "hussar", "money pit", "gardiner's island", "gardiners island"),
     r"dungeon rock|money pit|" + near(r"oak island|hussar|gardiner'?s island", r"treasure\b|\bgold\b|specie|guineas|\bshares?\b|stock ?holders?|compan(?:y|ies)|pamphlet|kidd\b|wreck\w*|sunken|buried", 300)),
    ("X_company", ("kidd", "treasure"),
     near(r"kidd\b|kidd's|pirate'?s'? (?:gold|treasure)|buried treasure|hidden treasure|sunken treasure|treasure (?:ship|hunt\w*|seek\w*|digg\w*)",
          r"\b(?:treasure|digging|kidd|wrecking|salvage|dredging|excavating) company|\bshares\b|stock ?holders?|capital stock|company (?:was|has been|is being|is) (?:formed|organized|incorporated)|joint[- ]stock|pamphlet", 400)),
    ("X_letter", ("treasure", "buried", "chest", "trunk"),
     near(r"prison\b|prisoner\b|\bjail\b|convict\b|dungeon|fortress|spain|spanish|mexic\w+|cuba|havana|madrid|barcelona",
          r"buried (?:\w+ ){0,3}(?:treasure|chest|box|trunk|gold|money|silver|fortune|bonds)|(?:treasure|chest|trunk|money|fortune|gold) (?:\w+ ){0,5}(?:buried|hidden|concealed|secreted)", 350)),
    ("X_dictionary", ("dictionar", "numbering", "numbered", "key is a book", "key was a book"),
     near(r"dictionar(?:y|ies)", r"ciph[eo]rs?\b|cypher|cryptogra\w*|secret (?:code|writing|correspond\w*|message|language|dispatch\w*)|dispatch(?:es)? in|telegraph\w* code", 350)
     + r"|key (?:is|was|being|to it is|to it was) (?:\w+ ){0,3}(?:book|volume|bible|dictionary)|(?:number(?:ing|ed)|numbers? to) (?:all |each of |each |every |of |off )?(?:the )?(?:words?|letters)\b.{0,200}(?:ciph|cyph|secret|key|code)|"
     r"(?:ciph|cyph|secret|cryptog).{0,300}(?:number(?:ing|ed)|numbers? to) (?:all |each of |each |every |of |off )?(?:the )?(?:words?|letters)\b"),
]
X_ONLY = [(c, s, re.compile(p)) for c, s, p in X_CATS]
RX = RX + X_ONLY
ALL_STEMS = sorted({s for _, ss, _ in RX for s in ss})
MAX_SPANS = 6


def match_all(l):
    """Categories of one lower-cased text -> {cat: [(start, end), ...]}."""
    present = {s for s in ALL_STEMS if s in l}
    if not present:
        return {}
    out = {}
    for c, ss, rx in RX:
        if not any(s in present for s in ss):
            continue
        sp = []
        for m in rx.finditer(l):
            sp.append((m.start(), m.end()))
            if len(sp) >= MAX_SPANS:
                break
        if sp:
            out[c] = sp
    return out


# --------------------------------------------------------------------------------- scan
def scan_year(year, tag=""):
    out_p, meta_p = OUT / f"cand{tag}_{year}.jsonl.gz", OUT / f"meta{tag}_{year}.json"
    if out_p.exists() and meta_p.exists():
        return None
    tmp = OUT / f"cand{tag}_{year}.jsonl.gz.part"
    st, cats, seen, t0 = Counter(), Counter(), set(), time.time()
    per = defaultdict(Counter)
    titles = {}
    with tarfile.open(RAW / f"faro_{year}.tar.gz", "r|gz") as tf, gzip.open(tmp, "wt", compresslevel=3) as fo:
        for mem in tf:
            if not mem.isfile():
                continue
            m = MEMBER.match(mem.name)
            if not m or mem.size > MAX_MEMBER:
                st["skipped"] += 1
                continue
            if mem.name in seen:
                st["dup"] += 1
                continue
            seen.add(mem.name)
            try:
                d = json.loads(tf.extractfile(mem).read())
            except (ValueError, UnicodeDecodeError):
                st["bad_json"] += 1
                continue
            sid, lccn, date = mem.name.rsplit("/", 1)[-1][:-5], m.group(4), m.group(2)
            lc = d.get("lccn") if isinstance(d.get("lccn"), dict) else {}
            titles[lccn] = (str(lc.get("title") or "")[:200], str(lc.get("state") or "")[:60])
            st["scans"] += 1
            P = per[lccn]
            P["scans"] += 1
            for a in d.get("full articles") or []:
                if not isinstance(a, dict):
                    continue
                body = a.get("article") if isinstance(a.get("article"), str) else ""
                head = a.get("headline") if isinstance(a.get("headline"), str) else ""
                t = norm(head + " | " + body) if head else norm(body)
                st["articles"] += 1
                st["chars"] += len(t)
                P["articles"] += 1
                P["chars"] += len(t)
                hit = match_all(low(t))
                if hit:
                    st["cands"] += 1
                    for c in hit:
                        cats[c] += 1
                        P["cat_" + c] += 1
                    fo.write(json.dumps({"id": f"{sid}#{a.get('full_article_id')}", "lccn": lccn, "date": date,
                                         "page": m.group(3), "cats": hit, "text": t}) + "\n")
            if st["scans"] % 20000 == 0:
                log(f"scan {year}: {st['scans']} scans, {st['articles']} articles, {st['cands']} candidates, {time.time() - t0:.0f} s")
    tmp.rename(out_p)
    meta = {"year": year, "stats": dict(st), "cats": dict(cats), "secs": round(time.time() - t0),
            "titles": {k: {"title": titles[k][0], "state": titles[k][1], **per[k]} for k in per}}
    meta_p.write_text(json.dumps(meta))
    return meta


def cmd_scan(args):
    OUT.mkdir(parents=True, exist_ok=True)
    for y in ([int(x) for x in args.years.split(",")] if args.years else YEARS):
        m = scan_year(y)
        log(f"scan {y}: " + ("already done" if m is None else f"done, {m['stats']} in {m['secs']} s"))


# --------------------------------------------------------------------------------- Virginia pages (S41)
def windows(l, pad=700, max_spans=60):
    """Passages of a page: matches of all categories, merged where their padded windows touch."""
    present = {s for s in ALL_STEMS if s in l}
    sp = []
    for c, ss, rx in RX:
        if any(s in present for s in ss):
            for i, m in enumerate(rx.finditer(l)):
                if i >= max_spans:
                    break
                sp.append((m.start(), m.end(), c))
    sp.sort()
    out = []
    for a, b, c in sp:
        if out and a - pad <= out[-1][1] and b - out[-1][2] < 2500:
            out[-1][1] = max(out[-1][1], b + pad // 2)
            out[-1][3].append((a, b, c))
        else:
            out.append([max(0, a - pad), b + pad // 2, a, [(a, b, c)]])
    return out


def cmd_va(args, tag="va"):
    titles = {t["lccn"]: t["title"] for t in json.loads(VA_META.read_text())["titles"]}
    st, per, t0 = Counter(), defaultdict(Counter), time.time()
    with gzip.open(OUT / f"{tag}_cand.jsonl.gz", "wt", compresslevel=3) as fo:
        for d in sorted(VA_TEXT.iterdir()):
            for f in sorted(d.glob("188[0-6]-*.txt")):
                st["issues"] += 1
                for i, pg in enumerate(f.read_text(errors="replace").split("\n\f\n")):
                    t = norm(pg)
                    l = low(t)
                    P = per[(d.name, f.name[:4])]
                    P["pages"] += 1
                    P["chars"] += len(t)
                    st["pages"] += 1
                    st["chars"] += len(t)
                    for a, b, _, spans in windows(l):
                        b = min(len(t), b + 350)
                        cats = defaultdict(list)
                        for x, y, c in spans:
                            cats[c].append((x - a, y - a))
                        for c in cats:
                            P["cat_" + c] += 1
                            st["cat_" + c] += 1
                        fo.write(json.dumps({"id": f"{d.name}/{f.stem}/p{i + 1}@{a}", "lccn": d.name, "date": f.name[:10],
                                             "page": str(i + 1), "cats": cats, "text": t[a:b]}) + "\n")
    (OUT / f"{tag}_meta.json").write_text(json.dumps({"stats": st, "titles": titles, "per": {f"{k[0]}|{k[1]}": v for k, v in per.items()}}))
    log(f"{tag}: {dict(st)} in {time.time() - t0:.0f} s")


# --------------------------------------------------------------------------------- reading tools
def load(cat=None, va=False, years=None):
    x = bool(cat) and cat.startswith("X_")
    if va:
        fs = [OUT / ("vax_cand.jsonl.gz" if x else "va_cand.jsonl.gz")]
    else:
        fs = [OUT / f"cand_{y}.jsonl.gz" for y in (years or YEARS)] + ([OUT / f"candx_{y}.jsonl.gz" for y in (years or YEARS)] if x else [])
    for f in fs:
        if not f.exists():
            continue
        with gzip.open(f, "rt") as fh:
            it = iter(fh)
            while True:
                try:
                    ln = next(it)
                except (StopIteration, EOFError):       # EOFError: the file is still being written
                    break
                if cat and f'"{cat}"' not in ln:
                    continue
                r = json.loads(ln)
                if cat is None or cat in r["cats"]:
                    yield r


def title_map():
    t = {}
    for y in YEARS:
        p = OUT / f"meta_{y}.json"
        if p.exists():
            for k, v in json.loads(p.read_text())["titles"].items():
                if v["title"] or k not in t:
                    t[k] = (v["title"].split(" [volume]")[0] + " " + " ".join(re.findall(r"\([^)]*\)", v["title"])[:1]), v["state"])
    if VA_META.exists():
        for x in json.loads(VA_META.read_text())["titles"]:
            t.setdefault(x["lccn"], (x["title"], "Virginia"))
    return t


def passage(r, cat, pad=350):
    a, b = r["cats"][cat][0]
    return r["text"][max(0, a - pad):b + pad]


def shingles(s, k=4):
    w = re.findall(r"[a-z]{3,}", s.lower())
    return {" ".join(w[i:i + k]) for i in range(len(w) - k + 1)}


def cluster(rows, cat, pad=350, share=5):
    """Union-find over passages that share >= `share` 4-word shingles; shingles in > 400 passages are ignored."""
    par = list(range(len(rows)))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    inv = defaultdict(list)
    for i, r in enumerate(rows):
        for s in shingles(passage(r, cat, pad)):
            inv[s].append(i)
    pairs = Counter()
    for v in inv.values():
        if 1 < len(v) <= 400:
            for x in range(len(v)):
                for y in range(x + 1, min(len(v), x + 40)):
                    pairs[(v[x], v[y])] += 1
    for (x, y), n in pairs.items():
        if n >= share:
            par[find(x)] = find(y)
    g = defaultdict(list)
    for i in range(len(rows)):
        g[find(i)].append(i)
    return sorted(g.values(), key=lambda v: -len(v))


def fmt(r, cat, T, pad, n=None):
    t = T.get(r["lccn"], ("?", ""))
    return f"[{r['id']}] {t[0]} {r['date']} p{r['page']}" + (f" x{n}" if n else "") + "\n   " + passage(r, cat, pad)


def years_arg(args):
    return [int(y) for y in args.years.split(",")] if getattr(args, "years", None) else None


def cmd_show(args):
    T = title_map()
    rows = [r for r in load(args.cat, args.va, years_arg(args))]
    if args.match:
        rx = re.compile(args.match)
        rows = [r for r in rows if rx.search(passage(r, args.cat, args.mpad).lower())]
    if args.notmatch:
        rx = re.compile(args.notmatch)
        rows = [r for r in rows if not rx.search(passage(r, args.cat, args.mpad).lower())]
    g = cluster(rows, args.cat) if not args.nocluster else [[i] for i in range(len(rows))]
    print(f"{args.cat}: {len(rows)} passages, {len(g)} clusters")
    if args.sample:
        random.Random(args.seed).shuffle(g)
    for v in g[args.start:args.start + args.n]:
        print(fmt(rows[v[0]], args.cat, T, args.pad, len(v)))


def cmd_grep(args):
    T = title_map()
    rx = re.compile(args.regex)
    n = 0
    for r in load(None, args.va):
        l = low(r["text"])
        m = rx.search(l)
        if m:
            n += 1
            if n <= args.n:
                t = T.get(r["lccn"], ("?", ""))
                print(f"[{r['id']}] {t[0]} {r['date']} p{r['page']} {','.join(r['cats'])}\n   "
                      + r["text"][max(0, m.start() - args.pad):m.end() + args.pad])
    print("total", n)


# --------------------------------------------------------------------------------- books (S63, S65)
TITLE_RX = re.compile(r"treasure(?!r)|buried|hidden|cipher|cypher|cryptogra|steganogra|secret (?:writing|correspond|code|language)|"
                      r"puzzl|enigma|riddle|charade|conundrum|rebus|pirate|buccaneer|\bkidd\b|lost mine|money[- ]digg|divining|"
                      r"treasure[- ]trove|gold[- ]?(?:bug|hunt|seek)|telegraph(?:ic)? code|spanish prisoner")
BOOK_CIPH = re.compile(CIPH + r"|secret (?:writing|correspondence|communication)")
BOOK_CTX = re.compile(r"\b(?:dictionar\w+|bible|testament|(?:the|same|a|any|certain|some|printed|particular|agreed) (?:book|volume|work)|edition|copy of|declaration of independence|newspaper)\b")
BOOK_NUM = re.compile(r"\b(?:the|of|which|each|every|what|first|same|corresponding|number of|numbers? (?:the|each|every)) ?(?:the )?(?:page|line|word|column)s?\b")
TREAS_CIPH = re.compile(near(r"treasure(?!r|y)|buried (?:gold|silver|money)|hidden (?:gold|silver|money|wealth)", CIPH + r"|secret writing|hieroglyph\w*", 500))


def book_cipher_spans(l):
    """Places where a cipher word stands within 450 characters of a book word and of a page/line/word word."""
    out, last = [], -10 ** 9
    for m in BOOK_CIPH.finditer(l):
        if m.start() - last < 800:
            continue
        w = l[max(0, m.start() - 450):m.end() + 450]
        if BOOK_CTX.search(w) and len(BOOK_NUM.findall(w)) >= 2:
            out.append(m.start())
            last = m.start()
    return out


def cmd_books(args):
    import pyarrow.parquet as pq
    prog = OUT / "books_done.txt"
    done = set(prog.read_text().split()) if prog.exists() else set()
    f1, f2, f3 = (OUT / "books_titles.jsonl").open("a"), (OUT / "books_bookcipher.jsonl").open("a"), (OUT / "books_treascipher.jsonl").open("a")
    for src, d in (("loc", "loc_pd_books"), ("bl", "bl_books")):
        for f in sorted((ROOT / "data/raw" / d).rglob("*.parquet")):
            if f.name in done:
                continue
            t0, st, seen = time.time(), Counter(), set()
            pf = pq.ParquetFile(f)
            cols = ["lccn", "title", "author", "year", "page_count", "text"] if src == "loc" else ["record_id", "title", "name", "date", "place", "pg", "text"]
            for batch in pf.iter_batches(batch_size=16 if src == "loc" else 4000, columns=cols):
                for r in batch.to_pylist():
                    if src == "loc":
                        yr, key, who, pg = r["year"], r["lccn"], r["author"], None
                    else:
                        yr, key, who, pg = (r["date"].year if r["date"] else None), r["record_id"], r["name"], r["pg"]
                    st["rows"] += 1
                    if yr is None or yr > 1890:
                        continue
                    base = {"src": src, "key": key, "title": (r["title"] or "")[:300], "author": who, "year": yr,
                            "place": r.get("place"), "pages": r.get("page_count")}
                    if key not in seen:
                        seen.add(key)
                        st["books"] += 1
                        if TITLE_RX.search((r["title"] or "").lower()):
                            f1.write(json.dumps(base) + "\n")
                    tx = r["text"] or ""
                    l = low(tx)
                    st["chars"] += len(l)
                    if "ciph" not in l and "cyph" not in l and "cryptog" not in l and "secret " not in l and "hierogl" not in l:
                        continue
                    if "\n" in l:
                        tx = " ".join(tx.split())
                        l = low(tx)
                    for a in book_cipher_spans(l):
                        f2.write(json.dumps({**base, "pg": pg, "at": a, "text": tx[max(0, a - 700):a + 900]}) + "\n")
                        st["bookcipher"] += 1
                    for m in list(TREAS_CIPH.finditer(l))[:20]:
                        f3.write(json.dumps({**base, "pg": pg, "at": m.start(), "text": tx[max(0, m.start() - 400):m.end() + 400]}) + "\n")
                        st["treascipher"] += 1
            for fh in (f1, f2, f3):
                fh.flush()
            with prog.open("a") as g:
                g.write(f.name + "\n")
            with (OUT / "books_stats.jsonl").open("a") as g:
                g.write(json.dumps({"src": src, "file": f.name, **st}) + "\n")
            log(f"books {f.name}: {dict(st)} in {time.time() - t0:.0f} s")


# --------------------------------------------------------------------------------- the strict filter
T_CATS = ("T_phrase", "T_treasure", "T_money", "T_kidd", "T_moneydig", "T_confed", "J_cipher", "J_paper")
H_RX = re.compile(r"(?:buried|hidden|sunken|concealed|long[- ]lost|secreted|pirates?'?s?|kidd'?s?|spanish|confederate|hoarded) (?:\w+[ ,]+){0,3}?"
                  r"(?:treasures?\b|gold\b|silver\b|money\b|coins?\b|wealth\b|specie\b|doubloons|riches\b|fortune\b)|treasure[- ]?(?:trove|seek\w*|hunt\w*|digg\w*)|"
                  r"money[- ]digg\w+|(?:unearthed|dug up|plowed up|ploughed up|digging for|dig for|digging up|search(?:ing)? for) (?:\w+[ ,]+){0,6}?"
                  r"(?:treasure\b|gold\b|silver\b|money\b|coins?\b|specie\b|doubloons|pot of|chest\b)|capt(?:ain|\.|,)? (?:\w+ )?kidd\b|\blaffitte\b|\blafitte\b|"
                  r"treasure\b.{0,60}(?:buried|hidden|sunk|sunken|secreted|concealed)|(?:gold|silver|money|coins?) (?:\w+ ){0,4}?(?:buried|hidden|secreted|concealed) (?:in|under|by|on|at|near|there|during)")
B_RX = re.compile(r"\bdig\b|\bdug\b|digging|excavat|spade|shovel|\bpick\b|plow|plough|pirate|kidd\b|lafitte|laffitte|buccaneer|unearth|\bcoins?\b|doubloon|legend|tradition|\bchest\b|"
                  r"\bpot\b|\bjar\b|kettle|iron box|\bwreck|diver\b|divers\b|cellar|\bcave\b|\bbury|\bburied\b|treasure[- ](?:trove|seek|hunt)|sunken")
C_RX = re.compile(r"wells,? ?fargo|treasure[- ]box|hidden treasure (?:mine|mill|lode|claim|co\b|company|ledge)|treasure shipment|(?:mr|dr|judge|prof|gen|senator|miss|mrs|messrs|john|james|george)\.* kidd\b")


def strict_at(l, spans_by_cat, pad=260):
    """Offset of the first passage that passes the strict buried-treasure filter, or None."""
    for c in T_CATS:
        for a, b in spans_by_cat.get(c, ()):
            w0 = max(0, a - pad)
            w = l[w0:b + pad]
            m = H_RX.search(w)
            if m and B_RX.search(w) and not C_RX.search(w):
                return w0 + m.start()
    return None


def strict_rows(va=False, years=None):
    for r in load(None, va, years):
        if any(c in r["cats"] for c in T_CATS):
            at = strict_at(low(r["text"]), r["cats"])
            if at is not None:
                r["cats"]["BT"] = [(at, at + 40)]
                yield r


def cmd_strict(args):
    T = title_map()
    rows = list(strict_rows(args.va, years_arg(args)))
    g = cluster(rows, "BT") if not args.nocluster else [[i] for i in range(len(rows))]
    print(f"strict: {len(rows)} passages, {len(g)} clusters")
    if args.by == "printing":
        g = [[i] for i in range(len(rows))]
    if args.sample:
        random.Random(args.seed).shuffle(g)
    for k, v in enumerate(g[args.start:args.start + args.n]):
        print(args.start + k + 1, fmt(rows[v[0]], "BT", T, args.pad, len(v)))


PAPER_RX = re.compile(r"\b(?:maps?|charts?|diagrams?|parchment|hieroglyph\w*|cryptogra\w*|manuscripts?|memorand\w+|plat)\b|(?<!de)c[iy]pher|"
                      r"\b(?:old|yellow|yellowed|ancient|faded|musty|written|slip of|piece of|scrap of|bit of|sheet of|roll of|among his|his|her|these|some|certain|sealed|mysterious|bundle of|package of) (?:\w+ )?papers?\b|"
                      r"\bold letters?\b|letters? (?:\w+ ){0,3}(?:stating|telling|describing|giving|informing|found|containing|written)|\bdocuments?\b|"
                      r"written (?:directions|instructions|description|statement)|(?:directions|instructions) (?:to|for|how|where|as to|given|were|which)|(?:strange|curious|mysterious|secret) (?:characters|figures|marks|signs|writing|inscription)|"
                      r"inscription|(?:key|clew|clue) to|in an old (?:book|bible)|leaf of|dying (?:man|confession|statement|sailor|pirate|soldier|convict)|death-?bed")


def cmd_joined(args):
    """Strict buried-treasure passages with a map, letter, cipher, old paper or dying confession within `--reach` characters."""
    T = title_map()
    rows = []
    for r in strict_rows(args.va, years_arg(args)):
        l = low(r["text"])
        at = r["cats"]["BT"][0][0]
        w0 = max(0, at - args.reach)
        m = PAPER_RX.search(l, w0, at + args.reach)
        if m:
            r["cats"]["JP"] = [(min(at, m.start()), max(at + 40, m.end()))]
            rows.append(r)
    g = cluster(rows, "JP", pad=200)
    print(f"joined: {len(rows)} passages, {len(g)} clusters")
    for k, v in enumerate(g[args.start:args.start + args.n]):
        print(args.start + k + 1, fmt(rows[v[0]], "JP", T, args.pad, len(v)))


def cmd_counts(args):
    """Passages per year and per million articles, all titles and Virginia titles, for every category and the strict filter."""
    T = title_map()
    art, vart, cat, vcat = Counter(), Counter(), defaultdict(Counter), defaultdict(Counter)
    for y in YEARS:
        if not (OUT / f"meta_{y}.json").exists():
            continue
        m = json.loads((OUT / f"meta_{y}.json").read_text())
        for v in m["titles"].values():
            vart[y] += v["articles"] if v["state"].strip().lower() == "virginia" else 0
        art[y] = m["stats"]["articles"]
        for r in load(None, False, [y]):
            va = T.get(r["lccn"], ("", ""))[1].strip().lower() == "virginia"
            cs = set(r["cats"])
            if any(c in cs for c in T_CATS) and strict_at(low(r["text"]), r["cats"]) is not None:
                cs.add("STRICT")
            for c in cs:
                cat[c][y] += 1
                vcat[c][y] += va
    res = {"articles": dict(art), "virginia_articles": dict(vart), "all": {c: dict(v) for c, v in cat.items()}, "virginia": {c: dict(v) for c, v in vcat.items()}}
    (OUT / "counts.json").write_text(json.dumps(res, indent=1))
    for c in sorted(cat):
        print(f"{c:12s}", " ".join(f"{cat[c][y]:6d}" for y in YEARS), f"| {sum(cat[c].values()):6d}  per M {1e6 * sum(cat[c].values()) / sum(art.values()):7.1f} | Va {sum(vcat[c].values())}")


def cmd_extra(args):
    """The X_ categories alone, over archives already scanned without them, then over the Virginia pages."""
    global RX, ALL_STEMS
    RX = X_ONLY
    ALL_STEMS = sorted({s for _, ss, _ in RX for s in ss})
    for y in [int(x) for x in args.years.split(",")]:
        m = scan_year(y, "x")
        log(f"extra {y}: " + ("already done" if m is None else f"done, {m['cats']} in {m['secs']} s"))
    if not (OUT / "vax_meta.json").exists():
        cmd_va(args, "vax")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="stage", required=True)
    p = sub.add_parser("scan")
    p.add_argument("--years")
    p.set_defaults(fn=cmd_scan)
    p = sub.add_parser("joined")
    p.add_argument("-n", type=int, default=40)
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--pad", type=int, default=200)
    p.add_argument("--reach", type=int, default=600)
    p.add_argument("--va", action="store_true")
    p.add_argument("--years")
    p.set_defaults(fn=cmd_joined)
    sub.add_parser("counts").set_defaults(fn=cmd_counts)
    p = sub.add_parser("extra")
    p.add_argument("--years", default="1880,1881,1882")
    p.set_defaults(fn=cmd_extra)
    sub.add_parser("va").set_defaults(fn=cmd_va)
    sub.add_parser("books").set_defaults(fn=cmd_books)
    p = sub.add_parser("show")
    p.add_argument("cat")
    p.add_argument("-n", type=int, default=20)
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--pad", type=int, default=300)
    p.add_argument("--mpad", type=int, default=300)
    p.add_argument("--va", action="store_true")
    p.add_argument("--sample", action="store_true")
    p.add_argument("--seed", type=int, default=1885)
    p.add_argument("--match")
    p.add_argument("--notmatch")
    p.add_argument("--nocluster", action="store_true")
    p.add_argument("--years")
    p.set_defaults(fn=cmd_show)
    p = sub.add_parser("strict")
    p.add_argument("-n", type=int, default=20)
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--pad", type=int, default=250)
    p.add_argument("--va", action="store_true")
    p.add_argument("--sample", action="store_true")
    p.add_argument("--seed", type=int, default=1885)
    p.add_argument("--by", default="story", choices=["story", "printing"])
    p.add_argument("--nocluster", action="store_true")
    p.add_argument("--years")
    p.set_defaults(fn=cmd_strict)
    p = sub.add_parser("grep")
    p.add_argument("regex")
    p.add_argument("-n", type=int, default=20)
    p.add_argument("--pad", type=int, default=300)
    p.add_argument("--va", action="store_true")
    p.set_defaults(fn=cmd_grep)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
