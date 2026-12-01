"""Publish an eval run: copy its report to docs/results/, refresh the README results block and chart.

Usage:
    python -m evals.report runs/<run-folder>            # publish and update README.md
    python -m evals.report runs/<run-folder> --check    # print what would change

The README block sits between <!-- results:start --> and <!-- results:end -->.
Only real runs can be published: a run made with the fake model is refused.
"""

from __future__ import annotations

import html
import json
import sys
from pathlib import Path

from .run import labels_text, render_markdown

START, END = "<!-- results:start -->", "<!-- results:end -->"
CHART = Path("assets/results.svg")
ARCH_LABEL = {"0": "rules, no model", "A": "no policies", "B": "with policies"}


def label(c: dict) -> str:
    if c["arch"] == "0":
        return "Rules baseline (no model)"
    name = (c["model_id"] or c["model"]).replace(" (assistant session)", "*")
    if name.startswith("claude-"):  # claude-opus-5-5* -> Claude Opus 5.5*
        family, major, minor = name[len("claude-"):].split("-", 2)
        name = f"Claude {family.title()} {major}.{minor}"
    return f"{name}, {ARCH_LABEL[c['arch']]}"


def chart_svg(summary: dict) -> str:
    """Horizontal bars: right verdicts on every case, with the 95% interval. Plain SVG, no dependency."""
    rows = summary["configs"]
    w, left, top, bar, gap = 760, 300, 54, 22, 14
    h = top + len(rows) * (bar + gap) + 46
    scale = lambda v: left + v * (w - left - 60)  # noqa: E731
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
           'font-family="system-ui, -apple-system, Segoe UI, Roboto, sans-serif" role="img" '
           f'aria-label="Right verdicts per system on the {summary["split"]} split">',
           f'<rect width="{w}" height="{h}" fill="#ffffff"/>',
           f'<text x="20" y="28" font-size="16" font-weight="600" fill="#0F2A44">Right verdicts, '
           f'{summary["cases"]} {summary["split"]} cases (bar) and 95% interval (line)</text>']
    for t in (0, 0.25, 0.5, 0.75, 1):
        x = scale(t)
        out.append(f'<line x1="{x:.0f}" y1="{top - 8}" x2="{x:.0f}" y2="{h - 36}" stroke="#E5E9EE"/>'
                   f'<text x="{x:.0f}" y="{h - 20}" font-size="11" fill="#5B6573" text-anchor="middle">{t:.0%}</text>')
    for i, c in enumerate(rows):
        m = c["metrics"]
        v, (num, den) = m["overall_verdict_accuracy"], m["counts"]["overall_verdict_accuracy"]
        lo, hi = m["ci95"]["overall_verdict_accuracy"]
        y = top + i * (bar + gap)
        color = "#8A96A3" if c["arch"] == "0" else ("#C9D3DD" if c["arch"] == "A" else "#1E9E6A")
        out.append(f'<text x="{left - 10}" y="{y + 15}" font-size="13" fill="#17202B" text-anchor="end">'
                   f'{html.escape(label(c))}</text>'
                   f'<rect x="{left}" y="{y}" width="{scale(v) - left:.0f}" height="{bar}" rx="3" fill="{color}"/>'
                   f'<line x1="{scale(lo):.0f}" y1="{y + bar / 2}" x2="{scale(hi):.0f}" y2="{y + bar / 2}" '
                   'stroke="#0F2A44" stroke-width="2"/>'
                   f'<text x="{scale(hi) + 6:.0f}" y="{y + 15}" font-size="12" fill="#17202B">{num:g}/{den:g}</text>')
    if any(c.get("provider") == "recorded" for c in rows):
        out.append(f'<text x="20" y="{h - 4}" font-size="11" fill="#5B6573">* Claude used as an assistant '
                   '(recorded session, not the API). Overlapping intervals are not a proven difference.</text>')
    return "\n".join(out + ["</svg>"]) + "\n"



def readme_block(summary: dict, report_path: str) -> str:
    table = render_markdown(summary).split("\n", 4)[4]  # drop title and context lines
    table = table.split("\nCitation validity checks")[0].strip().replace("## Where decisions go wrong", "**Where decisions go wrong**")
    date = summary["date_utc"]
    when = f"{date[0:4]}-{date[4:6]}-{date[6:8]}"
    return (
        f"{START}\n"
        f"Latest run: {when}, pack `{summary['pack']}`, split `{summary['split']}`, "
        f"{summary['cases']} cases ({labels_text(summary['label_status'])} labels). "
        f"Full report: [{report_path}]({report_path}).\n\n"
        f"{table}\n"
        f"{END}"
    )


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    run_dir = Path(argv[0])
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    if any(c["model"] == "fake" for c in summary["configs"]):
        print("Refusing to publish a dry run made with the fake model.", file=sys.stderr)
        return 2
    report_path = f"docs/results/{summary['run']}.md"
    block = readme_block(summary, report_path)
    readme = Path("README.md").read_text(encoding="utf-8")
    if START not in readme or END not in readme:
        print("README.md has no results markers.", file=sys.stderr)
        return 1
    before, rest = readme.split(START, 1)
    _, after = rest.split(END, 1)
    if "--check" in argv:
        print(block)
        return 0
    Path("docs/results").mkdir(parents=True, exist_ok=True)
    Path(report_path).write_text((run_dir / "summary.md").read_text(encoding="utf-8"), encoding="utf-8")
    if summary["split"] == "dev":  # the README chart shows the dev split, where every system has run
        CHART.write_text(chart_svg(summary), encoding="utf-8")
    Path("README.md").write_text(before + block + after, encoding="utf-8")
    print(f"Published {report_path} and refreshed README.md. Update the status line and build log by hand.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
