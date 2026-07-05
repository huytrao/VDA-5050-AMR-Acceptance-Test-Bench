"""``TelemetryIngestor``: the public entry point for ``cloud/telemetry_ingestor``.

Implements the API from ``specs/api-contracts.md`` -> "Telemetry Ingestor":
``POST /telemetry/runs/{runId}/events`` (``record_event``) and
``GET /telemetry/runs/{runId}`` (``get_run_events``).
"""

import logging
from datetime import datetime, timezone
from typing import Any

from telemetry_ingestor.event_publisher import EventPublisher, TelemetryPublishError
from telemetry_ingestor.models import TelemetryEvent
from telemetry_ingestor.telemetry_store import TelemetryStore, TelemetryStoreError

logger = logging.getLogger(__name__)


def _utc_timestamp() -> str:
    """Return the current time as an ISO 8601 UTC string with a ``Z`` suffix."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


class TelemetryIngestor:
    """Streams observed MQTT/ROS 2 messages to Pub/Sub and a telemetry store.

    Per ADR-0005 Consequences, this must never block or slow down the live
    scenario run: publish/persist failures are logged, not raised, since a
    telemetry hiccup must not interrupt the VDA 5050 exchange it passively
    observes.

    Args:
        event_publisher: Streams each event to Google Cloud Pub/Sub.
        telemetry_store: Persists each event for later query by
            ``cloud/report_generator`` and ``cloud/gate_evaluator``.
    """

    def __init__(self, event_publisher: EventPublisher, telemetry_store: TelemetryStore) -> None:
        self._event_publisher = event_publisher
        self._telemetry_store = telemetry_store

    def record_event(
        self,
        run_id: str,
        source: str,
        topic: str,
        payload: Any,
    ) -> TelemetryEvent:
        """Record one observed message (``POST /telemetry/runs/{runId}/events``).

        Args:
            run_id: The run this event belongs to.
            source: ``"mqtt"`` or ``"ros2"``.
            topic: The topic the message was observed on.
            payload: The raw, JSON-serializable message body.

        Returns:
            The recorded ``TelemetryEvent`` (always returned, even if
            publishing or persisting it failed - see the class docstring).
        """
        event = TelemetryEvent(
            run_id=run_id,
            source=source,
            topic=topic,
            payload=payload,
            observed_at=_utc_timestamp(),
        )
        try:
            self._event_publisher.publish(event)
        except TelemetryPublishError:
            logger.error(
                "Failed to publish telemetry event; continuing (must not block the live run)",
                extra={"run_id": run_id, "topic": topic, "source": source},
                exc_info=True,
            )
        try:
            self._telemetry_store.append(event)
        except TelemetryStoreError:
            logger.error(
                "Failed to persist telemetry event; continuing (must not block the live run)",
                extra={"run_id": run_id, "topic": topic, "source": source},
                exc_info=True,
            )
        return event

    def get_run_events(self, run_id: str) -> list[TelemetryEvent]:
        """Return every event recorded for one run (``GET /telemetry/runs/{runId}``)."""
        return self._telemetry_store.get_events(run_id)
