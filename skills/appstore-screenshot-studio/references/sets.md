# Localized screenshot sets

Use a private scaffolded workspace. Keep one plan per device and locale.
Store the positioning, copy constraints and brand direction in config.json.
Copy the approved style into the plan. Save the verified raw PNGs in
sources. Example plan for two panels

```json
{
  "device": "iphone",
  "locale": "de-DE",
  "style": {"background": "#F4F4F4", "foreground": "#112233", "titleSize": 94},
  "panels": [
    {"source": "sources/de-inbox.png", "caption": "Alles im Blick"},
    {"source": "sources/de-search.png", "caption": "Schnell finden"}
  ]
}
```

Run from the parent of .appstore-screenshots. Use `--output-dir` to
select another scaffold root. The input plan path is relative to the
calling directory. PNG paths in the plan are relative to the workspace.
Use one writer at a time.

```bash
PLAN=.appstore-screenshots/de.json
xcrun swift "$STUDIO" compose --input "$PLAN"
xcrun swift "$STUDIO" status --input "$PLAN"
```

The renderer fits uncropped screenshots below a title on an opaque sRGB
canvas. Inspect wrapping, text direction, actual screen content, aspect
ratio and contrast. Each revision has a unique directory, a contact sheet
under review and an entry in manifest.json. The manifest retains previous
sets, including version 1 assets. Keep previous source captures separately
if the exact inputs need to be recoverable.

- For custom layouts add `"artwork": "composites/de-1.png"` to a panel.
  Supply finished full-size art containing the caption. The renderer
  imports it as-is on the background. Match its UI to the source and verify
  the displayed copy manually. Rebuild stale artwork before importing.
- For translation preserve visual style, layout and panel intent. Use
  actual localized captures and short idiomatic titles. Check truncation
  at full size and in the contact sheet. Compose the new locale as a set.
- For a revision change just the requested input or caption. Run `status`.
  Inspect `stale` and `countChanged`. Checks cover SHA-256 of the referenced
  files, output panels and plan changes. Recapture after a UI change.
  A file hash alone cannot detect an app change without a new capture.

For a matching style and panel count, replace only the requested 1-based
position and preserve the other output bytes

```bash
xcrun swift "$STUDIO" compose --input "$PLAN" --panel 2
xcrun swift "$STUDIO" status --input "$PLAN"
```

Stop if another panel is stale. Review the sheet and selected full-size
outputs before passing their paths to [validation](../../appstore-screenshot-validator/SKILL.md).
Do not upload the workspace, contact sheet or prior revisions. These presets
are examples. Check current accepted device slots before planning a set.
