"""Tests for telemetry_ingestor.ingestor."""

from telemetry_ingestor.event_publisher import (
    EventPublisher,
    InMemoryEventPublisher,
    TelemetryPublishError,
)
from telemetry_ingestor.ingestor import TelemetryIngestor
from telemetry_ingestor.models import TelemetryEvent
from telemetry_ingestor.telemetry_store import (
    InMemoryTelemetryStore,
    TelemetryStore,
    TelemetryStoreError,
)


class AlwaysFailingPublisher(EventPublisher):
    def publish(self, event: TelemetryEvent) -> None:
        raise TelemetryPublishError("simulated publish failure")


class AlwaysFailingStore(TelemetryStore):
    def append(self, event: TelemetryEvent) -> None:
        raise TelemetryStoreError("simulated store failure")

    def get_events(self, run_id: str) -> list[TelemetryEvent]:
        raise TelemetryStoreError("simulated store failure")


def test_record_event_publishes_and_persists() -> None:
    publisher = InMemoryEventPublisher()
    store = InMemoryTelemetryStore()
    ingestor = TelemetryIngestor(event_publisher=publisher, telemetry_store=store)

    event = ingestor.record_event(
        run_id="run-1", source="mqtt", topic="vda5050/v3/acme/amr-01/state", payload={"a": 1}
    )

    assert publisher.published == [event]
    assert store.get_events("run-1") == [event]


def test_get_run_events_returns_events_in_order() -> None:
    publisher = InMemoryEventPublisher()
    store = InMemoryTelemetryStore()
    ingestor = TelemetryIngestor(event_publisher=publisher, telemetry_store=store)

    first = ingestor.record_event("run-1", "mqtt", "topic/a", {"n": 1})
    second = ingestor.record_event("run-1", "mqtt", "topic/b", {"n": 2})

    assert ingestor.get_run_events("run-1") == [first, second]


def test_get_run_events_returns_empty_list_for_unknown_run() -> None:
    ingestor = TelemetryIngestor(
        event_publisher=InMemoryEventPublisher(), telemetry_store=InMemoryTelemetryStore()
    )
    assert ingestor.get_run_events("no-such-run") == []


def test_publish_failure_does_not_raise_and_still_persists() -> None:
    store = InMemoryTelemetryStore()
    ingestor = TelemetryIngestor(event_publisher=AlwaysFailingPublisher(), telemetry_store=store)

    event = ingestor.record_event("run-1", "mqtt", "topic/a", {"n": 1})

    assert store.get_events("run-1") == [event]


def test_store_failure_does_not_raise() -> None:
    ingestor = TelemetryIngestor(
        event_publisher=InMemoryEventPublisher(), telemetry_store=AlwaysFailingStore()
    )
    event = ingestor.record_event("run-1", "mqtt", "topic/a", {"n": 1})
    assert event.run_id == "run-1"


def test_events_from_different_runs_are_isolated() -> None:
    store = InMemoryTelemetryStore()
    ingestor = TelemetryIngestor(event_publisher=InMemoryEventPublisher(), telemetry_store=store)

    ingestor.record_event("run-1", "mqtt", "topic/a", {"n": 1})
    ingestor.record_event("run-2", "mqtt", "topic/a", {"n": 2})

    assert len(ingestor.get_run_events("run-1")) == 1
    assert len(ingestor.get_run_events("run-2")) == 1
