// A QR code for the page's address, drawn by the Mac itself and read back to check it.
//   swiftc -O qr.swift -o qr && ./qr <text> <out.png>
import CoreImage
import AppKit
let a = CommandLine.arguments, f = CIFilter(name: "CIQRCodeGenerator")!
f.setValue(a[1].data(using: .utf8)!, forKey: "inputMessage"); f.setValue("M", forKey: "inputCorrectionLevel")
let big = f.outputImage!.transformed(by: CGAffineTransform(scaleX: 12, y: 12)), ctx = CIContext(options: [.useSoftwareRenderer: true])
let cg = ctx.createCGImage(big, from: big.extent)!
try! NSBitmapImageRep(cgImage: cg).representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: a[2]))
let back = CIDetector(ofType: CIDetectorTypeQRCode, context: ctx, options: nil)!.features(in: CIImage(contentsOf: URL(fileURLWithPath: a[2]))!).compactMap { ($0 as? CIQRCodeFeature)?.messageString }
print(back == [a[1]] ? "QR reads back as \(back[0])" : "FAILED: \(back)")
exit(back == [a[1]] ? 0 : 1)
