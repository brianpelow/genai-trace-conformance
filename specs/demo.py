"""Demo: validate a conformant trace and a broken one.

Run from the repo root:  uv run python specs/demo.py

Both traces are real OTLP/JSON committed alongside this script. The conformant
one grades A; the broken one grades F, catching a captured secret, missing token
usage, and prompt content stored in an attribute.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from conformance.parser import parse_trace
from conformance.report import render_text
from conformance.validator import validate

SPECS = Path(__file__).parent


def _run(name: str) -> None:
    trace = parse_trace((SPECS / name).read_text(encoding="utf-8"))
    print(render_text(validate(trace), name))


def main() -> int:
    for name in ("conformant-trace.json", "broken-trace.json"):
        _run(name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())