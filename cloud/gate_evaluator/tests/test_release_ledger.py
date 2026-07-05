"""Tests for gate_evaluator.release_ledger."""

from gate_evaluator.release_ledger import InMemoryReleaseLedger, ReleaseRecord


def _record(
    robot_id: str, software_version: str, timestamp: str, gate_decision: str
) -> ReleaseRecord:
    return ReleaseRecord(
        robot_id=robot_id,
        software_version=software_version,
        run_id=f"run-{software_version}",
        timestamp=timestamp,
        gate_decision=gate_decision,
    )


def test_get_last_pass_returns_none_when_ledger_is_empty() -> None:
    ledger = InMemoryReleaseLedger()
    assert ledger.get_last_pass("AMR-SIM-001") is None


def test_get_last_pass_ignores_fail_records() -> None:
    ledger = InMemoryReleaseLedger(
        [_record("AMR-SIM-001", "v0.8.4", "2026-07-01T00:00:00Z", "FAIL")]
    )
    assert ledger.get_last_pass("AMR-SIM-001") is None


def test_get_last_pass_ignores_other_robots() -> None:
    ledger = InMemoryReleaseLedger(
        [_record("AMR-SIM-002", "v0.8.4", "2026-07-01T00:00:00Z", "PASS")]
    )
    assert ledger.get_last_pass("AMR-SIM-001") is None


def test_get_last_pass_returns_the_most_recent_pass_by_timestamp() -> None:
    ledger = InMemoryReleaseLedger(
        [
            _record("AMR-SIM-001", "v0.8.2", "2026-06-01T00:00:00Z", "PASS"),
            _record("AMR-SIM-001", "v0.8.3", "2026-06-15T00:00:00Z", "PASS"),
            _record("AMR-SIM-001", "v0.8.4", "2026-07-01T00:00:00Z", "FAIL"),
        ]
    )
    last_pass = ledger.get_last_pass("AMR-SIM-001")
    assert last_pass is not None
    assert last_pass.software_version == "v0.8.3"


def test_add_makes_a_new_record_visible_to_get_last_pass() -> None:
    ledger = InMemoryReleaseLedger()
    ledger.add(_record("AMR-SIM-001", "v0.9.0", "2026-07-05T00:00:00Z", "PASS"))
    last_pass = ledger.get_last_pass("AMR-SIM-001")
    assert last_pass is not None
    assert last_pass.software_version == "v0.9.0"
