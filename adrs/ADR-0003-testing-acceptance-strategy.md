# ADR-0003: Testing & Acceptance Strategy

## Status

Accepted

## Context

"Does the robot work" is not one test — it's a mix of protocol conformance (does it speak VDA 5050
correctly) and mission behavior (does it complete the job under realistic conditions). These need different test
shapes and different failure semantics.

## Decision

Two tiers, both feeding one gate:

1. **Protocol conformance tests** — schema/field validation of order, state, connection, factsheet
   messages against the vendored official schemas in
   [specs/schemas/vda5050-3.0.0/](../specs/schemas/vda5050-3.0.0/) (not hand-written field lists).
   Maps to T01, T02, T04, T07 in `standards/vda5050_test_coverage.md`. Runs fast, no Gazebo
   required beyond a minimal robot adapter stub.
2. **Scenario-based mission acceptance tests** — full mission runs against
   `ros2_ws/src/simulation/gazebo_warehouse`, driven by `test_controller/scenario_runner`. Maps to T03, T05,
   T06, T08, T09. Slower, requires the full stack running.

`cloud/gate_evaluator` combines both tiers' results against `standards/acceptance_criteria.yaml` to
produce one `PASS`/`FAIL` decision plus rollback recommendation on FAIL.

## Rationale

- Conformance failures (e.g. missing `powerSupply`) are cheap to catch early and should not
  require a full mission run to surface.
- Mission failures (e.g. collision, blocked-path mishandling) can only be observed through a real
  simulated run — they are inherently slower and higher signal.
- Separating tiers lets CI fail fast on conformance before spending time on full scenario runs.

## Consequences

- `standards/vda5050_test_coverage.md` and `standards/acceptance_criteria.yaml` must stay in sync:
  every acceptance rule traces to exactly one test case, and every test case has at least one rule.
- `scenario_runner` must be able to run a single test case in isolation (for fast iteration) as
  well as the full T01–T09 suite (for a real acceptance run).
