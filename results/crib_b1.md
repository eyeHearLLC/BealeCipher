Status: done (2026-12-07). **Too weak to decide, and no stronger keyless solve would change that.** On Cipher 1's shape, a true 20-letter opening cannot be told from a random one: more compute (up to 12 times M8.56's) and six other statistics all leave the control power at or below 25%. The real B1 was not rescored.

# M8.59 Pilgrim's phrase on Cipher 1 with a stronger solve (H277)

## Question

Peter Pilgrim's site says "The cipher begins with the phrase 'noe sooner sed than done'" without saying which cipher; he is selling a location, and B1 is the location cipher. M8.56 (`results/crib_anchor.md`) pinned the phrase as the opening of B1 and B3 and compared the keyless solve with decoy anchors. B3 came out evidence against (power 75%); B1 too weak to decide (power 12.5%, Pilgrim's z 1.22, 2nd of 25). This workstream asked whether a stronger solve could raise the B1 power enough to decide. <!-- us-english: ok (quotation of Pilgrim's site wording) -->

## Design (registered 2026-12-07, commit b2079a2)

As M8.56 (pinned anneal, statistic S, decoy anchors of held-out period prose, threshold from pooled leave-one-out decoy z, one test at α = 0.01), with the solver configuration chosen by a pilot on synthetic B1-shaped ciphers only, then fresh control ciphers, a freeze and the real pass. The pilot was the gate: the full control run at the chosen configuration was budgeted at about 5 hours.

## What the pilot found (synthetic ciphers only)

**More compute does not help.** On four of M8.56's B1-shaped control ciphers (520 numbers, 298 distinct) with the true opening pinned:

| Configuration | Screened restarts / kept | Anneal moves (order 4, order 7) | Time per solve | Letters recovered (not pinned, after the opening) |
|---|---|---|---|---|
| base (M8.56) | 32 / 4 | 2M, 1M | 31 s | 19% mean (11–32%) |
| ×4 | 64 / 8 | 4M, 2M | 102 s | 20% (17–23%) |
| ×12 | 128 / 16 | 6M, 4M | about 350 s | 21% (17–25%) |

The stronger searches reach decodes that the language model scores higher (S rises by about 0.1 per letter) but that are no more correct. The limit is the cipher's shape, not the search: with 298 distinct numbers in 520, most numbers occur once or twice, and a 20-letter anchor fixes only 63 positions, too few for the letter model to settle on the true text rather than another fluent one.

**Other statistics do not help either.** On M8.56's 16 B1-shaped control ciphers (true opening and 24 decoys each; the decodes were already saved), power at α = 0.01 (and 0.005):

| Statistic | Power | Median z of the true opening |
|---|---|---|
| S, whole decode beyond the anchor (M8.56) | 3/16 (2/16) | 1.40 |
| solver objective J | 2/16 (2/16) | 1.15 |
| restart agreement | 2/16 (2/16) | 0.13 |
| S within ±2 letters of the pinned recurrences | 1/16 (1/16) | 1.31 |
| S within ±4 | 4/16 (2/16) | 1.21 |
| S within ±7 | 3/16 (1/16) | 1.76 |
| S more than 7 letters from any pinned recurrence | 0/16 (0/16) | 0.00 |

These rows are measured on the ciphers they would be chosen on, so each overstates its power. None is near 50%.

## Result

H277 is **too weak to decide**. The full control run and the real pass were not run: the pilot shows no configuration or statistic of this method reaches 50% power on B1's shape, so a frozen test would only restate M8.56's B1 band at five hours' cost. M8.56's B1 result stands as the test of record (z 1.22, below its threshold 2.59, power 12.5%). For scale, a true opening on a B1-shaped cipher typically scores z ≈ 1.4 and decoys reach 3.5, so Pilgrim's 1.22 says nothing either way.

What does bear on B1 is M8.39 (`results/pilgrim_crib.md`): no reading of the Declaration and none of 10,215 held books turns B1's opening 20 numbers into the phrase (closed for the Declaration and for cleanly counted books; evidence against for books counted with Beale's slips), and "noe" and "sed" are not spellings of the period.

## Deviations

- The registered design planned fresh control ciphers, a freeze and the real B1 pass after the pilot. They were not run, because the pilot showed the test could not reach useful power. Nothing was scored on the real B1 under M8.59.
- The statistic comparison was added after registration; it uses only M8.56's synthetic control decodes.

## What would change the verdict

- A longer crib: Pilgrim publishing more of his B1 text (each further distinct number fixes more positions), or the key text, which settles it directly.
- A different kind of evidence on B1, such as a key search with slip-tolerant matching that reaches the phrase.

## Reproduce

```bash
for w in 0 1; do NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m859_crib_b1.py pilot --worker $w --nworkers 2; done   # run the two in parallel; about 25 min
NUMBA_NUM_THREADS=2 .venv/bin/python -I beale/m859_crib_b1.py design_study   # needs M8.56's control runs in data/derived/crib_anchor/runs
```
Numbers in `results/crib_b1.json`.
