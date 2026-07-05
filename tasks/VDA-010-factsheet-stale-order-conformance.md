# Task: VDA-010 - T04/T07 conformance validators (factsheet + stale order)

Status: `Review`
Sprint: sprint-1 (extends PB-004 alongside VDA-004)
Backlog item: PB-004

## Goal

Implement the T04 (`factsheet_available`) and T07 (`stale_order_rejection`) validators in
`test_controller/scenario_runner`, as two of the four conformance-tier tests under PB-004 (T01 is
VDA-004's scope; T02 is deliberately deferred — see Scope below).

## Background

`ADR-0003` groups T01, T02, T04, T07 as the conformance tier, all living in
`test_controller/scenario_runner`. VDA-004 (branch `feature/VDA-004-t01-order-schema-validity`) was
picked up in parallel for T01 on the same package; this task was deliberately scoped to two new,
separate files (`factsheet_validator.py`, `stale_order_validator.py`) to avoid a logic-level merge
conflict — only shared index files (`tasks/README.md`, `planning/*`) are expected to need trivial
conflict resolution at merge time.

## Related context

- Spec: `specs/api-contracts.md` → "Scenario Runner validators"
  (`validate_factsheet(factsheet) -> ValidationResult`)
- ADR: `adrs/ADR-0003-testing-acceptance-strategy.md`
- Standard: `standards/vda5050_test_coverage.md` (T04, T07) / `standards/acceptance_criteria.yaml`
  (`VDA-FAC-001`, `VDA-ORD-002`)

## Scope

- In scope: `factsheet_validator.validate_factsheet(factsheet) -> ValidationResult` (schema-valid
  against `specs/schemas/vda5050-3.0.0/factsheet.schema.json`, tolerating its known trailing-comma
  defect, plus an explicit check for the `typeSpecification`/`physicalParameters` fields named in
  T04's own pass criteria wording); `stale_order_validator.validate_stale_order_rejected(...)`
  (judges a sequence of observed State messages after a stale `orderUpdateId` resend).
- Out of scope (explicit follow-up, not delivered here): **T02** (`state_message_validity`) —
  deliberately deferred because it directly reuses VDA-004's `validate_state_message`, so picking it
  up here in parallel would recreate the exact file-conflict risk this task was scoped to avoid.
  Pick up T02 as a follow-up task once VDA-004 merges. Also out of scope: wiring these validators
  into a real MQTT-driven scenario run (needs `order_sender`, VDA-001, and `ros2_to_vda5050`,
  VDA-005, merged first) — both validators are exercised here with mocked/stubbed messages only.

## Acceptance Criteria

- [x] `validate_factsheet(None)` fails with a clear "no Factsheet observed before timeout" reason
  (T04 step: "wait until the configured scenario timeout")
- [x] `validate_factsheet(factsheet)` passes only for a Factsheet that is both schema-valid and
  contains `typeSpecification` + `physicalParameters`
- [x] `validate_stale_order_rejected(...)` passes only when every State observed after the stale
  resend stays at or above the last applied (newer) `orderUpdateId`
- [x] `validate_stale_order_rejected(...)` raises `ValueError` if called with a `stale_update_id`
  that is not actually below `last_applied_update_id` (test misuse, not a validator failure)
- [ ] T02 `state_message_validity` implemented (deferred, see Scope)
- [ ] Validators exercised against a real running scenario (deferred — needs VDA-001/VDA-005 merged)

## Definition of Done

- Implementation matches `specs/api-contracts.md` and ADR-0003 — met for T04/T07; T02 is an
  explicit, tracked deferral, not a silent gap
- Coding conventions (ADR-0007) followed: type hints, no bare `except`, no mutable default
  arguments, Google-style docstrings, structured logging
- Tests pass: `pytest test_controller/scenario_runner/tests -q` → 8 passed (real execution; no
  ROS 2/Gazebo dependency in this package)
- Docs updated: `specs/schemas/vda5050-3.0.0/README.md` gained a new "Known upstream defect" note
  (the `typeSpecification.required` field-name mismatch discovered while building the T04 test
  fixture — vendored schema issue, not a product bug, so documented alongside the existing
  trailing-comma note rather than filed under `/bug`)
- PR not yet opened — status `Review`, pending user review of this worktree
  (`feature/VDA-010-factsheet-stale-order-conformance`)
