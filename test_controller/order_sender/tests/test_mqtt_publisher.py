"""Tests for order_sender.mqtt_publisher."""

import json
from typing import Any

import paho.mqtt.client as mqtt
import pytest

from order_sender import mqtt_publisher


class FakeMqttClient:
    """Minimal stand-in for paho.mqtt.client.Client."""

    def __init__(self, publish_rc: int = mqtt.MQTT_ERR_SUCCESS) -> None:
        self.publish_rc = publish_rc
        self.published: list[dict[str, Any]] = []
        self.connected_to: tuple[str, int] | None = None
        self.loop_started = False

    def connect(self, host: str, port: int, keepalive: int = 60) -> None:
        self.connected_to = (host, port)

    def disconnect(self) -> None:
        self.connected_to = None

    def loop_start(self) -> None:
        self.loop_started = True

    def loop_stop(self) -> None:
        self.loop_started = False

    def publish(
        self, topic: str, payload: str, qos: int = 0, retain: bool = False
    ) -> mqtt.MQTTMessageInfo:
        self.published.append(
            {"topic": topic, "payload": payload, "qos": qos, "retain": retain}
        )
        info = mqtt.MQTTMessageInfo(mid=len(self.published))
        info.rc = self.publish_rc
        return info


def test_publish_json_sends_compact_json_to_topic() -> None:
    fake = FakeMqttClient()
    publisher = mqtt_publisher.MqttPublisher(client=fake)
    publisher.connect()
    publisher.publish_json("vda5050/v3/acme/amr-01/order", {"orderId": "o-1"})
    assert fake.published[0]["topic"] == "vda5050/v3/acme/amr-01/order"
    assert json.loads(fake.published[0]["payload"]) == {"orderId": "o-1"}


def test_publish_json_before_connect_raises() -> None:
    publisher = mqtt_publisher.MqttPublisher(client=FakeMqttClient())
    with pytest.raises(mqtt_publisher.PublishError):
        publisher.publish_json("t", {})


def test_publish_json_raises_on_client_error() -> None:
    fake = FakeMqttClient(publish_rc=mqtt.MQTT_ERR_NO_CONN)
    publisher = mqtt_publisher.MqttPublisher(client=fake)
    publisher.connect()
    with pytest.raises(mqtt_publisher.PublishError):
        publisher.publish_json("t", {})


def test_connect_failure_raises_publish_error() -> None:
    class RefusingClient(FakeMqttClient):
        def connect(self, host: str, port: int, keepalive: int = 60) -> None:
            raise ConnectionRefusedError("refused")

    publisher = mqtt_publisher.MqttPublisher(client=RefusingClient())
    with pytest.raises(mqtt_publisher.PublishError):
        publisher.connect()


def test_disconnect_stops_loop() -> None:
    fake = FakeMqttClient()
    publisher = mqtt_publisher.MqttPublisher(client=fake)
    publisher.connect()
    publisher.disconnect()
    assert fake.loop_started is False
