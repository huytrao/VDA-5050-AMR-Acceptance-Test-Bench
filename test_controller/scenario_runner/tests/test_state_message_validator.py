"""Tests for scenario_runner.state_message_validator (T02)."""

from typing import Any

from scenario_runner.state_message_validator import (
    validate_mission_state_messages,
    validate_state_message,
)

VALID_STATE: dict[str, Any] = {
    "headerId": 0,
    "timestamp": "2026-07-05T00:00:00.000Z",
    "version": "3.0.0",
    "manufacturer": "acme",
    "serialNumber": "amr-01",
    "orderId": "order-1",
    "orderUpdateId": 0,
    "lastNodeId": "A",
    "lastNodeSequenceId": 0,
    "nodeStates": [],
    "edgeStates": [],
    "driving": True,
    "actionStates": [],
    "instantActionStates": [],
    "powerSupply": {"stateOfCharge": 80.0, "charging": False},
    "operatingMode": "AUTOMATIC",
    "errors": [],
    "safetyState": {"activeEmergencyStop": "NONE", "fieldViolation": False},
}


def _state(**overrides: Any) -> dict[str, Any]:
    state = dict(VALID_STATE)
    state.update(overrides)
    return state


def test_valid_state_message_passes() -> None:
    result = validate_state_message(VALID_STATE)
    assert result.valid is True
    assert result.errors == []


def test_state_missing_power_supply_fails() -> None:
    incomplete = {key: value for key, value in VALID_STATE.items() if key != "powerSupply"}
    result = validate_state_message(incomplete)
    assert result.valid is False
    assert result.errors


def test_state_with_invalid_operating_mode_enum_fails() -> None:
    result = validate_state_message(_state(operatingMode="NOT_A_MODE"))
    assert result.valid is False
    assert any("operatingMode" in error for error in result.errors)


def test_mission_passes_when_every_state_is_valid() -> None:
    states = [_state(headerId=0), _state(headerId=1), _state(headerId=2)]
    result = validate_mission_state_messages(states)
    assert result.valid is True
    assert result.errors == []


def test_mission_fails_when_any_state_is_invalid() -> None:
    bad_state = {key: value for key, value in VALID_STATE.items() if key != "safetyState"}
    bad_state["headerId"] = 1
    states = [_state(headerId=0), bad_state, _state(headerId=2)]
    result = validate_mission_state_messages(states)
    assert result.valid is False
    assert len(result.errors) == 1
    assert "State[1]" in result.errors[0]
    assert "headerId=1" in result.errors[0]


def test_mission_fails_on_no_states_observed() -> None:
    result = validate_mission_state_messages([])
    assert result.valid is False
    assert "No State message observed" in result.errors[0]
