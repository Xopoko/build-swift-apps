"""Private per-phone transaction log and lifetime of a temporary device test."""
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import time

# Alias -> (page, accessibility identifier, English switch label).
HUD = "METAL_HUD_CONFIG"
CONTROLS = {
    "metal-hud": (HUD, "Show Metal Performance HUD", "Show Metal Performance HUD"),
    "metal-log": (HUD, "Log Metal Performance", "Log Metal Performance"),
    **{label.lower().replace(" ", "-"): (HUD, label, label) for label in (
        "FPS", "FPS Graph", "GPU Time", "Frame Interval", "Frame Interval Graph",
        "Thermal State", "Memory", "Refresh Rate")},
    "hang-detection": ("HANGTRACER_EXTERNAL_CONFIGURE", "HANGTRACER_EXTERNAL_HANG_TOGGLE",
                       "Enable Hang Detection"),
    "fast-app-termination": ("root", "STATE_RESTORATION_GROUP.0", "Fast App Termination"),
    "widgetkit": ("root", "WIDGETKIT_DEVELOPER_MODE_ENABLED", "WidgetKit Developer Mode"),
    "score-banners": ("root", "NOTIFY_ABOUT_SCORE_SUBMISSIONS_ENABLED", "Notify About Score Submissions"),
}
RUNNER = r"local\.settings\.inspector\.u[0-9a-f]{12}\.xctrunner"


class NotApplied(RuntimeError):
    """The UI rejected this change before attempting the tap."""


def note(*args, **kwargs):
    # A disconnected agent may also close stdout during cleanup.
    try:
        print(*args, **kwargs)
    except OSError:
        pass


def parse_changes(items):
    changes = {}
    for item in items:
        key, sep, value = item.partition("=")
        if key not in CONTROLS or key in changes or (sep and value not in ("on", "off")):
            raise ValueError("Expected distinct supported settings, each NAME, NAME=on or NAME=off.")
        changes[key] = value if sep else "on"
    # Restore the parent last when enabling the HUD, first when disabling it.
    if changes.get("metal-hud") == "on":
        changes = {"metal-hud": "on", **changes}
    elif "metal-hud" in changes:
        changes["metal-hud"] = changes.pop("metal-hud")
    return changes


@contextlib.contextmanager
def locked(phone):
    import fcntl
    base = Path.home() / "Library/Application Support/build-swift-apps/iphone-settings"
    folder = base / hashlib.sha256(phone.encode()).hexdigest()
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("This iPhone already has a settings session.") from None
        yield Journal(folder, fd)
    finally:
        os.close(fd)


class Journal:
    """Hold the device lock across reads, taps, the foreground test and cleanup."""

    def __init__(self, folder, fd):
        self.path = folder / "pending.json"
        self.fd = fd
        self.runner = None
        self.undo = {}
        if self.path.exists():
            data = json.loads(self.path.read_text())
            if (not isinstance(data, dict) or data.get("version") != 1
                    or data.get("phone") != folder.name
                    or not re.fullmatch(RUNNER, str(data.get("runner")))
                    or not isinstance(data.get("undo"), dict)
                    or any(key not in CONTROLS or value not in ("on", "off")
                           for key, value in data["undo"].items())):
                raise RuntimeError("Invalid pending settings journal. No actions taken.")
            self.runner, self.undo = data["runner"], data["undo"]

    def save(self):
        # The only possible change to a logged boolean is its inverse. Never
        # persist arbitrary commands, UI trees, device IDs or test arguments.
        payload = dict(version=1, phone=self.path.parent.name, runner=self.runner, undo=self.undo)
        with tempfile.NamedTemporaryFile(dir=self.path.parent, mode="w", delete=False) as out:
            try:
                json.dump(payload, out)
                out.flush()
                os.fsync(out.fileno())
                out.close()
                os.replace(out.name, self.path)
                os.fsync(self.fd)
            finally:
                Path(out.name).unlink(missing_ok=True)

    def finish(self):
        if self.undo:
            raise RuntimeError("Settings still pending. Reconnect this phone and run --recover.")
        self.path.unlink(missing_ok=True)
        os.fsync(self.fd)
        self.runner = None

    def apply(self, changes, observed, set_switch, cancelled):
        for key in changes:
            if observed.get(key) not in ("on", "off"):
                raise RuntimeError(f"Cannot safely read {key}. No test started.")
        for key, goal in changes.items():
            if cancelled():
                raise KeyboardInterrupt
            original = observed[key]
            if original == goal:
                note(f"{key}: already {goal}, unchanged.", flush=True)
                continue
            self.undo[key] = original
            self.save()  # A crash during a tap leaves enough information to undo it.
            try:
                set_switch(key, goal, False)
            except NotApplied:
                del self.undo[key]
                self.save()
                raise
            note(f"{key}: {original} -> {goal} verified.", flush=True)

    def restore(self, set_switch):
        failures = []
        for key in reversed(list(self.undo)):
            # Keep dependent metrics accessible until their rollback succeeds.
            if key == "metal-hud" and any(CONTROLS[k][0] == HUD for k in failures):
                continue
            original = self.undo[key]
            try:
                set_switch(key, original, True)
            except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
                failures.append(key)
                last = error
                continue
            del self.undo[key]
            self.save()
            note(f"{key}: restored {original} and verified.", flush=True)
        if failures:
            raise RuntimeError(f"Recovery incomplete for {', '.join(self.undo)}: {last}") from last


def stop_group(group, process=None):
    # A test driver can exit before its children. The process group belongs
    # to this run alone, even when the caller uses its own shell.
    try:
        os.killpg(group, signal.SIGTERM)
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if process:
                process.poll()
            os.killpg(group, 0)
            time.sleep(0.1)
        os.killpg(group, signal.SIGKILL)
    except ProcessLookupError:
        pass
    if process:
        process.wait()


def run_test(command, phone, cancelled):
    if cancelled():
        raise KeyboardInterrupt
    channel = os.environ.pop("BSA_SETTINGS_GROUP_FD", None)

    def signal_group(group):
        if channel is not None:
            # The supervisor may already be gone. In that case this worker
            # still owns cancellation and restoration.
            with contextlib.suppress(BrokenPipeError):
                os.write(int(channel), f"{group}\n".encode())

    process = subprocess.Popen(command, env=dict(os.environ, BSA_DEVICE_UDID=phone),
                               start_new_session=True)
    try:
        signal_group(process.pid)
        while process.poll() is None:
            if cancelled():
                raise KeyboardInterrupt
            time.sleep(0.2)
        return process.returncode if process.returncode >= 0 else 128 - process.returncode
    finally:
        stop_group(process.pid, process)
        signal_group(0)


def supervise(script, argv):
    # A separate session keeps cleanup alive after SIGKILL of the caller.
    # An anonymous pipe lets the supervisor stop a still-running test if
    # the worker itself dies. Never trust a process ID read from disk.
    owner = os.getppid()
    read_fd, write_fd = os.pipe()
    with os.fdopen(read_fd, "rb") as channel, tempfile.TemporaryDirectory(prefix="settings-run-") as root:
        try:
            env = dict(os.environ, BSA_SETTINGS_PARENT=str(os.getpid()),
                       BSA_SETTINGS_GROUP_FD=str(write_fd), BSA_SETTINGS_SCRATCH=root)
            worker = subprocess.Popen([sys.executable, "-B", "-u", str(script), *argv],
                                      env=env, pass_fds=(write_fd,), start_new_session=True)
        finally:
            os.close(write_fd)
        try:
            while worker.poll() is None:
                if os.getppid() != owner:
                    raise KeyboardInterrupt
                time.sleep(0.2)
        except KeyboardInterrupt:
            worker.terminate()
            worker.wait()
            raise
        finally:
            # At most two short, atomic messages: a new process group and
            # its completion marker. Test processes never inherit this pipe.
            reports = channel.read().splitlines()
            if reports and int(reports[-1]) > 1:
                stop_group(int(reports[-1]))
        return worker.returncode
