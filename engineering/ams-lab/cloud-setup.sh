#!/usr/bin/env bash
# Invoke inside the dedicated Linux cloud environment from the repository root.
set -Eeuo pipefail
lab=$(cd "$(dirname "$0")" && pwd)
export AMS_RUNTIME="${AMS_RUNTIME:-$HOME/.ams-modeling-lab}"
export AMS_PROFILE=ams
if ! command -v "${AMS_NGSPICE:-ngspice}" >/dev/null; then
    echo "Install the approved ngspice package for this image and record its exact package version, then rerun." >&2
    exit 2
fi
"${AMS_NGSPICE:-ngspice}" --version
bash "$lab/bootstrap.sh" "${1:-install}"
