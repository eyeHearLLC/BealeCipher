Status: phase 2 done (2026-12-10). Real names lower the name-list tests' power; every band holds: H133, H150, H153, H168 too weak to decide; H177, H178 evidence against. Thresholds frozen in ca82b88 before the real pass.

# M8.79 (H297): real 1810–1822 Bedford County and Virginia names as B3's name-list model

## Question

The pamphlet says B3 holds the names of the party's members (about 30), with their nearest relatives and residences. Every name-list test so far built that plaintext from a synthetic vocabulary of common modern US surnames and given names with uniform weights. The vocabulary comes from `beale/b3_fabrication_model.py` (`GIVEN_M`, `GIVEN_F`, `SURNAMES`, `COUNTIES`, `TOWNS`, `STATES`, `RELS`) and, for H133 and H168, from `beale/cycles_isomorphs.py` (`FIRST`, `LAST`, `COUNTY`, `TOWN`, `STATE`, `REL`). Those tests are H133, H150, H153, H168 and the name families of H177/H178. Would a realistic list of real Bedford County and Virginia people of about 1810–1822 change their power, their bands or their posterior-predictive percentiles?

Phase 1 (this report) finds the sources, writes the manifest and the generator, and fixes the phase 2 design. No download of content was made, and no cipher was scored.

## 1. Sources

### What was searched

Searches covered 1820 and 1810 census heads of household for Bedford and its neighbors (Campbell, Franklin, Botetourt, Amherst, Rockbridge, Pittsylvania, Buckingham), the 1815 directory of Virginia landowners, personal property and land tax lists, War of 1812 militia rolls, marriage bonds, and period place names.

Places searched: the USGenWeb Census Project, USGenWeb Archives, the Bedford County VAGenWeb pages, Internet Archive (advanced search and item metadata), the Library of Virginia guides, Founders Online and S-K Publications. Only page reads, HEAD requests and the archive.org metadata API were used, at least 1.2 s apart per host, with a generic User-Agent.

### What exists, free and without a sign-in

| Need | Best free source | Manifest row |
|---|---|---|
| Bedford men's and women's given names, surnames, relations, c. 1800–1825 | Bedford County marriage bonds 1800–1853 (Genealogical Society of Utah typescript, 1939), Internet Archive text layer | RN01 |
| Same, as a typed cross-check with relation phrasing ("dt Cornelius", "consent of") | Bedford marriage bonds from the appendix of Hinshaw's *Encyclopedia of American Quaker Genealogy* vol. VI, on the Bedford VAGenWeb pages | RN08 (optional) |
| Virginia men of the party's generation, by county | *Pay rolls of militia entitled to land bounty* (Richmond, 1851): War of 1812 Virginia militia by company and county | RN02 |
| A full-name census list for a county adjoining Bedford | Amherst County 1810 census, heads of household (USGenWeb Census Project) | RN03 |
| Period place names (towns, post offices, mills, creeks; the counties that existed) | Martin, *A new and comprehensive gazetteer of Virginia* (1835) | RN04 |
| Bedford taverns, mills, churches, old families | *Historical sketch of Bedford County, Virginia, 1753–1907* (1907) | RN05 |
| Bedford creeks, runs, churches and locales with their county | USGS GNIS Domestic Names, Virginia | RN06 |

### What could not be had, and why

- **Bedford 1810 and 1820 census, full names.** No free transcription exists. The USGenWeb Census Project lists Bedford 1810 and 1820 as untranscribed, and so are Campbell, Franklin, Botetourt and Buckingham. Full images and indexes are on Ancestry and MyHeritage (subscription) and FamilySearch (sign-in), so they are not fetched by Claude. S-K Publications posts free Bedford 1810 and 1820 surname indexes (surnames and page numbers only) under "All rights reserved" (RN09, RN10: not recommended).
- **1815 Directory of Virginia Landowners** (Roger G. Ward). This is a modern copyrighted compilation sold by Heritage Books; there is no free copy.
- **Personal property and land tax lists, 1810–1822.** These exist only as Library of Virginia microfilm and as FamilySearch images behind a sign-in. The Library of Virginia states it has not digitized them. freeafricanamericans.com transcribes only the free people of color in Bedford's lists (copyrighted), and is not used.
- **USGenWeb Archives** (`usgwarchives.net`, `files.usgwarchives.net`). Every request timed out or returned HTTP 502 on 2026-12-10. **usgwcensus.org** failed in DNS. **vagenweb.org/bedford/** is a parked hosting page; the county pages now live on `usgenwebsites.org/vagenweb/bedford/`, which was read.
- **Founders Online**, Jefferson's 1815 Bedford and Campbell tax statements. These cover his own property only, so they are not useful as a name list.

## 2. Manifest

`data/raw/real_names.planned_manifest.tsv` has 38 rows, each with id, URL, filename, exact size, how the size was learned, text quality, what it holds, period fit, license or terms, and a recommendation.

| Row | File | Bytes | Recommendation |
|---|---|---:|---|
| RN01 | `bedfordcountyvir00unse_djvu.txt` (marriage bonds 1800–1853) | 568,468 | fetch |
| RN02 | `payrollsofmiliti00virg_djvu.txt` (1812 militia pay rolls, 1851) | 868,577 | fetch |
| RN03 | Amherst 1810 census `index.txt` | 31,694 | fetch |
| RN04 | `newcomprehensive00mart_djvu.txt` (Martin's gazetteer, 1835) | 2,566,273 | fetch |
| RN05 | `historicalsketch01lync_djvu.txt` (Bedford sketch, 1907) | 247,617 | fetch |
| RN06 | `DomesticNames_VA_Text.zip` (USGS GNIS) | 1,244,957 | fetch |
| RN07 | Bedford VAGenWeb `copyrite.htm` (terms page) | 1,213 | fetch |
| RN08 | 25 marriage-bond pages `bedf-m_?.htm` | 1,599,377 | optional |
| RN09, RN10 | S-K Bedford 1820 and 1810 surname indexes | 147,127; 136,377 | not recommended |
| RN11 | Charlotte 1810 census (2 files) | 37,578; 161,184 | not recommended |
| RN12 | selected Bedford marriages (2 files) | 365,459; 141,190 | not recommended |

- **Recommended total: 5,528,799 bytes** (7 files); with the optional RN08, 7,128,176 bytes.
- **Sizes.** Archive.org sizes and md5s come from the item metadata API. The other sizes come from HEAD Content-Length. RN09 and RN10 are generated pages with no Content-Length; their sizes are those of the GET made when the page was read, and they may vary by a few bytes.
- **Terms.**
  - RN02, RN04 and RN05 are public domain; RN06 is a US federal work.
  - RN01 has no rights statement (a 1939 compilation of public records), so its status is unknown.
  - RN03 and RN08 are free transcriptions for individual and non-commercial research.
  - All are for local use only. Only derived name and place frequencies are used, and the files are never redistributed.

## 3. The generator: `beale/m879_names.py`

- **Vocabulary files.** The lists are read at run time from a directory (`--lists PATH`). There is one TSV per field: `given_m`, `given_f`, `surnames`, `counties` and `towns` are required; `places`, `states` and `rels` are optional. Each line is `name<TAB>weight`, where the weight is the name's frequency in the source. Names are normalized to a–z.
- **The two existing generators, vocabulary swapped.** `names_list(rng, nmin, vocab)` and `b3_like_plaintext(rng, n, style, vocab)` make the same draws in the same order as `b3_fabrication_model.names_list` and `cycles_isomorphs.b3_like_plaintext`. With the placeholder vocabulary they reproduce the originals bit for bit (self-test: 60 seeds × 2 lengths × every style). A phase 2 rerun therefore changes the names and nothing else.
- **The pamphlet's template.** `party_list` / `party_entries` build each entry as 'given surname', then one relative (a second one with probability 0.15) by relation and given name, then a residence.
  - The relative's own surname is written only where it would differ: mother, married sister or daughter, cousin, uncle.
  - The residence is a county (Bedford-weighted, p = 0.45), a local place (creek, mill or church neighborhood) or a town, with an optional state.
  - Party members share a surname with an earlier member with p = 0.20 (brothers, cousins).
  - Three layouts (full, brief, plain) and the verbose connecting words are drawn per list.
  - An abbreviation variant ('wm', 'jno', 'thos') is off by default.
  - The defaults are frozen in `PARTY_DEFAULTS`.
- **`pool(vocab, structure, n_lists, nmax, seed)`** builds the 4,000 × 1,000-letter stream layout of `b3_fabrication_model.NAMES` for the key-free solver and the fabrication model, cached under `data/derived/real_names/`.
- **Self-test** (`.venv/bin/python -m beale.m879_names --selftest`, under 1 s): passes. It checks exact reproduction, output range, length and determinism, that every party entry starts with a vocabulary given name and surname, the TSV round trip, weighted sampling (χ² = 2.1, df 2), normalization, and that missing files are detected.

### Two things phase 1 already shows (no cipher involved)

1. **B3's length fits about 20 full entries, not 30.** With the pamphlet's template and full layout, a 618-letter list holds 19.6 entries on average (range 11–29 over 300 draws; 32 letters per entry). Thirty members with relatives and residences fit only in a terse layout. This repeats the long-standing objection that B3 is too short for its stated content, now with a stated generator. The phase 2 controls therefore keep all three layouts.
2. **The placeholder vocabulary is anachronistic in places.** It includes Appomattox County (formed 1845) and Roanoke County (1838), towns such as St. Louis and New Orleans with no weight against Bedford, and modern surname frequencies. Phase 2 restricts counties to those that existed in 1810–1822 (from RN04 and the formation dates).

## 4. Phase 2 design (after approval; thresholds frozen and committed before any real cipher is scored)

### Build the real vocabulary (`beale/m879_build.py`, own files only)

- **Men's names.** Given names and surnames come from the grooms and sureties in the Bedford bonds dated 1795–1825 (RN01, optionally RN08), the 1812 militia men of Bedford and adjoining counties (RN02), and the Amherst 1810 heads (RN03).
- **Women's names** come from the brides in the same bonds.
- **Source mix.** Weights are frequencies, mixed in a ratio fixed in the build script before any test runs: surnames 0.5 bonds, 0.3 militia, 0.2 Amherst; men's given names likewise; women's given names from the brides only.
- **Counties.** Only the Virginia counties of 1810–1822, weighted toward Bedford's neighbors by the militia counts.
- **Towns and places.** From RN04 and RN05, with the Bedford stream, church and locale features of RN06.
- **OCR check.** 200 randomly drawn extracted names are hand-checked against the page text, and the error rate is reported. Names that are OCR junk (no vowel, under 2 letters, not in two sources) are dropped by a rule written down first.

### Arms

| Arm | Plaintext | Purpose |
|---|---|---|
| A0 | original vocabulary, original structures | reproduces the existing numbers (sanity) |
| A1 | **real vocabulary**, original structures (`names_list`, `b3_like_plaintext`) | the effect of the names alone |
| A2 | real vocabulary, pamphlet template (`party_list`) | names plus a realistic layout |
| A2b | A2 with period abbreviations (p_abbrev 0.3) | sensitivity |

### Tests rerun

Each test keeps its statistic, null and encoders unchanged; only the plaintext generator changes, swapped from a new runner `beale/m879_run.py` at run time. The shared modules are not edited.

- **H133** (`cycles_isomorphs`, part B).
  - Statistic: likelihood-ratio local alignment of number coincidences, max over diagonals, Westfall–Young.
  - Nulls: shuffle and recency_local50.
  - Controls: the table_B3reuse and scan_B3fit encodings of A1 and A2 lists.
  - Reports: control power at family-wise α = 0.01 (and 0.05 for comparison with the ledger's 0.48–0.50), and B3's posterior-predictive percentile among simulated name-list encodings (now 99.5–100%).
- **H150 and H153** (the M8.9 key-free solver, frozen configuration, `keyless_b3`).
  - The names language model is retrained on an A1 or A2 pool built with seeds disjoint from the control seeds.
  - Controls: B3-shaped (618 numbers, B3's distinct-number count and clustering as in M8.24); for H153, B1 part 2 + B3 shaped (`B1[206:]`, also `B1[207:]`).
  - Nulls: M8.9's shuffled and fabrication-model B3s.
  - Threshold: family-wise α = 0.01 over every configuration tried. Power is given with Wilson intervals.
- **H168** (`gap_decode`, the B3_names configuration).
  - `names_stream` is replaced by an A1 or A2 stream.
  - Statistics: d_Lambda and z_lm against the 95th percentile of H0 (as frozen) and against the family-wise 0.01 quantile.
  - Reports: AUC and power.
- **H177 and H178** (the fabrication model, name families G_scan_N and G_table_N).
  - `NAMES` is rebuilt with `pool()` from the A1 and A2 vocabularies (4,000 × 1,000, seed 1885).
  - ABC importance sampling is rerun with the same 10 fit and 23 held-out statistics.
  - Reports: held-out fails, predicted R1 against B3's 2, 1–99 coverage, and the predictive factor.

### Frozen decision rules, written here before any real score

- **Band changes** follow `results/acceptance_rule.md`. A "too weak to decide" row moves only if control power at α = 0.01 reaches the rule's band limit.
- **H177/H178** leave "evidence against" only if the real-name families fail at most 1 of 23 held-out statistics and P(R1 ≤ 2) ≥ 0.05.
- **H133's posterior-predictive misfit** is reported as moved if B3's percentile falls inside [0.5%, 99.5%] under A1 or A2.
- **Every power and percentile** is reported for A0, A1 and A2 side by side, with the A0 − A1 difference as "the effect of real names".
- **Compute.** `NUMBA_NUM_THREADS=2`, at most 2 heavy processes, resumable runs with `data/derived/real_names/run.log`.

## 5. Files

- `data/raw/real_names.planned_manifest.tsv`: the manifest (waiting on approval).
- `beale/m879_names.py`: the generator and its self-test.
- `results/real_names.md`, `results/real_names.json`: this report.

## 6. Phase 2 build rules (written 2026-12-10 22:50 UTC, before any vocabulary was built)

These rules turn the 7 approved files into the vocabulary files read by `beale/m879_names.py`. They are written here before `beale/m879_build.py` is first run, and they do not change after it. Downloads: RN01–RN07 only (RN08 not approved).

### Extraction

- **RN01, Bedford marriage bonds.** A bond line is `Surname, Given [initials] BrideGiven [initials] BrideSurname DD Mon YYYY Surety [- f. / mo. / pt.]`. The month must read as one of the 12 three-letter abbreviations and the year as written must be 1795–1825; lines whose month or year is garbled by OCR are dropped (no repair). From each bond: groom given name and surname, bride given name and surname, surety given name and surname. A surety marked `mo.` (mother) or `pt.`/`pts.` (parents) gives a surname only.
- **RN02, 1812 militia pay rolls.** A man is a line `Given [Initial.] Surname,` (two or three words, ending in a comma). Words that are ranks or roll vocabulary (captain, lieutenant, ensign, sergeant, corporal, private, drummer, fifer, militia, county, regiment, company, virginia, ...) are not names. **Deviation from §4:** the rolls name the county of only a few companies (Bedford 2, Botetourt 5, Rockbridge 2, Amherst 1 mentions in 283 rolls, mostly coastal 1814 companies otherwise), so the militia names are used statewide, not restricted to Bedford and its neighbors.
- **RN03, Amherst 1810 heads of household.** `PAGE LINE LAST-NAME FIRST-NAME` rows; names with `*` (illegible letters) are dropped. A head's given name counts as a woman's name if the bonds use it more often for brides than for grooms and sureties.
- **Given-name abbreviations** are expanded before counting: Wm→william, Jno→john, Thos→thomas, Jas→james, Jos→joseph, Chas→charles, Benj/Benja→benjamin, Saml→samuel, Richd→richard, Robt→robert, Geo→george, Danl→daniel, Edwd→edward, Nathl→nathaniel, Alexr→alexander, Wilm→william.
- **Normalization:** `m879_names.normalize` (lower case, letters a–z only, Jr./Sr. dropped).

### The OCR-junk rule (§4's three conditions, made exact)

A name is dropped from a field if **any** of these holds:
1. it has fewer than 2 letters;
2. it has no vowel (a, e, i, o, u, y);
3. it is not attested in two sources:
   - **surnames** and **men's given names:** it must occur in at least 2 of the 3 sources (bonds, militia, Amherst);
   - **women's given names** (brides only, as §4 says): it must occur in at least 2 different bonds, or in the bonds and as an Amherst woman head.

### Weights and mix (§4, unchanged)

- **Surnames:** weight = 0.5 × share among bond names (groom, bride, surety) + 0.3 × share among militia men + 0.2 × share among Amherst heads, shares taken over the names that survive the junk rule.
- **Men's given names:** the same mix, from grooms and sureties, militia men, and Amherst men.
- **Women's given names:** share among brides only.
- **Counties:** the Virginia counties that existed in 1810–1822 (102 in the 1820 census, plus Pocahontas 1821 and Alleghany 1822; formation dates in `m879_build.py`), each checked to appear in RN04. **Deviation from §4:** the militia rolls name too few counties (and those mostly coastal) to weight by, so the weights are: Bedford 6; its adjoining counties of 1820 (Campbell, Franklin, Botetourt, Rockbridge, Amherst, Pittsylvania) 3; every other county 1.
- **Towns:** RN06 populated places in Virginia whose name occurs at least 3 times in RN04 (Martin, 1835) and is not a county name; weight = √(mentions in RN04 + RN05).
- **Local places** (party list only): RN06 Bedford features of class Stream, Summit, Gap, Ridge, Valley, Spring or Crossing whose name occurs at least once in RN04 or RN05; weight = 1 + mentions. If fewer than 20 qualify, all Bedford streams are used with weight 1.
- **States and relations:** the placeholder lists of `b3_fabrication_model` (`STATES`, `RELS`) are kept: they are not names of people, and §4 does not change them.

### OCR check

200 extracted names (person records before the junk rule, drawn at random with seed 879) are listed with their source line and judged by hand (Claude) as correct reading / OCR error / not a name. The error rate is reported before and after the junk rule.

### Amendment 1 (2026-12-10 23:35 UTC, after the first build run and before any test or control was run)

The first build showed three things the rules above did not foresee. They are fixed here; nothing else changes.

1. **RN01's OCR splits most pages into column blocks** (GROOM, BRIDE, day, DATE, BONDSMAN). Only 196 lines keep a whole bond on one line, and the blocks cannot be re-aligned row by row (block lengths differ by page because of wrapped and lost lines). So the bonds are read per block: grooms (`Surname, Given`), brides and bondsmen (2–4 capitalized words, marker `- mo.`/`- pt.` as before), plus the one-line bonds. **The 1795–1825 year filter is dropped** (it cannot be applied to block-read names); RN01 therefore contributes Bedford names of 1800–1853. This is a deviation from §4.
2. **Sex check.** Block reading lets some groom and bondsman lines fall into bride blocks (`john`, `thomas` as brides). A name is a woman's given name only if brides carry it more often than grooms, sureties and militia men together; a men's given name is dropped if brides and Amherst women carry it more often than men.
3. **Towns.** GNIS populated places matched in RN04 brought in rivers and ordinary words (`potomac`, `john`, `indian`, `union`). Towns are now: RN04's own entry headings of post towns, villages and offices (`LIBERTY, P. V.`; `LYNCHBURG. The town of`), plus GNIS populated places mentioned at least 3 times in RN04 that are not also the stem of a GNIS natural feature (`Potomac River` → `potomac`), not a given name or surname of the vocabulary, not more often lower case than capitalized in RN04, and not on a short hand stoplist (`TOWN_STOP` in `m879_build.py`: ordinary words, titles, regions and out-of-state names). Weight √(mentions), at least 1.

## 7. Phase 2 method as run (written before the freeze)

### The vocabulary built (`data/derived/real_names/vocab_real/`, `build.json`)

- **Records read:** RN01 7,267 person records (2,281 grooms, 2,857 brides, 2,129 bondsmen; 196 whole one-line bonds), RN02 15,484 militia men, RN03 922 Amherst heads.
- **Kept after the junk rule:** 847 surnames, 309 men's given names, 196 women's given names, 104 counties, 113 towns, 34 Bedford local places (creeks, mountains, knobs). The rule removed 46% of surname tokens, 15% of men's given-name tokens and 33% of women's (mostly OCR variants and one-source names).
- **Most frequent:** surnames smith, jones, taylor, johnson, mitchell, brown, white, davis, leftwich, thomas; men john (17%), william (11%), james, thomas, george; women mary, nancy, polly, elizabeth, sarah, sally, martha; towns staunton, lynchburg, winchester, petersburg, fredericksburg, ... new london, liberty, fincastle; places sandy creek, stony creek, big spring, mill creek, terrapin mountain.
- **Compared with the placeholder:** given names are far more concentrated (john + william = 28% of men against a uniform 1/60 each), surnames come from 847 real Bedford and Virginia families instead of 100 common modern ones, and the counties are only those of 1810–1822.
- **OCR check (200 records, seed 879, judged by Claude; `ocr_sample.json`):** 22 of 200 extracted records (11%) are OCR misreadings or wrong-role lines. Of the 102 records whose given name and surname both survive the junk rule, 2 are wrong (2.0%: `mery crews` for Mary, and a groom line read as a bride).
- **Sample A2 entries** (seed 3): `richard weeks father thomas wife polly of cumberland county | caleb rucker mother mary williamson warm springs | charles taylor brother jesse of botetourt county | nathaniel shoemaker brother edward of craddock creek`.

### Pools and arms

- Each arm's 4,000 × 1,000-letter pool (seed 1885) is in `data/derived/real_names/pool_<arm>.npy`. The A0 pool is identical to `b3_fabrication_model.NAMES` (checked), so the swap itself changes nothing.
- A fix in `m879_names`: with multi-word real names (`new london`), the generators counted characters instead of letters and came out a few letters short; they now count letters. The placeholder output is unchanged (self-test passes).

### What each rerun changes, and only that

- **H133** (`m879_run iso_power`, `iso_sims`): `cycles_isomorphs.b3_like_plaintext` is replaced in-process by the arm's generator (A1: the same two styles with real names; A2/A2b: the party template). Encoders (table tuned to B3's distinct count and IoC; G_scan fitted to B3), the LR statistic, Westfall–Young and the shuffle and recency_local50 nulls are the module's own. **Size:** 100 ciphers × 200 null draws per cell (the original used 40 × 100); A0 is rerun at the same size for a like-for-like comparison. Posterior-predictive sims: 1,000 per encoder and style (original 200).
- **H177/H178** (`fab_tables`, `fab_analyze`): `b3_fabrication_model.NAMES` is replaced by the arm's pool and the cache moved to `data/derived/real_names/fab_<arm>/`. The F, G_scan_E and G_table_E reference tables do not use names and are the original files (linked, read only). 300,000 prior simulations and 300,000 importance draws per model, as in the original.
- **H168** (`gap`): `gap_decode.names_stream` (the plaintext source) and the names language model (trigram on a 1,000,000-letter stream, mixed 0.7/0.3 with prose, as the module builds it) are rebuilt from the arm's generator; the B3-fitted scanners are refitted with the arm's plaintext. 24 H1 and 24 H0 calibration ciphers per arm (the original had 12 and 12).
- **H150** (`m879_keyless`): M8.24's encoder and controls (B3's distinct-symbol ratio and gap-1 count), the frozen M8.9 solver, its configurations (base, gaz, cribs) and thresholds (`thresholds.json`, frozen 2026-12-05). Only the name-list plaintext changes; the encoder's two knobs are re-tuned on the arm's names with M8.24's own tuning procedure (A1: alpha 25.2, lam_reach 541; A2: alpha 17.7, lam_reach 776; both reach ratio 0.42–0.43 and 161–171 gap-1 pairs against B3's 168). 10 controls per configuration and 8 at B1 part 2's shape, per arm.
- **H153** (new pair test, `kl153_*`): see the module docstring. M8.9 never tested B1 part 2 and B3 under one key, so the pair test is built here with its own nulls (30 shuffled, 30 fabrication-model) and 10 name-list controls per arm at the pair's shape (932 numbers, ratio 0.379, 213 gap-1 pairs).

### Deviations from §4

1. **RN08 was not approved**, so the bonds come from RN01 only. The mix ratios (0.5 bonds, 0.3 militia, 0.2 Amherst) are kept.
2. **RN01's year filter was dropped** (amendment 1): its OCR splits the columns, so names cannot be tied to dates. RN01 contributes Bedford names of 1800–1853.
3. **Militia names are statewide**, and **county weights are by adjacency, not militia counts** (§6): the rolls name too few counties.
4. **Towns:** amended rule and stoplist (amendment 1).
5. **H150, "the names language model is retrained":** the M8.9 solver has no names language model. Its score is the period-prose order-7 model; the gazetteer of the `gaz` configuration is part of the frozen solver. Both stay unchanged, so the thresholds and B3's own score stay as they are. Only the controls change.
6. **A2b** is run for H133 and H177/H178 only, not for the solvers or H168 (compute).
7. **H133 and H168 sizes** are larger than the originals (above); A0 is rerun or recomputed at the same size for H133. For H168, A0 is the original 12 + 12 calibration (read only).
8. **H153** is a new pair test (above), not a rerun: nothing existed to rerun.

### Shared modules

None was edited. The generator swap happens only inside `m879_run` processes (attribute assignment after import). Outputs go to `data/derived/real_names/` and `results/real_names.*` only.

## 8. Pre-registration (thresholds and control power, frozen before the real B3 and B1 part 2 pass)

Nothing below has been compared with B3 or B1 part 2. B3's existing scores that do not depend on the plaintext generator (H133's family-wise p 0.81–0.92; the M8.9 solver's B3 scores) are not re-run; the scores that do depend on it (H133's posterior-predictive percentile, H177/H178's ABC on B3, H168's decode of B3 with the arm's names LM, and the new H153 pair) are computed only after this section is committed.

### Decision rules (frozen)

- **Bands** (acceptance_rule.md C) on control power at family-wise α = 0.01: ≥ 0.8 closed, 0.5–0.8 evidence against, < 0.5 too weak to decide; a band applies only if the real cipher is not significant.
- **Which arm decides.** Each rerun row (H133, H150, H153, H168, H177, H178) is banded under **A1** (its own structure, real names). **H297** is read under **A2** (real names in the pamphlet's layout), test by test. A2b is sensitivity only.
- **H133 power:** table_B3reuse encoder (the hypothesis: a list encoded with a table), LR family-wise p < 0.01, the lower of the two nulls; A1 terse style (H133's 'first last county'), A2 party template. Scan encoder and full style are reported, not banded.
- **H133 posterior-predictive "moved":** B3's percentile falls below 99.5% under A1 or A2 for table_B3reuse or scan_B3fit (any name style), i.e. more than 0.5% of 1,000 simulated encodings have LR at or below B3's at every κ.
- **H177/H178:** leave "evidence against" only if the real-name family (G_scan_N for H177, G_table_N for H178) fails at most 1 of the 23 held-out statistics (two-sided predictive p < 0.05) and P(R1 ≤ 2) ≥ 0.05 in 20,000 posterior-predictive replicates. A1 decides the rows; A2 and A2b are reported.
- **H168:** B3 (decoded with the arm's names LM, 10 shuffles) is significant if d_Lambda or z_lm exceeds `threshold_fw01` = max(H0 mean + 2.576 sd, H0 max) (α = 0.01 over the two statistics). Power for the band is d_Lambda's (the declared detection score); H0's 95th percentile is also reported, as in the original.
- **H150:** M8.9's frozen thresholds; power = share of the arm's name-list controls above them.
- **H153:** the pair B1[206:] + B3 (and B1[207:] + B3) is significant if its S exceeds the pair threshold below (2 solver runs each).

### Thresholds and power

Frozen 2026-12-11 01:06:48 UTC (2026-12-10 20:06:48 EST), `data/derived/real_names/frozen.json`.

**H133, isomorph LR test: control power** (family-wise p < 0.01 / < 0.05; shuffle / recency_local50 nulls; 100 ciphers x 200 null draws each)

| Encoder / plaintext | A0 | A1 | A2 | A2b |
|---|---|---|---|---|
| scan_B3fit/names_full | 0.77 / 0.72 (a0.05: 0.88 / 0.91) | 0.67 / 0.71 (a0.05: 0.90 / 0.88) |  |  |
| scan_B3fit/names_terse | 0.59 / 0.66 (a0.05: 0.82 / 0.76) | 0.45 / 0.35 (a0.05: 0.61 / 0.60) |  |  |
| scan_B3fit/party |  |  | 0.68 / 0.68 (a0.05: 0.85 / 0.86) | 0.59 / 0.67 (a0.05: 0.86 / 0.83) |
| table_B3reuse/names_full | 0.29 / 0.31 (a0.05: 0.57 / 0.59) | 0.24 / 0.27 (a0.05: 0.50 / 0.51) |  |  |
| table_B3reuse/names_terse | 0.19 / 0.13 (a0.05: 0.37 / 0.37) | 0.11 / 0.11 (a0.05: 0.26 / 0.23) |  |  |
| table_B3reuse/party |  |  | 0.31 / 0.34 (a0.05: 0.52 / 0.55) | 0.33 / 0.33 (a0.05: 0.52 / 0.54) |

**H177/H178, prior predictive of repeated pairs** (P(R1 <= 2) in 300,000 prior simulations; B3 has R1 = 2)

| Model | A0 | A1 | A2 | A2b |
|---|---|---|---|---|
| G_scan_N | 0.0229 | 0.0273 | 0.0162 | 0.0170 |
| G_table_N | 0.0358 | 0.0388 | 0.0293 | 0.0303 |
| F | 0.1074 | 0.1074 | 0.1074 | 0.1074 |
| G_scan_E | 0.0326 | 0.0326 | 0.0326 | 0.0326 |
| G_table_E | 0.0436 | 0.0436 | 0.0436 | 0.0436 |

**H168, gap decoding (B3_names): thresholds and power**

| Arm | n H1/H0 | d_Lambda: H0 q95, power; threshold fw 0.01, power; AUC | z_lm: same |
|---|---|---|---|
| A0 | 12/12 | -22.60, 0.50; -9.55, 0.42; 0.73 | 1.60, 0.42; 3.30, 0.25; 0.72 |
| A1 | 24/24 | -16.54, 0.50; 7.68, 0.21; 0.85 | 0.93, 0.42; 9.90, 0.08; 0.79 |
| A2 | 24/24 | -9.18, 0.54; 10.59, 0.42; 0.87 | 5.65, 0.17; 8.08, 0.12; 0.79 |

**H150, key-free solver (M8.9, frozen thresholds of 2026-12-05): control power on name-list controls**

| Arm | Test | Kind | Above threshold | Power (Wilson 95%) | Mean / max accuracy | Threshold |
|---|---|---|---|---|---|---|
| A1 | base|B1P2 | names | 0/8 | 0.00 (0.00-0.32) | 0.11 / 0.15 | -1.411 |
| A1 | base|B3 | names | 0/10 | 0.00 (0.00-0.28) | 0.18 / 0.32 | -1.974 |
| A1 | cribs|B3 | names_cribs | 0/10 | 0.00 (0.00-0.28) | 0.13 / 0.21 | -1.979 |
| A1 | gaz|B3 | names | 0/10 | 0.00 (0.00-0.28) | 0.15 / 0.29 | -1.970 |
| A2 | base|B1P2 | names | 0/8 | 0.00 (0.00-0.32) | 0.07 / 0.12 | -1.411 |
| A2 | base|B3 | names | 0/10 | 0.00 (0.00-0.28) | 0.14 / 0.26 | -1.974 |
| A2 | cribs|B3 | names_cribs | 0/10 | 0.00 (0.00-0.28) | 0.13 / 0.21 | -1.979 |
| A2 | gaz|B3 | names | 0/10 | 0.00 (0.00-0.28) | 0.15 / 0.26 | -1.970 |

**H153, B1 part 2 + B3 under one key (new pair test, frozen M8.9 solver, base configuration)**

| Null | n | Mean ± sd (max) | Mean + 2.576 sd |
|---|---|---|---|
| Shuffled B1[206:] + B3 | 30 | −2.359 ± 0.028 (−2.309) | −2.286 |
| Fabrication model (fab B1P2 + fab B3) | 30 | −2.355 ± 0.068 (−2.212) | −2.179 |

- **Threshold S = −2.179** (per letter, order-7).
- **Control power** (932-number name-list controls, M8.24 encoder tuned to ratio 0.379 and 213 gap-1 pairs): A1 0/10 (Wilson 0–0.28; mean accuracy 0.17, max 0.43), A2 0/10 (0–0.28; mean 0.12, max 0.27).

### Bands implied by the frozen power (before any real score)

| Row | A1 power (α 0.01) | A1 band | A2 power | A2 band | Original |
|---|---|---|---|---|---|
| H133 (table, terse / party) | 0.11 | too weak to decide | 0.31 | too weak to decide | 0.48–0.50 at α 0.05, too weak |
| H150 (base, gaz, cribs; B3) | 0.00 / 0.00 / 0.00 | too weak to decide | 0.00 / 0.00 / 0.00 | too weak to decide | not measured (M8.24: 0–5%) |
| H153 (pair) | 0.00 | too weak to decide | 0.00 | too weak to decide | not measured |
| H168 (d_Lambda) | 0.21 | too weak to decide | 0.42 | too weak to decide | 0.42–0.50 |
| H177/H178 | decided by the ABC on B3 (rule above) | | | | evidence against |

So for H133, H150, H153 and H168, no real score can move the band: their power stays below 0.5 with real names. Only a significant real score (a find) would matter, and the post-freeze pass checks for one.

## 9. Results (real pass after freeze commit ca82b88, 2026-12-10 20:07:21 EST)

The first real score was computed at 20:07:26 EST, five seconds after the freeze commit. Every rule applied below is the frozen one in §8.

### Side by side: control power (family-wise α = 0.01) and B3's position

| Test | A0 (placeholder) | A1 (real names, own structure) | A2 (real names, pamphlet layout) | A0 − A1 | B3 (real) |
|---|---|---|---|---|---|
| H133, table, terse / party (power, lower null) | 0.13 | 0.11 | 0.31 | +0.02 | family-wise p 0.81–0.92 (not re-run; does not depend on the generator) |
| H133, table, full style | 0.29 | 0.24 | — | +0.05 | |
| H133, scan, terse / party | 0.59 | 0.35 | 0.68 | +0.24 | |
| H133, scan, full style | 0.72 | 0.67 | — | +0.05 | |
| H133 posterior-predictive, table, terse / party: P(sim LR ≤ B3 at all κ), 1,000 sims | 0.011 (98.9th pct) | 0.044 (95.6th) | 0.009 (99.1st) | | |
| same, table, full style | 0.004 (99.6th) | 0.003 (99.7th) | — | | |
| same, scan, terse / party | 0.014 (98.6th) | 0.021 (97.9th) | 0.003 (99.7th) | | |
| same, scan, full style | 0.002 (99.8th) | 0.008 (99.2nd) | — | | |
| H150, base / gaz / cribs (B3 shape) | not measured (M8.24: 0–5% on its own name lists) | 0/10, 0/10, 0/10 (Wilson upper 0.28) | 0/10, 0/10, 0/10 | — | no language (M8.9; unchanged solver and thresholds) |
| H150, base, B1 part 2 shape | — | 0/8 | 0/8 | — | no language (M8.9) |
| H153, pair B1[206:] + B3 | not measured | 0/10 (mean accuracy 0.17) | 0/10 (0.12) | — | S −2.407 / −2.401 (B1[206:]), −2.403 / −2.382 (B1[207:]); threshold −2.179; not significant |
| H168, d_Lambda at fw 0.01 (AUC) | 0.42 (0.73) | 0.21 (0.85) | 0.42 (0.87) | +0.21 | A1: d_Lambda −23.4 (threshold 7.68), z_lm 0.33 (9.90); A2: −36.0 (10.59), 0.45 (8.08); not significant, and below H0's 95th percentile too |
| H168, z_lm at fw 0.01 | 0.25 | 0.08 | 0.12 | +0.17 | |
| H177 (G_scan_N): held-out fails; P(R1 ≤ 2); R1 median | 5/23; 0/20,000; 36 | 5/23; 0/20,000; 34 | 5/23; 0/20,000; 40 | | B3 R1 = 2 |
| H178 (G_table_N): same | 7/23; 0/20,000; 32 | 7/23; 0/20,000; 30 | 7/23; 0/20,000; 37 | | |
| F (fabrication), for reference | 1/23; 0.075 | 2/23; 0.080 | 1/23; 0.080 | | |

A2b (abbreviations 0.3) matches A2: H133 power 0.33 (table) and 0.59 (scan), percentiles 99.2nd and 99.7th; H177 5/23 and H178 7/23 fails, 0 of 20,000 replicates with R1 ≤ 2.

**The effect of real names (A0 − A1):** real names make every name-list test weaker or leave it the same. Real given names are concentrated (john and william are 28% of men), so the plaintext repeats more and its isomorphs are less distinctive. H133's terse scan power falls from 0.59 to 0.35, and H168's power halves. Real surnames and places do not bring the fabrication families any closer to B3: they still predict about 30–40 repeated pairs where B3 has 2.

### Bands

| Row | Rule (§8) | Result | Band |
|---|---|---|---|
| H133 | A1 table/terse power 0.11 | not significant; power < 0.5 | **too weak to decide** (unchanged) |
| H133, posterior-predictive | "moved" if P > 0.005 under A1 or A2 | P = 0.044 (A1 table terse), 0.021, 0.008, 0.009: **moved** by the frozen rule | see note |
| H150 | A1 power 0/10 per configuration | power < 0.5 | **too weak to decide** (unchanged; power now measured: 0, Wilson upper 0.28) |
| H153 | A1 power 0/10; pair not significant | power < 0.5 | **too weak to decide** (unchanged; power now measured) |
| H168 | A1 d_Lambda power 0.21 | not significant; power < 0.5 | **too weak to decide** (unchanged; power lower than recorded) |
| H177 | G_scan_N fails ≤ 1 of 23 and P(R1 ≤ 2) ≥ 0.05? | 5/23 and 0/20,000 | **evidence against** (unchanged) |
| H178 | G_table_N, same rule | 7/23 and 0/20,000 | **evidence against** (unchanged) |
| H297 (A2) | per test under A2 | H133 0.31, H150 0, H153 0, H168 0.42: all < 0.5; H177/H178 under A2: 5/23 and 7/23, P(R1 ≤ 2) = 0 | **too weak to decide** for the key-free tests; **evidence against** a genuine scan or table encoding of a real-name list (fabrication model) |

**Note on H133's percentile.** The frozen rule says the misfit moved, and the report states it so. Two facts limit what that means. First, A0 at the same size (1,000 simulations, against the original 200) already gives 98.6–99.8%: the recorded "99.5–100%" was partly the resolution of 200 simulations. Second, real names move the table/terse percentile from 98.9% to 95.6% and leave the others at 97.9–99.7%. B3's coincidence structure still sits in the low tail of every real-name encoding: below 95% of them in the most favorable case. H133's band does not depend on the percentile and stays too weak to decide.

### What this means for H297

Replacing the synthetic vocabulary with real Bedford County and Virginia names of 1800–1853 does not make any name-list test stronger. The key-free tests (H133, H150, H153, H168) were too weak to decide with the placeholder and remain so, with lower measured power. The fabrication model's misfit for a genuinely encoded name list (H177, H178) does not depend on which names are used. The worry behind H297, that synthetic names had misstated the power, holds in one direction only: the recorded powers were, if anything, optimistic.
