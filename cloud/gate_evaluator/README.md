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
