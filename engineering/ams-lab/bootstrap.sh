#!/usr/bin/env bash
set -Eeuo pipefail
trap 'echo "AMS bootstrap failed at line $LINENO" >&2' ERR
lab=$(cd "$(dirname "$0")" && pwd)
: "${AMS_RUNTIME:?Set AMS_RUNTIME to a dedicated runtime directory}"
python=${AMS_PYTHON:-python3.11}
mode=${1:-install}
case "$mode" in install|download|smoke) ;; *) echo "expected install, download or smoke" >&2; exit 2;; esac
"$python" -c 'import sys; assert sys.version_info[:2] == (3, 11), sys.version'
[[ $(uname -m) == x86_64 ]]
mkdir -p "$AMS_RUNTIME"/{tmp,pip-cache,mpl}
export TMPDIR="$AMS_RUNTIME/tmp" TMP="$AMS_RUNTIME/tmp" TEMP="$AMS_RUNTIME/tmp"
export MPLCONFIGDIR="$AMS_RUNTIME/mpl" MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
export PIP_CONFIG_FILE=/dev/null PIP_DISABLE_PIP_VERSION_CHECK=1
lock="$lab/requirements-linux-x86_64-cp311.lock"
venv="$AMS_RUNTIME/venv"
if [[ "$mode" == download ]]; then
    : "${AMS_WHEELHOUSE:?Set AMS_WHEELHOUSE to the download destination}"
    "$python" -m pip --isolated --cache-dir "$AMS_RUNTIME/pip-cache" download \
        --index-url https://pypi.org/simple --only-binary=:all: --require-hashes \
        --dest "$AMS_WHEELHOUSE" -r "$lock"
    exit
fi
if [[ "$mode" == install ]]; then
    if [[ ! -f "$venv/pyvenv.cfg" ]] || ! "$venv/bin/python" -m pip --version >/dev/null 2>&1; then
        "$python" -m venv --symlinks "$venv"
    fi
    args=(--index-url https://pypi.org/simple)
    if [[ -n ${AMS_WHEELHOUSE:-} ]]; then
        args=(--no-index --find-links "$AMS_WHEELHOUSE")
    fi
    # Reinstall on a lock change to verify wheel hashes even for existing packages.
    lock_sha=$(sha256sum < "$lock" | cut -d " " -f 1)
    base_exe=$("$python" -c 'import os,sys; print(os.path.realpath(sys.executable))')
    "$venv/bin/python" -c 'import os,sys; assert os.path.realpath(sys._base_executable) == sys.argv[1], "use a new AMS_RUNTIME for a different Python"' "$base_exe"
    if [[ -f "$venv/.ams-lock" && $(cat "$venv/.ams-lock") != "$lock_sha" ]]; then
        echo "Lock changed. Use a new dedicated AMS_RUNTIME." >&2
        exit 2
    fi
    if [[ ! -f "$venv/.ams-lock" ]]; then
        "$venv/bin/python" -m pip --isolated --cache-dir "$AMS_RUNTIME/pip-cache" install \
            "${args[@]}" --only-binary=:all: --require-hashes --no-compile --force-reinstall -r "$lock"
        "$venv/bin/python" -m pip check
        "$venv/bin/python" "$lab/verify_env.py" "$lock"
        printf '%s\n' "$lock_sha" > "$venv/.ams-lock"
    fi
fi
[[ -x "$venv/bin/python" && -f "$venv/.ams-lock" ]]
[[ $(cat "$venv/.ams-lock") == "$(sha256sum < "$lock" | cut -d ' ' -f 1)" ]]
"$venv/bin/python" "$lab/verify_env.py" "$lock"
"$venv/bin/python" -m pip check
"$venv/bin/python" -m coverage --version
"$venv/bin/python" -m pytest --capture=sys -c "$lab/pytest.ini" "$lab/tests"
