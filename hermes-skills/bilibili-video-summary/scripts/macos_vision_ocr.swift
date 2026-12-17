import Foundation
import Vision
import AppKit

// OCR one or more local image files using macOS Vision.framework.
// Usage: swift macos_vision_ocr.swift frame1.jpg frame2.jpg ...
// Output is grouped by filename; lines are sorted top-to-bottom, left-to-right.

if CommandLine.arguments.count < 2 {
    fputs("Usage: swift macos_vision_ocr.swift image1 [image2 ...]\n", stderr)
    exit(1)
}

func ocrImage(path: String) -> [String] {
    guard let image = NSImage(contentsOfFile: path),
          let cgImage = image.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        return ["<failed to load image>"]
    }

    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.usesLanguageCorrection = true
    if #available(macOS 13.0, *) {
        request.recognitionLanguages = ["zh-Hans", "zh-Hant", "en-US"]
    } else {
        request.recognitionLanguages = ["zh-Hans", "en-US"]
    }

    let handler = VNImageRequestHandler(cgImage: cgImage, options: [:])
    do {
        try handler.perform([request])
    } catch {
        return ["<ocr error: \(error)>"]
    }

    let observations = request.results ?? []
    let sorted = observations.sorted { a, b in
        let ay = a.boundingBox.midY
        let by = b.boundingBox.midY
        if abs(ay - by) > 0.03 { return ay > by }
        return a.boundingBox.minX < b.boundingBox.minX
    }
    return sorted.compactMap { $0.topCandidates(1).first?.string }
}

for path in CommandLine.arguments.dropFirst() {
    print("### \(URL(fileURLWithPath: path).lastPathComponent)")
    for line in ocrImage(path: path) {
        print(line)
    }
}
