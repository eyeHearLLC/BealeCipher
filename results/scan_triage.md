Status: word scan triage **done**; slip-tolerant refinement K = 300 **done** (no find); K = 0 pass done (§3); letter-count scan **done** (no key) (2026-12-04)

# M8.2 Triage of the full-Gutenberg key search

Triage follows `results/acceptance_rule.md`, which was frozen before any of this.

- Code: `beale/scan_triage.py`.
- Frozen inputs: `data/derived/scan_final/`, with SHA-256 sums in `SHA256SUMS`.
- Outputs: `data/derived/scan_triage/`.

## Bottom line

**No key for B1, B1 part 2 or B3 in the scanned books.** Every one of the 2,957 hits (z ≥ 7) is explained, and none passes the acceptance rule.

- **No English book produced a single quadgram hit.** All 2,885 quadgram hits come from non-English books:
  - 2,840 from books in non-Latin scripts (Chinese, Greek, Cyrillic and others), whose letters all fold to "x";
  - 45 from books in other Latin-alphabet languages.

  The cause is a baseline artifact. Each book's z is measured against that book's own word stream, so any stretch of English inside a mostly foreign book stands out. Across the 61,722 books whose stream looks English, the highest quadgram z for B3 was **6.7**, below the 7.0 threshold.
- **The 72 fabrication-detector hits are lists or borderline prose.**
  - The lists: alphabetical glossaries, name indexes and a "language of flowers" list. All of these produce alphabet walks.
  - The two prose hits were for B1 part 1, at z 7.02 and 7.12. Neither can beat the DoI as a source (condition B2), because B1 part 1 is tied to Beale's DoI numbering at z = 10 at offset 0 (`results/B1_structure.json`).
- **The 19 books whose hits the tags did not explain all fail:**
  - **By eye:** no decode contains English.
  - **Word coverage:** the share of decoded letters falling in dictionary words is no higher than in shuffles of the same decode. The best coverage z is +2.69 out of 40 tests.
  - **Held-out halves (A2):** 0 of 32 tests pass. The best weaker direction is z +0.59, against a required 3.0.

## Coverage

| | Count |
|---|---|
| English Gutenberg ids in scope | 63,536 |
| Scanned | 61,379 |
| Too short for the longest number (B1: 2,906; B3: 975) | 857 |
| Not found in any copy | 1,300 |
| Books in the snapshot, including about 12,000 non-English Hugging Face (pg-en) books | 75,520 rows |
| Stream looks English (B3 quadgram baseline mean > −7.8) | 61,722 |
| Other Latin-alphabet languages (−9.0 < mean ≤ −7.8) | 10,912 |
| Non-Latin scripts, letters fold to "x" (mean ≤ −9.0) | 661 |

- **Counting conventions:**
  - **Hyphenated words as one:** all four targets (B3, B1, B1 with numbers ≤ 1312, B1 part 2).
  - **Hyphenated words as two** (Beale's convention): B3 and B1 part 2.
- **Power:** M6's calibration says a key with at least 70% correct numbering reaches z ≳ 7. The DoI buried in a host book was found at z 14.1 and 13.5.
- **Known weak spots:**
  - The roughly 6,400 books scanned only from the sedthh copy keep a key span intact about 60% of the time.
  - Keys with heavy miscounting are left to the refinement pass (below).
  - Numerals counted as words are left to M8.4b.


**Coverage correction (2026-12-05, from M8.17).** About 15% of Gutenberg-mirror responses arrive cut short, and `gutenberg_scan.Fetcher` accepted them without checking Content-Length.
- In a sample, 110 of the first 1,245 mirror-only books were truncated. That is about 9% of the scan's 3,658 mirror books, so those books were scanned only in part.
- M8.17 is re-fetching every mirror-only book, requiring the full Content-Length, and rescanning them (H099/H100). **Resolved (2026-12-05):** complete copies of 10,133 books (3,843 mirror-only, of which 405 had been scanned truncated, and 6,290 sedthh-only) were rescanned with the word, letter-count and numeral passes. There were 24 hits: 22 tagged artifacts, and 2 that fail A2 (#4656 chess, #39201 La Mothe-Fénelon). No key.

## 1. Where the hits come from

| Detector | English stream | Other Latin-alphabet languages | Non-Latin script |
|---|---|---|---|
| Quadgram (decipherment) | **0** | 45 | 2,840 |
| Alphabet walk (fabrication) | 67 | 5 | 0 |

**Rescored on a common English scale, nothing stands out.** Each book's best quadgram score was re-measured against the pooled English baseline (median mean and SD over English books).

| Target | Best quadgram hit (z) | English books' own maximum (z) |
|---|---|---|
| B3 | 8.49 (the manuscript catalog #52230) | 8.67 |
| B1 with numbers ≤ 1312 | 8.82 | 9.01 |
| B1 | 7.23 | 8.96 |
| B1 part 2 | 6.41 | 7.81 |

No quadgram hit scores higher than ordinary English books do.

## 2. The 19 books with unexplained hits

| Book | Detector | Why it fails |
|---|---|---|
| #41868 History of Kapodistrias (Greek/English) | quad B3, z 19.96 | Mixed-language baseline. Decode not English. A2 +2.71 / +0.23. |
| #25716 Ling Li Ji Guang (Chinese/English) | quad B3, B1 part 2, B1 ≤ 1312 | Mixed-language. A2 best +2.93 / −0.86. |
| #32852 Athanasis Diakos (Greek/Italian) | quad B3, z 13.30 | Mixed-language. A2 +3.93 / +0.50: fails the second direction. |
| #11291 Kameno doba (Serbian/French) | quad B3 | Mixed-language. A2 fails. |
| #30102 Gospel of Luke in Arapaho (English preface) | quad, several targets | The English preface inside an Arapaho book. A2 fails in every test. |
| #34095 History of the National Loans (Greek/English) | quad, several targets | Mixed-language. A2 fails. |
| #58160 Allen's West London Street Directory | quad B1, B1 part 2 | The hit sits in the Gutenberg license header (start 16–20), inside a directory. A2 fails. |
| #61604 Lotin avioliitto (Finnish/Tahitian) | quad B1, B1 part 2 | Mixed-language. A2 fails. |
| #59765 Czech school reader | quad, several targets | The key words are a vowel table ("a u o a a i …"). A2 fails. |
| #41226 and #39201 Correspondance diplomatique de La Mothe-Fénelon | quad B3, B1 ≤ 1312 | French headings. A2 fails (#39201 is mirror-only, so it was not reloaded; it is the same work as #41226). |
| #57629 Lucian's Dialogues | quad B1 part 2, z 7.04 | English prose at threshold. Decode not English. A2 +0.81 / +0.30. |
| #47960 Romeo and Juliet | alpha B3, z 7.89 | The alphabetical glossary ("plural doubt distrust drawn drift …"). A word list, so condition A4. |
| #30726 Cole's Funny Picture Book | alpha B3 | An alphabetical "language of flowers" list. |
| #539 Life of Kinglake | alpha B3 | The name index. |
| #39910 Omphalos | alpha B3 | The subject index. |
| #24200 American Men of Mind | alpha B3 | The name index. |
| #78622 Proceedings of the National Conservation Congress | alpha B1 part 1, z 7.12 | Prose. Cannot beat the DoI (condition B2). |
| #19297 Unfolding Destiny | alpha B1 part 1, z 7.02 | Prose. Cannot beat the DoI (condition B2). |

**Word-coverage check.** Hit decodes were stored at 120 letters.
- For each decode, the share of letters falling in words of 3 or more letters (54,551-word dictionary from period texts) was compared with 200 shuffles of the same decode.
- **Hits:** the highest coverage z was +2.69 over 40 tests.
- **Controls:** 120 letters of English at 70% correct reach z ≥ 3 in 53% of trials; at 50% correct, 2%.
- **This check is weak on 120 letters,** which is why A2 was run on full-length decodes.

**Held-out halves (A2).** Each book was reloaded from the same local copy and its word stream rebuilt exactly as the scan built it. The start was chosen on one half of the cipher, by best score over every start in the book. The other half was then decoded at that start and scored against 400 shuffles.
- **Result:** 0 of 32 tests pass.
- **Calibration:** half-ciphers of B3's length decoded at 50% correct or better give z 3.3–11.8.

## 3. Slip-tolerant refinement (K = 300): no find

**The first K = 300 run was wasted.** Its candidates were picked by scan z over all books, and the top 300 for both B3 and B1 part 2 were non-Latin-script books with z 71–414. That run is kept as `results/drift_refine_candidates_unfiltered.json`.

**The re-run used two separate candidate lists**, each with its own family-wise threshold at K = 300 (α = 0.01):
- English-stream books → `results/drift_refine_candidates_english.json`;
- other Latin-alphabet books → `results/drift_refine_candidates_other_latin.json`.

The 661 non-Latin-script books were excluded: their letters fold to "x", so no English decode is possible.

| Candidate list | Target | Refined | Best gain (book) | Threshold (α = 0.01) | Flagged |
|---|---|---|---|---|---|
| English stream | B3 | 285 | 1.51 (#29778 *The Last Voyage*) | 2.50 | **0** |
| English stream | B1 part 2 | 283 | 0.77 (#9947 *Queen Victoria*) | 2.22 | **0** |
| Other Latin alphabets | B3 | 294 | 1.95 (#73445 *Kokki-kirja*) | 2.50 | **0** |
| Other Latin alphabets | B1 part 2 | 300 | 1.28 (#71878 *Journal et fragments*) | 2.22 | **0** |

- The best decodes are runs of common initials ("sisisisss…", "dspssebaee…"), not English.
- 0 word-count mismatches: each rebuilt word stream matches the scan's exactly.
- The 15–17 candidates per list that exist only in the mirror copy could not be reloaded.
- **Power** (`results/drift_refine.md`): once a slipped key's start is on the list, refinement finds it 82–98% of the time, up to about the Declaration's slip rate. The limit is getting the start onto a 300-item list.
- **Next: the "every book's top 3" pass (K = 0)** on the English-stream list. It is queued behind the letter-count scan to share CPU, and its threshold is computed at the pooled K.


### Every book's top 3 (K = 0), English-stream books (2026-12-05)

This run used `gpu_pass refine-k0`: word streams come from the GPU stream cache, and the refinement is the CPU numba `drift_refine.refine_batch`. Output: `results/drift_refine_candidates_english_k0.json`.

- **B3:** 348,383 candidates refined, with a pooled-K threshold of 3.71 at α = 0.01. **0 flagged.** The best gain was 3.54 (#66209), and its decode is not English.
- **B1 part 2:** 340,819 candidates refined, with a threshold of 3.59. 5 were flagged, and all 5 are degenerate.
  - Four books are exactly 2,906 words long, the cipher's largest number, so each has a single starting point. Its spread is then 0, and z is effectively divided by zero (gains of about 10^11).
  - The fifth (#29367) has 9 starting points.
  - Rescored against the pooled English baseline, their refined decodes reach z 1.5–5.2. That is inside the range of all B1-part-2 candidates (maximum 8.05). None of their decodes is English.
  - Rejected under A4 as a baseline artifact. A future run should require at least about 100 starting points per book.
- **Power** (`results/drift_refine.md`): a key with Beale-like slips is found end to end about 70% of the time for B3, so this is **evidence against** a slipped key in these books. For B1 part 2 it is about 37%, which is **too weak to decide**.

## 4. Letter-count scan: no key

Rule: number n is the n-th letter of the book. The scan finished at 06:47 on 5 December.
- **Scope:** 70,375 books in all, of which 32,968 were scanned in the run after the restart (8.3 billion letters). Thresholds were z ≥ 7.
- **Hits: 2, both tagged artifacts.**
  - #32938, *First Annual Report of the Bureau of Ethnology*, a table of page numbers. Decode IoC 0.30 ("eeeoseneseee…").
  - #23865, *Hen Hai*, a Chinese text with an HTML header. Decode IoC 0.35.
- **Power:** hidden letter-count keys are found at the exact letter (median z 15.9 at B3's length, 13.8 at B1 part 2's), so for carefully counted keys this is **closed** within the scanned books.
- **Mirror books:** complete copies of the mirror-only and sedthh-only books were letter-scanned in M8.17's H099/H100 rescans, also with no key.

## Reproduce

```bash
.venv/bin/python -m beale.scan_triage                      # A2 on every untagged quadgram hit
data/derived/scan_final/run_refine.sh                      # refinement on the filtered candidate lists
```

## 5. Alphabet-walk hits passed on from M8.4b (numeral-tokenizer pass)

| Book | Target | z | Verdict |
|---|---|---|---|
| #55262 William James, *Psychology* | alpha, B1 part 2 | 7.66 | Rejected: the book was published after 1885, so it fails A6 and B3 (date). The score is at noise level for this many variant scans, and B2 (beats the DoI) was not met. |
| #71615 Bernard Capes, *Loaves and Fishes* | alpha, B1 part 2 | 7.26 | Rejected on the same grounds: published after 1885 (fails A6), and at noise level. |

*Update 2026-12-06 (M8.52, `results/gain_by_size.md`):* the pooled refinement gain thresholds of section 3 (3.71 for B3, 3.59 for B1 part 2) misfire in books under 1,000 starts. Fitted by book size at the same family-wise level the thresholds are B3 6.51 / 4.55 / 3.87 and B1 part 2 5.50 / 4.10 / 3.55 (under 1,000 starts; up to 20,000 words; larger). No stored candidate passes them, so "0 flagged" for B3 and the five degenerate B1 part 2 flags stand. 5.8% of the shortlist was counted in K but never refined.
