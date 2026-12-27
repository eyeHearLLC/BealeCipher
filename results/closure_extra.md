# M8.4a: multi-section alphabetical keys and the nomenclator closure

Status: done (2026-12-05). Thresholds were fixed before any target was scored; two amendments, both made before the targets they affect were scored, are listed below.

**Double check 2026-12-10.** Every step was rerun from the committed code in a clean clone. Part (a), the benchmarks, the targets and the second batch of plants (27 for B3, 18 for B1 part 2) reproduce exactly. The first batch of plants (54 for B3, 27 for B1 part 2) was originally run before amendment 2, by a search that had no value tiers and did not look for value-tier candidates; that version of the code was not kept. The rerun put the same planted ciphers through the amended search, the one the targets use, so every plant now counts on every tier (81 for B3, 45 for B1 part 2). Planted-control figures as first reported: not excluded on the value tiers 100% / 100%, from the second batch alone (27 and 18 plants); B3 strict reuse 100% and reuse + step + crowding 83%; reaching 94–100% on every tier except "all" (68% for B3, 84% for B1 part 2). The power on record before the target search is unchanged: the second batch gives 27 of 27 and 18 of 18 on both value tiers in the rerun too. No status changes.

## Bottom line

- **(a) Alphabetical keys in 2–4 sections: closed for B3, B1 and B1 part 2 (English plaintext).**
  - A key made of up to four alphabetical runs laid end to end would have been found. Examples: an index in parts, a directory by town then name, a gazetteer in sections.
  - Measured power at family-wise α = 0.01:
    - 2 or 3 sections: 100% at all three cipher lengths;
    - 4 sections: 85–95%.
  - Every real cipher sits inside its own shuffled null (z between −2.6 and +1.5; threshold 5.0). So does the negative control B2.
  - Power is lower if the plaintext is a register of names: 100% / 83% / 67% for 2 / 3 / 4 sections, from 6 controls each.
- **(b) Nomenclators and syllabaries: no design reproduces B3's fingerprint; for B1 part 2 the closure is weaker.**
  - **B3, 9 designs.** Each table order (one-part alphabetical, two-part random, blocked syllabary) was crossed with each encoder (random homophone, homophones in turn, table-walking nearest unused code). The search was free over 18 design parameters.
    - Every design is excluded (reach rate < 0.001; in fact 0 of 2,000 replicates at the best setting found) on:
      - the strict reuse tier (R1 ≤ 2 with B3's reuse profile);
      - the step tier (B3's drift);
      - every combined tier.
    - Power to see a matching design was 96–100% for each of these tiers (81 planted pseudo-ciphers: strict reuse 99%, step 100%, reuse + step 100%, reuse + value 100%, reuse + step + value 96%), except the reuse + step + crowding tier (88%).
    - Benchmarks: the fabrication model F reaches the full reuse + step + value tier at 34%, while the genuine table encoder G_table_N is excluded there (0.05%).
    - The x10–x19 crowding *alone* is easy for a blocked or one-part table (reach 0.17–1.0), but never together with the rest.
  - **B1 part 2.** The nomenclator designs reach the reuse tiers (strict reuse 0.006–0.24; 8 of 9 designs ≥ 0.01), and walking designs reach the step tier (0.54–0.70).
    - They are excluded only once *where on the table the numbers lie* is added: B1 part 2's median number is 125; the simulated tables give 400–800. One design, one-part alphabetical with walking, is marginal at 0.004.
    - That exclusion depends on the table being 1,000–1,700 codes in alphabetical, random or blocked order. Status: **evidence against, not closed** (see Coverage).
  - **Side result.** A nomenclator does escape M7's length test. 618 codes hold the records of 20–195 people (median of the best settings ≈ 27). So "too short" is not by itself an argument against B3 being a nomenclator; the reuse and drift statistics are.
- **Coordinator confirmations (2026-12-05).** Amendment 2 is confirmed (dated, made before any target search, reason legitimate under the acceptance rule). The B1 part 2 nomenclator verdict stays "evidence against", with the caveat that frequency-ordered tables and tables under 1,000 codes were not simulated.
- **Needs the coordinator's attention.** On the tiers as first pre-registered, the genuine encoder G_table_N reached B3's reuse tier (r = 0.6). "Reaching" that tier therefore does not discriminate; only exclusion counts. Amendment 2 added the value tiers (before any target search) and re-ran power. See Results (b).

## Pre-registered tests and thresholds (written 2026-12-04, before B1, B1 part 2 or B3 were scored)

### (a) Alphabetical keys in 2–4 sections
- **Model.** The number line 1..max is cut into S sections by S−1 free boundaries. Inside each section the letter can only rise with n: section s has its own 25 cut points (letter = number of that section's cuts ≤ n). S = 1 is the M7 §23 test (`beale/m7_alpha_bands.py`). Each section may start and end on any letter, so the model nests every smaller S.
- **Fit.** Simulated annealing over boundaries and cut points; objective = mean quadgram log10-prob of the decode − 1.0 × L1(letter frequencies, English), exactly M7's objective and P4 table.
- **Null.** The same search, with identical effort, on 60 order-shuffled copies of the same cipher, separately for each S (more sections overfit noise more).
- **Statistic and threshold.** z = (score − null mean) / null sd. Family = {B3, B1, B1 part 2} × S ∈ {2, 3, 4} = 9 tests at family-wise α = 0.01, so 0.0011 per test. Annealing maxima have a right-skewed (Gumbel-like) null, whose 1 − 0.0011 quantile is 4.86 sd above the mean; **threshold z ≥ 5.0**, and the score must also exceed every one of the 60 null scores. A pass would then go to the A2 held-out-halves check.
- **Positive controls.** English text encoded, as in M7, with a random homophone among the key words of the needed initial; the key is S independently sorted word lists (from the same word pool as M7) laid end to end, section sizes random (each ≥ 10% of the span). Spans as in M7: 975 for B3 length, 2906 for B1 and B1 part 2 lengths. Each control is scored against 4 shuffles of itself (null sd pooled within its cell, 80 shuffles; reduced from 8 for run time on a shared machine before any control was run), with the same z ≥ 5.0. Power is reported per S ∈ {2, 3, 4} × length ∈ {314, 520, 618}.
- **Negative control.** B2 (its key, the DoI, is not alphabetical) must stay below threshold.
- **Status rule.** acceptance_rule.md §C: power ≥ 80% closed, 50–80% evidence against, < 50% too weak.

### (b) Nomenclator / syllabary closure (B3 and B1 part 2)
- **Simulators.** Random code tables of 1,000–1,700 codes mixing single letters, syllables and whole words; plaintext = 30-person registers (name, nearest relative, residence; M7 §6 formats, `beale/m7_quick.py` lists) for B3, English prose for B1 part 2 (its claimed content is a description of a place). Design factors: table order (one-part alphabetical, two-part random, blocked syllabary with each letter's block starting on a round number), homophone placement (adjacent or scattered), shares of letters/syllables/words, homophones per element, vocabulary coverage of the names, nulls, and the encoder (random homophone, or table-walking: nearest unused code moving down the table, with restarts).
- **Calibration gates (must pass before any comparison with B3).**
  - T1 Zipf: on English prose through a word-heavy single-homophone table, the word codes' rank-frequency slope (log-log, ranks 1–30) lies in [−1.3, −0.7].
  - T2 repeated names: a name spelled out with ≥ 2 codes that recurs gives an identical code sequence in a single-homophone table (rate ≥ 0.95), and the rate falls as homophones are added.
  - T3 sparse use: a B3-length message uses < 40% of the table's codes.
  - T4 cross-check with M7 §18: a pure-word table with k = 1 code per word on English prose reproduces M7's codebook numbers (distinct ratio 0.475, top-10 share 0.294, singleton share 0.712, R1 65.9) within 3 Monte-Carlo standard errors.
- **Fingerprint windows.** For each statistic, |simulated − observed| ≤ 2 × sd_F, where sd_F is the posterior-predictive sd of the fitted fabrication model F for that cipher (`results/B3_fabrication_model.json`). Tiers:
  - reuse: R1 (repeated consecutive pairs), distinct ratio, top-1 share, top-10 share, singleton share, log median reuse gap;
  - step: lag-1 serial correlation, share of up-steps, share of small up-steps (≤ 30), log median step in rising runs, share of rising-run steps ≤ 3;
  - crowding: tens-in-hundred χ² ≥ observed − 2 sd_F, with x10–x19 the most populated tens bin.
- **Statistic.** Reach rate r = P(all statistics of a tier inside their windows | design, θ), at the best θ a two-stage search can find (4,000 prior draws → 40 nearest re-simulated 100× → local perturbation → 2,000 fresh replicates at the best θ). Maximizing over θ is deliberately generous to the nomenclator.
- **Decision.** A design **reaches** a tier if r ≥ 0.01; it is **excluded** if r < 0.001; in between, marginal.
- **Positive controls.** (i) Planted pseudo-ciphers: for each design, 10 pseudo-B3s generated by that design at random θ are run through the same search (as run: 9 per design at B3's size, in batches of 6 and 3, and 5 at B1 part 2's size, in batches of 3 and 2; 81 and 45 plants over the nine designs); power = share in which the generating design is not excluded (and share in which it reaches). (ii) Benchmark: the fitted fabrication model F through the same search (a model known to fit B3's reuse statistics) and the genuine table encoder G_table_N (known to fail them).
- **Null.** Each design's own simulated distribution; per-statistic two-sided predictive p-values are reported at the best θ.

### Amendments before any target was scored (2026-12-04)
- **Conventions (coordinator).** B1 part 2 = `B1[206:]` (314 numbers), as in M7 and the B3 fabrication model. Sensitivity: (a) is also run on `B1[207:]` with its own 30-shuffle null. Power is reported at family-wise α = 0.01 (z ≥ 5.0); α = 0.05 (z ≥ 3.6, the Gumbel quantile for 9 tests) is added for comparability.
- **(a) search settings**, tuned on controls only: annealing starts from the best boundary sets on a ~40-position grid (with dictionary-shaped cuts) and from random boundaries; temperature 0.01, 300,000 iterations per section, 8 restarts. Identical for real ciphers, shuffles and controls.
- **(b) secondary tier "reuse_strict"**: the reuse tier with R1 ≤ the observed value (B3: ≤ 2) instead of ≤ obs + 2 sd_F; this is the key fact of `results/B3_fabrication_model.md`. P(R1 ≤ observed) is reported at every best θ. Planted controls use windows of ± 2 sd at the generating θ (floored at sd_F / 4), the analogue of sd_F. The crowding tier requires the most populated tens bin to equal the observed one (bin x10–x19 for both B3 and B1 part 2).
- **Amendment 2 (2026-12-05, after the benchmarks and before any target search).**
  - **What the benchmark showed.** Under the windows above, the genuine table encoder G_table_N (the benchmark expected to fail) reached B3's reuse tier at r = 0.60, the strict reuse tier at 0.038 and reuse + step at 0.062.
  - **Why.** It did so at parameter settings that move its numbers up the table: median value ≈ 195 against B3's 95, and coverage of 1–99 ≈ 0.78 against 0.93. These are statistics that `results/B3_fabrication_model.md` used and the pre-registered tiers here leave out.
  - **Consequence.** The pre-registered tiers can only exclude; "reaches" on them does not separate a design from encoders already ruled out.
  - **Two tiers added.** A value tier (log median value, log 90th-percentile value, coverage of 1–99; windows ± 2 sd_F) gives:
    - **reuse_value** = reuse + value;
    - **reuse_step_value** = reuse + step + value.
  - **Re-runs.** The benchmarks were re-run with all tiers; the first-run rows are kept in `data/derived/closure_extra/nomen_search_bench_v1.jsonl`. A fresh set of planted controls ("plant2": 3 per design for B3, 2 for B1 part 2) measures power on every tier, including the new ones. The as-run records of the first batch, scored before the amendment, are kept in `data/derived/closure_extra/nomen_search_run_2026-12-05.jsonl`; the figures in this report are from the rerun of 2026-12-10, which scores every plant with the amended search (note at the top).
  - **Order.** The target searches run only after both.
- A smoke test of the (b) job runner (40–60 simulations per stage) touched B3 and B1 part 2 after the thresholds above were written; nothing was changed because of it.

## Method

### (a) Sectioned alphabetical keys
- **Key model.** A key made of S sorted lists laid end to end (an index in parts, a directory by town then by name, a gazetteer whose sections each run A–Z). For the cipher, only the letter of each number used matters, so the key reduces to S − 1 boundaries on the number line and 25 cut points per section; within a section the letter can only rise. Sections must span ≥ 20 numbers. S = 1 is M7 §23.
- **Search** (`solve_ms`). Grid start: every boundary set on a ~40-position grid is scored with "dictionary-shaped" cuts (the initial-letter distribution of the M7 word pool spread over each section); the 4 best sets and 4 random sets each seed one annealing run (temperature 0.01 → 0, 300,000 × S moves). Moves: shift a cut (±1–59), shift a boundary (±1–59 or a jump; the growing section extends its edge letter), or jump a boundary and reset both neighboring sections to dictionary-shaped cuts. Objective as M7: mean quadgram log10-prob (P4 of `beale/m6_keysearch.py`) − 1.0 × L1 distance of the decode's letter frequencies from English.
- **Null.** The same search on 60 order-shuffled copies of each cipher, per S. Shuffling keeps the numbers (so the same bands are available) and destroys any message.
- **Controls.** English passages (M7's `english()`), encoded with a random key word of the needed initial (M7's `encode()`), keys of S sorted lists drawn from M7's word pool, section shares Dirichlet(1) with each ≥ 10%. 20 controls per S × length cell, each against 4 shuffles of itself. Secondary: 6 register plaintexts per S at B3's length (B3's claimed content), and 6 two-section keys fitted with S = 4 (over-fitting the section count).

### (b) Nomenclator / syllabary
- **Tables** (`Table`). 26 letters with 1–10 homophones each (flat or in proportion to letter frequency); the top 2- and 3-letter strings of the 20 M7 prose books as syllables; the top 4,000 words of those books plus a random share (0–100%) of the register vocabulary (the M7 given names, surnames, places, kin words, states, "county", "of") as whole words. Total 1,000–1,700 codes; a share (0–100%) of the most frequent syllables and words get 2–6 homophones; 0–30 null codes used at a rate of 0–8%.
- **Table order.** *alpha*: one-part, elements in alphabetical order (homophones adjacent or scattered). *random*: two-part, codes randomly permuted. *blocked*: a syllabary in blocks, one per initial letter (the letter, its 2-letter and 3-letter syllables, then words), each block starting at a multiple of 10, 50 or 100 plus an offset of 0–15 (so a block's commonest elements can be put at x10–x19).
- **Encoders.** *random* homophone; *rotate* (homophones in turn); *walk*: the nearest unused code moving down the table from the last code used (wrapping to the top), never stepping forward by ≤ dmin (0–10), with restarts (0–50%, to the top or anywhere) and, with probability p_free, a free choice among the whole word, a syllable or a letter so as to keep walking. Words are parsed greedily: whole word, else 3- then 2-letter syllables, else letters.
- **Plaintext.** B3: a register of parties, M7 §6 formats 0–4 or mixed (format 0 = name, relation + relative's full name, residence), with connecting words at a variable rate; generated until 618 codes. B1 part 2: English prose from the M7 books (its claimed content is a description of a place); 314 codes.
- **Designs.** 3 table orders × 3 encoders = 9 designs; the remaining factors are parameters with uniform priors (18 dimensions).
- **Search** (`search`). 3,000 prior draws (1 simulation each) → up to 60 candidates (the 15, 15, 10, 10 and 10 nearest to the target on the reuse, reuse+step, step, crowding and, since amendment 2, reuse+step+value statistics; duplicates dropped) → 60 replicates each → for each tier, the 4 best → 8 local perturbations each (σ = 0.05 in the unit cube), 60 replicates → the best setting → 2,000 fresh replicates for the reported rate.
- **Benchmarks** (same search, same windows): F and G_table_N (B3) or G_table_E (B1 part 2) of `beale/b3_fabrication_model.py`, over their own priors.


## Controls

### (b) Calibration gates (run 2026-12-05, before any design search)
| Gate | Result | Status |
|---|---|---|
| T1 Zipf (word-heavy single-homophone table, English prose, ranks 1–30) | slope −0.78 ± 0.10 (n = 2,000 tokens); −0.76 at B3's length | pass |
| T2 repeated names (surname spelled with ≥ 2 codes, recurring) | identical code sequence 100% with single homophones. It falls as homophones are added: letters ×4, 63%; every element ×3 with random choice, 3%; rotate, 0.3%; walk, 21%. Repeated code trigrams per 618 codes: 149 → 92 → 11 / 8 / 48 | pass |
| T3 sparse use | median share of table codes used in 618 codes: 0.19–0.29 across the 9 designs | pass |
| T4 cross-check with M7 §18 (pure-word table, k = 1) | distinct ratio 0.481 (M7 0.475, z +1.3); **top-10 share 0.283 (M7 0.294, z −3.5)**; singleton share 0.713 (0.712, z +0.2); R1 60.4 (65.9, z −1.9) | **failed as worded**; documented deviation (below) |

**T4 deviation (coordinator decision, 2026-12-05).**
- **Accepted as a documented deviation, not as a pass.** The gate as worded failed: top-10 share 0.283 against M7's 0.294, z −3.5.
- **Diagnosis.**
  - M7's 0.294 was one seed's draw.
  - Re-running M7's own code (`beale/m7_codebook.py`, k = 1, n = 618, 400 samples) at seeds 1–3 gives 0.287 / 0.287 / 0.287, with R1 61.2 / 60.9 / 59.8. This matches the simulator here (0.283 and 60.4).
  - The seed-to-seed spread exceeds the iid standard error the gate assumed, because the samples come from only 20 books.
  - Record: `data/derived/closure_extra/t4_diagnostic.json`.
- **Treatment.** The gate is treated as met under the seed-spread criterion (decided 2026-12-05). Its wording above is unchanged.


## Results

### (a) Sectioned alphabetical keys: closed for 2–4 sections; nothing found

**Controls** (English plaintext, keys of S sorted lists; z against the control's own shuffles; detection = z ≥ 5.0 and above every shuffle).

| Sections (true = fitted) | n = 314 (B1 part 2) | n = 520 (B1) | n = 618 (B3) |
|---|---|---|---|
| 2 | **100%** (z median 14.7; accuracy 0.96) | **100%** (25.8; 0.97) | **100%** (23.4; 0.94) |
| 3 | **100%** (13.6; 0.91) | **100%** (22.8; 0.93) | **100%** (19.4; 0.88) |
| 4 | **85%** (9.6; 0.73) | **95%** (18.6; 0.87) | **90%** (14.2; 0.77) |

20 controls per cell, family-wise α = 0.01. At α = 0.05 (z ≥ 3.6), power is the same except 4 sections: 85% / 100% / 95%.
- **Conservative variant.** Each control's lift is measured in units of the matching real cipher's null sd where that is larger (the real ciphers' nulls are 2–4 times wider than the controls'). Power is unchanged, except for 4 sections at n = 314, which drops to 50%, and 3 sections at n = 314, which drops to 95%.
- **Secondary controls** (6 each, B3 length):
  - A register plaintext (B3's claimed content) is detected 100% / 83% / 67% for 2 / 3 / 4 sections.
  - A 2-section key fitted with S = 4 is detected 100% (z median 20), so over-specifying S costs nothing.

**Nulls** (60 shuffles each). Mean ± sd of the best score:
- B3: −6.03 ± 0.07 (S = 2), −5.85 ± 0.08 (S = 3), −5.77 ± 0.07 (S = 4).
- B1: −6.00 ± 0.11, −5.79 ± 0.08, −5.64 ± 0.07.
- B1 part 2: −5.89 ± 0.15, −5.68 ± 0.14, −5.47 ± 0.11.
- B2: −6.08 ± 0.05, −6.00 ± 0.06, −5.93 ± 0.06.

The null rises with S, as expected from overfitting. Its skew is mostly negative (−2.1 to +0.6), so the Gumbel-based threshold is conservative.

**Targets** (z against the same-S null; threshold 5.0):

| | S = 2 | S = 3 | S = 4 |
|---|---|---|---|
| B3 | −6.21 (z **−2.6**) | −5.98 (z −1.7) | −5.78 (z −0.1) |
| B1 | −5.87 (z +1.3) | −5.80 (z −0.2) | −5.53 (z +1.5) |
| B1 part 2 | −5.73 (z +1.0) | −5.70 (z −0.2) | −5.41 (z +0.5) |
| B2 (negative control) | −6.14 (z −1.2) | −6.03 (z −0.5) | −5.98 (z −0.7) |

- Nothing passes, at α = 0.01 or at α = 0.05. Every real score lies inside its shuffled null. B3 at S = 2 even lies below it.
- The decodes are gibberish:
  - B3 S = 2: "eessssseessimstissseisssere…";
  - B1 part 2 S = 4: "bheeideeiftbeeshohatisnans…".
- Raw scores are not comparable across ciphers, because each cipher's numbers set its own null level. Hence the per-cipher z. For reference:
  - English controls score −4.1 to −5.5 (median −4.45);
  - the real ciphers score −5.4 to −6.2, each inside its own shuffled range.
- The negative control B2 behaves like the targets, as it should.
- **Boundary sensitivity.** B1[207:], against its own 30-shuffle nulls, gives z +1.7 / +0.7 / +0.2 for S = 2 / 3 / 4. The boundary makes no difference.

### (b) Nomenclator / syllabary

**Planted controls (power).** Pseudo-ciphers from each design at a random setting, run through the same search with windows of ± 2 sd at the generating setting.
- Pooled share of plants in which the generating design was *not excluded*:

| Tier | B3 length (plants) | B1 part 2 length (plants) |
|---|---|---|
| reuse / reuse_strict / step / crowding | 100% / 99% / 100% / 100% (81) | 100% / 100% / 100% / 100% (45) |
| reuse + step | 100% (81) | 98% (45) |
| all (reuse + step + crowding) | 88% (81) | 93% (45) |
| reuse + value / reuse + step + value | 100% / 96% (81) | 100% / 100% (45) |

- The share in which the design *reaches* its own fingerprint (r ≥ 0.01) is 91–100% for every tier except "all", which is 68% for B3 and 87% for B1 part 2.
- Per-design power is in `results/closure_extra.json` → `b_nomenclator.plants`.

**Benchmarks** (same search, same windows; r at the best setting, 2,000 replicates):

| Model | reuse | reuse_strict | step | reuse + step | crowding | all | reuse + value | reuse + step + value |
|---|---|---|---|---|---|---|---|---|
| F (fabrication), B3 | 0.91 | 0.24 | 1.00 | 0.48 | 0.056 | 0 | 0.60 | **0.34** |
| G_table_N (genuine), B3 | 0.63 | 0.035 | 0.97 | 0.046 | 0.002 | 0 | 0.11 | **0.0005** |
| F, B1 part 2 | 0.89 | 0.33 | 0.99 | 0.66 | 0.22 | 0 | 0.66 | 0.61 |
| G_table_E (genuine), B1 part 2 | 0.82 | 0.37 | 0.63 | 0.26 | 0 | 0 | 0.77 | 0.19 |

- **B3.** Only the full reuse + step + value tier separates the two benchmarks, as the B3 fabrication model also found once the location statistics were included.
- **B1 part 2.** These statistics do not separate genuine from fabricated encoders. This matches `results/B3_fabrication_model.md` §9.
- **Crowding.** Not even F reaches B3's tens-digit crowding together with the rest ("all" = 0). That statistic is unexplained by every model, here as in the B3 report.

**Targets: reach rate r at the best setting found** (2,000 replicates; **0** means no replicate hit). Decision: reaches r ≥ 0.01, excluded r < 0.001.

B3 (register plaintext, 618 codes):

| Design | reuse | reuse_strict | step | reuse + step | crowding | all | reuse + value | reuse + step + value |
|---|---|---|---|---|---|---|---|---|
| one-part / random | 0.106 | **0** | **0** | **0** | 0.379 | 0 | 0 | 0 |
| one-part / rotate | 0.0035 | **0** | **0** | **0** | 0.169 | 0 | 0 | 0 |
| one-part / walk | 0 | **0** | **0** | **0** | 0.216 | 0 | 0 | 0 |
| two-part / random | 0.174 | **0** | **0** | **0** | 0 | 0 | 0 | 0 |
| two-part / rotate | 0.001 | **0** | **0** | **0** | 0 | 0 | 0 | 0 |
| two-part / walk | 0.005 | **0** | 0.0005 | **0** | 0 | 0 | 0 | 0 |
| blocked / random | 0.156 | **0** | **0** | **0** | 0.998 | 0 | 0 | 0 |
| blocked / rotate | 0.005 | **0** | **0** | **0** | 0.999 | 0 | 0 | 0 |
| blocked / walk | 0 | **0** | **0** | **0** | 0.997 | 0 | 0 | 0 |

What fails, at each design's best reuse-tier setting:
- **R1.** Predicted 11–21 repeated pairs against B3's 2. P(R1 ≤ 2) ≤ 0.004 for every design.
- **Drift.** Lag-1 serial correlation −0.03 to +0.15 against B3's 0.62. Even the table-walking encoder (nearest unused code, minimum step 0–10, restarts, free choice of word, syllable or letter) cannot drift: most elements have one code, so the walk is forced back across the table.
- **Location.** The median number is 450–1,300 against B3's 95, and 1–99 is covered 20–43% against 93%.
- **Crowding.** Blocked tables reach x10–x19 crowding (it is built in through the block offset), but they then fail everything else.

B1 part 2 (English prose, 314 codes):

| Design | reuse | reuse_strict | step | reuse + step | crowding | all | reuse + value | reuse + step + value |
|---|---|---|---|---|---|---|---|---|
| one-part / random | 0.696 | 0.242 | 0.050 | 0.010 | 0.361 | 0.001 | 0 | 0 |
| one-part / rotate | 0.328 | 0.087 | 0.018 | 0.005 | 0.581 | 0 | 0 | 0 |
| one-part / walk | 0.320 | 0.071 | 0.702 | 0.152 | 0.754 | 0 | 0.004 | 0 |
| two-part / random | 0.668 | 0.222 | 0.014 | 0.011 | 0 | 0 | 0 | 0 |
| two-part / rotate | 0.437 | 0.122 | 0.051 | 0.013 | 0 | 0 | 0 | 0 |
| two-part / walk | 0.453 | 0.062 | 0.539 | 0.139 | 0 | 0 | 0 | 0 |
| blocked / random | 0.686 | 0.162 | 0.021 | 0.007 | 0.992 | 0.001 | 0 | 0 |
| blocked / rotate | 0.308 | 0.098 | 0.016 | 0.004 | 1.000 | 0 | 0 | 0 |
| blocked / walk | 0.026 | 0.006 | 0.024 | 0 | 0.993 | 0 | 0 | 0 |

- B1 part 2's reuse profile (R1 = 0, distinct ratio 0.68) and its weaker drift (serial correlation 0.33) are within reach of nomenclators.
- They fail where the numbers lie: median 400–800 against 125.
- At this length the statistics do not separate genuine from fabricated encoders either (benchmarks above).

### Status under acceptance_rule.md §C

| Family | B3 | B1 | B1 part 2 |
|---|---|---|---|
| (a) alphabetical key in 2–3 sections, English plaintext | **closed** (power 100%) | **closed** (100%) | **closed** (100%) |
| (a) alphabetical key in 4 sections, English plaintext | **closed** (90%) | **closed** (95%) | **closed** (85%; 50% under the conservative variant, i.e. evidence against) |
| (a) register plaintext (B3's claimed content) | closed for 2 sections (100%); evidence against for 3 (83%, n = 6) and 4 (67%) | — | — |
| (b) nomenclator / syllabary, 1,000–1,700 codes, 9 designs | **closed**: excluded on strict reuse, step and every combined tier, power 96–100% (88% on reuse + step + crowding) | not tested | **evidence against**: excluded only on the value tiers (power 100%), which rest on the table-order assumption; reuse and step do not exclude |


## Coverage

- **(a)**
  - **Covered:** every key whose word-initial letter, read along the numbers, rises in at most 4 runs (sections ≥ 20 numbers wide, each starting and ending on any letter); the ciphers' own numbering (no offset or miscount model); English plaintext scored by quadgrams. B1 part 2 is `B1[206:]`, with `B1[207:]` as a check.
  - **Not covered:** more than 4 sections; descending sections; keys with miscounted numbering; non-English plaintext. For a register plaintext, power is lower (above).
- **(b)**
  - **Covered:** tables of 1,000–1,700 codes; letters with 1–10 homophones; the top 2- and 3-letter strings as syllables; the top 4,000 words plus 0–100% of the register vocabulary; 0–100% of syllables and words with 2–6 homophones; 0–30 nulls at 0–8%; one-part, two-part or blocked (round-number) order; random, rotating or table-walking homophone choice (minimum step 0–10, restarts, free choice of unit). Plaintext: registers in M7 §6 formats (B3), English prose (B1 part 2).
  - **Not covered:**
    - tables ordered by frequency (common elements first), or smaller than 1,000 codes. These would move the numbers down the table and could weaken the value-tier exclusion. B3's step and strict-reuse exclusions do not depend on order. The B1 part 2 result depends on it.
    - two-step systems (a nomenclator over-enciphered with a book or additive);
    - plaintext languages other than English.
  - The search maximizes reach over parameters, so "excluded" means "excluded at the best setting a 3,000-draw + local search found", not over every possible setting.

## Reproduce

```bash
export NUMBA_NUM_THREADS=2
.venv/bin/python -m beale.closure_extra alpha-null      # (a) 720 null solves, ~1 h, resumable
.venv/bin/python -m beale.closure_extra alpha-ctrl      # (a) 220 controls x 9 solves, ~2.5 h, resumable
.venv/bin/python -m beale.closure_extra alpha-real      # (a) B3, B1, B1 part 2, B2
.venv/bin/python -m beale.closure_extra alpha-extra     # (a) B1[207:] sensitivity
.venv/bin/python -m beale.closure_extra nomen-cal       # (b) calibration gates T1-T4
.venv/bin/python -m beale.closure_extra nomen-search    # (b) every job in order: plant, plant2, bench, target (~1.5 h, resumable)
.venv/bin/python -m beale.closure_extra summary         # -> results/closure_extra.json
```
`data/derived/closure_extra/run_alpha.sh`, `run_rest.sh` and (after amendment 2) `run_b2.sh` chain these. Rows are appended to `data/derived/closure_extra/*.jsonl`; a rerun skips finished rows.
