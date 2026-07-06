"""Unit tests for scenario_runner.run_suite.

Tests focus on the orchestration logic of _InstrumentedBackend and the CLI
argument parsing. They use mocked MQTT collectors to avoid needing a live
broker.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from scenario_runner.gate_checks import (
    CHECK_COLLISION_COUNT,
    CHECK_CONNECTION_SCHEMA_VALID,
    CHECK_FACTSHEET_AVAILABLE,
    CHECK_MISSION_COMPLETED,
    CHECK_ORDER_SCHEMA_VALID,
    CHECK_RECONNECT_TIME_SECONDS,
    CHECK_STALE_ORDER_REJECTED,
    CHECK_STATE_SCHEMA_VALID,
    ScenarioCheck,
)
from scenario_runner.run_suite import (
    _InstrumentedBackend,
    _MqttOutageDriver,
    _MqttCollector,
    _latest_state_with_order_identity,
    main,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


def _make_valid_state(order_id: str = "ord-1", order_update_id: int = 0) -> dict[str, Any]:
    return {
        "headerId": 1,
        "timestamp": "2026-07-06T00:00:00.000Z",
        "version": "3.0.0",
        "manufacturer": "vinrobotics_sim",
        "serialNumber": "AMR-SIM-001",
        "orderId": order_id,
        "orderUpdateId": order_update_id,
        "lastNodeId": "node_a",
        "lastNodeSequenceId": 0,
        "nodeStates": [],
        "edgeStates": [],
        "mobileRobotPosition": {
            "x": 0.0,
            "y": 0.0,
            "theta": 0.0,
            "mapId": "warehouse_map",
            "localized": True,
        },
        "driving": False,
        "paused": False,
        "newBaseRequest": False,
        "distanceSinceLastNode": 0.0,
        "actionStates": [],
        "operatingMode": "AUTOMATIC",
        "instantActionStates": [],
        "powerSupply": {"stateOfCharge": 80.0, "charging": False},
        "errors": [],
        "safetyState": {"activeEmergencyStop": "NONE", "fieldViolation": False},
    }


def _make_collector_with_data(
    states: list | None = None,
    connections: list | None = None,
    factsheet: dict | None = None,
) -> _MqttCollector:
    """Build a collector with pre-populated data (no live connection)."""
    col = MagicMock(spec=_MqttCollector)
    col.states = states if states is not None else [_make_valid_state()]
    col.connections = connections if connections is not None else [{"connectionState": "ONLINE"}]
    col.connection_events = [
        (float(index), payload) for index, payload in enumerate(col.connections)
    ]
    col.factsheet = factsheet
    return col


# ---------------------------------------------------------------------------
# T03 outage/recovery
# ---------------------------------------------------------------------------


def _make_valid_connection(state: str = "ONLINE") -> dict[str, Any]:
    return {
        "headerId": 1,
        "timestamp": "2026-07-06T00:00:00.000Z",
        "version": "3.0.0",
        "manufacturer": "vinrobotics_sim",
        "serialNumber": "AMR-SIM-001",
        "connectionState": state,
    }


def test_run_t03_without_driver_fails_explicitly():
    backend = _make_backend()
    col = _make_collector_with_data(connections=[{"connectionState": "ONLINE"}])
    checks = backend._run_t03(col)
    assert [check.check for check in checks] == [
        CHECK_CONNECTION_SCHEMA_VALID,
        CHECK_RECONNECT_TIME_SECONDS,
    ]
    assert all(check.value is False or check.value == 999.0 for check in checks)
    assert all(any("not configured" in e for e in check.evidence) for check in checks)


def test_run_t03_with_driver_reports_schema_and_reconnect_metric():
    driver = MagicMock()
    driver.run.return_value.connection_payloads = [
        _make_valid_connection("CONNECTION_BROKEN"),
        _make_valid_connection("ONLINE"),
    ]
    driver.run.return_value.reconnect_time_seconds = 2.5
    driver.run.return_value.recovery_errors = ()
    driver.run.return_value.driver_error = None
    backend = _InstrumentedBackend(
        manufacturer="vinrobotics_sim",
        serial_number="AMR-SIM-001",
        t03_outage_driver=driver,
    )
    col = _make_collector_with_data()

    checks = backend._run_t03(col)

    assert checks[0].check == CHECK_CONNECTION_SCHEMA_VALID
    assert checks[0].value is True
    assert checks[1].check == CHECK_RECONNECT_TIME_SECONDS
    assert checks[1].value == 2.5


def test_mqtt_outage_driver_measures_restore_to_online(monkeypatch):
    col = _make_collector_with_data(connections=[])
    monotonic_values = iter([10.0, 10.0])

    def _fake_run(*_args: object, **_kwargs: object) -> MagicMock:
        if not col.connection_events:
            col.connection_events.append((1.0, _make_valid_connection("CONNECTION_BROKEN")))
        else:
            col.connection_events.append((10.2, _make_valid_connection("ONLINE")))
        completed = MagicMock()
        completed.returncode = 0
        completed.stdout = ""
        completed.stderr = ""
        return completed

    monkeypatch.setattr("scenario_runner.run_suite.subprocess.run", _fake_run)
    monkeypatch.setattr("scenario_runner.run_suite.time.sleep", lambda _seconds: None)
    monkeypatch.setattr("scenario_runner.run_suite.time.monotonic", lambda: next(monotonic_values))
    driver = _MqttOutageDriver(
        break_command="break",
        restore_command="restore",
        outage_duration_s=10.0,
        recovery_timeout_s=10.0,
    )

    result = driver.run(col)

    assert result.driver_error is None
    assert result.recovery_errors == ()
    assert result.reconnect_time_seconds == pytest.approx(0.2)


# ---------------------------------------------------------------------------
# _InstrumentedBackend check helpers
# ---------------------------------------------------------------------------


def _make_backend() -> _InstrumentedBackend:
    return _InstrumentedBackend(
        manufacturer="vinrobotics_sim",
        serial_number="AMR-SIM-001",
        host="localhost",
        port=1883,
    )


def test_check_state_schema_valid(tmp_path):
    backend = _make_backend()
    col = _make_collector_with_data(states=[_make_valid_state()])
    check = backend._check_state_schema(col)
    assert check.check == CHECK_STATE_SCHEMA_VALID
    # valid State with all required fields should pass
    assert check.value is True


def test_check_state_schema_no_messages():
    backend = _make_backend()
    col = _make_collector_with_data(states=[])
    check = backend._check_state_schema(col)
    assert check.value is False
    assert any("No State" in e for e in check.evidence)


def test_check_factsheet_none():
    backend = _make_backend()
    col = _make_collector_with_data(factsheet=None)
    check = backend._check_factsheet(col)
    assert check.check == CHECK_FACTSHEET_AVAILABLE
    assert check.value is False


def test_check_mission_completed():
    backend = _make_backend()
    state = _make_valid_state()
    state["nodeStates"] = []
    state["edgeStates"] = []
    state["errors"] = []
    col = _make_collector_with_data(states=[state])
    check = backend._check_mission(col)
    assert check.check == CHECK_MISSION_COMPLETED
    assert check.value is False
    assert any("not executed" in e for e in check.evidence)


def test_check_mission_not_completed():
    backend = _make_backend()
    state = _make_valid_state()
    state["nodeStates"] = [{"nodeId": "node_b", "sequenceId": 2, "released": True}]
    col = _make_collector_with_data(states=[state])
    check = backend._check_mission(col)
    assert check.value is False


def test_check_collision_no_errors():
    backend = _make_backend()
    col = _make_collector_with_data(states=[_make_valid_state()])
    check = backend._check_collision(col)
    assert check.check == CHECK_COLLISION_COUNT
    assert check.value == 1
    assert any("not executed" in e for e in check.evidence)


def test_check_collision_with_errors():
    backend = _make_backend()
    state = _make_valid_state()
    state["errors"] = [{"errorType": "obstacleBlockingPath", "errorLevel": "WARNING"}]
    col = _make_collector_with_data(states=[state])
    check = backend._check_collision(col)
    assert check.value == 1


def test_check_stale_order_no_states():
    backend = _make_backend()
    col = _make_collector_with_data(states=[])
    check = backend._check_stale_order(col)
    assert check.check == CHECK_STALE_ORDER_REJECTED
    assert check.value is False
    assert any("No active State" in e for e in check.evidence)


def test_check_stale_order_sends_newer_then_stale_update(monkeypatch):
    backend = _make_backend()
    col = _make_collector_with_data(states=[_make_valid_state(order_update_id=0)])
    published_updates: list[tuple[str, int]] = []

    def _fake_publish(order_id: str, order_update_id: int) -> None:
        published_updates.append((order_id, order_update_id))
        if order_update_id == 1:
            col.states.append(_make_valid_state(order_id=order_id, order_update_id=1))
        else:
            col.states.append(_make_valid_state(order_id=order_id, order_update_id=1))

    monkeypatch.setattr(backend, "_publish_t07_order_update", _fake_publish)
    monkeypatch.setattr("scenario_runner.run_suite.time.sleep", lambda _seconds: None)

    check = backend._check_stale_order(col)

    assert check.check == CHECK_STALE_ORDER_REJECTED
    assert check.value is True
    assert published_updates == [("ord-1", 1), ("ord-1", 0)]


def test_check_stale_order_fails_when_state_regresses_after_stale(monkeypatch):
    backend = _make_backend()
    col = _make_collector_with_data(states=[_make_valid_state(order_update_id=0)])

    def _fake_publish(order_id: str, order_update_id: int) -> None:
        col.states.append(_make_valid_state(order_id=order_id, order_update_id=order_update_id))

    monkeypatch.setattr(backend, "_publish_t07_order_update", _fake_publish)
    monkeypatch.setattr("scenario_runner.run_suite.time.sleep", lambda _seconds: None)

    check = backend._check_stale_order(col)

    assert check.value is False
    assert any("regressed" in e for e in check.evidence)


def test_latest_state_with_order_identity_skips_empty_order_id():
    states = [
        _make_valid_state(order_id="", order_update_id=3),
        _make_valid_state(order_id="ord-2", order_update_id=4),
    ]
    assert _latest_state_with_order_identity(states) == {
        "orderId": "ord-2",
        "orderUpdateId": 4,
    }


# ---------------------------------------------------------------------------
# CLI argument parsing
# ---------------------------------------------------------------------------


def test_main_exits_2_on_missing_required_args():
    with pytest.raises(SystemExit) as exc_info:
        main(["--manufacturer", "test"])
    assert exc_info.value.code == 2


def test_main_help_exits_0():
    with pytest.raises(SystemExit) as exc_info:
        main(["--help"])
    assert exc_info.value.code == 0


def test_main_returns_2_when_t03_command_pair_is_incomplete():
    result = main(
        [
            "--manufacturer",
            "vinrobotics_sim",
            "--serial-number",
            "AMR-SIM-001",
            "--t03-break-command",
            "docker compose stop mosquitto",
        ]
    )
    assert result == 2
