"""Tests for scenario_runner.validators against the real vendored schemas."""

from typing import Any

from scenario_runner.t01_order_schema_validity import build_t01_order
from scenario_runner.validators import validate_order_schema, validate_state_message

from .conftest import MANUFACTURER, SERIAL_NUMBER


class TestValidateOrderSchema:
    def test_well_formed_order_is_valid(self) -> None:
        order = build_t01_order(MANUFACTURER, SERIAL_NUMBER)
        result = validate_order_schema(order)
        assert result.valid, result.errors
        assert result.message_type == "order"
        assert result.errors == ()

    def test_missing_order_id_is_invalid(self) -> None:
        order = build_t01_order(MANUFACTURER, SERIAL_NUMBER)
        del order["orderId"]
        result = validate_order_schema(order)
        assert not result.valid
        assert any("orderId" in error for error in result.errors)

    def test_malformed_node_is_invalid(self) -> None:
        order = build_t01_order(MANUFACTURER, SERIAL_NUMBER)
        del order["nodes"][0]["sequenceId"]
        result = validate_order_schema(order)
        assert not result.valid
        assert any("sequenceId" in error for error in result.errors)


class TestValidateStateMessage:
    def test_mock_state_is_valid_against_real_schema(self, valid_state: dict[str, Any]) -> None:
        result = validate_state_message(valid_state)
        assert result.valid, result.errors
        assert result.message_type == "state"

    def test_missing_power_supply_is_invalid(self, valid_state: dict[str, Any]) -> None:
        del valid_state["powerSupply"]
        result = validate_state_message(valid_state)
        assert not result.valid
        assert any("powerSupply" in error for error in result.errors)

    def test_bad_operating_mode_is_invalid(self, valid_state: dict[str, Any]) -> None:
        valid_state["operatingMode"] = "WARP_SPEED"
        result = validate_state_message(valid_state)
        assert not result.valid
        assert any("operatingMode" in error or "WARP_SPEED" in error for error in result.errors)
