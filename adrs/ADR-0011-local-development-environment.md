# ADR-0011: Local Development Environment (Docker Compose)

## Status

Accepted

## Context

Nothing previously specified how anyone — a contributor, or a recruiter/reviewer trying the demo
(see `specs/product-vision.md` → "Presentation goal") — actually runs this bench locally.

## Decision

`docker-compose.yml` at the repo root is the local dev entry point, starting with the MQTT broker
(Eclipse Mosquitto, unauthenticated per [ADR-0002](./ADR-0002-tech-stack.md)'s MVP scope cut).
Additional services (a ROS 2/Gazebo simulation container, cloud connectors/emulators) are added to
the same compose file incrementally as those components are implemented — not stubbed out empty
ahead of time. See [docs/local-dev-setup.md](../docs/local-dev-setup.md) for current setup steps.

## Rationale

- `docker compose up` is the lowest-friction way for someone without a native ROS 2 install (e.g.
  a recruiter, or a contributor on Windows/macOS) to get the transport layer running immediately.
- Growing the compose file per-component, rather than pre-declaring services for parts that don't
  exist yet, avoids maintaining speculative configuration nobody can run yet.

## Alternatives considered

- **Native ROS 2 install assumed, no Compose** — rejected: raises the barrier to trying the demo,
  which conflicts with this project's explicit presentation goal.

## Consequences

- `docker/mosquitto/mosquitto.conf` pins the broker to unauthenticated local access; must be
  revisited together with `PB-009` (secured MQTT transport) if that backlog item is picked up.
- Gazebo/ROS 2 typically needs GPU passthrough or software rendering to run inside Docker — this
  is a known open problem for `PB-010` (spawn TurtleBot3 Waffle), not solved by this ADR. See
  [docs/gazebo-live-verification-runbook.md](../docs/gazebo-live-verification-runbook.md) (VDA-012)
  for a concrete investigation of this problem, including a real (not hypothetical) confirmation
  that GPU passthrough fails in at least one Docker Desktop/WSL2 sandbox with no NVIDIA adapter.
