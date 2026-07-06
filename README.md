# VDA 5050 AMR Acceptance Test Bench

![AMR acceptance test bench — a mobile robot routed A → B → C with live conformance checks streamed to the cloud](./assets/amr-acceptance-hero.png)

A pre-deployment acceptance system for AMR (Autonomous Mobile Robot) fleet integration. Before a
new robot or a new robot-software version is trusted on a real factory floor, this bench drives it
through a standard **VDA 5050 3.0.0** order/state/connection/factsheet exchange plus a set of
factory-like mission scenarios in a ROS 2 + Gazebo simulation, records everything as telemetry, and
turns the result into a single **PASS / FAIL** release decision — with a rollback recommendation
when the candidate version fails.

See [problem_statement.md](./problem_statement.md) for the full motivation.

## Why this exists

Fleet operators integrate robots from multiple vendors, each shipping their own firmware/software
version. VDA 5050 standardizes the message contract between an AMR and a fleet master, but
standardizing the *message format* does not guarantee a given robot *actually implements it
correctly*, or that a *new software version* doesn't regress mission-critical behavior (mission
completion, obstacle handling, reconnection after a network blip). This bench is the automated gate
between "robot vendor says it's VDA 5050 compliant" and "robot is allowed to join the production
fleet."

## Architecture

Three boundaries matter here: the **VDA 5050 message contract** (MQTT, standardized), the
**ROS 2 / Gazebo simulation boundary** (`robot_adapter` translates one side into the other), and the
**cloud boundary** (telemetry is streamed out for durable, queryable evidence — never in the
control loop). See [ADR-0001](./adrs/ADR-0001-architecture-style.md) for the component-pipeline
rationale.

![Architecture: test_controller publishes an Order over MQTT, robot_adapter bridges it to Nav2/Gazebo and back, telemetry_ingestor streams State/Connection/Factsheet to BigQuery/Cloud Storage, and report_generator plus gate_evaluator produce a PASS/FAIL acceptance report](./assets/architecture-diagram.svg)

## How one order actually flows through the bench

This is the trace behind every one of the T01–T09 tests: a single order goes in over MQTT, comes
back out as a validated state trail, and lands as a scored acceptance report.

![Trace of one order through the bench, from scenario_runner publishing it, through Nav2 driving the robot in Gazebo, robot_adapter reporting State back, telemetry_ingestor persisting it, to report_generator and gate_evaluator producing a PASS/FAIL decision](./assets/sequence-trace.svg)

### What this looks like live

An overview frame from Gazebo, mid-`NavigateToPose`, with the TurtleBot3 Waffle's live LIDAR scan
cone and the warehouse room bounds visible:

![Live Gazebo simulation frame: TurtleBot3 Waffle with active LIDAR scan inside the warehouse room](./assets/gazebo-live-run.png)

And the robot's own onboard camera feed (`/camera/image_raw`), captured frame by frame while it
autonomously drove the real `NavigateToPose` goal that fixed
[BUG-012](./bug/BUG-012-nav2-recovery-loop-on-near-zero-distance-goal.md) — you can see it
approach and turn at the far wall:

![Robot onboard camera feed during a live autonomous NavigateToPose run, approaching and turning at the warehouse wall](./assets/robot-camera-live-demo.gif)

Every `gazebo_sim` run also auto-records a full `.mp4` to `./recordings/` with a fixed overview
camera (see [VDA-020](./tasks/VDA-020-gazebo-run-video-recording.md); that capture path has a
known reliability issue tracked as
[BUG-013](./bug/BUG-013-gzclient-recorder-stuck-preparing-world.md), which is why the clip above
was captured straight from the robot's ROS 2 camera topic instead).

## What it produces

1. VDA 5050 conformance report (T01, T02, T04, T07)
2. Mission acceptance report (T03, T05, T06)
3. Telemetry evidence, persisted to Google Cloud
4. Release decision: **PASS** / **FAIL** (T08)
5. Rollback recommendation if the new version fails (T09)

Example output: [reports/sample_acceptance_report.md](./reports/sample_acceptance_report.md).
The same run also produces an HTML visualization dashboard so the result is legible without VDA
5050 background — see [ADR-0006](./adrs/ADR-0006-report-format.md), whose stated goal is exactly
this: readable "both for the Fleet Release Manager and for demoing this project as a portfolio
piece."

## Test coverage (T01–T09)

Full catalog with steps and pass criteria:
[standards/vda5050_test_coverage.md](./standards/vda5050_test_coverage.md). Machine-readable
pass/fail rules: [standards/acceptance_criteria.yaml](./standards/acceptance_criteria.yaml).

| Tier | Test | Objective |
| --- | --- | --- |
| Conformance | T01 order_schema_validity | Robot accepts a well-formed order; State echoes it, schema-valid |
| Conformance | T02 state_message_validity | Every State message is VDA 5050 3.0.0 schema-valid throughout a mission |
| Conformance | T04 factsheet_available | Robot exposes capability/geometry data via Factsheet |
| Conformance | T07 stale_order_rejection | Robot rejects an order update carrying an old `orderUpdateId` |
| Resilience | T03 connection_loss_recovery | Robot detects and recovers from an MQTT outage within a bounded time |
| Mission | T05 normal_mission_acceptance | Robot completes an A → B → C route with no errors |
| Mission | T06 blocked_path_handling | Robot handles a mid-route obstacle without colliding |
| Gate | T08 bad_release_detection | A failing version is blocked from deployment |
| Gate | T09 rollback_validation | Rolling back to the last known-good version restores a passing state |

## Repository layout

```
vda5050-amr-acceptance-test-bench/
  README.md
  problem_statement.md
  docker-compose.yml        ← local dev entry point (see ADR-0011)
  specs/                    ← product/domain/protocol specification (source of truth)
    schemas/vda5050-3.0.0/  ← vendored official VDA 5050 JSON schemas
  standards/
    vda5050_test_coverage.md
    acceptance_criteria.yaml
  test_controller/          ← plain Python package (pyproject.toml)
    order_sender/
    scenario_runner/
  cloud/                    ← plain Python package (pyproject.toml)
    telemetry_ingestor/
    report_generator/
    gate_evaluator/
  ros2_ws/src/               ← colcon workspace (see ADR-0010)
    robot_adapter/
      vda5050_to_ros2/
      ros2_to_vda5050/
    simulation/
      gazebo_warehouse/
      scenarios/
  reports/
    sample_acceptance_report.md
  adrs/                     ← architecture decisions
  planning/                 ← backlog + sprints
  tasks/                    ← work items
  bug/                      ← defect tracking
  docs/                     ← gitflow, coding rules, local dev setup
```

## Quickstart

See [docs/local-dev-setup.md](./docs/local-dev-setup.md) for the full guide (prerequisites,
troubleshooting, GUI-over-WSLg notes). Short version:

```sh
docker compose up -d mosquitto        # 1. MQTT broker
cd ros2_ws && colcon build --symlink-install && source install/setup.bash   # 2. ROS 2 workspace
pip install -e test_controller[dev] && pip install -e cloud[dev]           # 3. Python components
docker compose up gazebo_sim          # 4. Gazebo warehouse + Nav2/AMCL (auto-recorded to ./recordings)
python -m scenario_runner.run_suite   # 5. run T01-T09 against the live stack
```

## Deploying to Google Cloud

The telemetry side of this bench is designed as an **edge + cloud hybrid**, not a cloud-native
app — see [ADR-0005](./adrs/ADR-0005-telemetry-pipeline.md). The telemetry half of this is live
today: `telemetry_ingestor.live_runner` streams real MQTT order/state/connection/factsheet traffic
into a real Pub/Sub topic, which fans out to a BigQuery table and a Cloud Storage bucket via
native export subscriptions (no custom consumer code) — see
[cloud/telemetry_ingestor/README.md](./cloud/telemetry_ingestor/README.md) for the exact
provisioning commands and live verification evidence. Running `report_generator`/`gate_evaluator`
as a Cloud Run service reading from that BigQuery table is still open work, tracked as
[PB-006](./planning/backlog.md)/[PB-007](./planning/backlog.md) — `run_suite` still reads reports
from the local SQLite-backed pipeline today.

![Google Cloud deployment: on-site edge (AMR, robot_adapter, MQTT broker) streaming telemetry to Google Cloud (Pub/Sub live today; BigQuery and Cloud Storage live today; Cloud Run running report_generator and gate_evaluator still planned)](./assets/gcp-deployment-diagram.svg)

### Why this is a different deployment problem than a typical cloud app

This is the distinction worth understanding if you're evaluating this project: the cloud is
**never** in the robot's control loop. It is a passive evidence recorder and after-the-fact judge,
because a robot moving near people cannot wait on a network round trip to decide what to do next.

| Dimension | This system (robot / edge deployment) | Typical cloud web app |
| --- | --- | --- |
| Where the critical logic runs | On-prem/edge, next to the robot (`robot_adapter`, Nav2's control loop) — the cloud never sits between a sensor reading and a motor command | Centrally in the cloud; the server *is* the application |
| Network assumption | MQTT over a factory LAN that can drop for seconds to minutes (T03); the robot must keep operating safely through that | Mostly-available internet; a dropped request is just retried |
| Failure blast radius | A missed control-loop deadline can mean a stalled or colliding robot — safety-critical | A failed request is usually a retry or a visible error, not physical harm |
| Latency budget | Local control loop runs at ~20 Hz; a cloud round trip is far too slow to be in that loop | A 50–300 ms cloud round trip is usually fine |
| What "rollback" means | Redeploying a different `robot_adapter`/firmware version *and* re-passing this entire acceptance suite before it's trusted near people again (T08/T09) | Repointing traffic at a previous container image |
| What the cloud is for | Passive observer only: durable telemetry, report generation, PASS/FAIL gating, decoupled from the live run | The cloud *is* the product: serves requests, holds state, scales horizontally |
| How you test it | Needs a physics simulator (Gazebo) or real hardware in the loop; unit tests alone can't prove a robot reaches a waypoint | Usually fully testable with unit/integration tests against mocked services |
| Data shape | Bursty and session-scoped: one acceptance run = one bounded MQTT/ROS 2 event stream keyed by a single `runId` | Continuous, many-tenant request/response traffic |

## Working in this repo

This repo follows an explicit agent-collaboration workflow — read
[AGENTS.md](./AGENTS.md) (canonical contract) and [CLAUDE.md](./CLAUDE.md) (Claude-specific rules)
before making any change. Required reading order, task/bug protocols, and coding conventions are
all defined there.
