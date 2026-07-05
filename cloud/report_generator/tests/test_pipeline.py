"""Tests for report_generator.pipeline."""

from gate_evaluator.constants import NO_KNOWN_GOOD_VERSION
from gate_evaluator.models import Rule
from gate_evaluator.release_ledger import InMemoryReleaseLedger, ReleaseRecord

from report_generator.pipeline import AcceptanceRunInput, generate_acceptance_artifacts
from report_generator.release_ledger_writer import InMemoryReleaseLedgerWriter

RULES = [
    Rule(
        rule_id="VDA-ORD-001",
        test_case="T01_order_schema_validity",
        description="Order message accepted and schema-valid",
        check="order_schema_valid",
        severity="blocking",
    ),
    Rule(
        rule_id="OPS-003",
        test_case="T03_connection_loss_recovery",
        description="MQTT reconnect time after outage",
        check="reconnect_time_seconds",
        severity="blocking",
        threshold=10.0,
        comparator="<=",
    ),
    Rule(
        rule_id="GATE-001",
        test_case="T08_bad_release_detection",
        description="Any blocking rule failure produces a FAIL gate decision",
        check="all_blocking_rules_passed",
        severity="blocking",
    ),
]


def test_pipeline_generates_pass_report_and_writes_ledger_row() -> None:
    writer = InMemoryReleaseLedgerWriter()
    artifacts = generate_acceptance_artifacts(
        AcceptanceRunInput(
            run_id="run-pass",
            timestamp="2026-07-06T10:00:00Z",
            robot_id="AMR-SIM-001",
            software_version="v1.0.0",
            checks={"order_schema_valid": True, "reconnect_time_seconds": 4.2},
        ),
        RULES,
        InMemoryReleaseLedger(),
        writer,
    )

    assert artifacts.gate_result.decision == "PASS"
    assert artifacts.report.decision == "PASS"
    assert artifacts.report.rollback_target is None
    assert "## Result: PASS" in artifacts.markdown
    assert "AMR-SIM-001" in artifacts.html
    assert writer.records == [artifacts.ledger_record]
    assert artifacts.ledger_record.gate_decision == "PASS"


def test_pipeline_propagates_failure_rollback_target_and_evidence() -> None:
    writer = InMemoryReleaseLedgerWriter()
    ledger = InMemoryReleaseLedger(
        [
            ReleaseRecord(
                robot_id="AMR-SIM-001",
                software_version="v0.9.9",
                run_id="run-known-good",
                timestamp="2026-07-05T10:00:00Z",
                gate_decision="PASS",
            )
        ]
    )
    artifacts = generate_acceptance_artifacts(
        AcceptanceRunInput(
            run_id="run-fail",
            timestamp="2026-07-06T10:00:00Z",
            robot_id="AMR-SIM-001",
            software_version="v1.0.0",
            checks={"order_schema_valid": True, "reconnect_time_seconds": 14.5},
        ),
        RULES,
        ledger,
        writer,
    )

    failed_rules = {rule.rule_id: rule for rule in artifacts.report.failed_rules}
    assert artifacts.gate_result.decision == "FAIL"
    assert artifacts.gate_result.rollback_target == "v0.9.9"
    assert artifacts.report.rollback_target == "v0.9.9"
    assert failed_rules["OPS-003"].evidence == "reconnect_time_seconds=14.5 fails '<= 10.0'"
    assert "**Rollback target**: v0.9.9" in artifacts.markdown
    assert writer.records[0].gate_decision == "FAIL"


def test_pipeline_uses_explicit_no_known_good_sentinel() -> None:
    artifacts = generate_acceptance_artifacts(
        AcceptanceRunInput(
            run_id="run-fail",
            timestamp="2026-07-06T10:00:00Z",
            robot_id="AMR-SIM-001",
            software_version="v1.0.0",
            checks={"order_schema_valid": False, "reconnect_time_seconds": 4.2},
        ),
        RULES,
        InMemoryReleaseLedger(),
        InMemoryReleaseLedgerWriter(),
    )

    assert artifacts.report.rollback_target == NO_KNOWN_GOOD_VERSION
    assert f"**Rollback target**: {NO_KNOWN_GOOD_VERSION}" in artifacts.markdown
