"""Tests for scenario_runner.full_suite."""

from dataclasses import dataclass
from typing import Any

import pytest

from scenario_runner.full_suite import (
    NO_KNOWN_GOOD_VERSION,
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
)


@dataclass(frozen=True)
class FakeGateResult:
    decision: str
    rollback_target: str | None = None


@dataclass(frozen=True)
class FakeArtifacts:
    gate_result: FakeGateResult


class FakeBackend:
    def __init__(
        self,
        candidate_checks: list[ScenarioCheck],
        rollback_checks: list[ScenarioCheck] | None = None,
    ) -> None:
        self.candidate_checks = candidate_checks
        self.rollback_checks = rollback_checks or candidate_checks
        self.candidate_calls: list[SuiteRunContext] = []
        self.rollback_calls: list[tuple[SuiteRunContext, str]] = []

    def run_candidate_suite(self, context: SuiteRunContext) -> list[ScenarioCheck]:
        self.candidate_calls.append(context)
        return self.candidate_checks

    def run_rollback_suite(
        self,
        context: SuiteRunContext,
        rollback_target: str,
    ) -> list[ScenarioCheck]:
        self.rollback_calls.append((context, rollback_target))
        return self.rollback_checks


class FakeArtifactGenerator:
    def __init__(self, results: list[FakeArtifacts]) -> None:
        self.results = results
        self.calls: list[tuple[SuiteRunContext, dict[str, Any]]] = []

    def __call__(
        self,
        context: SuiteRunContext,
        checks: dict[str, Any],
    ) -> FakeArtifacts:
        self.calls.append((context, checks))
        return self.results.pop(0)


def _passing_checks() -> list[ScenarioCheck]:
    return [
        ScenarioCheck(TEST_T01_ORDER_SCHEMA_VALIDITY, CHECK_ORDER_SCHEMA_VALID, True),
        ScenarioCheck(TEST_T02_STATE_MESSAGE_VALIDITY, CHECK_STATE_SCHEMA_VALID, True),
        ScenarioCheck(TEST_T03_CONNECTION_LOSS_RECOVERY, CHECK_CONNECTION_SCHEMA_VALID, True),
        ScenarioCheck(TEST_T03_CONNECTION_LOSS_RECOVERY, CHECK_RECONNECT_TIME_SECONDS, 4.2),
        ScenarioCheck(TEST_T04_FACTSHEET_AVAILABLE, CHECK_FACTSHEET_AVAILABLE, True),
        ScenarioCheck(TEST_T05_NORMAL_MISSION_ACCEPTANCE, CHECK_MISSION_COMPLETED, True),
        ScenarioCheck(TEST_T06_BLOCKED_PATH_HANDLING, CHECK_COLLISION_COUNT, 0),
        ScenarioCheck(TEST_T07_STALE_ORDER_REJECTION, CHECK_STALE_ORDER_REJECTED, True),
    ]


def _context() -> SuiteRunContext:
    return SuiteRunContext(
        run_id="run-1",
        timestamp="2026-07-06T03:30:00Z",
        robot_id="AMR-SIM-001",
        software_version="v1.0.0",
    )


def test_full_suite_pass_runs_candidate_only() -> None:
    backend = FakeBackend(_passing_checks())
    generator = FakeArtifactGenerator([FakeArtifacts(FakeGateResult("PASS"))])

    result = run_full_suite(_context(), backend, generator)

    assert result.decision == "PASS"
    assert len(backend.candidate_calls) == 1
    assert backend.rollback_calls == []
    assert result.rollback_target_passes_suite is None
    assert generator.calls[0][1][CHECK_RECONNECT_TIME_SECONDS] == 4.2


def test_full_suite_fail_with_rollback_target_runs_t09_rerun() -> None:
    backend = FakeBackend(_passing_checks(), rollback_checks=_passing_checks())
    generator = FakeArtifactGenerator(
        [
            FakeArtifacts(FakeGateResult("FAIL", rollback_target="v0.9.9")),
            FakeArtifacts(FakeGateResult("PASS")),
        ]
    )

    result = run_full_suite(_context(), backend, generator)

    assert result.decision == "FAIL"
    assert result.rollback_context is not None
    assert result.rollback_context.run_id == "run-1-rollback"
    assert result.rollback_context.software_version == "v0.9.9"
    assert backend.rollback_calls[0][1] == "v0.9.9"
    assert result.rollback_target_passes_suite is True


def test_full_suite_fail_without_known_good_does_not_run_t09() -> None:
    backend = FakeBackend(_passing_checks())
    generator = FakeArtifactGenerator(
        [FakeArtifacts(FakeGateResult("FAIL", rollback_target=NO_KNOWN_GOOD_VERSION))]
    )

    result = run_full_suite(_context(), backend, generator)

    assert result.decision == "FAIL"
    assert backend.rollback_calls == []
    assert result.rollback_target_passes_suite is None


def test_full_suite_rejects_missing_required_candidate_checks() -> None:
    incomplete_checks = [
        check for check in _passing_checks() if check.check != CHECK_STALE_ORDER_REJECTED
    ]
    backend = FakeBackend(incomplete_checks)
    generator = FakeArtifactGenerator([FakeArtifacts(FakeGateResult("PASS"))])

    with pytest.raises(ValueError, match=CHECK_STALE_ORDER_REJECTED):
        run_full_suite(_context(), backend, generator)
