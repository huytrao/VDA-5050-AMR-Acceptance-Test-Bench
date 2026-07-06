# syntax=docker/dockerfile:1
#
# Builds `robot_adapter` (both `vda5050_to_ros2` and `ros2_to_vda5050`) as one versioned image -
# the SoftwareVersion unit per ADR-0008 ("robot_adapter ships as a versioned Docker image;
# SoftwareVersion *is* that image tag"). `simulation` and `test_controller` are deliberately not
# part of this image (ADR-0008: "not versioned per run - only robot_adapter is").
#
# Build context is the repository root (see docker-compose.yml's `robot_adapter` service and
# docs/release-process.md), so paths below are repo-root-relative.

ARG ROS_DISTRO=humble
FROM ros:${ROS_DISTRO}-ros-base

ARG ROS_DISTRO=humble
SHELL ["/bin/bash", "-c"]

# nav2_msgs is not part of ros-base; the rest of package.xml's <depend> tags
# (rclpy, nav_msgs, geometry_msgs, sensor_msgs, std_msgs) are. python3-paho-mqtt is the
# <exec_depend> both nodes import at runtime (BUG-011: colcon's `setup.py install` does not
# fetch setup.py's install_requires from PyPI in this image, so it must come from apt like
# docker/gazebo-sim/Dockerfile already does for the simulation-side MQTT publisher).
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3-colcon-common-extensions \
        python3-pip \
        python3-paho-mqtt \
        "ros-${ROS_DISTRO}-nav2-msgs" \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace
COPY ros2_ws/src/robot_adapter ./src/robot_adapter

RUN source "/opt/ros/${ROS_DISTRO}/setup.bash" && \
    colcon build --merge-install --event-handlers console_direct+

RUN { \
        echo "source /opt/ros/${ROS_DISTRO}/setup.bash"; \
        echo "source /workspace/install/setup.bash"; \
    } >> /root/.bashrc

# VDA-021: both nodes' console_script entry points are registered (see setup.py) and
# robot_adapter.launch.py starts both, mapping MQTT_BROKER_HOST/PORT and
# VDA5050_MANUFACTURER/SERIAL_NUMBER env vars (docker-compose.yml / .env.template) onto their
# ROS 2 parameters.
ENTRYPOINT ["/bin/bash", "-c", "source /opt/ros/${ROS_DISTRO}/setup.bash && source /workspace/install/setup.bash && exec \"$@\"", "--"]
CMD ["ros2", "launch", "robot_adapter", "robot_adapter.launch.py"]
