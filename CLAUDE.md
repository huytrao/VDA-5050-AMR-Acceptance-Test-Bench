# CLAUDE.md

This file is the entry point for **Claude Code** working in this repository.

## Read AGENTS.md first

@AGENTS.md is the canonical agent contract. Read it completely before any task and follow
**all** of its rules — Repository Role, Agent Collaboration Rules, Workflow, Required Reading
Order, Documentation Structure, Coding Rules, Git Workflow, and Definition of Done.

CLAUDE.md does not replace AGENTS.md; it only adds Claude-specific rules below. If anything
here conflicts with AGENTS.md, AGENTS.md wins.

## Claude-specific rules

### 2. Required reading before editing

Before editing any file, read these in order (see "Required Reading Order" in AGENTS.md):

1. `AGENTS.md`
2. `AGENT_CHANGELOG.md` (newest entries)
3. The related task in `/tasks`
4. The related spec in `/specs` (start with `vda5050-spec.md`)
5. The related ADR in `/adrs`
6. The sprint/backlog in `/planning` if the task is scheduled
7. The related test case in `/standards` (`vda5050_test_coverage.md` + `acceptance_criteria.yaml`) when the task touches validation, scenarios, or gating
8. The relevant `/test_controller`, `/robot_adapter`, `/simulation`, `/cloud` and test files

Do not start implementation from a vague prompt without this context.

### 3. Task index update (mandatory)

- **Every time a new task file is created** in `/tasks/`, update `tasks/README.md`
  in the same operation — add a row to the "Current Task List" table with:
  `| VDA-NNN | title (English) | Status | Sprint | Notes |`
- Never create a task file without updating the README. The README is the canonical
  index that agents and humans use to discover all tasks.

### 4. Changelog after every change (mandatory)

- After modifying any repository file, append **one** entry to `AGENT_CHANGELOG.md` —
  newest first, directly below the intro section. The log is **append-only**; never edit or
  delete another agent's entry.
- Identify the agent as **Claude**. The entry must state: date/time with timezone, agent
  name, the user request/objective, files created/modified/deleted, what changed and why,
  key decisions/assumptions, validation performed and its result, and any remaining work or
  blockers.
- Read-only analysis that changes no repository file does not require an entry.
