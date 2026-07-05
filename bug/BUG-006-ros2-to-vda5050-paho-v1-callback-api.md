# BUG-006: ros2_to_vda5050 requires paho CallbackAPIVersion unavailable in ROS Humble image

Status: `Resolved`

## Actual behavior

After fixing BUG-005 and rebuilding `robot_adapter`, `ros2_to_vda5050_node` still exits at startup
inside the ROS Humble/Gazebo container:

```text
AttributeError: module 'paho.mqtt.client' has no attribute 'CallbackAPIVersion'
```

## Expected behavior

The node should run against the paho-mqtt version available in the ROS Humble image and publish VDA
5050 telemetry messages needed by live T01-T09 orchestration.

## Evidence

Reproduction command:

```sh
docker compose exec -T gazebo_sim bash -lc "source /opt/ros/humble/setup.bash && source /diagnostics_ws/install/setup.bash && source /ros2_ws/install/setup.bash && ros2 run robot_adapter ros2_to_vda5050_node --ros-args -p mqtt_host:=host.docker.internal -p manufacturer:=vinrobotics_sim -p serial_number:=AMR-SIM-001"
```

Observed traceback:

```text
File "/ros2_ws/build/robot_adapter/ros2_to_vda5050/node.py", line 92, in __init__
    callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
AttributeError: module 'paho.mqtt.client' has no attribute 'CallbackAPIVersion'
```

## Impact

Blocks live full-suite orchestration because the adapter-side State/Connection/Factsheet publisher
cannot start in the container runtime that the project documents for local Gazebo runs.

## Related context

- Test case: `standards/vda5050_test_coverage.md` (T02, T03, T04)
- Rule: `standards/acceptance_criteria.yaml` (`VDA-STA-001`, `VDA-CON-001`, `VDA-FAC-001`)
- Task: VDA-016 full-suite live orchestration

## Validation

Resolved by creating the MQTT client with `CallbackAPIVersion.VERSION2` only when the installed
paho version exposes that symbol, and by accepting both paho v1 and v2 callback signatures.

Validation:

- `python -m pytest ros2_ws\src\robot_adapter\ros2_to_vda5050\tests -q` passed.
- After rebuilding `robot_adapter` inside `gazebo_sim`, `ros2_to_vda5050_node` stayed running.
