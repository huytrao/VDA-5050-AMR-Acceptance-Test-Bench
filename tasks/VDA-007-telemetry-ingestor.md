# Task: VDA-007 - telemetry ingestor (MQTT → Pub/Sub → BigQuery/Storage)

Status: `Review`
Sprint: sprint-1 (opportunistic pickup, independent of the sprint's stated T01/T05 goal)
Backlog item: PB-006

## Goal

Implement `cloud/telemetry_ingestor`: passively stream MQTT telemetry from a live test run,
tagged with `runId`, toward Google Cloud Pub/Sub and a persisted telemetry store, per ADR-0005.

## Background

`report_generator` and `gate_evaluator` (ADR-0005) must read from persisted telemetry, never the
live MQTT stream directly. Until this task, `cloud/telemetry_ingestor` was an empty scaffold.

## Related context

- Spec: `specs/api-contracts.md` → "Telemetry Ingestor" (`POST /telemetry/runs/{runId}/events`,
  `GET /telemetry/runs/{runId}`)
- ADR: `adrs/ADR-0005-telemetry-pipeline.md`, `adrs/ADR-0010-repository-workspace-layout.md`
  (plain-Python `cloud` package boundary - see the ROS 2 gap below)

## Scope

- In scope: `TelemetryEvent` model; `EventPublisher` port (+`InMemoryEventPublisher`,
  `PubSubEventPublisher`); `TelemetryStore` port (+`InMemoryTelemetryStore`); `TelemetryIngestor`
  (`record_event`/`get_run_events`, matching the API contract exactly); `MqttTelemetrySubscriber` -
  a real, working passive MQTT subscriber (not a stub) that decodes and forwards messages.
- Out of scope / explicit gaps (not silently dropped):
  1. **No ROS 2 topic subscription.** `cloud` is a plain-Python package (ADR-0010); `rclpy` isn't a
     pip dependency and doesn't fit here. This is a real, unresolved architecture question this
     task surfaced: either bridge a ROS 2 node's observations into this package's
     `TelemetryIngestor.record_event` some other way, or bridge ROS 2 telemetry onto MQTT upstream.
     **Needs a Test Bench Owner decision**, not a unilateral choice by this task - flagged in
     `cloud/telemetry_ingestor/README.md` → "Known limitations".
  2. No real BigQuery-backed `TelemetryStore` (needs the schema/dataset work from ADR-0005, not
     implemented anywhere in this repository yet).

## Acceptance Criteria

- [x] `record_event`/`get_run_events` match `specs/api-contracts.md`'s `POST`/`GET` contract
- [x] Publish/persist failures are logged, never raised from `record_event` (ADR-0005: must not
  block or slow the live run)
- [x] `MqttTelemetrySubscriber` actually connects, subscribes, and forwards decoded JSON payloads
  tagged `source="mqtt"` - real logic, not a stub, verified with a duck-typed fake MQTT client
- [x] Undecodable MQTT payloads are logged and skipped, not raised (would otherwise crash the
  paho-mqtt callback thread)
- [ ] ROS 2 topic subscription (blocked on the architecture decision above)
- [ ] Real BigQuery-backed `TelemetryStore` (blocked on ADR-0005 schema/dataset work)

## Definition of Done

- Implementation matches `specs/api-contracts.md` and ADR-0005 for everything in scope; the two
  gaps above are explicit, tracked, and surfaced for a decision rather than silently assumed
- Coding conventions (ADR-0007) followed: type hints, no bare `except` (all catches are typed:
  `TelemetryPublishError`, `TelemetryStoreError`, `(UnicodeDecodeError, json.JSONDecodeError)`,
  `(OSError, mqtt.WebsocketConnectionError)`), no mutable default arguments, Google-style
  docstrings, structured logging
- Tests pass: `pytest cloud/telemetry_ingestor/tests -q` → 16 passed (real execution; `paho-mqtt`
  confirmed installed and importable in this environment)
- Docs updated: `cloud/telemetry_ingestor/README.md` gained "Implementation (VDA-007)" and "Known
  limitations" sections; added `paho-mqtt` to `cloud/pyproject.toml` dependencies (was missing
  despite the README already describing MQTT subscription as a responsibility)
- PR not yet opened — status `Review`, pending user review of this worktree
  (`feature/VDA-007-telemetry-ingestor`)
