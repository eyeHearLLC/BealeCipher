Status: gate NOT met (2026-12-08): held-out natural B3 power 13/200 = 0.065 against the 0.50 needed; stopped before stage B; no real cipher scored. Band: too weak to decide.

# M8.64 (H282): the Alexandria and Petersburg newspapers with word repair and a matcher that re-syncs at column breaks

## Bottom line

- **Gate not met.** On the 67 held-out issues, natural B3 power with dictionary-repaired text and a matcher that may jump at column breaks is **13/200 = 0.065** (95% interval 0.038-0.108) at rz >= 8.385, the value the pre-registered threshold rule gives on the pooled null of 810 unit scans; the freeze fixed the rule, and the development null of 408 scans had given 8.072 (M8.53: 4/200 = 0.02 at 7.34). The gate asks for 0.50. Stage B (the real B3, B1 and B1 part 2) was not started; no cipher was scored.
- **No threshold rescues it.** Even at M8.44's 6.52 the count is 21/200 = 0.105, and the key is recovered at any rz (a candidate decoding at least 25% of the plaintext) in only 44/200 trials. The ceiling set by the text, not by the threshold, is far under the gate.
- **The two repairs help, a little.** Repair of the words took the event rate in the aligned windows from 7.28% to 6.82% and the wrong-first-letter rate from 9.18% to 8.83%; the jump move raised the trials found at rz 8 or more from 11 to 16 (of 200). Neither is near what the gate needs; the events that remain are the OCR's own splits (3.49%) and merges (2.72%) that the lexicon cannot tell from words.
- **Band if the workstream stops here: too weak to decide** for B3, and with it for B1 and B1 part 2 (longer keys, same text). The gate decision is the coordinator's to record.

## Question

M8.53 rebuilt the printed column order of the 135 pilot issues and found natural B3 power 0.02; it named two things that might raise it: a dictionary repair of the OCR words (91% of the remaining events are splits and merges) and a matcher that survives the 100 to 300 words the OCR loses at the foot and head of columns. M8.64 builds both and reruns the gate (natural B3 power at least 0.50 on the held-out half) before any cipher is scored.

## Design

- **Text.** M8.53's `columns_fix` reader on the same 135 pilot issues and the same split (68 development, 67 held out), with a break line between columns and at the end of each page, so that column breaks are positions in the word stream (about 21 per issue). The tokens are then repaired against the project's lexicon (`data/derived/doi_printings/lexicon.txt`; words of one to three letters are taken from a hand list of English short words, since the lexicon holds every two-letter string): (1) two neighbors that are not both words and run together into a word of five letters or more are merged; (2) a non-word of five letters or more that is a function word (of, the, and, ...) plus a word of three letters or more is split; (3) a non-word whose first letter, replaced by one of its OCR confusions (M8.8's table plus the long s), gives exactly one dictionary word, gets that letter. Nothing crosses a column break; hyphenated tokens are left alone. Over the 135 issues (hyphen convention hs1): 1,561,318 tokens, 13,648 merges, 7,652 splits, 27,877 first letters restored, 1,555,322 tokens after.
- **Matcher.** M8.8's offset-profile matcher (iterated conditional modes with an exact Viterbi step, `beale/newspapers.py`, imported) with one added move: the offset may change by any amount within +-150 words for a fixed cost J = 20 (a unit slip costs 8, a decade slip 30), but only at a key position whose text position lies within 40 words of a column break. Everything else, including the statistic (z_ref, robust z across the windows of a unit) and the scan (best exact-count start per window of 60 starts, units of M8.44), is M8.8's. The step is unbanded here (a jump may land anywhere); the Viterbi bootstrap uses two step costs (6, 14) and 12 iterations, to keep the run to hours.
- **Development.** On the 68 development issues: 100 natural trials (M8.53's seeds and ciphers) for six variants, and a dev null of 408 unit scans for three of them.

| Variant | key recovered at any rz | rz >= 6 | rz >= 7 | rz >= 8 | dev null threshold | found at it |
|---|---|---|---|---|---|---|
| raw_J0 | 51 | 25 | 19 | 7 | - | - |
| rep_J0 | 52 | 24 | 16 | 11 | 11.573 | 1 |
| rep_J20 | 48 | 29 | 24 | 17 | 8.072 | 16 |
| rep_J30 | 46 | 30 | 20 | 16 | 13.151 | 0 |
| rep_J50 | 46 | 28 | 20 | 13 | - | - |
| rep_J30_W120 | 45 | 28 | 21 | 15 | - | - |

  (J0 = no jump; raw = M8.53's text; rep = repaired; trials out of 100. The dev nulls are small, so the fitted thresholds scatter (8.1, 11.6, 13.2); the choice, `rep_J20`, rests on the counts at fixed rz and on its own threshold.)

## Pre-registration (frozen 2026-12-08 00:07, before the held-out half is scored)

- **Text.** M8.53's column-order reader (columns_fix, its 135 pilot issues, its development and held-out halves unchanged), plus a dictionary repair of the tokens: two neighbors that are not both words but form one are merged; a non-word that is a function word plus a word is split; a misread first letter is restored where exactly one confusion makes a word. Column breaks are kept as positions.
- **Matcher.** M8.8's offset-profile matcher with one added move: the offset may jump by any amount within +-150 words at a fixed cost J = 20 (a unit slip costs 8), only where the key's text position lies within 40 words of a column break. Chosen on the development half (100 natural trials, 3 variants of J, a 120-word window, repaired against raw text, and a dev null of 408 unit scans each); details in `data/derived/news_repair/frozen.json`.
- **Gate.** Held-out natural B3 power (M8.53's 200 trials, same ciphers, same starts, found = a candidate decoding at least 25% of the plaintext with rz at or above the threshold) of at least 0.50. Below that: stop, band too weak to decide, no cipher is scored.
- **Threshold.** The larger of the GPD upper 95% value at family-wise alpha = 0.01 over K = 744,272 and the null's own maximum, from synthetic B3-shaped ciphers (3 per unit, both hyphen conventions) scanned over all 135 pilot issues with this text and matcher.
- Code hash and every setting: `data/derived/news_repair/frozen.json` (committed by force).

- Committed as 81fa6e2 before the held-out natural arm and the held-out null were run.

## Result

**Null (all 135 pilot issues, both hyphen conventions, 3 synthetic B3-shaped ciphers per unit; no real cipher).** 810 unit scans, 134,619 candidates. GPD above the 99th percentile, alpha = 0.01 over K = 744,272: point 7.18, upper 95% 8.39; the null's own maximum rz is 7.38; five highest unit maxima [7.376, 7.052, 5.737, 5.638, 5.486]. **Threshold rz >= 8.385** (M8.53: 7.34; M8.44: 6.52). The jump move lets the matcher fit chance better too: the null's maximum rose from 5.51 (M8.53) to 7.38.

**Natural control, held-out half (the gate).** 200 trials, M8.53's seeds, ciphers and starts; the key sits in 11 eligible issues. Found = a candidate decoding at least 25% of the plaintext with rz at or above the threshold.

| Text and matcher | Found at 8.385 (95% interval) | at 6.52 | at 7.0 | at 8.0 | Key recovered at any rz | Median rz of recovered keys |
|---|---|---|---|---|---|---|
| **repaired text, jump matcher (the gate)** | 13/200 = 0.065 (0.038-0.108) | 21/200 | 19/200 | 16/200 | 44/200 | 6.448 |
| raw text, jump matcher | 9/200 = 0.045 (0.024-0.083) | 17/200 | 17/200 | 13/200 | 40/200 | 6.239 |
| repaired text, plain matcher | 9/200 = 0.045 (0.024-0.083) | 20/200 | 17/200 | 11/200 | 67/200 | 4.769 |
| raw text, plain matcher (the text of M8.53, unbanded step) | 11/200 = 0.055 (0.031-0.096) | 20/200 | 18/200 | 11/200 | 62/200 | 5.249 |

The gate row finds keys only in 3 of the 11 issues (V0410 7/20, V2332 4/14, V1096 2/13); in the other 8 no trial is found. The trials within an issue share its pages, so the interval, which treats them as independent, is too narrow. The three ablation rows are descriptive and were not used for any choice.

**Order and events (held-out, against the reference each issue reprints).** Longest stretch 1,485 words, 10.1% of reference words in stretches of 975 or more (raw: 10.4%); events per aligned word 6.82% (raw 7.28%); words read exactly 63.9% (raw 63.0%). Development half: events 6.76% (raw 7.46%).

## Band

| Cipher | Band | Why |
|---|---|---|
| B3 | **too weak to decide** | Gate not met: natural power 0.065 (0.038-0.108); the control is found in under 0.50 of trials, so a stage-B pass would have the same blind spot. Not scored. |
| B1, B1 part 2 (`B1[206:]`, also `B1[207:]`) | not scored | Longer keys than B3, same text, so no more power than B3's; stage B was not started. |

Coverage: the 135 pilot issues' repaired text; hyphen conventions hs1 and hs2 for the null, hs1 for the natural arm; B3's key span (975 words); the 2,078 issues of tier rest were not read.

## Deviations from the brief and from M8.53

1. The step of the matcher is unbanded, and the jump variants use two Viterbi bootstrap step costs and 12 iterations (M8.8: banded at 8, four step costs, 30 iterations). The plain-matcher rows use M8.8's step costs and 30 iterations but are unbanded too, so `raw_J0` is not M8.53's matcher exactly (it finds 0.055 where M8.53 found 0.02; the thresholds differ).
2. Null: 3 synthetic ciphers per unit (M8.53: 5), 810 unit scans (M8.53: 1,350), so the GPD upper bound is noisier. Thresholds are the larger of the GPD upper 95% value and the null maximum, as in M8.53.
3. A word hyphenated across two columns is no longer joined (the break line sits between the pieces); M8.53's reader joined it.
4. The hand list of short English words and the first-letter confusion table (M8.8's plus a few pairs) were set by me, not fitted; the repair was not tuned on held-out data.
5. Development tuning used a small dev null (408 scans per variant); the frozen choice follows the counts at fixed rz, not only the scattered thresholds.
6. No download, no cipher scored, tier rest unread.

## What would change the verdict

- The key is recovered at all in only 44 to 67/200 trials, and at rz 8 or more in at most 16. A text with a much lower event rate (a re-OCR of the page images, about 240 MB per issue, not proposed) is the one thing that moves that ceiling.
- A matcher that does not need the whole 975-word span: B3 is searched as one unit, and any scheme that scores pieces of a key lying in one column would need its own null and control and a lower family cost.

## Files

- Code: `beale/m864_news_repair.py` (`streams`, `freeze`, `natural`, `null`, `events`; run as `.venv/bin/python -I beale/m864_news_repair.py <command> [--part i/2]`).
- `results/news_repair.json` (every figure above); `data/derived/news_repair/` (untracked except `frozen.json`): streams, `natural_*.part*.jsonl`, `null_*`, `events_*`, `summary.json`, `run.log`.
- To reproduce: `streams`, then `natural --half dev --n 100 --tag _tune --variants raw_J0,rep_J0,rep_J20,rep_J30,rep_J50,rep_J30_W120`, `null --half dev --variant rep_J20 --rounds 3` (and the other two), `freeze`, `natural --half held --n 200 --variants rep_J20,raw_J0,rep_J0,raw_J20`, `null --half held --variant rep_J20 --rounds 3`, `events --half held`, `events --half dev`.
