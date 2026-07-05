"""Passive MQTT subscriber that forwards observed messages to a ``TelemetryIngestor``.

Per ADR-0005 / ``cloud/telemetry_ingestor/README.md``: this subscribes to
the state, connection, and order topics and never publishes to them -
passive observer only, never a participant in the VDA 5050 exchange.
"""

import json
import logging
from collections.abc import Sequence

import paho.mqtt.client as mqtt

from telemetry_ingestor.ingestor import TelemetryIngestor

logger = logging.getLogger(__name__)

DEFAULT_MQTT_HOST = "localhost"
DEFAULT_MQTT_PORT = 1883
MQTT_SOURCE = "mqtt"


class SubscribeError(Exception):
    """Raised when the subscriber cannot connect to or subscribe on the broker."""


class MqttTelemetrySubscriber:
    """Subscribes to MQTT topics and forwards each message to a ``TelemetryIngestor``.

    Args:
        run_id: The run every observed message should be tagged with.
        ingestor: Where observed messages are forwarded via ``record_event``.
        host: Broker hostname.
        port: Broker TCP port.
        client_id: MQTT client id.
        client: Pre-built client, injected by tests. When omitted a paho
            ``Client`` (callback API v2) is created.
    """

    def __init__(
        self,
        run_id: str,
        ingestor: TelemetryIngestor,
        host: str = DEFAULT_MQTT_HOST,
        port: int = DEFAULT_MQTT_PORT,
        client_id: str = "vda5050-telemetry-ingestor",
        client: mqtt.Client | None = None,
    ) -> None:
        self._run_id = run_id
        self._ingestor = ingestor
        self._host = host
        self._port = port
        self._client = (
            client
            if client is not None
            else mqtt.Client(
                callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
                client_id=client_id,
            )
        )
        self._client.on_message = self._on_message
        self._connected = False

    def connect_and_subscribe(self, topics: Sequence[str], keepalive: int = 60) -> None:
        """Connect to the broker and subscribe to every given topic.

        Args:
            topics: Full MQTT topics to passively observe (e.g. built via
                ``order_sender.constants.build_topic`` for state/connection/
                order).
            keepalive: MQTT keepalive interval in seconds.

        Raises:
            SubscribeError: If the connection or any subscription fails.
        """
        try:
            self._client.connect(self._host, self._port, keepalive=keepalive)
        except (OSError, mqtt.WebsocketConnectionError) as exc:
            raise SubscribeError(
                f"Could not connect to MQTT broker at {self._host}:{self._port}: {exc}"
            ) from exc
        self._client.loop_start()
        self._connected = True
        for topic in topics:
            result, _ = self._client.subscribe(topic)
            if result != mqtt.MQTT_ERR_SUCCESS:
                raise SubscribeError(f"Subscribe to {topic} failed: {mqtt.error_string(result)}")
        logger.info(
            "Subscribed to MQTT telemetry topics",
            extra={"host": self._host, "port": self._port, "topics": list(topics)},
        )

    def disconnect(self) -> None:
        """Stop the network loop and disconnect from the broker."""
        self._client.loop_stop()
        self._client.disconnect()
        self._connected = False

    def _on_message(
        self, client: mqtt.Client, userdata: object, message: mqtt.MQTTMessage
    ) -> None:
        """paho-mqtt ``on_message`` callback: decode and forward to the ingestor."""
        try:
            payload = json.loads(message.payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            logger.error(
                "Could not decode MQTT telemetry payload as JSON; skipping",
                extra={"topic": message.topic},
                exc_info=True,
            )
            return
        self._ingestor.record_event(
            run_id=self._run_id, source=MQTT_SOURCE, topic=message.topic, payload=payload
        )
