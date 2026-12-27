"""Build Beale's numbering of the Declaration of Independence (data/derived/doi_beale.json).

Evidence used
-------------
1. The (N) markers printed in the 1885 pamphlet (every 10 words up to 810, then 811-816 one by one).
   Hyphenated compounds (self-evident, fellow-citizens) count as two words: needed for the
   (80) marker to land on the right word and confirmed by B2.
2. B2 (763 numbers, emended) with its known plaintext, which pins down which word Beale meant
   inside the marker intervals that do not contain exactly 10 words.

Numbers inside an irregular interval that B2 never uses cannot be pinned down; they are flagged
`ambiguous` and every candidate word is listed.
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale.doi import _split_hyph, first_letter, load_tokens  # noqa: E402
from beale.b2_plaintext import LETTERS  # noqa: E402

# Beale's copy read "unalienable" where the pamphlet prints "inalienable" (B2 uses 95 for 'u' 3x).
TEXT_VARIANTS = {95: ("inalienable", "unalienable")}
# Numbers Beale used for letters that are not the initial of his word n.
CONVENTIONS = {
    811: ("y", "last letter of 'fundamentally' (word 811); used 9x in B2 for y"),
    1005: ("x", "no DoI word near 1005 contains x; used 4x in B2 for x - unexplained fixed convention"),
}


def main():
    tokens = _split_hyph(load_tokens())
    words = [w for w, _ in tokens]
    marks = [(i, m) for i, (_, m) in enumerate(tokens) if m is not None]
    ciphers = json.loads((ROOT / "data/ciphers.json").read_text())
    b2 = ciphers["b2"]["emended"]
    need = defaultdict(Counter)
    for n, l in zip(b2, LETTERS):
        need[n][l] += 1

    entries = {}  # n -> dict

    def put(n, cands, basis):
        cands = list(dict.fromkeys(cands))
        entries[n] = {"n": n, "candidates": cands, "basis": basis}

    prev_i, prev_m = -1, 0
    irregular = []
    for i, m in marks:
        seg = list(range(prev_i + 1, i + 1))  # token indices in (prev marker, this marker]
        span = m - prev_m
        if len(seg) == span:
            for k, j in enumerate(seg):
                put(prev_m + 1 + k, [words[j]], "marker" if j == i else "regular-interval")
        else:
            irregular.append((prev_m, m, [words[j] for j in seg]))
            nums = range(prev_m + 1, m + 1) if span > 0 else range(m - len(seg) + 1, m + 1)
            # candidate words for number n: any word whose position is consistent with
            # counting forwards from the previous marker or backwards from this one
            for n in nums:
                kf = n - (prev_m + 1)
                kb = m - n
                cands = []
                if 0 <= kf < len(seg) and span > 0:
                    cands.append(words[seg[kf]])
                if 0 <= kb < len(seg):
                    cands.append(words[seg[len(seg) - 1 - kb]])
                if n == m and span > 0:
                    # the printed marker itself fixes its word (photo check of the print,
                    # results/viemeister_photo_check.md: (640) follows "He", (680) follows "of")
                    cands = [words[i]]
                if n in entries:  # duplicated numbering (the printed '(480)' twice)
                    cands = entries[n]["candidates"] + cands
                put(n, cands, "marker" if n == m else "irregular-interval")
        prev_i, prev_m = i, m
    last_i, last_m = marks[-1]
    for k, j in enumerate(range(last_i + 1, len(words))):
        put(last_m + 1 + k, [words[j]], "counted-after-last-marker")

    # Resolve with B2 evidence
    for n, e in entries.items():
        if n in TEXT_VARIANTS:
            printed, beale = TEXT_VARIANTS[n]
            assert printed in e["candidates"][0]
            e["candidates"] = [beale]
            e["basis"] += "+text-variant"
            e["note"] = f"pamphlet prints '{printed}'; B2 requires '{beale}'"
        if n in need:
            want = need[n].most_common(1)[0][0]
            ok = [w for w in e["candidates"] if first_letter(w) == want]
            if n in CONVENTIONS:
                e["convention_letter"], e["note"] = CONVENTIONS[n]
            elif ok:
                e["candidates"] = ok[:1] if len(set(map(first_letter, ok))) == 1 else ok
                e["b2_confirmed"] = True
            else:
                e["b2_conflict"] = dict(need[n])
        e["word"] = e["candidates"][0]
        e["letter"] = e.get("convention_letter", first_letter(e["word"]))
        e["ambiguous"] = len({first_letter(w) for w in e["candidates"]}) > 1

    # B2 uses inside irregular intervals also fix their neighbors' alignment; apply the
    # resolved alignments found by inspection (see results/M1_report.md):
    #   240-250 (11 words): 241=invariably, 246=design, 248=reduce, 250=under -> one of
    #           {the,same,object,evinces,a} is skipped; 242-245 stay ambiguous.
    #   500-510 (9 words) : 505=State (forward count) -> gap lies in 506-509.
    fix = {241: "invariably", 246: "design", 247: "to", 248: "reduce", 249: "them", 250: "under",
           501: "for", 502: "their", 503: "exercise,", 504: "the", 505: "State"}
    for n, w in fix.items():
        e = entries[n]
        e["candidates"] = [w]
        e["word"], e["letter"], e["ambiguous"] = w, first_letter(w), False
        e["basis"] = "b2-resolved" if n in need else "b2-resolved-neighbour"
        e.pop("b2_conflict", None)
        if n in need and need[n].most_common(1)[0][0] == first_letter(w):
            e["b2_confirmed"] = True
    for n, cands in {242: ["the", "same"], 243: ["same", "object,"], 244: ["object,", "evinces"],
                     245: ["evinces", "a"], 506: ["remaining,", "in"], 507: ["in", "the"],
                     508: ["the", "meantime,"], 509: ["meantime,", None]}.items():
        e = entries[n]
        e["candidates"] = [c for c in cands if c]
        e["word"] = e["candidates"][0]
        e["letter"] = first_letter(e["word"])
        e["ambiguous"] = len({first_letter(w) for w in e["candidates"]}) > 1 or None in cands
        e["basis"] = "irregular-interval"

    out = [entries[n] for n in sorted(entries)]
    (ROOT / "data/derived").mkdir(parents=True, exist_ok=True)
    (ROOT / "data/derived/doi_beale.json").write_text(json.dumps(
        {"description": __doc__.strip(), "irregular_intervals": [
            {"from": a, "to": b, "words": ws, "n_words": len(ws)} for a, b, ws in irregular],
         "words": out}, indent=1))
    amb = [e["n"] for e in out if e["ambiguous"]]
    print(f"{len(out)} numbered words; max n = {out[-1]['n']}; ambiguous numbers: {amb}")
    for a, b, ws in irregular:
        print(f"  irregular ({a})->({b}): {len(ws)} words: {' '.join(ws)}")


if __name__ == "__main__":
    main()
