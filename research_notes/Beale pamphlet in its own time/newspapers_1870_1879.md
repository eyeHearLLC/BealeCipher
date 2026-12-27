# Treasure and cipher in American newspapers, 1870 to 1879

Search run 23 December 2026 with `beale/pamphlet_context_1870s.py`, which applies the unchanged 1880-86 patterns to the 1870s files of American Stories (Library of Congress pages, machine text, CC BY 4.0).

## Coverage

- All ten years: **21,489,349 articles** from 803,942 page scans, under 558 catalog numbers.
- Ten files, 24,262,763,309 bytes. Every size and sha256 matched the planned manifest. The archives were deleted after the scan.
- Control: "The Gold-Bug" is caught. Match rates per category are in line with those of 1880-86.
- Everything below was read as machine text, not on page images. Damaged words can hide a match, so "not found" does not mean "never printed".
- Read in excerpt: every group of the treasure-plus-cipher, treasure-with-a-paper and book-cipher matches for the ten years, apart from the last two groups of the 1874-75 treasure-with-a-paper set.

## Findings

**No report told as fact of a treasure paper in cipher was found in the 1870s.** Three items come near.

| Item | What it has | What it lacks |
|---|---|---|
| *Watertown Republican*, Wisconsin, 13 October 1875, p. 2 (`1875-10-13_p2_sn85033295`) | First-person story. A parchment in a sealed stone box carries strange characters. The narrator has been reading "The Gold-Bug", solves the cipher from the signature LAFITTE, and gets directions to a treasure | It reads as fiction, though this extract has no label saying so. The answer is given at once. The cipher text is not in the machine text |
| *Kenosha Telegraph*, 24 September 1874; *True Northerner*, Paw Paw, Michigan, 25 September 1874; *Elk County Advocate*, Pennsylvania, 14 May 1874 | Story. An "obscure anagram" in the British Museum, once deciphered, gives the spot in a Calais courtyard where an ancestor buried his gold | Fiction. Already solved |
| *Hickman Courier*, Kentucky, 28 March 1874, p. 2, credited to the "Whig" | **Told as news.** A hunter finds a beech tree carved with a sum of about ten thousand dollars, "1861" and a square with two lines. The square, "if it could be interpreted", would lead to the money, and the interpreter "will doubtless reap rich reward" | Marks on a tree, not a paper in cipher; no story of the owner |

The Hickman item matters most. A local paper of 1874 could offer its readers a hoard whose place was hidden in marks nobody could read.

**Treasure with a plain map, letter or old paper was common.** Examples: Kidd charts held by a Mr. Granger, a dying pirate's directions, Lafitte papers at Galveston, a manuscript followed on the Buckhannon River, and gypsies who sold a farmer a diagram of gold on his own land. None is in cipher.

**The Jasper legend was not found** in the 1870s.

**Book ciphers reached general readers by 1870.** An article on secret writing says that some correspond "by reference to the pages and lines of particular editions of books". It is in the *Republican Journal* and the *Winchester Journal*, Indiana, of 30 June 1870, with reprints through 1871. The phrase turns up again in 1878 and 1879, about two dozen printings in all. The election telegrams added the dictionary cipher from February 1877, with much more in October 1878.

**The exact Beale rule was not found.** A direct search for word-numbering and first-letter rules gave five passages, none of them the rule. The nearest item is a telegraph cipher used by Governor Kellogg of Louisiana, keyed to "the first letters of lines on a certain page of an old-fashioned spelling book" (*New Orleans Republican*, 24 February 1876, p. 1). It counts lines, not words.

## Corrections to other notes

- `newspaper_corpus_1880_1886.md` gave *The Sun*, 23 December 1883, as p. 12. The Library of Congress text puts the Jasper story on p. 4 (`newspapers_before_1880.md`, section C). The dataset's own numbering says 12.

## Checks made on the magazine finds in `newspapers_before_1880.md`

I re-read the machine text of these on archive.org:

- *Frank Leslie's*, 23 October 1869: the cipher is printed twice. The method comes on 13 November: letters replaced by the one after and the one before, in turn. Worked by hand, "Cfujk't Bsdfj" gives "Devil's Creek". The machine text reads the first letter as O.
- *Southern Magazine*, September 1873: cipher, expert's failure, key table and key word "concealed" all confirmed.
- *Potter's American Monthly*, December 1878 to February 1879: cipher text, the half share to be secured to the daughter, and the February solution all confirmed.
- *Peterson's Magazine*, October to December 1883: the Roanoke setting and a solved cipher paper leading to a hidden hoard are confirmed. No printed cipher text was seen.
