# AI Studio — Gemini developer workspace

This repository contains Google AI Studio/Gemini examples, reference documentation, and an LMLM Nexus client entry point.

**Architecture boundary:** LMLM is the independent Large Multimodal Local Model architecture. LMLM Nexus is its orchestration and research layer. Gemini is an optional external provider integration; it is not the LMLM runtime.

## Run the LMLM Nexus Gemini client

Requirements: Python 3.10+ and a Gemini API key with access to the selected model and built-in tools.

```bash
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Set the key in your shell. Do not commit credentials:

```bash
# macOS/Linux
export GEMINI_API_KEY="your-api-key"
# Windows PowerShell: $env:GEMINI_API_KEY = "your-api-key"
```

Run the default prompt or provide your own:

```bash
python lmlm_nexus.py
python lmlm_nexus.py "Review this architecture and identify risks."
```

Optional configuration:

- `GEMINI_MODEL` — defaults to `gemini-4-hydrogen`.
- `GEMINI_THINKING_LEVEL` — `low`, `medium`, `high`, or `xhigh`; defaults to `high`.
- `GEMINI_MAX_OUTPUT_TOKENS` — defaults to `65536` (the single-segment foreground cap for Gemini 4 Hydrogen).
- `--no-tools` — disables built-in code execution, Google Search, and URL context.

The reusable system instruction is maintained in [instructions/lmlm-nexus.md](instructions/lmlm-nexus.md). The original `my-apps/ai_studio_code.py` path remains as a compatibility launcher.

## Tests

The tests validate request construction and local configuration without calling Gemini:

```bash
python -m unittest discover -s tests -v
```

## Repository contents

- `lmlm_nexus.py` — configurable Python Interactions API client.
- `instructions/` — reusable system instructions.
- `my-apps/` — compatibility entry point and AI Studio notes.
- `src/` — AI Studio Build Mode reference material.
- `DOCCUMENTATION.md`, `coding-agents.md`, `custom-agents.md` — existing reference documents (original filenames retained).
- `main.go`, `AgentQuickstart.java` — existing Go and Java examples.

The Go and Java samples are retained unchanged in this initial foundation pass. Their SDK versions and model examples should be normalized in a separate, tested change.
