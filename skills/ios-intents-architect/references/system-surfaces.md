# App Intents across system surfaces

Choose the smallest action that can complete from the requested surface.
An automation that sends content needs different confirmation and error
handling from an intent that only opens a draft.

| Caller | Check in the app and on the target device |
| --- | --- |
| Shortcuts | Chain input, output type, localized dialog, failure propagation and whether a second run can duplicate a write |
| Siri | Invocation phrases with the application name, ambiguous parameters and authentication while locked |
| Spotlight | Discoverability, indexing and removal of stale or signed-out records |
| Widgets and controls | Target membership, shared data, refreshed content and behavior when the app is closed |

## Execution

On iOS 26+ `supportedModes` controls foreground and background behavior.
On iOS 27+ check [execution targets](https://developer.apple.com/documentation/appintents/intentexecutiontargets)
for an intent or query shared across targets. With a compatible SDK, an
app-process-only intent can declare this member.

```swift
@available(iOS 27, *)
static var allowedExecutionTargets: IntentExecutionTargets { .main }
```

For earlier systems ensure the app target owns app-only work or provide
a durable handoff. A singleton in an extension cannot update a queue in
the app. For long operations check `LongRunningIntent` and
`CancellableIntent` availability. Distinguish cancellation from timeout
and report partial completion before allowing retries.

## Apple Intelligence and Siri

Consult [App Intents updates](https://developer.apple.com/documentation/updates/appintents)
before selecting a schema. Use `SyncableEntity` only for identifiers that
resolve across devices. For sensitive actions on shared records check
`OwnershipProvidingEntity` and permission at execution. Treat developer
preview capabilities separately from shipped integration. Metadata
extraction alone does not demonstrate invocation on a device.
