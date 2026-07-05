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
# (rclpy, geometry_msgs, sensor_msgs, std_msgs) are.
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3-colcon-common-extensions \
        python3-pip \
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

# No console_script entry points are registered yet - ros2_ws/src/robot_adapter/setup.py's
# entry_points list is still commented out pending VDA-002 (vda5050_to_ros2 node) and VDA-005
# (ros2_to_vda5050 node). Defaulting to an interactive shell keeps `docker run` honest (it does
# not pretend a node exists) until whoever finishes those tasks updates setup.py and this ENTRYPOINT
# together, e.g.:
#   ENTRYPOINT ["ros2", "launch", "robot_adapter", "robot_adapter.launch.py"]
ENTRYPOINT ["/bin/bash", "-c", "source /opt/ros/${ROS_DISTRO}/setup.bash && source /workspace/install/setup.bash && exec \"$@\"", "--"]
CMD ["bash"]
