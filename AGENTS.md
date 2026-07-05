# AGENTS.md

## Repository Role

This repository is a shared workspace for:

- Humans
- Codex agents
- Claude Code agents (see `CLAUDE.md` for Claude-specific rules)
- GitHub MCP

All changes must be based on repository context, not memory or outside assumptions.

## Agent Collaboration Rules

These rules apply to every AI agent working in this repository.

CRITICAL: Before taking any action, reading files, writing code, or answering any user request:

1. You MUST read this file (`AGENTS.md`) completely at the very beginning of your execution. Do not skip reading this file under any circumstances.
2. Read the newest entries in `AGENT_CHANGELOG.md` completely.
3. Inspect the current working tree and existing diffs.
4. Read task-specific documentation, especially the relevant test case in `standards/vda5050_test_coverage.md` and the acceptance rules in `standards/acceptance_criteria.yaml` when editing test-bench behavior.
5. Treat existing uncommitted changes as user or previous-agent work. Do not overwrite, revert, or reformat unrelated changes.
6. In Phase 1 (UNDERSTAND), explicitly state that you have read `AGENTS.md` and `AGENT_CHANGELOG.md`, and summarize any critical constraints from them.

Windows sandbox note for Codex:

- If a required read-only command fails with `windows sandbox: orchestrator_helper_launch_failed`
  because `codex-windows-sandbox-setup.exe` is missing, do not skip the required read.
  Immediately rerun the same command with Codex escalation (`sandbox_permissions:
  "require_escalated"`) and a narrow command-prefix rule for that exact read command when
  appropriate.
- This fallback is intended only for read-only repository inspection commands such as
  `Get-Content -Encoding UTF8 AGENT_CHANGELOG.md -TotalCount 220`. It must not be used to
  bypass approval for writes, network access, destructive operations, or unrelated commands.

Required change log:

- `AGENT_CHANGELOG.md` must live in the same directory as `AGENTS.md`.
- After modifying repository files, append one entry to `AGENT_CHANGELOG.md`.
- The entry must state the date and time with timezone when known, the agent name or identifier, the user request or task objective, the files created/modified/deleted, what changed and why, important decisions and assumptions, validation performed and its result, and remaining work, known limitations, or blockers.
- `AGENT_CHANGELOG.md` is append-only. Add new entries directly below its introductory section, newest first.
- Never delete or rewrite another agent's entry. Add a correction entry if an older entry is inaccurate.
- Read-only analysis that changes no repository file does not require a log entry.

Required bug reporting:

- Every AI agent must inspect `/bug` while diagnosing, reviewing, testing, or implementing repository behavior.
- When an agent discovers a defect, regression, unsafe fallback, violated spec/ADR, failing test caused by product code, or reproducible incorrect behavior — including a robot/adapter under test producing non-conformant VDA 5050 messages — it must create or update a bug file before finishing the current task.
- Search existing `bug/BUG-*.md` files first. Update the existing report when the root symptom is already tracked; do not create duplicate bug files.
- For a new bug, allocate the next unused zero-padded ID in sequence and create `bug/BUG-NNN-short-name.md` from `bug/TEMPLATE.md`.
- Add every new bug to the index table in `bug/README.md`.
- Use `Confirmed` when the issue is reproducible or supported by direct code/log/telemetry evidence. Use `Needs Information` when the defect is credible but reproduction data is incomplete.
- A bug report must include actual versus expected behavior, evidence, impact, related context, and validation status. Never invent reproduction evidence.
- Discovery and fixing are separate actions. Do not silently fix a discovered bug without recording it; link the bug to the task or PR that implements the fix.
- Do not create bug files for feature requests, refactoring ideas, expected behavior defined by the spec, external service outages with no product defect, or unverified speculation.
- If repository files are changed to report a bug, include that change in the required `AGENT_CHANGELOG.md` entry.

Required task index update:

- Every time a new task file is created in `/tasks/`, add its row to the "Current Task List"
  table in `tasks/README.md` in the same operation: `| VDA-NNN | title (English) | Status |
  Sprint | Notes |`.
- Never create a task file without updating `tasks/README.md` in that same operation.
  `tasks/README.md` is the canonical index agents and humans use to discover all tasks — a task
  file that isn't indexed there does not count as tracked.
- Whenever a task's status changes (`Todo` → `In Progress` → `Review` → `Done`), update the
  status in the task file, its row in `tasks/README.md`, and its row in the owning
  `planning/sprints/sprint-N.md` together, in the same operation.

## Product

**VDA 5050 AMR Acceptance Test Bench** — a pre-deployment acceptance system for AMR (Autonomous
Mobile Robot) fleet integration. It sends standard VDA 5050 orders to a ROS 2/Gazebo AMR, validates
its order/state/connection/factsheet messages against the standard, runs factory-like mission
scenarios, collects telemetry on Google Cloud, and produces a PASS/FAIL acceptance report — with a
rollback recommendation when a new robot software version fails — before the robot is allowed to
join the production fleet.

## Sources of Truth

- `/specs`: product, domain, roles, features, message/API contracts
  - `vda5050-spec.md`: **full specification of the test bench (primary source of truth)**
  - `vda5050-protocol-reference.md`: working reference for the VDA 5050 message types this repo
    validates against (non-normative — see the official VDA 5050 standard for the normative text)
  - `schemas/vda5050-<version>/`: vendored official VDA 5050 JSON Schema files — the normative
    source for message validation
- `/standards`: the executable acceptance bar
  - `vda5050_test_coverage.md`: the T01–T09 test catalog (what is tested and why)
  - `acceptance_criteria.yaml`: machine-readable pass/fail rules the gate evaluator applies
- `/adrs`: architecture and technical decisions
- `/planning`: backlog, sprint plans, priorities
- `/tasks`: work items that can be assigned to an agent
- `/bug`: reproducible defects, regressions, safety issues, and their resolution evidence
- `/docs`: supporting documents, runbooks, diagrams
- `/reports`: generated and sample acceptance reports (see `reports/sample_acceptance_report.md`)
- `/test_controller`, `/cloud`: plain Python application source code
- `/ros2_ws/src/robot_adapter`, `/ros2_ws/src/simulation`: ROS 2 application source code (see ADR-0010)

## Workflow Overview

The lifecycle flows: **Backlog → Sprint → Task → Implementation → Close**

Each layer has its own state machine. Changes must propagate top-down (backlog → sprint → task) or bottom-up (task done → update sprint → update backlog).

---

### 1. Backlog Workflow (`/planning/backlog.md`)

States: `New` → `Refined` → `Sprint Ready` → `In Sprint` → `Done`

| Transition | When | Who |
|---|---|---|
| `New` | New capability/test requirement identified, add row with ID (PB-XXX) | Test Bench Owner / any |
| `Refined` | Acceptance criteria and scope are clear | Test Bench Owner |
| `Sprint Ready` | Item is estimated and ready for sprint selection | Test Bench Owner |
| `In Sprint` | Item selected into a sprint during sprint planning | Test Bench Owner |
| `Done` | All linked tasks merged, capability delivered | Test Bench Owner |

Rule: Update priority in backlog before changing sprint. Backlog is the product-level source of truth.

---

### 2. Sprint Workflow (`/planning/sprints/sprint-N.md`)

States: `Planned` → `Active` → `Review` → `Closed`

| Step | Action |
|---|---|
| Sprint start | Create `sprint-N.md`, list selected backlog items as tasks, set all to `Todo` |
| Task picked | Update task row to `In Progress` |
| PR created | Update task row to `Review` |
| Task merged | Update task row to `Done` |
| Sprint end | All tasks `Done` → `Closed`. Incomplete tasks move to next sprint or back to backlog. |

Rule: Sprint file is the execution plan. Update it whenever a task changes state so the team sees live status.

---

### 3. Task Workflow (`/tasks/TASK-ID-name.md`)

States: `Todo` → `In Progress` → `Review` → `Done`

| When | Action |
|---|---|
| Sprint planning | Create task file from `TEMPLATE.md`. ID format: `VDA-NNN` (e.g. `VDA-001`). Link to backlog item ID. |
| Ready to implement | Agent picks task, assigns self, sets status to `In Progress` |
| Implementation done | Open PR, update task to `Review` in both task file and sprint file |
| PR merged | Update task to `Done` |

Task file must always contain: Goal, Background, Related context (specs + ADRs), Scope, Acceptance Criteria, Definition of Done.

**Duplicate ID from parallel branches**: if two branches independently create a task (or bug)
file with the same ID and this surfaces as a merge conflict, do not renumber either one. Keep
the original `VDA-NNN` / `BUG-NNN` ID for both and append a `(branch-name)` suffix to tell them
apart — in the task/bug index table, in the file's title line (`# Task: VDA-NNN (branch-name) -
...`), and in the tasks/README.md "Current Task List" row. Example: `VDA-005 (huytrao)` and
`VDA-005 (vibecode)`.

---

### 4. Implementation Workflow (per task)

Follow this sequence when executing a task:

1. Pull the latest `main`
2. Pick one task from the sprint (status must be `Todo` or assigned to you)
3. Create a feature branch: `feature/<task-id>-short-name`
4. Read required context in order (see Required Reading Order below)
5. Implement in small, reviewable steps
6. Run local validation (tests, lint, typecheck, and — where the change touches message
   validation or scenarios — a dry run against `standards/acceptance_criteria.yaml`)
7. Open a PR, update task to `Review`
8. After merge, update task to `Done`
9. Repeat until the sprint is complete

---

### 5. State Transition Summary

```
Backlog:  New → Refined → Sprint Ready → In Sprint → Done
                                            ↓
Sprint:   Planned → Active → Review → Closed
              ↓
Task:     Todo → In Progress → Review → Done
              ↓
Branch:   feature/<task-id> → PR → merge → main
```

- Top-down: backlog state drives sprint selection, sprint drives task creation
- Bottom-up: task completion updates sprint, sprint completion updates backlog
- Skip levels only with explicit Test Bench Owner approval (e.g. task done directly in backlog without sprint)

## Required Reading Order

Before doing any task, you MUST read the following files in order:

1. `AGENTS.md` (You MUST read this file completely at the very beginning of your execution. Never skip it.)
2. `AGENT_CHANGELOG.md` (read the newest entries completely)
3. The related task file in `/tasks`
4. The related spec in `/specs` (start with `vda5050-spec.md`)
5. The related ADR in `/adrs`
6. The sprint plan/backlog in `/planning` if the task has been scheduled
7. The relevant test definitions in `/standards` when the task touches validation, scenarios, or gating
8. The relevant source and test files in `/test_controller`, `/cloud`, and `/ros2_ws/src/{robot_adapter,simulation}`
9. The GitFlow guide in `/docs/gitflow.md` when branch or release behavior is involved

Do not start implementation from a vague prompt without the required context.

## Documentation Structure

### `/specs`

This folder is the source of truth for product and test-bench behavior.

Preferred file layers:

- `product-vision.md`
- `domains.md`
- `user-roles.md`
- `features.md`
- `api-contracts.md`

The active delivery documents are:

- `vda5050-spec.md` — **full specification of the test bench (primary source of truth)**
- `vda5050-protocol-reference.md` — working reference for the VDA 5050 message types in scope
- `schemas/vda5050-3.0.0/` — vendored official JSON Schema files (normative for validators)

When content changes, update the correct layer first, then update any references.

### `/standards`

The executable acceptance bar, separate from narrative specs because it is consumed by code
(the gate evaluator) as well as by humans.

- `vda5050_test_coverage.md` — the T01–T09 test catalog: objective, steps, pass criteria for each
- `acceptance_criteria.yaml` — machine-readable rule IDs (e.g. `VDA-STA-001`, `OPS-003`,
  `SAF-001`) with thresholds, consumed by `cloud/gate_evaluator`

Do not let `vda5050_test_coverage.md` and `acceptance_criteria.yaml` drift apart: every rule ID
in the YAML must trace to a test case in the coverage doc, and vice versa.

### `/adrs`

Record architecture decisions with long-term impact here.

Do not change architecture in code without reflecting it in an ADR.

Current ADRs:
- ADR-0001: Architecture Style (component pipeline over MQTT/VDA 5050)
- ADR-0002: Tech Stack (Python, ROS 2, Gazebo, MQTT, Google Cloud)
- ADR-0003: Testing & Acceptance Strategy (conformance tests + scenario tests + gate evaluator)
- ADR-0004: GitFlow and Branching Strategy
- ADR-0005: Telemetry Pipeline (cloud ingestion)
- ADR-0006: Acceptance Report Format
- ADR-0007: Coding Conventions (naming, structure, rules)
- ADR-0008: Software Version Deployment & Release Ledger
- ADR-0009: Reference Robot Platform (TurtleBot3 Waffle)
- ADR-0010: Repository & Workspace Layout (ros2_ws/ vs. plain Python packages)
- ADR-0011: Local Development Environment (Docker Compose)

### `/planning`

Contains backlog and sprint planning.

When a task is selected into a sprint, record the sprint, priority, and scope.

### `/tasks`

Each task should be specific enough for an agent to execute in steps.

A task should include:

- Goal
- Background
- Related specs
- Related ADRs
- Scope
- Acceptance criteria
- Definition of Done

### `/bug`

Agents must follow the automatic bug-discovery protocol in `bug/README.md`.

- Create `BUG-NNN-short-name.md` from `bug/TEMPLATE.md`.
- Use the next unused numeric ID.
- Search for duplicates before creating a new report.
- Link confirmed bugs to the task or PR that will resolve them.
- Do not mark a bug `Resolved` without validation evidence.

### `/docs`

Use this folder for supporting materials only.

- `gitflow.md` — Branch and commit conventions
- `coding-rules.md` — **Coding conventions quick reference**
- `local-dev-setup.md` — how to stand up the bench locally (Docker Compose, colcon, pip)

Do not place product specs or canonical message contracts here.

### `/reports`

- `sample_acceptance_report.md` — reference example of the PASS/FAIL acceptance report format
  produced by `cloud/report_generator`. Generated reports for real runs follow the same
  structure (see ADR-0006).

## Documentation Language

- New technical documentation, implementation notes, tasks, bug reports and operational guides should
  be written in English by default.
- Vietnamese may be used when quoting existing user-facing labels or original stakeholder requests,
  but the surrounding documentation should remain English.
- When updating an existing Vietnamese source-of-truth document, preserve its established language
  unless the user explicitly requests a language migration.

## Source Code Structure

```
/test_controller           ← plain Python package (pyproject.toml)
  /order_sender       ← publishes VDA 5050 Order/InstantActions messages over MQTT
  /scenario_runner     ← orchestrates T01–T09 scenarios, drives order_sender, watches state/connection
/cloud                      ← plain Python package (pyproject.toml)
  /telemetry_ingestor  ← streams MQTT + ROS 2 telemetry into Google Cloud during a run
  /report_generator    ← builds the VDA 5050 conformance + mission acceptance report
  /gate_evaluator      ← applies standards/acceptance_criteria.yaml, emits PASS/FAIL + rollback advice
/ros2_ws/src                ← colcon workspace (see ADR-0010)
  /robot_adapter
    /vda5050_to_ros2  ← translates incoming VDA 5050 orders/actions into ROS 2 Nav2 goals
    /ros2_to_vda5050  ← translates ROS 2 robot state into VDA 5050 State/Connection/Factsheet
  /simulation
    /gazebo_warehouse ← the AMR simulation world (waypoints A/B/C, obstacles, TurtleBot3 Waffle)
    /scenarios        ← scenario definitions used by scenario_runner
/reports
  sample_acceptance_report.md
/docker-compose.yml         ← local dev entry point (see ADR-0011)
```

## Coding Rules

All code must follow [ADR-0007: Coding Conventions](./adrs/ADR-0007-coding-conventions.md).
Quick reference: [docs/coding-rules.md](./docs/coding-rules.md).

Key rules:

- **Naming**: snake_case (functions, variables, modules, MQTT topic segments), PascalCase (classes), SCREAMING_SNAKE (constants, env vars)
- **Python**: type hints required, no bare `except`, no mutable default arguments, docstrings (Google style) on public functions/classes
- **ROS 2**: one responsibility per node, parameters via ROS 2 parameter files, no hardcoded topic names (import from a shared constants module)
- **Config**: scenario definitions and acceptance criteria live in YAML, validated against a schema before use
- **Files**: components live under `/test_controller`, `/cloud`, and `/ros2_ws/src/{robot_adapter,simulation}`; each subpackage has its own tests directory mirroring its source layout
- **Imports**: standard library → third-party → ROS 2 / MQTT client → internal modules (separated by blank line)
- **Comments**: English, `# TODO: VDA-XXX` for tracked follow-ups
- **Tests**: mirror source structure, `pytest`, behavior-focused, one assertion focus per test
- **Errors**: no silent catch, clear exception messages, `None`/explicit sentinel return only for expected/documented failure modes

## Working Rules

- Prefer small, safe, reviewable changes
- Do not introduce new technology without an ADR
- Do not change message/API contracts silently
- Update related documentation when behavior changes
- Keep diffs small, clear, and reversible
- Create feature branches for task work and keep `main` stable
- Use `hotfix/*` only for urgent fixes
- Use `release/*` only when release stabilization is needed
- Land changes through PRs rather than direct commits to `main`
- **Follow coding conventions in ADR-0007** — all code must be consistent

## Git Workflow

### Branch

```txt
feature/<task-id>-short-name
```

### Commit

```txt
<task-id>: <short description>
```

Examples:

```txt
VDA-001: implement order_sender MQTT publisher
VDA-005: add gate evaluator rollback recommendation
```

## Definition of Done

A task is only complete when:

- The implementation matches the spec
- Related ADRs are respected
- **Coding conventions (ADR-0007) are followed**
- Tests pass
- Required docs/contracts are updated
- The PR has been reviewed and merged
- The issue has been closed
