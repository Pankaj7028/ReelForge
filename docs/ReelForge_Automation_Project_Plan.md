# ReelForge — Automated explainer Reels and Shorts factory

**Project plan and architecture · v1.0 · 20 December 2026**

Builds on [Reels_Plan_and_Architecture.md](./Reels_Plan_and_Architecture.md), the manual pilot playbook. Its editorial rules, series, visual identity, timeline, prompts and checklists are the **house standard**. This plan turns them into a local application with automated quality gates.

---

## Contents

1. [What you get](#1-what-you-get)
2. [Your daily experience](#2-your-daily-experience)
3. [Reality checks and design decisions](#3-reality-checks-and-design-decisions)
4. [System architecture](#4-system-architecture)
5. [The pipeline, stage by stage](#5-the-pipeline-stage-by-stage)
6. [Review system and quality gates](#6-review-system-and-quality-gates)
7. [Your review and the feedback loop](#7-your-review-and-the-feedback-loop)
8. [Third-party services and budget](#8-third-party-services-and-budget)
9. [Accounts, credentials and security](#9-accounts-credentials-and-security)
10. [Robustness and failure handling](#10-robustness-and-failure-handling)
11. [Data model and project layout](#11-data-model-and-project-layout)
12. [Development system](#12-development-system)
13. [Roadmap and milestones](#13-roadmap-and-milestones)
14. [Risks and mitigations](#14-risks-and-mitigations)
15. [One-time setup checklist](#15-one-time-setup-checklist)
16. [Decisions to confirm](#16-decisions-to-confirm)
17. [Sources](#17-sources)

---

## 1. What you get

A Windows desktop application, **ReelForge**, that runs on your PC. Each day it does the following:

1. Picks the next topic from the plan, your history and performance data.
2. Researches the topic and checks every claim against fetched source text.
3. Writes, critiques and rewrites the script, then builds a six-scene storyboard.
4. Generates the narration, visuals, motion graphics and word-synced captions.
5. Renders a 1080 × 1920 video and checks it with automated and AI reviewers.
6. Shows you the video once. You either approve it or write improvement notes.
7. Publishes the approved video to Instagram Reels and YouTube Shorts.
8. Verifies both posts, logs everything, then stops. Later runs pull analytics at 24 hours and seven days.

### Success criteria

| Area | Target |
| --- | --- |
| Your time | About 2 minutes to start and confirm. About 2–5 minutes to review. No other prompts. |
| Run time | 20–45 minutes from start to the review screen on your PC. |
| Quality | Every automated gate passes before you see the video. At least 80% of videos approved on the first review after month 1. |
| Accuracy | 100% of factual sentences mapped to a fetched source passage. Zero published corrections caused by unsupported claims. |
| Cost | ₹0 in the baseline mode. Recommended mode costs about ₹135 a month. Hard cap of ₹500 a month. |
| Reliability | At least 95% of runs reach the review screen without intervention. A failed run resumes from its last checkpoint. |

### Non-goals for v1

- Talking heads, avatars, deepfakes or cloned voices of real people.
- Health, legal, investment, politics or breaking news. The topic filter blocks them.
- Fully photoreal AI video. It costs too much, watermarks in India and raises disclosure risk. See [section 3](#3-reality-checks-and-design-decisions).
- Posting more than one video a day, or posting to other platforms.

---

## 2. Your daily experience

```mermaid
sequenceDiagram
    actor You
    participant App as ReelForge (local)
    participant Cloud as Free-tier APIs
    participant IG as Instagram
    participant YT as YouTube
    You->>App: Double-click "ReelForge" desktop icon
    App->>App: Preflight (internet, tokens, quotas, disk, budget)
    App-->>You: "Today: Why does GPS need four satellites? (Tech) — Start?"
    You->>App: Click Start
    loop Autonomous, no questions (20–45 min)
        App->>Cloud: Research, script, voice, images, AI review
        App->>App: Render, QA gates, auto-fix loops
    end
    App-->>You: Desktop notification "Ready for review"
    You->>App: Watch video, read caption, sources and scorecard
    alt Approve
        You->>App: Approve and publish
        App->>IG: Upload Reel and publish once
        App->>YT: Upload Short and set metadata
        App->>App: Verify live posts, log IDs, shut down
    else Needs changes
        You->>App: Write notes, such as "Hook is slow, diagram 3 is confusing"
        App->>App: Re-run only the affected stages, then review again
    end
```

**Optional switches in `config/settings.yaml`:**

- `auto_publish_if_score >= 9.0` skips the final review once you trust the system. It's off by default.
- `publish_at: "19:00"` holds an approved video until a set time. The PC must stay on.
- `platforms: [instagram, youtube]` lets you switch either platform off.

---

## 3. Reality checks and design decisions

These platform constraints shape the design. The plan handles each one without needing your input during a run.

| # | Constraint | Design decision |
| --- | --- | --- |
| R1 | The Instagram API publishes only to **Professional (Creator or Business)** accounts. To upload a **local file**, the account must use the Facebook Login flow with a linked Facebook Page. The Instagram Login flow accepts only a **public URL**. [P1] | **Primary:** use Facebook Login for Business with a free Facebook Page linked to the Instagram account, then upload the local file through `rupload.facebook.com`. **Fallback:** use a temporary pre-signed Cloudflare R2 URL (free tier) and delete the file after publishing. |
| R2 | The Instagram API has no **AI-label** field. Meta asks creators to label realistic AI audio and photoreal video. [P1] [S01] [S02] | (a) Use illustrated and diagram visuals, never photoreal AI video. (b) Add a plain disclosure to every caption and end card, such as "AI voice · illustrated graphics". (c) Embed C2PA and IPTC "AI-generated" metadata in the MP4. (d) Verify the label on your first post. If it's missing, the review screen shows a 20-second "toggle AI info in app" reminder after publishing. Option (e) is to record your own voice and remove the issue (see [section 16](#16-decisions-to-confirm)). |
| R3 | YouTube's `videos.insert` costs 1 unit from a dedicated upload bucket (100 per day). Since 2 November 2026, uploads from unverified projects are **no longer forced to private**. `status.containsSyntheticMedia` declares AI content. [P2] [P3] [P4] | Use one Google Cloud project with the YouTube Data API v3. Set `containsSyntheticMedia=true`, `selfDeclaredMadeForKids=false` and category 27 (Education). Upload an SRT caption track. |
| R4 | Google OAuth apps left in **Testing** issue refresh tokens that **expire after 7 days**. | Set the OAuth consent screen to **In production**. It stays unverified, which is fine for one personal user. You click past the warning once. |
| R5 | Instagram user tokens last **60 days**. | Refresh tokens automatically on each run. Preflight warns 10 days before expiry. A Business Manager system-user token can be used instead (it doesn't expire). |
| R6 | Your PC has an **Intel Arc 140T iGPU** and 64 GB RAM, with **no NVIDIA/CUDA**. | Run TTS, Whisper alignment, OCR and Remotion rendering on the CPU. All are fast enough for a 35-second video. Generate images in the cloud (Cloudflare Workers AI free tier), not with local Stable Diffusion. |
| R7 | Free-tier limits change without notice. | Each capability has a **provider chain** with automatic fallback. Limits live in config, and a daily quota ledger tracks usage. |
| R8 | New Instagram accounts that post through automation from day one can be throttled. | **Warm-up:** complete the profile, then post 2–3 approved Reels manually in week 0. Publish at a slightly varied time each day. Never post the same asset twice. |
| R9 | "Will never ask me questions" conflicts with "something unexpected happened". | Each failure has a **decision policy**: retry, use a fallback provider, simplify, switch topic or stop with a report. The app never blocks on a prompt. It asks only for **Start** and the **final review**. |

---

## 4. System architecture

### 4.1 Component view

```mermaid
flowchart LR
    subgraph UI["Local UI (FastAPI + HTMX, localhost)"]
        S["Start screen"]
        RV["Review screen: player, scorecard, sources, notes"]
        D["Dashboard: history, costs, analytics"]
    end
    subgraph Core["Orchestrator (Python 3.12)"]
        O["Run engine: DAG + state machine"]
        Q["Quality gates"]
        B["Budget & quota ledger"]
        M["Memory: history, style rules, embeddings"]
    end
    subgraph Workers["Stage workers"]
        T["Topic planner"]
        R["Research & fact-check"]
        W["Writer / critic"]
        V["Voice (TTS)"]
        A["Alignment (Whisper)"]
        G["Visual generator"]
        RE["Renderer (Remotion, Node 24)"]
        QA["Media QA (FFmpeg, OCR, vision LLM)"]
        P["Publishers (IG, YT)"]
        AN["Analytics collector"]
    end
    subgraph Providers["Provider adapters with fallback chains"]
        LLM["LLM: Gemini → Groq → OpenRouter free → local Ollama"]
        TTS["TTS: Sarvam Bulbul → Kokoro (local)"]
        IMG["Images: Workers AI FLUX schnell → Pexels/Pixabay/Wikimedia → diagram-only"]
    end
    DB[("SQLite + episode folders")]
    SEC[("Windows Credential Manager")]
    UI <--> O
    O --> T & R & W & V & A & G & RE & QA & P & AN
    O <--> Q & B & M
    R & W & QA & T --> LLM
    V --> TTS
    G --> IMG
    O <--> DB
    P & Providers --> SEC
```

### 4.2 Technology choices

| Layer | Choice | Why |
| --- | --- | --- |
| Orchestrator | Python 3.12, `uv`, Pydantic v2, SQLite (SQLModel), `tenacity` for retries | Typed contracts between stages. Single-file database. Python has the best AI and media libraries. |
| UI | FastAPI, Jinja2, HTMX, served on `localhost`. A desktop shortcut runs `reelforge.cmd`. | No build step. Plays the MP4 in the browser and works on any screen. |
| Renderer | **Remotion** (React and TypeScript) on Node 24, called through its CLI with a JSON props file. | Frame-accurate motion graphics, kinetic captions and precise diagrams in code. Free for individuals. [S39] |
| Media tools | FFmpeg (installed with winget), ffprobe, `pyloudnorm` | Loudness, encoding, black-frame and freeze detection. |
| Alignment | `faster-whisper` (CPU int8) with `stable-ts` forced alignment against the known script | Exact word timings and correct caption spelling. |
| OCR | RapidOCR (ONNX, CPU) | Checks that on-screen text renders as intended and stays inside safe zones. |
| Embeddings | `bge-small-en` via `sentence-transformers` (CPU) | Topic de-duplication and memory search, entirely offline. |
| Secrets | `keyring`, backed by Windows Credential Manager | No passwords or tokens in files. |
| Provenance | `c2patool` (open source) | Embeds an AI-generated content manifest in the MP4. |

---

## 5. The pipeline, stage by stage

The run is a **DAG of idempotent stages**. Each stage reads typed inputs, writes typed outputs to the episode folder and records a content hash. Re-running a stage with unchanged inputs is a cache hit. Changing an input invalidates only the downstream stages.

```mermaid
flowchart TD
    P0["0. Preflight"] --> S1["1. Topic selection"]
    S1 --> G1{"Gate 1: Topic score ≥ 8/10, not duplicate, not blocked"}
    G1 -->|fail ×3| S1
    G1 -->|pass| S2["2. Research & evidence record"]
    S2 --> G2{"Gate 2: Every claim supported by 2 sources, passages verified"}
    G2 -->|fail| S2b["Narrow claim / new sources (≤2 loops)"] --> S2
    G2 -->|still fails| S1
    G2 -->|pass| S3["3. Hooks + script + critique loop"]
    S3 --> G3{"Gate 3: Script rubric ≥ 8.5, 75–90 words, claim map complete"}
    G3 -->|fail ≤3| S3
    G3 -->|pass| S4["4. Storyboard: 6 scenes as component specs"]
    S4 --> G4{"Gate 4: Visual-claim consistency, schema valid"}
    G4 -->|fail ≤2| S4
    G4 -->|pass| S5["5a. Voice"] & S6["5b. Visual assets"]
    S5 --> G5{"Gate 5a: Pronunciation, pace, WER vs script"}
    S6 --> G6{"Gate 5b: Image QA via vision model"}
    G5 -->|fail| S5
    G6 -->|fail| S6
    G5 & G6 -->|pass| S7["6. Alignment + timeline build"]
    S7 --> S8["7. Render (Remotion) + master audio + C2PA"]
    S8 --> G7{"Gate 6: Technical QA + multimodal review ≥ 8.5"}
    G7 -->|targeted fix ≤2| S4
    G7 -->|pass| S9["8. Packaging: caption, title, hashtags, cover, SRT"]
    S9 --> G8{"Gate 7: Compliance: rights ledger, disclosure, policy"}
    G8 -->|pass| H{"Gate 8: YOUR review"}
    H -->|notes| FB["Feedback router"] --> S3
    H -->|approve| S10["9. Publish IG + YT (idempotent)"]
    S10 --> G9{"Gate 9: Verify live posts"}
    G9 --> S11["10. Log, learn, schedule analytics pulls"]
```

### Stage details

| # | Stage | Inputs → outputs | Method |
| --- | --- | --- | --- |
| 0 | **Preflight** | Settings → `preflight.json` | Checks internet, token validity and expiry, quotas left, budget left, disk space over 5 GB, and that FFmpeg, Node and Remotion are present. Pulls analytics that are due from earlier posts. Resumes any unfinished run. |
| 1 | **Topic selection** | Backlog, history, analytics → `topic.json` | (a) Seeds the backlog with the 12-episode calendar from the playbook. (b) When fewer than 10 ideas remain, an LLM generates candidates per series using the "Find the story" prompt. (c) Scores each idea 0–2 on curiosity, evidence, visible cause, relevance and feasibility, plus a **performance prior** from series medians. (d) Rejects ideas with cosine similarity above 0.85 to any past topic. (e) Rotates series: Science → Tech → Maps & History. (f) Uses a blocklist for health, finance, legal, politics, religion and news. |
| 2 | **Research** | Topic → `evidence.json` | Gemini with Google Search grounding proposes claims and sources. The app then **fetches every URL itself** with `httpx` and `trafilatura`, and an LLM judge checks that each claim is entailed by the **fetched passage**. The passage text is stored too. Domains are ranked: primary (gov, standards bodies, agencies, museums, papers) over reputable explainers over others. Each claim needs at least two independent sources, or one primary source and one explainer. Unverifiable claims are dropped, never softened. The stage also records the strongest exception or caveat. |
| 3 | **Script** | Evidence, style rules → `script.json` | Generates 5 hooks and scores them with a reviewer panel. Writes a 75–90 word script using **evidence only** (playbook prompt). A critic model from a **different model family** scores against the rubric in [section 6.2](#62-rubrics). Rewrites up to 3 times. Produces a separate **TTS text** (numbers and acronyms spelled out, with a pronunciation lexicon) and **caption text**. |
| 4 | **Storyboard** | Script → `storyboard.json` | Six timed scenes, following the playbook's 0–3, 3–8, 8–14, 14–23, 23–30 and 30–35 second structure. Each scene is a **component spec** in a constrained DSL, not free code. For example: `{component: "ThermometerGauge", props: {from: 30, to: 12, mark: "dew point"}}`. The spec is validated with JSON Schema and Zod. Free-form image prompts are used only for "hero" stills. |
| 5a | **Voice** | TTS text → `voice.wav`, `voice.json` | Uses a pinned speaker, model, speed and language. Synthesises the whole read in one call for natural rhythm. Re-runs failed sentences only, with surrounding context. Normalises to −14 LUFS and −1 dBTP. |
| 5b | **Visuals** | Storyboard → `assets/`, `rights.json` | The order of preference is: (1) **code-native diagrams** such as maps (Natural Earth plus d3-geo), globes, waveforms, gauges, calendars and particle fields. (2) **AI stills** from FLUX.1 schnell on Cloudflare Workers AI, using a reference-style prompt prefix, with **no text in the images**. (3) Stock from Pexels, Pixabay or Wikimedia Commons with licence capture. (4) 2.5D parallax motion from stills, using Depth-Anything-small on the CPU. Every asset gets a rights record with source, licence, URL, retrieval date and hash. |
| 6 | **Alignment and timeline** | `voice.wav`, script → `timeline.json` | Forced word-level alignment. Scene cuts snap to phrase boundaries. Captions are 1–2 lines, at most 42 characters per line and at most 17 characters per second, with keyword emphasis in the focus colour. |
| 7 | **Render** | Timeline, assets → `final.mp4`, `clean_master.mp4` | Remotion renders 1080 × 1920 at 30 fps, H.264 High at 8–12 Mbps, with AAC 48 kHz at 192 kbps. Music-free master. Optional generated sound effects only, with no licensed music in v1. Embeds a C2PA manifest. The cover frame is designed into frame 0 and also exported as `cover.jpg`. |
| 8 | **Packaging** | Everything → `publish.json` | Instagram caption (takeaway, source names, disclosure, 3–5 hashtags), YouTube title (≤ 60 characters) and description with source links, SRT file, `thumb_offset` and `trial` flag. |
| 9 | **Publish** | `publish.json` → `post_ids.json` | See [section 10.3](#103-publishing-idempotency). |
| 10 | **Learn** | Post IDs → database | Schedules analytics pulls at 24 hours and seven days (Instagram Insights API, YouTube Analytics API). Updates series priors and stores your feedback as rules. |

### 5.1 Remotion component library (house style)

These are built once and reused everywhere. They encode the palette (`#102C36`, `#AAEFCA`, `#BDE6F6`, `#FFCEA7`, `#FF784B`), DM Sans, margins (x 90–900, y 240–1450) and motion rules from the playbook.

`HookTitle`, `KineticCaptions`, `LabelCallout`, `PointerArrow`, `RevealMask`, `CompareWipe`, `KenBurnsStill`, `ParallaxStill`, `Globe` (orthographic), `MapCompare` (Mercator vs equal-area), `MeridianSpin`, `ParticleField`, `ThermometerGauge`, `Waveform` (sum and cancel), `SignalTiming` (satellites), `CalendarFlip`, `Counter`, `BarCompare`, `IconGrid`, `SourceEndCard` and `DisclosureTag`.

New components are added by you (or Copilot) during development and reviewed like code. In v1 the LLM can only **compose** existing components. Generative component authoring stays experimental until [phase 5](#13-roadmap-and-milestones).

---

## 6. Review system and quality gates

### 6.1 Three layers of review

| Layer | Who | What it catches |
| --- | --- | --- |
| **Deterministic checks** | Code | Schema validity, durations, word counts, loudness, resolution, codecs, black or frozen frames, silence, caption reading speed, safe zones (OCR boxes), spelling, rights ledger completeness, budget. |
| **AI reviewer panel** | 2–3 LLM "judges" with distinct roles, using different model families where possible. Each returns JSON with scores, issues and the smallest fix. | Fact-checker (claims vs passages), Editor (hook, clarity, pacing, jargon), Viewer persona (a 16-year-old in Pune: "do I get it?"), Visual director (frames vs script; checks for impossible physics such as "water passes through the bottle"), Compliance (disclosure, sensitive content, rights). |
| **Multimodal final review** | Gemini watches the **rendered MP4** with audio. | Desync, unreadable text, confusing visuals, awkward voice, weak payoff. It also answers: "Explain the answer in one sentence." The app compares that with the intended takeaway. |

**Bias controls:** Judges never see the writer's self-assessment. Rubrics are anchored with examples. The app logs judge disagreement, and if judges diverge by 2 or more points, a third judge breaks the tie. Monthly calibration compares judge scores with your approvals and adjusts the thresholds.

### 6.2 Rubrics

| Gate | Criteria (0–10 each) | Pass rule |
| --- | --- | --- |
| G1 Topic | Curiosity, evidence, visible cause, relevance, feasibility (0–2 each) | Total ≥ 8, evidence = 2, similarity < 0.85 |
| G2 Evidence | Claim supported (entailment), source independence, source tier, recency where relevant | 100% of kept claims supported. Each claim has 2 sources or 1 primary. |
| G3 Script | Hook strength (first 3 seconds), answer within the first third, two-step mechanism, familiar payoff, clarity (Flesch ≥ 60), no hype, speakability | Average ≥ 8.5, no criterion below 7, 75–90 words, 100% claim mapping |
| G4 Storyboard | Visual explains the line, no misleading implication, feasibility with the component library | All scenes pass |
| G5a Voice | WER of re-transcribed audio vs script below 3%, pace 135–160 wpm, no clipping, lexicon terms correct | All pass |
| G5b Images | Matches the prompt, no text or logos, no anatomical or physics errors, style consistent with the reference | Vision score ≥ 8. At most 2 regenerations, then fall back to a diagram. |
| G6 Render | Technical checks plus a multimodal score on hook, clarity, sync, readability and polish | All technical checks pass, multimodal ≥ 8.5, one-line answer matches the takeaway |
| G7 Compliance | Rights ledger complete, disclosure present, no blocked topics, no real-person likeness, no brand logos | All pass, with no exceptions |
| G8 You | Approve or write notes | — |
| G9 Live | Post exists, playback works, caption correct, no duplicate | All pass |

### 6.3 Auto-fix policy (no questions asked)

- Each failure maps to the **smallest responsible stage**. A caption overflow re-runs the timeline only. A wrong claim re-runs research and everything after it.
- Loop limits per gate: G2 ×2, G3 ×3, G4 ×2, G5 ×2, G6 ×2. When a limit is hit, the run **degrades gracefully**: simpler visuals, the next-best hook or, as a last resort, the next topic in the backlog.
- The review screen shows a **scorecard**: all gate results, loops used, judge comments and cost. You see what the system wasn't sure about.

---

## 7. Your review and the feedback loop

### Review screen

- Phone-sized player. Toggles for muted playback and simulated Instagram and YouTube UI overlays, so you can check safe zones.
- Caption, title, hashtags and the source list with clickable links.
- Scorecard and a list of risks, such as "Claim 3 has only 1 primary source".
- Buttons: **Approve and publish** · **Request changes** · **Reject topic**.

### Feedback router

Your free-text notes are parsed by an LLM into structured actions:

```json
[
  {"scope": "episode", "target": "scene_3", "action": "simplify diagram; label the dew point"},
  {"scope": "episode", "target": "hook",    "action": "open on the result, not a question"},
  {"scope": "global",  "rule": "Prefer outcome-first hooks over question hooks", "confidence": 0.8}
]
```

- **Episode** actions invalidate only the affected stages. The app re-runs, re-gates and shows a **side-by-side diff** (old cut vs new cut) on the next review.
- **Global** rules go into `memory/style_rules.yaml`. They are injected into future writer and reviewer prompts and also become **checks in the reviewer rubric**, so the system learns your taste. Each rule has a "keep" checkbox on the review screen. No extra dialog appears.
- Analytics feed topic priors weekly: watch ratio, shares per 1,000 and saves per 1,000 by series, plus hook type as an experiment variable. The playbook's four-week experiment design is automated, and the Trial Reels flag in the API is used for A/B tests.

---

## 8. Third-party services and budget

### 8.1 Provider chains (all have free tiers)

| Capability | Primary | Fallbacks | Notes |
| --- | --- | --- | --- |
| LLM text and research | **Gemini API** free tier (Flash models with Google Search grounding) | Groq free tier → OpenRouter free models → local Ollama (Qwen 7–8B on CPU, slow) | About 40–80 calls per video, well within typical free daily limits. On the free tier, Google may use your prompts to improve its products. That's acceptable for public educational content, but never send secrets. [P5] |
| Multimodal video review | Gemini (video input) | Frame sampling to any vision LLM | — |
| Narration | **Sarvam Bulbul v3** (Indian English, production rights) [S18] [S19] | **Kokoro-82M** local (Apache-2.0, ₹0) | Edge-TTS is excluded because of unclear commercial terms. |
| Word timing | faster-whisper and stable-ts (local) | — | ₹0 |
| AI stills | **Cloudflare Workers AI**, FLUX.1 schnell (Apache-2.0), free daily allocation | Pexels and Pixabay APIs, Wikimedia Commons (PD, CC0 and CC-BY with attribution) | Paid image APIs are excluded by default. |
| Diagrams, maps and motion | Remotion and d3 with Natural Earth (public domain) | — | ₹0 |
| Temporary video URL (fallback only) | Cloudflare R2 (free tier) with a pre-signed URL | — | Only needed if you choose the Instagram Login flow. |
| Publishing and analytics | Instagram Graph API, YouTube Data and Analytics APIs | — | ₹0 |
| Notifications | Windows toast notifications | Telegram bot (free, optional) | — |

### 8.2 Monthly cost (30 videos)

| Mode | What changes | Estimated cost |
| --- | --- | --- |
| **Baseline (₹0)** | Kokoro local voice, everything else on free tiers | **₹0** |
| **Recommended** | Sarvam Bulbul v3 voice. 30 × about 1,500 characters including retakes = 45k characters × ₹3 per 1k. The first ₹100 of signup credit covers about the first 3 weeks. | **About ₹135** (₹35 in month 1) |
| **Burst headroom** | Adds an optional prepaid LLM or image top-up, used only when free quotas run out on an important day | Capped so the **total stays ≤ ₹500** |

**Budget guard:** Every paid call goes through `budget.reserve(estimate)`. Past 80% of the monthly cap, the app switches to free fallbacks. At 100% it hard-stops paid providers. The dashboard shows spend per provider and per video. Rupee rates are config values. Recheck prices before funding any account.

---

## 9. Accounts, credentials and security

> **You never give ReelForge, or anyone, your passwords.** Each platform uses an official one-time OAuth login in your browser. The app stores only revocable tokens, in Windows Credential Manager. When you said you'd provide credentials later, this is what that step means: a guided one-time login screen.

| Account | Used for | Credential stored |
| --- | --- | --- |
| Google account | Gemini API key (AI Studio), Google Cloud project, YouTube channel | API key and OAuth refresh token (`youtube.upload`, `youtube.force-ssl`, `yt-analytics.readonly`) |
| Instagram Creator account and Facebook Page | Publishing and insights | Long-lived user token or system-user token, IG user ID |
| Meta developer app (**Development mode**, you as admin) | API access to your own account | App ID and secret. Development mode with Standard Access is enough for accounts with roles on the app, so no App Review is needed. |
| Sarvam, Cloudflare, Pexels, Pixabay, Groq (optional) | Providers | API keys |

**Security practices:**

- Keep secrets in `keyring` only. Use `.env.example` as a template with no values. Add a pre-commit secret scanner (`gitleaks`).
- Use least-privilege scopes, a separate browser profile for the new Instagram account, and 2FA on every account.
- Logs redact tokens. The app listens on `127.0.0.1` only.
- Kill switch: `reelforge revoke --all` deletes local tokens. The setup guide also lists where to revoke access on Google and Meta.

---

## 10. Robustness and failure handling

### 10.1 Run engine guarantees

- **Single-run lock:** two runs can't start at once.
- **Checkpointing:** state is saved after every stage. A crash or power cut resumes at the last completed stage.
- **Content-addressed cache:** each result is keyed by `(stage, input-hash, provider, model, prompt-version)`. Retries never repay for finished work.
- **Retries:** exponential backoff with jitter, for transient errors only (429, 5xx and timeouts). Non-retriable errors trigger the fallback provider.
- **Timeouts** apply to every network call and every stage, and the whole run has a watchdog.
- **Structured logs:** JSON logs per run with a per-stage cost and time report. The dashboard surfaces them.

### 10.2 Decision policies (instead of asking you)

| Situation | Automatic action |
| --- | --- |
| Free quota exhausted | Next provider in the chain. Record in the ledger. |
| All LLM providers down | Save state, notify "Paused: providers unavailable", stop. The next start resumes. |
| A topic can't pass G2 | Mark it `needs_research` in the backlog and take the next topic. |
| Image fails QA twice | Replace it with a code-native diagram. |
| Render fails | Re-render at a lower concurrency, then with the safe template. |
| Token expired | Refresh automatically. If refresh fails, publishing is disabled and the video is saved as ready. The review screen shows a one-click re-login. |
| Budget cap reached | Free providers only. |

### 10.3 Publishing idempotency

1. Before publishing, check `post_ids.json` and query the platform for a post with this episode's hash in its caption or description.
2. **Instagram:** create a container with `media_type=REELS`, upload the file, poll `status_code` until `FINISHED`, then call `media_publish` exactly once and store the media ID. Check `content_publishing_limit` before starting. [P1]
3. **YouTube:** resumable upload, storing the session URI so an interrupted upload resumes rather than restarts. Then `captions.insert` with the SRT file.
4. Verify by fetching each permalink and confirming playback status. If one platform fails, the other isn't rolled back. The failed one is retried on the next start.

---

## 11. Data model and project layout

### 11.1 Episode record (extends the playbook JSON)

```json
{
  "id": "2026-12-21_R04",
  "series": "everyday_science",
  "state": "awaiting_review",
  "revision": 2,
  "topic": {"question": "Why can sunsets turn red?", "score": 9, "similar_to": []},
  "claims": [
    {"id": "C1", "text": "Sunlight travels through more air at sunset.",
     "sources": [{"url": "https://www.weather.gov/fgz/SkyBlue", "passage": "…", "tier": "primary", "fetched_at": "2026-12-21T09:02:11+05:30"}],
     "status": "supported"}
  ],
  "script": {"hook": "…", "narration": "…", "tts_text": "…", "words": 82, "claim_map": {"S1": ["C1"]}},
  "scenes": [{"in": 0, "out": 3.2, "line": "…", "component": "HookTitle", "props": {}, "claims": ["C1"]}],
  "voice": {"provider": "sarvam", "model": "bulbul-v3", "speaker": "<pinned>", "speed": 1.0, "lufs": -14.0},
  "gates": {"G3": {"score": 8.9, "loops": 1}, "G6": {"score": 8.7, "loops": 0}},
  "rights": [{"asset": "assets/s2.png", "source": "workers-ai/flux-1-schnell", "licence": "Apache-2.0 model; generated", "hash": "…"}],
  "cost_inr": 4.2,
  "publish": {"instagram": {"media_id": null}, "youtube": {"video_id": null}},
  "feedback": []
}
```

### 11.2 Repository layout

```text
reelforge/
├─ pyproject.toml            # uv-managed; ruff, mypy, pytest config
├─ reelforge.cmd             # desktop launcher
├─ config/
│  ├─ settings.yaml          # platforms, schedule, thresholds, budget, language
│  ├─ providers.yaml         # chains, models, free limits, prices (INR)
│  ├─ series.yaml            # series definitions, colours, cadence
│  └─ lexicon.yaml           # pronunciation overrides
├─ prompts/                  # versioned prompt templates (writer, critics, judges)
├─ memory/
│  ├─ style_rules.yaml       # learned from your feedback
│  └─ blocklist.yaml
├─ src/reelforge/
│  ├─ app/                   # FastAPI UI (start, review, dashboard)
│  ├─ engine/                # DAG, state machine, cache, locks, budget
│  ├─ stages/                # topic, research, script, storyboard, voice, visuals, align, render, package, publish, learn
│  ├─ gates/                 # deterministic checks + LLM judges + rubrics
│  ├─ providers/             # llm/, tts/, image/, stock/, publish/ — one adapter per vendor
│  ├─ media/                 # ffmpeg, loudness, ocr, c2pa helpers
│  └─ models/                # Pydantic schemas (single source of truth)
├─ renderer/                 # Remotion project (TypeScript)
│  ├─ src/components/        # house-style component library
│  ├─ src/compositions/Reel.tsx
│  └─ schema/                # Zod schemas generated from Pydantic JSON Schema
├─ data/
│  ├─ reelforge.db           # SQLite
│  ├─ backlog/               # seeded topics
│  └─ episodes/<id>/         # evidence, script, assets, audio, renders, logs, publish
└─ tests/                    # unit, contract, golden, eval
```

---

## 12. Development system

How the project is built so that it stays production quality as it grows.

### 12.1 Engineering practices

- **Contracts first:** Pydantic models define every stage's input and output. JSON Schema is exported to the Remotion side as Zod, so Python and TypeScript can't drift apart.
- **Provider adapters:** one interface per capability (`LLM.generate`, `TTS.synthesize`, `ImageGen.create`, `Publisher.publish`). Vendors are swapped through config, not code edits.
- **Versioned prompts:** each prompt file carries a version. Cache keys and episode records store the version, so any output can be traced to the prompt that made it.
- **Feature flags** in `settings.yaml` for experimental features such as parallax, generative components and auto-publish.
- **Dry-run mode** (`reelforge run --dry-run`) runs everything except paid calls and publishing, using recorded fixtures.
- **Sandbox publishing:** YouTube uploads as `unlisted` to a test channel. Instagram uses a second test Creator account. Neither touches the main accounts until milestone M4.

### 12.2 Test pyramid

| Level | What | Tooling |
| --- | --- | --- |
| Unit | Gates, scoring, timing maths, caption splitting, budget ledger, cache keys | `pytest`, `hypothesis` |
| Contract | Each provider adapter against recorded HTTP responses | `pytest-recording` (VCR) |
| Golden render | Render fixed props and compare key frames with approved PNGs (SSIM ≥ 0.98) | Remotion `renderStill`, `scikit-image` |
| Pipeline | End-to-end dry run on 3 fixture topics | `pytest -m e2e` |
| **LLM eval set** | 20 topics with known pitfalls (for example "GPS 4th satellite is not clock-only"). Every prompt or model change must not lower fact-check recall or script scores. | Custom harness that writes `evals/report.html` |

### 12.3 Tooling

- Use `ruff` for linting and formatting, `mypy --strict` on `models` and `engine`, and ESLint and `tsc` on the renderer.
- `pre-commit` runs ruff, mypy, gitleaks and the unit tests.
- A private GitHub repository with GitHub Actions (free) runs lint, unit, contract and golden tests on each push. No secrets go into CI. It uses fixtures only.
- Every change follows issue → branch → PR → CI → merge. Copilot code review is optional.
- The dashboard tracks runs, pass rates, loops per gate, cost, time and approval rate.

---

## 13. Roadmap and milestones

Effort assumes about 8–10 hours a week of part-time development with AI assistance.

| Phase | Weeks | Deliverables | Exit criteria |
| --- | --- | --- | --- |
| **0 · Setup and warm-up** | 1 | Accounts and keys ([section 15](#15-one-time-setup-checklist)). Install Python, uv and FFmpeg. Repo skeleton, CI. Post 2–3 Reels manually from the playbook. | Preflight passes. The Instagram account is warm. |
| **1 · Walking skeleton** | 2–3 | Engine (DAG, cache, checkpoints), topic → script → Kokoro voice → basic Remotion template → MP4. CLI only. | A complete 35-second video from one command, with dry-run mode. |
| **2 · Quality system** | 4–5 | Research with fetched-passage verification, critic loops, all deterministic gates, AI judges, multimodal review, scorecard, eval set v1. | 10 consecutive fixture runs pass the gates. Eval baseline recorded. |
| **3 · Visual excellence** | 6–7 | Full component library, FLUX stills with QA, stock adapters with rights ledger, kinetic captions, safe-zone OCR, C2PA, Sarvam voice. | Your blind rating of 5 test videos averages at least 8/10. Golden tests are green. |
| **4 · Publishing and UI** | 8–9 | Review UI, feedback router, IG and YT publishers (test accounts first, then main), token refresh, idempotency, notifications. | 5 test-account publishes with no duplicates. Then the first live automated post. |
| **5 · Learning loop** | 10–11 | Analytics collectors, series priors, style-rule memory, Trial Reels experiments, budget dashboard. Experimental: Hinglish, generative components. | Four weeks of daily runs with at least 95% reaching review and at least 80% approved first time. |
| **6 · Hardening** | Ongoing | Monthly judge calibration, provider re-pricing, dependency updates, quarterly security review. | — |

**MVP shortcut:** for the fastest result, ship phases 1 and 4 with a minimal G6 gate first. You review every video anyway, so the quality gates can mature behind your approval.

---

## 14. Risks and mitigations

| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| A free tier shrinks or is removed | High | Medium | Provider chains, local fallbacks (Kokoro, Ollama, diagram-only), config-driven limits |
| A hallucinated fact gets published | Medium | High | Fetched-passage entailment, two-source rule, separate fact-check judge, your review, correction workflow from the playbook |
| Instagram flags automated posting on a new account | Medium | High | Official API only (no browser bots), warm-up, one post a day, varied timing, original content |
| AI label not applied on Instagram | High | Medium | Caption and end-card disclosure, C2PA and IPTC metadata, check on first post, in-app toggle reminder, or use your own voice |
| Repetitive "AI slop" look hurts reach | Medium | High | Code-native diagrams as the default, varied components, outcome-first hooks, your style rules, analytics-driven topic choice |
| Token expiry breaks publishing | Medium | Low | Auto-refresh, 10-day warning, production-mode OAuth, system-user token option |
| Rights problem (stock or music) | Low | High | Rights ledger gate, no music in v1, licence allowlist, attribution in the caption |
| PC off or offline at publish time | Medium | Low | Publish immediately after approval by default. Retry queued jobs on the next start. |
| Cost overrun | Low | Medium | Reservation-based budget guard with a hard cap |

---

## 15. One-time setup checklist

The app's **Setup wizard** (first launch) walks you through these steps and validates each one.

- [ ] Install Python 3.12 and uv (`winget install astral-sh.uv`), FFmpeg (`winget install Gyan.FFmpeg`) and c2patool. Node 24 is already installed.
- [ ] Create the Instagram account, switch it to **Creator**, create a **Facebook Page** and link them. Complete Page Publishing Authorization if prompted.
- [ ] Create a Meta developer app (Business type) and add the Instagram product. Leave it in Development mode, with you as admin. Then complete the OAuth login in the wizard.
- [ ] Create a YouTube channel. In Google Cloud: create a project, enable YouTube Data API v3 and YouTube Analytics API, create an OAuth client (desktop), set the consent screen to **In production**, then complete OAuth in the wizard.
- [ ] Create a Gemini API key in AI Studio.
- [ ] Optional: Sarvam account (verify for ₹100 credits), Cloudflare account (Workers AI token), Pexels and Pixabay keys, Groq key.
- [ ] Pick the narrator through a blind A/B in the wizard, which renders the same line in 3 voices. Pin it.
- [ ] Approve the house style by reviewing a rendered style sheet of all components.
- [ ] Post 2–3 warm-up Reels manually.

---

## 16. Decisions to confirm

These defaults are built in. Change any of them before phase 1.

| Decision | Default | Alternatives |
| --- | --- | --- |
| Language | Indian English | Hinglish (Sarvam handles code-mixing) or a separate Hindi series |
| Narrator | Sarvam Bulbul v3 preset (₹135 a month) | Kokoro (₹0), or **your own recorded voice**, which removes the AI-audio label issue but adds about 2 minutes of recording a day |
| Final review | Always on | `auto_publish_if_score >= 9.0` after month 1 |
| Publish timing | Immediately after approval | A fixed slot such as 19:00 IST (PC must stay on) |
| Cadence | 1 video a day, rotating 3 series | 5 a week |
| Length | 30–40 seconds | 45–60 seconds for complex topics (YouTube Shorts and Reels both allow it) |
| Music | None (voice and subtle generated sound effects) | Licensed tracks later, logged in the rights ledger |

---

## 17. Sources

New sources verified on 20 December 2026 for this plan. The playbook IDs S01–S55 still apply.

- **P1** · Meta — [Instagram Platform: Content Publishing (Reels, resumable upload, rate limits)](https://developers.facebook.com/docs/instagram-platform/content-publishing/)
- **P2** · Google — [YouTube Data API: videos.insert (upload quota bucket)](https://developers.google.com/youtube/v3/docs/videos/insert)
- **P3** · Google — [YouTube Data API revision history (2 Nov 2026: unverified uploads no longer private)](https://developers.google.com/youtube/v3/revision_history)
- **P4** · Google — [YouTube Data API: Video resource (`status.containsSyntheticMedia`)](https://developers.google.com/youtube/v3/docs/videos)
- **P5** · Google — [Gemini API rate limits and usage tiers](https://ai.google.dev/gemini-api/docs/rate-limits)
- **P6** · Meta — [IG User Media reference (`trial_params`, `thumb_offset`, `cover_url`)](https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media)
- Remotion licensing [S39] · Sarvam pricing and rights [S18] [S19] · Whisper [S37] · FFmpeg loudnorm [S38]
