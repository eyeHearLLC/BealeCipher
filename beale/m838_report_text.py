"""M8.38 report text: status, where we landed, results, bands, deviations (rendered by beale/m838_report.py)."""
from datetime import date

TN = {"B1": "B1", "B1p2": "B1 part 2", "B1p2_207": "B1[207:]", "B3": "B3", "B2": "B2"}


def status(real):
    return f"done ({date.today().isoformat()})" if real else \
        f"frozen; real pass not yet run ({date.today().isoformat()})"


def _called(real, t):
    return real["targets"][t]["called_by"] if real and t in real["targets"] else None


def landed(cal, fz, real, h, hr, pct, f2, ph=None):
    L = ["## Where we landed", ""]
    if not real:
        L += ["Thresholds and control power are frozen (section 5); the real pass has not been run.", ""]
        return L
    R = real["targets"]
    sg = lambda t, s: R[t]["signatures"][s]  # noqa: E731
    any_ = lambda t: fz["targets"][t]["any_signature"]  # noqa: E731
    L.append(
        "- **Conclusion (i), \"B1 and B3 are for real\": closed for B3; for B1 only his modulo observation "
        "survives, and it shows a numbering habit, not a message.** Each of Hammer's signatures was put against "
        "sequences from the project's fitted fabrication model and planted genuine encodings of the same length and "
        f"range. **B3** is called genuine by none of his twelve tests, although the tests together call "
        f"{pct(any_('B3')['power_M3'])} of planted genuine encodings genuine, and {pct(any_('B3')['power_gpost'])} of "
        f"genuine encodings fitted to B3's shape (family-wise α = 0.01): **closed**. **B1** is called genuine by the "
        f"modulo reductions (Hammer's count {sg('B1', 'H_modulo')['count']} significant moduli against a fabricated "
        f"threshold of {sg('B1', 'H_modulo')['thr_familywise']}; p < 0.0001) and "
        "by the pooled discriminant. The call rests on B1's preference for even numbers (59%) and for some residues "
        "mod 5, 10 and 20: the fabrication model can avoid round numbers but cannot prefer them, so it is a call "
        "against this null, not evidence of a message. Post hoc, a fabricator given B1's even share is called genuine "
        f"by the same test {pct(ph['B1']['F_human']['called_modulo'])}–{pct(ph['B1']['F_post']['called_modulo'])} of "
        "the time. **B1 part 2** is called genuine by the summary statistics, because its single 2,906 lies beyond "
        f"what the fitted model draws ({pct(ph['B1p2']['max_ge_95pct']['null'])} of fabricated sets reach 95% of it, "
        f"{pct(ph['B1p2']['max_ge_95pct']['M3_controls'])} of genuine ones), and by modulo; with the other boundary "
        "(`B1[207:]`) only the summary call remains. The known genuine B2 is called genuine by four tests, so the "
        "rule can work. Hammer's own reasoning, that the ciphers differ from pure random numbers, proves nothing: "
        "fabricated sequences are just as \"non-random\" by his tests. For example, B3's "
        f"{sg('B3', 'H_runs7')['count']} runs of length 7 or more are significant against its own shuffles (p = "
        f"{R['B3']['hammer_counts_vs_own_shuffles']['H_runs7']['p']:.3f}), as he said, but sequences from the "
        f"fabrication model fitted to B3 have a median of {cal['B3']['signatures']['H_runs7']['null_median']:.0f}.")
    rr = {t: R[t]["ratio"] for t in ("B1", "B1p2", "B3")}
    L.append(
        "- **Conclusion (ii), \"very probably letter counting\": too weak to decide; his statistic cannot tell.** "
        "Hammer's evidence is the ratio of Method I to Method III chi-squares on the DoI. It depends only on which "
        "numbers occur, never on their order or on any message. B1 " + f"{rr['B1']['value']:.2f}, B1 part 2 "
        f"{rr['B1p2']['value']:.2f} and B3 {rr['B3']['value']:.2f} all sit inside the fabricated null (p = "
        f"{rr['B1']['p_vs_fabricated']:.2f}, {rr['B1p2']['p_vs_fabricated']:.2f}, {rr['B3']['p_vs_fabricated']:.2f}). "
        "Letter-count encodings on an unknown English book cross the threshold only "
        f"{pct(cal['B1']['ratio']['power_book_letter_familywise'])}–{pct(cal['B3']['ratio']['power_book_letter_familywise'])} "
        "of the time. Genuine encodings of either kind give lower ratios than fabricated ones (B3-shaped: median "
        f"{cal['B3']['ratio']['by_key']['book_letter']['median']:.1f} letter count, "
        f"{cal['B3']['ratio']['by_key']['book_word']['median']:.1f} word count, {cal['B3']['ratio']['null_median']:.1f} "
        "fabricated); Hammer's high values for B1 and B3 put them nearer the fabricated sequences than the genuine "
        "ones.")
    lr = {t: fz["h255"][t]["latin_rule"] for t in ("B1", "B1p2", "B3")}
    L.append(
        "- **Conclusion (iii), \"the key is not Latin\": too weak to decide; his comparison cannot tell.** Latin "
        "keytexts give worse chi-squares than English ones whatever key a cipher was made with. Plants encoded on a "
        "Latin key show the same Latin-minus-English excess as plants on an English key, so the comparison calls a "
        f"Latin key Latin {pct(max(lr[t][m]['power_call_latin'] for t in lr for m in ('I', 'III')))} of the time at most. "
        "It measures the keytexts' letter frequencies, not the cipher's key.")
    L.append(
        "- **H255, the Magna Carta: no key in any held edition; closed for those editions.** None of Hammer's "
        "twelve exact texts is held (his Britannica, Stubbs and Swindler printings). The held texts are other "  # us-english: ok
        "editions of John's 1215 charter (Latin, two English translations) and Henry III's 1217 Latin reissue. They "
        "were scanned with Hammer's methods and lags and with the project's word and letter scans; best z "
        f"{max(hr[t]['slide_best']['z'] for t in hr):.2f} against thresholds of "
        f"{min(fz['h255'][t]['slide_thr'] for t in hr):.2f}–{max(fz['h255'][t]['slide_thr'] for t in hr):.2f}, planted "
        "keys found 100% of the time. Henry 1225 in English is not covered. The exact editions are listed in "
        "`data/raw/hammer_magna_carta.planned_manifest.tsv` (not fetched).")
    L.append(
        "- **What Hammer printed.** The CS, NS and HS numbers are not in the file, so the 1968 hand-made "
        "sequences cannot join the human benchmarks. His Table 2 and Table 3 reproduce closely from B1, B2, B3 "
        "and Beale's DoI, given that his B2 is Hart's corrected copy and his DoI has 10 more words. The exception is "
        "his autoregression cycles, which no reading reproduces.")
    L.append("")
    return L


def posthoc_section(ph, table, pct):
    if not ph:
        return []
    L = ["### 6.1 Post hoc: what drives the calls on B1 and B1 part 2", "",
         "*Run after the real pass, and not part of the pre-registration.*", "",
         "- **Residues.** B1's modulo excess sits at m = 2 (z = 11.8 against the fabricated null), 4, 5, 10 and 20; "
         "B1 part 2 shows the same pattern, more weakly. B3's does not (largest z = 3.1, at m = 21).",
         "- **A fabricator with a parity habit.** Each odd number of a fabricated sequence is moved to an even "
         "neighbor with probability q, so that the even share matches the cipher's (59%). The frozen tests then call "
         "these sequences genuine:", ""]
    rows = []
    for t in ("B1", "B1p2", "B1p2_207"):
        for k in ("F_post", "F_human"):
            r = ph[t][k]
            rows.append([t, k, f"{r['q']:.2f}", pct(r["called_modulo"]), pct(r["called_H_modulo"]), pct(r["called_all"])])
    L.append(table(["target", "base", "q", "modulo", "Hammer's moduli count", "pooled"], rows))
    L += ["", "So a plain parity habit explains part of B1's modulo call, but not all of it: B1 also prefers some "
          "residues mod 5 and 10. The planted genuine encoders reach these residue patterns through B2's own habit of "
          "favoring the DoI's printed marker words (every tenth word). The fitted fabrication model has no such "
          "preference; it can only avoid round numbers. The modulo call therefore separates a numbering habit, which "
          "a fabricator working from a marked page could share, from this particular null.",
          f"- **Range.** B1 part 2's summary call is its largest number. Only {pct(ph['B1p2']['max_ge_95pct']['null'])} "
          "of fabricated part-2 sequences reach 95% of 2,906, against "
          f"{pct(ph['B1p2']['max_ge_95pct']['M3_controls'])} of genuine ones keyed to a 2,906-unit text. The model "
          "fitted to part 2 rarely draws one number that far out. This is a limit of the null (range was conditioned "
          "from above only), not a property of a message.", ""]
    return L


def results(fz, real, cal, table, pct, f2, SIG):
    L = ["## 6. Result (the real pass)", ""]
    if not real:
        return L + ["Not yet run.", ""]
    L.append(f"Scored {real['scored_at']}, after the freeze commit.")
    L.append("")
    T = [t for t in ("B1", "B1p2", "B1p2_207", "B3", "B2") if t in real["targets"]]
    rows = []
    for s in list(SIG):
        row = [SIG[s]]
        for t in T:
            r = real["targets"][t]["signatures"][s]
            v = f"{r['score']:.2f}" if "score" in r else f"{r['count']}"
            thr = r["thr_familywise"]
            thr = f"{thr:.2f}" if isinstance(thr, float) else str(thr)
            pv = r["p_vs_fabricated"]
            pv = "p < 0.001" if pv < 0.001 else f"p = {pv:.3f}"
            row.append(f"{v} vs {thr}, {pv}" + (" **real**" if r["called_real"] else ""))
        rows.append(row)
    L.append(table(["signature"] + [TN[t] for t in T], rows))
    L += ["", "Each cell: the cipher's score (or Hammer's count) against the family-wise threshold, and the share of "
          "fabricated sequences scoring at least as high. Against its own order shuffles (Hammer's i.i.d. benchmark), "
          "Hammer's counts give:", ""]
    rows = []
    for t in T:
        r = real["targets"][t]["hammer_counts_vs_own_shuffles"]
        rows.append([TN[t]] + [f"{r[s]['count']} (shuffles {r[s]['shuffle_median']:.0f}, p = {r[s]['p']:.3f})"
                               for s in ("H_autoreg", "H_kasiski", "H_modulo", "H_runs7")])
    L.append(table(["cipher", "frames", "divisors", "moduli", "runs ≥ 7"], rows))
    L += ["", "The I/III ratio on Beale's DoI:", ""]
    rows = []
    for t in T:
        r = real["targets"][t]["ratio"]
        rows.append([TN[t], f"{r['value']:.2f}", f"{r['thr_familywise']:.2f}", f"{r['p_vs_fabricated']:.3f}",
                     pct(r["pct_of_book_letter_plants"]), pct(r["pct_of_book_word_plants"])])
    L.append(table(["cipher", "ratio", "threshold", "p vs fabricated", "percentile among book letter-count plants",
                    "percentile among book word-count plants"], rows))
    L.append("")
    return L


def bands(fz, real, hr, cal, table, pct):
    L = ["## 8. Bands", ""]
    if not real:
        return L + ["After the real pass.", ""]
    rows = []
    for t in ("B1", "B1p2", "B1p2_207", "B3"):
        r = real["targets"][t]
        h = (hr or {}).get(t if t != "B1p2_207" else "B1p2", {})
        c3 = "n/a"
        if hr and t in hr:
            pw = max(fz["h255"][t]["latin_rule"][m]["power_call_latin"] for m in ("I", "III"))
            c3 = (f"D = {hr[t]['D']['I']['value']:.0f} / {hr[t]['D']['III']['value']:.0f} (Hammer's reading: not "
                  f"Latin); the comparison calls a Latin key Latin {pct(pw)} of the time: too weak to decide")
        c1 = r["H254_1"]
        if r["called_by"]:
            c1 += " (a numbering habit and, for part 2, the range; see 6.1; not evidence of a message)"
        rows.append([TN[t], c1, r["H254_2"], c3,
                     ("hit" if (hr and t in hr and (hr[t]["protocol_best"]["hit"] or hr[t]["slide_best"]["hit"]))
                      else (f"no hit; {fz['h255'][t]['band_if_no_hit']} for the held editions" if hr and t in hr
                            else "n/a"))])
    L.append(table(["cipher", "H254 (i) signatures", "H254 (ii) I/III ratio", "H254 (iii) Hammer's Latin comparison",
                    "H255 held Magna Carta versions"], rows))
    L.append("")
    return L


def render(pr, rep, cal, fz, real, h, hr, sec_printed, sec_reproduce, sec_design, sec_prereg, table, pct, f2):
    from beale.m838_report import SIG_NAME
    from beale.m838_hammer import SIGNATURES, HAMMER_READ
    SIG = {s: SIG_NAME[s] for s in SIGNATURES + HAMMER_READ}
    L = ["# Carl Hammer's 1970 study, replicated (M8.38; ledger H254, H255)", "", f"Status: {status(real)}", ""]
    import json
    from beale.m838_hammer import OUT
    ph = json.loads((OUT / "posthoc.json").read_text()) if (OUT / "posthoc.json").exists() and real else None
    L += landed(cal, fz, real, h, hr, pct, f2, ph)
    L += ["## 1. Question", "",
          "Carl Hammer (\"Signature Simulation and Certain Cryptographic Codes\", Third Annual Simulation Symposium, "
          "Tampa, 14 January 1970; *CACM* 14(1):3–14, 1971; NSA DOCID 656733) is the main published case that B1 and "
          "B3 are genuine. He concluded that (i) B1 and B3 \"are 'for real'\" and contain messages, (ii) they were "
          "very probably encoded by letter counting, without spaces or punctuation, and (iii) the key is English, not "
          "Latin. None of his tests had a null distribution or a planted control. Do his statistics, given a null of "
          "fabricated sequences and planted genuine encodings, support any of the three? And (H255) is the key one of "
          "the twelve Magna Carta texts he tried?", ""]
    L += sec_printed(pr, rep)
    L += sec_reproduce(rep)
    L += sec_design()
    if fz:
        L += sec_prereg(fz, h)
    L += results(fz, real, cal, table, pct, f2, SIG)
    L += posthoc_section(ph, table, pct)
    from beale.m838_report_h255 import h255_section
    L += h255_section(h, hr, fz, table, pct)
    L += bands(fz, real, hr, cal, table, pct)
    from beale.m838_report_h255 import tail
    L += tail(real)
    return "\n".join(L) + "\n"
