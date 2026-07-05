"""Build gate-evaluator check payloads from scenario-runner outcomes.

``cloud/gate_evaluator`` intentionally lives in a separate plain-Python
package, so this module does not import it. It centralizes the check keys from
``standards/acceptance_criteria.yaml`` on the scenario-runner side and emits
the simple ``{"robotId": ..., "checks": ...}`` shape the cloud pipeline
expects.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

CHECK_ORDER_SCHEMA_VALID = "order_schema_valid"
CHECK_STATE_SCHEMA_VALID = "state_schema_valid"
CHECK_CONNECTION_SCHEMA_VALID = "connection_schema_valid"
CHECK_RECONNECT_TIME_SECONDS = "reconnect_time_seconds"
CHECK_FACTSHEET_AVAILABLE = "factsheet_available"
CHECK_MISSION_COMPLETED = "mission_completed"
CHECK_COLLISION_COUNT = "collision_count"
CHECK_STALE_ORDER_REJECTED = "stale_order_rejected"

TEST_T01_ORDER_SCHEMA_VALIDITY = "T01_order_schema_validity"
TEST_T02_STATE_MESSAGE_VALIDITY = "T02_state_message_validity"
TEST_T03_CONNECTION_LOSS_RECOVERY = "T03_connection_loss_recovery"
TEST_T04_FACTSHEET_AVAILABLE = "T04_factsheet_available"
TEST_T05_NORMAL_MISSION_ACCEPTANCE = "T05_normal_mission_acceptance"
TEST_T06_BLOCKED_PATH_HANDLING = "T06_blocked_path_handling"
TEST_T07_STALE_ORDER_REJECTION = "T07_stale_order_rejection"


class ValidationResultLike(Protocol):
    """Common shape shared by scenario-runner validation result dataclasses."""

    valid: bool
    errors: Sequence[str]


class T01ResultLike(Protocol):
    """Subset of ``t01_order_schema_validity.T01Result`` needed here."""

    passed: bool
    failures: Sequence[str]


@dataclass(frozen=True)
class ScenarioCheck:
    """One acceptance check observed by ``scenario_runner``."""

    test_case: str
    check: str
    value: Any
    evidence: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not self.test_case:
            raise ValueError("test_case must not be empty")
        if not self.check:
            raise ValueError("check must not be empty")


def check_from_validation_result(
    test_case: str,
    check: str,
    result: ValidationResultLike,
) -> ScenarioCheck:
    """Convert a boolean validator result into one gate check."""
    return ScenarioCheck(
        test_case=test_case,
        check=check,
        value=result.valid,
        evidence=tuple(result.errors),
    )


def check_from_t01_result(result: T01ResultLike) -> ScenarioCheck:
    """Convert an isolated T01 result into ``order_schema_valid``."""
    return ScenarioCheck(
        test_case=TEST_T01_ORDER_SCHEMA_VALIDITY,
        check=CHECK_ORDER_SCHEMA_VALID,
        value=result.passed,
        evidence=tuple(result.failures),
    )


def metric_check(
    test_case: str,
    check: str,
    value: int | float,
    evidence: Sequence[str] = (),
) -> ScenarioCheck:
    """Build a numeric check such as reconnect time or collision count."""
    return ScenarioCheck(
        test_case=test_case,
        check=check,
        value=value,
        evidence=tuple(evidence),
    )


def build_checks(checks: Sequence[ScenarioCheck]) -> dict[str, Any]:
    """Build the ``checks`` mapping for ``gate_evaluator.evaluate``.

    Raises:
        ValueError: If two results report the same check key.
    """
    payload: dict[str, Any] = {}
    for result in checks:
        if result.check in payload:
            raise ValueError(f"Duplicate gate check: {result.check}")
        payload[result.check] = result.value
    return payload


def build_gate_report(robot_id: str, checks: Sequence[ScenarioCheck]) -> dict[str, Any]:
    """Build the report payload shape consumed by ``gate_evaluator.evaluate``."""
    if not robot_id:
        raise ValueError("robot_id must not be empty")
    return {"robotId": robot_id, "checks": build_checks(checks)}


def build_evidence_by_check(checks: Sequence[ScenarioCheck]) -> dict[str, tuple[str, ...]]:
    """Return optional human evidence keyed by check for callers that need logs."""
    evidence: dict[str, tuple[str, ...]] = {}
    for result in checks:
        if result.check in evidence:
            raise ValueError(f"Duplicate gate check: {result.check}")
        evidence[result.check] = result.evidence
    return evidence
