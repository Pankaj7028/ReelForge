"""Typed contracts between pipeline stages (single source of truth)."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

Series = str
SourceTier = Literal["primary", "explainer", "other"]


class TopicCandidate(BaseModel):
    question: str
    series: Series
    visual_idea: str = ""
    answer_one_line: str = ""
    seed_sources: list[str] = Field(default_factory=list)
    scores: dict[str, int] = Field(default_factory=dict)  # curiosity, evidence, visible_cause, relevance, feasibility
    backlog_id: int | None = None

    @property
    def total(self) -> int:
        return sum(self.scores.values())


class Source(BaseModel):
    id: str
    url: str
    title: str = ""
    publisher: str = ""
    tier: SourceTier = "other"
    fetched_at: str = ""
    text_file: str = ""  # relative path within episode dir
    chars: int = 0


class Claim(BaseModel):
    id: str
    text: str
    source_ids: list[str] = Field(default_factory=list)
    quotes: dict[str, str] = Field(default_factory=dict)  # source_id -> verbatim supporting passage
    verified: dict[str, bool] = Field(default_factory=dict)  # source_id -> quote found in fetched text
    status: Literal["supported", "uncertain", "dropped"] = "uncertain"
    caveat: str = ""


class Evidence(BaseModel):
    question: str
    answer_one_line: str
    takeaway: str = ""
    strongest_exception: str = ""
    claims: list[Claim]
    sources: list[Source]

    def supported_claims(self) -> list[Claim]:
        return [c for c in self.claims if c.status == "supported"]

    def source(self, sid: str) -> Source | None:
        return next((s for s in self.sources if s.id == sid), None)


class ScriptLine(BaseModel):
    text: str
    claim_ids: list[str] = Field(default_factory=list)


class Script(BaseModel):
    hook: str
    hook_candidates: list[str] = Field(default_factory=list)
    lines: list[ScriptLine]
    takeaway: str = ""
    tts_text: str = ""
    critic_scores: dict[str, float] = Field(default_factory=dict)
    critic_notes: list[str] = Field(default_factory=list)

    @property
    def narration(self) -> str:
        return " ".join(line.text.strip() for line in self.lines)

    @property
    def word_count(self) -> int:
        return len(self.narration.split())


class Scene(BaseModel):
    idx: int
    line_indices: list[int]  # which ScriptLine(s) this scene covers
    component: str
    props: dict[str, Any] = Field(default_factory=dict)
    image_prompt: str | None = None  # only for components that take an image
    image_query: str | None = None  # stock search fallback
    emphasis: list[str] = Field(default_factory=list)
    purpose: str = ""
    start: float = 0.0
    end: float = 0.0


class Storyboard(BaseModel):
    scenes: list[Scene]


class WordTiming(BaseModel):
    word: str
    start: float
    end: float


class CaptionChunk(BaseModel):
    text: str
    start: float
    end: float
    emphasis: list[str] = Field(default_factory=list)


class Timeline(BaseModel):
    fps: int
    width: int
    height: int
    narration_seconds: float
    total_seconds: float
    words: list[WordTiming]
    captions: list[CaptionChunk]
    scenes: list[Scene]


class AssetRecord(BaseModel):
    file: str  # relative to episode dir
    kind: Literal["ai_image", "stock_image", "generated_audio", "diagram"]
    provider: str
    licence: str
    url: str = ""
    attribution: str = ""
    prompt: str = ""
    sha256: str = ""


class GateResult(BaseModel):
    gate: str
    passed: bool
    score: float | None = None
    issues: list[str] = Field(default_factory=list)
    fixes: list[str] = Field(default_factory=list)
    details: dict[str, Any] = Field(default_factory=dict)
    loops: int = 0


class PublishPackage(BaseModel):
    ig_caption: str
    yt_title: str
    yt_description: str
    yt_tags: list[str] = Field(default_factory=list)
    hashtags: list[str] = Field(default_factory=list)
    srt_file: str = "captions.srt"
    thumb_offset_ms: int = 0


class FeedbackAction(BaseModel):
    scope: Literal["episode", "global"]
    target: str = ""  # hook | script | scene_N | voice | visuals | captions | caption_text | topic
    action: str = ""
    rule: str = ""
