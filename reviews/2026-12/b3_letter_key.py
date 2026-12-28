"""Post hoc: is Cipher 3 better explained as invented numbers once a LETTER-numbered key is allowed?

beale/m816_h064.py tested pair-avoiding genuine encoders only on word-initial keys. Counting letters (n = the
n-th letter of a text) was never put into that comparison, though letter_scan searched for such keys.
This reruns the project's own simulators with the key swapped, and calibrates the comparison on pseudo-ciphers.

Models: F, Fx = the invented-numbers model, plain and with novelty and hundred-mark habits (13, 14 parameters);
WT = pair-avoiding table encoder, word-initial key; LT, LS = the same with a letter-numbered key, table and scanner;
LT0 = LT without pair avoidance. Evidence: importance-sampling ABC on 12 statistics (the project's 10 FIT statistics,
repeated pairs, coverage of 1-99). The last two were chosen after seeing B3.

The project's 31-book corpus is not in the repository, so keys and plaintexts come from five novels in NLTK's
Gutenberg sample (Austen x3, Edgeworth, Moby-Dick). F and WT are the control for that swap.
Everything runs in a scratch copy; nothing in the repository is written.

    python3 reviews/2026-12/b3_letter_key.py SCRATCH setup       # needs numpy, numba, network for NLTK's zip
    python3 reviews/2026-12/b3_letter_key.py SCRATCH F           # and Fx WT LT LS LT0; about 40 s each on 2 threads
    python3 reviews/2026-12/b3_letter_key.py SCRATCH summary
"""
import io
import json
import re
import shutil
import sys
import types
import urllib.request
import zipfile
import zlib
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
W = Path(sys.argv[1]).resolve()
CMD = sys.argv[2]
URL = "https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/gutenberg.zip"
BOOKS = ["austen-emma", "austen-persuasion", "austen-sense", "edgeworth-parents", "melville-moby_dick"]
MODELS = ["F", "Fx", "WT", "LT", "LS", "LT0"]


def setup():
    (W / "data/derived").mkdir(parents=True)
    shutil.copytree(REPO / "beale", W / "beale", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(REPO / "data/sources", W / "data/sources")
    shutil.copy(REPO / "data/ciphers.json", W / "data")
    shutil.copy(REPO / "data/derived/doi_beale.json", W / "data/derived")
    (W / "results").mkdir()
    shutil.copy(REPO / "results/B3_fabrication_model.json", W / "results")
    z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(URL, timeout=120).read()))
    init, lett = [], []
    for b in BOOKS:
        t = z.read(f"gutenberg/{b}.txt").decode("utf-8", "ignore").lower()
        words = re.findall(r"[a-z]+(?:['\-][a-z]+)*", t)
        init.append(np.frombuffer("".join(w[0] for w in words).encode(), np.uint8) - 97)
        lett.append(np.frombuffer(re.sub(r"[^a-z]", "", t).encode(), np.uint8) - 97)
    np.savez_compressed(W / "data/derived/corpus_streams.npz", init=np.concatenate(init).astype(np.int8),
                        letters=np.concatenate(lett).astype(np.int8))


if CMD == "setup":
    setup()
    sys.exit()

sys.path.insert(0, str(W))
import beale  # noqa: E402
from beale import stats as S  # noqa: E402

# m816_common loads the n-gram model, which is not in the repository; m816_h064 needs only these names at import.
K = types.ModuleType("beale.m816_common")
K.ROOT, K.OUT, K.SMOKE, K.ALPHA, K._L = W, W / "data/derived", False, 0.01, S.load_doi()[0]
sys.modules["beale.m816_common"] = beale.m816_common = K
from beale import b3_fabrication_model as B  # noqa: E402
from beale import m816_h064 as H  # noqa: E402

N, DRAWS = 618, 100_000
OBS = B.stat_vec(B.B3)
R1, COV = B.SI["repeated_pairs_R1"], B.SI["coverage_1_99"]
IDX = np.concatenate([B.FIT_IDX, [R1, COV]])
SCALE = np.concatenate([H.SCALE_B3, [4.4, 0.05]])


def dist(X, o):
    return np.sqrt((((X - o) / SCALE) ** 2).sum(1))


def simulate(m):
    rng = np.random.default_rng(zlib.crc32(f"calib:{m}".encode()))
    if m in ("F", "Fx"):
        kind = "fab" if m == "F" else "fab_x"
        P = len(B.PARAMS[kind])

        def sim(U):
            z = np.zeros(len(U), np.int64)
            TH = np.ascontiguousarray(B.from_unit(kind, U, 2000))
            return np.nan_to_num(B.run_stats(0, N, TH, rng.integers(1, 2**31 - 1, len(U)), B.KEY, z, B.ENG, z))
    else:
        kind = 1 if m[1] == "S" else 2
        P = len(H.PNAMES[kind])
        H.MODELS[m] = (kind, "gen")
        H.GEN_KEY = B.ENG if m[0] == "L" else B.KEY

        def sim(U):
            TH = H.from_unit(kind, U, 2000)
            if m.endswith("0"):
                TH[:, -1] = 0
            return H.simulate(m, TH, rng, N)
    U1 = rng.random((DRAWS, P))
    mu, cov = B._fit_prop(U1[np.argsort(dist(sim(U1)[:, IDX], OBS[IDX]))[:2000]])
    U2 = B._prop_sample(rng, 3 * DRAWS, P, mu, cov, 0.2, 5.0)
    X = np.concatenate([sim(U2[i:i + 50_000]) for i in range(0, len(U2), 50_000)])
    np.savez(W / f"cal_{m}.npz", X=X.astype(np.float32), w=1 / B._prop_density(U2, mu, cov, 0.2, 5.0))


def summary():
    T = {}
    for m in MODELS:
        t = np.load(W / f"cal_{m}.npz")
        T[m] = (t["X"].astype(float), t["w"])

    def evidence(m, o, e):
        X, w = T[m]
        a = w * (dist(X[:, IDX], o) < e)
        return a.sum() / len(w), a.sum() ** 2 / max((a * a).sum(), 1e-300)

    def ratio(o, e=3.5):
        E = {m: evidence(m, o, e)[0] for m in MODELS}
        return np.log10(max(E[m] for m in MODELS if m[0] != "F") / max(E["F"], E["Fx"], 1e-12))

    out = {"evidence": {}, "held_out": {}, "calibration": {}}
    for e in (2.75, 3.0, 3.5):
        out["evidence"][str(e)] = {m: [float(f"{x:.3g}") for x in evidence(m, OBS[IDX], e)] for m in MODELS}
    for m in MODELS:
        X, w = T[m]
        a = w * (H.dist(X, OBS) < 3.0)
        p = {s: 2 * min((a * (X[:, B.SI[s]] <= OBS[B.SI[s]] + 1e-6)).sum(),
                        (a * (X[:, B.SI[s]] >= OBS[B.SI[s]] - 1e-6)).sum()) / a.sum() for s in B.HELD_STATS}
        out["held_out"][m] = {"P_pairs_le_2": round((a * (X[:, R1] <= 2)).sum() / a.sum(), 3),
                              "P_coverage_ge_B3": round((a * (X[:, COV] >= OBS[COV] - 1e-6)).sum() / a.sum(), 3),
                              "failed_of_23": {s: round(v, 3) for s, v in p.items() if v < 0.05}}
    real = ratio(OBS[IDX])
    out["log10_best_genuine_over_best_invented_B3"] = round(real, 2)
    rng = np.random.default_rng(5)
    for m in MODELS:
        X, w = T[m]
        a = np.where(dist(X[:, IDX], OBS[IDX]) < 3.5)[0]
        r = np.array([ratio(X[i, IDX]) for i in rng.choice(a, 60, p=w[a] / w[a].sum())])
        out["calibration"][m] = {"q05_q50_q95": np.round(np.quantile(r, [.05, .5, .95]), 2).tolist(),
                                 "share_at_or_above_B3": round(float((r >= real).mean()), 2)}
    print(json.dumps(out, indent=1))


summary() if CMD == "summary" else simulate(CMD)
