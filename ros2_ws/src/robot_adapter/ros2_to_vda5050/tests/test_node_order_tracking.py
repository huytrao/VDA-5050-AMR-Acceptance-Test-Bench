"""Unit tests for BUG-007 fix: ros2_to_vda5050 order tracking.

Validates that _on_order_message caches orderId / orderUpdateId correctly and
that _publish_state passes those cached values into the RobotSnapshot
(and therefore into the outgoing State payload).

These tests exercise only the pure-Python layer of the node (the helpers and
the new _on_order_message method) without requiring a live ROS 2 or MQTT
runtime.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

PACKAGE_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PACKAGE_ROOT))

from ros2_to_vda5050.node import _extract_disconnect_reason, _mqtt_reason_is_failure  # noqa: E402


# ---------------------------------------------------------------------------
# Helpers already covered by test_node_mqtt_compat.py — kept here for
# completeness so this file is self-contained.
# ---------------------------------------------------------------------------


def test_order_tracking_defaults_before_any_order_is_received() -> None:
    """State uses empty orderId and 0 orderUpdateId before an Order arrives."""
    published: list[dict[str, Any]] = []

    node = _make_test_node(published)

    node._publish_state()

    assert len(published) == 1
    state = published[0]
    assert state["orderId"] == ""
    assert state["orderUpdateId"] == 0


def test_order_tracking_updates_after_valid_order_message() -> None:
    """After _on_order_message, State echoes the new orderId and orderUpdateId."""
    published: list[dict[str, Any]] = []

    node = _make_test_node(published)
    node._on_order_message({"orderId": "order-42", "orderUpdateId": 3})

    node._publish_state()

    assert len(published) == 1
    state = published[0]
    assert state["orderId"] == "order-42"
    assert state["orderUpdateId"] == 3


def test_order_tracking_ignores_stale_update_for_same_order() -> None:
    """A stale Order must not make outgoing State regress to an older update id."""
    published: list[dict[str, Any]] = []

    node = _make_test_node(published)
    node._on_order_message({"orderId": "order-42", "orderUpdateId": 2})
    node._on_order_message({"orderId": "order-42", "orderUpdateId": 1})

    node._publish_state()

    state = published[0]
    assert state["orderId"] == "order-42"
    assert state["orderUpdateId"] == 2


def test_order_tracking_updates_to_newest_order() -> None:
    """When a second Order arrives, State reflects the latest orderId."""
    published: list[dict[str, Any]] = []

    node = _make_test_node(published)
    node._on_order_message({"orderId": "order-1", "orderUpdateId": 0})
    node._on_order_message({"orderId": "order-2", "orderUpdateId": 1})

    node._publish_state()

    state = published[0]
    assert state["orderId"] == "order-2"
    assert state["orderUpdateId"] == 1


def test_order_tracking_ignores_payload_with_non_string_order_id() -> None:
    """_on_order_message with a non-string orderId leaves cached values unchanged."""
    published: list[dict[str, Any]] = []

    node = _make_test_node(published)
    node._on_order_message({"orderId": "valid-order", "orderUpdateId": 1})
    # Bad payload: orderId is an integer.
    node._on_order_message({"orderId": 999, "orderUpdateId": 2})

    node._publish_state()

    state = published[0]
    assert state["orderId"] == "valid-order"
    assert state["orderUpdateId"] == 1


def test_order_tracking_ignores_payload_with_non_integer_update_id() -> None:
    """_on_order_message with a non-integer orderUpdateId leaves cache unchanged."""
    published: list[dict[str, Any]] = []

    node = _make_test_node(published)
    node._on_order_message({"orderId": "valid-order", "orderUpdateId": 1})
    # Bad payload: orderUpdateId is a string.
    node._on_order_message({"orderId": "other-order", "orderUpdateId": "bad"})

    node._publish_state()

    state = published[0]
    assert state["orderId"] == "valid-order"
    assert state["orderUpdateId"] == 1


def test_order_tracking_missing_fields_use_spec_defaults() -> None:
    """An Order payload without orderId / orderUpdateId falls back to spec defaults."""
    published: list[dict[str, Any]] = []

    node = _make_test_node(published)
    node._on_order_message({})  # no orderId / orderUpdateId keys

    node._publish_state()

    state = published[0]
    assert state["orderId"] == ""
    assert state["orderUpdateId"] == 0


def test_on_mqtt_message_routes_order_topic_to_order_handler() -> None:
    """_on_mqtt_message dispatches Order-topic messages to _on_order_message."""
    published: list[dict[str, Any]] = []
    node = _make_test_node(published)

    order_payload = {"orderId": "routed-order", "orderUpdateId": 5}
    fake_message = _fake_mqtt_message(
        topic="vda5050/v3/vinrobotics_sim/AMR-SIM-001/order",
        payload=order_payload,
    )

    node._on_mqtt_message(None, None, fake_message)

    assert node._active_order_id == "routed-order"
    assert node._active_order_update_id == 5


def test_on_mqtt_message_routes_instant_actions_to_factsheet_handler() -> None:
    """_on_mqtt_message triggers _publish_factsheet for factsheetRequest actions."""
    published: list[dict[str, Any]] = []
    node = _make_test_node(published)

    instant_payload = {"actions": [{"actionType": "factsheetRequest"}]}
    fake_message = _fake_mqtt_message(
        topic="vda5050/v3/vinrobotics_sim/AMR-SIM-001/instantActions",
        payload=instant_payload,
    )

    # Reset published list; _make_test_node already calls _publish_factsheet once.
    published.clear()
    node._on_mqtt_message(None, None, fake_message)

    # One factsheet message should have been emitted.
    assert any(msg.get("typeSpecification") is not None for msg in published)


def test_on_mqtt_message_ignores_malformed_json() -> None:
    """_on_mqtt_message logs and returns when the payload is not valid JSON."""
    published: list[dict[str, Any]] = []
    node = _make_test_node(published)

    fake_message = MagicMock()
    fake_message.topic = "vda5050/v3/vinrobotics_sim/AMR-SIM-001/order"
    fake_message.payload = b"not-valid-json{"

    # Should not raise; cached state must remain at defaults.
    node._on_mqtt_message(None, None, fake_message)

    assert node._active_order_id == ""
    assert node._active_order_update_id == 0


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _make_test_node(published: list[dict[str, Any]]) -> Any:
    """Construct a Ros2ToVda5050Node-like object without ROS 2 or MQTT.

    Returns a fully-initialised node whose MQTT publish calls append to
    *published* instead of hitting the broker.  The node is constructed by
    patching away every ROS 2 / paho dependency so the tests run in any
    Python environment.
    """
    from ros2_to_vda5050.constants import DEFAULT_MAP_ID
    from ros2_to_vda5050.message_factory import Vda5050MessageFactory
    from ros2_to_vda5050.models import (
        AdapterIdentity,
        BatterySnapshot,
        ObstacleSnapshot,
        RobotPose,
        VelocitySnapshot,
    )
    from ros2_to_vda5050.node import Ros2ToVda5050Node

    identity = AdapterIdentity("vinrobotics_sim", "AMR-SIM-001")

    # Build a minimal stub that has all the attributes _publish_state needs.
    node = object.__new__(Ros2ToVda5050Node)
    node._identity = identity
    node._map_id = DEFAULT_MAP_ID
    node._factory = Vda5050MessageFactory(identity)
    node._pose = RobotPose(x=0.0, y=0.0, theta=0.0, map_id=DEFAULT_MAP_ID, localized=False)
    node._battery = BatterySnapshot(state_of_charge=80.0, charging=False)
    node._velocity = VelocitySnapshot(vx=0.0, vy=0.0, omega=0.0)
    node._obstacle = ObstacleSnapshot(blocked=False)
    node._active_order_id = ""
    node._active_order_update_id = 0
    node._latest_order_update_ids = {}

    # Fake logger that silently accepts all calls.
    fake_logger = MagicMock()
    node.get_logger = lambda: fake_logger

    # Intercept MQTT publish.
    def _fake_publish_json(subtopic: str, payload: dict[str, Any], retain: bool) -> None:
        published.append(payload)

    node._publish_json = _fake_publish_json

    # Publish the initial factsheet so callers can detect it in tests.
    node._publish_factsheet()
    published.clear()

    return node


def _fake_mqtt_message(topic: str, payload: dict[str, Any]) -> Any:
    """Return a minimal MQTT message stub."""
    msg = MagicMock()
    msg.topic = topic
    msg.payload = json.dumps(payload).encode("utf-8")
    return msg
