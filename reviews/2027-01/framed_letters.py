"""Find books in the local Gutenberg copies where long letters sit inside a narrative, and split the two.

Two kinds of book are wanted, at the lengths of the pamphlet (2,701 words of letters, 3,968 of narrative):
  invented   a novelist's own narrative around letters the novelist made up   (one writer)
  genuine    an editor's or biographer's narrative around someone else's real letters   (two writers)
One extraction rule serves both, so any fault in it falls on both alike. Nothing here reads the pamphlet.

    python framed_letters.py ROOT OUT        # ROOT holds data/raw/hf_sedthh and beale/; writes OUT/
"""
import json
import re
import sys
from pathlib import Path

N_LETTERS, N_NARRATIVE = 2701, 3968
WORD = re.compile(r"[a-z]+(?:'[a-z]+)*")
SALUTE = re.compile(
    r"^[\s\"“'‘_*]*(?:(?:My|Our) (?:very |most |own |ever )*(?:dear|dearest|esteemed|beloved|good|honou?red|worthy|darling)\b"
    r"|(?:Dear|Dearest|Esteemed|Honou?red|Beloved|Respected|Reverend|Rev\.) (?:and |[A-Z])"
    r"|(?:Sir|Madam|Gentlemen|Dear Sirs?|Dear Madam)\s*[,:;.—-])")
SIGNOFF = re.compile(
    r"(?:\b(?:Yours|Your)\b[^.!?]{0,60}\b(?:truly|sincerely|faithfully|affectionate(?:ly)?|obedient|respectfully|ever|friend|"
    r"servant|loving|son|daughter|brother|sister|father|mother|husband|wife|devoted)\b"
    r"|\b(?:Affectionately|Sincerely|Faithfully|Respectfully|Truly|Ever) yours\b|\bBelieve me\b|\bAdieu\b|\bFarewell\b"
    r"|\bI (?:am|remain|have the honou?r to be)\b[^.!?]{0,60}\b(?:yours|servant|friend)\b)", re.I)
MAX_PARAS = 40


def tokens(t):
    t = t.replace("’", "'").replace("‘", "'")
    return WORD.findall(t.lower())


def paras(text):
    """[(text, starts with a quotation mark, indented)]"""
    t = text.replace("\r\n", "\n").replace("\r", "\n")
    runs = re.findall(r"\n+", t)
    longest = max(map(len, t.split("\n")), default=0)
    if runs and longest < 120 and sum(len(r) == 2 for r in runs) > 0.6 * len(runs):  # every line break doubled
        t = re.sub(r"\n+", lambda m: "\n" if len(m.group(0)) == 2 else "\n\n", t)
    t = re.sub(r"\[[^\[\]]{0,3000}\]", " ", t, flags=re.S)
    out = []
    for p in re.split(r"\n\s*\n", t):
        lines = [x for x in p.split("\n") if x.strip()]
        if not lines:
            continue
        q = re.sub(r"[_=]", "", " ".join(x.strip() for x in lines))
        if len(lines) >= 4 and sum(len(x.strip()) for x in lines) / len(lines) < 45:
            continue                                                # verse, tables
        out.append((q, q.lstrip()[:1] in "\"“", all(re.match(r"\s{2,}", x) for x in lines)))
    n = len(out)
    return out[int(n * .05): n - int(n * .05)]


def split(text):
    """-> (letters, narrative): list of letter bodies, list of narrative paragraphs"""
    ps = paras(text)
    letters, used, doubtful = [], set(), set()
    i = 0
    while i < len(ps):
        if not SALUTE.match(ps[i][0]):
            i += 1
            continue
        quoted, end = ps[i][1], None
        for j in range(i, min(i + MAX_PARAS, len(ps))):
            if j > i and SALUTE.match(ps[j][0]):
                break
            if quoted and j > i and not ps[j][1]:
                end = j - 1                                         # the run of quoted paragraphs has closed
                break
            if SIGNOFF.search(ps[j][0][-220:]):
                end = j
                break
        if end is None:
            doubtful.update(range(i, min(i + MAX_PARAS, len(ps))))   # a letter with no clear end: use neither way
            i += 1
            continue
        body = " ".join(ps[k][0] for k in range(i, end + 1))
        used.update(range(i, end + 1))
        if len(tokens(body)) >= 60:                                  # a one-line note or a spoken "My dear sir"
            letters.append(re.sub(r"[\"“”]", "", body))
        i = end + 1
    narr = []
    for k, (q, _, ind) in enumerate(ps):
        if k in used or k in doubtful or ind or re.search(r"[\"“”]", q):
            continue
        w = tokens(q)
        if len(w) < 25 or q.upper() == q or {"you", "your", "yours"} & set(w):
            continue
        narr.append(q)
    return letters, narr


def years(s):
    m = re.search(r"(1[678]\d\d)\??\s*-\s*(1[6789]\d\d)?", s)
    return int(m.group(1)) if m else None


def classify(meta):
    title = str(meta.get("title") or "")
    au, su = str(meta.get("authors") or ""), str(meta.get("subjects") or "")
    low = su.lower()
    if str(meta.get("language") or "en").lower() not in ("en", "english", "['en']"):
        return None
    if "translat" in (low + title.lower() + au.lower()):
        return None
    b = years(au)
    if b is None or not 1760 <= b <= 1865:
        return None
    if "fiction" in low or "novel" in low:
        return "invented" if "correspondence" not in low else None
    if ("correspondence" in low or "biography" in low or re.search(r"[A-Z][\w'-]+, [A-Z][^;,]*, 1[678]\d\d", su)) \
            and re.search(r"\b(life|memoirs?|letters|correspondence|biograph|recollections|reminiscences|domestic)", title, re.I):
        return "genuine"
    return None


def main():
    root, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    sys.path.insert(0, str(root))
    from beale.hf_scan import Source
    (out / "books").mkdir(parents=True, exist_ok=True)
    src, rows, seen = Source("sedthh"), [], set()
    for f in src.files():
        if not Path(str(f) + ".ok").exists():
            continue
        for pid, raw, text in src.iter_books(f):
            if pid is None or pid in seen:
                continue
            try:
                meta = json.loads(raw)
            except ValueError:
                continue
            kind = classify(meta)
            if kind is None:
                continue
            seen.add(pid)
            letters, narr = split(text)
            nl, nn = sum(len(tokens(x)) for x in letters), sum(len(tokens(x)) for x in narr)
            if nl < N_LETTERS or nn < N_NARRATIVE:
                continue
            rec = {"pid": pid, "kind": kind, "title": meta.get("title"), "authors": meta.get("authors"),
                   "subjects": meta.get("subjects"), "n_letters": len(letters), "letter_words": nl,
                   "narrative_words": nn, "letters": letters, "narrative": narr}
            (out / "books" / f"{pid}.json").write_text(json.dumps(rec))
            rows.append(rec)
        print(f.name, len(rows), flush=True)
    with open(out / "inventory.tsv", "w") as h:
        h.write("pid\tkind\ttitle\tauthors\tsubjects\tn_letters\tletter_words\tnarrative_words\tletter_sample\tnarrative_sample\n")
        for r in sorted(rows, key=lambda r: (r["kind"], r["pid"])):
            mid = lambda xs: " ".join(xs[len(xs) // 2].split()[:18])  # noqa: E731
            cells = [r["pid"], r["kind"], r["title"], r["authors"], r["subjects"], r["n_letters"], r["letter_words"],
                     r["narrative_words"], mid(r["letters"]), mid(r["narrative"])]
            h.write("\t".join(re.sub(r"\s+", " ", str(c))[:160] for c in cells) + "\n")
    print({k: sum(r["kind"] == k for r in rows) for k in ("invented", "genuine")})


if __name__ == "__main__":
    main()
