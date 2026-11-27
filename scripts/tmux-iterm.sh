#!/usr/bin/env bash
set -euo pipefail

# iTerm2 native tmux integration avoids the text-mode client redraw path.
# Run from an iTerm2 shell, not from inside a tmux pane.
if [ -n "${TMUX:-}" ]; then
  echo 'Run this from an iTerm2 tab outside tmux.' >&2
  exit 1
fi

if [ "${TERM_PROGRAM:-}" != 'iTerm.app' ]; then
  echo 'This launcher requires iTerm2.' >&2
  exit 1
fi

exec tmux -CC new-session -A -s "${1:-dot}"
