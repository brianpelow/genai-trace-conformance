"""Classify each span as LLM / agent / tool / non-GenAI, deterministically.

Classification keys off the GenAI semantic conventions' own signals, in priority
order, so a span is labelled by the strongest evidence present:

- A recognized `gen_ai.operation.name` decides: "invoke_agent" and
  "create_agent" are AGENT, "execute_tool" is TOOL, "chat" and the other model
  operations are LLM.
- Without one, `gen_ai.agent.*` attributes mark an AGENT span and
  `gen_ai.tool.name` marks a TOOL span.
- Any other `gen_ai.*` presence -- notably `gen_ai.request.model` or
  `gen_ai.provider.name` -- marks an LLM span (a direct model call). The
  deprecated `gen_ai.system` is still recognized so older traces are judged.
- Everything else is NON_GENAI and is not judged for GenAI conformance.

Deterministic and inspectable: the label follows from attributes, never from a
model's guess. Classifying conservatively (only marking spans that show GenAI
signals) avoids falsely holding an ordinary HTTP span to gen_ai rules.
"""

from __future__ import annotations

from conformance.model import Span, SpanKind, Trace

_AGENT_OPS = {"invoke_agent", "create_agent", "agent"}
_TOOL_OPS = {"execute_tool", "tool"}
_LLM_OPS = {"chat", "text_completion", "embeddings", "generate_content"}


def classify_span(span: Span) -> SpanKind:
    op = str(span.attr("gen_ai.operation.name", "")).lower()

    # An explicit operation name is the strongest evidence. The conventions allow
    # agent attributes on a model call made for an agent, so a "chat" span that
    # names its agent is still a model call and still owes its token counts.
    if op in _AGENT_OPS:
        return SpanKind.AGENT
    if op in _TOOL_OPS:
        return SpanKind.TOOL
    if op in _LLM_OPS:
        return SpanKind.LLM

    # No recognized operation name: fall back to which attributes are present.
    if span.has("gen_ai.agent.name") or span.has("gen_ai.agent.id"):
        return SpanKind.AGENT

    if span.has("gen_ai.tool.name"):
        return SpanKind.TOOL

    # LLM: any core model-call signal.
    if (span.has("gen_ai.request.model") or span.has("gen_ai.provider.name")
            or span.has("gen_ai.system")):
        return SpanKind.LLM

    return SpanKind.NON_GENAI


def classify_trace(trace: Trace) -> Trace:
    """Label every span in place and return the trace."""
    for span in trace.spans:
        span.kind = classify_span(span)
    return trace