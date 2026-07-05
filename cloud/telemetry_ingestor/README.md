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
- No real BigQuery-backed `TelemetryStore` yet - see "Implementation" above.
