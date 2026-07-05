"""Renders an ``AcceptanceReport`` as the HTML visualization dashboard (ADR-0006).

Per that ADR: a pass/fail summary per test case (T01-T09), a telemetry
timeline for the run, and a connection-loss/recovery chart for T03 - legible
without VDA 5050 knowledge, consistent light/dark styling, no external
dependencies (self-contained, matches this repo's existing ``slide.html``
approach to dependency-free HTML artifacts).
"""

from collections.abc import Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any, NamedTuple

import jinja2

from report_generator.models import AcceptanceReport, RuleOutcome

_TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"
_TEMPLATE_NAME = "dashboard.html.j2"

_environment = jinja2.Environment(
    loader=jinja2.FileSystemLoader(_TEMPLATE_DIR),
    trim_blocks=True,
    lstrip_blocks=True,
    autoescape=jinja2.select_autoescape(enabled_extensions=("html", "j2")),
)

_CONNECTION_TOPIC_SUFFIX = "/connection"


class _TestCaseSummary(NamedTuple):
    name: str
    rule_ids: list[str]
    passed: bool
    failures: list[RuleOutcome]


class _ConnectionSegment(NamedTuple):
    state: str
    observed_at: str
    duration_seconds: float
    width_percent: float


def _summarize_by_test_case(report: AcceptanceReport) -> list[_TestCaseSummary]:
    """Group rule outcomes by test case, in first-seen order."""
    order: list[str] = []
    rule_ids_by_case: dict[str, list[str]] = {}
    passed_by_case: dict[str, bool] = {}
    failures_by_case: dict[str, list[RuleOutcome]] = {}
    for rule in report.rule_outcomes:
        if rule.test_case not in rule_ids_by_case:
            order.append(rule.test_case)
            rule_ids_by_case[rule.test_case] = []
            passed_by_case[rule.test_case] = True
            failures_by_case[rule.test_case] = []
        rule_ids_by_case[rule.test_case].append(rule.rule_id)
        if not rule.passed:
            passed_by_case[rule.test_case] = False
            failures_by_case[rule.test_case].append(rule)
    return [
        _TestCaseSummary(
            name=case,
            rule_ids=rule_ids_by_case[case],
            passed=passed_by_case[case],
            failures=failures_by_case[case],
        )
        for case in order
    ]


def _connection_segments(
    telemetry_events: Sequence[Mapping[str, Any]],
) -> list[_ConnectionSegment]:
    """Build proportional-width segments for the T03 connection-loss chart.

    Args:
        telemetry_events: Every telemetry event for the run, each expected to
            have ``topic``, ``source``, ``payload``, and ``observed_at`` keys
            (matching ``telemetry_ingestor.TelemetryEvent``'s field names -
            not imported directly since that package sits on a different
            branch at the time this was written).

    Returns:
        One segment per Connection message, in order, with a duration and
        percentage width proportional to the time until the next Connection
        message (the last segment gets a nominal, non-zero width).
    """
    connection_events = [
        event
        for event in telemetry_events
        if str(event.get("topic", "")).endswith(_CONNECTION_TOPIC_SUFFIX)
    ]
    if not connection_events:
        return []

    timestamps = [
        datetime.fromisoformat(str(event["observed_at"]).replace("Z", "+00:00"))
        for event in connection_events
    ]
    total_span = max((timestamps[-1] - timestamps[0]).total_seconds(), 1.0)

    durations: list[float] = []
    for index in range(len(timestamps)):
        if index + 1 < len(timestamps):
            durations.append((timestamps[index + 1] - timestamps[index]).total_seconds())
        else:
            durations.append(max(total_span * 0.05, 0.1))
    total_duration = sum(durations)

    return [
        _ConnectionSegment(
            state=str(event.get("payload", {}).get("connectionState", "UNKNOWN")),
            observed_at=str(event["observed_at"]),
            duration_seconds=round(duration, 1),
            width_percent=round(100 * duration / total_duration, 2),
        )
        for event, duration in zip(connection_events, durations)
    ]


def render_html(
    report: AcceptanceReport,
    telemetry_events: Sequence[Mapping[str, Any]] = (),
) -> str:
    """Render an ``AcceptanceReport`` as the HTML visualization dashboard.

    Args:
        report: The report to render.
        telemetry_events: Every telemetry event for the run (see
            ``telemetry_ingestor.TelemetryEvent`` for the expected shape:
            ``topic``, ``source``, ``payload``, ``observed_at``), used for
            the telemetry timeline and the T03 connection-loss/recovery
            chart. Optional - an empty dashboard section renders if omitted.

    Returns:
        The rendered, self-contained HTML document (no external CSS/JS/font
        dependencies).
    """
    template = _environment.get_template(_TEMPLATE_NAME)
    return template.render(
        report=report,
        test_case_summaries=_summarize_by_test_case(report),
        connection_segments=_connection_segments(telemetry_events),
        telemetry_events=telemetry_events,
    )
