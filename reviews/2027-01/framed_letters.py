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
    r"^[\s\"“'‘_*]*(?:(?i:my|our) (?i:(?:very |most |own |ever )*(?:dear|dearest|esteemed|beloved|good|honou?red|worthy|darling))\b"
    r"|(?i:dear|dearest|esteemed|honou?red|beloved|respected|reverend) (?:and |[A-Z])"
    r"|(?i:sir|madam|gentlemen|dear sirs?|dear madam)\s*[,:;.—-])")
ABBR = re.compile(r"\b(Mr|Mrs|Messrs|Dr|St|Esq|Gen|Col|Capt|Lieut|Rev|[A-Z])\.")
SIGNOFF = re.compile(
    r"(?:\b(?:Yours|Your)\b[^.!?]{0,60}\b(?:truly|sincerely|faithfully|affectionate(?:ly)?|obedient|respectfully|ever|friend|"
    r"servant|loving|son|daughter|brother|sister|father|mother|husband|wife|devoted)\b"
    r"|\b(?:Affectionately|Sincerely|Faithfully|Respectfully|Truly|Ever) yours\b|\bBelieve me\b|\bAdieu\b|\bFarewell\b"
    r"|\bI (?:am|remain|have the honou?r to be)\b[^.!?]{0,60}\b(?:yours|servant|friend)\b)", re.I)
MAX_PARAS, MAX_WORDS, MIN_LETTERS = 40, 2500, 3
# A written salutation stands alone or runs on after a dash or colon. A spoken one is followed by a comma and talk.
WRITTEN = re.compile(r"^[\s\"“'‘_*]*[A-Z][^.!?\"”]{0,60}?[,.:;]?\s*(?:--|—|–|:|,\s*-)\s*[\"“]?\S")
SPEECH = re.compile(r"[,.!?;—-][\"”]\s*(?:\w+\s+){0,3}?(?:said|says|replied|cried|asked|answered|exclaimed|returned|"
                    r"continued|observed|remarked|whispered|murmured|added|began|muttered|repeated|interrupted)\b"
                    r"|,\s*(?:said|replied|cried|answered|exclaimed) (?:he|she|I|Mr|Mrs|Miss|Lady|Lord|Sir|the)\b")
DATELINE = re.compile(r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December|"
                      r"Jan|Feb|Aug|Sept|Oct|Nov|Dec)\b\.?|\b1[678]\d\d\b")
DIARY = re.compile(r"^[\s\"“'‘_*(]*(?:(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day\b|(?:Jan|Feb|Mar|Apr|May|June|July|Aug|Sep|Oct|Nov|Dec)"
                   r"[a-z]*\.? \d|\d{1,2}(?:st|nd|rd|th)?[.,]? |1[678]\d\d\b)")
SINGLE = re.compile(r"(?:^|[\s(—-])['‘][A-Z]")


def closes(q):
    """An even number of double quotes: every quotation opened in this paragraph is closed in it."""
    return len(re.findall(r"[\"“”]", q)) % 2 == 0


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


def is_letter_start(ps, i):
    q = ABBR.sub(r"\1", ps[i][0])
    if not SALUTE.match(q) or SPEECH.search(q):
        return False
    short = len(q.split()) <= 10 and not re.search(r"[!?.][\"”]?$", q)
    dated = i > 0 and len(ps[i - 1][0].split()) <= 14 and DATELINE.search(ps[i - 1][0])
    return bool((short and not (ps[i][1] and closes(q))) or WRITTEN.match(q) or dated)


def find_end(ps, i):
    """Last paragraph of the letter starting at i, or None if it reads as talk or never clearly ends."""
    quoted = ps[i][1]
    for j in range(i, min(i + MAX_PARAS, len(ps))):
        q = ps[j][0]
        if SPEECH.search(q) or (j > i and is_letter_start(ps, j)) or (quoted and not ps[j][1]):
            return None
        if SIGNOFF.search(q[-220:]):
            # a signature set as its own closing paragraph belongs to the letter
            return j
        if quoted and closes(q):
            return j if j > i or len(tokens(q)) >= 150 else None    # the quotation closes: end of the letter
    return None


def split(text):
    """-> (letters, narrative): list of letter bodies, list of narrative paragraphs"""
    ps = paras(text)
    letters, used, doubtful = [], set(), set()
    i = 0
    while i < len(ps):
        if not is_letter_start(ps, i):
            if SALUTE.match(ps[i][0]):
                doubtful.update(range(i, min(i + 3, len(ps))))
            i += 1
            continue
        end = find_end(ps, i)
        if end is None:
            # quoted paragraphs never count as narrative, so only an unquoted letter can leak into it
            doubtful.update(range(i, min(i + (3 if ps[i][1] else 2 * MAX_PARAS), len(ps))))
            i += 1
            continue
        body = " ".join(ps[k][0] for k in range(i, end + 1))
        used.update(range(i, end + 1))
        if 60 <= len(tokens(body)) <= MAX_WORDS:
            letters.append(re.sub(r"[\"“”]", "", body))
        i = end + 1
    narr = []
    for k, (q, _, ind) in enumerate(ps):
        if k in used or k in doubtful or ind or re.search(r"[\"“”]", q) or SINGLE.search(q) or DIARY.match(q):
            continue                                                 # talk, quotations of either style, diary entries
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
    # a real person with dates among the subjects who is not the author: a book about someone else
    people = re.findall(r"([A-Z][\w'’-]+), [A-Z][^;,]*(?:, [^;,]*)?, 1[678]\d\d", su)
    first = au.split(",")[0].strip()
    return "genuine" if any(x != first or ";" in au for x in people) else None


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
            if nl < N_LETTERS or nn < N_NARRATIVE or len(letters) < MIN_LETTERS:
                continue
            rec = {"pid": pid, "kind": kind, "title": meta.get("title"), "authors": meta.get("authors"),
                   "subjects": meta.get("subjects"), "n_letters": len(letters), "letter_words": nl,
                   "narrative_words": nn, "letters": letters, "narrative": narr}
            (out / "books" / f"{pid}.json").write_text(json.dumps(rec))
            rows.append(rec)
        print(f.name, len(rows), flush=True)
    with open(out / "inventory.tsv", "w") as h:
        h.write("pid\tkind\ttitle\tauthors\tsubjects\tn_letters\tletter_words\tnarrative_words\tletter_samples\tnarrative_samples\n")
        for r in sorted(rows, key=lambda r: (r["kind"], r["pid"])):
            def ends(xs, n=4):                                       # opening and closing words, for checking by hand
                pick = [xs[int((k + .5) * len(xs) / n)].split() for k in range(n)]
                return " | ".join(" ".join(x[:9]) + " ... " + " ".join(x[-5:]) for x in pick)
            cells = [r["pid"], r["kind"], r["title"], r["authors"], r["subjects"], r["n_letters"], r["letter_words"],
                     r["narrative_words"], ends(r["letters"]), ends(r["narrative"], 2)]
            h.write("\t".join(re.sub(r"\s+", " ", str(c))[:480] for c in cells) + "\n")
    print({k: sum(r["kind"] == k for r in rows) for k in ("invented", "genuine")})


if __name__ == "__main__":
    main()
