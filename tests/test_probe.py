import pytest

from probe import probe, summarize


def test_summarize_reads_video_and_audio(good_video):
    summary = summarize(probe(good_video))

    assert summary["video"] == {
        "codec": "h264", "width": 1280, "height": 720, "fps": 30.0, "pix_fmt": "yuv420p",
    }
    assert summary["audio"]["codec"] == "aac"
    assert summary["audio"]["sample_rate"] == 48000
    assert summary["duration"] == pytest.approx(3.0, abs=0.1)


def test_summarize_audio_only_file_has_no_video(audio_only):
    summary = summarize(probe(audio_only))

    assert "video" not in summary
    assert summary["audio"]["codec"] == "aac"


def test_summarize_converts_fractional_frame_rate():
    # A fake ffprobe result, so this test runs without any media file.
    info = {
        "format": {"duration": "10.0"},
        "streams": [{
            "codec_type": "video", "codec_name": "h264", "width": 1920, "height": 1080,
            "r_frame_rate": "30000/1001", "pix_fmt": "yuv420p",
        }],
    }
    assert summarize(info)["video"]["fps"] == 29.97
