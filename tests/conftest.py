"""Shared trace-building helpers for tests."""

from __future__ import annotations

import pytest


def span(span_id, name, attrs, parent="", events=None):
    """Build an OTLP/JSON span dict with attributes in the kv-list form."""
    def val(v):
        if isinstance(v, bool):
            return {"boolValue": v}
        if isinstance(v, int):
            return {"intValue": str(v)}
        if isinstance(v, float):
            return {"doubleValue": v}
        return {"stringValue": str(v)}
    return {
        "spanId": span_id, "parentSpanId": parent, "traceId": "t1", "name": name,
        "attributes": [{"key": k, "value": val(v)} for k, v in attrs.items()],
        "events": events or [],
    }


def trace_of(*spans):
    return {"resourceSpans": [{"scopeSpans": [{"spans": list(spans)}]}]}


@pytest.fixture
def make_span():
    return span


@pytest.fixture
def make_trace():
    return trace_of