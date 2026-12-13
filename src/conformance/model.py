"""The trace model: a faithful, minimal representation of OTLP spans.

OTLP/JSON encodes a trace as resourceSpans -> scopeSpans -> spans, with each
span's attributes as a list of {"key": ..., "value": {<type>: ...}} objects
rather than a plain map. That indirection exists so OTLP can carry typed values
(stringValue, intValue, boolValue, doubleValue, arrayValue, kvlistValue). This
module models that structure and flattens attributes into a convenient dict
while preserving the original typed form for anything that needs it.

The model is neutral: it holds what the trace declares, without judging it. The
classifier labels span kinds; the rules judge conformance.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class SpanKind(str, Enum):
    """The GenAI-relevant classification of a span."""

    LLM = "llm"            # a call to an LLM provider
    AGENT = "agent"        # an agent invocation / multi-step workflow
    TOOL = "tool"          # a tool execution within an agent
    NON_GENAI = "non_genai"  # an ordinary span; not judged for GenAI conformance


def _coerce_value(value: dict):
    """Turn an OTLP typed value object into a plain Python value."""
    if not isinstance(value, dict):
        return value
    if "stringValue" in value:
        return value["stringValue"]
    if "intValue" in value:
        # OTLP encodes int as string sometimes; normalize.
        try:
            return int(value["intValue"])
        except (TypeError, ValueError):
            return value["intValue"]
    if "boolValue" in value:
        return bool(value["boolValue"])
    if "doubleValue" in value:
        return float(value["doubleValue"])
    if "arrayValue" in value:
        return [_coerce_value(v) for v in value["arrayValue"].get("values", [])]
    if "kvlistValue" in value:
        return {kv["key"]: _coerce_value(kv["value"])
                for kv in value["kvlistValue"].get("values", [])}
    return None


def flatten_attributes(attr_list: list) -> dict:
    """Flatten an OTLP attribute list into a {key: value} dict."""
    out = {}
    for item in attr_list or []:
        key = item.get("key")
        if key is not None:
            out[key] = _coerce_value(item.get("value", {}))
    return out


@dataclass
class SpanEvent:
    """A time-stamped event on a span."""

    name: str
    attributes: dict = field(default_factory=dict)


@dataclass
class Span:
    """One span, with attributes flattened and events preserved."""

    span_id: str
    parent_span_id: str
    trace_id: str
    name: str
    attributes: dict = field(default_factory=dict)
    events: list[SpanEvent] = field(default_factory=list)
    # The OTLP schemaUrl of the scope (or resource) that emitted this span, for
    # example https://opentelemetry.io/schemas/1.42.0. Empty when not declared.
    schema_url: str = ""
    kind: SpanKind = SpanKind.NON_GENAI  # set by the classifier

    def attr(self, key: str, default=None):
        return self.attributes.get(key, default)

    def has(self, key: str) -> bool:
        return key in self.attributes


@dataclass
class Trace:
    """A parsed trace: a flat list of spans plus their parent/child relations."""

    spans: list[Span] = field(default_factory=list)

    def by_id(self, span_id: str) -> Span | None:
        for s in self.spans:
            if s.span_id == span_id:
                return s
        return None

    def children_of(self, span_id: str) -> list[Span]:
        return [s for s in self.spans if s.parent_span_id == span_id]

    def of_kind(self, kind: SpanKind) -> list[Span]:
        return [s for s in self.spans if s.kind == kind]