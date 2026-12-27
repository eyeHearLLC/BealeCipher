# Letter-count key search

Status (2026-12-05): **done, no key.** The full run covered 70,375 books and finished at 06:47 on 5 December. Code: `beale/letter_scan.py`. Calibration data: `results/letter_scan_calibration.json`. Outputs: `data/derived/letter_scan/`. Triage: `results/scan_triage.md` §4.

## Result

- **No letter-count key for B3 or B1 part 2 in the 70,375 scanned books** (about 2.2 × 10¹⁰ start letters per target; 8.3 billion letters in the final run after a restart).
- **2 hits (z ≥ 7.0), both B3 and both tagged artifacts:**
  - #23865, *Hen Hai*, a Chinese text with an HTML header: z 8.64, decode IoC 0.35;
  - #32938, *First Annual Report of the Bureau of Ethnology*, a table of page numbers: z 7.16, decode IoC 0.30 ("eeeoseneseee…").
- **Status: closed for carefully counted keys within the scanned books.** A key with no slips in its span is found 60/60 times at the exact letter, and one with a single slip 82% (B3) and 85% (B1 part 2) of the time. Power falls with more miscounting (see "Tolerance to miscounting"): 5–8 slips is too weak to decide.
- **Mirror-only and sedthh-only books.** The roughly 5,100 mirror-only ids were outside this run. Complete, length-verified copies of 3,843 of them, and of 6,290 sedthh-only books, were letter-scanned in M8.17 (`results/corpus_passes2.md`, H099/H100), also with no key.
- **The `--alpha` pass** (alphabet walk on the letter stream) was not run at full scale (ledger H083).

## What is searched

In the usual book cipher, number *n* is the first letter of word *n* of the key. This search covers the **letter-count variant**: number *n* is the *n*-th letter of the key text. Letters are a–z only, counted continuously; spaces, punctuation and digits are not counted.

- **Targets:**
  - B3 (618 numbers, max 975), so the key span is 975 letters;
  - B1's second part, B1[206:] (314 numbers, max 2,906).
- **Letter stream (`letter_stream`):**
  1. `strip_gutenberg`, then `clean_markup`, which removes page anchors such as `[Pg 12]`, `{12}` and `[iv]`, and the labels `[Footnote`, `[Illustration`, …. Both are the same functions the word scan uses.
  2. Accented letters are folded to their base letter (é → e, ſ → s).
  3. Ligatures are expanded: ﬁ → fi; æ and œ → ae and oe; ß → ss.
  4. Everything else is dropped, including Greek and Cyrillic. Unlike `_Fold` in the word scan, nothing outside a–z is kept as a placeholder.
  - Tokenizing problems such as hyphens and apostrophes do not affect a letter count, so there is no second, hyphen-split pass.
- **Score:** `m6_keysearch.slide_scores` (mean quadgram log-probability of the decode) at **every start letter** of every book. z = (best − mean) / sd over the starts (`gutenberg_scan._stats`).
- **Optional `--alpha`:** the alphabet-walk detector (`alpha_keysearch.alpha_scan`) on the same letter stream, using 1-million-letter segments.

## Calibration

### A correctly counted key is found at the exact start

Method:
- A letter-count key was buried in **real host books**: the key is a passage of the host, starting at a random letter.
- 6 hosts × 5 starts × 2 plaintexts gives 60 trials per target. The plaintexts were:
  - B2's plaintext (decoded with Beale's DoI);
  - prose passages of other English books.
- Each plaintext letter was encoded by drawing a number from the real cipher's own distribution (B3: median 94; B1 part 2: median 126) and using the nearest occurrence of that letter at or below the maximum.
- For each trial, ±100,000 letters around the key were scanned.

| Target | z at the true start, no errors (60 trials) | Found at the exact start |
|---|---|---|
| B3 | median **15.9** (range 14.3–17.4) | 60 / 60 |
| B1 part 2 | median **13.8** (range 12.6–14.9) | 60 / 60 |

As an end-to-end check, the same encoding was buried at letter 400,001 of *Moby-Dick* and the whole book (955,000 starts) was scanned. The result: z = 15.9 at that letter, and the hit record carries the exact decode and key text.

The two plaintexts give the same z (within 0.5).

### Noise and projected maximum

Method:
- The real B3 and B1 part 2 were scored against **382 real books** with no key buried: 252 from manu, 90 from pg-en and 40 from sedthh. 22 of them are not English.
- That is 1.25 × 10⁸ starts per target.
- The full run covers **70,375 books**: 38,022 from manu, a further 25,969 from pg-en and a further 6,384 from sedthh. At about 68,900 words per book × 4.50 letters per word, that is **≈ 2.2 × 10¹⁰ starts per target**, about 4.5 times the word scan's 4.8 × 10⁹.

| | B3 | B1 part 2 |
|---|---|---|
| Highest z in a book: median / 99th percentile / maximum (382 books, median 243,000 starts) | 4.33 / 5.09 / 5.19 | 4.41 / 5.33 / 5.75 |
| Share of starts with z > 5: observed / Gaussian | 6.4 × 10⁻⁸ / 2.9 × 10⁻⁷ | 1.2 × 10⁻⁷ / 2.9 × 10⁻⁷ |
| **Projected noise maximum over the whole run:** Gaussian tail fit / exponential tail fit | **6.18 / 6.42** | **6.30 / 6.62** |
| Expected noise exceedances of 6.5 in the whole run (Gaussian / exponential) | 0.10 / 0.64 | 0.24 / 1.8 |
| Expected noise exceedances of **7.0** in the whole run | 0.002 / 0.04 | 0.006 / 0.14 |

In running prose, the upper tail of the per-start z is **lighter than Gaussian**. The exponential fit is the conservative extrapolation.

Measuring z against the starts within ±20,000 letters of the best start, instead of the whole book, changes nothing: the median is 4.33 against 4.33. The 22 non-English books show no excess either; their highest z is 4.69 (B3) and 5.07 (B1 part 2).

### Hit threshold: **z ≥ 7.0** (`Z_HIT`)

This is 0.4–0.6 above the projected noise maximum. Running prose alone should produce at most about 0.2 hits, summed over both targets.

Artifacts can still exceed 7: indexes, tables and dictionaries are under-represented in a 382-book sample. The word scan's quadgram statistic reached 7.2 once in 17,600 books, against a projected maximum of about 5.8. Hits therefore carry the `gutenberg_scan.triage` tags (`decode_ioc`, `cap_density`, `index_like`, `likely_artifact`). Every book's z, start and top 3 are in `results.jsonl`, so a second look at 6.5–7.0 is possible afterwards.

### Tolerance to miscounting

Two error models were tested:
- **Drift:** at each key letter the encoder's count gains or loses one letter, with the probability given as a rate. Every later number is then off. An edition with an added or missing letter has the same effect.
- **Random replacement** of numbers.

Detected means z ≥ 7.0 with the best start within 20 letters of the true one.

| Errors (pooled) | B3: detected / median z | B1 part 2: detected / median z |
|---|---|---|
| no slips in the span | 100% / 15.9 | 100% / 13.8 |
| 1 slip | 82% / 13.2 | 85% / 13.2 |
| 2 slips | 75% / 12.3 | 67% / 11.2 |
| 3–4 slips | 64% / 8.0 | 64% / 8.5 |
| 5–8 slips | 40% / 4.6 | 47% / 6.2 |
| 9 or more slips | 20% / 2.5 | 12% / 2.4 |
| decoded letters ≥ 80% correct (all trials) | 100% | 94% (80–90% correct) |
| 70–80% correct | 68% | 27% |
| 60–70% correct | 7% | 0% |
| 10% / 20% / 30% / 40% of numbers replaced at random | 100% / 100% / 65% / 5% | 100% / 88% / 17% / 0% |

What decides it is the **fraction of decoded letters that are right**. Detection needs at least about 70% for B3 and at least about 80% for B1 part 2.

A single slip costs only the numbers above it. B3's numbers are concentrated low (median 94), so a slip late in the span is harmless and one early in the span is fatal. That is why "1 slip" is detected 82% of the time, not 100%.

By rate, B3 is found 95% of the time at ≤ 0.5 slips per 1,000 letters, 92% at 1, 65% at 2, 58% at 5 and 25% at 10. B1 part 2, with its 2,906-letter span, is found 88% at 0.25, 80% at 0.5, 72% at 1, 45% at 2 and 13% at 5 per 1,000.

### `--alpha` (alphabet-walk detector on letters)

**Control:** B1 part 1's DoI decode, which runs through the alphabet, was tiled to the target's length and buried as a letter-count cipher (6 trials per target).
- The detector found it at the exact start every time: z = 13.4–15.5 for B3 and 11.1–12.0 for B1 part 2.
- The quadgram score misses it (z ≤ 4.5).

**Noise (60 books):** median 4.84 / 4.90 and maximum 5.58 / 5.70 for B3 / B1 part 2. Its threshold is also 7.0.

In the word scan, alpha hits at 7–7.8 were mostly back-of-book indexes, so expect to triage some.

### Throughput and runtime

Throughput was measured with `NUMBA_NUM_THREADS=2` while the word scan was using all 10 cores. Over 30 books (10.0 million letters):

| | Measured at 2 threads | Projected at full threads (10 cores) | Full run (≈ 2.2 × 10¹⁰ letters) |
|---|---|---|---|
| Quadgram only (default) | 0.72 million letters/s | 1.9–3.6 million letters/s | **≈ 1.7–3.2 h** |
| With `--alpha` | 0.14 million letters/s | 0.37–0.71 million letters/s | ≈ 8.5–16 h |

How the full-thread range was derived:
- The low end applies the word scan's own observed scaling. It runs at 52,000 words/s at 2 threads here and 136,000 words/s on all cores, a factor of 2.6.
- The high end is ideal 5× scaling. Separately, 1 thread gave 0.39 million letters/s and 2 threads 0.69 million.
- Scoring is about 97% of the time and runs in numba in parallel; building the letter stream and reading the parquet files are about 3%. So the real figure should be nearer the high end.
- Reading through already-scanned rows of pg-en and sedthh adds a few minutes.

## Runner

`run` walks the three local copies in the order manu → pg-en → sedthh (`beale.hf_scan.Source`).
- **Skipping:** an id recorded as `ok` or `too_short` is skipped, whichever source recorded it. Duplicate rows inside a source are skipped too. This is the same rule as `hf_scan`.
- **Records not tagged English:** books that GUTINDEX does not list as English are scanned and tagged `not_english_in_index`.
- **Outputs** in `data/derived/letter_scan/`:
  - `results.jsonl`: one record per book with `n_letters`, `quad: {B3, B1_part2}` (the `_stats` fields) and `alpha` if requested;
  - `hits.jsonl`: `decoded`, `start_letter`, `key_char_offset`, `key_text` (the first 600 characters of the key span) and the triage tags;
  - `progress.json`, with the ETA;
  - `run.log`.
- **Locks:**
  - Its own lock is `data/derived/letter_scan/.lock` (one instance at a time).
  - It never writes under `data/derived/gutenberg_scan/`. That directory's `.lock` is only opened read-only, and a shared `flock` on it is taken and dropped at once.
  - **Without `--wait-for-word-scan`:** it refuses to start while the word scan holds its lock (exit code 1).
  - **With `--wait-for-word-scan`:** it blocks with a shared lock (`LOCK_SH`) until the lock is free, then waits until the word scan's `run.log` has been idle for `--quiet-secs` (default 600). `fill_gaps.sh` frees the lock for only a few seconds between its steps.
  - **While running:** it re-checks every 60 s and pauses, with the same wait, if a word scan starts.
- **Stop and resume:** stop with `touch data/derived/letter_scan/STOP` (exit code 3) or SIGTERM. Rerunning the same command resumes.
- **Adding `--alpha` later:** an `--alpha` run rescans the records that lack alpha results, so it can follow a quadgram-only run.

**Tests,** all in a scratch output directory with a stand-in word-scan lock:
- **Scanning and resuming:**
  - 20 manu books, then 3 more on resume, with 33 duplicate or already-done rows skipped;
  - single-source runs of pg-en and sedthh;
  - an `--alpha` upgrade of two earlier quadgram-only records.
- **Stopping:** the STOP file ends the run with exit code 3.
- **Locks:**
  - refusal (exit code 1) against the **real** word-scan lock, which was left untouched (mtime unchanged);
  - waiting behind a stand-in lock held for 20 s, plus the idle-log wait;
  - pausing and resuming when the stand-in lock was taken in the middle of a run.

## Launch

The full run was launched with this command, queued behind the word scan.

```sh
cd . && mkdir -p data/derived/letter_scan && \
  nohup .venv/bin/python -m beale.letter_scan run --wait-for-word-scan \
    > data/derived/letter_scan/stdout.log 2>&1 &
```

- **Alphabet-walk detector:** add `--alpha` to that command for the alphabet-walk detector too. That takes about 8.5–16 h instead of about 1.7–3.2 h. It can also be run afterwards with the same command plus `--alpha`, which upgrades the existing records.
- **Monitoring:**
  - `cat data/derived/letter_scan/progress.json`
  - `tail data/derived/letter_scan/run.log`
  - hits are in `data/derived/letter_scan/hits.jsonl`.
- **Recalibrating:** `NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.letter_scan calibrate [--part noise|bury|alpha|speed|summary]`. The noise part takes 6.5 min, bury 4.5 min, speed 2 min; summary needs the noise data.

## Caveats

- **Edition fidelity matters more than for word counts.** Every letter the PG transcription adds or loses relative to the encoder's edition shifts all later numbers. Examples are modernized spelling (honour/honor, shew/show), corrected typos, "&c." against "etc.", and æ counted as one letter.
  - The key survives about 1–2 such slips in the span; detection falls to about 40% at 5–8.
  - sedthh, the least faithful copy, will rarely preserve a letter-exact key span.
- **Counting conventions not covered:** "&" or digits counted as letters, æ as a single letter, or a count that restarts (for example per page or per line). The slide covers any start letter, and with it 0-based against 1-based numbering.
- **Coverage:** local copies only, 70,375 ids, including about 12,000 pg-en books not tagged English. The roughly 5,100 English ids that only the mirror has were not in this run; M8.17 letter-scanned the 3,843 of them with a verified complete copy (see Result).
- **Noise sample:** it is mostly English prose. Artifact hits above 7 from tables, indexes and dictionaries are possible and must be triaged by eye.
- **Runtime:** the full-thread runtime is a projection from contended 2-thread measurements. Core types could not be queried (`sysctl` is blocked).
- **Lock collision:** while waiting or running, the scan briefly takes the shared lock on the word scan's lock file, for microseconds every 10 or 60 s. The mirror step of `fill_gaps.sh` takes its lock without waiting, so it would exit if it hit that moment. The probability is about 10⁻⁶.
- **If the word scan stops early:** if it is stopped (STOP) rather than finishing, a queued letter scan starts 10 minutes later.
