#!/usr/bin/env python3
"""Install the Clipboard → VisiData macro without replacing other macros."""
import argparse
from pathlib import Path
import plistlib
import shlex
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from finder_iterm.install import apple

UID = "CF217A46-C1BE-4E0F-8CE4-31FCA5292A34"
TRIGGER = {"MacroTriggerType": "HotKey", "KeyCode": 14, "Modifiers": 6400, "FireType": "Pressed"}


def install():
    script = ROOT / "open_clipboard.py"
    text = "#!/bin/zsh\nexec " + shlex.join([sys.executable, str(script)]) + "\n"
    existing = apple(f'''tell application "Keyboard Maestro"
if exists macro id "{UID}" then return xml of macro id "{UID}"
return ""
end tell''')
    with tempfile.TemporaryDirectory(prefix="clipboard-vd-install-") as directory:
        file = Path(directory) / "macro.xml"
        if existing:
            actions = plistlib.loads(existing.encode()).get("Actions", [])
            if (len(actions) != 1 or actions[0].get("MacroActionType") != "ExecuteShellScript"
                    or script.name not in actions[0].get("Text", "")):
                raise RuntimeError("클립보드 → VisiData 매크로 동작이 수정되어 있습니다.")
            if actions[0]["Text"] != text:
                file.write_bytes(plistlib.dumps({**actions[0], "Text": text}))
                apple(f'''on run argv
set actionXML to read POSIX file (item 1 of argv) as «class utf8»
tell application "Keyboard Maestro" to set xml of action 1 of macro id "{UID}" to actionXML
end run''', file)
            print("클립보드 → VisiData: 기존 단축키 유지.")
            return

        settings = Path.home() / "Library/Application Support/Keyboard Maestro/Keyboard Maestro Macros.plist"
        if settings.exists():
            for group in plistlib.loads(settings.read_bytes()).get("MacroGroups", []):
                for macro in group.get("Macros", []):
                    if any(all(trigger.get(key) == value for key, value in TRIGGER.items())
                           for trigger in macro.get("Triggers", [])):
                        raise RuntimeError(f"⌘⌃⌥E 단축키 충돌: {macro['Name']}")
        group = {"Name": "VisiData", "UID": "28DD78D5-59BB-401D-93EC-AC3F42FCD564",
                 "Activate": "Normal", "Macros": [
                     {"Name": "복사한 표를 VisiData로 열기", "UID": UID, "Triggers": [TRIGGER],
                      "Actions": [{"MacroActionType": "ExecuteShellScript", "UseText": True,
                                   "Text": text, "DisplayKind": "None", "IncludeStdErr": True,
                                   "NotifyOnFailure": True, "StopOnFailure": True,
                                   "TimeOutPeriod": 45, "TimeOutAbortsMacro": True}]}
                 ]}
        file.write_bytes(plistlib.dumps([group]))
        apple('''on run argv
set macroXML to read POSIX file (item 1 of argv) as «class utf8»
tell application "Keyboard Maestro" to importMacros macroXML disabled false
end run''', file)
        print("클립보드 → VisiData 설치됨: ⌘⌃⌥E")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if sys.platform != "darwin" or not Path("/Applications/Keyboard Maestro.app").exists():
        print("Keyboard Maestro가 없어 클립보드 → VisiData 설치를 건너뜁니다.")
    elif args.dry_run:
        print("클립보드 → VisiData 단축키(⌘⌃⌥E) 설치 예정.")
    else:
        try:
            install()
        except Exception as error:
            print(str(error), file=sys.stderr)
            raise SystemExit(1)
