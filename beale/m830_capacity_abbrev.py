"""M8.30 (ledger H243): B3 capacity with place headings and abbreviations. Extends M7 section 6.

Question. M7 section 6 found that a list of 30 parties with their relatives' full names, relations and
residences needs about 1,231 letters, against B3's 618 (P(fit) = 0). A list could use place headings,
abbreviations (Wm., Jno., Thos.), shared surnames and ditto marks. How much saving does it take for the
described contents to fit in 618 letters, and which formats give it?

This is a deterministic capacity bound, not a power test. Letters only (B3 encodes letters; spaces and
punctuation cost nothing). The pools GIVEN, SUR, PLACES, KIN come from beale/m7_quick.py (imported,
not edited), and so does its `length` function, which is the control.

    .venv/bin/python -m beale.m830_capacity_abbrev control   # reproduce M7 section 6, write frozen.json
    .venv/bin/python -m beale.m830_capacity_abbrev sweep     # the sweep, from frozen.json only
    .venv/bin/python -m beale.m830_capacity_abbrev all

Outputs: data/derived/capacity_abbrev/{frozen.json,sweep.json,tables.md}, results/capacity_abbrev.json.
"""
import hashlib
import itertools
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale import m7_quick as M7  # noqa: E402  (pools and the control function; not edited)

DER = ROOT / "data/derived/capacity_abbrev"
FROZEN = DER / "frozen.json"
SWEEP = DER / "sweep.json"
TABLES = DER / "tables.md"
OUT_JSON = ROOT / "results/capacity_abbrev.json"

BUDGET = 618
SEED = 830
N_SIM = 20000
SIZES = [30, 40, 60]

# Conventional 1820s abbreviations of the given names in M7's pool, letters only (the period and any
# raised letters cost nothing). Names with no firm convention have no entry: under mode 'conv' they stay
# in full, under 'convinit' they become an initial, under 'init' every name becomes an initial.
CONV = {"John": "Jno", "William": "Wm", "James": "Jas", "George": "Geo", "Thomas": "Thos",
        "Charles": "Chas", "Joseph": "Jos", "Samuel": "Saml", "Henry": "Hy", "Robert": "Robt",
        "Richard": "Richd", "Edward": "Edwd", "Benjamin": "Benj", "Daniel": "Danl", "Andrew": "Andw",
        "Nathaniel": "Nathl", "Abraham": "Abm", "Alexander": "Alexr", "Matthew": "Matt",
        "Archibald": "Archd", "Francis": "Fras", "Michael": "Michl", "Patrick": "Patk",
        "Stephen": "Steph"}

# contents: which parts a list entry carries (letters per person = sum of its parts)
CONTENTS = {
    "L1":  "party given + party surname + relative given + relative surname + relation word + residence "
           "(county + 'VA'). M7's 'full' format; what the pamphlet describes, with a relation word.",
    "L1d": "as L1 but the relative's surname is a ditto of the party's (costs 0): wife, son, father, brother "
           "share the surname.",
    "L2":  "party given + surname + relative given (surname shared, no relation word) + residence. M7's "
           "second format.",
    "L3":  "party given + surname + relation word only ('wife', 'son') + residence. Does NOT name the "
           "relative, so it does not meet the pamphlet's description; shown as a bound.",
    "N":   "party given + surname + residence, no relatives. M7's 'name + residence'. Does NOT meet the "
           "description; shown as a bound.",
}
MEETS_DESCRIPTION = {"L1": True, "L1d": True, "L2": True, "L3": False, "N": False}
CONTENT_ORDER = ["L1", "L1d", "L2", "L3", "N"]  # increasing information dropped
# extra contents used only by the control, to reproduce all five M7 rows
CONTROL_ONLY = {"F3": "surname + relative given + residence (M7's third format)",
                "F5": "surname + residence (M7's telegraphic format)"}

KS = [1, 2, 3, 5, 10]  # parties per place heading (1 = no heading)
PLACE_MODES = ["fixed", "ditto"]  # fixed: every k-th entry names the county; ditto: an entry repeats the
#                                   previous county with probability 1 - 1/k, so run lengths are random
RHOS = [0.0, 0.25, 0.5, 0.75, 1.0]
ABBR_MODES = ["conv", "convinit", "init"]

# Pass bands for P(fit in 618), frozen with the grid
FIT_BAND = {"fits": 0.95, "marginal": 0.05}  # P >= 0.95 fits; 0.05 <= P < 0.95 marginal; below does not fit

# Plausibility of each feature for a real 1820s maker. A judgment written before the sweep, not a result.
PLAUSIBILITY = {
    "headings k=2,3,5": "plausible: lists arranged by county are normal (tax lists, militia rolls, subscriber lists)",
    "headings k=10": "stretch: 30 parties in 3 counties, when the pamphlet speaks of several places of residence",
    "abbreviations, conventional (Wm., Jno., Thos., Chas., Geo., Jas.) at any rate": "plausible: standard in clerks' and merchants' hands",
    "abbreviations, conventional where one exists and an initial otherwise, rate <= 0.5": "plausible",
    "abbreviations, conventional where one exists and an initial otherwise, rate > 0.5": "stretch",
    "initials for every given name (rate 1)": "stretch for a record meant to let heirs identify the parties",
    "initials for every given name, rate 0.25-0.75": "stretch to plausible (a mixed list)",
    "shared surname (relative's surname = party's), ditto": "plausible: most nearest relatives share the surname",
    "relation word dropped (L2)": "plausible, but then the relation is lost",
    "relation word only (L3) and no relatives (N)": "do not meet the pamphlet's description",
    "random-run ditto for county vs fixed headings": "the same saving; ditto runs are less tidy",
}


# ---------------------------------------------------------------------------------------- pools
def pools():
    g, s = M7.GIVEN, M7.SUR
    p, k = M7.PLACES, M7.KIN
    gl = np.array([len(x) for x in g])
    conv = np.array([len(CONV.get(x, x)) for x in g])      # conventional abbreviation, else full
    convinit = np.array([len(CONV[x]) if x in CONV else 1 for x in g])  # conventional, else initial
    init = np.ones(len(g), dtype=int)
    return {"gl": gl, "conv": conv, "convinit": convinit, "init": init,
            "sl": np.array([len(x) for x in s]), "pl": np.array([len(x) for x in p]),
            "kl": np.array([len(x) for x in k])}


def draws(n_sim=N_SIM, n_max=max(SIZES), seed=SEED):
    """Common random numbers: one set of components per person, reused by every format, so formats are
    compared on the same people. Smaller lists use the first n columns."""
    rng = np.random.default_rng(seed)
    P = pools()
    shp = (n_sim, n_max)
    return {
        "g1": rng.integers(0, len(P["gl"]), shp), "g2": rng.integers(0, len(P["gl"]), shp),
        "s1": rng.integers(0, len(P["sl"]), shp), "s2": rng.integers(0, len(P["sl"]), shp),
        "k": rng.integers(0, len(P["kl"]), shp), "p": rng.integers(0, len(P["pl"]), shp),
        "ua": rng.random(shp, dtype=np.float32), "ub": rng.random(shp, dtype=np.float32),
        "ud": rng.random(shp, dtype=np.float32),
    }


# ---------------------------------------------------------------------------------------- one cell
def totals(D, P, content, n, rho=0.0, mode="conv", k=1, place_mode="fixed"):
    """Total letters for n people, for every simulated list (array of n_sim)."""
    sl = slice(0, n)

    def given(idx, u):
        full = P["gl"][idx]
        if rho == 0.0:
            return full
        return np.where(u < rho, P[mode][idx], full)

    g1 = given(D["g1"][:, sl], D["ua"][:, sl])
    g2 = given(D["g2"][:, sl], D["ub"][:, sl])
    s1, s2 = P["sl"][D["s1"][:, sl]], P["sl"][D["s2"][:, sl]]
    kw = P["kl"][D["k"][:, sl]]
    va = 2 if content in ("L1", "L1d") else 0
    pl = P["pl"][D["p"][:, sl]] + va
    if k > 1:
        if place_mode == "fixed":
            pay = np.broadcast_to((np.arange(n) % k) == 0, pl.shape)
        else:
            pay = D["ud"][:, sl] >= (1.0 - 1.0 / k)
            pay = pay.copy()
            pay[:, 0] = True
        pl = np.where(pay, pl, 0)
    per = {"L1": g1 + s1 + g2 + s2 + kw + pl, "L1d": g1 + s1 + g2 + kw + pl, "L2": g1 + s1 + g2 + pl,
           "L3": g1 + s1 + kw + pl, "N": g1 + s1 + pl,
           "F3": s1 + g2 + pl, "F5": s1 + pl}[content]
    return per.sum(1)


def expected_total(P, content, n, rho=0.0, mode="conv", k=1, place_mode="fixed"):
    """Closed-form mean of the total, from pool means only (independent of the simulation)."""
    mg = P["gl"].mean()
    mg_a = (1 - rho) * mg + rho * P[mode].mean() if rho else mg
    ms, mk = P["sl"].mean(), P["kl"].mean()
    va = 2 if content in ("L1", "L1d") else 0
    mp = P["pl"].mean() + va
    if k == 1:
        payers = n
    elif place_mode == "fixed":
        payers = math.ceil(n / k)
    else:
        payers = 1 + (n - 1) * (1.0 / k)
    per = {"L1": mg_a + ms + mg_a + ms + mk, "L1d": mg_a + ms + mg_a + mk,
           "L2": mg_a + ms + mg_a, "L3": mg_a + ms + mk, "N": mg_a + ms,
           "F3": ms + mg_a, "F5": ms}[content]
    return n * per + payers * mp


def wilson(x, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    ph = x / n
    d = 1 + z * z / n
    c = (ph + z * z / (2 * n)) / d
    h = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def cell(D, P, content, n, rho=0.0, mode="conv", k=1, place_mode="fixed"):
    t = totals(D, P, content, n, rho, mode, k, place_mode).astype(float)
    nfit = int((t <= BUDGET).sum())
    lo, hi = wilson(nfit, len(t))
    ex = expected_total(P, content, n, rho, mode, k, place_mode)
    se = t.std(ddof=1) / math.sqrt(len(t))
    return {"content": content, "n": n, "rho": rho, "mode": mode if rho else "none", "k": k,
            "place_mode": place_mode if k > 1 else "none",
            "total_mean": round(float(t.mean()), 2), "total_sd": round(float(t.std(ddof=1)), 2),
            "per_person": round(float(t.mean() / n), 2), "expected_closed_form": round(ex, 2),
            "mean_vs_closed_form_in_se": round(float((t.mean() - ex) / se), 2) if se else 0.0,
            "p_fit": nfit / len(t), "p_fit_wilson95": [round(lo, 4), round(hi, 4)],
            "q05": float(np.quantile(t, 0.05)), "q50": float(np.quantile(t, 0.5)),
            "q95": float(np.quantile(t, 0.95))}


def grid_cells():
    abbr = [(0.0, "none")] + [(r, m) for r in RHOS if r > 0 for m in ABBR_MODES]
    for content, n in itertools.product(CONTENT_ORDER, SIZES):
        for (rho, mode), k in itertools.product(abbr, KS):
            pms = ["fixed"] if k == 1 else PLACE_MODES
            for pm in pms:
                yield dict(content=content, n=n, rho=rho, mode=mode if rho else "conv", k=k, place_mode=pm)


# ---------------------------------------------------------------------------------------- control
def control():
    t0 = time.time()
    P = pools()
    D = draws()
    m7_json = json.loads((ROOT / "results/M7_quick.json").read_text())["length"]["formats"]
    m7_names = {"L1": "full: name, kin's full name + relation, residence (county + VA)",
                "L2": "name, kin's first name (same surname), residence",
                "F3": "surname only, kin's first name, residence",
                "N": "name + residence only (no kin)",
                "F5": "telegraphic: surname + residence only"}
    # (1) M7's own function, imported, must give M7's stored numbers
    again = M7.length(n_people=30, n_sim=20000, seed=0, budget=BUDGET)["formats"]
    same = all(abs(again[v]["total_mean"] - m7_json[v]["total_mean"]) < 1e-9
               and again[v]["p_fits_in_618"] == m7_json[v]["p_fits_in_618"] for v in m7_names.values())
    rows, ok = [], same
    for key, nm in m7_names.items():
        c = cell(D, P, key, 30)
        ref = m7_json[nm]
        se_ref = ref["total_mean"] * 0 + c["total_sd"] / math.sqrt(N_SIM)  # same-size MC error
        d_mean = c["total_mean"] - ref["total_mean"]
        row = {"format": key, "m7_label": nm, "m7_per_person": ref["letters_per_person_mean"],
               "m7_total_mean": ref["total_mean"], "m7_p_fit": ref["p_fits_in_618"],
               "mine_per_person": c["per_person"], "mine_total_mean": c["total_mean"],
               "mine_p_fit": c["p_fit"], "closed_form_total": c["expected_closed_form"],
               "mean_vs_closed_form_se": c["mean_vs_closed_form_in_se"],
               "diff_total_vs_m7": round(d_mean, 2),
               "diff_in_se_of_difference": round(d_mean / (math.sqrt(2) * se_ref), 2),
               "per_person_matches_to_0.1": abs(c["per_person"] - ref["letters_per_person_mean"]) <= 0.1,
               "p_fit_within_0.02": abs(c["p_fit"] - ref["p_fits_in_618"]) <= 0.02}
        row["pass"] = bool(row["per_person_matches_to_0.1"] and row["p_fit_within_0.02"]
                           and abs(row["diff_in_se_of_difference"]) <= 4
                           and abs(row["mean_vs_closed_form_se"]) <= 4)
        ok &= row["pass"]
        rows.append(row)
    # (2) every cell of the sweep: simulated mean vs closed form
    worst, bad = 0.0, 0
    cells = list(grid_cells())
    for g in cells:
        c = cell(D, P, g["content"], g["n"], g["rho"], g["mode"], g["k"], g["place_mode"])
        z = abs(c["mean_vs_closed_form_in_se"])
        worst = max(worst, z)
        bad += z > 5
    ok &= bad == 0
    # (3) with headings and abbreviations off, the sweep's own baseline reproduces M7's 30-person row
    base = {n: {cn: cell(D, P, cn, n) for cn in CONTENT_ORDER} for n in SIZES}
    ctl = {
        "m7_function_reimported_reproduces_stored_numbers": bool(same),
        "rows": rows,
        "all_cells_checked": len(cells), "worst_abs_z_mean_vs_closed_form": round(worst, 2),
        "cells_over_5_se": int(bad),
        "baseline_per_person_30": {cn: base[30][cn]["per_person"] for cn in CONTENT_ORDER},
        "baseline_p_fit": {str(n): {cn: base[n][cn]["p_fit"] for cn in CONTENT_ORDER} for n in SIZES},
        "passed": bool(ok),
    }
    frozen = {
        "frozen_at": time.strftime("%Y-%m-%d %H:%M:%S %Z"),
        "what": "formats, parameters and control for M8.30 (H243), written before the sweep",
        "budget_letters": BUDGET, "seed": SEED, "n_sim": N_SIM, "list_sizes": SIZES,
        "contents": CONTENTS, "meets_pamphlet_description": MEETS_DESCRIPTION,
        "control_only_contents": CONTROL_ONLY,
        "heading_group_sizes_k": KS, "place_modes": PLACE_MODES,
        "abbreviation_rates": RHOS, "abbreviation_modes": {
            "conv": "conventional abbreviation where one exists, the full name otherwise",
            "convinit": "conventional abbreviation where one exists, an initial otherwise",
            "init": "an initial for every abbreviated name"},
        "conventional_abbreviations": CONV,
        "abbreviation_applies_to": "party's and relative's given names; surnames and place names stay in full",
        "heading_cost": "county named once per group (a group's first entry pays the county, and 'VA' "
                        "(2 letters) in L1 and L1d); other entries pay 0",
        "fit_bands_p_fit": FIT_BAND, "plausibility_judgments_a_priori": PLAUSIBILITY,
        "grid_cells": len(cells),
        "grid_size_note": "5 contents x 3 sizes x (1 + 4 rates x 3 modes = 13 abbreviation settings) x "
                          "(1 + 4 k x 2 place modes = 9 place settings)",
        "uniform_compression_definition": "c* = 1 - 618 / Q_p(total), Q_p = p-quantile of the L1 baseline "
                                          "total with no headings or abbreviations; p in {0.5, 0.95, 0.99}",
        "compression_of_a_format": "1 - mean total of the format / mean total of L1 at the same list size",
        "minimal_formats_rule": "among D-meeting cells with P(fit) >= 0.95, the Pareto-minimal ones over "
                                "(content rank, k, mean given-name letters kept)",
        "fixed_assumptions_favorable_to_fits": [
            "one relative per party (the pamphlet says relatives, plural)",
            "no connecting words; one residence per party, the relatives' residences are the same place",
            "all parties in a heading group share a county (parties sorted by county)",
            "relatives' given names drawn from the same male-name pool as in M7",
            "no letters spent on titles, dates, separators, or on any key or check material"],
        "control": ctl,
        "control_pass_rules": ("M7's imported function reproduces results/M7_quick.json exactly; my generator "
                              "at rho=0, k=1 matches M7's per-person mean to 0.1 letter, its P(fit) to 0.02, "
                              "its total mean to 4 standard errors, and the closed-form mean to 4 standard "
                              "errors; every cell of the sweep matches its closed-form mean within 5 "
                              "standard errors"),
        "elapsed_s": round(time.time() - t0, 1),
    }
    DER.mkdir(parents=True, exist_ok=True)
    FROZEN.write_text(json.dumps(frozen, indent=1))
    h = hashlib.sha256(FROZEN.read_bytes()).hexdigest()
    print(json.dumps({k: frozen[k] for k in ("frozen_at", "grid_cells")}, indent=1))
    for r in rows:
        print(r["format"], "per-person", r["mine_per_person"], "vs M7", r["m7_per_person"], "| total",
              r["mine_total_mean"], "vs", r["m7_total_mean"], "| closed form", r["closed_form_total"],
              "| P(fit)", r["mine_p_fit"], "vs", r["m7_p_fit"], "| pass", r["pass"])
    print("cells checked", len(cells), "worst |z| vs closed form", round(worst, 2), "| control passed", ok)
    print("frozen.json sha256", h)
    return frozen


# ---------------------------------------------------------------------------------------- tiers (read after the sweep)
def tier(c):
    """Plausibility tier of a cell, a reading of the frozen PLAUSIBILITY judgments applied after the sweep
    (declared as such in the report). Generous reading: initials count as plausible up to rate 0.5, like the
    conventional-else-initial mode. The tier of a cell is its worst feature."""
    rank = {"plausible": 0, "stretch": 1, "outside description": 2}
    feats = []
    if not c["meets_description"]:
        feats.append("outside description")
    if c["k"] == 10:
        feats.append("stretch")
    if c["mode"] == "convinit" and c["rho"] > 0.5:
        feats.append("stretch")
    if c["mode"] == "init" and c["rho"] > 0.5:
        feats.append("stretch")
    worst = max(feats, key=lambda f: rank[f]) if feats else "plausible"
    return worst


def summary(res):
    cells = res["cells"]
    for c in cells:
        c["tier"] = tier(c)
        c["people_that_fit_on_average"] = round(BUDGET / c["per_person"], 1)
    out = {}
    for n in SIZES:
        cs = [c for c in cells if c["n"] == n]
        d = [c for c in cs if c["meets_description"]]
        fit = [c for c in d if c["p_fit"] >= FIT_BAND["fits"]]
        marg = [c for c in d if FIT_BAND["marginal"] <= c["p_fit"] < FIT_BAND["fits"]]
        plaus = [c for c in fit if c["tier"] == "plausible"]
        o = {"cells": len(cs), "cells_meeting_description": len(d), "fit": len(fit), "marginal": len(marg),
             "fit_and_all_plausible": len(plaus),
             "L1_cells_that_fit": sum(1 for c in fit if c["content"] == "L1"),
             "L1_cells_marginal": sum(1 for c in marg if c["content"] == "L1")}
        for lab, pool in (("any", fit), ("all_plausible", plaus)):
            if pool:
                m = min(pool, key=lambda c: c["compression_vs_L1"])
                o[f"least_compression_that_fits_{lab}"] = {k: m[k] for k in (
                    "content", "rho", "mode", "k", "place_mode", "per_person", "p_fit", "p_fit_wilson95",
                    "compression_vs_L1", "tier")}
        half = [c for c in d if c["p_fit"] >= 0.5]
        if half:
            m = min(half, key=lambda c: c["compression_vs_L1"])
            o["least_compression_with_p_at_least_half"] = {k: m[k] for k in (
                "content", "rho", "mode", "k", "place_mode", "per_person", "p_fit", "compression_vs_L1", "tier")}
        out[str(n)] = o
    return out


# ---------------------------------------------------------------------------------------- sweep
def sweep():
    fz = json.loads(FROZEN.read_text())
    assert fz["control"]["passed"], "control did not pass; do not sweep"
    P = pools()
    D = draws(fz["n_sim"], max(fz["list_sizes"]), fz["seed"])
    cells = []
    for g in grid_cells():
        cells.append(cell(D, P, g["content"], g["n"], g["rho"], g["mode"], g["k"], g["place_mode"]))
    assert len(cells) == fz["grid_cells"]
    base = {(c["n"]): c for c in cells if c["content"] == "L1" and c["rho"] == 0 and c["k"] == 1}
    for c in cells:
        c["compression_vs_L1"] = round(1 - c["total_mean"] / base[c["n"]]["total_mean"], 4)
        c["band"] = ("fits" if c["p_fit"] >= FIT_BAND["fits"] else
                     "marginal" if c["p_fit"] >= FIT_BAND["marginal"] else "does not fit")
        c["meets_description"] = MEETS_DESCRIPTION[c["content"]]
    # uniform compression needed, from the L1 baseline's distribution
    unif = {}
    for n in SIZES:
        t = totals(D, P, "L1", n).astype(float)
        unif[str(n)] = {"mean_total": round(float(t.mean()), 1),
                        "mean_saving_needed": round(1 - BUDGET / float(t.mean()), 4),
                        **{f"saving_for_p{int(p * 100)}": round(1 - BUDGET / float(np.quantile(t, p)), 4)
                           for p in (0.5, 0.95, 0.99)}}
    # people that fit, expected, per list size is just 618 / per-person mean; added for the headline cells
    # minimal formats (Pareto) among cells meeting the description with P >= 0.95
    P_mg = P
    minimal = {}
    mean_given = {}
    for c in cells:
        if c["rho"] == 0:
            mean_given[(c["rho"], c["mode"])] = float(P["gl"].mean())
        else:
            mean_given[(c["rho"], c["mode"])] = (1 - c["rho"]) * float(P["gl"].mean()) + c["rho"] * float(P[c["mode"]].mean())
    for n in SIZES:
        good = [c for c in cells if c["n"] == n and c["meets_description"] and c["p_fit"] >= FIT_BAND["fits"]]

        def key(c):
            return (CONTENT_ORDER.index(c["content"]), c["k"], -mean_given[(c["rho"], c["mode"])])

        mins = []
        for c in good:
            kc = key(c)
            dominated = any(all(a <= b for a, b in zip(key(o), kc)) and key(o) != kc for o in good)
            if not dominated:
                mins.append(c)
        # collapse ties between place modes
        seen, out = set(), []
        for c in sorted(mins, key=lambda c: (key(c), c["place_mode"])):
            kk = (c["content"], c["k"], c["rho"], c["mode"])
            if kk in seen:
                continue
            seen.add(kk)
            out.append(c)
        minimal[str(n)] = out
    res0 = {"cells": cells}
    summ = summary(res0)
    for n, cs in minimal.items():
        for c in cs:
            c["tier"] = tier(c)
            c["people_that_fit_on_average"] = round(BUDGET / c["per_person"], 1)
    res = {"summary": summ, "frozen_sha256": hashlib.sha256(FROZEN.read_bytes()).hexdigest(),
           "uniform_compression": unif, "cells": cells, "minimal_fitting_formats": minimal}
    SWEEP.write_text(json.dumps(res))
    return res


def tables(res):
    cells = res["cells"]
    L = []

    def find(content, n, rho, mode, k, pm="fixed"):
        for c in cells:
            if (c["content"], c["n"], c["rho"], c["k"]) == (content, n, rho, k):
                if rho and c["mode"] != mode:
                    continue
                if k > 1 and c["place_mode"] != pm:
                    continue
                return c
        raise KeyError((content, n, rho, mode, k, pm))

    for n in SIZES:
        L.append(f"### P(fit in {BUDGET}), list of {n}, fixed headings, conventional abbreviations (mode conv)\n")
        for content in CONTENT_ORDER:
            L.append(f"**{content}**\n")
            L.append("| rho \\ parties per heading | " + " | ".join(str(k) for k in KS) + " |")
            L.append("|---|" + "---|" * len(KS))
            for rho in RHOS:
                L.append(f"| {rho} | " + " | ".join(f"{find(content, n, rho, 'conv', k)['p_fit']:.3f}" for k in KS) + " |")
            L.append("")
    TABLES.write_text("\n".join(L))


def build_output(res):
    fz = json.loads(FROZEN.read_text())
    out = {"status": "done", "frozen": {k: fz[k] for k in ("frozen_at", "budget_letters", "seed", "n_sim",
                                                           "list_sizes", "grid_cells", "fit_bands_p_fit")},
           "frozen_sha256": res["frozen_sha256"], "control": fz["control"],
           "uniform_compression": res["uniform_compression"], "summary": res["summary"],
           "minimal_fitting_formats": {n: [{k: v for k, v in c.items()} for c in cs]
                                       for n, cs in res["minimal_fitting_formats"].items()},
           "cells": res["cells"]}
    OUT_JSON.write_text(json.dumps(out))


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("control", "all"):
        control()
    if what in ("sweep", "all"):
        r = sweep()
        tables(r)
        build_output(r)
        print(json.dumps(r["uniform_compression"], indent=1))
