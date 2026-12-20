from __future__ import annotations

import re
from typing import Any

from ..align import script_tokens
from ..models import CaptionChunk, Evidence, GateResult, Script, Storyboard, Timeline, WordTiming
from ..util import norm_words
from .base import Ctx


def line_word_ranges(script: Script) -> list[tuple[int, int]]:
    ranges, k = [], 0
    for ln in script.lines:
        n = len(script_tokens(ln.text))
        ranges.append((k, k + n))
        k += n
    return ranges


def _split_balanced(seg: list[WordTiming], max_chars: int, max_words: int) -> list[list[WordTiming]]:
    """Split one phrase into the fewest, most even chunks that respect both limits (no orphan words)."""
    n = len(seg)
    for k in range(max(1, -(-n // max_words)), n + 1):
        size = -(-n // k)
        parts = [seg[i:i + size] for i in range(0, n, size)]
        if all(len(" ".join(w.word for w in p)) <= max_chars and len(p) <= max_words for p in parts):
            return parts
    return [[w] for w in seg]


def chunk_captions(words: list[WordTiming], max_chars: int, max_words: int, emphasis: set[str]) -> list[CaptionChunk]:
    phrases: list[list[WordTiming]] = []
    cur: list[WordTiming] = []
    for w in words:
        cur.append(w)
        if re.search(r"[.?!,;:]$", w.word):
            phrases.append(cur)
            cur = []
    if cur:
        phrases.append(cur)
    chunks: list[CaptionChunk] = []
    for ph in phrases:
        for part in _split_balanced(ph, max_chars, max_words):
            emph = [w.word for w in part if norm_words(w.word) and norm_words(w.word)[0] in emphasis]
            chunks.append(CaptionChunk(text=" ".join(w.word for w in part), start=part[0].start, end=part[-1].end,
                                       emphasis=emph))
    for a, b in zip(chunks, chunks[1:], strict=False):  # hold each caption until the next one starts (no flicker)
        a.end = b.start if b.start - a.end < 0.6 else a.end + 0.25
    if chunks:
        chunks[-1].end += 0.4
    return chunks


def run(ctx: Ctx) -> None:
    ep = ctx.ep
    cfg = ctx.cfg
    script = ep.read("script.json", Script)
    sb = ep.read("storyboard_final.json", Storyboard)
    ev = ep.read("evidence.json", Evidence)
    voice = ep.read_raw("voice.json")
    words = [WordTiming(**w) for w in voice["words"]]
    fps, width, height = int(cfg.get("video.fps", 30)), int(cfg.get("video.width", 1080)), int(cfg.get("video.height", 1920))
    narr_end = max(voice["seconds"], words[-1].end if words else 0) + 0.25
    tail = float(cfg.get("video.tail_seconds", 2.5))
    total = narr_end + tail

    ranges = line_word_ranges(script)
    for k, sc in enumerate(sb.scenes):
        first = ranges[sc.line_indices[0]][0]
        sc.start = 0.0 if k == 0 else round(max(words[first].start - 0.12, 0), 3)
    for k, sc in enumerate(sb.scenes):
        sc.end = sb.scenes[k + 1].start if k + 1 < len(sb.scenes) else narr_end

    emphasis = {w for sc in sb.scenes for e in sc.emphasis for w in norm_words(e)}
    caps = chunk_captions(words, int(cfg.get("captions.max_chars_per_chunk", 26)),
                          int(cfg.get("captions.max_words_per_chunk", 5)), emphasis)
    max_cps = float(cfg.get("captions.max_cps", 20))
    fast = [c.text for c in caps if len(c.text) / max(c.end - c.start, 0.05) > max_cps]
    short_scenes = [sc.idx for sc in sb.scenes if sc.end - sc.start < 1.2]

    tl = Timeline(fps=fps, width=width, height=height, narration_seconds=round(narr_end, 3), total_seconds=round(total, 3),
                  words=words, captions=caps, scenes=sb.scenes)
    ep.write("timeline.json", tl)

    series_key = (ep.read_raw("topic.json") or {}).get("series", "")
    info = cfg.series_info(series_key)
    pal = cfg.series.get("palette", {})
    publishers: list[str] = []
    for s in ev.sources:
        used = any(s.id in c.source_ids and c.status == "supported" for c in ev.claims)
        if used and s.publisher not in publishers:
            publishers.append(s.publisher)

    def f(t: float) -> int:
        return int(round(t * fps))

    props: dict[str, Any] = {
        "fps": fps, "width": width, "height": height, "durationInFrames": f(total),
        "audio": "voice.wav",
        "series": {"key": series_key, "label": info.get("label", series_key), "color": info.get("color", "#BDE6F6")},
        "palette": {"ink": pal.get("ink", "#102C36"), "focus": pal.get("focus", "#FF784B"), "paper": pal.get("paper", "#F7F4EE")},
        "scenes": [{"idx": sc.idx, "component": sc.component, "props": sc.props, "from": f(sc.start),
                    "durationInFrames": max(f(sc.end) - f(sc.start), 1)} for sc in sb.scenes],
        "captions": [{"text": c.text, "from": f(c.start), "to": f(c.end), "emphasis": c.emphasis,
                      "words": [{"text": w.word, "from": f(w.start)} for w in words if c.start - 0.01 <= w.start < c.end - 0.01]}
                     for c in caps],
        "endCard": {"from": f(narr_end), "durationInFrames": f(total) - f(narr_end),
                    "takeaway": script.takeaway or ev.takeaway, "sources": publishers[:3],
                    "disclosure": cfg.get("channel.disclosure", "AI voice · illustrated graphics"),
                    "channel": cfg.get("channel.name", "")},
    }
    ep.write("props.json", props)
    issues = [f"Caption too fast: '{t}'" for t in fast] + [f"Scene {i} shorter than 1.2s" for i in short_scenes]
    ep.set_gate(GateResult(gate="G5c_timeline", passed=not short_scenes, issues=issues,
                           details={"captions": len(caps), "scenes": len(sb.scenes), "seconds": round(total, 2)}))
    ctx.say("timeline", f"{len(sb.scenes)} scenes, {len(caps)} caption chunks, {total:.1f}s total")
