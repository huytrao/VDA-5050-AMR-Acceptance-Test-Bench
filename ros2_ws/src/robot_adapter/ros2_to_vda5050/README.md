# ros2_to_vda5050

Translates ROS 2 robot state (position, power supply, nav status, obstacles) into VDA 5050
`State`/`Connection`/`Factsheet` MQTT messages.

Sources data from the reference platform's (TurtleBot3 Waffle — see
[ADR-0009](../../../../adrs/ADR-0009-reference-robot-platform.md)) standard ROS 2 topics: `/odom`,
`/scan` (LDS-02 lidar), `/battery_state`, `/cmd_vel`.

Responsibilities:

- Publish `State` messages continuously during a mission, including required fields such as
  `powerSupply` (sourced from `/battery_state`; see `T02_state_message_validity`)
- Publish `Connection` messages on connect/disconnect/reconnect (`ONLINE` / `OFFLINE` /
  `HIBERNATING` / `CONNECTION_BROKEN`), used by `T03_connection_loss_recovery`
- Publish `Factsheet` on startup/request, used by `T04_factsheet_available`, with
  `mobileRobotKinematics: DIFFERENTIAL`; note that load/payload fields are representative
  placeholders, not a real vendor spec (Waffle is a research platform, not a load-bearing AMR —
  see ADR-0009 consequences)
- Report obstacle/blocked-path conditions (from `/scan`) as State errors, not silent stalls (see
  `T06_blocked_path_handling`)

See [specs/vda5050-protocol-reference.md](../../../../specs/vda5050-protocol-reference.md) for the
field-level contract each message type must satisfy.
