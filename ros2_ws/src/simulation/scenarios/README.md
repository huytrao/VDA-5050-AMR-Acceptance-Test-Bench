# scenarios

Scenario/launch definitions consumed by `test_controller/scenario_runner`, one per test case in
[standards/vda5050_test_coverage.md](../../../../standards/vda5050_test_coverage.md):

- `normal_mission.yaml` — T05: route A → B → C
- `blocked_path.yaml` — T06: obstacle placed mid-route
- `connection_loss.yaml` — T03: 10-second MQTT outage
- `stale_order.yaml` — T07: out-of-sequence `orderUpdateId`
- `bad_release.yaml` / `rollback.yaml` — T08/T09: full-suite runs against a candidate and a
  rollback target

Scenario files are YAML, schema-validated before use (see
[ADR-0002](../../../../adrs/ADR-0002-tech-stack.md)).
