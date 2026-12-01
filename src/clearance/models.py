"""Thin adapters over local and vendor models, plus a fake model for tests.

Models are configured in evals/models.yaml.
- Local models run through Ollama (https://ollama.com) on this machine: no key, no cost, no data leaves it.
  The server address comes from OLLAMA_HOST (default http://localhost:11434).
- Vendor models need an API key in an environment variable: ANTHROPIC_API_KEY, OPENAI_API_KEY, GOOGLE_API_KEY.
  Their SDKs are imported lazily so the package and its tests run without them.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Protocol

import yaml


@dataclass
class Completion:
    text: str
    input_tokens: int
    output_tokens: int
    latency_s: float


class Model(Protocol):
    name: str
    model_id: str

    def complete(self, system: str, user: str) -> Completion: ...


@dataclass
class ModelSpec:
    name: str
    provider: str
    model_id: str | None
    max_tokens: int = 2000
    temperature: float | None = 0.0
    price_in_per_mtok: float | None = None
    price_out_per_mtok: float | None = None
    context_tokens: int | None = None  # local models only: context window to request
    recording: str | None = None  # recorded models only: JSONL of answers captured outside the API

    def cost(self, input_tokens: int, output_tokens: int) -> float | None:
        if self.price_in_per_mtok is None or self.price_out_per_mtok is None:
            return None
        return (input_tokens * self.price_in_per_mtok + output_tokens * self.price_out_per_mtok) / 1_000_000


def load_specs(path: str | Path = "evals/models.yaml") -> dict[str, ModelSpec]:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return {name: ModelSpec(name=name, **cfg) for name, cfg in data["models"].items()}


def _require_key(var: str) -> str:
    key = os.environ.get(var)
    if not key:
        raise RuntimeError(f"{var} is not set. Add it as an environment variable or a GitHub secret.")
    return key


class AnthropicModel:
    def __init__(self, spec: ModelSpec):
        import anthropic

        self.name, self.model_id, self.spec = spec.name, spec.model_id, spec
        self.client = anthropic.Anthropic(api_key=_require_key("ANTHROPIC_API_KEY"))

    def complete(self, system: str, user: str) -> Completion:
        kwargs = {"model": self.model_id, "max_tokens": self.spec.max_tokens, "system": system,
                  "messages": [{"role": "user", "content": user}]}
        if self.spec.temperature is not None:
            kwargs["temperature"] = self.spec.temperature
        t0 = time.perf_counter()
        resp = self.client.messages.create(**kwargs)
        text = "".join(block.text for block in resp.content if getattr(block, "type", "") == "text")
        return Completion(text, resp.usage.input_tokens, resp.usage.output_tokens, time.perf_counter() - t0)


class OpenAIModel:
    def __init__(self, spec: ModelSpec):
        import openai

        self.name, self.model_id, self.spec = spec.name, spec.model_id, spec
        self.client = openai.OpenAI(api_key=_require_key("OPENAI_API_KEY"))

    def complete(self, system: str, user: str) -> Completion:
        kwargs = {"model": self.model_id, "response_format": {"type": "json_object"},
                  "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        if self.spec.temperature is not None:
            kwargs["temperature"] = self.spec.temperature
        t0 = time.perf_counter()
        resp = self.client.chat.completions.create(**kwargs)
        usage = resp.usage
        return Completion(resp.choices[0].message.content or "", usage.prompt_tokens,
                          usage.completion_tokens, time.perf_counter() - t0)


class GoogleModel:
    def __init__(self, spec: ModelSpec):
        from google import genai

        self.name, self.model_id, self.spec = spec.name, spec.model_id, spec
        self.client = genai.Client(api_key=_require_key("GOOGLE_API_KEY"))

    def complete(self, system: str, user: str) -> Completion:
        from google.genai import types

        config = types.GenerateContentConfig(system_instruction=system, response_mime_type="application/json",
                                             max_output_tokens=self.spec.max_tokens)
        if self.spec.temperature is not None:
            config.temperature = self.spec.temperature
        t0 = time.perf_counter()
        resp = self.client.models.generate_content(model=self.model_id, contents=user, config=config)
        meta = resp.usage_metadata
        return Completion(resp.text or "", meta.prompt_token_count or 0, meta.candidates_token_count or 0,
                          time.perf_counter() - t0)


class OllamaModel:
    """A model served by a local Ollama server. The answer is constrained to the decision schema."""

    def __init__(self, spec: ModelSpec, host: str | None = None):
        from .schema import Decision

        self.name, self.model_id, self.spec = spec.name, spec.model_id, spec
        self.host = (host or os.environ.get("OLLAMA_HOST") or "http://localhost:11434").rstrip("/")
        if not self.host.startswith("http"):
            self.host = "http://" + self.host
        self.schema = Decision.model_json_schema()
        tags = self._call("GET", "/api/tags")
        found = [m for m in tags.get("models", []) if m.get("name") in (self.model_id, f"{self.model_id}:latest")]
        if not found:
            raise RuntimeError(f"Ollama has no model '{self.model_id}'. Run: ollama pull {self.model_id}")
        self.digest = found[0].get("digest", "")  # exact weights used, recorded with every run

    def _call(self, method: str, path: str, body: dict | None = None, timeout: float = 600) -> dict:
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(self.host + path, data=data, method=method,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read())
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Cannot reach Ollama at {self.host} ({exc.reason}). "
                               "Install it from https://ollama.com and make sure it is running.") from exc

    def complete(self, system: str, user: str) -> Completion:
        options = {"num_ctx": self.spec.context_tokens or 10240, "num_predict": self.spec.max_tokens}
        if self.spec.temperature is not None:
            options["temperature"] = self.spec.temperature
            options["seed"] = 0
        body = {"model": self.model_id, "stream": False, "think": False, "format": self.schema, "options": options,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        t0 = time.perf_counter()
        resp = self._call("POST", "/api/chat", body)
        if resp.get("prompt_eval_count", 0) + options["num_predict"] > options["num_ctx"]:
            # Ollama silently drops the start of a prompt that does not fit: refuse rather than score a cut prompt.
            raise RuntimeError(f"Prompt of {resp.get('prompt_eval_count')} tokens leaves no room for the answer in "
                               f"{options['num_ctx']} tokens. Raise context_tokens in evals/models.yaml.")
        return Completion(resp.get("message", {}).get("content", ""), resp.get("prompt_eval_count", 0),
                          resp.get("eval_count", 0), time.perf_counter() - t0)


class RecordedModel:
    """Replays answers captured outside this harness (for example Claude used as an assistant, as an employee would).

    The recording is a JSONL file of {"arch", "request", "text"}. Answers are matched to the prompt the engine
    builds, so they are scored exactly like live answers. Tokens and latency were not measured and read as 0.
    """

    def __init__(self, spec: ModelSpec):
        self.name, self.model_id, self.spec = spec.name, spec.model_id, spec
        rows = [json.loads(line) for line in Path(spec.recording).read_text(encoding="utf-8").splitlines() if line.strip()]
        self.answers = {(r["arch"], r["request"]): r["text"] for r in rows}

    def complete(self, system: str, user: str) -> Completion:
        arch = "B" if "<document " in user else "A"
        request = next(line[len("Request: "):] for line in user.splitlines() if line.startswith("Request: "))
        if (arch, request) not in self.answers:
            raise RuntimeError(f"{self.spec.recording} has no {arch} answer for: {request}")
        return Completion(self.answers[(arch, request)], 0, 0, 0.0)


class FakeModel:
    """Deterministic stand-in for tests and offline dry runs."""

    def __init__(self, responder: Callable[[str, str], str], name: str = "fake"):
        self.name = self.model_id = name
        self.responder = responder

    def complete(self, system: str, user: str) -> Completion:
        text = self.responder(system, user)
        return Completion(text, len(system + user) // 4, len(text) // 4, 0.0)


PROVIDERS = {"recorded": RecordedModel, "ollama": OllamaModel, "anthropic": AnthropicModel, "openai": OpenAIModel, "google": GoogleModel}


def build_model(spec: ModelSpec) -> Model:
    if not spec.model_id:
        raise RuntimeError(f"Model '{spec.name}' has no model_id yet. Pin it in evals/models.yaml before running.")
    return PROVIDERS[spec.provider](spec)
