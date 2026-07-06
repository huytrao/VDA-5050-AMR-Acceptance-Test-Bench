"""Tests for scenario_runner.connection_validator."""

from scenario_runner.connection_validator import (
    validate_connection_message,
    validate_connection_messages,
)


def _valid_connection(state: str = "ONLINE") -> dict[str, object]:
    return {
        "headerId": 1,
        "timestamp": "2026-07-06T00:00:00.000Z",
        "version": "3.0.0",
        "manufacturer": "vinrobotics_sim",
        "serialNumber": "AMR-SIM-001",
        "connectionState": state,
    }


def test_validate_connection_message_accepts_schema_valid_payload() -> None:
    result = validate_connection_message(_valid_connection("CONNECTION_BROKEN"))
    assert result.valid is True
    assert result.errors == []


def test_validate_connection_message_rejects_missing_state() -> None:
    payload = _valid_connection()
    del payload["connectionState"]

    result = validate_connection_message(payload)

    assert result.valid is False
    assert any("connectionState" in error for error in result.errors)


def test_validate_connection_messages_requires_observed_payloads() -> None:
    result = validate_connection_messages([])
    assert result.valid is False
    assert result.errors == ["No Connection message observed during the T03 outage/recovery window"]
