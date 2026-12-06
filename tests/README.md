# Tests

Run them with Python 3 and bash (Linux, macOS, or Git Bash / WSL on Windows):

```
python tests/test_core.py
python tests/test_template.py
python tests/test_vast_folders.py
python tests/test_timeouts.py
python tests/test_lasting.py
python tests/test_package.py
python tests/test_security.py
python tests/test_fingerprints.py
python tests/test_forget.py
python tests/test_model_sets.py
python tests/test_logs.py
python tests/test_image_settings.py
python tests/test_download_checks.py
python tests/test_notes_bases.py
python tests/test_gguf.py
python tests/test_compare.py
python tests/test_speed.py
```

Each script loads `smacle.py` from the repository root as a module, points `HOME` at a new
temporary folder (real settings, keys and tokens are never touched), simulates the instance (its commands run
in a local bash, or are answered by a fake), prints `PASS` / `FAIL` per check and exits with 1 when one fails.
No network, no Vast.ai account, no GPU. `test_core.py` needs `setsid` and `pkill` (Linux), for the checks that
download processes are stopped without the stopping shell killing itself. `test_download_checks.py` runs whole
downloads from a local web server with the real downloader, started with `setsid` as on the instance (Linux).

GitHub runs them on every push and pull request (`.github/workflows/tests.yml`).

`test_security.py` holds the fixes of both security reviews (10 and 22 November 2026): tokens and the Vast.ai key
only to their own host (also after a redirect, tried against small local web servers), file names that stay in
their folder, https-only links, the local screen (host check, button token, no frames), escape sequences kept out
of the console, which files are brought home, and the SSH address.

What they do not cover: anything that needs a real instance, Stability Matrix itself, or SMACLE's screens.
Those are tested by hand; `CHANGELOG.md` says per version what was verified on a real instance.
