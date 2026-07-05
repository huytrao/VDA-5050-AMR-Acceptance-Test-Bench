"""Full-suite T01-T09 orchestration primitives.

The scenario runner owns sequencing and observed checks; the cloud packages
own gate evaluation and report rendering. This module connects those layers
through a small injected artifact-generator protocol instead of importing
``cloud`` directly from ``test_controller``.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any, Protocol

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
    build_checks,
)

NO_KNOWN_GOOD_VERSION = "NO_KNOWN_GOOD_VERSION"
DECISION_PASS = "PASS"
DECISION_FAIL = "FAIL"

REQUIRED_CANDIDATE_CHECKS = frozenset(
    {
        CHECK_ORDER_SCHEMA_VALID,
        CHECK_STATE_SCHEMA_VALID,
        CHECK_CONNECTION_SCHEMA_VALID,
        CHECK_RECONNECT_TIME_SECONDS,
        CHECK_FACTSHEET_AVAILABLE,
        CHECK_MISSION_COMPLETED,
        CHECK_COLLISION_COUNT,
        CHECK_STALE_ORDER_REJECTED,
    }
)


@dataclass(frozen=True)
class SuiteRunContext:
    """Identity and version metadata for one acceptance-suite run."""

    run_id: str
    timestamp: str
    robot_id: str
    software_version: str


class GateResultLike(Protocol):
    """Gate-result subset needed by full-suite orchestration."""

    decision: str
    rollback_target: str | None


class AcceptanceArtifactsLike(Protocol):
    """Acceptance artifact subset returned by the VDA-014 pipeline."""

    gate_result: GateResultLike


class FullSuiteBackend(Protocol):
    """Executes candidate and rollback observations for T01-T07."""

    def run_candidate_suite(self, context: SuiteRunContext) -> Sequence[ScenarioCheck]:
        """Run T01-T07 for the candidate software version."""

    def run_rollback_suite(
        self,
        context: SuiteRunContext,
        rollback_target: str,
    ) -> Sequence[ScenarioCheck]:
        """Run T01-T07 for the recommended rollback target."""


class ArtifactGenerator(Protocol):
    """Callable boundary to the gate/report pipeline."""

    def __call__(
        self,
        context: SuiteRunContext,
        checks: Mapping[str, Any],
    ) -> AcceptanceArtifactsLike:
        """Evaluate one suite result and render acceptance artifacts."""


@dataclass(frozen=True)
class FullSuiteResult:
    """Outcome of one T01-T09 orchestration pass."""

    candidate_context: SuiteRunContext
    candidate_checks: Mapping[str, Any]
    candidate_artifacts: AcceptanceArtifactsLike
    rollback_context: SuiteRunContext | None = None
    rollback_checks: Mapping[str, Any] | None = None
    rollback_artifacts: AcceptanceArtifactsLike | None = None
    rollback_target_passes_suite: bool | None = None

    @property
    def decision(self) -> str:
        """Return the candidate gate decision."""
        return self.candidate_artifacts.gate_result.decision


def run_full_suite(
    context: SuiteRunContext,
    backend: FullSuiteBackend,
    artifact_generator: ArtifactGenerator,
    no_known_good_version: str = NO_KNOWN_GOOD_VERSION,
) -> FullSuiteResult:
    """Run T01-T09 orchestration for one candidate software version.

    T01-T07 are gathered from the backend. T08 is the candidate gate decision
    emitted by the artifact generator. T09 runs only when the candidate fails
    and the gate result names a concrete rollback target.
    """
    candidate_checks = _validated_candidate_checks(backend.run_candidate_suite(context))
    candidate_artifacts = artifact_generator(context, candidate_checks)

    rollback_target = candidate_artifacts.gate_result.rollback_target
    if not _needs_rollback_run(candidate_artifacts.gate_result, no_known_good_version):
        return FullSuiteResult(
            candidate_context=context,
            candidate_checks=candidate_checks,
            candidate_artifacts=candidate_artifacts,
        )

    rollback_context = replace(
        context,
        run_id=f"{context.run_id}-rollback",
        software_version=str(rollback_target),
    )
    rollback_checks = _validated_candidate_checks(
        backend.run_rollback_suite(rollback_context, str(rollback_target))
    )
    rollback_artifacts = artifact_generator(rollback_context, rollback_checks)
    return FullSuiteResult(
        candidate_context=context,
        candidate_checks=candidate_checks,
        candidate_artifacts=candidate_artifacts,
        rollback_context=rollback_context,
        rollback_checks=rollback_checks,
        rollback_artifacts=rollback_artifacts,
        rollback_target_passes_suite=rollback_artifacts.gate_result.decision == DECISION_PASS,
    )


def _validated_candidate_checks(checks: Sequence[ScenarioCheck]) -> dict[str, Any]:
    """Build and validate the candidate T01-T07 check mapping."""
    payload = build_checks(checks)
    missing_checks = sorted(REQUIRED_CANDIDATE_CHECKS.difference(payload))
    if missing_checks:
        raise ValueError(f"Full-suite run is missing required check(s): {missing_checks}")
    return payload


def _needs_rollback_run(
    gate_result: GateResultLike,
    no_known_good_version: str,
) -> bool:
    """Return whether T09 should re-run against a concrete rollback target."""
    return (
        gate_result.decision == DECISION_FAIL
        and gate_result.rollback_target is not None
        and gate_result.rollback_target != no_known_good_version
    )
