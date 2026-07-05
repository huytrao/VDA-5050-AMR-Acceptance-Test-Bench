# BUG-009: run_suite can falsely PASS unexercised T03/T05/T06/T07 scenarios

Status: `Resolved`

## Actual behavior

The initial live `scenario_runner.run_suite` attempt produced a PASS report even though it only
executed the T01 order path and then inferred success for mission/resilience/stale-order checks
from idle telemetry.

The generated report marked these rules as passed:

- `OPS-003` without simulating an MQTT outage/recovery.
- `MSN-005` without sending the A -> B -> C mission route.
- `SAF-001` without spawning the blocked-path obstacle or measuring collisions.
- `VDA-ORD-002` without sending a stale order update.

## Expected behavior

The full-suite runner must not approve deployment unless each required T01-T09 scenario is actually
exercised or explicitly validated. Missing scenario execution should fail/block the gate with
evidence.

## Evidence

Live command:

```sh
python -m scenario_runner.run_suite --manufacturer vinrobotics_sim --serial-number AMR-SIM-001 --host localhost --port 1883 --software-version dev-live --output-dir runs/reports --db-path runs/vda5050_bench.db --state-timeout 20 --log-level INFO
```

Generated metadata:

```json
{
  "run_id": "4d8d684b7a9340f69383fe40b917e49e",
  "decision": "PASS",
  "failed_rules": []
}
```

Code evidence: `_check_mission`, `_check_collision`, `_check_stale_order`, and
`_reconnect_time_check` used observational heuristics instead of driving the required scenarios.

## Impact

High. This can produce a false deployment approval for T03/T05/T06/T07 and therefore invalidates
T08/T09 gate evidence.

## Related context

- Test case: `standards/vda5050_test_coverage.md` (T03, T05, T06, T07, T08, T09)
- Rule: `standards/acceptance_criteria.yaml` (`OPS-003`, `MSN-005`, `SAF-001`, `VDA-ORD-002`)
- Task: VDA-016 full-suite live orchestration

## Validation

Resolved by changing `run_suite` so unexercised scenarios fail/block instead of passing:

- T03 `reconnect_time_seconds` uses a failing sentinel unless an outage/recovery is observed.
- T05 `mission_completed` is `False` until the A -> B -> C route is actually executed.
- T06 `collision_count` uses a failing sentinel until the blocked-path scenario is executed and
  measured.
- T07 `stale_order_rejected` is `False` until a stale order update is actually sent.

Validation:

```text
python -m scenario_runner.run_suite --manufacturer vinrobotics_sim --serial-number AMR-SIM-001 --host localhost --port 1883 --software-version dev-live --output-dir runs\reports --db-path runs\vda5050_bench.db --state-timeout 20 --log-level INFO
...
Decision: FAIL
failed_rules: OPS-003, MSN-005, SAF-001, VDA-ORD-002
```
