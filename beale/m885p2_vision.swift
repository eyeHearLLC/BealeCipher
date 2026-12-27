// M8.85 phase 2 (H303): Apple Vision (VNRecognizeTextRequest, revision 3, accurate, en-US, language
// correction off: phase 1's `apple_vision` reader) on newspaper page images, kept on this Mac.
//
// Two modes, one JSON per page:
//   m885p2_vision page  <out.json> <page.jp2>
//       The page is cut into a grid of tiles (core TILE_W x TILE_H px, each read with a margin of
//       MARGIN px on every side). A word is kept by the tile whose core holds the middle of its box,
//       so each word is read once, with its whole box inside the tile read. Output: the page in the
//       shape of M8.53's hOCR cache: {box, blocks: [], lines: [{k, b, box, xs, w: [[text, x0, y0, x1,
//       y1, conf, [[char, middle x], ...]]]}]} in page pixels (origin top left).
//   m885p2_vision crops <out.json> <page.jp2> <rects.json>
//       rects.json = [[name, x0, y0, x1, y1], ...]; each rectangle is read whole. Output:
//       {name: [line, ...]} with lines sorted top to bottom (phase 1's rule), plus word boxes.
// Character middles: Vision gives a box per word range; inside a word the characters' middles are
// spread evenly over the word's box (Vision's per-character boxes are not reliable).
import Foundation
import Vision
import ImageIO
import CoreGraphics

let TILE_W = 2600, TILE_H = 2900, MARGIN = 450

func loadImage(_ p: String) -> CGImage? {
    // Decoded once into an 8-bit gray bitmap, so that cropping tiles does not decode the JP2 again.
    guard let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: p) as CFURL, nil),
          let im = CGImageSourceCreateImageAtIndex(src, 0, [kCGImageSourceShouldCacheImmediately: true] as CFDictionary)
    else { return nil }
    let w = im.width, h = im.height
    guard let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w,
                              space: CGColorSpaceCreateDeviceGray(), bitmapInfo: CGImageAlphaInfo.none.rawValue)
    else { return nil }
    ctx.draw(im, in: CGRect(x: 0, y: 0, width: w, height: h))
    return ctx.makeImage()
}

struct Word { var t: String; var x0: Int; var y0: Int; var x1: Int; var y1: Int; var c: Int }

// Recognize text in `img` cropped to `r` (page pixels); returns lines of words in page pixels.
func recognize(_ img: CGImage, _ r: CGRect) throws -> [(String, Float, [Word])] {
    guard let tile = img.cropping(to: r) else { return [] }
    let req = VNRecognizeTextRequest()
    req.revision = 3
    req.recognitionLevel = .accurate
    req.usesLanguageCorrection = false
    req.recognitionLanguages = ["en-US"]
    try VNImageRequestHandler(cgImage: tile, options: [:]).perform([req])
    let tw = Double(tile.width), th = Double(tile.height)
    var out: [(String, Float, [Word])] = []
    for obs in req.results ?? [] {
        guard let cand = obs.topCandidates(1).first else { continue }
        let s = cand.string
        var words: [Word] = []
        var idx = s.startIndex
        while idx < s.endIndex {
            while idx < s.endIndex && s[idx].isWhitespace { idx = s.index(after: idx) }
            if idx >= s.endIndex { break }
            var e = idx
            while e < s.endIndex && !s[e].isWhitespace { e = s.index(after: e) }
            let rng = idx..<e
            if let bo = try? cand.boundingBox(for: rng) {
                let bb = bo.boundingBox
                let x0 = Int(Double(r.minX) + bb.minX * tw), x1 = Int(Double(r.minX) + bb.maxX * tw)
                let y0 = Int(Double(r.minY) + (1 - bb.maxY) * th), y1 = Int(Double(r.minY) + (1 - bb.minY) * th)
                words.append(Word(t: String(s[rng]), x0: x0, y0: y0, x1: max(x1, x0 + 1), y1: max(y1, y0 + 1),
                                  c: Int(cand.confidence * 100)))
            }
            idx = e
        }
        out.append((s, cand.confidence, words))
    }
    return out
}

func wordJSON(_ w: Word) -> [Any] {
    let chars = Array(w.t)
    var cx: [[Any]] = []
    let n = chars.count
    for (i, ch) in chars.enumerated() {
        cx.append([String(ch), w.x0 + Int((Double(i) + 0.5) * Double(w.x1 - w.x0) / Double(max(n, 1)))])
    }
    return [w.t, w.x0, w.y0, w.x1, w.y1, w.c, cx]
}

let a = CommandLine.arguments
let mode = a[1], outPath = a[2], imgPath = a[3]
guard let img = loadImage(imgPath) else {
    FileHandle.standardError.write("cannot read \(imgPath)\n".data(using: .utf8)!)
    exit(3)
}
let W = img.width, H = img.height
let t0 = Date()
var doc: [String: Any] = [:]
if mode == "page" {
    var lines: [[String: Any]] = []
    let nx = max(1, Int((Double(W) / Double(TILE_W)).rounded())), ny = max(1, Int((Double(H) / Double(TILE_H)).rounded()))
    var tiles = 0
    for j in 0..<ny {
        for i in 0..<nx {
            let cx0 = W * i / nx, cx1 = W * (i + 1) / nx, cy0 = H * j / ny, cy1 = H * (j + 1) / ny
            let rx0 = max(0, cx0 - MARGIN), ry0 = max(0, cy0 - MARGIN)
            let rx1 = min(W, cx1 + MARGIN), ry1 = min(H, cy1 + MARGIN)
            let r = CGRect(x: rx0, y: ry0, width: rx1 - rx0, height: ry1 - ry0)
            let res = try recognize(img, r)
            tiles += 1
            for (_, _, words) in res {
                let keep = words.filter { w in
                    let mx = (w.x0 + w.x1) / 2, my = (w.y0 + w.y1) / 2
                    return mx >= cx0 && mx < cx1 && my >= cy0 && my < cy1
                }
                if keep.isEmpty { continue }
                let box = [keep.map { $0.x0 }.min()!, keep.map { $0.y0 }.min()!, keep.map { $0.x1 }.max()!, keep.map { $0.y1 }.max()!]
                lines.append(["k": "line", "b": j * nx + i, "box": box, "xs": NSNull(), "w": keep.map(wordJSON)])
            }
        }
    }
    doc = ["box": [0, 0, W, H], "blocks": [], "lines": lines, "tiles": tiles,
           "tile": [TILE_W, TILE_H, MARGIN], "secs": Date().timeIntervalSince(t0)]
} else {
    let rects = try JSONSerialization.jsonObject(with: Data(contentsOf: URL(fileURLWithPath: a[4]))) as! [[Any]]
    var out: [String: Any] = [:]
    var boxes: [String: Any] = [:]
    for rc in rects {
        let name = rc[0] as! String
        let x0 = (rc[1] as! NSNumber).intValue, y0 = (rc[2] as! NSNumber).intValue
        let x1 = min(W, (rc[3] as! NSNumber).intValue), y1 = min(H, (rc[4] as! NSNumber).intValue)
        let r = CGRect(x: max(0, x0), y: max(0, y0), width: max(1, x1 - max(0, x0)), height: max(1, y1 - max(0, y0)))
        let res = try recognize(img, r)
        // phase 1's order: observations sorted by the middle of their box, top to bottom
        let sorted = res.sorted { l, r in
            let ly = l.2.isEmpty ? 0 : l.2.map { ($0.y0 + $0.y1) / 2 }.reduce(0, +) / l.2.count
            let ry = r.2.isEmpty ? 0 : r.2.map { ($0.y0 + $0.y1) / 2 }.reduce(0, +) / r.2.count
            return ly < ry
        }
        out[name] = sorted.map { $0.0 }
        boxes[name] = sorted.map { $0.2.map(wordJSON) }
    }
    doc = ["lines": out, "words": boxes, "secs": Date().timeIntervalSince(t0)]
}
doc["size"] = [W, H]
doc["revision"] = 3
doc["language_correction"] = false
let data = try JSONSerialization.data(withJSONObject: doc, options: [])
let tmp = outPath + ".tmp"
try data.write(to: URL(fileURLWithPath: tmp))
try FileManager.default.moveItem(atPath: tmp, toPath: outPath)
