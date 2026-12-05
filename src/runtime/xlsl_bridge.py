from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.runtime.engine import SessionRuntime


def build_xlsl_workbook(runtime: SessionRuntime) -> dict[str, Any]:
    state = runtime.export_state()
    manifest = state["model_manifest"]
    assert isinstance(manifest, dict)
    raw_trace = state["trace"]
    assert isinstance(raw_trace, list)

    trace_cells: list[dict[str, Any]] = []
    for idx, entry in enumerate(raw_trace):
        assert isinstance(entry, dict)
        seq = entry["seq"]
        role = entry["role"]
        content_hash = entry["content_hash"]
        row_num = idx + 2
        trace_cells.append(
            {
                "cell": f"A{row_num}",
                "seq": seq,
                "role": role,
                "content_hash": content_hash,
                "formula": f'=SHA256_VERIFY("{content_hash}", SEED({runtime.seed}), SEQ({seq}))',
            }
        )

    return {
        "format": "xlsl_bridge_v1",
        "xlsl_version": "1.0.0",
        "session_id": runtime.session_id,
        "seed": runtime.seed,
        "sheets": {
            "meta": {
                "mode": runtime.mode,
                "protocol": manifest["protocol"],
                "artifact_sha256": manifest["artifact_sha256"],
                "quantization": manifest["quantization"],
                "turn_count": len(trace_cells),
            },
            "trace_cells": trace_cells,
        },
    }


def write_xlsl_artifact(runtime: SessionRuntime, target: Path) -> dict[str, Any]:
    workbook = build_xlsl_workbook(runtime)
    target.write_text(json.dumps(workbook, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return workbook
