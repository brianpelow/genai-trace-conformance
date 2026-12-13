"""Version-currency rules for the GenAI semantic conventions.

The conventions are still in Development and versioned. A trace declares the
schema it was built against through the OTLP schemaUrl on its scope or
resource (for example https://opentelemetry.io/schemas/1.42.0). This tool also
reads `gen_ai.semconv.version` as a fallback hint; that attribute is this
tool's convention, not part of the semantic conventions.

Two checks:

- CUR001: the trace declares an older schema than this validator targets.
- DEP001: the trace uses attribute names the conventions have renamed.
  Dashboards that key off the new names silently drop these spans.
"""

from __future__ import annotations

import re

from conformance import TARGET_SEMCONV_VERSION
from conformance.model import SpanKind, Trace
from conformance.rules.base import Finding, Severity

_SCHEMA_VERSION = re.compile(r"/schemas/(\d+\.\d+\.\d+)")

# Renamed attributes: old name -> current name.
RENAMED = {
    "gen_ai.system": "gen_ai.provider.name",
    "gen_ai.usage.prompt_tokens": "gen_ai.usage.input_tokens",
    "gen_ai.usage.completion_tokens": "gen_ai.usage.output_tokens",
}


def _version_tuple(v: str):
    parts = []
    for p in str(v).split("."):
        try:
            parts.append(int(p))
        except ValueError:
            parts.append(0)
    return tuple(parts)


def declared_version(span) -> str | None:
    """The semconv version a span declares, from its schemaUrl or the fallback hint."""
    match = _SCHEMA_VERSION.search(span.schema_url or "")
    if match:
        return match.group(1)
    hint = span.attr("gen_ai.semconv.version")
    return str(hint) if hint else None


def rule_semconv_staleness(trace: Trace) -> list[Finding]:
    out = []
    target = _version_tuple(TARGET_SEMCONV_VERSION)
    for span in trace.spans:
        if span.kind == SpanKind.NON_GENAI:
            continue
        declared = declared_version(span)
        if declared and _version_tuple(declared) < target:
            out.append(Finding(
                rule_id="CUR001", severity=Severity.LOW,
                title="Instrumentation targets an older semconv version",
                detail=f"Span '{span.name}' declares semconv {declared}; this validator "
                       f"targets {TARGET_SEMCONV_VERSION}. GenAI attribute names changed "
                       f"between releases.",
                span_id=span.span_id,
                remediation=f"Update instrumentation to semconv {TARGET_SEMCONV_VERSION}.",
            ))
    return out


def rule_deprecated_attributes(trace: Trace) -> list[Finding]:
    out = []
    for span in trace.spans:
        if span.kind == SpanKind.NON_GENAI:
            continue
        for old, new in RENAMED.items():
            if span.has(old):
                out.append(Finding(
                    rule_id="DEP001", severity=Severity.MEDIUM,
                    title="Deprecated GenAI attribute name",
                    detail=f"Span '{span.name}' sets '{old}', which the conventions "
                           f"renamed to '{new}'. Tools that read '{new}' will not see "
                           f"this value.",
                    span_id=span.span_id,
                    remediation=f"Emit '{new}' instead of '{old}'.",
                ))
    return out


CURRENCY_RULES = [rule_semconv_staleness, rule_deprecated_attributes]
