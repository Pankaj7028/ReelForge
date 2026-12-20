from __future__ import annotations

from ..models import AssetRecord, Evidence, GateResult, PublishPackage, Script
from ..util import blocked_terms
from .base import Ctx


def run(ctx: Ctx) -> None:
    """G7: rights ledger, disclosure, sensitive content, claim coverage. Auto-fixes what it safely can."""
    ep = ctx.ep
    pkg = ep.read("package.json", PublishPackage)
    script = ep.read("script.json", Script)
    ev = ep.read("evidence.json", Evidence)
    assets = [AssetRecord(**a) for a in (ep.read_raw("assets.json") or [])]
    disclosure = ctx.cfg.get("channel.disclosure", "AI voice · illustrated graphics")
    issues, fixed = [], []

    for a in assets:
        if not a.licence or not a.sha256 or not ep.path(a.file).exists():
            issues.append(f"Rights record incomplete for {a.file}")
        if a.kind == "stock_image" and a.attribution and a.attribution not in pkg.yt_description:
            pkg.yt_description += f"\n{a.attribution}"
            fixed.append(f"Added attribution: {a.attribution}")
    if disclosure not in pkg.ig_caption:
        pkg.ig_caption += f"\n{disclosure}"
        fixed.append("Added AI disclosure to Instagram caption")
    if disclosure not in pkg.yt_description:
        pkg.yt_description += f"\n\n{disclosure}"
        fixed.append("Added AI disclosure to YouTube description")
    text = " ".join([script.narration, pkg.ig_caption, pkg.yt_title])
    hits = blocked_terms(text)
    if hits:
        issues.append(f"Sensitive terms present: {hits}")
    supported = {c.id for c in ev.supported_claims()}
    unmapped = [i for i, ln in enumerate(script.lines) if any(c not in supported for c in ln.claim_ids)]
    if unmapped:
        issues.append(f"Lines {unmapped} cite unverified claims")
    if len(pkg.hashtags) > 5:
        pkg.hashtags = pkg.hashtags[:5]
    if not pkg.yt_title or len(pkg.yt_title) > 100:
        issues.append("YouTube title missing or too long")
    voice = ep.read_raw("voice.json") or {}
    ep.write("package.json", pkg)
    ep.set_gate(GateResult(gate="G7_compliance", passed=not issues, issues=issues, fixes=fixed,
                           details={"assets": len(assets), "ai_voice": bool(voice.get("realistic", True)),
                                    "instagram_ai_label": "Turn on 'AI info' label in the Instagram app if it "
                                                          "was not applied automatically (API has no field for it)."}))
    ctx.say("compliance", f"{len(issues)} issues, {len(fixed)} auto-fixes")
