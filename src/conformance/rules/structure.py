"""Agent-trace structure rules.

A well-formed agent trace has a sane hierarchy: an invoke_agent span with LLM
and/or tool spans as descendants. A tool or LLM span with no agent ancestor in an
otherwise agent-flavored trace, or an agent span with no children, usually means
broken context propagation -- the reasoning chain is not actually linked.
"""

from __future__ import annotations

from conformance.model import SpanKind, Trace
from conformance.rules.base import Finding, Severity


def rule_agent_has_children(trace: Trace) -> list[Finding]:
    out = []
    for agent in trace.of_kind(SpanKind.AGENT):
        kids = trace.children_of(agent.span_id)
        genai_kids = [k for k in kids if k.kind in (SpanKind.LLM, SpanKind.TOOL)]
        if not genai_kids:
            out.append(Finding(
                rule_id="STR001", severity=Severity.MEDIUM,
                title="Agent span has no LLM or tool children",
                detail=f"Agent span '{agent.name}' has no LLM or tool child spans. Either the "
                       f"agent did no work, or context propagation is broken and the reasoning "
                       f"chain is not linked.",
                span_id=agent.span_id,
                remediation="Ensure child LLM/tool spans set parentSpanId to the agent span.",
            ))
    return out


def rule_orphaned_genai_span(trace: Trace) -> list[Finding]:
    """An LLM/tool span whose parent is not present in the trace -- a dangling
    reference indicating a broken or truncated trace."""
    out = []
    ids = {s.span_id for s in trace.spans}
    for span in trace.spans:
        if (span.kind in (SpanKind.LLM, SpanKind.TOOL) and span.parent_span_id
                and span.parent_span_id not in ids):
            out.append(Finding(
                    rule_id="STR002", severity=Severity.LOW,
                    title="GenAI span references a missing parent",
                    detail=f"Span '{span.name}' names parent '{span.parent_span_id}', which is "
                           f"not in this trace (may be truncated or context is broken).",
                    span_id=span.span_id,
                    remediation="Confirm the parent span is exported and context is propagated.",
                ))
    return out


STRUCTURE_RULES = [rule_agent_has_children, rule_orphaned_genai_span]