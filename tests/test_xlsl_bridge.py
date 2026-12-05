from __future__ import annotations

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import jsonschema

from src.runtime.engine import ModelManifest, SessionRuntime
from src.runtime.xlsl_bridge import build_xlsl_workbook, write_xlsl_artifact


class TestXLSLBridge(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest = ModelManifest(artifact_sha256="b" * 64, quantization="q4_k_m")
        self.schema = json.loads(Path("schemas/xlsl_bridge.schema.json").read_text(encoding="utf-8"))

    def test_deterministic_xlsl_export_and_schema(self) -> None:
        rt_a = SessionRuntime(session_id="aura_xlsl_01", seed=99, manifest=self.manifest)
        rt_b = SessionRuntime(session_id="aura_xlsl_01", seed=99, manifest=self.manifest)

        for rt in (rt_a, rt_b):
            rt.append_turn("system", "xlsl-deterministic-init")
            rt.append_turn("assistant", "ready")

        self.assertEqual(build_xlsl_workbook(rt_a), build_xlsl_workbook(rt_b))

        with TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "session.xlsl.json"
            workbook = write_xlsl_artifact(rt_a, out_path)
            loaded = json.loads(out_path.read_text(encoding="utf-8"))
            jsonschema.Draft202012Validator(self.schema).validate(loaded)
            self.assertEqual(workbook["sheets"]["meta"]["turn_count"], 2)
            self.assertEqual(workbook["sheets"]["trace_cells"][0]["cell"], "A2")


if __name__ == "__main__":
    unittest.main()
