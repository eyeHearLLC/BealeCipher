# The Beale ciphers: the films

Two films, 1920 × 1080, with captions and chapters. They are rebuilt from the files here and are not tracked by git.

| File | Length | How to build it |
|---|---|---|
| `beale_short.mp4` | 2 min 27 s | `CUT=short reports/video/film.sh` |
| `beale_long.mp4` | 36 min 33 s, 31 scenes | `CUT=long reports/video/film.sh` |

Both are filmed in 3D, with music and effects, and both are on the page. `reports/artifact/videos.json` names them there, with their posters and the six parts of the long one. The programs here are MIT; the films they make are © Nathan Crank, all rights reserved (`LICENSE-text`). A third video, 12 minutes of drawn charts, was retired on December 27, 2026.

## Build them

`film.sh` checks every shot, then makes the sound and the pictures side by side and joins them. The words are in `script_short.md` and `script_long.md`; `STORY.md` says why they are told this way. `ONLY="4 5"` redraws only those picture parts, `ONLY=none` only the sound, `SOUND=0` keeps the sound as it is, `MUSIC=0` leaves the music out. It must run outside Claude's command sandbox, because Chromium cannot start inside it.

It needs `ffmpeg`, ImageMagick, Node, a headless Chromium, and the voice model and typefaces in `data/raw/video_tts/` and `data/raw/video_fonts/` (their `MANIFEST.tsv` files give the source, size and checksum of each).

To look at shots before filming: `CUT=long zsh reports/video/look.sh NAME $(CUT=long node reports/video/shotlist.mjs SCENE .35,.88) 4 8` makes a proof sheet in `data/derived/video/stills/NAME/`.

## Describe the pictures

`reports/artifact/descriptions.json` holds what the described version says about the pictures, and the sounds that belong in the captions, with times in the finished film. The page pauses the film for each one, so none may fall inside a spoken line; `reports/artifact/build.py` stops if one does. When a film's timing or pictures change, check these too. When the words change, make the clips again (`reports/artifact/ad/`, tracked by git):

```bash
.venv/bin/python reports/video/describe.py <folder with the two Kokoro model files>
```

Before a new cut goes on the page, `python3 reports/video/access_check.py long reports/video/beale_long.mp4 <folder>` (and the same for `short`) measures flashing against the limit of three a second, and makes sheets that show each description over its pictures.

## Put them on the page

```bash
reports/video/web_copy_films.sh; .venv/bin/python reports/artifact/build.py; .venv/bin/python site/build.py
```

The first script makes two sets of copies, neither tracked by git:

- `reports/artifact/video/`, for the claude.ai page. Its host takes files of up to 32 MB and 256 MB in all, so these are small, only the short film is there in both formats (`av1_website_only` in `videos.json`), and the long film goes up as six parts, cut at scene changes; the page starts each one when the last ends.
- `site/video/`, for https://bealecipher.com, at full size.

Each copy is made in AV1 (`_av1.mp4`), which keeps far more of the picture at the same size, and in H.264, for devices that cannot play AV1. The page picks. The build puts the captions in the page. Then publish every file in `reports/artifact/video/`, `reports/artifact/thumb.jpg` (the link-preview picture) and, last, `data/derived/page_preview/index.html` (the complete page): at most 64 MB in one go.

## How the scripts work

Each `##` heading is a scene; its first word is the scene's id, used by the shots and the sound. Each paragraph is one narrated line.

`{shown|spoken}` shows the first form in the captions and speaks the second; `/.../` gives Kokoro phonemes directly. `[pause 0.8]` at the end of a line holds before the next one, `[lead 0.8]` before the first. `[speed 0.9]` reads that line slower. `[beat 0.5]` reads the letters of an alphabet run one by one, half a second apart. `[run 0.72]` reads them the way a person runs down the alphabet, at that speed: write each group without commas, `{A, B, C, D, E, F, G|A B C D, E F G}`.

The films speak in the first person. Every number comes from the published page or `results/final_verdict.md`; `FACTS.md` lists the source of each.

## Change the words

Edit the film's script, then build. Only changed lines are spoken again. Scenes find their cues by word, so if a cue word goes away the build stops and names it.

## Use your own voice

1. Read one scene per recording from the film's script. Leave a clear pause, about half a second, between paragraphs.
2. Save each as `reports/video/voice/<short or long>/<scene id>.m4a` (or `wav`, `mp3`, `aiff`, `flac`). The scene id is the first word of its heading, such as `hook` or `alpha`.
3. Build. The pictures and captions follow your timing. A scene without a recording keeps the computer voice.

This was tested on the 16 scenes of the retired video with a second synthetic voice at uneven speeds, with room noise: every line was found to within 0.06 seconds. It has not been tested on a person's recording.

## Files

| File | Job |
|---|---|
| `script_short.md`, `script_long.md` | The narration, by scene |
| `STORY.md` | How the films tell the story, and why |
| `FACTS.md` | The source of every number |
| `narrate.py`, `speak.sh` | Script to speech, timeline and captions |
| `make_data.py` | Chart data, checked against the published figures |
| `make_prints.py` | The real pictures of the time (source S91): trims, turns upright and makes smaller the files fetched by `beale/period_photos_fetch.sh`. The builds run it when its output is missing |
| `make_images.sh`, `qr.swift` | Title page, cipher sheets, textures, and the QR code for https://bealecipher.com. Both films end on that address and code. To change it: `make_images.sh` (then remove `data/derived/video/img/qr.png` so it is made again) and `SITE` in `takes.js`. Keep the closing card's words above y = 900, because a paused or finished player covers the part below with its buttons |
| `render.mjs` | Photographs the film frame by frame, 24 a second. Each frame of the film is blended from 16 instants over half its time, as in a film camera; a quick still is one instant |
| `stills.sh` | Proof sheets of any scene |
| `listen.swift` | Transcribes the audio on this Mac, to proof-listen |
| `web_copy_films.sh` | The copies that go out: for the claude.ai page, for the website, and one of each film to send; and the page's poster images |
| `film.sh` | A film, from script to MP4 |
| `grade.js`, `grade_trims.js` | The look of the films, in one place: exposure, a film-like response, one palette (every color is pulled toward it), warm highlights, glow, grain. `grade_trims.js` holds a small balance for each shot, so that shots of the same kind match; it is written by `balance.py` |
| `color.sh`, `color.py`, `balance.py` | `color.sh` draws one still of every shot and measures its brightness and color; `balance.py` turns that into `grade_trims.js`. After a change to the look or the lights: `CUT=long TRIMS=0 color.sh <name>` and the same with `CUT=short`, then `balance.py <name>`, then redraw |
| `film.js`, `film.html` | The film engine: WebGL2, no libraries, every frame a function of time |
| `sets.js`, `extras.js` | The places |
| `country.js` | The real valley at Montvale (USGS relief and streams, stretched 2.2 times upward), with made-up fields, woods, mist and clouds, and the views of it: the searchers on the ridge, the hilltop by day, at sunset and at dusk, the valley behind the title |
| `models.js` | How a body is made: solids blended into one skin and hung on a skeleton, so one body can dig, write, ride or stand. Also the animals |
| `people.js` | The people: 15 characters, each with a face of their own (men's and women's faces are built differently), hair, clothes, hands that close around what they hold, poses, breathing and blinking. Nobody real. Three grades of detail: near, middle, far |
| `props.js` | Everything they use: tools, lamps, furniture, wagon, bulldozer, backhoe, car, houses, trees, tape drives |
| `pen.js` | Handwriting: a stroke alphabet, ink that appears where the nib is and dries behind it, the quill and pencil, the close-up writing hand, and `writer()`, the man at the table (`doc:` picks what he writes: `one`, `two`, `three`, `letter`, `rewrite`, `count`, `notes`). `WHO=writer,signing node render.mjs cast 48` lists the parts of the film that show it |
| `bake.sh` | Sculpts the bodies once and keeps them in `data/derived/video/bodies/`. Run it after any change to `models.js` or `people.js`, before `film.sh`. `node render.mjs cast 48` (with `CUT` set) then lists the parts of the film that show a figure, for `ONLY=` in `film.sh` |
| `paint.py`, `art/portrait.js`, `art/portrait.jpg` | The oil portrait in the "words from the future" scene: a sitter posed on the set and painted over. Nobody real. Repaint it after a change to `people.js`, and keep the push-in on the watch (`wr` in `shots_long4.js`) |
| `takes.js`, `shots_short.js`, `shots_long1.js` to `shots_long4.js` | The shots |
| `make_film_data.py` | The relief, the cipher data and the figures the shots use |
| `score.py`, `cues_short.py`, `cues_long.py` | Music and effects, made with numpy, and when each one plays. Letters of the alphabet sound on a soft, low harp: `run` for a row of them, `note` for one. Keep it well under the voice |
| `look.sh`, `shotlist.mjs`, `tile.py` | Proof sheets of the films |
| `captions_short.srt`, `captions_long.srt` | Their captions, also inside the videos |
