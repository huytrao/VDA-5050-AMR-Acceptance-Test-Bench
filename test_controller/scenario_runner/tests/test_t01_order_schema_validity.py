"""Tests for the isolated T01 runner.

The real State publisher (`ros2_to_vda5050`, VDA-002) and the concrete
order_sender (VDA-001, unmerged branch) do not exist in this checkout, so the
runner is exercised with a stub sender and mocked State messages — the mock's
schema validity is itself asserted in ``test_validators.py``. No end-to-end
claim is made here (see the task file → Known limitations).
"""

from typing import Any, Mapping

from scenario_runner.t01_order_schema_validity import build_t01_order, run_t01

from .conftest import MANUFACTURER, ORDER_ID, SERIAL_NUMBER


class StubOrderSender:
    """Records sent orders and returns their orderId, per api-contracts.md."""

    def __init__(self) -> None:
        self.sent: list[Mapping[str, Any]] = []

    def send_order(self, order: Mapping[str, Any]) -> str:
        self.sent.append(order)
        return str(order["orderId"])


class StubStateSource:
    """Returns one pre-loaded State payload (or None to simulate a timeout)."""

    def __init__(self, state: dict[str, Any] | None) -> None:
        self._state = state

    def wait_for_state(self, timeout_s: float) -> dict[str, Any] | None:
        return self._state


def _t01_order() -> dict[str, Any]:
    return build_t01_order(MANUFACTURER, SERIAL_NUMBER, order_id=ORDER_ID)


def test_passes_when_state_is_valid_and_reflects_order_id(valid_state: dict[str, Any]) -> None:
    sender = StubOrderSender()
    result = run_t01(_t01_order(), sender, StubStateSource(valid_state))
    assert result.passed
    assert result.failures == ()
    assert result.order_id == ORDER_ID
    assert len(sender.sent) == 1


def test_fails_without_sending_when_order_is_invalid(valid_state: dict[str, Any]) -> None:
    order = _t01_order()
    del order["nodes"]
    sender = StubOrderSender()
    result = run_t01(order, sender, StubStateSource(valid_state))
    assert not result.passed
    assert sender.sent == []  # invalid order must not go on the wire
    assert any("schema validation" in failure for failure in result.failures)


def test_fails_on_state_timeout() -> None:
    result = run_t01(_t01_order(), StubOrderSender(), StubStateSource(None), state_timeout_s=0.01)
    assert not result.passed
    assert result.state_validation is None
    assert any("no State message" in failure for failure in result.failures)


def test_fails_when_state_is_schema_invalid(valid_state: dict[str, Any]) -> None:
    del valid_state["safetyState"]
    result = run_t01(_t01_order(), StubOrderSender(), StubStateSource(valid_state))
    assert not result.passed
    assert any("safetyState" in failure for failure in result.failures)


def test_fails_when_state_has_stale_order_id(valid_state: dict[str, Any]) -> None:
    valid_state["orderId"] = "some-older-order"
    result = run_t01(_t01_order(), StubOrderSender(), StubStateSource(valid_state))
    assert not result.passed
    assert any("does not reflect the new orderId" in failure for failure in result.failures)


def test_fails_when_state_reports_errors(valid_state: dict[str, Any]) -> None:
    valid_state["errors"] = [
        {"errorType": "orderError", "errorLevel": "WARNING"}
    ]
    result = run_t01(_t01_order(), StubOrderSender(), StubStateSource(valid_state))
    assert not result.passed
    assert any("State reports errors" in failure for failure in result.failures)


def test_build_t01_order_generates_unique_order_ids() -> None:
    first = build_t01_order(MANUFACTURER, SERIAL_NUMBER)
    second = build_t01_order(MANUFACTURER, SERIAL_NUMBER)
    assert first["orderId"] != second["orderId"]


def test_build_t01_order_includes_nav_goal_position_for_live_adapter() -> None:
    order = _t01_order()
    node_position = order["nodes"][0]["nodePosition"]
    assert node_position == {
        "x": -3.0,
        "y": -2.0,
        "theta": 0.0,
        "mapId": "map",
    }
