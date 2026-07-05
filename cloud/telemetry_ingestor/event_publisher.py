"""Event publisher port: streams telemetry events to Google Cloud Pub/Sub.

Per ADR-0005, telemetry is streamed to Pub/Sub so persistence to BigQuery/
Cloud Storage happens downstream, decoupled from the live test run. This
module defines the port (``EventPublisher``) plus ``InMemoryEventPublisher``
(tests and local dry runs) and ``PubSubEventPublisher`` (wraps a real
``google-cloud-pubsub`` client, constructor-injected - importing this module
never creates real GCP credentials).
"""

import json
import logging
from abc import ABC, abstractmethod
from typing import Any, Protocol

from telemetry_ingestor.models import TelemetryEvent

logger = logging.getLogger(__name__)


class TelemetryPublishError(Exception):
    """Raised when a telemetry event cannot be published to Pub/Sub."""


class EventPublisher(ABC):
    """Publishes one telemetry event, tagged with its ``runId`` (ADR-0005)."""

    @abstractmethod
    def publish(self, event: TelemetryEvent) -> None:
        """Publish one event.

        Args:
            event: The telemetry event to publish.

        Raises:
            TelemetryPublishError: If the event could not be published.
        """


class InMemoryEventPublisher(EventPublisher):
    """In-memory ``EventPublisher`` for tests and local dry runs."""

    def __init__(self) -> None:
        self.published: list[TelemetryEvent] = []

    def publish(self, event: TelemetryEvent) -> None:
        self.published.append(event)


class PubSubClientProtocol(Protocol):
    """The subset of ``google.cloud.pubsub_v1.PublisherClient`` this module uses."""

    def publish(self, topic: str, data: bytes, **attrs: str) -> Any: ...


class PubSubEventPublisher(EventPublisher):
    """Publishes telemetry events to a real Google Cloud Pub/Sub topic.

    Args:
        client: A connected ``google.cloud.pubsub_v1.PublisherClient`` (or
            any object satisfying ``PubSubClientProtocol``) - injected so
            this module never constructs real GCP credentials itself.
        topic_path: Fully-qualified Pub/Sub topic path, e.g.
            ``projects/<project>/topics/<topic>``.
        publish_timeout_seconds: How long to wait for the publish future to
            resolve before treating the publish as failed.
    """

    def __init__(
        self,
        client: PubSubClientProtocol,
        topic_path: str,
        publish_timeout_seconds: float = 5.0,
    ) -> None:
        self._client = client
        self._topic_path = topic_path
        self._publish_timeout_seconds = publish_timeout_seconds

    def publish(self, event: TelemetryEvent) -> None:
        body = json.dumps(
            {
                "source": event.source,
                "topic": event.topic,
                "payload": event.payload,
                "observedAt": event.observed_at,
            },
            separators=(",", ":"),
        ).encode("utf-8")
        try:
            future = self._client.publish(self._topic_path, data=body, runId=event.run_id)
            future.result(timeout=self._publish_timeout_seconds)
        except Exception as exc:
            raise TelemetryPublishError(
                f"Failed to publish telemetry event for run {event.run_id!r} to "
                f"{self._topic_path}: {exc}"
            ) from exc
        logger.info(
            "Published telemetry event",
            extra={"run_id": event.run_id, "topic": event.topic, "source": event.source},
        )
