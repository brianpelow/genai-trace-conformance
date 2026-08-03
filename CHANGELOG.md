# Changelog

## [0.1.0] - 2026-08-03

### Added
- OTLP/JSON trace parser with full typed-value handling (string/int/double/bool/array/kvlist)
- Deterministic span classifier: LLM / agent / tool / non-GenAI
- Five conformance rule packs: required attributes, token/cost, content safety, structure, currency
- Secret-in-telemetry detection (critical), content-placement and oversized-attribute checks
- Letter grading with a security floor, and `genai-conformance validate --fail-on` for CI
- Two committed OTLP trace specs (conformant + broken) and a runnable demo
- 24 tests, all offline
