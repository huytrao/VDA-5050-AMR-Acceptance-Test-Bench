# ADR-0008: Software Version Deployment & Release Ledger

## Status

Accepted

## Context

`T08_bad_release_detection` and `T09_rollback_validation` both require the bench to actually run
a *specific* candidate `SoftwareVersion` of the robot stack, and — on `FAIL` — to know which prior
version last produced a `PASS` so it can recommend a rollback target and then re-run the suite
against it. Neither "how do we swap versions" nor "where is pass/fail history kept" was previously
specified anywhere in `/specs` or `/adrs`.

## Decision

**Version identity and swap**: `robot_adapter` (both `vda5050_to_ros2` and `ros2_to_vda5050`)
ships as a versioned Docker image; `SoftwareVersion` *is* that image tag (e.g. `v0.8.4`). Running
the suite against a candidate version means deploying that image tag into the test environment
(docker compose for local/CI runs) before `scenario_runner` starts a scenario. `simulation` and
`test_controller` are not versioned per run — only `robot_adapter` is, since that's the component
an AMR vendor actually changes between releases.

**Release ledger**: `cloud/report_generator` writes one row per completed run to a small persisted
release ledger (a BigQuery table, alongside the telemetry data from
[ADR-0005](./ADR-0005-telemetry-pipeline.md)): `robotId`, `softwareVersion`, `runId`, `timestamp`,
`gateDecision`. `cloud/gate_evaluator` reads this ledger — not local process memory — to compute
`RollbackRecommendation`: the most recent `softwareVersion` for the same `robotId` with
`gateDecision = PASS`. This makes rollback recommendations survive across runs, machines, and CI
jobs.

## Rationale

- Docker image tags are already how most ROS 2 stacks package a release; reusing that as
  `SoftwareVersion` avoids inventing a parallel versioning scheme.
- Only versioning `robot_adapter` (not the whole stack) keeps the swap fast and matches the real
  integration boundary from [ADR-0001](./ADR-0001-architecture-style.md) — the vendor's code is
  what's under test, not the bench's own components.
- A persisted ledger (vs. in-memory "last run's result") is required for `T09` to work at all: the
  rollback target must be known even if the FAIL run and the rollback run happen in different CI
  jobs, days apart.

## Consequences

- `robot_adapter` needs a container build/publish step before it can be tested this way — out of
  scope for this ADR, tracked as a backlog item.
- The release ledger schema (`robotId`, `softwareVersion`, `runId`, `timestamp`, `gateDecision`)
  must be created alongside the telemetry BigQuery schema in the same implementation task.
- If no prior `PASS` exists for a `robotId` (e.g. its first-ever run fails), `gate_evaluator` has no
  rollback target to recommend — this must surface as an explicit "no known-good version" result,
  not a silent `null`.
