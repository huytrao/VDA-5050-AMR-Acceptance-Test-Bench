# /specs

This folder is the source of truth for the test bench's product and domain rules.

## Standard layers

- `product-vision.md`: goal, context, scope, business value
- `domains.md`: domain entities and relationships (robot, order, state, scenario, report...)
- `user-roles.md`: user roles and permissions
- `features.md`: components, responsibilities, acceptance criteria pointers
- `api-contracts.md`: MQTT/VDA 5050 message contracts and internal component APIs

## Current documents (VDA 5050 AMR Acceptance Test Bench)

- `vda5050-spec.md` — full specification of the test bench (**primary source of truth**)
- `vda5050-protocol-reference.md` — working reference for the VDA 5050 message types this repo
  validates against (non-normative; target protocol version: VDA 5050 3.0.0)

The module files (`product-vision`, `domains`, `user-roles`, `features`, `api-contracts`) are
summaries and always point back to `vda5050-spec.md` for detail.

## Suggested reading order

1. [Product Vision](./product-vision.md) — why this exists
2. [User Roles](./user-roles.md) — who uses the test bench and what they can do
3. [Domains](./domains.md) — the entities: Robot, Order, State, Scenario, Telemetry, Report...
4. [Features](./features.md) — the four components and what each one does
5. [API Contracts](./api-contracts.md) — MQTT topics, message contracts, internal APIs
6. [vda5050-spec.md](./vda5050-spec.md) — **full specification**
7. [vda5050-protocol-reference.md](./vda5050-protocol-reference.md) — VDA 5050 message primer

Also see, outside this folder:

- [/standards/vda5050_test_coverage.md](../standards/vda5050_test_coverage.md) — the T01–T09 test catalog
- [/standards/acceptance_criteria.yaml](../standards/acceptance_criteria.yaml) — machine-readable pass/fail rules
- [/reports/sample_acceptance_report.md](../reports/sample_acceptance_report.md) — example output

## Update principle

1. Write to `vda5050-spec.md` first — this is the single source of truth.
2. Module files are only updated to reflect the new summary.
3. Never let two files describe the same rule differently (SSOT).
