#!/usr/bin/env python3
"""Run one bundled helper in the current directory. No tool discovery or setup."""

from pathlib import Path
import runpy
import sys


SHARED = Path(__file__).resolve().parent
SKILLS = SHARED.parent / "skills"
TRACE = SKILLS / "apple-performance-benchmark/scripts/trace_metrics.py"
BUILD = SKILLS / "xcode-build-resources/scripts/build_resources.py"
RESULT = SHARED / "xcresult_inspect.py"
# Select only shipped scripts. Keep arguments after -- opaque, including wrapper flags.
COMMANDS = {
    "summary": (RESULT, ("summary", "--brief")),
    "compare": (RESULT, ("compare", "--brief")),
    "attachments": (RESULT, ("attachments", "--brief")),
    "product": (SHARED / "verify_product.py", ("compare", "--brief")),
    "catalog": (SKILLS / "swift-localization/scripts/localization_audit.py", ("--brief",)),
    "sim": (SKILLS / "ios-simulator-debugger/scripts/simulator_status.py", ()),
    "device": (SKILLS / "ios-device-debugger/scripts/device_status.py", ()),
    "developer-settings": (SKILLS / "iphone-developer-settings/scripts/read_settings.py", ()),
    "inspect": (BUILD, ("inspect",)),
    "run": (BUILD, ("run",)),
    "frames": (TRACE, ("frames",)),
    "table": (TRACE, ("table",)),
    "toc": (TRACE, ("toc",)),
    "record": (SHARED / "xctrace_record.py", ()),
    "environment": (SHARED / "swift_toolchain.py", ("--environment",)),
}


def main(args):
    full = args[:1] == ["--full"]
    if full:
        args = args[1:]
    if not args or args[0] not in COMMANDS:
        help_requested = args[:1] in (["-h"], ["--help"])
        print("usage: apple.py [--full] COMMAND [OPTIONS]\n" + " ".join(COMMANDS)
              + "\nRun COMMAND --help for its options.",
              file=sys.stdout if help_requested else sys.stderr)
        return 0 if help_requested else 2
    path, defaults = COMMANDS[args[0]]
    if full:
        defaults = tuple(flag for flag in defaults if flag != "--brief")
    if not path.is_file():
        print(f"Missing packaged helper: {path.name}", file=sys.stderr)
        return 2
    original = sys.argv
    try:
        sys.argv = [str(path), *defaults, *args[1:]]
        runpy.run_path(str(path), run_name="__main__")
    finally:
        sys.argv = original


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
