import json
import subprocess

import pytest

from app import llm
from app.llm import LLMError


@pytest.fixture
def fake_claude(monkeypatch):
    monkeypatch.setenv("CLAUDE_CLI", "claude")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "should-not-leak")
    seen = {}

    def run(command, **kwargs):
        seen["command"], seen["kwargs"] = command, kwargs
        seen["system"] = open(command[command.index("--system-prompt-file") + 1], encoding="utf-8").read()
        return subprocess.CompletedProcess(command, seen.get("code", 0), seen.get("stdout", ""), "")

    monkeypatch.setattr("app.llm.subprocess.run", run)
    return seen


def test_claude_code_is_the_default_backend(fake_claude):
    fake_claude["stdout"] = json.dumps({"type": "result", "is_error": False, "result": '{"ok": true}'})
    assert llm.default_complete("SYS", "USER") == '{"ok": true}'
    command, kwargs = fake_claude["command"], fake_claude["kwargs"]
    assert command[:2] == ["claude", "-p"]
    assert command[command.index("--model") + 1] == "claude-sonnet-5-5"
    assert command[command.index("--tools") + 1] == ""
    assert fake_claude["system"] == "SYS"
    assert kwargs["input"] == "USER"
    assert "ANTHROPIC_API_KEY" not in kwargs["env"]


def test_claude_code_model_is_configurable(fake_claude, monkeypatch):
    monkeypatch.setenv("CLAUDE_MODEL", "claude-opus-5-5")
    fake_claude["stdout"] = json.dumps({"is_error": False, "result": "x"})
    llm.claude_code_complete("S", "U")
    assert fake_claude["command"][fake_claude["command"].index("--model") + 1] == "claude-opus-5-5"


def test_claude_code_login_error_explains_how_to_sign_in(fake_claude):
    fake_claude["code"] = 1
    fake_claude["stdout"] = json.dumps({"is_error": True, "result": "Not logged in · Please run /login"})
    with pytest.raises(LLMError, match="claude auth login"):
        llm.claude_code_complete("S", "U")


def test_claude_code_non_json_output_is_an_error(fake_claude):
    fake_claude["code"] = 2
    fake_claude["stdout"] = "boom"
    with pytest.raises(LLMError, match="exit 2"):
        llm.claude_code_complete("S", "U")


def test_bedrock_backend_still_selectable(monkeypatch):
    monkeypatch.setenv("LLM_BACKEND", "bedrock")
    monkeypatch.setattr(llm, "bedrock_complete", lambda s, u: "from bedrock")
    assert llm.default_complete("S", "U") == "from bedrock"
