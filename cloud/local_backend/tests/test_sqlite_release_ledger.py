"""Tests for SqliteReleaseLedger and SqliteReleaseLedgerWriter."""

import pytest

from gate_evaluator.release_ledger import ReleaseRecord
from local_backend.sqlite_release_ledger import SqliteReleaseLedger, SqliteReleaseLedgerWriter
from report_generator.release_ledger_writer import ReleaseLedgerRecord


@pytest.fixture()
def db_path(tmp_path):
    return tmp_path / "ledger.db"


@pytest.fixture()
def writer(db_path):
    w = SqliteReleaseLedgerWriter(db_path)
    yield w
    w.close()


@pytest.fixture()
def reader(db_path):
    r = SqliteReleaseLedger(db_path)
    yield r
    r.close()


def _record(
    robot_id: str = "AMR-001",
    version: str = "v1.0.0",
    run_id: str = "run-1",
    decision: str = "PASS",
    timestamp: str = "2026-07-06T00:00:00Z",
) -> ReleaseLedgerRecord:
    return ReleaseLedgerRecord(
        robot_id=robot_id,
        software_version=version,
        run_id=run_id,
        timestamp=timestamp,
        gate_decision=decision,
    )


# ---------------------------------------------------------------------------
# Happy path
# ---------------------------------------------------------------------------


def test_get_last_pass_returns_none_when_no_records(reader):
    assert reader.get_last_pass("AMR-001") is None


def test_write_and_read_pass_record(db_path, writer, reader):
    writer.write(_record())
    result = reader.get_last_pass("AMR-001")

    assert result is not None
    assert result.software_version == "v1.0.0"
    assert result.gate_decision == "PASS"


def test_get_last_pass_ignores_fail_records(db_path, writer, reader):
    writer.write(_record(decision="FAIL", run_id="run-fail"))
    assert reader.get_last_pass("AMR-001") is None


def test_get_last_pass_returns_most_recent(db_path, writer, reader):
    writer.write(_record(version="v1.0.0", run_id="run-1", timestamp="2026-07-01T00:00:00Z"))
    writer.write(_record(version="v1.1.0", run_id="run-2", timestamp="2026-07-05T00:00:00Z"))

    result = reader.get_last_pass("AMR-001")

    assert result is not None
    assert result.software_version == "v1.1.0"


def test_get_last_pass_isolates_by_robot_id(db_path, writer, reader):
    writer.write(_record(robot_id="AMR-001", version="v1.0.0", run_id="r1"))
    writer.write(_record(robot_id="AMR-002", version="v2.0.0", run_id="r2"))

    assert reader.get_last_pass("AMR-001").software_version == "v1.0.0"
    assert reader.get_last_pass("AMR-002").software_version == "v2.0.0"


def test_write_same_run_id_replaces_row(db_path, writer, reader):
    writer.write(_record(run_id="run-1", decision="FAIL"))
    writer.write(_record(run_id="run-1", decision="PASS"))

    result = reader.get_last_pass("AMR-001")
    assert result is not None
    assert result.gate_decision == "PASS"


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------


def test_get_last_pass_only_considers_pass_even_with_later_fail(db_path, writer, reader):
    writer.write(
        _record(version="v1.0.0", run_id="r1", decision="PASS", timestamp="2026-07-01T00:00:00Z")
    )
    writer.write(
        _record(version="v2.0.0", run_id="r2", decision="FAIL", timestamp="2026-07-06T00:00:00Z")
    )

    result = reader.get_last_pass("AMR-001")
    assert result is not None
    assert result.software_version == "v1.0.0"


def test_shared_db_file_visible_across_writer_and_reader(tmp_path):
    db = tmp_path / "shared.db"
    w = SqliteReleaseLedgerWriter(db)
    r = SqliteReleaseLedger(db)

    w.write(_record())
    result = r.get_last_pass("AMR-001")

    assert result is not None
    assert result.software_version == "v1.0.0"
    w.close()
    r.close()
