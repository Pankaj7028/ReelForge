import pytest

from reelforge import media
from reelforge.pipeline import Pipeline


@pytest.mark.e2e
def test_offline_pipeline_produces_reviewable_video_and_applies_feedback():
    p = Pipeline()
    ep = p.produce()
    assert ep.state["status"] == "awaiting_review"
    video = ep.path("renders/final.mp4")
    info = media.probe(video)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    assert (v["width"], v["height"]) == (1080, 1920)
    assert 25 <= float(info["format"]["duration"]) <= 46
    for gate in ("G2_evidence", "G3_script", "G4_storyboard", "G6_final_review", "G7_compliance"):
        assert gate in ep.state["gates"]
    assert ep.state["gates"]["G7_compliance"]["passed"], ep.state["gates"]["G7_compliance"]["issues"]
    pkg = ep.read_raw("package.json")
    assert "AI voice" in pkg["ig_caption"] and "Sources" in pkg["yt_description"]

    voice_before = ep.path("voice.json").read_text(encoding="utf-8")
    ep2 = p.request_changes(ep.id, "Scene 2 vapour dots should be bigger", keep_global=False)
    assert ep2.state["revision"] == 2
    assert ep2.path("renders/rev1.mp4").exists()
    # A storyboard-only note must not re-synthesise (and re-pay for) the narration.
    assert ep2.path("voice.json").read_text(encoding="utf-8") == voice_before
    assert p.approve(ep2.id).get("skipped")  # offline: never uploads
