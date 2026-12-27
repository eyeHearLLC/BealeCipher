# Acceptance rule: what counts as a find

**Frozen 2026-12-04**, before the full-Gutenberg scan hits were triaged and before any M8 test scored the real ciphers.

This file decides in advance what counts as a find, so that no later choice can be tuned to a result. Every published "solution" of B1 or B3 has failed this kind of discipline: a threshold or a reading rule was picked after looking at the output.

**Changing it.** Any change must go in a dated **Amendments** section at the end of this file, with the reason. An amendment applies only to hypotheses that have not yet been scored.

Every hypothesis tested is listed in `results/hypothesis_ledger.md`, together with its family, threshold and control power.

## Three kinds of claim

| Kind | Meaning | Example |
|---|---|---|
| **A. Decipherment** | A key or method turns B1, B1 part 2 or B3 into a message. | "B3 is a book cipher on text X; it reads …" |
| **B. Construction source** | The numbers were drawn from a text or by a procedure, without carrying a message. | "B3's numbers were made by walking down book Y's word list." |
| **C. Closure** | A hypothesis family is ruled out, with a stated power, over a stated coverage. | "No Gutenberg text is a word-initial key with ≥ 70% correct numbering." |

## A. Decipherment: every condition must hold

**A1. It beats the threshold for its whole search family**, at family-wise α = 0.01 over every hypothesis in that family. The family's hypotheses are listed in the ledger. Existing thresholds:
- **Sliding-start key scan** (M6, Gutenberg, letter count): z ≥ 7.0. Noise reaches a maximum of about 5.6–5.8 over ~24 million starts.
- **Slip-tolerant refinement** (`beale/drift_refine.py`): gain ≥ `gain_thresholds.a0.01` for the actual number of candidates K.
- **Any new family** uses its own null's family-wise threshold. That threshold is written into the family's report before the real ciphers are scored.

**A2. It holds up on held-out halves.**
- Fix every free parameter (key start, slips, offsets, cut points, choice of key) using one half of the cipher only.
- Decode the other half with those parameters unchanged. It must score a quadgram z ≥ 3.0 against its own shuffled null (no search, so one-sided p ≈ 0.001).
- Do this for both directions of the first-half/second-half split.

How this calibrates (2026-12-04):
- B2 on the DoI gives held-out halves of z 21.2 and 19.8.
- English decodes of B3's length with 50–80% of letters correct give halves of z 3.3–11.8.
- So the rule keeps any decode at least 50% correct.

**A3. The plaintext is readable, judged blind.**
- **(i) Word coverage.** Coverage is the share of decoded letters that fall inside dictionary words of 3 or more letters, under the best segmentation, using a dictionary built from pre-1890 text. The decode's coverage must exceed that of every one of 20 null decodes from the same pipeline (the top decodes found on shuffled ciphers).
- **(ii) Line-up.** The decode is shown, unlabeled and in shuffled order, with 9 such null decodes to a reader who has no project context (a fresh subagent). The reader must rank the real decode first.
- **(iii) Content last.** What the text says is considered only after (i) and (ii) pass. "It mentions a county" is not evidence.

**A4. It is not an artifact.**
- The triage tags must all be false. The tag thresholds are:
  - `decode_ioc` ≤ 0.12;
  - `index_like` ≤ 0.8;
  - `cap_density` ≤ 0.6;
  - and not both `cap_density` > 0.35 and `index_like` > 0.55.
- The key span must be running prose or a document. It must not be an index, catalog, word list, table, directory, verse-number column or other list whose ordering produces alphabetical runs.

**A5. It reproduces from a second copy.** Run again on an independent copy of the key text. That can be another Hugging Face copy, the Gutenberg mirror, a scan, or another edition. It must give the same start and pass A1–A2.

**A6. The date fits.** An edition of the key text must have existed by 1885. The claim must also say whether it existed by 1822, the date of the story.

**A7. The error rate is plausible.** After slip refinement:
- at least 70% of numbers decode to the plaintext letter (the range the M6 calibration was built for);
- the slips look like Beale's own: rare, mostly ±1, and tied to the numbering rather than scattered.

## B. Construction source: every condition must hold

- **B1. Detection.** It beats the family threshold under A1. For example, the fabrication detector (alphabet walk) at z ≥ 7.0.
- **B2. It beats the DoI.** The fitted fabrication model using the candidate text must explain the numbers better than the same model on the DoI, judged by held-out log-likelihood on the half not used to fit.
- **B3. Not an artifact, and reproduced.** Conditions A4 and A5 hold. Indexes and alphabetical lists produce alphabet walks naturally, so a hit in one counts only if it also passes B2.

## C. Closure: a family's status

A **planted control** is a known key or message of the same length, with B2-like error rates, run through the same pipeline. A family's status depends on how often the control is found at the family's threshold:

| Control found | Status |
|---|---|
| **≥ 80%** of the time | **closed** |
| **50–80%** | **evidence against** |
| **< 50%** | **too weak to decide** |

- Every closure states its **coverage**: which texts, editions, counting conventions and cipher parts were searched.
- A closure applies only to that coverage. "No key found" never stands alone.

## Process

1. **Before** any new test scores B1, B1 part 2 or B3, its report records the threshold, the null and the control's power.
2. Scan hits are triaged in this order:
   1. the tags;
   2. A4 (artifact);
   3. a by-eye read;
   4. A2 (held-out halves);
   5. A3 (readability);
   6. A5 (second copy);
   7. A6–A7 (date, error rate).
3. Every hit that reaches A2 is logged in the ledger, whatever the outcome.
4. This rule applies to the full-Gutenberg scan hits (`data/derived/gutenberg_scan/hits.jsonl`), the letter-count scan, the refinement pass and every M8 workstream.

## Amendments

### Amendment 1 (2026-12-04): numeric sources (ledger H231). Applies before H231 is scored.

**The gap.** Claim type B did not cover a fourth possibility: the numbers were **copied from printed numerals**, such as an index's page numbers, a table or a list of figures, rather than looked up as word positions.

**The new claim type.** Call it **B-numeric**. A claim of this type needs all of the following:

- **N1. Beats chance across the whole search.** It is a run of consecutive cipher numbers that appear, in order, as printed numerals in one text. A short gap is allowed only if its size and cost are fixed beforehand. The run must be more unlikely than family-wise α = 0.01 over every text, start position and target searched. The null keeps each text's own numeral distribution: the text's numerals shuffled within the text, and the cipher order shuffled.
- **N2. Long enough to matter.** The run covers at least 20 consecutive cipher numbers, or 5% of the target, whichever is larger.
- **N3. Reproduces and dates.** Conditions A5 (a second, independent copy) and A6 (the date) hold. A4 does not apply, since an index or a table is exactly what this claim is looking for.
- **N4. The control is found.** A planted run copied from a real index, with B2-like slips, must be found at the threshold before any real cipher is scored. Its power is reported with the result.

### Amendment 2 (2026-12-05): spelling only

Spelling normalized to US English (two words in A4 and B3 and the catalog line). No condition, threshold or wording of substance changed; it applies to every hypothesis, scored or not.

### Amendment 3 (2026-12-08): a slip-tolerant held-out check for slipped keys (ledger H293, M8.75). Applies to hypotheses not yet scored.

**The gap.** A2 as written fits the start and slip profile with the fixed-offset scan's best starts, which fails for slipped keys: at Beale's slip rate frozen A2 passed only 55% of B3 and 22% of B1-part-2 candidates found by the slip-tolerant lattice scan (M8.74, `results/slip_scan.md`).

**The change.** For a candidate found by a slip-tolerant statistic (the M8.74 lattice scan or its successors), A2 may be met by the **slip-tolerant held-out check** of `beale/m875_slip_a2.py` (variant `lat_slide` with the bounded `ext` decode, as frozen in `data/derived/slip_a2/frozen.json`) in place of `a2_refined`. Everything else in A2 stays: every free parameter is fixed on one half only, the other half is decoded with them, both directions of the split are done, and the smaller held-out quadgram z must reach the frozen pass mark (3.0 for both targets, set from the shuffled-key null so that the false pass rate is no higher than frozen A2's: 0 of 9,038 for B3, 1 for B1 part 2, the same document). A candidate may pass A2 by either route. The candidate must still beat its own family-wise A1 threshold (the lattice family's, `results/slip_scan.md`) and every later condition A3 to A7.

**Power, on the record.** Claim power at Beale's slip rate with this check: B3 0.815 (0.792 to 0.836), B1 part 2 0.37 (M8.75, `results/slip_a2.md`). A new family that uses the check reports its own power and null before its real ciphers are scored.

**What does not change.** Bands already published stay as measured; the ledger rows H292 and H293 keep their lowest-cell band (too weak to decide). No real candidate has passed either route.

### Amendment 4 (2026-12-10): a count corrected; no threshold changes

Section A's sliding-start line says the noise maximum of about 5.6–5.8 was over "~24 million starts". The 97-text search of M6 held about 14.4 million starts per target (43 million over its three targets), under either tokenizer; 24 million matches neither (double check of 2026-12-09, `results/M6_report.md`). The threshold z ≥ 7.0 and every other line are unchanged: √(2 ln N) is 5.7 at 14.4 million and 5.9 at 43 million, and the largest noise z in the regenerated search is 5.64. The limits of z ≥ 7.0 over the later, larger passes are stated in `results/final_verdict.md` and `results/methods_audit.md` as before.

### Amendment 5 (2026-12-13): positive claims, claim type D. Binds claims not yet made; for claims already made it may lower a label, never raise one.

Adopted 2026-12-13. It was written after every current positive claim had been scored, so for those claims it is used only in the lowering direction. A bar written after the results cannot be allowed to certify them.

**The gap.** Claim kinds A to C do not cover positive claims about origin: "invented rather than genuinely encoded", "written by the narrator rather than by another writer", "built with text X in hand rather than without it", "worded later than date Y". Until now their confidence words were judgments, set after the methods audit (`results/methods_audit.md` §1).

**D. Positive claim.** A claim that the ciphers or the pamphlet have some origin or property, stated against a rival. A claim that passes A is labeled **certain**. Claims that no key exists are closures (C), not D.

Before the target is examined, the claim's report states the following.

- **D1. The rivals.** At least one modeled alternative. The evidence is always judged against the **strongest** rival modeled.
- **D2. The statistic and the variants.**
  - The statistic that decides: a p-value against the rival, or a Bayes factor or likelihood ratio.
  - The variants it must survive: reference classes, feature sets, model versions, parameter choices.
  - Each variant is listed before results are seen. A variant added later is reported, and it counts if it is weaker.
- **D3. Held-out judgment.** Statistics used to fit a model are not used to judge it.
- **D4. A known case.** Where one exists, the same method gives the right answer on a case whose answer is known, such as B2 as a genuine cipher. A method that misclassifies the known case cannot carry the claim alone.

**The weakest stated variant, judged against the strongest rival, sets the label.**

| Label | The weakest variant must reach | And |
|---|---|---|
| **very strong** | p ≤ 0.001, or a Bayes factor or likelihood ratio ≥ 150 | D1–D4 met. The statistic was fixed before it was seen; a lead from the same data does not count. |
| **strong** | p ≤ 0.01, or a ratio ≥ 20 | D1–D3 met, and D4 where a known case exists |
| **moderate** | p ≤ 0.05, or a ratio ≥ 3 | D1 and D3 met |
| **weak** | anything that favors the claim but falls short of moderate | |
| **cannot decide** | no rival is disfavored at the moderate level, or every modeled hypothesis (the claim and its rivals) fails the held-out checks | |
| **not testable** | no observable separates the claim from its rival | |

- **Empirical p.** It counts only if the null has enough draws to resolve it: at least 10/α. A p from a fitted tail counts if the fit is checked on held-out draws. Otherwise the label is capped at the level the draws can resolve.
- **Ratios.** A ratio is read at its stated lower bound where the report gives one.
- **Scope.** Every label carries it: "within the models built".

**Applied on adoption (lowering only).**
- "B3 is invented numbers" goes from moderate to **weak**. Against the strongest rival, a deliberate pair-avoiding encoder (H064), coverage of 1–99 gives p = 0.058 in its weakest version. The rival fits the fit statistics better in three of four versions. The pair count fails the known case (H263).
- "The letters as printed are in the narrator's idiom and in wording later than 1822" goes from strong to **moderate**. The idiom ratio is at least 3.5 with passages from different works as the reference. The dating ratio is about 14 : 1 without the words Nickell had flagged.
- "B1 part 1 was built with Beale's numbered Declaration in hand" stays **very strong**. M8.87 (H305, `results/b1_numbering_tail.md`) found a family-wise p ≤ 0.0001 over 363 numberings and offsets, from 10,000 shuffles, for `B1[:206]`, `B1[:207]` and whole B1.
- B2 stays **certain**; it passes A. "B1 part 2 is invented too" stays **cannot decide**.
