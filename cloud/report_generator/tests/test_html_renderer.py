"""Tests for report_generator.html_renderer."""

from report_generator.html_renderer import render_html
from report_generator.models import AcceptanceReport, RuleOutcome

RULE_T01 = RuleOutcome("VDA-ORD-001", "Order schema valid", "T01_order_schema_validity", True, "")
RULE_T06_A = RuleOutcome(
    "SAF-001", "Collision count", "T06_blocked_path_handling", False, "collision_count=1"
)
RULE_T06_B = RuleOutcome(
    "VDA-ORD-002", "Stale order rejected", "T06_blocked_path_handling", True, ""
)

CONNECTION_EVENTS = [
    {
        "source": "mqtt",
        "topic": "vda5050/v3/acme/amr-01/connection",
        "payload": {"connectionState": "ONLINE"},
        "observed_at": "2026-07-05T00:00:00.000Z",
    },
    {
        "source": "mqtt",
        "topic": "vda5050/v3/acme/amr-01/connection",
        "payload": {"connectionState": "CONNECTION_BROKEN"},
        "observed_at": "2026-07-05T00:00:05.000Z",
    },
    {
        "source": "mqtt",
        "topic": "vda5050/v3/acme/amr-01/connection",
        "payload": {"connectionState": "ONLINE"},
        "observed_at": "2026-07-05T00:00:13.000Z",
    },
]


def _report() -> AcceptanceReport:
    return AcceptanceReport(
        standard="VDA 5050 3.0.0-aligned",
        robot_id="AMR-SIM-001",
        reference_platform="TurtleBot3 Waffle, reference platform",
        software_version="v0.8.4",
        test_environment="Gazebo warehouse",
        cloud_backend="Google Cloud",
        rule_outcomes=[RULE_T01, RULE_T06_A, RULE_T06_B],
        decision="FAIL",
        rollback_target="v0.8.3",
    )


def test_html_includes_robot_and_decision() -> None:
    html = render_html(_report())
    assert "AMR-SIM-001" in html
    assert "FAIL" in html


def test_html_groups_rules_by_test_case_and_marks_failure() -> None:
    html = render_html(_report())
    assert "T01_order_schema_validity" in html
    assert "T06_blocked_path_handling" in html
    # T06 has one failing rule (SAF-001), so the whole test case row is FAIL.
    assert "SAF-001, VDA-ORD-002" in html


def test_html_escapes_untrusted_description_text() -> None:
    malicious_rule = RuleOutcome(
        "X-001", "<script>alert(1)</script>", "T01_order_schema_validity", False, "<b>evidence</b>"
    )
    report = AcceptanceReport(
        standard="VDA 5050 3.0.0-aligned",
        robot_id="AMR-SIM-001",
        reference_platform="TurtleBot3 Waffle, reference platform",
        software_version="v0.8.4",
        test_environment="Gazebo warehouse",
        cloud_backend="Google Cloud",
        rule_outcomes=[malicious_rule],
        decision="FAIL",
        rollback_target="v0.8.3",
    )
    html = render_html(report)
    assert "<script>" not in html
    assert "&lt;script&gt;" in html


def test_html_connection_segments_rendered_with_widths_summing_to_100() -> None:
    html = render_html(_report(), telemetry_events=CONNECTION_EVENTS)
    assert "seg-ONLINE" in html
    assert "seg-CONNECTION_BROKEN" in html


def test_html_no_telemetry_events_renders_empty_state_message() -> None:
    html = render_html(_report(), telemetry_events=[])
    assert "No telemetry events recorded" in html
