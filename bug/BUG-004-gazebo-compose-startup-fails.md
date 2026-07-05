# BUG-004: Gazebo Compose startup fails before robot can be driven

Status: `Resolved`

## Actual behavior

Running `docker compose up gazebo_sim` starts ROS 2/Gazebo processes, but the live demo does not
reach a usable robot state. The Nav2 lifecycle manager fails to load `libdiagnostic_updater.so`,
and TurtleBot3 spawning fails because `/spawn_entity` is unavailable.

## Expected behavior

The `gazebo_sim` service should launch the warehouse world, expose Gazebo's `/spawn_entity`
service, spawn TurtleBot3 Waffle at waypoint A, and bring up enough navigation stack for a user to
send goals toward waypoints B and C.

## Evidence

User-provided and local `docker compose logs gazebo_sim` output showed:

```text
Failed to load node 'lifecycle_manager_navigation' ... libdiagnostic_updater.so: cannot open shared object file
Service /spawn_entity unavailable. Was Gazebo started with GazeboRosFactory?
spawn_entity.py ... process has died ... exit code 1
```

Local inspection also showed `libnav2_lifecycle_manager_core.so` has a runtime dependency on
`libdiagnostic_updater.so`.

## Impact

Users following `docs/local-dev-setup.md` cannot see the robot spawned and cannot drive it through
the T05/T06 waypoint demo from Docker Compose.

## Related context

- Test case: `standards/vda5050_test_coverage.md` (T05/T06 live mission tier)
- Rule: `standards/acceptance_criteria.yaml` (`MSN-005`, `SAF-001`)
- Task/PR: VDA-012 Gazebo live spawn/Nav2/AMCL verification and Compose continuation

## Validation

Resolved in the VDA-012 Gazebo Compose startup fix:

- `docker compose build gazebo_sim` succeeded after building a diagnostics overlay that provides
  `libdiagnostic_updater.so`.
- `docker compose up -d --no-build gazebo_sim` started the warehouse world.
- `/spawn_entity` was present and `spawn_entity.py` logged `Successfully spawned entity [waffle]`.
- `/tf_static` was published by `robot_state_publisher`, and `tf2_echo map base_footprint`
  reported the robot pose near waypoint A.
- `/navigate_to_pose` was present, accepted a goal to waypoint B, and emitted feedback with
  changing pose values, confirming the robot can be driven from the Compose-launched stack.

Remaining limitation: this validation proves startup, spawn, localization, and goal acceptance with
movement feedback. It does not yet prove T05 completion at waypoint B/C or tune Nav2 well enough
for a PASS result.
