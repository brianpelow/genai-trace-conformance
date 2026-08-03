"""Content-capture safety rules.

Two concerns, both flagged by the 2026 surveys where 61% cite security as the top
GenAI worry:

1. PLACEMENT. Prompts and completions are large, variable text. The conventions
   put them on span EVENTS, not attributes. A big content blob shoved into an
   attribute bloats every backend index and breaks cardinality.

2. SENSITIVE CONTENT. Capturing raw prompts/completions can leak secrets or PII
   into telemetry that flows to third-party backends. We flag attributes that
   look like they carry captured content or obvious secrets.
"""

from __future__ import annotations

import re

from conformance.model import SpanKind, Trace
from conformance.rules.base import Finding, Severity

# Attribute keys that indicate prompt/completion content placed on an attribute.
_CONTENT_KEYS = ("gen_ai.prompt", "gen_ai.completion", "prompt", "completion",
                 "gen_ai.request.messages", "gen_ai.response.messages")

# Rough secret signatures. Deterministic and conservative -- structural, not ML.
_SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9]{16,}"),        # OpenAI-style key
    re.compile(r"AKIA[0-9A-Z]{16}"),           # AWS access key id
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),       # GitHub token
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]

_LARGE_ATTR_CHARS = 500  # content this large does not belong in an attribute


def rule_content_in_attributes(trace: Trace) -> list[Finding]:
    out = []
    for span in trace.spans:
        if span.kind == SpanKind.NON_GENAI:
            continue
        for key in _CONTENT_KEYS:
            if span.has(key):
                out.append(Finding(
                    rule_id="CON001", severity=Severity.MEDIUM,
                    title="Prompt/completion content stored as an attribute",
                    detail=f"Span '{span.name}' carries content in attribute '{key}'. "
                           f"Content belongs on span events, not attributes.",
                    span_id=span.span_id,
                    remediation="Move prompt/completion content to span events "
                                "(e.g. gen_ai.content.prompt / gen_ai.content.completion events).",
                ))
    return out


def rule_oversized_attribute(trace: Trace) -> list[Finding]:
    out = []
    for span in trace.spans:
        if span.kind == SpanKind.NON_GENAI:
            continue
        for key, val in span.attributes.items():
            if isinstance(val, str) and len(val) > _LARGE_ATTR_CHARS:
                out.append(Finding(
                    rule_id="CON002", severity=Severity.LOW,
                    title="Oversized string attribute",
                    detail=f"Span '{span.name}' attribute '{key}' holds {len(val)} chars. "
                           f"Large blobs bloat backend indexes; prefer events.",
                    span_id=span.span_id,
                    remediation="Move large content to a span event or truncate it.",
                ))
    return out


def rule_apparent_secret(trace: Trace) -> list[Finding]:
    out = []
    for span in trace.spans:
        for key, val in span.attributes.items():
            if not isinstance(val, str):
                continue
            for pat in _SECRET_PATTERNS:
                if pat.search(val):
                    out.append(Finding(
                        rule_id="CON003", severity=Severity.CRITICAL,
                        title="Apparent secret captured in telemetry",
                        detail=f"Span '{span.name}' attribute '{key}' appears to contain a "
                               f"secret or credential, which would leak into your backend.",
                        span_id=span.span_id,
                        remediation="Redact secrets before they reach telemetry; never capture "
                                    "raw credentials in spans.",
                    ))
                    break
    return out


CONTENT_RULES = [rule_content_in_attributes, rule_oversized_attribute, rule_apparent_secret]