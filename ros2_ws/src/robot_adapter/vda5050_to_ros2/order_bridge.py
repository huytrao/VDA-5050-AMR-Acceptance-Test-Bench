"""Order parsing, stale-update rejection, and Nav2 dispatch orchestration."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Protocol

from vda5050_to_ros2.events import AdapterEventStore, OrderRejection


@dataclass(frozen=True)
class NavPoseGoal:
    """A navigation goal derived from a VDA 5050 order node."""

    order_id: str
    order_update_id: int
    node_id: str
    sequence_id: int
    x: float
    y: float
    theta: float
    map_id: str | None


@dataclass(frozen=True)
class OrderHandlingResult:
    """Result of handling a VDA 5050 Order payload."""

    accepted: bool
    dispatched_goals: int
    rejection: OrderRejection | None = None


class NavGoalDispatcher(Protocol):
    """Interface for dispatching Nav2 navigation goals."""

    def dispatch_goal(self, goal: NavPoseGoal) -> None:
        """Dispatch one navigation goal."""


class Vda5050OrderBridge:
    """Translates accepted VDA 5050 Orders into sequential Nav2 goals."""

    def __init__(
        self,
        nav_goal_dispatcher: NavGoalDispatcher,
        event_store: AdapterEventStore,
    ) -> None:
        self._nav_goal_dispatcher = nav_goal_dispatcher
        self._event_store = event_store
        self._latest_order_update_ids: dict[str, int] = {}

    def handle_order_payload(self, payload: bytes | str) -> OrderHandlingResult:
        """Parse, validate, and dispatch a VDA 5050 Order payload.

        Args:
            payload: JSON Order payload received from MQTT.

        Returns:
            Acceptance result and dispatch count. Rejections are also recorded in the event store.
        """

        try:
            order = json.loads(payload.decode("utf-8") if isinstance(payload, bytes) else payload)
        except json.JSONDecodeError as exc:
            return self._reject("<unknown>", None, "invalid_json", f"Order payload is not JSON: {exc}")

        order_id = self._read_required_string(order, "orderId")
        order_update_id = self._read_required_int(order, "orderUpdateId")
        if order_id is None or order_update_id is None:
            return self._reject(
                order_id or "<unknown>",
                order_update_id,
                "missing_order_identity",
                "Order must include string orderId and integer orderUpdateId.",
            )

        latest_update_id = self._latest_order_update_ids.get(order_id)
        if latest_update_id is not None and order_update_id < latest_update_id:
            return self._reject(
                order_id,
                order_update_id,
                "stale_order_update_id",
                f"orderUpdateId {order_update_id} is older than latest accepted {latest_update_id}.",
            )

        goals_or_error = self._extract_goals(order, order_id, order_update_id)
        if isinstance(goals_or_error, OrderRejection):
            self._event_store.record_order_rejection(goals_or_error)
            return OrderHandlingResult(
                accepted=False,
                dispatched_goals=0,
                rejection=goals_or_error,
            )

        goals = goals_or_error
        self._latest_order_update_ids[order_id] = order_update_id
        for goal in goals:
            self._nav_goal_dispatcher.dispatch_goal(goal)
        return OrderHandlingResult(accepted=True, dispatched_goals=len(goals))

    def handle_instant_actions_payload(self, payload: bytes | str) -> None:
        """Accept InstantActions payloads for future action handling.

        VDA-002 only owns Order-to-Nav2 translation. The MQTT subscription is present so the
        interface shape is correct; actual pause/cancel/factsheet behavior belongs to later tasks.
        """

        _ = payload

    def _extract_goals(
        self,
        order: dict[str, Any],
        order_id: str,
        order_update_id: int,
    ) -> list[NavPoseGoal] | OrderRejection:
        nodes = order.get("nodes")
        if not isinstance(nodes, list) or not nodes:
            return OrderRejection(
                order_id=order_id,
                order_update_id=order_update_id,
                reason_code="missing_nodes",
                description="Order must include at least one node.",
            )

        goals: list[NavPoseGoal] = []
        for raw_node in sorted(nodes, key=lambda node: int(node.get("sequenceId", 0))):
            if not isinstance(raw_node, dict):
                return OrderRejection(
                    order_id=order_id,
                    order_update_id=order_update_id,
                    reason_code="invalid_node",
                    description="Every Order node must be an object.",
                )
            goal_or_error = self._node_to_goal(raw_node, order_id, order_update_id)
            if isinstance(goal_or_error, OrderRejection):
                return goal_or_error
            goals.append(goal_or_error)
        return goals

    def _node_to_goal(
        self,
        raw_node: dict[str, Any],
        order_id: str,
        order_update_id: int,
    ) -> NavPoseGoal | OrderRejection:
        node_id = self._read_required_string(raw_node, "nodeId")
        sequence_id = self._read_required_int(raw_node, "sequenceId")
        node_position = raw_node.get("nodePosition")
        if node_id is None or sequence_id is None or not isinstance(node_position, dict):
            return OrderRejection(
                order_id=order_id,
                order_update_id=order_update_id,
                reason_code="invalid_node_position",
                description="Every navigable Order node must include nodeId, sequenceId, and nodePosition.",
            )

        x = self._read_required_number(node_position, "x")
        y = self._read_required_number(node_position, "y")
        theta = self._read_optional_number(node_position, "theta", 0.0)
        if x is None or y is None or theta is None:
            return OrderRejection(
                order_id=order_id,
                order_update_id=order_update_id,
                reason_code="invalid_node_coordinates",
                description="nodePosition must include numeric x/y coordinates and optional numeric theta.",
            )

        map_id = node_position.get("mapId")
        return NavPoseGoal(
            order_id=order_id,
            order_update_id=order_update_id,
            node_id=node_id,
            sequence_id=sequence_id,
            x=x,
            y=y,
            theta=theta,
            map_id=map_id if isinstance(map_id, str) else None,
        )

    def _reject(
        self,
        order_id: str,
        order_update_id: int | None,
        reason_code: str,
        description: str,
    ) -> OrderHandlingResult:
        rejection = OrderRejection(
            order_id=order_id,
            order_update_id=order_update_id,
            reason_code=reason_code,
            description=description,
        )
        self._event_store.record_order_rejection(rejection)
        return OrderHandlingResult(accepted=False, dispatched_goals=0, rejection=rejection)

    @staticmethod
    def _read_required_string(data: dict[str, Any], key: str) -> str | None:
        value = data.get(key)
        return value if isinstance(value, str) and value else None

    @staticmethod
    def _read_required_int(data: dict[str, Any], key: str) -> int | None:
        value = data.get(key)
        return value if isinstance(value, int) and not isinstance(value, bool) else None

    @staticmethod
    def _read_required_number(data: dict[str, Any], key: str) -> float | None:
        value = data.get(key)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return float(value)
        return None

    @staticmethod
    def _read_optional_number(data: dict[str, Any], key: str, default: float) -> float | None:
        value = data.get(key, default)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return float(value)
        return None
