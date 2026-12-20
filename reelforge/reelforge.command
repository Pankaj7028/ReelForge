#!/bin/bash
# ReelForge launcher for macOS. Double-click in Finder (first time: right-click > Open).
cd "$(dirname "$0")" || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$PATH"
export HF_HUB_DISABLE_SYMLINKS_WARNING=1

if ! command -v uv >/dev/null 2>&1; then
  echo "uv is missing. Install it with: brew install uv"; read -r -p "Press Enter to close"; exit 1
fi
if [ ! -x ".venv/bin/reelforge" ]; then
  echo "First run: installing ReelForge (a few minutes)..."
  uv sync || { read -r -p "Install failed. Press Enter to close"; exit 1; }
fi
if [ ! -d "renderer/node_modules" ]; then
  echo "First run: installing the video renderer..."
  (cd renderer && npm install) || { read -r -p "npm install failed. Press Enter to close"; exit 1; }
fi

# caffeinate stops the Mac from idle-sleeping while ReelForge is open (a run takes 5-20 minutes).
exec caffeinate -i .venv/bin/reelforge ui "$@"
