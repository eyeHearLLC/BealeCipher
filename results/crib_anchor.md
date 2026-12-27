Status: done (2026-12-07). Pilgrim's phrase does not unlock either cipher. **B3: evidence against** (the phrase scores no better than random period prose; control power 75%). **B1: too weak to decide** (no pass; control power 12.5%).

# M8.56 Pilgrim's phrase as an anchor for the keyless solver (H274)

## Question

Peter Pilgrim's site (title "Book 1 & Book 3 Deciphered") says "The cipher begins with the phrase 'noe sooner sed than done'" (20 letters, `noesoonersedthandone`), without saying which cipher; it is tested here as the opening of each. <!-- us-english: ok (quotation of Pilgrim's site wording) --> M8.39 (`results/pilgrim_crib.md`) found no key that gives the phrase. This test asks the other way round: if the phrase were the true opening, could it unlock the rest without the key?

Under a book cipher the same number always stands for the same letter. The 20 opening numbers of each cipher are all different, and they recur later: pinning them fixes 63 of B1's 520 positions and 80 of B3's 618. The M8.9 keyless solver cannot read B1 part 2 or B3 on its own (H170, control power 0). Here it is run with the 20 pins in place.

## Design (fixed 2026-12-06, before any real cipher was scored)

- **Solver.** The M8.9 annealer (`beale/keyless_b3.py`) copied into `beale/m856_crib_anchor.py` with one change: only free symbols move; the pinned symbols keep the anchor's letters throughout. Configuration: M8.9's frozen "base" (32 screened restarts, best 4 continued, order-4 then order-7 stages, greedy polish), with no gazetteer or crib bonus.
- **Statistic.** S = order-7 letter-model log-likelihood per letter of the decode at positions 26 to n − 1, that is, beyond the anchor and the model's 6-letter context. The decode is the best restart under the solver's objective.
- **Decoys.** 24 decoy anchors per cipher: random 20-letter stretches of held-out period prose (the books never seen by the language model). Each is pinned in turn on the same cipher and solved the same way.
- **Score.** z = (S of the anchor of interest − mean S of the decoys) / SD of the decoys, per cipher.
- **Null.** On each control cipher, every decoy's z against the other 23 (leave one out), pooled per cipher shape: 16 × 24 = 384 values per shape.
- **Threshold.** The 1 − 0.005 quantile of that null, per shape. Two tests (B1, B3) at family-wise α = 0.01.
- **Positive control.** 16 synthetic book ciphers per shape from held-out prose and held-out keys (`keyless_b3.encode`, Beale-like slips at 0.5%):
  - B1 shape: 520 numbers, 298 distinct (ratio 0.573; key 832 words, re-use α 24.5 tuned here).
  - B3 shape: 618 numbers, 263 distinct (ratio 0.426; M8.9's tuned encoder).
  - Each is redrawn until its first 20 numbers are all distinct, as in both real openings.
  - The true first 20 letters are pinned. Power = share of control ciphers whose true-anchor z exceeds the threshold.
- **Bands.** Closed if power ≥ 80%, evidence against if 50–80%, too weak to decide below 50%. A pass on a real cipher is not a find: it goes through A2 to A7 of `results/acceptance_rule.md` (held-out halves, blind line-up, second copy) first.
- **Coverage.** Whole B1 and whole B3; the phrase at the opening only, in Pilgrim's spelling only; one solver configuration.

## Pre-registration

Frozen 2026-12-07 00:32 from 800 control solves (32 synthetic ciphers × 25 anchors), before any solve on the real B1 or B3. Values in `data/derived/crib_anchor/frozen.json`.

| Shape | Threshold z (1 − 0.005 quantile of 384 decoy z) | Null maximum | Power (true anchor above threshold) | 95% interval | Band if the real cipher stays below |
|---|---|---|---|---|---|
| B1 (520, ratio 0.573) | 2.59 | 3.47 | 2 of 16 = 12.5% | 3.5–36% | too weak to decide |
| B3 (618, ratio 0.426) | 2.37 | 2.88 | 12 of 16 = 75% | 50.5–90% | evidence against |

The test is useful on B3 only. On B1's shape (more distinct numbers, fewer repeats), 20 pinned letters do not give the solver enough to separate a true opening from a random one.

## Result (real pass 2026-12-07, after the freeze commit c9f4f3d)

Each cipher was solved 25 times: once with Pilgrim's 20 letters pinned at the opening, and 24 times with a decoy anchor pinned instead. Median 30 s per solve.

| Cipher | S with Pilgrim's phrase | Mean S, 24 decoys | z | Rank of 25 | Threshold | Pass | Control power | Band |
|---|---|---|---|---|---|---|---|---|
| B3 | −2.293 | −2.320 | 0.49 | 11 | 2.37 | no | 75% | **evidence against** |
| B1 | −1.826 | −1.866 | 1.22 | 2 | 2.59 | no | 12.5% | **too weak to decide** |

**What the solver does with the true opening.** On the 16 control ciphers shaped like B3, pinning the true first 20 letters let the solver recover a median 53% of the remaining letters (range 24–82%), and the decode stood clear of every decoy in 12 of 16. On B1's shape it recovered a median 23% (11–39%), too little to stand out.

**What it does with Pilgrim's phrase.** On the real B3 the decode after the pinned phrase stays at the level of the decoys: letter soup with short English-looking runs, the kind the language model produces from any anchor. The solver's four restarts agree on 13% of letters (B3) and 10% (B1). On the controls the median is 25% with a true B3 opening and 13% with a decoy (B1 shape: 12% and 11%), so the real B3 behaves like a decoy. The first letters after the phrase, as decoded (not a reading):

- B3: `noesoonersedthandone|andarrashetrareaspeedmrsccrosetmoinenranksdulytoheralto…`
- B1: `noesoonersedthandone|andeaddscausemakingrapptorevealstonelastseenwhendonly…`

The full decodes are in `results/crib_anchor.json`.

**Reading.** If "noe sooner sed than done" were the true start of B3 under any book key, the same numbers recurring later would carry its letters into the body, and a solver this strong would read the rest about three times in four. It does not. On B1 the test cannot tell. With M8.39's result that no key in the Declaration (7 rules, 2 numberings) or in 10,215 held books yields the phrase, Pilgrim's claimed opening fails both ways it has been tested on B3.

## What the phrase commits the rest of the cipher to (descriptive, added 2026-12-07; not a test)

Pilgrim publishes only the 20 letters. Under a book cipher, his phrase fixes the letter at every later recurrence of its 20 numbers, so whatever full text he holds must match this skeleton (`.` = a number the phrase does not fix). Reproduce with `beale/m856_crib_anchor.py skeleton`; values in `results/crib_anchor_skeleton.json`.

B3 (80 of 618 positions fixed):
```
noesoonersedthandone.......................s........o...nr....................
r..o...e........o..hs....o....s.r....de..o........o...o.......................
.............s.....................................s.r.e.........s............
..eo.........r..e........o.........d...........oe....s......o.............oo.d
.......o....................h........s.......................o....s...d.......
o......................sos...................n.......................se......o
s............s...d.........n......................e........o..................
.......r.......o........o..........s....................................
```

B1 (63 of 520 positions fixed):
```
noesoonersedthandone......d...........................n...........e...........
..........d.........n...h...........d.................n.......................
...........d................................................e.on.....e..e.....
.......s.......................s....................e......o..................
...e.........e.a................................h...n....n.................n..
.............d.......e...o............d....h.............en.o.d....t....n.dh..
h.......................n..........n........d....n..
```

Of the 60 letters the phrase fixes in B3 after the opening, 36 are "o" (21) or "s" (15); in English text the two make up about 14% of letters. B1's 43 are mostly "n" (12), "d" (9) and "e" (9). This is an observation made after the frozen test, with no threshold, and carries no weight in the band; the solve above is the test. If Pilgrim names his key text, checking it against this skeleton takes minutes.

## Deviations

None. The design, statistic, decoys, threshold rule and solver configuration ran as registered.

## What would change the verdict

- On B1: a solver that recovers more than about half the letters from a 20-letter anchor on B1's shape (more restarts, a gazetteer, longer runs) would raise power; so would a longer crib from Pilgrim.
- On B3: a different spelling or position of the phrase (it is tested here only at the opening, in his spelling); a cipher that is not a homophonic book cipher, under which pinning has no meaning.
