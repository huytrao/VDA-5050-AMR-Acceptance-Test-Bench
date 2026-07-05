# BUG-002: ros2_to_vda5050 node crashes with TypeError when logging invalid MQTT messages

Status: `Confirmed`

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

## Expected behavior

An invalid (non-JSON) payload on the `instantActions` topic must be logged and ignored
(no silent catch, no crash) — per ADR-0007 error-handling rules and the node's own docstring.
Instead, the very defensive path that should protect the node from a malformed message kills the
MQTT callback with an unrelated `TypeError`.

## Evidence

- Code: the call above passed 3 positional arguments to `RcutilsLogger.warning(message)`;
  rclpy's logger API (rclpy `impl/rcutils_logger.py`) formats nothing and takes no `*args`.
- Trigger: publish any non-JSON payload to
  `vda5050/v3/{manufacturer}/{serialNumber}/instantActions` while the node runs.
- Not reproduced live in this environment (no ROS 2 runtime available — rclpy not installed);
  confirmed by direct code/API evidence. No reproduction evidence was invented.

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

Fix replaces the call with an f-string (`get_logger().warning(f"...")`). Verified by code
inspection and `python -m compileall`; pytest suite passes (schema/payload behavior unaffected).
Live ROS 2 runtime validation is still pending (no ROS 2 environment here) — do not mark
`Resolved` until the node has run against a real rclpy logger, e.g. during VDA-012/live-spawn
work.
