from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

Mode = Literal["offline_local", "hybrid_verified"]


@dataclass(frozen=True)
class ModelManifest:
    artifact_sha256: str
    quantization: Literal["fp16", "q8_0", "q4_k_m"]
    protocol: str = "Lmlm-protocol/1.0"


@dataclass
class SessionRuntime:
    session_id: str
    seed: int
    manifest: ModelManifest
    mode: Mode = "offline_local"
    _trace: list[dict[str, object]] = field(default_factory=list)

    def append_turn(self, role: Literal["system", "user", "assistant", "tool"], payload: str) -> dict[str, object]:
        if self.mode == "offline_local" and payload.startswith("http"):
            raise RuntimeError("Network URI blocked in offline_local execution mode")
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        entry: dict[str, object] = {
            "seq": len(self._trace),
            "role": role,
            "content_hash": digest,
        }
        self._trace.append(entry)
        return entry

    def export_state(self) -> dict[str, object]:
        return {
            "schema_version": "1.0.0",
            "session_id": self.session_id,
            "mode": self.mode,
            "seed": self.seed,
            "model_manifest": {
                "protocol": self.manifest.protocol,
                "artifact_sha256": self.manifest.artifact_sha256,
                "quantization": self.manifest.quantization,
            },
            "trace": list(self._trace),
        }

    def write_xlog(self, target: Path) -> None:
        state = self.export_state()
        target.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
