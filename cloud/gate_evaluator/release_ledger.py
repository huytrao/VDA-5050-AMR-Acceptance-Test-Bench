"""Release ledger port for rollback-target lookups (ADR-0008).

``cloud/report_generator`` and the BigQuery-backed ledger it is meant to
write to (see ``adrs/ADR-0008-software-version-deployment.md`` and
``adrs/ADR-0005-telemetry-pipeline.md``) are not implemented yet in this
repository. This module defines the ledger as a small read-only interface
(``ReleaseLedger``) instead of hard-wiring the evaluator against a live
database. ``evaluator.py`` depends only on this interface;
``InMemoryReleaseLedger`` is provided for tests and for local/dry runs of the
gate evaluator ahead of the real BigQuery integration.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class ReleaseRecord:
    """One completed run's outcome, as written by ``cloud/report_generator``.

    Attributes:
        robot_id: The robot the run was performed against.
        software_version: The ``robot_adapter`` image tag under test.
        run_id: Unique identifier of the run.
        timestamp: ISO 8601 timestamp of when the run completed.
        gate_decision: ``"PASS"`` or ``"FAIL"``.
    """

    robot_id: str
    software_version: str
    run_id: str
    timestamp: str
    gate_decision: str


class ReleaseLedger(ABC):
    """Read access to the persisted release ledger (ADR-0008).

    ``cloud/gate_evaluator`` only needs the rollback-target lookup; writing
    new rows after a run is ``cloud/report_generator``'s responsibility and
    out of scope here.
    """

    @abstractmethod
    def get_last_pass(self, robot_id: str) -> ReleaseRecord | None:
        """Return the most recent ``PASS`` record for one robot.

        Args:
            robot_id: The robot to look up.

        Returns:
            The most recent (by ``timestamp``) record with
            ``gate_decision == "PASS"`` for this robot, or ``None`` if no
            such record exists.
        """


class InMemoryReleaseLedger(ReleaseLedger):
    """In-memory ``ReleaseLedger`` for tests and local dry runs.

    Args:
        records: Initial records, in any order.
    """

    def __init__(self, records: list[ReleaseRecord] | None = None) -> None:
        self._records: list[ReleaseRecord] = list(records) if records is not None else []

    def add(self, record: ReleaseRecord) -> None:
        """Append one record (e.g. simulating a previously completed run)."""
        self._records.append(record)

    def get_last_pass(self, robot_id: str) -> ReleaseRecord | None:
        passing_records = [
            record
            for record in self._records
            if record.robot_id == robot_id and record.gate_decision == "PASS"
        ]
        if not passing_records:
            return None
        return max(passing_records, key=lambda record: record.timestamp)
