"""The validator engine: run all rules, grade the trace, order the findings.

Deterministic: same trace in, same findings and grade out. Grading follows the
portfolio's security-floor principle -- a single critical finding (e.g. a secret
captured in telemetry) forces an F, because it does not matter how conformant the
rest of the trace is if it is leaking credentials to your backend.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from conformance.classifier import classify_trace
from conformance.model import SpanKind, Trace
from conformance.rules import ALL_RULES
from conformance.rules.base import Finding, Severity


@dataclass
class ConformanceReport:
    findings: list[Finding] = field(default_factory=list)
    span_counts: dict = field(default_factory=dict)

    @property
    def total_findings(self) -> int:
        return len(self.findings)

    @property
    def by_severity(self) -> dict:
        counts = {s.value: 0 for s in Severity}
        for f in self.findings:
            counts[f.severity.value] += 1
        return counts

    @property
    def grade(self) -> str:
        c = self.by_severity
        if c["critical"] > 0:
            return "F"
        if c["high"] > 2:
            return "D"
        if c["high"] > 0:
            return "C"
        if c["medium"] > 2:
            return "C"
        if c["medium"] > 0:
            return "B"
        return "A"

    def to_dict(self) -> dict:
        return {
            "grade": self.grade,
            "total_findings": self.total_findings,
            "by_severity": self.by_severity,
            "span_counts": self.span_counts,
            "findings": [f.to_dict() for f in self.findings],
        }


def validate(trace: Trace) -> ConformanceReport:
    """Classify, run every rule, and return a graded, ordered report."""
    classify_trace(trace)

    findings: list[Finding] = []
    for rule in ALL_RULES:
        findings.extend(rule(trace))

    findings.sort(key=lambda f: (-f.severity.rank, f.rule_id, f.span_id))

    span_counts = {
        k.value: len(trace.of_kind(k)) for k in SpanKind
    }
    return ConformanceReport(findings=findings, span_counts=span_counts)