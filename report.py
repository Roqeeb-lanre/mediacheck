"""Turn mediacheck results into a self-contained HTML report."""
from datetime import datetime
from html import escape


STYLE = """
body { font-family: -apple-system, system-ui, sans-serif; margin: 40px auto; max-width: 900px;
       padding: 0 20px; color: #1f2328; background: #f6f8fa; }
h1 { margin-bottom: 4px; }
.meta { color: #656d76; margin-bottom: 24px; }
.summary { display: flex; gap: 12px; margin-bottom: 24px; }
.stat { background: white; border: 1px solid #d0d7de; border-radius: 8px; padding: 12px 18px; }
.stat b { display: block; font-size: 24px; }
.file { background: white; border: 1px solid #d0d7de; border-radius: 8px; margin-bottom: 20px; overflow: hidden; }
.file h2 { margin: 0; padding: 12px 16px; font-size: 16px; display: flex; justify-content: space-between; }
.file.pass h2 { background: #dafbe1; }
.file.fail h2 { background: #ffebe9; }
table { width: 100%; border-collapse: collapse; font-size: 14px; }
th, td { text-align: left; padding: 8px 16px; border-top: 1px solid #eaeef2; }
th { color: #656d76; font-weight: 600; }
.badge { font-weight: 700; }
.badge.pass { color: #1a7f37; }
.badge.fail { color: #cf222e; }
"""


def _badge(passed):
    return f'<span class="badge {"pass" if passed else "fail"}">{"PASS" if passed else "FAIL"}</span>'


def _file_section(report):
    status = "pass" if report["passed"] else "fail"
    title = escape(report["file"])

    if "error" in report:
        body = f'<p style="padding: 0 16px">{_badge(False)} {escape(report["error"])}</p>'
    else:
        rows = "".join(
            f"<tr><td>{_badge(r['passed'])}</td><td>{escape(str(r['check']))}</td>"
            f"<td>{escape(str(r['expected']))}</td><td>{escape(str(r['actual']))}</td></tr>"
            for r in report["results"]
        )
        body = (
            "<table><tr><th>Status</th><th>Check</th><th>Expected</th><th>Actual</th></tr>"
            f"{rows}</table>"
        )

    passed = sum(1 for r in report["results"] if r["passed"])
    total = len(report["results"])
    return (
        f'<section class="file {status}"><h2><span>{title}</span>'
        f"<span>{_badge(report['passed'])} {passed}/{total}</span></h2>{body}</section>"
    )


def render_html(reports, spec_path=""):
    """Build the full HTML page for a list of file reports."""
    files_passed = sum(1 for r in reports if r["passed"])
    generated = datetime.now().strftime("%Y-%m-%d %H:%M")
    sections = "".join(_file_section(r) for r in reports)

    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>mediacheck report</title><style>{STYLE}</style></head>
<body>
<h1>mediacheck report</h1>
<div class="meta">Generated {generated} &middot; spec: {escape(spec_path)}</div>
<div class="summary">
  <div class="stat"><b>{len(reports)}</b>files checked</div>
  <div class="stat"><b style="color:#1a7f37">{files_passed}</b>passed</div>
  <div class="stat"><b style="color:#cf222e">{len(reports) - files_passed}</b>failed</div>
</div>
{sections}
</body>
</html>
"""
