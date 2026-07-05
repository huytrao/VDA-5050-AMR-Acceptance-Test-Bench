"""Tests for report_generator.acceptance_rules."""

from report_generator.acceptance_rules import load_rule_info


def test_load_rule_info_reads_the_real_acceptance_criteria_file() -> None:
    rule_info = load_rule_info()
    assert rule_info["VDA-ORD-001"].description == "Order message accepted and schema-valid"
    assert rule_info["VDA-ORD-001"].test_case == "T01_order_schema_validity"


def test_load_rule_info_covers_every_rule() -> None:
    rule_info = load_rule_info()
    assert len(rule_info) == 10
