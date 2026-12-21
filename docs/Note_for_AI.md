/Users/pankajmandal/projects/AI\ video/ReelForge/reelforge.command ; exit;
pankajmandal@Pankajs-MacBook-Air ~ % /Users/pankajmandal/projects/AI\ video/ReelForge/reelforge.command ; exit;
ReelForge running at http://127.0.0.1:8765  (Ctrl+C to stop)
09:38:26 INFO    Resuming episode 2026-12-21_0019_ep (status producing)
09:38:26 INFO    [script] Writing script (attempt 1/3)
09:38:27 WARNING LLM openrouter:anthropic/claude-sonnet-5.5 failed for script_write: [openrouter] HTTP 402: {"error":{"message":"This request requires more credits, or fewer max_tokens. You requested up to 65536 tokens, but can only afford 4000. To increase, visit https://openrouter.ai/settings/credits and upgrade to a paid account","code":402,"metadata":{"limit_source":"openrouter_
09:39:05 WARNING gemini transient error (503); retrying in 4s
09:39:10 WARNING gemini transient error (503); retrying in 10s
09:39:44 WARNING LLM gemini:auto failed for script_write: [gemini] HTTP 503: {
  "error": {
    "code": 503,
    "message": "This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.",
    "status": "UNAVAILABLE"
  }
}

09:39:49 WARNING LLM openrouter:openai/gpt-6.2-sol failed for script_critic: [openrouter] HTTP 402: {"error":{"message":"This request requires more credits, or fewer max_tokens. You requested up to 65536 tokens, but can only afford 4000. To increase, visit https://openrouter.ai/settings/credits and upgrade to a paid account","code":402,"metadata":{"limit_source":"openrouter_
09:39:51 INFO    [script] Critic avg 8.9 (min 7), 80 words, 0 rule issues -> PASS
09:39:51 INFO    [storyboard] Designing scenes (attempt 1)
09:40:06 WARNING gemini transient error (503); retrying in 4s
09:40:45 WARNING gemini transient error (503); retrying in 10s
09:41:38 WARNING LLM gemini:auto failed for storyboard: [gemini] HTTP 503: {
  "error": {
    "code": 503,
    "message": "This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.",
    "status": "UNAVAILABLE"
  }
}

09:41:43 INFO    [storyboard] 6 scenes, review 8.0, 0 problems
09:41:43 INFO    [voice] Generating narration (attempt 1)
09:41:46 INFO    Voice synthesised with sarvam (shubh)
09:41:49 INFO    Loading Whisper model base.en (first run downloads it)
[2026-12-21 09:41:50.215] [ctranslate2] [thread 6740858] [warning] Tip: experimental MPS backend is available and often 2x+ faster than CPU on Apple Silicon (varies by workload and hardware). Try device="mps".
09:41:51 INFO    [voice] sarvam: 22.3s, 215 wpm, WER 0.00, -14.1 LUFS
09:41:51 INFO    [voice] Sending back to 'script': duration
09:41:51 INFO    [script] Writing script (attempt 1/3)
09:41:52 WARNING LLM openrouter:anthropic/claude-sonnet-5.5 failed for script_write: [openrouter] HTTP 402: {"error":{"message":"This request requires more credits, or fewer max_tokens. You requested up to 65536 tokens, but can only afford 4000. To increase, visit https://openrouter.ai/settings/credits and upgrade to a paid account","code":402,"metadata":{"limit_source":"openrouter_
09:41:56 WARNING gemini transient error (503); retrying in 4s
09:42:00 WARNING gemini transient error (503); retrying in 10s
09:42:30 WARNING LLM gemini:auto failed for script_write: [gemini] HTTP 503: {
  "error": {
    "code": 503,
    "message": "This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.",
    "status": "UNAVAILABLE"
  }
}

09:42:33 WARNING LLM openrouter:openai/gpt-6.2-sol failed for script_critic: [openrouter] HTTP 402: {"error":{"message":"This request requires more credits, or fewer max_tokens. You requested up to 65536 tokens, but can only afford 4000. To increase, visit https://openrouter.ai/settings/credits and upgrade to a paid account","code":402,"metadata":{"limit_source":"openrouter_
09:42:35 INFO    [script] Critic avg 8.0 (min 8), 75 words, 0 rule issues -> revise
09:42:35 INFO    [script] Writing script (attempt 2/3)
09:42:35 WARNING LLM openrouter:anthropic/claude-sonnet-5.5 failed for script_write: [openrouter] HTTP 402: {"error":{"message":"This request requires more credits, or fewer max_tokens. You requested up to 65536 tokens, but can only afford 4000. To increase, visit https://openrouter.ai/settings/credits and upgrade to a paid account","code":402,"metadata":{"limit_source":"openrouter_
09:43:41 WARNING gemini transient error (503); retrying in 4s
09:44:22 WARNING gemini transient error (503); retrying in 10s
09:47:21 WARNING LLM gemini:auto failed for script_write: [gemini] HTTP 503: {
  "error": {
    "code": 503,
    "message": "This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.",
    "status": "UNAVAILABLE"
  }
}

09:47:24 WARNING LLM openrouter:openai/gpt-6.2-sol failed for script_critic: [openrouter] HTTP 402: {"error":{"message":"This request requires more credits, or fewer max_tokens. You requested up to 65536 tokens, but can only afford 4000. To increase, visit https://openrouter.ai/settings/credits and upgrade to a paid account","code":402,"metadata":{"limit_source":"openrouter_
09:47:25 INFO    [script] Critic avg 0.0 (min 0), 0 words, 2 rule issues -> revise
09:47:25 INFO    [script] Writing script (attempt 3/3)
09:47:25 WARNING LLM openrouter:anthropic/claude-sonnet-5.5 failed for script_write: [openrouter] HTTP 402: {"error":{"message":"This request requires more credits, or fewer max_tokens. You requested up to 65536 tokens, but can only afford 4000. To increase, visit https://openrouter.ai/settings/credits and upgrade to a paid account","code":402,"metadata":{"limit_source":"openrouter_
09:47:32 WARNING gemini transient error (503); retrying in 4s
09:48:02 WARNING gemini transient error (503); retrying in 10s
09:48:31 WARNING LLM gemini:auto failed for script_write: [gemini] HTTP 503: {
  "error": {
    "code": 503,
    "message": "This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.",
    "status": "UNAVAILABLE"
  }
}

09:48:33 WARNING LLM openrouter:openai/gpt-6.2-sol failed for script_critic: [openrouter] HTTP 402: {"error":{"message":"This request requires more credits, or fewer max_tokens. You requested up to 65536 tokens, but can only afford 4000. To increase, visit https://openrouter.ai/settings/credits and upgrade to a paid account","code":402,"metadata":{"limit_source":"openrouter_
09:48:35 INFO    [script] Critic avg 9.1 (min 8), 76 words, 0 rule issues -> PASS
09:48:35 INFO    [storyboard] Designing scenes (attempt 1)
09:48:35 INFO    Gemini model gemini-4-hydrogen unavailable for this key today ([gemini] HTTP 429: {
  "error": {
    "code": 429,
    "message": "You exceeded your current quota, please check your pl); trying the next one
09:48:59 INFO    [storyboard] 7 scenes, review 10.0, 0 problems
09:48:59 INFO    [voice] Generating narration (attempt 1)
09:49:02 INFO    Voice synthesised with sarvam (shubh)
09:49:05 INFO    [voice] sarvam: 21.9s, 208 wpm, WER 0.05, -14.1 LUFS
09:49:05 INFO    [voice] Sending back to 'script': duration
09:49:05 INFO    [script] Writing script (attempt 1/3)
09:49:05 WARNING LLM openrouter:anthropic/claude-sonnet-5.5 failed for script_write: [openrouter] HTTP 402: {"error":{"message":"This request requires more credits, or fewer max_tokens. You requested up to 65536 tokens, but can only afford 4000. To increase, visit https://openrouter.ai/settings/credits and upgrade to a paid account","code":402,"metadata":{"limit_source":"openrouter_
09:50:14 WARNING LLM openrouter:openai/gpt-6.2-sol failed for script_critic: [openrouter] HTTP 402: {"error":{"message":"This request requires more credits, or fewer max_tokens. You requested up to 65536 tokens, but can only afford 4000. To increase, visit https://openrouter.ai/settings/credits and upgrade to a paid account","code":402,"metadata":{"limit_source":"openrouter_
09:50:18 INFO    [script] Critic avg 7.8 (min 5), 84 words, 0 rule issues -> revise
09:50:18 INFO    [script] Writing script (attempt 2/3)
09:50:19 WARNING LLM openrouter:anthropic/claude-sonnet-5.5 failed for script_write: [openrouter] HTTP 402: {"error":{"message":"This request requires more credits, or fewer max_tokens. You requested up to 65536 tokens, but can only afford 4000. To increase, visit https://openrouter.ai/settings/credits and upgrade to a paid account","code":402,"metadata":{"limit_source":"openrouter_
09:50:21 WARNING gemini transient error (503); retrying in 4s
^C
Saving session...
...copying shared history...
...saving history...truncating history files...
...completed.

[Process completed]
