"""T01 — order_schema_validity, runnable in isolation.

Implements the T01 test case from ``standards/vda5050_test_coverage.md``
(rule ``VDA-ORD-001`` in ``standards/acceptance_criteria.yaml``):

    Send a valid Order via ``order_sender``; capture the robot's next State
    message. Pass criteria: Order accepted (no rejection/error); State
    reflects the new ``orderId``.

The order sender and State source are injected via the small protocols below
so the test case can run against the real MQTT stack once VDA-001
(`order_sender`) and VDA-002 (`robot_adapter`) are merged, and against stubs
in unit tests today. The ``send_order(order) -> orderId`` shape follows
``specs/api-contracts.md`` → "Scenario Runner → Order Sender".

Run in isolation (requires a live broker, the VDA-001 ``order_sender``
implementation, and a robot adapter publishing State):

    python -m scenario_runner.t01_order_schema_validity --manufacturer acme --serial-number amr-01
"""

import argparse
import logging
import sys
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Mapping, Protocol

from scenario_runner.constants import (
    DEFAULT_MQTT_HOST,
    DEFAULT_MQTT_PORT,
    PROTOCOL_VERSION,
)
from scenario_runner.validators import (
    ValidationResult,
    validate_order_schema,
    validate_state_message,
)

_LOGGER = logging.getLogger(__name__)

TEST_ID = "T01_order_schema_validity"
RULE_ID = "VDA-ORD-001"
DEFAULT_STATE_TIMEOUT_S = 10.0
DEFAULT_T01_NODE_POSITION = {
    "x": -3.0,
    "y": -2.0,
    "theta": 0.0,
    "mapId": "map",
}


class OrderSenderLike(Protocol):
    """The slice of the order_sender API that T01 needs.

    Matches ``specs/api-contracts.md`` → "Scenario Runner → Order Sender".
    """

    def send_order(self, order: Mapping[str, Any]) -> str:
        """Publish one Order message and return its ``orderId``."""
        ...


class StateSourceLike(Protocol):
    """A source of incoming VDA 5050 State messages."""

    def wait_for_state(self, timeout_s: float) -> dict[str, Any] | None:
        """Return the next State payload, or None on timeout."""
        ...


@dataclass(frozen=True)
class T01Result:
    """Outcome of one isolated T01 run.

    Attributes:
        passed: True if every T01 pass criterion held.
        order_id: The ``orderId`` of the Order that was (or would be) sent.
        failures: Human-readable reasons for failure, empty when passed.
        order_validation: Schema validation result for the outgoing Order.
        state_validation: Schema validation result for the captured State,
            or None if no State message arrived before the timeout.
    """

    passed: bool
    order_id: str
    failures: tuple[str, ...] = field(default_factory=tuple)
    order_validation: ValidationResult | None = None
    state_validation: ValidationResult | None = None


def build_t01_order(
    manufacturer: str, serial_number: str, order_id: str | None = None
) -> dict[str, Any]:
    """Build the minimal well-formed single-node Order that T01 sends.

    Args:
        manufacturer: Value for the common header ``manufacturer`` field.
        serial_number: Value for the common header ``serialNumber`` field.
        order_id: Optional fixed ``orderId``; a UUID is generated when omitted.

    Returns:
        An Order payload that satisfies ``order.schema.json``.
    """
    timestamp = (
        datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    )
    return {
        "headerId": 0,
        "timestamp": timestamp,
        "version": PROTOCOL_VERSION,
        "manufacturer": manufacturer,
        "serialNumber": serial_number,
        "orderId": order_id if order_id is not None else str(uuid.uuid4()),
        "orderUpdateId": 0,
        "nodes": [
            {
                "nodeId": "node_a",
                "sequenceId": 0,
                "released": True,
                "nodePosition": dict(DEFAULT_T01_NODE_POSITION),
                "actions": [],
            }
        ],
        "edges": [],
    }


def run_t01(
    order: Mapping[str, Any],
    order_sender: OrderSenderLike,
    state_source: StateSourceLike,
    state_timeout_s: float = DEFAULT_STATE_TIMEOUT_S,
) -> T01Result:
    """Run T01 in isolation and score it against its pass criteria.

    Pass criteria (``standards/vda5050_test_coverage.md`` → T01):
    the outgoing Order is schema-valid; the robot publishes a State message
    before the timeout; that State is schema-valid, carries the new
    ``orderId``, and reports no errors.

    Args:
        order: The Order payload to send.
        order_sender: Publishes the Order (``send_order(order) -> orderId``).
        state_source: Yields the robot's next State message.
        state_timeout_s: Seconds to wait for the State message.

    Returns:
        A T01Result with ``passed`` and per-criterion failure reasons.
    """
    failures: list[str] = []

    order_validation = validate_order_schema(order)
    if not order_validation.valid:
        _LOGGER.error("%s: outgoing Order is not schema-valid, not sending", TEST_ID)
        return T01Result(
            passed=False,
            order_id=str(order.get("orderId", "")),
            failures=tuple(
                ["outgoing Order failed schema validation"] + list(order_validation.errors)
            ),
            order_validation=order_validation,
        )

    order_id = order_sender.send_order(order)
    _LOGGER.info("%s: sent Order %s, waiting %.1fs for State", TEST_ID, order_id, state_timeout_s)

    state = state_source.wait_for_state(state_timeout_s)
    if state is None:
        return T01Result(
            passed=False,
            order_id=order_id,
            failures=(f"no State message received within {state_timeout_s}s",),
            order_validation=order_validation,
        )

    state_validation = validate_state_message(state)
    if not state_validation.valid:
        failures.append("State message failed schema validation")
        failures.extend(state_validation.errors)

    state_order_id = state.get("orderId")
    if state_order_id != order_id:
        failures.append(
            f"State does not reflect the new orderId: expected {order_id!r}, "
            f"got {state_order_id!r}"
        )

    state_errors = state.get("errors")
    if state_errors:
        failures.append(f"State reports errors (order not accepted cleanly): {state_errors}")

    return T01Result(
        passed=not failures,
        order_id=order_id,
        failures=tuple(failures),
        order_validation=order_validation,
        state_validation=state_validation,
    )


def main(argv: list[str] | None = None) -> int:
    """CLI entry point: run T01 against a live broker and robot adapter.

    Requires the VDA-001 ``order_sender`` implementation (currently on the
    unmerged ``feature/VDA-001-order-sender-mqtt-publisher`` branch) and a
    robot adapter publishing State messages. Exits with a clear message when
    ``order_sender`` is not available instead of pretending to run.

    Args:
        argv: CLI arguments; defaults to ``sys.argv[1:]``.

    Returns:
        Process exit code: 0 on PASS, 1 on FAIL, 2 when the run could not
        be started.
    """
    parser = argparse.ArgumentParser(description="Run T01 (order_schema_validity) in isolation.")
    parser.add_argument("--manufacturer", required=True)
    parser.add_argument("--serial-number", required=True)
    parser.add_argument("--host", default=DEFAULT_MQTT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_MQTT_PORT)
    parser.add_argument("--state-timeout", type=float, default=DEFAULT_STATE_TIMEOUT_S)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    try:
        from order_sender import OrderSender  # noqa: PLC0415  (optional cross-task dependency)
    except ImportError:
        _LOGGER.error(
            "order_sender implementation not available in this checkout (it is delivered by "
            "VDA-001 on branch feature/VDA-001-order-sender-mqtt-publisher). Merge VDA-001 "
            "first, then re-run."
        )
        return 2

    from scenario_runner.state_listener import MqttStateListener, StateListenerError

    order = build_t01_order(args.manufacturer, args.serial_number)
    listener = MqttStateListener(
        args.manufacturer, args.serial_number, host=args.host, port=args.port
    )
    sender = OrderSender(args.manufacturer, args.serial_number)
    adapter = _ApiContractOrderSenderAdapter(sender)
    try:
        with listener, sender:
            result = run_t01(order, adapter, listener, state_timeout_s=args.state_timeout)
    except StateListenerError as exc:
        _LOGGER.error("cannot run %s: %s", TEST_ID, exc)
        return 2

    verdict = "PASS" if result.passed else "FAIL"
    _LOGGER.info("%s (%s): %s", TEST_ID, RULE_ID, verdict)
    for reason in result.failures:
        _LOGGER.info("  - %s", reason)
    return 0 if result.passed else 1


class _ApiContractOrderSenderAdapter:
    """Adapts VDA-001's ``OrderSender`` to ``send_order(order) -> orderId``.

    VDA-001's concrete ``OrderSender.send_order`` takes nodes/edges and builds
    the Order (header included) itself; the api-contracts.md shape passes a
    whole Order. This adapter forwards the routing content and identifiers.
    """

    def __init__(self, sender: Any) -> None:
        """Wrap a concrete VDA-001 OrderSender instance.

        Args:
            sender: The ``order_sender.OrderSender`` to delegate to.
        """
        self._sender = sender

    def send_order(self, order: Mapping[str, Any]) -> str:
        """Publish the Order's content via the wrapped sender.

        Args:
            order: The Order payload built by ``build_t01_order``.

        Returns:
            The ``orderId`` of the published Order.
        """
        return self._sender.send_order(
            nodes=order["nodes"],
            edges=order["edges"],
            order_id=order["orderId"],
            order_update_id=order["orderUpdateId"],
        )


if __name__ == "__main__":
    sys.exit(main())
