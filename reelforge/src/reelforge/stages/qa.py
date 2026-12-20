from __future__ import annotations

from typing import Any

from .. import media
from ..models import GateResult, Script, Timeline
from ..providers.errors import AllProvidersFailed
from ..providers.llm import LLMRequest
from ..util import render_prompt
from .base import Ctx, Rewind

STAGE_MAP = {"script": "script", "storyboard": "storyboard", "visuals": "storyboard", "voice": "voice",
             "captions": "timeline"}


def technical_checks(ctx: Ctx, video: Any) -> tuple[list[str], dict[str, Any]]:
    cfg = ctx.cfg
    info = media.probe(video)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    dur = float(info["format"]["duration"])
    num, den = (int(x) for x in v.get("r_frame_rate", "30/1").split("/"))
    fps = num / max(den, 1)
    loud = media.measure_loudness(video)
    black = [b for b in media.detect(video, "black") if b["duration"] > 0.4]
    freeze = media.detect(video, "freeze")
    issues = []
    if (int(v["width"]), int(v["height"])) != (int(cfg.get("video.width", 1080)), int(cfg.get("video.height", 1920))):
        issues.append(f"Resolution {v['width']}x{v['height']}")
    if abs(fps - float(cfg.get("video.fps", 30))) > 0.5:
        issues.append(f"Frame rate {fps:.2f}")
    if v.get("codec_name") != "h264":
        issues.append(f"Video codec {v.get('codec_name')}")
    if not a or a.get("codec_name") != "aac":
        issues.append("Audio track missing or not AAC")
    if not float(cfg.get("video.min_seconds", 25)) <= dur <= float(cfg.get("video.max_seconds", 45)) + 1:
        issues.append(f"Duration {dur:.1f}s out of range")
    if abs(loud["I"] - float(cfg.get("video.lufs_target", -14))) > 2.0:
        issues.append(f"Loudness {loud['I']:.1f} LUFS")
    if loud["TP"] > -0.5:
        issues.append(f"True peak {loud['TP']:.1f} dBTP")
    if black:
        issues.append(f"Black frames at {[round(b['start'], 1) for b in black]}")
    details = {"duration": round(dur, 2), "fps": round(fps, 2), "lufs": loud["I"], "true_peak": loud["TP"],
               "size_mb": round(int(info["format"]["size"]) / 1e6, 1), "bitrate_kbps": int(info["format"]["bit_rate"]) // 1000,
               "freeze_segments": [round(f["start"], 1) for f in freeze]}
    return issues, details


def save_thumbnails(ctx: Ctx, video: Any, tl: Timeline) -> None:
    (ctx.ep.dir / "frames").mkdir(exist_ok=True)
    for sc in tl.scenes:
        t = sc.start + (sc.end - sc.start) * 0.6
        try:
            media.extract_frame(video, t, ctx.ep.path(f"frames/scene_{sc.idx}.jpg"), width=360)
        except RuntimeError:
            pass


def run(ctx: Ctx) -> None:
    ep = ctx.ep
    video = ep.path("renders/final.mp4")
    script = ep.read("script.json", Script)
    tl = ep.read("timeline.json", Timeline)
    topic = ep.read_raw("topic.json") or {}
    ctx.say("qa", "Running technical checks")
    tech_issues, details = technical_checks(ctx, video)
    save_thumbnails(ctx, video, tl)

    ctx.say("qa", "AI reviewer is watching the video")
    review: dict[str, Any] = {}
    proxy = media.review_proxy(video, ep.path("renders/review_proxy.mp4"))
    try:
        review, res = ctx.llm.json("vision", LLMRequest(
            prompt=render_prompt("render_review", question=topic.get("question", ""), takeaway=script.takeaway,
                                 narration=script.narration), task="render_review", video=proxy, temperature=0.2))
        details["reviewer"] = f"{res.provider}/{res.model}"
    except AllProvidersFailed as e:
        review = {}
        details["reviewer"] = f"unavailable: {str(e)[:120]}"
    proxy.unlink(missing_ok=True)

    scores = {k: float(v) for k, v in (review.get("scores") or {}).items()}
    avg = sum(scores.values()) / len(scores) if scores else None
    understood = review.get("understood_answer", "")
    match = True
    if understood:
        try:
            m, _ = ctx.llm.json("critic", LLMRequest(prompt=render_prompt(
                "answer_match", intended=script.takeaway, understood=understood), task="answer_match", temperature=0))
            match = bool(m.get("match", True))
        except AllProvidersFailed:
            pass
    min_avg = float(ctx.cfg.get("gates.render_min_score", 8.5))
    passed = not tech_issues and (avg is None or (avg >= min_avg and min(scores.values()) >= 7)) and match
    gate = GateResult(gate="G6_final_review", passed=passed, score=round(avg, 2) if avg is not None else None,
                      issues=tech_issues + list(review.get("issues", [])) + ([] if match else
                                                                             [f"Viewer understood: '{understood}'"]),
                      fixes=[f"{f.get('stage')}: {f.get('note')}" for f in review.get("fixes", []) if isinstance(f, dict)],
                      details={**details, "scores": scores, "understood_answer": understood, "answer_match": match},
                      loops=ep.state["loops"].get("rewind:qa", 0))
    ep.set_gate(gate)
    ctx.say("qa", f"Technical issues: {len(tech_issues)}; AI score: {avg if avg is not None else 'n/a'}; "
                  f"answer understood: {match}")
    if passed:
        return
    if ep.state["loops"].get("rewind:qa", 0) >= int(ctx.cfg.get("gates.loops.render", 2)):
        gate.details["accepted_below_bar"] = True
        ep.set_gate(gate)
        ctx.say("qa", "Fix loop limit reached; sending to your review with issues flagged")
        return
    by_stage: dict[str, list[str]] = {}
    for f in review.get("fixes", []):
        if isinstance(f, dict):
            st = STAGE_MAP.get(str(f.get("stage", "")).lower(), "storyboard")
            by_stage.setdefault(st, []).append(str(f.get("note", "")))
    if any(i.startswith(("Loudness", "True peak")) for i in tech_issues):
        by_stage.setdefault("voice", []).append("Re-master narration loudness")
    if not match:
        by_stage.setdefault("script", []).append(
            f"A viewer understood '{understood}' instead of '{script.takeaway}'. Make the answer explicit.")
    if not by_stage:
        by_stage["storyboard"] = gate.issues[:5] or ["Improve clarity and visual polish"]
    order = ["script", "storyboard", "voice", "timeline"]
    earliest = min(by_stage, key=lambda s: order.index(s) if s in order else 99)
    for st, notes in by_stage.items():
        if st != earliest:
            ep.add_fix_notes(st, notes)
    raise Rewind(earliest, by_stage.get(earliest, []), "final review below bar")
