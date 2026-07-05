# Task: VDA-003 - Minimal Gazebo warehouse world (waypoints A/B/C)

Status: `Review`
Sprint: sprint-1
Backlog item: PB-003 (also delivers the spawn/configure part of PB-010)

## Goal

Provide a minimal Gazebo warehouse world with named waypoints A/B/C, a spawnable obstacle, and a
TurtleBot3 Waffle running Nav2 + AMCL, so `T05_normal_mission_acceptance` and
`T06_blocked_path_handling` have a concrete environment to run against.

## Background

`ros2_ws/src/simulation` existed only as an empty `ament_python` package skeleton (ADR-0010).
Nothing defined the actual room geometry, waypoint poses, map, or bringup launch needed for the
reference platform (TurtleBot3 Waffle, ADR-0009) to navigate a scripted mission.

## Related context

- Spec: `specs/vda5050-spec.md`, `specs/domains.md` (fleet id `AMR-SIM-001`)
- ADR: `adrs/ADR-0009-reference-robot-platform.md` (Waffle, Nav2/AMCL, topics),
  `adrs/ADR-0010-repository-workspace-layout.md` (ros2_ws/src layout),
  `adrs/ADR-0011-local-development-environment.md` (Gazebo-in-Docker GPU problem, still open)
- Standard: `standards/vda5050_test_coverage.md` (T05, T06)

## Scope

- In scope: `worlds/warehouse.world`, `models/blocking_obstacle/`, `config/waypoints.yaml`,
  `config/nav2_params.yaml`, `maps/warehouse.yaml` + `.pgm`, `launch/warehouse_bringup.launch.py`,
  and the two scenario data files (`scenarios/normal_mission.yaml`,
  `scenarios/blocked_path.yaml`) describing how T05/T06 use this world.
- Out of scope: `order_sender` (VDA-001), `robot_adapter`/`vda5050_to_ros2` (VDA-002),
  `scenario_runner`'s scenario-YAML schema/validator, solving Gazebo-in-Docker GPU rendering
  (remains open per ADR-0011).

## Acceptance Criteria

- [x] `worlds/warehouse.world` defines a room with waypoint markers at A/B/C
- [x] A spawnable obstacle model exists for T06, separate from the static world
- [x] `config/waypoints.yaml` is the single source of truth for A/B/C poses, consistent with the
      world file's marker poses (enforced by a test)
- [x] A Nav2 params file and an occupancy-grid map exist, sized to the room
- [x] A launch file brings up world + Waffle + Nav2/AMCL together
- [x] Static validation passes (SDF/YAML well-formedness, cross-file consistency, PGM/YAML
      dimension match)
- [ ] Live Gazebo run confirms the robot actually localizes and navigates the room (not possible
      in this environment - no ROS 2/colcon/Gazebo toolchain available; tracked as remaining work
      below)

## Definition of Done

- Implementation matches the spec
- Related ADRs respected
- Coding conventions (ADR-0007) followed
- Tests pass (`ros2_ws/src/simulation/test/test_world_and_config.py`, 8/8 passing - static checks
  only, see Remaining work)
- Docs/contracts updated (`gazebo_warehouse/README.md`, `scenarios/README.md`)
- PR reviewed and merged
- **Remaining work**: this environment has no `colcon`, `ros2`, or `gazebo` executable available,
  so `colcon build`, `ros2 launch simulation warehouse_bringup.launch.py`, and visual confirmation
  that the Waffle spawns/localizes/navigates correctly were not performed. A machine with the
  ROS 2 Humble + Gazebo + TurtleBot3 packages installed must run this before the task is fully
  `Done` (not just `Review`).
