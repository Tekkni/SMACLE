# SMACLE

> SMACLE's own repository, private for now, in which Stability Matrix's developers take part. All 0.x versions are
> work in progress.

**SMACLE is its own program, by its own author.** It is made to work with Stability Matrix's Inference, or to be used
by itself as a simple text-to-image tool (SMACLE Generate), but it is not part of Stability Matrix and not an official Stability Matrix product. Stability Matrix's developers take part as
collaborators and advisers, not as SMACLE's authors.

**Author:** TheTekknician (on Stability Matrix's Discord: TheTekk). Licence: GNU AGPL v3 (`LICENSE`).

**Support:** SMACLE is free. If it is useful to you, a coffee on [Ko-fi](https://ko-fi.com/thetekknician) helps pay
for the rented GPUs it is tested on. Entirely optional; SMACLE works the same either way.

SMACLE stands for "Surely Making Artificially Created Legends Exciting". This repository holds the program and its
documents only: no settings, no keys, no personal data, no working notes. The current version is `VERSION` in
`smacle.py`; `CHANGELOG.md` has every version.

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

**Platforms:** Windows (tested on Windows 11, with its built-in OpenSSH client) for everyone; **Linux for advanced
users**: it works (first run on 15 November 2026), but starting SMACLE and attaching its SSH key to an instance that
already exists still need a terminal, and more testing is under way. macOS was never tried.

## What works, and how sure that is

Two kinds of instance are recognised (one look over SSH when the tunnel opens):

| | Stability Matrix image with an SSH server | Vast.ai's own "ComfyUI" template (image `vastai/comfy`) |
| --- | --- | --- |
| Status | **Used daily on real instances** | **Tested on real instances, 11 and 15 November 2026** (RTX 3090 / 5080) |
| Tunnel, start / restart ComfyUI, ComfyUI log | yes | yes, verified (ComfyUI is a service there, port 18188) |
| SMACLE Generate | yes | yes, verified (Anima with a separate text encoder; calm live preview) |
| Model downloads to the instance, model list | yes | yes, verified (into ComfyUI's own `models` folders) |
| Bring images home, delete them on the instance | yes | yes, verified: both "Straight to this PC" and "Via the instance" leave nothing on the instance (confirmed by ComfyUI's own file list) |
| RES4LYF (opt-in, one fixed version), attention choice | yes | yes, verified (RES4LYF's schedulers available; SageAttention, which the image ships) |
| Desktop button | yes | no (the image has no desktop; it has an Instance Portal) |
| Stability Matrix Inference (package mode, through `smacle_sm` for now) | yes, verified (images, HiresFix, VAE / LoRA / embedding suggestions, live log, clean-up) | yes, verified (Anima, HiresFix, live preview, live log, maker's notes, attention in use, cost line, temp-folder clean-up) |

The Stability Matrix image is not public; `docs/DEVELOPER_BRIEF.md` has the exact additions (an SSH service) to make
one. The easiest way to try SMACLE without building an image is Vast.ai's template, with the limits above.

Why Vast.ai's template is the main route and not a public Stability Matrix image with SSH: such an image would have
to be rebuilt for every Stability Matrix release, and for three kinds of release at that (public, preview for
supporters, development builds). Vast.ai maintains its template; SMACLE only has to follow its folders.

`CHANGELOG.md` says per version what was verified on a real instance, what was only tested with a simulated one,
and what was not seen yet. Not yet seen at all: Stability Matrix starting `smacle.py --port <port>` itself (it can
only do so through the stand-in until a real package exists).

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

**You are collaborators and advisers, and changes are welcome** (the author, 15 November 2026). SMACLE stays its
own program with its own author; contributions are welcome all the same. Everything in this repository is
meant to be picked up without asking the author first; he can be asked, but nothing should wait for him.

- Patches and minor versions (anything that is not a new MAJOR version): go ahead. New `VERSION`, a changelog entry
  saying what was and was not tested, the tests green, and the tag `<version>` (see "Layout and conventions").
- A new MAJOR version (x.0.0) is the author's decision.
- SMACLE and Stability Matrix are developed independently of each other. Neither needs a matching release of the
  other: the only thing they share is the launch contract in `docs/DEVELOPER_BRIEF.md` ("Package mode"), which
  stays stable within a MAJOR version. Either side can ship without the other.

1. `docs/DEVELOPER_BRIEF.md`, sections "Package mode", "SMACLE for Stability Matrix" and "Open questions": what the stand-in does to
   make Inference work against a remote ComfyUI, and what a real package or a small change in Stability Matrix
   would make unnecessary.
2. `docs/SOURCE_REFERENCES.md`: check the references. They were read in the **public** repository (commit 87dced7,
   later ones at 54c66e2; each says which), while the author runs a development build that is not public (it was
   2.17.0-dev.3+812b9d8 and updated itself on 13 November 2026). If a reference is wrong for your code, that is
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
