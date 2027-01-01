#!/bin/zsh
set -eu
cd "$(dirname "$0")"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
if command -v codex >/dev/null 2>&1; then
  exec python3 -m scopeguard --open --live --port 0
else
  printf '%s\n' '没有检测到 Codex CLI，先打开免登录的回放模式。'
  exec python3 -m scopeguard --open --port 0
fi
