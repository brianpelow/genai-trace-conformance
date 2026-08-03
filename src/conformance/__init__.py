"""genai-trace-conformance: validate GenAI/agent OTLP traces against the semantic conventions."""

__version__ = "0.1.0"

# The GenAI semantic convention version this validator targets. The conventions
# are still in Development upstream (2026); this is the pinned, declared target,
# not a claim of permanence. See ADR 0002.
TARGET_SEMCONV_VERSION = "1.41.0"
