#!/usr/bin/env python3
"""Summarize interval metrics from an Instruments trace or offline frame data.

Subcommands:
  toc     List runs and exportable table schemas of a .trace.
  table   Export one schema table and summarize one explicit column.
  frames  Summarize frame intervals or presentation timestamps from a file.

Only the Python standard library is used. A trace is read with
`xcrun xctrace export`. Pass --xml to read a saved export offline.
"""

import argparse
import json
import math
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

UNITS_NS = {"ns": 1.0, "us": 1e3, "ms": 1e6, "s": 1e9}
# Engineering types whose raw values are nanoseconds in xctrace XML exports.
TIME_TYPES = {"duration", "start-time", "event-time", "duration-on-core", "duration-waiting"}
PRIVATE_INFO = {"name", "uuid"}


class InputError(ValueError):
    pass


def parse_time(text):
    match = re.fullmatch(r"\s*([0-9]+(?:\.[0-9]+)?)\s*(ns|us|ms|s)\s*", text or "")
    if not match:
        raise argparse.ArgumentTypeError(f"expected a time with a unit (ns, us, ms, s): {text!r}")
    return float(match[1]) * UNITS_NS[match[2]]


def percentile(ordered, pct):
    """Nearest-rank percentile of an ascending list."""
    rank = max(1, math.ceil(pct / 100 * len(ordered)))
    return ordered[rank - 1]


def summarize(values, scale=1.0, budgets=()):
    if not values:
        raise InputError("no samples")
    ordered = sorted(v / scale for v in values)
    total = math.fsum(ordered)
    stats = {"count": len(ordered), "total": total, "min": ordered[0], "mean": total / len(ordered),
             "median": percentile(ordered, 50), "p95": percentile(ordered, 95),
             "p99": percentile(ordered, 99), "worst": ordered[-1]}
    if budgets:
        stats["over_budget"] = {format_number(b): sum(v > b for v in ordered) for b in budgets}
    return stats


def format_number(value):
    return f"{value:.3f}".rstrip("0").rstrip(".") if isinstance(value, float) else str(value)


def cautions(count):
    notes = []
    if count < 100:
        notes.append("fewer than 100 samples: p99 equals the worst sample")
    elif count < 1000:
        notes.append("fewer than 1000 samples: p99 rests on few samples")
    return notes


def xctrace_export(trace, *query, timeout=600):
    with tempfile.TemporaryDirectory() as temp:
        out = Path(temp) / "export.xml"
        command = ["xcrun", "xctrace", "export", "--input", str(trace), "--output", str(out), *query]
        try:
            proc = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            raise InputError(f"xctrace export timed out after {timeout}s; narrow the query") from None
        if proc.returncode != 0 or not out.is_file():
            detail = (proc.stderr or proc.stdout).strip().splitlines()[-1:] or ["no output"]
            raise InputError(f"xctrace export failed ({proc.returncode}): {detail[0]}")
        return ET.parse(out).getroot()


def read_toc(root):
    if root.tag != "trace-toc":
        raise InputError("not an xctrace table of contents")
    runs = []
    for run in root.findall("run"):
        info = run.find("info")
        summary = info.find("summary") if info is not None else None
        device = info.find("target/device") if info is not None else None
        tables = {}
        for table in run.findall("data/table"):
            attrs = {k: v for k, v in table.attrib.items()
                     if k not in {"schema", "documentation", "swift-table"} and len(v) <= 80}
            key = table.get("schema", "?") + "".join(f' {k}="{v}"' for k, v in sorted(attrs.items()))
            tables[key] = tables.get(key, 0) + 1
        fields = ("template-name", "duration", "end-reason", "recording-mode", "time-limit")
        runs.append({
            "number": run.get("number"),
            "summary": {f: summary.findtext(f) for f in fields if summary is not None and summary.findtext(f)},
            "device": {k: v for k, v in (device.attrib if device is not None else {}).items()
                       if k not in PRIVATE_INFO},
            "tables": tables,
        })
    if not runs:
        raise InputError("table of contents has no runs")
    return runs


def resolve(element, ids):
    seen = set()
    while element is not None and element.get("ref") is not None:
        ref = element.get("ref")
        if ref in seen or ref not in ids:
            raise InputError(f"unresolved reference {ref!r}")
        seen.add(ref)
        element = ids[ref]
    return element


def read_table(root, schema):
    """Return (columns, rows) where each row maps mnemonic to a resolved element or None."""
    if root.tag != "trace-query-result":
        raise InputError("not an xctrace query result")
    nodes = [n for n in root.findall("node") if n.find("schema") is not None]
    if schema:
        nodes = [n for n in nodes if n.find("schema").get("name") == schema]
    if len(nodes) != 1:
        raise InputError(f"expected one table, found {len(nodes)}; narrow with --run or --table-attr")
    node = nodes[0]
    columns = [(c.findtext("mnemonic"), c.findtext("name"), c.findtext("engineering-type"))
               for c in node.find("schema").findall("col")]
    if not columns or any(not m for m, _, _ in columns):
        raise InputError("schema has no usable columns")
    ids = {e.get("id"): e for e in node.iter() if e.get("id") is not None}
    rows = []
    for index, row in enumerate(node.findall("row"), 1):
        cells = list(row)
        if len(cells) != len(columns):
            raise InputError(f"row {index} has {len(cells)} cells for {len(columns)} columns")
        values = {}
        for (mnemonic, _, _), cell in zip(columns, cells):
            cell = resolve(cell, ids)
            values[mnemonic] = None if cell.tag == "sentinel" else cell
        rows.append(values)
    return node.find("schema").get("name"), columns, rows


def cell_text(cell):
    return "" if cell is None else (cell.text or "").strip()


def cell_matches(cell, expected, contains):
    if cell is None:
        return False
    texts = {cell.get("fmt") or "", cell_text(cell)}
    return any(expected in t for t in texts) if contains else expected in texts


def parse_attr(text):
    match = re.fullmatch(r'([A-Za-z0-9_-]+)=([^"]*)', text)
    if not match:
        raise argparse.ArgumentTypeError(f"expected KEY=VALUE without quotes: {text!r}")
    return match[1], match[2]


def parse_where(text):
    match = re.fullmatch(r"([A-Za-z0-9_-]+)(=|~)(.*)", text)
    if not match:
        raise argparse.ArgumentTypeError(f"expected COLUMN=VALUE or COLUMN~TEXT: {text!r}")
    return match[1], match[2] == "~", match[3]


def table_metrics(args):
    if args.xml:
        root = ET.parse(args.xml).getroot()
    else:
        xpath = f'/trace-toc/run[@number="{args.run}"]/data/table[@schema="{args.schema}"]'
        for key, value in args.table_attr:
            xpath = xpath[:-1] + f' and @{key}="{value}"]'
        root = xctrace_export(args.trace, "--xpath", xpath)
    schema, columns, rows = read_table(root, args.schema)
    types = {m: t for m, _, t in columns}
    needed = [args.column, *(w[0] for w in args.where), *([args.time_column] if args.window else []),
              *([args.group_by] if args.group_by else [])]
    missing = [c for c in needed if c not in types]
    if missing:
        names = ", ".join(f"{m} ({n})" for m, n, _ in columns)
        raise InputError(f"unknown column {missing[0]!r}; columns: {names}")
    if not rows:
        raise InputError(f"{schema}: table has no rows")
    selected = [r for r in rows if all(cell_matches(r[c], v, contains) for c, contains, v in args.where)]
    if args.window:
        if types[args.time_column] not in TIME_TYPES:
            raise InputError(f"{args.time_column} is not a time column")
        start, end = args.window
        selected = [r for r in selected if r[args.time_column] is not None and
                    start <= float(cell_text(r[args.time_column])) < end]
    if not selected:
        raise InputError(f"{schema}: no rows match the filters")
    incomplete = sum(r[args.column] is None for r in selected)
    if incomplete:
        raise InputError(f"{schema}: {incomplete} of {len(selected)} rows lack {args.column}")
    is_time = types[args.column] in TIME_TYPES
    unit = args.unit if is_time else types[args.column]
    scale = UNITS_NS[args.unit] if is_time else 1.0
    groups = {}
    for row in selected:
        try:
            value = float(cell_text(row[args.column]))
        except ValueError:
            raise InputError(f"{args.column} is not numeric: {cell_text(row[args.column])!r}") from None
        if not math.isfinite(value) or value < 0:
            raise InputError(f"{args.column} has an invalid value: {value}")
        key = (row[args.group_by].get("fmt") or cell_text(row[args.group_by])) if args.group_by and \
            row[args.group_by] is not None else "all"
        groups.setdefault(key, []).append(value)
    if args.budget and not is_time:
        raise InputError("--budget applies to time columns only")
    budgets = args.budget
    report = {"schema": schema, "column": args.column, "unit": unit, "rows": len(rows),
              "selected": len(selected), "groups": {k: summarize(v, scale, budgets) for k, v in sorted(groups.items())}}
    if not is_time:
        report["note"] = f"raw {types[args.column]} values; --unit applies to time columns only"
    return report


def scaled(value, unit, where):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InputError(f"{where}: not a number: {value!r}")
    try:
        result = float(value) * UNITS_NS[unit]
    except OverflowError:
        result = math.inf
    if not math.isfinite(result):
        raise InputError(f"{where}: non-finite value after scaling to ns")
    return result


def json_numbers(text, path):
    def reject(constant):
        raise InputError(f"JSON constant {constant} is not allowed")

    try:
        node = json.loads(text, parse_constant=reject)
    except json.JSONDecodeError as error:
        raise InputError(f"invalid JSON: {error}") from None
    for key in filter(None, path.split(".")):
        if isinstance(node, dict) and key in node:
            node = node[key]
        elif isinstance(node, list) and re.fullmatch(r"[0-9]+", key) and int(key) < len(node):
            node = node[int(key)]
        else:
            raise InputError(f"JSON path {path!r}: missing {key!r}")
    if not isinstance(node, list):
        raise InputError(f"JSON path {path!r} is not an array")
    return node


def frame_metrics(args):
    text = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
    values = []
    if args.json_path is not None:
        numbers = json_numbers(text, args.json_path)
        values = [scaled(v, args.unit, f"{args.json_path}[{i}]") for i, v in enumerate(numbers)]
    elif args.strict_lines:
        for line_no, line in enumerate(text.splitlines(), 1):
            token = line.strip()
            if not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?", token):
                raise InputError(f"line {line_no}: expected exactly one number: {line!r}")
            values.append(scaled(float(token), args.unit, f"line {line_no}"))
    else:
        for line_no, line in enumerate(text.splitlines(), 1):
            for token in filter(None, re.split(r"[\s,;]+", line.split("#", 1)[0])):
                try:
                    value = float(token)
                except ValueError:
                    raise InputError(f"line {line_no}: not a number: {token!r}") from None
                values.append(scaled(value, args.unit, f"line {line_no}"))
    if args.timestamps:
        if len(values) < 2:
            raise InputError("need at least two timestamps")
        values = [b - a for a, b in zip(values, values[1:])]
        if not all(map(math.isfinite, values)):
            raise InputError("timestamp difference overflows")
    if not values:
        raise InputError("no frame intervals")
    if any(v <= 0 for v in values):
        raise InputError("frame intervals must be positive; check order, duplicates and units")
    if args.expect_count is not None and len(values) != args.expect_count:
        raise InputError(f"expected {args.expect_count} intervals, found {len(values)}")
    stats = summarize(values, UNITS_NS["ms"], args.budget)
    stats["frames_per_second"] = len(values) / (math.fsum(values) / 1e9)
    return {"source": "frames", "unit": "ms", "groups": {"all": stats}}


def print_report(report):
    unit = report["unit"]
    title = f"{report['schema']} {report['column']}" if "schema" in report else "frame intervals"
    print(f"{title} [{unit}]")
    if "selected" in report:
        print(f"rows {report['rows']}, selected {report['selected']}")
    for name, stats in report["groups"].items():
        parts = [f"{k} {format_number(v)}" for k, v in stats.items() if k != "over_budget"]
        print(f"{name}: " + ", ".join(parts))
        for budget, count in stats.get("over_budget", {}).items():
            print(f"  over {budget} {unit}: {count}")
        for note in cautions(stats["count"]):
            print(f"  caution: {note}")
    if report.get("note"):
        print(f"note: {report['note']}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    toc = sub.add_parser("toc", help="list runs and table schemas")
    toc_src = toc.add_mutually_exclusive_group(required=True)
    toc_src.add_argument("--trace", type=Path)
    toc_src.add_argument("--xml", type=Path, help="saved `xctrace export --toc` output")
    toc.add_argument("--json", action="store_true")
    table = sub.add_parser("table", help="summarize one column of one schema table")
    src = table.add_mutually_exclusive_group(required=True)
    src.add_argument("--trace", type=Path)
    src.add_argument("--xml", type=Path, help="saved `xctrace export --xpath` output")
    table.add_argument("--schema", required=True, type=lambda text: parse_attr("schema=" + text)[1],
                       help="table schema, for example displayed-surfaces-interval")
    table.add_argument("--run", type=int, default=1)
    table.add_argument("--table-attr", type=parse_attr, action="append", default=[],
                       metavar="KEY=VALUE", help="match a table attribute from the TOC")
    table.add_argument("--column", default="duration", help="metric column mnemonic")
    table.add_argument("--where", type=parse_where, action="append", default=[],
                       help="COLUMN=VALUE exact or COLUMN~TEXT substring on the formatted or raw value")
    table.add_argument("--group-by", help="column mnemonic to group by")
    table.add_argument("--time-column", default="start", help="column for --from and --to")
    table.add_argument("--from", dest="start", type=parse_time, help="window start, for example 2s")
    table.add_argument("--to", dest="end", type=parse_time, help="window end, exclusive")
    table.add_argument("--unit", choices=UNITS_NS, default="ms", help="output unit for time columns")
    frames = sub.add_parser("frames", help="summarize frame intervals or timestamps from a file")
    frames.add_argument("input", help="file with numbers, or - for stdin")
    frames.add_argument("--unit", choices=UNITS_NS, required=True, help="unit of the input values")
    frames.add_argument("--timestamps", action="store_true", help="input is presentation timestamps")
    frames.add_argument("--expect-count", type=int, help="reject unless this many intervals are present")
    shape = frames.add_mutually_exclusive_group()
    shape.add_argument("--strict-lines", action="store_true",
                       help="require exactly one finite number per line, no blanks or comments")
    shape.add_argument("--json-path", metavar="KEYS",
                       help="read a numeric array from JSON at dotted keys; list indexes allowed, '' is the root")
    for command in (table, frames):
        command.add_argument("--budget", type=float, action="append", default=[], metavar="LIMIT",
                             help="count samples above this limit in the output unit; repeatable")
        command.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "toc":
            root = ET.parse(args.xml).getroot() if args.xml else xctrace_export(args.trace, "--toc")
            runs = read_toc(root)
            if args.json:
                print(json.dumps(runs, indent=2))
                return 0
            for run in runs:
                print(f"run {run['number']}: " + ", ".join(f"{k} {v}" for k, v in run["summary"].items()))
                if run["device"]:
                    print("  device: " + ", ".join(f"{k} {v}" for k, v in run["device"].items()))
                for key, count in sorted(run["tables"].items()):
                    print(f"  {key}" + (f" x{count}" if count > 1 else ""))
            return 0
        if args.command == "table":
            if (args.start is None) != (args.end is None):
                parser.error("--from and --to go together")
            args.window = (args.start, args.end) if args.start is not None else None
            if args.window and args.window[0] >= args.window[1]:
                parser.error("--from must precede --to")
            report = table_metrics(args)
        else:
            report = frame_metrics(args)
        print(json.dumps(report, indent=2)) if args.json else print_report(report)
        return 0
    except (InputError, ET.ParseError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
