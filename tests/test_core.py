import pytest

from reelforge.align import align, proportional, script_tokens
from reelforge.models import Scene, Storyboard, WordTiming
from reelforge.stages.feedback import target_to_stage
from reelforge.stages.research import quote_found, tier
from reelforge.stages.storyboard import repair_coverage, validate
from reelforge.stages.timeline import chunk_captions
from reelforge.util import apply_lexicon, blocked_terms, extract_json


@pytest.mark.parametrize("raw", [
    '{"a": 1}',
    'Sure! ```json\n{"a": 1}\n```',
    'Here you go: {"a": 1} hope that helps {"b": 2}',
    'prefix {"a": 1, "s": "brace } inside"} suffix',
])
def test_extract_json_handles_llm_noise(raw):
    assert extract_json(raw)["a"] == 1


def test_blocklist_is_whole_word():
    assert blocked_terms("warm humid air and software") == []
    assert blocked_terms("Why did the war start?") == ["war"]
    assert "invest" in blocked_terms("Should you invest now?")


def test_lexicon_only_whole_words():
    assert apply_lexicon("GPS and GPSX", {"GPS": "G P S"}) == "G P S and GPSX"


def test_quote_verification_tolerates_typography_but_not_fabrication():
    text = "When air is cooled below its dew point,   some of the water vapor condenses into liquid water."
    assert quote_found("When air is cooled below its dew point, some of the water vapor condenses", text)
    assert quote_found("When air is cooled below its dew point, some of the water vapor condenses into liquid water.", text)
    assert not quote_found("Bottles leak water through microscopic pores in the plastic wall", text)
    assert not quote_found("dew", text)  # too short to count as evidence


def test_source_tiers():
    assert tier("https://www.usgs.gov/x") == "primary"
    assert tier("https://science.nasa.gov/moon") == "primary"
    assert tier("https://en.wikipedia.org/wiki/Dew") == "explainer"
    assert tier("https://randomblog.example/post") == "other"


def test_alignment_maps_heard_words_to_script_spelling():
    script = "The dew point, it's saturated."
    heard = [("the", 0.0, 0.2), ("do", 0.25, 0.4), ("point", 0.45, 0.7), ("it's", 0.8, 0.9), ("saturated", 0.95, 1.5)]
    words, wer = align(script, heard, 1.6)
    assert [w.word for w in words] == script_tokens(script)
    assert words[1].start >= words[0].end  # interpolated mismatch stays monotonic
    assert 0 < wer < 0.5


def test_proportional_timing_is_monotonic_and_bounded():
    ws = proportional(["a", "bb", "ccc,", "dddd."], 0.0, 4.0)
    assert all(a.end <= b.start + 1e-6 for a, b in zip(ws, ws[1:], strict=False))
    assert ws[-1].end <= 4.0


def _w(words):
    return [WordTiming(word=w, start=i * 0.3, end=i * 0.3 + 0.25) for i, w in enumerate(words)]


def test_captions_balanced_without_orphans():
    words = _w("Where did these drops come from? Cool it a little more, and some of that vapour turns into liquid.".split())
    caps = chunk_captions(words, max_chars=32, max_words=6, emphasis={"vapour"})
    texts = [c.text for c in caps]
    assert texts[0] == "Where did these drops come from?"
    assert all(len(c.text) <= 32 and len(c.text.split()) <= 6 for c in caps)
    assert all(len(c.text.split()) >= 2 for c in caps)
    assert any("vapour" in c.emphasis for c in caps)
    assert all(a.end <= b.start + 1e-6 for a, b in zip(caps, caps[1:], strict=False))


def test_storyboard_coverage_repair():
    sb = Storyboard(scenes=[
        Scene(idx=0, line_indices=[0], component="HookTitle", props={"title": "Q?"}),
        Scene(idx=1, line_indices=[2, 2], component="BigText", props={"text": "x"}),
        Scene(idx=2, line_indices=[3, 9], component="Nope", props={}),
    ])
    repair_coverage(sb, 4)
    assert [i for s in sb.scenes for i in s.line_indices] == [0, 1, 2, 3]
    problems = validate(sb, 4)
    assert any("unknown component" in p for p in problems)
    assert sb.scenes[2].component == "BigText"  # unknown component degraded to a safe one


@pytest.mark.parametrize("target,stage", [("hook", "script"), ("scene_3", "storyboard"), ("voice", "voice"),
                                          ("caption_text", "package"), ("captions", "timeline"), ("topic", "topic")])
def test_feedback_targets_route_to_smallest_stage(target, stage):
    assert target_to_stage(target) == stage
