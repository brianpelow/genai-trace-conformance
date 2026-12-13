"""Span classification into llm/agent/tool/non-genai."""

from __future__ import annotations

from conformance.classifier import classify_trace
from conformance.model import SpanKind
from conformance.parser import parse_trace


def _kind(make_span, make_trace, attrs, name="s"):
    trace = classify_trace(parse_trace(make_trace(make_span("x", name, attrs))))
    return trace.spans[0].kind


def test_agent_by_operation(make_span, make_trace):
    assert _kind(make_span, make_trace, {"gen_ai.operation.name": "invoke_agent"}) is SpanKind.AGENT


def test_agent_by_attribute(make_span, make_trace):
    assert _kind(make_span, make_trace, {"gen_ai.agent.name": "x"}) is SpanKind.AGENT


def test_tool_by_operation(make_span, make_trace):
    assert _kind(make_span, make_trace, {"gen_ai.operation.name": "execute_tool"}) is SpanKind.TOOL


def test_tool_by_attribute(make_span, make_trace):
    assert _kind(make_span, make_trace, {"gen_ai.tool.name": "lookup"}) is SpanKind.TOOL


def test_llm_by_model(make_span, make_trace):
    assert _kind(make_span, make_trace, {"gen_ai.request.model": "gpt-4o"}) is SpanKind.LLM


def test_llm_by_system(make_span, make_trace):
    assert _kind(make_span, make_trace, {"gen_ai.system": "anthropic"}) is SpanKind.LLM
    assert _kind(make_span, make_trace, {"gen_ai.provider.name": "anthropic"}) is SpanKind.LLM


def test_plain_http_is_non_genai(make_span, make_trace):
    assert _kind(make_span, make_trace, {"http.method": "GET"}) is SpanKind.NON_GENAI


def test_agent_precedence_over_llm(make_span, make_trace):
    # A span with both an agent op and a model attr is an agent (stronger signal).
    k = _kind(make_span, make_trace,
              {"gen_ai.operation.name": "invoke_agent", "gen_ai.request.model": "gpt-4o"})
    assert k is SpanKind.AGENT