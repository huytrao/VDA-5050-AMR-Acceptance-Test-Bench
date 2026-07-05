"""Full jsonschema validation of generated payloads against the vendored schemas.

Complements ``test_message_factory.py`` (which checks required-field presence and
behavior): here every generated State/Connection/Factsheet payload must satisfy
the complete vendored VDA 5050 3.0.0 schema, not just contain its required keys.

The factsheet schema carries the documented upstream trailing-comma defect (see
``specs/schemas/vda5050-3.0.0/README.md``), so this module includes a small
string-aware tolerant loader. The same logic exists in `order_sender` (VDA-001)
and `scenario_runner` (VDA-004) on their own branches — unify into one shared
module once the branches merge.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import jsonschema
import pytest

PACKAGE_ROOT = Path(__file__).resolve().parents[2]
REPOSITORY_ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(PACKAGE_ROOT))

from ros2_to_vda5050.constants import (  # noqa: E402
    CONNECTION_BROKEN,
    CONNECTION_HIBERNATING,
    CONNECTION_OFFLINE,
    CONNECTION_ONLINE,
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

SCHEMA_DIR = REPOSITORY_ROOT / "specs" / "schemas" / "vda5050-3.0.0"


def _strip_trailing_commas(text: str) -> str:
    """Remove trailing commas outside string literals from JSON text."""
    out: list[str] = []
    in_string = False
    escaped = False
    pending_comma_index: int | None = None
    for char in text:
        if in_string:
            out.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            pending_comma_index = None
            out.append(char)
            in_string = True
            continue
        if char == ",":
            pending_comma_index = len(out)
            out.append(char)
            continue
        if char in "}]" and pending_comma_index is not None:
            del out[pending_comma_index]
            pending_comma_index = None
            out.append(char)
            continue
        if not char.isspace():
            pending_comma_index = None
        out.append(char)
    return "".join(out)


def _schema_errors(message_type: str, payload: dict[str, Any]) -> list[str]:
    """Validate a payload against a vendored schema; return violation details."""
    text = (SCHEMA_DIR / f"{message_type}.schema.json").read_text(encoding="utf-8")
    try:
        schema = json.loads(text)
    except json.JSONDecodeError:
        schema = json.loads(_strip_trailing_commas(text))
    validator_cls = jsonschema.validators.validator_for(schema)
    validator_cls.check_schema(schema)
    return [
        f"{error.json_path}: {error.message}"
        for error in validator_cls(schema).iter_errors(payload)
    ]


def _factory() -> Vda5050MessageFactory:
    return Vda5050MessageFactory(AdapterIdentity("vinrobotics_sim", "AMR-SIM-001"))


def _snapshot(blocked: bool) -> RobotSnapshot:
    return RobotSnapshot(
        pose=RobotPose(x=1.0, y=2.0, theta=0.5, map_id="warehouse_map"),
        battery=BatterySnapshot(state_of_charge=72.5, charging=False, voltage=11.8),
        velocity=VelocitySnapshot(vx=0.1, vy=0.0, omega=0.2),
        obstacle=ObstacleSnapshot(blocked=blocked, nearest_range_m=0.31 if blocked else None),
        order_id="order-1",
        order_update_id=2,
        last_node_id="A",
        last_node_sequence_id=0,
    )


@pytest.mark.parametrize("blocked", [False, True])
def test_state_payload_is_schema_valid(blocked: bool) -> None:
    """State payloads (with and without blocked-path errors) satisfy the schema."""
    errors = _schema_errors("state", _factory().build_state(_snapshot(blocked)))
    assert errors == []


@pytest.mark.parametrize(
    "connection_state",
    [CONNECTION_ONLINE, CONNECTION_OFFLINE, CONNECTION_HIBERNATING, CONNECTION_BROKEN],
)
def test_connection_payload_is_schema_valid(connection_state: str) -> None:
    """Every supported connectionState value yields a schema-valid payload."""
    errors = _schema_errors("connection", _factory().build_connection(connection_state))
    assert errors == []


def test_factsheet_payload_is_schema_valid() -> None:
    """The Waffle factsheet satisfies the (trailing-comma-defective) schema."""
    errors = _schema_errors("factsheet", _factory().build_factsheet())
    assert errors == []
