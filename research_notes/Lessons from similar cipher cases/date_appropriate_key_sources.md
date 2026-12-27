# Date-appropriate key-text sources for Beale B1 and B3 (outside Project Gutenberg): an inventory and how to get the text in bulk

Scope note: this covers key-text classes and digital collections that a word-count (book-cipher) key search for B1 (numbers up to 2906) and B3 (numbers 1–975) could use, other than Project Gutenberg, which the project has already searched. Live checks were run on 2026-12-04 against the Library of Congress (loc.gov) API, the Internet Archive advancedsearch API and the GitHub API, with one request every 2–4 seconds. Counts marked "(live query)" come from those checks. No collection was downloaded.

## Q1. Which key-text classes might an 1820s Virginian (or an 1880s Lynchburg author) plausibly have used, beyond the literature already in Gutenberg?

### Takeaway
The most promising classes outside Gutenberg are (a) **specific period printings** of texts Gutenberg holds only in modern or other editions (the DoI and founding documents, KJV Bibles, Webster's speller and dictionary, Watts/BCP). Their front matter, headings, apocrypha, notes and spelling change the word numbering. (b) **Virginia legal and Masonic manuals of 1805–1820**, which have been scanned on the Internet Archive (IA) as OCR only. (c) **Virginia newspapers of 1820–1825**, above all the Lynchburg *Virginian* (1822 onward) and the Fincastle papers, which are on Chronicling America as OCR. Hand-keyed versions exist mainly for pre-1801 imprints (Evans-TCP), founding documents (Avalon, Founders Online) and a few modern scholarly editions.

### Cited Findings

**Founding and Virginia legal documents**
- The Avalon Project (Yale) hosts hand-keyed HTML of the Virginia Declaration of Rights (https://avalon.law.yale.edu/18th_century/virginia.asp), the Articles of Confederation (https://avalon.law.yale.edu/18th_century/artconf.asp), the Louisiana Purchase treaty (https://avalon.law.yale.edu/19th_century/louis1.asp) and the Declaration of Independence (https://avalon.law.yale.edu/18th_century/declare.asp). All four URLs returned HTTP 200 on 2026-12-04. The guessed URL for the 1776 Virginia Constitution (`/18th_century/va05.asp`) returned 404; the colonial charters and state constitutions menu is at https://avalon.law.yale.edu/subject_menus/statech.asp. — [Avalon Project](https://avalon.law.yale.edu/subject_menus/statech.asp)
- *The Revised Code of the Laws of Virginia* (1819) is on IA as item `the-revised-code-of-the-laws-of-virginia-1819` (OCR, live query). — [Internet Archive](https://archive.org/details/the-revised-code-of-the-laws-of-virginia-1819)
- Founders Online holds more than 180,000 documents of Washington, Adams, Franklin, Jefferson, Hamilton, Jay and Madison, transcribed from the documentary editions. — [NARA dataset page](https://www.archives.gov/open/nhprc/dataset-founders-online)

**Bibles (KJV printings)**
- IA has 98 items titled "Holy Bible" dated 1810–1822 (live query), including a Boston printing by Greenough and Stebbins (`holybiblecontai26unkngoog`) and London/Oxford printings with notes. They are page-image OCR. — [IA advancedsearch](https://archive.org/advancedsearch.php)

**Dictionaries and spellers**
- Webster's 1828 *American Dictionary* is on IA and has been parsed into open datasets: CrossCrusaders/Websters1828API (MIT, JSON) and akaitsurugi/webster1828 (CSV). — [Lehigh exhibit](https://exhibits.lib.lehigh.edu/exhibits/show/dictionaries/english-dictionaries/1828-webster); [Websters1828API](https://awesome.ecosyste.ms/projects/github.com%2FCrossCrusaders%2FWebsters1828API); [webster1828](https://codeberg.org/akaitsurugi/webster1828)
- I found no source confirming a Gutenberg or other clean transcription of a specific pre-1822 edition of Webster's *American Spelling Book* (Blue-Back Speller). — (search returned nothing; see Gaps)

**Almanacs**
- An IA query for almanacs with "Virginia" in the title or Richmond as publisher, dated 1810–1825, returned 0 items (live query). — [IA advancedsearch](https://archive.org/advancedsearch.php)

**Hymnals and prayer books**
- The 1789 American Book of Common Prayer is hand-transcribed at Justus (https://justus.anglican.org/resources/bcp/1789/BCP_1789.htm; HTTP 200 on 2026-12-04). — [Justus BCP 1789](https://justus.anglican.org/resources/bcp/1789/BCP_1789.htm)

**Masonic texts (OCR on IA; live query)**
- Thomas Smith Webb's *Freemason's Monitor*: 1797 (`the-freemasons-monitor-or-illuistrations-of-masonry-1797`, `bim_eighteenth-century_the-freemasons-monitor_royal-arch-mason_1797`), 1808 (`freemasonsmonit00webbgoog`) and 1818 (`freemasonsmonit01webbgoog`, `freemasonsmonit02webbgoog`). — [IA](https://archive.org/details/freemasonsmonit01webbgoog)
- *Ahiman Rezon*: 1783 (`ahimanrezonabrid00derm`), 1790 (`bim_eighteenth-century_fratrimonium-excel-sum-_worthy-brother_1790`), 1805 (`ahimanrezonmason00free`, `ahiman_rezon_NC`) and 1825 (`ahimanrezonconta00free`); also Cole's *Freemasons' Library and General Ahiman Rezon* of 1817 (`freemasonslibra00colegoog`). 13 hits in all for 1780–1825. — [IA](https://archive.org/details/ahimanrezonmason00free)

**Newspapers (Virginia 1815–1825, Chronicling America, live query)**
- There are 5,287 Virginia pages dated 1815–1825. By title: Alexandria Gazette & Daily Advertiser 1817–22 (1,303), Richmond Enquirer (1,018), Alexandria Gazette, Commercial and Political 1812–17 (664), Alexandria Gazette & Advertiser 1822–24 (365), **The Virginian (Lynchburg) 1822–29 (344)**, Alexandria Herald (258), Norfolk Gazette and Publick Ledger 1804–16 (250), Virginia Argus (180), Constitutional Whig (160), Phenix Gazette (158). — [loc.gov Chronicling America API](https://www.loc.gov/collections/chronicling-america/?dates=1815/1825&fa=location_state:virginia&fo=json)
- Lynchburg, 1815–1825: 345 pages. Of these, The Virginian has 43 pages in 1822, 103 in 1823, 100 in 1824 and 101 in 1825, and the Lynchburg Star has 1 page. — [loc.gov API](https://www.loc.gov/collections/chronicling-america/?dates=1815/1825&fa=location_state:virginia|location_city:lynchburg&fo=json)
- Fincastle (Botetourt County): Herald of the Valley 1820–23 (41 pages), Fincastle Mirror 1823–25 (82). Winchester: Winchester Gazette (86), Winchester Republican 1819– (39). — [loc.gov API](https://www.loc.gov/collections/chronicling-america/?dates=1815/1825&fa=location_state:virginia|location_city:fincastle&fo=json)
- Lynchburg, 1880–1886: **0 pages** on Chronicling America (live query). The 1880s Lynchburg *Daily Advance* (1881–1883) is on the Library of Virginia's Virginia Chronicle. — [loc.gov API](https://www.loc.gov/collections/chronicling-america/?dates=1880/1886&fa=location_state:virginia|location_city:lynchburg&fo=json); [LVA Uncommonwealth title list](https://uncommonwealth.lva.virginia.gov/?p=11669)
- The *Missouri Gazette* (St. Louis) ran from 26 July 1808 to 6 March 1822. The State Historical Society of Missouri holds it, and microfilm runs exist. Chronicling America has essentially no Missouri pages for 1808–1825 (1 mis-dated hit, live query). — [SHSMO index](https://shsmo.org/node/362); [UMSL list](https://umsl.edu/mercantile/pott/research/pdfs/newsp-by-date.pdf)

**Travel and western narratives**
- The University of Nebraska's *Journals of the Lewis and Clark Expedition* (the Moulton edition) is encoded as TEI P5, one file per date, served from paths such as https://lewisandclarkjournals.unl.edu/media/data/lewisandclark/source/tei/lc.jrn.introduction.v11.xml. — [CDRH blog](https://cdrhdev.unl.edu/log/2017/lewis-and-clark-1); [Technical summary](https://lewisandclarkjournals.unl.edu/item/lc.about.technicalsummary)
- IA searches for Pike's *Expeditions* with a 1810–1811 title/date filter returned 0 hits (live query; the metadata may simply differ). — [IA advancedsearch](https://archive.org/advancedsearch.php)

**Fiction**
- Wright American Fiction covers 1851–1875: 2,887 volumes (1,004 fully edited and encoded, 1,883 unedited) by 1,450 authors. A GitHub repository, iulibdcs/Wright-American-Fiction, exists. — [TEI-C project page](https://tei-c.org/activities/projects/wright-american-fiction-1851-1875/); [IU GitHub](https://github.imc.re/iulibdcs/Wright-American-Fiction)

### Inferences
- **Priority ranking of key-text classes** (likelihood × feasibility of an exact text):
  1. **DoI-family and founding documents in period printings** (see Q4). B2 proves the encoder used this class. Variant numberings of the DoI, together with nearby texts such as the Articles of Confederation, the Constitution, Washington's Farewell Address and the Virginia Declaration of Rights (often printed alongside the DoI in almanacs, Laws of the U.S. and *Biography of the Signers*), are the cheapest, highest-prior tests. Small corpus, and many hand-keyed sources.
  2. **Texts used as a whole book from page 1**: KJV Bible (Genesis 1 or the Preface), BCP 1789, Webster's speller, Watts's hymns, Webb's Monitor, the 1819 Revised Code. Gutenberg's KJV and others start at different points; a period printing's title page, dedication, "To the Reader" and chapter summaries shift word n. A search should test both "start at title page" and "start at first body text" for each edition.
  3. **Lynchburg/Bedford-area newspapers of 1820–1823** (The Virginian, Fincastle papers, Richmond Enquirer). The story's 1822 Lynchburg setting makes them topically apt, but the OCR is noisy (see Q3) and Matyas judged B2's key to be a book rather than a newspaper (see Q4).
  4. **Pre-1801 American imprints in Evans-TCP** (sermons, almanacs, readers, DoI printings). These are exact text, so they are cheap to test exhaustively, and books printed before 1801 were still in circulation in 1820.
  5. **1880s Lynchburg material** for the hypothesis that the pamphlet author made B1 and B3: Virginia Chronicle's 1880s Lynchburg papers, and 1880s books not in Gutenberg (HathiTrust/IA OCR).
- Almanacs are hard to obtain at scale: IA metadata for Virginia almanacs of 1810–1825 is sparse, and Readex Early American Imprints Series II (licensed) is the likely main source.

### Gaps
- No confirmed clean digital text of a pre-1822 edition of Webster's *American Spelling Book*; IA scans of individual editions probably exist but were not checked.
- No confirmed digital copy of Warrock's or other Richmond almanacs of 1815–1825. Library of Virginia or AAS holdings were not checked.
- Pike's 1810 *Account of Expeditions* and the 1814 Biddle/Allen *History of the Expedition* of Lewis and Clark: their presence in Gutenberg or IA was not verified. The UNL Moulton text is a modern transcription of the manuscripts, not a text an 1820s reader saw.
- No Santa Fe trade accounts from before 1822 were identified. Most published accounts (for example Gregg, 1844) post-date the story.
- The URL of Avalon's 1776 Virginia Constitution was not confirmed.

## Q2. Which digital collections hold full text, and how big, how exact and how bulk-accessible are they (with terms and politeness)?

### Takeaway
The best open, exact, date-appropriate sources are the TCP corpora: Evans-TCP (about 5,000 pre-1801 American imprints, hand-keyed, public domain, on GitHub and in Dropbox bulk zips), plus EEBO and ECCO for British books that circulated in America. Next come Founders Online (180k transcribed letters, JSON API), Avalon, DocSouth (TEI zips) and the Justus BCP. For 1801–1825 American imprints the only large open sources are page-OCR: HathiTrust (bulk by request through rsync) and the Internet Archive (`ia` tool). Readex Early American Imprints Series II, America's Historical Newspapers and Gale's ECCO need institutional access. COHA is licensed, and its download format removes 5% of words.

### Cited Findings

#### Summary table (priority order for an automated key search)

| Pri | Collection | Dates | Size | Text quality | Bulk access | Terms |
|---|---|---|---|---|---|---|
| 1 | Evans-TCP | Evans bibliography (to 1800) | ~5,000 texts (4,977 keyed), ~100M words | Double-keyed TEI, 99.995% target | GitHub `textcreationpartnership/N*****`; Dropbox/Box bulk; VEP plain-text zip (198 MB) | Public domain, no license terms |
| 1 | Avalon / Founders Online / Justus BCP | 1600s–1830s | Avalon ~hundreds of documents; Founders >180,000 docs | Hand-keyed | Avalon: polite per-page fetch; Founders: JSON API + 54 MB metadata | Founders: CC BY-NC 4.0 (data.gov) |
| 2 | ECCO-TCP / EEBO-TCP | 1700s / 1473–1700 | ~3,000 texts, 138M words / ~64,000 texts, 1.6B words | Double-keyed TEI | Dropbox/Box bulk; GitHub (EEBO) | Public domain |
| 2 | Chronicling America (LoC) | 1770–1963; VA 1815–25 = 5,287 pages | ~20M scans overall | Page OCR (some reprocessed with Tesseract) | loc.gov API; Bulk OCR / Batch Data downloads | Public domain; 20 req/min JSON API |
| 2 | American Stories (Dell/Harvard re-OCR of Chronicling America) | same as Chronicling America | 1.14B content regions | Article-level re-OCR, "silver quality" | Hugging Face `dell-research-harvard/AmericanStories` by year | CC-BY-4.0 (parquet mirror) |
| 3 | Internet Archive (americana etc.) | all | americana 4.42M items; 104,952 texts dated 1800–25 in americana; 163,140 English texts dated 1800–25 across IA | Page OCR (`_djvu.txt`) | `ia download --search … --glob` | Item-level; retry on 429 |
| 3 | HathiTrust | all | 13.7M volumes in EF v1.0 | Page OCR | Datasets by request → rsync; Data API for a few volumes; EF = bag-of-words only | Non-commercial research; Google-digitized volumes need an institutional agreement |
| 3 | Virginia Chronicle (Library of Virginia) | 1700s–1900s | ~1.3M–7M pages (sources conflict); 672 titles | OCR, crowd-corrected | No documented bulk API found | — |
| 3 | DocSouth Data (UNC) | mostly 19th c. | 4 collections | "Structured, corrected" TEI + text | 4 zip files (BagIt) | Without restriction; credit UNC |
| 4 | Making of America (Michigan / Cornell) | mainly 1850–1877 | ~1,600 books + 10 journals (Michigan) | OCR | Cornell's set moved to HathiTrust (2018) | — |
| 4 | Wright American Fiction | 1851–1875 | 2,887 volumes | 1,004 fully encoded; rest unedited | GitHub iulibdcs | CC BY 4.0 (IU tei_text repository) |
| 5 | Google Books | all | — | OCR | No automated querying | Non-commercial PDFs, keep watermark |
| L | COHA (English-Corpora) | 1810/1820s–2000s | ~400–475M words | Corpus text with 10 of every 200 words replaced by "@" | Purchase; $495–$895/yr site license | Licensed; 50k-word redistribution cap |
| L | Readex EAI Series II (Shaw-Shoemaker 1801–1819), America's Historical Newspapers, Gale ECCO (full), Sabin | 1801–1819, etc. | large | OCR | Institutional only | Licensed |

#### Text Creation Partnership (Evans / ECCO / EEBO)
- Evans-TCP keyed and encoded 4,977 early American texts ("5,000 accurately keyed... SGML/XML text editions"). They are a subset of the imprints in Evans' bibliography. Search interface: http://quod.lib.umich.edu/e/evans. Also available at the Oxford Text Archive (https://llds.ling-phil.ox.ac.uk/llds/xmlui/handle/20.500.14106/8) and ARTFL (https://textual-optics-lab.uchicago.edu/evans). — [TCP Evans page](https://www.textpartnership.net/pages/evans-tcp.html)
- The TCP FAQ gives bulk downloads. Evans-TCP: https://www.dropbox.com/sh/inyy253jvytoxcu/AAAT9nMPo0sa5aXEgs5SC5aGa?dl=0 (backup https://app.box.com/s/zj7pzfokxde4glrhebxsavbbxzyr3ogz). ECCO-TCP: https://www.dropbox.com/sh/inhwjphw682i2gf/AAC8NixNye8Gp0smYBTly2Y9a?dl=0 (backup https://app.box.com/s/6jbuf443i145f97c4t56z3garu3u2j09). EEBO Phases 1 and 2: https://www.dropbox.com/sh/pfx619wnjdck2lj/AAAeQjd_dv29oPymNoKJWfEYa?dl=0 (backup https://app.box.com/s/jjzmnrx98dkvanipopz3nxkvymnjccht). The texts are public domain, "no license terms govern access or use", and attribution is suggested. Subsets are available by emailing tcp-info@umich.edu. Approximate sizes: EEBO ~64,000 texts (Phase I 25,000; Phase II ~40,000), 1.6B words; ECCO ~3,000 books, 138M words; Evans ~5,000 books, 100M words. The P5 XML for EEBO-1, Evans and ECCO is said to be on GitHub; EEBO-2 P5 is not. — [TCP FAQ](https://www.textpartnership.net/pages/faq.html)
- GitHub organization `textcreationpartnership` (the API reports 50,000 public repos, which may be a cap). The repo `textcreationpartnership/N00001` holds `N00001.xml` (938 KB), raw at https://raw.githubusercontent.com/textcreationpartnership/N00001/master/N00001.xml; the `N` prefix is the Evans-TCP ID series. `A00001` (EEBO) exists. A search for `K000001` (ECCO-style ID) found no repo (live GitHub API, 2026-12-04). — [GitHub API](https://api.github.com/orgs/textcreationpartnership)
- The VEP (Wisconsin) Evans-TCP "SimpleText" corpus has 5,012 plain-text files plus a metadata CSV, about 198 MB zipped, in standardized-spelling and original-spelling versions. — [VEP TCP Collection](https://pages.graphics.cs.wisc.edu/VEPHugo/corpora/tcpcollection)
- TCP accuracy target: 99.995% or better (≤1 error per 20,000 characters). Pages are keyed by more than one person and the results compared. A library-based proof team samples about 5% of the text and sends texts below threshold back for rekeying. — [Wikipedia TCP](https://en.wikipedia.org/wiki/Text_Creation_Partnership); [TCP "results of keying"](https://textcreationpartnership.org/?p=64); [CERL 2014 slides](https://www.cerl.org/_media/services/seminars/when_not_to_ocr_-_the_experience_of_eebo-tcp_-_cerl_annual_seminar_-_2014-10-28.pdf). An independent caution: vendors' double-keying accuracy figures (99.95–99.98%) are usually estimated from small samples. — [Haaf, Wiegand & Geyken 2013](https://edoc.bbaw.de/opus4-bbaw/files/2058/HaafWiegandGeyken_CorrectnessDoubleKeying_2013_jTEI4.pdf)

#### HathiTrust
- Public-domain full-text OCR is available in bulk only by request, for non-commercial research. Approved requesters get an rsync endpoint. Volumes not digitized by Google are available on request; Google-digitized volumes depend on whether the requester's institution has a distribution agreement with Google. For a few volumes, use the Data API instead. — [HathiTrust datasets](https://hathitrust.org/datasets); [HTRC data access wiki](https://htrc.atlassian.net/wiki/spaces/COM/pages/43293057/HTRC+data+access)
- Extracted Features (EF) is page-level data: unigram counts, part-of-speech tags, header/footer detection and characters at line starts and ends. v0.2 covered 4.8M public-domain volumes (CC-BY 4.0); v1.0 covers 13.7M volumes, 5B pages and 2T tokens. — [HTRC 2015 release](https://old.www.hathitrust.org/htrc-releases-massive-dataset.html); [iSchool 2016](https://ischool.illinois.edu/news-events/news/2016/12/htrc-releases-new-dataset-features-extracted-over-13-million-volumes)
- Observed 2026-12-04: www.hathitrust.org pages return a Cloudflare "Just a moment… Enable JavaScript and cookies" challenge to curl. — (direct observation of https://www.hathitrust.org/datasets)

#### Internet Archive
- Live counts (2026-12-04): `collection:americana` = 4,423,826 items; americana texts dated 1800–1825 = 104,952; English-language texts dated 1800–1825 across all of IA = 163,140. — [IA advancedsearch](https://archive.org/advancedsearch.php?q=collection%3Aamericana&rows=0&output=json)
- The `ia` CLI can download every item matching a search (`ia download --search 'collection:…'`) or from an item list (`--itemlist itemlist.txt`). `--glob` restricts which files are fetched, for example `--glob="*_djvu.txt"` for OCR text only (the exact pattern is unverified). The CLI honors `Retry-After` on rate-limited responses. IA suggests GNU Parallel for concurrency. — [ia CLI docs](https://sources.debian.org/src/python-internetarchive/5.7.2-1/docs/source/cli.rst); [IA blog](https://blog.archive.org/2019/06/05/the-ia-client-the-swiss-army-knife-of-internet-archive/); [HISTORY.rst](https://sources.debian.org/src/python-internetarchive/5.7.2-1/HISTORY.rst)

#### Chronicling America (Library of Congress) and derivatives
- Coverage now reaches back to 1770, after Boston Public Library's Massachusetts titles were added in 2023. NDNP opened to pre-1800 material in 2016. — [NEH blog](https://neh.gov/blog/weve-got-issues-eighteenth-century-issues-chronicling-america-adds-early-newspapers); [NEH 2016](https://www.neh.gov/news/press-release/2016-08-31)
- Since 2025, Chronicling America is reachable only through the loc.gov API; the legacy chroniclingamerica.loc.gov API (2007–2025) is retired. — [LoC APIs](https://www.loc.gov/apis/additional-apis/chronicling-america-api/); [NDNP migration](https://loc.gov/ndnp/migration)
- The Datasets page (https://www.loc.gov/collections/chronicling-america/datasets/) lists "Bulk OCR" (OCR with minimal metadata) and "Batch Data" (images, OCR and metadata). It returned 403 to WebFetch. The legacy paths were chroniclingamerica.loc.gov/data/batches/ and /data/ocr/. — [search summary of LoC pages](https://www.loc.gov/collections/chronicling-america/about-this-collection/technical-information/); [LoC Signal blog 2017](https://blogs.loc.gov/thesignal/2017/09/using-data-from-historic-newspapers/)
- OCR is being reprocessed with Tesseract plus custom post-processing: about 245,000 pages across 52 batches as of 1 April 2026. — [LoC blog 2025](https://blogs.loc.gov/headlinesandheroes/2025/04/ocr-reprocessing/); [NDNP 2026 slides](https://loc.gov/ndnp/guidelines/docs/GASiteVisitDataAPI20260401.pdf)
- **loc.gov rate limits**: JSON/YAML API 20 requests/min (1-hour block if exceeded); Text Services, Image Services and /storage-services/ 150/min (1-hour block); MARCXML 30/min (72-hour block). 429s or CAPTCHA pages may appear even below these rates. Advice: add a delay before every call; pause on 429/CAPTCHA; keep page size ≤1,000; don't page past 100,000 results; facet by date. — [LoC "Working within limits"](https://www.loc.gov/apis/json-and-yaml/working-within-limits/)
- **American Stories** (Dell et al., Harvard): layout detection plus custom OCR over nearly 20M Chronicling America scans, producing 1.14B content regions as article-level text. It describes itself as "silver quality". Load by year, e.g. `load_dataset("dell-research-harvard/AmericanStories", "subset_years", year_list=["1820","1821","1822"])`. The parquet mirror `biglam/AmericanStories-parquet` is CC-BY-4.0 and warns that errors remain, especially for early years. — [arXiv 2308.12477](https://arxiv.org/abs/2308.12477v1); [GitHub](https://github.com/dell-research-harvard/AmericanStories); [HF parquet](https://huggingface.co/datasets/biglam/AmericanStories-parquet)
- Other Hugging Face derivatives exist: `RevolutionCrossroads/loc_chronicling_america_1770-1810` and `PleIAs/US-PD-Newspapers` (contents not inspected). — [HF 1770–1810](https://huggingface.co/datasets/RevolutionCrossroads/loc_chronicling_america_1770-1810); [PleIAs README](https://huggingface.co/datasets/PleIAs/US-PD-Newspapers/raw/main/README.md)

#### Virginia Chronicle (Library of Virginia)
- Site: https://virginiachronicle.com. Every title LVA delivered to Chronicling America is also on Virginia Chronicle, which adds Virginia titles outside NDNP scope. Page totals in LVA posts conflict (1.3M in older material, "over 4 million", "approaching seven million"); one listing gives 672 digitized titles. Registered users can correct OCR. Holdings include the Richmond Enquirer 1804–1815, the Lynchburg Virginian 1849–1860 and the Lynchburg Daily Advance 1881–1883. — [Virginia Chronicle](https://virginiachronicle.com); [LVA title list](https://uncommonwealth.lva.virginia.gov/?p=11669); [Virginia Memory](https://virginiamemory.com/collections/virginia_newspapers); [LVA spotlight](https://www.lva.virginia.gov/about/tnn/spotlight4.php)

#### Founders Online (NARA)
- The API at `https://founders.archives.gov/API/docdata/<Project>/<doc-id>` returns JSON with basic metadata and "a plain-text transcription of document content (minus editorial notes)". Bulk JSON and XML metadata for all documents, about 54 MB, is at https://founders.archives.gov/Metadata/ (README: https://founders.archives.gov/Metadata/00README.html), updated within 24 h of changes. data.gov lists the license as CC BY-NC 4.0. Contact: foundersonline@nara.gov. — [Founders FAQ](https://founders.archives.gov/help/FAQ); [API doc](https://founders.archives.gov/API/docdata); [data.gov](https://catalog.data.gov/dataset/founders-online-metadata)
- Observed 2026-12-04: plain curl requests to the metadata file and to `/API/docdata/…` got HTTP 202 with an empty body, consistent with a bot-challenge front end. — (direct observation)

#### DocSouth Data (UNC)
- Four bulk zips (BagIt; plain text plus full TEI/XML per text, a CSV table of contents and a README of quirks): Church in the Southern Black Community, First-Person Narratives of the American South, Library of Southern Literature, North American Slave Narratives (`https://docsouth.unc.edu/full-text/<name>.zip`). They are "available without restriction"; credit UNC. — [DocSouth Data](https://docsouth.unc.edu/docsouthdata/)

#### Making of America, Wright, Google Books, COHA, licensed sets
- MoA (Michigan): about 1,600 books and 10 journals, imprints mainly 1850–1877, OCR. Cornell's MoA moved to HathiTrust in March 2018. — [About MoA](https://quod.lib.umich.edu/m/moagrp/?page=about); [Buffalo guide](https://research.lib.buffalo.edu/making-of-america)
- Google Books: the terms tell users not to send automated queries, and ask that free PDFs be used non-commercially with the watermark kept. Large-volume needs should go to Google directly. — [Search Engine Land](https://searchengineland.com/authorama-testing-if-google-can-restrict-public-domain-books-it-offers-for-download-10232); [Books API ToS](https://developers.google.com/books/terms.html)
- COHA: listed as 400M words, 1810–2009 (also given as 475M, 1820–2019). Full-text sale is $495–$895/yr site license. Each download carries a downloader-specific change, and ≥50,000 words may not be redistributed. **"Every 200 words, ten words are removed and are replaced with '@'"**, in all three formats. — [English-Corpora](https://www.english-corpora.org/); [corpusdata.org limitations](https://www.corpusdata.org/limitations.asp); [Columbia guide](https://guides.library.columbia.edu/linguistics/full-text-corpus-data)
- Readex *America's Historical Imprints II: Shaw-Shoemaker 1801–1819* offers full text and page images of American books, pamphlets, broadsides and periodicals of 1801–1819 (licensed). — [WPHP source record](https://womensprinthistoryproject.com/source/98)

### Inferences
- **Recommended download order**:
  1. Evans-TCP P5 XML through the Dropbox zip, rather than 5,000 separate GitHub clones.
  2. Founders Online, but only the documents dated 1776–1822, chosen from the metadata file. Fetch them through `/API/docdata/` at about 1 request/s and contact NARA first if the challenge persists.
  3. Avalon founding documents and Justus BCP (a handful of pages).
  4. Chronicling America OCR for Virginia 1815–1825, about 5.3k pages. At 20 req/min the loc.gov JSON API alone needs ~4–5 h; the text-service or Bulk OCR route (150/min) is faster. Alternatively, use the American Stories parquet for 1815–1825, which needs no LoC requests at all.
  5. IA `_djvu.txt` for a targeted item list (Masonic, legal, Bibles, readers, almanacs), not whole-collection pulls.
  6. A HathiTrust dataset request for 1795–1825 American imprints if broader coverage is wanted.
- HathiTrust Extracted Features cannot serve a book-cipher search: it keeps per-page word counts but not word order. It is usable only to pre-filter candidate volumes, for example by testing whether a page's letter distribution of first letters could fit.
- COHA's "@" masking may keep word positions (ten "@" for ten words) while hiding 5% of first letters. If so, it behaves like a 5% wildcard rate, which a tolerant matcher could absorb. This is unverified, and COHA's 1820s coverage is thin and licensed anyway.

### Gaps
- Exact current Bulk OCR file names and sizes on the LoC Datasets page (403 to automated fetch); check them in a browser.
- Whether Virginia Chronicle (believed to be a Veridian site) offers any API or bulk export. Not found. It probably needs an email to LVA.
- Avalon's robots.txt/terms: `/robots.txt` returned an error page, so no explicit policy was found.
- ECCO-TCP's presence on GitHub under some ID pattern was not confirmed.
- Shaw-Shoemaker total title count: the WPHP figure of 1,651 is only that database's indexed subset, not the collection size.
- No published OCR error rate specific to IA or HathiTrust 1800–1825 books was found.

## Q3. Which sources give text exact enough for word counting, how do OCR errors affect a word-count key search, and how do others handle them?

### Takeaway
Only the hand-keyed sources are reliably exact: TCP, Avalon, Founders Online, the Justus BCP, DocSouth's corrected TEI and UNL Lewis & Clark. Page OCR from IA, HathiTrust and Chronicling America has word-level error rates from a few percent (clean books) to 20–35% (early newspapers). Splits, merges and line-end hyphens matter most, because each one shifts every later word index by ±1. The project's ±1-tolerant refinement absorbs isolated slips, but OCR noise needs an alignment-style matcher, or a re-sync, every few hundred words.

### Cited Findings
- Word accuracy in historical OCR varies widely. A study of 20 German books in broken typefaces found a mean word accuracy of 91% (models 76–97%), against reported means of 78% for the 19th Century Newspaper Project and 65% for the Burney collection of 17th–18th-century newspapers. — [Springmann & Lüdeling, arXiv 1608.02153](https://arxiv.org/pdf/1608.02153)
- A study of Finnish newspapers (1771–1910) notes that high character accuracy can still mean low word accuracy. It surfaced among these search results, but which of the two candidate papers it is was not pinned down. — [ceur-ws Vol-3232 paper14](https://ceur-ws.org/Vol-3232/paper14.pdf) or [arXiv 2106.12030](https://arxiv.org/pdf/2106.12030.pdf) (attribution unverified)
- Word splits and merges are among the most frequent OCR errors. Hyphenated words at line ends are counted as two tokens. — [Profiling of OCR'ed Historical Texts Revisited, arXiv 1701.05377](https://arxiv.org/pdf/1701.05377)
- Dehyphenation cannot be a single rule: some line-end hyphens are real compound hyphens and others must be merged. — [Hernaes 2019 thesis](https://ad-publications.informatik.uni-freiburg.de/theses/Bachelor_Mari_Hernaes_2019.pdf)
- For noisy newspaper OCR, text-reuse detection (passim) works on word 5-grams as a compromise between recall and spurious matches. Eighteenth-century reprint studies report reuse pairs left "highly fragmented, noisy" by OCR. — [DH 2026 Hume paper](https://www.dhi.ac.uk/dhc/2026/paper/313); [Text-reuse post-correction, arXiv 1906.10907](https://ar5iv.arxiv.org/html/1906.10907)
- Chronicling America OCR is page-level and mixes headlines, articles and ads. American Stories re-segments pages into articles and re-OCRs them, while warning of residual errors in early years. — [arXiv 2308.12477](https://arxiv.org/abs/2308.12477v1); [HF parquet card](https://huggingface.co/datasets/biglam/AmericanStories-parquet)
- HathiTrust EF records header/footer lines and characters at line starts and ends, the features used to strip running heads and to detect hyphenation. — [HTRC release](https://old.www.hathitrust.org/htrc-releases-massive-dataset.html)

### Inferences
- **What matters for a word-count key**: only the **first letter of each word** and the **word count** matter. Character errors in the middle or at the end of a word are harmless. First-letter OCR errors (long-s "ſ" read as "f", "J"/"I", "u"/"v" in older type) corrupt single letters. Splits, merges and hyphens corrupt **all subsequent positions**. This makes word accuracy figures misleading: a 95%-word-accurate page can still have every index from mid-page onward offset.
- **Recommended preprocessing for OCR sources**:
  (a) Strip running heads, page numbers, catchwords and signature marks (IA `_djvu.txt` and Chronicling America `ocr.txt` keep them inline).
  (b) Join line-end hyphens when the joined token is a dictionary word or occurs elsewhere in the volume; otherwise generate both variants.
  (c) Normalize long-s and ligatures.
  (d) Record the line and page boundaries so the search can insert ±1 offsets only at likely error sites (hyphens, very short or very long tokens).
- **Search strategy for noisy text**: treat each candidate text as a sequence of first letters and score B3/B1 numbers by **local alignment with indels**, a Smith-Waterman-like method over index space. This replaces exact lookup with a cost per inserted or deleted word. Alternatively, segment the cipher numbers into bands (for example 1–100, 101–200 …) and allow an independent offset per band. That is a natural generalization of the project's ±1 tolerance, and it mirrors how Matyas found B2's key had omissions and a skipped 10-word block.
- **Exactness tiers**: Tier A, hand-keyed (TCP, Avalon, Founders, Justus, DocSouth TEI, UNL TEI): exact up to transcription conventions. Tier B, corrected OCR (Virginia Chronicle crowd-corrected pages, LoC reprocessed batches, American Stories): moderate. Tier C, raw page OCR (IA, HathiTrust, Chronicling America legacy): use only with an indel-tolerant scorer.
- **TCP-specific cleanup (to verify against the files)**: drop `<note>`, `<figDesc>`, editorial `<head>` additions and `<gap>` placeholders, deciding whether each gap counts as a word. Check how TCP marks words broken across line ends, then join them. Keep the title page and front matter as an optional prefix.

### Gaps
- No measured OCR word error rate for IA or HathiTrust American books of 1800–1825 was found.
- No published work was found on OCR-tolerant **book-cipher** key search specifically. The alignment approach above is an adaptation from text-reuse methods.
- TCP's exact encoding of line-end hyphenation and illegible characters was not confirmed from TCP documentation in this pass.

## Q4. Which DoI printings (and other founding-document editions) circulated in Virginia around 1820, and are they available digitally?

### Takeaway
Stephen Matyas collated 327 printed DoIs (1776–1825) and found 26 fully consistent with B2's numbering. He judged the source a book rather than a newspaper and identified specific omissions and a skipped 10-word block in Beale's numbering. Harvard's Declaration Resources Project database tracks 747 distinct editions with Matyas numbers. The candidate printings themselves are mostly in Evans-TCP (pre-1801, exact), on IA and HathiTrust (1801–1825, OCR) or in Readex (licensed). For example, IA holds Sanderson's *Biography of the Signers* (1820–1823).

### Cited Findings
- Matyas assembled printed Declarations from 1776–1825. Of 327 printed versions he knew of, 26 were fully consistent with B2, and he believes B2's source was a book rather than a newspaper. His reconstruction: the encipherer copied the DoI onto worksheets in groups of ten words, building a key of 101 lines with 10 letters per line, with omissions after words 241, 630 and 677 and one skipped block of ten words after word 480. Most printings before 1823 read "unalienable", while the Beale pamphlet has "inalienable". B2 implies "mean time" as two words at word ~520, where the pamphlet prints "meantime". The checklist and an addenda PDF are at usdeclarationofindependence.com, and his "Beale Treasure Story: The Hoax Theory Deflated" is cited via bealetreasurestory.com. — [Cipher Mysteries, 2018-12-16](https://ciphermysteries.com/2018/12/16/more-notes-on-the-beale-ciphers)
- Cipher Mysteries argues that anyone attacking B1 and B3 should work forward from one of Matyas's 26 compatible DoI texts rather than the pamphlet's version. — [Cipher Mysteries](https://ciphermysteries.com/2018/12/16/more-notes-on-the-beale-ciphers)
- Matyas's published checklist: *Declaration of Independence, 1776–1825: with an appendix checklist of American newspapers printing the Declaration*. Its "Matyas numbers" are used as references by Harvard and by dealers (e.g. Matyas 76-01). — [Seth Kaller listing](https://sethkaller.com/item/2308-26587.99-July-8,-1776-–-The-First-Book-Printing-of-the-Declaration-of-Independence,-and-One-of-the-First-Printings); [Harvard database](https://declaration.fas.harvard.edu/database)
- The Harvard Declaration Resources Project tracks 747 distinct editions (as of August 2018), with Matyas, ESTC and EAI references. A downloadable "Declaration Database August 2023" resource exists. — [Harvard DRP database](https://declaration.fas.harvard.edu/resource/declaration-database-august-2023); [Which version](https://declaration.fas.harvard.edu/resources/which-version-and-why) (403 to automated fetch)
- The usdeclarationofindependence.com site failed TLS for automated fetch (certificate for *.sites.myregisteredsite.com). — (direct observation, 2026-12-04)
- IA has Sanderson's *Biography of the Signers to the Declaration of Independence* (1820: `bioofthesignersd05sandrich`, `bioofthesignersd06sandrich`; 1823: `biographyofsigne0002sand`, `biographyofsigne0007sand`) and 67 items matching "declaration AND independence" in titles dated 1800–1825. — [IA advancedsearch](https://archive.org/advancedsearch.php)
- Gillogly's analysis notes a string of letters suggesting the pamphlet's DoI relates to B1, alongside the hypothesis that B1 may be a hoax. Wassmer (IACR ePrint 2024/695) argues no key will decipher B1/B3 into sentences. — NSA FOIA Beale documents ([DOC2453995](https://media.defense.gov/2021/Jul/15/2002763580/-1/-1/0/DOC2453995.PDF) / [DOC656733](https://media.defense.gov/2021/Jul/15/2002763573/-1/-1/0/DOC656733.PDF); which one holds the Gillogly remark is unverified); [ePrint 2024/695](https://eprint.iacr.org/2024/695)

### Inferences
- **Practical path to the 26 Matyas-compatible DoIs**: (1) obtain Matyas's checklist and addenda PDF from usdeclarationofindependence.com in a browser (the TLS error blocks scripts); (2) map each compatible Matyas number to Harvard DRP records, which carry ESTC/EAI numbers; (3) for pre-1801 printings, pull the Evans-TCP N-numbered XML (exact); (4) for 1801–1825 book printings (for example Laws of the United States, the *Journals of Congress* reprints, Sanderson 1820–23, school readers and almanacs reprinting the DoI), use IA/HathiTrust OCR, ideally re-keying just the ~1,320-word DoI by hand from the page images, since the DoI is short. A hand-keyed variant set of 26 texts × ~1,320 words is small enough to do manually and gives exact numbering.
- For B1 and B3, each compatible DoI variant should be tested as a key not only from word 1, but also **continuing** into whatever followed it in that book (the signers' names, then the Articles of Confederation or Constitution). B1 needs about 2,906 words and B3 about 975, while the DoI has only about 1,320. A period book that printed the DoI followed by the Articles or Constitution yields a single continuous numbering that Gutenberg's separate files would not reproduce.
- The "unalienable"/"inalienable" and "mean time"/"meantime" markers can be used as a quick filter when screening OCR'd printings.

### Gaps
- The list of the 26 compatible printings itself (titles, places, Matyas numbers) was not retrieved: the Matyas site was unreachable by script and Cipher Mysteries does not reproduce it. This is the key next item to obtain manually.
- Which of these printings were sold or circulated in Virginia c. 1820 was not established. Harvard's database (403 to automated fetch) may have imprint-place fields usable for this.
- Whether Harvard's "Declaration Database August 2023" download includes full transcriptions or only bibliographic data was not verified.
