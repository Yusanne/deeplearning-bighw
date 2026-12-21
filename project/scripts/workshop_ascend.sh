#!/usr/bin/env bash
# From project/ on an Ascend notebook. One foreground experiment per work directory.
set -euo pipefail
umask 077
read -r one five fifteen tasks _ < /proc/loadavg
printf 'Host load %s %s %s, runnable/threads %s\n' "$one" "$five" "$fifteen" "$tasks"
if ! command -v npu-smi >/dev/null; then
    printf 'Ascend management tools absent. No model started.\n' >&2
    exit 1
fi
[[ -f configs/workshop_v1.json ]] || { echo 'Run from project/' >&2; exit 1; }
mkdir -p work/workshop
exec 9>work/workshop/ascend.lock
flock -n 9 || { echo 'A workshop job already holds the device lock' >&2; exit 1; }
status=$(npu-smi info)
printf '%s\n' "$status"
# A multi-device report can contain both an idle message and active process rows.
# Match the single-board format used on ModelArts and fail closed on unknown output.
if ! awk -F '|' '
    /No running processes/ { idle++ }
    $2 ~ /^[[:space:]]*[0-9]+[[:space:]]+[0-9]+[[:space:]]*$/ &&
        $3 ~ /^[[:space:]]*[0-9]+[[:space:]]*$/ { active++ }
    /Bus-Id/ { boards=1 }
    /Process id/ { boards=0 }
    boards && $2 ~ /^[[:space:]]*[0-9]+[[:space:]]+[^[:space:]]+/ {
        devices++
        if ($3 ~ /^[[:space:]]*OK[[:space:]]*$/) healthy++
    }
    END { exit !(idle == 1 && devices == 1 && healthy == 1 && !active) }
' <<<"$status"; then
    echo 'Expected one healthy idle Ascend device. Inspect the device and process list before launch.' >&2
    exit 1
fi
export OMP_NUM_THREADS=2 OMP_THREAD_LIMIT=4 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1 RAYON_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
export TE_PARALLEL_COMPILER=2 MAX_COMPILE_CORE_NUMBER=2 VECLIB_MAXIMUM_THREADS=1
export GOLD_BASE_MODE=strict1 TRANSFORMERS_OFFLINE=1 HF_HUB_OFFLINE=1
python_bin=${PYTHON:-python3}
cpus=$("$python_bin" -S -c '
import os
from pathlib import Path
limit = 6
v2 = Path("/sys/fs/cgroup/cpu.max")
v1 = Path("/sys/fs/cgroup/cpu")
if v2.is_file():
    quota, period = v2.read_text().split()
elif (v1 / "cpu.cfs_quota_us").is_file():
    quota, period = [(v1 / f"cpu.cfs_{key}_us").read_text() for key in ("quota", "period")]
else:
    quota, period = "max", 1
if quota != "max" and int(quota) > 0:
    limit = min(limit, max(1, int(quota) // int(period)))
print(",".join(map(str, sorted(os.sched_getaffinity(0))[:limit])))')
printf 'CPU affinity %s, OMP threads %s, BLAS threads %s\n' "$cpus" "$OMP_NUM_THREADS" "$OPENBLAS_NUM_THREADS"
run_script() {
    taskset -c "$cpus" "$python_bin" -u "scripts/$1.py" "${@:2}"
}
stage=${1:?Choose train, rank, controls, inputs, or generate}
shift
case "$stage" in
    train) run_script workshop_train "$@" ;;
    rank) run_script workshop_retrieval predict "$@" ;;
    controls) run_script workshop_controls predict "$@" ;;
    inputs) run_script workshop_reader_inputs "$@" ;;
    generate) run_script workshop_generate "$@" ;;
    *) echo "Unknown stage $stage" >&2; exit 2 ;;
esac
