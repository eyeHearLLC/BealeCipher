"""M8.79 phase 2: build the real-names vocabulary from the approved raw files RN01-RN06.

Rules: results/real_names.md section 6 (written before this script was first run). Reads untrusted downloads
as data only; run with `python -I`:

    .venv/bin/python -I beale/m879_build.py build        # -> data/derived/real_names/vocab_real/*.tsv + build.json
    .venv/bin/python -I beale/m879_build.py ocrcheck     # prints the 200-record OCR sample (seed 879)
"""
from __future__ import annotations

import collections
import json
import math
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np  # noqa: E402

from beale.m879_names import Field, Vocab, normalize, placeholder_vocab, write_vocab  # noqa: E402

RAW = ROOT / "data/raw/real_names"
OUT = ROOT / "data/derived/real_names"
VOCAB_DIR = OUT / "vocab_real"

RN01 = RAW / "RN01/bedfordcountyvir00unse_djvu.txt"
RN02 = RAW / "RN02/payrollsofmiliti00virg_djvu.txt"
RN03 = RAW / "RN03/amherst_1810_index.txt"
RN04 = RAW / "RN04/newcomprehensive00mart_djvu.txt"
RN05 = RAW / "RN05/historicalsketch01lync_djvu.txt"
RN06 = RAW / "RN06/DomesticNames_VA_Text.zip"

MONTHS = {"jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"}
ABBR = {"wm": "william", "jno": "john", "thos": "thomas", "jas": "james", "jos": "joseph", "chas": "charles",
        "benj": "benjamin", "benja": "benjamin", "saml": "samuel", "richd": "richard", "robt": "robert",
        "geo": "george", "danl": "daniel", "edwd": "edward", "nathl": "nathaniel", "alexr": "alexander",
        "wilm": "william"}
NOT_NAMES = {"captain", "capt", "lieutenant", "lieut", "ensign", "sergeant", "serjeant", "corporal", "private",
             "drummer", "fifer", "militia", "county", "regiment", "company", "virginia", "major", "colonel",
             "adjutant", "surgeon", "quartermaster", "paymaster", "musician", "rank", "names", "time", "service",
             "months", "days", "remarks", "pay", "roll", "the", "and", "of", "camp", "flying", "state", "united",
             "states", "commanded", "detachment", "battalion", "artillery", "cavalry", "infantry", "riflemen"}

# Virginia counties existing 1810-1822 (102 of the 1820 census + Pocahontas 1821, Alleghany 1822).
# Formation year for those formed after 1800; earlier ones marked 0. Present-day West Virginia counties included.
COUNTIES_1820 = {
    "accomack": 0, "albemarle": 0, "amelia": 0, "amherst": 0, "augusta": 0, "bath": 0, "bedford": 0,
    "berkeley": 0, "botetourt": 0, "brooke": 0, "brunswick": 0, "buckingham": 0, "cabell": 1809, "campbell": 0,
    "caroline": 0, "charles city": 0, "charlotte": 0, "chesterfield": 0, "culpeper": 0, "cumberland": 0,
    "dinwiddie": 0, "elizabeth city": 0, "essex": 0, "fairfax": 0, "fauquier": 0, "fluvanna": 0, "franklin": 0,
    "frederick": 0, "giles": 1806, "gloucester": 0, "goochland": 0, "grayson": 0, "greenbrier": 0,
    "greensville": 0, "halifax": 0, "hampshire": 0, "hanover": 0, "hardy": 0, "harrison": 0, "henrico": 0,
    "henry": 0, "isle of wight": 0, "james city": 0, "jefferson": 1801, "kanawha": 0, "king and queen": 0,
    "king george": 0, "king william": 0, "lancaster": 0, "lee": 0, "lewis": 1816, "loudoun": 0, "louisa": 0,
    "lunenburg": 0, "madison": 0, "mason": 1804, "mathews": 0, "mecklenburg": 0, "middlesex": 0,
    "monongalia": 0, "monroe": 0, "montgomery": 0, "morgan": 1820, "nansemond": 0, "nelson": 1807,
    "new kent": 0, "nicholas": 1818, "norfolk": 0, "northampton": 0, "northumberland": 0, "nottoway": 0,
    "ohio": 0, "orange": 0, "patrick": 0, "pendleton": 0, "pittsylvania": 0, "powhatan": 0, "preston": 1818,
    "prince edward": 0, "prince george": 0, "prince william": 0, "princess anne": 0, "randolph": 0,
    "richmond": 0, "rockbridge": 0, "rockingham": 0, "russell": 0, "scott": 1814, "shenandoah": 0,
    "southampton": 0, "spotsylvania": 0, "stafford": 0, "surry": 0, "sussex": 0, "tazewell": 0, "tyler": 1814,
    "warwick": 0, "washington": 0, "westmoreland": 0, "wood": 0, "wythe": 0, "york": 0,
    "pocahontas": 1821, "alleghany": 1822}
ADJOINING = {"campbell", "franklin", "botetourt", "rockbridge", "amherst", "pittsylvania"}
NATURAL = {"Stream", "Bay", "Summit", "Ridge", "Gap", "Island", "Cape", "Lake", "Swamp", "Valley", "Range",
           "Channel", "Bend", "Falls", "Spring"}
# hand stoplist (amendment 1, written after a first look at the town list, before any test): GNIS populated-place
# names that match ordinary words, titles or regions in RN04 rather than a town
TOWN_STOP = {"indian", "atlantic", "chance", "grove", "union", "captain", "peaks", "french", "king", "mountain",
             "spring", "springs", "valley", "point", "mill", "mills", "church", "court", "house", "forest",
             "ridge", "river", "creek", "level", "plains", "glade", "cove", "gap", "station", "store", "cross",
             "roads", "tavern", "ville", "west", "east", "north", "south", "central", "western", "eastern",
             "northern", "southern", "high", "long", "big", "little", "green", "white", "black", "red",
             "new", "old", "good", "hope", "independence", "liberty hall", "pleasant", "mount", "falls",
             "delaware", "navy", "britain", "major", "abbreviations", "niagara", "philadelphia", "pamlico",
             "patrick henry", "yadkin", "watauga", "cromwell"}
PLACE_CLASSES = {"Stream", "Summit", "Gap", "Ridge", "Valley", "Spring", "Crossing"}


def rd(p):
    return Path(p).read_text(encoding="utf-8", errors="replace")


def given_norm(tok):
    g = normalize(tok)
    return ABBR.get(g, g)


def is_word(tok):
    return bool(re.fullmatch(r"[A-Z][A-Za-z'\-]+\.?,?", tok))


def is_initial(tok):
    return len(re.sub(r"[^A-Za-z]", "", tok)) <= 1


# ------------------------------------------------------------------------------------------------ extraction
DATE = re.compile(r"\s(\S{1,3})\s+([A-Za-z]{3,5})\.?,?\s*(1[78]\d\d)\b")


HDR = {"GROOM": re.compile(r"GR[OoCG0]{2}M"), "BRIDE": re.compile(r"BRIDE"), "DATE": re.compile(r"DATE"),
       "BOND": re.compile(r"B[OC0]NDSMAN")}


def _clean_name_line(s):
    s = re.sub(r"^[^A-Za-z]+", "", s)
    mm = re.search(r"\s[-~<@]+\s*\S*\s*$", s)
    marker = ""
    m2 = re.search(r"[-~<@]\s*(f|tf|mo|wo|pt|pts|gdn|bro)\b", s)
    if m2:
        marker = {"tf": "f", "wo": "mo"}.get(m2.group(1), m2.group(1))
        s = s[:m2.start()]
    elif mm:
        s = s[:mm.start()]
    return s.strip(), marker


def parse_bonds():
    """Amended rule (results/real_names.md section 6, amendment 1): the OCR of most pages splits the typescript
    into column blocks (GROOM, BRIDE, day, DATE, BONDSMAN) that cannot be re-aligned, so names are read per
    block and the year filter is dropped. Lines that keep a whole bond on one line are read as such.
    -> (records, count of one-line bonds). Records: {kind: groom|bride|surety, given, surname, female, line}"""
    recs, full = [], 0
    state = None
    for line in rd(RN01).splitlines():
        s = line.strip()
        hit = [k for k, rx in HDR.items() if rx.fullmatch(s)]
        if hit:
            state = hit[0]
            continue
        if not s:
            continue
        r = parse_full_line(line)
        if r is not None:
            full += 1
            recs += r
            continue
        if state == "GROOM":
            m = re.match(r"^\W*([A-Z][A-Za-z'\-]+)\s?[,.]\s*([A-Z][A-Za-z'\-]+\.?)", s)
            if m and is_word(m.group(2)):
                recs.append({"kind": "groom", "surname": normalize(m.group(1)), "given": given_norm(m.group(2)),
                             "female": False, "line": s})
        elif state in ("BRIDE", "BOND"):
            nm, marker = _clean_name_line(s)
            toks = nm.replace("&", " ").split()
            if 2 <= len(toks) <= 4 and all(is_word(t) or is_initial(t) for t in toks) and is_word(toks[0]) \
                    and is_word(toks[-1]):
                if state == "BRIDE":
                    recs.append({"kind": "bride", "given": given_norm(toks[0]), "surname": normalize(toks[-1]),
                                 "female": True, "line": s})
                else:
                    fem = marker == "mo"
                    recs.append({"kind": "surety", "given": "" if marker in ("pt", "pts") else given_norm(toks[0]),
                                 "surname": normalize(toks[-1]), "female": fem, "line": s})
    return recs, full


def parse_full_line(line):
    """A whole bond on one line -> [groom, bride, surety] records, or None."""
    m0 = re.match(r"^\W*([A-Z][A-Za-z'\-]+)\s*,\s*(.+)$", line)
    if not m0:
        return None
    m = DATE.search(" " + m0.group(2))
    if not m or m.group(2)[:3].lower() not in MONTHS:
        return None
    mid = (" " + m0.group(2))[:m.start()].split()
    rest = (" " + m0.group(2))[m.end():].strip()
    if len(mid) < 3:
        return None
    groom_g = mid[0]
    j = 1
    while j < len(mid) - 2 and is_initial(mid[j]):
        j += 1
    bride_g, bride_s = mid[j], mid[-1]
    if j >= len(mid) - 1 or not (is_word(bride_g) and is_word(bride_s) and is_word(groom_g)):
        return None
    ln = line.strip()
    out = [{"kind": "groom", "given": given_norm(groom_g), "surname": normalize(m0.group(1)), "female": False,
            "line": ln},
           {"kind": "bride", "given": given_norm(bride_g), "surname": normalize(bride_s), "female": True, "line": ln}]
    nm, marker = _clean_name_line(rest)
    st = [t for t in nm.replace("&", " ").split() if is_word(t)]
    if len(st) >= 2:
        out.append({"kind": "surety", "given": "" if marker in ("pt", "pts") else given_norm(st[0]),
                    "surname": normalize(st[-1]), "female": marker == "mo", "line": ln})
    return out


MIL = re.compile(r"^\s*([A-Z][a-z]+\.?)\s+(?:([A-Z][a-z]*\.?)\s+)?([A-Z][A-Za-z'\-]+)\s*,\s*$")


def parse_militia():
    recs = []
    for line in rd(RN02).splitlines():
        m = MIL.match(line)
        if not m:
            continue
        g, s = given_norm(m.group(1)), normalize(m.group(3))
        if g in NOT_NAMES or s in NOT_NAMES or s in COUNTIES_1820:
            continue
        recs.append({"line": line.strip(), "given": g, "surname": s})
    return recs


def parse_amherst():
    recs = []
    for line in rd(RN03).splitlines():
        m = re.match(r"^\s*\d+\s+\d+\s+(\S+)\s+(\S+)", line)
        if not m or "*" in line:
            continue
        recs.append({"line": line.strip(), "surname": normalize(m.group(1)), "given": given_norm(m.group(2))})
    return recs


# ------------------------------------------------------------------------------------------------ junk rule
def basic_ok(n):
    return len(n) >= 2 and re.search(r"[aeiouy]", n) is not None


def build():
    bonds, bond_lines_with_date = parse_bonds()
    mil = parse_militia()
    amh = parse_amherst()

    # source counters
    b_sur = collections.Counter()
    b_gm = collections.Counter()
    b_gf = collections.Counter()
    for r in bonds:
        b_sur[r["surname"]] += 1
        if r["kind"] == "bride":
            b_gf[r["given"]] += 1
        elif r["given"] and not r["female"]:
            b_gm[r["given"]] += 1
    m_sur = collections.Counter(r["surname"] for r in mil)
    m_gm = collections.Counter(r["given"] for r in mil)
    a_sur = collections.Counter(r["surname"] for r in amh)
    a_gm, a_gf = collections.Counter(), collections.Counter()
    for r in amh:
        g = r["given"]
        (a_gf if b_gf[g] > b_gm[g] else a_gm)[g] += 1

    def keep_two_sources(counters):
        names = set().union(*counters)
        return {n for n in names if basic_ok(n) and sum(n in c for c in counters) >= 2}

    keep_sur = keep_two_sources([b_sur, m_sur, a_sur])
    keep_gm = keep_two_sources([b_gm, m_gm, a_gm])
    keep_gf = {n for n in b_gf if basic_ok(n) and (b_gf[n] >= 2 or a_gf[n] >= 1)}
    # amendment 1, sex check: the block reading mixes some groom and bondsman lines into bride blocks, so a name
    # is a woman's name only if brides carry it more often than grooms, sureties and militia men together
    male_n = b_gm + m_gm
    keep_gf = {n for n in keep_gf if b_gf[n] > male_n[n]}
    keep_gm = {n for n in keep_gm if male_n[n] + a_gm[n] >= b_gf[n] + a_gf[n]}

    def mix(parts, keep):
        w = collections.Counter()
        for share, c in parts:
            tot = sum(v for n, v in c.items() if n in keep)
            if tot == 0:
                continue
            for n, v in c.items():
                if n in keep:
                    w[n] += share * v / tot
        return w

    w_sur = mix([(0.5, b_sur), (0.3, m_sur), (0.2, a_sur)], keep_sur)
    w_gm = mix([(0.5, b_gm), (0.3, m_gm), (0.2, a_gm)], keep_gm)
    w_gf = mix([(1.0, b_gf)], keep_gf)

    # counties
    t4, t5 = rd(RN04), rd(RN05)
    t4n = re.sub(r"\s+", " ", t4)
    t5n = re.sub(r"\s+", " ", t5)
    counties, missing = {}, []
    for c in COUNTIES_1820:
        if re.search(r"\b" + re.escape(c.title()) + r"\b", t4n) is None and \
                re.search(r"\b" + re.escape(c.upper()) + r"\b", t4n) is None:
            missing.append(c)
        counties[c] = 6.0 if c == "bedford" else 3.0 if c in ADJOINING else 1.0

    # towns and places from GNIS
    z = zipfile.ZipFile(RN06)
    rows = z.read("Text/DomesticNames_VA.txt").decode("utf-8", "replace").lstrip("﻿").splitlines()
    hdr = rows[0].split("|")
    ix = {h: i for i, h in enumerate(hdr)}
    towns, places = {}, {}
    def ngram_counts(text, nmax=4):
        """Counts of every 1..nmax word phrase (words = runs of letters, apostrophes, periods), case kept:
        the same as counting whole-word matches of each phrase, without a regex per name."""
        w = re.findall(r"[A-Za-z][A-Za-z'.]*", text)
        w = [x.rstrip(".") for x in w]
        c = collections.Counter()
        for n in range(1, nmax + 1):
            c.update(" ".join(w[i:i + n]) for i in range(len(w) - n + 1))
        return c

    ng = {id(t4n): ngram_counts(t4n), id(t5n): ngram_counts(t5n)}

    def mentions(name, text):
        return ng[id(text)].get(" ".join(x.rstrip(".") for x in re.findall(r"[A-Za-z][A-Za-z'.]*", name)), 0)

    pp, natural = set(), set()
    bed = []
    for r in rows[1:]:
        f = r.split("|")
        if len(f) < len(hdr):
            continue
        cls, nm, cty = f[ix["feature_class"]], f[ix["feature_name"]], f[ix["county_name"]]
        if cls == "Populated Place":
            pp.add(nm)
        elif cls in NATURAL:
            natural.add(nm)
            w = nm.split()
            if len(w) > 1:
                natural.add(" ".join(w[:-1]))      # 'Potomac River' -> 'Potomac'
                if len(w) > 2 and w[-2] == "of":
                    natural.add(" ".join(w[:-2]))
        if cty == "Bedford" and cls in PLACE_CLASSES:
            bed.append(nm)
    # amendment 1: towns = RN04 entry headings of post towns, villages and offices, plus GNIS populated places
    # mentioned >= 3 times in RN04 that are not also a GNIS natural-feature name, not a given name or surname
    # of the vocabulary, and not a common word (more often lower case than capitalized in RN04)
    heads = set()
    for m in re.finditer(r"^\W?([A-Z][A-Z' ]+[A-Z])[,.]\s+P\.\s*[VOTY]\.", t4, re.M):
        heads.add(re.sub(r"\s+", " ", m.group(1)).title())
    for m in re.finditer(r"^\W?([A-Z][A-Z' ]+[A-Z])\.\s+The\s+town\s+of", t4, re.M):
        heads.add(re.sub(r"\s+", " ", m.group(1)).title())
    people = set(w_gm) | set(w_gf) | set(w_sur)
    lower4 = collections.Counter(re.findall(r"\b[a-z][a-z']+\b", t4n))
    cand = set(heads)
    for nm in sorted(pp):
        k = normalize(nm)
        if mentions(nm, t4n) >= 3 and nm not in natural and k not in people and \
                lower4[nm.lower()] <= mentions(nm, t4n):
            cand.add(nm)
    for nm in sorted(cand):
        k = normalize(nm)
        if not k or k in COUNTIES_1820 or k in TOWN_STOP:
            continue
        towns[k] = max(towns.get(k, 0.0), math.sqrt(max(1, mentions(nm, t4n) + mentions(nm, t5n))))
    for nm in sorted(set(bed)):
        k = mentions(nm, t4n) + mentions(nm, t5n)
        if k >= 1:
            places[normalize(nm)] = 1.0 + k
    places_rule = "matched in RN04/RN05"
    if len(places) < 20:
        places = {normalize(nm): 1.0 for nm in sorted(set(bed)) if True}
        places_rule = "fallback: all Bedford features of the listed classes"

    base = placeholder_vocab("fab")

    def fld(d):
        items = sorted(d.items(), key=lambda kv: (-kv[1], kv[0]))
        return Field([k for k, _ in items], np.array([v for _, v in items]))

    v = Vocab(fld(w_gm), fld(w_gf), fld(w_sur), fld(counties), fld(towns), base.states, base.rels, fld(places),
              source="real: RN01 bonds 1800-1853 (year filter dropped, amendment 1), RN02 militia, RN03 Amherst 1810; RN04-RN06 places")
    write_vocab(v, VOCAB_DIR)

    def dropped_weight(cs, keep):
        tot = sum(sum(c.values()) for c in cs)
        kept = sum(v for c in cs for n, v in c.items() if n in keep)
        return 1 - kept / tot

    info = {
        "records": {"bond_one_line_bonds": bond_lines_with_date, "bond_person_records": len(bonds),
                    "bond_by_kind": dict(collections.Counter(r["kind"] for r in bonds)),
                    "militia_men": len(mil), "amherst_heads": len(amh)},
        "distinct_before_rule": {"surnames": len(set(b_sur) | set(m_sur) | set(a_sur)),
                                 "given_m": len(set(b_gm) | set(m_gm) | set(a_gm)), "given_f": len(b_gf)},
        "kept": {"surnames": len(keep_sur), "given_m": len(keep_gm), "given_f": len(keep_gf),
                 "counties": len(counties), "towns": len(towns), "places": len(places)},
        "share_of_name_tokens_dropped": {"surnames": dropped_weight([b_sur, m_sur, a_sur], keep_sur),
                                         "given_m": dropped_weight([b_gm, m_gm, a_gm], keep_gm),
                                         "given_f": dropped_weight([b_gf], keep_gf)},
        "counties_not_found_in_RN04": missing,
        "places_rule": places_rule,
        "top": {k: [(n, round(float(x), 4)) for n, x in list(zip(getattr(v, k).names, getattr(v, k).weights /
                                                                 getattr(v, k).weights.sum()))[:25]]
                for k in ("surnames", "given_m", "given_f", "towns", "places")},
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "build.json").write_text(json.dumps(info, indent=1))
    print(json.dumps({k: info[k] for k in ("records", "distinct_before_rule", "kept",
                                           "share_of_name_tokens_dropped", "counties_not_found_in_RN04",
                                           "places_rule")}, indent=1))
    for k in ("surnames", "given_m", "given_f", "towns", "places"):
        print(k, info["top"][k][:25])
    return v, (bonds, mil, amh, keep_sur, keep_gm, keep_gf)


def ocrcheck(n=200, seed=879):
    """Random person records (before the junk rule) with their lines, for the hand check."""
    v, (bonds, mil, amh, ks, kgm, kgf) = build()
    items = []
    items = [("bond " + r["kind"], r["given"], r["surname"], r["line"]) for r in bonds]
    items += [("militia", r["given"], r["surname"], r["line"]) for r in mil]
    items += [("amherst", r["given"], r["surname"], r["line"]) for r in amh]
    rng = np.random.default_rng(seed)
    pick = rng.choice(len(items), n, replace=False)
    out = []
    for i in pick:
        src, g, s, line = items[i]
        female = src == "bond bride"
        gk = (not g) or (g in (kgf if female else kgm))
        out.append({"i": int(i), "src": src, "given": g, "surname": s, "line": line[:110],
                    "given_kept": bool(gk), "surname_kept": s in ks})
    (OUT / "ocr_sample.json").write_text(json.dumps(out, indent=1))
    for k, o in enumerate(out):
        print(f"{k:3d} {o['src']:11s} {o['given']:>12s} {o['surname']:<14s} "
              f"{'K' if o['given_kept'] else '-'}{'K' if o['surname_kept'] else '-'} | {o['line']}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "build":
        build()
    elif cmd == "ocrcheck":
        ocrcheck()
