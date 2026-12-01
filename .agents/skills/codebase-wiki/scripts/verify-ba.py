#!/usr/bin/env python3
"""Check a declarative BA model with Python's standard library."""
import argparse
import json
from pathlib import Path
import sys
from types import ModuleType


def load_core():
    path = Path(__file__).resolve().with_name("ba_verification.py")
    core = ModuleType("ba_verification")
    core.__file__ = str(path)
    sys.modules[core.__name__] = core
    exec(compile(path.read_bytes(), str(path), "exec"), core.__dict__)
    return core


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    args = parser.parse_args()
    core = load_core()
    try:
        result = core.verify(core.read_model(args.model))
    except (OSError, core.ModelError) as error:
        print(json.dumps({"schema": core.RESULT_SCHEMA, "engine": "stdlib", "status": "invalid", "error": str(error)}))
        return 2
    print(json.dumps(result, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
