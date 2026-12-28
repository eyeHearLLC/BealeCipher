// Handwriting: a pen alphabet made of strokes, the time each stroke takes, the ink it leaves, and the hand that makes it.
// Everything is worked out from the clock, so any frame can be drawn on its own.

// ---- the alphabet. One line is a letter: its width, the points its pen passes through, then the strokes added after the word (dots, bars).
// Units: a small letter is 1 high and stands upright here; the slant comes later. A point that ends in c is a corner. Small letters start
// at (0, .45) and leave at (width, .45), so they join; "hi" letters leave near the top.
const GLY = {}, gl = (ch, w, main, extra, hi) => { GLY[ch] = { w, hi: !!hi, s: [main, ...(extra ? extra.split("|") : [])].map(q => q.trim().split(/\s+/).map(p => [...p.replace("c", "").split(",").map(Number), p.endsWith("c")])) }; };
gl("a", 1.02, "0,.42 .24,.84 .50,.97c .33,1.0 .15,.82 .07,.45 .13,.10 .27,0 .43,.15 .55,.55 .60,1c .60,.35 .66,.08 .77,0 .90,.12 1.02,.45");
gl("b", .84, "0,.45 .24,1.10 .37,1.75 .36,2.15 .27,2.22 .20,2.0 .18,1.5 .18,.35 .26,.04 .40,0 .54,.20 .58,.60 .51,.93 .50,.80 .66,.80 .84,.90", "", 1);
gl("c", .66, "0,.40 .22,.80 .46,.88c .38,1.0 .22,.94 .09,.62 .11,.20 .27,0 .46,.10 .66,.45");
gl("d", 1.02, "0,.42 .24,.84 .50,.97c .33,1.0 .15,.82 .07,.45 .13,.10 .27,0 .43,.15 .55,.60 .62,1.4 .64,2.0c .61,1.2 .60,.35 .66,.08 .77,0 .90,.12 1.02,.45");
gl("e", .62, "0,.40 .22,.52 .40,.76 .37,.97 .23,.95 .11,.65 .11,.25 .26,0 .44,.10 .62,.45");
gl("f", .60, "0,.45 .24,1.10 .37,1.75 .36,2.15 .27,2.22 .20,2.0 .18,1.5 .18,.2 .17,-.7 .23,-1.08 .33,-.90 .31,-.35 .20,.02c .36,.08 .60,.45");
gl("g", 1.0, "0,.42 .24,.84 .50,.97c .33,1.0 .15,.82 .07,.45 .13,.10 .27,0 .43,.15 .55,.55 .60,1c .60,.2 .59,-.65 .50,-1.08 .36,-1.05 .37,-.75 .60,-.25 1.0,.45");
gl("h", 1.10, "0,.45 .24,1.10 .37,1.75 .36,2.15 .27,2.22 .20,2.0 .18,1.5 .18,0c .22,.40 .37,.85 .52,1.0 .64,.88 .66,.60 .66,.30 .72,.07 .83,0 .96,.12 1.10,.45");
gl("i", .62, "0,.45 .20,1c .20,.35 .26,.08 .37,0 .50,.12 .62,.45", ".22,1.50 .235,1.46");
gl("j", .56, "0,.45 .20,1c .20,.2 .19,-.65 .10,-1.08 -.04,-1.05 -.03,-.75 .18,-.25 .56,.45", ".22,1.50 .235,1.46");
gl("k", 1.0, "0,.45 .24,1.10 .37,1.75 .36,2.15 .27,2.22 .20,2.0 .18,1.5 .18,0c .24,.42 .42,.88 .57,.95 .59,.74 .43,.55 .28,.52c .46,.44 .58,.14 .70,0 .84,.10 1.0,.45");
gl("l", .62, "0,.45 .24,1.10 .37,1.75 .36,2.15 .27,2.22 .20,2.0 .18,1.5 .19,.35 .25,.08 .36,0 .49,.12 .62,.45");
gl("m", 1.66, "0,.45 .12,.86 .22,1.0 .30,.88 .31,.60 .31,0c .35,.40 .49,.85 .64,1.0 .75,.88 .77,.60 .77,0c .81,.40 .95,.85 1.10,1.0 1.21,.88 1.23,.60 1.23,.30 1.29,.07 1.40,0 1.53,.12 1.66,.45");
gl("n", 1.20, "0,.45 .12,.86 .22,1.0 .30,.88 .31,.60 .31,0c .35,.40 .49,.85 .64,1.0 .75,.88 .77,.60 .77,.30 .83,.07 .94,0 1.07,.12 1.20,.45");
gl("o", .72, "0,.42 .22,.84 .42,.98 .24,.98 .08,.70 .08,.28 .22,.01 .41,.12 .53,.50 .46,.92 .36,.90 .50,.78 .72,.90", "", 1);
gl("p", .96, "0,.45 .20,1.12c .19,.2 .17,-1.08c .20,-.2 .26,.50 .42,.90 .56,.98 .69,.80 .70,.42 .60,.08 .46,0 .34,.12c .56,.04 .96,.45");
gl("q", 1.0, "0,.42 .24,.84 .50,.97c .33,1.0 .15,.82 .07,.45 .13,.10 .27,0 .43,.15 .55,.55 .60,1c .60,.2 .59,-.70 .64,-1.08 .76,-.90 .72,-.30 1.0,.45");
gl("r", .84, "0,.45 .16,.92 .24,1.13 .28,.98 .42,.93 .46,.80 .44,.35 .49,.08 .60,0 .72,.12 .84,.45");
gl("s", .70, "0,.40 .18,.78 .30,1.12c .33,.86 .47,.55 .46,.18 .30,0 .13,.10c .34,.02 .70,.45");
gl("t", .66, "0,.45 .18,1.0 .25,1.55c .22,1.0 .21,.35 .27,.08 .38,0 .52,.12 .66,.45", "-.02,1.13 .22,1.16 .50,1.21");
gl("u", 1.14, "0,.45 .20,1c .20,.35 .26,.08 .37,0 .52,.14 .66,.55 .72,1c .72,.35 .78,.08 .89,0 1.02,.12 1.14,.45");
gl("v", .86, "0,.45 .12,.88 .20,1.0 .28,.85 .30,.40 .36,.06 .46,0 .60,.25 .66,.70 .60,.98 .56,.86 .68,.80 .86,.90", "", 1);
gl("w", 1.28, "0,.45 .20,1c .20,.35 .26,.08 .37,0 .52,.15 .63,.60 .66,1c .66,.35 .72,.08 .83,0 .98,.22 1.06,.65 1.01,.98 .97,.86 1.09,.80 1.28,.90", "", 1);
gl("x", .86, "0,.45 .12,.88 .20,1.0 .30,.86 .40,.50 .50,.12 .60,0 .73,.12 .86,.45", ".64,.98 .40,.50 .14,.02");
gl("y", 1.16, "0,.45 .12,.88 .20,1.0 .27,.85 .28,.35 .34,.08 .45,0 .59,.15 .71,.55 .76,1c .76,.2 .75,-.65 .66,-1.08 .52,-1.05 .53,-.75 .76,-.25 1.16,.45");
gl("z", .78, "0,.45 .12,.88 .24,1.0 .39,.85 .38,.58 .18,.10c .32,.12 .42,-.20 .38,-.80 .25,-1.08 .15,-.92 .30,-.45 .78,.45");
const CAPS = "ABCDFHIJLMNPSTVWY";
gl("A", 1.35, "-.10,.30 .02,.06 .22,.12 .52,.95 .92,2.18c .90,1.2 .94,.30 1.02,.04 1.16,.08 1.32,.40", ".34,.84 .62,.92 1.12,.86");
gl("B", 1.32, "-.04,1.62 .08,1.98 .34,2.22 .72,2.26 1.02,2.04 1.02,1.60 .78,1.26 .52,1.18 .82,1.16 1.14,.92 1.16,.44 .92,.08 .58,0 .30,.10 .20,.30", ".56,2.08 .52,1.30 .46,.50 .32,.06 .12,.02 -.02,.22");
gl("C", 1.20, "1.02,1.70 .96,2.12 .72,2.24 .40,1.95 .18,1.35 .16,.65 .34,.10 .66,0 .96,.18 1.20,.45");
gl("D", 1.42, ".50,2.08 .47,1.20 .38,.35 .20,.04 .06,.18 .22,.26 .54,.06 .90,.06 1.20,.50 1.24,1.30 .98,2.00 .54,2.26 .14,2.08 .00,1.72");
gl("F", 1.12, "-.10,1.74 .02,2.04 .24,2.16 .60,2.06 .94,2.04 1.22,2.26", ".62,1.98 .60,1.30 .52,.45 .34,.04 .12,.04 .00,.26|.30,1.12 .60,1.16 .92,1.22");
gl("H", 1.50, "-.06,1.72 .08,2.06 .28,2.14 .38,1.80 .36,.90 .30,.28 .16,.02 .00,.14", "1.20,2.22 1.06,1.80 1.02,.90 1.04,.25 1.14,.02 1.30,.10 1.48,.42|.36,1.10 .70,1.16 1.04,1.12");
gl("I", .90, ".02,1.60 .14,2.02 .40,2.22 .66,2.12 .62,1.60 .56,.70 .42,.10 .18,.02 .02,.26");
gl("J", 1.02, ".04,1.60 .16,2.02 .42,2.22 .68,2.10 .66,1.40 .64,.20 .60,-.62 .44,-1.06 .24,-.96 .30,-.55 .62,.02 1.02,.45");
gl("L", 1.22, ".10,1.50 .30,1.62 .60,1.90 .68,2.18 .54,2.26 .42,2.00 .42,1.20 .36,.45 .20,.06 .04,.12 .14,.28 .46,.14 .80,0 1.04,.10 1.22,.40");
gl("M", 1.86, "-.08,.26 .06,.04 .22,.20 .40,1.20 .50,2.16c .62,1.10 .74,.02c .92,.70 1.10,1.50 1.28,2.18c 1.28,1.10 1.32,.30 1.42,.02 1.60,.08 1.84,.42");
gl("N", 1.48, "-.08,.26 .06,.04 .22,.20 .38,1.20 .46,2.16c .62,1.30 .86,.02c .98,.80 1.08,1.70 1.26,2.18 1.42,2.10");
gl("P", 1.20, "-.04,1.62 .08,1.98 .34,2.22 .72,2.26 1.04,2.02 1.04,1.50 .80,1.14 .50,1.08", ".56,2.08 .52,1.30 .46,.50 .32,.06 .12,.02 -.02,.22");
gl("S", 1.12, "-.02,.10 .30,.52 .64,1.40 .78,2.00 .66,2.26 .48,2.06 .54,1.60 .76,1.10 .80,.50 .60,.06 .30,0 .10,.24");
gl("T", 1.12, "-.12,1.70 -.02,2.02 .22,2.16 .58,2.06 .92,2.04 1.22,2.28", ".62,1.98 .60,1.30 .52,.45 .34,.04 .12,.04 .00,.28 .12,.36");
gl("V", 1.12, "-.06,1.70 .06,2.06 .26,2.14 .38,1.80 .44,.90 .48,0c .66,.70 .90,1.60 1.12,2.14 1.28,2.10");
gl("W", 1.72, "-.06,1.70 .06,2.06 .26,2.14 .36,1.80 .40,.90 .44,0c .64,.70 .86,1.50 .96,2.00c .98,1.00 1.02,0c 1.24,.70 1.48,1.60 1.68,2.14 1.84,2.08");
gl("Y", 1.34, "-.06,1.70 .06,2.06 .26,2.14 .36,1.85 .34,1.40 .46,1.10 .68,1.24 .88,1.70 .98,2.16c .92,1.10 .86,.10 .78,-.70 .60,-1.06 .42,-.92 .54,-.46 .92,.02 1.32,.45");
gl("0", .92, ".46,1.50 .20,1.25 .10,.70 .20,.14 .42,0 .66,.30 .74,.86 .64,1.34 .44,1.50"); gl("1", .62, ".10,1.14 .38,1.50c .36,.70 .34,0"); gl("2", .94, ".12,1.14 .24,1.42 .50,1.48 .66,1.20 .54,.74 .28,.28 .06,0c .28,.10 .54,-.02 .80,.14");
gl("3", .88, ".14,1.28 .36,1.50 .60,1.32 .54,.96 .28,.80c .56,.76 .68,.42 .52,.06 .24,0 .06,.22"); gl("4", .94, ".44,1.50 .28,1.00 .06,.50c .40,.46 .82,.52", ".62,1.04 .56,.50 .52,-.16"); gl("5", .90, ".30,1.44 .22,.88c .46,.98 .68,.72 .62,.22 .36,0 .10,.16", ".30,1.44 .52,1.40 .80,1.50");
gl("6", .86, ".64,1.46 .34,1.16 .14,.66 .14,.20 .36,0 .60,.18 .62,.54 .42,.74 .18,.50"); gl("7", .84, ".08,1.30 .26,1.46 .74,1.42c .52,.80 .34,0"); gl("8", .90, ".62,1.26 .42,1.50 .20,1.30 .28,.96 .56,.66 .64,.30 .42,0 .16,.20 .22,.58 .52,.92 .64,1.24"); gl("9", .86, ".64,1.20 .42,1.48 .16,1.20 .20,.84 .42,.72 .60,1.00 .66,1.32c .60,.70 .42,0");
gl(",", .34, ".12,.10 .17,.00 .06,-.28"); gl(".", .34, ".10,.05 .13,.01"); gl(":", .34, ".12,.72 .15,.68", ".10,.05 .13,.01"); gl("'", .24, ".14,2.10 .10,1.80"); gl("-", .60, ".08,.50 .48,.54");
const DIGIT = /[0-9]/, SMALL = /[a-z]/;

// ---- from words to strokes: small letters run together, and the dots and bars follow once the word is down
const jog = (n, k) => { const h = Math.sin(n * 12.9898 + k * 78.233) * 43758.5453; return h - Math.floor(h) - .5; };
function strokesOf(line, seed) {
  const out = []; let x = 0, word = 0;
  for (const w of line.split(" ")) {
    let run = null, late = [], hi = false; const close = () => { if (run) out.push({ p: run, word }); run = null; };
    [...w].forEach((ch, i) => { const g = GLY[ch]; if (!g) throw new Error("the pen has no " + ch); const id = seed * 97 + out.length * 7 + i, dy = .07 * jog(id, 1), k = 1 + .07 * jog(id, 2), at = q => q.map(([a, b, c]) => [x + a * k, b * k + dy, c]), small = SMALL.test(ch), body = at(g.s[0]);
      if (small && run) run.push(...body.slice(1)); else { close(); if (small && i) body.splice(0, 1, [body[0][0] - .06, body[0][1] - .16, false]); if (small) run = body; else { out.push({ p: body, word }); } }
      const more = g.s.slice(1).map(at); if (small) late.push(...more); else more.forEach(p => out.push({ p, word })); if (!small) run = null; hi = g.hi; x += g.w * k + (small ? 0 : DIGIT.test(ch) ? .10 : CAPS.includes(ch) ? .02 : .06); });
    close(); late.forEach(p => out.push({ p, word })); x += .85; word++;
  }
  return { out, w: x - .85, words: word };
}
// a smooth line through the points, broken at the corners, sampled every d
function through(p, d) {
  const out = []; let a = 0;
  while (a < p.length - 1) { let b = a + 1; while (b < p.length - 1 && !p[b][2]) b++; const q = p.slice(a, b + 1), e = (i, j) => [2 * q[i][0] - q[j][0], 2 * q[i][1] - q[j][1]], Q = [e(0, 1), ...q, e(q.length - 1, q.length - 2)];
    for (let i = 1; i < Q.length - 2; i++) { const [A, B, C, D] = [Q[i - 1], Q[i], Q[i + 1], Q[i + 2]], k = (u, v) => Math.max(1e-4, Math.hypot(u[0] - v[0], u[1] - v[1]) ** .5), t1 = k(A, B), t2 = t1 + k(B, C), t3 = t2 + k(C, D), n = Math.max(1, Math.ceil(Math.hypot(C[0] - B[0], C[1] - B[1]) * 1.08 / d)); for (let s = i === 1 && a === 0 ? 0 : 1; s <= n; s++) { const t = t1 + (t2 - t1) * s / n, m = (u, v, ta, tb) => [0, 1].map(j => ((tb - t) * u[j] + (t - ta) * v[j]) / (tb - ta)), A1 = m(A, B, 0, t1), A2 = m(B, C, t1, t2), A3 = m(C, D, t2, t3); out.push(m(m(A1, A2, 0, t2), m(A2, A3, t1, t3), t1, t2)); } }
    a = b; }
  return out;
}
// ---- a piece of writing: where the pen is at every moment, how wide its line is, and where it leaves the page.
// lines: the words, or { s, x, y } for a word with a place of its own. x, y: the start of the first line, in page units (the page is 1 wide). size: the height of a small letter. lead: from line to line.
// speed: small-letter heights a second. dip: letters between two dips in the ink. pause: seconds before each word (to look something up)
function writing(lines, o = {}) {
  const sz = o.size || .016, sl = o.slant ?? .52, v0 = o.speed || 16, X = [], Y = [], W = [], S = [], A = [], WET = [], L = [], gaps = []; let t = 0, ink = 0, sid = 0, last = null;
  lines.forEach((line, li) => { const own = typeof line === "object", { out } = strokesOf(own ? line.s : line, li + 1), ox = own ? line.x : o.x ?? -.40, oy = own ? line.y : (o.y ?? .5) - li * (o.lead || sz * 3.6); let word = -1;
    for (const st of out) { const p = through(st.p, .045).map(([x, y]) => [x + y * sl, y]), n = p.length, wd = new Float32Array(n), sp = new Float32Array(n), dn = Math.hypot(sl, 1);
      for (let i = 0; i < n; i++) { const a = p[Math.max(0, i - 1)], b = p[Math.min(n - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1, down = Math.max(0, -(dx * sl + dy) / l / dn), a2 = p[Math.max(0, i - 3)], b2 = p[Math.min(n - 1, i + 3)], u = [p[i][0] - a2[0], p[i][1] - a2[1]], v = [b2[0] - p[i][0], b2[1] - p[i][1]], bend_ = Math.abs(Math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])); wd[i] = down ** 1.7; sp[i] = 1 / (1 + 1.5 * bend_) * lerp(.55, 1, smooth(Math.min(i, n - 1 - i) / 7)); }
      const soft = (a, r) => a.map((_, i) => { let s = 0, w = 0; for (let j = Math.max(0, i - r); j <= Math.min(n - 1, i + r); j++) { const k = r + 1 - Math.abs(i - j); s += a[j] * k; w += k; } return s / w; }), wide = soft(wd, 5), fast = soft(sp, 4), at = [ox + p[0][0] * sz, oy + p[0][1] * sz];
      if (last) { const far = Math.hypot(at[0] - last[0], at[1] - last[1]) / sz, fresh = st.word !== word, wet = o.dip && fresh && ink > o.dip, d = wet ? o.dipFor || 1.7 : fresh ? (far > 8 ? .50 : .14) + .012 * far + (o.pause || 0) : .055 + .030 * Math.min(far, 4); gaps.push({ t0: t, t1: t + d, a: last, b: at, dip: !!wet, look: fresh && !wet && o.pause ? 1 : 0, i: X.length, far }); t += d; if (wet) ink = 0; }
      word = st.word; for (let i = 0; i < n; i++) { if (i) { const ds = Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]); t += ds / (v0 * fast[i]); ink += ds * .4; } X.push(ox + p[i][0] * sz); Y.push(oy + p[i][1] * sz); W.push(sz * ((o.hair ?? .045) + (o.shade ?? .115) * wide[i] + (n < 14 ? .09 : 0)) * lerp(.7, 1, smooth(Math.min(i, n - 1 - i) / 3))); S.push(sid); L.push(li); A.push(t); WET.push(o.dip ? clamp(ink / o.dip) : .3); }
      last = [X[X.length - 1], Y[Y.length - 1]]; sid++; }
  });
  const k = o.time ? o.time / t : 1; if (k !== 1) { for (let i = 0; i < A.length; i++) A[i] *= k; gaps.forEach(g => { g.t0 *= k; g.t1 *= k; }); }
  const q = { X, Y, W, S, A, WET, L, gaps, n: X.length, end: t * k, size: sz };
  q.count = t => { let a = 0, b = q.n; while (a < b) { const m = a + b >> 1; A[m] <= t ? a = m + 1 : b = m; } return a; };   // how many points are down by then
  q.at = t => { const n = q.count(t); if (n >= q.n) return { x: X[q.n - 1], y: Y[q.n - 1], up: Math.min(1, (t - q.end) * 3), n, dip: 0 }; if (!n) return { x: X[0], y: Y[0], up: Math.min(1, (A[0] - t) * 4), n, dip: 0 }; const f = clamp((t - A[n - 1]) / (A[n] - A[n - 1] || 1)); if (S[n] === S[n - 1]) return { x: lerp(X[n - 1], X[n], f), y: lerp(Y[n - 1], Y[n], f), up: 0, n, dip: 0 };
    const g = gaps.find(g => g.i === n), e = smooth(f); return { x: lerp(g.a[0], g.b[0], e), y: lerp(g.a[1], g.b[1], e), up: Math.sin(Math.PI * f) ** .7 * clamp(.16 + g.far * .05, 0, .8), n, dip: g.dip ? f : 0, look: g.look ? Math.sin(Math.PI * f) : 0 }; };
  q.ease = (t, r = .16) => { const s = [-1, -.5, 0, .5, 1].map(k => q.at(t + k * r)); return { x: s.reduce((a, p) => a + p.x, 0) / 5, y: s.reduce((a, p) => a + p.y, 0) / 5, up: s.reduce((a, p) => a + p.up, 0) / 5 }; };  // where the hand is while the fingers make the letters
  return q;
}
// ---- the ink on a sheet seen from across a table: drawn onto the page itself, point by point
const INKS = [[30, 22, 34], [86, 66, 58]];
function inked(key, ink, o = {}) { // a sheet and how much of it is written at time t
  const s = once(P, "ink_" + key, () => { const w = o.w || 1280, h = Math.round(w * (o.asp || PASP)), base = F.canvas(w, h, x => { x.drawImage(paperBase(o.seed || 77, o.tone || [238, 226, 196]), 0, 0, w, h); if (o.under) o.under(x, w, h); }), c = F.canvas(w, h, x => x.drawImage(base, 0, 0)); return { base, c, x: c.getContext("2d"), t: F.texture(c), n: 0, w, h }; });
  return t => { const n = ink.count(t), { x, w, h } = s, asp = h / w; if (n === s.n) return s.t; if (n < s.n) { x.drawImage(s.base, 0, 0); s.n = 0; } x.lineCap = "round"; const px = i => [(ink.X[i] + .5) * w, (.5 - ink.Y[i] / asp) * h];
    for (let i = Math.max(1, s.n); i < n; i++) { if (ink.S[i] !== ink.S[i - 1]) continue; const k = ink.WET[i] ** 2 * .8, [a, b] = INKS, p = px(i - 1), q = px(i); x.strokeStyle = o.lead ? "rgba(62,60,62,.8)" : `rgb(${a.map((v, j) => Math.round(lerp(v, b[j], k)))})`; x.lineWidth = Math.max(o.least || 1.5, ink.W[i] * w); x.beginPath(); x.moveTo(...p); x.lineTo(...q); x.stroke(); }
    s.n = n; F.retex(s.t, s.c); return s.t; };
}
// the ink seen close to: a ribbon as wide as the stroke, lying on the paper. lay(x, y, up) gives the place of a point of the page
function ribbon(key, ink, lay, up) {
  const m = once(M, "rib_" + key, () => { const p = [], n = [], u = [], ix = [], to = new Int32Array(ink.n + 1); let c = 0; const add = (x, y, h) => { p.push(...lay(x, y, h)); n.push(0, 1, 0); u.push(.5, .5); return c++; };
    for (let i = 0; i < ink.n; i++) { to[i] = ix.length; const first = !i || ink.S[i] !== ink.S[i - 1], last = i === ink.n - 1 || ink.S[i] !== ink.S[i + 1], a = first ? i : i - 1, b = last ? i : i + 1; let dx = ink.X[b] - ink.X[a], dy = ink.Y[b] - ink.Y[a]; const l = Math.hypot(dx, dy) || 1, r = ink.W[i] * .5, nx = -dy / l * r, ny = dx / l * r; dx *= r / l; dy *= r / l;
      const e = 1e-6 * i; if (first || last) { const s = first ? -1 : 1, k = 8, o0 = add(ink.X[i], ink.Y[i], up + e); let prev = add(ink.X[i] + nx, ink.Y[i] + ny, up + e); for (let j = 1; j <= k; j++) { const a_ = Math.PI * j / k, q = add(ink.X[i] + nx * Math.cos(a_) + s * dx * Math.sin(a_), ink.Y[i] + ny * Math.cos(a_) + s * dy * Math.sin(a_), up + e); ix.push(o0, prev, q); prev = q; } }
      const L_ = add(ink.X[i] + nx, ink.Y[i] + ny, up + e), R_ = add(ink.X[i] - nx, ink.Y[i] - ny, up + e); if (!first) ix.push(m0, m0 + 1, R_, m0, R_, L_); m0 = L_; } to[ink.n] = ix.length; const g = F.mesh(p, n, u, ix); return { g, to }; });
  return k => ({ vao: m.g.vao, bs: m.g.bs, n: m.to[Math.min(ink.n, Math.max(0, k))] });   // the first k points of it
}
let m0 = 0;

// ---- the hand on the pen. In the hand's own directions (toward the fingertips, toward the thumb, out of the palm) the pen goes through PEN.g and
// points along PEN.q to its nib; the thumb, the first and the second finger are bent until they touch it.
const PEN = { g: [.0884, .0293, .0706], q: vnorm([.400, -.158, .903]), r: .0030 };
function chain(b, n, p, k3 = .55) { // a finger from its knuckle b to the point p: [joints], bent in one plane, the last joint following the middle one
  const yaw = Math.atan2(p[1] - b[1], p[0] - b[0]), D = Math.hypot(p[0] - b[0], p[1] - b[1]) * (p[0] < b[0] ? -1 : 1), H = p[2] - b[2], R = Math.min(Math.hypot(D, H), n[0] + n[1] + n[2] - 1e-4), run = f => { const a = f, c = f * (1 + k3), x = n[0] + n[1] * Math.cos(a) + n[2] * Math.cos(c), y = n[1] * Math.sin(a) + n[2] * Math.sin(c); return [Math.hypot(x, y), Math.atan2(y, x)]; }; let lo = 0, hi = 2.1; for (let i = 0; i < 26; i++) { const m = (lo + hi) / 2; run(m)[0] > R ? lo = m : hi = m; }
  const f = (lo + hi) / 2, a0 = Math.atan2(H, D) - run(f)[1], A = [a0, a0 + f, a0 + f * (1 + k3)], J = [b], U = []; A.forEach((a, i) => { const q = J[i], c = Math.cos(a) * n[i]; J.push([q[0] + c * Math.cos(yaw) * (p[0] < b[0] ? -1 : 1) * (p[0] < b[0] ? -1 : 1), q[1] + c * Math.sin(yaw) * (p[0] < b[0] ? -1 : 1), q[2] + Math.sin(a) * n[i]]); U.push([-Math.sin(a) * Math.cos(yaw), -Math.sin(a) * Math.sin(yaw), Math.cos(a)]); }); return { J, U };
}
const curled = (i, a) => { const [l, f, n] = FING[i], b = [l - .004, f, 0], J = [b], U = []; let s = 0; a.forEach((d, j) => { s += d * rad; const q = J[j]; J.push([q[0] + Math.cos(s) * n[j], q[1], q[2] + Math.sin(s) * n[j]]); U.push([-Math.sin(s), 0, Math.cos(s)]); }); return { J, U }; };
function holdPen(M_, B, S, g = PEN.g, q = PEN.q, rest = [[50, 78, 34], [56, 86, 40]]) { // bends the fingers of a posed hand around a pen
  const s = S === "R" ? 1 : -1, H = handFrame(B, s), hm = M_["hand" + S], dir = v => vsub(H.at(v), H.a), set = (name, a, b, f, a2, b2, f2) => { M_[name + S] = affmul(hm, boneMat([H.at(a), H.at(b), dir(f)], [H.at(a2), H.at(b2), dir(f2)], true)); };
  const off = (v, k) => vnorm(vsub(v, vmul(q, vdot(v, q) * (k ?? 1)))), nI = off([.80, -.12, -.58]), nT = off([-.25, 1, .10]), nM = off([-.30, -.90, .35]), tip = (n, r, along) => vadd(vadd(g, vmul(q, along)), vmul(n, PEN.r + r));
  const want = [tip(nI, .0074, .006), tip(nM, .0076, .012)]; want.forEach((p, i) => { const [l, f, n] = FING[i], c = chain([l - .004, f, 0], n, p, i ? .45 : .30); let x = l - .004; n.forEach((len, j) => { set(`f${i}${j}`, [x, f, 0], [x + len, f, 0], [0, 0, 1], c.J[j], c.J[j + 1], c.U[j]); x += len; }); });
  rest.forEach((a, k) => { const i = k + 2, [l, f, n] = FING[i], c = curled(i, a); let x = l - .004; n.forEach((len, j) => { set(`f${i}${j}`, [x, f, 0], [x + len, f, 0], [0, 0, 1], c.J[j], c.J[j + 1], c.U[j]); x += len; }); });
  const T0 = THUMB[0], T2 = THUMB[2], T3 = THUMB[3], L1 = vlen(vsub(T2, T0)), L2 = vlen(vsub(T3, T2)), p = tip(nT, .0070, -.004), ip = ik2(T0, p, L1, L2, [.15, 1, -.35]); set("t0", T0, T2, [0, 0, 1], T0, ip, vmul(nT, -1)); set("t1", T2, T3, [0, 0, 1], ip, vadd(ip, vmul(vnorm(vsub(p, ip)), L2)), vmul(nT, -1));
}
// puts the right hand where its pen's nib is at N with the pen leaning along lean (from the nib up): hand H_ given by its two directions
const penHand = (B, s, hd, palm) => { const S = s > 0 ? "R" : "L", l = vnorm(vsub(side(B.ha, s), side(B.el, s))), M0 = boneMat([side(B.ha, s), vadd(side(B.ha, s), vmul(l, .1)), FWD], [[0, 0, 0], vmul(vnorm(hd), .1), palm], true), H = handFrame(B, s); return { S, M0, H, out: v => apply(M0, H.at(v)), dir: v => vsub(apply(M0, H.at(v)), apply(M0, H.a)) }; };

// ---- the quills. A goose feather cut to a pen: the nib is at the origin and the feather goes up y
const quillPen = () => made("quillpen", k => { const L = .262, bow = u => .034 * u * u, C = y => [bow(y / L), y, 0];
  k.skin(18, 14, (u, v) => { v = clamp(v, 0, 1); const y = .0175 * v, r = lerp(.00040, .0026, v ** 1.2), a = (u - .5) * Math.PI * lerp(.6, 2, smooth((v - .55) / .45)); return [(Math.cos(a) - .35 * (1 - v)) * r, y, Math.sin(a) * r]; }, (u, v) => v < .55 ? [.030, .022, .028] : [.62, .52, .36], .5);
  k.sweep(curve(30, u => C(lerp(.0165, L, u))), curve(30, u => u < .06 ? lerp(.0026, .0031, u / .06) : u < .5 ? .0031 - .0008 * (u - .06) / .44 : lerp(.0023, .0005, (u - .5) / .5)), u => u < .46 ? [.70, .60, .42] : [.80, .76, .66], .5, 14);
  for (const s of [-1, 1]) { const wide = s > 0 ? .0185 : .0110, y0 = s > 0 ? .134 : .142, cuts = s > 0 ? [.22, .47, .71] : [.34, .63]; k.skin(200, 10, (u, v) => { u = clamp(u, 0, 1); const e = smooth(u * 5) ** .7 * smooth((1 - u) * 3) ** .6, y = lerp(y0, L + .004, u), cut = cuts.reduce((a, q) => a + Math.max(0, 1 - Math.abs(u - q) / .010), 0), w = wide * e * (1 - .55 * cut * v), c = C(Math.min(L, y)); return [c[0] + s * w * v, y + v * .020 * e, .0045 * Math.sin(v * 2.0) * e + .0006 * Math.sin(u * 9 + v * 3)]; }, (u, v) => { const n = .92 + .06 * Math.sin(u * 420 - v * 26) + .10 * N3(u * 18, v * 3, 5 + s); return [.74 * n, .71 * n, .64 * n]; }, .02); }
});
const pencil = () => made("pencil", k => { k.turn(aff([0, 0, 0]), [[0, 0, 0], [.0007, .002, 0]], [.05, .05, .055], .4, 12); k.turn(aff([0, 0, 0]), [[.0007, .002, 0], [.0034, .016, 1]], [.72, .54, .34], .1, 12); k.turn(aff([0, 0, 0]), [[.0034, .016, 1], [.0036, .150, 1]], [.62, .36, .05], .8, 6); k.turn(aff([0, 0, 0]), [[.0037, .150, 1], [.0038, .160, 1]], [.52, .50, .44], .9, 14); k.turn(aff([0, 0, 0]), [[.0034, .160, 0], [.0034, .168, 1], [0, .169, 1]], [.55, .22, .20], .1, 14); });

// ---- a writing hand seen close to, with its cuff and sleeve, in meters
const penArm = wear => once(M, "penarm_" + wear, () => { const o = WEAR[wear], q = Object.assign({}, FACE, o.face), B = q.fem ? BINDF : BIND, C = Object.assign({ c: TONE.brown, s: TONE.cream, k: TONE.skin }, o.col), el = B.el, ha = B.ha, ax = vnorm(vsub(ha, el)), L = vlen(vsub(ha, el)), T_ = (x, y, z) => vdot(vsub([x, y, z], el), ax) / L, cap = SD.cap, lo = [-.09, .86, .20], hi = [.13, 1.24, .52], round = (x, y, z) => { const d = vsub([x, y, z], el), f = vnorm(vsub(FWD, vmul(ax, ax[0]))), g = vcross(ax, f); return Math.atan2(vdot(d, g), vdot(d, f)); };
  const hand_ = handOf(Object.assign({}, o, { col: C, rolled: 0 }), q, B, [1, "R"]); hand_.h = .00125; hand_.fine = 1; const H = handFrame(B, 1); hand_.bump = (x, y, z) => { const d = vsub([x, y, z], H.a), l = vdot(d, H.l), f = vdot(d, H.f), u = vdot(d, H.u), back = smooth((-.001 - u) / .004), ten = FING.reduce((a, [, g]) => a + gauss(f - g * lerp(.62, 1, clamp(l / .092)), .0028), 0) * smooth((l - .030) / .030) * smooth((.092 - l) / .018), kn = FING.reduce((a, [q, g, n]) => a + [n[0], n[0] + n[1]].reduce((b, m, j) => b + gauss(l - (q - .004 + m), .0040) * Math.sin((l - q - m) * 2600) * gauss(f - g, .006) * (j ? .6 : 1), 0), 0); return back * (.0006 * ten + .00028 * kn) + .00012 * N3(x * 210, y * 210, z * 210); }; const gap = v => (x, y, z) => { const d = vsub([x, y, z], H.a); return Math.max(Math.abs(vdot(d, H.f) - v) - .0011, .1005 - vdot(d, H.l) + 8 * Math.abs(vdot(d, H.u)) * Math.abs(vdot(d, H.u)), Math.abs(vdot(d, H.u)) - .020); }; for (const v of [.0187, -.0002, -.0183]) hand_.parts.push({ f: gap(v), bone: "handR", k: .0006, sub: 1 });
  const cuff = { parts: [{ f: cap(vmix(el, ha, .80), vmix(el, ha, .955), .0300, .0302), bone: "faR", k: 0 }], h: .0016, lo, hi, smooth: 0, col: C.s, cut: (x, y, z) => (T_(x, y, z) - .972 - .006 * Math.sin(round(x, y, z) * 3)) * L, bump: (x, y, z) => .0009 * Math.sin(round(x, y, z) * 9 + 3 * Math.sin(T_(x, y, z) * 40)) * smooth((T_(x, y, z) - .86) / .06) };
  const sleeve = { parts: [{ f: cap(el, vmix(el, ha, .90), .0500, .0385), bone: "faR", k: 0 }, { f: cap(vmix(el, ha, .80), vmix(el, ha, .90), .0400, .0405), bone: "faR", k: .004 }], h: .0030, lo, hi, col: C.c, cut: (x, y, z) => (T_(x, y, z) - .893) * L, bump: (x, y, z) => { const t = T_(x, y, z), a = round(x, y, z); return .0030 * Math.sin(t * 46 + 2.2 * Math.sin(a + t * 9)) * smooth((.80 - t) / .12) - .0010 * smooth(1 - Math.abs(t - .795) / .012); } };
  const buttons = { parts: [.835, .872].map(t => { const c = vmix(el, ha, t), f = vnorm(vsub(FWD, vmul(ax, ax[0]))), g = vcross(ax, f), n = vnorm(vadd(vmul(f, -.45), vmul(g, .9))); return { f: SD.ell(vadd(c, vmul(n, .0415)), [.0052, .0052, .0052]), bone: "faR", k: 0 }; }), h: .0012, lo, hi, col: C.c.map(v => v * .5) };
  const b = sculpt([hand_, cuff, sleeve, buttons]), hb = b.names.indexOf("handR"), dig = b.names.map(q => /^f\d[0-2]R$/.test(q) ? +q[1] : -1); // the skin between two fingers belongs to the palm, so it does not tear when they part
  for (let i = 0; i * 4 < b.W.length; i++) { const d = vsub([b.P[i * 3], b.P[i * 3 + 1], b.P[i * 3 + 2]], H.a), l = vdot(d, H.l), f = vdot(d, H.f), own_ = f > .0187 ? 0 : f > -.0002 ? 1 : f > -.0183 ? 2 : 3; if (l > .080) for (let k = i * 4; k < i * 4 + 4; k++) if (dig[b.B[k]] >= 0 && dig[b.B[k]] !== own_) b.B[k] = b.names.indexOf(`f${own_}${b.names[b.B[k]][2]}R`); const m = Math.max(...[.0187, -.0002, -.0183].map(v => smooth((.0052 - Math.abs(f - v)) / .0030))) * smooth((.1065 - l) / .0050) * smooth((l - .070) / .012); if (m <= 0) continue; let own = 0, at = -1; for (let k = i * 4; k < i * 4 + 4; k++) if (dig[b.B[k]] >= 0) { own += b.W[k] * m; b.W[k] *= 1 - m; if (at < 0 || b.W[k] < b.W[at]) at = k; } else if (b.B[k] === hb) at = k; if (at < 0 || !own) continue; if (b.B[at] === hb) b.W[at] += own; else { b.B[at] = hb; b.W[at] = own; } const t = b.W[i * 4] + b.W[i * 4 + 1] + b.W[i * 4 + 2] + b.W[i * 4 + 3]; for (let k = i * 4; k < i * 4 + 4; k++) b.W[k] /= t; }
  return b; });
// a nail is a thin plate of its own, laid on the back of the last joint; i: the finger, or 9 for the thumb
const nailPlate = (wear, i) => made(`nail_${wear}_${i}`, k => { const H = handFrame(bindOf(wear), 1), tone = (Object.assign({ k: TONE.skin }, WEAR[wear].col)).k, th = i === 9, [l, f, n, r0] = th ? [0, 0, [0], 0] : FING[i], fan = (.0280 - f) * -.035 + .001, x = l - .004 + n.reduce((a, b) => a + b, 0), A = th ? THUMB[2] : [x - .02, f + fan * .8, 0], E = th ? THUMB[3] : [x, f + fan * 1.2, 0], r = th ? .0080 : r0 * .76, ax = vnorm(vsub(E, A)), bk = vnorm(vsub([0, 0, -1], vmul(ax, -ax[2]))), sd = vcross(ax, bk), L0 = -r * 1.25, L1 = r * .62;
  k.skin(20, 18, (u, v) => { u = clamp(u, 0, 1); v = clamp(v, 0, 1); const s = lerp(L0, L1, v), end = Math.sqrt(Math.max(.02, 1 - (2 * Math.max(0, .26 - v) / .52) ** 2)), tip = Math.sqrt(Math.max(.05, 1 - (Math.max(0, v - .80) / .22) ** 2 * .8)), a = (u - .5) * 2 * .92 * end * tip, edge = smooth(Math.min(u, 1 - u) / .10) * smooth(v / .10), R = (s > 0 ? Math.sqrt(Math.max(0, r * r - s * s * .72)) : r + -s * (th ? .10 : .03)) + lerp(-.0004, .00042, edge); return H.at(vadd(E, vadd(vmul(ax, s), vadd(vmul(bk, Math.cos(a) * R), vmul(sd, Math.sin(a) * R))))); }, (u, v) => { const moon = gauss(Math.hypot((u - .5) * 1.1, v - .04), .11) * .5, free = smooth((v - .86) / .05), w = clamp(.10 + moon + free * .8); return [lerp(tone[0] * 1.10, .74, w * .55), lerp(tone[1] * 1.08, .62, w * .55), lerp(tone[2] * 1.16, .50, w * .55)]; }, .55); });
// frame: puts meters into the scene: x the way the writer faces, y up, z to the writer's right, with the nib of the pen at its origin
const HOLD = { hd: [.825, .303, -.476], palm: [-.549, .630, -.550], elbow: [-.235, -.012, .150] }; // the way the hand points, the way its thumb side looks, and where the elbow lies from the wrist
function writingHand(name, wear, frame, o = {}) { // slip: how far the nib is from where a still hand would hold it, in the frame's own directions
  const B = bindOf(wear), R = penHand(B, 1, o.hd || HOLD.hd, o.palm || HOLD.palm), slip = o.slip || [0, 0, 0], len = o.len ?? .0432, q0 = vnorm(R.dir(PEN.q)), rest = vmul(q0, -len), G = vadd(vsub([0, 0, 0], vmul(slip, .55)), rest), q = vnorm(vmul(G, -1)); // G: where the fingers hold the pen
  const ha = vsub(G, R.out(PEN.g)), S = "R", l = vnorm(vsub(side(B.ha, 1), side(B.el, 1))), M_ = { handR: boneMat([side(B.ha, 1), vadd(side(B.ha, 1), vmul(l, .1)), FWD], [ha, vadd(ha, vmul(vnorm(o.hd || HOLD.hd), .1)), o.palm || HOLD.palm], true) }, el = vadd(ha, vmul(vnorm(o.elbow || HOLD.elbow), vlen(vsub(B.ha, B.el))));
  M_.faR = boneMat([side(B.el, 1), side(B.ha, 1), FWD], [el, ha, o.palm || HOLD.palm]); const inv = v => { const m = M_.handR, H = R.H, at = apply(m, H.a), d = vsub(v, at), ds = k => vsub(apply(m, vadd(H.a, H[k])), at); return [vdot(d, ds("l")), vdot(d, ds("f")), vdot(d, ds("u"))]; }, g = inv(G), n = inv([0, 0, 0]);
  holdPen(M_, B, S, g, vnorm(vsub(n, g)), o.rest); drawMan(moved(`penarm_${name}`, penArm(wear), M_), frame, o.c || [1, 1, 1, 1], [0, .1, 1, 0], false); for (const [i, b] of [[0, "f02R"], [1, "f12R"], [2, "f22R"], [3, "f32R"], [9, "t1R"]]) if (M_[b]) drawKit(nailPlate(wear, i), affmul(frame, M_[b]), o.c || [1, 1, 1, 1], [0, .3, 1, 0]); const lean = vmul(q, -1); drawKit(o.pencil ? pencil() : quillPen(), affmul(frame, between([0, 0, 0], lean, o.turn || [0, -.3, 1])), o.qc || [1, 1, 1, 1], [0, .35, 1, 0]); return { M_, G, lean };
}

// ---- signing a page seen close to. m: the page's place, S: its width in the scene, wide: the same width in meters
function signing(name, t, ink, m, S, wide, o = {}) {
  const lay = (x, y, up) => on(m, x, y, up), rib = ribbon(name, ink, lay, .0016), a = ink.at(t), e = ink.ease(t, .11), k = S / wide, X = vnorm(vsub(apply(m, [1, 0, 0]), apply(m, [0, 0, 0]))), Y = vnorm(vsub(apply(m, [0, 1, 0]), apply(m, [0, 0, 0]))), U = vcross(X, Y), ink_ = [.030, .020, .034, 1], away = o.away || 0;
  F.put(rib(a.n), F.white, aff([0, 0, 0]), ink_, [0, 1.5, 1, 0], undefined, { r: .0120, cast: false }); F.put(rib(ink.count(t - 1.1)), F.white, aff([0, .0003, 0]), ink_, [0, .12, 1, 0], undefined, { r: .0121, cast: false });   // still wet where the pen has just been
  const up = a.up * ink.size * .55 + away * .10, at = vadd(lay(a.x, a.y, .0022), vmul(U, up * S)), tip = vadd(at, vadd(vmul(X, away * .55 * S), vmul(Y, -away * .42 * S)));
  return Object.assign(writingHand(name, o.wear || "rover", basis(tip, vmul(Y, k), vmul(U, k), vmul(X, k)), Object.assign({ slip: [(a.y - e.y) * wide, 0, (a.x - e.x) * wide] }, o)), { tip, a });
}

// ---- a man writing at the end of the table by lamplight; the table's top is .776 up. t: the clock; o.u: seconds since the scene began
// o.doc: what he writes (DOCS). In a copied text he looks things up: o.source is the page to his left, and a finger keeps his place there
const rowsOf = (B, i0, n, end) => Array.from({ length: 11 }, (_, i) => B.slice(i0 + i * n, i0 + i * n + n).join(end) + end.trim()), CIPHER = { x: -.40, y: .52, size: .0230, lead: .088, speed: 17, pause: .62, dip: 46 };
const LETTER = ["Lynchburg, January 4th, 1822.", "My Dear Friend Morriss:", "You will, doubtless, be surprised", "when you discover, from a perusal", "of this letter, the importance of", "the trust confided to you, and the", "confidence reposed in your honor,", "by parties whom you have never", "seen, and whose names even you", "have never heard."];
P.make.count = () => wordPage(D.words, 128, 54, 122, 104, { every: 1e9 });
const DOCS = { // copy: he looks each piece up; line: where he has got to when a scene opens
  one: { copy: 1, line: 4, make: () => writing(rowsOf(D.B1, 0, 6, ", "), CIPHER) }, two: { copy: 1, line: 3, make: () => writing(rowsOf(D.B2, 0, 6, ", "), CIPHER) }, three: { copy: 1, line: 5, make: () => writing(rowsOf(D.B3, 0, 6, ", "), CIPHER) },
  letter: { line: 5, make: () => writing(LETTER, { x: -.41, y: .54, size: .0215, lead: .092, speed: 19, dip: 62 }) }, rewrite: { copy: 1, source: "letter", line: 4, make: () => writing(LETTER, { x: -.41, y: .54, size: .0215, lead: .092, speed: 20, pause: .22, dip: 62 }) },
  count: { line: 34, under: "count", make: () => writing(pg("count").items.slice(0, 128).map((w, i) => ({ s: String(i + 1), x: w.x - .0095 * String(i + 1).length - .008, y: w.y + .0245 })), { size: .0125, speed: 26, dip: 40, dipFor: 1.5, hair: .09, shade: .11 }) },
  notes: { copy: 1, source: "b1", line: 3, lead: 1, tone: [238, 216, 128], make: () => writing(rowsOf(D.B1, 40, 6, " "), { x: -.40, y: .52, size: .0230, lead: .088, speed: 20, pause: .55, hair: .10, shade: .03 }) },
};
const SHEET = { w: .215, at: [.560, .0362], turn: 21, y: .7765 };
function writer(t, o = {}) {
  const id = o.doc || "one", d = DOCS[id], ink = once(M, "doc_" + id, d.make), page_ = inked("doc_" + id, ink, { tone: d.tone, lead: d.lead, seed: d.tone ? 78 : 77, least: 1.6, under: d.under && ((x, w, h) => x.drawImage(pg(d.under).c, 0, 0, w, h)) }), i0 = Math.max(0, ink.L.indexOf(o.line ?? d.line)), from = ink.A[i0] - .15, T_ = o.blank ? from : from + (o.u ?? t % 40) * (o.pace || 1), a = ink.at(T_), e = ink.ease(T_, .13), yl = ink.Y[i0];
  const c = Math.cos(SHEET.turn * rad), s = Math.sin(SHEET.turn * rad), w = SHEET.w, X = [s, 0, c], Y = [c, 0, -s], row = SHEET.at, O = [row[0] - yl * w * c, SHEET.y, row[1] + yl * w * s], sm = basis(O, vmul(X, w), vmul(Y, w), [0, w, 0]), put_ = (x, y, up) => vadd(on(sm, x, y, 0, .10), [0, up, 0]);
  const pot = [.690, .776, .292], N0 = put_(a.x, a.y, .0004 + a.up * .012 + (o.blank ? .016 + .004 * Math.sin(t * 1.7) : 0)), dive = k => { const top = vadd(pot, [0, .100, 0]), low = vadd(pot, [0, .054, 0]), g0 = ink.gaps.find(g => g.i === a.n), A = put_(...(g0 ? g0.a : [a.x, a.y]), .001), B_ = put_(...(g0 ? g0.b : [a.x, a.y]), .001), arc = (p, q, f) => vadd(vmix(p, q, smooth(f)), [0, .030 * Math.sin(Math.PI * f), 0]); return k < .36 ? arc(A, top, k / .36) : k < .48 ? vmix(top, low, smooth((k - .36) / .12)) : k < .62 ? vmix(low, vadd(top, [-.004, -.018, 0]), smooth((k - .48) / .14)) : arc(vadd(top, [-.004, -.018, 0]), B_, (k - .62) / .38); };
  const dip = a.dip, N = dip ? dive(dip) : N0, E = dip ? N : put_(e.x, e.y, .0004 + e.up * .012), slip = vsub(N, E), stand = dip ? Math.sin(Math.PI * clamp((dip - .12) / .76)) ** .6 * 24 : 0, B = BIND, wr = o.wear || (o.beard ? "elder" : "writer"), tl = v => stand ? vsub(apply(rotAt([0, 0, 0], vnorm([.55, 0, -.42]), stand), v), [0, 0, 0]) : v, hd = tl(HOLD.hd), palm = tl(HOLD.palm), R = penHand(B, 1, hd, palm), q0 = vnorm(R.dir(PEN.q)), G = vadd(vsub(N, vmul(slip, .55)), vmul(q0, -.0432)), ha = vsub(G, R.out(PEN.g));
  const look = d.copy ? a.look || 0 : 0, src = [.600, SHEET.y, -.315], done = ink.gaps.reduce((q, g) => q + (g.look && g.t0 > from && g.t1 < T_ ? 1 : 0), 0), g1 = ink.gaps.find(g => g.look && T_ >= g.t0 && T_ < g.t1), step_ = done + (g1 ? smooth((T_ - g1.t0) / (g1.t1 - g1.t0) * 1.6) : 0), spotOf = k => { const n = Math.floor(k), f = k - n, P_ = q => [(q * 5 % 7) / 7 - .42, .42 - .045 * Math.floor(q / 2)], p = P_(n), z = P_(n + 1); return [lerp(p[0], z[0], f), lerp(p[1], z[1], f), Math.sin(Math.PI * f)]; }, [fx, fy, fup] = spotOf(step_), sw = .245, sc = Math.cos(-14 * rad), ss = Math.sin(-14 * rad), sm2 = basis(src, vmul([ss, 0, sc], sw), vmul([sc, 0, -ss], sw), [0, sw, 0]);
  const hdB = d.copy ? [.955, -.10, .28] : [.90, -.06, .43], thB = vnorm([-hdB[2], .06, hdB[0]]), Lh = penHand(B, -1, hdB, thB), f0 = d.copy ? curled(0, [16, 26, 14]) : curled(1, [12, 16, 10]), aim = d.copy ? vadd(on(sm2, fx, fy, 0, .10), [0, .0085 + .010 * fup, 0]) : put_(-.53, yl - .13, .0085), haB = vsub(aim, Lh.out(f0.J[3]));
  const eye = vmix(vadd(N, [.01, 0, 0]), vadd(aim, [.02, 0, .01]), look), nod = .008 * Math.sin(t * .7), head = [.240 + nod + .008 * look, 1.140 - nod * .6, -.012 * look], lk = vnorm(vsub(eye, vadd(head, [.06, .06, 0])));
  const J = alive({ hip: [-.02, .535, 0], neck: [.160 + nod * .6, .987, 0], head, haA: ha, poleA: [-.30, -.35, 1], haB, poleB: [-.30, -.35, -1], curlB: d.copy ? [.2, .75, .85, .9] : .12, thumbB: d.copy ? .7 : .15, curlA: .6, thumbA: .5, knA: [.40, .545, .12], ftA: [.36, .03, .13], knB: [.42, .535, -.12], ftB: [.27, .03, -.14], look: [lk[0], lk[1] * .92, lk[2] * .9], gaze: [0, -.05], hdA: hd, hdB, palmA: palm, palmB: thB, low: 0 }, 2.3, t); J.haA = ha; J.haB = haB; const K = manPose(J);
  const inv = v => { const m = K.handR, H = R.H, at = apply(m, H.a), q = vsub(v, at), ds = k => vsub(apply(m, vadd(H.a, H[k])), at); return [vdot(q, ds("l")), vdot(q, ds("f")), vdot(q, ds("u"))]; }, g = inv(G); holdPen(K, B, "R", g, vnorm(vsub(inv(N), g)));
  if (d.copy) { const H = handFrame(B, -1); let x = FING[0][0] - .004; FING[0][2].forEach((len, j) => { const dir = v => vsub(H.at(v), H.a); K[`f0${j}L`] = affmul(K.handL, boneMat([H.at([x, FING[0][1], 0]), H.at([x + len, FING[0][1], 0]), dir([0, 0, 1])], [H.at(f0.J[j]), H.at(f0.J[j + 1]), dir(f0.U[j])], true)); x += len; }); }
  const lean = vnorm(vsub(G, N)), pc = o.page || [.42, .40, .36, 1];
  person({ turn: 0, draw(m, c_, e_) { drawKit(chairMesh(), affmul(m, aff([-.02, 0, 0])), [c_[0], c_[1], c_[2], 1], [0, .5, 1, 0]); acting("writer", wr, K, m, c_, e_); F.put(sheetMesh(.10), o.blank ? T.sheet : page_(T_), affmul(m, sm), pc); if (d.copy) F.put(sheetMesh(.10), pg(o.source || d.source || "doiFar").t, affmul(m, sm2), pc);
    if (!d.lead) drawKit(inkMesh(), affmul(m, aff(pot)), [1, 1, 1, 1], [0, 1.4, 1, 0], { tex: T.smooth }); drawKit(d.lead ? pencil() : quillPen(), affmul(m, between(N, vadd(N, lean), [0, -.3, 1])), d.lead ? [.6, .6, .6, 1] : [1, 1, 1, 1], [0, .3, 1, 0]); } }, [-1.52, 0, .12], { ry: o.ry ?? 0, c: o.c || [2.4, 1.7, 1.2, 1] });
}
