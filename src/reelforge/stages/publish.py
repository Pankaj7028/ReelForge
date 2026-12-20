from __future__ import annotations

from datetime import datetime
from typing import Any

import httpx

from ..engine.logs import log
from ..models import GateResult, PublishPackage
from ..providers.errors import NotConfigured, ProviderError
from ..providers.instagram import InstagramPublisher
from ..providers.youtube import YouTubePublisher
from .base import Ctx


def run(ctx: Ctx) -> dict[str, Any]:
    """Publish to every enabled platform. Idempotent; each platform is independent."""
    ep = ctx.ep
    cfg = ctx.cfg
    pkg = ep.read("package.json", PublishPackage)
    video = ep.path("renders/final.mp4")
    srt = ep.path("captions.srt")
    state: dict[str, Any] = ep.read_raw("post_ids.json") or {"instagram": {}, "youtube": {}}

    def save() -> None:
        ep.write("post_ids.json", state)

    platforms = cfg.get("platforms", ["instagram", "youtube"])
    sandbox = bool(cfg.get("run.sandbox_publish", False))
    errors: dict[str, str] = {}
    if cfg.offline:
        ctx.say("publish", "Offline mode: publishing skipped")
        return {"skipped": True}

    if "instagram" in platforms and not sandbox:
        ig = InstagramPublisher()
        try:
            ctx.say("publish", "Uploading to Instagram")
            ig.refresh_if_needed()
            ig.publish(video, pkg.ig_caption, pkg.thumb_offset_ms, state["instagram"], save)
        except (ProviderError, httpx.HTTPError) as e:
            errors["instagram"] = str(e)[:300]
            log.error("Instagram publish failed: %s", e)
    if "youtube" in platforms:
        yt = YouTubePublisher()
        try:
            ctx.say("publish", "Uploading to YouTube")
            yt.publish(video, pkg.yt_title, pkg.yt_description, pkg.yt_tags, srt, state["youtube"], save,
                       privacy="unlisted" if sandbox else None)
        except (ProviderError, NotConfigured) as e:
            errors["youtube"] = str(e)[:300]
            log.error("YouTube publish failed: %s", e)
    save()
    verify(ctx, state, errors)
    return state


def verify(ctx: Ctx, state: dict[str, Any], errors: dict[str, str]) -> None:
    ep = ctx.ep
    checks: dict[str, Any] = {}
    ig, yt = state.get("instagram", {}), state.get("youtube", {})
    if ig.get("permalink"):
        try:
            r = httpx.get(ig["permalink"], follow_redirects=True, timeout=20)
            checks["instagram_http"] = r.status_code
        except httpx.HTTPError as e:
            checks["instagram_http"] = str(e)[:80]
    if yt.get("video_id"):
        try:
            checks["youtube"] = YouTubePublisher().stats(yt["video_id"]).get("privacy")
        except Exception as e:
            checks["youtube"] = str(e)[:80]
    enabled = [p for p in ctx.cfg.get("platforms", []) if not (p == "instagram" and ctx.cfg.get("run.sandbox_publish"))]
    done = [p for p in enabled if (p == "instagram" and ig.get("media_id")) or (p == "youtube" and yt.get("video_id"))]
    ok = set(done) == set(enabled)
    ep.set_gate(GateResult(gate="G9_live", passed=ok, issues=[f"{k}: {v}" for k, v in errors.items()],
                           details={"published": done, **checks}))
    ctx.db.upsert_episode(ep.id, ig_media_id=ig.get("media_id"), ig_permalink=ig.get("permalink"),
                          yt_video_id=yt.get("video_id"), state="published" if ok else "partially_published",
                          published_at=datetime.now().isoformat(timespec="seconds"))
    topic = ep.read_raw("topic.json") or {}
    if done and topic.get("backlog_id"):
        ctx.db.set_topic_status(int(topic["backlog_id"]), "used")
    ep.set_status("published" if ok else "publish_failed")
