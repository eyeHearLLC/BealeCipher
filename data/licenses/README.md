# Licence texts and source terms

Saved 2026-12-05 for the source catalogue (`data/SOURCES.md`, `data/SOURCES.tsv`). The catalogue says which licence or terms apply to each source; this folder keeps the texts so they stay readable if the web pages move.

- **`<LICENCE-ID>.txt`**: the standard licence texts named in the catalogue.
- **`sources/`**: each source's own licence file, dataset card or terms page, where one exists.

Fetches used a generic User-Agent, TLS verification on, and at least 2 s between requests. Only official licence or terms pages were requested. Times are UTC.

## Standard licence texts

| File | Licence | Fetched from | Retrieved | SHA-256 |
|---|---|---|---|---|
| `CC-BY-4.0.txt` | Creative Commons Attribution 4.0 International | https://creativecommons.org/licenses/by/4.0/legalcode.txt | 2026-12-05T21:27:25Z | 9ba9550ad48438d0836ddab3da480b3b69ffa0aac7b7878b5a0039e7ab429411 |
| `CC-BY-3.0.txt` | Creative Commons Attribution 3.0 Unported | https://creativecommons.org/licenses/by/3.0/legalcode.txt | 2026-12-05T21:27:27Z | e6bc9e9c474700b708f568bac9e5a8a9bcb2b1dad53442f5ba449fcb848b8e76 |
| `CC-BY-SA-4.0.txt` | Creative Commons Attribution-ShareAlike 4.0 International | https://creativecommons.org/licenses/by-sa/4.0/legalcode.txt | 2026-12-05T21:27:29Z | 28a9529c7d0bb4dc51f4bf5c116a3d16ef247a052f7591466768ddf563fd1cf5 |
| `CC-BY-SA-3.0.txt` | Creative Commons Attribution-ShareAlike 3.0 Unported (older Wikimedia content) | https://creativecommons.org/licenses/by-sa/3.0/legalcode.txt | 2026-12-05T21:27:31Z | 3f941b3b89cf7b8370ceb83cc76d2120d471b58735d8ca60238a751a48d7f72f |
| `CC0-1.0.txt` | CC0 1.0 Universal public-domain dedication | https://creativecommons.org/publicdomain/zero/1.0/legalcode.txt | 2026-12-05T21:27:33Z | a2010f343487d3f7618affe54f789f5487602331c0a8d03f49e9a7c547cf0499 |
| `LGPL-3.0.txt` | GNU Lesser GPL v3 (FSU dataset; the page names "the GNU LGPL" without a version) | https://www.gnu.org/licenses/lgpl-3.0.txt | 2026-12-05T21:27:35Z | e3a994d82e644b03a792a930f574002658412f62407f5fee083f2555c5f23118 |
| `LGPL-2.1.txt` | GNU Lesser GPL v2.1 (kept because the FSU page gives no version) | https://www.gnu.org/licenses/old-licenses/lgpl-2.1.txt | 2026-12-05T21:28:40Z | 20e50fe7aae3e56378ebf0417d9de904f55a0e61e4df315333e632a4d3555d95 |
| `GPL-3.0.txt` | GNU GPL v3 (LGPL v3 is written as additions to it) | https://www.gnu.org/licenses/gpl-3.0.txt | 2026-12-05T21:27:37Z | 3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986 |
| `MIT.txt` | MIT License (SPDX template) | https://raw.githubusercontent.com/spdx/license-list-data/main/text/MIT.txt | 2026-12-05T21:30:06Z | b05785f9f18e6716bab63424b11454513b9943a222595b70411009202fc592b5 |
| `Project-Gutenberg-License.txt` | Project Gutenberg License (the "FULL LICENSE" section that closes PG eBooks) | not fetched: copied from `data/corpus/gutenberg/pg1661.txt` (line 11982 to end) | 2026-12-05 | 2587f7791151e7183b7f9de36311bfe301d5c0423b95a518a1b2e7b3e618a32c |

## Source licence files and terms pages (`sources/`)

| File | Source it covers | Origin | Retrieved | What it says |
|---|---|---|---|---|
| `gutenberg_policy_license.html` | Project Gutenberg texts (corpus, mirror, HF copies) | https://www.gutenberg.org/policy/license.html | 2026-12-05T21:27:40Z | PG licence and trademark terms |
| `hf_manu_project_gutenberg_README.md` | `data/raw/hf_manu_gutenberg` | https://huggingface.co/datasets/manu/project_gutenberg/raw/164853d214065df26a630ee1ab91a0c39e461caf/README.md (the pinned revision) | 2026-12-05T21:27:44Z | Card's License section points to the PG licence; no separate dataset licence |
| `hf_AdhyanshVerma_pg-en_README.md` | `data/raw/hf_pgen` | https://huggingface.co/datasets/AdhyanshVerma/pg-en/raw/8be17abb6b54a232d22fa463a49c3f9dafd4ec4c/README.md | 2026-12-05T21:27:46Z | `license: mit` for the code; texts public domain in the US under the PG licence |
| `hf_sedthh_gutenberg_english_README.md` | `data/raw/hf_sedthh` | https://huggingface.co/datasets/sedthh/gutenberg_english/raw/28973b04f28fd7be4a6186a042bc26159d4366ca/README.md | 2026-12-05T21:27:48Z | `license: mit`; quotes the PG legal note |
| `hf_storytracer_LoC-PD-Books_README.md` | `data/raw/loc_pd_books` | https://huggingface.co/datasets/storytracer/LoC-PD-Books/resolve/5f1f4ee054362bcddbb56640c6beb67a92a0bf41/README.md (the pinned revision; copied from the verified download) | 2026-12-06T03:18:53Z | `license: cc0-1.0`; quotes the LoC rights statement: the books are in the public domain |
| `hf_dell-research-harvard_AmericanStories_README.md` | `data/raw/american_stories` | https://huggingface.co/datasets/dell-research-harvard/AmericanStories/resolve/77e27fa69c4788dfaad1c9efd8a226d5a32d3e9a/README.md (copied from the verified download) | 2026-12-06T02:55:43Z | `license: cc-by-4.0`; asks users to cite Dell et al. 2023 |
| `hf_dell-research-harvard_AmericanStories_LICENSE.txt` | `data/raw/american_stories` | https://huggingface.co/datasets/dell-research-harvard/AmericanStories/resolve/77e27fa69c4788dfaad1c9efd8a226d5a32d3e9a/LICENSE (copied from the verified download) | 2026-12-06T02:55:41Z | The repository's license file (CC BY 4.0) |
| `hf_biglam_blbooks-parquet_README.md` | `data/raw/bl_books` | https://huggingface.co/datasets/biglam/blbooks-parquet/resolve/bb83f26f2dd402531c7fd65685e60dace30cfc50/README.md (copied from the verified download) | 2026-12-06T03:32:04Z | `license: cc0-1.0`; the books are out of copyright, under the CC Public Domain Mark 1.0 |
| `github_holarchic_beale-ciphers_license.json`, `holarchic_beale-ciphers_LICENSE.txt` | `data/raw/web/holarchic` | https://api.github.com/repos/holarchic/beale-ciphers/license (LICENSE decoded from it) | 2026-12-05T21:27:51Z | MIT License, "Copyright (c) 2026 david" |
| `github_c2huc2hu_wilkinson_license.json` | `data/raw/genuine_benchmarks/wilkinson` | https://api.github.com/repos/c2huc2hu/wilkinson/license | 2026-12-05T21:27:53Z | HTTP 404: the repository has no licence file |
| `wright_american_fiction_README.md` | Wright American Fiction (`data/raw/period_corpora/wright`) | https://raw.githubusercontent.com/iulibdcs/Wright-American-Fiction/master/README.md | 2026-12-05T21:27:55Z | "The XML/TEI P5 and plain text files are in the public domain" |
| `osf_xwzup_node_license.json` | `data/raw/osf_human_random` | https://api.osf.io/v2/nodes/xwzup/?embed=license | 2026-12-05T21:27:57Z | Node licence "CC-By Attribution 4.0 International", year 2024 |
| `loc_chronicling_america_rights_and_access.txt` | Chronicling America (`data/raw/newspapers`, `data/raw/m818/ca`, `search`) | https://www.loc.gov/collections/chronicling-america/about-this-collection/rights-and-access/ via `?fo=json` (the HTML page answered 403) | 2026-12-05T21:28:43Z | "public domain or have no known copyright restrictions" |
| `loc_legal.html` | loc.gov API and pages | https://www.loc.gov/legal/ | 2026-12-05T21:28:01Z | Library of Congress legal notices |
| `commons_Beale_Papers_djvu_extmetadata.json` | `data/raw/wikisource_djvu/Beale_Papers.djvu` | Commons API, File:Beale_Papers.djvu extmetadata | 2026-12-05T21:28:06Z | LicenseShortName "Public domain"; credit cryptoclub.org PDF; artist James B. Ward |
| `wikisource_copyright_policy.wikitext` | Wikisource transcriptions (`data/raw/wikisource_text`, `data/sources/wikisource.json`, `beale_papers_text*.json`) and the English Wikisource dump (`data/raw/wikisource_en`) | https://en.wikisource.org/w/index.php?title=Wikisource:Copyright_policy&action=raw | 2026-12-05T21:28:08Z | User contributions under CC BY-SA 4.0 (and GFDL) |
| `wikimedia_terms_of_use.wikitext` | Wikipedia, Wikisource, Commons | https://foundation.wikimedia.org/w/index.php?title=Policy:Terms_of_Use&action=raw | 2026-12-05T21:28:10Z | Wikimedia Terms of Use |
| `google_books_ngram_datasets_licence_extract.txt` | Google Books Ngram responses (`data/derived/ngram_cache`) | extract of https://storage.googleapis.com/books/ngrams/books/datasetsv3.html (5.2 MB page not kept) | 2026-12-05T21:28:12Z | "This compilation is licensed under a Creative Commons Attribution 3.0 Unported License" (the datasets; the JSON endpoint has no separate statement) |
| `arxiv_api_terms_of_use.html` | arXiv API search result (`data/raw/m818/search/arxiv_beale.xml`) | https://info.arxiv.org/help/api/tou.html | 2026-12-05T21:28:15Z | Descriptive metadata under CC0 1.0 |
| `docsouth_na-slave-narratives_readme.txt` | DocSouth (`data/raw/period_corpora/docsouth`) | copied from inside `na-slave-narratives.zip` (`data/readme.txt`); the other three zips carry the same Copyright Statement | 2026-12-05 | CC BY 4.0, credit UNC-Chapel Hill; one item ("Fields's Observation") has "no known rights" |
| `tcp_TCP-readme.txt` | Evans-TCP, ECCO-TCP | copied from `data/raw/period_corpora/evans_P5/TCP-readme.txt` | 2026-12-05 | TCP files "free of all restrictions on use, re-use, modification, or distribution" since 1 Aug 2020 |
| `ebible_eng-kjv_about.htm` | KJV (`data/raw/period_corpora/kjv`) | copied from inside `eng-kjv_vpl.zip` | 2026-12-05 | "Public Domain" (Crown letters patent apply in the UK only) |
| `fsu_burkardt_beale_cipher_index.html` | FSU Beale cipher dataset (`data/raw/web/fsu`) | copy of `data/raw/web/fsu/index.html` | 2026-12-05 | "distributed under the GNU LGPL license" |

## Requests that did not yield a usable page

| URL | Result | Consequence |
|---|---|---|
| https://people.sc.fsu.edu/~jburkardt/txt/gnu_lgpl.txt | 404 | The FSU page's own licence link is dead; the GNU texts above stand in, version unstated. |
| https://www.loc.gov/collections/chronicling-america/about-this-collection/rights-and-access/ and https://chroniclingamerica.loc.gov/about/ | 403 to scripted requests | The JSON view of the first gave the same text. |
| https://archive.org/about/terms.php | JavaScript shell, no terms text | Internet Archive terms not saved. |
| https://help.archive.org/help/terms-of-use/ | 404 | As above. |
| https://docs.openalex.org/ and https://docs.openalex.org/additional-help/faq | 200, no licence statement in the served HTML | OpenAlex's CC0 statement not saved; see the catalogue. |

Not fetched (no licence page known or needed): NSA (US government works, 17 U.S.C. § 105), DECODE and Stockholm University (Copiale, Borg) pages, Avalon Project (each saved page carries "© 2008 Lillian Goldman Law Library"), the IACR ePrint (the PDF itself says "Copyright 2024 by Richard Wassmer").
