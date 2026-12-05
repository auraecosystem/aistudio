from __future__ import annotations

import concurrent.futures
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import jsonschema

from src.runtime.engine import ModelManifest, SessionRuntime
from src.runtime.xlsl_bridge import (
    build_xlsl_workbook,
    evaluate_xlsl_formula,
    verify_xlsl_workbook,
    write_xlsl_artifact,
)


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
            self.assertEqual([t["seq"] for t in loaded["trace"]], [0, 1])

    def test_concurrent_append_turn_no_race(self) -> None:
        rt = SessionRuntime(session_id="aura_conc_01", seed=17, manifest=self.manifest)
        total_turns = 64

        def _worker(i: int) -> None:
            rt.append_turn("user", f"msg-{i}")

        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(_worker, i) for i in range(total_turns)]
            for fut in futures:
                fut.result()

        state = rt.export_state()
        trace = state["trace"]
        self.assertIsInstance(trace, list)
        assert isinstance(trace, list)
        self.assertEqual(len(trace), total_turns)
        self.assertEqual([item["seq"] for item in trace], list(range(total_turns)))
        self.assertEqual(len({item["seq"] for item in trace}), total_turns)

    def test_offline_boundary_enforced(self) -> None:
        rt = SessionRuntime(session_id="aura_session_02", seed=7, manifest=self.manifest, mode="offline_local")
        with self.assertRaises(RuntimeError):
            rt.append_turn("tool", "https://external.example.invalid/fetch")


class TestXLSLBridge(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest = ModelManifest(artifact_sha256="b" * 64, quantization="q4_k_m")
        self.schema = json.loads(Path("schemas/xlsl_bridge.schema.json").read_text(encoding="utf-8"))

    def test_deterministic_xlsl_export_and_formula_eval(self) -> None:
        rt_a = SessionRuntime(session_id="aura_xlsl_01", seed=99, manifest=self.manifest)
        rt_b = SessionRuntime(session_id="aura_xlsl_01", seed=99, manifest=self.manifest)

        for rt in (rt_a, rt_b):
            rt.append_turn("system", "xlsl-deterministic-init")
            rt.append_turn("assistant", "ready")

        wb_a = build_xlsl_workbook(rt_a)
        wb_b = build_xlsl_workbook(rt_b)
        self.assertEqual(wb_a, wb_b)
        digests = verify_xlsl_workbook(wb_a)
        self.assertEqual(len(digests), 2)

        with TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "session.xlsl.json"
            write_xlsl_artifact(rt_a, out_path)
            loaded = json.loads(out_path.read_text(encoding="utf-8"))
            jsonschema.Draft202012Validator(self.schema).validate(loaded)

    def test_tampered_formula_rejected(self) -> None:
        rt = SessionRuntime(session_id="aura_xlsl_02", seed=55, manifest=self.manifest)
        entry = rt.append_turn("user", "check-hash")
        digest = str(entry["content_hash"])
        valid_formula = f'=SHA256_VERIFY("{digest}", SEED(55), SEQ(0))'
        self.assertEqual(len(evaluate_xlsl_formula(valid_formula, digest, 55, 0)), 64)

        with self.assertRaises(ValueError):
            evaluate_xlsl_formula(valid_formula, digest, 56, 0)
