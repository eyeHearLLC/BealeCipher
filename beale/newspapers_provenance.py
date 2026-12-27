"""M8.8 / H211: provenance search of the Virginia 1815-1825 (and 1880-1886) newspaper OCR.

Fuzzy full-text search for:
  morriss     Robert Morriss and his Washington Hotel, Lynchburg (Morriss / Morris near "Washington Hotel",
              or "Washington Hotel" in a Lynchburg paper);
  beale       any "Beale" (B-initial 5-6 letter tokens within one edit of beale / beale's), with
              "Thomas" / "Thos." / "T. J." / "Capt." nearby flagged;
  party_west  a party of about thirty going west, 1817-1822: "Santa Fe" (fuzzy), or within a 60-word
              window a party / company word AND thirty / 30 AND a west word (west, western, plains,
              prairie, buffalo, Missouri, St. Louis, Rocky Mountains, Santa Fe).
Each hit: title, date, page (sequence within the issue), and a snippet. OCR text is read as data.

    .venv/bin/python -I beale/newspapers_provenance.py [--years 1815-1825]
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DER = ROOT / "data/derived/newspapers"
WORD = re.compile(r"[A-Za-z][A-Za-z'’]*")


def lev1(a, b):
    """True if edit distance(a, b) <= 1."""
    if a == b:
        return True
    la, lb = len(a), len(b)
    if abs(la - lb) > 1:
        return False
    if la == lb:
        return sum(x != y for x, y in zip(a, b)) == 1
    if la > lb:
        a, b, la, lb = b, a, lb, la
    i = 0
    while i < la and a[i] == b[i]:
        i += 1
    return a[i:] == b[i + 1:]


def is_beale(w):
    w = w.lower().rstrip("'’s") if w.lower().endswith(("'s", "’s")) else w.lower()
    return w[:1] == "b" and 4 <= len(w) <= 6 and (lev1(w, "beale") or w == "beal")


def is_morriss(w):
    w = w.lower()
    return w[:1] == "m" and (lev1(w, "morriss") or lev1(w, "morris"))


def fuzzy_seq(words, i, pattern):
    """words[i:i+len(pattern)] match pattern token by token within one edit (exact for short tokens)."""
    if i + len(pattern) > len(words):
        return False
    for w, p in zip(words[i:i + len(pattern)], pattern):
        w = w.lower()
        if len(p) <= 3:
            if w != p:
                return False
        elif not lev1(w, p):
            return False
    return True


WEST = {"west", "western", "westward", "plains", "prairie", "prairies", "buffalo", "buffaloe", "buffaloes",
        "missouri", "louis", "rocky", "mountains", "arkansas", "texas", "mexico", "spanish", "indians"}
PARTY = {"party", "company", "expedition", "adventurers", "hunters"}
THIRTY = {"thirty", "30", "twenty-nine", "thirty-one", "thirty-two"}
TITLE_WORDS = {"thomas", "thos", "t", "j", "capt", "captain", "col", "colonel", "mr", "major"}


def snippet(words, i, k=25):
    return " ".join(words[max(0, i - k): i + k])


def search(years=(1815, 1825)):
    from beale.newspapers_scan import title_name
    hits = []
    n_pages = n_words = 0
    for f in sorted((DER / "text").glob("*/*.txt")):
        y = int(f.stem[:4])
        if not (years[0] <= y <= years[1]):
            continue
        lccn = f.parent.name
        for pi, page in enumerate(f.read_text().split("\f")):
            words = WORD.findall(page)
            n_pages += 1
            n_words += len(words)
            low = [w.lower() for w in words]
            base = {"lccn": lccn, "title": title_name(lccn), "issue": f.stem, "date": f.stem[:10], "page": pi + 1}
            for i, w in enumerate(words):
                lw = low[i]
                if is_beale(w):
                    near = [x.rstrip(".") for x in low[max(0, i - 4):i]]
                    hits.append({**base, "kind": "beale", "token": w,
                                 "with_title": bool(TITLE_WORDS & set(near)), "snippet": snippet(words, i)})
                if is_morriss(w):
                    win = low[max(0, i - 40): i + 40]
                    hotel = any(fuzzy_seq(win, j, ["washington", "hotel"]) for j in range(len(win)))
                    hits.append({**base, "kind": "morriss", "token": w, "near_washington_hotel": hotel,
                                 "snippet": snippet(words, i)})
                if fuzzy_seq(low, i, ["washington", "hotel"]):
                    hits.append({**base, "kind": "washington_hotel", "token": " ".join(words[i:i + 2]),
                                 "lynchburg_paper": lccn == "sn85027015", "snippet": snippet(words, i)})
                if (lev1(lw, "santa") and i + 1 < len(low) and low[i + 1] in ("fe", "fe.", "fé")) or lw == "santafe":
                    hits.append({**base, "kind": "santa_fe", "token": " ".join(words[i:i + 2]), "snippet": snippet(words, i)})
                if lw in PARTY and 1817 <= y <= 1822:
                    win = set(low[max(0, i - 30): i + 30])
                    if win & THIRTY and win & WEST:
                        hits.append({**base, "kind": "party_west", "token": w, "west_words": sorted(win & WEST),
                                     "snippet": snippet(words, i, 30)})
    return hits, n_pages, n_words


def main():
    yrs = (1815, 1825)
    if len(sys.argv) > 2 and sys.argv[1] == "--years":
        a, b = sys.argv[2].split("-")
        yrs = (int(a), int(b))
    hits, n_pages, n_words = search(yrs)
    out = DER / f"provenance_hits_{yrs[0]}_{yrs[1]}.jsonl"
    out.write_text("".join(json.dumps(h) + "\n" for h in hits))
    from collections import Counter
    print(f"pages {n_pages}, words {n_words}, hits {len(hits)} -> {out.relative_to(ROOT)}")
    print(Counter(h["kind"] for h in hits))


if __name__ == "__main__":
    main()
