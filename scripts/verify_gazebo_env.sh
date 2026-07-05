#!/usr/bin/env bash
# Checks the prerequisites for a live Gazebo/Nav2/AMCL run of gazebo_warehouse (PB-010),
# without requiring any of them to actually be present - safe to run in any environment,
# including one with no ROS 2/Gazebo toolchain at all (see
# docs/gazebo-live-verification-runbook.md for what to do with the result).
#
# Usage: scripts/verify_gazebo_env.sh

set -u

pass=0
fail=0

check() {
    local label="$1"
    local command_name="$2"
    if command -v "$command_name" >/dev/null 2>&1; then
        echo "[OK]   $label ($command_name found: $(command -v "$command_name"))"
        pass=$((pass + 1))
    else
        echo "[MISS] $label ($command_name not found on PATH)"
        fail=$((fail + 1))
    fi
}

echo "=== Native ROS 2 / Gazebo toolchain ==="
check "colcon (ROS 2 build tool)" colcon
check "ros2 (ROS 2 CLI)" ros2
check "gazebo (Gazebo classic)" gazebo
check "gz (Gazebo Sim / ign)" gz

echo
echo "=== Containerized fallback (ADR-0011) ==="
check "docker" docker
if command -v docker >/dev/null 2>&1; then
    if docker info >/dev/null 2>&1; then
        echo "[OK]   docker daemon is running"
        pass=$((pass + 1))
    else
        echo "[MISS] docker daemon is not reachable (is Docker Desktop / dockerd running?)"
        fail=$((fail + 1))
    fi
fi

echo
echo "=== GPU passthrough (ADR-0011 open problem) ==="
check "nvidia-smi (NVIDIA driver present)" nvidia-smi
if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
    if docker info 2>/dev/null | grep -q "Runtimes:.*nvidia"; then
        echo "[WARN] docker lists an 'nvidia' runtime, but this only means the plugin is registered -"
        echo "       it does NOT confirm a real NVIDIA GPU/driver is behind it (nvidia-smi missing above)."
        echo "       Do not treat this as GPU passthrough being ready; verify with"
        echo "       'docker run --rm --gpus all nvidia/cuda:12.4.1-base-ubuntu22.04 nvidia-smi' before relying on it."
    else
        echo "[MISS] docker has no nvidia runtime registered - software rendering (llvmpipe) is the fallback, see the runbook"
        fail=$((fail + 1))
    fi
fi

echo
echo "=== Summary: $pass check(s) OK, $fail check(s) missing ==="
if [ "$fail" -gt 0 ]; then
    echo "See docs/gazebo-live-verification-runbook.md for what each missing piece blocks and how to proceed."
fi
