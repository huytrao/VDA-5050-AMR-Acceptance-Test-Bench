# gate_evaluator

Applies [standards/acceptance_criteria.yaml](../../standards/acceptance_criteria.yaml) to a run's
acceptance report and emits the release decision.

Responsibilities:

- Evaluate every blocking rule against the report; any failure produces a `FAIL` decision
  (`T08_bad_release_detection`)
- On `FAIL`, name a `rollbackTarget`: the most recent software version for the same robot that
  previously produced a `PASS`, read from the release ledger (`T09_rollback_validation`) — see
  [ADR-0008](../../adrs/ADR-0008-software-version-deployment.md)
- Never encode pass/fail logic outside `acceptance_criteria.yaml` — rules must be data-driven so
  QA/Test Engineers can change the bar without a code change

See [specs/api-contracts.md](../../specs/api-contracts.md) for the evaluate API contract.

## Implementation (VDA-006)

- `rules_loader.load_rules()` parses and validates `standards/acceptance_criteria.yaml` into typed
  `Rule` objects (fails fast on a missing field, an unpaired `threshold`/`comparator`, an unknown
  comparator, or a duplicate `rule_id`).
- `evaluator.evaluate(report, rules, release_ledger)` implements the `evaluate` API: `report` is a
  dict with `robotId` and a `checks` mapping from each rule's `check` key (e.g.
  `order_schema_valid`, `collision_count`) to that check's observed value for the run. `GATE-001`
  and `GATE-002` are never evaluated as leaf checks — `GATE-001` describes the aggregate decision
  this function computes, and `GATE-002` (T09) describes a second `evaluate()` call against the
  rollback target's own report, performed by the caller.
- `release_ledger.ReleaseLedger` is a small read-only port (`get_last_pass(robot_id)`), not a live
  BigQuery client — `cloud/report_generator` and the BigQuery-backed ledger from
  [ADR-0005](../../adrs/ADR-0005-telemetry-pipeline.md)/[ADR-0008](../../adrs/ADR-0008-software-version-deployment.md)
  are not implemented yet in this repository. `InMemoryReleaseLedger` is the test/dry-run
  implementation; wiring a BigQuery-backed `ReleaseLedger` is follow-up work for whichever task
  implements `cloud/report_generator` + the release ledger schema.
- On `FAIL` with no prior `PASS` for the robot, `rollbackTarget` is the explicit
  `NO_KNOWN_GOOD_VERSION` sentinel (still a `string`, matching the `string | null` API shape) rather
  than a silent `null` that would be indistinguishable from "no rollback needed" — see ADR-0008
  Consequences.

## Known limitations

- No live BigQuery release ledger integration — see the `ReleaseLedger` port note above.
- No live `cloud/report_generator` producing a real `AcceptanceReport`/`checks` dict yet; the
  `report` shape consumed by `evaluate()` is this task's own interpretation of
  `specs/api-contracts.md`, to be reconciled with `report_generator`'s actual output when that
  component is implemented.
