# Task: VDA-004 - T01 order_schema_validity conformance check

Status: `Review`
Sprint: sprint-1
Backlog item: PB-004

## Goal

Implement the T01 (`order_schema_validity`) conformance check in
`test_controller/scenario_runner`: schema validators for Order and State messages plus an entry
point that runs T01 in isolation and returns PASS/FAIL per the T01 pass criteria.

## Background

T01 is the first conformance-tier test (ADR-0003): send a valid Order via `order_sender`, capture
the robot's next State message, and verify the order was accepted and the State reflects the new
`orderId`. It is gated by rule `VDA-ORD-001` in `standards/acceptance_criteria.yaml`.
`scenario_runner` must be able to run a single test case in isolation (ADR-0003 consequence,
`scenario_runner/README.md`). Validation must use the vendored official schemas in
`specs/schemas/vda5050-3.0.0/`, not hand-written field lists.

## Related context

- Spec: `specs/vda5050-spec.md` (§4 test catalog, §5 gating), `specs/api-contracts.md`
  ("Scenario Runner validators", "Scenario Runner → Order Sender")
- Normative schemas: `specs/schemas/vda5050-3.0.0/order.schema.json` (has the documented upstream
  trailing-comma defect — needs a tolerant loader, see that folder's README),
  `specs/schemas/vda5050-3.0.0/state.schema.json` (strict-JSON-valid)
- ADR: `adrs/ADR-0003-testing-acceptance-strategy.md` (conformance tier, single-test isolation),
  `adrs/ADR-0007-coding-conventions.md`
- Standard: `standards/vda5050_test_coverage.md` (T01) / `standards/acceptance_criteria.yaml`
  (`VDA-ORD-001`)

## Scope

- In scope:
  - `validate_order_schema(order) -> ValidationResult` and
    `validate_state_message(state) -> ValidationResult` per `specs/api-contracts.md`, validating
    against the vendored schemas (tolerant loading for the trailing-comma defect)
  - A T01 runner that runs the test case in isolation: validate + send the Order via the
    `order_sender` interface (`send_order(order) -> orderId`), wait for the next State message,
    validate it, and return PASS/FAIL per T01 pass criteria (order accepted with no error, State
    schema-valid, State `orderId` matches)
  - An MQTT State listener (`vda5050/v3/{manufacturer}/{serialNumber}/state`) usable by the
    isolated entry point, with an injectable client for tests
  - pytest tests under `test_controller/scenario_runner/tests/` mirroring the source layout,
    using a mock/stub State message (see Known limitations)
- Out of scope: T02/T04/T07 validators (`validate_connection_recovery`, `validate_factsheet`),
  full-suite orchestration, mission-tier scenarios, `robot_adapter`/`simulation`/cloud components,
  changes to any VDA-001/002/003 file

## Acceptance Criteria

- [x] `validate_order_schema` / `validate_state_message` match the signatures in
      `specs/api-contracts.md` and validate against `specs/schemas/vda5050-3.0.0/` (loaded
      despite the order schema's trailing commas; schemas not hand-edited)
- [x] A schema-valid Order passes and a broken Order (e.g. missing `orderId`, malformed node)
      fails with actionable error details in the `ValidationResult`
- [x] T01 runner returns PASS only when: the outgoing Order is schema-valid, a State message
      arrives before the timeout, the State is schema-valid, its `orderId` equals the sent
      order's, and the State reports no errors — any other combination returns FAIL with reasons
- [x] T01 can be invoked in isolation via `python -m scenario_runner.t01_order_schema_validity`
      (real run requires the VDA-001 `order_sender` implementation and a live robot adapter —
      both on other branches; the entry point reports this clearly instead of pretending)
- [x] Code follows ADR-0007 (type hints, Google docstrings, no bare except, structured logging,
      topics from a shared constants module)
- [x] pytest tests mirror the source layout and pass

## Known limitations

- `ros2_to_vda5050` (the real State publisher) does not exist yet, and the VDA-001 `order_sender`
  implementation lives on the unmerged `feature/VDA-001-order-sender-mqtt-publisher` branch —
  unit tests therefore use a mocked State message and a stub order sender. No real end-to-end
  T01 run has been performed; that requires VDA-001 + VDA-002 merged and a live broker.
- `scenario_runner/schema_loader.py` and `scenario_runner/constants.py` re-implement the tolerant
  schema loading / topic building that VDA-001 added in `order_sender` on its own branch. After
  both branches merge, unify these into one shared module (follow-up).

## Definition of Done

- Implementation matches the spec
- Related ADRs respected
- Coding conventions (ADR-0007) followed
- Tests pass
- Docs/contracts updated if behavior changed
- PR reviewed and merged
