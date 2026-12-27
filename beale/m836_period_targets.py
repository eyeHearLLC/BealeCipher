"""M8.36 (ledger H252): key scan of the targeted period works from the Internet Archive.

76 uncorrected OCR text layers (data/raw/period_targets_ia/<identifier>/<identifier>_djvu.txt; groups
staple, devotional, niles, va_law, travel, shsp) are scanned with the period-corpora pipeline
(beale.period_corpora.scan_doc: word counts under three hyphen conventions, alphabet walk, letter
counts, printed-line units, H235 item numbers), plus reading rules on the units the texts have
(paragraph blocks, dictionary entries, statute sections, stanzas, counts restarting per statute
chapter, hymn or psalm, or weekly issue) and slip refinement of each item's top starts.

Order of work (nothing before `scan` scores a real cipher; `scan` refuses to run before the freeze):
  step0    inventory: words per convention, units, sections, the four unlabeled Hening volumes
  refs     cache the clean copies the project holds (Evans / ECCO TEI, Gutenberg, reprint references)
  ocr      align each item to its clean copies (edition_drift's aligner): per-word event rate,
           wrong-initial rate, line-level rate where a clean copy keeps the lines
  null     shuffled-cipher nulls: the word family (check of z >= 7) and the unit families (thresholds)
  power    planted controls: natural (key numbered on the clean copy, scanned in the OCR text),
           synthetic (key numbered on the item, the item re-noised at its rates), unit streams
  freeze   thresholds + control power -> frozen.json and the report's Pre-registration section
  scan     the real pass (after the freeze commit)
  report   results/period_targets.{md,json}

Run as  .venv/bin/python -I beale/m836_period_targets.py <command>  (-I: the inputs are downloads).
"""
import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
import time
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DER = ROOT / "data/derived/period_targets_scan"
RAW = ROOT / "data/raw/period_targets_ia"
MANIFEST = ROOT / "data/raw/period_targets_ia.planned_manifest.tsv"
FETCHED = ROOT / "data/raw/period_targets_ia.fetched.tsv"
RES_MD = ROOT / "results/period_targets.md"
RES_JSON = ROOT / "results/period_targets.json"
FROZEN = DER / "frozen.json"
FREEZE_MARK = DER / "FREEZE_COMMIT"
STOP = DER / "STOP"
LOG = DER / "run.log"
PC_SOURCE = "period_targets"
GROUPS = ("staple", "devotional", "niles", "va_law", "travel", "shsp")
POWER_TARGETS = ("B3", "B1", "B1_part2")
Z_WORD = 7.0
REFINE_MIN_WORDS = 20_000
REFINE_TOP = 3
SLIDE_WIN = 12            # words: a planted key counts as found at the best start within this of the true one
UNIT_WIN = 3              # units, the same for unit streams
N_TRIALS = 6              # planted keys per item, target and arm (natural, synthetic)
N_UNIT_TRIALS = 4
R_CLOSE = 0.0125          # a synthetic-only item supports a closure only at a measured rate <= 1.25% (the M8.8 rule)
SEED = 836


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def log(msg):
    DER.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:
        f.write(f"{now()} {msg}\n")
    print(msg, flush=True)


def jdump(obj, p, **kw):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, default=lambda o: o.item() if hasattr(o, "item") else str(o), **kw))
    tmp.replace(p)


def jl(p):
    p = Path(p)
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


def wilson(k, n, z=1.96):
    if not n:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(float(max(0.0, c - h)), 3), round(float(min(1.0, c + h)), 3)]


# =========================================================================== items and text
def items():
    """The verified REC=fetch rows of the manifest: id (T0xx), identifier, group, title, year, path."""
    ok = {}
    for ln in FETCHED.read_text().splitlines()[1:]:
        c = ln.split("\t")
        if len(c) >= 8 and c[7].strip().startswith("verified"):
            ok[c[1]] = ROOT / c[3]
    out = []
    for r in csv.DictReader(MANIFEST.open(encoding="utf-8"), delimiter="\t"):
        if "REC=fetch" not in r["notes"] or r["id"] not in ok:
            continue
        p = ok[r["id"]]
        if not p.exists() or not Path(str(p) + ".ok").exists():
            continue
        out.append({"id": r["id"], "ident": r["ia_identifier"], "group": r["group"], "title": r["title"], "year": r["year"],
                    "printer": r["place_printer"], "already_held": r["already_held"], "path": p})
    return out


_GOOG_END = re.compile(r"h\s*t\s*t\s*p\s*:\s*/\s*/\s*books\s*\.\s*google\s*\.\s*com\S*", re.I)
_DIGI = re.compile(r"^\W*Digiti[sz]ed\s+by\b.{0,24}$", re.I)


def clean_raw(raw):
    """Drop what the scanning added and the printed book never had: Google's preface page (through its
    last books.google.com line) and the 'Digitized by Google' line stamped on each page. Everything
    else stays as the OCR gives it (running heads, signature marks, marginal notes). -> (text, stats)."""
    n_pref = 0
    head = raw[:20000]
    if "Google" in head and "public domain" in re.sub(r"\s+", " ", head):
        ms = list(_GOOG_END.finditer(head))
        if ms:
            cut = raw.find("\n", ms[-1].end())
            if cut > 0:
                n_pref = cut + 1
                raw = raw[cut + 1:]
    lines = raw.split("\n")
    keep = [ln for ln in lines if not _DIGI.match(ln.strip())]
    return "\n".join(keep), {"google_preface_chars": n_pref, "digitized_by_lines": len(lines) - len(keep)}


_TEXT = {}


def item_text(it):
    if it["id"] not in _TEXT:
        _TEXT.clear()
        _TEXT[it["id"]] = clean_raw(it["path"].read_text(encoding="utf-8", errors="replace"))
    return _TEXT[it["id"]]


def running(text, eol="join"):
    from beale import period_units as PU
    return PU.ocr_running_text(text, eol=eol)


# --------------------------------------------------------------------------- units and sections
SEC_RE = {
    # the masthead of a weekly number: "No. 1 of Vol. XII.] BALTIMORE, SATURDAY, MARCH 1, 1817. [Whole No. 287." and,
    # from vol. 13, "New series. No. 4-Vol. I.] BALTIMORE, SEPTEM. 20, 1817. [No. 4-Vol. XIII. Whole No. 316"
    "niles": ("issue", re.compile(r"BALT\w{2,8}\W{1,4}SAT\w{2,7}\b|wh\S{1,4}\s*N[o0u]\W{0,2}\s*\d|"
                                  r"\[\s*N[o0u]\W{0,3}\s*\d+\s*\W+\s*V[o0][a-z*.,]{0,3}", re.I)),
    "va_law": ("chapter", re.compile(r"^\W{0,3}(?:CHAP(?:TER)?|Chap|ACT)\.?\s+[IVXLCDMivxlcdmn\d]{1,9}\b")),
    "devotional": ("piece", re.compile(r"^\W{0,3}(?:PSALM|HYMN|Psalm|Hymn)\s+[IVXLC\d]{1,7}\b")),
}
ENTRY_RE = {
    "va_law": ("section", re.compile(r"^\W{0,2}(?:[IVXL]{1,7}\.|(?:Sect?|SECT?)\.?\s*\d+\.?|§\s*\d+\.?|\d{1,3}\.)\s+(?=[A-Z])")),
    "devotional": ("stanza", re.compile(r"^\W{0,2}\d{1,3}\W{0,2}\s+(?=[A-Z\"'])")),
}
ENTRY_ITEM = {
    "T011": ("entry", re.compile(r"^(?=[A-Z][a-z]+['’]?[a-z'’\-]*,\s+(?:s|a|v|ad|pr|part|pron|conj|int|interj)\b)")),
    "T012": ("entry", re.compile(r"^(?:To\s+|A\s+)?(?=[A-Z][A-Z'’\-]{2,},?\s)")),
}


def build_units(it, text):
    """-> ({kind: [Unit]}, section info). Kinds: line (non-blank lines with a word, as
    period_units.units_from_lines), para (blank-line blocks), entry (group-specific: dictionary
    entries, numbered statute sections, numbered stanzas or verses). Every unit's section path is
    (top of the text, the group's section: weekly issue, statute chapter or act, psalm or hymn)."""
    from beale import period_units as PU
    sec = SEC_RE.get(it["group"])
    ent = ENTRY_ITEM.get(it["id"]) or ENTRY_RE.get(it["group"])
    top = ("top", None, "1", 0)
    units = {"line": [], "para": []}
    if ent:
        units["entry"] = []
    k, sec_lines, block = -1, [], []
    lines = text.split("\n")

    def path():
        return (top, ("sec", sec[0], str(k + 1), k + 1)) if (sec and k >= 0) else (top,)

    def flush():
        if block:
            u = PU._mk("\n".join(x for _, x in block), block_path[0], block[0][0])
            if u:
                units["para"].append(u)
            block.clear()
    block_path = [(top,)]
    for i, ln in enumerate(lines):
        s = ln.strip()
        if not s:
            flush()
            continue
        if sec and sec[1].search(s) and len(s.split()) <= 24:
            flush()
            k += 1
            sec_lines.append(i)
        if not block:
            block_path[0] = path()
        block.append((i, s))
        u = PU._mk(s, path(), i)
        if u:
            units["line"].append(u)
        if ent:
            m = ent[1].match(s)
            if m:
                u = PU._mk(s[m.end():], path(), i)
                if u:
                    units["entry"].append(u)
    flush()
    info = {"section_kind": sec[0] if sec else None, "n_sections": len(sec_lines), "section_lines": sec_lines,
            "entry_kind": ent[0] if ent else None}
    return units, info


def word_sections(text, sec_lines, hs):
    """Word index (in the scan's tokenization of the running text) of the first word of the text, of
    each section's heading line and of the first line after it. -> [(label, word index, words to the
    next section)], and the summed token count (to check against the scanned stream). Where a word is
    broken across a cut by a line-end hyphen (a heading that runs on), the scan counts it once and so
    does this: the start after the cut is the word after the joined one."""
    from beale.m6_keysearch import tokenize
    lines = text.split("\n")
    cuts = sorted({0, *sec_lines, *[i + 1 for i in sec_lines], len(lines)})

    def ntok(a, b):
        return len(tokenize(running("\n".join(lines[a:b])), hs))
    cnt, n = {}, 0
    for a, b in zip(cuts, cuts[1:]):
        if a:
            lo, hi = max(0, a - 8), min(len(lines), a + 8)
            n -= ntok(lo, a) + ntok(a, hi) - ntok(lo, hi)      # 1 if a word is joined across this cut, else 0
        cnt[a] = n
        n += ntok(a, b)
    cnt[len(lines)] = n
    bounds = [0] + list(sec_lines) + [len(lines)]
    out = [("top", 0, n)]
    for j, i in enumerate(sec_lines):
        end = cnt[bounds[j + 2]]
        out.append((f"sec{j + 1}", cnt[i], end - cnt[i]))
        out.append((f"sec{j + 1}_after_head", cnt[i + 1], end - cnt[i + 1]))
    return out, n


# =========================================================================== step 0
_ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50}
_ORD = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth", "eleventh",
        "twelfth", "thirteenth"]


def roman(s):
    s = s.upper().replace("U", "II").replace("1", "I")
    if not s or any(ch not in _ROMAN for ch in s):
        return None
    v = 0
    for a, b in zip(s, s[1:] + " "):
        x = _ROMAN[a]
        v += -x if (b in _ROMAN and _ROMAN[b] > x) else x
    return v


def hening_volume(text):
    """Evidence for the volume number of a Hening scan, from its own text: the title page's VOLUME line
    (as the OCR reads it), the ordinal in the council's certificate or the preface ('the Tenth Volume'),
    and the signature marks at the foot of the gatherings ('Vol. X. B'), by majority."""
    head = text[:12000]
    m = re.search(r"VOLUME\s+([A-Za-z1]{1,6})\b", head)
    title = m.group(1) if m else None
    mo = re.search(r"\b(" + "|".join(_ORD) + r"|[A-Za-z]{4,10}th)\s+V[o0]l[a-z]{2,4}\b", head, re.I)
    sig = Counter()
    for x in re.findall(r"V[o0]l\.?\s+([IVXLivxl]{1,5}|\d{1,2})\s*[.,—\-]", text):
        v = int(x) if x.isdigit() else roman(x)
        if v and 1 <= v <= 13:
            sig[v] += 1
    year = re.search(r"\b(18[012]\d)\b", head[head.find("VOLUME"):] if "VOLUME" in head else head)
    return {"title_page_volume_line": title, "title_page_roman_value": roman(title) if title else None,
            "ordinal_in_front_matter": mo.group(0) if mo else None,
            "signature_marks": dict(sig.most_common(4)), "signature_majority": sig.most_common(1)[0][0] if sig else None,
            "first_year_after_title": year.group(1) if year else None}


HENING_UNLABELED = {"T045": 10, "T046": 13, "T047": 6, "T048": 11}   # read by eye from the title pages (see the report)


def nonlex_share(text, max_tokens=400_000):
    """Share of tokens of 2+ letters that are not dictionary words (long s allowed): a rough OCR-quality
    indicator for items with no clean copy. Lexicon: data/derived/doi_printings/lexicon.txt."""
    from beale.m6_keysearch import tokenize
    p = ROOT / "data/derived/doi_printings/lexicon.txt"
    if not p.exists():
        return None
    L = frozenset(p.read_text().split())
    al = [re.sub(r"[^a-z]", "", t.lower()) for t in tokenize(text)[:max_tokens]]
    al = [w for w in al if len(w) >= 2]
    return round(sum(1 for w in al if w not in L and w.replace("f", "s") not in L) / max(1, len(al)), 4)


def cmd_step0(args):
    from beale.gutenberg_scan import TARGETS, min_words
    from beale.letter_scan import letter_stream
    from beale.m6_keysearch import word_initials
    q = TARGETS["quad"]
    need = {t: int(c.max()) for t, c in q.items()}
    rows = []
    for it in items():
        text, st = item_text(it)
        t1, t3 = running(text), running(text, "split")
        n1, n2, n3 = len(word_initials(t1)), len(word_initials(t1, True)), len(word_initials(t3, True))
        units, info = build_units(it, text)
        ws, n_sum = word_sections(text, info["section_lines"], False)
        r = {"id": it["id"], "ident": it["ident"], "group": it["group"], "title": it["title"], "year": it["year"],
             "bytes": it["path"].stat().st_size, **st, "n_words": n1, "n_words_hs": n2, "n_words_eol": n3,
             "n_letters": int(len(letter_stream(t1))),
             "long_enough": {t: bool(n1 >= m) for t, m in need.items()}, "too_short_for_all": bool(n1 < min_words()),
             "units": {k: len(v) for k, v in units.items()}, "section_kind": info["section_kind"],
             "n_sections": info["n_sections"], "entry_kind": info["entry_kind"],
             "word_section_count_check": n_sum - n1, "nonlex": nonlex_share(t1),
             "sections_long_enough": {t: sum(1 for lab, _, n in ws if lab != "top" and not lab.endswith("after_head") and n >= m)
                                      for t, m in need.items() if t in ("B3", "B1_part2")}}
        if "Statutes at Large; being" in it["title"]:
            r["hening"] = hening_volume(text)
            if it["id"] in HENING_UNLABELED:
                r["hening"]["volume_read"] = HENING_UNLABELED[it["id"]]
        rows.append(r)
        print(it["id"], it["ident"], n1, n2, n3, r["units"], info["n_sections"], r["nonlex"], flush=True)
    jdump({"t": now(), "need_words": need, "items": rows}, DER / "step0.json", indent=1)
    log(f"step0: {len(rows)} items, {sum(r['n_words'] for r in rows):,} words (hyphenated = 1)")


# =========================================================================== clean references
EVANS = {"N02470": "N0", "N14926": "N1", "N16033": "N1", "N16715": "N1", "N20339": "N2", "N20681": "N2", "N24063": "N2",
         "N26929": "N2", "N28536": "N2", "N29334": "N2"}
EWT = [44205, 48481, 48119, 43751, 46110, 42090, 49071, 46280, 47392, 46906, 42364, 48046, 48235, 45238, 42322, 73930,
       73714, 75189]
NILES_REFS = ["ref:monroe_annual", "ref:richardson_monroe", "ref:madison_annual", "ref:richardson_madison",
              "ref:inaugurals", "ref:constitution", "ref:declaration", "ref:kjv"]
REFS = {  # item id -> clean copies to try (the aligner decides what is really the same text)
    "T003": ["evans:N26929", "evans:N28536"], "T004": ["evans:N26929", "evans:N28536"],
    "T007": ["evans:N24063"], "T008": ["evans:N24063"], "T009": ["evans:N20339"], "T010": ["evans:N20339"],
    "T015": ["evans:N16715", "ecco:K019862"], "T016": ["evans:N16715", "ecco:K019862"],
    "T017": ["evans:N20681", "pg:56313"], "T018": ["evans:N20681", "pg:56313"],
    "T019": ["evans:N29334"], "T020": ["evans:N29334"],
    "T024": ["evans:N14926", "pg:13166", "pg:13341"], "T025": ["evans:N14926", "pg:13166", "pg:13341"],
    "T026": ["pg:29622", "ref:kjv"], "T027": ["pg:29622", "ref:kjv"],
    "T028": ["evans:N16033"], "T029": ["evans:N16033"], "T030": ["evans:N02470"], "T031": ["evans:N02470"],
    **{f"T0{n}": NILES_REFS for n in range(32, 43)},
    "T045": ["item:T054"], "T054": ["item:T045"], "T046": ["item:T057"], "T057": ["item:T046"],
    "T047": ["item:T050"], "T050": ["item:T047"], "T048": ["item:T055"], "T055": ["item:T048"],
    "T062": ["pg:43774", "pg:43775", "item:T063"], "T063": ["pg:43774", "pg:43775", "item:T062"],
    "T064": ["pg:76209"], "T065": ["pg:76209"],
    "T066": [f"pg:{i}" for i in EWT], "T067": [f"pg:{i}" for i in EWT],
}
VERSE_REFS = {"evans:N14926", "pg:13166", "pg:13341", "evans:N16715", "ecco:K019862"}   # clean copies that keep the verse lines
REF_DIR = DER / "refs"


def ref_file(name):
    return REF_DIR / (name.replace(":", "_") + ".txt")


def cmd_refs(args):
    """Cache the clean copies as plain text (and, for verse, one line per verse line)."""
    from beale import edition_drift as ED
    from beale import period_corpora as PC
    from beale import period_units as PU
    REF_DIR.mkdir(parents=True, exist_ok=True)
    names = sorted({n for v in REFS.values() for n in v if not n.startswith("item:")})
    G = {g["id"]: g for g in ED.gut_catalog()}
    pg = [int(n.split(":")[1]) for n in names if n.startswith("pg:") and not ref_file(n).exists()]
    missing = [i for i in pg if i not in G]
    if pg:
        for i, body in ED.load_gut([G[i] for i in pg if i in G]).items():
            ref_file(f"pg:{i}").write_text(body, encoding="utf-8")
    for n in names:
        f = ref_file(n)
        src, key = n.split(":")
        if f.exists():
            continue
        if src == "ref":
            f.write_text((ROOT / f"data/derived/newspapers/refs/{key}.txt").read_text(errors="ignore"), encoding="utf-8")
        elif src in ("evans", "ecco"):
            z = ROOT / ("data/raw/period_corpora/evans_P5/" + EVANS[key] + ".zip" if src == "evans"
                        else "data/raw/period_corpora/ecco_P5/ecco_p5_released.zip")
            with zipfile.ZipFile(z) as zz:
                member = next(m for m in zz.namelist() if Path(m).name.startswith(key + "."))
                raw = zz.read(member).decode("utf-8", errors="replace")
            text, doc, us, _ = PC.prepare(raw, "tei", units=True)
            f.write_text(text, encoding="utf-8")
            if n in VERSE_REFS:
                f.with_suffix(".lines.txt").write_text("\n".join(re.sub(r"\s+", " ", u.text) for u in us.get("l", [])),
                                                       encoding="utf-8")
    for n in names:
        if n.startswith("pg:") and n in VERSE_REFS and ref_file(n).exists():
            ref_file(n).with_suffix(".lines.txt").write_text(ref_file(n).read_text(encoding="utf-8"), encoding="utf-8")
    have = [n for n in names if ref_file(n).exists()]
    jdump({"t": now(), "cached": have, "not_in_gutenberg_catalog": missing}, DER / "refs.json", indent=1)
    log(f"refs: {len(have)} of {len(names)} clean copies cached; not found: {missing}")


def ref_text(name, its):
    if name.startswith("item:"):
        it = its[name.split(":")[1]]
        return running(clean_raw(it["path"].read_text(encoding="utf-8", errors="replace"))[0])
    f = ref_file(name)
    return f.read_text(encoding="utf-8") if f.exists() else None


def ref_lines(name, its):
    """First word of each line (verse line, or printed line of a second scan) of a reference."""
    if name.startswith("item:"):
        it = its[name.split(":")[1]]
        return clean_raw(it["path"].read_text(encoding="utf-8", errors="replace"))[0].split("\n")
    f = ref_file(name).with_suffix(".lines.txt")
    return f.read_text(encoding="utf-8").split("\n") if f.exists() else None


# =========================================================================== OCR error measurement
SEG_GAP = 400        # words between consecutive anchors of one segment, at most
SEG_SHIFT = 60       # change of offset between consecutive anchors of one segment, at most
SEG_MIN_REF = 150    # reference words a segment must span
SEG_MIN_ANCH = 4
SEG_MIN_RUNS = 0.5   # share of the segment's words inside aligned runs needed to count it as the same text


def find_segments(A, B, k=6):
    """Stretches where the two id sequences are the same text: chains of k-grams unique in both,
    monotone, with bounded gaps and offset changes. -> [(i0, i1, j0, j1, anchors)]."""
    from beale import edition_drift as ED
    anc = ED._anchors(A, B, k)
    segs, cur = [], []

    def close():
        if len(cur) >= SEG_MIN_ANCH and cur[-1][1] + k - cur[0][1] >= SEG_MIN_REF:
            segs.append((cur[0][0], cur[-1][0] + k, cur[0][1], cur[-1][1] + k, len(cur)))
    for a in anc:
        if cur and a[0] - cur[-1][0] <= SEG_GAP and 0 < a[1] - cur[-1][1] <= SEG_GAP + SEG_SHIFT \
                and abs((a[1] - a[0]) - (cur[-1][1] - cur[-1][0])) <= SEG_SHIFT:
            cur.append(a)
        else:
            close()
            cur = [a]
    close()
    return segs


def measure_seq(keys_a, Wa, keys_b, Wb, k=6):
    """Align sequence A (the OCR item) to sequence B (the reference) segment by segment.
    -> [segment dict], each with the OCR span, the reference span, aligned words, offset-change events
    (edition_drift.drift_stats), words whose first letter differs, and the alignment map."""
    from beale import edition_drift as ED
    A, B = ED.to_ids(keys_a, keys_b)
    out = []
    for i0, i1, j0, j1, na in find_segments(A, B, k):
        ma = ED.align_ids(A[i0:i1], B[j0:j1])
        st, ev = ED.drift_stats(ma, Wa[i0:i1], Wb[j0:j1])
        if st is None or st["share_words_in_runs"] < SEG_MIN_RUNS:
            continue
        n = st["n_body_words"]
        out.append({"i0": int(i0), "i1": int(i1), "j0": int(j0), "j1": int(j1), "anchors": int(na), "words": int(n),
                    "events": int(st["n_events"]), "init_bad": float(st["first_letter_differs"] * n),
                    "in_runs": float(st["share_words_in_runs"]), "size_mix": st["size_mix"], "ma": ma})
    return out


def _dedupe(segs):
    """Overlapping OCR spans (one passage matched to two references): keep the longer alignment."""
    keep = []
    for s in sorted(segs, key=lambda s: -s["words"]):
        if all(min(s["i1"], t["i1"]) - max(s["i0"], t["i0"]) <= 0.2 * (s["i1"] - s["i0"]) for t in keep):
            keep.append(s)
    return sorted(keep, key=lambda s: s["i0"])


def _rate(segs):
    n = sum(s["words"] for s in segs)
    if not n:
        return None
    ev = sum(s["events"] for s in segs)
    return {"words": int(n), "events": int(ev), "segments": len(segs), "r": round(ev / n, 5),
            "g": round(sum(s["init_bad"] for s in segs) / n, 5),
            "in_runs": round(sum(s["in_runs"] * s["words"] for s in segs) / n, 4)}


def line_keys(lines):
    from beale import edition_drift as ED
    from beale.m6_keysearch import tokenize, word_initials
    firsts = [t[0] for t in (tokenize(ln) for ln in lines) if t]
    return ED.match_keys(firsts), (word_initials(" ".join(firsts)) if firsts else np.zeros(0, np.int64))


def cmd_ocr(args):
    """Per item: alignment to each clean copy (hyphenated word = 1 word), rates, and the alignment maps
    kept for the natural controls (data/derived/period_targets_scan/align/<id>.npz)."""
    from beale import edition_drift as ED
    from beale.m6_keysearch import tokenize, word_initials
    its = {it["id"]: it for it in items()}
    done = {r["id"] for r in jl(DER / "ocr.jsonl")}
    (DER / "align").mkdir(parents=True, exist_ok=True)
    cache = {}

    def ref_arrays(name):
        if name not in cache:
            if len(cache) > 12:
                cache.clear()
            t = ref_text(name, its)
            cache[name] = None if t is None else (ED.match_keys(tokenize(t)), word_initials(t))
        return cache[name]
    with (DER / "ocr.jsonl").open("a") as fo:
        for tid, it in its.items():
            if tid in done:
                continue
            t0 = time.time()
            rec = {"id": tid, "group": it["group"], "refs": {}, "line_refs": {}}
            names = REFS.get(tid, [])
            if names:
                text = running(item_text(it)[0])
                ka, Wa = ED.match_keys(tokenize(text)), word_initials(text)
                segs = []
                for name in names:
                    ra = ref_arrays(name)
                    if ra is None:
                        rec["refs"][name] = {"status": "reference not held"}
                        continue
                    ss = measure_seq(ka, Wa, ra[0], ra[1])
                    for s in ss:
                        s["ref"] = name
                    rec["refs"][name] = _rate(ss) or {"status": "no aligned segment"}
                    if isinstance(rec["refs"][name], dict) and "words" in rec["refs"][name]:
                        rec["refs"][name]["share_of_item"] = round(rec["refs"][name]["words"] / max(1, len(ka)), 4)
                    segs += ss
                clean = _dedupe([s for s in segs if not s["ref"].startswith("item:")])
                pair = _dedupe([s for s in segs if s["ref"].startswith("item:")])
                rec["clean"], rec["pair"] = _rate(clean), _rate(pair)
                rec["n_words"] = len(ka)
                use = clean if (rec["clean"] and rec["clean"]["words"] >= 1000) else pair
                refn = sorted({s["ref"] for s in use})
                np.savez_compressed(DER / "align" / f"{tid}.npz",
                                    seg=np.array([[s["i0"], s["i1"], s["j0"], s["j1"], refn.index(s["ref"]), s["words"],
                                                   s["events"]] for s in use], np.int64).reshape(-1, 7),
                                    ma=np.concatenate([s["ma"] for s in use]) if use else np.zeros(0, np.int64),
                                    refs=np.array(refn))
                # line level, where a clean copy keeps the lines (verse) or a second scan exists
                la, Wla = line_keys(item_text(it)[0].split("\n"))
                lsegs = []
                for name in names:
                    if name not in VERSE_REFS and not name.startswith("item:"):
                        continue
                    rl = ref_lines(name, its)
                    if rl is None:
                        continue
                    lb, Wlb = line_keys(rl)
                    ss = measure_seq(la, Wla, lb, Wlb, k=4)
                    for s in ss:
                        s["ref"] = name
                    rec["line_refs"][name] = _rate(ss) or {"status": "no aligned segment"}
                    lsegs += ss
                rec["lines"] = _rate(_dedupe(lsegs))
                rec["n_lines"] = len(la)
            rec["secs"] = round(time.time() - t0, 1)
            fo.write(json.dumps(rec) + "\n")
            fo.flush()
            log(f"ocr {tid} clean={rec.get('clean')} pair={rec.get('pair')} lines={rec.get('lines')} {rec['secs']}s")


MIN_MEASURED_WORDS = 1000


def rates():
    """Per item: the rates the controls use. Measured from a clean copy where one aligns over at least
    1,000 words; from a second scan of the same volume (half the two-scan rate each); otherwise the
    pooled rate of the group's measured items (all measured items if the group has none): unmeasured."""
    oc = {r["id"]: r for r in jl(DER / "ocr.jsonl")}
    out, pool, lpool = {}, defaultdict(lambda: [0, 0, 0.0]), defaultdict(lambda: [0, 0, 0.0])
    for tid, r in oc.items():
        c, p, ln = r.get("clean"), r.get("pair"), r.get("lines")
        if c and c["words"] >= MIN_MEASURED_WORDS:
            out[tid] = {"r": c["r"], "g": c["g"], "words": c["words"], "basis": "clean copy", "measured": True}
        elif p and p["words"] >= MIN_MEASURED_WORDS:
            out[tid] = {"r": round(p["r"] / 2, 5), "g": round(p["g"] / 2, 5), "words": p["words"],
                        "basis": "two scans of one volume, halved", "measured": True}
        if tid in out:
            for key in (r["group"], "all"):
                a = pool[key]
                a[0] += out[tid]["words"]
                a[1] += out[tid]["r"] * out[tid]["words"]
                a[2] += out[tid]["g"] * out[tid]["words"]
        if ln and ln["words"] >= 300:
            has_clean = any(not k.startswith("item:") and isinstance(v, dict) and v.get("words")
                            for k, v in r["line_refs"].items())
            half = 1.0 if has_clean else 0.5
            r["_u"] = {"u": round(ln["r"] * half, 5), "gu": round(ln["g"] * half, 5), "lines": ln["words"],
                       "u_basis": "verse lines of a clean copy" if half == 1.0 else "two scans of one volume, halved"}
            for key in (r["group"], "all"):
                a = lpool[key]
                a[0] += ln["words"]
                a[1] += r["_u"]["u"] * ln["words"]
                a[2] += r["_u"]["gu"] * ln["words"]
    pooled = {k: {"r": round(a[1] / a[0], 5), "g": round(a[2] / a[0], 5), "words": a[0]} for k, a in pool.items() if a[0]}
    lpooled = {k: {"u": round(a[1] / a[0], 5), "gu": round(a[2] / a[0], 5), "lines": a[0]} for k, a in lpool.items() if a[0]}
    for it in items():
        tid, g = it["id"], it["group"]
        if tid not in out:
            src = g if g in pooled else "all"
            out[tid] = {"r": pooled[src]["r"], "g": pooled[src]["g"], "words": 0, "measured": False,
                        "basis": f"pooled rate of the {'group' if src == g else 'whole set'}'s measured items (unmeasured)"}
        u = (oc.get(tid) or {}).get("_u")
        if u:
            out[tid].update(u, u_measured=True)
        else:
            src = g if g in lpooled else "all"
            out[tid].update(u=lpooled[src]["u"], gu=lpooled[src]["gu"], u_measured=False,
                            u_basis=f"pooled line rate of the {'group' if src == g else 'whole set'} (unmeasured)")
    return out, pooled, lpooled


# =========================================================================== streams
def word_streams(it):
    """The word streams the word family scans: hyphenated = 1 word (hs1), = 2 words (hs2), line-end
    pieces separate (eol)."""
    from beale.m6_keysearch import word_initials
    text = item_text(it)[0]
    t1, t3 = running(text), running(text, "split")
    return {k: np.ascontiguousarray(v, np.int64) for k, v in
            (("hs1", word_initials(t1)), ("hs2", word_initials(t1, True)), ("eol", word_initials(t3, True)))}


STREAM_TARGETS = {"hs1": ("B3", "B1", "B1_in_key", "B1_part2"), "hs2": ("B3", "B1_part2"), "eol": ("B3", "B1_part2"),
                  "letters": ("B3", "B1_part2")}
UNIT_KINDS = ("line", "para", "entry")
LEVELS = (0, 1)        # restart per section: level 0 = the top of the text, level 1 = the group's sections


# =========================================================================== nulls
def cmd_null(args):
    """(1) Word family: `rounds` rounds of shuffled B3, B1, B1 <= 1312 and B1 part 2 through every item
    and stream of the word and letter scans; the family maximum per round and the pooled per-start z
    histogram, whose tail fit gives the z expected 0.01 times in a family of this size.
    (2) Unit families: period_corpora.null_family's method on these texts' own unit streams."""
    from beale import period_corpora as PC
    from beale import period_units as PU
    from beale.gutenberg_scan import TARGETS
    from beale.letter_scan import ZBINS, letter_stream
    from beale.m6_keysearch import P4, slide_scores
    q = TARGETS["quad"]
    TL = {t: q[t] for t in ("B3", "B1_part2")}
    rng = np.random.default_rng(SEED)
    its = items()
    R = args.rounds
    perm = [{t: rng.permutation(q[t]) for t in q} for _ in range(R)]
    fam_max = np.full(R, -np.inf)
    hist = {t: np.zeros(len(ZBINS) - 1, np.int64) for t in q}
    n_starts = Counter()
    fam = {}
    budget = 3_000_000

    def F(name):
        return fam.setdefault(name, {"hist": {t: np.zeros(len(ZBINS) - 1, np.int64) for t in TL},
                                     "n": {t: 0 for t in TL}, "null_starts": {t: 0 for t in TL}})
    prepared = []
    t0 = time.time()
    for it in its:       # pass 1: unit family sizes
        text = item_text(it)[0]
        units, info = build_units(it, text)
        sizes = {k: len(v) for k, v in units.items()}
        for uk, us in units.items():
            if len(us) < 975:
                continue
            fc, fr = F(f"unit_{uk}_cont"), F(f"unit_{uk}_restart")
            for t, c0 in TL.items():
                m = int(c0.max())
                if len(us) >= m:
                    fc["n"][t] += len(us) - m + 1
                    for lvl in LEVELS:
                        fr["n"][t] += sum(1 for k, _, n in PU.section_starts(us, lvl) if k is not None and n >= m)
        fw = F("word_restart")
        for hs in (False, True):
            ws, _ = word_sections(text, info["section_lines"], hs)
            for t, c0 in TL.items():
                fw["n"][t] += sum(1 for _, _, n in ws if n >= int(c0.max()))
        prepared.append(sizes)
    log(f"null: unit family sizes {({k: v['n'] for k, v in fam.items()})}")
    for it in its:       # pass 2: nulls
        text = item_text(it)[0]
        S_ = word_streams(it)
        S_["letters"] = np.ascontiguousarray(letter_stream(running(text)), np.int64)
        for sname, tg in STREAM_TARGETS.items():
            W = S_[sname]
            for t in tg:
                c = q[t]
                if len(W) < int(c.max()) + 10:
                    continue
                for r in range(R):
                    sc = slide_scores(W, perm[r][t], P4)
                    z = (sc - sc.mean()) / (sc.std() + 1e-12)
                    fam_max[r] = max(fam_max[r], float(z.max()))
                    hist[t] += np.histogram(np.clip(z, ZBINS[0], ZBINS[-1] - 1e-6), ZBINS)[0]
                    if r == 0:
                        n_starts[t] += len(z)
                if sname in ("hs1", "hs2") and t in TL:      # the word-restart family takes its null from the word streams
                    fw = fam["word_restart"]
                    if fw["null_starts"][t] < budget:
                        sc = slide_scores(W, rng.permutation(c), P4)
                        z = (sc - sc.mean()) / (sc.std() + 1e-12)
                        fw["hist"][t] += np.histogram(np.clip(z, ZBINS[0], ZBINS[-1] - 1e-6), ZBINS)[0]
                        fw["null_starts"][t] += len(z)
        units, _ = build_units(it, text)
        for uk, us in units.items():
            if len(us) < 975:
                continue
            U = PU.initials(us)
            fc = fam[f"unit_{uk}_cont"]
            for t, c0 in TL.items():
                if len(U) < int(c0.max()) or not fc["n"][t]:
                    continue
                k = int(min(300, max(1, np.ceil(budget / fc["n"][t]))))
                for _ in range(k):
                    sc = slide_scores(U, rng.permutation(c0), P4)
                    z = (sc - sc.mean()) / (sc.std() + 1e-12)
                    fc["hist"][t] += np.histogram(np.clip(z, ZBINS[0], ZBINS[-1] - 1e-6), ZBINS)[0]
                    fc["null_starts"][t] += len(z)
        log(f"null {it['id']} {round(time.time() - t0)}s family max per round {[round(x, 2) for x in fam_max]}")
    n_family = int(sum(n_starts.values()))
    fit = {t: PC._thr_from({t: h}, n_family) for t, h in hist.items() if h.sum() > 0}
    word = {"rounds": R, "family_starts_per_round": n_family, "starts_by_target": dict(n_starts),
            "family_max_per_round": fam_max.round(3).tolist(), "max": round(float(fam_max.max()), 3),
            "z_at_0.01_expected_exceedances_by_target": fit, "fitted_family_threshold": round(max(fit.values()), 3),
            "note": "quadgram statistic only; the alphabet-walk statistic keeps z >= 7 as in M8.7 and the Gutenberg scan"}
    out = {"source": PC_SOURCE, "kind": "ia_txt", "eol": "join", "n_docs": len(its), "t": now(),
           "secs": round(time.time() - t0, 1), "alpha_fw": 0.01, "budget": budget, "families": {},
           "rule": "threshold = max(4.0, max over Gaussian / exponential tail fits of z at expected null exceedances 0.01 "
                   "over N_family = all starts or hypotheses of the family, both targets)"}
    for name, f in fam.items():
        N = sum(f["n"].values())
        hists = {t: h for t, h in f["hist"].items() if h.sum() > 0}
        src = name
        if not hists:
            src = name.replace("_restart", "_cont")
            hists = {t: h for t, h in fam.get(src, {}).get("hist", {}).items() if h.sum() > 0}
        thr = {t: (max(4.0, PC._thr_from({t: hists[t]}, N)) if t in hists and N else None) for t in TL}
        out["families"][name] = {"n_hypotheses_or_starts": f["n"], "N_family": N, "null_starts": f["null_starts"],
                                 "null_from": src, "threshold": thr, "kind": "restart" if "restart" in name else "continuous"}
    d = DER / "pc" / PC_SOURCE
    d.mkdir(parents=True, exist_ok=True)
    jdump(out, d / "thresholds.json", indent=1)
    jdump(word, DER / "wordnull.json", indent=1)
    jdump({"word": {t: h.tolist() for t, h in hist.items()},
           "units": {k: {t: h.tolist() for t, h in f["hist"].items()} for k, f in fam.items()}}, DER / "null_hist.json")
    log(f"null done: word family max {word['max']}, fitted {word['fitted_family_threshold']}; "
        f"unit thresholds {({k: v['threshold'] for k, v in out['families'].items()})}")


def cmd_resize(args):
    """Recount every unit family's hypotheses with the current code and re-derive its threshold from
    the stored null histograms (used once, before the freeze, after word_sections was made exact
    across joined line-end hyphens). Writes thresholds.json again and logs any change."""
    from beale import period_corpora as PC
    from beale import period_units as PU
    from beale.gutenberg_scan import TARGETS
    TL = {t: TARGETS["quad"][t] for t in ("B3", "B1_part2")}
    d = DER / "pc" / PC_SOURCE
    out = json.loads((d / "thresholds.json").read_text())
    hist = json.loads((DER / "null_hist.json").read_text())["units"]
    n = {k: {t: 0 for t in TL} for k in out["families"]}
    for it in items():
        text = item_text(it)[0]
        units, info = build_units(it, text)
        for uk, us in units.items():
            if len(us) < 975:
                continue
            for t, c0 in TL.items():
                m = int(c0.max())
                if len(us) >= m:
                    n[f"unit_{uk}_cont"][t] += len(us) - m + 1
                    for lvl in LEVELS:
                        n[f"unit_{uk}_restart"][t] += sum(1 for k, _, x in PU.section_starts(us, lvl) if k is not None and x >= m)
        for hs in (False, True):
            ws, _ = word_sections(text, info["section_lines"], hs)
            for t, c0 in TL.items():
                n["word_restart"][t] += sum(1 for _, _, x in ws if x >= int(c0.max()))
    for name, f in out["families"].items():
        N = sum(n[name].values())
        hs_ = {t: np.asarray(h) for t, h in hist[f["null_from"]].items() if sum(h) > 0}
        thr = {t: (max(4.0, PC._thr_from({t: hs_[t]}, N)) if t in hs_ and N else None) for t in TL}
        if n[name] != f["n_hypotheses_or_starts"] or thr != f["threshold"]:
            log(f"resize {name}: n {f['n_hypotheses_or_starts']} -> {n[name]}, threshold {f['threshold']} -> {thr}")
        f.update(n_hypotheses_or_starts=n[name], N_family=N, threshold=thr)
    out["resized"] = now()
    jdump(out, d / "thresholds.json", indent=1)
    log("resize done")


def unit_thresholds():
    p = DER / "pc" / PC_SOURCE / "thresholds.json"
    return json.loads(p.read_text()) if p.exists() else None


def refine_K():
    n = sum(1 for r in json.loads((DER / "step0.json").read_text())["items"] if r["n_words"] >= REFINE_MIN_WORDS)
    return {t: n * REFINE_TOP * 2 for t in ("B3", "B1_part2")}


def gain_threshold(K, alpha=0.01):
    from beale import drift_refine as D
    cal = json.loads(D.CAL_PATH.read_text())
    return {t: round(float(D.tail_threshold(cal["null"]["targets"][t]["tail_zconst_ge_3.5"], max(1, K[t]), alpha)), 3)
            for t in D.TARGET_NAMES}


def word_threshold():
    wn = json.loads((DER / "wordnull.json").read_text())
    return max(Z_WORD, float(wn["fitted_family_threshold"]))


# =========================================================================== controls
def plain_pool():
    from beale.letter_scan import letter_stream
    txt = "".join((ROOT / f"data/corpus/gutenberg/{n}").read_text(errors="ignore") for n in ("pg1342.txt", "pg2701.txt"))
    return letter_stream(txt)


def draw_plain(PL, n, rng):
    from beale.letter_scan import ENGLISH_MIN, _quad_mean
    while True:
        b = int(rng.integers(0, len(PL) - n))
        if _quad_mean(PL[b:b + n]) >= ENGLISH_MIN:
            return PL[b:b + n]


def detect(W, cs, s_true, tname, Tg, Tz):
    """The pipeline's own rule on one item: the best start within SLIDE_WIN words of the true start has
    z >= Tz, or (B3 and B1 part 2, items of >= 20,000 words) it is among the item's top 3 raw starts
    and its slip refinement gains >= the frozen gain threshold."""
    from beale import drift_refine as D
    from beale.m6_keysearch import P4, slide_scores
    sc = slide_scores(W, cs, P4)
    mu, sd = float(sc.mean()), float(sc.std()) + 1e-12
    lo, hi = max(0, s_true - SLIDE_WIN), min(len(sc) - 1, s_true + SLIDE_WIN)
    if lo > hi:
        return {"z": None, "found": False, "found_slide": False, "found_refine": False}
    s0 = lo + int(np.argmax(sc[lo:hi + 1]))
    z = (float(sc[s0]) - mu) / sd
    rank = int((sc > sc[s0]).sum()) + 1
    gain, f_ref = None, False
    if tname in Tg and len(W) >= REFINE_MIN_WORDS and rank <= REFINE_TOP:
        cp = D.Cipher(cs)
        out, profs = D.refine_batch(W, cp, [s0])
        gain = float(D.summarise(W, cp, s0, out[0], profs[0], D.DEFAULTS["pen"], mu, sd)["gain"])
        f_ref = gain >= Tg[tname]
    return {"z": round(z, 3), "rank": rank, "gain": None if gain is None else round(gain, 3), "z_top": round(float((sc.max() - mu) / sd), 3),
            "found_slide": bool(z >= Tz), "found_refine": bool(f_ref), "found": bool(z >= Tz or f_ref)}


def unit_noise(U, u, g, rng):
    """Unit-stream noise: each unit is lost with probability u / 2, a spurious unit follows it with
    probability u / 2, and its initial is misread with probability g (a letter drawn from the stream).
    -> (noisy stream, position of each true unit in it)."""
    n = len(U)
    x = U.copy()
    gm = rng.random(n) < g
    x[gm] = rng.choice(U, int(gm.sum()))
    drop = rng.random(n) < u / 2
    ins = rng.random(n) < u / 2
    reps = (~drop).astype(np.int64) + ins.astype(np.int64)
    out = np.repeat(x, reps)
    pos = np.concatenate([[0], np.cumsum(reps)[:-1]])
    extra = np.nonzero(ins)[0]
    if len(extra):
        idx = pos[extra] + (~drop[extra]).astype(np.int64)
        out[idx] = rng.choice(U, len(extra))
    return np.ascontiguousarray(out, np.int64), pos


def cmd_power(args):
    """Planted controls, per item and target (resumable; --part i/n splits the items).

    natural    the key is numbered on the clean copy (Beale-style slips, drift_refine.DOI_SLIP_RATE;
               homophones weighted like the target's numbers; English plaintext) inside a stretch that
               aligns to the item, and the item's OCR stream is scanned as the real pass scans it. The
               true start is the OCR word aligned to the key's first word.
    synthetic  the key is numbered on the item's own stream, which is then re-noised at the item's
               rates (newspapers.ocr_noise).
    unit       the key is numbered on the item's own unit stream (line, para, entry), which is then
               re-noised at the item's line rates (unit_noise); found at the unit family's threshold.
    Also `exact`: the synthetic arm with no slips and no noise (the pipeline must find these), and
    `noslip`: an exactly counted key with the OCR noise only (what the OCR alone costs)."""
    from beale import drift_refine as D
    from beale import newspapers as NP
    from beale import period_units as PU
    from beale.gutenberg_scan import TARGETS
    from beale.m6_keysearch import P4, slide_scores, word_initials
    q = {t: TARGETS["quad"][t] for t in POWER_TARGETS}
    Tg = gain_threshold(refine_K())
    Tz = Z_WORD        # provisional: every trial stores its z and gain, and power_tables applies the frozen thresholds
    RT, _, _ = rates()
    its_all = items()
    its = {it["id"]: it for it in its_all}
    part, nparts = (int(x) for x in args.part.split("/"))
    PL = plain_pool()
    outp = DER / f"power.part{part}.jsonl"
    done = {(r["id"], r["arm"], r["target"]) for r in jl(outp)}
    t0 = time.time()
    with outp.open("a") as fo:
        for n_it, it in enumerate(its_all):
            if n_it % nparts != part:
                continue
            if STOP.exists():
                log("power: STOP")
                return
            tid = it["id"]
            rt = RT[tid]
            text = running(item_text(it)[0])
            A = NP.token_arrays(text)
            W0 = np.ascontiguousarray(A[0], np.int64)
            rng = np.random.default_rng([SEED, int(tid[1:])])
            # ---- synthetic and exact
            for arm in ("synthetic", "exact", "noslip"):
                for t, c in q.items():
                    if (tid, arm, t) in done:
                        continue
                    nmax, n = int(c.max()), len(c)
                    if len(W0) < nmax + 600:
                        fo.write(json.dumps({"id": tid, "arm": arm, "target": t, "n": 0, "note": "too short"}) + "\n")
                        continue
                    wts = D.number_weights(c, nmax)
                    rows = []
                    if arm == "noslip":       # its own generator, so adding this arm leaves the other arms' draws as they were
                        rng_ = np.random.default_rng([SEED, int(tid[1:]), 7, POWER_TARGETS.index(t)])
                    else:
                        rng_ = rng
                    for k in range({"synthetic": N_TRIALS, "exact": 2, "noslip": 4}[arm]):
                        nums, words, _ = D.slipped_numbering(nmax, D.DOI_SLIP_RATE if arm == "synthetic" else 0.0, rng_)
                        p0 = int(rng_.integers(0, len(W0) - int(words.max()) - 5))
                        cs = D.encode(draw_plain(PL, n, rng_), W0[p0:], nums, words, wts, rng_)
                        if arm != "exact":
                            W, pos = NP.ocr_noise(A, rt["r"], garble=rt["g"], seed=int(rng_.integers(2 ** 31)))
                            W, s_true = np.ascontiguousarray(W, np.int64), int(pos[p0])
                        else:
                            W, s_true = W0, p0
                        rows.append(detect(W, cs, s_true, t, Tg, Tz))
                    fo.write(json.dumps({"id": tid, "group": it["group"], "arm": arm, "target": t, "r": rt["r"], "g": rt["g"],
                                         "measured": rt["measured"], "n": len(rows), "found": sum(r["found"] for r in rows),
                                         "found_slide": sum(r["found_slide"] for r in rows), "trials": rows}) + "\n")
                    fo.flush()
            # ---- natural
            ap = DER / "align" / f"{tid}.npz"
            if ap.exists():
                z = np.load(ap, allow_pickle=False)
                seg, ma_all, refn = z["seg"], z["ma"], [str(x) for x in z["refs"]]
                offs = np.concatenate([[0], np.cumsum(seg[:, 1] - seg[:, 0])]) if len(seg) else np.zeros(1, np.int64)
                refW = {}
                for t, c in q.items():
                    if (tid, "natural", t) in done or not len(seg):
                        continue
                    nmax, n = int(c.max()), len(c)
                    span = nmax + 120
                    cand = []          # (segment, reference start j) with room for the key span inside the segment
                    for si, (i0, i1, j0, j1, ri, _, _) in enumerate(seg):
                        ma = ma_all[offs[si]:offs[si + 1]]
                        ok = np.nonzero(ma >= 0)[0]
                        js = ma[ok] + j0
                        keep = js + span < j1
                        for a, j in zip(ok[keep][::7], js[keep][::7]):
                            cand.append((si, int(i0 + a), int(j)))
                    if not cand or len(W0) < nmax + 600:
                        fo.write(json.dumps({"id": tid, "arm": "natural", "target": t, "n": 0,
                                             "note": "no aligned stretch long enough for the key span"}) + "\n")
                        continue
                    wts = D.number_weights(c, nmax)
                    rows = []
                    for k in range(N_TRIALS):
                        si, i_true, j_s = cand[int(rng.integers(0, len(cand)))]
                        name = refn[int(seg[si][4])]
                        if name not in refW:
                            refW[name] = np.ascontiguousarray(word_initials(ref_text(name, its)), np.int64)
                        Wb = refW[name]
                        nums, words, _ = D.slipped_numbering(nmax, D.DOI_SLIP_RATE, rng)
                        if j_s + int(words.max()) + 1 >= len(Wb):
                            continue
                        cs = D.encode(draw_plain(PL, n, rng), Wb[j_s:], nums, words, wts, rng)
                        r = detect(W0, cs, i_true, t, Tg, Tz)
                        seg_ev = int(seg[si][6]) / max(1, int(seg[si][5]))
                        rows.append(dict(r, ref=name, seg_rate=round(seg_ev, 5)))
                    fo.write(json.dumps({"id": tid, "group": it["group"], "arm": "natural", "target": t, "n": len(rows),
                                         "found": sum(r["found"] for r in rows),
                                         "found_slide": sum(r["found_slide"] for r in rows),
                                         "two_scans": all(x.startswith("item:") for x in refn), "trials": rows}) + "\n")
                    fo.flush()
            # ---- unit streams
            units, _ = build_units(it, item_text(it)[0])
            for uk in UNIT_KINDS:
                us = units.get(uk)
                if not us or len(us) < 975:
                    continue
                U = np.ascontiguousarray(PU.initials(us), np.int64)
                for t in ("B3", "B1_part2"):
                    c = q[t]
                    if (tid, f"unit_{uk}", t) in done:
                        continue
                    nmax, n = int(c.max()), len(c)
                    if len(U) < nmax + 300:
                        continue
                    wts = D.number_weights(c, nmax)
                    rows = []
                    for k in range(N_UNIT_TRIALS):
                        nums, words, _ = D.slipped_numbering(nmax, D.DOI_SLIP_RATE, rng)
                        p0 = int(rng.integers(0, len(U) - int(words.max()) - 5))
                        cs = D.encode(draw_plain(PL, n, rng), U[p0:], nums, words, wts, rng)
                        Un, pos = unit_noise(U, rt["u"], rt["gu"], rng)
                        sc = slide_scores(Un, cs, P4)
                        s_true = int(pos[p0])
                        lo, hi = max(0, s_true - UNIT_WIN), min(len(sc) - 1, s_true + UNIT_WIN)
                        zz = (float(sc[lo:hi + 1].max()) - float(sc.mean())) / (float(sc.std()) + 1e-12) if lo <= hi else -9.0
                        rows.append({"z": round(zz, 3)})
                    fo.write(json.dumps({"id": tid, "group": it["group"], "arm": f"unit_{uk}", "target": t, "u": rt["u"],
                                         "gu": rt["gu"], "u_measured": rt["u_measured"], "n": len(rows),
                                         "trials": rows}) + "\n")
                    fo.flush()
            log(f"power {tid} part {part} {round(time.time() - t0)}s")


def power_rows():
    """Every control record, with `found` set from the stored z and gain of each trial and the frozen
    thresholds (the trials were run before the nulls finished, so they store values, not verdicts)."""
    Tz, Tg = word_threshold(), gain_threshold(refine_K())
    uthr = unit_thresholds()["families"]
    rows = []
    for p in sorted(DER.glob("power.part*.jsonl")):
        rows += jl(p)
    for r in rows:
        if not r.get("n"):
            continue
        if r["arm"].startswith("unit_"):
            T = uthr.get(r["arm"] + "_cont", {}).get("threshold", {}).get(r["target"])
            r["threshold"] = T
            if T is None:
                r["n"] = 0
                continue
            r["found"] = sum(1 for x in r["trials"] if x["z"] >= T)
        else:
            fs = [x["z"] is not None and x["z"] >= Tz for x in r["trials"]]
            fr = [x.get("gain") is not None and r["target"] in Tg and x["gain"] >= Tg[r["target"]] for x in r["trials"]]
            r["found_slide"] = sum(fs)
            r["found"] = sum(a or b for a, b in zip(fs, fr))
    return rows


def band(power, eligible):
    if power is None:
        return "not tested"
    if power >= 0.80:
        return "closed" if eligible else "evidence against"
    return "evidence against" if power >= 0.50 else "too weak to decide"


def power_tables():
    """Per item and target: the natural control where the item has one (at least 3 trials), else the
    synthetic one. Per group and target: trials pooled over items; the closure condition."""
    P = power_rows()
    RT, pooled, lpooled = rates()
    s0 = {r["id"]: r for r in json.loads((DER / "step0.json").read_text())["items"]}
    by = defaultdict(dict)
    for r in P:
        by[(r["id"], r["target"])][r["arm"]] = r
    per_item = {}
    for tid, st in s0.items():
        d = {}
        for t in POWER_TARGETS:
            arms = by.get((tid, t), {})
            nat, syn = arms.get("natural"), arms.get("synthetic")
            use = nat if (nat and nat.get("n", 0) >= 3) else syn
            if not use or not use.get("n"):
                d[t] = {"arm": None, "n": 0, "found": 0, "eligible": False}
                continue
            arm = use["arm"]
            elig = (arm == "natural") or (RT[tid]["measured"] and RT[tid]["r"] <= R_CLOSE)
            d[t] = {"arm": arm, "n": use["n"], "found": use["found"], "found_slide": use.get("found_slide"),
                    "eligible": bool(elig),
                    "natural": [nat["found"], nat["n"]] if nat and nat.get("n") else None,
                    "synthetic": [syn["found"], syn["n"]] if syn and syn.get("n") else None,
                    "exact": [arms["exact"]["found"], arms["exact"]["n"]] if arms.get("exact", {}).get("n") else None}
        for uk in UNIT_KINDS:
            for t in ("B3", "B1_part2"):
                u = by.get((tid, t), {}).get(f"unit_{uk}")
                if u and u.get("n"):
                    d[f"unit_{uk}:{t}"] = {"n": u["n"], "found": u["found"], "eligible": bool(RT[tid]["u_measured"])}
        per_item[tid] = d
    groups = {}
    for g in GROUPS + ("all",):
        ids = [tid for tid, st in s0.items() if g == "all" or st["group"] == g]
        W = sum(s0[i]["n_words"] for i in ids)
        gd = {"items": len(ids), "words": W, "targets": {}}
        keys = list(POWER_TARGETS) + [f"unit_{uk}:{t}" for uk in UNIT_KINDS for t in ("B3", "B1_part2")]
        for t in keys:
            cells = [(i, per_item[i].get(t)) for i in ids]
            cells = [(i, c) for i, c in cells if c and c["n"]]
            n, k = sum(c["n"] for _, c in cells), sum(c["found"] for _, c in cells)
            if not n:
                continue
            w_el = sum(s0[i]["n_words"] for i, c in cells if c["eligible"])
            pw = k / n
            el = w_el >= 0.8 * W
            gd["targets"][t] = {"trials": n, "found": k, "power": round(pw, 3), "ci95": wilson(k, n),
                                "items_with_control": len(cells),
                                "items_natural": sum(1 for _, c in cells if c.get("arm") == "natural"),
                                "share_words_closure_eligible": round(w_el / max(1, W), 3),
                                "band_if_no_hit": band(pw, el)}
        groups[g] = gd
    arms = {}
    for g in GROUPS + ("all",):
        for arm in ("natural", "synthetic", "noslip", "exact"):
            for t in POWER_TARGETS:
                rs = [r for r in P if r["arm"] == arm and r["target"] == t and r.get("n") and (g == "all" or r.get("group") == g)]
                n, k = sum(r["n"] for r in rs), sum(r["found"] for r in rs)
                if n:
                    arms.setdefault(g, {}).setdefault(arm, {})[t] = {"found": k, "trials": n, "power": round(k / n, 3),
                                                                     "ci95": wilson(k, n),
                                                                     "found_slide": sum(r.get("found_slide", 0) for r in rs)}
    return per_item, groups, arms


# =========================================================================== freeze
def cmd_freeze(args):
    if FROZEN.exists() and not args.force:
        raise SystemExit("already frozen")
    s0 = json.loads((DER / "step0.json").read_text())
    wn = json.loads((DER / "wordnull.json").read_text())
    un = unit_thresholds()
    RT, pooled, lpooled = rates()
    per_item, groups, arms = power_tables()
    K = refine_K()
    out = {"frozen_at": time.strftime("%Y-%m-%d %H:%M:%S %Z"), "workstream": "M8.36 (H252)",
           "items": len(s0["items"]), "words_hs1": sum(r["n_words"] for r in s0["items"]),
           "targets": {"B3": "618 numbers, max 975", "B1": "520 numbers, max 2906",
                       "B1_in_key": "B1's numbers <= 1312 (Beale's Declaration numbering ends at 1312)",
                       "B1_part2": "B1[206:], 314 numbers, max 2906. B1[207:] is the same sequence less its first number: at "
                                   "every start its decode is B1 part 2's less one letter, so it is not scanned separately",
                       "B1_part1": "B1[:206], alphabet-walk statistic only (as the Gutenberg scan)"},
           "thresholds": {
               "word_letter_alpha_z": word_threshold(),
               "word_rule": "max(7.0, the z expected 0.01 times in this corpus's word family by the shuffled-cipher null); "
                            "7.0 is M8.7's and the Gutenberg scan's threshold, reused because the statistics are the same "
                            "and this family is far smaller",
               "word_family_null": wn,
               "unit_families": {k: {"N_family": v["N_family"], "threshold": v["threshold"], "null_from": v["null_from"],
                                     "n": v["n_hypotheses_or_starts"]} for k, v in un["families"].items()},
               "unit_rule": un["rule"] + "; calibrated here on these texts (M8.7's unit thresholds belong to other texts)",
               "refine": {"min_words": REFINE_MIN_WORDS, "top_starts": REFINE_TOP, "K": K,
                          "gain_threshold_a0.01": gain_threshold(K),
                          "rule": "drift_refine's null tail (zconst >= 3.5) at this K, alpha = 0.01"},
               "h235": "p <= 0.01 / number of item-run tests in this pass (M8.4b's pre-registered rule, as M8.7)",
               "alphabet_walk": "No null was run for the alphabet-walk statistic on these texts; it takes the word "
                                "threshold. Dictionaries, indexes and other alphabetical lists produce alphabet walks by "
                                "construction (acceptance rule A4 and B3), and this set holds two dictionaries and an index "
                                "in most volumes. An alphabet-walk value above the threshold is therefore recorded with "
                                "its tags as a possible construction source (claim type B, which needs rule B2, not run "
                                "here) and is not a decipherment candidate."},
           "ocr": {"per_item": RT, "pooled_by_group": pooled, "pooled_lines_by_group": lpooled,
                   "closure_rate_limit": R_CLOSE},
           "power": {"per_group": groups, "by_arm": arms, "per_item": per_item,
                     "trials_per_item_target": N_TRIALS, "unit_trials": N_UNIT_TRIALS,
                     "found_rule": f"best start within {SLIDE_WIN} words of the true start has z >= the word threshold, or is "
                                   f"among the item's top {REFINE_TOP} raw starts and refines to gain >= the gain threshold "
                                   f"(B3, B1 part 2; items of >= {REFINE_MIN_WORDS:,} words). Units: z >= the family "
                                   f"threshold within {UNIT_WIN} units of the true start."},
           "band_rule": "Per group and cipher, from the pooled control power (natural control where the item has one, else "
                        "synthetic): closed needs power >= 0.80 AND at least 80% of the group's words in closure-eligible "
                        "items (a natural control, or a synthetic control at a rate measured on that item and <= 1.25%); "
                        "power >= 0.80 without that, or 0.50-0.80: evidence against; below 0.50: too weak to decide. Unit "
                        "families: the same with the line rate (eligible only where the line rate was measured). Any z, "
                        "unit z or gain at or above its threshold is a candidate, not a find: it is recorded with its "
                        "decode and goes to acceptance rule A2 (held-out halves) and then A3-A7.",
           "module_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    jdump(out, FROZEN, indent=1)
    write_report()
    log(f"frozen at {out['frozen_at']}")
    print(json.dumps({g: {t: (v["found"], v["trials"], v["power"], v["band_if_no_hit"]) for t, v in d["targets"].items()}
                      for g, d in groups.items()}, indent=1))


# =========================================================================== the real pass
def frozen_or_exit():
    if not FROZEN.exists() or not FREEZE_MARK.exists():
        raise SystemExit("freeze first (frozen.json and the freeze commit mark must exist)")
    return json.loads(FROZEN.read_text())


def scan_extra(it, text, fams, Tg):
    """The reading rules period_corpora.scan_doc does not run on an ia_txt item: para and entry units
    (continuous; restart at the top and per section), printed lines restarting per section, word counts
    restarting at the top and per section, and slip refinement of the top raw starts."""
    from beale import drift_refine as D
    from beale import period_units as PU
    from beale.gutenberg_scan import TARGETS, triage
    from beale.m6_keysearch import P4, slide_scores, tokenize
    q = TARGETS["quad"]
    TL = {t: q[t] for t in ("B3", "B1_part2")}
    rec = {"units": {}, "word_restart": {}, "refine": {}}
    hits = []

    def T(fam, t):
        v = fams.get(fam, {}).get("threshold", {}).get(t)
        return v if v is not None else 7.0
    units, info = build_units(it, text)
    for uk, us in units.items():
        if len(us) < 975:
            rec["units"][uk] = {"n": len(us)}
            continue
        U = PU.initials(us)
        ur = {"n": len(us), "cont": {}, "restart": {}}
        fc, fr = f"unit_{uk}_cont", f"unit_{uk}_restart"
        if uk != "line":       # scan_doc runs the continuous line scan and the restart at the top
            for t, r in PU.scan_stream(U, TL)["quad"].items():
                if r is None:
                    continue
                ur["cont"][t] = {"z": r["z"], "start": r["start"], "n_starts": r["n_starts"]}
                dec = PU.decode_at(U, TL[t], r["start"])
                ur["cont"][t]["decoded"] = PU.letters(dec[:80])
                if r["z"] >= min(T(fc, t), 5.0):
                    span = U[r["start"] - 1: r["start"] - 1 + int(TL[t].max())]
                    hits.append({"id": it["id"], "stat": fc, "target": t, "z": r["z"], "threshold": T(fc, t),
                                 "above_threshold": bool(r["z"] >= T(fc, t)), "start_unit": r["start"],
                                 "decoded": PU.letters(dec[:120]),
                                 "first_words": " ".join(u.first_word for u in us[r["start"] - 1: r["start"] + 19]),
                                 **PU.unit_triage(dec, span)})
        for lvl in (LEVELS if uk != "line" else (1,)):
            secs = [s_ for s_ in PU.section_starts(us, lvl) if s_[0] is not None]
            if not secs:
                continue
            for t, c in TL.items():
                r = PU.restart_scan(U, c, secs)
                if not r.get("n_sections"):
                    continue
                dec = PU.decode_at(U, c, r["best_start"])
                ur["restart"][f"L{lvl}_{t}"] = {**{k: r[k] for k in ("n_sections", "best_z", "best_section", "best_start")},
                                                "decoded": PU.letters(dec[:80])}
                if r["best_z"] >= min(T(fr, t), 4.0):
                    hits.append({"id": it["id"], "stat": fr + f"_L{lvl}", "target": t, "z": r["best_z"], "threshold": T(fr, t),
                                 "above_threshold": bool(r["best_z"] >= T(fr, t)), "section": r["best_section"],
                                 "decoded": PU.letters(dec[:120]),
                                 **PU.unit_triage(dec, U[r["best_start"] - 1: r["best_start"] - 1 + int(c.max())])})
        rec["units"][uk] = ur
    S_ = word_streams(it)
    t1 = running(text)
    for hs in (False, True):
        W = S_["hs2" if hs else "hs1"]
        ws, n_sum = word_sections(text, info["section_lines"], hs)
        for t, c in TL.items():
            m = int(c.max())
            el = [(lab, s_) for lab, s_, n in ws if n >= m and s_ + m <= len(W)]
            if not el or len(W) < m:
                continue
            sc = slide_scores(W, c, P4)
            zs = PU.z_at(sc, [s_ for _, s_ in el])
            b = int(np.argmax(zs))
            key = f"{'hs' if hs else 'h1'}_{t}"
            s0 = el[b][1]
            rec["word_restart"][key] = {"n_sections": len(el), "best_z": round(zs[b], 3), "best_start": s0 + 1,
                                        "section": el[b][0], "count_check": n_sum - len(W),
                                        "decoded": PU.letters(W[s0 + c - 1][:80])}
            if zs[b] >= min(T("word_restart", t), 4.0):
                hits.append({"id": it["id"], "stat": "word_restart", "hyphens": "split" if hs else "joined", "target": t,
                             "z": round(zs[b], 3), "threshold": T("word_restart", t),
                             "above_threshold": bool(zs[b] >= T("word_restart", t)), "start": s0 + 1, "section": el[b][0],
                             "decoded": PU.letters(W[s0 + c - 1][:120]),
                             **triage(W[s0 + c - 1], tokenize(t1, hs)[s0: s0 + m])})
            # slip refinement of the item's top raw starts
            if len(W) >= REFINE_MIN_WORDS:
                cp = D.Cipher(c)
                mu, sd = float(sc.mean()), float(sc.std())
                st = np.argsort(sc)[::-1][:REFINE_TOP]
                out, profs = D.refine_batch(W, cp, st)
                rs = [D.summarise(W, cp, int(s_), out[j], profs[j], D.DEFAULTS["pen"], mu, sd) for j, s_ in enumerate(st)]
                best = max(rs, key=lambda r: r["gain"])
                rec["refine"][key] = {**{k: (round(best[k], 3) if isinstance(best[k], float) else best[k])
                                         for k in ("start", "z_raw", "z_const", "z_ref", "gain", "slips")},
                                      "decoded": best["decode"][:80]}
                if best["gain"] >= Tg[t]:
                    hits.append({"id": it["id"], "stat": "refine", "hyphens": "split" if hs else "joined", "target": t,
                                 "gain": round(best["gain"], 3), "threshold": Tg[t], "above_threshold": True,
                                 "start": best["start"], "z": round(best["z_ref"], 3), "decoded": best["decode"][:120]})
    return rec, hits


def _dry_targets(seed=1):
    """Dry run only: shuffle every target array in place (no key can fit a shuffled cipher), so the
    scan path can be tested before the freeze without scoring a real cipher. H235 is skipped."""
    from beale import gutenberg_scan as GS
    from beale import period_corpora as PC
    rng = np.random.default_rng(seed)
    seen = set()
    for d in GS.TARGETS.values():
        for a in d.values():
            if id(a) not in seen:
                seen.add(id(a))
                rng.shuffle(a)
    PC.h235_book = lambda text, rng_: []


def cmd_scan(args):
    """The real pass (resumable; --part i/n). --dry: shuffled targets, outputs under dry/, any time."""
    from beale import period_corpora as PC
    if args.dry:
        _dry_targets()
        out = DER / "dry"
        Tg = gain_threshold({"B3": 400, "B1_part2": 400})
        thr = unit_thresholds() or {"families": {}}
    else:
        fz = frozen_or_exit()
        out = DER / "scan"
        Tg = fz["thresholds"]["refine"]["gain_threshold_a0.01"]
        thr = unit_thresholds()
    out.mkdir(parents=True, exist_ok=True)
    part, nparts = (int(x) for x in args.part.split("/"))
    resf, hitf = out / f"results.part{part}.jsonl", out / f"hits.part{part}.jsonl"
    done = {r["id"] for r in jl(resf)}
    only = set(args.only.split(",")) if args.only else None
    for n_it, it in enumerate(items()):
        if n_it % nparts != part or it["id"] in done or (only and it["id"] not in only):
            continue
        if STOP.exists():
            log("scan: STOP")
            return
        t0 = time.time()
        text = item_text(it)[0]
        try:
            rec, hits = PC.scan_doc(it["id"], text, "ia_txt", thr=thr)
            ex, hx = scan_extra(it, text, thr["families"], Tg)
            rec["extra"] = ex
            hits += hx
        except Exception as e:  # noqa: BLE001  keep going; the record says why
            rec, hits = {"id": it["id"], "status": "error", "error": repr(e)[:300]}, []
        rec["ident"], rec["group"], rec["secs"] = it["ident"], it["group"], round(time.time() - t0, 1)
        with resf.open("a") as f:
            f.write(json.dumps(rec, default=float) + "\n")
        with hitf.open("a") as f:
            for h in hits:
                f.write(json.dumps(dict(h, ident=it["ident"], group=it["group"]), default=float) + "\n")
        log(f"scan{' (dry)' if args.dry else ''} {it['id']} words={rec.get('n_words')} hits={len(hits)} {rec['secs']}s")


# =========================================================================== summary of the real pass
def real_summary():
    fz = json.loads(FROZEN.read_text())
    res, hits = [], []
    for p in sorted((DER / "scan").glob("results.part*.jsonl")):
        res += jl(p)
    for p in sorted((DER / "scan").glob("hits.part*.jsonl")):
        hits += jl(p)
    Tz = fz["thresholds"]["word_letter_alpha_z"]
    Tg = fz["thresholds"]["refine"]["gain_threshold_a0.01"]
    mx = {}

    def upd(fam, t, z, r, extra=None):
        if z is None:
            return
        k = (fam, t, r["group"])
        if k not in mx or z > mx[k]["z"]:
            mx[k] = {"z": round(float(z), 3), "id": r["id"], "ident": r["ident"], **(extra or {})}
    for r in res:
        if r.get("status") == "error":
            continue
        for fam in ("quad", "quad_hs", "quad_eol", "alpha", "alpha_hs", "alpha_eol", "letters"):
            for t, v in (r.get(fam) or {}).items():
                if v:
                    upd(fam, t, v.get("z"), r, {"start": v.get("start")})
        for uk, ur in (r.get("units") or {}).items():
            for t, v in (ur.get("cont") or {}).items():
                upd(f"unit_{uk}_cont", t, v.get("z"), r, {"start": v.get("start")})
            for k, v in (ur.get("restart") or {}).items():
                upd(f"unit_{uk}_restart", k.split("_", 1)[1], v.get("best_z"), r)
        ex = r.get("extra") or {}
        for uk, ur in (ex.get("units") or {}).items():
            for t, v in (ur.get("cont") or {}).items():
                upd(f"unit_{uk}_cont", t, v.get("z"), r, {"start": v.get("start"), "decoded": v.get("decoded")})
            for k, v in (ur.get("restart") or {}).items():
                upd(f"unit_{uk}_restart", k.split("_", 1)[1], v.get("best_z"), r, {"decoded": v.get("decoded")})
        for k, v in (ex.get("word_restart") or {}).items():
            upd("word_restart", k.split("_", 1)[1], v["best_z"], r, {"decoded": v.get("decoded"), "section": v.get("section")})
        for k, v in (ex.get("refine") or {}).items():
            upd("refine_gain", k.split("_", 1)[1], v["gain"], r, {"decoded": v.get("decoded"), "start": v.get("start")})
    h235_rows = []
    for r in res:
        for row in r.get("h235") or []:
            for k, v in row.items():
                if isinstance(v, dict) and "p" in v:
                    h235_rows.append({"id": r["id"], "group": r["group"], "test": k, "n_items": row.get("n_items"),
                                      "first_line": row.get("first_line"), **v})
    p_star = 0.01 / max(1, len(h235_rows))
    above = [h for h in hits if h.get("above_threshold")
             or ("above_threshold" not in h and h.get("z", 0) >= Tz)]
    alpha_above = [h for h in above if h["stat"].startswith("alpha")]     # construction-source records (frozen rule)
    above = [h for h in above if not h["stat"].startswith("alpha")]
    return {"n_scanned": len(res), "errors": [r["id"] for r in res if r.get("status") == "error"],
            "too_short": [r["id"] for r in res if r.get("status") == "too_short"],
            "maxima": [{"family": k[0], "target": k[1], "group": k[2], **v} for k, v in sorted(mx.items())],
            "above_threshold": above, "alpha_above_threshold": alpha_above, "n_hits_logged": len(hits),
            "h235": {"n_tests": len(h235_rows), "p_star": p_star, "flagged": [x for x in h235_rows if x["p"] <= p_star],
                     "best": sorted(h235_rows, key=lambda x: x["p"])[:5]},
            "thresholds": {"word": Tz, "gain": Tg}}, res, hits


def decode_candidate(tid, fam, target, start):
    """The decode of a word-count candidate of the real pass (used by the report, after the scan)."""
    from beale.gutenberg_scan import TARGETS
    if start is None or not (FROZEN.exists() and FREEZE_MARK.exists()):
        return None
    it = next(i for i in items() if i["id"] == tid)
    W = word_streams(it)[{"quad": "hs1", "quad_hs": "hs2", "quad_eol": "eol"}[fam]]
    idx = start - 1 + TARGETS["quad"][target] - 1
    return "".join(chr(97 + int(x)) for x in W[idx[idx < len(W)]])


def cmd_a2(args):
    """Acceptance rule A2 (held-out halves) for every above-threshold candidate of the real pass."""
    from beale import period_units as PU
    from beale.gutenberg_scan import TARGETS
    from beale.letter_scan import letter_stream
    from beale.scan_triage import a2
    frozen_or_exit()
    summ, res, hits = real_summary()
    its = {it["id"]: it for it in items()}
    rng = np.random.default_rng(2)
    rows = []
    for h in summ["above_threshold"]:
        it = its[h["id"]]
        text = item_text(it)[0]
        stat = h["stat"]
        c = TARGETS["quad"].get(h["target"], TARGETS["alpha"].get(h["target"]))
        if stat.startswith("unit_"):
            S_ = PU.initials(build_units(it, text)[0][stat.split("_")[1]])
        elif stat == "letters_quad":
            S_ = letter_stream(running(text))
        else:
            S_ = word_streams(it)["eol" if h.get("hyphens") == "split_eol" else "hs2" if h.get("hyphens") == "split" else "hs1"]
        r = a2(np.ascontiguousarray(S_, np.int64), np.asarray(c, np.int64), rng)
        rows.append({**h, "a2": r, "a2_pass": all(x["z_heldout"] >= 3.0 for x in r)})
        log(f"a2 {h['id']} {stat} {h['target']} {r}")
    jdump(rows, DER / "a2.json", indent=1)


# =========================================================================== report
TNAME = {"B3": "B3", "B1": "B1 (whole)", "B1_part2": "B1 part 2", "B1_in_key": "B1 numbers <= 1312", "B1_part1": "B1 part 1"}
GNAME = {"staple": "Staples (schoolbooks, dictionaries, Thomson, Jefferson, Weems)", "devotional": "Devotional",
         "niles": "Niles' Weekly Register, vols. 12-22", "va_law": "Virginia statutes and journal",
         "travel": "Western travel", "shsp": "Southern Historical Society Papers, vols. 1-13", "all": "All 76"}


def _pct(x):
    return "-" if x is None else f"{100 * x:.2f}%"


def _pw(v):
    if not v:
        return "-"
    return f"{v['found']}/{v['trials']} = {v['power']:.2f} ({v['ci95'][0]:.2f}-{v['ci95'][1]:.2f})"


def prereg_md(fz):
    th = fz["thresholds"]
    wn = th["word_family_null"]
    L = [f"## Pre-registration (frozen {fz['frozen_at']}, before any real cipher was scored on these texts)", "",
         "Frozen file: `data/derived/period_targets_scan/frozen.json` (untracked folder; its content is also in "
         "`results/period_targets.json` under `frozen`). Targets: B3 (618 numbers, largest 975); B1 (520, largest 2,906); "
         "B1's numbers <= 1312, the length of Beale's Declaration numbering; B1 part 2 = `B1[206:]` (314 numbers). "
         "`B1[207:]` is the same sequence less its first number, so at every start its decode is B1 part 2's less one "
         "letter; it is not scanned separately. B1 part 1 = `B1[:206]` enters the alphabet-walk statistic only.", "",
         "**Thresholds** (family-wise alpha = 0.01):", "",
         f"- **Word counts** (sliding quadgram and alphabet walk; hyphenated word = 1 and = 2 words; line-end pieces "
         f"separate) and **letter counts**: z >= **{th['word_letter_alpha_z']}**. Rule, written before the null was read: "
         f"max(7.0, the null's z at 0.01 expected exceedances), 7.0 being M8.7's and the Gutenberg scan's threshold. "
         f"The null on this corpus, {wn['rounds']} rounds of shuffled B3, B1, B1 <= 1312 and B1 part 2 through every item "
         f"and stream ({wn['family_starts_per_round']:,} starts per round): family maximum {wn['max']} (per round: "
         f"{', '.join(str(x) for x in wn['family_max_per_round'])}); tail fit {wn['fitted_family_threshold']}. "
         + ("The null tail here is heavier than the Gutenberg scan's (this set holds dictionaries, tables and indexes), so "
            "7.0 would not hold family-wise alpha = 0.01 on these texts and the fitted value is the threshold."
            if th["word_letter_alpha_z"] > 7.0 else "The fitted value is below 7.0, so 7.0 stands."),
         "- **Alphabet walk.** " + th["alphabet_walk"],
         "- **Unit families**, calibrated on these texts with `period_corpora.null_family`'s method (M8.7's unit "
         "thresholds belong to other texts, so they are not reused):", "",
         "| Family | Hypotheses (B3 / B1 part 2) | Threshold B3 | Threshold B1 part 2 |", "|---|---|---|---|"]
    lab = {"unit_line_cont": "printed line, continuous", "unit_line_restart": "printed line, restart at the top or per section",
           "unit_para_cont": "paragraph block, continuous", "unit_para_restart": "paragraph block, restart",
           "unit_entry_cont": "entry / numbered section / stanza, continuous",
           "unit_entry_restart": "entry / numbered section / stanza, restart",
           "word_restart": "word count restarting at the top or per section (both hyphen conventions)"}
    for k, v in th["unit_families"].items():
        n = v["n"]
        L.append(f"| {lab.get(k, k)} | {n['B3']:,} / {n['B1_part2']:,} | {v['threshold']['B3']} | {v['threshold']['B1_part2']} |")
    rf = th["refine"]
    L += ["", f"- **Slip refinement** (`drift_refine`; items of >= {rf['min_words']:,} words; the top {rf['top_starts']} raw "
          f"starts per item, target and hyphen convention; K = {rf['K']['B3']}): gain >= {rf['gain_threshold_a0.01']['B3']} "
          f"(B3), {rf['gain_threshold_a0.01']['B1_part2']} (B1 part 2).",
          "- **H235 item numbers**: p <= 0.01 / number of item-run tests in this pass.",
          "- Sections are: weekly issues (*Niles'*), chapters and acts (statutes), psalms and hymns (devotional). Entries "
          "are: dictionary entries (the two Johnsons), numbered sections (statutes), numbered stanzas or verses "
          "(devotional).", "",
          "**Control power** (planted keys with Beale-style slips, 5 in 81 ten-word intervals, and homophones weighted "
          f"like the target's numbers; {fz['power']['trials_per_item_target']} per item, target and arm). Found: "
          + fz["power"]["found_rule"], "",
          "| Group | Items | Words | Cipher | Found / trials = power (95% interval) | Items with a natural control | "
          "Words closure-eligible | Band if nothing crosses |", "|---|---|---|---|---|---|---|---|"]
    for g, d in fz["power"]["per_group"].items():
        for t in POWER_TARGETS:
            v = d["targets"].get(t)
            if v:
                L.append(f"| {GNAME[g]} | {d['items']} | {d['words']:,} | {TNAME[t]} | {_pw(v)} | {v['items_natural']} of "
                         f"{v['items_with_control']} | {100 * v['share_words_closure_eligible']:.0f}% | {v['band_if_no_hit']} |")
    L += ["", "By arm, all items pooled (natural: key numbered on the clean copy; synthetic: the item re-noised at its "
          "rates; noslip: the same with an exactly counted key, so OCR noise only; exact: no slips, no noise):", "",
          "| Arm | B3 | B1 (whole) | B1 part 2 |", "|---|---|---|---|"]
    for arm in ("natural", "synthetic", "noslip", "exact"):
        a = fz["power"]["by_arm"].get("all", {}).get(arm, {})
        L.append(f"| {arm} | " + " | ".join(_pw(a.get(t)) for t in POWER_TARGETS) + " |")
    L += ["", "Unit streams (key numbered on the item's own unit stream, the stream re-noised at the item's line rates):",
          "", "| Group | Unit | B3 | B1 part 2 | Band if nothing crosses (B3 / B1 part 2) |", "|---|---|---|---|---|"]
    for g, d in fz["power"]["per_group"].items():
        for uk in UNIT_KINDS:
            a, b = d["targets"].get(f"unit_{uk}:B3"), d["targets"].get(f"unit_{uk}:B1_part2")
            if a or b:
                L.append(f"| {GNAME[g]} | {uk} | {_pw(a)} | {_pw(b)} | {(a or {}).get('band_if_no_hit', '-')} / "
                         f"{(b or {}).get('band_if_no_hit', '-')} |")
    L += ["", "**Band rule.** " + fz["band_rule"], ""]
    return L


def write_report():
    s0 = json.loads((DER / "step0.json").read_text())
    S0 = {r["id"]: r for r in s0["items"]}
    oc = {r["id"]: r for r in jl(DER / "ocr.jsonl")}
    fz = json.loads(FROZEN.read_text()) if FROZEN.exists() else None
    scanned = fz is not None and (DER / "scan").exists() and any((DER / "scan").glob("results.part*.jsonl"))
    summ = res = hits = None
    if scanned:
        summ, res, hits = real_summary()
        scanned = summ["n_scanned"] >= len(S0)
    RT = fz["ocr"]["per_item"] if fz else rates()[0]
    n_items, n_words = len(S0), sum(r["n_words"] for r in S0.values())
    commit = FREEZE_MARK.read_text().strip() if FREEZE_MARK.exists() else None
    a2 = json.loads((DER / "a2.json").read_text()) if (DER / "a2.json").exists() else []
    L = []
    if scanned:
        n_above = len(summ["above_threshold"]) + len(summ["h235"]["flagged"])
        L.append(f"Status: done ({time.strftime('%Y-%m-%d %H:%M')}). {n_items} items, {n_words:,} words scanned; "
                 + ("no candidate at or above any frozen threshold." if not n_above else
                    f"{n_above} candidate(s) at or above a frozen threshold, recorded below with decodes and the "
                    f"held-out-halves check; none is called a find here.")
                 + f" Thresholds frozen in commit {commit.split()[0][:7]} ({commit.split()[1]}).")
    elif fz:
        L.append(f"Status: pre-registered ({time.strftime('%Y-%m-%d %H:%M')}); thresholds and control power frozen "
                 f"{fz['frozen_at']}; the real pass has not been run.")
    else:
        L.append(f"Status: in preparation ({time.strftime('%Y-%m-%d %H:%M')}); nothing frozen, no real cipher scored.")
    L += ["", "# M8.36 (H252): key scan of the targeted period works from the Internet Archive", ""]
    if scanned:
        ga = fz["power"]["per_group"]["all"]["targets"]
        ar = fz["power"]["by_arm"]["all"]
        pa = fz["ocr"]["pooled_by_group"]["all"]
        wq = [m for m in summ["maxima"] if m["family"] in ("quad", "quad_hs", "quad_eol")]
        bz = max(wq, key=lambda m: m["z"])
        L += ["## Bottom line", "",
              f"- **No find.** Nothing in the {n_items} texts ({n_words:,} words) reaches a frozen threshold in any family. "
              f"The highest word-count value is z {bz['z']} ({TNAME[bz['target']]}, {bz['id']}) against "
              f"{summ['thresholds']['word']}; its decode is not English.",
              f"- **Every group and cipher is 'too weak to decide'.** With Beale-like slips the planted key is found "
              f"{ga['B3']['found']} times in {ga['B3']['trials']} for B3 ({ga['B3']['power']:.2f}), "
              f"{ga['B1']['found']} in {ga['B1']['trials']} for B1 and {ga['B1_part2']['found']} in "
              f"{ga['B1_part2']['trials']} for B1 part 2. This scan closes nothing.",
              f"- **The OCR is the limit.** Measured against clean copies, these text layers change the running word count "
              f"{100 * pa['r']:.1f} times per 100 words, and {100 * pa['g']:.1f}% of first letters differ at the aligned "
              f"position (pooled over {pa['words']:,} aligned words; edition differences are in both figures). An exactly counted key is found {ar['exact']['B3']['found']} times in "
              f"{ar['exact']['B3']['trials']} with no OCR noise and {ar['noslip']['B3']['found']} in "
              f"{ar['noslip']['B3']['trials']} ({ar['noslip']['B3']['power']:.2f}) under these items' OCR noise (B3).",
              "- **Coverage gained:** eight of the coverage estimate's nine missing staples are now scanned in a printing "
              "of 1801-1822, at that power. Hening volumes 3 and 4 are still not held: the four unlabeled scans are "
              "volumes 6, 10, 11 and 13.",
              "- **Next step that would change this:** M8.8's OCR-tolerant matcher on the same texts (last section).", ""]
    L += ["## Question", "",
          "Is B3, B1 or B1 part 2 a book cipher keyed on one of the 76 period printings fetched as source S67: the "
          "household and school staples the coverage estimate found missing, devotional books, *Niles' Weekly Register* "
          "for 1817-22, Hening's and Shepherd's Virginia statutes, western travel, and the *Southern Historical Society "
          "Papers* of 1876-85? The texts are uncorrected OCR, so the second question is how much such a scan can see.", "",
          "## Design", "",
          "- **Texts.** The `_djvu.txt` layer of each item. Removed before scanning: Google's preface page and the "
          "'Digitized by Google' line on each page (the scanner's, not the printer's). Kept as the OCR gives them: "
          "running heads, signature marks, marginal notes (in Hening the side notes are run into the text lines).",
          "- **Scans** (`period_corpora.scan_doc`, kind `ia_txt`, as M8.7): `gutenberg_scan.score_body` (quadgram and "
          "alphabet walk; hyphenated word = 1 and = 2 words), a third convention with line-end pieces separate, "
          "`letter_scan.score_letters`, printed-line units (continuous; restart at the top), H235 item numbers.",
          "- **Reading rules added here** (`period_units` rules on units built from the OCR lines): paragraph blocks; "
          "dictionary entries (the two Johnsons); numbered sections (statutes); numbered stanzas and verses "
          "(devotional); lines, blocks and entries restarting per section; word counts restarting at the top of the text "
          "and at each section (weekly issue of *Niles'*, statute chapter or act, psalm or hymn), from the heading and "
          "from the first line after it.",
          "- **Slip refinement** (`drift_refine`) of each item's top 3 raw starts, B3 and B1 part 2, both hyphen "
          "conventions, items of 20,000 words or more.",
          "- **OCR error** by aligning each item to the clean copies the project holds (`edition_drift`'s aligner), "
          "stretch by stretch. An event is a change of the running word offset; edition differences count.",
          "- **Controls**: natural (key numbered on the clean copy, found in the OCR text), synthetic (item re-noised at "
          "its rates), and unit streams.", ""]
    # ---- step 0
    L += ["## Step 0: the texts", "",
          f"{n_items} items, **{n_words:,} words** with a hyphenated word counted as one "
          f"({sum(r['n_words_hs'] for r in S0.values()):,} counted as two; "
          f"{sum(r['n_words_eol'] for r in S0.values()):,} with line-end pieces separate), "
          f"{sum(r['n_letters'] for r in S0.values()):,} letters. Every item is long enough to key B3 (975 words) and "
          f"B1 (2,906 words)" + ("." if all(all(r["long_enough"].values()) for r in S0.values()) else
                                 ", except: " + ", ".join(i for i, r in S0.items() if not all(r["long_enough"].values())) + "."), "",
          "| Group | Items | Words | Sections found | Entries found |", "|---|---|---|---|---|"]
    for g in GROUPS:
        rs = [r for r in S0.values() if r["group"] == g]
        L.append(f"| {GNAME[g]} | {len(rs)} | {sum(r['n_words'] for r in rs):,} | "
                 f"{sum(r['n_sections'] for r in rs):,} {rs[0]['section_kind'] or '-'} | "
                 f"{sum(r['units'].get('entry', 0) for r in rs):,} |")
    hen = [r for r in S0.values() if r["id"] in HENING_UNLABELED]
    L += ["", "**The four unlabeled Hening scans.** Read from each scan's title page, the council's certificate and the "
          "signature marks:", "", "| Item | Identifier | Title-page line (OCR) | Front matter | Signature marks (volume: count) | Volume |",
          "|---|---|---|---|---|---|"]
    for r in hen:
        h = r["hening"]
        L.append(f"| {r['id']} | `{r['ident']}` | VOLUME {h['title_page_volume_line']} | {h['ordinal_in_front_matter']} | "
                 f"{h['signature_marks']} | **{h['volume_read']}** |")
    L += ["", "By eye: T045 is volume X (Richmond: George Cochran, 1822), T046 volume XIII (Philadelphia: Thomas "
          "DeSilver, 1823; the OCR reads 'XUI'), T047 volume VI (Richmond: Franklin Press, 1819), T048 volume XI "
          "(Richmond: George Cochran, 1823; the OCR reads 'XL'). None is volume 3 or 4, so **volumes 3 and 4 of Hening "
          "are not in this set**; volumes 6, 10, 11 and 13 are held twice (second copies, used below to measure OCR "
          "error and available for rule A5). The labeled volumes agree with their labels (title line, certificate "
          "ordinal and signature marks; `step0.json`). One date differs from the manifest: T044 "
          "(`statutesatlargeb02virg`, volume 2) is the second edition, New York: R. & W. & G. Bartow, 1823, by its "
          "title page, not the Richmond printing of 1810.", ""]
    # ---- OCR error
    L += ["## OCR error (measured before any scoring)", "",
          "Rates per word of the item: **events** (changes of the running offset against the clean copy: a split or "
          "merged word, a dropped or added word, a running head, an edition difference) and **wrong initials** (words "
          "whose first letter differs at the aligned position). A clean copy that is another edition overstates the OCR "
          "error; a second scan of the same volume gives the sum of two scans' errors and is halved.", "",
          "| Group | Items measured | Words aligned | Events per word | Wrong initials | Line events per line (lines aligned) |",
          "|---|---|---|---|---|---|"]
    pooled = (fz["ocr"]["pooled_by_group"], fz["ocr"]["pooled_lines_by_group"]) if fz else rates()[1:]
    for g in GROUPS + ("all",):
        p, lp = pooled[0].get(g), pooled[1].get(g)
        nm = sum(1 for i, r in RT.items() if r["measured"] and (g == "all" or S0[i]["group"] == g))
        L.append(f"| {GNAME[g]} | {nm} of {sum(1 for r in S0.values() if g == 'all' or r['group'] == g)} | "
                 f"{p['words']:,} | {_pct(p['r'])} | {_pct(p['g'])} | " if p else f"| {GNAME[g]} | 0 | - | unmeasured | unmeasured | ")
        L[-1] += (f"{_pct(lp['u'])} ({lp['lines']:,}) |" if lp else "unmeasured |")
    L += ["", "Clean copies found in the project: Evans-TCP earlier editions (English Reader 1799 and 1800, Columbian "
          "Orator 1797, American Preceptor, Seasons 1788, Notes on Virginia 1794, Weems 1800, Watts's Psalms 1785, "
          "Methodist Discipline 1787, New-England Primer 1727), ECCO-TCP (Seasons 1735), Gutenberg (Jefferson's "
          "*Writings* vol. 8, which holds the *Notes*; Watts's *Psalms* and *Hymns*; the Church of England prayer book; "
          "Coues's Pike; Brackenridge's *Journal*), and for reprints the King James Bible, the Declaration, the "
          "Constitution and the presidential messages of M8.8. **Not found:** Gutenberg has no Thomson *Seasons* and no "
          "Weems *Washington* (the brief expected them), and nothing for Murray's *Grammar*, the two Johnson "
          "dictionaries, the two *Whole Duty* books, Daboll, the statutes, the House journal or the *Southern "
          "Historical Society Papers*. Those items take a pooled rate and are marked unmeasured.", ""]
    # ---- pre-registration
    if fz:
        L += prereg_md(fz)
    # ---- result
    if scanned:
        Tz, Tg = summ["thresholds"]["word"], summ["thresholds"]["gain"]
        L += ["## Result", "",
              f"All {summ['n_scanned']} items scanned ({len(summ['errors'])} errors, {len(summ['too_short'])} too short). "
              f"Candidates logged for the record (near a threshold): {summ['n_hits_logged']}. "
              f"**At or above a frozen threshold: {len(summ['above_threshold'])}**; H235 flags: "
              f"{len(summ['h235']['flagged'])} of {summ['h235']['n_tests']} tests (p* = {summ['h235']['p_star']:.2e}). "
              f"Alphabet-walk values at or above the threshold (possible construction sources, not decipherment "
              f"candidates; see the frozen rule): {len(summ['alpha_above_threshold'])}.", "",
              "**H235 made no test here:** its detector needs a run of 300 or more consecutively numbered items, and "
              "found none in any of the 76 texts (Watts numbers psalms to 150 and hymns to 150, 170 and 45 within "
              "three books; the statutes number chapters per session). Hymn and psalm numbers are therefore not "
              "tested as item numbers. A count of whole psalms and hymns cannot key either cipher in these books in "
              "any case: the two Watts volumes hold 757 and 540 headed pieces, and B3's largest number is 975. The "
              "stanza and verse streams (the 'entry' unit of the devotional group) and the printed lines were scanned.", "",
              "Highest value per family and cipher (over all groups), with the frozen threshold:", "",
              "| Family | Cipher | Best | Threshold | Item | Group |", "|---|---|---|---|---|---|"]
        uth = fz["thresholds"]["unit_families"]
        best = {}
        for m in summ["maxima"]:
            k = (m["family"], m["target"])
            if k not in best or m["z"] > best[k]["z"]:
                best[k] = m
        for (fam, t), m in sorted(best.items()):
            thr = Tg.get(t) if fam == "refine_gain" else (uth.get(fam, {}).get("threshold", {}).get(t) if fam in uth else Tz)
            L.append(f"| {fam} | {TNAME.get(t, t)} | {m['z']} | {thr} | {m['id']} `{m['ident']}` | {m['group']} |")
        L += ["", "### Candidates at or above a threshold", ""]
        if not summ["above_threshold"] and not summ["h235"]["flagged"]:
            L += ["None.", ""]
        else:
            a2by = {(x["id"], x["stat"], x["target"], x.get("hyphens")): x for x in a2}
            for h in summ["above_threshold"]:
                x = a2by.get((h["id"], h["stat"], h["target"], h.get("hyphens")))
                L.append(f"- {h['id']} `{h.get('ident')}` ({h.get('group')}), {h['stat']}, {TNAME.get(h['target'], h['target'])}: "
                         f"{'gain ' + str(h.get('gain')) if h['stat'] == 'refine' else 'z ' + str(h.get('z'))} against "
                         f"{h.get('threshold', Tz)}; tags: decode_ioc {h.get('decode_ioc')}, index_like {h.get('index_like')}, "
                         f"cap_density {h.get('cap_density')}{', likely artifact' if h.get('likely_artifact') else ''}; "
                         f"decode `{(h.get('decoded') or '')[:80]}`; held-out halves (A2): "
                         + (f"{[y['z_heldout'] for y in x['a2']]} -> {'pass' if x['a2_pass'] else 'fail'}" if x else "not run"))
            for x in summ["h235"]["flagged"]:
                L.append(f"- H235 {x['id']} {x['test']}: z {x['z']}, p {x['p']:.2e}, empty share {x.get('empty_share')}, "
                         f"decode `{x.get('decode')}`")
            L.append("")
        if summ["alpha_above_threshold"]:
            L += ["### Alphabet-walk values at or above the threshold (construction-source records)", ""]
            for h in summ["alpha_above_threshold"]:
                L.append(f"- {h['id']} `{h.get('ident')}` ({h.get('group')}), {h['stat']}"
                         f"{' (' + h['hyphens'] + ')' if h.get('hyphens') else ''}, {TNAME.get(h['target'], h['target'])}: z {h.get('z')}; "
                         f"steps of 0 / +1: {h.get('frac_step0', 0):.2f} / {h.get('frac_step1', 0):.2f}; index_like "
                         f"{h.get('index_like')}, cap_density {h.get('cap_density')}"
                         f"{', tagged likely artifact' if h.get('likely_artifact') else ''}; key words: "
                         f"`{(h.get('key_words') or '')[:90]}`")
            L.append("")
        L += ["### Best candidate below the thresholds, per cipher (word counts)", ""]
        for t in ("B3", "B1", "B1_part2"):
            c = [m for (fam, tt), m in best.items() if tt == t and fam in ("quad", "quad_hs", "quad_eol")]
            if c:
                m = max(c, key=lambda m: m["z"])
                r = next(r for r in res if r["id"] == m["id"])
                fam = next(f for (f, tt), mm in best.items() if mm is m and tt == t)
                dec = decode_candidate(m["id"], fam, t, m.get("start"))
                L.append(f"- {TNAME[t]}: z {m['z']} ({fam}) at word {m.get('start')} of {m['id']} `{m['ident']}` "
                         f"({S0[m['id']]['title'][:60]}; {r.get('n_words'):,} words)"
                         + (f"; decode `{dec[:80]}`" if dec else "") + ".")
        L += ["", "## Bands", "", "With nothing at or above a threshold, the band per group and cipher is the frozen "
              "one:" if not summ["above_threshold"] else "The frozen bands per group and cipher (they apply where no "
              "candidate survives the acceptance rule):", "",
              "| Group | B3 | B1 (whole) | B1 part 2 | Printed-line count, B3 / B1 part 2 |", "|---|---|---|---|---|"]
        for g, d in fz["power"]["per_group"].items():
            tg = d["targets"]
            L.append(f"| {GNAME[g]} | " + " | ".join(f"{tg[t]['band_if_no_hit']} ({tg[t]['power']:.2f})" if t in tg else "-"
                                                    for t in POWER_TARGETS)
                     + f" | {tg.get('unit_line:B3', {}).get('band_if_no_hit', '-')} ({tg.get('unit_line:B3', {}).get('power', '-')}) / "
                     f"{tg.get('unit_line:B1_part2', {}).get('band_if_no_hit', '-')} ({tg.get('unit_line:B1_part2', {}).get('power', '-')}) |")
        L += [""]
    # ---- per item table
    L += ["## Per item", "",
          "Error: events per word / wrong initials (m = measured on this item, p = pooled, unmeasured). Power: found / "
          "trials for B3, B1, B1 part 2 (n = natural control, s = synthetic)."
          + (" Best z: the highest word-count quadgram z over ciphers and conventions." if scanned else ""), "",
          "| Item | Identifier | Group | Year | Words | Error | Power B3 | Power B1 | Power B1 part 2 |"
          + (" Best z | Band (B3 / B1 / B1 part 2) |" if scanned else ""),
          "|---|---|---|---|---|---|---|---|---|" + ("---|---|" if scanned else "")]
    pi = fz["power"]["per_item"] if fz else {}
    rmap = {r["id"]: r for r in (res or [])}
    for i, r in S0.items():
        rt = RT[i]
        cells = []
        for t in POWER_TARGETS:
            c = (pi.get(i) or {}).get(t)
            cells.append(f"{c['found']}/{c['n']} {'n' if c['arm'] == 'natural' else 's'}" if c and c["n"] else "-")
        row = (f"| {i} | `{r['ident']}` | {r['group']} | {r['year']} | {r['n_words']:,} | {_pct(rt['r'])} / {_pct(rt['g'])} "
               f"{'m' if rt['measured'] else 'p'} | " + " | ".join(cells) + " |")
        if scanned:
            rr = rmap.get(i, {})
            zs = [v["z"] for fam in ("quad", "quad_hs", "quad_eol") for v in (rr.get(fam) or {}).values() if v]
            bands = []
            for t in POWER_TARGETS:
                c = (pi.get(i) or {}).get(t)
                bands.append(band(c["found"] / c["n"], c["eligible"]) if c and c["n"] else "not tested")
            row += f" {max(zs):.2f} | {' / '.join(bands)} |" if zs else " - | - |"
        L.append(row)
    L += ["", "Per-item power rests on 6 trials, so a per-item band is indicative only; the group bands pool the trials.", ""]
    # ---- staples
    if fz:
        L += ["## The coverage estimate's missing staples", "",
              "`results/coverage_estimate.md` lists household and school staples the key search did not hold in a period "
              "printing. Now scanned in a printing of 1801-1822 (power: found / trials, natural control where the item "
              "has one):", "", "| Staple | Items (year) | Power B3 | Power B1 part 2 | Band B3 / B1 part 2 |", "|---|---|---|---|---|"]
        fam = defaultdict(list)
        for i, r in S0.items():
            if r["group"] in ("staple", "devotional"):
                fam[re.sub(r", vol\..*$|;.*$| \(.*$", "", r["title"])[:48]].append(i)
        for name, ids in fam.items():
            cs = {t: [pi[i][t] for i in ids if pi.get(i, {}).get(t, {}).get("n")] for t in ("B3", "B1_part2")}
            cell, bnd = [], []
            for t in ("B3", "B1_part2"):
                n, k = sum(c["n"] for c in cs[t]), sum(c["found"] for c in cs[t])
                cell.append(f"{k}/{n}" if n else "-")
                bnd.append(band(k / n, all(c["eligible"] for c in cs[t])) if n else "not tested")
            L.append(f"| {name} | {', '.join(i + ' (' + S0[i]['year'] + ')' for i in ids)} | "
                     f"{cell[0]} | {cell[1]} | {bnd[0]} / {bnd[1]} |")
        L += ["", "The coverage estimate names nine missing staples. Eight are scanned here in a printing of 1801-1822: "
              "Murray's *English Reader* and *Grammar*, *The Columbian Orator*, Johnson's *Dictionary* (two abridgments: "
              "the pocket 'in miniature' and the one-volume octavo), *The Whole Duty of Man* (the 1821 printing; the "
              "1809 *New Whole Duty* is a different work), Thomson's *Seasons*, Jefferson's *Notes* and Weems's "
              "*Washington*. The ninth, Webster's speller, was scanned under H097 (two printings), as was Morse's "
              "geography. **Covered means scanned at the stated power, not closed**: see the bands. Still not held: "
              "Hening volumes 3 and 4, and a New-England Primer printed 1801-1822 with a text layer (the two scanned "
              "are of 1777 and 1830).", ""]
    L += ["## Deviations", ""]
    dev = DER / "deviations.md"
    L += [dev.read_text().strip() if dev.exists() else "None.", ""]
    L += ["## What would change the verdict", "",
          "- **An OCR-tolerant pass.** The limit here is the OCR, not the key search: an exactly counted key with no OCR "
          "noise is found every time (the `exact` arm), an exactly counted key under these items' OCR noise about one "
          "time in five for B3 and almost never for B1 (the `noslip` arm). M8.8's matcher (`beale/newspapers.py`, "
          "`newspapers_scan.py`: candidates refined against word splits, merges, drops and inserts, statistic `rz`) was "
          "built for this and reports B3 power 0.85 at 2% OCR events per word with Beale's slips "
          "(`results/newspapers.md`), where the exact scan finds none. These items measure 1.5-4.2% per group, so that "
          "pass could lift B3 here to 'evidence against' (its closure rule needs a measured rate of 1.25% or less, which "
          "no group here meets). It needs its own null on these texts and its own freeze; it was not part of this brief.",
          "- A corrected transcription (or a page-level OCR with layout) of any of these printings; in the statutes the "
          "marginal notes are run into the text lines.",
          "- Hening volumes 3 and 4, the other House journals, and a period New-England Primer.",
          "- Any candidate above a frozen threshold that passes the acceptance rule A2-A7 on a second copy.", "",
          "## Files", "",
          "- Code: `beale/m836_period_targets.py` (`step0`, `refs`, `ocr`, `null`, `resize`, `power`, `freeze`, `mark`, "
          "`scan`, `a2`, `report`; run with `.venv/bin/python -I`); runner `beale/m836_run.sh power|scan`.",
          "- `results/period_targets.json`: step 0, OCR rates, the frozen thresholds and power, the real maxima, "
          "candidates.",
          "- `data/derived/period_targets_scan/` (untracked): `step0.json`, `ocr.jsonl`, `align/`, `refs/`, "
          "`wordnull.json`, `pc/period_targets/thresholds.json`, `power.part*.jsonl`, `frozen.json`, `scan/`, `run.log`.", ""]
    RES_MD.write_text("\n".join(L), encoding="utf-8")
    js = {"status": L[0], "step0": s0, "ocr": list(oc.values()) if not fz else None, "frozen": fz,
          "freeze_commit": commit, "real": summ, "a2": a2}
    for r in js["ocr"] or []:
        r.pop("_u", None)
    jdump(js, RES_JSON, indent=1)


def cmd_report(args):
    write_report()
    print(RES_MD.read_text()[:3000])


def cmd_mark(args):
    """After the freeze commit: record its hash; `scan` refuses to run without it."""
    h = subprocess.run(["git", "log", "-1", "--format=%H %cI", "--grep", "M8.36: threshold and control power frozen"],
                       cwd=ROOT, capture_output=True, text=True).stdout.strip()
    if not h:
        raise SystemExit("no freeze commit found")
    FREEZE_MARK.write_text(h + "\n")
    print(h)


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in ("step0", "refs", "ocr", "null", "resize", "power", "freeze", "scan", "a2", "report", "mark"):
        p = sp.add_parser(name)
        if name == "null":
            p.add_argument("--rounds", type=int, default=8)
        if name in ("power", "scan"):
            p.add_argument("--part", default="0/1")
        if name == "scan":
            p.add_argument("--dry", action="store_true")
            p.add_argument("--only", default="")
        if name == "freeze":
            p.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)
    DER.mkdir(parents=True, exist_ok=True)
    return globals()["cmd_" + args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
