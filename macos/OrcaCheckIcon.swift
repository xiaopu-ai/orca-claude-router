import AppKit

// Build the icon from vector geometry without downloading assets.
let destination = URL(fileURLWithPath: CommandLine.arguments[1])
let colorSpace = CGColorSpace(name: CGColorSpace.sRGB)!
func tint(_ rgb: Int, _ a: CGFloat = 1) -> CGColor {
    CGColor(colorSpace: colorSpace, components: [CGFloat((rgb >> 16) & 255) / 255,
        CGFloat((rgb >> 8) & 255) / 255, CGFloat(rgb & 255) / 255, a])!
}
func gradient(_ colors: [CGColor], _ stops: [CGFloat]) -> CGGradient {
    CGGradient(colorsSpace: colorSpace, colors: colors as CFArray, locations: stops)!
}

func drawIcon(_ cg: CGContext, _ pixels: Int) {
    let scale = CGFloat(pixels) / 1024
    cg.scaleBy(x: scale, y: scale)
    cg.setShouldAntialias(true)
    let outer = CGMutablePath()
    outer.move(to: CGPoint(x: 395, y: 924))
    outer.addLine(to: CGPoint(x: 629, y: 924))
    outer.addCurve(to: CGPoint(x: 924, y: 629), control1: CGPoint(x: 855, y: 924), control2: CGPoint(x: 924, y: 855))
    outer.addLine(to: CGPoint(x: 924, y: 395))
    outer.addCurve(to: CGPoint(x: 629, y: 100), control1: CGPoint(x: 924, y: 169), control2: CGPoint(x: 855, y: 100))
    outer.addLine(to: CGPoint(x: 395, y: 100))
    outer.addCurve(to: CGPoint(x: 100, y: 395), control1: CGPoint(x: 169, y: 100), control2: CGPoint(x: 100, y: 169))
    outer.addLine(to: CGPoint(x: 100, y: 629))
    outer.addCurve(to: CGPoint(x: 395, y: 924), control1: CGPoint(x: 100, y: 855), control2: CGPoint(x: 169, y: 924))
    outer.closeSubpath()

    cg.saveGState()
    cg.setShadow(offset: CGSize(width: 0, height: -13 * scale), blur: 23 * scale, color: tint(0x102447, 0.36))
    cg.addPath(outer)
    cg.setFillColor(tint(0x165791))
    cg.fillPath()
    cg.restoreGState()

    cg.saveGState()
    cg.addPath(outer)
    cg.clip()
    cg.drawLinearGradient(gradient([tint(0x397DFF),tint(0x116BDA),tint(0x059CB0),tint(0x27CC99)], [0,0.36,0.7,1]),
                          start: CGPoint(x: 185,y: 923), end: CGPoint(x: 840,y: 98), options: [.drawsBeforeStartLocation,.drawsAfterEndLocation])
    cg.drawRadialGradient(gradient([tint(0x70E4FF,0.7),tint(0x70E4FF,0)], [0,1]),
                          startCenter: CGPoint(x: 845,y: 940), startRadius: 0, endCenter: CGPoint(x: 845,y: 940), endRadius: 690, options: [])
    cg.drawRadialGradient(gradient([tint(0x0B349C,0.62),tint(0x0B349C,0)], [0,1]),
                          startCenter: CGPoint(x: 115,y: 60), startRadius: 0, endCenter: CGPoint(x: 115,y: 60), endRadius: 490, options: [])
    let wave = CGMutablePath()
    wave.move(to: CGPoint(x: 90, y: 140))
    wave.addCurve(to: CGPoint(x: 940, y: 748), control1: CGPoint(x: 310, y: 390), control2: CGPoint(x: 750,y: 205))
    wave.addLine(to: CGPoint(x: 940,y: 80))
    wave.addLine(to: CGPoint(x: 90,y: 80))
    wave.closeSubpath()
    cg.saveGState()
    cg.addPath(wave)
    cg.clip()
    cg.drawLinearGradient(gradient([tint(0x91FFF0,0.19),tint(0x30EFCB,0.02)],[0,1]),
                          start: CGPoint(x: 750,y: 615), end: CGPoint(x: 640,y: 80), options: [.drawsBeforeStartLocation,.drawsAfterEndLocation])
    cg.restoreGState()
    cg.addPath(outer)
    cg.setStrokeColor(tint(0xE5FFFF,0.26))
    cg.setLineWidth(9)
    cg.strokePath()
    cg.restoreGState()

    let shield = CGMutablePath()
    shield.move(to: CGPoint(x: 486,y: 784))
    shield.addQuadCurve(to: CGPoint(x: 538,y: 784), control: CGPoint(x: 512,y: 798))
    shield.addCurve(to: CGPoint(x: 729,y: 713), control1: CGPoint(x: 609,y: 744), control2: CGPoint(x: 671,y: 724))
    shield.addQuadCurve(to: CGPoint(x: 757,y: 678), control: CGPoint(x: 757,y: 706))
    shield.addLine(to: CGPoint(x: 757,y: 562))
    shield.addCurve(to: CGPoint(x: 532,y: 258), control1: CGPoint(x: 757,y: 422), control2: CGPoint(x: 673,y: 321))
    shield.addQuadCurve(to: CGPoint(x: 492,y: 258), control: CGPoint(x: 512,y: 249))
    shield.addCurve(to: CGPoint(x: 267,y: 562), control1: CGPoint(x: 351,y: 321), control2: CGPoint(x: 267,y: 422))
    shield.addLine(to: CGPoint(x: 267,y: 678))
    shield.addQuadCurve(to: CGPoint(x: 295,y: 713), control: CGPoint(x: 267,y: 706))
    shield.addCurve(to: CGPoint(x: 486,y: 784), control1: CGPoint(x: 353,y: 724),control2: CGPoint(x: 415,y: 744))
    shield.closeSubpath()

    let tick = CGMutablePath()
    tick.move(to: CGPoint(x: 395, y: 532))
    tick.addLine(to: CGPoint(x: 475, y: 453))
    tick.addLine(to: CGPoint(x: 633,y: 611))
    cg.saveGState()
    cg.setLineJoin(.round)
    cg.setLineCap(.round)
    cg.setStrokeColor(tint(0xFFFFFF))
    cg.setShadow(offset: CGSize(width: 0, height: -9 * scale), blur: 11 * scale, color: tint(0x003972, 0.26))
    cg.setLineWidth(pixels < 48 ? 64 : 55)
    cg.addPath(shield)
    cg.strokePath()
    cg.setLineWidth(pixels < 48 ? 72 : 67)
    cg.addPath(tick)
    cg.strokePath()
    cg.restoreGState()
}

// Modern ICNS stores each bitmap as PNG, prefixed with a type and big-endian size.
func chunk(_ type: String, _ content: Data) -> Data {
    var result = Data(type.utf8)
    var size = UInt32(content.count + 8).bigEndian
    withUnsafeBytes(of: &size) { result.append(contentsOf: $0) }
    result.append(content)
    return result
}

var images = Data()
let sizes = [(16, "icp4", "ic11"), (32, "icp5", "ic12"), (128, "ic07", "ic13"),
             (256, "ic08", "ic14"), (512, "ic09", "ic10")]
for (points, normal, retina) in sizes {
    for factor in [1, 2] {
        let pixels = points * factor
        let context = CGContext(data: nil, width: pixels, height: pixels, bitsPerComponent: 8,
                                bytesPerRow: 0, space: colorSpace,
                                bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        drawIcon(context, pixels)
        let bitmap = NSBitmapImageRep(cgImage: context.makeImage()!)
        bitmap.size = NSSize(width: points, height: points)
        let png = bitmap.representation(using: .png, properties: [:])!
        images.append(chunk(factor == 1 ? normal : retina, png))
    }
}
try chunk("icns", images).write(to: destination, options: .withoutOverwriting)
