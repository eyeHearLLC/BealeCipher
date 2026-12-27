"""M8.7: period corpora (Evans-TCP, ECCO-TCP, Wright, DocSouth, targeted Internet Archive items, KJV).

Phase 1 (no downloads): manifest, TEI cleaner, reading-rule scanners, positive controls, null.

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.period_corpora selftest     # TEI conventions (hand-written TCP samples)
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.period_corpora null         # unit-stream null -> pre-registered thresholds
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.period_corpora control      # DoI in TCP-style TEI; verse / line keys
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.period_corpora probe|manifest   # beale.period_manifest
Phase 2 (after the manifest is approved):
    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.period_corpora scan --source evans --path data/raw/period_corpora/evans_P5
        [--kind tei|ia_txt|ia_xml|kjv_pg] [--limit N] [--targets real|control]

Scan per document: the Gutenberg scan's own score_body (quad + alpha, both hyphen conventions, z >= 7),
the letter-count scan (letter_scan.score_letters, z >= 7), and the reading rules of beale.period_units
(continuous unit scans for verse lines, paragraphs, verses and list entries; restart-per-section for
units and for words). Outputs in data/derived/period_corpora/<source>/: results.jsonl, hits.jsonl,
run.log; rerunning resumes; `touch data/derived/period_corpora/STOP` stops after the current document.
Results: results/period_corpora.{md,json}.
"""
import argparse
import json
import re
import sys
import time
import zipfile
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale import period_units as PU  # noqa: E402
from beale.gutenberg_scan import TARGETS_HS, _quad, _stats, find_hits, scan_words, score_body, triage  # noqa: E402
from beale.reading_rules import h235_book  # noqa: E402
from beale.letter_scan import (ENGLISH_MIN, TARGETS_L, ZBINS, _quad_mean, _tail_fit, encode_letters,  # noqa: E402
                               find_letter_hits, letter_stream, replace_random, score_letters)
from beale.m6_keysearch import P4, slide_scores, tokenize, word_initials  # noqa: E402
from beale.ngram import strip_gutenberg  # noqa: E402
from beale.period_tei import UNK, clean  # noqa: E402

OUT = ROOT / "data/derived/period_corpora"
RES_JSON = ROOT / "results/period_corpora.json"
STOP = OUT / "STOP"
Z_HIT = 7.0  # word / letter / alpha scans: the Gutenberg-scan family threshold (acceptance rule A1)
ALPHA_FW = 0.01


def now():
    return datetime.now().isoformat(timespec="seconds")


def _load_res():
    try:
        return json.loads(RES_JSON.read_text())
    except (OSError, ValueError):
        return {}


def _save(key, val):
    d = _load_res()
    d[key] = val
    d["updated"] = now()
    RES_JSON.write_text(json.dumps(d, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))


# =========================================================================== TCP-style TEI generator
_ALPHA = re.compile(r"^([^A-Za-z]*)([A-Za-z]+)([^A-Za-z]*)$")
GAP_LETTER = ('<gap reason="illegible" resp="#PDCC" extent="1 letter">\n                  <desc>•</desc>\n'
              '               </gap>')


def _esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Noiser:
    """Turns plain words into TCP-P5-style markup that a correct cleaner must undo exactly (same
    tokens and initials): long s, soft hyphens <g ref="char:EOLhyphen"/> (with newlines, indentation
    or a <pb/> after them), <g ref="char:EOLunhyphen"/>, hyphen + <lb break="no"/>, illegible letters
    as <gap extent="1 letter">, abbreviation strokes, <hi>, <g ref="char:punc">, and between words
    newlines, page breaks with catchwords (<fw>) and marginal notes."""

    def __init__(self, rng, level=1.0):
        self.rng, self.lv, self.page, self.k = rng, level, 0, 0
        self.n = {"eol_hyphen": 0, "eol_unhyphen": 0, "lb_break_no": 0, "gap_letter": 0, "abbr_stroke": 0,
                  "long_s": 0, "hi": 0, "punc": 0, "pb": 0, "fw": 0, "note": 0}

    def _pb(self):
        self.page += 1
        self.n["pb"] += 1
        return f'\n<pb facs="tcp:0:{self.page}" n="{self.page}"/>\n'

    def word(self, w):
        r = self.rng
        m = _ALPHA.match(w)
        if not m:
            return _esc(w)
        pre, core, suf = m.groups()
        lv = self.lv
        if len(core) >= 2 and "s" in core[:-1]:
            cs = list(core)
            for i in range(len(cs) - 1):
                if cs[i] == "s" and r.random() < 0.5 * lv:
                    cs[i] = "ſ"
                    self.n["long_s"] += 1
            core = "".join(cs)
        out = _esc(core)
        x = r.random()
        if len(core) >= 4 and x < 0.05 * lv:
            k = int(r.integers(2, len(core) - 1))
            sep = ["", "\n", "\n               ", None][int(r.integers(4))]
            out = _esc(core[:k]) + '<g ref="char:EOLhyphen"/>' + (self._pb() if sep is None else sep) + _esc(core[k:])
            self.n["eol_hyphen"] += 1
        elif len(core) >= 4 and x < 0.06 * lv:
            k = int(r.integers(2, len(core) - 1))
            out = _esc(core[:k]) + '<g ref="char:EOLunhyphen"/>\n' + _esc(core[k:])
            self.n["eol_unhyphen"] += 1
        elif len(core) >= 4 and x < 0.07 * lv:
            k = int(r.integers(2, len(core) - 1))
            out = _esc(core[:k]) + '-<lb break="no"/>' + _esc(core[k:])
            self.n["lb_break_no"] += 1
        elif len(core) >= 3 and x < 0.075 * lv:
            k = int(r.integers(1, len(core)))
            out = _esc(core[:k]) + GAP_LETTER + _esc(core[k + 1:])
            self.n["gap_letter"] += 1
        elif x < 0.08 * lv:
            j = max(core.find("mm", 1), core.find("nn", 1))
            if j >= 1:
                out = _esc(core[:j]) + '<g ref="char:cmbAbbrStroke">̄</g>' + _esc(core[j + 1:])
                self.n["abbr_stroke"] += 1
        if r.random() < 0.02 * lv:
            out = "<hi>" + out + "</hi>"
            self.n["hi"] += 1
        suf = _esc(suf)
        if suf.startswith(",") and r.random() < 0.05 * lv:
            suf = '<g ref="char:punc">▪</g>' + suf[1:]
            self.n["punc"] += 1
        return _esc(pre) + out + suf

    def sep(self, next_word):
        r = self.rng
        self.k += 1
        s = " " if r.random() > 0.05 * self.lv else "\n               "
        if self.k % 300 == 0:
            fw = ""
            if r.random() < 0.3:
                fw = f'<fw type="catch">{_esc(next_word)}</fw>'
                self.n["fw"] += 1
            s = " " + fw + self._pb()
        elif self.k % 450 == 0:
            glued = r.random() < 0.5
            s = ("" if glued else " ") + '<note place="margin">Psal. 2. 7. see the margin here</note> '
            self.n["note"] += 1
        return s

    def text(self, plain):
        ws = plain.split()
        out = []
        for i, w in enumerate(ws):
            out.append(self.word(w))
            if i + 1 < len(ws):
                out.append(self.sep(ws[i + 1]))
        return "".join(out)


TEI_HEAD = ('<?xml version="1.0" encoding="UTF-8"?>\n<TEI xmlns="http://www.tei-c.org/ns/1.0">\n<teiHeader><fileDesc>'
            '<titleStmt><title>{title}</title></titleStmt><sourceDesc><biblFull><publicationStmt><date>{date}</date>'
            '</publicationStmt></biblFull></sourceDesc></fileDesc></teiHeader>\n<text xml:lang="eng">\n')


def tei_prose(title, front, blocks, rng, level=1.0):
    """blocks: list of ("head"|"p", plain text) or ("div", type, n) / ("/div",). -> (xml, Noiser)."""
    nz = Noiser(rng, level)
    xs = [TEI_HEAD.format(title=_esc(title), date="1788"), "<front><div type=\"title_page\">\n<pb facs=\"tcp:0:0\"/>\n<p>",
          nz.text(front), "</p></div></front>\n<body>\n"]
    for b in blocks:
        if b[0] == "div":
            xs.append(f'<div type="{b[1]}" n="{b[2]}">\n')
        elif b[0] == "/div":
            xs.append("</div>\n")
        else:
            xs.append(f"   <{b[0]}>" + nz.text(b[1]) + f"</{b[0]}>\n")
    xs.append("</body>\n<back><div type=\"errata\"><p>ERRATA in the back matter.</p></div></back>\n</text>\n</TEI>\n")
    return "".join(xs), nz


def tei_bible(units, rng, level=1.0):
    """KJV verse units (period_units.units_from_kjv_pg) -> TCP-style TEI: book / chapter divs, each
    verse a <p> opened by TCP's <label type="milestone"><seg type="milestoneunit">verse </seg>N</label>
    or a TEI <milestone unit="verse"/> (alternating at random), verse text noised."""
    nz = Noiser(rng, level)
    xs = [TEI_HEAD.format(title="The Holy Bible", date="1816"), '<front><div type="title_page"><p>THE HOLY BIBLE, '
          'CONTAINING THE OLD AND NEW TESTAMENTS</p></div></front>\n<body>\n']
    cur_b = cur_c = None
    v = 0
    for u in units:
        b, c = u.section[0][2], u.section[1][2]
        if b != cur_b:
            if cur_b is not None:
                xs.append("</div>\n</div>\n")
            xs.append(f'<div type="book" n="{b}">\n<head>{_esc(getattr(u, "title", "") or "BOOK")}</head>\n')
            cur_b, cur_c = b, None
        if c != cur_c:
            if cur_c is not None:
                xs.append("</div>\n")
            xs.append(f'<div type="chapter" n="{c}">\n<head>CHAP. {c.split(":")[-1]}.</head>\n')
            cur_c, v = c, 0
        v += 1
        lab = (f'<label type="milestone">\n   <seg type="milestoneunit">verse </seg>{v}</label>\n'
               if rng.random() < 0.5 else f'<milestone unit="verse" n="{v}"/>')
        xs.append("<p>" + lab + nz.text(" ".join(u.text.split())) + "</p>\n")
    xs.append("</div>\n</div>\n</body>\n</text>\n</TEI>\n")
    return "".join(xs), nz


def tei_poem(books, rng, level=1.0):
    """books: [(name, [lines])] -> TCP-style TEI with <lg><l>."""
    nz = Noiser(rng, level)
    xs = [TEI_HEAD.format(title="Paradise lost", date="1793"), "<body>\n"]
    for k, (name, lines) in enumerate(books):
        xs.append(f'<div type="book" n="{k + 1}">\n<head>{_esc(name)}</head>\n<lg>\n')
        for ln in lines:
            xs.append("   <l>" + nz.text(ln) + "</l>\n")
        xs.append("</lg>\n</div>\n")
    xs.append("</body>\n</text>\n</TEI>\n")
    return "".join(xs), nz


# =========================================================================== local texts
def _read(rel):
    return strip_gutenberg((ROOT / rel).read_text(errors="ignore"))


def kjv_units():
    return PU.units_from_kjv_pg((ROOT / "data/corpus/gutenberg/pg10.txt").read_text(errors="ignore"))


def paradise_lost_books():
    t = _read("data/corpus/keys/pg26.txt")
    marks = [m for m in re.finditer(r"(?m)^Book [IVX]+\s*$", t)]
    out = []
    for k, m in enumerate(marks):
        end = marks[k + 1].start() if k + 1 < len(marks) else len(t)
        lines = [ln.strip() for ln in t[m.end():end].splitlines() if ln.strip()]
        out.append((m.group().strip(), lines))
    return out


def doi_beale_words():
    """Beale's numbered DoI as a word sequence (entry n = Beale's word n), compounds re-joined with
    a hyphen where the 1885 print has them (self-evident = 78-79, fellow-citizens = 919-920), so that
    a hyphenated-as-two count reproduces Beale's numbering and a hyphenated-as-one count does not."""
    d = json.loads((ROOT / "data/derived/doi_beale.json").read_text())
    w = [e["word"] for e in d["words"]]
    out, i = [], 0
    while i < len(w):
        if i + 1 in (78, 919):
            out.append(w[i] + "-" + w[i + 1])
            i += 2
        else:
            out.append(w[i])
            i += 1
    return out


def b2_plain():
    C = S.load_ciphers()
    return np.array([ord(x) - 97 for x in S.decode(C["B2"], S.load_doi()[0]) if "a" <= x <= "z"], np.int64)


def english_passages(n, k, rng, rel="data/corpus/gutenberg/pg1342.txt"):
    L = letter_stream((ROOT / rel).read_text(errors="ignore"))
    out = []
    while len(out) < k:
        a = int(rng.integers(5_000, len(L) - n - 5_000))
        p = L[a: a + n]
        if _quad_mean(p) >= ENGLISH_MIN:
            out.append(p)
    return out


# =========================================================================== null and thresholds
def null_streams():
    kjv_tei, _ = tei_bible(kjv_units(), np.random.default_rng(11))
    kv = PU.units_from_doc(clean(kjv_tei), "verse")
    pl_tei, _ = tei_poem(paradise_lost_books(), np.random.default_rng(12))
    pl = PU.units_from_doc(clean(pl_tei), "l")
    wp = [p for p in re.split(r"\n\s*\n", _read("data/corpus/keys/pg2600.txt")) if p.strip()]
    pu = [u for u in (PU._mk(p, (), 0) for p in wp) if u]
    return {"kjv_verses": PU.initials(kv), "paradise_lost_lines": PU.initials(pl), "war_and_peace_paragraphs": PU.initials(pu)}


def _fit(h, n_total):
    """letter_scan._tail_fit, starting the fit at z = 3.0, or lower for streams too light-tailed to
    have 20 null starts above 3 (the KJV verse stream)."""
    for lo in (3.0, 2.5, 2.0, 1.5):
        h_ = np.asarray(h)
        edges = ZBINS[:-1]
        if int(h_[edges >= lo].sum()) >= 40:
            return _tail_fit(h_, n_total, lo=lo)
    return _tail_fit(np.asarray(h), n_total, lo=1.0)


def _thr_from(hists, n):
    """max over streams of max(Gaussian-tail, exponential-tail) z at expected null exceedances 0.01 in n."""
    best = 0.0
    for h in hists.values():
        f = _fit(h, max(n, 1) / ALPHA_FW)
        best = max(best, f["gauss_fit"]["z_at_1_over_N"], f["exp_fit"]["z_at_1_over_N"])
    return round(best, 3)


def run_null(n_shuffles=300, seed=5):
    """Shuffled B3 / B1 part 2 (no key can exist) against verse, line and paragraph streams: per
    stream, the histogram of per-start z and the per-run max z; tail fits per stream -> thresholds
    for the unit families as the maximum over stream types (the verse stream, whose initials are
    dominated by 'a' and 't', has a lighter tail than line or paragraph streams)."""
    t0 = time.time()
    rng = np.random.default_rng(seed)
    streams = null_streams()
    res = {"n_shuffles": n_shuffles, "streams": {k: PU.stream_stats(v) for k, v in streams.items()}, "targets": {}}
    hists_all = {}
    for name, c0 in TARGETS_L.items():
        per, hists = {}, {}
        for sk, U in streams.items():
            if len(U) < int(c0.max()) + 100:
                continue
            hist = np.zeros(len(ZBINS) - 1, np.int64)
            mx = []
            for _ in range(n_shuffles):
                c = rng.permutation(c0)
                sc = slide_scores(U, c, P4)
                st = _stats(sc)
                z = (sc - st["mean"]) / (st["sd"] + 1e-12)
                hist += np.histogram(np.clip(z, ZBINS[0], ZBINS[-1] - 1e-6), ZBINS)[0]
                mx.append(st["z"])
            mx = np.array(mx)
            n_st = len(U) - int(c0.max()) + 1
            f = _fit(hist, 1e6 / ALPHA_FW)
            per[sk] = {"n_starts": n_st, "pooled_starts": int(hist.sum()), "max_z_median": round(float(np.median(mx)), 3),
                       "max_z_p95": round(float(np.quantile(mx, 0.95)), 3), "max_z_max": round(float(mx.max()), 3),
                       "sqrt_2lnN": round(float(np.sqrt(2 * np.log(n_st))), 3), "fit_range": f["fit_range"],
                       "empirical": f["empirical"], "gauss_fit": f["gauss_fit"], "exp_fit": f["exp_fit"]}
            hists[sk] = hist
        hists_all[name] = {k: v.tolist() for k, v in hists.items()}
        res["targets"][name] = {
            "per_stream": per,
            "continuous_threshold_by_total_starts": {f"{N:.0e}": _thr_from(hists, N) for N in (1e5, 1e6, 1e7, 1e8, 1e9)},
            "restart_threshold_by_n_hypotheses": {str(n): _thr_from(hists, n) for n in (10, 100, 1000, 10000, 100000)}}
    res["secs"] = round(time.time() - t0, 1)
    res["rule"] = ("Pre-registered before any real cipher is scored on a period corpus. Continuous unit scans (verse, line, "
                   "paragraph, entry streams): threshold T = the largest, over the three null stream types, of the Gaussian- "
                   "and exponential-tail z at which the expected number of null exceedances in N starts is 0.01, with N = "
                   "all unit starts actually scanned in phase 2 (all streams, both targets). Restart scans (unit or word "
                   "counts restarting per section): the same fit with N = the number of qualifying (section, target, "
                   "convention) hypotheses; the fit grid starts at z = 4.0, which is therefore a floor. Word, letter and "
                   "alpha scans keep the Gutenberg-scan threshold z >= 7.0; slip refinement keeps drift_refine's gain "
                   "thresholds for the actual K. Hits must then pass the acceptance rule's A2-A7.")
    _save("null", res)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "null_hist.json").write_text(json.dumps(hists_all))
    return res


def threshold_stream(stream, n, target="B3", floor=4.0):
    """Family threshold from one stream type's own null (e.g. the KJV verse family)."""
    h = json.loads((OUT / "null_hist.json").read_text())[target][stream]
    return max(floor, _thr_from({stream: np.asarray(h)}, n))


def threshold(kind, n, target="B3"):
    """Pre-registered family threshold from the stored null (kind: "continuous", n = total unit
    starts; "restart", n = qualifying hypotheses)."""
    h = json.loads((OUT / "null_hist.json").read_text())[target]
    return _thr_from({k: np.asarray(v) for k, v in h.items()}, n)


# =========================================================================== controls
def control_doi(seed=1, level=1.0):
    """The DoI (Beale's numbering, compounds hyphenated as printed) buried at a paragraph boundary
    near word 50,000 of the Federalist, everything rendered as TCP-style TEI with markup noise, then
    cleaned and scanned exactly as phase 2 will scan a TCP text. Two keys:
      Beale convention  B2 itself (numbered with hyphenated words as two)   -> must be found with split_hyphens=True
      one-word hyphens  B2's plaintext re-encoded on the same DoI counted with hyphenated words as one
                        (numbers drawn to follow B2's)                      -> must be found with split_hyphens=False"""
    rng = np.random.default_rng(seed)
    host = _read("data/corpus/gutenberg/pg1404.txt")
    paras = [" ".join(p.split()) for p in re.split(r"\n\s*\n", host) if p.strip()]
    cum, k = 0, 0
    while cum < 50_000:
        cum += len(tokenize(paras[k]))
        k += 1
    front = "THE FEDERALIST: A COLLECTION OF ESSAYS, WRITTEN IN FAVOR OF THE NEW CONSTITUTION, AS AGREED UPON BY THE FEDERAL CONVENTION"
    head = "IN CONGRESS, JULY 4, 1776. A DECLARATION BY THE REPRESENTATIVES OF THE UNITED STATES OF AMERICA"
    doi = " ".join(doi_beale_words())
    blocks = [("p", p) for p in paras[:k]] + [("div", "document", "doi"), ("head", head), ("p", doi), ("/div",)] + \
             [("p", p) for p in paras[k:]]
    xml, nz = tei_prose("The Federalist (synthetic TCP control)", front, blocks, rng, level)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "control_doi_tcp.xml").write_text(xml)
    plain = " ".join([front] + paras[:k] + [head, doi] + paras[k:] + ["ERRATA in the back matter."])
    before = " ".join([front] + paras[:k] + [head])
    res = {"host": "Federalist (pg1404, local)", "noise": nz.n, "xml_bytes": len(xml.encode())}
    C = S.load_ciphers()
    b2 = np.asarray(C["B2"], np.int64)
    Wd1 = word_initials(doi, split_hyphens=False)
    c1, miss = encode_letters(Wd1, b2_plain()[: len(b2)], b2, rng)
    res["one_word_key"] = {"n": int(len(c1)), "absent_letters": int(miss), "max": int(c1.max())}
    for eol in ("join", "hyphen", "auto"):
        doc = clean(xml, eol=eol)
        text = doc.text()
        r_e = {"n_notes": len(doc.notes), "stats": {k2: v for k2, v in doc.stats.items() if not k2.startswith("g:")}}
        for hs in (True, False):
            Wc, Wp = word_initials(text, hs), word_initials(plain, hs)
            true = len(tokenize(before, hs)) + 1
            lab = "hyph2" if hs else "hyph1"
            r_e[lab] = {"n_words_clean": int(len(Wc)), "n_words_plain": int(len(Wp)),
                        "initials_identical": bool(len(Wc) == len(Wp) and np.array_equal(Wc, Wp)),
                        "initials_agree_frac": round(float(np.mean(Wc[:min(len(Wc), len(Wp))] == Wp[:min(len(Wc), len(Wp))])), 6),
                        "true_start": true}
            for key, c in (("B2_beale_key", b2), ("one_word_key", c1)):
                st = _quad(np.ascontiguousarray(Wc, np.int64), c)
                r_e[lab][key] = {"z": st["z"], "start": st["start"], "found_at_true_start": bool(st["start"] == true),
                                 "found_at_z7": bool(st["start"] == true and st["z"] >= Z_HIT), "top3": st["top3"]}
        res[f"eol_{eol}"] = r_e
    # the same text through the Gutenberg scan's own entry point (both hyphen conventions)
    doc = clean(xml)
    W = word_initials(doc.text())
    fields = scan_words(W, {"quad": {"B2": b2, "one_word_key": c1}})
    res["via_scan_words_hyph1"] = {k2: {"z": v["z"], "start": v["start"]} for k2, v in fields["quad"].items()}
    Wh = word_initials(doc.text(), True)
    fields = scan_words(Wh, {"quad": {"B2": b2, "one_word_key": c1}})
    res["via_scan_words_hyph2"] = {k2: {"z": v["z"], "start": v["start"]} for k2, v in fields["quad"].items()}
    return res


def _encode_trials(U, true_starts, refs, rng, fracs, plains_fn, max_trials):
    """Bury unit-index keys at the given starts; -> list of trial dicts (continuous scan)."""
    rows = []
    for name, ref in refs.items():
        maxc, n = int(ref.max()), len(ref)
        for s0 in true_starts[:max_trials]:
            if s0 + maxc > len(U):
                continue
            for ptype, plain in plains_fn(n):
                c0, miss = encode_letters(U[s0:], plain, ref, rng)
                for f in fracs:
                    c = replace_random(c0, f, rng, maxc) if f else c0
                    sc = slide_scores(U, c, P4)
                    st = _stats(sc)
                    rows.append({"target": name, "plain": ptype, "replace": f, "absent": int(miss),
                                 "frac_correct": round(float(np.mean(U[s0 + c - 1] == plain)), 3),
                                 "z_best": st["z"], "best_is_true": bool(st["start"] - 1 == s0),
                                 "z_true": round(float((sc[s0] - st["mean"]) / (st["sd"] + 1e-12)), 3), "n_starts": st["n_starts"]})
    return rows


def _summ(rows, thr):
    out = {}
    for key in sorted({(r["target"], r["replace"]) for r in rows}):
        rr = [r for r in rows if (r["target"], r["replace"]) == key]
        out[f"{key[0]}|replace={key[1]}"] = {
            "n": len(rr), "median_frac_correct": round(float(np.median([r["frac_correct"] for r in rr])), 3),
            "median_z_true": round(float(np.median([r["z_true"] for r in rr])), 2),
            "min_z_true": round(float(np.min([r["z_true"] for r in rr])), 2),
            "best_is_true": round(float(np.mean([r["best_is_true"] for r in rr])), 3),
            **{f"detected_at_{t}": round(float(np.mean([r["best_is_true"] and r["z_true"] >= (thr[t][key[0]] if isinstance(thr[t], dict) else thr[t])
                                                        for r in rr])), 3) for t in thr}}
    return out


def control_units(seed=2, n_trials=12, fracs=(0.0, 0.1, 0.2, 0.3)):
    """Verse- and line-indexed keys in TCP-style TEI: (1) the cleaner must give back exactly the
    verse / line initials of the source; (2) a message keyed to verse (line) initials, counted
    continuously from a random start, must be found at that start by the continuous scanner; (3) a
    message keyed with the count restarting at a book's first verse must be found in that book by
    the restart scanner."""
    rng = np.random.default_rng(seed)
    b2p = b2_plain()

    def plains(n):
        return [("B2", b2p[:n])] + [("english", p) for p in english_passages(n, 1, rng)]
    res = {}
    # thresholds used for the detection rates (from the stored null)
    thr_c = {"z7": 7.0}
    try:
        thr_c["T_pooled_1e6"] = {t: threshold("continuous", 1e6, t) for t in TARGETS_L}
        thr_c["T_pooled_1e7"] = {t: threshold("continuous", 1e7, t) for t in TARGETS_L}
        n_kjv = sum(31102 - int(c.max()) + 1 for c in TARGETS_L.values())  # the KJV verse family (canon, pg10)
        thr_kjv = thr_c | {"T_kjv_family": {t: threshold_stream("kjv_verses", n_kjv, t) for t in TARGETS_L}}
        res["kjv_verse_family"] = {"n_starts": n_kjv, "thresholds": thr_kjv["T_kjv_family"],
                                   "rule": "null = shuffled targets on the KJV verse stream itself; floor 4.0"}
    except OSError:
        thr_kjv = thr_c
    # ---- KJV verses
    src = kjv_units()
    xml, nz = tei_bible(src, rng)
    (OUT / "control_kjv_tcp.xml").write_text(xml)
    doc = clean(xml)
    vu = PU.units_from_doc(doc, "verse")
    U = PU.initials(vu)
    U0 = PU.initials(src)
    res["kjv_roundtrip"] = {"n_source_verses": len(src), "n_clean_verses": len(vu), "noise": nz.n,
                            "initials_identical": bool(len(U) == len(U0) and np.array_equal(U, U0)),
                            "stream": PU.stream_stats(U)}
    starts = [int(x) for x in rng.integers(0, len(U) - 3000, n_trials)]
    rows = _encode_trials(U, starts, TARGETS_L, rng, fracs, plains, n_trials)
    res["kjv_continuous"] = _summ(rows, thr_kjv)
    # restart per book (B3 shape only: no KJV book has 2,906 verses)
    secs = PU.section_starts(vu, 0)
    ref = TARGETS_L["B3"]
    elig = [(k, s, n) for k, s, n in secs if n >= int(ref.max())]
    S_hyp = len(elig)
    try:
        thr_r = {"T_restart": threshold("restart", S_hyp)}
    except OSError:
        thr_r = {"T_restart": 4.5}
    rr = []
    for k, s0, n in elig:
        for ptype, plain in plains(len(ref)):
            c0, miss = encode_letters(U[s0:], plain, ref, rng)
            for f in fracs:
                c = replace_random(c0, f, rng, int(ref.max())) if f else c0
                r = PU.restart_scan(U, c, secs)
                rr.append({"target": "B3", "replace": f, "plain": ptype, "book": k[2],
                           "frac_correct": round(float(np.mean(U[s0 + c - 1] == plain)), 3),
                           "best_is_true": r["best_section"] == str(k), "z_true": r["z"][r["sections"].index(str(k))],
                           "best_z": r["best_z"]})
    res["kjv_restart_rows"] = rr
    res["kjv_restart"] = {"n_sections_qualifying": S_hyp, "threshold": thr_r["T_restart"],
                          "summary": {f"replace={f}": {
                              "n": len([r for r in rr if r["replace"] == f]),
                              "median_frac_correct": round(float(np.median([r["frac_correct"] for r in rr if r["replace"] == f])), 3),
                              "median_z_true": round(float(np.median([r["z_true"] for r in rr if r["replace"] == f])), 2),
                              "min_z_true": round(float(np.min([r["z_true"] for r in rr if r["replace"] == f])), 2),
                              "best_is_true": round(float(np.mean([r["best_is_true"] for r in rr if r["replace"] == f])), 3),
                              "detected": round(float(np.mean([r["best_is_true"] and r["z_true"] >= thr_r["T_restart"]
                                                               for r in rr if r["replace"] == f])), 3)} for f in fracs}}
    # ---- Paradise Lost lines
    books = paradise_lost_books()
    xml, nz = tei_poem(books, rng)
    (OUT / "control_pl_tcp.xml").write_text(xml)
    lu = PU.units_from_doc(clean(xml), "l")
    L0 = [u for u in (PU._mk(ln, (), 0) for _, lines in books for ln in lines) if u]
    UL, UL0 = PU.initials(lu), PU.initials(L0)
    res["pl_roundtrip"] = {"n_source_lines": len(L0), "n_clean_lines": len(lu), "noise": nz.n,
                           "initials_identical": bool(len(UL) == len(UL0) and np.array_equal(UL, UL0)),
                           "stream": PU.stream_stats(UL)}
    starts = [int(x) for x in rng.integers(0, len(UL) - 3000, n_trials)]
    rows = _encode_trials(UL, starts, TARGETS_L, rng, fracs, plains, n_trials)
    res["pl_continuous"] = _summ(rows, thr_c)
    res["thresholds_used"] = thr_kjv | thr_r
    return res


def run_controls():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    res = {"doi_in_tcp": control_doi(), "units": control_units()}
    res["secs"] = round(time.time() - t0, 1)
    _save("controls", res)
    return res


# =========================================================================== phase 2 scan
def iter_docs(path, kind):
    """-> (doc_id, raw text). tei: *.xml files and the *.xml members of zips (read in place, never
    extracted); ia_xml / ia_txt: *_djvu.xml / *_djvu.txt files; kjv_vpl: the *_vpl.txt member of the
    eBible zip; kjv_pg: the given Gutenberg file. Metadata files next to the texts are skipped."""
    p = Path(path)
    files = [p] if p.is_file() else sorted(x for x in p.rglob("*") if x.is_file())
    for f in files:
        if f.name.endswith(".part"):
            continue
        if kind == "tei" and f.suffix == ".zip":
            with zipfile.ZipFile(f) as z:
                for nm in sorted(z.namelist()):
                    if nm.lower().endswith(".xml") and not nm.endswith("/"):
                        yield Path(nm).name.split(".")[0], z.read(nm).decode("utf-8", errors="replace")
        elif kind == "tei" and f.suffix.lower() == ".xml":
            yield f.stem.split(".")[0], f.read_text(encoding="utf-8", errors="replace")
        elif kind == "ia_xml" and f.name.endswith("_djvu.xml"):
            yield f.parent.name, f.read_text(encoding="utf-8", errors="replace")
        elif kind == "ia_txt" and f.name.endswith("_djvu.txt") and not list(f.parent.glob("*_djvu.xml")):
            yield f.parent.name, f.read_text(encoding="utf-8", errors="replace")  # items with _djvu.xml are read from it
        elif kind == "html_avalon" and f.name.endswith((".asp", ".htm", ".html")):
            yield f.name.rsplit(".", 1)[0], f.read_bytes().decode("cp1252", errors="replace")
        elif kind == "kjv_vpl" and f.suffix == ".zip":
            with zipfile.ZipFile(f) as z:
                for nm in z.namelist():
                    if nm.endswith("_vpl.txt"):
                        yield Path(nm).stem, z.read(nm).decode("utf-8", errors="replace")
        elif kind == "kjv_pg" and f.suffix == ".txt":
            yield f.stem, f.read_text(encoding="utf-8", errors="ignore")


_LANG = re.compile(r"<(?:\w+:)?text\b[^>]*\blang\s*=\s*[\"']([^\"']+)", re.I)
_LANG2 = re.compile(r"<(?:\w+:)?language\b[^>]*\bident\s*=\s*[\"']([^\"']+)", re.I)


def prepare(raw, kind="tei", eol="join", units=True):
    """Raw document -> (running text for word / letter scans, CleanDoc or None, {unit kind: units}, meta)."""
    if kind == "tei":
        doc = clean(raw, eol=eol)
        us = {k: PU.units_from_doc(doc, k, parts=("front", "body", "back", "other")) for k in ("l", "p", "verse", "item")} if units else {}
        meta = dict(doc.meta, n_notes=len(doc.notes), gap_unknown=sum(1 for k, _, _ in doc.markers if k == "gap_unknown"))
        m = _LANG.search(raw) or _LANG2.search(raw)
        if m:
            meta["lang"] = m.group(1)
        meta["eol_breaks"] = int(sum(v for k, v in doc.stats.items() if k in ("eol_hyphen", "eol_unhyphen", "eol_bar")
                                     or k.startswith("break_no_")))
        text = doc.text()
        if units and "docsouth.unc.edu/dtds" in raw[:400]:
            # DocSouth keys the printed line breaks: one unit per printed line (body only, numerals-only lines dropped)
            body = doc.text(parts=("body",))
            us["line"] = [u for u in (PU._mk(ln, (), 0) for ln in body.split("\n")) if u]
        return text, doc, us, meta
    if kind == "ia_xml":
        pages = PU.djvu_xml_pages(raw)
        return PU.ocr_running_text(pages, eol=eol), None, ({"line": PU.units_from_djvu_xml(raw)} if units else {}), {}
    if kind == "ia_txt":
        return PU.ocr_running_text(raw, eol=eol), None, ({"line": PU.units_from_lines(raw)} if units else {}), {}
    if kind == "kjv_pg":
        return strip_gutenberg(raw), None, ({"verse": PU.units_from_kjv_pg(raw)} if units else {}), {}
    if kind == "html_avalon":
        t = avalon_text(raw)
        paras = [ln for ln in t.split("\n") if ln.strip()]
        us = {"p": [u for u in (PU._mk(x, (), 0) for x in paras) if u]} if units else {}
        return t, None, us, {"title": (re.search(r"<title>(.*?)</title>", raw, re.S | re.I) or [None, ""])[1].strip()[:200]}
    if kind == "kjv_vpl":
        vu = PU.units_from_vpl(raw)
        return "\n".join(u.text for u in vu), None, ({"verse": vu} if units else {}), {}
    raise ValueError(kind)


def avalon_text(raw):
    """Avalon Project page -> the document's text: from the document-title block to the closing
    site menu; block tags become new lines; navigation chrome, scripts and the bottom menu dropped."""
    import html as _h
    a = raw.find('class="document-title"')
    a = raw.rfind("<div", 0, a) if a >= 0 else 0
    menus = [m.start() for m in re.finditer(r'<table class="site-menu"', raw)]
    b = menus[-1] if menus and menus[-1] > a else len(raw)
    t = raw[a:b]
    t = re.sub(r"(?is)<(script|style).*?</\1>", " ", t)
    t = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</h\d>|</li>|</tr>|<p\b[^>]*>|<hr\b[^>]*>", "\n", t)
    t = _h.unescape(re.sub(r"<[^>]+>", " ", t))
    i = t.rfind("Source:")
    if i > 0.6 * len(t):  # Avalon's bibliographic source note is editorial
        t = t[:i]
    return re.sub(r"[ \t]+", " ", t)


RESTART_LEVELS = (0, 1, 2)


def _word_sections(doc, hs, lvl):
    return PU.word_section_starts(doc, ("front", "body", "back", "other"), lvl, hs) if doc is not None else []


def null_family(source, path, kind="tei", eol="join", seed=7, budget=3_000_000, max_shuffles=300):
    """Phase 2, BEFORE any real target is scored on `source`: the null of each scan family on the
    family's own streams (shuffled B3 / B1 part 2, which no key can fit), the family sizes (unit
    starts; qualifying restart hypotheses) and the resulting thresholds, written to
    data/derived/period_corpora/<source>/thresholds.json. Families: unit_<kind>_cont,
    unit_<kind>_restart, word_restart (hyphenated = 1 and = 2 words). Word, letter and alpha scans
    are not here: they keep the Gutenberg-scan threshold z >= 7. Two streaming passes: sizes, then
    k = min(300, ceil(budget / family starts)) shuffles per stream and target."""
    t0 = time.time()
    rng = np.random.default_rng(seed)
    fam = {}

    def F(name):
        return fam.setdefault(name, {"hist": {t: np.zeros(len(ZBINS) - 1, np.int64) for t in TARGETS_L},
                                     "n": {t: 0 for t in TARGETS_L}, "null_starts": {t: 0 for t in TARGETS_L}})
    n_docs = 0
    for doc_id, raw in iter_docs(path, kind):  # pass 1: family sizes
        n_docs += 1
        text, doc, unit_sets, _ = prepare(raw, kind, eol)
        for uk, units in unit_sets.items():
            if len(units) < 975:
                continue
            fc, fr = F(f"unit_{uk}_cont"), F(f"unit_{uk}_restart")
            for t, c0 in TARGETS_L.items():
                m = int(c0.max())
                if len(units) >= m:
                    fc["n"][t] += len(units) - m + 1
                    for lvl in RESTART_LEVELS:
                        fr["n"][t] += sum(1 for k, _, n in PU.section_starts(units, lvl) if k is not None and n >= m)
        if doc is not None:
            fw = F("word_restart")
            for hs in (False, True):
                secs = [n for lvl in RESTART_LEVELS for _, _, n in _word_sections(doc, hs, lvl)]
                for t, c0 in TARGETS_L.items():
                    fw["n"][t] += sum(1 for n in secs if n >= int(c0.max()))
    for doc_id, raw in iter_docs(path, kind):  # pass 2: nulls on the family's own streams
        text, doc, unit_sets, _ = prepare(raw, kind, eol)
        for uk, units in unit_sets.items():
            if len(units) < 975:
                continue
            U = PU.initials(units)
            fc = fam[f"unit_{uk}_cont"]
            for t, c0 in TARGETS_L.items():
                if len(U) < int(c0.max()) or not fc["n"][t]:
                    continue
                k = int(min(max_shuffles, max(1, np.ceil(budget / fc["n"][t]))))
                for _ in range(k):
                    sc = slide_scores(U, rng.permutation(c0), P4)
                    z = (sc - sc.mean()) / (sc.std() + 1e-12)
                    fc["hist"][t] += np.histogram(np.clip(z, ZBINS[0], ZBINS[-1] - 1e-6), ZBINS)[0]
                    fc["null_starts"][t] += len(z)
        if doc is not None and "word_restart" in fam:
            fw = fam["word_restart"]
            for hs in (False, True):
                if all(fw["null_starts"][t] >= budget for t in TARGETS_L):
                    break
                W = np.ascontiguousarray(word_initials(text, hs), np.int64)
                for t, c0 in TARGETS_L.items():
                    if len(W) < int(c0.max()) or fw["null_starts"][t] >= budget:
                        continue
                    sc = slide_scores(W, rng.permutation(c0), P4)
                    z = (sc - sc.mean()) / (sc.std() + 1e-12)
                    fw["hist"][t] += np.histogram(np.clip(z, ZBINS[0], ZBINS[-1] - 1e-6), ZBINS)[0]
                    fw["null_starts"][t] += len(z)
    out = {"source": source, "kind": kind, "eol": eol, "n_docs": n_docs, "t": now(), "secs": round(time.time() - t0, 1),
           "alpha_fw": ALPHA_FW, "budget": budget, "families": {},
           "rule": "threshold = max(4.0, max over Gaussian / exponential tail fits of z at expected null exceedances 0.01 "
                   "over N_family = all starts or hypotheses of the family, both targets)"}
    for name, f in fam.items():
        restart = name.endswith("restart")
        N = sum(f["n"].values())  # family-wise over both targets
        hists = {t: h for t, h in f["hist"].items() if h.sum() > 0}
        src = name
        if not hists:  # restart families take the null of the matching continuous family
            src = name.replace("_restart", "_cont")
            base = fam.get(src, {}).get("hist", {})
            hists = {t: h for t, h in base.items() if h.sum() > 0}
        thr = {t: (max(4.0, _thr_from({t: hists[t]}, N)) if t in hists and N else None) for t in TARGETS_L}
        out["families"][name] = {"n_hypotheses_or_starts": f["n"], "N_family": N, "null_starts": f["null_starts"],
                                 "null_from": src, "threshold": thr, "kind": "restart" if restart else "continuous"}
    d = OUT / source
    d.mkdir(parents=True, exist_ok=True)
    (d / "path.txt").write_text(str(path))
    (d / "thresholds.json").write_text(json.dumps(out, indent=1))
    (d / "null_hist.json").write_text(json.dumps({k: {t: h.tolist() for t, h in f["hist"].items()} for k, f in fam.items()}))
    return out


def _thresholds(source):
    p = OUT / source / "thresholds.json"
    return json.loads(p.read_text()) if p.exists() else None


def scan_doc(doc_id, raw, kind="tei", targets="real", eol="join", thr=None):
    """One document -> (record, hits). Word scans: gutenberg_scan.score_body (both hyphen
    conventions, quad + alpha, z >= 7); letter scan (z >= 7); unit scans (continuous and restart per
    section) and word counts restarting per section, tagged against the family thresholds `thr`
    (from null_family, fixed before this scan)."""
    t0 = time.time()
    rec = {"id": doc_id, "kind": kind, "eol": eol, "t": now()}
    hits = []
    text, doc, unit_sets, meta = prepare(raw, kind, eol)
    if meta:
        rec["meta"] = meta
    title = (meta or {}).get("title", "")
    if targets == "control":
        C = S.load_ciphers()
        tq = {"quad": {"B2": np.asarray(C["B2"], np.int64)}}
        W = word_initials(text)
        rec["n_words"] = int(len(W))
        rec["quad"] = {k: {"z": v["z"], "start": v["start"]} for k, v in scan_words(W, tq)["quad"].items()}
        Wh = word_initials(text, True)
        rec["quad_hs"] = {k: {"z": v["z"], "start": v["start"]} for k, v in scan_words(Wh, tq)["quad"].items()}
        rec["secs"] = round(time.time() - t0, 2)
        return rec, []
    fams = (thr or {}).get("families", {})

    def T(fam_name, t):
        v = fams.get(fam_name, {}).get("threshold", {}).get(t)
        return v if v is not None else 7.0  # no null for this family: fall back to the scan threshold

    fields, h = score_body(doc_id, title, text)
    rec.update(fields)
    hits += h
    # third convention: every encoded line-end break separates the pieces (with hyphenated words as two)
    if kind in ("tei", "ia_xml", "ia_txt") and rec.get("status") != "too_short" and \
            (kind != "tei" or (meta or {}).get("eol_breaks", 0) > 0):
        text3 = prepare(raw, kind, "split", units=False)[0]
        W3 = word_initials(text3, split_hyphens=True)
        if len(W3) != rec.get("n_words_hs", rec.get("n_words")):
            rec["n_words_eol"] = int(len(W3))
            sh = scan_words(W3, TARGETS_HS)
            rec["quad_eol"], rec["alpha_eol"] = sh["quad"], sh["alpha"]
            for x in find_hits(doc_id, title, W3, sh, lambda: tokenize(text3, split_hyphens=True), targets=TARGETS_HS):
                x["hyphens"] = "split_eol"
                hits.append(x)
    # H235 (M8.4b's item-number detector, pre-registered there): runs of >= 300 numbered items
    if kind != "kjv_pg" and kind != "kjv_vpl":
        try:
            rows = h235_book(text, np.random.default_rng(235))
        except Exception as ex:  # keep the record; note the failure
            rows = [{"error": repr(ex)[:200]}]
        if rows:
            rec["h235"] = rows
    xt = text.replace(UNK, "x")
    L = letter_stream(xt)
    rec["n_letters"] = int(len(L))
    if len(L) >= 975:
        ls = score_letters(L)
        rec["letters"] = ls["quad"]
        hits += [dict(x, stat="letters_quad") for x in find_letter_hits(doc_id, title, xt, L, ls)]
    rec["units"] = {}
    for uk, units in unit_sets.items():
        if len(units) < 975:
            rec["units"][uk] = {"n": len(units)}
            continue
        U = PU.initials(units)
        ur = {"n": len(units), "cont": {}, "restart": {}}
        fam_c, fam_r = f"unit_{uk}_cont", f"unit_{uk}_restart"
        for t, r in PU.scan_stream(U, TARGETS_L)["quad"].items():
            if r is None:
                continue
            ur["cont"][t] = {"z": r["z"], "start": r["start"], "n_starts": r["n_starts"]}
            if r["z"] >= min(T(fam_c, t), 5.0):  # candidates near the threshold are logged too
                dec = PU.decode_at(U, TARGETS_L[t], r["start"])
                span = U[r["start"] - 1: r["start"] - 1 + int(TARGETS_L[t].max())]
                hits.append({"id": doc_id, "title": title, "stat": fam_c, "target": t, "z": r["z"],
                             "threshold": T(fam_c, t), "above_threshold": bool(r["z"] >= T(fam_c, t)),
                             "start_unit": r["start"], "decoded": PU.letters(dec[:120]),
                             "first_words": " ".join(u.first_word for u in units[r["start"] - 1: r["start"] + 19]),
                             **PU.unit_triage(dec, span), "t": now()})
        for lvl in RESTART_LEVELS:
            secs = [s_ for s_ in PU.section_starts(units, lvl) if s_[0] is not None]
            if not secs:
                continue
            for t, c in TARGETS_L.items():
                r = PU.restart_scan(U, c, secs)
                if not r.get("n_sections"):
                    continue
                ur["restart"][f"L{lvl}_{t}"] = {k: r[k] for k in ("n_sections", "best_z", "best_section", "best_start")}
                if r["best_z"] >= min(T(fam_r, t), 4.0):
                    dec = PU.decode_at(U, c, r["best_start"])
                    hits.append({"id": doc_id, "title": title, "stat": fam_r + f"_L{lvl}", "target": t, "z": r["best_z"],
                                 "threshold": T(fam_r, t), "above_threshold": bool(r["best_z"] >= T(fam_r, t)),
                                 "section": r["best_section"], "decoded": PU.letters(dec[:120]),
                                 **PU.unit_triage(dec, U[r["best_start"] - 1: r["best_start"] - 1 + int(c.max())]), "t": now()})
        rec["units"][uk] = ur
    if doc is not None:  # word counts restarting per section: a subset of the sliding starts, small family
        rec["word_restart"] = {}
        for hs in (False, True):
            W = np.ascontiguousarray(word_initials(text, hs), np.int64)
            for t, c in TARGETS_L.items():
                m = int(c.max())
                el = [(k, s_) for lvl in RESTART_LEVELS for k, s_, n in _word_sections(doc, hs, lvl) if n >= m]
                if not el or len(W) < m:
                    continue
                zs = PU.z_at(slide_scores(W, c, P4), [s_ for _, s_ in el])
                b = int(np.argmax(zs))
                key = f"{'hs' if hs else 'h1'}_{t}"
                rec["word_restart"][key] = {"n_sections": len(el), "best_z": round(zs[b], 3), "best_start": el[b][1] + 1,
                                            "section": str(el[b][0])}
                if zs[b] >= min(T("word_restart", t), 4.0):
                    s0 = el[b][1]
                    hits.append({"id": doc_id, "title": title, "stat": "word_restart", "hyphens": "split" if hs else "joined",
                                 "target": t, "z": round(zs[b], 3), "threshold": T("word_restart", t),
                                 "above_threshold": bool(zs[b] >= T("word_restart", t)), "start": s0 + 1,
                                 "section": str(el[b][0]), "decoded": PU.letters(W[s0 + c - 1][:120]),
                                 **triage(W[s0 + c - 1], tokenize(text, hs)[s0: s0 + m]), "t": now()})
    rec["n_hits"] = len(hits)
    rec["secs"] = round(time.time() - t0, 2)
    return rec, hits


def run_scan(source, path, kind="tei", limit=None, targets="real", eol="join"):
    out = OUT / source
    out.mkdir(parents=True, exist_ok=True)
    thr = _thresholds(source)
    if targets == "real" and thr is None:
        print(f"no {out / 'thresholds.json'}: run `null-family` for this source first (pre-registration)", file=sys.stderr)
        return 2
    resf, hitf, log = out / "results.jsonl", out / "hits.jsonl", out / "run.log"
    done = set()
    if resf.exists():
        for ln in resf.read_text().splitlines():
            try:
                done.add(json.loads(ln)["id"])
            except (ValueError, KeyError):
                pass
    n = 0
    with open(resf, "a") as fr, open(hitf, "a") as fh, open(log, "a") as fl:
        for doc_id, raw in iter_docs(path, kind):
            if STOP.exists():
                STOP.unlink()
                fl.write(f"{now()} STOP\n")
                return 3
            if doc_id in done:
                continue
            try:
                rec, hits = scan_doc(doc_id, raw, kind, targets, eol, thr)
            except Exception as ex:  # keep going; the record says why
                rec, hits = {"id": doc_id, "status": "error", "error": repr(ex)[:300], "t": now()}, []
            fr.write(json.dumps(rec) + "\n")
            for h in hits:
                fh.write(json.dumps(h) + "\n")
            fl.write(f"{now()} {doc_id} words={rec.get('n_words')} hits={len(hits)} {rec.get('secs')}s\n")
            fr.flush(), fh.flush(), fl.flush()
            n += 1
            if limit and n >= limit:
                break
    return 0


def smoke(path=None):
    """End-to-end test of the phase-2 scan path (cleaning, score_body with both hyphen conventions,
    letter scan, unit scans, restart scans, outputs, resume) WITHOUT scoring any real cipher: the
    target dictionaries of gutenberg_scan / letter_scan are swapped in place for synthetic targets
    built from B2 (whose key, the DoI, is buried in the control document), then restored."""
    import shutil
    from beale import gutenberg_scan as G
    fx = OUT / "fixtures"
    fx.mkdir(parents=True, exist_ok=True)
    for nm in ("control_doi_tcp.xml", "control_pl_tcp.xml"):
        if (OUT / nm).exists():
            shutil.copy(OUT / nm, fx / nm)
    from beale.period_tei_test import KJV_TEI, P5_SERMON
    (fx / "sample_p5_sermon.xml").write_text(P5_SERMON)
    (fx / "sample_kjv_fragment.xml").write_text(KJV_TEI)
    C = S.load_ciphers()
    b2 = np.asarray(C["B2"], np.int64)
    syn = {"SYN_B2": b2, "SYN_B2_head": b2[:314].copy()}
    saved = ({k: dict(v) for k, v in G.TARGETS.items()}, {k: dict(v) for k, v in G.TARGETS_HS.items()}, dict(TARGETS_L))
    try:
        for d in (G.TARGETS, G.TARGETS_HS):
            for k in d:
                d[k].clear()
                d[k].update(syn)
        TARGETS_L.clear()
        TARGETS_L.update(syn)
        for d_ in (OUT / "smoke", OUT / "smoke_ia"):
            if d_.exists():
                shutil.rmtree(d_)
        null_family("smoke", str(path or fx), "tei", budget=300_000)
        code = run_scan("smoke", str(path or fx), "tei", None, "real", "join")
        code2 = run_scan("smoke", str(path or fx), "tei", None, "real", "join")  # resume: nothing new
        from beale.period_tei_test import DJVU_XML
        fxi = OUT / "fixtures_ia"
        fxi.mkdir(parents=True, exist_ok=True)
        (fxi / "sample_djvu.xml").write_text(DJVU_XML)
        null_family("smoke_ia", str(fxi), "ia_xml", budget=10_000)
        code3 = run_scan("smoke_ia", str(fxi), "ia_xml", None, "real", "join")
    finally:
        for d, s0 in ((G.TARGETS, saved[0]), (G.TARGETS_HS, saved[1])):
            for k in d:
                d[k].clear()
                d[k].update(s0[k])
        TARGETS_L.clear()
        TARGETS_L.update(saved[2])
    recs = [json.loads(x) for x in (OUT / "smoke/results.jsonl").read_text().splitlines()]
    hits = [json.loads(x) for x in (OUT / "smoke/hits.jsonl").read_text().splitlines()] if (OUT / "smoke/hits.jsonl").exists() else []
    ia = [json.loads(x) for x in (OUT / "smoke_ia/results.jsonl").read_text().splitlines()]
    summ = {"exit_codes": [code, code2, code3], "ia_records": [{k: r.get(k) for k in ("id", "status", "n_words", "units")} for r in ia],
            "n_records": len(recs), "errors": [r for r in recs if r.get("status") == "error"],
            "records": {r["id"]: {"n_words": r.get("n_words"), "n_words_hs": r.get("n_words_hs"), "status": r.get("status"),
                                  "quad": {k: (v or {}).get("z") for k, v in (r.get("quad") or {}).items()},
                                  "quad_hs": {k: ((v or {}).get("z"), (v or {}).get("start")) for k, v in (r.get("quad_hs") or {}).items()},
                                  "letters": {k: (v or {}).get("z") for k, v in (r.get("letters") or {}).items()},
                                  "units": {k: {"n": v.get("n"), "cont": {t: x.get("z") for t, x in v.get("cont", {}).items()},
                                                "restart": list(v.get("restart", {}))} for k, v in (r.get("units") or {}).items()},
                                  "word_restart": len(r.get("word_restart") or {}), "secs": r.get("secs")} for r in recs},
            "n_hits": len(hits), "hit_stats": sorted({h.get("stat", "?") + "/" + h.get("target", "?") for h in hits}),
            "thresholds": {k: {"N": v["N_family"], "T": v["threshold"]} for k, v in
                           json.loads((OUT / "smoke/thresholds.json").read_text())["families"].items()}}
    try:
        c = json.loads((OUT / "smoke/results.jsonl").read_text().splitlines()[0])
    except (OSError, IndexError):
        c = None
    _save("smoke", summ)
    print(json.dumps(summ, indent=1)[:5000])
    return 0 if not summ["errors"] and summ["n_records"] == len(list(fx.glob("*.xml"))) else 1


def inventory(path, kind="tei", out_name=None, max_docs=None):
    """Markup inventory of real files through the cleaner (no cipher is scored): element / character
    statistics summed over the corpus, per-document word counts under the three conventions, languages,
    and documents with unknown elements, unbalanced tags or unknown entities, for review."""
    from collections import Counter
    tot, langs, flagged, rows = Counter(), Counter(), [], []
    t0 = time.time()
    for k, (doc_id, raw) in enumerate(iter_docs(path, kind)):
        if max_docs and k >= max_docs:
            break
        d = clean(raw)
        tot.update(d.stats)
        t = d.text()
        n1, n2 = len(tokenize(t)), len(tokenize(t, True))
        d3 = clean(raw, eol="split")
        n3 = len(tokenize(d3.text(), True))
        m = _LANG.search(raw) or _LANG2.search(raw)
        lang = m.group(1) if m else "?"
        langs[lang] += 1
        bad = {x: v for x, v in d.stats.items() if x.startswith(("unknown_element", "unbalanced", "unknown_entities"))}
        if bad:
            flagged.append({"id": doc_id, **bad})
        rows.append({"id": doc_id, "lang": lang, "n_words": n1, "n_words_hs": n2, "n_words_eol": n3,
                     "n_notes": len(d.notes), "gap_unknown": d.stats.get("gap_unknown", 0),
                     "date": d.meta.get("source_date"), "title": (d.meta.get("title") or "")[:120]})
    res = {"path": str(path), "n_docs": len(rows), "secs": round(time.time() - t0, 1),
           "words": {"h1": sum(r["n_words"] for r in rows), "hs": sum(r["n_words_hs"] for r in rows),
                     "eol": sum(r["n_words_eol"] for r in rows)},
           "stats": dict(tot.most_common()), "langs": dict(langs.most_common()), "flagged_docs": flagged[:200],
           "n_flagged": len(flagged)}
    nm = out_name or Path(path).name
    (OUT / f"inventory_{nm}.json").write_text(json.dumps(res | {"docs": rows}, indent=1))
    return res


def control_real(path, n_files=10, seed=21, min_bytes=150_000, max_bytes=4_000_000):
    """Control 1 repeated inside REAL TCP files: the TCP-style DoI block is inserted after a random
    body paragraph of n_files real Evans/ECCO files, then the modified file goes through the same
    cleaning and scanning as phase 2. Checks per file and convention:
      host tokens before and after the block equal the original file's cleaned tokens (the insertion
      disturbs nothing); the block's tokens equal Beale's numbered DoI (hyphenated = 2) / the 1,310
      words (hyphenated = 1); the key is found at the true start. Keys: B2 (Beale's numbering,
      hyphenated = 2), B2's plaintext re-keyed with hyphenated = 1, and re-keyed under the third
      convention (line-end pieces separate, hyphenated = 2)."""
    rng = np.random.default_rng(seed)
    p = Path(path)
    cands = []
    for z in sorted(p.glob("*.zip")):
        with zipfile.ZipFile(z) as Z:
            cands += [(z, i.filename) for i in Z.infolist() if i.filename.endswith(".xml") and min_bytes <= i.file_size <= max_bytes]
    pick = [cands[int(i)] for i in rng.choice(len(cands), size=min(n_files, len(cands)), replace=False)]
    C = S.load_ciphers()
    b2 = np.asarray(C["B2"], np.int64)
    b2p = b2_plain()[: len(b2)]
    beale_init = np.array([ord(e["word"][0].lower()) - 97 for e in json.loads((ROOT / "data/derived/doi_beale.json").read_text())["words"]])
    head = "IN CONGRESS, JULY 4, 1776. A DECLARATION BY THE REPRESENTATIVES OF THE UNITED STATES OF AMERICA"
    rows = []
    for zf, nm in pick:
        with zipfile.ZipFile(zf) as Z:
            raw = Z.read(nm).decode("utf-8", errors="replace")
        b0 = raw.find("<body")
        ends = [m.end() for m in re.finditer(r"</p>", raw) if m.start() > b0 > 0]
        ends = [e for e in ends if raw.count("<note", b0, e) == raw.count("</note>", b0, e)]  # not inside a note
        if not ends:
            continue
        pos = ends[int(rng.integers(len(ends) // 4, max(len(ends) // 4 + 1, 3 * len(ends) // 4)))]
        nz = Noiser(rng)
        block = ('\n<div type="document" n="doi_control">\n<head>' + _esc(head) + "</head>\n<p>" +
                 nz.text(" ".join(doi_beale_words())) + "</p>\n</div>\n")
        mod = raw[:pos] + block + raw[pos:]
        row = {"file": f"{zf.name}:{nm}", "insert_at_char": pos, "noise_in_block": nz.n}
        for eol, convs in (("join", (True, False)), ("split", (True,))):
            d0, d1 = clean(raw, eol=eol), clean(mod, eol=eol)
            sp = [(a, b) for tag, a, b, _, at in d1.spans if tag == "div" and at.get("n") == "doi_control"]
            hd = [(a, b) for tag, a, b, _, at in d1.spans if tag == "head" and sp and sp[0][0] <= a < sp[0][1]]
            t0, t1 = d0.text(), d1.text()
            a_, b_ = sp[0]
            for hs in convs:
                T0, T1 = tokenize(t0, hs), tokenize(t1, hs)
                pre, blk, post = tokenize(t1[:a_], hs), tokenize(t1[hd[0][1]:b_], hs), tokenize(t1[b_:], hs)
                n_head = len(tokenize(t1[a_:hd[0][1]], hs))
                true = len(pre) + n_head + 1
                lab = f"{eol}_{'hyph2' if hs else 'hyph1'}"
                Wd = word_initials(t1[hd[0][1]:b_], hs)
                if eol == "join" and hs:
                    key, kname = b2, "B2_beale_key"
                    blk_ok = bool(len(Wd) == len(beale_init) and np.array_equal(Wd, beale_init))
                else:
                    key, _ = encode_letters(Wd, b2p, b2, rng)
                    kname = "re_keyed_" + lab
                    blk_ok = None
                W = np.ascontiguousarray(word_initials(t1, hs), np.int64)
                st = _quad(W, key)
                row[lab] = {"host_unchanged": bool(T1[:len(pre)] == T0[:len(pre)] and T1[len(pre) + n_head + len(blk):] == T0[len(pre):]),
                            "block_equals_beale_numbering": blk_ok, "n_block_words": len(blk), "true_start": true,
                            "key": kname, "z": st["z"], "start": st["start"],
                            "found": bool(st["start"] == true and st["z"] >= Z_HIT)}
        rows.append(row)
    summ = {k: sum(1 for r in rows if r.get(k, {}).get("found")) for k in ("join_hyph2", "join_hyph1", "split_hyph2")}
    res = {"n_files": len(rows), "found": summ,
           "host_unchanged_all": all(r[k]["host_unchanged"] for r in rows for k in ("join_hyph2", "join_hyph1", "split_hyph2")),
           "block_equals_beale_numbering_all": all(r["join_hyph2"]["block_equals_beale_numbering"] for r in rows),
           "z_range": {k: [min(r[k]["z"] for r in rows), max(r[k]["z"] for r in rows)] for k in ("join_hyph2", "join_hyph1", "split_hyph2")},
           "files": rows}
    return res


def _group(rec):
    """Language group by the stream's B3 quadgram baseline, as in results/scan_triage.md."""
    q = (rec.get("quad") or {}).get("B3") or {}
    m = q.get("mean")
    if m is None:
        return None
    return "english" if m > -7.8 else "other_latin" if m > -9.0 else "non_latin"


def _load_jsonl(p):
    out = []
    if Path(p).exists():
        for ln in Path(p).read_text().splitlines():
            try:
                out.append(json.loads(ln))
            except ValueError:
                pass
    return out


def summarize(sources):
    """Coverage, hits by family and language group, thresholds and the H235 family, for the report."""
    from collections import Counter, defaultdict
    res = {"sources": {}, "t": now()}
    h235_tests, h235_rows = 0, []
    all_hits = []
    best = defaultdict(lambda: {"z": -99})
    for src in sources:
        recs = _load_jsonl(OUT / src / "results.jsonl")
        hits = _load_jsonl(OUT / src / "hits.jsonl")
        thr = _thresholds(src) or {}
        st = Counter(r.get("status", "ok") for r in recs)
        grp = Counter(_group(r) for r in recs if r.get("status", "ok") == "ok")
        gmap = {r["id"]: _group(r) for r in recs}
        words = {k: sum(int(r.get(k) or r.get("n_words") or 0) for r in recs if r.get("status", "ok") == "ok")
                 for k in ("n_words", "n_words_hs", "n_words_eol")}
        for r in recs:
            g = gmap.get(r["id"])
            for stat in ("quad", "quad_hs", "quad_eol", "alpha", "alpha_hs", "alpha_eol", "letters"):
                for t, v in (r.get(stat) or {}).items():
                    if v and v.get("z") is not None and v["z"] > best[(g, stat, t)]["z"]:
                        best[(g, stat, t)] = {"z": v["z"], "id": r["id"], "source": src, "start": v.get("start")}
            for row in r.get("h235") or []:
                for k, v in row.items():
                    if isinstance(v, dict) and "p" in v:
                        h235_tests += 1
                        h235_rows.append({"source": src, "id": r["id"], "test": k, "n_items": row.get("n_items"),
                                          "z": v["z"], "p": v["p"], "decode": v.get("decode", "")[:40]})
        for h in hits:
            h["source_set"], h["group"] = src, gmap.get(h["id"])
            fam = h.get("stat", "")
            if fam in ("quad", "alpha", "letters_quad"):
                h["above_threshold"] = bool(h["z"] >= Z_HIT)
                h["threshold"] = Z_HIT
            all_hits.append(h)
        res["sources"][src] = {"docs": dict(st), "groups": dict(grp), "words": words,
                               "families": {k: {"N": v["N_family"], "T": v["threshold"]} for k, v in thr.get("families", {}).items()}}
    p_star = ALPHA_FW / max(1, h235_tests)
    res["h235"] = {"n_tests": h235_tests, "p_star": p_star, "n_flagged": sum(1 for r in h235_rows if r["p"] <= p_star),
                   "best": sorted(h235_rows, key=lambda r: r["p"])[:10]}
    above = [h for h in all_hits if h.get("above_threshold")]
    res["hits"] = {"n_logged": len(all_hits), "n_above_threshold": len(above),
                   "above_by_family_group": dict(Counter(f"{h['stat']}|{h.get('hyphens', '')}|{h.get('group')}" for h in above)),
                   "above_untagged": [{k: h.get(k) for k in ("source_set", "id", "title", "stat", "hyphens", "target", "z", "threshold",
                                                             "start", "start_unit", "section", "decoded", "decode_ioc", "index_like",
                                                             "cap_density", "group")}
                                      for h in above if not h.get("likely_artifact")]}
    res["best_by_group"] = {f"{g}|{stat}|{t}": v for (g, stat, t), v in sorted(best.items(), key=lambda kv: str(kv[0]))}
    _save("phase2_summary", res)
    return res


def refine(sources, k=300, pen=None):
    """Slip-tolerant refinement (beale.drift_refine) of the scan's best starts, with separate
    shortlists for English-stream and other-Latin-alphabet documents (results/scan_triage.md: a raw-z
    shortlist is otherwise filled by mixed-language texts); non-Latin streams are excluded. Each
    (group, target) list holds the top k documents by scan z (each document's best start over the
    three conventions) and has its own family-wise gain threshold at alpha 0.01 for that k."""
    from beale import drift_refine as DR
    cal = json.loads(DR.CAL_PATH.read_text())
    cands = []
    kinds = {}
    for src in sources:
        thr = _thresholds(src) or {}
        kinds[src] = thr.get("kind", "tei")
        for r in _load_jsonl(OUT / src / "results.jsonl"):
            g = _group(r)
            if g not in ("english", "other_latin"):
                continue
            for t in ("B3", "B1_part2"):
                bestc = None
                for stat in ("quad", "quad_hs", "quad_eol"):
                    v = (r.get(stat) or {}).get(t)
                    if v and (bestc is None or v["z"] > bestc["z_scan"]):
                        bestc = {"source": src, "id": r["id"], "group": g, "target": t, "stat": stat, "start": v["start"],
                                 "z_scan": v["z"], "mean": v["mean"], "sd": v["sd"], "n_words": r.get(
                                     {"quad": "n_words", "quad_hs": "n_words_hs", "quad_eol": "n_words_eol"}[stat])}
                if bestc:
                    cands.append(bestc)
    out = {"k": k, "lists": {}}
    T = DR.targets()
    for g in ("english", "other_latin"):
        for t in ("B3", "B1_part2"):
            L = sorted((c for c in cands if c["group"] == g and c["target"] == t), key=lambda c: -c["z_scan"])
            K = min(k, len(L)) if k else len(L)
            sel = L[:K]
            tm = cal["null"]["targets"][t]["tail_zconst_ge_3.5"]
            thr = float(DR.tail_threshold(tm, max(K, 1), ALPHA_FW))
            out["lists"][f"{g}|{t}"] = {"n_docs": len(L), "K": K, "gain_threshold_a0.01": round(thr, 3), "rows": []}
            need = {}
            for c in sel:
                need.setdefault(c["source"], set()).add(c["id"])
            raws = {}
            for src, ids in need.items():
                path = (OUT / src / "path.txt").read_text().strip()
                for doc_id, raw in iter_docs(path, kinds[src]):
                    if doc_id in ids:
                        raws[(src, doc_id)] = raw
            cp = DR.Cipher(T[t])
            for c in sel:
                raw = raws.get((c["source"], c["id"]))
                if raw is None:
                    continue
                eol = "split" if c["stat"] == "quad_eol" else "join"
                text = prepare(raw, kinds[c["source"]], eol, units=False)[0]
                W = np.ascontiguousarray(word_initials(text, c["stat"] != "quad"), np.int64)
                o, profs = DR.refine_batch(W, cp, [c["start"] - 1], pen=pen or DR.DEFAULTS["pen"])
                sm = DR.summarise(W, cp, c["start"] - 1, o[0], profs[0], pen or DR.DEFAULTS["pen"], c["mean"], c["sd"])
                out["lists"][f"{g}|{t}"]["rows"].append({**{k_: c[k_] for k_ in ("source", "id", "stat", "start", "z_scan")},
                                                         "n_words_now": int(len(W)), "n_words_scan": c["n_words"],
                                                         "gain": round(sm["gain"], 3), "z_ref": round(sm["z_ref"], 3),
                                                         "slips": sm["slips"], "decode": sm["decode"][:100],
                                                         "flag": bool(sm["gain"] >= thr)})
            rows = out["lists"][f"{g}|{t}"]["rows"]
            rows.sort(key=lambda r: -r["gain"])
            out["lists"][f"{g}|{t}"]["n_flagged"] = sum(r["flag"] for r in rows)
            out["lists"][f"{g}|{t}"]["word_count_mismatches"] = sum(1 for r in rows if r["n_words_scan"] and r["n_words_now"] != r["n_words_scan"])
            out["lists"][f"{g}|{t}"]["rows"] = rows[:15] + [r for r in rows[15:] if r["flag"]]
    (OUT / "refine.json").write_text(json.dumps(out, indent=1))
    _save("refine", {k_: {kk: vv for kk, vv in v.items() if kk != "rows"} | {"top": v["rows"][:5]} for k_, v in out["lists"].items()})
    return out


def triage_a2(sources):
    """Acceptance-rule triage of every above-threshold hit not explained by its tags: held-out halves
    (A2, beale.scan_triage.a2) on the stream the hit came from."""
    from beale.scan_triage import a2
    summ = _load_res().get("phase2_summary") or summarize(sources)
    rng = np.random.default_rng(2)
    rows = []
    for h in summ["hits"]["above_untagged"]:
        src = h["source_set"]
        thr = _thresholds(src) or {}
        kind = thr.get("kind", "tei")
        path = (OUT / src / "path.txt").read_text().strip()
        raw = next((r for d, r in iter_docs(path, kind) if d == h["id"]), None)
        if raw is None:
            continue
        stat = h["stat"]
        T = {"B3": TARGETS_L["B3"], "B1_part2": TARGETS_L["B1_part2"]}
        from beale.gutenberg_scan import TARGETS as GT
        c = GT["quad"].get(h["target"], GT["alpha"].get(h["target"])) if h["target"] not in T else T[h["target"]]
        if stat.startswith("unit_"):
            _, _, units, _ = prepare(raw, kind, "join")
            uk = stat.split("_")[1]
            S_ = PU.initials(units[uk])
        elif stat == "letters_quad":
            S_ = letter_stream(prepare(raw, kind, "join", units=False)[0].replace(UNK, "x"))
        else:
            eol = "split" if h.get("hyphens") == "split_eol" else "join"
            S_ = word_initials(prepare(raw, kind, eol, units=False)[0], h.get("hyphens") in ("split", "split_eol"))
        res = a2(np.ascontiguousarray(S_, np.int64), np.asarray(c, np.int64), rng)
        rows.append({**h, "a2": res, "a2_pass": all(x["z_heldout"] >= 3.0 for x in res)})
    _save("triage_a2", rows)
    return rows


# =========================================================================== selftest
def selftest():
    from beale.period_tei_test import run
    r = run()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "selftest.json").write_text(json.dumps(r, indent=1, ensure_ascii=False))
    _save("selftest", {"n_tests": r["n_tests"], "n_passed": r["n_passed"],
                       "failed": [t for t in r["tests"] if not t["ok"]], "names": [t["name"] for t in r["tests"]]})
    print(f"selftest: {r['n_passed']}/{r['n_tests']} passed")
    for t in r["tests"]:
        if not t["ok"]:
            print("FAIL", json.dumps(t, ensure_ascii=False))
    return 0 if r["n_passed"] == r["n_tests"] else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["selftest", "null", "control", "control-real", "smoke", "probe", "manifest", "inventory",
                                    "null-family", "scan", "summarize", "refine", "triage"])
    ap.add_argument("--sources", default="")
    ap.add_argument("--k", type=int, default=300)
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--source")
    ap.add_argument("--path")
    ap.add_argument("--kind", default="tei", choices=["tei", "ia_txt", "ia_xml", "kjv_pg", "kjv_vpl", "html_avalon"])
    ap.add_argument("--limit", type=int)
    ap.add_argument("--targets", default="real", choices=["real", "control"])
    ap.add_argument("--eol", default="join", choices=["join", "hyphen", "auto"])
    ap.add_argument("--shuffles", type=int, default=300)
    a = ap.parse_args(argv)
    if a.cmd == "selftest":
        return selftest()
    if a.cmd == "null":
        r = run_null(a.shuffles)
        print(json.dumps(r["targets"], indent=1)[:8000])
        return 0
    if a.cmd == "control":
        r = run_controls()
        print(json.dumps(r, indent=1)[:12000])
        return 0
    if a.cmd == "smoke":
        return smoke(a.path)
    if a.cmd in ("probe", "manifest"):
        from beale.period_manifest import main as pm
        return pm(a.cmd)
    if a.cmd == "control-real":
        r = control_real(a.path, a.n)
        _save("control_real_" + (a.source or Path(a.path).name), r)
        print(json.dumps({k: v for k, v in r.items() if k != "files"}, indent=1))
        return 0
    srcs = [x for x in a.sources.split(",") if x]
    if a.cmd == "summarize":
        r = summarize(srcs)
        print(json.dumps({k: v for k, v in r.items() if k != "best_by_group"}, indent=1)[:12000])
        return 0
    if a.cmd == "refine":
        r = refine(srcs, a.k)
        print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "rows"} for k, v in r["lists"].items()}, indent=1))
        return 0
    if a.cmd == "triage":
        r = triage_a2(srcs)
        print(json.dumps([{k: x.get(k) for k in ("id", "stat", "target", "z", "a2", "a2_pass")} for x in r], indent=1)[:8000])
        return 0
    if a.cmd == "inventory":
        r = inventory(a.path, a.kind, a.source, a.limit)
        print(json.dumps({k: v for k, v in r.items() if k != "flagged_docs"}, indent=1)[:6000])
        return 0
    if a.cmd == "null-family":
        if not (a.source and a.path):
            ap.error("null-family needs --source and --path")
        r = null_family(a.source, a.path, a.kind, a.eol)
        print(json.dumps({k: {"N": v["N_family"], "T": v["threshold"]} for k, v in r["families"].items()}, indent=1))
        return 0
    if a.cmd == "scan":
        if not (a.source and a.path):
            ap.error("scan needs --source and --path")
        return run_scan(a.source, a.path, a.kind, a.limit, a.targets, a.eol)
    return 0


if __name__ == "__main__":
    sys.exit(main())
