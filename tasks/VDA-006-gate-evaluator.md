# Task: VDA-006 - gate evaluator (PASS/FAIL decision + rollback advice)

Status: `Review`
Sprint: sprint-1 (opportunistic pickup — independent of the sprint's stated T01/T05 goal; see note
below)
Backlog item: PB-007

## Goal

Implement `cloud/gate_evaluator`: apply `standards/acceptance_criteria.yaml` to a run's report and
emit a `PASS`/`FAIL` decision with a rollback recommendation on `FAIL` (T08_bad_release_detection,
T09_rollback_validation).

## Background

`ADR-0003` names `gate_evaluator` as the single point where both conformance-tier and
mission-tier test results are combined into one release decision. Until this task, the package was
an empty scaffold (`cloud/gate_evaluator/__init__.py` only). This task builds the evaluator so it
is ready as soon as `cloud/report_generator` (not yet implemented) can hand it a real
`AcceptanceReport`.

Picked up alongside VDA-004 (T01 conformance) and VDA-005 (`ros2_to_vda5050`) as three
independent, non-conflicting workstreams (see `tasks/README.md` history) — this one touches only
`cloud/gate_evaluator`, so it does not collide with the in-progress VDA-001/VDA-002/VDA-003 work.

## Related context

- Spec: `specs/api-contracts.md` → "Gate Evaluator" (`evaluate` request/response shape)
- ADR: `adrs/ADR-0003-testing-acceptance-strategy.md`, `adrs/ADR-0006-report-format.md`,
  `adrs/ADR-0008-software-version-deployment.md`
- Standard: `standards/vda5050_test_coverage.md` (T08, T09) / `standards/acceptance_criteria.yaml`
  (all rule IDs, especially `GATE-001`, `GATE-002`)

## Scope

- In scope: `Rule`/`GateResult`/`RuleFailure` data model, `rules_loader.load_rules()` (parses +
  validates `acceptance_criteria.yaml`), `evaluator.evaluate(report, rules, release_ledger)`
  (data-driven blocking-rule evaluation, threshold/comparator + boolean checks, rollback-target
  lookup), a `ReleaseLedger` read port + `InMemoryReleaseLedger` stub, unit tests for all of the
  above.
- Out of scope (explicit follow-up work, not delivered here): a real BigQuery-backed
  `ReleaseLedger` implementation (needs `cloud/report_generator` + the release-ledger schema from
  ADR-0008, neither of which exist yet); `cloud/report_generator` itself and the real
  `AcceptanceReport`/`checks` dict shape it will produce — this task defines its own interpretation
  of the `report` input shape from `specs/api-contracts.md` pending that component.

## Acceptance Criteria

- [x] `evaluate()` returns `PASS` when every blocking rule's check passes, and its response shape
  matches `specs/api-contracts.md` (`decision`, `failedRules`, `rollbackTarget`)
- [x] `evaluate()` returns `FAIL` with the correct failed rule IDs when a boolean check is falsy, a
  threshold/comparator check is breached, or a check result is missing entirely
- [x] `GATE-001`/`GATE-002` are never evaluated as leaf per-report checks (they describe the
  aggregate decision and the T09 re-run flow respectively, not a `checks` lookup)
- [x] On `FAIL`, `rollbackTarget` names the most recent `PASS` software version for the same
  `robotId` from the `ReleaseLedger`, or the explicit `NO_KNOWN_GOOD_VERSION` sentinel when none
  exists (never a silent `null`)
- [x] `rules_loader` rejects a malformed `acceptance_criteria.yaml` (missing field, unpaired
  threshold/comparator, unknown comparator, duplicate `rule_id`) with a clear error
- [x] All rule logic is data-driven from `acceptance_criteria.yaml` — no rule_id-specific branching
  in code
- [ ] `cloud/gate_evaluator` is exercised against a real `cloud/report_generator` output (blocked on
  that component's implementation)
- [ ] A real (BigQuery-backed) `ReleaseLedger` is wired in (blocked on ADR-0008's release-ledger
  schema work, tracked under PB-008)

## Definition of Done

- Implementation matches `specs/api-contracts.md` and ADR-0003/0006/0008 — met for everything in
  scope; the two out-of-scope items above are explicit, tracked follow-ups, not silent gaps
- Coding conventions (ADR-0007) followed: type hints throughout, no bare `except`, no mutable
  default arguments, Google-style docstrings on public functions/classes, structured logging (no
  `print`)
- Tests pass: `pytest cloud/gate_evaluator/tests -q` → 23 passed (real execution — this package is
  plain Python, no ROS 2/Gazebo toolchain dependency, unlike VDA-003)
- Docs updated: `cloud/gate_evaluator/README.md` now documents the `report` input shape, the
  `ReleaseLedger` port decision, and known limitations
- PR not yet opened — status `Review`, pending user review of this worktree
  (`feature/VDA-006-gate-evaluator`)
