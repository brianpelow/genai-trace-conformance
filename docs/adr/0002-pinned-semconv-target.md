# 0002. The validator targets a pinned, declared semconv version

**Status:** Accepted

## Context

The GenAI semantic conventions are still in Development as of 2026. Attribute names and structures may change before they stabilize. A validator that silently assumed "the current spec" would drift out of sync and give confusing verdicts as the spec moved.

## Decision

The validator declares the exact semantic-convention version it targets (in the package, as TARGET_SEMCONV_VERSION). Rules are written against that version. A trace that declares an older version is flagged as lagging; the target itself is stated plainly rather than hidden.

## Consequences

**Gained:** A user knows exactly which version of the conventions their trace is being judged against. When the spec advances, updating the target and the affected rules is a deliberate, reviewable change, not a silent behavior shift.

**Accepted:** The validator is a snapshot against a moving spec. That is honest and correct for a Development-stage standard: the alternative -- pretending the spec is frozen -- would be worse. This mirrors the portfolio's practice of naming limits rather than implying completeness.

## Revision, December 2026

**What went wrong.** The package declared 1.41.0, but the rules had not moved with it. REQ001 required `gen_ai.system`, which semconv 1.37.0 renamed to `gen_ai.provider.name`. CON001 told users to put content on `gen_ai.content.*` events, which 1.37.0 replaced with the opt-in `gen_ai.input.messages`, `gen_ai.output.messages` and `gen_ai.system_instructions` attributes. A trace instrumented to the declared target would have failed the required-attribute check. The pin was stated; the rules behind it were not checked against it.

**What changed.**

- Target is 1.42.0 (June 12, 2026), the release in which the GenAI conventions moved to the semantic-conventions-genai repository and the core copies were deprecated. When this was written we could not confirm a tagged release of the new repository; its changelog showed only an Unreleased section. Re-pin when it tags one.
- REQ001 requires `gen_ai.provider.name`. DEP001 flags renamed attributes (`gen_ai.system`, `gen_ai.usage.prompt_tokens`, `gen_ai.usage.completion_tokens`).
- CON001 flags content under keys the conventions do not define. CON004 reports when the opt-in content attributes are present, so someone confirms capture is intended.
- CUR001 reads the version from the OTLP `schemaUrl`, which is how a trace declares its schema. `gen_ai.semconv.version` is kept only as a fallback hint; it is this tool's convention, not a semconv attribute.

**Guard.** A pin is a claim about the rules, so each rule change against a new target names the attribute and the release that changed it.

