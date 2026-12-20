from __future__ import annotations

from typing import Any

from rapidfuzz import fuzz

from ..models import TopicCandidate
from ..providers.errors import AllProvidersFailed
from ..providers.llm import LLMRequest
from ..util import blocked_terms, render_prompt
from .base import Ctx, SkipTopic

FACTORS = ("curiosity", "evidence", "visible_cause", "relevance", "feasibility")


def next_series(ctx: Ctx) -> str:
    rotation: list[str] = ctx.cfg.series.get("rotation", ["everyday_science", "technology", "maps_history"])
    last = ctx.db.last_series()
    if last in rotation:
        return rotation[(rotation.index(last) + 1) % len(rotation)]
    return rotation[0]


def is_blocked(text: str) -> bool:
    return bool(blocked_terms(text))


def too_similar(question: str, history: list[str], threshold: int) -> str | None:
    for h in history:
        if fuzz.token_set_ratio(question.lower(), h.lower()) >= threshold:
            return h
    return None


def replenish(ctx: Ctx, series: str, history: list[str], count: int = 6) -> None:
    prompt = render_prompt("topic_ideas", channel=ctx.cfg.get("channel.name"), audience=ctx.cfg.get("channel.audience"),
                           series=series, count=str(count), history="\n".join(f"- {h}" for h in history[-80:]) or "- none")
    try:
        data, _ = ctx.llm.json("writer", LLMRequest(prompt=prompt, task="topic_ideas", temperature=0.9))
    except AllProvidersFailed:
        return
    threshold = int(ctx.cfg.get("gates.topic_max_similarity", 85))
    for idea in data.get("ideas", []):
        q = (idea.get("question") or "").strip()
        if not q or is_blocked(q) or too_similar(q, history, threshold):
            continue
        ctx.db.add_topic(q, idea.get("series") or series, idea.get("visual_idea", ""), [])
        history.append(q)


def score(ctx: Ctx, cands: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    prompt = render_prompt("topic_score", audience=ctx.cfg.get("channel.audience"),
                           candidates="\n".join(f"- {c['question']}" for c in cands))
    data, _ = ctx.llm.json("critic", LLMRequest(prompt=prompt, task="topic_score", temperature=0.2))
    out = {}
    for s in data.get("scores", []):
        q = s.get("question", "")
        best = max(cands, key=lambda c: fuzz.ratio(c["question"].lower(), q.lower()))
        out[best["question"]] = s
    return out


def series_bonus(ctx: Ctx) -> dict[str, float]:
    from .learn import series_priors

    return series_priors(ctx.db)


def run(ctx: Ctx) -> None:
    ctx.say("topic", "Choosing today's topic")
    rejected: list[str] = ctx.ep.state.setdefault("rejected_topics", [])
    history = ctx.db.all_questions()
    series = next_series(ctx)
    threshold = int(ctx.cfg.get("gates.topic_max_similarity", 85))
    min_score = int(ctx.cfg.get("gates.topic_min_score", 8))

    if len(ctx.db.backlog()) < 10 and not ctx.cfg.offline:
        ctx.say("topic", "Backlog low; generating new ideas")
        for s in ctx.cfg.series.get("rotation", [series]):
            replenish(ctx, s, history)

    backlog = [t for t in ctx.db.backlog() if t["question"] not in rejected]
    pool = []
    for t in backlog:
        if is_blocked(t["question"]):
            ctx.db.set_topic_status(t["id"], "rejected", "blocklist")
            continue
        dup = too_similar(t["question"], history, threshold)
        if dup:
            ctx.db.set_topic_status(t["id"], "rejected", f"too similar to: {dup}")
            continue
        pool.append(t)
    if not pool:
        raise SkipTopic("No eligible topics in backlog")

    pool.sort(key=lambda t: (t["series"] != series, t["id"]))
    cands = pool[:6]
    try:
        scores = score(ctx, cands)
    except AllProvidersFailed:
        scores = {}
    bonus = series_bonus(ctx)

    ranked = []
    for c in cands:
        s = scores.get(c["question"], {})
        if s.get("blocked"):
            ctx.db.set_topic_status(c["id"], "rejected", "LLM flagged sensitive")
            continue
        fs = {f: int(s.get(f, 1)) for f in FACTORS}
        if not s:  # scoring unavailable: trust curated backlog
            fs = {f: 2 for f in FACTORS}
        total = sum(fs.values())
        rank = total + (1.5 if c["series"] == series else 0) + bonus.get(c["series"], 0)
        ranked.append((rank, total, fs, c))
    ranked.sort(key=lambda r: -r[0])
    passing = [r for r in ranked if r[1] >= min_score and r[2]["evidence"] == 2]
    if not passing:
        if not ranked:
            raise SkipTopic("No candidate passed topic screening")
        ctx.say("topic", "No candidate met the bar; using best available")
        passing = ranked[:1]
    _, total, fs, c = passing[0]
    topic = TopicCandidate(question=c["question"], series=c["series"], visual_idea=c.get("visual_idea", ""),
                           seed_sources=c.get("seed_sources", []), scores=fs, backlog_id=c["id"])
    ctx.ep.write("topic.json", topic)
    ctx.db.set_topic_status(c["id"], "in_progress")
    ctx.db.upsert_episode(ctx.ep.id, series=topic.series, question=topic.question, topic_id=c["id"], state="producing")
    from ..models import GateResult

    ctx.ep.set_gate(GateResult(gate="G1_topic", passed=total >= min_score, score=float(total), details=fs))
    ctx.say("topic", f"Selected: {topic.question} ({topic.series}, score {total}/10)")
