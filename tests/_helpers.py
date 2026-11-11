"""Shared helpers for SMACLE's tests: load the newest smacle_v*.py from the repository root as a module,
with HOME pointed at a fresh temporary folder (so no real settings, keys or tokens are ever touched)."""
import importlib.util
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_results = []


def _version_key(path):
    return tuple(int(n) for n in re.findall(r"\d+", path.stem.split("_v")[-1]))


def newest(prefix):
    found = sorted(ROOT.glob(prefix + "_v*.py"), key=_version_key)
    if not found:
        sys.exit("No %s_v*.py found in %s" % (prefix, ROOT))
    return found[-1]


def load(prefix="smacle", name=None):
    spec = importlib.util.spec_from_file_location(name or prefix, newest(prefix))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fresh_home():
    """A new empty home folder for this test run; must be called before load()."""
    home = Path(tempfile.mkdtemp(prefix="smacle-test-"))
    (home / ".smacle").mkdir()
    os.environ["HOME"] = str(home)
    os.environ["USERPROFILE"] = str(home)
    return home


def check(condition, message):
    _results.append(bool(condition))
    print(("PASS " if condition else "FAIL ") + message, flush=True)


def finish():
    failed = _results.count(False)
    print("%d passed, %d failed" % (len(_results) - failed, failed), flush=True)
    sys.exit(1 if failed or not _results else 0)
