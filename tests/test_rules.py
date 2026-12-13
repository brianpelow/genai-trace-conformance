"""All five rule packs plus grading."""

from __future__ import annotations

from conformance.parser import parse_trace
from conformance.validator import validate


def _ids(report):
    return {f.rule_id for f in report.findings}


def _validate(make_trace, *spans):
    return validate(parse_trace(make_trace(*spans)))


def test_conformant_llm_span_grades_a(make_span, make_trace):
    s = make_span("b", "chat gpt-4o", {
        "gen_ai.operation.name": "chat",
        "gen_ai.provider.name": "openai",
        "gen_ai.request.model": "gpt-4o",
        "gen_ai.usage.input_tokens": 100,
        "gen_ai.usage.output_tokens": 50,
    })
    report = _validate(make_trace, s)
    assert report.grade == "A"
    assert report.total_findings == 0


def test_missing_required_llm_attr(make_span, make_trace):
    s = make_span("b", "chat", {"gen_ai.provider.name": "openai",
                                "gen_ai.usage.input_tokens": 1,
                                "gen_ai.usage.output_tokens": 1,
                                "gen_ai.operation.name": "chat"})
    # missing gen_ai.request.model
    assert "REQ001" in _ids(_validate(make_trace, s))


def test_missing_tokens_flagged(make_span, make_trace):
    s = make_span("b", "chat", {"gen_ai.operation.name": "chat",
                                "gen_ai.provider.name": "openai",
                                "gen_ai.request.model": "gpt-4o"})
    assert "TOK001" in _ids(_validate(make_trace, s))


def test_negative_tokens_flagged(make_span, make_trace):
    s = make_span("b", "chat", {"gen_ai.operation.name": "chat", "gen_ai.provider.name": "openai",
                                "gen_ai.request.model": "gpt-4o",
                                "gen_ai.usage.input_tokens": -5,
                                "gen_ai.usage.output_tokens": 10})
    assert "TOK002" in _ids(_validate(make_trace, s))


def test_content_in_attribute_flagged(make_span, make_trace):
    s = make_span("b", "chat", {"gen_ai.operation.name": "chat", "gen_ai.provider.name": "openai",
                                "gen_ai.request.model": "gpt-4o",
                                "gen_ai.usage.input_tokens": 1, "gen_ai.usage.output_tokens": 1,
                                "gen_ai.prompt": "hello there"})
    assert "CON001" in _ids(_validate(make_trace, s))


def test_legacy_system_attribute_is_deprecated(make_span, make_trace):
    s = make_span("b", "chat", {"gen_ai.operation.name": "chat", "gen_ai.system": "openai",
                                "gen_ai.request.model": "gpt-4o",
                                "gen_ai.usage.input_tokens": 1, "gen_ai.usage.output_tokens": 1})
    ids = _ids(_validate(make_trace, s))
    assert "DEP001" in ids
    assert "REQ001" in ids  # gen_ai.provider.name is the required attribute


def test_legacy_token_names_are_deprecated(make_span, make_trace):
    s = make_span("b", "chat", {"gen_ai.operation.name": "chat",
                                "gen_ai.provider.name": "openai",
                                "gen_ai.request.model": "gpt-4o",
                                "gen_ai.usage.prompt_tokens": 1,
                                "gen_ai.usage.completion_tokens": 1})
    ids = _ids(_validate(make_trace, s))
    assert "DEP001" in ids
    assert "TOK001" in ids


def test_opt_in_content_is_reported_not_rejected(make_span, make_trace):
    s = make_span("b", "chat", {"gen_ai.operation.name": "chat",
                                "gen_ai.provider.name": "openai",
                                "gen_ai.request.model": "gpt-4o",
                                "gen_ai.usage.input_tokens": 1, "gen_ai.usage.output_tokens": 1,
                                "gen_ai.input.messages": '[{"role":"user"}]'})
    ids = _ids(_validate(make_trace, s))
    assert "CON004" in ids
    assert "CON001" not in ids


def test_schema_url_declares_the_version(make_span):
    from conformance.parser import parse_trace

    s = make_span("b", "chat", {"gen_ai.operation.name": "chat",
                                "gen_ai.provider.name": "openai",
                                "gen_ai.request.model": "gpt-4o",
                                "gen_ai.usage.input_tokens": 1, "gen_ai.usage.output_tokens": 1})
    old = {"resourceSpans": [{"scopeSpans": [{
        "schemaUrl": "https://opentelemetry.io/schemas/1.36.0", "spans": [s]}]}]}
    current = {"resourceSpans": [{"schemaUrl": "https://opentelemetry.io/schemas/1.42.0",
                                  "scopeSpans": [{"spans": [s]}]}]}
    assert "CUR001" in _ids(validate(parse_trace(old)))
    assert "CUR001" not in _ids(validate(parse_trace(current)))


def test_secret_is_critical_and_forces_f(make_span, make_trace):
    s = make_span("b", "chat", {"gen_ai.operation.name": "chat", "gen_ai.provider.name": "openai",
                                "gen_ai.request.model": "gpt-4o",
                                "gen_ai.usage.input_tokens": 1, "gen_ai.usage.output_tokens": 1,
                                "api_key": "sk-abcdefghijklmnop1234567890"})
    report = _validate(make_trace, s)
    assert "CON003" in _ids(report)
    assert report.grade == "F"


def test_agent_without_children_flagged(make_span, make_trace):
    a = make_span("a", "invoke_agent x", {"gen_ai.operation.name": "invoke_agent",
                                          "gen_ai.agent.name": "x"})
    assert "STR001" in _ids(_validate(make_trace, a))


def test_orphaned_genai_span_flagged(make_span, make_trace):
    s = make_span("b", "chat", {"gen_ai.operation.name": "chat", "gen_ai.provider.name": "openai",
                                "gen_ai.request.model": "gpt-4o",
                                "gen_ai.usage.input_tokens": 1, "gen_ai.usage.output_tokens": 1},
                  parent="missing-parent")
    assert "STR002" in _ids(_validate(make_trace, s))


def test_semconv_staleness_flagged(make_span, make_trace):
    s = make_span("b", "chat", {"gen_ai.operation.name": "chat", "gen_ai.provider.name": "openai",
                                "gen_ai.request.model": "gpt-4o",
                                "gen_ai.usage.input_tokens": 1, "gen_ai.usage.output_tokens": 1,
                                "gen_ai.semconv.version": "1.30.0"})
    assert "CUR001" in _ids(_validate(make_trace, s))


def test_non_genai_span_not_judged(make_span, make_trace):
    s = make_span("d", "GET /health", {"http.method": "GET"})
    report = _validate(make_trace, s)
    assert report.total_findings == 0


def test_grade_is_deterministic(make_span, make_trace):
    s = make_span("b", "chat", {"gen_ai.operation.name": "chat", "gen_ai.provider.name": "openai"})
    assert _validate(make_trace, s).to_dict() == _validate(make_trace, s).to_dict()