# BUG-002: ros2_to_vda5050 node crashes with TypeError when logging invalid MQTT messages

Status: `Resolved`

## Actual behavior

`ros2_ws/src/robot_adapter/ros2_to_vda5050/node.py` (`_on_mqtt_message`, as first written on
branch `feature/VDA-005-ros2-to-vda5050-state-publisher`) called the rclpy logger with
printf-style lazy-formatting arguments:

```python
self.get_logger().warning("Ignoring invalid MQTT message on %s: %s", message.topic, error)
```

rclpy's `RcutilsLogger.warning()` accepts a single pre-formatted message string (plus keyword
options such as `throttle_duration_sec`) — it does not support `logging`-module-style positional
format args. At runtime this call raises `TypeError` instead of logging.

During VDA-016 live T01 startup, the same pattern was also reproduced in
`ros2_ws/src/robot_adapter/vda5050_to_ros2/node.py` when an Order was rejected:

```text
TypeError: RcutilsLogger.warning() takes 2 positional arguments but 3 were given
```

## Expected behavior

An invalid (non-JSON) payload on the `instantActions` topic must be logged and ignored
(no silent catch, no crash) — per ADR-0007 error-handling rules and the node's own docstring.
Instead, the very defensive path that should protect the node from a malformed message kills the
MQTT callback with an unrelated `TypeError`.

## Evidence

- Code: the call above passed 3 positional arguments to `RcutilsLogger.warning(message)`;
  rclpy's logger API (rclpy `impl/rcutils_logger.py`) formats nothing and takes no `*args`.
- Trigger 1: publish any non-JSON payload to
  `vda5050/v3/{manufacturer}/{serialNumber}/instantActions` while the node runs.
- Trigger 2 (live reproduced during VDA-016): publish a VDA 5050 Order that `vda5050_to_ros2`
  rejects; its warning logger used the same unsupported positional formatting and crashed the paho
  callback thread.

## Impact

- Any malformed InstantActions frame during an acceptance run raises inside the paho callback
  thread: the warning is never logged and, depending on paho's error handling, message dispatch
  for the node degrades — masking the real (malformed-input) problem during T02–T04 runs.
- Product code only; no test-catalog rule is violated by a robot under test.

## Related context

- Test case: `standards/vda5050_test_coverage.md` (T02/T03/T04 observe this node's output)
- Rule: `standards/acceptance_criteria.yaml` (`VDA-STA-001`, `VDA-CON-001`, `VDA-FAC-001` depend
  on this node publishing)
- Task/PR: `tasks/VDA-005-ros2-to-vda5050-state-publisher.md` (fix implemented on the same
  branch, uncommitted, 2026-07-06)

## Validation

Resolved by replacing rclpy logger calls that used positional formatting with f-strings in both
adapter nodes.

Validation:

- `python -m pytest ros2_ws\src\robot_adapter\test ros2_ws\src\robot_adapter\ros2_to_vda5050\tests -q`
  passed with `PYTHONPATH=ros2_ws/src/robot_adapter`.
- After rebuilding `robot_adapter` inside `gazebo_sim`, the adapter nodes started and live T01
  completed without the rclpy logger `TypeError`.
