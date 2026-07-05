"""Tests for telemetry_ingestor.event_publisher."""

import pytest

from telemetry_ingestor.event_publisher import PubSubEventPublisher, TelemetryPublishError
from telemetry_ingestor.models import TelemetryEvent

EVENT = TelemetryEvent(
    run_id="run-1",
    source="mqtt",
    topic="vda5050/v3/acme/amr-01/state",
    payload={"orderId": "order-1"},
    observed_at="2026-07-05T00:00:00.000Z",
)


class _FakeFuture:
    def __init__(self, error: Exception | None = None) -> None:
        self._error = error

    def result(self, timeout: float | None = None) -> str:
        if self._error is not None:
            raise self._error
        return "message-id-1"


class RecordingPubSubClient:
    def __init__(self, future_error: Exception | None = None) -> None:
        self.calls: list[tuple[str, bytes, dict]] = []
        self._future_error = future_error

    def publish(self, topic: str, data: bytes, **attrs: str) -> _FakeFuture:
        self.calls.append((topic, data, attrs))
        return _FakeFuture(self._future_error)


def test_publish_sends_run_id_as_attribute() -> None:
    client = RecordingPubSubClient()
    publisher = PubSubEventPublisher(client, topic_path="projects/p/topics/t")

    publisher.publish(EVENT)

    topic, _, attrs = client.calls[0]
    assert topic == "projects/p/topics/t"
    assert attrs == {"runId": "run-1"}


def test_publish_encodes_event_fields_as_json() -> None:
    client = RecordingPubSubClient()
    publisher = PubSubEventPublisher(client, topic_path="projects/p/topics/t")

    publisher.publish(EVENT)

    _, data, _ = client.calls[0]
    assert b'"topic":"vda5050/v3/acme/amr-01/state"' in data


def test_publish_wraps_underlying_failure_in_telemetry_publish_error() -> None:
    client = RecordingPubSubClient(future_error=RuntimeError("broker unreachable"))
    publisher = PubSubEventPublisher(client, topic_path="projects/p/topics/t")

    with pytest.raises(TelemetryPublishError, match="broker unreachable"):
        publisher.publish(EVENT)
