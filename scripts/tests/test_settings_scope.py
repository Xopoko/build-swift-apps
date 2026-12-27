"""Exercise temporary iPhone settings against a synthetic UI and isolated journals."""
import contextlib
import io
import json
from pathlib import Path
import plistlib
import runpy
import sys
import tempfile
import unittest
from unittest.mock import Mock, call, patch

ROOT = Path(__file__).resolve().parents[2]
reader = runpy.run_path(str(ROOT / "skills/iphone-developer-settings/scripts/read_settings.py"))
scope = reader["scope"]
requires_fcntl = unittest.skipIf(sys.platform == "win32", "Requires fcntl and POSIX directory access")
PHONE = "synthetic-phone"
RUNNER = "local.settings.inspector.u012345abcdef.xctrunner"


def parse(*args):
    return reader["parse_args"](["--device", PHONE, *args])


class SettingsScope(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.home = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        stack.enter_context(patch.object(Path, "home", return_value=self.home))
        stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        stack.enter_context(contextlib.redirect_stderr(io.StringIO()))
        if sys.platform == "win32":
            stack.enter_context(patch.object(scope, "locked", self.unlocked_journal))

    @contextlib.contextmanager
    def unlocked_journal(self, phone):
        folder = self.home / phone
        folder.mkdir(exist_ok=True)
        # Windows cannot open a directory for fsync. Keep journal writes and reloads real.
        with tempfile.TemporaryFile(dir=self.home) as sync_target:
            yield scope.Journal(folder, sync_target.fileno())

    def test_allowed_switches_and_command_boundary(self):
        self.assertEqual(set(scope.CONTROLS), {
            "metal-hud", "metal-log", "fps", "fps-graph", "gpu-time", "frame-interval",
            "frame-interval-graph", "thermal-state", "memory", "refresh-rate",
            "hang-detection", "fast-app-termination", "widgetkit", "score-banners",
        })
        command = ["tool", "--recover", "--temporary", "a b", "--", ""]
        args = parse("--temporary", "fps=off", "--temporary", "metal-hud", "--", *command)
        self.assertEqual(list(args.changes.items()), [("metal-hud", "on"), ("fps", "off")])
        self.assertEqual(args.command, command)
        self.assertFalse(args.recover)
        self.assertTrue(parse("--recover").recover)

    def test_invalid_requests(self):
        for args in (["--temporary", "fps"], ["--temporary", "fps", "--"], ["--", "tool"],
                     ["--recover", "--", "tool"], ["--recover", "--temporary", "fps", "--", "tool"],
                     ["--temporary", "RESET_MEDIA_SERVICES", "--", "tool"],
                     ["--temporary", "fps=yes", "--", "tool"],
                     ["--temporary", "fps", "--temporary", "fps=off", "--", "tool"]):
            with self.subTest(args=args), self.assertRaises(SystemExit) as error:
                parse(*args)
            self.assertEqual(error.exception.code, 2)

    def test_preflight_validates_every_baseline_before_first_tap(self):
        changes = scope.parse_changes(["widgetkit", "fps"])
        first = ("root", "WIDGETKIT_DEVELOPER_MODE_ENABLED", "off")
        with scope.locked(PHONE) as journal:
            journal.runner = RUNNER
            tap = Mock()
            for values in ([], ["unknown"], ["off", "off"], ["on", "off"]):
                rows = [first] + [("METAL_HUD_CONFIG", "FPS", value) for value in values]
                with self.subTest(values=values), self.assertRaisesRegex(RuntimeError, "fps"):
                    journal.apply(changes, reader["baseline"](rows, changes), tap, lambda: False)
                tap.assert_not_called()
                self.assertFalse(journal.undo)

    @requires_fcntl
    def test_interrupted_restore_resumes_only_remaining_changes(self):
        with scope.locked(PHONE) as journal:
            journal.runner = RUNNER
            def tap(key, goal, restoring):
                saved = json.loads(journal.path.read_text())
                self.assertEqual(saved["undo"][key], "off" if goal == "on" else "on")

            journal.apply({"fps": "off", "memory": "on"}, {"fps": "on", "memory": "off"},
                          tap, lambda: False)
            path = journal.path
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(path.parent.stat().st_mode & 0o777, 0o700)
            self.assertNotIn(PHONE, str(path) + path.read_text())
        with scope.locked(PHONE) as journal:
            tap = Mock(side_effect=[None, RuntimeError("offline")])
            with self.assertRaisesRegex(RuntimeError, "offline"):
                journal.restore(tap)
            self.assertEqual(tap.call_args_list, [call("memory", "off", True), call("fps", "on", True)])
            with self.assertRaises(RuntimeError):
                journal.finish()
        with scope.locked(PHONE) as journal:
            self.assertEqual(journal.runner, RUNNER)
            retry = Mock()
            journal.restore(retry)
            retry.assert_called_once_with("fps", "on", True)
            journal.finish()
            self.assertFalse(path.exists())

    def test_failed_metric_keeps_hud_enabled_but_restores_independent_switch(self):
        with scope.locked(PHONE) as journal:
            journal.runner = RUNNER
            journal.undo = {"metal-hud": "off", "widgetkit": "on", "fps": "off"}
            journal.save()
            tap = Mock(side_effect=[RuntimeError("metric unavailable"), None])
            with self.assertRaisesRegex(RuntimeError, "fps"):
                journal.restore(tap)
            self.assertEqual(tap.call_args_list, [call("fps", "off", True), call("widgetkit", "on", True)])
            with self.assertRaises(RuntimeError):
                journal.finish()

        with scope.locked(PHONE) as journal:
            self.assertEqual(journal.undo, {"metal-hud": "off", "fps": "off"})
            retry = Mock()
            journal.restore(retry)
            self.assertEqual(retry.call_args_list, [call("fps", "off", True), call("metal-hud", "off", True)])
            journal.finish()
            self.assertFalse(journal.path.exists())

    def test_rejects_tampered_or_misplaced_journal(self):
        with scope.locked(PHONE) as journal, scope.locked("other") as other:
            journal.runner = RUNNER
            journal.save()
            data = json.loads(journal.path.read_text())
        for change in (dict(undo={"RESET_MEDIA_SERVICES": "on"}), dict(undo={"fps": "toggle"}),
                       dict(runner=RUNNER + ".extra"), dict(phone=other.path.parent.name)):
            journal.path.write_text(json.dumps({**data, **change}))
            with self.subTest(change=change), self.assertRaises(RuntimeError):
                with scope.locked(PHONE):
                    self.fail("Accepted invalid journal")

    @requires_fcntl
    def test_lock_excludes_only_same_phone(self):
        with scope.locked(PHONE), scope.locked("other"):
            with self.assertRaisesRegex(RuntimeError, "session"):
                with scope.locked(PHONE):
                    self.fail("Concurrent session accepted")

    def simulate(self, args, events, fail=None):
        def prepare(folder, team, bundle, pages, keys):
            path = folder / "dd/Build/Products/Debug-iphoneos/Inspect-Runner.app/Info.plist"
            path.parent.mkdir(parents=True)
            path.write_bytes(plistlib.dumps({"CFBundleIdentifier": bundle + ".xctrunner"}))

        configuration = Mock(return_value="switch")

        def execute(folder, command, timeout):
            if "switch" in command:
                _, key, goal, restoring = configuration.call_args.args
                events.append((key, goal, "restore" if restoring else "apply"))
                if key == fail and not restoring:
                    raise RuntimeError("lost verification")
                return f"PREF_VERIFIED|{key}|{goal}|END\nPREF_COMPLETE"
            return ("PREF_ROW|root|WIDGETKIT_DEVELOPER_MODE_ENABLED|off|END\n"
                    "PREF_ROW|root|STATE_RESTORATION_GROUP.0|on|END\n"
                    "PREF_ROW|root|NOTIFY_ABOUT_SCORE_SUBMISSIONS_ENABLED|off|END\nPREF_COMPLETE")

        inspect = reader["inspect"]
        probe = dict(coredevice_mismatch=lambda _: False, describe=Mock(), QueryError=RuntimeError)
        with patch.dict(inspect.__globals__, runpy=Mock(run_path=Mock(return_value=probe)),
                        select_phone=Mock(return_value=PHONE), check_access=Mock(), local_team=Mock(),
                        device_query=Mock(return_value={"apps": []}), prepare=prepare, run_checked=execute,
                        configuration=configuration), \
                patch.object(scope, "run_test", lambda cmd, *_: events.append(cmd) or 7), \
                tempfile.TemporaryDirectory(dir=self.home) as folder:
            return inspect(Path(folder), args)

    def test_failed_tap_undoes_attempts_in_reverse_and_skips_unchanged(self):
        args = parse("--temporary", "widgetkit", "--temporary", "fast-app-termination",
                     "--temporary", "score-banners", "--", "tool")
        events = []
        with self.assertRaisesRegex(RuntimeError, "lost verification"):
            self.simulate(args, events, fail="score-banners")
        self.assertEqual(events, [("widgetkit", "on", "apply"), ("score-banners", "on", "apply"),
                                  ("score-banners", "off", "restore"), ("widgetkit", "off", "restore")])

    def test_recovery_precedes_new_changes_and_recover_alone_stops(self):
        for only in (True, False):
            with self.subTest(recover_only=only):
                with scope.locked(PHONE) as journal:
                    journal.runner = RUNNER
                    journal.undo = {"score-banners": "off"}
                    journal.save()
                events = []
                args = parse("--recover") if only else parse("--temporary", "widgetkit", "--", "tool")
                result = self.simulate(args, events)
                expected = [("score-banners", "off", "restore")]
                if not only:
                    expected.extend([("widgetkit", "on", "apply"), ["tool"], ("widgetkit", "off", "restore")])
                self.assertEqual(events, expected)
                self.assertEqual(result, 0 if only else 7)
                self.assertFalse(journal.path.exists())
