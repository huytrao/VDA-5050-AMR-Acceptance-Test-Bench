# API Contracts

This document describes the public message and API contracts of the test bench.

## MQTT topic contract (VDA 5050 transport)

Follows the VDA 5050 3.0.0 topic structure for a local broker:

```txt
vda5050/v3/{manufacturer}/{serialNumber}/order            ← Test Controller → Robot
vda5050/v3/{manufacturer}/{serialNumber}/instantActions    ← Test Controller → Robot
vda5050/v3/{manufacturer}/{serialNumber}/state             ← Robot → Test Controller / Telemetry
vda5050/v3/{manufacturer}/{serialNumber}/connection        ← Robot → Test Controller / Telemetry
vda5050/v3/{manufacturer}/{serialNumber}/factsheet         ← Robot → Test Controller
vda5050/v3/{manufacturer}/{serialNumber}/visualization     ← Robot → Telemetry (optional, high-rate)
vda5050/v3/{manufacturer}/{serialNumber}/zoneSet           ← Test Controller → Robot (optional)
vda5050/v3/{manufacturer}/{serialNumber}/responses         ← Test Controller → Robot (optional)
```

All messages share the common VDA 5050 header fields: `headerId`, `timestamp`, `version`,
`manufacturer`, `serialNumber`. The `version` field must be `3.0.0` for MVP runs. See
[vda5050-protocol-reference.md](./vda5050-protocol-reference.md) for a field-level primer per
message type.

## Internal component APIs

### Scenario Runner → Order Sender

```txt
send_order(order: Order) -> orderId
send_instant_action(action: InstantAction) -> actionId
```

### Scenario Runner validators (consumed by each T01–T09 test)

```txt
validate_order_schema(order) -> ValidationResult
validate_state_message(state) -> ValidationResult
validate_connection_recovery(disconnect_at, recover_by) -> ValidationResult
validate_factsheet(factsheet) -> ValidationResult
```

Factsheet validation is deterministic for T04: subscribe to the retained factsheet topic at the
start of a run, then fail the test if no schema-valid Factsheet is observed before the configured
scenario timeout.

### Telemetry Ingestor (cloud)

```txt
POST /telemetry/runs/{runId}/events      ← append one telemetry event (MQTT/ROS 2 frame)
GET  /telemetry/runs/{runId}             ← fetch all telemetry for a run
```

### Report Generator (cloud)

```txt
POST /reports/runs/{runId}/generate      ← build acceptance report from telemetry + test results
GET  /reports/runs/{runId}               ← fetch generated report (see reports/sample_acceptance_report.md)
```

### Gate Evaluator (cloud)

```txt
POST /gate/runs/{runId}/evaluate         ← apply standards/acceptance_criteria.yaml to the report
```

Response: `{ decision: "PASS" | "FAIL", failedRules: [...], rollbackTarget: string | null }`

## Rules

- Message contracts must match the components in `features.md`
- Only `QA/Test Engineer` and `Fleet Release Manager` may modify `standards/acceptance_criteria.yaml`
- If a request/response or MQTT payload shape changes, update this spec before changing code
- Gate Evaluator decisions are derived only from `standards/acceptance_criteria.yaml` — no
  undocumented pass/fail logic in code

## Current documents

Detailed payloads and examples live in:

- [vda5050-spec.md](./vda5050-spec.md)
- [vda5050-protocol-reference.md](./vda5050-protocol-reference.md)
