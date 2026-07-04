# VDA 5050 AMR Acceptance Test Bench

A pre-deployment acceptance system for AMR (Autonomous Mobile Robot) fleet integration.

The bench targets **VDA 5050 version 3.0.0**. It sends standard VDA 5050 orders to a ROS 2/Gazebo
AMR, validates its order/state/connection/factsheet messages against the standard, runs
factory-like mission scenarios, collects telemetry on Google Cloud, and generates a PASS/FAIL
acceptance report — with a rollback recommendation when a new software version fails — before the
robot is accepted for production fleet release.

See [problem_statement.md](./problem_statement.md) for the full motivation.

## What it produces

1. VDA 5050 conformance report
2. Mission acceptance report
3. Telemetry evidence (Google Cloud)
4. Release decision: **PASS** / **FAIL**
5. Rollback recommendation if the new version fails

Example output: [reports/sample_acceptance_report.md](./reports/sample_acceptance_report.md).
The same run also produces an HTML visualization dashboard so the result is legible without VDA
5050 background (see [ADR-0006](./adrs/ADR-0006-report-format.md)).

## Test coverage

Nine acceptance tests, T01–T09, spanning protocol conformance, MQTT resilience, mission execution,
and release gating. Full catalog: [standards/vda5050_test_coverage.md](./standards/vda5050_test_coverage.md).
Machine-readable pass/fail rules: [standards/acceptance_criteria.yaml](./standards/acceptance_criteria.yaml).

## Repository layout

```
vda5050-amr-acceptance-test-bench/
  README.md
  problem_statement.md
  docker-compose.yml        ← local dev entry point (see ADR-0011)
  specs/                    ← product/domain/protocol specification (source of truth)
    schemas/vda5050-3.0.0/  ← vendored official VDA 5050 JSON schemas
  standards/
    vda5050_test_coverage.md
    acceptance_criteria.yaml
  test_controller/          ← plain Python package (pyproject.toml)
    order_sender/
    scenario_runner/
  cloud/                    ← plain Python package (pyproject.toml)
    telemetry_ingestor/
    report_generator/
    gate_evaluator/
  ros2_ws/src/               ← colcon workspace (see ADR-0010)
    robot_adapter/
      vda5050_to_ros2/
      ros2_to_vda5050/
    simulation/
      gazebo_warehouse/
      scenarios/
  reports/
    sample_acceptance_report.md
  adrs/                     ← architecture decisions
  planning/                 ← backlog + sprints
  tasks/                    ← work items
  bug/                      ← defect tracking
  docs/                     ← gitflow, coding rules, local dev setup
```

See [docs/local-dev-setup.md](./docs/local-dev-setup.md) to actually run this locally.

## Working in this repo

This repo follows an explicit agent-collaboration workflow — read
[AGENTS.md](./AGENTS.md) (canonical contract) and [CLAUDE.md](./CLAUDE.md) (Claude-specific rules)
before making any change. Required reading order, task/bug protocols, and coding conventions are
all defined there.
