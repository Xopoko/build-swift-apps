"""Run one local check with scoped Simulator appearance, contrast or Dynamic Type."""
import argparse
import os
import signal
import subprocess
import sys
import uuid


def ui(device, key, *value):
    result = subprocess.run(["xcrun", "simctl", "ui", device, key, *value], text=True,
                            capture_output=True, check=True, timeout=20)
    return result.stdout.strip()


def scoped(device, changes, command):
    original = {key: ui(device, key) for key in changes}
    if any(value in ("", "unknown", "unsupported") for value in original.values()):
        raise ValueError("Cannot determine original Simulator settings")
    touched = []
    failed = []
    try:
        for key, value in changes.items():
            if original[key] != value:
                touched.append(key)
                ui(device, key, value)
                if ui(device, key) != value:
                    raise ValueError(f"Could not verify {key}")
        code = subprocess.run(command, env=dict(os.environ, UDID=device)).returncode
    finally:
        for key in reversed(touched):
            try:
                ui(device, key, original[key])
                if ui(device, key) != original[key]:
                    failed.append(key)
            except (OSError, subprocess.SubprocessError):
                failed.append(key)
        if failed:
            raise ValueError("Restore manually: " + ", ".join(f"{k}={original[k]}" for k in failed))
    return code if code >= 0 else 128 - code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--udid", required=True, type=uuid.UUID)
    parser.add_argument("--appearance", choices=("light", "dark"))
    parser.add_argument("--content-size")
    parser.add_argument("--increase-contrast", choices=("enabled", "disabled"))
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    changes = {key: getattr(args, key) for key in ("appearance", "content_size", "increase_contrast")
               if getattr(args, key)}
    if (len(args.command) < 2 or args.command[0] != "--" or not changes
            or args.content_size in ("increment", "decrement")):
        parser.error("Choose explicit settings and pass -- COMMAND [ARG...]")

    def terminate(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, terminate)
    try:
        return scoped(str(args.udid).upper(), changes, args.command[1:])
    except KeyboardInterrupt:
        return 130
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        print(f"Simulator UI: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
