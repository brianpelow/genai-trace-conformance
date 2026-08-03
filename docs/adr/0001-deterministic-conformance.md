# 0001. Conformance is deterministic; no LLM judges a trace

**Status:** Accepted

## Context

It is tempting to have an LLM read a trace and opine on whether it "looks well-instrumented." That would make the verdict non-reproducible, unciteable, and impossible to gate CI on -- and it would let a probabilistic model miss a missing attribute or hallucinate a problem.

## Decision

Every conformance rule is a pure function from the classified trace to findings. Span classification is deterministic, keyed off the `gen_ai.*` attributes the conventions define. The same trace always produces the same findings and the same grade.

## Consequences

**Gained:** The grade is reproducible and CI-gateable -- a team can fail a build when their agent's instrumentation regresses. Every finding points at a specific span and attribute, so it is verifiable: read the rule, read the span.

**Accepted:** The validator only knows what its rules encode. Extending coverage means adding inspectable rules, not prompting a model. That is the correct trade for a conformance tool, whose entire value is a trustworthy, explainable verdict.
