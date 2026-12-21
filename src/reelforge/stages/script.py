from __future__ import annotations

import re
from typing import Any

from ..models import Evidence, GateResult, Script, ScriptLine, TopicCandidate
from ..providers.llm import LLMRequest
from ..util import apply_lexicon, render_prompt, style_rules
from .base import Ctx, SkipTopic, StopRun

HYPE = ("mind-blowing", "mind blowing", "insane", "you won't believe", "crazy", "shocking", "smash", "like and subscribe",
        "follow for more", "hey guys", "welcome back")

# Keep this in code as well as in the critic prompt.  That lets us turn a low
# score into instructions the writer can act on, rather than merely telling it
# that a previous draft was "weak".
RUBRIC_GUIDANCE = {
    "hook": "Open with the specific surprising result or object. Make the puzzle clear in one short spoken line.",
    "early_answer": "State the direct answer by line 3; do not make the viewer wait for it.",
    "mechanism": "Explain the cause as two or three concrete cause-and-effect steps, using plain words.",
    "payoff": "End with one familiar everyday example that proves why the explanation matters.",
    "clarity": "Replace jargon and abstract phrasing with ordinary words a 16-year-old understands on one listen.",
    "accuracy": "Keep every factual statement within the approved claims and preserve their caveats.",
    "speakability": "Use short, natural sentences that are easy to say aloud; split any crowded phrasing.",
    "style": "Follow the supplied house style, avoiding hype, greetings, calls to action, and generic filler.",
}


def deterministic_issues(s: Script, ev: Evidence, lo: int, hi: int) -> list[str]:
    issues = []
    n = s.word_count
    if not lo <= n <= hi:
        issues.append(f"Script has {n} words; must be {lo}-{hi} words in total.")
    if not 6 <= len(s.lines) <= 8:
        issues.append(f"Use 6-8 lines (got {len(s.lines)}).")
    supported = {c.id for c in ev.supported_claims()}
    for i, line in enumerate(s.lines):
        bad = [c for c in line.claim_ids if c not in supported]
        if bad:
            issues.append(f"Line {i} cites unverified claims {bad}; rephrase using only supported claims.")
        for sent in re.split(r"(?<=[.?!])\s+", line.text):
            if len(sent.split()) > 18:
                issues.append(f"Line {i} has a sentence over 18 words; split it.")
        low = line.text.lower()
        for h in HYPE:
            if h in low:
                issues.append(f"Line {i} uses banned phrase '{h}'.")
    if s.lines and s.hook and s.lines[0].text.strip().lower() != s.hook.strip().lower():
        issues.append("Line 0 must be exactly the chosen hook.")
    return issues


def critique(ctx: Ctx, topic: TopicCandidate, ev: Evidence, s: Script, rules: list[str]) -> tuple[dict[str, Any], str]:
    claims = "\n".join(f"{c.id}: {c.text}" for c in ev.supported_claims())
    script = "\n".join(f"{i}. {ln.text}  [claims: {', '.join(ln.claim_ids) or '-'}]" for i, ln in enumerate(s.lines))
    prompt = render_prompt("script_critic", question=topic.question, claims=claims, script=script,
                           style_rules="\n".join(f"- {r}" for r in rules))
    data, res = ctx.llm.json("script_critic", LLMRequest(prompt=prompt, task="script_critic", temperature=0.2))
    return data, res.label


def revision_brief(
    scores: dict[str, float],
    issues: list[str],
    fixes: list[str],
    unsupported: list[str],
    deterministic: list[str],
    min_avg: float,
    min_item: float,
    critic_plan: Any = None,
) -> list[str]:
    """Build an ordered, specific brief that the next writer attempt receives.

    A critic's free-form issues are useful to a human but frequently too vague
    for a writer model.  Each failed rubric item therefore gets an explicit
    target and an instruction, followed by the critic's line-level rewrite
    suggestions and the hard deterministic constraints.
    """
    brief: list[str] = []
    avg = sum(scores.values()) / len(scores) if scores else 0.0
    if not scores:
        brief.append("The critic returned no usable rubric scores. Produce a complete, evidence-backed rewrite that satisfies every script requirement.")
    elif avg < min_avg:
        brief.append(f"Raise the overall critic average from {avg:.1f}/10 to at least {min_avg:.1f}/10.")

    for criterion, score in sorted(scores.items(), key=lambda item: item[1]):
        if score < min_item:
            brief.append(
                f"Priority — {criterion} scored {score:.1f}/10 (minimum {min_item:.1f}). {RUBRIC_GUIDANCE.get(criterion, 'Make this criterion concrete and specific.')}"
            )
        elif score < min_avg:
            brief.append(
                f"Improve {criterion} from {score:.1f}/10 toward {min_avg:.1f}/10. {RUBRIC_GUIDANCE.get(criterion, 'Make this criterion more specific.')}"
            )

    for problem in deterministic:
        brief.append(f"Required correction: {problem}")
    for claim in unsupported:
        brief.append(f"Remove this unsupported claim or replace it with an approved claim: {claim}")

    if isinstance(critic_plan, list):
        for item in critic_plan:
            if isinstance(item, dict):
                instruction = str(item.get("instruction") or item.get("fix") or item.get("problem") or "").strip()
                rewrite = str(item.get("example_rewrite") or "").strip()
                if instruction:
                    brief.append(f"Critic instruction: {instruction}" + (f" Example rewrite: {rewrite}" if rewrite else ""))
            elif str(item).strip():
                brief.append(f"Critic instruction: {str(item).strip()}")
    for fix in fixes:
        if str(fix).strip():
            brief.append(f"Critic instruction: {str(fix).strip()}")
    for issue in issues:
        if str(issue).strip():
            brief.append(f"Do not repeat this problem: {str(issue).strip()}")

    # De-duplicate while preserving priority and keep the prompt focused.
    return list(dict.fromkeys(brief))[:14]


def run(ctx: Ctx) -> None:
    ep = ctx.ep
    topic = ep.read("topic.json", TopicCandidate)
    ev = ep.read("evidence.json", Evidence)
    lo, hi = ctx.cfg.get("video.target_words", [75, 90])
    min_avg = float(ctx.cfg.get("gates.script_min_avg", 8.5))
    min_item = float(ctx.cfg.get("gates.script_min_item", 7))
    limit = int(ctx.cfg.get("gates.loops.script", 3))
    rules = style_rules()
    claims = "\n".join(f"{c.id}: {c.text}" + (f" (caveat: {c.caveat})" if c.caveat else "") for c in ev.supported_claims())
    notes = ep.pop_fix_notes("script")

    best: tuple[float, Script, GateResult] | None = None
    reviews: list[dict[str, Any]] = []
    for attempt in range(1, limit + 1):
        ctx.say("script", f"Writing script (attempt {attempt}/{limit})")
        prompt = render_prompt(
            "script_write", channel=ctx.cfg.get("channel.name"), audience=ctx.cfg.get("channel.audience"),
            language=ctx.cfg.get("channel.language"), question=topic.question, claims=claims,
            style_rules="\n".join(f"- {r}" for r in rules), min_words=str(lo), max_words=str(hi),
            fix_notes=("Fix these problems from the previous review:\n- " + "\n- ".join(notes)) if notes else "")
        data, wres = ctx.llm.json("script_writer", LLMRequest(prompt=prompt, task="script_write", temperature=0.8))
        lines = [ScriptLine(text=str(x.get("text", "")).strip(), claim_ids=list(x.get("claim_ids") or []))
                 for x in data.get("lines", []) if str(x.get("text", "")).strip()]
        s = Script(hook=str(data.get("hook", lines[0].text if lines else "")).strip(),
                   hook_candidates=list(data.get("hook_candidates", [])), lines=lines,
                   takeaway=str(data.get("takeaway", ev.takeaway)))
        if s.lines and s.hook and s.lines[0].text.strip().lower() != s.hook.lower():
            if s.hook.lower() in s.lines[0].text.lower():
                s.hook = s.lines[0].text
            else:
                s.lines.insert(0, ScriptLine(text=s.hook))
        if not s.lines:  # malformed reply (e.g. a small fallback model): don't spend a critic call grading nothing
            ctx.say("script", f"{wres.label} returned no script lines; retrying")
            reviews.append({"attempt": attempt, "score": None, "scores": {}, "words": 0, "passed": False,
                            "issues": [f"{wres.label} returned no script lines"], "revision_brief": []})
            notes = ["Your previous reply had no script. Return the complete JSON with a non-empty \"lines\" array."]
            continue
        det = deterministic_issues(s, ev, lo, hi)
        crit, critic_label = critique(ctx, topic, ev, s, rules)
        scores = {k: float(v) for k, v in (crit.get("scores") or {}).items()}
        avg = sum(scores.values()) / len(scores) if scores else 0.0
        mn = min(scores.values()) if scores else 0.0
        unsupported = [u for u in crit.get("unsupported_claims", []) if u]
        critic_issues = [str(i) for i in crit.get("issues", []) if str(i).strip()]
        critic_fixes = [str(i) for i in crit.get("fixes", []) if str(i).strip()]
        brief = revision_brief(scores, critic_issues, critic_fixes, unsupported, det, min_avg, min_item,
                               crit.get("revision_plan"))
        s.critic_scores, s.critic_notes = scores, critic_issues
        passed = not det and avg >= min_avg and mn >= min_item and not unsupported
        gate = GateResult(gate="G3_script", passed=passed, score=round(avg, 2), issues=det + s.critic_notes +
                          [f"Unsupported: {u}" for u in unsupported], fixes=brief,
                          details={"scores": scores, "words": s.word_count, "attempt": attempt,
                                   "writer": wres.label, "critic": critic_label,
                                   "score_targets": {"average": min_avg, "item": min_item},
                                   "revision_brief": brief}, loops=attempt - 1)
        reviews.append({"attempt": attempt, "score": gate.score, "scores": scores, "words": s.word_count,
                        "passed": passed, "issues": gate.issues, "revision_brief": brief})
        rank = avg - 2 * len(det) - 3 * len(unsupported)
        if best is None or rank > best[0]:
            best = (rank, s, gate)
        ctx.say("script", f"Critic avg {avg:.1f} (min {mn:.0f}), {s.word_count} words, "
                          f"{len(det)} rule issues -> {'PASS' if passed else 'revise'}")
        if passed:
            break
        # This exact brief is added to the next writer prompt, so every retry
        # knows both what failed and the measurable bar it must reach.
        notes = brief

    if best is None:  # every attempt came back empty: provider trouble, so keep the topic and resume later
        raise StopRun("The script writer returned no usable script in any attempt; try again later")
    _, s, gate = best
    gate.details["attempts"] = reviews
    ep.write("script_review.json", {
        "question": topic.question,
        "passed": gate.passed,
        "best_attempt": gate.details["attempt"],
        "score_targets": gate.details["score_targets"],
        "revision_brief": gate.details["revision_brief"],
        "attempts": reviews,
    })
    if not gate.passed:
        if gate.score is not None and gate.score >= min_avg - 1.0 and not any("Unsupported" in i for i in gate.issues):
            gate.details["accepted_below_bar"] = True
            ctx.say("script", "Accepting best attempt slightly below bar (flagged on scorecard)")
        else:
            # Persist the diagnostic before the pipeline drops the topic. The
            # script artifact is deliberately not written: downstream stages
            # must never consume a failed draft.
            ep.set_gate(gate)
            summary = "; ".join(gate.details["revision_brief"][:3])
            raise SkipTopic(f"Script could not reach quality bar: {summary}")
    s.tts_text = apply_lexicon(s.narration, ctx.cfg.lexicon or {})
    ep.write("script.json", s)
    ep.set_gate(gate)
