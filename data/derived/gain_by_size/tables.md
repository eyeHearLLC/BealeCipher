### Reproduction of the audit's figures (my module, stored data)

| Figure | Audit | Mine |
|---|---|---|
| B3 stored K = 0 candidates with gain >= 2.5 | 48 | 48 |
| expected by the pooled fitted tail | 11.8 | 11.84 |
| of the 48, in books under 1,000 starts | 39 | 39 (own stat's start count; 39 by the hyphen-as-one count) |
| stored flags at the pooled threshold, B3 / B1 part 2 | 0 / 5 | 0 / 5 |
| edition-drift power, same copy / prose / slips 0.062, B3 / B1 part 2 | 0.75 / 0.36 | 0.752 / 0.359 |
| edition-drift power, period edition / names / slips 0.062 | 0.44 / 0.07 | 0.444 / 0.065 |

Family sizes: scan shortlist {'B3': 369773, 'B1_part2': 361453} (stored {'B3': 369773, 'B1_part2': 361453}); refined in the stored file {'B3': 348383, 'B1_part2': 340819}.

### Strata, family sizes and null draws

| Target | Stratum | K (scan candidates) | refined in the stored file | not refined (mirror books) | null books | null candidates |
|---|---|---|---|---|---|---|
| B3 | short | 3,672 | 3,405 | 267 | 582 | 136,200 |
| B3 | mid | 91,665 | 84,222 | 7,443 | 985 | 36,000 |
| B3 | large | 274,368 | 260,691 | 13,677 | 994 | 36,000 |
| B3 | untestable | 68 | 65 | 3 | - | - |
| B1_part2 | short | 5,436 | 4,989 | 447 | 856 | 199,560 |
| B1_part2 | mid | 81,495 | 74,988 | 6,507 | 983 | 36,000 |
| B1_part2 | large | 274,368 | 260,691 | 13,677 | 994 | 36,000 |
| B1_part2 | untestable | 154 | 151 | 3 | - | - |

### Thresholds per stratum (gain, family-wise alpha = 0.01)

| Target | Stratum | null gain q99 / q99.9 / max | tail u, xi (95% CI) | **primary threshold** (95% CI) | exponential only | GPD only | secondary (own family) | pooled | fit supported | model / observed above null q99.9 |
|---|---|---|---|---|---|---|---|---|---|---|
| B3 | short | 2.416 / 3.153 / 4.394 | 1.91, -0.049 (-0.10 to -0.01) | **6.512** (6.245-6.764) | 6.512 | 5.373 | 5.042 (4.854-5.222) | 3.709 | yes | 139.6 / 137 |
| B3 | mid | 1.707 / 2.111 / 2.917 | 1.34, -0.087 (-0.16 to -0.02) | **4.548** (4.378-4.745) | 4.548 | 3.324 | 4.238 (4.084-4.416) | 3.709 | yes | 56.3 / 36 |
| B3 | large | 1.466 / 1.811 / 2.55 | 1.15, -0.083 (-0.14 to -0.03) | **3.873** (3.75-4.002) | 3.873 | 2.868 | 3.817 (3.697-3.943) | 3.709 | yes | 55.1 / 36 |
| B1_part2 | short | 1.803 / 2.409 / 3.458 | 1.33, -0.061 (-0.09 to -0.04) | **5.503** (5.367-5.645) | 5.503 | 4.284 | 4.289 (4.188-4.393) | 3.59 | yes | 242.5 / 200 |
| B1_part2 | mid | 1.271 / 1.712 / 2.414 | 0.91, -0.054 (-0.12 to -0.01) | **4.102** (3.964-4.251) | 4.102 | 3.248 | 3.771 (3.647-3.903) | 3.59 | yes | 47.4 / 36 |
| B1_part2 | large | 1.028 / 1.447 / 1.993 | 0.71, -0.090 (-0.15 to -0.04) | **3.549** (3.429-3.674) | 3.549 | 2.442 | 3.495 (3.377-3.617) | 3.59 | yes | 43.1 / 36 |

### False flags on the stored K = 0 candidates (real ciphers against books with no key)

Observed = stored candidates at or above the threshold; expected = the null's model rate times the stored candidates in the stratum (for the primary level, 0.01 x n / K).

| Target | Stratum | stored candidates | gain >= 2.5: obs / exp | >= pooled: obs / exp | >= primary (exp. only): obs | >= primary: obs / exp | >= secondary: obs | max gain |
|---|---|---|---|---|---|---|---|---|
| B3 | short | 3,405 | 36 / 27.29 | 0 / 0.61 | 0 | 0 / 9e-05 | 0 | 3.54 |
| B3 | mid | 84,222 | 7 / 22.86 | 0 / 0.099 | 0 | 0 / 0.00228 | 0 | 2.88 |
| B3 | large | 260,691 | 2 / 10.29 | 0 / 0.017 | 0 | 0 / 0.00705 | 0 | 3.03 |
| B3 | untestable (set aside) | 65 | 3 / - | 0 / - | - | - | - | 2.77 |
| B1_part2 | short | 4,989 | 1 / 4.43 | 0 / 0.103 | 0 | 0 / 0.00014 | 0 | 3.15 |
| B1_part2 | mid | 74,988 | 1 / 2.83 | 0 / 0.021 | 0 | 0 / 0.00208 | 0 | 2.53 |
| B1_part2 | large | 260,691 | 1 / 1.49 | 0 / 0.006 | 0 | 0 / 0.00722 | 0 | 2.75 |
| B1_part2 | untestable (set aside) | 151 | 10 / - | 5 / - | - | - | - | 1.67e+11 |

Expected false flags over the whole family at the **pooled** threshold, from the stratified null (D1 asks for at most 0.02):

| Target | E_pool (larger tail model) | E_pool (exponential only) | D1: replace the pooled threshold? |
|---|---|---|---|
| B3 | 0.7834 | 0.7834 | yes |
| B1_part2 | 0.1405 | 0.1405 | yes |

### Re-flagged candidates

Survivors at the primary thresholds: **0**. Near misses (pass the secondary or the exponential-only threshold, not the primary): 0.


### Power of planted keys

**Stored edition-drift trials (hosts of 20,000 words or more), keyed pairs pooled, 460 trials per cell.** Detection as the pipeline's own rule, either hyphen convention.

| Target | Cell (copy / plaintext / slips) | pooled threshold | large-stratum threshold | scan alone (z >= 7) |
|---|---|---|---|---|
| B3 | same/prose/0 | 1.00 (0.99-1.00) | 1.00 (0.99-1.00) | 1.00 (0.99-1.00) |
| B3 | same/prose/0.062 | 0.75 (0.71-0.79) | 0.75 (0.71-0.79) | 0.41 (0.36-0.45) |
| B3 | same/names/0 | 1.00 (0.99-1.00) | 1.00 (0.99-1.00) | 1.00 (0.99-1.00) |
| B3 | same/names/0.062 | 0.61 (0.56-0.65) | 0.60 (0.55-0.64) | 0.27 (0.24-0.32) |
| B3 | period/prose/0 | 0.81 (0.77-0.84) | 0.81 (0.77-0.84) | 0.68 (0.63-0.72) |
| B3 | period/prose/0.062 | 0.59 (0.54-0.63) | 0.58 (0.54-0.63) | 0.28 (0.25-0.33) |
| B3 | period/names/0 | 0.76 (0.72-0.80) | 0.76 (0.72-0.80) | 0.63 (0.59-0.67) |
| B3 | period/names/0.062 | 0.44 (0.40-0.49) | 0.43 (0.39-0.48) | 0.18 (0.15-0.22) |
| B1_part2 | same/prose/0 | 1.00 (0.99-1.00) | 1.00 (0.99-1.00) | 1.00 (0.99-1.00) |
| B1_part2 | same/prose/0.062 | 0.36 (0.32-0.40) | 0.36 (0.32-0.40) | 0.11 (0.09-0.15) |
| B1_part2 | same/names/0 | 1.00 (0.99-1.00) | 1.00 (0.99-1.00) | 1.00 (0.99-1.00) |
| B1_part2 | same/names/0.062 | 0.12 (0.10-0.16) | 0.13 (0.10-0.16) | 0.03 (0.02-0.05) |
| B1_part2 | period/prose/0 | 0.66 (0.62-0.70) | 0.67 (0.62-0.71) | 0.48 (0.43-0.52) |
| B1_part2 | period/prose/0.062 | 0.22 (0.18-0.26) | 0.22 (0.18-0.26) | 0.06 (0.04-0.09) |
| B1_part2 | period/names/0 | 0.52 (0.47-0.56) | 0.52 (0.47-0.56) | 0.38 (0.33-0.42) |
| B1_part2 | period/names/0.062 | 0.07 (0.05-0.09) | 0.07 (0.05-0.09) | 0.02 (0.01-0.04) |

**Generated planted keys, same copy, prose plaintext, one hyphen convention.** 500 trials per cell; the band is the acceptance rule's C band of the stratified power, descriptive only.

| Target | Stratum | Slips | scan alone | at the pooled threshold | at the stratified threshold (value) | at exponential-only | band (stratified) |
|---|---|---|---|---|---|---|---|
| B3 | short | 0.000 | 0.97 (0.96-0.98) | 0.97 (0.96-0.98) | 0.97 (0.96-0.98) (6.512) | 0.97 (0.96-0.98) (6.512) | closed |
| B3 | short | 0.062 | 0.35 (0.31-0.39) | 0.85 (0.82-0.88) | 0.76 (0.72-0.80) (6.512) | 0.76 (0.72-0.80) (6.512) | evidence against |
| B3 | mid | 0.000 | 0.99 (0.97-0.99) | 0.99 (0.97-0.99) | 0.99 (0.97-0.99) (4.548) | 0.99 (0.97-0.99) (4.548) | closed |
| B3 | mid | 0.062 | 0.32 (0.28-0.36) | 0.76 (0.72-0.80) | 0.74 (0.70-0.77) (4.548) | 0.74 (0.70-0.77) (4.548) | evidence against |
| B3 | large | 0.000 | 0.98 (0.97-0.99) | 0.98 (0.97-0.99) | 0.98 (0.97-0.99) (3.873) | 0.98 (0.97-0.99) (3.873) | closed |
| B3 | large | 0.062 | 0.33 (0.29-0.37) | 0.69 (0.64-0.73) | 0.68 (0.64-0.72) (3.873) | 0.68 (0.64-0.72) (3.873) | evidence against |
| B1_part2 | short | 0.000 | 0.97 (0.96-0.98) | 0.97 (0.96-0.98) | 0.97 (0.96-0.98) (5.503) | 0.97 (0.96-0.98) (5.503) | closed |
| B1_part2 | short | 0.062 | 0.07 (0.05-0.10) | 0.56 (0.52-0.60) | 0.38 (0.34-0.42) (5.503) | 0.38 (0.34-0.42) (5.503) | too weak to decide |
| B1_part2 | mid | 0.000 | 0.99 (0.98-1.00) | 0.99 (0.98-1.00) | 0.99 (0.98-1.00) (4.102) | 0.99 (0.98-1.00) (4.102) | closed |
| B1_part2 | mid | 0.062 | 0.12 (0.09-0.15) | 0.44 (0.40-0.48) | 0.40 (0.36-0.45) (4.102) | 0.40 (0.36-0.45) (4.102) | too weak to decide |
| B1_part2 | large | 0.000 | 0.99 (0.97-0.99) | 0.99 (0.97-0.99) | 0.99 (0.97-0.99) (3.549) | 0.99 (0.97-0.99) (3.549) | closed |
| B1_part2 | large | 0.062 | 0.10 (0.08-0.13) | 0.30 (0.26-0.34) | 0.30 (0.26-0.34) (3.549) | 0.30 (0.26-0.34) (3.549) | too weak to decide |
