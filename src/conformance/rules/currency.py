"""Version-currency rules for the GenAI semantic conventions.

The conventions are still in Development (2026) and versioned. A trace can declare
the schema version it targets via `gen_ai.semconv.version` or an OTel schemaUrl.
We flag a trace that declares an older version than this validator targets, so a
team knows their instrumentation is lagging the spec.
"""

from __future__ import annotations

from conformance import TARGET_SEMCONV_VERSION
from conformance.model import SpanKind, Trace
from conformance.rules.base import Finding, Severity


def _version_tuple(v: str):
    parts = []
    for p in str(v).split("."):
        try:
            parts.append(int(p))
        except ValueError:
            parts.append(0)
    return tuple(parts)


def rule_semconv_staleness(trace: Trace) -> list[Finding]:
    out = []
    target = _version_tuple(TARGET_SEMCONV_VERSION)
    for span in trace.spans:
        if span.kind == SpanKind.NON_GENAI:
            continue
        declared = span.attr("gen_ai.semconv.version")
        if declared and _version_tuple(declared) < target:
            out.append(Finding(
                rule_id="CUR001", severity=Severity.LOW,
                title="Instrumentation targets an older semconv version",
                detail=f"Span '{span.name}' declares GenAI semconv {declared}; this validator "
                       f"targets {TARGET_SEMCONV_VERSION}. Newer versions add attributes like "
                       f"reasoning tokens.",
                span_id=span.span_id,
                remediation=f"Update instrumentation to semconv {TARGET_SEMCONV_VERSION}.",
            ))
    return out


CURRENCY_RULES = [rule_semconv_staleness]