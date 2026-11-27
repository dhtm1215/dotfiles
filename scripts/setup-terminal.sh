#!/usr/bin/env bash
set -euo pipefail

DRY_RUN=0
SKIP_PACKAGES=0
for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=1 ;;
    --skip-packages) SKIP_PACKAGES=1 ;;
    *) echo "unknown option: $arg" >&2; exit 1 ;;
  esac
done

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
log() { printf '[terminal] %s\n' "$*"; }
run() {
  if [ "$DRY_RUN" -eq 1 ]; then
    printf '[dry-run]'
    printf ' %q' "$@"
    printf '\n'
  else
    "$@"
  fi
}

if [ "$(uname -s)" != Darwin ]; then
  log 'iTerm2 setup skipped on non-macOS; OpenCode tmux bridge still applies'
  exit 0
fi

if ! command -v brew >/dev/null 2>&1; then
  for brew_bin in /opt/homebrew/bin/brew /usr/local/bin/brew; do
    if [ -x "$brew_bin" ]; then
      eval "$("$brew_bin" shellenv)"
      break
    fi
  done
fi

if [ "$SKIP_PACKAGES" -eq 0 ]; then
  if command -v brew >/dev/null 2>&1; then
    for cask in iterm2 font-meslo-lg-nerd-font; do
      if [ "$cask" = iterm2 ] && [ -d /Applications/iTerm.app ]; then
        log 'using existing iTerm2 app (including manual installations)'
      elif [ "$cask" = font-meslo-lg-nerd-font ] && {
        [ -f "$HOME/Library/Fonts/MesloLGSNerdFont-Regular.ttf" ] ||
        [ -f /Library/Fonts/MesloLGSNerdFont-Regular.ttf ];
      }; then
        log 'using existing Meslo Nerd Font; registration is checked below'
      elif brew list --cask "$cask" >/dev/null 2>&1; then
        log "already installed: $cask"
      else
        run brew install --cask "$cask"
      fi
    done
  elif [ "$DRY_RUN" -eq 1 ]; then
    log 'would install iTerm2 and font-meslo-lg-nerd-font after Homebrew setup'
  else
    log 'Homebrew is required to install iTerm2 and Nerd Font' >&2
    exit 1
  fi
fi

# Verify actual font registration, not just the presence of .ttf files.
if xcrun --find swift >/dev/null 2>&1; then
  if [ "$DRY_RUN" -eq 1 ]; then
    run xcrun swift "$ROOT/bootstrap/register-nerd-font.swift"
  elif ! xcrun swift "$ROOT/bootstrap/register-nerd-font.swift"; then
    if [ "$SKIP_PACKAGES" -eq 0 ]; then
      exit 1
    fi
    log 'Nerd Font unavailable; rerun without --skip-packages to install it'
  fi
else
  log 'Swift unavailable: Nerd Font registration was not verified'
  if [ "$SKIP_PACKAGES" -eq 0 ] && [ "$DRY_RUN" -eq 0 ]; then
    log 'Install Xcode command line tools, then rerun installation' >&2
    exit 1
  fi
fi

run python3 - "$ROOT/iterm2/DynamicProfiles" <<'PY'
import json
from pathlib import Path
import sys
import uuid

seen = set()
for path in sorted(Path(sys.argv[1]).glob("*.json")):
    data = json.loads(path.read_text())
    for profile in data["Profiles"]:
        if not profile.get("Name") or not profile.get("Guid"):
            raise SystemExit(f"Invalid iTerm2 profile (Name/Guid required): {path.name}")
        guid = str(uuid.UUID(profile["Guid"]))
        if guid in seen:
            raise SystemExit(f"Duplicate iTerm2 profile Guid: {path.name}")
        seen.add(guid)
print("[terminal] Dynamic Profile names and GUIDs verified")
PY

dst_dir="$HOME/Library/Application Support/iTerm2/DynamicProfiles"
backup_dir="$HOME/Library/Application Support/iTerm2/DotfilesBackups/$(date +%Y%m%d_%H%M%S)_$$"
run mkdir -p "$dst_dir"
for src in "$ROOT/iterm2/DynamicProfiles/"*.json; do
  [ -f "$src" ] || continue
  dst="$dst_dir/$(basename "$src")"
  if [ -f "$dst" ] && cmp -s "$src" "$dst"; then
    log "unchanged profile: $(basename "$src")"
    continue
  fi
  if [ -e "$dst" ] || [ -L "$dst" ]; then
    run mkdir -p -m 700 "$backup_dir"
    run cp -p "$dst" "$backup_dir/$(basename "$dst")"
  fi
  run cp "$src" "$dst"
done

# Export before changing defaults; backups must stay outside DynamicProfiles.
if defaults read com.googlecode.iterm2 >/dev/null 2>&1; then
  run mkdir -p -m 700 "$backup_dir"
  run defaults export com.googlecode.iterm2 "$backup_dir/preferences.plist"
fi
run defaults write com.googlecode.iterm2 TabStyleWithAutomaticOption -int 5
run defaults write com.googlecode.iterm2 TabViewType -int 0
run defaults write com.googlecode.iterm2 HideTab -bool false
run defaults write com.googlecode.iterm2 'Default Bookmark Guid' -string 'B450D62C-C781-4DBA-91DD-C721063BAF88'
log 'Catppuccin Mocha + Meslo Nerd Font configured; ligatures/blur/transparency disabled'
if pgrep -x iTerm2 >/dev/null 2>&1; then
  log 'iTerm2 is running: profiles reload live; quit/reopen when safe to apply the default profile'
  log 'No terminal sessions were closed or restarted by this installer'
fi
