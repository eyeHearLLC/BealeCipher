"""Non-English plaintext hypotheses for B1, B1 part 2 and B3 (Spanish, French, German, Latin,
Italian, Dutch; English kept alongside as the reference).

Every earlier test (M4-M7, the key scans) scored decodes with the English quadgram model. Here each
language gets its own model, and three questions are asked:

  1. models    Per-language quadgram model + letter frequencies from the 2026 Project Gutenberg copy
               (data/raw/hf_pgen, local). Books are split train / held-out; held-out windows of each
               language are scored under every model (cross-entropy matrix, language-ID accuracy).
  2. book      Book cipher on the Declaration with non-English plaintext: B1, B1 part 2 and B3
               decoded with Beale's numbering, the plain counts (hyphens joined / split) and offsets
               -30..+30, each decode scored under each language against order-shuffled copies of
               itself. Positive controls: held-out Spanish / French (and every other language)
               encoded on the DoI exactly as B2 was, clean and with 25% of numbers corrupted.
  3. homophonic Key-free homophonic solve (M4's annealer kernel, homophonic._anneal, fed each
               language's quadgrams and letter frequencies; the book-cipher prior stays English
               word initials, since the key text may be English whatever the plaintext). Calibrated
               per language at each cipher's size (genuine simulations: held-out plaintext of that
               language, English key text, key length tuned to the cipher's symbol count, vs
               order-shuffled controls), then the real cipher against its own shuffles.

Letter folding (plaintext must be spelled with the 26 letters a key text can supply):
  * accents and diacritics are dropped (a/e/i/o/u acute/grave/circumflex, c-cedilla -> c,
    Dutch/French diaeresis -> base letter), as telegraph and typewriter practice did;
  * Spanish n-tilde -> n (the usual substitution when the tilde is unavailable);
  * German a/o/u-umlaut -> ae/oe/ue and sharp s -> ss (the standard German transliteration when
    umlauts are unavailable; folding to bare a/o/u would invent spellings no German writer used);
  * ae/oe ligatures -> ae/oe, long s -> s, o-slash -> o, thorn -> th, eth -> d (all languages);
  * letters with no Latin base (Greek, Cyrillic quotations) are dropped. (m6_keysearch._Fold maps
    them to 'x' instead: right for counting word initials, wrong for a plaintext letter stream.)
Paragraph filter: Gutenberg's non-English books often carry English introductions, notes and
vocabularies. A paragraph is kept only if it has >= 10 words, its share of the language's own
function words is at least T_MIN, and its share of unambiguous English function words is < 30% of
that.

    .venv/bin/python -m beale.other_languages corpus
    .venv/bin/python -m beale.other_languages models
    .venv/bin/python -m beale.other_languages book
    .venv/bin/python -m beale.other_languages homophonic LANG [TARGET ...]   # one language per process
    .venv/bin/python -m beale.other_languages cost
    .venv/bin/python -m beale.other_languages report      -> results/other_languages.json
"""
import json
import math
import re
import sys
import time
import unicodedata
from collections import defaultdict
from statistics import NormalDist
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import stats as S  # noqa: E402
from beale.ngram import NGram, strip_gutenberg  # noqa: E402

OUT = ROOT / "data/derived/other_languages"
RESULT = ROOT / "results/other_languages.json"
LANGS = ["es", "fr", "de", "la", "it", "nl"]
ALL = LANGS + ["en"]
NAMES = {"es": "Spanish", "fr": "French", "de": "German", "la": "Latin", "it": "Italian", "nl": "Dutch",
         "en": "English"}
TRAIN_LETTERS = 25_000_000
TEST_LETTERS = 3_000_000
CAP_TRAIN, CAP_TEST = 1_500_000, 250_000   # per-book caps, so no single book dominates
SEED = 20261204
_N = NormalDist()


def _pdf(x, mu, sd):
    return math.exp(-0.5 * ((x - mu) / sd) ** 2) / (sd * math.sqrt(2 * math.pi))

# ------------------------------------------------------------------------------------- folding
_SPECIAL = {"ß": "ss", "ẞ": "ss", "æ": "ae", "Æ": "ae", "œ": "oe", "Œ": "oe", "ø": "o", "Ø": "o",
            "þ": "th", "Þ": "th", "ð": "d", "Ð": "d", "ł": "l", "Ł": "l", "ı": "i", "ſ": "s", "ĳ": "ij",
            "Ĳ": "ij"}
_UMLAUT = {"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "ae", "Ö": "oe", "Ü": "ue"}


class _PlainFold(dict):
    """str.translate table for a plaintext letter stream: special letters as above, otherwise the
    NFKD base letter if it is a-z, otherwise '' (non-Latin letters dropped). ASCII passes through."""
    def __init__(self, extra=None):
        super().__init__({ord(k): v for k, v in {**_SPECIAL, **(extra or {})}.items()})

    def __missing__(self, o):
        if o < 128:
            v = chr(o)
        else:
            c = unicodedata.normalize("NFKD", chr(o))[:1]
            v = c if c.isascii() and c.isalpha() else ("" if chr(o).isalpha() else " ")
        self[o] = v
        return v


FOLDS = {lang: _PlainFold(_UMLAUT if lang == "de" else None) for lang in ALL}


def fold(text, lang):
    return text.translate(FOLDS[lang]).lower()


def letters_of(text, lang):
    """-> int8 array of letter indices 0..25 of the folded text."""
    s = re.sub(r"[^a-z]", "", fold(text, lang))
    return (np.frombuffer(s.encode("ascii"), np.uint8) - 97).astype(np.int8)


# ------------------------------------------------------------------------------- paragraph filter
# function words, written as they look AFTER folding; English list = unambiguous English words only
# (no 'a', 'in', 'is', 'of', 'was', 'his', 'he', 'her', 'will', 'an', 'die', 'so', ...)
FUNC = {
    "es": "de la que el en y los del se las por un con no una su para es al lo como mas pero sus le ya o "
          "fue este ha si porque esta entre cuando muy sin sobre tambien me hasta hay donde quien desde "
          "todo nos durante todos uno les ni contra otros ese eso ante ellos e esto mi antes algunos unos "
          "yo otro otras otra tanto esa estos mucho nada muchos cual poco ella estas algo era habia",
    "fr": "de la le et les des en un du une que est pour qui dans par plus pas au sur ne se ce il sont "
          "avec son aux mais ou nous comme elle sa ses lui je vous ils cette leur etait tout bien sans y "
          "meme on avait elles leurs dont",
    "de": "der die und in den von zu das mit sich des auf fuer ist im dem nicht ein eine als auch es an "
          "werden aus er hat dass sie nach wird bei einer um am sind noch wie einem ueber einen so zum war "
          "haben nur oder aber vor zur bis mehr durch man sein wurde sei ich wenn doch ihr ihm ihn daß dass",
    "la": "et in est non ad cum quod ut sed qui quae de ex a ab per sunt esse si enim nec autem etiam "
          "quam quo haec hoc id eius atque vel aut se sibi inter tamen ac neque ita iam nam quid erat sic "
          "eo ego tu nos post ante pro sub super apud quia igitur ergo ille illa illud ipse omnia omnes "
          "quoque suis suo sua eum eam",
    "it": "di e il la che in a per un del non una con si da le i della al lo gli come piu ma dei nel "
          "alla se delle sono ha anche era questo quando mi cui gia suo sua ed o tutto ne egli ella poi "
          "molto nella dal dalla degli essere",
    "nl": "de en van het een in is dat op te zijn met voor niet aan er die hij om ook als dan maar bij "
          "of door uit naar nog wat wel zij ze zich tot ik je hun deze was worden werd haar kan al geen "
          "men over wordt zoo zeer toen heeft hebben",
    "en": "the and to that which with for it this be by are were have from they their been had would "
          "you she him there when what who these those into upon shall our not but its has my your them than",
}
FUNC = {k: set(v.split()) for k, v in FUNC.items()}
T_MIN = {"es": 0.15, "fr": 0.15, "de": 0.15, "la": 0.10, "it": 0.15, "nl": 0.15, "en": 0.15}
_PARA = re.compile(r"\n[ \t]*\n")
_WORD = re.compile(r"[a-z]+")


def filter_paragraphs(text, lang, stats=None):
    keep = []
    for para in _PARA.split(text):
        w = _WORD.findall(fold(para, lang))
        n = len(w)
        ok = False
        if n >= 10:
            t = sum(x in FUNC[lang] for x in w) / n
            e = 0.0 if lang == "en" else sum(x in FUNC["en"] for x in w) / n
            ok = t >= T_MIN[lang] and e < 0.3 * t
        if stats is not None:
            stats["kept" if ok else "dropped"] += len(para)
        if ok:
            keep.append(para)
    return "\n\n".join(keep)


# ------------------------------------------------------------------------------------- corpus
def _pgen_meta():
    """-> list of (file_index, row, pg_id, lang_tag_tuple|None, n_chars, title) for every pgen row."""
    import pyarrow.parquet as pq
    from beale.gutenberg_scan import INDEX_PATH, parse_index
    from beale.hf_scan import Source
    src = Source("pgen")
    um = src._uuid_map()
    idx = {e.id: e for e in parse_index(INDEX_PATH)[0]}
    rows = []
    for fi, f in enumerate(src.files()):
        t = pq.read_table(f, columns=["id", "language", "cleaned_text_length", "title"]).to_pylist()
        for r, d in enumerate(t):
            pid = um.get(d["id"])
            tags = tuple(idx[pid].langs) if pid in idx else None
            rows.append((fi, r, pid, tags, d["cleaned_text_length"] or 0, d["title"] or "", d["language"]))
    return src, rows


def _period_english_ids():
    return {int(m.group(1)) for f in (ROOT / "data/corpus/gutenberg").glob("pg*.txt")
            if (m := re.match(r"pg(\d+)", f.stem))}


def build_corpus():
    """Select books per language (random order, fixed seed), filter, fold, split by book into
    held-out (first ~3M letters) and training (next ~25M letters). Writes OUT/<lang>.npz."""
    import pyarrow.parquet as pq
    OUT.mkdir(parents=True, exist_ok=True)
    src, rows = _pgen_meta()
    files = src.files()
    rng = np.random.default_rng(SEED)
    excl = _period_english_ids()
    plan = {}  # lang -> ordered candidate list
    for lang in ALL:
        if lang == "en":  # English: held-out text only (the model is beale.ngram's)
            cand = [r for r in rows if not r[3] and r[6] in ("en", "english") and r[2] is not None
                    and r[2] not in excl and r[4] > 100_000]
        else:
            cand = [r for r in rows if r[3] == (NAMES[lang],) and r[2] is not None and r[4] > 20_000]
        cand = [cand[i] for i in rng.permutation(len(cand))]
        # enough books to reach the targets with a 2x margin for filtering losses
        need = (TEST_LETTERS if lang == "en" else TEST_LETTERS + TRAIN_LETTERS) * 2
        sel, tot = [], 0
        for r in cand:
            sel.append(r)
            tot += min(r[4], 2 * CAP_TRAIN)
            if tot > need:
                break
        plan[lang] = sel
        print(lang, "candidates", len(cand), "planned", len(sel), flush=True)
    by_group = defaultdict(list)  # (file, row_group) -> [(row_in_group, lang, rank)]
    rg_rows = {}
    for lang, sel in plan.items():
        for rank, r in enumerate(sel):
            fi, row = r[0], r[1]
            if fi not in rg_rows:
                md = pq.ParquetFile(files[fi]).metadata
                rg_rows[fi] = np.cumsum([0] + [md.row_group(i).num_rows for i in range(md.num_row_groups)])
            g = int(np.searchsorted(rg_rows[fi], row, side="right") - 1)
            by_group[(fi, g)].append((row - int(rg_rows[fi][g]), lang, rank))
    texts = {lang: {} for lang in ALL}  # lang -> rank -> (pg_id, letters, filter stats)
    t0 = time.time()
    for (fi, g), items in sorted(by_group.items()):
        col = pq.ParquetFile(files[fi]).read_row_group(g, columns=["text"]).column(0)
        for rr, lang, rank in items:
            raw = strip_gutenberg(col[rr].as_py() or "")
            st = defaultdict(int)
            body = filter_paragraphs(raw, lang, st)
            texts[lang][rank] = (plan[lang][rank][2], letters_of(body, lang), dict(st),
                                 plan[lang][rank][5][:80])
    print(f"read {len(by_group)} row groups in {time.time() - t0:.0f}s", flush=True)
    summary = {}
    for lang in ALL:
        test, train, books_test, books_train, kept, dropped = [], [], [], [], 0, 0
        nt = ntr = 0
        for rank in sorted(texts[lang]):
            pid, a, st, title = texts[lang][rank]
            kept, dropped = kept + st.get("kept", 0), dropped + st.get("dropped", 0)
            if len(a) < 5000:
                continue
            if nt < TEST_LETTERS:
                a = a[:CAP_TEST]
                test.append(a)
                books_test.append([pid, title, int(len(a))])
                nt += len(a)
            elif lang != "en" and ntr < TRAIN_LETTERS:
                a = a[:CAP_TRAIN]
                train.append(a)
                books_train.append([pid, title, int(len(a))])
                ntr += len(a)
        test = np.concatenate(test)
        d = {"test": test, "books_test": np.array(json.dumps(books_test))}
        info = {"n_test": int(len(test)), "n_books_test": len(books_test),
                "filter_kept_chars_share": round(kept / max(1, kept + dropped), 3)}
        if lang != "en":
            train = np.concatenate(train)
            d.update(tables(train))
            d["books_train"] = np.array(json.dumps(books_train))
            info.update(n_train=int(len(train)), n_books_train=len(books_train))
        np.savez_compressed(OUT / f"{lang}.npz", **d)
        summary[lang] = info
        print(lang, info, flush=True)
    (OUT / "corpus_summary.json").write_text(json.dumps(summary, indent=1))
    return summary


def tables(a):
    """quadgram etc. tables exactly as beale.ngram.train builds them."""
    a = a.astype(np.int64)
    out = {"n_letters": len(a)}
    for n in (1, 2, 3, 4):
        code = np.zeros(len(a) - n + 1, dtype=np.int64)
        for k in range(n):
            code = code * 26 + a[k: len(a) - n + 1 + k]
        cnt = np.bincount(code, minlength=26 ** n).astype(np.float64)
        out[f"p{n}"] = np.log10((cnt + 0.01) / (cnt.sum() + 0.01 * 26 ** n)).astype(np.float32)
    return out


# ------------------------------------------------------------------------------------- models
class Lang:
    def __init__(self, code):
        self.code = code
        if code == "en":
            ng = NGram.load()
            self.p4 = ng.p4.astype(np.float64)
            p1 = ng.p1.astype(np.float64)
            self.n_train = int(np.load(ROOT / "data/derived/ngrams.npz")["n_letters"])
        else:
            d = np.load(OUT / f"{code}.npz")
            self.p4 = d["p4"].astype(np.float64)
            p1 = d["p1"].astype(np.float64)
            self.n_train = int(d["n_letters"])
        f = np.exp(p1 * np.log(10))
        self.freq = f / f.sum()
        self.test = np.load(OUT / f"{code}.npz")["test"].astype(np.int64)

    def score(self, a):
        """mean quadgram log10-prob over quads with all four letters defined (>= 0)."""
        a = np.asarray(a, np.int64)
        if len(a) < 4:
            return -9.0
        q = np.stack([a[:-3], a[1:-2], a[2:-1], a[3:]])
        ok = (q >= 0).all(0)
        if not ok.any():
            return -9.0
        code = ((q[0] * 26 + q[1]) * 26 + q[2]) * 26 + q[3]
        return float(self.p4[code[ok]].mean())

    def score_rows(self, A):
        """mean quadgram score of each row of a 2-D array (letters < 0 = undefined)."""
        A = np.asarray(A, np.int64)
        q0, q1, q2, q3 = A[:, :-3], A[:, 1:-2], A[:, 2:-1], A[:, 3:]
        ok = (q0 >= 0) & (q1 >= 0) & (q2 >= 0) & (q3 >= 0)
        code = ((np.maximum(q0, 0) * 26 + np.maximum(q1, 0)) * 26 + np.maximum(q2, 0)) * 26 + np.maximum(q3, 0)
        v = np.where(ok, self.p4[code], 0.0)
        return v.sum(1) / np.maximum(ok.sum(1), 1)


_LANG_CACHE = {}


def lang(code):
    if code not in _LANG_CACHE:
        _LANG_CACHE[code] = Lang(code)
    return _LANG_CACHE[code]


def models(n_win=300, lengths=(100, 300, 600)):
    """Test 1: held-out windows of each language scored under every model."""
    rng = np.random.default_rng(1)
    M = {c: lang(c) for c in ALL}
    out = {"corpus": json.loads((OUT / "corpus_summary.json").read_text()), "lengths": {}}
    for L in lengths:
        mat, acc, shuf = {}, {}, {}
        for src in ALL:
            t = M[src].test
            st = rng.integers(0, len(t) - L, n_win)
            W = np.stack([t[s:s + L] for s in st])
            sc = np.stack([M[m].score_rows(W) for m in ALL])  # (models, windows)
            mat[src] = {m: [round(float(sc[i].mean()), 4), round(float(sc[i].std()), 4)] for i, m in enumerate(ALL)}
            acc[src] = round(float((sc.argmax(0) == ALL.index(src)).mean()), 3)
            Ws = np.stack([rng.permutation(w) for w in W])
            shuf[src] = round(float(M[src].score_rows(Ws).mean()), 4)
        out["lengths"][L] = {"mean_sd_by_text_then_model": mat, "language_id_accuracy": acc,
                             "own_model_shuffled_letters": shuf}
        print(L, "accuracy", acc, flush=True)
    out["letter_freq"] = {c: {chr(97 + i): round(float(M[c].freq[i]), 4) for i in range(26)} for c in ALL}
    out["n_train_letters"] = {c: M[c].n_train for c in ALL}
    return out


# ------------------------------------------------------------------------------- test 2: DoI
def _doi_tables():
    from beale.doi import first_letter, numbering
    beale_ = S.load_doi()[0]
    pc = {n: first_letter(w) for n, w in numbering("sequential").items()}
    ph = {n: first_letter(w) for n, w in numbering("sequential_hyph2").items()}

    def arr(d):
        m = max(d)
        a = np.full(m + 1 + 3000, -1, np.int64)  # index n -> letter (-1 undefined / beyond the key)
        for n, ch in d.items():
            if "a" <= ch <= "z":
                a[n] = ord(ch) - 97
        return a
    return {"beale": arr(beale_), "plain_count": arr(pc), "plain_count_hyph_split": arr(ph)}


DOI = None


def doi_variants():
    """-> list of (name, table, offset): decode letter = table[n + offset]."""
    global DOI
    if DOI is None:
        DOI = _doi_tables()
    v = [("beale", DOI["beale"], 0), ("plain_count", DOI["plain_count"], 0),
         ("plain_count_hyph_split", DOI["plain_count_hyph_split"], 0)]
    v += [(f"beale_offset{k:+d}", DOI["beale"], k) for k in range(-30, 31) if k]
    return v


def doi_decode(c, table, off):
    c = np.asarray(c, np.int64) + off
    ok = (c >= 1) & (c < len(table))
    out = np.full(len(c), -1, np.int64)
    out[ok] = table[c[ok]]
    return out


def shuffle_null(dec, models_, n_null, rng):
    P = np.stack([rng.permutation(dec) for _ in range(n_null)])
    return {m: models_[m].score_rows(P) for m in models_}


def targets():
    C = S.load_ciphers()
    return {"B1": C["B1"], "B1_part2": C["B1"][206:], "B3": C["B3"]}


def _ref_level(M, code, n, rng, k=200):
    """mean score of held-out text of length n under its own model (what a genuine decode would reach)."""
    t = M[code].test
    st = rng.integers(0, len(t) - n, k)
    return float(M[code].score_rows(np.stack([t[s:s + n] for s in st])).mean())


SUBST = {"z": "sc", "q": "ck", "x": "sc", "k": "c", "w": "vu", "j": "ig", "y": "i", "v": "ub", "g": "c",
         "h": "a", "b": "pv", "f": "p", "n": "m", "u": "o"}


def doi_encode(plain, rng, table):
    """B2-style encoder: each letter -> a random DoI word number with that initial (Beale numbering);
    letters the DoI never starts a word with are first replaced by SUBST (z->s, q->c, ...)."""
    pos = [np.nonzero(table[:1313] == L)[0] for L in range(26)]
    out = []
    for ch in plain:
        P = pos[ch]
        if len(P) == 0:
            for alt in SUBST.get(chr(97 + ch), ""):
                if len(pos[ord(alt) - 97]):
                    P = pos[ord(alt) - 97]
                    break
        if len(P) == 0:
            P = pos[0]
        out.append(int(rng.choice(P)))
    return out


def book_eval(c, M, rng, n_null, variants=None):
    """score of each (variant, language) decode vs order-shuffled copies -> dict."""
    res = {}
    for name, table, off in (variants or doi_variants()):
        dec = doi_decode(c, table, off)
        nul = shuffle_null(dec, M, n_null, rng)
        r = {"defined": int((dec >= 0).sum())}
        for m in M:
            s = M[m].score(dec)
            mu, sd = float(nul[m].mean()), float(nul[m].std())
            r[m] = {"score": round(s, 4), "null_mean": round(mu, 4), "null_sd": round(sd, 4),
                    "z": round((s - mu) / (sd + 1e-12), 3)}
        res[name] = r
    return res


def book(n_null=400, n_ctrl=30):
    rng = np.random.default_rng(2)
    M = {c: lang(c) for c in ALL}
    V = doi_variants()
    n_tests = len(V) * len(ALL)
    z_bonf = float(_N.inv_cdf(1 - 0.05 / n_tests))
    out = {"variants": [v[0] for v in V], "languages": ALL, "n_null_shuffles": n_null,
           "n_tests_per_target": n_tests, "bonferroni_z_5pct": round(z_bonf, 3), "targets": {}}
    for tname, c in targets().items():
        n = len(c)
        res = book_eval(c, M, rng, n_null, V)
        best = max(((v, m, res[v][m]["z"]) for v in res for m in ALL), key=lambda x: x[2])
        refs = {m: round(_ref_level(M, m, n, rng), 4) for m in ALL}
        frac = {m: round((res["beale"][m]["score"] - res["beale"][m]["null_mean"])
                         / (refs[m] - res["beale"][m]["null_mean"]), 4) for m in ALL}
        dec = doi_decode(c, DOI["beale"], 0)
        out["targets"][tname] = {
            "n": n, "results": res, "own_language_reference_score": refs,
            "beale_fraction_of_way_from_shuffled_to_language": frac,
            "max_z": {"variant": best[0], "language": best[1], "z": best[2]},
            "max_z_per_language": {m: max(res[v][m]["z"] for v in res) for m in ALL},
            "beale_decode": "".join(chr(97 + x) if x >= 0 else "?" for x in dec[:200])}
        print(tname, "max z", best, "beale z", {m: res["beale"][m]["z"] for m in ALL}, flush=True)
    # positive controls: held-out text of each language, B3 / B1 part 2 sizes, encoded on the DoI
    ctrl = {}
    table = DOI["beale"]
    for code in LANGS + ["en"]:
        for n in (len(targets()["B3"]), len(targets()["B1_part2"])):
            for noise in (0.0, 0.25):
                zs, own, best_lang, fr = [], [], [], []
                for _ in range(n_ctrl if code in ("es", "fr") else max(10, n_ctrl // 3)):
                    t = M[code].test
                    s = int(rng.integers(0, len(t) - n))
                    cc = np.array(doi_encode(t[s:s + n], rng, table))
                    bad = rng.random(n) < noise
                    cc[bad] = rng.integers(1, 1313, bad.sum())
                    dec = doi_decode(cc, table, 0)
                    nul = shuffle_null(dec, M, 200, rng)
                    z = {m: (M[m].score(dec) - nul[m].mean()) / (nul[m].std() + 1e-12) for m in ALL}
                    zs.append(z[code])
                    own.append(M[code].score(dec))
                    best_lang.append(max(z, key=z.get) == code)
                    # off-by-k decode (wrong variant) as a check that only the true numbering lights up
                    dec2 = doi_decode(cc, table, 7)
                    nul2 = shuffle_null(dec2, {code: M[code]}, 200, rng)[code]
                    fr.append((M[code].score(dec2) - nul2.mean()) / (nul2.std() + 1e-12))
                key = f"{code}_n{n}_noise{noise}"
                ctrl[key] = {"z_own_language_mean": round(float(np.mean(zs)), 2),
                             "z_own_language_min": round(float(np.min(zs)), 2),
                             "detected_at_bonferroni": round(float(np.mean(np.array(zs) > z_bonf)), 3),
                             "own_score_mean": round(float(np.mean(own)), 4),
                             "own_language_has_top_z": round(float(np.mean(best_lang)), 3),
                             "offset7_decode_z_mean": round(float(np.mean(fr)), 2), "n_ctrl": len(zs)}
                print("control", key, ctrl[key], flush=True)
    out["positive_controls"] = ctrl
    return out


# ------------------------------------------------------------------------ test 3: homophonic
SOLVE = dict(restarts=6, iters=3_000_000, lam=1.0, beta=0.15, t0=0.03)  # M4's settings


def solve(cipher, L, seed=0, restarts=6, iters=3_000_000, lam=1.0, beta=0.15, t0=0.03):
    """M4's key-free solver with language L's quadgrams and letter frequencies; the book-cipher prior
    (beta) stays English word initials (H.LOG_PINIT): the key text is assumed English."""
    from beale import homophonic as H
    vals, sym, k, occ_ptr, occ = H.prepare(cipher)
    n = len(sym)
    rng = np.random.default_rng(seed)
    best = (-1e9, None)
    for _ in range(restarts):
        init = rng.choice(26, size=k, p=H.PINIT).astype(np.int64)
        sc, mp = H._anneal(sym, n, k, occ_ptr, occ, L.p4, L.freq, H.LOG_PINIT, lam, beta, iters, t0,
                           int(rng.integers(1 << 30)), init)
        if sc > best[0]:
            best = (sc, mp)
    sc, mp = best
    dec = mp[sym]
    return {"score": float(sc), "quadgram": L.score(dec), "dec": dec}


def _key_init():
    from beale.m3_models import INIT
    return INIT


def genuine(rng, n, keylen, plain_stream, INIT):
    """held-out plaintext in the language, English key text (period-prose word initials), random
    homophone; a letter absent from the key is replaced by SUBST, else by the key's commonest letter."""
    s = int(rng.integers(0, len(plain_stream) - n))
    plain = plain_stream[s:s + n]
    s = int(rng.integers(0, len(INIT) - keylen))
    key = INIT[s:s + keylen]
    pos = [np.nonzero(key == c)[0] + 1 for c in range(26)]
    big = int(np.argmax([len(p) for p in pos]))
    c = []
    for ch in plain:
        P = pos[ch]
        if len(P) == 0:
            for alt in SUBST.get(chr(97 + int(ch)), ""):
                if len(pos[ord(alt) - 97]):
                    P = pos[ord(alt) - 97]
                    break
        if len(P) == 0:
            P = pos[big]
        c.append(int(rng.choice(P)))
    return c, np.asarray(plain, np.int64)


def tune_keylen(rng, n, k_target, plain_stream, INIT):
    lo, hi = 50, 20000
    for _ in range(18):
        mid = (lo + hi) // 2
        ks = [len(set(genuine(rng, n, mid, plain_stream, INIT)[0])) for _ in range(6)]
        if np.mean(ks) < k_target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) // 2


def homophonic(code, tnames=("B3", "B1_part2", "B1p2_B3"), n_sim=20, n_shuf=20):
    """Test 3 for one language -> OUT/homophonic_<code>.json (merged with earlier targets)."""
    L = lang(code)
    INIT = _key_init()
    T = targets()
    T["B1p2_B3"] = list(T["B1_part2"]) + list(T["B3"])
    path = OUT / f"homophonic_{code}.json"
    out = json.loads(path.read_text()) if path.exists() else {}
    for tn in tnames:
        t0 = time.time()
        real = T[tn]
        rng = np.random.default_rng([ord(ch) for ch in code + tn])
        n, k = len(real), len(set(real))
        keylen = tune_keylen(rng, n, k, L.test, INIT)
        r = {"n": n, "k": k, "key_length_for_matching_k": keylen, "solver": SOLVE, "sims": []}
        for i in range(n_sim):
            c, pt = genuine(rng, n, keylen, L.test, INIT)
            g = solve(c, L, seed=1000 + i, **SOLVE)
            sh = solve(list(rng.permutation(c)), L, seed=2000 + i, **SOLVE)
            r["sims"].append({"k": len(set(c)), "acc": float((g["dec"] == pt).mean()), "score": g["score"],
                              "shuffled_score": sh["score"],
                              "text": "".join(chr(97 + x) for x in g["dec"][:70])})
        g = solve(real, L, seed=7, **SOLVE)
        r["real"] = {"score": g["score"], "quadgram": g["quadgram"],
                     "text": "".join(chr(97 + x) for x in g["dec"])}
        r["real_shuffled_scores"] = [solve(list(rng.permutation(real)), L, seed=3000 + i, **SOLVE)["score"]
                                     for i in range(n_shuf)]
        r["summary"] = summarize(r)
        r["seconds"] = round(time.time() - t0, 1)
        out[tn] = r
        path.write_text(json.dumps(out, indent=1))
        print(code, tn, r["summary"], f"{r['seconds']}s", flush=True)
    return out


def summarize(r):
    lift = np.array([s["score"] - s["shuffled_score"] for s in r["sims"]])
    shs = np.array([s["shuffled_score"] for s in r["sims"]])
    rsh = np.array(r["real_shuffled_scores"])
    sd0 = float(np.sqrt((rsh.var(ddof=1) + shs.var(ddof=1)) / 2))  # spread of one shuffled solve
    d = float(r["real"]["score"] - rsh.mean())
    sd_d = sd0 * math.sqrt(1 + 1 / len(rsh))                     # null sd of real - mean(shuffles)
    mu_g, sd_g = float(lift.mean()), float(lift.std(ddof=1))
    # genuine distribution of (genuine - mean of shuffles): lift has paired-shuffle noise sd0*sqrt2;
    # replace it by the null sd of d (sd_d) -> sd_gd
    sd_gd = float(math.sqrt(max(sd_g ** 2 - 2 * sd0 ** 2, 0) + sd_d ** 2))
    thr = 1.645 * sd_d
    return {"genuine_acc_mean": round(float(np.mean([s["acc"] for s in r["sims"]])), 3),
            "genuine_acc_range": [round(float(min(s["acc"] for s in r["sims"])), 3),
                                  round(float(max(s["acc"] for s in r["sims"])), 3)],
            "genuine_lift_mean": round(mu_g, 4), "genuine_lift_sd": round(sd_g, 4),
            "shuffled_solve_sd": round(sd0, 4),
            "separation_sigma": round(mu_g / sd_d, 2),
            "power_at_5pct": round(float(1 - _N.cdf((thr - mu_g) / max(sd_gd, 1e-9))), 3),
            "power_at_5pct_empirical": round(float((lift > thr).mean()), 3),
            "real_minus_shuffled": round(d, 4), "real_z": round(d / sd_d, 2),
            "real_p_one_sided": round(float(1 - _N.cdf(d / sd_d)), 4),
            "LR_null_to_genuine": round(float(_pdf(d, 0, sd_d) / max(_pdf(d, mu_g, sd_gd), 1e-300)), 3),
            # conservative: genuine side heavy-tailed (Student t, 4 df, same sd)
            "LR_null_to_genuine_t4": round(float(_pdf(d, 0, sd_d) / max(_tpdf(d, mu_g, sd_gd, 4), 1e-300)), 3),
            # assumption-light: P(D <= d | null) / P(D <= d | genuine), the latter from the rank of d
            # among the simulated genuine lifts (+0.5 smoothing); a floor for the evidence
            "tail_ratio_empirical": round(float(_N.cdf(d / sd_d) / (((lift < d).sum() + 0.5) / (len(lift) + 1))), 2),
            "real_rank_among_genuine_lifts": int((lift < d).sum()), "n_sims": int(len(lift)),
            "n_real_shuffles": int(len(rsh))}


def _tpdf(x, mu, sd, nu):
    s = sd * math.sqrt((nu - 2) / nu)
    z = (x - mu) / s
    c = math.exp(math.lgamma((nu + 1) / 2) - math.lgamma(nu / 2)) / math.sqrt(nu * math.pi)
    return c * (1 + z * z / nu) ** (-(nu + 1) / 2) / s


# ------------------------------------------------------------------------------- scan cost
def cost(n_books=6):
    """Time the language-dependent part of a key-text scan (quad statistic for B3, B1, B1_in_key,
    B1_part2, plus the hyphen-split pass for B3 / B1_part2) on a few English books."""
    from beale.gutenberg_scan import TARGETS
    from beale.m6_keysearch import slide_scores, word_initials
    import pyarrow.parquet as pq
    from beale.hf_scan import Source
    src = Source("pgen")
    f = src.files()[3]
    col = pq.ParquetFile(f).read_row_group(0, columns=["text"]).column(0)
    P4 = lang("es").p4
    rows = []
    for i in range(n_books):
        t = col[i].as_py() or ""
        t0 = time.time()
        W = word_initials(t)
        t1 = time.time()
        if len(W) < 3000:
            continue
        for c in TARGETS["quad"].values():
            slide_scores(W, c, P4)
        for nm in ("B3", "B1_part2"):
            slide_scores(W, TARGETS["quad"][nm], P4)
        t2 = time.time()
        rows.append({"words": int(len(W)), "tokenize_s": round(t1 - t0, 3), "quad_s": round(t2 - t1, 3)})
        print(rows[-1], flush=True)
    return rows


def cost_estimate(rows, words=(3.0e9, 4.0e9)):
    """Extrapolate the timing rows (first row = JIT warm-up, dropped) to the scan corpus."""
    rows = rows[1:]
    w = sum(r["words"] for r in rows)
    us = sum(r["quad_s"] for r in rows) / w * 1e6
    h = [x * us / 1e6 / 3600 for x in words]  # hours on 2 threads, one language
    return {"measured_us_per_word_6_passes_2_threads_loaded_machine": round(us, 2),
            "tokenize_us_per_word": round(sum(r["tokenize_s"] for r in rows) / w * 1e6, 2),
            "passes": "quad statistic for B3, B1, B1_in_key (509 numbers), B1_part2, plus hyphen-split B3 and B1_part2",
            "corpus_words_assumed": "3.0e9-4.0e9 (pgen English alone: 37,534 books, 14.2e9 characters ~ 2.4e9 words; "
                                    "the scan covers ~63,500 English ids)",
            "per_language_hours_2_threads": [round(x, 1) for x in h],
            "six_languages_thread_hours": [round(6 * 2 * x) for x in h],
            "six_languages_wall_hours_on_10_cores": [round(6 * 2 * x / 10, 1) for x in h],
            "restricted_to_B3_and_B1_part2_factor": round((618 + 314) * 2 / (618 + 520 + 509 + 314 + 618 + 314), 2)}


# ------------------------------------------------------------------------------------- report
def report():
    out = json.loads(RESULT.read_text()) if RESULT.exists() else {}
    out["homophonic"] = {}
    for code in ALL:
        p = OUT / f"homophonic_{code}.json"
        if p.exists():
            d = json.loads(p.read_text())
            for tn, r in d.items():
                r["summary"] = summarize(r)  # recomputed from the raw scores (current summarize)
                r["real"]["text"] = r["real"]["text"][:200]
            out["homophonic"][code] = d
    # multiple-language correction per target (non-English languages only)
    comb = {}
    tn_all = sorted({tn for d in out["homophonic"].values() for tn in d})
    for tn in tn_all:
        S_ = {c: out["homophonic"][c][tn]["summary"] for c in LANGS
              if c in out["homophonic"] and tn in out["homophonic"][c]}
        if not S_:
            continue
        ps = {c: s["real_p_one_sided"] for c, s in S_.items()}
        lrs = {c: min(s["LR_null_to_genuine"], s["LR_null_to_genuine_t4"], s["tail_ratio_empirical"])
               for c, s in S_.items()}
        m = min(ps, key=ps.get)
        comb[tn] = {"languages": list(ps), "min_p": ps[m], "min_p_language": m,
                    "bonferroni_p": round(min(1.0, ps[m] * len(ps)), 4),
                    "LR_null_to_genuine_conservative": lrs,
                    "bayes_factor_null_to_some_listed_language_equal_prior":
                        round(1 / float(np.mean([1 / v for v in lrs.values()])), 3),
                    "languages_with_power_ge_0.5": [c for c, s in S_.items() if s["power_at_5pct"] >= 0.5]}
    out["homophonic_combined"] = comb
    RESULT.write_text(json.dumps(out, indent=1))
    print(json.dumps(comb, indent=1))


def _save(key, val):
    out = json.loads(RESULT.read_text()) if RESULT.exists() else {}
    out[key] = val
    RESULT.write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "corpus":
        build_corpus()
    elif cmd == "models":
        _save("models", models())
    elif cmd == "book":
        _save("book_cipher_doi", book())
    elif cmd == "homophonic":
        homophonic(sys.argv[2], tuple(sys.argv[3:]) or ("B3", "B1_part2", "B1p2_B3"))
    elif cmd == "cost":
        rows = cost()
        _save("scan_cost_timing", rows)
        _save("scan_cost_estimate", cost_estimate(rows))
    elif cmd == "report":
        report()
    else:
        raise SystemExit(__doc__)
