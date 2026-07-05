"""Tests for report_generator.release_ledger_writer."""

from report_generator.release_ledger_writer import InMemoryReleaseLedgerWriter, ReleaseLedgerRecord


def test_write_appends_record() -> None:
    writer = InMemoryReleaseLedgerWriter()
    record = ReleaseLedgerRecord(
        robot_id="AMR-SIM-001",
        software_version="v0.8.4",
        run_id="run-1",
        timestamp="2026-07-05T00:00:00.000Z",
        gate_decision="FAIL",
    )
    writer.write(record)
    assert writer.records == [record]


def test_write_appends_multiple_records_in_order() -> None:
    writer = InMemoryReleaseLedgerWriter()
    first = ReleaseLedgerRecord("AMR-SIM-001", "v0.8.3", "run-1", "2026-07-04T00:00:00.000Z", "PASS")
    second = ReleaseLedgerRecord("AMR-SIM-001", "v0.8.4", "run-2", "2026-07-05T00:00:00.000Z", "FAIL")
    writer.write(first)
    writer.write(second)
    assert writer.records == [first, second]
