"""Shared MQTT topic and protocol constants for the VDA 5050 test bench.

Topic structure follows ``specs/api-contracts.md``:
``vda5050/v3/{manufacturer}/{serialNumber}/<subtopic>``. Per ADR-0007, topic
segments are defined once here and imported everywhere else — never hardcode
topic strings in other modules.
"""

from typing import Final

PROTOCOL_VERSION: Final[str] = "3.0.0"

TOPIC_ROOT: Final[str] = "vda5050"
TOPIC_MAJOR_VERSION: Final[str] = "v3"

SUBTOPIC_ORDER: Final[str] = "order"
SUBTOPIC_INSTANT_ACTIONS: Final[str] = "instantActions"
SUBTOPIC_STATE: Final[str] = "state"
SUBTOPIC_CONNECTION: Final[str] = "connection"
SUBTOPIC_FACTSHEET: Final[str] = "factsheet"
SUBTOPIC_VISUALIZATION: Final[str] = "visualization"
SUBTOPIC_ZONE_SET: Final[str] = "zoneSet"
SUBTOPIC_RESPONSES: Final[str] = "responses"

DEFAULT_MQTT_HOST: Final[str] = "localhost"
DEFAULT_MQTT_PORT: Final[int] = 1883
DEFAULT_MQTT_QOS: Final[int] = 0


def build_topic(manufacturer: str, serial_number: str, subtopic: str) -> str:
    """Build a VDA 5050 3.0.0 MQTT topic for one robot and message type.

    Args:
        manufacturer: Robot manufacturer identifier (topic segment).
        serial_number: Robot serial number (topic segment).
        subtopic: One of the ``SUBTOPIC_*`` constants in this module.

    Returns:
        The full topic string, e.g. ``vda5050/v3/acme/amr-01/order``.

    Raises:
        ValueError: If any segment is empty or contains an MQTT wildcard or
            separator character (``+``, ``#``, ``/``).
    """
    for name, segment in (
        ("manufacturer", manufacturer),
        ("serial_number", serial_number),
        ("subtopic", subtopic),
    ):
        if not segment or any(char in segment for char in "+#/"):
            raise ValueError(
                f"Invalid MQTT topic segment {name}={segment!r}: must be "
                "non-empty and must not contain '+', '#', or '/'"
            )
    return f"{TOPIC_ROOT}/{TOPIC_MAJOR_VERSION}/{manufacturer}/{serial_number}/{subtopic}"
