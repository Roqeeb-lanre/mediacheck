import re
import subprocess


def run_filter(path, args):
    """Run ffmpeg with an analysis filter and return its log (ffmpeg writes it to stderr)."""
    result = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", path, *args, "-f", "null", "-"],
        capture_output=True, text=True,
    )
    return result.stderr


def detect_black(path, min_duration=0.5):
    """Find stretches of black video."""
    log = run_filter(path, ["-vf", f"blackdetect=d={min_duration}:pix_th=0.10", "-an"])
    pattern = r"black_start:([\d.]+) black_end:([\d.]+) black_duration:([\d.]+)"
    return [
        {"start": float(m[1]), "end": float(m[2]), "duration": float(m[3])}
        for m in re.finditer(pattern, log)
    ]


def detect_silence(path, noise_db=-50, min_duration=0.5):
    """Find stretches of silent audio."""
    log = run_filter(path, ["-af", f"silencedetect=noise={noise_db}dB:d={min_duration}", "-vn"])
    starts = [float(s) for s in re.findall(r"silence_start: (-?[\d.]+)", log)]
    ends = [float(e) for e in re.findall(r"silence_end: ([\d.]+)", log)]

    segments = []
    for i, start in enumerate(starts):
        end = ends[i] if i < len(ends) else None  # silence can run to the end of the file
        segments.append({"start": max(start, 0.0), "end": end})
    return segments


def measure_loudness(path):
    """Measure loudness using the EBU R128 broadcast standard."""
    log = run_filter(path, ["-af", "ebur128=peak=true", "-vn"])
    integrated = re.findall(r"I:\s+(-?[\d.]+) LUFS", log)
    peak = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", log)
    return {
        "integrated_lufs": float(integrated[-1]) if integrated else None,
        "true_peak_dbfs": float(peak[-1]) if peak else None,
    }


if __name__ == "__main__":
    import json
    import sys

    path = sys.argv[1]
    report = {
        "black_segments": detect_black(path),
        "silence_segments": detect_silence(path),
        "loudness": measure_loudness(path),
    }
    print(json.dumps(report, indent=2))