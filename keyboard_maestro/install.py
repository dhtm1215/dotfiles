#!/usr/bin/env python3
"""Install only our image-review macro; preserve the user's other macros/hotkeys."""
import argparse
import datetime
from pathlib import Path
import plistlib
import shlex
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parent
HOME=Path.home()
SUPPORT=HOME/'Library/Application Support/KeyboardMaestroTools'
LEGACY=HOME/'Documents/keyboard_maestro'
TEMPLATE=plistlib.loads((ROOT/'macros/image_review.kmmacros').read_bytes())
GROUP_UID=TEMPLATE[0]['UID']
MACRO_UID=TEMPLATE[0]['Macros'][0]['UID']

def apple(script,*args):
    result=subprocess.run(['/usr/bin/osascript','-e',script,*map(str,args)],capture_output=True,text=True,timeout=30)
    if result.returncode:raise RuntimeError(result.stderr.strip())
    return result.stdout.strip()

def link(source,dest,backup):
    if dest.is_symlink() and dest.resolve()==source.resolve():return
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists() or dest.is_symlink():
        if dest.is_dir() and not dest.is_symlink():raise RuntimeError(f'Directory must not be replaced: {dest}')
        backup.mkdir(parents=True,exist_ok=True,mode=0o700)
        shutil.move(str(dest),str(backup/dest.name))
    dest.symlink_to(source)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--dry-run',action='store_true');parser.add_argument('--files-only',action='store_true');args=parser.parse_args()
    if sys.platform!='darwin':print('Keyboard Maestro image review: macOS only; skipped.');return
    app=Path('/Applications/Keyboard Maestro.app')
    if not app.exists():print('Keyboard Maestro is not installed; install it and run keyboard_maestro/install.py.');return
    print('Image review source:',ROOT)
    print('Runtime data:',SUPPORT/'image_review')
    if args.dry_run:print('Would import/update the image-review macro, preserve existing hotkeys, and link legacy launchers.');return
    SUPPORT.mkdir(parents=True,exist_ok=True,mode=0o700)
    stamp=datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');backup=SUPPORT/'backups'/stamp
    state=SUPPORT/'image_review/state';old_state=LEGACY/'image_review/state'
    if old_state.is_dir():
        state.mkdir(parents=True,exist_ok=True,mode=0o700)
        for source in old_state.glob('*.json'):
            dest=state/source.name
            if not dest.exists():shutil.copy2(source,dest)
        if not old_state.is_symlink():
            backup.mkdir(parents=True,exist_ok=True,mode=0o700)
            shutil.move(str(old_state),str(backup/'image_review_state'))
            old_state.symlink_to(state,target_is_directory=True)
    export=ROOT/'macros/image_review.kmmacros'
    # Backward-compatible paths remain usable; generated sessions/logs are not linked into git.
    for name,source in [('image_review.py',ROOT/'image_review.py'),('image_review.html',ROOT/'image_review.html'),('review_images.command',ROOT/'review_images.command'),('이미지_검수_사용법.md',ROOT/'README.md'),('이미지 바둑판 검수.kmmacros',export)]:link(source,LEGACY/name,backup)
    if args.files_only:print('Legacy links installed; macro update skipped.');return
    script=f'''tell application "Keyboard Maestro"
try
return xml of macro id "{MACRO_UID}"
on error
return ""
end try
end tell'''
    existing=apple(script)
    if existing:
        parsed=plistlib.loads(existing.encode())
        if isinstance(parsed,list):parsed=parsed[0]
        actions=parsed.get('Actions',[])
        indexes=[i for i,a in enumerate(actions) if a.get('MacroActionType')=='ExecuteShellScript' and 'image_review.py' in a.get('Text','')]
        if len(indexes)!=1:raise RuntimeError('Existing macro actions were customized; refusing to overwrite. Update its script path manually.')
        index=indexes[0];action=dict(actions[index]);action['Text']='#!/bin/zsh\nset -eu\nexec '+shlex.quote(sys.executable)+' '+shlex.quote(str(ROOT/'image_review.py'))+' --finder\n'
        backup.mkdir(parents=True,exist_ok=True,mode=0o700);(backup/'macro_before.xml').write_text(existing)
        update=SUPPORT/'image_review_action.xml';update.write_bytes(plistlib.dumps(action))
        apple(f'''on run argv
set actionXML to read POSIX file (item 1 of argv) as «class utf8»
tell application "Keyboard Maestro" to set xml of action {index+1} of macro id "{MACRO_UID}" to actionXML
end run''',update)
        current=plistlib.loads(apple(f'tell application "Keyboard Maestro" to return xml of macro id "{MACRO_UID}"').encode())
        if isinstance(current,list):current=current[0]
        if current.get('Triggers')!=parsed.get('Triggers'):raise RuntimeError('Trigger verification failed')
        print('Existing macro script updated. Custom hotkeys and enabled state preserved.')
    else:
        groups=plistlib.loads(export.read_bytes())
        groups[0]['Macros'][0]['Actions'][0]['Text']='#!/bin/zsh\nset -eu\nexec '+shlex.quote(sys.executable)+' '+shlex.quote(str(ROOT/'image_review.py'))+' --finder\n'
        runtime=SUPPORT/'image_review.kmmacros';runtime.write_bytes(plistlib.dumps(groups))
        apple('''on run argv
set macroXML to read POSIX file (item 1 of argv) as «class utf8»
tell application "Keyboard Maestro" to importMacros macroXML disabled false
end run''',runtime)
        print('Image review macro installed. Default hotkey: Control + Option + Command + I.')
    for source in [ROOT/'review_images.command',Path(__file__)]:source.chmod(source.stat().st_mode|0o111)
    print('Done. Finder selection → configured hotkey → browser review grid.')

if __name__=='__main__':
    try:main()
    except Exception as error:print(str(error),file=sys.stderr);raise SystemExit(1)
