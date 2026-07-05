"""Tests for SqliteTelemetryStore."""

import pytest

from local_backend.sqlite_telemetry_store import SqliteTelemetryStore
from telemetry_ingestor.models import TelemetryEvent
from telemetry_ingestor.telemetry_store import TelemetryStoreError


@pytest.fixture()
def store(tmp_path):
    s = SqliteTelemetryStore(tmp_path / "test.db")
    yield s
    s.close()


_SENTINEL = object()


def _event(run_id: str, topic: str = "v2/amr/state", payload=_SENTINEL) -> TelemetryEvent:
    return TelemetryEvent(
        run_id=run_id,
        source="mqtt",
        topic=topic,
        payload={"orderId": "ord-1"} if payload is _SENTINEL else payload,
        observed_at="2026-07-06T00:00:00.000Z",
    )


# ---------------------------------------------------------------------------
# Happy path
# ---------------------------------------------------------------------------


def test_append_and_retrieve_events(store):
    ev = _event("run-001")
    store.append(ev)

    events = store.get_events("run-001")

    assert len(events) == 1
    assert events[0].run_id == "run-001"
    assert events[0].topic == "v2/amr/state"
    assert events[0].payload == {"orderId": "ord-1"}


def test_get_events_returns_empty_list_for_unknown_run(store):
    assert store.get_events("no-such-run") == []


def test_events_are_ordered_by_insertion(store):
    for i in range(5):
        store.append(_event("run-002", topic=f"topic-{i}"))

    events = store.get_events("run-002")

    assert [e.topic for e in events] == [f"topic-{i}" for i in range(5)]


def test_events_are_isolated_by_run_id(store):
    store.append(_event("run-A"))
    store.append(_event("run-B"))

    assert len(store.get_events("run-A")) == 1
    assert len(store.get_events("run-B")) == 1


def test_append_nested_payload(store):
    payload = {"nested": {"list": [1, 2, 3], "flag": True}}
    store.append(_event("run-003", payload=payload))

    events = store.get_events("run-003")
    assert events[0].payload == payload


def test_append_null_payload(store):
    store.append(_event("run-004", payload=None))

    events = store.get_events("run-004")
    assert events[0].payload is None


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------


def test_db_created_in_nested_directory(tmp_path):
    nested = tmp_path / "a" / "b" / "c"
    store = SqliteTelemetryStore(nested / "bench.db")
    store.append(_event("run-x"))
    assert len(store.get_events("run-x")) == 1
    store.close()


def test_error_on_non_serialisable_payload(store):
    bad_event = TelemetryEvent(
        run_id="run-bad",
        source="mqtt",
        topic="t",
        payload=object(),  # not JSON-serialisable
        observed_at="2026-07-06T00:00:00.000Z",
    )
    with pytest.raises(TelemetryStoreError, match="Cannot serialise payload"):
        store.append(bad_event)
