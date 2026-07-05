"""Tests for scenario_runner.stale_order_validator (T07)."""

import pytest

from scenario_runner.stale_order_validator import validate_stale_order_rejected


def _state(order_update_id: int) -> dict:
    return {"orderId": "order-1", "orderUpdateId": order_update_id}


def test_robot_staying_on_newer_update_passes() -> None:
    result = validate_stale_order_rejected(
        last_applied_update_id=2,
        stale_update_id=0,
        states_after_stale_resend=[_state(2), _state(2), _state(3)],
    )
    assert result.valid is True
    assert result.errors == []


def test_robot_regressing_to_stale_update_fails() -> None:
    result = validate_stale_order_rejected(
        last_applied_update_id=2,
        stale_update_id=0,
        states_after_stale_resend=[_state(2), _state(0)],
    )
    assert result.valid is False
    assert "regressed" in result.errors[0]


def test_no_state_observed_fails() -> None:
    result = validate_stale_order_rejected(
        last_applied_update_id=2,
        stale_update_id=0,
        states_after_stale_resend=[],
    )
    assert result.valid is False
    assert "No State message" in result.errors[0]


def test_stale_update_id_not_below_last_applied_raises_value_error() -> None:
    with pytest.raises(ValueError, match="must be below"):
        validate_stale_order_rejected(
            last_applied_update_id=2,
            stale_update_id=2,
            states_after_stale_resend=[_state(2)],
        )
