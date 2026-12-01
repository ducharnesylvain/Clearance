"""Build a static replay page from a real eval run: every case, every recorded decision, every source.

Usage:
    python -m evals.replay runs/<run-folder>                      # writes runs/<run-folder>/replay.html
    python -m evals.replay runs/<run-folder> --out docs/index.html

The page is one self-contained HTML file (no server, no dependency). It only shows recorded
decisions: nothing on it is generated at view time, and it says so.
"""

from __future__ import annotations

import html
import json
import sys
from pathlib import Path

from clearance.pack import load_pack

TEMPLATE = Path(__file__).with_name("replay_template.html")


def build(run_dir: Path, pack_root: Path | None = None) -> str:
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    pack = load_pack(pack_root or Path("domains") / summary["pack"])
    cases = {c["id"]: c for c in pack.cases(summary["split"])}
    rows = [json.loads(line) for line in (run_dir / "results.jsonl").read_text(encoding="utf-8").splitlines() if line]
    rows = [r for r in rows if r["repeat"] == 0]  # one decision per case and configuration

    sources: dict[str, dict] = {}
    for r in rows:
        for c in (r["decision"] or {}).get("citations", []):
            doc = pack.doc(c["doc_id"], str(c["version"]))
            key = f"{c['doc_id']}@{c['version']}#{c['section']}"
            sources[key] = ({"title": doc.title, "status": doc.status, "text": doc.clauses.get(str(c["section"]))}
                            if doc else {"title": None, "status": "unknown", "text": None})

    data = {
        "run": summary["run"], "date": summary["date_utc"], "pack": pack.title, "split": summary["split"],
        "labels": summary["label_status"],
        "configs": [{"key": f"{c['arch']}|{c['model']}", "arch": c["arch"], "model": c["model"],
                     "model_id": c["model_id"], "provider": c.get("provider"), "digest": c.get("model_digest"), "metrics": c["metrics"],
                     "latency": c["latency"]} for c in summary["configs"]],
        "cases": [{k: cases[cid].get(k) for k in ("id", "category", "request", "context", "expected_verdict",
                                                   "expected_escalation_reason", "rationale", "must_cite")}
                  for cid in dict.fromkeys(r["case_id"] for r in rows)],
        "decisions": {f"{r['arch']}|{r['model']}|{r['case_id']}": {
            "decision": r["decision"], "error": r["error"], "raw": None if r["decision"] else r["raw"],
            "latency_s": r["latency_s"], "score": r["score"]} for r in rows},
        "sources": sources,
    }
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return (TEMPLATE.read_text(encoding="utf-8")
            .replace("__TITLE__", html.escape(f"Clearance replay: {pack.title}, {summary['split']} split"))
            .replace("__DATA__", payload))


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    run_dir = Path(argv[0])
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else run_dir / "replay.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(run_dir), encoding="utf-8")
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
