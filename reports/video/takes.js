// Takes used by both filmed cuts: things that happen on the sets.
"use strict";
const RUN = { at: 187, n: 17 }; RUN.nums = D.B1.slice(187, 204); RUN.abc = D.dec1.slice(187, 204).toUpperCase(); RUN.true_ = D.plain1.slice(187, 204).toUpperCase();
const TAKE = {}, inRun = i => i >= RUN.at && i < RUN.at + RUN.n;
const say = (html, a, cls = "place", st = "") => TITLES.say(html, cls, a, st);
const src = (html, a) => TITLES.say(html, "src", a);
const inoutA = (t, a, b, u = .5, d = .5) => Math.min(smooth((t - a) / u), 1 - smooth((t - b + d) / d));

// pictures of the time (S91; make_prints.py): real and unaltered, lying on the desk as prints, always with their own date on screen.
// A scene names its prints with photos(...) while it is built, so they are loaded before the first frame.
const PRINTS = {}, photos = (...k) => k.forEach(q => PRINTS[q] ??= F.picture(`../../data/derived/video/photos/${q}.jpg`));
function photo(k, x, z, ry, w, o = {}) { const p = PRINTS[k], a = p.h / p.w, b = o.edge ?? .035, y = o.h || 0; F.put(F.box, F.white, aff([x, y + .008, z], [0, ry, 0], [w + 2 * b, .014, w * a + 2 * b]), o.card || [.86, .83, .75, 1], [0, .05, 1, 0]); F.put(F.quad, p.t, aff([x, y + .0165, z], [-90, ry, 0], [w, w * a, 1]), [...vmul(o.tint || [1, 1, 1], 1).map((v, i) => v * [.89, .90, 1.0][i]), 1], [o.e ?? .05, .08, 1, 0]); } // the tint undoes the lamp's yellow, so the picture keeps its own color
TAKE.prints = (t, list, keys, o = {}) => { SETS.desk(t, Object.assign({ cone: 92, k: .66, look: { bloom: .3, th: 1.1, ex: 1.05 } }, o.desk)); if (o.props) SETS.props(); if (o.under) o.under(); list.forEach(p => photo(...p)); handcam(t, keys, { fov: o.fov || 36, blur: o.blur ?? .012, shake: .008 }); dust(t, [0, .8, .4], [3, 1.4, 2], 50); };
const dated = (name, what, a) => { TITLES.say("", "shade", a); say(`${name}<small style="font-size:36px">${what}</small>`, a, "place", CUT === "long" ? "" : "bottom:196px"); };

// a camera move over the desk: keys of [time, eye, target], a little unsteady, like a hand
function handcam(t, keys, o = {}) {
  const p = kf(t, keys.map(k => [k[0], k[1]])), q = kf(t, keys.map(k => [k[0], k[2]])), a = o.shake ?? .012;
  F.camera(vadd(p, [wob(t * .7, 1) * a, wob(t * .6, 2) * a, wob(t * .8, 3) * a]), vadd(q, [wob(t * .5, 4) * a, wob(t * .55, 5) * a, 0]), Object.assign({ fov: 34, blur: .03, roll: wob(t * .4, 6) * .3 }, o));
}
const S1 = 1.6;                                    // width of a page lying on the desk

// a billow of smoke with a lit top and a dark underside: six pictures
const puff = i => once(T, "puff" + i, () => F.texture(F.canvas(256, 256, x => { const r = rng(900 + i * 13), n = 32, q = new Float32Array(n * n); for (let j = 0; j < q.length; j++) q[j] = r(); const vn = (a, b) => { const p = Math.floor(a), s = Math.floor(b), f = a - p, g = b - s, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g), Q = (c, d) => q[(d & 31) * n + (c & 31)]; return lerp(lerp(Q(p, s), Q(p + 1, s), u), lerp(Q(p, s + 1), Q(p + 1, s + 1), u), v); }, fb = (a, b) => { let s = 0, k = .5; for (let o = 0; o < 5; o++) { s += k * Math.abs(vn(a, b) * 2 - 1); k *= .52; a = a * 2.07 + 5; b = b * 2.07 + 9; } return s; };
  const im = x.createImageData(256, 256), H = (u, v) => (1 - Math.hypot(u, v) * 1.25) + .62 * (.42 - fb(u * 2.1 + 7, v * 2.1 + 3)); for (let j = 0; j < 256; j++) for (let k = 0; k < 256; k++) { const u = k / 128 - 1, v = j / 128 - 1, h = H(u, v), l = clamp(.55 + (h - H(u - .03, v - .07)) * 2.6 - v * .18, .12, 1), o = (j * 256 + k) * 4; im.data[o] = im.data[o + 1] = im.data[o + 2] = 255 * l; im.data[o + 3] = 255 * smooth(h * 2.6) * smooth((1 - Math.hypot(u, v)) * 6); } x.putImageData(im, 0, 0); })));
const clod = i => once(M, "clod" + i, () => { const r = rng(40 + i), q = Array.from({ length: 9 }, () => [vnorm([r() - .5, r() - .5, r() - .5]), .35 + r() * .4]); return F.grid(10, 7, (u, v) => { const a = u * 6.283, b = (v - .5) * 3.1416, d = [Math.cos(a) * Math.cos(b), Math.sin(b), Math.sin(a) * Math.cos(b)]; let R = 1; for (const [n, k] of q) R = Math.min(R, k / Math.max(.05, vdot(d, n))); return vmul(d, clamp(R, .3, 1) * .6); }); });
// dynamite in the ground: b seconds after the charge goes off at p. A flash, fire inside the smoke, earth thrown up in jets, clods and leaves
function blast(b, p = [0, 0, 0], s = 1) {
  if (b < 0) return; const r = rng(91), k = Math.exp(-b * 6.5), hot = Math.exp(-b * 3.0), grow = 1 - Math.exp(-b * 5);
  F.light(vadd(p, [0, 1.3 * s + b, 0]), vadd(vmul([70, 40, 17], Math.exp(-b * 15)), vmul([13, 6.2, 2.0], hot)), .16); F.look({ flash: .5 * Math.exp(-b * 26) });
  F.sprite(T.glow, vadd(p, [0, .8 * s, 0]), 8 * s, 8 * s, [1, .62, .28, 1], { e: 4.5 * Math.exp(-b * 9) });
  const up = (v, u, a) => { const d = 1 / (1 + b * 1.1); return vadd(p, [Math.cos(a) * u * v * b * d * s, (.1 + v * b * d - 4.2 * b * b) * s, Math.sin(a) * u * v * b * d * s]); };
  for (let j = 0; j < 17; j++) { const a = r() * 6.283, u = .06 + r() * r() * .62, v = 11 + r() * 15; for (let i = 0; i < 11; i++) { const f = i / 10, q = up(v * (.14 + .86 * f), u, a + (r() - .5) * .25), z = (.20 + .85 * (1 - f) + b * (1.0 + r() * .6)) * s * (.35 + .65 * grow), lit = clamp(hot * 1.5 * (1 - f * .85)), rt = r() * 360; F.sprite(puff((i + j) % 6), q, z * 1.3, z * 1.3, [...vmix([.150, .112, .088], [.95, .36, .10], lit), .94 * clamp(1.5 - b * .55)], { e: .55 + 2.4 * lit * lit, rot: rt + b * 40 * (r() - .5), blend: "alpha", order: 2 + f }); } }
  for (let i = 0; i < 26; i++) { const a = r() * 6.283, d = (.3 + 2.5 * grow * (.35 + r() * .65)) * s, z = (.5 + 1.1 * grow + r() * .7) * s; F.sprite(puff(i % 6), vadd(p, [Math.cos(a) * d, .35 * s + z * .22, Math.sin(a) * d * .8]), z * 1.15, z, [...vmix([.17, .135, .112], [.85, .42, .17], clamp(hot * .9)), .46], { e: .5 + .9 * hot, rot: r() * 360, blend: "alpha", order: 1 }); }
  for (let i = 0; i < 14; i++) { const a = r() * 6.283, d = r() * .8 * grow * s, z = (.8 + 2.0 * grow) * s * (.6 + r() * .6); F.sprite(puff(i % 6), vadd(p, [Math.cos(a) * d, (.4 + r() * 2.6 * grow) * s, Math.sin(a) * d]), z, z, [1, .52 * (.6 + .4 * k), .16 * (.4 + .6 * k), 1], { e: 5.5 * Math.exp(-b * 7.5), rot: r() * 360, blend: "add", order: 4 }); }
  for (let i = 0; i < 230; i++) { const a = r() * 6.283, u = .05 + r() * r() * .75, v = 7 + r() * 20, q = up(v, u, a), z = (.020 + Math.pow(r(), 4) * .13) * s, x = r(), y = r(), w = r(); if (q[1] > p[1] - .1) F.put(clod(i % 4), T.dirt, aff(q, [b * 500 * x, b * 700 * y, i * 30], [z, z * (.6 + w * .5), z * 1.3]), [.72, .62, .56, 1], [0, 0, 1, 0]); }
  for (let i = 0; i < 90; i++) { const a = r() * 6.283, u = .3 + r() * 1.1, v = 3 + r() * 5, q = up(v, u, a), x = r(), y = r(); if (q[1] > p[1]) F.put(F.quad, T.oakleaf, aff(q, [b * 900 * x, b * 600 * y, i * 40], .09 + .05 * x), [.5, .30, .14, 1], [0, .1, 1, 0], [(i % 4) * .25, 0, .25, 1], { cut: .5, cast: false }); }
}

// the page's numbers from i0 to i1 turning into letters, just above the paper; at(i) is when each one turns
function turnPage(t, key, m, nums, letters, i0, i1, at, o = {}) { // key: b1, b2 or b3. The paper is drawn bare and its numbers as ink, so each can really leave
  const pg_ = pg(key), sc = o.sc || S1, R = vnorm(vsub(apply(m, [1, 0, 0]), apply(m, [0, 0, 0]))), U0 = vnorm(vsub(apply(m, [0, 1, 0]), apply(m, [0, 0, 0]))); putPage(pg(key + "x"), m, { c: o.paper || [1, 1, 1, 1], curl: o.curl });
  for (let i = 0; i < nums.length; i++) { if (o.skip && o.skip(i)) continue; const it = pg_.items[i], b = i >= i0 && i < i1 ? t - at(i) : -1, k = b < 0 && skin(m, it.x, it.y, o.curl); if (b < 0) F.text(it.s_, on(m, it.l + it.s * it.s_.length * .22, it.y - it.s * .32, .002, o.curl), it.s * sc, { f: "serif", r: k[0], u: k[1], c: [.045, .03, .02, .92 * (o.ink ?? 1)], e: 0, lit: 1, order: -3 }); }
  for (let i = i0; i < i1; i++) { const it = pg_.items[i], b = t - at(i); if (!it || b < 0) continue; const k = clamp(b / (o.d || .7)), up = (o.up ?? .07) * smooth(k) , a = on(m, it.x, it.y, .008 + up / sc, o.curl), s = it.s * sc, hot = Math.exp(-b * 2.2), c = o.col ? o.col(i) : CREAM;
    const w = smooth(k) * (o.stand || 0), r = R, u = vnorm(vadd(vmul(U0, Math.cos(w)), [0, Math.sin(w), 0]));
    if (k < .5) F.text(String(nums[i]), a, s, { f: "serif", r, u, c: alpha(GOLD, 1 - k * 1.6), e: 1.4 + 2 * hot }); else F.text(letters[i].toUpperCase(), vadd(a, vmul(u, -s * .35)), s * lerp(1.0, o.big ?? 1.25, smooth(k * 2 - 1)), { f: "type", r, u, c: alpha(c, smooth(k * 2 - .8) * (o.a ? o.a(i, b) : 1)), e: (typeof o.e === "function" ? o.e(i) : o.e ?? 1.1) + 2.4 * hot }); }
}

// a row of the seventeen in metal type, standing on a table: each number turns round and is a letter.
// o.at(i): when; o.L: the letters; o.p(i): where; o.s: size; o.col(i): its metal
const BRASS = [.95, .66, .24, 1], STEEL = [.42, .46, .54, 1];
function flipRow(t, o) {
  const n = o.nums.length; for (let i = 0; i < n; i++) { const b = t - o.at(i), p = o.p(i), k = smooth(clamp(b / .36)), an = k * Math.PI, hot = b > .18 ? Math.exp(-(b - .18) * 2.2) : 0, c = Math.cos(an), q = Math.sin(an), up = [0, .10 * o.s * q, 0];
    if (c > 0) F.solid(String(o.nums[i]), vadd(p, up), o.s * .44, { r: [c, 0, -q], c: o.nc || [.42, .40, .38, 1], depth: .2, layers: 7 }); else { const cc = o.col ? o.col(i) : BRASS; F.solid(o.L[i], vadd(p, up), o.s, { r: [-c, 0, q], c: cc, e: .08 + 1.0 * hot, depth: .2, layers: 10 }); if (hot > .02) F.sprite(T.glow, vadd(p, [0, o.s * .4, o.s * .1]), o.s * 2.8, o.s * 2.8, [1, .7, .3, 1], { e: .7 * hot, order: -1 }); } }
}

// a dark stage with light behind it, for things that stand up
SETS.stage = (t, o = {}) => {
  const c = o.c || [1, .55, .24], k = o.k ?? 1; F.begin({ fog: [.030 * k, .018 * k, .012 * k, o.dens ?? .045], amb: [[.05, .045, .05], [.02, .015, .012]], look: Object.assign({ bloom: .95, th: .9, ex: 1.1, vig: .95 }, o.look) });
  F.keylight(o.key || [3, 9, -14], o.aim || [0, 0, 0], vmul([5, 2.8, 1.3], k), { fov: 80, soft: .004, bias: .03, near: 1, far: 40 });
  F.after = () => { F.put(F.quad, T.dirt, aff([0, 0, 0], [-90, 0, 0], [160, 160, 1]), [.5, .45, .42, 1], [0, .15, 1, 0], [0, 0, 60, 60], { bump: .02 }); if (o.glow !== 0) { const p = o.glowAt || [0, 1.5, -26]; F.sprite(T.glow, p, o.gw || 70, o.gh || 26, [...c, 1], { e: .42 * k * (o.glow ?? 1), order: -5, nofog: true }); } const fw = vsub(F.cam.t, F.cam.p), fa = Math.atan2(fw[0], -fw[2]); for (let i = 0; i < 15; i++) { const a = fa + (i - 7) * .13, d = 42 + (i * 7 % 5) * 3; F.sprite(T.smoke, [F.cam.p[0] + Math.sin(a) * d, .4 + (i % 3) * .3, F.cam.p[2] - Math.cos(a) * d], 26, o.hz || 7, [...vmul(c, .55), .85], { e: .16 * k * (o.glow ?? 1), blend: "alpha", nofog: true, order: -3 }); } dust(t, vadd(F.cam.t, [0, 1, 0]), [8, 4, 8], 90, [1, .75, .5], .25, 2.2); };
};


// the last picture: the real country, with the title in the sky and, on the dark ground under it, where to find the rest and who made it.
// Nothing stands lower than y = 900: a player that is paused, or has just ended, covers that part with its buttons.
TAKE.title = (t, u, a) => {
  TAKE.valley(t, u);
  const k = smooth(a); if (k > 0) { F.look({ ex: lerp(1.1, .86, k) }); say("", k, "dusk"); say("The Beale ciphers", k, "title1"); say("The Treasure Map<br>That Says <b>ABC</b>", smooth(a - .25), "title2"); }
};
const SITE = "bealecipher.com", REPO = "github.com/eyeHearLLC/BealeCipher", QR = { d: "", n: 0 };   // the code is made by make_images.sh from the same address
// the code as one drawn shape, so that it is sharp at any size: its dark squares, found by reading the picture
QR.p = (async () => {
  const im = new Image(); im.src = "../../data/derived/video/img/qr.png"; await im.decode();
  const w = im.width, h = im.height, px = F.canvas(w, h, x => { x.fillStyle = "#fff"; x.fillRect(0, 0, w, h); x.drawImage(im, 0, 0); }).getContext("2d").getImageData(0, 0, w, h).data, dark = (x, y) => px[(y * w + x) * 4] < 128;
  let a = 0; while (!dark(a, a)) a++; let e = a; while (dark(e, a)) e++;      // the corner mark is seven squares wide
  const m = (e - a) / 7, n = QR.n = Math.round((w - 2 * a) / m); if (Math.abs((w - 2 * a) / m - n) > .01 || n % 4 !== 1) throw new Error("cannot read qr.png");
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) if (dark(Math.floor(a + (i + .5) * m), Math.floor(a + (j + .5) * m))) QR.d += `M${i} ${j}h1v1h-1z`;
})();
// k: the address and its code; c: the credits
TAKE.site = (k, c, credits) => {
  say(`<svg viewBox="-3 -3 ${QR.n + 6} ${QR.n + 6}" shape-rendering="crispEdges"><path d="${QR.d}"/></svg><p><b>${SITE}</b>Read it, check it, build on it<small>${REPO}</small></p>`, k, "site");
  say(credits, c, "credits");
};
const CHR = r => 30 + Math.floor(r() * 26);            // a random capital's place in the type atlas

// the camera over the hollow must stay above its ground
const hcam = (p, q, o) => F.camera([p[0], Math.max(p[1], hollow(p[0], p[2]) + .55), p[2]], q, o);

// light on the paper itself, w by h in page widths, under or over the ink at (x, y). A long light is laid down as a row of small ones, each lying
// the way the paper lies under it, so no part of it can cut into the curl of the page
function mark(m, x, y, w, h, c, e, o = {}) {
  if (e <= .003) return; const sc = vlen(vsub(apply(m, [1, 0, 0]), apply(m, [0, 0, 0]))), long = w > 1.8 * h && w > .12, span = o.span ?? w - h, n = long ? Math.max(2, Math.ceil(span / (h * .2)) + 1) : 1, k = long ? e * Math.min(1, span / (n - 1) / (h * .27)) : e;
  for (let i = 0; i < n; i++) { const X0 = long ? x + span * (i / (n - 1) - .5) : x, [X, Y] = skin(m, X0, y, o.curl); F.put(F.quad, T.glow, basis(on(m, X0, y, .004, o.curl), vmul(X, (long ? h : w) * sc), vmul(Y, h * sc), vcross(X, Y)), c, [k, 0, 0, 0], undefined, { blend: "add", cast: false, order: -2 }); }
}
// ink that catches fire: the printed word redrawn in light, exactly where it stands
function burn(m, it, str, c, e, o = {}) {
  if (e <= .003) return; str = String(str); const sc = vlen(vsub(apply(m, [1, 0, 0]), apply(m, [0, 0, 0]))), f = o.f || "serif", z = it.s * (o.k || 1), full = F.textWidth(str, z, f), len = it.w || full, tint = alpha(c, clamp(e * 1.5));
  if (len < .12) { const [X, Y] = skin(m, it.x, it.y, o.curl); F.text(str, on(m, it.x, it.y - it.s * (o.dy ?? .31), .003, o.curl), z * sc, { f, r: X, u: Y, c: tint, e: 2.2 * e }); mark(m, it.x, it.y, len * 2.3, it.s * 4, [1, .5, .16, 1], .55 * e, o); return; }
  const fit = len / full; let x = it.x - len / 2; // a whole line: letter by letter along the paper, as wide as the printed one, from its first letter to its last
  for (const ch of str) { const a = F.textWidth(ch, z, f) * fit; if (ch !== " ") { const [X, Y] = skin(m, x + a / 2, it.y, o.curl); F.text(ch, on(m, x + a / 2, it.y - it.s * (o.dy ?? .31), .003, o.curl), z * sc, { f, r: X, u: Y, c: tint, e: 2.2 * e }); } x += a; }
  mark(m, it.x, it.y, len + it.s * 4, it.s * 4, [1, .5, .16, 1], .55 * e, Object.assign({}, o, { span: len }));
}

// the desk with page one on it, and its seventeen letters
const M0 = onDesk(0, 0, 0, S1);
const pageRow = (m, i, up = .012) => { const it = pg("b1").items[RUN.at + i]; return on(m, it.x, it.y, up); };
const runGlow = (m, k, t = 0) => { for (let i = 0; i < 17; i++) burn(m, pg("b1").items[RUN.at + i], String(RUN.nums[i]), FIRE, k * (.8 + .2 * Math.sin(t * 5 - i * .5))); };

// the seventeen letters in the place of their numbers (the page must be drawn with turnPage and skip: inRun)
const abcOn = (m, e) => { for (let i = 0; i < 17; i++) { const it = pg("b1").items[RUN.at + i], [X, Y] = skin(m, it.x, it.y); F.text(RUN.abc[i], on(m, it.x, it.y - it.s * .5, .004), it.s * S1 * 1.5, { r: X, u: Y, c: GOLD, e: 2.4 * e }); mark(m, it.x, it.y, .09, .075, GOLD, .34 * e); } };

// one line among millions: the seventeen letters shrink into a field of random lines. t0 start, one: the odds are read, mid: end
TAKE.odds = (t, t0, one, mid) => {
  const X = i => (i - 8) * .62; SETS.void(t, { bg: [.010, .009, .013], dens: .010 }); const z = kf(t, [[t0, 9], ...(CUT === "short" ? [[(t0 + one) / 2, 10.6]] : []), [one, 15], [mid + .2, 62]]), k = smooth((t - one + .6) / 2.2); F.camera([lerp(0, 5, k), lerp(.5, 7, k), z], [0, .4, 0], { fov: 40, roll: lerp(0, -5, k) });
  const N = once(M, "noise", () => { const r = rng(33), S = new F.Set(9000), f = F.fonts.type, end = [], path = Array.from({ length: 24 }, (_, i) => { const z = 9 + 53 * i / 23, q = smooth((z - 11) / 30); return [5 * q, lerp(.5, 7, q), z]; }), on_ = (c, x, y, d) => [(x - c[0]) / d, (y - c[1]) / d]; let n = 0;
    for (let tries = 0; n < 500 && tries < 30000; tries++) { const p = [(r() - .5) * 116, (r() - .5) * 66, -46 + r() * 78]; if (path.some(c => { const d = c[2] - p[2]; if (d < -1) return false; if (d < 13) return Math.abs(p[0] - c[0]) < 14 + d && Math.abs(p[1] - c[1]) < 5 + d * .5; const a = on_(c, p[0], p[1], d), g = on_(c, 0, .3, c[2]); return Math.abs(a[0] - g[0]) < 5.6 / d + 5.8 / c[2] && Math.abs(a[1] - g[1]) < .7 / d + 1.15 / c[2]; })) continue;
      const c = path[23], d = c[2] - p[2], a = on_(c, p[0], p[1], d); if (end.some(e => Math.abs(e[0] - a[0]) < 5.5 / e[2] + 5.5 / d && Math.abs(e[1] - a[1]) < .40 / e[2] + .40 / d)) continue; end.push([...a, d]); n++; for (let i = 0; i < 17; i++) { const j = CHR(r); S.put(basis([p[0] + (i - 8) * .62, p[1], p[2]], [1, 0, 0], [0, 1, 0], [0, 0, 1]), [.52, .55, .62, .8], [.50, 0, 0, 0], [(j % f.cols) * f.cell / f.W, Math.floor(j / f.cols) * f.cell / f.H, f.cell / f.W, f.cell / f.H]); } } return S; }); if (k > 0) F.draw(F.quad, N, { tex: F.fonts.type.t, blend: "alpha", order: -2, cast: false });
  for (let i = 0; i < 17; i++) { F.solid(RUN.abc[i], [X(i), 0, 0], .72, { c: BRASS, e: .8 + .9 * k, depth: .2 }); F.sprite(T.glow, [X(i), .26, 0], 1.9, 1.9, GOLD, { e: .1 + .1 * k, order: -1 }); } const a = inoutA(t, one + .1, mid + .05, .4, .2); TITLES.say("", "shade", smooth(a * 2)); say("less than one in 10,000,000", a, "mid", `bottom:${CUT === "long" ? 190 : 110}px;font-size:64px`);
};
// the seventeen, one by one, at the times in at
TAKE.seventeen = (t, at, t0 = 0) => { const X = i => (i - 8) * .62, f = kf(t, at.map((a, i) => [a - .1, X(i)]).concat([[at[16] + .8, X(16) - .2]])); SETS.desk(t, { lamp: [f - 2.4, 4.4, 1.6], aim: [f + .1, 0, 0], cone: 62, k: 1.9 }); F.light([f + 2.5, 1.2, -2.2], [.35, .5, .95], .2); handcam(t, [[t0, [f - 1.0, .78, 3.3], [f - .12, .34, 0]], [t0 + 6, [f - .5, .66, 2.9], [f - .3, .34, 0]]], { fov: 36, blur: .03, shake: .02 }); F.cam.p[0] = f - lerp(1.1, .3, smooth((t - t0) / 6)); flipRow(t, { nums: RUN.nums, L: RUN.abc, at: i => at[i] - .14, p: i => [X(i), 0, 0], s: .72 }); dust(t, [f, .8, 0], [6, 2, 4], 130, [1, .8, .5], .5, 1.6); };
// a number leaves page two, finds its word in the Declaration and brings back its first letter. K: [number, leaves, word, letter, brought]
TAKE.three = (t, K, t0, t1, end) => {
  const m2 = onDesk(-.95, .05, 3, S1), mD = onDesk(.98, 0, -3, S1); SETS.desk(t, { cone: 92, k: .5 }); putPage(pg("b2"), m2); putPage(pg("doi"), mD); const w = n => pg("doi").items[n - 1], at = (m, it, h = .05) => apply(m, [it.x, it.y, h]);
  const n0 = at(m2, pg("b2").items[0], 0), dd = K.map(k => at(mD, w(k[0]), 0)), see = (d, h, z) => [[d[0] * .9, h, d[2] + z], d], v = [see([n0[0] + .25, 0, n0[2] + .05], .7, .62), ...dd.map(d => see(d, .72, .66))], cam = [[t0, ...v[0]], [K[0][1] + .35, ...v[0]]];
  K.forEach((k, i) => { cam.push([k[2] - .05, ...v[i + 1]], [(K[i + 1] ? K[i + 1][1] : t1 - .5) + .1, ...v[i + 1]]); }); cam.push([t1 + .3, ...end]); handcam(t, cam, { fov: 34, blur: .03 });
  K.forEach(([n, a, b, ch, c], i) => { const pi = pg("b2").items[i], wi = w(n), p = at(m2, pi), d = at(mD, wi, .08), k = clamp((t - a - .15) / Math.max(.5, b - a - .15)); burn(m2, pi, String(n), FIRE, pulse(t, a - .25, .25, .7, .5));
    if (t > a && k < 1) { const q = smooth(k), pos = vadd(vmix(p, d, q), [0, Math.sin(q * Math.PI) * .32, 0]); F.text(String(n), pos, lerp(.075, .11, Math.sin(q * 3.14)), { r: [1, 0, 0], u: vnorm([0, .7, -.7]), c: GOLD, e: 2.2 }); F.sprite(T.glow, pos, .3, .3, GOLD, { e: .35 }); }
    const g = smooth((t - b) / .2); if (g > 0) { burn(mD, wi, D.words[n - 1], FIRE, g * (t > c + .6 ? .4 : 1), { dy: .3 }); const q = smooth((t - c + .35) / .7), home = [-.42 + i * .42, .62, .28], ini = at(mD, wi.ini, .09); F.text(ch, vmix(ini, home, q), lerp(.12, .5, q), { r: [1, 0, 0], u: vnorm(vmix([0, .3, -.95], [0, .94, -.34], q)), c: GOLD, e: 1.8, nofog: true }); } });
};
// when each letter of str is spoken in line l
const abcAt = (s, l, str = RUN.abc) => { const x = s.lines[l].say.toLowerCase(), out = []; let k = -1; for (const c of str.toLowerCase()) { k = x.indexOf(c, k + 1); if (k < 0) throw new Error(`${s.id} line ${l}: no letter ${c}`); out.push(spokenAt(s.lines[l], k)); } return out; };

// go down the alphabet: a word that starts with A, one with B, one with C, each number landing on a blank sheet. T0(i): when each word lights
// 1 well inside the picture, 0 near its edge: a lifted word is left out where the frame would cut it
const inView = (q, m) => { const c = F.cam, f = vnorm(vsub(c.t, c.p)), r = vnorm(vcross(f, [0, 1, 0])), v = vsub(q, c.p), z = vdot(v, f), h = Math.tan(c.fov * Math.PI / 360) * z; return z > 0 ? smooth((m - Math.abs(vdot(v, r)) / (h * 16 / 9)) / .08) * smooth((.86 - Math.abs(vdot(v, vcross(r, f))) / h) / .08) : 0; };
TAKE.down = (t, { go, T0, looks, end }) => {
  const mD = onDesk(-.98, 0, 4, S1), mS = onDesk(1.0, .1, -4, 1.3);
    SETS.desk(t, { cone: 92, k: .55 }); putPage(pg("doiFar"), mD); F.put(sheetMesh(.5), T.sheet, mS, [1, 1, 1, 1], [0, .04, 1, 0]); const it = i => pg("doiFar").items[RUN.nums[i] - 1], home = i => ({ x: -.36 + (i % 5) * .18, y: .42 - Math.floor(i / 5) * .19, s: .085 }), K = [[go - .2, [-1.3, 1.5, 1.7], [-.9, 0, .1]]];
    for (let i = 0; i < 3; i++) { const p = apply(mD, [it(i).x, it(i).y, 0]); K.push([T0(i) + .1, [p[0] * .85 + .05, .97, p[2] + .82], [p[0] * .8, .05, p[2]]], [T0(i) + .8, [p[0] * .85 + .05, .94, p[2] + .78], [p[0] * .8, .05, p[2]]]); } K.push([T0(3) + .5, [-.3, 1.7, 1.6], [-.1, 0, 0]], [T0(9), [.55, 1.35, 1.25], [.55, 0, 0]], [looks + .4, [1.0, .95, .75], [1.0, 0, -.05]], [end, [1.05, .8, .62], [1.0, 0, -.06]]); handcam(t, K, { fov: 36, blur: .03 });
    for (let i = 0; i < 17; i++) { const b = t - T0(i); if (b < 0) continue; const w = it(i), word = D.words[RUN.nums[i] - 1], p = on(mD, w.x, w.y, .012), up = ease(b / .4), g = (1 - smooth((b - (i < 3 ? .72 : .4)) / .22)) * (i < 3 ? 1 : inView(on(mD, w.x, w.y, .3), .74)), sz = i < 3 ? .17 : .12, q = vadd(p, [0, .24 * up, .06 * up]), u = vnorm([0, .72, -.7]); burn(mD, w, word, FIRE, g, { dy: .3 }); if (g > 0) { const W0 = F.textWidth(word, sz); const z = vnorm(vsub(F.cam.p, q)); F.sprite(T.pool, vadd(vadd(q, vmul(u, sz * .30)), vmul(z, -.05)), W0 * 1.75 + sz * 1.6, sz * 3.4, [.02, .016, .014, .94 * g * up], { blend: "alpha", e: 1, order: -1, nofog: true }); }
      if (g > 0) { const W_ = F.textWidth(word, sz), x0 = q[0] - W_ / 2, w0 = F.textWidth(word[0], sz); F.text(word[0].toUpperCase() === word[0] ? word[0] : word[0], [x0, q[1], q[2]], sz * 1.06, { r: [1, 0, 0], u, align: 0, c: alpha(GOLD, g * up), e: 2.4 }); F.text(word.slice(1), [x0 + w0, q[1], q[2]], sz, { r: [1, 0, 0], u, align: 0, c: [1, .95, .85, g * up * .8], e: 1 }); }
      const h = home(i), k = clamp((b - (i < 3 ? .92 : .6)) / .8); if (k > 0) { const d = on(mS, h.x, h.y, .003, .5), sk = skin(mS, h.x, h.y, .5), v = smooth(k), pos = vadd(vmix(q, d, v), [0, .3 * Math.sin(v * Math.PI), 0]); if (k < 1) F.text(String(RUN.nums[i]), pos, lerp(.13, h.s * 1.3, v), { r: vnorm(vsub(apply(mS, [1, 0, 0]), apply(mS, [0, 0, 0]))), u: vnorm(vmix(u, [0, .02, -1], v)), c: alpha(GOLD, smooth(k / .12)), e: 2.0 }); else F.text(String(RUN.nums[i]) + (i < 16 ? "," : ""), d, h.s * 1.3, { f: "ital", r: sk[0], u: sk[1], c: [.09, .06, .05, 1], e: 0, lit: 1 }); } }
};
// solid letters on a table that each turn round into another letter
function flipText(t, o) { const n = Math.max(o.from.length, o.to.length), w = o.w || .62; for (let i = 0; i < n; i++) { const b = t - o.at(i), k = smooth(clamp(b / .34)), c = Math.cos(k * Math.PI), q = Math.sin(k * Math.PI), h = b > .17 ? Math.exp(-(b - .17) * 2.4) : 0, on_ = c <= 0, ch = (on_ ? o.to : o.from)[i], same = o.keep && o.from[i] === o.to[i], x = o.p ? o.p(i) : [(i - (n - 1) / 2) * w, 0, 0]; if (!ch || ch === " ") continue; const kk = same ? 1 : on_ ? -c : c, qq = same ? 0 : on_ ? q : -q, col = on_ || same ? o.c1(i) : o.c0(i); F.solid(ch, vadd(x, [0, same ? 0 : .08 * q, 0]), o.s || .74, { r: [kk, 0, qq], c: col, e: (on_ ? o.e1 ?? .18 : o.e0 ?? .04) + (same ? 0 : (o.hot ?? 2.0) * h) + (o.lit ? o.lit(i) : 0), depth: .2 }); const g = (same ? 0 : h) * (o.hot === 0 ? 0 : 1) + (o.lit ? o.lit(i) * .5 : 0); if (g > .02) F.sprite(T.glow, vadd(x, [0, .3, .1]), 1.9, 1.9, [col[0], col[1] * .9, col[2], 1], { e: .5 * g, order: -1 }); } }
