"""M8.31 report writer: results/nelson_replication.{md,json} from data/derived/nelson_replication/.

Called by `.venv/bin/python -I beale/m831_nelson.py report`. Before the real pass (no real.json) it writes the
pre-registration only; after it, the full report.
"""
import json
import subprocess
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data/derived/nelson_replication"
RES_MD = ROOT / "results/nelson_replication.md"
RES_JSON = ROOT / "results/nelson_replication.json"
TARGETS = ["B1", "B1p2", "B3", "B1p2_207"]
TN = {"B1": "B1 (520)", "B1p2": "B1 part 2 = B1[206:] (314)", "B3": "B3 (618)", "B1p2_207": "B1[207:] (313)"}
PG_IDS = {10893: "N1", 10895: "N1", 10919: "N1", 3011: "N8", 28287: "N8", 82: "N9", 8419: "N12", 16565: "N12",
          52663: "N14", 3743: "N15", 147: "N15", 20: "N16", 26: "N16"}
IA_IDS = {"earlyhistoryofun00cabe": "N2", "lettersbritishs00wirtgoog": "N4", "lettersbritishs04wirtgoog": "N4",
          "sketchesoflifechara00wirt": "N5", "sketchesoflifech00wirt3": "N5", "sketcheslifeand07wirtgoog": "N5"}


def band(p):
    return "closed" if p >= 0.8 else ("evidence against" if p >= 0.5 else "too weak to decide")


def prior_scans():
    pg = {}
    for ln in open(ROOT / "data/derived/gutenberg_scan/results.jsonl"):
        r = json.loads(ln)
        if r.get("id") in PG_IDS and r.get("status") == "ok":
            pg[r["id"]] = {"title": r["title"], "n_words": r["n_words"],
                           "quad_z": {k: (v or {}).get("z") for k, v in (r.get("quad") or {}).items()}}
    ia = {}
    for ln in open(ROOT / "data/derived/period_corpora/h097_ia/results.jsonl"):
        r = json.loads(ln)
        if r.get("id") in IA_IDS:
            ia[r["id"]] = {"n_words": r["n_words"], "quad_z": r.get("quad"), "letters_z": r.get("letters"),
                           "quad_hs_z": r.get("quad_hs")}
    dc = json.loads((ROOT / "results/doi_closure.json").read_text())
    f5 = {t: {"T": dc["real"]["F5"][t]["T"], "p_familywise": dc["real"]["F5"][t]["p_familywise"],
              "threshold": dc["calibration"]["F5"][t]["thr99"], "power": dc["calibration"]["F5"][t]["power"],
              "power_p1": dc["calibration"]["F5"][t]["power_by_group"]["p=1"]["power"]}
          for t in ("B1", "B1p2", "B3", "B1p2_207")}
    return pg, ia, f5


def fmt(x, nd=2):
    if x is None:
        return "–"
    if isinstance(x, float):
        return f"{x:.{nd}f}"
    return str(x)


def git_freeze():
    r = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%h %cI %s", "--",
                        str(OUT / "frozen.json")], capture_output=True, text=True)
    return r.stdout.strip()


def h244_summary(fr):
    rows = []
    tot = {t: [0, 0] for t in ("B3", "B1", "B1p2")}
    for key, rec in fr["H244"].items():
        if "B3" not in rec:
            continue
        rows.append((key, rec))
        for t in tot:
            tot[t][0] += sum(z >= 7.0 for z in rec[t]["z"])
            tot[t][1] += len(rec[t]["z"])
    return rows, {t: round(a / b, 3) for t, (a, b) in tot.items()}


def proto_summary(fr, tgt):
    """Protocol power summarized per group of samples (N1, N2, N4, N5, N8, N9, N11)."""
    g = {}
    for row in fr["protocol"][tgt]["per_sample"]:
        grp = row["name"].split()[0]
        if "IX" in row["name"]:
            grp = "N4 IX"
        d = g.setdefault(grp, {"n": 0, "L": set(), "share_real": [], "b2_score": [], "b2_eye": [], "m_score": [],
                               "m_eye": [], "b2_share": [], "b2_acc": []})
        d["n"] += 1
        d["L"].add(row["L"])
        d["share_real"].append(row["share_real"])
        d["b2_score"].append(row["b2like"]["power_by_score"])
        d["b2_eye"].append(row["b2like"]["power_by_eye"])
        d["m_score"].append(row["matched"]["power_by_score"])
        d["m_eye"].append(row["matched"]["power_by_eye"])
        d["b2_share"].append(row["b2like"]["share_defined"])
        d["b2_acc"].append(row["b2like"]["acc_defined"])
    out = {}
    for k, d in g.items():
        m = lambda v: round(sum(v) / len(v), 3)  # noqa: E731
        out[k] = {"n_samples": d["n"], "L": sorted(d["L"]), "share_real": m(d["share_real"]),
                  "b2like_share_defined": m(d["b2_share"]), "b2like_by_score": m(d["b2_score"]),
                  "b2like_by_eye": m(d["b2_eye"]), "matched_by_score": m(d["m_score"]), "matched_by_eye": m(d["m_eye"])}
    return out


GROUP_NAMES = {"N1": "N1 messages, first 300 words (30)", "N2": "N2 Jefferson's report, 289 (2)",
               "N4": "N4 British Spy letters, 300 (6)", "N4 IX": "N4 British Spy Letter IX, 2,560 (1)",
               "N5": "N5 Patrick Henry preface, 300 (2)", "N8": "N8 Lady of the Lake cantos, 200 (2)",
               "N9": "N9 Ivanhoe ch. I, 200 (1)", "N11": "N11 DoI restarts (Hart), 300 (18)"}


def write_report():
    pj = json.loads((OUT / "prep.json").read_text())
    fr = json.loads((OUT / "frozen.json").read_text())
    real = json.loads((OUT / "real.json").read_text()) if (OUT / "real.json").exists() else None
    pg, ia, f5 = prior_scans()
    h244_rows, h244_pow = h244_summary(fr)
    proto = {t: proto_summary(fr, t) for t in TARGETS}
    frz = git_freeze()
    today = datetime.now().strftime("%Y-%m-%d")
    L = []
    A = L.append
    if real is None:
        A(f"Status: thresholds and control power frozen, real pass not yet run ({today})")
    else:
        A(f"Status: done ({today}); no find; bands below")
    A("")
    A("# M8.31 Carl Nelson's key tests, replicated and extended (H244 held part, H245, H246)")
    A("")
    A("Code: `beale/m831_nelson.py` (streams, kernels, nulls, controls, real pass), `beale/m831_report.py` (this report). "
      "Data: `data/derived/nelson_replication/` (`prep.json`, `streams.npz`, `null_*.npy`, `ctrl_*.json`, `h244_power.json`, "
      "`vowel_null.json`, `frozen.json`, `real.json`, `run.log`). Numbers: `results/nelson_replication.json`.")
    A("")

    # ------------------------------------------------------------------ where we landed
    if real is not None:
        A("## Where we landed")
        A("")
        for key, nm in (("H245", "H245 (Jefferson's 1821 report, every start and Nelson's rotations)"),
                        ("H246", "H246 (the DoI recounted from a restart word, the new cells)")):
            A(f"- **{nm}: no find.** " + "; ".join(
                f"{TN[t]}: T {real[key][t]['T']:.2f} vs {fr[key][t]['threshold_T']:.2f}, power {fr[key][t]['power']:.2f}, "
                f"**{band(fr[key][t]['power'])}**" for t in TARGETS) + ".")
        A(f"- **H244, the held texts: no find, {band(min(h244_pow.values()))} (whole B1 with the usual caveat, below).** The frozen sliding scan (z ≥ 7.0) finds a "
          f"B2-like key with 10% of numbers replaced, planted at a random start of each held N-text, "
          f"{h244_pow['B3']:.2f} (B3), {h244_pow['B1']:.2f} (B1), {h244_pow['B1p2']:.2f} (B1 part 2) of the time; "
          f"the earlier real scans of these texts peaked at z {max_real_z(pg, ia):.2f}.")
        pr = real["protocol"]
        A("- **Nelson's samples were long enough; his single start was the limit.** " + protocol_verdict(fr, proto))
        A("- **Attachment IV is Jefferson's report of 29 Nov 1821** (Cabell 1856, App. no. III): "
          f"{pj['attachment_iv_alignment']['agree']} of Nelson's 289 initials line up with Cabell's text in order. "
          "Six of the other ten are where Cabell prints dollar figures: Nelson's copy had words there (S T D for "
          "'$60,000', read as 'sixty thousand dollars'). The other four are three units with no word in Cabell (after "
          "'incurred') and one extra unit; Nelson also lacks three of Cabell's words ('next', 'and', 'them').")
        A("- **Nelson's vowel impression is what an unrelated text gives.** " + vowel_line(fr, real))
        A("- No real cipher crosses any threshold in this workstream, so nothing goes to the A2 held-out-halves test.")
        A("")

    # ------------------------------------------------------------------ question
    A("## Question")
    A("")
    A("Carl W. Nelson Jr. reported key tests to the Beale Cyphers Study Committee on 7 Mar 1970 and 15 Apr 1972 "
      "(NSA DOC656725, DOC656726). He keyed B1 and B3 to 200–300-word samples numbered from their first word, "
      "decoded by hand and judged the results by eye. Three questions: (1) where the texts are held, does a full search "
      "(every start, both directions, word and letter counts) find a key (H244 held part)? (2) Does Jefferson's report "
      "of 1821, which Nelson thought gave English-like vowels when rotated one word, key B1 or B3 (H245)? (3) Does the "
      "Declaration recounted from a restart word, as Nelson tried from 994 'sexes' and 822 'fundamentally', key them (H246)? "
      "And could Nelson's own protocol have seen a key at all?")
    A("")

    # ------------------------------------------------------------------ design
    A("## Design")
    A("")
    A("**Shared conventions.** Targets B1 (520), B1 part 2 = `B1[206:]` (314), B3 (618) and the boundary check "
      "`B1[207:]` (313). A decode drops undefined letters and is scored by its mean quadgram log10-probability "
      "(`beale.m6_keysearch.P4`; English about −4.2, word-initial noise about −6.7), at least 20 letters. "
      "Family-wise α = 0.01: every variant is standardized against order-shuffled copies of the same cipher "
      "(tail-matched and cross-fitted, `doi_closure.model_from`, imported unchanged), the family statistic T is the "
      "maximum over the family, and the threshold is the 99th percentile of T over the shuffles. "
      "Plants are English passages of the period corpus (`doi_closure.plaintext`) encoded B2-like: homophone of rank r "
      "chosen with weight exp(−0.17 r), 1% of numbers off by one, numbers up to the target's own maximum. "
      "Bands follow `results/acceptance_rule.md` C (control found ≥ 80% closed, 50–80% evidence against, < 50% too weak).")
    A("")
    A("**(B) Nelson's protocol.** 62 samples rebuilt from held copies: N1 the first 300 words of each of the 30 inaugural "
      "and annual messages of Jefferson, Madison and Monroe (Richardson's *Compilation*, PG 10893, 10895, 10919; body text "
      "after the dateline and salutation); N2 Nelson's 289 initials as he wrote them, and the first 289 words of the report "
      "in Cabell; N4 British Spy Letters I, II, III, V, VII, X (300 words) and IX (2,560), 5th Lucas edition; N5 the "
      "Preface of *Patrick Henry* (1817), words 1–300 and 301–600; N8 *Lady of the Lake* Cantos I and II (200); N9 "
      "*Ivanhoe* ch. I (200); N11 300-unit recounts of the DoI in Hart's numbering from 994 and 822 (words) and from "
      "'sexes' (letters), forwards and backwards, shifted −1, 0, +1. Key = the sample's initials numbered from 1; numbers "
      "beyond the sample are undefined. Two statistics per sample: the quadgram score with gaps dropped, and a gap-aware "
      "score (quadgrams only over runs of four consecutive defined numbers, what a reader actually sees). "
      f"Null: {fr['settings']['n_null']['B']} order-shuffled copies of each target. *Judged by eye* = either statistic above "
      "its own null 99th percentile for that sample (one test, no correction). *Judged by score* = the family maximum "
      "over all 62 samples × 2 statistics above its 99th percentile. Plants: the key is the text that starts at the "
      f"sample's first word and runs on (so a true key's numbers can exceed the sample); {fr['settings']['r_ctrl_b']} plants "
      "per sample and target with the B2-like encoder, and as many with a *matched* encoder whose rank weight is chosen "
      "from a grid so that the plant has the same share of numbers inside the sample as the real cipher.")
    A("")
    A("**(C) H245.** The report Nelson used is Jefferson's Rector's report of 29 Nov 1821, Cabell 1856 Appendix no. III "
      f"(pp. 465–470), 'In obedience to the act…' to '…with impunity.': {pj['report']['n_words']} words, "
      f"{pj['report']['n_letters']} letters (v3 tokenizer, hyphenated words as one). Family "
      f"({len(fr['H245']['labels'])} variants): every start s of the word stream and of the letter stream, forwards and "
      "backwards, wrapping round (keys longer than the report) or not (8 sliding readings, statistic = M6-style z over all "
      "starts, a start scored only if ≥ 50% of the numbers are defined); and Nelson's rotations −5…+5 from word 1, "
      "forwards and backwards on the wrapping report, and forwards on his own 289-unit sample with numbers beyond it "
      f"undefined (33 fixed readings). Null: {fr['settings']['n_null']['C']} shuffles. Plants: {fr['settings']['r_ctrl_cd']} "
      "per target, in rotation over the 8 sliding readings (random start) and Nelson's forward and backward rotations. "
      "Nelson's own statistic, the vowel share of the decode (a e i o u), is given a null: 2,000 random 289-word windows "
      "of the 13 project corpus books (`data/corpus/gutenberg`), rotations −1, 0, +1; 'English-like' = inside the central "
      "95% of English letter samples of the same size.")
    A("")
    A("**(D) H246.** Three numberings: Beale's (`data/derived/doi_beale.json`, 1312 words, first letters of the words), "
      "the plain count of the 1885 text (1,321 tokens) and Hart's renumbering (1,323). Hart's is reconstructed as the "
      "plain count with 'fellow-citizens' and 'war—in' split and 'self-evident' kept whole; it reproduces all ten "
      "renumberings in Hart's typescript and Nelson's B2 (818 valuable, 822 fundamentally, 994 sexes, 159, 195, 210, 496, "
      "520, 549, 616). Letter counts use the text's letter stream (6,527 letters) from every letter position (a superset "
      "of restarts at word starts). Overlap map:")
    A("")
    A("| Reading | Beale 1312 | Plain 1321 | Hart 1323 | Letters |")
    A("|---|---|---|---|---|")
    A("| forwards, wrapping, every restart | old: M8.3 F5 period 1 | old: M8.3 F5 period 1 | **new** | **new** |")
    A("| forwards, not wrapping, every restart | **new** (M5 had offsets ±30 only) | **new** | **new** | **new** (M5 had the stream from letter 1) |")
    A("| backwards, wrapping, every restart | **new** | **new** | **new** | **new** |")
    A("| backwards, not wrapping, every restart | **new** (M5 had from the end only) | **new** (H104 scanned PG #1 backwards; few starts fit) | **new** | **new** |")
    A("")
    A(f"The new family has {len(fr['H246']['labels'])} variants: the 14 new sliding readings, plus Nelson's restarts on "
      "their own (Hart 994 and 822, Beale 983 and 811, plain 993 and 822, and the letter stream from 'sexes' and "
      "'fundamentally'; each forwards and backwards, wrapping or not, shifted −1, 0, +1: 96 fixed readings). "
      f"Null {fr['settings']['n_null']['D']} shuffles; {fr['settings']['r_ctrl_cd']} plants per target in rotation over the "
      "14 sliding readings and Nelson's restarts.")
    A("")
    A("**H244 held part.** The held N-texts were all in the full scans already (Gutenberg word scan; H097 period scan for "
      "the Internet Archive items). This workstream measures that scan's power on these very texts: per text and target, "
      f"{fr['settings']['r_h244']} B2-like plants at a random start with 10% of the numbers replaced by numbers drawn from "
      "the real cipher, scanned with `m6_keysearch.slide_scores` (every start), found if z ≥ 7.0 (acceptance rule A1, "
      "frozen 2026-12-04).")
    A("")

    # ------------------------------------------------------------------ pre-registration
    A("## Pre-registration")
    A("")
    A(f"Frozen {fr['frozen_at']} in `data/derived/nelson_replication/frozen.json`, committed before any real cipher was "
      f"scored ({frz or 'commit pending'}). Nulls and plants only; no real cipher was decoded by this module before that commit.")
    A("")
    A("| Family | Target | Variants (scorable) | Null T mean | Threshold T (99%) | Power, B2-like (1% off by one) | 99% CI | Correct reading | Power, 10% replaced | Plant T median (1% / 10%) | Band if null |")
    A("|---|---|---|---|---|---|---|---|---|---|---|")
    for key in ("H245", "H246"):
        for t in TARGETS:
            c = fr[key][t]
            A(f"| {key} | {TN[t]} | {c['n_variants']} ({c['n_variants_scorable']}) | {c['T_null_mean']:.2f} | "
              f"**{c['threshold_T']:.3f}** | **{c['power']:.2f}** | {c['power_ci99'][0]}–{c['power_ci99'][1]} | "
              f"{c['power_correct_reading']:.2f} | {c['power_10pct_replaced']:.2f} | {c['T_median']:.1f} / {c['T_median_10pct']:.1f} | "
              f"{c['band_if_null']} |")
    A("")
    A("The band is set by the B2-like control (as in M8.3 and the acceptance rule's definition of a planted control); "
      "the 10%-replaced plants are a robustness check.")
    A("")
    A("Power by planted reading (all targets):")
    A("")
    for key in ("H245", "H246"):
        A(f"- **{key}:** " + "; ".join(
            f"`{g}` " + "/".join(f"{fr[key][t]['by_group'][g]['power']:.2f}" for t in TARGETS if g in fr[key][t]['by_group'])
            for g in fr[key]["B1"]["by_group"]) + " (B1 / B1 part 2 / B3 / B1[207:]).")
    A("")
    A("Protocol (B): power of Nelson's protocol, mean over each group's samples (B2-like plants / matched plants; "
      "share = mean share of the cipher's numbers inside the sample):")
    A("")
    A("| Group (samples) | Target | Share inside sample, real | Share, B2-like plant | By eye, B2-like | By score, B2-like | By eye, matched | By score, matched |")
    A("|---|---|---|---|---|---|---|---|")
    for t in ("B1", "B1p2", "B3"):
        for gk, gd in proto[t].items():
            A(f"| {GROUP_NAMES.get(gk, gk)} | {TN[t]} | {gd['share_real']:.2f} | {gd['b2like_share_defined']:.2f} | "
              f"{gd['b2like_by_eye']:.2f} | {gd['b2like_by_score']:.2f} | {gd['matched_by_eye']:.2f} | {gd['matched_by_score']:.2f} |")
    A("")
    A("Start offsets (what one start cannot see): when the true key starts 1, 2, 5 or 20 units after Nelson's first "
      "word, his decode gets " + ", ".join(f"{off_acc(fr, 'B3', o):.3f}" for o in ("1", "2", "5", "20")) +
      " of the defined letters right (B3; B1 " + ", ".join(f"{off_acc(fr, 'B1', o):.3f}" for o in ("1", "2", "5", "20")) +
      "): chance, about one letter in eighteen. At the right start it gets " +
      f"{sum(r['b2like']['acc_defined'] for r in fr['protocol']['B3']['per_sample']) / len(fr['protocol']['B3']['per_sample']):.3f}.")
    A("")
    A("Family thresholds for the protocol (max over 62 samples × 2 statistics, standardized): " +
      ", ".join(f"{TN[t]} {fr['protocol'][t]['threshold_T_family']:.3f}" for t in TARGETS) + ".")
    A("")
    vn = fr["vowel_null"]
    A(f"Vowel null (Nelson's statistic): English letters have a vowel share of {vn['english_vowel_share_mean']:.3f}. "
      f"Decoding with a random 289-word window of an unrelated book gives an English-like vowel share "
      f"(inside the 95% English band) for B1 {vn['B1']['p_english_like_single']:.2f} and B3 "
      f"{vn['B3']['p_english_like_single']:.2f} of the time; at least one of the two ±1 rotations is English-like "
      f"{vn['B1']['p_either_rotation_pm1']:.2f} (B1) and {vn['B3']['p_either_rotation_pm1']:.2f} (B3).")
    A("")
    A(f"H244: power of the frozen z ≥ 7.0 scan on the held texts, pooled: B3 {h244_pow['B3']:.2f}, B1 {h244_pow['B1']:.2f}, "
      f"B1 part 2 {h244_pow['B1p2']:.2f} (table in Results).")
    A("")

    if real is None:
        RES_MD.write_text("\n".join(L) + "\n")
        RES_JSON.write_text(json.dumps({"status": "frozen", "frozen": fr, "prep": strip_prep(pj)}, indent=1))
        return

    # ------------------------------------------------------------------ results
    A("## Results")
    A("")
    A("### (A) Replication table")
    A("")
    A(replication_table(pj, fr, real, pg, ia, h244_rows))
    A("")
    A("### (B) Nelson's protocol on the real ciphers, and its power")
    A("")
    A(protocol_results(fr, real, proto))
    A("")
    A("### (C) H245: Jefferson's report")
    A("")
    A(h245_results(pj, fr, real))
    A("")
    A("### (D) H246: the DoI recounted from a restart word")
    A("")
    A(h246_results(fr, real, f5))
    A("")
    A("### H244: the held texts")
    A("")
    A(h244_results(h244_rows, h244_pow, max_real_z(pg, ia)))
    A("")
    A("## Bands per cipher")
    A("")
    A("| Hypothesis | B1 | B1 part 2 | B3 | B1[207:] | Coverage |")
    A("|---|---|---|---|---|---|")
    A("| H244 held part | " + band(h244_pow["B1"]) + f" ({h244_pow['B1']:.2f}) | " + band(h244_pow["B1p2"]) +
      f" ({h244_pow['B1p2']:.2f}) | " + band(h244_pow["B3"]) + f" ({h244_pow['B3']:.2f}) | as B1 part 2 | "
      "the held N-texts (table A), word count from every start; letter counts, backwards and hyphen conventions from the "
      "earlier full scans |")
    for key, cov in (("H245", "Cabell's text of the report, every start, words and letters, both directions, wrap or not; Nelson's rotations −5…+5"),
                     ("H246", "the new cells of the overlap map; Nelson's restarts on their own")):
        A(f"| {key} | " + " | ".join(f"{band(fr[key][t]['power'])} ({fr[key][t]['power']:.2f})" for t in ("B1", "B1p2", "B3", "B1p2_207")) +
          f" | {cov} |")
    A("")
    A("## What Nelson's work did and did not exclude")
    A("")
    A(nelson_paragraph(fr, proto))
    A("")
    A("## Deviations")
    A("")
    for d in DEVIATIONS:
        A(f"- {d}")
    A("")
    A("## What would change the verdict")
    A("")
    A("- The Lynchburg *Press* printing of 4 Jan 1822 itself: it differs from Cabell in at least 10 places in the first "
      "289 words (spelled-out sums). H245's wrapping readings are tolerant of a few local shifts but not of a different "
      "word count over the whole report; a scan of the *Press* text would close that gap.")
    A("- The editions Nelson named but the project does not hold (Burr arguments 1808, *Old Bachelor* 1814, British Spy "
      "6th ed. 1817, *American Star*): M8.32's job.")
    A("- Keys that change direction or restart more than once inside one cipher are outside every family here.")
    A("")
    A("## Note for the coordinator")
    A("")
    A("- `research_notes/…/academic_government_literature.md` gave \"522\" for Nelson's second restart word; the page image "
      "(1970 p. 9) reads 822 'fundamentally' (Hart's numbering; Beale's 811). Already corrected there by the coordinator.")
    A("- Hart's renumbering is reconstructed here, not read from a list: plain count with 'fellow-citizens' and "
      "'war—in' as two words. It matches all ten attested renumberings; beyond 994 it is unattested (Nelson's "
      "'twice-through' 2,644 = 2 × 1,322 suggests his own count was one word shorter than 1,323 somewhere after 994).")
    RES_MD.write_text("\n".join(L) + "\n")
    RES_JSON.write_text(json.dumps({"status": "done", "date": today, "frozen": fr, "real": real, "prep": strip_prep(pj),
                                    "protocol_groups": proto, "h244_pooled_power": h244_pow,
                                    "prior": {"gutenberg_scan": {str(k): v for k, v in pg.items()}, "h097": ia,
                                              "m83_F5": f5},
                                    "vowel_joint_posthoc": json.loads((OUT / "vowel_joint_posthoc.json").read_text()),
                                    "max_real_z_earlier_scans": max_real_z(pg, ia),
                                    "bands": bands_json(fr, h244_pow)}, indent=1))


def max_real_z(pg, ia):
    vals = []
    for r in pg.values():
        vals += [v for v in r["quad_z"].values() if v is not None]
    for r in ia.values():
        for key in ("quad_z", "letters_z", "quad_hs_z"):
            for v in (r.get(key) or {}).values():
                v = v.get("z") if isinstance(v, dict) else v
                if v is not None:
                    vals.append(v)
    return max(vals)


def strip_prep(pj):
    p = json.loads(json.dumps(pj))
    for s in p["samples"]:
        s.pop("first_words", None)
    return p


def bands_json(fr, h244_pow):
    b = {"H244_held": {t: {"power": h244_pow[t], "band": band(h244_pow[t])} for t in h244_pow}}
    for key in ("H245", "H246"):
        b[key] = {t: {"power": fr[key][t]["power"], "threshold_T": fr[key][t]["threshold_T"], "band": band(fr[key][t]["power"])}
                  for t in TARGETS}
    return b


DEVIATIONS = [
    "British Spy: the project holds the 5th (Lucas, Baltimore) and 3rd (Richmond) editions, not Nelson's 6th (Lucas "
    "1817); the 5th was used. Its OCR is poor (drop capitals and some initials misread); each letter's first word was "
    "restored by hand, the rest left as OCR. Running heads and page numbers were removed; footnotes kept.",
    "Messages: Nelson does not say whether he counted the salutation; the samples start at the body text. Richardson's "
    "1897 *Compilation* stands in for the period printings.",
    "*Ivanhoe* ch. I starts at the motto ('Thus communed these…'); *Lady of the Lake* cantos at the first verse line, "
    "stanza numerals and line numbers removed. Nelson's 'The Chase, Canto I and II; The Island, Canto II' is read as "
    "Cantos I (The Chase) and II (The Island).",
    "Plants use a B2-like encoder without M8.3's ×2 weight on marker words (a restart or a book has no printed markers) "
    "and without its redraw of an immediately repeated number.",
    "DoI word streams use each word's own first letter, not B2's conventions (811 → y, 1005 → x) that M8.3 used.",
    "Hart's numbering beyond word 994 is a reconstruction (see the note for the coordinator).",
    "Post hoc (after the real pass): the joint vowel null (`vowel_joint_posthoc.json`, 4,000 windows), added because "
    "the real −1 rotation was English-like for B1 and B3 together and the frozen null gave only per-cipher rates. It "
    "describes Nelson's impression; it decides no band.",
    "Before the freeze (no real cipher scored), two control tiers were added to the first calibration: 10%-replaced plants "
    "for H245 and H246, and start-offset decodes for the protocol. A first version of the offset check scored offset plants "
    "against the real cipher's shuffled null; that compares ciphers with different number distributions, so it was "
    "replaced by decode accuracy.",
]


def off_acc(fr, t, o):
    rows = fr["protocol"][t]["per_sample"]
    return sum(r["offset_accuracy"][o] for r in rows) / len(rows)


def protocol_verdict(fr, proto):
    b3, b1 = proto["B3"], proto["B1"]
    lo = min(g["matched_by_eye"] for t in ("B1", "B1p2", "B3") for g in proto[t].values())
    return (f"{b3['N1']['share_real']:.0%} of B3's numbers and {b1['N1']['share_real']:.0%} of B1's are at most 300, "
            "so a key that starts at the sample's first word would have shown itself: planted keys are flagged by score "
            f"in every sample for every target (1.00), and by eye 1.00 for B1 and B3 ({lo:.2f}–1.00 for B1 part 2). "
            "What he lacked was starts: each test excluded one start word. A key starting one word later decodes "
            f"{off_acc(fr, 'B3', '1'):.0%} of letters right, which is chance, and he made no shift tests except on the DoI.")


def vowel_line(fr, real):
    vn = fr["vowel_null"]
    vr = real["vowel_real"]
    s = []
    for t in ("B1", "B3"):
        s.append(f"{t}: rotations −1/0/+1 give vowel shares " + "/".join(f"{vr[t][r]['vowel_share']:.2f}" for r in ("-1", "+0", "+1")) +
                 " (English-like: " + "/".join("yes" if vr[t][r]["english_like"] else "no" for r in ("-1", "+0", "+1")) + ")")
    vj = json.loads((OUT / "vowel_joint_posthoc.json").read_text())
    return ("Decoded with his 289 units, the rotation that starts one word earlier (−1) gives English-like vowel shares for "
            "both ciphers, as he reported (" + "; ".join(s) + "). But an unrelated 289-word window does the same for both "
            f"ciphers at one of its ±1 rotations {vj['p_both_ciphers_at_one_of_pm1']:.2f} of the time (post hoc), and the "
            "rotated decodes have no English order: quadgram " +
            ", ".join(f"{t} {real['H245'][t]['fixed']['rot:sample289:fw:-1']['raw']:.2f}" for t in ("B1", "B3")) +
            " (English about −4.2, noise −6.7), t share still above 0.2.")


def replication_table(pj, fr, real, pg, ia, h244_rows):
    h = {k: r for k, r in h244_rows}

    def pgz(i):
        r = pg.get(i)
        if not r:
            return "not in the scan"
        q = r["quad_z"]
        return f"PG {i}: z B3 {fmt(q.get('B3'))}, B1 {fmt(q.get('B1'))}, B1 pt 2 {fmt(q.get('B1_part2'))}"

    def iaz(i):
        r = ia.get(i)
        if not r:
            return "–"
        zz = lambda d: {k: (v.get("z") if isinstance(v, dict) else v) for k, v in (d or {}).items()}  # noqa: E731
        q = zz(r["quad_z"])
        lz = zz(r["letters_z"])
        return f"{i}: z B3 {fmt(q.get('B3'))}, B1 {fmt(q.get('B1'))}, B1 pt 2 {fmt(q.get('B1_part2'))}; letters B3 {fmt(lz.get('B3'))}"

    def pw(key):
        r = h.get(key)
        if not r:
            return "–"
        return f"{r['B3']['power']:.1f}/{r['B1']['power']:.1f}/{r['B1p2']['power']:.1f}"
    rows = [
        ("N1", "Inaugural and annual messages, Jefferson–Monroe", "held: Richardson's *Compilation* (1897), PG 10893, 10895, 10919",
         "; ".join(pgz(i) for i in (10893, 10895, 10919)) + " (`gutenberg_scan`, threshold 7.0)",
         "Nelson's 30 samples re-run; protocol power; H244 power " + ", ".join(pw(f"pg:{i}") for i in (10893, 10895, 10919))),
        ("N2", "Jefferson's report, *Lynchburg Press* 4 Jan 1822", "held: Cabell 1856 App. no. III (same report; printing differs in ~10 of 289 words)",
         iaz("earlyhistoryofun00cabe") + " (H097, `period_corpora`)",
         "Attachment IV aligned; **H245** family; vowel statistic with a null; H244 power " + pw("ia:earlyhistoryofun00cabe")),
        ("N3", "Wirt, *Two Principal Arguments … Burr* (1808)", "not held", "–", "none (M8.32)"),
        ("N4", "Wirt, *British Spy*, 6th ed. (Lucas 1817)", "held: 5th ed. (Lucas) and 3rd ed. (Richmond), IA",
         iaz("lettersbritishs00wirtgoog") + "; " + iaz("lettersbritishs04wirtgoog"),
         "Letters I, II, III, V, VII, X and IX re-run; H244 power " + pw("ia:lettersbritishs00wirtgoog") + ", " + pw("ia:lettersbritishs04wirtgoog")),
        ("N5", "Wirt, *Patrick Henry* (1817), Preface", "held: 1817 1st ed. and two later copies, IA",
         iaz("sketchesoflifechara00wirt"), "Preface samples re-run; H244 power " + pw("ia:sketchesoflifechara00wirt")),
        ("N6", "'The Jefferson Bible'", "not held; first printed 1895–1904, not a period text", "–", "none"),
        ("N7", "Jefferson's *Farm Book*", "not held; manuscript, printed 1953", "–", "none"),
        ("N8", "Scott, *Lady of the Lake* (1810)", "held: PG 3011, 28287 (later editions)",
         pgz(3011) + "; " + pgz(28287), "Canto samples re-run; H244 power " + pw("pg:3011") + ", " + pw("pg:28287")),
        ("N9", "Scott, *Ivanhoe*", "held: PG 82", pgz(82), "Ch. I sample re-run; H244 power " + pw("pg:82")),
        ("N10", "Wirt, *The Old Bachelor* (1814)", "not held (PG 1192 is Congreve's play)", "–", "none (M8.32)"),
        ("N11", "DoI recounted from 994 and 822 (Hart)", "held: the 1885 text; Beale's, plain and Hart's numberings",
         "M5 (69 variants, from word 1 and from the end); M8.3 F5 period 1 (forward wrap from every restart, Beale and plain): closed",
         "Nelson's 18 recounts re-run; **H246** new cells; Nelson's restarts on their own"),
        ("N12", "Lewis and Clark", "held: PG 8419 (journals), 16565 (1814 *History*)", pgz(8419) + "; " + pgz(16565),
         "H244 power " + pw("pg:8419") + ", " + pw("pg:16565")),
        ("N13", "Baines, *Wars of the French Revolution* (1815)", "not held", "–", "none (M8.32)"),
        ("N14", "Silliman's *Journal*, 'The Prairies of the West'", "partly: PG 52663 = vol. 1 (1818), which does not carry that article",
         pgz(52663), "H244 power " + pw("pg:52663")),
        ("N15", "Paine, *Age of Reason*, *Common Sense*, 'Astronomy'", "held: PG 3743, 147; 'Astronomy' not identified",
         pgz(3743) + "; " + pgz(147), "H244 power " + pw("pg:3743") + ", " + pw("pg:147")),
        ("N16", "Milton, *Paradise Lost*", "held: PG 20, 26", pgz(20) + "; " + pgz(26), "H244 power " + pw("pg:20") + ", " + pw("pg:26")),
        ("N17", "*The American Star* (songster)", "not held", "–", "none (M8.32)"),
        ("N18", "*Edinburgh* and *Quarterly Review*", "not held for 1816–22 (Gutenberg has later *Quarterly* issues only)", "–", "none (M8.32)"),
    ]
    out = ["H244 power = share of 10 plants found at z ≥ 7.0 for B3/B1/B1 part 2.", "",
           "| # | Text | Held? Copy | Earlier result (real z; all below 7.0) | What M8.31 adds |", "|---|---|---|---|---|"]
    for r in rows:
        out.append("| " + " | ".join(r) + " |")
    return "\n".join(out)


def protocol_results(fr, real, proto):
    out = []
    out.append("**Power.** Mean over each group's samples. Plants keyed on the text from the sample's first word on; "
               "'matched' plants have the real cipher's share of numbers inside the sample.")
    out.append("")
    out.append("| Group | Target | Real share inside | By eye (B2-like) | By score (B2-like) | By eye (matched) | By score (matched) |")
    out.append("|---|---|---|---|---|---|---|")
    for t in ("B3", "B1", "B1p2"):
        for gk, gd in proto[t].items():
            out.append(f"| {GROUP_NAMES.get(gk, gk)} | {TN[t]} | {gd['share_real']:.2f} | {gd['b2like_by_eye']:.2f} | "
                       f"{gd['b2like_by_score']:.2f} | {gd['matched_by_eye']:.2f} | {gd['matched_by_score']:.2f} |")
    out.append("")
    out.append("**Real decodes.** No sample's decode of any cipher rises above the family threshold: " +
               "; ".join(f"{TN[t]} T {real['protocol'][t]['T']:.2f} vs {real['protocol'][t]['threshold_T_family']:.2f} "
                         f"(family-wise p {real['protocol'][t]['p_familywise']:.2f}); {real['protocol'][t]['n_above_q99']} of 62 samples above their own 99th percentile"
                         for t in TARGETS) + ". A sample counts if either of its two statistics passes its own 1% point, so about 1.2–2.5 such "
               "exceedances per target are expected by chance; every one of them scores −6.2 to −7.5 (noise), far from English.")
    out.append("")
    out.append("Nelson's 'preponderance of T': the share of t in the decodes (English text about 0.09; word initials about 0.16):")
    out.append("")
    out.append("| Sample | L | B3 inside | B3 t share | B3 top letters | B1 inside | B1 t share | B1 top letters |")
    out.append("|---|---|---|---|---|---|---|---|")
    p3 = {r["name"]: r for r in real["protocol"]["B3"]["samples"]}
    p1 = {r["name"]: r for r in real["protocol"]["B1"]["samples"]}
    show = [n for n in p3 if not n.startswith("N11") or "shift +0" in n]
    for n in show:
        a, b = p3[n], p1[n]
        out.append(f"| {n} | {a['L']} | {a['share_defined']:.2f} | {a['t_share']:.2f} | "
                   f"{' '.join(f'{x}{y:.2f}' for x, y in a['top3'])} | {b['share_defined']:.2f} | {b['t_share']:.2f} | "
                   f"{' '.join(f'{x}{y:.2f}' for x, y in b['top3'])} |")
    out.append("")
    out.append("The t excess is what any word-initial key gives: about one English word in six begins with t. "
               "It is not evidence about the key.")
    return "\n".join(out)


def h245_results(pj, fr, real):
    al = pj["attachment_iv_alignment"]
    out = []
    out.append(f"**Attachment IV.** Nelson's 289 initials (page image of 1970 p. 19) align in order to the first "
               f"{al['n_cabell_words_spanned']} words of the report in Cabell, ending at '{al['nelson_289_ends_at_cabell_word']}' "
               f"(\"they therefore instructed their proctor\", as Nelson wrote under the list). **{al['agree']} of 289 agree.** "
               "Differences:")
    out.append("")
    out.append("| Nelson unit | Nelson | Cabell word | Context in Cabell | Reading |")
    out.append("|---|---|---|---|---|")
    for d in al["differences"]:
        reading = ""
        if d["nelson_pos"] in (118, 119, 120):
            reading = "where Cabell prints '$60,000': sixty thousand dollars"
        elif d["nelson_pos"] in (217, 218):
            reading = "where Cabell prints '$29,100' (two units)"
        elif d["nelson_pos"] == 225:
            reading = "where Cabell prints '$30,900' (one unit)"
        elif d["nelson_pos"] in (145, 146, 147):
            reading = "three units with no word in Cabell"
        elif d["kind"].startswith("word in Cabell"):
            reading = "word absent from Nelson's list (printing or a skip)"
        else:
            reading = "extra unit in Nelson's list"
        out.append(f"| {fmt(d['nelson_pos'])} | {fmt(d['nelson'])} | {fmt(d['cabell_word'])} | {d['context']} | {reading} |")
    out.append("")
    out.append("Nelson's hand writes U and V with one glyph; unit 102 is illegible. The report is dated 29 Nov 1821 and "
               "addressed to the President and Directors of the Literary Fund; Nelson saw it in the *Lynchburg Press* of "
               "4 Jan 1822. Where the figures sit, Nelson's copy evidently printed words, so the *Press* text runs a few "
               "words longer than Cabell's from unit 118 on.")
    out.append("")
    out.append("| Target | T real | Threshold | Family-wise p | Power | Best variant (z) | Its decode |")
    out.append("|---|---|---|---|---|---|---|")
    for t in TARGETS:
        r = real["H245"][t]
        top = r["top"][0]
        out.append(f"| {TN[t]} | {r['T']:.2f} | {r['threshold_T']:.2f} | {r['p_familywise']:.2f} | {fr['H245'][t]['power']:.2f} | "
                   f"`{top['variant']}` ({top['z']:.2f}) | `{top['decode_head'][:40]}` |")
    out.append("")
    out.append("Nelson's rotations on their own (standardized z, B1 / B3):")
    out.append("")
    out.append("| Rotation | cyclic forwards | cyclic backwards | his 289 units only |")
    out.append("|---|---|---|---|")
    for r in range(-5, 6):
        cells = []
        for kind in ("cyclic:fw", "cyclic:bw", "sample289:fw"):
            lab = f"rot:{kind}:{r:+d}"
            cells.append(" / ".join(fmt(real["H245"][t]["fixed"][lab]["z"]) for t in ("B1", "B3")))
        out.append(f"| {r:+d} | " + " | ".join(cells) + " |")
    out.append("")
    vr = real["vowel_real"]
    vn = fr["vowel_null"]
    out.append("**Nelson's vowel statistic.** Decoding with his 289 units:")
    out.append("")
    out.append("| Cipher | Rotation | Letters | Vowel share | English 95% band | English-like | t share |")
    out.append("|---|---|---|---|---|---|---|")
    for t in ("B1", "B3"):
        for r in ("-1", "+0", "+1"):
            x = vr[t][r]
            out.append(f"| {t} | {r} | {x['n_letters']} | {x['vowel_share']:.3f} | {x['english_band95'][0]:.3f}–{x['english_band95'][1]:.3f} | "
                       f"{'yes' if x['english_like'] else 'no'} | {x['t_share']:.2f} |")
    out.append("")
    out.append(f"Null over 2,000 unrelated 289-word windows: English-like for a single decode B1 {vn['B1']['p_english_like_single']:.2f}, "
               f"B3 {vn['B3']['p_english_like_single']:.2f}; in at least one ±1 rotation B1 {vn['B1']['p_either_rotation_pm1']:.2f}, "
               f"B3 {vn['B3']['p_either_rotation_pm1']:.2f}; in both ±1 rotations B1 {vn['B1']['p_both_rotations_pm1']:.2f}, "
               f"B3 {vn['B3']['p_both_rotations_pm1']:.2f}. A rotation's vowel share says nothing about whether the key is right: "
               "it is the vowel share of word initials (a, i, o, e are common initials), whatever the order.")
    return "\n".join(out)


def h246_results(fr, real, f5):
    out = []
    out.append("| Target | T real | Threshold | Family-wise p | Power | Best variant (z) | Its decode |")
    out.append("|---|---|---|---|---|---|---|")
    for t in TARGETS:
        r = real["H246"][t]
        top = r["top"][0]
        out.append(f"| {TN[t]} | {r['T']:.2f} | {r['threshold_T']:.2f} | {r['p_familywise']:.2f} | {fr['H246'][t]['power']:.2f} | "
                   f"`{top['variant']}` ({top['z']:.2f}) | `{top['decode_head'][:40]}` |")
    out.append("")
    out.append("Old cells (forward wrap from every restart, Beale and plain numbering) = M8.3 F5 (period 1 inside a family of "
               "periods 1–12): " + "; ".join(f"{TN[t]} T {f5[t]['T']:.2f} vs {f5[t]['threshold']:.2f} (p {f5[t]['p_familywise']:.2f}), "
                                             f"power {f5[t]['power']:.2f} (period-1 plants {f5[t]['power_p1']:.2f})" for t in TARGETS) + ": closed.")
    out.append("")
    out.append("Nelson's restarts on their own, unshifted (standardized z; B1 / B1 part 2 / B3):")
    out.append("")
    out.append("| Restart | fw wrap | fw no wrap | bw wrap | bw no wrap |")
    out.append("|---|---|---|---|---|")
    labs = sorted({lab.split(":")[1] + ":" + lab.split(":")[2] for lab in real["H246"]["B1"]["fixed"]})
    for rs in labs:
        cells = []
        for rd in ("fw:wrap", "fw:nowrap", "bw:wrap", "bw:nowrap"):
            lab = f"nelson:{rs}:{rd}:shift+0"
            cells.append(" / ".join(fmt(real["H246"][t]["fixed"][lab]["z"]) for t in ("B1", "B1p2", "B3")))
        out.append(f"| {rs} | " + " | ".join(cells) + " |")
    out.append("")
    mx = {t: max((v["z"] for v in real["H246"][t]["fixed"].values() if v["z"] is not None), default=None) for t in TARGETS}
    tb = real["H246"]["B1"]["top"][0]
    out.append(f"The largest value anywhere is B1 read forwards, without wrapping, from the word before Nelson's 'sexes' "
               f"(Beale 982 = Hart 993, 'ages'; `{tb['variant']}`): z {tb['z']:.2f}, family-wise p "
               f"{real['H246']['B1']['p_familywise']:.2f}, raw quadgram {tb['raw']:.2f} (noise). Its decode, "
               f"`{tb['decode_head'][:40]}`, is not English. Without wrapping from a late restart only B1's smallest "
               "numbers are defined, which widens that reading's null.")
    out.append("")
    out.append("Largest standardized z over all 96 restart readings (shifts included): " +
               ", ".join(f"{TN[t]} {fmt(mx[t])}" for t in TARGETS) + ". Each single reading's own 99.5% null point is z = 2.58.")
    return "\n".join(out)


def h244_results(rows, pw, mz):
    out = ["| Text | Words | B3 power | B1 power | B1 part 2 power | median plant z (B3) |", "|---|---|---|---|---|---|"]
    import statistics
    for key, r in rows:
        out.append(f"| {r['label']} | {r['n_words']:,} | {r['B3']['power']:.1f} | {r['B1']['power']:.1f} | {r['B1p2']['power']:.1f} | "
                   f"{statistics.median(r['B3']['z']):.1f} |")
    out.append("")
    out.append(f"Pooled: B3 {pw['B3']:.2f}, B1 {pw['B1']:.2f}, B1 part 2 {pw['B1p2']:.2f}. The earlier real scans of these "
               f"texts (word, letter, hyphen conventions) peaked at z {mz:.2f} (table A), against the frozen 7.0. PG 26 (a "
               "second *Paradise Lost*, read from the pg-en copy) was not re-read here; PG 20 stands for it. Whole-B1 plants "
               "are English throughout, while the real B1 part 1 is DoI-tied gibberish (M5), so the whole-B1 figure says only "
               "that an all-English B1 would have been found; the project's verdict for whole B1 on Gutenberg (H075, H076) is "
               "the coordinator's to restate.")
    return "\n".join(out)


def nelson_paragraph(fr, proto):
    b3, b1 = proto["B3"]["N1"], proto["B1"]["N1"]
    return ("Nelson's sample sizes were not the weak point. Two to three hundred words define most of both ciphers "
            f"({b3['share_real']:.0%} of B3's numbers and {b1['share_real']:.0%} of B1's are at most 300), and a key read "
            "from the right first word would have produced plainly partial English: the planted controls are flagged in "
            "every sample, by eye and by score. The weak point was the single start. Each sample tested one starting word, "
            "and a key that starts even one word away decodes to chance letters, so each 'negative' excluded one start of "
            "one text, about one hypothesis in tens of thousands per book. His letter-distribution reading could not have "
            "told him more: any word-initial key piles up t's, and the vowel share of a decode is the vowel share of word "
            "initials, whatever the key. The project's full scans have since tested every start of every text he named that "
            "is held (H244), Jefferson's report in every reading (H245) and the Declaration from every restart (H246). "
            "What stays open is what was never held: the 1808 Burr arguments, *The Old Bachelor*, the 6th edition of the "
            "British Spy, the *American Star*, Baines and the 1816–22 Reviews (M8.32).")
