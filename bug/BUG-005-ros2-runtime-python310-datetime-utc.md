# BUG-005: ros2_to_vda5050 crashes on ROS Humble Python 3.10 datetime.UTC import

Status: `Resolved`

## Actual behavior

Starting `ros2_to_vda5050_node` inside the ROS Humble/Gazebo container exits before publishing
State, Connection, or Factsheet messages.

The node crashes while importing `ros2_to_vda5050.message_factory`:

```text
ImportError: cannot import name 'UTC' from 'datetime' (/usr/lib/python3.10/datetime.py)
```

## Expected behavior

`ros2_to_vda5050_node` should start under the repository's ROS Humble runtime, connect to MQTT, and
publish VDA 5050 State/Connection/Factsheet messages needed by T02/T03/T04 and the full-suite live
run.

## Evidence

Reproduction command:

```sh
docker compose exec -T gazebo_sim bash -lc "source /opt/ros/humble/setup.bash && source /diagnostics_ws/install/setup.bash && source /ros2_ws/install/setup.bash && ros2 run robot_adapter ros2_to_vda5050_node --ros-args -p mqtt_host:=vda5050-mosquitto -p manufacturer:=vinrobotics_sim -p serial_number:=AMR-SIM-001"
```

Observed traceback from `/tmp/ros2_to_vda5050_node.log` in `gazebo_sim`:

```text
File "/ros2_ws/install/robot_adapter/lib/python3.10/site-packages/ros2_to_vda5050/message_factory.py", line 5, in <module>
    from datetime import UTC, datetime
ImportError: cannot import name 'UTC' from 'datetime' (/usr/lib/python3.10/datetime.py)
```

## Impact

Blocks live T01-T09 orchestration because the adapter cannot publish VDA 5050 State, Connection, or
Factsheet messages in the ROS Humble Python 3.10 runtime.

## Related context

- Test case: `standards/vda5050_test_coverage.md` (T02, T03, T04, T05/T06 observation)
- Rule: `standards/acceptance_criteria.yaml` (`VDA-STA-001`, `VDA-CON-001`, `VDA-FAC-001`)
- Task: VDA-016 full-suite live orchestration

## Validation

Resolved by replacing the Python 3.11-only `datetime.UTC` usage with `datetime.timezone.utc`.

Validation:

- `python -m pytest ros2_ws\src\robot_adapter\ros2_to_vda5050\tests -q` passed.
- After rebuilding `robot_adapter` inside `gazebo_sim`, `ros2_to_vda5050_node` advanced past the
  import path and no longer crashed on `datetime.UTC`.
