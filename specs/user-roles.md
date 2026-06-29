# User Roles

This document describes the user roles and their scope of authority around the test bench.

## Roles

- `Deployment Engineer`: runs the acceptance test bench against a candidate robot/software
  version before it is accepted for fleet release; triages failures
- `AMR Integrator / Vendor`: provides the robot (real or simulated) and its ROS 2 stack
  (`ros2_ws/src/robot_adapter`); consumes VDA 5050 orders and must publish conformant state/connection/factsheet
  messages
- `QA / Test Engineer`: authors and maintains scenarios (`ros2_ws/src/simulation/scenarios`), the test catalog
  (`standards/vda5050_test_coverage.md`), and acceptance rules (`standards/acceptance_criteria.yaml`)
- `Fleet Release Manager`: reviews the acceptance report, makes the go/no-go deployment decision,
  and owns the rollback decision on FAIL
- `CI/CD Pipeline` (automated actor): triggers a test bench run on a new software version and
  consumes the `cloud/gate_evaluator` decision to block or allow deployment

## Permission matrix (RBAC)

| Capability | Deployment Engineer | AMR Integrator | QA/Test Engineer | Fleet Release Manager | CI/CD |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Trigger a test bench run | ✓ | | | | ✓ |
| Modify scenarios / test catalog | | | ✓ | | |
| Modify acceptance criteria (`acceptance_criteria.yaml`) | | | ✓ | ✓ | |
| View acceptance report | ✓ | ✓ | ✓ | ✓ | ✓ |
| Approve production deployment (PASS) | | | | ✓ | ✓ (gated) |
| Approve rollback (FAIL) | | | | ✓ | ✓ (gated) |
| Provide/patch robot adapter code | | ✓ | | | |

## Current documents

Detailed specification lives in:

- [vda5050-spec.md](./vda5050-spec.md)
