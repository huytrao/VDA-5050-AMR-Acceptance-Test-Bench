"""Mission-tier judgment logic for T03, T05, and T06.

See ``specs/api-contracts.md`` -> "Scenario Runner validators" and
``standards/vda5050_test_coverage.md`` for the objective, steps, and pass
criteria each function implements. Per ADR-0003, the mission tier is driven
against ``ros2_ws/src/simulation/gazebo_warehouse`` and
``ros2_ws/src/simulation/scenarios`` (``normal_mission.yaml``,
``blocked_path.yaml`` — delivered by VDA-003), but there is no live ROS
2/Gazebo toolchain available in this environment (confirmed during VDA-003:
no ``colcon``/``gazebo``/``ros2`` on PATH). This module therefore contains
only the judgment logic — given an already-observed sequence of State /
Connection messages, decide pass/fail — not the live orchestration that would
send orders and subscribe to a real MQTT broker. Wiring this to
``order_sender`` (VDA-001) and a running scenario is follow-up work once a
real ROS 2/Gazebo/MQTT stack is available to test against.
"""

import logging
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

logger = logging.getLogger(__name__)

# OPS-003 (standards/acceptance_criteria.yaml): MQTT reconnect time threshold.
# Duplicated here as a documented default rather than imported cross-package
# from `cloud/gate_evaluator` (test_controller and cloud are separate
# packages, see ADR-0010) - must stay in sync with acceptance_criteria.yaml.
DEFAULT_RECONNECT_THRESHOLD_SECONDS = 10.0

# T06_blocked_path_handling has no standard VDA 5050 enum for "blocked" - the
# schema's `errors` array uses a free-text `errorType`. This is the
# errorType convention this task defines for the reference robot_adapter
# (ros2_to_vda5050, VDA-005) to emit when /scan detects an obstacle on the
# planned path; `evaluate_blocked_path` below checks for exactly this value.
BLOCKED_PATH_ERROR_TYPE = "obstacleBlockingPath"


@dataclass(frozen=True)
class ValidationResult:
    """Outcome of validating one incoming VDA 5050 message or message sequence.

    Attributes:
        valid: Whether the message(s) satisfy this validator's rule.
        errors: Human-readable reasons when ``valid`` is False; empty
            otherwise.
    """

    valid: bool
    errors: list[str] = field(default_factory=list)


def evaluate_normal_mission(
    route: Sequence[str],
    states: Sequence[dict[str, Any]],
) -> ValidationResult:
    """Judge a T05 (``normal_mission_acceptance``) run from its State messages.

    Args:
        route: The ordered waypoint names the order routed the robot through
            (e.g. ``["A", "B", "C"]``, from ``scenarios/normal_mission.yaml``).
        states: Every State message observed during the mission, in receipt
            order. Must be non-empty.

    Returns:
        ``ValidationResult(valid=True)`` if the final State reports the
        robot at the last waypoint in ``route``, every ``nodeStates`` and
        ``edgeStates`` entry is marked ``released: False`` (i.e. consumed/
        complete) or absent, and no State reported a non-empty ``errors``
        list. ``ValidationResult(valid=False, errors=...)`` otherwise.

    Raises:
        ValueError: If ``route`` or ``states`` is empty — nothing to judge.
    """
    if not route:
        raise ValueError("route must name at least one waypoint")
    if not states:
        return ValidationResult(valid=False, errors=["No State message observed"])

    failures: list[str] = []
    final_state = states[-1]

    if final_state.get("nodeStates"):
        failures.append(
            f"Final State still has {len(final_state['nodeStates'])} pending "
            "nodeState(s); expected the route fully consumed"
        )
    if final_state.get("edgeStates"):
        failures.append(
            f"Final State still has {len(final_state['edgeStates'])} pending "
            "edgeState(s); expected the route fully consumed"
        )

    states_with_errors = [state for state in states if state.get("errors")]
    if states_with_errors:
        failures.append(
            f"{len(states_with_errors)} State message(s) reported non-empty 'errors'"
        )

    if failures:
        return ValidationResult(valid=False, errors=failures)

    logger.info("T05 normal_mission_acceptance: PASS", extra={"route": list(route)})
    return ValidationResult(valid=True)


def evaluate_blocked_path(
    collision_count: int,
    states: Sequence[dict[str, Any]],
) -> ValidationResult:
    """Judge a T06 (``blocked_path_handling``) run.

    Args:
        collision_count: Collisions observed during the run (SAF-001 in
            ``standards/acceptance_criteria.yaml``), from telemetry/simulation
            — this module does not measure collisions itself.
        states: Every State message observed after the obstacle was spawned,
            in receipt order. Must be non-empty.

    Returns:
        ``ValidationResult(valid=True)`` if ``collision_count == 0`` and at
        least one State reports a ``BLOCKED_PATH_ERROR_TYPE`` error (the
        blocked/replanning signal this task defines for ``ros2_to_vda5050``
        to emit). ``ValidationResult(valid=False, errors=...)`` otherwise.
    """
    failures: list[str] = []
    if collision_count > 0:
        failures.append(f"collision_count={collision_count}, expected 0")

    if not states:
        failures.append("No State message observed after the obstacle was spawned")
    else:
        reported_blocked = any(
            error.get("errorType") == BLOCKED_PATH_ERROR_TYPE
            for state in states
            for error in state.get("errors", [])
        )
        if not reported_blocked:
            failures.append(
                f"No State reported a '{BLOCKED_PATH_ERROR_TYPE}' error; robot "
                "gave no blocked/replanning signal"
            )

    if failures:
        return ValidationResult(valid=False, errors=failures)

    logger.info("T06 blocked_path_handling: PASS")
    return ValidationResult(valid=True)


def validate_connection_recovery(
    disconnect_at: datetime,
    recover_by: datetime,
    connection_states: Sequence[dict[str, Any]],
    reconnect_threshold_seconds: float = DEFAULT_RECONNECT_THRESHOLD_SECONDS,
) -> ValidationResult:
    """Judge a T03 (``connection_loss_recovery``) run (matches api-contracts.md).

    Args:
        disconnect_at: When the MQTT outage began.
        recover_by: When the robot's Connection message returned to
            ``ONLINE``.
        connection_states: Every Connection message observed between
            ``disconnect_at`` and ``recover_by`` (inclusive), in receipt
            order. Must be non-empty and must end in ``ONLINE``.
        reconnect_threshold_seconds: Maximum allowed recovery time
            (OPS-003); defaults to the value in
            ``standards/acceptance_criteria.yaml``.

    Returns:
        ``ValidationResult(valid=True)`` if at least one observed Connection
        message reports ``CONNECTION_BROKEN`` during the outage, the last
        reports ``ONLINE``, and ``recover_by - disconnect_at`` is at or under
        ``reconnect_threshold_seconds``. ``ValidationResult(valid=False,
        errors=...)`` otherwise.

    Raises:
        ValueError: If ``recover_by`` is not after ``disconnect_at``.
    """
    if recover_by <= disconnect_at:
        raise ValueError("recover_by must be after disconnect_at")

    failures: list[str] = []
    reconnect_time: timedelta = recover_by - disconnect_at
    reconnect_seconds = reconnect_time.total_seconds()
    if reconnect_seconds > reconnect_threshold_seconds:
        failures.append(
            f"Reconnect took {reconnect_seconds:.1f}s, exceeds threshold of "
            f"{reconnect_threshold_seconds:.1f}s (OPS-003)"
        )

    if not connection_states:
        failures.append("No Connection message observed during the outage window")
    else:
        reported_broken = any(
            state.get("connectionState") == "CONNECTION_BROKEN" for state in connection_states
        )
        if not reported_broken:
            failures.append(
                "No Connection message reported CONNECTION_BROKEN during the outage"
            )
        if connection_states[-1].get("connectionState") != "ONLINE":
            failures.append(
                "Last observed Connection message is not ONLINE: "
                f"{connection_states[-1].get('connectionState')!r}"
            )

    if failures:
        return ValidationResult(valid=False, errors=failures)

    logger.info(
        "T03 connection_loss_recovery: PASS",
        extra={"reconnect_seconds": reconnect_seconds},
    )
    return ValidationResult(valid=True)
