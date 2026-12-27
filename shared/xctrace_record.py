#!/usr/bin/env python3
"""Record an Instruments trace with a private TMPDIR and remove it on exit.

Pass the arguments of `xcrun xctrace record`. An executable
~/.local/bin/xctrace-record runs instead of xcrun if present. Only files in
the private TMPDIR are removed. A local --launch target may inherit it, so
save its results elsewhere.
"""

import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile


USAGE = """usage: xctrace_record.py [XCTRACE RECORD OPTIONS]
Takes the options of `xcrun xctrace record`. List them with `xcrun xctrace help record`.
Uses ~/.local/bin/xctrace-record if installed. Removes its private TMPDIR on exit."""


def in_foreground():
    """Ctrl-C in a terminal already reaches the child in the same process group."""
    try:
        tty = os.open("/dev/tty", os.O_RDONLY | os.O_NOCTTY)
    except OSError:
        return False
    try:
        return os.tcgetpgrp(tty) == os.getpgrp()
    except OSError:
        return False
    finally:
        os.close(tty)


def record(command):
    child = None
    pending = []

    def forward(number, _frame):
        # Keep waiting so xctrace can finish the trace before cleanup.
        if child is None:
            pending.append(number)
        elif child.poll() is None and not (number == signal.SIGINT and in_foreground()):
            child.send_signal(number)

    # Shell background jobs inherit an ignored SIGINT but must still stop on kill -INT.
    signal.signal(signal.SIGINT, forward)
    signal.signal(signal.SIGTERM, forward)
    if signal.getsignal(signal.SIGHUP) != signal.SIG_IGN:  # Respect nohup.
        signal.signal(signal.SIGHUP, forward)
    scratch = tempfile.mkdtemp(prefix="xctrace-")
    try:
        child = subprocess.Popen(command, env=dict(os.environ, TMPDIR=scratch))
        for number in pending:
            child.send_signal(number)
        status = child.wait()
    except OSError as error:
        print(f"Cannot run {command[0]}: {error}", file=sys.stderr)
        status = 127
    finally:
        try:
            shutil.rmtree(scratch)
        except OSError as error:
            print(f"Temporary files remain in {scratch}: {error}", file=sys.stderr)
    return 128 - status if status < 0 else status


def main(args):
    if args in (["-h"], ["--help"]):
        print(USAGE)
        return 0
    recorder = Path.home() / ".local/bin/xctrace-record"
    if recorder.is_file() and os.access(recorder, os.X_OK):
        return record([str(recorder), *args])
    return record(["xcrun", "xctrace", "record", *args])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
