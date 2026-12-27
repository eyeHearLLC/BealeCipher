Status: done (2026-12-09). Workstream M8.77 (H295). The plan was frozen and committed at bd568cd (2026-12-09T08:05:50) before any real score. The real pass ran from 08:05:55 to 08:23:26. **No document is flagged** for either cipher at K = 3,000 or K = all, and none by the scan route. The null stands at M8.76's planted power: B3 evidence against (0.650), B1 part 2 too weak to decide (0.166).

# M8.77: the real pass of M8.73's every-stream refinement, with Amendment 3's A2

## Where we landed

I refined every distinct stream of every English period-corpus document against the real B3 and B1 part 2 numbers. Nothing comes near M8.73's frozen thresholds. The largest refinement gain is 2.71 for B3, against thresholds of 3.78 (K = 3,000) and 4.04 (K = all). For B1 part 2 it is 2.33, against 3.89 and 4.26. Inside the K = 3,000 shortlist, the largest gains are 1.95 (B3) and 1.60 (B1 part 2). All of these sit inside the shuffled-key null's range: M8.73's null maxima over all documents were 3.22 (B3) and 2.92 (B1 part 2).

None of the top-5 documents passes A2 by either route. The largest held-out z is 1.59 for B3 and 0.79 for B1 part 2 on M8.75's check, against a mark of 3.0. This adds an every-stream null to M8.67's and M8.74's.

| Cipher | Documents scored | Flags, K = 3,000 / K = all / scan route | Largest gain (threshold K = 3,000 / K = all) | Planted claim power at Beale's slip rate (M8.76, A2 by either route) | Band |
|---|---|---|---|---|---|
| B3 | 10,667 (2,984 in the K = 3,000 shortlist) | 0 / 0 / 0 | 2.712 (3.776 / 4.041) | 0.650 [0.623, 0.676] | evidence against |
| B1 part 2 | 9,920 (2,979) | 0 / 0 / 0 | 2.333 (3.892 / 4.260) | 0.166 [0.146, 0.188] | too weak to decide |

The coordinator rebands. This null does not move either row: B3 stays evidence against, because its lowest slipped cell is 0.650, and B1 part 2 stays too weak to decide.

## Question

M8.73 (`results/all_streams.md`) refined every distinct stream (h1, hs, eol) of each English period-corpus document. Its frozen gate (B3 claim power at Beale's slip rate above 0.60) was not met under the frozen A2 (0.578), so no real pass was run. Under Amendment 3, A2 may also be met by M8.75's slip-tolerant check. M8.76 (`results/reband_a2.md`) re-banded M8.73 with that check: B3 claim power at Beale's rate is 0.650 [0.623, 0.676] at K = all, above the gate. Do the real B3 and B1 part 2 numbers reach M8.73's frozen gain thresholds in any document, and does a flag survive A2 (by either route) and A1 to A7?

## Design

- **Code.** `beale/m877_all_streams_real.py`. It imports, and never edits, `m873_all_streams` (`stream_rows`, thresholds), `m874_slip_scan` (`real_docs`, `real_streams`), `m875_slip_a2` (`check`, `passes`, `stat_min`), `m869_start_rule`, `m867_longer_shortlist` (`candidates`), `m857_period_planted` and `drift_refine`. Outputs go to `data/derived/all_streams_real/` and `results/all_streams_real.json`.
- **Smoke test.** The smoke test ran only with each target's numbers permuted, on 6 documents, with output to a scratch folder. No real order was scored.

## Pre-registration

Written and committed 2026-12-09T08:06 (commit "M8.77: plan frozen before the real every-stream pass"), before any real score.

**Nothing new is fitted.** No null and no threshold are drawn. Every number below is read from files frozen earlier:

| Input | Value | Source (frozen) |
|---|---|---|
| Gain threshold, B3 | 3.776 (K = 3,000), 4.041 (K = all) | `data/derived/all_streams/thresholds.json`, 2026-12-08T14:11:13, commit 7a19b59 |
| Gain threshold, B1 part 2 | 3.892 (K = 3,000), 4.260 (K = all) | same |
| Family size (K = all) | 10,750 (B3), 10,004 (B1 part 2) | same; M8.67's count of English documents |
| K = 3,000 shortlist cutoff, stored best scan z | 4.2136 (B3), 4.3875 (B1 part 2) | `data/derived/longer_shortlist/frozen.json` (M8.67), the cutoff M8.73's planted power used |
| Scan route | best scan z >= 7.0 in any kept stream | M8.57, acceptance rule A1 |
| A2, route 1 | frozen `blind_challenge.a2_refined`, both held-out halves z >= 3.0 | acceptance rule A2 |
| A2, route 2 | M8.75's check, variant `lat_slide|ext`, smaller half z >= 3.0 (both targets) | `data/derived/slip_a2/frozen.json`, 2026-12-08T21:48:16; Amendment 3 |

**Documents.** The pass scores every English-group document of the pass's ten sources, as returned by `m874_slip_scan.real_docs()`. That set is the K = all family that M8.73's thresholds were charged for (10,750 for B3 and 10,004 for B1 part 2), and it is the set M8.74's real pass scored. The four keyed corpora (Evans, ECCO, DocSouth, Wright) are a subset of it, and the report also gives their top 5 separately. Streams are rebuilt exactly as M8.74 rebuilt them (`real_streams`: the member with the stored word count; h1, hs and, where stored, eol).

**Statistic.** For each document and target, `m873_all_streams.stream_rows` scans every distinct stream and refines that stream's best scan start (m = 1, `drift_refine` defaults). This is exactly M8.73's statistic.

**Degenerate streams (M8.74's rule).** A stream whose scan z is exactly 0.0 has a single full start and sd 0. It is dropped before the document statistic is taken. Any threshold crossing that came only from a dropped stream is listed, not flagged. A document with no kept stream is not scored. The document statistic is the largest refinement gain over the kept streams, and its stream is the flagged stream.

**Flags.**
- K = all: the gain is at or above the K = all threshold.
- K = 3,000: the document's stored best scan z (`m867_longer_shortlist.candidates()`, the M8.67 ranking) is at or above the K = 3,000 cutoff, and the gain is at or above the K = 3,000 threshold.
- Scan route: the recomputed best scan z in any kept stream is at or above 7.0. M8.57 and M8.67 have already run this route on the real data and found no flag, so it is reported as a check.
- A document flagged under any of these counts as a flag. Both K results are reported.

**How a flag is read.** A flag is a threshold crossing (A1 only). It is taken on its flagged stream to A2 by both routes, with seed 2026120877. A2 is met if either route passes. A flag that passes A2 then goes to the rest of the acceptance rule, in triage order:
- the tags and A4 (artifact);
- A3, readability (word coverage against 20 null decodes, then a blind line-up with a fresh subagent);
- A5, a second copy;
- A6 and A7, date and error rate.

Each is run as far as it can be in this workstream. A flag counts as a find only after every condition passes. A flag that fails a condition is reported as that failure (for example "flagged at K = all, fails A2 by both routes"). A condition that cannot be run here (for example A5 with no second copy on disk) leaves the flag "unresolved at that condition". It is not a find, and it goes back to the coordinator. No download is made.

**Near misses.** If nothing is flagged, the report gives the top 5 documents per target by gain (K = all ranking), the top 5 within the K = 3,000 shortlist, and the top 5 in the four keyed corpora, each against both thresholds. The top 5 (K = all and K = 3,000) are also run through both A2 routes, descriptively. A near miss is a document below threshold. It is never a find and is never promoted, whatever its A2 result.

**Bands.** The planted power is M8.76's (M8.73 at K = all, A2 by either route, Beale's slip rate): B3 0.650, evidence against; B1 part 2 0.166, too weak to decide. If nothing is flagged, the result is a null at those bands. Slip-0 and slip-0.03 cells are reported as M8.76 gave them. A flag cannot raise a band. A find would replace the band with a claim.

**Compute.** Two worker processes, `NUMBA_NUM_THREADS=2`, launched from a shell script in the background. The run is resumable (rows keyed by source, id and word count) and logs to `run_real_w*.log` and `run.log`.

## Results

**Run.** `data/derived/all_streams_real/run_real.sh`, 2 workers, `NUMBA_NUM_THREADS=2`, 17.5 minutes. `real_docs()` lists 10,750 entries. Of these, 83 repeat an earlier entry with the same source, id and word count. They rebuild to the same streams and are counted once, which leaves 10,667 distinct documents, 10,372 of them in the four keyed corpora. There were 0 errors.

**Checks.**
- **Stored scan z reproduces.** Each document's recomputed best scan z matches its stored z to within 0.0005, for all 10,667 documents and both targets.
- **K = 3,000 membership.** Membership follows each document's own stored row. That gives 2,984 (B3) and 2,979 (B1 part 2) distinct documents, against 3,001 stored rows each: the 3,000 plus a tie at the cutoff, less the repeated entries.
- **Degenerate streams.** Dropped streams: 1 for B3 and 2,021 for B1 part 2. Every one of them is a stream no longer than the target's largest number (975 for B3, 2,906 for B1 part 2), where the scan has a single start.
- **Crossings from dropped streams.** Before the drop, these streams cross the threshold with astronomically large gains (division by sd 0): 1 document for B3, 763 for B1 part 2. They are listed in `results/all_streams_real.json` and are not flags. After the drop, 9,920 documents carry a B1 part 2 statistic.
- **Scan route.** The largest recomputed scan z is 6.04 (B3) and 5.79 (B1 part 2), below 7.0. This agrees with M8.57's and M8.67's real passes.

**Gain distribution (real, every scored document).** B3: median 0.74, 95th percentile 1.42, 99th percentile 1.78, maximum 2.71. B1 part 2: median 0.34, 95th percentile 1.00, 99th percentile 1.36, maximum 2.33.

**Top 5 per cipher, K = all ranking.** None is flagged. "Frozen A2" gives both held-out halves; "check" gives M8.75's statistic (the smaller half z). The mark is 3.0 on both routes.

| Cipher | Document | Words | Gain | Stream, start, slips | Stored scan z | Frozen A2 halves | Check | A2 either |
|---|---|---|---|---|---|---|---|---|
| B3 | h097_avalon 17th_century__nj08 | 990 | 2.712 | hs, 2, 6 | 1.18 | -1.88, -1.54 | -2.00 | no |
| B3 | Evans N10956 | 1,093 | 2.659 | h1, 3, 5 | 2.38 | -1.46, -0.30 | -0.67 | no |
| B3 | Evans N11109 | 1,978 | 2.641 | h1, 102, 4 | 2.94 | -0.16, 0.23 | -0.05 | no |
| B3 | ECCO K125097 | 1,101 | 2.586 | hs, 114, 5 | 2.73 | 0.54, 1.47 | 0.57 | no |
| B3 | ECCO K099329 | 985 | 2.538 | h1, 4, 7 | 1.76 | -0.09, -1.47 | -1.35 | no |
| B1 part 2 | Evans N11581 | 2,978 | 2.333 | h1, 54, 1 | 2.76 | -0.67, 0.86 | -0.62 | no |
| B1 part 2 | Evans N00032 | 3,064 | 2.314 | h1, 127, 5 | 2.67 | 1.71, -1.47 | -1.41 | no |
| B1 part 2 | Evans N00709 | 5,054 | 2.265 | hs, 1962, 2 | 3.81 | 0.36, -0.34 | -0.28 | no |
| B1 part 2 | Evans N01113 | 7,838 | 2.030 | eol, 4490, 2 | 4.28 | 0.19, -0.14 | 0.23 | no |
| B1 part 2 | Evans N14984 | 2,922 | 2.006 | h1, 8, 1 | 2.62 | 1.38, 0.52 | -0.56 | no |

In the B3 table, the h097_avalon document is outside the four corpora. Without it, the four corpora's fifth B3 document is Evans N00060, gain 2.493. All five B1 part 2 documents are in the four corpora.

Every one of the B3 top 5 is a short document: between 985 and 1,978 words, just above B3's largest number (975). Such a document has only a few dozen to a thousand scan starts, so its scan mean and sd are estimated from very few starts. Of the scored documents, 868 have fewer than 3,156 words. That is the length floor of M8.73's null pool, so the null did not sample them. Their largest B3 gain is 2.71. Among documents the null did sample (9,799), the largest gain is 2.21 for B3 and 2.27 for B1 part 2.

**Top 5 inside the K = 3,000 shortlist.**

| Cipher | Document | Gain | Stream | Stored scan z | Frozen A2 halves | Check | A2 either |
|---|---|---|---|---|---|---|---|
| B3 | ECCO K111410 | 1.952 | h1 | 4.72 | 3.01, 0.49 | 0.46 | no |
| B3 | Evans N09390 | 1.931 | h1 | 4.78 | -0.32, 2.18 | -0.29 | no |
| B3 | Wright VAC8065 | 1.859 | hs | 4.31 | 2.62, 0.44 | 0.45 | no |
| B3 | ECCO K093079 | 1.821 | eol | 4.42 | 1.71, 1.59 | 1.59 | no |
| B3 | ECCO K107078 | 1.821 | eol | 4.52 | -1.15, -0.11 | -1.28 | no |
| B1 part 2 | ECCO K033787 | 1.602 | h1 | 4.95 | 0.50, -0.30 | -0.33 | no |
| B1 part 2 | DocSouth church-brooks-brooks | 1.514 | hs | 4.72 | 0.77, 0.85 | 0.79 | no |
| B1 part 2 | ECCO K004143 | 1.478 | hs | 4.74 | 1.94, 0.17 | 0.10 | no |
| B1 part 2 | Evans N02640 | 1.462 | h1 | 5.11 | -1.03, -0.90 | -0.89 | no |
| B1 part 2 | ECCO K068251 | 1.455 | eol | 4.42 | -0.84, -1.30 | -1.26 | no |

ECCO K111410's first frozen-A2 half (3.01) is the only held-out value at or above 3.0, and its other half is 0.49, so it does not pass. Every check value is inside the range of M8.75's shuffled-key null (q99 1.35 for B3 and 1.45 for B1 part 2), except ECCO K093079's 1.59. That value is between the null's q99 and its maximum of 2.78.

Since nothing was flagged, A1 fails for every document, and A3 to A7 were not reached.

## Bands

M8.76's planted power, for M8.73 at K = all with A2 met by either route, pooled over the four corpora (n = 1,200 per cell):

| Cipher | Slip 0 | Slip 0.03 | Slip 0.062 (Beale's) | Row band (lowest slipped cell) |
|---|---|---|---|---|
| B3 | 0.998 | 0.834 (closed) | 0.650 [0.623, 0.676] (evidence against) | **evidence against** |
| B1 part 2 | 0.999 | 0.470 (too weak) | 0.166 [0.146, 0.188] (too weak) | **too weak to decide** |

The real result is a null, so these bands stand. Coverage: every English-group document of the ten sources (10,667 distinct documents), every distinct stream (h1, hs, eol), word-count keys numbered on that document, a slipped key whose fixed-offset scan peak in some stream lies within reach of `drift_refine`'s window. This null does not improve on M8.74's lattice null (B3 0.815 under Amendment 3), which is the stronger of the two for B3. It covers the same documents with a different statistic.

## Deviations

- **Post hoc gate.** M8.73's frozen gate was not met under the frozen A2 (0.578). It was met only after Amendment 3 (2026-12-08) let A2 be met by M8.75's check, and M8.76 re-banded M8.73 to 0.650. Running this real pass on that basis is a post hoc reading of M8.73's gate. No new null or threshold was drawn: M8.73's gain thresholds, M8.67's K = 3,000 cutoff and M8.75's mark are used unchanged.
- **Documents.** The brief says "every English document of the four keyed corpora". The family that M8.73's K = all thresholds were charged for, and that M8.74's real pass scored, is every English document of the ten sources (10,750 and 10,004). The pass scores that full family, which contains the four corpora, and also reports the four-corpus subset.
- **K = 3,000 membership key (after the run, before any flag was read; no effect).** The first tally keyed each document's stored scan z by source and id, as `m867_longer_shortlist.candidates()` lists them. An id can carry several different members in a source (10,319 distinct ids for 10,667 documents). Keyed that way, the code took the maximum over members, put 3,137 documents in the shortlist and matched stored and recomputed z badly for 345 documents. I re-keyed the lookup by source, id and word count, which reads each document's own stored row. That gives 2,984 and 2,979 documents in the shortlist and a z match within 0.0005 everywhere. Either keying gives 0 flags: the largest gain in the shortlist is far below the K = 3,000 thresholds under both.
- **Duplicate entries.** M8.74's `real_docs()` has 83 entries that repeat an earlier entry with the same source, id and word count. Both workers scored them, as M8.74's pass did. They are counted once.
- **Crossings from dropped streams.** Under M8.74's degenerate-stream rule, 763 B1 part 2 documents (and 1 for B3) cross the threshold only through streams that were dropped. M8.74's lattice statistic had 4 such documents. M8.73's refinement gain divides by the scan sd in the same way, so every document shorter than B1 part 2's largest number crosses before the drop. They are listed in the JSON, not flagged, as pre-registered.
- **Commit trailer.** The commit trailer names Claude Opus 5.5, the model that ran this workstream, not the "Sonnet 5.5" line in the brief.

## Not covered

- The same limits as M8.73 apply. Not covered: other-Latin documents, keys numbered on another edition of the key text, families other than word count, and OCR drift between copies. Credit in the planted run is given only within +-12 of the true start in the encoder's stream.
- The refinement starts only from each stream's best scan start. A slipped key whose scan peak is far from the true start in every stream is missed. This is the remaining loss that M8.73 named: flag power at Beale's rate is 0.68 for B3 and 0.19 for B1 part 2.
- M8.73's null pool covers documents of at least 3,156 words. Shorter documents (868 for B3, 121 for B1 part 2) are in the family and were scored, but the null did not sample them. Their scan sd comes from few starts. The largest real gains come from them, and all of those gains are below threshold.
- Documents shorter than a target's largest number cannot be scored for that target. Their streams are dropped as degenerate.

## What would change the verdict

- A statistic with more flag power on slipped keys than this pipeline's 0.68 (B3) and 0.19 (B1 part 2). M8.74's lattice scan already reaches 0.86 and 0.63, and its real pass was null too.
- For B1 part 2, a held-out check that fits each half better (M8.75's note: a bounded window around the flagged start, with its own null).
- A real document above any frozen threshold, taken through A2 and A3 to A7.
