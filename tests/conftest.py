"""Shared test fixtures: small media files generated with FFmpeg."""
import subprocess

import pytest


def ffmpeg(*args):
    """Run ffmpeg quietly and fail the test if it errors."""
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args],
        check=True,
    )


@pytest.fixture(scope="session")
def media_dir(tmp_path_factory):
    return tmp_path_factory.mktemp("media")


@pytest.fixture(scope="session")
def good_video(media_dir):
    """3 seconds of test pattern with a steady tone. Nothing wrong with it."""
    path = media_dir / "good.mp4"
    ffmpeg(
        "-f", "lavfi", "-i", "testsrc=d=3:s=1280x720:r=30",
        "-f", "lavfi", "-i", "sine=f=440:d=3:sample_rate=48000",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(path),
    )
    return str(path)


@pytest.fixture(scope="session")
def broken_video(media_dir):
    """3 seconds of picture and tone, then 2 seconds of black and silence."""
    path = media_dir / "broken.mp4"
    ffmpeg(
        "-f", "lavfi", "-i", "testsrc=d=3:s=1280x720:r=30",
        "-f", "lavfi", "-i", "color=black:s=1280x720:r=30:d=2",
        "-f", "lavfi", "-i", "sine=f=440:d=3:sample_rate=48000",
        "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono:d=2",
        "-filter_complex", "[0:v][2:a][1:v][3:a]concat=n=2:v=1:a=1[v][a]",
        "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(path),
    )
    return str(path)


@pytest.fixture(scope="session")
def audio_only(media_dir):
    """A file with no video stream at all."""
    path = media_dir / "tone.m4a"
    ffmpeg("-f", "lavfi", "-i", "sine=f=440:d=2:sample_rate=48000", "-c:a", "aac", str(path))
    return str(path)
