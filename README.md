# genai-trace-conformance

> A deterministic conformance validator for GenAI and agent telemetry. Point it at a real OTLP trace and it checks the spans against OpenTelemetry's GenAI semantic conventions: required `gen_ai.*` attributes, token/cost observability, content-capture safety, and agent-trace structure. Graded, CI-gateable, no LLM.

![CI](https://github.com/brianpelow/genai-trace-conformance/actions/workflows/ci.yml/badge.svg)
![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)
![Python](https://img.shields.io/badge/python-3.11+-green.svg)

## Why this exists

OpenTelemetry graduated CNCF in 2026, and its GenAI Semantic Conventions are standardizing how LLM and agent systems are observed -- `gen_ai.*` attributes for model, tokens, cost, and the span hierarchy of an agent's reasoning chain. But those conventions are still in Development: attribute names and structures are settling, and teams instrumenting agents right now have no easy way to check whether their telemetry actually conforms.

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
| Content safety | prompts/completions on span events not attributes; oversized blobs; apparent secrets captured in telemetry |
| Structure | agent spans have LLM/tool children; no GenAI span references a missing parent |
| Currency | instrumentation targets a current semconv version |

Grading follows the security-floor principle: a captured secret is critical and forces an F, because it does not matter how conformant the rest of a trace is if it is leaking credentials to your backend.

## What conformance looks like

The validator ships two real OTLP traces:

```bash
uv run python specs/demo.py
```

`conformant-trace.json` is a well-instrumented agent trace -- invoke_agent to an LLM call to a tool call, all required attributes present, tokens recorded, prompt and completion on span events. It grades A. `broken-trace.json` stuffs the prompt (with an embedded API key) into an attribute and omits token usage. It grades F, and the report names each problem and its fix.

## The GenAI span types

The validator recognizes the three span kinds the conventions define, and judges only those -- an ordinary HTTP span is classified non-GenAI and left alone:

- **LLM spans** -- a direct call to a model provider (`gen_ai.request.model`, `gen_ai.system`, token usage).
- **Agent spans** -- an agent invocation / multi-step workflow (`invoke_agent`, `gen_ai.agent.name`).
- **Tool spans** -- a tool execution within an agent (`execute_tool`, `gen_ai.tool.name`).

## A note on the spec's status

The GenAI semantic conventions are still in Development upstream. This validator targets a pinned version (declared in the package) and treats it as the current target, not a permanent one. As the conventions stabilize, the rules move with them. Naming the target version rather than pretending the spec is frozen is deliberate -- the same "state your limits" discipline the rest of the portfolio follows.

## Design decisions

- [0001](./docs/adr/0001-deterministic-conformance.md) -- Conformance is deterministic; no LLM judges a trace
- [0002](./docs/adr/0002-pinned-semconv-target.md) -- The validator targets a pinned, declared semconv version

## License

Apache 2.0
