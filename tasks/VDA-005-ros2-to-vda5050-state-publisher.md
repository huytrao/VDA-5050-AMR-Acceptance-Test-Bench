# Task: VDA-005 - ROS 2 to VDA 5050 state publisher

Status: `Review`
Sprint: Unscheduled
Backlog item: PB-002

## Goal

Implement the reverse robot adapter path that publishes VDA 5050 `State`, `Connection`, and
`Factsheet` messages from TurtleBot3 Waffle ROS 2 telemetry.

## Background

The acceptance bench needs robot-originated VDA 5050 messages so T02, T03, T04, and T06 can observe
conformance, connection recovery, capability reporting, and blocked-path behavior over the same MQTT
contract used by the test controller.

## Related context

- Spec: `specs/vda5050-spec.md` (architecture, components, T01-T09 catalog)
- Spec: `specs/vda5050-protocol-reference.md` (`State`, `Connection`, `Factsheet`)
- Schema: `specs/schemas/vda5050-3.0.0/state.schema.json`,
  `connection.schema.json`, `factsheet.schema.json`
- ADR: `adrs/ADR-0001-architecture-style.md`
- ADR: `adrs/ADR-0007-coding-conventions.md`
- ADR: `adrs/ADR-0009-reference-robot-platform.md`
- Standard: `standards/vda5050_test_coverage.md` (T02, T03, T04, T06) /
  `standards/acceptance_criteria.yaml` (`VDA-STA-001`, `VDA-CON-001`, `OPS-003`, `VDA-FAC-001`,
  `SAF-001`)

## Scope

- In scope: a ROS 2 node under `ros2_ws/src/robot_adapter/ros2_to_vda5050` that reads `/odom`,
  `/scan`, `/battery_state`, and `/cmd_vel`; publishes continuous `State`; publishes retained
  `Connection`; publishes retained `Factsheet`; reports blocked paths from `/scan` as State errors.
- In scope: pure-Python payload builders and static/mock pytest coverage that can run without a
  ROS 2/Gazebo toolchain.
- Out of scope: order-to-Nav2 translation owned by VDA-002, Gazebo world setup owned by VDA-003,
  full live robot integration, and cloud gate evaluator behavior.

## Acceptance Criteria

- [x] State payloads include T02 required fields: `powerSupply`, `mobileRobotPosition`,
  `instantActionStates`, `operatingMode`, and `safetyState`.
- [x] Connection payloads cover `ONLINE`, `OFFLINE`, `HIBERNATING`, and `CONNECTION_BROKEN`.
- [x] Factsheet declares TurtleBot3 Waffle differential kinematics and clearly marks load/payload
  fields as placeholders.
- [x] `/scan` obstacle detection produces a VDA 5050 State error instead of a silent stopped state.
- [x] Tests validate payload behavior with static/mock data and document that no live ROS2/Gazebo
  validation was run in this environment.

## Known limitations

- No live ROS 2/Gazebo/MQTT run has been performed — pytest coverage is static/mock only
  (`tests/test_message_factory.py` for behavior, `tests/test_schema_conformance.py` for full
  jsonschema validation of State/Connection/Factsheet against the vendored schemas).
- The vendored factsheet schema requires `mobileRobotKinematic` but only defines the property
  `mobileRobotKinematics` (upstream naming mismatch, alongside the documented trailing-comma
  defect); the factory publishes both spellings so the payload validates either way.
- `BUG-002` (rclpy logger `TypeError` on the invalid-MQTT-message path) was found during review
  and fixed on this branch; it stays `Confirmed` until validated in a live ROS 2 runtime.
- The tolerant trailing-comma schema loader is re-implemented here (also exists in VDA-001
  `order_sender` and VDA-004 `scenario_runner` on their branches) — unify after merge.
- Order progress fields (`orderId`, node/edge state progression) are static snapshot inputs;
  wiring them to VDA-002's order execution is a post-merge integration follow-up.

## Definition of Done

- Implementation matches the spec
- Related ADRs respected
- Coding conventions (ADR-0007) followed
- Tests pass
- Docs/contracts updated if behavior changed
- PR reviewed and merged

