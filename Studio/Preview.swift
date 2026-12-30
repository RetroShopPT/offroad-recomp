import AppKit

struct ProfilePreview {
  let hd: Bool
  let glass: Glass?
  let detail: String? = nil
  var rate: Double { hd ? 48 : 24 }
  private static let tube = Glass { x, y in
    var c = SIMD3<Int>(repeating: 212)
    c[(x + y / 3) % 3] = 255
    return y % 3 == 2 ? (c &* 178) / 255 : c
  }
  static func load(sample: Bool) -> [Self] {
    [Self(hd: true, glass: nil), Self(hd: false, glass: tube), Self(hd: false, glass: nil)]
  }
  func frameTime(_ t: Double) -> Double { t }

  // Reconstruct the corners of diagonal banks and tyre edges on a double
  // grid using only colours already painted in the illustration.
  static func refine(_ src: [UInt32]) -> CGImage {
    let w = Pixel.width
    let h = Pixel.height
    var out = [UInt32](repeating: 0, count: w * h * 4)
    for y in 0..<h {
      for x in 0..<w {
        let i = y * w + x
        let j = 4 * y * w + 2 * x
        let e = src[i]
        let n = y == 0 ? e : src[i - w]
        let s = y == h - 1 ? e : src[i + w]
        let l = x == 0 ? e : src[i - 1]
        let r = x == w - 1 ? e : src[i + 1]
        let corner = n != s && l != r
        out[j] = corner && n == l ? l : e
        out[j + 1] = corner && n == r ? r : e
        out[j + 2 * w] = corner && s == l ? l : e
        out[j + 2 * w + 1] = corner && s == r ? r : e
      }
    }
    let copy = out.withUnsafeBytes { Data($0) }
    return CGImage(
      width: w * 2, height: h * 2, bitsPerComponent: 8, bitsPerPixel: 32, bytesPerRow: 8 * w,
      space: rgb,
      bitmapInfo: CGBitmapInfo(
        rawValue: CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.noneSkipFirst.rawValue),
      provider: CGDataProvider(data: copy as CFData)!,
      decode: nil, shouldInterpolate: false, intent: .defaultIntent)!
  }
  func draw(_ c: CGContext, _ scene: CGImage, _ t: Double) {
    if hd {
      c.draw(scene, in: CGRect(x: -36 + 4 * sin(t * 1.7), y: -12, width: 1008, height: 359.1))
    } else {
      c.draw(scene, in: bannerRect)
      glass?.apply(c)
    }
  }
  static func check() {
    let list = load(sample: true)
    precondition(list[0].hd && list[1].glass != nil && !list[2].hd && list[2].glass == nil)
    let hd = SceneRenderer().image(time: 1, arrival: 1, boost: 0, hd: true)
    precondition(hd.width == 640 && hd.height == 228)
  }
}
