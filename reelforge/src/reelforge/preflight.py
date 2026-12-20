from __future__ import annotations

import shutil
from dataclasses import dataclass

import httpx

from . import paths
from .config import get_config
from .db import DB
from .engine.budget import Budget
from .media import find_tool
from .providers.instagram import InstagramPublisher
from .providers.llm import LLMHub
from .providers.tts import DEMO_VOICES, tts_chain
from .providers.youtube import YouTubePublisher


@dataclass
class Check:
    name: str
    status: str  # ok | warn | fail
    detail: str = ""


def run_checks(db: DB, refresh_tokens: bool = True) -> list[Check]:
    cfg = get_config()
    out: list[Check] = []
    offline = cfg.offline

    def add(name: str, ok: bool | None, detail: str = "", warn_only: bool = False) -> None:
        out.append(Check(name, "ok" if ok else ("warn" if warn_only or ok is None else "fail"), detail))

    try:
        find_tool("ffmpeg")
        add("FFmpeg", True)
    except FileNotFoundError as e:
        add("FFmpeg", False, str(e))
    rb = paths.RENDERER_DIR / "node_modules" / ".bin"
    add("Renderer (Remotion)", rb.exists(), "" if rb.exists() else "cd renderer; npm install")
    free = shutil.disk_usage(paths.DATA_DIR).free / 1e9
    add("Disk space", free > 5, f"{free:.0f} GB free", warn_only=True)
    if offline:
        add("Mode", None, "OFFLINE demo mode: fixture content, Windows voice, no publishing", warn_only=True)
        return out
    try:
        httpx.head("https://www.google.com", timeout=8)
        add("Internet", True)
    except httpx.HTTPError:
        add("Internet", False, "No connection")
        return out

    hub = LLMHub()
    writers = [p.name for p in hub.chain("writer")]
    add("LLM (writer)", bool(writers), ", ".join(writers) or "Add GEMINI_API_KEY (Setup page)")
    critics = [p.name for p in hub.chain("critic")]
    add("LLM (independent critic)", bool(critics) and critics[0] != (writers[0] if writers else None),
        ", ".join(critics) or "none", warn_only=True)
    add("Research grounding", bool(hub.chain("research")), "Gemini key needed for Google Search grounding",
        warn_only=True)
    tts = [p.name for p in tts_chain(Budget(db)) if p.available()]
    add("Narration (TTS)", bool(tts), ", ".join(tts))
    if tts and tts[0] in DEMO_VOICES:
        out[-1] = Check("Narration (TTS)", "warn", "Only the built-in demo voice is available - add SARVAM_API_KEY or Kokoro")

    from .providers.images import CloudflareFlux, PexelsStock, PixabayStock

    imgs = [n for n, p in (("cloudflare", CloudflareFlux()), ("pexels", PexelsStock()), ("pixabay", PixabayStock()))
            if p.available()]
    add("Images", bool(imgs), ", ".join(imgs) or "none - videos will use diagrams/cards only", warn_only=True)

    platforms = cfg.get("platforms", [])
    if "instagram" in platforms:
        ig = InstagramPublisher()
        if not ig.configured():
            add("Instagram", False, "Not connected (Setup page)", warn_only=True)
        else:
            try:
                if refresh_tokens:
                    ig.refresh_if_needed()
                info = ig.check()
                left = ig.days_left()
                add("Instagram", left is None or left > 10,
                    f"@{info.get('username')} · token {left:.0f} days left" if left else f"@{info.get('username')}",
                    warn_only=True)
            except Exception as e:
                add("Instagram", False, str(e)[:160], warn_only=True)
    if "youtube" in platforms:
        yt = YouTubePublisher()
        if not yt.configured():
            add("YouTube", False, "Not connected (Setup page)", warn_only=True)
        else:
            try:
                add("YouTube", True, yt.check()["channel"])
            except Exception as e:
                add("YouTube", False, str(e)[:160], warn_only=True)
    b = Budget(db)
    add("Budget", b.spent() < b.cap, f"₹{b.spent():.0f} of ₹{b.cap:.0f} this month"
        + (" (free providers only)" if b.free_only() else ""), warn_only=True)
    return out


def blocking(checks: list[Check]) -> list[Check]:
    return [c for c in checks if c.status == "fail"]
