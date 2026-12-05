from __future__ import annotations

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import jsonschema

from src.runtime.engine import ModelManifest, SessionRuntime


class TestRuntimeInvariants(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest = ModelManifest(artifact_sha256="a" * 64, quantization="q8_0")
        self.schema = json.loads(Path("schemas/session.schema.json").read_text(encoding="utf-8"))

    def test_deterministic_export_and_schema_compliance(self) -> None:
        rt = SessionRuntime(session_id="aura_session_01", seed=42, manifest=self.manifest)
        rt.append_turn("system", "deterministic-boot")
        rt.append_turn("user", "ping")

        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "run.xlog"
            rt.write_xlog(out)
            loaded = json.loads(out.read_text(encoding="utf-8"))
            jsonschema.Draft202012Validator(self.schema).validate(loaded)
            self.assertEqual(len(loaded["trace"]), 2)
            self.assertEqual(loaded["trace"][0]["seq"], 0)

    def test_offline_boundary_enforced(self) -> None:
        rt = SessionRuntime(session_id="aura_session_02", seed=7, manifest=self.manifest, mode="offline_local")
        with self.assertRaises(RuntimeError):
            rt.append_turn("tool", "https://external.example.invalid/fetch")


if __name__ == "__main__":
    unittest.main()
