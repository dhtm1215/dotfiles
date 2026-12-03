# dotfiles

새 환경에서 한 번에 세팅하는 용도.

## 설치

```bash
git clone https://github.com/dhtm1215/dotfiles.git ~/dotfiles
cd ~/dotfiles
./install.sh
exec zsh
```

`install.sh` 하나로 Python 3, OpenCode tmux 스트리밍 우회, OpenCode CLI 설정,
macOS의 iTerm2·Meslo Nerd Font 설치/등록 검증·기본 프로필까지 적용한다.
OpenCode V2 실행 파일과 로그인 정보는 별도로 준비한다.
`import-migration.sh`는 이전 PC의 **전체 Brewfile 앱 목록**까지 복원할 때만 추가 실행한다.

이미 패키지는 설치되어 있고 링크만 다시 걸고 싶으면:

```bash
~/dotfiles/install.sh --skip-packages
```

무엇을 바꿀지 먼저 보고 싶으면:

```bash
~/dotfiles/install.sh --dry-run
```

## 적용되는 것

- `~/.config/zsh` -> `~/dotfiles/zsh`
- `~/.zshrc` -> `~/dotfiles/zsh/zshrc`
- `~/.p10k.zsh` -> `~/dotfiles/p10k.zsh`
- `~/.config/nvim` -> `~/dotfiles/nvim`
- `~/.config/opencode/cli.json` -> `~/dotfiles/opencode/cli.json` (애니메이션·스크롤 설정)
- `~/.config/opencode/tmux-bridge.py` -> `~/dotfiles/scripts/opencode-tmux.py` (tmux 스트리밍 동기화 우회)
- `~/.tmux.conf` -> `~/dotfiles/tmux.conf`
- `~/.gitconfig` -> `~/dotfiles/.gitconfig`
- `~/.config/starship.toml` -> `~/dotfiles/starship.toml`
- `~/.tmux/plugins/tpm` 및 tmux 플러그인
- macOS Homebrew 패키지 목록: `Brewfile`
- macOS VisiData Parquet 지원: `vd 파일.parquet`로 바로 열기
- iTerm2 프로필: `iterm2/DynamicProfiles/*.json`
  - 기본 프로필: Catppuccin Mocha, MesloLGS NF 12, ligatures/투명도/blur/status bar/toolbelt 끔
  - 외형: Minimal, 탭 위쪽, 탭 하나일 때도 tab bar 표시

기존 파일/디렉터리가 있으면 삭제하지 않고 `*.bak.YYYYMMDD_HHMMSS`로 백업한 뒤 링크한다.
iTerm2 프로필은 내용이 바뀔 때만 복사하며, 기존 프로필과 환경설정 백업은
`~/Library/Application Support/iTerm2/DotfilesBackups/`에 둔다.

Homebrew의 VisiData와 `uv`가 이미 설치된 Mac에서 Parquet 지원만 다시 설정하려면
`bash ~/dotfiles/scripts/setup-visidata-parquet.sh`를 실행한다. `pyarrow`는
VisiData의 사용자용 `plugins-deps`에 설치된다.

### 검색한 파일을 브라우저에 끌어놓기

Finder에서 `⌃⌥⌘T`로 현재 폴더를 iTerm에서 열고 `fcollect -e svg -n '파일명 일부'`를 실행한다.
파일명과 확장자 중 하나만 지정해도 된다. 검색은 하위 폴더까지 내려간다.
작은 창의 묶음 버튼을 업로드 영역으로 끌어놓으면 원본 파일이 전달된다.
묶음당 최대 500개이며 같은 이름의 파일은 별도 묶음에 넣는다.
Finder의 대상 폴더에 끌어놓으면 검색된 파일을 복사한다. 원본은 그대로 남는다.
`--list`는 목록만 출력하고 `--copy`는 임시 폴더로 파일을 복사한다.
드래그 창은 macOS Command Line Tools의 Swift 컴파일러로 첫 실행 때 빌드된다.

### 설치 검증

```bash
python3 scripts/check-terminal.py
python3 -m unittest discover -s scripts/tests -v
```

검증은 설치 링크, Python, zsh 자동 우회 로딩, CLI/iTerm2 프로필과 필터 동작을 확인한다.
macOS 설치 시에는 폰트 파일 존재뿐 아니라 실제 폰트 등록과 아이콘 글리프도 검사한다.
버전별 모든 성능 문제를 보장하는 테스트는 아니며, 이번에 개선을 확인한
OpenCode→tmux의 DEC 2026 프레임 경계만 우회한다.

## PC 옮기기 전 현재 머신에서 할 일

현재 Mac의 앱/터미널 설정을 repo로 다시 뽑는다.

```bash
cd ~/dotfiles
./scripts/export-migration.sh
git status --short
```

생성/갱신되는 파일:

- `Brewfile`: Homebrew formula, cask, tap 목록
- `iterm2/DynamicProfiles/*.json`: iTerm2 프로필/키맵/색상 등 portable profile 설정
- `tmux.conf`: 현재 `~/.tmux.conf`가 repo symlink가 아니면 실제 사용 중인 tmux 설정

`git diff`로 내용 확인 후 커밋/푸시하면 새 PC에서 그대로 받을 수 있다.

전체 `com.googlecode.iterm2.plist`는 최근 경로, 창 위치, 설치 UUID 같은 로컬 정보가 섞이므로 repo에 넣지 않는다.

## 새 PC에서 복원 순서

```bash
git clone https://github.com/dhtm1215/dotfiles.git ~/dotfiles
cd ~/dotfiles
./install.sh
exec zsh
```

이전 PC의 전체 앱 목록도 복원하려면 `./scripts/import-migration.sh`를 추가 실행한다.

먼저 무엇이 바뀌는지 보고 싶으면:

```bash
./install.sh --dry-run
./scripts/import-migration.sh --dry-run
```

iTerm2가 실행 중이면 복원 후 한 번 재시작해야 기본 프로필과 외형 설정이 새 탭에 모두 반영된다.
패키지는 건드리지 않고 터미널 프로필만 다시 적용하려면 `bash scripts/setup-terminal.sh --skip-packages`를 사용한다.

## 수동으로 옮길 것

아래 항목은 비밀 정보라서 repo에 넣지 않는다.

- `~/.ssh`: SSH key, `config`, known_hosts
- GPG key, 인증서, password manager export
- 각 서비스 로그인 세션, 브라우저 프로필, 2FA 복구 코드

새 PC에서는 SSH key를 새로 만들거나, 안전한 경로로 별도 이전한다.

## OpenCode + tmux 렉 방지

tmux 안에서 OpenCode 스트리밍이 다른 pane의 입력까지 느리게 하면
zsh의 `opencode` 함수가 `scripts/opencode-tmux.py`를 자동으로 사용한다.
OpenCode가 tmux에 보내는 DEC 2026 프레임 경계만 제거하며 전체 TUI,
Markdown, 색상, 마우스, 터미널 크기는 유지한다. tmux 밖이나 파이프 출력은
원래 실행 파일로 직접 전달한다. 적용 전 열린 셸은 다음으로 갱신한다.

```zsh
source ~/.config/zsh/20-aliases-tools.zsh
opencode -s <session-id>
```

우회를 사용하지 않는 비교 실행은 `command opencode`로 한다.

### 선택 사항: iTerm2 네이티브 통합

위 자동 우회와 별개로 iTerm2 네이티브 통합을 사용할 수 있다.
기존 세션과 실행 중인 앱은 유지되고, tmux pane을 iTerm2가 직접 표시한다.

```bash
~/dotfiles/scripts/tmux-iterm.sh       # dot 세션 생성 또는 연결
~/dotfiles/scripts/tmux-iterm.sh work  # 원하는 세션 이름
```

tmux 밖의 iTerm2 탭에서 실행한다. 연결만 끊으려면 iTerm2의
`Shell > tmux > Detach`를 사용한다. 네이티브 창/탭을 닫으면 tmux 창까지
종료될 수 있으므로, 세션을 보존할 때는 Detach를 사용한다.

## Keyboard Maestro 이미지 검수 (macOS)

`keyboard_maestro/`에서 Finder 이미지 바둑판 검수기와 매크로를 관리한다.
Keyboard Maestro가 설치된 Mac에서는 `./install.sh`가 함께 연결하며,
이 기능만 설치/갱신하려면 다음을 실행한다.

```bash
python3 ~/dotfiles/keyboard_maestro/install.py
```

Finder에서 이미지 선택 후 기본 핫키 **⌃⌥⌘I**로 연다. 카드 선택 후 **Space**로
불량 체크, Shift 범위 선택, ⌘클릭·⌘A 다중 선택, 원본 확대와 불량 파일명 복사를 지원한다.
단축키는 Keyboard Maestro에서 직접 변경할 수 있고 재설치할 때도 유지한다.
체크 기록·임시 HTML은 `~/Library/Application Support/KeyboardMaestroTools/`에 보관하며
이미지 원본·인증 정보·검수 기록은 Git에 넣지 않는다. 자세한 사용법은
[`keyboard_maestro/README.md`](keyboard_maestro/README.md)를 참고한다.

한국 주식·ETF 시세는 **⌃⌥⌘S**로 마우스 포인터 옆에 5초간 표시한다.
종목은 `keyboard_maestro/stocks/stocks.txt`에서 코드만 편집한다.
[`keyboard_maestro/stocks/README.md`](keyboard_maestro/stocks/README.md)에 표시 기준과 단독 설치 방법이 있다.

## 지원

- macOS: Homebrew 기반 패키지 설치
- Arch/Nyarch: pacman 기반 패키지 설치
- Ubuntu/Debian 계열: apt 기반 기본 패키지 설치

Ubuntu/Debian에서 `yazi`, `starship`은 저장소 상황에 따라 수동 설치가 필요할 수 있다.
