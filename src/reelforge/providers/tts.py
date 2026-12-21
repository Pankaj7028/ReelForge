from __future__ import annotations

import base64
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import httpx

from .. import paths, secrets
from ..config import get_config
from ..engine.budget import Budget
from ..engine.logs import log
from .errors import AllProvidersFailed, NotConfigured, ProviderError


@dataclass
class TTSResult:
    path: Path
    provider: str
    voice: str
    model: str
    cost_inr: float = 0.0
    realistic: bool = True  # realistic synthetic voice -> AI disclosure required
    speed: float = 1.0  # speaking-rate multiplier actually applied
    adjustable: bool = False  # provider honours `speed` (so pace can be corrected without rewriting)


class TTSProvider:
    name = "base"
    supports_speed = False
    speed = 1.0  # multiplier on the configured rate, set per call by synthesize()

    def available(self) -> bool:
        return True

    def synthesize(self, text: str, out: Path) -> TTSResult:  # pragma: no cover
        raise NotImplementedError


class SarvamTTS(TTSProvider):
    name = "sarvam"
    supports_speed = True
    URL = "https://api.sarvam.ai/text-to-speech"

    def __init__(self, budget: Budget | None, episode_id: str = "") -> None:
        cfg = get_config()
        self.model = cfg.p("tts.sarvam.model", "bulbul:v3")
        self.speaker = cfg.p("tts.sarvam.speaker", "shubh")
        self.pace = float(cfg.p("tts.sarvam.pace", 1.0))
        self.rate = int(cfg.p("tts.sarvam.sample_rate", 48000))
        self.inr_per_k = float(cfg.p("tts.sarvam.inr_per_1000_chars", 3.0))
        self.lang = cfg.get("channel.language", "en-IN")
        self.budget = budget
        self.episode_id = episode_id

    def available(self) -> bool:
        return bool(secrets.get_secret("SARVAM_API_KEY"))

    def synthesize(self, text: str, out: Path) -> TTSResult:
        key = secrets.get_secret("SARVAM_API_KEY")
        if not key:
            raise NotConfigured(self.name)
        cost = len(text) / 1000 * self.inr_per_k
        if self.budget and not self.budget.can_spend(cost):
            raise ProviderError(self.name, "budget guard: free providers only")
        if len(text) > 2500:
            raise ProviderError(self.name, "text longer than 2500 characters")
        body = {"text": text, "language_code": self.lang, "speaker": self.speaker, "model": self.model,
                "pace": round(min(max(self.pace * self.speed, 0.5), 2.0), 3), "speech_sample_rate": self.rate}
        r = httpx.post(self.URL, json=body, headers={"api-subscription-key": key}, timeout=120)
        if r.status_code != 200:
            raise ProviderError(self.name, f"HTTP {r.status_code}: {r.text[:300]}", retriable=r.status_code >= 500)
        audios = r.json().get("audios") or []
        if not audios:
            raise ProviderError(self.name, "no audio returned")
        out.write_bytes(base64.b64decode(audios[0]))
        if self.budget:
            self.budget.charge(self.name, cost, self.episode_id, units=len(text), note=f"{self.model}/{self.speaker}")
        return TTSResult(out, self.name, self.speaker, self.model, cost)


class KokoroTTS(TTSProvider):
    name = "kokoro"
    supports_speed = True

    def __init__(self) -> None:
        cfg = get_config()
        self.voice = cfg.p("tts.kokoro.voice", "am_michael")
        self.dir = paths.ROOT / cfg.p("tts.kokoro.model_dir", "data/models/kokoro")

    def available(self) -> bool:
        try:
            import kokoro_onnx  # noqa: F401
        except ImportError:
            return False
        return (self.dir / "kokoro-v1.0.onnx").exists() and (self.dir / "voices-v1.0.bin").exists()

    def synthesize(self, text: str, out: Path) -> TTSResult:
        if not self.available():
            raise NotConfigured(self.name, "kokoro-onnx or model files missing (run `reelforge setup kokoro`)")
        import soundfile as sf
        from kokoro_onnx import Kokoro

        k = Kokoro(str(self.dir / "kokoro-v1.0.onnx"), str(self.dir / "voices-v1.0.bin"))
        samples, sr = k.create(text, voice=self.voice, speed=min(max(self.speed, 0.5), 2.0), lang="en-us")
        sf.write(str(out), samples, sr)
        return TTSResult(out, self.name, self.voice, "kokoro-82m")


class SapiTTS(TTSProvider):
    """Windows built-in System.Speech voice. Always available on Windows; demo quality."""

    name = "sapi"

    def __init__(self) -> None:
        cfg = get_config()
        self.voice = cfg.p("tts.sapi.voice")
        self.rate = int(cfg.p("tts.sapi.rate", 0))

    def available(self) -> bool:
        import os

        return os.name == "nt"

    def synthesize(self, text: str, out: Path) -> TTSResult:
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write(text)
            txt = f.name
        select = f"$s.SelectVoice('{self.voice}');" if self.voice else ""
        ps = (
            "Add-Type -AssemblyName System.Speech;"
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
            f"{select}$s.Rate = {self.rate};"
            f"$s.SetOutputToWaveFile('{out}');"
            f"$s.Speak([IO.File]::ReadAllText('{txt}'));$s.Dispose()"
        )
        cp = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=180)
        Path(txt).unlink(missing_ok=True)
        if cp.returncode != 0 or not out.exists():
            raise ProviderError(self.name, cp.stderr[-300:])
        return TTSResult(out, self.name, self.voice or "default", "system.speech")


class MacSayTTS(TTSProvider):
    """macOS built-in `say` voice (e.g. 'Rishi', Indian English). Always available on a Mac; demo quality."""

    name = "say"
    supports_speed = True

    def __init__(self) -> None:
        cfg = get_config()
        self.voice = cfg.p("tts.say.voice", "Rishi")
        self.rate = int(cfg.p("tts.say.rate", 160))

    def available(self) -> bool:
        import sys

        return sys.platform == "darwin"

    def synthesize(self, text: str, out: Path) -> TTSResult:
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write(text)
            txt = f.name
        base = ["say", "-r", str(int(self.rate * self.speed)), "-o", str(out), "--file-format=WAVE", "--data-format=LEI16@24000",
                "-f", txt]
        used = self.voice
        cp = subprocess.run(base[:1] + ["-v", self.voice] + base[1:], capture_output=True, text=True, timeout=180) \
            if self.voice else None
        if cp is None or cp.returncode != 0:  # voice not installed -> system default voice
            used = "default"
            cp = subprocess.run(base, capture_output=True, text=True, timeout=180)
        Path(txt).unlink(missing_ok=True)
        if cp.returncode != 0 or not out.exists():
            raise ProviderError(self.name, cp.stderr[-300:])
        return TTSResult(out, self.name, used or "default", "macos.say")


DEMO_VOICES = {"sapi", "say"}


def _system_voice() -> TTSProvider:
    import sys

    return MacSayTTS() if sys.platform == "darwin" else SapiTTS()


def tts_chain(budget: Budget | None, episode_id: str = "") -> list[TTSProvider]:
    cfg = get_config()
    if cfg.offline:
        return [_system_voice()]
    registry = {"sarvam": lambda: SarvamTTS(budget, episode_id), "kokoro": KokoroTTS, "say": MacSayTTS,
                "sapi": SapiTTS}
    return [registry[n]() for n in cfg.p("tts.chain", ["sarvam", "kokoro", "say", "sapi"]) if n in registry]


def primary_voice_key(budget: Budget | None, episode_id: str = "") -> str | None:
    """'provider:voice' of the narrator that will be tried first (key for the learned speaking speed)."""
    for prov in tts_chain(budget, episode_id):
        if prov.available():
            return f"{prov.name}:{getattr(prov, 'speaker', None) or getattr(prov, 'voice', None) or 'default'}"
    return None


def synthesize(text: str, out: Path, budget: Budget | None, episode_id: str = "",
               exclude: set[str] | None = None, speed: float = 1.0) -> TTSResult:
    errors = []
    for prov in tts_chain(budget, episode_id):
        if exclude and prov.name in exclude:
            continue
        if not prov.available():
            continue
        try:
            prov.speed = speed if prov.supports_speed else 1.0
            res = prov.synthesize(text, out)
            res.speed, res.adjustable = prov.speed, prov.supports_speed
            log.info("Voice synthesised with %s (%s, speed %.2f)", prov.name, res.voice, res.speed)
            return res
        except ProviderError as e:
            log.warning("TTS %s failed: %s", prov.name, e)
            errors.append(str(e))
    raise AllProvidersFailed(f"All TTS providers failed: {errors}")
