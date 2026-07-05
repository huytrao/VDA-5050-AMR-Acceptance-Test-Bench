"""Tests for scenario_runner.state_listener with a fake paho client."""

import json
from typing import Any

import paho.mqtt.client as mqtt
import pytest

from scenario_runner.state_listener import MqttStateListener, StateListenerError

from .conftest import MANUFACTURER, SERIAL_NUMBER


class FakeMqttClient:
    """Stands in for paho.mqtt.client.Client in unit tests."""

    def __init__(self, subscribe_rc: int = mqtt.MQTT_ERR_SUCCESS) -> None:
        self.on_message: Any = None
        self.subscribed_topics: list[str] = []
        self.connected_to: tuple[str, int] | None = None
        self.loop_running = False
        self.disconnect_called = False
        self._subscribe_rc = subscribe_rc

    def connect(self, host: str, port: int) -> None:
        self.connected_to = (host, port)

    def subscribe(self, topic: str) -> tuple[int, int]:
        self.subscribed_topics.append(topic)
        return (self._subscribe_rc, 1)

    def loop_start(self) -> None:
        self.loop_running = True

    def loop_stop(self) -> None:
        self.loop_running = False

    def disconnect(self) -> None:
        self.disconnect_called = True

    def deliver(self, topic: str, payload: bytes) -> None:
        message = mqtt.MQTTMessage(mid=1, topic=topic.encode())
        message.payload = payload
        self.on_message(self, None, message)


def _listener(client: FakeMqttClient) -> MqttStateListener:
    return MqttStateListener(MANUFACTURER, SERIAL_NUMBER, client=client)  # type: ignore[arg-type]


def test_connect_subscribes_to_state_topic() -> None:
    client = FakeMqttClient()
    listener = _listener(client)
    listener.connect()
    assert client.subscribed_topics == [f"vda5050/v3/{MANUFACTURER}/{SERIAL_NUMBER}/state"]
    assert client.loop_running


def test_refused_subscribe_raises() -> None:
    client = FakeMqttClient(subscribe_rc=mqtt.MQTT_ERR_NO_CONN)
    with pytest.raises(StateListenerError):
        _listener(client).connect()


def test_wait_for_state_returns_delivered_payload() -> None:
    client = FakeMqttClient()
    listener = _listener(client)
    listener.connect()
    state = {"orderId": "o-1", "driving": False}
    client.deliver(listener.topic, json.dumps(state).encode())
    assert listener.wait_for_state(timeout_s=0.1) == state


def test_wait_for_state_times_out_as_none() -> None:
    client = FakeMqttClient()
    listener = _listener(client)
    listener.connect()
    assert listener.wait_for_state(timeout_s=0.01) is None


def test_non_json_payload_is_dropped() -> None:
    client = FakeMqttClient()
    listener = _listener(client)
    listener.connect()
    client.deliver(listener.topic, b"\xff not json")
    client.deliver(listener.topic, b"[1, 2, 3]")  # JSON but not an object
    assert listener.wait_for_state(timeout_s=0.01) is None


def test_context_manager_connects_and_disconnects() -> None:
    client = FakeMqttClient()
    with _listener(client) as listener:
        assert client.loop_running
        assert listener.topic in client.subscribed_topics
    assert client.disconnect_called
    assert not client.loop_running
