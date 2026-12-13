---
name: appstore-wall-publisher
description: "Submit or update a public Wall of Apps entry via asc apps wall and a GitHub pull request."
---

# Wall of Apps

This publishes to a public GitHub repository. The CLI can fork the project,
push a branch and open a PR through the authenticated `gh` account. Check
`asc apps wall submit --help` and the GitHub identity first.

Preview the exact name, link, icon and proposed change to
`docs/wall-of-apps.json`. Choose one input format.

```bash
asc apps wall submit --app "1234567890" --dry-run
asc apps wall submit --link "https://testflight.apple.com/join/ABCDEFG" --name "My Beta App" --dry-run
```

Proceed only with authorization to publish that entry and open a PR.
Check that any beta invitation link is meant for public use. Replace
`--dry-run` with `--confirm` for the chosen command. Verify the resulting
PR URL and diff, including that unrelated entries are unchanged. If a
request fails after creating a branch or PR, check existing state before
retrying.
