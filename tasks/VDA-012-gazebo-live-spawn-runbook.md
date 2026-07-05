# Task: VDA-012 - Gazebo live spawn/Nav2/AMCL verification runbook

Status: `Review`
Sprint: sprint-1 (opportunistic pickup, independent of the sprint's stated T01/T05 goal)
Backlog item: PB-010

## Goal

Investigate what it actually takes to spawn TurtleBot3 Waffle (Nav2 + AMCL) in
`gazebo_warehouse` (VDA-003) and drive it live through waypoints A → B → C, and produce a runbook
for whoever has a real ROS 2/Gazebo/GPU environment to execute it.

## Background

PB-010 is the one open item in the backlog that a pure-code task cannot close: it requires an
actual ROS 2 Humble + Gazebo runtime, which no environment used across VDA-001..011 has had. Rather
than skip it or fake a result, this task treats it as an investigation + runbook deliverable, and
does real (not hypothetical) environment probing where possible.

## Related context

- ADR: `adrs/ADR-0009-reference-robot-platform.md`, `adrs/ADR-0010-repository-workspace-layout.md`,
  `adrs/ADR-0011-local-development-environment.md` (Consequences — the GPU/software-rendering
  problem this task investigates; a pointer to this task's runbook was added there)
- Depends on (read-only, not merged): `ros2_ws/src/simulation/gazebo_warehouse/*`
  (`feature/VDA-003-gazebo-warehouse-world`)

## Scope

- In scope: `scripts/verify_gazebo_env.sh` (real, runnable prerequisite-check script);
  `docs/gazebo-live-verification-runbook.md` (concrete steps + GPU/software-rendering tradeoff
  analysis + recommendation); a real probe of this session's own sandbox (not a native ROS 2 host,
  but has Docker) to get genuine evidence rather than assumptions.
- Out of scope: actually performing the live spawn/AMCL/Nav2 run (needs a real ROS 2 Humble +
  Gazebo host, native or a multi-gigabyte container image, neither available/time-feasible in this
  session).

## Acceptance Criteria

- [x] `scripts/verify_gazebo_env.sh` runs successfully and reports accurate results in this
  environment (colcon/ros2/gazebo/gz missing; Docker present and daemon running; no real GPU)
- [x] Real evidence, not speculation, backs the GPU/software-rendering recommendation: this
  session's Docker Desktop/WSL2 sandbox concretely failed `docker run --gpus all ... nvidia-smi`
  with `WSL environment detected but no adapters were found`
- [x] Runbook gives concrete, ordered steps (build, launch, verify spawn pose, verify AMCL, send
  Nav2 goals, spawn the T06 obstacle) for someone with a real environment to follow
- [x] Tradeoffs and a recommendation given for CI (headless `gzserver` + llvmpipe) versus a live
  demo (real GPU where available) — not just "it depends"
- [ ] Live spawn/AMCL/Nav2 run actually performed (blocked — needs a real ROS 2/Gazebo host)
- [ ] Software-rendering (llvmpipe) headless smoke test completed (started in this session, timed
  out mid-`apt-get`; left as an explicit next step, not claimed as passing or failing)

## Definition of Done

- Deliverable matches what this kind of task can honestly produce without the real toolchain:
  a verification script + runbook + real (bounded) environment evidence, not a claim of a
  completed live run
- Coding conventions (ADR-0007) followed where applicable (the shell script)
- `scripts/verify_gazebo_env.sh` executed in this session, output captured in
  `AGENT_CHANGELOG.md` and referenced in the runbook
- Docs updated: new `docs/gazebo-live-verification-runbook.md`; `adrs/ADR-0011` gained a pointer
  to it (no change to the ADR's Decision/Status)
- PR not yet opened — status `Review`, pending user review of this worktree
  (`feature/VDA-012-gazebo-live-spawn-runbook`)
