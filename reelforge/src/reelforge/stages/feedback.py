"""Turns the owner's free-text review notes into targeted re-runs + optional global style rules."""
from __future__ import annotations

import re

from ..models import FeedbackAction
from ..providers.errors import AllProvidersFailed
from ..providers.llm import LLMRequest
from ..util import add_style_rule, render_prompt
from .base import Ctx

ORDER = ["topic", "research", "script", "storyboard", "voice", "visuals", "timeline", "render", "qa", "package",
         "compliance"]
TARGET_STAGE = {"topic": "topic", "research": "research", "script": "script", "hook": "script",
                "storyboard": "storyboard", "visuals": "storyboard", "voice": "voice", "captions": "timeline",
                "caption_text": "package"}


def target_to_stage(target: str) -> str:
    t = target.strip().lower()
    if re.match(r"scene_?\d+", t):
        return "storyboard"
    return TARGET_STAGE.get(t, "script")


def route(ctx: Ctx, notes: str) -> list[FeedbackAction]:
    ep = ctx.ep
    script = ep.read_raw("script.json") or {}
    sb = ep.read_raw("storyboard_final.json") or ep.read_raw("storyboard.json") or {}
    try:
        data, _ = ctx.llm.json("writer", LLMRequest(prompt=render_prompt(
            "feedback_router", notes=notes, question=(ep.read_raw("topic.json") or {}).get("question", ""),
            lines=[ln["text"] for ln in script.get("lines", [])],
            scenes=[{"idx": s["idx"], "component": s["component"], "props": s["props"]} for s in sb.get("scenes", [])]),
            task="feedback_router", temperature=0.1))
        return [FeedbackAction(**a) for a in data.get("actions", [])]
    except (AllProvidersFailed, Exception):
        return [FeedbackAction(scope="episode", target="script", action=notes)]


def apply(ctx: Ctx, notes: str, keep_global: bool) -> tuple[str, list[FeedbackAction]]:
    """Returns the earliest stage to re-run from."""
    ep = ctx.ep
    actions = route(ctx, notes)
    earliest = "compliance"
    for a in actions:
        if a.scope == "global":
            if keep_global and a.rule:
                add_style_rule(a.rule, ep.id)
            continue
        stage = target_to_stage(a.target)
        note = f"[{a.target}] {a.action}" if a.target.startswith("scene") else a.action
        ep.add_fix_notes(stage, [f"OWNER FEEDBACK (highest priority): {note}"])
        if ORDER.index(stage) < ORDER.index(earliest):
            earliest = stage
    if not any(a.scope == "episode" for a in actions):
        earliest = "script"
        ep.add_fix_notes("script", [f"OWNER FEEDBACK (highest priority): {notes}"])
    ctx.db.save_feedback(ep.id, notes, [a.model_dump() for a in actions])
    return earliest, actions
