// The look of the two films: one film curve and one palette for every shot (film.js, P_OUT, does the arithmetic), and a small
// fixed balance for each shot so that neighbors match. color.py measures the result; color.sh draws a sheet of every shot.
"use strict";
const DEG = Math.PI / 180;
const LOOK = {
  ex: 2.2, bloom: .17, vig: .92, grain: 1, halo: [1.10, .96, .80],   // halo: the glow around bright things leans warm, as on film stock
  curve: [1.50, 1.20],                                                // contrast, color strength on the film curve
  chroma: [1, .215, .17, .24],                                        // all color; the most color anything may have; from here to here a color is a signal (red for wrong) and keeps its hue
  shadows: [-.0035, -.0095, 0], highlights: [-.0040, .0100, 0], lift: [.0026, .0026, .0034],
  // hue it acts on, how wide, turned by how much, and how much of its color it keeps (degrees in OKLab: red 29, orange 60, yellow 110, green 142, teal 195, blue 264, purple 305)
  hues: new Float32Array([[32, 14, 6, .90], [112, 16, -14, .93], [145, 22, -10, .66], [205, 28, 10, .74], [268, 22, -7, .74], [308, 28, -24, .66]].flatMap(([h, w, d, c]) => [h * DEG, w * DEG, d * DEG, c])),
  none: [1, 1, 1, 1, 1], trims: { short: {}, long: {} },               // per shot: exposure, red, green, blue, color
};
