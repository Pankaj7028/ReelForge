from reelforge.db import DB
from reelforge.engine.budget import Budget
from reelforge.engine.episode import Episode
from reelforge.pipeline import NAMES, input_hash
from reelforge.providers.instagram import InstagramPublisher


def test_budget_switches_to_free_only_near_cap():
    db = DB()
    b = Budget(db)
    assert b.can_spend(10)
    db.record_spend("sarvam", b.cap * b.soft + 1)
    assert b.free_only()
    assert not b.can_spend(0.5)


def test_cache_hash_changes_with_upstream_and_fix_notes():
    ep = Episode("t1")
    ep.write("script.json", {"a": 1})
    h1 = input_hash(ep, ["script.json"], [], "storyboard")
    assert h1 == input_hash(ep, ["script.json"], [], "storyboard")
    ep.write("script.json", {"a": 2})
    h2 = input_hash(ep, ["script.json"], [], "storyboard")
    assert h2 != h1
    ep.add_fix_notes("storyboard", ["make scene 2 clearer"])
    assert input_hash(ep, ["script.json"], [], "storyboard") != h2


def test_invalidate_from_clears_downstream_only():
    ep = Episode("t2")
    for s in NAMES:
        ep.mark_stage(s, "x")
    ep.invalidate_from(NAMES, "voice")
    assert ep.stage_hash("storyboard") == "x"
    assert ep.stage_hash("voice") is None and ep.stage_hash("compliance") is None


def test_instagram_publish_never_reposts(monkeypatch, tmp_path):
    """If an identical caption is already live (e.g. crash after publish), we must not publish again."""
    ig = InstagramPublisher()
    calls = []
    monkeypatch.setattr(InstagramPublisher, "ig_id", property(lambda self: "123"))
    monkeypatch.setattr(ig, "_get", lambda path, **p: {"data": [{"id": "m1", "caption": "Hello world", "permalink": "u"}]})
    monkeypatch.setattr(ig, "_post", lambda path, **d: calls.append(path) or {"id": "x"})
    state: dict = {}
    video = tmp_path / "v.mp4"
    video.write_bytes(b"0")
    ig.publish(video, "Hello world", 0, state, lambda: None)
    assert state["media_id"] == "m1" and calls == []
    # Already-published state short-circuits entirely
    assert ig.publish(video, "Hello world", 0, {"media_id": "m1"}, lambda: None)["media_id"] == "m1"
