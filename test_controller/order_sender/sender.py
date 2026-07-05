"""Public API of ``order_sender``, consumed by ``scenario_runner``.

Implements the internal contract from ``specs/api-contracts.md``:

    send_order(order) -> orderId
    send_instant_action(action) -> actionId

plus convenience wrappers for the instant actions the T01-T09 scenarios use
(``startPause``, ``stopPause``, ``cancelOrder``).
"""

import logging
from collections.abc import Mapping, Sequence
from typing import Any

from order_sender import constants, message_builder, mqtt_publisher

logger = logging.getLogger(__name__)


class OrderSender:
    """Builds and publishes VDA 5050 Order / InstantActions messages.

    Args:
        manufacturer: Robot manufacturer identifier (topic + header).
        serial_number: Robot serial number (topic + header).
        publisher: Connected (or connectable) MQTT publisher. Call
            ``connect()`` before sending, or use this class as a context
            manager.
        builder: Optional pre-configured message builder; a default one for
            the given robot identity is created when omitted.
    """

    def __init__(
        self,
        manufacturer: str,
        serial_number: str,
        publisher: mqtt_publisher.MqttPublisher | None = None,
        builder: message_builder.MessageBuilder | None = None,
    ) -> None:
        self._publisher = (
            publisher if publisher is not None else mqtt_publisher.MqttPublisher()
        )
        self._builder = (
            builder
            if builder is not None
            else message_builder.MessageBuilder(manufacturer, serial_number)
        )
        self._order_topic = constants.build_topic(
            manufacturer, serial_number, constants.SUBTOPIC_ORDER
        )
        self._instant_actions_topic = constants.build_topic(
            manufacturer, serial_number, constants.SUBTOPIC_INSTANT_ACTIONS
        )

    def __enter__(self) -> "OrderSender":
        """Connect the underlying MQTT publisher."""
        self._publisher.connect()
        return self

    def __exit__(self, *exc_info: object) -> None:
        """Disconnect the underlying MQTT publisher."""
        self._publisher.disconnect()

    def send_order(
        self,
        nodes: Sequence[Mapping[str, Any]],
        edges: Sequence[Mapping[str, Any]] = (),
        order_id: str | None = None,
        order_update_id: int | None = None,
    ) -> str:
        """Build, validate, and publish one Order message.

        Args:
            nodes: Scenario node definitions (see
                ``message_builder.MessageBuilder.build_order``).
            edges: Scenario edge definitions; empty for a single-node order.
            order_id: Existing order to update; omitted for a new order.
            order_update_id: Explicit override for out-of-sequence updates
                (T07); omit for normal sequencing.

        Returns:
            The ``orderId`` of the published order.

        Raises:
            message_builder.MessageValidationError: If the scenario
                definition produces a non-conformant Order.
            mqtt_publisher.PublishError: If publishing fails.
        """
        message = self._builder.build_order(
            nodes, edges, order_id=order_id, order_update_id=order_update_id
        )
        self._publisher.publish_json(self._order_topic, message)
        return message["orderId"]

    def send_instant_actions(self, actions: Sequence[Mapping[str, Any]]) -> list[str]:
        """Build, validate, and publish one InstantActions message.

        Args:
            actions: Instant action definitions; each needs at least
                ``actionType``.

        Returns:
            The ``actionId`` of every published action, in order.

        Raises:
            message_builder.MessageValidationError: If an action definition
                produces a non-conformant InstantActions message.
            mqtt_publisher.PublishError: If publishing fails.
        """
        message = self._builder.build_instant_actions(actions)
        self._publisher.publish_json(self._instant_actions_topic, message)
        return [action["actionId"] for action in message["actions"]]

    def send_instant_action(self, action: Mapping[str, Any]) -> str:
        """Publish a single instant action (``send_instant_action`` contract).

        Args:
            action: Instant action definition; needs at least ``actionType``.

        Returns:
            The ``actionId`` of the published action.
        """
        return self.send_instant_actions([action])[0]

    def send_start_pause(self) -> str:
        """Publish a ``startPause`` instant action; returns its actionId."""
        return self.send_instant_action(
            {"actionType": message_builder.ACTION_TYPE_START_PAUSE}
        )

    def send_stop_pause(self) -> str:
        """Publish a ``stopPause`` instant action; returns its actionId."""
        return self.send_instant_action(
            {"actionType": message_builder.ACTION_TYPE_STOP_PAUSE}
        )

    def send_cancel_order(self) -> str:
        """Publish a ``cancelOrder`` instant action; returns its actionId."""
        return self.send_instant_action(
            {"actionType": message_builder.ACTION_TYPE_CANCEL_ORDER}
        )

    def last_order_update_id(self, order_id: str) -> int | None:
        """Return the last sent ``orderUpdateId`` for an order (T07 helper).

        Args:
            order_id: The order to look up.

        Returns:
            The last sent update id, or None if never sent by this sender.
        """
        return self._builder.orders.last_update_id(order_id)
