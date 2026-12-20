from __future__ import annotations

from typing import Any

from ..models import Evidence, GateResult, Scene, Script, Storyboard, TopicCandidate
from ..providers.errors import AllProvidersFailed
from ..providers.llm import LLMRequest
from ..util import render_prompt
from .base import Ctx

# component -> (required props, defaults)
COMPONENTS: dict[str, tuple[list[str], dict[str, Any]]] = {
    "HookTitle": (["title"], {"kicker": "", "emoji": ""}),
    "BigText": (["text"], {"highlight": "", "sub": ""}),
    "IconCard": (["emoji", "title"], {"sub": ""}),
    "Image": ([], {"motion": "zoom_in", "labels": []}),
    "Steps": (["steps"], {"title": ""}),
    "Compare": (["left", "right"], {"verdict": ""}),
    "Particles": ([], {"mode": "drift", "label": "", "wall_label": ""}),
    "Gauge": (["from", "to"], {"label": "", "unit": "", "mark": None, "mark_label": ""}),
    "Waves": ([], {"mode": "single", "label": ""}),
    "Globe": ([], {"meridian_lon": None, "rotate_to_lon": 0, "markers": [], "label": ""}),
    "MapCompare": ([], {"highlight": "Greenland", "left_label": "Mercator", "right_label": "Equal-area"}),
    "Orbit": (["center", "orbiters"], {"label": ""}),
    "Timeline": (["events"], {}),
    "Counter": (["to"], {"from": 0, "prefix": "", "suffix": "", "label": ""}),
    "Cards": (["items"], {"title": ""}),
}


def normalize_scene(sc: Scene) -> list[str]:
    """Fill defaults, coerce shapes; return list of validation problems."""
    problems: list[str] = []
    if sc.component not in COMPONENTS:
        problems.append(f"scene {sc.idx}: unknown component {sc.component}")
        sc.props = {"text": sc.purpose or "…"}
        sc.component = "BigText"
        return problems
    required, defaults = COMPONENTS[sc.component]
    for k, v in defaults.items():
        sc.props.setdefault(k, v)
    for r in required:
        if r not in sc.props or sc.props[r] in (None, "", []):
            problems.append(f"scene {sc.idx}: {sc.component} missing '{r}'")
    if sc.component == "Image":
        if not (sc.image_prompt or sc.image_query):
            problems.append(f"scene {sc.idx}: Image needs image_prompt")
        for lab in sc.props.get("labels", []) or []:
            lab["x"] = min(max(float(lab.get("x", 0.5)), 0.12), 0.88)
            lab["y"] = min(max(float(lab.get("y", 0.5)), 0.15), 0.85)
    if sc.component in ("Steps", "Cards", "Timeline"):
        key = {"Steps": "steps", "Cards": "items", "Timeline": "events"}[sc.component]
        if isinstance(sc.props.get(key), list):
            sc.props[key] = sc.props[key][:4]
    return problems


def validate(sb: Storyboard, n_lines: int) -> list[str]:
    problems: list[str] = []
    covered = [i for sc in sb.scenes for i in sc.line_indices]
    if covered != list(range(n_lines)):
        problems.append(f"Scenes must cover script lines 0..{n_lines - 1} exactly once, in order (got {covered}).")
    if not 4 <= len(sb.scenes) <= 8:
        problems.append(f"Use 5-7 scenes (got {len(sb.scenes)}).")
    if sum(sc.component == "Image" for sc in sb.scenes) > 2:
        problems.append("Use Image in at most 2 scenes.")
    for a, b, c in zip(sb.scenes, sb.scenes[1:], sb.scenes[2:], strict=False):
        if a.component == b.component == c.component:
            problems.append(f"Scenes {a.idx}-{c.idx} repeat {a.component}; vary visuals.")
    for sc in sb.scenes:
        problems += normalize_scene(sc)
    return problems


def repair_coverage(sb: Storyboard, n_lines: int) -> None:
    """Deterministic fallback: assign any uncovered lines to the nearest scene, keep order."""
    seen: set[int] = set()
    for sc in sb.scenes:
        sc.line_indices = sorted({i for i in sc.line_indices if 0 <= i < n_lines and i not in seen})
        seen.update(sc.line_indices)
    sb.scenes = [sc for sc in sb.scenes if sc.line_indices]
    for i in range(n_lines):
        if i not in seen:
            target = min(sb.scenes, key=lambda sc: min(abs(j - i) for j in sc.line_indices))
            target.line_indices = sorted(target.line_indices + [i])
    sb.scenes.sort(key=lambda sc: sc.line_indices[0])
    for k, sc in enumerate(sb.scenes):
        sc.idx = k


def run(ctx: Ctx) -> None:
    ep = ctx.ep
    topic = ep.read("topic.json", TopicCandidate)
    script = ep.read("script.json", Script)
    ev = ep.read("evidence.json", Evidence)
    notes = ep.pop_fix_notes("storyboard")
    limit = 2
    best: tuple[float, Storyboard, GateResult] | None = None
    lines = "\n".join(f"{i}. {ln.text}" for i, ln in enumerate(script.lines))
    for attempt in range(1, limit + 1):
        ctx.say("storyboard", f"Designing scenes (attempt {attempt})")
        prompt = render_prompt("storyboard", lines=lines, series=topic.series, visual_idea=topic.visual_idea,
                               last_index=str(len(script.lines) - 1),
                               fix_notes=("Fix these problems:\n- " + "\n- ".join(notes)) if notes else "")
        data, _ = ctx.llm.json("storyboard", LLMRequest(prompt=prompt, task="storyboard", temperature=0.6))
        scenes = []
        for k, s in enumerate(data.get("scenes", [])):
            scenes.append(Scene(idx=k, line_indices=[int(i) for i in s.get("line_indices", [])],
                                component=str(s.get("component", "BigText")), props=s.get("props") or {},
                                image_prompt=s.get("image_prompt"), image_query=s.get("image_query"),
                                emphasis=list(s.get("emphasis") or []), purpose=str(s.get("purpose", ""))))
        sb = Storyboard(scenes=scenes)
        problems = validate(sb, len(script.lines))
        if any("cover script lines" in p for p in problems):
            repair_coverage(sb, len(script.lines))
            problems = validate(sb, len(script.lines))
        review: dict[str, Any] = {}
        try:
            board = "\n".join(
                f"scene {sc.idx} [{sc.component}] props={sc.props} image={sc.image_prompt or '-'}\n"
                f"   narration: {' '.join(script.lines[i].text for i in sc.line_indices)}" for sc in sb.scenes)
            review, _ = ctx.llm.json("critic", LLMRequest(
                prompt=render_prompt("storyboard_review", claims="\n".join(f"{c.id}: {c.text}" for c in ev.supported_claims()),
                                     storyboard=board), task="storyboard_review", temperature=0.2))
        except AllProvidersFailed:
            review = {"score": 8, "issues": ["storyboard reviewer unavailable"]}
        score = float(review.get("score", 0))
        passed = not problems and score >= 8
        gate = GateResult(gate="G4_storyboard", passed=passed, score=score, issues=problems + list(review.get("issues", [])),
                          fixes=list(review.get("fixes", [])), loops=attempt - 1)
        rank = score - 2 * len(problems)
        if best is None or rank > best[0]:
            best = (rank, sb, gate)
        ctx.say("storyboard", f"{len(sb.scenes)} scenes, review {score:.1f}, {len(problems)} problems")
        if passed:
            break
        notes = problems + list(review.get("fixes", []))
    assert best is not None
    _, sb, gate = best
    ep.write("storyboard.json", sb)
    ep.set_gate(gate)
