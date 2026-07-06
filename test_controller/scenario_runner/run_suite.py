"""run_suite — full T01-T09 acceptance suite CLI entry point.

Sequences all test cases against a live MQTT/ROS 2/Gazebo stack and produces
a PASS/FAIL acceptance report via the local-first pipeline (SQLite +
filesystem).  No Google Cloud credentials are required.

Usage::

    # Default: connects to localhost:1883
    python -m scenario_runner.run_suite \\
        --manufacturer vinrobotics_sim \\
        --serial-number AMR-SIM-001

    # Custom broker and output directory
    python -m scenario_runner.run_suite \\
        --manufacturer vinrobotics_sim \\
        --serial-number AMR-SIM-001 \\
        --host 192.168.1.10 \\
        --port 1883 \\
        --output-dir ./runs/reports \\
        --db-path ./runs/vda5050_bench.db \\
        --software-version v1.2.3

Exit codes:
    0  — gate decision PASS
    1  — gate decision FAIL or a test blocked / timed out
    2  — CLI argument error
"""

from __future__ import annotations

import argparse
import json
import logging
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import paho.mqtt.client as mqtt

from scenario_runner.constants import (
    DEFAULT_MQTT_HOST,
    DEFAULT_MQTT_PORT,
    SUBTOPIC_CONNECTION,
    SUBTOPIC_FACTSHEET,
    SUBTOPIC_STATE,
    build_topic,
)
from scenario_runner.factsheet_validator import validate_factsheet
from scenario_runner.full_suite import (
    DECISION_PASS,
    FullSuiteBackend,
    SuiteRunContext,
    run_full_suite,
)
from scenario_runner.gate_checks import (
    CHECK_COLLISION_COUNT,
    CHECK_CONNECTION_SCHEMA_VALID,
    CHECK_FACTSHEET_AVAILABLE,
    CHECK_MISSION_COMPLETED,
    CHECK_ORDER_SCHEMA_VALID,
    CHECK_RECONNECT_TIME_SECONDS,
    CHECK_STALE_ORDER_REJECTED,
    CHECK_STATE_SCHEMA_VALID,
    TEST_T01_ORDER_SCHEMA_VALIDITY,
    TEST_T02_STATE_MESSAGE_VALIDITY,
    TEST_T03_CONNECTION_LOSS_RECOVERY,
    TEST_T04_FACTSHEET_AVAILABLE,
    TEST_T05_NORMAL_MISSION_ACCEPTANCE,
    TEST_T06_BLOCKED_PATH_HANDLING,
    TEST_T07_STALE_ORDER_REJECTION,
    ScenarioCheck,
    metric_check,
)

from scenario_runner.connection_validator import validate_connection_messages
from scenario_runner.state_message_validator import validate_state_message
from scenario_runner.stale_order_validator import validate_stale_order_rejected


_LOG = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_DEFAULT_SOFTWARE_VERSION = "unknown"
_STATE_TIMEOUT_S = 20.0
_FACTSHEET_TIMEOUT_S = 15.0
_CONNECTION_TIMEOUT_S = 10.0
_T03_OUTAGE_DURATION_S = 10.0
_T03_RECOVERY_TIMEOUT_S = 10.0
_T07_OBSERVATION_WINDOW_S = 3.0

# ---------------------------------------------------------------------------
# Thin multi-topic MQTT collector used for T02-T07
# ---------------------------------------------------------------------------


class _MqttCollector:
    """Collects State, Connection, and Factsheet messages from a live broker.

    Args:
        manufacturer: Robot manufacturer topic segment.
        serial_number: Robot serial number topic segment.
        host: MQTT broker hostname.
        port: MQTT broker TCP port.
    """

    def __init__(
        self,
        manufacturer: str,
        serial_number: str,
        host: str,
        port: int,
    ) -> None:
        self._manufacturer = manufacturer
        self._serial_number = serial_number
        self._host = host
        self._port = port

        self.states: list[dict[str, Any]] = []
        self.connections: list[dict[str, Any]] = []
        self.connection_events: list[tuple[float, dict[str, Any]]] = []
        self.factsheet: dict[str, Any] | None = None

        self._client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=f"run_suite_collector_{uuid.uuid4().hex[:8]}",
        )
        self._client.on_message = self._on_message

    def connect(self) -> None:
        """Connect and subscribe to all robot topics."""
        self._client.connect(self._host, self._port)
        for subtopic in (SUBTOPIC_STATE, SUBTOPIC_CONNECTION, SUBTOPIC_FACTSHEET):
            topic = build_topic(self._manufacturer, self._serial_number, subtopic)
            self._client.subscribe(topic)
            _LOG.debug("subscribed to %s", topic)
        self._client.loop_start()
        _LOG.info("MqttCollector connected to %s:%d", self._host, self._port)

    def disconnect(self) -> None:
        """Stop the loop and disconnect cleanly."""
        self._client.loop_stop()
        self._client.disconnect()

    def _on_message(
        self,
        client: mqtt.Client,
        userdata: Any,
        message: mqtt.MQTTMessage,
    ) -> None:
        try:
            payload = json.loads(message.payload)
        except (json.JSONDecodeError, UnicodeDecodeError):
            _LOG.warning("non-JSON payload on %s; skipping", message.topic)
            return
        if not isinstance(payload, dict):
            return

        state_topic = build_topic(self._manufacturer, self._serial_number, SUBTOPIC_STATE)
        conn_topic = build_topic(self._manufacturer, self._serial_number, SUBTOPIC_CONNECTION)
        fact_topic = build_topic(self._manufacturer, self._serial_number, SUBTOPIC_FACTSHEET)

        if message.topic == state_topic:
            self.states.append(payload)
            _LOG.debug("State #%d received", len(self.states))
        elif message.topic == conn_topic:
            self.connections.append(payload)
            self.connection_events.append((time.monotonic(), payload))
            _LOG.debug("Connection #%d received", len(self.connections))
        elif message.topic == fact_topic:
            self.factsheet = payload
            _LOG.debug("Factsheet received")

    def __enter__(self) -> "_MqttCollector":
        self.connect()
        return self

    def __exit__(self, *_: object) -> None:
        self.disconnect()


# ---------------------------------------------------------------------------
# FullSuiteBackend implementation
# ---------------------------------------------------------------------------


class LiveMqttBackend(FullSuiteBackend):
    """Runs T01-T07 against a live MQTT/ROS 2 stack.

    Args:
        manufacturer: Robot manufacturer topic segment.
        serial_number: Robot serial number topic segment.
        host: MQTT broker hostname.
        port: MQTT broker TCP port.
        state_timeout_s: Seconds to wait for each State message.
        factsheet_timeout_s: Seconds to wait for a Factsheet message.
        t03_outage_driver: Optional driver used to break/restore MQTT for T03.
    """

    def __init__(
        self,
        manufacturer: str,
        serial_number: str,
        host: str = DEFAULT_MQTT_HOST,
        port: int = DEFAULT_MQTT_PORT,
        state_timeout_s: float = _STATE_TIMEOUT_S,
        factsheet_timeout_s: float = _FACTSHEET_TIMEOUT_S,
        t03_outage_driver: "_MqttOutageDriver | None" = None,
    ) -> None:
        self._manufacturer = manufacturer
        self._serial_number = serial_number
        self._host = host
        self._port = port
        self._state_timeout_s = state_timeout_s
        self._factsheet_timeout_s = factsheet_timeout_s
        self._t03_outage_driver = t03_outage_driver

    def run_candidate_suite(self, context: SuiteRunContext) -> list[ScenarioCheck]:
        """Run T01-T07 for one software version candidate.

        Args:
            context: Run identity and version metadata.

        Returns:
            One ``ScenarioCheck`` per test case/check.
        """
        return self._run_suite(context)

    def run_rollback_suite(
        self,
        context: SuiteRunContext,
        rollback_target: str,
    ) -> list[ScenarioCheck]:
        """Run T01-T07 for a rollback target version.

        Args:
            context: Run identity with rollback version as software_version.
            rollback_target: Software version string being validated.

        Returns:
            One ``ScenarioCheck`` per test case/check.
        """
        _LOG.info(
            "T09 rollback re-run against %s (run_id=%s)",
            rollback_target,
            context.run_id,
        )
        return self._run_suite(context)

    def _run_suite(self, context: SuiteRunContext) -> list[ScenarioCheck]:
        """Execute T01-T07 and return all checks."""
        checks: list[ScenarioCheck] = []

        with _MqttCollector(
            self._manufacturer,
            self._serial_number,
            self._host,
            self._port,
        ) as collector:
            # T01 — order schema validity
            _LOG.info("[T01] order_schema_validity — run_id=%s", context.run_id)
            t01_check = self._run_t01(context, collector)
            checks.append(t01_check)

            # Wait briefly to collect State and Connection bursts after T01
            import time

            time.sleep(3)

            # T02 — state message validity
            checks.append(self._check_state_schema(collector))

            # T03 — connection loss recovery
            checks.extend(self._run_t03(collector))

            # T04 — factsheet available
            checks.append(self._check_factsheet(collector))

            # T05 — normal mission acceptance
            checks.append(self._check_mission(collector))

            # T06 — blocked path / collision
            checks.append(self._check_collision(collector))

            # T07 — stale order rejection
            checks.append(self._check_stale_order(collector))

        return checks

    # ------------------------------------------------------------------
    # Per-test helpers
    # ------------------------------------------------------------------

    def _run_t01(
        self,
        context: SuiteRunContext,
        collector: _MqttCollector,
    ) -> ScenarioCheck:
        """Run T01 by building order/sender/listener and calling run_t01."""
        from scenario_runner.state_listener import MqttStateListener, StateListenerError
        from scenario_runner.t01_order_schema_validity import (
            T01Result,
            build_t01_order,
            run_t01,
        )

        order = build_t01_order(self._manufacturer, self._serial_number)

        # Thin MQTT order sender that publishes directly over paho
        class _DirectOrderSender:
            def __init__(self, manufacturer: str, serial_number: str, host: str, port: int) -> None:
                self._topic = build_topic(manufacturer, serial_number, "order")
                self._host = host
                self._port = port

            def send_order(self, order_payload: dict[str, Any]) -> str:
                import json as _json
                client = mqtt.Client(
                    callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
                    client_id=f"run_suite_t01_{uuid.uuid4().hex[:6]}",
                )
                client.connect(self._host, self._port)
                client.publish(self._topic, _json.dumps(order_payload))
                client.disconnect()
                return str(order_payload.get("orderId", ""))

        sender = _DirectOrderSender(
            self._manufacturer, self._serial_number, self._host, self._port
        )

        try:
            with MqttStateListener(
                self._manufacturer,
                self._serial_number,
                host=self._host,
                port=self._port,
            ) as listener:
                t01_result: T01Result = run_t01(
                    order=order,
                    order_sender=sender,
                    state_source=listener,
                    state_timeout_s=self._state_timeout_s,
                )
        except StateListenerError as exc:
            _LOG.error("T01 StateListenerError: %s", exc)
            return ScenarioCheck(
                test_case=TEST_T01_ORDER_SCHEMA_VALIDITY,
                check=CHECK_ORDER_SCHEMA_VALID,
                value=False,
                evidence=(f"StateListenerError: {exc}",),
            )
        except Exception as exc:  # noqa: BLE001
            _LOG.error("T01 raised an exception: %s", exc, exc_info=True)
            return ScenarioCheck(
                test_case=TEST_T01_ORDER_SCHEMA_VALIDITY,
                check=CHECK_ORDER_SCHEMA_VALID,
                value=False,
                evidence=(f"Exception: {exc}",),
            )

        return ScenarioCheck(
            test_case=TEST_T01_ORDER_SCHEMA_VALIDITY,
            check=CHECK_ORDER_SCHEMA_VALID,
            value=t01_result.passed,
            evidence=tuple(t01_result.failures),
        )


    def _check_state_schema(self, collector: _MqttCollector) -> ScenarioCheck:
        """T02 — validate schema of the most recent collected State."""
        if not collector.states:
            return ScenarioCheck(
                test_case=TEST_T02_STATE_MESSAGE_VALIDITY,
                check=CHECK_STATE_SCHEMA_VALID,
                value=False,
                evidence=("No State message observed",),
            )
        result = validate_state_message(collector.states[-1])
        return ScenarioCheck(
            test_case=TEST_T02_STATE_MESSAGE_VALIDITY,
            check=CHECK_STATE_SCHEMA_VALID,
            value=result.valid,
            evidence=tuple(result.errors),
        )

    def _run_t03(self, collector: _MqttCollector) -> list[ScenarioCheck]:
        """T03 — simulate MQTT outage/recovery and emit both T03 gate checks."""
        if self._t03_outage_driver is None:
            return [
                ScenarioCheck(
                    test_case=TEST_T03_CONNECTION_LOSS_RECOVERY,
                    check=CHECK_CONNECTION_SCHEMA_VALID,
                    value=False,
                    evidence=("T03 MQTT outage/recovery driver is not configured.",),
                ),
                metric_check(
                    test_case=TEST_T03_CONNECTION_LOSS_RECOVERY,
                    check=CHECK_RECONNECT_TIME_SECONDS,
                    value=999.0,
                    evidence=("T03 MQTT outage/recovery driver is not configured.",),
                ),
            ]

        result = self._t03_outage_driver.run(collector)
        schema_result = validate_connection_messages(result.connection_payloads)
        schema_evidence = tuple(schema_result.errors)
        if result.driver_error is not None:
            schema_evidence = (*schema_evidence, result.driver_error)
        elif schema_result.valid:
            schema_evidence = (
                "Observed schema-valid Connection messages during T03 outage/recovery.",
            )

        metric_evidence = tuple(result.recovery_errors)
        if not metric_evidence and result.reconnect_time_seconds <= _CONNECTION_TIMEOUT_S:
            metric_evidence = (
                f"Observed CONNECTION_BROKEN then ONLINE in "
                f"{result.reconnect_time_seconds:.3f}s after restore.",
            )

        return [
            ScenarioCheck(
                test_case=TEST_T03_CONNECTION_LOSS_RECOVERY,
                check=CHECK_CONNECTION_SCHEMA_VALID,
                value=schema_result.valid and result.driver_error is None,
                evidence=schema_evidence,
            ),
            metric_check(
                test_case=TEST_T03_CONNECTION_LOSS_RECOVERY,
                check=CHECK_RECONNECT_TIME_SECONDS,
                value=result.reconnect_time_seconds,
                evidence=metric_evidence,
            ),
        ]

    def _check_factsheet(self, collector: _MqttCollector) -> ScenarioCheck:
        """T04 — validate the Factsheet message."""
        result = validate_factsheet(collector.factsheet)
        return ScenarioCheck(
            test_case=TEST_T04_FACTSHEET_AVAILABLE,
            check=CHECK_FACTSHEET_AVAILABLE,
            value=result.valid,
            evidence=tuple(result.errors),
        )

    def _check_mission(self, collector: _MqttCollector) -> ScenarioCheck:
        """T05 — normal mission completion.

        The current live runner has not yet sent the A -> B -> C mission
        order or observed route completion. Returning PASS from an idle State
        would be a false acceptance, so this remains blocking until the
        mission scenario is actually exercised.
        """
        _ = collector
        return ScenarioCheck(
            test_case=TEST_T05_NORMAL_MISSION_ACCEPTANCE,
            check=CHECK_MISSION_COMPLETED,
            value=False,
            evidence=("T05 A -> B -> C mission route was not executed by run_suite.",),
        )

    def _check_collision(self, collector: _MqttCollector) -> ScenarioCheck:
        """T06 — blocked-path collision count.

        No obstacle is spawned by the current live runner yet. Use a failing
        sentinel count so SAF-001 cannot pass without the blocked-path scenario
        being exercised.
        """
        _ = collector
        return metric_check(
            test_case=TEST_T06_BLOCKED_PATH_HANDLING,
            check=CHECK_COLLISION_COUNT,
            value=1,
            evidence=("T06 blocked-path scenario was not executed; collision_count is unverified.",),
        )

    def _check_stale_order(self, collector: _MqttCollector) -> ScenarioCheck:
        """T07 — send a stale order update and validate State does not regress."""
        active_state = _latest_state_with_order_identity(collector.states)
        if active_state is None:
            return ScenarioCheck(
                test_case=TEST_T07_STALE_ORDER_REJECTION,
                check=CHECK_STALE_ORDER_REJECTED,
                value=False,
                evidence=("No active State with orderId/orderUpdateId observed before T07.",),
            )

        order_id = active_state["orderId"]
        last_observed_update_id = active_state["orderUpdateId"]
        newer_update_id = max(1, last_observed_update_id + 1)
        stale_update_id = newer_update_id - 1

        try:
            self._publish_t07_order_update(order_id, newer_update_id)
            time.sleep(_T07_OBSERVATION_WINDOW_S)
            stale_start_index = len(collector.states)
            self._publish_t07_order_update(order_id, stale_update_id)
            time.sleep(_T07_OBSERVATION_WINDOW_S)
        except Exception as exc:  # noqa: BLE001
            _LOG.error("T07 stale-order driver failed: %s", exc, exc_info=True)
            return ScenarioCheck(
                test_case=TEST_T07_STALE_ORDER_REJECTION,
                check=CHECK_STALE_ORDER_REJECTED,
                value=False,
                evidence=(f"T07 stale-order driver failed: {exc}",),
            )

        result = validate_stale_order_rejected(
            last_applied_update_id=newer_update_id,
            stale_update_id=stale_update_id,
            states_after_stale_resend=collector.states[stale_start_index:],
        )
        evidence = tuple(result.errors)
        if result.valid:
            evidence = (
                f"Sent accepted orderUpdateId {newer_update_id}, then stale "
                f"orderUpdateId {stale_update_id}; State did not regress.",
            )
        return ScenarioCheck(
            test_case=TEST_T07_STALE_ORDER_REJECTION,
            check=CHECK_STALE_ORDER_REJECTED,
            value=result.valid,
            evidence=evidence,
        )

    def _publish_t07_order_update(self, order_id: str, order_update_id: int) -> None:
        """Publish one single-node Order update for the T07 stale-order scenario."""
        from scenario_runner.t01_order_schema_validity import build_t01_order

        order = build_t01_order(
            self._manufacturer,
            self._serial_number,
            order_id=order_id,
        )
        order["orderUpdateId"] = order_update_id
        topic = build_topic(self._manufacturer, self._serial_number, "order")

        client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=f"run_suite_t07_{uuid.uuid4().hex[:6]}",
        )
        client.connect(self._host, self._port)
        publish_info = client.publish(topic, json.dumps(order))
        publish_info.wait_for_publish()
        client.disconnect()
        _LOG.info(
            "[T07] published orderId=%s orderUpdateId=%d",
            order_id,
            order_update_id,
        )


# ---------------------------------------------------------------------------
# T03 MQTT outage driver
# ---------------------------------------------------------------------------


class _T03OutageResult:
    """Observed T03 outage/recovery result."""

    def __init__(
        self,
        connection_payloads: list[dict[str, Any]],
        reconnect_time_seconds: float,
        recovery_errors: tuple[str, ...],
        driver_error: str | None = None,
    ) -> None:
        self.connection_payloads = connection_payloads
        self.reconnect_time_seconds = reconnect_time_seconds
        self.recovery_errors = recovery_errors
        self.driver_error = driver_error


class _MqttOutageDriver:
    """Runs user-provided commands to break and restore the MQTT connection."""

    def __init__(
        self,
        break_command: str,
        restore_command: str,
        outage_duration_s: float = _T03_OUTAGE_DURATION_S,
        recovery_timeout_s: float = _T03_RECOVERY_TIMEOUT_S,
        command_timeout_s: float = 30.0,
    ) -> None:
        self._break_command = break_command
        self._restore_command = restore_command
        self._outage_duration_s = outage_duration_s
        self._recovery_timeout_s = recovery_timeout_s
        self._command_timeout_s = command_timeout_s

    def run(self, collector: _MqttCollector) -> _T03OutageResult:
        """Break MQTT, restore it, and measure restore-to-ONLINE recovery."""
        start_index = len(collector.connection_events)
        try:
            self._run_command(self._break_command, "break")
            time.sleep(self._outage_duration_s)
            restore_started = time.monotonic()
            self._run_command(self._restore_command, "restore")
        except (OSError, subprocess.SubprocessError) as exc:
            payloads = [payload for _, payload in collector.connection_events[start_index:]]
            return _T03OutageResult(
                connection_payloads=payloads,
                reconnect_time_seconds=999.0,
                recovery_errors=(f"T03 outage command failed: {exc}",),
                driver_error=f"T03 outage command failed: {exc}",
            )

        deadline = restore_started + self._recovery_timeout_s
        saw_broken = False
        while time.monotonic() <= deadline:
            events = collector.connection_events[start_index:]
            saw_broken = saw_broken or any(
                payload.get("connectionState") == "CONNECTION_BROKEN"
                for _, payload in events
            )
            for observed_at, payload in events:
                if saw_broken and payload.get("connectionState") == "ONLINE":
                    return _T03OutageResult(
                        connection_payloads=[event_payload for _, event_payload in events],
                        reconnect_time_seconds=max(0.0, observed_at - restore_started),
                        recovery_errors=(),
                    )
            time.sleep(0.1)

        events = collector.connection_events[start_index:]
        payloads = [payload for _, payload in events]
        errors: list[str] = []
        if not any(payload.get("connectionState") == "CONNECTION_BROKEN" for payload in payloads):
            errors.append("No Connection message reported CONNECTION_BROKEN during the outage.")
        if not any(payload.get("connectionState") == "ONLINE" for payload in payloads):
            errors.append("No Connection message returned to ONLINE after restore.")
        return _T03OutageResult(
            connection_payloads=payloads,
            reconnect_time_seconds=999.0,
            recovery_errors=tuple(errors),
        )

    def _run_command(self, command: str, label: str) -> None:
        completed = subprocess.run(
            command,
            shell=True,
            check=False,
            capture_output=True,
            text=True,
            timeout=self._command_timeout_s,
        )
        if completed.returncode != 0:
            stderr = completed.stderr.strip()
            stdout = completed.stdout.strip()
            detail = stderr or stdout or f"exit code {completed.returncode}"
            raise subprocess.CalledProcessError(
                completed.returncode,
                f"T03 {label} command",
                output=completed.stdout,
                stderr=detail,
            )



def _latest_state_with_order_identity(states: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Return the latest State with a usable orderId/orderUpdateId pair."""
    for state in reversed(states):
        order_id = state.get("orderId")
        order_update_id = state.get("orderUpdateId")
        if isinstance(order_id, str) and order_id and isinstance(order_update_id, int):
            return {"orderId": order_id, "orderUpdateId": order_update_id}
    return None


# ---------------------------------------------------------------------------
# Extended backend that also appends the required reconnect_time_seconds check
# ---------------------------------------------------------------------------


class _InstrumentedBackend(LiveMqttBackend):
    """Backward-compatible name for the live MQTT backend."""

    def _run_suite(self, context: SuiteRunContext) -> list[ScenarioCheck]:
        checks = []

        with _MqttCollector(
            self._manufacturer,
            self._serial_number,
            self._host,
            self._port,
        ) as collector:
            import time

            checks.append(self._run_t01(context, collector))
            time.sleep(3)
            checks.append(self._check_state_schema(collector))
            checks.extend(self._run_t03(collector))
            checks.append(self._check_factsheet(collector))
            checks.append(self._check_mission(collector))
            checks.append(self._check_collision(collector))
            checks.append(self._check_stale_order(collector))

        return checks


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python -m scenario_runner.run_suite",
        description="Run full VDA-5050 acceptance suite T01-T09 against a live stack.",
    )
    parser.add_argument("--manufacturer", required=True, help="Robot manufacturer ID")
    parser.add_argument("--serial-number", required=True, help="Robot serial number")
    parser.add_argument(
        "--host", default=DEFAULT_MQTT_HOST, help="MQTT broker hostname (default: localhost)"
    )
    parser.add_argument(
        "--port", type=int, default=DEFAULT_MQTT_PORT, help="MQTT broker port (default: 1883)"
    )
    parser.add_argument(
        "--software-version",
        default=_DEFAULT_SOFTWARE_VERSION,
        help="Software version label for this run",
    )
    parser.add_argument(
        "--rollback-version",
        default=None,
        help="Known-good version to re-run as T09 if candidate FAILs",
    )
    parser.add_argument(
        "--output-dir",
        default="./runs/reports",
        type=Path,
        help="Directory to write per-run HTML/MD/JSON reports",
    )
    parser.add_argument(
        "--db-path",
        default="./runs/vda5050_bench.db",
        type=Path,
        help="SQLite database path for telemetry and release ledger",
    )
    parser.add_argument(
        "--state-timeout",
        type=float,
        default=_STATE_TIMEOUT_S,
        help="Seconds to wait for each State message (default: 20)",
    )
    parser.add_argument(
        "--t03-break-command",
        default=None,
        help="Shell command that breaks MQTT connectivity for T03.",
    )
    parser.add_argument(
        "--t03-restore-command",
        default=None,
        help="Shell command that restores MQTT connectivity for T03.",
    )
    parser.add_argument(
        "--t03-outage-duration",
        type=float,
        default=_T03_OUTAGE_DURATION_S,
        help="Seconds to keep MQTT broken for T03 (default: 10).",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Log level (default: INFO)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point for the full-suite orchestration CLI.

    Args:
        argv: Argument list (uses sys.argv when None).

    Returns:
        Exit code: 0 for PASS, 1 for FAIL/blocked.
    """
    args = _parse_args(argv)
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s %(levelname)-8s %(name)s  %(message)s",
        datefmt="%H:%M:%S",
    )

    run_id = uuid.uuid4().hex
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    robot_id = f"{args.manufacturer}/{args.serial_number}"

    context = SuiteRunContext(
        run_id=run_id,
        timestamp=timestamp,
        robot_id=robot_id,
        software_version=args.software_version,
    )

    _LOG.info(
        "=== VDA-5050 Acceptance Suite T01-T09 ===\n"
        "  run_id:           %s\n"
        "  robot_id:         %s\n"
        "  software_version: %s\n"
        "  broker:           %s:%d\n"
        "  output_dir:       %s",
        run_id,
        robot_id,
        args.software_version,
        args.host,
        args.port,
        args.output_dir,
    )

    t03_driver = None
    if args.t03_break_command and args.t03_restore_command:
        t03_driver = _MqttOutageDriver(
            break_command=args.t03_break_command,
            restore_command=args.t03_restore_command,
            outage_duration_s=args.t03_outage_duration,
        )
    elif args.t03_break_command or args.t03_restore_command:
        _LOG.error("Both --t03-break-command and --t03-restore-command are required for T03.")
        return 2

    # Import here to avoid mandatory cloud import at module level
    from local_backend.local_pipeline import LocalPipelineConfig, make_local_artifact_generator

    pipeline_config = LocalPipelineConfig(
        db_path=args.db_path,
        output_dir=args.output_dir,
    )
    artifact_gen = make_local_artifact_generator(pipeline_config)

    backend = _InstrumentedBackend(
        manufacturer=args.manufacturer,
        serial_number=args.serial_number,
        host=args.host,
        port=args.port,
        state_timeout_s=args.state_timeout,
        t03_outage_driver=t03_driver,
    )

    try:
        result = run_full_suite(
            context=context,
            backend=backend,
            artifact_generator=artifact_gen,
        )
    except Exception as exc:
        _LOG.error("Suite run raised an unexpected error: %s", exc, exc_info=True)
        return 1

    decision = result.decision
    report_dir = args.output_dir / run_id

    _LOG.info(
        "\n=== Suite Complete ===\n"
        "  Decision:    %s\n"
        "  Report dir:  %s\n"
        "  HTML report: %s/report.html",
        decision,
        report_dir,
        report_dir,
    )

    if result.rollback_context is not None:
        rollback_pass = result.rollback_target_passes_suite
        _LOG.info(
            "  T09 rollback (%s): %s",
            result.rollback_context.software_version,
            "PASS" if rollback_pass else "FAIL",
        )

    return 0 if decision == DECISION_PASS else 1


if __name__ == "__main__":
    sys.exit(main())
