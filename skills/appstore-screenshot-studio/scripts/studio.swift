// Run with xcrun swift studio.swift <command> --help on macOS.
import Foundation
import CoreGraphics
import ImageIO
import CryptoKit
import CoreText

let presets = [
    "iphone": (1290, 2796), "ipad": (2048, 2732),
    "duo-outer": (1398, 2034), "duo-inner": (2007, 2853)
]

let usage = """
Usage: xcrun swift studio.swift COMMAND [--output-dir DIR]
  scaffold
  compose --input PLAN.json [--panel INDEX]
  status --input PLAN.json
  scrape --url APP_STORE_URL [--dry-run]
  flatten --input SCREEN.png
  crop --input COMPOSITE.png [--device \(presets.keys.sorted().joined(separator: "|"))] [--prefix NAME]
"""

struct Failure: Error, CustomStringConvertible {
    let description: String
    init(_ message: String) { description = message }
}

func encoded(_ object: [String: Any]) throws -> Data {
    try JSONSerialization.data(withJSONObject: object, options: [.prettyPrinted, .sortedKeys])
}

func scaffold(_ root: URL) throws -> [String: Any] {
    let fs = FileManager.default
    for folder in ["composites", "panels", "scraped", "sources", "review"] {
        try fs.createDirectory(at: root.appendingPathComponent(folder), withIntermediateDirectories: true)
    }
    let config: [String: Any] = [
        "appName": "", "appStoreUrl": "", "devices": ["iphone"], "locales": ["en-US"],
        "panelCount": 3, "brandColors": [], "benefits": [], "notes": ""
    ]
    var report = ["workspace": root.path]
    for (name, value) in [("config", config), ("manifest", ["version": 1, "assets": []])] {
        let file = root.appendingPathComponent(name + ".json")
        if !fs.fileExists(atPath: file.path) {
            try encoded(value).write(to: file, options: .withoutOverwriting)
        }
        report[name] = file.path
    }
    return report
}

func scrape(_ store: String, _ directory: URL, dryRun: Bool) async throws -> [String: Any] {
    guard let link = URL(string: store), link.scheme == "https", link.host == "apps.apple.com",
          let component = link.pathComponents.last, component.hasPrefix("id"),
          component.dropFirst(2).allSatisfy({ $0.isASCII && $0.isNumber }),
          let id = UInt64(component.dropFirst(2)), id > 0,
          let endpoint = URL(string: "https://itunes.apple.com/lookup?id=\(id)") else {
        throw Failure("Expected an App Store URL ending in /id followed by digits")
    }
    if dryRun { return ["lookup": endpoint.absoluteString] }
    let (data, response) = try await URLSession.shared.data(from: endpoint)
    guard (response as? HTTPURLResponse)?.statusCode == 200,
          let listing = try JSONSerialization.jsonObject(with: data) as? [String: Any],
          let count = listing["resultCount"] as? Int else { throw Failure("App Store lookup failed") }
    let output = directory.appendingPathComponent("app-store-\(id).json")
    try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
    try data.write(to: output, options: .withoutOverwriting)
    return ["output": output.path, "resultCount": count]
}

func readPNG(_ file: URL) throws -> CGImage {
    guard let source = CGImageSourceCreateWithURL(file as CFURL, nil),
          CGImageSourceGetType(source) as String? == "public.png",
          let image = CGImageSourceCreateImageAtIndex(source, 0, nil), image.width > 0 else {
        throw Failure("Expected a readable PNG")
    }
    return image
}

func render(_ image: CGImage, slice: CGRect, width: Int, height: Int, to path: URL) throws {
    guard let space = CGColorSpace(name: CGColorSpace.sRGB) else { throw Failure("Cannot create sRGB") }
    guard let panel = image.cropping(to: slice),
          let canvas = CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
                                 bytesPerRow: 0, space: space, bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)
    else { throw Failure("Cannot create panel") }
    // Draw only this slice, centered and scaled to fill. Flatten alpha onto white.
    let bounds = CGRect(x: 0, y: 0, width: width, height: height)
    canvas.setFillColor(CGColor(gray: 1, alpha: 1))
    canvas.fill(bounds)
    let scale = max(bounds.width / slice.width, bounds.height / slice.height)
    let size = CGSize(width: slice.width * scale, height: slice.height * scale)
    canvas.interpolationQuality = .high
    canvas.draw(panel, in: CGRect(x: (bounds.width - size.width) / 2,
                                 y: (bounds.height - size.height) / 2, width: size.width, height: size.height))
    try save(canvas, to: path)
}

func writePNG(_ output: CGImage, to path: URL) throws {
    let bytes = NSMutableData()
    guard let writer = CGImageDestinationCreateWithData(bytes, "public.png" as CFString, 1, nil)
    else { throw Failure("Cannot create PNG") }
    CGImageDestinationAddImage(writer, output, nil)
    guard CGImageDestinationFinalize(writer) else { throw Failure("Cannot encode PNG") }
    try (bytes as Data).write(to: path, options: .withoutOverwriting)
}

func flatten(_ file: URL, _ directory: URL) throws -> [String: Any] {
    let path = directory.appendingPathComponent(file.lastPathComponent)
    guard !FileManager.default.fileExists(atPath: path.path) else {
        throw Failure("Use a fresh output directory")
    }
    let image = try readPNG(file)
    let bounds = CGRect(x: 0, y: 0, width: image.width, height: image.height)
    try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
    try render(image, slice: bounds, width: image.width, height: image.height, to: path)
    return ["file": path.path, "width": image.width, "height": image.height]
}

func crop(_ file: URL, _ directory: URL, _ device: String, _ prefix: String) throws -> [String: Any] {
    guard let (width, height) = presets[device],
          !prefix.isEmpty, !prefix.contains("/"), !prefix.contains("\\") else {
        throw Failure("Choose a supported device and a plain filename prefix")
    }
    let image = try readPNG(file)
    guard image.width >= 3 else { throw Failure("Expected a three-panel PNG") }
    let fs = FileManager.default
    let paths = (1...3).map { directory.appendingPathComponent("\(prefix)-0\($0).png") }
    guard !paths.contains(where: { fs.fileExists(atPath: $0.path) }) else {
        throw Failure("Panel already exists. Use a fresh directory or prefix.")
    }
    try fs.createDirectory(at: directory, withIntermediateDirectories: true)
    var outputs = [[String: Any]]()
    for (index, path) in paths.enumerated() {
        let x = index * (image.width / 3)
        let w = index == 2 ? image.width - x : image.width / 3
        let slice = CGRect(x: x, y: 0, width: w, height: image.height)
        try render(image, slice: slice, width: width, height: height, to: path)
        outputs.append(["file": path.path, "width": width, "height": height])
    }
    return ["input": file.path, "device": device, "outputs": outputs]
}

// A plan is specific to one device and locale. All source paths are workspace-relative.
struct Panel: Codable, Equatable {
    let source: String
    let caption: String
    let artwork: String?
}
struct Style: Codable, Equatable {
    let background: String
    let foreground: String
    let titleSize: Int
}
struct Plan: Codable {
    let device: String
    let locale: String
    let style: Style
    let panels: [Panel]
}
struct Asset: Codable {
    let panel: Panel
    let sourceHash: String
    let artworkHash: String?
    let output: String
    let outputHash: String
}
struct Revision: Codable {
    let id: String
    let device: String
    let locale: String
    let style: Style
    let assets: [Asset]
    let sheet: String
}

func digest(_ file: URL) throws -> String {
    SHA256.hash(data: try Data(contentsOf: file)).map { String(format: "%02x", $0) }.joined()
}

func color(_ hex: String) throws -> CGColor {
    guard hex.count == 7, hex.first == "#", let rgb = UInt32(hex.dropFirst(), radix: 16) else {
        throw Failure("Use #RRGGBB colors")
    }
    return CGColor(red: CGFloat(rgb >> 16) / 255, green: CGFloat((rgb >> 8) & 255) / 255,
                   blue: CGFloat(rgb & 255) / 255, alpha: 1)
}

func surface(_ width: Int, _ height: Int) throws -> CGContext {
    guard let space = CGColorSpace(name: CGColorSpace.sRGB),
          let ctx = CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
                              bytesPerRow: 0, space: space, bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)
    else { throw Failure("Cannot create canvas") }
    ctx.interpolationQuality = .high
    return ctx
}

func save(_ ctx: CGContext, to file: URL) throws {
    guard let image = ctx.makeImage() else { throw Failure("Empty canvas") }
    try writePNG(image, to: file)
}

func composePanel(_ image: CGImage, caption: String, style: Style,
                  size: (Int, Int), artwork: Bool, to file: URL) throws {
    let (width, height) = size
    let box = CGRect(x: 0, y: 0, width: width, height: height)
    let ctx = try surface(width, height)
    ctx.setFillColor(try color(style.background))
    ctx.fill(box)
    if artwork {
        guard image.width == width, image.height == height else {
            throw Failure("Precomposed artwork must match the final dimensions")
        }
        ctx.draw(image, in: box)
    } else {
        let font = CTFontCreateUIFontForLanguage(.emphasizedSystem, CGFloat(style.titleSize), nil)
        guard let font, !caption.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            throw Failure("Each generated panel needs a caption")
        }
        let text = NSAttributedString(string: caption, attributes: [
            NSAttributedString.Key(kCTFontAttributeName as String): font,
            NSAttributedString.Key(kCTForegroundColorAttributeName as String): try color(style.foreground)
        ])
        let setter = CTFramesetterCreateWithAttributedString(text)
        let bounds = CGRect(x: box.width * 0.075, y: box.height * 0.80,
                            width: box.width * 0.85, height: box.height * 0.16)
        let frame = CTFramesetterCreateFrame(setter, CFRange(), CGPath(rect: bounds, transform: nil), nil)
        guard CTFrameGetVisibleStringRange(frame).length == text.length else {
            throw Failure("Caption overflows. Shorten it or reduce titleSize.")
        }
        CTFrameDraw(frame, ctx)
        let factor = min(box.width * 0.9 / CGFloat(image.width), box.height * 0.74 / CGFloat(image.height))
        let w = CGFloat(image.width) * factor
        let h = CGFloat(image.height) * factor
        ctx.draw(image, in: CGRect(x: (box.width - w) / 2, y: box.height * 0.04, width: w, height: h))
    }
    try save(ctx, to: file)
}

func studioSet(_ root: URL, planURL: URL, only: String?, inspect: Bool) throws -> [String: Any] {
    let fs = FileManager.default
    let base = root.standardizedFileURL.resolvingSymlinksInPath()
    func inside(_ name: String) throws -> URL {
        let parts = name.components(separatedBy: "/")
        guard !parts.contains(where: { ["", ".", ".."].contains($0) }) else {
            throw Failure("Use relative workspace paths")
        }
        var result = base
        for part in parts {
            result.appendPathComponent(part)
            if (try? fs.destinationOfSymbolicLink(atPath: result.path)) != nil {
                throw Failure("Symlinks are unsupported inside a workspace")
            }
        }
        return result
    }
    let decoder = JSONDecoder()
    let plan = try decoder.decode(Plan.self, from: Data(contentsOf: planURL))
    guard let size = presets[plan.device], (1...10).contains(plan.panels.count),
          (24...240).contains(plan.style.titleSize),
          plan.locale.range(of: "^[A-Za-z0-9]+(-[A-Za-z0-9]+)*$", options: .regularExpression) != nil
    else { throw Failure("Check device, locale, titleSize and panel count") }
    let lock = try inside(".compose-lock")
    if !inspect { try fs.createDirectory(at: lock, withIntermediateDirectories: false) }
    defer { if !inspect { try? fs.removeItem(at: lock) } }
    let manifest = try inside("manifest.json")
    let original = try Data(contentsOf: manifest)
    guard var json = try JSONSerialization.jsonObject(with: original) as? [String: Any],
          let version = json["version"] as? Int, [1, 2].contains(version),
          version == 1 || json["revisions"] is [[String: Any]]
    else { throw Failure("Unrecognized manifest") }
    var history = json["revisions"] as? [[String: Any]] ?? []
    let last = history.last { $0["locale"] as? String == plan.locale && $0["device"] as? String == plan.device }
    let prior = try last.map { try decoder.decode(Revision.self, from: encoded($0)) }
    let selected = only.flatMap(Int.init)
    if only != nil {
        guard let selected, (1...plan.panels.count).contains(selected),
              prior?.style == plan.style, prior?.assets.count == plan.panels.count else {
            throw Failure("Single-panel updates require a matching set, style and valid 1-based position")
        }
    }
    func current(_ asset: Asset, _ panel: Panel) throws -> Bool {
        guard panel == asset.panel, prior?.style == plan.style else { return false }
        let source = try inside(panel.source)
        let output = try inside(asset.output)
        let artwork = try panel.artwork.map(inside)
        guard (try? digest(source)) == asset.sourceHash, (try? digest(output)) == asset.outputHash else {
            return false
        }
        if let artwork { return (try? digest(artwork)) == asset.artworkHash && asset.artworkHash != nil }
        return asset.artworkHash == nil
    }
    var stale = [Int]()
    for (i, panel) in plan.panels.enumerated() {
        if let prior, prior.assets.indices.contains(i), try current(prior.assets[i], panel) { continue }
        stale.append(i + 1)
    }
    if inspect {
        return ["stale": stale, "countChanged": prior?.assets.count != plan.panels.count,
                "revision": prior?.id ?? "", "sheet": prior?.sheet ?? ""]
    }
    if let selected, stale.contains(where: { $0 != selected }) {
        throw Failure("Other panels are stale. Review the plan before regenerating this set.")
    }
    let id = UUID().uuidString
    let folder = "panels/\(plan.device)/\(plan.locale)/\(id)"
    let destination = try inside(folder)
    try fs.createDirectory(at: destination.deletingLastPathComponent(), withIntermediateDirectories: true)
    try fs.createDirectory(at: destination, withIntermediateDirectories: false)
    var committed = false
    defer { if !committed { try? fs.removeItem(at: destination) } }
    let thumbnailHeight = 480
    let thumbnailWidth = thumbnailHeight * size.0 / size.1
    let sheet = try surface((thumbnailWidth + 8) * plan.panels.count + 8, thumbnailHeight + 16)
    sheet.setFillColor(CGColor(gray: 0.5, alpha: 1))
    sheet.fill(CGRect(x: 0, y: 0, width: sheet.width, height: sheet.height))
    var assets = [Asset]()
    for (i, panel) in plan.panels.enumerated() {
        let relative = folder + "/panel-\(i + 1).png"
        let file = try inside(relative)
        let source = try inside(panel.source)
        let artwork = try panel.artwork.map(inside)
        let sourceHash = try digest(source)
        let artHash = try artwork.map(digest)
        if let selected, selected != i + 1, let prior {
            try fs.copyItem(at: inside(prior.assets[i].output), to: file)
        } else {
            if let prior, prior.assets.indices.contains(i), let artHash {
                let old = prior.assets[i]
                if old.artworkHash == artHash && (old.sourceHash != sourceHash ||
                   old.panel.caption != panel.caption || prior.style != plan.style) {
                    throw Failure("Refresh precomposed artwork after a source, caption or style change")
                }
            }
            let capture = try readPNG(source)
            let input = try artwork.map(readPNG) ?? capture
            try composePanel(input, caption: panel.caption, style: plan.style,
                             size: size, artwork: artwork != nil, to: file)
        }
        sheet.draw(try readPNG(file), in: CGRect(x: 8 + i * (thumbnailWidth + 8), y: 8,
                                                width: thumbnailWidth, height: thumbnailHeight))
        let asset = Asset(panel: panel, sourceHash: sourceHash, artworkHash: artHash,
                          output: relative, outputHash: try digest(file))
        assets.append(asset)
    }
    let sheetPath = "review/\(id).png"
    try fs.createDirectory(at: inside("review"), withIntermediateDirectories: true)
    let sheetFile = try inside(sheetPath)
    try save(sheet, to: sheetFile)
    defer { if !committed { try? fs.removeItem(at: sheetFile) } }
    let revision = Revision(id: id, device: plan.device, locale: plan.locale, style: plan.style,
                            assets: assets, sheet: sheetPath)
    let entry = try JSONSerialization.jsonObject(with: JSONEncoder().encode(revision))
    guard let record = entry as? [String: Any], try Data(contentsOf: manifest) == original else {
        throw Failure("Manifest changed during composition")
    }
    history.append(record)
    json["version"] = 2
    json["revisions"] = history
    try encoded(json).write(to: manifest, options: .atomic)
    committed = true
    return record
}

func run(_ args: [String]) async throws -> [String: Any] {
    let defaults = ["scaffold": "", "compose": "", "status": "", "scrape": "/scraped", "flatten": "/opaque", "crop": "/panels"]
    guard let command = args.first, let suffix = defaults[command] else { throw Failure(usage) }
    var options = [String: String]()
    var allowed = ["--output-dir"]
    switch command {
    case "crop": allowed += ["--device", "--prefix", "--input"]
    case "compose": allowed += ["--input", "--panel"]
    case "flatten", "status": allowed.append("--input")
    case "scrape": allowed.append("--url")
    default: break
    }
    var dryRun = false
    var iter = args.dropFirst().makeIterator()
    while let flag = iter.next() {
        if command == "scrape", flag == "--dry-run", !dryRun {
            dryRun = true
            continue
        }
        guard allowed.contains(flag), options[flag] == nil, let value = iter.next(),
              !value.isEmpty, !value.hasPrefix("--") else { throw Failure(usage) }
        options[flag] = value
    }
    let directory = URL(fileURLWithPath: options["--output-dir"] ?? ".appstore-screenshots" + suffix)
    if command == "scaffold" { return try scaffold(directory) }
    if let url = options["--url"] { return try await scrape(url, directory, dryRun: dryRun) }
    guard let input = options["--input"] else { throw Failure(usage) }
    let file = URL(fileURLWithPath: input)
    if command == "compose" || command == "status" {
        return try studioSet(directory, planURL: file, only: options["--panel"], inspect: command == "status")
    }
    if command == "flatten" { return try flatten(file, directory) }
    return try crop(file, directory, options["--device"] ?? "iphone",
                    options["--prefix"] ?? "panel")
}

let arguments = Array(CommandLine.arguments.dropFirst())
if arguments.contains("--help") || arguments.contains("-h") {
    print(usage)
} else {
    do {
        let result = try await run(arguments)
        print(String(decoding: try encoded(result), as: UTF8.self))
    } catch {
        FileHandle.standardError.write(Data("studio: \(error)\n".utf8))
        exit(1)
    }
}
