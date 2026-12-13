import json
from types import SimpleNamespace

import pytest
from pydantic import BaseModel

from bizeng.llm import AnthropicAPIBackend, ClaudeCodeBackend, LLMError


class Name(BaseModel):
    name: str


def _cc_output(**over):
    data = {"type": "result", "subtype": "success", "is_error": False,
            "result": '{"name":"Ana"}', "structured_output": {"name": "Ana"},
            "total_cost_usd": 0.0009,
            "usage": {"input_tokens": 2, "cache_read_input_tokens": 1000,
                      "cache_creation_input_tokens": 100, "output_tokens": 50}}
    data.update(over)
    return json.dumps(data)


class Runner:
    def __init__(self, out, code=0, err=""):
        self.out, self.code, self.err, self.cmd, self.stdin = out, code, err, None, None

    def __call__(self, cmd, stdin, timeout):
        self.cmd, self.stdin = cmd, stdin
        return self.code, self.out, self.err


def test_claude_code_structured_uses_print_mode_without_tools_and_parses():
    r = Runner(_cc_output())
    obj, usage = ClaudeCodeBackend(cli="claude", runner=r).structured(
        system="SYS", prompt="PROMPT", schema=Name, model="haiku")
    assert obj == Name(name="Ana")
    assert usage.provider == "claude_code" and usage.input_tokens == 1102
    assert usage.output_tokens == 50 and usage.usd == pytest.approx(0.0009)
    cmd = r.cmd
    assert cmd[1] == "-p" and cmd[cmd.index("--tools") + 1] == ""
    assert cmd[cmd.index("--model") + 1] == "haiku"
    assert cmd[cmd.index("--system-prompt") + 1] == "SYS"
    assert json.loads(cmd[cmd.index("--json-schema") + 1])["required"] == ["name"]
    assert "--no-session-persistence" in cmd and r.stdin == "PROMPT"


def test_claude_code_falls_back_to_result_text_with_code_fence():
    r = Runner(_cc_output(structured_output=None, result='```json\n{"name": "Bia"}\n```'))
    obj, _ = ClaudeCodeBackend(runner=r).structured(system="", prompt="", schema=Name, model="m")
    assert obj.name == "Bia"


def test_claude_code_schema_mismatch_raises():
    r = Runner(_cc_output(structured_output={"other": 1}))
    with pytest.raises(LLMError):
        ClaudeCodeBackend(runner=r).structured(system="", prompt="", schema=Name, model="m")


def test_claude_code_error_result_raises():
    with pytest.raises(LLMError, match="usage limit"):
        ClaudeCodeBackend(runner=Runner(_cc_output(is_error=True, result="usage limit"))).text(
            system="", prompt="", model="m")


def test_claude_code_non_json_output_raises():
    with pytest.raises(LLMError, match="no JSON"):
        ClaudeCodeBackend(runner=Runner("boom", code=1, err="not logged in")).text(
            system="", prompt="", model="m")


def test_claude_code_text():
    text, _ = ClaudeCodeBackend(runner=Runner(_cc_output(result="  Hi there! "))).text(
        system="", prompt="", model="m")
    assert text == "Hi there!"


def test_cli_missing_raises_llm_error():
    def runner(cmd, stdin, timeout):
        raise FileNotFoundError

    with pytest.raises(LLMError, match="not found"):
        ClaudeCodeBackend(runner=runner).text(system="", prompt="", model="m")


class FakeMessages:
    def __init__(self, stop="end_turn"):
        self.stop, self.calls = stop, []

    def _resp(self, **kw):
        return SimpleNamespace(stop_reason=self.stop, model="claude-sonnet-5-5",
                               usage=SimpleNamespace(input_tokens=2000, output_tokens=1000), **kw)

    def parse(self, **kw):
        self.calls.append(kw)
        return self._resp(parsed_output=Name(name="Ana"))

    def create(self, **kw):
        self.calls.append(kw)
        return self._resp(content=[SimpleNamespace(type="text", text="Hello")])


def _api(stop="end_turn"):
    msgs = FakeMessages(stop)
    return AnthropicAPIBackend(client=SimpleNamespace(beta=SimpleNamespace(messages=msgs))), msgs


def test_api_backend_structured_with_fallback_and_cost():
    backend, msgs = _api()
    obj, usage = backend.structured(system="S", prompt="P", schema=Name,
                                    model="claude-sonnet-5-5")
    assert obj.name == "Ana" and usage.usd == pytest.approx(0.014)
    assert msgs.calls[0]["fallbacks"] == "default" and msgs.calls[0]["output_format"] is Name


@pytest.mark.parametrize("stop", ["refusal", "max_tokens"])
def test_api_backend_bad_stop_raises(stop):
    backend, _ = _api(stop)
    with pytest.raises(LLMError):
        backend.text(system="", prompt="", model="claude-sonnet-5-5")
