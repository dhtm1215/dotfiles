#!/usr/bin/env python3
"""Open a local Finder directory in a NEW iTerm tab, never type into an old session."""
import argparse
import json
import os
from pathlib import Path
import pwd
import shlex
import subprocess
import sys
from urllib.parse import unquote,urlparse

FINDER_SCRIPT=r'''
ObjC.import("AppKit");
var active=ObjC.unwrap($.NSWorkspace.sharedWorkspace.frontmostApplication.bundleIdentifier);
if(active!=="com.apple.finder")throw Error("Finder 창에서 실행해 주세요.");
var finder=Application("Finder"),selection=finder.selection(),result;
if(selection.length){result={url:selection[0].url(),kind:"selection",count:selection.length};}
else{var windows=finder.finderWindows();if(windows.length){result={url:windows[0].target().url(),kind:"window",count:0};}
else{result={url:finder.desktop.url(),kind:"desktop",count:0};}}
JSON.stringify(result);
'''

ITERM_SCRIPT=r'''
on run argv
set shellCommand to item 1 of argv
tell application id "com.googlecode.iterm2"
    if (count of windows) is 0 then
        set newWindow to create window with default profile command shellCommand
        set newSession to current session of newWindow
    else
        set targetWindow to current window
        if targetWindow is missing value then set targetWindow to first window
        tell targetWindow
            set newTab to create tab with default profile command shellCommand
        end tell
        set newSession to current session of newTab
    end if
    activate
    return id of newSession
end tell
end run
'''

def finder_path():
    p=subprocess.run(['/usr/bin/osascript','-l','JavaScript','-e',FINDER_SCRIPT],capture_output=True,text=True,timeout=20)
    if p.returncode:raise RuntimeError(p.stderr.strip() or 'Finder 경로를 읽지 못했습니다.')
    info=json.loads(p.stdout);url=urlparse(info['url'])
    if url.scheme!='file' or url.netloc not in ('','localhost'):raise RuntimeError('로컬 폴더 경로를 확인할 수 없습니다. 파일 또는 폴더를 직접 선택하세요.')
    path=Path(unquote(url.path))
    if info['kind']=='window' and path.suffix.lower() in ('.savedsearch','.cannedsearch'):raise RuntimeError('검색 결과·최근 항목에서는 파일 또는 폴더를 직접 선택하세요.')
    return directory_for(path)

def directory_for(value):
    p=Path(value).expanduser().absolute()
    if p.is_dir():return p
    if p.is_file():return p.parent
    raise ValueError('파일 또는 폴더가 없거나 접근할 수 없습니다: '+str(p))

def shell_command(directory,shell=None):
    shell=shell or pwd.getpwuid(os.getuid()).pw_shell or '/bin/zsh'
    if not Path(shell).is_file():raise ValueError('로그인 셸을 찾지 못했습니다: '+shell)
    script='cd -- '+shlex.quote(str(directory))+' && exec '+shlex.quote(shell)+' -l'
    return '/bin/sh -c '+shlex.quote(script)

def open_tab(directory):
    return open_command(shell_command(directory))

def open_command(command):
    result=subprocess.run(['/usr/bin/osascript','-e',ITERM_SCRIPT,command],capture_output=True,text=True,timeout=30)
    if result.returncode:raise RuntimeError(result.stderr.strip() or 'iTerm 새 탭을 열지 못했습니다.')
    return result.stdout.strip()

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--path',help='Finder 대신 지정한 파일/폴더로 열기');parser.add_argument('--dry-run',action='store_true');args=parser.parse_args()
    target=directory_for(args.path) if args.path else finder_path()
    if args.dry_run:print(json.dumps({'directory':str(target),'command':shell_command(target)},ensure_ascii=False));return
    session=open_tab(target);print(json.dumps({'directory':str(target),'newSession':session},ensure_ascii=False))

if __name__=='__main__':
    try:main()
    except Exception as error:
        print(str(error),file=sys.stderr)
        try:subprocess.run(['/usr/bin/osascript','-e','on run argv\ndisplay notification (item 1 of argv) with title "Finder → iTerm 새 탭"\nend run',str(error)],capture_output=True,timeout=5)
        except Exception:pass
        raise SystemExit(1)
