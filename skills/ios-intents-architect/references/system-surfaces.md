# Verify the calling surface

| Surface | Exercise |
| --- | --- |
| Shortcuts | Chain input and output, surface failures, retry a write safely |
| Siri | Disambiguate parameters and check authentication while locked |
| Spotlight | Open a result and remove stale or signed-out records |
| Widgets and controls | Invoke with the app closed and confirm refreshed shared data |

## Execution

Identify the process running the intent and query. A singleton in an
extension cannot reach an app's navigation queue. Use a durable handoff
across processes. For a route handled inside the app, target the intended
scene and consume the route once when ready.

Check [execution targets](https://developer.apple.com/documentation/appintents/intentexecutiontargets)
on iOS 27+ separately from foreground behavior. On older systems confirm
the app owns app-only work. An extracted shortcut alone proves no invocation.
