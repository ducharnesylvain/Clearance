"""The Ollama adapter against a stand-in server on localhost: no real model needed."""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from clearance.models import ModelSpec, OllamaModel

ANSWER = {"verdict": "clear", "summary": "ok", "conditions": [], "required_actions": [], "risks": [],
          "open_questions": [], "citations": [], "confidence": 0.9, "escalation_reason": None}


@pytest.fixture
def server():
    seen: list[dict] = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, body: dict):
            data = json.dumps(body).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            self._send({"models": [{"name": "tiny:1b", "digest": "abc123"}]})

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.append(body)
            tokens = 9000 if "LONG" in body["messages"][1]["content"] else 120
            self._send({"message": {"content": json.dumps(ANSWER)}, "prompt_eval_count": tokens, "eval_count": 40})

    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_port}", seen
    httpd.shutdown()


def spec(model_id="tiny:1b"):
    return ModelSpec("t", "ollama", model_id, max_tokens=500, temperature=0.0, context_tokens=4096)


def test_sends_schema_and_context_and_records_digest(server):
    host, seen = server
    model = OllamaModel(spec(), host=host)
    out = model.complete("system", "user")
    assert json.loads(out.text)["verdict"] == "clear"
    assert (out.input_tokens, out.output_tokens) == (120, 40)
    assert model.digest == "abc123"
    sent = seen[0]
    assert sent["format"]["title"] == "Decision" and sent["stream"] is False
    assert sent["options"] == {"num_ctx": 4096, "num_predict": 500, "temperature": 0.0, "seed": 0}


def test_missing_model_says_how_to_pull_it(server):
    with pytest.raises(RuntimeError, match="ollama pull other:7b"):
        OllamaModel(spec("other:7b"), host=server[0])


def test_refuses_a_prompt_that_did_not_fit(server):
    with pytest.raises(RuntimeError, match="context_tokens"):
        OllamaModel(spec(), host=server[0]).complete("system", "LONG")


def test_unreachable_server_explains_what_to_do():
    with pytest.raises(RuntimeError, match="ollama.com"):
        OllamaModel(spec(), host="http://127.0.0.1:9")


def test_full_run_with_a_local_model_and_replay_page(server, tmp_path):
    """Runner + Ollama adapter + replay, end to end, against the stand-in server."""
    import os
    from pathlib import Path

    from evals import replay
    from evals import run as eval_run

    root = Path(__file__).resolve().parent.parent
    models = tmp_path / "models.yaml"
    models.write_text("models:\n  tiny:\n    provider: ollama\n    model_id: tiny:1b\n    context_tokens: 4096\n"
                      "    max_tokens: 500\n    price_in_per_mtok: 0.0\n    price_out_per_mtok: 0.0\n")
    os.environ["OLLAMA_HOST"] = server[0]
    try:
        code = eval_run.main(["--pack", str(root / "domains" / "commercial-policy"), "--split", "dev", "--arch", "0", "B",
                              "--models", "tiny", "--models-file", str(models), "--limit", "3", "--out", str(tmp_path / "runs")])
    finally:
        del os.environ["OLLAMA_HOST"]
    assert code == 0
    run_dir = next((tmp_path / "runs").iterdir())
    summary = json.loads((run_dir / "summary.json").read_text())
    assert [(c["arch"], c["model"], c["model_digest"]) for c in summary["configs"]] == [
        ("0", "rules", None), ("B", "tiny", "abc123")]
    page = replay.build(run_dir, root / "domains" / "commercial-policy")
    assert "Recorded run, not live" in page and '"tiny:1b"' in page and "__DATA__" not in page
