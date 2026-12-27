import XCTest

// Run in a standalone UI test. The launcher supplies the local catalog and requested paths.
final class Inspect: XCTestCase {
    @MainActor func testRead() throws {
        continueAfterFailure = false
        let app = XCUIApplication(bundleIdentifier: "com.apple.Preferences")
        app.activate()
        guard app.wait(for: .runningForeground, timeout: 8) else { return XCTFail("PREF_NOT_ACTIVE") }

        // A normal inspection compiles an empty allowlist. Only a scoped build
        // recognizes a single instruction in its private test configuration.
        let env = ProcessInfo.processInfo.environment
        let key = env["BSA_CONTROL"] ?? ""
        let goal = env["BSA_GOAL"] ?? ""
        let restoring = env["BSA_PHASE"] == "restore"
        let target = permitted[key] ?? []
        guard key.isEmpty || (target.count == 3 && ["on", "off"].contains(goal)
              && ["apply", "restore"].contains(env["BSA_PHASE"] ?? "")) else {
            return XCTFail("PREF_BAD_PLAN")
        }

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

        func change(_ page: String, verifying: Bool) throws {
            let id = target[1], label = target[2]
            let matches = app.switches.matching(identifier: id)
            let control = matches.firstMatch
            func read() throws -> String {
                let nodes = try snapshot()
                let rightPage = page == "root" ? root(nodes) :
                    (!root(nodes) && nodes.contains { $0.identifier == pageMarker[page] || $0.label == pageMarker[page] })
                guard rightPage, matches.count == 1, control.label == label,
                      control.isEnabled else { throw NSError(domain: "PREF_UNSAFE_SWITCH", code: 1) }
                let states = Set(tree(try control.snapshot()).filter { $0.elementType == .switch }.map(state))
                guard states.count == 1, let value = states.first, value != "unknown" else {
                    throw NSError(domain: "PREF_UNKNOWN_SWITCH", code: 1)
                }
                return value
            }
            let original = try read()
            if verifying {
                guard original == goal else { return XCTFail("PREF_NOT_PERSISTED") }
                print("PREF_VERIFIED|\(key)|\(goal)|END")
                return
            }
            if original == goal {
                guard restoring else { return XCTFail("PREF_CHANGED_BEFORE_TAP") }
                return
            }
            let visible = app.frame.insetBy(dx: 0, dy: 100)
            func reachable() -> Bool {
                let frame = control.frame
                return !frame.isEmpty && visible.contains(CGPoint(x: frame.midX, y: frame.midY))
                    && control.isHittable
            }
            // Short scrolls on the label side avoid overshooting a switch or
            // dragging a slider. Activate only the named accessibility element.
            for _ in 0..<12 {
                if reachable() { break }
                // Offscreen SwiftUI rows may have a zero frame. Compare their
                // order with a visible switch instead of treating zero as "above".
                let frame = control.frame
                let up: Bool
                if frame.isEmpty {
                    let switches = try snapshot().filter { $0.elementType == .switch && !$0.label.isEmpty }
                    guard let goalIndex = switches.firstIndex(where: { $0.identifier == id && $0.label == label }),
                          let anchor = switches.firstIndex(where: {
                              !$0.frame.isEmpty && visible.contains(CGPoint(x: $0.frame.midX, y: $0.frame.midY))
                          }) else { return XCTFail("PREF_SWITCH_OBSTRUCTED") }
                    up = goalIndex > anchor
                } else {
                    up = frame.midY > visible.midY
                }
                let start = app.coordinate(withNormalizedOffset: CGVector(dx: 0.15, dy: up ? 0.68 : 0.32))
                let end = app.coordinate(withNormalizedOffset: CGVector(dx: 0.15, dy: up ? 0.32 : 0.68))
                start.press(forDuration: 0.05, thenDragTo: end, withVelocity: .slow, thenHoldForDuration: 0.2)
            }
            guard try read() == original, reachable() else { return XCTFail("PREF_SWITCH_OBSTRUCTED") }
            // The named switch can span the whole row. Its one unnamed
            // child, when present, is the actual toggle on the trailing edge.
            let nested = control.switches
            guard nested.count <= 1 else { return XCTFail("PREF_AMBIGUOUS_SWITCH") }
            let toggle = nested.count == 1 ? nested.firstMatch : control
            guard toggle.isEnabled, toggle.isHittable, control.frame.intersects(toggle.frame),
                  try read() == original else { return XCTFail("PREF_SWITCH_OBSTRUCTED") }
            toggle.tap()
            let deadline = Date().addingTimeInterval(3)
            // The accessibility row can still cache the old value after
            // the toggle changes. Check the toggle now, then both copies on
            // a freshly opened page before acknowledging the operation.
            while state(try toggle.snapshot()) != goal {
                if Date() >= deadline { return XCTFail("PREF_SWITCH_UNCONFIRMED") }
                Thread.sleep(forTimeInterval: 0.15)
            }
        }

        let nav = app.navigationBars.firstMatch
        func visit(verifying: Bool) throws {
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
            if !key.isEmpty && target[0] == "root" {
                try change("root", verifying: verifying)
                if !verifying {
                    let back = nav.buttons["BackButton"]
                    guard back.exists, back.isHittable else { return XCTFail("PREF_NO_BACK") }
                    back.tap()
                    guard app.buttons["com.apple.settings.developer"].waitForExistence(timeout: 5)
                        else { return XCTFail("PREF_OPEN_ROOT") }
                }
                return
            }
            let rows = nodes.filter { $0.elementType == .cell }
            for row in rows where key.isEmpty {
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
            for id in pages where key.isEmpty || target[0] == id {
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
                if !key.isEmpty { try change(id, verifying: verifying) }
                for node in detail where key.isEmpty {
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
        }
        try visit(verifying: false)
        if !key.isEmpty { try visit(verifying: true) }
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
