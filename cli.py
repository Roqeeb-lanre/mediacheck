"""mediacheck: automated quality checks for audio and video files."""
import argparse
import json
import os
import sys

from probe import probe, summarize
from detect import detect_black, detect_silence, measure_loudness
from checks import run_checks, run_content_checks
from report import render_html


def cmd_probe(args):
    """Show the technical details of one file."""
    print(json.dumps(summarize(probe(args.file)), indent=2))
    return 0


def cmd_detect(args):
    """Look inside one file for black frames, silence and loudness."""
    report = {
        "black_segments": detect_black(args.file),
        "silence_segments": detect_silence(args.file),
        "loudness": measure_loudness(args.file),
    }
    print(json.dumps(report, indent=2))
    return 0


def check_file(path, spec):
    """Run every check on one file and return a report for it."""
    if not os.path.exists(path):
        return {"file": path, "passed": False, "error": "file not found", "results": []}

    summary = summarize(probe(path))
    results = run_checks(summary, spec) + run_content_checks(path, summary["duration"], spec)
    return {
        "file": path,
        "passed": all(r["passed"] for r in results),
        "results": results,
    }


def print_report(report):
    """Print one file's results in a readable way."""
    print(f"\n{report['file']}")
    if "error" in report:
        print(f"  ERROR  {report['error']}")
        return
    for r in report["results"]:
        status = "PASS" if r["passed"] else "FAIL"
        print(f"  {status}  {r['check']}: expected {r['expected']}, got {r['actual']}")
    passed = sum(1 for r in report["results"] if r["passed"])
    print(f"  {passed}/{len(report['results'])} checks passed")


def cmd_check(args):
    """Check one or more files against a spec."""
    with open(args.spec) as f:
        spec = json.load(f)

    reports = [check_file(path, spec) for path in args.files]

    if args.json:
        print(json.dumps(reports, indent=2))
    else:
        for report in reports:
            print_report(report)
        failed_files = sum(1 for r in reports if not r["passed"])
        print(f"\n{len(reports) - failed_files}/{len(reports)} files passed")

    if args.output:
        with open(args.output, "w") as f:
            json.dump(reports, f, indent=2)
        print(f"Report saved to {args.output}")

    if args.html:
        with open(args.html, "w") as f:
            f.write(render_html(reports, args.spec))
        print(f"HTML report saved to {args.html}")

    return 0 if all(r["passed"] for r in reports) else 1


def main():
    parser = argparse.ArgumentParser(
        prog="mediacheck",
        description="Automated quality checks for audio and video files.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("probe", help="show a file's technical details")
    p.add_argument("file")
    p.set_defaults(func=cmd_probe)

    d = sub.add_parser("detect", help="find black frames, silence and loudness")
    d.add_argument("file")
    d.set_defaults(func=cmd_detect)

    c = sub.add_parser("check", help="check files against a spec")
    c.add_argument("files", nargs="+", help="one or more media files")
    c.add_argument("--spec", required=True, help="path to a spec JSON file")
    c.add_argument("--json", action="store_true", help="print results as JSON")
    c.add_argument("-o", "--output", help="save the results to a JSON file")
    c.add_argument("--html", help="save an HTML report to this file")
    c.set_defaults(func=cmd_check)

    args = parser.parse_args()
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
