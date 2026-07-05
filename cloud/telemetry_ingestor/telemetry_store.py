"""Telemetry store port: persists events for later query.

Per ADR-0005, ``cloud/report_generator`` and ``cloud/gate_evaluator`` read
from persisted telemetry (BigQuery and/or Cloud Storage), never from the
live MQTT stream. This module defines the port (``TelemetryStore``) plus
``InMemoryTelemetryStore`` for tests and local dry runs; a real BigQuery/
Cloud Storage-backed implementation is follow-up work (needs the BigQuery
schema/dataset from ADR-0005, which does not exist yet in this repository).
"""

from abc import ABC, abstractmethod

from telemetry_ingestor.models import TelemetryEvent


class TelemetryStoreError(Exception):
    """Raised when a telemetry event cannot be persisted or queried."""


class TelemetryStore(ABC):
    """Read/write access to persisted telemetry for one or more runs."""

    @abstractmethod
    def append(self, event: TelemetryEvent) -> None:
        """Persist one telemetry event.

        Args:
            event: The event to persist.

        Raises:
            TelemetryStoreError: If the event could not be persisted.
        """

    @abstractmethod
    def get_events(self, run_id: str) -> list[TelemetryEvent]:
        """Return every event persisted for one run, in append order.

        Args:
            run_id: The run to fetch events for.

        Returns:
            Every event persisted for ``run_id``; an empty list if none.

        Raises:
            TelemetryStoreError: If the run's events could not be read.
        """


class InMemoryTelemetryStore(TelemetryStore):
    """In-memory ``TelemetryStore`` for tests and local dry runs."""

    def __init__(self) -> None:
        self._events_by_run: dict[str, list[TelemetryEvent]] = {}

    def append(self, event: TelemetryEvent) -> None:
        self._events_by_run.setdefault(event.run_id, []).append(event)

    def get_events(self, run_id: str) -> list[TelemetryEvent]:
        return list(self._events_by_run.get(run_id, []))
