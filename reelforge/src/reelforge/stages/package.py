from __future__ import annotations

from ..models import Evidence, PublishPackage, Script, Timeline
from ..providers.errors import AllProvidersFailed
from ..providers.llm import LLMRequest
from ..util import render_prompt
from .base import Ctx


def srt_time(t: float) -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def build_srt(tl: Timeline) -> str:
    return "\n".join(f"{i}\n{srt_time(c.start)} --> {srt_time(c.end)}\n{c.text}\n" for i, c in enumerate(tl.captions, 1))


def run(ctx: Ctx) -> None:
    ep = ctx.ep
    cfg = ctx.cfg
    topic = ep.read_raw("topic.json") or {}
    script = ep.read("script.json", Script)
    ev = ep.read("evidence.json", Evidence)
    tl = ep.read("timeline.json", Timeline)
    used_sources = [s for s in ev.sources if any(s.id in c.source_ids and c.status == "supported" for c in ev.claims)]
    notes = ep.pop_fix_notes("package")
    prompt = render_prompt("package", channel=cfg.get("channel.name"), question=topic.get("question", ""),
                           takeaway=script.takeaway, narration=script.narration,
                           sources=", ".join(dict.fromkeys(s.publisher for s in used_sources)))
    if notes:
        prompt += "\n\nApply these owner notes:\n- " + "\n- ".join(notes)
    try:
        data, _ = ctx.llm.json("writer", LLMRequest(prompt=prompt, task="package", temperature=0.5))
    except AllProvidersFailed:
        data = {}
    body = (data.get("ig_caption_body") or script.takeaway).strip()
    title = (data.get("yt_title") or topic.get("question", ""))[:95].strip()
    yt_body = (data.get("yt_description_body") or body).strip()
    tags = [t.strip().lower() for t in data.get("tags", []) if t.strip()][:12]
    info = cfg.series_info(topic.get("series", ""))
    hashtags = list(dict.fromkeys(info.get("hashtags", [])))[:5]
    disclosure = cfg.get("channel.disclosure", "AI voice · illustrated graphics")
    src_names = ", ".join(dict.fromkeys(s.publisher for s in used_sources))
    ig_caption = f"{body}\n\nSources: {src_names}\n{disclosure}\n\n{' '.join(hashtags)}"
    src_lines = "\n".join(f"• {s.title or s.publisher} — {s.url}" for s in used_sources)
    yt_desc = f"{yt_body}\n\nSources:\n{src_lines}\n\n{disclosure}\n\n#Shorts {' '.join(hashtags[:2])}"
    ep.path("captions.srt").write_text(build_srt(tl), encoding="utf-8")
    first_scene_end = tl.scenes[0].end if tl.scenes else 1.5
    pkg = PublishPackage(ig_caption=ig_caption[:2150], yt_title=title, yt_description=yt_desc, yt_tags=tags,
                         hashtags=hashtags, thumb_offset_ms=int(min(1.4, first_scene_end * 0.7) * 1000))
    ep.write("package.json", pkg)
    ctx.say("package", f"Title: {title}")
