"""scenario_runner — orchestrates the T01–T09 test catalog.

Currently implemented: the conformance validators from
``specs/api-contracts.md``, the isolated T01 (order_schema_validity) runner,
and gate-check export helpers. See ``README.md`` in this package for the
component's full scope.

The T01 runner is intentionally not re-exported here: importing it from the
package ``__init__`` would trigger Python's double-import RuntimeWarning when
the module is executed via ``python -m scenario_runner.t01_order_schema_validity``.
Import it directly from ``scenario_runner.t01_order_schema_validity``.
"""

from scenario_runner.gate_checks import (
    ScenarioCheck,
    build_checks,
    build_evidence_by_check,
    build_gate_report,
    check_from_t01_result,
    check_from_validation_result,
    metric_check,
)
from scenario_runner.full_suite import (
    FullSuiteResult,
    SuiteRunContext,
    run_full_suite,
)
from scenario_runner.state_listener import MqttStateListener, StateListenerError
from scenario_runner.validators import (
    ValidationResult,
    validate_order_schema,
    validate_state_message,
)

__all__ = [
    "MqttStateListener",
    "ScenarioCheck",
    "StateListenerError",
    "FullSuiteResult",
    "SuiteRunContext",
    "build_checks",
    "build_evidence_by_check",
    "build_gate_report",
    "check_from_t01_result",
    "check_from_validation_result",
    "metric_check",
    "run_full_suite",
    "ValidationResult",
    "validate_order_schema",
    "validate_state_message",
]
