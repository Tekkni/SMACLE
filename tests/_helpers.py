"""Shared helpers for SMACLE's tests: load smacle.py from the repository root as a module,
with HOME pointed at a fresh temporary folder (so no real settings, keys or tokens are ever touched)."""
import importlib.util
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_results = []


def load(name="smacle"):
    path = ROOT / (name + ".py")
    if not path.is_file():
        sys.exit("%s not found" % path)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def keep_browsers():
    """Playwright looks for its browsers under the home folder, which fresh_home() replaces. So say first where they
    are: only a path in the environment, nothing is read or copied. The same places as Playwright 1.63.0's own default
    (computeDefaultCacheDirectory); one that is set already is left alone."""
    if os.environ.get("PLAYWRIGHT_BROWSERS_PATH"):
        return
    home = Path.home()
    if sys.platform == "win32":
        cache = os.environ.get("LOCALAPPDATA") or home / "AppData" / "Local"
    elif sys.platform == "darwin":
        cache = home / "Library" / "Caches"
    else:
        cache = os.environ.get("XDG_CACHE_HOME") or home / ".cache"
    browsers = Path(cache) / "ms-playwright"
    if browsers.is_dir():
        os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(browsers.absolute())


def fresh_home():
    """A new empty home folder for this test run; must be called before load()."""
    keep_browsers()
    home = Path(tempfile.mkdtemp(prefix="smacle-test-"))
    (home / ".smacle").mkdir()
    os.environ["HOME"] = str(home)
    os.environ["USERPROFILE"] = str(home)
    return home


def check(condition, message):
    _results.append(bool(condition))
    print(("PASS " if condition else "FAIL ") + message, flush=True)


def browser_skipped(why):
    """The browser checks cannot run here. On a developer's PC that is a note; where SMACLE_REQUIRE_BROWSER=1 is set
    (GitHub, .github/workflows/tests.yml) it is a failure, so a green run there means they ran."""
    if os.environ.get("SMACLE_REQUIRE_BROWSER") == "1":
        check(False, "browser checks did not run, and SMACLE_REQUIRE_BROWSER=1 asks for them: " + why)
    else:
        print("     (skipped: %s)" % why)


def finish():
    failed = _results.count(False)
    print("%d passed, %d failed" % (len(_results) - failed, failed), flush=True)
    sys.exit(1 if failed or not _results else 0)
