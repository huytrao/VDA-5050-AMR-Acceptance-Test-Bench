"""Tests for telemetry_ingestor.mqtt_subscriber."""

import json

import paho.mqtt.client as mqtt
import pytest

from telemetry_ingestor.event_publisher import InMemoryEventPublisher
from telemetry_ingestor.ingestor import TelemetryIngestor
from telemetry_ingestor.mqtt_subscriber import MqttTelemetrySubscriber, SubscribeError
from telemetry_ingestor.telemetry_store import InMemoryTelemetryStore


class FakeMqttClient:
    """Duck-typed stand-in for ``paho.mqtt.client.Client`` in tests."""

    def __init__(self, connect_error: Exception | None = None) -> None:
        self.on_message = None
        self.connected = False
        self.loop_running = False
        self.subscriptions: list[str] = []
        self._connect_error = connect_error

    def connect(self, host: str, port: int, keepalive: int = 60) -> None:
        if self._connect_error is not None:
            raise self._connect_error
        self.connected = True

    def loop_start(self) -> None:
        self.loop_running = True

    def loop_stop(self) -> None:
        self.loop_running = False

    def disconnect(self) -> None:
        self.connected = False

    def subscribe(self, topic: str) -> tuple[int, int]:
        self.subscriptions.append(topic)
        return (mqtt.MQTT_ERR_SUCCESS, 0)


class FakeMqttMessage:
    def __init__(self, topic: str, payload: bytes) -> None:
        self.topic = topic
        self.payload = payload


@pytest.fixture()
def ingestor() -> tuple[TelemetryIngestor, InMemoryTelemetryStore]:
    store = InMemoryTelemetryStore()
    return TelemetryIngestor(event_publisher=InMemoryEventPublisher(), telemetry_store=store), store


def test_connect_and_subscribe_subscribes_to_every_topic(ingestor) -> None:
    telemetry_ingestor, _ = ingestor
    fake_client = FakeMqttClient()
    subscriber = MqttTelemetrySubscriber(
        run_id="run-1", ingestor=telemetry_ingestor, client=fake_client
    )

    subscriber.connect_and_subscribe(["vda5050/v3/acme/amr-01/state", "vda5050/v3/acme/amr-01/order"])

    assert fake_client.connected is True
    assert fake_client.subscriptions == [
        "vda5050/v3/acme/amr-01/state",
        "vda5050/v3/acme/amr-01/order",
    ]


def test_connect_failure_raises_subscribe_error(ingestor) -> None:
    telemetry_ingestor, _ = ingestor
    fake_client = FakeMqttClient(connect_error=OSError("connection refused"))
    subscriber = MqttTelemetrySubscriber(
        run_id="run-1", ingestor=telemetry_ingestor, client=fake_client
    )

    with pytest.raises(SubscribeError, match="Could not connect"):
        subscriber.connect_and_subscribe(["vda5050/v3/acme/amr-01/state"])


def test_on_message_forwards_decoded_payload_to_ingestor(ingestor) -> None:
    telemetry_ingestor, store = ingestor
    fake_client = FakeMqttClient()
    subscriber = MqttTelemetrySubscriber(
        run_id="run-1", ingestor=telemetry_ingestor, client=fake_client
    )
    message = FakeMqttMessage(
        topic="vda5050/v3/acme/amr-01/state",
        payload=json.dumps({"orderId": "order-1"}).encode("utf-8"),
    )

    subscriber._on_message(fake_client, None, message)

    events = store.get_events("run-1")
    assert len(events) == 1
    assert events[0].topic == "vda5050/v3/acme/amr-01/state"
    assert events[0].payload == {"orderId": "order-1"}
    assert events[0].source == "mqtt"


def test_on_message_skips_undecodable_payload_without_raising(ingestor) -> None:
    telemetry_ingestor, store = ingestor
    fake_client = FakeMqttClient()
    subscriber = MqttTelemetrySubscriber(
        run_id="run-1", ingestor=telemetry_ingestor, client=fake_client
    )
    message = FakeMqttMessage(topic="vda5050/v3/acme/amr-01/state", payload=b"not-json")

    subscriber._on_message(fake_client, None, message)

    assert store.get_events("run-1") == []
