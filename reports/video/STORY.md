# How the new cuts tell the story

Written on December 26, 2026, before the 2-minute and 30-minute versions were scripted. The 11-minute version it measures them against, drawn as charts, was retired on December 27.

## What the 11-minute version gets wrong

1. **It opens with background.** The strangest thing in the whole case, an alphabet inside the treasure map, arrives four minutes in.
2. **It is a list, not a story.** Section follows section because it comes next, not because the last one raised a question.
3. **It never asks the viewer to commit.** Every answer comes before the viewer has had a chance to guess wrong.
4. **It has almost no people.** The digs, the best stories in the file, get one sentence.
5. **It hides the wrong turns.** The honest reversals (the list that does fit if you abbreviate, the digit habit that page two shares) are the most interesting parts.
6. **It looks and sounds flat.** Bright slides, a still camera, and a voice with silence behind it.

## What is borrowed from Veritasium

| Principle | Where it comes from | How it is used here |
|---|---|---|
| Show the wrong idea first, then break it | Muller, Bewes, Sharma and Reimann (2008): the two physics videos that raised a misconception taught more than the two that only explained | Three traps: "page two is real, so the others must be"; "the alphabet is a breakthrough"; "no key found means no key" |
| Make people predict before you show them | Muller's view, as reported in *Scientific American*, May 2025: without a prediction, a demonstration teaches about as much as no demonstration | Seven pauses where the viewer has to answer: 115-73-24, "self-evident", fit your family in 20 letters, invent 20 digits, which cipher is real, the metal detector, the word that does not belong |
| One mystery opens the next, carried by people | The same article, on the PFAS film | One question runs the whole length: why is there an alphabet in the treasure map? The Hart brothers' dig opens the film, pays off, and closes it |

The rest is ordinary craft, not a claim about Veritasium: every scene has to follow from the last by "but" or "so"; a loop is closed before too many are open; a running idea ("two feet to the left") comes back until it is turned on the narrator himself.

## Rules for these cuts

- Nothing is made more certain to make it more exciting. Ratings are the ones in `results/final_verdict.md`, in the same words.
- Reconstructions are labeled on screen ("the pamphlet's story", "the likeliest story, not proven").
- No invented feelings or memories for the narrator. Only what the page already says about him.
- The living and the private are not named: the 1983 graveyard dig is "a woman".
- Dark room, one lamp, a camera that never quite stops, and sound made from scratch in `score.py`, with no outside recordings.
- Real pictures where they exist (checked and dated). They lie on the desk as prints, unaltered, and each carries its own date on screen, even when that date is not the one being told. `FACTS.md` lists them.
- No slides. Everything is filmed in 3D scenes with a moving camera: the hollow, the hotel, the desk, the library, the board. Words on the picture are kept to a place, a source, or one short caption; what has to be read is printed on something in the scene.

## The 30-minute version, in one line each

The hole (1899), the page and its alphabet, the box, the gold, the key, the diggers, me, the experts disagree, the man who could not count, the alphabet comes clean, how to fake a cipher, what would have to be true, the list that does not fit, twenty digits, two shapes, make your own solution, the library, the coin, how far the search reaches, words from the future, the record, the hand, what was on sale, the board, the likeliest story, what would change my mind, it was there the whole time, close.

Two scenes were added while writing: "How to make a solution" (the viewer fits a false sentence and watches it fall apart) and "What else people were reading" (the magazines and newspapers of 1869 to 1884).

## How the voice is timed

The rules live in `narrate.py`.

- Names the voice model gets wrong are written as sounds in the script (`SAY` and `SMALL` in `narrate.py`), and the captions keep the ordinary spelling.
- Every letter of an alphabet run starts at an even beat, 0.43 to 0.5 seconds apart, and the last letter is held, not swallowed.
- A comma is a short breath, a period a longer one, and a new thought longer still. Pictures and sounds are tied to the word as spoken, not to an estimate.

## What is not known

- Nobody has watched either cut yet. That they hold attention better than the 11-minute version is the aim, not a finding.
- The sound was made and leveled by measurement, not by ear.
- No source gave Muller's own account of how he holds attention for 20 to 40 minutes. The structure of the long cut is a reading of his films and of the study above, not his recipe.
