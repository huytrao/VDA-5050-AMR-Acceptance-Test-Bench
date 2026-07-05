"""Tests for gate_evaluator.rules_loader."""

from pathlib import Path

import pytest
import yaml

from gate_evaluator import rules_loader
from gate_evaluator.constants import DEFAULT_ACCEPTANCE_CRITERIA_PATH


def test_load_rules_reads_the_real_acceptance_criteria_file() -> None:
    rules = rules_loader.load_rules()
    rule_ids = {rule.rule_id for rule in rules}
    assert rule_ids == {
        "VDA-ORD-001",
        "VDA-STA-001",
        "VDA-CON-001",
        "OPS-003",
        "VDA-FAC-001",
        "MSN-005",
        "SAF-001",
        "VDA-ORD-002",
        "GATE-001",
        "GATE-002",
    }


def test_default_path_points_at_standards_acceptance_criteria_yaml() -> None:
    assert DEFAULT_ACCEPTANCE_CRITERIA_PATH.name == "acceptance_criteria.yaml"
    assert DEFAULT_ACCEPTANCE_CRITERIA_PATH.parent.name == "standards"


def test_threshold_rule_parses_numeric_threshold_and_comparator() -> None:
    rules = {rule.rule_id: rule for rule in rules_loader.load_rules()}
    ops_003 = rules["OPS-003"]
    assert ops_003.threshold == 10.0
    assert ops_003.comparator == "<="


def test_boolean_rule_has_no_threshold_or_comparator() -> None:
    rules = {rule.rule_id: rule for rule in rules_loader.load_rules()}
    vda_ord_001 = rules["VDA-ORD-001"]
    assert vda_ord_001.threshold is None
    assert vda_ord_001.comparator is None


def test_missing_file_raises_rules_file_error(tmp_path: Path) -> None:
    with pytest.raises(rules_loader.RulesFileError, match="not found"):
        rules_loader.load_rules(tmp_path / "does-not-exist.yaml")


def test_missing_rules_key_raises_rules_file_error(tmp_path: Path) -> None:
    criteria_file = tmp_path / "acceptance_criteria.yaml"
    criteria_file.write_text(yaml.safe_dump({"not_rules": []}), encoding="utf-8")
    with pytest.raises(rules_loader.RulesFileError, match="top-level 'rules' list"):
        rules_loader.load_rules(criteria_file)


def test_rule_missing_required_field_raises_rules_file_error(tmp_path: Path) -> None:
    criteria_file = tmp_path / "acceptance_criteria.yaml"
    criteria_file.write_text(
        yaml.safe_dump({"rules": [{"rule_id": "X-001", "test_case": "T01"}]}),
        encoding="utf-8",
    )
    with pytest.raises(rules_loader.RulesFileError, match="missing required field"):
        rules_loader.load_rules(criteria_file)


def test_threshold_without_comparator_raises_rules_file_error(tmp_path: Path) -> None:
    criteria_file = tmp_path / "acceptance_criteria.yaml"
    criteria_file.write_text(
        yaml.safe_dump(
            {
                "rules": [
                    {
                        "rule_id": "X-001",
                        "test_case": "T05",
                        "description": "d",
                        "check": "c",
                        "severity": "blocking",
                        "threshold": 1,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(rules_loader.RulesFileError, match="threshold.*comparator"):
        rules_loader.load_rules(criteria_file)


def test_unknown_comparator_raises_rules_file_error(tmp_path: Path) -> None:
    criteria_file = tmp_path / "acceptance_criteria.yaml"
    criteria_file.write_text(
        yaml.safe_dump(
            {
                "rules": [
                    {
                        "rule_id": "X-001",
                        "test_case": "T05",
                        "description": "d",
                        "check": "c",
                        "severity": "blocking",
                        "threshold": 1,
                        "comparator": "!=",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(rules_loader.RulesFileError, match="unknown comparator"):
        rules_loader.load_rules(criteria_file)


def test_duplicate_rule_id_raises_rules_file_error(tmp_path: Path) -> None:
    entry = {
        "rule_id": "X-001",
        "test_case": "T05",
        "description": "d",
        "check": "c",
        "severity": "blocking",
    }
    criteria_file = tmp_path / "acceptance_criteria.yaml"
    criteria_file.write_text(yaml.safe_dump({"rules": [entry, dict(entry)]}), encoding="utf-8")
    with pytest.raises(rules_loader.RulesFileError, match="Duplicate rule_id"):
        rules_loader.load_rules(criteria_file)
