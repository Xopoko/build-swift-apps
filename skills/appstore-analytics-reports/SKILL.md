---
name: appstore-analytics-reports
description: "Collect and verify App Store Connect Analytics segments, then analyze downloads, acquisition conversion or app engagement."
---

# App Store Connect Analytics

Pin the app, report, period, territory, source, granularity and desired metric.
For supplied files work offline. For crash signatures use
[crash insights](../appstore-crash-insights/SKILL.md), for campaigns use
[Apple Ads](../appstore-ads-operator/SKILL.md).

## Collect one instance at a time

Follow [ASC operations](../../shared/asc/operations.md). Keep reports and
responses including signed segment URLs in private temporary storage outside
the checkout. Check the installed CLI flags. In a private shell run the
relevant reads with umask 077 and a new directory for each download.

```bash
umask 077
work="$(mktemp -d)" || exit 1
asc analytics requests --app "$APP_ID" --paginate --output json
asc analytics view --request-id "$REQUEST" --granularity DAILY --paginate --output json
asc analytics view --request-id "$REQUEST" --instance-id "$INSTANCE" \
  --include-segments --paginate --output json > "$work/details.json"
asc analytics download --request-id "$REQUEST" --instance-id "$INSTANCE" \
  --all-segments --output-dir "$work/files" --output-format json > "$work/receipt.json"
```

Check each exit status before continuing. Choose an active request. If
none exists report the gap. Only for an authorized new request use
`asc analytics request --app "$APP_ID" --access-type ONGOING --reuse-existing`.
A snapshot has different coverage. Never delete or replace requests during collection.

## Verify

From the selected instance's full segment listing and the CLI receipt,
map IDs to filenames. Check pagination. Keep the original gzip files.
Write `$work/inventory.json` with one entry per expected segment using
Apple's size and hexadecimal MD5, independent of the files on disk.
Example structure with illustrative values only

```json
{"instance":"INSTANCE_ID","segments":[
  {"id":"SEGMENT_ID","file":"part.txt.gz","sizeInBytes":420,"checksum":"0123456789abcdef0123456789abcdef"}
]}
```

Run `python3 scripts/verify_segments.py "$work/inventory.json" "$work/files"`
from this skill. It checks exactly this inventory, sizes, digests and gzip
TSV structure. Stop on nonzero exit, missing metadata or unclear membership.
Re-list the same instance and retry into a fresh private directory when
needed. For supplied files without independent evidence, label any requested
exploration partial and avoid conclusions about totals.

## Interpret

- Check the [report definitions](https://developer.apple.com/documentation/analytics-reports)
  and [corrections](https://developer.apple.com/documentation/analytics-reports/data-completeness-corrections).
  For each report, granularity and activity `Date`, use the full batch
  from the newest `processingDate` containing that date. It replaces
  earlier rows for the same date. Check all its segments first and flag
  dates still within the report's completeness window. Avoid counting
  overlapping snapshots twice.
- Separate first-time downloads, redownloads and installations. For conversion
  state the agreed numerator and eligible denominator, match their dimensions
  and divide comparable totals. Avoid averaging rates or adding unique counts
  across overlapping groups. A zero denominator gives an undefined rate.
- For engagement compare sessions and active devices over equivalent complete
  windows. Report opt-in bias and suppressed or missing cells separately from
  zero. Show absolute changes and percentage points for rates. Avoid causal
  claims from release timing alone.

Report source, date range, coverage, verification counts and aggregate
findings. Keep raw rows, private filenames and download URLs out of output.
