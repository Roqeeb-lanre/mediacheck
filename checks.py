import json
import sys

from probe import probe, summarize
from detect import detect_black, detect_silence, measure_loudness




def check(name, actual, expected):
    """Compare one value and record the result."""
    return {
        "check": name,
        "expected": expected,
        "actual": actual,
        "passed": actual == expected,
    }


def run_checks(summary, spec):
    results = []

    for section in ("video", "audio"):
        rules = spec.get(section, {})
        stream = summary.get(section)

        if rules and stream is None:
            results.append({"check": f"{section} stream", "expected": "present",
                            "actual": "missing", "passed": False})
            continue

        for key, expected in rules.items():
            results.append(check(f"{section}.{key}", stream.get(key), expected))

    if "max_duration" in spec:
        duration = summary["duration"]
        results.append({
            "check": "duration",
            "expected": f"<= {spec['max_duration']}s",
            "actual": duration,
            "passed": duration <= spec["max_duration"],
        })

    return results

def run_content_checks(path, duration, spec):
    """Checks that look inside the media: black frames, silence, loudness."""
    results = []

    if "max_black_seconds" in spec:
        longest = max((s["duration"] for s in detect_black(path)), default=0.0)
        results.append({
            "check": "longest black segment",
            "expected": f"<= {spec['max_black_seconds']}s",
            "actual": round(longest, 2),
            "passed": longest <= spec["max_black_seconds"],
        })

    if "max_silence_seconds" in spec:
        def length(seg):
            end = seg["end"] if seg["end"] is not None else duration
            return end - seg["start"]

        longest = max((length(s) for s in detect_silence(path)), default=0.0)
        results.append({
            "check": "longest silence",
            "expected": f"<= {spec['max_silence_seconds']}s",
            "actual": round(longest, 2),
            "passed": longest <= spec["max_silence_seconds"],
        })

    loud = spec.get("loudness")
    if loud:
        measured = measure_loudness(path)
        lufs = measured["integrated_lufs"]
        results.append({
            "check": "loudness",
            "expected": f"{loud['target_lufs']} ± {loud['tolerance']} LUFS",
            "actual": lufs,
            "passed": lufs is not None and abs(lufs - loud["target_lufs"]) <= loud["tolerance"],
        })
        if "max_true_peak" in loud:
            peak = measured["true_peak_dbfs"]
            results.append({
                "check": "true peak",
                "expected": f"<= {loud['max_true_peak']} dBFS",
                "actual": peak,
                "passed": peak is not None and peak <= loud["max_true_peak"],
            })

    return results


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python checks.py <media file> <spec.json>")
        sys.exit(1)

    media_path, spec_path = sys.argv[1], sys.argv[2]

    with open(spec_path) as f:
        spec = json.load(f)

        summary = summarize(probe(media_path))
    results = run_checks(summary, spec) + run_content_checks(media_path, summary["duration"], spec)
    for r in results:
        status = "PASS" if r["passed"] else "FAIL"
        print(f"{status}  {r['check']}: expected {r['expected']}, got {r['actual']}")

    failed = sum(1 for r in results if not r["passed"])
    print(f"\n{len(results) - failed}/{len(results)} checks passed")
    sys.exit(1 if failed else 0)