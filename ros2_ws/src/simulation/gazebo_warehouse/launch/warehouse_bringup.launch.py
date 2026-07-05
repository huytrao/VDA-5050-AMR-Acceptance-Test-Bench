"""Bring up the warehouse.world Gazebo world, a TurtleBot3 Waffle, and its Nav2/AMCL stack.

See ADR-0009 (reference robot platform) and ADR-0011 (local dev environment - Gazebo-in-Docker
GPU/software-rendering is a known open problem, not solved here).
"""

import os

from ament_index_python.packages import get_package_share_directory

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description() -> LaunchDescription:
    """Build the launch description for the warehouse world + Waffle + Nav2 bringup."""
    simulation_share = get_package_share_directory("simulation")
    gazebo_ros_share = get_package_share_directory("gazebo_ros")
    turtlebot3_gazebo_share = get_package_share_directory("turtlebot3_gazebo")
    nav2_bringup_share = get_package_share_directory("nav2_bringup")

    world_path = os.path.join(simulation_share, "worlds", "warehouse.world")
    map_yaml_path = os.path.join(simulation_share, "maps", "warehouse.yaml")
    params_file_path = os.path.join(simulation_share, "config", "nav2_params.yaml")
    waffle_urdf_path = os.path.join(
        turtlebot3_gazebo_share, "urdf", "turtlebot3_waffle.urdf"
    )
    with open(waffle_urdf_path, "r", encoding="utf-8") as urdf_file:
        robot_description = urdf_file.read()

    x_pose = LaunchConfiguration("x_pose", default="-3.0")
    y_pose = LaunchConfiguration("y_pose", default="-2.0")
    use_nav2 = LaunchConfiguration("use_nav2", default="true")

    gzserver = ExecuteProcess(
        cmd=[
            "gzserver",
            world_path,
            "-s",
            "libgazebo_ros_init.so",
            "-s",
            "libgazebo_ros_factory.so",
            "-s",
            "libgazebo_ros_force_system.so",
        ],
        output="screen",
    )

    gzclient = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(gazebo_ros_share, "launch", "gzclient.launch.py")
        ),
    )

    spawn_waffle = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(turtlebot3_gazebo_share, "launch", "spawn_turtlebot3.launch.py")
        ),
        launch_arguments={"x_pose": x_pose, "y_pose": y_pose}.items(),
    )

    robot_state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        name="robot_state_publisher",
        output="screen",
        parameters=[
            {
                "use_sim_time": True,
                "robot_description": robot_description,
            }
        ],
    )

    nav2_bringup = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(nav2_bringup_share, "launch", "bringup_launch.py")
        ),
        launch_arguments={
            "map": map_yaml_path,
            "params_file": params_file_path,
            "use_sim_time": "true",
        }.items(),
        condition=IfCondition(use_nav2),
    )

    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "x_pose", default_value="-3.0", description="Initial robot x pose (waypoint A)"
            ),
            DeclareLaunchArgument(
                "y_pose", default_value="-2.0", description="Initial robot y pose (waypoint A)"
            ),
            DeclareLaunchArgument(
                "use_nav2", default_value="true", description="Bring up Nav2 + AMCL as well"
            ),
            gzserver,
            gzclient,
            robot_state_publisher,
            spawn_waffle,
            nav2_bringup,
        ]
    )
