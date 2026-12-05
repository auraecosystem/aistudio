from __future__ import annotations

import json
import sys
from pathlib import Path

try:
    import jsonschema
except ImportError:
    sys.stderr.write("Missing dependency: pip install jsonschema\n")
    sys.exit(2)


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    schema_path = root / "schemas" / "session.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)

    xlogs = sorted(root.glob("**/*.xlog"))
    validator = jsonschema.Draft202012Validator(schema)
    for xlog in xlogs:
        data = json.loads(xlog.read_text(encoding="utf-8"))
        validator.validate(data)
    print(f"OK: schema valid; verified {len(xlogs)} .xlog artifact(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
