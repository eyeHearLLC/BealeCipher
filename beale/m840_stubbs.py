"""M8.40, ledger H258: Stubbs's *Select Charters* (9th ed., rev. H. W. C. Davis, Oxford 1913) as a key.  us-english: ok

Two copies (catalog S68, both verified in data/raw/hammer_magna_carta.fetched.tsv; untrusted input, so every
process that reads them runs with `python -I`):
  row2  data/raw/hammer_magna_carta/row2/selectchartersot00stubuoft_djvu.txt   (Internet Archive, 1921 reprint)
  row4  data/raw/hammer_magna_carta/row4/stubbs_select_charters_1913_djvu.txt (Internet Archive, 1913 printing)

Steps (all writes under data/derived/stubbs_select_charters/ and results/stubbs_select_charters.{md,json}):
  texts     clean each copy (running heads off, line-end hyphens joined), page map from the running heads
  sections  find Hammer's three Stubbs sections (pp. 284, 292, 350), check the pages and his word and letter
            counts (Table 1), and fix the keytexts of his protocol
  ocr       word and letter error of each copy against the clean McKechnie Latin texts of the 1215 and 1217
            charters (M8.38's held copies), and copy against copy over the whole book
  calib     nulls (shuffled ciphers) and planted controls -> thresholds and power (resumable, run.log)
  freeze    frozen.json + the report's pre-registration (then commit, before any real score)
  score     the real pass: B1, B1 part 2 (B1[206:], and B1[207:]), B3 on the primary copy; the second copy as A5
  report    results/stubbs_select_charters.{md,json}

    .venv/bin/python -I beale/m840_stubbs.py texts|sections|ocr|calib|freeze|score|report
(`-I` with a script path: the module adds the repository root to sys.path itself; NUMBA_NUM_THREADS=2.)
`touch data/derived/stubbs_select_charters/STOP` stops calib after the current unit.
"""
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

OUT = ROOT / "data/derived/stubbs_select_charters"
TEXTS = OUT / "texts"
LOG = OUT / "run.log"
STOP = OUT / "STOP"
RES_MD = ROOT / "results/stubbs_select_charters.md"
RES_JSON = ROOT / "results/stubbs_select_charters.json"
FROZEN = OUT / "frozen.json"
RAW = {"row2": ROOT / "data/raw/hammer_magna_carta/row2/selectchartersot00stubuoft_djvu.txt",
       "row4": ROOT / "data/raw/hammer_magna_carta/row4/stubbs_select_charters_1913_djvu.txt"}
H838 = ROOT / "data/derived/hammer_replication"          # M8.38's derived files: read only
ALPHA = 0.01


def now():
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
_HEAD_START = re.compile(r"^(\d{1,3})\s+[A-Za-z]")
_HEAD_END = re.compile(r"[A-Za-z][^0-9]*\s(\d{1,3})$")


def running_heads(lines):
    """Running heads: a short line standing alone between blank lines, with a page number at its start
    (even pages: '292  John  PART') or end (odd pages: 'Magna  Carta  293', 'v  Articles  of  the  Barons  285').
    -> [(line index, printed page number, text)]."""
    out = []
    for i, ln in enumerate(lines):
        s = ln.strip()
        if not s or len(s) > 70:
            continue
        if not (i > 0 and not lines[i - 1].strip() and i + 1 < len(lines) and not lines[i + 1].strip()):
            continue
        m = _HEAD_START.match(s) or _HEAD_END.search(s)
        if m:
            out.append((i, int(m.group(1)), s))
    return out


def page_chain(heads):
    """The longest chain of heads whose page numbers increase by 1-4 at each step (drops the contents
    page entries and misread numbers). -> [(line, page)]."""
    n = len(heads)
    best = [1] * n
    prev = [-1] * n
    for j in range(n):
        for i in range(max(0, j - 12), j):
            if 1 <= heads[j][1] - heads[i][1] <= 4 and best[i] + 1 > best[j]:
                best[j], prev[j] = best[i] + 1, i
    j = int(np.argmax(best))
    ch = []
    while j >= 0:
        ch.append((heads[j][0], heads[j][1]))
        j = prev[j]
    return ch[::-1]


def build_text(raw):
    """djvu text -> (clean text, line map). Running-head lines are dropped (a reader counting words does not count
    them); a hyphen at the end of a line followed by a lower-case letter is joined ('archiepisco- / pis'); every
    other line break becomes a space. Returns the clean text and, for each kept line, its char offset."""
    lines = raw.split("\n")
    drop = {i for i, _, _ in running_heads(lines)}
    kept, starts, pos = [], {}, 0
    for i, ln in enumerate(lines):
        if i in drop:
            continue
        starts[i] = pos
        kept.append(ln.rstrip())
        pos += len(kept[-1]) + 1
    joined = "\n".join(kept)
    # join line-end hyphens; keep offsets roughly (the join only removes characters)
    out = re.sub(r"([A-Za-z])-[ \t]*\n[ \t]*(?=[a-z])", r"\1", joined)
    out = re.sub(r"\s*\n\s*", " ", out)
    out = re.sub(r"[ \t]{2,}", " ", out)
    return out, sorted(drop)


def read_raw(copy):
    return RAW[copy].read_text(encoding="utf-8", errors="replace")


def cmd_texts():
    info = {}
    for copy in RAW:
        raw = read_raw(copy)
        lines = raw.split("\n")
        heads = running_heads(lines)
        chain = page_chain(heads)
        text, dropped = build_text(raw)
        (TEXTS / f"{copy}.txt").parent.mkdir(parents=True, exist_ok=True)
        (TEXTS / f"{copy}.txt").write_text(text)
        from beale.letter_scan import letter_stream
        from beale.m6_keysearch import tokenize
        info[copy] = {"bytes": RAW[copy].stat().st_size, "lines": len(lines), "running_heads_dropped": len(dropped),
                      "page_chain": len(chain), "first_page": chain[0][1], "last_page": chain[-1][1],
                      "words_h1": len(tokenize(text)), "words_hs": len(tokenize(text, True)),
                      "letters": int(len(letter_stream(text)))}
        jdump({"heads": heads, "chain": chain}, TEXTS / f"{copy}.heads.json")
        log(f"texts {copy}: {info[copy]}")
    jdump(info, TEXTS / "texts.json")
    return info


def load_text(copy):
    return (TEXTS / f"{copy}.txt").read_text()


def page_of_line(copy, line):
    """Printed page of a raw line, from the page chain. djvu puts each running head at the top of its page, so a
    line belongs to the page of the last head above it; where the chain has a gap (a head missing or misread),
    the page is interpolated linearly in line number between the heads on either side."""
    ch = jload(TEXTS / f"{copy}.heads.json")["chain"]
    above = [(ln, p) for ln, p in ch if ln <= line]
    below = [(ln, p) for ln, p in ch if ln > line]
    if above and below:
        (l0, p0), (l1, p1) = above[-1], below[0]
        return int(p0 + np.floor((line - l0) / (l1 - l0) * (p1 - p0)))
    if below:
        return below[0][1] - 1
    return above[-1][1] if above else None


# =============================================================================== sections
def _find(t, pat, start=0, flags=re.I):
    m = re.compile(pat, flags).search(t, start)
    if not m:
        raise ValueError(f"not found: {pat}")
    return m.start(), m.end()


def section_offsets(copy):
    """Char offsets (clean text) of the Magna Carta documents in Stubbs."""
    t = load_text(copy)
    o = {}
    o["art_ista"], _ = _find(t, r"Ista sunt Capitula quae Barones")
    o["art_post"], _ = _find(t, r"1\.\s*Post decessum antecessorum", o["art_ista"])
    o["mc_head"], _ = _find(t, r"A\.\s?D[.,]\s?1215[.,]?\s+GREAT CHARTER OF LIBERTIES", o["art_ista"])
    o["art_end"] = o["mc_head"]
    o["jc_start"], _ = _find(t, r"JOHANNES Dei gratia rex Angliae", o["mc_head"])
    o["jc_end"], _ = _find(t, r"A\.\s?D[.,]\s?1215[.,]?\s+ORDER FOR INQUIRY", o["jc_start"])
    o["h1216_head"], _ = _find(t, r"A\.\s?D[.,]\s?1216[.,]?\s+FIRST CHARTER OF HEN\w+\s+III", o["jc_end"])
    o["h1216_start"], _ = _find(t, r"HENRICUS Dei gratia", o["h1216_head"])
    o["h1217_head"], _ = _find(t, r"A\.\s?D[.,]\s?1217[.,]?\s+SECOND CHARTER OF HEN\w+\s+III", o["h1216_start"])
    o["h1217_start"], _ = _find(t, r"HENRICUS Dei gratia", o["h1217_head"])
    _, o["h1217_pre_end"] = _find(t, r"emendationem regni nostri", o["h1217_start"])
    o["h1225_head"], _ = _find(t, r"A\.\s?D[.,]\s?1225[.,]?\s+THIRD CHARTER OF HEN\w+\s+III", o["h1217_start"])
    o["h1225_start"], _ = _find(t, r"HE\w+\s+Dei gratia\s*\.\s*\.\s*\.", o["h1225_head"])
    _, o["h1225_pre_end"] = _find(t, r"Angliae\s*\.?\s*in perpetuum\s*\.", o["h1225_start"])
    _, o["h1225_end"] = _find(t, r"anno regni nostri nono\.", o["h1225_start"])
    return o


def raw_line_of(copy, pat, after_pat=None):
    """Raw (djvu) line index of the first match of `pat` (words separated by any whitespace), optionally after
    the first match of `after_pat`."""
    raw = read_raw(copy)
    flex = lambda p: re.compile(r"\s+".join(p.split(" ")), re.I)  # noqa: E731
    s0 = flex(after_pat).search(raw).start() if after_pat else 0
    m = flex(pat).search(raw, s0)
    return raw[:m.start()].count("\n") if m else None


def pages_of_sections(copy):
    """Printed pages of the headings and of the Latin openings, read from the running heads."""
    P = {}
    for key, pat, after in (
            ("Articles of the Barons: heading", "1215. ARTICLES OF THE BARONS", None),
            ("Articles of the Barons: Latin 'Ista sunt Capitula'", "Ista sunt Capitula", None),
            ("Great Charter 1215: heading", "GREAT CHARTER OF LIBERTIES", "Ista sunt Capitula"),
            ("Great Charter 1215: Latin 'JOHANNES Dei gratia'", "JOHANNES Dei gratia", "Ista sunt Capitula"),
            ("Third Charter of Henry III 1225: heading", "1225. THIRD CHARTER OF HEN", None),
            ("Third Charter of Henry III 1225: Latin 'HENRICUS Dei gratia'", "1225. HENRICUS Dei gratia", None)):
        ln = raw_line_of(copy, pat, after)
        P[key] = {"raw_line": ln, "page": page_of_line(copy, ln) if ln is not None else None}
    return P


# Hammer's Table 1, Stubbs rows (data/derived/hammer_replication/hammer_printed.json, p. 16)
HAMMER_STUBBS = {2: ("Stubbs, p. 292", 363, 2337, "Preamble and Text"),
                 3: ("Stubbs, p. 350", 284, 1725, "Preamble and Text"),
                 4: ("Stubbs, p. 284", 344, 1990, "Preamble Omitted")}


def mckechnie_texts():
    """Clean Latin texts held by M8.38 (read only): L1215 (McKechnie's text of John's charter, PG 65363),
    L1217 (McKechnie App. VII), and the Articles of the Barons from McKechnie App. V (cut here)."""
    V = json.loads((H838 / "texts/versions.json").read_text())
    mk = (H838 / "texts/pg65363.txt").read_text().splitlines()
    s = next(i for i, ln in enumerate(mk) if ln.startswith("_Ista sunt Capitula que Barones"))
    e = next(i for i in range(s, len(mk)) if "VI. WRITS SUPPLEMENTARY" in mk[i])
    art = []
    skip = False
    for ln in mk[s:e]:
        if ln.startswith("Footnote"):
            skip = True
        elif ln.strip() == "-----":
            skip = not skip if skip else True
            continue
        if not skip:
            art.append(ln)
    art = re.sub(r"\[\d+\]", " ", " ".join(art)).replace("_", " ")
    return {"L1215": V["L1215"]["text"], "L1215_ch1": V["L1215"]["ch1_char"], "L1217": V["L1217"]["text"],
            "L1217_ch1": V["L1217"]["ch1_char"], "ART": art}


def keytexts_of(copy):
    """Hammer's three Stubbs keytexts from this copy, each in the readings the page allows:
      2   John 1215 at p. 292, preamble and text, from 'JOHANNES Dei gratia', first 363 words
      4a  Articles of the Barons (p. 284), from 'Ista sunt Capitula', first 344 words
      4b  the same with the heading sentence omitted, from '1. Post decessum', first 344 words
      3a  Henry 1225 (p. 350) as Hammer's letter count implies he keyed it: Stubbs prints only the changed opening
          and refers to the 1217 charter ('as in M. C. 1217'), which itself refers back to 1216 and 1215; the
          reconstruction fills the elided preamble from Stubbs's 1217 charter and the articles from McKechnie's
          full 1217 text; first 284 words
      3b  Henry 1225 exactly as printed on pp. 350-351 (abbreviated, with the witness list), first 284 words"""
    from beale.m6_keysearch import tokenize
    t = load_text(copy)
    o = section_offsets(copy)
    mk = mckechnie_texts()
    pre17 = t[o["h1217_start"]:o["h1217_pre_end"]]
    tail25 = t[o["h1225_start"]:o["h1225_pre_end"]]
    m = re.search(r"\)\s*;?\s*(spontanea.*)$", tail25, re.S)
    pre25 = pre17 + ", " + m.group(1)
    rec = pre25 + " " + mk["L1217"][mk["L1217_ch1"]:]
    srcs = {"2": (t[o["jc_start"]:o["jc_end"]], 363, 2337),
            "4a": (t[o["art_ista"]:o["art_end"]], 344, 1990),
            "4b": (t[o["art_post"]:o["art_end"]], 344, 1990),
            "3a": (rec, 284, 1725),
            "3b": (t[o["h1225_start"]:o["h1225_end"]], 284, 1725)}
    out = {}
    for k, (txt, nw, nl) in srcs.items():
        w = tokenize(txt)
        cut = w[:nw]
        letters = [len(re.sub(r"[^A-Za-z]", "", x)) for x in w]
        cum = np.cumsum(letters)
        n_at = int(np.searchsorted(cum, nl) + 1)   # words this copy needs to reach Hammer's letter count
        out[k] = {"line": int(k[0]), "hammer_words": nw, "hammer_letters": nl, "words_available": len(w),
                  "letters_in_hammer_words": int(sum(letters[:nw])), "words_to_hammer_letters": n_at,
                  "word_offset_at_hammer_letters": n_at - nw, "first_words": " ".join(cut[:8]),
                  "last_words": " ".join(cut[-6:]), "words": cut}
    return out


def cmd_sections():
    res = {}
    for copy in RAW:
        o = section_offsets(copy)
        kt = keytexts_of(copy)
        res[copy] = {"offsets": o, "pages": pages_of_sections(copy),
                     "keytexts": {k: {kk: vv for kk, vv in v.items() if kk != "words"} for k, v in kt.items()}}
        for k, v in res[copy]["keytexts"].items():
            log(f"sections {copy} {k}: letters in Hammer's {v['hammer_words']} words {v['letters_in_hammer_words']} "
                f"(Hammer {v['hammer_letters']}); words to his letter count {v['words_to_hammer_letters']}")
        for k, v in res[copy]["pages"].items():
            log(f"sections {copy} {k}: page {v['page']}")
    jdump(res, OUT / "sections.json")
    return res


# =============================================================================== OCR error
def _rates(summ):
    """edition_drift.drift_stats summary -> per-word event rate r and wrong-initial rate g."""
    n = summ["n_body_words"]
    return {"n": int(n), "events": int(summ["n_events"]), "r": summ["n_events"] / n,
            "g": summ["first_letter_differs_same_offset_gaps"], "g_all": summ["first_letter_differs"],
            "in_runs": summ["share_words_in_runs"], "size_mix": summ["size_mix"]}


def letter_align(text_a, text_b):
    """Letter streams of two texts aligned with edition_drift's monotone aligner -> rates per letter."""
    from beale import edition_drift as ED
    from beale.letter_scan import letter_stream
    La, Lb = letter_stream(text_a), letter_stream(text_b)
    ma = ED.align_ids(La, Lb)
    st, _ = ED.drift_stats(ma, La, Lb)
    return _rates(st), len(La), len(Lb)


def cmd_ocr():
    """Word and letter error. (i) each copy's 1215 charter and Articles of the Barons against McKechnie's Latin
    texts (another edition of the same documents: spelling e for ae, punctuation, notes; so this is OCR error plus
    edition drift); (ii) copy against copy over the whole book (the same edition, two independent scans and OCR
    runs: the sum of both copies' OCR error, no edition drift)."""
    from beale import edition_drift as ED
    mk = mckechnie_texts()
    res = {"charters": {}, "copies": {}}
    for copy in RAW:
        t = load_text(copy)
        o = section_offsets(copy)
        for name, a, b in (("1215 charter", t[o["jc_start"]:o["jc_end"]], mk["L1215"]),
                           ("Articles of the Barons", t[o["art_ista"]:o["art_end"]], mk["ART"])):
            summ, _ = ED.align_pair(a, b)
            lr, na, nb = letter_align(a, b)
            res["charters"][f"{copy}|{name}"] = {"h1": _rates(summ["h1"]), "hs": _rates(summ["hs"]),
                                                 "letters": lr, "words_stubbs": summ["h1"]["n_words_a"],
                                                 "words_mckechnie": summ["h1"]["n_words_b"]}
            log(f"ocr {copy} {name}: words r {res['charters'][f'{copy}|{name}']['h1']['r']:.4f} g "
                f"{res['charters'][f'{copy}|{name}']['h1']['g']:.4f}; letters r {lr['r']:.4f}")
    ta, tb = load_text("row2"), load_text("row4")
    t0 = time.time()
    summ, _ = ED.align_pair(ta, tb)
    res["copies"]["h1"], res["copies"]["hs"] = _rates(summ["h1"]), _rates(summ["hs"])
    log(f"ocr copies words h1 r {res['copies']['h1']['r']:.4f} g {res['copies']['h1']['g']:.4f} "
        f"({time.time() - t0:.0f}s)")
    t0 = time.time()
    lr, na, nb = letter_align(ta, tb)
    res["copies"]["letters"] = lr
    log(f"ocr copies letters r {lr['r']:.4f} g {lr['g']:.4f} ({time.time() - t0:.0f}s)")
    # pooled over the two charters, per copy
    res["pooled"] = {}
    for copy in RAW:
        for conv in ("h1", "hs", "letters"):
            rows = [v[conv] for k, v in res["charters"].items() if k.startswith(copy)]
            n = sum(r["n"] for r in rows)
            res["pooled"][f"{copy}|{conv}"] = {
                "n": n, "events": sum(r["events"] for r in rows), "r": sum(r["events"] for r in rows) / n,
                "g": sum(r["g"] * r["n"] for r in rows) / n}
    jdump(res, OUT / "ocr.json")
    return res


# =============================================================================== design constants
# Fixed 2026-12-06 before any null or control was run (see the report's "Design" and "Pre-registration").
PRIMARY = "row4"          # the copy with the lower word error against McKechnie (ocr.json: 0.53% vs 0.69%)
SECOND = "row2"           # acceptance rule A5
GROUPS = {                # per cipher: quad targets (whole-book word and letter scans), alpha targets (word scans)
    "B3": {"quad": ["B3"], "alpha": ["B3"], "proto": ["B3"]},
    "B1p2": {"quad": ["B1p2", "B1p2_207"], "alpha": ["B1p2", "B1p2_207"], "proto": ["B1p2", "B1p2_207"]},
    "B1": {"quad": ["B1", "B1_in_key"], "alpha": ["B1_part1"], "proto": ["B1"]},
}
STREAMS = ("w1", "ws", "L")   # word initials (hyphenated = 1 word), (hyphenated = 2 words), letters
MODELS = ("en", "la")
A_FAMS = ("slide", "matcher", "sec", "proto")   # decipherment families per cipher, each at ALPHA / 4
N_NULL = 300                  # shuffles for the family maxima (slide, sec, proto, alpha)
N_MNULL = 8                   # shuffles per target and stream for the matcher's candidate null (~3,000 candidates each)
MATCH_T = ("B3", "B1p2", "B1")   # matcher targets (one per cipher)
MATCH_ST = ("w1", "ws", "L")   # letters added 2026-12-06 before the freeze (see Deviations)
N_REF = 100                   # shuffles per protocol cell for its z reference (as M8.38)
WIN = 12                      # a planted key counts as found at the best start within this of the true start
KEYTEXTS = ("2", "4a", "4b", "3a", "3b")
SEED = 840


def seed_of(*parts):
    import zlib
    return zlib.crc32(":".join(str(p) for p in parts).encode())


def all_targets():
    from beale.m838_hammer import targets
    T = targets()
    b1 = T["B1"]
    T["B1_in_key"] = b1[b1 <= 1312]
    T["B1_part1"] = b1[:206]
    return T


_P4 = {}


def p4(code):
    if code not in _P4:
        from beale.m838_h255 import p4 as P
        _P4[code] = P(code)
    return _P4[code]


_ST = {}


def streams(copy):
    """{w1, ws, L}: int64 arrays of the clean text of a copy."""
    if copy not in _ST:
        from beale.letter_scan import letter_stream
        from beale.m6_keysearch import word_initials
        t = load_text(copy)
        _ST[copy] = {"w1": np.ascontiguousarray(word_initials(t), np.int64),
                     "ws": np.ascontiguousarray(word_initials(t, True), np.int64),
                     "L": np.ascontiguousarray(letter_stream(t), np.int64)}
    return _ST[copy]


def section_ranges(copy):
    """Start ranges (0-based, per stream) of the Magna Carta family: S1 = the Articles of the Barons and John's
    charter with Stubbs's introduction to it (pp. 285-302), S2 = Henry III's reissues 1216, 1217, 1225 with the
    Charter of the Forest and writs between them (pp. 336-351)."""
    from beale.letter_scan import letter_stream
    from beale.m6_keysearch import tokenize
    t = load_text(copy)
    o = section_offsets(copy)
    out = {}
    for name, f in (("w1", lambda x: len(tokenize(x))), ("ws", lambda x: len(tokenize(x, True))),
                    ("L", lambda x: len(letter_stream(x)))):
        out[name] = [(f(t[:o["art_ista"]]), f(t[:o["jc_end"]])), (f(t[:o["h1216_start"]]), f(t[:o["h1225_end"]]))]
    return out


def sec_mask(n_starts, ranges):
    m = np.zeros(n_starts, bool)
    for a, b in ranges:
        m[max(0, a):min(n_starts, b)] = True
    return m


def protocol_setup(copy):
    """Hammer's protocol keytexts from this copy -> (keytexts list for m838_h255's scorers, cells)."""
    from beale import m838_stats as M
    kt = keytexts_of(copy)
    keytexts = [{"id": k, "language": "la", "streams": M.key_streams(kt[k]["words"])} for k in KEYTEXTS]
    cl = [(i, m, lag, md) for i in range(len(keytexts)) for m, lags in M.METHOD_LAGS.items() for lag in lags
          for md in MODELS]
    return keytexts, cl


def protocol_ref(copy, T):
    """mu, sd of each protocol cell over N_REF shuffles of each target (as M8.38). Cached."""
    f = OUT / f"proto_ref_{copy}.npz"
    if f.exists():
        z = dict(np.load(f))
        return {k[:-3]: (z[k], z[k[:-3] + "_sd"]) for k in z if k.endswith("_mu")}
    from beale.m838_h255 import protocol_scores
    keytexts, cl = protocol_setup(copy)
    out = {}
    for g in GROUPS.values():
        for t in g["proto"]:
            rng = np.random.default_rng(seed_of("ref", copy, t))
            R = protocol_scores(np.array([rng.permutation(T[t]) for _ in range(N_REF)]), keytexts, cl)
            out[t] = (np.nanmean(R, 0), np.nanstd(R, 0) + 1e-9)
    np.savez_compressed(f, **{f"{t}_mu": v[0] for t, v in out.items()}, **{f"{t}_sd": v[1] for t, v in out.items()})
    return out


# =============================================================================== one scan of a set of sequences
def scan_group(copy, group, seqs, ranges, keytexts, cl, ref):
    """Every cell of one cipher group on one copy. seqs: {target: int array} (real or shuffled).
    -> {"whole": {cell: z}, "sec": {cell: z}, "proto": {target: max z}, "best": {cell: start}, maxima}."""
    from beale.alpha_keysearch import alpha_scan
    from beale.m6_keysearch import slide_scores
    from beale.m838_h255 import protocol_scores
    S = streams(copy)
    G = GROUPS[group]
    whole, sec, best, sec_best = {}, {}, {}, {}
    for t in G["quad"]:
        c = np.ascontiguousarray(seqs[t], np.int64)
        for st in STREAMS:
            for md in MODELS:
                sc = slide_scores(S[st], c, p4(md))
                mu, sd = float(sc.mean()), float(sc.std()) + 1e-12
                b = int(np.argmax(sc))
                name = f"quad|{t}|{st}|{md}"
                whole[name], best[name] = (float(sc[b]) - mu) / sd, b + 1
                m = sec_mask(len(sc), ranges[st])
                if m.any():
                    bs = int(np.flatnonzero(m)[np.argmax(sc[m])])
                    sec[name], sec_best[name] = (float(sc[bs]) - mu) / sd, bs + 1
    for t in G["alpha"]:
        c = np.ascontiguousarray(seqs[t], np.int64)
        for st in ("w1", "ws"):
            r = alpha_scan(S[st], c)
            if r is not None:
                name = f"alpha|{t}|{st}"
                whole[name], best[name] = float(r["z"]), int(r["start"])
    proto, proto_best = {}, {}
    for t in G["proto"]:
        z = (protocol_scores(np.asarray(seqs[t], np.int64)[None, :], keytexts, cl)[0] - ref[t][0]) / ref[t][1]
        j = int(np.nanargmax(z))
        proto[t], proto_best[t] = float(z[j]), list(cl[j])
    q = [v for k, v in whole.items() if k.startswith("quad|")]
    a = [v for k, v in whole.items() if k.startswith("alpha|")]
    return {"whole": whole, "sec": sec, "proto": proto, "best": best, "sec_best": sec_best, "proto_best": proto_best,
            "max_whole": max(q), "max_alpha": max(a) if a else None, "max_sec": max(sec.values()),
            "max_proto": max(proto.values())}


def null_seqs(group, T, rng):
    """Shuffles for one null draw. Variants of one cipher share their shuffle, as the real variants share their
    numbers: B1[207:] is the B1[206:] shuffle with B1[206] removed; B1-in-key is the B1 shuffle filtered."""
    out = {}
    if group == "B3":
        out["B3"] = rng.permutation(T["B3"])
    elif group == "B1p2":
        p = rng.permutation(T["B1p2"])
        drop = int(np.flatnonzero(p == T["B1p2"][0])[0])
        out["B1p2"], out["B1p2_207"] = p, np.delete(p, drop)
    else:
        p = rng.permutation(T["B1"])
        out["B1"], out["B1_in_key"] = p, p[p <= 1312]
        out["B1_part1"] = rng.permutation(T["B1_part1"])
    return out


def jl(p):
    out = []
    if Path(p).exists():
        for ln in Path(p).read_text().splitlines():
            try:
                out.append(json.loads(ln))
            except ValueError:
                pass
    return out


def cmd_null(groups):
    """N_NULL shuffles per cipher group on the primary copy (resumable: null_<group>.jsonl)."""
    T = all_targets()
    ranges = section_ranges(PRIMARY)
    keytexts, cl = protocol_setup(PRIMARY)
    ref = protocol_ref(PRIMARY, T)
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
            rng = np.random.default_rng(seed_of("null", g, k))
            r = scan_group(PRIMARY, g, null_seqs(g, T, rng), ranges, keytexts, cl, ref)
            r = {"k": k, **{x: r[x] for x in ("whole", "sec", "proto", "max_whole", "max_alpha", "max_sec", "max_proto")}}
            with open(f, "a") as fo:
                fo.write(json.dumps(r) + "\n")
            if k % 10 == 0:
                log(f"null {g} {k}: max whole {r['max_whole']:.2f} sec {r['max_sec']:.2f} proto "
                    f"{r['max_proto']:.2f} ({time.time() - t0:.0f}s)")
    log(f"null {','.join(groups)}: done")


# =============================================================================== planted controls
def stream_noise(S, r, g, rng):
    """OCR-like noise on a unit stream (words or letters): each unit is lost with probability r/2, a spurious
    unit follows it with probability r/2, and it is misread with probability g (a unit drawn from the stream).
    -> (noisy stream, position of each true unit in it)."""
    n = len(S)
    x = S.copy()
    gm = rng.random(n) < g
    x[gm] = rng.choice(S, int(gm.sum()))
    drop = rng.random(n) < r / 2
    ins = rng.random(n) < r / 2
    reps = (~drop).astype(np.int64) + ins.astype(np.int64)
    out = np.repeat(x, reps)
    pos = np.concatenate([[0], np.cumsum(reps)[:-1]])
    extra = np.flatnonzero(ins)
    if len(extra):
        out[pos[extra] + (~drop[extra]).astype(np.int64)] = rng.choice(S, len(extra))
    return np.ascontiguousarray(out, np.int64), pos


_PL = {}


def draw_plain(n, rng, language="en"):
    from beale.letter_scan import ENGLISH_MIN, _quad_mean, letter_stream
    if language not in _PL:
        if language == "en":
            txt = "".join((ROOT / f"data/corpus/gutenberg/{x}").read_text(errors="ignore")
                          for x in ("pg1342.txt", "pg2701.txt"))
            _PL[language] = letter_stream(txt)
        else:
            from beale.other_languages import lang
            _PL[language] = np.asarray(lang("la").test, np.int64)
    PL = _PL[language]
    while True:
        b = int(rng.integers(0, len(PL) - n))
        if language != "en" or _quad_mean(PL[b:b + n]) >= ENGLISH_MIN:
            return PL[b:b + n]


def plant(Wkey, p0, shape_t, rng, slips=True, language="en"):
    """A B2-like key on Wkey from p0: Beale's numbering with his slips (drift_refine.slipped_numbering at the DoI
    rate), numbers weighted like the target's, plaintext from the period corpus."""
    from beale import drift_refine as D
    nmax, n = int(shape_t.max()), len(shape_t)
    nums, words, _ = D.slipped_numbering(nmax, D.DOI_SLIP_RATE if slips else 0.0, rng)
    return D.encode(draw_plain(n, rng, language), Wkey[p0:], nums, words, D.number_weights(shape_t, nmax), rng), \
        int(words.max())


def walk(Wkey, p0, shape_t, rng, a=0.15, s=0.12):
    """A fabricated alphabet walk keyed on Wkey from p0 (B1 part 1's fitted walk: next letter w.p. a, same letter
    w.p. s, else a letter drawn from the key's initials); each letter -> a number whose word starts with it,
    weighted like the target's numbers."""
    from beale import drift_refine as D
    nmax, n = int(shape_t.max()), len(shape_t)
    key = Wkey[p0:p0 + nmax]
    wts = D.number_weights(shape_t, nmax)
    nums = np.arange(1, nmax + 1)
    w_all = wts[np.minimum((nums - 1) // 25, len(wts) - 1)]
    by = {L: np.flatnonzero(key == L) for L in range(26)}
    out = []
    cur = int(rng.choice(key))
    for _ in range(n):
        u = rng.random()
        if u < a:
            cur = cur + 1 if cur < 25 and len(by[cur + 1]) else int(rng.choice(key))
        elif u >= a + s:
            cur = int(rng.choice(key))
        idx = by[cur]
        pw = w_all[idx] / w_all[idx].sum()
        out.append(int(nums[rng.choice(idx, p=pw)]))
    return np.array(out, np.int64)


def z_near(sc, s_true, win=WIN):
    mu, sd = float(sc.mean()), float(sc.std()) + 1e-12
    lo, hi = max(0, s_true - win), min(len(sc) - 1, s_true + win)
    if lo > hi:
        return None, None
    b = lo + int(np.argmax(sc[lo:hi + 1]))
    return round((float(sc[b]) - mu) / sd, 3), b


def natural_maps(copy):
    """McKechnie L1215 -> this copy: for each McKechnie word (h1) and letter, the matched book position (or -1)."""
    from beale import edition_drift as ED
    from beale.letter_scan import letter_stream
    from beale.m6_keysearch import tokenize, word_initials
    t = load_text(copy)
    o = section_offsets(copy)
    mk = mckechnie_texts()["L1215"]
    sec = t[o["jc_start"]:o["jc_end"]]
    ta, tb = tokenize(sec), tokenize(mk)
    A, B = ED.to_ids(ED.match_keys(ta), ED.match_keys(tb))
    ma = ED.align_ids(B, A)                                  # McKechnie word -> section word
    w_off = len(tokenize(t[:o["jc_start"]]))
    La, Lb = letter_stream(sec), letter_stream(mk)
    mal = ED.align_ids(Lb, La)
    l_off = len(letter_stream(t[:o["jc_start"]]))
    return {"Wmk": np.ascontiguousarray(word_initials(mk), np.int64), "Lmk": np.ascontiguousarray(Lb, np.int64),
            "w_map": np.where(ma >= 0, ma + w_off, -1), "l_map": np.where(mal >= 0, mal + l_off, -1)}


ARMS = {  # arm: (trials per target, stream, noise, slips, language, family)
    "word": (100, "w1", True, True, "en", "whole"),
    "letter": (100, "L", True, True, "en", "whole"),
    "word_hs": (30, "ws", True, True, "en", "whole"),
    "word_hi": (50, "w1", True, True, "en", "whole"),
    "latin_word": (30, "w1", True, True, "la", "whole"),
    "latin_letter": (30, "L", True, True, "la", "whole"),
    "noslip_word": (30, "w1", True, False, "en", "whole"),
    "exact_word": (10, "w1", False, False, "en", "whole"),
    "sec_word": (50, "w1", True, True, "en", "sec"),
    "sec_letter": (50, "L", True, True, "en", "sec"),
    "natural_word": (50, "w1", False, True, "en", "whole"),
    "natural_letter": (30, "L", False, True, "en", "whole"),
    "walk": (40, "w1", True, False, "en", "whole"),
    "proto": (30, None, True, True, "en", "proto"),
    "mfull": (3, "w1", True, True, "en", "matcher"),   # full matcher scans of planted keys: checks matcher_at
}
POWER_SHAPE = {"B3": "B3", "B1p2": "B1p2", "B1": "B1"}      # the target each group's plants are shaped like
WALK_SHAPE = {"B3": "B3", "B1p2": "B1p2", "B1": "B1_part1"}


def rates_frozen():
    """Planting rates (rule fixed before any control ran): words = the primary copy's measured rate against the
    clean McKechnie texts of the 1215 charter and the Articles (OCR plus edition drift, so an upper bound for OCR
    alone; it is above half the copy-vs-copy rate, the other per-copy estimate); letters = copy-vs-copy (the sum of
    both copies' OCR error; the McKechnie comparison is dominated by that edition's spelling, e for ae, which a key
    in Stubbs's own edition does not have). `hi`: the copy-vs-copy word rate, a sensitivity arm."""
    o = jload(OUT / "ocr.json")
    out = {conv: {"r": o["pooled"][f"{PRIMARY}|{conv}"]["r"], "g": o["pooled"][f"{PRIMARY}|{conv}"]["g"]}
           for conv in ("h1", "hs")}
    out["letters"] = {"r": o["copies"]["letters"]["r"], "g": o["copies"]["letters"]["g"]}
    out["hi"] = {"r": o["copies"]["h1"]["r"], "g": o["copies"]["h1"]["g"]}
    return out


# =============================================================================== the OCR-tolerant matcher (M8.8)
def matcher_scan(W, c):
    """beale.newspapers.issue_scan on a whole stream -> (deduplicated rz, all z_ref, number of candidates, best)."""
    from beale import newspapers as NP
    r = NP.issue_scan(np.ascontiguousarray(W, np.int64), NP.OCRCipher(np.asarray(c, np.int64)))
    k = NP._dedupe(r)
    b = int(k[np.argmax(r["rz"][k])])
    return r["rz"][k], r["z_ref"], len(r["starts"]), {"rz": float(r["rz"][b]), "z_ref": float(r["z_ref"][b]),
                                                       "start": int(r["starts"][b]) + 1,
                                                       "implied_start": int(r["implied"][b]) + 1}


def matcher_at(Wn, c, s_true, sc):
    """The matcher's refinement of the candidate(s) a full scan would refine near the true start: in each window of
    `stride` starts that the true start +- WIN touches, the best exact-count start, refined. -> best z_ref among
    candidates whose implied start lies within WIN of the truth (None if none does)."""
    from beale import newspapers as NP
    stride = NP.DEFAULTS["stride"]
    cp = NP.OCRCipher(np.asarray(c, np.int64))
    mu, sd = float(sc.mean()), float(sc.std())
    wins = sorted({max(0, (s_true - WIN) // stride), min((len(sc) - 1) // stride, (s_true + WIN) // stride)})
    starts = np.array([w * stride + int(np.argmax(sc[w * stride:(w + 1) * stride])) for w in wins], np.int64)
    out, profs = NP.ocr_refine_batch(np.ascontiguousarray(Wn, np.int64), cp, starts)
    _, _, z_ref, _ = NP.stats_rows(out, cp.nq, mu, sd)
    implied = starts + profs[:, 0]
    ok = np.abs(implied - s_true) <= WIN
    return (round(float(z_ref[ok].max()), 3) if ok.any() else None), round(float(z_ref.max()), 3)


def cmd_mnull():
    """Matcher null on the primary copy: N_MNULL shuffles per target and word stream (resumable, mnull/*.npz)."""
    T = all_targets()
    S = streams(PRIMARY)
    d = OUT / "mnull"
    d.mkdir(parents=True, exist_ok=True)
    for t in MATCH_T:
        for st in MATCH_ST:
            for k in range(N_MNULL):
                f = d / f"{t}_{st}_{k}.npz"
                if f.exists():
                    continue
                if STOP.exists():
                    log("mnull: STOP")
                    return
                t0 = time.time()
                rng = np.random.default_rng(seed_of("mnull", t, st, k))
                rz, zr, n, b = matcher_scan(S[st], rng.permutation(T[t]))
                np.savez_compressed(f, rz=rz, z_ref=zr, n=n)
                log(f"mnull {t} {st} {k}: {n} candidates, max rz {b['rz']:.2f} ({time.time() - t0:.0f}s)")
    log("mnull: done")


def mnull_stats():
    """-> {target: {"rz": {stream: deduplicated rz}, "K": candidates in the family (all streams), "med"/"mad" of
    z_ref per stream}}."""
    d = OUT / "mnull"
    out = {}
    for t in MATCH_T:
        rz, K, mm = {}, 0, {}
        for st in MATCH_ST:
            zs, ns = [], []
            for f in sorted(d.glob(f"{t}_{st}_*.npz")):
                z = np.load(f)
                rz.setdefault(st, []).append(z["rz"])
                zs.append(z["z_ref"])
                ns.append(int(z["n"]))
            if ns:
                K += int(np.mean(ns))
                zz = np.concatenate(zs)
                med = float(np.median(zz))
                mm[st] = {"med": med, "mad": float(np.median(np.abs(zz - med))) * 1.4826 + 1e-9, "n_scans": len(ns)}
        out[t] = {"rz": {st: np.concatenate(v) for st, v in rz.items()}, "K": K, "z_ref": mm}
    return out


def cmd_controls(groups):
    """Planted keys on the primary copy (resumable: controls_<group>.jsonl). Each trial stores its z at the true
    start (best within WIN); `found` is decided later against the frozen thresholds."""
    from beale.alpha_keysearch import alpha_scan
    from beale.m6_keysearch import slide_scores
    from beale.m838_h255 import b2like, decode, english, quad_rows
    T = all_targets()
    S = streams(PRIMARY)
    RT = rates_frozen()
    rmap = {"w1": RT["h1"], "ws": RT["hs"], "L": RT["letters"], "hi": RT["hi"]}
    ranges = section_ranges(PRIMARY)
    NM = natural_maps(PRIMARY)
    keytexts, cl = protocol_setup(PRIMARY)
    ref = protocol_ref(PRIMARY, T)
    for g in groups:
        f = OUT / f"controls_{g}.jsonl"
        done = {r["arm"] for r in jl(f)}
        shp = T[POWER_SHAPE[g]]
        nmax = int(shp.max())
        for arm, (n_tr, st, noise, slips, language, fam) in ARMS.items():
            if arm in done:
                continue
            if STOP.exists():
                log(f"controls {g}: STOP before {arm}")
                return
            t0 = time.time()
            rng = np.random.default_rng(seed_of("ctrl", g, arm))
            rows = []
            if arm == "proto":
                tp = GROUPS[g]["proto"][0]
                for i, k in enumerate(keytexts):
                    for m in ("I", "III"):
                        stc = k["streams"][m]
                        rr = rmap["w1"] if m == "I" else rmap["L"]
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
                from beale import newspapers as NP
                W0 = S[st]
                for _ in range(n_tr):
                    p0 = int(rng.integers(0, len(W0) - nmax - 60))
                    c, span = plant(W0, p0, shp, rng)
                    Wn, pos = stream_noise(W0, rmap[st]["r"], rmap[st]["g"], rng)
                    s_true = int(pos[p0])
                    r = NP.issue_scan(Wn, NP.OCRCipher(c))
                    near = np.abs(r["implied"] - s_true) <= WIN
                    sc = slide_scores(Wn, c, p4("en"))
                    za, _ = matcher_at(Wn, c, s_true, sc)
                    rows.append({"start": s_true, "full_rz_near": float(r["rz"][near].max()) if near.any() else None,
                                 "full_zref_near": float(r["z_ref"][near].max()) if near.any() else None,
                                 "full_med": float(np.median(r["z_ref"])), "m_zref": za})
            elif arm.startswith("natural"):
                Wk = NM["Wmk"] if st == "w1" else NM["Lmk"]
                mp = NM["w_map"] if st == "w1" else NM["l_map"]
                cand = np.flatnonzero(mp[:max(0, len(Wk) - nmax - 60)] >= 0)
                if not len(cand):
                    rows.append({"note": "the clean charter is too short for this target's key span"})
                for _ in range(n_tr if len(cand) else 0):
                    j0 = int(rng.choice(cand))
                    c, span = plant(Wk, j0, shp, rng, slips=True)
                    if j0 + span >= len(Wk):
                        continue
                    sc = slide_scores(S[st], c, p4("en"))
                    z, b = z_near(sc, int(mp[j0]))
                    row = {"z": z, "start": int(mp[j0]), "best": b}
                    if st in MATCH_ST:
                        row["m_zref"], row["m_zref_any"] = matcher_at(S[st], c, int(mp[j0]), sc)
                    rows.append(row)
            else:
                W0 = S[st]
                for _ in range(n_tr):
                    if fam == "sec":
                        a, b_ = ranges[st][int(rng.integers(0, 2))]
                        p0 = int(rng.integers(a, b_))
                    else:
                        p0 = int(rng.integers(0, len(W0) - nmax - 60))
                    if arm == "walk":
                        c = walk(W0, p0, T[WALK_SHAPE[g]], rng)
                    else:
                        c, span = plant(W0, p0, shp, rng, slips=slips, language=language)
                        if p0 + span >= len(W0):
                            continue
                    if noise:
                        rr = rmap["hi" if arm == "word_hi" else st]
                        Wn, pos = stream_noise(W0, rr["r"], rr["g"], rng)
                        s_true = int(pos[p0])
                    else:
                        Wn, s_true = W0, p0
                    if arm == "walk":
                        r = alpha_scan(Wn, c)
                        rows.append({"z": None if r is None else round(float(r["z"]), 3),
                                     "best": None if r is None else int(r["start"]) - 1, "start": s_true})
                        continue
                    sc = slide_scores(Wn, c, p4("la" if language == "la" else "en"))
                    z, b = z_near(sc, s_true)
                    row = {"z": z, "start": s_true, "best": b,
                           "z_top": round(float((sc.max() - sc.mean()) / (sc.std() + 1e-12)), 3)}
                    if st in MATCH_ST and language == "en":
                        row["m_zref"], row["m_zref_any"] = matcher_at(Wn, c, s_true, sc)
                    rows.append(row)
            with open(f, "a") as fo:
                fo.write(json.dumps({"group": g, "arm": arm, "family": fam, "stream": st, "rows": rows}) + "\n")
            log(f"controls {g} {arm}: {len(rows)} rows ({time.time() - t0:.0f}s)")
    log(f"controls {','.join(groups)}: done")


# =============================================================================== freeze
def gumbel_q(x, q):
    """Gumbel (method of moments) quantile of the family maxima."""
    x = np.asarray(x, float)
    beta = x.std() * np.sqrt(6) / np.pi
    mu = x.mean() - 0.5772156649 * beta
    return float(mu - beta * np.log(-np.log(q)))


def fam_threshold(x, alpha):
    """max(empirical quantile, Gumbel-fit quantile) of the null family maxima at 1 - alpha."""
    x = np.asarray([v for v in x if v is not None], float)
    emp = float(np.quantile(x, 1 - alpha))
    gum = gumbel_q(x, 1 - alpha)
    return {"thr": max(emp, gum), "empirical": emp, "gumbel": gum, "n": int(len(x)), "median": float(np.median(x)),
            "max": float(x.max()), "alpha": alpha}


def thresholds():
    from beale.newspapers_scan import gpd_threshold
    a4 = ALPHA / len(A_FAMS)
    out = {}
    ms = mnull_stats()
    for g in GROUPS:
        N = jl(OUT / f"null_{g}.jsonl")
        mt = MATCH_T[list(GROUPS).index(g)]
        # each candidate of each stream is tested at (alpha / 4) / K, K = all candidates of the family's streams.
        # The two word streams (the same text, 0.2% of words split) share one pooled null; letters have their own
        # (rule of 2026-12-06, before any real score: per-stream fits on ~220 exceedances were unstable).
        wrz = np.concatenate([ms[mt]["rz"]["w1"], ms[mt]["rz"]["ws"]])
        gw = gpd_threshold(wrz, ms[mt]["K"], alpha=a4)
        gp = {"w1": gw, "ws": gw, "L": gpd_threshold(ms[mt]["rz"]["L"], ms[mt]["K"], alpha=a4)}
        unpooled = {st: gpd_threshold(ms[mt]["rz"][st], ms[mt]["K"], alpha=a4)["T_up95"] for st in MATCH_ST}
        out[g] = {"n_null": len(N),
                  "slide": fam_threshold([r["max_whole"] for r in N], a4),
                  "sec": fam_threshold([r["max_sec"] for r in N], a4),
                  "proto": fam_threshold([r["max_proto"] for r in N], a4),
                  "alpha": fam_threshold([r["max_alpha"] for r in N], ALPHA),
                  "matcher": {"thr": max(v["T_up95"] for v in gp.values()),
                              "by_stream": {st: v["T_up95"] for st, v in gp.items()}, "gpd": gp, "K": ms[mt]["K"],
                              "unpooled_per_stream_not_used": unpooled,
                              "z_ref_null": ms[mt]["z_ref"], "target": mt}}
    return out


def _rz(z_ref, g, st, TH):
    m = TH[g]["matcher"]["z_ref_null"].get(st)
    return None if z_ref is None or m is None else (z_ref - m["med"]) / m["mad"]


def power(TH):
    """Share of planted keys found, per group and arm, by each family and by the pipeline as a whole."""
    out = {}
    SR = section_ranges(PRIMARY)
    for g in GROUPS:
        th = TH[g]
        res = {}
        for rec in jl(OUT / f"controls_{g}.jsonl"):
            arm, st, rows = rec["arm"], rec["stream"], rec["rows"]
            if arm == "proto":
                cells = {f"{r['keytext']}|{r['method']}": float(np.mean([z >= th["proto"]["thr"] for z in r["z"]]))
                         for r in rows}
                res[arm] = {"n": sum(len(r["z"]) for r in rows), "cells": cells,
                            "mean": float(np.mean(list(cells.values()))), "min": float(np.min(list(cells.values())))}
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
                res[arm] = {"n": len(rows), "alpha": float(np.mean(f)), "any": float(np.mean(f)),
                            "median_z": float(np.median([r["z"] or -9 for r in rows]))}
                continue
            sl = [r["z"] is not None and r["z"] >= th["slide"]["thr"] for r in rows]
            in_sec = [any(a <= r["start"] < b for a, b in SR[st]) for r in rows]
            se = [i and r["z"] is not None and r["z"] >= th["sec"]["thr"] for r, i in zip(rows, in_sec)]
            stm = st if st in MATCH_ST else None
            rz = [_rz(r.get("m_zref"), g, stm, TH) if stm else None for r in rows]
            ma = [x is not None and x >= th["matcher"]["by_stream"][stm] for x in rz]
            anyf = [a or b or c for a, b, c in zip(sl, se, ma)]
            res[arm] = {"n": len(rows), "slide": float(np.mean(sl)), "sec": float(np.mean(se)),
                        "matcher": float(np.mean(ma)) if stm else None, "any": float(np.mean(anyf)),
                        "median_z": float(np.median([r["z"] if r["z"] is not None else -9 for r in rows])),
                        "median_rz": float(np.median([x if x is not None else -9 for x in rz])) if stm else None}
        out[g] = res
    return out


def band(p):
    if p is None:
        return "not tested"
    return "closed" if p >= 0.8 else ("evidence against" if p >= 0.5 else "too weak to decide")


def bands(PW):
    """Pre-registered bands if no family crosses (rule in the report): H258 per cipher by the weaker of the word-key
    power (arm 'word': slide, matcher or section family) and the letter-key power (arm 'letter'); Hammer's own
    keytexts (H255 extended to Stubbs) by the protocol's mean power over keytexts x Methods I and III."""
    out = {}
    for g, P in PW.items():
        w, l_ = P["word"]["any"], P["letter"]["any"]
        out[g] = {"word_key": w, "letter_key": l_, "H258": band(min(w, l_)), "H258_power": min(w, l_),
                  "word_key_band": band(w), "letter_key_band": band(l_),
                  "hammer_protocol": P["proto"]["mean"], "hammer_protocol_min": P["proto"]["min"],
                  "H255_stubbs": band(P["proto"]["mean"]), "alpha_walk": P["walk"]["any"],
                  "alpha_band": band(P["walk"]["any"])}
    return out


def cmd_freeze():
    TH = thresholds()
    PW = power(TH)
    fz = {"frozen_at": now(), "primary": PRIMARY, "second": SECOND, "alpha": ALPHA, "a_families": list(A_FAMS),
          "alpha_per_a_family": ALPHA / len(A_FAMS), "rates": rates_frozen(), "groups": GROUPS,
          "thresholds": {g: {k: {kk: vv for kk, vv in v.items() if kk != "z_ref_null"} if k == "matcher" else v
                             for k, v in t.items()} for g, t in TH.items()},
          "matcher_z_ref_null": {g: TH[g]["matcher"]["z_ref_null"] for g in TH},
          "power": PW, "bands_if_no_crossing": bands(PW), "win": WIN, "n_null": N_NULL, "n_mnull": N_MNULL,
          "keytexts": list(KEYTEXTS)}
    if FROZEN.exists():
        raise SystemExit(f"{FROZEN} exists: the design is frozen; changes go in the report as dated deviations")
    jdump(fz, FROZEN)
    log("freeze: thresholds and power frozen")
    write_report()
    return fz


# =============================================================================== the real pass
def decode_letters(W, c, s0):
    idx = s0 + np.asarray(c) - 1
    ok = (idx >= 0) & (idx < len(W))
    return "".join(chr(97 + int(W[i])) if o else "." for i, o in zip(idx, ok))


def cmd_score():
    fz = jload(FROZEN)
    if fz is None:
        raise SystemExit("no frozen.json: freeze and commit first")
    from beale.gutenberg_scan import triage
    from beale.m6_keysearch import tokenize
    T = all_targets()
    out = {"scored_at": now(), "copies": {}}
    for copy in (PRIMARY, SECOND):
        ranges = section_ranges(copy)
        keytexts, cl = protocol_setup(copy)
        ref = protocol_ref(copy, T)
        S = streams(copy)
        res = {}
        for g in GROUPS:
            th = fz["thresholds"][g]
            r = scan_group(copy, g, T, ranges, keytexts, cl, ref)
            mt = MATCH_T[list(GROUPS).index(g)]
            mres = {}
            for st in MATCH_ST:
                rz, zr, n, b = matcher_scan(S[st], T[mt])
                mres[st] = b
            cells = {"slide": max((k for k in r["whole"] if k.startswith("quad|")), key=r["whole"].get),
                     "alpha": max((k for k in r["whole"] if k.startswith("alpha|")), key=r["whole"].get),
                     "sec": max(r["sec"], key=r["sec"].get)}
            best = {}
            for fam, cell in cells.items():
                z = r["sec"][cell] if fam == "sec" else r["whole"][cell]
                start = (r["sec_best"] if fam == "sec" else r["best"])[cell]
                _, t, st = cell.split("|")[:3]
                c = T[t]
                dec = decode_letters(S[st], c, start - 1)
                rec = {"cell": cell, "z": round(z, 3), "start": start, "thr": th[fam]["thr"],
                       "crosses": bool(z >= th[fam]["thr"]), "decode": dec[:120]}
                if st != "L":
                    toks = tokenize(load_text(copy), st == "ws")
                    rec.update(triage(S[st][start - 1 + c - 1], toks[start - 1:start - 1 + int(c.max())]))
                best[fam] = rec
            tb = th["matcher"]["by_stream"]
            mb = max(mres, key=lambda k: mres[k]["rz"] - tb[k])
            best["matcher"] = {"cell": f"matcher|{mt}|{mb}", "z": round(mres[mb]["rz"], 3),
                               "start": mres[mb]["start"], "implied_start": mres[mb]["implied_start"],
                               "z_ref": mres[mb]["z_ref"], "thr": tb[mb],
                               "crosses": any(mres[k]["rz"] >= tb[k] for k in mres), "all": mres}
            pt = max(r["proto"], key=r["proto"].get)
            i, m, lag, md = r["proto_best"][pt]
            best["proto"] = {"cell": f"proto|{pt}|{KEYTEXTS[i]}|{m}|{lag}|{md}", "z": round(r["proto"][pt], 3),
                             "thr": th["proto"]["thr"], "crosses": bool(r["proto"][pt] >= th["proto"]["thr"])}
            res[g] = {"best": best, "whole": r["whole"], "sec": r["sec"], "proto": r["proto"]}
            log(f"score {copy} {g}: " + "; ".join(f"{f} {v['z']:.2f} vs {v['thr']:.2f}" for f, v in best.items()))
        out["copies"][copy] = res
    jdump(out, OUT / "real.json")
    write_report()
    return out


# =============================================================================== report
GNAME = {"B3": "B3 (618)", "B1p2": "B1 part 2 = B1[206:] (314; B1[207:] in the same family)",
         "B1": "B1 (520; and its 509 numbers <= 1312)"}
FNAME = {"slide": "whole-book slides (word h1, word hs, letters; English and Latin quadgrams)",
         "matcher": "whole-book OCR-tolerant matcher (words h1, words hs, letters; M8.8's rz)",
         "sec": "slides with starts in the Magna Carta sections (pp. 285-302, 336-351)",
         "proto": "Hammer's protocol on his three Stubbs keytexts (Methods I-IV, his lags)",
         "alpha": "alphabet-walk slides (words h1 and hs; construction source, claim type B)"}
ARM_NAME = {"word": "word count, English, h1 (main)", "letter": "letter count, English (main)",
            "word_hs": "word count, hyphenated = 2 words", "word_hi": "word count at the copy-vs-copy rate",
            "latin_word": "word count, Latin plaintext", "latin_letter": "letter count, Latin plaintext",
            "noslip_word": "word count, OCR noise only (no Beale slips)", "exact_word": "word count, exact",
            "sec_word": "word count, start in the Magna Carta sections",
            "sec_letter": "letter count, start in the Magna Carta sections",
            "natural_word": "natural: keyed on McKechnie's 1215 text, scanned on Stubbs (words)",
            "natural_letter": "natural: the same, letters", "walk": "fabricated alphabet walk (alpha family)"}


def _pc(x):
    return "n/a" if x is None else f"{100 * x:.0f}%"


def write_report():
    sec = jload(OUT / "sections.json") or {}
    ocr = jload(OUT / "ocr.json") or {}
    fz = jload(FROZEN)
    real = jload(OUT / "real.json")
    tx = jload(TEXTS / "texts.json") or {}
    L = []
    state = "done" if real else ("thresholds and control power frozen; real pass not yet run" if fz else "design")
    L.append("# Stubbs's *Select Charters* as a key (M8.40; ledger H258)  <!-- us-english: ok -->\n")
    L.append(f"Status: {state} (2026-12-06)\n")
    L.append("## Where we landed\n")
    L += landed(sec, ocr, fz, real)
    L.append("\n## 1. Question\n")
    L.append("Carl Hammer (1970) tried the Magna Carta as the key of B1 and B3, three times from Stubbs's *Select "
             "Charters* (Table 1, p. 16: Latin, John 1215 at p. 292, Henry III 1225 at p. 350, the Articles of the "
             "Barons at p. 284). M8.38 could not hold his edition and closed other editions of the same documents "
             "(H255). With the 9th edition now held in two copies (catalog S68), three questions: do Hammer's page "
             "numbers and word counts fit this edition; does his own protocol on his own keytexts find anything; and "
             "is any part of the whole book (184,000 words, 963,000 letters) a key for B1, B1 part 2 or B3, by word "
             "count or letter count, in English or Latin? Key length: each scan counts the book's own words or "
             "letters from a start; Beale's DoI numbering (1312) is not involved.\n")
    L += section_part(sec, tx)
    L += ocr_part(ocr)
    L += design_part(fz)
    L += prereg_part(fz)
    L += result_part(fz, real)
    L += bands_part(fz, real)
    L += tail_part(fz, real)
    RES_MD.write_text("\n".join(L) + "\n")
    js = {"status": state, "sections": sec, "texts": tx, "ocr": ocr, "frozen": fz,
          "real": real, "ledger": "H258", "workstream": "M8.40"}
    jdump(js, RES_JSON)


def landed(sec, ocr, fz, real):
    out = []
    p2 = sec.get(PRIMARY, {})
    kt = p2.get("keytexts", {})
    if kt:
        out.append(f"- **Hammer's pages fit the 9th edition.** In both copies the Articles of the Barons begin on "
                   f"p. 284 (heading; the Latin opens on p. 285), John's charter opens on p. 292 and Henry III's 1225 "
                   f"reissue on p. 350. His word and letter counts fit too: his first 363 words of John's charter "
                   f"have {kt['2']['letters_in_hammer_words']} letters here (his {kt['2']['hammer_letters']}), his 344 "
                   f"words of the Articles {kt['4b']['letters_in_hammer_words']} (his {kt['4b']['hammer_letters']}). "
                   f"For 1225, Stubbs prints only the changed opening and refers back to the 1217 charter; the page as "
                   f"printed gives {kt['3b']['letters_in_hammer_words']} letters in 284 words against his "
                   f"{kt['3b']['hammer_letters']}, so he keyed a filled-in text; a reconstruction from Stubbs's 1217 "
                   f"preamble and McKechnie's 1217 articles gives {kt['3a']['letters_in_hammer_words']}.")
    if ocr:
        po = ocr["pooled"]
        out.append(f"- **OCR error.** Against McKechnie's clean Latin of the same two documents, the primary copy "
                   f"({PRIMARY}, the 1913 printing) shifts the word count {100 * po[f'{PRIMARY}|h1']['r']:.2f} times "
                   f"per 100 words and misreads {100 * po[f'{PRIMARY}|h1']['g']:.2f}% of initials (OCR and edition "
                   f"drift together); the two copies differ from each other by {100 * ocr['copies']['h1']['r']:.2f} "
                   f"word events and {100 * ocr['copies']['letters']['r']:.2f} letter events per 100.")
    if fz and real:
        rows = []
        for g in GROUPS:
            b = real["copies"][PRIMARY][g]["best"]
            cross = [f for f in A_FAMS if b[f]["crosses"]]
            B = fz["bands_if_no_crossing"][g]
            if cross:
                rows.append(f"{GNAME[g].split(' (')[0]}: crossing in {', '.join(cross)} (see section 6)")
            else:
                rows.append(f"{GNAME[g].split(' (')[0]}: no family crosses; **{B['H258']}** (word-count keys found "
                            f"{_pc(B['word_key'])} of the time, {B['word_key_band']} for them; letter-count keys "
                            f"{_pc(B['letter_key'])}, {B['letter_key_band']})")
        out.append("- **H258, the whole book as a key: no key.** " + "; ".join(rows) + ". Coverage: the 9th "
                   "edition's text (1913; reprint 1921), every start, word counts under both hyphen conventions and "
                   "letter counts, English and Latin quadgram models, B2-like keys with Beale's numbering slips at "
                   "this copy's measured OCR error. Keys whose plaintext is Latin are not covered: planted "
                   "Latin-plaintext keys are found " + ", ".join(
                       f"{_pc(fz['power'][g]['latin_word']['any'])} (words) and "
                       f"{_pc(fz['power'][g]['latin_letter']['any'])} (letters) for {g}" for g in GROUPS) +
                   " of the time: too weak to decide.")
        BB = fz["bands_if_no_crossing"]
        hp = [f"{GNAME[g].split(' (')[0]} {_pc(BB[g]['hammer_protocol'])} ({BB[g]['H255_stubbs']})" for g in GROUPS]
        any_proto = any(real["copies"][PRIMARY][g]["best"]["proto"]["crosses"] for g in GROUPS)
        allc = all(BB[g]["H255_stubbs"] == "closed" for g in GROUPS)
        out.append(f"- **Hammer's own Stubbs keytexts: {'a crossing (see section 6)' if any_proto else 'no key'}.** "
                   f"His Methods I-IV with his lags on his three keytexts at his word counts (with the 1225 text in "
                   f"two readings and the Articles from either opening) find nothing; planted keys, re-noised at "
                   f"this copy's OCR error, are found {', '.join(hp)} of the time (mean over keytexts and Methods I "
                   f"and III). " + ("H255's closure therefore now covers Hammer's own Stubbs texts" if allc else
                   "So H255 now reaches Hammer's own Stubbs texts (his runs 2-4, 22-24, 42-44), but at "
                   "'evidence against', not 'closed': short keytexts re-noised at the measured OCR rate lose a fifth "
                   "to a third of planted keys, which M8.38's noiseless plants did not") +
                   "; it still does not cover his Britannica preamble (runs 1, 5) or Swindler's English versions "
                   "(runs 6-12).")
        aw = [f"{GNAME[g].split(' (')[0]} {_pc(fz['bands_if_no_crossing'][g]['alpha_walk'])}" for g in GROUPS]
        any_a = any(real["copies"][PRIMARY][g]["best"]["alpha"]["crosses"] for g in GROUPS)
        out.append(f"- **Alphabet walks (construction source): {'a crossing (see section 6)' if any_a else 'none'}.** "
                   f"Planted walks found {', '.join(aw)} of the time.")
        out.append("- **Date (A6).** The 9th edition is of 1913; Stubbs's first edition is of 1870, so the documents "
                   "were in print before 1885, but this text, revised by H. W. C. Davis, is not the one Beale could "
                   "have used. Earlier editions are covered only to the extent that their wording of the same "
                   "documents is the same (edition drift is the natural control's job; see section 5).")
    elif fz:
        out.append("- Thresholds and control power are frozen (section 6); the real pass has not run yet.")
    return out


def section_part(sec, tx):
    out = ["\n## 2. The two copies, the sections and Hammer's pages (step 1)\n"]
    if tx:
        out.append("| copy | file | bytes | running heads dropped | pages read from heads | words (h1 / hs) | letters |")
        out.append("|---|---|---|---|---|---|---|")
        for c, v in tx.items():
            out.append(f"| {c}{' (primary)' if c == PRIMARY else ' (second copy, A5)'} | `{RAW[c].name}` | "
                       f"{v['bytes']:,} | {v['running_heads_dropped']} | {v['page_chain']} ({v['first_page']}-"
                       f"{v['last_page']}) | {v['words_h1']:,} / {v['words_hs']:,} | {v['letters']:,} |")
        out.append("\nThe clean text drops running heads (a reader counting words does not count them), joins "
                   "words hyphenated at a line end and keeps everything else, footnotes included. Pages are read "
                   "from the running heads ('292 John PART', 'Magna Carta 293'), interpolated where a head is "
                   "missing or misread.\n")
    if sec:
        out.append("| document | " + " | ".join(f"page ({c})" for c in sec) + " |")
        out.append("|---|" + "---|" * len(sec))
        keys = list(next(iter(sec.values()))["pages"])
        for k in keys:
            out.append(f"| {k} | " + " | ".join(str(sec[c]["pages"][k]["page"]) for c in sec) + " |")
        out.append("\nHammer cites p. 284 for the Articles (the heading and contents page; the Latin begins on "
                   "p. 285), and p. 292 and p. 350 where the Latin of John's charter and of the 1225 reissue begins. "
                   "All three fit the 9th edition.\n")
        out.append("| Hammer's line | reading | first words | Hammer's words | Hammer's letters | " +
                   " | ".join(f"letters here ({c})" for c in sec) + " | " +
                   " | ".join(f"words to reach his letters ({c})" for c in sec) + " |")
        out.append("|---|---|---|---|---|" + "---|" * (2 * len(sec)))
        desc = {"2": "John 1215, preamble and text (p. 292)", "4a": "Articles, from 'Ista sunt Capitula'",
                "4b": "Articles, heading sentence omitted, from '1. Post decessum'",
                "3a": "Henry 1225, reconstructed (Stubbs's preamble, 1217 articles)",
                "3b": "Henry 1225 as printed on pp. 350-351 (abbreviated)"}
        for k in KEYTEXTS:
            v0 = sec[PRIMARY]["keytexts"][k]
            out.append(f"| {v0['line']} | {desc[k]} | {v0['first_words']} | {v0['hammer_words']} | "
                       f"{v0['hammer_letters']} | " +
                       " | ".join(str(sec[c]["keytexts"][k]["letters_in_hammer_words"]) for c in sec) + " | " +
                       " | ".join(str(sec[c]["keytexts"][k]["words_to_hammer_letters"]) for c in sec) + " |")
        out.append("\nHammer's letter counts are a check on where his text started and how he counted: for John's "
                   "charter and the Articles this copy reaches his letter count within one to four words of his word "
                   "count, so his numbering and this copy's agree to a few words over 350. The 1225 text as printed "
                   "falls far short of his letters (Stubbs abbreviates it to the changed clauses and a witness list "
                   "of short names), so Hammer filled it in; the reconstruction (3a) is the nearest held reading and "
                   "the printed page (3b) is kept as a second reading. Both readings of the Articles are kept; "
                   "'preamble omitted' most likely means without the heading sentence (4b).\n")
    return out


def ocr_part(ocr):
    if not ocr:
        return []
    out = ["\n## 3. OCR error (step 1)\n",
           "Measured with `edition_drift`'s monotone aligner (unique k-gram anchors, then difflib in the gaps): an "
           "*event* is a change of the word (or letter) offset between two aligned runs; *g* is the share of words "
           "in same-offset gaps whose initial differs. Against McKechnie's Latin (PG 65363: the 1215 charter, "
           "preamble and cc. 1-63, and the Articles from his Appendix V) the rate is OCR error plus edition drift "
           "(McKechnie spells e for ae, prints different punctuation and notes). Copy against copy is the same "
           "edition scanned and read twice, so it is the sum of both copies' OCR error and nothing else.\n",
           "| comparison | words aligned | word events per 100 words (h1) | wrong initials (g) | letters aligned | "
           "letter events per 100 letters |", "|---|---|---|---|---|---|"]
    for k, v in ocr["charters"].items():
        out.append(f"| {k.replace('|', ': ')} vs McKechnie | {v['h1']['n']:,} | {100 * v['h1']['r']:.2f} | "
                   f"{100 * v['h1']['g']:.2f}% | {v['letters']['n']:,} | {100 * v['letters']['r']:.2f} |")
    for c in RAW:
        v = ocr["pooled"]
        out.append(f"| {c}: both documents pooled | {v[f'{c}|h1']['n']:,} | {100 * v[f'{c}|h1']['r']:.2f} | "
                   f"{100 * v[f'{c}|h1']['g']:.2f}% | {v[f'{c}|letters']['n']:,} | "
                   f"{100 * v[f'{c}|letters']['r']:.2f} |")
    v = ocr["copies"]
    out.append(f"| row2 vs row4, whole book | {v['h1']['n']:,} | {100 * v['h1']['r']:.2f} | {100 * v['h1']['g']:.2f}% "
               f"| {v['letters']['n']:,} | {100 * v['letters']['r']:.2f} |")
    out.append("\nEvent sizes, copy vs copy (words): " + ", ".join(f"{k}: {n}" for k, n in v["h1"]["size_mix"].items())
               + ". Most letter events against McKechnie are -1 (Stubbs's ae where McKechnie has e): edition "
               "spelling, not OCR.\n")
    out.append(f"**Primary copy.** {PRIMARY} (the 1913 printing), the copy with the lower measured word error against "
               f"the clean texts ({100 * ocr['pooled']['row4|h1']['r']:.2f} vs "
               f"{100 * ocr['pooled']['row2|h1']['r']:.2f} events per 100 words); {SECOND} is the second copy for "
               f"acceptance rule A5. Chosen before any null, control or score.\n")
    return out


def design_part(fz):
    out = ["\n## 4. Design (steps 2-4)\n",
           "**Targets.** B1 (520 numbers, largest 2,906), B1 part 2 = `B1[206:]` (314), with `B1[207:]` (313) "
           "scored in the same family as a boundary check, and B3 (618, largest 975). B1 is also scanned as its 509 "
           "numbers <= 1312 (the Gutenberg scan's 'B1 in key'), and B1 part 1 (`B1[:206]`) by the alphabet-walk "
           "detector. Each scan counts the book's own words or letters from the start it tries.\n",
           "**Families and statistics (per cipher).** Four decipherment families, each at alpha = 0.01 / 4, so the "
           "family-wise alpha per cipher is 0.01:\n"]
    for f in A_FAMS:
        out.append(f"- *{f}*: {FNAME[f]}.")
    out.append(f"- and one construction-source family at alpha = 0.01 (claim type B of the acceptance rule): "
               f"{FNAME['alpha']}.\n")
    out.append("*Slides* are the Gutenberg scan's sliding quadgram score (`m6_keysearch.slide_scores`), z over every "
               "start of the stream, on word initials with hyphenated words as one word (h1) and as two (hs), and "
               "on the letter stream (`letter_scan.letter_stream`), with the English quadgram model and the Latin one "
               "(`other_languages`). *The matcher* is M8.8's OCR-tolerant refinement (`newspapers.issue_scan`): in "
               "every window of 60 starts the best exact-count start is refined with free +-1 offset changes "
               "anywhere (OCR events) and +-10 changes at decade boundaries (Beale's marker slips); its statistic rz "
               "is the robust z of the refined score among all candidates of the scan. It was added to the brief's "
               "slides before any null ran, because a probe of planted keys showed that the plain slides lose a key "
               "after its first numbering slip or OCR event (section 8). *The section family* takes the slides' z "
               "only at starts inside the Articles and John's charter with Stubbs's introduction (pp. 285-302) and "
               "Henry III's reissues 1216-1225 (pp. 336-351). *Hammer's protocol* is M8.38's code "
               "(`m838_h255.protocol_scores`): each keytext numbered from its first word and cut to Hammer's word "
               "count, Methods I-IV with his lags, English and Latin models, each decode's mean quadgram score as z "
               "against 100 shuffles of the cipher.\n")
    out.append("**Null.** Shuffles of each cipher (the order destroyed, the numbers kept), 300 per cipher, scanned "
               "through every cell of the slide, section, protocol and alpha families; the threshold of each "
               "family is the larger of the empirical quantile and a Gumbel fit of the family maxima at 1 - alpha. "
               "Variants of one cipher share their shuffle as the real ones share their numbers (`B1[207:]` is the "
               "`B1[206:]` shuffle less its first number's value; B1 <= 1312 is the B1 shuffle filtered). The "
               "matcher's null is M8.8's: 8 shuffles per cipher and stream (about 3,000 candidates per word scan, "
               "16,000 per letter scan), a generalized Pareto tail above the 99th percentile of each stream's "
               "deduplicated rz, each candidate tested at (alpha/4)/K with K = the candidates of one real scan of "
               "all three streams (bootstrap upper 95%).\n")
    out.append("**M8.38's thresholds are not reused.** No family here is the same as one of M8.38's: its protocol "
               "family had fifteen keytexts (substitutes and the DoI) and its slides ran over four short held "
               "charter texts, not a 184,000-word book. Its values are quoted beside the new ones for comparison.\n")
    out.append("**Planted controls (power).** B2-like keys: English plaintext from the period corpus, each letter "
               "given a number whose word (or letter) in the key starts with it, numbers weighted like the target's, "
               "counted Beale's way with his slips (`drift_refine.slipped_numbering` at the DoI rate, 5 slips per 81 "
               "decades: +1, -1, +10, -10), keyed at a random start of the primary copy; the stream is then "
               "re-noised at the measured OCR rate (each unit lost with probability r/2, a spurious one inserted "
               "with probability r/2, misread with probability g). A key counts as found when the best start within "
               f"{WIN} of the true one reaches a family's threshold (for the matcher: a refined candidate whose "
               f"implied start lies within {WIN}). Shapes: B3's, B1's and B1 part 2's length, largest number and "
               "number distribution. Natural controls: keys numbered on McKechnie's clean 1215 text and scanned on "
               "Stubbs's book (real OCR noise plus edition drift). Protocol controls: M8.38's B2-like keys (1% +-1 "
               "slips) on each keytext from its first word, scored on the keytext re-noised at the measured rate. "
               "Walk controls: B1 part 1's fitted alphabet walk (next letter 0.15, same letter 0.12) keyed at a "
               "random start.\n")
    if fz:
        R = fz["rates"]
        out.append(f"**Rates used** (rule fixed before the planted controls ran): words h1 r = {100 * R['h1']['r']:.2f} "
                   f"events per 100 words, g = {100 * R['h1']['g']:.2f}% (the primary copy against McKechnie: an "
                   f"upper bound for its OCR error, and above half the copy-vs-copy rate); letters r = "
                   f"{100 * R['letters']['r']:.2f}, g = {100 * R['letters']['g']:.2f}% (copy vs copy: both copies' "
                   f"error); a sensitivity arm at the copy-vs-copy word rate r = {100 * R['hi']['r']:.2f}.\n")
    out.append("**Decision rules.** A *crossing* is any family's best score at or above its frozen threshold, on the "
               "primary copy. A crossing is not a find: it goes through `results/acceptance_rule.md` A1-A7 (the "
               "second copy serves A5) and is reported whatever happens. If no decipherment family crosses for a "
               "cipher, its band for H258 is set by the weaker of the word-count power (main arm: found by the "
               "slide, matcher or section family) and the letter-count power; Hammer's own keytexts (H255 extended "
               "to Stubbs) are banded by the protocol's mean power over keytexts x Methods I and III; the "
               "alphabet-walk family is banded by the walk controls.\n")
    return out


def prereg_part(fz):
    if not fz:
        return ["\n## 5. Pre-registration\n", "Not yet frozen.\n"]
    out = ["\n## 5. Pre-registration\n",
           f"Written {fz['frozen_at']} from `data/derived/stubbs_select_charters/frozen.json`, from nulls and "
           f"planted controls only, before any score of B1, B1 part 2 or B3 against this book, and committed before "
           f"the real pass (`M8.40: threshold and control power frozen before the real pass`).\n",
           "**Thresholds** (z for slides, sections, protocol and alpha; rz for the matcher):\n",
           "| family | alpha | " + " | ".join(GNAME[g] for g in GROUPS) + " |", "|---|---|" + "---|" * len(GROUPS)]
    for f in A_FAMS + ("alpha",):
        cells = []
        for g in GROUPS:
            t = fz["thresholds"][g][f]
            if f != "matcher":
                cells.append(f"**{t['thr']:.2f}** (empirical {t['empirical']:.2f}, Gumbel {t['gumbel']:.2f}; "
                             f"null median {t['median']:.2f})")
            else:
                cells.append(" / ".join(f"**{t['by_stream'][st]:.2f}**" for st in MATCH_ST) +
                             f" (w1 / ws / letters; GPD point " +
                             " / ".join(f"{t['gpd'][st]['T_point']:.2f}" for st in MATCH_ST) + f"; K = {t['K']:,})")
        a = fz["alpha_per_a_family"] if f != "alpha" else fz["alpha"]
        out.append(f"| {FNAME[f]} | {a:g} | " + " | ".join(cells) + " |")
    out.append("\nFor comparison, M8.38's frozen H255 thresholds on the held substitutes were 4.42-4.48 (protocol) "
               "and 4.91-5.01 (slides over four charter texts).\n")
    out.append("**Power** (share of planted keys found; by the pipeline as a whole, then by family: slide / matcher / "
               "section):\n")
    out.append("| control | " + " | ".join(GNAME[g] for g in GROUPS) + " |")
    out.append("|---|" + "---|" * len(GROUPS))
    for arm in ARM_NAME:
        cells = []
        for g in GROUPS:
            P = fz["power"][g].get(arm)
            if not P or not P.get("n"):
                cells.append("n/a" + (f" ({P['note']})" if P and P.get("note") else ""))
            elif arm == "walk":
                cells.append(f"**{_pc(P['any'])}** (n = {P['n']}; median z {P['median_z']:.2f})")
            else:
                cells.append(f"**{_pc(P['any'])}** ({_pc(P['slide'])} / {_pc(P['matcher'])} / {_pc(P['sec'])}; "
                             f"n = {P['n']})")
        out.append(f"| {ARM_NAME[arm]} | " + " | ".join(cells) + " |")
    out.append("| Hammer's protocol, mean (min) over keytexts x Methods I, III | " + " | ".join(
        f"**{_pc(fz['power'][g]['proto']['mean'])}** ({_pc(fz['power'][g]['proto']['min'])})" for g in GROUPS) + " |")
    mf = []
    for g in GROUPS:
        rows = fz["power"][g].get("mfull", {}).get("rows", [])
        mf += [f"{g}: full {r['full_zref_near']:.2f} vs {r['m_zref']:.2f}" for r in rows
               if r.get("full_zref_near") is not None and r.get("m_zref") is not None]
    if mf:
        out.append(f"\nThe matcher's power uses the refinement of the candidates a full scan would refine near the "
                   f"true start, standardized with the null scans' median and MAD; nine full scans of planted keys "
                   f"check it (refined z of the candidate near the truth, full scan vs shortcut): {'; '.join(mf)}.\n")
    out.append("\n**Bands if no family crosses:**\n")
    out.append("| cipher | word-count keys | letter-count keys | H258 band | Hammer's Stubbs keytexts | alphabet walks |")
    out.append("|---|---|---|---|---|---|")
    for g in GROUPS:
        B = fz["bands_if_no_crossing"][g]
        out.append(f"| {GNAME[g]} | {_pc(B['word_key'])} | {_pc(B['letter_key'])} | {B['H258']} | "
                   f"{B['H255_stubbs']} ({_pc(B['hammer_protocol'])}) | {B['alpha_band']} ({_pc(B['alpha_walk'])}) |")
    return out


def result_part(fz, real):
    if not real:
        return []
    out = ["\n## 6. Result (the real pass)\n", f"Scored {real['scored_at']}, after the freeze commit.\n",
           "| cipher | family | best score | threshold | crosses | where |", "|---|---|---|---|---|---|"]
    for copy in (PRIMARY, SECOND):
        if copy == SECOND:
            out.append("\nSecond copy (" + SECOND + "; for A5 only, against the same thresholds):\n")
            out.append("| cipher | family | best score | threshold | crosses | where |")
            out.append("|---|---|---|---|---|---|")
        for g in GROUPS:
            for f in A_FAMS + ("alpha",):
                b = real["copies"][copy][g]["best"][f]
                where = b["cell"].replace("|", " ") + (f", start {b['start']}" if "start" in b else "")
                out.append(f"| {GNAME[g].split(' (')[0]} | {f} | {b['z']:.2f} | {b['thr']:.2f} | "
                           f"{'**yes**' if b['crosses'] else 'no'} | {where} |")
    out.append("\nBest decodes on the primary copy (first 60 letters; triage tags where the stream is words):\n")
    for g in GROUPS:
        for f in ("slide", "sec", "alpha"):
            b = real["copies"][PRIMARY][g]["best"][f]
            tags = {k: b[k] for k in ("decode_ioc", "cap_density", "index_like", "likely_artifact") if k in b}
            out.append(f"- {g} {f} ({b['cell'].replace('|', ' ')}, z {b['z']:.2f}): `{b['decode'][:60]}` "
                       f"{tags if tags else ''}")
    return out


def bands_part(fz, real):
    if not (fz and real):
        return []
    out = ["\n## 7. Band per cipher\n", "| cipher | H258: Stubbs 9th ed. as a key | word-count keys | letter-count "
           "keys | Hammer's Stubbs keytexts (H255) | alphabet walk (construction source) |",
           "|---|---|---|---|---|---|"]
    for g in GROUPS:
        B = fz["bands_if_no_crossing"][g]
        b = real["copies"][PRIMARY][g]["best"]
        h = "crossing: see the acceptance-rule triage" if any(b[f]["crosses"] for f in A_FAMS) else \
            f"no key; **{B['H258']}** (word {_pc(B['word_key'])}, letter {_pc(B['letter_key'])})"
        p = "crossing" if b["proto"]["crosses"] else f"no key; **{B['H255_stubbs']}** ({_pc(B['hammer_protocol'])})"
        a = "crossing" if b["alpha"]["crosses"] else f"no walk; **{B['alpha_band']}** ({_pc(B['alpha_walk'])})"
        out.append(f"| {GNAME[g]} | {h} | {B['word_key_band']} ({_pc(B['word_key'])}) | {B['letter_key_band']} "
                   f"({_pc(B['letter_key'])}) | {p} | {a} |")
    out.append("\n**Coverage.** Text: Stubbs, *Select Charters*, 9th edition (1913), whole book in the "
               f"{PRIMARY} copy (the 1913 printing; {SECOND}, the 1921 reprint, as second copy): every start, word "
               "counts with hyphenated words as one and as two words, letter counts, English and Latin quadgram "
               "models; Hammer's three keytexts in five readings under his protocol. Not covered: earlier editions "
               "(1870-1905) except where their text of a document is the same; keys counted with running heads, "
               "side notes or line numbers; codes other than a book cipher.\n")
    return out


def tail_part(fz, real):
    out = ["\n## 8. Deviations (from the brief; all fixed before any null ran unless dated otherwise)\n",
           "- *Matcher added* (2026-12-06, before any null): the brief names the project's slides; a probe of "
           "planted keys at the measured OCR error (and with Beale's numbering slips alone) showed the plain slides "
           "lose a key after its first offset change (B1-shaped keys median z about 3), so M8.8's OCR-tolerant "
           "matcher was added as a fourth decipherment family, with alpha split four ways.",
           "- *Matcher on letters too* (2026-12-06, after the first letter controls, before the freeze and before "
           "any real score): plain letter slides found only about a third of planted B3-shaped letter-count keys, "
           "so the matcher, first run on the word streams only, was also run on the letter stream (its own null, "
           "thresholds per stream, alpha/4 shared over all three streams' candidates) and the letter controls "
           "were rerun with it. The plants are the same (same seeds).",
           "- *Matcher threshold, word streams pooled* (2026-12-06, after the nulls and controls had run, before the "
           "freeze and before any real score): fitted stream by stream, M8.8's generalized Pareto rule gave "
           "unstable thresholds on about 220 exceedances (B3: 13.8 on words h1, 5.6 on words hs, streams that "
           "differ in 0.2% of their words; the fitted shape changed sign between them). The two word streams now "
           "share one pooled null; letters keep their own. The planted controls' scores had been seen when this "
           "was decided; the per-stream values are kept in frozen.json ('unpooled_per_stream_not_used').",
           "- *Alpha-walk family separate* (before any null): the walk detector answers a construction-source "
           "claim (type B), so it has its own family at alpha = 0.01 rather than sharing the decipherment "
           "families' maximum.",
           "- *Planting rate* (before the planted controls, after a scratch probe of 15 plants per target): the rule "
           "first written took the larger of the copy-vs-copy and the McKechnie word rates (0.81); since "
           "copy-vs-copy is the sum of two copies' errors, the primary copy's own rate against McKechnie (0.53) "
           "was used instead, and 0.81 kept as a sensitivity arm; the two give the same power within 4 points.",
           "- *Letter controls rerun with the matcher*: the first letter-arm records (slides only) are kept in "
           "`controls_*.letters_v1.jsonl`; the rerun reproduces the same plants (same seeds) and adds the matcher.",
           "- *Hammer's 1225 keytext* cannot be read from Stubbs's page (it is abbreviated there); the reconstruction "
           "and the printed page are both scored.",
           "- *Section family* restricts starts only; a key starting near a section's end runs on into the text that "
           "follows, as it would in the book."]
    out += ["\n## 9. What would change the verdict\n",
            "- An earlier edition of *Select Charters* (Stubbs's own, 1870-1905), whose pagination and wording differ "
            "from Davis's 9th: it is the edition Beale could have used.",
            "- Hammer's Britannica preamble and Swindler's English versions (H255's remaining runs 1, 5-12).",
            "- A key counted with a convention not tried here (running heads, side notes or footnote numbers "
            "counted; Roman numerals as words).",
            "- Where a band is short of closed: a cleaner copy (a lower OCR rate) or a matcher with letter-level "
            "events would raise the power."]
    out += ["\n## Files\n",
            "- Code: `beale/m840_stubbs.py`, `beale/m840_run.sh`.",
            "- Data: `data/derived/stubbs_select_charters/` (`texts/`, `sections.json`, `ocr.json`, `null_*.jsonl`, "
            "`mnull/`, `controls_*.jsonl`, `proto_ref_*.npz`, `frozen.json`, `real.json`, `run.log`).",
            "- Rebuild: `.venv/bin/python -I beale/m840_stubbs.py texts`, `sections`, `ocr`; `beale/m840_run.sh` "
            "(nulls, matcher null, controls; NUMBA_NUM_THREADS=2, two processes); `freeze`; commit; `score`; "
            "`report`."]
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
    elif cmd == "controls":
        cmd_controls(sys.argv[2].split(","))
    elif cmd == "mnull":
        cmd_mnull()
    elif cmd == "freeze":
        cmd_freeze()
    elif cmd == "score":
        cmd_score()
    elif cmd == "report":
        write_report()
    else:
        raise SystemExit(__doc__)
