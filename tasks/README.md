# Tasks Index

Task ID format: `VDA-NNN`. Create task files from `TEMPLATE.md`. Every new task file must be
added to the table below in the same operation (see `AGENTS.md` → Task index update).

## Current Task List

| ID | Title | Status | Sprint | Notes |
| --- | --- | --- | --- | --- |
| VDA-001 | order_sender publishes a valid Order over MQTT | Done | sprint-1 | Backlog item PB-001 |
| VDA-002 | robot_adapter Order to Nav2 goal bridge | Done | sprint-1 | PB-002; MQTT Order/InstantActions subscriptions, stale update rejection, mocked Nav2 tests |
| VDA-003 | Minimal Gazebo warehouse world (waypoints A/B/C) | Review | sprint-1 | World/map/launch assets done and statically validated; live Gazebo run still needed (see task file) |
| VDA-004 | T01 order_schema_validity conformance check | Review | sprint-1 | Backlog item PB-004 |
| VDA-005 | ROS 2 to VDA 5050 state publisher | Review | Unscheduled | Backlog PB-002; reverse adapter path for T02/T03/T04/T06 |
| VDA-010 | T04/T07 conformance validators (factsheet + stale order) | Review | sprint-1 | Backlog item PB-004; branch `feature/VDA-010-factsheet-stale-order-conformance`; T02 deferred to a follow-up task |

See `planning/sprints/sprint-1.md` for the remaining planned first tasks — create each task file
when it is actually picked up.
