"""Shared MQTT topic and protocol constants for scenario_runner.

Topic structure follows ``specs/api-contracts.md`` (VDA 5050 3.0.0 transport):
``vda5050/v3/{manufacturer}/{serialNumber}/{subtopic}``.

Note: `order_sender` (VDA-001, on its own feature branch) defines the same
constants for the publishing side. Once both branches are merged these should
be unified into one shared module — tracked in
``tasks/VDA-004-t01-order-schema-validity.md`` → Known limitations.
"""

PROTOCOL_VERSION = "3.0.0"

TOPIC_ROOT = "vda5050"
TOPIC_MAJOR_VERSION = "v3"

SUBTOPIC_ORDER = "order"
SUBTOPIC_INSTANT_ACTIONS = "instantActions"
SUBTOPIC_STATE = "state"
SUBTOPIC_CONNECTION = "connection"
SUBTOPIC_FACTSHEET = "factsheet"

DEFAULT_MQTT_HOST = "localhost"
DEFAULT_MQTT_PORT = 1883

_FORBIDDEN_SEGMENT_CHARS = ("+", "#", "/")


def build_topic(manufacturer: str, serial_number: str, subtopic: str) -> str:
    """Build a VDA 5050 MQTT topic for one robot and message subtopic.

    Args:
        manufacturer: Robot manufacturer topic segment.
        serial_number: Robot serial number topic segment.
        subtopic: Message subtopic, e.g. ``state`` or ``order``.

    Returns:
        The full topic string ``vda5050/v3/{manufacturer}/{serialNumber}/{subtopic}``.

    Raises:
        ValueError: If any segment is empty or contains an MQTT wildcard or
            separator character (``+``, ``#``, ``/``).
    """
    for name, segment in (
        ("manufacturer", manufacturer),
        ("serial_number", serial_number),
        ("subtopic", subtopic),
    ):
        if not segment:
            raise ValueError(f"topic segment '{name}' must not be empty")
        for char in _FORBIDDEN_SEGMENT_CHARS:
            if char in segment:
                raise ValueError(
                    f"topic segment '{name}' must not contain '{char}': {segment!r}"
                )
    return f"{TOPIC_ROOT}/{TOPIC_MAJOR_VERSION}/{manufacturer}/{serial_number}/{subtopic}"
