# BUG-011: robot_adapter Docker image is missing the paho-mqtt runtime dependency

Status: `Resolved`

## Actual behavior

Both `vda5050_to_ros2_node` and `ros2_to_vda5050_node` crash immediately on startup inside the
`robot_adapter` container with `ModuleNotFoundError: No module named 'paho'`
(`ros2_to_vda5050_node` surfaces it as `RuntimeError: ROS 2 dependencies are not available;
source a ROS 2 environment first.` because its import of `paho.mqtt.client` sits in the same
`try/except ImportError` block as its `rclpy` import). `ros2_ws/src/robot_adapter/Dockerfile`'s
`apt-get install` list never included `python3-paho-mqtt`, even though `package.xml` declares
`<exec_depend>python3-paho-mqtt</exec_depend>` and `setup.py` lists `paho-mqtt` in
`install_requires` — `colcon build`'s `setup.py install` does not fetch `install_requires` from
PyPI in this image, so neither declaration actually installed the package.

## Expected behavior

The `robot_adapter` image should contain every runtime dependency declared in `package.xml`
(`python3-paho-mqtt`), so both nodes actually start when the container runs
(`docker/gazebo-sim/Dockerfile` already installs `python3-paho-mqtt` this same way for the
simulation-side MQTT publisher — `robot_adapter`'s Dockerfile should match).

## Evidence

`docker logs vda5050-robot-adapter` after `docker compose up -d --no-deps robot_adapter`
(2026-07-06, local dev run, image `vda5050-robot-adapter:dev`):

```
[vda5050_to_ros2_node-1] ModuleNotFoundError: No module named 'paho'
[ros2_to_vda5050_node-2] RuntimeError: ROS 2 dependencies are not available; source a ROS 2 environment first.
[ERROR] [vda5050_to_ros2_node-1]: process has died [pid 22, exit code 1, ...]
[ERROR] [ros2_to_vda5050_node-2]: process has died [pid 24, exit code 1, ...]
```

This surfaced while implementing VDA-021 (wiring `robot_adapter.launch.py` so the container
finally runs both nodes instead of defaulting to a bash shell) — the container had never been
run end to end via `docker compose`/its own `Dockerfile` before, only via `ros2 run` in a bare
ROS 2 environment during earlier BUG-002/005/006/007/008 live testing, which is why this gap in
the image itself was never caught.

## Impact

`robot_adapter` cannot run at all inside its own Docker image — blocks any live full-suite run
that depends on the container build (PB-001/PB-002/PB-005 live T03/T05/T06/T07 drivers), not just
a specific test case.

## Related context

- Task: `tasks/VDA-021-robot-adapter-live-wiring.md`
- Related bugs: BUG-002, BUG-005, BUG-006, BUG-007, BUG-008 (same nodes, different runtime crashes,
  all found via bare `ros2 run`, not via this Docker image)

## Validation

Added `python3-paho-mqtt` to `ros2_ws/src/robot_adapter/Dockerfile`'s `apt-get install` list,
rebuilt `vda5050-robot-adapter:dev`, and reran `docker compose up -d --no-deps robot_adapter`
against the already-running `mosquitto` + `gazebo_sim` (2026-07-06):

- `docker logs vda5050-robot-adapter` shows both processes starting with no crash/traceback.
- `ros2 node list` inside the container lists `/vda5050_to_ros2` and `/ros2_to_vda5050` alongside
  every `gazebo_sim`-side node (Nav2 stack, `/gazebo`, `/turtlebot3_*`) -- confirms ROS 2 DDS
  discovery across the two containers on the shared Docker Desktop/WSL2 bridge network works.
- `mosquitto_sub -t 'vda5050/#' -v` shows a real `connectionState: "ONLINE"` Connection message,
  a full Factsheet, and periodic State messages carrying live TurtleBot3 odometry
  (`mobileRobotPosition` matching the spawn pose at waypoint A).
