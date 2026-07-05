"""report_generator — builds the VDA 5050 conformance + mission acceptance report.

See ``cloud/report_generator/README.md`` and ``adrs/ADR-0006-report-format.md``.
"""

from report_generator.acceptance_rules import RuleInfo, load_rule_info
from report_generator.html_renderer import render_html
from report_generator.markdown_renderer import render_markdown
from report_generator.models import AcceptanceReport, RuleOutcome
from report_generator.release_ledger_writer import (
    InMemoryReleaseLedgerWriter,
    ReleaseLedgerRecord,
    ReleaseLedgerWriter,
)

__all__ = [
    "AcceptanceReport",
    "InMemoryReleaseLedgerWriter",
    "ReleaseLedgerRecord",
    "ReleaseLedgerWriter",
    "RuleInfo",
    "RuleOutcome",
    "load_rule_info",
    "render_html",
    "render_markdown",
]
