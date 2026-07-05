"""Thin MQTT publishing wrapper around paho-mqtt for the test bench.

Owns broker connection lifecycle and JSON serialization so the message
builders stay transport-free. The broker is the local Mosquitto from
``docker-compose.yml`` (ADR-0011); TLS/auth is an explicit MVP scope cut
(ADR-0002), so this connects plaintext.
"""

import json
import logging
from typing import Any, Mapping

import paho.mqtt.client as mqtt

from order_sender import constants

logger = logging.getLogger(__name__)


class PublishError(Exception):
    """Raised when a message cannot be handed to the broker."""


class MqttPublisher:
    """Publishes JSON payloads to an MQTT broker.

    Args:
        host: Broker hostname.
        port: Broker TCP port.
        client_id: MQTT client id; also used in broker logs.
        client: Pre-built client, injected by tests. When omitted a
            paho ``Client`` (callback API v2) is created.
    """

    def __init__(
        self,
        host: str = constants.DEFAULT_MQTT_HOST,
        port: int = constants.DEFAULT_MQTT_PORT,
        client_id: str = "vda5050-order-sender",
        client: mqtt.Client | None = None,
    ) -> None:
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
        self._connected = False

    def connect(self, keepalive: int = 60) -> None:
        """Connect to the broker and start the network loop.

        Args:
            keepalive: MQTT keepalive interval in seconds.

        Raises:
            PublishError: If the TCP/MQTT connection attempt fails.
        """
        try:
            self._client.connect(self._host, self._port, keepalive=keepalive)
        except (OSError, mqtt.WebsocketConnectionError) as exc:
            raise PublishError(
                f"Could not connect to MQTT broker at {self._host}:{self._port}: {exc}"
            ) from exc
        self._client.loop_start()
        self._connected = True
        logger.info(
            "Connected to MQTT broker", extra={"host": self._host, "port": self._port}
        )

    def disconnect(self) -> None:
        """Stop the network loop and disconnect from the broker."""
        self._client.loop_stop()
        self._client.disconnect()
        self._connected = False
        logger.info(
            "Disconnected from MQTT broker", extra={"host": self._host, "port": self._port}
        )

    def publish_json(
        self,
        topic: str,
        payload: Mapping[str, Any],
        qos: int = constants.DEFAULT_MQTT_QOS,
        retain: bool = False,
    ) -> None:
        """Serialize a payload to JSON and publish it.

        Args:
            topic: Full MQTT topic (see ``constants.build_topic``).
            payload: JSON-serializable message body.
            qos: MQTT quality-of-service level (0, 1, or 2).
            retain: Whether the broker should retain the message. Orders and
                InstantActions are not retained per the VDA 5050 contract.

        Raises:
            PublishError: If ``connect`` was not called first or the client
                rejects the publish (e.g. broker unreachable, payload too
                large).
        """
        if not self._connected:
            raise PublishError("publish_json called before connect()")
        body = json.dumps(payload, separators=(",", ":"))
        result = self._client.publish(topic, body, qos=qos, retain=retain)
        if result.rc != mqtt.MQTT_ERR_SUCCESS:
            raise PublishError(
                f"Publish to {topic} failed: {mqtt.error_string(result.rc)}"
            )
        logger.info(
            "Published message",
            extra={"topic": topic, "qos": qos, "bytes": len(body)},
        )
