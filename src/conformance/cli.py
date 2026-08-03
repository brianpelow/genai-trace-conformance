"""The genai-conformance CLI: validate an OTLP/JSON trace file."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from conformance.parser import TraceParseError, parse_trace
from conformance.report import render_text
from conformance.rules.base import Severity
from conformance.validator import validate

_SEV_RANK = {s.value: s.rank for s in Severity}


def _cmd_validate(args) -> int:
    try:
        text = Path(args.trace).read_text(encoding="utf-8")
        trace = parse_trace(text)
    except (OSError, TraceParseError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    report = validate(trace)

    if args.json:
        print(json.dumps(report.to_dict(), indent=2))
    else:
        print(render_text(report, Path(args.trace).name))

    if args.fail_on:
        threshold = _SEV_RANK[args.fail_on]
        worst = max((f.severity.rank for f in report.findings), default=0)
        if worst >= threshold:
            return 2
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="genai-conformance",
        description="Validate GenAI/agent OTLP traces against the semantic conventions.",
    )
    sub = parser.add_subparsers(dest="command")

    v = sub.add_parser("validate", help="Validate an OTLP/JSON trace file.")
    v.add_argument("trace", help="Path to the OTLP/JSON trace export.")
    v.add_argument("--json", action="store_true", help="Emit JSON.")
    v.add_argument("--fail-on", choices=["critical", "high", "medium", "low"],
                   help="Exit non-zero if any finding is at or above this severity.")

    args = parser.parse_args()
    if args.command == "validate":
        return _cmd_validate(args)
    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())