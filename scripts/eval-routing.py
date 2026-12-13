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


def decisions(rows):
    by_id = {}
    for row in rows:
        key = row["id"]
        if key in by_id:
            raise ValueError(f"duplicate id {key}")
        by_id[key] = row["skill"]
    return by_id


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score", type=Path, help='JSONL replies with "id" and "skill"')
    args = parser.parse_args()
    cases = records(CASES)
    expected = decisions(cases)
    if not args.score:
        for case in cases:
            print(json.dumps({"id": case["id"], "task": case["task"]}))
        return 0

    try:
        replies = decisions(records(args.score))
    except (KeyError, ValueError, OSError, TypeError) as error:
        parser.error(str(error))
    errors = 0
    for key in sorted(expected.keys() | replies.keys()):
        if key not in replies or key not in expected or replies[key] != expected[key]:
            print(f"{key}: expected {expected.get(key)!r}, received {replies.get(key)!r}")
            errors += 1
    print(f"{len(expected)} cases, {errors} discrepancies")
    return int(errors > 0)


if __name__ == "__main__":
    sys.exit(main())
