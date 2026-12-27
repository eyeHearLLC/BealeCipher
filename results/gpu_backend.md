Status: done (2026-12-05). Scan kernels **parity-gated** (bit-identical to numba; 82× / 139×). Stream cache **building** (claim-mode workers). Multi-section annealer: controls at parity, nulls ~0.01 lower, so one backend per test (~36×). Keyless annealer **fails parity** (accuracy −0.11, p = 0.011), so keyless_b3 stays on the CPU. H171 run on the GPU: B3 **not significant**, and power 0 / 12 at B3's shape (§7). Recommendation in §6.

# M8.15 GPU backend (Apple MLX on the M1 Max GPU)

**What it is.** Metal kernels, run through MLX 0.32.5, for the computations that hold the CPU:
- sliding-start scoring of every start of every book (quadgram and alphabet-walk statistics);
- batched simulated annealing (closure_extra's multi-section alphabetical keys; keyless_b3's homophonic solver);
- a cache of per-book token streams, so that a corpus pass no longer re-reads and re-tokenizes 70k books.

**Modules** (all new; no existing module was changed):

| File | What it does |
|---|---|
| `beale/gpu_scan.py` | quad and alpha kernels, batching many books per GPU call, statistics identical to the CPU code; the parity gate and speed test |
| `beale/gpu_streams.py` | the stream cache `data/derived/gpu_streams/` (build, mirror books, extra variants, verify) |
| `beale/gpu_pass.py` | corpus passes over the cache: the `Pass` API, end-to-end check, numeral rescan, H231, drift-refine K = 0 |
| `beale/gpu_anneal.py` | the two annealing kernels, `solve_ms_batch`, `solve_kl`, parity runs |

Outputs and logs: `data/derived/gpu_backend/` (parity.json, speed_scan.json, pass_check.json, numeral_check.json, ms_parity.json, kl_parity.json, kl_replicates.json, refine_k300_check.json).

**Operational facts**
- **Metal is invisible inside the Claude Code command sandbox.** Every GPU job must be launched outside it (`dangerouslyDisableSandbox`, or from a normal terminal).
- **macOS aborts Metal command buffers that run too long while the GPU is shared** ("Impacting Interactivity"). All kernels therefore run in short calls (scan batches ≤ 8.4 M positions; annealing in iteration segments with the chain state carried between calls). On an abort the call is repeated with a smaller batch or segment, from a host copy of the state, so results do not change.
- **CPU use.** A GPU pass uses about one CPU core (numpy statistics, I/O). Use `NUMBA_NUM_THREADS=1` or `2` for the CPU parts.

---

## 1. Parity gate (sliding-start scorer): passed

`.venv/bin/python -m beale.gpu_scan parity --n-books 200` → `data/derived/gpu_backend/parity.json`.

**Exactness by construction.**
- **quad:** P4 becomes int32 fixed point (scale 2²⁴), summed in int64 on the GPU. Every P4 entry is a float32 in [−9.4, −2.5], so the conversion is exact and the sums are exact. The per-start mean therefore equals numba's float64 value to the last bit (the division is done in float64 on the CPU).
- **alpha:** the GPU returns integer counts only (step counts for the true order and the 8 shuffled orders; the prose-mask numerators; bad-position counts). The float64 statistics are then formed by the same numpy expressions as `alpha_keysearch.scan`, so the result dicts are identical.
- **z, start, top 3:** the same code as `gutenberg_scan._stats`.

**Results** (200 local books: the 97 corpus texts plus 103 books of the first manu shard; 20.7 M words):

| Check | Comparisons | Max \|GPU − CPU\| per start | Mismatches (start or z to 3 d.p.) |
|---|---|---|---|
| quad, hyphens joined (B3, B1, B1_in_key, B1_part2) | 772 | 0.0 | 0 |
| quad, all, incl. hyphens split (B3, B1_part2) | 1,159 | 0.0 | 0 |
| alpha, whole result dict, both conventions | 1,000 | — | 0 (dicts equal) |
| letter streams, quad (B3, B1_part2) | 397 | 0.0 | 0 |

**Controls** (CPU = numba; identical on the GPU):

| Control | True start | CPU start, z | GPU start, z |
|---|---|---|---|
| DoI (Beale numbering) buried at word 50,001 of the Federalist, B2 | 50,001 | 50,001, 13.568 | 50,001, 13.568 |
| same, in *Moby-Dick* | 50,001 | 50,001, 13.071 | 50,001, 13.071 |
| hyphen control: 618-letter message keyed to *Moby-Dick* at word 60,000, hyphenated = 2; scanned that way | 60,001 | 60,001, 17.891 | 60,001, 17.891 |
| same key, scanned with hyphenated = 1 word | — | 27,048 (noise), 4.189 | 27,048, 4.189 |

- **Note on 14.1 / 13.5.** The M6 report's DoI-control figures (z 14.1 / 13.5) could not be reproduced by the current code from either the local or the Hugging Face copies of the hosts. `m6_keysearch.calibrate` itself gives 13.568 (`results/M6_calibration.json` as regenerated 2026-12-09; the first file, written under tokenizer v1, had 13.567), as above. The 17.8 / 4.3 hyphen figures came from an encoding whose random draw is not recorded; this reconstruction (seed 17) gives 17.9 / 4.2. In every case the GPU equals the CPU exactly, which is what the gate tests.

**End-to-end check (cache + GPU vs the real scan).** `beale.gpu_pass check`: for 2,956 books (4 shards), the cached streams scored on the GPU reproduce the main word scan's recorded results (`data/derived/gutenberg_scan/results.jsonl`, read only) for every statistic: quad, alpha, quad_hs and alpha_hs, every target, start and z to 3 decimals. **0 mismatches.**

**Numeral rescan check.** `beale.gpu_pass numeral --compare`: the GPU numeral pass reproduces the CPU rescan's records (`data/derived/numeral_scan/results.jsonl`, read only), including status (ok / sparse / too_short), word and numeral counts, and every start and z. **7,580 books (every cached book the CPU rescan had recorded), 0 mismatches** (`numeral_check.json`).
- **The GPU numeral pass has run on the 41 cached shards:** 16,009 records for 16,000 books the CPU rescan had not reached, in `passes/numeral/results.jsonl`.
  - 9 ids occur twice because one book is cached in two shards. Deduplicate by id when merging.
  - The pass was started before the completion tokens existed. Three of its shards (2,144 books) were therefore re-scored with the tokened kernels: 0 mismatches (`numeral_pass_tokcheck.json`).

**Drift refinement on cached streams.** `beale.gpu_pass refine-k0 --k 300` vs `results/drift_refine_candidates_english.json`: for the 99 candidates whose books are cached so far, gain, z_ref and slips are identical (0 mismatches).

## 2. Speed

**Scan kernels** (`beale.gpu_scan speed`, 97 local books, 14.5 M words). The machine was fully loaded (10 cores at 100%, load average > 300), and numba had `NUMBA_NUM_THREADS=2`, as every side job does.

| Kernel | GPU starts/s | numba starts/s (2 threads) | Speed-up |
|---|---|---|---|
| quad (one target) | 28.5 M | 0.35 M | **82×** |
| alpha (one target: 9 orders, prose mask) | 13.1 M | 0.094 M | **139×** |

- **A full `score_body`** (4 + 2 quad targets, 3 + 2 alpha targets) runs at about 65 s per 740-book shard (50 M words) when the GPU is not shared. The whole local corpus (161 shards) would take about 3 h, once its streams are cached.

**Tokenizing is now the bottleneck.** It costs about 0.46 s per book for all six cached variants (CPU Python regexes):

| Pass | Old cost per book (CPU) | With the cache |
|---|---|---|
| word scan, numeral rescan | tokenize 0.2–0.4 s + scan | GPU scan only |
| H231 (`reading_rules.numeric_worker`) | numeral tokenizing 0.17 s + alignment 0.017 s + H235 0.005 s | alignment only (CPU numba, from cached numeral values) |
| drift-refine | load + tokenize ~0.23 s per candidate; refine 0.007 s | refine only |

**Annealing kernels**

| Kernel | GPU throughput | CPU (as the running jobs use it) | Speed-up |
|---|---|---|---|
| multi-section (closure_extra), S = 2, 720 problems × 8 chains | 5,760 chains × 600 k moves in 80 s | 2.5 s per problem on 2 threads | ~22× vs the job's 2 threads (~4× vs all 10 cores); a 60-null cell takes 7–35 s instead of 170–740 s |
| keyless (keyless_b3), order-4 moves, 4,096 chains | 25 M moves/s | ~0.09 M moves/s per thread | ~280 threads' worth |
| keyless, order-7 moves (2.1 GB LM tables on the GPU), 4,096 chains | 7.9 M moves/s | (DRAM-bound on CPU as well) | ~90 threads' worth |

- **The GPU annealers pay off only with many chains.** One keyless chain on the GPU is slower than on a CPU core: a single solve of 8 restarts is latency-bound, about 45 s for 300 k moves. Throughput saturates from about 1,000 chains. The win is therefore:
  - many nulls, controls and restarts per call;
  - far more restarts per cipher: the keyless report says the obstacle at B3's ratio is search, not information.

## 3. The stream cache (`data/derived/gpu_streams/`)

- **Contents.** One directory per parquet shard: `index.json` plus one `.npy` per variant. Books are keyed by source, raw id and tokenizer version. Only the copy the main word scan used is cached (69,637 books, from `gutenberg_scan/results.jsonl`).

| Variant | Content | Produced by |
|---|---|---|
| `w` / `wh` | word initials, hyphenated word = 1 / 2 words (tokenizer v3) | `m6_keysearch.word_initials` |
| `n` / `nh` | numeral-tokenizer initials, hyphens joined / split, plus the numeral-density fields | `reading_rules.numeral_initials`, `numeral_density` |
| `L` | letter stream | `letter_scan.letter_stream` |
| `nv` | numeral values (H231) | `reading_rules.numeral_values` |

- **Identical by construction.** The streams come from the scan modules' own functions on the same preprocessing. `gpu_streams verify` re-tokenizes a sample, and the end-to-end checks above confirm it.
- **Build.** Shell-launched workers at `nice 10`, each started with `nohup nice -n 10 .venv/bin/python -m beale.gpu_streams build --claim &`.
  - **Workers can be added or stopped at any time.** Each claims shards atomically (`data/derived/gpu_streams/claims/`); a claim whose process has died is taken over.
  - **Resumable per shard.** `touch data/derived/gpu_streams/STOP` stops every worker; delete the file before restarting.
  - **Two workers are running**, the limit while the other jobs hold the CPU.
  - **Progress at writing (5 Dec ~03:00):** 53 / 161 shards (38,161 books with the duplicated copies). About 41 GB in all.
  - **Rate:** under the current load each niced worker gets about 30% of a core, so the remaining time with two workers is about 14 h (to about 5 Dec 17:00). Each extra worker on a free core cuts that roughly in proportion; a worker on an idle core does a 740-book shard in about 5.5 min.
- **Mirror books (M8.17).** `gpu_streams build-mirror` caches `data/raw/gutenberg_mirror/<id>.txt` as source `mirror`, in shards of 1,000 ids. It uses only files untouched for 10 minutes, and rebuilds a shard when new files of its id range have landed. Run it again after the fetch finishes: 9,609 of 10,229 mirror files had landed at writing.
- **New streams.** `gpu_streams add-variant --name X --builder module:function [--worker k --nworkers n]` adds any stream built from the source text to every shard. Cost: about 0.1 s per book, mostly reading parquet.

## 4. Batched annealing: statistical parity

Every reported score is recomputed on the CPU in float64 by the CPU module's own scoring functions, from the map (or cuts) the GPU chain returns. The GPU random streams (xorshift64*, splitmix64-scrambled seeds) differ from numba's Mersenne Twister, so parity is distributional.

### closure_extra multi-section keys (`gpu_anneal.solve_ms_batch`)

- **The kernel.** One 32-lane SIMD group per chain. The 615 quadgrams of each score are split across the lanes. Letter frequencies come from prefix counts over the cut intervals. The decode table, boundaries and cuts live in threadgroup memory.
- **Same everything except the random stream:** the same move set, schedule (t0 = 0.01, linear to 1e-4), restarts (half from the grid starts, half random) and iterations (300 k × S per chain) as `closure_extra.solve_ms`.
- **The comparison:** the identical 720 shuffled null ciphers, and the 93 recorded positive controls with their 4 shuffles each, from `data/derived/closure_extra/alpha_{null,ctrl}.jsonl` (read only).

**Result: parity on the positive controls. The nulls run slightly weaker (by 0.00–0.04 per letter), significant in 2 of 12 cells.** From `ms_parity.json`, second run with completion tokens (below). Each null cell has 60 identical shuffled ciphers, the same start seeds, one CPU and one GPU solve each:

| Null cell | S = 2: CPU / GPU mean, paired diff (sign-flip p) | S = 3 | S = 4 |
|---|---|---|---|
| B3 | −6.029 / −6.053, −0.024 (0.058) | −5.853 / −5.858, −0.005 (0.64) | −5.767 / −5.773, −0.006 (0.56) |
| B1 part 2 | −5.892 / −5.918, −0.026 (0.36) | −5.676 / −5.652, +0.025 (0.18) | −5.468 / −5.478, −0.010 (0.50) |
| B1 | −6.001 / −6.044, −0.042 (**0.013**) | −5.785 / −5.785, 0.000 (0.99) | −5.639 / −5.654, −0.015 (0.23) |
| B2 | −6.077 / −6.076, 0.000 (0.96) | −6.003 / −6.007, −0.005 (0.59) | −5.934 / −5.952, −0.019 (**0.032**) |

- **Positive controls** (204 recorded controls, every S_fit; identical control ciphers):
  - mean accuracy: CPU 0.872, GPU 0.867;
  - solved at ≥ 0.9: CPU 118, GPU 114;
  - paired score p = 0.36, accuracy p = 0.35.
- **Time:** 640 s on the GPU for what took the CPU job 6.4 h of thread time (~36×, while sharing the GPU).
- **Reading.** Nine of the 12 null cells are lower on the GPU, by ~0.2 null SD at most. The two random streams differ, so a small shift in the best-of-8 maxima is plausible. A GPU null therefore gives a slightly **lower** threshold than a CPU null. Mixing GPU nulls with CPU-solved targets would be anti-conservative. Keep nulls and targets on one backend, or give the GPU 2× the chains (`chain_mult=2`) when it must be compared with CPU nulls.
- **Silent aborts (found and fixed during this run).**
  - The first run with the new seeding (`ms_parity_newseeding_untokened.*`) failed badly in one cell: B2 S = 4 gave GPU −6.52 vs CPU −5.93 (KS d 0.97), and some GPU scores were NaN.
  - The GPU was heavily shared at the time (H171, the numeral pass, M8.17's GPU workers). macOS had aborted command buffers **without raising**, leaving some chains' state unwritten.
  - **Fix:** every GPU call of both annealers and both scan kernels now writes a per-call token for every chain or thread, and the host checks it. A call with any missing token, or a non-finite score, is repeated from the host snapshot.
  - **Effect:** the second run caught 4 silent and 5 raised aborts, and the B2 S = 4 cell went from −6.52 to −5.952.
  - **Re-verification:** one shard re-scored with the tokened scan kernels matches the main word scan exactly (741 / 741).

### keyless_b3 (`gpu_anneal.solve_kl`)

- **What is ported:** staged annealing with the order-4 to order-7 mixtures (order 7 with order-6 back-off), CRP, ADJ, LM-sampled block moves, screened restarts and the greedy polish.
- **Not ported:** the gazetteer / crib bonus; `solve_kl` refuses those configurations.
- **Objective check:** the kernel's internal J for a chain's best map equals keyless_b3's float64 J to within 0.01 nat (−3146.7 vs −3146.716).
- **The comparison:** the same synthetic ciphers, configurations and random initial maps as the CPU tune runs (`data/derived/keyless_b3/runs/tune.w*.jsonl`, read only).

**Result: not at parity. The GPU keyless solver is weaker in letter accuracy.** Each pair below is one tune cipher, solved by the CPU run and once by the GPU, with the same configuration and restart count (`kl_parity.json`, `kl_parity_ref.log`).

| Tag (12 ciphers each) | CPU mean acc | GPU mean acc | Mean J diff (GPU − CPU, nats) | Sign-flip p (acc / J) | Search reaches truth's J (CPU / GPU) | Wall time (CPU, as run / GPU) |
|---|---|---|---|---|---|---|
| ref (order 7 + block moves) | 0.498 | 0.389 | −41.9 | 0.19 / 0.34 | 3 / 3 | 898 s / 642 s |
| blocks | 0.517 | 0.430 | −49.1 | 0.086 / 0.38 | 4 / 3 | 3,318 s / 6,518 s |
| screen32 | 0.539 | 0.410 | −41.1 | 0.12 / 0.57 | 3 / 3 | 1,288 s / 668 s |
| **blocks + screen32 pooled (24)** | | | −45.1 (12 of 24 below) | **0.011** / 0.21 | 7 / 6 | |

- **Accuracy.** The GPU is lower on every tag, by 9–13 points. The pooled pairs are significant: 16 below, 7 above, p = 0.011.
- **Objective.** J is lower on average but not significantly: half the pairs are below.
- **Likely cause.** The kernel climbs a quantized LM (levels of 0.08 nat, needed to fit the order-7 tables in GPU memory). That objective has slightly different optima, reachable at the same J but further from the truth. This is a hypothesis, not tested.
- **Speed.** At these problem counts (12 ciphers × 8 restarts) the GPU is latency-bound and shared with H171 training and other GPU jobs. It is therefore no faster than the CPU run; on blocks it was 2× slower. The throughput gain in §2 needs ≥ 1,000 chains per call.
- **Replication check (ref, 8 GPU runs per cipher; the CPU score's rank among them):** 96 GPU runs (12 ciphers × 8 fresh seeds):
  - mean accuracy: GPU 0.387 vs CPU 0.498;
  - search success: GPU 0.20 vs CPU 0.25;
  - solved at ≥ 0.9: GPU 0.26 vs CPU 0.33;
  - the CPU score's rank among the 8 GPU runs: mean 0.62 (0.5 under parity), KS p = 0.27.

  The same direction as the paired runs. A rerun of ref with completion tokens had 0 aborts and reproduced the paired result exactly, so the gap is not caused by aborted GPU calls.

**Verdict: keyless_b3 stays on the CPU.** The GPU solver must not replace the CPU solver for any frozen M8.9 phase, nor be mixed with it inside one test family. It is usable only for exploratory searches that report their own GPU nulls and controls.

## 5. How to run a corpus pass on the GPU

Run every command from the repo root, **outside the Claude Code sandbox**.

```bash
# 1. the stream cache (once; resumable; <= 2 workers while other jobs run)
nice -n 10 .venv/bin/python -m beale.gpu_streams build --worker 0 --nworkers 2   # and --worker 1
nice -n 10 .venv/bin/python -m beale.gpu_streams build-mirror                    # M8.17 mirror books
.venv/bin/python -m beale.gpu_streams status

# 2. a pass over every cached book
.venv/bin/python -m beale.gpu_pass scan NAME --variant wh --stat quad --targets B3,B1_part2 [--addressing relative]
#    -> data/derived/gpu_backend/passes/NAME/{results,hits}.jsonl, meta.json, shards_done.txt (resumable)

# ready-made passes
.venv/bin/python -m beale.gpu_pass numeral            # numeral-tokenizer rescan, only ids the CPU rescan lacks
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.gpu_pass h231     # H231 alignments from cached numeral values (CPU)
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.gpu_pass refine-k0 \
    --snapshot data/derived/scan_final/results_english_baseline.jsonl \
    --out results/drift_refine_candidates_english_k0.json        # drift-refine K = 0 on cached streams
```

**The `Pass` API (for M8.17).** A pass is (stream, targets, scoring), run in batch over the cache:

```python
import numpy as np
from beale.gpu_pass import Pass, run_pass, score_streams
run_pass(Pass(name="b3_segments", stream="wh", targets={"B3_a": B3[:309], "B3_b": B3[309:]}))
run_pass(Pass(name="backwards", stream="w", targets={"B3": B3},
              transform=lambda W: np.ascontiguousarray(W[::-1])))        # count backwards
run_pass(Pass(name="german", stream="w", targets={"B3": B3}, table=german_p4))  # any 26^4 log-prob table
run_pass(Pass(name="relative", stream="w", targets={"B3": B3}, addressing="relative"))  # H232 b
run_pass(Pass(name="w2", stream="w2", targets={"B3": B3}))     # after gpu_streams add-variant --name w2 ...
```

| Field | Values |
|---|---|
| `stream` | `w`, `wh`, `n`, `nh`, `L`, or any variant added with `gpu_streams add-variant` |
| `transform` | a run-time stream → stream function |
| `targets` | any set of ciphers or cipher segments |
| `stat` | `quad`, or `alpha` (plain addressing only) |
| `addressing` | `plain`, `relative` (offsets cumsum(c) − 1), or a function cipher → offsets ≥ 0 |
| `table` | any 26⁴ log-probability table (int32 fixed point, \|x\| < 127) |
| `z_hit` | the hit threshold (default 7) |

`score_streams(p, streams)` scores in-memory streams without the cache, which suits controls.

**Notes for pass owners**
- **Hits.** Pass records hold the statistics only. Hit records with decode and key text come from the source text on the CPU: for word passes with `gutenberg_scan.find_hits` / `letter_scan.find_letter_hits`. The numeral pass does this itself, by re-running `score_body_numeral` on books with a z ≥ 7.
- **Relative addressing needs long books.** B3 spans 95,368 words and B1 part 2 89,511, so only about a quarter of the books qualify (184 of 741 in one shard). M8.14 / M8.17 still needs its own control.
- **New streams cost CPU once.** Each new stream variant costs about 0.1 s per book of CPU to build, roughly 3.4 core-hours for the corpus. Build them with ≤ 2 workers.

## 6. Recommendation (sent to the coordinator; no running job was switched)

The rule throughout: **a statistic and its nulls and controls must come from the same backend.** The scan kernels are bit-identical, so for scans this is automatic. For the annealers it is not: they agree only in distribution, and the keyless one does not even do that.

| Work | Recommendation | Why |
|---|---|---|
| **Numeral rescan** (M8.4b; CPU, 13.9k of 69.6k books, ETA ~5 Dec 21:30) | Finish it from the cache: `gpu_pass numeral` scores every cached book the CPU rescan lacks, at ~65 s per shard, and writes `passes/numeral/results.jsonl` in the workers' record format. When the cache covers the rest, stop the two CPU rescan workers, merge the two files (ids are disjoint), and give the freed cores to more `gpu_streams build --claim` workers. | Bit-identical (7,580 books, 0 mismatches). The CPU cost then becomes the one-off tokenizing the cache does anyway. |
| **H231** (numeric sources) | `gpu_pass h231` from the cached `nv` streams, CPU numba, ~20 min for the corpus once cached. | Tokenizing was 90% of H231's cost. |
| **H235** (item numbers) | Stays on the CPU, as designed. | It needs text lines, not streams, and is cheap. |
| **H232b / M8.14** (relative addressing, now in M8.17) | `Pass(addressing="relative")` on the GPU. It needs its own positive control (a relative-addressed key buried in a long book). | Only books longer than 95k words (B3) or 90k (B1 part 2) qualify: about a quarter. |
| **Drift-refine K = 0** (M8.2) | `gpu_pass refine-k0` on cached streams: ~1 CPU-hour instead of ~8.5 h of loading and tokenizing. | Same refine code; 99 / 99 K = 300 candidates identical. |
| **closure_extra nulls** (multi-section) | Nearly finished on the CPU: let it finish there. Use `solve_ms_batch` only for new extensions (S = 5, more nulls, more restarts), with nulls and real ciphers on the same backend. | Controls at parity; GPU nulls run ~0.01 per letter lower (§4), so never mix backends within one test. About 22–36× the job's 2 threads. |
| **keyless_b3 (M8.9)** | Keep every frozen phase on the CPU. | The GPU solver is weaker in accuracy (pooled p = 0.011). |
| **H171** | Ran on the GPU here (training on the GPU; n-gram stage on the CPU with M8.9's code; neural refinement on the GPU); results in §7. `keyless_b3_finish.sh` would run H171 again on the CPU after the targets: a duplicate, the coordinator's call. | Training took 53 min on the GPU. The CPU refinement design was the slow part. |
| **Stream cache** | Keep the claim-mode workers running, adding one per free core. Run `build-mirror` once the M8.17 fetch is complete. | Every later corpus pass reads it. |

## 7. H171 on the GPU (neural character LM as the scorer; for M8.9)

Run here at the coordinator's request, with M8.9's code (`beale/keyless_neural.py`: model, data, solver, job lists, threshold rule) and gates. The GPU did:
- the training (`gpu_neural train`: same initialization, data windows, Adam and schedule; the first 300 steps' loss matches the CPU code to within 0.0015 bits);
- the neural refinement (all chains' 26-candidate forwards batched into one GPU call per step).

The n-gram stage is M8.9's frozen CPU solver (screen32). Every reported score comes from the CPU forward of the same weights. Nothing was written under `data/derived/keyless_b3/`. Outputs are in `data/derived/gpu_backend/h171/` (`nplm.npz`, `heldout_xent.json`, `runs/*.jsonl`, `thresholds.json`, logs).

**Model.**
- 100,000 steps × 1,024 windows took 53 min on the GPU; the M8.9 design budgeted ~12 h of CPU.
- Held-out: **2.485 bits per letter** (311 held-out books, 1.17 M letters). The n-gram orders on the same letters: order 5 2.489, order 6 2.242, order 7 2.095.
- So this small NPLM is about as good as a 5-gram and **worse than the order-7 model the n-gram solver already uses**.
- The CPU and GPU forwards agree to 1e-6 per letter.

**Gates and nulls**

| Phase | Jobs | Result |
|---|---|---|
| n_b2 (gate 1: ≥ 90% at 763) | 3 | **passed**: 763 → 0.976 (n-gram stage 0.984); 618 → 0.979 (0.974); 314 → 0.143 (0.038) |
| n_ident (does J_N rank the truth above the decodes?) | 4 prose ciphers, B3-shaped | **yes**: truth −1.49 to −1.76 per letter vs found −1.85 to −2.03; accuracy 0.16–0.56, refinement adds 0–3 points over the n-gram stage |
| n_null (10 shuffled B3 + 10 fabricated B3) | 20 | shuffled mean −2.062 (sd 0.023, max −2.032); fabricated mean −2.143 (sd 0.094, max −2.020) |
| frozen threshold (M8.9's rule: max over nulls of mean + 2.326 sd and of every null; α = 0.01, one test) | | **−1.924 per letter**, frozen 2026-12-05 02:37, before B3 was scored |
| n_power (12 B3-shaped controls) | 12 | **power 0 / 12** (prose 0 / 6, name lists 0 / 6): controls score −1.98 to −2.11 per letter (accuracy 0.02–0.25), all below the threshold. `h171/power.json` |
| n_curve (3 × 3 solvability curve) | 18 | solvable only at a low symbol ratio. Ratio 0.30: accuracy 0.95–0.97 at 314 and 618 numbers, 0.61 / 0.96 at 800. Ratio 0.43 (B3's): 0.04–0.20 at every length. Ratio 0.68: 0.04–0.10. Same shape as M8.9's n-gram curve; the neural refinement changes accuracy by at most a few points |
| **n_target: B3** | 1 | **−2.078 per letter: not significant.** Below the threshold, and below the shuffled-null mean. Decode starts "vetsosaceismydaintrudeheraddandsour…", word coverage 0.69 |

**Run notes**
- n_curve and n_power crashed on a GPU watchdog abort in the first chain run, before writing any result. The thresholds were frozen from the complete nulls by M8.9's rule (the rule uses only the nulls), and B3 was scored. The two phases were then rerun with a retrying forward pass. Their power is reported against the threshold already frozen, which was not changed.
- **Reading.** H171 does not read B3, and **the test has no power at B3's shape**: no B3-shaped English control clears the threshold either. B3's non-result is therefore uninformative, the same as M8.9's n-gram finding. The neural scorer clearly prefers true plaintexts (n_ident), so the obstacle is the search, as in M8.9's n-gram results: on B3-shaped ciphers the refinement starts from the n-gram restarts and gains only a few points.
- **Duplicate on the CPU.** `keyless_b3_finish.sh` would run H171 again on the CPU after the targets. That would be a duplicate; whether to skip it is the coordinator's call. This session did not touch M8.9's files.
