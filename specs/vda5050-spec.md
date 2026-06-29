# VDA 5050 AMR Acceptance Test Bench — Full Specification

This is the primary source of truth for the test bench. Module files in `/specs` summarize this
document; if they ever disagree, this document wins.

## 1. Purpose

Answer, repeatably and with evidence, whether a candidate AMR (robot + software version) may join
the production fleet — by exercising it through a real VDA 5050/MQTT wire contract against a
simulated warehouse, and gating deployment on the result.

This bench targets **VDA 5050 version 3.0.0**. The official VDA publication is the normative source
for prose; for machine validation, the normative source is the vendored JSON Schema files at
[specs/schemas/vda5050-3.0.0/](./schemas/vda5050-3.0.0/) (order, state, connection, factsheet,
instantActions, visualization, zoneSet, responses). The protocol primer in this repository
([vda5050-protocol-reference.md](./vda5050-protocol-reference.md)) is only a contributor
convenience and defers to both.

See [product-vision.md](./product-vision.md) and [/problem_statement.md](../problem_statement.md)
for the business framing.

## 2. Architecture

```
Test Controller ──MQTT (VDA 5050)──> Robot Adapter ──ROS 2──> Simulation (Gazebo Warehouse)
      │                                     │
      └────────────── MQTT (VDA 5050) ◄─────┘
                        │
                        ▼
                 Cloud: Telemetry Ingestor → Report Generator → Gate Evaluator → Release Decision
```

- **Test Controller** plays the role of a fleet manager: sends orders, runs scenarios, validates
  incoming messages.
- **Robot Adapter** is the boundary the AMR vendor owns: translates between VDA 5050/MQTT and the
  robot's native ROS 2 stack, in both directions.
- **Simulation** stands in for the physical warehouse and robot during acceptance testing.
- **Cloud** captures evidence, generates the report, and evaluates the release gate.

See [ADR-0001](../adrs/ADR-0001-architecture-style.md) for the rationale (why MQTT/VDA 5050 end to
end, not a mocked test harness).

## 3. Components

| Component | Responsibility |
| --- | --- |
| `test_controller/order_sender` | Publish Order / InstantActions messages |
| `test_controller/scenario_runner` | Sequence a scenario, validate messages, score T01–T09 |
| `ros2_ws/src/robot_adapter/vda5050_to_ros2` | Orders/actions → ROS 2 goals |
| `ros2_ws/src/robot_adapter/ros2_to_vda5050` | ROS 2 state → State/Connection/Factsheet messages |
| `ros2_ws/src/simulation/gazebo_warehouse` | Warehouse world: waypoints, obstacles |
| `ros2_ws/src/simulation/scenarios` | Per-test-case scenario/launch definitions |
| `cloud/telemetry_ingestor` | Persist MQTT/ROS 2 telemetry for a run |
| `cloud/report_generator` | Build the acceptance report from telemetry + results |
| `cloud/gate_evaluator` | Apply acceptance criteria, emit PASS/FAIL + rollback target |

## 4. Test catalog (T01–T09)

Full detail lives in [/standards/vda5050_test_coverage.md](../standards/vda5050_test_coverage.md).
Summary:

| ID | Name | Kind |
| --- | --- | --- |
| T01 | Order schema validity | Conformance |
| T02 | State message validity | Conformance |
| T03 | Connection loss recovery | Resilience |
| T04 | Factsheet available | Conformance |
| T05 | Normal mission acceptance (A→B→C) | Mission |
| T06 | Blocked path handling | Mission / operational risk |
| T07 | Stale order rejection | Conformance |
| T08 | Bad release detection | Gate |
| T09 | Rollback validation | Gate |

## 5. Acceptance criteria and gating

Machine-readable rules live in
[/standards/acceptance_criteria.yaml](../standards/acceptance_criteria.yaml) (e.g. `VDA-STA-001`,
`OPS-003`, `SAF-001`). `cloud/gate_evaluator` evaluates every rule against a run's report and
telemetry and returns `PASS` or `FAIL`. Every rule ID must trace to exactly one test case above.

## 6. Acceptance report

`cloud/report_generator` produces one Markdown report per run, structured as in
[/reports/sample_acceptance_report.md](../reports/sample_acceptance_report.md): standard, robot,
software version, test environment, cloud backend, result, failed rules, passed rules, decision,
and — on FAIL — a rollback target. See [ADR-0006](../adrs/ADR-0006-report-format.md).

It also produces an HTML visualization dashboard from the same data (pass/fail per test case,
telemetry timeline, connection-loss/recovery chart). The Markdown report is the audit artifact;
the dashboard is the artifact for demoing results to a non-technical viewer (see
`product-vision.md` → "Presentation goal").

## 7. Rollback

On `FAIL`, `gate_evaluator` must name a `RollbackRecommendation`: the most recent software version
that previously produced a `PASS` decision. T09 (`rollback_validation`) verifies that rolling back
to that version and re-running the suite produces `PASS` again.

`SoftwareVersion` identity, how a candidate version is actually deployed for a run, and where past
gate decisions are persisted so a rollback target can be computed are specified in
[ADR-0008](../adrs/ADR-0008-software-version-deployment.md) (Docker image tag + release ledger).

## 8. Non-goals

- Physical/production fleet execution (bench targets simulation)
- Multi-robot fleet coordination testing
- Long-term production runtime monitoring
- Functional-safety certification; VDA 5050 is a communication interface, not a safety standard

See [ADR index](../adrs/) for architecture decisions and
[/standards](../standards/) for the executable acceptance bar.
