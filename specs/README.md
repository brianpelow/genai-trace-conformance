# Runnable specs

Real OTLP/JSON traces, committed so the validator's claims can be checked by
running it against them.

| File | What it demonstrates |
|------|----------------------|
| `conformant-trace.json` | A well-instrumented agent trace: invoke_agent -> LLM call -> tool call, all required gen_ai.* attributes present, tokens recorded, prompt/completion on span events. Grades A. |
| `broken-trace.json` | An LLM span missing token usage, with the prompt (and an embedded secret) stuffed into an attribute. Grades F. |

Run both:

```bash
uv run python specs/demo.py
```

Or the CLI directly:

```bash
uv run genai-conformance validate specs/conformant-trace.json
uv run genai-conformance validate specs/broken-trace.json --fail-on high
```