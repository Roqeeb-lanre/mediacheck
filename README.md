# mediacheck

Automated quality checks for audio and video files.

`mediacheck` inspects media files and checks them against a spec you write in JSON. It reports **PASS** or **FAIL** for each rule. It catches problems that are easy to miss by eye: the wrong format or frame rate, stretches of black video or silence, loudness outside broadcast standards, and pixel formats that many players can't decode.

It's built in Python on top of FFmpeg, and it's designed to run in automated pipelines. The exit code tells a CI job or render farm whether a file is safe to publish.

## Example

```
$ python cli.py check final.mp4 broken.mp4 --spec spec.json

final.mp4
  PASS  video.codec: expected h264, got h264
  PASS  video.pix_fmt: expected yuv420p, got yuv420p
  PASS  longest black segment: expected <= 0.5s, got 0.0
  PASS  loudness: expected -23 ± 1 LUFS, got -23.0
  ...
  12/12 checks passed

broken.mp4
  ...
  FAIL  longest black segment: expected <= 0.5s, got 1.97
  FAIL  longest silence: expected <= 1.0s, got 2.01
  10/12 checks passed

1/2 files passed
```

The command exits with `0` when every file passes and `1` when any file fails.

## What it checks

| Area | Check | How |
|---|---|---|
| Format | codec, resolution, frame rate, pixel format, sample rate, duration | `ffprobe` JSON output |
| Picture | stretches of black video | FFmpeg `blackdetect` filter |
| Sound | stretches of silence | FFmpeg `silencedetect` filter |
| Loudness | integrated loudness (LUFS) and true peak (dBFS), EBU R128 | FFmpeg `ebur128` filter |

## Requirements

- Python 3.10+
- FFmpeg and ffprobe on your `PATH`

The tool itself uses only the Python standard library. `pytest` is needed only to run the tests.

## Usage

```bash
# Show a file's technical details
python cli.py probe video.mp4

# Find black frames, silence and loudness
python cli.py detect video.mp4

# Check one or more files against a spec
python cli.py check video1.mp4 video2.mp4 --spec spec.json

# Save the results as JSON and as a shareable HTML report
python cli.py check *.mp4 --spec spec.json --output report.json --html report.html
```

The HTML report is a single self-contained file, so you can email it or attach it to a ticket.

## Writing a spec

```json
{
  "video": { "codec": "h264", "width": 1280, "height": 720, "fps": 30, "pix_fmt": "yuv420p" },
  "audio": { "codec": "aac", "sample_rate": 48000 },
  "max_duration": 600,
  "max_black_seconds": 0.5,
  "max_silence_seconds": 1.0,
  "loudness": { "target_lufs": -23, "tolerance": 1, "max_true_peak": -1 }
}
```

Every rule is optional. Leave out the ones you don't need.

## Try it with generated test media

You don't need any video files. FFmpeg can generate them:

```bash
# A clean 5-second test pattern with a tone
ffmpeg -f lavfi -i testsrc=d=5:s=1280x720:r=30 -f lavfi -i sine=f=440:d=5:sample_rate=48000 \
  -c:v libx264 -pix_fmt yuv420p -c:a aac good.mp4

# 3 seconds of picture, then 2 seconds of black and silence
ffmpeg -f lavfi -i testsrc=d=3:s=1280x720:r=30 -f lavfi -i color=black:s=1280x720:r=30:d=2 \
  -f lavfi -i sine=f=440:d=3:sample_rate=48000 -f lavfi -i anullsrc=r=48000:cl=mono:d=2 \
  -filter_complex "[0:v][2:a][1:v][3:a]concat=n=2:v=1:a=1[v][a]" -map "[v]" -map "[a]" \
  -c:v libx264 -pix_fmt yuv420p -c:a aac broken.mp4

python cli.py check good.mp4 broken.mp4 --spec spec.json --html report.html
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest -v
```

The test suite generates its own media with FFmpeg, so the results are the same on any machine. It covers file probing, each detector, the PASS/FAIL logic and the command-line exit codes. The tests run automatically on every push with GitHub Actions.

## Project structure

```
probe.py     reads a file's details with ffprobe
detect.py    black, silence and loudness detection with FFmpeg filters
checks.py    compares measurements with the spec
report.py    builds the HTML report
cli.py       the command-line interface
tests/       pytest suite with generated fixtures
```

## Notes from building it

- **FFmpeg writes its analysis to stderr, not stdout.** The detectors run FFmpeg with `-f null -` so it analyses the file without writing any output. Then they read the results from stderr with regular expressions.
- **Video and audio end at slightly different times.** On a 30fps file, black detection ended at 4.967s while silence ended at 5.013s. Video time moves in whole frames (1/30s each), and the AAC encoder works in blocks of 1,024 samples, which pads the end of the audio. Checks need tolerances for this, which is why the tests use `pytest.approx`.
- **A file can pass every check and still not play.** FFmpeg encoded one test file as `yuv444p` (H.264 High 4:4:4), which QuickTime, Safari and most phones can't decode. Every check passed, so I added a pixel-format rule to catch it.

## Roadmap

- Freeze-frame detection
- Audio/video sync offset measurement
- Comparing a processed file with its source (PSNR / SSIM / VMAF)
- Packaging as an installable `mediacheck` command
