"""Static/mock tests for ROS 2 to VDA 5050 message payloads."""

from __future__ import annotations

import json
import sys
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parents[2]
REPOSITORY_ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(PACKAGE_ROOT))

from ros2_to_vda5050.constants import (  # noqa: E402
    CONNECTION_BROKEN,
    CONNECTION_HIBERNATING,
    CONNECTION_OFFLINE,
    CONNECTION_ONLINE,
    ERROR_TYPE_BLOCKED_PATH,
)
from ros2_to_vda5050.message_factory import Vda5050MessageFactory  # noqa: E402
from ros2_to_vda5050.models import (  # noqa: E402
    AdapterIdentity,
    BatterySnapshot,
    ObstacleSnapshot,
    RobotPose,
    RobotSnapshot,
    VelocitySnapshot,
)


def test_state_payload_contains_t02_required_fields_and_blocked_path_error() -> None:
    """State messages include T02 fields and report scan obstacles as errors."""

    factory = Vda5050MessageFactory(AdapterIdentity("vinrobotics_sim", "AMR-SIM-001"))
    payload = factory.build_state(
        RobotSnapshot(
            pose=RobotPose(x=1.0, y=2.0, theta=0.5, map_id="warehouse_map"),
            battery=BatterySnapshot(state_of_charge=72.5, charging=False, voltage=11.8),
            velocity=VelocitySnapshot(vx=0.1, vy=0.0, omega=0.2),
            obstacle=ObstacleSnapshot(blocked=True, nearest_range_m=0.31),
            order_id="order-1",
            order_update_id=2,
            last_node_id="A",
            last_node_sequence_id=0,
        )
    )

    required_fields = _schema_required_fields("state.schema.json")
    for field_name in required_fields:
        assert field_name in payload

    for field_name in [
        "powerSupply",
        "mobileRobotPosition",
        "instantActionStates",
        "operatingMode",
        "safetyState",
    ]:
        assert field_name in payload

    assert payload["driving"] is True
    assert payload["powerSupply"]["stateOfCharge"] == 72.5
    assert payload["mobileRobotPosition"]["localized"] is True
    assert payload["safetyState"]["fieldViolation"] is True
    assert payload["errors"][0]["errorType"] == ERROR_TYPE_BLOCKED_PATH


def test_connection_payload_accepts_all_t03_states() -> None:
    """Connection messages cover ONLINE/OFFLINE/HIBERNATING/CONNECTION_BROKEN."""

    factory = Vda5050MessageFactory(AdapterIdentity("vinrobotics_sim", "AMR-SIM-001"))
    allowed_states = {CONNECTION_ONLINE, CONNECTION_OFFLINE, CONNECTION_HIBERNATING, CONNECTION_BROKEN}

    for state in allowed_states:
        payload = factory.build_connection(state)
        assert payload["connectionState"] in allowed_states

    required_fields = _schema_required_fields("connection.schema.json")
    for field_name in required_fields:
        assert field_name in payload


def test_factsheet_payload_declares_differential_kinematics_and_placeholder_load() -> None:
    """Factsheet exposes T04 fields and calls out the Waffle load placeholder."""

    factory = Vda5050MessageFactory(AdapterIdentity("vinrobotics_sim", "AMR-SIM-001"))
    payload = factory.build_factsheet()

    for field_name in [
        "typeSpecification",
        "physicalParameters",
        "protocolLimits",
        "protocolFeatures",
        "mobileRobotGeometry",
        "loadSpecification",
    ]:
        assert field_name in payload

    type_specification = payload["typeSpecification"]
    assert type_specification["mobileRobotKinematic"] == "DIFFERENTIAL"
    assert type_specification["mobileRobotKinematics"] == "DIFFERENTIAL"
    assert type_specification["maximumLoadMass"] == 0.0
    action = payload["protocolFeatures"]["mobileRobotActions"][0]
    assert action["actionScopes"] == ["INSTANT"]
    assert action["pauseAllowed"] == "false"
    assert action["cancelAllowed"] == "false"
    assert payload["loadSpecification"]["loadPositions"] == []
    assert "Placeholder only" in payload["loadSpecification"]["loadSets"][0]["description"]


def _schema_required_fields(schema_name: str) -> list[str]:
    schema_path = REPOSITORY_ROOT / "specs" / "schemas" / "vda5050-3.0.0" / schema_name
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    return list(schema["required"])
