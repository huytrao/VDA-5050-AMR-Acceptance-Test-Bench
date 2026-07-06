# BUG-010: ros2_to_vda5050 State cache regresses on stale Order messages

Status: `Resolved`

## Actual behavior

`vda5050_to_ros2.order_bridge` correctly rejects stale Order updates when `orderUpdateId` is lower
than the latest accepted update for the same `orderId`. However, `ros2_to_vda5050.node` also
subscribes to the Order MQTT topic and cached every incoming `orderId`/`orderUpdateId` without
checking monotonicity. During T07, a stale resend could therefore make outgoing State messages
regress to the stale `orderUpdateId` even though the bridge rejected the command path.

## Expected behavior

For T07, after a newer Order update is accepted, State messages must not regress to an older
`orderUpdateId` for the same `orderId`. The State publisher should ignore stale Order identities
when maintaining its State cache.

## Evidence

Code evidence:

- `ros2_ws/src/robot_adapter/vda5050_to_ros2/order_bridge.py` rejects
  `order_update_id < latest_update_id` with `stale_order_update_id`.
- Before this fix, `ros2_ws/src/robot_adapter/ros2_to_vda5050/node.py` assigned
  `_active_order_update_id = order_update_id` for every incoming Order payload.
- Added regression test
  `ros2_ws/src/robot_adapter/ros2_to_vda5050/tests/test_node_order_tracking.py::test_order_tracking_ignores_stale_update_for_same_order`.

## Impact

T07 (`VDA-ORD-002`) could fail in live full-suite runs because the reported State would appear to
apply the stale update. That also affects T08/T09 because the gate decision consumes the
`stale_order_rejected` check.

## Related context

- Test case: `standards/vda5050_test_coverage.md` (T07 stale_order_rejection)
- Rule: `standards/acceptance_criteria.yaml` (`VDA-ORD-002`)
- Task: VDA-017 live T07 stale-order driver

## Validation

Resolved by tracking the latest cached `orderUpdateId` per `orderId` in `ros2_to_vda5050.node` and
ignoring lower updates for the same order.

Validation:

```text
PYTHONPATH=test_controller;cloud;ros2_ws/src/robot_adapter python -m pytest test_controller\scenario_runner\tests\test_run_suite.py ros2_ws\src\robot_adapter\ros2_to_vda5050\tests\test_node_order_tracking.py -q
27 passed
```
