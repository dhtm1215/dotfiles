#!/usr/bin/env python3
"""Check the installed prevention settings without starting or stopping sessions."""
import json
from pathlib import Path
import shutil
import subprocess
import sys


def main():
    failures = []
    home = Path.home()
    root = Path(__file__).resolve().parents[1]
    expected = {
        home / ".config/opencode/tmux-bridge.py": root / "scripts/opencode-tmux.py",
        home / ".config/zsh": root / "zsh",
        home / ".zshrc": root / "zsh/zshrc",
    }
    for installed, source in expected.items():
        if installed.resolve() != source.resolve() or not installed.exists():
            failures.append(f"missing/wrong link: {installed}")
    if sys.version_info < (3, 9):
        failures.append("Python 3.9 or newer is required for the tmux bridge")
    try:
        config = json.loads((home / ".config/opencode/cli.json").read_text())
        if config.get("animations") is not False:
            failures.append("OpenCode animations are not explicitly disabled")
    except (OSError, ValueError) as error:
        failures.append(f"OpenCode CLI config is unreadable: {error}")
    if sys.platform == "darwin":
        profile = home / "Library/Application Support/iTerm2/DynamicProfiles/Catppuccin Mocha.json"
        try:
            settings = json.loads(profile.read_text())["Profiles"][0]
            if settings.get("Normal Font") != "MesloLGSNF-Regular 12":
                failures.append("iTerm2 default profile does not specify the installed Nerd Font")
            if settings.get("Use Non-ASCII Font") is not False:
                failures.append("iTerm2 may use a separate non-Nerd Font for icons")
            if settings.get("ASCII Ligatures") is not False or settings.get("Non-ASCII Ligatures") is not False:
                failures.append("iTerm2 ligatures are not explicitly disabled")
        except (OSError, ValueError, KeyError, IndexError) as error:
            failures.append(f"iTerm2 profile is unreadable: {error}")
    if shutil.which("zsh"):
        check = subprocess.run(
            ["zsh", "-fc", 'source "$HOME/.config/zsh/20-aliases-tools.zsh"; (( $+functions[opencode] ))'],
            capture_output=True,
        )
        if check.returncode:
            failures.append("zsh OpenCode bridge function failed to load")
    else:
        failures.append("zsh is missing")
    if not shutil.which("opencode"):
        print("[check] NOTE: install OpenCode V2 separately; the bridge does not install or pin OpenCode")
    for failure in failures:
        print(f"[check] FAIL: {failure}", file=sys.stderr)
    if failures:
        return 1
    print("[check] OK: Python, installed bridge, zsh automatic routing, OpenCode CLI settings")
    print("[check] This checks setup integrity, not a guarantee of rendering performance on every version")
    return 0


if __name__ == "__main__":
    sys.exit(main())
