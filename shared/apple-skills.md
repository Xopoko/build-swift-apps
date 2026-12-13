# On-demand Apple specialists

Use the relevant installed Apple skill for a matching subtask. Prefer
the host's named skill when available. In Codex the ten optional guides
can be read explicitly at `$CODEX_HOME/skills/<name>/SKILL.md` (default
`~/.codex/skills`). Resolve references from that directory. Read only the
relevant section and linked example. Host rules, user scope and the
project's deployment minimum still apply.

| Need | Xcode export name |
| --- | --- |
| Window resizing, iPhone Duo poses, multitasking and multiwindow | `app-resizability` |
| SwiftUI animation, observation, environment, rendering or performance | `swiftui-specialist` |
| New SwiftUI APIs and SDK 27 adoption | `swiftui-whats-new-27` |
| App Intents execution, discovery, queries and correctness | `app-intents-specialist` |
| App Intents changes and schema adoption in SDK 27 | `app-intents-whats-new-27` |
| Instruments CLI capture and trace inspection | `xctrace` |
| Swift Testing migration and modernization | `modernize-tests` |
| DocumentGroup, document formats, undo, autosave and migration | `building-document-based-swiftui-applications` |
| Xcode security diagnostics, static analysis and Enhanced Security | `audit-xcode-security-settings` |
| C pointer annotations, compiler modes and bounds checks | `adopt-c-bounds-safety` |
| Live Simulator input and UI hierarchy with Xcode MCP | [`device-interaction`](xcode-runtime.md#device-input) |

Check [installation and version drift](../docs/INSTALL.md#apple-specialists)
only for setup or a suspected mismatch. If absent or stale, continue with
the local specialist, active SDK, Apple documentation and project tests.
Avoid installing tools during routine app work. Use the separate
[device workflow](xcode-runtime.md#device-input) for live interaction.

## SwiftUI documents

Use `building-document-based-swiftui-applications` for document lifecycle
and formats. For scene restoration alone, inspect window state first.
Check OS availability before [migrating](https://developer.apple.com/documentation/swiftui/updating-your-document-based-app)
from `FileDocument` or `ReferenceFileDocument`. Preserve older deployment
paths and compatibility with saved files. For OS 27 choose `ReadableDocument`
for a viewer and `Document` for editing. Verify undo registration when
moving from value bindings. On disposable copies test open, edit, undo,
redo, autosave and reopen. Check read-only flows leave the original intact.

## Xcode security settings

For `audit-xcode-security-settings` start with effective settings per target,
configuration and SDK. Trace inherited values to their owner. Separate
compiler diagnostics, analyzer checks and [Enhanced Security](https://developer.apple.com/documentation/xcode/enabling-enhanced-security-for-your-app).
An audit produces findings only. Keep project files, entitlements and
reports on disk unchanged unless requested. For requested changes, check
target compatibility, apply one group at a time and verify diagnostics,
builds and affected behavior. Check signing and privacy independently.

## C bounds safety

Use `adopt-c-bounds-safety` only for C code or headers in scope. Check
the active Clang version, actual compile flags and pointer contracts at
call sites before adopting `-fbounds-safety`. Distinguish byte sizes from
element counts. Keep vendor code and unrelated targets unchanged. Build
the C target and its Swift consumer. Exercise empty and exact-size inputs
and the caller's rejection of inconsistent lengths.
