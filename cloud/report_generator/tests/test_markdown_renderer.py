"""Tests for report_generator.markdown_renderer.

Structure asserted against matches reports/sample_acceptance_report.md.
"""

from report_generator.markdown_renderer import render_markdown
from report_generator.models import AcceptanceReport, RuleOutcome

FAILED_RULE = RuleOutcome(
    rule_id="VDA-STA-001",
    description="State message missing required powerSupply",
    test_case="T02_state_message_validity",
    passed=False,
    evidence="Field absent in 12/240 State messages",
)
PASSED_RULE = RuleOutcome(
    rule_id="VDA-ORD-001",
    description="Order schema valid",
    test_case="T01_order_schema_validity",
    passed=True,
    evidence="",
)


def _fail_report() -> AcceptanceReport:
    return AcceptanceReport(
        standard="VDA 5050 3.0.0-aligned",
        robot_id="AMR-SIM-001",
        reference_platform="TurtleBot3 Waffle, reference platform",
        software_version="v0.8.4",
        test_environment="Gazebo warehouse",
        cloud_backend="Google Cloud",
        rule_outcomes=[FAILED_RULE, PASSED_RULE],
        decision="FAIL",
        rollback_target="v0.8.3",
    )


def test_markdown_includes_header_fields() -> None:
    markdown = render_markdown(_fail_report())
    assert "**Standard**: VDA 5050 3.0.0-aligned" in markdown
    assert "**Robot**: AMR-SIM-001 (TurtleBot3 Waffle, reference platform)" in markdown
    assert "**Software version**: v0.8.4" in markdown


def test_markdown_result_line_shows_decision() -> None:
    markdown = render_markdown(_fail_report())
    assert "## Result: FAIL" in markdown


def test_markdown_failed_table_has_rule_id_description_evidence() -> None:
    markdown = render_markdown(_fail_report())
    assert "### Failed" in markdown
    assert "| Rule ID | Description | Evidence |" in markdown
    assert "| VDA-STA-001 | State message missing required powerSupply | Field absent in 12/240 State messages |" in markdown


def test_markdown_passed_table_has_no_evidence_column() -> None:
    markdown = render_markdown(_fail_report())
    assert "### Passed" in markdown
    assert "| Rule ID | Description |" in markdown
    assert "| VDA-ORD-001 | Order schema valid |" in markdown


def test_markdown_fail_decision_recommends_no_deploy_and_rollback() -> None:
    markdown = render_markdown(_fail_report())
    assert "**Do not deploy to production.**" in markdown
    assert "**Rollback target**: v0.8.3" in markdown


def test_markdown_pass_decision_has_no_failed_section_or_rollback() -> None:
    pass_report = AcceptanceReport(
        standard="VDA 5050 3.0.0-aligned",
        robot_id="AMR-SIM-001",
        reference_platform="TurtleBot3 Waffle, reference platform",
        software_version="v0.9.0",
        test_environment="Gazebo warehouse",
        cloud_backend="Google Cloud",
        rule_outcomes=[PASSED_RULE],
        decision="PASS",
        rollback_target=None,
    )
    markdown = render_markdown(pass_report)
    assert "### Failed" not in markdown
    assert "**Approved for deployment.**" in markdown
    assert "Rollback target" not in markdown
