"""M8.72 (H290): turn the tesseract text of the 1795 and 1845 Psalter PDFs into verses [(psalm, verse, text)] for
beale/m865_psalter.py (the same streams and the same pass).  The scans are untrusted data: run with python -I.

Per page the better of two OCR variants is kept (raw page image; background-flattened and contrast-stretched image),
chosen by the share of words found in a vocabulary (an internal quality measure; no cipher score is involved).
Furniture is dropped (running heads, signatures and catchwords, psalm headings with their Latin titles, the Selections
before the Psalter).  A numeral at a line start that fits the verse counter (OCR confusions allowed) starts a verse and
is dropped.  1795 only: the long s read as f is repaired from a vocabulary (the 1928 Psalter's words with counts, and
the system word list).  The half-verse mark * is put after the first ; or : that leaves 3 words on each side.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DER = ROOT / "data/derived/psalter_pdfs"
LONG_S = {"1795": True, "1845": False}
START = {"1795": 11, "1845": 30}          # first page of the Psalter proper (Selections and Holy-days come before)
VARIANTS = {"raw": "img{y}/p{i:03d}.txt", "flat": "ocr2_{y}/p{i:03d}.txt"}

_NUMMAP = {**{c: "1" for c in "Iil|!jJ"}, "o": "0", "O": "0", "S": "5", "s": "5", "g": "9", "q": "9", "G": "6", "b": "6",
           "B": "8", "Z": "2", "z": "2", "T": "7", "A": "4", **{str(d): str(d) for d in range(10)}}
_HEAD = re.compile(r"^\W{0,2}([PBF][A-Za-z]{1,3}[mn])\.?\s+([A-Za-z1|!]{1,9})[.,;:]?(?:\s+(.*))?$")
_HDLINE = re.compile(r"\bDay\b|\bDAY\b|P ?S ?A ?L ?T ?E|Pfalter|Psaums|Psaims|Selections|SELECTIONS|FOR HOLY|HOLY-DAYS", re.I)
_PRAYER = re.compile(r"^(?:(?:The )?(?:First|Second|Third|Fourth|Fifth|Sixth|Seventh|Eighth|Ninth|Tenth|Eleventh|Twelfth|Thirteenth|Fourteenth|"
                     r"Fifteenth|Sixteenth|Seventeenth|Eighteenth|Nineteenth|Twentieth|Twenty-\w+|Thirtieth|Firft|Fecond|Third)\s+Day|"
                     r"[A-Za-z]{3,8}\s*Prayer)\W*$", re.I)


def vocab():
    from beale.m6_keysearch import tokenize
    from beale.m865_psalter_text import parse
    verses, _, _ = parse()
    cnt = Counter(w.lower() for v in verses for w in tokenize(v[2].replace("*", " ")))
    V = set(cnt)
    try:
        V |= {w.strip().lower() for w in open("/usr/share/dict/words", errors="replace") if w.strip().isalpha()}
    except OSError:
        pass
    return V, cnt, verses


def fix_word(w, V, cnt, long_s):
    """w: letters (and ' or -). Returns the repaired word (long s read as f; th for sh)."""
    t = w.lower()
    if not long_s or not t.isalpha():
        return w
    cands = []
    if t[0] == "f":
        cands.append("s" + t[1:])
    if "f" in t:
        cands.append(t.replace("f", "s"))
        idx = [i for i, c in enumerate(t) if c == "f"][:4]
        for m in range(1, 1 << len(idx)):
            u = list(t)
            for b, i in enumerate(idx):
                if m >> b & 1:
                    u[i] = "s"
            cands.append("".join(u))
    if t.startswith("th"):
        cands.append("sh" + t[2:])
    if t.startswith("ft") or t.startswith("fl"):
        cands.append("s" + t[1:])
    best, bc = t, (cnt.get(t, 0) + (0.5 if t in V else 0))
    for c in cands:
        if c in V:
            sc = cnt.get(c, 0) + 0.5
            if (t not in V and sc > 0) or sc > 2 * bc + 1:
                if sc > bc or t not in V:
                    best, bc = c, sc
    return best if best != t else w


def roman(n):
    out = ""
    for v, r in ((100, "c"), (90, "xc"), (50, "l"), (40, "xl"), (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")):
        while n >= v:
            out += r
            n -= v
    return out


def rnorm(t):
    t = t.lower().strip(".,;:")
    return "".join("ii" if c in "nu" else "i" if c in "il1|!jt" else "c" if c in "ec" else c for c in t)


def edit(a, b):
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        e = [i]
        for j, y in enumerate(b, 1):
            e.append(min(d[j] + 1, e[j - 1] + 1, d[j - 1] + (x != y)))
        d = e
    return d[-1]


def parse_head(line):
    """'Psalm lxiii. Deus, Deus meus.' (OCR variants, one junk token before it allowed) -> (roman token, rest) or None."""
    tk = line.split()
    for off in (0, 1):
        if len(tk) >= off + 2:
            h, r = tk[off].rstrip("."), tk[off + 1]
            if 4 <= len(h) <= 6 and h[0] in "PBF" and h[-1] in "mn" and h.isalpha() and re.fullmatch(r"[ivxlcIVXLC1|!ejztnu]{1,9}[.,;:]?", r):
                if off == 1 and len(tk[0]) > 2:
                    continue
                return r, " ".join(tk[off + 2:])
    return None


def assign_all(toks, skip=1.0, spurious=3.0):
    """Heading tokens (in page order) -> psalm numbers, strictly increasing (None = not a heading): a Viterbi pass that
    minimizes the edit distance of each token to its roman numeral, plus `skip` per psalm whose heading was not found."""
    n, N = len(toks), 150
    INF = 1e9
    D = [[INF] * (N + 1) for _ in range(n + 1)]      # D[i][m]: first i tokens used, last assigned number m (0 = none)
    B = [[None] * (N + 1) for _ in range(n + 1)]
    D[0][0] = 0.0
    for i in range(1, n + 1):
        t = rnorm(toks[i - 1])
        for m in range(N + 1):                          # token i spurious
            if D[i - 1][m] + spurious < D[i][m]:
                D[i][m], B[i][m] = D[i - 1][m] + spurious, (m, None)
        for m in range(1, N + 1):
            c = edit(t, rnorm(roman(m)))
            best, arg = INF, None
            for q in range(0, m):
                v = D[i - 1][q] + skip * (m - q - 1)
                if v < best:
                    best, arg = v, q
            if best + c < D[i][m]:
                D[i][m], B[i][m] = best + c, (arg, m)
    m = min(range(N + 1), key=lambda x: D[n][x] + skip * (N - x))
    out = [None] * n
    for i in range(n, 0, -1):
        prev, val = B[i][m]
        out[i - 1] = val
        m = prev
    return out


_NUMMAP.update({c: "1" for c in "tryYfF"})


def numtok(t):
    """OCR'd verse number token -> (int or None, has_real_digit)."""
    t = t.rstrip(".,;:")
    if re.fullmatch(r"[\{\[\(][0-9]", t):
        return int("1" + t[1]), True
    if not t or len(t) > 3 or any(c not in _NUMMAP for c in t):
        return None, False
    v = "".join(_NUMMAP[c] for c in t)
    return (int(v) if v.isdigit() else None), any(c.isdigit() for c in t)


def numval(toks, k):
    """If the first tokens read as a verse number near the counter k: (value, ntokens) else None.  A token with real
    digits may jump ahead (k..k+4: missed numerals); a letter-only garble only to k or k+1."""
    for n in (1, 2):
        if len(toks) < n:
            break
        if n == 1:
            v, dig = numtok(toks[0])
        else:
            if len(toks[0]) != 1 or len(toks[1].rstrip(".,;:")) != 1:
                break
            v, d1 = numtok(toks[0] + toks[1])
            dig = d1
        if v is None:
            continue
        if (k <= v <= k + 4 and dig) or v in (k, k + 1):
            if n == 1 and not dig and len(toks[0].rstrip(".,;:")) == 1 and toks[0] in "AaTtgGbBzZ" and v == k + 1:
                continue
            return v, n
    return None


def numeric_like(tok):
    t = tok.strip(".,;:")
    if not t:
        return True
    if re.search(r"[A-Za-z]{3}", t) or len(t) > 4:
        return False
    return all(c in _NUMMAP or not c.isalnum() for c in t) or not re.search(r"[A-Za-z]", t)


def page_quality(txt, V, cnt, long_s):
    from beale.m6_keysearch import tokenize
    ws = tokenize(txt)
    if not ws:
        return 0.0
    ok = sum(fix_word(w, V, cnt, long_s).lower() in V for w in ws)
    return ok / len(ws)


def load_pages(year, V, cnt):
    long_s = LONG_S[year]
    n = len(list((DER / f"img{year}").glob("p*.jpeg")))
    pages, choice = [], []
    for i in range(START[year], n):
        texts = {}
        for vn, pat in VARIANTS.items():
            f = DER / pat.format(y=year, i=i)
            if f.exists():
                texts[vn] = f.read_text(errors="replace")
        if not texts:
            continue
        q = {vn: page_quality(t, V, cnt, long_s) for vn, t in texts.items()}
        best = max(q, key=lambda k: (q[k], k == "raw"))
        pages.append(texts[best])
        choice.append({"page": i, "variant": best, **{f"q_{k}": round(v, 4) for k, v in q.items()}})
    return pages, choice


def clean_lines(pages):
    """Pages -> list of lines (str) and None as a paragraph break; furniture removed."""
    out_pages = []
    for txt in pages:
        L = [l.strip() for l in txt.splitlines()]
        ne = [j for j, l in enumerate(L) if l]
        drop = set()
        for j in ne[:4]:
            if len(L[j].split()) <= 7 and (_HDLINE.search(L[j]) or _PRAYER.match(L[j])):
                drop.add(j)
            elif j == ne[0] and len(L[j].split()) <= 3 and not re.search(r"[a-z]{4}", L[j]) and not re.match(r"^\d", L[j]):
                drop.add(j)
        for j in ne[-3:]:
            s = L[j]
            if re.fullmatch(r"[A-Za-z0-9\W]{1,3}(?: [A-Za-z0-9\W]{1,3})?", s) and not re.fullmatch(r"[a-z]{2,3}\.?", s):
                drop.add(j)
        out_pages.append([None if not l else (None if j in drop else l) for j, l in enumerate(L)])
    return out_pages


def norm_tok(t):
    return re.sub(r"[^a-z0-9]", "", t.lower().replace("f", "s"))


def build_verses(year):
    V, cnt, ref = vocab()
    long_s = LONG_S[year]
    pages, choice = load_pages(year, V, cnt)
    cl = clean_lines(pages)
    # catchwords: a page's last short line that repeats the next page's first words
    for pi in range(len(cl) - 1):
        nxt = [l for l in cl[pi + 1] if l][:1]
        lastj = [j for j, l in enumerate(cl[pi]) if l]
        if nxt and lastj:
            l = cl[pi][lastj[-1]]
            a, b = [norm_tok(x) for x in l.split()], [norm_tok(x) for x in nxt[0].split()]
            if 1 <= len(a) <= 3 and len(b) >= len(a) and all(x == y or (x[:1] == y[:1] and abs(len(x) - len(y)) <= 1) for x, y in zip(a, b)):
                cl[pi][lastj[-1]] = None
    verses, stats = [], {"headings": 0, "numerals": 0, "continuations": 0, "skipped_lines": 0, "heads": []}
    ps, k, cur, para_start, pending_title = 0, 2, None, True, False
    seq = [x for p in cl for x in p + [None]]
    heads = [parse_head(l) for l in seq if l]
    ASSIGN = assign_all([h[0] for h in heads if h])
    hcount = 0

    def finish():
        nonlocal cur
        if cur is not None and cur["words"]:
            verses.append(cur)
        cur = None

    for line in seq:
        if line is None:
            para_start = True
            continue
        if pending_title:
            pending_title = False
            if len(line.split()) <= 5 and not re.match(r"^\d", line) and re.search(r"[A-Z]", line[:1]) and not re.search(r"\b(the|and|thy|thou|my)\b", line, re.I):
                continue
        ph = parse_head(line)
        pn = None
        if ph:
            pn = ASSIGN[hcount]
            hcount += 1
        if ph and pn:
            finish()
            ps = pn
            k = 2
            stats["headings"] += 1
            stats["heads"].append(ph[0])
            pending_title = not ph[1].strip()
            para_start = True
            cur = {"ps": ps, "n": 1, "words": []}
            continue
        if ps == 0:
            continue
        toks = line.split()
        nv = numval(toks, k)
        if nv is None and para_start and toks and cur is not None and numeric_like(toks[0]):
            nv = (k, 1)
        if nv is not None:
            finish()
            cur = {"ps": ps, "n": nv[0], "words": []}
            k = nv[0] + 1
            toks = toks[nv[1]:]
            stats["numerals"] += 1
        elif cur is None:
            cur = {"ps": ps, "n": 1, "words": []}
        else:
            stats["continuations"] += 1
        para_start = False
        cur["words"].extend(toks)
    finish()
    # words -> text per verse (join line-end hyphens, keep letters only, repair long s)
    out = []
    for v in verses:
        ws, joined = [], []
        for t in v["words"]:
            if joined and joined[-1].endswith("-") and t[:1].isalpha():
                joined[-1] = joined[-1][:-1] + t
            else:
                joined.append(t)
        for t in joined:
            core = re.sub(r"^[^A-Za-z]+|[^A-Za-z]+$", "", t)
            core = re.sub(r"[^A-Za-z'\-]", "", core)
            if not re.search(r"[A-Za-z]", core):
                continue
            end = t[-1:] if t[-1:] in ";:" else ""
            ws.append((fix_word(core, V, cnt, long_s), end))
        if not ws:
            continue
        # half-verse mark: after the first ; or : that leaves 3 words on each side
        text = []
        marked = False
        for i, (w, e) in enumerate(ws):
            text.append(w + e)
            if e and not marked and i >= 2 and len(ws) - i - 1 >= 3:
                text.append("*")
                marked = True
        out.append([v["ps"], v["n"], " ".join(text)])
    return out, stats, choice, ref


def align_noise(out, ref, gap=30):
    """Align the whole OCR word stream with the 1928 Psalter's (difflib, no junk heuristic).  Runs of `gap` or more
    unmatched words are gaps (a page missing from the scan, text read twice, columns read out of order), reported
    separately; the rest are noise events (insert, delete, substitute) per 1928 word, with the wrong-initial rate.  An
    upper bound on the OCR noise: the 1928 wording differs from the printings too."""
    import difflib
    from beale.m6_keysearch import tokenize
    a = [w.lower() for _, _, t in out for w in tokenize(t.replace("*", " "))]
    b = [w.lower() for _, _, t in ref for w in tokenize(t.replace("*", " "))]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    tot = {"ref_words": len(b), "ocr_words": len(a), "match": 0, "ins": 0, "del": 0, "sub": 0, "sub_wrong_initial": 0,
           "gap_ref_words": 0, "gap_ocr_words": 0, "gaps": []}
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        la, lb = i2 - i1, j2 - j1
        if op == "equal":
            tot["match"] += la
        elif max(la, lb) >= gap and (op != "replace" or abs(la - lb) >= gap // 2):
            tot["gap_ocr_words"] += la
            tot["gap_ref_words"] += lb
            tot["gaps"].append({"ocr_from": i1, "ocr_words": la, "ref_from": j1, "ref_words": lb})
        elif op == "delete":
            tot["ins"] += la
        elif op == "insert":
            tot["del"] += lb
        else:
            m = min(la, lb)
            tot["sub"] += m
            tot["sub_wrong_initial"] += sum(a[i1 + x][:1] != b[j1 + x][:1] for x in range(m))
            tot["ins"] += max(0, la - lb)
            tot["del"] += max(0, lb - la)
    cov = tot["ref_words"] - tot["gap_ref_words"]
    tot["covered_ref_words"] = cov
    tot["events"] = tot["ins"] + tot["del"] + tot["sub"]
    tot["events_per_ref_word"] = round(tot["events"] / max(cov, 1), 5)
    tot["word_match_rate"] = round(tot["match"] / max(cov, 1), 4)
    tot["initial_error_rate"] = round((tot["sub_wrong_initial"] + tot["ins"] + tot["del"]) / max(cov, 1), 4)
    return tot, {}


def main(year):
    out, stats, choice, ref = build_verses(year)
    noise, per = align_noise(out, ref)
    V, cnt, _ = vocab()
    from beale.m6_keysearch import tokenize
    ws = [w for _, _, t in out for w in tokenize(t.replace("*", " "))]
    noise["vocab_miss_rate"] = round(sum(w.lower() not in V for w in ws) / max(len(ws), 1), 4)
    noise["verses"] = len(out)
    noise["ref_verses"] = len(ref)
    noise["psalms_found"] = len({v[0] for v in out})
    d = DER / f"text{year}"
    d.mkdir(parents=True, exist_ok=True)
    (d / "verses.json").write_text(json.dumps(out))
    (d / "text_stats.json").write_text(json.dumps({"stats": stats, "noise": noise, "variant_choice_counts": dict(Counter(c["variant"] for c in choice)),
                                                   "pages": choice, "per_psalm_match": per}, indent=1))
    (d / "sample.txt").write_text("\n".join(f"{v[0]}:{v[1]} {v[2]}" for v in out[:25]))
    print(year, json.dumps(noise), json.dumps({k: v for k, v in stats.items() if k != "heads"}), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
