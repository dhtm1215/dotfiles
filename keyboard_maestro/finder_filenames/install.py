#!/usr/bin/env python3
"""Import the Finder filename macro once, retaining any local customizations."""

from pathlib import Path
import plistlib
import subprocess
import sys

TEMPLATE = Path(__file__).with_name("copy_filenames.kmmacros")
IMPORT = """on run argv
    set macroPath to item 1 of argv
    set macroID to item 2 of argv
    tell application "Keyboard Maestro"
        if exists macro id macroID then return "already installed"
        set macroXML to read POSIX file macroPath as «class utf8»
        importMacros macroXML disabled false
        if not (exists macro id macroID) then error "Finder filename macro import failed"
        return "installed"
    end tell
end run"""


def main():
    if sys.platform != "darwin" or not Path("/Applications/Keyboard Maestro.app").is_dir():
        print("Finder filename copy: Keyboard Maestro not found; skipped.")
        return

    macro_id = plistlib.loads(TEMPLATE.read_bytes())[0]["Macros"][0]["UID"]
    result = subprocess.run(
        ["/usr/bin/osascript", "-e", IMPORT, str(TEMPLATE), macro_id],
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    )
    print(f"Finder filename copy: {result.stdout.strip()}.")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(error.stderr.strip() or str(error))
