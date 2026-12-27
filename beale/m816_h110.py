"""M8.16 / H110: B1's 11 numbers above 1312 continue into a document printed after the DoI in the same volume.

Keys: the DoI (Beale's numbering, 1312 words; or the plain count, 1321) followed by one of four documents,
from local texts: the Articles of Confederation, the Constitution and Washington's Farewell Address
(Richardson, Messages and Papers of the Presidents vol. 1, PG 11314, local Hugging Face copy; that volume
prints the DoI, its signers, the Articles and the Constitution in that order) and the Bill of Rights (PG 2,
data/corpus/keys). Between the DoI and the document: nothing, the document's title, or the DoI's signers and
the title. 4 documents x 3 gaps x 2 numberings = 24 keys. Words are counted with the v3 tokenizer of
beale/m6_keysearch.py.

What can be scored. B1's above-range numbers sit at positions 3, 8, 33, 153, 170, 171 (part 1) and 390, 391,
442, 454, 495 (part 2). Part 2 carries no letter structure on any key (M5, M7), so its five letters cannot be
scored at all (zero power by construction; their letters are reported). Part 1 is alphabet-walk table work,
so the part-1 fabrication model (a = 0.15 next letter, s = 0.12 same letter) predicts each letter from its
neighbors: T(key) = sum over the six part-1 positions of log P_walk(letter | previous) + log P_walk(next |
letter) (170-171 jointly).
Null: the document slid against the cipher (word index + d, cyclic within the document, d = 1..D):
p = rank of the true alignment. Family: max over the 24 keys of the per-key z (z from the slide
distribution); threshold = 99th percentile of that maximum over slides.
Control: part 1 simulated by the fabrication model with its above-range numbers (rate 6/206) chosen as
document words carrying the walk's current letter; scored the same way against its own slide null.
"All of B1": each key's full decode of B1 (longest alphabetical run, letters in runs >= 6) is reported.
"""
import json
import re

import numpy as np

from beale import m816_common as K
from beale import b1_fabrication_model as F
from beale.b1_structure import runs
from beale.m6_keysearch import tokenize

A_WALK, S_WALK = 0.15, 0.12
D_SLIDE = 600
P1_POS = [3, 8, 33, 153, 170, 171]
P2_POS = [390, 391, 442, 454, 495]


def doc_texts():
    raw = json.loads((K.ROOT / "data/derived/closures_m816/h110_raw_docs.json").read_text())
    t = raw["11314"]
    i0 = t.find("sacred Honor.") + len("sacred Honor.")
    i1 = t.find("Articles of Confederation", i0)
    signers = t[i0:i1].replace("*", " ")
    a0 = t.find("To all to whom these Presents")
    a1 = t.find("The Constitution", a0)
    articles = t[a0:a1]
    c0 = t.find("We the People")
    constitution = t[c0:c0 + 40000]
    f0 = t.find("_Friends and Fellow-Citizens:_")
    farewell = t[f0:f0 + 60000]
    b = (K.ROOT / "data/corpus/keys/pg2.txt").read_text(errors="ignore")
    bill = b[b.find("Congress shall make no law"):b.find("*** END")]
    return signers, {
        "articles": ("Articles of Confederation", articles),
        "constitution": ("The Constitution of the United States", constitution),
        "bill_of_rights": ("Amendments to the Constitution", bill),
        "farewell": ("Washington's Farewell Address", farewell),
    }


def initials(text):
    w = tokenize(text)
    return np.array([ord(x[0].lower()) - 97 if "a" <= x[0].lower() <= "z" else -1 for x in w], np.int64)


def build_keys():
    signers, docs = doc_texts()
    sig = initials(signers)
    keys = {}
    for dname, (title, text) in docs.items():
        body = initials(text)
        ti = initials(title)
        for gname, gap in (("none", np.zeros(0, np.int64)), ("title", ti), ("signers+title", np.concatenate([sig, ti]))):
            keys[(dname, gname)] = (gap, body)
    return keys, {d: len(initials(t[1])) for d, t in docs.items()}, len(sig)


INIT_P = np.array([F.INIT.get(chr(97 + i), 0) for i in range(26)], float) + 0.5
INIT_P /= INIT_P.sum()


def p_walk(x, prev):
    if prev < 0 or x < 0:
        return INIT_P[x] if x >= 0 else 1.0 / 26
    return A_WALK * (x == prev + 1) + S_WALK * (x == prev) + (1 - A_WALK - S_WALK) * INIT_P[x]


def walk_ll(letters, positions):
    """sum over positions (and the transition into the next letter) of log P_walk; letters is the full
    part-1 decode (int, -1 unknown)."""
    s = 0.0
    done = set()
    for i in sorted(positions):
        for j in (i, i + 1):
            if j in done or j >= len(letters) or j == 0:
                continue
            done.add(j)
            s += np.log(p_walk(letters[j], letters[j - 1]))
    return s


def key_letter(n, nb, gap, body, shift=0):
    N = K.NKEY[nb]
    if n <= N:
        return int(K.LET[nb][n])
    k = n - N - 1
    if k < len(gap):
        return int(gap[k])
    k -= len(gap)
    if shift == 0 and k >= len(body):
        return -1
    return int(body[(k + shift) % len(body)])


def family(c, pos, keys, shifts):
    """-> (T_true, T_null array over shifts, per-key z at truth, key names). Only the letters of numbers
    above the key length change between keys and slides; `pos` is unused except to require that some exist."""
    c = np.asarray(c, np.int64)
    names = [(d, g, nb) for (d, g) in keys for nb in K.NUMBERINGS]
    S = np.empty((len(shifts) + 1, len(names)))
    base = {nb: np.where(c <= K.NKEY[nb], K.LET[nb][np.minimum(c, K.MAXV)], -1) for nb in K.NUMBERINGS}
    above = {nb: np.nonzero(c > K.NKEY[nb])[0] for nb in K.NUMBERINGS}
    for j, (d, g, nb) in enumerate(names):
        gap, body = keys[(d, g)]
        lets = base[nb].copy()
        ab = above[nb]
        k = c[ab] - K.NKEY[nb] - 1
        for r, sh in enumerate([0] + list(shifts)):
            for i, kk in zip(ab, k):
                if kk < len(gap):
                    lets[i] = gap[kk]
                elif sh == 0 and kk - len(gap) >= len(body):
                    lets[i] = -1          # beyond the document's end: no word
                else:
                    lets[i] = body[(kk - len(gap) + sh) % len(body)]
            S[r, j] = walk_ll(lets, ab)
    mu, sd = S[1:].mean(0), S[1:].std(0) + 1e-9
    Z = (S - mu) / sd
    return float(Z[0].max()), Z[1:].max(1), Z[0], names


def control(rng, keys, dname, gname):
    gap, body = keys[(dname, gname)]
    n = 206
    r = 6 / 206
    out, cur, pos = [], rng.choice(F.LET, p=F.PINIT), []
    big = {ch: [] for ch in F.LET}
    for k, x in enumerate(body):
        if x >= 0 and chr(97 + x) in big:
            big[chr(97 + x)].append(1312 + len(gap) + 1 + k)
    for i in range(n):
        u = rng.random()
        if u < A_WALK:
            nxt = chr(ord(cur) + 1)
            cur = nxt if nxt in F.POS else rng.choice(F.LET, p=F.PINIT)
        elif u < A_WALK + S_WALK:
            pass
        else:
            cur = rng.choice(F.LET, p=F.PINIT)
        if rng.random() < r and big[cur]:
            out.append(int(rng.choice(big[cur])))
            pos.append(i)
            continue
        if cur in F.B2H and rng.random() < 0.6:
            out.append(int(rng.choice(F.B2H[cur])))
        else:
            out.append(int(rng.choice(F.POS[cur])))
    return np.array(out, np.int64), pos


def run(n_ctrl=200):
    keys, doclens, nsig = build_keys()
    B1 = K.TARGETS["B1"]
    rng = np.random.default_rng(K.seed_of("h110"))
    shifts = np.arange(1, D_SLIDE + 1) * 1   # slide by 1..600 words (cyclic in short documents)
    # ---- controls first (threshold per control from its own slide null)
    found = []
    for i in range(n_ctrl):
        d = list(keys)[i % len(keys)]
        c, pos = control(rng, keys, *d)
        if not pos:
            found.append(False)
            continue
        T, Tn, _, _ = family(c, pos, keys, shifts)
        found.append(T >= np.quantile(Tn, 1 - K.ALPHA))
    power = float(np.mean(found))
    res = {"row": "H110", "prereg_written": K.now(), "doc_words": doclens, "signer_words": nsig,
           "n_keys": 2 * len(keys), "slides": int(D_SLIDE), "control_n": n_ctrl, "power": power,
           "band": K.band(power), "part2_power": 0.0}
    K.save("h110", res)
    print("control power", power, flush=True)
    # ---- real B1 part 1
    T, Tn, z0, names = family(B1[:206], P1_POS, keys, shifts)
    thr = float(np.quantile(Tn, 1 - K.ALPHA))
    j = int(np.argmax(z0))
    res.update({"scored": K.now(), "T": T, "T99_slide": thr, "pass": bool(T >= thr), "p_familywise": K.emp_p(Tn, T),
                "best_key": "/".join(names[j]), "z_by_key": {"/".join(nm): float(z) for nm, z in zip(names, z0)}})
    # letters given to the 11 numbers, and the full-B1 run structure, per key
    per = {}
    for (d, g) in keys:
        for nb in K.NUMBERINGS:
            gap, body = keys[(d, g)]
            lets = [key_letter(int(x), nb, gap, body) if x > K.NKEY[nb] else int(K.LET[nb][x]) for x in B1]
            s = "".join(chr(97 + x) if x >= 0 else "?" for x in lets)
            rr = runs(s[:206])
            per[f"{d}/{g}/{nb}"] = {"p1_letters": "".join(s[i] for i in P1_POS),
                                    "p2_letters": "".join(s[i] for i in P2_POS),
                                    "p1_context": [s[max(0, i - 3):i + 4] for i in P1_POS],
                                    "runs_ge6_part1": len(rr), "letters_in_runs_part1": sum(len(x) for _, x in rr),
                                    "longest_run_part1": max([len(x) for _, x in rr], default=0)}
    base = "".join(K.to_str([K.LET["beale"][x] if x <= 1312 else -1 for x in B1]))
    rr0 = runs(base[:206])
    res["doi_only_part1_runs"] = {"runs_ge6": len(rr0), "letters_in_runs": sum(len(x) for _, x in rr0)}
    res["per_key"] = per
    K.save("h110", res)
    print("B1 part 1: T", round(T, 2), "thr", round(thr, 2), "best", res["best_key"], flush=True)


if __name__ == "__main__":
    run(5) if K.SMOKE else run()
