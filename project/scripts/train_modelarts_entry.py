#!/usr/bin/env python3
"""Launch S16 from the project root. Pass --out and --device explicitly.

Examples from project/:
  python scripts/train_modelarts_entry.py --pairs work/workshop/mixed_train_pairs.jsonl \
      --out models/isolated_test --slots none --device npu --preflight
  bash scripts/workshop_ascend.sh train --preflight
"""
import os
from pathlib import Path
import sys


def main():
    # Use the same parser, progress, fail-fast checks and checkpoint semantics as S16.
    # Never copy other files into the shared work directory on failure or success.
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    if not any(k == "--device" or k.startswith("--device=") for k in sys.argv[1:]):
        raise SystemExit("Specify --device explicitly. The workshop uses --device npu.")
    script = root / "scripts/s16_train_formal.py"
    os.execv(sys.executable, [sys.executable, "-u", str(script), *sys.argv[1:]])


if __name__ == "__main__":
    main()
