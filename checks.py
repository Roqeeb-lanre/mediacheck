import json
import sys

from probe import probe, summarize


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


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python checks.py <media file> <spec.json>")
        sys.exit(1)

    media_path, spec_path = sys.argv[1], sys.argv[2]

    with open(spec_path) as f:
        spec = json.load(f)

    results = run_checks(summarize(probe(media_path)), spec)

    for r in results:
        status = "PASS" if r["passed"] else "FAIL"
        print(f"{status}  {r['check']}: expected {r['expected']}, got {r['actual']}")

    failed = sum(1 for r in results if not r["passed"])
    print(f"\n{len(results) - failed}/{len(results)} checks passed")
    sys.exit(1 if failed else 0)