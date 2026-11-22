# Tests

Run them with Python 3 and bash (Linux, macOS, or Git Bash / WSL on Windows):

```
python tests/test_core.py
python tests/test_template.py
python tests/test_vast_folders.py
python tests/test_timeouts.py
python tests/test_lasting.py
python tests/test_package.py
```

Each script loads `smacle.py` from the repository root as a module, points `HOME` at a new
temporary folder (real settings, keys and tokens are never touched), simulates the instance (its commands run
in a local bash, or are answered by a fake), prints `PASS` / `FAIL` per check and exits with 1 when one fails.
No network, no Vast.ai account, no GPU. `test_core.py` needs `setsid` and `pkill` (Linux), for the checks that
download processes are stopped without the stopping shell killing itself.

GitHub runs them on every push and pull request (`.github/workflows/tests.yml`).

What they do not cover: anything that needs a real instance, Stability Matrix itself, or SMACLE's screens.
Those are tested by hand; `CHANGELOG.md` says per version what was verified on a real instance.
