### Candidates by stratum and what happened to them

| Target | Stratum | books | listed | no stream | refined | reproduced the scan's z | not reproduced |
|---|---|---|---|---|---|---|---|
| B3 | short | 54 | 267 | 0 | 267 | 267 | 0 |
| B3 | mid | 1,270 | 7,443 | 0 | 7,443 | 7,443 | 0 |
| B3 | large | 2,290 | 13,677 | 12 | 13,665 | 13,659 | 6 |
| B3 | untestable | 1 | 3 | 0 | 3 | 3 | 0 |
| B1_part2 | short | 77 | 447 | 0 | 447 | 447 | 0 |
| B1_part2 | mid | 1,105 | 6,507 | 0 | 6,507 | 6,507 | 0 |
| B1_part2 | large | 2,290 | 13,677 | 12 | 13,665 | 13,659 | 6 |
| B1_part2 | untestable | 1 | 3 | 0 | 3 | 3 | 0 |

### Gain against M8.52's threshold (scored candidates only)

| Target | Stratum | scored | gain q50 / q99 / q99.9 | null q99 / q99.9 (M8.52) | **max gain** | **threshold** | max / threshold | at or above 2.5 | at or above threshold | expected flags |
|---|---|---|---|---|---|---|---|---|---|---|
| B3 | short | 267 | 0.98 / 2.616 / 2.806 | 2.416 / 3.153 | **2.8061** | **6.512** | 0.431 | 4 | 0 | 1e-05 |
| B3 | mid | 7,443 | 0.634 / 1.662 / 2.332 | 1.707 / 2.111 | **2.8693** | **4.548** | 0.631 | 4 | 0 | 0.0002 |
| B3 | large | 13,659 | 0.503 / 1.51 / 1.844 | 1.466 / 1.811 | **2.2858** | **3.873** | 0.59 | 0 | 0 | 0.00037 |
| B1_part2 | short | 447 | 0.415 / 1.81 / 2.236 | 1.803 / 2.409 | **2.4536** | **5.503** | 0.446 | 0 | 0 | 1e-05 |
| B1_part2 | mid | 6,507 | 0.188 / 1.264 / 1.698 | 1.271 / 1.712 | **2.2684** | **4.102** | 0.553 | 0 | 0 | 0.00018 |
| B1_part2 | large | 13,659 | 0.096 / 1.057 / 1.418 | 1.028 / 1.447 | **1.7019** | **3.549** | 0.48 | 0 | 0 | 0.00038 |

### Restated coverage of the K = 0 refinement

Covered = refined by the stored run, or refined here with the scan's z reproduced (untestable books under 30 starts included: they are refined, never scored).

| Target | shortlist (family K) | refined by the stored run | listed here | refined here and reproduced | of which untestable (under 30 starts) | not reproduced | no stream | **covered in all** | **share** | not covered |
|---|---|---|---|---|---|---|---|---|---|---|
| B3 | 369,773 | 348,383 | 21,390 | 21,372 | 3 | 6 | 12 | **369,755** | **99.995%** | 18 |
| B1_part2 | 361,453 | 340,819 | 20,634 | 20,616 | 3 | 6 | 12 | **361,435** | **99.995%** | 18 |
