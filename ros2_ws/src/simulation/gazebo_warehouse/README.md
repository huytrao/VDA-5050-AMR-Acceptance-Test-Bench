# gazebo_warehouse

The simulated warehouse world used for mission-tier acceptance tests.

Contents:

- Warehouse layout with named waypoints A, B, C (used by `T05_normal_mission_acceptance`)
- Placeable obstacles for the blocked-path scenario (`T06_blocked_path_handling`)
- A spawned **TurtleBot3 Waffle** (see [ADR-0009](../../../../adrs/ADR-0009-reference-robot-platform.md))
  running its standard Nav2 + AMCL stack, at a configurable pose

This world stands in for the physical site during acceptance testing — see
[ADR-0001](../../../../adrs/ADR-0001-architecture-style.md).

## Layout (VDA-003)

- `worlds/warehouse.world` — a single 10m x 8m room (perimeter walls only) with visual markers at
  waypoints A (-3, -2), B (0, 2), C (3, -2)
- `models/blocking_obstacle/` — a spawnable 0.5m box, not baked into the static world; spawned at
  runtime by the scenario in `../scenarios/blocked_path.yaml`
- `config/waypoints.yaml` — the canonical A/B/C poses (must stay in sync with the marker poses in
  `worlds/warehouse.world` — a test in `../test/test_world_and_config.py` checks this)
- `config/nav2_params.yaml` — AMCL/planner/controller/costmap params for the Waffle, sized for
  this room
- `maps/warehouse.yaml` + `maps/warehouse.pgm` — the occupancy grid AMCL localizes against,
  generated from the same room geometry as `worlds/warehouse.world` (see AGENT_CHANGELOG.md for
  the generation script)
- `launch/warehouse_bringup.launch.py` — brings up Gazebo with `warehouse.world`, spawns the
  Waffle, and includes `nav2_bringup`'s `bringup_launch.py` with the map/params above
- `worlds/warehouse.world` → `<gui><camera>` — a fixed elevated 3/4 overview pose (southwest
  corner, ~30 deg down-tilt) so the whole 10x8 room and waypoints A/B/C stay in frame; this is
  also the view captured by the auto-recorded run video (see `docker/gazebo-sim/entrypoint.sh`
  and `docs/local-dev-setup.md`)

## Known limitations

- Not yet run in a live Gazebo/ROS 2 session in this environment (no ROS 2/colcon/Gazebo
  toolchain was available) — validated statically only (SDF/YAML well-formedness, waypoint
  cross-consistency, map/PGM dimension match; see `../test/test_world_and_config.py`). Colcon
  build, `ros2 launch`, and visual confirmation in Gazebo are still open (see the VDA-003 task
  file's Definition of Done).
- Gazebo-in-Docker GPU/software-rendering remains an open problem per
  [ADR-0011](../../../../adrs/ADR-0011-local-development-environment.md) — this task does not
  resolve it, it only produces the world/launch assets that will need it once run.
