# ReelForge

Turns one click into a researched, fact-checked, narrated and animated 9:16 explainer video, then publishes it to **Instagram Reels** and **YouTube Shorts** after your one-time review.

This is the implementation of [docs/ReelForge_Automation_Project_Plan.md](docs/ReelForge_Automation_Project_Plan.md). The editorial standard comes from [docs/Reels_Plan_and_Architecture.md](docs/Reels_Plan_and_Architecture.md).

---

## Daily use (about 3 minutes of your time)

1. Double-click **`reelforge.cmd`**. The app opens in your browser at `http://127.0.0.1:8765`.
2. Click **▶ Start today's video**. Everything after that runs without questions, usually in 5–20 minutes:
   topic choice → research with verified quotes → script with critic loops → storyboard → narration → visuals → render → AI quality review → captions and titles → compliance check.
3. When the Windows notification appears, open **Review**. Watch the video and check the scorecard, then choose one of:
   - **Approve & publish**: uploads to Instagram and YouTube, verifies both posts and logs the links.
   - **Request changes**: write notes in plain language. Only the affected stages are re-run, and you get a new cut (the old one is kept). Tick "learn general preferences" to turn your notes into permanent style rules.
   - **Reject topic**: the next run picks a different topic.

> Instagram's API has no field for the "AI info" label. Every caption and end card already carries the disclosure
> "AI voice · illustrated graphics", and the MP4 is tagged as AI-generated. Check your first post. If no label appears,
> turn on **AI info** in the Instagram app (about 20 seconds).

Try it with no accounts or keys:

```powershell
.\reelforge.cmd --offline      # UI in demo mode (fixture topic, Windows voice, no uploads; data in data\demo)
```

---

## One-time setup

> **On a Mac (Apple Silicon)?** Use [macOS setup](#macos-setup-apple-silicon). It covers everything, including steps an AI agent can run for you.

### 1. Install tools

```powershell
winget install astral-sh.uv            # Python manager
winget install Gyan.FFmpeg             # video tools
# Node.js 22+ is required (https://nodejs.org)
git clone https://github.com/Pankaj7028/ReelForge.git
cd ReelForge
uv sync                                # Python dependencies
cd renderer; npm install; cd ..        # Remotion renderer
```

### 2. Add free API keys (Setup page or CLI)

Keys are stored only in your computer's keychain (**Windows Credential Manager** or **macOS Keychain**), never in files.

| Key | Why | Where |
| --- | --- | --- |
| `GEMINI_API_KEY` (**required**) | Research with Google Search grounding, writing, video review | aistudio.google.com |
| `GROQ_API_KEY` (recommended) | Independent critic from a different model family; fallback LLM | console.groq.com |
| `SARVAM_API_KEY` (recommended) | Natural Indian English narration (about ₹4 per video) | dashboard.sarvam.ai |
| `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN` | AI illustrations (FLUX schnell, free daily allocation) | dash.cloudflare.com → Workers AI |
| `PEXELS_API_KEY` / `PIXABAY_API_KEY` | Stock-image fallback | pexels.com/api, pixabay.com/api/docs |
| `META_APP_ID` and `META_APP_SECRET` | Instagram publishing | developers.facebook.com |

```powershell
.venv\Scripts\reelforge secrets set GEMINI_API_KEY      # prompts hidden
.venv\Scripts\reelforge secrets status
```

No Sarvam key? Install the free local voice: `uv sync --extra kokoro` and then `reelforge setup-kokoro`.

### 3. Connect accounts (one-time login; no passwords are stored)

**Instagram**
1. Switch the new account to **Creator** and link it to a **Facebook Page**.
2. At developers.facebook.com, create a **Business** app and add the **Instagram** product. Keep it in Development mode with yourself as admin; no App Review is needed for your own account.
3. In Graph API Explorer, generate a user token with `instagram_basic, instagram_content_publish, instagram_manage_insights, pages_show_list, pages_read_engagement, business_management`, then paste it on the Setup page.
   ReelForge exchanges it for a 60-day token and refreshes it automatically.

**YouTube**
1. In Google Cloud, create a project and enable **YouTube Data API v3** and **YouTube Analytics API**.
2. Set the OAuth consent screen to **In production**. In Testing mode, tokens expire after 7 days.
3. Create an OAuth client of type **Desktop app**, download the JSON and upload it on the Setup page. Then log in once in the browser window that opens.

### 4. Warm up and pick a voice

- Post 2–3 Reels manually on the new Instagram account before automating.
- Run `reelforge voices` to generate sample narrations in `data\voices\`. Pick one and set `tts.sarvam.speaker` in `config\providers.yaml`.
- For safe first tests, set `run.sandbox_publish: true` in `config\settings.yaml`. YouTube then uploads as unlisted and Instagram is skipped.

---

## macOS setup (Apple Silicon)

This section is the complete Mac guide. It is written so that **you or an AI agent in VS Code** can follow it top to bottom. A typical prompt to the agent: *"Set up this project on my Mac by following the 'macOS setup' section of README.md."*

Target machine: MacBook Air M1, 16 GB RAM, 256 GB SSD. Expected time: about 15–20 minutes, mostly downloads.

### What gets installed

| Component | Install method | Size (approx.) | Why |
| --- | --- | --- | --- |
| Xcode Command Line Tools | `xcode-select --install` (GUI dialog) | 1–2 GB | compilers and git required by Homebrew |
| Homebrew | official script (**needs your Mac password**) | 0.5 GB | package manager |
| `uv`, `ffmpeg`, `node` (22+) | `brew install` | 0.5 GB | Python manager, video tools, renderer runtime |
| Python 3.12 + packages | `uv sync` → `.venv/` | 1 GB | ReelForge app, Whisper (CPU int8), Google/Meta clients |
| Remotion + headless Chrome | `npm ci` in `renderer/` | 0.6 GB | renders the 1080×1920 video |
| Whisper `base.en` model | auto-download on first run | 150 MB | word-level caption timing |

All Python and Node packages have native Apple Silicon (arm64) builds pinned in `uv.lock` and `renderer/package-lock.json`. No Rosetta or GPU setup is needed.

### Folder layout expected

```
~/ReelForge/              ← repository root (this README); all commands below run from here
├─ reelforge.command      ← macOS launcher (double-click)
├─ scripts/setup-mac.sh
├─ docs/                  ← project plan and editorial playbook
└─ ...
```

Get the code with `git clone https://github.com/Pankaj7028/ReelForge.git ~/ReelForge`. If the project is somewhere else, that's fine. Run every command from the folder that contains this README.

### Step-by-step

**Step 0. Things only the human can do** (an agent must ask the user and wait):
1. Install the Xcode Command Line Tools: run `xcode-select --install` and click **Install** in the dialog. Skip this if `xcode-select -p` already prints a path.
2. Install Homebrew in the Terminal app, because it asks for the Mac login password:
   ```bash
   /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
   echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zprofile
   eval "$(/opt/homebrew/bin/brew shellenv)"
   ```
   Then restart VS Code so its terminal picks up `brew` on the PATH.

**Step 1. Automated install and verification.** An agent can run this without help:
```bash
bash scripts/setup-mac.sh
```
The script is idempotent, so you can re-run it after fixing anything. It does the following:
- checks macOS, Apple Silicon and disk space;
- installs `uv`, `ffmpeg` and `node` with Homebrew if missing;
- removes the download quarantine flag and makes the launcher executable;
- runs `uv sync --group dev`, then `npm ci` and `tsc` in `renderer/`;
- runs the unit tests and an offline preflight.

Exit code `0` means ready. `2` means a manual step is needed (the message says which). `1` means a step failed; see [macOS troubleshooting](#macos-troubleshooting).

The same steps done by hand:
```bash
brew install uv ffmpeg node
xattr -dr com.apple.quarantine . ; chmod +x reelforge.command scripts/*.sh
uv sync --group dev
(cd renderer && npm ci)
(cd renderer && npx tsc --noEmit)
.venv/bin/python -m pytest -q          # expect: all passed, 1 deselected (the e2e test)
.venv/bin/reelforge preflight --offline
```

**Step 2. Render a demo video** (no keys or accounts needed; about 3–5 minutes):
```bash
bash scripts/setup-mac.sh --demo       # or: .venv/bin/reelforge run --offline --yes
```
Expected result: the log ends with `Ready for review: .../data/demo/episodes/<id>/renders/final.mp4`. Open that file in QuickTime to check it. It uses the built-in Mac voice ("Rishi" if installed); real runs use your chosen narrator.
Optional full end-to-end test: `.venv/bin/python -m pytest -q -m e2e` (renders twice, about 5 minutes).

**Step 3. Start the app:**
```bash
open reelforge.command                 # or double-click it in Finder (first time: right-click > Open)
```
The app opens at http://127.0.0.1:8765. An agent can check that it's running with `curl -s http://127.0.0.1:8765/api/status`.

**Step 4. Keys and accounts (human only).** Do this on the **Setup** page, or with `.venv/bin/reelforge secrets set NAME`, which prompts for the value with hidden input:
1. `GEMINI_API_KEY` is **required**. Get it from https://aistudio.google.com → *Get API key*.
2. Recommended: `GROQ_API_KEY` (console.groq.com), `SARVAM_API_KEY` (dashboard.sarvam.ai), and `CLOUDFLARE_ACCOUNT_ID` + `CLOUDFLARE_API_TOKEN` (Workers AI).
3. Instagram and YouTube: follow [step 3 of One-time setup](#3-connect-accounts-one-time-login-no-passwords-are-stored).
4. Optional: pick a narrator with `.venv/bin/reelforge voices`, then set `tts.sarvam.speaker` in `config/providers.yaml`.
5. Run `.venv/bin/reelforge preflight`. Every line should be OK or WARN, with no FAIL.

Keys are stored in the **macOS Keychain** (service name `reelforge`). The first time, macOS asks whether Python can use the Keychain: click **Always Allow**.

**Step 5. First real run (safe mode):** set `run.sandbox_publish: true` in `config/settings.yaml`. YouTube then uploads as *unlisted* and Instagram is skipped. Start a video from the app, review it, then approve it. Once the YouTube result looks right, set it back to `false`.

### Rules for an AI agent doing this setup

- **Never** ask for, type or store the user's Instagram, Facebook or Google passwords. Accounts connect only through official OAuth and token flows on the Setup page.
- **Never** write API keys into files (`.env`, config or code). Use `reelforge secrets set` (Keychain) only, and only with values the user enters themselves.
- Don't edit files under `src/` to get setup working. Setup problems are environment problems, so see the troubleshooting table below. If code really must change, explain why first.
- Don't run `reelforge run` without `--offline`, or `reelforge approve`, unless the user asks. These call paid APIs or publish publicly.
- Commands that need `sudo` or a GUI dialog (Homebrew install, Command Line Tools) must be handed to the user.

### macOS daily use

- Double-click `reelforge.command` and click **Start**. It runs under `caffeinate`, so the Mac won't idle-sleep during a run. Keep it plugged in with the lid open.
- Notifications appear in Notification Center. If you don't see any, allow notifications for "Script Editor" in System Settings → Notifications.
- Disk housekeeping on a 256 GB SSD: each video uses about 30–60 MB. After publishing, it's safe to delete old `data/episodes/<id>/renders/rev*.mp4` files, or whole old episode folders.
- Stop the app with Ctrl+C in its Terminal window, or by closing that window.

### macOS troubleshooting

| Symptom | Fix |
| --- | --- |
| `brew: command not found` in the VS Code terminal | Run `eval "$(/opt/homebrew/bin/brew shellenv)"`, make sure it's in `~/.zprofile`, then restart VS Code. |
| `xcrun: error: invalid active developer path` | Run `xcode-select --install` and finish the dialog. |
| "reelforge.command cannot be opened because it is from an unidentified developer" | Right-click → **Open** once, or run `xattr -dr com.apple.quarantine .` |
| `permission denied: ./reelforge.command` | `chmod +x reelforge.command scripts/*.sh` |
| `uv sync` fails downloading Python | Run `uv python install 3.12`, then `uv sync` again. |
| `npm ci` fails ("lockfile out of sync") | `cd renderer && npm install` |
| Render fails with "Could not find browser" or a Chrome download error | Check the internet connection and re-run. Remotion downloads headless Chrome on the first render. Or run `cd renderer && npx remotion browser ensure`. |
| `ffmpeg not found` | `brew install ffmpeg` (ReelForge also checks `/opt/homebrew/bin`). |
| Keychain prompt keeps appearing | Click **Always Allow**, or open Keychain Access → find `reelforge` entries → Access Control → allow the `.venv` Python. |
| Port 8765 is already in use | `.venv/bin/reelforge ui --port 8777` |
| Demo voice sounds American | Install **Rishi**: System Settings → Accessibility → Spoken Content → System voice → Manage Voices → English (India). |
| Whisper model download is slow or fails | It retries on the next run. Captions then fall back to estimated timing, and the run still completes. |
| After `git pull`, an old `reelforge/` folder is left over (from before the app moved to the repository root) | It holds only untracked files. Move your data first with `mkdir -p data && mv reelforge/data/reelforge.db data/ 2>/dev/null; for d in episodes cache models voices; do [ -d reelforge/data/$d ] && mv reelforge/data/$d data/; done`. Then delete it with `rm -rf reelforge` and re-run `bash scripts/setup-mac.sh`. Keys in the Keychain are unaffected. |

## How it works

```
Start ─► Preflight ─► Topic (G1) ─► Research (G2) ─► Script ⟲ critic (G3) ─► Storyboard ⟲ review (G4)
      ─► Voice (G5a) ─► Visuals ⟲ vision QA (G5b) ─► Timeline ─► Render ─► Final QA (G6: technical + AI viewer)
      ─► Package ─► Compliance (G7) ─► YOUR REVIEW (G8) ─► Publish IG + YT ─► Verify (G9) ─► Analytics 24h/7d
```

- **Facts:** the app fetches every source itself. A claim survives only if its verbatim quote is found in the fetched text and it is backed by 2 sources (or 1 primary source).
- **Quality loops:** each gate failure sends work back to the smallest responsible stage, within loop limits. If a topic can't be fixed, the app moves to the next topic instead of asking you.
- **Robustness:** checkpoints after every stage (start again to resume), content-hash caching, provider fallback chains (`config/providers.yaml`), a single-run lock, publishing that never posts twice, and a hard monthly budget cap.
- **Learning:** your notes become style rules (`memory/style_rules.yaml`), and analytics adjust which series get chosen.

| Folder | Contents |
| --- | --- |
| `config/` | `settings.yaml` (thresholds, video spec, budget), `providers.yaml` (models, voices), `series.yaml`, `lexicon.yaml` (pronunciations) |
| `prompts/` | Versioned prompt templates. Editing one invalidates only the stages that use it. |
| `memory/` | Learned style rules and the sensitive-topic blocklist |
| `src/reelforge/` | Engine, stages, providers, gates, web UI |
| `renderer/` | Remotion (React) house-style component library and the `Reel` composition |
| `data/` | `reelforge.db` (SQLite) and one folder per episode (evidence, script, audio, renders, logs) |
| `docs/` | Project plan and the manual-pilot editorial playbook |

## CLI

```powershell
.venv\Scripts\reelforge run [--offline] [-y]        # produce up to review in the terminal
.venv\Scripts\reelforge approve [EPISODE]           # publish
.venv\Scripts\reelforge feedback EPISODE "notes"    # revise
.venv\Scripts\reelforge preflight                   # health check
.venv\Scripts\reelforge topics list | add "Why ...?" --series technology
.venv\Scripts\reelforge analytics                   # pull due 24h / 7d metrics
.venv\Scripts\reelforge revoke-all                  # delete all stored tokens and keys
```

## Costs

Baseline is ₹0: Gemini, Groq, Cloudflare and Pexels free tiers, Kokoro or Windows voice, and free Meta/YouTube APIs. The recommended setup adds Sarvam narration at about ₹135 a month, plus optional premium script models at about ₹90–270 a month (see [Upgrading the AI models](#upgrading-the-ai-models)). A budget guard switches to free providers at 80% of `budget.monthly_cap_inr` (₹500) and stops paid calls at 100%.

## Upgrading the AI models

The free models are good enough for research, captions and reviews. The **script** is what viewers notice, so that's where paid models help most. ReelForge sends only two tasks to a premium model: **script writing** and **script critique**. Everything else stays free.

> **ChatGPT Plus, Google AI Pro and Claude Pro won't work.** Those are chat-app subscriptions and don't include API access. ReelForge needs **pay-as-you-go API credit**.

### Recommended: OpenRouter prepaid credit ($5 to start, about ₹500)

A single account and key gives access to every major model, and prepaid credit is a hard spending ceiling.

| Role | Model (default in `config/providers.yaml`) | Price per 1M tokens (in / out) |
| --- | --- | --- |
| Script writer | `anthropic/claude-sonnet-5.5` | $2 / $10 |
| Script critic (different model family, so the review is independent) | `openai/gpt-6.2-sol` | $2 / $10 |

**Estimated cost:** about ₹3–9 per video (1–3 write-and-critique rounds), or roughly ₹90–270 a month at one video a day. A $5 top-up lasts about 2 months. The app records the **actual** cost of every call. See History → Spend.

**Steps**
1. Go to https://openrouter.ai, sign in, then **Credits → Add credits → $5**. Use a card with international transactions enabled; a small top-up fee applies. Leave **auto top-up off**.
2. Go to **Keys → Create key**, name it `reelforge`, and set a **credit limit** (for example $5).
3. Save the key on the app's **Setup** page as `OPENROUTER_API_KEY`, or run `.venv/bin/reelforge secrets set OPENROUTER_API_KEY`.
4. Run `.venv/bin/reelforge preflight`. It should show
   `Script writer / critic: openrouter:anthropic/claude-sonnet-5.5 / openrouter:openai/gpt-6.2-sol` and your remaining credit.
5. Produce a video. The **G3 script** row of the scorecard shows which writer and critic were used.

**How spending stays controlled**
- Every paid call is charged to the monthly budget ledger, together with Sarvam voice costs.
- At 80% of `budget.monthly_cap_inr` (₹500), the budget guard skips paid models, and scripts automatically fall back to the free chain (`gemini`, `groq`).
- If the OpenRouter credit runs out, calls fail and the app falls back to free models; the run never stops.

### Options

| Goal | Change in `config/providers.yaml` → `llm.roles` |
| --- | --- |
| Cheaper critic (about 5× less) | `script_critic: ["openrouter:deepseek/deepseek-v4-pro", groq, gemini]` |
| Best possible scripts (about 2× cost) | `script_writer: ["openrouter:anthropic/claude-opus-5.5", gemini, groq]` |
| Better visual storyboards too (about +₹2 per video) | `storyboard: ["openrouter:anthropic/claude-sonnet-5.5", gemini, groq]` |
| Back to fully free | delete the `openrouter:` entries, or remove the key |

Model names change over time. Preflight warns if a configured model ID doesn't exist on OpenRouter. Browse the current models and prices at https://openrouter.ai/models. When you add a new paid model, add its price to `llm.prices_usd_per_m`; this is used only if the API doesn't report the cost.

**Why not the Google Gemini paid tier?** Enabling billing on your Gemini key's project charges **every** Gemini call, including research grounding and the video review. It also needs a separate Google Cloud project to keep the free calls free. OpenRouter keeps the paid part limited to the script.

### If scores are still low

- Open `data/episodes/<id>/run.log` and look for `LLM gemini failed` or `Gemini model ... unavailable` lines. These mean the free model hit a daily quota, and the app fell back to a weaker model.
- Read the G3 issues on the scorecard. If the critic is consistently stricter than your own judgement after about 5 videos, lower `gates.script_min_avg` in `config/settings.yaml` (for example to 8.0).
- Use **Request changes** with "learn general preferences" ticked. Your rules are added to both the writer and the critic prompts.

## Development

```powershell
uv sync --group dev
.venv\Scripts\python -m pytest            # unit tests (fast)
.venv\Scripts\python -m pytest -m e2e     # full offline pipeline: renders a real video, applies feedback
cd renderer; npx tsc --noEmit; npm run studio   # typecheck / live component preview (sample gallery)
```

## Troubleshooting

- **"unable to get local issuer certificate"**: a network with TLS inspection. ReelForge already uses the Windows certificate store (Python `truststore`, Node `--use-system-ca`).
- **uv "Access is denied" creating `.exe`**: antivirus is blocking the system temp folder. `reelforge.cmd` uses `.tmp\` inside the project instead.
- **Run paused**: the reason is shown on the progress page and in `data/episodes/<id>/run.log`. Click Start again to resume from the last checkpoint.
