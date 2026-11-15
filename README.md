# SMACLE - zero point

> Private repository for the Stability Matrix developers. Work in progress; nothing here is a release.

A clean copy of SMACLE ("Surely Making Artificially Created Legends Exciting") for a first impression: no settings, no keys, no
personal data, no working notes. State: 11 November 2026, SMACLE 0.48.0, SMACLE for Stability Matrix 0.10.0.
All 0.x versions are work in progress.

SMACLE lets you use a ComfyUI that runs on a rented Vast.ai GPU from your own Windows PC, through a private SSH
tunnel: from its own small screen (SMACLE Generate), or from Stability Matrix's Inference.

## What is in this folder

| File | What it is |
| --- | --- |
| `smacle.bat` | Double-click to start SMACLE. |
| `smacle.py` | SMACLE itself: one Python file, standard library only. Its version is `VERSION` near the top, and each release is a git tag (`0.48.0`, ...). |
| `smacle_sm.py`, `smacle_sm_main.py` | Experiment: Stability Matrix's Inference on the instance, without changing Stability Matrix. |
| `GETTING_STARTED.md` | From nothing to a first image. |
| `docs/DEVELOPER_BRIEF.md` | The idea, architecture, findings (Vast.ai, Civitai, Stability Matrix source), security review, open questions. |
| `CHANGELOG.md`, `CHANGELOG_SM.md` | Every version, with what was and was not tested. |
| `docs/SOURCE_REFERENCES.md` | Every statement about Stability Matrix's and Vast.ai's source code, with file, line, commit, how it was checked, and what was corrected. |
| `CLAUDE.md` | Project context for an AI assistant (Claude reads this file by itself when it works in the repository). |
| `DISCLAIMER.md` | The disclaimer SMACLE shows at first start and at the bottom of every page. |

SMACLE creates these while running; none of them is in this folder: `%USERPROFILE%\.smacle\` (your API key, SSH
key, tokens and settings), and next to the program `disclaimer_accepted.txt` and `terminal.txt` (a troubleshooting
log; read it before you share it).

## What works, and how sure that is

Two kinds of instance are recognised (one look over SSH when the tunnel opens):

| | Stability Matrix image with an SSH server | Vast.ai's own "ComfyUI" template (image `vastai/comfy`) |
| --- | --- | --- |
| Status | **Used daily on real instances** | **Tested on real instances, 11 and 15 November 2026** (RTX 3090 / 5080) |
| Tunnel, start / restart ComfyUI, ComfyUI log | yes | yes, verified (ComfyUI is a service there, port 18188) |
| SMACLE Generate | yes | yes, verified (Anima with a separate text encoder; calm live preview) |
| Model downloads to the instance, model list | yes | yes, verified (into ComfyUI's own `models` folders) |
| Bring images home, delete them on the instance | yes | "Straight to this PC" verified (nothing left on the instance, confirmed by ComfyUI); "Via the instance" tested with a simulated instance only |
| RES4LYF, attention choice, desktop button | yes | not yet (the image has SageAttention pre-installed, no desktop, and an Instance Portal) |
| Stability Matrix Inference through `smacle_sm` | yes, verified (images, HiresFix, VAE / LoRA / embedding suggestions, live log, clean-up) | tunnel and log only; mirror and clean-up not yet |

The Stability Matrix image is not public; `docs/DEVELOPER_BRIEF.md` has the exact additions (an SSH service) to make
one. The easiest way to try SMACLE without building an image is Vast.ai's template, with the limits above.

Why Vast.ai's template is the main route and not a public Stability Matrix image with SSH: such an image would have
to be rebuilt for every Stability Matrix release, and for three kinds of release at that (public, preview for
supporters, development builds). Vast.ai maintains its template; SMACLE only has to follow its folders.

Changes of 10 November (0.46.0 to 0.47.0, smacle_sm 0.8.0 to 0.9.1) come from a code review and an evening of
testing. On a real instance (RTX 5080, Stability Matrix image) the same evening: generating, model downloads,
Cancel, "Send images straight here", the LoRA look-up and Stability Matrix Inference through `smacle_sm` (with the
maker's notes in its console) all worked. Not yet seen on a real instance: the temp-only clean-up of smacle_sm 0.8.0
and everything about Vast.ai's own template. See `CHANGELOG.md`.

## Rules this project keeps

- SMACLE never rents. Renting is done by hand on the Vast.ai website.
- ComfyUI on the instance is never opened to the internet; everything goes through the SSH tunnel.
- Keys and tokens are never printed or logged, and are sent only to the site they belong to.
- What a user types as a prompt is never logged or exported. Nothing is injected into a prompt, and a workflow
  is never changed silently on its way to ComfyUI.
- End users never need a terminal.
- Assume good will: a model takes text literally and people make mistakes. Images stay on the user's own PC,
  as few copies as possible; an unwanted result is simply deleted.

## For the developers: where to start

1. `docs/DEVELOPER_BRIEF.md`, sections "SMACLE for Stability Matrix" and "Open questions": what the stand-in does to
   make Inference work against a remote ComfyUI, and what a real package or a small change in Stability Matrix
   would make unnecessary.
2. `docs/SOURCE_REFERENCES.md`: check the references. They were read in the **public** repository at commit 87dced7,
   while the author runs 2.17.0-dev.3+812b9d8, which is not public. If a reference is wrong for your code, that is
   useful to know; please say so.
3. To see it run: `GETTING_STARTED.md`, then the section "Optional: Stability Matrix's Inference on the instance".

## How this is written, and how far to trust it

SMACLE is written with an AI assistant (Claude) under the direction of its author, who is not a programmer and tests
everything on real instances. The assistant has made wrong statements about source code before (they are listed as
corrections in `docs/SOURCE_REFERENCES.md`). Rules used since: a statement about someone else's code names file, line
and commit; "verified on a real instance", "tested with a simulated instance" and "read in the source, not run" are
kept apart; and what is not known is said to be not known.

## Layout and conventions

- Fixed file names (`smacle.py`, `smacle_sm.py`); the version is the `VERSION` constant in each file, and each
  SMACLE release is a git tag `<version>`, without a v (since 0.48.0; before that the version was in the file name and
  `smacle.bat` removed older copies). `smacle.bat` only starts `smacle.py`, for people who start it by double-click.
- `tests/` runs on GitHub on every push; see `tests/README.md`.
- One Python file, standard library only, on purpose: nothing to install besides Python and Windows' OpenSSH client.
- Code and documents are in British English.
- Licence: GNU Affero General Public License v3.0 (AGPL-3.0), the same licence as Stability Matrix; see `LICENSE`. The text was taken unchanged from Stability Matrix's repository.
