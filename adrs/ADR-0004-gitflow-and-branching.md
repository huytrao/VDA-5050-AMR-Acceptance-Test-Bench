# ADR-0004: GitFlow and Branching Strategy

## Status

Accepted

## Decision

- `main` is always stable and deployable as a reference/demo bench.
- Work happens on `feature/<task-id>-short-name` branches (task ID format `VDA-NNN`).
- `hotfix/*` only for urgent fixes to `main`.
- `release/*` only when release stabilization is needed.
- All changes land via PR review; no direct commits to `main`.
- Commit messages: `<task-id>: <short description>` (e.g. `VDA-003: add connection-loss scenario`).

See [/docs/gitflow.md](../docs/gitflow.md) for the day-to-day quick reference.

## Rationale

Small, reviewable, task-linked changes keep the acceptance bench itself auditable — the same
rigor the bench demands of the robots it tests should apply to the bench's own codebase.
