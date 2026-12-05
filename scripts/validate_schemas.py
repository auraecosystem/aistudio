from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

try:
    import jsonschema
except ImportError:
    sys.stderr.write("Missing dependency: pip install jsonschema\n")
    sys.exit(2)

from src.runtime.xlsl_bridge import verify_xlsl_workbook


def main() -> int:
    root = REPO_ROOT
    session_schema = json.loads((root / "schemas" / "session.schema.json").read_text(encoding="utf-8"))
    xlsl_schema = json.loads((root / "schemas" / "xlsl_bridge.schema.json").read_text(encoding="utf-8"))

    jsonschema.Draft202012Validator.check_schema(session_schema)
    jsonschema.Draft202012Validator.check_schema(xlsl_schema)

    session_validator = jsonschema.Draft202012Validator(session_schema)
    xlsl_validator = jsonschema.Draft202012Validator(xlsl_schema)

    xlog_files = sorted(root.glob("**/*.xlog"))
    for file_path in xlog_files:
        payload = json.loads(file_path.read_text(encoding="utf-8"))
        session_validator.validate(payload)
    print(f"OK: .xlog session traces verified across {len(xlog_files)} file(s).")

    xlsl_files = sorted(root.glob("**/*.xlsl.json"))
    for file_path in xlsl_files:
        payload = json.loads(file_path.read_text(encoding="utf-8"))
        xlsl_validator.validate(payload)
        verify_xlsl_workbook(payload)
    print(f"OK: .xlsl.json bridge workbooks verified across {len(xlsl_files)} file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
