# Domains

This document describes the business domain and its main entities.

## Test run lifecycle

```
Robot + SoftwareVersion → Scenario Run (Test Controller ↔ Robot Adapter ↔ Simulation)
  → Telemetry (Cloud) → Report Generator → Gate Evaluator → Release Decision
```

Example: `AMR-SIM-001` (a TurtleBot3 Waffle — see
[ADR-0009](../adrs/ADR-0009-reference-robot-platform.md) — `AMR-SIM-001` is this bench's fleet
identifier for it, not a platform name) running software `v0.8.4` executes scenario
`T05_normal_mission_acceptance` in `ros2_ws/src/simulation/gazebo_warehouse`, producing telemetry ingested by
`cloud/telemetry_ingestor`, which feeds `cloud/report_generator` and finally
`cloud/gate_evaluator`.

## Main entities

- `Robot` — the AMR under test (real or simulated), identified by manufacturer + serial number
- `SoftwareVersion` — the robot software build being accepted for release (e.g. `v0.8.4`)
- `Order` — a VDA 5050 order sent to the robot: `orderId`, `orderUpdateId`, `nodes`, `edges`, `actions`
- `State` — the VDA 5050 3.0.0 state message the robot publishes (position, power supply, action status, errors)
- `Connection` — the VDA 5050 3.0.0 connection message (`ONLINE` / `OFFLINE` / `HIBERNATING` / `CONNECTION_BROKEN`)
- `Factsheet` — the VDA 5050 factsheet describing robot capabilities and configuration
- `Scenario` — a reusable mission/failure scenario definition (e.g. blocked path, connection loss)
- `TestCase` — one of T01–T09 in `standards/vda5050_test_coverage.md`, with pass/fail rules
- `TelemetryRecord` — timestamped evidence captured during a run (MQTT traffic, ROS 2 topics, logs)
- `AcceptanceReport` — the generated PASS/FAIL report combining conformance + mission results
- `GateDecision` — PASS or FAIL, produced by `cloud/gate_evaluator` against `acceptance_criteria.yaml`
- `RollbackRecommendation` — the prior known-good `SoftwareVersion` to revert to on FAIL

## Main relationships

- A `Robot` runs one `SoftwareVersion` per test run
- A test run executes one or more `Scenario`s, each mapped to one `TestCase`
- Each `Scenario` run produces `Order`, `State`, and `Connection` messages plus `TelemetryRecord`s
- `TelemetryRecord`s and `TestCase` results are aggregated into one `AcceptanceReport`
- An `AcceptanceReport` is evaluated against `acceptance_criteria.yaml` to produce one `GateDecision`
- A `GateDecision` of `FAIL` must include a `RollbackRecommendation`

## Current documents

Detailed specification lives in:

- [vda5050-spec.md](./vda5050-spec.md)
- [/standards/vda5050_test_coverage.md](../standards/vda5050_test_coverage.md)
- [/standards/acceptance_criteria.yaml](../standards/acceptance_criteria.yaml)
