# Release Ledger Schema (ADR-0008)

`cloud/report_generator` writes one row per completed run; `cloud/gate_evaluator` reads the same
table (filtered to `gate_decision = 'PASS'`, most recent `timestamp` per `robot_id`) to compute a
`rollbackTarget`. Defined here since `report_generator` is the writer (ADR-0008); `gate_evaluator`'s
own `ReleaseLedger` read port (see that package's `release_ledger.py`, VDA-006) must be reconciled
against this exact schema once both branches merge — this file is that reconciliation point.

## BigQuery table definition (not yet provisioned — see "Known limitations")

```sql
CREATE TABLE IF NOT EXISTS `<project>.<dataset>.release_ledger` (
    robot_id        STRING NOT NULL,
    software_version STRING NOT NULL,
    run_id          STRING NOT NULL,
    timestamp       TIMESTAMP NOT NULL,
    gate_decision   STRING NOT NULL  -- 'PASS' or 'FAIL'
)
PARTITION BY DATE(timestamp)
CLUSTER BY robot_id;
```

- One row per completed run — never updated in place, only appended (matches BigQuery's
  append-friendly, immutable-row model and keeps a full audit history).
- `gate_evaluator`'s rollback lookup is `SELECT software_version FROM release_ledger WHERE robot_id
  = @robot_id AND gate_decision = 'PASS' ORDER BY timestamp DESC LIMIT 1`.

## Known limitations

- This schema is **not yet provisioned** in any real BigQuery dataset — no dataset/project exists
  for this repository yet (see `adrs/ADR-0005-telemetry-pipeline.md`). `ReleaseLedgerWriter` (this
  package) and `ReleaseLedger` (`cloud/gate_evaluator`, VDA-006) are both ports with in-memory
  implementations for now; a real `google-cloud-bigquery`-backed implementation of both is
  follow-up work once a dataset exists, and should use this exact column set so the two ports stay
  reconcilable.
