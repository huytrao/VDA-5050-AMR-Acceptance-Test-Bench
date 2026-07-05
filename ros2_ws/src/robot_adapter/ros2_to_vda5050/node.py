"""ROS 2 node that publishes VDA 5050 State, Connection, and Factsheet messages."""

from __future__ import annotations

import json
import math
from typing import Any

try:
    import paho.mqtt.client as mqtt
    import rclpy
    from geometry_msgs.msg import Twist
    from nav_msgs.msg import Odometry
    from rclpy.node import Node
    from sensor_msgs.msg import BatteryState, LaserScan
except ImportError as import_error:  # pragma: no cover - exercised only in ROS 2 runtime.
    mqtt = None
    rclpy = None
    Twist = Any
    Odometry = Any
    Node = object
    BatteryState = Any
    LaserScan = Any
    ROS_IMPORT_ERROR = import_error
else:
    ROS_IMPORT_ERROR = None

from ros2_to_vda5050.constants import (
    CONNECTION_BROKEN,
    CONNECTION_OFFLINE,
    CONNECTION_ONLINE,
    DEFAULT_MANUFACTURER,
    DEFAULT_MAP_ID,
    DEFAULT_OBSTACLE_DISTANCE_METERS,
    DEFAULT_SERIAL_NUMBER,
    DEFAULT_STATE_INTERVAL_SECONDS,
    OPERATING_MODE_AUTOMATIC,
    ROS_BATTERY_STATE_TOPIC,
    ROS_CMD_VEL_TOPIC,
    ROS_ODOM_TOPIC,
    ROS_SCAN_TOPIC,
    VDA_CONNECTION_SUBTOPIC,
    VDA_FACTSHEET_SUBTOPIC,
    VDA_INSTANT_ACTIONS_SUBTOPIC,
    VDA_STATE_SUBTOPIC,
    VDA_TOPIC_PREFIX,
)
from ros2_to_vda5050.message_factory import Vda5050MessageFactory
from ros2_to_vda5050.models import (
    AdapterIdentity,
    BatterySnapshot,
    ObstacleSnapshot,
    RobotPose,
    RobotSnapshot,
    VelocitySnapshot,
)


class Ros2ToVda5050Node(Node):
    """Publishes VDA 5050 messages from TurtleBot3 Waffle ROS 2 telemetry."""

    def __init__(self) -> None:
        """Initialize ROS subscriptions, MQTT publisher, and periodic State publishing."""

        if ROS_IMPORT_ERROR is not None:
            raise RuntimeError("ROS 2 and MQTT dependencies are required to run this node.") from ROS_IMPORT_ERROR

        super().__init__("ros2_to_vda5050")

        self.declare_parameter("mqtt_host", "localhost")
        self.declare_parameter("mqtt_port", 1883)
        self.declare_parameter("manufacturer", DEFAULT_MANUFACTURER)
        self.declare_parameter("serial_number", DEFAULT_SERIAL_NUMBER)
        self.declare_parameter("map_id", DEFAULT_MAP_ID)
        self.declare_parameter("state_interval_seconds", DEFAULT_STATE_INTERVAL_SECONDS)
        self.declare_parameter("obstacle_distance_meters", DEFAULT_OBSTACLE_DISTANCE_METERS)

        self._identity = AdapterIdentity(
            manufacturer=str(self.get_parameter("manufacturer").value),
            serial_number=str(self.get_parameter("serial_number").value),
        )
        self._map_id = str(self.get_parameter("map_id").value)
        self._obstacle_distance_meters = float(self.get_parameter("obstacle_distance_meters").value)
        self._factory = Vda5050MessageFactory(self._identity)

        self._pose = RobotPose(x=0.0, y=0.0, theta=0.0, map_id=self._map_id, localized=False)
        self._battery = BatterySnapshot(state_of_charge=80.0, charging=False)
        self._velocity = VelocitySnapshot(vx=0.0, vy=0.0, omega=0.0)
        self._obstacle = ObstacleSnapshot(blocked=False)

        self._mqtt_client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=f"{self._identity.manufacturer}-{self._identity.serial_number}",
        )
        self._mqtt_client.on_connect = self._on_mqtt_connect
        self._mqtt_client.on_disconnect = self._on_mqtt_disconnect
        self._mqtt_client.on_message = self._on_mqtt_message
        self._mqtt_client.will_set(
            self._topic(VDA_CONNECTION_SUBTOPIC),
            payload=json.dumps(self._factory.build_connection(CONNECTION_BROKEN)),
            qos=1,
            retain=True,
        )

        mqtt_host = str(self.get_parameter("mqtt_host").value)
        mqtt_port = int(self.get_parameter("mqtt_port").value)
        self._mqtt_client.connect(mqtt_host, mqtt_port)
        self._mqtt_client.loop_start()

        self.create_subscription(Odometry, ROS_ODOM_TOPIC, self._on_odom, 10)
        self.create_subscription(LaserScan, ROS_SCAN_TOPIC, self._on_scan, 10)
        self.create_subscription(BatteryState, ROS_BATTERY_STATE_TOPIC, self._on_battery_state, 10)
        self.create_subscription(Twist, ROS_CMD_VEL_TOPIC, self._on_cmd_vel, 10)

        interval = float(self.get_parameter("state_interval_seconds").value)
        self.create_timer(interval, self._publish_state)
        self._publish_factsheet()

    def destroy_node(self) -> None:
        """Publish OFFLINE before shutting the node down."""

        self._publish_connection(CONNECTION_OFFLINE)
        self._mqtt_client.loop_stop()
        self._mqtt_client.disconnect()
        super().destroy_node()

    def _on_mqtt_connect(
        self,
        client: Any,
        _userdata: Any,
        _flags: Any,
        reason_code: Any,
        _properties: Any,
    ) -> None:
        if not reason_code.is_failure:
            client.subscribe(self._topic(VDA_INSTANT_ACTIONS_SUBTOPIC))
            self._publish_connection(CONNECTION_ONLINE)
            return
        self.get_logger().error(f"MQTT connection failed: {reason_code}")

    def _on_mqtt_disconnect(
        self,
        _client: Any,
        _userdata: Any,
        _disconnect_flags: Any,
        reason_code: Any,
        _properties: Any,
    ) -> None:
        if reason_code.is_failure:
            self.get_logger().warning(f"MQTT connection unexpectedly disconnected: {reason_code}")

    def _on_mqtt_message(self, _client: Any, _userdata: Any, message: Any) -> None:
        try:
            payload = json.loads(message.payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            self.get_logger().warning(f"Ignoring invalid MQTT message on {message.topic}: {error}")
            return

        actions = payload.get("actions", [])
        if any(action.get("actionType") == "factsheetRequest" for action in actions):
            self._publish_factsheet()

    def _on_odom(self, message: Odometry) -> None:
        orientation = message.pose.pose.orientation
        self._pose = RobotPose(
            x=float(message.pose.pose.position.x),
            y=float(message.pose.pose.position.y),
            theta=self._yaw_from_quaternion(
                orientation.x,
                orientation.y,
                orientation.z,
                orientation.w,
            ),
            map_id=self._map_id,
            localized=True,
        )

    def _on_scan(self, message: LaserScan) -> None:
        finite_ranges = [scan_range for scan_range in message.ranges if math.isfinite(scan_range)]
        nearest_range = min(finite_ranges) if finite_ranges else None
        blocked = nearest_range is not None and nearest_range <= self._obstacle_distance_meters
        self._obstacle = ObstacleSnapshot(blocked=blocked, nearest_range_m=nearest_range)

    def _on_battery_state(self, message: BatteryState) -> None:
        percentage = float(message.percentage)
        state_of_charge = percentage * 100.0 if percentage <= 1.0 else percentage
        self._battery = BatterySnapshot(
            state_of_charge=state_of_charge,
            charging=message.power_supply_status == BatteryState.POWER_SUPPLY_STATUS_CHARGING,
            voltage=float(message.voltage) if math.isfinite(message.voltage) else None,
            current=float(message.current) if math.isfinite(message.current) else None,
        )

    def _on_cmd_vel(self, message: Twist) -> None:
        self._velocity = VelocitySnapshot(
            vx=float(message.linear.x),
            vy=float(message.linear.y),
            omega=float(message.angular.z),
        )

    def _publish_state(self) -> None:
        snapshot = RobotSnapshot(
            pose=self._pose,
            battery=self._battery,
            velocity=self._velocity,
            obstacle=self._obstacle,
            operating_mode=OPERATING_MODE_AUTOMATIC,
        )
        self._publish_json(VDA_STATE_SUBTOPIC, self._factory.build_state(snapshot), retain=False)

    def _publish_connection(self, connection_state: str) -> None:
        self._publish_json(VDA_CONNECTION_SUBTOPIC, self._factory.build_connection(connection_state), retain=True)

    def _publish_factsheet(self) -> None:
        self._publish_json(VDA_FACTSHEET_SUBTOPIC, self._factory.build_factsheet(), retain=True)

    def _publish_json(self, subtopic: str, payload: dict[str, Any], retain: bool) -> None:
        self._mqtt_client.publish(self._topic(subtopic), json.dumps(payload), qos=1, retain=retain)

    def _topic(self, subtopic: str) -> str:
        return f"{VDA_TOPIC_PREFIX}/{self._identity.manufacturer}/{self._identity.serial_number}/{subtopic}"

    @staticmethod
    def _yaw_from_quaternion(x: float, y: float, z: float, w: float) -> float:
        siny_cosp = 2.0 * ((w * z) + (x * y))
        cosy_cosp = 1.0 - (2.0 * ((y * y) + (z * z)))
        return math.atan2(siny_cosp, cosy_cosp)


def main() -> None:
    """Run the ROS 2 to VDA 5050 publisher node."""

    if rclpy is None:
        raise RuntimeError("ROS 2 dependencies are not available; source a ROS 2 environment first.")
    rclpy.init()
    node = Ros2ToVda5050Node()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
