# telemetry_ingestor

Streams MQTT and ROS 2 telemetry from a live test run into Google Cloud.

Responsibilities:

- Passively subscribe to relevant MQTT topics (state, connection, order) and ROS 2 topics during a
  run — never participates in the VDA 5050 exchange itself
- Publish events to Google Cloud Pub/Sub, tagged with the run's `runId`
- Persist to BigQuery (structured, queryable) and/or Cloud Storage (raw archive)

See [ADR-0005](../../adrs/ADR-0005-telemetry-pipeline.md) for the pipeline design and why
ingestion is decoupled from the live run.
