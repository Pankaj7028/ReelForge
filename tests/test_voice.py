import pytest

from reelforge.stages.voice import load_speeds, pace_speed, save_speed


@pytest.mark.parametrize("cur,wpm,expected", [
    (1.0, 215, round(147.5 / 215, 3)),   # Sarvam 'shubh' at default pace: slow it down
    (0.69, 140, None),                   # already inside 125-170: keep
    (1.0, 100, round(147.5 / 100, 3)),   # too slow: speed up
    (1.0, 1000, 0.5),                    # clamped to the provider-safe range
])
def test_pace_speed_targets_middle_of_range(cur, wpm, expected):
    assert pace_speed(cur, wpm, 125, 170) == expected


def test_learned_speed_persists_per_voice():
    save_speed("sarvam:shubh", 0.686)
    assert load_speeds() == {"sarvam:shubh": 0.686}
