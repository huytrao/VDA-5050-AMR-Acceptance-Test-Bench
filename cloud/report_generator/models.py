"""Data model shared by both report renderers (ADR-0006).

``AcceptanceReport`` is the one intermediate structure the Markdown renderer
and the HTML dashboard both render from, so the two artifacts cannot drift
apart. Its section order matches ``reports/sample_acceptance_report.md``.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class RuleOutcome:
    """One acceptance rule's outcome for a run, ready to render.

    Attributes:
        rule_id: Machine-readable rule identifier, e.g. ``VDA-ORD-001``
            (from ``standards/acceptance_criteria.yaml``).
        description: Human-readable description of the rule.
        test_case: The T01-T09 test case this rule traces to, e.g.
            ``T01_order_schema_validity``.
        passed: Whether this rule passed for the run.
        evidence: Human-readable evidence for the outcome (e.g. "Field
            absent in 12/240 State messages"). Always populated; the
            Markdown "Passed" table simply omits this column per
            ``reports/sample_acceptance_report.md``.
    """

    rule_id: str
    description: str
    test_case: str
    passed: bool
    evidence: str


@dataclass(frozen=True)
class AcceptanceReport:
    """The one data model both the Markdown report and HTML dashboard render.

    Attributes:
        standard: e.g. ``"VDA 5050 3.0.0-aligned"``.
        robot_id: The robot under test, e.g. ``"AMR-SIM-001"``.
        reference_platform: e.g. ``"TurtleBot3 Waffle, reference platform"``.
        software_version: The ``robot_adapter`` image tag under test
            (ADR-0008's ``SoftwareVersion``).
        test_environment: e.g. ``"Gazebo warehouse"``.
        cloud_backend: e.g. ``"Google Cloud"``.
        rule_outcomes: Every rule evaluated for this run, in
            ``standards/acceptance_criteria.yaml`` order.
        decision: ``"PASS"`` or ``"FAIL"`` (from ``cloud/gate_evaluator``).
        rollback_target: Populated only when ``decision == "FAIL"`` (a real
            software version, or the ``NO_KNOWN_GOOD_VERSION`` sentinel);
            ``None`` when ``decision == "PASS"``.

    Raises:
        ValueError: If ``decision`` is not exactly ``"PASS"``/``"FAIL"``, or
            if ``rollback_target`` is inconsistent with ``decision`` (must be
            ``None`` on ``PASS``, non-``None`` on ``FAIL`` - a ``FAIL`` with
            no rollback target must still carry an explicit sentinel per
            ADR-0008, never a silent ``None``).
    """

    standard: str
    robot_id: str
    reference_platform: str
    software_version: str
    test_environment: str
    cloud_backend: str
    rule_outcomes: list[RuleOutcome]
    decision: str
    rollback_target: str | None

    def __post_init__(self) -> None:
        if self.decision not in ("PASS", "FAIL"):
            raise ValueError(f"decision must be 'PASS' or 'FAIL', got {self.decision!r}")
        if self.decision == "PASS" and self.rollback_target is not None:
            raise ValueError("rollback_target must be None when decision is PASS")
        if self.decision == "FAIL" and self.rollback_target is None:
            raise ValueError(
                "rollback_target must not be None when decision is FAIL - use an "
                "explicit sentinel (e.g. gate_evaluator.NO_KNOWN_GOOD_VERSION) if no "
                "rollback target exists, per ADR-0008"
            )

    @property
    def failed_rules(self) -> list[RuleOutcome]:
        """Every rule outcome where ``passed`` is False, in original order."""
        return [outcome for outcome in self.rule_outcomes if not outcome.passed]

    @property
    def passed_rules(self) -> list[RuleOutcome]:
        """Every rule outcome where ``passed`` is True, in original order."""
        return [outcome for outcome in self.rule_outcomes if outcome.passed]
