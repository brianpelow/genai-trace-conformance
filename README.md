# genai-trace-conformance

> A deterministic conformance validator for GenAI and agent telemetry. Point it at a real OTLP trace and it checks the spans against OpenTelemetry's GenAI semantic conventions: required `gen_ai.*` attributes, token/cost observability, content-capture safety, and agent-trace structure. Graded, CI-gateable, no LLM.

![CI](https://github.com/brianpelow/genai-trace-conformance/actions/workflows/ci.yml/badge.svg)
![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)
![Python](https://img.shields.io/badge/python-3.11+-green.svg)

## Why this exists

OpenTelemetry became a CNCF graduated project in May 2026, and its GenAI Semantic Conventions are standardizing how LLM and agent systems are observed -- `gen_ai.*` attributes for model, tokens, cost, and the span hierarchy of an agent's reasoning chain. But those conventions are still in Development: attribute names and structures are settling, and teams instrumenting agents right now have no easy way to check whether their telemetry actually conforms.

This tool is that check. It reads a real OTLP/JSON trace export and validates it against the conventions, deterministically, producing a graded report you can gate CI on. It answers three questions every team shipping an agent should be asking:

- **Is my telemetry conformant** -- do LLM, agent, and tool spans carry the attributes vendor dashboards need?
- **Can I attribute cost** -- are token counts present on every model call?
- **Am I leaking** -- are prompts/completions (and any secrets in them) being captured where they should not be?

## Validate

```bash
uv run genai-conformance validate specs/broken-trace.json --fail-on high
```

The validator classifies each span (LLM / agent / tool / non-GenAI) from its `gen_ai.*` signals, runs five rule packs, and grades the trace. It is CI-gateable: `--fail-on high` exits non-zero if any finding is at or above that severity.

| Pack | Checks |
|------|--------|
| Required attributes | the `gen_ai.*` identifiers each span type must carry (model, system, operation, agent/tool name) |
| Token/cost | input and output token counts present and valid, so spend can be attributed |
| Content safety | content under keys the conventions do not define; opt-in content capture switched on; oversized blobs; apparent secrets captured in telemetry |
| Structure | agent spans have LLM/tool children; no GenAI span references a missing parent |
| Currency | the trace's schemaUrl targets the pinned semconv version; no renamed attributes such as `gen_ai.system` |

Grading follows the security-floor principle: a captured secret is critical and forces an F, because it does not matter how conformant the rest of a trace is if it is leaking credentials to your backend.

## What conformance looks like

The validator ships two real OTLP traces:

```bash
uv run python specs/demo.py
```

`conformant-trace.json` is a well-instrumented agent trace -- invoke_agent to an LLM call to a tool call, all required attributes present, tokens recorded, content capture off, schemaUrl declaring 1.42.0. It grades A. `broken-trace.json` stuffs the prompt (with an embedded API key) into an attribute and omits token usage. It also uses the deprecated `gen_ai.system`. It grades F, and the report names each problem and its fix.

## The GenAI span types

The validator recognizes the three span kinds the conventions define, and judges only those -- an ordinary HTTP span is classified non-GenAI and left alone:

- **LLM spans** -- a direct call to a model provider (`gen_ai.request.model`, `gen_ai.provider.name`, token usage).
- **Agent spans** -- an agent invocation / multi-step workflow (`invoke_agent`, `gen_ai.agent.name`).
- **Tool spans** -- a tool execution within an agent (`execute_tool`, `gen_ai.tool.name`).

## A note on the spec's status

The GenAI semantic conventions are still in Development upstream. In semconv 1.42.0 (June 12, 2026) they moved out of the core repository into [semantic-conventions-genai](https://github.com/open-telemetry/semantic-conventions-genai), and every `gen_ai.*` definition in the core repository was deprecated. This validator targets 1.42.0, the last versioned cut and the schema label the new repository builds against. It will re-pin when that repository publishes a tagged release.

Earlier versions of this validator targeted 1.41.0 but still required `gen_ai.system`, which 1.37.0 had renamed to `gen_ai.provider.name`, and told users to put content on events the conventions had deprecated. The rules now match the target they declare. See ADR 0002. As the conventions stabilize, the rules move with them. Naming the target version rather than pretending the spec is frozen is deliberate -- the same "state your limits" discipline the rest of the portfolio follows.

## Design decisions

- [0001](./docs/adr/0001-deterministic-conformance.md) -- Conformance is deterministic; no LLM judges a trace
- [0002](./docs/adr/0002-pinned-semconv-target.md) -- The validator targets a pinned, declared semconv version

## License

Apache 2.0
