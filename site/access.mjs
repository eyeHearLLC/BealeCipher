// Keeps the page at WCAG 2.1 AA: everything about it that a program can check, on every route. Run by a git hook, by Claude and before each deploy:
//
//   node site/access.mjs             the built page, reports/artifact/beale_ciphers.html (by hand)
//   node site/access.mjs --staged    the same page as staged for a commit (hooks/commit-msg)
//   node site/access.mjs --head      the same page as last committed (before it is published)
//   node site/access.mjs --hook      for Claude Code: a quick look at the template after an edit, the whole check when a turn ends (see README.md)
//   node site/access.mjs --self-test plants one fault of each kind and makes sure each is caught
//   node site/access.mjs --site      the finished site in data/derived/site/assets, before it is uploaded (deploy-site.yml)
//
// A page that passed is remembered in data/derived/access_passed, so nothing runs twice. Needs `npm ci --prefix site --ignore-scripts`
// and a Chrome or Chromium (CHROME names another one); in Claude's command sandbox no browser starts, but its hooks run outside it.
// Passing is not proof of conformance: README.md lists what still needs a person.
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { homedir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), ".."), MODE = process.argv[2] || "", need = createRequire(import.meta.url);
const PAGE = "reports/artifact/beale_ciphers.html", TEMPLATE = "reports/artifact/beale_template.html", FILMS = "reports/artifact/videos.json", RECORDED = "site/src/videos.json", CHECKED = "site/film_access.json";
const STAMP = join(ROOT, "data/derived/access_passed"), SITE = join(ROOT, "data/derived/site/assets");
const read = f => MODE === "--staged" || MODE === "--head" ? execFileSync("git", ["show", `${MODE === "--head" ? "HEAD" : ""}:${f}`], { cwd: ROOT, maxBuffer: 1e9 }).toString() : readFileSync(join(ROOT, f), "utf8");
const quit = (code, text) => { (code ? console.error : console.log)(text); process.exit(code); };

// ---- the source, without a browser ---------------------------------------------------------------------------------------
function source(text) {
  const out = [], at = i => "line " + text.slice(0, i).split("\n").length;
  for (const [rx, what] of [[/<img\b(?![^<>]*\balt=)[^<>]*>/g, "a picture without alt (1.1.1)"], [/<(?:div|span|li|td|a)\b[^<>]*\sonclick=/g, "something made clickable that is not a button or link (2.1.1)"],
    [/tabindex="?:?\s*"?[1-9]/g, "a tabindex above 0 (2.4.3)"], [/user-scalable\s*=\s*no|maximum-scale\s*=\s*1\b/g, "zoom is blocked (1.4.4)"], [/<video\b[^>]*\sautoplay/g, "a video that starts by itself (1.4.2)"]])
    for (const m of text.matchAll(rx)) out.push([what, at(m.index)]);
  return out;
}
// every line of the template that takes no data must be in the built page
function stale(template, page) {
  const built = new Set(page.split("\n"));
  return template.split("\n").some(l => !/\/\*[A-Z]+\*\//.test(l) && !built.has(l));
}

// ---- is there anything to do? ------------------------------------------------------------------------------------------
let again = false;
if (MODE === "--hook") {
  const call = JSON.parse(readFileSync(0, "utf8") || "{}");
  if (call.hook_event_name === "PostToolUse") {
    const f = call.tool_input?.file_path || "", out = f.endsWith(TEMPLATE) ? source(readFileSync(f, "utf8")) : [];
    if (out.length) quit(2, `Accessibility (WCAG 2.1 AA), in the template:\n${out.map(x => `- ${x[0]}: ${x[1]}`).join("\n")}`);
    process.exit(0);
  }
  again = !!call.stop_hook_active;       // it already sent Claude back to work once this turn; say it, but do not loop
}
const files = [PAGE, FILMS, RECORDED, CHECKED, "site/access.mjs", TEMPLATE].map(read);
const key = createHash("sha256").update(files.join("\0")).digest("hex");
if (MODE !== "--site" && MODE !== "--self-test" && process.argv[3] !== "--again" && existsSync(STAMP) && readFileSync(STAMP, "utf8").split("\n").includes(key)) quit(0, "Accessibility: this page already passed.");

if (stale(files[5], files[0])) quit(again ? 0 : 2, `Accessibility: ${PAGE} is older than the template. Rebuild it: python3 reports/artifact/build.py && python3 site/build.py`);

const bad = new Map(), fail = (what, where) => bad.set(what, [...(bad.get(what) || []), where]);

for (const [what, where] of source(files[5])) fail(what, `${TEMPLATE}, ${where}`);

// ---- the films: captions, spoken descriptions, and a person's check of each new version --------------------------------
const recorded = JSON.parse(files[2]).videos, checked = JSON.parse(files[3]), open = [];
for (const film of JSON.parse(files[1])) {
  const c = checked[film.id], now = film.parts.flatMap(p => [p.av1, p.src]).map(f => recorded["/" + f]?.sha256.slice(0, 12));
  if (!c || now.join() !== c.files.join()) fail(`the film "${film.id}" is new or changed: check it with reports/video/access_check.py, then record it in ${CHECKED}`, now.join(" "));
  else if (c.open) open.push(`${film.id}: ${c.open}`);
  if (!c?.open && !files[0].includes(`"adFile":"ad/${film.id}.mp3"`)) fail("a film has no spoken picture descriptions (1.2.5)", film.id);
}
if (/"cues":\[\]/.test(files[0])) fail("part of a film has no captions (1.2.2)", "videos");

// ---- the page in a browser ---------------------------------------------------------------------------------------------
let axe, chromium;
try {
  axe = readFileSync(need.resolve("axe-core/axe.min.js"), "utf8");
  ({ chromium } = need("playwright-core"));
} catch { quit(2, "Accessibility: the check is not installed. Run: npm ci --prefix site --ignore-scripts"); }

function browser() {
  if (process.env.CHROME) return process.env.CHROME;
  const base = join(homedir(), "Library/Caches/ms-playwright"), found = existsSync(base) ? readdirSync(base).filter(d => d.startsWith("chromium_headless_shell-")).sort().reverse() : [];
  return [...found.map(d => join(base, d, "chrome-headless-shell-mac-arm64/chrome-headless-shell")), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/usr/bin/google-chrome", "/opt/pw-browsers/chromium"].find(existsSync);
}
const html = MODE === "--site" ? null : `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head><body>${files[0]}</body></html>`;
const serve = async (site, html, spoil = x => x) => {
 const s = createServer((q, r) => {
  const p = new URL(q.url, "http://x").pathname, f = join(site ? SITE : join(ROOT, "reports/artifact"), p.endsWith("/") ? p + "index.html" : p);
  const type = { html: "text/html", svg: "image/svg+xml", jpg: "image/jpeg", mp3: "audio/mpeg" }[p.endsWith("/") ? "html" : p.split(".").pop()] || "application/octet-stream";
  if (p === "/" && html) return r.writeHead(200, { "content-type": type }).end(html);
  if (p.includes("..") || p.endsWith(".mp4") || !existsSync(f)) return r.writeHead(404).end();
  if (type !== "text/html") return r.writeHead(200, { "content-type": type }).end(readFileSync(f));
  const text = spoil(readFileSync(f, "utf8"), p);
  r.writeHead(200, { "content-type": type }).end(q.url.endsWith("?noscript") ? text.replace(/<script>[^]*<\/script>/, "") : text);
 });
 await new Promise(ok => s.listen(0, "127.0.0.1", ok));
 return [s, `http://127.0.0.1:${s.address().port}/`];
};
const [server, URL0] = await serve(MODE === "--site", html);
let b;
try { b = await chromium.launch({ executablePath: browser(), args: ["--no-sandbox"] }); }
catch (e) { quit(2, `Accessibility: no browser would start, so the page is unchecked. Run \`node site/access.mjs\` outside the command sandbox first.\n${e.message.split("\n")[0]}`); }

const inPage = () => {
  window.A = {
    routes: Object.keys(PAGES).map(k => "#/" + k),      // build.py makes sure this names every page in the template
    // text against the colors behind it. axe cannot tell on this page, because of the paper pictures; labels drawn on the map are left to a person
    contrast() {
      const cv = document.createElement("canvas").getContext("2d", { willReadFrequently: true }), seen = {}, out = [];
      const rgba = c => seen[c] ??= (() => { cv.clearRect(0, 0, 1, 1); cv.fillStyle = c; cv.fillRect(0, 0, 1, 1); const d = cv.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; })();
      const over = (f, b) => [0, 1, 2].map(i => f[i] * f[3] + b[i] * (1 - f[3])).concat(1);
      const lum = c => { const q = c.map(v => { v /= 255; return v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }); return .2126 * q[0] + .7152 * q[1] + .0722 * q[2]; };
      const ratio = (a, b) => { a = lum(a); b = lum(b); return (Math.max(a, b) + .05) / (Math.min(a, b) + .05); };
      const behind = e => { const st = []; for (; e; e = e.parentElement) { const c = rgba(getComputedStyle(e).backgroundColor); if (c[3] > 0) { st.push(c); if (c[3] >= 1) break; } } let r = [255, 255, 255, 1]; while (st.length) r = over(st.pop(), r); return r; };
      const w = document.createTreeWalker(document.querySelector("dialog[open]") || document.body, 4);
      for (let n; n = w.nextNode();) {
        const e = n.parentElement;
        if (!n.data.trim() || e.closest("script,style,.digmap,:disabled,[aria-disabled=true]") || !e.getClientRects().length) continue;
        const s = getComputedStyle(e), svg = e.closest("svg");
        if (s.visibility === "hidden") continue;
        const f = rgba(svg ? s.fill : s.color).slice();
        for (let x = e; x; x = x.parentElement) f[3] *= +getComputedStyle(x).opacity;
        const B = behind(svg ? svg.parentElement : e), c = ratio(over(f, B), B), px = parseFloat(s.fontSize);
        if (c < (px >= 24 || px >= 18.66 && +s.fontWeight >= 700 ? 3 : 4.5)) out.push(`${e.tagName.toLowerCase()}.${e.className.baseVal ?? e.className} "${n.data.trim().slice(0, 40)}" ${c.toFixed(2)}:1`);
      }
      return out;
    },
    // axe leaves these to a person: a name or description that points to nothing
    loose() {
      return [...document.querySelectorAll("[aria-labelledby],[aria-describedby],[aria-controls],label[for]")].filter(e => e.getClientRects().length).flatMap(e => ["aria-labelledby", "aria-describedby", "aria-controls", "for"]
        .flatMap(a => (e.getAttribute(a) || "").split(/\s+/).filter(i => i && !document.getElementById(i)).map(i => `${a}="${i}" on ${e.outerHTML.slice(0, 80)}`)));
    },
    clipped() {
      const out = [];
      document.querySelectorAll("body *").forEach(e => {
        if (e.closest("svg,dialog,.vh") || !e.getClientRects().length || !e.textContent.trim()) return;
        const s = getComputedStyle(e);
        if (/hidden|clip/.test(s.overflowX + s.overflowY) && (e.scrollWidth > e.clientWidth + 2 || e.scrollHeight > e.clientHeight + 2)) out.push(`${e.tagName.toLowerCase()}.${e.className}`);
      });
      return out;
    },
  };
};
// faults planted by --self-test, and what must be reported for each
const PLANTS = [
  ["pale text", /too faint/, () => { document.querySelector(".ongoing").style.color = "#bbb"; }],
  ["a button without a name", /button-name/, () => add("<button type=button><svg width=9 height=9></svg></button>")],
  ["a picture without alt", /image-alt/, () => add("<img src='video/poster_short.jpg' width=50>")],
  ["a field without a label", /\[label\]/, () => add("<input type=text>")],
  ["a label that points nowhere", /points to nothing/, () => add("<button aria-labelledby=nowhere>x</button>")],
  ["focus inside something hidden", /aria-hidden-focus/, () => add("<div aria-hidden=true><button>x</button></div>")],
  ["too wide for 320 px", /sideways/, () => add("<div style='width:1400px;height:5px'></div>")],
  ["text cut off by wider spacing", /cut off/, () => add("<div style='width:6em;height:1.1em;line-height:1.1;overflow:hidden;white-space:nowrap'>abcdefgh</div>")],
  ["the focus ring removed", /where the keyboard is/, () => add("<style>*:focus-visible{outline:none!important;box-shadow:none!important}</style>")],
  ["two pages with one title", /share the title/, () => Object.defineProperty(document, "title", { get: () => "x", set() { } })],
  ["a number glued to a name", /read as one word/, () => add("<button type=button>All<span>56</span></button>")],
  ["a search that says nothing", /does not say how many/, () => document.querySelector("#say").removeAttribute("role")],
  ["a search count that comes too soon", /too soon after typing/, () => document.addEventListener("input", () => setTimeout(() => { document.querySelector("#say").textContent = "Showing 1"; }, 1000))],
  ["a second main heading", /one main heading/, () => add("<h1>x</h1>")],
  ["a heading that skips a level", /skips a level/, () => add("<h1>x</h1><h3>y</h3>")],
  ["an error in the script", /page's script/, () => setTimeout(() => { throw Error("planted"); })],
];
async function open_(colorScheme, width) {
  const p = await (await b.newContext({ colorScheme, viewport: { width, height: 900 }, bypassCSP: true, reducedMotion: "reduce" })).newPage();
  p.on("pageerror", e => fail("an error in the page's script", e.message));
  await p.goto(URL0);
  await p.evaluate(inPage);
  if (MODE === "--self-test") await p.evaluate(all => { window.add = h => document.querySelector("#home").insertAdjacentHTML("beforeend", h); all.forEach(f => (0, eval)(`(${f})()`)); }, PLANTS.map(x => String(x[2])));
  return p;
}
const go = async (p, r) => { await p.evaluate(h => { location.hash = h; }, r); await p.waitForTimeout(80); };
const unfold = p => p.evaluate(() => document.querySelectorAll("details").forEach(d => { d.open = true; }));

async function look(scheme, width) {
  const p = await open_(scheme, width), routes = await p.evaluate(() => A.routes), titles = new Map(), at = `${scheme} ${width}`;
  await p.addScriptTag({ content: axe });
  if (routes.length < 30) fail("the check found too few pages; has the page's structure changed?", `${routes.length} routes`);
  for (const r of [...routes, "card 0", "card 20", "card 40"]) {
    if (r.startsWith("card")) {
      await p.evaluate(() => { const d = document.querySelector("dialog"); if (d.open) d.close(); });
      await go(p, "#/tried/cards");
      await p.evaluate(k => document.querySelector(`.lopen[data-go="${k}"]`).click(), r.slice(5));
      await p.waitForTimeout(80);
    } else {
      await go(p, r);
      const t = await p.title();
      if (titles.has(t)) fail(`two pages share the title "${t}" (2.4.2)`, `${titles.get(t)} and ${r}`);
      titles.set(t, r);
    }
    await unfold(p);
    const found = await p.evaluate(async () => {
      const r = await axe.run(document, { runOnly: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"], rules: { "color-contrast": { enabled: false } }, resultTypes: ["violations"] });
      return { axe: r.violations.flatMap(v => v.nodes.map(n => [`${v.help} [${v.id}]`, n.html.slice(0, 110)])), contrast: A.contrast(), loose: A.loose(), heads: [...document.querySelectorAll("main :is(h1,h2,h3,h4,h5,h6)")].filter(e => e.checkVisibility()).map(e => [+(e.getAttribute("aria-level") || e.tagName[1]), e.textContent.slice(0, 40)]), wide: document.documentElement.scrollWidth - innerWidth,
        glued: [...document.querySelectorAll("button > *, a > *")].filter(e => /\w$/.test(e.previousSibling?.nodeType === 3 ? e.previousSibling.data : "") && /^\d/.test(e.textContent) && e.checkVisibility()).map(e => e.parentElement.textContent) };
    });
    for (const [what, where] of found.axe) fail(what, `${r} (${at}): ${where}`);
    for (const x of found.contrast) fail("text too faint for its background (1.4.3)", `${r} (${at}): ${x}`);
    for (const x of found.loose) fail("a label or description points to nothing (1.3.1)", `${r} (${at}): ${x}`);
    if (found.heads[0]?.[0] !== 1 || found.heads.filter(h => h[0] === 1).length !== 1) fail("a page needs one main heading, its title, before the others (1.3.1)", `${r} (${at}): ${found.heads.filter(h => h[0] === 1).map(h => h[1]).join(" and ") || "none"}`);
    found.heads.forEach((h, i) => { if (i && h[0] > found.heads[i - 1][0] + 1) fail("a heading skips a level (1.3.1)", `${r} (${at}): ${h[1]}`); });
    for (const x of found.glued) fail("a name and its number are read as one word (4.1.2)", `${r} (${at}): ${x}`);
    if (found.wide > 0) fail("the page scrolls sideways (1.4.10)", `${r} (${at}): ${found.wide} px`);
  }
}

async function spacing(width) {
  const p = await open_("light", width);
  await p.addStyleTag({ content: "*{line-height:1.5!important;letter-spacing:.12em!important;word-spacing:.16em!important}p{margin-bottom:2em!important}" });
  for (const r of await p.evaluate(() => A.routes)) {
    await go(p, r);
    await unfold(p);
    for (const x of await p.evaluate(() => A.clipped())) fail("text is cut off when a reader widens its spacing (1.4.12)", `${r} (${width}): ${x}`);
  }
}

async function keys(part, of, width) {
  const p = await open_("light", width), all = await p.evaluate(() => A.routes);
  for (const r of all.filter((_, i) => i % of === part)) {
    await go(p, r);
    await p.evaluate(() => { document.activeElement.blur(); scrollTo(0, 0); });
    for (let i = 0; i < 60; i++) {
      await p.keyboard.press("Tab");
      const x = await p.evaluate(() => {
        const e = document.activeElement;
        if (e === document.body) return null;
        // something about it, or about the card around it, must look different with the keyboard there: a line it always has is no sign
        const near = [e, e.parentElement, e.parentElement.parentElement, e.closest(".lcard")].filter(Boolean);
        const now = () => near.map(q => { const s = getComputedStyle(q); return [s.outline, s.boxShadow, s.border, s.backgroundColor].join(); }).join("|");
        const on = now();
        e.blur();
        const off = now();
        e.focus({ focusVisible: true, preventScroll: true });
        return [on !== off || e.tagName === "VIDEO", e.outerHTML.slice(0, 110)];
      });
      if (!x) break;
      if (!x[0]) fail("nothing shows where the keyboard is (2.4.7)", `${r} (${width}): ${x[1]}`);
    }
  }
  if (part || width < 1000) return;
  await go(p, "#/tried/cards");
  await p.focus('.lopen[data-go="3"]');
  await p.keyboard.press("Enter");
  if (!await p.evaluate(() => document.querySelector("dialog[open]")?.contains(document.activeElement))) fail("opening a test card does not move the keyboard into it (2.4.3)", "#/tried/cards");
  await p.keyboard.press("Escape");
  await p.waitForTimeout(80);
  if (await p.evaluate(() => document.querySelector("dialog[open]") || document.activeElement === document.body)) fail("closing a test card loses the keyboard's place (2.4.3)", "#/tried/cards");
  const boxes = [];
  for (const r of all) { await go(p, r); boxes.push(...await p.evaluate(r => [...document.querySelectorAll("input[type=search]")].map(e => [r, e.id]), r)); }
  if (boxes.length < 4) fail("the check found too few search boxes; has the page's structure changed?", `${boxes.length} boxes`);
  for (const [r, id] of boxes) {
    await go(p, r);
    await p.focus("#" + id);
    await p.keyboard.type("har");
    await p.waitForTimeout(1400);
    if (await p.evaluate(() => document.querySelector("#say").textContent)) fail("a search count comes too soon after typing, and VoiceOver drops it (4.1.3)", `${r}: #${id}`);
    await p.waitForTimeout(1000);
    if (!/^Showing \d/.test(await p.evaluate(() => [...document.querySelectorAll("[role=status]")].filter(e => e.checkVisibility()).map(e => e.textContent).join("")))) fail("a search does not say how many it found (4.1.3)", `${r}: #${id}`);
  }
}

// the website's own addresses: what a visitor or a search engine gets at each one, without the script and with it
async function addresses(URL0, few) {
  const p = await (await b.newContext({ bypassCSP: true, reducedMotion: "reduce" })).newPage(), q = await p.context().newPage(), every = Object.keys(JSON.parse(readFileSync(join(ROOT, "reports/artifact/pages.json"), "utf8"))), all = few || every;
  const listed = [...(await (await fetch(URL0 + "sitemap.xml")).text()).matchAll(/<loc>https:\/\/[^/]+(\/[^<]*)<\/loc>/g)].map(m => m[1]);
  if (listed.join() !== every.map(k => k ? `/${k}/` : "/").join()) fail("the sitemap does not list every page", `${listed.length} of ${every.length}`);
  const told = () => ({ title: document.title, canonical: document.querySelector("link[rel=canonical]").href, heads: [...document.querySelectorAll("main :is(h1,h2,h3)")].filter(e => e.checkVisibility()).map(e => e.textContent).join("|"),
    mains: document.querySelectorAll("main").length, chars: document.querySelector("main").textContent.replace(/\s+/g, "").length, dead: [...document.querySelectorAll('a[href^="#"]')].map(a => a.getAttribute("href")).join(" ") });
  for (const k of all) {
    const path = k ? `/${k}/` : "/";
    await p.goto(URL0 + path.slice(1) + "?noscript");
    const plain = await p.evaluate(told);
    await p.addScriptTag({ content: axe });
    for (const v of await p.evaluate(async () => (await axe.run(document, { runOnly: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"], rules: { "color-contrast": { enabled: false } }, resultTypes: ["violations"] })).violations.map(v => [`${v.help} [${v.id}]`, v.nodes[0].html.slice(0, 110)]))) fail(v[0], `${path} without the script: ${v[1]}`);
    await q.goto(URL0 + path.slice(1));
    const live = await q.evaluate(told);
    if (new URL(live.canonical).pathname !== path || plain.canonical !== live.canonical) fail("a page names another address as its own", path);
    if (plain.title !== live.title || plain.heads !== live.heads || Math.abs(plain.chars - live.chars) > 50) fail("a page reads differently without the script; was site/prerender.mjs run?", `${path}: ${plain.title} (${plain.chars}) / ${live.title} (${live.chars})`);
    if (plain.mains !== 1 || live.mains !== 1) fail("a page needs exactly one <main>", path);
    if (live.dead || plain.dead) fail("a link is not a real address", `${path}: ${(live.dead || plain.dead).slice(0, 100)}`);
    await q.goto(URL0 + "#/" + k);                     // an address shared before pages had their own
    if (new URL(q.url()).pathname !== path) fail("an old # address does not lead to its page", `#/${k} gives ${q.url()}`);
  }
  await q.goto("about:blank");
  await q.goto(URL0 + "#" + await q.goto(URL0 + "tried/cards/").then(() => q.evaluate(() => "test-" + TESTS[3].slug)));
  await q.reload();
  if (new URL(q.url()).pathname !== "/tried/cards/" || !/card by card/.test(await q.title())) fail("an old # address does not lead to its page", `a test card gives ${q.url()}`);
}

async function missing() {
  const p = await (await b.newContext({ bypassCSP: true })).newPage();
  await p.goto(URL0 + "404.html");
  await p.addScriptTag({ content: axe });
  for (const v of (await p.evaluate(() => axe.run(document, { runOnly: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"] }))).violations) fail(`${v.help} [${v.id}]`, "404.html");
}

try {
  await Promise.all([look("light", 1280), look("dark", 1280), look("light", 320), spacing(1280), spacing(320), keys(0, 2, 1280), keys(1, 2, 1280), keys(0, 2, 320), keys(1, 2, 320), ...(MODE === "--site" ? [missing(), addresses(URL0)] : [])]);
} catch (e) { fail("the check itself stopped", e.message.split("\n")[0]); }
await b.close();
server.close();

if (MODE === "--self-test") {
  const spoiled = { "/legend/": t => t.replace(/<link rel="canonical"[^>]*>/, '<link rel="canonical" href="https://bealecipher.com/">'), "/verdict/": t => t.replace(/<div id="finished">[^]*?<\/main>/, '<div id="finished"><main><h2>x</h2></main>'),
    "/alphabet/": t => t.replace('<div id="finished">', '<div id="finished"><main></main><a href="#nowhere">x</a>'), "/digs/": t => t.replaceAll('find(location.pathname) || [null]', '[null]').replaceAll('h && find(h)', 'null') };
  const built = existsSync(join(SITE, "sitemap.xml"));
  if (built) {
    const [s, url] = await serve(true, null, (t, p) => p === "/" ? t.replaceAll("h && find(h)", "null") : spoiled[p] ? spoiled[p](t) : t), b0 = b;
    b = await chromium.launch({ executablePath: browser(), args: ["--no-sandbox"] });
    await addresses(url, ["legend", "verdict", "alphabet", "digs"]);
    await b.close(); s.close(); b = b0;
  }
  const got = [...bad.keys()], results = PLANTS.map(([name, rx]) => [name, got.some(x => rx.test(x))]);
  for (const [name, text] of [["source: picture without alt", "<img src=a>"], ["source: clickable div", '<div onclick="x()">'], ["source: tabindex 3", '<b tabindex="3">'], ["source: zoom blocked", "user-scalable=no"], ["source: video starts by itself", "<video src=a autoplay>"]]) results.push([name, source(text).length === 1]);
  if (built) for (const [name, rx] of [["website: a page that names another address", /names another address/], ["website: no finished text", /without the script/], ["website: two mains", /exactly one <main>/], ["website: a link with no address", /not a real address/], ["website: an old address that goes nowhere", /old # address/]]) results.push([name, got.some(x => rx.test(x))]);
  else console.log("not tried: the faults in the website's own addresses; build it first (site/build.py, site/prerender.mjs)");
  results.push(["page not rebuilt", stale("a\nnew line", "a")]);
  results.forEach(([name, ok]) => console.log(`${ok ? "caught" : "MISSED"}  ${name}`));
  const missed = results.filter(x => !x[1]).length;
  quit(missed ? 2 : 0, missed ? `${missed} planted faults were missed.` : "Every planted fault was caught.");
}

// ---- the answer --------------------------------------------------------------------------------------------------------
const gaps = open.map(x => `Known gap, ${x}`).join("\n");
if (bad.size) {
  quit(again ? 0 : 2, `Accessibility (WCAG 2.1 AA): ${bad.size} problem${bad.size > 1 ? "s" : ""}. Fix the page, build it, and check again with \`node site/access.mjs\`.\n`
    + [...bad].map(([what, where]) => `- ${what}: ${where.length} place${where.length > 1 ? "s" : ""}\n${where.slice(0, 4).map(w => "    " + w).join("\n")}`).join("\n") + (gaps ? "\n" + gaps : ""));
}
if (MODE !== "--site") {
  mkdirSync(dirname(STAMP), { recursive: true });
  writeFileSync(STAMP, [key, ...(existsSync(STAMP) ? readFileSync(STAMP, "utf8").split("\n") : [])].slice(0, 50).join("\n"));
}
quit(0, `Accessibility: every check a program can make passed.${gaps ? "\n" + gaps : ""}`);
