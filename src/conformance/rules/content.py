"""Content-capture safety rules.

Since semconv 1.37.0, captured content lives in three opt-in attributes:
gen_ai.system_instructions, gen_ai.input.messages and gen_ai.output.messages.
The older per-message events (gen_ai.content.prompt and friends) are deprecated.

Three concerns:

1. NON-CONVENTION CONTENT. Prompt or completion text under any other key is
   invisible to tools that follow the conventions, and usually means content
   is being captured by accident.
2. CAPTURE ENABLED. The conventions make content capture opt-in because it
   carries user data. When it is on, say so, so someone confirms it is meant.
3. SECRETS. Captured content can leak credentials into third-party backends.
"""

from __future__ import annotations

import re
from collections.abc import Iterator

from conformance.model import SpanKind, Trace
from conformance.rules.base import Finding, Severity

# Keys that carry prompt/completion content outside the conventions.
_CONTENT_KEYS = ("gen_ai.prompt", "gen_ai.completion", "prompt", "completion",
                 "gen_ai.request.messages", "gen_ai.response.messages")

# The conventions' opt-in content attributes.
_OPT_IN_CONTENT = ("gen_ai.system_instructions", "gen_ai.input.messages",
                   "gen_ai.output.messages")

# Rough secret signatures. Deterministic and conservative -- structural, not ML.
_SECRET_PATTERNS = [
    # OpenAI, Anthropic and OpenRouter keys, including sk-proj-, sk-ant- and sk-or-
    re.compile(r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{16,}"),
    re.compile(r"(?<![A-Z0-9])(?:AKIA|ASIA)[0-9A-Z]{16}"),  # AWS access key ids
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"),  # GitHub tokens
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
                    title="Prompt/completion content under a non-convention key",
                    detail=f"Span '{span.name}' carries content in '{key}', which the "
                           f"conventions do not define. Conforming tools will not find it, "
                           f"and it is usually captured by accident.",
                    span_id=span.span_id,
                    remediation="Drop it, or capture content deliberately through the opt-in "
                                "gen_ai.input.messages and gen_ai.output.messages attributes.",
                ))
    return out


def rule_content_capture_enabled(trace: Trace) -> list[Finding]:
    out = []
    for span in trace.spans:
        if span.kind == SpanKind.NON_GENAI:
            continue
        present = [k for k in _OPT_IN_CONTENT if span.has(k)]
        if present:
            out.append(Finding(
                rule_id="CON004", severity=Severity.LOW,
                title="Opt-in content capture is enabled",
                detail=f"Span '{span.name}' records {', '.join(present)}. The conventions "
                       f"make this opt-in because it carries user data.",
                span_id=span.span_id,
                remediation="Confirm capture is intended for this environment and that "
                            "content is redacted before it leaves your network.",
            ))
    return out


def rule_oversized_attribute(trace: Trace) -> list[Finding]:
    out = []
    for span in trace.spans:
        if span.kind == SpanKind.NON_GENAI:
            continue
        for key, val in span.attributes.items():
            if key in _OPT_IN_CONTENT or key in _CONTENT_KEYS:
                continue  # CON001 and CON004 already report captured content
            if isinstance(val, str) and len(val) > _LARGE_ATTR_CHARS:
                out.append(Finding(
                    rule_id="CON002", severity=Severity.LOW,
                    title="Oversized string attribute",
                    detail=f"Span '{span.name}' attribute '{key}' holds {len(val)} chars. "
                           f"Large blobs bloat backend indexes.",
                    span_id=span.span_id,
                    remediation="Truncate it, or move it out of telemetry.",
                ))
    return out


def _strings(value) -> Iterator[str]:
    """Every string inside a value. Structured messages nest them in lists and maps."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from _strings(v)


def _holds_secret(value) -> bool:
    return any(pat.search(text) for text in _strings(value) for pat in _SECRET_PATTERNS)


def rule_apparent_secret(trace: Trace) -> list[Finding]:
    out = []
    for span in trace.spans:
        places = [(f"attribute '{k}'", v) for k, v in span.attributes.items()]
        places += [(f"event '{e.name}' attribute '{k}'", v)
                   for e in span.events for k, v in e.attributes.items()]
        for place, value in places:
            if _holds_secret(value):
                out.append(Finding(
                    rule_id="CON003", severity=Severity.CRITICAL,
                    title="Apparent secret captured in telemetry",
                    detail=f"Span '{span.name}' {place} appears to contain a "
                           f"secret or credential, which would leak into your backend.",
                    span_id=span.span_id,
                    remediation="Redact secrets before they reach telemetry; never capture "
                                "raw credentials in spans.",
                ))
    return out


CONTENT_RULES = [
    rule_content_in_attributes,
    rule_content_capture_enabled,
    rule_oversized_attribute,
    rule_apparent_secret,
]