// Accessibility check of the built page against what a program can test of WCAG 2.1 AA. No packages needed: Node and a headless Chromium.
//
//   node site/a11y.mjs                  the built page, reports/artifact/beale_ciphers.html; skipped if this exact page has passed
//   node site/a11y.mjs --full           the same, with every test card opened (before publishing)
//   node site/a11y.mjs --commit         the page as staged in git, if the commit touches it (.githooks/commit-msg)
//   node site/a11y.mjs --ref HEAD       the page in a commit; can be joined with --full
//   node site/a11y.mjs --self-test      plant one fault of each kind and make sure each is caught
//   node site/a11y.mjs --edit, --stop   for agent hooks: a quick look at the source after an edit; the whole check when work stops
//
// Tested in light and dark, wide and at 320 px, with every fold open: text contrast (1.4.3), a name for every control, picture and region
// (1.1.1, 4.1.2), ids and references (1.3.1), heading order, visible focus (2.4.7), keyboard reach of scrolling areas (2.1.1), tab
// order (2.4.3), no sideways scroll at 320 px (1.4.10), language and title, zoom, and captions and picture descriptions for the films.
// A pass is not proof of conformance: site/ACCESSIBILITY.md lists what a person still has to check.
import { execFileSync, spawn } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import http from "node:http";
import { homedir, tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = dirname(dirname(fileURLToPath(import.meta.url))), ART = "reports/artifact/", TPL = ART + "beale_template.html", PAGE = ART + "beale_ciphers.html";
const PASSED = join(ROOT, "data/derived/a11y/passed.json"), BUILD = ".venv/bin/python reports/artifact/build.py && .venv/bin/python site/build.py";
// Gaps that are known and accepted for now. Take a line out when it is fixed: from then on it is held.
const KNOWN = { "film long: no spoken picture descriptions": "wait for the redrawn half-hour film (1.2.5)" };
const arg = n => process.argv.includes("--" + n), val = n => arg(n) ? process.argv[process.argv.indexOf("--" + n) + 1] : null;
const git = (...a) => execFileSync("git", ["-C", ROOT, ...a], { encoding: "utf8", maxBuffer: 1 << 28 });
const sleep = ms => new Promise(k => setTimeout(k, ms));
class CannotRun extends Error {}

// ---- the source, without a browser -------------------------------------------------------------------------------------
function source(html) {
  const bad = [], at = i => "line " + html.slice(0, i).split("\n").length;
  for (const m of html.matchAll(/<(img|div|span|li|td|a)\b[^<>]*>/g)) {
    if (m[1] === "img" && !/\balt=/.test(m[0])) bad.push(`${at(m.index)}: <img> without alt`);
    if (m[1] !== "img" && /\sonclick=/.test(m[0])) bad.push(`${at(m.index)}: <${m[1]}> made clickable; use a button or a link`);
  }
  for (const m of html.matchAll(/tabindex="?:?\s*"?([1-9]\d*)/g)) bad.push(`${at(m.index)}: tabindex ${m[1]}; only 0 and -1 keep the tab order`);
  for (const m of html.matchAll(/user-scalable\s*=\s*no|maximum-scale\s*=\s*1\b/g)) bad.push(`${at(m.index)}: zoom is blocked`);
  for (const m of html.matchAll(/<video\b[^>]*\sautoplay/g)) bad.push(`${at(m.index)}: a video starts by itself`);
  return bad;
}
const head = b => (b.match(/<html lang="en">/g) || []).length === 2 && b.includes("<title>{TITLE}</title>") ? [] : ["site/build.py: the page and the 404 page each need lang=\"en\" and a title"];
function stale(tpl, page) {
  const built = new Set(page.split("\n"));
  return tpl.split("\n").some(l => !/\/\*[A-Z]+\*\//.test(l) && !built.has(l));
}

// ---- in the page: returns a list of faults for what is shown now --------------------------------------------------------
function look(opt) {
  const out = new Set(), short = e => {
    const c = typeof e.className === "string" && e.className.trim() ? "." + e.className.trim().split(/\s+/)[0] : "";
    return `<${e.localName}${e.id ? "#" + e.id : c}> "${(e.textContent || "").trim().replace(/\s+/g, " ").slice(0, 40)}"`;
  };
  const shown = e => e.checkVisibility({ visibilityProperty: true, opacityProperty: true }) && e.getClientRects().length > 0;
  const top = document.querySelector("dialog[open]") || document.body, all = [...top.querySelectorAll("*")].filter(shown);
  // colors come back in several notations (color-mix); a canvas reads them all
  const cv = look.cv ||= Object.assign(document.createElement("canvas"), { width: 1, height: 1 }).getContext("2d", { willReadFrequently: true }), memo = look.memo ||= {};
  const rgba = s => memo[s] ||= (cv.clearRect(0, 0, 1, 1), cv.fillStyle = s, cv.fillRect(0, 0, 1, 1), (d => [d[0], d[1], d[2], d[3] / 255])(cv.getImageData(0, 0, 1, 1).data));
  const over = (a, b) => [0, 1, 2].map(i => a[i] * a[3] + b[i] * (1 - a[3])).concat(1);
  const lum = c => { const [r, g, b] = c.map(v => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b; };
  const behind = e => {
    const layers = []; let faded = 1;
    for (let n = e; n; n = n.parentElement) {
      const s = getComputedStyle(n); faded *= +s.opacity;
      if (s.backgroundImage !== "none" && /url\(/.test(s.backgroundImage)) return null;   // a picture: for a person to judge
      const c = rgba(s.backgroundColor); if (c[3] > 0) layers.push(c); if (c[3] > .99) break;
      if (n.localName === "dialog") break;
    }
    return [layers.reverse().reduce((b, c) => over(c, b), [255, 255, 255, 1]), faded];
  };
  for (const e of all) {
    if (![...e.childNodes].some(n => n.nodeType === 3 && n.data.trim())) continue;
    if (e.closest("[disabled],[aria-disabled=true],svg,script,style,option")) continue;     // svg text has its own shapes behind it
    const s = getComputedStyle(e), box = e.getBoundingClientRect();
    if (box.width <= 1 || box.height <= 1 || /inset\(50%|rect\(0/.test(s.clipPath + s.clip)) continue;                // for screen readers only
    const b = behind(e); if (!b) continue;
    const ink = rgba(s.color), c = over([ink[0], ink[1], ink[2], ink[3] * b[1]], b[0]), [x, y] = [lum(c), lum(b[0])].sort((p, q) => q - p), r = (x + .05) / (y + .05);
    const px = parseFloat(s.fontSize), need = px >= 24 || (px >= 18.66 && +s.fontWeight >= 700) ? 3 : 4.5;
    if (r < need - .005) out.add(`contrast ${r.toFixed(2)}, needs ${need}: ${short(e)}`);
  }
  const ids = {}; document.querySelectorAll("[id]").forEach(e => ids[e.id] = (ids[e.id] || 0) + 1);
  for (const i in ids) if (ids[i] > 1) out.add(`id used ${ids[i]} times: ${i}`);
  document.querySelectorAll("[aria-labelledby],[aria-describedby],[aria-controls],label[for]").forEach(e => shown(e) && ["aria-labelledby", "aria-describedby", "aria-controls", "for"].forEach(a =>
    (e.getAttribute(a) || "").split(/\s+/).filter(Boolean).forEach(i => ids[i] || out.add(`${a} points to no element: ${i}`))));
  let last = 0;
  for (const e of all) {
    if (/^h[1-6]$/.test(e.localName) || e.getAttribute("role") === "heading") {
      const l = +(e.getAttribute("aria-level") || e.localName[1]);
      if (last && l > last + 1) out.add(`heading level jumps from ${last} to ${l}: ${short(e)}`); last = l;
    }
    if (e.tabIndex > 0) out.add(`tabindex above 0: ${short(e)}`);
    if (e.tabIndex >= 0 && e.closest("[aria-hidden=true]")) out.add(`can be focused but is hidden from screen readers: ${short(e)}`);
    const s = getComputedStyle(e);
    if (/auto|scroll/.test(s.overflowX + s.overflowY) && e !== top && (e.scrollWidth > e.clientWidth + 2 || e.scrollHeight > e.clientHeight + 2)
      && e.tabIndex < 0 && !e.querySelector("a[href],button,input,select,textarea,summary,[tabindex='0']")) out.add(`scrolls, but the keyboard cannot reach it (tabindex=0, role, label): ${short(e)}`);
  }
  if (opt.w <= 320 && document.documentElement.scrollWidth > opt.w + 1) out.add(`page scrolls sideways: ${document.documentElement.scrollWidth} px wide at ${opt.w}`);
  if (opt.focus) {
    const mark = e => { let t = ""; for (let n = e, k = 0; n && k < 4; n = n.parentElement, k++) { const s = getComputedStyle(n); t += [s.outlineStyle === "none" ? "" : s.outlineWidth + s.outlineColor, s.boxShadow, s.borderColor, s.backgroundColor, s.stroke].join() + "|"; } return t; };
    const was = document.activeElement; was?.blur?.();
    for (const e of all) if (e.tabIndex >= 0 && e.matches("a[href],button,input,select,textarea,summary,video,[tabindex]") && !e.matches(":disabled")) {
      const before = mark(e); e.focus({ preventScroll: true, focusVisible: true });
      if (document.activeElement === e && mark(e) === before) out.add(`focus cannot be seen: ${short(e)}`); e.blur();
    }
    was?.focus?.({ preventScroll: true });
  }
  return [...out];
}

// ---- the browser --------------------------------------------------------------------------------------------------------
function chromium() {
  const cache = [join(homedir(), "Library/Caches/ms-playwright"), join(homedir(), ".cache/ms-playwright"), "/opt/pw-browsers"];
  const all = cache.filter(existsSync).flatMap(b => readdirSync(b).filter(d => /^chromium/.test(d)).sort().reverse().flatMap(d => ["chrome-headless-shell-mac-arm64/chrome-headless-shell", "chrome-headless-shell-linux64/chrome-headless-shell", "chrome-linux64/chrome", "chrome-linux/chrome"].map(x => join(b, d, x))));
  const f = [process.env.CHROMIUM, ...all, "/usr/bin/google-chrome", "/usr/bin/chromium"].find(x => x && existsSync(x));
  if (!f) throw new CannotRun("no headless Chromium found; set CHROMIUM to one");
  return f;
}
async function browser(html) {
  const faces = [...readFileSync(join(ROOT, "site/build.py"), "utf8").matchAll(/\("([^"]+)", (\d+), "(\w+)", "([\w-]+)"\)/g)]
    .map(m => `@font-face{font-family:"${m[1]}";font-weight:${m[2]};font-style:${m[3]};src:url("/f/${m[4]}.woff2")}`).join("");
  const page = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>page</title><style>${faces}body{margin:0}img{max-width:100%}[hidden]:not([hidden=until-found i]){display:none!important}</style></head><body>${html.slice(html.indexOf("<style>"))}</body></html>`;
  const srv = http.createServer((q, r) => {
    const u = q.url.split("?")[0], f = u.startsWith("/f/") ? join(ROOT, "site/fonts", u.slice(3)) : join(ROOT, ART, u);
    if (u === "/") return r.writeHead(200, { "content-type": "text/html; charset=utf-8" }).end(page);
    if (u.includes("..") || !/\.(woff2|jpg|mp3)$/.test(u) || !existsSync(f)) return r.writeHead(404).end();
    r.writeHead(200).end(readFileSync(f));
  });
  await new Promise(k => srv.listen(0, "127.0.0.1", k)).catch(e => { throw new CannotRun(e.message); });
  const dir = mkdtempSync(join(tmpdir(), "a11y-")), tabs = [];
  const child = spawn(chromium(), ["--headless", "--no-sandbox", "--remote-debugging-port=0", "--mute-audio", "--user-data-dir=" + dir, "about:blank"], { stdio: ["ignore", "ignore", "pipe"] });
  process.on("exit", () => child.kill());
  const port = await new Promise((k, no) => { let b = ""; child.stderr.on("data", d => { const m = /ws:\/\/[^:]+:(\d+)/.exec(b += d); if (m) k(m[1]); }); child.on("exit", () => no(new CannotRun("the browser did not start: " + b.slice(-200)))); setTimeout(() => no(new CannotRun("the browser did not start in 60 s")), 60000).unref(); });
  return {
    async tab() {
      const t = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: "PUT" })).json(), ws = new WebSocket(t.webSocketDebuggerUrl), wait = {}; let id = 0;
      await new Promise(k => ws.onopen = k); tabs.push(ws);
      ws.onclose = () => { for (const i in wait) wait[i]({ error: { message: "the browser closed" } }); };
      ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id) { wait[m.id](m); delete wait[m.id]; } };
      const send = (method, params = {}) => new Promise((k, no) => { wait[++id] = m => m.error ? no(Error(method + ": " + m.error.message)) : k(m.result); ws.send(JSON.stringify({ id, method, params })); });
      const run = async x => { const r = await send("Runtime.evaluate", { expression: x, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result.value; };
      return { send, run, url: `http://127.0.0.1:${srv.address().port}/` };
    },
    close() { tabs.forEach(w => w.close()); child.removeAllListeners("exit"); child.once("exit", () => rmSync(dir, { recursive: true, force: true, maxRetries: 5 })); child.kill(); srv.close(); srv.closeAllConnections(); },
  };
}
const NAMED = new Set("button link checkbox radio textbox searchbox combobox listbox slider spinbutton switch tab menuitem image img dialog region group figure video Video DisclosureTriangle heading".split(" "));
const MAY = new Set(["group", "figure"]);   // a name is only needed when the page gives them a role by hand
async function names(t) {
  const { nodes } = await t.send("Accessibility.getFullAXTree"), bad = [];
  for (const n of nodes) if (!n.ignored && NAMED.has(n.role?.value) && !MAY.has(n.role.value) && !(n.name?.value || "").trim()) {
    let what = ""; try { what = (await t.send("DOM.describeNode", { backendNodeId: n.backendDOMNodeId })).node; what = `<${what.localName} ${(what.attributes || []).join(" ").slice(0, 80)}>`; } catch { }
    bad.push(`no name for a screen reader: ${n.role.value} ${what}`);
  }
  return bad;
}
async function open(b, w, dark, plant = "") {
  const t = await b.tab();
  await t.send("Page.enable"); await t.send("DOM.enable"); await t.send("Accessibility.enable");
  await t.send("Emulation.setDeviceMetricsOverride", { width: w, height: 800, deviceScaleFactor: 1, mobile: false });
  await t.send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-color-scheme", value: dark ? "dark" : "light" }, { name: "prefers-reduced-motion", value: "reduce" }] });
  await t.send("Page.navigate", { url: t.url });
  for (let i = 0; ; i++) { if (await t.run(`document.readyState==="complete"&&location.href!=="about:blank"`)) break; if (i > 480) throw new CannotRun("the page did not load in 2 minutes"); await sleep(250); }
  await t.run(`document.fonts.ready.then(()=>1)`); await t.run(`window.look=${look};1`); if (plant) await t.run(plant + ";1");
  return t;
}
const VIEWS = `(()=>{const h=new Set([""]);document.querySelectorAll("section[data-view]").forEach(v=>{h.add("/"+v.dataset.view);v.querySelectorAll(".page[data-page]").forEach(p=>{if(p.dataset.page!=="main")h.add("/"+v.dataset.view+"/"+p.dataset.page)})});return [...h]})()`;
const go = (t, h) => t.run(`(async()=>{const f=()=>new Promise(k=>setTimeout(k,40));if(location.hash.slice(1)!==${JSON.stringify(h)}){location.hash=${JSON.stringify(h || "/")};await f()}const r=document.querySelector("dialog[open]")||document;r.querySelectorAll("details:not([open])").forEach(d=>d.checkVisibility()&&(d.open=true));await f();return 1})()`);

async function inspect(html, full) {
  const b = await browser(html), found = new Map(); let views = 0;
  const add = (where, list) => list.forEach(x => found.set(x, [...(found.get(x) || []), where]));
  try {
    const plan = [[1280, false], [320, true], [1280, true], [320, false]];
    await Promise.all([0, 1].map(async () => {                       // two tabs at a time: enough, and kind to a busy computer
      for (let p; p = plan.shift();) {
        const [w, dark] = p, t = await open(b, w, dark), list = await t.run(VIEWS), n = await t.run("TESTS.length");
        const cards = [...Array(n).keys()].filter(i => full ? w === 320 === dark : i % 21 === 0);   // in a full run, wide in light and narrow in dark
        views = list.length;
        for (const h of [...list, ...cards.map(i => i)]) {
          const hash = typeof h === "number" ? await t.run(`"test-"+TESTS[${h}].slug`) : h; await go(t, hash);
          const where = `${"#" + (hash || "/")} (${w} px, ${dark ? "dark" : "light"})`;
          add(where, await t.run(`look({w:${w},focus:${!dark || w === 1280}})`));
          if (w === 1280 && !dark) add(where, await names(t));
        }
      }
    }));
    const m = /const VIDEOS\s*=\s*(\[.*?\]);?\s*$/m.exec(html) || /(\[\{"id":"\w+".*?\}\]\}\]);/.exec(html), films = m && JSON.parse(m[1]);
    if (!films) add("films", ["the list of films was not found in the page"]);
    for (const v of films || []) {
      if (v.parts.some(p => !p.cues?.length)) add("films", [`film ${v.id}: a part has no captions`]);
      if (!v.adFile) add("films", [`film ${v.id}: no spoken picture descriptions`]);
    }
  } finally { b.close(); }
  return { found, views };
}

// ---- faults planted on purpose: each must be caught ---------------------------------------------------------------------
const PLANTS = [
  ["pale text", `document.querySelector("#home p").style.color="#c9b88a"`, /^contrast/],
  ["button without a name", `document.querySelector("#home").insertAdjacentHTML("beforeend","<button type=button><svg width=9 height=9></svg></button>")`, /^no name.*button/],
  ["picture without alt", `document.querySelector("#home").insertAdjacentHTML("beforeend","<img src='/video/poster_short.jpg' width=50 height=50>")`, /^no name.*(img|image)/],
  ["field without a label", `document.querySelector("#home").insertAdjacentHTML("beforeend","<input type=text>")`, /^no name.*textbox/],
  ["id used twice", `document.querySelector("#home").insertAdjacentHTML("beforeend","<i id=film-ad>x</i>")`, /^id used/],
  ["label for nothing", `document.querySelector("#film-ad").setAttribute("aria-describedby","nowhere")`, /points to no element/],
  ["heading level skipped", `document.querySelector("#home").insertAdjacentHTML("beforeend","<h2>a</h2><h5>b</h5>")`, /^heading level/],
  ["focus ring removed", `document.head.insertAdjacentHTML("beforeend","<style>*:focus-visible{outline:none!important;box-shadow:none!important}</style>")`, /^focus cannot/],
  ["scroll box out of reach", `document.querySelector("#home").insertAdjacentHTML("beforeend","<div style='height:20px;overflow:auto'><p>a</p><p>b</p><p>c</p></div>")`, /^scrolls, but/],
  ["tab order forced", `document.querySelector("#film-ad").tabIndex=5`, /^tabindex above/],
  ["hidden but focusable", `document.querySelector("#home").insertAdjacentHTML("beforeend","<div aria-hidden=true><button>x</button></div>")`, /^can be focused/],
  ["too wide for 320 px", `document.querySelector("#home").insertAdjacentHTML("beforeend","<div style='width:600px;height:5px'></div>")`, /^page scrolls/],
];
async function selfTest(html) {
  const b = await browser(html); let missed = 0;
  try {
    const clean = await open(b, 320, false); await go(clean, ""); const base = new Set([...await clean.run(`look({w:320,focus:true})`), ...await names(clean)]);
    const jobs = [...PLANTS];
    await Promise.all([0, 1].map(async () => { for (let j; j = jobs.shift();) {
      const t = await open(b, 320, false, j[1]); await go(t, "");
      const hit = [...await t.run(`look({w:320,focus:true})`), ...await names(t)].filter(x => !base.has(x)).some(x => j[2].test(x));
      if (!hit) missed++; console.log(`${hit ? "caught" : "MISSED"}  ${j[0]}`); t.send("Page.close").catch(() => { });
    } }));
  } finally { b.close(); }
  for (const [n, h] of [["source: <img> without alt", "<img src=a>"], ["source: clickable div", '<div onclick="x()">'], ["source: tabindex 3", '<b tabindex="3">'], ["source: zoom blocked", "user-scalable=no"], ["source: video starts by itself", "<video src=a autoplay>"]]) {
    const hit = source(h).length > 0; if (!hit) missed++; console.log(`${hit ? "caught" : "MISSED"}  ${n}`);
  }
  if (!stale("a\nnew line\n", "a\n")) { missed++; console.log("MISSED  page not rebuilt"); } else console.log("caught  page not rebuilt");
  console.log(missed ? `${missed} planted faults were MISSED` : "every planted fault was caught");
  return missed ? 1 : 0;
}

// ---- which page, and what to say ----------------------------------------------------------------------------------------
async function check({ tpl, page, builder }, full) {
  const quick = [...source(tpl), ...head(builder)];
  if (stale(tpl, page)) return [`the built page is older than ${TPL}. Rebuild: ${BUILD}`];
  if (quick.length) return quick;
  const key = createHash("sha256").update(page).update(readFileSync(fileURLToPath(import.meta.url))).digest("hex");
  let seen = {}; try { seen = JSON.parse(readFileSync(PASSED, "utf8")); } catch { }
  if (seen[key] === "full" || (seen[key] && !full)) { console.log("accessibility: this page has already passed"); return []; }
  const { found, views } = await inspect(page, full), bad = [];
  for (const [x, where] of found) if (KNOWN[x]) console.log(`known gap, accepted for now: ${x}; ${KNOWN[x]}`); else bad.push(`${x}\n      at ${where[0]}${where.length > 1 ? ` and ${where.length - 1} more` : ""}`);
  if (!bad.length) {
    mkdirSync(dirname(PASSED), { recursive: true }); writeFileSync(PASSED, JSON.stringify(Object.fromEntries([...Object.entries(seen).slice(-19), [key, full ? "full" : "yes"]])));
    console.log(`accessibility: passed, ${views} views in light and dark at 1280 and 320 px${full ? ", every test card" : ""}`);
  }
  return bad;
}
const FILES = { tpl: TPL, page: PAGE, builder: "site/build.py" };
const from = rev => Object.fromEntries(Object.entries(FILES).map(([k, f]) => [k, git("show", `${rev}:${f}`)]));
const disk = () => Object.fromEntries(Object.entries(FILES).map(([k, f]) => [k, readFileSync(join(ROOT, f), "utf8")]));
const HELP = "Fix the page, not the check (site/ACCESSIBILITY.md).";

async function main() {
  const say = bad => { console.error(`accessibility: ${bad.length} fault${bad.length > 1 ? "s" : ""} (WCAG 2.1 AA)\n` + bad.slice(0, 40).map(x => "  - " + x).join("\n") + (bad.length > 40 ? `\n  ... and ${bad.length - 40} more` : "") + "\n" + HELP); };
  if (arg("edit") || arg("stop")) {
    let input = {}; try { input = JSON.parse(readFileSync(0, "utf8")); } catch { }
    if (arg("edit")) {
      const f = input.tool_input?.file_path || ""; if (!f.endsWith(TPL)) return 0;
      const bad = source(readFileSync(f, "utf8")); if (bad.length) say(bad); return bad.length ? 2 : 0;
    }
    try { const bad = await check(disk(), false); if (!bad.length) return 0; say(bad); return input.stop_hook_active ? 1 : 2; }   // ask once per turn, then only tell
    catch (e) { console.error("accessibility: the check could not run: " + e.message); return 1; }
  }
  if (arg("self-test")) return selfTest(disk().page);
  if (arg("commit")) {
    const staged = git("diff", "--cached", "--name-only").split("\n");
    if (!staged.some(f => [TPL, PAGE, "site/build.py", "site/a11y.mjs"].includes(f))) return 0;
  }
  const bad = await check(arg("commit") ? from("") : val("ref") ? from(val("ref")) : disk(), arg("full"));
  if (bad.length) say(bad); return bad.length ? 1 : 0;
}
setTimeout(() => { console.error("accessibility: the check could not run: no result after 170 s"); process.exit(3); }, 170000).unref();
main().then(c => { process.exitCode = c; setTimeout(() => process.exit(c), 3000).unref(); }, e => { console.error("accessibility: the check could not run: " + (e.message || e)); process.exit(3); });
