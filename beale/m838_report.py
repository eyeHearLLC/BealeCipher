"""M8.38 report: results/hammer_replication.{md,json} from data/derived/hammer_replication/*.json.

Before the real pass (no real.json yet) the report carries the design and the pre-registration only; after it, the
result, the bands and the verdict. The pre-registration section is rendered from frozen.json, which the real pass
never changes, so its text is the same in both versions.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from beale.m838_hammer import (HAMMER_READ, KEYS, OUT, RES_JSON, RES_MD, SIGNATURES, TNAME, N_TESTS)  # noqa: E402

SIG_NAME = {"summary": "N, mean, sigma, range", "runs": "runs up and down by length",
            "logsort": "logarithmic sort fit (A, B, S)", "autoreg": "autoregression (frame ANOVA and ACF, lags 2-30)",
            "kasiski": "Kasiski divisors 2-36", "modulo": "modulo reductions 2-25",
            "mod26_cross": "mod-26 and cross-sum chi-square vs English", "all": "all of the above pooled",
            "H_autoreg": "Hammer's count: significant frame sizes", "H_kasiski": "Hammer's count: significant divisors",
            "H_modulo": "Hammer's count: significant moduli", "H_runs7": "Hammer's count: runs of length >= 7"}
KEYNAME = {"doi_word": "DoI, word count", "doi_letter": "DoI, letter count", "book_word": "period book, word count",
           "book_letter": "period book, letter count"}


def _j(p):
    p = OUT / p
    return json.loads(p.read_text()) if p.exists() else None


def pct(x):
    return "n/a" if x is None else f"{100 * x:.0f}%"


def f2(x):
    return "n/a" if x is None else f"{x:.2f}"


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def list_s(v):
    return ", ".join(str(x) for x in v) if v else "none"


# ------------------------------------------------------------------ sections
def sec_printed(pr, rep):
    L = ["## 2. What Hammer printed (step 0)", "",
         "The NSA copy (`data/raw/nsa_zip/Beale Papers/doc656733.pdf`, 41 pages) holds three documents: Hammer's paper "
         "(pp. 1–23), committee papers of 1967–70 (pp. 24–34: Mellen's letter, Memorandum #5, Nelson's letters, the "
         "minutes of 7 March 1970) and Hammer's \"How did TJB encode B2?\" (*Cryptologia* 3(1), January 1979; pp. "
         "35–41, Tables I–III). Every page was rendered at 300 dpi and read with tesseract (psm 4) from the shell "
         "(`data/derived/hammer_replication/ocr/`); every table cell was then read by eye from the page images. "
         "The transcription is `data/derived/hammer_replication/hammer_printed.json` (source: `beale/m838_printed.py`), "
         "with page numbers.", "",
         "- **Table 1** (p. 16): the fourteen keytexts of Table 3 — four Latin and eight English Magna Carta versions, "
         "Beale's DoI (1,322 words, 6,527 letters) and a 1968 essay of Hammer's (522 words). The Magna Carta keytexts "
         "are short: 180 to 692 words, i.e. only the preamble and the first chapters.",
         "- **Table 2** (p. 18): every CRYPTA statistic for B1, B2, B3, RS, PS, HS, CS, NS, S1, S2, S3.",
         "- **Table 3** (p. 20): average chi-square of the pseudotexts' letter frequencies against English, for each "
         "keytext and Methods I–IV, for B1, B2, B3 and PS. The right edge of PS Method IV is cut off in the scan.",
         "- **Cryptologia Table I** (p. 36): letter counts of the DoI's word initials (1,323 words) and of B2's "
         "plaintext, and Hammer's \"standard English\" frequencies. These frequencies are the reference used for every "
         "chi-square here.",
         "- **Cryptologia Table II** (p. 38): B2's distinct numbers per plaintext letter with even/odd counts (95 even, "
         "84 odd, 179 distinct).", "",
         "**The CS, NS and HS numbers are not printed anywhere in the file.** Caldwell's and Nelson's \"personalized "
         "random\" codes were punched onto cards from their manuscripts (p. 9) and Hammer's own hand encoding exists "
         "only as the first 68 letters of its cleartext (p. 13). The file has no data appendix: the table of contents "
         "lists Appendix 9.1–9.4 (the three ciphers and the DoI), and those pages are not in the NSA copy. So these "
         "1968 hand-made sequences cannot join `results/human_random.md`'s benchmarks; only their printed statistics "
         "are reported (Table 2 columns HS, CS, NS).", ""]
    return L


def sec_reproduce(rep):
    t2 = rep["table2"]
    L = ["## 3. Printed versus recomputed (step 1)", "",
         "Each statistic was rebuilt from Hammer's description (`beale/m838_stats.py`) and checked first on B2 and on "
         "simulated sets, then on B1 and B3. **B1's and B3's printed values were public long before this design**, "
         "so agreement on them is a check of the reimplementation, not evidence about the ciphers. No null rank of "
         "B1 or B3 was computed in this step.", ""]
    rows = []
    for t in ("B1", "B2", "B3"):
        p, o = t2[t]["printed"], t2[t]["ours"]
        rows.append([t, f"{p['N']} / {o['N']}", f"{p['mean']} / {o['mean']}", f"{p['sigma']} / {o['sigma']}",
                     f"{p['range']} / {o['range']}",
                     f"{p['logsort_A']}, {p['logsort_B']}, {p['logsort_S']} / {o['logsort_A']}, {o['logsort_B']}, "
                     f"{o['logsort_S']}",
                     f"{list_s(p['autoregression'])} / {list_s(o['autoregression'])}",
                     f"{list_s(p['kasiski'])} / {list_s(o['kasiski'])}",
                     f"{list_s(p['modulo'])} / {list_s(o['modulo'])}"])
    L.append(table(["cipher", "N", "mean", "sigma", "range", "log sort fit A, B, S", "autoregression",
                    "Kasiski", "modulo"], rows))
    L += ["", "Printed / recomputed. Runs up/down by length (printed / ours):", ""]
    rr = []
    for t in ("B1", "B2", "B3"):
        p, o = t2[t]["printed"]["runs"], t2[t]["ours"]["runs"]
        rr.append([t] + [f"{p[i] or '0/0'} / {o[i]}" for i in range(9)])
    L.append(table(["cipher"] + [str(i) for i in range(1, 10)], rr))
    t3 = rep["table3_line13"]
    L += ["", "Table 3, line 13 (Beale's DoI as keytext), average chi-square per method (printed / ours) and the "
          "I/III ratio:", ""]
    rows = []
    for t in ("B1", "B2", "B3"):
        p, o = t3[t]["printed"], t3[t]["ours"]
        rows.append([t] + [f"{p[m]} / {o[m]:.0f}" for m in ("I", "II", "III", "IV")] +
                    [f"{t3[t]['ratio_I_III']['printed']} / {t3[t]['ratio_I_III']['ours']}"])
    rows.append(["PS (simulated, exponential mean 285)", "", "", "", "",
                 f"{t3['PS_sim']['printed_ratio']} / {t3['PS_sim']['ours_median']} (5–95%: "
                 f"{t3['PS_sim']['ours_5_95'][0]}–{t3['PS_sim']['ours_5_95'][1]})"])
    L.append(table(["cipher", "I", "II", "III", "IV", "I/III"], rows))
    ks = t3["B2"]["known_solution_chi2"]
    L += ["", f"B2's known solution (Method I, lag 0): printed chi-square {ks['printed']}, ours {ks['ours_lag0']}.", ""]
    sim = rep["simulated"]
    L += ["Simulated benchmarks against Hammer's printed columns (median and 5–95% range over 300 replicates):", ""]
    rows = []
    for k in ("RS", "PS", "S1", "S2", "S3"):
        s, p = sim[k]["summary"], sim[k]["printed"]
        rows.append([k, sim[k]["how"], f"{p['mean']} / {s['mean'][0]:.0f}", f"{p['sigma']} / {s['sigma'][0]:.0f}",
                     f"{p['logsort_A']}, {p['logsort_B']}, {p['logsort_S']} / {s['logsort_A'][0]:.3f}, "
                     f"{s['logsort_B'][0]:.3f}, {s['logsort_S'][0]:.3f}",
                     f"{len(p['modulo'])} / {s['modulo_count'][0]:.0f} ({s['modulo_count'][1]}–{s['modulo_count'][2]})",
                     f"{len(p['autoregression'])} / {s['autoregression_count'][0]:.0f} "
                     f"({s['autoregression_count'][1]}–{s['autoregression_count'][2]})"])
    L.append(table(["set", "simulated as", "mean", "sigma", "log sort A, B, S", "# moduli", "# cycles"], rows))
    c1, c2 = rep["cryptologia_table_I"], rep["cryptologia_table_II"]
    L += ["", "**How the differences arise.**", "",
          "- *Runs, log sort fit, modulo:* B1's runs and log sort fit reproduce exactly; B1's moduli differ by one "
          "(23), B3's moduli exactly. B3's small differences (runs 76/113 vs 78/113, mean 154.3 vs 153, A 0.294 vs "
          "0.327) and B2's (mean 160.9 vs 162, sigma 199.5 vs 202, max 1005 vs 994) are transcription: Hammer's B2 is "
          "George Hart's corrected B2. Cryptologia Table II shows it number by number: where our B2 has 194, 485, 486, "
          "511, 548, 575, 603, 620, 807, 811, 1005, Hammer's has 193, 495, 496, 520, 557, 584, 612, 629, 818, 822 (882 "
          "in the table), 994 — Hart's −1, +10, +9, +11 and −11 corrections (p. 40). The emended B2 used here is the "
          f"1885 printing. Distinct numbers {c2['distinct']['printed']} printed vs {c2['distinct']['ours']} ours; even/odd "
          f"{c2['even_odd']['printed']} vs {c2['even_odd']['ours']}.",
          f"- *Keytext:* Hammer's DoI has 1,322 (Table 1) or 1,323 (Cryptologia Table I) words and 6,527 letters; "
          f"Beale's numbering, which B2 confirms, ends at 1,312 ({c1['DOI_total']['ours']} words here, 6,474 letters). "
          "His initial counts differ from ours in ten letters by one to three words. Method I chi-squares are 5–10% "
          "lower here because of that and of the B2 transcription; the known solution's 69.7 against his 73 is the "
          "same effect. The printed B1 pseudotexts (p. 12–13) match ours letter for letter at the start and drift "
          "where his longer DoI shifts the numbering.",
          "- *Readings that reproduce:* runs = maximal same-sign stretches, length in steps; log sort fit = least "
          "squares of ln x(r) on ln r, A = e^intercept, S = residual sd in ln units; modulo = chi-square of x mod m "
          "against uniform at α = 0.005 (his α is not printed; 0.005 matches B3 exactly and B1 to one modulus); "
          "Kasiski = distances from each number to its next occurrence, binomial excess at α = 0.05 (B1 none, B2 "
          "7, B3 19 of his 14, 19).",
          "- *Autoregression does not reproduce.* Frame ANOVA by position (his description: \"averages and standard "
          "deviations ... for each frame position\"), autocorrelation, partial autocorrelation and a periodogram, on "
          "raw, log, rank and differenced data, at several α, none gives B2's 3, 5, 17, B1's 16 or B3's 3, 5, 11, 17. "
          "Cycles of 3, 5 and 17 recur in B2, B3, HS, S2 and NS, sets made in quite different ways, which suggests a "
          "property of his program rather than of the data. Both the frame-ANOVA and the ACF readings are kept as "
          "features in step 2, so the signature gets every chance.",
          "- *Simulations:* RS is uniform 1–546 (mean 270, sigma 157 reproduce); PS is exponential, not Poisson "
          "(sigma ≈ mean), and its log sort fit reproduces. S1–S3 rebuilt from his CRYPTS description on period "
          "English reproduce his S1 modulo count (22) and the log sort slopes; S1's printed sigma 1120 is a misprint.",
          ""]
    return L


def sec_design():
    return ["## 4. Design (steps 2–4)", "",
            "**Targets.** B1 (520), B1 part 2 = `B1[206:]` (314), `B1[207:]` (313, boundary check), B3 (618); B2 (763) "
            "as the known genuine check. Key length named: Beale's DoI numbering ends at 1312.", "",
            "**Fabricated null (per target).** Posterior-predictive sequences of the project's fitted fabrication model "
            "F (`results/B3_fabrication_model.md`; fitted to B3 for B3, to `B1[206:]` for the part-2 targets; for B1, "
            "the fitted part-1 alphabet-walk model of `results/B1_fabrication_model.md` followed by F fitted to part "
            "2; for B2, F fitted to B3 run at B2's length), half of them with the published-strength human digit layer "
            "of `results/human_random.md`. Every set (null and controls) is conditioned on the target's range: a "
            "sequence whose largest number exceeds the target's is redrawn. 1,500 + 1,500 sequences train the "
            "discriminants; 10,000 + 10,000 set the thresholds.", "",
            "**Planted controls (genuine).** M3 encoders with English plaintext from the 31-book period corpus: the "
            "B2-like table encoder and the scanning encoder, parameters from M3's priors, on four keys — Beale's DoI by "
            "word count (Beale's numbering) and by letter count, and a period book by word count and by letter count — "
            "with the key cut at the target's largest number and 1% off-by-one slips. 3,000 train, 4,000 evaluate "
            "(500 per key × encoder). A second, harder control: the four genuine encoders of "
            "`results/B3_fabrication_model.md` fitted to the target (2,000), which match the cipher's coarse shape "
            "the way F does.", "",
            "**Signatures (step 2).** For each of Hammer's signatures, the family is every statistic × lag × modulus × "
            "divisor he reports, taken as continuous values (runs counts by length 1–9; A, B, S; F for each frame 2–30 "
            "and the autocorrelation at lags 2–30; Kasiski excess for divisors 2–36; chi-square for moduli 2–25; mod-26 "
            "and cross-sum chi-square against English). Each family is collapsed into one score by a shrinkage linear "
            "discriminant trained to separate genuine from fabricated (the most generous use of his statistics), and "
            "four of his own counts (significant frames, divisors, moduli, runs ≥ 7) are tested as he read them, more "
            f"= \"real\". That is {N_TESTS} tests per target; each is set at α = 0.01/{N_TESTS} on the fabricated null, "
            "so the family-wise α per target is 0.01. Power = share of genuine controls called \"real\".", "",
            "**The letter-counting inference (step 3).** Hammer's statistic: mean chi-square of Method I (word "
            "initials, lags −5..+5) over mean chi-square of Method III (letters without spaces, lags −10..+10), both "
            "on Beale's DoI. Null: the same fabricated sets. Planted: the same controls by key (the relevant ones are "
            "letter- and word-count encodings on an *unknown English book*, since the DoI does not decode B1 or B3). "
            "Threshold at the null's 1 − 0.01/3 quantile (three ciphers). Power = book-letter-count plants above it; "
            "specificity check = book-word-count plants above it. A ratio is a function of the multiset of numbers "
            "only: shuffling a cipher's order cannot change it, so the order-shuffle null is degenerate for this "
            "statistic and is not used.", "",
            "**H255 and the \"not Latin\" rule (step 4).** See section 7.", ""]


def sec_prereg(fz, h):
    L = ["## 5. Pre-registration", "",
         f"Written {fz['frozen_at']} from `data/derived/hammer_replication/frozen.json`, before any null rank, "
         "p-value or band of B1, B1 part 2 or B3 was computed, and committed before the real pass "
         "(`M8.38: threshold and control power frozen before the real pass`). " + fz["rule"], "",
         "**Decision rules.**", "",
         "- H254 (i), \"for real\": " + fz["decision_H254_1"],
         "- H254 (ii), letter counting: " + fz["decision_H254_2"],
         "- H254 (iii), not Latin: a cipher is \"called Latin\" by Hammer's comparison if D (mean chi-square over the "
         "Latin keytexts minus that over the English keytexts) falls below the 1% quantile of D for English-key plants; "
         "power = share of Latin-key plants called Latin. Hammer's own rule (D > 0 means \"not Latin\") is reported "
         "beside it.",
         "- H255: a hit is a family-maximum z at or above the frozen threshold, in either scan family; a hit then goes "
         "through `results/acceptance_rule.md` A1–A7 before anyone calls it a find. Band if no hit: by the weaker of "
         "the two families' mean planted power.", "",
         "**Step 2: power of each signature to call a genuine encoding \"real\" against the fabricated null** "
         f"(family-wise threshold, α = 0.01/{fz['n_tests_per_target']} per test):", ""]
    targets_ = [t for t in ("B1", "B1p2", "B1p2_207", "B3", "B2") if t in fz["targets"]]
    rows = []
    for s in SIGNATURES + HAMMER_READ:
        row = [SIG_NAME[s]]
        for t in targets_:
            r = fz["targets"][t]["signatures"][s]
            row.append(f"{pct(r['power_familywise'])} / {pct(r.get('power_gpost_familywise'))}")
        rows.append(row)
    rows.append(["**any signature**"] + [f"**{pct(fz['targets'][t]['any_signature']['power_M3'])} / "
                                         f"{pct(fz['targets'][t]['any_signature']['power_gpost'])}**" for t in targets_])
    rows.append(["null rate (any signature)"] + [pct(fz["targets"][t]["any_signature"]["null_rate"]) for t in targets_])
    rows.append(["band if not called real"] + [f"{fz['targets'][t]['band_if_not_called']} "
                                               f"({pct(fz['targets'][t]['band_power'])})" for t in targets_])
    L.append(table(["signature"] + [TNAME[t] for t in targets_], rows))
    L += ["", "Each cell: power against the M3 controls / against the fitted genuine encoders. The band uses the "
          "weaker of the two.", "", "**Step 3: the I/III ratio** (threshold = fabricated null's 1 − 0.01/3 quantile):",
          ""]
    rows = []
    for t in targets_:
        r = fz["targets"][t]["ratio"]
        rows.append([TNAME[t], f2(r["null_thr_familywise_3targets"]), pct(r["power_book_letter_familywise"]),
                     pct(r["false_rate_book_word_familywise"]), f2(r["discrimination"]),
                     fz["targets"][t]["ratio_band_if_not_exceeded"]])
    L.append(table(["target", "threshold", "power (book, letter count)", "book word-count plants above",
                    "discrimination", "band if not exceeded"], rows))
    if "h255" in fz:
        L += ["", "**Step 4 (H255) and the \"not Latin\" rule:**", ""]
        rows = []
        for t, r in fz["h255"].items():
            rows.append([TNAME[t], f"{r['protocol_thr']:.2f}", f"{pct(r['protocol_power_mean'])} (min "
                         f"{pct(r['protocol_power_min'])})", f"{r['slide_thr']:.2f}",
                         f"{pct(r['slide_power_mean'])} (min {pct(r['slide_power_min'])})", r["band_if_no_hit"],
                         f"{pct(r['latin_rule']['I']['power_call_latin'])} / "
                         f"{pct(r['latin_rule']['III']['power_call_latin'])}"])
        L.append(table(["target", "Hammer protocol: z threshold", "power", "sliding scans: z threshold", "power",
                        "band if no hit", "power to call a Latin key Latin (I / III)"], rows))
    L.append("")
    return L


def report():
    pr, rep, cal, fz, real = _j("hammer_printed.json"), _j("reproduce.json"), _j("calib.json"), _j("frozen.json"), \
        _j("real.json")
    h, hr = _j("h255_calib.json"), _j("h255_real.json")
    from beale import m838_report_text as RT
    md = RT.render(pr, rep, cal, fz, real, h, hr, sec_printed, sec_reproduce, sec_design, sec_prereg, table, pct, f2)
    RES_MD.write_text(md)
    js = {"status": RT.status(real), "printed": "data/derived/hammer_replication/hammer_printed.json",
          "reproduce": rep, "calibration": cal, "frozen": fz, "real": real, "h255_calibration": h, "h255_real": hr,
          "posthoc": _j("posthoc.json")}
    RES_JSON.write_text(json.dumps(js, indent=1))
    print("report written")


if __name__ == "__main__":
    report()
