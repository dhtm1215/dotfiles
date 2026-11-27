import json
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]


class TerminalInstallTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="dotfiles-install-test-")
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name) / "home"
        self.bin = Path(self.temp.name) / "bin"
        self.home.mkdir()
        self.bin.mkdir()
        self.env = dict(os.environ, HOME=str(self.home), SHELL="/bin/zsh")
        self.env["PATH"] = str(self.bin) + os.pathsep + os.environ["PATH"]
        self.env.pop("ZDOTDIR", None)
        # All commands with potential host/network side effects are stubbed.
        for name, content in {
            "uname": 'printf "Darwin\\n"',
            "git": "exit 0",
            "chsh": "exit 0",
            "brew": "exit 0",
            "xcrun": "exit 0",
            "pgrep": "exit 1",
            "defaults": 'printf "%s\\n" "$*" >> "$HOME/defaults-calls"; exit 0',
        }.items():
            path = self.bin / name
            path.write_text("#!/bin/sh\n" + content + "\n")
            path.chmod(0o755)
        omz = self.home / ".oh-my-zsh"
        omz.mkdir()
        (omz / "oh-my-zsh.sh").write_text("")

    def install(self, *args, skip_packages=True):
        flags = ["--skip-packages"] if skip_packages else []
        result = subprocess.run(
            ["bash", str(ROOT / "install.sh"), *flags, *args],
            env=self.env,
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def test_default_install_path_without_flags(self):
        self.install(skip_packages=False)
        self.assertEqual(
            (self.home / ".config/opencode/tmux-bridge.py").resolve(),
            ROOT / "scripts/opencode-tmux.py",
        )

    def test_fresh_install_and_second_install_preserve_settings(self):
        old = self.home / ".config/opencode/cli.json"
        old.parent.mkdir(parents=True)
        old.write_text('{"theme":{"name":"old-user-theme"}}')
        self.install()
        bridge = self.home / ".config/opencode/tmux-bridge.py"
        self.assertEqual(bridge.resolve(), ROOT / "scripts/opencode-tmux.py")
        self.assertTrue((self.home / ".zshrc").is_symlink())
        backups = list(old.parent.glob("cli.json.bak.*"))
        self.assertEqual(len(backups), 1)
        self.assertIn("old-user-theme", backups[0].read_text())
        profile = self.home / "Library/Application Support/iTerm2/DynamicProfiles/Catppuccin Mocha.json"
        settings = json.loads(profile.read_text())["Profiles"][0]
        self.assertEqual(settings["Normal Font"], "MesloLGSNF-Regular 12")
        self.assertFalse(settings["Use Non-ASCII Font"])
        self.assertFalse(settings["ASCII Ligatures"])
        self.install()
        self.assertEqual(list(old.parent.glob("cli.json.bak.*")), backups)
        self.assertEqual(bridge.resolve(), ROOT / "scripts/opencode-tmux.py")

    def test_dry_run_does_not_write_links_profiles_or_defaults(self):
        self.install("--dry-run")
        self.assertFalse((self.home / ".zshrc").exists())
        self.assertFalse((self.home / ".config").exists())
        self.assertFalse((self.home / "Library").exists())
        calls = self.home / "defaults-calls"
        if calls.exists():
            self.assertNotIn("write ", calls.read_text())
            self.assertNotIn("export ", calls.read_text())

    def test_invalid_dynamic_profile_is_rejected_before_copying(self):
        sandbox = Path(self.temp.name) / "sandbox"
        (sandbox / "scripts").mkdir(parents=True)
        (sandbox / "iterm2/DynamicProfiles").mkdir(parents=True)
        shutil.copy(ROOT / "scripts/setup-terminal.sh", sandbox / "scripts/setup-terminal.sh")
        (sandbox / "iterm2/DynamicProfiles/invalid.json").write_text(
            '{"Profiles":[{"Name":"Missing GUID"}]}'
        )
        result = subprocess.run(
            ["bash", str(sandbox / "scripts/setup-terminal.sh"), "--skip-packages"],
            env=self.env, capture_output=True, text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Name/Guid required", result.stderr)
        self.assertFalse((self.home / "Library/Application Support/iTerm2/DynamicProfiles").exists())

    def test_export_generates_stable_portable_guids(self):
        sandbox = Path(self.temp.name) / "sandbox"
        (sandbox / "scripts").mkdir(parents=True)
        shutil.copy(ROOT / "scripts/export-migration.sh", sandbox / "scripts/export-migration.sh")
        (sandbox / "Brewfile").write_text("")
        prefs = self.home / "Library/Preferences/com.googlecode.iterm2.plist"
        prefs.parent.mkdir(parents=True)
        with prefs.open("wb") as stream:
            plistlib.dump({"New Bookmarks": [
                {"Name": "Default", "Guid": "machine-specific-guid", "Working Directory": "/private/path"},
                {"Name": "Catppuccin Mocha", "Guid": "already-managed"},
            ]}, stream)
        output = sandbox / "iterm2/DynamicProfiles/dotfiles.json"
        for _ in range(2):
            result = subprocess.run(
                ["bash", str(sandbox / "scripts/export-migration.sh")],
                env=self.env, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            profiles = json.loads(output.read_text())["Profiles"]
            self.assertEqual(len(profiles), 1)
            self.assertEqual(profiles[0]["Guid"], "78EB5DA1-9469-5189-B179-C886A54F8F4D")
            self.assertNotIn("Working Directory", profiles[0])


if __name__ == "__main__":
    unittest.main()
