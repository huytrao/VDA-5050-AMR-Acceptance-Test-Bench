# gazebo_warehouse

The simulated warehouse world used for mission-tier acceptance tests.

Contents:

- Warehouse layout with named waypoints A, B, C (used by `T05_normal_mission_acceptance`)
- Placeable obstacles for the blocked-path scenario (`T06_blocked_path_handling`)
- A spawned **TurtleBot3 Waffle** (see [ADR-0009](../../../../adrs/ADR-0009-reference-robot-platform.md))
  running its standard Nav2 + AMCL stack, at a configurable pose

This world stands in for the physical site during acceptance testing — see
[ADR-0001](../../../../adrs/ADR-0001-architecture-style.md).
