# Finder 이미지 바둑판 검수

주식 시세 팝업은 [`stocks/README.md`](stocks/README.md)를 참고하세요. 기본 핫키는 **⌃⌥⌘S**, 종목 목록은 `stocks/stocks.txt`입니다.

Finder 폴더를 iTerm 새 탭으로 여는 기능은 [`finder_iterm/README.md`](finder_iterm/README.md)를 참고하세요. 기본 핫키는 **⌃⌥⌘T**입니다.

**Finder 파일명 복사:** Finder에서 파일을 선택하고 **⌃⌥⌘F**를 누르면 경로 없이 확장자를 포함한 이름만 한 줄에 하나씩 클립보드에 들어갑니다. Sheets·Excel에서는 한 열로 붙여넣을 수 있고, VisiData에서는 `zP`로 붙여넣습니다. 개별 설치: `python3 ~/dotfiles/keyboard_maestro/finder_filenames/install.py`.

**Finder Google Drive 링크 복사:** Finder의 Google Drive에서 파일이나 폴더를 선택하고 **⌃⌥⌘G**를 누르면 머리글 없이 `이름 / Drive URL` 두 열이 클립보드에 들어갑니다. Drive ID를 읽을 수 없는 항목은 `링크 없음`으로 표시됩니다. 스트리밍 폴더의 로컬 메타데이터만 읽으므로 파일 본문과 공유 권한은 건드리지 않습니다. 위 Finder 파일명 복사와 같은 명령으로 설치됩니다.

**클립보드 → VisiData:** 엑셀 범위나 JSON·CSV를 **⌘C**로 복사한 뒤 **⌘⌃⌥E**를 누르면 iTerm 새 탭에서 `vd`로 열립니다. JSON, 탭으로 구분된 표, 여러 줄 CSV를 구분하고 그 외에는 일반 텍스트로 엽니다. 엑셀에서 복사한 탭 구분 표는 첫 줄도 데이터로 표시합니다. 클립보드는 바꾸지 않으며, 편집 결과를 남기려면 VisiData에서 별도로 저장하세요. 개별 설치: `python3 ~/dotfiles/keyboard_maestro/clipboard_vd/install.py`.

번호 클립보드는 [`numbered_clipboard/README.md`](numbered_clipboard/README.md)를 참고하세요. **⌘⌃C/V → 0–9**로 저장/붙여넣기, **F10**으로 마우스 옆 목록을 켜거나 끕니다.

## dotfiles 설치

코드·HTML·매크로는 `~/dotfiles/keyboard_maestro/`에서 관리합니다.

```sh
python3 ~/dotfiles/keyboard_maestro/install.py
```

Keyboard Maestro가 설치되어 있으면 `~/dotfiles/install.sh`에도 이 설치 단계가 포함됩니다.
다른 매크로는 수정하지 않고, 기존 이미지 검수 매크로의 사용자 지정 핫키도 유지합니다.
기존 `~/Documents/keyboard_maestro` 실행 경로는 심볼릭 링크로 계속 사용할 수 있습니다.
새 PC에서도 Python 3와 Keyboard Maestro 설치 후 같은 명령으로 연결할 수 있습니다.

## 실행

1. Finder에서 이미지 파일을 여러 개 선택합니다. 300개처럼 대량으로 선택해도 됩니다.
2. **⌃⌥⌘I** (Control + Option + Command + I)를 누릅니다.
3. 기본 브라우저에 이미지 검수 페이지가 열립니다.

핫키를 쓰지 않으려면 `review_images.command`를 더블클릭해도 됩니다.

### 단축키 바꾸기

Keyboard Maestro → **이미지 검수** 그룹 → **Finder 선택 이미지 바둑판 검수** 매크로 → **Hot Key Trigger**를 클릭하여 원하는 키를 누르세요. 스크립트 수정이나 재설치는 필요 없습니다. 다운로드 매크로와 별개입니다.

## 기능

- **열 수**: 2 / 4 / 6 / 8열 실시간 전환
- **썸네일 크기**: 전체 카드의 이미지 표시 높이를 80~640px로 조절. 열 수는 유지됩니다.
- **파일명 검색**: 문항코드·UUID·파일명 일부로 필터
- **카드 선택**: 클릭으로 한 장 선택, ⌘클릭으로 개별 추가/해제, Shift+클릭으로 사각형 범위 선택
- **키보드 검수**: 방향키로 카드 이동, Shift+방향키로 범위 선택, ⌘A로 현재 표시된 이미지 전체 선택
- **Space 불량 체크**: 선택한 이미지들을 한 번에 체크. 선택한 이미지가 전부 불량이면 한 번에 해제. 체크 중에는 Space의 자동 반복을 무시
- **원본 확대**: 이미지 더블클릭 / Enter / 확대 버튼으로 100% 크기 표시. 큰 이미지는 스크롤해서 확인하고 화면 맞춤도 가능
- **배경**: 흰색 / 검은색 / 체커보드. 확대 화면에도 동일하게 적용
- **정렬**: 파일명 / 파일 용량 / 수정일 / 이미지 면적. 오름·내림차순 전환
- **불량 체크**: 카드 또는 확대 화면의 체크박스로 지정
- **불량만 보기**: 체크한 이미지만 필터
- **불량 파일명 복사**: 체크된 파일명만 한 줄씩 복사하여 스프레드시트에 붙여넣기. 확장자 제외 옵션 제공
- **불량 목록 TXT**: 클립보드 권한이 없을 때도 텍스트 파일로 저장 가능
- **Finder**: 원본 파일을 삭제·수정하지 않고 해당 위치에서 선택

### 확대 화면 단축키

- `←` / `→`: 현재 필터에 해당하는 이전·다음 이미지
- `B`: 불량 체크 토글
- `Esc`: 확대 화면 닫기

## 형식과 원본

- PNG, JPG/JPEG, SVG, GIF, WebP, AVIF, BMP, ICO, APNG
- SVG는 PNG로 변환하지 않고 **원본 SVG를 브라우저에서 직접 렌더링**합니다.
- SVG의 100% 크기는 원본 width/height 또는 viewBox를 기준으로 표시합니다.
- 브라우저가 해당 형식을 지원하지 않거나 원본이 손상된 경우 카드에 오류가 표시됩니다. Finder에서 원본을 확인할 수 있습니다.
- HEIC/TIFF/PDF는 이 브라우저 기반 뷰어의 대상에서 제외하며, 선택해도 원본을 건드리지 않습니다.
- 이미지의 외부 링크·스크립트는 허용하지 않습니다. 외부 이미지/폰트 참조에 의존하는 SVG는 다르게 보일 수 있으므로 이때는 원본도 확인하세요.

## 저장 및 개인정보

- `~/Library/Application Support/KeyboardMaestroTools/image_review/sessions/날짜시간/`: 생성된 HTML, 선택 파일 목록, 실행 로그
- 같은 데이터 폴더의 `state/`: 불량 체크 기록. 같은 이미지 목록을 다시 열면 체크를 복원합니다. 선택 목록 또는 파일 수정시각이 바뀌면 별도 검수 묶음으로 취급합니다.
- 원본 이미지 파일은 **변경하지 않습니다**. 외부 서버로 업로드하지 않습니다.
- 검수용 서버는 `127.0.0.1`의 임의 포트에서만 열리고 임의 접근 토큰을 사용합니다. 같은 네트워크의 다른 컴퓨터에는 공개되지 않습니다.
- 검수 페이지의 **종료** 버튼으로 서버를 끌 수 있습니다. 6시간 사용하지 않으면 자동 종료됩니다. 종료 후에는 Finder에서 핫키로 다시 열면 됩니다.
- 생성된 `index.html`은 로컬 서버용이므로 그 파일만 더블클릭하지 말고 핫키/실행 파일로 여세요.

macOS가 요청하면 Keyboard Maestro Engine의 **Finder 제어**, **문서/다운로드 폴더 접근**, **손쉬운 사용** 권한을 허용하세요.

## 코드와 데이터 분리

검수 기록·선택 이미지 경로·생성 HTML·백업은 Git 저장소 밖에 둡니다.
이 도구는 Google 인증 키가 필요하지 않으며 키를 복사하거나 업로드하지 않습니다.
`IMAGE_REVIEW_DATA_DIR` 환경 변수로 실행 데이터 경로를 따로 지정할 수 있습니다.

## 검증

```sh
cd ~/dotfiles
python3 -m unittest discover -s keyboard_maestro/tests -v
python3 keyboard_maestro/install.py --dry-run
```

300개 SVG를 대상으로 브라우저에서 클릭·방향키·Shift 범위 선택·⌘클릭·⌘A·Space 일괄 체크/해제와 체크 복원도 확인했습니다.
