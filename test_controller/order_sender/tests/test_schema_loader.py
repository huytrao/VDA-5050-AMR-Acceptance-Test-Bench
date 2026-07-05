"""Tests for order_sender.schema_loader."""

import pytest

from order_sender import schema_loader


def test_strip_trailing_commas_removes_comma_before_brace() -> None:
    assert schema_loader.strip_trailing_commas('{"a": 1,}') == '{"a": 1}'


def test_strip_trailing_commas_removes_comma_before_bracket_across_lines() -> None:
    assert schema_loader.strip_trailing_commas('[1, 2,\n  ]') == '[1, 2\n  ]'


def test_strip_trailing_commas_preserves_commas_inside_strings() -> None:
    text = '{"description": "values a, b,] and c,}"}'
    assert schema_loader.strip_trailing_commas(text) == text


def test_strip_trailing_commas_preserves_escaped_quote_in_string() -> None:
    text = '{"a": "quote \\" then,}", "b": 1,}'
    assert schema_loader.strip_trailing_commas(text) == '{"a": "quote \\" then,}", "b": 1}'


def test_load_order_schema_tolerates_upstream_trailing_commas() -> None:
    schema = schema_loader.load_schema("order")
    assert schema["title"] == "Order Message"
    assert "orderId" in schema["required"]


def test_load_instant_actions_schema_strict_json() -> None:
    schema = schema_loader.load_schema("instantActions")
    assert "actions" in schema["required"]


def test_load_schema_missing_file_raises() -> None:
    with pytest.raises(FileNotFoundError):
        schema_loader.load_schema("no_such_message")


def test_make_validator_returns_working_validator() -> None:
    validator = schema_loader.make_validator("instantActions")
    assert list(validator.iter_errors({}))  # missing required fields → errors
