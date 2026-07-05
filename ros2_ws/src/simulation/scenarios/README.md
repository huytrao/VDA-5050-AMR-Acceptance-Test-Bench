# scenarios

Scenario/launch definitions consumed by `test_controller/scenario_runner`, one per test case in
[standards/vda5050_test_coverage.md](../../../../standards/vda5050_test_coverage.md):

- `normal_mission.yaml` — T05: route A → B → C (present, VDA-003)
- `blocked_path.yaml` — T06: obstacle placed mid-route (present, VDA-003)
- `connection_loss.yaml` — T03: 10-second MQTT outage (not yet created — no MQTT/order_sender
  behavior to reference until VDA-001 lands)
- `stale_order.yaml` — T07: out-of-sequence `orderUpdateId` (not yet created)
- `bad_release.yaml` / `rollback.yaml` — T08/T09: full-suite runs against a candidate and a
  rollback target (not yet created)

Scenario files are YAML, schema-validated before use (see
[ADR-0002](../../../../adrs/ADR-0002-tech-stack.md)) — `test_controller/scenario_runner` owns the
actual schema/validator; VDA-003 only authored `normal_mission.yaml`/`blocked_path.yaml` as plain
YAML matching `../gazebo_warehouse/config/waypoints.yaml`.
