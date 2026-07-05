"""Tests for telemetry_ingestor.telemetry_store."""

from telemetry_ingestor.models import TelemetryEvent
from telemetry_ingestor.telemetry_store import InMemoryTelemetryStore


def _event(run_id: str, topic: str) -> TelemetryEvent:
    return TelemetryEvent(
        run_id=run_id,
        source="mqtt",
        topic=topic,
        payload={},
        observed_at="2026-07-05T00:00:00.000Z",
    )


def test_get_events_returns_empty_list_for_unknown_run() -> None:
    store = InMemoryTelemetryStore()
    assert store.get_events("no-such-run") == []


def test_append_then_get_events_returns_in_append_order() -> None:
    store = InMemoryTelemetryStore()
    first = _event("run-1", "topic/a")
    second = _event("run-1", "topic/b")
    store.append(first)
    store.append(second)
    assert store.get_events("run-1") == [first, second]


def test_events_are_isolated_per_run() -> None:
    store = InMemoryTelemetryStore()
    store.append(_event("run-1", "topic/a"))
    store.append(_event("run-2", "topic/a"))
    assert len(store.get_events("run-1")) == 1
    assert len(store.get_events("run-2")) == 1
