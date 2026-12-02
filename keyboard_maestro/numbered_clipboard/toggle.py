#!/usr/bin/env python3
"""Toggle only our own HUD, without activating it or stealing keyboard focus."""
from pathlib import Path
import os
import subprocess
import sys

DATA = Path.home() / "Library/Application Support/KeyboardMaestroTools/numbered_clipboard"
PID = DATA / "hud.pid"
BINARY = DATA / "NumberedClipboard"

def running(pid):
    if pid <= 0:
        return False
    p = subprocess.run(["/bin/ps", "-p", str(pid), "-o", "command="], capture_output=True, text=True)
    return p.returncode == 0 and p.stdout.strip() == f"{BINARY} hud"

def main():
    DATA.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        pid = int(PID.read_text().strip())
    except (FileNotFoundError, ValueError):
        pid = 0
    if running(pid):
        os.kill(pid, 15)
        PID.unlink(missing_ok=True)
        print("클립보드 목록 닫힘")
    else:
        with open(os.devnull, "wb") as output:
            process = subprocess.Popen([str(BINARY), "hud"], stdin=subprocess.DEVNULL,
                                       stdout=output, stderr=output, start_new_session=True)
        PID.write_text(str(process.pid))
        print("클립보드 목록 표시")

if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(error, file=sys.stderr)
        raise SystemExit(1)
