# Sprint 1

Status: `Active`

Goal: stand up the minimum path to run one conformance test (T01) and one mission test (T05)
end to end.

| Task | Backlog item | Status |
| --- | --- | --- |
| VDA-001: order_sender publishes a valid Order over MQTT | PB-001 | Done |
| VDA-002: robot_adapter translates Order → ROS 2 nav goal | PB-002 | Done |
| VDA-003: minimal Gazebo warehouse world (waypoints A/B/C) | PB-003 | Done |
| VDA-004: T01 order_schema_validity conformance check | PB-004 | Done |
| VDA-006: gate evaluator (PASS/FAIL decision + rollback advice) | PB-007 | Done |
| VDA-005: ros2_to_vda5050 State/Connection/Factsheet publisher | PB-002 | Done |
| VDA-007: telemetry ingestor (MQTT → Pub/Sub → BigQuery/Storage) | PB-006 | Done |
| VDA-008: report generator (Markdown + HTML dashboard) | PB-007 | Done |
| VDA-009: robot_adapter container build/publish | PB-008 | Done |
| VDA-010: T04/T07 conformance validators | PB-004 | Done |
| VDA-011: mission-tier judgment logic (T03/T05/T06) | PB-005 | Done |
| VDA-012: Gazebo live spawn/Nav2/AMCL verification runbook | PB-010 | Done |
| VDA-013: T02 state_message_validity validator | PB-004 | Done |
| VDA-014: gate evaluator and report generator integration | PB-007 | Done |
| VDA-015: scenario runner gate-check exporter | PB-001 | Done |
| VDA-016: full-suite live orchestration | PB-001 | Done |
| VDA-017: T07 live stale-order driver | PB-001/PB-004 | Done |
| VDA-018: T03 live connection recovery driver | PB-001/PB-005 | Done |
| VDA-019: dashboard visualization upgrade | PB-007 | Done |
| VDA-020: auto-record gazebo_sim runs to video | PB-010 | Done |
| VDA-021: wire robot_adapter to run for real | PB-002 | Done |
| VDA-022: deploy real Google Cloud telemetry infrastructure | PB-006 | Done |

VDA-005 through VDA-013 were picked up opportunistically alongside the planned VDA-001..004 as
independent, non-conflicting workstreams (each in its own worktree/branch; all merged to `main`
on 2026-07-06). All task files live in `/tasks`; see each file's Known limitations for what still
needs a live ROS 2/Gazebo/MQTT run.
