# ~/.config/zsh/20-aliases-tools.zsh

has() { command -v "$1" >/dev/null 2>&1; }

# git aliases
alias gc='git commit -m'
alias ga='git add .'
alias gps='git push'
alias gpl='git pull'
alias gpm='git push origin main'
alias gcm='git checkout main'

# cat -> bat (linux는 batcat일 수 있음)
if has bat; then
  alias cat="bat"
  export BAT_THEME="Dracula"
elif has batcat; then
  alias cat="batcat"
  export BAT_THEME="Dracula"
fi

# eza aliases
if has eza; then
  alias ls="eza --icons --git --header"
  alias ll="eza -l --icons --git --header --time-style=long-iso"
  alias lt="eza --tree --level=2 --icons"
fi

# fd 이름 차이
if ! has fd && has fdfind; then
  alias fd="fdfind"
fi

fcollect() {
  command python3 "${ZSH_CONFIG_DIR:A:h}/scripts/fcollect.py" "$@"
}

# yazi wrapper (yazi 없으면 메시지)
y() {
  if ! has yazi; then
    echo "yazi not installed"
    return 127
  fi
  local tmp="$(mktemp -t "yazi-cwd.XXXXXX")"
  yazi "$@" --cwd-file="$tmp"
  local cwd
  cwd="$(command cat -- "$tmp" 2>/dev/null)"
  if [[ -n "$cwd" && "$cwd" != "$PWD" ]]; then
    builtin cd -- "$cwd"
  fi
  rm -f -- "$tmp"
}

export GLOW_STYLE="dark"

# Keep the complete OpenCode UI, but avoid tmux's DEC 2026 frame redraw path.
# Python execs the real PATH executable, so this shell function cannot recurse.
opencode() {
  local bridge="$HOME/.config/opencode/tmux-bridge.py"
  if [[ -n "$TMUX" && -t 0 && -t 1 ]]; then
    if [[ ! -f "$bridge" ]] || ! has python3; then
      print -u2 'OpenCode tmux protection is missing. Rerun dotfiles/install.sh (Python 3 + bridge link).'
      return 127
    fi
    command python3 "$bridge" "$@"
  else
    command opencode "$@"
  fi
}
