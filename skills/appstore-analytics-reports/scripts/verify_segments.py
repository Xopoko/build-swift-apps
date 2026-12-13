"""Verify one Analytics report instance against an independent private inventory."""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import re
import zlib
from pathlib import Path


def verify(inventory, directory):
    data = json.loads(inventory.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or set(data) != {"instance", "segments"}:
        raise ValueError
    entries = data["segments"]
    if not isinstance(data["instance"], str) or not data["instance"].strip():
        raise ValueError
    if not isinstance(entries, list) or not entries or directory.is_symlink():
        raise ValueError
    ids, files = set(), set()
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {"id", "file", "sizeInBytes", "checksum"}:
            raise ValueError
        segment_id, name = entry["id"], entry["file"]
        if not all(isinstance(s, str) and s.strip() for s in (name, segment_id, entry["checksum"])):
            raise ValueError
        if (segment_id in ids or name.casefold() in files or name in (".", "..")
                or re.search(r"[/\\:\x00-\x1f]", name) or type(entry["sizeInBytes"]) is not int
                or entry["sizeInBytes"] <= 0 or not re.fullmatch("[0-9a-fA-F]{32}", entry["checksum"])):
            raise ValueError
        ids.add(segment_id)
        files.add(name.casefold())
    if {p.name for p in directory.iterdir()} != {e["file"] for e in entries}:
        return {"result": "incomplete", "reason": "missing or extra files"}
    rows = 0
    header = None
    for index, entry in enumerate(entries):
        path = directory / entry["file"]
        if path.is_symlink() or not path.is_file():
            raise ValueError
        # The provider checksum covers the original compressed bytes.
        digest = hashlib.md5(usedforsecurity=False)
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
            if stream.tell() != entry["sizeInBytes"] or digest.hexdigest() != entry["checksum"].lower():
                return {"result": "mismatch", "segmentIndex": index}
        with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream, delimiter="\t", strict=True)
            fields = next(reader, None)
            if not fields or len(fields) < 2 or (header is not None and header != fields):
                return {"result": "schema-mismatch", "segmentIndex": index}
            header = fields
            for row in reader:
                if len(row) != len(header):
                    return {"result": "invalid-row", "segmentIndex": index}
                rows += 1
    return {"result": "verified", "segments": len(entries), "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    try:
        result = verify(args.inventory, args.directory)
    except (OSError, EOFError, ValueError, zlib.error, csv.Error):
        result = {"result": "invalid-input", "reason": "check inventory and original gzip TSV files"}
    print(json.dumps(result))
    return int(result["result"] != "verified")


if __name__ == "__main__":
    raise SystemExit(main())
