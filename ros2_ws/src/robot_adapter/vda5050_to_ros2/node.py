"""ROS 2 node that bridges VDA 5050 MQTT Orders to Nav2 goals."""

from __future__ import annotations

import math
from typing import Any

import paho.mqtt.client as mqtt

import rclpy
from geometry_msgs.msg import PoseStamped
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient
from rclpy.node import Node

from vda5050_to_ros2.constants import (
    DEFAULT_MANUFACTURER,
    DEFAULT_MAP_FRAME_ID,
    DEFAULT_MQTT_HOST,
    DEFAULT_MQTT_PORT,
    DEFAULT_NAV_ACTION_NAME,
    DEFAULT_SERIAL_NUMBER,
    INSTANT_ACTIONS_TOPIC_SEGMENT,
    ORDER_TOPIC_SEGMENT,
    build_vda5050_topic,
)
from vda5050_to_ros2.events import AdapterEventStore
from vda5050_to_ros2.order_bridge import NavPoseGoal, Vda5050OrderBridge


class Nav2NavigateToPoseDispatcher:
    """Dispatches sequential `NavigateToPose` goals to Nav2."""

    def __init__(self, node: Node, action_name: str, map_frame_id: str) -> None:
        self._node = node
        self._action_client = ActionClient(node, NavigateToPose, action_name)
        self._map_frame_id = map_frame_id

    def dispatch_goal(self, goal: NavPoseGoal) -> None:
        """Dispatch one VDA-derived navigation goal to Nav2."""

        nav_goal = NavigateToPose.Goal()
        nav_goal.pose = self._to_pose_stamped(goal)
        self._action_client.wait_for_server()
        send_future = self._action_client.send_goal_async(nav_goal)
        send_future.add_done_callback(
            lambda future: self._log_goal_response(future, goal),
        )

    def _to_pose_stamped(self, goal: NavPoseGoal) -> PoseStamped:
        pose = PoseStamped()
        pose.header.frame_id = goal.map_id or self._map_frame_id
        pose.header.stamp = self._node.get_clock().now().to_msg()
        pose.pose.position.x = goal.x
        pose.pose.position.y = goal.y
        pose.pose.orientation.z = math.sin(goal.theta / 2.0)
        pose.pose.orientation.w = math.cos(goal.theta / 2.0)
        return pose

    def _log_goal_response(self, future: Any, goal: NavPoseGoal) -> None:
        goal_handle = future.result()
        if not goal_handle.accepted:
            self._node.get_logger().warning(
                "Nav2 rejected goal for order_id=%s node_id=%s",
                goal.order_id,
                goal.node_id,
            )
            return
        result_future = goal_handle.get_result_async()
        result_future.add_done_callback(
            lambda result: self._node.get_logger().info(
                "Nav2 completed goal for order_id=%s node_id=%s",
                goal.order_id,
                goal.node_id,
            ),
        )


class Vda5050ToRos2Node(Node):
    """Subscribes to VDA 5050 MQTT commands and sends Nav2 goals."""

    def __init__(self) -> None:
        super().__init__("vda5050_to_ros2")
        self.declare_parameter("mqtt_host", DEFAULT_MQTT_HOST)
        self.declare_parameter("mqtt_port", DEFAULT_MQTT_PORT)
        self.declare_parameter("manufacturer", DEFAULT_MANUFACTURER)
        self.declare_parameter("serial_number", DEFAULT_SERIAL_NUMBER)
        self.declare_parameter("nav_action_name", DEFAULT_NAV_ACTION_NAME)
        self.declare_parameter("map_frame_id", DEFAULT_MAP_FRAME_ID)

        self._mqtt_host = self.get_parameter("mqtt_host").value
        self._mqtt_port = int(self.get_parameter("mqtt_port").value)
        self._manufacturer = self.get_parameter("manufacturer").value
        self._serial_number = self.get_parameter("serial_number").value
        nav_action_name = self.get_parameter("nav_action_name").value
        map_frame_id = self.get_parameter("map_frame_id").value

        self._event_store = AdapterEventStore()
        dispatcher = Nav2NavigateToPoseDispatcher(self, nav_action_name, map_frame_id)
        self._order_bridge = Vda5050OrderBridge(dispatcher, self._event_store)
        self._mqtt_client = mqtt.Client()
        self._mqtt_client.on_connect = self._on_connect
        self._mqtt_client.on_message = self._on_message

    def start(self) -> None:
        """Connect to MQTT and start the background network loop."""

        self._mqtt_client.connect(self._mqtt_host, self._mqtt_port)
        self._mqtt_client.loop_start()

    def destroy_node(self) -> bool:
        """Stop MQTT before destroying the ROS 2 node."""

        self._mqtt_client.loop_stop()
        self._mqtt_client.disconnect()
        return super().destroy_node()

    def _on_connect(
        self,
        client: mqtt.Client,
        userdata: object,
        flags: dict[str, int],
        rc: int,
    ) -> None:
        _ = userdata
        _ = flags
        if rc != 0:
            self.get_logger().error("MQTT connection failed with rc=%s", rc)
            return
        order_topic = build_vda5050_topic(
            self._manufacturer,
            self._serial_number,
            ORDER_TOPIC_SEGMENT,
        )
        instant_actions_topic = build_vda5050_topic(
            self._manufacturer,
            self._serial_number,
            INSTANT_ACTIONS_TOPIC_SEGMENT,
        )
        client.subscribe(order_topic)
        client.subscribe(instant_actions_topic)
        self.get_logger().info("Subscribed to VDA 5050 command topics")

    def _on_message(self, client: mqtt.Client, userdata: object, msg: mqtt.MQTTMessage) -> None:
        _ = client
        _ = userdata
        if msg.topic.endswith(f"/{ORDER_TOPIC_SEGMENT}"):
            result = self._order_bridge.handle_order_payload(msg.payload)
            if result.accepted:
                self.get_logger().info("Accepted Order and dispatched %s Nav2 goals", result.dispatched_goals)
            else:
                self.get_logger().warning("Rejected Order: %s", result.rejection)
            return
        if msg.topic.endswith(f"/{INSTANT_ACTIONS_TOPIC_SEGMENT}"):
            self._order_bridge.handle_instant_actions_payload(msg.payload)
            self.get_logger().info("Received InstantActions payload; action handling is not implemented in VDA-002")


def main(args: list[str] | None = None) -> None:
    """Run the VDA 5050 to ROS 2 adapter node."""

    rclpy.init(args=args)
    node = Vda5050ToRos2Node()
    try:
        node.start()
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()
