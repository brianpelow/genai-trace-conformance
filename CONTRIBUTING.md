# Contributing

## Setup

```bash
uv sync --all-extras
uv run pytest
uv run ruff check src tests
```

## Invariants

1. **Deterministic.** Classification and rules are pure functions of the trace. No LLM, no network. See ADR 0001.
2. **Pinned target.** Rules are written against the declared TARGET_SEMCONV_VERSION. When the spec moves, update the target and rules deliberately. See ADR 0002.
3. **Judge only GenAI spans.** Non-GenAI spans are classified and left alone; do not hold an HTTP span to gen_ai rules.

## Adding a rule

Add a pure function to the right pack in `src/conformance/rules/`, return `Finding`s with a stable rule id, register it in the pack list, and add a test with a trace that triggers it and one that does not.
