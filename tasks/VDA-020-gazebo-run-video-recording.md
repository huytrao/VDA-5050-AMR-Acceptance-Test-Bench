# Task: VDA-020 - Auto-record gazebo_sim runs to video

Status: `Done`
Sprint: sprint-1
Backlog item: PB-010

## Goal

Every `docker compose up gazebo_sim` run automatically saves an mp4 video of the simulation to
the host, with a camera framing chosen so the whole warehouse and waypoints A/B/C stay visible,
so a run can be reviewed or shared without re-running the sim live.

## Background

The Test Bench Owner asked to keep a video of the robot moving on every run, framed as nicely as
possible, without extra manual steps (no click-to-record, no separate screen-capture tool).
WSLg's interactive X11 socket (the `DISPLAY` the live Gazebo GUI uses on Windows, see ADR-0011)
turned out to reject `ffmpeg -f x11grab`'s `GetImage` calls with `Permission denied` -- WSLg lets
normal GUI clients draw but blocks raw screen capture as a security policy, confirmed by testing
directly against it. The implementation instead runs a second `gzclient` on a private Xvfb
display (`:99`) attached to the same `gzserver`, which ffmpeg can grab freely since Xvfb is an
unrestricted X server we own; the interactive `gzclient` on `DISPLAY` keeps rendering separately.

## Related context

- ADR: `adrs/ADR-0011-local-development-environment.md` (Docker Compose + WSLg X11 GUI display)
- ADR: `adrs/ADR-0009-reference-robot-platform.md` (TurtleBot3 Waffle)
- Task: `tasks/VDA-003-minimal-gazebo-warehouse-world.md` (world/waypoint layout this camera frames)
- Doc: `docs/local-dev-setup.md` → "Run the Gazebo warehouse simulation"

## Scope

- In scope: `ffmpeg`/`xvfb`/`xdotool` in the `gazebo_sim` image; a second `gzclient` on a private
  Xvfb display plus a background `ffmpeg` recorder, started and gracefully stopped by
  `docker/gazebo-sim/entrypoint.sh`; a fixed elevated overview camera in
  `worlds/warehouse.world`'s `<gui>` block; a `./recordings` bind mount; `RECORD_VIDEO`/
  `RECORD_FPS`/`RECORD_RESOLUTION` env knobs (`.env.template`, `docker-compose.yml`); docs.
- Out of scope: cloud upload of recordings, video trimming/annotation, a dynamic
  camera-follows-robot mode (rejected as fragile without knowing the spawned entity name up
  front — see Important decisions in the changelog entry), recording any container other than
  `gazebo_sim`.

## Acceptance Criteria

- [x] `docker compose up gazebo_sim` produces a non-empty, playable `./recordings/warehouse_*.mp4`
      by default (`RECORD_VIDEO` defaults to `true`). Verified: `ffprobe` read a valid duration
      (1407s) off a real finalized recording containing the room, robot, and live LIDAR scan.
- [x] Stopping the run (Ctrl+C / `docker compose down`) finalizes the mp4 (no corrupt/zero-byte
      file) via a graceful `SIGINT` to `ffmpeg` rather than a hard kill. Verified live.
- [x] The default camera view frames the full 10x8 room and waypoints A/B/C, verified visually
      against a captured frame.
- [x] `RECORD_VIDEO=false` skips recording entirely (used during BUG-012 diagnosis).

## Known limitations

- The recording `gzclient` window does not reliably fill the configured resolution -- the
  `xdotool`-based resize (entrypoint.sh) depends on finding the window by name within a timeout,
  and on a slow/CPU-only-rendering start (ADR-0011) the recording client can occasionally still
  be showing the "Preparing your world..." splash, or be letterboxed, when a preview frame is
  grabbed. It does resolve into a normal rendered view given enough time in most runs. A more
  robust fix (e.g. driving `gzclient` via its own `--gui-client-plugin` config, or polling
  render-readiness instead of just window existence) is left for a follow-up if this needs to be
  pixel-perfect.
- Running two `gzclient` processes against the same `gzserver` roughly doubles GUI CPU load;
  `docker stats` showed no significant difference in *idle* CPU with recording on vs. off
  (~518% vs. ~541% of a 12-core host), but this was not isolated during heavy Nav2 replanning.

## Definition of Done

- Implementation matches the spec
- Related ADRs respected
- Coding conventions (ADR-0007) followed
- Tests pass (no existing automated test covers Gazebo GUI rendering; validated live per below)
- Docs/contracts updated (`docs/local-dev-setup.md`, `gazebo_warehouse/README.md`,
  `.env.template`)
- PR reviewed and merged
