Status: done (2026-12-07). No candidate of the unrefined mirror-book shortlist passes M8.52's size-stratified thresholds, for B3 or B1 part 2; the K = 0 refinement now covers 99.995% of its shortlist. Analysis plan frozen at 2026-12-07 10:46:41 (commit 47304b1), before any candidate was scored.

# M8.55 (H273): the unrefined part of the K = 0 shortlist

## Where we landed

- **None passes.** I refined the 42,000 candidates of the Gutenberg mirror books that the K = 0 refinement counted in its family but never refined, with the production procedure of `beale/drift_refine.py` and scored them against M8.52's frozen thresholds. The largest gain is 2.87 for B3 (mid stratum, threshold 4.548) and 2.45 for B1 part 2 (short stratum, threshold 5.503): between 0.43 and 0.63 of the threshold in every cell. There is no survivor, so nothing went through A1 to A7.
- **Counts.** 21,390 B3 and 20,634 B1 part 2 candidates from 3,604 books were listed, as the plan expected. 42,000 had a cached stream and were refined (21,378 B3 and 20,622 B1 part 2); the scan's own z was reproduced for 41,988 of them, and 41,982 of those were scored: 21,369 B3 and 20,613 B1 part 2. The other 6 are in books under 30 starts (one book per target), refined and listed but never scored. Strata of the scored B3 candidates: short 267, mid 7,443, large 13,659; of the B1 part 2 candidates: 447, 6,507, 13,659.
- **The mirror books look like the null's books.** The gain quantiles of the scored candidates sit at the shuffled null's (for example B3 large q99 1.51 against the null's 1.47, B1 part 2 mid q99.9 1.70 against 1.71), and the number at or above 2.5 matches what the null predicts (B3: 4 / 4 / 0 against 2.1 / 2.0 / 0.5 in the short, mid and large strata; B1 part 2: none, 0.4 / 0.25 / 0.08 expected). So there is no sign of a hidden tail that the thresholds miss.
- **Coverage restated.** The stored K = 0 refinement covered 94.2% of its shortlist; with these candidates the refinement has covered 369,755 of 369,773 B3 and 361,435 of 361,453 B1 part 2 candidates (99.995% each). The 18 + 18 not covered are the candidates of books 3900 and 23646 (no stream on disk; both are partial downloads) and book 79252 (the scanned text is not a prefix of the file on disk, so the scan's starts do not line up). The three books of under 30 starts (one per target) are refined and listed but, as in M8.52, cannot be tested.
- **Verdict bands do not move.** Power is unchanged (M8.52: B3 0.68 to 0.76 and B1 part 2 0.30 to 0.40 at Beale's slip rate in the three strata); the closure now rests on the whole shortlist and not on 94.2% of it.

## Question

The K = 0 refinement (`gpu_pass.refine_k0`) counted 21,390 B3 and 20,634 B1 part 2 candidates (the 3,604 scan records that are not Hugging Face copies) in its family K but never refined them, because `drift_refine.shortlist` skips mirror books and `refine_k0` inherits that (M8.52, deviation 6; 5.8% of the shortlist). With M8.52's size-stratified thresholds, does any of them pass?

## Pre-registration (frozen 2026-12-07 10:46:41, before any candidate below was refined and scored)

Written by `beale/m855_unrefined_shortlist.py freeze` to `data/derived/unrefined_shortlist/frozen.json` (plan hash f791e1c80e3832b1) and committed
before the real pass. A change of design after this point is a dated deviation in this report.

**Question.** The K = 0 refinement counted 21,390 B3 and 20,634 B1 part 2 candidates (the 3,604 scan records that are not Hugging Face copies, i.e. the
Gutenberg mirror books) in its family K but never refined them (5.8% of the shortlist; `results/gain_by_size.md`, deviation 6). Does any of them
pass M8.52's size-stratified gain thresholds?

**Candidate list.** From `data/derived/scan_final/results_english_baseline.jsonl` (latest ok record per book): every top-3 start, under each of the
two hyphen conventions (quad: a hyphenated word counts once; quad_hs: twice) and for each of B3 and B1 part 2, of the books whose record has no
`hf:` source. This is what `drift_refine.shortlist(k = 0)` skips. The stored K = 0 file (`results/drift_refine_candidates_english_k0.json`)
holds none of these books, and stored refined plus these equal the family size (B3 348,383 + 21,390 = 369,773; B1 part 2 340,819 + 20,634 = 361,453).
List hash (sha256 of the sorted id, stat, target, start, z_scan lines): `17da5f19412589900749f2aa8fdeeff1e1bebbddebb504c91e6922647991663c`.

**Text.** The cached word streams of the mirror books (`data/derived/gpu_streams/mirror/`, built from `data/raw/gutenberg_mirror/<id>.txt` with the
scan's own tokenizer). The scan read 270 mirror books as truncated downloads (its record's byte count is a multiple of 4096 and the file on disk is
longer), so a cached stream can be longer than the scanned text; the scanned text is taken to be the first n_words tokens of the stream. Two books
(3900 and 23646) have no stream and are not located. After refinement, a candidate counts only if its plain-decode z (`z_raw`, standardized with the scan's
mean and sd) equals the stored `z_scan` to within 0.002; any other candidate is listed as "not reproduced" and is not scored.

**Procedure.** Exactly `gpu_pass.refine_k0` / `drift_refine.candidates`: `refine_batch(W, Cipher(target), starts - 1, pen = 30)` (window 12, max_seg 8, max_iter 40,
slack 30), one call per (book, stat, target), then the module's summary function (`D.summarise`, us-english: ok) with the scan's mean and sd: z_raw, z_const, z_ref and gain = z_ref - z_const.
`beale/drift_refine.py` (sha256 2356968d...) is imported, not edited.

**Strata and thresholds (M8.52, used unchanged).** A candidate's stratum comes from its own start count and word count: under 30 starts untestable (listed, never
scored), 30 to 999 short, 1,000 starts or more and under 20,000 words mid, 20,000 words or more large. The thresholds are M8.52's primary ones
(family-wise alpha 0.01 over the whole K = 0 family of the target; plan frozen at commit 73d883a before any stratified number existed),
read from `data/derived/gain_by_size/thresholds.json` (sha256 68b3e4ca0e0e2be7...; the run refuses to start if it changed):

| Target | short | mid | large |
|---|---|---|---|
| B3 | 6.512 | 4.548 | 3.873 |
| B1 part 2 | 5.503 | 4.102 | 3.549 |

The family size K already counts these candidates (369,773 and 361,453), so no level changes by refining them.

**Decision rule.**
- A testable candidate that reproduced the scan's z is flagged if its gain is at or above the threshold of its target and stratum. Candidates between the rounded
  figures quoted in the plan (6.51, 4.55, 3.87; 5.50, 4.10, 3.55) and the stored ones are listed as well.
- A flagged candidate is a survivor: reported to the coordinator at once and sent through A1 to A7 of `results/acceptance_rule.md` in full (held-out halves, coverage and the
  blind line-up, tags, a second copy, the date, the error rate and the slip pattern). A flag is logged as degenerate if |z_ref| exceeds 50, the book's sd is below 1e-4,
  or the decode's index of coincidence exceeds 0.12; A1 to A7 still decide.
- No flag: the K = 0 "no candidate passes" extends to the refined part of the shortlist plus the candidates scored here, restated per target. The verdict bands do not
  move, because M8.52's power figures are unchanged (B3 0.68 to 0.76, B1 part 2 0.30 to 0.40 at Beale's slip rate).
- Also reported: the best gain per stratum and target against its threshold, the count at or above 2.5, the count at or above M8.52's secondary (own-family) threshold,
  the expected number of flags (0.01 x n / K), and the gain quantiles against the shuffled null's q99 and q99.9 (do the mirror books look like the null's books?).

**Run time estimate (before the run).** 200 candidates drawn at random (seed 20261207) from the 42,000 located candidates took 1.07 s with the production call (5.4 ms
per candidate, outputs discarded unseen), so about 225 s (3.7 minutes) for all of them; I allow ten minutes for reading the streams from disk. One process,
`NUMBA_NUM_THREADS=2`, resumable per stream shard (`progress.json`).

**What I had seen before freezing.** The sizes and structure of the stored files; M8.52's report; the scan records of the mirror books (word counts, start counts,
top-3 starts, bytes). To find out whether the scan's text could be reproduced from the cache, I computed, with the scan's own slide-score function, the z of the top-3 starts of the
books (the cached stream in full where its length equals the scan's n_words, the first n_words tokens where it is longer): 12,920 book, stat and target combinations of
the equal-length books reproduce the stored z, 1,076 of 1,080 combinations of the truncated books do, and the four that do not are all book 79252 (stream 25,164 words against 24,647
scanned). That is a check of the text, not a refinement; the rule above (reproduce z_raw or be listed) is its consequence. The timing run above refined 200 candidates and
discarded the outputs unseen. No gain, z_ref or slip count of any of the 42,024 candidates was seen.

## Results

<!-- tables:start -->
### Candidates by stratum and what happened to them

| Target | Stratum | books | listed | no stream | refined | reproduced the scan's z | not reproduced |
|---|---|---|---|---|---|---|---|
| B3 | short | 54 | 267 | 0 | 267 | 267 | 0 |
| B3 | mid | 1,270 | 7,443 | 0 | 7,443 | 7,443 | 0 |
| B3 | large | 2,290 | 13,677 | 12 | 13,665 | 13,659 | 6 |
| B3 | untestable | 1 | 3 | 0 | 3 | 3 | 0 |
| B1_part2 | short | 77 | 447 | 0 | 447 | 447 | 0 |
| B1_part2 | mid | 1,105 | 6,507 | 0 | 6,507 | 6,507 | 0 |
| B1_part2 | large | 2,290 | 13,677 | 12 | 13,665 | 13,659 | 6 |
| B1_part2 | untestable | 1 | 3 | 0 | 3 | 3 | 0 |

### Gain against M8.52's threshold (scored candidates only)

| Target | Stratum | scored | gain q50 / q99 / q99.9 | null q99 / q99.9 (M8.52) | **max gain** | **threshold** | max / threshold | at or above 2.5 | at or above threshold | expected flags |
|---|---|---|---|---|---|---|---|---|---|---|
| B3 | short | 267 | 0.98 / 2.616 / 2.806 | 2.416 / 3.153 | **2.8061** | **6.512** | 0.431 | 4 | 0 | 1e-05 |
| B3 | mid | 7,443 | 0.634 / 1.662 / 2.332 | 1.707 / 2.111 | **2.8693** | **4.548** | 0.631 | 4 | 0 | 0.0002 |
| B3 | large | 13,659 | 0.503 / 1.51 / 1.844 | 1.466 / 1.811 | **2.2858** | **3.873** | 0.59 | 0 | 0 | 0.00037 |
| B1_part2 | short | 447 | 0.415 / 1.81 / 2.236 | 1.803 / 2.409 | **2.4536** | **5.503** | 0.446 | 0 | 0 | 1e-05 |
| B1_part2 | mid | 6,507 | 0.188 / 1.264 / 1.698 | 1.271 / 1.712 | **2.2684** | **4.102** | 0.553 | 0 | 0 | 0.00018 |
| B1_part2 | large | 13,659 | 0.096 / 1.057 / 1.418 | 1.028 / 1.447 | **1.7019** | **3.549** | 0.48 | 0 | 0 | 0.00038 |

### Restated coverage of the K = 0 refinement

Covered = refined by the stored run, or refined here with the scan's z reproduced (untestable books under 30 starts included: they are refined, never scored).

| Target | shortlist (family K) | refined by the stored run | listed here | refined here and reproduced | of which untestable (under 30 starts) | not reproduced | no stream | **covered in all** | **share** | not covered |
|---|---|---|---|---|---|---|---|---|---|---|
| B3 | 369,773 | 348,383 | 21,390 | 21,372 | 3 | 6 | 12 | **369,755** | **99.995%** | 18 |
| B1_part2 | 361,453 | 340,819 | 20,634 | 20,616 | 3 | 6 | 12 | **361,435** | **99.995%** | 18 |
<!-- tables:end -->

## Reading the tables

**Scored and not scored.** Of the 42,024 listed candidates, 24 have no stream (books 3900 and 23646), 12 belong to book 79252 and do not reproduce the scan's z, and 6 are in the one book per target with fewer than 30 starts (book 25738, 24 starts under quad for B3; book 79705, 19 starts under quad_hs for B1 part 2); the remaining 41,982 were scored. All 41,988 refined and reproduced candidates are in `data/derived/unrefined_shortlist/refined/`. The untestable books' largest gains (2.53 for B3, 0.90 for B1 part 2) are not used for anything.

**Where the mirror books sit.** Most scored candidates are in the large stratum (13,659 per target) and the mid stratum (7,443 and 6,507), where M8.52's null is best supported. The short stratum has only 267 and 447 candidates (54 and 77 books), too few to say more than that their gains do not exceed the null's.

**Expected flags.** At the primary level the expected number of flags in these candidates is 0.0006 for B3 and 0.0006 for B1 part 2 in all: nothing was expected, nothing was found.

## Deviations

1. **`-I` not used.** The module reads only the project's JSON, the scan snapshot and the stream cache (no downloaded text), so it ran as `.venv/bin/python beale/m855_unrefined_shortlist.py <stage>`.
2. **Code written after the freeze:** only the `report` stage (tables, JSON, coverage). The first version of the coverage table counted the 12 non-reproducing candidates per target as refined; I corrected it to the rule in the plan (they stay outside the covered share) before reading the final tables. The plan hash in `frozen.json` matches the module's PLAN.
3. **The text of 270 mirror books is a longer file than the scan read** (truncated downloads at multiples of 4096 bytes). The plan's rule (first n_words tokens of the stream, then reproduce z_raw) held for 269 of the 270 books; book 79252 did not reproduce and is counted as not covered.
4. **Thresholds are the rounded values of `thresholds.json`** (three decimals): 6.512 and so on. No candidate lies between them and the rounded figures of the brief (best gains are far below), so the distinction has no effect.
5. **The null books of M8.52 are Hugging Face books**, not mirror books (they were not in the stream cache under a source label M8.52 read). I did not fit a null on mirror books; the quantile comparison above is the check that they behave alike.

## What would change the verdict

- A flagged candidate would. None exists.
- The 18 + 18 candidates not covered: books 3900 and 23646 would need their text fetched (a download needing approval) and book 79252 the scan's original text; with 36 candidates out of 42,000 and gains this far below the thresholds this is not a realistic risk, but it is why the coverage is 99.995% and not 100%.
- The limits of M8.52 carry over unchanged: the thresholds rest on a shuffled-cipher null with an exponential tail extrapolated to a per-candidate level of 3 x 10^-8, and the power at Beale's slip rate is below 0.80 for both targets.

## Files and how to reproduce

- Code: `beale/m855_unrefined_shortlist.py`. Frozen plan: `data/derived/unrefined_shortlist/frozen.json` (commit 47304b1, `git add -f`).
- Outputs: `results/unrefined_shortlist.json` (every number above, the untestable books, the non-reproducing candidates), `data/derived/unrefined_shortlist/` (`candidates.jsonl` the located list, `locate.json`, `timing_estimate.json`, `refined/<shard>.jsonl`, `progress.json`, `run.log`, `tables.md`).
- Run time: estimated 225 s (3.7 minutes) from 200 candidates; actual 141 s (10:47:08 to 10:49:30), one process with two numba threads.
- Reproduce:

```sh
export NUMBA_NUM_THREADS=2
.venv/bin/python beale/m855_unrefined_shortlist.py locate     # seconds
.venv/bin/python beale/m855_unrefined_shortlist.py estimate   # seconds
.venv/bin/python beale/m855_unrefined_shortlist.py freeze     # then commit frozen.json
.venv/bin/python beale/m855_unrefined_shortlist.py run        # about 2.5 minutes, resumable per shard
.venv/bin/python beale/m855_unrefined_shortlist.py report     # rewrites the tables block of the report and the JSON
```
