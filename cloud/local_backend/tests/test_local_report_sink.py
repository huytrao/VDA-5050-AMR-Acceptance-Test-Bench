"""Tests for LocalReportSink."""

import json

import pytest

from local_backend.local_report_sink import LocalReportSink


@pytest.fixture()
def sink(tmp_path):
    return LocalReportSink(tmp_path / "reports")


def test_write_creates_run_subdirectory(sink, tmp_path):
    sink.write("run-001", html="<html/>", markdown="# Report", metadata={"decision": "PASS"})

    run_dir = tmp_path / "reports" / "run-001"
    assert run_dir.is_dir()


def test_write_produces_three_files(sink, tmp_path):
    sink.write("run-002", html="<html/>", markdown="# Report", metadata={})

    run_dir = tmp_path / "reports" / "run-002"
    assert (run_dir / "report.html").exists()
    assert (run_dir / "report.md").exists()
    assert (run_dir / "metadata.json").exists()


def test_html_content_is_preserved(sink, tmp_path):
    html = "<html><body>PASS</body></html>"
    sink.write("run-003", html=html, markdown="", metadata={})

    content = (tmp_path / "reports" / "run-003" / "report.html").read_text(encoding="utf-8")
    assert content == html


def test_markdown_content_is_preserved(sink, tmp_path):
    md = "# AMR Acceptance Report\n\n**PASS**"
    sink.write("run-004", html="", markdown=md, metadata={})

    content = (tmp_path / "reports" / "run-004" / "report.md").read_text(encoding="utf-8")
    assert content == md


def test_metadata_is_valid_json(sink, tmp_path):
    meta = {"run_id": "run-005", "decision": "FAIL", "rollback_target": "v1.0.0"}
    sink.write("run-005", html="", markdown="", metadata=meta)

    raw = (tmp_path / "reports" / "run-005" / "metadata.json").read_text(encoding="utf-8")
    parsed = json.loads(raw)
    assert parsed == meta


def test_returns_correct_paths(sink, tmp_path):
    result = sink.write("run-006", html="", markdown="", metadata={})

    run_dir = tmp_path / "reports" / "run-006"
    assert result.html_path == run_dir / "report.html"
    assert result.markdown_path == run_dir / "report.md"
    assert result.metadata_path == run_dir / "metadata.json"


def test_output_dir_created_automatically(tmp_path):
    nested_sink = LocalReportSink(tmp_path / "a" / "b" / "c")
    nested_sink.write("run-007", html="", markdown="", metadata={})
    assert (tmp_path / "a" / "b" / "c" / "run-007" / "report.html").exists()


def test_overwrite_existing_run_replaces_files(sink, tmp_path):
    sink.write("run-008", html="v1", markdown="v1", metadata={"v": 1})
    sink.write("run-008", html="v2", markdown="v2", metadata={"v": 2})

    content = (tmp_path / "reports" / "run-008" / "report.html").read_text(encoding="utf-8")
    assert content == "v2"
