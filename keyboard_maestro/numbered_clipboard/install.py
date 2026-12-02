#!/usr/bin/env python3
"""Install owned macros by UID without replacing unrelated Keyboard Maestro settings."""
import argparse
import hashlib
from pathlib import Path
import plistlib
import shlex
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parent
DATA = Path.home() / "Library/Application Support/KeyboardMaestroTools/numbered_clipboard"
NAMESPACE = uuid.UUID("0d252b5f-d497-41e6-ac8c-4ad8c6b33413")

def apple(script, *args):
    result = subprocess.run(["/usr/bin/osascript", "-e", script, *map(str, args)],
                            capture_output=True, text=True, timeout=45)
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    return result.stdout.strip()

def identifier(name):
    return str(uuid.uuid5(NAMESPACE, name)).upper()

def shell_action(command):
    return {"MacroActionType": "ExecuteShellScript", "UseText": True,
            "Text": "#!/bin/zsh\nset -eu\n" + command + "\n",
            "DisplayKind": "None", "IncludeStdErr": True, "StopOnFailure": True,
            "TimeOutPeriod": 30, "TimeOutAbortsMacro": True}

def macros():
    python = shlex.quote(sys.executable)
    program = shlex.quote(str(DATA / "NumberedClipboard"))
    macros = []
    for mode, key in (("save", 8), ("load", 9)):
        for number in range(10):
            name = f"{number} {'저장' if mode == 'save' else '붙여넣기'}"
            actions = []
            if mode == "save":
                actions.append({"MacroActionType": "CutCopyPaste", "Action": "Copy",
                                "TimeOutPeriod": 2, "TimeOutAbortsMacro": True})
            actions.append(shell_action(f"{program} {mode} {number}"))
            if mode == "load":
                actions.append({"MacroActionType": "CutCopyPaste", "Action": "Paste",
                                "TimeOutPeriod": 2, "TimeOutAbortsMacro": True})
            macros.append({"Name": name, "UID": identifier(mode + str(number)),
                           "Actions": actions, "Triggers": [{"MacroTriggerType": "HotKey",
                           "KeyCode": key, "Modifiers": 4352, "FireType": "Pressed"}]})
    macros.append({"Name": "번호 클립보드 목록 켜기·끄기", "UID": identifier("toggle"),
                   "Actions": [shell_action(f"exec {python} {shlex.quote(str(ROOT / 'toggle.py'))}")],
                   "Triggers": [{"MacroTriggerType": "HotKey", "KeyCode": 109,
                                 "Modifiers": 0, "FireType": "Pressed"}]})
    return macros

def install():
    template = macros()
    owned = {macro["UID"] for macro in template}
    # Check for conflicts before making any changes to the editor.
    current_path = Path.home() / "Library/Application Support/Keyboard Maestro/Keyboard Maestro Macros.plist"
    if current_path.exists():
        existing = plistlib.loads(current_path.read_bytes())
        conflicting = []
        for group in existing.get("MacroGroups", []):
            for macro in group.get("Macros", []):
                if macro.get("UID") in owned:
                    continue
                for trigger in macro.get("Triggers", []):
                    if trigger.get("MacroTriggerType") == "HotKey" and (
                        (trigger.get("Modifiers") == 4352 and trigger.get("KeyCode") in (8, 9))
                        or (trigger.get("Modifiers") == 0 and trigger.get("KeyCode") == 109)
                    ):
                        conflicting.append(f"{group.get('Name')}: {macro.get('Name')}")
        if conflicting:
            raise RuntimeError("단축키 충돌: " + ", ".join(conflicting) + " (기존 매크로는 변경하지 않았습니다)")
    found = {}
    for macro in template:
        xml = apple(f'''tell application "Keyboard Maestro"
try
return xml of macro id "{macro["UID"]}"
on error
return ""
end try
end tell''')
        if xml:
            found[macro["UID"]] = plistlib.loads(xml.encode())
    if found and len(found) != len(template):
        raise RuntimeError("일부 번호 클립보드 매크로만 설치되어 있습니다. 수동 변경 여부를 확인해 주세요.")
    if found:
        for macro in template:
            old = found[macro["UID"]]
            if len(old.get("Actions", [])) != len(macro["Actions"]) or any(
                before.get("MacroActionType") != after["MacroActionType"]
                for before, after in zip(old["Actions"], macro["Actions"])
            ):
                raise RuntimeError(f"매크로 작업이 변경되었습니다: {old.get('Name')}; 덮어쓰지 않습니다.")
        for macro in template:
            old = found[macro["UID"]]
            for index, action in enumerate(macro["Actions"]):
                # Keep any user edits to the macro metadata and non-default hotkeys.
                if action["MacroActionType"] != "ExecuteShellScript":
                    continue
                replacement = dict(old["Actions"][index])
                replacement["Text"] = action["Text"]
                file = DATA / "action.xml"
                file.write_bytes(plistlib.dumps(replacement))
                apple(f'''on run argv
set actionXML to read POSIX file (item 1 of argv) as «class utf8»
tell application "Keyboard Maestro" to set xml of action {index + 1} of macro id "{macro["UID"]}" to actionXML
end run''', file)
            if macro["UID"] == identifier("toggle"):
                continue
            triggers = old.get("Triggers", [])
            if len(triggers) != 1 or triggers[0].get("MacroTriggerType") != "HotKey" or triggers[0].get("Modifiers") != 6400:
                continue  # Already changed or customized; do not overwrite.
            replacement = dict(triggers[0])
            replacement["Modifiers"] = 4352
            file = DATA / "trigger.xml"
            file.write_bytes(plistlib.dumps(replacement))
            apple(f'''on run argv
set triggerXML to read POSIX file (item 1 of argv) as «class utf8»
tell application "Keyboard Maestro" to set xml of trigger 1 of macro id "{macro["UID"]}" to triggerXML
end run''', file)
        print("번호 클립보드 매크로 업데이트됨: ⌘⌃C/V → 0–9 (사용자 지정 단축키 유지).")
    else:
        group = {"Name": "번호 클립보드", "UID": identifier("group"),
                 "Activate": "Normal", "Macros": template}
        file = DATA / "numbered_clipboard.kmmacros"
        file.write_bytes(plistlib.dumps([group], sort_keys=False))
        apple('''on run argv
set macroXML to read POSIX file (item 1 of argv) as «class utf8»
tell application "Keyboard Maestro" to importMacros macroXML disabled false
end run''', file)
        print("번호 클립보드 설치됨: ⌘⌃C/V → 0–9, F10 목록.")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if sys.platform != "darwin" or not Path("/Applications/Keyboard Maestro.app").exists():
        print("macOS 및 Keyboard Maestro가 필요합니다. 설치를 건너뜁니다.")
        return
    if args.dry_run:
        print("21개 매크로 설치 및 Swift HUD 빌드 예정; 기존 매크로는 유지.")
        return
    DATA.mkdir(parents=True, exist_ok=True, mode=0o700)
    source = ROOT / "NumberedClipboard.swift"
    stamp = hashlib.sha256(source.read_bytes()).hexdigest()
    binary = DATA / "NumberedClipboard"
    marker = DATA / "build.sha256"
    if not binary.exists() or not marker.exists() or marker.read_text() != stamp:
        compiler = subprocess.check_output(["/usr/bin/xcrun", "--find", "swiftc"], text=True).strip()
        temporary = DATA / "NumberedClipboard.building"
        subprocess.run([compiler, "-O", "-module-cache-path", str(DATA / "build-cache"),
                        str(source), "-o", str(temporary), "-framework", "AppKit"], check=True, timeout=180)
        subprocess.run(["/usr/bin/codesign", "--force", "--sign", "-", str(temporary)],
                       check=True, capture_output=True, timeout=30)
        temporary.replace(binary)
        marker.write_text(stamp)
    install()

if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(error, file=sys.stderr)
        raise SystemExit(1)
