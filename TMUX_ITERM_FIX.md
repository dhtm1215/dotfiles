# iTerm2에서 tmux pane 전환 지연 방지

## 원인과 적용 범위

iTerm2 3.7.7은 OSC 12/112로 커서 색상을 변경할 때 프로필을 갱신하면서
비싼 스택 추적을 수행한다. 프로그램마다 커서 색상이 다르면 tmux pane을
전환할 때도 이 경로가 실행되어 키 입력과 화면 반응이 지연될 수 있다.

실제 환경에서 `Ctrl+b → 방향키` 입력 후 pane 선택까지의 중앙값은
수정 전 약 214ms, 수정 후 약 8~18ms였다. 환경별 수치는 다를 수 있다.

- [upstream 수정 e7afffac8d08](https://github.com/gnachman/iTerm2/commit/e7afffac8d08)
- `tmux.conf`에 저장한 우회:

```tmux
set -as terminal-overrides ',xterm-256color:Cs@:Cr@'
```

외부 터미널의 `TERM`이 `xterm-256color`인 연결에서 커서 색상 설정·초기화만
차단한다. 글자 색상, true color, 커서 모양은 유지된다. 같은 TERM을 사용하는
다른 터미널에도 적용되며, iTerm2 네이티브 통합(`tmux -CC`)은 필요하지 않다.

## 다른 기기에서 적용

새 기기에서는 저장소를 복제하고 `./install.sh`를 실행한다.
설치 스크립트가 저장소의 `tmux.conf`를 `~/.tmux.conf`에 연결하므로,
새 tmux 서버와 클라이언트에 자동 적용된다.

이미 이 저장소를 설치한 기기에서는 변경 사항을 받은 뒤 설정을 읽는다.
로컬 변경이 있으면 먼저 확인·보존한다.

```bash
cd ~/dotfiles
git pull --ff-only
tmux source-file ~/.tmux.conf
```

**기존 클라이언트는 한 번 detach/attach해야 터미널 capability 변경이 반영된다.**
현재 tmux에서 `Ctrl+b` 다음 `d`로 연결만 끊은 후, tmux 바깥 셸에서
기존 세션에 다시 접속한다. `svg`는 실제 사용하는 세션 이름으로 바꾼다.

```bash
tmux attach-session -t svg
```

새 세션·pane을 만들거나 `tmux kill-server`를 실행할 필요는 없다.
실행 중인 작업은 그대로 유지된다.

## 확인

연결한 터미널에서 다음을 실행한다.

```bash
tmux info | grep -E 'Cs:|Cr:'
```

`Cs`와 `Cr`가 모두 `[missing]`이면 우회가 적용된 것이다.
upstream 수정이 포함된 iTerm2 버전으로 업데이트한 뒤에는 위 override를
제거하고 클라이언트를 다시 연결해 프로그램별 커서 색상을 복원할 수 있다.
