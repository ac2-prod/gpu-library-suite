import Foundation
import Vision

let images = CommandLine.arguments.dropFirst()
guard !images.isEmpty else {
    FileHandle.standardError.write(Data("Pass one or more rendered cover images.\n".utf8))
    exit(64)
}
let sampleCodeURL = "https://hairdesc.jp/gpumaterial/gpumaterial-code/"
for path in images {
    let request = VNDetectBarcodesRequest()
    request.symbologies = [.qr]
    try VNImageRequestHandler(url: URL(fileURLWithPath: path)).perform([request])
    let payloads = (request.results ?? []).compactMap { $0.payloadStringValue }
    guard payloads == [sampleCodeURL] else {
        FileHandle.standardError.write(Data("Unexpected QR content in \(path): \(payloads)\n".utf8))
        exit(1)
    }
    print("\(path)\t\(sampleCodeURL)")
}
