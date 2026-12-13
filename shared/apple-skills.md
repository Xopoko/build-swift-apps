# On-demand Apple specialists

Select one relevant guide per question. Scope it to the requested target,
files and operation. An audit permits no edits, plan files or automatic
migration. Check SDK availability and deployment minimum.

Use the host's named skill or read `$CODEX_HOME/skills/<name>/SKILL.md`
(default `~/.codex/skills`) and only the needed reference. If absent or
stale, use local examples, SDK declarations, Apple documentation and
project tests. Reserve [setup](../docs/INSTALL.md#apple-specialists)
for explicit installation or diagnosis.

| Task | Apple skill |
| --- | --- |
| Resize and scene migration within scope | `app-resizability` |
| SwiftUI structure, identity, data flow and rendering | `swiftui-specialist` |
| SwiftUI SDK 27 changes and State macro diagnostics | `swiftui-whats-new-27` |
| App Intents, queries and discovery | `app-intents-specialist` |
| App Intents SDK 26/27 execution, schemas and migration | `app-intents-whats-new-27` |
| Instruments CLI and trace inspection | `xctrace` |
| XCTest migration and modernization | `modernize-tests` |
| Live Simulator input | [`device-interaction`](xcode-runtime.md#device-input) |

## SwiftUI documents

Use `building-document-based-swiftui-applications` for formats and lifecycle.
When [migrating](https://developer.apple.com/documentation/swiftui/updating-your-document-based-app),
preserve older targets and files. On copies verify undo registration,
autosave and reopen. A read-only viewer must leave originals intact.

## Xcode security settings

For `audit-xcode-security-settings` compare effective settings and inherited
values by target, configuration and SDK. Separate warnings, static analysis
and [Enhanced Security](https://developer.apple.com/documentation/xcode/enabling-enhanced-security-for-your-app).
Only apply requested changes. Verify builds, diagnostics and affected behavior.
Check signing and privacy independently.

## C bounds safety

Use `adopt-c-bounds-safety` for scoped C code. Check Clang flags and pointer
contracts, including bytes versus element counts. Build the C target and Swift
consumer. Test empty, exact-size and rejected inconsistent inputs.
