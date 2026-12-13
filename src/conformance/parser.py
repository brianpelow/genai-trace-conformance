"""Parse real OTLP/JSON trace exports into the trace model.

OTLP/JSON nests spans as:
  { "resourceSpans": [ { "scopeSpans": [ { "spans": [ {span}, ... ] } ] } ] }

This is exactly what an OTel SDK's OTLP/JSON exporter and the Collector's file
exporter emit, so a user can pipe a real trace export straight in. The parser is
tolerant: unknown top-level keys are ignored, and a span missing optional fields
still parses. Attribute lists are flattened via the model's coercion.
"""

from __future__ import annotations

import json

from conformance.model import Span, SpanEvent, Trace, flatten_attributes


class TraceParseError(Exception):
    """Raised when the input is not usable OTLP/JSON trace data."""


def _parse_events(raw_events: list) -> list[SpanEvent]:
    out = []
    for ev in raw_events or []:
        out.append(SpanEvent(
            name=ev.get("name", ""),
            attributes=flatten_attributes(ev.get("attributes", [])),
        ))
    return out


def _parse_span(raw: dict, schema_url: str = "") -> Span:
    return Span(
        schema_url=schema_url,
        span_id=raw.get("spanId", ""),
        parent_span_id=raw.get("parentSpanId", ""),
        trace_id=raw.get("traceId", ""),
        name=raw.get("name", ""),
        attributes=flatten_attributes(raw.get("attributes", [])),
        events=_parse_events(raw.get("events", [])),
    )


def parse_trace(data: str | dict) -> Trace:
    """Parse OTLP/JSON (string or already-loaded dict) into a Trace."""
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except json.JSONDecodeError as exc:
            raise TraceParseError(f"invalid JSON: {str(exc)[:120]}") from exc

    if not isinstance(data, dict):
        raise TraceParseError("top-level OTLP payload must be an object")

    resource_spans = data.get("resourceSpans")
    if resource_spans is None:
        raise TraceParseError(
            "no 'resourceSpans' key; this does not look like OTLP/JSON trace data"
        )

    spans: list[Span] = []
    for rs in resource_spans:
        resource_schema = rs.get("schemaUrl", "") or ""
        for ss in rs.get("scopeSpans", []) or []:
            schema = ss.get("schemaUrl", "") or resource_schema
            for raw_span in ss.get("spans", []) or []:
                spans.append(_parse_span(raw_span, schema))

    return Trace(spans=spans)