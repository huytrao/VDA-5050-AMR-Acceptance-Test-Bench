# Backlog

States: `New` → `Refined` → `Sprint Ready` → `In Sprint` → `Done`

| ID | Title | Status | Priority | Notes |
| --- | --- | --- | --- | --- |
| PB-001 | Test Controller (order_sender + scenario_runner) | Sprint Ready | P0 | Foundation for all T01–T09 |
| PB-002 | Robot Adapter (VDA5050 ⇄ ROS 2 translation) | Sprint Ready | P0 | Boundary component; needed before any scenario can run |
| PB-003 | Simulation environment (Gazebo warehouse + scenarios) | In Sprint | P0 | World/map/launch assets done (VDA-003, status Review) — live Gazebo run still needed. Needed for mission-tier tests (T05, T06, T08, T09) |
| PB-004 | VDA 5050 conformance test suite | In Sprint | P0 | T01 done (VDA-004), T04/T07 done (VDA-010), T02 done (VDA-013) — all four conformance validators now exist, none yet wired into a real MQTT-driven scenario run |
| PB-005 | Mission acceptance test suite | In Sprint | P1 | T03, T05, T06. Judgment logic done (VDA-011, status Review) — `mission_runner.py` evaluates already-observed State/Connection sequences; live orchestration against a running scenario still needs VDA-001/VDA-003/VDA-005 merged |
| PB-006 | Cloud telemetry pipeline | In Sprint | P1 | Feeds report generator and gate evaluator. MQTT side done (VDA-007, status Review) — `TelemetryIngestor`/`EventPublisher`/`TelemetryStore` ports + real MQTT subscriber; no ROS 2 subscription yet (architecture question flagged for Test Bench Owner, see task file) and no real BigQuery-backed store |
| PB-007 | Acceptance report + gate evaluator (incl. HTML dashboard) | In Sprint | P1 | T08, T09; see ADR-0006 for the dashboard requirement. `gate_evaluator` half done (VDA-006, status Review) — evaluator + rules loader + release-ledger port; `report_generator` half done (VDA-008, status Review) — `AcceptanceReport` model, Markdown + HTML dashboard renderers, release-ledger writer port. Orchestrating the two together end to end and a real BigQuery-backed `ReleaseLedger` are still open |
| PB-008 | robot_adapter container build/publish + release ledger | In Sprint | P0 | Required infra for T08/T09; see ADR-0008. Container build/publish done (VDA-009, status Review) — Dockerfile builds and runs for real (verified with `docker build`/`docker compose build` in this environment), GHCR publish workflow, docker-compose service. Release ledger schema is VDA-008's scope, not this task's |
| PB-009 | Secured MQTT transport (TLS / auth) support and test | New | P2 | Explicitly deferred past MVP; see `specs/product-vision.md` → Scope and ADR-0002 |
| PB-010 | Spawn & configure TurtleBot3 Waffle (Nav2 + AMCL) in gazebo_warehouse | In Sprint | P0 | Spawn/config assets delivered by VDA-003 (launch/warehouse_bringup.launch.py, config/nav2_params.yaml). GPU/software-rendering-in-Docker investigated (VDA-012, status Review) — real test confirmed GPU passthrough fails in a Docker Desktop/WSL2 sandbox with no NVIDIA adapter; recommends headless `gzserver` + llvmpipe for CI. Live spawn/AMCL/Nav2 run itself still not performed |

Done:

| ID | Title | Notes |
| --- | --- | --- |
| PB-000 | Vendor official VDA 5050 3.0.0 JSON schemas | `specs/schemas/vda5050-3.0.0/`; see that folder's README for a known upstream trailing-comma defect |
| PB-011 | Choose reference robot platform | TurtleBot3 Waffle; see ADR-0009 for rationale and alternatives considered |

Rule: update priority here before changing sprint assignment. This file is the product-level
source of truth (see `AGENTS.md` → Backlog Workflow).
