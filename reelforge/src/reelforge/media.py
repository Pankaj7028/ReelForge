"""FFmpeg/ffprobe helpers: probing, loudness, normalisation, QA detectors, proxies, frames."""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path
from typing import Any


@lru_cache(maxsize=4)
def find_tool(name: str) -> str:
    p = shutil.which(name)
    if p:
        return p
    local = os.environ.get("LOCALAPPDATA", "")
    candidates = [
        os.path.join(local, "Microsoft", "WinGet", "Links", f"{name}.exe"),
        *glob.glob(os.path.join(local, "Microsoft", "WinGet", "Packages", "Gyan.FFmpeg*", "*", "bin", f"{name}.exe")),
        rf"C:\ffmpeg\bin\{name}.exe",
        f"/opt/homebrew/bin/{name}",  # macOS Apple Silicon (Homebrew)
        f"/usr/local/bin/{name}",
    ]
    for c in candidates:
        if c and os.path.exists(c):
            return c
    raise FileNotFoundError(f"{name} not found. Install with: winget install Gyan.FFmpeg (Windows) "
                            "or brew install ffmpeg (macOS)")


def run(args: list[str], timeout: int = 900) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)


def ffmpeg(*args: str, timeout: int = 900) -> subprocess.CompletedProcess[str]:
    cp = run([find_tool("ffmpeg"), "-hide_banner", "-y", *args], timeout=timeout)
    if cp.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {cp.stderr[-1500:]}")
    return cp


def probe(path: Path) -> dict[str, Any]:
    cp = run([find_tool("ffprobe"), "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)])
    if cp.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {cp.stderr[-500:]}")
    return json.loads(cp.stdout)


def duration(path: Path) -> float:
    return float(probe(path)["format"]["duration"])


def measure_loudness(path: Path) -> dict[str, float]:
    cp = run([find_tool("ffmpeg"), "-hide_banner", "-i", str(path), "-af",
              "loudnorm=I=-14:TP=-1:LRA=11:print_format=json", "-f", "null", "-"])
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", cp.stderr, re.S)
    if not m:
        raise RuntimeError("loudness measurement failed")
    d = json.loads(m.group(0))
    return {"I": float(d["input_i"]), "TP": float(d["input_tp"]), "LRA": float(d["input_lra"]),
            "thresh": float(d["input_thresh"])}


def normalize_audio(src: Path, dst: Path, lufs: float = -14.0, tp: float = -1.0, sample_rate: int = 48000) -> dict[str, float]:
    """Two-pass EBU R128 normalisation to WAV, with gentle high-pass and edge silence trim."""
    m = measure_loudness(src)
    flt = (
        "highpass=f=70,"
        "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,"
        "areverse,silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.15,areverse,"
        f"loudnorm=I={lufs}:TP={tp}:LRA=11:measured_I={m['I']}:measured_TP={m['TP']}:"
        f"measured_LRA={m['LRA']}:measured_thresh={m['thresh']}:linear=true"
    )
    ffmpeg("-i", str(src), "-af", flt, "-ar", str(sample_rate), "-ac", "1", "-c:a", "pcm_s16le", str(dst))
    out = measure_loudness(dst)
    if abs(out["I"] - lufs) > 1.0:
        # Linear mode could not reach the target without exceeding the peak limit: use dynamic mode + limiter.
        tmp = dst.with_name(dst.stem + "_dyn.wav")
        ffmpeg("-i", str(dst), "-af", f"loudnorm=I={lufs}:TP={tp - 0.5}:LRA=9,alimiter=limit={10 ** ((tp - 0.3) / 20):.3f}",
               "-ar", str(sample_rate), "-ac", "1", "-c:a", "pcm_s16le", str(tmp))
        tmp.replace(dst)
        out = measure_loudness(dst)
    return out


def to_wav(src: Path, dst: Path, sample_rate: int = 16000) -> Path:
    ffmpeg("-i", str(src), "-ar", str(sample_rate), "-ac", "1", "-c:a", "pcm_s16le", str(dst))
    return dst


def detect(path: Path, kind: str) -> list[dict[str, float]]:
    """kind: black | freeze | silence. Returns list of {start, end, duration}."""
    if kind == "black":
        args = ["-vf", "blackdetect=d=0.4:pic_th=0.97", "-an"]
        pat = r"black_start:(?P<s>[\d.]+) black_end:(?P<e>[\d.]+) black_duration:(?P<d>[\d.]+)"
    elif kind == "freeze":
        args = ["-vf", "freezedetect=n=0.001:d=3.5", "-an"]
        pat = None
    elif kind == "silence":
        args = ["-af", "silencedetect=n=-45dB:d=1.2", "-vn"]
        pat = None
    else:
        raise ValueError(kind)
    cp = run([find_tool("ffmpeg"), "-hide_banner", "-i", str(path), *args, "-f", "null", "-"])
    out: list[dict[str, float]] = []
    if pat:
        for m in re.finditer(pat, cp.stderr):
            out.append({"start": float(m["s"]), "end": float(m["e"]), "duration": float(m["d"])})
        return out
    key = "freeze" if kind == "freeze" else "silence"
    starts = [float(x) for x in re.findall(rf"{key}_start: ?([\d.]+)", cp.stderr)]
    ends = [float(x) for x in re.findall(rf"{key}_end: ?([\d.]+)", cp.stderr)]
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else s
        out.append({"start": s, "end": e, "duration": round(e - s, 3)})
    return out


def review_proxy(src: Path, dst: Path) -> Path:
    """Small 540x960 copy (~5-8 MB) for multimodal review upload."""
    ffmpeg("-i", str(src), "-vf", "scale=540:960", "-c:v", "libx264", "-preset", "veryfast", "-b:v", "900k",
           "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", str(dst))
    return dst


def extract_frame(src: Path, t: float, dst: Path, width: int = 540) -> Path:
    ffmpeg("-ss", f"{t:.2f}", "-i", str(src), "-frames:v", "1", "-vf", f"scale={width}:-2", str(dst))
    return dst


def finalize_mp4(src: Path, dst: Path, metadata: dict[str, str]) -> Path:
    """Remux with faststart + descriptive metadata (no re-encode)."""
    meta: list[str] = []
    for k, v in metadata.items():
        meta += ["-metadata", f"{k}={v}"]
    ffmpeg("-i", str(src), "-map", "0", "-c", "copy", *meta, "-movflags", "+faststart", str(dst))
    return dst


def tone_wav(dst: Path, seconds: float = 1.0) -> Path:
    ffmpeg("-f", "lavfi", "-i", f"sine=frequency=440:duration={seconds}", "-ar", "48000", "-ac", "1", str(dst))
    return dst
