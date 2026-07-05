"""Local-first backend for the VDA-5050 acceptance pipeline.

Replaces every Google Cloud dependency with local equivalents:

- ``SqliteTelemetryStore``   → stores MQTT telemetry events in a SQLite DB
- ``SqliteReleaseLedger``    → reads the release ledger from the same SQLite DB
- ``SqliteReleaseLedgerWriter`` → writes ledger rows to the same SQLite DB
- ``LocalReportSink``        → writes HTML + Markdown reports to a local dir
- ``LocalPipeline``          → wires all of the above into the ``ArtifactGenerator``
                               Protocol expected by ``scenario_runner.full_suite``

No GCP credentials are required at any point.  A single SQLite file at a
configurable path (default: ``./runs/vda5050_bench.db``) holds all
persistent state so that rollback-target lookups survive process restarts.

Switching to GCP later only requires swapping ``LocalPipeline`` for a
``GcpPipeline`` that uses ``PubSubEventPublisher`` and ``BigQueryTelemetryStore``
— the ``full_suite.py`` orchestrator and all scenario code are unchanged.
"""
