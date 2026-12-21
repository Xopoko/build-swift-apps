#!/usr/bin/env python3
"""Read-only audit of Apple string resources and, optionally, one built bundle.

Prints one JSON object. Exit 0 means no errors or unknowns, 1 means fail or
incomplete, 2 means invalid invocation. Nothing is written to disk.
"""
from __future__ import annotations

import argparse
import codecs
import json
import os
import plistlib
import re
from collections import namedtuple
from pathlib import Path
from xml.parsers.expat import ExpatError

LIMIT = 64 * 1024 * 1024
SKIP_DIRS = {".git", ".build", ".swiftpm", "DerivedData", "Pods", "Carthage", "SourcePackages",
             "node_modules", "build"}
PRODUCT_DIRS = (".app", ".appex", ".framework", ".xcarchive", ".xcresult", ".dSYM", ".xpc")
NESTED = (".app", ".appex", ".framework", ".bundle", ".xpc")
CATEGORIES = ("zero", "one", "two", "few", "many", "other")
UNFINISHED = {"new", "needs_review", "stale"}
# A hand-maintained subset of CLDR cardinal rules: the categories integer counts can select.
# Fraction-only and large-number categories (such as "many" in fr, es, it, pt and ca), ordinals
# and per-version CLDR changes are not modeled. Other languages are reported as unknown.
PLURALS = {}
for _names, _cats in (
    ("ja ko zh vi th id ms lo my km yue", "other"),
    ("en de nl sv da nb nn no fi et hu tr el bg hi bn fa ur ta te ml mr gu kn pa sw eu ka kk az sq "
     "mn ne af gl is ca it es pt fr fil ky uz hy si am zu", "one other"),
    ("lv", "zero one other"),
    ("cs sk lt hr sr bs ro", "one few other"),
    ("ru uk be pl", "one few many other"),
    ("sl", "one two few other"),
    ("he", "one two other"),
    ("ar", "zero one two few many other"),
):
    for _name in _names.split():
        PLURALS[_name] = set(_cats.split())
# Categories that match exactly one integer, where omitting the number is idiomatic.
EXACT = {("one", lang) for lang in "en de nl sv da nb nn no fi et it es ca el bg hu tr he ar".split()}
EXACT |= {("zero", "ar"), ("two", "ar"), ("two", "he")}
# Short tags for --brief, in LIMITATIONS order.
LIMITATION_TAGS = ["static-files-only", "no-source-scan", "cldr-subset", "implicit-source-key", "no-markup-or-quality",
                   "compiled-variants-normalized", "no-manifest-settings"]
PLACEHOLDER_CODES = {"extra-argument", "argument-type", "missing-argument", "format"}
PACKAGED_CODES = {"built-missing-locale", "built-missing-key", "built-value-differs", "built-format-differs",
                  "uncompiled-catalog"}
LIMITATIONS = [
    "Static files only. Runtime language selection, fallback, rendering, RTL layout and truncation are not checked.",
    "Swift sources, Interface Builder files, custom tables and server copy are not scanned.",
    "Plural checks use an embedded CLDR subset: integer counts in listed languages only. Fraction and "
    "large-number categories, ordinals and CLDR version differences are not checked. Omitting the number "
    "is accepted only in categories that match a single integer, such as English one.",
    "A catalog key without a source-language value is treated as implicit source text unless its "
    "extraction state promises a value. Runtime fallback for missing keys is not inferred.",
    "Markup, escapes, grammar agreement and translation quality are not checked.",
    "Compiled plural and device variants are checked by normalized text, not by per-branch argument type.",
    "Package.swift defaultLocalization and project build settings are not parsed.",
]
SPEC = re.compile(
    r"%(?:%|(?:(?P<pos>\d{1,3})\$)?(?:#@(?P<var>[^@%\s]+)@|[-+#0']*"
    r"(?:(?P<w>\*)(?:(?P<wpos>\d{1,3})\$)?|\d+)?"
    r"(?:\.(?:(?P<p>\*)(?:(?P<ppos>\d{1,3})\$)?|\d*))?"
    r"(?P<len>hh|h|ll|l|q|L|z|t|j)?(?P<conv>[@diouxXDOUfFeEgGaAcCsSp])))")
SET_KEY = re.compile(r"#!SET#!_(.*)\[(\d+)\]\Z", re.S)
TOKEN = re.compile(r'\s+|//[^\n]*|/\*.*?\*/|"((?:[^"\\]|\\.)*)"|([A-Za-z0-9_.$:/-]+)|(.)', re.S)
ESCAPE = re.compile(r"\\(?:([0-7]{1,3})|[Uu]([0-9A-Fa-f]{4})|(.))", re.S)
INT_WIDTH = {"": "int32", "hh": "int32", "h": "int32", "l": "long", "z": "long", "t": "long",
             "ll": "int64", "q": "int64", "j": "int64", "L": "int64"}

Leaf = namedtuple("Leaf", "path text state owner")
Parsed = namedtuple("Parsed", "args used issues bare order")


def kind(length, conv):
    if conv in "DOU":
        length, conv = "l", conv.lower()
    if conv in "diouxX":
        return INT_WIDTH.get(length or "", "int32")
    if conv in "fFeEgGaA":
        return "longdouble" if length == "L" else "double"
    return {"@": "object", "c": "char", "C": "unichar", "s": "cstring", "S": "unistring", "p": "pointer"}[conv]


def spec_kind(spec):
    match = SPEC.fullmatch("%" + spec) if isinstance(spec, str) else None
    return kind(match["len"], match["conv"]) if match and match["conv"] else "unknown"


def parse(text, first=1, own=None, variables=None):
    """Map argument positions to kinds, as Foundation formatting would consume them."""
    variables = dict(variables or {})
    if own:
        text = text.replace("%arg", "%#@\0@")
        variables["\0"] = own
    args, used, issues, modes, order = {}, [], set(), set(), []
    state = {"next": first}
    covered = 0

    def take(pos, value, explicit):
        if explicit:
            modes.add("explicit")
        if pos is None:
            modes.add("implicit")
            pos = state["next"]
            state["next"] += 1
        order.append(pos)
        if pos < 1:
            issues.add("bad-position")
        elif args.setdefault(pos, value) != value:
            issues.add("conflicting-types")
        return pos

    for match in SPEC.finditer(text):
        covered += match.group().count("%")
        if match.group() == "%%":
            continue
        pos = int(match["pos"]) if match["pos"] else None
        if match["var"] is not None:
            if match["var"] not in variables:
                issues.add("undefined-variable")
                continue
            argnum, value = variables[match["var"]]
            taken = take(pos or argnum, value, bool(pos))
            used.append((match["var"], taken))
            continue
        for star, star_pos in (("w", "wpos"), ("p", "ppos")):
            if match[star]:
                take(int(match[star_pos]) if match[star_pos] else None, "int32", bool(match[star_pos]))
        take(pos, kind(match["len"], match["conv"]), bool(pos))
    if len(modes) > 1:
        issues.add("mixed-positions")
    return Parsed(args, used, issues, text.count("%") - covered, order)


def skeleton(text):
    return SPEC.sub("%_", text.replace("%arg", "%_"))


# ---------------------------------------------------------------- readers

def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def read_bytes(path):
    if path.stat().st_size > LIMIT:
        raise OverflowError
    return path.read_bytes()


def decode(data):
    if data.startswith(codecs.BOM_UTF8):
        return data[3:].decode("utf-8")
    if data[:2] in (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE):
        return data.decode("utf-16")
    return data.decode("utf-8")


def is_plist(data):
    return data.startswith(b"bplist") or re.match(rb"(?:\xef\xbb\xbf)?\s*<(?:\?xml|!DOCTYPE plist|plist)", data)


def unescape(text):
    def replace(match):
        if match[1]:
            if int(match[1], 8) > 127:
                raise ValueError("non-ASCII octal escape")
            return chr(int(match[1], 8))
        if match[2]:
            return chr(int(match[2], 16))
        return {"n": "\n", "t": "\t", "r": "\r", "a": "\a", "b": "\b", "f": "\f", "v": "\v"}.get(match[3], match[3])
    return ESCAPE.sub(replace, text).encode("utf-16", "surrogatepass").decode("utf-16")


def strings_pairs(data):
    """Return (key, value) pairs from a text or property list .strings file."""
    if is_plist(data):
        root = plistlib.loads(data)
        if not isinstance(root, dict) or not all(isinstance(v, str) for v in root.values()):
            raise ValueError("expected a dictionary of strings")
        return list(root.items())
    tokens = []
    for match in TOKEN.finditer(decode(data)):
        if match[1] is not None:
            tokens.append(("s", unescape(match[1])))
        elif match[2] is not None:
            tokens.append(("s", match[2]))
        elif match[3] is not None:
            tokens.append(("p", match[3]))
    if tokens[:1] == [("p", "{")] and tokens[-1:] == [("p", "}")]:
        tokens = tokens[1:-1]
    pairs, i = [], 0
    while i < len(tokens):
        ahead = tokens[i:i + 4]
        if ahead[0][0] != "s":
            raise ValueError("expected a key")
        if len(ahead) == 4 and ahead[1] == ("p", "=") and ahead[2][0] == "s" and ahead[3] == ("p", ";"):
            pairs.append((ahead[0][1], ahead[2][1]))
            i += 4
        elif ahead[1:2] == [("p", ";")]:
            pairs.append((ahead[0][1], ahead[0][1]))
            i += 2
        else:
            raise ValueError("expected key = value;")
    return pairs


def new_value():
    return {"leaves": [], "variables": {}}


def catalog_value(node, path=(), value=None, owner=None):
    value = value if value is not None else new_value()
    if not isinstance(node, dict):
        raise ValueError("expected a localization object")
    for name, sub in (node.get("substitutions") or {}).items():
        if not isinstance(sub, dict):
            raise ValueError("expected a substitution object")
        argnum = sub.get("argNum")
        value["variables"][name] = (argnum if type(argnum) is int else None, spec_kind(sub.get("formatSpecifier")))
        catalog_value(sub, path + (("substitution", name),), value, name)
    unit = node.get("stringUnit")
    if unit is not None:
        if not isinstance(unit, dict) or not isinstance(unit.get("value"), str):
            raise ValueError("expected stringUnit.value")
        value["leaves"].append(Leaf(path, unit["value"], unit.get("state"), owner))
    items = node.get("stringSet")
    if items is not None:
        if not isinstance(items, dict) or not isinstance(items.get("values"), list):
            raise ValueError("expected stringSet.values")
        for i, text in enumerate(items["values"]):
            if not isinstance(text, str):
                raise ValueError("expected string set values")
            value["leaves"].append(Leaf(path + (("set", i),), text, items.get("state"), owner))
    for dimension, options in (node.get("variations") or {}).items():
        if not isinstance(options, dict):
            raise ValueError("expected variation options")
        for option, child in options.items():
            catalog_value(child, path + ((dimension, option),), value, owner)
    return value


def dict_value(node, path=(), value=None):
    value = value if value is not None else new_value()
    if isinstance(node, str):
        value["leaves"].append(Leaf(path, node, None, None))
        return value
    if not isinstance(node, dict):
        raise ValueError("expected a stringsdict entry")
    for rule, dimension in (("NSStringDeviceSpecificRuleType", "device"), ("NSStringVariableWidthRuleType", "width")):
        for option, child in (node.get(rule) or {}).items():
            dict_value(child, path + ((dimension, option),), value)
    if "NSStringLocalizedFormatKey" in node:
        dict_value(node["NSStringLocalizedFormatKey"], path, value)
        for name, sub in node.items():
            if isinstance(sub, dict) and sub.get("NSStringFormatSpecTypeKey") == "NSStringPluralRuleType":
                value["variables"][name] = (None, spec_kind(sub.get("NSStringFormatValueTypeKey")))
                for category in CATEGORIES:
                    if isinstance(sub.get(category), str):
                        value["leaves"].append(Leaf(path + (("substitution", name), ("plural", category)),
                                                    sub[category], None, name))
    return value


def table(name, files, source, implicit):
    """implicit: the source value may be absent because the key itself is the text."""
    return {"name": name, "files": files, "source": source, "entries": {}, "locales": {}, "implicit": implicit,
            "implicitSource": 0}


def entry(tab, key):
    return tab["entries"].setdefault(key, {"translate": True, "extraction": None, "values": {}})


def load_catalog(label, data):
    root = json.loads(decode(data), object_pairs_hook=unique_pairs)
    if not isinstance(root, dict) or not isinstance(root.get("sourceLanguage"), str) \
            or not isinstance(root.get("strings"), dict):
        raise ValueError("expected sourceLanguage and strings")
    tab = table(Path(label).stem, [label], root["sourceLanguage"], True)
    for key, item in root["strings"].items():
        if not isinstance(item, dict):
            raise ValueError("expected a string entry")
        record = entry(tab, key)
        record["translate"] = item.get("shouldTranslate", True) is not False
        record["extraction"] = item.get("extractionState")
        for locale, node in (item.get("localizations") or {}).items():
            record["values"][locale] = catalog_value(node)
            tab["locales"].setdefault(norm(locale), locale)
    return tab


def load_lproj(name, files, source, findings, unknowns, implicit=False):
    """files: [(locale, label, path)] for one table name in one directory."""
    tab = table(name, sorted({label for _, label, _ in files}), source, implicit)
    for locale, label, path in sorted(files, key=lambda item: (item[0], item[2].suffix, item[1])):
        try:
            data = read_bytes(path)
            if path.suffix == ".stringsdict":
                root = plistlib.loads(data)
                if not isinstance(root, dict):
                    raise ValueError("expected a dictionary")
                pairs = [(key, dict_value(node)) for key, node in root.items()]
            else:
                pairs, seen = [], set()
                for key, text in strings_pairs(data):
                    if key in seen:
                        findings.add("error", "duplicate-key", name, locale, key, file=label)
                    seen.add(key)
                    match = SET_KEY.match(key)
                    path_ = (("set", int(match[2])),) if match else ()
                    pairs.append((match[1] if match else key,
                                  {"leaves": [Leaf(path_, text, None, None)], "variables": {}}))
        except OverflowError:
            unknowns.append({"code": "too-large", "file": label})
            continue
        except (OSError, ValueError, UnicodeError, ExpatError, plistlib.InvalidFileException, RecursionError) as error:
            findings.add("error", "unreadable", name, locale, None, file=label, detail=str(error)[:120])
            continue
        tab["locales"].setdefault(norm(locale), locale)
        for key, value in pairs:
            merged = entry(tab, key)["values"].setdefault(locale, new_value())
            merged["leaves"].extend(value["leaves"])
            merged["variables"].update(value["variables"])
    return tab


# ---------------------------------------------------------------- checks

def norm(locale):
    return locale.replace("_", "-").lower()


class Findings:
    def __init__(self, max_keys):
        self.groups, self.max_keys = {}, max_keys
        # Error calls per code, counted before deduplication so each failed comparison registers.
        self.error_calls = {}
        self.stats = {"values": 0, "withPlaceholders": 0, "placeholdersMatched": 0, "reordered": 0,
                      "builtCompared": 0, "builtMatched": 0}
        self.reorder_example = None

    def add(self, severity, code, tab, locale, key, **detail):
        group = self.groups.setdefault((severity, code, tab or "", locale or ""), {})
        item = {"key": key} if key is not None else {}
        item.update(detail)
        if severity == "error":
            self.error_calls[code] = self.error_calls.get(code, 0) + 1
        group.setdefault(json.dumps(item, sort_keys=True), item)

    def failures(self, codes=None):
        return sum(n for code, n in self.error_calls.items() if codes is None or code in codes)

    def report(self):
        result = []
        for (severity, code, tab, locale), group in sorted(self.groups.items(),
                                                           key=lambda kv: (kv[0][0] != "error", kv[0])):
            items = list(group.values())
            record = {"severity": severity, "code": code, "table": tab or None, "locale": locale or None,
                      "count": len(items), "items": items[:self.max_keys]}
            if len(items) > self.max_keys:
                record["omitted"] = len(items) - self.max_keys
            result.append(record)
        return result

    def errors(self):
        return any(severity == "error" for severity, *_ in self.groups)


def resolve(value):
    """Parse every leaf, resolving variable positions from the formats that use them."""
    variables = value["variables"]
    positions = {name: argnum for name, (argnum, _) in variables.items() if argnum}
    parsed, pending, issues = {}, list(range(len(value["leaves"]))), set()
    progress = True
    while pending and progress:
        progress = False
        for index in list(pending):
            leaf = value["leaves"][index]
            own = None
            if leaf.owner is not None:
                if leaf.owner not in positions:
                    continue
                own = (positions[leaf.owner], variables[leaf.owner][1])
            known = {name: (positions.get(name), k) for name, (_, k) in variables.items()}
            result = parse(leaf.text, own[0] if own else 1, own, known)
            for name, pos in result.used:
                if name != "\0" and positions.setdefault(name, pos) != pos:
                    issues.add("conflicting-variable-positions")
            parsed[index] = (result, own)
            pending.remove(index)
            progress = True
    if pending:
        issues.add("unresolved-variable")
    return parsed, issues


def reference(key, source_value):
    """Expected argument kinds: from a format key, else from the source value."""
    parsed = parse(key)
    if parsed.args and not parsed.issues:
        return parsed.args
    args = {}
    if source_value:
        for result, _ in resolve(source_value)[0].values():
            for pos, value in result.args.items():
                args.setdefault(pos, value)
    return args


def check_value(findings, name, locale, key, value, ref, language):
    before = findings.failures(PLACEHOLDER_CODES)
    parsed, issues = resolve(value)
    branches, plural_groups = {}, {}
    reordered = False
    for index, (result, own) in parsed.items():
        leaf = value["leaves"][index]
        issues |= result.issues
        reordered |= len(result.order) > 1 and result.order != sorted(result.order)
        branch = tuple(p for p in leaf.path if p[0] in ("device", "width"))
        branches.setdefault(branch, {}).update(result.args)
        for pos, got in sorted(result.args.items()):
            want = ref.get(pos)
            if "unknown" in (want, got):
                continue
            if want is None:
                findings.add("error", "extra-argument", name, locale, key, position=pos, kind=got)
            elif want != got:
                width = {want, got} <= {"long", "int64"}
                findings.add("review" if width else "error", "argument-width" if width else "argument-type",
                             name, locale, key, position=pos, expected=want, actual=got)
        if result.bare and ref:
            findings.add("review", "bare-percent", name, locale, key)
        plural = [p[1] for p in leaf.path if p[0] == "plural"]
        if plural:
            expected = {own[0]} if own else set(ref)
            exact = (plural[0], norm(locale).split("-")[0]) in EXACT
            if expected - set(result.args) and not exact:
                findings.add("review", "plural-omits-argument", name, locale, key, category=plural[0])
            group = tuple(p for p in leaf.path if p[0] != "plural")
            plural_groups.setdefault(group, set()).add(plural[0])
        if leaf.text == "" and key != "":
            findings.add("error", "empty-value", name, locale, key)
        if leaf.state in UNFINISHED:
            findings.add("review", "unfinished", name, locale, key, state=leaf.state)
    for branch, args in branches.items():
        missing = sorted(set(ref) - set(args))
        if missing:
            findings.add("error", "missing-argument", name, locale, key, positions=missing)
    for issue in sorted(issues):
        findings.add("error", "format", name, locale, key, issue=issue)
    stats = findings.stats
    stats["values"] += 1
    if ref:
        stats["withPlaceholders"] += 1
        if findings.failures(PLACEHOLDER_CODES) == before:
            stats["placeholdersMatched"] += 1
            if reordered:
                stats["reordered"] += 1
                findings.reorder_example = findings.reorder_example or {"locale": locale, "key": brief_key(key)}
    required = PLURALS.get(norm(locale).split("-")[0])
    for categories in plural_groups.values():
        if required is None:
            language.add(locale)
        elif "other" not in categories or required - categories:
            findings.add("review", "plural-categories", name, locale, key,
                         missing=sorted((required | {"other"}) - categories))


def audit_table(findings, tab, expected, language):
    source = tab["source"]
    present = {norm(locale) for locale in tab["locales"]}
    if source:
        present.add(norm(source))
    for locale in sorted(expected - present):
        findings.add("error", "missing-locale", tab["name"], locale, None)
    for key, record in sorted(tab["entries"].items()):
        values = {norm(locale): value for locale, value in record["values"].items()}
        source_value = values.get(norm(source)) if source else None
        ref = reference(key, source_value)
        if source and source_value is None:
            extraction = record["extraction"]
            if not tab["implicit"]:
                # A key absent from the source table resolves to the raw key for source-language users.
                findings.add("review", "missing-source-value", tab["name"], source, key, reason="translations-only")
            elif extraction == "extracted_with_value":
                findings.add("error", "missing-source-value", tab["name"], source, key, reason=extraction)
            elif extraction == "manual":
                findings.add("review", "missing-source-value", tab["name"], source, key, reason=extraction)
            else:
                tab["implicitSource"] += 1
        if record["extraction"] == "stale":
            findings.add("review", "stale-key", tab["name"], None, key)
        texts = {leaf.path: leaf.text for leaf in source_value["leaves"]} if source_value else {(): key}
        for locale, value in sorted(record["values"].items()):
            check_value(findings, tab["name"], locale, key, value, ref, language)
            if source and norm(locale) != norm(source) and any(
                    texts.get(leaf.path) == leaf.text and any(c.isalpha() for c in leaf.text)
                    for leaf in value["leaves"]):
                findings.add("review", "same-as-source", tab["name"], locale, key)
        if not record["translate"]:
            continue
        for locale in sorted(expected & present):
            if locale in values or (source and locale == norm(source)):
                continue
            parent = locale.rsplit("-", 1)[0]
            covered = parent != locale and (parent in values or (source and parent == norm(source)))
            # Without a source table the expected key set is unknown.
            severity = "review" if covered or not source else "error"
            findings.add(severity, "regional-fallback" if covered else "missing-key", tab["name"], locale, key)


# ---------------------------------------------------------------- inputs

def walk(root, skipped):
    for folder, dirs, names in os.walk(root):
        keep = []
        for name in sorted(dirs):
            path = Path(folder) / name
            if name in SKIP_DIRS or name.endswith(PRODUCT_DIRS) or path.is_symlink():
                skipped.add(name if name in SKIP_DIRS else "*" + Path(name).suffix if Path(name).suffix else "symlink")
            else:
                keep.append(name)
        dirs[:] = keep
        for name in sorted(names):
            path = Path(folder) / name
            if path.is_file() and not path.is_symlink():
                yield path


def collect_sources(roots, findings, unknowns, skipped, source_language):
    catalogs, loose, seen = [], {}, set()
    for root in roots:
        base = root.resolve().name or "."
        paths = [root] if root.is_file() else walk(root, skipped)
        for path in paths:
            if path.resolve() in seen:
                continue
            seen.add(path.resolve())
            label = base if root.is_file() else (base + "/" + path.relative_to(root).as_posix())
            if path.suffix == ".xcstrings":
                try:
                    catalogs.append(load_catalog(label, read_bytes(path)))
                except OverflowError:
                    unknowns.append({"code": "too-large", "file": label})
                except (OSError, ValueError, UnicodeError, RecursionError) as error:
                    findings.add("error", "unreadable", path.stem, None, None, file=label, detail=str(error)[:120])
            elif path.suffix in (".strings", ".stringsdict") and path.parent.suffix == ".lproj":
                # Group sibling .lproj folders by their real parent, even across --source roots.
                group = (str(path.parent.parent.resolve()), path.stem)
                loose.setdefault(group, []).append((path.parent.stem, label, path))
            elif path.suffix == ".loctable":
                unknowns.append({"code": "unsupported-format", "file": label})
    tables = catalogs
    for (_, name), files in sorted(loose.items()):
        locales = {norm(locale): locale for locale, _, _ in files}
        source = None
        if source_language and norm(source_language) in locales:
            source = locales[norm(source_language)]
        elif source_language and "base" in locales:
            source = locales["base"]
        tables.append(load_lproj(name, files, source, findings, unknowns))
        if not source:
            unknowns.append({"code": "source-language", "table": name,
                             "detail": "pass --source-language to compare keys with the source table"})
    return tables


def bundle_layout(bundle):
    """Return the resource folder and Info.plist path for macOS deep or iOS flat bundles."""
    if (bundle / "Contents").is_dir():
        return bundle / "Contents/Resources", bundle / "Contents/Info.plist"
    if (bundle / "Info.plist").is_file():
        return bundle, bundle / "Info.plist"
    if (bundle / "Versions/Current/Resources").is_dir():
        return bundle / "Versions/Current/Resources", bundle / "Versions/Current/Resources/Info.plist"
    if (bundle / "Resources/Info.plist").is_file():
        return bundle / "Resources", bundle / "Resources/Info.plist"
    return bundle, bundle / "Info.plist"


def collect_built(bundle, findings, unknowns):
    resources, info_path = bundle_layout(bundle)
    info = {}
    if info_path.is_file():
        try:
            info = plistlib.loads(read_bytes(info_path))
        except (OSError, OverflowError, ValueError, ExpatError, plistlib.InvalidFileException):
            findings.add("error", "unreadable", None, None, None, file="Info.plist")
    nested, raw, files, lprojs = [], [], {}, set()
    for folder, dirs, names in os.walk(bundle):
        here = Path(folder)
        keep = []
        for name in sorted(dirs):
            path = here / name
            if name.endswith(NESTED) and not path.is_symlink():
                inner, _ = bundle_layout(path)
                nested.append({"path": path.relative_to(bundle).as_posix(),
                               "locales": sorted(p.stem for p in inner.glob("*.lproj"))})
            else:
                keep.append(name)
        dirs[:] = keep  # os.walk does not follow directory symlinks.
        for name in sorted(names):
            path = here / name
            label = path.relative_to(bundle).as_posix()
            if path.suffix == ".xcstrings":
                raw.append(label)
            elif path.suffix == ".loctable":
                unknowns.append({"code": "unsupported-format", "file": label})
            elif path.suffix in (".strings", ".stringsdict") and here.suffix == ".lproj" \
                    and here.parent.resolve() == resources.resolve():
                files.setdefault(path.stem, []).append((here.stem, label, path))
                lprojs.add(here.stem)
    for label in raw:
        findings.add("error", "uncompiled-catalog", Path(label).stem, None, None, file=label)
    region = info.get("CFBundleDevelopmentRegion")
    tables = {name: load_lproj(name, group, None, findings, unknowns, True) for name, group in sorted(files.items())}
    for tab in tables.values():
        if isinstance(region, str) and norm(region) in tab["locales"]:
            tab["source"] = tab["locales"][norm(region)]
    return {"info": info, "tables": tables, "lproj": sorted(lprojs), "nested": nested,
            "region": region if isinstance(region, str) else None}


def compare_built(findings, sources, built, source_languages, expected):
    tables, packaged = built["tables"], {norm(p) for p in built["lproj"]}
    counts = {}
    for tab in sources:
        counts[tab["name"]] = counts.get(tab["name"], 0) + 1
    compared = set()
    for tab in sources:
        name = tab["name"]
        if counts[name] > 1:
            continue
        compiled = tables.get(name)
        compared.add(name)
        for key, record in sorted(tab["entries"].items()):
            for locale, value in sorted(record["values"].items()):
                errors_before = findings.failures(PACKAGED_CODES)
                findings.stats["builtCompared"] += 1
                target = compiled["entries"].get(key, {}).get("values", {}) if compiled else {}
                got = {norm(k): v for k, v in target.items()}.get(norm(locale))
                if compiled is None or norm(locale) not in compiled["locales"]:
                    findings.add("error", "built-missing-locale", name, locale, None)
                elif got is None:
                    findings.add("error", "built-missing-key", name, locale, key)
                elif not {skeleton(leaf.text) for leaf in value["leaves"]} <= \
                        {skeleton(leaf.text) for leaf in got["leaves"]}:
                    findings.add("error", "built-value-differs", name, locale, key)
                elif all(len(item["leaves"]) == 1 and not item["leaves"][0].path
                         and not item["variables"] for item in (value, got)):
                    before, after = (parse(item["leaves"][0].text) for item in (value, got))
                    if before.args != after.args or before.issues != after.issues:
                        findings.add("error", "built-format-differs", name, locale, key)
                findings.stats["builtMatched"] += findings.failures(PACKAGED_CODES) == errors_before
        if compiled:
            for key, record in sorted(compiled["entries"].items()):
                for locale in record["values"]:
                    known = {norm(k) for k in tab["entries"].get(key, {}).get("values", {})}
                    if norm(locale) not in known:
                        findings.add("review", "built-extra-key", name, locale, key)
    for locale in sorted(expected - packaged - {norm(x) for x in source_languages}):
        findings.add("error", "built-missing-locale", None, locale, None)
    region = built["region"]
    declared = {norm(x) for x in built["info"].get("CFBundleLocalizations", []) if isinstance(x, str)}
    for language in sorted(source_languages):
        if region and norm(region) != norm(language):
            findings.add("review", "development-region", None, None, None,
                         expected=language, actual=region)
        if norm(language) not in packaged | declared:
            findings.add("review", "source-locale-not-packaged", None, language, None)
    usage = sorted(k for k in built["info"] if isinstance(k, str) and k.endswith("UsageDescription"))
    infoplist = tables.get("InfoPlist")
    for locale in sorted(expected - {norm(x) for x in source_languages}):
        values = {}
        if infoplist:
            values = {k for k, r in infoplist["entries"].items() if locale in {norm(x) for x in r["values"]}}
        for key in usage:
            if key not in values:
                findings.add("review", "infoplist-unlocalized", "InfoPlist", locale, key)
    if infoplist:
        for key in sorted(infoplist["entries"]):
            if key.endswith("UsageDescription") and key not in built["info"]:
                findings.add("review", "infoplist-key-absent", "InfoPlist", None, key)
    return sorted(compared)


def run(args):
    findings, unknowns, skipped, language = Findings(args.max_keys), [], set(), set()
    sources = collect_sources(args.source, findings, unknowns, skipped, args.source_language)
    built = collect_built(args.built, findings, unknowns) if args.built else None
    audited = sources if args.source else list(built["tables"].values()) if built else []
    if built and not args.source:
        for tab in audited:
            if not tab["source"]:
                unknowns.append({"code": "source-language", "table": tab["name"],
                                 "detail": "CFBundleDevelopmentRegion has no matching .lproj table"})
    source_languages = {tab["source"] for tab in audited if tab["source"] and norm(tab["source"]) != "base"}
    if args.source_language:
        for language_ in sorted(source_languages):
            if norm(language_) != norm(args.source_language):
                findings.add("review", "source-language-mismatch", None, language_, None,
                             expected=args.source_language)
    if args.locale:
        expected = {norm(x) for value in args.locale for x in value.split(",") if x.strip()}
        expected |= {norm(x) for x in source_languages}
    else:
        expected = {loc for tab in audited for loc in tab["locales"]} | {norm(x) for x in source_languages}
    expected.discard("base")
    for tab in audited:
        audit_table(findings, tab, expected, language)
    compared = compare_built(findings, sources, built, source_languages, expected) if built and args.source else []
    if built and args.source:
        for name in sorted({t["name"] for t in sources if [s["name"] for s in sources].count(t["name"]) > 1}):
            unknowns.append({"code": "ambiguous-table", "table": name,
                             "detail": "several source tables share this name. Narrow --source to one owner."})
    for locale in sorted(language):
        unknowns.append({"code": "plural-rules", "locale": locale})
    if not audited:
        unknowns.append({"code": "no-resources", "detail": "no string tables found"})
    for tab in audited:
        if not tab["entries"]:
            unknowns.append({"code": "empty-table", "table": tab["name"], "files": tab["files"]})
    result = "fail" if findings.errors() else "incomplete" if unknowns else "pass"
    report = {
        "result": result,
        "sourceLanguages": sorted(source_languages),
        "locales": sorted(expected),
        "tables": [{"name": t["name"], "files": t["files"], "sourceLanguage": t["source"], "keys": len(t["entries"]),
                    "implicitSourceKeys": t["implicitSource"], "locales": sorted(t["locales"].values())} for t in audited],
        "built": None if not built else {
            "developmentRegion": built["region"], "lproj": built["lproj"], "tables": sorted(built["tables"]),
            "compared": compared, "nestedBundles": built["nested"],
            "declaredLocalizations": built["info"].get("CFBundleLocalizations"),
        },
        "skippedDirectories": sorted(skipped),
        "findings": findings.report(),
        "unknowns": unknowns,
        "limitations": LIMITATIONS,
    }
    return brief(report, findings) if getattr(args, "brief", False) else report


def brief_key(key):
    return key if len(key) <= 24 else key[:21] + "..."


def brief(report, findings):
    """One small object: counts, a few truncated examples, unknown codes and limitation tags."""
    counts, examples = {}, {"placeholder": [], "packaged": []}
    totals = {"error": 0, "review": 0}
    for group in report["findings"]:
        totals[group["severity"]] += group["count"]
        counts[group["code"]] = counts.get(group["code"], 0) + group["count"]
        kind_ = "placeholder" if group["code"] in PLACEHOLDER_CODES else \
            "packaged" if group["code"] in PACKAGED_CODES else None
        if kind_ and len(examples[kind_]) < 3:
            item = group["items"][0] if group["items"] else {}
            example = {"code": group["code"], "locale": group["locale"]}
            if "key" in item:
                example["key"] = brief_key(item["key"])
            examples[kind_].append(example)
    stats = findings.stats
    unknowns = {}
    for item in report["unknowns"]:
        unknowns[item["code"]] = unknowns.get(item["code"], 0) + 1
    return {
        "result": report["result"], "tables": len(report["tables"]),
        "keys": sum(t["keys"] for t in report["tables"]), "locales": report["locales"],
        # Every locale value is counted, source-language values included: not translation coverage.
        "values": {"scope": "all-locales-including-source",
                   **{k: stats[k] for k in ("values", "withPlaceholders", "placeholdersMatched", "reordered")}},
        "reorderExample": findings.reorder_example,
        # Null unless source tables were compared with the product (not for --built alone).
        "built": None if not (report["built"] and report["built"]["compared"]) else {
                                                       "compared": stats["builtCompared"],
                                                       "matched": stats["builtMatched"]},
        "errors": totals["error"], "reviews": totals["review"], "codes": counts,
        "examples": {k: v for k, v in examples.items() if v},
        "unknowns": unknowns, "limitations": LIMITATION_TAGS,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", action="append", type=Path, default=[],
                        help="catalog, .lproj table or directory to scan (repeatable)")
    parser.add_argument("--built", type=Path, help="one built .app, .appex, .framework or .bundle")
    parser.add_argument("--locale", action="append", default=[], help="expected locales, comma separated")
    parser.add_argument("--source-language", help="source language for .lproj tables")
    parser.add_argument("--max-keys", type=int, default=20, help="items listed per finding group")
    parser.add_argument("--brief", action="store_true", help="print one line of counts and short examples")
    args = parser.parse_args(argv)
    bad = [p for p in args.source if not p.exists()]
    if (not args.source and not args.built) or bad or (args.built and not args.built.is_dir()) or args.max_keys < 1:
        print(json.dumps({"result": "invalid-input",
                          "reason": "pass --source and/or --built with existing paths"}))
        return 2
    report = run(args)
    if args.brief:
        print(json.dumps(report, separators=(",", ":")))
    else:
        print(json.dumps(report, indent=1, sort_keys=False))
    return 0 if report["result"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
