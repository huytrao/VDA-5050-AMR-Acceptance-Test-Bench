# ADR-0009: Reference Robot Platform (TurtleBot3 Waffle)

## Status

Accepted

## Context

`ros2_ws/src/simulation/gazebo_warehouse` and `ros2_ws/src/robot_adapter` need a concrete robot to target. Prior to this
ADR, nothing in `/specs` or `/adrs` named one — `AMR-SIM-001` in
`reports/sample_acceptance_report.md` and `specs/domains.md` is only a fleet-identifier placeholder,
not a robot platform choice.

## Decision

Use the **ROBOTIS TurtleBot3 Waffle** as the reference simulated AMR for this bench, via the
official `turtlebot3`, `turtlebot3_simulations`, and `turtlebot3_navigation2` ROS 2 (Humble)
packages:

- `ros2_ws/src/simulation/gazebo_warehouse` spawns a Waffle instance into the warehouse world at a configurable
  pose
- `ros2_ws/src/robot_adapter/vda5050_to_ros2` targets Waffle's Nav2 stack: dispatches goals via the
  `NavigateToPose` action, using AMCL for localization
- `ros2_ws/src/robot_adapter/ros2_to_vda5050` sources State data from Waffle's standard topics: `/odom`
  (position), `/scan` (LDS-02 lidar, used for `T06_blocked_path_handling` obstacle detection),
  `/battery_state`, `/cmd_vel`
- Factsheet `mobileRobotKinematics` = `DIFFERENTIAL` (matches Waffle's drive type; see the
  `factsheet.schema.json` enum vendored in [ADR-0008](./ADR-0008-software-version-deployment.md)'s
  companion schema folder)

## Rationale

- Official ROS 2 Humble support with exhaustive documentation and Nav2 integration already built —
  minimizes robot bring-up risk so the project's actual subject (the T01–T09 acceptance logic) is
  where the effort goes, not reinventing a simulated robot.
- Differential-drive kinematics map directly onto a single VDA 5050 factsheet enum value with no
  ambiguity.
- Widely known in the ROS 2 community, which helps if this project is reviewed by someone who
  already knows ROS 2 tooling (recognizable stack, less to explain).

## Alternatives considered

- **MiR-like warehouse AMR** (community MiR100 Gazebo/ROS 2 packages) — more visually/thematically
  authentic as an industrial warehouse AMR, and MiR is a real vendor associated with VDA 5050 in
  practice. Rejected for now due to less mainstream tooling and higher setup effort; revisit if the
  TurtleBot3-based demo needs a more convincing visual upgrade later (would be a new ADR
  superseding this one, not a silent swap).
- **Custom minimal URDF** — full control over every factsheet/geometry field, but all of that
  modeling effort is orthogonal to what this project is actually testing. Rejected: highest effort,
  no corresponding benefit to the acceptance-test logic itself.

## Consequences

- TurtleBot3 Waffle is a small research robot, not a load-bearing industrial AMR. Factsheet fields
  like `loadSpecification` and payload capacity will carry representative/placeholder values, not a
  real vendor spec sheet. This must be stated plainly wherever a generated Factsheet or report is
  shown, so it reads as "reference platform for testing the acceptance pipeline," not as a claim
  about a real product.
- `vda5050_to_ros2` maps each VDA 5050 order node to a `NavigateToPose` goal dispatched in sequence
  — Nav2's planner will replan its own path between waypoints rather than literally reproduce a
  VDA 5050 edge's straight line. This is an approximation of "follow this order," not exact
  edge-following, and should be called out in `test_controller/scenario_runner` when scoring
  mission tests that care about path shape.
- Waypoints A/B/C (`T05_normal_mission_acceptance`) are authored as map coordinates compatible with
  Waffle's Nav2 costmap/AMCL configuration in `ros2_ws/src/simulation/gazebo_warehouse`.
- Swapping the reference platform later (e.g. to a MiR-like model) is possible without touching the
  VDA 5050 layer — only `ros2_ws/src/simulation/gazebo_warehouse` and the ROS 2 side of `ros2_ws/src/robot_adapter` are
  platform-specific.
