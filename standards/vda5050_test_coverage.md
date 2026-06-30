# VDA 5050 Test Coverage (T01–T09)

Every rule ID in [acceptance_criteria.yaml](./acceptance_criteria.yaml) must trace to exactly one
test case below, and every test case must have at least one rule. See
[ADR-0003](../adrs/ADR-0003-testing-acceptance-strategy.md) for why tests are split into
conformance vs. mission tiers.

## Conformance tier

### T01 — order_schema_validity

**Objective**: the robot accepts a well-formed VDA 5050 order and the fields it echoes back are
schema-valid.
**Steps**: send a valid Order via `order_sender`; capture the robot's next State message.
**Pass criteria**: Order accepted (no rejection/error); State reflects the new `orderId`.

### T02 — state_message_validity

**Objective**: the robot publishes valid State messages throughout a mission.
**Steps**: run any mission; validate every State message against the VDA 5050 3.0.0 schema.
**Pass criteria**: every State message has all required fields, including `powerSupply`,
`mobileRobotPosition`, `instantActionStates`, `operatingMode`, and `safetyState`; no
schema violations for the duration of the mission.

### T04 — factsheet_available

**Objective**: the robot exposes capability/configuration data.
**Steps**: subscribe to the retained Factsheet topic at run start and wait until the configured
scenario timeout.
**Pass criteria**: Factsheet is published and includes `typeSpecification`, `physicalParameters`,
and load/geometry data.

### T07 — stale_order_rejection

**Objective**: the robot rejects an order update with an old `orderUpdateId`.
**Steps**: send order update N, then resend an update with `orderUpdateId` < N.
**Pass criteria**: the stale update is rejected (not applied); the robot continues executing the
newer order.

## Resilience tier

### T03 — connection_loss_recovery

**Objective**: the robot detects and recovers from an MQTT outage within a bounded time.
**Steps**: sever the MQTT connection for 10 seconds; restore it; observe `Connection` messages.
**Pass criteria**: robot reports `CONNECTION_BROKEN` during the outage and returns to `ONLINE`
within the threshold in `acceptance_criteria.yaml` (`OPS-003`).

## Mission tier

### T05 — normal_mission_acceptance

**Objective**: the robot completes a standard route.
**Steps**: send an order routing the robot through waypoints A → B → C.
**Pass criteria**: robot reaches C, all node/edge states reported complete, no errors.

### T06 — blocked_path_handling

**Objective**: the robot handles an obstacle on its route without colliding.
**Steps**: place an obstacle on the planned path mid-mission.
**Pass criteria**: `collision_count == 0`; robot reports a blocked/replanning state rather than
proceeding through the obstacle.

## Gate tier

### T08 — bad_release_detection

**Objective**: a software version that fails mission acceptance is blocked from deployment.
**Steps**: run T01–T07 against the candidate version and evaluate all blocking rules.
**Pass criteria**: if any conformance or mission test fails, `cloud/gate_evaluator` returns `FAIL`
and deployment is blocked.

### T09 — rollback_validation

**Objective**: rolling back to the last known-good version restores a passing state.
**Steps**: after a `FAIL` decision, deploy the `rollbackTarget` version and re-run the suite.
**Pass criteria**: the suite passes against the rollback target.
