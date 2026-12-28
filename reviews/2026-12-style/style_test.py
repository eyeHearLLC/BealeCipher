"""Did one writer produce the letters and the narrative around them? Two methods, one calibration.

Every number a method gives the pamphlet is read against books where the answer is known (books.tsv):
  invented   a novelist's narrative around letters the novelist made up        one writer
  genuine    an editor's narrative around someone else's real letters          two writers
Both have the shift from narrative to letters that the pamphlet has, at the pamphlet's lengths.

  General Impostors   as in beale/stylometry.py, unchanged, on the 100 commonest function words
  LambdaG             Nini et al. (arXiv 2403.08462): how much better a small grammar model of the narrative
                      predicts the letters than models of the same size built from other writers. Order 10,
                      Kneser-Ney, discount 0.75, 30 reference models. Content words are masked with a word
                      list here, not a part-of-speech tagger, and punctuation is dropped.
Each runs with personal pronouns masked and with them kept.

    python style_test.py ROOT WORK books.tsv calibrate   # never opens the pamphlet
    python style_test.py ROOT WORK books.tsv score       # refuses unless calibrate has finished
"""
import csv
import json
import re
import sys
from collections import defaultdict
from math import log
from multiprocessing import Pool
from pathlib import Path

import numpy as np

SEED, DRAWS, REFS, ORDER, DISCOUNT = 20270105, 5, 30, 10, 0.75
NQ, NK = 2701, 3968
VARIANTS = ("impostors", "impostors+pronouns", "lambdag", "lambdag+pronouns")
FS = {"impostors": "fw100", "impostors+pronouns": "fw100+pron"}
GATE_AUC, MIN_GROUPS = 0.75, 20
MIXES = (0.25, 0.5, 0.75)
ABBR = re.compile(r"\b(Mr|Mrs|Messrs|Dr|St|Mo|Va|Esq|Jr|Sr|Gen|Col|Capt|Lieut|Gov|Hon|Rev|No|Mt|Ft|viz|vs|etc|[A-Z])\.")


def sentences(text):
    t = ABBR.sub(r"\1", text.replace("\n", " "))
    return [s for s in re.split(r"(?<=[.!?])[\"')\]]*\s+", t) if ST.tokens(s)]


# ------------------------------------------------------------------ LambdaG
def mask(sent, pronouns):
    out = []
    for w in ST.tokens(sent):
        if w in ST.PERSONAL:
            out.append(w if pronouns else "@")
        else:
            out.append(w if w in ST.FUNCTION else "#")
    return ["<s>"] + out + ["</s>"]


class Grammar:
    """Interpolated Kneser-Ney: raw counts at the longest context, continuation counts below it."""

    def __init__(self, sents):
        count = defaultdict(int)
        for s in sents:
            for i in range(1, len(s)):
                for n in range(1, ORDER + 1):
                    if i - n + 1 < 0:
                        break
                    count[tuple(s[i - n + 1: i + 1])] += 1
        cont = defaultdict(int)
        for g in count:
            if len(g) > 1:
                cont[g[1:]] += 1
        self.num, self.den, self.kinds = {}, defaultdict(int), defaultdict(int)
        for g, c in count.items():
            # an n-gram that opens a sentence has no left neighbor, so its raw count stands
            v = c if len(g) == ORDER or g[0] == "<s>" else cont.get(g, c)
            self.num[g] = v
            self.den[g[:-1]] += v
            self.kinds[g[:-1]] += 1

    def logp(self, ctx, w):
        p = 1.0 / VOCAB
        for n in range(len(ctx) + 1):
            c = ctx[len(ctx) - n:]
            d = self.den.get(c)
            if not d:
                break
            p = max(self.num.get(c + (w,), 0) - DISCOUNT, 0) / d + DISCOUNT * self.kinds[c] / d * p
        return log(p)


def lambdag(q_sents, k_sents, refs, pronouns):
    G = Grammar([mask(s, pronouns) for s in k_sents])
    tot = n = 0
    for s in q_sents:
        s = mask(s, pronouns)
        for i in range(1, len(s)):
            ctx, w = tuple(s[max(0, i - ORDER + 1): i]), s[i]
            tot += G.logp(ctx, w) - np.mean([R.logp(ctx, w) for R in refs])
            n += 1
    return tot / n


# ------------------------------------------------------------------ texts
def run_from(parts, n, rng):
    """Parts in book order from a random start, wrapping, until n words; cut to whole sentences."""
    i, out, c = int(rng.integers(len(parts))), [], 0
    for j in range(len(parts)):
        for s in sentences(parts[(i + j) % len(parts)]):
            k = len(ST.tokens(s))
            if c + k > n:
                return out
            out.append(s)
            c += k
    return out


def draws(book, rng, fixed=False):
    return [(run_from(book["letters"], NQ, rng), run_from(book["narrative"], NK, rng)) for _ in range(DRAWS)]


def mixed(q, k, narrative, share, rng):
    """The letters with `share` of their sentences swapped for the editor's own (none of them in k)."""
    inside = set(k)
    spare = [s for p in narrative for s in sentences(p) if s not in inside]
    if len(spare) < len(q):
        return None
    take = rng.choice(len(spare), len(q), replace=False)
    swap = rng.random(len(q)) < share
    return [spare[take[i]] if swap[i] else s for i, s in enumerate(q)]


# ------------------------------------------------------------------ set-up shared by the workers
def setup(root):
    global ST, VOCAB, SP, SMP, SCALERS, REFSETS
    sys.path.insert(0, str(root))
    import beale.stylometry as ST_
    ST = ST_
    ST.FEATURE_SETS = tuple(FS.values())
    VOCAB = len(ST.FUNCTION) + 4
    works = ST.load_pool()                                 # the 54 authors of the published test, from its cache
    rng = np.random.default_rng(SEED)
    SP = ST.Space(works, [])
    SP.build_chars()
    SMP = ST.Sampler(SP, works, rng)
    SCALERS = {fs: ST.Scaler(SP, SMP.by_author, fs, rng) for fs in FS.values()}
    by_author = defaultdict(list)
    for w in works:
        by_author[w.author].append(w.text)
    pool = {a: [s for t in ts for s in sentences(t)] for a, ts in by_author.items()}
    names = sorted(pool)
    REFSETS = []
    for _ in range(REFS):
        out, c = [], 0
        while c < NK:
            a = pool[names[rng.integers(len(names))]]
            s = a[rng.integers(len(a))]
            out.append(s)
            c += len(ST.tokens(s))
        REFSETS.append(out)
    global REFS_M
    REFS_M = {p: [Grammar([mask(s, p) for s in r]) for r in REFSETS] for p in (False, True)}


def scores(q, k, rng, skip=()):
    others = [a for a in rng.permutation(SMP.authors) if a not in skip][: len(SMP.authors) - 2]
    dq, dk = (SP.text_doc(" ".join(x)) for x in (q, k))
    r = ST.compare(SP, SCALERS, SMP, dq, dk, others, rng, sets=ST.FEATURE_SETS)
    return {"impostors": r["fw100"]["gi"], "impostors+pronouns": r["fw100+pron"]["gi"],
            "lambdag": lambdag(q, k, REFS_M[False], False), "lambdag+pronouns": lambdag(q, k, REFS_M[True], True)}


def one_book(a):
    book, seed = a
    rng = np.random.default_rng([SEED, seed])
    out = {"pid": book["pid"], "kind": book["kind"], "group": book["group"], "plain": [], "mixed": {str(m): [] for m in MIXES}}
    for i, (q, k) in enumerate(draws(book, rng)):
        out["plain"].append(scores(q, k, rng, book["skip"]))
        if book["kind"] == "genuine" and i < 2:
            for m in MIXES:
                x = mixed(q, k, book["narrative"], m, rng)
                if x:
                    out["mixed"][str(m)].append(scores(x, k, rng, book["skip"]))
    return out


# ------------------------------------------------------------------ calibration
def fit(x, y, w):
    """Logistic regression on one standardized score, classes weighted equally -> log likelihood ratio."""
    m, s = np.average(x, weights=w), np.sqrt(np.average((x - np.average(x, weights=w)) ** 2, weights=w)) + 1e-9
    X, b = np.c_[np.ones(len(x)), (x - m) / s], np.zeros(2)
    for _ in range(50):
        p = 1 / (1 + np.exp(-X @ b))
        g = X.T @ (w * (y - p)) - 0.01 * b
        H = (X * (w * p * (1 - p))[:, None]).T @ X + 0.01 * np.eye(2)
        d = np.linalg.solve(H, g)
        b += d
        if abs(d).max() < 1e-8:
            break
    return lambda v: b[0] + b[1] * (v - m) / s


def table(books, v):
    x, y, w = [], [], []
    for k, lab in (("invented", 1), ("genuine", 0)):
        bs = [b for b in books if b["kind"] == k]
        size = defaultdict(int)
        for b in bs:
            size[b["group"]] += len(b["plain"])
        for b in bs:                                       # every group weighs the same within its kind
            for d in b["plain"]:
                x.append(d[v]), y.append(lab), w.append(50 / len(size) / size[b["group"]])
    return map(np.array, (x, y, w))


def auc(books, v):
    x, y, w = table(books, v)
    a, b, wa, wb = x[y == 1], x[y == 0], w[y == 1], w[y == 0]
    cmp = (a[:, None] > b[None]) + 0.5 * (a[:, None] == b[None])
    return float((cmp * wa[:, None] * wb[None]).sum() / wa.sum() / wb.sum())


def resample(books, rng):
    """Whole groups (books that share a narrator or a letter writer), within each kind."""
    out = []
    for k in ("invented", "genuine"):
        g = defaultdict(list)
        for b in books:
            if b["kind"] == k:
                g[b["group"]].append(b)
        names = sorted(g)
        for j, i in enumerate(rng.integers(len(names), size=len(names))):
            out += [{**b, "group": j} for b in g[names[i]]]
    return out


def ratio(books, v, value, cap):
    return float(np.exp(np.clip(fit(*table(books, v))(value), -log(cap), log(cap))))


def main():
    root, work, sheet, mode = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3], sys.argv[4]
    cal = work / "calibration.json"
    if mode == "calibrate":
        rows = [r for r in csv.DictReader(open(sheet), delimiter="\t") if r["use"] == "1"]
        books = []
        for i, r in enumerate(rows):
            b = json.loads((work / "books" / f"{r['pid']}.json").read_text())
            bad = {int(x) for x in r["drop_letters"].split()}
            let = [x for n, x in enumerate(b["letters"], 1) if n not in bad]
            nl, nn = (sum(len(re.findall(r"[a-z]+(?:'[a-z]+)*", x.lower().replace("’", "'"))) for x in y)
                      for y in (let, b["narrative"]))
            if nl < NQ or nn < NK:
                print("left out, too short:", r["pid"], nl, nn)
                continue
            books.append(({"pid": r["pid"], "kind": r["kind"], "group": r["group"], "skip": r["skip"].split(),
                           "letters": let, "narrative": b["narrative"]}, i))
        with Pool(6, setup, (root,)) as p:
            res = []
            for n, x in enumerate(p.imap_unordered(one_book, books)):
                res.append(x)
                if n % 10 == 9:
                    print(n + 1, "of", len(books), flush=True)
        rep = {"n": {k: len({b["group"] for b in res if b["kind"] == k}) for k in ("invented", "genuine")},
               "n_books": {k: sum(b["kind"] == k for b in res) for k in ("invented", "genuine")},
               "auc": {v: auc(res, v) for v in VARIANTS}, "books": res}
        cal.write_text(json.dumps(rep))
        print(rep["n"], rep["n_books"], rep["auc"])
        return
    c = json.loads(cal.read_text())
    books, rng = c["books"], np.random.default_rng(SEED + 1)
    setup(root)
    seg = json.loads((root / "data/sources/beale_papers_text.json").read_text())["segments"]
    q, k = sentences(seg["beale_all"]["text"]), sentences(seg["narrator"]["text"])
    rows = [scores(q, k, rng) for _ in range(20)]
    cap, out = min(c["n"].values()), {}
    for v in VARIANTS:
        val = float(np.mean([r[v] for r in rows]))
        boot = [ratio(resample(books, rng), v, val, cap) for _ in range(1000)]
        g, inv = [[np.mean([d[v] for d in b["plain"]]) for b in books if b["kind"] == kd] for kd in ("genuine", "invented")]
        out[v] = {"score": val, "auc": c["auc"][v], "passes_gate": c["auc"][v] >= GATE_AUC and cap >= MIN_GROUPS,
                  "ratio": ratio(books, v, val, cap), "low5": float(np.quantile(boot, .05)), "high95": float(np.quantile(boot, .95)),
                  "genuine_books_at_or_above": int(np.sum(np.array(g) >= val)), "n_genuine": len(g),
                  "invented_books_at_or_above": int(np.sum(np.array(inv) >= val)), "n_invented": len(inv),
                  "genuine_mixed_median_ratio": {m: float(np.median([ratio(books, v, d[v], cap) for b in books
                                                                     for d in b["mixed"][m]] or [np.nan]))
                                                 for m in map(str, MIXES)}}
    (work / "beale_score.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
