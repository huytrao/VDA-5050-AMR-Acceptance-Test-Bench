# Task: VDA-011 - mission-tier judgment logic (T03, T05, T06)

Status: `Review`
Sprint: sprint-1 (extends PB-005 alongside VDA-004/VDA-010's conformance-tier work)
Backlog item: PB-005

## Goal

Implement the judgment logic for the mission tier — T03 (`connection_loss_recovery`), T05
(`normal_mission_acceptance`), T06 (`blocked_path_handling`) — in
`test_controller/scenario_runner/mission_runner.py`.

## Background

`ADR-0003` groups T03, T05, T06 as the mission tier, driven against
`ros2_ws/src/simulation/gazebo_warehouse` and `ros2_ws/src/simulation/scenarios` (delivered by
VDA-003, not yet merged) via `test_controller/scenario_runner` (also being extended in parallel by
VDA-004 for T01 and VDA-010 for T04/T07). Picked up in its own new file (`mission_runner.py`) to
avoid a logic-level conflict with those two.

There is no live ROS 2/Gazebo/MQTT toolchain in this environment (confirmed during VDA-003), so
this task delivers judgment functions only: given an already-observed sequence of State/Connection
messages, decide pass/fail. Driving a real scenario (sending orders, subscribing to a live broker)
is out of scope here.

## Related context

- Spec: `specs/api-contracts.md` → "Scenario Runner validators"
  (`validate_connection_recovery(disconnect_at, recover_by) -> ValidationResult`)
- ADR: `adrs/ADR-0003-testing-acceptance-strategy.md`
- Standard: `standards/vda5050_test_coverage.md` (T03, T05, T06) / `standards/acceptance_criteria.yaml`
  (`VDA-CON-001`, `OPS-003`, `MSN-005`, `SAF-001`)

## Scope

- In scope: `evaluate_normal_mission(route, states)`, `evaluate_blocked_path(collision_count,
  states)`, `validate_connection_recovery(disconnect_at, recover_by, connection_states,
  reconnect_threshold_seconds=10.0)` — pure judgment functions operating on already-collected
  message sequences.
- **Defines a new convention this task needed to make T06 checkable at all**: VDA 5050's `State`
  schema has no standard "blocked" enum, only a free-text `errors[].errorType`. This task defines
  `BLOCKED_PATH_ERROR_TYPE = "obstacleBlockingPath"` as the errorType `ros2_to_vda5050` (VDA-005)
  should emit when `/scan` detects an obstacle on the path. **VDA-005 must adopt this exact string**
  for T06 to be checkable end to end — flagged here since it is a real coordination point between
  two parallel branches, not something to leave implicit.
- Out of scope (explicit follow-up, not delivered here): live orchestration (sending orders via
  `order_sender`/VDA-001, subscribing to a real broker, driving Gazebo/VDA-003, reading
  `ros2_ws/src/simulation/scenarios/*.yaml` from disk) — needs those branches merged and a real
  ROS 2/Gazebo/MQTT stack to test against, neither of which exists in this environment.

## Acceptance Criteria

- [x] `evaluate_normal_mission` passes only when the route is fully consumed (no pending
  `nodeStates`/`edgeStates`) and no observed State reported `errors`
- [x] `evaluate_blocked_path` passes only when `collision_count == 0` and at least one State
  reports the `BLOCKED_PATH_ERROR_TYPE` error
- [x] `validate_connection_recovery` matches the exact signature named in
  `specs/api-contracts.md`, passes only within the OPS-003 threshold and with a
  `CONNECTION_BROKEN` → `ONLINE` transition observed
- [ ] Wired into a real running scenario (deferred — needs VDA-001/VDA-003/VDA-005 merged)
- [ ] `BLOCKED_PATH_ERROR_TYPE` convention confirmed/adopted by VDA-005 (coordination follow-up)

## Definition of Done

- Implementation matches `specs/api-contracts.md` and ADR-0003 — met for the judgment logic in
  scope; live orchestration is an explicit, tracked deferral
- Coding conventions (ADR-0007) followed: type hints, no bare `except`, no mutable default
  arguments, Google-style docstrings, structured logging
- Tests pass: `pytest test_controller/scenario_runner/tests -q` → 14 passed (real execution; no
  ROS 2/Gazebo dependency in this package)
- Docs updated: this task file documents the new `BLOCKED_PATH_ERROR_TYPE` convention that VDA-005
  needs to adopt
- PR not yet opened — status `Review`, pending user review of this worktree
  (`feature/VDA-011-mission-runner`)
