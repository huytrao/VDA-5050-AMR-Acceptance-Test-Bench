#!/bin/bash
# Build the mounted colcon workspace (if needed) and run the given command with ROS sourced.
set -e

source /opt/ros/humble/setup.bash
source /diagnostics_ws/install/setup.bash

if [ "${GAZEBO_BUILD_WORKSPACE:-true}" = "true" ] || [ ! -f /ros2_ws/install/setup.bash ]; then
    echo "[gazebo-sim] building workspace..."
    # No --symlink-install: symlinks are unreliable on Windows bind mounts (Docker Desktop).
    colcon build
fi
source /ros2_ws/install/setup.bash

"$@" &
main_pid=$!

# Record every run to /recordings (bind-mounted to ./recordings on the host) when
# RECORD_VIDEO=true (see docker-compose.yml / .env.template). The interactive DISPLAY (WSLg's
# X11 socket on Windows) refuses ffmpeg's x11grab GetImage calls with "Permission denied" --
# WSLg allows normal GUI clients to draw but blocks raw screen capture as a security policy, so
# grabbing it directly is not viable. Instead, once gzserver is up, start a second gzclient on a
# private Xvfb display (:99) attached to the same running simulation and record that -- Xvfb is
# our own unrestricted X server, so ffmpeg can grab it freely. The interactive gzclient on
# DISPLAY keeps rendering separately so the user can still watch the run live.
record_pid=""
xvfb_pid=""
rec_gzclient_pid=""
if [ "${RECORD_VIDEO:-false}" = "true" ]; then
    record_dir="${RECORD_OUTPUT_DIR:-/recordings}"
    mkdir -p "${record_dir}"
    record_resolution="${RECORD_RESOLUTION:-1280x720}"
    record_display=":99"

    echo "[gazebo-sim] waiting for gzserver before starting the recording client..."
    gzserver_ready=false
    for _ in $(seq 1 120); do
        if (exec 3<>"/dev/tcp/localhost/11345") 2>/dev/null; then
            exec 3<&- 3>&-
            gzserver_ready=true
            break
        fi
        sleep 1
    done

    if [ "${gzserver_ready}" = "true" ]; then
        Xvfb "${record_display}" -screen 0 "${record_resolution}x24" >/tmp/xvfb.log 2>&1 &
        xvfb_pid=$!
        sleep 2

        # A separate HOME avoids the two gzclient processes racing on the same ~/.gazebo
        # model/config cache (observed: the second client can hang indefinitely on the
        # "Preparing your world..." splash when both share one cache directory).
        mkdir -p /tmp/gzclient-record-home
        DISPLAY="${record_display}" HOME=/tmp/gzclient-record-home gzclient \
            >/tmp/gazebo-record-client.log 2>&1 &
        rec_gzclient_pid=$!
        sleep 5

        # gzclient's default window is smaller than the Xvfb screen, which would letterbox the
        # recording with black bars; resize/move it to fill the frame once its window exists.
        # Gazebo's own workspace build + world load can take well over a minute on this CPU-only
        # rendering setup (ADR-0011), so this keeps re-checking in the background rather than
        # blocking ffmpeg's start -- the first several seconds of a recording may be letterboxed
        # until the resize lands, which is preferable to delaying recording start.
        (
            for _ in $(seq 1 180); do
                win_id=$(DISPLAY="${record_display}" xdotool search --name "Gazebo" 2>/dev/null | head -1)
                if [ -n "${win_id}" ]; then
                    DISPLAY="${record_display}" xdotool windowmove "${win_id}" 0 0
                    DISPLAY="${record_display}" xdotool windowsize "${win_id}" \
                        "${record_resolution%x*}" "${record_resolution#*x}"
                    break
                fi
                sleep 1
            done
        ) &

        record_file="${record_dir}/warehouse_$(date +%Y%m%dT%H%M%S).mp4"
        echo "[gazebo-sim] recording video to ${record_file} (${record_resolution} @ ${RECORD_FPS:-15}fps)"
        ffmpeg -y -f x11grab -video_size "${record_resolution}" \
            -framerate "${RECORD_FPS:-15}" -i "${record_display}" \
            -pix_fmt yuv420p -c:v libx264 -preset ultrafast "${record_file}" \
            >/tmp/gazebo-record.log 2>&1 &
        record_pid=$!
    else
        echo "[gazebo-sim] gzserver did not come up in time; skipping video recording."
    fi
fi

cleanup() {
    if [ -n "${record_pid}" ] && kill -0 "${record_pid}" 2>/dev/null; then
        echo "[gazebo-sim] stopping video recording..."
        kill -INT "${record_pid}"
        wait "${record_pid}" 2>/dev/null || true
    fi
    [ -n "${rec_gzclient_pid}" ] && kill "${rec_gzclient_pid}" 2>/dev/null
    [ -n "${xvfb_pid}" ] && kill "${xvfb_pid}" 2>/dev/null
    true
}
trap cleanup INT TERM

wait "${main_pid}"
exit_code=$?
cleanup
exit "${exit_code}"
