"""Tests for scenario_runner.gate_checks."""

from dataclasses import dataclass

import pytest

from scenario_runner.gate_checks import (
    CHECK_COLLISION_COUNT,
    CHECK_ORDER_SCHEMA_VALID,
    CHECK_RECONNECT_TIME_SECONDS,
    CHECK_STATE_SCHEMA_VALID,
    TEST_T01_ORDER_SCHEMA_VALIDITY,
    TEST_T02_STATE_MESSAGE_VALIDITY,
    TEST_T03_CONNECTION_LOSS_RECOVERY,
    TEST_T06_BLOCKED_PATH_HANDLING,
    ScenarioCheck,
    build_checks,
    build_evidence_by_check,
    build_gate_report,
    check_from_t01_result,
    check_from_validation_result,
    metric_check,
)


@dataclass(frozen=True)
class FakeValidationResult:
    valid: bool
    errors: list[str]


@dataclass(frozen=True)
class FakeT01Result:
    passed: bool
    failures: tuple[str, ...]


def test_check_from_validation_result_preserves_validity_and_errors() -> None:
    check = check_from_validation_result(
        TEST_T02_STATE_MESSAGE_VALIDITY,
        CHECK_STATE_SCHEMA_VALID,
        FakeValidationResult(valid=False, errors=["missing powerSupply"]),
    )

    assert check == ScenarioCheck(
        test_case=TEST_T02_STATE_MESSAGE_VALIDITY,
        check=CHECK_STATE_SCHEMA_VALID,
        value=False,
        evidence=("missing powerSupply",),
    )


def test_check_from_t01_result_uses_order_schema_check_key() -> None:
    check = check_from_t01_result(
        FakeT01Result(passed=False, failures=("State did not reflect orderId",))
    )

    assert check.test_case == TEST_T01_ORDER_SCHEMA_VALIDITY
    assert check.check == CHECK_ORDER_SCHEMA_VALID
    assert check.value is False
    assert check.evidence == ("State did not reflect orderId",)


def test_metric_check_preserves_numeric_values() -> None:
    reconnect = metric_check(
        TEST_T03_CONNECTION_LOSS_RECOVERY,
        CHECK_RECONNECT_TIME_SECONDS,
        7.5,
    )
    collisions = metric_check(
        TEST_T06_BLOCKED_PATH_HANDLING,
        CHECK_COLLISION_COUNT,
        0,
    )

    assert reconnect.value == 7.5
    assert collisions.value == 0


def test_build_gate_report_matches_gate_evaluator_shape() -> None:
    report = build_gate_report(
        "AMR-SIM-001",
        [
            ScenarioCheck(TEST_T01_ORDER_SCHEMA_VALIDITY, CHECK_ORDER_SCHEMA_VALID, True),
            ScenarioCheck(
                TEST_T03_CONNECTION_LOSS_RECOVERY,
                CHECK_RECONNECT_TIME_SECONDS,
                4.2,
            ),
        ],
    )

    assert report == {
        "robotId": "AMR-SIM-001",
        "checks": {
            CHECK_ORDER_SCHEMA_VALID: True,
            CHECK_RECONNECT_TIME_SECONDS: 4.2,
        },
    }


def test_duplicate_check_keys_are_rejected() -> None:
    duplicate_checks = [
        ScenarioCheck(TEST_T01_ORDER_SCHEMA_VALIDITY, CHECK_ORDER_SCHEMA_VALID, True),
        ScenarioCheck(TEST_T01_ORDER_SCHEMA_VALIDITY, CHECK_ORDER_SCHEMA_VALID, False),
    ]

    with pytest.raises(ValueError, match="Duplicate gate check"):
        build_checks(duplicate_checks)


def test_evidence_by_check_rejects_duplicates_too() -> None:
    duplicate_checks = [
        ScenarioCheck(TEST_T01_ORDER_SCHEMA_VALIDITY, CHECK_ORDER_SCHEMA_VALID, True),
        ScenarioCheck(TEST_T01_ORDER_SCHEMA_VALIDITY, CHECK_ORDER_SCHEMA_VALID, False),
    ]

    with pytest.raises(ValueError, match="Duplicate gate check"):
        build_evidence_by_check(duplicate_checks)
