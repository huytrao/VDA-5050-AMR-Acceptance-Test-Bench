# Task: VDA-013 - T02 state_message_validity conformance validator

Status: `Review`
Sprint: sprint-1 (completes PB-004 alongside VDA-004/VDA-010)
Backlog item: PB-004

## Goal

Implement T02 (`state_message_validity`) in `test_controller/scenario_runner` — the one
conformance-tier validator explicitly deferred by both VDA-004 (T01) and VDA-010 (T04/T07) since
it directly reuses per-message State validation across an entire mission.

## Background

T02's pass criteria: every State message published during a mission has all required fields and
is schema-valid, for the whole mission duration — not just a single message. VDA-004 (T01) and
VDA-010 (T04/T07) both left this out of scope to avoid a same-package conflict; this task closes
that gap in its own new file, same pattern as VDA-010/011.

## Related context

- Spec: `specs/api-contracts.md` → "Scenario Runner validators"
  (`validate_state_message(state) -> ValidationResult`)
- ADR: `adrs/ADR-0003-testing-acceptance-strategy.md`
- Standard: `standards/vda5050_test_coverage.md` (T02) / `standards/acceptance_criteria.yaml`
  (`VDA-STA-001`)

## Scope

- In scope: `validate_state_message(state) -> ValidationResult` (single message, matches the
  literal API contract signature) and `validate_mission_state_messages(states) -> ValidationResult`
  (T02's actual pass/fail judgment across every State observed during a mission), both in a new
  file (`state_message_validator.py`).
- Out of scope: wiring into a real MQTT-driven scenario run (needs VDA-001/VDA-005 merged).

## Acceptance Criteria

- [x] `validate_state_message` passes only for a State that is schema-valid against
  `specs/schemas/vda5050-3.0.0/state.schema.json`
- [x] `validate_mission_state_messages` passes only if every observed State is valid; fails with
  one clearly-attributed error per invalid State (position + `headerId`)
- [x] No State messages observed for a mission is treated as a failure, not a vacuous pass
- [ ] Exercised against a real running scenario (deferred — needs VDA-001/VDA-005 merged)

## Documentation discrepancy found (not a product bug, noted for awareness)

`standards/vda5050_test_coverage.md`'s T02 prose says the State message must include "all required
fields, including `powerSupply`, `mobileRobotPosition`, `instantActionStates`, `operatingMode`, and
`safetyState`" — but the normative vendored schema's top-level `required` array does **not**
include `mobileRobotPosition` (it is a defined, optional property). This validator follows the
normative schema (per `AGENTS.md`'s vendored-schema precedence), not the prose list literally. Not
filed as a `/bug` (it's a documentation nuance in this repo's own coverage doc, not a reproducible
product defect), but worth a Test Bench Owner look to confirm the prose's intent.

## Definition of Done

- Implementation matches `specs/api-contracts.md` and ADR-0003
- Coding conventions (ADR-0007) followed: type hints, no bare `except`, no mutable default
  arguments, Google-style docstrings, structured logging
- Tests pass: `pytest test_controller/scenario_runner/tests -q` → 6 passed (real execution; no
  ROS 2/Gazebo dependency)
- PR not yet opened — status `Review`, pending user review of this worktree
  (`feature/VDA-013-t02-state-message-validity`)
