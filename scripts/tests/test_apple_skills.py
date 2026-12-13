"""Exercise Xcode export receipts and scoped settings with no Apple account or device."""
import contextlib
import io
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
SYNC = runpy.run_path(str(ROOT / "scripts/apple_skills.py"))["sync"]
SCOPED = runpy.run_path(str(ROOT / "skills/ios-simulator-debugger/scripts/with_ui.py"))["scoped"]


class AppleSkillTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.home = self.root / "Codex home"
        self.name = "modernize-tests"
        self.dest = self.home / "skills" / self.name
        self.exports = 0

    def export(self, content, reverse=False):
        self.exports += 1
        folder = self.root / str(self.exports)
        skill = folder / self.name
        skill.mkdir(parents=True)
        headers = ["name: " + self.name, "description: Check tests"]
        if reverse:
            headers.reverse()
        (skill / "SKILL.md").write_bytes("\n".join(["---", *headers, "---", "Body", ""]).encode())
        (skill / "reference.md").write_text(content, encoding="utf-8")
        return folder

    def sync(self, export, apply=True, version="Xcode A", names=None):
        with contextlib.redirect_stdout(io.StringIO()):
            return SYNC(export, self.home, version, names or [self.name], apply)

    def test_check_install_and_update_with_reordered_headers(self):
        self.assertEqual(self.sync(self.export("one"), False), 1)
        self.assertFalse(self.home.exists())
        self.assertEqual(self.sync(self.export("one")), 0)
        self.assertFalse((self.home / "skills/device-interaction").exists())
        self.assertIn("false", (self.dest / "agents/openai.yaml").read_text())
        self.assertEqual(self.sync(self.export("one", reverse=True), False), 0)
        self.assertEqual(self.sync(self.export("two"), False), 1)
        self.assertEqual(self.sync(self.export("two"), version="Xcode B"), 0)
        self.assertEqual((self.dest / "reference.md").read_text(), "two")

    def test_preserve_edits_and_unmanaged_copy(self):
        self.sync(self.export("first"))
        local = self.dest / "reference.md"
        local.write_text("custom")
        self.assertEqual(self.sync(self.export("replacement")), 1)
        self.assertEqual(local.read_text(), "custom")
        (self.home / "build-swift-apps" / (self.name + ".json")).unlink()
        self.assertEqual(self.sync(self.export("other")), 1)
        self.assertEqual(local.read_text(), "custom")

    def test_validate_entire_selection_before_writing(self):
        with self.assertRaises(ValueError):
            self.sync(self.export("one"), names=[self.name, "xctrace"])
        self.assertFalse(self.home.exists())
        export = self.export("one")
        (export / self.name / "SKILL.md").write_text("---\nname: bad\n---\n")
        with self.assertRaises(ValueError):
            self.sync(export)
        self.assertFalse(self.home.exists())

    def test_symlink_in_export(self):
        export = self.export("fixture")
        try:
            (export / self.name / "link").symlink_to(self.root, target_is_directory=True)
        except OSError:
            self.skipTest("Symlinks not available")
        with self.assertRaises(ValueError):
            self.sync(export)
        self.assertFalse(self.home.exists())

    def test_interrupted_replacement_rolls_back(self):
        self.sync(self.export("initial"))
        rename = Path.rename

        def fail_when_publishing(source, target):
            if source.name == self.name and source != self.dest:
                raise OSError("fixture")
            return rename(source, target)

        with patch.object(Path, "rename", fail_when_publishing), self.assertRaises(OSError):
            self.sync(self.export("later"))
        self.assertEqual((self.dest / "reference.md").read_text(), "initial")


class ScopedUITests(unittest.TestCase):
    def test_restores_only_changed_settings_on_failure(self):
        original = {"appearance": "light", "content_size": "large", "increase_contrast": "disabled"}
        state = dict(original)
        calls = []

        def ui(device, key, *value):
            if value:
                calls.append(key)
                state[key] = value[0]
            return state[key]

        changes = dict(original, appearance="dark", content_size="small")
        with patch.dict(SCOPED.__globals__, ui=ui), patch.object(subprocess, "run") as run:
            run.return_value.returncode = 17
            self.assertEqual(SCOPED("fixture", changes, ["check", "a b"]), 17)
            self.assertEqual(run.call_args.kwargs["env"]["UDID"], "fixture")
            self.assertEqual(run.call_args.args[0], ["check", "a b"])
        self.assertEqual(state, original)
        self.assertEqual(calls, ["appearance", "content_size", "content_size", "appearance"])

    def test_partial_change_rolled_back_before_child(self):
        state = {"appearance": "light", "content_size": "large"}

        def ui(device, key, *value):
            if value and value[0] != "small":
                state[key] = value[0]
            return state[key]

        with patch.dict(SCOPED.__globals__, ui=ui), patch.object(subprocess, "run") as run:
            with self.assertRaises(ValueError):
                SCOPED("fixture", {"appearance": "dark", "content_size": "small"}, ["check"])
            run.assert_not_called()
        self.assertEqual(state["appearance"], "light")
