# Bugs Index

Follow the bug-discovery protocol in `AGENTS.md` → "Required bug reporting" before creating a new
entry: search existing files first, use the next unused numeric ID, create from `TEMPLATE.md`, and
add a row here in the same operation.

## Open / Tracked

| ID | Title | Status | Related test case |
| --- | --- | --- | --- |
| BUG-001 | slide deck cannot scroll | Confirmed | N/A - presentation artifact |
| BUG-002 | ros2_to_vda5050 / vda5050_to_ros2 nodes crash when rclpy logger is called with printf-style args | Resolved | T01/T02/T03/T04 adapter runtime |
| BUG-003 | blocked-path errorType mismatch between ros2_to_vda5050 and mission_runner | Resolved | T06 (`SAF-001`) |
| BUG-004 | Gazebo Compose startup fails before robot can be driven | Resolved | T05/T06 live mission tier |
| BUG-005 | ros2_to_vda5050 crashes on ROS Humble Python 3.10 datetime.UTC import | Resolved | T02/T03/T04 and live full-suite observation |
| BUG-006 | ros2_to_vda5050 requires paho CallbackAPIVersion unavailable in ROS Humble image | Resolved | T02/T03/T04 and live full-suite observation |
| BUG-007 | State.orderId is always empty string during live T01 | Resolved | T01 (`VDA-ORD-001`) |
| BUG-008 | T01 live order is schema-valid but rejected by adapter because nodePosition is missing | Resolved | T01 (`VDA-ORD-001`) |
| BUG-009 | run_suite can falsely PASS unexercised T03/T05/T06/T07 scenarios | Resolved | T03/T05/T06/T07/T08/T09 |
| BUG-010 | ros2_to_vda5050 State cache regresses on stale Order messages | Resolved | T07 (`VDA-ORD-002`) |
| BUG-011 | robot_adapter Docker image is missing the paho-mqtt runtime dependency | Resolved | T01-T09 live full-suite (blocks robot_adapter container startup) |
| BUG-012 | Nav2 aborts NavigateToPose goals with "No valid trajectories" / "Failed to make progress" | Resolved | Root cause: `FollowPath` DWB config missing `max_speed_xy`/`decel_lim_x`, silently clamped to Nav2's `0.0` default. Fixed in `nav2_params.yaml`; live-verified goal SUCCEEDED to waypoint B |
| BUG-013 | Auto-recording gzclient hangs on "Preparing your world..." or aborts, producing empty/loading-only videos | Confirmed | VDA-020 recording pipeline; `./recordings/*.mp4` cannot be trusted without manually probing frames |
