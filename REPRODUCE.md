# Reproducing the Beale results

This guide rebuilds every result in `results/`, the final verdict and the published page. The source catalog, with licenses, is `data/SOURCES.md` (and `data/SOURCES.tsv`); license texts are in `data/licenses/`.

**How the commands were checked.** Every module named below exists. Every argparse CLI answered `--help`. For the other modules, the subcommand appears in the module's own argument handling. No heavy job was rerun for this guide. A command marked *(unverified)* is inferred from logs or docstrings and was not checked against a run.

**Order matters only where a step reads another's output.** Each milestone section lists its inputs.

---

## 1. Prerequisites

| Need | What the results used | Notes |
|---|---|---|
| Machine | Apple M1 Max: 10 CPU cores, 32-core GPU, 64 GB unified memory; macOS | Everything except the GPU passes runs on any CPU; numba is portable. |
| Python | 3.14.10 (Homebrew `python@3.14`) | Exact package set: `requirements.lock.txt` (matches `pip freeze` of the `.venv` used). |
| GPU passes | MLX 0.32.5 with Metal on Apple Silicon | Only the steps marked **GPU** need it. Inside the Claude Code command sandbox Metal is invisible, so launch these from a normal terminal. |
| OCR | tesseract 5.5.5 (Homebrew) with the `eng` language data | Used by `page_layout`, `reading_rules`, `reading_rules_p23`, `m818_h003`, `m838_printed`, `m872_*`, `m883_*`, `m885*` (for comparison). Inside the Claude sandbox tesseract cannot open files when called from Python; run the shell command the module prints, from inside the OCR folder (see `beale/reading_rules_p23.py` docstring). |
| Apple Vision | macOS's built-in Vision text recognizer, called from Swift (`swiftc`, Xcode command-line tools) | Used by M8.85 (`beale/m885_vision.swift`, `beale/m885p2_vision.swift`). macOS only; run outside the command sandbox. |
| Shell tools | `zsh` (the `.sh` runners), `bash` (`beale/m3_build.sh`), `curl`, `shasum` | `curl` only for the fetch steps. |
| Disk | About 210 GB, plus 350 GB while M8.85 phase 2 reads | Measured 2026-12-13: 124 GB raw downloads, 85 GB derived (38 GB of that is the optional GPU stream cache). M8.85 phase 2 adds 349.6 GB of newspaper page-image zips (`data/raw/news_reader_p2/`), deletable once read. The GPU stream cache was deleted on 2026-12-25 and rebuilds as below. |

## 2. Setup

```bash
/opt/homebrew/bin/python3.14 -m venv .venv
.venv/bin/pip install -r requirements.lock.txt      # exact versions used for every result
# Not on Apple Silicon? Use requirements.txt instead: it skips MLX, so GPU steps will not run.
# Inside the Claude sandbox, add --use-deprecated=legacy-certs to pip.
tesseract --version                                   # expect 5.5.5
```

Conventions used by every command below:
- Run from the repository root.
- Side jobs used `NUMBA_NUM_THREADS=2`. It does not change results: every stochastic kernel seeds each replicate itself.
- `python -I` appears on steps that read downloaded files; keep it.
- Long jobs are resumable. Each one stops cleanly when you `touch` the `STOP` file in its output folder.
- Process pools do not work in the Claude sandbox, so parallel steps start separate worker processes (`--worker i --nworkers n`, or the `.sh` runners).

## 3. Inputs

The cipher numbers, the pamphlet text, the manifests and the results are in this repository. The large source texts are downloads: each comes from the public location in `data/SOURCES.md`. Every `data/raw` source has a checksum manifest (`*.manifest.tsv`, `*.fetched.tsv`, `SHA256SUMS`, `MANIFEST.json` or `MANIFEST.tsv`). On 2026-12-05 all of them were verified against the downloaded files, with no mismatches. The one exception is mirror book #3900, which was never fetched complete, by design.

**To get the sources:**
- Most sources have a fetch log listing every item's URL and checksum, so they can be re-fetched exactly. The table below gives the commands.
- Some are books, articles and web pages in copyright (marked "no" under *redistributable* in `data/SOURCES.md`). Read them in a library, from the publisher or at the address given there.
- The early (M1) sources have no fetch log. `data/SOURCES.md` § "Re-obtaining" explains how to get each one back.

| Source | Re-fetch command | Item list (URL + checksum) |
|---|---|---|
| Hugging Face Gutenberg copies (32 GB) | `./hf_download.sh hf_manu_gutenberg manu/project_gutenberg`; `./hf_download.sh hf_pgen AdhyanshVerma/pg-en`; `./hf_download.sh hf_sedthh sedthh/gutenberg_english` | `data/raw/hf_*.manifest.tsv`, pinned revisions in `data/raw/hf_*.rev` |
| Gutenberg mirror books (2.7 GB) | `.venv/bin/python -I beale/cp2_fetch.py run` | `data/raw/gutenberg_mirror.fetched.tsv` |
| GUTINDEX.ALL | `beale/gutenberg_scan.py` downloads it if missing, but the live file is newer; **use the saved copy** | `data/raw/gutenberg_index/MANIFEST.tsv` |
| DoI printings (M8.6) | `.venv/bin/python -m beale.doi_printings fetch` | `data/raw/doi_printings.fetched.tsv` |
| Period corpora (M8.7) | `NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/period_fetch.py [--only evans\|ecco\|kjv\|ia\|docsouth\|wright\|h097]` | `data/raw/period_corpora.fetched.tsv`, `SHA256SUMS` |
| Newspapers (M8.8) | `.venv/bin/python -I beale/newspapers_fetch.py`, then `.venv/bin/python -I beale/newspapers_ocr.py extract` (re-creates `data/raw/newspapers/alto/` and `data/derived/newspapers/text/`) | `data/raw/newspapers.fetched.tsv`; extracted files in `data/raw/newspapers/alto/MANIFEST.tsv` |
| Bulk period collections (M8.33–M8.35; 69.2 GB) | `beale/bulk_sources_run.sh` (Library of Congress books, British Library books, American Stories: Hugging Face, pinned revisions) and `beale/bulk_sources_fetch.sh wikisource_en` (the 2026-12-01 dump; Wikimedia keeps only recent dumps, so a later rebuild needs `.venv/bin/python -m beale.bulk_sources_manifest manifest` first and will not be byte-identical). Both resume and verify each checksum. | `data/raw/{loc_pd_books,american_stories,bl_books,wikisource_en}.planned_manifest.tsv` (URL, size, sha256 or sha1); `data/raw/<name>.fetched.tsv` |
| Targeted Internet Archive works (M8.36; 125 MB) | `.venv/bin/python -I beale/period_targets_fetch.py period_targets_ia` (resumes; checks each size and md5) | `data/raw/period_targets_ia.planned_manifest.tsv` (rows marked `REC=fetch`), `data/raw/period_targets_ia.fetched.tsv` |
| Web-hosted period texts (911 MB) | `.venv/bin/python -I beale/period_web_fetch.py fetch <host>` for `tile.loc.gov`, `dispatch.richmond.edu`, `usgenwebsites.org`, `justus.anglican.org`, `www.ccel.org` (resumes; no host publishes checksums, so sizes are checked and sha256 recorded) | `data/raw/period_web.files.tsv`, `data/raw/period_web.fetched.tsv` |
| Real-cipher benchmarks (M8.13) | `.venv/bin/python -m beale.genuine_benchmarks fetch`, then `.venv/bin/python -I beale/genuine_benchmarks.py ingest` | `data/raw/genuine_benchmarks.fetched.tsv` |
| Provenance files (M8.18) | `.venv/bin/python -I -m beale.m818_fetch URL NAME [--sub DIR]`, once per row | `data/raw/m818/fetched.tsv` |
| OSF human-random data (M8.5) | download the files named in the manifest from https://osf.io/xwzup/ | `data/raw/osf_human_random/MANIFEST.json` |
| Google Books Ngram responses | `.venv/bin/python -m beale.anachronism fetch` (cached; the live service may have changed) | each cached file in `data/derived/ngram_cache/responses/` records its URL |
| Wikisource pamphlet text | `.venv/bin/python -m beale.stylometry fetch` (or `--from-file` with a saved API response); pinned revid 11286472 | inside `data/sources/beale_papers_text.wikisource.json` |

**Inputs made by hand or by an AI agent.** Code cannot regenerate these; use the saved files.
- `data/sources/nsa_typescript_b1.raw.json` and `nsa_typescript_b3.raw.json`: an agent's blind transcription of `data/raw/nsa_typescript_strips/`.
- `data/derived/m818/h003_readings.json`: readings made by eye from contact sheets.
- `data/derived/m8_13/coverage_adjudication.tsv`: catalog matches judged by hand.
- The 12 corrections recorded in the `corrections` block of `data/sources/beale_papers_text.json`: applied by the photo-collation session, with the original kept as `beale_papers_text.wikisource.json`.
- `data/derived/viemeister_photo_check/transcribe_B*.json`: transcriptions from photos of Viemeister (1997), pp. 22–44.

## 4. Pipeline

Times are wall-clock on the machine above, usually while other jobs shared it. **Heavy** means more than about 2 hours. **GPU** means Metal is needed (or use the CPU path given). *Optional* means no result depends on the step beyond its own write-up.

### M1. Cipher texts and Beale's numbering of the Declaration (seconds)
```bash
.venv/bin/python beale/ingest_wikisource.py      # data/raw/wikisource_text -> data/sources/wikisource.json
.venv/bin/python beale/ingest_web.py             # UnMuseum, MyOutbox -> data/sources/{unmuseum,myoutbox}.json
.venv/bin/python beale/ingest_more.py            # holarchic, FSU -> data/sources/{holarchic,fsu}.json
.venv/bin/python beale/ingest_typescript.py      # agent transcription -> data/sources/nsa_typescript.json
.venv/bin/python beale/build_ciphers.py          # -> data/ciphers.json (asserts the witnesses agree)
.venv/bin/python beale/build_doi_beale.py        # -> data/derived/doi_beale.json
```
These are plain scripts: they run as soon as they are called, and they have no `--help`.
- `build_ciphers.py` gives B2 `as_printed[589] = 188` (the photo-confirmed print). `build_doi_beale.py` gives marker words 640 = "He" and 680 = "of".
- **Results dated before 2026-12-05 12:21 were computed with the earlier numbering.** That file is kept as `data/derived/doi_beale.pre_photo_markers.json`; it differs in 2 letters. To reproduce those results to the last digit, copy it over `doi_beale.json` first (see the audit, §1.3).

### Language model (about 1 min)
```bash
.venv/bin/python -m beale.ngram                  # data/corpus/gutenberg -> data/derived/ngrams.npz
```

### M2–M5 (minutes each)
```bash
.venv/bin/python beale/m2_fingerprint.py                         # results/M2_stats.json
./beale/m3_build.sh && .venv/bin/python -m beale.m3_abc analyze  # 9 workers -> data/derived/m3_*; results/M3_abc.json
.venv/bin/python -m beale.m4_calibrate B1                        # and B2, B3 -> results/M4_calibration_*.json
.venv/bin/python -m beale.m5_doi_variants B1 10 && .venv/bin/python -m beale.m5_fix_columnar B1   # and B3
.venv/bin/python -m beale.b1_structure                           # results/B1_structure.json
```
- **M3 must finish all 9 workers.** `m3_abc merge` prints the simulations per model: 20,007 each (G_scan 19,997, 19,976 and 19,985 for B1, B2 and B3). Before 2026-12-09 worker 3 exited with a division by zero (`beale/stats.py` `next_occurrence_rate`, on a simulated cipher with no number inside the key), and the published M3 figures up to then rested on 8 of 9 shards in 9 of 12 cells (17,784 simulations). The function is now guarded, and `results/M3_abc.json` was regenerated on 2026-12-09 with the current numbering (`results/M3_report.md`, Changes).

### M6. Key search over Project Gutenberg (Heavy)
```bash
.venv/bin/python -m beale.m6_keysearch calibrate                 # results/M6_calibration.json
.venv/bin/python -m beale.m6_keysearch search B3 B1 B1_in_key    # results/M6_search_B3_B1_B1_in_key.json
.venv/bin/python -m beale.m6_part2_search                        # results/M6_search_B1_part2.json
.venv/bin/python -m beale.alpha_keysearch calibrate && .venv/bin/python -m beale.alpha_keysearch search   # results/alpha_keysearch*.json
.venv/bin/python -m beale.copy_fidelity manu pgen                # and: manu sedthh -> results/copy_fidelity_*.json
.venv/bin/python -m beale.hf_scan validate --source sedthh       # results/hf_validation_sedthh.json
./fill_gaps.sh     # full scan: manu -> pg-en -> sedthh -> mirror; ~12 h on 10 shared cores; resumable
```
- **`results/M6_search_B1_part2.json` comes from `beale/m6_part2_search.py`** (added 2026-12-09), since `m6_keysearch search` has no B1 part 2 target. The first file was written inline on 2026-12-04 under tokenizer v1; the module is the same rule on the current tokenizer, and with the v1 word pattern `[A-Za-z]+(?:['\-][A-Za-z]+)*` the rule reproduces that first file byte for byte.
- **The 97-text files were regenerated on 2026-12-09** (`results/M6_report.md`, Status). The first ones were written under tokenizer v1.
- **The mirror step fetches books live and does not keep them.** For an offline rerun, the same 3,657 books are in `data/raw/gutenberg_mirror/`, since M8.17 scanned them from there.
- `results/hf_validation.json` (manu) was written by an earlier version of `hf_scan validate`. The current code names the file `hf_validation_manu.json`.
- The finished scan is frozen as `data/derived/scan_final/results_final.jsonl`. It is byte-identical to `data/derived/gutenberg_scan/results.jsonl` (`scan_final/SHA256SUMS`).

**Splitting the snapshot.** The scan triage (M8.2) splits the snapshot by each book's B3 quadgram baseline mean. The split was done inline, not by a module. The rule below reproduces both files byte for byte (checked 2026-12-05):
```bash
.venv/bin/python - <<'EOF'
import json
src = "data/derived/scan_final/results_final.jsonl"
with open(src) as f, open("data/derived/scan_final/results_english_baseline.jsonl", "w") as e, \
     open("data/derived/scan_final/results_other_latin.jsonl", "w") as o:
    for l in f:
        try: m = json.loads(l)["quad"]["B3"]["mean"]
        except Exception: continue
        if m > -7.8: e.write(l)
        elif m > -9.0: o.write(l)
EOF
```

### M7 (minutes to hours, CPU)
```bash
.venv/bin/python -m beale.m7_quick all && .venv/bin/python -m beale.m7_quick joint        # ~15 min
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.transposition_test                           # ~11 min
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.cycles_isomorphs                             # ~30 min
.venv/bin/python -m beale.drift_refine calibrate b2 null synth --snapshot data/derived/scan_final/results_final.jsonl
data/derived/scan_final/run_refine.sh                       # K = 300 on the English and other-Latin lists (minutes)
NUMBA_NUM_THREADS=2 .venv/bin/python beale/m7_doi_slips.py; .venv/bin/python beale/m7_copying.py
.venv/bin/python -m beale.m7_internal_keys; .venv/bin/python -m beale.m7_codebook
.venv/bin/python -m beale.m7_variants; .venv/bin/python -m beale.m7_alpha_bands
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.b3_fabrication_model                         # ~20 min (steps build, analyze, explore, b1p2)
.venv/bin/python -m beale.b1_two_part; .venv/bin/python -m beale.b1_fabrication_model
.venv/bin/python -m beale.gap_decode all                                                   # ~2 h
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.number_maps                                  # workers + aggregate
for s in ocr layout test explore; do NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.page_layout $s; done   # tesseract
for s in corpus models book; do .venv/bin/python -m beale.other_languages $s; done
for L in es fr de la it nl en; do .venv/bin/python -m beale.other_languages homophonic $L; done  # ~5-10 min each (LANGS in the module, plus the English reference)
.venv/bin/python -m beale.other_languages report
.venv/bin/python -m beale.stylometry                                                       # ~8 min
for s in extract passages vocab fetch analyze; do .venv/bin/python -m beale.anachronism $s; done   # fetch reads the cache
.venv/bin/python -m beale.anachronism_sensitivity                                         # post hoc: the dating score without the two words dictionaries put before 1822
```
`results/M7_report.md`, like the other M-reports, is a write-up that collects these outputs; no command writes it.

**Dating score and the pamphlet text.** `results/anachronism.{json,md}` and `results/anachronism_sensitivity.{json,md}` were regenerated on 2026-12-10 on the pamphlet text with the 12 printed-page corrections of 2026-12-05. By this module's count the letters hold 2,700 tokens (2,701 in the first run of 2026-12-04), and the control passages are cut to the letters' length, so every control window shifted. The 51 word types this brought in that were not yet cached were fetched from Google Books Ngram on 2026-12-10 (7 requests). A rerun needs nothing beyond `data/derived/ngram_cache/`: it holds 2,034 responses and covers all 16,063 word types that `vocab` lists, so `fetch` makes no request. The first run's figures are in the dated note at the top of `results/anachronism.md`.

### M8.2. Triage, letter scan and refinement
```bash
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.scan_triage                       # minutes
.venv/bin/python -m beale.letter_scan calibrate && .venv/bin/python -m beale.letter_scan run   # Heavy: ~10.5 h
```
Refinement of every book's top 3 starts (K = 0) has two routes:
- **GPU** (1.5 h; needs the stream cache below):
  ```bash
  .venv/bin/python -m beale.gpu_pass refine-k0 --snapshot data/derived/scan_final/results_english_baseline.jsonl --out results/drift_refine_candidates_english_k0.json
  ```
- **CPU** (same refine code; K = 300 candidates matched exactly in the parity check). Expect about 8.5 h of loading and tokenizing:
  ```bash
  NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.drift_refine candidates --snapshot data/derived/scan_final/results_english_baseline.jsonl --k 0 --out results/drift_refine_candidates_english_k0.json
  ```

### M8.3–M8.5 (CPU; resumable)
```bash
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.doi_closure all                    # ~1 h; then score, hcal (~2 h), hthresholds, hscore, report
for s in alpha-null alpha-ctrl alpha-real alpha-extra nomen-cal nomen-search summary; do
  NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.closure_extra $s; done           # ~5-7 h in all; the runners used are data/derived/closure_extra/run_*.sh
for s in ocr-prep layout calibrate score h238 h238-score h231-calibrate h235-calibrate numeral-control; do   # ocr-prep then tesseract from the shell
  NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules $s; done           # order as in results/reading_rules.md "Reproduce"
data/derived/numeral_scan/run.sh                                                 # Heavy: numeral rescan on CPU (2 workers, ~9-11 h), or the GPU route below
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules numeral-triage
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.human_random all                   # minutes; realhuman reads data/raw/osf_human_random
```
- Run every `closure_extra` step, nulls and targets alike, on **one** backend. The GPU annealer's nulls sit about 0.01 lower than the CPU's. The CPU produced the published numbers.
- The numeral rescan has a **GPU** route: `.venv/bin/python -m beale.gpu_pass numeral`, then `… reading_rules numeral-merge-gpu`. It is bit-identical to the CPU workers.

### M8.6–M8.8. DoI printings, period corpora, newspapers (Heavy)
```bash
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.doi_printings selftest
for s in control-all scan-all h010; do NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.doi_printings $s; done   # ~6 h; power: `… power --path <file>`
data/derived/period_corpora/run_phase2.sh       # null-family, scan, summarize, refine, triage per source; ~10 h
.venv/bin/python -I beale/newspapers_ocr.py refs && .venv/bin/python -I beale/newspapers_ocr.py measure
for s in null controls scan; do NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.newspapers_scan $s --period 1815; done   # and --period 1880; ~7 h each
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.newspapers power --n-trials 40 --n-hf 60
```
For the exact invocations used, see each report's Reproduce section (`results/doi_printings.md`, `period_corpora.md`, `newspapers.md`) and the runner scripts in each `data/derived/<name>/` folder.

### M8.9. Key-free solver for B3 (Heavy, CPU only: about 12 h)
```bash
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.keyless_lm extract --worker 0 --nworkers 2   # and --worker 1 (~10 min)
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.keyless_lm count                              # ~30 min; 7.8 GB in data/derived/keyless_b3/lm
.venv/bin/python -m beale.keyless_b3 fab                                                    # fabricated B3s for the nulls (unverified: when in the original order it ran)
./beale/keyless_b3_run.sh tune tune_words b2 curve
./beale/keyless_b3_finish.sh        # power, null, freeze thresholds, prereg, target; its H171 steps are skipped
.venv/bin/python -m beale.keyless_report
```
- Do not use the GPU annealer here: it fails the parity check (`results/gpu_backend.md`).
- H171, the neural scorer, ran on the **GPU** through `beale/gpu_neural.py`; see `results/gpu_backend.md` §7.

### M8.11, M8.13 (minutes)
```bash
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.user_sources_checks     # reads data/ciphers.json, the numbering and the pamphlet text
.venv/bin/python -m beale.genuine_benchmarks selftest && .venv/bin/python -I beale/genuine_benchmarks.py score
.venv/bin/python -m beale.coverage_estimate estimate                  # 'samples' and 'candidates' query live APIs; the cached outputs are in data/derived/m8_13
```

### M8.15. GPU backend (GPU)
```bash
.venv/bin/python -m beale.gpu_scan parity --n-books 200
.venv/bin/python -m beale.gpu_streams build --worker 0 --nworkers 2    # and --worker 1: ~7 h, 38 GB cache (optional unless you run GPU passes)
.venv/bin/python -m beale.gpu_streams build-mirror
.venv/bin/python -m beale.gpu_pass check
```

### M8.16–M8.18
```bash
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.closures_m816 all && .venv/bin/python -m beale.closures_m816 json   # ~1.5 h
# 'all' includes two post hoc checks: the H031 follow-up A2 (held-out halves of B1's autokey hit, ~5 s) and the H064
# resolution check (beale.m816_h064_tail, 40,000 replicates per model, ~1 min). To run the follow-up alone, then merge:
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m816_h031_followup && .venv/bin/python -m beale.closures_m816 json
.venv/bin/python -I beale/corpus_passes2.py validate
.venv/bin/python -I beale/corpus_passes2.py calibrate null && .venv/bin/python -I beale/corpus_passes2.py thresholds freeze
.venv/bin/python -I beale/corpus_passes2.py calibrate control --n-trials 10
.venv/bin/python -I beale/corpus_passes2.py run --backend gpu         # Heavy; GPU, or --backend cpu (much slower)
.venv/bin/python -I beale/corpus_passes2.py rescan --backend gpu && .venv/bin/python -I beale/corpus_passes2.py report
.venv/bin/python -I -m beale.m818_h003 ocr && .venv/bin/python -I -m beale.m818_h003 collate   # tesseract; collate applies the eye readings
NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m818_h205.py
for s in fts scan; do .venv/bin/python -I beale/m818_h206.py $s; done
```
`thresholds freeze` refuses once thresholds exist. The frozen values are in `data/derived/corpus_passes2/thresholds.json`.

### M8.19–M8.24 (2026-12-05)
```bash
# M8.19/M8.20 (GPU, about 2 h): the commands in results/h083_h101.md, in order:
#   null19, control19, freeze19, gpu_pass scan h083_alpha_L, triage19, class20, null20, control20, freeze20, scan20, triage20
# M8.21 (page 23 photo; tesseract run from the shell; needs a photo of Viemeister (1997), p. 44):
for s in ocr-prep layout calibrate score h238 h238-score; do NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.reading_rules_p23 $s; done
# M8.22 (done 2026-12-05): commands in results/b1p2_slip_power.md; data/derived/b1p2_slip/after_null.sh
# M8.23 (prototypes only; B3 never scored): beale/keyless_next_run.sh, .venv/bin/python -m beale.keyless_next_report
# M8.24 (done 2026-12-05; addendum to results/keyless_b3.md): beale/keyless_adj_run.sh
```
- The `freeze*` steps refuse to run once thresholds exist. That is intended: the thresholds were fixed before scoring.
- To rerun from scratch, move the frozen files aside first; never edit them.

### M8.25. Edition drift: period printings against the scanned Gutenberg copies (CPU; resumable)
The design is frozen by `freeze` (`data/derived/edition_drift/design_frozen.json`) before the first power trial. No real cipher is scored.
```bash
export NUMBA_NUM_THREADS=2
.venv/bin/python -m beale.edition_drift match                 # author + title candidates, 5-gram check
.venv/bin/python -m beale.edition_drift match --title-pass    # title-only candidates for the rest
for s in align pairs events freeze; do .venv/bin/python -m beale.edition_drift $s; done
for i in 0 1; do .venv/bin/python -m beale.edition_drift power --part $i/2; done   # resumable trial workers; run in parallel
.venv/bin/python -m beale.edition_drift report                # results/edition_drift.json
```
`touch data/derived/edition_drift/STOP` stops the power workers after the current unit. `events_labelled.json` (the by-eye labels) and `ocr_candidates.json` in `data/derived/edition_drift/` were made by hand. Report: `results/edition_drift.{md,json}`.

### M8.26. Blind challenge of the Gutenberg key search, solver side (GPU for the scan, then CPU)
The challenges (`data/derived/blind_challenge/challenges.json`) and the sealed answers came from a separate planter and are not regenerated here. No real cipher is scored.
```bash
.venv/bin/python -m beale.blind_challenge scan                         # outside the command sandbox (Metal)
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.blind_challenge refine   # or --part i/n
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.blind_challenge report   # blue_report.json and its sha256
.venv/bin/python -m beale.blind_challenge score                        # only after the report's hash is written
```
Report: `results/blind_challenge.{md,json}`.

### M8.27. Planted control for M5's simple-substitution layer (CPU; two workers, resumable)
```bash
./beale/m827_run.sh                                                    # null and plant tasks, two worker processes
.venv/bin/python -m beale.m827_substitution_control freeze             # thresholds and power from nulls and plants only (`freeze b1p2` for B1 part 2); then commit
.venv/bin/python -m beale.m827_substitution_control real               # after the freeze only (`real b1p2` likewise)
.venv/bin/python -m beale.m827_substitution_control report             # results/substitution_control.{md,json}
```

### M8.28. holarchic's homophone-independence claim against the shared-number overlap (CPU)
```bash
.venv/bin/python -m beale.m828_homophone_overlap controls   # nulls and controls only (resumable)
.venv/bin/python -m beale.m828_homophone_overlap freeze     # frozen.json and the pre-registration report; then commit
.venv/bin/python -m beale.m828_homophone_overlap real       # refuses unless frozen.json is committed unchanged
```
`frozen.json` was added with `git add -f` so the freeze commit carries it. Report: `results/homophone_overlap.{md,json}`.

### M8.29. Lapse models for B1 part 1's 17-letter run (CPU)
Freeze commit `b662232`; it carries the pre-registration and the sha256 of the untracked `frozen.json`.
```bash
export NUMBA_NUM_THREADS=2
for s in build check controls freeze; do .venv/bin/python -m beale.m829_lapse_models $s; done   # then commit, then:
.venv/bin/python -m beale.m829_lapse_models score      # real B1[:206] and B1[:207]; refuses to run before the freeze commit
.venv/bin/python -m beale.m829_lapse_models describe   # tables added after scoring; the scoring code is unchanged
```
Report: `results/lapse_models.{md,json}`.

### M8.30. B3 capacity with place headings and abbreviations (CPU, light; about 1 min)
A capacity bound, not a power test.
```bash
.venv/bin/python -m beale.m830_capacity_abbrev control   # reproduces M7 section 6, writes frozen.json
.venv/bin/python -m beale.m830_capacity_abbrev sweep     # 1,755 cells, about 40 s, from frozen.json only
```
Report: `results/capacity_abbrev.{md,json}`; the sweep and tables are in `data/derived/capacity_abbrev/`.

### M8.31. Carl Nelson's key tests of 1970-72, replicated and extended (CPU)
Freeze commit `d0a7c38`, before any real cipher was scored. Run with `-I`: the module reads downloaded files.
```bash
.venv/bin/python -I beale/m831_nelson.py all           # prep, null, ctrl, h244, freeze; then commit, then:
.venv/bin/python -I beale/m831_nelson.py score         # the real ciphers -> real.json
.venv/bin/python -I beale/m831_nelson.py vowel_joint   # post hoc joint vowel null for B1 and B3
.venv/bin/python -I beale/m831_nelson.py report        # results/nelson_replication.{md,json}
```
Log: `data/derived/nelson_replication/run.log`.

### M8.32. Books advertised by Virginia booksellers, 1816-22, as keys (phase 1 light; phase 2 a download, then CPU)
Phase 1 reads the held newspaper OCR; its only network traffic is metadata and HEAD requests (`resolve`). Phase 2 fetches the manifest: 154 texts, 164,644,679 bytes (fetch log `data/raw/bookseller_keys.fetched.tsv`). Thresholds and control power frozen at commit `052ebe4`, before the real scan.
```bash
export NUMBA_NUM_THREADS=2
for s in extract sample titles resolve manifest; do .venv/bin/python -I beale/m832_bookseller_keys.py $s; done   # phase 1: ads, recall sample, title list, manifest
.venv/bin/python -I beale/m832_bookseller_keys.py fetch                                                          # phase 2, only after approving the manifest
for s in ocrcal prep wordnull unitnull power freeze prereg; do .venv/bin/python -I beale/m832_bookseller_keys.py $s; done   # then commit, then:
for s in scan extra report; do .venv/bin/python -I beale/m832_bookseller_keys.py $s; done                        # results/bookseller_keys.{md,json}
```

### M8.34. American Stories newspaper articles (CPU; tier A minutes, tier B hours)
Inputs: source S64 (`beale/bulk_sources_fetch.sh american_stories`).
```bash
# tier A (1815-1825); the report's "Files and commands" section gives the two-process form of null and the tier B steps
for s in ingest inventory measure rates; do .venv/bin/python -I beale/m834_american_stories.py $s --tier A; done
for s in null null-fit natural controls freeze; do NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m834_american_stories.py $s --tier A; done   # then commit, then:
for s in scan a2 summary sensitivity; do NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m834_american_stories.py $s --tier A; done
```
Freeze commits: 9972ca0 (tier A), 61599b5 (tier B).

### M8.35. English Wikisource (CPU; hours)
Inputs: source S66 (`beale/bulk_sources_fetch.sh wikisource_en`; a later dump will differ).
```bash
M="NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m835_wikisource.py"
eval $M selftest; eval $M extract              # one streaming pass over the dump, about 27 min
eval $M build --part 1/2; eval $M build --part 2/2; eval $M inventory; eval $M doicheck
eval $M null --part 1/2; eval $M null --part 2/2; eval $M control --part 1/2; eval $M control --part 2/2
eval $M freeze                                 # then commit, then:
eval $M scan --part 1/2; eval $M scan --part 2/2; eval $M report
```
Freeze commit: b29498e. The parts of one step can run as two processes at once.

### Source S76. Virginia and Alexandria imprints of 1801-1822 (input of M8.44)
```bash
.venv/bin/python -I beale/period_targets_fetch.py ia_virginia_1801_1822   # 2,404 files, 296,350,238 bytes, about 2.5 h; resumes when rerun
```

### M8.36. Targeted Internet Archive period works (CPU; hours)
Inputs: source S67 (`.venv/bin/python -I beale/period_targets_fetch.py period_targets_ia`).
```bash
# pass 1, exact count (header of beale/m836_period_targets.py gives the order)
for s in step0 refs ocr null; do NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m836_period_targets.py $s; done
./beale/m836_run.sh power      # two workers
NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m836_period_targets.py freeze   # then commit, then:
./beale/m836_run.sh scan
NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m836_period_targets.py report
# pass 2, OCR-tolerant matcher: the same order, stages listed in the header of beale/m836b_ocr_tolerant.py, workers through beale/m836b_run.sh
```
Freeze commits: 658797b (pass 1), 9245e9c (pass 2).

### M8.37. Web-hosted period texts (CPU; about a day on 2 processes)
Inputs: sources S69-S73 (`.venv/bin/python -I beale/period_web_fetch.py fetch <host>`, see the table above).
```bash
.venv/bin/python -I beale/m837_period_web.py step0
.venv/bin/python -I beale/m837_period_web.py refs
for s in align null power; do ./beale/m837_run.sh $s; done        # two workers each, resumable
for s in sizes lnull nullfit lpower; do .venv/bin/python -I beale/m837_period_web.py $s; done   # family sizes, letter nulls and controls, threshold fit
.venv/bin/python -I beale/m837_period_web.py oinv
.venv/bin/python -I beale/m837_period_web.py onull
.venv/bin/python -I beale/m837_period_web.py ofit
./beale/m837_run.sh ocontrols
.venv/bin/python -I beale/m837_period_web.py kcontrols   # matcher controls on the hand-keyed rows
.venv/bin/python -I beale/m837_period_web.py freeze   # then commit, then:
.venv/bin/python -I beale/m837_period_web.py mark
./beale/m837_run.sh scan
./beale/m837_run.sh oscan
.venv/bin/python -I beale/m837_period_web.py report
```
The stages are resumable and each refuses to run before its inputs exist; the module header and the report's Files section give the order and what each stage writes; the 1790 prayer-book PDF needs PyMuPDF. Freeze commit: cd44f52.

### M8.44. Virginia and Alexandria imprints of 1801-1822 (CPU; about 4 hours on 2 processes)
Inputs: source S76 (above).
```bash
for s in step0 refs ocr xnull mnull; do NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m844_virginia_imprints.py $s; done
./beale/m844_run.sh controls                                  # two workers, resumable
.venv/bin/python -I beale/m844_virginia_imprints.py freeze   # then commit, then:
.venv/bin/python -I beale/m844_virginia_imprints.py mark
./beale/m844_run.sh xscan
./beale/m844_run.sh mscan
for s in a2 posthoc coverage report; do NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m844_virginia_imprints.py $s; done
```
`posthoc` is the shuffled-cipher check of the matcher thresholds run after the real pass. Freeze commit: 90bc765.

### Source S79. Word-coordinate OCR of the Alexandria and Petersburg newspapers (input of M8.53)
```bash
.venv/bin/python -I beale/m853_news_columns_manifest.py     # metadata requests only; writes data/raw/ia_va_news_chocr.planned_manifest.tsv
.venv/bin/python -I beale/m853_news_columns_fetch.py pilot  # 135 files, 154,724,906 bytes; add `rest` for the other 2,078 (2,230,420,779 bytes)
```
Each file is checked against the size and md5 in the manifest; `data/raw/ia_va_news_chocr.fetched.tsv` lists what arrived.

### M8.53. Newspapers in column order, stage A (CPU, light; two processes)
Inputs: tier pilot of source S79 and the results of M8.44 (above).
```bash
.venv/bin/python -I beale/m853_news_columns.py split
./beale/m853_run.sh parse
for r in archive columns columns_fix; do .venv/bin/python -I beale/m853_news_columns.py text --reader $r; .venv/bin/python -I beale/m853_news_columns.py order --reader $r --half dev; done
# reader frozen and committed here (2737606), then the held-out half:
for r in archive columns columns_fix; do .venv/bin/python -I beale/m853_news_columns.py order --reader $r --half held; done
./beale/m853_run.sh null
./beale/m853_run.sh natural --reader columns_fix --half held
.venv/bin/python -I beale/m853_news_columns.py report
```
The module header gives the exact stages; the held-out commands refuse to run if the reader's code differs from the frozen hash. No real cipher is scored: the gate (held-out natural B3 power of 0.50) was not met, so stage B does not exist.

### M8.33. Bulk OCR books, Library of Congress and British Library (CPU, heavy: about 25 hours on two processes)
Inputs: the Library of Congress and British Library shards of the bulk period collections (above) and the Gutenberg, Evans-TCP and ECCO-TCP texts as clean copies.
```bash
./beale/m833_run.sh inventory && .venv/bin/python -I beale/m833_bulk_books.py inventory-summary
./beale/m833_chain.sh cuts timing match-cands match-gut match-check measure measure-extra rates
./beale/m833_chain.sh null null-ocr null-rz thresholds controls-natural controls-rz300 controls-synthetic freeze
# commit the frozen thresholds and control power before the next line
./beale/m833_chain.sh "scan --tier t1" "scan-rz --cell rz|hs|B3" "scan --tier t2 --coll loc" "scan --tier t2 --coll bl" "scan-rz --cell rz300|hs|B3" scan-summary triage coverage report results-json
```
Every step resumes when rerun; progress is in `data/derived/bulk_books/run.log`. Freeze commit: 63b81c2. The step list is in `results/bulk_books.md`, "Files and how to reproduce".

### M8.38. Hammer 1970 replicated (CPU, light)
```bash
# OCR of doc656733: page images rendered with PyMuPDF, tesseract (psm 4) run from the shell in data/derived/hammer_replication/ocr/
for s in transcribe reproduce sims calib; do NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m838_hammer $s; done
.venv/bin/python -I beale/m838_h255.py calib
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m838_hammer freeze   # then commit, then:
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m838_hammer score
.venv/bin/python -I beale/m838_h255.py score
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m838_hammer report
```

### M8.39. Peter Pilgrim's claim worked backwards (CPU, light; about 30 min)
```bash
NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m839_pilgrim.py build    # first- and last-letter streams of the held texts
NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m839_pilgrim.py null     # Declaration null and control; corpus decoy check
NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m839_pilgrim.py freeze   # then commit, then:
NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m839_pilgrim.py real
```
Freeze commit: ca64e9b. The site's archived versions were read from the Internet Archive (captures 2024-12-27, 2025-01-09, 2025-03-05, 2025-07-10) and the registration date from Verisign RDAP; neither is downloaded.

### M8.56. Pilgrim's phrase as an anchor for the keyless solver (CPU; about 4 h for the control on two processes)
```bash
.venv/bin/python -I beale/m856_crib_anchor.py build      # 16 control ciphers per shape, 24 decoy anchors each
for w in 0 1; do NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m856_crib_anchor.py run control --worker $w --nworkers 2; done   # run the two workers in parallel; resumable
.venv/bin/python -I beale/m856_crib_anchor.py freeze     # then commit, then:
for w in 0 1; do NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m856_crib_anchor.py run real --worker $w --nworkers 2; done
.venv/bin/python -I beale/m856_crib_anchor.py report
.venv/bin/python -I beale/m856_crib_anchor.py skeleton   # descriptive: letters the phrase forces at later recurrences
```
Registration commit 9978300; freeze commit c9f4f3d. Uses M8.9's tuned encoder cache read-only.

### M8.59. Pilgrim's phrase on B1 with a stronger solve (CPU; about 25 min on two processes)
```bash
for w in 0 1; do NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m859_crib_b1.py pilot --worker $w --nworkers 2; done   # run the two in parallel
NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m859_crib_b1.py design_study   # reads M8.56's control runs
```
Registration commit b2079a2. Stopped at the pilot (see `results/crib_b1.md`, Deviations); `build`, `run`, `freeze` and `report` exist but were not run.

### M8.40. Stubbs's *Select Charters* as a key (CPU; about 3 h for nulls and controls)
```bash
for s in texts sections ocr; do .venv/bin/python -I beale/m840_stubbs.py $s; done
beale/m840_run.sh                                   # nulls, matcher null, planted controls (resumable)
.venv/bin/python -I beale/m840_stubbs.py freeze     # then commit, then:
for s in score report; do .venv/bin/python -I beale/m840_stubbs.py $s; done
```

### M8.43. *The Statutes of the Realm*, vol. I as a key (CPU; about 5 h for nulls and controls)
Source S74 (`data/raw/hammer_magna_carta.planned_manifest.tsv` row 7; md5 in `data/raw/hammer_magna_carta.fetched.tsv`).
```bash
for s in texts sections ocr; do .venv/bin/python -I beale/m843_statutes.py $s; done
beale/m843_run.sh                                    # nulls, matcher null, planted controls (resumable)
.venv/bin/python -I beale/m843_statutes.py freeze    # then commit, then:
for s in score report; do .venv/bin/python -I beale/m843_statutes.py $s; done
```

### M8.47. Stubbs's *Select Charters*, 4th ed. (1881) as a key (CPU; about 3 h)
Source S75 (`data/raw/stubbs_early.planned_manifest.tsv`; md5 in `data/raw/stubbs_early.fetched.tsv`).
```bash
for s in texts sections ocr; do .venv/bin/python -I beale/m847_stubbs_early.py $s; done
beale/m847_run.sh                                         # nulls, matcher null, planted controls (resumable)
.venv/bin/python -I beale/m847_stubbs_early.py freeze     # then commit, then:
for s in score report; do .venv/bin/python -I beale/m847_stubbs_early.py $s; done
```

### M8.48. Stubbs's *Select Charters*, 1st ed. (1870) as a key (CPU; about 1.5 h)
Source S77 (`data/raw/stubbs_early.planned_manifest.tsv` rows 3-4; re-fetch with `beale/stubbs1870_fetch.sh onb` and `beale/stubbs1870_fetch.sh bsb`, sizes and per-page md5 in `data/raw/stubbs_1870_{onb,bsb}.fetched.tsv`).
```bash
for s in texts sections ocr; do .venv/bin/python -I beale/m848_stubbs_1870.py $s; done
beale/m848_run.sh                                         # nulls, matcher null, planted controls (resumable)
.venv/bin/python -I beale/m848_stubbs_1870.py freeze     # then commit, then:
for s in score triage report; do .venv/bin/python -I beale/m848_stubbs_1870.py $s; done
```

### Stubbs 2nd-edition text (1874) compared with 1870 and 1881 (CPU; a few minutes)
Source S78 (`data/raw/stubbs_early.planned_manifest.tsv` row 5; md5 in `data/raw/stubbs_early.fetched.tsv`). Needs M8.47's and M8.48's clean texts (`texts` steps above).
```bash
.venv/bin/python -I beale/stubbs1874_compare.py
```

### M8.41. B1's number habits (CPU, light)
```bash
for s in base fit sims calib source freeze; do NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m841_b1_habits $s; done   # then commit, then:
for s in score report; do NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m841_b1_habits $s; done
```


### M8.42. Wase's base-specific last digits (CPU, light; about 5 min)

```bash
for s in sims freeze sweep; do NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m842_wase $s; done   # then commit, then:
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m842_wase real
```

### M8.45. The B3 fabrication analysis on B2 (CPU; hours, resumable)
Freeze commit `84d509c`. Reads the cached B3 tables of `beale/b3_fabrication_model.py`; no download.
```bash
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m845_b2_target setup       # link the cached B3 tables and draws
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m845_b2_target repro       # control for the code: rerun the stored B3 analysis through the wrapper
beale/m845_run.sh c618 c763 d618 d763                                    # per variant: prep, pseudo, prep_fab, score gen, score fab, controls (resumable)
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m845_b2_target freeze      # then commit, then:
for v in c618 c763 d618 d763; do NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m845_b2_target real $v; done
NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m845_b2_target tables; NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m845_b2_target validate; NUMBA_NUM_THREADS=2 .venv/bin/python -m beale.m845_b2_target report
```
`touch data/derived/b2_known_genuine/STOP` stops the scoring loops. Variants: `c` = corpus key, `d` = B2's own Declaration numbering; `618` = B2[:618], `763` = full B2. Report: `results/b2_known_genuine.{md,json}`; its Deviations section lists the code added after the freeze.

### M8.46. Shared numbers against independent-encoder nulls (CPU; hours)
Freeze commit `ba998d0`. Needs M8.28's `beale/m828_homophone_overlap.py` and the M8.45/b3 fabrication posteriors.
```bash
.venv/bin/python -m beale.m846_shared_pool_null prep            # posteriors, pinned refits, B2 habits
.venv/bin/python -m beale.m846_shared_pool_null controls        # nulls, plants, references (resumable; `controls i n` runs part i of n)
.venv/bin/python -m beale.m846_shared_pool_null adequacy
.venv/bin/python -m beale.m846_shared_pool_null freeze          # then commit, then:
.venv/bin/python -m beale.m846_shared_pool_null real            # refuses unless frozen.json is committed unchanged
.venv/bin/python -m beale.m846_shared_pool_null post            # the post hoc section (added after the freeze; see the report)
```
Report: `results/shared_pool_null.{md,json}`.

### M8.49 to M8.52, M8.54, M8.55. Methods-audit follow-ups on the key search (CPU; one process each)
Each workstream writes `data/derived/<name>/frozen.json` (its analysis plan; force-added to git) and refuses to compute unless it is present. The record of what was frozen first is the git history: M8.49 `dc2ce94`, M8.50 `becda5f`, M8.51 `e8d3565`, M8.52 `73d883a`, M8.54 `61c4e9e`, M8.55 `47304b1`; each precedes its results commit. Small derived record files (trial lists, thresholds, tables) of these folders are force-added; the large ones (`data/derived/gain_by_size/null/`, `data/derived/reband_alpha01/nm/`, the M8.55 shards) are rebuilt by the commands below. Run each module as a script (`.venv/bin/python beale/<module>.py <stage>`): `-I -m beale.<module>` fails because isolated mode removes the working directory from the module path. A stage that finds its output present resumes or refuses; a full rebuild starts from an empty `data/derived/<name>/` except `frozen.json`.
```bash
# M8.49 (H267): edition-drift power by imprint period; re-tabulates data/derived/edition_drift/power/trials_*.jsonl; minutes
.venv/bin/python beale/m849_drift_by_period.py freeze     # frozen.json; then commit
.venv/bin/python beale/m849_drift_by_period.py run; .venv/bin/python beale/m849_drift_by_period.py report
# M8.50 (H268): power to claim (held-out halves A2) on regenerated planted trials; about 50 min edition arm, 3 min synthetic arm
export NUMBA_NUM_THREADS=2
.venv/bin/python beale/m850_power_to_claim.py freeze      # then commit
for st in edition synth blind report; do .venv/bin/python beale/m850_power_to_claim.py $st; done
# M8.51 (H269): re-band at family-wise alpha 0.01; other languages from stored simulations (seconds), H121 ~15 min, H134 ~25 min, number rules ~1.6 h (the 37 rules of data/derived/reband_alpha01/nm_rules.json; no clock test)
.venv/bin/python beale/m851_reband.py freeze --solvetimes data/derived/reband_alpha01/solvetimes_input.json   # then commit (the committed frozen.json came from this input)
.venv/bin/python beale/m851_reband.py run                 # otherlang, h121, h134, numbermaps, aggregate in order; each stage also runs alone
# M8.52 (H270): refinement gain threshold by book size; the null takes about 1 h
.venv/bin/python beale/m852_gain_by_size.py freeze        # then commit
for st in reproduce null thresholds reflag power report; do .venv/bin/python beale/m852_gain_by_size.py $st; done
# M8.54 (H272): claim version of "power once refined" (840 trials regenerated at their stored seeds, 166 s)
.venv/bin/python beale/m854_claim_once_refined.py freeze  # then commit
.venv/bin/python beale/m854_claim_once_refined.py run; .venv/bin/python beale/m854_claim_once_refined.py report
# M8.55 (H273): the 42,000 K = 0 shortlist candidates that were never refined (141 s); reads data/derived/gpu_streams/mirror/ (see M8.15) and M8.52's thresholds.json
for st in locate estimate freeze; do .venv/bin/python beale/m855_unrefined_shortlist.py $st; done   # commit frozen.json after freeze
.venv/bin/python beale/m855_unrefined_shortlist.py run; .venv/bin/python beale/m855_unrefined_shortlist.py report
```
- **Checked 2026-12-07:** re-running `m849 run` and `report`, `m854 report` and `m855 report` reproduces `results/drift_by_period.json`, `results/claim_once_refined.json` and `results/unrefined_shortlist.json` apart from their timestamps. The `report` stages rewrite the tables block of their `.md`.
- **Reports:** `results/drift_by_period`, `power_to_claim`, `reband_alpha01`, `gain_by_size`, `claim_once_refined`, `unrefined_shortlist` (`.md` and `.json`).
- **M8.57 and M8.58** were run later; their commands are in the sections below.

### M8.57. B3- and B1-part-2-shaped keys planted in the period corpora (CPU, heavy: hours, resumable)
Reads the stored period-corpora pass (`results/period_corpora.md`); writes only `data/derived/period_planted/` and `results/period_planted.{md,json}`. Freeze commit d4de447.
```bash
export NUMBA_NUM_THREADS=2
.venv/bin/python beale/m857_period_planted.py verify    # the real pass's settings are reproducible
.venv/bin/python beale/m857_period_planted.py freeze    # frozen.json, then commit, then:
.venv/bin/python -I beale/m857_period_planted.py run    # resumable; touch data/derived/period_planted/STOP stops it
.venv/bin/python -I beale/m857_period_planted.py report
```

### M8.58. Edition pairs printed 1800-1830 (CPU; phase 1 minutes, phase 2 about 15 min)
Phase 1 reads held files and metadata only; phase 2 reads the held Gutenberg and period copies. Freeze commit for phase 2: 3b7f9bf.
```bash
for s in inventory match check pgpairs keyedmulti manifest; do .venv/bin/python -I beale/m858_pairs_1800_1830.py $s; done   # phase 1; `ia` adds Internet Archive metadata (HEAD requests only)
.venv/bin/python -I beale/m858_pairs_1800_1830.py freeze2   # then commit, then:
NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m858_pairs_1800_1830.py run2     # alignment, acceptance, power trials; resumable
for s in analyze2 report2; do .venv/bin/python -I beale/m858_pairs_1800_1830.py $s; done
```

### M8.60. Shuffle check of the matcher thresholds of M8.36b and M8.37 (CPU)
Post hoc; the frozen passes are imported, never edited. Freeze commit af5b24e.
```bash
for s in reproduce freeze; do NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m860_shuffle_check.py $s; done   # then commit, then:
for s in scan report; do NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m860_shuffle_check.py $s; done   # scan refuses before the freeze commit; resumable
```

### M8.61. B1 (whole) bands re-counted at a floor above the null maximum (CPU, light)
Post hoc, from stored control trials; no scan. Freeze commit adaea87.
```bash
for s in inventory reproduce freeze; do NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m861_b1_floor.py $s; done   # then commit, then:
for s in tabulate report; do NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m861_b1_floor.py $s; done
```

### M8.62. A statistic for B1 part 2 that survives OCR noise (CPU, heavy)
Reads, never writes, `data/derived/bulk_books/`. Freeze commit 21d4361. `scan` runs only if the frozen natural power is at least 0.50; it was 0.36, so it was not run.
```bash
export NUMBA_NUM_THREADS=2
for s in pilot design null thresholds; do .venv/bin/python -I beale/m862_b1p2_ocr.py $s; done   # pilot and null take `--trials` and `--units`; defaults 40 and 1500
.venv/bin/python -I beale/m862_b1p2_ocr.py controls natural --n 400
.venv/bin/python -I beale/m862_b1p2_ocr.py controls synthetic
.venv/bin/python -I beale/m862_b1p2_ocr.py freeze      # then commit; `scan` only if the gate is met, then:
.venv/bin/python -I beale/m862_b1p2_ocr.py report
```
The module header also lists a `selftest` stage; the argument parser has no such command (the DP-against-brute-force check is not wired).

### M8.82. Internet Archive T1 books and pamphlets of 1801–1822 beyond the Virginia subset (CPU, about 2 days with 2 processes)
Needs source S86 (8,195 `_djvu.txt` text layers, 5,904,994,301 bytes, fetched by `beale/m882_fetch.py` from tier T1 of `data/raw/ia_1801_1822_rest.planned_manifest.tsv`; about 16 h at 1 request/s). Thresholds and control power frozen in commit 87131e8 before the real pass. Every stage is resumable; rerun a runner after a restart.
```bash
.venv/bin/python -I beale/m882_fetch.py
export NUMBA_NUM_THREADS=2
beale/m882_prefreeze.sh                 # step0 refs ocr xnull mnull snull controls freeze
beale/m882_run.sh xscan
beale/m882_run.sh mscan
.venv/bin/python -I beale/m882_ia_rest.py a2
beale/m882_run.sh posthoc               # shuffle check over every unit, only for a crossed target (about 15 h)
.venv/bin/python -I beale/m882_ia_rest.py report
.venv/bin/python -m beale.m882_coverage    # coverage of M8.13's 1801-1822 sample after M8.82 (results/coverage_after_m882.md)
```

### M8.83. Newspaper re-OCR pilot (CPU; tesseract from the shell, 2 processes)
Needs source S85 (22 JP2 zips, `beale/m883_fetch.sh`). Method and gate commit 1228715 (before any OCR or measurement). The hand check (`handcheck`) writes page crops to `data/derived/news_reocr/handcheck/`; `hand_counts.json` is scored by eye.
```bash
beale/m883_fetch.sh
beale/m883_ocr.sh          # extract, then tesseract with each image folder as cwd
for s in parse text measure archive_rates handcheck summarize; do .venv/bin/python -I beale/m883_news_reocr.py $s; done
beale/m883_run.sh project --arm <arm>   # each arm listed in results/news_reocr.md, "Projection"
beale/m883_run.sh natural
.venv/bin/python -I beale/m883_news_reocr.py report
```

### M8.79. Real Bedford County and Virginia names as B3's name-list model (CPU, about 3.5 h with 2 processes)
Needs source S84 (`data/raw/real_names/`, 7 files, fetched by `beale/m879_fetch.py` from `data/raw/real_names.planned_manifest.tsv`; RN01–RN07 only). Build rules in `results/real_names.md` §6, written before the first build. Freeze commit ca82b88 (before the first real score). Each task is resumable; progress in `data/derived/real_names/run.log`. Arms: A0, A1, A2, A2b.
```bash
.venv/bin/python -I beale/m879_build.py build
.venv/bin/python -I beale/m879_build.py ocrcheck
export NUMBA_NUM_THREADS=2
.venv/bin/python -I beale/m879_run.py pools
for a in A0 A1 A2 A2b; do for t in fab_tables iso_power iso_sims; do .venv/bin/python -I beale/m879_run.py $t $a; done; done
# H168 (gap ARM NSIM), H150 (kl_tune ARM, kl_power ARM W NW) and H153 (beale/m879_keyless.py): arguments as in results/real_names.md section 7
.venv/bin/python -I beale/m879_run.py freeze   # then commit, then:
for a in A0 A1 A2 A2b; do .venv/bin/python -I beale/m879_run.py fab_analyze $a; done
.venv/bin/python -I beale/m879_run.py iso_score
for a in A1 A2; do .venv/bin/python -I beale/m879_run.py gap_apply $a; done
.venv/bin/python -I beale/m879_run.py report
```

### M8.80. American Stories read page by page, tier A 1815–1825 (CPU, about 4 h for the scan with 2 workers)
Reads the held American Stories tarballs (no download) and imports M8.34's and M8.8's modules unchanged. Reading-order rule commit a946b2e (before the held-out validation half), freeze commit 88f3ea4 (before the scan). Steps that take `--part` run as two workers through `beale/m880_run.sh <cmd> <part>`.
```bash
export NUMBA_NUM_THREADS=2
for s in ingest "validate --half dev" freeze-rule; do .venv/bin/python -I beale/m880_as_pages.py ${=s}; done   # then commit, then:
for s in "validate --half held" streams inventory rates; do .venv/bin/python -I beale/m880_as_pages.py ${=s}; done
beale/m880_run.sh null 1/2 --frac 0.2 --reps 2; beale/m880_run.sh null 2/2 --frac 0.2 --reps 2
for s in null-fit natural controls freeze; do .venv/bin/python -I beale/m880_as_pages.py $s; done   # then commit, then:
beale/m880_run.sh scan 1/2; beale/m880_run.sh scan 2/2
.venv/bin/python -I beale/m880_as_pages.py summary
```

### M8.78. Period spelling in the key-free solvers (CPU, about 2.5 h with 2 workers × 2 threads)
No download: the sources are two books in the held Gutenberg copy, chosen by the rule in `beale/m878_sources.py` (committed with the design, 2c2b70d, before any power was measured). Freeze commit 457e10d. The real pass runs only if the period scorer's power on period-spelled B3-shaped controls is at least 0.50; it was 0.05, so it was not run.
```bash
for s in meta lexicon measure; do .venv/bin/python -I beale/m878_sources.py $s; done
for s in build passages; do .venv/bin/python -I beale/m878_channel.py $s; done
for s in build tune; do .venv/bin/python -I beale/m878_lm.py $s; done
beale/m878_run.sh power null
.venv/bin/python -I beale/m878_run.py freeze   # then commit, then:
.venv/bin/python -I beale/m878_run.py summary
```

### M8.81. B1 part 2 OCR statistic refined from the stage-1 path, and 64 peaks (CPU, about an hour with 2 workers)
Imports M8.62 (`beale/m862_b1p2_ocr.py`) and reads its units and seeds; base16 reproduces M8.62's stored values exactly. Rule commit 1a5344a (before the pilot), choice commit fdc9257 (before the null and controls), freeze commit efd48f8. `scan` runs only if the chosen configuration's frozen natural power is at least 0.50; it was 0.45, so it was not run. Each stage is resumable; `touch data/derived/b1p2_stage1/STOP` stops after the current unit.
```bash
for s in selftest rule "pilot null" "pilot natural" design null natural thresholds freeze; do beale/m881_run.sh ${=s}; done   # then commit; `scan` only if the gate is met, then:
beale/m881_run.sh report
```

### M8.63. Stride-60 matcher pass over the 1823-1885 bulk books, refine step on the GPU (about 10 h; run outside the command sandbox, Metal)
Reads M8.33's texts, inventory, pairs and stored controls. Parity commit 5831934; freeze commit 347beae. `touch data/derived/stride60/STOP` stops after the current shard; every step resumes.
```bash
.venv/bin/python -m beale.gpu_refine parity            # bit-identity gate against numba -> data/derived/gpu_refine/parity.json
for s in null controls freeze; do .venv/bin/python -m beale.m863_stride60 $s; done   # then commit, then:
for s in scan report; do .venv/bin/python -m beale.m863_stride60 $s; done
```

### M8.64. Alexandria and Petersburg newspapers after word repair and column re-sync (CPU)
Builds on `beale/m853_news_columns.py` (imported, never edited). Design frozen in commit 81fa6e2 before the held-out arm. The gate (held-out natural B3 power 0.50) was not met, so no real cipher exists.
```bash
export NUMBA_NUM_THREADS=2
.venv/bin/python -I beale/m864_news_repair.py streams
.venv/bin/python -I beale/m864_news_repair.py natural --half dev --n 100 --tag _tune --variants raw_J0,rep_J0,rep_J20,rep_J30,rep_J50,rep_J30_W120
.venv/bin/python -I beale/m864_news_repair.py null --half dev --variant rep_J20 --rounds 3   # and the other two variants
.venv/bin/python -I beale/m864_news_repair.py freeze   # then commit, then:
.venv/bin/python -I beale/m864_news_repair.py natural --half held --n 200 --variants rep_J20,raw_J0,rep_J0,raw_J20
.venv/bin/python -I beale/m864_news_repair.py null --half held --variant rep_J20 --rounds 3
for h in held dev; do .venv/bin/python -I beale/m864_news_repair.py events --half $h; done
```
`--part i/2` splits a job; a STOP file in `data/derived/news_repair/` ends a job after its current unit. `results/news_repair.md`, "Files", gives the same list.

### M8.65. Side notes of Hening and the Statutes at Large; the Psalter (CPU, heavy)
Part A freeze commit e808848; part B freeze commit d3c6d4d. Part B reads the Psalter pages S80 (`data/raw/psalter/`, fetch log `data/raw/psalter.fetched.tsv`, 537,737 bytes, fetched 2026-12-08, not by a module).
```bash
export NUMBA_NUM_THREADS=2
for s in texts null nullfit controls freeze; do .venv/bin/python -I beale/m865_sidenotes.py $s; done   # then commit, then:
for s in scan report; do .venv/bin/python -I beale/m865_sidenotes.py $s; done
for s in texts null nullfit controls freeze; do .venv/bin/python -I beale/m865_psalter.py $s; done      # part B; then commit, then:
for s in scan report; do .venv/bin/python -I beale/m865_psalter.py $s; done                            # report appends Part B to results/sidenotes.{md,json}
```
`touch data/derived/sidenotes/STOP` stops a stage after the current unit. `m865_psalter_text.py` is the parser the Psalter stages import.

### M8.66. The smaller measurement gaps (CPU, heavy: hours, resumable)
Three freezes, each committed before the stage that uses it (`results/gaps.md`, "Pre-registration": 435542e, b6ad570, 6c04fce). `[tag]` names a worker; run two at most.
```bash
export NUMBA_NUM_THREADS=2
.venv/bin/python -I beale/m866_gaps.py design                       # frozen_design.json; commit
.venv/bin/python -I beale/m866_gaps.py nm_null [tag]                # gap A: the 13 number rules, shuffled nulls
.venv/bin/python -I beale/m866_gaps.py nm_freeze                    # thresholds from the 50-rule null; commit
for s in nm_ctrl nm_aggregate; do .venv/bin/python -I beale/m866_gaps.py $s; done
.venv/bin/python -I beale/m866_gaps.py ol_null [tag]                # gap B: German, Spanish, Dutch shuffled solves
.venv/bin/python -I beale/m866_gaps.py ol_freeze                    # commit
for s in ol_gen ol_aggregate; do .venv/bin/python -I beale/m866_gaps.py $s; done
for s in ocr_scan ocr_align ocr_aggregate; do .venv/bin/python -I beale/m866_gaps.py $s; done   # gap C, a few minutes each
.venv/bin/python -I beale/m866_gaps.py report                       # results/gaps.json
```
After a restart run `clear-locks` first; `touch data/derived/gaps/STOP` stops every worker after its current unit. The module's header lists gap A and B only; `ocr_*` are read from its `main`.

### M8.67. Period-corpora pass re-refined from a longer shortlist (CPU; the planted side is a re-count of M8.57's stored trials)
Needs M8.57's `data/derived/period_planted/` and the period-corpora stored rows. Freeze commit 91d5509. M8.67 did not use the GPU port.
```bash
.venv/bin/python beale/m867_longer_shortlist.py freeze      # thresholds, cutoffs, power table -> frozen.json; commit; nothing real is scored
for w in 0 1; do NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m867_longer_shortlist.py real --worker $w --of 2 --k 3000; done   # run in parallel; resumable
.venv/bin/python beale/m867_longer_shortlist.py report
```

### M8.68. More keyed 1800-1830 edition pairs from Wikisource and Gutenberg (phase 1 light; phase 2 a download, then CPU)
Phase 1 reads held files and sends metadata and HEAD requests only (6 s apart). Phase 2 fetches the manifest: 20 works, 15,095 pages, 15,432,972 bytes of wikitext as fetched (S81; fetch log `data/raw/pairs_more.fetched.tsv`). Freeze commit 664001a, before any alignment.
```bash
for s in screen siblings web web2 wsdetail wspages manifest; do .venv/bin/python -I beale/m868_pairs_more.py $s; done   # phase 1: manifest only
.venv/bin/python -I beale/m868_pairs_more.py fetch      # phase 2, only after approving the manifest; resumable (a batch file that exists is skipped)
.venv/bin/python -I beale/m868_pairs_more.py freeze     # then commit, then:
for s in align power analyze report2; do NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m868_pairs_more.py $s; done
```
The fetch was run with curl at the same spacing after repeated partial failures of the module's urllib path (`results/pairs_more.md`, Deviations).

### M8.69. Multi-start rule and slip-refitting A2 for slipped period-corpus keys (CPU, heavy: the null took 29 min and the planted run 15 min on two processes; the gate was not met, so no real pass)
Needs M8.57's planted-key hosts and M8.67's shortlist cutoffs. Gain thresholds frozen at df551ff; control power and the gate at 0fcff8b, both committed before any real candidate was scored. No GPU.
```bash
export NUMBA_NUM_THREADS=2
for w in 0 1; do .venv/bin/python -I beale/m869_start_rule.py null --worker $w --of 2; done   # run in parallel; resumable
.venv/bin/python -I beale/m869_start_rule.py thresholds    # gain thresholds per (K, m), refit-A2 cutoff -> thresholds.json; commit
for w in 0 1; do .venv/bin/python -I beale/m869_start_rule.py plant --worker $w --of 2; done  # planted controls; resumable
.venv/bin/python -I beale/m869_start_rule.py freeze        # power, the gate, the chosen configuration -> frozen.json; commit
.venv/bin/python -I beale/m869_start_rule.py report        # results/start_rule.{md,json}
```
`real` (same `--worker/--of` flags) exists but was not run: the gate (B3 claim power above 0.60 at Beale's slip rate) was missed at 0.51. `--force` redoes a finished unit, `--limit` caps the units of a stage.

### M8.70. Further keyed 1815-1849 edition pairs from Wikisource and Gutenberg (phase 1 light; phase 2 a download, then CPU)
Phase 1 sends metadata and API requests only (6 s apart, no work text) and ends in a manifest of 26 works. The fetch of phase 2 was run on 2026-12-08, not by an analysis stage: 46 scans, 16,391 Page: pages, 22,649,185 bytes of wikitext (S83; fetch log `data/raw/pairs_phase3.fetched.tsv`). Plan hash 887f84779a24, frozen at commit e4d1d50 before any alignment.
```bash
for s in search pages manifest; do .venv/bin/python -I beale/m870_pairs_phase3.py $s; done   # phase 1: manifest only
.venv/bin/python -I beale/m870_fetch.py fetch      # only after approving the manifest; resumable (a saved batch is not fetched again); `status` and `fetch --dry-run` use no network
export NUMBA_NUM_THREADS=2
.venv/bin/python -I beale/m870_align.py texts      # period text from the raw batches, Gutenberg text from held copies
.venv/bin/python -I beale/m870_align.py freeze     # plan, acceptance rule, seeds -> frozen.json; commit before align
for s in align accept power analyze; do .venv/bin/python -I beale/m870_align.py $s; done   # then write results/pairs_phase3.md
```
The stage order is texts, freeze, align, accept, power, analyze. `touch data/derived/pairs_phase3/STOP` ends `fetch` or `power` after its current unit. `m870_align.py` reuses M8.68's cleaner, acceptance rule and power design without changing them.

### M8.71. American State Papers second scans: two-scan OCR rates (phase 1 light; fetch; phase 2 CPU, light)
12 files, 61,618,189 bytes from the Internet Archive (S82), fetched on 2026-12-08 (not by a module; log `data/raw/asp_ocr.fetched.tsv`, sizes and SHA-1 checked against the manifest). The rule was frozen at commit a0bcdbf, before any volume was measured.
```bash
.venv/bin/python -I -m beale.m871_manifest          # phase 1: reads data/raw/asp_ocr.identification.json, writes the planned manifest AND overwrites results/asp_ocr.json with its phase 1 content; do not rerun after phase 2
# after approving the manifest: fetch the 12 files to data/raw/asp_ocr/; commit the rule; then
for v in llsp011 llsp012 llsp013 llsp015 llsp019 llsp020 llsp021 llsp025 llsp026 llsp027 llsp031 llsp034; do .venv/bin/python beale/m871_measure.py align $v; done   # resumable, appends to data/derived/asp_ocr/align.jsonl
.venv/bin/python beale/m871_measure.py aggregate    # any other first argument also aggregates: row pooled rate, closure line -> results/asp_ocr.json
```
Needs the first scans in `data/raw/period_web/W005/` (M8.37). No planted control: this measures a noise rate and scores no cipher.

### M8.72. The 1795 and 1845 Psalter PDFs as key texts (CPU, heavy; tesseract is run from the shell, not from Python)
The two PDFs (justus.anglican.org, as S72 and S80: 40,018,577 and 63,706,034 bytes) were fetched on 2026-12-08 (`data/raw/psalter.fetched.tsv`, `data/raw/psalter/1795_psalms.pdf`, `1845_psalms.pdf`). Thresholds and control power frozen at commit c4d6692 for both years, before the real scan. The pass is M8.65 part B's (`beale/m865_psalter.py`), unchanged.
```bash
.venv/bin/python -I beale/m872_extract.py                 # probe the PDFs' text layers (not used: the 1795 layer is bad OCR)
.venv/bin/python -I beale/m872_images.py                  # one page image per PDF page -> data/derived/psalter_pdfs/img<year>/
zsh beale/m872_ocr.sh                                     # tesseract --psm 3 on each image, 2 workers, resumable, from the repo root
zsh beale/m872_ocr2.sh                                    # variant 2: m872_norm.py flattens and stretches each image first, then tesseract
for y in 1795 1845; do .venv/bin/python -I beale/m872_text.py $y; zsh beale/m872_run.sh $y; done   # verses; then texts, null, nullfit, controls, freeze
.venv/bin/python -I beale/m872_report.py prereg           # texts, noise, thresholds, control power; then commit
for y in 1795 1845; do NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m872_psalter_pdfs.py $y scan; done
.venv/bin/python -I beale/m872_report.py final            # results/psalter_pdfs.{md,json}
```
`m872_psalter_pdfs.py <year> <stage>` takes `texts`, `null`, `nullfit`, `controls`, `freeze`, `scan`. Tesseract 5.5.5, English model; its output feeds the variant choice, so a different version may read a few pages differently.

### M8.73. Refining every stream of a period-corpus document (CPU, heavy; the gate was not met, so no real pass)
Needs M8.69's code and M8.57's hosts. Gain thresholds frozen at 7a19b59, before any planted trial was scored against them and before any real candidate. No GPU.
```bash
export NUMBA_NUM_THREADS=2
for w in 0 1; do .venv/bin/python -I beale/m873_all_streams.py null --worker $w --of 2; done
.venv/bin/python -I beale/m873_all_streams.py thresholds    # -> thresholds.json; commit
for w in 0 1; do .venv/bin/python -I beale/m873_all_streams.py plant --worker $w --of 2; done
.venv/bin/python -I beale/m873_all_streams.py freeze        # power and the gate (B3 claim power above 0.60 at Beale's slip rate; met = no)
.venv/bin/python -I beale/m873_all_streams.py report        # results/all_streams.{md,json}
```
`real` exists but was not run under the frozen A2 (B3 claim power 0.578); M8.77 below ran the real pass once Amendment 3's check cleared the gate.

### M8.74. Slip-tolerant lattice scan for slipped period-corpus keys (CPU, heavy; the gate was met, so the real pass ran)
Needs M8.57's hosts and the code of M8.69 and M8.73. Thresholds frozen at 751f8b2, before any planted trial or real cipher was scored with this statistic; planted power and the gate at 50345f1, before the real pass. No GPU.
```bash
export NUMBA_NUM_THREADS=2
for w in 0 1; do .venv/bin/python -I beale/m874_slip_scan.py tune --worker $w --of 2; done    # pilot: tuning seeds, slips 0.03 and 0.09
.venv/bin/python -I beale/m874_slip_scan.py choose        # PEN, M, STAT from the pilot -> config.json
for w in 0 1; do .venv/bin/python -I beale/m874_slip_scan.py null --worker $w --of 2; done    # shuffled null, every English document
.venv/bin/python -I beale/m874_slip_scan.py thresholds    # -> thresholds.json; commit
for w in 0 1; do .venv/bin/python -I beale/m874_slip_scan.py plant --worker $w --of 2; done   # M8.57's 7,200 trials, draw for draw
.venv/bin/python -I beale/m874_slip_scan.py freeze        # power, reproduction gate, the gate (B3 claim power above 0.60 at Beale's slip rate; met at 0.622); commit
for w in 0 1; do .venv/bin/python -I beale/m874_slip_scan.py real --worker $w --of 2; done    # every English document of the ten sources
.venv/bin/python -I beale/m874_slip_scan.py report        # results/slip_scan.json
```
The real pass flags nothing for either cipher. Report: `results/slip_scan.{md,json}` (the module writes the JSON).

### M8.75. A held-out-halves check built for slips, adopted as Amendment 3 to rule A2 (CPU, heavy)
Needs M8.74's stored rows. The pass mark and the variant were frozen at 0696142, before any slip-0 or Beale's-rate planted trial or any real candidate was scored with the check.
```bash
export NUMBA_NUM_THREADS=2
for w in 0 1; do .venv/bin/python -I beale/m875_slip_a2.py null --worker $w --of 2; done                  # shuffled-key null
for w in 0 1; do .venv/bin/python -I beale/m875_slip_a2.py pilot --worker $w --of 2; done                 # own seeds and hosts, slips 0.03 and 0.09
for w in 0 1; do .venv/bin/python -I beale/m875_slip_a2.py plant --slips 0.03 --worker $w --of 2; done
.venv/bin/python -I beale/m875_slip_a2.py choose          # pass marks and the variant -> frozen.json; commit before the next step
for w in 0 1; do .venv/bin/python -I beale/m875_slip_a2.py plant --slips 0,doi --worker $w --of 2; done
.venv/bin/python -I beale/m875_slip_a2.py power           # reproduction gate, claim power, the gate (B3 above 0.70 at Beale's slip rate; met at 0.815) -> power.json
.venv/bin/python -I beale/m875_slip_a2.py real            # M8.74's top real candidates
.venv/bin/python -I beale/m875_slip_a2.py report          # results/slip_a2.json
```
The check is Amendment 3 of `results/acceptance_rule.md` (2026-12-08), for hypotheses not yet scored. Report: `results/slip_a2.{md,json}`.

### M8.76. The earlier slipped-key pipelines re-banded under Amendment 3 (CPU; stored rows only)
Needs the stored planted rows of M8.57, M8.67, M8.69, M8.73 and M8.75. Cell definitions frozen at 30b9242, before any re-banded claim power was computed. No real candidate is rescored.
```bash
NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m876_reband_a2.py verify     # recompute the check on 200 sampled trials
.venv/bin/python -I beale/m876_reband_a2.py reband                         # gates, cells, bands -> results/reband_a2.json
```
Report: `results/reband_a2.{md,json}`.

### M8.77. Real pass of M8.73's every-stream refinement under Amendment 3 (CPU; the real pass took 17.5 min on two processes)
Nothing is fitted: M8.73's gain thresholds and M8.67's shortlist cutoffs are used unchanged. Plan frozen at bd568cd, before any real score.
```bash
.venv/bin/python -I beale/m877_all_streams_real.py smoke                   # shuffled ciphers only, scratch output
for w in 0 1; do NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m877_all_streams_real.py real --worker $w --of 2; done
.venv/bin/python -I beale/m877_all_streams_real.py tally                   # flags and top 5 -> tally.json
NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m877_all_streams_real.py a2  # A2 by both routes -> a2.json
.venv/bin/python -I beale/m877_all_streams_real.py report                  # results/all_streams_real.json
```
No document is flagged for either cipher. Report: `results/all_streams_real.{md,json}`.

### M8.84. Cleaner copies of the 1823–1885 bulk books, phase 1: manifest only (light; metadata requests)
```bash
.venv/bin/python -I beale/m884_clean_bulk.py local    # books, OCR quality, priority, held clean copies (no requests)
.venv/bin/python -I beale/m884_clean_bulk.py places   # LoC publisher field, 100 ids per request
.venv/bin/python -I beale/m884_clean_bulk.py search   # a second Internet Archive scan, 1 request per book
.venv/bin/python -I beale/m884_clean_bulk.py size     # exact sizes of the chosen second scans
.venv/bin/python -I beale/m884_clean_bulk.py write    # data/raw/clean_bulk.planned_manifest.tsv and summary
```
Request cache: `data/raw/clean_bulk_meta/`. Report: `results/manifests_m882_m884.md`.

### M8.84 phase 2. Part A: held clean copies confirmed and credited (CPU; no download)

```bash
.venv/bin/python -I beale/m884p2_clean_bulk.py freeze      # data/derived/clean_bulk/frozen_a.json (committed in 394f600; refuses to change it)
./beale/m884p2_a_chain.sh                                  # worklist, sets, confirm, align (2 workers; 1 while M8.86 scans), check, report
```

Output `results/clean_bulk.{md,json}`; progress in `data/derived/clean_bulk/run.log`. Part B (the 55 A1 second scans, 36,322,869 bytes; C00074 at the archive's re-derived size, `data/raw/clean_bulk.size_overrides.tsv`) is `./beale/m884p2_chain.sh` (download; about 15 minutes of fetch, then about 45 minutes of CPU), started with the session's background-run facility: it waits for `FETCH COMPLETE` at the end of `data/raw/news_reader_p2.fetch.log`, fetches, measures OCR, runs the null and controls, commits its freeze (2ae806a in the original run) and then runs the real pass. With the files already held and the freeze committed, rerunning it repeats only the real pass, which refuses to start unless `data/derived/clean_bulk/b/frozen_b.json` is in git.

### M8.87. B1 part 1's numbering tie at a resolvable p (seconds)

```bash
.venv/bin/python -m beale.m887_numbering_tail freeze      # only to recreate the plan; the committed one is data/derived/b1_numbering_tail/frozen.json (9ad13d3)
.venv/bin/python -m beale.m887_numbering_tail run        # refuses unless the frozen plan is committed and unchanged; about 7 s
```

Output `results/b1_numbering_tail.{md,json}`: 10,000 order shuffles (seed 887), 3 numberings × offsets −60…+60, family-wise p from the null maximum of z.

### M8.88. Same-hand pair test: Cipher 2 and Cipher 1 part 1 against a letter-preserving null (about 2 minutes; numpy)

```bash
.venv/bin/python -I beale/m888_same_hand_pairs.py design   # planted controls and power on each target's own letters
.venv/bin/python -I beale/m888_same_hand_pairs.py freeze   # data/derived/same_hand_pairs/frozen_plan.json (committed in 0a949b6 before scoring)
.venv/bin/python -I beale/m888_same_hand_pairs.py real     # results/same_hand_pairs.json
```

Report: `results/same_hand_pairs.md` (H306, H307).

### M8.90. A recognizer for invented numbers near Cipher 3 (about 10 minutes a stage; numpy, numba, scikit-learn)

```bash
python3 reviews/2026-12/b3_letter_key.py SCRATCH setup     # stage 1 keys (NLTK); stage 2: copy the 31-book corpus_streams.npz instead
cp beale/m3_models.py beale/ngram.py SCRATCH/beale/         # for the held-out models
for m in F Fx WT LT LS; do python3 -I beale/m890_recognizer.py SCRATCH sim $m; done
python3 -I beale/m890_recognizer.py SCRATCH gate             # stage 1: selection on design, gate on test
python3 -I beale/m890_recognizer.py SCRATCH stage2           # stage 2: the stage-1 choice fixed, gate again
python3 -I beale/m890_recognizer.py SCRATCH heldout          # models the recognizer never saw (Amendment 2)
python3 -I beale/m890_recognizer.py SCRATCH score            # Cipher 3, only after a stage-2 pass
```
Plan and amendments: `data/derived/recognizer/frozen_plan.md`. Report: `results/recognizer.{md,json}` (H309).

### M8.91. The location for sale: what its page reveals (CPU, a few minutes)

```bash
.venv/bin/python -m beale.seller_claim           # results/seller_claim.json
.venv/bin/python -m beale.seller_claim family    # test B's power at family-wise 0.01; prints only
```
Report: `results/seller_claim.md` (H310).

### M8.85 phase 1. A different reader for the 1801–1810 newspapers, measured on M8.83's held page images (CPU; Apple Vision outside the sandbox)
```bash
.venv/bin/python -I beale/m885_news_reader.py draw       # the 30 windows (seed 885)
.venv/bin/python -I beale/m885_news_reader.py crops
.venv/bin/python -I beale/m885_news_reader.py control    # identity substitution must equal M8.83's rows
beale/m885_vision.sh                                     # Apple Vision, plain and language-corrected (outside the sandbox)
.venv/bin/python -I beale/m885_news_reader.py measure
beale/m885_project.sh                                    # projection arms, resumable (NUMBA_NUM_THREADS=2)
.venv/bin/python -I beale/m885_news_reader.py report     # results/news_reader.json
```
The Claude vision reading cannot be regenerated by code: it was a blind transcription of the crops by Claude, stored as `data/derived/news_reader/read/claude_vision.json` (tracked) with its timing log; `measure` and `project` reproduce every number from it. Report: `results/news_reader.{md,json}`.

### M8.85 phase 2: the 2,213 newspaper issues read with Apple Vision (H303)
```bash
.venv/bin/python -I beale/m885p2_manifest.py   # data/raw/news_reader_p2.planned_manifest.tsv; total must be 349,637,016,647 bytes
./beale/m885p2_fetch.sh       # archive.org, one request at a time, md5 checked, resumable (ends FETCH COMPLETE)
./beale/m885p2_read.sh        # Apple Vision, outside the command sandbox, one worker (two fail on macOS 27.3); ends READ COMPLETE
./beale/m885p2_analyze.sh ref      # error rate on the 135 reference issues, projections, natural check
./beale/m885p2_analyze.sh family   # synthetic null, shuffle check -> data/derived/news_reader_p2/frozen.json
git commit                    # the freeze commit (f89f218) must land before the real pass
./beale/m885p2_analyze.sh scan     # real pass, then A2 on any crossing
```
Report: `results/news_reader_p2.{md,json}`. Source S89 in `data/SOURCES.md`. The reading changes with the macOS version (deviation 4): the result was read on macOS 27.3 (26C62), and the read log records the version at each start. The page-image zips of the read issues were deleted afterward (deviation 5); the fetch re-creates them from the manifest.

### M8.86: Internet Archive 1801–1822 tier T2, US serials (H304)
```bash
.venv/bin/python -I beale/m886_manifest.py size     # exact text-layer sizes from item metadata (data/raw/ia_t2.run.log ends "SIZE DONE")
./beale/m886_chain.sh        # manifest; fetch only if the exact total lies in the approved interval; then every stage before the freeze
                             # (step0 refs ocr xnull mnull snull rates controls ushuf), then freeze -> data/derived/ia_t2/frozen.json
git commit                   # the freeze commit (e15ae6d) must land before the real pass
.venv/bin/python -I beale/m886_ia_t2.py mark
./beale/m886_real.sh         # xscan, mscan (2 workers each, resumable), a2, a2sens, report
```
Report: `results/ia_t2.{md,json}`. Source S88 in `data/SOURCES.md`. The A4 reading of the exact-pipeline crossings is in `A4_READ` in the module.

### The page's dig map (Page v111–v114)
```bash
.venv/bin/python -m beale.digmap_build    # data/raw/digmap/ (USGS 3DEP elevation, OpenStreetMap ways; MANIFEST.tsv) -> reports/artifact/digmap_layers.json
```
`build.py` puts the layers into the page. Source S87 in `data/SOURCES.md`.

### Pictures of the time in the videos
```bash
zsh beale/period_photos_fetch.sh                      # 16 pictures, 22,283,093 bytes -> data/raw/period_photos/ (log: data/raw/period_photos.fetched.tsv)
.venv/bin/python -I reports/video/make_prints.py      # -> data/derived/video/photos/
```
Source S91 in `data/SOURCES.md`. The video builds run the second step themselves.

### Integration: ledger, verdict, page
- **One-command check of the core facts** (about 1 min; writes only to a temporary folder):
  ```bash
  .venv/bin/python -m beale.core_check
  ```
  It re-derives the cipher lengths, the end of Beale's numbering at 1312, B2 at 759 of 763 with its four misses, the counts of B1 numbers above 1312 and 1322, B1 part 1's alphabet run, B3's 2 repeated pairs, `M2_stats.json` and `B1_structure.json` byte for byte, the dating score and its sensitivity file, the ledger tallies, the page build and its script syntax, and the US spelling audit. Expect 15 lines of `ok` and exit 0.
- **Written, not computed:**
  - `results/acceptance_rule.md` (frozen policy);
  - `results/hypothesis_ledger.{md,json}` (compiled from the reports). Every row's status, basis and numbers were entered by hand, in the JSON, from its workstream report, and the history of each change is the git log of the file. The ledger `.md` counts and family tables are generated from the JSON rows, and they and the verdict's family table are checked by `.venv/bin/python -I beale/ledger_tables.py` (`--write` regenerates the JSON summary and the `.md` tables; without it the command exits 1 and lists any difference; 2026-12-09: consistent at 286 rows);
  - `results/final_verdict.md` (cites a results file for every number; only the unicity table's arithmetic, formula given there, was computed).
- **Page:**
  ```bash
  .venv/bin/python reports/artifact/make_data.py   # data/ciphers.json + data/derived/doi_beale.json -> reports/artifact/beale_data.json
  .venv/bin/python reports/artifact/build.py    # beale_template.html + beale_data.json -> reports/artifact/beale_ciphers.html and reports/beale_ciphers_page.html
  ```
  - Checked 2026-12-05: the build reproduces both HTML files byte for byte.
  - `beale_template.html` and `credits.json` were edited by hand and by agents.
  - `beale_data.json` is built by `make_data.py` (above). It holds B1, B2 (emended), B3 and the DoI words and letters. Its words and letters follow the photo-corrected numbering: words 640 and 680 are "He" and "of".
- **Videos:** the 2-minute and half-hour films with `reports/video/film.sh` (outside the command sandbox; steps in `reports/video/README.md`). Needs `ffmpeg`, ImageMagick, Node, a headless Chromium, `data/raw/video_tts/` and `data/raw/video_fonts/` (`MANIFEST.tsv` in each). `reports/video/make_data.py` checks its chart data against the published figures; `reports/video/FACTS.md` names the source of every number.

## 5. What cannot be reproduced exactly
- **Books and articles in copyright.** M8.21 and the photo collation need Viemeister (1997); M8.11 reviews the articles and web pages in rows S20–S29 of `data/SOURCES.md`.
- **The early (M1) web snapshots.** Their exact Wayback timestamps and page revisions were not recorded. The saved copies are checksummed, so use them.
- **Live services.**
  - The coverage-estimate sampling queries the Internet Archive search API and DECODE, so its random samples may differ today. Use `data/derived/m8_13`.
  - Google Books Ngram data may have changed. Use `data/derived/ngram_cache`.
- **The DECODE records behind H229.** They are private to their uploaders (`results/genuine_benchmarks.md`).
