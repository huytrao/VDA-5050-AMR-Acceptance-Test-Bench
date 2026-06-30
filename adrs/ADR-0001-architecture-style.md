# ADR-0001: Architecture Style

## Status

Accepted

## Context

The test bench must produce evidence that a candidate AMR build is conformant enough for release
gating. That evidence is only credible if the bench exercises the robot the same way a real fleet
manager would: over MQTT, using real VDA 5050 messages, against a physically-plausible environment.

## Decision

Four independently deployable components, connected over the same transport a production fleet
would use:

```
Test Controller ──MQTT (VDA 5050)──> Robot Adapter ──ROS 2──> Simulation (Gazebo)
                        ▲                    │
                        └────────────────────┘
                        │
                        ▼
                      Cloud (telemetry → report → gate)
```

- **Test Controller** — plays fleet manager: sends orders, runs scenarios, validates messages
- **Robot Adapter** — the boundary an AMR vendor owns: VDA 5050/MQTT ⇄ ROS 2 translation
- **Simulation** — Gazebo warehouse standing in for the physical site and robot
- **Cloud** — telemetry capture, report generation, release gate evaluation

## Rationale

- Testing over real MQTT/VDA 5050 (not a mocked in-process harness) means passing the bench is
  directly representative of production readiness.
- Separating `robot_adapter` from `test_controller` mirrors the real integration boundary: the
  vendor owns the adapter, the fleet operator owns the controller.
- Keeping `cloud` as its own component means the acceptance decision and its evidence trail are
  independent of any single test run's process lifetime.

## Alternatives considered

- **Monolithic single test script** — rejected: would not validate the actual wire contract, and
  couples test logic to adapter logic.
- **In-process mock robot** (no MQTT, no ROS 2) — rejected: cannot catch protocol-level defects
  (e.g. a malformed `orderUpdateId`, a missing `powerSupply` field) that only show up over the
  real transport.

## Consequences

- Requires a running MQTT broker and Gazebo instance for any local test run (see
  [ADR-0002](./ADR-0002-tech-stack.md)).
- Component boundaries map directly onto the source layout in `AGENTS.md` → Source Code Structure.
