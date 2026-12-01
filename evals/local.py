"""Run the whole evaluation on your own machine, with a free local model. One command.

    python -m evals.local                         # rules baseline + local-qwen, architectures A and B, dev split
    python -m evals.local --models local-qwen local-llama
    python -m evals.local --baseline-only         # no model at all: works anywhere, in a few seconds
    python -m evals.local --publish               # also refresh README results, docs/results/ and docs/index.html

What it does:
1. Checks that Ollama is running (https://ollama.com) and downloads the model once if it is missing.
2. Runs the rules baseline (architecture 0) and the model without documents (A) and with all documents (B).
3. Writes the report and a replay page you can open in any browser.

Nothing leaves your machine. The holdout split stays protected: use evals.run with --confirm-holdout.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

from clearance.models import load_specs

from . import replay, report
from . import run as eval_run

PACK = "domains/commercial-policy"


def ollama_host() -> str:
    host = (os.environ.get("OLLAMA_HOST") or "http://localhost:11434").rstrip("/")
    return host if host.startswith("http") else "http://" + host


def ollama(path: str, body: dict | None = None, timeout: float | None = 10) -> dict:
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(ollama_host() + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read())


def ensure_model(model_id: str) -> None:
    names = {m["name"] for m in ollama("/api/tags").get("models", [])}
    if model_id in names or f"{model_id}:latest" in names:
        return
    print(f"Downloading {model_id} once (a few GB, this can take several minutes)...", flush=True)
    status = ollama("/api/pull", {"model": model_id, "stream": False}, timeout=None)
    if status.get("status") != "success":
        raise RuntimeError(f"Ollama could not download {model_id}: {status}")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--models", nargs="+", default=["local-qwen"])
    p.add_argument("--baseline-only", action="store_true")
    p.add_argument("--limit", type=int, default=None, help="only the first N cases (quick check)")
    p.add_argument("--publish", action="store_true", help="refresh README, docs/results/ and docs/index.html")
    args = p.parse_args(argv)

    arch = ["0"]
    if not args.baseline_only:
        specs = load_specs()
        for name in args.models:
            if specs[name].provider != "ollama":
                print(f"{name} is not a local model; use python -m evals.run for vendor models.", file=sys.stderr)
                return 2
        try:
            for name in args.models:
                ensure_model(specs[name].model_id)
        except (urllib.error.URLError, OSError) as exc:
            print(f"Ollama is not reachable at {ollama_host()} ({exc}).\n"
                  "Install it from https://ollama.com, start it, then run this command again.\n"
                  "To run without a model: python -m evals.local --baseline-only", file=sys.stderr)
            return 1
        arch += ["A", "B"]

    before = set(Path("runs").glob("*")) if Path("runs").exists() else set()
    run_args = ["--pack", PACK, "--split", "dev", "--arch", *arch, "--models", *args.models]
    if args.limit:
        run_args += ["--limit", str(args.limit)]
    if code := eval_run.main(run_args):
        return code
    run_dir = max(set(Path("runs").glob("*")) - before, key=lambda d: d.name)
    page = run_dir / "replay.html"
    page.write_text(replay.build(run_dir), encoding="utf-8")
    print(f"\nReport:      {run_dir / 'summary.md'}\nReplay page: {page.resolve().as_uri()}")

    if args.publish:
        if args.limit:
            print("Not publishing a partial run (--limit).", file=sys.stderr)
            return 2
        if code := report.main([str(run_dir)]):
            return code
        Path("docs/index.html").write_text(page.read_text(encoding="utf-8"), encoding="utf-8")
        print("Published docs/index.html (served by GitHub Pages once enabled on the docs/ folder).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
