#!/bin/sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
launcher="$root/scripts/launch.py"

for python in "$root/.venv/bin/python" "${CONDA_PREFIX:+$CONDA_PREFIX/bin/python}"; do
    if [ -x "$python" ] && "$python" -B -c "pass" >/dev/null 2>&1; then
        exec "$python" -B "$launcher" "$@"
    fi
done
if command -v python3 >/dev/null 2>&1; then
    exec python3 -B "$launcher" "$@"
fi
if [ -n "${CONDA_EXE:-}" ]; then
    conda_bin=$(dirname -- "$CONDA_EXE")
    for python in "$conda_bin/python" "$conda_bin/../bin/python"; do
        if [ -x "$python" ]; then
            exec "$python" -B "$launcher" "$@"
        fi
    done
fi
printf '%s\n' 'Print Studio could not find Python. Install Python 3.11 or later or open a Conda terminal.' >&2
exit 1
