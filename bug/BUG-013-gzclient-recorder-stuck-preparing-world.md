# BUG-013: Auto-recording gzclient hangs on "Preparing your world..." or aborts, producing empty/loading-only videos

Status: `Confirmed`

## Actual behavior

VDA-020's auto-recording pipeline (`docker/gazebo-sim/entrypoint.sh`) starts a second `gzclient` on
a private Xvfb display (`:99`) and records it with `ffmpeg` for the lifetime of every `gazebo_sim`
run. Across several `docker compose restart gazebo_sim` / `up -d --force-recreate gazebo_sim`
cycles today, this recording client failed in two different ways instead of ever showing the
actual warehouse scene:

1. Sometimes it crashes immediately: container logs show
   `/entrypoint.sh: line 77: <pid> Aborted (core dumped) DISPLAY=:99 gzclient > /tmp/gazebo-record-client.log 2>&1`,
   and `ffmpeg` then records a black `Xvfb` screen (or fails outright with
   `Cannot open display :99, error 1` / `Input/output error` when a stale `/tmp/.X99-lock` from a
   prior crashed `Xvfb` blocks the new one from starting -- this second failure mode is specific to
   `docker compose restart`, which reuses the same container filesystem and never clears `/tmp`).
2. When it doesn't crash, it can sit on Gazebo's "Preparing your world ..." splash screen for the
   entire recording session (observed for a full 337 s / 5.6 min recording -- every extracted frame
   across the whole file, at t=20s through t=300s, still shows only the splash screen), even though
   the interactive `gzclient` on the real `DISPLAY` and the whole ROS 2/Nav2 stack are fully up and
   the robot is actively navigating during that same window.

Net effect: several of the `.mp4` files in `./recordings/` contain no usable footage of the robot
or the world at all, only a black screen or a static loading splash for their entire duration.

## Expected behavior

Per VDA-020 (`tasks/VDA-020-gazebo-run-video-recording.md`), every `gazebo_sim` run should produce
a finalized `.mp4` showing the actual warehouse world and robot from the fixed overview camera for
the duration of the run.

## Evidence

- Container logs (`docker logs vda5050-gazebo-sim`) from 2026-07-06, showing both failure modes
  across consecutive restarts:
  ```
  [gazebo-sim] waiting for gzserver before starting the recording client...
  /entrypoint.sh: line 77:   294 Aborted                 (core dumped) DISPLAY=":99" gzclient > /tmp/gazebo-record-client.log 2>&1
  [gazebo-sim] recording video to /recordings/warehouse_20260706T041955.mp4 (1280x720 @ 15fps)
  ...
  /entrypoint.sh: line 77:   265 Aborted                 (core dumped) DISPLAY=":99" gzclient > /tmp/gazebo-record-client.log 2>&1
  [gazebo-sim] recording video to /recordings/warehouse_20260706T042952.mp4 (1280x720 @ 15fps)
  ```
- `/tmp/gazebo-record.log` (ffmpeg) after a `docker compose restart`, showing the stale-lock
  failure mode: `[x11grab @ ...] Cannot open display :99, error 1` / `:99: Input/output error`.
- `/tmp/xvfb.log` at the same time: `Fatal server error: Server is already active for display 99 /
  If this server is no longer running, remove /tmp/.X99-lock`.
- `ffprobe` on `/recordings/warehouse_20260706T045614.mp4` (a run started via
  `docker compose up -d --force-recreate`, so no stale-lock issue): `duration=337.734000`. Frames
  extracted with `ffmpeg -ss <t> -frames:v 1` at t = 20, 40, 60, 90, 120, 150, 200, 250, 300 all
  show the identical "Preparing your world ..." splash -- during a window in which a real
  `NavigateToPose` goal to waypoint B was sent and accepted on the live stack.
- Other recordings from earlier the same day (e.g. `warehouse_20260706T035610.mp4`, 1375 s) *did*
  load fully, but rendered in an unexpected plain/wireframe style (room outline + LIDAR scan cone
  only, no shelving/dressing) -- a separate, lower-severity cosmetic difference from the interactive
  `gzclient`, not in scope for this bug.

## Impact

- The `./recordings/*.mp4` evidence this bench is supposed to auto-produce for every run
  (README "What this looks like live", portfolio/demo use) cannot be trusted to actually contain
  footage without manually probing frames afterward.
- Blocks capturing a reliable video artifact of a robot completing `NavigateToPose` after the
  BUG-012 fix; the onboard `/camera/image_raw` ROS 2 topic was used as a workaround to get real
  footage for the README instead of the auto-recorded `gzclient` capture.

## Related context

- Task: `tasks/VDA-020-gazebo-run-video-recording.md` (introduced the recording pipeline)
- Component: `docker/gazebo-sim/entrypoint.sh` (recording `gzclient`/`Xvfb`/`ffmpeg` block)
- Related: `bug/BUG-012-nav2-recovery-loop-on-near-zero-distance-goal.md` (the live-navigation fix
  this recording was meant to capture)

## Validation

Not yet fixed. Candidate causes to investigate: the private `HOME=/tmp/gzclient-record-home`
cache directory possibly being corrupted/partial after a crash and never cleaned up before reuse;
a race between `gzserver` readiness (checked via a TCP connect to port 11345) and the model
database actually being ready to serve the second client; and, separately, adding `/tmp` cleanup
(removing `/tmp/.X99-lock`, `/tmp/gzclient-record-home`) at the top of the recording block so a
`docker compose restart` (which does not get a fresh `/tmp`) cannot inherit stale state from a
previous run.
