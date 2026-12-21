import pytest

import cli
from checks import check, run_checks, run_content_checks


def by_name(results):
    """Turn a list of results into a dict keyed by check name."""
    return {r["check"]: r for r in results}


# --- format checks (no media files needed) ---

def test_check_passes_when_values_match():
    assert check("video.width", 1280, 1280)["passed"] is True


def test_check_fails_when_values_differ():
    assert check("video.width", 640, 1280)["passed"] is False


def test_missing_stream_fails():
    summary = {"duration": 5.0, "video": {"codec": "h264"}}
    spec = {"audio": {"codec": "aac"}}

    results = run_checks(summary, spec)

    assert results == [{"check": "audio stream", "expected": "present",
                        "actual": "missing", "passed": False}]


def test_duration_limit():
    spec = {"max_duration": 10}

    assert run_checks({"duration": 9.5}, spec)[0]["passed"] is True
    assert run_checks({"duration": 12.0}, spec)[0]["passed"] is False


# --- content checks (use generated media) ---

CONTENT_SPEC = {"max_black_seconds": 0.5, "max_silence_seconds": 1.0}


def test_good_video_passes_content_checks(good_video):
    results = run_content_checks(good_video, 3.0, CONTENT_SPEC)

    assert all(r["passed"] for r in results)


def test_broken_video_fails_black_and_silence(broken_video):
    results = by_name(run_content_checks(broken_video, 5.0, CONTENT_SPEC))

    assert results["longest black segment"]["passed"] is False
    assert results["longest silence"]["passed"] is False


# --- command-line exit codes ---

def run_cli(monkeypatch, *args):
    monkeypatch.setattr("sys.argv", ["mediacheck", *args])
    with pytest.raises(SystemExit) as exit_info:
        cli.main()
    return exit_info.value.code


def test_cli_exits_0_when_all_files_pass(monkeypatch, tmp_path, good_video):
    spec = tmp_path / "spec.json"
    spec.write_text('{"video": {"codec": "h264", "pix_fmt": "yuv420p"}, "max_black_seconds": 0.5}')

    assert run_cli(monkeypatch, "check", good_video, "--spec", str(spec)) == 0


def test_cli_exits_1_when_a_file_fails(monkeypatch, tmp_path, good_video, broken_video):
    spec = tmp_path / "spec.json"
    spec.write_text('{"max_black_seconds": 0.5}')

    assert run_cli(monkeypatch, "check", good_video, broken_video, "--spec", str(spec)) == 1


def test_cli_reports_missing_file(monkeypatch, tmp_path, capsys):
    spec = tmp_path / "spec.json"
    spec.write_text("{}")

    assert run_cli(monkeypatch, "check", "does-not-exist.mp4", "--spec", str(spec)) == 1
    assert "file not found" in capsys.readouterr().out
