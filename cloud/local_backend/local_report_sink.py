"""Local filesystem report sink — replaces Cloud Storage for local runs.

Writes the HTML dashboard and Markdown report for one acceptance run to a
local directory, using the run ID as the subdirectory name so every run is
self-contained and auditable without any cloud credentials.

Output layout::

    <output_dir>/
        <run_id>/
            report.html     ← self-contained HTML dashboard (ADR-0006)
            report.md       ← Markdown summary
            metadata.json   ← run_id, timestamp, robot_id, software_version,
                               decision, rollback_target

The ``metadata.json`` file is machine-readable so downstream tools (CI,
webhook, Slack notifier) can parse the outcome without parsing Markdown or HTML.
"""

import json
import logging
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_HTML_FILENAME = "report.html"
_MARKDOWN_FILENAME = "report.md"
_METADATA_FILENAME = "metadata.json"


@dataclass(frozen=True)
class ReportSinkResult:
    """Paths of the files written by ``LocalReportSink.write``."""

    html_path: Path
    markdown_path: Path
    metadata_path: Path


class LocalReportSink:
    """Writes acceptance report artifacts to the local filesystem.

    Args:
        output_dir: Root directory under which per-run subdirectories are
            created.  Created automatically if it does not exist.
    """

    def __init__(self, output_dir: Path) -> None:
        self._output_dir = Path(output_dir)

    def write(
        self,
        run_id: str,
        html: str,
        markdown: str,
        metadata: dict[str, Any],
    ) -> ReportSinkResult:
        """Write HTML, Markdown, and JSON metadata for one run.

        Args:
            run_id: Unique run identifier; used as the subdirectory name.
            html: Rendered HTML dashboard string.
            markdown: Rendered Markdown report string.
            metadata: Dict of scalar fields (run_id, timestamp, robot_id,
                software_version, decision, rollback_target, etc.).

        Returns:
            Paths of the three written files.
        """
        run_dir = self._output_dir / run_id
        run_dir.mkdir(parents=True, exist_ok=True)

        html_path = run_dir / _HTML_FILENAME
        md_path = run_dir / _MARKDOWN_FILENAME
        meta_path = run_dir / _METADATA_FILENAME

        html_path.write_text(html, encoding="utf-8")
        md_path.write_text(markdown, encoding="utf-8")
        meta_path.write_text(
            json.dumps(metadata, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        logger.info(
            "Acceptance report written locally",
            extra={
                "run_id": run_id,
                "html": str(html_path),
                "markdown": str(md_path),
                "metadata": str(meta_path),
            },
        )
        return ReportSinkResult(
            html_path=html_path,
            markdown_path=md_path,
            metadata_path=meta_path,
        )
