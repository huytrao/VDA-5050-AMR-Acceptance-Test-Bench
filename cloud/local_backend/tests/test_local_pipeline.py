"""Integration tests for make_local_artifact_generator.

Verifies that the local-first pipeline factory wires all local implementations
correctly so that a single call to the returned callable produces:
- A gate_result with a non-None decision attribute.
- An HTML report file written to the configured output_dir.
- A metadata.json file containing the expected keys.

These tests run in any Python environment; they do NOT require Google Cloud,
MQTT, or ROS 2.  They use a tmp_path fixture for full isolation.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from local_backend.local_pipeline import LocalPipelineConfig, make_local_artifact_generator
from scenario_runner.full_suite import SuiteRunContext

# ---------------------------------------------------------------------------
# Shared helpers / fixtures
# ---------------------------------------------------------------------------

_RULES_PATH = Path(__file__).resolve().parents[3] / "standards" / "acceptance_criteria.yaml"


def _make_config(tmp_path: Path) -> LocalPipelineConfig:
    """Return a LocalPipelineConfig scoped to tmp_path for test isolation."""
    return LocalPipelineConfig(
        db_path=tmp_path / "bench.db",
        output_dir=tmp_path / "reports",
        rules_path=_RULES_PATH,
    )


def _passing_checks() -> dict[str, object]:
    """Return a minimal set of checks that satisfy all blocking acceptance rules."""
    return {
        "order_schema_valid": True,
        "state_schema_valid": True,
        "connection_schema_valid": True,
        "reconnect_time_seconds": 5.0,
        "factsheet_available": True,
        "mission_completed": True,
        "collision_count": 0,
        "stale_order_rejected": True,
    }


def _failing_checks() -> dict[str, object]:
    """Return a check set that will cause the gate to emit FAIL."""
    checks = _passing_checks()
    checks["order_schema_valid"] = False
    return checks


def _context(run_id: str = "test-run-001") -> SuiteRunContext:
    return SuiteRunContext(
        run_id=run_id,
        timestamp="2026-07-06T00:00:00Z",
        robot_id="AMR-TEST-001",
        software_version="v1.0.0-test",
    )


# ---------------------------------------------------------------------------
# Factory contract tests
# ---------------------------------------------------------------------------


def test_make_local_artifact_generator_returns_callable(tmp_path: Path) -> None:
    """make_local_artifact_generator must return an object that is callable."""
    config = _make_config(tmp_path)
    generator = make_local_artifact_generator(config)

    assert callable(generator)


def test_make_local_artifact_generator_accepts_no_config() -> None:
    """Factory with no arguments must not raise (uses defaults)."""
    # We only construct it — don't call it to avoid touching the CWD.
    generator = make_local_artifact_generator()
    assert callable(generator)


# ---------------------------------------------------------------------------
# Returned artifacts: gate_result.decision
# ---------------------------------------------------------------------------


def test_gate_result_decision_is_pass_when_all_checks_pass(tmp_path: Path) -> None:
    """Artifacts have gate_result.decision='PASS' when all checks pass."""
    generator = make_local_artifact_generator(_make_config(tmp_path))
    artifacts = generator(_context(), _passing_checks())

    assert artifacts.gate_result.decision == "PASS"


def test_gate_result_decision_is_fail_when_a_blocking_check_fails(tmp_path: Path) -> None:
    """Artifacts have gate_result.decision='FAIL' when a blocking check fails."""
    generator = make_local_artifact_generator(_make_config(tmp_path))
    artifacts = generator(_context(), _failing_checks())

    assert artifacts.gate_result.decision == "FAIL"


def test_gate_result_has_decision_attribute_on_artifacts(tmp_path: Path) -> None:
    """Returned artifact object exposes gate_result.decision without AttributeError."""
    generator = make_local_artifact_generator(_make_config(tmp_path))
    artifacts = generator(_context(), _passing_checks())

    decision = artifacts.gate_result.decision
    assert decision in {"PASS", "FAIL"}


# ---------------------------------------------------------------------------
# Filesystem artifacts: HTML report
# ---------------------------------------------------------------------------


def test_html_report_file_is_written_to_output_dir(tmp_path: Path) -> None:
    """An HTML report file is created inside the run subdirectory."""
    config = _make_config(tmp_path)
    generator = make_local_artifact_generator(config)
    run_id = "html-report-test"
    generator(_context(run_id), _passing_checks())

    html_path = config.output_dir / run_id / "report.html"
    assert html_path.exists(), f"Expected HTML report at {html_path}"


def test_html_report_contains_robot_id(tmp_path: Path) -> None:
    """The HTML report body references the robot ID from the run context."""
    config = _make_config(tmp_path)
    generator = make_local_artifact_generator(config)
    run_id = "html-content-test"
    ctx = _context(run_id)
    generator(ctx, _passing_checks())

    html = (config.output_dir / run_id / "report.html").read_text(encoding="utf-8")
    assert ctx.robot_id in html


# ---------------------------------------------------------------------------
# Filesystem artifacts: metadata.json
# ---------------------------------------------------------------------------


def test_metadata_json_is_written_to_output_dir(tmp_path: Path) -> None:
    """A metadata.json file is created inside the run subdirectory."""
    config = _make_config(tmp_path)
    generator = make_local_artifact_generator(config)
    run_id = "metadata-test"
    generator(_context(run_id), _passing_checks())

    meta_path = config.output_dir / run_id / "metadata.json"
    assert meta_path.exists(), f"Expected metadata.json at {meta_path}"


def test_metadata_json_contains_required_keys(tmp_path: Path) -> None:
    """metadata.json must contain run_id, decision, robot_id, software_version."""
    config = _make_config(tmp_path)
    generator = make_local_artifact_generator(config)
    run_id = "metadata-keys-test"
    ctx = _context(run_id)
    generator(ctx, _passing_checks())

    raw = (config.output_dir / run_id / "metadata.json").read_text(encoding="utf-8")
    meta = json.loads(raw)

    required_keys = {"run_id", "decision", "robot_id", "software_version"}
    for key in required_keys:
        assert key in meta, f"Key '{key}' missing from metadata.json"


def test_metadata_json_run_id_matches_context(tmp_path: Path) -> None:
    """The run_id in metadata.json matches the SuiteRunContext.run_id."""
    config = _make_config(tmp_path)
    generator = make_local_artifact_generator(config)
    run_id = "run-id-match-test"
    generator(_context(run_id), _passing_checks())

    raw = (config.output_dir / run_id / "metadata.json").read_text(encoding="utf-8")
    meta = json.loads(raw)

    assert meta["run_id"] == run_id


def test_metadata_json_decision_matches_gate_result(tmp_path: Path) -> None:
    """The decision in metadata.json matches the gate_result.decision."""
    config = _make_config(tmp_path)
    generator = make_local_artifact_generator(config)
    run_id = "decision-match-test"
    ctx = _context(run_id)
    artifacts = generator(ctx, _passing_checks())

    raw = (config.output_dir / run_id / "metadata.json").read_text(encoding="utf-8")
    meta = json.loads(raw)

    assert meta["decision"] == artifacts.gate_result.decision


# ---------------------------------------------------------------------------
# Multiple runs isolation
# ---------------------------------------------------------------------------


def test_two_runs_produce_separate_output_directories(tmp_path: Path) -> None:
    """Two calls with different run IDs create two separate report directories."""
    config = _make_config(tmp_path)
    generator = make_local_artifact_generator(config)

    generator(_context("run-a"), _passing_checks())
    generator(_context("run-b"), _passing_checks())

    assert (config.output_dir / "run-a" / "report.html").exists()
    assert (config.output_dir / "run-b" / "report.html").exists()
