"""Renders an ``AcceptanceReport`` as the Markdown audit artifact (ADR-0006).

Structure matches ``reports/sample_acceptance_report.md`` exactly: Standard,
Robot, Software version, Test environment, Cloud backend, Result, Failed
(rule IDs + evidence), Passed (rule IDs), Decision, Rollback target.
"""

from pathlib import Path

import jinja2

from report_generator.models import AcceptanceReport

_TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"
_TEMPLATE_NAME = "acceptance_report.md.j2"

_environment = jinja2.Environment(
    loader=jinja2.FileSystemLoader(_TEMPLATE_DIR),
    trim_blocks=True,
    lstrip_blocks=True,
    autoescape=False,
)


def render_markdown(report: AcceptanceReport) -> str:
    """Render an ``AcceptanceReport`` as the Markdown acceptance report.

    Args:
        report: The report to render.

    Returns:
        The rendered Markdown document, matching
        ``reports/sample_acceptance_report.md``'s section structure.
    """
    template = _environment.get_template(_TEMPLATE_NAME)
    return template.render(report=report)
