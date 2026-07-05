"""Shared fixtures: schema-valid mock VDA 5050 messages.

`ros2_to_vda5050` (the real State publisher, VDA-002 scope) does not exist
yet, so tests use a mocked State message. It is kept honest by asserting its
schema validity against the real vendored ``state.schema.json`` in
``test_validators.py`` — if the mock drifts from the schema, tests fail.
"""

from typing import Any

import pytest

MANUFACTURER = "acme_robotics"
SERIAL_NUMBER = "amr_042"
ORDER_ID = "order-t01-0001"


@pytest.fixture()
def valid_state() -> dict[str, Any]:
    """A minimal State payload satisfying state.schema.json."""
    return {
        "headerId": 7,
        "timestamp": "2026-07-05T10:00:00.000Z",
        "version": "3.0.0",
        "manufacturer": MANUFACTURER,
        "serialNumber": SERIAL_NUMBER,
        "orderId": ORDER_ID,
        "orderUpdateId": 0,
        "lastNodeId": "",
        "lastNodeSequenceId": 0,
        "nodeStates": [],
        "edgeStates": [],
        "driving": False,
        "actionStates": [],
        "instantActionStates": [],
        "powerSupply": {"stateOfCharge": 80.0, "charging": False},
        "operatingMode": "AUTOMATIC",
        "errors": [],
        "safetyState": {"activeEmergencyStop": "NONE", "fieldViolation": False},
    }
