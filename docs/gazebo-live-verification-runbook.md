# Gazebo Live Verification Runbook (PB-010)

Status: investigation + runbook, **not yet executed end to end**. See "What was actually verified
in this session" below for what is real evidence versus what is a documented-but-untested step.

## Goal

Spawn TurtleBot3 Waffle (reference platform, ADR-0009) into `gazebo_warehouse` (VDA-003), localize
it with AMCL, and confirm Nav2 can drive it through waypoints A → B → C — the live counterpart to
the static/offline validation VDA-003 already did (world/config consistency, no live Gazebo run).

## What was actually verified in this session

This session's environment has no native ROS 2/Gazebo/`colcon` toolchain (confirmed:
`scripts/verify_gazebo_env.sh`). Docker Desktop, however, **is** installed and its daemon **is**
running here — that was not previously confirmed in this repository's history (VDA-003's notes
only say "no colcon/gazebo/ros2 on PATH", not "no Docker"). Concretely, in this session:

- `docker pull hello-world` succeeded — Docker Hub is reachable from this sandbox.
- `docker info` shows the daemon running under a `docker-desktop` WSL2 VM (12 CPUs, 3.5 GiB
  allocated, `Runtimes: runc io.containerd.runc.v2 nvidia`).
- `docker run --rm --gpus all nvidia/cuda:12.4.1-base-ubuntu22.04 nvidia-smi` **failed** with:
  ```
  nvidia-container-cli: initialization error: WSL environment detected but no adapters were found
  ```
  This is real, not speculative: an `nvidia` runtime is *registered* with Docker Desktop, but there
  is no actual NVIDIA GPU exposed to this environment, so GPU passthrough does not work here. This
  directly confirms the problem ADR-0011 flagged as open ("Gazebo/ROS 2 typically needs GPU
  passthrough or software rendering... known open problem for PB-010").
- A software-rendering (llvmpipe/Mesa) headless `glxinfo` smoke test was started
  (`docker run -e LIBGL_ALWAYS_SOFTWARE=1 ubuntu:22.04 ... xvfb-run -a glxinfo -B`) but did not
  finish within this session's time budget (timed out during `apt-get install`). **Left as an open
  next step** — do not assume it would pass or fail; rerun it without the time pressure this
  session had.

## Steps to actually run T05/T06 live (for someone with the toolchain)

These are concrete and ordered, but have not been executed in this repository yet.

1. **Get a ROS 2 Humble + Gazebo classic environment.** Either:
   - Native: install ROS 2 Humble + `ros-humble-gazebo-ros-pkgs` + `ros-humble-turtlebot3*` per
     [docs/local-dev-setup.md](../docs/local-dev-setup.md), or
   - Containerized: `docker run -it --rm osrf/ros:humble-desktop-full` (or build a project-specific
     image per VDA-009's Dockerfile once that lands), with `-e LIBGL_ALWAYS_SOFTWARE=1` if no GPU
     passthrough is available (see the GPU/software-rendering section below).
2. **Build the workspace**: `cd ros2_ws && colcon build --symlink-install && source
   install/setup.bash`.
3. **Launch**: `ros2 launch simulation warehouse_bringup.launch.py` (from VDA-003;
   `ros2_ws/src/simulation/launch/warehouse_bringup.launch.py`). Confirm in the Gazebo GUI (or
   `gzserver` logs if headless) that:
   - The world loads with the three waypoint markers and no unexpected collisions.
   - TurtleBot3 Waffle spawns at `x=-3.0, y=-2.0, yaw=0.0` (waypoint A, per
     `gazebo_warehouse/config/waypoints.yaml`).
4. **Confirm AMCL localizes**: `ros2 topic echo /amcl_pose` should converge near the spawn pose
   within a few seconds of the particle filter initializing.
5. **Send a Nav2 goal** (standing in for a real VDA 5050 Order until VDA-001/VDA-002/VDA-005 are
   merged and wired together): `ros2 action send_goal /navigate_to_pose
   nav2_msgs/action/NavigateToPose "{pose: {header: {frame_id: map}, pose: {position: {x: 0.0, y:
   2.0}}}}"` (waypoint B). Confirm the robot actually moves and Nav2 reports success.
6. Repeat 5 for waypoint C, then for T06, spawn `gazebo_warehouse/models/blocking_obstacle` at the
   pose in `waypoints.yaml` (`obstacle_spawn_pose`) after the robot passes B, and confirm Nav2's
   local costmap/DWB controller replans instead of colliding.

## GPU / software-rendering-in-Docker (ADR-0011 open problem)

| Option | What it is | Tradeoffs | Recommended for |
| --- | --- | --- | --- |
| **NVIDIA Container Toolkit passthrough** | Real GPU rendering inside a container (`--gpus all` + `nvidia-container-toolkit` on the host) | Fastest, most faithful rendering; requires an actual NVIDIA GPU + driver + toolkit on the host — **confirmed absent in this session's sandbox** | A developer's own machine with a real NVIDIA GPU; not CI runners without GPU-backed hosts |
| **Software rendering (llvmpipe/Mesa, `LIBGL_ALWAYS_SOFTWARE=1`)** | CPU-rendered OpenGL via Mesa's llvmpipe driver | No GPU needed at all; noticeably slower rendering (this matters for `gzclient`/GUI, much less for headless `gzserver` physics-only runs); works in any container host | CI runners (headless, physics/collision correctness is what T05/T06 actually check — visual fidelity is not) |
| **`gzserver` headless (no `gzclient`)** | Run only the physics/sensor server, skip the GUI client entirely | Removes the GPU rendering requirement almost entirely for automated test runs, since `scenario_runner` only needs topic data, not a viewport | **Recommended for CI running T05/T06 automatically** — combine with software rendering as a fallback for any GUI-dependent tooling |
| **Xvfb + `gzclient`** | Virtual framebuffer so GUI tools still run in a container without a real display | Needed only if something requires an actual X display (e.g. screenshot-based debugging); adds Xvfb as another moving part | Occasional debugging, not routine CI |

**Recommendation**:
- **For CI running T05/T06 automatically**: `gzserver` headless + `LIBGL_ALWAYS_SOFTWARE=1` as a
  belt-and-suspenders fallback for any component that still touches OpenGL (e.g. sensor plugins
  using GPU ray tracing) — no GPU dependency, matches what was actually confirmed available in a
  sandbox like this one.
- **For a live demo to a recruiter/hiring manager**: prefer a real GPU (native install or
  `--gpus all` passthrough on a machine that actually has one) for a responsive `gzclient` GUI —
  this session's sandbox specifically could not do this (no adapters found), so plan the demo
  machine accordingly rather than assuming any Docker host works.

## Remaining work / blockers

- The actual live run (steps 1-6 above) has not been performed — needs a real ROS 2 Humble +
  Gazebo environment, native or containerized, which this session's sandbox cannot provide (no GPU;
  the full `osrf/ros:humble-desktop-full` image is multi-gigabyte and was not pulled in this
  session given the time budget).
- The software-rendering (llvmpipe) smoke test did not finish in this session — rerun
  `docker run --rm -e LIBGL_ALWAYS_SOFTWARE=1 ubuntu:22.04 bash -c "apt-get update && apt-get
  install -y mesa-utils xvfb libgl1-mesa-dri && xvfb-run -a glxinfo -B"` without a tight time
  budget to get a real answer before committing to that approach for CI.
- Once VDA-001 (order_sender), VDA-002/VDA-005 (robot_adapter both directions), and VDA-003
  (this world) are merged, step 5 above should be replaced with an actual VDA 5050 Order sent via
  `order_sender`, not a raw Nav2 action call.
