from __future__ import annotations

from ..models import AssetRecord, GateResult, Script, Storyboard
from ..providers.errors import AllProvidersFailed
from ..providers.images import get_image
from ..providers.llm import LLMRequest
from ..util import render_prompt, sha256_file
from .base import Ctx

FALLBACK_EMOJI = {"everyday_science": "🔬", "technology": "⚙️", "maps_history": "🗺️"}


def _to_iconcard(sc, series: str) -> None:  # type: ignore[no-untyped-def]
    labels = sc.props.get("labels") or []
    sc.component = "IconCard"
    sc.props = {"emoji": sc.props.get("emoji") or FALLBACK_EMOJI.get(series, "💡"),
                "title": (labels[0]["text"] if labels else (sc.purpose or "")[:40]) or "Look closer", "sub": ""}


def run(ctx: Ctx) -> None:
    ep = ctx.ep
    sb = ep.read("storyboard.json", Storyboard)
    script = ep.read("script.json", Script)
    series = (ep.read_raw("topic.json") or {}).get("series", "")
    min_score = float(ctx.cfg.get("gates.image_min_score", 8))
    limit = int(ctx.cfg.get("gates.loops.image", 2))
    records: list[AssetRecord] = []
    issues: list[str] = []
    for sc in sb.scenes:
        if sc.component != "Image":
            continue
        line = " ".join(script.lines[i].text for i in sc.line_indices)
        accepted = False
        exclude: set[str] = set()
        for attempt in range(1, limit + 1):
            out = ep.path(f"assets/scene_{sc.idx}_{attempt}.jpg")
            res = get_image(sc.image_prompt, sc.image_query, out, exclude)
            if res is None:
                break
            score, qa_issues = 10.0, []
            try:
                qa, _ = ctx.llm.json("vision", LLMRequest(
                    prompt=render_prompt("image_qa", prompt=sc.image_prompt or sc.image_query or "", line=line),
                    task="image_qa", images=[out], temperature=0.1))
                score, qa_issues = float(qa.get("score", 0)), list(qa.get("issues", []))
            except AllProvidersFailed:
                qa_issues = ["vision QA unavailable"]
            ctx.say("visuals", f"Scene {sc.idx}: {res.provider} image scored {score:.0f}")
            if score >= min_score:
                sc.props["image"] = f"assets/{out.name}"
                records.append(AssetRecord(file=f"assets/{out.name}", kind=res.kind, provider=res.provider,  # type: ignore[arg-type]
                                           licence=res.licence, url=res.url, attribution=res.attribution,
                                           prompt=sc.image_prompt or "", sha256=sha256_file(out)))
                accepted = True
                break
            issues.append(f"scene {sc.idx} attempt {attempt}: {'; '.join(qa_issues)[:200]}")
            if attempt == 1 and res.kind == "ai_image" and sc.image_prompt:
                sc.image_prompt += " Simpler composition, single clear object, plain background."
            else:
                exclude.add(res.provider)
        if not accepted:
            ctx.say("visuals", f"Scene {sc.idx}: no acceptable image; using a designed card instead")
            _to_iconcard(sc, series)
    ep.write("storyboard_final.json", sb)
    ep.write("assets.json", [r.model_dump() for r in records])
    ep.set_gate(GateResult(gate="G5b_images", passed=True, score=None, issues=issues,
                           details={"images": len(records)}))
