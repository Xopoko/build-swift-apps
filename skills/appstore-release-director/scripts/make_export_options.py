#!/usr/bin/env python3
"""Create an App Store Connect ExportOptions.plist for xcodebuild -exportArchive."""

from __future__ import annotations

import argparse
import plistlib
from pathlib import Path


def parse_bool(value: str) -> bool:
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "y"}:
        return True
    if normalized in {"0", "false", "no", "n"}:
        return False
    raise argparse.ArgumentTypeError(f"Expected boolean, got {value!r}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle-id", required=True, help="App bundle identifier, e.g. com.example.app")
    parser.add_argument("--profile-name", required=True, help="App Store provisioning profile name")
    parser.add_argument(
        "--additional-profile", action="append", default=[], metavar="BUNDLE_ID=PROFILE",
        help="Profile name or UUID for an extension or other embedded executable (repeatable)",
    )
    parser.add_argument("--team-id", required=True, help="Apple Developer Team ID")
    parser.add_argument("--output", required=True, help="Output ExportOptions.plist path")
    parser.add_argument("--method", default="app-store-connect", help="Export method")
    parser.add_argument("--signing-certificate", default="Apple Distribution", help="Signing certificate label")
    parser.add_argument("--upload-symbols", type=parse_bool, default=True, help="Whether to upload dSYMs")
    parser.add_argument("--strip-swift-symbols", type=parse_bool, default=True, help="Whether to strip Swift symbols")
    args = parser.parse_args()

    profiles = {args.bundle_id.strip(): args.profile_name.strip()}
    if not all((args.bundle_id.strip(), args.profile_name.strip(), args.team_id.strip())):
        parser.error("--bundle-id, --profile-name and --team-id must be nonempty")
    for spec in args.additional_profile:
        bundle_id, _, name = spec.partition("=")
        bundle_id, name = bundle_id.strip(), name.strip()
        if not bundle_id or not name:
            parser.error("--additional-profile expects BUNDLE_ID=PROFILE")
        if bundle_id in profiles:
            parser.error(f"duplicate profile for {bundle_id}")
        profiles[bundle_id] = name

    plist = {
        "destination": "export",
        "method": args.method,
        "manageAppVersionAndBuildNumber": False,
        "provisioningProfiles": profiles,
        "signingCertificate": args.signing_certificate,
        "signingStyle": "manual",
        "stripSwiftSymbols": args.strip_swift_symbols,
        "teamID": args.team_id.strip(),
        "uploadSymbols": args.upload_symbols,
    }

    output = Path(args.output).expanduser().absolute()
    output.parent.mkdir(parents=True, exist_ok=True)
    try:
        with output.open("xb") as fh:
            plistlib.dump(plist, fh, sort_keys=True)
    except FileExistsError:
        parser.error(f"output already exists, choose a fresh path: {output}")

    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
