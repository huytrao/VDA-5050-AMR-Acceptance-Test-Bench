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

See [standards/vda5050_test_coverage.md](../../standards/vda5050_test_coverage.md) for the full
test catalog and [ADR-0003](../../adrs/ADR-0003-testing-acceptance-strategy.md) for the
conformance-vs-mission tier split.
