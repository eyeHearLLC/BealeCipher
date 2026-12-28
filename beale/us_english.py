"""US English checker and fixer for the Beale project's own prose.

The project writes US English everywhere: reports, plan, page, comments, report strings.
This module holds the one word table, and three ways to use it:

    .venv/bin/python -I beale/us_english.py --audit            # every in-scope tracked file; exit 1 if any hit
    .venv/bin/python -I beale/us_english.py --check FILE...    # list hits in these files
    .venv/bin/python -I beale/us_english.py --fix FILE...      # rewrite them (the -fix flag with no files fixes all in scope)
    .venv/bin/python -I beale/us_english.py --stop             # Stop hook: same check on every file changed since the last commit
    .venv/bin/python -I beale/us_english.py --hook             # PostToolUse hook: reads the tool call JSON on stdin,
                                                               # exits 2 with the hits on stderr so Claude fixes them

What it never touches (so quotes, names and identifiers stay as they are):
  * data/, .venv/, a scratch folder and the frozen page snapshots (`*.published_v*.html`, `*.pre_*.html`);
  * words inside paths, URLs, snake_case identifiers and file names;
  * in Python files, anything that is not a comment or a prose string (a string with a space in it);
  * "quote-prone" words (whilst, amongst, learnt, connexion, enquire ...) on a line that holds a quotation mark or
    starts a Markdown quote, because those words appear in the 1885 pamphlet and other period text;
  * proper nouns such as the Richmond Enquirer.
A line carrying the text `us-english: ok` is skipped.
"""
from __future__ import annotations

import io
import json
import re
import subprocess
import sys
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------------------------- word table
OUR_STEMS = ("colour", "favour", "honour", "behaviour", "neighbour", "rumour", "harbour", "humour", "flavour",
             "vigour", "labour", "armour", "endeavour", "odour", "savour", "splendour", "rigour",
             "parlour", "valour", "clamour", "candour", "fervour", "demeanour", "saviour", "tumour")
OUR_KEEP = {"our", "hour", "hours", "four", "pour", "tour", "sour", "flour", "devour", "contour", "contours",
            "amour", "paramour"}

IZE_STEMS = ("capital", "digit", "summar", "standard", "normal", "modern", "penal", "general", "random", "organ",
             "recogn", "hypnot", "maxim", "minim", "quant", "alphabet", "ideal", "final", "real", "special",
             "initial", "vector", "optim", "token", "lemmat", "parametr", "marginal", "formal", "visual", "serial",
             "synchron", "categor", "character", "util", "priorit", "emphas", "hypothes", "parenthes", "critic",
             "apolog", "author", "equal", "familiar", "harmon", "individual", "industrial", "local",
             "material", "memor", "mobil", "neutral", "personal", "polar", "popular", "rational", "scrutin",
             "stabil", "styl", "symbol", "systemat", "terror", "theor", "trivial", "central", "civil", "colon",
             "custom", "fertil", "legal", "liberal", "moral", "national", "sensit", "legitim", "monet", "mechan",
             "hospital", "jeopard", "carbon",
             "galvan",
             "global", "mineral", "normal",
             "uniform",
             "pressur")
IZE_END = r"(?:e|es|ed|ing|ation|ations|er|ers)"
# stems that would give a real word if "ise" were kept in US English (never convert these)
IZE_KEEP = {"baptise"}  # US also baptize, but stem list stays conservative; kept for completeness

EXACT = {
    # -ence
    "licence": "license", "licences": "licenses", "licenced": "licensed", "licencing": "licensing",
    "defence": "defense", "defences": "defenses", "defenceless": "defenseless",
    "offence": "offense", "offences": "offenses", "pretence": "pretense", "pretences": "pretenses",
    "practise": "practice", "practised": "practiced", "practises": "practices", "practising": "practicing",
    # -ogue / -ment / misc
    "artefact": "artifact", "artefacts": "artifacts", "judgement": "judgment", "judgements": "judgments",
    "acknowledgement": "acknowledgment", "acknowledgements": "acknowledgments",
    "programme": "program", "programmes": "programs", "maths": "math", "grey": "gray", "greys": "grays",
    "greyer": "grayer", "greyish": "grayish", "greyscale": "grayscale",
    "analyse": "analyze", "analysed": "analyzed", "analysing": "analyzing", "analyser": "analyzer",
    "analysers": "analyzers", "paralyse": "paralyze", "paralysed": "paralyzed",
    "sceptic": "skeptic", "sceptics": "skeptics", "sceptical": "skeptical", "scepticism": "skepticism",
    "ageing": "aging", "fulfil": "fulfill", "fulfils": "fulfills", "enrol": "enroll", "enrols": "enrolls",
    "skilful": "skillful", "skilfully": "skillfully", "instalment": "installment", "instalments": "installments",
    "mould": "mold", "moulds": "molds", "moulded": "molded", "aluminium": "aluminum", "sulphur": "sulfur",
    "jewellery": "jewelry", "aeroplane": "airplane", "aeroplanes": "airplanes", "gaol": "jail",
    "cosy": "cozy", "speciality": "specialty", "specialities": "specialties", "manoeuvre": "maneuver",
    "manoeuvres": "maneuvers", "tyre": "tire", "tyres": "tires", "kerb": "curb", "sizeable": "sizable",
    "oestrogen": "estrogen", "paediatric": "pediatric", "anaemia": "anemia", "diarrhoea": "diarrhea",
    "medieval": "medieval", "mediaeval": "medieval", "encyclopaedia": "encyclopedia",
    "encyclopaedias": "encyclopedias", "orthopaedic": "orthopedic", "foetus": "fetus", "moustache": "mustache",
    "pyjamas": "pajamas", "cheque": "check", "cheques": "checks", "whisky": "whiskey", "plough": "plow",
    "ploughs": "plows", "ploughed": "plowed", "ploughing": "plowing", "storey": "story", "storeys": "stories",
    "draughty": "drafty", "connexion": "connection", "connexions": "connections", "inflexion": "inflection",
    "nought": "naught", "noughts": "naughts", "waggon": "wagon", "waggons": "wagons",
    "enquire": "inquire", "enquires": "inquires", "enquired": "inquired", "enquiring": "inquiring",
    "enquiry": "inquiry", "enquiries": "inquiries",
    "whilst": "while", "amongst": "among", "learnt": "learned", "spelt": "spelled", "burnt": "burned",
    "dreamt": "dreamed", "leant": "leaned", "smelt": "smelled", "spilt": "spilled",
    "respelt": "respelled",
    "towards": "towards",  # acceptable US; left alone
    "lorry": "truck", "lorries": "trucks", "pavement": "sidewalk", "autumn": "autumn",
    "theatre": "theater", "theatres": "theaters", "centre": "center", "centres": "centers", "centred": "centered",
    "centring": "centering", "metre": "meter", "metres": "meters", "litre": "liter", "litres": "liters",
    "fibre": "fiber", "fibres": "fibers", "calibre": "caliber", "lustre": "luster", "sombre": "somber",
    "spectre": "specter", "sabre": "saber", "mitre": "miter", "kilometre": "kilometer", "kilometres": "kilometers",
    "millimetre": "millimeter", "millimetres": "millimeters", "centimetre": "centimeter",
    "centimetres": "centimeters", "epicentre": "epicenter", "epicentres": "epicenters",
    "catalogue": "catalog", "catalogues": "catalogs", "catalogued": "cataloged", "cataloguing": "cataloging",
    "cataloguer": "cataloger",
    "idealised": "idealized", "hypothesised": "hypothesized",
    "diarrhoea": "diarrhea", "behavioural": "behavioral",
    "sat-nav": "GPS",
}
EXACT = {k: v for k, v in EXACT.items() if k != v and k not in ("sat-nav",)}

# Words that occur in period text the project quotes: only fixed where the line carries no quotation.
QUOTE_PRONE = {"whilst", "amongst", "learnt", "spelt", "burnt", "dreamt", "leant", "smelt", "spilt", "respelt",
               "connexion", "connexions", "inflexion", "nought", "noughts", "waggon", "waggons", "gaol",
               "enquire", "enquires", "enquired", "enquiring", "enquiry", "enquiries", "offence", "offences",
               "defence", "defences", "mould", "moulds", "moulded", "plough", "ploughs", "ploughed", "ploughing",
               "cheque", "cheques", "storey", "storeys", "sceptic", "sceptics", "sceptical", "scepticism",
               "ageing", "grey"}

# Words never touched: proper nouns, HTML/ARIA names, surnames that only look British.
NEVER = {"enquirer", "enquirers", "labelledby", "describedby", "controlledby", "ploughman", "blaise", "louise",
         "ambroise", "innises", "lise", "mises", "calibre_"}

LL_STEMS = r"(?:model|label|travel|cancel|signal|total|fuel|level|channel|counsel|rival|equal|dial|tunnel|panel|duel|jewel|marvel|quarrel|shovel|pedal|trowel|libel|fuss)"
LL_RE = re.compile(rf"^(.*?)({LL_STEMS})l(ed|ing|er|ers)$", re.I)
IZE_RE = re.compile(rf"^(.*?(?:{'|'.join(IZE_STEMS)}))is({IZE_END})$", re.I)
OUR_RE = re.compile(rf"({'|'.join(OUR_STEMS)})", re.I)

# Titles of real works keep their published spelling.
PHRASE_KEEP = ("Tales of a Traveller", "The Travellers")

WORD_RE = re.compile(r"[A-Za-z]+")
SKIP_LINE = "us-english: ok"


def _case_like(src: str, out: str) -> str:
    if len(src) > 1 and src.isupper():
        return out.upper()
    if src[:1].isupper():
        return out[:1].upper() + out[1:]
    return out


def us_word(word: str, quote_ok: bool = True) -> str | None:
    """Return the US spelling of one alphabetic word, or None if it is already fine or must stay."""
    low = word.lower()
    if low in NEVER or low in OUR_KEEP:
        return None
    if low in QUOTE_PRONE and not quote_ok:
        return None
    new = EXACT.get(low)
    if new is None:
        m = OUR_RE.search(low)
        if m and low[m.end() - 3:m.end()] == "our" and not low.endswith("ourer"):
            i = m.end() - 3
            new = low[:i] + "or" + low[i + 3:]
            if low.startswith("labourer"):  # not reached (NEVER)
                new = None
    if new is None:
        m = LL_RE.match(low)
        if m and not low.endswith("labelledby"):
            new = m.group(1) + m.group(2) + m.group(3)
    if new is None:
        m = IZE_RE.match(low)
        if m:
            new = m.group(1) + "iz" + m.group(2)
            new = new.replace("iz", "iz")
            # m.group(1) ends with the stem; "is" -> "iz"; keep rest
            new = m.group(1) + "iz" + m.group(2)
    if new is None or new == low:
        return None
    return _case_like(word, new)


# ---------------------------------------------------------------------------------------------- text scanning
QUOTE_CHARS = '"“”‘'


def _protected(text: str, start: int, end: int) -> bool:
    """True if the word at text[start:end] sits inside a path, URL or identifier."""
    a = start
    while a > 0 and not text[a - 1].isspace():
        a -= 1
    b = end
    while b < len(text) and not text[b].isspace():
        b += 1
    run = text[a:b]
    if "/" in run or "://" in run or "_" in run or "@" in run:
        return True
    if re.search(r"\.[A-Za-z][A-Za-z0-9]{0,4}[.,;:)\]\"']*$", run) and not re.search(r"\.\s*$", run):
        # looks like a file name ("licence.md") but not a sentence end
        tail = re.search(r"\.([A-Za-z][A-Za-z0-9]{0,4})[.,;:)\]\"']*$", run).group(1)
        if tail.lower() in {"md", "py", "json", "tsv", "txt", "html", "htm", "csv", "sh", "js", "css", "log", "pdf",
                            "xml", "jsonl", "png", "jpg", "gz", "zip", "yaml", "yml", "ipynb"}:
            return True
    return False


def scan(text: str, kind: str = "prose"):
    """Yield (start, end, old, new) for every fixable word in text. kind: 'prose' or 'code' (comments/strings)."""
    line_start = 0
    for line in text.splitlines(keepends=True):
        if SKIP_LINE not in line:
            has_quote = any(c in line for c in QUOTE_CHARS) or line.lstrip().startswith(">")
            quote_ok = not has_quote
            if kind == "code":
                quote_ok = False  # never touch the period-text words in code
            kept = [(k.start(), k.end()) for ph in PHRASE_KEEP for k in re.finditer(re.escape(ph), line)]
            for m in WORD_RE.finditer(line):
                if any(a <= m.start() < b for a, b in kept):
                    continue
                w = m.group(0)
                new = us_word(w, quote_ok=quote_ok)
                if new is None:
                    continue
                s, e = line_start + m.start(), line_start + m.end()
                if _protected(text, s, e):
                    continue
                yield s, e, w, new
        line_start += len(line)


def fix_text(text: str, kind: str = "prose") -> str:
    hits = list(scan(text, kind))
    for s, e, _old, new in reversed(hits):
        text = text[:s] + new + text[e:]
    return text


# ---------------------------------------------------------------------------------------------- per-file handling
EXCLUDE_PREFIXES = ("data/", ".venv/", ".git/", "node_modules/")
# a frozen script: its plan recorded its checksum before scoring, so one British spelling in its docstring stays
FROZEN = ("beale/m888_same_hand_pairs.py",)
EXCLUDE_PARTS = (".published_v", ".pre_", "/mockups/")
PROSE_EXT = {".md", ".html", ".htm", ".css", ".js", ".sh", ".txt"}
INCLUDE_FILES = {"data/SOURCES.md", "data/SOURCES.tsv"}  # the source catalog is ours, though it lives in data/
ALLOWED_ABSENT = {"beale/us_english.py"}  # this file holds the word table


def rel(path) -> str:
    p = Path(path)
    try:
        return str(p.resolve().relative_to(ROOT))
    except ValueError:
        return str(p)


def in_scope(path, hook: bool = False) -> bool:
    r = rel(path)
    if r.startswith("/") or r in ALLOWED_ABSENT:
        return False
    if r in INCLUDE_FILES:
        return True
    if r in FROZEN or r.startswith(EXCLUDE_PREFIXES) or any(x in r for x in EXCLUDE_PARTS):
        return False
    if r.endswith("beale_ciphers.html") or r.endswith("beale_ciphers_page.html"):
        return False  # built output: fix the template and rebuild
    if hook and r.startswith("results/") and r.endswith(".json"):
        return False  # generated; the hook points at the code that writes it instead
    return Path(r).suffix in PROSE_EXT | {".py"} or (r.endswith(".json") and r.startswith(("reports/artifact/", "results/")))


def _py_spans(text: str):
    """Absolute (start, end) spans of comments and prose strings in Python source."""
    lines = text.splitlines(keepends=True)
    offsets = [0]
    for ln in lines:
        offsets.append(offsets[-1] + len(ln))
    spans = []
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(text).readline))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return spans
    for t in toks:
        name = tokenize.tok_name[t.type]
        if name == "COMMENT" or (name in ("STRING", "FSTRING_MIDDLE") and re.search(r"\s", t.string)):
            s = offsets[t.start[0] - 1] + t.start[1]
            e = offsets[t.end[0] - 1] + t.end[1]
            spans.append((s, e))
    return spans


_JSON_STR = re.compile(r'"(?:[^"\\\n]|\\.)*"')


# In a results JSON these keys hold text quoted from outside works: a book or newspaper title, or an
# example sentence from a period text. Both keep their spelling.
QUOTED_KEYS = ("title", "example")
# results JSON lists of outside works named by their own titles (M8.84 `clean`: source, "W:<title>", containment)
QUOTED_LIST_KEYS = ("clean",)


def _work_titles(path) -> bool:
    """True for a results JSON whose "title" values name outside works (books, newspapers), which keep their spelling."""
    r = rel(path)
    return r.startswith("results/") and r.endswith(".json") and r != "results/hypothesis_ledger.json"


def _fix_json_literals(text: str, skip_titles: bool = False):
    """Fallback for JSON that does not round-trip: fix only string *values* (not keys) that hold a space."""
    out, last, hits = [], 0, []
    for m in _JSON_STR.finditer(text):
        lit = m.group(0)
        after = text[m.end():m.end() + 20].lstrip()
        if after.startswith(":") or not re.search(r"\s", lit):
            continue
        if skip_titles and re.search(r'"(?:title|example)"\s*:\s*$', text[max(0, m.start() - 20):m.start()]):
            continue
        new = fix_text(lit, "prose")
        if new != lit:
            out.append(text[last:m.start()])
            out.append(new)
            last = m.end()
            hits.append((text.count("\n", 0, m.start()) + 1, lit[:50], new[:50]))
    out.append(text[last:])
    return "".join(out), hits


def process_file(path, write: bool):
    """Return list of (line_no, old, new) hits; rewrite the file when write is True."""
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    suffix = p.suffix
    hits = []
    if suffix == ".py":
        new_text = text
        edits = []
        for s, e in _py_spans(text):
            for hs, he, old, new in scan(text[s:e], "code"):
                if SKIP_LINE in text[text.rfind("\n", 0, s + hs) + 1: text.find("\n", s + hs) if text.find("\n", s + hs) != -1 else len(text)]:
                    continue
                edits.append((s + hs, s + he, old, new))
        edits.sort()
        for hs, he, old, new in reversed(edits):
            new_text = new_text[:hs] + new + new_text[he:]
        hits = [(text.count("\n", 0, hs) + 1, old, new) for hs, he, old, new in edits]
    elif suffix == ".json":
        data = json.loads(text)
        changed = []

        def walk(x):
            if isinstance(x, str):
                if re.search(r"\s", x):
                    y = fix_text(x)
                    if y != x:
                        changed.append((x, y))
                    return y
                return x
            if isinstance(x, list):
                return [walk(i) for i in x]
            if isinstance(x, dict):
                return {k: (v if titles and ((k in QUOTED_KEYS and isinstance(v, str)) or (k in QUOTED_LIST_KEYS and isinstance(v, list))) else walk(v)) for k, v in x.items()}
            return x

        titles = _work_titles(p)
        newdata = walk(data)
        new_text = text
        if changed:
            for indent in (2, 4, None):
                for ea in (False, True):
                    sep = (",", ": ") if indent else (", ", ": ")
                    cand = json.dumps(data, indent=indent, ensure_ascii=ea, separators=sep)
                    for tail in ("", "\n"):
                        if cand + tail == text:
                            new_text = json.dumps(newdata, indent=indent, ensure_ascii=ea, separators=sep) + tail
                            break
                    else:
                        continue
                    break
                else:
                    continue
                break
            else:
                new_text, hits = _fix_json_literals(text, titles)
                if write and new_text != text:
                    p.write_text(new_text, encoding="utf-8")
                return hits
        hits = [(0, a[:60], b[:60]) for a, b in changed]
    else:
        new_text = fix_text(text, "prose")
        hits = [(text.count("\n", 0, s) + 1, old, new) for s, e, old, new in scan(text, "prose")]
    if write and new_text != text:
        p.write_text(new_text, encoding="utf-8")
    return hits


def tracked_in_scope():
    out = subprocess.check_output(["git", "ls-files"], cwd=ROOT, text=True).splitlines()
    return [ROOT / f for f in out if in_scope(ROOT / f)]


# ---------------------------------------------------------------------------------------------- CLI
def main(argv):
    if not argv:
        print(__doc__)
        return 0
    mode, files = argv[0], argv[1:]
    if mode == "--hook":
        try:
            payload = json.load(sys.stdin)
        except Exception:
            return 0
        ti = payload.get("tool_input") or {}
        fp = ti.get("file_path") or ti.get("path")
        if not fp or not Path(fp).exists() or not in_scope(fp, hook=True):
            return 0
        hits = process_file(fp, write=False)
        if hits:
            lines = [f"US English check: {rel(fp)} has British spellings. Rewrite them in US English "
                     f"(or run `.venv/bin/python -I beale/us_english.py --fix {rel(fp)}`):"]
            for ln, old, new in hits[:15]:
                lines.append(f"  line {ln}: {old} -> {new}")
            if len(hits) > 15:
                lines.append(f"  ... and {len(hits) - 15} more")
            lines.append("If it is a quotation from period text, put `us-english: ok` on that line.")
            print("\n".join(lines), file=sys.stderr)
            return 2
        return 0
    if mode == "--stop":  # Stop hook: files changed since the last commit (covers edits made through the shell)
        try:
            payload = json.load(sys.stdin)
        except Exception:
            payload = {}
        if payload.get("stop_hook_active"):
            return 0
        out = subprocess.check_output(["git", "status", "--porcelain", "-uall"], cwd=ROOT, text=True).splitlines()
        bad = []
        for ln in out:
            f = ROOT / ln[3:].strip().strip('"')
            if f.is_file() and in_scope(f, hook=True):
                try:
                    h = process_file(f, write=False)
                except Exception:
                    continue
                if h:
                    bad.append((rel(f), h))
        if bad:
            msg = ["US English check: these changed files have British spellings. Fix them "
                   "(`.venv/bin/python -I beale/us_english.py --fix <file>`), or mark a quotation with `us-english: ok`:"]
            for f, h in bad[:10]:
                msg.append(f"  {f}: " + ", ".join(f"{o}->{n}" for _l, o, n in h[:6]))
            print("\n".join(msg), file=sys.stderr)
            return 2
        return 0
    targets = [Path(f) for f in files] if files else tracked_in_scope()
    targets = [t for t in targets if t.exists() and (in_scope(t) or files)]
    total = 0
    for t in targets:
        try:
            hits = process_file(t, write=(mode == "--fix"))
        except PermissionError:
            print(f"{rel(t)}: not writable here (edit it by hand)", file=sys.stderr)
            continue
        if hits:
            total += len(hits)
            print(f"{rel(t)}: {len(hits)}")
            if mode == "--check":
                for ln, old, new in hits[:10]:
                    print(f"    line {ln}: {old} -> {new}")
    print(f"{total} hit(s) in {len(targets)} file(s)")
    return 1 if (mode in ("--audit", "--check") and total) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
