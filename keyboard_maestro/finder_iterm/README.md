# Finder 경로 → iTerm 새 탭

Finder가 앞에 있을 때 **⌃⌥⌘T**를 누릅니다.

- 폴더 선택: 그 폴더에서 새 탭 열기
- 파일 선택: 그 파일이 있는 폴더에서 새 탭 열기
- 선택 없음: 맨 앞 Finder 창의 폴더
- Finder 창도 없음: 바탕화면 폴더
- 여러 항목 선택: 첫 선택 항목 기준
- 검색 결과/최근 항목: 실제 파일 또는 폴더를 선택해야 함

iTerm이 실행 중이면 현재 창에 **새 탭**을 만듭니다. iTerm 창이 없으면 새 창을 만듭니다. 기본 프로필의 색상·글꼴과 사용자 로그인 셸을 사용합니다. `cd`를 기존 세션에 입력하거나 기존 탭을 닫지 않습니다. 공백·한글·따옴표가 있는 경로도 처리합니다.

처음 실행할 때 macOS가 요청하면 Keyboard Maestro Engine/osascript의 Finder·iTerm 제어 권한을 허용하세요. Finder가 앞에 있지 않으면 잘못된 폴더를 여는 대신 안내 후 중단합니다.

## 설치

```sh
python3 ~/dotfiles/keyboard_maestro/finder_iterm/install.py
```

`~/dotfiles/install.sh`에도 포함되어 있습니다. 단축키는 Keyboard Maestro → **Finder 터미널** → **Finder 경로를 iTerm 새 탭으로**의 Hot Key Trigger에서 바꿀 수 있습니다. 재설치해도 변경한 핫키를 유지합니다.

명령줄에서 경로를 직접 지정할 수도 있습니다.

```sh
python3 ~/dotfiles/keyboard_maestro/finder_iterm/open_iterm.py --path ~/Downloads
```
