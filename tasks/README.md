# Tasks Index

Task ID format: `VDA-NNN`. Create task files from `TEMPLATE.md`. Every new task file must be
added to the table below in the same operation (see `AGENTS.md` → Task index update).

## Current Task List

| ID | Title | Status | Sprint | Notes |
| --- | --- | --- | --- | --- |
| VDA-001 | order_sender publishes a valid Order over MQTT | Done | sprint-1 | Backlog item PB-001 |
| VDA-002 | robot_adapter Order to Nav2 goal bridge | Done | sprint-1 | PB-002; MQTT Order/InstantActions subscriptions, stale update rejection, mocked Nav2 tests |
| VDA-003 | Minimal Gazebo warehouse world (waypoints A/B/C) | Done | sprint-1 | World/map/launch assets done and statically validated; live Gazebo run still needed (see task file) |
| VDA-004 | T01 order_schema_validity conformance check | Done | sprint-1 | Backlog item PB-004 |
| VDA-005 | ROS 2 to VDA 5050 state publisher | Done | Unscheduled | Backlog PB-002; reverse adapter path for T02/T03/T04/T06 |
| VDA-010 | T04/T07 conformance validators (factsheet + stale order) | Done | sprint-1 | Backlog item PB-004; branch `feature/VDA-010-factsheet-stale-order-conformance`; T02 deferred to a follow-up task |
| VDA-011 | Mission-tier judgment logic (T03, T05, T06) | Done | sprint-1 | Backlog item PB-005; branch `feature/VDA-011-mission-runner`; defines the `BLOCKED_PATH_ERROR_TYPE` convention VDA-005 must adopt |
| VDA-006 | gate evaluator (PASS/FAIL decision + rollback advice) | Done | sprint-1 | Backlog item PB-007; branch `feature/VDA-006-gate-evaluator` |
| VDA-007 | telemetry ingestor (MQTT → Pub/Sub → BigQuery/Storage) | Done | sprint-1 | Backlog item PB-006; branch `feature/VDA-007-telemetry-ingestor`; ROS 2 subscription gap flagged for Test Bench Owner decision |
| VDA-008 | report generator (AcceptanceReport model + Markdown/HTML renderers) | Done | sprint-1 | Backlog item PB-007; branch `feature/VDA-008-report-generator`; does not call `gate_evaluator` itself (renders already-computed outcomes) |
| VDA-009 | robot_adapter container build/publish | Done | sprint-1 | Backlog item PB-008; branch `feature/VDA-009-robot-adapter-container`; Dockerfile build genuinely verified with real `docker build`/`docker run`/`docker compose` in this environment |
| VDA-012 | Gazebo live spawn/Nav2/AMCL verification runbook | Done | sprint-1 | Backlog item PB-010; branch `feature/VDA-012-gazebo-live-spawn-runbook`; investigation + runbook, live run not yet performed |
| VDA-013 | T02 state_message_validity conformance validator | Done | sprint-1 | Backlog item PB-004; branch `feature/VDA-013-t02-state-message-validity`; completes PB-004 alongside VDA-004/VDA-010 |
| VDA-014 | Gate evaluator and report generator integration | Done | sprint-1 | Backlog item PB-007; wires VDA-006 and VDA-008 into one report/gate pipeline; BigQuery ledger still follow-up |
| VDA-015 | Scenario runner gate-check exporter | Done | sprint-1 | Backlog item PB-001; emits the `robotId`/`checks` payload consumed by gate/report pipeline; live runner orchestration still follow-up |
| VDA-016 | Full-suite live orchestration | Done | sprint-1 | Backlog item PB-001; live run executed; gate FAILs honestly for T03/T05/T06/T07 gaps instead of false PASS |
| VDA-017 | T07 live stale-order driver | Done | sprint-1 | Backlog items PB-001/PB-004; `run_suite` now sends a newer update then stale resend and validates State does not regress |
| VDA-018 | T03 live connection recovery driver | Done | sprint-1 | Backlog items PB-001/PB-005; `run_suite` can break/restore MQTT via configured commands and score `connection_schema_valid` + `reconnect_time_seconds` |
| VDA-019 | Dashboard visualization upgrade | Done | sprint-1 | Backlog item PB-007; HTML report now shows visual score tiles, T01-T09 map, flow overview, and failure cards |
| VDA-020 | Auto-record gazebo_sim runs to video | Done | sprint-1 | Backlog item PB-010; second-gzclient-on-Xvfb + ffmpeg recorder in `docker/gazebo-sim/entrypoint.sh` (WSLg's interactive DISPLAY blocks raw x11grab) plus a fixed overview camera in `warehouse.world`; live-verified with a real finalized mp4 |
| VDA-021 | Wire robot_adapter to run for real | Done | sprint-1 | Backlog item PB-002; robot_adapter now actually launches both nodes end to end (MQTT+ROS2 DDS verified live); found and fixed BUG-011, found BUG-012 (Nav2 navigation failure, resolved) |
| VDA-022 | Deploy real Google Cloud telemetry infrastructure | Done | sprint-1 | Backlog item PB-006; real Pub/Sub topic + BigQuery table + GCS bucket provisioned in project `fair-yew-499804-r2`, `telemetry_ingestor.live_runner` streams real MQTT traffic into them, live-verified |

See `planning/sprints/sprint-1.md` for the remaining planned first tasks — create each task file
when it is actually picked up.
