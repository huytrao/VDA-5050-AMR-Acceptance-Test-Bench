# ADR-0005: Telemetry Pipeline

## Status

Accepted

## Context

An acceptance report is only as trustworthy as the evidence behind it. Test results need a durable,
queryable record of what actually happened during a run — not just a final pass/fail line.

## Decision

`cloud/telemetry_ingestor` subscribes to all relevant MQTT topics (state, connection, order) and
relevant ROS 2 topics during a run, and streams them to Google Cloud Pub/Sub. A downstream
subscriber persists events to BigQuery (structured, queryable) and/or Cloud Storage (raw
bag/log archive). `cloud/report_generator` and `cloud/gate_evaluator` read from this persisted
telemetry, never from the live MQTT stream directly, so report generation is reproducible after
the run ends.

## Rationale

- Streaming via Pub/Sub decouples the live test run from potentially-slow cloud writes.
- BigQuery gives `report_generator` a queryable source for building conformance/timeline data
  (including the visualization dashboard — see [ADR-0006](./ADR-0006-report-format.md)).
- Raw archive in Cloud Storage preserves full evidence for audits or vendor disputes even if the
  structured schema changes later.

## Consequences

- Every test run must carry a unique `runId` used consistently across MQTT metadata, Pub/Sub
  messages, and BigQuery rows.
- `cloud/telemetry_ingestor` must not block or slow down the live scenario run; it is a passive
  subscriber, never a participant in the VDA 5050 message exchange.
