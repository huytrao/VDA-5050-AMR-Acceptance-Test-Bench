"""Tests for report_generator.models."""

import pytest

from report_generator.models import AcceptanceReport, RuleOutcome

PASSING_RULE = RuleOutcome(
    rule_id="VDA-ORD-001",
    description="Order schema valid",
    test_case="T01_order_schema_validity",
    passed=True,
    evidence="",
)
FAILING_RULE = RuleOutcome(
    rule_id="VDA-STA-001",
    description="State message missing required powerSupply",
    test_case="T02_state_message_validity",
    passed=False,
    evidence="Field absent in 12/240 State messages",
)


def _report(**overrides) -> AcceptanceReport:
    fields = dict(
        standard="VDA 5050 3.0.0-aligned",
        robot_id="AMR-SIM-001",
        reference_platform="TurtleBot3 Waffle, reference platform",
        software_version="v0.8.4",
        test_environment="Gazebo warehouse",
        cloud_backend="Google Cloud",
        rule_outcomes=[PASSING_RULE, FAILING_RULE],
        decision="FAIL",
        rollback_target="v0.8.3",
    )
    fields.update(overrides)
    return AcceptanceReport(**fields)


def test_failed_rules_returns_only_failing_outcomes() -> None:
    report = _report()
    assert report.failed_rules == [FAILING_RULE]


def test_passed_rules_returns_only_passing_outcomes() -> None:
    report = _report()
    assert report.passed_rules == [PASSING_RULE]


def test_pass_report_requires_no_rollback_target() -> None:
    report = _report(rule_outcomes=[PASSING_RULE], decision="PASS", rollback_target=None)
    assert report.decision == "PASS"
    assert report.rollback_target is None


def test_pass_report_with_rollback_target_raises() -> None:
    with pytest.raises(ValueError, match="must be None when decision is PASS"):
        _report(rule_outcomes=[PASSING_RULE], decision="PASS", rollback_target="v0.8.3")


def test_fail_report_without_rollback_target_raises() -> None:
    with pytest.raises(ValueError, match="must not be None when decision is FAIL"):
        _report(decision="FAIL", rollback_target=None)


def test_invalid_decision_raises() -> None:
    with pytest.raises(ValueError, match="PASS.*FAIL"):
        _report(decision="MAYBE", rollback_target=None)
