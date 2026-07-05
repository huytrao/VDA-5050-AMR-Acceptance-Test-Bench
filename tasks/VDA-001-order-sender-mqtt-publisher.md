# Task: VDA-001 - order_sender publishes a valid Order over MQTT

Status: `Done`
Sprint: sprint-1
Backlog item: PB-001

## Goal

Implement `test_controller/order_sender` so it builds schema-valid VDA 5050 3.0.0 `Order` and
`InstantActions` messages and publishes them over MQTT to the robot under test.

## Background

`order_sender` is the fleet-manager side of the bench: every conformance and mission test
(T01–T09) starts with it commanding the robot. Sprint 1's goal is the minimum path to run T01 and
T05 end to end, and both need a valid Order on the wire first. `orderId`/`orderUpdateId`
sequencing must be tracked now because T07 (`stale_order_rejection`) later needs to deliberately
send an out-of-sequence update.

## Related context

- Spec: `specs/vda5050-spec.md` (component responsibilities), `specs/api-contracts.md` (MQTT topic
  contract; internal `send_order` / `send_instant_action` API exposed to `scenario_runner`),
  `specs/vda5050-protocol-reference.md` (Order field primer)
- Normative schemas: `specs/schemas/vda5050-3.0.0/order.schema.json`,
  `specs/schemas/vda5050-3.0.0/instantActions.schema.json` (note the documented upstream
  trailing-comma defect in `order.schema.json` — see that folder's README)
- ADR: `adrs/ADR-0002-tech-stack.md` (Python, paho-mqtt), `adrs/ADR-0007-coding-conventions.md`,
  `adrs/ADR-0010-repository-workspace-layout.md`, `adrs/ADR-0011-local-development-environment.md`
  (Mosquitto via Docker Compose)
- Standard: `standards/vda5050_test_coverage.md` (T01 order_schema_validity, T07
  stale_order_rejection)

## Scope

- In scope:
  - Build schema-valid Order messages (nodes, edges, actions) from a scenario definition
  - Publish to `vda5050/v3/{manufacturer}/{serialNumber}/order` over MQTT (paho-mqtt)
  - Track `orderId`/`orderUpdateId` sequencing, with an explicit override so T07 can send a stale
    update later
  - Send `InstantActions` (e.g. `startPause`, `cancelOrder`) independent of the current order
  - Tolerant loader for the vendored schemas (trailing-comma defect)
  - pytest tests under `test_controller/order_sender/tests/`
- Out of scope: `scenario_runner`, `robot_adapter`, `simulation`, cloud components, live-broker
  integration tests (no broker in CI yet)

## Acceptance Criteria

- [x] An Order built from a scenario definition validates against the vendored
      `order.schema.json` (loaded despite its trailing commas)
- [x] Orders are published to `vda5050/v3/{manufacturer}/{serialNumber}/order`; InstantActions to
      `.../instantActions`
- [x] `headerId` increments per topic; `version` is `3.0.0`; `timestamp` is ISO 8601 UTC
- [x] A new order starts at `orderUpdateId` 0; updates to the same order increment it; the last
      sent update id per `orderId` is queryable and an explicit `order_update_id` override is
      supported (for T07)
- [x] InstantActions messages validate against `instantActions.schema.json` and use
      `blockingType: NONE` as required by the v3 schema
- [x] Code follows ADR-0007 (type hints, Google docstrings, no bare except, structured logging,
      topics in a shared constants module)
- [x] pytest tests mirror the source layout and pass

## Definition of Done

- Implementation matches the spec
- Related ADRs respected
- Coding conventions (ADR-0007) followed
- Tests pass
- Docs/contracts updated if behavior changed
- PR reviewed and merged
