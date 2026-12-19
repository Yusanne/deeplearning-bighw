"""Shared paths and helpers for the regression tests (standard library only)."""
import json
import subprocess
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
PROJECT = TESTS_DIR.parent
REPO = PROJECT.parent
SCRIPTS = PROJECT / "scripts"
RESULTS = PROJECT / "results"
SPLITS = PROJECT / "data_splits"

if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))


def read_text(path):
    """Read a text artifact with newlines normalized, so CRLF checkouts compare equal."""
    return Path(path).read_text(encoding="utf-8").replace("\r\n", "\n")


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_jsonl(path):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def run_script(script, *args, cwd=PROJECT):
    """Run a project script in a subprocess; no network access is performed by the callers."""
    proc = subprocess.run([sys.executable, str(SCRIPTS / script), *[str(a) for a in args]],
                          cwd=str(cwd), capture_output=True, text=True, encoding="utf-8")
    if proc.returncode != 0:
        raise AssertionError(
            f"{script} exited with {proc.returncode}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
    return proc
