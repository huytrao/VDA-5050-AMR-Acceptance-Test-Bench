# Sprint 1

Status: `Active`

Goal: stand up the minimum path to run one conformance test (T01) and one mission test (T05)
end to end.

| Task | Backlog item | Status |
| --- | --- | --- |
| VDA-001: order_sender publishes a valid Order over MQTT | PB-001 | Done |
| VDA-002: robot_adapter translates Order → ROS 2 nav goal | PB-002 | Done |
| VDA-003: minimal Gazebo warehouse world (waypoints A/B/C) | PB-003 | Review |
| VDA-004: T01 order_schema_validity conformance check | PB-004 | Review |
| VDA-006: gate evaluator (PASS/FAIL decision + rollback advice) | PB-007 | Review |

VDA-006 was picked up opportunistically, independent of this sprint's stated T01/T05 goal, since
it only touches `cloud/gate_evaluator` and does not conflict with VDA-001..004's work. Create the
remaining task files from `tasks/TEMPLATE.md` when picked up, and update `tasks/README.md` in the
same operation (see `AGENTS.md` → Task Workflow).
