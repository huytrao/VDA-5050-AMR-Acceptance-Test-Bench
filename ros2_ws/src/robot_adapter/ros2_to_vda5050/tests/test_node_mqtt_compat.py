"""Tests for ros2_to_vda5050 node MQTT compatibility helpers."""

from __future__ import annotations

import sys
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PACKAGE_ROOT))

from ros2_to_vda5050.node import (  # noqa: E402
    _extract_disconnect_reason,
    _mqtt_reason_is_failure,
)


class FakeReasonCode:
    def __init__(self, is_failure: bool) -> None:
        self.is_failure = is_failure


def test_mqtt_reason_supports_paho_v1_integer_codes() -> None:
    assert _mqtt_reason_is_failure(0) is False
    assert _mqtt_reason_is_failure(1) is True


def test_mqtt_reason_supports_paho_v2_reason_objects() -> None:
    assert _mqtt_reason_is_failure(FakeReasonCode(is_failure=False)) is False
    assert _mqtt_reason_is_failure(FakeReasonCode(is_failure=True)) is True


def test_extract_disconnect_reason_supports_paho_v1_and_v2_shapes() -> None:
    assert _extract_disconnect_reason((7,)) == 7
    assert _extract_disconnect_reason(("flags", 8, "properties")) == 8
    assert _extract_disconnect_reason(()) == 0
