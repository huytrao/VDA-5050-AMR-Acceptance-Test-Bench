"""Release ledger writer port (ADR-0008).

``cloud/report_generator`` writes one row per completed run
(``robotId``, ``softwareVersion``, ``runId``, ``timestamp``, ``gateDecision``);
``cloud/gate_evaluator`` separately *reads* the same ledger to compute a
rollback recommendation (see that package's ``ReleaseLedger`` - a distinct,
read-only port; this module's port is write-only and does not import it,
since the two packages sit on different unmerged branches at the time this
was written). Neither package owns a real BigQuery-backed implementation
yet - see ``docs/release-ledger-schema.md`` for the schema this task defines.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class ReleaseLedgerRecord:
    """One row written to the release ledger after a completed run.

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


class ReleaseLedgerWriter(ABC):
    """Write access to the persisted release ledger (ADR-0008)."""

    @abstractmethod
    def write(self, record: ReleaseLedgerRecord) -> None:
        """Append one row to the release ledger.

        Args:
            record: The row to write.
        """


class InMemoryReleaseLedgerWriter(ReleaseLedgerWriter):
    """In-memory ``ReleaseLedgerWriter`` for tests and local dry runs."""

    def __init__(self) -> None:
        self.records: list[ReleaseLedgerRecord] = []

    def write(self, record: ReleaseLedgerRecord) -> None:
        self.records.append(record)
