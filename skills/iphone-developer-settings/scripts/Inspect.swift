import XCTest

// Run in a standalone UI test. The launcher supplies the local catalog and requested paths.
final class Inspect: XCTestCase {
    @MainActor func testRead() throws {
        continueAfterFailure = false
        let app = XCUIApplication(bundleIdentifier: "com.apple.Preferences")
        app.activate()
        guard app.wait(for: .runningForeground, timeout: 8) else { return XCTFail("PREF_NOT_ACTIVE") }

        func tree(_ node: XCUIElementSnapshot) -> [XCUIElementSnapshot] {
            [node] + node.children.flatMap(tree)
        }
        func snapshot() throws -> [XCUIElementSnapshot] {
            let nodes = tree(try app.snapshot())
            guard app.state == .runningForeground,
                  !nodes.contains(where: { [.alert, .sheet].contains($0.elementType) }) else {
                throw NSError(domain: "PREF_BLOCKED", code: 1)
            }
            return nodes
        }
        func root(_ nodes: [XCUIElementSnapshot]) -> Bool {
            let ids = Set(nodes.filter { $0.elementType == .cell }.map { $0.identifier })
            return ids.isSuperset(of: ["UIAGroup.0", "NLC", "METAL_HUD_CONFIG"])
        }
        func state(_ node: XCUIElementSnapshot) -> String {
            switch String(describing: node.value ?? "") {
            case "0": return "off"
            case "1": return "on"
            default: return "unknown"
            }
        }
        func report(_ page: String, _ key: String, _ value: String) {
            print("PREF_ROW|\(page)|\(key)|\(value)|END")
        }

        let nav = app.navigationBars.firstMatch
        guard nav.waitForExistence(timeout: 5) else { return XCTFail("PREF_NO_NAV") }
        var nodes = try snapshot()
        // A previous read may have ended in one of the requested submenus.
        let previous = nav.buttons["BackButton"]
        if !root(nodes), previous.exists, previous.label == "Developer", previous.isHittable,
           pages.compactMap({ pageMarker[$0] }).contains(where: { marker in
               nodes.contains { $0.identifier == marker || $0.label == marker }
           }) {
            previous.tap()
            guard app.cells["UIAGroup.0"].waitForExistence(timeout: 5) else { return XCTFail("PREF_RETURN_FAILED") }
            nodes = try snapshot()
        }
        if !root(nodes) {
            let entry = app.buttons.matching(identifier: "com.apple.settings.developer")
            guard entry.count == 1, entry.firstMatch.isEnabled else { return XCTFail("PREF_OPEN_ROOT") }
            // A floating search field can cover the bottom row even when it is hittable.
            for _ in 0..<5 {
                let frame = entry.firstMatch.frame
                let screen = app.frame
                if frame.midY >= screen.height * 0.18 && frame.midY < screen.height * 0.89 { break }
                if frame.midY < screen.height * 0.18 { app.swipeDown(velocity: .slow) }
                else { app.swipeUp(velocity: .slow) }
            }
            guard entry.firstMatch.isHittable,
                  entry.firstMatch.frame.midY >= app.frame.height * 0.18,
                  entry.firstMatch.frame.midY < app.frame.height * 0.89 else { return XCTFail("PREF_OPEN_ROOT") }
            entry.firstMatch.tap()
            guard app.cells["UIAGroup.0"].waitForExistence(timeout: 5) else { return XCTFail("PREF_NO_UIA") }
            nodes = try snapshot()
        }
        guard root(nodes) else { return XCTFail("PREF_NOT_DEVELOPER") }
        let rows = nodes.filter { $0.elementType == .cell }
        for row in rows {
            let id = row.identifier
            guard catalog.contains(id) else { report("root", "unmapped", "unknown"); continue }
            var value = "present"
            if switchIDs.contains(id) {
                func readSwitch(_ cell: XCUIElementSnapshot) -> String? {
                    // A loaded cell may expose both an outer and a nested switch.
                    let controls = tree(cell).filter { $0.elementType == .switch }
                    let states = Set(controls.map(state))
                    guard states.count == 1, let result = states.first, result != "unknown" else { return nil }
                    return result + (controls.allSatisfy { $0.isEnabled } ? "" : " (disabled)")
                }
                if let observed = readSwitch(row) {
                    value = observed
                } else {
                    let match = app.cells.matching(identifier: id)
                    guard match.count == 1, root(try snapshot()) else { return XCTFail("PREF_AMBIGUOUS_ROW") }
                    value = readSwitch(try match.firstMatch.snapshot()) ?? "unknown"
                }
            } else if ["HANGTRACER_EXTERNAL_CONFIGURE", "PERFORMANCE_TRACE", "NLC", "NCO", "METAL_HUD_CONFIG"].contains(id) {
                value = tree(row).compactMap { ["On":"on","Off":"off","\u{412}\u{43a}\u{43b}.":"on","\u{412}\u{44b}\u{43a}\u{43b}.":"off"][$0.label] }.first ?? "unknown"
            }
            report("root", id, value)
        }
        for id in pages {
            print("PREF_PANEL \(id)")
            let row = app.cells.matching(identifier: id)
            guard root(try snapshot()), row.count == 1, row.firstMatch.switches.count == 0,
                  row.firstMatch.isEnabled, row.firstMatch.buttons["chevron"].exists else {
                return XCTFail("PREF_UNSAFE_PATH")
            }
            // XCTest scrolls an offscreen cell to its computed hit point. Never tap a
            // screen coordinate when a fully visible cell is obstructed.
            if app.frame.insetBy(dx: 0, dy: 110).contains(row.firstMatch.frame) && !row.firstMatch.isHittable {
                return XCTFail("PREF_OBSTRUCTED")
            }
            row.firstMatch.tap()
            guard let marker = pageMarker[id] else { return XCTFail("PREF_MISSING_MARKER") }
            var detail = try snapshot()
            func foundPage() -> Bool {
                !root(detail) && detail.contains { $0.identifier == marker || $0.label == marker }
            }
            if !foundPage() {
                let target = app.descendants(matching: .any).matching(identifier: marker).firstMatch
                _ = target.waitForExistence(timeout: 3)
                detail = try snapshot()
            }
            guard foundPage() else { return XCTFail("PREF_WRONG_PAGE") }
            let back = nav.buttons["BackButton"]
            guard back.exists, back.isHittable else { return XCTFail("PREF_NO_BACK") }
            report(id, "page", "opened")
            for node in detail {
                if node.elementType == .switch && !node.label.isEmpty {
                    let key = safeControls.contains(node.label) ? node.label : "unmapped"
                    report(id, key, state(node) + (node.isEnabled ? "" : " (disabled)"))
                } else if node.elementType == .cell && node.isSelected && ["NLC","L4S_SETTINGS"].contains(id) {
                    report(id, "selected", safeChoices.contains(node.identifier) ? node.identifier : "other")
                } else if node.elementType == .slider && id == "METAL_HUD_CONFIG",
                          let value = node.value as? String, value.range(of: #"^[0-9]{1,3}%$"#, options: .regularExpression) != nil {
                    report(id, "slider", value)
                } else if node.elementType == .cell && ["NCO", "METAL_HUD_CONFIG", "WIRELESS_INSIGHTS_TESTING.0"].contains(id),
                          ["Cellular Cost","Wi-Fi Cost","Location","SIMULATION_MODE"].contains(node.identifier) {
                    let choice = tree(node).first { $0.elementType == .staticText && safeChoices.contains($0.label) }
                    report(id, node.identifier, choice?.label ?? "unknown")
                }
            }
            back.tap()
            guard app.cells["UIAGroup.0"].waitForExistence(timeout: 5), root(try snapshot()) else {
                return XCTFail("PREF_RETURN_FAILED")
            }
        }
        print("PREF_COMPLETE")
    }
}

// Do not return arbitrary labels or text supplied by an account, profile or paired accessory.
private let safeControls: Set<String> = [
    "Cache Buster",
    "Command Buffer and Encoder Count",
    "Disable Timeouts",
    "Enable",
    "Enable App Managed Features",
    "Enable Developer Override",
    "Enable Hang Detection",
    "Enable Performance Trace",
    "Enable Testing Mode",
    "Encoder Time and GPU Timeline",
    "FPS",
    "FPS Graph",
    "Force Installation Instructions",
    "Frame Interval",
    "Frame Interval Graph",
    "Frame Interval Histogram",
    "Frame Number",
    "GPU Time",
    "Game Mode",
    "Layer Scale and Pixel Format",
    "Layer Size and Present Mode",
    "Local Extension Name Matching",
    "Log Metal Performance",
    "Memory",
    "Metal Device",
    "MetalFX",
    "Performance Insights",
    "Prefer 5G Over Wi-Fi",
    "Present Delay",
    "Refresh Rate",
    "Shader Compiler",
    "Show Metal Performance HUD",
    "Simulate Expired Token",
    "Thermal State",
]
private let safeChoices: Set<String> = [
    "100% Loss", "3G", "DSL", "Edge", "High Latency DNS", "LTE", "Very Bad Network",
    "Wi-Fi", "Wi-Fi 802.11ac", "System", "Force Enable", "Force Disable",
    "Default", "Set to Inexpensive", "Set to Expensive", "Top-Right", "Top-Left", "Top-Center",
    "Center-Left", "Centered", "Center-Right", "Bottom-Right", "Bottom-Center", "Bottom-Left", "real"
]

private let pageMarker = [
    "HANGTRACER_EXTERNAL_CONFIGURE": "HANGTRACER_EXTERNAL_HANG_TOGGLE",
    "PERFORMANCE_TRACE": "PERFORMANCE_TRACE_ENABLED",
    "NLC": "Enable", "NCO": "Cellular Cost", "QUICK_SWITCH": "Enable Developer Override",
    "L4S_SETTINGS": "Force Enable", "HOME_EXTENSIONS": "Force Installation Instructions",
    "VideoSubscriberAccountSettings": "Cache Buster", "DEVICE_MANAGEMENT_ESSO": "Enable Testing Mode",
    "APP_MANAGED_FEATURES_DEVELOPER_SETTINGS": "Enable App Managed Features",
    "METAL_HUD_CONFIG": "Show Metal Performance HUD", "WIRELESS_INSIGHTS_TESTING.0": "SIMULATION_MODE"
]
