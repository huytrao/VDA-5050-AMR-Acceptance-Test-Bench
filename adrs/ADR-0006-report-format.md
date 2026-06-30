# ADR-0006: Acceptance Report Format

## Status

Accepted

## Context

The report is the deliverable everyone outside the engineering team actually looks at: the Fleet
Release Manager to decide go/no-go, and — since this project also serves as a portfolio piece — a
recruiter or hiring manager who has no VDA 5050 background.

## Decision

`cloud/report_generator` produces two artifacts per run, from the same underlying data:

1. **Markdown acceptance report** — the audit artifact. Fixed section structure: Standard, Robot,
   Software version, Test environment, Cloud backend, Result, Failed (rule IDs + reason), Passed
   (rule IDs), Decision, Rollback target. See
   [/reports/sample_acceptance_report.md](../reports/sample_acceptance_report.md) as the reference
   example.
2. **HTML visualization dashboard** — the presentation artifact. Shows, without requiring VDA 5050
   knowledge to read: a pass/fail summary per test case (T01–T09), a telemetry timeline for the
   run, and a connection-loss/recovery chart for T03. Kept plain and legible: consistent light/dark
   styling, no unnecessary chrome.

Both are generated from the same `AcceptanceReport` data model — the dashboard is a rendering of
it, not a separate source of truth.

## Rationale

- Markdown is git-diffable and trivial to review in a PR — good for the audit trail.
- A generated HTML dashboard makes the result legible to a non-technical audience in seconds,
  which matters both for the Fleet Release Manager and for demoing this project as a portfolio
  piece (see `specs/product-vision.md` → "Presentation goal").
- Deriving both from one data model avoids the two artifacts drifting apart.

## Consequences

- `report_generator` must produce a stable intermediate `AcceptanceReport` structure that both
  renderers (Markdown, HTML) consume — changing report content means updating that structure once,
  not each renderer independently.
- New rule IDs added to `standards/acceptance_criteria.yaml` must render in both artifacts without
  code changes to the renderers (data-driven, not hardcoded per rule).
