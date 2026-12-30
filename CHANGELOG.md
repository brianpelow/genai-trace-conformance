# Changelog

## 2026-12-30

### Fixed
- Secrets were missed inside structured messages, in span events, and in current key formats such as `sk-proj-` and `github_pat_`.
- A model call that named its agent was treated as an agent, so missing token counts were not reported.
- An agent whose model calls sit below an ordinary span was reported as having no children.
- Embeddings calls are no longer asked for output tokens.

### Security
- GitHub Actions are pinned to commit hashes, and workflows run with read-only tokens unless a job needs more.
- The dependency lock file is committed, checked in CI and refreshed.

## [0.2.0] - 2026-12-13

### Fixed
- REQ001 required `gen_ai.system`, renamed to `gen_ai.provider.name` in semconv 1.37.0. It now requires `gen_ai.provider.name`.
- CON001 told users to move content onto `gen_ai.content.*` events, which the conventions deprecated. It now flags content under non-convention keys and points to the opt-in message attributes.
- CUR001 read only `gen_ai.semconv.version`, which is not a semconv attribute. It now reads the OTLP `schemaUrl` first.

### Changed
- Target semconv version is 1.42.0, the release that moved the GenAI conventions to their own repository.
- `conformant-trace.json` declares its schema through `schemaUrl` and uses `gen_ai.provider.name`.

### Added
- DEP001: flags renamed GenAI attributes.
- CON004: reports opt-in content capture when it is switched on.

## [0.1.0] - 2026-08-03

### Added
- OTLP/JSON trace parser with full typed-value handling (string/int/double/bool/array/kvlist)
- Deterministic span classifier: LLM / agent / tool / non-GenAI
- Five conformance rule packs: required attributes, token/cost, content safety, structure, currency
- Secret-in-telemetry detection (critical), content-placement and oversized-attribute checks
- Letter grading with a security floor, and `genai-conformance validate --fail-on` for CI
- Two committed OTLP trace specs (conformant + broken) and a runnable demo
- 24 tests, all offline
