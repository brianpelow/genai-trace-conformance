"""Text rendering of a conformance report."""

from __future__ import annotations

from conformance.validator import ConformanceReport


def render_text(report: ConformanceReport, source: str) -> str:
    lines = [
        "=" * 70,
        f"  GENAI TRACE CONFORMANCE: {source}",
        "=" * 70,
        f"  Grade: {report.grade}    Findings: {report.total_findings}",
        f"  Spans: {report.span_counts}",
        f"  Severity: {report.by_severity}",
        "",
    ]
    if not report.findings:
        lines.append("  Fully conformant. No findings.")
    for f in report.findings:
        lines.append(f"  [{f.severity.value.upper():8}] {f.rule_id}  {f.title}")
        lines.append(f"             span:  {f.span_id or '(trace-level)'}")
        lines.append(f"             {f.detail}")
        lines.append(f"             fix:   {f.remediation}")
        lines.append("")
    return "\n".join(lines)