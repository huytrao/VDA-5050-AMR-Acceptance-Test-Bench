# Task: VDA-014 - Gate evaluator and report generator integration

Status: `Done`
Sprint: sprint-1
Backlog item: PB-007

## Goal

Wire `cloud/gate_evaluator` and `cloud/report_generator` together so one run result can be
evaluated, rendered as Markdown/HTML, and written to the release ledger through a single
orchestration API.

## Background

VDA-006 implemented the gate evaluator and VDA-008 implemented the report renderers, but the
backlog still tracks the missing end-to-end handoff between them. PB-007 is not complete until a
caller can pass scenario results once and receive the gate decision plus both report artifacts.

## Related context

- Spec: `specs/vda5050-spec.md` sections 5-7.
- ADR: `adrs/ADR-0003-testing-acceptance-strategy.md`.
- ADR: `adrs/ADR-0006-report-format.md`.
- ADR: `adrs/ADR-0008-software-version-deployment.md`.
- Standard: `standards/vda5050_test_coverage.md` T08/T09.
- Standard: `standards/acceptance_criteria.yaml` gate rules.

## Scope

- In scope: a plain-Python orchestration API that converts raw check results into
  `gate_evaluator` input, builds an `AcceptanceReport`, renders Markdown and HTML, and writes the
  release-ledger row.
- In scope: unit tests covering passing and failing runs, rollback target propagation, and ledger
  writes.
- Out of scope: BigQuery-backed release ledger storage and live `scenario_runner`/ROS 2 execution.

## Acceptance Criteria

- [x] A caller can generate gate decision, Markdown, HTML, report model, and ledger record from one
  run input.
- [x] A failing run includes the rollback target returned by `gate_evaluator`.
- [x] The release-ledger writer receives the same decision rendered in the report, while rollback
  target remains in the gate result/report per ADR-0008.
- [x] Existing gate evaluator and report generator tests still pass.

## Definition of Done

- Implementation matches the spec.
- Related ADRs respected.
- Coding conventions (ADR-0007) followed.
- Tests pass: `python -m pytest cloud\gate_evaluator\tests cloud\report_generator\tests -q` -> 47
  passed.
- Docs updated: `cloud/report_generator/README.md` documents the VDA-014 integration pipeline.
- Known limitation: this accepts raw check results; live `scenario_runner` object wiring and a real
  BigQuery-backed release ledger remain follow-up work under PB-007/PB-008.
