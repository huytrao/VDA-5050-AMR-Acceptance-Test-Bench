"""Tests for scenario_runner.factsheet_validator (T04)."""

from typing import Any

from scenario_runner.factsheet_validator import validate_factsheet

VALID_FACTSHEET: dict[str, Any] = {
    "headerId": 0,
    "timestamp": "2026-07-05T00:00:00.000Z",
    "version": "3.0.0",
    "manufacturer": "acme",
    "serialNumber": "amr-01",
    "typeSpecification": {
        "seriesName": "Waffle",
        # The vendored schema's `required` list names this field
        # "mobileRobotKinematic" (singular) while its own `properties` block
        # defines "mobileRobotKinematics" (plural) - an upstream inconsistency
        # in specs/schemas/vda5050-3.0.0/factsheet.schema.json (see that
        # folder's README). Both keys are provided so this fixture is valid
        # against `required` and matches the documented property name.
        "mobileRobotKinematic": "DIFFERENTIAL",
        "mobileRobotKinematics": "DIFFERENTIAL",
        "mobileRobotClass": "CARRIER",
        "maximumLoadMass": 0.0,
        "localizationTypes": ["NATURAL"],
        "navigationTypes": ["FREELY_NAVIGATING"],
    },
    "physicalParameters": {
        "minimumSpeed": 0.0,
        "maximumSpeed": 0.22,
        "maximumAcceleration": 1.0,
        "maximumDeceleration": 1.0,
        "minimumHeight": 0.0,
        "maximumHeight": 0.192,
        "width": 0.281,
        "length": 0.281,
    },
    "protocolLimits": {
        "maximumStringLengths": {},
        "maximumArrayLengths": {},
        "timing": {
            "minimumOrderInterval": 0.1,
            "minimumStateInterval": 0.1,
        },
    },
    "protocolFeatures": {
        "optionalParameters": [],
        "mobileRobotActions": [],
    },
    "mobileRobotGeometry": {},
    "loadSpecification": {},
}


def test_valid_factsheet_passes() -> None:
    result = validate_factsheet(VALID_FACTSHEET)
    assert result.valid is True
    assert result.errors == []


def test_none_factsheet_fails_with_timeout_reason() -> None:
    result = validate_factsheet(None)
    assert result.valid is False
    assert "timeout" in result.errors[0]


def test_factsheet_missing_required_schema_field_fails() -> None:
    incomplete = {key: value for key, value in VALID_FACTSHEET.items() if key != "physicalParameters"}
    result = validate_factsheet(incomplete)
    assert result.valid is False
    assert result.errors


def test_factsheet_with_wrong_field_type_fails_schema_validation() -> None:
    invalid = dict(VALID_FACTSHEET)
    invalid["typeSpecification"] = "not-an-object"
    result = validate_factsheet(invalid)
    assert result.valid is False
    assert any("typeSpecification" in error for error in result.errors)
