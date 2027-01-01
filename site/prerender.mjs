// Puts each page's finished text into its own file in data/derived/site/assets, so a search engine or a reader without scripts gets the
// whole page at its address. Run after build.py:
//
//   node site/prerender.mjs
//
// Most lists, tables and charts are drawn by the page's script. This opens every page in a browser, and copies what the script made to the
// marker build.py left. The script replaces that copy with the live page as it starts (see build.py). access.mjs --site compares the two.
import { existsSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { homedir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const SITE = join(dirname(fileURLToPath(import.meta.url)), "../data/derived/site/assets"), MARK = "<!--FINISHED-->";
const { chromium } = createRequire(import.meta.url)("playwright-core");

function browser() {      // the same search as in access.mjs
  if (process.env.CHROME) return process.env.CHROME;
  const base = join(homedir(), "Library/Caches/ms-playwright"), found = existsSync(base) ? readdirSync(base).filter(d => d.startsWith("chromium_headless_shell-")).sort().reverse() : [];
  return [...found.map(d => join(base, d, "chrome-headless-shell-mac-arm64/chrome-headless-shell")), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/usr/bin/google-chrome", "/opt/pw-browsers/chromium"].find(existsSync);
}

const paths = [...readFileSync(join(SITE, "sitemap.xml"), "utf8").matchAll(/<loc>https:\/\/[^/]+(\/[^<]*)<\/loc>/g)].map(m => m[1]);
const server = createServer((q, r) => {
  const p = new URL(q.url, "http://x").pathname;
  if (!paths.includes(p)) return r.writeHead(404).end();
  r.writeHead(200, { "content-type": "text/html" }).end(readFileSync(join(SITE, p, "index.html")));
});
await new Promise(ok => server.listen(0, "127.0.0.1", ok));
const b = await chromium.launch({ executablePath: browser(), args: ["--no-sandbox"] }), sizes = [];
try {
  const p = await (await b.newContext({ viewport: { width: 1280, height: 900 }, reducedMotion: "reduce" })).newPage(), errors = [];
  p.on("pageerror", e => errors.push(e.message));
  for (const path of paths) {
    const file = join(SITE, path, "index.html"), text = readFileSync(file, "utf8");
    if (text.split(MARK).length !== 2) throw Error(`${path}: no marker; run site/build.py first`);
    await p.goto(`http://127.0.0.1:${server.address().port}${path}`);
    await p.waitForTimeout(150);
    const done = await p.evaluate(() => {
      const keep = [document.querySelector("main"), document.querySelector("footer.site")].map(e => e.cloneNode(true));
      for (const e of keep) {
        e.querySelectorAll("video").forEach(v => v.removeAttribute("src"));           // the live page loads the film, once
        e.querySelectorAll(".strings").forEach(s => s.replaceChildren());             // drawn to fit each screen; drawn here they would differ from one computer to the next
        e.querySelectorAll("[tabindex='-1']").forEach(h => h.removeAttribute("tabindex"));
      }
      return keep.map(e => e.outerHTML).join("\n");
    });
    if (errors.length) throw Error(`${path}: ${errors[0]}`);
    if (done.includes("<script")) throw Error(`${path}: a script in the finished text`);
    writeFileSync(file, text.replace(MARK, () => done));
    sizes.push([path, done.length]);
  }
} finally { await b.close(); server.close(); }
const big = sizes.reduce((a, x) => x[1] > a[1] ? x : a);
console.log(`${sizes.length} pages now hold their finished text; the longest is ${big[0]}, ${big[1].toLocaleString("en-US")} characters`);
