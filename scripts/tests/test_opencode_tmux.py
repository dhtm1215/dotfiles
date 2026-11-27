import importlib.util
import fcntl
import os
from pathlib import Path
import pty
import select
import signal
import struct
import subprocess
import sys
import tempfile
import termios
import time
import unittest

spec = importlib.util.spec_from_file_location(
    "opencode_tmux", Path(__file__).resolve().parents[1] / "opencode-tmux.py"
)
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)


class FrameFilterTests(unittest.TestCase):
    def filter(self, chunks):
        stream = bridge.FrameFilter()
        return b"".join(stream.feed(chunk) for chunk in chunks) + stream.pending

    def test_frame_boundaries_at_every_chunk_size(self):
        data = b"\x1b[?2026h\x1b[31mhello\x1b[0m\x1b[?2026l"
        expected = b"\x1b[31mhello\x1b[0m"
        for size in range(1, len(data) + 1):
            self.assertEqual(
                self.filter(data[i:i + size] for i in range(0, len(data), size)),
                expected,
            )

    def test_unrelated_output_is_preserved(self):
        data = "한글  ⏰".encode() + b"\x1b[H\x1b[2J\x1b]52;c;YQ==\x07\x1b[?2004h"
        self.assertEqual(self.filter(bytes([byte]) for byte in data), data)

    def test_incomplete_sequence_is_preserved_at_exit(self):
        self.assertEqual(self.filter([b"text\x1b[?202"]), b"text\x1b[?202")


class BridgeIntegrationTests(unittest.TestCase):
    def read_until(self, fd, marker):
        output = b""
        deadline = time.monotonic() + 10
        while marker not in output and time.monotonic() < deadline:
            if select.select([fd], [], [], 0.05)[0]:
                output += os.read(fd, 65536)
        self.assertIn(marker, output)
        return output

    def test_non_tty_commands_are_executed_without_filtering(self):
        with tempfile.TemporaryDirectory(prefix="opencode-cli-test-") as directory:
            executable = Path(directory) / "opencode"
            executable.write_text(
                f"#!{sys.executable}\nimport os\nos.write(1, b'\\x1b[?2026hCLI\\x1b[?2026l')\n"
            )
            executable.chmod(0o755)
            env = dict(os.environ, TMUX="test", PATH=directory + os.pathsep + os.environ["PATH"])
            result = subprocess.run(
                [sys.executable, str(Path(bridge.__file__)), "--version"],
                stdin=subprocess.DEVNULL, capture_output=True, env=env, timeout=10,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, b"\x1b[?2026hCLI\x1b[?2026l")

    def test_real_pty_restores_terminal_and_preserves_exit_status(self):
        master, slave = pty.openpty()
        before = termios.tcgetattr(slave)
        child = 'import os; os.write(1,b"\\x1b[?2026hHELLO\\x1b[?2026l"); raise SystemExit(7)'
        code = (
            "import importlib.util; "
            f"s=importlib.util.spec_from_file_location('bridge',{bridge.__file__!r}); "
            "m=importlib.util.module_from_spec(s); s.loader.exec_module(m); "
            f"raise SystemExit(m.run([{sys.executable!r},'-c',{child!r}]))"
        )
        process = subprocess.Popen(
            [sys.executable, "-c", code], stdin=slave, stdout=slave, stderr=slave,
        )
        output = b""
        try:
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                if select.select([master], [], [], 0.05)[0]:
                    try:
                        output += os.read(master, 65536)
                    except OSError:
                        break
                if process.poll() is not None:
                    break
            process.wait(timeout=2)
            after = termios.tcgetattr(slave)
            # Darwin may set PENDIN when canonical input settings are restored.
            before[3] &= ~getattr(termios, "PENDIN", 0)
            after[3] &= ~getattr(termios, "PENDIN", 0)
            self.assertEqual(process.returncode, 7, output)
            self.assertEqual(output, b"HELLO")
            self.assertEqual(before, after)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()
            os.close(master)
            os.close(slave)

    def test_input_and_window_resize_are_forwarded(self):
        master, slave = pty.openpty()
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 120, 0, 0))
        child = """
import fcntl, os, signal, struct, termios, tty
def report(*_):
    rows, cols, _, _ = struct.unpack('HHHH', fcntl.ioctl(0, termios.TIOCGWINSZ, bytes(8)))
    os.write(1, f'SIZE:{rows}x{cols};'.encode())
tty.setraw(0)
signal.signal(signal.SIGWINCH, report)
report()
os.write(1, b'READY;')
os.write(1, b'INPUT:' + os.read(0, 3) + b';')
os.read(0, 1)
"""
        code = (
            "import importlib.util; "
            f"s=importlib.util.spec_from_file_location('bridge',{bridge.__file__!r}); "
            "m=importlib.util.module_from_spec(s); s.loader.exec_module(m); "
            f"raise SystemExit(m.run([{sys.executable!r},'-c',{child!r}]))"
        )
        process = subprocess.Popen([sys.executable, "-c", code], stdin=slave, stdout=slave, stderr=slave)
        try:
            output = self.read_until(master, b"READY;")
            self.assertIn(b"SIZE:40x120;", output)
            fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 55, 180, 0, 0))
            process.send_signal(signal.SIGWINCH)
            self.read_until(master, b"SIZE:55x180;")
            os.write(master, b"abc")
            self.read_until(master, b"INPUT:abc;")
            os.write(master, b"q")
            process.wait(timeout=5)
            self.assertEqual(process.returncode, 0)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()
            os.close(master)
            os.close(slave)


if __name__ == "__main__":
    unittest.main()
