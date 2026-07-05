"""Local-first acceptance pipeline — wires SQLite + filesystem into full_suite.

This module is the single integration point for running the complete VDA-5050
acceptance pipeline (T01-T09) without any Google Cloud dependency.

It exposes one public factory, ``make_local_artifact_generator``, that returns
an ``ArtifactGenerator`` callable compatible with
``scenario_runner.full_suite.run_full_suite``.

Usage::

    from pathlib import Path
    from local_backend.local_pipeline import make_local_artifact_generator, LocalPipelineConfig
    from scenario_runner.full_suite import SuiteRunContext, run_full_suite

    config = LocalPipelineConfig(
        db_path=Path("./runs/vda5050_bench.db"),
        output_dir=Path("./runs/reports"),
    )
    artifact_gen = make_local_artifact_generator(config)

    result = run_full_suite(
        context=SuiteRunContext(...),
        backend=my_backend,          # FullSuiteBackend implementation
        artifact_generator=artifact_gen,
    )
    print(result.decision)           # 'PASS' or 'FAIL'

Switching to GCP later only requires replacing ``make_local_artifact_generator``
with a ``make_gcp_artifact_generator`` from a future ``cloud.gcp_pipeline``
module — ``run_full_suite`` and all scenario code are unchanged.
"""

import logging
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gate_evaluator.rules_loader import load_rules
from local_backend.local_report_sink import LocalReportSink
from local_backend.sqlite_release_ledger import SqliteReleaseLedger, SqliteReleaseLedgerWriter
from local_backend.sqlite_telemetry_store import SqliteTelemetryStore
from report_generator.pipeline import AcceptanceRunInput, generate_acceptance_artifacts
from scenario_runner.full_suite import AcceptanceArtifactsLike, SuiteRunContext

logger = logging.getLogger(__name__)

_DEFAULT_RULES_PATH = (
    Path(__file__).resolve().parents[2] / "standards" / "acceptance_criteria.yaml"
)
_DEFAULT_DB_PATH = Path("./runs/vda5050_bench.db")
_DEFAULT_OUTPUT_DIR = Path("./runs/reports")


@dataclass(frozen=True)
class LocalPipelineConfig:
    """Configuration for the local-first acceptance pipeline.

    Attributes:
        db_path: Path to the SQLite database file.  Created on first run.
        output_dir: Directory where per-run report subdirectories are written.
        rules_path: Path to ``acceptance_criteria.yaml``.  Defaults to the
            repo-standard location at ``standards/acceptance_criteria.yaml``.
    """

    db_path: Path = _DEFAULT_DB_PATH
    output_dir: Path = _DEFAULT_OUTPUT_DIR
    rules_path: Path = _DEFAULT_RULES_PATH


class _LocalArtifactGenerator:
    """Internal callable that satisfies the ``ArtifactGenerator`` Protocol.

    Constructed by ``make_local_artifact_generator``; callers interact only
    with the returned callable, not this class directly.
    """

    def __init__(self, config: LocalPipelineConfig) -> None:
        self._rules = load_rules(config.rules_path)
        self._ledger = SqliteReleaseLedger(config.db_path)
        self._ledger_writer = SqliteReleaseLedgerWriter(config.db_path)
        self._telemetry_store = SqliteTelemetryStore(config.db_path)
        self._report_sink = LocalReportSink(config.output_dir)

    def __call__(
        self,
        context: SuiteRunContext,
        checks: Mapping[str, Any],
    ) -> AcceptanceArtifactsLike:
        """Evaluate one suite result, render reports, and write all artifacts.

        Args:
            context: Run identity and version metadata.
            checks: T01-T07 observed check values keyed by check name.

        Returns:
            An object satisfying ``AcceptanceArtifactsLike`` with a
            ``gate_result`` attribute (``decision``, ``rollback_target``).
        """
        telemetry_events = [
            {
                "run_id": e.run_id,
                "source": e.source,
                "topic": e.topic,
                "payload": e.payload,
                "observed_at": e.observed_at,
            }
            for e in self._telemetry_store.get_events(context.run_id)
        ]

        run_input = AcceptanceRunInput(
            run_id=context.run_id,
            timestamp=context.timestamp,
            robot_id=context.robot_id,
            software_version=context.software_version,
            checks=checks,
            telemetry_events=telemetry_events,
            cloud_backend="Local (SQLite + filesystem)",
        )

        artifacts = generate_acceptance_artifacts(
            run=run_input,
            rules=self._rules,
            release_ledger=self._ledger,
            release_ledger_writer=self._ledger_writer,
        )

        sink_result = self._report_sink.write(
            run_id=context.run_id,
            html=artifacts.html,
            markdown=artifacts.markdown,
            metadata={
                "run_id": context.run_id,
                "timestamp": context.timestamp,
                "robot_id": context.robot_id,
                "software_version": context.software_version,
                "decision": artifacts.gate_result.decision,
                "rollback_target": artifacts.gate_result.rollback_target,
                "failed_rules": [
                    {"rule_id": f.rule_id, "reason": f.reason}
                    for f in artifacts.gate_result.failed_rules
                ],
            },
        )

        logger.info(
            "Local pipeline complete",
            extra={
                "run_id": context.run_id,
                "decision": artifacts.gate_result.decision,
                "html_report": str(sink_result.html_path),
            },
        )
        return artifacts


def make_local_artifact_generator(
    config: LocalPipelineConfig | None = None,
) -> _LocalArtifactGenerator:
    """Return an ``ArtifactGenerator`` that runs entirely on local storage.

    Args:
        config: Pipeline configuration.  Uses sensible defaults if omitted
            (SQLite at ``./runs/vda5050_bench.db``, reports at
            ``./runs/reports/``).

    Returns:
        A callable satisfying the ``ArtifactGenerator`` Protocol from
        ``scenario_runner.full_suite``.
    """
    return _LocalArtifactGenerator(config or LocalPipelineConfig())
