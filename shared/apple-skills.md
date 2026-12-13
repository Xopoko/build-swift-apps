# On-demand Apple specialists

Use the relevant installed Apple skill for a matching subtask. Prefer
the host's named skill when available. In Codex the seven optional guides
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

Check [installation and version drift](../docs/INSTALL.md#apple-specialists)
only for setup or a suspected mismatch. If absent or stale, continue with
the local specialist, active SDK, Apple documentation and project tests.
Avoid installing tools during routine app work. Keep live
[device interaction](xcode-runtime.md#device-input) separate.
