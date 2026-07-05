"""Applies ``standards/acceptance_criteria.yaml`` to a run's report.

Implements the ``evaluate`` API from ``specs/api-contracts.md`` ->
"Gate Evaluator": ``POST /gate/runs/{runId}/evaluate`` ->
``{decision, failedRules, rollbackTarget}``.

Per that contract and ADR-0008, decisions are read only from
``acceptance_criteria.yaml`` (T08_bad_release_detection / GATE-001) - no
pass/fail logic is hardcoded here by rule_id. GATE-001 and GATE-002 are not
evaluated as per-report checks: GATE-001 describes the aggregate decision
this module computes (any blocking rule failing -> FAIL) and GATE-002
(T09_rollback_validation) describes a re-run of this same ``evaluate()``
against the rollback target's own report, performed by the caller - not a
single-report check.
"""

import logging
from collections.abc import Mapping, Sequence
from typing import Any

from gate_evaluator.constants import (
    DECISION_FAIL,
    DECISION_PASS,
    META_CHECKS,
    NO_KNOWN_GOOD_VERSION,
    SEVERITY_BLOCKING,
)
from gate_evaluator.models import GateResult, Rule, RuleFailure
from gate_evaluator.release_ledger import ReleaseLedger

logger = logging.getLogger(__name__)

_COMPARATORS = {
    "<=": lambda actual, threshold: actual <= threshold,
    "<": lambda actual, threshold: actual < threshold,
    ">=": lambda actual, threshold: actual >= threshold,
    ">": lambda actual, threshold: actual > threshold,
    "==": lambda actual, threshold: actual == threshold,
}


def evaluate(
    report: Mapping[str, Any],
    rules: Sequence[Rule],
    release_ledger: ReleaseLedger,
) -> GateResult:
    """Evaluate one run's report against the acceptance rules.

    Args:
        report: A run's check results. Must contain ``robotId`` and a
            ``checks`` mapping from each rule's ``check`` key (e.g.
            ``order_schema_valid``, ``collision_count``) to that check's
            observed value for this run.
        rules: Rules loaded by ``rules_loader.load_rules``.
        release_ledger: Read access to the persisted release ledger, used to
            name a ``rollbackTarget`` on ``FAIL``.

    Returns:
        The gate decision, failed rules, and rollback target (see
        ``GateResult``).

    Raises:
        KeyError: If ``report`` is missing ``robotId`` or ``checks``.
    """
    robot_id = report["robotId"]
    checks = report["checks"]

    failed_rules = [
        failure
        for rule in rules
        if rule.check not in META_CHECKS
        for failure in (_evaluate_rule(rule, checks),)
        if failure is not None
    ]

    if not failed_rules:
        logger.info("Gate decision PASS", extra={"robot_id": robot_id})
        return GateResult(decision=DECISION_PASS)

    rollback_target = _resolve_rollback_target(robot_id, release_ledger)
    logger.info(
        "Gate decision FAIL",
        extra={
            "robot_id": robot_id,
            "failed_rule_ids": [failure.rule_id for failure in failed_rules],
            "rollback_target": rollback_target,
        },
    )
    return GateResult(
        decision=DECISION_FAIL,
        failed_rules=failed_rules,
        rollback_target=rollback_target,
    )


def _evaluate_rule(rule: Rule, checks: Mapping[str, Any]) -> RuleFailure | None:
    """Evaluate one rule against a report's checks; ``None`` if it passed."""
    if rule.severity != SEVERITY_BLOCKING:
        return None
    if rule.check not in checks:
        return RuleFailure(
            rule_id=rule.rule_id,
            description=rule.description,
            reason=f"No result reported for check '{rule.check}'",
        )

    actual = checks[rule.check]
    if rule.comparator is not None:
        compare = _COMPARATORS[rule.comparator]
        if not compare(actual, rule.threshold):
            return RuleFailure(
                rule_id=rule.rule_id,
                description=rule.description,
                reason=f"{rule.check}={actual!r} fails '{rule.comparator} {rule.threshold}'",
            )
        return None

    if not actual:
        return RuleFailure(
            rule_id=rule.rule_id,
            description=rule.description,
            reason=f"{rule.check}={actual!r} is not truthy",
        )
    return None


def _resolve_rollback_target(robot_id: str, release_ledger: ReleaseLedger) -> str:
    """Return the rollback target software version, or the no-known-good sentinel."""
    last_pass = release_ledger.get_last_pass(robot_id)
    if last_pass is None:
        return NO_KNOWN_GOOD_VERSION
    return last_pass.software_version
