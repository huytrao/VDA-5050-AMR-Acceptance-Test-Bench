"""End-to-end gate evaluation and report rendering orchestration.

This module is intentionally thin: ``gate_evaluator`` owns rule evaluation,
``report_generator`` owns rendering and ledger writes. The pipeline only
coordinates their public ports so a full-suite caller has one stable entry
point after scenario results are available.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from gate_evaluator import evaluate
from gate_evaluator.constants import DECISION_PASS, META_CHECKS
from gate_evaluator.models import GateResult, Rule
from gate_evaluator.release_ledger import ReleaseLedger

from report_generator.html_renderer import render_html
from report_generator.markdown_renderer import render_markdown
from report_generator.models import AcceptanceReport, RuleOutcome
from report_generator.release_ledger_writer import ReleaseLedgerRecord, ReleaseLedgerWriter


@dataclass(frozen=True)
class AcceptanceRunInput:
    """All run data needed to evaluate and render one acceptance report."""

    run_id: str
    timestamp: str
    robot_id: str
    software_version: str
    checks: Mapping[str, Any]
    telemetry_events: Sequence[Mapping[str, Any]] = field(default_factory=tuple)
    standard: str = "VDA 5050 3.0.0-aligned"
    reference_platform: str = "TurtleBot3 Waffle, reference platform"
    test_environment: str = "Gazebo warehouse"
    cloud_backend: str = "Google Cloud"


@dataclass(frozen=True)
class GeneratedAcceptanceArtifacts:
    """Artifacts produced for one completed acceptance run."""

    gate_result: GateResult
    report: AcceptanceReport
    markdown: str
    html: str
    ledger_record: ReleaseLedgerRecord


def generate_acceptance_artifacts(
    run: AcceptanceRunInput,
    rules: Sequence[Rule],
    release_ledger: ReleaseLedger,
    release_ledger_writer: ReleaseLedgerWriter,
) -> GeneratedAcceptanceArtifacts:
    """Evaluate a run, render both report artifacts, and write the ledger row.

    Args:
        run: Candidate run metadata, raw check results, and optional telemetry.
        rules: Acceptance rules loaded by ``gate_evaluator.load_rules``.
        release_ledger: Read-side ledger used by ``gate_evaluator`` to resolve
            rollback targets on failing runs.
        release_ledger_writer: Write-side ledger used by ``report_generator``
            to append the completed run result.

    Returns:
        The gate result, data model, rendered Markdown/HTML, and ledger row.
    """
    gate_result = evaluate(
        {"robotId": run.robot_id, "checks": run.checks},
        rules,
        release_ledger,
    )
    report = AcceptanceReport(
        standard=run.standard,
        robot_id=run.robot_id,
        reference_platform=run.reference_platform,
        software_version=run.software_version,
        test_environment=run.test_environment,
        cloud_backend=run.cloud_backend,
        rule_outcomes=_build_rule_outcomes(rules, run.checks, gate_result),
        decision=gate_result.decision,
        rollback_target=gate_result.rollback_target,
    )
    markdown = render_markdown(report)
    html = render_html(report, telemetry_events=run.telemetry_events)
    ledger_record = ReleaseLedgerRecord(
        robot_id=run.robot_id,
        software_version=run.software_version,
        run_id=run.run_id,
        timestamp=run.timestamp,
        gate_decision=gate_result.decision,
    )
    release_ledger_writer.write(ledger_record)
    return GeneratedAcceptanceArtifacts(
        gate_result=gate_result,
        report=report,
        markdown=markdown,
        html=html,
        ledger_record=ledger_record,
    )


def _build_rule_outcomes(
    rules: Sequence[Rule],
    checks: Mapping[str, Any],
    gate_result: GateResult,
) -> list[RuleOutcome]:
    """Convert gate evaluator failures into report-renderable rule outcomes."""
    failures_by_rule_id = {failure.rule_id: failure for failure in gate_result.failed_rules}
    return [
        RuleOutcome(
            rule_id=rule.rule_id,
            description=rule.description,
            test_case=rule.test_case,
            passed=rule.rule_id not in failures_by_rule_id,
            evidence=(
                failures_by_rule_id[rule.rule_id].reason
                if rule.rule_id in failures_by_rule_id
                else _passing_evidence(rule, checks, gate_result)
            ),
        )
        for rule in rules
    ]


def _passing_evidence(rule: Rule, checks: Mapping[str, Any], gate_result: GateResult) -> str:
    """Return concise evidence for one passing rule."""
    if rule.check in META_CHECKS:
        if gate_result.decision == DECISION_PASS:
            return "No blocking rule failures were reported."
        return "Meta rule handled by the outer gate workflow."
    if rule.check not in checks:
        return "No leaf check required for this rule."
    return f"{rule.check}={checks[rule.check]!r}"
