"""Synthetic checks only: temporary paths, stub commands and no real builds."""

import json
import os
from pathlib import Path
import plistlib
import getpass
import runpy
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock


SCRIPT = Path(__file__).resolve().parents[2] / "skills/xcode-build-resources/scripts/build_resources.py"
tool = runpy.run_path(str(SCRIPT))
POSIX = os.name == "posix"
PY = sys.executable


def report(stderr):
    lines = [line for line in stderr.splitlines() if line.startswith("{")]
    return json.loads(lines[-1])


def wait_for(path, timeout=20):
    deadline = time.monotonic() + timeout
    while not os.path.exists(path):
        if time.monotonic() > deadline:
            raise AssertionError(f"timed out waiting for {path}")
        time.sleep(0.05)


@unittest.skipUnless(POSIX, "advisory locks require macOS or Linux")
class BuildResourcesTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(tool["canonical"](temp.name))
        self.locks = str(self.root / "locks")
        self.env = dict(os.environ, TMPDIR=str(self.root), BUILD_RESOURCES_LOCK_DIR=self.locks)
        self.env.pop("SWIFTPM_BUILD_DIR", None)
        self.processes = []
        self.addCleanup(self.stop_processes)

    def stop_processes(self):
        for proc in self.processes:
            if proc.poll() is None:
                proc.kill()
            proc.communicate()

    def helper(self, *args, cwd=None):
        return subprocess.run([PY, "-B", str(SCRIPT), *args], cwd=cwd or self.root, env=self.env,
                              capture_output=True, text=True, timeout=60)

    def start(self, *args):
        proc = subprocess.Popen([PY, "-B", str(SCRIPT), *args], cwd=self.root, env=self.env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.processes.append(proc)
        return proc

    def holder(self, path, name):
        """Hold the path until a release file appears."""
        ready, done = self.root / (name + ".ready"), self.root / (name + ".done")
        code = ("import os,sys,time\nopen(sys.argv[1],'w').close()\n"
                "while not os.path.exists(sys.argv[2]): time.sleep(0.05)")
        proc = self.start("run", "--path", str(path), "--", PY, "-c", code, str(ready), str(done))
        wait_for(ready)
        return proc, done

    # Resolution -------------------------------------------------------

    def test_resolves_explicit_xcode_and_swiftpm_locations(self):
        cwd = str(self.root)
        found = tool["resolve"](["xcrun", "--sdk", "macosx", "xcodebuild", "-scheme", "App",
                                 "-derivedDataPath", "DD", "-clonedSourcePackagesDirPath", "/tmp/pk",
                                 "SYMROOT=$(SRCROOT)/b"], cwd, {})
        paths = {r["source"]: r["path"] for r in found["resources"]}
        self.assertEqual(paths["argument -derivedDataPath"], str(self.root / "DD"))
        self.assertIn("argument -clonedSourcePackagesDirPath", paths)
        self.assertEqual(found["problems"], ["SYMROOT needs --settings or --path"])

        package = self.root / "Pkg"
        (package / "Sources/A").mkdir(parents=True)
        (package / "Package.swift").write_text("// synthetic\n")
        nested = str(package / "Sources/A")
        default = tool["resolve"](["swift", "build"], nested, {})["resources"]
        self.assertEqual(default[0]["path"], str(package / ".build"))
        relative = tool["resolve"](["swift", "test", "--package-path", "Pkg", "--scratch-path=s"], cwd, {})
        self.assertEqual(relative["resources"][0]["path"], str(self.root / "s"))
        env = tool["resolve"](["swift", "build", "--scratch-path", "s"], cwd, {"SWIFTPM_BUILD_DIR": "e"})
        self.assertEqual([r["path"] for r in env["resources"]], [str(self.root / "e")])
        run = tool["resolve"](["swift", "run", "App", "--scratch-path", "x"], cwd, {})
        self.assertEqual(len(run["resources"]), 2)

    def test_infers_project_folder_or_conservative_root(self):
        base = self.root / "Derived"
        project = self.root / "App.xcodeproj"
        project.mkdir()
        (base / "App-abc").mkdir(parents=True)
        with open(base / "App-abc/info.plist", "wb") as stream:
            plistlib.dump({"WorkspacePath": str(project)}, stream)
        args = ["xcodebuild", "-scheme", "App", "-IDECustomDerivedDataLocation=" + str(base)]
        found = tool["resolve"](args, str(self.root), {})["resources"][0]
        self.assertEqual((found["path"], found["certain"]), (str(base / "App-abc"), True))
        other = self.root / "Other"
        other.mkdir()
        (other / "Other.xcodeproj").mkdir()
        found = tool["resolve"](args, str(other), {})["resources"][0]
        self.assertEqual((found["path"], found["certain"]), (str(base), False))
        self.assertEqual(tool["resolve"](["xcodebuild", "-target", "A"], str(self.root), {})["resources"], [])

        settings = project / "project.xcworkspace/xcuserdata" / (getpass.getuser() + ".xcuserdatad")
        settings.mkdir(parents=True)
        with open(settings / "WorkspaceSettings.xcsettings", "wb") as stream:
            plistlib.dump({"DerivedDataLocationStyle": "WorkspaceRelativePath",
                           "DerivedDataCustomLocation": "Local"}, stream)
        found = tool["resolve"](args, str(self.root), {})["resources"][0]
        self.assertEqual((found["path"], found["source"]), (str(self.root / "Local"), "workspace settings"))

    def test_settings_and_isolation_commands(self):
        data = [{"buildSettings": {"BUILD_DIR": "/x/DD/Build/Products",
                                   "OBJROOT": "/x/DD/Build/Intermediates.noindex/ArchiveIntermediates/A",
                                   "SYMROOT": "/x/custom"}}]
        file = self.root / "settings.json"
        file.write_text(json.dumps(data))
        paths = sorted({r["path"] for r in tool["from_settings"](str(file))})
        self.assertEqual(paths, sorted({tool["canonical"]("/x/DD"), tool["canonical"]("/x/custom")}))

        info = tool["resolve"](["xcrun", "xcodebuild", "-scheme", "A", "test"], "/", {})
        command, path = tool["isolate"](["xcrun", "xcodebuild", "-scheme", "A", "test"], info, "/r")
        self.assertEqual(command[:4], ["xcrun", "xcodebuild", "-derivedDataPath", "/r/DerivedData"])
        info = tool["resolve"](["swift", "test", "--filter", "T"], "/", {})
        command, _ = tool["isolate"](["swift", "test", "--filter", "T"], info, "/r")
        self.assertEqual(command, ["swift", "test", "--scratch-path", "/r/scratch", "--filter", "T"])
        info = tool["resolve"](["./build.sh", "--out={isolated}/x"], "/", {})
        self.assertEqual(tool["isolate"](["./build.sh", "--out={isolated}/x"], info, "/r")[0],
                         ["./build.sh", "--out=/r/build/x"])
        for bad in (["xcodebuild", "-derivedDataPath", "d"], ["make"]):
            with self.assertRaises(ValueError):
                tool["isolate"](bad, tool["resolve"](bad, "/", {}), "/r")

    def test_paths_compare_by_case_unicode_and_nesting(self):
        self.assertTrue(tool["overlaps"]("/a/Caf\u00e9/DD", "/A/cafe\u0301"))
        self.assertFalse(tool["overlaps"]("/a/DD", "/a/DD2"))
        targets = sorted(r["path"] for r in tool["minimal"]([tool["resource"](p, "t", True) for p in
                                                      ("/a/b/c", "/a/b", "/z")]))
        self.assertEqual(targets, ["/a/b", "/z"])

    def test_scan_uses_reported_lsof_pids_and_blocks_open_build_database(self):
        uid, db = os.getuid(), "/w/DD/Build/Intermediates.noindex/XCBuildData/build.db"
        table = {10: {"ppid": 1, "uid": uid, "name": "Xcode"},
                 11: {"ppid": 10, "uid": uid, "name": "SWBBuildService"},
                 12: {"ppid": 1, "uid": uid + 1, "name": "xcodebuild"}}
        lsof = subprocess.CompletedProcess([], 1, "p11\nfcwd\nn/\nf7\nn" + db + "\n", "")
        with mock.patch.dict(tool["scan"].__globals__, {"process_table": lambda: table}), \
                mock.patch.object(sys, "platform", "darwin"), \
                mock.patch.object(subprocess, "run", return_value=lsof) as run:
            users, status = tool["scan"]([tool["resource"]("/w/DD", "t", True)])
        self.assertEqual(run.call_args[0][0][-1], "10,11")  # Other users are not observed.
        self.assertEqual(status, "partial")  # Pid 10 missing from lsof output.
        self.assertEqual([(u["pid"], u["evidence"], u["blocking"]) for u in users],
                         [(11, "open build database", True)])

    # Runs ------------------------------------------------------------

    def test_preserves_child_status_and_existing_contents(self):
        target = self.root / "Existing DD"
        target.mkdir()
        (target / "keep").write_text("x")
        result = self.helper("run", "--path", str(target), "--", PY, "-c", "raise SystemExit(7)")
        self.assertEqual(result.returncode, 7, result.stderr)
        self.assertEqual(report(result.stderr)["status"], "completed")
        self.assertTrue((target / "keep").is_file())
        result = self.helper("run", "--path", str(target), "--", PY, "-c",
                             "import os,signal; os.kill(os.getpid(), signal.SIGTERM)")
        self.assertEqual(result.returncode, 128 + signal.SIGTERM)
        result = self.helper("run", "--path", str(target), "--", str(self.root / "missing-tool"))
        self.assertEqual((result.returncode, report(result.stderr)["status"]), (127, "not-started"))
        result = self.helper("run", "--min-free-gib", "1e12", "--path", str(target), "--", PY, "-c", "")
        self.assertEqual((result.returncode, report(result.stderr)["status"]), (75, "low-space"))

    def test_contention_covers_same_nested_and_parent_paths(self):
        target = self.root / "Shared DD"
        proc, done = self.holder(target, "hold")
        for path, busy in ((target, True), (target / "Build", True), (self.root, True),
                           (self.root / "Shared DD2", False), (str(target).upper(), True)):
            result = self.helper("run", "--wait", "0.2", "--path", str(path), "--", PY, "-c", "")
            if busy:
                data = report(result.stderr)
                self.assertEqual((result.returncode, data["status"], data["started"]), (75, "busy", False))
                blocker = data["blocker"]
                holders = blocker.get("nested_holders") or [blocker["last_holder"]]
                self.assertIn(proc.pid, holders[0]["alive"])
            else:
                self.assertEqual(result.returncode, 0, result.stderr)
        inspected = json.loads(self.helper("inspect", "--no-processes", "--path", str(target)).stdout)
        self.assertEqual(inspected["paths"][0]["lock"]["state"], "held")
        done.touch()
        proc.communicate(timeout=20)
        self.assertEqual(proc.returncode, 0)
        result = self.helper("run", "--wait", "0", "--path", str(target), "--", PY, "-c", "")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(report(result.stderr)["reuse"][str(target)]["state"], "same")

    def test_concurrent_runs_are_serialized(self):
        log = self.root / "events.log"
        code = ("import sys,time\nf=open(sys.argv[1],'a')\nf.write('start\\n');f.flush()\n"
                "time.sleep(0.3)\nf.write('end\\n');f.flush()")
        procs = [self.start("run", "--wait", "30", "--path", str(self.root / "DD"), "--",
                            PY, "-c", code, str(log)) for _ in range(4)]
        for proc in procs:
            _, err = proc.communicate(timeout=60)
            self.assertEqual(proc.returncode, 0, err)
        self.assertEqual(log.read_text().split(), ["start", "end"] * 4)

    def test_orphaned_child_keeps_lock_after_wrapper_dies(self):
        target = self.root / "DD"
        ready, done = self.root / "child.ready", self.root / "child.done"
        code = ("import os,sys,time\nopen(sys.argv[1],'w').write(str(os.getpid()))\n"
                "while not os.path.exists(sys.argv[2]): time.sleep(0.05)")
        wrapper = self.start("run", "--path", str(target), "--", PY, "-c", code, str(ready), str(done))
        wait_for(ready)
        time.sleep(0.2)
        wrapper.kill()
        wrapper.wait()  # The orphan still holds the inherited pipes.
        result = self.helper("run", "--wait", "0.2", "--path", str(target), "--", PY, "-c", "")
        data = report(result.stderr)
        self.assertEqual((result.returncode, data["status"]), (75, "busy"))
        child = int(ready.read_text())
        self.assertEqual(data["blocker"]["last_holder"]["alive"], [child])
        done.touch()
        later = self.helper("run", "--wait", "20", "--path", str(target), "--", PY, "-c", "")
        self.assertEqual(later.returncode, 0, later.stderr)

    def test_isolated_run_removes_only_its_directory(self):
        marker = self.root / "seen"
        code = "import os,sys\nos.makedirs(sys.argv[1])\nopen(sys.argv[2],'w').write(sys.argv[1])"
        result = self.helper("run", "--isolated", "--", PY, "-c", code, "{isolated}/out", str(marker))
        self.assertEqual(result.returncode, 0, result.stderr)
        made = Path(marker.read_text())
        isolated = report(result.stderr)["isolated"]
        self.assertEqual(isolated["cleanup"], "removed")
        self.assertEqual(isolated["free_delta_bytes"],
                         isolated["free_after_cleanup"] - isolated["free_before_cleanup"])
        self.assertFalse(made.parent.parent.exists())
        self.assertTrue((self.root / "locks").is_dir())

    def test_isolated_directory_is_retained_while_a_descendant_holds_it(self):
        done = self.root / "grandchild.done"
        code = ("import subprocess,sys\nsubprocess.Popen([sys.executable,'-c',"
                "'import os,sys,time\\nwhile not os.path.exists(sys.argv[1]): time.sleep(0.05)',"
                "sys.argv[1]], close_fds=False,"
                "stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)")
        result = self.helper("run", "--isolated", "--cleanup-grace", "0.3", "--", PY, "-c", code,
                             str(done), "{isolated}")
        data = report(result.stderr)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(data["isolated"]["cleanup"], "retained: still in use")
        leftover = Path(data["isolated"]["path"]).parent
        self.assertTrue(leftover.is_dir())
        listed = json.loads(self.helper("inspect", "--no-processes", "--path", str(leftover)).stdout)
        self.assertEqual(listed["isolated_leftovers"], [{"path": str(leftover), "lock": "held"}])
        done.touch()

    def test_rejects_unresolved_commands(self):
        result = self.helper("run", "--", PY, "-c", "")
        self.assertEqual(result.returncode, 2)
        self.assertIn("pass --path", result.stderr)
        result = self.helper("run", "--", "xcodebuild", "-scheme", "A", "SYMROOT=rel")
        self.assertEqual(result.returncode, 2)

    def test_rejects_bad_timeouts_and_leaves_no_isolated_root(self):
        for option, value in (("--wait", "-1"), ("--wait", "inf"), ("--cleanup-grace", "nan")):
            result = self.helper("run", option, value, "--isolated", "--", "swift", "build")
            self.assertEqual(result.returncode, 2, (option, value))
        blocker = self.root / "not-a-dir"
        blocker.write_text("")
        self.env["BUILD_RESOURCES_LOCK_DIR"] = str(blocker / "locks")
        result = self.helper("run", "--isolated", "--", "swift", "build")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(list(self.root.glob("build-resources-*")), [])

    @unittest.skipUnless(shutil.which("ps") and os.path.exists("/bin/sh"), "needs ps")
    def test_detects_outside_build_tool_by_arguments(self):
        target = self.root / "Outside DD"
        fake = self.root / "bin/xcodebuild"
        fake.parent.mkdir()
        fake.symlink_to("/bin/sh")
        outside = subprocess.Popen([str(fake), "-c", "read line", "sh", "-scheme", "A",
                                    "-derivedDataPath", str(target)], stdin=subprocess.PIPE, cwd=self.root)
        self.processes.append(outside)
        time.sleep(0.3)
        inspected = json.loads(self.helper("inspect", "--path", str(target)).stdout)
        if inspected["process_scan"] == "unavailable":
            self.skipTest("process listing unavailable")
        users = [u for u in inspected["processes"] if u["pid"] == outside.pid]
        self.assertEqual(len(users), 1, inspected)
        self.assertEqual((users[0]["evidence"], users[0]["blocking"], users[0]["cooperative"]),
                         ("arguments", True, False))
        result = self.helper("run", "--wait", "0.2", "--path", str(target), "--", PY, "-c", "")
        self.assertEqual((result.returncode, report(result.stderr)["status"]), (75, "outside-user"))
        result = self.helper("run", "--allow-outside", "--path", str(target), "--", PY, "-c", "")
        self.assertEqual(result.returncode, 0, result.stderr)
        outside.stdin.close()

    def test_inspect_reports_space_usage_and_reuse(self):
        target = self.root / "DD"
        target.mkdir()
        (target / "blob").write_bytes(b"x" * 10000)
        data = json.loads(self.helper("inspect", "--usage", "--no-processes", "--path", str(target),
                                      "--", "swift", "build").stdout)
        entry = [p for p in data["paths"] if p["path"] == str(target)][0]
        self.assertTrue(entry["usage"]["complete"])
        self.assertGreaterEqual(entry["usage"]["bytes"], 10000)
        self.assertGreater(entry["free_bytes"], 0)
        self.assertEqual((entry["lock"]["state"], entry["reuse"]["state"]), ("free", "unrecorded"))


if __name__ == "__main__":
    unittest.main()
