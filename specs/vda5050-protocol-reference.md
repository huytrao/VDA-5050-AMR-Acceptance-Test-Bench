# VDA 5050 Protocol Reference (working primer)

This is a non-normative working reference for the VDA 5050 3.0.0 message types this repo validates
against. It exists so contributors don't have to open the official standard for every task.

**Normative source**: [specs/schemas/vda5050-3.0.0/](./schemas/vda5050-3.0.0/) contains the
official VDA 5050 3.0.0 JSON Schema files, vendored verbatim. All conformance validators
(`T01`, `T02`, `T04`, and the InstantActions/Connection paths) must validate against those schema
files, not against this document. If this primer and the vendored schemas ever disagree, the
schemas win. See that folder's `README.md` for a known upstream trailing-comma defect in three of
the files before writing a loader against them.

## Common header (every message)

| Field | Meaning |
| --- | --- |
| `headerId` | Monotonically increasing message counter |
| `timestamp` | ISO 8601 UTC timestamp |
| `version` | VDA 5050 protocol version, expected to be `3.0.0` for this bench |
| `manufacturer` | Robot manufacturer identifier |
| `serialNumber` | Robot serial number |

## Order

Sent by the fleet manager (here: `test_controller/order_sender`) to command a mission.

- `orderId`, `orderUpdateId` — identifies the order and its revision; a robot must reject an
  update with a stale `orderUpdateId` (see T07)
- `nodes[]` — waypoints, each with `nodeId`, `sequenceId`, position, and optional actions
- `edges[]` — connections between nodes, each with allowed/max speed and orientation
- `actions[]` — node/edge-scoped actions (e.g. pick, drop, wait)

## State

Published by the robot (via `ros2_ws/src/robot_adapter/ros2_to_vda5050`) continuously during a mission.

- `orderId`, `lastNodeId`, `nodeStates[]`, `edgeStates[]` — current progress through the order
- `mobileRobotPosition` — pose, map ID, and localization status
- `powerSupply` — state of charge and charging flag (required — see T02)
- `driving`, `paused`, `newBaseRequest` — operational flags
- `actionStates[]` — status of in-progress/queued actions
- `instantActionStates[]` — status of received instant actions
- `operatingMode` and `safetyState` — current operating and protective-field status
- `errors[]` — structured error list (type, level, description)

## Connection

Published on connect/disconnect/reconnect.

- `connectionState` — one of `ONLINE`, `OFFLINE`, `HIBERNATING`, `CONNECTION_BROKEN`

Used by T03 to measure reconnect time after a simulated MQTT outage.

## Factsheet

Published once (or on request) describing robot capabilities.

- `typeSpecification` — series name, class, kinematic type
- `physicalParameters` — dimensions, speed/acceleration limits
- `protocolLimits` / `protocolFeatures` — supported optional VDA 5050 features
- `agvGeometry`, `loadSpecification` — physical/load capabilities

Used by T04 to confirm the robot exposes enough capability data for integration decisions.

## InstantActions

Out-of-band commands not tied to the current order (e.g. `startPause`, `stopPause`, `cancelOrder`,
factsheet request). Sent the same way as an Order but without node/edge sequencing.

## ZoneSet and Responses (optional)

VDA 5050 3.0.0 adds optional `zoneSet` and `responses` topics. They are not part of the MVP gate
unless a scenario explicitly exercises zones or mobile-robot-originated requests, but the MQTT
contract reserves the topics so validators and telemetry can recognize them.

## Visualization (optional)

High-frequency position/telemetry stream, not required for conformance but useful as additional
evidence in `cloud/telemetry_ingestor`.
