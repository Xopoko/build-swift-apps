#!/usr/bin/env python3
"""Emit blind routing prompts, or score a host's recorded decisions offline."""

import argparse
import json
from pathlib import Path
import sys


CASES = Path(__file__).parent / "evals/routing.jsonl"


def records(path):
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def decisions(rows, with_guides=False):
    by_id = {}
    for row in rows:
        key = row["id"]
        if key in by_id:
            raise ValueError(f"duplicate id {key}")
        guides = row.get("guides", []) if with_guides else []
        if not isinstance(guides, list) or not all(isinstance(item, str) for item in guides):
            raise ValueError(f"{key}: expected a list of guide names")
        by_id[key] = (row["skill"], set(guides))
    return by_id


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score", type=Path, help='JSONL replies with "id" and "skill"')
    parser.add_argument("--with-guides", action="store_true",
                        help="also check additional specialist guides in annotated cases")
    args = parser.parse_args()
    cases = records(CASES)
    expected = decisions(cases, args.with_guides)
    if not args.score:
        for case in cases:
            print(json.dumps({"id": case["id"], "task": case["task"]}))
        return 0

    try:
        replies = decisions(records(args.score), args.with_guides)
    except (KeyError, ValueError, OSError, TypeError) as error:
        parser.error(str(error))
    annotated = {row["id"] for row in cases if "guides" in row}
    errors = 0
    for key in sorted(expected.keys() | replies.keys()):
        want, guides = expected.get(key, (None, set()))
        got, extras = replies.get(key, (None, set()))
        if key not in replies or key not in expected or got != want:
            print(f"{key}: expected {want!r}, received {got!r}")
            errors += 1
        elif key in annotated and guides != extras:
            print(f"{key}: expected guides {sorted(guides)}, received {sorted(extras)}")
            errors += 1
    print(f"{len(expected)} cases, {errors} discrepancies")
    return int(errors > 0)


if __name__ == "__main__":
    sys.exit(main())
