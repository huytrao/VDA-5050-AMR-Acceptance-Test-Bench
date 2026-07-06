# Task: VDA-017 - T07 live stale-order driver

Status: `Done`
Sprint: sprint-1
Backlog item: PB-001 / PB-004

## Goal

Make `scenario_runner.run_suite` exercise T07 by sending a real stale `orderUpdateId` sequence
over MQTT and scoring the observed State messages instead of returning a static "not executed"
failure.

## Background

VDA-016 made full-suite orchestration honest by failing unexercised T03/T05/T06/T07 checks. T07
already had a validator and `order_sender` can publish explicit out-of-sequence update IDs, but
the live suite did not yet drive that sequence.

## Related context

- Spec: `specs/vda5050-spec.md` (T07 stale order rejection)
- ADR: `adrs/ADR-0003-testing-acceptance-strategy.md`
- ADR: `adrs/ADR-0007-coding-conventions.md`
- Standard: `standards/vda5050_test_coverage.md` (T07) /
  `standards/acceptance_criteria.yaml` (`VDA-ORD-002`)
- Bug: `bug/BUG-010-ros2-state-cache-regresses-on-stale-order.md`

## Scope

- In scope: publish a newer Order update followed by a stale update for the active order during
  `run_suite`; validate that State messages after the stale resend stay at or above the newer
  `orderUpdateId`; prevent `ros2_to_vda5050` from regressing its State cache when a stale Order
  appears on MQTT.
- Out of scope: T03 MQTT outage/recovery, T05 A -> B -> C mission execution, T06 obstacle
  spawning/collision measurement, and direct Google Cloud persistence.

## Acceptance Criteria

- [x] `run_suite` publishes a T07 newer update and stale resend for the active order.
- [x] `run_suite` maps the validator result to `stale_order_rejected` for `VDA-ORD-002`.
- [x] State cache ignores stale `orderUpdateId` for the same `orderId`.
- [x] Unit tests cover T07 PASS and regression cases without requiring a live broker.

## Definition of Done

- Implementation matches the spec and T07 acceptance standard.
- Related ADRs respected.
- Coding conventions (ADR-0007) followed.
- Tests pass.
- Docs/contracts updated where behavior changed.
- PR reviewed and merged: local main-only workspace has no remote branch available.
