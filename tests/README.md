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
python tests/test_xyz.py
python tests/test_speed.py
python tests/test_attention_start.py
python tests/test_bases.py
python tests/test_preview.py
python tests/test_checkpoint_settings.py
python tests/test_kobold.py
python tests/test_updates.py
python tests/test_posts.py
python tests/test_page_load.py
python tests/test_docs.py
```

Each script loads `smacle.py` from the repository root as a module, points `HOME` at a new
temporary folder (real settings, keys and tokens are never touched), simulates the instance (its commands run
in a local bash, or are answered by a fake), prints `PASS` / `FAIL` per check and exits with 1 when one fails.
No network, no Vast.ai account, no GPU. `test_core.py` needs `setsid` and `pkill` (Linux), for the checks that
download processes are stopped without the stopping shell killing itself. `test_download_checks.py` runs whole
downloads from a local web server with the real downloader, started with `setsid` as on the instance (Linux).
`test_attention_start.py` plays a new instance in a local bash (a stand-in for Vast.ai's ComfyUI service, started with
`setsid`; Linux) and runs SMACLE's tunnel route and package mode against it.

GitHub runs them on every push and pull request (`.github/workflows/tests.yml`).

`test_security.py` holds the fixes of both security reviews (10 and 22 November 2026): tokens and the Vast.ai key
only to their own host (also after a redirect, tried against small local web servers), file names that stay in
their folder, https-only links, the local screen (host check, button token, no frames), escape sequences kept out
of the console, which files are brought home, and the SSH address. Since 1.9.0 also that a new Vast.ai key only takes the
old one's place after Vast.ai (here a small local web server) accepted it.

`test_vast_folders.py` holds, since 1.9.1, the checks on bringing images home: nothing comes home or is removed while
ComfyUI has a running or waiting job or does not answer its queue, an empty file or one younger than a minute stays on
the instance, a file that was not removed there is counted as still there, and an empty image in Generate is not saved
or removed; the queue is played by a stand-in `curl`.

`test_kobold.py` (1.0.0) plays the KoboldCpp part against a simulated instance (a local bash with a fake `curl`): the command lines
(`--host 127.0.0.1`, `--quiet`, never `--remotetunnel` or `--savedatafile`), the pinned download and its SHA256 check, own links, the
story file (permissions, removal, nothing of its text in any log), Stop and the automatic stop's answers, and (1.7.0)
listing and deleting models (hostile names, a running model or download, `rm` failing, an unusable answer). The real KoboldCpp program
is never run by the tests.

`test_updates.py` (1.1.0) covers Replace and the Type filter's server side against a simulated instance (a local bash) and a
stand-in for Civitai: what the dialog shows, sets and names, every case in which the old file is deleted or kept, and
Skip this version and Skip all.

`test_posts.py` (1.2.0) covers the text of "Discord post" and "Tweakers post": what is in it, no typed prompt without the tick
(rule 5), no stored address or token (rule 1), names and prompts that try to format, notify or break out, Discord's 2000
characters, and `smacle-tnet.bat`. With Playwright and Chromium installed it also opens the box in a headless browser; without
them that part is skipped and said. How Discord and Tweakers show the text is not tested.

`test_docs.py` checks the documents mechanically: versions against the changelogs and AGENTS.md, SOURCE_REFERENCES
row numbers, the brief's B items, no Windows path with a user name or long hex string, no line numbers into SMACLE's
own code. The top of the file says what it does not check; a green result does not mean the documents are right.

`test_page_load.py` (1.9.0) covers what the pages do by themselves when they open: SMACLE Generate's "Get models from Civitai"
asks nothing before a click or a change there (Civitai is played), the text about looking up checkpoints, and the order of the
main screen with the set-up complete and with a part of it missing.

`test_xyz.py`, `test_posts.py` and `test_page_load.py` also open their pages in a headless browser when Playwright and Chromium are installed
(`python -m pip install playwright==1.63.0`, then `python -m playwright install chromium`; for the tests only, SMACLE
itself needs neither). Without them those 164 checks are skipped and the output says so. With
`SMACLE_REQUIRE_BROWSER=1`, as on GitHub, a skip is a failure.

`test_core.py` also needs `curl`: it plays a ComfyUI that answers only under `/api`.

What they do not cover: anything that needs a real instance, Stability Matrix itself, or most of SMACLE's screens in a
browser (several checks read the pages' source as text).
Those are tested by hand; `CHANGELOG.md` says per version what was verified on a real instance.
