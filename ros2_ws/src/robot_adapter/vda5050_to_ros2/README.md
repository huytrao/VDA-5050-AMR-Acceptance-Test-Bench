# vda5050_to_ros2

Translates incoming VDA 5050 `Order`/`InstantActions` MQTT messages into ROS 2 navigation goals
and action calls for the AMR stack.

Responsibilities:

- Subscribe to `vda5050/v3/{manufacturer}/{serialNumber}/order` and `.../instantActions`
- Map each VDA 5050 order node to a `NavigateToPose` action goal against the reference platform's
  (TurtleBot3 Waffle — see [ADR-0009](../../../../adrs/ADR-0009-reference-robot-platform.md)) Nav2 stack,
  dispatched in sequence
- Reject orders with a stale `orderUpdateId` (see `T07_stale_order_rejection`)
- Surface rejection/errors back through `ros2_to_vda5050`'s State/errors reporting

Note: Nav2 replans its own path between dispatched goals rather than literally reproducing a VDA
5050 edge's line — this is an approximation of "follow this order," not exact edge-following (see
ADR-0009 consequences).

This is the boundary an AMR vendor typically owns and reimplements per robot. See
[ADR-0001](../../../../adrs/ADR-0001-architecture-style.md) for why this is a separate component from
`test_controller`.
