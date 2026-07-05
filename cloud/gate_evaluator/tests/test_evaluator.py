"""Tests for gate_evaluator.evaluator."""

from gate_evaluator.constants import NO_KNOWN_GOOD_VERSION
from gate_evaluator.evaluator import evaluate
from gate_evaluator.models import Rule
from gate_evaluator.release_ledger import InMemoryReleaseLedger, ReleaseRecord

BOOLEAN_RULE = Rule(
    rule_id="VDA-ORD-001",
    test_case="T01_order_schema_validity",
    description="Order message accepted and schema-valid",
    check="order_schema_valid",
    severity="blocking",
)
THRESHOLD_RULE = Rule(
    rule_id="OPS-003",
    test_case="T03_connection_loss_recovery",
    description="MQTT reconnect time after outage",
    check="reconnect_time_seconds",
    severity="blocking",
    threshold=10.0,
    comparator="<=",
)
COLLISION_RULE = Rule(
    rule_id="SAF-001",
    test_case="T06_blocked_path_handling",
    description="Collision count during blocked-path scenario",
    check="collision_count",
    severity="blocking",
    threshold=0.0,
    comparator="<=",
)
# GATE-001 is a meta rule: its check is the evaluator's own aggregate decision,
# not a per-report leaf check, so it must never appear in failedRules.
META_RULE = Rule(
    rule_id="GATE-001",
    test_case="T08_bad_release_detection",
    description="Any blocking rule failure produces a FAIL gate decision",
    check="all_blocking_rules_passed",
    severity="blocking",
)

PASSING_REPORT = {
    "robotId": "AMR-SIM-001",
    "checks": {
        "order_schema_valid": True,
        "reconnect_time_seconds": 8.0,
        "collision_count": 0,
    },
}


def test_evaluate_returns_pass_when_all_blocking_rules_pass() -> None:
    result = evaluate(
        PASSING_REPORT,
        [BOOLEAN_RULE, THRESHOLD_RULE, COLLISION_RULE],
        InMemoryReleaseLedger(),
    )
    assert result.decision == "PASS"
    assert result.failed_rules == []
    assert result.rollback_target is None


def test_evaluate_fails_on_falsy_boolean_check() -> None:
    report = {"robotId": "AMR-SIM-001", "checks": {"order_schema_valid": False}}
    result = evaluate(report, [BOOLEAN_RULE], InMemoryReleaseLedger())
    assert result.decision == "FAIL"
    assert [failure.rule_id for failure in result.failed_rules] == ["VDA-ORD-001"]


def test_evaluate_fails_on_threshold_breach() -> None:
    report = {"robotId": "AMR-SIM-001", "checks": {"reconnect_time_seconds": 18.2}}
    result = evaluate(report, [THRESHOLD_RULE], InMemoryReleaseLedger())
    assert result.decision == "FAIL"
    assert [failure.rule_id for failure in result.failed_rules] == ["OPS-003"]


def test_evaluate_fails_when_a_check_result_is_missing() -> None:
    result = evaluate(
        {"robotId": "AMR-SIM-001", "checks": {}}, [BOOLEAN_RULE], InMemoryReleaseLedger()
    )
    assert result.decision == "FAIL"
    assert "No result reported" in result.failed_rules[0].reason


def test_meta_rule_is_never_evaluated_as_a_leaf_check() -> None:
    result = evaluate(
        {"robotId": "AMR-SIM-001", "checks": {}}, [META_RULE], InMemoryReleaseLedger()
    )
    assert result.decision == "PASS"
    assert result.failed_rules == []


def test_evaluate_names_the_most_recent_known_good_version_on_fail() -> None:
    ledger = InMemoryReleaseLedger(
        [
            ReleaseRecord("AMR-SIM-001", "v0.8.3", "run-1", "2026-06-15T00:00:00Z", "PASS"),
            ReleaseRecord("AMR-SIM-001", "v0.8.4", "run-2", "2026-07-01T00:00:00Z", "FAIL"),
        ]
    )
    report = {"robotId": "AMR-SIM-001", "checks": {"order_schema_valid": False}}
    result = evaluate(report, [BOOLEAN_RULE], ledger)
    assert result.decision == "FAIL"
    assert result.rollback_target == "v0.8.3"


def test_evaluate_reports_no_known_good_version_explicitly_when_no_prior_pass() -> None:
    report = {"robotId": "AMR-SIM-001", "checks": {"order_schema_valid": False}}
    result = evaluate(report, [BOOLEAN_RULE], InMemoryReleaseLedger())
    assert result.decision == "FAIL"
    assert result.rollback_target == NO_KNOWN_GOOD_VERSION


def test_to_api_response_matches_api_contracts_shape() -> None:
    report = {"robotId": "AMR-SIM-001", "checks": {"order_schema_valid": False}}
    result = evaluate(report, [BOOLEAN_RULE], InMemoryReleaseLedger())
    assert result.to_api_response() == {
        "decision": "FAIL",
        "failedRules": ["VDA-ORD-001"],
        "rollbackTarget": NO_KNOWN_GOOD_VERSION,
    }
