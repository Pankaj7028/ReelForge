from reelforge.models import Script, ScriptLine
from reelforge.stages.script import deterministic_issues, revision_brief


def test_script_requires_six_to_eight_lines():
    script = Script(hook="Why does this happen?", lines=[ScriptLine(text="Why does this happen?")] * 5)
    issues = deterministic_issues(script, type("EvidenceStub", (), {"supported_claims": lambda self: []})(), 1, 100)
    assert "Use 6-8 lines (got 5)." in issues


def test_revision_brief_turns_scores_into_specific_next_attempt_instructions():
    brief = revision_brief(
        {"hook": 5, "accuracy": 9, "mechanism": 6},
        ["The answer arrives too late."],
        ["Move the direct answer to line 3."],
        [], [], 8.5, 7,
        [{"criterion": "hook", "instruction": "Replace line 1 with a concrete daylight-Moon puzzle."}],
    )
    text = "\n".join(brief)
    assert "Raise the overall critic average" in text
    assert "hook scored 5.0/10" in text
    assert "mechanism scored 6.0/10" in text
    assert "Move the direct answer to line 3." in text
    assert "concrete daylight-Moon puzzle" in text
