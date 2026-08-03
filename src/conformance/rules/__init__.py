"""Conformance rule packs.

Each rule is a pure function from a classified Trace to a list of Findings.
Deterministic: same trace in, same findings out, in stable order. No network, no
wall-clock, no LLM. Rules are grouped by concern so a user can reason about what
each category checks. ALL_RULES is the ordered set the validator runs.
"""

from __future__ import annotations

from conformance.rules.content import CONTENT_RULES
from conformance.rules.currency import CURRENCY_RULES
from conformance.rules.required import REQUIRED_RULES
from conformance.rules.structure import STRUCTURE_RULES
from conformance.rules.tokens import TOKEN_RULES

ALL_RULES = REQUIRED_RULES + TOKEN_RULES + CONTENT_RULES + STRUCTURE_RULES + CURRENCY_RULES