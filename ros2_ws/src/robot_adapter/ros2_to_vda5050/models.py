"""Internal typed snapshots used to build VDA 5050 messages."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AdapterIdentity:
    """Identity fields shared by all VDA 5050 messages.

    Attributes:
        manufacturer: Manufacturer identifier used in MQTT topics and message headers.
        serial_number: Robot serial number used in MQTT topics and message headers.
    """

    manufacturer: str
    serial_number: str


@dataclass(frozen=True)
class RobotPose:
    """Robot pose in the active map frame.

    Attributes:
        x: X coordinate in meters.
        y: Y coordinate in meters.
        theta: Heading in radians.
        map_id: Active map identifier.
        localized: Whether localization is currently trusted.
    """

    x: float
    y: float
    theta: float
    map_id: str
    localized: bool = True


@dataclass(frozen=True)
class BatterySnapshot:
    """Battery data used for the State powerSupply object.

    Attributes:
        state_of_charge: Battery state of charge in percent.
        charging: Whether charging is currently active.
        voltage: Optional battery voltage.
        current: Optional battery current.
    """

    state_of_charge: float
    charging: bool
    voltage: float | None = None
    current: float | None = None


@dataclass(frozen=True)
class VelocitySnapshot:
    """Robot velocity in robot coordinates.

    Attributes:
        vx: Linear velocity on the x axis in m/s.
        vy: Linear velocity on the y axis in m/s.
        omega: Angular velocity around z in rad/s.
    """

    vx: float
    vy: float
    omega: float


@dataclass(frozen=True)
class ObstacleSnapshot:
    """Obstacle detection result from a laser scan.

    Attributes:
        blocked: Whether the path in front of the robot is blocked.
        nearest_range_m: Nearest finite lidar range in meters.
    """

    blocked: bool
    nearest_range_m: float | None = None


@dataclass(frozen=True)
class RobotSnapshot:
    """Current robot data used to build a VDA 5050 State message.

    Attributes:
        pose: Current robot pose.
        battery: Current battery state.
        velocity: Current commanded velocity.
        obstacle: Latest obstacle detection result.
        order_id: Current or previous order ID.
        order_update_id: Current accepted order update ID.
        last_node_id: Last reached node ID.
        last_node_sequence_id: Last reached node sequence ID.
        operating_mode: Current VDA 5050 operating mode.
    """

    pose: RobotPose
    battery: BatterySnapshot
    velocity: VelocitySnapshot
    obstacle: ObstacleSnapshot
    order_id: str = ""
    order_update_id: int = 0
    last_node_id: str = ""
    last_node_sequence_id: int = 0
    operating_mode: str = "AUTOMATIC"

