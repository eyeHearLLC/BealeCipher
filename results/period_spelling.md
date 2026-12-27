Status: done (2026-12-10). Gate not met (period-scorer power 0.05 < 0.50 on period-spelled B3-shaped controls), so B3 and B1 part 2 were not scored. Band for both ciphers: too weak to decide, unchanged.

**Where this landed.** Period spelling at the rate measured in two literatim journals (Lewis and Clark's, Jacob Fowler's) costs M8.9's key-free solver nothing it had. Where the solver works (618 numbers at 0.30 distinct symbols per letter), it still reads period-spelled prose: median accuracy 0.94 against 0.96 clean. Where B3 and B1 part 2 sit, its power is 0–5% with clean and with period-spelled plaintext alike. The obstacle there is search, not spelling, as M8.9 and M8.23 found. A period-spelling scorer does not change that (power 0–5%). The existing too-weak key-free rows stay too weak to decide. Spelling lowers their power by nothing measurable (0/20 → 0/20 on B3, 0/16 → 0/16 on B1 part 2, standard scorer). It is not the reason they are weak.

# M8.78 (H296) Period spelling in the key-free solvers

## Question

Would M8.9's key-free solver (`beale/keyless_b3.py`, frozen configuration screen32, order-7 letter model trained on edited printed books) have read B3 or B1 part 2 if the plaintext were written in period, non-standard manuscript spelling? Does a period-spelling scorer restore any power that spelling takes away? Pilgrim's phrase and spellings are not used anywhere in this workstream: not as crib, prior, channel example, test case or tuning target.

## Sources and selection rule (written 2026-12-10, before any power was measured)

No download. Every text comes from the local Hugging Face copy of Project Gutenberg (sedthh, already held).

**Rule** (code: `beale/m878_sources.py`):
1. **Candidates.** Books whose title or LoC subjects name a diary, journal, letters, correspondence, orderly book or personal narrative; with an author born 1700–1815 or a subject date range overlapping 1750–1840; not LoC class P (literature: dialect fiction is not manuscript spelling); at least 5,000 word tokens. Result: 543 candidates.
2. **Variant rate.** The share of a book's lowercase word tokens (≥ 3 letters) that are not in the standard lexicon but lie close to a common lexicon word (count ≥ 100). "Close" uses a spelling-weighted edit distance: vowel changes, doubled letters, c/s, c/k, s/z, i/j, u/v and u/w cost 0.5, other edits 1; the cap is 1 to 2.5 by word length; the first letters must agree (or both be vowels); the lengths must be within 2. The standard lexicon is every word seen ≥ 10 times in a fixed sample of 2,500 training books of M8.9's language model: the spellings the standard scorer has learned.
3. **Calibration.** The same rate on 362 random training books of the same era (not candidates): median 0.0023, 99th percentile 0.0322. A candidate is selected when its rate exceeds the larger of the 99th percentile and 3 × the median (cut 0.0322).
4. **Reading by eye.** Each selected book's top variants and a sample were read; a book would be dropped only for OCR noise, a foreign language, dialect or phonetic fiction, or an editor's modernization. Neither selected book was dropped.

**Selected (2 books):**

| PG | Title | Writers | Word tokens | Variant rate | In M8.9's training set |
|---|---|---|---|---|---|
| 62018 | The Journal of Jacob Fowler (1821–22; Coues's edition, printed literatim) | Jacob Fowler | 24,108 | 0.0508 | yes |
| 8419 | The Journals of Lewis and Clark, 1804–1806 (printed from the manuscripts, literatim) | William Clark, Meriwether Lewis, and others | 428,071 | 0.0421 | yes |

The next candidates fell below the cut: a science journal (0.028, OCR of formulas), Riley Root's Oregon journal (0.025), the Military Journals of Two Private Soldiers 1758–1775 (0.022). Both selected books are in M8.9's training stream (as American history, weight 2). Their 2.9 M letters are about 0.06% of its 9.32 G weighted letters, so the standard scorer has seen these spellings only in passing; that favors the standard scorer slightly, which makes any measured loss a slight underestimate.

**Writer-disjoint split** (`beale/m878_channel.py`; fixed before any power was measured):
- **Group A, the control channel:** every 8419 entry not headed by Clark (867 entries: Lewis, with Ordway's orders and the joint entries headed by Lewis), and all of Fowler. 310,356 tokens; 3.32% are non-word variants of common words (10,305 tokens, 3,604 variant types, 2,864 standard words with variants).
- **Group B, the period scorer and its tuning channel:** the 2,355 entries of 8419 headed by Clark. 351,293 tokens; 4.46% variants.
- Group A spells the controls; group B trains the period scorer and spells the passages that tune its one weight. No text does both jobs.

**The channel.** Word-level substitution: P(v | s) = n(v aligned to s) / (n(s) + all variants aligned to s), counted in group A. A capitalized token counts as a variant only when its standard word is seen ≥ 1,000 times (this keeps most proper names out). Applied to a plaintext, each word s becomes v with that probability; words group A never shows are left alone. On M8.9's held-out prose it changes 2.75% of words (2.0–2.5% on 618-letter controls); on name lists 2–4%. Limits: it misses real-word confusions (there/their, to/too) and capitalization, and the matcher pairs a few abbreviations and names with the wrong standard word (for example the abbreviation `stard` for starboard is paired with `stared`). Those errors still produce period-looking variants. A heavy arm, channel A at 3 × its rates (A3), is run on the solvable shape only, as a stress test.

## Design (fixed before any power was measured)

**Period scorer** (`beale/m878_lm.py`). A Witten-Bell letter model of orders 1–7 on group B only (1.55 M letters), mixed into M8.9's standard model at every order the solver uses: P = λ·P_std + (1 − λ)·P_period, on M8.9's own order-7 context index and the dense order-6, -5 and -4 tables, quantized as in M8.9. λ ∈ {0.98, 0.95, 0.9, 0.8, 0.6} was chosen on synthetic plaintexts only: the λ with the highest mean order-7 log-likelihood per letter on 100 prose and 100 name-list held-out passages (618 letters) spelled with channel B. **Frozen: λ = 0.98** (`data/derived/period_spelling/lam.json`, 2026-12-10 12:58).

| Scorer | Prose, clean | Prose, channel B | Name lists, clean | Name lists, channel B |
|---|---|---|---|---|
| Standard (M8.9) | −1.465 | −1.584 | −1.763 | −1.818 |
| Mixed, λ = 0.98 | −1.455 | −1.552 | −1.748 | −1.794 |

(Order-7 log-likelihood per letter, nats.) Period spelling at channel B's rate costs the standard model 0.12 nats per letter on prose; the mixed model wins back 0.03 of it.

**Controls** (`beale/m878_run.py`). M8.9's genuine encoder (`keyless_b3.encode`) with M8.9's tuned key length and re-use concentration per shape and kind, redrawn until the distinct-symbol ratio is within ±0.02. Plaintexts: passages of M8.9's held-out books (as word lists, so the channel can act on words) and name lists from `b3_fabrication_model.names_list`'s generator (same vocabulary and styles, returning words). The clean and spelled versions of a control share the passage and the encoder seed.

| Shape | Numbers, ratio | Kinds × controls | Spellings | Scorers |
|---|---|---|---|---|
| B3 | 618, 0.426 | prose 10, name lists 10 | clean, A | standard, period |
| B1 part 2 (`B1[206:]`) | 314, 0.685 | prose 8, name lists 8 | clean, A | standard, period |
| Diagnostic | 618, 0.30 | prose 10 | clean, A, A3 | standard, period |

The control counts are M8.9's. The diagnostic shape is one the solver reads (M8.9's curve: 0.96 at 618 numbers and ratio 0.30); it shows how much spelling costs where there is power to lose. It has no null and is reported as accuracy only.

**Nulls.** Standard scorer: M8.9's own null runs (30 order-shuffled and 30 fabrication-model B3s; 20 + 20 for B1 part 2; base configuration), read only. Period scorer: the same null designs rerun under the mixed model.

**Decision rule** (as M8.9). Statistic S = order-7 log-likelihood per letter of the best decode, under the test's scorer. Family: 4 tests ({standard, period} × {B3, B1 part 2}), family-wise α = 0.01, Bonferroni per-test α = 0.0025, z* = 2.807. Threshold per test: the largest of mean + z*·sd over its two nulls and of every null run. Power: the share of genuine controls with S above the threshold, with 99% Wilson intervals.

**Gate.** The real ciphers are scored only if the period scorer's power on period-spelled (channel A) B3-shaped controls is ≥ 0.50. Otherwise the bands are reported and B3 and B1 part 2 are not scored. If the real pass runs, B1 part 2 is also scored at the alternative boundary `B1[207:]`.

**Compute.** About 200 control solves and 100 null solves, 2 workers × 2 threads, about 3 hours.

## Pre-registration (frozen 2026-12-10 15:36 EST, before any real cipher was scored)

Frozen file: `data/derived/period_spelling/thresholds.json`. Period scorer λ = 0.98. Power runs 13:01–15:11, period-scorer nulls 15:11–15:36; 2 workers × 2 threads. Neither B3 nor B1 part 2 was scored.

**Thresholds** (S = order-7 log-likelihood per letter of the best decode, under the test's scorer; 4 tests, family-wise α = 0.01, z* = 2.807):

| Test | Threshold S | Shuffled null: mean ± sd (max) | Fabricated null: mean ± sd (max) |
|---|---|---|---|
| standard, B3 | **−1.974** | −2.183 ± 0.045 (−2.050), n = 30 | −2.285 ± 0.111 (−2.082), n = 30 |
| standard, B1 part 2 | **−1.411** | −1.570 ± 0.040 (−1.499), n = 20 | −1.620 ± 0.074 (−1.479), n = 20 |
| period, B3 | **−1.922** | −2.169 ± 0.040 (−2.076), n = 30 | −2.247 ± 0.116 (−2.020), n = 30 |
| period, B1 part 2 | **−1.353** | −1.565 ± 0.046 (−1.481), n = 20 | −1.592 ± 0.085 (−1.417), n = 20 |

The standard thresholds equal M8.9's (same null runs, same rule, same family size).

**Control power at family-wise α = 0.01** (controls above the threshold; 99% Wilson interval):

| Shape | Spelling | Standard scorer | Period scorer |
|---|---|---|---|
| B3 (618, 0.426) | clean | 0/20 = 0.00 [0.00, 0.25] | 0/20 = 0.00 [0.00, 0.25] |
| B3 | period (channel A) | 0/20 = 0.00 [0.00, 0.25] | **1/20 = 0.05 [0.01, 0.32]** |
| B1 part 2 (314, 0.685) | clean | 0/16 = 0.00 [0.00, 0.29] | 0/16 = 0.00 [0.00, 0.29] |
| B1 part 2 | period (channel A) | 0/16 = 0.00 [0.00, 0.29] | 0/16 = 0.00 [0.00, 0.29] |

Per kind (prose and name lists, 10 + 10 for B3, 8 + 8 for B1 part 2), every cell is 0 except period scorer, B3, period-spelled prose: 1/10 [0.01, 0.51].

**Gate: not met.** The period scorer's power on period-spelled B3-shaped controls is 0.05 (1/20), below 0.50. Under the rule fixed above, B3 and B1 part 2 are not scored.

## Result

### The real ciphers

Not scored. The gate was fixed at ≥ 0.50 period-scorer power on period-spelled B3-shaped controls. It came out at 0.05 (1/20), so `beale/m878_run.py` refuses the target phase.

### What spelling costs the solver (all controls; accuracy = share of the encoded, spelled plaintext's letters recovered)

| Shape | Kind | Spelling | Standard scorer: mean accuracy (max) | Period scorer: mean accuracy (max) | Words changed |
|---|---|---|---|---|---|
| B3 | prose | clean | 0.15 (0.27) | 0.21 (0.51) | — |
| B3 | prose | A | 0.21 (0.41) | 0.28 (0.50) | 2.3% |
| B3 | name lists | clean | 0.15 (0.32) | 0.12 (0.18) | — |
| B3 | name lists | A | 0.14 (0.30) | 0.13 (0.22) | 3.1% |
| B1 part 2 | prose | clean | 0.11 (0.15) | 0.11 (0.15) | — |
| B1 part 2 | prose | A | 0.11 (0.18) | 0.12 (0.19) | 3.1% |
| B1 part 2 | name lists | clean | 0.09 (0.15) | 0.08 (0.13) | — |
| B1 part 2 | name lists | A | 0.09 (0.11) | 0.08 (0.14) | 2.2% |
| Diagnostic (618, 0.30) | prose | clean | 0.86 (0.97); 8/10 ≥ 0.8 | 0.96 (0.98); 10/10 ≥ 0.8 | — |
| Diagnostic | prose | A | 0.92 (0.98); 9/10 ≥ 0.8 | 0.86 (0.98); 9/10 ≥ 0.8 | 2.3% |
| Diagnostic | prose | A3 (3 × rates) | 0.85 (0.98); 9/10 ≥ 0.8 | 0.92 (0.98); 9/10 ≥ 0.8 | 4.4% |

- **At the solvable shape, spelling costs almost nothing.** Controls that are solved stay solved: where both versions of a control are solved (≥ 0.8), the spelled one is read to within 0–8 points of the clean one. The means move only through single failed solves (accuracy 0.2–0.7). These fall on different controls in different arms and come from the search's seed, not the spelling: the standard scorer's clean arm has two of them, its spelled arm one. With 10 controls per arm, no arm differs from clean beyond that seed noise (paired differences: standard A +0.06 ± 0.16, A3 0.00 ± 0.12; period A −0.10 ± 0.21, A3 −0.03 ± 0.06).
- **Why it costs so little.** Spelling raises the true plaintext's cost under the standard model by 0.06–0.09 nats per letter at channel A's rate and 0.14 at three times it (paired, true mappings). That is about 40–85 nats over 618 letters. The true mapping still outscores what the search finds. At ratio 0.30 the search still reaches the mapping, and accuracy is measured against the spelled text, so a misspelled word decoded as written counts as right.
- **At B3's and B1 part 2's shapes there is nothing to lose.** Accuracy is 0.08–0.28 in every arm, clean or spelled, under either scorer. Not one B3-shaped run of 80 found a decode scoring as high as the planted mapping. The failure is search, as in M8.9 and M8.23, and spelling does not touch it.
- **The period scorer.** On the B3 shape it moves mean prose accuracy up by about 0.06 under both spellings (0.15 → 0.21 clean, 0.21 → 0.28 spelled). That is within the spread of 10 controls, and power stays at 0–1 of 20. The one crossing, a period-spelled prose control, cleared −1.922 at S = −1.905 with 50% of letters right (decode begins `parlrattacheditwasthefoxshearwhatnot…`). Like M8.24's single crossing, it is a near-threshold partial decode, not a solve.

### Power at family-wise α = 0.01, by test

| Test | Clean controls | Period-spelled controls |
|---|---|---|
| standard scorer, B3 | 0/20 = 0.00 [0.00, 0.25] | 0/20 = 0.00 [0.00, 0.25] |
| standard scorer, B1 part 2 | 0/16 = 0.00 [0.00, 0.29] | 0/16 = 0.00 [0.00, 0.29] |
| period scorer, B3 | 0/20 = 0.00 [0.00, 0.25] | 1/20 = 0.05 [0.01, 0.32] |
| period scorer, B1 part 2 | 0/16 = 0.00 [0.00, 0.29] | 0/16 = 0.00 [0.00, 0.29] |

(99% Wilson intervals.)

## Band per cipher

| Cipher | Band | Why |
|---|---|---|
| B3 | **too weak to decide** (unchanged) | power ≤ 0.05 (upper 99% bound 0.32) with and without period spelling, under either scorer; not scored |
| B1 part 2 (`B1[206:]`; `B1[207:]` not needed, nothing was scored) | **too weak to decide** (unchanged) | power 0.00 (upper bound 0.29) in every arm; not scored |

What H296 itself settles: **period spelling is not what keeps the key-free solvers from B3 and B1 part 2**. At a shape the solver can read, spelling at the measured manuscript rate, and at three times it, leaves it reading. At the ciphers' shapes, power was already 0–5% clean.

## Coverage

- **Spelling sources:** two literatim journals, 1804–1806 and 1821–22 (writers born 1765–1774), 662,000 word tokens. Channel A (Lewis, Ordway and others, plus Fowler) changes 2–3% of plaintext words; A3 changes 4.4%. Real-word confusions, capitalization and abbreviations (`Wm`, `Jno`) are not in the channel.
- **Controls:** prose and name lists at B3's shape (10 + 10 per arm) and B1 part 2's (8 + 8), prose at the diagnostic shape (10 per arm), with M8.9's encoder. M8.24's B3-clustered encoder was not rerun with spelling, because its clean power is already 0–5%.
- **Solver:** M8.9's frozen screen32 configuration, base only. Gazetteer and crib configurations were not rerun; their clean power is 0/20.
- **Scorers:** M8.9's order-7 model, and that model mixed with an order-7 model of Clark's entries at λ = 0.98.

## Deviations

- **The matcher was refined before any power was measured.** The first selection pass (unweighted edit distance) paired variants with wrong words (`butifull` with `dutiful`). The spelling-weighted distance and the length limit were added, and the selection was rerun under the same rule. Both passes selected the same two books. All of this came before the design commit (2c2b70d).
- **No other deviation.** The gate failed, so nothing ran after the freeze.

## What would change the verdict

- A key-free search that reaches ≥ 50% control power at B3's shape on clean text (M8.23: none found; the anchor-and-complete design waits for an anchor source). Spelling would then need re-measuring, because its cost could matter once there is power to lose. The diagnostic shape suggests it would be small.
- A spelling channel much heavier than measured here. For example, a writer whose every third word is misspelled, or heavy real-word confusion. Even three times channel A's rate left the solvable shape solvable.

## Files

- Code: `beale/m878_sources.py` (candidates, lexicon, variant rates, selection), `beale/m878_channel.py` (groups, channels, word-level plaintexts), `beale/m878_lm.py` (period scorer, λ tuning), `beale/m878_run.py` and `beale/m878_run.sh` (controls, nulls, freeze, summary).
- Data (untracked): `data/derived/period_spelling/` (`rates.json`, `above_cut.json`, `channel_A.json`, `channel_B.json`, `channel_summary.json`, `lam.json`, `lm_mix_*`, `thresholds.json`, `runs/`, `logs/`, `run.log`).
- Numbers: `results/period_spelling.json`.
- Rebuild: `meta`, `lexicon`, `measure` (m878_sources); `build`, `passages` (m878_channel); `build`, `tune` (m878_lm); `./beale/m878_run.sh power null`; `.venv/bin/python -I beale/m878_run.py freeze`; `summary`. Each Python step runs as `.venv/bin/python -I beale/<module>.py <command>`.
