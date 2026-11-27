#!/usr/bin/env python3
import argparse
from pathlib import Path
import plistlib
import shlex
import subprocess
import sys

ROOT=Path(__file__).resolve().parent
DATA=Path.home()/'Library/Application Support/KeyboardMaestroTools/finder_iterm'

def apple(script,*args):
    p=subprocess.run(['/usr/bin/osascript','-e',script,*map(str,args)],capture_output=True,text=True,timeout=30)
    if p.returncode:raise RuntimeError(p.stderr.strip())
    return p.stdout.strip()

def main():
    p=argparse.ArgumentParser();p.add_argument('--dry-run',action='store_true');args=p.parse_args()
    if sys.platform!='darwin':print('Finder → iTerm: macOS only; skipped.');return
    if not Path('/Applications/Keyboard Maestro.app').exists():print('Keyboard Maestro missing; Finder → iTerm setup skipped.');return
    if not Path('/Applications/iTerm.app').exists() and not (Path.home()/'Applications/iTerm.app').exists():print('iTerm missing; install iTerm, then rerun finder_iterm/install.py.');return
    if args.dry_run:print('Would install/update Finder → iTerm new-tab macro; existing custom hotkey preserved.');return
    groups=plistlib.loads((ROOT/'finder_iterm.kmmacros').read_bytes());uid=groups[0]['Macros'][0]['UID']
    DATA.mkdir(parents=True,exist_ok=True,mode=0o700)
    existing=apple(f'''tell application "Keyboard Maestro"
try
return xml of macro id "{uid}"
on error
return ""
end try
end tell''')
    text='#!/bin/zsh\nset -eu\nexec '+shlex.quote(sys.executable)+' '+shlex.quote(str(ROOT/'open_iterm.py'))+'\n'
    if existing:
        old=plistlib.loads(existing.encode());indexes=[i for i,a in enumerate(old.get('Actions',[])) if a.get('MacroActionType')=='ExecuteShellScript' and 'open_iterm.py' in a.get('Text','')]
        if len(indexes)!=1:raise RuntimeError('Existing Finder terminal macro actions were customized; not overwritten.')
        action=dict(old['Actions'][indexes[0]]);action['Text']=text;file=DATA/'action.xml';file.write_bytes(plistlib.dumps(action))
        apple(f'''on run argv
set actionXML to read POSIX file (item 1 of argv) as «class utf8»
tell application "Keyboard Maestro" to set xml of action {indexes[0]+1} of macro id "{uid}" to actionXML
end run''',file)
        current=plistlib.loads(apple(f'tell application "Keyboard Maestro" to return xml of macro id "{uid}"').encode())
        if current.get('Triggers')!=old.get('Triggers'):raise RuntimeError('Hotkey preservation verification failed')
        print('Finder → iTerm updated. User hotkey preserved.')
    else:
        groups[0]['Macros'][0]['Actions'][0]['Text']=text;file=DATA/'finder_iterm.kmmacros';file.write_bytes(plistlib.dumps(groups))
        apple('''on run argv
set macroXML to read POSIX file (item 1 of argv) as «class utf8»
tell application "Keyboard Maestro" to importMacros macroXML disabled false
end run''',file)
        print('Finder → iTerm installed: Control + Option + Command + T.')

if __name__=='__main__':
    try:main()
    except Exception as error:print(str(error),file=sys.stderr);raise SystemExit(1)
