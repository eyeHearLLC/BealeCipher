"""Candidate numberings of the Declaration of Independence as printed in the 1885 pamphlet.

A numbering maps an integer n -> the word Beale would have counted as word n.

Variants
--------
sequential        : plain running count of whitespace tokens (hyphenated = 1 word)
sequential_hyph2  : running count, hyphenated compounds (self-evident, fellow-citizens) = 2 words
printed_back      : every word carrying a printed marker (N) gets N; the words between two
                    markers are numbered counting *backwards* from the later marker.
                    After the last marker (816) we continue counting forwards.
printed_fwd       : like printed_back but words between markers are numbered counting
                    *forwards* from the earlier marker.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_tokens(path=ROOT / "data/sources/wikisource.json"):
    return json.loads(Path(path).read_text())["doi_tokens"]


def norm(word: str) -> str:
    return re.sub(r"[^A-Za-z\-—']", "", word)


def first_letter(word: str) -> str:
    m = re.search(r"[A-Za-z]", word)
    return m.group(0).lower() if m else "?"


def _split_hyph(tokens):
    out = []
    for w, m in tokens:
        parts = [p for p in re.split(r"[-—]", w) if re.search(r"[A-Za-z]", p)]
        if len(parts) > 1:
            for p in parts[:-1]:
                out.append([p, None])
            out.append([parts[-1], m])
        else:
            out.append([w, m])
    return out


def numbering(variant: str, tokens=None) -> dict[int, str]:
    tokens = tokens if tokens is not None else load_tokens()
    if variant.endswith("_hyph2"):
        tokens = _split_hyph(tokens)
        variant = variant[: -len("_hyph2")]
    words = [w for w, _ in tokens]
    if variant == "sequential":
        return {i + 1: w for i, w in enumerate(words)}

    marks = [(i, m) for i, (_, m) in enumerate(tokens) if m is not None]
    num = {}
    if variant == "printed_back":
        prev_i = -1
        for i, m in marks:
            for k, j in enumerate(range(i, prev_i, -1)):
                n = m - k
                if n >= 1:
                    num.setdefault(n, words[j])  # keep the later-printed word on collisions
            prev_i = i
    elif variant == "printed_fwd":
        prev_i, prev_m = -1, 0
        for i, m in marks:
            for k, j in enumerate(range(prev_i + 1, i)):
                num.setdefault(prev_m + 1 + k, words[j])
            num[m] = words[i]
            prev_i, prev_m = i, m
    else:
        raise ValueError(variant)
    last_i, last_m = marks[-1]
    for k, j in enumerate(range(last_i + 1, len(words))):
        num[last_m + 1 + k] = words[j]
    return num


VARIANTS = ["sequential", "sequential_hyph2", "printed_back", "printed_fwd", "printed_back_hyph2", "printed_fwd_hyph2"]


def decode(cipher, num: dict[int, str]) -> str:
    return "".join(first_letter(num[n]) if n in num else "?" for n in cipher)
