# ADR-0002: Tech Stack

## Status

Accepted

## Context

The bench needs a language/runtime per component that fits its integration surface: MQTT clients
and cloud SDKs on one side, ROS 2/Gazebo on the other.

## Decision

- **Python 3.11+** for `test_controller` and `cloud` components
- **ROS 2 (Humble)** + **Gazebo** for `simulation` and `ros2_ws/src/robot_adapter`
- **MQTT broker** (e.g. Mosquitto) as the VDA 5050 transport, matching production topology
- **Google Cloud** (Pub/Sub for streaming ingestion, BigQuery or Cloud Storage for persisted
  telemetry) for the `cloud` pipeline
- **YAML** for scenario definitions and acceptance criteria (`standards/acceptance_criteria.yaml`,
  `simulation/scenarios/*.yaml`), validated against a schema before use
- **pytest** for all automated tests

## Rationale

- Python has first-class MQTT (`paho-mqtt`) and Google Cloud client libraries, and is the natural
  language for `rclpy`-based ROS 2 nodes — one language across most of the bench reduces context
  switching.
- ROS 2 + Gazebo is the de facto standard for AMR simulation and is what real AMR vendors already
  ship against, making the bench's simulation results transferable to real hardware later.
- YAML for scenarios/criteria keeps the executable acceptance bar (`standards/`) editable by
  QA/Test Engineers without touching code.

## Alternatives considered

- **Node.js/TypeScript throughout** — rejected: no first-class ROS 2 client library as mature as
  `rclpy`/`rclcpp`.
- **JSON for scenario/criteria config** — rejected: YAML is easier to hand-author and review in PRs
  for non-engineers defining scenarios.

## Consequences

- Coding conventions (ADR-0007) are written for Python + ROS 2 + YAML, not for a frontend stack.
- Local development requires a ROS 2 + Gazebo environment; document setup in `/docs`.
- The MQTT broker runs unauthenticated/plaintext for MVP (no TLS, no username/password or
  client-cert auth). This is an explicit scope cut, not an oversight — see
  `specs/product-vision.md` → Scope. Secured transport is tracked as a future backlog item and
  must be added before this bench is used to gate deployment onto a broker that itself enforces
  authentication.
