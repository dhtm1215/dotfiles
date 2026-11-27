#!/usr/bin/env python3
"""Run the full OpenCode TUI without DEC 2026 frame boundaries inside tmux."""
import errno
import fcntl
import os
import pty
import select
import signal
import struct
import sys
import termios
import tty


class FrameFilter:
    codes = (b"\x1b[?2026h", b"\x1b[?2026l")

    def __init__(self):
        self.pending = b""

    def feed(self, data):
        data = self.pending + data
        self.pending = b""
        for code in self.codes:
            data = data.replace(code, b"")
        # A frame boundary can be split across arbitrary PTY reads. Preserve
        # only an incomplete prefix; all other terminal bytes pass unchanged.
        for length in range(min(len(data), 7), 0, -1):
            if any(code.startswith(data[-length:]) for code in self.codes):
                self.pending = data[-length:]
                return data[:-length]
        return data


def write_all(fd, data):
    while data:
        try:
            count = os.write(fd, data)
            data = data[count:]
        except InterruptedError:
            continue


def run(command):
    previous = termios.tcgetattr(0)
    size = fcntl.ioctl(0, termios.TIOCGWINSZ, struct.pack("HHHH", 0, 0, 0, 0))
    pid, master = pty.fork()
    if pid == 0:
        fcntl.ioctl(0, termios.TIOCSWINSZ, size)
        os.execvp(command[0], command)

    def resize(*_):
        try:
            size = fcntl.ioctl(0, termios.TIOCGWINSZ, bytes(8))
            fcntl.ioctl(master, termios.TIOCSWINSZ, size)
        except OSError:
            pass

    def forward_signal(signum, _):
        try:
            os.killpg(pid, signum)
        except ProcessLookupError:
            pass

    signal.signal(signal.SIGWINCH, resize)
    signal.signal(signal.SIGHUP, forward_signal)
    signal.signal(signal.SIGTERM, forward_signal)
    frame_filter = FrameFilter()
    try:
        tty.setraw(0)
        resize()
        while True:
            ready, _, _ = select.select([0, master], [], [])
            if master in ready:
                try:
                    data = os.read(master, 65536)
                except OSError as error:
                    if error.errno == errno.EIO:
                        break
                    raise
                if not data:
                    break
                write_all(1, frame_filter.feed(data))
            if 0 in ready:
                data = os.read(0, 65536)
                if not data:
                    break
                write_all(master, data)
        if frame_filter.pending:
            write_all(1, frame_filter.pending)
    finally:
        termios.tcsetattr(0, termios.TCSADRAIN, previous)
        os.close(master)
    _, status = os.waitpid(pid, 0)
    code = os.waitstatus_to_exitcode(status)
    return code if code >= 0 else 128 - code


if __name__ == "__main__":
    command = ["opencode", *sys.argv[1:]]
    if not os.environ.get("TMUX") or not os.isatty(0) or not os.isatty(1):
        os.execvp(command[0], command)
    sys.exit(run(command))
