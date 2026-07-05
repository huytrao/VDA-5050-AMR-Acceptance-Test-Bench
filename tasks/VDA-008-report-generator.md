# Task: VDA-008 - report generator (AcceptanceReport model + Markdown/HTML renderers)

Status: `Review`
Sprint: sprint-1 (opportunistic pickup, independent of the sprint's stated T01/T05 goal)
Backlog item: PB-007

## Goal

Implement `cloud/report_generator`: the shared `AcceptanceReport` data model, the Markdown audit
report and HTML visualization dashboard renderers (ADR-0006), and the write-side release ledger
port (ADR-0008).

## Background

Until this task, `cloud/report_generator` was an empty scaffold. `cloud/gate_evaluator` (VDA-006,
a different branch) already implements rule evaluation and the PASS/FAIL decision; this task does
not duplicate that logic — it renders an already-computed set of `RuleOutcome`s (rule_id,
description, test_case, passed, evidence) plus a decision/rollback target into the two artifacts
ADR-0006 requires.

## Related context

- Spec: `reports/sample_acceptance_report.md` (the exact Markdown structure this renders)
- ADR: `adrs/ADR-0006-report-format.md`, `adrs/ADR-0008-software-version-deployment.md`,
  `adrs/ADR-0005-telemetry-pipeline.md` (telemetry input for the dashboard)
- Standard: `standards/acceptance_criteria.yaml` (rule `description`/`test_case` labels)

## Scope

- In scope: `AcceptanceReport`/`RuleOutcome` model (with `decision`/`rollback_target` consistency
  validation); `render_markdown()` (matches `reports/sample_acceptance_report.md` exactly, spacing
  included); `render_html()` (test-case summary table with inline failure evidence, telemetry
  timeline, T03 connection-loss/recovery bar - self-contained, light/dark aware, HTML-escaped);
  `acceptance_rules.load_rule_info()` (labels only, not evaluation); `ReleaseLedgerWriter` write
  port + `release_ledger_schema.md` (the BigQuery table definition both this package's writer and
  `cloud/gate_evaluator`'s reader, VDA-006, should target once a real dataset exists).
- Out of scope (explicit, not silently dropped): calling `cloud/gate_evaluator` itself (a
  different, unmerged branch) to actually compute `RuleOutcome`s/decision — this task's renderers
  accept those as already-computed input; gluing `scenario_runner → gate_evaluator →
  report_generator` into one real end-to-end run is orchestration work for later, once VDA-004,
  005, 006, 007, 010, 011 have all merged. Also out of scope: a real BigQuery-backed
  `ReleaseLedgerWriter`.

## Acceptance Criteria

- [x] `render_markdown()` output matches `reports/sample_acceptance_report.md`'s section
  structure and blank-line spacing exactly (verified by direct comparison during development, not
  just presence-of-substring checks)
- [x] `AcceptanceReport` rejects an inconsistent `decision`/`rollback_target` combination at
  construction time (`ValueError`), rather than allowing a `FAIL` with a silent `None` rollback
- [x] `render_html()` groups rules by test case, marks a test case FAIL if any of its rules failed,
  and shows failing rules' description/evidence inline
- [x] `render_html()` HTML-escapes rule description/evidence text (tested with a deliberately
  malicious `<script>` string)
- [x] `render_html()` renders a proportional-width connection-state segment bar from Connection
  topic telemetry events, and a plain-list fallback when no telemetry events are given
- [x] `acceptance_rules.load_rule_info()` covers all 10 rules in `standards/acceptance_criteria.yaml`
- [ ] Real `scenario_runner`/`gate_evaluator` output wired in end to end (deferred — orchestration
  work once other branches merge)
- [ ] Real BigQuery-backed `ReleaseLedgerWriter` (deferred — needs a provisioned dataset)

## Definition of Done

- Implementation matches `reports/sample_acceptance_report.md` and ADR-0006/0008 for everything in
  scope; the two deferrals above are explicit and tracked, not silent gaps
- Coding conventions (ADR-0007) followed: type hints, no bare `except`, no mutable default
  arguments, Google-style docstrings, Jinja2 `autoescape` for the HTML renderer (defensive against
  XSS from robot-reported strings ending up in a rendered report)
- Tests pass: `pytest cloud/report_generator/tests -q` → 21 passed (real execution; plain Python,
  no ROS 2/Gazebo/live-GCP dependency)
- Docs updated: `cloud/report_generator/README.md` gained "Implementation (VDA-008)" and "Known
  limitations"; new `release_ledger_schema.md`
- PR not yet opened — status `Review`, pending user review of this worktree
  (`feature/VDA-008-report-generator`)
