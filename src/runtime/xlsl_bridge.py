from __future__ import annotations

import hashlib
import hmac
import json
import re
from pathlib import Path
from typing import Any

from src.runtime.engine import SessionRuntime

_FORMULA_RE = re.compile(
    r'^=SHA256_VERIFY\("([a-f0-9]{64})",\s*SEED\((\d+)\),\s*SEQ\((\d+)\)\)$'
)


def compute_cell_digest(content_hash: str, seed: int, seq: int) -> str:
    if not re.fullmatch(r"[a-f0-9]{64}", content_hash):
        raise ValueError(f"Invalid SHA-256 digest: {content_hash}")
    if seed < 0 or seq < 0:
        raise ValueError("seed and seq must be non-negative integers")
    message = f"{seed}:{seq}:{content_hash}".encode("utf-8")
    return hashlib.sha256(message).hexdigest()


def evaluate_xlsl_formula(formula: str, expected_content_hash: str, expected_seed: int, expected_seq: int) -> str:
    match = _FORMULA_RE.fullmatch(formula.strip())
    if match is None:
        raise ValueError(f"Malformed or unsupported .xlsl formula: {formula}")

    formula_hash, seed_str, seq_str = match.groups()
    formula_seed = int(seed_str)
    formula_seq = int(seq_str)

    if not hmac.compare_digest(formula_hash, expected_content_hash):
        raise ValueError("Formula content_hash does not match cell content_hash")
    if formula_seed != expected_seed:
        raise ValueError("Formula SEED does not match workbook seed")
    if formula_seq != expected_seq:
        raise ValueError("Formula SEQ does not match cell seq")

    return compute_cell_digest(formula_hash, formula_seed, formula_seq)


def verify_xlsl_workbook(workbook: dict[str, Any]) -> list[str]:
    workbook_seed = workbook["seed"]
    if not isinstance(workbook_seed, int) or isinstance(workbook_seed, bool) or workbook_seed < 0:
        raise ValueError("Workbook seed must be a non-negative integer")

    sheets = workbook["sheets"]
    meta = sheets["meta"]
    cells = sheets["trace_cells"]
    if not isinstance(cells, list):
        raise ValueError("trace_cells must be a list")

    expected_turn_count = meta["turn_count"]
    if expected_turn_count != len(cells):
        raise ValueError(f"meta.turn_count ({expected_turn_count}) != len(trace_cells) ({len(cells)})")

    digests: list[str] = []
    for expected_seq, cell_obj in enumerate(cells):
        seq = cell_obj["seq"]
        if seq != expected_seq:
            raise ValueError(f"Out-of-order trace cell seq: expected {expected_seq}, got {seq}")
        digest = evaluate_xlsl_formula(
            formula=cell_obj["formula"],
            expected_content_hash=cell_obj["content_hash"],
            expected_seed=workbook_seed,
            expected_seq=seq,
        )
        digests.append(digest)
    return digests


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
        assert isinstance(seq, int) and isinstance(content_hash, str)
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

    workbook: dict[str, Any] = {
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
    verify_xlsl_workbook(workbook)
    return workbook


def write_xlsl_artifact(runtime: SessionRuntime, target: Path) -> dict[str, Any]:
    workbook = build_xlsl_workbook(runtime)
    target.write_text(json.dumps(workbook, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return workbook
