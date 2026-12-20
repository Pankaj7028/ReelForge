from __future__ import annotations

import json
import os
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path

from .. import paths
from ..engine.logs import log
from ..media import finalize_mp4
from ..models import GateResult
from .base import Ctx, StopRun

IPTC_AI = "http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia"


@lru_cache(maxsize=1)
def _node_supports_system_ca() -> bool:
    """--use-system-ca exists in Node >= 22.15 / 23.8; passing it to older Node aborts the render."""
    try:
        v = subprocess.run(["node", "--version"], capture_output=True, text=True, timeout=20).stdout.strip().lstrip("v")
        major, minor = (int(x) for x in v.split(".")[:2])
    except (OSError, ValueError, subprocess.SubprocessError):
        return False
    return (major, minor) >= (23, 8) or (major == 22 and minor >= 15)


def remotion_bin() -> Path:
    exe = "remotion.cmd" if os.name == "nt" else "remotion"
    p = paths.RENDERER_DIR / "node_modules" / ".bin" / exe
    if not p.exists():
        raise StopRun("Renderer not installed. Run: cd renderer; npm install")
    return p


def render_video(episode_dir: Path, props: Path, out: Path, concurrency: str | None = None,
                 video_bitrate: str = "10M", audio_bitrate: str = "192k") -> None:
    cmd = [str(remotion_bin()), "render", "src/index.ts", "Reel", str(out), f"--props={props}",
           f"--public-dir={episode_dir}", "--codec=h264", f"--video-bitrate={video_bitrate}",
           f"--audio-bitrate={audio_bitrate}", "--log=warn", "--overwrite"]
    if concurrency:
        cmd.append(f"--concurrency={concurrency}")
    env = {**os.environ}
    if _node_supports_system_ca():  # trust the OS certificate store (needed behind TLS-inspecting proxies)
        env["NODE_OPTIONS"] = (os.environ.get("NODE_OPTIONS", "") + " --use-system-ca").strip()
    cp = subprocess.run(cmd, cwd=paths.RENDERER_DIR, capture_output=True, text=True, encoding="utf-8",
                        errors="replace", timeout=2400, shell=False, env=env)
    if cp.returncode != 0 or not out.exists():
        raise RuntimeError(f"Remotion render failed:\n{(cp.stderr or cp.stdout)[-2500:]}")


def c2pa_sign(src: Path, dst: Path) -> bool:
    tool = shutil.which("c2patool")
    if not tool:
        return False
    manifest = {"claim_generator": "ReelForge/1.0",
                "assertions": [{"label": "c2pa.actions", "data": {"actions": [
                    {"action": "c2pa.created", "digitalSourceType": IPTC_AI}]}}]}
    mpath = src.with_suffix(".c2pa.json")
    mpath.write_text(json.dumps(manifest))
    cp = subprocess.run([tool, str(src), "-m", str(mpath), "-o", str(dst), "-f"], capture_output=True, text=True)
    mpath.unlink(missing_ok=True)
    if cp.returncode != 0:
        log.warning("c2patool failed (non-fatal): %s", cp.stderr[-300:])
        return False
    return True


def run(ctx: Ctx) -> None:
    ep = ctx.ep
    raw = ep.path("renders/raw.mp4")
    final = ep.path("renders/final.mp4")
    vb, ab = ctx.cfg.get("video.video_bitrate", "10M"), ctx.cfg.get("video.audio_bitrate", "192k")
    ctx.say("render", "Rendering video (this takes a few minutes)")
    try:
        render_video(ep.dir, ep.path("props.json"), raw, None, vb, ab)
    except RuntimeError as e:
        log.warning("Render failed, retrying with concurrency=1: %s", str(e)[-400:])
        try:
            render_video(ep.dir, ep.path("props.json"), raw, "1", vb, ab)
        except RuntimeError as e2:
            raise StopRun(str(e2)[-800:]) from e2
    topic = ep.read_raw("topic.json") or {}
    meta = {"title": topic.get("question", ""), "artist": ctx.cfg.get("channel.name", ""),
            "comment": f"AI-generated narration and illustrations ({IPTC_AI}). Made with ReelForge.",
            "description": ctx.cfg.get("channel.disclosure", "")}
    tmp = ep.path("renders/final_meta.mp4")
    finalize_mp4(raw, tmp, meta)
    signed = c2pa_sign(tmp, final)
    if not signed:
        tmp.replace(final)
    else:
        tmp.unlink(missing_ok=True)
    raw.unlink(missing_ok=True)
    ep.set_gate(GateResult(gate="G6a_render", passed=True, details={"c2pa": signed, "file": "renders/final.mp4"}))
    ctx.say("render", f"Rendered {final.stat().st_size / 1e6:.1f} MB (C2PA: {'yes' if signed else 'metadata only'})")
