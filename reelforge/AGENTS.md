# Instructions for AI coding agents

- **macOS setup:** follow the "macOS setup (Apple Silicon)" section of [README.md](README.md) step by step. Start with `bash scripts/setup-mac.sh`. Exit code 2 means a manual step is needed: hand it to the user.
- Never ask for, type or store account passwords. Never write API keys to files; the user stores them via the Setup page or `reelforge secrets set` (OS keychain).
- Don't run `reelforge run` without `--offline`, or `reelforge approve`, unless the user asks. These call paid APIs or publish publicly.
- Verify changes with `.venv/bin/python -m pytest -q` (unit), `-m e2e` (full offline render) and `cd renderer && npx tsc --noEmit`.
