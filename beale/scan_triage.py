"""M8.2: triage of the full-Gutenberg scan hits under results/acceptance_rule.md.

For every book with a hit that the triage tags did not explain, re-load the book from the same local copy,
rebuild the word stream exactly as the scan did, and apply condition A2 (held-out halves):
  choose the start using one half of the cipher only (best quadgram score over every start in the book),
  decode the other half at that start, and score it against 400 shuffles of itself. A2 passes when both
  directions reach z >= 3.0.

    NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.scan_triage  -> data/derived/scan_triage/a2_untagged.json
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.drift_refine import load_books  # noqa: E402
from beale.m6_keysearch import P4, slide_scores, word_initials  # noqa: E402
from beale.ngram import strip_gutenberg  # noqa: E402

SNAP = ROOT / "data/derived/scan_final/results_final.jsonl"
HITS = ROOT / "data/derived/scan_final/hits_final.jsonl"
OUT = ROOT / "data/derived/scan_triage/a2_untagged.json"


def q(d):
    d = np.asarray(d)
    return float(P4[((d[:-3] * 26 + d[1:-2]) * 26 + d[2:-1]) * 26 + d[3:]].mean())


def zshuf(d, rng, n=400):
    o = q(d)
    sh = np.array([q(rng.permutation(d)) for _ in range(n)])
    return (o - sh.mean()) / sh.std()


def decode(W, c, s):
    idx = s + np.asarray(c) - 1
    ok = (idx >= 0) & (idx < len(W))
    d = W[idx[ok]]
    return d[(d >= 0) & (d < 26)]


def a2(W, c, rng):
    c = np.asarray(c, np.int64)
    h = len(c) // 2
    out = []
    for fit, test in ((c[:h], c[h:]), (c[h:], c[:h])):
        sc = slide_scores(W, fit, P4)
        s = int(np.argmax(sc))
        out.append({"start_fit": s + 1, "z_heldout": round(zshuf(decode(W, test, s), rng), 2)})
    return out


def main():
    rng = np.random.default_rng(0)
    from beale.gutenberg_scan import TARGETS
    T = {k: np.asarray(v, np.int64) for k, v in TARGETS["quad"].items()}
    snap = {}
    for line in open(SNAP):
        r = json.loads(line)
        snap[str(r["id"])] = r
    hits = [json.loads(line) for line in open(HITS)]
    books = {}
    for h in hits:
        if not h.get("likely_artifact") and h["stat"] == "quad":  # A2 applies to decipherment claims
            books.setdefault(str(h["id"]), []).append(h)
    needed = {}
    for b in books:
        r = snap.get(b)
        if r and r.get("source") and r.get("file"):
            needed.setdefault((r["source"], r["file"]), {})[int(b) if str(b).isdigit() else b] = r.get("raw_id")
    texts = load_books(needed)
    res = []
    for b, hs in books.items():
        r = snap.get(b)
        text = texts.get((r.get("source"), int(b) if b.isdigit() else b)) if r else None
        if text is None:
            res.append({"id": b, "error": "text not in local copies (mirror-only)"})
            continue
        for conv in sorted({h.get("hyphens") for h in hs}, key=str):
            W = word_initials(strip_gutenberg(text), split_hyphens=(conv == "split"))
            for t in sorted({h["target"] for h in hs if h.get("hyphens") == conv}):
                if t not in T:
                    continue
                row = {"id": b, "title": (r.get("title") or "")[:70], "target": t, "hyphens": conv, "n_words": int(len(W)),
                       "a2": a2(W, T[t], rng)}
                row["a2_pass"] = all(x["z_heldout"] >= 3.0 for x in row["a2"])
                res.append(row)
                print(f"#{b:>6} {t:9s} hs={str(conv):5s} held-out z: "
                      f"{row['a2'][0]['z_heldout']:+.2f} / {row['a2'][1]['z_heldout']:+.2f}  pass={row['a2_pass']}", flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1))
    print(f"-> {OUT.relative_to(ROOT)}; A2 passes: {sum(1 for x in res if x.get('a2_pass'))} of {len(res)}")


if __name__ == "__main__":
    main()
