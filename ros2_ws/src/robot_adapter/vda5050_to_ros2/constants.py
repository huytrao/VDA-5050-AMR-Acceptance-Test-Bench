"""Shared constants for the VDA 5050 to ROS 2 adapter."""

from __future__ import annotations

VDA5050_VERSION = "3.0.0"
MQTT_PROTOCOL_SEGMENT = "v3"
ORDER_TOPIC_SEGMENT = "order"
INSTANT_ACTIONS_TOPIC_SEGMENT = "instantActions"
DEFAULT_MQTT_HOST = "localhost"
DEFAULT_MQTT_PORT = 1883
DEFAULT_MANUFACTURER = "vinrobotics_demo"
DEFAULT_SERIAL_NUMBER = "AMR-SIM-001"
DEFAULT_NAV_ACTION_NAME = "navigate_to_pose"
DEFAULT_MAP_FRAME_ID = "map"
TOPIC_TEMPLATE = "vda5050/{protocol}/{manufacturer}/{serial_number}/{topic}"


def build_vda5050_topic(manufacturer: str, serial_number: str, topic: str) -> str:
    """Build a VDA 5050 MQTT topic for this adapter.

    Args:
        manufacturer: VDA 5050 manufacturer header value.
        serial_number: VDA 5050 serialNumber header value.
        topic: VDA 5050 topic segment, for example `order`.

    Returns:
        MQTT topic using the repository's VDA 5050 v3 convention.
    """

    return TOPIC_TEMPLATE.format(
        protocol=MQTT_PROTOCOL_SEGMENT,
        manufacturer=manufacturer,
        serial_number=serial_number,
        topic=topic,
    )
