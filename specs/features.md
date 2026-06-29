# Features

This document describes the components of the test bench and what each one does.

## How to read this

- **MVP**: what's needed to run the T01–T09 catalog end to end against a simulated AMR
- **Extended**: hardening beyond MVP (real-hardware adapters, multi-robot runs, richer dashboards)

## Components (MVP)

1. **Test Controller — Order Sender** (`test_controller/order_sender`) — publishes VDA 5050
   Order and InstantActions messages over MQTT to the robot under test
2. **Test Controller — Scenario Runner** (`test_controller/scenario_runner`) — orchestrates a
   scenario (T01–T09): sequences orders, watches state/connection topics, invokes validators,
   records pass/fail per test case
3. **Robot Adapter — VDA5050→ROS2** (`ros2_ws/src/robot_adapter/vda5050_to_ros2`) — translates incoming VDA
   5050 orders/instant actions into ROS 2 navigation goals and action calls
4. **Robot Adapter — ROS2→VDA5050** (`ros2_ws/src/robot_adapter/ros2_to_vda5050`) — translates ROS 2 robot
   state (position, power supply, nav status, obstacles) into VDA 5050 State/Connection/Factsheet
   messages
5. **Simulation — Gazebo Warehouse** (`ros2_ws/src/simulation/gazebo_warehouse`) — the simulated warehouse
   world: waypoints A/B/C, obstacles for the blocked-path scenario
6. **Simulation — Scenarios** (`ros2_ws/src/simulation/scenarios`) — scenario/launch definitions for each
   test case (normal mission, blocked path, connection loss, stale order, bad release, rollback)
7. **Cloud — Telemetry Ingestor** (`cloud/telemetry_ingestor`) — streams MQTT and ROS 2 telemetry
   from a run into Google Cloud
8. **Cloud — Report Generator** (`cloud/report_generator`) — aggregates test results and
   telemetry into the VDA 5050 conformance report and mission acceptance report
9. **Cloud — Gate Evaluator** (`cloud/gate_evaluator`) — applies `standards/acceptance_criteria.yaml`
   to the report and emits a PASS/FAIL `GateDecision`, with a rollback recommendation on FAIL

`report_generator` output is two-part: the Markdown acceptance report (audit trail) and an HTML
visualization dashboard (pass/fail summary, telemetry timeline, connection-loss/recovery chart) —
the latter exists specifically so the result is legible to a non-technical viewer, e.g. when
demoing this project. See `product-vision.md` → "Presentation goal".

## Highlighted capabilities

| Capability | Description |
| :--- | :--- |
| VDA 5050 conformance validation | Schema/field validation of order, state, connection, factsheet messages |
| Scenario-based mission acceptance | Route A→B→C, blocked-path handling, stale order rejection |
| MQTT failure/recovery | Simulated 10s connection loss; robot must report and recover within threshold |
| Telemetry evidence | All MQTT/ROS 2 traffic during a run persisted to Google Cloud |
| PASS/FAIL acceptance report | Single artifact combining conformance + mission results (see `/reports`) |
| Rollback recommendation | On FAIL, gate evaluator names the last known-good software version |

## Current documents

Detailed specification lives in:

- [vda5050-spec.md](./vda5050-spec.md)
- [/standards/vda5050_test_coverage.md](../standards/vda5050_test_coverage.md)
