"""M8.43, ledger H261: *The Statutes of the Realm*, vol. I (London 1810; Dawsons facsimile 1963) as a key.  us-english: ok

Input (catalog S74, md5 verified in data/raw/hammer_magna_carta.fetched.tsv; untrusted, so every process that reads
it runs with `python -I`):
  data/raw/hammer_magna_carta/row7/Statutes-of-the-Realm-v1-1101-1377_djvu.txt   (Internet Archive OCR, Google scan)
Partial second copy (read only, built by M8.35 from the Wikisource dump, S-catalog wikisource_en): the Wikisource
page texts of the same volume, pdf pages 1-108 (the introduction and the first charters, mostly proofread), and the
Wikisource text of the 1297 Magna Carta in English ('Confirmation of the Charters Act 1297', another edition's
wording of the same translation). Clean Latin: McKechnie's 1217 charter (App. VII, taken from this volume) and his
1215 charter (M8.38's held copies).

M8.40's design and code (beale/m840_stubbs.py) are reused by import; its accepted deviations (OCR-tolerant matcher as
a fourth decipherment family and on letters too, pooled word-stream matcher null, planting at the copy's own OCR
rate) are adopted from the start.

Steps (all writes under data/derived/statutes_realm_v1/ and results/statutes_realm_v1.{md,json}):
  texts     clean the OCR (watermarks, page furniture, marginal-note blocks), label every line's language, measure
            the interleaving of the original-language and English columns, rebuild one stream per language
  sections  find the charters of 1215, 1216, 1217, 1225 (Latin) and the 1297 English and Latin text of the 1225
            charter; check Hammer's word and letter counts; fix his protocol's keytexts from this volume
  ocr       OCR error per language: against the Wikisource copy (same edition), McKechnie (Latin 1217, 1215) and the
            Wikisource 1297 English
  null / mnull / controls   (beale/m843_run.sh: two worker processes, resumable, run.log)
  freeze    frozen.json + the report's pre-registration (then commit, before any real score)
  score     the real pass: B1, B1 part 2 (B1[206:], and B1[207:]), B3
  report    results/statutes_realm_v1.{md,json}

    .venv/bin/python -I beale/m843_statutes.py texts|sections|ocr|null G|mnull|controls G|freeze|score|report
`touch data/derived/statutes_realm_v1/STOP` stops the calibration workers after the current unit.
"""
import ast
import gzip
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import m840_stubbs as S40  # noqa: E402
from beale.m840_stubbs import (band, fam_threshold, jl, matcher_at, matcher_scan, null_seqs, plant,  # noqa: E402
                               seed_of, stream_noise, walk, z_near, p4, all_targets, decode_letters, draw_plain)

OUT = ROOT / "data/derived/statutes_realm_v1"
TEXTS = OUT / "texts"
LOG = OUT / "run.log"
STOP = OUT / "STOP"
RES_MD = ROOT / "results/statutes_realm_v1.md"
RES_JSON = ROOT / "results/statutes_realm_v1.json"
FROZEN = OUT / "frozen.json"
RAW = ROOT / "data/raw/hammer_magna_carta/row7/Statutes-of-the-Realm-v1-1101-1377_djvu.txt"
WS_TEXTS = ROOT / "data/derived/wikisource_scan/texts"     # M8.35's derived files: read only
WS_CACHE = TEXTS / "wikisource_extract.jsonl"              # the two Wikisource records used here (copied out)
ALPHA = 0.01
LANGS = ("en", "or")        # the English stream and the original-language (Latin and Norman French) stream


def now():
    from datetime import datetime
    return datetime.now().isoformat(timespec="seconds")


def log(msg):
    OUT.mkdir(parents=True, exist_ok=True)
    line = f"{now()} {msg}"
    with open(LOG, "a") as f:
        f.write(line + "\n")
    print(line, flush=True)


def jdump(obj, p):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    tmp.replace(p)


def jload(p, default=None):
    try:
        return json.loads(Path(p).read_text())
    except (OSError, ValueError):
        return default


# =============================================================================== texts
_WATER = re.compile(r"(?i)digiti[sz]|\bg[o0]\W{0,3}\w?\W{0,3}gle\b|original\s+fr[oa]m\W*$|penn\s*stat")
_SIGN = re.compile(r"(?i)^\W*v[o0][lru1]\W*[il1|]?\W*\w?\W*$")
MARGIN_MAX = 30          # a block whose lines are all shorter than this is a marginal note or a stray fragment
LAB_MIN = 12             # lines with fewer letters take the language of their block


def read_raw():
    return RAW.read_text(encoding="utf-8", errors="replace")


def blocks_of(lines):
    """Runs of non-blank lines -> [(first, end)]."""
    out, s = [], None
    for i, ln in enumerate(lines + [""]):
        if ln.strip():
            if s is None:
                s = i
        elif s is not None:
            out.append((s, i))
            s = None
    return out


def line_furniture(s):
    """-> reason a line is page furniture, or None. Google watermarks ('Digitized by Google', 'Original from PENN
    STATE'), signature marks ('VOL. I.'), and lines with fewer than three letters (page numbers, rules, stray
    marks)."""
    t = s.strip()
    if len(re.sub(r"[^A-Za-z]", "", t)) < 3:
        return "no_letters"
    if len(t) <= 45 and _WATER.search(t):
        return "watermark"
    if _SIGN.match(t):
        return "signature"
    return None


def label_lines(lines):
    """Quadgram language label (en, la, fr) of every line with >= LAB_MIN letters; None otherwise."""
    from beale.letter_scan import letter_stream
    from beale.other_languages import lang
    M = {c: lang(c) for c in ("en", "la", "fr")}
    out = []
    for ln in lines:
        L = letter_stream(ln)
        if len(L) < LAB_MIN:
            out.append(None)
            continue
        sc = {c: M[c].score(L) for c in M}
        out.append(max(sc, key=sc.get))
    return out


def grp(x):
    return None if x is None else ("en" if x == "en" else "or")


def clean_lines():
    """-> per raw line: None (dropped, with reason in `why`) or its stream ('en' / 'or'), plus statistics.
    Rule: drop furniture lines; drop blocks whose lines are all shorter than MARGIN_MAX characters (side notes,
    stray fragments, short headings); every remaining line takes its block's majority language group (English vs
    Latin/French), except in mixed blocks (two groups each with >= 3 labeled lines and >= 25% of them), where each
    line keeps its own label and short lines take the previous line's."""
    raw = read_raw()
    lines = raw.split("\n")
    labs = label_lines(lines)
    why = [None] * len(lines)
    for i, ln in enumerate(lines):
        if ln.strip():
            why[i] = line_furniture(ln)
    stream = [None] * len(lines)
    st = Counter()
    mixed_blocks = mixed_lines = 0
    for a, b in blocks_of(lines):
        keep = [i for i in range(a, b) if why[i] is None]
        if not keep:
            continue
        if max(len(lines[i].strip()) for i in keep) < MARGIN_MAX:
            for i in keep:
                why[i] = "margin_block"
            continue
        c = Counter(grp(labs[i]) for i in keep if labs[i])
        n = sum(c.values())
        if n and len(c) > 1 and min(c.values()) >= 3 and min(c.values()) / n >= 0.25:
            mixed_blocks += 1
            mixed_lines += len(keep)
            prev = c.most_common(1)[0][0]
            for i in keep:
                g = grp(labs[i]) or prev
                stream[i] = prev = g
        else:
            g = c.most_common(1)[0][0] if n else None
            for i in keep:
                if g is None:
                    why[i] = "unlabeled_block"
                else:
                    stream[i] = g
    for w in why:
        if w:
            st[w] += 1
    return lines, labs, stream, why, {"dropped": dict(st), "mixed_blocks": mixed_blocks, "mixed_block_lines": mixed_lines}


def interleave_stats(lines, labs, stream):
    """How the OCR orders the two columns. Over the labeled lines in OCR order (each line's own label, en vs
    Latin/French): switches per 100 lines and run lengths; per block: share of labeled lines in blocks whose own
    labels are mixed; and the language runs of the rebuilt assignment (stream), which measure how often a reader
    of one language column meets the other in the OCR order."""
    seq = [grp(x) for x, s in zip(labs, stream) if x and s]
    sw = sum(a != b for a, b in zip(seq, seq[1:]))
    runs, cur, n = [], seq[0], 1
    for x in seq[1:]:
        if x == cur:
            n += 1
        else:
            runs.append(n)
            cur, n = x, 1
    runs.append(n)
    rl = np.array(runs)
    sseq = [s for s in stream if s]
    sruns, cur, n = [], sseq[0], 1
    for x in sseq[1:]:
        if x == cur:
            n += 1
        else:
            sruns.append((cur, n))
            cur, n = x, 1
    sruns.append((cur, n))
    srl = {g: np.array([k for c, k in sruns if c == g]) for g in LANGS}
    return {"labeled_lines": len(seq), "own_label_switches": sw, "switches_per_100_lines": 100 * sw / len(seq),
            "share_lines_in_runs_of_1": float(rl[rl == 1].sum() / len(seq)),
            "share_lines_in_runs_ge_5": float(rl[rl >= 5].sum() / len(seq)),
            "rebuilt_runs": {g: {"n_runs": int(len(v)), "median_lines": float(np.median(v)),
                                 "mean_lines": float(v.mean())} for g, v in srl.items()},
            "rebuilt_switches": len(sruns) - 1}


def amp(text, g):
    """'&' as a word: '&c' -> 'etc'; '&' -> 'et' in the original-language stream, 'and' in the English one."""
    text = re.sub(r"&\s*c\b\.?", " etc ", text)
    return text.replace("&", " et " if g == "or" else " and ")


def join_stream(parts):
    """Lines of one stream, in OCR order -> (one text, char offset of each line's start): a hyphen at a line end
    followed by a lower-case letter is joined ('hdi- / bus'), every other line break is a space (as M8.40's
    build_text)."""
    out, offs, n = [], [], 0
    for p in parts:
        p = p.strip()
        if out and re.search(r"[A-Za-z]-$", out[-1]) and re.match(r"[a-z]", p):
            out[-1] = out[-1][:-1]
            n -= 1
            offs.append(n)
            out.append(p)
            n += len(p)
        else:
            if out:
                out.append(" ")
                n += 1
            offs.append(n)
            out.append(p)
            n += len(p)
    return "".join(out), offs


def cmd_texts():
    from beale.letter_scan import letter_stream
    from beale.m6_keysearch import tokenize
    lines, labs, stream, why, st = clean_lines()
    info = {"bytes": RAW.stat().st_size, "raw_lines": len(lines), **st,
            "own_labels": dict(Counter(x for x in labs if x)),
            "interleave": interleave_stats(lines, labs, stream)}
    # merged-column lines: long lines (> 72 characters) after the introduction whose two halves are labeled
    # with different groups by a margin (a crude count of lines where the OCR ran the two columns together)
    from beale.other_languages import lang
    M = {c: lang(c) for c in ("en", "la", "fr")}

    def lab2(s):
        L = letter_stream(s)
        if len(L) < 15:
            return None, 0
        sc = {c: M[c].score(L) for c in M}
        o = sorted(sc, key=sc.get, reverse=True)
        return grp(o[0]), sc[o[0]] - sc[o[1]]
    body0 = raw_line_of(r"Ista sunt Capitula") or 0
    nl = nm = 0
    for i in range(body0, len(lines)):
        t = lines[i].strip()
        if stream[i] and len(t) > 72:
            nl += 1
            a, ma = lab2(t[:len(t) // 2])
            b, mb = lab2(t[len(t) // 2:])
            if a and b and a != b and min(ma, mb) > 0.3:
                nm += 1
    info["merged"] = {"body_from_line": body0, "long_lines": nl, "long_lines_mixed_halves": nm,
                      "body_text_lines": sum(1 for i in range(body0, len(lines)) if stream[i])}
    TEXTS.mkdir(parents=True, exist_ok=True)
    rows = []
    for g in LANGS:
        idx = [i for i, s in enumerate(stream) if s == g]
        txt, offs = join_stream([amp(lines[i], g) for i in idx])
        (TEXTS / f"{g}.txt").write_text(txt)
        jdump({"lines": idx, "offsets": offs}, TEXTS / f"{g}.offsets.json")
        info[g] = {"lines": len(idx), "words_h1": len(tokenize(txt)), "words_hs": len(tokenize(txt, True)),
                   "letters": int(len(letter_stream(txt)))}
    for i, s in enumerate(stream):
        rows.append([i, s, labs[i], why[i]])
    jdump({"lines": rows}, TEXTS / "line_map.json")
    jdump(info, TEXTS / "texts.json")
    log(f"texts: {json.dumps({k: v for k, v in info.items() if k != 'interleave'})}")
    log(f"texts interleave: {info['interleave']}")
    return info


def raw_line_of(pat, start_line=0):
    """Raw line index of the first match of `pat` (words separated by any whitespace) at or after start_line."""
    raw = read_raw()
    lines = raw.split("\n")
    off = sum(len(x) + 1 for x in lines[:start_line])
    m = re.compile(r"\s+".join(pat.split(" ")), re.I).search(raw, off)
    return raw[:m.start()].count("\n") if m else None


def load_text(g):
    return (TEXTS / f"{g}.txt").read_text()


def stream_pos(g, raw_line):
    """Word (h1, hs) and letter index in stream g of the first kept line at or after raw_line, and its char offset."""
    from beale.letter_scan import letter_stream
    from beale.m6_keysearch import tokenize
    o = jload(TEXTS / f"{g}.offsets.json")
    k = int(np.searchsorted(np.asarray(o["lines"]), raw_line))
    off = o["offsets"][k] if k < len(o["offsets"]) else len(load_text(g))
    t = load_text(g)[:off]
    return {"char": off, "w1": len(tokenize(t)), "ws": len(tokenize(t, True)), "L": int(len(letter_stream(t))),
            "raw_line": int(o["lines"][k]) if k < len(o["lines"]) else None}


def find_line(pat, after=0):
    """Raw line of the first match of the words of `pat` (literal, any whitespace between them) after line `after`."""
    raw = read_raw()
    lines = raw.split("\n")
    off = sum(len(x) + 1 for x in lines[:after])
    m = re.compile(r"\s+".join(re.escape(w) for w in pat.split(" "))).search(raw, off)
    if not m:
        raise ValueError(f"not found: {pat}")
    return raw[:m.start()].count("\n")


def anchors():
    """Raw lines of the Magna Carta documents. The OCR lost the decorated first line of several charters (John 1215:
    'JOHANNES Dei gratia ... Abbatibus,'; Henry 1217: 'HENRICUS Dei gratia ... Comes'; Henry 1225: 'HENRICUS'),
    so they are found by their first legible words."""
    A = {}
    A["art"] = find_line("Ista sunt Capitula")
    A["jc"] = find_line("Coit, Baronib;, Justiciariis, Forestariis", A["art"])
    A["h1216"] = find_line("ENRICUS dei gratia Rex Angt Dominus Hybn", A["jc"])
    A["h1217"] = find_line("Andegavie, Archiepis, Epis, Abbibs, Prioribs, Comitibs, Baronibs, Vicecomitibs", A["h1216"])
    A["f1217"] = find_line("enricus Dei Gra Rex Angt", A["h1217"])
    A["h1225"] = find_line("DEI Gia REX Angtie Dominus Hybnie", A["f1217"])
    A["f1225"] = find_line("Archiepiis, Epis, Abbibs, Prioribs, Comitibs, Baronibs, Justiciariis", A["h1225"])
    A["c1237"] = find_line("Dei gia Rex Angt Diis Hybn Dux Nori & Aquit Com Andeg", A["f1225"])
    A["e1297"] = find_line("IDWARD by the Grace of God King of", A["c1237"])
    A["l1297"] = find_line("DWARDUS dei gia Rex", A["e1297"])
    A["end1297"] = find_line("Carta de Foresta, c1", A["l1297"])
    return A


def _rx(t, pat, start=0):
    m = re.compile(pat, re.I).search(t, start)
    if not m:
        raise ValueError(f"not found in stream: {pat}")
    return m


# Hammer's Table 1 rows this volume can supply (data/derived/hammer_replication/hammer_printed.json, p. 16)
HAMMER = {2: ("Latin", "John 1215", "Stubbs, p. 292", 363, 2337, "Preamble and Text"),
          3: ("Latin", "Henry 1225", "Stubbs, p. 350", 284, 1725, "Preamble and Text"),
          4: ("Latin", "Articles 1215", "Stubbs, p. 284", 344, 1990, "Preamble Omitted"),
          6: ("English", "Henry 1225", "Swindler", 676, 2852, "Preamble and Text; italics, no brackets"),
          8: ("English", "Henry 1225", "Swindler", 671, 2806, "Preamble Omitted; bold, italics"),
          9: ("English", "Henry 1225", "Swindler", 456, 2280, "Preamble Omitted; no brackets")}
KEYTEXTS = ("2", "2r", "3", "3r", "4a", "4b", "6", "8", "9")
KT_DESC = {"2": "John 1215 as OCR'd, from its first legible word ('Coit[ibus], Baronibus')",
           "2r": "John 1215 with the lost first line restored from McKechnie ('Johannes Dei gratia ... abbatibus')",
           "3": "Henry 1225 as OCR'd, from 'Dei gratia' (the decorated 'HENRICUS' is lost)",
           "3r": "Henry 1225 with 'Henricus' restored",
           "4a": "Articles of the Barons from 'Ista sunt Capitula'",
           "4b": "Articles, heading sentence omitted (from the first article)",
           "6": "English 1225 (1297 inspeximus, Statutes' translation), from Henry's preamble",
           "8": "English 1225, preamble omitted (from 'First, We have granted')",
           "9": "the same, cut to run 9's word count"}


def keytext_sources():
    """-> {key: (stream, text from the keytext's first word, Hammer line)}."""
    A = anchors()
    o_or, o_en = load_text("or"), load_text("en")
    P = {k: stream_pos("or", A[k])["char"] for k in ("art", "jc", "h1216", "h1225", "f1225")}
    E = stream_pos("en", A["e1297"])["char"]
    art = o_or[P["art"]:P["jc"]]
    post = _rx(art, r"Rex\s+concedit\s*").end()
    mk = S40.mckechnie_texts()["L1215"]
    lost = mk[:_rx(mk, r"comitibus").start()]
    jc = o_or[P["jc"]:P["h1216"]]
    h25 = o_or[_rx(o_or, r"DEI\s+Gia\s+REX", P["h1225"]).start():P["f1225"]]
    en = o_en[E:]
    pre = _rx(en, r"in\s+these\s+words\s*:\s*").end()
    first = _rx(en, r"FIRST,\s+We\s+have\s+granted").start()
    return {"2": ("or", jc, 2), "2r": ("or", lost + " " + jc, 2), "3": ("or", h25, 3), "3r": ("or", "Henricus " + h25, 3),
            "4a": ("or", art, 4), "4b": ("or", art[post:], 4), "6": ("en", en[pre:], 6), "8": ("en", en[first:], 8),
            "9": ("en", en[first:], 9)}


def keytexts():
    from beale.m6_keysearch import tokenize
    out = {}
    for k, (g, txt, line) in keytext_sources().items():
        lang_, doc, src, nw, nl, desc = HAMMER[line]
        w = tokenize(txt)
        letters = [len(re.sub(r"[^A-Za-z]", "", x)) for x in w]
        cum = np.cumsum(letters)
        n_at = int(np.searchsorted(cum, nl) + 1)
        out[k] = {"line": line, "stream": g, "hammer_words": nw, "hammer_letters": nl, "words_available": len(w),
                  "letters_in_hammer_words": int(sum(letters[:nw])), "words_to_hammer_letters": n_at,
                  "first_words": " ".join(w[:8]), "last_words": " ".join(w[nw - 6:nw]), "words": w[:nw]}
    return out


def section_ranges():
    """Start ranges per (stream, unit): the Magna Carta family. or: S1 = the charters section from the Articles of
    the Barons to the end of the 1225 Charter of the Forest (Articles, John 1215, Henry 1216, 1217, Forest 1217,
    Henry 1225, Forest 1225), S2 = the Latin text of the 1297 inspeximus of the 1225 charter; en: S3 = the English
    translation of the 1297 inspeximus (the 1225 charter in English)."""
    A = anchors()
    out = {}
    for g, spans in (("or", [("art", "c1237"), ("l1297", "end1297")]), ("en", [("e1297", "end1297")])):
        for st in ("w1", "ws", "L"):
            out[f"{g}{st}"] = [(stream_pos(g, A[a])[st], stream_pos(g, A[b])[st]) for a, b in spans]
    return out


def cmd_sections():
    A = anchors()
    kt = keytexts()
    pos = {k: {g: stream_pos(g, v) for g in LANGS} for k, v in A.items()}
    res = {"anchors": A, "positions": pos, "ranges": section_ranges(),
           "keytexts": {k: {kk: vv for kk, vv in v.items() if kk != "words"} for k, v in kt.items()}}
    for k, v in res["keytexts"].items():
        log(f"sections {k}: letters in Hammer's {v['hammer_words']} words {v['letters_in_hammer_words']} "
            f"(Hammer {v['hammer_letters']}); words to his letter count {v['words_to_hammer_letters']}; "
            f"starts '{v['first_words']}'")
    log(f"sections ranges: {res['ranges']}")
    jdump(res, OUT / "sections.json")
    return res


# =============================================================================== OCR error
WS_TITLES = ("The Statutes of the Realm Vol 1 (1101-1377)", "Confirmation of the Charters Act 1297")


def wikisource_records():
    """The two Wikisource records used here, copied out of M8.35's text shards once (read only there)."""
    if not WS_CACHE.exists():
        WS_CACHE.parent.mkdir(parents=True, exist_ok=True)
        keep = []
        for f in sorted(WS_TEXTS.glob("[0-9]*.jsonl.gz")):
            with gzip.open(f, "rt", encoding="utf-8") as fh:
                for ln in fh:
                    if any(f'"title": "{t}"' in ln for t in WS_TITLES):
                        keep.append(ln.rstrip("\n"))
        WS_CACHE.write_text("\n".join(keep) + "\n")
    out = {}
    for ln in WS_CACHE.read_text().splitlines():
        d = json.loads(ln)
        if d["title"] == WS_TITLES[0] and d.get("kind") == "b":
            P = d["pages"]
            out["vol1_pages"] = ast.literal_eval(P) if isinstance(P, str) else P
        elif d["title"] == WS_TITLES[1] and "text" in d:
            out["e1297"] = d["text"]
    return out


def ws_streams():
    """The Wikisource copy of vol. I (pdf pages 1-108), split as the OCR was: each page's paragraphs labeled en or
    Latin/French by the same quadgram rule, joined in page order. -> ({"en": text, "or": text}, page list)."""
    from beale.letter_scan import letter_stream
    from beale.other_languages import lang
    M = {c: lang(c) for c in ("en", "la", "fr")}
    R = wikisource_records()
    parts = {"en": [], "or": []}
    for n, t in R["vol1_pages"]:
        for para in re.split(r"\n\s*\n", t):
            L = letter_stream(para)
            if len(L) < LAB_MIN:
                continue
            sc = {c: M[c].score(L) for c in M}
            parts[grp(max(sc, key=sc.get))].append(amp(para, grp(max(sc, key=sc.get))))
    return {g: re.sub(r"\s+", " ", " ".join(v)) for g, v in parts.items()}, [n for n, _ in R["vol1_pages"]]


def _rates(summ):
    n = summ["n_body_words"]
    return {"n": int(n), "events": int(summ["n_events"]), "r": summ["n_events"] / n,
            "g": summ["first_letter_differs_same_offset_gaps"], "g_all": summ["first_letter_differs"],
            "in_runs": summ["share_words_in_runs"], "size_mix": summ["size_mix"]}


def compare(a, b, letters=True):
    """Copy a (this OCR) against clean text b: words (h1, hs) and letters, edition_drift's aligner."""
    from beale import edition_drift as ED
    summ, _ = ED.align_pair(a, b)
    out = {"h1": _rates(summ["h1"]), "hs": _rates(summ["hs"]), "words_a": summ["h1"]["n_words_a"],
           "words_b": summ["h1"]["n_words_b"]}
    if letters:
        lr, _, _ = S40.letter_align(a, b)
        out["letters"] = lr
    return out


def compare_initials(a, b):
    """Record type against an expanded edition: whole words rarely match ('nri' for 'nostri'), so the two word
    streams are aligned on their initials (unique 6-, 3-, 1-grams of initials, as edition_drift's aligner does on
    word ids). Word events only; letters are not comparable (abbreviation)."""
    from beale import edition_drift as ED
    from beale.m6_keysearch import word_initials
    out = {}
    for lab, hs in (("h1", False), ("hs", True)):
        Wa, Wb = word_initials(a, hs), word_initials(b, hs)
        ma = ED.align_ids(Wa, Wb)
        st, _ = ED.drift_stats(ma, Wa, Wb)
        out[lab] = _rates(st) if st else None
    out["words_a"], out["words_b"] = len(word_initials(a)), len(word_initials(b))
    out["method"] = "initials"
    return out


def cmd_ocr():
    """OCR error of this copy. (a) against the Wikisource copy of the same edition (pdf pages 1-108: the front
    matter and introduction in English, the charters of Henry I to John's Articles in Latin): mostly proofread, so
    the rate is this copy's OCR error plus Wikisource's own slips and transcription conventions; (b) Latin 1217
    against McKechnie's text of it (taken from this volume, abbreviations expanded); (c) Latin 1215 against
    McKechnie (another manuscript, expanded); (d) the English 1297 Magna Carta against the Wikisource text of the
    same translation in another edition."""
    A = anchors()
    W, pages = ws_streams()
    R = wikisource_records()
    mk = S40.mckechnie_texts()
    o_or, o_en = load_text("or"), load_text("en")
    P = {k: stream_pos("or", A[k])["char"] for k in ("art", "jc", "h1216", "h1217", "f1217")}
    E = {k: stream_pos("en", A[k])["char"] for k in ("art", "e1297", "end1297")}
    res = {"wikisource_pages": [pages[0], pages[-1], len(pages)],
           "wikisource_words": {g: len(W[g].split()) for g in W}}
    jobs = (("ws_en", o_en[:E["art"]], W["en"], "en"),
            ("ws_or", o_or[:P["h1216"]], W["or"], "or"),
            ("mk_1217", o_or[P["h1217"]:P["f1217"]], mk["L1217"], "or"),
            ("mk_1215", o_or[P["jc"]:P["h1216"]], mk["L1215"], "or"),
            ("ws_1297_en", o_en[E["e1297"]:E["end1297"]], R["e1297"], "en"))
    for name, a, b, g in jobs:
        t0 = time.time()
        res[name] = compare_initials(a, b) if name.startswith("mk_") else compare(a, b)
        res[name]["stream"] = g
        v = res[name]
        log(f"ocr {name}: words {v['h1']['n']} r {v['h1']['r']:.4f} g {v['h1']['g']:.4f}" +
            (f"; letters r {v['letters']['r']:.4f} g {v['letters']['g']:.4f}" if "letters" in v else "") +
            f" ({time.time() - t0:.0f}s)")
    jdump(res, OUT / "ocr.json")
    return res


# =============================================================================== design constants
# Fixed 2026-12-06 before any null or control was run (see the report's "Design" and "Deviations").
GROUPS = {
    "B3": {"quad": ["B3"], "alpha": ["B3"], "proto": ["B3"]},
    "B1p2": {"quad": ["B1p2", "B1p2_207"], "alpha": ["B1p2", "B1p2_207"], "proto": ["B1p2", "B1p2_207"]},
    "B1": {"quad": ["B1", "B1_in_key"], "alpha": ["B1_part1"], "proto": ["B1"]},
}
CELLS = ("enw1", "enws", "enL", "orw1", "orws", "orL")   # stream (en / or) x unit (words h1, words hs, letters)
WORD_CELLS = ("enw1", "enws", "orw1", "orws")
MODELS = ("en", "la")
A_FAMS = ("slide", "matcher", "sec", "proto")   # decipherment families per cipher, each at ALPHA / 4
N_NULL = 300
N_MNULL = 8
MATCH_T = ("B3", "B1p2", "B1")
MATCH_CELLS = ("enw1", "enL", "orw1", "orL")    # hs left to the matcher on h1 (see Deviations)
N_REF = 100
WIN = S40.WIN
SEED = 843


def cell_split(c):
    return c[:2], c[2:]


_ST = {}


def streams():
    """{cell: int64 array}."""
    if not _ST:
        from beale.letter_scan import letter_stream
        from beale.m6_keysearch import word_initials
        for g in LANGS:
            t = load_text(g)
            _ST[f"{g}w1"] = np.ascontiguousarray(word_initials(t), np.int64)
            _ST[f"{g}ws"] = np.ascontiguousarray(word_initials(t, True), np.int64)
            _ST[f"{g}L"] = np.ascontiguousarray(letter_stream(t), np.int64)
    return _ST


_HMAP = {}


def hs_to_h1(g):
    """Index map of stream g: word k counted with hyphenated words as two (hs) -> its word counted as one (h1)."""
    if g not in _HMAP:
        from beale.m6_keysearch import tokenize
        parts = np.array([t.count("-") + 1 for t in tokenize(load_text(g))], np.int64)
        _HMAP[g] = np.repeat(np.arange(len(parts)), parts)
    return _HMAP[g]


def sec_ranges():
    return {k: [tuple(x) for x in v] for k, v in jload(OUT / "sections.json")["ranges"].items()}


def protocol_setup():
    from beale import m838_stats as M
    kt = keytexts()
    kts = [{"id": k, "language": "en" if kt[k]["stream"] == "en" else "la", "streams": M.key_streams(kt[k]["words"])}
           for k in KEYTEXTS]
    cl = [(i, m, lag, md) for i in range(len(kts)) for m, lags in M.METHOD_LAGS.items() for lag in lags
          for md in MODELS]
    return kts, cl


def protocol_ref(T):
    f = OUT / "proto_ref.npz"
    if f.exists():
        z = dict(np.load(f))
        return {k[:-3]: (z[k], z[k[:-3] + "_sd"]) for k in z if k.endswith("_mu")}
    from beale.m838_h255 import protocol_scores
    kts, cl = protocol_setup()
    out = {}
    for g in GROUPS.values():
        for t in g["proto"]:
            rng = np.random.default_rng(seed_of("m843ref", t))
            R = protocol_scores(np.array([rng.permutation(T[t]) for _ in range(N_REF)]), kts, cl)
            out[t] = (np.nanmean(R, 0), np.nanstd(R, 0) + 1e-9)
    np.savez_compressed(f, **{f"{t}_mu": v[0] for t, v in out.items()}, **{f"{t}_sd": v[1] for t, v in out.items()})
    return out


def sec_mask(n, ranges):
    m = np.zeros(n, bool)
    for a, b in ranges:
        m[max(0, a):min(n, b)] = True
    return m


def scan_group(group, seqs, ranges, kts, cl, ref):
    """Every slide, section, walk and protocol cell of one cipher group. seqs: {target: array}."""
    from beale.alpha_keysearch import alpha_scan
    from beale.m6_keysearch import slide_scores
    from beale.m838_h255 import protocol_scores
    S = streams()
    G = GROUPS[group]
    whole, sec, best, sec_best = {}, {}, {}, {}
    for t in G["quad"]:
        c = np.ascontiguousarray(seqs[t], np.int64)
        for cell in CELLS:
            for md in MODELS:
                sc = slide_scores(S[cell], c, p4(md))
                mu, sd = float(sc.mean()), float(sc.std()) + 1e-12
                b = int(np.argmax(sc))
                name = f"quad|{t}|{cell}|{md}"
                whole[name], best[name] = (float(sc[b]) - mu) / sd, b + 1
                m = sec_mask(len(sc), ranges[cell])
                if m.any():
                    bs = int(np.flatnonzero(m)[np.argmax(sc[m])])
                    sec[name], sec_best[name] = (float(sc[bs]) - mu) / sd, bs + 1
    for t in G["alpha"]:
        c = np.ascontiguousarray(seqs[t], np.int64)
        for cell in WORD_CELLS:
            r = alpha_scan(S[cell], c)
            if r is not None:
                name = f"alpha|{t}|{cell}"
                whole[name], best[name] = float(r["z"]), int(r["start"])
    proto, proto_best = {}, {}
    for t in G["proto"]:
        z = (protocol_scores(np.asarray(seqs[t], np.int64)[None, :], kts, cl)[0] - ref[t][0]) / ref[t][1]
        j = int(np.nanargmax(z))
        proto[t], proto_best[t] = float(z[j]), list(cl[j])
    q = [v for k, v in whole.items() if k.startswith("quad|")]
    a = [v for k, v in whole.items() if k.startswith("alpha|")]
    return {"whole": whole, "sec": sec, "proto": proto, "best": best, "sec_best": sec_best, "proto_best": proto_best,
            "max_whole": max(q), "max_alpha": max(a) if a else None, "max_sec": max(sec.values()),
            "max_proto": max(proto.values())}


def cmd_null(groups):
    T = all_targets()
    ranges = sec_ranges()
    kts, cl = protocol_setup()
    ref = protocol_ref(T)
    for g in groups:
        f = OUT / f"null_{g}.jsonl"
        done = {r["k"] for r in jl(f)}
        for k in range(N_NULL):
            if STOP.exists():
                log(f"null {g}: STOP at {k}")
                return
            if k in done:
                continue
            t0 = time.time()
            rng = np.random.default_rng(seed_of("m843null", g, k))
            r = scan_group(g, null_seqs(g, T, rng), ranges, kts, cl, ref)
            r = {"k": k, **{x: r[x] for x in ("whole", "sec", "proto", "max_whole", "max_alpha", "max_sec", "max_proto")}}
            with open(f, "a") as fo:
                fo.write(json.dumps(r) + "\n")
            if k % 10 == 0:
                log(f"null {g} {k}: max whole {r['max_whole']:.2f} sec {r['max_sec']:.2f} proto "
                    f"{r['max_proto']:.2f} ({time.time() - t0:.0f}s)")
    log(f"null {','.join(groups)}: done")


def cmd_mnull():
    T = all_targets()
    S = streams()
    d = OUT / "mnull"
    d.mkdir(parents=True, exist_ok=True)
    for k in range(N_MNULL):
        for t in MATCH_T:
            for cell in MATCH_CELLS:
                f = d / f"{t}_{cell}_{k}.npz"
                if f.exists():
                    continue
                if STOP.exists():
                    log("mnull: STOP")
                    return
                t0 = time.time()
                rng = np.random.default_rng(seed_of("m843mnull", t, cell, k))
                rz, zr, n, b = matcher_scan(S[cell], rng.permutation(T[t]))
                np.savez_compressed(f, rz=rz, z_ref=zr, n=n)
                log(f"mnull {t} {cell} {k}: {n} candidates, max rz {b['rz']:.2f} ({time.time() - t0:.0f}s)")
    log("mnull: done")


def mnull_stats():
    d = OUT / "mnull"
    out = {}
    for t in MATCH_T:
        rz, K, mm = {}, 0, {}
        for cell in MATCH_CELLS:
            zs, ns = [], []
            for f in sorted(d.glob(f"{t}_{cell}_*.npz")):
                z = np.load(f)
                rz.setdefault(cell, []).append(z["rz"])
                zs.append(z["z_ref"])
                ns.append(int(z["n"]))
            if ns:
                K += int(np.mean(ns))
                zz = np.concatenate(zs)
                med = float(np.median(zz))
                mm[cell] = {"med": med, "mad": float(np.median(np.abs(zz - med))) * 1.4826 + 1e-9, "n_scans": len(ns)}
        out[t] = {"rz": {c: np.concatenate(v) for c, v in rz.items()}, "K": K, "z_ref": mm}
    return out


# =============================================================================== planted controls
def rates_frozen():
    """Planting rates (rule fixed before any control ran). English stream: this copy against the Wikisource copy of
    the same edition (introduction, 56,000 words; OCR error plus Wikisource's slips and differences in what each
    copy includes, so an upper bound). Original-language stream, words: the larger of the rate against the
    Wikisource copy (Latin charters, 9,000 words, poorly aligned) and the rate against McKechnie's expanded 1217
    text (aligned on initials), each of r and g separately; letters: against the Wikisource copy (the only
    same-edition letter comparison; it includes transcription conventions for the abbreviations). 'lo': the English
    word rate counting only events of size 1 and 2 (an OCR-only reading), a sensitivity arm."""
    o = jload(OUT / "ocr.json")
    out = {}
    for u in ("h1", "hs"):
        out[f"en{'w1' if u == 'h1' else 'ws'}"] = {"r": o["ws_en"][u]["r"], "g": o["ws_en"][u]["g"]}
        out[f"or{'w1' if u == 'h1' else 'ws'}"] = {"r": max(o["ws_or"][u]["r"], o["mk_1217"][u]["r"]),
                                                     "g": max(o["ws_or"][u]["g"], o["mk_1217"][u]["g"])}
    out["enL"] = {"r": o["ws_en"]["letters"]["r"], "g": o["ws_en"]["letters"]["g"]}
    out["orL"] = {"r": o["ws_or"]["letters"]["r"], "g": o["ws_or"]["letters"]["g"]}
    sm = o["ws_en"]["h1"]["size_mix"]
    out["lo"] = {"r": (sm["+1"] + sm["-1"] + sm["+-2"]) / o["ws_en"]["h1"]["n"], "g": o["ws_en"]["h1"]["g"]}
    return out


def natural_maps():
    """Clean texts -> this copy's streams: the Wikisource introduction (English; words matched as words, letters as
    letters) onto the en stream, and McKechnie's 1217 charter onto the or stream (aligned on initials)."""
    from beale import edition_drift as ED
    from beale.letter_scan import letter_stream
    from beale.m6_keysearch import tokenize, word_initials
    A = anchors()
    W, _ = ws_streams()
    o_en, o_or = load_text("en"), load_text("or")
    cut = stream_pos("en", A["art"])["char"]
    a = o_en[:cut]
    A_, B_ = ED.to_ids(ED.match_keys(tokenize(W["en"])), ED.match_keys(tokenize(a)))
    mw = ED.align_ids(A_, B_)
    La, Lb = letter_stream(W["en"]), letter_stream(a)
    ml = ED.align_ids(La, Lb)
    p0, p1 = stream_pos("or", A["h1217"]), stream_pos("or", A["f1217"])
    sec = o_or[p0["char"]:p1["char"]]
    mk = S40.mckechnie_texts()["L1217"]
    Wm, Ws = word_initials(mk), word_initials(sec)
    mo = ED.align_ids(Wm, Ws)
    return {"Wws": np.ascontiguousarray(word_initials(W["en"]), np.int64), "Lws": np.ascontiguousarray(La, np.int64),
            "w_map": mw, "l_map": ml, "Wmk": np.ascontiguousarray(Wm, np.int64),
            "o_map": np.where(mo >= 0, mo + p0["w1"], -1)}


ARMS = {  # arm: (trials per group, cell, noise, slips, language, family)
    "word_en": (60, "enw1", True, True, "en", "whole"),
    "word_or": (60, "orw1", True, True, "en", "whole"),
    "letter_en": (50, "enL", True, True, "en", "whole"),
    "letter_or": (50, "orL", True, True, "en", "whole"),
    "word_hs": (20, "enws", True, True, "en", "whole"),
    "word_lo": (30, "enw1", True, True, "en", "whole"),
    "latin_word": (20, "orw1", True, True, "la", "whole"),
    "latin_letter": (20, "orL", True, True, "la", "whole"),
    "noslip_word": (20, "enw1", True, False, "en", "whole"),
    "exact_word": (10, "enw1", False, False, "en", "whole"),
    "sec_word": (40, "w1", True, True, "en", "sec"),
    "sec_letter": (30, "L", True, True, "en", "sec"),
    "natural_word": (40, "enw1", False, True, "en", "whole"),
    "natural_letter": (30, "enL", False, True, "en", "whole"),
    "natural_word_or": (30, "orw1", False, True, "en", "whole"),
    "walk": (40, "w1", True, False, "en", "whole"),
    "proto": (20, None, True, True, "en", "proto"),
    "mfull": (2, "enw1", True, True, "en", "matcher"),
}
POWER_SHAPE = {"B3": "B3", "B1p2": "B1p2", "B1": "B1"}
WALK_SHAPE = {"B3": "B3", "B1p2": "B1p2", "B1": "B1_part1"}


def cmd_controls(groups):
    from beale.alpha_keysearch import alpha_scan
    from beale.m6_keysearch import slide_scores
    from beale.m838_h255 import b2like, decode, english, quad_rows
    from beale import newspapers as NP
    T = all_targets()
    S = streams()
    RT = rates_frozen()
    ranges = sec_ranges()
    NM = natural_maps()
    kts, cl = protocol_setup()
    ref = protocol_ref(T)
    for g in groups:
        f = OUT / f"controls_{g}.jsonl"
        done = {r["arm"] for r in jl(f)}
        shp = T[POWER_SHAPE[g]]
        nmax = int(shp.max())
        for arm, (n_tr, cell0, noise, slips, language, fam) in ARMS.items():
            if arm in done:
                continue
            if STOP.exists():
                log(f"controls {g}: STOP before {arm}")
                return
            t0 = time.time()
            rng = np.random.default_rng(seed_of("m843ctrl", g, arm))
            rows = []
            if arm == "proto":
                tp = GROUPS[g]["proto"][0]
                for i, k in enumerate(kts):
                    g_ = "en" if k["language"] == "en" else "or"
                    for m in ("I", "III"):
                        stc = k["streams"][m]
                        rr = RT[f"{g_}w1"] if m == "I" else RT[f"{g_}L"]
                        lim = min(len(stc), nmax)
                        j = cl.index((i, m, 0, "en"))
                        zs = []
                        for _ in range(n_tr):
                            P = b2like(english(rng, len(shp)), stc, lim, rng)
                            Sn, _ = stream_noise(stc, rr["r"], rr["g"], rng)
                            q = quad_rows(decode(P[None, :], Sn, 0), p4("en"))[0]
                            zs.append(round(float((q - ref[tp][0][j]) / ref[tp][1][j]), 3))
                        rows.append({"keytext": k["id"], "method": m, "z": zs})
            elif arm == "mfull":
                W0 = S[cell0]
                for _ in range(n_tr):
                    p0 = int(rng.integers(0, len(W0) - nmax - 60))
                    c, span = plant(W0, p0, shp, rng)
                    Wn, pos = stream_noise(W0, RT[cell0]["r"], RT[cell0]["g"], rng)
                    s_true = int(pos[p0])
                    r = NP.issue_scan(Wn, NP.OCRCipher(c))
                    near = np.abs(r["implied"] - s_true) <= WIN
                    sc = slide_scores(Wn, c, p4("en"))
                    za, _ = matcher_at(Wn, c, s_true, sc)
                    rows.append({"cell": cell0, "start": s_true,
                                 "full_rz_near": float(r["rz"][near].max()) if near.any() else None,
                                 "full_zref_near": float(r["z_ref"][near].max()) if near.any() else None,
                                 "full_med": float(np.median(r["z_ref"])), "m_zref": za})
            elif arm.startswith("natural"):
                if arm == "natural_word":
                    Wk, mp = NM["Wws"], NM["w_map"]
                elif arm == "natural_letter":
                    Wk, mp = NM["Lws"], NM["l_map"]
                else:
                    Wk, mp = NM["Wmk"], NM["o_map"]
                cand = np.flatnonzero(mp[:max(0, len(Wk) - nmax - 60)] >= 0)
                if not len(cand):
                    rows.append({"note": "the clean text is too short for this target's key span"})
                for _ in range(n_tr if len(cand) else 0):
                    j0 = int(rng.choice(cand))
                    c, span = plant(Wk, j0, shp, rng, slips=True)
                    if j0 + span >= len(Wk):
                        continue
                    sc = slide_scores(S[cell0], c, p4("en"))
                    z, b = z_near(sc, int(mp[j0]))
                    row = {"z": z, "start": int(mp[j0]), "best": b, "cell": cell0}
                    if cell0 in MATCH_CELLS:
                        row["m_zref"], row["m_zref_any"] = matcher_at(S[cell0], c, int(mp[j0]), sc)
                    rows.append(row)
            else:
                for _ in range(n_tr):
                    if fam == "sec":
                        opts = [(f"{tx}{cell0}", k) for tx in LANGS for k in range(len(ranges[f"{tx}{cell0}"]))]
                        cell, k = opts[int(rng.integers(0, len(opts)))]
                        a, b_ = ranges[cell][k]
                        p0 = int(rng.integers(a, b_))
                    elif arm == "walk":
                        cell = ("enw1", "orw1")[int(rng.integers(0, 2))]
                        p0 = int(rng.integers(0, len(S[cell]) - nmax - 60))
                    else:
                        cell = cell0
                        p0 = int(rng.integers(0, len(S[cell]) - nmax - 60))
                    W0 = S[cell]
                    if arm == "walk":
                        c = walk(W0, p0, T[WALK_SHAPE[g]], rng)
                    else:
                        c, span = plant(W0, p0, shp, rng, slips=slips, language=language)
                        if p0 + span >= len(W0):
                            continue
                    if noise:
                        rr = RT["lo"] if arm == "word_lo" else RT[cell]
                        Wn, pos = stream_noise(W0, rr["r"], rr["g"], rng)
                        s_true = int(pos[p0])
                    else:
                        Wn, s_true = W0, p0
                    if arm == "walk":
                        r = alpha_scan(Wn, c)
                        rows.append({"z": None if r is None else round(float(r["z"]), 3),
                                     "best": None if r is None else int(r["start"]) - 1, "start": s_true,
                                     "cell": cell})
                        continue
                    sc = slide_scores(Wn, c, p4("la" if language == "la" else "en"))
                    z, b = z_near(sc, s_true)
                    row = {"z": z, "start": s_true, "best": b, "cell": cell,
                           "z_top": round(float((sc.max() - sc.mean()) / (sc.std() + 1e-12)), 3)}
                    if cell in MATCH_CELLS and language == "en":
                        row["m_zref"], row["m_zref_any"] = matcher_at(Wn, c, s_true, sc)
                        row["m_cell"] = cell
                    elif cell.endswith("ws") and language == "en":
                        # an hs-counted key, looked for by the matcher on the h1 stream (independent OCR noise):
                        # each hyphenated word inside the key span is one more offset event there
                        mc = cell.replace("ws", "w1")
                        W1 = S[mc]
                        rr = RT[mc]
                        W1n, pos1 = stream_noise(W1, rr["r"], rr["g"], rng)
                        s1 = int(pos1[hs_to_h1(cell[:2])[p0]])
                        sc1 = slide_scores(W1n, c, p4("en"))
                        row["m_zref"], row["m_zref_any"] = matcher_at(W1n, c, s1, sc1)
                        row["m_cell"] = mc
                    rows.append(row)
            with open(f, "a") as fo:
                fo.write(json.dumps({"group": g, "arm": arm, "family": fam, "cell": cell0, "rows": rows}) + "\n")
            log(f"controls {g} {arm}: {len(rows)} rows ({time.time() - t0:.0f}s)")
    log(f"controls {','.join(groups)}: done")


# =============================================================================== freeze
def thresholds():
    from beale.newspapers_scan import gpd_threshold
    a4 = ALPHA / len(A_FAMS)
    out = {}
    ms = mnull_stats()
    for g in GROUPS:
        N = jl(OUT / f"null_{g}.jsonl")
        mt = MATCH_T[list(GROUPS).index(g)]
        R = ms[mt]["rz"]
        # word cells of both streams share one pooled null, letter cells another (M8.40's accepted rule, extended
        # to two streams); every candidate is tested at (alpha / 4) / K, K = candidates of all four matcher cells
        gw = gpd_threshold(np.concatenate([R["enw1"], R["orw1"]]), ms[mt]["K"], alpha=a4)
        gl = gpd_threshold(np.concatenate([R["enL"], R["orL"]]), ms[mt]["K"], alpha=a4)
        gp = {"enw1": gw, "orw1": gw, "enL": gl, "orL": gl}
        unpooled = {c: gpd_threshold(R[c], ms[mt]["K"], alpha=a4)["T_up95"] for c in MATCH_CELLS}
        out[g] = {"n_null": len(N),
                  "slide": fam_threshold([r["max_whole"] for r in N], a4),
                  "sec": fam_threshold([r["max_sec"] for r in N], a4),
                  "proto": fam_threshold([r["max_proto"] for r in N], a4),
                  "alpha": fam_threshold([r["max_alpha"] for r in N], ALPHA),
                  "matcher": {"thr": max(v["T_up95"] for v in gp.values()),
                              "by_cell": {c: v["T_up95"] for c, v in gp.items()},
                              "gpd": {"words": gw, "letters": gl}, "K": ms[mt]["K"],
                              "unpooled_per_cell_not_used": unpooled, "z_ref_null": ms[mt]["z_ref"], "target": mt}}
    return out


def _rz(z_ref, g, cell, TH):
    m = TH[g]["matcher"]["z_ref_null"].get(cell)
    return None if z_ref is None or m is None else (z_ref - m["med"]) / m["mad"]


def _found(rows, g, TH, SR):
    th = TH[g]
    sl = [r["z"] is not None and r["z"] >= th["slide"]["thr"] for r in rows]
    se = [r["z"] is not None and any(a <= r["start"] < b for a, b in SR[r["cell"]]) and r["z"] >= th["sec"]["thr"]
          for r in rows]
    for r in rows:   # natural-control rows store the matcher score without its cell name (it is their cell)
        if "m_zref" in r and not r.get("m_cell") and r.get("cell") in MATCH_CELLS:
            r["m_cell"] = r["cell"]
    rz = [_rz(r.get("m_zref"), g, r.get("m_cell"), TH) if r.get("m_cell") else None for r in rows]
    ma = [x is not None and x >= th["matcher"]["by_cell"][r["m_cell"]] for x, r in zip(rz, rows)]
    anyf = [a or b or c for a, b, c in zip(sl, se, ma)]
    return sl, se, ma, anyf, rz


def power(TH):
    out = {}
    SR = sec_ranges()
    for g in GROUPS:
        th = TH[g]
        res = {}
        pooled = {"word": [], "letter": []}
        for rec in jl(OUT / f"controls_{g}.jsonl"):
            arm, rows = rec["arm"], rec["rows"]
            if arm == "proto":
                cells = {f"{r['keytext']}|{r['method']}": float(np.mean([z >= th["proto"]["thr"] for z in r["z"]]))
                         for r in rows}
                kt = {k: float(np.mean([v for c, v in cells.items() if c.startswith(k + "|")])) for k in KEYTEXTS}
                res[arm] = {"n": sum(len(r["z"]) for r in rows), "cells": cells, "keytexts": kt,
                            "mean": float(np.mean(list(cells.values()))), "min": float(np.min(list(cells.values()))),
                            "mean_latin": float(np.mean([kt[k] for k in KEYTEXTS if k[0] in "234"])),
                            "mean_english": float(np.mean([kt[k] for k in KEYTEXTS if k[0] in "689"])),
                            "mean_1225": float(np.mean([kt[k] for k in ("3", "3r", "6", "8", "9")]))}
                continue
            if arm == "mfull":
                res[arm] = {"rows": rows}
                continue
            rows = [r for r in rows if "z" in r]
            if not rows:
                res[arm] = {"n": 0, "note": rec["rows"][0].get("note") if rec["rows"] else None}
                continue
            if arm == "walk":
                f = [r["z"] is not None and r["z"] >= th["alpha"]["thr"] and abs(r["best"] - r["start"]) <= WIN
                     for r in rows]
                res[arm] = {"n": len(rows), "any": float(np.mean(f)),
                            "median_z": float(np.median([r["z"] if r["z"] is not None else -9 for r in rows]))}
                continue
            sl, se, ma, anyf, rz = _found(rows, g, TH, SR)
            has_m = any(r.get("m_cell") for r in rows)
            res[arm] = {"n": len(rows), "slide": float(np.mean(sl)), "sec": float(np.mean(se)),
                        "matcher": float(np.mean(ma)) if has_m else None, "any": float(np.mean(anyf)),
                        "median_z": float(np.median([r["z"] if r["z"] is not None else -9 for r in rows])),
                        "median_rz": float(np.median([x if x is not None else -9 for x in rz])) if has_m else None}
            for key, arms in (("word", ("word_en", "word_or")), ("letter", ("letter_en", "letter_or"))):
                if arm in arms:
                    pooled[key] += anyf
        for key, v in pooled.items():
            res[key] = {"n": len(v), "any": float(np.mean(v)) if v else None}
        out[g] = res
    return out


def bands(PW):
    """Pre-registered bands if no family crosses: H261 per cipher by the weaker of the word-key power (arms word_en
    and word_or pooled: slide, matcher or section family) and the letter-key power (letter_en and letter_or);
    Hammer's keytexts from this volume by the protocol's mean power over keytexts x Methods I and III (and its
    1225 keytexts, Latin 3, 3r and English 6, 8, 9, separately)."""
    out = {}
    for g, P in PW.items():
        w, l_ = P["word"]["any"], P["letter"]["any"]
        out[g] = {"word_key": w, "letter_key": l_, "H261": band(min(w, l_)), "H261_power": min(w, l_),
                  "word_key_band": band(w), "letter_key_band": band(l_),
                  "word_en": P["word_en"]["any"], "word_or": P["word_or"]["any"],
                  "letter_en": P["letter_en"]["any"], "letter_or": P["letter_or"]["any"],
                  "hammer_protocol": P["proto"]["mean"], "hammer_protocol_min": P["proto"]["min"],
                  "hammer_band": band(P["proto"]["mean"]), "hammer_1225": P["proto"]["mean_1225"],
                  "hammer_1225_band": band(P["proto"]["mean_1225"]),
                  "alpha_walk": P["walk"]["any"], "alpha_band": band(P["walk"]["any"])}
    return out


def cmd_freeze():
    if FROZEN.exists():
        raise SystemExit(f"{FROZEN} exists: the design is frozen; changes go in the report as dated deviations")
    TH = thresholds()
    PW = power(TH)
    fz = {"frozen_at": now(), "alpha": ALPHA, "a_families": list(A_FAMS), "alpha_per_a_family": ALPHA / len(A_FAMS),
          "rates": rates_frozen(), "groups": GROUPS, "cells": list(CELLS), "match_cells": list(MATCH_CELLS),
          "thresholds": {g: {k: {kk: vv for kk, vv in v.items() if kk != "z_ref_null"} if k == "matcher" else v
                             for k, v in t.items()} for g, t in TH.items()},
          "matcher_z_ref_null": {g: TH[g]["matcher"]["z_ref_null"] for g in TH},
          "power": PW, "bands_if_no_crossing": bands(PW), "win": WIN, "n_null": N_NULL, "n_mnull": N_MNULL,
          "keytexts": list(KEYTEXTS)}
    jdump(fz, FROZEN)
    log("freeze: thresholds and power frozen")
    write_report()
    return fz


# =============================================================================== the real pass
def cmd_score():
    fz = jload(FROZEN)
    if fz is None:
        raise SystemExit("no frozen.json: freeze and commit first")
    from beale.gutenberg_scan import triage
    from beale.m6_keysearch import tokenize
    T = all_targets()
    ranges = sec_ranges()
    kts, cl = protocol_setup()
    ref = protocol_ref(T)
    S = streams()
    out = {"scored_at": now(), "groups": {}}
    for g in GROUPS:
        th = fz["thresholds"][g]
        r = scan_group(g, T, ranges, kts, cl, ref)
        mt = MATCH_T[list(GROUPS).index(g)]
        mres = {}
        for cell in MATCH_CELLS:
            _, _, _, b = matcher_scan(S[cell], T[mt])
            mres[cell] = b
        cells = {"slide": max((k for k in r["whole"] if k.startswith("quad|")), key=r["whole"].get),
                 "alpha": max((k for k in r["whole"] if k.startswith("alpha|")), key=r["whole"].get),
                 "sec": max(r["sec"], key=r["sec"].get)}
        best = {}
        for fam, cell in cells.items():
            z = r["sec"][cell] if fam == "sec" else r["whole"][cell]
            start = (r["sec_best"] if fam == "sec" else r["best"])[cell]
            _, t, sc_ = cell.split("|")[:3]
            c = T[t]
            dec = decode_letters(S[sc_], c, start - 1)
            rec = {"cell": cell, "z": round(z, 3), "start": start, "thr": th[fam]["thr"],
                   "crosses": bool(z >= th[fam]["thr"]), "decode": dec[:120]}
            if not sc_.endswith("L"):
                toks = tokenize(load_text(sc_[:2]), sc_.endswith("ws"))
                rec.update(triage(S[sc_][start - 1 + c - 1], toks[start - 1:start - 1 + int(c.max())]))
            best[fam] = rec
        tb = th["matcher"]["by_cell"]
        mb = max(mres, key=lambda k: mres[k]["rz"] - tb[k])
        best["matcher"] = {"cell": f"matcher|{mt}|{mb}", "z": round(mres[mb]["rz"], 3), "start": mres[mb]["start"],
                           "implied_start": mres[mb]["implied_start"], "z_ref": mres[mb]["z_ref"], "thr": tb[mb],
                           "crosses": any(mres[k]["rz"] >= tb[k] for k in mres), "all": mres}
        pt = max(r["proto"], key=r["proto"].get)
        i, m, lag, md = r["proto_best"][pt]
        best["proto"] = {"cell": f"proto|{pt}|{KEYTEXTS[i]}|{m}|{lag}|{md}", "z": round(r["proto"][pt], 3),
                         "thr": th["proto"]["thr"], "crosses": bool(r["proto"][pt] >= th["proto"]["thr"])}
        out["groups"][g] = {"best": best, "whole": r["whole"], "sec": r["sec"], "proto": r["proto"]}
        log(f"score {g}: " + "; ".join(f"{f} {v['z']:.2f} vs {v['thr']:.2f}" for f, v in best.items()))
    jdump(out, OUT / "real.json")
    write_report()
    return out


# =============================================================================== report
GNAME = {"B3": "B3 (618)", "B1p2": "B1 part 2 = B1[206:] (314; B1[207:] in the same family)",
         "B1": "B1 (520; and its 509 numbers <= 1312)"}
GSHORT = {"B3": "B3", "B1p2": "B1 part 2 = B1[206:]", "B1": "B1"}
FNAME = {"slide": "slides over both streams (en, or x words h1, words hs, letters; English and Latin quadgrams)",
         "matcher": "OCR-tolerant matcher (en, or x words h1, letters; M8.8's rz)",
         "sec": "slides with starts in the Magna Carta sections (charters 1215-1225 and the 1297 text, both languages)",
         "proto": "Hammer's protocol on nine keytexts from this volume (Methods I-IV, his lags)",
         "alpha": "alphabet-walk slides (en, or x words h1, hs; construction source, claim type B)"}
ARM_NAME = {"word": "word count, English plaintext, both streams pooled (main)",
            "letter": "letter count, English plaintext, both streams pooled (main)",
            "word_en": "  word count, English stream", "word_or": "  word count, original-language stream",
            "letter_en": "  letter count, English stream", "letter_or": "  letter count, original-language stream",
            "word_hs": "word count, hyphenated = 2 words (English stream)",
            "word_lo": "word count at the OCR-only rate (events of size 1-2; English stream)",
            "latin_word": "word count, Latin plaintext (original-language stream)",
            "latin_letter": "letter count, Latin plaintext (original-language stream)",
            "noslip_word": "word count, OCR noise only (no Beale slips)", "exact_word": "word count, exact",
            "sec_word": "word count, start in the Magna Carta sections",
            "sec_letter": "letter count, start in the Magna Carta sections",
            "natural_word": "natural: keyed on the Wikisource copy (introduction), scanned on this OCR (words)",
            "natural_letter": "natural: the same, letters",
            "natural_word_or": "natural: keyed on McKechnie's 1217 text, scanned on this OCR (words)",
            "walk": "fabricated alphabet walk (alpha family)"}


def _pc(x):
    return "n/a" if x is None else f"{100 * x:.0f}%"


def write_report():
    tx = jload(TEXTS / "texts.json") or {}
    sec = jload(OUT / "sections.json") or {}
    ocr = jload(OUT / "ocr.json") or {}
    fz = jload(FROZEN)
    real = jload(OUT / "real.json")
    state = "done" if real else ("thresholds and control power frozen; real pass not yet run" if fz else "design")
    if real and fz:
        cr = [g for g in GROUPS if any(real["groups"][g]["best"][f]["crosses"] for f in A_FAMS + ("alpha",))]
        state = "done; " + ("threshold crossing in " + ", ".join(cr) + " (see section 4)" if cr else
                            "no key; " + "; ".join(f"{GSHORT[g]} {fz['bands_if_no_crossing'][g]['H261']}"
                                                  for g in GROUPS))
    L = ["# *The Statutes of the Realm*, vol. I, as a key (M8.43; ledger H261)  <!-- us-english: ok -->\n",
         f"Status: {state} (2026-12-06)\n", "## Where we landed\n"]
    L += landed(tx, sec, ocr, fz, real)
    L += ["\n## 1. Question\n",
          "Carl Hammer (1970) tried Magna Carta as the key of B1 and B3 in twelve versions (Table 1 of NSA DOCID "
          "656733): Latin from Stubbs's *Select Charters* (John 1215, Henry III 1225, the Articles of the Barons) and "
          "a Britannica preamble, English from Swindler's *Magna Carta: Legend and Legacy* (John 1215 and Henry 1225, "
          "runs 6-12). M8.38 and M8.40 covered the Latin from Stubbs; the English 1225 charter was not held. *The "
          "Statutes of the Realm*, vol. I (printed 1810; held as the Internet Archive OCR of the 1963 Dawsons "
          "facsimile, catalog S74), prints the charters of 1215, 1216, 1217 and 1225 in record-type Latin and the "
          "1225 charter again in the 1297 inspeximus, with the standard English translation beside it. Questions: "
          "where are these texts in the volume and do Hammer's word counts fit them; is any part of the volume a "
          "key for B1, B1 part 2 or B3 by word or letter count, in English or Latin; do Hammer's own protocol and "
          "word counts find anything on these texts; and are his 1225 texts now covered? Key length: each scan "
          "counts the volume's own words or letters from a start; Beale's DoI numbering (1312) is not involved, "
          "except that B1 is also scanned as its 509 numbers <= 1312.\n"]
    L += design_part(tx, sec, ocr, fz)
    L += prereg_part(fz)
    L += result_part(fz, real)
    L += bands_part(fz, real)
    L += tail_part()
    RES_MD.write_text("\n".join(L) + "\n")
    jdump({"status": state, "workstream": "M8.43", "ledger": "H261", "texts": tx, "sections": sec, "ocr": ocr,
           "frozen": fz, "real": real}, RES_JSON)


def landed(tx, sec, ocr, fz, real):
    out = []
    if tx:
        il = tx["interleave"]
        out.append(f"- **The columns are interleaved by block, not by line.** The OCR reads each column (or "
                   f"part-column) as a block, so the original-language text and the English translation alternate "
                   f"about every {il['rebuilt_runs']['en']['mean_lines']:.0f} lines ({il['rebuilt_switches']:,} "
                   f"switches over {il['labeled_lines']:,} labeled lines); {100 * tx['mixed_block_lines'] / il['labeled_lines']:.1f}% "
                   f"of lines sit in blocks that mix the languages and {tx['merged']['long_lines_mixed_halves']} "
                   f"long lines ({100 * tx['merged']['long_lines_mixed_halves'] / tx['merged']['body_text_lines']:.1f}% "
                   f"of the body) run two columns together. So the volume was rebuilt as two streams, English "
                   f"({tx['en']['words_h1']:,} words) and Latin/Norman French ({tx['or']['words_h1']:,} words), each "
                   f"line assigned by its block's language.")
    if sec:
        k = sec["keytexts"]
        out.append(f"- **The charters are all here; Hammer's counts do not fit this edition.** The Articles of the "
                   f"Barons, John 1215, Henry III 1216, 1217 and 1225 are printed in the Charters of Liberties in "
                   f"record type (abbreviated Latin), and the 1225 charter again, in Latin and English, as the 1297 "
                   f"inspeximus (Statutes p. 114). Record type has fewer letters per word: Hammer's first 363 words "
                   f"of John's charter have {k['2r']['letters_in_hammer_words']} letters here against his "
                   f"{k['2r']['hammer_letters']}, his 284 of Henry 1225 {k['3r']['letters_in_hammer_words']} against "
                   f"{k['3r']['hammer_letters']}. The English 1225 is a different translation from Swindler's: "
                   f"{k['6']['letters_in_hammer_words']} letters in his 676 words (his {k['6']['hammer_letters']}), "
                   f"{k['8']['letters_in_hammer_words']} in 671 ({k['8']['hammer_letters']}), "
                   f"{k['9']['letters_in_hammer_words']} in 456 ({k['9']['hammer_letters']}).")
    if ocr:
        out.append(f"- **OCR error is three to four times Stubbs's.** Against the proofread Wikisource copy of the "
                   f"same edition, the English stream shifts the word count {100 * ocr['ws_en']['h1']['r']:.2f} times "
                   f"per 100 words (initials wrong {100 * ocr['ws_en']['h1']['g']:.2f}%); the record-type Latin "
                   f"{100 * ocr['ws_or']['h1']['r']:.2f} (against McKechnie's 1217, aligned on initials, "
                   f"{100 * ocr['mk_1217']['h1']['r']:.2f}, initials wrong {100 * ocr['mk_1217']['h1']['g']:.1f}%). "
                   f"Several charters lost their decorated first line, and the engraved facsimiles were read as "
                   f"garble.")
    if fz and real:
        B = fz["bands_if_no_crossing"]
        rows = []
        for g in GROUPS:
            b = real["groups"][g]["best"]
            cross = [f for f in A_FAMS if b[f]["crosses"]]
            if cross:
                rows.append(f"{GSHORT[g]}: crossing in {', '.join(cross)} (section 4)")
            else:
                rows.append(f"{GSHORT[g]}: no family crosses; **{B[g]['H261']}** (word-count keys found "
                            f"{_pc(B[g]['word_key'])} of the time, letter-count keys {_pc(B[g]['letter_key'])})")
        out.append("- **H261, the volume as a key: no key.** " + "; ".join(rows) + ". Coverage: the whole volume "
                   "in this one OCR copy, rebuilt as an English and an original-language stream, every start, word "
                   "counts under both hyphen conventions and letter counts, English and Latin quadgram models, "
                   "B2-like keys with Beale's numbering slips at this copy's measured OCR error.")
        hp = [f"{GSHORT[g]} {_pc(B[g]['hammer_protocol'])} ({B[g]['hammer_band']}; 1225 texts "
              f"{_pc(B[g]['hammer_1225'])}, {B[g]['hammer_1225_band']})" for g in GROUPS]
        any_p = any(real["groups"][g]["best"]["proto"]["crosses"] for g in GROUPS)
        out.append(f"- **Hammer's protocol on this volume's texts: {'a crossing (section 4)' if any_p else 'no key'}.** "
                   f"Nine keytexts (John 1215 and Henry 1225 as OCR'd and with the lost opening restored, the "
                   f"Articles from either opening, and the English 1225 cut to his runs 6, 8 and 9); planted keys, "
                   f"re-noised at this copy's error, are found " + ", ".join(hp) + " of the time.")
        aw = [f"{GSHORT[g]} {_pc(B[g]['alpha_walk'])}" for g in GROUPS]
        any_a = any(real["groups"][g]["best"]["alpha"]["crosses"] for g in GROUPS)
        out.append(f"- **Alphabet walks (construction source): {'a crossing (section 4)' if any_a else 'none'}.** "
                   f"Planted walks found {', '.join(aw)} of the time.")
        out.append("- **Hammer's 1225 texts.** Latin: now held in a second edition (record type) and scanned under "
                   "his protocol and by the whole-volume scans. English: the 1225 charter in English is now held and "
                   "scanned, but in the Statutes' translation, not Swindler's: Hammer's own English texts (runs 6, 8, "
                   "9) are covered only as far as the two translations share initials, which the letter counts above "
                   "say they do not word for word.")
        out.append("- **Date (A6) and second copy (A5).** The volume was printed in 1810, so this edition existed by "
                   "1822. There is no second full copy: the Wikisource transcription covers only pdf pages 1-108 "
                   "(front matter, introduction, charters to the Articles of the Barons); a hit elsewhere would need "
                   "another scan of the 1810 volume (with a manifest first) before A5 could be judged.")
    elif fz:
        out.append("- Thresholds and control power are frozen (section 3); the real pass has not run yet.")
    return out


def design_part(tx, sec, ocr, fz):
    out = ["\n## 2. Design\n", "### 2.1 Cleaning and the two columns (step 1)\n"]
    if tx:
        d = tx["dropped"]
        il = tx["interleave"]
        out.append(f"The input is one OCR text layer ({tx['bytes']:,} bytes, {tx['raw_lines']:,} lines). Dropped: "
                   f"{d.get('watermark', 0)} Google watermark lines ('Digitized by Google', 'Original from PENN "
                   f"STATE'), {d.get('signature', 0)} signature marks ('VOL. I.'), {d.get('no_letters', 0):,} lines "
                   f"with fewer than three letters (page numbers, rules, stray marks), and {d.get('margin_block', 0):,} "
                   f"lines in blocks whose lines are all shorter than {MARGIN_MAX} characters (marginal notes, short "
                   f"headings, stray fragments); {d.get('unlabeled_block', 0)} lines in blocks with no line long "
                   f"enough to label. Running heads are mostly not captured as separate lines in this OCR; those that "
                   f"are fall under the short-line rules. Footnotes are kept (as M8.40 kept them). The engraved "
                   f"facsimiles of several charters were OCR'd as garble and some pages carry show-through text; "
                   f"no rule separates these from record-type Latin reliably (quadgram scores overlap), so they are "
                   f"kept and count as OCR noise.\n")
        out.append(f"*Interleaving.* Each line with at least {LAB_MIN} letters was labeled English, Latin or French "
                   f"by the best of three quadgram models ({tx['own_labels']}). Over the {il['labeled_lines']:,} "
                   f"labeled lines in OCR order the label switches {il['own_label_switches']:,} times "
                   f"({il['switches_per_100_lines']:.1f} per 100 lines); {100 * il['share_lines_in_runs_ge_5']:.0f}% "
                   f"of lines lie in same-language runs of five or more, {100 * il['share_lines_in_runs_of_1']:.1f}% "
                   f"are isolated. Blocks (runs of lines between blank lines) are nearly always one language: "
                   f"{tx['mixed_blocks']} blocks ({tx['mixed_block_lines']:,} lines) mix two languages, mostly "
                   f"quotations in the introduction and tables of abbreviations. In the body, "
                   f"{tx['merged']['long_lines_mixed_halves']} of {tx['merged']['long_lines']:,} long lines (> 72 "
                   f"characters) have halves in different languages, i.e. the OCR ran the two columns together on "
                   f"about {100 * tx['merged']['long_lines_mixed_halves'] / tx['merged']['body_text_lines']:.1f}% of "
                   f"body lines. So the interleaving is by block: the English and the original text alternate "
                   f"{il['rebuilt_switches']:,} times (English runs average {il['rebuilt_runs']['en']['mean_lines']:.0f} "
                   f"lines, median {il['rebuilt_runs']['en']['median_lines']:.0f}), and a reader counting through one "
                   f"language would meet the other every column in OCR order.\n")
        out.append("*Rebuilt streams.* Every kept line takes its block's majority language (English vs Latin and "
                   "Norman French together, the 'original-language' column); in mixed blocks each line keeps its own "
                   "label. Each stream is the concatenation of its lines in OCR order, line-end hyphens joined; '&' "
                   "counts as a word ('et' in the original stream, 'and' in the English; '&c' as 'etc').\n")
        out.append("| stream | lines | words (h1 / hs) | letters |")
        out.append("|---|---|---|---|")
        for g, nm in (("en", "English (translations, introduction, notes)"), ("or", "Latin and Norman French")):
            v = tx[g]
            out.append(f"| {nm} | {v['lines']:,} | {v['words_h1']:,} / {v['words_hs']:,} | {v['letters']:,} |")
    if sec:
        out.append("\n### 2.2 The charters and Hammer's counts (step 1)\n")
        P = sec["positions"]
        out.append("| document | raw line | word in its stream (h1) |")
        out.append("|---|---|---|")
        for k, nm, g in (("art", "Articles of the Barons (Charters VI): 'Ista sunt Capitula'", "or"),
                         ("jc", "John 1215 (VII; Lincoln copy): first legible words 'Coit[ibus], Baronib[us]'", "or"),
                         ("h1216", "Henry III 1216 (VIII): 'HENRICUS dei gratia'", "or"),
                         ("h1217", "Henry III 1217 (IX, p. 17): first legible word 'Andegavie'", "or"),
                         ("f1217", "Charter of the Forest 1217 (X, p. 20)", "or"),
                         ("h1225", "Henry III 1225 (XI, p. 22): 'DEI gratia REX Anglie'", "or"),
                         ("f1225", "Charter of the Forest 1225 (XII)", "or"),
                         ("e1297", "1297 inspeximus of the 1225 charter, English (Statutes p. 114)", "en"),
                         ("l1297", "the same, Latin", "or")):
            out.append(f"| {nm} | {sec['anchors'][k]:,} | {P[k][g]['w1']:,} ({g}) |")
        out.append("\nThe OCR lost the decorated first line of John's 1215 charter ('JOHANNES Dei gratia ... "
                   "abbatibus'), of the 1217 charter and the initial 'HENRICUS' of 1225; keytexts 2r and 3r restore "
                   "them (from McKechnie's 1215 text and by the one word). The first article of the Articles is "
                   "garbled. Page numbers are from the volume's table of the charters where legible.\n")
        out.append("| keytext | Hammer's line | first words here | Hammer's words | Hammer's letters | letters here in his "
                   "words | words here to reach his letters |")
        out.append("|---|---|---|---|---|---|---|")
        for k in KEYTEXTS:
            v = sec["keytexts"][k]
            out.append(f"| {k}: {KT_DESC[k]} | {v['line']} | {v['first_words']} | {v['hammer_words']} | "
                       f"{v['hammer_letters']} | {v['letters_in_hammer_words']} | {v['words_to_hammer_letters']} |")
        out.append("\nHammer's Latin came from Stubbs's expanded text (M8.40 matched it to within a few words); record "
                   "type writes 'nri' for 'nostri', so his word counts here cover 15-21% fewer letters and his letter "
                   "counts are reached 60-110 words later. His English 1225 (Swindler) has 4.2 letters a word in "
                   "runs 6 and 8 and 5.0 in run 9; the Statutes' translation has 4.0: a different translation (run "
                   "9's text is not this one even in style). None of Hammer's texts is this edition.\n")
    if ocr:
        out.append("\n### 2.3 OCR error (step 2)\n")
        out.append("Measured with `edition_drift`'s aligner (an *event* is a change of the word or letter offset "
                   "between aligned runs; *g* is the share of words in same-offset gaps whose initial differs). The "
                   "Wikisource copy is the same 1810 edition transcribed page by page; M8.35's extract keeps only "
                   "proofread or validated pages, so it is the 93 proofread pages of pdf pages 1-108 (the index also "
                   "has 20 problematic, 12 unproofread and 23 empty pages, not used); McKechnie expands the abbreviations, so those comparisons are aligned on "
                   "initials and give word events only.\n")
        out.append("| comparison | stream | words aligned | words in runs | word events per 100 (h1) | wrong initials "
                   "(g) | letter events per 100 |")
        out.append("|---|---|---|---|---|---|---|")
        nm = {"ws_en": "Wikisource copy, front matter and introduction",
              "ws_or": "Wikisource copy, charters of Henry I to the Articles (record type)",
              "mk_1217": "McKechnie's 1217 charter (from this volume, expanded; initials)",
              "mk_1215": "McKechnie's 1215 charter (Cotton MS, expanded; initials)",
              "ws_1297_en": "Wikisource 'Confirmation of the Charters Act 1297' (same translation, another edition)"}
        for k, n in nm.items():
            v = ocr[k]
            lt = f"{100 * v['letters']['r']:.2f}" if "letters" in v else "n/a"
            out.append(f"| {n} | {v['stream']} | {v['h1']['n']:,} | {100 * v['h1']['in_runs']:.0f}% | "
                       f"{100 * v['h1']['r']:.2f} | {100 * v['h1']['g']:.2f}% | {lt} |")
        sm = ocr["ws_en"]["h1"]["size_mix"]
        out.append(f"\nEvent sizes, English against Wikisource: {sm}; the larger ones are mostly material one copy "
                   f"has and the other lacks (footnotes, tables, show-through). The record-type comparison with "
                   f"Wikisource aligns poorly ({100 * ocr['ws_or']['h1']['in_runs']:.0f}% of words in runs: Wikisource "
                   f"writes the abbreviation marks as digits and symbols, e.g. 'Baronib1'), so for words the "
                   f"McKechnie 1217 rate is used where it is higher (rule below). Wrong initials in the record type "
                   f"(about 6% against McKechnie) are mostly misread abbreviations ('Pras' for 't[er]ras', 'thedibs' "
                   f"for 'heredibus').\n")
    out += ["\n### 2.4 Families, null, controls (steps 3-4)\n",
            "**Targets.** B1 (520 numbers, largest 2,906), B1 part 2 = `B1[206:]` (314), with `B1[207:]` (313) in the "
            "same family as a boundary check, and B3 (618, largest 975). B1 is also scanned as its 509 numbers <= "
            "1312, and B1 part 1 (`B1[:206]`) by the alphabet-walk detector.\n",
            "**Families (per cipher)**, as M8.40: four decipherment families at alpha = 0.01 / 4 each, and the "
            "construction-source family at 0.01:\n"]
    for f in A_FAMS + ("alpha",):
        out.append(f"- *{f}*: {FNAME[f]}.")
    out.append("\nThe statistics are M8.40's (imported from `beale/m840_stubbs.py`): `m6_keysearch.slide_scores` z over "
               "every start; M8.8's matcher (`newspapers.issue_scan`, refined with +-1 offset changes anywhere and "
               "+-10 at decade boundaries; rz = robust z among a scan's candidates); M8.38's protocol "
               "(`m838_h255.protocol_scores`, each decode's z against 100 shuffles of the cipher). The difference "
               "from M8.40 is that every family runs over two streams, which enlarges each family; the matcher runs "
               "on words (h1) and letters of each stream (hs is left to the h1 matcher, see Deviations).\n")
    out.append("**Null.** 300 shuffles per cipher through every cell of the slide, section, protocol and walk families "
               "(threshold: the larger of the empirical quantile and a Gumbel fit of the family maxima at 1 - alpha). "
               "Matcher: 8 shuffles per cipher and matcher cell; word cells of both streams pooled into one null, "
               "letter cells into another (M8.40's accepted pooling, extended to two streams); generalized Pareto "
               "tail above the 99th percentile, each candidate tested at (alpha/4)/K, K = the candidates of one "
               "scan of all four matcher cells, bootstrap upper 95%.\n")
    out.append("**Planted controls.** As M8.40: B2-like keys (English period plaintext, numbers weighted like the "
               "target's, Beale's numbering slips at the DoI rate), keyed at a random start of one stream, the stream "
               "re-noised at its measured rate (each unit lost with probability r/2, a spurious one inserted with "
               "probability r/2, misread with probability g). Found = a family reaches its threshold within 12 of the "
               "true start. Main arms: words and letters, each half on the English stream and half on the "
               "original-language stream. Natural controls with real OCR noise: keys numbered on the Wikisource "
               "copy's introduction (words and letters) and on McKechnie's 1217 text, scanned on this OCR.\n")
    if fz:
        R = fz["rates"]
        out.append(f"**Rates used** (rule fixed before any control ran): English words r = {100 * R['enw1']['r']:.2f} "
                   f"events per 100 words, g = {100 * R['enw1']['g']:.2f}% (against the Wikisource copy: an upper "
                   f"bound); English letters r = {100 * R['enL']['r']:.2f}, g = {100 * R['enL']['g']:.2f}%; "
                   f"original-language words r = {100 * R['orw1']['r']:.2f}, g = {100 * R['orw1']['g']:.2f}% (the "
                   f"larger of the Wikisource and McKechnie-1217 rates); letters r = {100 * R['orL']['r']:.2f}, "
                   f"g = {100 * R['orL']['g']:.2f}% (Wikisource); sensitivity arm at the OCR-only English word rate "
                   f"r = {100 * R['lo']['r']:.2f} (events of size 1-2).\n")
    out.append("**Decision rules.** A *crossing* is any family's best score at or above its frozen threshold. A "
               "crossing is not a find: it goes through `results/acceptance_rule.md` A1-A7 and is reported whatever "
               "happens. If no decipherment family crosses for a cipher, its H261 band is set by the weaker of the "
               "pooled word-count power and the pooled letter-count power; Hammer's texts by the protocol's mean "
               "power over keytexts x Methods I and III (and its 1225 keytexts 3, 3r, 6, 8, 9 separately); the "
               "walk family by the walk controls.\n")
    return out


def prereg_part(fz):
    if not fz:
        return ["\n## 3. Pre-registration\n", "Not yet frozen.\n"]
    out = ["\n## 3. Pre-registration\n",
           f"Written {fz['frozen_at']} from `data/derived/statutes_realm_v1/frozen.json`, from nulls and planted "
           f"controls only, before any score of B1, B1 part 2 or B3 against this volume, and committed before the "
           f"real pass (`M8.43: threshold and control power frozen before the real Statutes vol. I pass`).\n",
           "**Thresholds** (z for slides, sections, protocol and walks; rz for the matcher):\n",
           "| family | alpha | " + " | ".join(GNAME[g] for g in GROUPS) + " |", "|---|---|" + "---|" * len(GROUPS)]
    for f in A_FAMS + ("alpha",):
        cells = []
        for g in GROUPS:
            t = fz["thresholds"][g][f]
            if f != "matcher":
                cells.append(f"**{t['thr']:.2f}** (empirical {t['empirical']:.2f}, Gumbel {t['gumbel']:.2f}; "
                             f"null median {t['median']:.2f})")
            else:
                cells.append(f"**{t['by_cell']['enw1']:.2f}** words / **{t['by_cell']['enL']:.2f}** letters (GPD "
                             f"point {t['gpd']['words']['T_point']:.2f} / {t['gpd']['letters']['T_point']:.2f}; "
                             f"K = {t['K']:,})")
        a = fz["alpha_per_a_family"] if f != "alpha" else fz["alpha"]
        out.append(f"| {FNAME[f]} | {a:g} | " + " | ".join(cells) + " |")
    out.append("\nFor comparison, M8.40's thresholds on Stubbs (one stream, 185,000 words) were 5.67-5.90 (slides), "
               "5.73-8.32 (matcher), 5.14-5.41 (sections), 4.71-5.06 (protocol).\n")
    out.append("**Power** (share of planted keys found; by the pipeline, then by family: slide / matcher / section):\n")
    out.append("| control | " + " | ".join(GNAME[g] for g in GROUPS) + " |")
    out.append("|---|" + "---|" * len(GROUPS))
    for arm, nm in ARM_NAME.items():
        cells = []
        for g in GROUPS:
            P = fz["power"][g].get(arm)
            if not P or not P.get("n"):
                cells.append("n/a" + (f" ({P['note']})" if P and P.get("note") else ""))
            elif arm in ("word", "letter"):
                cells.append(f"**{_pc(P['any'])}** (n = {P['n']})")
            elif arm == "walk":
                cells.append(f"**{_pc(P['any'])}** (n = {P['n']}; median z {P['median_z']:.2f})")
            else:
                cells.append(f"**{_pc(P['any'])}** ({_pc(P['slide'])} / {_pc(P['matcher'])} / {_pc(P['sec'])}; "
                             f"n = {P['n']})")
        out.append(f"| {nm} | " + " | ".join(cells) + " |")
    out.append("| Hammer's protocol, mean (min) over keytexts x Methods I, III | " + " | ".join(
        f"**{_pc(fz['power'][g]['proto']['mean'])}** ({_pc(fz['power'][g]['proto']['min'])})" for g in GROUPS) + " |")
    out.append("| Hammer's protocol, his 1225 keytexts (3, 3r, 6, 8, 9) | " + " | ".join(
        f"**{_pc(fz['power'][g]['proto']['mean_1225'])}**" for g in GROUPS) + " |")
    out.append("| Hammer's protocol by keytext | " + " | ".join(
        ", ".join(f"{k} {_pc(v)}" for k, v in fz["power"][g]["proto"]["keytexts"].items()) for g in GROUPS) + " |")
    mf = []
    for g in GROUPS:
        for r in fz["power"][g].get("mfull", {}).get("rows", []):
            if r.get("full_zref_near") is not None and r.get("m_zref") is not None:
                mf.append(f"{g}: full {r['full_zref_near']:.2f} vs {r['m_zref']:.2f}")
    if mf:
        out.append(f"\nThe matcher's power uses the refinement of the candidates a full scan would refine near the "
                   f"true start; full scans of planted keys check it (refined z near the truth, full scan vs "
                   f"shortcut): {'; '.join(mf)}.\n")
    out.append("\n**Bands if no family crosses:**\n")
    out.append("| cipher | word-count keys | letter-count keys | H261 band | Hammer's keytexts (all; 1225) | alphabet walks |")
    out.append("|---|---|---|---|---|---|")
    for g in GROUPS:
        B = fz["bands_if_no_crossing"][g]
        out.append(f"| {GNAME[g]} | {_pc(B['word_key'])} | {_pc(B['letter_key'])} | {B['H261']} | "
                   f"{B['hammer_band']} ({_pc(B['hammer_protocol'])}); {B['hammer_1225_band']} "
                   f"({_pc(B['hammer_1225'])}) | {B['alpha_band']} ({_pc(B['alpha_walk'])}) |")
    return out


def result_part(fz, real):
    if not (fz and real):
        return []
    out = ["\n## 4. Result (the real pass)\n", f"Scored {real['scored_at']}, after the freeze commit.\n",
           "| cipher | family | best score | threshold | crosses | where |", "|---|---|---|---|---|---|"]
    for g in GROUPS:
        for f in A_FAMS + ("alpha",):
            b = real["groups"][g]["best"][f]
            where = b["cell"].replace("|", " ") + (f", start {b['start']}" if "start" in b else "")
            out.append(f"| {GSHORT[g]} | {f} | {b['z']:.2f} | {b['thr']:.2f} | {'**yes**' if b['crosses'] else 'no'} "
                       f"| {where} |")
    out.append("\nBest decodes (first 60 letters; triage tags where the stream is words):\n")
    for g in GROUPS:
        for f in ("slide", "sec", "alpha"):
            b = real["groups"][g]["best"][f]
            tags = {k: b[k] for k in ("decode_ioc", "cap_density", "index_like", "likely_artifact") if k in b}
            out.append(f"- {GSHORT[g]} {f} ({b['cell'].replace('|', ' ')}, z {b['z']:.2f}): `{b['decode'][:60]}` "
                       f"{tags if tags else ''}")
    return out


def bands_part(fz, real):
    if not (fz and real):
        return []
    out = ["\n## 5. Band per cipher\n",
           "| cipher | H261: Statutes vol. I as a key | word-count keys | letter-count keys | Hammer's protocol "
           "(all keytexts) | his 1225 keytexts | alphabet walk |", "|---|---|---|---|---|---|---|"]
    for g in GROUPS:
        B = fz["bands_if_no_crossing"][g]
        b = real["groups"][g]["best"]
        h = "crossing: see the acceptance-rule triage" if any(b[f]["crosses"] for f in A_FAMS) else \
            f"no key; **{B['H261']}**"
        p = "crossing" if b["proto"]["crosses"] else f"no key; **{B['hammer_band']}** ({_pc(B['hammer_protocol'])})"
        p25 = "crossing" if b["proto"]["crosses"] else f"**{B['hammer_1225_band']}** ({_pc(B['hammer_1225'])})"
        a = "crossing" if b["alpha"]["crosses"] else f"no walk; **{B['alpha_band']}** ({_pc(B['alpha_walk'])})"
        out.append(f"| {GNAME[g]} | {h} | {B['word_key_band']} ({_pc(B['word_key'])}: en {_pc(B['word_en'])}, or "
                   f"{_pc(B['word_or'])}) | {B['letter_key_band']} ({_pc(B['letter_key'])}: en {_pc(B['letter_en'])}, "
                   f"or {_pc(B['letter_or'])}) | {p} | {p25} | {a} |")
    out.append("\n**Coverage.** Text: *The Statutes of the Realm*, vol. I (1810), in the Internet Archive OCR of the "
               "1963 facsimile, rebuilt as an English stream and an original-language stream: every start, word "
               "counts with hyphenated words as one and as two words, letter counts, English and Latin quadgram "
               "models; nine keytexts under Hammer's protocol. Not covered: keys counted through both columns in "
               "page order (a mixed-language stream), keys counted with marginal notes, running heads or without "
               "footnotes, '&' not counted as a word, Latin- or French-plaintext keys beyond the power shown, and "
               "Hammer's own English texts (Swindler's translation).\n")
    return out


def tail_part():
    out = ["\n## 6. Deviations (from the brief and from M8.40; fixed before any null ran unless dated otherwise)\n",
           "- *M8.40's accepted deviations adopted from the start* (coordinator, work plan 2026-12-06): the "
           "OCR-tolerant matcher as a fourth decipherment family, run on letters as well as words; word cells "
           "pooled for the matcher's null; keys planted at the copy's own measured rate.",
           "- *Two streams instead of one book.* The OCR interleaves the columns by block (section 2.1), so every "
           "family runs over an English and an original-language stream rather than the OCR order. A key counted "
           "through both columns in page order is not covered.",
           "- *Matcher on words h1 and letters only.* The hs streams differ from h1 in 0.16% (English) and 0.02% "
           "(original) of words; a key counted with hyphenated words as two is, on the h1 stream, a key with one "
           "more offset event per hyphenated word, which the matcher tolerates. The hs plants are scored that way "
           "(matcher on the h1 stream, independent OCR noise). This saves a third of the matcher's null.",
           "- *Pooled matcher null across streams*: word cells of both streams share one null, letter cells another "
           "(M8.40 pooled h1 and hs of one book).",
           "- *'&' counted as a word* ('et'; 'and' in English). Record type uses '&' for 'et' throughout; a reader "
           "numbering words would count it.",
           "- *OCR error against Wikisource and McKechnie, not a second OCR copy.* There is no second scan; the "
           "Wikisource transcription of the same edition (pdf pages 1-108, read from M8.35's derived texts) and "
           "McKechnie's expanded 1217 text supply the rates. Against McKechnie the comparison is aligned on initials "
           "(whole words rarely match across the abbreviations); the brief's McKechnie 1215 comparison is reported "
           "but is another manuscript (Cotton) and is not used for the rates.",
           "- *Natural controls*: on the Wikisource introduction (English) and McKechnie's 1217 text (original "
           "stream) instead of M8.40's McKechnie 1215.",
           "- *Hammer's keytexts*: nine readings (section 2.2); the lost first line of John 1215 and the lost "
           "'HENRICUS' of 1225 are scored as OCR'd and restored.",
           "- *Natural controls' matcher scores* (2026-12-06, after the first freeze file was written, before it was "
           "committed and before any real score): the power table first showed the matcher as n/a for the natural "
           "arms because their rows stored the matcher score without naming the cell; the bookkeeping was fixed and "
           "the freeze file rewritten. No threshold, plant or main-arm power changed; the natural arms are not used "
           "for any band.",
           "- *Power sample sizes* smaller than M8.40's (60 + 60 word plants and 50 + 50 letter plants per cipher "
           "instead of 100 + 100) to fit two streams in the budget; the pooled main arms have 120 and 100 plants."]
    out += ["\n## 7. What would change the verdict\n",
            "- A second scan of the 1810 volume (or a completed Wikisource transcription): needed for A5 on any hit, "
            "and a cleaner copy would raise the power where the band is short of closed.",
            "- Swindler's English versions (Hammer's runs 6-12): his own English texts remain unheld.",
            "- A convention not tried here: both columns counted in page order, marginal notes or running heads "
            "counted, footnotes skipped, '&' not counted.",
            "- Latin- or French-plaintext keys: the power for them here is low (see the Latin arms)."]
    out += ["\n## Files\n",
            "- Code: `beale/m843_statutes.py`, `beale/m843_run.sh` (imports `beale/m840_stubbs.py`, `beale/m838_h255.py`, "
            "`beale/newspapers.py`, `beale/newspapers_scan.py`, `beale/edition_drift.py`).",
            "- Data: `data/derived/statutes_realm_v1/` (`texts/` with the two streams, line map and offsets, "
            "`sections.json`, `ocr.json`, `null_*.jsonl`, `mnull/`, `controls_*.jsonl`, `proto_ref.npz`, `frozen.json`, "
            "`real.json`, `run.log`).",
            "- Rebuild: `.venv/bin/python -I beale/m843_statutes.py texts`, `sections`, `ocr`; `beale/m843_run.sh` "
            "(nulls, matcher null, controls; NUMBA_NUM_THREADS=2, two processes); `freeze`; commit; `score`; `report`."]
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "texts":
        cmd_texts()
    elif cmd == "sections":
        cmd_sections()
    elif cmd == "ocr":
        cmd_ocr()
    elif cmd == "null":
        cmd_null(sys.argv[2].split(","))
    elif cmd == "mnull":
        cmd_mnull()
    elif cmd == "controls":
        cmd_controls(sys.argv[2].split(","))
    elif cmd == "freeze":
        cmd_freeze()
    elif cmd == "score":
        cmd_score()
    elif cmd == "report":
        write_report()
    else:
        raise SystemExit(__doc__)
