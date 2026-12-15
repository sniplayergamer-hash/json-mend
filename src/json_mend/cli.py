from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import mend


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="json-mend",
        description="Repair broken LLM JSON against a JSON Schema with 0 dependencies.",
    )
    parser.add_argument("--schema", help="Path to a JSON Schema file")
    parser.add_argument("--compact", action="store_true", help="Output compact single-line JSON")
    args = parser.parse_args(argv)

    raw = sys.stdin.read()
    schema = json.loads(Path(args.schema).read_text(encoding="utf-8")) if args.schema else None
    result = mend(raw, schema=schema)

    if result.ok:
        indent = None if args.compact else 2
        print(json.dumps(result.data, indent=indent, ensure_ascii=False))
        return 0

    print(result.retry_prompt, file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
