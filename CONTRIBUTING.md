# Build on this

You are welcome to build on this work and to help make it more accurate. Corrections are as useful as discoveries: a misread number, a wrong date or a missing credit all count.

You do not need to write code. If GitHub is new to you, write to contact@bealecipher.com instead.

## Ways to help

| You have | Do this |
|---|---|
| A mistake: a wrong number, date, name, quotation or credit | Open an issue with the "Correction" form |
| A source not listed in `data/SOURCES.md`: a book, a newspaper, a letter, a better scan | Open an issue with the "New source" form |
| An idea to test, or a solution you want checked | Open an issue with the "Idea or claimed solution" form |
| A result you could not reproduce | Open an issue. Say which command you ran and what you got |
| A fix to code or text | Open an issue. Say which file and line, and what it should say or do instead |

Issues are open to everyone. Pull requests are turned off: changes to the files come only from contributors I know, and every commit to `main` is signed.

You are also free to copy the project and take it in your own direction. The licenses below allow it. They cover the programs that draw the films, but not the films themselves, which are all rights reserved, or anyone's name or trademark. If you publish a changed version, give it its own name (`LICENSE-text`).

## What a finding needs

These rules apply to my own work too. They exist because it is easy to find patterns in these numbers that are not there.

1. **A control.** Plant a known answer and show that your test finds it. Report how often it does.
2. **A null.** Show what the same test gives on numbers with no message in them.
3. **The threshold first.** Write down what counts as a hit before you score the real ciphers.
4. **Everything you tried.** Say how many ideas, books or settings you tested, not only the one that worked.

A claimed solution also needs its key, a rule that anybody can follow from the numbers to the text, and the whole page, not only the best line. `results/acceptance_rule.md` has the exact conditions. A clear "nothing found" is a result and is welcome.

## Before you open an issue

- Keep it to one subject. For a fix, say what you checked. `REPRODUCE.md` shows how to rebuild each result. `python -m beale.core_check` re-derives the core facts in about a minute.
- Name the source of every new fact: author, title, year, page and link.
- Do not add scans, books or data unless their license allows it. A link and a description are enough.
- Leave out private details about living people.
- If you used an AI tool, say so and check its output yourself. This project uses one and says so.
- US spelling, plain words.

I review every contribution, though it can take a while. Accepted changes go out with the next update and are credited to you there.

## Terms

There is no separate agreement to sign. Two things apply to everything you contribute:

1. **Same license in, same license out.** You keep the copyright in your work and license it under the project's terms: MIT for code (`LICENSE`), CC BY 4.0 for text and results (`LICENSE-text`).
2. **You have the right to contribute it.** By posting a fix, text or code in an issue you confirm this, in the sense of the [Developer Certificate of Origin 1.1](https://developercertificate.org/).

You are credited by the name you choose, in the update and, where a finding changes the page, in the page's credits.

By taking part you agree to the [code of conduct](CODE_OF_CONDUCT.md).
