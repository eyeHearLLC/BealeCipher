"""M8.41 report: results/b1_number_habits.{md,json} from data/derived/b1_number_habits/*.json.

Before the real pass (no real.json) the report carries the design and the pre-registration only. The
pre-registration section is rendered from frozen.json, fits.json, calib.json and source.json, which the real pass
never changes, so its text is the same in both versions. Prose that depends on the result is in LANDED and
RESULT_NOTES below, written after the real pass.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale.m841_b1_habits import KINDS, MODELS, OUT, TARGETS, TESTS  # noqa: E402

RES_MD = ROOT / "results/b1_number_habits.md"
RES_JSON = ROOT / "results/b1_number_habits.json"
TNAME = {"B1": "B1 (520)", "B1p2": "B1 part 2 = B1[206:] (314)", "B1p2_207": "B1[207:] (313)"}
SIG = {"summary": "N, mean, sigma, range", "runs": "runs up and down", "logsort": "log sort fit",
       "autoreg": "autoregression", "kasiski": "Kasiski", "modulo": "modulo reductions",
       "mod26_cross": "mod-26 and cross-sum", "all": "all pooled", "H_autoreg": "count: frames",
       "H_kasiski": "count: divisors", "H_modulo": "count: moduli", "H_runs7": "count: runs >= 7"}
MNAME = {"P": "parity", "R": "round", "F": "far-out", "PR": "parity + round", "PF": "parity + far-out",
         "RF": "round + far-out", "PRF": "parity + round + far-out"}
CELL = {"doi_word|table": "DoI word count, table encoder", "doi_word|scan": "DoI word count, scanning encoder",
        "doi_letter|table": "DoI letter count, table encoder", "doi_letter|scan": "DoI letter count, scanning encoder",
        "book_word|table": "book word count, table", "book_word|scan": "book word count, scanning",
        "book_letter|table": "book letter count, table", "book_letter|scan": "book letter count, scanning"}

STATUS = "done; B1's genuine calls are explained by a parity habit, B1 part 2's by parity plus one far-out number; too weak to decide (2026-12-06)"

LANDED = """- **B1's calls under Hammer's tests are explained by a fabricator's preference for even numbers.** Against a \
fabrication null that shares B1's even share (59%; best-fitting habit model: parity, an odd number moved to an even \
neighbor 17–19% of the time), none of M8.38's 12 frozen tests calls B1 genuine at family-wise α = 0.01. The margin \
on the modulo discriminant is narrow (score 4.85 against a threshold of 4.89; p = 0.001 against the habit null, \
the per-test level being 0.0008). Every habit null that includes parity agrees; the three without parity (round \
numbers, far-out values, both) still call B1 genuine by modulo. So it is the even preference, not a round-number \
habit, that Hammer's modulo test was seeing.
- **B1 part 2 (`B1[206:]` and `B1[207:]`) is explained by parity plus one far-out value.** Its summary call (the \
single 2,906) goes away once a fabricator throws about 1.7% of numbers anywhere in 1313..3000; its modulo call goes \
away with the parity habit. Best-fitting model: parity + far-out; not called by any test.
- **Band for H259: too weak to decide.** Once fakes share these habits, Hammer's battery still calls 92% of M8.38's \
M3 genuine encodings genuine at B1's length (82% at part 2's), but only 40% (B1) and 7% / 6% (part 2) of the genuine \
encoders fitted to B1 part 2's shape. So the tests no longer separate a habit fabricator from a genuine encoder \
shaped like B1: B1 is not called, but that is not strong evidence that it is fabricated.
- **The even habit does not come from Beale's numbered DoI.** A genuine encoder on the DoI under Beale's numbering \
gives fewer even numbers, not more: the positions that carry the needed initials are 45% even when letters are \
weighted by English frequency. None of M8.38's 1,750 DoI-word-count encodings at B1's length reaches B1's 59% even \
(largest 95th percentile 52%), nor does any of 2,000 plain DoI encodings; B2 itself is 52.8% even. Genuine \
encodings on a period book reach 59% only with the table encoder and only 5%–6% of the time. The marker words (every \
tenth DoI word) can explain a multiple-of-10 preference, as in B2 (17% multiples of 10), but not the even \
preference. One part of B1's pattern is not reproduced by any habit model: 8.5% multiples of 20, which only 0.8% \
of parity-habit fakes and 4.8% of the fullest habit model's reach; it does not drive any test call.
"""

RESULT_NOTES = """**Reading.** B1 is not called against the best-fitting habit null (parity) nor against any habit null \
that includes parity (parity + round, parity + far-out, parity + round + far-out). It is still called by modulo (and \
the pooled discriminant and Hammer's moduli count) against round, far-out and round + far-out: those layers do not \
touch the even share, and the frozen modulo test keys on residue 2 first (M8.38 §6.1: z = 11.8 at m = 2). B1 part 2 \
and `B1[207:]` are called by summary against every habit null without the far-out layer and by modulo against \
every habit null without parity; the best-fitting null (parity + far-out) and the fullest one call neither.

Habit shares B1 still does not match under the best-fitting null: the share of parity-null sequences with at least \
B1's even share is 56%, multiples of 5 45%, of 10 8.9%, of 20 0.8% (fullest model: 54%, 88%, 50%, 4.8%). 41% of \
parity-null B1 sequences reach 95% of 2,906 (the fitted part-1 model already draws far numbers); for part 2 under \
parity + far-out, 37%.

**The DoI source comparison.** Shares of DoI-keyed genuine encodings at least as even as B1: 0% (DoI word count, \
both encoders; plain DoI encoder), 0%–0.7% (DoI letter count). For part 2 (59.6% even): 0%–0.1% DoI word count, 0% \
plain. A genuine DoI encoder would show B1's multiple-of-10 share often (table encoder: 15% of encodings at B1's \
length, 26% at part 2's; through the printed markers), but not its even preference.
"""

BAND_NOTES = """| target | best-fitting habit null | called? | power M3 / fitted genuine | band (H259) |
|---|---|---|---|---|
| B1 (520) | parity (q = 0.17 / 0.19) | no | 92% / 40% | too weak to decide |
| B1 part 2 = `B1[206:]` (314) | parity + far-out (q = 0.20, f = 0.017) | no | 82% / 7% | too weak to decide |
| `B1[207:]` (313) | parity + far-out (q = 0.20 / 0.19, f = 0.017 / 0.018) | no | 82% / 6% | too weak to decide |

Under the decision rule the calls M8.38 reported on B1 and B1 part 2 are explained by these habits. The band is \
set by the weaker control: Hammer's battery calls most M3 genuine encodings genuine against the habit nulls, but \
few of the genuine encoders fitted to B1 part 2's shape, so H259 is **too weak to decide**: B1's numbers fit a \
fabricator who prefers even numbers, and these tests cannot tell that fabricator from a genuine encoder of B1's \
shape. M8.38's band for B3 (closed) is unaffected. Coverage: the seven pre-specified habit layers on M8.38's two \
null kinds; M8.38's 12 tests; key length 1312.
"""

DEVIATIONS = """Interpretations fixed before the freeze (none after it):

- *Round layer.* The brief's "nearest multiple of 5 or 10" is implemented with two probabilities, r10 (nearest \
multiple of 10) and r5 (nearest multiple of 5), so both readings are inside one model. The fits put r5 at 0 for \
every target.
- *Count above 1312.* The base null's count is bimodal (64% of part-2 fakes have none, others dozens), so it enters \
the fit as the empirical probability of falling within ±w of the target's count, not as a Gaussian term. The four \
shares enter as a Gaussian synthetic likelihood.
- *Best-fitting model* is the smallest AIC (D + 2k over both base kinds). For B1 this is parity alone; parity + round \
and parity + round + far-out fit the shares slightly better but not by enough for their extra parameters. The \
result is the same under all three.
- *Fresh draws.* The habit nulls are built on new base draws (new seeds), not on M8.38's calibration sequences. \
M8.38's posterior cache is in its own folder; this workstream writes its posterior draws to \
`data/derived/b1_number_habits/post/`.
- *Controls.* As in M8.38, the fitted genuine control for B1 is the genuine encoders fitted to B1 part 2, run at \
B1's length. M8.38's planted controls were regenerated with its seeds for the habit-share comparison and checked \
against its frozen simulation file.
- *After the freeze, descriptive only:* the upper-tail shares in section 5 (B1's habit shares among DoI encodings \
and the habit nulls).
"""

CHANGE = """- A genuine encoder fitted to the whole of B1 (or to part 1) rather than to part 2: the 40% power for B1 comes from \
genuine encoders fitted to part 2's shape, which the battery separates poorly from habit fakes. A control the tests \
separate better would move B1's band.
- A test that sees what the parity habit does not reproduce: B1's 8.5% multiples of 20 (0.8% of parity-habit \
fakes). A pre-registered habit with a preference for multiples of 20 (or for the DoI's printed markers at 20, 40, \
...) and a test aimed at it would say whether that residue is a second habit or something else.
- A real hand-made sequence from 1820–1885 with a known maker (Hammer's CS, NS, HS card decks, if found) would show \
whether an even preference of 59% is a plausible human habit; `results/human_random.md`'s published benchmarks are \
digit habits, not parity.
- A key text whose numbering is itself even-heavy for common initials would reopen a genuine source for the habit; \
Beale's DoI is not one.
"""


def _j(name):
    p = OUT / name
    return json.loads(p.read_text()) if p.exists() else None


def pct(x):
    return "n/a" if x is None else f"{100 * x:.0f}%"


def pct1(x):
    return f"{100 * x:.1f}%"


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def fmt_params(p):
    return ", ".join(f"{k} = {v:.3f}" for k, v in p.items())


def shares_txt(s):
    return f"{pct1(s[0])} / {pct1(s[1])} / {pct1(s[2])} / {pct1(s[3])} / {s[4]:.1f}" if isinstance(s[4], float) \
        else f"{pct1(s[0])} / {pct1(s[1])} / {pct1(s[2])} / {pct1(s[3])} / {s[4]}"


def prereg(fz, fits, cal, src):
    L = [f"## 4. Pre-registration\n\nWritten {fz['frozen_at']} from `data/derived/b1_number_habits/frozen.json` and "
         f"committed before the real pass (`M8.41: threshold and control power frozen before the real pass`). "
         f"{fz['rule']} B1's habit shares (below) are inputs to the fit, as the brief allows.\n",
         f"**Decision rule.** {fz['decision']}\n",
         "### 4.1 Habit fits\n",
         "Habit shares are given as even / multiples of 5 / of 10 / of 20 / count above 1312. 'No habit' is "
         "M8.38's null itself (fresh draws). Parameters are per base kind (F_post; F_human). AIC = D + 2k summed "
         "over the two kinds.\n"]
    for t in TARGETS:
        ft = fits["targets"][t]
        rows = [["target", "", shares_txt(ft["target_shares"]), "", ""]]
        b = ft["base"]
        rows.append(["no habit", "", " ; ".join(shares_txt(b[k]["mu"] + [b[k]["count_mean"]]) for k in KINDS), "",
                     f"{ft['base_AIC']:.1f}"])
        for m, r in ft["models"].items():
            kk = r["kinds"]
            rows.append([MNAME[m] + (" **(best)**" if m == ft["best_model"] else ""),
                         " ; ".join(fmt_params(kk[k]["params"]) for k in KINDS),
                         " ; ".join(shares_txt(kk[k]["mu"] + [kk[k]["count_mean"]]) for k in KINDS),
                         " ; ".join(f"{kk[k]['p_count_window']:.2f}" for k in KINDS), f"{r['AIC']:.1f}"])
        L.append(f"**{TNAME[t]}** (count window ±{ft['count_window']}):\n")
        L.append(table(["model", "fitted parameters (F_post ; F_human)", "mean habit shares (F_post ; F_human)",
                        "P(count in window)", "AIC"], rows) + "\n")
    L.append("### 4.2 M8.38's frozen tests against the habit nulls\n")
    L.append("Share of 10,000 habit-null sequences called genuine by M8.38's frozen tests (its discriminants and "
             "thresholds unchanged; family-wise α = 0.01 over 12 tests). M8.38's own null gives 1% for 'any test' "
             "by construction.\n")
    for t in TARGETS:
        ct = cal["targets"][t]
        rows = []
        for m in MODELS:
            r = ct["models"][m]["call_rate_frozen38"]
            rows.append([MNAME[m]] + [pct(r[s]) for s in ("summary", "modulo", "all", "H_modulo")] +
                        [pct(ct["models"][m]["call_rate_frozen38_any"])] +
                        [pct(ct["models"][m]["call_rate_frozen38_by_kind"][k]["any"]) for k in KINDS])
        L.append(f"**{TNAME[t]}**:\n")
        L.append(table(["habit model", "summary", "modulo", "all pooled", "count: moduli", "any test",
                        "any (F_post)", "any (F_human)"], rows) + "\n")
    L.append("### 4.3 New family-wise thresholds from the habit nulls, and power\n")
    L.append("Thresholds at α = 0.01/12 per test on each habit null (the discriminants are M8.38's, unchanged; "
             "only the thresholds move). Power = share of M8.38's planted genuine encodings called genuine by any "
             "test at these thresholds: M3 encoders (4,000; DoI and period book, word and letter count, table and "
             "scanning encoders) / genuine encoders fitted to B1 part 2 (2,000). Band if not called = the weaker "
             "of the two.\n")
    for t in TARGETS:
        ct = cal["targets"][t]
        rows = []
        for m in MODELS:
            r = ct["models"][m]
            th = r["thr_familywise"]
            rows.append([MNAME[m] + (" **(best)**" if m == ct["best_model"] else ""),
                         f"{th['summary']:.2f}", f"{th['modulo']:.2f}", f"{th['all']:.2f}", th["H_modulo"],
                         pct(r["null_rate_any"]), f"{pct(r['power_M3_any'])} / {pct(r['power_gpost_any'])}",
                         f"{r['band_if_not_called']} ({pct(r['band_power'])})"])
        fp = ct["frozen38_power"]
        L.append(f"**{TNAME[t]}** (M8.38's thresholds: power {pct(fp['M3'])} / {pct(fp['gpost'])}):\n")
        L.append(table(["habit null", "thr summary", "thr modulo", "thr all", "thr count: moduli",
                        "null rate (any)", "power M3 / fitted genuine", "band if not called"], rows) + "\n")
    bm = {t: cal["targets"][t]["best_model"] for t in TARGETS}
    rows = []
    for s in TESTS:
        rows.append([SIG[s]] + [f"{pct(cal['targets'][t]['models'][bm[t]]['power_M3'][s])} / "
                                f"{pct(cal['targets'][t]['models'][bm[t]]['power_gpost'][s])}" for t in TARGETS])
    L.append("Per-test power at the best-fitting habit null's thresholds (M3 / fitted genuine):\n")
    L.append(table(["test"] + [f"{TNAME[t]}, {MNAME[bm[t]]}" for t in TARGETS], rows) + "\n")
    L.append(source_section(src))
    return "\n".join(L)


def source_section(src):
    L = ["### 4.4 Where the habit could come from (descriptive, frozen with the rest)\n"]
    dn = src["doi_numbering"]
    ap = dn["all_positions"]
    L.append(f"**Beale's DoI numbering** (1..{dn['n_words']}): of all positions {pct1(ap['even'])} are even, "
             f"{pct1(ap['mult5'])} multiples of 5, {pct1(ap['mult10'])} of 10, {pct1(ap['mult20'])} of 20. The "
             "printed markers (every tenth word up to 810) are the multiples of 10. Shares among the positions that "
             "carry the ten commonest initials:\n")
    rows = [[ch, r["words"], pct1(r["even"]), pct1(r["mult5"]), pct1(r["mult10"]), pct1(r["mult20"])]
            for ch, r in ((c, dn["per_initial"][c]) for c in dn["common_initials"])]
    L.append(table(["initial", "words", "even", "mult. of 5", "of 10", "of 20"], rows) + "\n")
    rows = [[nm, pct1(e["even"]), pct1(e["mult5"]), pct1(e["mult10"]), pct1(e["mult20"])]
            for nm, e in dn["uniform_choice_expected"].items()]
    L.append("Expected shares for an encoder that picks uniformly among the DoI words with the needed initial, "
             "letters weighted by English (Hammer's table) or by B2's plaintext:\n")
    L.append(table(["letter weights", "even", "mult. of 5", "of 10", "of 20"], rows) + "\n")
    for t in ("B2", "B3"):
        s = src[t]["shares"]
        L.append(f"- **{t}** ({src[t]['n']} numbers): {shares_txt(s)}"
                 + (f"; {pct1(src[t]['marker_share'])} of B2's numbers are printed marker words." if t == "B2" else "."))
    L.append("")
    for t in ("B1", "B1p2"):
        d = src[f"M3_controls_{t}"]
        rows = []
        for c in sorted(k for k in d if not k.startswith("_")):
            r = d[c]
            rows.append([CELL.get(c, c)] + [f"{pct1(r[k][1])} ({pct1(r[k][0])}–{pct1(r[k][2])})"
                                             for k in ("even", "mult5", "mult10", "mult20")] +
                        [f"{r['count_gt1312'][1]:.0f}"])
        r = src[f"plain_doi_{t}"]
        rows.append(["plain DoI word-count encoder (uniform choice, no habit)"] +
                    [f"{pct1(r[k][1])} ({pct1(r[k][0])}–{pct1(r[k][2])})" for k in ("even", "mult5", "mult10", "mult20")]
                    + [f"{r['count_gt1312'][1]:.0f}"])
        L.append(f"Habit shares of M8.38's planted genuine encodings at {TNAME[t]}'s shape (regenerated with its "
                 f"seeds; {d['_n_per_cell']} per cell), median (5–95%):\n")
        L.append(table(["encodings", "even", "mult. of 5", "of 10", "of 20", "count > 1312"], rows) + "\n")
    return "\n".join(L)


def result_section(fz, real):
    L = [f"## 5. Result (the real pass)\n\nScored {real['scored_at']}, after the freeze commit.\n"]
    for t in TARGETS:
        rt = real["targets"][t]
        rows = []
        for m in MODELS:
            r = rt["models"][m]
            rows.append([MNAME[m] + (" **(best)**" if m == rt["best_model"] else ""),
                         ", ".join(SIG[s] for s in r["called_by"]) or "none"] +
                        [f"{r['p_vs_habit_null'][s]:.4f}" for s in ("summary", "modulo", "all", "H_modulo")])
        sc = rt["scores"]
        L.append(f"**{TNAME[t]}**: scores summary {sc['summary']:.2f}, modulo {sc['modulo']:.2f}, all pooled "
                 f"{sc['all']:.2f}, significant moduli {sc['H_modulo']:.0f}. **{rt['decision'][0].upper() + rt['decision'][1:]}.**\n")
        L.append(table(["habit null", "called by (habit-null thresholds)", "p summary", "p modulo", "p all pooled",
                        "p count: moduli"], rows) + "\n")
    L.append("Share of M8.38's planted genuine encodings (by key and encoder) and of the plain DoI encoder whose "
             "habit share is at least the cipher's (descriptive, computed after the freeze):\n")
    for t, d in real["source_upper_tail"].items():
        rows = [[CELL.get(c, "plain DoI encoder (no habit)" if c == "plain_doi" else c)] +
                [pct1(v[k]) for k in ("even", "mult5", "mult10", "mult20")] for c, v in d.items()]
        L.append(f"**{TNAME[t]}**:\n")
        L.append(table(["encodings", "even ≥", "mult. 5 ≥", "mult. 10 ≥", "mult. 20 ≥"], rows) + "\n")
    if RESULT_NOTES:
        L.append(RESULT_NOTES)
    return "\n".join(L)


DESIGN = """## 2. Question

M8.38 found that Hammer's modulo test (and the pooled discriminant) calls B1 genuine against the project's fitted \
fabrication null, that B1 part 2 is called by the summary statistics and by modulo, and `B1[207:]` by summary \
only. B1 is 59% even and prefers multiples of 10 and 20; B1 part 2 holds one number, 2,906, far beyond the DoI's \
1,312 words. Do these calls survive a fabrication null that shares B1's number habits, and do the habits come from \
a person or from Beale's numbered DoI?

## 3. Design

Fixed before any B1 score (M8.41).

- **Habit layers** on M8.38's null (F_post: the fitted fabrication model; F_human: the same with the human digit \
layer of `results/human_random.md`; for B1 the fitted part-1 alphabet walk of `results/B1_fabrication_model.json` \
followed by F fitted to part 2), applied to fresh draws in the order far-out, parity, round: *far-out*, each number \
replaced with probability f by a uniform draw on 1313..3000; *parity*, each odd number moved to an even neighbor \
(x − 1 or x + 1) with probability q; *round*, each number moved to the nearest multiple of 10 with probability r10, \
else to the nearest multiple of 5 with probability r5. Seven models: P, R, F, PR, PF, RF, PRF. Every sequence is \
conditioned on the target's range exactly as M8.38's null was.
- **Fit, through the habit shares only** (even share, multiples of 5, of 10, of 20, count above 1312), never \
through Hammer's statistics. Per target and base kind, the simulated −2 log likelihood D = Mahalanobis distance \
of the four shares + ln det of their covariance − 2 ln P(count within ±w of the target's), w = max(1, 0.2 × count), \
minimized by coordinate search on shrinking grids with common random numbers (2,000 base sequences per kind). The \
count enters as an empirical probability because the base null's count above 1312 is bimodal (most part-2 fakes \
have none, some have dozens). Best-fitting model = smallest AIC (D + 2k, summed over the two kinds).
- **Frozen tests unchanged.** M8.38's 12 tests per target (8 shrinkage discriminants with its weights and \
thresholds, and Hammer's 4 counts) applied to 10,000 habit-null sequences per model per target (5,000 per base \
kind). M8.38's discriminant and simulation files are checked against the hashes in its `frozen.json`.
- **New thresholds.** Per habit model, each test's family-wise threshold at α = 0.01/12 on the habit null.
- **Power.** M8.38's planted genuine encodings (its 4,000 evaluation M3 encodings and 2,000 fitted genuine \
encodings per target, read from its frozen simulation files) scored at the new thresholds; any-test power; band \
by the weaker of the two, as in M8.38.
- **Source of the habit.** The same shares in B2, in M8.38's planted genuine encodings regenerated with its seeds \
(by key and encoder: DoI by word count under Beale's numbering, DoI by letter count, a period book), in a plain DoI \
word-count encoder with no number habit (uniform choice among the words with the needed initial), and in the DoI's \
own numbering (which positions carry the common initials).
- Targets: B1 (520), B1 part 2 = `B1[206:]` (314), `B1[207:]` (313, boundary check). Key length 1312.
"""


def report():
    fz, fits, cal, src, real = _j("frozen.json"), _j("fits.json"), _j("calib.json"), _j("source.json"), _j("real.json")
    status = STATUS if (real and STATUS) else "pre-registered; real pass not yet run (2026-12-06)"
    parts = [f"# B1's number habits and Hammer's tests (M8.41; ledger H259)\n\nStatus: {status}\n"]
    parts.append("## 1. Where we landed\n\n" + (LANDED if (real and LANDED) else
                 "Fits, thresholds and power are frozen below; B1, B1 part 2 and `B1[207:]` have not been scored "
                 "against the habit nulls.") + "\n")
    parts.append(DESIGN)
    parts.append(prereg(fz, fits, cal, src))
    if real:
        parts.append(result_section(fz, real))
        if BAND_NOTES:
            parts.append("## 6. Band\n\n" + BAND_NOTES + "\n")
    parts.append("## 7. Deviations\n\n" + (DEVIATIONS or "None so far.") + "\n")
    if CHANGE:
        parts.append("## 8. What would change the verdict\n\n" + CHANGE + "\n")
    parts.append("## Files\n\n- Code: `beale/m841_b1_habits.py` (runner), `beale/m841_report.py` (this report).\n"
                 "- Data: `data/derived/b1_number_habits/` (`base/` pools, `fits.json`, `sims/`, `calib.json`, "
                 "`source.json`, `frozen.json`, `real.json`, `run.log`).\n"
                 "- Rebuild: `NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m841_b1_habits base|fit|sims|calib|source`, "
                 "then `freeze`, commit, `score`, `report`.\n")
    RES_MD.write_text("\n".join(parts))
    RES_JSON.write_text(json.dumps({"workstream": "M8.41", "ledger": "H259", "status": status, "frozen": fz,
                                    "fits": fits, "calib": cal, "source": src, "real": real}, indent=1))


if __name__ == "__main__":
    report()
