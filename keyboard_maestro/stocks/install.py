#!/usr/bin/env python3
import argparse
import hashlib
from pathlib import Path
import plistlib
import shlex
import subprocess
import sys

ROOT=Path(__file__).resolve().parent
DATA=Path.home()/'Library/Application Support/KeyboardMaestroTools/stocks'
TEMPLATE=ROOT/'stock_pointer.kmmacros'

def apple(script,*args):
    p=subprocess.run(['/usr/bin/osascript','-e',script,*map(str,args)],capture_output=True,text=True,timeout=30)
    if p.returncode:raise RuntimeError(p.stderr.strip())
    return p.stdout.strip()

def main():
    p=argparse.ArgumentParser();p.add_argument('--dry-run',action='store_true');args=p.parse_args()
    if sys.platform!='darwin':print('Stock pointer HUD: macOS only; skipped.');return
    if not Path('/Applications/Keyboard Maestro.app').exists():print('Install Keyboard Maestro first; stock pointer setup skipped.');return
    print('Stock list:',ROOT/'stocks.txt')
    if args.dry_run:print('Would compile the native HUD and install/update only its own Keyboard Maestro macro.');return
    DATA.mkdir(parents=True,exist_ok=True,mode=0o700)
    source=ROOT/'StockPointerHUD.swift';binary=DATA/'StockPointerHUD';signature=hashlib.sha256(source.read_bytes()).hexdigest();stamp=DATA/'build.sha256'
    if not binary.exists() or not stamp.exists() or stamp.read_text()!=signature:
        compiler=subprocess.check_output(['/usr/bin/xcrun','--find','swiftc'],text=True).strip()
        temp=DATA/'StockPointerHUD.building'
        subprocess.run([compiler,'-O','-module-cache-path',str(DATA/'build-cache'),str(source),'-o',str(temp),'-framework','AppKit'],check=True,timeout=180)
        subprocess.run(['/usr/bin/codesign','--force','--sign','-',str(temp)],check=True,capture_output=True,timeout=20)
        temp.replace(binary);stamp.write_text(signature)
    subprocess.run([str(binary),'--self-test'],check=True,timeout=10)
    groups=plistlib.loads(TEMPLATE.read_bytes());uid=groups[0]['Macros'][0]['UID']
    existing=apple(f'''tell application "Keyboard Maestro"
try
return xml of macro id "{uid}"
on error
return ""
end try
end tell''')
    action_text='#!/bin/zsh\nset -eu\nexec '+shlex.quote(sys.executable)+' '+shlex.quote(str(ROOT/'show_stocks.py'))+'\n'
    if existing:
        old=plistlib.loads(existing.encode());indexes=[i for i,a in enumerate(old.get('Actions',[])) if a.get('MacroActionType')=='ExecuteShellScript' and 'show_stocks.py' in a.get('Text','')]
        if len(indexes)!=1:raise RuntimeError('Existing stock macro was customized; update its script path manually.')
        action=dict(old['Actions'][indexes[0]]);action['Text']=action_text;file=DATA/'macro_action.xml';file.write_bytes(plistlib.dumps(action))
        apple(f'''on run argv
set actionXML to read POSIX file (item 1 of argv) as «class utf8»
tell application "Keyboard Maestro" to set xml of action {indexes[0]+1} of macro id "{uid}" to actionXML
end run''',file)
        current=plistlib.loads(apple(f'tell application "Keyboard Maestro" to return xml of macro id "{uid}"').encode())
        if old.get('Triggers')!=current.get('Triggers'):raise RuntimeError('Custom hotkey verification failed')
        print('Stock macro updated; custom hotkey preserved.')
    else:
        groups[0]['Macros'][0]['Actions'][0]['Text']=action_text;file=DATA/'stock_pointer.kmmacros';file.write_bytes(plistlib.dumps(groups))
        apple('''on run argv
set macroXML to read POSIX file (item 1 of argv) as «class utf8»
tell application "Keyboard Maestro" to importMacros macroXML disabled false
end run''',file)
        print('Stock macro installed: Control + Option + Command + S.')
    legacy=Path.home()/'Documents/keyboard_maestro';legacy.mkdir(parents=True,exist_ok=True)
    for name,target in [('주식_시세보기.command',ROOT/'show_stocks.command'),('주식_종목편집.command',ROOT/'edit_stocks.command')]:
        dest=legacy/name
        if dest.is_symlink() and dest.resolve()==target:continue
        if dest.exists() or dest.is_symlink():
            print('Existing launcher preserved:',dest);continue
        dest.symlink_to(target)
    for name in ['show_stocks.command','edit_stocks.command']:
        p=ROOT/name;p.chmod(p.stat().st_mode|0o111)
    print('Ready. Stock codes only, one per line; quote popup closes after 5 seconds.')

if __name__=='__main__':
    try:main()
    except Exception as error:print(str(error),file=sys.stderr);raise SystemExit(1)
