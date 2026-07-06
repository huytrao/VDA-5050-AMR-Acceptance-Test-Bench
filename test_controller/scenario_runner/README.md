# scenario_runner

Orchestrates the T01–T09 test catalog end to end: sequences `order_sender` calls, subscribes to
the robot's `state`/`connection`/`factsheet` topics, invokes validators, and scores each test case
against [standards/acceptance_criteria.yaml](../../standards/acceptance_criteria.yaml).

Responsibilities:

- Run a single test case in isolation (fast local iteration) or the full suite (a real acceptance
  run)
- Validate incoming messages against the VDA 5050 schema (conformance tier)
- Drive mission scenarios from `ros2_ws/src/simulation/scenarios` and observe outcome (mission tier)
- Emit per-test results consumed by `cloud/report_generator`

## Gate-check export (VDA-015)

`scenario_runner.gate_checks` converts isolated validator outcomes and numeric mission metrics into
the `{"robotId": ..., "checks": {...}}` payload consumed by `cloud/gate_evaluator` and the
VDA-014 report pipeline. It centralizes the check keys from
`standards/acceptance_criteria.yaml` without importing `cloud`, so the test-controller package stays
independent.

## Full-suite orchestration (VDA-016)

`scenario_runner.full_suite.run_full_suite()` sequences one candidate T01-T08 evaluation and, when
the candidate fails with a concrete rollback target, performs the T09 rollback re-run through an
injected backend. The module validates that the T01-T07 leaf checks required by
`standards/acceptance_criteria.yaml` are present before handing them to the injected gate/report
artifact generator.

See [standards/vda5050_test_coverage.md](../../standards/vda5050_test_coverage.md) for the full
test catalog and [ADR-0003](../../adrs/ADR-0003-testing-acceptance-strategy.md) for the
conformance-vs-mission tier split.

## T07 live stale-order driver (VDA-017)

`scenario_runner.run_suite` now exercises T07 by publishing a newer Order update for the active
`orderId`, then publishing a stale resend with a lower `orderUpdateId`. The runner validates the
State messages observed after the stale resend with `validate_stale_order_rejected()` and emits the
`stale_order_rejected` check consumed by `VDA-ORD-002`.

## T03 live connection recovery driver (VDA-018)

`scenario_runner.run_suite` can exercise T03 when launched with `--t03-break-command` and
`--t03-restore-command`. The break command should interrupt MQTT connectivity for the robot under
test; the restore command should re-enable it after the configured outage duration. The runner then
validates observed `Connection` messages against the vendored schema and emits both
`connection_schema_valid` and `reconnect_time_seconds`. If the commands are not configured, T03
fails explicitly so `OPS-003` cannot pass from idle telemetry.
