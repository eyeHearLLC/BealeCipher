Status: **done** (2026-12-05). Design frozen 14:38; threshold and power frozen 17:03 (before the real pass); real pass finished 19:25; post-hoc edition-drift power 19:45.

# M8.22 B1 part 2 against slipped keys: raising the power

Workstream M8.22. Code: `beale/b1p2_slip.py`. Data: `data/derived/b1p2_slip/`.

## Where it landed

**No slipped key for B1 part 2 in the 56,765 English-stream Gutenberg books.**
- 0 of 113,515 candidates reach the frozen threshold S ≥ 5.683.
- The best is 4.65, below the corpus-wide null's own maximum of 4.92.
- The real score distribution matches the null at every quantile.

**The verdict depends on how the key was numbered and what it encodes:**

| How the key was numbered, and the plaintext | Power at Beale's slip rate (0.062) | Status under the acceptance rule |
|---|---|---|
| On the copy scanned, prose plaintext (frozen figure) | **0.85** (0.853 ± 0.018; post-hoc re-measure 0.857, 0.80–0.90) | **closed** |
| On the copy scanned, name-list plaintext | 0.54 (0.47–0.61) | evidence against |
| On a period edition, prose plaintext | 0.56 (0.49–0.63) | evidence against |
| **On a period edition, name-list plaintext** (the realistic cell) | **0.32 (0.26–0.39)** | **too weak to decide** |

- **A claim about keys numbered in period books is governed by the last row.** Beale would have counted words in a printed edition of his day, not in a Gutenberg transcription, and the review takes a list-like plaintext as the conservative case. The frozen same-edition prose figure covers only a key numbered on the very copy that was scanned.
- **The new pipeline raises the power 2.4–4.6 times in every cell.** The earlier figures, from `results/edition_drift.md` with the old pipeline, were 0.36, 0.12, 0.22 and 0.07.

**The question.** Is B1 part 2 (`B1[206:]`, 314 numbers, largest 2906) a book cipher on an English-stream Gutenberg book whose words Beale numbered with Beale-like counting slips? The earlier "every book's top 3" refinement (scan_triage §3) found nothing, but its power was about 37%, so it was too weak to decide.

## 1. Where the power was lost

The test used 300 planted keys, planted exactly as `drift_refine.cal_synth` plants them:
- slips at the Declaration's rate (5 per 81 intervals), with the type mix +1 60%, −1 20%, +10 15%, −10 5%;
- B1 part 2's length and number distribution;
- host and plaintext books from drift_refine's host pool;
- seed 7, in `data/derived/b1p2_slip/diag.json`.

Each key was then run through the old pipeline (plain sliding quadgram, each book's top 3 starts, refinement gain against the K = 340k threshold):

| Old pipeline | Share of planted keys |
|---|---|
| True start is in its book's top 3 by the plain scan score | 0.41 |
| Refinement at the true start passes the threshold (or is a z ≥ 7 scan hit) | 0.73 |
| **End to end** | **0.32** (drift_refine's own calibration: 0.37 ± 0.06) |
| Lost **only at the candidate stage** (would pass if refined) | **0.41** |
| Lost only at the refinement stage | 0.09 |
| Lost at both stages | 0.18 |

**The candidate stage is the dominant loss.** A slip shifts every later word, so the plain alignment keeps only the letters before the first slip. B1 part 2 is especially exposed: its median number is 125, and P(no slip in the first 10 intervals) is only 0.53.

**More starts per book would not fix it.** The rank of the true start under the plain score climbs slowly:

| Rank ≤ | 1 | 3 | 10 | 30 | 100 | 300 | 1000 |
|---|---|---|---|---|---|---|---|
| Share of planted keys | 0.35 | 0.41 | 0.48 | 0.54 | 0.61 | 0.71 | 0.84 |

Reaching 84% would need k ≈ 1000 per book, about 10^8 refinements. The threshold would then rise above most keys' gain.

## 2. The fix: a slip-tolerant candidate score

**(a) Unigram decade DP (`udp`).** Each decoded letter carries independent evidence: llr = log2 P(English letter) / P(word initial) (`m6_keysearch.LLR`).
- Letters are grouped by the decade of their number.
- The best path of cumulative offsets over the occupied decades is found by an exact Viterbi over every start at once, using the marker model of `drift_refine` (steps 0, ±1, ±2, ±9, ±10, ±11, ±20; cost = penalty 12 bits × slip_cost).
- A slip then costs one penalty, not every later letter.
- Quadgrams cannot do this, because they need four consecutive cipher letters on one offset.
- Cost: about 0.8 s per million words (2 threads), about 2× the plain sliding score.

**(b) Combined score and rescoring.**
1. comb = z(udp) + z(plain quadgram), on the book's own scale.
2. Take peaks at radius 12, and keep the top 200 by comb.
3. Rescore each by z(quadgram mean of the decode along its udp traceback profile) + z(udp). This costs 0.3 ms per peak.

**(c) Refine only each book's top 1**, from two starting profiles: the best constant offset (as in drift_refine) and the udp traceback profile.

**(d) Statistic** (pooled English scale: the median per-book mean and SD of the B1 part 2 sliding score over the English-stream books, per variant):

  S = max(gain from constant start, gain from udp start) + 0.5 × z_const

Candidate stage on planted keys at the Declaration rate (frozen controls, 400 trials):

| Stage | True start found |
|---|---|
| Old: plain quadgram, top 3 | 0.41 |
| comb, top 1 / top 3 | 0.72 / 0.79 |
| comb top 200, then rescored: **top 1** | **0.94** (0.975 within the top 200) |

**Design choices were made on pilot seeds only** (`pilot_controls{,2,3}.json`, `pilot_null{,2,3}.json`).
- Tried: udp penalty 4–30; comb weights 0.5–2; top-k 1–10; and statistics gain (as before), max-of-two-inits gain, z_ref, gain + a·z_const (a = 0.3, 0.5, 0.7), and adding the rescore value.
- The rescore value inflates the null (it is a book-scale quantity) and was dropped.
- Top 1 beats top 2–10 because the threshold grows with K faster than the list gains.

## 3. Frozen before scoring B1 part 2 (`data/derived/b1p2_slip/design_frozen.json`, written 14:38)

- **Coverage:**
  - 56,765 English-stream books (`scan_final/results_english_baseline.jsonl`: B3 baseline mean > −7.8, so non-Latin and other-Latin books are excluded), all in the GPU stream cache;
  - both counting conventions (hyphenated word = 1 and = 2);
  - only variants with ≥ 2906 + 99 words (≥ 100 starting points).
  - Mirror-only books (not in the cache) are not covered.
- **Candidates:** one per book and variant, K ≈ 113k.
- **Threshold rule:** a corpus-wide null. The identical pass is run with B1 part 2 shuffled afresh for every book and variant (seed 822022).
  - An exponential tail is fitted to the 1000 largest null S.
  - T = u + β ln(1000/0.01), so that K · P(S > T) = 0.01 (family-wise α = 0.01).
  - The null is computed on the actual corpus, so the extrapolation runs only from the 1000th largest of K values, not from a few thousand.
- **Power rule:** fresh planted controls (seed 822001, 400 trials, Declaration rate). A key is detected when its true start (within 12) is its book's top-1 candidate and S ≥ T. Also run: rate 0.03 (seed 822003, 200 trials) and rate 0.09 (seed 822009, 200 trials).

**Frozen 17:03, before the real pass started** (`threshold_frozen.json`, `power_frozen.json`):

| | Value |
|---|---|
| Corpus-wide null | K = 113,515 candidates (every book and variant, cipher shuffled); null max S = 4.92 |
| Tail fit | 1000th largest u = 3.32, β = 0.205 |
| **Threshold (α = 0.01)** | **T = 5.683** (α = 0.05: 5.353) |

**Control power at T, same edition, prose plaintext** (fresh seeds). As in `drift_refine.cal_synth`, the key is numbered on the same digital copy that is scanned and the plaintext is prose. §5 adds the edition-drift and name-list cells.

| Slip rate | Trials | True start is its book's top candidate | S ≥ T at the true start | **Power α = 0.01** | Old pipeline's candidate stage (top 3) |
|---|---|---|---|---|---|
| 0.03 | 200 | 0.995 | 0.99 | **0.985 ± 0.009** | 0.675 |
| **0.062 (Declaration)** | 400 | 0.938 | 0.898 | **0.853 ± 0.018** | 0.405 |
| 0.09 | 200 | 0.835 | 0.69 | **0.625 ± 0.034** | 0.21 |

- At the Declaration's rate the same-edition prose power is **0.85**, up from 0.32–0.37. That is above 0.80, so for keys numbered on the scanned copy itself a null result is a **closure** at Beale's own slip rate. At a 0.09 slip rate a null result would be only evidence against.
- If z ≥ 7 scan hits are also counted as detections (drift_refine's convention), the Declaration-rate power is 0.87.

## 4. Result (real pass, 17:04–19:25)

All 154 cache shards were scored: 56,765 books, 113,515 book variants, one candidate each.

- **Flagged at α = 0.01 (S ≥ 5.683): 0.** At α = 0.05 (S ≥ 5.353): also 0.
- **Real against null.** The B1 part 2 scores follow the shuffled-cipher null:

| | Median | q90 | q99 | q99.9 | Max | S ≥ 4.5 |
|---|---|---|---|---|---|---|
| B1 part 2 | 2.01 | 2.71 | 3.31 | 3.76 | **4.65** | 2 |
| Corpus-wide null | 1.99 | 2.69 | 3.29 | 3.75 | 4.92 | 1 |

**Triage of the top 5 anyway** (`triage.json`):
- No decode is English.
- A2 here is slip-aware: start and slips are fixed by the whole frozen pipeline on one half of the cipher only. On planted keys it gives held-out z of 8–10 in both directions.

| Book | Variant | S | Decode (refined at pen 15) | IoC | A2 held-out z (both directions) |
|---|---|---|---|---|---|
| #3130 *Captain John Smith* (Warner) | w | 4.65 | "filthtsinednftaswaddrteholsafl…" | 0.089 | 1.31 / 3.18: **fails** |
| #46451 *Nasby in Exile* | wh | 4.52 | "attrethakttasttpainthamtoitat…" | 0.111 | −0.10 / −0.39: fails |
| #70011 Caillié, *Travels through Central Africa*, vol. 2 | wh | 4.46 | "eanntmnceweenneesesenonebeeneen…" | 0.240: A4 tag (IoC > 0.12) | 1.53 / −0.53: fails |
| #31698 Saintsbury, *Nineteenth Century Literature* | w | 4.42 | "ahaeobpsepoawiistafonaotos…" | 0.099 | −0.35 / −0.43: fails |
| #35830 *CIA World Factbook 2010* | w | 4.37 | "enueedeededeesddeundteneeed…" | 0.319: A4 tag | 1.09 / 0.55: fails |

Two of the five are table or index artifacts (IoC tag). All five are below threshold, and none passes A2.

## 5. Post-hoc power with edition drift and name-list plaintexts

**This is a post-hoc power measurement of the frozen detector.** T = 5.683 and every design choice stay frozen, and B1 part 2 is not re-scored. The coordinator asked for it on 5 Dec, 17:40, after the review in `results/edition_drift.md`. Its design was written here before the trials ran.

| Element | Design (`b1p2_slip.drift_power`) |
|---|---|
| Pairs | edition_drift's 115 keyed power-test pairs (period edition aligned to the Gutenberg copy; `edition_drift.load_pairs`, `PairData`), read only |
| Units | 2 per pair: 230 trials per cell |
| Seed | 822077, fresh |
| Slips | Beale's rate (0.062), `slipped_numbering` |
| Paired cells | within a unit the 4 cells share the key start, both plaintexts and the slip pattern, as in `edition_drift.run_unit` |
| Encoder's hyphen convention | alternates by pair + unit |
| Prose plaintext | letters of another pair's Gutenberg body |
| Name-list plaintext | `b3_fabrication_model.names_list` |
| Found | in either hyphen convention, the Gutenberg copy's top-1 candidate from the frozen pipeline lies within 12 of the true start and S ≥ 5.683 |

Intervals are exact (Clopper–Pearson) binomial 95% intervals.

**Results** (230 trials per cell, 115 keyed pairs; `data/derived/b1p2_slip/edition_drift_power.json`):

| Key numbered on | Plaintext | Found | **Power** | 95% interval | Band | Old pipeline (edition_drift.md) |
|---|---|---|---|---|---|---|
| same Gutenberg copy | prose | 197/230 | **0.857** | 0.804–0.899 | closed | 0.36 |
| same Gutenberg copy | name list | 124/230 | **0.539** | 0.472–0.605 | evidence against | 0.12 |
| period edition | prose | 129/230 | **0.561** | 0.494–0.626 | evidence against | 0.22 |
| period edition | name list | 74/230 | **0.322** | 0.262–0.386 | **too weak** | 0.07 |

- **The same-copy prose cell reproduces the frozen 0.853** on different hosts: real period books with real keyed texts, against drift_refine's host pool.
- **A name-list plaintext costs about 0.32.** Lists of names have weaker quadgram structure, so both the candidate rescoring and the refinement gain lose signal.
- **Edition drift costs about 0.30.** Drift events are extra slips that the marker model only partly absorbs, and ones larger than 42 words cut the span.

By period of the edition (exact 95% intervals; secondary, and the 1800–1849 row rests on 11 pairs):

| Period edition | same / prose | same / names | period / prose | **period / names** |
|---|---|---|---|---|
| to 1749 | 41/48 = 0.85 (0.72–0.94) | 26/48 = 0.54 (0.39–0.69) | 8/48 = 0.17 (0.07–0.30) | **7/48 = 0.15 (0.06–0.28)** |
| 1750–1799 | 69/80 = 0.86 (0.77–0.93) | 43/80 = 0.54 (0.42–0.65) | 43/80 = 0.54 (0.42–0.65) | **27/80 = 0.34 (0.24–0.45)** |
| 1800–1849 | 19/22 = 0.86 (0.65–0.97) | 14/22 = 0.64 (0.41–0.83) | 19/22 = 0.86 (0.65–0.97) | **10/22 = 0.45 (0.24–0.68)** |
| 1850–1885 | 68/80 = 0.85 (0.75–0.92) | 41/80 = 0.51 (0.40–0.63) | 59/80 = 0.74 (0.63–0.83) | **30/80 = 0.38 (0.27–0.49)** |

## 6. Verdict

**Closure (≥ 80%): within its coverage, B1 part 2 has no slipped key numbered on the scanned copy itself.** This covers:
- the 56,765 English-stream books in the stream cache, with ≥ 100 starting points and either hyphen convention;
- word-initial keys numbered with Beale-like counting slips at up to about the Declaration's rate;
- prose plaintext;
- the copy itself as the numbered text.

For comparison, the power is 0.98 at slip rate 0.03 and 0.63 at 0.09 (evidence against).

**Too weak to decide (0.32) for the realistic case:** a key numbered on a period printing of one of these books, carrying a name-list plaintext, at Beale's slip rate.
- **This cell governs any statement about Beale's actual practice.** He would have numbered a book he held, not a modern transcription. A list-like plaintext is the conservative assumption that `results/edition_drift.md` uses for its realistic cell.
- Period edition with prose, and same copy with names, are both **evidence against** (0.56 and 0.54).
- **Coverage gaps:** the 1,300 books not found in any copy, the mirror-only books not in the cache, and the other-Latin and non-Latin streams are not covered.


## Reproduce

```sh
export NUMBA_NUM_THREADS=2
.venv/bin/python -m beale.b1p2_slip baseline                    # pooled English scale -> pooled_baseline.json
.venv/bin/python -m beale.b1p2_slip diag --trials 300 --pens 12 --seed 7 --out data/derived/b1p2_slip/diag.json   # §1
.venv/bin/python -m beale.b1p2_slip controls --trials 400 --seed 822001 --topk 1 --out data/derived/b1p2_slip/controls_frozen.json
.venv/bin/python -m beale.b1p2_slip controls --trials 200 --seed 822003 --rate 0.03 --topk 1 --out data/derived/b1p2_slip/controls_rate0.03.json
.venv/bin/python -m beale.b1p2_slip controls --trials 200 --seed 822009 --rate 0.09 --topk 1 --out data/derived/b1p2_slip/controls_rate0.09.json
data/derived/b1p2_slip/run_pass.sh null                         # corpus-wide null, 2 workers, resumable (STOP file)
data/derived/b1p2_slip/after_null.sh                            # threshold -> power -> run_pass.sh real -> finish
.venv/bin/python -m beale.b1p2_slip triage --top 5              # decode, IoC, A2 for the top candidates
for i in 0 1; do .venv/bin/python -m beale.b1p2_slip drift-power --part $i/2 & done; wait   # §5, post hoc
.venv/bin/python -m beale.b1p2_slip drift-summary               # -> edition_drift_power.json
```

`data/derived/b1p2_slip/after_real.sh` chains the triage and §5. The null and the real pass each took about 2.4 h on 2 workers × 2 threads; the §5 trials took about 15 min.

## Compute

| Step | Time |
|---|---|
| Per book (both variants), 2 numba threads | about 0.45 s (udp + sliding score about 60%, rescoring 200 peaks about 25%, refinement the rest) |
| One pass over 56,765 books on 2 workers | about 2.4 h measured (3.5 h estimated) |
| Null pass + real pass + §5 | about 5 h, inside the 12 h budget |

B3 was not run through this pipeline: a B3 design, null and real pass would add about 7 h more.

## Course corrections

- The first candidate score tried, udp + plain quadgram ("comb"), reached 0.79 in the top 3. Rescoring the top 200 peaks along their udp path took it to 0.94 at top 1. The pipeline was switched before freezing.
- The book-scale rescore value was tried inside the detection statistic on the pilots. It was dropped because it fattens the null tail.
- The pilot thresholds came from exponential tails fitted to a few thousand null candidates. The frozen rule fits the tail on the corpus-wide null instead.
- After the threshold was frozen, the coordinator asked for the edition-drift cells (§5). They are post-hoc power figures for the frozen detector. Nothing frozen changed, and B1 part 2 was not re-scored.
- `design_frozen.json` was first written with a placeholder time (15:05). Only that time field was corrected to the file's real write time (14:38). No design parameter changed.
