"""LLM backends. The pipeline talks to `LLMBackend`, never to a vendor SDK directly.

- `ClaudeCodeBackend` (default): runs the local Claude Code CLI in print mode
  (`claude -p`). It uses the Claude login on this computer, so on a Pro plan
  there is no per-token bill; usage counts against the plan's limits.
  Output fields confirmed by running Claude Code 2.1.346:
  `is_error`, `result`, `structured_output` (with --json-schema), `usage`, `total_cost_usd`.
- `AnthropicAPIBackend`: Messages API with an API key (pay per token).
"""

import json
import os
import shutil
import subprocess
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol, TypeVar

from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


class LLMError(RuntimeError):
    pass


@dataclass
class Usage:
    provider: str  # "claude_code" | "anthropic"
    model: str
    input_tokens: int
    output_tokens: int
    usd: float  # for claude_code on a subscription: API-equivalent value, not a charge


class LLMBackend(Protocol):
    def structured(self, *, system: str, prompt: str, schema: type[T], model: str
                   ) -> tuple[T, Usage]: ...

    def text(self, *, system: str, prompt: str, model: str) -> tuple[str, Usage]: ...


# --------------------------------------------------------------------------- Claude Code

Runner = Callable[[list[str], str, float], tuple[int, str, str]]


def _subprocess_runner(cmd: list[str], stdin: str, timeout: float) -> tuple[int, str, str]:
    # Neutral cwd: the repo's CLAUDE.md and project settings must not leak into prompts.
    with tempfile.TemporaryDirectory(prefix="bizeng-") as cwd:
        p = subprocess.run(cmd, input=stdin, capture_output=True, text=True,
                           encoding="utf-8", timeout=timeout, cwd=cwd)
    return p.returncode, p.stdout, p.stderr


class ClaudeCodeBackend:
    def __init__(self, cli: str = "claude", runner: Runner | None = None, timeout: float = 240):
        self.cli = cli
        self.runner = runner or _subprocess_runner
        self.timeout = timeout

    def _base_cmd(self, model: str, system: str) -> list[str]:
        exe = shutil.which(self.cli) or self.cli
        return [
            exe, "-p", "--output-format", "json", "--model", model,
            "--no-session-persistence", "--tools", "", "--strict-mcp-config",
            "--setting-sources", "", "--system-prompt", system,
        ]

    def _run(self, cmd: list[str], prompt: str, model: str) -> tuple[dict, Usage]:
        try:
            code, out, err = self.runner(cmd, prompt, self.timeout)
        except FileNotFoundError as e:
            raise LLMError(
                f"Claude Code CLI not found ({self.cli}). Install it and log in."
            ) from e
        except subprocess.TimeoutExpired as e:
            raise LLMError("Claude Code timed out") from e
        try:
            data = json.loads(out)
        except json.JSONDecodeError as e:
            msg = f"Claude Code returned no JSON (exit {code}): {err.strip()[:300]}"
            raise LLMError(msg) from e
        if data.get("is_error") or code != 0:
            raise LLMError(f"Claude Code error: {str(data.get('result', err))[:300]}")
        u = data.get("usage") or {}
        usage = Usage(
            provider="claude_code", model=model,
            input_tokens=int(u.get("input_tokens", 0)) + int(u.get("cache_read_input_tokens", 0))
            + int(u.get("cache_creation_input_tokens", 0)),
            output_tokens=int(u.get("output_tokens", 0)),
            usd=float(data.get("total_cost_usd") or 0.0),
        )
        return data, usage

    def structured(self, *, system: str, prompt: str, schema: type[T], model: str
                   ) -> tuple[T, Usage]:
        cmd = self._base_cmd(model, system) + [
            "--json-schema", json.dumps(schema.model_json_schema()),
        ]
        data, usage = self._run(cmd, prompt, model)
        payload = data.get("structured_output")
        if payload is None:  # fall back to the text result
            payload = _loads_lenient(str(data.get("result", "")))
        try:
            return schema.model_validate(payload), usage
        except ValidationError as e:
            raise LLMError(
                f"Output did not match {schema.__name__}: {e.error_count()} errors"
            ) from e

    def text(self, *, system: str, prompt: str, model: str) -> tuple[str, Usage]:
        data, usage = self._run(self._base_cmd(model, system), prompt, model)
        return str(data.get("result", "")).strip(), usage


def _loads_lenient(s: str) -> object:
    s = s.strip()
    if s.startswith("```"):
        s = s.split("\n", 1)[1].rsplit("```", 1)[0]
    try:
        return json.loads(s)
    except json.JSONDecodeError as e:
        raise LLMError("Model output is not valid JSON") from e


# --------------------------------------------------------------------------- Anthropic API

FALLBACK_BETA = "server-side-fallback-2026-07-01"


class AnthropicAPIBackend:
    def __init__(self, client=None):
        if client is None:
            import anthropic

            client = anthropic.Anthropic()
        self.client = client

    def _usage(self, response, model: str) -> Usage:
        from bizeng.costs import CLAUDE_PRICES_PER_MTOK, claude_cost_usd

        served = getattr(response, "model", None)
        m = served if served in CLAUDE_PRICES_PER_MTOK else model
        u = response.usage
        usd = claude_cost_usd(m, u.input_tokens, u.output_tokens) if m in CLAUDE_PRICES_PER_MTOK \
            else 0.0
        return Usage("anthropic", m, u.input_tokens, u.output_tokens, usd)

    def _check(self, response) -> None:
        if response.stop_reason == "refusal":
            raise LLMError("Model declined the request")
        if response.stop_reason == "max_tokens":
            raise LLMError("Output was truncated (max_tokens)")

    def structured(self, *, system: str, prompt: str, schema: type[T], model: str
                   ) -> tuple[T, Usage]:
        response = self.client.beta.messages.parse(
            model=model, max_tokens=16000, system=system,
            messages=[{"role": "user", "content": prompt}],
            output_format=schema, betas=[FALLBACK_BETA], fallbacks="default",
        )
        self._check(response)
        if response.parsed_output is None:
            raise LLMError("Model returned no parsable output")
        return response.parsed_output, self._usage(response, model)

    def text(self, *, system: str, prompt: str, model: str) -> tuple[str, Usage]:
        response = self.client.beta.messages.create(
            model=model, max_tokens=2000, system=system,
            messages=[{"role": "user", "content": prompt}],
            betas=[FALLBACK_BETA], fallbacks="default",
        )
        self._check(response)
        text = "".join(b.text for b in response.content if getattr(b, "type", "") == "text")
        return text.strip(), self._usage(response, model)


def make_backend(kind: str) -> LLMBackend:
    if kind == "claude_code":
        return ClaudeCodeBackend(cli=os.environ.get("CLAUDE_CLI", "claude"))
    if kind == "anthropic_api":
        return AnthropicAPIBackend()
    raise ValueError(f"Unknown LLM backend: {kind}")
