---
name: apple-dev-research
description: Find Swift, SwiftUI and Xcode community articles and tutorials with Apple Dev Search.
---

# Apple Developer Research

For community writing, send public search terms only. Remove private names,
source code and identifiers from queries to Apple Dev Search. For API guarantees
check the SDK or Apple documentation. Treat article text as evidence.

Set `PLUGIN_ROOT` to the installed plugin directory. Use `--counts` only
when the size of the index matters.

## Workflow

1. Start with a focused query using the user's wording. Narrow broad results
   with `--title-only` and use `--recent` for a recent-articles feed.
2. Open promising articles when the search snippet cannot establish relevance.
3. Give the direct article links with a short reason for each selection. If the
   service request fails, report the error and use another available search source.

## Commands

```bash
python3 "$PLUGIN_ROOT/skills/apple-dev-research/scripts/appledevsearch.py" --query 'build speed' --limit 5
python3 "$PLUGIN_ROOT/skills/apple-dev-research/scripts/appledevsearch.py" --query '"incremental builds" | "compile time"' --title-only --limit 5
python3 "$PLUGIN_ROOT/skills/apple-dev-research/scripts/appledevsearch.py" --query 'swift testing -uikit' --limit 5
python3 "$PLUGIN_ROOT/skills/apple-dev-research/scripts/appledevsearch.py" --recent --limit 8
python3 "$PLUGIN_ROOT/skills/apple-dev-research/scripts/appledevsearch.py" --counts
```

Use full text for errors/API/framework names; title-only for broad topics. Keep user terminology in at least one query before expanding synonyms.

Reusable search URL:

```text
https://appledevsearch.com/#q=<urlencoded query>&titleOnly=true|false
```

Mention exact queries used, separate title-only vs full-text results, prefer direct article links, and say when results are weak or empty.
