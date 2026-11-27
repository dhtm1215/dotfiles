#!/bin/zsh
set -eu
HERE="${0:A:h}"
for PYTHON in /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3; do
  if [[ -x "$PYTHON" ]]; then
    exec "$PYTHON" "$HERE/image_review.py" --finder
  fi
done
print -u2 'Python 3를 설치해 주세요.'
exit 1
