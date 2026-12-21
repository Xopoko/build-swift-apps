"""Exercise the localization audit with synthetic catalogs, tables and bundles."""
import json
from pathlib import Path
import plistlib
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest

AUDIT = Path(__file__).resolve().parents[2] / "skills/swift-localization/scripts/localization_audit.py"
MAC = sys.platform == "darwin" and shutil.which("xcrun")


def unit(value, state="translated"):
    return {"stringUnit": {"state": state, "value": value}}


def plural(**forms):
    return {"variations": {"plural": {k: unit(v) for k, v in forms.items()}}}


def catalog(strings, source="en"):
    return {"sourceLanguage": source, "version": "1.0", "strings": strings}


GOOD = {
    "Hello %@": {"localizations": {"de": unit("Hallo %@"), "ar": unit("\u0645\u0631\u062d\u0628\u0627 %@")}},
    "Swap %@ %lld": {"localizations": {"de": unit("%2$lld von %1$@"), "ar": unit("%1$@ %2$lld")}},
    "%lld items": {"localizations": {
        "en": plural(one="%lld item", other="%lld items"),
        "de": plural(one="Ein Ding", other="%lld Dinge"),
        "ar": plural(zero="%lld", one="%lld", two="%lld", few="%lld", many="%lld", other="%lld")}},
    "Brand": {"shouldTranslate": False},
    "%lld birds": {"localizations": {
        "de": {**unit("%#@n@ hier"), "substitutions": {"n": {
            "argNum": 1, "formatSpecifier": "lld", **plural(one="%arg Vogel", other="%arg Voegel")}}},
        "ar": unit("%lld")}},
}


class Audit(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.src = self.root / "Sources"
        self.src.mkdir()

    def write_catalog(self, strings, name="Localizable", **kw):
        path = self.src / (name + ".xcstrings")
        path.write_text(json.dumps(catalog(strings, **kw), ensure_ascii=False), encoding="utf-8")
        return path

    def invoke(self, expected, *args):
        before = sorted(p.relative_to(self.root) for p in self.root.rglob("*"))
        process = subprocess.run([sys.executable, "-B", str(AUDIT), *map(str, args)],
                                 capture_output=True, text=True)
        self.assertEqual(process.returncode, expected, process.stderr or process.stdout)
        self.assertNotIn(str(self.root), process.stdout)
        self.assertTrue(process.stdout.isascii())
        self.assertEqual(before, sorted(p.relative_to(self.root) for p in self.root.rglob("*")))
        return json.loads(process.stdout)

    def codes(self, report, severity=None):
        return {(f["code"], f["locale"]) for f in report["findings"]
                if severity is None or f["severity"] == severity}

    def finding(self, report, code, locale=None):
        return next(f for f in report["findings"] if f["code"] == code and (locale is None or f["locale"] == locale))

    def app(self, tables, info=None, name="App.app"):
        app = self.root / name
        app.mkdir()
        (app / "Info.plist").write_bytes(plistlib.dumps(
            info or {"CFBundleDevelopmentRegion": "en"}, fmt=plistlib.FMT_BINARY))
        for relative, data in tables.items():
            path = app / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(plistlib.dumps(data, fmt=plistlib.FMT_BINARY))
        return app


class SourceChecks(Audit):
    def test_valid_catalog_passes_with_positional_and_variants(self):
        self.write_catalog(GOOD)
        report = self.invoke(0, "--source", self.src)
        self.assertEqual(report["result"], "pass", report["findings"])
        self.assertEqual(report["sourceLanguages"], ["en"])
        self.assertEqual(report["locales"], ["ar", "de", "en"])
        self.assertEqual(report["tables"][0]["files"], ["Sources/Localizable.xcstrings"])
        self.assertTrue(report["limitations"])
        self.assertNotIn("values", report)
        short = self.brief(0, "--source", self.src)
        self.assertEqual((short["result"], short["errors"], short["keys"]), ("pass", 0, 5))
        self.assertEqual(short["values"], {"scope": "all-locales-including-source", "values": 9, "withPlaceholders": 9, "placeholdersMatched": 9,
                                           "reordered": 1})
        self.assertEqual(short["reorderExample"], {"locale": "de", "key": "Swap %@ %lld"})
        self.assertIn("cldr-subset", short["limitations"])

    def brief(self, expected, *args):
        process = subprocess.run([sys.executable, "-B", str(AUDIT), "--brief", *map(str, args)],
                                 capture_output=True, text=True)
        self.assertEqual(process.returncode, expected, process.stderr or process.stdout)
        self.assertEqual(process.stdout.count("\n"), 1)
        self.assertNotIn(str(self.root), process.stdout)
        self.assertNotIn("Sources/", process.stdout)
        return json.loads(process.stdout)

    def test_placeholder_key_locale_and_plural_defects(self):
        strings = json.loads(json.dumps(GOOD))
        strings["Hello %@"]["localizations"]["de"] = unit("Hallo %d")
        strings["Swap %@ %lld"]["localizations"]["de"] = unit("%2$ld von %1$@")
        strings["Swap %@ %lld"]["localizations"]["ar"] = unit("%1$@")
        strings["%lld items"]["localizations"]["ar"] = plural(one="%lld", other="%lld")
        strings["%lld items"]["localizations"]["de"] = plural(one="Ein %@", other="%lld %@ %d")
        strings["%lld items"]["localizations"]["ru"] = plural(one="odin", few="%lld", many="%lld", other="%lld")
        strings["Mixed"] = {"localizations": {"de": unit("%1$@ %@", "needs_review"), "ar": unit("")}}
        strings["Same"] = {"localizations": {"de": unit("Same"), "ar": unit("x")}}
        del strings["%lld birds"]["localizations"]["ar"]
        self.write_catalog(strings)
        report = self.invoke(1, "--source", self.src, "--locale", "de,ar,fr")
        self.assertEqual(report["result"], "fail")
        errors, reviews = self.codes(report, "error"), self.codes(report, "review")
        for code in [("argument-type", "de"), ("missing-argument", "ar"), ("extra-argument", "de"),
                     ("format", "de"), ("empty-value", "ar"), ("missing-key", "ar"), ("missing-locale", "fr")]:
            self.assertIn(code, errors)
        for code in [("argument-width", "de"), ("plural-categories", "ar"), ("plural-omits-argument", "ru"),
                     ("unfinished", "de"), ("same-as-source", "de")]:
            self.assertIn(code, reviews)
        self.assertEqual(self.finding(report, "missing-key", "ar")["items"], [{"key": "%lld birds"}])
        self.assertEqual(self.finding(report, "plural-categories", "ar")["items"][0]["missing"],
                         ["few", "many", "two", "zero"])
        self.assertNotIn(("missing-key", "en"), errors)
        self.assertNotIn("Brand", json.dumps(report["findings"]))
        short = self.brief(1, "--source", self.src, "--locale", "de,ar,fr")
        self.assertEqual(short["errors"], sum(f["count"] for f in report["findings"] if f["severity"] == "error"))
        self.assertLess(short["values"]["placeholdersMatched"], short["values"]["withPlaceholders"])
        self.assertEqual(len(short["examples"]["placeholder"]), 3)
        self.assertNotIn("Hallo", json.dumps(short))

    def test_regional_fallback_unknown_plural_rules_and_limit(self):
        self.write_catalog({
            "A%lld": {"localizations": {"pt": plural(one="%lld", other="%lld"), "pt-BR": unit("%lld"),
                                        "xx": plural(other="%lld")}},
            **{f"k{i}": {"localizations": {"pt": unit(f"v{i}"), "xx": unit("v")}} for i in range(5)},
        })
        report = self.invoke(1, "--source", self.src, "--max-keys", "2")
        self.assertEqual(report["result"], "incomplete")
        fallback = self.finding(report, "regional-fallback", "pt-br")
        self.assertEqual((fallback["severity"], fallback["count"], fallback["omitted"]), ("review", 5, 3))
        self.assertIn({"code": "plural-rules", "locale": "xx"}, report["unknowns"])

    def test_text_tables_need_the_source_language(self):
        en, de = self.src / "en.lproj", self.src / "de.lproj"
        en.mkdir()
        de.mkdir()
        (en / "Main.strings").write_text(
            '/* note */\n"title" = "Open \\"%@\\"";\n// x\n"plain";\nicon = "\\U263A";\n', encoding="utf-8")
        (de / "Main.strings").write_bytes(
            '"title" = "%@ oeffnen";\n"title" = "dup";\n"extra" = "x";\n'.encode("utf-16"))
        report = self.invoke(1, "--source", self.src)
        self.assertEqual(report["unknowns"][0]["code"], "source-language")
        self.assertNotIn(("missing-key", "de"), self.codes(report, "error"))
        report = self.invoke(1, "--source", self.src, "--source-language", "en")
        errors = self.codes(report, "error")
        self.assertIn(("duplicate-key", "de"), errors)
        self.assertIn(("missing-key", "de"), errors)
        self.assertEqual({i["key"] for i in self.finding(report, "missing-key", "de")["items"]}, {"icon", "plain"})
        self.assertEqual(self.finding(report, "missing-source-value", "en")["items"],
                         [{"key": "extra", "reason": "translations-only"}])
        sibling = self.invoke(1, "--source", en, "--source", de, "--source-language", "en")
        self.assertEqual(len(sibling["tables"]), 1)
        self.assertEqual(sibling["tables"][0]["locales"], ["de", "en"])
        self.assertIn(("missing-key", "de"), self.codes(sibling, "error"))
        (de / "Main.strings").write_text('"title" = "unterminated;\n', encoding="utf-8")
        report = self.invoke(1, "--source", self.src, "--source-language", "en")
        self.assertEqual(self.finding(report, "unreadable", "de")["items"][0]["file"],
                         "Sources/de.lproj/Main.strings")

    def test_implicit_source_differs_from_a_promised_value(self):
        self.write_catalog({
            "Implicit": {"localizations": {"de": unit("Implizit")}},
            "Promised": {"extractionState": "extracted_with_value", "localizations": {"de": unit("Versprochen")}},
            "label.manual": {"extractionState": "manual", "localizations": {"de": unit("Manuell")}},
        })
        report = self.invoke(1, "--source", self.src)
        self.assertEqual(report["tables"][0]["implicitSourceKeys"], 1)
        self.assertEqual([(f["severity"], f["items"]) for f in report["findings"]
                          if f["code"] == "missing-source-value"],
                         [("error", [{"key": "Promised", "reason": "extracted_with_value"}]),
                          ("review", [{"key": "label.manual", "reason": "manual"}])])
        self.assertTrue(any("CLDR" in line for line in report["limitations"]))

    def test_empty_catalog_is_incomplete(self):
        self.write_catalog({})
        report = self.invoke(1, "--source", self.src)
        self.assertEqual((report["result"], report["unknowns"][0]["code"]), ("incomplete", "empty-table"))

    def test_stringsdict_variables_and_text_parser(self):
        module = runpy.run_path(str(AUDIT))
        pairs = module["strings_pairs"]('"a" = "\\UD83D\\UDE00\\n";\n"b";'.encode())
        self.assertEqual(pairs, [("a", "\U0001F600\n"), ("b", "b")])
        parsed = module["parse"]("%2$*1$d %%")
        self.assertEqual((parsed.args, parsed.issues), ({1: "int32", 2: "int32"}, set()))
        self.assertEqual(module["parse"]("100% sure").bare, 1)
        de = self.src / "de.lproj"
        de.mkdir()
        (de / "Plural.stringsdict").write_bytes(plistlib.dumps({"%@ has %lld": {
            "NSStringLocalizedFormatKey": "%2$#@n@",
            "n": {"NSStringFormatSpecTypeKey": "NSStringPluralRuleType", "NSStringFormatValueTypeKey": "lld",
                  "one": "%1$@ hat %2$lld", "other": "%1$@ hat %2$lld"}}}))
        report = self.invoke(1, "--source", self.src, "--source-language", "en")
        self.assertFalse(self.codes(report, "error"), report["findings"])


class BuiltChecks(Audit):
    def compiled(self):
        return {
            "de.lproj/Localizable.strings": {"Hello %@": "Hallo %@", "Swap %@ %lld": "%2$lld von %1$@"},
            "de.lproj/Localizable.stringsdict": {
                "%lld items": {"NSStringLocalizedFormatKey": "%#@value@", "value": {
                    "NSStringFormatSpecTypeKey": "NSStringPluralRuleType", "NSStringFormatValueTypeKey": "lld",
                    "one": "Ein Ding", "other": "%lld Dinge"}},
                "%lld birds": {"NSStringLocalizedFormatKey": "%1$#@n@ hier", "n": {
                    "NSStringFormatSpecTypeKey": "NSStringPluralRuleType", "NSStringFormatValueTypeKey": "lld",
                    "one": "%1$lld Vogel", "other": "%1$lld Voegel"}}},
            "en.lproj/Localizable.stringsdict": {
                "%lld items": {"NSStringLocalizedFormatKey": "%#@value@", "value": {
                    "NSStringFormatSpecTypeKey": "NSStringPluralRuleType", "NSStringFormatValueTypeKey": "lld",
                    "one": "%lld item", "other": "%lld items"}}},
        }

    def source(self):
        strings = {k: v for k, v in json.loads(json.dumps(GOOD)).items()}
        for value in strings.values():
            value.get("localizations", {}).pop("ar", None)
        self.write_catalog(strings)

    def test_built_app_matches_compiled_layout(self):
        self.source()
        app = self.app(self.compiled())
        report = self.invoke(0, "--source", self.src, "--built", app)
        self.assertEqual(report["result"], "pass", report["findings"])
        self.assertEqual(report["built"]["compared"], ["Localizable"])
        short = SourceChecks.brief(self, 0, "--source", self.src, "--built", app)
        self.assertEqual(short["built"]["compared"], short["built"]["matched"])
        self.assertIsNone(SourceChecks.brief(self, 0, "--built", app)["built"])
        report = self.invoke(0, "--built", app)
        self.assertEqual(report["tables"][0]["sourceLanguage"], "en")

    def test_stale_or_incomplete_products_are_reported(self):
        self.source()
        tables = self.compiled()
        tables["de.lproj/Localizable.strings"] = {"Hello %@": "Hallo alt %@", "Old": "x"}
        tables["Frameworks/Kit.framework/fr.lproj/Kit.strings"] = {"a": "b"}
        tables["en.lproj/InfoPlist.strings"] = {"NSCameraUsageDescription": "Scan"}
        app = self.app(tables, {"CFBundleDevelopmentRegion": "de", "NSCameraUsageDescription": "Scan"})
        (app / "Stray.xcstrings").write_text("{}")
        report = self.invoke(1, "--source", self.src, "--built", app, "--locale", "de,ja")
        errors, reviews = self.codes(report, "error"), self.codes(report, "review")
        for code in [("built-value-differs", "de"), ("built-missing-key", "de"), ("uncompiled-catalog", None),
                     ("built-missing-locale", "ja")]:
            self.assertIn(code, errors)
        for code in [("built-extra-key", "de"), ("development-region", None), ("infoplist-unlocalized", "de")]:
            self.assertIn(code, reviews)
        short = SourceChecks.brief(self, 1, "--source", self.src, "--built", app, "--locale", "de,ja")
        self.assertLess(short["built"]["matched"], short["built"]["compared"])
        self.assertLessEqual({e["code"] for e in short["examples"]["packaged"]}, {
            "built-missing-locale", "built-missing-key", "built-value-differs", "uncompiled-catalog"})
        self.assertNotIn("Stray", json.dumps(short))
        self.assertEqual(report["built"]["nestedBundles"], [{"path": "Frameworks/Kit.framework", "locales": ["fr"]}])

    def test_only_the_packaged_placeholder_changed_width(self):
        self.source()
        tables = self.compiled()
        tables["de.lproj/Localizable.strings"]["Swap %@ %lld"] = "%2$d von %1$@"
        report = self.invoke(1, "--source", self.src, "--built", self.app(tables))
        self.assertIn(("built-format-differs", "de"), self.codes(report, "error"))

    def test_flat_app_ignores_a_resources_folder(self):
        self.source()
        tables = self.compiled()
        tables["Resources/fr.lproj/Help.strings"] = {"a": "b"}
        app = self.app(tables)
        report = self.invoke(0, "--source", self.src, "--built", app)
        self.assertEqual((report["result"], report["built"]["lproj"]), ("pass", ["de", "en"]), report["findings"])

    def test_brief_counts_each_failed_comparison(self):
        self.write_catalog({k: {"localizations": {"de": unit("x"), "fr": unit("y")}} for k in ("A", "B", "C")})
        app = self.app({"de.lproj/Localizable.strings": {"A": "x", "B": "x", "C": "x"}})
        short = SourceChecks.brief(self, 1, "--source", self.src, "--built", app)
        self.assertEqual((short["built"], short["codes"]["built-missing-locale"]),
                         ({"compared": 6, "matched": 3}, 2))  # One table finding, one bundle finding.
        # Same table name, key and locale in two owners: deduplicated findings, two failed values.
        for owner in ("One", "Two"):
            (self.src / owner).mkdir()
            (self.src / owner / "L.xcstrings").write_text(json.dumps(catalog(
                {"Hi %@": {"localizations": {"de": unit("Hallo %d")}}})))
        short = SourceChecks.brief(self, 1, "--source", self.src / "One", "--source", self.src / "Two")
        self.assertEqual((short["values"]["withPlaceholders"], short["values"]["placeholdersMatched"],
                          short["codes"]["argument-type"]), (2, 0, 1))

    def test_implicit_source_is_not_packaged(self):
        self.write_catalog({"Hi": {"localizations": {"de": unit("Hallo")}}})
        app = self.app({"de.lproj/Localizable.strings": {"Hi": "Hallo"}})
        report = self.invoke(0, "--source", self.src, "--built", app)
        self.assertIn(("source-locale-not-packaged", "en"), self.codes(report, "review"))

    def test_invalid_input(self):
        self.assertEqual(self.invoke(2, "--source", self.root / "missing")["result"], "invalid-input")
        self.assertEqual(self.invoke(2)["result"], "invalid-input")
        self.assertEqual(self.invoke(1, "--source", self.src)["unknowns"][0]["code"], "no-resources")
        self.assertEqual(SourceChecks.brief(self, 1, "--source", self.src)["unknowns"], {"no-resources": 1})


@unittest.skipUnless(MAC, "Requires macOS with Xcode")
class CompilerContract(Audit):
    def test_xcstringstool_output_matches_source(self):
        strings = json.loads(json.dumps(GOOD))
        device = {"variations": {"device": {"mac": unit("Klick"), "other": unit("Tippen")}}}
        phrases = {"stringSet": {"state": "translated", "values": ["a", "b"]}}
        strings["Tap"] = {"localizations": {"de": device, "ar": device}}
        strings["Set"] = {"localizations": {"de": phrases, "ar": phrases}}
        source = self.write_catalog(strings)
        app = self.root / "App.app"
        process = subprocess.run(["xcrun", "xcstringstool", "compile", str(source), "-o", str(app),
                                  "--serialization-format", "binary"], capture_output=True, text=True)
        if process.returncode and "unable to find utility" in process.stderr:
            self.skipTest("xcstringstool unavailable")
        self.assertEqual(process.returncode, 0, process.stderr)
        (app / "Info.plist").write_bytes(plistlib.dumps({"CFBundleDevelopmentRegion": "en"}))
        report = self.invoke(0, "--source", self.src, "--built", app)
        self.assertEqual(report["result"], "pass", report["findings"])


if __name__ == "__main__":
    unittest.main()
