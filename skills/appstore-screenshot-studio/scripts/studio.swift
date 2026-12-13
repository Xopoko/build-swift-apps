// Run with xcrun swift studio.swift <command> --help on macOS.
import Foundation
import CoreGraphics
import ImageIO

let usage = """
Usage: xcrun swift studio.swift COMMAND [--output-dir DIR]
  scaffold
  scrape --url APP_STORE_URL [--dry-run]
  flatten --input SCREEN.png
  crop --input COMPOSITE.png [--device iphone|ipad] [--prefix NAME]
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
    let bytes = NSMutableData()
    guard let output = canvas.makeImage(),
          let writer = CGImageDestinationCreateWithData(bytes, "public.png" as CFString, 1, nil)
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
    guard let (width, height) = ["iphone": (1290, 2796), "ipad": (2048, 2732)][device],
          !prefix.isEmpty, !prefix.contains("/"), !prefix.contains("\\") else {
        throw Failure("Choose iphone or ipad and a plain filename prefix")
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

func run(_ args: [String]) async throws -> [String: Any] {
    let defaults = ["scaffold": "", "scrape": "/scraped", "flatten": "/opaque", "crop": "/panels"]
    guard let command = args.first, let suffix = defaults[command] else { throw Failure(usage) }
    var options = [String: String]()
    let allowed = ["--output-dir"] + (command == "crop" ? ["--device", "--prefix", "--input"] :
                                      command == "scrape" ? ["--url"] : command == "flatten" ? ["--input"] : [])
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
