# Product Vision

This document describes the business-level goal of the test bench.

## Role of this file

- Starting point for understanding what problem the product solves
- Describes context, goals, scope, and constraints
- Sits above `features.md` and `api-contracts.md`

## Problem

When a factory wants to deploy a new AMR (Autonomous Mobile Robot) or update an existing AMR's
software version, the deployment team must answer one question:

> Can this robot correctly join the fleet without violating the release gate?

A simple Gazebo demo is not enough. The robot must prove that it can:

- receive VDA 5050 orders,
- publish valid state and connection messages,
- expose its capabilities through factsheet data,
- execute warehouse missions,
- recover from MQTT/network failure,
- provide telemetry evidence,
- and produce an acceptance report before production deployment.

## Goal

Automate the pre-deployment acceptance process so that no AMR or AMR software update reaches the
production fleet without passing a repeatable, evidenced, VDA 5050 3.0.0-aligned test suite.
Automating this removes reliance on a demo that "looked fine" and replaces it with a PASS/FAIL
decision backed by conformance tests, mission scenarios, and telemetry.

## Business value

- Prevents non-conformant or operationally unfit robot builds from entering a live fleet
- Turns an ad hoc integration sign-off into a repeatable, auditable gate
- Gives a clear rollback path when a new software version regresses behavior
- Produces evidence (telemetry, reports) usable for audits and vendor accountability

## Presentation goal

The acceptance report is not only a compliance artifact — it must also be demo-able. Alongside the
Markdown report, `cloud/report_generator` produces a visual dashboard (pass/fail per test case,
telemetry timeline, connection-loss/recovery chart) that a non-technical audience — e.g. a
recruiter or hiring manager reviewing this project as a portfolio piece — can look at and
immediately understand: what was tested, what passed, what failed, and why the release decision
was made. See [features.md](./features.md) and
[ADR-0006](./../adrs/ADR-0006-report-format.md).

## Scope

In scope:

- VDA 5050 message conformance (order, state, connection, factsheet)
- Mission-level acceptance against a simulated warehouse (Gazebo)
- MQTT failure/recovery behavior
- Telemetry collection during test runs
- PASS/FAIL acceptance report generation and rollback recommendation

Out of scope (for now):

- Physical/production fleet execution (the bench targets a ROS 2/Gazebo simulated AMR)
- Multi-robot fleet coordination testing
- Long-term production monitoring (this is a pre-deployment gate, not a runtime observability system)
- Functional-safety certification; VDA 5050 is a communication interface, not a safety standard
- Secured MQTT transport (TLS, username/password, or client-cert auth). MVP assumes a local,
  unauthenticated broker. A real production fleet would require this — track it as a backlog item
  (see `planning/backlog.md`) before the bench is used to accept robots for a production MQTT
  broker that enforces auth.

## Current documents

Detailed content is described in:

- [vda5050-spec.md](./vda5050-spec.md) — full specification (**primary source of truth**)
- [vda5050-protocol-reference.md](./vda5050-protocol-reference.md) — VDA 5050 message primer
- [/standards/vda5050_test_coverage.md](../standards/vda5050_test_coverage.md) — T01–T09 test catalog
