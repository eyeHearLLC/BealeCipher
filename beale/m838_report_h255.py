"""M8.38 report: the H255 section and the closing sections (rendered by beale/m838_report_text.py)."""

TN = {"B1": "B1", "B1p2": "B1 part 2", "B1p2_207": "B1[207:]", "B3": "B3", "B2": "B2"}


def h255_section(h, hr, fz, table, pct):
    L = ["## 7. H255: Hammer's Magna Carta keytexts (step 4) and the \"not Latin\" rule", ""]
    if not h:
        return L + ["Not yet calibrated.", ""]
    L += ["**Identification.** Table 1 (p. 16) names three sources: the *Encyclopaedia Britannica* (the Latin and "  # us-english: ok
          "English preamble of John's charter, \"short, sanitized\", 180 and 228 words), Stubbs's *Select Charters* "
          "(Latin, John 1215 at pp. 284 and 292, Henry III 1225 at p. 350) and Swindler's *Magna Carta: Legend and "
          "Legacy* (1965; seven English versions of John 1215 and Henry 1225, with or without the preamble, and with "
          "Swindler's brackets, italics and bold kept or dropped). Hammer used only the first 180–692 words of each. "
          "**None of the twelve exact texts is held.** The page numbers fit Stubbs's 9th edition (1913, rev. Davis); "
          "the Britannica edition is not given; Swindler is in copyright. Rows for each, with source, file size and "  # us-english: ok
          "checksum where a metadata request gave them, are in `data/raw/hammer_magna_carta.planned_manifest.tsv` "
          "(awaiting approval; nothing fetched; Swindler is a sign-in lending copy). <!-- us-english: ok -->", "",
          "**Held substitutes** (other editions of the same documents, from Project Gutenberg texts already in the "
          "local copies):", ""]
    rows = [[v, d["words"], d["letters"], d["source"]] for v, d in h["versions"].items()]
    L.append(table(["text", "words", "letters", "source"], rows))
    L += ["", "No Henry 1225 English text is held (Hammer's runs 6, 8, 9), nor his 1968 essay (run 14).", "",
          "**Scans.** (a) Hammer's own protocol on the held substitutes cut to his word counts (15 keytexts with the "
          f"DoI; {h['n_protocol_cells']} decode cells per cipher: Methods I–IV × his lags × English and, for Latin "
          "keytexts, Latin quadgram models; each decode's z against 100 shuffles of the cipher; threshold = 99th "
          "percentile of the family maximum over 200 more shuffles). (b) The project's sliding scans on the full held "
          "texts, word initials and letter stream, every start, English and Latin models (threshold the same way). "
          "Planted keys: B2-like English encodings (first occurrences weighted exp(−0.17 r), 1% slips) keyed to each "
          "keytext at its first word (a) or at a random start (b), at the cipher's length. (c) Hammer's \"not Latin\" "
          "comparison: D = mean chi-square over his Latin keytexts minus that over his English keytexts, for plants "
          "encoded on a Latin key (the 1217 charter) and on an English key (a period book).", ""]
    rows = []
    for t, r in h["targets"].items():
        a, b, c = r["protocol"], r["slide"], r["latin"]
        rows.append([TN[t], f"{a['thr']:.2f}", f"{pct(a['power_mean'])} (min {pct(a['power_min'])})",
                     f"{b['thr']:.2f}", f"{pct(b['power_mean'])} (min {pct(b['power_min'])})",
                     f"{c['I']['D_english_key_median']:.0f} / {c['I']['D_latin_key_median']:.0f}",
                     f"{pct(c['I']['share_latin_key_D_positive'])}",
                     f"{pct(c['I']['power_call_latin'])} / {pct(c['III']['power_call_latin'])}"])
    L.append(table(["cipher", "(a) threshold z", "(a) power", "(b) threshold z", "(b) power",
                    "(c) median D, English / Latin key (Method I)", "(c) Latin-key plants with D > 0 (Hammer: "
                    "\"not Latin\")", "(c) power to call a Latin key Latin, I / III"], rows))
    L.append("")
    if hr:
        L += ["**Real pass.**", ""]
        rows = []
        for t, r in hr.items():
            a, b = r["protocol_best"], r["slide_best"]
            rows.append([TN[t], f"{a['z']:.2f} ({' '.join(str(x) for x in a['cell'])})" + (" **hit**" if a["hit"] else ""),
                         f"{b['z']:.2f} ({b['text']}, {b['conv']}, {b['model']}, start {b['start']})" +
                         (" **hit**" if b["hit"] else ""),
                         f"{r['D']['I']['value']:.0f} / {r['D']['III']['value']:.0f}"])
        L.append(table(["cipher", "(a) best z (keytext, method, lag, model)", "(b) best z", "D, Methods I / III"], rows))
        L.append("")
    return L


def tail(real):
    return [
        "## 9. Deviations", "",
        "- *Readings fixed after step 1, before any null rank:* Kasiski uses next-occurrence distances and modulo uses "
        "α = 0.005 because those reproduce his B1/B2/B3 columns best (step 1 compared raw values only). Hammer's "
        "autoregression is not reproduced by any reading; both readings tried hardest are kept as features.",
        "- *Range conditioning:* the brief asks for null and controls of the target's length and range. The fitted "
        "F model can run past the cipher's largest number, so every set is conditioned on max ≤ the target's "
        "largest number (decided before calibration, after a smoke test showed F_B3 draws up to 1,934).",
        "- *Fitted genuine control for B1:* no genuine model is fitted to the whole of B1; the genuine encoders "
        "fitted to `B1[206:]` are run at B1's length.",
        "- *H255:* none of Hammer's exact texts is held; other editions of the same documents stand in, and the "
        "Henry 1225 English versions are missing entirely. Reading-rule scans (page and line units) are not run: no "
        "held copy keeps a printed layout.",
        "- *Post hoc:* section 6.1 (parity habit, range) was run after the real pass and changes no band.",
        "- *Manifest row 6* (Statutes of the Realm, 1810) names the first identifier of an IA series whose volume "
        "number is not in the metadata; the volume must be confirmed before any fetch.",
        "- *Hammer's \"cross sums\":* read as digit sums mod 26 compared with English, the only reading that fits "
        "\"compared with English letter frequencies\"; no value is printed, so it cannot be checked.", "",
        "## 10. What would change the verdict", "",
        "- The CS, NS and HS card decks or Hammer's CRYPTA printouts (offered for inspection at UNIVAC in 1970, p. 4) "
        "would add three real 1968 hand-made sequences to the human benchmarks and would settle the autoregression "
        "reading.",
        "- A fabrication model that prefers even numbers and multiples of 5 and 10 (as a writer working from a page "
        "with printed markers would), and one that occasionally throws a number as far out as B1 part 2's 2,906, "
        "would test whether the calls on B1 and B1 part 2 survive a null that shares those habits. If they did, "
        "Hammer's modulo observation would stand as a genuine-encoder habit, still not as evidence of a message.",
        "- For B3 the band is closed at 94% power against genuine encoders fitted to B3's shape; only a genuine "
        "encoding scheme unlike both the M3 encoders and the fitted ones could still look like B3 to these tests.",
        "- Hammer's exact keytexts (Stubbs 9th edition, Swindler, the Britannica preamble) after approval of the "  # us-english: ok
        "manifest: they would replace the substitutes in section 7 with the same frozen thresholds; a hit would go "
        "through A1–A7.", "",
        "## Files", "",
        "- Code: `beale/m838_hammer.py` (runner), `beale/m838_stats.py` (CRYPTA/CRYPTT statistics), "
        "`beale/m838_printed.py` (transcription), `beale/m838_h255.py` (Magna Carta), `beale/m838_report*.py`.",
        "- Data: `data/derived/hammer_replication/` (`ocr/` page images and text, `hammer_printed.json`, "
        "`reproduce.json`, `sims/`, `calib.json`, `lda_*.npz`, `frozen.json`, `h255_*.json`, `real.json`, `run.log`).",
        "- Manifest (not fetched): `data/raw/hammer_magna_carta.planned_manifest.tsv`.",
        "- Rebuild: `NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m838_hammer transcribe|reproduce|sims|calib`, "
        "`.venv/bin/python -I beale/m838_h255.py manifest|calib`, then `freeze`, commit, `score`, "
        "`.venv/bin/python -I beale/m838_h255.py score`, `report`.", ""]
