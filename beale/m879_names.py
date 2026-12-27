"""M8.79 (H297): name-list plaintexts built from real period names.

The name-list tests (H133, H150, H153, H168 and the name families of H177/H178) draw their
plaintexts from two generators:

* ``beale.b3_fabrication_model.names_list``  (H177/H178, the key-free solver M8.9, and most later
  power studies), vocabulary GIVEN_M, GIVEN_F, SURNAMES, COUNTIES, TOWNS, STATES, RELS;
* ``beale.cycles_isomorphs.b3_like_plaintext`` (H133, and the name stream of ``gap_decode``, H168),
  vocabulary FIRST, LAST, COUNTY, TOWN, STATE, REL.

Both use common modern US surnames with uniform weights. This module gives

1. ``names_list(rng, nmin, vocab)`` and ``b3_like_plaintext(rng, n, style, vocab)``: the same two
   generators, draw for draw, with the vocabulary swapped. With the placeholder vocabulary they
   reproduce the originals exactly (checked by the self-test), so a phase 2 rerun changes the names
   and nothing else.
2. ``party_list(rng, nmin, vocab, params)``: the pamphlet's description taken as the template:
   a party of about 30 members, each entry 'given surname', the nearest relative(s) by relation and
   given name (with the relative's surname only where it differs: married sister or daughter,
   mother), and a residence by county, town or local place (a creek, mill or church neighborhood),
   Bedford-weighted. Brothers and cousins in the party share surnames (kin clustering).

Real lists are read at run time from a directory (``--lists PATH``), one TSV per field:

    given_m.tsv  given_f.tsv  surnames.tsv  counties.tsv  towns.tsv   (required)
    places.tsv   states.tsv   rels.tsv                                 (optional)

Each line is ``name<TAB>weight`` (weight optional, default 1; '#' starts a comment). Names are
normalized to the letters a-z (case, spaces, apostrophes, periods and Jr./Sr. dropped). Weights are
frequencies in the source (heads of household, grooms, brides, militia men, ...). Phase 2 builds
these files under data/derived/real_names/ from the approved raw sources; phase 1 tests against the
placeholder vocabulary only. No cipher is scored here.

    .venv/bin/python -m beale.m879_names --selftest
    .venv/bin/python -m beale.m879_names --sample 3 --structure party [--lists DIR] [--seed 1]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "data/derived/real_names"

REQUIRED = ("given_m", "given_f", "surnames", "counties", "towns")
OPTIONAL = ("places", "states", "rels")
FEMALE_RELS = ("wife", "mother", "sister", "daughter")


# ============================================================================ vocabulary
@dataclass
class Field:
    """One name field: display forms, letter forms (a-z only) and optional cumulative weights."""
    names: list[str]
    weights: np.ndarray | None = None          # None = uniform via rng.integers (as the originals)
    cum: np.ndarray | None = field(default=None, repr=False)

    def __post_init__(self):
        if not self.names:
            raise ValueError("empty name field")
        if self.weights is not None:
            w = np.asarray(self.weights, float)
            if w.shape != (len(self.names),) or (w < 0).any() or w.sum() <= 0:
                raise ValueError("bad weights")
            self.weights = w
            self.cum = np.cumsum(w)

    def pick(self, rng):
        if self.cum is None:
            return self.names[int(rng.integers(len(self.names)))]
        return self.names[int(np.searchsorted(self.cum, rng.random() * self.cum[-1], side="right"))]

    def __len__(self):
        return len(self.names)


@dataclass
class Vocab:
    given_m: Field
    given_f: Field
    surnames: Field
    counties: Field
    towns: Field
    states: Field
    rels: Field
    places: Field | None = None                # local places (creeks, mills, churches); party_list only
    source: str = ""

    def county_set(self):
        return set(self.counties.names)

    def summary(self):
        out = {k: len(getattr(self, k)) for k in REQUIRED + ("states", "rels")}
        out["places"] = len(self.places) if self.places is not None else 0
        out["source"] = self.source
        return out


_SUFFIX = re.compile(r"\b(jr|sr|junr|senr|jun|sen|esq|ii|iii)\b\.?", re.I)


def normalize(name: str) -> str:
    """'O'Neal' -> 'oneal'; 'McDaniel, Jr.' -> 'mcdaniel'; 'Goose Creek' -> 'goose creek' (letters kept).

    Spaces between words are kept for display; letters() drops them."""
    s = _SUFFIX.sub(" ", name.lower())
    s = re.sub(r"[^a-z ]+", "", s)
    return re.sub(r"\s+", " ", s).strip()


def letters(text: str) -> str:
    return re.sub(r"[^a-z]", "", text.lower())


def _read_field(f: Path) -> Field:
    names, w = [], []
    for line in f.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        parts = line.split("\t")
        nm = normalize(parts[0])
        if not nm:
            continue
        names.append(nm)
        w.append(float(parts[1]) if len(parts) > 1 and parts[1].strip() else 1.0)
    if not names:
        raise ValueError(f"{f}: no names")
    return Field(names, np.asarray(w))


def load_vocab(path, source: str | None = None) -> Vocab:
    """Read a vocabulary directory (see module docstring). Missing optional fields fall back to the
    placeholder's states and relations; no local places then."""
    d = Path(path)
    missing = [k for k in REQUIRED if not (d / f"{k}.tsv").exists()]
    if missing:
        raise FileNotFoundError(f"{d}: missing {', '.join(k + '.tsv' for k in missing)}")
    base = placeholder_vocab("fab")
    kw = {k: _read_field(d / f"{k}.tsv") for k in REQUIRED}
    for k in OPTIONAL:
        f = d / f"{k}.tsv"
        kw[k] = _read_field(f) if f.exists() else (None if k == "places" else getattr(base, k))
    return Vocab(**kw, source=source or str(d))


def write_vocab(v: Vocab, path) -> None:
    d = Path(path)
    d.mkdir(parents=True, exist_ok=True)
    for k in REQUIRED + OPTIONAL:
        fld = getattr(v, k)
        if fld is None:
            continue
        w = fld.weights if fld.weights is not None else np.ones(len(fld))
        (d / f"{k}.tsv").write_text("".join(f"{n}\t{x:g}\n" for n, x in zip(fld.names, w)), encoding="utf-8")


def placeholder_vocab(kind: str = "fab") -> Vocab:
    """The vocabulary of the existing generators, uniform weights (duplicates kept, as there).

    kind 'fab': b3_fabrication_model (names_list); kind 'isomorph': cycles_isomorphs (b3_like_plaintext)."""
    if kind == "fab":
        from beale import b3_fabrication_model as F
        return Vocab(Field(list(F.GIVEN_M)), Field(list(F.GIVEN_F)), Field(list(F.SURNAMES)),
                     Field(list(F.COUNTIES)), Field(list(F.TOWNS)), Field(list(F.STATES)),
                     Field(list(F.RELS)), None, "placeholder: b3_fabrication_model vocabulary")
    if kind == "isomorph":
        from beale import cycles_isomorphs as CI
        return Vocab(Field(list(CI.FIRST)), Field(list(CI.FIRST)), Field(list(CI.LAST)),
                     Field(list(CI.COUNTY)), Field(list(CI.TOWN)), Field(list(CI.STATE)),
                     Field(list(CI.REL)), None, "placeholder: cycles_isomorphs vocabulary")
    raise ValueError(kind)


def _to_array(t: str, n: int, dtype) -> np.ndarray:
    return np.frombuffer(t.encode(), np.uint8)[:n].astype(dtype) - 97


# ============================================================================ the two existing structures
def names_list(rng, nmin, vocab: Vocab | None = None):
    """b3_fabrication_model.names_list with the vocabulary swapped (same draws, same styles 0-4).

    Returns int8 letters 0-25 of length nmin, like the original."""
    v = vocab or placeholder_vocab("fab")
    counties = v.county_set()
    style = int(rng.integers(5))
    verbose = rng.random() < 0.5
    words = []
    while sum(len(letters(w)) for w in words) < nmin:   # letters, not characters (multi-word real names)
        s = style if style < 4 else int(rng.integers(4))
        first, last = v.given_m.pick(rng), v.surnames.pick(rng)
        rel = v.rels.pick(rng)
        rfirst = v.given_f.pick(rng) if rel in FEMALE_RELS else v.given_m.pick(rng)
        rlast = last if rng.random() < 0.8 else v.surnames.pick(rng)
        place = v.counties.pick(rng) if rng.random() < 0.7 else v.towns.pick(rng)
        if s == 0:
            words += [first, last] + (["next", "of", "kin"] if verbose else []) + [rel, rfirst, rlast]
            words += (["residence"] if verbose else []) + [place]
            if place in counties:
                words += ["county"] if verbose else []
            words += [v.states.pick(rng)] if rng.random() < 0.5 else []
        elif s == 1:
            words += [first, last, rel, rfirst] + (["of"] if verbose else []) + [place]
        elif s == 2:
            words += [first, last] + (["of"] if verbose else []) + [place]
            if verbose and place in counties:
                words += ["county"]
        else:
            words += [last, place]
    words = [letters(w) for w in words]
    return _to_array("".join(words), nmin, np.int8)


def b3_like_plaintext(rng, n, style="full", vocab: Vocab | None = None):
    """cycles_isomorphs.b3_like_plaintext with the vocabulary swapped. Returns int64 letters, length n."""
    v = vocab or placeholder_vocab("isomorph")
    ch_first, ch_last = v.given_m.pick, v.surnames.pick
    words = []
    while sum(len(letters(w)) for w in words) < n + 40:
        f, s = ch_first(rng), ch_last(rng)
        if style == "terse":
            words += [f, s, v.counties.pick(rng) if rng.random() < 0.7 else v.towns.pick(rng)]
            continue
        t = rng.integers(4)
        if t == 0:
            words += [f, s, "of", v.counties.pick(rng), "county", v.states.pick(rng)]
        elif t == 1:
            words += [f, s, "next", "of", "kin", v.rels.pick(rng), ch_first(rng), s, "of",
                      v.counties.pick(rng), "county"]
        elif t == 2:
            words += [f, s, "residence", v.towns.pick(rng), v.states.pick(rng)]
        else:
            words += [f, s, v.counties.pick(rng), "county"]
    words = [letters(w) for w in words]
    return _to_array("".join(words), n, np.int64)


# ============================================================================ the pamphlet's template
# Frozen defaults for phase 2 (change only with a dated note in results/real_names.md).
PARTY_DEFAULTS = dict(
    # relation of the listed nearest relative; most of the party were men, many unmarried
    rel_weights={"wife": 0.30, "father": 0.15, "mother": 0.12, "brother": 0.15, "sister": 0.08,
                 "son": 0.07, "daughter": 0.03, "uncle": 0.05, "cousin": 0.05},
    p_second_relative=0.15,     # a second relative listed
    p_kin_member=0.20,          # member shares the surname of an earlier member (brother, cousin)
    p_rel_other_surname={"wife": 0.0, "mother": 0.5, "sister": 0.4, "daughter": 0.4, "cousin": 0.5,
                         "uncle": 0.3},   # relative's own surname written (married name etc.)
    p_res_county=0.60, p_res_place=0.20, p_res_town=0.20,     # residence kind
    p_bedford=0.45,             # county residences: Bedford, else drawn from the county list
    p_state=0.25,               # 'virginia' etc. after the residence
    p_abbrev=0.0,               # 'wm', 'jno', 'thos' (variant arm only)
)
ABBREV = {"william": "wm", "john": "jno", "thomas": "thos", "james": "jas", "joseph": "jos",
          "charles": "chas", "benjamin": "benj", "samuel": "saml", "richard": "richd", "robert": "robt",
          "george": "geo", "alexander": "alexr", "elizabeth": "eliza", "margaret": "peggy"}


def _wpick(rng, d):
    keys = list(d)
    w = np.cumsum([d[k] for k in keys])
    return keys[int(np.searchsorted(w, rng.random() * w[-1], side="right"))]


def party_entries(rng, nmin, vocab: Vocab | None = None, params: dict | None = None):
    """Entries of one party list (each a list of words) until at least nmin letters.

    Styles per list (as the pamphlet's description allows several layouts):
      0 full:   'john smith wife mary of goose creek bedford county virginia'
      1 brief:  'john smith brother william bedford'
      2 plain:  'john smith of bedford county'  (relative omitted for this list's terse writer)
    Verbose connecting words ('of', 'county', 'residence', 'next of kin') on or off per list."""
    v = vocab or placeholder_vocab("fab")
    p = dict(PARTY_DEFAULTS, **(params or {}))
    style = int(rng.integers(3))
    verbose = rng.random() < 0.5
    has_bedford = "bedford" in v.county_set()
    members, entries, n = [], [], 0

    def given(sex):
        g = (v.given_f if sex == "f" else v.given_m).pick(rng)
        if p["p_abbrev"] and g in ABBREV and rng.random() < p["p_abbrev"]:
            g = ABBREV[g]
        return g

    while n < nmin:
        if members and rng.random() < p["p_kin_member"]:
            last = members[int(rng.integers(len(members)))]
        else:
            last = v.surnames.pick(rng)
        members.append(last)
        e = [given("m"), last]
        if style != 2:
            nrel = 1 + (rng.random() < p["p_second_relative"])
            for k in range(nrel):
                rel = _wpick(rng, p["rel_weights"])
                rf = given("f" if rel in FEMALE_RELS else "m")
                e += (["next", "of", "kin"] if verbose and k == 0 and style == 0 else []) + [rel, rf]
                if rng.random() < p["p_rel_other_surname"].get(rel, 0.0):
                    e.append(v.surnames.pick(rng))
        u = rng.random()
        if u < p["p_res_county"]:
            c = "bedford" if has_bedford and rng.random() < p["p_bedford"] else v.counties.pick(rng)
            e += (["of"] if verbose else []) + [c] + (["county"] if verbose or style == 2 else [])
        elif u < p["p_res_county"] + p["p_res_place"] and v.places is not None:
            e += (["of"] if verbose else []) + [v.places.pick(rng)]
            if style == 0:
                e += ["bedford"] + (["county"] if verbose else [])
        else:
            e += (["residence"] if verbose and style == 0 else []) + [v.towns.pick(rng)]
        if style == 0 and rng.random() < p["p_state"]:
            e.append(v.states.pick(rng))
        entries.append(e)
        n += sum(len(letters(w)) for w in e)
    return entries


def party_list(rng, nmin, vocab: Vocab | None = None, params: dict | None = None, dtype=np.int8):
    """Letters 0-25 (length nmin) of one party list; drop-in for names_list in the power harnesses."""
    t = "".join(letters(w) for e in party_entries(rng, nmin, vocab, params) for w in e)
    return _to_array(t, nmin, dtype)


STRUCTURES = {"fab": names_list, "party": party_list}


def pool(vocab: Vocab, structure="party", n_lists=4000, nmax=1000, seed=1885, tag=None):
    """Concatenated stream of n_lists lists of nmax letters (the layout of b3_fabrication_model.NAMES,
    for keyless_b3 and the fabrication model's name families). Cached under data/derived/real_names/
    when tag is given."""
    f = DERIVED / f"pool_{tag}_{structure}_{n_lists}x{nmax}_{seed}.npy" if tag else None
    if f is not None and f.exists():
        return np.load(f)
    rng = np.random.default_rng(seed)
    gen = STRUCTURES[structure]
    out = np.concatenate([gen(rng, nmax, vocab) for _ in range(n_lists)]).astype(np.int8)
    if f is not None:
        f.parent.mkdir(parents=True, exist_ok=True)
        np.save(f, out)
    return out


# ============================================================================ self-test
def selftest(verbose=True):
    from beale import b3_fabrication_model as F
    from beale import cycles_isomorphs as CI
    res = {}

    # 1. exact reproduction of the two existing generators with the placeholder vocabulary
    vf, vi = placeholder_vocab("fab"), placeholder_vocab("isomorph")
    for seed in range(60):
        for n in (618, 1000):
            a = F.names_list(np.random.default_rng(seed), n)
            b = names_list(np.random.default_rng(seed), n, vf)
            assert a.dtype == b.dtype and np.array_equal(a, b), ("names_list", seed, n)
            for st in ("full", "terse"):
                a = CI.b3_like_plaintext(np.random.default_rng(seed), n, st)
                b = b3_like_plaintext(np.random.default_rng(seed), n, st, vi)
                assert a.dtype == b.dtype and np.array_equal(a, b), ("b3_like", seed, n, st)
    res["reproduces_originals"] = "names_list and b3_like_plaintext identical for 60 seeds x 2 lengths"

    # 2. party lists: range, length, determinism, entry counts near the pamphlet's ~30 for B3's length
    counts, lens = [], []
    for seed in range(300):
        ents = party_entries(np.random.default_rng(seed), 618, vf)
        counts.append(len(ents))
        x = party_list(np.random.default_rng(seed), 618, vf)
        assert x.shape == (618,) and x.min() >= 0 and x.max() <= 25
        assert np.array_equal(x, party_list(np.random.default_rng(seed), 618, vf))
        for e in ents:
            assert e[0] in vf.given_m.names and e[1] in vf.surnames.names
        lens += [sum(len(w) for w in e) for e in ents]
    res["party_entries_per_618_letters"] = {"mean": float(np.mean(counts)), "min": int(min(counts)),
                                            "max": int(max(counts))}
    res["party_letters_per_entry_mean"] = float(np.mean(lens))
    assert 15 <= np.mean(counts) <= 50, counts

    # 3. vocabulary files: write, read back, weights honored, normalization
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        rows = {"given_m": [("John", 6), ("William", 3), ("Littleberry", 1)],
                "given_f": [("Mary", 2), ("Salley", 1)],
                "surnames": [("Buford", 5), ("O'Neal", 1), ("McDaniel, Jr.", 2), ("Leftwich", 2)],
                "counties": [("Bedford", 3), ("Campbell", 1), ("Franklin", 1)],
                "towns": [("Liberty", 1), ("New London", 1), ("Lynchburg", 2)],
                "places": [("Goose Creek", 1), ("Otter River", 1), ("Peaks of Otter", 1)]}
        for k, rr in rows.items():
            (d / f"{k}.tsv").write_text("# test\n" + "".join(f"{a}\t{b}\n" for a, b in rr), encoding="utf-8")
        v = load_vocab(d)
        assert v.surnames.names == ["buford", "oneal", "mcdaniel", "leftwich"], v.surnames.names
        assert v.towns.names[1] == "new london" and v.places is not None
        write_vocab(v, d / "copy")
        v2 = load_vocab(d / "copy")
        assert v2.surnames.names == v.surnames.names and np.allclose(v2.surnames.weights, v.surnames.weights)
        rng = np.random.default_rng(7)
        N = 60_000
        draws = [v.given_m.pick(rng) for _ in range(N)]
        obs = np.array([draws.count(x) for x in v.given_m.names], float)
        exp = v.given_m.weights / v.given_m.weights.sum() * N
        chi2 = float(((obs - exp) ** 2 / exp).sum())
        assert chi2 < 13.8, chi2            # df = 2, p ~ 0.001
        res["weighted_pick_chi2_df2"] = chi2
        x = party_list(np.random.default_rng(3), 618, v)
        assert x.shape == (618,)
        x = names_list(np.random.default_rng(3), 618, v)
        assert x.shape == (618,) and x.dtype == np.int8
        x = b3_like_plaintext(np.random.default_rng(3), 618, "full", v)
        assert x.shape == (618,) and x.dtype == np.int64
        try:
            (d / "bad").mkdir()
            load_vocab(d / "bad")
            raise AssertionError("missing files not detected")
        except FileNotFoundError:
            pass
        sample = [" ".join(e) for e in party_entries(np.random.default_rng(11), 300, v)]
        res["sample_entries_test_vocab"] = sample
    assert normalize("McDaniel, Jr.") == "mcdaniel" and letters("Peaks of Otter") == "peaksofotter"
    res["status"] = "pass"
    if verbose:
        print(json.dumps(res, indent=1))
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--lists", help="vocabulary directory (TSV files); default: placeholder")
    ap.add_argument("--structure", choices=("fab", "isomorph", "party"), default="party")
    ap.add_argument("--sample", type=int, default=0, help="print this many lists (618 letters each)")
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args(argv)
    if a.selftest:
        selftest()
        return 0
    v = load_vocab(a.lists) if a.lists else placeholder_vocab("isomorph" if a.structure == "isomorph" else "fab")
    print(json.dumps(v.summary()))
    rng = np.random.default_rng(a.seed)
    for _ in range(a.sample):
        if a.structure == "party":
            print(" | ".join(" ".join(e) for e in party_entries(rng, 618, v)))
        else:
            x = names_list(rng, 618, v) if a.structure == "fab" else b3_like_plaintext(rng, 618, "full", v)
            print("".join(chr(97 + int(c)) for c in x))
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
