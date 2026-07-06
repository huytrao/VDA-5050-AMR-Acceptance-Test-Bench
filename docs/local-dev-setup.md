# Local Development Setup

See [ADR-0011](../adrs/ADR-0011-local-development-environment.md) for why Docker Compose is the
entry point, and [ADR-0010](../adrs/ADR-0010-repository-workspace-layout.md) for why the repo is
split into `ros2_ws/` (ROS 2) and plain Python packages (`test_controller`, `cloud`).

## Prerequisites

- Docker + Docker Compose
- Python 3.11+ (for `test_controller`, `cloud`)
- ROS 2 Humble + colcon (for `ros2_ws` — `robot_adapter`, `simulation`)

## 1. Start the MQTT broker

```sh
docker compose up -d mosquitto
```

Broker listens on `localhost:1883`, unauthenticated (MVP scope only — see ADR-0002).

## 2. Build the ROS 2 workspace

```sh
cd ros2_ws
colcon build --symlink-install
source install/setup.bash
```

## 3. Install the Python components

```sh
pip install -e test_controller[dev]
pip install -e cloud[dev]
```

## 4. Run the Gazebo warehouse simulation (with GUI)

```sh
docker compose up gazebo_sim
```

- Opens the Gazebo GUI with the VDA-003 warehouse world (waypoints A/B/C) and a TurtleBot3
  Waffle spawned at waypoint A. Nav2/AMCL come up too by default; set `GAZEBO_USE_NAV2=false`
  for a lighter world-plus-robot-only run.
- **Windows 11 + Docker Desktop**: the GUI displays through the WSLg X11 socket
  (`/run/desktop/mnt/host/wslg/.X11-unix`, already wired in `docker-compose.yml`) — no X server
  install needed. Rendering is CPU-only (llvmpipe), so expect a modest frame rate.
- **Linux host**: change the X11 volume to `/tmp/.X11-unix:/tmp/.X11-unix` and run
  `xhost +local:` first.
- First start builds the colcon workspace inside the container (into `ros2_ws/build|install|log`,
  gitignored) and the image build downloads several GB (`osrf/ros:humble-desktop-full` + Nav2 +
  TurtleBot3 packages).
- **Every run is recorded automatically** to `./recordings/warehouse_<timestamp>.mp4`
  (`docker/gazebo-sim/entrypoint.sh`). WSLg's interactive `DISPLAY` blocks raw X11 screen
  capture, so recording instead starts a second `gzclient` on a private Xvfb display (`:99`)
  attached to the same `gzserver` and grabs that with ffmpeg -- the interactive gzclient on
  `DISPLAY` keeps rendering separately for live viewing. The world's default camera
  (`worlds/warehouse.world` → `<gui><camera>`) is a fixed elevated 3/4 view chosen so the whole
  room and waypoints A/B/C stay in frame. Set `RECORD_VIDEO=false` in `.env` to skip recording;
  `RECORD_FPS` and `RECORD_RESOLUTION` are also configurable (see `.env.template`).

See `docs/gazebo-live-verification-runbook.md` for the full T05/T06 live verification steps and
the GPU/software-rendering background.

To send a Nav2 goal from PowerShell without YAML quoting problems, keep `gazebo_sim` running and
pipe a small Bash script into the container:

```powershell
@'
source /opt/ros/humble/setup.bash
source /diagnostics_ws/install/setup.bash
source /ros2_ws/install/setup.bash
cat >/tmp/nav_goal.yaml <<'EOF'
pose:
  header:
    frame_id: map
  pose:
    position:
      x: 0.0
      y: 2.0
      z: 0.0
    orientation:
      z: 0.7071
      w: 0.7071
EOF
ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose --feedback "$(cat /tmp/nav_goal.yaml)"
'@ | docker compose exec -T gazebo_sim bash
```

## Roadmap

`docker-compose.yml` runs the MQTT broker, the `robot_adapter` build, and the Gazebo simulation.
Cloud services will be added as those components are implemented (see `planning/backlog.md` →
PB-006, PB-007).
