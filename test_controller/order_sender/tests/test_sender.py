"""Tests for order_sender.sender."""

import json
from typing import Any

import pytest

from order_sender import mqtt_publisher, sender

NODES = [
    {
        "nodeId": "A",
        "sequenceId": 0,
        "released": True,
        "actions": [],
        "nodePosition": {"x": 0.0, "y": 0.0, "mapId": "warehouse"},
    }
]


class RecordingPublisher(mqtt_publisher.MqttPublisher):
    """Publisher double that records payloads instead of using a broker."""

    def __init__(self) -> None:
        self.published: list[tuple[str, dict[str, Any]]] = []
        self.connected = False

    def connect(self, keepalive: int = 60) -> None:
        self.connected = True

    def disconnect(self) -> None:
        self.connected = False

    def publish_json(
        self,
        topic: str,
        payload: Any,
        qos: int = 0,
        retain: bool = False,
    ) -> None:
        # Round-trip through JSON to assert the payload is serializable.
        self.published.append((topic, json.loads(json.dumps(payload))))


@pytest.fixture()
def recording_publisher() -> RecordingPublisher:
    return RecordingPublisher()


@pytest.fixture()
def order_sender_instance(
    recording_publisher: RecordingPublisher,
) -> sender.OrderSender:
    return sender.OrderSender("acme", "amr-01", publisher=recording_publisher)


def test_send_order_publishes_to_order_topic(
    order_sender_instance: sender.OrderSender,
    recording_publisher: RecordingPublisher,
) -> None:
    order_sender_instance.send_order(NODES)
    topic, _ = recording_publisher.published[0]
    assert topic == "vda5050/v3/acme/amr-01/order"


def test_send_order_returns_order_id_matching_payload(
    order_sender_instance: sender.OrderSender,
    recording_publisher: RecordingPublisher,
) -> None:
    order_id = order_sender_instance.send_order(NODES)
    _, payload = recording_publisher.published[0]
    assert payload["orderId"] == order_id


def test_send_order_update_reuses_order_id_and_increments_update_id(
    order_sender_instance: sender.OrderSender,
    recording_publisher: RecordingPublisher,
) -> None:
    order_id = order_sender_instance.send_order(NODES)
    order_sender_instance.send_order(NODES, order_id=order_id)
    _, payload = recording_publisher.published[1]
    assert (payload["orderId"], payload["orderUpdateId"]) == (order_id, 1)


def test_stale_update_override_is_published_verbatim(
    order_sender_instance: sender.OrderSender,
    recording_publisher: RecordingPublisher,
) -> None:
    order_id = order_sender_instance.send_order(NODES)
    order_sender_instance.send_order(NODES, order_id=order_id)
    order_sender_instance.send_order(NODES, order_id=order_id, order_update_id=0)
    _, payload = recording_publisher.published[2]
    assert payload["orderUpdateId"] == 0


def test_last_order_update_id_tracks_sent_orders(
    order_sender_instance: sender.OrderSender,
) -> None:
    order_id = order_sender_instance.send_order(NODES)
    order_sender_instance.send_order(NODES, order_id=order_id)
    assert order_sender_instance.last_order_update_id(order_id) == 1


def test_send_instant_action_publishes_to_instant_actions_topic(
    order_sender_instance: sender.OrderSender,
    recording_publisher: RecordingPublisher,
) -> None:
    order_sender_instance.send_instant_action({"actionType": "startPause"})
    topic, _ = recording_publisher.published[0]
    assert topic == "vda5050/v3/acme/amr-01/instantActions"


def test_send_instant_action_returns_action_id_matching_payload(
    order_sender_instance: sender.OrderSender,
    recording_publisher: RecordingPublisher,
) -> None:
    action_id = order_sender_instance.send_instant_action({"actionType": "startPause"})
    _, payload = recording_publisher.published[0]
    assert payload["actions"][0]["actionId"] == action_id


def test_send_cancel_order_builds_cancel_order_action(
    order_sender_instance: sender.OrderSender,
    recording_publisher: RecordingPublisher,
) -> None:
    order_sender_instance.send_cancel_order()
    _, payload = recording_publisher.published[0]
    assert payload["actions"][0]["actionType"] == "cancelOrder"


def test_context_manager_connects_and_disconnects_publisher(
    recording_publisher: RecordingPublisher,
) -> None:
    with sender.OrderSender("acme", "amr-01", publisher=recording_publisher):
        assert recording_publisher.connected is True
    assert recording_publisher.connected is False
