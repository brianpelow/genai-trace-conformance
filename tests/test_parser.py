"""Parser + OTLP typed-value handling."""

from __future__ import annotations

import pytest

from conformance.parser import TraceParseError, parse_trace


def test_parses_nested_otlp(make_span, make_trace):
    data = make_trace(make_span("a", "chat", {"gen_ai.system": "openai"}))
    trace = parse_trace(data)
    assert len(trace.spans) == 1
    assert trace.spans[0].name == "chat"


def test_typed_values_coerced(make_span, make_trace):
    data = make_trace(make_span("a", "chat", {
        "gen_ai.request.model": "gpt-4o",
        "gen_ai.usage.input_tokens": 1200,
        "gen_ai.request.temperature": 0.7,
        "stream": True,
    }))
    s = parse_trace(data).spans[0]
    assert s.attr("gen_ai.usage.input_tokens") == 1200
    assert s.attr("gen_ai.request.temperature") == 0.7
    assert s.attr("stream") is True


def test_missing_resourcespans_raises():
    with pytest.raises(TraceParseError):
        parse_trace('{"notOtlp": true}')


def test_invalid_json_raises():
    with pytest.raises(TraceParseError):
        parse_trace("{not json")


def test_parent_child(make_span, make_trace):
    data = make_trace(
        make_span("a", "agent", {"gen_ai.operation.name": "invoke_agent"}),
        make_span("b", "chat", {"gen_ai.system": "openai"}, parent="a"),
    )
    trace = parse_trace(data)
    assert [s.span_id for s in trace.children_of("a")] == ["b"]