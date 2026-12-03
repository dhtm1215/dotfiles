#!/usr/bin/env python3
"""Import the Finder clipboard macros once, retaining local customizations."""

from pathlib import Path
import plistlib
import subprocess
import sys

TEMPLATES = ("copy_filenames.kmmacros", "copy_drive_links.kmmacros")
IMPORT = """on run argv
    set macroPath to item 1 of argv
    set macroID to item 2 of argv
    tell application "Keyboard Maestro"
        if exists macro id macroID then return "already installed"
        set macroXML to read POSIX file macroPath as «class utf8»
        importMacros macroXML disabled false
        if not (exists macro id macroID) then error "Finder clipboard macro import failed"
        return "installed"
    end tell
end run"""


def main():
    if sys.platform != "darwin" or not Path("/Applications/Keyboard Maestro.app").is_dir():
        print("Finder clipboard macros: Keyboard Maestro not found; skipped.")
        return

    for name in TEMPLATES:
        template = Path(__file__).with_name(name)
        macro = plistlib.loads(template.read_bytes())[0]["Macros"][0]
        result = subprocess.run(
            ["/usr/bin/osascript", "-e", IMPORT, str(template), macro["UID"]],
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
        print(f'{macro["Name"]}: {result.stdout.strip()}.')


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(error.stderr.strip() or str(error))
