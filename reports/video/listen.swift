import Foundation
import Speech
import AVFoundation
// Transcribe an audio file on this Mac: prints "start end text" per phrase. Uses only an installed model.
@main struct M { static func main() async throws {
  let tr = SpeechTranscriber(locale: Locale(identifier:"en_US"), transcriptionOptions: [], reportingOptions: [], attributeOptions: [.audioTimeRange])
  let st = await AssetInventory.status(forModules:[tr])
  FileHandle.standardError.write("status \(st)\n".data(using:.utf8)!)
  let file = try AVAudioFile(forReading: URL(fileURLWithPath: CommandLine.arguments[1]))
  let an = SpeechAnalyzer(modules:[tr])
  let t = Task { for try await r in tr.results { let s = r.range.start.seconds, e = r.range.end.seconds; print(String(format:"%.2f %.2f ", s, e) + String(r.text.characters)) } }
  if let last = try await an.analyzeSequence(from: file) { try await an.finalizeAndFinish(through: last) } else { await an.cancelAndFinishNow() }
  try await t.value
} }
