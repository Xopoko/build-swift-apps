---
name: appstore-aso-auditor
description: "Audit App Store search optimization (ASO), keyword budgets and cross-locale listing gaps."
---

# App Store ASO Auditor

Audit the requested version and locales using supplied metadata or a fresh
pull to a separate directory. Keep the audit read-only. Report the exact
version, primary locale and any unknowns. Avoid assuming that the highest
version directory is the release candidate.

## Local checks

Check `metadata/app-info/<locale>.json` and
`metadata/version/<version>/<locale>.json` against the
[field limits and audit rules](references/aso_rules.md). Flag overflows by
field and locale, including keyword bytes. Separate missing required fields
from fields absent only in the export. For updates, check What's New.

Compare keyword overlap with title and subtitle, repeated terms, separators
and identical lists across locales. Keep brand names and meaningful phrases
intact. Distinguish editorial opportunities from validation failures.

## Optional evidence

- For authorized ASC reads check `asc metadata keywords audit --help` and
  `asc app-tags list --app "APP_ID" --output json`. Tags are classification
  evidence. Their presence does not establish a ranking effect.
- If the project already uses Astro MCP, query tracked terms, suggestions,
  rankings and relevant competitors for the target storefronts. Adding
  tracking changes external state and requires explicit scope.
- For observed acquisition use [verified App Store Analytics](../appstore-analytics-reports/SKILL.md)
  when available. Compare equal complete windows around the listing change
  in the same storefront and traffic source. Flag paid campaigns, featuring
  and concurrent releases. Avoid attributing a change to an individual
  keyword without term-level evidence.
- Label missing or estimated data. Avoid claims about how Apple tokenizes,
  weights or ranks specific terms.

## Report

For each finding give locale, field, evidence, impact and proposed fix.
Include an example revision with its measured budget where useful. Identify
the source, storefront and date of any popularity data. If edits are
requested, re-check the changed fields before any separate sync.
