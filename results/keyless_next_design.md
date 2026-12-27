Status: done (2026-12-05). M8.23 groundwork: design, literature, synthetic-only prototypes. B3 and B1 part 2 were not scored at any point.

# M8.23 Design for a key-free solver strong enough to test B3

**No search change we tried moves B3-shaped ciphers anywhere near the 50% control power needed before B3 may be scored, so the recommendation is no-go for scoring B3.** Four prototypes on M8.9's own B3-shaped controls (618 numbers, 0.43 distinct symbols per letter) stay at 0.09–0.29 mean accuracy (share of letters recovered), as M8.9 did (0.12–0.24 on the same controls):
- replica exchange with heat-bath moves;
- a floored ("resilient") order-7 score;
- iterated ruin-and-recreate;
- a partial-key (wildcard) objective.

The diagnostics show why. The planted key is a deep, narrow hole. A map that is 70% correct does not climb back to it: re-annealing loses accuracy, to 0.52–0.58. Yet the ordinary M8.9 schedule finishes the job (0.83 of letters on prose) once 10% of the symbols are clamped to their correct letters, and 0.94 once 30% are. The anchors must be exactly right, though: if 30% of the clamped letters are wrong, the solve collapses to 0.28, and the score barely notices.

So the problem is not "more search". It is "find about 25–80 exactly correct symbol assignments". Nothing inside the cipher we tried (restart consensus, partial-key scoring, frequent-symbol subproblems) supplies them.

The one outside source, cribs under the names-and-residences hypothesis, falls short even as an oracle.
- Every crib occurrence placed at its true position gives 0.49–0.70 on B3-shaped name lists; one 21-letter crib gives 0.27–0.35.
- Only 1 of these 6 oracle completions clears M8.9's frozen crib threshold (F0, §3.7).

So the crib route cannot reach 50% control power even with perfect placement, and is closed at the feasibility stage. **Recommendation: do not build a new key-free B3 solver now.** Keep the anchor-and-complete design (§4) on file for the day an anchor source exists that pins about 30% of symbols exactly.

## 1. The problem in numbers

| Quantity | B3 | Synthetic B3-shaped controls (M8.9 power phase) | B2's first 314 numbers | B2 (763) |
|---|---|---|---|---|
| Length (letters) | 618 | 618 | 314 | 763 |
| Distinct numbers (symbols) | 263 | 251–275 | ≈ 141 | 180 |
| Distinct symbols per letter | **0.43** | 0.41–0.44 (target 0.426) | 0.45 | 0.24 |
| Mean uses per symbol | 2.35 | 2.2–2.5 | 2.2 | 4.2 |
| Adjacent-number pairs (gap 1) | **168** | 56–83 (mean 70) | — | 89 |
| Key-free unicity distance at order 7 (`results/final_verdict.md`, H218) | 415 letters (length / U = 1.4–1.8) | similar | — | 284 (2.6–3.3) |
| M8.9 accuracy (frozen solver) | not significant; power 0% | prose 0.22, names 0.12 (10 + 10) | 0.115 | 0.991 |

- **Identifiability is not the limit.** In every 618-letter B3-shaped run, M8.9's and ours, the planted map scores above the decode the search returns, by 35–500 nats (typically 150–450).
- **Length/U alone does not explain the failure.** Zodiac-340's first section is at the same length/U (153 letters, 63 symbols, 0.41) and is reported solvable crib-free with ≥ 7-grams (§2.2). Our solver on 153-letter, 0.41 book ciphers recovers 0.19–0.87 (mean 0.52), and on 300-letter, 0.43 ciphers 0.23–0.58. At fixed ratio, accuracy falls as the number of symbols grows (§3.5).
- **Success means a gate that makes a B3 null informative.** That is ≥ 80% of letters recovered on B3-shaped synthetic ciphers (618 numbers, ratio 0.43), on prose and on name lists, with ≥ 80% of controls clearing a frozen null threshold. Under `results/acceptance_rule.md` §C that is a **closed** family; 50–80% is **evidence against**; < 50% is **too weak to decide**, which is where M8.9 and H171 stand (0/20, 0/12).
- **Where we stand.** The best prototype mean here is 0.29 (prose). The only conditions that reach 0.8 are oracle anchors (§3.3).

## 2. Literature and methods review

[V] marks what was checked in the source during this task; [R] marks what comes from recollection or a secondary source. PDFs of the open-access papers are in `research_notes/keyless_next/` (14 files, listed in §6).

### 2.1 AZdecrypt (Jarl Van Eycke, "Jarlve") [V, from the source code and forum]

**What it is.** Simulated annealing over symbol → letter maps with up to 8-gram tables. Source: `github.com/doranchak/azdecrypt`.
- **Score.**
  - The per-window values are byte-quantized log-frequencies (0–255) with unseen n-grams floored at 0, so a garbled window costs a fixed amount.
  - Score = mean window value × an n-gram factor × entropy^w, where entropy is that of the plaintext letter distribution. The weight w is 0.25–1.0 by order (1.0 for 6–7-grams).
  - The entropy term stops "n-gram spaghetti". It is AZdecrypt's analogue of our CRP term.
- **Moves.**
  - Symbols are visited in a shuffled sweep.
  - The proposed letter is usually the one that maximizes a random window containing the symbol, not a uniform draw.
  - Acceptance is threshold-style: the reference score is lowered after each rejection.
- **Schedule.**
  - 500,000 iterations per restart, growing 1.04× per restart.
  - 3/2/1 sub-restart levels, the later ones from the global best.
  - Start temperature ∝ ln(l)/(s/l), so higher multiplicity starts colder.

**Evidence in our regime.**
- Jarlve (forum, 2019): ratio 0.25–0.3 can be attempted with 5-grams, above that needs 6–8-grams, and "anything above 0.5 is nearly impossible unless there is some extra structure".
- Forum benchmarks on prefixes of Zodiac-408 reach 0.61 at 80 letters with 6-grams. Two caveats: Z408's homophones are cycled, and its text may be in the custom corpora.
- **The AZdecrypt repository holds two B3 emulations in exactly our regime:**
  - "Jarlve Beale 3 emulation 1 (names)": 621 numbers, 263 distinct, 0.424.
  - glurk's "Beale 3 emulation challenge": 618 numbers, 258 distinct, 0.417. **It is filed under `Ciphers/Unsolved`.**
  - We found no report of either being solved.

**How it plugs in.**
- Our objective already has the equivalents of the entropy term (CRP) and the window floor (prototype P2).
- The context-best proposal is subsumed by heat-bath moves (prototype P1, which scores all 26 letters).
- The two repository ciphers are useful **external controls** for the next stage (§4.2).

### 2.2 The Zodiac-340 solution (Oranchak, Blake & Van Eycke, *Cryptologia* 2024; arXiv 2403.17350) [V]

**How Section 1 was solved** (rows 1–9: 153 letters, 63 symbols, 0.41):
- 655,088 transposition variants were run through AZdecrypt with 6-grams. One variant showed legible phrases over about 23% of the text.
- Section 1 alone then gave a "negative result … likely due to the high multiplicity".
- Locking three cribs fixed 27 of 63 symbols (43% of the key, 54% of the text). With those locked, the search "quickly converged".
- Footnote 7: AZdecrypt can solve the 9 rows crib-free with ≥ 7-grams. No restart counts are given.

**Relevance.**
- This is the only documented key-free solve at ≥ 0.4. It is 4× shorter than B3, has 4× fewer symbols, and its homophones were cycled (Z340's symbol use is near-sequential), which is extra structure B3 lacks.
- **Locking a partial key and re-annealing is how the authors finished.** That is the mechanism our anchor experiment (§3.3) quantifies: 43% of symbols locked is far more than the 10–30% we find sufficient.

### 2.3 Beam search with exact LM scoring (Nuhn, Schamper & Ney 2013, ACL P13-1154; 2014, EMNLP D14-1184) [V]

**What it is.**
- Fix one symbol per beam level, in a chosen extension order (most frequent first, or an order maximizing fully fixed n-grams, itself found by a width-100 beam with weights (0, 1, 1, 1, 1, 1, 2, 3) on orders 1–8).
- Prune to the top-k partial maps.
- 2013: only fully fixed n-grams are scored.
- 2014: every fixed position is scored with its longest fixed context, backing off to the unigram (a non-admissible rest cost).

**Evidence.**
- Z408 (0.13): 8-gram model, beam 26, under 10 s.
- B2 (762 letters, 182 symbols, 0.24): 8-gram model, beam 10 M, 157 of 185 symbols correct. The gold hypothesis falls out of the beam after 35 symbols.
- B1 and B3: "our algorithm does not yield any reasonable decipherments."
- Nuhn & Ney 2013 (P13-1060): optimal decipherment is NP-hard even under a bigram LM.
- Nuhn & Knight 2014 (D14-1185): cipher-type detection, not search.

**How it plugs in.**
- The 2014 back-off rest cost is exactly the partial-key objective we tested as prototype P4 (§3.4). Inside annealing it overfits: partial gibberish outscores the truth.
- With a short-context penalty, the assigned symbols are right only at chance level (3–8%).
- A beam with a 10 M width over 263 symbols would also have to hold the truth through ~100 nearly unconstrained levels, which B2's 35-symbol drop-out suggests it will not. **Not recommended as the main search.**

### 2.4 Neural approaches [V]

- **Kambhatla, Mansouri Bigvand & Sarkar 2018 (EMNLP D18-1102).**
  - Nuhn-style beam whose rest cost samples the unfixed letters from an LSTM character LM, plus a symbol/letter frequency-matching term.
  - Results: Z408 1.22% symbol error at beam 1 M; B2 4.98% (Nuhn: 5.4% at 10 M). Nothing on B1 or B3.
- **Kambhatla, Born & Sarkar 2023 (Findings EACL, 2023.findings-eacl.160).**
  - Recodes ciphertext by symbol recurrence and trains a Transformer on synthetic homophonic ciphers.
  - Results: 2.2% error at ≤ 85 symbols over 400–700 letters (≤ 0.21); 18% on Charles I (0.275). Nothing at ≥ 0.4.
- **Aldarrab & May 2021 (ACL).** 1:1 substitution only.
- **Our own H171** (`results/gpu_backend.md` §7): a 20-letter-context NPLM as scorer ranks the truth first but adds 0–3 points of accuracy. The search, not the scorer, is the limit.
- **How it plugs in.** A neural scorer is not the bottleneck at this shape.
- **A learned proposal** (a model trained on synthetic B3-shaped ciphers to output per-symbol letter posteriors) is the one neural idea that targets the anchor problem directly. There is no evidence for it at ≥ 0.4; it is listed as a long-shot in §4.5.

### 2.5 Lasry's methodology (PhD thesis, Kassel 2018; Lasry & Bonavoglia, HistoCrypt 2022) [V]

**Principles.**
- Hill climbing or annealing, used single, nested or sequential.
- Shrink the search space.
- **Adaptive scoring (GP3).** A "resilient" score rewards partly correct keys; a "selective" score ranks nearly correct ones. High-order n-grams are selective but not resilient, and "the most challenging part … is the recovery of the first correct key elements". So start resilient and switch to selective.
- Variable neighborhoods, and many restarts with a preliminary search for good initial keys.

**Homophonic evidence.**
- A 1721 papal letter (198 groups, 47 distinct, 0.24) needed 5-grams, a period corpus and manual work.
- The Mary Stuart letters were about 30% recovered by hill climbing; the rest was manual [R].

**How it plugs in.**
- M8.9's order-4 → order-7 staging is GP3 already.
- Prototype P2 tests a floored, more resilient order-7 score.
- Our diagnostics sharpen GP3's warning: at B3's shape, order 7 gives no reward to partial keys below ~90% correctness (§3.2), and order 4 rewards the wrong keys.

### 2.6 Parallel tempering, population MCMC, restarts

- **No published use of replica exchange or population annealing on homophonic ciphers was found.**
- Chen & Rosenthal 2012 (*Stat. Comput.*) [V] use plain tempered Metropolis on simple substitution and transposition.
- **Berg-Kirkpatrick & Klein 2013 (EMNLP D13-1087)** [V] is the only quantitative evidence that restart counts move accuracy:
  - Z408: EM with 1 restart averages 18%, with 100 restarts 90%.
  - On synthetic Z340-like ciphers (0.185) accuracy keeps rising up to 10⁵ restarts, with the good optima rare peaks.
- **How it plugs in.**
  - Prototype P1 is replica exchange with heat-bath moves.
  - For restarts we measured the tail directly: 96 independent M8.9-style solves on 6 controls gave no run ≥ 0.5 and two ≥ 0.3 (§3.4).

### 2.7 Landscape remedies

- **Dhavare, Low & Stamp 2013** (*Cryptologia*) [R; figures quoted by Kopal 2019, V]: an outer hill climb over homophone counts per letter, an inner digram hill climb. At 1,000 letters: success ~100% at 28 symbols, falling to 40–45% at 55–65 symbols. Our CRP term already integrates the homophone counts out.
- **Ravi & Knight 2011** (ACL P11-1025) [V]: Gibbs sampling over symbol types, with a sparse channel prior and an interpolated word + letter-trigram LM.
  - Z408: 23.0% with the letter 3-gram alone, 97.8% with the word model.
  - The word model's gain came against a trigram. Our order-7 model already captures most within-word structure (2.10 bits per letter), and the planted map already wins, so a word term adds identifiability we do not lack.
- **Kopal 2019, CrypTool 2** (HistoCrypt) [V]: fixed-temperature annealing over pairwise swaps with spare key slots; an interactive mode auto-locks recurring dictionary words. Reported up to 0.16. B3 has no recurring number sequences, so auto-locking has nothing to grip.
- **Chu, Valenti & Knight 2020** (EMNLP) [V]: key-side constraints for the Wilkinson code. They note, but do not implement, that adjacent book positions constrain adjacent initials. M8.9 implemented it (ADJ, worth +0.07 on B3-shaped ciphers).
- **Corlett & Penn 2010** [V]: exact A* search for 1:1 ciphers only.
- **King & Bahler 1993** [R]: defined multiplicity.

### 2.8 Solves at ≥ 0.4 with a few hundred symbols

| Case | Size | Symbols per letter | Outcome |
|---|---|---|---|
| Z340 section 1 | 153 letters, 63 symbols | 0.41 | Failed with 6-grams; solved with cribs (43% of symbols locked); crib-free with ≥ 7-grams per footnote [V] |
| Z408 prefixes (forum) | 80 letters, 49 symbols | 0.61 | Solved with 6-grams; cycled homophones, possible corpus contamination [V] |
| B1 and B3 (Nuhn et al. 2014) | 520/299 and 618/264 | 0.57 and 0.43 | No reasonable decipherment [V] |
| glurk's B3 emulation (AZdecrypt repository) | 618 letters, 258 symbols | 0.417 | Filed as unsolved [V] |
| M8.9 / H171 (this project) | 618 letters, ~263 symbols | 0.43 | 0.05–0.31; power 0/20 and 0/12 |

**No published or forum-documented key-free solve exists at B3's shape.** Every solve at ≥ 0.4 is either much shorter (≤ 153 letters, ≤ 63 symbols) or was finished with locked cribs.

## 3. Synthetic-only feasibility prototypes

### 3.1 Set-up

- **Test set.** M8.9's own B3-shaped power-phase controls, regenerated bit-for-bit: `keyless_b3.synth_cipher(618, 0.426, kind, seed = crc32("power_<kind>_618_0.426_<rep>"))`.
  - The plaintext is checked identical to M8.9's recorded truth text, and the planted map's J reproduces M8.9's `truth_score` exactly (−2332.93 for prose 0).
  - Held-out period books for prose; the B3 fabrication model's vocabulary for name lists; keys from held-out books' word initials.
  - Screening uses prose and names reps 0–2; the crib test uses M8.9's `names_cribs` controls.
  - **B2, B3 and B1 part 2 were never loaded.**
- **Objective.** M8.9's J = order-7 LM + CRP + ADJ, all weights 1, no gazetteer. It is re-implemented in lean numba kernels (`beale/keyless_next_proto.py`) so that symbols can be clamped and moves can be heat-bath or replica-exchange. Incremental and full scores agree to 1e-8 nats.
- **Baseline.** M8.9's frozen configuration (screen32: 32 order-4 anneals of 2 M moves at T 3 → 0.05; the best 4 by order-7 J; order 7 for 1 M moves at T 1 → 0.05; greedy polish). Its recorded accuracies on the same ciphers come from `data/derived/keyless_b3/runs/power.w*.jsonl`. Our re-run of the same configuration through the new kernels is a sanity check (§3.4).
- **Compute.** `NUMBA_NUM_THREADS=2`, two processes, about 3 h of wall time in all. Seeds are derived from job ids by crc32 (`keyless_b3._seed`) and recorded with every result.
- **No GPU prototype was run.** The keyless annealer failed GPU parity in M8.15 (accuracy −0.11, p = 0.011), and none of the CPU prototypes was strong enough to be worth porting.

### 3.2 Diagnostic: the planted key is a deep, narrow hole

**Melt** (`melt.jsonl`): fixed-temperature Metropolis chains of 400,000 moves, 6 controls.

| T | 0.1 | 0.2 | 0.3 | 0.4 | 0.5 | 0.7 | 1.0 |
|---|---|---|---|---|---|---|---|
| From the planted map: accuracy | 0.97 | 0.97 | 0.96 | 0.96 | 0.96 | 0.95 | 0.93 |
| From the planted map: J − J(planted) | +50 | +52 | +53 | +57 | +55 | +55 | +51 |
| From random: accuracy | 0.06 | 0.07 | 0.06 | 0.07 | 0.05 | 0.08 | 0.07 |
| From random: J − J(planted) | −889 | −891 | −864 | −846 | −725 | −691 | −708 |

**Basin** (`basin.jsonl`): the planted map with a share x of symbols re-drawn at random, then three schedules. The two annealed schedules keep the better of two chains. 3 prose + 3 name lists per row.

| Share randomized | Accuracy at start | Greedy polish | Low-T anneal (0.3 → 0.02, 300 k moves) | M8.9 order-7 stage (1 → 0.05, 1 M moves) |
|---|---|---|---|---|
| 0.1 | 0.91 | 0.93 | 0.90 | 0.85 |
| 0.3 | 0.70 | 0.58 | 0.56 | 0.52 |
| 0.5 | 0.54 | 0.38 | 0.39 | 0.35 |
| 0.7 | 0.36 | 0.23 | 0.24 | 0.24 |

**Reading.**
- **The truth is thermally stable.** It does not melt even at T = 1 (it climbs about 50 nats to a nearby optimum, at 0.93–0.97 accuracy).
- **Its basin under single-symbol moves is narrow.** From 70% correct, every schedule, greedy included, loses accuracy. Correct symbols next to wrong ones are "repaired" into wrong letters, because every order-7 window around a wrong symbol is garbled. Only a ≥ 90%-correct start stays near the truth.
- **This is an energetic needle, not a melting problem.** That is why hotter, longer, tempered and population schedules cannot be expected to find it (P1 below).

### 3.3 Diagnostic: exactly correct anchors are enough, nearly correct anchors are worthless

**Seed curve** (`seed.jsonl`, `seed2.jsonl`). A share f of symbols is clamped to the planted letter and the rest solved from random with M8.9's schedule (8 order-4 anneals; the best 2 by order-7 J go to order 7; polish). 3 prose + 3 name lists per row.

| Symbols clamped (share of k) | Chosen | Positions covered | Accuracy, prose | Accuracy, names |
|---|---|---|---|---|
| 0.02 | at random | 0.02 | 0.30 | 0.13 |
| 0.05 | at random | 0.06 | 0.45 | 0.32 |
| **0.10** | at random | 0.10 | **0.83** | 0.49 |
| 0.20 | at random | 0.21 | 0.89 | 0.68 |
| **0.30** | at random | 0.30 | 0.94 | **0.82** |
| 0.45 | at random | 0.46 | 0.96 | 0.94 |
| 0.10 | most frequent first | 0.36 | 0.78 | 0.54 |
| 0.30 | most frequent first | 0.63 | 0.88 | 0.82 |

**Noisy anchors** (`seed2.jsonl`). 10% of symbols are clamped, of which only a share q carry the planted letter.

| Share of clamps correct | Accuracy, prose | Accuracy, names | J − J(planted), mean |
|---|---|---|---|
| 1.0 | 0.83 | 0.49 | −160 |
| 0.7 | 0.28 | 0.18 | −415 |
| 0.4 | 0.21 | 0.14 | −435 |
| 0.0 | 0.06 | 0.12 | −449 |

**Reading.**
- **About 26 exactly correct symbols** (10% of k, 6–10% of positions) turn a 0.22 solve into a 0.83 solve for prose. Name lists need about 30% of symbols (~80).
- **Anchors spread at random beat the most frequent symbols per position covered.**
- **The effect is all-or-nothing.** At 70% correct anchors the solve collapses, and J rises only 34 nats over all-wrong anchors. An outer search over anchor letters therefore faces the same needle as the original problem. **Anchors have to come from outside the search, or be found exactly.**

### 3.4 Prototypes

Accuracy is the share of plaintext letters recovered by the highest-J answer. "M8.9" is the frozen solver's recorded accuracy on the same 6 controls (prose reps 0–2: 0.28, 0.27, 0.18, mean 0.24; names reps 0–2: 0.14, 0.21, 0.19, mean 0.18). No run of any prototype reached the planted map's J.

| Prototype | Prose: accuracy (M8.9 on the same ciphers) | Names: accuracy (M8.9) | Runs reaching the planted map's J | Mean s per solve (M8.9) |
|---|---|---|---|---|
| Baseline re-run (M8.9 config, new kernels) | 0.24 (0.24): 0.07, 0.39, 0.25 | 0.12 (0.18): 0.10, 0.12, 0.14 | 0/6 | 32 (88) |
| P1 replica exchange, heat-bath, 16 replicas | 0.19 (0.24): 0.21, 0.21, 0.15 | 0.16 (0.18): 0.19, 0.14, 0.16 | 0/6 | 284 |
| P2 floored order-7 score (F = −5) | 0.29 (0.24): 0.58, 0.15, 0.13 | 0.17 (0.18): 0.23, 0.13, 0.15 | 0/6 | 36 |
| P3 iterated ruin-and-recreate | 0.28 (0.24): 0.27, 0.31, 0.27 | 0.09 (0.18): 0.11, 0.14, 0.02 | 0/6 | 144 |
| P4 partial-key annealing (pilot, prose 0, 6 settings) | assigned-symbol precision 0.03–0.08 | — | — | — (single thread, 600 k moves) |
| P4b frequent-symbol subproblem (10% of symbols), then completion | 0.16: 0.10, 0.25, 0.14 | 0.08: 0.09, 0.05, 0.09 | — | 15 |

Seeds: every run's seed is crc32 of its job id (`solver_<tag>_<kind>_<rep>`), recorded in the JSONL. Per-cipher values are listed for reps 0, 1 and 2. The baseline re-run differs from M8.9's recorded runs only through the random stream; the gap (prose 0.24 vs 0.24, names 0.12 vs 0.18) is within the run-to-run spread M8.9 itself shows (0.05–0.40 across its 10 + 10 controls).

**What each prototype is, and what it showed.**
- **P1, replica exchange** (`solve_pt`).
  - 16 replicas on a geometric ladder T 0.2–3.0, seeded cyclically from the 4 screened maps.
  - Heat-bath moves: all 26 letters are scored and one is drawn ∝ exp(ΔJ/T).
  - 400 rounds × 2,000 moves per replica, then neighbor swaps on alternating pairs.
  - Neighbor swap acceptance ranged from 0.00–0.03 at the worst pair to 0.55–0.63 at the best. Near-zero acceptance at some pairs means the ladder has a bottleneck.
  - The final J was 27–88 nats above the baseline re-run on the same cipher (−2603 to −2699), but accuracy fell (prose 0.19, names 0.16), at 9× the time. PT found better wrong optima, consistent with the needle diagnosis.
  - A finer ladder would remove the swap bottleneck, but not the fact that higher J is not bringing higher accuracy.
- **P2, resilient (floored) score** (`solve_floor`, F = −5 nats).
  - After the order-4 screen, 1 M moves on an order-7 score in which every letter contributes max(ln P, −5) (AZdecrypt's floor, Lasry's resilient-then-selective). Then 300 k plain order-7 moves at T 0.3 → 0.02, and polish.
  - The best single result here (prose 0: 0.58 vs M8.9's 0.28) comes from P2, but it is not consistent: 4 of 6 controls get worse than M8.9.
  - Its final J is 36–114 nats *below* the baseline re-run's in 5 of 6 controls: the floored stage leaves the plain order-7 objective worse off.
- **P3, iterated ruin-and-recreate (large-neighborhood search)** (`solve_lns`).
  - 3,000 iterations from each screened map. Ruin: every symbol in a random 10–30-letter window gets a random letter. Recreate: a local anneal of those symbols at T 0.4 → 0.02, then a greedy pass. Accept if J does not fall.
  - It ends 20–93 nats above the baseline re-run's J on every control, but accuracy does not follow (prose 0.28, names 0.09): it finds better wrong optima.
- **P4, partial-key (wildcard) annealing** (`beale/keyless_next_wild.py`, pilot on prose 0; `wild_pilot.json`).
  - Symbols may be unassigned. Unassigned positions cost h, and assigned letters are scored with their longest assigned context (Nuhn 2014's rest cost).
  - Without a correction the objective is not identifiable: partial gibberish scores −1932 against the planted map's −2333.
  - Charging short contexts β·(H_o − H_7) restores the planted map's lead at β ≥ 2, but the assigned symbols are right only 3–8% of the time (chance level) at every (β, h) tried.
- **P4b, frequent-symbol subproblem** (`freqsub.jsonl`).
  - The 10% or 20% most frequent symbols are annealed alone, every other symbol a wildcard and letters scored with back-off contexts. Then they are clamped and the rest completed.
  - Precision on the subproblem is 0.00–0.38 (mean 0.12). In 10 of 12 runs the partial map found scores *above* the planted letters on the same symbols, so the reduced problem is not identifiable: back-off contexts over 32–56% of the positions are too short.
  - After clamping and completion: 0.03–0.25.
- **Restart tail and consensus anchors** (`consensus.jsonl`).
  - 16 independent M8.9-style solves per control: 96 runs, none ≥ 0.5, two ≥ 0.3. The highest-J run is the most accurate in only 2 of 6 controls.
  - The modal letter of the top 5% of symbols by agreement is right 14–54% of the time (top 10%: 11–38%).
  - One round of bootstrapping (clamp the top 10% by agreement, complete) gives 0.08–0.23.

### 3.5 Scale check: a Zodiac-340-section-sized book cipher (`small.jsonl`)

| n | Ratio | Symbols | Accuracy (reps 0, 1, 2) | J − J(planted) | Mean |
|---|---|---|---|---|---|
| 153 | 0.41 | 63–64 | 0.51, 0.19, 0.87 | +38, −142, +36 | 0.52 |
| 300 | 0.43 | 124–132 | 0.23, 0.40, 0.58 | −126, −119, −155 | 0.40 |

(Own encoders tuned with `keyless_b3.tune_encoder`, cached in `data/derived/keyless_next/encoder_cache.json`; seeds crc32 of `small_<n>_<ratio>_prose_<rep>`; ~30 s per solve.)

- **At 153 letters and 0.41** (Z340 section 1's shape), the M8.9 schedule recovers 0.51, 0.19 and 0.87. Z340 section 1 is said to be solvable crib-free with ≥ 7-grams.
  - In rep 0 the decode is only 51% right yet outscores the planted map by 38 nats. At this length the model itself can be fooled.
- **At 300 letters and 0.43** the same schedule recovers 0.23–0.58 (mean 0.40), against 0.20–0.31 in M8.9's curve cell at that size. Every run is a search failure (the decode scores 119–155 nats below the planted map).
- **At 618 letters (B3's size)** it falls to 0.22.
- **So at fixed ratio, accuracy falls as the cipher grows,** even though longer ciphers carry more information. Short ciphers fail on the model, long ones on the search. The B3 problem is one of scale (263 symbols), not of multiplicity alone, which is consistent with the needle diagnosis: the number of symbols that must be right at once grows with k.

### 3.6 Upper bound for cribs (`crib.jsonl`)

On M8.9's `names_cribs` controls (B3-shaped name lists that contain "…of bedford county virginia" once and a Buford entry), the crib letters are clamped at their **true** positions and the rest is completed. This is an oracle: it bounds any crib-dragging design from above.

| Control (names_cribs) | Crib placements clamped | Symbols clamped (share of k) | Accuracy | J − J(planted) |
|---|---|---|---|---|
| rep 0, single "bedfordcountyvirginia" | 1 | 21 (0.08) | 0.35 | −290 |
| rep 1, single "bedfordcountyvirginia" | 1 | 20 (0.08) | 0.27 | −280 |
| rep 2, single "bedfordcountyvirginia" | 1 | 21 (0.08) | 0.30 | −347 |
| rep 0, every occurrence of the 4 cribs | 18 | 82 (0.31) | 0.70 | −186 |
| rep 1, every occurrence of the 4 cribs | 18 | 74 (0.29) | 0.65 | −141 |
| rep 2, every occurrence of the 4 cribs | 16 | 63 (0.23) | 0.49 | −274 |

**Reading.**
- **Even with oracle positions, cribs fall short of the 0.8 target.**
  - One correctly placed 21-letter crib anchors 8% of the symbols and gives 0.27–0.35.
  - Every crib occurrence placed correctly (16–18 placements, mostly the repeated "county") gives 0.49–0.70. That is less than the same share of randomly chosen anchors (30% of symbols → 0.82 on name lists), because crib anchors are clustered and their letters repeat.
- **A real dragging search can only do worse than this bound.** It must also find 16–18 placements, most of them the 6-letter "county", among ~600 positions each, and such short cribs fit many wrong positions.

### 3.7 F0: would perfectly placed anchors give control power? (`f0.jsonl`, `beale/keyless_next_f0.py`)

M8.9's power is the share of B3-shaped controls whose statistic S (order-7 log-likelihood per letter of the answer) exceeds the frozen null threshold. Here S is computed for re-runs of the oracle completions above, read against M8.9's frozen thresholds in `data/derived/keyless_b3/thresholds.json`: cribs|B3 −1.979, base|B3 −1.974. B3 itself was not touched; only the already-frozen numbers were read.

| Anchors (all exactly correct) | Controls | Accuracy | S of the completion | S of the planted map | Clear the frozen threshold |
|---|---|---|---|---|---|
| Single "bedfordcountyvirginia" placement | names_cribs 0–2 | 0.27–0.35 | −2.20 to −2.16 | −1.74 to −1.62 | **0/3** |
| Every occurrence of the 4 cribs (16–18 placements) | names_cribs 0–2 | 0.49–0.70 | −2.09 to −1.96 | −1.74 to −1.62 | **1/3** |
| 10% of symbols at random | prose 0–2 | 0.52–0.74 | −2.11 to −1.74 | −1.51 to −1.41 | 1/3 |
| 10% of symbols at random | names 0–2 | 0.53–0.63 | −2.19 to −2.02 | −1.84 to −1.73 | 0/3 |
| 30% of symbols at random | prose 0–2 | 0.92–0.96 | −1.46 to −1.43 | −1.51 to −1.41 | 3/3 |
| 30% of symbols at random | names 0–2 | 0.78–0.88 | −2.16 to −1.83 | −1.84 to −1.73 | 2/3 |

(Re-runs with fresh completion seeds, so accuracies differ from §3.3's runs by a few points.)

**Reading.**
- **Cribs fail F0.** Perfectly placed cribs give power of about 1/6, far below 50%.
- **Name lists are hard for the statistic itself.** Their planted maps sit only 0.14–0.36 nats per letter above the threshold, so a completion must be ~80% right before it clears.
- **What any anchor source must deliver to reach 50% power:** about 30% of symbols pinned exactly (≈ 80 symbols). 10% is enough for accuracy on prose but not for power.

## 4. Recommended execution plan

### 4.1 Go/no-go now

**No-go for scoring B3 (or B1 part 2) with any key-free solver in hand.**
- The best prototype mean at B3's shape is 0.29 (P2, prose; names 0.17), against M8.9's 0.24 / 0.18 on the same controls, and no run reaches the planted map's score. The oracle-anchored ceilings are 0.83 (prose, 10% random correct anchors) and 0.49–0.70 (name lists, every crib occurrence placed correctly), and no anchor source available without the truth comes near them.
- The acceptance rule requires ≥ 50% control power before a miss can count against English, and ideally ≥ 80%.
- Building the full gated pipeline (curve, nulls, pre-registration) around any of P1–P4 would reproduce M8.9's "too weak to decide".

### 4.2 What to build next: anchor-and-complete, gated on a feasibility stage

The design that the evidence supports has two parts.
- **(a) An anchor stage** proposes a small set of exactly specified symbol → letter assignments.
- **(b) A completion stage** runs M8.9's schedule with the anchors clamped (as `keyless_next_proto.complete`) and scores the result by J.

The completion is already strong enough. With correct anchors on 10% (prose) or 30% (name lists) of symbols it reaches 0.83 / 0.82, and the J gap between correct and wrong anchor sets is large (−160 vs −415 to −449 against the planted map). So the completion J can act as the *detector*: a right anchor set completes to about 160 nats below the planted map, a wrong one to 415–450 below, which is where unanchored search ends.

**The missing piece is the anchor source.** Candidates, in order of evidence:

1. **Cribs for the names-and-residences hypothesis: closed by F0 (§3.7).** Recorded here so that nobody re-opens it without a stronger statistic.
   - B2 describes B3 as names and residences. M8.9's crib list is "bedford", "county", "virginia", "buford"; extend it with the gazetteer of period Virginia counties, given names and surnames, and the kin words.
   - Each placement of a crib at a cipher position is checked for symbol consistency (one symbol, one letter) and completed. Placements are combined greedily: keep a placement if it raises the completion J.
   - **Expectation, stated in advance.** The oracle bound in §3.6 caps this route at 0.49–0.70 on B3-shaped name lists (mean 0.61), and that is with every one of 16–18 placements right. One long crib alone gives ~0.3.
   - Power is about the statistic S, not about 80% of letters. So the question was whether 0.5–0.7-accurate completions still clear the null threshold.
   - **F0 answered it: they do not.** 1 of 6 oracle completions clears M8.9's frozen cribs|B3 threshold (§3.7). The crib route cannot reach 50% power even with perfect placement, so the ~2–3 days of dragging (F1) should not be spent.
   - **Cost had it passed.** About 600 positions × a cheap completion (~2–4 s at 2 threads) per crib per cipher. On the GPU, the completion batch is the throughput-bound case where M8.15 measured ~36×, but **only after the keyless annealer passes GPU parity** (it failed in M8.15; the likely cause, the quantized LM, has to be tested first).
2. **External controls before any internal claim.** Run the anchor-and-complete solver on Jarlve's "Beale 3 emulation 1 (names)" (621/263) and glurk's unsolved "Beale 3 emulation challenge" (618/258) from the AZdecrypt repository. Fetch them only after a download approval, per the ground rules. Solving glurk's challenge would be the first documented solve in this regime and a strong external check.
3. **Remaining long shot (no evidence at ≥ 0.4).**
   - A learned per-symbol letter proposal: a network trained on synthetic B3-shaped book ciphers to output symbol → letter posteriors (Kambhatla et al. 2023 style), used to sample anchor sets.
   - Its precision on the top 10% of symbols must exceed ~95% for anchor sampling to work: at the measured 14–54% (restart consensus), P(26 anchors all right) is negligible.
   - No literature supports this at ≥ 0.4.

### 4.3 Gates (in order; each frozen before the next runs)

- **F0. Oracle power (decides whether an anchor source is worth testing).** Complete from the source's anchors placed *correctly* on ≥ 6 controls, and compute S against the frozen null threshold. Continue only if ≥ 50% clear it.
  - **Done here for cribs: failed** (1/6, §3.7). Random exactly correct anchors pass F0 only at about 30% of symbols (5/6), not at 10% (1/6).
- **F1. Feasibility, synthetic only (decides whether to build at all).** The text below is written for cribs, the source that was considered; for any future source, replace "crib dragging" with that source.
  - **F1 itself.** On 20 B3-shaped `names_cribs` controls (name lists that contain the cribs, as in M8.9), anchor-and-complete with crib dragging (no oracle positions) must reach **≥ 50% control power** at a threshold set from dragged nulls (shuffled B3-shaped name-list ciphers, the same crib list). Mean accuracy is reported. The task's ≥ 0.8-letters target is out of reach for this route, by the oracle bound.
  - Report the same solver on 10 prose controls (no cribs apply), to show what a prose B3 would get.
  - Dragging needs a decoy check: run the same 20 crib lists on 10 `names` controls that do *not* contain the cribs. A placement that "wins" there measures how often dragging fabricates anchors.
  - If F1 fails, stop: report key-free B3 as "too weak to decide" (unchanged) and close M8.23 with the curve in §3.
- **G1. B2 without its key**, as M8.9 gate 1: ≥ 90% at 763 numbers. Also report 618 and **314 numbers** (ratio 0.45, B3's shape; M8.9: 0.115). B2 is prose and has no crib justified without its plaintext, so the crib solver cannot be gated on B2[:314]. Report B2[:314] as the real-data check of the no-crib path, and do not let it decide the crib path.
- **G2. B3-shaped synthetic curve.**
  - 618 numbers × ratio 0.43, 20 prose + 20 name lists, plus the M8.9 curve cells at 300–800 × 0.30–0.68 for comparison.
  - **Controls must match B3's key-side clustering:** B3 has 168 gap-1 pairs, the M8.9 controls only 56–83. Add an encoder variant that re-uses nearby key positions (fitted so the gap-1 count is 168 ± 10). ADJ carries more information there, so power can differ.
- **G3. Nulls.**
  - 30 order-shuffled B3s and 30 fabrication-model B3s (`keyless_b3.fabricated`, IS-ABC at ε = 2.5), per configuration (base; + cribs).
  - The crib configuration's nulls must run the same dragging over the same crib list, so that the multiplicity of placements is inside the null.
- **G4. Power.** Control power = the share of G2 controls whose statistic exceeds the frozen threshold. **Score B3 only if power ≥ 50% in the class tested** (prose or names), ideally ≥ 80% (then a miss closes the family under acceptance-rule §C).
- **A2/A3** as in M8.9 for any pass: independently solved halves agree (z ≥ 3 against shuffled halves); word coverage beats 20 null decodes; a blind line-up.

### 4.4 Pre-registration checklist (frozen in `data/derived/keyless_next/` and copied into the report before B3 is scored)

- [ ] Solver code hash and full configuration (anchor source, crib list, completion schedule, restarts, seeds).
- [ ] Crib and gazetteer lists, frozen from period sources and B2's description only, never from B3 decodes.
- [ ] Statistic: S = order-7 log-likelihood per letter of the best completion (M8.9's `lm7_per_letter`), or the completion J if the dragging changes the comparison; one statistic, named in advance.
- [ ] Number of tests and family-wise α = 0.01 (Bonferroni over configurations), with z*.
- [ ] Threshold rule: the max over the nulls of (mean + z*·sd) and of every null run, as in `keyless_b3.freeze_thresholds`.
- [ ] Null definitions (shuffled B3, fabrication-model B3), counts, and the backend (CPU or GPU, never mixed within a family).
- [ ] Control definitions: generator, B3-matched clustering variant, counts, plaintext classes; the power threshold for scoring (≥ 50%).
- [ ] Gate results G1, G2, G3, G4 recorded with dates before the target phase; the code refuses targets until `thresholds.json` exists (as M8.9).
- [ ] A2/A3 procedure for a pass, and the ledger row (family, threshold, power) written before scoring.

### 4.5 Compute estimate

- **F0:** about 10 min for 6–20 oracle completions against existing frozen thresholds (done here for cribs); about 1 h if a new configuration needs its own 30 + 30 nulls.
- **F1 (CPU, 2 processes × 2 threads).**
  - Per control and per crib: 600 placements × ~3 s ≈ 30 min. With 4 core cribs and greedy combination, ~2–3 h per control.
  - 20 controls ≈ 2–3 days. **Halve this by testing on 6 controls first** (~12 h) and stopping if the mean is < 0.3.
- **F1 on the GPU** (after a parity re-test of the keyless annealer, with an unquantized or 0.02-nat order-7 table): a few hours for all 20, if the ~36× throughput of M8.15's batched annealer carries over.
- **G1–G4** if F1 passes: about 200 solves × the F1 per-solve cost (≈ 4–10 days CPU; ≈ 1 day GPU), dominated by the nulls with dragging.

### 4.6 Go/no-go criterion (for the next stage)

- **Build and run G1–G4 only if F0 and F1 pass** for some anchor source (oracle completions clear the threshold; non-oracle control power ≥ 50%). **No anchor source passes today:** cribs fail F0, and restart consensus, partial-key and frequent-symbol searches give anchors at 0–54% precision against the ~100% needed.
- **Score B3 only if G4 power ≥ 50%**, and say "closed" only at ≥ 80%.
- **Otherwise the M8.9/H171 verdict stands:** key-free solving cannot test B3, and we now know why. The planted key's basin is narrower than any partial key the search can reach without exact anchors.

## 5. What the prototypes mean for the B3 verdict

- Nothing here changes a ledger row: B3 was not scored.
- The diagnostics turn M8.9's "the limit is the search" into a measured mechanism: B3-shaped ciphers become solvable once 10–30% of symbols are pinned correctly, and not before.
- For the published text: the key-free test of B3 stays **too weak to decide**. The literature agrees: no documented solve exists at this shape, and a B3 emulation built by the AZdecrypt community is still filed as unsolved.

## 6. Files

- **Code.**
  - `beale/keyless_next_proto.py`: kernels with clamping, heat-bath moves and replica exchange; the diagnostics (melt, basin, seed, seed2, consensus, small, crib); and prototypes P1–P3 (`pt`, `floor5`, `lns`, `base`).
  - `beale/keyless_next_wild.py`: P4 and P4b.
  - `beale/keyless_next_f0.py`: the F0 power check (reads M8.9's frozen thresholds; never B3).
  - `beale/keyless_next_report.py`: the tables in this report.
  - `beale/keyless_next_run.sh`: the runner.
- **Data** (`data/derived/keyless_next/`):
  - `{melt,basin,seed,seed2,consensus,small,crib,freqsub,f0}.jsonl`;
  - `solver_{base,floor5,lns,pt}.jsonl`;
  - `wild_pilot.json`, `summary.json`, `encoder_cache.json` (153/0.41 and 300/0.43 encoders only), `logs/`.
  - Every record carries its seed or job id and its wall time.
- **Literature** (`research_notes/keyless_next/`, open-access PDFs):
  - Oranchak, Blake & Van Eycke 2024 (Z340);
  - Nuhn, Schamper & Ney 2013 and 2014;
  - Kambhatla et al. 2018; Kambhatla, Born & Sarkar 2023; Aldarrab & May 2021;
  - Ravi & Knight 2011; Berg-Kirkpatrick & Klein 2013; Corlett & Penn 2010;
  - Kopal 2019; Lasry 2018 (thesis); Lasry & Bonavoglia 2022;
  - Chen & Rosenthal 2012; Chu, Valenti & Knight 2020.

## Notes (course corrections)

- **Partial-key objective (P4).** The first version, with a plain back-off rest cost, was not identifiable: gibberish partial maps outscored the planted map by ~400 nats. A short-context penalty fixed that, but not precision. It was stopped at a one-cipher pilot (`wild_pilot.json`) rather than run on all controls.
- **Replica-exchange ladder.** It was widened from 0.15–1.5 to 0.2–3.0 before any PT run, after the melt test showed random starts stay frozen at T ≤ 1.
- **LNS.** Rewritten before running so that the restarts share each ruin window and run in parallel. No results came from the first version.
- **Two B3 emulation ciphers** were found in the AZdecrypt repository by the literature search; they were read, not saved, and are proposed as external controls subject to the download-approval rule.
- **The M8.9 GPU annealer was not used**, because of its failed parity gate.
- **F0 was added late.** The crib oracle (§3.6) showed accuracies of 0.49–0.70, so whether those clear the threshold became the deciding question. F0 reads M8.9's frozen thresholds (`thresholds.json`, built from shuffled and fabricated B3 nulls before B3 was scored); it does not load or score B3.
- **Task's ≥ 80% letters target vs power.** The design keeps both: 80% of letters is what makes a decode readable (A3), while the acceptance rule's power is the share of controls clearing the S threshold. §3.7 shows the two coincide closely for name lists (a completion needs about 80% to clear).
