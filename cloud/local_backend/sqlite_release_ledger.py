"""SQLite-backed release ledger — local replacement for BigQuery.

Implements both ports required by the pipeline:

- ``SqliteReleaseLedger``       → ``ReleaseLedger`` (read, for gate evaluator)
- ``SqliteReleaseLedgerWriter`` → ``ReleaseLedgerWriter`` (write, for report generator)

Both use the same SQLite file and the same ``release_ledger`` table so a
single database holds the full run history across restarts — a PASS recorded
in run N is still visible to the rollback-target lookup in run N+1.

Schema (auto-created on first open):

    CREATE TABLE release_ledger (
        id               INTEGER PRIMARY KEY AUTOINCREMENT,
        robot_id         TEXT NOT NULL,
        software_version TEXT NOT NULL,
        run_id           TEXT NOT NULL UNIQUE,
        timestamp        TEXT NOT NULL,   -- ISO 8601 UTC
        gate_decision    TEXT NOT NULL    -- 'PASS' or 'FAIL'
    );
"""

import logging
import sqlite3
import threading
from pathlib import Path

from gate_evaluator.release_ledger import ReleaseLedger, ReleaseRecord
from report_generator.release_ledger_writer import ReleaseLedgerRecord, ReleaseLedgerWriter

logger = logging.getLogger(__name__)

_DDL = """
CREATE TABLE IF NOT EXISTS release_ledger (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    robot_id         TEXT NOT NULL,
    software_version TEXT NOT NULL,
    run_id           TEXT NOT NULL UNIQUE,
    timestamp        TEXT NOT NULL,
    gate_decision    TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_ledger_robot_id ON release_ledger (robot_id);
"""


def _open_db(db_path: Path) -> sqlite3.Connection:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(_DDL)
    conn.commit()
    return conn


class SqliteReleaseLedger(ReleaseLedger):
    """Read-only release ledger backed by a local SQLite database.

    Args:
        db_path: Path to the SQLite file (shared with ``SqliteReleaseLedgerWriter``).
    """

    def __init__(self, db_path: Path) -> None:
        self._lock = threading.Lock()
        self._conn = _open_db(db_path)

    def get_last_pass(self, robot_id: str) -> ReleaseRecord | None:
        """Return the most recent PASS record for one robot.

        Args:
            robot_id: The robot to look up.

        Returns:
            Most recent PASS ``ReleaseRecord`` for this robot, or ``None``.
        """
        with self._lock:
            cursor = self._conn.execute(
                "SELECT robot_id, software_version, run_id, timestamp, gate_decision"
                " FROM release_ledger"
                " WHERE robot_id = ? AND gate_decision = 'PASS'"
                " ORDER BY timestamp DESC LIMIT 1",
                (robot_id,),
            )
            row = cursor.fetchone()

        if row is None:
            logger.debug("No PASS record found in SQLite ledger", extra={"robot_id": robot_id})
            return None

        logger.debug(
            "Resolved rollback target from SQLite ledger",
            extra={"robot_id": robot_id, "software_version": row[1]},
        )
        return ReleaseRecord(
            robot_id=row[0],
            software_version=row[1],
            run_id=row[2],
            timestamp=row[3],
            gate_decision=row[4],
        )

    def close(self) -> None:
        """Close the underlying SQLite connection."""
        with self._lock:
            self._conn.close()


class SqliteReleaseLedgerWriter(ReleaseLedgerWriter):
    """Write-only release ledger backed by a local SQLite database.

    Uses INSERT OR REPLACE so that re-running a suite for the same ``run_id``
    (e.g. during a dry run) overwrites the previous row rather than raising a
    UNIQUE constraint error.

    Args:
        db_path: Path to the SQLite file (shared with ``SqliteReleaseLedger``).
    """

    def __init__(self, db_path: Path) -> None:
        self._lock = threading.Lock()
        self._conn = _open_db(db_path)

    def write(self, record: ReleaseLedgerRecord) -> None:
        """Append (or replace) one row in the release ledger.

        Args:
            record: The row to write.
        """
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO release_ledger"
                " (robot_id, software_version, run_id, timestamp, gate_decision)"
                " VALUES (?, ?, ?, ?, ?)",
                (
                    record.robot_id,
                    record.software_version,
                    record.run_id,
                    record.timestamp,
                    record.gate_decision,
                ),
            )
            self._conn.commit()

        logger.info(
            "Ledger row written to SQLite",
            extra={
                "run_id": record.run_id,
                "robot_id": record.robot_id,
                "gate_decision": record.gate_decision,
            },
        )

    def close(self) -> None:
        """Close the underlying SQLite connection."""
        with self._lock:
            self._conn.close()
