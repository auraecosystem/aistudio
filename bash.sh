PYTHONPATH=. python3 -c '
from pathlib import Path
from src.runtime.engine import ModelManifest, SessionRuntime
from src.runtime.xlsl_bridge import write_xlsl_artifact

Path("fixtures").mkdir(exist_ok=True)
rt = SessionRuntime(
    session_id="aura_fixture_01",
    seed=101,
    manifest=ModelManifest(artifact_sha256="0" * 64, quantization="q8_0"),
)
rt.append_turn("system", "local-first-boot")
rt.append_turn("user", "verify-invariant")
rt.append_turn("assistant", "ok")
rt.write_xlog(Path("fixtures/sample.xlog"))
write_xlsl_artifact(rt, Path("fixtures/sample.xlsl.json"))
'
