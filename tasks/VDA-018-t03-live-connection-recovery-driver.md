# Task: VDA-018 - T03 live connection recovery driver

Status: `Done`
Sprint: sprint-1
Backlog item: PB-001 / PB-005

## Goal

Make `scenario_runner.run_suite` capable of exercising T03 by breaking and restoring MQTT
connectivity during a live suite run, then scoring the observed `Connection` messages for schema
validity and reconnect time.

## Background

VDA-016 made the full suite fail honestly when T03 was not exercised. T03 requires a real
outage/recovery window: the robot must publish `CONNECTION_BROKEN` during the outage and return to
`ONLINE` within the `OPS-003` threshold.

## Related context

- Spec: `specs/vda5050-spec.md` (T03 connection loss recovery)
- ADR: `adrs/ADR-0003-testing-acceptance-strategy.md`
- ADR: `adrs/ADR-0007-coding-conventions.md`
- Standard: `standards/vda5050_test_coverage.md` (T03) /
  `standards/acceptance_criteria.yaml` (`VDA-CON-001`, `OPS-003`)

## Scope

- In scope: `Connection` schema validation for T03, timestamped connection observations in the
  live collector, configurable break/restore command hooks for MQTT outage simulation, and mapping
  observations to `connection_schema_valid` and `reconnect_time_seconds`.
- Out of scope: T05 A -> B -> C mission execution, T06 obstacle spawning/collision measurement,
  and direct Google Cloud persistence.

## Acceptance Criteria

- [x] `run_suite` can be configured with commands that break and restore MQTT connectivity for T03.
- [x] `run_suite` validates observed T03 `Connection` payloads against the vendored VDA 5050
  schema.
- [x] `run_suite` measures reconnect time from restore command completion to the first observed
  `ONLINE` message after `CONNECTION_BROKEN`.
- [x] When T03 commands are not configured, the suite emits explicit failing evidence instead of a
  false pass.
- [x] Unit tests cover schema validation, configured driver success, and unconfigured-driver
  failure.

## Definition of Done

- Implementation matches the spec and T03 acceptance standard.
- Related ADRs respected.
- Coding conventions (ADR-0007) followed.
- Tests pass.
- Docs/contracts updated where behavior changed.
- PR reviewed and merged: local workspace has no usable `origin/main`; work remains local.
