# Task: VDA-022 - Deploy real Google Cloud telemetry infrastructure

Status: `Done`
Sprint: sprint-1
Backlog item: PB-006

## Goal

Provision real Google Cloud infrastructure for the telemetry pipeline (Pub/Sub, BigQuery, Cloud
Storage) and wire the existing `cloud/telemetry_ingestor` code to stream real live MQTT traffic
into it.

## Background

`cloud/telemetry_ingestor` (VDA-007) already implemented `PubSubEventPublisher` and
`MqttTelemetrySubscriber` against real, constructor-injected GCP client interfaces, but nothing in
the repository had ever run them against an actual GCP project — see ADR-0005 for the target
architecture (MQTT -> Pub/Sub -> BigQuery/Cloud Storage, decoupled from the live run). The user
asked to actually deploy this to Google Cloud.

## Related context

- ADR: `adrs/ADR-0005-telemetry-pipeline.md`
- Task: `tasks/VDA-007-telemetry-ingestor.md` (the code this task deploys)
- Backlog: `planning/backlog.md` PB-006

## Scope

- In scope: provisioning Pub/Sub topic, BigQuery dataset/table, Cloud Storage bucket, and the
  native export subscriptions connecting them; a small runnable script
  (`telemetry_ingestor/live_runner.py`) wiring the existing publisher/subscriber classes together;
  live verification against the running local stack.
- Out of scope (explicitly deferred, see `cloud/telemetry_ingestor/README.md`): a BigQuery-backed
  `TelemetryStore` read-back implementation, ROS 2 topic subscription, and running
  `report_generator`/`gate_evaluator` as a Cloud Run service (PB-007) — `run_suite` continues to
  read reports from the local SQLite-backed pipeline.

## Acceptance Criteria

- [x] Pub/Sub topic, BigQuery dataset/table, and GCS bucket exist in a real GCP project
- [x] A native Pub/Sub-to-BigQuery subscription and a native Pub/Sub-to-Cloud-Storage subscription
      deliver messages without any custom consumer code
- [x] `telemetry_ingestor.live_runner` streams real MQTT telemetry to the real Pub/Sub topic
- [x] Live-verified: real State messages observed landing in both BigQuery and Cloud Storage
- [x] Documentation updated (`cloud/telemetry_ingestor/README.md`, `README.md`,
      `planning/backlog.md`) to reflect what is now live vs. still planned

## Definition of Done

- Implementation matches ADR-0005
- Coding conventions (ADR-0007) followed (`live_runner.py` mirrors the existing `run_suite.py`
  argparse-based CLI style)
- Tests pass (`cloud/telemetry_ingestor/tests/test_live_runner.py`, existing
  `test_event_publisher.py`)
- Docs/contracts updated (this task deliberately keeps `PubSubEventPublisher`'s wire format
  unchanged; the BigQuery table schema was chosen around it rather than the other way around, see
  `cloud/telemetry_ingestor/README.md` "Live deployment" for why)
- Infra was provisioned directly via `gcloud`/`bq`/`gsutil` (no Terraform/IaC in this repo yet);
  reproducible commands are recorded in `cloud/telemetry_ingestor/README.md`
