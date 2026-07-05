# Task: VDA-002 - robot_adapter Order to Nav2 goal bridge

Status: `Done`
Sprint: `planning/sprints/sprint-1.md`
Backlog item: `PB-002`

## Goal

Implement the `vda5050_to_ros2` side of `robot_adapter`: subscribe to VDA 5050 Order and
InstantActions MQTT topics and translate accepted Order nodes into sequential Nav2
`NavigateToPose` goals for the TurtleBot3 Waffle reference platform.

## Background

Sprint 1 needs the minimum robot-side boundary component so a fleet-manager-style test controller
can send real VDA 5050 traffic over MQTT and drive the simulated AMR through ROS 2/Nav2. This
serves T01 order acceptance, T05 mission execution, and the T07 stale `orderUpdateId` rejection
path.

## Related context

- Spec: `specs/vda5050-spec.md` (components and T01-T09 catalog)
- Protocol: `specs/vda5050-protocol-reference.md` (Order and InstantActions fields)
- ADR: `adrs/ADR-0001-architecture-style.md`
- ADR: `adrs/ADR-0007-coding-conventions.md`
- ADR: `adrs/ADR-0009-reference-robot-platform.md`
- Standard: `standards/vda5050_test_coverage.md` (T01, T05, T07) /
  `standards/acceptance_criteria.yaml` (`VDA-ORD-001`, `MSN-005`, `VDA-ORD-002`)

## Scope

- In scope: MQTT topic constants, Order parsing, stale update rejection, sequential Nav2 goal
  dispatch, event/rejection handoff surface for future `ros2_to_vda5050`, ROS 2 node entry point,
  and pytest coverage with mocked Nav2 dispatch.
- Out of scope: `order_sender`, `ros2_to_vda5050` State publishing, Gazebo world setup, live Nav2
  or TurtleBot3 validation.

## Acceptance Criteria

- [x] Package subscribes to `vda5050/v3/{manufacturer}/{serialNumber}/order` and
  `vda5050/v3/{manufacturer}/{serialNumber}/instantActions`.
- [x] Accepted Order nodes with `nodePosition` are converted into sequential Nav2
  `NavigateToPose` dispatch requests.
- [x] Orders with stale `orderUpdateId` are rejected and not dispatched.
- [x] Rejections are stored through a small interface that `ros2_to_vda5050` can later read for
  State/error reporting.
- [x] Topic strings are centralized in a shared constants module.
- [x] Tests cover parsing/dispatch/rejection behavior with a mocked Nav2 action dispatcher.

## Definition of Done

- Implementation matches the spec
- Related ADRs respected
- Coding conventions (ADR-0007) followed
- Tests pass
- Docs/contracts updated if behavior changed
- PR reviewed and merged
