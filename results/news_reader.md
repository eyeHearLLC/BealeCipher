Status: phase 1 done (2026-12-10). The gate is met by all three measured readers: Claude vision (0.92), Apple Vision (0.675) and Apple Vision with language correction (0.63), against tesseract's 0.085. No real cipher was scored; the band stays too weak to decide until a real pass. The pre-registration (commit 476e280) was committed before any reader other than tesseract was measured.

# M8.85 (H303): a different reader for the 1801-1810 Alexandria and Petersburg newspapers

## Question

M8.83 found that the archive's OCR of the 2,213 Alexandria and Petersburg issues is tesseract, and that a fresh tesseract pass is no better: 7.80 word-count events per 100 words (95% interval 6.92-9.00), projected natural B3 power 0.085 against the 0.50 a key scan needs. On M8.83's power curve the gate needs about 3 events per 100 words or fewer. Does any reader other than tesseract reach that on these pages? Phase 1 surveys readers, measures those that need no download on M8.83's held page images, and projects power. It downloads nothing and scores no cipher.

## Pre-registration

Written 2026-12-10, before any reader other than tesseract was measured. The machine-readable copy is `data/derived/news_reader/preregistration.json`.

**Inputs.** M8.83's 88 held page images (`data/derived/news_reocr/img/`, from the 22 approved zips). Nothing is downloaded.

**Windows.** 30 windows of 50 reference words: M8.83's 10 hand-checked windows (seed 883), and 20 more drawn by `default_rng([885, 1])` from the 75 other good 50-word windows of tesseract's column-order text (M8.44's `_good`). The draw is in `data/derived/news_reader/windows.json`. The 30 windows are all in the Richardson Jefferson reprint, in 5 issues (V0464, V0709, V1096, V1141, V1365), as are all of M8.83's good windows.

**Crops.** For each window, the lines of tesseract's column-order text (M8.83's `tess_cols` lines) that hold the window's aligned words, with one line of margin on each side. They are split into blocks of consecutive lines on one page whose x ranges overlap. Machine readers get the full-resolution crop (800 dpi). For viewing, the crop is resized to 1,500 px wide. The layout (which lines, in which order) is tesseract's, so the test is of reading, not of page layout.

**Readers measured (no download needed).**
- `claude_vision`: Claude (Opus 5.5) views the 1,500-px crop with the Read tool and transcribes each complete line as printed. Line-end hyphens and punctuation are kept, and the long s is written as s. The reading is blind: no reference text and no OCR text of the window is read before the crop is transcribed and the transcription saved. Image pixels, output characters and wall time are recorded.
- `apple_vision`: the macOS Vision framework (built in; `VNRecognizeTextRequest`, revision 3, accurate, en-US, language correction off) on the full-resolution crop. Lines are sorted top to bottom. It runs outside the command sandbox, like other GPU and Neural Engine work here.
- `apple_vision_lc`: the same with language correction on.

**Measure (M8.83's, by substitution).** The reader's lines replace the window's tesseract lines in the issue's text. The text is rebuilt exactly as M8.83 built it (M8.53's `repair_line_ends`, `ocr_running_text`, `norm_tokens`). A copy of M8.44's window loop (`_news_windows`) counts the 50 reference words from the drawn word, in the reprint segment that holds them. **Control:** substituting tesseract's own lines must reproduce M8.83's 30 stored window rows exactly.

**Statistics, per reader.**
- Rate: M8.44 word-count events (splits, merges, single drops and insertions, words in runs) per reference word, pooled over the 30 windows. Every window counts, whether or not it is good for the reader.
- Broad rate: the same plus `split_bad` and `merge_bad`, the events M8.83's hand check found M8.44 misses.
- Wrong-first-letter rate, event mix, and words read exactly.
- 95% intervals by bootstrap (2,000 resamples, seed 885) over windows (primary) and over issues.
- Paired ratio: reader events / tesseract events on the same 30 windows (M8.83's rows), with a paired window-bootstrap interval.
- **Gate rate** = the larger of the reader's pooled rate and 7.80% x the paired ratio. The second term corrects for the windows being a sample on which tesseract may do better or worse than its pooled 7.80%. Taking the larger is the conservative choice.

**Projection.** M8.83's `cmd_project` (M8.44's synthetic arm `m_syn`), copied into this module so that it writes here. The noise is the reader's gate rate, wrong-first-letter rate and event mix. Seeds are `default_rng([885, 3, reader, arm, trial])`. B3: 200 trials at rz >= **7.34** (the gate), also reported at 6.52 and 8.385, and 100 trials at the upper end of the window-bootstrap interval. B1 part 2: 200 trials at rz >= 7.77. The projection is run for every measured reader. Power intervals are Wilson 95%.

**Gate, per reader.** Projected B3 power (point estimate, rz >= 7.34, at the gate rate) of at least **0.50**. If a reader meets it, it is recommended for phase 2 (bulk images and a real scan, a separate yes, thresholds frozen first). If it needs a download, that download is proposed on a manifest. Below 0.50 the reader is not recommended, and the newspapers stay too weak to decide.

**Cost.** For each reader, seconds (and for Claude, tokens) per printed word on the 30 windows, scaled to all 2,213 issues (mean tesseract column-order tokens per issue x 2,213).

**Survey.** Readers that need a download (historical-print OCR models, local vision-language models, API vision models) are surveyed from their pages and metadata only: source, license, exact size, hardware, expected speed. They are not measured. Any recommended download goes on `data/raw/news_reader.planned_manifest.tsv`.

**Not done.** No download, no image sent to an outside service, no real cipher scored.

## Bottom line

- **Two readers that need no download clear the gate.** Read on M8.83's 30 windows (1,500 reference words) and scored with M8.83's measure, Claude vision (Opus 5.5, read blind) makes **1.40** word-count events per 100 words (95% interval 0.73-2.20). Apple Vision, built into macOS, makes **4.13** (3.07-5.14), and 3.73 (2.80-4.73) with language correction. Tesseract makes 7.20 on the same windows (7.80 over all its windows, M8.83).
- **Projected natural B3 power at rz >= 7.34** (gate 0.50): Claude vision **0.92** (184/200, 0.874-0.950). Apple Vision **0.675** (135/200, 0.607-0.736). Apple Vision with language correction **0.63** (126/200, 0.561-0.694). Tesseract was at 0.085 (M8.83).
- **Why Apple Vision passes above 3 events per 100 words.** M8.83's "about 3 or fewer" came from a power curve drawn at tesseract's 10.5% wrong-first-letter rate. Apple Vision gets the first letter wrong only 2.6-3.5% of the time, so the same events cost far less power. At the upper end of its rate interval it still projects 0.54 (no language correction) and 0.64 (with it).
- **B1 part 2 stays out of reach.** It projects at 0.065 for Claude (13/200) and 0.00 for Apple Vision (0/200 each) at rz >= 7.77.
- **Claude's remaining events are not reading errors.** Each of its 21 counted events falls where the reference and the page differ: the reference joins words or writes numbers as digits, or the page adds or drops a word. Four are tesseract noise just outside the crop. By eye, Claude itself split, joined, dropped or added no word. Its wrong-first-letter rate is 0.2%, against tesseract's 11.4%.
- **Apple Vision is the reader to use if a full pass is approved.** It is free, it keeps the images on this Mac, and it reads at about 0.2 s per column crop. All 25 million words would take about a day of recognition, plus decoding the pages. Claude reads better, but a full pass would mean sending all the page images to Anthropic's API, at about $1,500 (batch, Opus 5.5).
- **Caveats.** The 30 windows all come from 5 issues and one reprint, and every one is a window tesseract already reads well enough to align. The layout came from tesseract's lines. M8.44's synthetic arm has run more hopeful than natural trials before (M8.83: 0.085 synthetic, 0.02-0.065 natural). Phase 2 would need its own natural check and null on the new text.
- **Band: unchanged, too weak to decide,** until a real pass is run. A projection is not a scan.

## Measured readers

All four readers were scored on the same 30 windows (1,500 reference words; 5 issues; all in the Richardson Jefferson reprint). The tesseract row is M8.83's stored rows for these windows. The control reproduced all 30 of them by substitution.

| Reader | Events / 100 words | 95% interval (windows) | 95% interval (issues) | Broad rate (with bad splits and merges) | Wrong first letter | Ratio to tesseract (95%) | Gate rate |
|---|---|---|---|---|---|---|---|
| tesseract 5.5.5 (M8.83) | 7.20 | | | 12.87 | 11.35% | 1 | 7.80 (M8.83 pooled) |
| **Claude vision (Opus 5.5)** | **1.40** | 0.73-2.20 | 0.17-1.72 | 3.20 | 0.21% | 0.19 (0.10-0.32) | **1.52** |
| Apple Vision, no language correction | 4.13 | 3.07-5.14 | 1.33-5.32 | 7.27 | 3.49% | 0.57 (0.43-0.75) | 4.48 |
| Apple Vision, language correction | 3.73 | 2.80-4.73 | 1.17-4.43 | 6.93 | 2.64% | 0.52 (0.37-0.73) | 4.04 |

- **The gate rate** is the larger of the reader's own rate and 7.80% x its ratio to tesseract, as registered. For all three readers the ratio term is the larger: these 30 windows are a little easier for tesseract (7.20) than its pooled windows (7.80).
- **Event mix.** Tesseract's events are 63 splits, 42 merges and 3 insertions. Claude's are 11 splits, 3 merges, 1 drop, 3 in a drop run and 3 insertions, all at places where reference and print differ or outside the crop (below). Apple Vision's are mostly splits (36 of 62), which it makes inside words on damaged type.
- **The hand-checked windows and the 20 new ones agree.** Claude: 1.0 on the hand-checked 10, 1.6 on the new 20. Apple Vision: 3.4 and 4.5, and with language correction 3.4 and 3.9. Tesseract: 6.6 and 7.5.

### Where Claude's 21 events come from (checked after the transcription was saved)

| Kind | Events | Windows |
|---|---|---|
| The reference joins what the page prints as two words, or the reverse ("two thirds", "fellow citizens", "gun boats", "mean time", "able bodied", "sea port", "can not") | 8 | w02, w05, w10, w14, w25, w29 |
| The reference writes numbers as digits, which the tokenizer drops ("three hundred thousand", "thirteen millions"), or the tokenizer splits "21st" | 5 | w04, w25, w28 |
| The page adds or leaves out a word ("of Mississippi", "health, and congress", "for fair trial", "for the manning the") | 4 | w04, w15, w16, w17 |
| Tesseract's noise tokens just outside the crop (the window runs on past a blank patch to the next column, and those lines were not replaced) | 4 | w21 |
| Claude's own splits, merges, drops or insertions | 0 | |

M8.83's hand check found 30 reference-vs-print words in its 10 windows. These differences charge every reader the same, so they set a floor near 1 event per 100 words on this measure. Claude sits at that floor. Tesseract and Apple Vision are well above it.

## Projection (M8.44's synthetic arm, M8.83's code)

Found / trials, power and Wilson 95% interval. B3 thresholds: rz >= 7.34 (gate), 6.52 and 8.385. B1 part 2: rz >= 7.77, and 7.0 for context.

| Reader | Arm | Rate r | Wrong first letter | rz >= 7.34 (gate) | rz >= 6.52 | rz >= 8.385 | Key among candidates |
|---|---|---|---|---|---|---|---|
| **Claude vision** | B3, gate rate | 1.52% | 0.21% | **184/200 = 0.92 (0.874-0.950)** | 0.96 | 0.84 | 200/200 |
| Claude vision | B3, upper end | 2.20% | 0.21% | 91/100 = 0.91 (0.838-0.952) | 0.95 | 0.83 | 100/100 |
| **Apple Vision** | B3, gate rate | 4.48% | 3.49% | **135/200 = 0.675 (0.607-0.736)** | 0.785 | 0.425 | 191/200 |
| Apple Vision | B3, upper end | 5.14% | 3.49% | 54/100 = 0.54 (0.443-0.634) | 0.76 | 0.34 | 98/100 |
| **Apple Vision, language correction** | B3, gate rate | 4.04% | 2.64% | **126/200 = 0.63 (0.561-0.694)** | 0.785 | 0.455 | 193/200 |
| Apple Vision, language correction | B3, upper end | 4.73% | 2.64% | 64/100 = 0.64 (0.542-0.727) | 0.75 | 0.46 | 98/100 |
| tesseract (M8.83) | B3 | 7.80% | 10.54% | 17/200 = 0.085 (0.054-0.132) | 0.22 | 0.02 | 164/200 |

| Reader | B1 part 2, rz >= 7.77 | rz >= 7.0 |
|---|---|---|
| Claude vision (1.52%) | 13/200 = 0.065 (0.038-0.108) | 0.14 |
| Apple Vision (4.48%) | 0/200 = 0.00 (0.000-0.019) | 0.00 |
| Apple Vision, language correction (4.04%) | 0/200 = 0.00 (0.000-0.019) | 0.00 |
| tesseract (M8.83, 7.80%) | 0/200 = 0.00 | 0.00 |

- The two Apple Vision settings do not differ meaningfully: their power intervals overlap, and the setting with the lower rate projects slightly lower at 200 trials.
- What drives Apple Vision's pass is the first letter more than the event rate. M8.83's curve (wrong first letter 10.5%) leveled off near 0.6, but Apple Vision's wrong-first-letter rate is a third of that.
- B1 part 2 is short and its key is long, so even a nearly clean text gives little power (Claude 0.065). These newspapers cannot settle B1 part 2 with any reader measured here.

## Gate

**Met by all three measured readers.** Projected B3 power at rz >= 7.34 at the gate rate: Claude vision 0.92, Apple Vision 0.675, Apple Vision with language correction 0.63. The gate asks for 0.50. As registered, each reader that meets the gate is recommended for phase 2: bulk images and a real scan, which need a separate yes, with thresholds frozen first. Apple Vision needs no download. Claude needs no download, but it does need the images sent to an outside service, which is not approved. Nothing was fetched, no image left this Mac, and no real cipher was scored. B1 part 2 does not reach the gate with any reader.

## Survey of readers that need a download

Sizes come from metadata calls only (Hugging Face tree API, Zenodo records API, GitHub API, PyPI JSON, HEAD requests), made 2026-12-10 at least 1.1 s apart. Nothing was downloaded. The full table, with every file's URL and bytes, is `data/derived/news_reader/survey.json`. Speeds on this Mac (Apple M1 Max, 64 GB) are estimates unless marked measured. The full job is about 25 million words (11,315 per issue on average in tesseract's text, x 2,213), about 35-39 million output tokens for a vision model.

| Reader | Weights license | Download (bytes) | Runs on | Reads | Fit for 1800s roman type with long s | Whole job (estimate) |
|---|---|---|---|---|---|---|
| kraken 7.3 + CATMuS-Print Large | CC BY 4.0 (code Apache-2.0) | 22,874,456 model; kraken wheel 5,029,906; torch 127,321,431 | CPU; needs a Python 3.10 venv (coremltools has no 3.14 wheel) | lines (own segmenter) | print in 8 languages incl. English, 16th-21st c.; keeps the long s | 100-250 h |
| kraken + McCATMuS v1 | CC BY 4.0 | 16,173,802 | as above | lines | mixed print and handwriting | as above |
| Calamari 2.3.1 + antiqua_historical | MIT (models), GPL-3.0 (code) | 30,633,782 + TensorFlow 245,575,727 | CPU | lines, binarized | German and Latin Antiqua with long s (GT4HistOCR) | 30-90 h |
| tessdata_best eng | Apache-2.0 | 15,400,601 | CPU (tesseract installed) | page | modern fonts; the installed model is the fast one (4,113,088 bytes) | 2-4x tesseract |
| tessdata_best script/Latin, enm, lat | Apache-2.0 | 101,402,885 / 13,281,564 / 9,705,145 | CPU | page | long s not confirmed | |
| TrOCR large / base printed | not confirmed | 2,433,920,153 / 1,335,000,055 | PyTorch, MPS | lines | trained on receipts; poor fit | 170-550 h |
| PERO-OCR newspaper model 2022-09-26 | not stated | 363,408,419 | PyTorch | page (own layout) | poor microfilmed Czech newspapers | 300+ h |
| olmOCR-2-7B, MLX 4-bit | Apache-2.0 | 5,653,444,371 | MLX (GPU) | tiles | its card scores "Old Scans" 48.3 against 82.3 overall | 400-600 h |
| **Qwen3-VL-8B-Instruct, MLX 4-bit** | Apache-2.0 | **5,776,630,909** | MLX (GPU) | tiles | general model; card claims rare and ancient characters | 350-600 h |
| Qwen3-VL-4B, MLX 4-bit | Apache-2.0 | 3,109,729,929 | MLX | tiles | as 8B, smaller | about half of 8B |
| Qwen2.5-VL-7B, MLX 4-bit | Apache-2.0 | 5,653,491,418 | MLX | tiles | general model | ~500 h |
| PaddleOCR-VL 1.8, MLX 8-bit | Apache-2.0 | 1,100,315,011 | MLX | tiles | modern documents | 120-170 h |
| **GLM-OCR, MLX 8-bit** | MIT | **1,590,688,749** | MLX | tiles | modern documents; strong document benchmark | 120-170 h |
| DeepSeek-OCR-2, MLX 8-bit | Apache-2.0 | 4,037,073,194 | MLX | tiles | modern | |
| dots.ocr, MLX 8-bit | MIT tag plus a custom license file (not reviewed) | 4,426,941,756 | MLX | tiles | modern | |
| Nanonets-OCR2-3B, MLX 8-bit | not confirmed (base model non-commercial) | 4,632,524,502 | MLX | tiles | modern | |
| GOT-OCR 2.0, MLX 8-bit | Apache-2.0 | 689,047,130 | MLX | tiles | older (2024) | |
| Chandra, MLX 8-bit | modified OpenRAIL (not reviewed) | 9,871,839,360 | MLX | tiles | Qwen3-VL-8B tuned for documents | as Qwen 8-bit |
| Claude API (Opus / Sonnet / Haiku 5.5) | proprietary | none | remote | tiles | **Opus 5.5 measured here: 1.40** | batch, about a day |
| Gemini API, OpenAI API, Mistral OCR | proprietary | none | remote | tiles or pages | not measured | batch |

Software for any MLX model: mlx and mlx-metal 0.32.5 are already in `.venv`; mlx-vlm 0.8.4 and its 61 dependencies come to 116,584,590 bytes (resolved from PyPI metadata), for a separate venv so that the project's locked `.venv` is not changed. MLX jobs run outside the command sandbox.

API prices read by the survey on 2026-12-10 (per million input / output tokens; batch halves them): Claude Opus 5.5 $4 / $20, Sonnet 5.5 $2 / $10, Haiku 5.5 $0.10 / $0.50 ([pricing](https://platform.claude.com/docs/en/about-claude/pricing)); Gemini 3.6/3.8 Flash $0.75 / $3.75 until 2026-12-31; OpenAI gpt-6.2-sol $2 / $10; Mistral OCR 4.1 $4 per 1,000 pages.

No kraken print model trained on English of this period was found. The closest are CATMuS-Print and McCATMuS, which include some English.

## Cost of reading all 2,213 issues

Scaled from the 30 windows to all 2,213 issues: 11,315 words per issue on average (tesseract's column text of the 22 held issues), so about 25.0 million words on 8,852 pages. The images (352,960,619,781 bytes) are not on disk. At M8.83's polite fetch rate (0.61 MB/s) they would take about 161 hours to fetch. Fetching them is not approved.

| Reader | Measured on the 30 windows | All 2,213 issues | Money | Images leave this Mac |
|---|---|---|---|---|
| **Claude vision, Opus 5.5** (measured, passes) | 32 crops, 2,224 words in 144 s wall time; 48,690 image tokens (21.9 per word, at 1,500 px for a 2,950 px column); 1.41 output tokens per word | 0.49-0.55 billion image tokens (by page area or by words) and 39 million output tokens; about 450 h if run one request at a time; through the batch interface each batch returns within a day | about $2,970 standard, **about $1,490 batch** | yes |
| Claude Sonnet 5.5 / Haiku 5.5 (not measured) | | the same tokens | about $743 (Sonnet) and $37 (Haiku), batch | yes |
| **Apple Vision** (measured, passes; with or without language correction) | 0.21 s per crop warm (0.003 s per word); 54 s to load the model once | about 21 h of recognition, plus decoding and tiling 8,852 JP2 pages (M8.83: about 25 s a page for tesseract, decode included) | none | no |
| Qwen3-VL-8B, MLX 4-bit (not measured; download 5.78 GB) | | estimate 350-600 h on the M1 Max (about 39 million output tokens at 25-35 tokens/s, plus image prefill) | none | no |
| GLM-OCR, MLX 8-bit (not measured; download 1.59 GB) | | estimate 120-170 h | none | no |
| tesseract 5.5.5 (M8.83; fails) | | about 60 h (25 s a page) | none | no |

Every Claude figure is a projection from 1,500 words. The token count assumes the page is read at the same scale as the crops (0.525 of 800 dpi, about 420 dpi), in tiles. The local-model hours are the survey's estimates rescaled to 25 million words. Prices are those the survey read on 2026-12-10.

## Recommended downloads (planned, not fetched)

Apple Vision passes without any download, so no download is needed for phase 2. The manifest is an option, not a requirement. A local vision model might match Claude's reading without sending images out. `data/raw/news_reader.planned_manifest.tsv` lists 86 files, **7,483,904,248 bytes** in all, with URLs pinned to a revision, exact sizes, licenses and, for the wheels, sha256:

| Group | Files | Bytes | License | Why |
|---|---|---|---|---|
| Qwen3-VL-8B-Instruct, MLX 4-bit (mlx-community, revision defcdea) | 15 | 5,776,630,909 | Apache-2.0 | the strongest general local vision model that fits in 64 GB; would show whether a free, private reader comes near Claude's 1.4 |
| GLM-OCR, MLX 8-bit (mlx-community, revision 350a346) | 9 | 1,590,688,749 | MIT | a small document-OCR model, 3-4x faster |
| mlx-vlm 0.8.4 and its dependencies (PyPI) | 62 | 116,584,590 | MIT, Apache-2.0, BSD and others (per file) | the runtime, in a separate venv |

If approved, a phase 1b would use the same 30 windows, crops and measure, with a pre-registration committed first, and run each model outside the sandbox. Kraken and the tesseract variants are not recommended. Their models are not trained on this kind of English print, and these results show that splitting and joining words, together with the first letter, is what costs power, not letter recognition in general.

## What is still needed

1. **Phase 2 with Apple Vision** (no download of software, images stay local). This needs the page images: 352,960,619,781 bytes for all 2,213 issues (about a week at M8.83's polite rate), or 19,724,314,673 bytes for the 135 issues that reprint a reference text, as a natural-trial pilot first. Neither is approved. Phase 2 would also need a layout step (tesseract's segmentation, about 25 s a page, or Apple Vision's own boxes fed to M8.53's column reader), its own natural check and null, and thresholds frozen before any real cipher is scored.
2. **Whether Claude should read any of the newspapers.** It reads best (1.4, essentially the reference-vs-print floor), but that means sending page images to Anthropic's API, which is not approved. All issues: about $1,500 batch (Opus 5.5). A pilot of Sonnet or Haiku on the same 30 windows would cost a few cents and show whether a cheaper model is enough.
3. **Optionally, the local-model download** in `data/raw/news_reader.planned_manifest.tsv` (7.48 GB) for a phase 1b.

## Deviations from the pre-registration

1. **Segment for counting (found by the first measure run).** The registered measure finds the reprint segment that holds the window in the reader's text. In 6 of 30 windows the reader's cleaner text made M8.44's `find_reprints` cut the reprint into different clusters, so no single segment held the window. The first run counted those windows as having no events (a bug that flattered every reader: Claude 1.00, Apple Vision 3.87 and 2.93). The fix, applied to all readers alike, counts each window in M8.83's own segment for it, keeping its start and reference range and moving its end by the change in token count. The two texts differ only in the replaced lines, so this is the substitution as registered. With the fix all 30 windows align for every reader. The first run's figures are kept in `data/derived/news_reader/superseded/`. Its projection for Claude (B3 0.905 at r = 1.08%) is superseded too.
2. **Crops of window w00 overlap.** Tesseract split one printed line across two of its lines with a stray mark between them, so the window's lines fell in three blocks, two of which show the same printed line. Claude transcribed that line once. Apple Vision read both crops and so read the line twice. It still scored 0 counted events in w00, the window in which the paper leaves out 26 reference words and every reader gets about 10 uncounted bad merges.
3. **Apple Vision's first call** took 54 s (model loading). The cost uses the warm median.
4. **Line-end words.** Where the gutter cut off the first letters of lines (V1365) or a hyphen was too faint to see, Claude wrote the word it could read ("course" for "ourse", "rea-" before "dily"). This is reading, and it is what a production run would do. Apple Vision wrote what it saw.

## Files

- Code: `beale/m885_news_reader.py` (`draw`, `crops`, `control`, `measure`, `project`, `cost`, `report`), `beale/m885_vision.swift` and `beale/m885_vision.sh` (Apple Vision, run outside the sandbox), `beale/m885_project.sh` (projection arms, one process).
- `results/news_reader.json`: every figure above, the pre-registration, the per-window counts for each reader.
- `data/raw/news_reader.planned_manifest.tsv`: the recommended downloads (nothing fetched).
- `data/derived/news_reader/` (untracked, except the files committed by force): `preregistration.json`, `windows.json`, `crops.json`, `crops/` (full resolution) and `view/` (1,500 px), `read/` (each reader's lines; Claude's timing log), `control.json`, `measure.json`, `proj_*.jsonl`, `cost.json`, `survey.json`, `superseded/`.
