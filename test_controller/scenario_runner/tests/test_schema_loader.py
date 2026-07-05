"""Tests for scenario_runner.schema_loader."""

import pytest

from scenario_runner.schema_loader import load_schema, make_validator, strip_trailing_commas


class TestStripTrailingCommas:
    def test_removes_trailing_comma_in_object(self) -> None:
        assert strip_trailing_commas('{"a": 1,}') == '{"a": 1}'

    def test_removes_trailing_comma_in_array(self) -> None:
        assert strip_trailing_commas("[1, 2,]") == "[1, 2]"

    def test_removes_trailing_comma_before_newline_and_close(self) -> None:
        assert strip_trailing_commas('{"a": 1,\n}') == '{"a": 1\n}'

    def test_preserves_comma_inside_string_value(self) -> None:
        text = '{"description": "a, b, c,]"}'
        assert strip_trailing_commas(text) == text

    def test_preserves_escaped_quote_inside_string(self) -> None:
        text = '{"a": "say \\"hi,\\",]"}'
        assert strip_trailing_commas(text) == text

    def test_leaves_valid_json_unchanged(self) -> None:
        text = '{"a": [1, 2], "b": {"c": 3}}'
        assert strip_trailing_commas(text) == text


class TestLoadSchema:
    def test_loads_order_schema_despite_trailing_commas(self) -> None:
        schema = load_schema("order")
        assert "orderId" in schema["required"]

    def test_loads_strict_valid_state_schema(self) -> None:
        schema = load_schema("state")
        assert "safetyState" in schema["required"]

    def test_unknown_message_type_raises(self) -> None:
        with pytest.raises(FileNotFoundError):
            load_schema("no_such_message")


def test_make_validator_returns_working_validator() -> None:
    validator = make_validator("state")
    assert list(validator.iter_errors({}))  # empty object violates required fields
