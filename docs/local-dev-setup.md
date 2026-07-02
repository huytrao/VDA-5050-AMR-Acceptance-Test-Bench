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

## 4. Run a scenario

Not yet implemented — see `planning/sprints/sprint-1.md` for the first tasks
(`VDA-001`–`VDA-004`) that build toward this.

## Roadmap

`docker-compose.yml` currently only runs the MQTT broker. The Gazebo/ROS 2 simulation and cloud
services will be added to it as those components are implemented (see `planning/backlog.md` →
PB-002, PB-003, PB-006, PB-010). Running Gazebo inside Docker will need GPU passthrough or software
rendering set up as part of PB-010 — not solved yet.
