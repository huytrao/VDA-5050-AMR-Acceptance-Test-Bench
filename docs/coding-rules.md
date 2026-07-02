# Coding Rules — Quick Reference

Full decision record: [ADR-0007](../adrs/ADR-0007-coding-conventions.md).

| Rule | Convention |
| --- | --- |
| Functions, variables, modules | `snake_case` |
| Classes | `PascalCase` |
| Constants, env vars | `SCREAMING_SNAKE_CASE` |
| MQTT topic segments | `snake_case`, defined once in a shared constants module |
| Type hints | Required on all function signatures |
| Docstrings | Google style, public functions/classes only |
| Config (scenarios, acceptance criteria) | YAML, schema-validated |
| Tests | `pytest`, mirrors source layout, one behavior per test |
| Error handling | No bare `except:`; `None`/sentinel only for documented expected failure |
| Logging | Structured logging, not `print` |
| Import order | stdlib → third-party → ROS 2/MQTT client → internal |
| Tracked TODOs | `# TODO: VDA-XXX` |
