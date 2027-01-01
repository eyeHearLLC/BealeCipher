# The website

The explainer page and its videos at **https://bealecipher.com**, hosted by one Cloudflare Worker. `bealetreasure.com` forwards to it. It is built from `reports/artifact/`.

| File | Job |
|---|---|
| `../.github/workflows/deploy-site.yml` | Runs on GitHub after a push to `main`: build, accessibility check, upload, test. |
| `build.py` | Makes the files to upload in `data/derived/site/assets/` (untracked) and `src/videos.json`. |
| `prerender.mjs` | Puts each page's finished text into its file, for search engines; see below. |
| `src/worker.js` | Serves the videos. |
| `src/videos.json` | The recorded version (size, checksum) of each video on the page. |
| `video/` | The videos themselves, 1920 x 1080, each in AV1 and in H.264 (untracked; made by `../reports/video/web_copy_films.sh`). |
| `get_videos.py` | Fetches the recorded versions into `video/` from the GitHub release `site-videos`. |
| `check.py` | Tests a running copy, local or live. |
| `access.mjs`, `film_access.json`, `hooks/` | Keep the page at WCAG 2.1 AA; see below. |
| `wrangler.jsonc` | The Worker's settings. The domain is not here: it is connected in the Cloudflare dashboard, and `build.py` and `check.py` each name it once. |
| `package.json`, `package-lock.json` | Pin Cloudflare's upload tool, wrangler, the accessibility check's axe-core and playwright-core, and everything they bring along. |
| `fonts/` | The typefaces. |

## Update the site

A push to `main` that touches `site/` or `reports/artifact/` builds the site, uploads it and tests the live copy (`deploy-site.yml`). To build it locally first, which also records which videos belong to the page:

```bash
.venv/bin/python reports/artifact/build.py && .venv/bin/python site/build.py && node site/prerender.mjs
```

Good to know:

- A failed build or upload leaves the live site as it was. If only the test fails, the new version is live and needs a look.
- To repeat a run without a change: GitHub, Actions, "Deploy the website", Run workflow.
- To go back to the previous version at once: `npx wrangler@4.176.0 rollback --config site/wrangler.jsonc`. The next push deploys `main` again, so fix it there too.
- To upload without GitHub: `npx wrangler@4.176.0 deploy --config site/wrangler.jsonc`.

## Keep it accessible

The goal is WCAG 2.1, level AA. `access.mjs` opens every page in light, dark and at 320 pixels wide, and looks for missing names and labels, faint text, sideways scrolling, text cut off at wider spacing, lost keyboard focus, repeated titles, and films without captions or spoken picture descriptions. It takes under a minute, and a page that passed is not checked twice. It runs at three points:

| When | How | On a failure |
|---|---|---|
| Claude Code edits the template or ends a turn | `node site/access.mjs --hook` as a `PostToolUse` (`Write\|Edit`) and `Stop` hook in Claude Code's settings. After an edit it only reads the template, which takes no time | Claude gets the list and has to fix it. |
| A commit that touches the page | `hooks/commit-msg`; turn it on once in each clone: `git config core.hooksPath site/hooks`. A commit whose subject starts with `auto:` passes with a warning | The commit stops. |
| A push to `main` | `deploy-site.yml`, before the upload | The live site stays as it was. |

Set up: `npm ci --prefix site --ignore-scripts`, and a Chrome or Chromium. To check by hand: `node site/access.mjs`. When you change the check, run `node site/access.mjs --self-test`: it plants one fault of each kind and makes sure each is caught, so a new kind of check needs a planted fault too.

A new or changed film stops the check until someone runs `../reports/video/access_check.py` on it (flashing, and descriptions against the pictures) and records the result in `film_access.json`. A film with a known fault is listed there as `open`, and every run prints it.

Passing is not proof of conformance. These need a person or Claude to look, whenever the page changes: whether the words for pictures and charts say what they show; color as the only sign; labels drawn on the map; the contrast of lines, marks and borders; 200% zoom; new sliders, menus and pop-ups by keyboard; and a real screen reader.

The upload key is a secret of the `production` environment on GitHub, which only `main` can use. It can replace this site and nothing else, so `wrangler.jsonc` lists no domain.

## Help people find it

Search engines list addresses, not pages behind a `#`. So every page has its own, `/verdict/` or `/cipher3/pairs/`, made from the template's `data-view` and `data-page`.

- **Title and description:** `../reports/artifact/pages.json`, one pair per page; `build.py` stops if a page has none or two are alike. Write them for a person choosing a result: what the page answers, and never more than the page itself says.
- **Finished text:** the script draws most lists and charts, and not every search engine runs scripts. `prerender.mjs` opens each page in a browser and stores what it shows. The script puts the live page in its place as it starts.
- **One main heading per page:** each page's title is its `h1`, and the headings below it are `h2`. `access.mjs` checks that no page lacks one and no level is skipped.
- **Each address holds its own page alone.** The script keeps the other pages outside the document, so search engines do not see 37 copies of one long text.
- **Old `#/` addresses** still work and turn into the new ones. Don't rename a `data-view` or `data-page`: that breaks links other sites have made.
- `access.mjs --site` checks all of this before each upload, and `check.py` on the live site.

## How it works

- **The page, pictures and typefaces are static files.** Cloudflare serves them without running any code, free and unlimited.
- **The videos run through the Worker.** A static file may be at most 25 MiB (the videos are far bigger) and cannot be read in part, which Safari needs and every browser uses to jump. `build.py` cuts each video into 2 MiB pieces; the Worker joins the pieces a request asks for. These requests count toward the account's Worker requests; the static files do not.
- **The spoken picture descriptions are small files.** Each film has one mp3 in `ad/`, made by `../reports/video/describe.py`. The page fetches it whole when a visitor turns the descriptions on, and plays pieces of it from memory, so it needs no part-file requests. That is why the security policy has `connect-src 'self'` and `media-src blob:`.
- **Each video comes in two formats.** The page asks the browser whether it plays AV1 well, which keeps more of the picture in a smaller file; if not, or if playing fails, it takes the H.264 copy.
- **Nothing comes from another company.** The typefaces are served from here (`fonts/`), so a visitor's browser does not contact Google. No cookies, no analytics, no forms.

## Security

- One public address: the `workers.dev` address and preview addresses are off.
- The Worker has no secrets, no storage and no bindings except its own static files.
- Content-Security-Policy: only the page's one script runs, named by its checksum. `build.py` fails if the page gains a second script or an inline event handler.
- HTTPS only (HSTS for one year), no framing, no MIME guessing, camera, microphone and location off, and other sites cannot embed the videos.

The domains, `www`, the redirects, HTTPS and the rate limit on the videos are set in the Cloudflare dashboard, not in a file here. `check.py` tests what a visitor sees of them. The address on the page is wrapped in `<!--email_off-->`, so Cloudflare does not replace it with a script that the page's security policy would block.
