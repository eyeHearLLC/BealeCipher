"""M8.78 (H296), stage A part 2: the period-spelling channel, and word-level plaintexts for the controls.

Sources (selected by the rule in beale/m878_sources.py; see results/period_spelling.md):
  PG 8419  The Journals of Lewis and Clark, 1804-1806 (printed literatim from the manuscripts)
  PG 62018 The Journal of Jacob Fowler (1821-22; Coues's edition, literatim)
Writer-disjoint split (fixed before any power was measured):
  group A (builds the channel that spells the controls): every 8419 entry not headed by Clark (Lewis, Ordway,
           Whitehouse and the others), and all of Fowler;
  group B (trains the period scorer and builds the tuning channel): the 8419 entries headed by Clark.
Neither group is used for the other's job. Control plaintexts come from M8.9's held-out books (text_id % 50 ==
17), which neither the standard model nor the period texts contain.

Channel (word-level substitution): every token of a group is lowercased and classed as a standard spelling (in
the standard lexicon of m878_sources), a variant of a common standard word (m878_sources.Matcher; a capitalized
variant counts only when its standard word is seen >= 1,000 times, which keeps most proper names out), or
neither (ignored). For each standard word s: P(v | s) = n(v as s) / (n(s) + sum of its variants). Applying the
channel replaces each plaintext word s by a variant v with that probability; words the group never shows are
left alone.

    .venv/bin/python -I beale/m878_channel.py build      # groups, channels A and B -> data/derived/period_spelling/
    .venv/bin/python -I beale/m878_channel.py passages   # held-out book texts as word lists (for the controls)
"""
import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import m878_sources as SRC  # noqa: E402

OUT = SRC.OUT
HEAD = re.compile(r"^\s*\[([A-Z][A-Za-z]+)[^\]\n]{0,60}?,\s*[A-Z][a-z]+\.? \d{1,2},? 18\d\d\]\s*$", re.M)
TOK = re.compile(r"[A-Za-z]+")
SOURCES = {8419: "The Journals of Lewis and Clark, 1804-1806", 62018: "The Journal of Jacob Fowler"}


def split_groups(T):
    """-> {"A": [texts], "B": [texts]}, and entry counts by writer."""
    lc = T[8419]
    marks = list(HEAD.finditer(lc))
    A, B, writers = [], [], Counter()
    for i, m in enumerate(marks):
        body = lc[m.end(): marks[i + 1].start() if i + 1 < len(marks) else len(lc)]
        w = m.group(1)
        writers[w] += 1
        (B if w == "Clark" else A).append(body)
    A.append(T[62018])
    return {"A": A, "B": B}, writers


def classify(texts, lex, mt):
    """-> (standard counts Counter, variant pairs Counter{(v, s)}, token count)"""
    std, var, ntok = Counter(), Counter(), 0
    for tx in texts:
        for w in TOK.findall(tx):
            if len(w) < 2:
                continue
            lw = w.lower()
            ntok += 1
            if lw in lex:
                std[lw] += 1
                continue
            if len(lw) < 3:
                continue
            s, _ = mt.nearest(lw)
            if s is None or len(s) < 3:
                continue
            if not w.islower() and mt.common[s] < 1000:
                continue
            var[(lw, s)] += 1
    return std, var, ntok


def build_channel(std, var):
    vs = defaultdict(dict)
    for (v, s), c in var.items():
        vs[s][v] = c
    ch = {}
    for s, d in vs.items():
        N = std.get(s, 0) + sum(d.values())
        ch[s] = {"n": N, "p": {v: c / N for v, c in sorted(d.items(), key=lambda x: -x[1])}}
    return ch


def cmd_build():
    meta = json.loads((OUT / "all_meta.json").read_text())
    T = SRC.texts([d for d in meta if d["text_id"] in SOURCES])
    groups, writers = split_groups(T)
    lexd = SRC.load_lexicon()
    lex = set(lexd)
    mt = SRC.Matcher(lexd)
    summary = {"sources": SOURCES, "entries_by_writer_8419": dict(writers.most_common())}
    for g, tx in groups.items():
        (OUT / f"group_{g}.txt").write_text("\n\n".join(tx))
        std, var, ntok = classify(tx, lex, mt)
        ch = build_channel(std, var)
        (OUT / f"channel_{g}.json").write_text(json.dumps(ch))
        nvar = sum(var.values())
        summary[g] = {"texts": len(tx), "tokens": ntok, "letters": sum(len(re.sub("[^A-Za-z]", "", t)) for t in tx),
                      "variant_tokens": nvar, "variant_rate": nvar / max(1, ntok), "standard_words_with_variants":
                      len(ch), "variant_types": len({v for v, _ in var}),
                      "top": [f"{v}>{s} {c}" for (v, s), c in var.most_common(30)]}
        print(g, {k: v for k, v in summary[g].items() if k != "top"})
    (OUT / "channel_summary.json").write_text(json.dumps(summary, indent=1))


# ---------------------------------------------------------------------------------------- applying the channel
_CH = {}


def channel(g):
    if g not in _CH:
        _CH[g] = json.loads((OUT / f"channel_{g}.json").read_text())
    return _CH[g]


def apply_channel(words, g, rng):
    ch = channel(g)
    out, changed = [], 0
    for w in words:
        e = ch.get(w)
        if e:
            r = rng.random()
            acc = 0.0
            for v, p in e["p"].items():
                acc += p
                if r < acc:
                    out.append(v)
                    changed += 1
                    break
            else:
                out.append(w)
        else:
            out.append(w)
    return out, changed


def letters(words):
    t = "".join(words)
    return np.frombuffer(t.encode(), np.uint8).astype(np.int64) - 97


# ---------------------------------------------------------------------------------------- held-out passages
def cmd_passages():
    from beale.keyless_lm import heldout_books
    ids = {b["id"] for b, L, _ in heldout_books() if len(L) >= 20000}
    meta = json.loads((OUT / "all_meta.json").read_text())
    T = SRC.texts([d for d in meta if d["text_id"] in ids])
    books = {}
    for tid, tx in T.items():
        w = [x.lower() for x in TOK.findall(SRC.norm(tx))]
        if sum(map(len, w)) >= 20000:
            books[str(tid)] = w
    (OUT / "heldout_words.json").write_text(json.dumps(books))
    print(len(books), "held-out books as word lists")


_HW = None


def heldout_words():
    global _HW
    if _HW is None:
        d = json.loads((OUT / "heldout_words.json").read_text())
        _HW = [d[k] for k in sorted(d, key=int)]
    return _HW


def prose_words(rng, n):
    """Words of a random passage of a held-out book (start after the first 5% of words), >= n + 60 letters."""
    B = heldout_words()
    W = B[int(rng.integers(len(B)))]
    s = int(rng.integers(len(W) // 20, len(W) - n))
    out, L = [], 0
    while L < n + 60 and s < len(W):
        out.append(W[s])
        L += len(W[s])
        s += 1
    return out


def names_words(rng, nmin):
    """beale.b3_fabrication_model.names_list, returning words (same vocabulary, styles and draws)."""
    from beale.b3_fabrication_model import COUNTIES, GIVEN_F, GIVEN_M, RELS, STATES, SURNAMES, TOWNS
    ch = lambda xs: xs[int(rng.integers(len(xs)))]  # noqa: E731
    style = int(rng.integers(5))
    verbose = rng.random() < 0.5
    words = []
    while sum(map(len, words)) < nmin + 60:
        s = style if style < 4 else int(rng.integers(4))
        first, last = ch(GIVEN_M), ch(SURNAMES)
        rel = ch(RELS)
        rfirst = ch(GIVEN_F) if rel in ("wife", "mother", "sister", "daughter") else ch(GIVEN_M)
        rlast = last if rng.random() < 0.8 else ch(SURNAMES)
        place = ch(COUNTIES) if rng.random() < 0.7 else ch(TOWNS)
        if s == 0:
            words += [first, last] + (["next", "of", "kin"] if verbose else []) + [rel, rfirst, rlast]
            words += (["residence"] if verbose else []) + [place]
            if place in COUNTIES:
                words += ["county"] if verbose else []
            words += [ch(STATES)] if rng.random() < 0.5 else []
        elif s == 1:
            words += [first, last, rel, rfirst] + (["of"] if verbose else []) + [place]
        elif s == 2:
            words += [first, last] + (["of"] if verbose else []) + [place]
            if verbose and place in COUNTIES:
                words += ["county"]
        else:
            words += [last, place]
    return words


def plain_pair(rng, n, kind, g="A"):
    """-> (clean letters[n], period-spelled letters[n], words changed / words used)."""
    words = prose_words(rng, n) if kind == "prose" else names_words(rng, n)
    pw, changed = apply_channel(words, g, rng)
    c, p = letters(words)[:n], letters(pw)[:n]
    # words that fall inside the first n letters
    used, L = 0, 0
    for w in pw:
        if L >= n:
            break
        L += len(w)
        used += 1
    return c, p, changed / max(1, len(words))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "passages"])
    a = ap.parse_args()
    {"build": cmd_build, "passages": cmd_passages}[a.cmd]()
