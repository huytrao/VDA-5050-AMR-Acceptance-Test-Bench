# telemetry_ingestor

Streams MQTT and ROS 2 telemetry from a live test run into Google Cloud.

Responsibilities:

- Passively subscribe to relevant MQTT topics (state, connection, order) and ROS 2 topics during a
  run — never participates in the VDA 5050 exchange itself
- Publish events to Google Cloud Pub/Sub, tagged with the run's `runId`
- Persist to BigQuery (structured, queryable) and/or Cloud Storage (raw archive)

See [ADR-0005](../../adrs/ADR-0005-telemetry-pipeline.md) for the pipeline design and why
ingestion is decoupled from the live run.

## Implementation (VDA-007)

- `TelemetryIngestor.record_event(run_id, source, topic, payload)` implements
  `POST /telemetry/runs/{runId}/events`; `get_run_events(run_id)` implements
  `GET /telemetry/runs/{runId}` (see `specs/api-contracts.md`).
- `EventPublisher` (Pub/Sub) and `TelemetryStore` (BigQuery/Storage) are both small read/write
  ports, not live GCP clients: `InMemoryEventPublisher`/`InMemoryTelemetryStore` back tests and
  local dry runs; `PubSubEventPublisher` wraps a real, constructor-injected
  `google.cloud.pubsub_v1.PublisherClient`, but no BigQuery-backed `TelemetryStore` exists yet
  (needs the schema/dataset work from ADR-0005 - not implemented anywhere in this repository).
- Per ADR-0005 Consequences ("must not block or slow down the live scenario run"),
  `record_event` catches `TelemetryPublishError`/`TelemetryStoreError` from the ports and logs
  them rather than raising - a telemetry hiccup must never interrupt the VDA 5050 exchange this
  package passively observes.
- `MqttTelemetrySubscriber` is a real, working passive MQTT subscriber (paho-mqtt, mirrors
  `order_sender.mqtt_publisher`'s connection-lifecycle style) that forwards every message on its
  subscribed topics into `TelemetryIngestor.record_event(source="mqtt", ...)`.

## Live deployment (project `fair-yew-499804-r2`)

`telemetry_ingestor.live_runner` (new) wires the existing `PubSubEventPublisher` and
`MqttTelemetrySubscriber` into one runnable process that mirrors live MQTT order/state/connection/
factsheet traffic for one robot into a real Pub/Sub topic:

```sh
python -m telemetry_ingestor.live_runner \
  --run-id <run-id> --gcp-project fair-yew-499804-r2 --pubsub-topic vda5050-telemetry \
  --manufacturer vinrobotics_sim --serial-number AMR-SIM-001
```

Provisioned infrastructure (created directly with `gcloud`/`bq`/`gsutil`, no Terraform/IaC yet):

- Pub/Sub topic `vda5050-telemetry`.
- BigQuery dataset `vda5050_telemetry`, table `telemetry_events`, fed by a native
  Pub/Sub-to-BigQuery subscription (`vda5050-telemetry-to-bq`, `--write-metadata`, no
  `--use-table-schema`/`--use-topic-schema`) — chosen over schema-aware parsing because the
  message body's `payload` field is a nested JSON object, and BigQuery's `tabledata.insertAll`-based
  write path (which schema-aware Pub/Sub subscriptions use under the hood) requires JSON-typed
  columns to be given as JSON-encoded *strings*, not nested objects (`insert_rows_json` returns
  `"This field: payload is not a record."` otherwise). Query event fields with
  `JSON_EXTRACT_SCALAR(SAFE_CONVERT_BYTES_TO_STRING(data), "$.topic")` etc.
- Cloud Storage bucket `fair-yew-499804-r2-vda5050-telemetry-raw`, fed by a native
  Pub/Sub-to-Cloud-Storage subscription (`vda5050-telemetry-to-gcs`, 5-minute batching window) for
  the raw archive ADR-0005 calls for.
- The Pub/Sub service agent (`service-<project-number>@gcp-sa-pubsub.iam.gserviceaccount.com`)
  needs `roles/storage.objectCreator` + `roles/storage.legacyBucketReader` on the bucket and
  `roles/bigquery.dataEditor` on the project (dataset-level IAM required allowlisting on this
  project, so it was granted at the project level instead) before either export subscription can
  deliver.

Live-verified 2026-07-06: ran `live_runner` against the live `mosquitto`/`robot_adapter`/
`gazebo_sim` stack; real State messages (`operatingMode`, `mobileRobotPosition`, ...) landed in
both the BigQuery table and as newline-delimited JSON files in the GCS bucket within seconds.

This streams a *copy* of live traffic to Google Cloud; it does not replace `local_backend`
(SQLite-backed) as the source of truth `run_suite`/`report_generator` read from — see
`cloud/local_backend/local_pipeline.py`'s docstring for how a future `cloud.gcp_pipeline` module
would take over that role.

## Known limitations

- **No ROS 2 topic subscription is implemented.** `cloud` is a plain-Python package (ADR-0010);
  `rclpy` is not a pip dependency and does not fit this package's packaging model, so there is no
  way to subscribe to ROS 2 topics from inside `cloud/telemetry_ingestor` as currently structured.
  This is a real, unresolved architecture question this task surfaced rather than one this task
  could safely decide alone: either (a) a small ROS 2 node inside `ros2_ws` forwards observed
  topics into this package's `TelemetryIngestor.record_event` (needs an IPC/HTTP bridge between
  the two runtimes), or (b) ROS 2 telemetry is instead bridged onto MQTT topics upstream and
  observed the same way as VDA 5050 messages. Flagging for a Test Bench Owner decision rather than
  guessing; `source="ros2"` is already supported by the data model/API so either resolution slots
  in without a breaking change.
- `TelemetryStore` (the in-process read-back port `report_generator`/`gate_evaluator` would query)
  still has no BigQuery-backed implementation — `live_runner` only wires the Pub/Sub *publish* side
  to real infrastructure. The BigQuery table above is real and queryable, but nothing in this repo
  reads from it yet; `run_suite` still reads reports from the local SQLite-backed pipeline.
