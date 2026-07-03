# order_sender

Publishes VDA 5050 `Order` and `InstantActions` messages over MQTT to the robot under test.

Responsibilities:

- Build schema-valid Order messages (nodes, edges, actions) from a scenario definition
- Publish to `vda5050/v3/{manufacturer}/{serialNumber}/order`
- Track `orderId` / `orderUpdateId` sequencing so tests like `T07_stale_order_rejection` can
  deliberately send an out-of-sequence update
- Send `InstantActions` (e.g. `startPause`, `cancelOrder`) independent of the current order

See [specs/vda5050-protocol-reference.md](../../specs/vda5050-protocol-reference.md) for the
Order message field reference and [specs/api-contracts.md](../../specs/api-contracts.md) for the
internal API this module exposes to `scenario_runner`.
