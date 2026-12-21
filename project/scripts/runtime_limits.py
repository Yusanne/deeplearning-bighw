"""Host limits for offline verification and historical model CLIs."""
import os
from pathlib import Path
import sys


def prepare_host():
    """Set native thread limits before a CLI imports NumPy or the model runtime."""
    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS",
                 "RAYON_NUM_THREADS", "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS",
                 "BLIS_NUM_THREADS", "GOTO_NUM_THREADS", "NUMEXPR_MAX_THREADS"):
        os.environ[name] = "1"
    os.environ.update(TOKENIZERS_PARALLELISM="false", OMP_THREAD_LIMIT="4",
                      TE_PARALLEL_COMPILER="2", MAX_COMPILE_CORE_NUMBER="2")


def host_status():
    try:
        load, _, _, tasks, _ = Path("/proc/loadavg").read_text().split()
        runnable, total = map(int, tasks.split("/"))
        cpus = sorted(os.sched_getaffinity(0))
        return float(load), runnable, total, cpus
    except (ValueError, OSError, AttributeError):
        return None


def prepare_replay():
    """Inspect the host and cap math libraries before importing numerical code."""
    status = host_status()
    prepare_host()
    os.environ["OMP_THREAD_LIMIT"] = "1"
    if status:
        load, runnable, total, cpus = status
        print(f"Host load {load}, runnable/threads {runnable}/{total}, "
              f"affinity {len(cpus)} CPUs. Replay numerical threads limited to 1.",
              file=sys.stderr, flush=True)
    else:
        print("Host thread counters unavailable. Replay numerical threads limited to 1.",
              file=sys.stderr, flush=True)


def configure_device(device, threads=1):
    """Validate the chosen device before any model allocations."""
    prepare_host()
    kind = device.split(":", 1)[0]
    if kind not in ("npu", "cuda", "cpu") or not 1 <= threads <= 4:
        raise ValueError("Select npu, cuda or cpu and one to four threads")
    status = host_status()
    if status:
        load, runnable, total, cpus = status
        print(f"Host load {load}, runnable/threads {runnable}/{total}, "
              f"affinity {len(cpus)} CPUs, requested {device}, host threads {threads}",
              file=sys.stderr, flush=True)
    if kind == "cpu":
        if not status:
            raise RuntimeError("Cannot inspect Linux load and thread count. CPU model was not started.")
        if max(load, runnable - 1) + threads > len(cpus):
            raise RuntimeError("Insufficient host CPU headroom. CPU model was not started.")
        os.sched_setaffinity(0, cpus[:threads])
        os.environ["OMP_NUM_THREADS"] = str(threads)
        os.environ["MKL_NUM_THREADS"] = str(threads)
    import torch
    if kind == "npu":
        try:
            import torch_npu  # registers the Ascend backend
        except ImportError as exc:
            raise RuntimeError("Ascend runtime unavailable. No CPU fallback.") from exc
    if kind != "cpu" and not getattr(torch, kind).is_available():
        raise RuntimeError(f"The requested {device} is unavailable. No CPU fallback.")
    torch.set_num_threads(threads)
    return torch.device(device)
