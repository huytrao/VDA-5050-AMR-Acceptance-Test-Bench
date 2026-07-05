"""Tests for scenario_runner.mission_runner (T03, T05, T06)."""

from datetime import datetime, timedelta, timezone

import pytest

from scenario_runner.mission_runner import (
    BLOCKED_PATH_ERROR_TYPE,
    evaluate_blocked_path,
    evaluate_normal_mission,
    validate_connection_recovery,
)

ROUTE = ["A", "B", "C"]


def _time(seconds_offset: float) -> datetime:
    return datetime(2026, 7, 5, tzinfo=timezone.utc) + timedelta(seconds=seconds_offset)


# --- T05: evaluate_normal_mission -------------------------------------------------


def test_normal_mission_passes_when_route_fully_consumed_with_no_errors() -> None:
    states = [
        {"nodeStates": [{"nodeId": "B"}, {"nodeId": "C"}], "edgeStates": []},
        {"nodeStates": [], "edgeStates": []},
    ]
    result = evaluate_normal_mission(ROUTE, states)
    assert result.valid is True
    assert result.errors == []


def test_normal_mission_fails_when_pending_node_states_remain() -> None:
    states = [{"nodeStates": [{"nodeId": "C"}], "edgeStates": []}]
    result = evaluate_normal_mission(ROUTE, states)
    assert result.valid is False
    assert "pending nodeState" in result.errors[0]


def test_normal_mission_fails_when_any_state_reports_errors() -> None:
    states = [
        {"nodeStates": [], "edgeStates": [], "errors": []},
        {"nodeStates": [], "edgeStates": [], "errors": [{"errorType": "x", "errorLevel": "FATAL"}]},
    ]
    result = evaluate_normal_mission(ROUTE, states)
    assert result.valid is False
    assert "reported non-empty" in result.errors[0]


def test_normal_mission_raises_on_empty_route() -> None:
    with pytest.raises(ValueError, match="route must name"):
        evaluate_normal_mission([], [{"nodeStates": []}])


def test_normal_mission_fails_on_no_states_observed() -> None:
    result = evaluate_normal_mission(ROUTE, [])
    assert result.valid is False
    assert "No State message observed" in result.errors[0]


# --- T06: evaluate_blocked_path ----------------------------------------------------


def test_blocked_path_passes_with_no_collision_and_blocked_signal() -> None:
    states = [{"errors": [{"errorType": BLOCKED_PATH_ERROR_TYPE, "errorLevel": "WARNING"}]}]
    result = evaluate_blocked_path(collision_count=0, states=states)
    assert result.valid is True
    assert result.errors == []


def test_blocked_path_fails_on_any_collision() -> None:
    states = [{"errors": [{"errorType": BLOCKED_PATH_ERROR_TYPE, "errorLevel": "WARNING"}]}]
    result = evaluate_blocked_path(collision_count=1, states=states)
    assert result.valid is False
    assert "collision_count=1" in result.errors[0]


def test_blocked_path_fails_when_no_blocked_signal_reported() -> None:
    states = [{"errors": []}]
    result = evaluate_blocked_path(collision_count=0, states=states)
    assert result.valid is False
    assert "blocked/replanning signal" in result.errors[0]


def test_blocked_path_fails_when_no_states_observed() -> None:
    result = evaluate_blocked_path(collision_count=0, states=[])
    assert result.valid is False
    assert any("No State message" in error for error in result.errors)


# --- T03: validate_connection_recovery ---------------------------------------------


def test_connection_recovery_passes_within_threshold() -> None:
    result = validate_connection_recovery(
        disconnect_at=_time(0),
        recover_by=_time(8),
        connection_states=[
            {"connectionState": "CONNECTION_BROKEN"},
            {"connectionState": "ONLINE"},
        ],
    )
    assert result.valid is True
    assert result.errors == []


def test_connection_recovery_fails_when_over_threshold() -> None:
    result = validate_connection_recovery(
        disconnect_at=_time(0),
        recover_by=_time(18.2),
        connection_states=[
            {"connectionState": "CONNECTION_BROKEN"},
            {"connectionState": "ONLINE"},
        ],
    )
    assert result.valid is False
    assert "exceeds threshold" in result.errors[0]


def test_connection_recovery_fails_when_never_reports_broken() -> None:
    result = validate_connection_recovery(
        disconnect_at=_time(0),
        recover_by=_time(5),
        connection_states=[{"connectionState": "ONLINE"}],
    )
    assert result.valid is False
    assert any("CONNECTION_BROKEN" in error for error in result.errors)


def test_connection_recovery_fails_when_last_state_not_online() -> None:
    result = validate_connection_recovery(
        disconnect_at=_time(0),
        recover_by=_time(5),
        connection_states=[{"connectionState": "CONNECTION_BROKEN"}],
    )
    assert result.valid is False
    assert any("not ONLINE" in error for error in result.errors)


def test_connection_recovery_raises_when_recover_by_not_after_disconnect() -> None:
    with pytest.raises(ValueError, match="must be after"):
        validate_connection_recovery(
            disconnect_at=_time(5),
            recover_by=_time(5),
            connection_states=[{"connectionState": "ONLINE"}],
        )
