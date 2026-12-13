# Incoming links and outbound URLs

Handle incoming links at the owning scene with `.onOpenURL`. Keep parsing
pure and restrict accepted routes. A valid identifier still needs an
authorization check in the active account before displaying data.

## Parse an exact route

```swift
import Foundation

func bookID(from url: URL) -> UUID? {
  guard let parts = URLComponents(url: url, resolvingAgainstBaseURL: false),
        parts.scheme?.lowercased() == "https",
        parts.host?.lowercased() == "example.com",
        parts.user == nil, parts.password == nil, parts.port == nil,
        parts.query == nil, parts.fragment == nil else { return nil }

  let segments = parts.percentEncodedPath.split(separator: "/", omittingEmptySubsequences: false)
  guard segments.count == 3, segments[0].isEmpty, segments[1] == "books" else {
    return nil
  }
  return UUID(uuidString: String(segments[2]))
}
```

Adapt this grammar to the registered domains, schemes and supported query
parameters. Check associated domains or URL types in the owning target.

- Resolve accepted IDs against the current account and navigate in the
  intended window. If resolution suspends, prevent an earlier result from
  replacing a newer route. For cold launch, wait until account state is ready.
- Ignore or explain malformed incoming links. Never forward a rejected
  incoming URL to the system or trigger a mutation based on a URL alone.
- Use `OpenURLAction` for outbound links. Return `.handled` for an internal
  route, `.systemAction` for an allowed external destination or `.discarded`
  for a rejected URL.

Unit-test the parser with a valid URL, an unexpected host, encoded separators
and extra path components. Check unavailable records, signed-out launch and
repeated delivery while the app is already open.
