Status: done (2026-12-05). B3 and B1 part 2 scored against frozen thresholds: no solution, and the test is too weak to decide (control power 0%). M8.24 addendum (end): with controls matched to B3's clustering, power is still 0–5%, so the verdict is unchanged.

# M8.9 Keyless solver for B3

A key-free solver (order-7 language model, annealer, key-side adjacency prior, optional gazetteer and cribs) reads B2 without its key (99.1% at 763 numbers) but cannot solve ciphers at B3's ratio of distinct symbols to letters, so its silence on B3 and B1 part 2 decides nothing. The gates, the curve and the nulls below were all fixed and run before B3 or B1 part 2 were scored.

## Result: B3 and B1 part 2 — no solution; too weak to decide (2026-12-05)

The answer for each test is the higher-scoring of two seeded runs (as in gate 1). S is the order-7 log-likelihood per letter of that answer.

| Test | Answer S | Frozen threshold | Shuffled null mean | Fabricated null mean | Control power | Outcome |
|---|---|---|---|---|---|---|
| B3, base | −2.217 | −1.974 | −2.183 | −2.285 | 0% (0/20) | not significant |
| B3, + gazetteer | −2.228 | −1.970 | −2.200 | −2.297 | 0% (0/20) | not significant |
| B3, + cribs | −2.215 | −1.979 | −2.182 | −2.284 | 0% (0/20) | not significant |
| B1 part 2, base | −1.561 | −1.411 | −1.570 | −1.620 | 0% (0/16) | not significant |

- **No test passes.** Every answer falls well below its threshold and sits among the nulls: B3 scores between the shuffled-B3 and fabricated-B3 means, and B1 part 2 at the shuffled mean. A2 and A3 were therefore not run.
- **The two seeds disagree.** Independent runs on the same cipher map only 6–10% of symbols to the same letter, so there is no stable partial solution either.
- **Answers** (first 60 letters): B3 base `intiyntesastheirishserendragreedwilloveraloadofwoesinageisno`; B1 part 2 `qzcdpforthesttothosedrenderivedforsomemenofthatsaidthattoneo`. These are English-shaped fragments of the kind every null run also produces. Full texts are in `results/keyless_b3.json`.
- **Verdict under the acceptance rule: too weak to decide** (claim type C, power < 50%). Not one of 76 genuine B3- and B1-part-2-shaped synthetic ciphers cleared the threshold, so a miss on the real ciphers says nothing about whether they hide English. The limit is the search, not the model (see the diagnosis above): at B3's 0.43 distinct symbols per letter, no annealer we built recovers a known plaintext, and B2's own first 314 numbers fail the same way (11.5%).
- **What would change this:** a search that solves B3-shaped synthetic ciphers (≥ 80% control power at 618 numbers and ratio 0.43). Until then, key-free solving cannot test B3 or B1 part 2. H171 (neural scorer, GPU) reached the same outcome.

## Design (fixed before any real cipher was scored)

**Language model** (`beale/keyless_lm.py`): an order-7 interpolated Witten-Bell letter model (a–z, no spaces).
- **Training text:** the local Hugging Face copy of Project Gutenberg (sedthh).
  - 16,251 English books whose authors were born 1720–1850: 5.57 G letters.
  - Weighting toward the period: a book counts twice if its earliest author was born 1760–1830 or it is cataloged as American (LoC class E, F or PS). That gives 9.32 G weighted letters.
- **Held out:** 311 books (2%, `text_id % 50 == 17`) supply the plaintexts and keys of every synthetic cipher.
- **Gate hygiene:** no training book contains B2's plaintext (checked on four marker strings).
- **Storage:** the order-7 table keeps 21.6 M seen 6-letter contexts × 26 next letters, one byte each (0.08-nat steps). Unseen contexts back off to a dense order-6 table. About 2.1 GB in all, memory-mapped.
- **Held-out cross-entropy** (bits per letter):

  | Order | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
  |---|---|---|---|---|---|---|---|
  | Bits per letter | 4.18 | 3.64 | 3.25 | 2.84 | 2.49 | 2.24 | **2.10** |

- **8-gram:** not built. The 7-gram already fits; the next section shows that the limit at B3's ratio is search, not model order.

**Objective** (`beale/keyless_b3.py`): `J = LM + CRP + ADJ (+ gazetteer or crib bonus)`. This is a Bayesian posterior for a book cipher; every weight is 1 unless tuning on synthetic ciphers says otherwise.
- **LM:** the letter-model log-likelihood.
- **CRP:** a homophone-usage term. It comes from integrating out a key whose word initials are drawn from English, with an encoder that re-uses homophones Dirichlet-style. Its concentration is fitted from the cipher's own count of distinct symbols. This term is what stops gibberish from overfitting: without it, the pure-LM search finds decodes that outscore the true mapping.
- **ADJ:** the key-side adjacency prior, `ln T_d[m(n), m(n+d)] − ln p_init(m(n+d))`. It applies to used numbers n and n+d with d ≤ 6 and no used number between them. T_d is the word-initial skip-bigram table from 417 M training words.

**Adjacent-number pairs, counted exactly** (pairs of consecutive distinct numbers in sorted order, by gap d):

| Cipher | d = 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| B3 | **168** | 36 | 12 | 10 | 9 | 3 |
| B2 | 89 | 23 | 18 | 10 | 4 | 9 |
| B1 part 2 (`B1[206:]`, 314 numbers) | 81 | 32 | 22 | 13 | 14 | 4 |

**Search:** AZdecrypt-style simulated annealing over single-symbol letter changes, with parallel random restarts and a greedy polish. Two findings forced a change from a plain order-7 anneal:
- **Coarse-to-fine staging.** Annealed directly at order 5–7 from random starts, the search fails even on B2-shaped ciphers (4% of letters). Staged (order 4, then order 7 from the order-4 state), it recovers 96% of a synthetic B2-shaped cipher.
- **Block moves (optional).** These resample 2–6 consecutive letters from the language model.

## Interim diagnosis: at B3's ratio the obstacle is search, not information

On synthetic B3-shaped ciphers (618 numbers, 0.43 distinct symbols per letter, period prose), the true mapping scores about 450–500 nats above every decode the search finds.
- **Order 7 can tell the truth apart.** Mean J over three ciphers at each fraction of symbols set correctly, with the rest random (`data/derived/keyless_b3/landscape.json`):

  | Fraction correct | 0 | 0.5 | 0.85 | 0.95 | 1 |
  |---|---|---|---|---|---|
  | Order 7 | −5281 | −4954 | −3599 | −2780 | **−2243** |
  | Order 4 | −4344 | −3852 | −3036 | −2725 | −2532 |

  - **The search plateau.** Decodes the search finds sit at about −2690 to −2770, as high as a 95%-correct mapping, yet only 15–25% of their letters are right.
  - **Order 4 cannot tell it apart:** the search finds decodes that score above the truth.
- **The landscape is a "golf course".** At order 7, partial correctness earns almost no reward until a mapping is nearly complete. Started from the truth with 30% of symbols randomized, the anneal recovered only 65% of letters.
- **None of these closed the gap:** block moves, mixed-order objectives (orders 4 + 7), hotter or longer schedules, and pure order-7 annealing with block moves (4–10%).

## Gate rules (written before the gates were run)

- **Tuning** uses synthetic ciphers only, made from held-out period books: prose at (763 numbers, 0.24), (500, 0.30) and (618, 0.43), and name lists at (618, 0.43). B2 and B3 are never used. The configuration with the best mean accuracy across these four cells is frozen in `data/derived/keyless_b3/frozen_config.json`.
- **Synthetic encoder.** The key is a held-out book's word initials, of length 1.6 × n (B3's density: 975 / 618). Homophones are re-used Chinese-restaurant style, with one concentration for all letters, tuned to the target distinct-symbol ratio (±0.02). Encoder errors arise where a letter has no homophone. Beale-like ±1 slips occur at 0.5%.
- **Gate 1 (B2 without its key).** The frozen solver is run three times, with different seeds, on B2's first 763, 618 and 314 numbers. Its answer is the highest-J run. **Pass: that answer recovers ≥ 90% of the 763 letters.** The 618- and 314-number results are reported, not gated. Ten order-shuffled B2s per length give the score null.
- **Gate 2 (solvability curve).** Lengths 300, 400, 500, 618, 700 and 800 × distinct-symbol ratios 0.30, 0.43, 0.55 and 0.68. Each cell has 3 prose and 2 name-list ciphers, plus 2 order-shuffled prose ciphers. Reported: accuracy, and the score of the true mapping against the best found (search versus model limits).
- **Gate 3 (nulls).** Per configuration (base; + gazetteer; + cribs): 30 order-shuffled B3s and 30 B3s simulated from the fitted fabrication model F (`beale/b3_fabrication_model.py`, IS-ABC posterior at ε = 2.5). For B1 part 2 (base only): 20 + 20.
- **Pre-registered decision rule** (in code: `beale/keyless_b3.py`, `freeze_thresholds`):
  - **Statistic:** S = order-7 log-likelihood per letter of the best decode.
  - **Tests:** 4 (B3 × 3 configurations, B1 part 2 × 1), at family-wise α = 0.01, so per-test α = 0.0025 (Bonferroni) and z* = 2.807.
  - **Threshold for each configuration:** the largest of `mean + z*·sd` over its two nulls, and of every single null run.
  - **Control power:** the share of B3-shaped genuine synthetic ciphers (10 prose and 10 name lists per configuration) whose S exceeds the threshold.
  - The thresholds are frozen to `thresholds.json` and copied here before the target phase runs; the code refuses to run targets until then.
  - A pass then goes to A2 (held-out halves; for a keyless solve, agreement of independently solved halves on shared symbols, z ≥ 3 against shuffled halves) and to A3 (word coverage against 20 null decodes, then a blind line-up), as in `results/acceptance_rule.md`.

## Tuning (synthetic ciphers only; finished 2026-12-04)

Each configuration was run on the same 12 synthetic ciphers (3 per cell). The table gives mean accuracy (share of plaintext letters recovered). In brackets: the number of runs whose best decode scores at least as high as the true mapping, i.e. runs with no search failure.

| config | names 618/0.43 | prose 500/0.30 | prose 618/0.43 | prose 763/0.24 | s per solve (763) |
|---|---|---|---|---|---|
| ref: order 4 (2 M moves, T 3→0.05) then order 7 (1 M, T 1→0.05); 8 restarts | 0.11 (0/3) | 0.73 (0/3) | 0.18 (0/3) | 0.97 (3/3) | 117 |
| ref without the adjacency prior | 0.08 (0/3) | 0.56 (0/3) | 0.11 (0/3) | 0.80 (1/3) | 88 |
| ref with CRP weight 2 | 0.11 (0/3) | 0.42 (1/3) | 0.13 (0/3) | 0.24 (0/3) | 97 |
| ref + block moves | 0.14 (0/3) | 0.70 (1/3) | 0.24 (0/3) | 0.98 (3/3) | 424 |
| **screen32:** 32 order-4 restarts, best 4 by order-7 J go on to order 7 | 0.12 (0/3) | **0.81** (1/3) | **0.25** (0/3) | 0.97 (2/3) | 137 |
| screen64 (64 → 8) | 0.16 (0/3) | 0.69 (1/3) | 0.22 (0/3) | 0.97 (3/3) | 245 |

**Frozen:** screen32 (best mean, 0.54), in `data/derived/keyless_b3/frozen_config.json`. All weights are 1. The adjacency prior is worth about +0.17 on B2-shaped and +0.07 on B3-shaped ciphers. At B3's shape (618 numbers, 0.43), no configuration recovers more than about a quarter of the letters. In every run there, the true mapping scores above the decode found, so the limit is search, not the model.

## H171: neural character language model as the scorer — done on the GPU; B3 not significant, test too weak to decide

The M8.15 session ran H171 on the GPU with this workstream's code (`beale/keyless_neural.py`: model, data, solver, job lists, threshold rule) and gates. Full results: `results/gpu_backend.md` §7 and `data/derived/gpu_backend/h171/`. No CPU duplicate was run here: `data/derived/keyless_b3/neural/SKIP_H171` makes the chain skip it.

- **Model.**
  - A fixed-context neural letter model (previous 20 letters, layers 512 and 256), trained for 100,000 steps × 1,024 windows on the same pre-1890 training stream.
  - Held-out: **2.485 bits per letter**. That is about a 5-gram (2.489) and worse than the order-7 model the n-gram solver uses (2.095).
- **Gate 1 (B2): passed.** 763 numbers 0.976 (its n-gram stage alone: 0.984); 618 0.979; 314 0.143.
- **Identifiability.** On four B3-shaped prose ciphers, the neural objective ranks the truth (−1.49 to −1.76 per letter) above every decode found (−1.85 to −2.03). Neural refinement adds 0–3 points of accuracy (0.16–0.56).
- **Curve (3 × 3).** Solvable only at a low ratio: 0.95–0.97 at ratio 0.30 for 314 and 618 numbers. At B3's ratio (0.43): 0.04–0.20 at every length. At 0.68: 0.04–0.10.
- **Nulls.** Shuffled B3 −2.062 ± 0.023 (max −2.032); fabricated B3 −2.143 ± 0.094 (max −2.020).
- **Frozen threshold:** −1.924 per letter (α = 0.01, one test), frozen before B3 was scored.
- **Control power: 0 / 12** (prose 0/6, name lists 0/6).
- **B3: −2.078 per letter: not significant.** It falls below the threshold and below the shuffled-null mean.

**Verdict under the acceptance rule.** No find (A1 fails). With 0% control power at B3's shape, the family status is **too weak to decide**: B3's non-result carries no information about whether it is English. As with the n-gram solver, the scorer prefers true plaintexts, and the obstacle is search at about 2.3 uses per symbol.

## Gate 2 result: solvability curve (done)

Every cell has 3 prose and 2 name-list synthetic ciphers (`runs/curve.*.jsonl`), each encoded at B3's key density.

### Gate 2: solvability curve, prose (mean accuracy; actual ratio in brackets)

| n \ ratio | 0.3 | 0.43 | 0.55 | 0.68 |
|---|---|---|---|---|
| 300 | 0.96 (0.30) | 0.20 (0.43) | 0.13 (0.54) | 0.15 (0.68) |
| 400 | 0.92 (0.30) | 0.24 (0.44) | 0.14 (0.55) | 0.08 (0.67) |
| 500 | 0.94 (0.30) | 0.31 (0.43) | 0.07 (0.54) | 0.10 (0.69) |
| 618 | 0.96 (0.29) | 0.10 (0.43) | 0.10 (0.55) | 0.10 (0.68) |
| 700 | 0.92 (0.31) | 0.14 (0.43) | 0.14 (0.55) | 0.12 (0.68) |
| 800 | 0.94 (0.30) | 0.16 (0.43) | 0.07 (0.55) | 0.10 (0.68) |

### Gate 2: solvability curve, names (mean accuracy; actual ratio in brackets)

| n \ ratio | 0.3 | 0.43 | 0.55 | 0.68 |
|---|---|---|---|---|
| 300 | 0.57 (0.29) | 0.05 (0.43) | 0.07 (0.55) | 0.08 (0.69) |
| 400 | 0.24 (0.31) | 0.18 (0.43) | 0.15 (0.57) | 0.10 (0.68) |
| 500 | 0.40 (0.29) | 0.19 (0.43) | 0.07 (0.54) | 0.07 (0.68) |
| 618 | 0.36 (0.30) | 0.19 (0.41) | 0.09 (0.54) | 0.07 (0.69) |
| 700 | 0.23 (0.31) | 0.13 (0.42) | 0.08 (0.57) | 0.08 (0.68) |
| 800 | 0.20 (0.29) | 0.12 (0.44) | 0.05 (0.53) | 0.11 (0.68) |

**Reading the curve.**
- **Ratio 0.30:** prose is solved at every length, 300–800 (0.92–0.96).
- **Ratio 0.43 (B3's) and above:** accuracy collapses, at every length, to 0.05–0.31. The ratio, not the length, decides solvability in this range; this is the curve the literature lacked.
- **Name lists** are harder still. Even at 0.30 they reach only 0.20–0.57.
- **Why the solves fail** (prose runs whose best decode scores at least the true mapping, i.e. no search failure):

  | Ratio | Runs |
  |---|---|
  | 0.30 | 12/30 |
  | 0.43 | 0/30 |
  | 0.55 | 8/30 |
  | 0.68 | 17/30 |

  - **At B3's ratio the failure is pure search.** The order-7 objective prefers the truth in every run, but no run reaches it.
  - **At 0.55–0.68 the model itself starts to fail.** Gibberish outscores the truth, as expected near and below the unicity distance.

## How to check on the runs

Everything is resumable: finished jobs are skipped on restart.
- **Per-phase results:** `data/derived/keyless_b3/runs/<phase>.w{0,1}.jsonl`, one JSON line per solve.
- **Logs:** `data/derived/keyless_b3/logs/<phase>.w{0,1}.log`.
- **Progress:** `cat data/derived/keyless_b3/runs/<phase>.w*.jsonl | wc -l`, against the job count from `python -c "from beale.keyless_b3 import jobs; print(len(jobs('<phase>')))"`. Counts: tune 72, tune_words 48, b2 39, curve 168, power 76, null 220, target 8.
- **Stop after the current jobs:** `touch data/derived/keyless_b3/STOP`. Remove the file to resume.
- **Run order:**
  1. `./beale/keyless_b3_run.sh tune_words b2 curve`
  2. Freeze the gazetteer and crib weights into `frozen_config.json`.
  3. `./beale/keyless_b3_finish.sh` (queued by `beale/keyless_b3_queue.sh`). This runs power and null, freezes and writes the thresholds into this file, then scores the targets. Its H171 steps are skipped because H171 was run on the GPU.
- **Rebuild the summary:** `.venv/bin/python -m beale.keyless_report` (`results/keyless_b3.json`); add `tables` for markdown.

## Gazetteer and crib weights (tune_words; synthetic name lists only)

Six B3-shaped name-list ciphers per setting, the same ciphers across settings. Mean accuracy:

| Term | 0 | 0.25 | 0.5 | 1 | 2 |
|---|---|---|---|---|---|
| Gazetteer bonus (nats per letter) | 0.141 | 0.153 | **0.179** | 0.148 | — |
| Crib bonus (plaintexts contain all four cribs) | 0.123 | — | **0.183** | 0.104 | 0.116 |

Frozen: gazetteer 0.5, cribs 0.5. Both gains are small: a few names do not anchor the solve.

## Gate 1 result: B2 without its key — PASSED

| Numbers | Accuracy (three seeds) | Decode |
|---|---|---|
| 763 | 0.984, 0.987, **0.991** (the highest-J run is 0.991) | `ihavedepositedinthecountyofbedfordaboutfourmilesfrombufordsinanexcavationorvault…` |

Full gate (10 order-shuffled B2s per length give the null for the order-7 log-likelihood per letter):

| Numbers | Accuracy of the highest-J run | Accuracy, each run | LM per letter | Shuffled B2 | z |
|---|---|---|---|---|---|
| 763 | **0.991** | 0.984, 0.991, 0.987 | −1.409 | −2.872 ± 0.053 | 27.4 |
| 618 | 0.984 | 0.976, 0.984, 0.972 | −1.393 | −2.684 ± 0.055 | 23.5 |
| 314 | 0.115 | 0.089, 0.032, 0.115 | −2.004 | −2.107 ± 0.047 | 2.2 |

**B2 at 314 numbers fails.** B2's first 314 numbers have 0.45 distinct symbols per letter, which is B3's ratio. The first 618 have 0.28 and are solved. On B2 itself, solvability turns on the ratio, exactly as the synthetic curve shows.

<!-- prereg:ngram -->
### Pre-registered thresholds, ngram solver (frozen 2026-12-05 11:54, before any target was scored)

| test | threshold S | shuffled null mean ± sd (max) | fabricated null mean ± sd (max) | control power: prose | names |
|---|---|---|---|---|---|
| base|B3 | **-1.974** | -2.183 ± 0.045 (-2.050) | -2.285 ± 0.111 (-2.082) | 0.00 (n=10) | 0.00 (n=10) |
| gaz|B3 | **-1.970** | -2.200 ± 0.035 (-2.119) | -2.297 ± 0.116 (-2.074) | 0.00 (n=10) | 0.00 (n=10) |
| cribs|B3 | **-1.979** | -2.182 ± 0.042 (-2.092) | -2.284 ± 0.109 (-2.060) | 0.00 (n=10) | 0.00 (n=10) |
| base|B1P2 | **-1.411** | -1.570 ± 0.040 (-1.499) | -1.620 ± 0.074 (-1.479) | 0.00 (n=8) | 0.00 (n=8) |

## Power with B3-matched clustering (M8.24)

**Where it landed: the verdict stays "too weak to decide".** On genuine controls that cluster like B3 (166–171 adjacent-number pairs, against B3's 168), the frozen solver crosses its frozen threshold on 1 of 60 B3-shaped controls and 0 of 16 shaped like B1 part 2. It recovers no control's plaintext: the best is 48% of letters, and none reaches 50%. Matching B3's clustering does not help the solver. Accuracy on B3-shaped controls is 0.14–0.25, against M8.9's 0.12–0.22.

**Why this was checked.** M8.9's B3-shaped controls had only 56–83 adjacent-number pairs (two used numbers one apart). B3 has 168. The solver's adjacency prior (ADJ) rewards neighboring numbers that map to the initials of neighboring key words, so controls that cluster like B3 might have been easier to solve. That would have made M8.9's 0% power too pessimistic.

### Encoder (frozen 2026-12-05 15:30:45 EST, before the solver saw any control)

`beale/keyless_adj.py` uses M8.9's genuine encoder unchanged, except for one habit:
- **Unchanged from M8.9:** the held-out key books, the plaintext kinds (prose, name lists, names_cribs for the cribs configuration), the length, the key length K (988 for 618 numbers, 783 for 314), the Chinese-restaurant homophone re-use, the 0.5% ±1 slips, and the ±0.02 window on the distinct-symbol ratio.
- **The new habit (early words):**
  - A new homophone x is drawn from the letter's unused key positions with weight exp(−x / λ_top).
  - The writer takes it with M8.9's re-use probability α / (α + uses) times exp(−x / λ_reach). Otherwise he re-uses an old homophone.
  - With λ_top = λ_reach = ∞ this is exactly M8.9's encoder.
- **Tuning:** one knob per shape, tuned on synthetic draws only, so that the mean ratio and the mean count of gap-1 pairs match the target. α was re-tuned to the ratio at every setting.
- **Acceptance band:** each control was redrawn until its gap-1 count fell in the band (B3: 150–190; B1 part 2: 71–91, around its own 81).
- **Files:** settings and every control cipher are in `data/derived/keyless_adj/encoder_frozen.json`; tuning is in `tune.json`.

| Shape, kind | λ_top | λ_reach | α | K |
|---|---|---|---|---|
| B3, prose (also names_cribs) | 10 | 1142 | 14.6 | 988 |
| B3, name lists | 10 | 580 | 24.9 | 988 |
| B1 part 2, prose | 193 | ∞ | 23.8 | 783 |
| B1 part 2, name lists | 167 | ∞ | 22.9 | 783 |

### Controls against the real ciphers

Means over the controls; ± is the sd. "Gap d" counts pairs of used numbers exactly d apart. Statistic definitions are those of `beale/b3_fabrication_model.py`.

| | Ratio | Uses per symbol | Gap 1 | Gap 2 | Gap 3 | Serial corr. | Repeated pairs | Coverage 1–99 | Median number |
|---|---|---|---|---|---|---|---|---|---|
| **B3** | 0.426 | 2.35 | **168** | 36 | 12 | 0.62 | 2 | 0.93 | 94.5 |
| M8.24 prose (10) | 0.431 | 2.32 | **171 ± 7** | 36 | 15 | 0.05 | 15 | 0.97 | 120 |
| M8.24 name lists (10) | 0.425 | 2.36 | **166 ± 12** | 36 | 16 | 0.07 | 20 | 0.96 | 122 |
| M8.24 names_cribs (10) | 0.422 | 2.37 | **166 ± 9** | 30 | 15 | 0.04 | 14 | 0.97 | 115 |
| M8.9 prose (10) | 0.421 | 2.37 | 69 ± 8 | 47 | 39 | 0.00 | 12 | 0.26 | 499 |
| **B1 part 2** | 0.685 | 1.46 | **81** | 32 | 22 | 0.33 | 0 | 0.72 | 125.5 |
| M8.24 B1 part 2, prose (8) | 0.686 | 1.46 | **79 ± 6** | 45 | 25 | −0.04 | 0.6 | 0.58 | 218 |
| M8.24 B1 part 2, name lists (8) | 0.689 | 1.45 | **81 ± 6** | 45 | 25 | 0.04 | 0.9 | 0.62 | 212 |

**What matches and what does not.**
- **Matched:** the new controls match B3 on adjacency (gap 1 and gap 2), coverage of 1–99 and the reuse level, and are close on the median number.
- **Not matched:** they do not match B3's serial correlation (0.04–0.07 against 0.62) or its repeated pairs (14–20 against 2). These were reported, not forced.
- **Neither gap matters for the conclusion.** The solver's objective never looks at the size order of consecutive numbers, so serial correlation does not enter it. More repeated pairs give the solver more constraints, so on that count the controls are, if anything, easier than B3.

### Power against the frozen thresholds

The run used the frozen solver (`frozen_config.json`) and the frozen thresholds (`thresholds.json`, 2026-12-05 11:54), neither changed. It took one solve per control, as M8.9 did, with 2 workers × 2 threads, from 19:31 to 20:07 on 5 Dec, after M8.22 had finished. B3 and B1 part 2 were not re-scored.

"Accuracy" is the share of plaintext letters recovered. S is the order-7 log-likelihood per letter of the best decode; a control counts toward power when its S exceeds the threshold.

| Test | Kind | Above threshold | Accuracy: mean (max) | Controls ≥ 0.5 accuracy | Mean S (max) | Threshold | M8.9 accuracy, same cell |
|---|---|---|---|---|---|---|---|
| base, B3 | prose | 1/10 | 0.23 (0.48) | 0 | −2.102 (−1.970) | −1.974 | 0.22 |
| base, B3 | name lists | 0/10 | 0.19 (0.33) | 0 | −2.137 (−2.049) | −1.974 | 0.12 |
| gaz, B3 | prose | 0/10 | 0.18 (0.40) | 0 | −2.105 (−2.016) | −1.970 | 0.21 |
| gaz, B3 | name lists | 0/10 | 0.18 (0.28) | 0 | −2.137 (−2.083) | −1.970 | 0.12 |
| cribs, B3 | prose | 0/10 | 0.25 (0.37) | 0 | −2.092 (−1.990) | −1.979 | 0.20 |
| cribs, B3 | names_cribs | 0/10 | 0.14 (0.18) | 0 | −2.137 (−2.077) | −1.979 | 0.12 |
| base, B1 part 2 | prose | 0/8 | 0.11 (0.20) | 0 | −1.575 (−1.495) | −1.411 | 0.09 |
| base, B1 part 2 | name lists | 0/8 | 0.10 (0.14) | 0 | −1.557 (−1.517) | −1.411 | 0.11 |

**Power at the acceptance rule's level** (α = 0.01 family-wise, the frozen thresholds):

| Test | Power |
|---|---|
| base, B3 | **5%** (1/20) |
| gaz, B3 | **0%** (0/20) |
| cribs, B3 | **0%** (0/20) |
| base, B1 part 2 | **0%** (0/16) |

**The one crossing is not a solve.** Prose control 2 cleared the base threshold by 0.004 (S −1.970 against −1.974) with 48% of letters right. Its decode begins `aovpspanishnegrosteatenforthusasunflitchelatadeadunsthereani`. It would have gone on to A2 and A3; it counts toward power here only because power is defined by the threshold.

**The limit is still search, not the model, at B3's shape.** In every B3-shaped control the planted mapping outscores the decode found, by 170–360 nats on average per cell.

**B1 part 2's shape is different.** At ratio 0.685 the model itself fails as well: in 11 of 16 controls the decode scores at least as high as the planted mapping. That is gibberish outscoring the truth, as the gate 2 curve showed.

### What this means for the B3 verdict

- **The band does not move.** The ≥80% "closed" and 50–80% "evidence against" bands are not reached. At 0–5% power every test is in the < 50% band, so the family stays **too weak to decide** (claim type C).
- **The real scores still carry no information.** B3's existing scores (all below threshold, among the nulls) and B1 part 2's say nothing about whether either hides English.
- **The clustering objection to M8.9's power estimate is answered.** A genuine encoder that clusters as much as B3 does is not detectably easier for this solver. M8.9's 0% was not an artifact of under-clustered controls.

**Course correction (short).**
- **The encoder form changed.** The brief's suggested locality, a preference for key positions near the previous number, could not reach B3's adjacency. A Laplace weight on the distance from the last number, or from the last new lookup, with or without local re-use, and a forward-scanning pointer with restarts, all top out at about 110–125 gap-1 pairs at ratio 0.426 (probes before tuning, synthetic only).
- **Why:** B3's adjacency comes from dense use of the start of the key (92 of the numbers 1–99, 150 numbers below 200, and blocks such as 200–219 and 310–321), not from serial locality. The early-word habit reproduces that. On its own it saturates near 155 pairs, and the reach factor carries it to 168.
- **A smoke-test crossing did not repeat.** In the 2-control smoke test (before the main run), prose control 0 crossed the base threshold (S −1.961, accuracy 0.33). In the main run, with its own seed, the same control scored −2.029 (accuracy 0.29). Crossings near the threshold depend on the seed.

**Files.**
- Code: `beale/keyless_adj.py`, `beale/keyless_adj_run.sh`.
- Data: `data/derived/keyless_adj/` (`encoder_frozen.json`, `tune.json`, `runs/power.w{0,1}.jsonl`, `runs/smoke.w0.jsonl`, `power_summary.json`, `logs/`).
