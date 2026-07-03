# report_generator

Builds the acceptance report from a run's telemetry and test results.

Responsibilities:

- Aggregate `scenario_runner` test results + `telemetry_ingestor` data into one
  `AcceptanceReport` data model
- Write one row to the release ledger per completed run (`robotId`, `softwareVersion`, `runId`,
  `timestamp`, `gateDecision`) — see [ADR-0008](../../adrs/ADR-0008-software-version-deployment.md)
- Render the Markdown acceptance report (audit artifact) — see
  [reports/sample_acceptance_report.md](../../reports/sample_acceptance_report.md)
- Render the HTML visualization dashboard (presentation artifact) from the same data: pass/fail
  summary per test case, telemetry timeline, connection-loss/recovery chart — so the result is
  legible to a non-technical viewer

See [ADR-0006](../../adrs/ADR-0006-report-format.md) for why both artifacts exist and why they
must share one data model.
