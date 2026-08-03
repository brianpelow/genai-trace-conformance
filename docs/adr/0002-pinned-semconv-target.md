# 0002. The validator targets a pinned, declared semconv version

**Status:** Accepted

## Context

The GenAI semantic conventions are still in Development as of 2026. Attribute names and structures may change before they stabilize. A validator that silently assumed "the current spec" would drift out of sync and give confusing verdicts as the spec moved.

## Decision

The validator declares the exact semantic-convention version it targets (in the package, as TARGET_SEMCONV_VERSION). Rules are written against that version. A trace that declares an older version is flagged as lagging; the target itself is stated plainly rather than hidden.

## Consequences

**Gained:** A user knows exactly which version of the conventions their trace is being judged against. When the spec advances, updating the target and the affected rules is a deliberate, reviewable change, not a silent behavior shift.

**Accepted:** The validator is a snapshot against a moving spec. That is honest and correct for a Development-stage standard: the alternative -- pretending the spec is frozen -- would be worse. This mirrors the portfolio's practice of naming limits rather than implying completeness.
