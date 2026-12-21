import pytest

from detect import detect_black, detect_silence, measure_loudness


def test_no_black_frames_in_good_video(good_video):
    assert detect_black(good_video) == []


def test_finds_black_segment_at_the_end(broken_video):
    segments = detect_black(broken_video)

    assert len(segments) == 1
    assert segments[0]["start"] == pytest.approx(3.0, abs=0.1)
    assert segments[0]["duration"] == pytest.approx(2.0, abs=0.1)


def test_no_silence_in_good_video(good_video):
    assert detect_silence(good_video) == []


def test_finds_silence_at_the_end(broken_video):
    segments = detect_silence(broken_video)

    assert len(segments) == 1
    assert segments[0]["start"] == pytest.approx(3.0, abs=0.1)


def test_loudness_is_measured(good_video):
    result = measure_loudness(good_video)

    # A steady sine tone should land in a sensible range, not silence.
    assert -40 < result["integrated_lufs"] < -10
    assert result["true_peak_dbfs"] < 0
