"""Required-attribute rules: the gen_ai.* attributes each span type must carry.

Grounded in the GenAI semantic conventions. Missing a required attribute means
vendor dashboards that key off it (model breakdowns, operation grouping) silently
lose this span -- hence high severity for the core identifiers.
"""

from __future__ import annotations

from conformance.model import SpanKind, Trace
from conformance.rules.base import Finding, Severity

# Required attributes by span kind. These are the load-bearing identifiers the
# conventions define for each operation type.
# gen_ai.provider.name replaced gen_ai.system in semconv 1.37.0.
LLM_REQUIRED = ["gen_ai.operation.name", "gen_ai.provider.name", "gen_ai.request.model"]
AGENT_REQUIRED = ["gen_ai.operation.name", "gen_ai.agent.name"]
TOOL_REQUIRED = ["gen_ai.operation.name", "gen_ai.tool.name"]


def _check(trace: Trace, kind: SpanKind, required: list[str], rule_id: str) -> list[Finding]:
    out = []
    for span in trace.of_kind(kind):
        for attr in required:
            if not span.has(attr):
                out.append(Finding(
                    rule_id=rule_id, severity=Severity.HIGH,
                    title=f"{kind.value.upper()} span missing required attribute",
                    detail=f"Span '{span.name}' ({kind.value}) is missing '{attr}', "
                           f"required by the GenAI conventions.",
                    span_id=span.span_id,
                    remediation=f"Set '{attr}' on this span.",
                ))
    return out


def rule_llm_required(trace: Trace) -> list[Finding]:
    return _check(trace, SpanKind.LLM, LLM_REQUIRED, "REQ001")


def rule_agent_required(trace: Trace) -> list[Finding]:
    return _check(trace, SpanKind.AGENT, AGENT_REQUIRED, "REQ002")


def rule_tool_required(trace: Trace) -> list[Finding]:
    return _check(trace, SpanKind.TOOL, TOOL_REQUIRED, "REQ003")


REQUIRED_RULES = [rule_llm_required, rule_agent_required, rule_tool_required]