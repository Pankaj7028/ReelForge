"""Word timing: transcribe narration with faster-whisper, then map timings onto the KNOWN script words
(captions keep the script's exact spelling). Falls back to a duration-proportional estimate."""
from __future__ import annotations

import difflib
import re
from pathlib import Path

from .config import get_config
from .engine.logs import log
from .models import WordTiming
from .util import norm_words

_model_cache: dict[str, object] = {}


def script_tokens(text: str) -> list[str]:
    """Display tokens (keep punctuation) - one per spoken word."""
    return [t for t in re.split(r"\s+", text.strip()) if t]


def _norm(tok: str) -> str:
    w = norm_words(tok)
    return w[0] if w else tok.lower()


def _load_audio_16k(audio: Path):  # type: ignore[no-untyped-def]
    """Decode with our FFmpeg (avoids PyAV version issues) -> float32 mono 16 kHz numpy array."""
    import subprocess

    import numpy as np

    from .media import find_tool

    cp = subprocess.run([find_tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-i", str(audio), "-f", "s16le",
                         "-ac", "1", "-ar", "16000", "-"], capture_output=True, timeout=300)
    if cp.returncode != 0:
        raise RuntimeError(cp.stderr.decode(errors="replace")[-300:])
    return np.frombuffer(cp.stdout, np.int16).astype(np.float32) / 32768.0


def transcribe_words(audio: Path) -> list[tuple[str, float, float]]:
    from faster_whisper import WhisperModel

    name = get_config().get("alignment.whisper_model", "base.en")
    if name not in _model_cache:
        log.info("Loading Whisper model %s (first run downloads it)", name)
        _model_cache[name] = WhisperModel(name, device="cpu", compute_type="int8")
    model = _model_cache[name]
    segments, _ = model.transcribe(_load_audio_16k(audio), word_timestamps=True, beam_size=5, vad_filter=False,  # type: ignore[attr-defined]
                                   language="en", condition_on_previous_text=False)
    out = []
    for seg in segments:
        for w in seg.words or []:
            out.append((w.word.strip(), float(w.start), float(w.end)))
    return out


def proportional(tokens: list[str], start: float, end: float) -> list[WordTiming]:
    weights = [max(len(_norm(t)), 2) + (3 if t[-1:] in ".?!," else 0) for t in tokens]
    total = sum(weights) or 1
    t, out = start, []
    for tok, w in zip(tokens, weights, strict=True):
        d = (end - start) * w / total
        out.append(WordTiming(word=tok, start=round(t, 3), end=round(t + d * 0.92, 3)))
        t += d
    return out


def align(script_text: str, heard: list[tuple[str, float, float]], audio_seconds: float) -> tuple[list[WordTiming], float]:
    """Returns (timings for each script token, word error rate estimate)."""
    tokens = script_tokens(script_text)
    if not heard:
        return proportional(tokens, 0.05, max(audio_seconds - 0.1, 1.0)), 1.0
    s_norm = [_norm(t) for t in tokens]
    h_norm = [_norm(w) for w, _, _ in heard]
    sm = difflib.SequenceMatcher(a=s_norm, b=h_norm, autojunk=False)
    timings: list[WordTiming | None] = [None] * len(tokens)
    matched = 0
    for a0, b0, size in sm.get_matching_blocks():
        for k in range(size):
            _, st, en = heard[b0 + k]
            timings[a0 + k] = WordTiming(word=tokens[a0 + k], start=st, end=en)
            matched += 1
    # interpolate gaps
    i = 0
    n = len(tokens)
    while i < n:
        if timings[i] is not None:
            i += 1
            continue
        j = i
        while j < n and timings[j] is None:
            j += 1
        left = timings[i - 1].end if i > 0 and timings[i - 1] else 0.05  # type: ignore[union-attr]
        right = timings[j].start if j < n and timings[j] else max(audio_seconds - 0.1, left + 0.3)  # type: ignore[union-attr]
        for k, wt in enumerate(proportional(tokens[i:j], left, max(right, left + 0.2 * (j - i)))):
            timings[i + k] = wt
        i = j
    # enforce monotonic, non-overlapping
    out: list[WordTiming] = []
    prev_end = 0.0
    for wt in timings:
        assert wt is not None
        st = max(wt.start, prev_end)
        en = max(wt.end, st + 0.06)
        out.append(WordTiming(word=wt.word, start=round(st, 3), end=round(en, 3)))
        prev_end = en
    wer = 1.0 - (matched / max(len(s_norm), len(h_norm), 1))
    return out, round(wer, 3)


def time_words(audio: Path, script_text: str, audio_seconds: float) -> tuple[list[WordTiming], float, str]:
    try:
        heard = transcribe_words(audio)
        timings, wer = align(script_text, heard, audio_seconds)
        return timings, wer, " ".join(w for w, _, _ in heard)
    except Exception as e:  # missing model/offline: keep the pipeline moving
        log.warning("Whisper alignment unavailable (%s); using proportional timing", str(e)[:150])
        return proportional(script_tokens(script_text), 0.05, max(audio_seconds - 0.1, 1.0)), -1.0, ""
