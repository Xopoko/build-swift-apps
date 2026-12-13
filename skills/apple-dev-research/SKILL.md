---
name: apple-dev-research
description: Find Swift, SwiftUI and Xcode community articles and tutorials with Apple Dev Search.
---

# Community articles

Send only public terms to [Apple Dev Search](https://appledevsearch.com/).
Remove project names, code and identifiers. For SDK contracts and OS
availability check [`DocumentationSearch`](../../shared/xcode-mcp.md#documentation-and-app-localization)
or the target SDK directly. Preserve requests for community sources.

Set `PLUGIN_ROOT` to the installed plugin directory. Use a focused query.

```bash
python3 "$PLUGIN_ROOT/skills/apple-dev-research/scripts/appledevsearch.py" \
  --query 'swift testing -uikit' --limit 5
```

Try `--title-only` for broad topics or `--recent` instead of a query for
the latest articles. If the service fails, use another available source.
Check the article itself for relevance and version assumptions. Link
directly to useful posts and flag techniques that depend on an older SDK.
