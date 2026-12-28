// The look of the two films: one film curve and one palette for every shot (film.js, P_OUT, does the arithmetic), and a small
// fixed balance for each shot so that neighbors match. color.py measures the result; color.sh draws a sheet of every shot.
"use strict";
const DEG = Math.PI / 180;
const LOOK = {
  ex: 3.05, bloom: .15, vig: .62, grain: .75, halo: [1.10, .96, .80],   // halo: the glow around bright things leans warm, as on film stock
  curve: [1.66, 1.20],                                                // contrast, color strength on the film curve
  chroma: [1, .215, .17, .24],                                        // all color; the most color anything may have; from here to here a color is a signal (red for wrong) and keeps its hue
  shadows: [-.006, -.017, 0], highlights: [-.002, .004, 0], lift: [0, 0, 0],
  // hue it acts on, how wide, turned by how much, and how much of its color it keeps (degrees in OKLab: red 29, orange 60, yellow 110, green 142, teal 195, blue 264, purple 305)
  hues: new Float32Array([[32, 14, 4, .92], [84, 20, -7, .80], [145, 22, -10, .66], [205, 28, 10, .80], [268, 22, -5, .92], [308, 28, -18, .70]].flatMap(([h, w, d, c]) => [h * DEG, w * DEG, d * DEG, c])),
  none: [1, 1, 1, 1, 1], trims: { short: {}, long: {} },               // per shot: exposure, red, green, blue, color
};
