# Gazebo simulation image for the VDA 5050 AMR Acceptance Test Bench (PB-010 / VDA-012 runbook).
#
# Runs the VDA-003 warehouse world with a TurtleBot3 Waffle and (optionally) Nav2/AMCL.
# Rendering is CPU-only (llvmpipe) because GPU passthrough is confirmed unavailable on the
# reference dev machine (see docs/gazebo-live-verification-runbook.md). On Windows 11 the GUI
# displays through Docker Desktop's WSLg X11 socket - see docker-compose.yml -> gazebo_sim.

FROM osrf/ros:humble-desktop-full

SHELL ["/bin/bash", "-c"]

RUN apt-get update && apt-get install -y --no-install-recommends \
        git \
        python3-colcon-common-extensions \
        python3-paho-mqtt \
        ros-humble-gazebo-ros-pkgs \
        ros-humble-nav2-msgs \
        ros-humble-turtlebot3-gazebo \
        ros-humble-turtlebot3-navigation2 \
        ros-humble-navigation2 \
        ros-humble-nav2-bringup \
        ffmpeg \
        xvfb \
        xdotool \
    && rm -rf /var/lib/apt/lists/*

# The 2026 Humble Nav2 lifecycle manager package is linked against libdiagnostic_updater.so,
# while the matching diagnostic_updater Debian package in this image only installs Python/header
# assets. Build the shared library from source and source this overlay in the entrypoint.
RUN mkdir -p /diagnostics_ws/src \
    && git clone --depth 1 --branch ros2 https://github.com/ros/diagnostics.git \
        /diagnostics_ws/src/diagnostics \
    && source /opt/ros/humble/setup.bash \
    && cd /diagnostics_ws \
    && colcon build --merge-install --packages-select diagnostic_updater \
        --cmake-args -DBUILD_TESTING=OFF \
    && rm -rf /diagnostics_ws/src /diagnostics_ws/build /diagnostics_ws/log

# TurtleBot3 Waffle is the reference platform (ADR-0009); software GL because no GPU passthrough.
ENV TURTLEBOT3_MODEL=waffle \
    LIBGL_ALWAYS_SOFTWARE=1

WORKDIR /ros2_ws

# The workspace is bind-mounted at runtime; build + launch happen in the entrypoint so the
# container always runs the current working tree, not a baked-in copy.
COPY docker/gazebo-sim/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
CMD ["ros2", "launch", "simulation", "warehouse_bringup.launch.py"]
