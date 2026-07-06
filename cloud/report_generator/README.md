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

## Implementation (VDA-008)

- `AcceptanceReport`/`RuleOutcome` (`models.py`) is the one shared data model; `__post_init__`
  enforces the `decision`/`rollback_target` consistency ADR-0008 requires (a `FAIL` must always
  carry an explicit rollback target - a real version or a sentinel - never a silent `None`).
- `markdown_renderer.render_markdown()` renders exactly the section structure/spacing in
  `reports/sample_acceptance_report.md` (Jinja2 template in `templates/acceptance_report.md.j2`).
- `html_renderer.render_html()` renders the dashboard: headline pass percentage, rule/test counts,
  a T01-T09 visual test map, a system-flow overview, blocking-failure cards, the detailed rule
  table, a telemetry timeline, and a T03 connection-loss/recovery panel. When Connection telemetry
  events are available, the T03 panel renders a proportional timeline; otherwise it falls back to
  the T03 rule outcomes so the dashboard still communicates what blocked the run. Self-contained
  (no external CSS/JS/fonts), light/dark aware, and HTML-escapes all rendered text by default
  (Jinja2 `autoescape`) since rule descriptions/evidence ultimately originate from robot-reported
  strings.
- `acceptance_rules.load_rule_info()` reads `standards/acceptance_criteria.yaml` for each rule's
  `description`/`test_case` labels only (not its threshold/comparator/severity - this package never
  evaluates rules, only renders already-computed `RuleOutcome`s a caller supplies).
- `release_ledger_writer.ReleaseLedgerWriter` (+`InMemoryReleaseLedgerWriter`) is the write-side
  ADR-0008 port; see `release_ledger_schema.md` for the BigQuery table definition this and
  `cloud/gate_evaluator`'s read-side `ReleaseLedger` (VDA-006) should both target once a real
  dataset exists.

## Integration pipeline (VDA-014)

`pipeline.generate_acceptance_artifacts()` is the end-to-end handoff between `gate_evaluator` and
`report_generator`: callers provide run metadata, raw check results, acceptance rules, a read-side
release ledger, and a write-side release ledger writer. The function evaluates the gate, builds the
shared `AcceptanceReport`, renders Markdown and HTML from that same model, writes the ADR-0008
ledger row, and returns all artifacts to the caller.

## Known limitations

- The pipeline accepts raw check results, not live `scenario_runner` objects yet. Wiring the live
  T01-T09 suite runner to this API is the next orchestration step.
- No real BigQuery-backed `ReleaseLedgerWriter` yet - see `release_ledger_schema.md`.
