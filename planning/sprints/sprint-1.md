# Sprint 1

Status: `Planned`

Goal: stand up the minimum path to run one conformance test (T01) and one mission test (T05)
end to end.

| Task | Backlog item | Status |
| --- | --- | --- |
| VDA-001: order_sender publishes a valid Order over MQTT | PB-001 | Todo |
| VDA-002: robot_adapter translates Order → ROS 2 nav goal | PB-002 | Todo |
| VDA-003: minimal Gazebo warehouse world (waypoints A/B/C) | PB-003 | Todo |
| VDA-004: T01 order_schema_validity conformance check | PB-004 | Todo |
| VDA-006: gate evaluator (PASS/FAIL decision + rollback advice) | PB-007 | Review |

`tasks/VDA-006-gate-evaluator.md` exists (status `Review`). It was picked up opportunistically,
independent of this sprint's stated T01/T05 goal, since it only touches `cloud/gate_evaluator` and
does not conflict with VDA-001..004's in-progress work. Create the remaining task files from
`tasks/TEMPLATE.md` when picked up, and update `tasks/README.md` in the same operation (see
`AGENTS.md` → Task Workflow).
