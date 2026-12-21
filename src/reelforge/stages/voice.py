from __future__ import annotations

import json

from .. import paths
from ..align import time_words
from ..media import duration, normalize_audio
from ..models import GateResult, Script
from ..providers import tts
from .base import Ctx, Rewind, StopRun

SPEED_FILE = "tts_speed.json"  # learned speaking-rate multiplier per voice, so later runs start at the right pace


def pace_speed(cur_speed: float, wpm: float, lo: float, hi: float) -> float | None:
    """Speed multiplier that brings `wpm` to the middle of [lo, hi]; None when the pace is already fine."""
    if lo <= wpm <= hi or wpm <= 0:
        return None
    return round(min(max(cur_speed * ((lo + hi) / 2) / wpm, 0.5), 2.0), 3)


def load_speeds() -> dict[str, float]:
    p = paths.DATA_DIR / SPEED_FILE
    try:
        return {k: float(v) for k, v in json.loads(p.read_text(encoding="utf-8")).items()}
    except (OSError, ValueError):
        return {}


def save_speed(key: str, speed: float) -> None:
    speeds = load_speeds()
    if abs(speeds.get(key, 1.0) - speed) < 1e-3 and key in speeds:
        return
    speeds[key] = speed
    paths.ensure_dirs()
    (paths.DATA_DIR / SPEED_FILE).write_text(json.dumps(speeds, indent=2), encoding="utf-8")


def run(ctx: Ctx) -> None:
    ep = ctx.ep
    script = ep.read("script.json", Script)
    cfg = ctx.cfg
    vmin, vmax = float(cfg.get("video.min_seconds", 25)), float(cfg.get("video.max_seconds", 45))
    tail = float(cfg.get("video.tail_seconds", 2.5))
    wlo, whi = cfg.get("video.wpm_range", [125, 170])
    max_wer = float(cfg.get("gates.voice_max_wer", 0.08))
    exclude: set[str] = set()
    ep.pop_fix_notes("voice")  # narrator is pinned in config; re-synthesis is the only per-episode voice fix

    key = tts.primary_voice_key(ctx.budget, ep.id)
    speed = load_speeds().get(key, 1.0) if key else 1.0
    max_attempts = int(cfg.get("gates.loops.voice", 2)) + 1  # +1 so a pace correction never costs a quality retry
    pace_fixes = 0
    last_gate = None
    for attempt in range(1, max_attempts + 1):
        ctx.say("voice", f"Generating narration (attempt {attempt})")
        raw = ep.path("voice_raw.wav")
        try:
            res = tts.synthesize(script.tts_text or script.narration, raw, ctx.budget, ep.id, exclude=exclude,
                                 speed=speed)
        except tts.AllProvidersFailed as e:
            raise StopRun(f"No TTS provider available: {e}") from e
        loud = normalize_audio(raw, ep.path("voice.wav"), float(cfg.get("video.lufs_target", -14)),
                               float(cfg.get("video.true_peak", -1)))
        secs = duration(ep.path("voice.wav"))
        wpm = script.word_count / (secs / 60)
        words, wer, heard = time_words(ep.path("voice.wav"), script.narration, secs)
        issues = []
        if secs + tail > vmax:
            issues.append(f"Narration {secs:.1f}s too long")
        if secs + tail < vmin:
            issues.append(f"Narration {secs:.1f}s too short")
        if not wlo <= wpm <= whi:
            issues.append(f"Pace {wpm:.0f} wpm outside {wlo}-{whi}")
        if wer > max_wer:
            issues.append(f"Transcript mismatch WER {wer:.2f} (mispronunciation or skipped words)")
        last_gate = GateResult(gate="G5a_voice", passed=not issues, score=round(10 - 10 * max(wer, 0), 1),
                               issues=issues, details={"provider": res.provider, "voice": res.voice, "model": res.model,
                                                       "seconds": round(secs, 2), "wpm": round(wpm), "wer": wer,
                                                       "speed": res.speed, "lufs": loud["I"],
                                                       "true_peak": loud["TP"], "heard": heard},
                               loops=attempt - 1)
        ep.write("voice.json", {"provider": res.provider, "voice": res.voice, "model": res.model,
                                "realistic": res.realistic, "seconds": secs, "wpm": wpm, "wer": wer,
                                "speed": res.speed, "lufs": loud["I"], "true_peak": loud["TP"],
                                "cost_inr": res.cost_inr, "words": [w.model_dump() for w in words]})
        ep.path("voice_raw.wav").unlink(missing_ok=True)
        ctx.say("voice", f"{res.provider}: {secs:.1f}s, {wpm:.0f} wpm, speed {res.speed:.2f}, WER {wer:.2f}, "
                         f"{loud['I']:.1f} LUFS")

        # A pace problem is the voice's fault, not the script's: re-generate at a corrected speed first.
        new_speed = pace_speed(res.speed, wpm, wlo, whi) if res.adjustable else None
        if new_speed is not None and attempt < max_attempts and pace_fixes < 2:
            pace_fixes += 1
            ctx.say("voice", f"Pace {wpm:.0f} wpm is outside {wlo}-{whi}; re-generating at speed {new_speed:.2f}")
            speed = new_speed
            continue
        if res.adjustable and wlo <= wpm <= whi:
            save_speed(f"{res.provider}:{res.voice}", res.speed)
        if not issues:
            break
        if any("too long" in i or "too short" in i for i in issues):
            target = int(script.word_count * (vmax - tail - 2) / secs) if secs + tail > vmax else \
                int(script.word_count * (vmin - tail + 2) / secs)
            ep.set_gate(last_gate)
            raise Rewind("script", [f"Narration ran {secs:.0f}s; rewrite to about {target} words total."], "duration")
        if wer > max_wer and attempt == 1 and res.provider not in tts.DEMO_VOICES:
            continue  # regenerate once with same provider (TTS is stochastic)
        if wer > max_wer:
            exclude.add(res.provider)
    assert last_gate is not None
    if not last_gate.passed and last_gate.details.get("wer", 0) <= max_wer:
        last_gate.details["accepted_below_bar"] = True
    ep.set_gate(last_gate)
