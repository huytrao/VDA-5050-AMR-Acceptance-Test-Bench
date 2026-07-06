"""Launch both robot_adapter nodes (VDA 5050 <-> ROS 2 translation, ADR-0010).

Both nodes declare their MQTT/identity settings as ROS 2 parameters (see
vda5050_to_ros2/node.py and ros2_to_vda5050/node.py); this launch file is the bridge that maps
the container's environment variables (MQTT_BROKER_HOST/PORT, VDA5050_MANUFACTURER/SERIAL_NUMBER
-- see docker-compose.yml / .env.template) onto those parameters. Only variables that are
actually set are passed through, so unset ones keep each node's own default (DEFAULT_MANUFACTURER
etc. in constants.py) instead of a second, possibly-drifting copy of that default living here.
"""

import os

from launch import LaunchDescription
from launch_ros.actions import Node


def _params_from_env() -> dict:
    params = {}
    if "MQTT_BROKER_HOST" in os.environ:
        params["mqtt_host"] = os.environ["MQTT_BROKER_HOST"]
    if "MQTT_BROKER_PORT" in os.environ:
        params["mqtt_port"] = int(os.environ["MQTT_BROKER_PORT"])
    if "VDA5050_MANUFACTURER" in os.environ:
        params["manufacturer"] = os.environ["VDA5050_MANUFACTURER"]
    if "VDA5050_SERIAL_NUMBER" in os.environ:
        params["serial_number"] = os.environ["VDA5050_SERIAL_NUMBER"]
    return params


def generate_launch_description() -> LaunchDescription:
    """Build the launch description for both robot_adapter nodes."""
    common_params = _params_from_env()

    vda5050_to_ros2_node = Node(
        package="robot_adapter",
        executable="vda5050_to_ros2_node",
        name="vda5050_to_ros2",
        output="screen",
        parameters=[common_params],
    )

    ros2_to_vda5050_node = Node(
        package="robot_adapter",
        executable="ros2_to_vda5050_node",
        name="ros2_to_vda5050",
        output="screen",
        parameters=[common_params],
    )

    return LaunchDescription([vda5050_to_ros2_node, ros2_to_vda5050_node])
