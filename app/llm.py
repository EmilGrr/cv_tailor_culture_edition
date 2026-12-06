import json
import os
import subprocess
import tempfile
from collections.abc import Callable
from pathlib import Path

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError, NoCredentialsError
from pydantic import TypeAdapter, ValidationError

from . import prompts
from .config import claude_cli, fake_llm_enabled, get_settings, has_aws_credentials, llm_backend
from .models import CV, REGENERABLE_SECTIONS, Analysis

# Starts the claude process. Tests replace this name, not subprocess.run, so other code can still run processes.
_run_claude = subprocess.run

# A completion function takes (system prompt, user message) and returns the model's text.
Complete = Callable[[str, str], str]


class LLMError(RuntimeError):
    pass


def default_complete(system: str, user: str) -> str:
    """Send one prompt to the configured backend and return the model's text."""
    if fake_llm_enabled():
        from . import fake_llm

        return fake_llm.complete(system, user)
    if llm_backend() == "bedrock":
        return bedrock_complete(system, user)
    return claude_code_complete(system, user)


def _claude_env() -> dict[str, str]:
    # Drop variables that would bill an API key instead of the subscription login,
    # or tie the child process to a Claude Code session the app was started from.
    env = {}
    for key, value in os.environ.items():
        if key in ("ANTHROPIC_API_KEY", "ANTHROPIC_BASE_URL", "CLAUDECODE"):
            continue
        if key.startswith(("CLAUDE_CODE_", "CLAUDE_AGENT_SDK_")):
            continue
        env[key] = value
    return env


def claude_code_complete(system: str, user: str) -> str:
    """One headless Claude Code turn (`claude -p`), billed to the signed-in Claude subscription."""
    cli = claude_cli()
    if not cli:
        raise LLMError("Claude Code (the `claude` command) was not found. Install it, or set CLAUDE_CLI.")
    settings = get_settings()
    # Run in an empty folder with no tools, settings or MCP servers: a plain completion.
    with tempfile.TemporaryDirectory(prefix="cv-claude-") as tmp:
        system_file = Path(tmp) / "system.txt"
        system_file.write_text(system, encoding="utf-8")
        command = [
            cli, "-p",
            "--model", settings.model_id,
            "--system-prompt-file", str(system_file),
            "--tools", "",
            "--output-format", "json",
            "--no-session-persistence",
            "--setting-sources", "",
            "--strict-mcp-config",
        ]
        try:
            proc = _run_claude(
                command,
                input=user,
                capture_output=True,
                text=True,
                encoding="utf-8",
                cwd=tmp,
                env=_claude_env(),
                timeout=600,
            )
        except subprocess.TimeoutExpired as exc:
            raise LLMError("Claude Code did not answer within 10 minutes.") from exc
        except OSError as exc:
            raise LLMError(f"Could not start Claude Code: {exc}") from exc
    try:
        result = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        detail = (proc.stderr or proc.stdout).strip()[:500]
        raise LLMError(f"Claude Code failed (exit {proc.returncode}): {detail}") from exc
    text = result.get("result", "")
    if result.get("is_error") or proc.returncode != 0:
        if "login" in text.lower():
            text += " Run `claude auth login` in a terminal to sign in with your Claude plan."
        raise LLMError(f"Claude Code error: {text}")
    return text


def bedrock_complete(system: str, user: str) -> str:
    if not has_aws_credentials():
        raise LLMError("No AWS credentials found. Add them to the .env file (see .env.example).")
    settings = get_settings()
    client = boto3.client(
        "bedrock-runtime",
        region_name=settings.region,
        config=Config(read_timeout=300, retries={"max_attempts": 3, "mode": "standard"}),
    )
    try:
        response = client.converse(
            modelId=settings.model_id,
            system=[{"text": system}],
            messages=[{"role": "user", "content": [{"text": user}]}],
            inferenceConfig={"maxTokens": 16000},
        )
    except NoCredentialsError as exc:
        raise LLMError("No AWS credentials found. Add them to the .env file.") from exc
    except ClientError as exc:
        error = exc.response.get("Error", {})
        code, message = error.get("Code", "ClientError"), error.get("Message", str(exc))
        raise LLMError(f"Bedrock error ({code}): {message}") from exc
    except BotoCoreError as exc:
        raise LLMError(f"Could not reach Bedrock: {exc}") from exc
    blocks = response["output"]["message"]["content"]
    return "".join(block.get("text", "") for block in blocks)


def extract_json(text: str) -> dict:
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("The response contained no JSON object.")
    return json.loads(text[start : end + 1])


def _ask_for_json(complete: Complete, system: str, user: str, parse: Callable[[dict], object]):
    raw = complete(system, user)
    try:
        return parse(extract_json(raw))
    except (ValueError, ValidationError) as first_error:
        retry_user = (
            f"{user}\n\nYour previous answer could not be parsed ({first_error}). "
            "Return ONLY the corrected JSON object."
        )
        raw_retry = complete(system, retry_user)
        try:
            return parse(extract_json(raw_retry))
        except (ValueError, ValidationError) as second_error:
            raise LLMError(f"The model returned invalid JSON twice: {second_error}\n\n{raw_retry}") from second_error


def _validated_cv(data: dict) -> CV:
    cv = CV.model_validate(data.get("cv", data))
    if not (cv.experience or cv.projects or cv.education):
        raise ValueError("The CV has no experience, projects or education. Write the complete CV.")
    if not cv.summary.strip() or "..." in cv.summary or "…" in cv.summary:
        raise ValueError("The summary is missing or unfinished. Write a complete summary.")
    return cv


def ingest_source(kb_text: str, source_name: str, source_text: str, complete: Complete | None = None) -> list[dict]:
    """Ask the model how to merge one source into the knowledge base. Returns operations for kb.apply_operations."""

    def parse(data: dict) -> list[dict]:
        ops = data.get("operations")
        if not isinstance(ops, list):
            raise ValueError('The JSON object needs an "operations" list.')
        return [op for op in ops if isinstance(op, dict)]

    return _ask_for_json(
        complete or default_complete,
        prompts.INGEST_PROMPT,
        prompts.ingest_user_message(kb_text, source_name, source_text),
        parse,
    )


def analyse_posting(job_text: str, kb_text: str, complete: Complete | None = None) -> Analysis:
    def parse(data: dict) -> Analysis:
        result = Analysis.model_validate(data)
        if not result.requests:
            raise ValueError("No requests found. Split the posting into requests.")
        return result

    return _ask_for_json(
        complete or default_complete, prompts.ANALYSE_PROMPT, prompts.analyse_user_message(job_text, kb_text), parse
    )


def compose_cv(job_text: str, material: str, complete: Complete | None = None) -> CV:
    return _ask_for_json(
        complete or default_complete,
        prompts.COMPOSE_PROMPT,
        prompts.compose_user_message(job_text, material),
        _validated_cv,
    )


def regenerate_section(
    job_text: str,
    corpus: str,
    cv: CV,
    section: str,
    instruction: str,
    complete: Complete | None = None,
):
    if section not in REGENERABLE_SECTIONS:
        raise LLMError(f"Unknown section '{section}'.")
    field_type = CV.model_fields[section].annotation
    adapter = TypeAdapter(field_type)

    def parse(data: dict):
        if section not in data:
            raise ValueError(f'The JSON object is missing the key "{section}".')
        return adapter.validate_python(data[section])

    value = _ask_for_json(
        complete or default_complete,
        prompts.SECTION_SYSTEM_PROMPT,
        prompts.section_user_message(job_text, corpus, cv.model_dump_json(), section, instruction),
        parse,
    )
    return adapter.dump_python(value, mode="json")
