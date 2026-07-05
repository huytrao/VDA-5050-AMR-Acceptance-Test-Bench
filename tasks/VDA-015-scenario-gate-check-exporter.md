# Task: VDA-015 - Scenario runner gate-check exporter

Status: `Done`
Sprint: sprint-1
Backlog item: PB-001

## Goal

Give `test_controller/scenario_runner` a typed way to export scenario and validator outcomes as the
`checks` payload consumed by `cloud/gate_evaluator` and the VDA-014 report pipeline.

## Background

`scenario_runner` currently has isolated validators and mission judgment helpers, while
`gate_evaluator` expects one report shape: `{"robotId": ..., "checks": {...}}`. Without a shared
exporter, callers must hand-build check names and risk drifting from
`standards/acceptance_criteria.yaml`.

## Related context

- Spec: `specs/vda5050-spec.md` sections 3-5.
- ADR: `adrs/ADR-0003-testing-acceptance-strategy.md`.
- Standard: `standards/vda5050_test_coverage.md` T01-T09.
- Standard: `standards/acceptance_criteria.yaml` check keys.

## Scope

- In scope: a plain-Python exporter for T01/T02/T03/T04/T05/T06/T07 leaf checks and a gate report
  payload builder.
- In scope: tests for validation-result conversion, metric conversion, duplicate check rejection,
  and robot-id payload shape.
- Out of scope: live MQTT/ROS 2/Gazebo orchestration and T08/T09 rollback re-run automation.

## Acceptance Criteria

- [x] Scenario runner can build the exact `robotId`/`checks` mapping expected by
  `gate_evaluator.evaluate`.
- [x] Existing validation result objects can be converted without importing `cloud`.
- [x] Numeric metrics such as reconnect time and collision count are preserved as numbers.
- [x] Duplicate check keys are rejected explicitly.

## Definition of Done

- Implementation matches the spec.
- Related ADRs respected.
- Coding conventions (ADR-0007) followed.
- Tests pass: `python -m pytest test_controller\scenario_runner\tests -q` -> 68 passed.
- Docs updated: `test_controller/scenario_runner/README.md` documents gate-check export.
- Known limitation: this exports check payloads only; live MQTT/ROS 2/Gazebo orchestration and
  rollback re-run automation remain follow-up work.
