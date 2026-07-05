# AGENT_CHANGELOG.md

This log is append-only. Add new entries directly below this intro section, newest first. Never
edit or delete another agent's entry — add a correction entry instead. See `AGENTS.md` for the
full logging protocol.

---

## 2026-07-05 19:36 +07:00 - Claude

**Objective**: Implement VDA-004 — T01 (`order_schema_validity`) conformance check in
`test_controller/scenario_runner` (branch `feature/VDA-004-t01-order-schema-validity`, worktree
`vda-004-t01-conformance`): `validate_order_schema` / `validate_state_message` per
`specs/api-contracts.md`, plus an entry point that runs T01 in isolation (rule `VDA-ORD-001`).
User instructed: no commits (they will review and commit), and no touching VDA-001/002/003/005/006
files.

**Files created**:
- `tasks/VDA-004-t01-order-schema-validity.md` (from `tasks/TEMPLATE.md`)
- `test_controller/scenario_runner/constants.py` — topic segments + `build_topic()` (state topic)
- `test_controller/scenario_runner/schema_loader.py` — tolerant loader for the vendored schemas
  (string-aware trailing-comma stripper for the documented upstream defect in
  `order.schema.json`; strict parse attempted first; schemas not hand-edited)
- `test_controller/scenario_runner/validators.py` — `ValidationResult`,
  `validate_order_schema`, `validate_state_message` (validate against
  `specs/schemas/vda5050-3.0.0/`, all violations collected)
- `test_controller/scenario_runner/state_listener.py` — `MqttStateListener` (paho callback API
  v2, injectable client, queues decoded State payloads, `wait_for_state(timeout)`)
- `test_controller/scenario_runner/t01_order_schema_validity.py` — `run_t01()` scoring the T01
  pass criteria (outgoing Order schema-valid → send via `send_order(order) -> orderId` → next
  State schema-valid, `orderId` matches, `errors` empty), `build_t01_order()`, injected
  `OrderSenderLike`/`StateSourceLike` protocols, CLI
  (`python -m scenario_runner.t01_order_schema_validity`) incl. an adapter mapping the
  api-contracts `send_order(order)` shape onto VDA-001's nodes/edges signature
- `test_controller/scenario_runner/tests/{__init__.py,conftest.py,test_constants.py,
  test_schema_loader.py,test_validators.py,test_state_listener.py,
  test_t01_order_schema_validity.py}`

**Files modified**:
- `tasks/README.md` — added VDA-004 row (same operation as task file creation), status `Review`
- `planning/sprints/sprint-1.md` — sprint `Planned` → `Active`; VDA-004 row `Todo` →
  `In Progress` → `Review`
- `planning/backlog.md` — PB-004 `Sprint Ready` → `In Sprint`
- `test_controller/scenario_runner/__init__.py` — package docstring + exports (validators,
  state listener; T01 module deliberately not re-exported to avoid the `python -m`
  double-import RuntimeWarning)

**Key decisions/assumptions**:
- T01 runner depends on injected protocols, not on VDA-001's code: the `order_sender`
  implementation lives on the unmerged `feature/VDA-001-order-sender-mqtt-publisher` branch and
  is not present in this checkout. The CLI lazily imports `order_sender.OrderSender` and exits
  with code 2 and an explicit message when unavailable — no pretended end-to-end run.
- `send_order(order) -> orderId` follows `specs/api-contracts.md` literally; a thin adapter in
  the CLI bridges to VDA-001's `send_order(nodes, edges, order_id, order_update_id)` signature.
- An Order that fails schema validation is NOT sent (test asserts this) — T01 must not put a
  non-conformant message on the wire.
- `scenario_runner/schema_loader.py` and `constants.py` re-implement logic VDA-001 added on its
  own branch; unification into one shared module after both branches merge is recorded as a
  follow-up in the task file (Known limitations).
- State `errors` non-empty is treated as "order not accepted cleanly" → FAIL, per T01's
  "no rejection/error" criterion.

**Validation performed**: `python -m pytest scenario_runner/tests -q` from `test_controller/` —
34 passed (validators tested against the real vendored order/state schemas; the mocked State
fixture is itself asserted schema-valid so it cannot drift). CLI smoke test: exits 2 with a clear
message in this checkout (order_sender absent), no warnings. Nothing committed, per instruction.

**Remaining work / blockers**: No real end-to-end T01 run — requires VDA-001 (order_sender) and
VDA-002 (`ros2_to_vda5050` State publisher) merged plus a live broker; unit tests use a mocked
State message (limitation recorded in the task file). `validate_connection_recovery` /
`validate_factsheet` (T03/T04) and full-suite orchestration are separate tasks. Post-merge
follow-up: unify duplicated schema-loader/constants modules between order_sender and
scenario_runner. No new `/bug` entry: no product defect found (the order-schema trailing-comma
issue is the already-documented upstream artifact).

## 2026-07-05 17:16:34 +07:00 - Codex

**Objective**: User asked for a complete visual `slide.html` presentation explaining the project
idea clearly and directly.

**Files created**:
- `slide.html`

**What changed and why**:
- Added a standalone, dependency-free HTML slide deck for the VDA 5050 AMR Acceptance Test Bench.
- The deck presents the project as a VinRobotics-style AMR pre-deployment acceptance system while
  accurately reflecting the repo decisions already recorded in ADRs: VDA 5050 3.0.0, vendored
  schemas, TurtleBot3 Waffle reference platform, ROS 2/Gazebo/Nav2, MQTT, Google Cloud telemetry,
  PASS/FAIL gate evaluation, and rollback validation.
- Included visual sections for the warehouse route, architecture, candidate-to-release pipeline,
  MQTT/VDA message contract, T01-T09 test catalog, reference-platform tradeoff, report/dashboard
  output, roadmap, and final interview positioning.
- Built the file as a single openable HTML artifact with keyboard navigation, previous/next
  controls, progress bar, responsive layout, and print-friendly slide pages.

**Important decisions/assumptions**:
- Kept the presentation in English to match the repository's default documentation language and
  portfolio-readiness goal.
- Did not add external CSS/JS/image dependencies so the file can be opened directly from the
  filesystem without a dev server.

**Validation performed**:
- Confirmed `slide.html` contains 10 slide sections.
- Confirmed the file contains only ASCII characters.
- Spot-checked for key project terms including TurtleBot3, VinRobotics, `vda5050/v3`, PASS, FAIL,
  and rollback.
- No automated application tests were run; this was a standalone documentation/presentation
  artifact.

**Remaining work / blockers**:
- Visual QA in a browser was not run in this turn; the deck is designed to open directly at
  `slide.html`.

## 2026-07-05 (local time, timezone unspecified) — Claude (session 3)

**Objective**: User asked if there was anything else to "grill" before starting implementation
tasks. Checked specifically for gaps that would block Day 1 of `VDA-001`–`VDA-004`
(`planning/sprints/sprint-1.md`), not just narrative gaps. Found a real one: nothing specified how
a mixed ROS 2 + plain-Python monorepo is laid out or run locally — `robot_adapter`/`simulation`
needed a colcon workspace and `test_controller`/`cloud` needed Python packaging, and none existed.
Asked the user via AskUserQuestion: workspace layout (`ros2_ws/src/` vs. one big colcon workspace)
and local dev environment (Docker Compose vs. native ROS 2 install assumed). User chose `ros2_ws/`
subfolder + Docker Compose (both recommended options).

**Files created**:
- `adrs/ADR-0010-repository-workspace-layout.md`, `adrs/ADR-0011-local-development-environment.md`
- `ros2_ws/src/robot_adapter/{package.xml,setup.py,setup.cfg}`,
  `ros2_ws/src/robot_adapter/resource/robot_adapter` (ament resource marker),
  `ros2_ws/src/robot_adapter/{vda5050_to_ros2,ros2_to_vda5050}/__init__.py`
- `ros2_ws/src/simulation/{package.xml,setup.py,setup.cfg}`,
  `ros2_ws/src/simulation/resource/simulation`
- `test_controller/pyproject.toml`, `test_controller/{order_sender,scenario_runner}/__init__.py`
- `cloud/pyproject.toml`, `cloud/{telemetry_ingestor,report_generator,gate_evaluator}/__init__.py`
- `docker-compose.yml` (Mosquitto service only, for now), `docker/mosquitto/mosquitto.conf`
- `docs/local-dev-setup.md`

**Files modified**:
- Moved `robot_adapter/` and `simulation/` to `ros2_ws/src/robot_adapter/` and
  `ros2_ws/src/simulation/` (plain `mv`, nothing was committed yet); fixed the now-one-level-deeper
  relative links in their component READMEs
- `AGENTS.md` — ADR index (+ADR-0010, +ADR-0011), docs index (+local-dev-setup.md), Source Code
  Structure tree, and every "Files"/"Required Reading Order" mention of `/robot_adapter`,
  `/simulation` updated to the `ros2_ws/src/...` paths
- `README.md` — repository layout tree updated to match, added a pointer to
  `docs/local-dev-setup.md`
- `planning/backlog.md` — added `PB-010` (spawn/configure Waffle, now also owns the Gazebo-in-Docker
  GPU/rendering problem flagged by ADR-0011)
- Mechanical path-prefix fixes (`robot_adapter/...` → `ros2_ws/src/robot_adapter/...`, same for
  `simulation/...`) across `specs/domains.md`, `specs/features.md`, `specs/user-roles.md`,
  `specs/vda5050-protocol-reference.md`, `specs/vda5050-spec.md`, `adrs/ADR-0002`, `ADR-0003`,
  `ADR-0007`, `ADR-0009`, `test_controller/scenario_runner/README.md`. A few prose-only mentions of
  "`robot_adapter`"/"`simulation`" as component names (not paths) were left as shorthand in
  `ADR-0001`, `ADR-0002`, `ADR-0007`, `ADR-0008`, `ADR-0010` — those read fine as informal component
  references once ADR-0010 states the canonical path once.

**Key decisions/assumptions**:
- `robot_adapter` is one ROS 2 `ament_python` package containing both `vda5050_to_ros2` and
  `ros2_to_vda5050` as internal Python packages (not two separate ROS 2 packages), since they're
  always deployed together as one versioned image per ADR-0008. `simulation` is a second
  `ament_python` package for the same reason (world/launch/scenario assets, no ROS 2 node logic of
  its own yet).
- `test_controller` and `cloud` each get one `pyproject.toml` grouping their subpackages, not four
  separately-versioned packages — matches ADR-0010's stated rationale.
- Dependency choices in the new `pyproject.toml`/`package.xml` files (paho-mqtt, pyyaml,
  jsonschema, jinja2, google-cloud-pubsub/bigquery, nav2_msgs/rclpy) are reasonable defaults implied
  by earlier ADRs (0002, 0005, 0006), not new decisions requiring separate sign-off — flagged here
  in case a future agent wants to revisit them.
- `docker-compose.yml` intentionally only defines the Mosquitto service for now — matches ADR-0011's
  "add services incrementally" decision; did not stub out placeholder services for components that
  don't exist yet.
- Used the user's own email (`traohuy098@gmail.com`, from session context) as the maintainer contact
  in `package.xml`/`setup.py`, since this is their own project.

**Validation performed**: `package.xml` files parsed with `xml.etree.ElementTree`; `pyproject.toml`
files parsed with `tomllib`; `setup.py` files parsed with `ast.parse` (syntax only, not executed —
no ROS 2/colcon environment available in this session); `docker compose config` resolved
`docker-compose.yml` cleanly. Grepped for any remaining unfixed `../../` relative links inside the
moved `ros2_ws/src/**/README.md` files — none found. No `colcon build` or `pip install` was actually
run (no ROS 2/Python toolchain available in this session) — that remains to be verified once
implementation starts.

**Remaining work / blockers**: No node/business logic exists yet in any package — this session only
adds buildable scaffolding (package manifests, `__init__.py`, compose file) so `VDA-001`–`VDA-004`
have a place to put code. Gazebo-in-Docker GPU/rendering is an explicitly open problem (tracked
under `PB-010`). CI (colcon + pip build steps, per ADR-0010 consequences) does not exist yet.

## 2026-07-05 (local time, timezone unspecified) — Claude (session 2)

**Objective**: User said they still didn't understand what robot model the project would actually
use. Grepped the repo and confirmed this was a genuine, previously undecided gap: `AMR-SIM-001`
(used in `specs/domains.md` and `reports/sample_acceptance_report.md`) was only ever a fleet
identifier placeholder, never a robot platform choice — nothing pinned down a URDF, kinematic type,
or Nav2 target for `simulation/gazebo_warehouse` / `robot_adapter`. Asked the user via
AskUserQuestion among TurtleBot3 Waffle, a MiR-like warehouse AMR, or a custom URDF; user chose
TurtleBot3 Waffle (the recommended, lowest-effort option).

**Files created**: `adrs/ADR-0009-reference-robot-platform.md`

**Files modified**:
- `AGENTS.md` — added ADR-0009 to the ADR index
- `simulation/gazebo_warehouse/README.md`, `robot_adapter/vda5050_to_ros2/README.md`,
  `robot_adapter/ros2_to_vda5050/README.md` — named the concrete platform (TurtleBot3 Waffle),
  its ROS 2 topics (`/odom`, `/scan`, `/battery_state`, `/cmd_vel`), and the `NavigateToPose`
  goal-dispatch mapping
- `specs/domains.md`, `reports/sample_acceptance_report.md` — clarified that `AMR-SIM-001` is this
  bench's fleet identifier for a TurtleBot3 Waffle, not a platform name itself
- `planning/backlog.md` — added `PB-010` (spawn/configure the Waffle in Gazebo, P0, blocks
  PB-002/PB-003) and a Done row `PB-011` for the platform decision itself

**Key decisions/assumptions**:
- Recorded as an ADR (not just a README edit) because it's a real architectural tradeoff with
  rejected alternatives (a MiR-like model, a custom URDF) that a future agent could otherwise
  silently second-guess.
- Explicitly flagged in ADR-0009 that TurtleBot3 Waffle is a research robot, not a load-bearing
  industrial AMR — so generated Factsheet `loadSpecification`/payload fields will be representative
  placeholders, not a real vendor spec. This must stay visible in generated reports/factsheets so
  the demo doesn't misrepresent itself as testing a real payload-rated AMR.
- Also flagged that `vda5050_to_ros2`'s node→`NavigateToPose` mapping is an approximation of "follow
  this order," since Nav2 replans its own path between dispatched goals rather than literally
  tracing a VDA 5050 edge.

**Validation performed**: Repo-wide grep for `TurtleBot|MiR|robot model|AMR-SIM|kinematic|Nav2`
confirmed no other document made a conflicting or competing platform claim before this change.

**Remaining work / blockers**: `PB-010` (actually spawning and configuring the Waffle with Nav2/AMCL
in `gazebo_warehouse`) is still unimplemented — this change only pins the decision in specs/ADRs,
no simulation code exists yet.

## 2026-07-05 (local time, timezone unspecified) — Claude

**Objective**: User asked to read the spec and be "grilled" on parts needing supplementation. Read
through the full current spec set (including Codex's prior VDA 5050 v2→3.0.0 correction pass) and
identified four architecture-shaping gaps that were genuine open decisions rather than things to
just fix silently: (1) whether to vendor the official VDA 5050 3.0.0 JSON schemas now vs. defer,
(2) whether MQTT security (TLS/auth) is in scope for MVP, (3) real Google Cloud vs. a local
emulator for the telemetry pipeline, (4) how software-version swapping actually happens for
T08/T09. Asked the user via AskUserQuestion; got answers: vendor schemas now, defer MQTT security,
keep real GCP only (user's explicit choice, against my own recommendation of a local-first
default — noting this since it's a deliberate, non-obvious call), and use container image tags for
version swap.

**Files created**:
- `specs/schemas/vda5050-3.0.0/*.schema.json` (8 files: connection, factsheet, instantActions,
  order, responses, state, visualization, zoneSet) — vendored verbatim from
  `github.com/VDA5050/VDA5050` tag `3.0.0`, MIT-licensed
- `specs/schemas/vda5050-3.0.0/LICENSE.txt`, `specs/schemas/vda5050-3.0.0/README.md`
- `adrs/ADR-0008-software-version-deployment.md` (Docker image tag = SoftwareVersion; persisted
  release ledger in BigQuery for rollback-target lookup)

**Files modified**:
- `specs/vda5050-protocol-reference.md`, `specs/vda5050-spec.md` — point to vendored schemas as
  the normative validation source; link ADR-0008 for rollback mechanics
- `adrs/ADR-0003-testing-acceptance-strategy.md` — conformance tier now cites the vendored schema
  path instead of implying hand-written field lists
- `adrs/ADR-0002-tech-stack.md`, `specs/product-vision.md` — recorded MQTT security (TLS/auth) as
  an explicit MVP scope cut, not an oversight, with a backlog pointer
- `AGENTS.md` — added `schemas/vda5050-<version>/` to the specs documentation structure and
  ADR-0008 to the ADR index
- `cloud/gate_evaluator/README.md`, `cloud/report_generator/README.md` — reference the release
  ledger from ADR-0008
- `planning/backlog.md` — added PB-008 (robot_adapter container build + release ledger, P0),
  PB-009 (secured MQTT transport, P2, deferred), and a Done row for schema vendoring (PB-000)

**Key decisions/assumptions**:
- Vendored schema files are kept byte-for-byte as published, including a discovered upstream
  defect: `order.schema.json`, `factsheet.schema.json`, and `visualization.schema.json` contain
  trailing commas that make them invalid strict JSON (confirmed by parse failure, then confirmed
  trailing-comma-stripping is sufficient to make each parse cleanly). Documented in
  `specs/schemas/vda5050-3.0.0/README.md` rather than silently hand-fixed, since hand-fixing would
  mean forking the normative source with no diff trail against upstream. Not filed as a `/bug`
  entry — it's an upstream artifact, not a defect in this repo's own product code, and no bench
  code exists yet to be "caused" by it, but it is flagged prominently since it will affect the
  first person who writes a schema-loading validator.
- Real GCP (no local emulator fallback) was the user's explicit choice against my recommendation;
  recorded here so a future agent doesn't "fix" this by reintroducing an emulator path.
- No new `/bug` entries; no code exists yet to validate against, so no test/build was run — this
  was a documentation and vendored-artifact change only.

**Validation performed**: Verified all downloaded schema files via `curl` against the exact `3.0.0`
tag (not `main`/latest) so the vendored version matches what the specs claim. Verified JSON
validity per file with `python3 -m json` (utf-8), isolated the 3 failures to trailing commas only
by re-parsing after stripping them, and confirmed the other 5 files parse cleanly as-is. Confirmed
`LICENSE.txt` at that tag is MIT, permitting vendoring.

**Remaining work / blockers**: `robot_adapter` container build/publish tooling (PB-008) and the
release-ledger BigQuery schema (ADR-0008) still need to be implemented before T08/T09 can actually
run. Secured MQTT (PB-009) remains deliberately unimplemented until prioritized.

## 2026-07-05 13:48:56 +07:00 — Codex

**Objective**: The user asked to correct the repository specification after a web-backed review
found that the docs mixed VDA 5050 v2 assumptions with the current VDA 5050 3.0.0 publication.

**Files modified**:
- `README.md`, `problem_statement.md`
- `specs/README.md`, `specs/vda5050-spec.md`, `specs/vda5050-protocol-reference.md`,
  `specs/api-contracts.md`, `specs/product-vision.md`, `specs/domains.md`,
  `specs/features.md`, `specs/user-roles.md`
- `standards/vda5050_test_coverage.md`, `standards/acceptance_criteria.yaml`
- `reports/sample_acceptance_report.md`
- `adrs/ADR-0001-architecture-style.md`, `adrs/ADR-0003-testing-acceptance-strategy.md`
- `robot_adapter/vda5050_to_ros2/README.md`, `robot_adapter/ros2_to_vda5050/README.md`
- `test_controller/order_sender/README.md`

**What changed and why**:
- Set the target protocol version to VDA 5050 3.0.0 in the primary specification and visible
  overview docs.
- Updated MQTT topic examples from `uagv/v2/...` to `vda5050/v3/...` and reserved the v3 optional
  `zoneSet` and `responses` topics.
- Replaced v2 field/enum assumptions (`batteryState`, `agvPosition`, `CONNECTIONBROKEN`) with v3
  terminology (`powerSupply`, `mobileRobotPosition`, `CONNECTION_BROKEN`) and added required v3
  State fields such as `instantActionStates`, `operatingMode`, and `safetyState`.
- Made T04 factsheet validation deterministic by requiring subscription to the retained Factsheet
  topic before timeout.
- Fixed T08 gate logic so it runs T01–T07 and does not recursively depend on T09 rollback
  validation.
- Reframed safety/certification wording as release-gate and operational-acceptance wording because
  VDA 5050 is a communication interface, not a functional-safety standard.

**Important decisions/assumptions**:
- Chose VDA 5050 3.0.0 as the target because it is the current official release reviewed during
  this task.
- No bug file was created because this was a documentation alignment change before implementation
  exists, not a reproducible product/runtime defect.

**Validation performed**:
- Re-ran repository text audit for stale v2 terms: `batteryState`, `agvPosition`,
  `CONNECTIONBROKEN`, `uagv/v2`, `VDA 5050-aligned`, `safely and correctly`, `certified for the
  fleet`, and the old `T01–T07 + T09` gate wording. No stale matches remained outside this
  changelog entry.
- No automated tests were run; this was a documentation-only change and the repository has no
  implementation tests yet.

**Remaining work / blockers**:
- Future implementation tasks must validate payloads against the official VDA 5050 3.0.0 schemas
  rather than hand-written field lists.

## 2026-07-05 (local time, timezone unspecified) — Claude

**Objective**: The repository (no commits yet) contained `AGENTS.md`, `CLAUDE.md`, and `specs/*`
copied verbatim from an unrelated prior project ("PHWM" — a Vinhomes apartment handover/warranty
system). The user asked to rewrite these into documentation appropriate for this repo's actual
project, the VDA 5050 AMR Acceptance Test Bench, so they could read through it and provide
feedback. Confirmed with the user to (1) keep the full backlog→sprint→task→ADR→bug process
machinery, retargeted with `VDA-NNN` task IDs, and (2) create the component folder skeleton in
addition to docs. Mid-task, the user added a requirement that results must be visualizable for a
non-technical audience (e.g. a recruiter reviewing this as a portfolio piece).

**Files created**:
- `README.md`, `problem_statement.md`
- `specs/vda5050-spec.md`, `specs/vda5050-protocol-reference.md`
- `standards/vda5050_test_coverage.md`, `standards/acceptance_criteria.yaml`
- `reports/sample_acceptance_report.md`
- `adrs/ADR-0001` through `ADR-0007` (architecture style, tech stack, testing/acceptance strategy,
  gitflow, telemetry pipeline, report format, coding conventions)
- `planning/backlog.md`, `planning/sprints/sprint-1.md`
- `tasks/TEMPLATE.md`, `tasks/README.md`
- `bug/TEMPLATE.md`, `bug/README.md`
- `docs/gitflow.md`, `docs/coding-rules.md`
- Component skeleton READMEs: `test_controller/order_sender/README.md`,
  `test_controller/scenario_runner/README.md`, `robot_adapter/vda5050_to_ros2/README.md`,
  `robot_adapter/ros2_to_vda5050/README.md`, `simulation/gazebo_warehouse/README.md`,
  `simulation/scenarios/README.md`, `cloud/telemetry_ingestor/README.md`,
  `cloud/report_generator/README.md`, `cloud/gate_evaluator/README.md`
- This file (`AGENT_CHANGELOG.md`), per the mandatory-logging requirement in `AGENTS.md`/`CLAUDE.md`

**Files modified**: `AGENTS.md`, `CLAUDE.md` (full rewrite, same section structure, content
retargeted to this project); `specs/README.md`, `specs/product-vision.md`, `specs/domains.md`,
`specs/user-roles.md`, `specs/features.md`, `specs/api-contracts.md` (retargeted from PHWM content)

**Files deleted**: `specs/phwm-spec.md`, `specs/phwm-rfp.md`, `specs/phwm-report-upgrade-spec.md`
(PHWM-specific content superseded by `specs/vda5050-spec.md` and
`specs/vda5050-protocol-reference.md`)

**Key decisions/assumptions**:
- No commits existed, so this was treated as first-time bootstrap of the docs layer, not a
  destructive edit of prior work.
- Roles, ADR tech stack (Python/ROS 2/Gazebo/MQTT/Google Cloud), and the T01–T09 → rule-ID mapping
  in `standards/acceptance_criteria.yaml` were newly authored from the project description given
  by the user and are assumptions pending review, not verified against an existing implementation
  (none exists yet).
- Added `ADR-0006` covering a two-artifact report_generator output (Markdown + HTML dashboard) to
  satisfy the recruiter/portfolio visualization requirement raised mid-task.

**Validation performed**: Read-through consistency check only (cross-references between
`AGENTS.md`, `specs/`, `standards/`, `adrs/`, `planning/`, `tasks/`, `bug/` resolve to files that
now exist). No automated tests exist yet — there is no code to run.

**Remaining work / blockers**: No source code exists yet for `test_controller`, `robot_adapter`,
`simulation`, or `cloud` beyond placeholder READMEs. `tasks/README.md` intentionally has no rows
yet (per `AGENTS.md`, task files are created when a task is actually picked up, not pre-fabricated).
Next step is for a human or agent to pick up `VDA-001` from `planning/sprints/sprint-1.md` and
create the first real task file.
