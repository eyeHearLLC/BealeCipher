# American State Papers second scans (M8.71, H289)

Status: done (2026-12-08). Phase 1 manifest approved; the coordinator fetched the 12 files; phase 2 measured the two-scan OCR rates (rule frozen a0bcdbf before measuring, results f0271cb). Sections below headed phase 1 are kept as written.

## What was done

For the 12 American State Papers volumes whose OCR rate is unmeasured (llsp011, 012, 013, 015, 019, 020, 021, 025, 026, 027, 031, 034; first scan: Library of Congress `tile.loc.gov`, the Hein 1998 reprint), I searched the Internet Archive (`identifier:americanstatepap*`, `americanstatepa_*`, `sim_american-state-papers*`, a title query) and identified which item is a second scan of each. The items are the University of Pittsburgh Library System scans of the original Gales and Seaton printing (1832 to 1834), so the second scan is of a different physical copy and edition (the LOC copy is a 1998 reprint); edition differences sit inside the rate, as in M8.37 and M8.44.

Identification rests on three checks: (1) item metadata (title, volume, date, publisher); (2) a range-limited read of the first 40 kB of each item's `_djvu.txt` (title page and table of contents give class and volume); (3) the share of the 4-word shingles of that opening text found in the LOC text of the same volume (45% to 86%, from OCR noise and reprint differences; no other pairing was tested for the match, the class and volume come from the title page). Sizes are exact: the HEAD `Content-Length` equals the metadata size for all 12.

## Manifest (awaiting approval)

| Volume | Content | Internet Archive item | File | Bytes | TOC 4-gram overlap |
|---|---|---|---|---|---|
| llsp011 | Class III Finance vol. III | `americanstatepap03unit` | `americanstatepap03unit_djvu.txt` | 5,533,701 | 73% |
| llsp012 | Class III Finance vol. IV | `americanstatepap_k04unit` | `americanstatepap_k04unit_djvu.txt` | 5,349,178 | 84% |
| llsp013 | Class III Finance vol. V | `americanstatepap_j05unit` | `americanstatepap_j05unit_djvu.txt` | 7,158,784 | 60% |
| llsp015 | Class IV Commerce and Navigation vol. II | `americanstatepap_h02unit` | `americanstatepap_h02unit_djvu.txt` | 3,814,944 | 86% |
| llsp019 | Class V Military Affairs vol. IV | `americanstatepap_r04unit` | `americanstatepap_r04unit_djvu.txt` | 5,545,388 | 75% |
| llsp020 | Class V Military Affairs vol. V | `americanstatepap_p05unit` | `americanstatepap_p05unit_djvu.txt` | 4,583,908 | 70% |
| llsp021 | Class V Military Affairs vol. VI | `americanstatepap_s06unit` | `americanstatepap_s06unit_djvu.txt` | 6,532,242 | 74% |
| llsp025 | Class VI Naval Affairs vol. III | `americanstatepap_d63unit` | `americanstatepap_d63unit_djvu.txt` | 4,567,363 | 68% |
| llsp026 | Class VI Naval Affairs vol. IV | `americanstatepa_e64unit` | `americanstatepa_e64unit_djvu.txt` | 5,110,756 | 76% |
| llsp027 | Class VII Post Office Department | `americanstatepa_f01unit` | `americanstatepa_f01unit_djvu.txt` | 2,536,978 | 85% |
| llsp031 | Class VIII Public Lands vol. IV | `americanstatepap04unit` | `americanstatepap04unit_djvu.txt` | 6,301,382 | 53% |
| llsp034 | Class VIII Public Lands vol. VII | `americanstatepap87unit` | `americanstatepap87unit_djvu.txt` | 4,583,565 | 45% |

Total: 61,618,189 bytes (61.6 MB) in 12 files. Full URLs, SHA-1 values and license notes: `data/raw/asp_ocr.planned_manifest.tsv`. License: public domain (published 1832 to 1834); the items carry no license URL.

## Notes

- Every one of the 12 volumes has a second scan; none is missing.
- Not usable as second scans: the five `americanstatepap00gree*` items (Finance vols. I to V, a 1998 reprint, the same edition as the LOC copy) return HTTP 401 on download (lending-restricted), and the `sim_american-state-papers_*` items are Readex serial-set indexes and partial issues, not full volumes.
- Identifier pitfalls: `americanstatepap_*unit` identifiers do not encode class and volume reliably (for example `_o03unit` is Foreign Relations III, `_q03unit` Military Affairs III, `_d63unit` Naval Affairs III); the pairing above comes from the title pages.
- Two volumes (`llsp015`, `llsp027`) needed repeated metadata requests because the metadata response was cut off; the sizes come from HEAD requests.
- Phase 2 (after approval): fetch the 12 files, align each against its LOC text with M8.37's aligner, and report a two-scan rate (halved, as M8.44 did).

## Requests

About 310 requests to archive.org, at least 1 s apart, TLS on, User-Agent `research-metadata-check`, no personal details. Evidence: `data/raw/asp_ocr.identification.json`; code: `beale/m871_manifest.py`.

## Phase 2 frozen rule (written and committed before any volume was measured)

Status of the phase 2 section: rule frozen, measurement not yet run. The coordinating session fetched the 12 files 2026-12-08; catalog row S82; sizes and SHA-1 match the manifest.

**What is measured.** For each of the 12 volumes, the LOC text (`data/raw/period_web/W005/llspNNN.text.txt`, first scan, the 1998 Hein reprint) and the Internet Archive text (second scan, the 1832-34 printing) are tokenized as M8.37 does (`m6_keysearch.tokenize`, `edition_drift.match_keys`, `word_initials`), and the whole of each is aligned with `m837_period_web.measure_seq` (5-gram anchors, k = 6, stretches kept when at least 80% of their words sit in matched runs, `MIN_SEG_RUNS`). Pair rate: events per word `r_pair` (changes of the running word offset between the two scans) and wrong first letters `g_pair`.

**Two-scan rate.** As M8.44 did (`m844_virginia_imprints.rates`, basis "two scans of one edition, halved"): the volume's rate is `r = r_pair / 2` and `g = g_pair / 2`. The unhalved pair rate is also reported, as an upper bound on either scan's own rate.

**What the halving assumes, and what sits inside the figure.** The two scans make independent errors at about the same rate. Two things break that: (1) the 1998 reprint is a photographic copy of the 1832-34 pages, so a misprint, a damaged letter or a ruled-line artifact that both scans read the same way is not an event, and the halved rate is then too low; (2) a volume where one scan is much cleaner than the other is overstated for the clean one and understated for the other, but the pooled row rate is unaffected to first order. Reprint-versus-original differences (a different physical copy, different page images, the Hein front matter and page headers) are inside the pair rate, so they are inside the halved rate too. No text is aligned that the second scan does not hold.

**Measured.** A volume counts as measured when at least 1,000 words align (`MIN_MEASURED_WORDS`, as in M8.37, M8.44 and M8.66). Words are weighted as in M8.66: the row's pooled rate weights each volume by its aligned words, and the share of the row's words weights by the volume's words in the LOC text.

**Row result and closure line (no new threshold).** The American State Papers row (W005, 38 volumes) takes the 26 earlier measured rates (M8.37 and M8.66, single-scan against clean reprints; aligned stretches are quoted documents) and these 12. The closure rule is the one in `results/gaps.md`: at least 80% of the row's words in measured texts and a pooled rate of 1.25% or less. Both readings are reported: (a) share of words in measured volumes of any basis; (b) share of words in volumes measured against a clean reprint, with the two-scan volumes counted as a separate basis; and the share of words in volumes whose own rate is 1.25% or less. No band is moved by this workstream; the coordinating session decides what changes in the ledger, verdict and page.

**Limits stated in advance.** No planted control is run: this is a measurement of a noise rate, not a test of a hypothesis against the ciphers, and no cipher is scored. The halving is not validated against a volume that has both a clean reprint and two scans (the fetch was limited to these 12). The M8.44 matcher controls are not rerun at the new rates.

## Phase 2 result

Status: measured (rule frozen and committed in a0bcdbf first). No band is moved here; the coordinating session integrates.

Two-scan rate per volume (LOC reprint scan against the Internet Archive scan of the 1832-34 printing; whole volume aligned; rate halved as M8.44 did):

| Volume | Words in LOC text | Aligned words | Share aligned | Pair events per word | Halved rate (events per word) | Pair wrong initials | Halved wrong initials |
|---|---|---|---|---|---|---|---|
| llsp011 | 683,903 | 612,187 | 90% | 1.19% | **0.60%** | 3.06% | 1.53% |
| llsp012 | 823,101 | 594,223 | 72% | 0.64% | **0.32%** | 2.74% | 1.37% |
| llsp013 | 1,023,793 | 824,596 | 81% | 0.49% | **0.24%** | 2.10% | 1.05% |
| llsp015 | 392,608 | 282,321 | 72% | 1.63% | **0.81%** | 4.38% | 2.19% |
| llsp019 | 809,707 | 563,482 | 70% | 0.77% | **0.39%** | 3.27% | 1.63% |
| llsp020 | 757,587 | 488,631 | 64% | 0.61% | **0.31%** | 2.57% | 1.28% |
| llsp021 | 999,680 | 724,911 | 73% | 1.22% | **0.61%** | 4.15% | 2.07% |
| llsp025 | 883,163 | 368,009 | 42% | 1.64% | **0.82%** | 7.50% | 3.75% |
| llsp026 | 903,832 | 523,893 | 58% | 1.41% | **0.70%** | 5.23% | 2.61% |
| llsp027 | 301,107 | 260,001 | 86% | 1.43% | **0.71%** | 3.75% | 1.88% |
| llsp031 | 916,420 | 784,706 | 86% | 1.41% | **0.70%** | 5.34% | 2.67% |
| llsp034 | 779,277 | 141,863 | 18% | 1.92% | **0.96%** | 8.81% | 4.40% |

All 12 volumes align over 141,863 to 824,596 words (far above the 1,000 needed) and all 12 halved rates are between 0.24% and 0.96%, so each is at or under 1.25%. Alignment covers 18% (llsp034) to 90% of a volume's words; the rest is stretches the aligner does not anchor (tables, lists, pages one scan lacks), so a rate describes the aligned stretches.

**American State Papers row (W005, 38 volumes, 33,265,798 words).**

| | Before (26 volumes measured) | After (38 volumes measured) |
|---|---|---|
| Pooled events per word, weighted by aligned words (M8.66's convention) | 1.23% | **0.57%** (the 12 new volumes carry 95% of the aligned words: they align whole volumes, the 26 earlier ones align quoted documents) |
| Pooled events per word, weighted by each volume's words | not computed | 1.03% |
| Pooled wrong first letters | 2.78% | 2.02% |
| Share of the row's words in measured volumes, any basis | 72.2% | **100%** |
| Share of the row's words in volumes measured against a clean reprint | 72.2% | 72.2% (the 12 new ones are two-scan, not clean-reprint) |
| Share of the row's words in volumes whose own rate is 1.25% or less | 40.7% | **68.4%** |

**Is the closure line reached?** The line in `results/gaps.md` is at least 80% of the row's words in measured texts and a pooled rate of 1.25% or less.

- **On M8.44's convention** (a two-scan rate, halved, counts as measured, as it did for the Virginia books): yes on the words (100% of the row's words are in measured volumes) and yes on the pooled rate (0.57% by aligned words; 1.03% by volume words; both under 1.25%).
- **On the strict reading** (at least 80% of words measured against a clean reprint): not reached, 72.2% as before; the two-scan volumes are a different basis.
- **On the per-volume reading** used for the Virginia book groups (at least 80% of words in volumes whose own rate is 1.25% or less): not reached, 68.4%. The shortfall is the 12 earlier volumes over 1.25% (llsp001, 002, 006, 009, 010, 014, 016, 017, 023, 028, 029, 037; 10,497,439 words), not the new ones.
- **Sensitivity, unhalved pair rates** (an upper bound on either scan's own rate, since shared errors would make the halving too kind): pooled row rate 1.09%, still under 1.25% by aligned words; 6 of the 12 volumes exceed 1.25% alone (llsp015, 025, 026, 027, 031, 034), and the share of words in volumes at 1.25% or less falls to 55.9%.

**What these rates cannot tell.** The halving is an assumption (independent errors, equal rates), not a measurement, and it is not checked on a volume that has both a clean reprint and two scans. The reprint is a photographic copy of the 1832-34 pages, so errors common to both scans (a damaged letter, a misprint in the original, a ruled line) cost no event and push the halved rate down; the Hein front matter and page headers, a different physical copy and the different scan quality push the pair rate up and are inside it. The 12 new volumes are the long list-and-table volumes that M8.66 expected to look worst; their two-scan rates are not lower than the quoted-passage rates because the volumes are cleaner, but because they average over the whole volume, tables included, and are halved. The matcher controls were not rerun at the new rates.

**Files.** `beale/m871_measure.py` (`align`, `aggregate`), `data/derived/asp_ocr/align.jsonl` and `aggregate.json` (untracked), `results/asp_ocr.json`.
