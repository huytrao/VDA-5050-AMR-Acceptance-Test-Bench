#!/bin/bash
# Build the mounted colcon workspace (if needed) and run the given command with ROS sourced.
set -e

source /opt/ros/humble/setup.bash
source /diagnostics_ws/install/setup.bash

if [ "${GAZEBO_BUILD_WORKSPACE:-true}" = "true" ] || [ ! -f /ros2_ws/install/setup.bash ]; then
    echo "[gazebo-sim] building workspace..."
    # No --symlink-install: symlinks are unreliable on Windows bind mounts (Docker Desktop).
    colcon build
fi
source /ros2_ws/install/setup.bash

exec "$@"
