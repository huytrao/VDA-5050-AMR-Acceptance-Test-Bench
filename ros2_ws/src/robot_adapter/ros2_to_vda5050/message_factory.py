"""Build VDA 5050 messages from ROS-derived robot snapshots."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from ros2_to_vda5050.constants import (
    ERROR_LEVEL_WARNING,
    ERROR_TYPE_BLOCKED_PATH,
    PROTOCOL_VERSION,
)
from ros2_to_vda5050.models import AdapterIdentity, RobotSnapshot


class Vda5050MessageFactory:
    """Creates VDA 5050 State, Connection, and Factsheet payloads.

    The factory is intentionally free of ROS 2 and MQTT dependencies so schema-level behavior can
    be tested with plain pytest in environments that do not have Gazebo or ROS 2 installed.
    """

    def __init__(self, identity: AdapterIdentity) -> None:
        """Initialize the factory.

        Args:
            identity: Manufacturer and serial number used in all outgoing messages.
        """

        self._identity = identity
        self._header_ids = {
            "state": 0,
            "connection": 0,
            "factsheet": 0,
        }

    def build_state(self, snapshot: RobotSnapshot) -> dict[str, Any]:
        """Build a VDA 5050 State payload from the latest robot snapshot.

        Args:
            snapshot: ROS-derived robot state.

        Returns:
            Schema-shaped VDA 5050 State dictionary.
        """

        errors = []
        if snapshot.obstacle.blocked:
            errors.append(
                {
                    "errorType": ERROR_TYPE_BLOCKED_PATH,
                    "errorReferences": [
                        {
                            "referenceKey": "nearestRangeMeters",
                            "referenceValue": (
                                "unknown"
                                if snapshot.obstacle.nearest_range_m is None
                                else f"{snapshot.obstacle.nearest_range_m:.3f}"
                            ),
                        }
                    ],
                    "errorDescription": "Laser scan reports an obstacle inside the blocked-path threshold.",
                    "errorHint": "Stop or replan before continuing the active route.",
                    "errorLevel": ERROR_LEVEL_WARNING,
                }
            )

        return {
            **self._header("state"),
            "orderId": snapshot.order_id,
            "orderUpdateId": snapshot.order_update_id,
            "lastNodeId": snapshot.last_node_id,
            "lastNodeSequenceId": snapshot.last_node_sequence_id,
            "nodeStates": [],
            "edgeStates": [],
            "mobileRobotPosition": {
                "x": snapshot.pose.x,
                "y": snapshot.pose.y,
                "theta": snapshot.pose.theta,
                "mapId": snapshot.pose.map_id,
                "localized": snapshot.pose.localized,
            },
            "velocity": {
                "vx": snapshot.velocity.vx,
                "vy": snapshot.velocity.vy,
                "omega": snapshot.velocity.omega,
            },
            "driving": self._is_driving(snapshot),
            "paused": False,
            "newBaseRequest": False,
            "actionStates": [],
            "instantActionStates": [],
            "powerSupply": {
                "stateOfCharge": self._bounded_percentage(snapshot.battery.state_of_charge),
                "charging": snapshot.battery.charging,
                **self._optional_number("batteryVoltage", snapshot.battery.voltage),
                **self._optional_number("batteryCurrent", snapshot.battery.current),
            },
            "operatingMode": snapshot.operating_mode,
            "errors": errors,
            "safetyState": {
                "activeEmergencyStop": "NONE",
                "fieldViolation": snapshot.obstacle.blocked,
            },
        }

    def build_connection(self, connection_state: str) -> dict[str, Any]:
        """Build a VDA 5050 Connection payload.

        Args:
            connection_state: One of ONLINE, OFFLINE, HIBERNATING, or CONNECTION_BROKEN.

        Returns:
            Schema-shaped VDA 5050 Connection dictionary.
        """

        return {
            **self._header("connection"),
            "connectionState": connection_state,
        }

    def build_factsheet(self) -> dict[str, Any]:
        """Build the TurtleBot3 Waffle reference Factsheet.

        Returns:
            Schema-shaped VDA 5050 Factsheet dictionary with placeholder load fields called out in
            descriptions because ADR-0009 defines Waffle as a non-load-bearing research robot.
        """

        return {
            **self._header("factsheet"),
            "typeSpecification": {
                "seriesName": "TurtleBot3 Waffle",
                "seriesDescription": "Reference simulation platform for the acceptance test bench.",
                "mobileRobotKinematic": "DIFFERENTIAL",
                "mobileRobotKinematics": "DIFFERENTIAL",
                "mobileRobotClass": "CARRIER",
                "maximumLoadMass": 0.0,
                "localizationTypes": ["NATURAL"],
                "navigationTypes": ["FREELY_NAVIGATING"],
            },
            "physicalParameters": {
                "minimumSpeed": 0.0,
                "maximumSpeed": 0.26,
                "minimumAngularSpeed": 0.0,
                "maximumAngularSpeed": 1.82,
                "maximumAcceleration": 0.5,
                "maximumDeceleration": 0.5,
                "minimumHeight": 0.28,
                "maximumHeight": 0.28,
                "width": 0.281,
                "length": 0.306,
            },
            "protocolLimits": {
                "maximumStringLengths": {
                    "maximumMessageLength": 0,
                    "maximumTopicSerialLength": 64,
                    "maximumTopicElementLength": 64,
                    "maximumIdLength": 128,
                    "idNumericalOnly": False,
                    "maximumLoadIdLength": 0,
                },
                "maximumArrayLengths": {
                    "order.nodes": 100,
                    "order.edges": 100,
                    "node.actions": 10,
                    "edge.actions": 10,
                    "actions.actionsParameters": 10,
                    "instantActions": 10,
                    "trajectory.knotVector": 0,
                    "trajectory.controlPoints": 0,
                    "state.nodeStates": 100,
                    "state.edgeStates": 100,
                    "state.loads": 0,
                    "state.actionStates": 10,
                    "state.instantActionStates": 10,
                    "state.errors": 10,
                },
                "timing": {
                    "minimumOrderInterval": 0.1,
                    "minimumStateInterval": 1.0,
                    "defaultStateInterval": 1.0,
                    "visualizationInterval": 0.5,
                },
            },
            "protocolFeatures": {
                "optionalParameters": [
                    {
                        "parameter": "state.mobileRobotPosition",
                        "support": "SUPPORTED",
                        "description": "Published from TurtleBot3 odometry/localization data.",
                    }
                ],
                "mobileRobotActions": [
                    {
                        "actionType": "factsheetRequest",
                        "actionDescription": "Request the reference factsheet again.",
                        "actionScopes": ["INSTANT"],
                        "actionResult": "Publishes the same startup factsheet.",
                        "pauseAllowed": "false",
                        "cancelAllowed": "false",
                    }
                ],
            },
            "mobileRobotGeometry": {
                "footprint": {
                    "circle": {
                        "x": 0.0,
                        "y": 0.0,
                        "radius": 0.18,
                    },
                    "description": "Approximate Waffle footprint for simulated acceptance tests.",
                },
                "wheels": [
                    {
                        "type": "DRIVE",
                        "isActiveDriven": True,
                        "isActiveSteered": False,
                        "position": {"x": 0.0, "y": 0.1435, "theta": 0.0},
                        "diameter": 0.066,
                        "width": 0.018,
                    },
                    {
                        "type": "DRIVE",
                        "isActiveDriven": True,
                        "isActiveSteered": False,
                        "position": {"x": 0.0, "y": -0.1435, "theta": 0.0},
                        "diameter": 0.066,
                        "width": 0.018,
                    },
                ],
            },
            "loadSpecification": {
                "loadPositions": [],
                "loadSets": [
                    {
                        "setName": "NO_PAYLOAD_PLACEHOLDER",
                        "loadType": "NONE",
                        "loadPositions": [],
                        "boundingBoxReference": {"x": 0.0, "y": 0.0, "z": 0.0},
                        "loadDimensions": {"length": 0.0, "width": 0.0, "height": 0.0},
                        "maximumWeight": 0.0,
                        "description": (
                            "Placeholder only: TurtleBot3 Waffle is not a payload-rated "
                            "industrial AMR per ADR-0009."
                        ),
                    }
                ],
            },
        }

    def _header(self, topic_name: str) -> dict[str, Any]:
        self._header_ids[topic_name] += 1
        return {
            "headerId": self._header_ids[topic_name],
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
            "version": PROTOCOL_VERSION,
            "manufacturer": self._identity.manufacturer,
            "serialNumber": self._identity.serial_number,
        }

    @staticmethod
    def _bounded_percentage(value: float) -> float:
        return min(100.0, max(0.0, value))

    @staticmethod
    def _optional_number(key: str, value: float | None) -> dict[str, float]:
        if value is None:
            return {}
        return {key: value}

    @staticmethod
    def _is_driving(snapshot: RobotSnapshot) -> bool:
        return (
            abs(snapshot.velocity.vx) > 0.001
            or abs(snapshot.velocity.vy) > 0.001
            or abs(snapshot.velocity.omega) > 0.001
        )
