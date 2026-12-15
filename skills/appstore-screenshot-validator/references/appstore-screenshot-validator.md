# App Store Screenshot Validator Command Reference

## Filename Cleanup

Replace hidden spaces in output filenames when copying screenshots into the
upload directory. Check for filename collisions before writing the copies.

## Inspect, Strip Alpha, Resize, Convert

Inspect size/alpha/color:

```bash
sips -g pixelWidth -g pixelHeight -g hasAlpha -g space screenshot.png
```

Prefer a fresh opaque capture for sharp UI text. When the user requests
a conversion, work on copies and check the background after removing alpha.
For a PNG on white at its original size, set `STUDIO` to the
[Screenshot Studio script](../../appstore-screenshot-studio/scripts/studio.swift)
and run `xcrun swift "$STUDIO" flatten --input "$PNG" --output-dir "$OUT"`
with a fresh directory. Check for color shifts or white halos on edges.

JPEG conversion is lossy. Only resize matching aspect ratios. For other
ratios, recapture or recompose. `sips -z` takes height then width.

This example prepares one final JPEG from a matching source. Set `height` and
`width` from the same size entry. Omit unneeded conversions
and keep only finished files in `final`. Use a separate name for each screen.

```bash
work_dir="$(mktemp -d)" &&
  final="$work_dir/final" &&
  mkdir "$final" &&
  profile="/System/Library/ColorSync/Profiles/sRGB Profile.icc" &&
  test -r "$profile" &&
  sips -m "$profile" -z "$height" "$width" -s format jpeg input.png --out "$final/01.jpg"
```

## Verify final files

For validation alone point `final` at the chosen existing folder. Stop if
any preparation or validation step fails. Inspect the final copies for
stretching, color changes, missing content and clipping.

```bash
sips -g pixelWidth -g pixelHeight -g hasAlpha -g space -g format "${final:?}"/*
```

## Optional asc integration

Check the installed CLI's device catalog for the upload workflow.

```bash
asc screenshots sizes --output table
asc screenshots sizes --all --output table
```

## ASC Validation

Use the actual device types selected from the size list. For example:

```bash
asc screenshots validate --path "./screenshots/iphone" --device-type "IPHONE_69" --output table
asc screenshots validate --path "./screenshots/ipad" --device-type "IPAD_PRO_3GEN_129" --output table
asc screenshots validate --path "./screenshots/duo" --device-type "IPHONE_DUO" --output table
```

For an authorized upload, set `device_type` to the verified slot and preview
the exact set and version localization.

```bash
asc screenshots upload --version-localization "LOC_ID" --path "$final" --device-type "$device_type" --dry-run --output table
```

Drop `--dry-run` only for a reviewed, authorized upload. For replacement,
include the numeric app ID and preview `--replace --dry-run` first. The
operation can remove remote screenshots. Verify set order and processing
status afterward.
