# Backlog

States: `New` → `Refined` → `Sprint Ready` → `In Sprint` → `Done`

| ID | Title | Status | Priority | Notes |
| --- | --- | --- | --- | --- |
| PB-001 | Test Controller (order_sender + scenario_runner) | Sprint Ready | P0 | Foundation for all T01–T09 |
| PB-002 | Robot Adapter (VDA5050 ⇄ ROS 2 translation) | Sprint Ready | P0 | Boundary component; needed before any scenario can run |
| PB-003 | Simulation environment (Gazebo warehouse + scenarios) | Sprint Ready | P0 | Needed for mission-tier tests (T05, T06, T08, T09) |
| PB-004 | VDA 5050 conformance test suite | Sprint Ready | P0 | T01, T02, T04, T07 |
| PB-005 | Mission acceptance test suite | Refined | P1 | T03, T05, T06 |
| PB-006 | Cloud telemetry pipeline | Refined | P1 | Feeds report generator and gate evaluator |
| PB-007 | Acceptance report + gate evaluator (incl. HTML dashboard) | Refined | P1 | T08, T09; see ADR-0006 for the dashboard requirement |
| PB-008 | robot_adapter container build/publish + release ledger | In Sprint | P0 | Required infra for T08/T09; see ADR-0008. Container build/publish done (VDA-009, status Review) — Dockerfile builds and runs for real (verified with `docker build`/`docker compose build` in this environment), GHCR publish workflow, docker-compose service. Release ledger schema is VDA-008's scope, not this task's |
| PB-009 | Secured MQTT transport (TLS / auth) support and test | New | P2 | Explicitly deferred past MVP; see `specs/product-vision.md` → Scope and ADR-0002 |
| PB-010 | Spawn & configure TurtleBot3 Waffle (Nav2 + AMCL) in gazebo_warehouse | Sprint Ready | P0 | Reference robot platform; see ADR-0009. Blocks PB-002/PB-003 integration work. Also owns solving Gazebo GPU/software-rendering-in-Docker (see ADR-0011 consequences) |

Done:

| ID | Title | Notes |
| --- | --- | --- |
| PB-000 | Vendor official VDA 5050 3.0.0 JSON schemas | `specs/schemas/vda5050-3.0.0/`; see that folder's README for a known upstream trailing-comma defect |
| PB-011 | Choose reference robot platform | TurtleBot3 Waffle; see ADR-0009 for rationale and alternatives considered |

Rule: update priority here before changing sprint assignment. This file is the product-level
source of truth (see `AGENTS.md` → Backlog Workflow).
