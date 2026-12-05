"""Run an LMLM Nexus interaction through the Gemini Interactions API.

Configuration is supplied through environment variables:
  GEMINI_API_KEY (required)
  GEMINI_MODEL (default: gemini-4-hydrogen)
  GEMINI_THINKING_LEVEL (default: high)
  GEMINI_MAX_OUTPUT_TOKENS (default: 65536)
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any, Sequence

ROOT = Path(__file__).resolve().parent
DEFAULT_INSTRUCTIONS = ROOT / "instructions" / "lmlm-nexus.md"
DEFAULT_PROMPT = (
    "Explain your capabilities and describe how you can support "
    "LMLM research, architecture, and development."
)
THINKING_LEVELS = ("low", "medium", "high", "xhigh")


def load_system_instruction(path: Path = DEFAULT_INSTRUCTIONS) -> str:
    """Load the versioned system instruction document."""
    try:
        instruction = path.read_text(encoding="utf-8").strip()
    except OSError as exc:
        raise RuntimeError(f"Cannot read system instructions at {path}: {exc}") from exc
    if not instruction:
        raise RuntimeError(f"System instructions are empty: {path}")
    return instruction


def build_request(
    prompt: str,
    *,
    model: str,
    thinking_level: str,
    max_output_tokens: int,
    system_instruction: str,
    enable_tools: bool = True,
) -> dict[str, Any]:
    """Build a validated Interactions API request without making a network call."""
    if not prompt.strip():
        raise ValueError("Prompt must not be empty.")
    if thinking_level not in THINKING_LEVELS:
        raise ValueError(
            f"Unsupported thinking level {thinking_level!r}; "
            f"choose from {', '.join(THINKING_LEVELS)}."
        )
    if max_output_tokens < 1 or max_output_tokens > 65536:
        raise ValueError("max_output_tokens must be between 1 and 65536.")

    request: dict[str, Any] = {
        "model": model,
        "input": prompt.strip(),
        "system_instruction": system_instruction,
        "generation_config": {
            "max_output_tokens": max_output_tokens,
            "thinking_level": thinking_level,
        },
    }
    if enable_tools:
        request["tools"] = [
            {"type": "code_execution"},
            {"type": "google_search"},
            {"type": "url_context"},
        ]
    return request


def run_interaction(
    prompt: str,
    *,
    api_key: str,
    model: str = "gemini-4-hydrogen",
    thinking_level: str = "high",
    max_output_tokens: int = 65536,
    instruction_path: Path = DEFAULT_INSTRUCTIONS,
    enable_tools: bool = True,
) -> Any:
    """Create one interaction. Import the SDK only when execution is requested."""
    if not api_key.strip():
        raise ValueError("GEMINI_API_KEY is required.")
    from google import genai

    request = build_request(
        prompt,
        model=model,
        thinking_level=thinking_level,
        max_output_tokens=max_output_tokens,
        system_instruction=load_system_instruction(instruction_path),
        enable_tools=enable_tools,
    )
    client = genai.Client(api_key=api_key)
    return client.interactions.create(**request)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run LMLM Nexus with Gemini.")
    parser.add_argument("prompt", nargs="?", default=DEFAULT_PROMPT)
    parser.add_argument("--model", default=os.getenv("GEMINI_MODEL", "gemini-4-hydrogen"))
    parser.add_argument(
        "--thinking-level",
        choices=THINKING_LEVELS,
        default=os.getenv("GEMINI_THINKING_LEVEL", "high").lower(),
    )
    parser.add_argument(
        "--max-output-tokens",
        type=int,
        default=int(os.getenv("GEMINI_MAX_OUTPUT_TOKENS", "65536")),
    )
    parser.add_argument(
        "--no-tools",
        action="store_true",
        help="Disable built-in code execution, Google Search, and URL context tools.",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("Error: set GEMINI_API_KEY before running.", file=sys.stderr)
        return 2

    try:
        interaction = run_interaction(
            args.prompt,
            api_key=api_key,
            model=args.model,
            thinking_level=args.thinking_level,
            max_output_tokens=args.max_output_tokens,
            enable_tools=not args.no_tools,
        )
    except (ValueError, RuntimeError) as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # SDK/network/API errors are surfaced without secrets.
        print(f"Gemini interaction failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    output = getattr(interaction, "output_text", None)
    if output:
        print(output)
    else:
        print(
            "The API returned no text output. "
            f"Interaction ID: {getattr(interaction, 'id', 'unavailable')}; "
            f"status: {getattr(interaction, 'status', 'unavailable')}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
