# Gazebo simulation image for the VDA 5050 AMR Acceptance Test Bench (PB-010 / VDA-012 runbook).
#
# Runs the VDA-003 warehouse world with a TurtleBot3 Waffle and (optionally) Nav2/AMCL.
# Rendering is CPU-only (llvmpipe) because GPU passthrough is confirmed unavailable on the
# reference dev machine (see docs/gazebo-live-verification-runbook.md). On Windows 11 the GUI
# displays through Docker Desktop's WSLg X11 socket - see docker-compose.yml -> gazebo_sim.

FROM osrf/ros:humble-desktop-full

RUN apt-get update && apt-get install -y --no-install-recommends \
        python3-colcon-common-extensions \
        python3-paho-mqtt \
        ros-humble-gazebo-ros-pkgs \
        ros-humble-nav2-msgs \
        ros-humble-turtlebot3-gazebo \
        ros-humble-turtlebot3-navigation2 \
        ros-humble-navigation2 \
        ros-humble-nav2-bringup \
    && rm -rf /var/lib/apt/lists/*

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
