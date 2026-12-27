"""How far does the Library of Congress page count run above the last printed page number?

Supports the price table in `reports/Beale pamphlet in its own time.md`. The library's `page_count` counts scanned
pages, covers and blanks included, so it is compared with the last printed page number that can be read in the text.

Sample: pamphlets of 1875-1892 with a page count of 16 to 40 in data/raw/loc_pd_books. The printed number is the end of
the longest run of rising page numbers (steps of 1 to 4) that stand alone on a line; runs shorter than 5 are dropped.
A last page whose number was not read makes the gap look larger, so the result is an upper estimate.

    .venv/bin/python -I beale/pamphlet_context_pages.py      # about a minute, read-only
"""
import collections
import pathlib
import re
import statistics

import pyarrow.parquet as pq

BOOKS = pathlib.Path(__file__).resolve().parent.parent / "data/raw/loc_pd_books"
NUMBER_LINE = re.compile(r"(?m)^\s*[\[\(\-–—. ]*(\d{1,3})[\]\)\-–—. ]*\s*$")
MIN_RUN = 5


def last_printed_page(text, page_count):
    """Return (last number, run length) of the longest plausible run of printed page numbers."""
    nums = [int(m.group(1)) for m in NUMBER_LINE.finditer(text)]
    nums = [v for v in nums if 2 <= v <= page_count + 2]
    if not nums:
        return None, 0
    run = [1] * len(nums)
    for i in range(len(nums)):
        for j in range(max(0, i - 60), i):
            if 0 < nums[i] - nums[j] <= 4:
                run[i] = max(run[i], run[j] + 1)
    k = max(range(len(run)), key=run.__getitem__)
    return nums[k], run[k]


def main():
    total, gaps = 0, []
    for f in sorted(BOOKS.rglob("*.parquet")):
        for batch in pq.ParquetFile(f).iter_batches(batch_size=64, columns=["year", "page_count", "text"]):
            for r in batch.to_pylist():
                year, count = r["year"], r["page_count"]
                if not (year and count and 1875 <= year <= 1892 and 16 <= count <= 40):
                    continue
                total += 1
                last, length = last_printed_page(r["text"] or "", count)
                if length >= MIN_RUN:
                    gaps.append(count - last)
    print(f"pamphlets {total}, printed numbers readable {len(gaps)}")
    print(f"gap: median {statistics.median(gaps)}, quartiles {statistics.quantiles(gaps, n=4)}")
    print("most common gaps:", collections.Counter(gaps).most_common(10))


if __name__ == "__main__":
    main()
