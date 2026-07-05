"""Builders for VDA 5050 3.0.0 Order and InstantActions messages.

Turns scenario-level definitions (nodes, edges, actions as plain mappings, as
loaded from the YAML files in ``ros2_ws/src/simulation/scenarios/``) into full
VDA 5050 messages: common header (``headerId``, ``timestamp``, ``version``,
``manufacturer``, ``serialNumber``) plus the message body. Every built message
is validated against the vendored normative schema before it is returned, so a
non-conformant message can never reach the wire (T01 depends on this).
"""

import itertools
import logging
import uuid
from collections.abc import Iterator, Mapping, Sequence
from datetime import datetime, timezone
from typing import Any

import jsonschema

from order_sender import constants, schema_loader

logger = logging.getLogger(__name__)

# Instant action types used by the T01-T09 scenarios.
ACTION_TYPE_START_PAUSE = "startPause"
ACTION_TYPE_STOP_PAUSE = "stopPause"
ACTION_TYPE_CANCEL_ORDER = "cancelOrder"

# The v3 instantActions schema only permits blockingType NONE.
INSTANT_ACTION_BLOCKING_TYPE = "NONE"


class MessageValidationError(Exception):
    """Raised when a built message does not conform to its VDA 5050 schema."""


def _utc_timestamp() -> str:
    """Return the current time as an ISO 8601 UTC string with a ``Z`` suffix."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


class HeaderSequencer:
    """Allocates per-topic monotonically increasing ``headerId`` values."""

    def __init__(self) -> None:
        self._counters: dict[str, Iterator[int]] = {}

    def next_header_id(self, subtopic: str) -> int:
        """Return the next ``headerId`` for one subtopic, starting at 0.

        Args:
            subtopic: The topic the message will be published on, e.g.
                ``constants.SUBTOPIC_ORDER``.

        Returns:
            The next integer in that subtopic's sequence.
        """
        counter = self._counters.setdefault(subtopic, itertools.count())
        return next(counter)


class OrderSequencer:
    """Tracks ``orderId`` / ``orderUpdateId`` sequencing across sent orders.

    A new order starts at ``orderUpdateId`` 0; each update to the same
    ``orderId`` increments it by 1. The last sent update id per order stays
    queryable so T07 (stale_order_rejection) can deliberately construct an
    out-of-sequence update later.
    """

    def __init__(self) -> None:
        self._last_update_ids: dict[str, int] = {}

    def new_order_id(self) -> str:
        """Return a fresh unique ``orderId`` (UUID4 string)."""
        return str(uuid.uuid4())

    def next_update_id(self, order_id: str) -> int:
        """Return the next ``orderUpdateId`` for an order (0 for a new order).

        Args:
            order_id: The order the update belongs to.

        Returns:
            0 if the order has never been sent, otherwise last sent id + 1.
        """
        last = self._last_update_ids.get(order_id)
        return 0 if last is None else last + 1

    def record_sent(self, order_id: str, order_update_id: int) -> None:
        """Record that an update id was sent for an order.

        Args:
            order_id: The order the update belongs to.
            order_update_id: The ``orderUpdateId`` that was published.
        """
        self._last_update_ids[order_id] = order_update_id

    def last_update_id(self, order_id: str) -> int | None:
        """Return the last sent ``orderUpdateId`` for an order.

        Args:
            order_id: The order to look up.

        Returns:
            The last sent update id, or None if the order was never sent.
        """
        return self._last_update_ids.get(order_id)


class MessageBuilder:
    """Builds schema-validated VDA 5050 messages for one robot.

    Args:
        manufacturer: Robot manufacturer identifier (header + topic segment).
        serial_number: Robot serial number (header + topic segment).
        header_sequencer: Optional shared header sequencer; a private one is
            created when omitted.
        order_sequencer: Optional shared order sequencer; a private one is
            created when omitted.
    """

    def __init__(
        self,
        manufacturer: str,
        serial_number: str,
        header_sequencer: HeaderSequencer | None = None,
        order_sequencer: OrderSequencer | None = None,
    ) -> None:
        self._manufacturer = manufacturer
        self._serial_number = serial_number
        self._headers = header_sequencer if header_sequencer is not None else HeaderSequencer()
        self.orders = order_sequencer if order_sequencer is not None else OrderSequencer()
        self._order_validator = schema_loader.make_validator("order")
        self._instant_actions_validator = schema_loader.make_validator("instantActions")

    def _header(self, subtopic: str) -> dict[str, Any]:
        """Build the common VDA 5050 header for one outgoing message."""
        return {
            "headerId": self._headers.next_header_id(subtopic),
            "timestamp": _utc_timestamp(),
            "version": constants.PROTOCOL_VERSION,
            "manufacturer": self._manufacturer,
            "serialNumber": self._serial_number,
        }

    def build_order(
        self,
        nodes: Sequence[Mapping[str, Any]],
        edges: Sequence[Mapping[str, Any]] = (),
        order_id: str | None = None,
        order_update_id: int | None = None,
    ) -> dict[str, Any]:
        """Build a schema-valid Order message from a scenario definition.

        Args:
            nodes: Node objects (``nodeId``, ``sequenceId``, ``released``,
                ``actions``, optional ``nodePosition``) as defined by the
                scenario. One node with an empty edge list is a valid order.
            edges: Edge objects connecting the nodes; empty for a
                single-node order.
            order_id: Existing order to update; a fresh ``orderId`` is
                allocated when omitted.
            order_update_id: Explicit ``orderUpdateId`` override. Omit for
                normal sequencing (0 for a new order, last + 1 for an
                update); pass a lower value deliberately for T07's stale
                update.

        Returns:
            The complete Order message, validated against
            ``order.schema.json``. Sequencing state records it as sent.

        Raises:
            MessageValidationError: If the built message does not conform to
                the normative Order schema (e.g. a malformed scenario node).
        """
        resolved_order_id = order_id if order_id is not None else self.orders.new_order_id()
        resolved_update_id = (
            order_update_id
            if order_update_id is not None
            else self.orders.next_update_id(resolved_order_id)
        )
        message: dict[str, Any] = {
            **self._header(constants.SUBTOPIC_ORDER),
            "orderId": resolved_order_id,
            "orderUpdateId": resolved_update_id,
            "nodes": [dict(node) for node in nodes],
            "edges": [dict(edge) for edge in edges],
        }
        self._validate(message, self._order_validator, "Order")
        self.orders.record_sent(resolved_order_id, resolved_update_id)
        logger.info(
            "Built Order message",
            extra={
                "order_id": resolved_order_id,
                "order_update_id": resolved_update_id,
                "node_count": len(message["nodes"]),
                "edge_count": len(message["edges"]),
            },
        )
        return message

    def build_instant_actions(
        self, actions: Sequence[Mapping[str, Any]]
    ) -> dict[str, Any]:
        """Build a schema-valid InstantActions message.

        Args:
            actions: Action objects; each needs at least ``actionType``.
                ``actionId`` (UUID4) and ``blockingType`` (``NONE``, the only
                value the v3 schema permits) are filled in when missing.

        Returns:
            The complete InstantActions message, validated against
            ``instantActions.schema.json``.

        Raises:
            MessageValidationError: If the built message does not conform to
                the normative InstantActions schema.
        """
        completed_actions = []
        for action in actions:
            completed = dict(action)
            completed.setdefault("actionId", str(uuid.uuid4()))
            completed.setdefault("blockingType", INSTANT_ACTION_BLOCKING_TYPE)
            completed_actions.append(completed)
        message: dict[str, Any] = {
            **self._header(constants.SUBTOPIC_INSTANT_ACTIONS),
            "actions": completed_actions,
        }
        self._validate(message, self._instant_actions_validator, "InstantActions")
        logger.info(
            "Built InstantActions message",
            extra={
                "action_types": [action["actionType"] for action in completed_actions],
                "action_ids": [action["actionId"] for action in completed_actions],
            },
        )
        return message

    @staticmethod
    def _validate(
        message: Mapping[str, Any],
        validator: jsonschema.protocols.Validator,
        message_type: str,
    ) -> None:
        """Validate a built message, raising with all schema errors listed."""
        errors = sorted(validator.iter_errors(message), key=lambda err: err.json_path)
        if errors:
            details = "; ".join(f"{err.json_path}: {err.message}" for err in errors)
            raise MessageValidationError(
                f"Built {message_type} message violates the VDA 5050 "
                f"{schema_loader.SCHEMA_VERSION} schema: {details}"
            )
