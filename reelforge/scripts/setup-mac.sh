#!/bin/bash
# ReelForge one-shot setup for macOS (Apple Silicon). Safe to re-run: every step is idempotent.
#
#   bash scripts/setup-mac.sh            # install + verify (unit tests, typecheck, preflight)
#   bash scripts/setup-mac.sh --demo     # also render an offline demo video (~3-5 min)
#
# Exit codes: 0 = ready, 2 = a manual step is needed (message explains it), 1 = a step failed.
set -uo pipefail

cd "$(dirname "$0")/.." || exit 1
ROOT="$(pwd)"
export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$PATH"
export HF_HUB_DISABLE_SYMLINKS_WARNING=1
DEMO=0; [ "${1:-}" = "--demo" ] && DEMO=1

step() { printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }
ok()   { printf '\033[1;32m    OK\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m    WARN\033[0m %s\n' "$*"; }
fail() { printf '\033[1;31m    FAIL\033[0m %s\n' "$*"; exit 1; }
manual() { printf '\033[1;35m    MANUAL STEP NEEDED:\033[0m %s\n' "$*"; exit 2; }

step "System"
[ "$(uname -s)" = "Darwin" ] || fail "This script is for macOS."
ARCH="$(uname -m)"
if [ "$ARCH" = "arm64" ]; then ok "Apple Silicon, macOS $(sw_vers -productVersion)"; else warn "Not arm64 ($ARCH); should still work"; fi
FREE_GB=$(df -g "$ROOT" | awk 'NR==2 {print $4}')
if [ "${FREE_GB:-0}" -ge 5 ]; then ok "${FREE_GB} GB free disk"; else warn "Only ${FREE_GB} GB free; ReelForge needs ~3 GB plus ~50 MB per video"; fi

step "Xcode Command Line Tools"
if xcode-select -p >/dev/null 2>&1; then ok "installed"; else
  xcode-select --install >/dev/null 2>&1 || true
  manual "A macOS dialog was opened to install the Command Line Tools. Click Install, wait for it to finish, then re-run this script."
fi

step "Homebrew"
if command -v brew >/dev/null 2>&1; then ok "$(brew --version | head -1)"; else
  manual "Homebrew is not installed and needs your Mac password. Run this in Terminal yourself, then re-run this script:
    /bin/bash -c \"\$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)\"
  Afterwards run the 'eval ...' lines Homebrew prints (they add brew to your PATH)."
fi

step "uv, ffmpeg, node"
for pkg in uv ffmpeg node; do
  if command -v "$pkg" >/dev/null 2>&1; then ok "$pkg present"; else
    brew install "$pkg" || fail "brew install $pkg"
    ok "$pkg installed"
  fi
done
NODE_MAJOR=$(node -p 'process.versions.node.split(".")[0]')
if [ "$NODE_MAJOR" -lt 20 ]; then
  brew upgrade node || brew install node || fail "Node $NODE_MAJOR is too old; need 20+ (22+ recommended)"
fi
ok "node $(node --version), ffmpeg $(ffmpeg -version | head -1 | awk '{print $3}'), $(uv --version)"

step "Launcher permissions"
xattr -dr com.apple.quarantine "$ROOT" 2>/dev/null || true
chmod +x "$ROOT/reelforge.command" "$ROOT"/scripts/*.sh
ok "reelforge.command is executable"

step "Python environment (uv sync)"
uv sync --group dev || fail "uv sync"
[ -x .venv/bin/reelforge ] || fail ".venv/bin/reelforge missing after uv sync"
ok "$(.venv/bin/python --version) in .venv"

step "Video renderer (Remotion)"
( cd renderer && { npm ci --no-audit --no-fund || npm install --no-audit --no-fund; } ) || fail "npm install in renderer/"
( cd renderer && npx tsc --noEmit ) || fail "renderer typecheck"
ok "renderer installed and typechecks"

step "Unit tests"
.venv/bin/python -m pytest -q || fail "unit tests"

step "Preflight (offline mode)"
.venv/bin/reelforge preflight --offline || fail "preflight"

step "macOS demo voice"
if say -v '?' | grep -q '^Rishi '; then ok "Indian English voice 'Rishi' installed"; else
  warn "Voice 'Rishi' not installed (the default voice is used for demos). Optional: System Settings > Accessibility > Spoken Content > System voice > Manage Voices > English (India) > Rishi"
fi

if [ "$DEMO" = 1 ]; then
  step "Offline demo render (first run downloads Whisper ~150 MB and headless Chrome ~100 MB)"
  .venv/bin/reelforge run --offline --yes || fail "offline demo run"
  VIDEO=$(ls -t data/demo/episodes/*/renders/final.mp4 2>/dev/null | head -1)
  [ -n "$VIDEO" ] || fail "demo video not found"
  ok "Demo video: $ROOT/$VIDEO"
fi

step "Done"
echo "    Next (needs you): add API keys and connect Instagram/YouTube on the Setup page."
echo "    Start the app:    open \"$ROOT/reelforge.command\"   (or: .venv/bin/reelforge ui)"
exit 0
