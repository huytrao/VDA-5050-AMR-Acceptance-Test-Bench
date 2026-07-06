# Task: VDA-021 - Wire robot_adapter to run for real

Status: `Done`
Sprint: sprint-1
Backlog item: PB-002

## Goal

Make the `robot_adapter` container actually run `vda5050_to_ros2_node` and `ros2_to_vda5050_node`
end to end (MQTT <-> ROS 2 <-> Nav2/Gazebo), instead of only building and defaulting to a bash
shell as it had since VDA-002/VDA-005 were merged.

## Background

While chasing a live video recording of the robot moving (VDA-020), the Test Bench Owner asked to
run the real VDA 5050 pipeline instead of a synthetic Nav2 goal. Investigating why the robot
wasn't moving surfaced that `ros2_ws/src/robot_adapter/Dockerfile` had never been updated past
`CMD ["bash"]` even though both nodes' console_script entry points were already registered in
`setup.py`, and that the nodes read MQTT config via ROS 2 parameters (`mqtt_host`/`mqtt_port`)
while `docker-compose.yml` only ever set `MQTT_BROKER_HOST`/`MQTT_BROKER_PORT` environment
variables the nodes never read -- so this container had never actually been run end to end via
Docker/Compose before (only via bare `ros2 run` during earlier BUG-002/005/006/007/008 live
debugging sessions).

## Related context

- ADR: `adrs/ADR-0008-software-version-deployment-release-ledger.md` (robot_adapter as the
  versioned image; this task changes its entrypoint behavior, not its versioning contract)
- ADR: `adrs/ADR-0010-repository-workspace-layout.md` (`ros2_ws/src/robot_adapter` layout)
- Spec: `specs/vda5050-spec.md` (Order -> Nav2, ROS 2 -> State/Connection/Factsheet)
- Related bugs: BUG-011 (paho-mqtt missing from the image, found while validating this task),
  BUG-012 (Nav2 fails to execute the resulting NavigateToPose goals -- found immediately after,
  out of scope for this task to fix)

## Scope

- In scope: `ros2_ws/src/robot_adapter/launch/robot_adapter.launch.py` (maps
  `MQTT_BROKER_HOST`/`PORT` and `VDA5050_MANUFACTURER`/`SERIAL_NUMBER` env vars onto both nodes'
  ROS 2 parameters); `setup.py` data_files registration for the launch dir; `package.xml`
  exec_depends for `launch`/`launch_ros`/`ros2launch` and the previously-missing `nav_msgs`
  `<depend>`; the Dockerfile `CMD` now launching both nodes; `docker-compose.yml` passing the
  VDA5050 identity env vars through.
- Out of scope: fixing BUG-012 (Nav2 navigation failure), building the T05 live mission driver
  (PB-005), any change to the nodes' own parameter-based design.

## Acceptance Criteria

- [x] `docker compose build robot_adapter` succeeds and the resulting container runs both nodes
      without crashing (`docker logs` shows no traceback/process-death).
- [x] `ros2 node list` inside the container shows `/vda5050_to_ros2` and `/ros2_to_vda5050`
      alongside every `gazebo_sim`-side node (confirms ROS 2 DDS discovery works across the two
      Docker Desktop/WSL2 containers on the shared compose bridge network).
- [x] `ros2_to_vda5050_node` publishes real `Connection` (`ONLINE`), `Factsheet`, and periodic
      `State` messages (with live TurtleBot3 odometry) to `vda5050/v3/<manufacturer>/<serial>/...`
      over the real `mosquitto` broker.
- [x] `python -m scenario_runner.run_suite` runs against the live stack (mosquitto + gazebo_sim +
      robot_adapter) end to end and produces a gate decision (still FAIL, expected -- see Known
      limitations).

## Known limitations

- BUG-012: Nav2 aborts every `NavigateToPose` goal dispatched through the now-working
  `vda5050_to_ros2_node` (`Failed to make progress` / `No valid trajectories`), reproduced with
  both a near-zero-distance goal and a genuine ~4.5 m goal, and independent of VDA-020's recording
  pipeline. This blocks any real point-to-point movement and must be fixed before a T05 live
  mission driver can be built or a "robot completes a real order" video can be recorded.
- `run_suite`'s live T01/T04/T07 checks still pass/fail on schema and message-level criteria only;
  they do not depend on Nav2 actually reaching a goal, so BUG-012 does not currently fail any
  automated check by itself.

## Definition of Done

- Implementation matches the spec
- Related ADRs respected
- Coding conventions (ADR-0007) followed
- Tests pass (no new unit tests added; validated live per Acceptance Criteria -- this task is
  infra/launch wiring, not new business logic)
- Docs/contracts updated (`docker-compose.yml` comments; this task file)
- PR reviewed and merged
