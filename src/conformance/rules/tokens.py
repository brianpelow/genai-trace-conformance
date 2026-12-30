"""Token/cost observability rules.

Token counts are the foundation of LLM cost attribution -- the single most-cited
vendor differentiator in the 2026 observability surveys. An LLM span with no
token usage cannot be costed, so its spend is invisible.
"""

from __future__ import annotations

from conformance.model import SpanKind, Trace
from conformance.rules.base import Finding, Severity


def rule_missing_token_usage(trace: Trace) -> list[Finding]:
    out = []
    for span in trace.of_kind(SpanKind.LLM):
        has_in = span.has("gen_ai.usage.input_tokens")
        # An embeddings call returns vectors, so it has no output tokens to report.
        is_embedding = str(span.attr("gen_ai.operation.name", "")).lower() == "embeddings"
        has_out = is_embedding or span.has("gen_ai.usage.output_tokens")
        if not (has_in and has_out):
            missing = []
            if not has_in:
                missing.append("gen_ai.usage.input_tokens")
            if not has_out:
                missing.append("gen_ai.usage.output_tokens")
            out.append(Finding(
                rule_id="TOK001", severity=Severity.HIGH,
                title="LLM span missing token usage",
                detail=f"Span '{span.name}' lacks {', '.join(missing)}. Without token "
                       f"counts, this call's cost cannot be attributed.",
                span_id=span.span_id,
                remediation="Record input and output token counts on every LLM span.",
            ))
    return out


def rule_negative_or_bad_tokens(trace: Trace) -> list[Finding]:
    out = []
    for span in trace.of_kind(SpanKind.LLM):
        for key in ("gen_ai.usage.input_tokens", "gen_ai.usage.output_tokens"):
            if span.has(key):
                val = span.attr(key)
                if not isinstance(val, int) or isinstance(val, bool) or val < 0:
                    out.append(Finding(
                        rule_id="TOK002", severity=Severity.MEDIUM,
                        title="Token usage is not a non-negative integer",
                        detail=f"Span '{span.name}' has {key}={val!r}, which is not a valid "
                               f"token count.",
                        span_id=span.span_id,
                        remediation=f"Record {key} as a non-negative integer.",
                    ))
    return out


TOKEN_RULES = [rule_missing_token_usage, rule_negative_or_bad_tokens]