// M8.85: macOS Vision text recognition on the window crops (no download; built into macOS).
// Usage: m885_vision <out.json> <lc 0|1> <png>...   Writes {crop name: [lines]} plus timing.
import Foundation
import Vision
import AppKit

let args = CommandLine.arguments
let outPath = args[1]
let lc = args[2] == "1"
var out: [String: Any] = [:]
var secs: [String: Double] = [:]
for p in args.dropFirst(3) {
    let url = URL(fileURLWithPath: p)
    let name = url.deletingPathExtension().lastPathComponent
    guard let img = NSImage(contentsOf: url),
          let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else { out[name] = []; continue }
    let req = VNRecognizeTextRequest()
    req.revision = 3
    req.recognitionLevel = .accurate
    req.usesLanguageCorrection = lc
    req.recognitionLanguages = ["en-US"]
    let t0 = Date()
    try VNImageRequestHandler(cgImage: cg, options: [:]).perform([req])
    secs[name] = Date().timeIntervalSince(t0)
    let obs = (req.results ?? []).sorted { $0.boundingBox.midY > $1.boundingBox.midY }
    out[name] = obs.compactMap { $0.topCandidates(1).first?.string }
    FileHandle.standardError.write("\(name) \(secs[name]!)\n".data(using: .utf8)!)
}
let doc: [String: Any] = ["lines": out, "secs": secs, "revision": 3, "language_correction": lc]
let data = try JSONSerialization.data(withJSONObject: doc, options: [.prettyPrinted, .sortedKeys])
try data.write(to: URL(fileURLWithPath: outPath))
