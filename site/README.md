# The website

The explainer page and its videos at **https://bealecipher.com**, hosted by one Cloudflare Worker. `bealetreasure.com` forwards to it. It is built from `reports/artifact/`.

| File | Job |
|---|---|
| `../.github/workflows/deploy-site.yml` | Runs on GitHub after a push to `main`: build, upload, test. |
| `build.py` | Makes the files to upload in `data/derived/site/assets/` (untracked) and `src/videos.json`. |
| `src/worker.js` | Serves the videos. |
| `src/videos.json` | The recorded version (size, checksum) of each video on the page. |
| `video/` | The videos themselves, 1920 x 1080, each in AV1 and in H.264 (untracked; made by `../reports/video/web_copy_films.sh`). |
| `get_videos.py` | Fetches the recorded versions into `video/` from the GitHub release `site-videos`. |
| `check.py` | Tests a running copy, local or live. |
| `a11y.mjs`, `ACCESSIBILITY.md` | The accessibility check (WCAG 2.1 AA) every page change must pass, and what a person still checks. |
| `wrangler.jsonc` | The Worker's settings. The domain is not here: it is connected in the Cloudflare dashboard, and `build.py` and `check.py` each name it once. |
| `package.json`, `package-lock.json` | Pin Cloudflare's upload tool, wrangler, and everything it brings along. |
| `fonts/` | The typefaces. |

## Update the site

A push to `main` that touches `site/` or `reports/artifact/` builds the site, uploads it and tests the live copy (`deploy-site.yml`). To build it locally first, which also records which videos belong to the page:

```bash
.venv/bin/python reports/artifact/build.py && .venv/bin/python site/build.py
```

Good to know:

- A failed build or upload leaves the live site as it was. If only the test fails, the new version is live and needs a look.
- To repeat a run without a change: GitHub, Actions, "Deploy the website", Run workflow.
- To go back to the previous version at once: `npx wrangler@4.176.0 rollback --config site/wrangler.jsonc`. The next push deploys `main` again, so fix it there too.
- To upload without GitHub: `npx wrangler@4.176.0 deploy --config site/wrangler.jsonc`.

The upload key is a secret of the `production` environment on GitHub, which only `main` can use. It can replace this site and nothing else, so `wrangler.jsonc` lists no domain.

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
