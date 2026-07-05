"""SQLite-backed ``TelemetryStore`` — local replacement for BigQuery/GCS.

Schema (auto-created on first open):

    CREATE TABLE telemetry_events (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        run_id      TEXT    NOT NULL,
        source      TEXT    NOT NULL,
        topic       TEXT    NOT NULL,
        payload     TEXT    NOT NULL,   -- JSON-encoded
        observed_at TEXT    NOT NULL    -- ISO 8601 UTC
    );

Thread-safety: SQLite in WAL mode supports one writer + many readers
concurrently.  For the bench's usage pattern (single writer during a run,
readers after the run) this is sufficient.  A threading.Lock guards the
connection so a single ``SqliteTelemetryStore`` instance can be shared across
the ingestor and the pipeline caller safely.
"""

import json
import logging
import sqlite3
import threading
from pathlib import Path
from typing import Any

from telemetry_ingestor.models import TelemetryEvent
from telemetry_ingestor.telemetry_store import TelemetryStore, TelemetryStoreError

logger = logging.getLogger(__name__)

_DDL = """
CREATE TABLE IF NOT EXISTS telemetry_events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id      TEXT    NOT NULL,
    source      TEXT    NOT NULL,
    topic       TEXT    NOT NULL,
    payload     TEXT    NOT NULL,
    observed_at TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_telemetry_run_id ON telemetry_events (run_id);
"""


class SqliteTelemetryStore(TelemetryStore):
    """Persists telemetry events to a local SQLite database.

    Args:
        db_path: Filesystem path to the SQLite file.  Parent directories are
            created automatically.  The database is opened in WAL mode.
    """

    def __init__(self, db_path: Path) -> None:
        db_path = Path(db_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._db_path = db_path
        self._lock = threading.Lock()
        self._conn = self._open()

    # ------------------------------------------------------------------
    # TelemetryStore implementation
    # ------------------------------------------------------------------

    def append(self, event: TelemetryEvent) -> None:
        """Persist one telemetry event to the SQLite database.

        Args:
            event: The event to persist.

        Raises:
            TelemetryStoreError: If the INSERT fails.
        """
        try:
            payload_json = json.dumps(event.payload, separators=(",", ":"))
        except (TypeError, ValueError) as exc:
            raise TelemetryStoreError(
                f"Cannot serialise payload for topic {event.topic!r}: {exc}"
            ) from exc

        try:
            with self._lock:
                self._conn.execute(
                    "INSERT INTO telemetry_events"
                    " (run_id, source, topic, payload, observed_at)"
                    " VALUES (?, ?, ?, ?, ?)",
                    (event.run_id, event.source, event.topic, payload_json, event.observed_at),
                )
                self._conn.commit()
        except sqlite3.Error as exc:
            raise TelemetryStoreError(
                f"Failed to append telemetry event for run {event.run_id!r}: {exc}"
            ) from exc

        logger.debug(
            "Telemetry event persisted to SQLite",
            extra={"run_id": event.run_id, "topic": event.topic},
        )

    def get_events(self, run_id: str) -> list[TelemetryEvent]:
        """Return every event for one run, ordered by insertion time.

        Args:
            run_id: The run to fetch events for.

        Returns:
            All persisted events for ``run_id``; empty list if none.

        Raises:
            TelemetryStoreError: If the SELECT fails.
        """
        try:
            with self._lock:
                cursor = self._conn.execute(
                    "SELECT run_id, source, topic, payload, observed_at"
                    " FROM telemetry_events WHERE run_id = ? ORDER BY id ASC",
                    (run_id,),
                )
                rows = cursor.fetchall()
        except sqlite3.Error as exc:
            raise TelemetryStoreError(
                f"Failed to fetch telemetry events for run {run_id!r}: {exc}"
            ) from exc

        return [
            TelemetryEvent(
                run_id=row[0],
                source=row[1],
                topic=row[2],
                payload=_decode_payload(row[3]),
                observed_at=row[4],
            )
            for row in rows
        ]

    def close(self) -> None:
        """Close the underlying SQLite connection."""
        with self._lock:
            self._conn.close()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _open(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self._db_path), check_same_thread=False)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.executescript(_DDL)
        conn.commit()
        return conn


def _decode_payload(raw: str) -> Any:
    """Decode a JSON-encoded payload string; return raw string on failure."""
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return raw
