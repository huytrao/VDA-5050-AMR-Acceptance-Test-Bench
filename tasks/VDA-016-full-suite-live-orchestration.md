# Task: VDA-016 - Full-suite live orchestration

Status: `Done`
Sprint: sprint-1
Backlog item: PB-001

## Goal

Run the T01-T09 acceptance suite as one orchestrated acceptance run against the local MQTT/ROS
2/Gazebo stack and feed the resulting checks into the gate/report pipeline.

## Background

The repository now has isolated order sending, validators, mission judges, gate evaluation, report
generation, and gate-check export. PB-001 remains open because no single scenario-runner entry
point sequences T01-T09 and records whether the live stack can actually complete the suite.

## Related context

- Spec: `specs/vda5050-spec.md` sections 3-7.
- ADR: `adrs/ADR-0003-testing-acceptance-strategy.md`.
- ADR: `adrs/ADR-0011-local-development-environment.md`.
- Standard: `standards/vda5050_test_coverage.md` T01-T09.
- Standard: `standards/acceptance_criteria.yaml`.

## Scope

- In scope: scenario-runner full-suite orchestration code for candidate runs and rollback re-runs.
- In scope: unit validation that T01-T09 sequencing produces gate/report pipeline inputs and
  rollback validation outcomes.
- In scope: one live attempt against local Docker Compose services, with evidence recorded.
- Out of scope: BigQuery-backed release ledger and production-grade CI orchestration.

## Acceptance Criteria

- [x] A single API can sequence candidate T01-T08 and optional rollback T09 logic.
- [x] Candidate run checks are passed into the VDA-014 gate/report pipeline.
- [x] A failing candidate with a rollback target triggers a rollback re-run and records whether the
  rollback suite passes.
- [x] Local validation/tests pass.
- [x] A live Docker Compose attempt is performed and recorded with PASS/FAIL/blocker evidence.

## Definition of Done

- Implementation matches the spec.
- Related ADRs respected.
- Coding conventions (ADR-0007) followed.
- Tests pass:
  - `python -m pytest test_controller\scenario_runner\tests -q` -> 87 passed.
  - `PYTHONPATH=ros2_ws/src/robot_adapter python -m pytest ros2_ws\src\robot_adapter\test ros2_ws\src\robot_adapter\ros2_to_vda5050\tests -q` -> 25 passed.
  - `PYTHONPATH=cloud;test_controller python -m pytest cloud\local_backend\tests cloud\gate_evaluator\tests cloud\report_generator\tests -q` -> 83 passed.
- Docs/contracts updated if behavior changed.
- Live run evidence recorded:
  - T01 live isolated run passed against Docker Compose MQTT + Gazebo-hosted adapter nodes.
  - Full-suite CLI run id `092fb06d95a241e5998b72754d5816d3` completed with gate `FAIL`.
  - Report path: `runs/reports/092fb06d95a241e5998b72754d5816d3/report.html`.
- Known limitation: T03 outage/recovery, T05 A -> B -> C route completion, T06 obstacle/collision
  measurement, and T07 stale-update injection are now blocked/failing rather than false-passing.
  They need dedicated scenario drivers before PB-001 can be marked `Done`.
