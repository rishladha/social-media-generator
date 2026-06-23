from __future__ import annotations

import json
import logging
import subprocess
import tempfile
from pathlib import Path

logger = logging.getLogger(__name__)

PROMPTS_DIR = Path(__file__).parent / "prompts"


def run_claude(system_prompt: str, user_message: str, max_tokens: int = 4096) -> str:
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        f.write(user_message)
        input_file = f.name

    try:
        cmd = [
            "claude",
            "--print",
            "--system-prompt", system_prompt,
            "--max-tokens", str(max_tokens),
            "--input-file", input_file,
        ]

        logger.info("Running Claude CLI (message length: %d chars)", len(user_message))
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=120,
        )

        if result.returncode != 0:
            logger.error("Claude CLI error: %s", result.stderr)
            raise RuntimeError(f"Claude CLI failed: {result.stderr}")

        return result.stdout.strip()

    finally:
        Path(input_file).unlink(missing_ok=True)


def run_claude_json(system_prompt: str, user_message: str, max_tokens: int = 4096) -> dict:
    raw = run_claude(system_prompt, user_message, max_tokens)

    if "```json" in raw:
        raw = raw.split("```json")[1].split("```")[0].strip()
    elif "```" in raw:
        raw = raw.split("```")[1].split("```")[0].strip()

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        start = raw.find("{")
        end = raw.rfind("}") + 1
        if start >= 0 and end > start:
            return json.loads(raw[start:end])
        logger.error("Failed to parse Claude response as JSON: %s...", raw[:200])
        raise


def load_prompt(name: str) -> str:
    path = PROMPTS_DIR / f"{name}.md"
    return path.read_text()
