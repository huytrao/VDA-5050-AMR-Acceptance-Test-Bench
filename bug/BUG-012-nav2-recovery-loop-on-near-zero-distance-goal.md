# BUG-012: Nav2 aborts NavigateToPose goals with "No valid trajectories" / "Failed to make progress"

Status: `Resolved`

## Actual behavior

Every live `NavigateToPose` goal sent to the TurtleBot3 in `gazebo_sim` -- both a near-zero-distance
one (T01's order, target == the robot's own spawn/AMCL initial pose) and a genuinely distant one
(a manually sent goal to waypoint B, `(0.0, 2.0)`, ~4.5 m away) -- ends the same way:
`controller_server` cycles `Passing new path to controller` for several seconds, then logs
`Failed to make progress` or `No valid trajectories out of 0!`, aborts the `follow_path` action,
optionally runs a `backup`/`wait` recovery behavior, and repeats until `bt_navigator` finally logs
`Goal failed`. The robot visibly rotates/backs up in place and never reaches either target
(observed and reported by the Test Bench Owner while watching the live Gazebo GUI: "sao nó cứ đi
dò qua dò lại mà không có tới đích vậy" / "sao nó cứ đứng yên và quay qua quay lại à").

Gazebo log evidence (2026-07-06, container `vda5050-gazebo-sim`), from the manual waypoint-B goal:

```
[controller_server]: Passing new path to controller.
[controller_server]: Passing new path to controller.
[controller_server]: ERROR: Failed to make progress
[controller_server]: [follow_path] [ActionServer] Aborting handle.
[controller_server]: WARN: Control loop missed its desired rate of 20.0000Hz
[controller_server]: ERROR: No valid trajectories out of 0!
[controller_server]: ERROR: No valid trajectories out of 20!
[bt_navigator]: [navigate_to_pose] [ActionServer] Aborting handle.
[bt_navigator]: ERROR: Goal failed
```

A CPU-contention theory was tested and ruled out: stopping VDA-020's second (recording) `gzclient`
+ `ffmpeg` + `Xvfb` entirely (freeing significant CPU) and resending the same waypoint-B goal
reproduced the identical `Failed to make progress` / `No valid trajectories` sequence, so the
extra recording client is not the cause. `Control loop missed its desired rate of 20.0000Hz`
warnings are still present and point at real-time/DWB tuning (or general CPU-only-rendering load
per ADR-0011) rather than anything VDA-020/VDA-021 added.

## Expected behavior

A `NavigateToPose` goal to a reachable point inside the mapped room (e.g. waypoint B, well clear
of walls) should produce a valid DWB trajectory and result in `bt_navigator` reporting
`Goal succeeded`, with the robot visibly driving to the target.

## Evidence

- `test_controller/scenario_runner/t01_order_schema_validity.py`'s `DEFAULT_T01_NODE_POSITION`
  (`x=-3.0, y=-2.0`) matches the TurtleBot3's spawn pose and AMCL's `initial_pose`
  (`ros2_ws/src/simulation/gazebo_warehouse/config/nav2_params.yaml`) -- this is intentional for
  T01 (schema/State round trip only), but it means the very first live order this repo has ever
  sent to a running Nav2 stack (via VDA-021's `robot_adapter` wiring) was a trivial one, so this
  Nav2-level failure was never observed before today's live run.
- A manual `ros2 action send_goal /navigate_to_pose ...` to waypoint B `(0.0, 2.0)` -- a real,
  ~4.5 m, wall-clear target -- reproduced the same failure independent of T01/T07/order_bridge,
  confirming the problem is in the Nav2/DWB/costmap configuration itself, not the VDA 5050 order
  dispatch path.
- Reproduced with and without VDA-020's recording pipeline running (see CPU-contention note
  above), ruling that variable out.

## Impact

- Blocks any real point-to-point navigation in this environment, not just a specific test case --
  this must be resolved before a live T05 (`A -> B -> C` mission) driver can be built (PB-005), and
  before this Gazebo/Nav2 setup can be trusted for any recorded demonstration of the robot
  actually completing an order.

## Related context

- Task: `tasks/VDA-021-robot-adapter-live-wiring.md` (the live run that first exposed this)
- Backlog: PB-005 (T05 A -> B -> C live mission driver, not yet implemented) and PB-010 ("Live
  spawn/AMCL/Nav2 run itself still not performed" -- this is that live run, and it surfaced a real
  configuration gap)
- Component: `ros2_ws/src/simulation/gazebo_warehouse/config/nav2_params.yaml` (DWB controller /
  costmap / recovery behavior tuning); possibly `ros2_ws/src/simulation/gazebo_warehouse/worlds/`
  and `maps/warehouse.yaml` (map-vs-world geometry agreement, footprint fit)

## Root cause

`ros2_ws/src/simulation/gazebo_warehouse/config/nav2_params.yaml`'s `FollowPath` (DWB) block
never set `max_speed_xy`/`min_speed_xy`/`min_speed_theta`/`decel_lim_x`/`decel_lim_theta`, nor
`vx_samples`/`vy_samples`/`vtheta_samples`. Two independent problems stacked:

1. Missing `vx_samples`/`vy_samples`/`vtheta_samples` left DWB's `StandardTrajectoryGenerator`
   using low-resolution defaults for the velocity-sample grid.
2. The real root cause: `max_speed_xy` and `min_speed_xy` were unset, which falls back to Nav2's
   own internal default of `0.0` (confirmed live via `ros2 param dump /controller_server`, which
   showed `max_speed_xy: 0.0`, `min_speed_xy: 0.0`, `decel_lim_x: 0.0`, `decel_lim_y: 0.0`,
   `decel_lim_theta: 0.0` despite `max_vel_x: 0.22` being set). `max_speed_xy` clamps the overall
   linear speed magnitude (`sqrt(vx^2+vy^2)`) of every DWB-sampled candidate trajectory
   independently of `max_vel_x`/`min_vel_x` -- with it pinned at `0.0`, every sampled trajectory
   was forced to `vx ~= 0`, so the robot could only rotate in place. This was confirmed directly
   by capturing the `/evaluation` topic (`dwb_msgs/msg/LocalPlanEvaluation`) during a live goal:
   all candidate trajectories had an identical, near-zero `vx` (`0.0025`). The only real
   translation ever observed was backward drift, which came from the `backup` recovery behavior
   (a separate behavior-tree action, unrelated to DWB/`FollowPath`) firing after
   `SimpleProgressChecker` repeatedly timed out.

## Fix

Added the missing DWB kinematic parameters to `FollowPath` in
`ros2_ws/src/simulation/gazebo_warehouse/config/nav2_params.yaml` (and synced to the mounted
`ros2_ws/install/.../nav2_params.yaml` copy, which is a plain `cp`, not a symlink, since this repo
was built without `colcon build --symlink-install`):

```yaml
max_speed_xy: 0.22   # matches max_vel_x; robot is diff-drive so vy is always 0
min_speed_xy: 0.0
min_speed_theta: 0.0
decel_lim_x: -2.5
decel_lim_theta: -3.2
vx_samples: 20
vy_samples: 5
vtheta_samples: 20
```

## Validation

Fixed and live-verified in `vda5050-gazebo-sim` on 2026-07-06. After applying the fix and
restarting the container:

- Sent `ros2 action send_goal /navigate_to_pose` to waypoint B `(0.0, 2.0)`, ~4.5 m from the
  TurtleBot3's spawn/AMCL initial pose `(-3.0, -2.0)`.
- `/odom` samples showed continuous forward progress across the full run: first
  `(-2.99, -2.00)` -> mid `(-1.41, -0.17)` -> last `(0.26, 1.89)`, i.e. real translation toward
  the goal, not rotation-in-place or backward drift.
- Final result: `Goal finished with status: SUCCEEDED`.
- `number_of_recoveries: 3` were logged during the run (consistent with `Control loop missed its
  desired rate of 20.0000Hz` warnings under this CPU-only-rendering environment, ADR-0011) but no
  longer prevented the goal from completing.

This unblocks PB-005 (T05 `A -> B -> C` live mission driver) and PB-010's live-navigation gap.
