import Foundation

// A short-course stadium. The crowd, clay and tread imprints are fixed
// to the backing plane so only the trucks and debris need to move.
private let ink = 0x170f21
private let dirt = [0x6a2c25, 0x9b4326, 0xc36630, 0xe58a40, 0xffb95c, 0xffda8c]

func drawScenery(_ p: Pixel) {
  var seed: UInt32 = 197
  func roll(_ limit: Int) -> Int {
    seed = seed &* 1_664_525 &+ 1_013_904_223
    return Int(seed >> 12) % limit
  }
  let spectators = [0xff5634, 0xffdf46, 0x459fec, 0x1abaad, 0xe5eff8, 0xbc3956, 0x6c6785]
  p.rect(0, 0, 320, 114, dirt[3])
  p.rect(0, 0, 320, 20, 0x3c2841)
  for row in 0..<4 {
    let y = 5 * row
    p.rect(0, y + 3, 320, 2, ink)
    for person in 0..<80 {
      let x = person * 4 + roll(2)
      let h = y - roll(2)
      if (x + 5) % 70 < 7 {
        p.rect(x, h + 3, 4, 1, 0x8391aa)
        continue
      }
      let shirt = spectators[roll(spectators.count)]
      p.rect(x, h + 2, 3, 2, shirt)
      p.rect(x + 1, h, 2, 2, roll(3) == 0 ? 0xb26338 : 0xffbc7b)
      p.rect(x, h - 1, 3, 1, ink)
      if roll(4) == 0 { p.rect(x - 1, h, 1, 3, shirt) }
    }
  }
  p.rect(0, 17, 320, 11, ink)
  p.rect(0, 17, 320, 1, 0x96a1b6)
  for j in 0..<16 {
    let x = 20 * j
    let paint = j % 2 == 0 ? 0xe63829 : 0xeee4c6
    p.rect(x, 19, 19, 6, paint)
    p.rect(x, 19, 19, 1, j % 2 == 0 ? 0xff8247 : 0xffffff)
    p.rect(x, 24, 19, 2, j % 2 == 0 ? 0x86203b : 0x968ca4)
    if j % 2 != 0 {
      for dx in stride(from: 2, through: 14, by: 4) {
        for dy in 0..<2 { p.rect(x + dx + 2 * dy, 20 + dy * 2, 2, 2, ink) }
      }
    }
  }
  p.rect(0, 28, 320, 2, dirt[1])
  p.rect(0, 30, 320, 3, dirt[2])
  for _ in 0..<1100 {
    let x = roll(320)
    let y = 31 + roll(83)
    p.rect(x, y, 1 + roll(3), 1, dirt[roll(2) == 0 ? 2 : 4])
  }

  // Interior bank with a split guardrail and an arc of half-buried tyres.
  for x in 248..<320 {
    let d = x - 248
    let y = 27 + d * d / 113
    p.rect(x, 27, 1, y - 26, 0x457439)
    p.rect(x, y, 1, 5, dirt[1])
    if d > 29 {
      let ty = 27 + roll(y - 27)
      p.rect(x, ty, 3, 1, 0x77ae3c)
    }
  }
  for j in 0...8 {
    let x = 253 + j * 9
    let y = 28 + (x - 248) * (x - 248) / 113
    tyreBarrier(p, x, y)
  }
  for j in 0...8 {
    let x = 252 + j * 9
    let y = 28 + (x - 248) * (x - 248) / 113
    p.line(x - 1, y + 7, x + 9, y + 8 + j * 2 / 3, dirt[2])
  }
  // Rubber and clay packed into the approach, with parallel grooves.
  for origin in [92, 111, 130, 157, 184, 201] {
    for j in 0..<99 {
      let x = origin + j * 2
      let y = 34 + j * 2 / 3 + j * j / 170
      if y > 115 || x > 320 || y < (x - 248) * (x - 248) / 113 + 32 && x > 248 { break }
      p.rect(x, y, 3, 4, dirt[2])
      p.rect(x, y + 3, 2, 1, dirt[4])
      if j % 3 != 1 { p.line(x, y + 2, x + 1, y, dirt[1]) }
    }
  }
  // Kicker: sunlit ramp and a steep shadow face. The red truck clears it.
  p.poly([146, 54, 190, 37, 223, 53, 182, 74], dirt[4])
  p.poly([182, 74, 223, 53, 236, 64, 196, 86], dirt[1])
  for row in 0..<10 {
    let x = 182 + row
    let y = 74 + row
    p.line(x, y, x + 41, y - 21, dirt[row < 3 ? 0 : (row % 3 == 0 ? 2 : 1)])
  }
  for i in 0..<5 {
    let x = 150 + i * 8
    let y = 54 - i * 4
    for offset in 0...2 {
      p.line(x, y + offset, x + 27, y + offset + 14, dirt[offset == 0 ? 3 : 2])
    }
  }
  p.line(181, 73, 222, 52, dirt[5])

  for x in 0..<320 {
    let y = 48 + x * 3 / 10
    if y >= 114 { continue }
    p.rect(x, y, 1, 114 - y, dirt[1])
    p.rect(x, y + 7, 1, 114 - y, 0x38603d)
    if y + 8 < 114 { p.rect(x, y + 8 + roll(114 - y - 8), 2, 1, 0x7ab53c) }
  }
  for i in 0..<24 {
    let x = 10 * i
    tyreBarrier(p, x, 50 + x * 3 / 10)
  }
  for i in 0..<4 {
    let start = 149 + i * 24
    for j in 0...10 {
      let x = start + j * 2
      let y = 81 + i * 7 + j * 2 / 3
      if j % 3 != 0 { p.line(x, y, x + 2, y - 2, dirt[1]) }
      p.line(x, y + 1, x + 2, y - 1, dirt[4])
    }
  }
  // A second jump exits the frame.
  for i in 0..<14 {
    p.line(254 + i, 113, 320, 83 + i / 2, dirt[i < 2 ? 5 : i < 9 ? 4 : 2])
  }
}

private func tyreBarrier(_ p: Pixel, _ x: Int, _ y: Int) {
  p.oval(x + 2, y + 2, 6, 3, dirt[0])
  p.oval(x, y, 5, 3, ink)
  p.oval(x, y - 2, 5, 2, 0x65607a)
  p.rect(x - 3, y - 4, 5, 1, 0xa7abaf)
  p.rect(x - 3, y - 2, 6, 1, ink)
}

// Wheels are drawn behind the far mudguards and ahead of the near
// side panels. Alternate the raised tread blocks without rotating the hubs.
private let wheel = [
  "..rrr###hh..",
  ".rhh#h###hh.",
  ".h####rr###h",
  "##hrrh###rr#",
  "#hr..rh#####",
  "#hr..rh##rh#",
  "##hrrh###hh#",
  ".#####rh###.",
  ".#######rh#.",
  "..#######...",
]
private let rubber: [Character: Int] = ["#": ink, "r": 0x6a6275, "h": 0x3c334d]
private let rim = [0xf8f5d6, 0xc0c8d1, 0x8992ad]
private let paint = [
  [0x771837, 0xbc1f2c, 0xff3322, 0xff8751],
  [0x152c69, 0x2341ba, 0x227ffd, 0x6ccffe],
  [0x984128, 0xe57918, 0xffc91a, 0xfff16c],
]

private func truck(
  _ p: Pixel, _ center: Int, _ ground: Int, _ lift: Int,
  _ paintIndex: Int, _ phase: Int
) {
  let c = paint[paintIndex]
  let white = 0xfffee6
  let x = center - 22
  let y = ground - 29 - lift
  let pitch = min(7, lift / 3)
  func dx(_ a: Int) -> Int { x + a }
  func dy(_ a: Int, _ b: Int) -> Int { y + b - (a - 20) * pitch / 36 }
  func line(_ a: Int, _ b: Int, _ m: Int, _ n: Int, _ col: Int) {
    p.line(dx(a), dy(a, b), dx(m), dy(m, n), col)
  }
  func facet(_ v: [Int], _ col: Int) {
    var shape = v
    for i in stride(from: 0, to: v.count, by: 2) {
      shape[i] = dx(v[i])
      shape[i + 1] = dy(v[i], v[i + 1])
    }
    p.poly(shape, col)
  }
  func tyre(_ a: Int, _ b: Int) {
    let tx = dx(a)
    let ty = dy(a, b)
    p.oval(tx + 1, ty - 1, 6, 5, ink)
    for (j, row) in wheel.enumerated() {
      for (i, s) in row.enumerated() {
        if s == "." { continue }
        p.dot(tx + i - 4, ty + j - 5, rubber[s] ?? ink)
      }
    }
    p.oval(tx, ty, 2, 2, rim[2])
    p.rect(tx - 1, ty - 2, 3, 1, rim[0])
    p.rect(tx - 1, ty - 1, 2, 2, ink)
    p.dot(tx, ty + 1, rim[1])
    p.rect(tx + 4 + phase, ty - 5, 2, 1, rim[2])
    p.rect(tx + 5 - phase, ty - 2, 2, 1, 0x6a6275)
  }

  tyre(37, 19)
  // Chassis and the dark, open cargo bed.
  facet([0, 7, 14, 1, 42, 12, 41, 20, 30, 26, 1, 15], ink)
  facet([1, 7, 14, 2, 25, 6, 11, 12], c[3])
  facet([4, 7, 14, 3, 22, 6, 12, 11], ink)
  line(7, 7, 13, 5, 0x54495f)
  line(10, 8, 15, 6, 0x54495f)
  line(2, 7, 15, 2, white)
  // Door, wheel arches and swept side stripe.
  facet([1, 8, 31, 18, 31, 23, 1, 14], c[1])
  facet([1, 8, 31, 18, 31, 20, 1, 10], c[2])
  line(2, 10, 26, 18, white)
  line(1, 12, 18, 18, c[0])
  line(9, 17, 26, 23, rim[2])
  line(11, 19, 23, 23, ink)
  line(13, 17, 17, 14, white)
  line(16, 18, 20, 15, white)
  // Cab. Hard-edged highlights line up across both panes of glass.
  facet([9, 10, 12, 4, 25, -1, 33, 2, 38, 10, 23, 16], ink)
  facet([11, 9, 13, 6, 17, 8, 20, 13], 0x29304d)
  line(13, 7, 12, 9, 0x77c8dc)
  line(16, 9, 18, 12, 0x516a9f)
  line(10, 10, 11, 6, c[2])
  line(11, 11, 22, 15, c[3])
  facet([18, 7, 32, 3, 37, 8, 23, 14], 0x213260)
  facet([20, 7, 31, 3, 35, 6, 22, 10], 0x3c649b)
  line(21, 8, 31, 4, 0x80e0e1)
  line(24, 12, 35, 8, ink)
  line(23, 11, 24, 7, 0xb5f5ee)
  line(27, 10, 28, 6, 0x6ebed7)
  line(18, 8, 23, 14, c[2])
  line(32, 3, 37, 8, c[2])
  facet([12, 5, 25, 0, 32, 2, 18, 8], c[2])
  line(12, 5, 25, 0, white)
  line(18, 8, 32, 2, c[3])
  // White racing stripe across roof and bonnet.
  facet([16, 4, 19, 3, 25, 5, 22, 6], white)
  facet([22, 15, 36, 9, 43, 11, 29, 18], c[2])
  line(23, 15, 36, 9, c[3])
  facet([27, 14, 30, 13, 36, 15, 33, 16], white)
  line(29, 18, 43, 11, c[3])
  line(23, 16, 29, 18, white)
  facet([29, 19, 43, 12, 42, 18, 29, 25], ink)
  line(31, 20, 41, 15, 0x61556c)
  line(31, 22, 41, 17, 0x918baa)
  line(30, 20, 32, 19, 0xffd534)
  line(30, 21, 32, 20, white)
  line(40, 15, 42, 14, 0xffd534)
  line(40, 16, 42, 15, white)
  line(29, 24, 43, 17, rim[2])
  line(29, 23, 43, 16, rim[0])
  tyre(5, 17)
  tyre(23, 24)
}

private func dust(_ p: Pixel, _ x: Int, _ y: Int, _ t: Double, _ force: Double) {
  for n in 0..<18 {
    let angle = Double(n * 7) * 0.14
    let age = (t * 1.35 + Double(n) * 0.327).truncatingRemainder(dividingBy: 1)
    let a = x - Int(age * (23 + 12 * force)) + n % 6
    let b = y - Int(age * 9 + sin(age * 3.14) * angle) + n % 4
    let r = Int(4 * (1 - age))
    p.oval(a, b, r + 1, r, dirt[age < 0.6 ? 4 : 3])
    p.rect(a - 1, b - r, r + 1, 1, dirt[5])
    p.rect(a - 6, b - r - 3, 2, 1, dirt[1])
  }
}

func drawAction(_ p: Pixel, _ t: Double, _ u: Double, _ boost: Double) {
  let travel = (1 - u) * (1 - u)
  let phase = Int(t * 14) % 2
  func racer(_ cx: Int, _ cy: Int, _ lift: Int, _ color: Int) {
    let x = cx - Int(90 * travel) + Int(5 * boost)
    let y = cy - Int(34 * travel) + Int(2 * boost)
    p.oval(x + 3, y - 4, 21, 6, dirt[1])
    p.oval(x + 1, y - 5, 18, 5, dirt[0])
    dust(p, x - 19, y - 11, t + Double(color), boost)
    truck(p, x, y, lift, color, phase)
  }
  racer(182 + Int(3 * sin(t * 2.7)), 82, phase, 1)
  racer(279 + Int(3 * cos(t * 2.3)), 64, 1 - phase, 2)
  let jump = max(0.0, 1.0 - pow((u - 0.65) * 2.1, 2.0))
  let lift = Int(jump * 27 + sin(t * 3) * 1.5 + 6 * boost)
  racer(232 + Int(sin(t * 1.7) * 3), 102, max(0, lift), 0)

  // The marshal's flag in front of the track. Each 4-pixel square
  // follows the wave in the fabric, leaving the edge fixed at the pole.
  for i in 0...3 {
    p.line(299 + i, 79, 309 + i, 113, i == 1 ? 0xf3d4a3 : ink)
  }
  for i in stride(from: 27, through: 0, by: -1) {
    let x = 299 - i
    let wave = sin(0.23 * Double(i) - t * 4)
    let y = 81 + Int(Double(i) * (0.13 + 0.12 * wave))
    p.dot(x, y - 1, ink)
    p.dot(x + 3, y + 16, ink)
    if i == 27 { p.line(x - 1, y - 1, x + 2, y + 16, ink) }
    for j in 0..<16 {
      let light = ((i / 4) + (j / 4)) % 2 == 0
      let col = light ? (wave > 0.4 ? 0xb9b4c9 : 0xfffee6) : ink
      p.dot(x + j / 4, y + j, col)
    }
  }
}

// The illustrated HD backdrop extends the stadium with a desert skyline.
// Cache it alongside the original stands, before drawing any racers.
func drawHorizon(_ p: Pixel) {
  for (row, color) in [0x9b3651, 0xe3503e, 0xff7840, 0xffa435, 0xffd05e, 0xffdf82].enumerated() {
    p.rect(0, row * 2, 320, 2, color)
  }
  for y in 2...12 {
    let radius = Int(sqrt(Double(64 - (10 - y) * (10 - y))))
    p.rect(254 - radius, y, 2 * radius + 1, 1, 0xfff5ba)
  }
  p.rect(247, 6, 16, 1, 0xffb35e)
  p.rect(246, 9, 16, 1, 0xffb35e)
  p.poly(
    [
      0, 13, 0, 9, 150, 9, 161, 7, 169, 4, 179, 4, 181, 9, 199, 10, 208, 6, 212, 6, 214, 3,
      218, 3, 218, 6, 222, 6, 223, 10, 231, 9, 239, 8, 246, 11, 266, 10, 276, 6, 284, 7, 289, 3,
      305, 3,
      306, 7, 319, 11, 319, 13,
    ], 0x99374a)
  p.poly(
    [
      0, 14, 0, 10, 152, 10, 166, 8, 187, 12, 207, 9, 217, 11, 232, 11, 246, 13, 263, 11, 280, 8,
      286, 11, 300, 9, 319, 9, 319, 14,
    ], 0x4c263f)
  p.rect(0, 14, 320, 1, 0x21182f)
  for x in [166, 198, 231, 272, 312] {
    p.rect(x, 5, 1, 12, 0x271934)
    p.rect(x - 5, 4, 11, 5, 0x281832)
    for dx in [-4, -2, 0, 2, 4] {
      p.dot(x + dx, 5, 0xfff7ce)
      p.dot(x + dx, 7, 0xffd36a)
    }
  }
}
