# BUG-007: State.orderId is always empty string during live T01

Status: `Resolved`

## Actual behavior

During live T01 execution the acceptance test bench subscribes to the VDA 5050
State topic and inspects `State.orderId`.  Every State message observed during
a real run carries `orderId: ""` and `orderUpdateId: 0` even after the Order
has been accepted by `vda5050_to_ros2_node` and Nav2 goals have been dispatched.

Evidence from T01 live run:

```
FAIL  T01 – orderId field empty
  Expected: non-empty orderId matching the Order.orderId sent in the test Order.
  Actual  : orderId="" in every State message published after order acceptance.
```

## Expected behavior

Per VDA 5050 §3.7.1 (State message): Once an Order is accepted, the robot must
echo back the `orderId` and `orderUpdateId` in all subsequent State messages
for the duration of that order and until a new Order replaces it.  Initial
defaults of `""` and `0` are only valid before the first Order is received.

## Evidence

- `ros2_ws/src/robot_adapter/ros2_to_vda5050/node.py` — `_publish_state`
  always builds `RobotSnapshot` with the default `order_id=""` (line 203-210).
  The node never subscribes to the Order MQTT topic so it has no way to know
  which Order is active.
- `ros2_ws/src/robot_adapter/ros2_to_vda5050/models.py` — `RobotSnapshot`
  already has `order_id`, `order_update_id`, and `last_node_id` fields with
  correct empty-string / 0 defaults, but the node never populates them.
- The companion node `vda5050_to_ros2_node` does consume the Order topic and
  extracts `orderId`, but it has no inter-node IPC to share that with
  `ros2_to_vda5050_node`.

## Impact

- **T01** (`VDA-ORD-001` / `order_schema_valid`): gate check fails because the
  State field does not reflect the active order, making `orderId` conformance
  un-verifiable from telemetry.
- **T05** (`MSN-005` / `mission_completed`): mission-completion detection by
  the test controller relies on `State.orderId` matching the sent order; an
  empty string makes detection impossible.
- Any rule that cross-references `orderId` between the sent Order and received
  State will produce false failures.

## Related context

- Test case: `standards/vda5050_test_coverage.md` (T01, T05)
- Rule: `standards/acceptance_criteria.yaml` (VDA-ORD-001, MSN-005)
- Task/PR: Fixed in the same session — see AGENT_CHANGELOG.md entry
  "Fix BUG-007 + Wire VDA-016 Live Backend".

## Validation

Fix applied in `ros2_ws/src/robot_adapter/ros2_to_vda5050/node.py`:

- Node now subscribes to the Order MQTT topic (same topic the
  `vda5050_to_ros2_node` consumes) inside `_on_mqtt_connect`.
- `_on_mqtt_message` dispatches Order payloads to `_on_order_message`,
  which caches `{_active_order_id, _active_order_update_id}` extracted
  from the payload.
- `_publish_state` passes the cached values into `RobotSnapshot`.
- Unit tests added in
  `ros2_ws/src/robot_adapter/ros2_to_vda5050/tests/test_node_order_tracking.py`
  covering: order seen → State reflects it; no order seen → defaults; updated
  order → newest values used.
- `python -m pytest ros2_ws/src/robot_adapter/test -q` passes (node-layer tests
  that are runnable without ROS 2).

Resolved after rebuilding `robot_adapter` inside `gazebo_sim` and rerunning live T01:

```text
python -m scenario_runner.t01_order_schema_validity --manufacturer vinrobotics_sim --serial-number AMR-SIM-001 --host localhost --port 1883 --state-timeout 20
...
T01_order_schema_validity (VDA-ORD-001): PASS
```
