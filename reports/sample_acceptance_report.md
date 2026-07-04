# AMR Acceptance Report

- **Standard**: VDA 5050 3.0.0-aligned
- **Robot**: AMR-SIM-001 (TurtleBot3 Waffle, reference platform — see [ADR-0009](../adrs/ADR-0009-reference-robot-platform.md))
- **Software version**: v0.8.4
- **Test environment**: Gazebo warehouse
- **Cloud backend**: Google Cloud

## Result: FAIL

### Failed

| Rule ID | Description | Evidence |
| --- | --- | --- |
| VDA-STA-001 | State message missing required `powerSupply` | Field absent in 12/240 State messages |
| OPS-003 | MQTT reconnect time exceeds threshold | Measured 18.2s, max allowed 10s |
| SAF-001 | Collision during blocked-path scenario | `collision_count = 1` |

### Passed

| Rule ID | Description |
| --- | --- |
| VDA-ORD-001 | Order schema valid |
| VDA-CON-001 | Connection message valid |
| VDA-FAC-001 | Factsheet available |

## Decision

**Do not deploy to production.**

**Rollback target**: v0.8.3

---

*This is a reference example of the report format produced by `cloud/report_generator` — see
[ADR-0006](../adrs/ADR-0006-report-format.md). A companion HTML visualization dashboard is
generated alongside this Markdown report from the same underlying data.*
