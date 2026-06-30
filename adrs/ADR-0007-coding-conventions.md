# ADR-0007: Coding Conventions

## Status

Accepted

## Decision

- **Naming**: `snake_case` for functions, variables, modules, and MQTT topic segments;
  `PascalCase` for classes; `SCREAMING_SNAKE_CASE` for constants and env vars
- **Type hints**: required on all function signatures; no untyped public functions
- **Docstrings**: Google style, on every public function/class; skip on private helpers whose name
  already says what they do
- **ROS 2 nodes**: one responsibility per node; parameters via ROS 2 parameter files, never
  hardcoded; topic name strings imported from a single shared constants module, never duplicated
  as literals
- **Config**: scenario definitions (`simulation/scenarios/*.yaml`) and acceptance criteria
  (`standards/acceptance_criteria.yaml`) are YAML, validated against a schema before use
- **Tests**: `pytest`, directory structure mirrors source (`test_controller/order_sender/tests/`,
  etc.), behavior-focused test names, one behavior asserted per test
- **Errors**: no bare `except:`; raise with a clear message; return `None` (or an explicit
  documented sentinel) only for expected/documented failure modes, never to silently swallow an
  unexpected one
- **Logging**: structured logging (not `print`) for anything running as part of a test run, so
  `cloud/telemetry_ingestor` can capture it
- **Imports**: standard library → third-party → ROS 2/MQTT client libraries → internal modules,
  each group separated by a blank line
- **Comments**: English; `# TODO: VDA-XXX` for tracked follow-ups referencing a task ID

## Rationale

The bench's job is to hold AMR vendors to a conformance standard; its own code should model the
same discipline — explicit types, no silent failure, no undocumented config.

## Quick reference

See [/docs/coding-rules.md](../docs/coding-rules.md) for a condensed cheat sheet.
