# Security Policy

## Reporting

Open a [security advisory](https://github.com/brianpelow/genai-trace-conformance/security/advisories/new) rather than a public issue.

## Scope

This tool reads OTLP/JSON trace files locally. It makes no network calls and connects to no backend. One of its own checks (CON003) flags apparent secrets captured in trace attributes -- a reminder that telemetry often flows to third-party backends, and raw prompts can carry credentials or PII. Redact before you export.
