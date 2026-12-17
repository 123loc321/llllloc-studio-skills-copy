import Vision
import Foundation
for p in CommandLine.arguments.dropFirst() {
  let r = VNDetectFaceRectanglesRequest()
  do { try VNImageRequestHandler(url: URL(fileURLWithPath: p), options: [:]).perform([r]); print(r.results?.count ?? 0) } catch { print(-1) }
}
