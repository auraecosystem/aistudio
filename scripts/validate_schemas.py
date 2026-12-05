from __future__ import annotations

import json
import sys
from pathlib import Path

try:
    import jsonschema
except ImportError:
    sys.stderr.write("Missing dependency: pip install jsonschema\n")
    sys.exit(2)


def _validate_files(validator: jsonschema.Draft202012Validator, paths: list[Path], label: str) -> int:
    for file_path in paths:
        payload = json.loads(file_path.read_text(encoding="utf-8"))
        validator.validate(payload)
    print(f"OK: {label} verified across {len(paths)} file(s).")
    return len(paths)


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    session_schema_path = root / "schemas" / "session.schema.json"
    xlsl_schema_path = root / "schemas" / "xlsl_bridge.schema.json"

    session_schema = json.loads(session_schema_path.read_text(encoding="utf-8"))
    xlsl_schema = json.loads(xlsl_schema_path.read_text(encoding="utf-8"))

    jsonschema.Draft202012Validator.check_schema(session_schema)
    jsonschema.Draft202012Validator.check_schema(xlsl_schema)

    session_validator = jsonschema.Draft202012Validator(session_schema)
    xlsl_validator = jsonschema.Draft202012Validator(xlsl_schema)

    xlog_files = sorted(root.glob("**/*.xlog"))
    xlsl_files = sorted(root.glob("**/*.xlsl.json"))

    _validate_files(session_validator, xlog_files, ".xlog session traces")
    _validate_files(xlsl_validator, xlsl_files, ".xlsl.json bridge workbooks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
