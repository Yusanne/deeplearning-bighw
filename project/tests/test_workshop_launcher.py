"""Exercise launcher safety with a synthetic device report. Never invoke NPU tools."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import runtime_limits

if sys.platform.startswith("linux"):
    import fcntl

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/workshop_ascend.sh"
HEADER = """| NPU   Name                | Health        | Power(W)    Temp(C) |
| Chip                      | Bus-Id        | AICore(%)   Memory-Usage(MB) |
"""
BOARD = """| 3     910B3               | OK            | 98.4        41 |
| 0                         | 0000:02:00.0  | 0         0     / 0 |
"""
TABLE = "| NPU     Chip              | Process id    | Process name | Process memory(MB) |\n"
IDLE = "| No running processes found in NPU 3 |\n"
ACTIVE = "| 3       0                 | 12345         | python3 | 21000 |\n"


class RuntimeTests(unittest.TestCase):
    def test_replay_caps_native_pools_before_import(self):
        names = ("OMP_NUM_THREADS", "OMP_THREAD_LIMIT", "BLIS_NUM_THREADS",
                 "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_MAX_THREADS")
        with (patch.dict(os.environ, dict.fromkeys(names, "64")),
              patch.object(runtime_limits, "host_status", return_value=(.25, 2, 301, [1, 3])) as status,
              patch("sys.stderr") as stream):
            runtime_limits.prepare_replay()
            status.assert_called_once()
            self.assertIn("2/301", stream.write.call_args_list[0].args[0])
            for key in names:
                self.assertEqual(os.environ[key], "1")

    def test_cpu_blocked_before_model_import_on_missing_or_saturated_host(self):
        for status in (None, (9., 1, 350, [0, 1]), (.1, 4, 350, [0, 1])):
            with (self.subTest(status=status), patch.dict(os.environ, {}),
                  patch.object(runtime_limits, "host_status", return_value=status),
                  patch.dict(sys.modules, {"torch": None}), self.assertRaises(RuntimeError)):
                runtime_limits.configure_device("cpu:0")

    def test_missing_accelerator_never_falls_back(self):
        torch = Mock()
        torch.npu.is_available.return_value = False
        with (patch.dict(os.environ, {}), patch.dict(sys.modules, {"torch": torch, "torch_npu": Mock()}),
              self.assertRaisesRegex(RuntimeError, "No CPU fallback")):
            runtime_limits.configure_device("npu")
        torch.device.assert_not_called()

    def test_legacy_limits_and_explicit_cpu_affinity(self):
        torch = Mock()
        with (patch.dict(os.environ, {"OPENBLAS_NUM_THREADS": "96"}), patch.dict(sys.modules, {"torch": torch}),
              patch.object(runtime_limits, "host_status", return_value=(.2, 1, 530, [3, 9, 11])),
              patch.object(os, "sched_setaffinity", create=True) as pin):
            runtime_limits.configure_device("cpu")
            pin.assert_called_once_with(0, [3])
            torch.set_num_threads.assert_called_once_with(1)
            self.assertEqual(os.environ["OPENBLAS_NUM_THREADS"], "1")
            with self.assertRaises(ValueError):
                runtime_limits.configure_device("cpu", 96)


@unittest.skipUnless(sys.platform.startswith("linux") and
                     all(shutil.which(p) for p in ("bash", "flock", "taskset", "awk")), "Linux launcher")
class LauncherTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "configs").mkdir()
        (self.root / "configs/workshop_v1.json").write_text("{}")
        (self.root / "scripts").mkdir()
        # The actual training program is absent. This stub only inspects the child environment.
        (self.root / "scripts/workshop_train.py").write_text(
            'import os\nfrom pathlib import Path\n'
            'Path("called").write_text(str(len(os.sched_getaffinity(0))) + " " + '
            'os.environ["OMP_NUM_THREADS"] + " " + os.environ["OPENBLAS_NUM_THREADS"])\n')
        probe = self.root / "npu-smi"
        probe.write_text('#!/bin/sh\ncat status\n')
        probe.chmod(0o700)
        self.called = self.root / "called"

    def launch(self, report):
        (self.root / "status").write_text(report)
        env = dict(os.environ, PATH=str(self.root) + os.pathsep + os.environ["PATH"],
                   PYTHON=sys.executable, OPENBLAS_NUM_THREADS="99", OMP_NUM_THREADS="99")
        return subprocess.run(["bash", SCRIPT, "train"], env=env, cwd=self.root, text=True,
                              capture_output=True, timeout=15)

    def test_single_healthy_board_and_bounded_threads(self):
        result = self.launch(HEADER + BOARD + TABLE + IDLE)
        self.assertEqual(result.returncode, 0, result.stderr)
        n, omp, blas = map(int, self.called.read_text().split())
        self.assertTrue(0 < n <= min(6, len(os.sched_getaffinity(0))))
        self.assertEqual((omp, blas), (2, 1))

    def test_busy_unhealthy_multiple_or_unrecognized_device_never_starts(self):
        for report in ("", IDLE, HEADER + BOARD + TABLE + ACTIVE, HEADER + BOARD + TABLE + IDLE + ACTIVE,
                       HEADER + BOARD*2 + TABLE + IDLE, HEADER + BOARD.replace("OK", "Warning") + TABLE + IDLE):
            with self.subTest(report=report):
                result = self.launch(report)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(self.called.exists())

    def test_existing_job_blocks_new_model(self):
        lock = self.root / "work/workshop/ascend.lock"
        lock.parent.mkdir(parents=True)
        with lock.open("w") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            result = self.launch(HEADER + BOARD + TABLE + IDLE)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("already holds", result.stderr)
        self.assertFalse(self.called.exists())


if __name__ == "__main__":
    unittest.main()
