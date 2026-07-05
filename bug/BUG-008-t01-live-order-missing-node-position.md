# BUG-008: T01 live order is schema-valid but rejected by adapter because nodePosition is missing

Status: `Resolved`

## Actual behavior

The live T01 run published an Order successfully, but the robot State did not reflect the new
`orderId`. The Order-to-ROS bridge rejected the Order before dispatching Nav2 goals because each
navigable node must include `nodePosition`.

## Expected behavior

T01 should send an Order that is both VDA 5050 schema-valid and accepted by this repository's
reference `vda5050_to_ros2` adapter so the State echo can be judged live.

## Evidence

Live command:

```sh
python -m scenario_runner.t01_order_schema_validity --manufacturer vinrobotics_sim --serial-number AMR-SIM-001 --host localhost --port 1883 --state-timeout 15
```

Observed failure before fix:

```text
T01_order_schema_validity: sent Order 81eb64d7-7c64-46a8-9e95-6693d3d40e15, waiting 15.0s for State
T01_order_schema_validity (VDA-ORD-001): FAIL
  - State does not reflect the new orderId: expected '81eb64d7-7c64-46a8-9e95-6693d3d40e15', got ''
```

The existing `Vda5050OrderBridge._node_to_goal()` rejects nodes without `nodePosition` using
`reason_code="invalid_node_position"`.

## Impact

Blocked live full-suite orchestration at T01 because the first Order could not be accepted by the
live adapter path.

## Related context

- Test case: `standards/vda5050_test_coverage.md` (T01)
- Rule: `standards/acceptance_criteria.yaml` (`VDA-ORD-001`)
- Task: VDA-016 full-suite live orchestration

## Validation

Resolved by adding a default waypoint `nodePosition` to `build_t01_order()`.

Validation:

```text
python -m scenario_runner.t01_order_schema_validity --manufacturer vinrobotics_sim --serial-number AMR-SIM-001 --host localhost --port 1883 --state-timeout 20
...
T01_order_schema_validity (VDA-ORD-001): PASS
```
