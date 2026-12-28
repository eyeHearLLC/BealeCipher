// Photograph film.html frame by frame with headless Chromium. No npm packages: DevTools protocol over Node's WebSocket.
//   node render.mjs stills <outdir> <t1,t2,...>        PNG stills at those times
//   node render.mjs part <k/n> <outfile.mp4> [fps]     the k-th of n equal parts of the video, silent, via ffmpeg (24 frames a second)
//   node render.mjs strip <outdir> <t1,t2,...> [n]     n frames in a row (8) from each of those times, to look at movement
//   node render.mjs cast <n> [k/m]                     which of n parts show a figure, so only those need drawing again
// CUT=long or CUT=short says which film. It is drawn on the graphics chip. SUB: how many exposures make one frame (16 for the film, 1 for a quick still).
// Chromium cannot start inside the command sandbox. Set CHROME to use another browser binary.
import { spawn } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync, mkdtempSync, rmSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const CUT = process.env.CUT, GPU = ["--use-angle=metal", "--enable-gpu", "--ignore-gpu-blocklist"];
if (!CUT) throw new Error("set CUT to short or long");
const FPS = 24, SUB = +(process.env.SUB || (process.argv[2] === "part" ? 16 : 1));
const TL = JSON.parse(readFileSync(join(HERE, "../../data/derived/video", CUT, "timeline.json"), "utf8"));

function browser() {
  if (process.env.CHROME) return process.env.CHROME;
  const base = join(homedir(), "Library/Caches/ms-playwright");
  for (const d of existsSync(base) ? readdirSync(base).filter(d => d.startsWith("chromium_headless_shell-")).sort().reverse() : []) {
    const p = join(base, d, "chrome-headless-shell-mac-arm64/chrome-headless-shell");
    if (existsSync(p)) return p;
  }
  return "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
}

async function open() {
  const prof = mkdtempSync(join(tmpdir(), "beale-video-"));
  const p = spawn(browser(), ["--headless", "--remote-debugging-port=0", `--user-data-dir=${prof}`, "--allow-file-access-from-files", "--hide-scrollbars",
    "--force-color-profile=srgb", "--force-device-scale-factor=1", "--no-first-run", "--window-size=1920,1080", ...GPU, "about:blank"], { stdio: ["ignore", "ignore", "pipe"] });
  // the browser never outlives this program, however it is stopped
  process.on("exit", () => p.kill("SIGKILL")); for (const s of ["SIGINT", "SIGTERM", "SIGHUP"]) process.once(s, () => process.exit(1));
  const url = await new Promise((ok, no) => { let b = ""; p.stderr.on("data", d => { b += d; const m = b.match(/DevTools listening on (ws:\S+)/); if (m) ok(m[1]); }); p.on("exit", c => no(new Error("browser exited " + c + "\n" + b))); });
  const list = await (await fetch(url.replace("ws:", "http:").replace(/\/devtools.*/, "/json/list"))).json();
  const ws = new WebSocket(list.find(t => t.type === "page").webSocketDebuggerUrl);
  await new Promise(r => { ws.onopen = r; });
  let id = 0; const wait = new Map(), errors = [];
  ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id) { const w = wait.get(d.id); wait.delete(d.id); d.error ? w[1](new Error(d.error.message)) : w[0](d.result); } else if (d.method === "Runtime.exceptionThrown") errors.push(d.params.exceptionDetails.exception?.description || d.params.exceptionDetails.text); };
  const send = (method, params = {}) => new Promise((ok, no) => { wait.set(++id, [ok, no]); ws.send(JSON.stringify({ id, method, params })); });
  const run = async e => { const r = await send("Runtime.evaluate", { expression: e, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result.value; };
  await send("Page.enable"); await send("Runtime.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: 1920, height: 1080, deviceScaleFactor: 1, mobile: false });
  await send("Page.navigate", { url: pathToFileURL(join(HERE, "film.html")).href + "?cut=" + CUT + (process.env.DRAFT ? "&draft" : "") + (process.env.TRIMS === "0" ? "&plain" : "") });
  for (let i = 0; !(await run("window.READY === true")); i++) { if (errors.length || i > 1200) throw new Error("stage did not load: " + errors.join("\n")); await new Promise(r => setTimeout(r, 50)); }
  const shot = async (t, format = "png", quality) => { await run(`seek(${t}, ${SUB})`); if (errors.length) throw new Error(errors.join("\n")); return Buffer.from((await send("Page.captureScreenshot", { format, quality, optimizeForSpeed: true })).data, "base64"); };
  const picture = async () => Buffer.from((await send("Page.captureScreenshot", { format: "png", optimizeForSpeed: true })).data, "base64");
  return { shot, picture, run, errors, close: async () => { ws.close(); p.kill(); setTimeout(() => p.kill("SIGKILL"), 5000).unref(); await new Promise(r => p.on("exit", r)); rmSync(prof, { recursive: true, force: true }); } };
}

const [mode, a, b, c] = process.argv.slice(2);
const page = await open();
try {
  if (mode === "bake") { // sculpt the k-th of n shares of the bodies and keep them on disk
    const [k, n] = a.split("/").map(Number), out = join(HERE, "../../data/derived/video/bodies"); mkdirSync(out, { recursive: true }); const keys = (await page.run("Object.keys(BODIES)")).filter((q, i) => i % n === k);
    for (const q of keys) { const stamp = await page.run(`stampOf(${JSON.stringify(q)})`), f = join(out, `${q}.${stamp}.bin`); if (!existsSync(f)) writeFileSync(f, Buffer.from(await page.run(`packed(BODIES[${JSON.stringify(q)}]())`), "base64")); for (const g of readdirSync(out)) if (g.startsWith(q + ".") && !g.includes("." + stamp + ".")) rmSync(join(out, g)); }
  } else if (mode === "stills") {
    mkdirSync(a, { recursive: true });
    for (const t of b.split(",").map(Number)) writeFileSync(join(a, `t${t.toFixed(1).padStart(6, "0")}.png`), await page.shot(t));
  } else if (mode === "strip") {
    mkdirSync(a, { recursive: true });
    for (const t of b.split(",").map(Number)) for (let i = 0; i < +(c || 8); i++) writeFileSync(join(a, `s${t.toFixed(2)}_${String(i).padStart(2, "0")}.png`), await page.shot((Math.floor(t * FPS) + i + .5) / FPS));
  } else if (mode === "try") { // a workbench: b is a script that sets window.TRY = { name: () => { draw one picture } }
    mkdirSync(a, { recursive: true }); await page.run(readFileSync(b, "utf8") + ";0");
    for (const k of await page.run("Object.keys(TRY)")) { const ms = await page.run(`(() => { const t0 = performance.now(); TITLES.clear(); F.after = null; TRY[${JSON.stringify(k)}](); if (F.after) F.after(); F.end(1); TITLES.flush(1); F.gl.finish(); return performance.now() - t0; })()`); writeFileSync(join(a, k + ".png"), await page.picture()); console.log(k, ms.toFixed(0) + " ms"); }
  } else if (mode === "check") { // draws the start, middle and end of every shot, prints each error once and any slow shot
    const bad = await page.run(`(() => { const out = [], seen = new Set(); let n = 0; for (const s of REEL.scenes) s.shots.forEach((q, i) => { for (const k of [.01, .5, .98]) { const t = q.a + (q.b - q.a) * k, t0 = performance.now(); n++; if (q.b <= q.a) out.push(s.id + " shot " + i + " has no length"); try { REEL.seek(s.start + t); F.gl.finish(); } catch (e) { const m = s.id + " shot " + i + " at " + (s.start + t).toFixed(1) + ": " + (e.stack || e).split("\\n").slice(0, 2).join(" "); if (!seen.has(s.id + i)) out.push(m); seen.add(s.id + i); } const d = performance.now() - t0; if (d > 90 && k > .1) out.push(s.id + " shot " + i + " slow: " + d.toFixed(0) + " ms"); } }); out.push(n + " moments drawn"); return out.join("\\n"); })()`);
    console.log([...page.errors, bad].join("\n"));
  } else if (mode === "cast") { // which of n parts show a figure (a person, beast or machine): the parts to draw again after a change to people.js, models.js or props.js. b, as k/m, takes a share of the shots. WHO=writer,signing looks for calls of those functions instead
    const [k, m] = (b || "0/1").split("/").map(Number), n = +a, total = Math.round(TL.duration * FPS);
    const at = await page.run(`(() => { const hit = [], who = ${JSON.stringify((process.env.WHO || "person").split(","))}, was = who.map(w => window[w]); let on = 0, i = 0; who.forEach((w, j) => { window[w] = (...q) => { on = 1; return was[j](...q); }; }); for (const s of REEL.scenes) for (const q of s.shots) { if (i++ % ${m} !== ${k}) continue; for (let t = q.a + .02; ; t = Math.min(t + .4, q.b - .02)) { on = 0; REEL.seek(s.start + t); if (on) hit.push(s.start + t); if (t >= q.b - .021) break; } } who.forEach((w, j) => { window[w] = was[j]; }); return hit; })()`);
    const parts = new Set(); for (const t of at) for (const d of [-.4, 0, .4]) for (let j = 0; j < n; j++) { const f = (t + d) * FPS; if (f >= Math.floor(total * j / n) && f < Math.floor(total * (j + 1) / n)) parts.add(j); }
    console.log(process.env.TIMES ? at.filter((t, i) => i && t - at[i - 1] < .41 && (i < 2 || at[i - 1] - at[i - 2] > .41)).map(t => t.toFixed(1)).join(",") : [...parts].sort((x, y) => x - y).join(" ")); // TIMES=1: one moment of each such shot instead
  } else if (mode === "shots") { // every shot as "scene number start end place", for color.py
    console.log(await page.run(`(() => { let at = ""; for (const o of [["", SETS], ["", TAKE]]) for (const k in o[1]) if (typeof o[1][k] === "function") { const f = o[1][k]; o[1][k] = (...q) => { at = at || k; return f(...q); }; } return REEL.scenes.flatMap(s => s.shots.map((q, i) => { at = ""; REEL.seek(s.start + q.a + (q.b - q.a) * .55); return [s.id, i, (s.start + q.a).toFixed(2), (s.start + q.b).toFixed(2), at || "own"].join(" "); })).join("\\n"); })()`));
  } else if (mode === "part") { // a as from-to draws those frames
    const fps = +(c || FPS), total = Math.round(TL.duration * fps), [k, n] = a.split(/[/-]/).map(Number), from = a.includes("-") ? k : Math.floor(total * k / n), to = a.includes("-") ? Math.min(n, total) : Math.floor(total * (k + 1) / n);
    const ff = spawn("ffmpeg", ["-v", "error", "-y", "-f", "image2pipe", "-c:v", "png", "-framerate", String(fps), "-i", "-", "-vf", "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv",
      "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-tune", "film", "-g", String(fps * 2), "-threads", "2", "-maxrate", "40M", "-bufsize", "80M", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", b], { stdio: ["pipe", "inherit", "inherit"] });
    const done = new Promise((ok, no) => ff.on("exit", code => code ? no(new Error("ffmpeg " + code)) : ok()));
    const t0 = Date.now();
    for (let f = from; f < to; f++) { if (!ff.stdin.write(await page.shot((f + .5) / fps))) await new Promise(r => ff.stdin.once("drain", r)); }
    ff.stdin.end(); await done;
    console.log(`part ${a}: ${to - from} frames in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
  }
} finally { await page.close(); }
