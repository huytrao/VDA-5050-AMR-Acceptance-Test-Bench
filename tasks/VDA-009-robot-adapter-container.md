# Task: VDA-009 - robot_adapter container build/publish

Status: `Review`
Sprint: sprint-1 (opportunistic pickup, independent of the sprint's stated T01/T05 goal)
Backlog item: PB-008

## Goal

Give `robot_adapter` a versioned Docker image build (ADR-0008: `SoftwareVersion` == image tag),
wire it into local dev via `docker-compose.yml`, and add a CI publish workflow — the "container
build/publish step" ADR-0008 explicitly left out of scope.

## Background

ADR-0008 defines the version/swap model (robot_adapter is a versioned image; a run deploys a
specific tag) but says building/publishing that image is "out of scope for this ADR, tracked as a
backlog item." This task is that item. The release ledger (the other half of PB-008/ADR-0008) is
VDA-008's scope (`cloud/report_generator`), not this one — this task only builds/publishes the
image.

## Related context

- ADR: `adrs/ADR-0008-software-version-deployment.md`, `adrs/ADR-0010-repository-workspace-layout.md`,
  `adrs/ADR-0011-local-development-environment.md`
- Depends on (read-only, not modified): `ros2_ws/src/robot_adapter/package.xml`, `setup.py` — the
  scaffold already on `main`; the real node implementations are on the separate, unmerged
  `feature/VDA-002-...` and `feature/VDA-005-...` branches, not needed for this task's scope

## Scope

- In scope: `ros2_ws/src/robot_adapter/Dockerfile` (builds only `robot_adapter`, never
  `simulation`, per ADR-0008); `docker-compose.yml` `robot_adapter` service (versioned via
  `ROBOT_ADAPTER_VERSION`); `.github/workflows/robot-adapter-image.yml` (builds/pushes to GHCR on a
  `robot_adapter-v*` tag or manual dispatch); `docs/release-process.md`.
- Out of scope: the release ledger schema/writer (VDA-008); solving Gazebo GPU/software-rendering
  (PB-010/VDA-012 — irrelevant here, `robot_adapter` never runs Gazebo); registering real
  `console_script` entry points for the ROS 2 nodes (blocked on VDA-002/VDA-005 merging; the image's
  `ENTRYPOINT`/`CMD` default to an interactive shell until then, documented in the Dockerfile).

## Acceptance Criteria

- [x] `docker build -f ros2_ws/src/robot_adapter/Dockerfile .` succeeds — **actually run in this
  session** (Docker Desktop is available here, confirmed by VDA-012): real `colcon build` inside
  the image completed, `ros2 pkg list` found `robot_adapter`, and
  `python3 -c "import vda5050_to_ros2, ros2_to_vda5050"` succeeded inside a container from the
  built image
- [x] `docker compose config` validates the updated `docker-compose.yml` (real command run, not
  assumed)
- [x] `docker compose build robot_adapter` succeeds (real command run)
- [x] Image only contains `robot_adapter` sources (verified: Dockerfile only `COPY`s
  `ros2_ws/src/robot_adapter`, never `ros2_ws/src/simulation` or `test_controller`/`cloud`)
- [ ] CI workflow actually exercised by a real tag push (not done in this session — no repository
  secrets/tag event available in this sandbox; the workflow YAML is authored and the Dockerfile it
  builds was validated locally, but the GitHub Actions job itself has not run)
- [ ] Real console_script entry point + non-shell `ENTRYPOINT` (blocked on VDA-002/VDA-005)

## Definition of Done

- Implementation matches ADR-0008's version/image-tag model; the two open items above are explicit
  and tracked
- Coding conventions (ADR-0007) followed where applicable (Dockerfile comments explain non-obvious
  choices, e.g. why `ENTRYPOINT`/`CMD` default to a shell)
- Validation performed for real, not assumed: `docker build`, `docker run ... bash -c "ros2 pkg
  list | grep robot_adapter; python3 -c 'import vda5050_to_ros2, ros2_to_vda5050'"`, `docker compose
  config`, and `docker compose build robot_adapter` were all executed in this session with the
  results quoted in `AGENT_CHANGELOG.md` — the strongest verification of any task in this batch,
  since (unlike ROS 2/Gazebo) Docker is genuinely available in this sandbox
- Docs updated: new `docs/release-process.md`; `docker-compose.yml` gained the `robot_adapter`
  service
- Built test images (`vda5050-robot-adapter:test`, `:dev`) were removed after verification —
  nothing left running or cached beyond ordinary Docker layer cache
- PR not yet opened — status `Review`, pending user review of this worktree
  (`feature/VDA-009-robot-adapter-container`)
