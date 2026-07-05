"""Data model for one acceptance rule and one gate decision.

``Rule`` mirrors one entry of ``standards/acceptance_criteria.yaml``.
``GateResult`` mirrors the ``evaluate`` response shape from
``specs/api-contracts.md``: ``{decision, failedRules, rollbackTarget}``.
"""

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Rule:
    """One acceptance rule loaded from ``standards/acceptance_criteria.yaml``.

    Attributes:
        rule_id: Machine-readable rule identifier, e.g. ``VDA-ORD-001``.
        test_case: The T01-T09 test case this rule traces to.
        description: Human-readable description, used in reports.
        check: Key looked up in a run's report ``checks`` mapping.
        severity: Only ``"blocking"`` rules affect the gate decision today.
        threshold: Optional numeric threshold; set only alongside `comparator`.
        comparator: Optional comparator symbol (``<=``, ``<``, ``>=``, ``>``,
            ``==``), applied as ``actual <comparator> threshold``.
    """

    rule_id: str
    test_case: str
    description: str
    check: str
    severity: str
    threshold: float | None = None
    comparator: str | None = None


@dataclass(frozen=True)
class RuleFailure:
    """One failed rule, as reported in a ``GateResult``.

    Attributes:
        rule_id: The failed rule's identifier.
        description: Human-readable description, copied from the ``Rule``.
        reason: Why the rule failed (missing check result, threshold breach,
            or a falsy boolean check).
    """

    rule_id: str
    description: str
    reason: str


@dataclass(frozen=True)
class GateResult:
    """The outcome of evaluating one run's report against the acceptance rules.

    Attributes:
        decision: ``"PASS"`` or ``"FAIL"``.
        failed_rules: Every blocking rule that failed; empty when ``PASS``.
        rollback_target: On ``FAIL``, the most recent known-good
            ``softwareVersion`` for the same robot, or
            ``constants.NO_KNOWN_GOOD_VERSION`` if none exists. ``None`` on
            ``PASS`` (no rollback is needed).
    """

    decision: str
    failed_rules: list[RuleFailure] = field(default_factory=list)
    rollback_target: str | None = None

    def to_api_response(self) -> dict[str, Any]:
        """Render as the ``evaluate`` response shape from ``api-contracts.md``."""
        return {
            "decision": self.decision,
            "failedRules": [failure.rule_id for failure in self.failed_rules],
            "rollbackTarget": self.rollback_target,
        }
