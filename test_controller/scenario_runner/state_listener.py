"""MQTT listener for a robot's VDA 5050 State messages.

Subscribes to ``vda5050/v3/{manufacturer}/{serialNumber}/state`` and queues
each decoded State payload so a test case can wait for the robot's next State
message. The paho client is injectable for unit tests.
"""

import json
import logging
import queue
from typing import Any

import paho.mqtt.client as mqtt

from scenario_runner.constants import (
    DEFAULT_MQTT_HOST,
    DEFAULT_MQTT_PORT,
    SUBTOPIC_STATE,
    build_topic,
)

_LOGGER = logging.getLogger(__name__)


class StateListenerError(Exception):
    """Raised when the listener cannot connect or subscribe."""


class MqttStateListener:
    """Queues incoming VDA 5050 State messages for one robot.

    Attributes:
        topic: The state topic this listener subscribes to.
    """

    def __init__(
        self,
        manufacturer: str,
        serial_number: str,
        host: str = DEFAULT_MQTT_HOST,
        port: int = DEFAULT_MQTT_PORT,
        client: mqtt.Client | None = None,
    ) -> None:
        """Initialize the listener without connecting.

        Args:
            manufacturer: Robot manufacturer topic segment.
            serial_number: Robot serial number topic segment.
            host: MQTT broker hostname.
            port: MQTT broker port.
            client: Optional pre-built paho client (injected in tests). When
                omitted, a Client with callback API v2 is created.
        """
        self.topic = build_topic(manufacturer, serial_number, SUBTOPIC_STATE)
        self._host = host
        self._port = port
        self._states: queue.Queue[dict[str, Any]] = queue.Queue()
        self._connected = False
        if client is None:
            client = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2)
        self._client = client
        self._client.on_message = self._on_message

    def _on_message(
        self, client: mqtt.Client, userdata: Any, message: mqtt.MQTTMessage
    ) -> None:
        """Decode one incoming State payload and enqueue it.

        Non-JSON or non-object payloads are logged and dropped — a garbled
        frame must not crash the listener mid-test; the test then fails on
        timeout or on schema validation of a later frame.

        Args:
            client: The paho client (unused, required by the callback API).
            userdata: Paho userdata (unused).
            message: The raw MQTT message.
        """
        try:
            payload = json.loads(message.payload)
        except (json.JSONDecodeError, UnicodeDecodeError):
            _LOGGER.warning("dropping non-JSON payload on %s", message.topic)
            return
        if not isinstance(payload, dict):
            _LOGGER.warning("dropping non-object JSON payload on %s", message.topic)
            return
        self._states.put(payload)

    def connect(self) -> None:
        """Connect to the broker, subscribe to the state topic, start the loop.

        Raises:
            StateListenerError: If the broker is unreachable or the subscribe
                request is refused.
        """
        try:
            self._client.connect(self._host, self._port)
        except OSError as exc:
            raise StateListenerError(
                f"cannot connect to MQTT broker at {self._host}:{self._port}: {exc}"
            ) from exc
        result, _mid = self._client.subscribe(self.topic)
        if result != mqtt.MQTT_ERR_SUCCESS:
            raise StateListenerError(
                f"subscribe to {self.topic} failed with paho error code {result}"
            )
        self._client.loop_start()
        self._connected = True
        _LOGGER.info("listening for State messages on %s", self.topic)

    def disconnect(self) -> None:
        """Stop the network loop and disconnect from the broker."""
        if self._connected:
            self._client.loop_stop()
            self._client.disconnect()
            self._connected = False

    def wait_for_state(self, timeout_s: float) -> dict[str, Any] | None:
        """Block until the next State message arrives or the timeout expires.

        Args:
            timeout_s: Maximum seconds to wait.

        Returns:
            The decoded State payload, or None if no message arrived in time.
        """
        try:
            return self._states.get(timeout=timeout_s)
        except queue.Empty:
            return None

    def __enter__(self) -> "MqttStateListener":
        """Connect on context entry."""
        self.connect()
        return self

    def __exit__(self, *exc_info: object) -> None:
        """Disconnect on context exit."""
        self.disconnect()
