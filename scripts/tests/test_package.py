import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
EVAL = ROOT / "scripts/eval-routing.py"
CASES = ROOT / "scripts/evals/routing.jsonl"
VALIDATION = runpy.run_path(str(ROOT / "scripts/validate_package.py"))


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.cases = [json.loads(line) for line in CASES.read_text(encoding="utf-8").splitlines()]

    def test_blind_prompts_and_valid_targets(self):
        prompts = subprocess.check_output([sys.executable, EVAL], text=True)
        self.assertEqual([json.loads(line) for line in prompts.splitlines()],
                         [{"id": row["id"], "task": row["task"]} for row in self.cases])
        names = {path.parent.name for path in (ROOT / "skills").glob("*/SKILL.md")}
        labels = {row["skill"] for row in self.cases}
        self.assertEqual(labels, (names - {"build-swift-apps"}) | {"direct", "none"})
        for row in self.cases:
            self.assertTrue(set(row.get("guides", [])) <= names - {row["skill"], "build-swift-apps"})
        self.assertEqual(len(self.cases), len({row["id"] for row in self.cases}))
        self.assertEqual(len(self.cases), len({row["task"] for row in self.cases}))

    def test_scorer_detects_wrong_missing_extra_and_duplicate_choices(self):
        replies = [{"id": row["id"], "skill": row["skill"]} for row in self.cases]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "decisions.jsonl"

            def score(rows, *flags):
                path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
                return subprocess.run([sys.executable, EVAL, "--score", path, *flags], capture_output=True).returncode

            self.assertEqual(score(reversed(replies)), 0)
            self.assertEqual(score(replies, "--with-guides"), 1)
            guided = [dict(reply, guides=row.get("guides", [])) for reply, row in zip(replies, self.cases)]
            self.assertEqual(score(guided, "--with-guides"), 0)
            control = next(i for i, row in enumerate(self.cases) if row.get("guides") == [])
            guided[control]["guides"] = ["iphone-developer-settings"]
            self.assertEqual(score(guided, "--with-guides"), 1)
            self.assertEqual(score(replies[:-1]), 1)
            self.assertEqual(score(replies + [{"id": "extra", "skill": "none"}]), 1)
            self.assertEqual(score(replies + replies[:1]), 2)
            replies[0]["skill"] = "missing-skill"
            self.assertEqual(score(replies), 1)


class PackageTests(unittest.TestCase):
    def test_shipped_catalog(self):
        names = {path.parent.name for path in (ROOT / "skills").glob("*/SKILL.md")}
        VALIDATION["check_routes"](names)
        VALIDATION["check_manifest"]()
        for name in names:
            with self.subTest(name=name):
                VALIDATION["check_skill"](ROOT / "skills" / name)

    def test_compatibility_projections(self):
        subprocess.run([sys.executable, ROOT / "scripts/sync-package.py", "--check"], check=True)

    def test_broken_metadata_is_rejected(self):
        check = VALIDATION["check_skill"]
        source = ROOT / "skills/swift-testing"
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / source.name
            (folder / "agents").mkdir(parents=True)
            config = (source / "agents/openai.yaml").read_text(encoding="utf-8")
            skill = (source / "SKILL.md").read_text(encoding="utf-8")
            for body, meta in (
                (skill.replace("description: ", "description: key: "), config),
                (skill.replace("name: swift-testing", "name: wrong"), config),
                (skill, config.replace("$swift-testing", "$swift-testing-extra")),
                (skill, config.replace("invocation: false", "invocation: true")),
            ):
                (folder / "SKILL.md").write_text(body, encoding="utf-8")
                (folder / "agents/openai.yaml").write_text(meta, encoding="utf-8")
                with self.assertRaises(SystemExit):
                    check(folder)

    def test_unreachable_specialist_and_bad_link_are_rejected(self):
        names = {path.parent.name for path in (ROOT / "skills").glob("*/SKILL.md")}
        with self.assertRaises(SystemExit):
            VALIDATION["check_routes"](names | {"new-specialist"})
        with self.assertRaises(SystemExit):
            VALIDATION["references"](ROOT / "skills/skill/SKILL.md", "[helper](scripts/missing.py)")

    def test_runtime_guide_links(self):
        source = ROOT / "skills/ios-simulator-debugger/SKILL.md"
        references = VALIDATION["references"]
        guide = "../../shared/xcode-runtime.md"
        self.assertEqual(references(source, f"[input]({guide}#device-input)"),
                         {ROOT / "shared/xcode-runtime.md"})
        with self.assertRaisesRegex(SystemExit, "missing heading"):
            references(source, f"[old]({guide}#missing)")
        with self.assertRaisesRegex(SystemExit, "missing or out-of-package"):
            references(source, "[helper](missing.swift)")

    def test_guides_need_a_path_from_a_skill_even_when_they_form_a_cycle(self):
        skill = ROOT / "skills/example/SKILL.md"
        guide = skill.parent / "references/guide.md"
        shared = ROOT / "shared/example.md"
        links = {skill: set(), guide: {shared}, shared: {guide}}
        with self.assertRaisesRegex(SystemExit, "guide.md"):
            VALIDATION["check_guides"](links, [skill])
        links[skill].add(guide)
        VALIDATION["check_guides"](links, [skill])
