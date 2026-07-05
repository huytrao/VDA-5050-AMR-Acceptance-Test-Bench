"""Tests for VDA 5050 Order to Nav2 goal translation."""

from __future__ import annotations

import json

from vda5050_to_ros2.events import AdapterEventStore
from vda5050_to_ros2.order_bridge import NavPoseGoal, Vda5050OrderBridge


class MockNavGoalDispatcher:
    """Captures Nav2 goals without requiring a live Nav2 action server."""

    def __init__(self) -> None:
        self.goals: list[NavPoseGoal] = []

    def dispatch_goal(self, goal: NavPoseGoal) -> None:
        """Store one dispatched goal."""

        self.goals.append(goal)


def _order_payload(order_update_id: int, node_sequence_ids: list[int] | None = None) -> str:
    sequence_ids = node_sequence_ids or [0, 2, 4]
    nodes = [
        {
            "nodeId": f"N{sequence_id}",
            "sequenceId": sequence_id,
            "released": True,
            "nodePosition": {
                "x": float(sequence_id),
                "y": float(sequence_id + 1),
                "theta": 1.57,
                "mapId": "warehouse_map",
            },
            "actions": [],
        }
        for sequence_id in sequence_ids
    ]
    return json.dumps(
        {
            "headerId": 1,
            "timestamp": "2026-07-05T00:00:00Z",
            "version": "3.0.0",
            "manufacturer": "vinrobotics_demo",
            "serialNumber": "AMR-SIM-001",
            "orderId": "ORDER-001",
            "orderUpdateId": order_update_id,
            "nodes": nodes,
            "edges": [],
        },
    )


def test_order_nodes_are_dispatched_as_nav_goals_in_sequence() -> None:
    event_store = AdapterEventStore()
    dispatcher = MockNavGoalDispatcher()
    bridge = Vda5050OrderBridge(dispatcher, event_store)

    result = bridge.handle_order_payload(_order_payload(order_update_id=3, node_sequence_ids=[4, 0, 2]))

    assert result.accepted is True
    assert result.dispatched_goals == 3
    assert [goal.sequence_id for goal in dispatcher.goals] == [0, 2, 4]
    assert dispatcher.goals[0].x == 0.0
    assert dispatcher.goals[0].map_id == "warehouse_map"
    assert event_store.list_order_rejections() == []


def test_stale_order_update_id_is_rejected_without_dispatch() -> None:
    event_store = AdapterEventStore()
    dispatcher = MockNavGoalDispatcher()
    bridge = Vda5050OrderBridge(dispatcher, event_store)

    accepted_result = bridge.handle_order_payload(_order_payload(order_update_id=5))
    stale_result = bridge.handle_order_payload(_order_payload(order_update_id=4))

    assert accepted_result.accepted is True
    assert stale_result.accepted is False
    assert stale_result.rejection is not None
    assert stale_result.rejection.reason_code == "stale_order_update_id"
    assert len(dispatcher.goals) == 3
    assert event_store.list_order_rejections() == [stale_result.rejection]


def test_invalid_node_position_is_recorded_for_state_error_handoff() -> None:
    event_store = AdapterEventStore()
    dispatcher = MockNavGoalDispatcher()
    bridge = Vda5050OrderBridge(dispatcher, event_store)
    payload = json.loads(_order_payload(order_update_id=1))
    payload["nodes"][0].pop("nodePosition")

    result = bridge.handle_order_payload(json.dumps(payload))

    assert result.accepted is False
    assert result.rejection is not None
    assert result.rejection.reason_code == "invalid_node_position"
    assert dispatcher.goals == []
    assert event_store.drain_order_rejections() == [result.rejection]
